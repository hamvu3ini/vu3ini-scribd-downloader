"""Main window of VU3INI Scribd Downloader."""

import datetime as dt
import json
import logging
import logging.handlers
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import config, engine, worker
from .helpdoc import HELP
from .texts import (APP_NAME, APP_VERSION, AUTHOR, CALLSIGN, EMAIL, TERMS_OF_USE, TERMS_VERSION,
                    credits_text)
from .ui_common import ScrolledText, apply_theme, center, load_image

MAX_LINKS = 5000
MAX_LOG_LINES = 4000
log = logging.getLogger("vu3ini")


def setup_logging():
    folder = os.path.join(config.local_data_dir(), "logs")
    os.makedirs(folder, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(os.path.join(folder, "app.log"), maxBytes=1_000_000,
                                                   backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)


OPENABLE = (".pdf", ".txt", ".docx", ".png", ".html", ".log")


def open_path(path):
    """Open a folder, or one of our own output file types, with the default app (no shell string)."""
    if not path or not os.path.exists(path):
        return False
    if os.path.isfile(path) and not path.lower().endswith(OPENABLE):
        log.warning("Refused to open unexpected file type: %s", path)
        return False
    if config.IS_WINDOWS:
        os.startfile(path)  # noqa: S606 - a local path chosen from our own output list
    else:
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


class App:
    def __init__(self, root, settings):
        self.root = root
        self.s = settings
        self.mgr = None
        self.rows = {}          # key -> job dict incl. results
        self.counter = 0
        self.gpus = []
        self.ui_calls = queue.Queue()   # functions posted by worker threads, run on the Tk thread
        self.pal = apply_theme(root, settings)
        root.title(f"{APP_NAME} {APP_VERSION}")
        root.minsize(900, 600)
        icon = os.path.join(config.ASSETS_DIR, "app.ico")
        if config.IS_WINDOWS and os.path.isfile(icon):
            try:
                root.iconbitmap(default=icon)
            except tk.TclError:
                pass
        self._icon_img = load_image("logo_round_256.png", (64, 64))
        if self._icon_img:
            root.iconphoto(True, self._icon_img)
        self._build_menu()
        self._build_body()
        self._bind_keys()
        if settings.get("window_geometry"):
            try:
                root.geometry(settings["window_geometry"])
            except tk.TclError:
                center(root, 1100, 760)
        else:
            center(root, 1100, 760)
        root.protocol("WM_DELETE_WINDOW", self.on_exit)
        root.bind("<<CheckUpdates>>", lambda _e: self.check_updates())
        threading.Thread(target=self._detect_gpu, daemon=True).start()
        self.root.after(150, self._poll)
        if settings.get("check_updates_on_start"):
            self.root.after(2500, lambda: self.check_updates(silent=True))
        self.log_line(f"{APP_NAME} {APP_VERSION} ready. Engine: {engine.engine_version_label()}.")
        chrome, _, note = config.resolve_chrome(self.s)
        self.log_line(f"Browser: {note}" + (f" ({config.CHROME_VERSION})" if chrome == config.BUNDLED_CHROME else ""))

    # ---------- layout ----------
    def _build_menu(self):
        m = tk.Menu(self.root)
        f = tk.Menu(m, tearoff=False)
        f.add_command(label="Load links from file...", accelerator="Ctrl+O", command=self.load_links_file)
        f.add_command(label="Open output folder", command=self.open_output)
        f.add_command(label="Save log...", command=self.save_log)
        f.add_separator()
        f.add_command(label="Exit", accelerator="Ctrl+Q", command=self.on_exit)
        m.add_cascade(label="File", menu=f)
        t = tk.Menu(m, tearoff=False)
        t.add_command(label="Settings / Preferences...", accelerator="Ctrl+,", command=self.open_settings)
        t.add_command(label="History...", accelerator="Ctrl+H", command=self.open_history)
        t.add_command(label="Check for updates...", command=self.check_updates)
        t.add_separator()
        t.add_command(label="Chrome extension...", command=self.show_extension)
        t.add_command(label="Open data folder", command=lambda: open_path(config.local_data_dir()))
        t.add_command(label="Run self-test", command=self.self_test)
        m.add_cascade(label="Tools", menu=t)
        h = tk.Menu(m, tearoff=False)
        h.add_command(label="Help contents", accelerator="F1", command=self.open_help)
        h.add_command(label="Terms of Use", command=lambda: self.text_window("Terms of Use", TERMS_OF_USE))
        h.add_command(label="Credits", command=lambda: self.text_window("Credits", credits_text()))
        h.add_command(label="Licences folder", command=lambda: open_path(config.LICENSES_DIR))
        h.add_separator()
        h.add_command(label="About", command=self.open_about)
        m.add_cascade(label="Help", menu=h)
        self.root.config(menu=m)

    def _build_body(self):
        pal, fam, size = self.pal, self.s["font_family"], self.s["font_size"]
        outer = ttk.Frame(self.root, padding=(12, 8, 12, 0))
        outer.pack(fill="both", expand=True)

        head = ttk.Frame(outer)
        head.pack(fill="x")
        self._logo = load_image("logo_round_256.png", (58, 58))
        ttk.Label(head, image=self._logo).pack(side="left", padx=(0, 10))   # logo top-left
        tbox = ttk.Frame(head)
        tbox.pack(side="left")
        ttk.Label(tbox, text=APP_NAME, style="Title.TLabel").pack(anchor="w")
        ttk.Label(tbox, text=f"by {AUTHOR}, {CALLSIGN}   |   Save Scribd documents as PDF, DOCX or TXT",
                  style="Sub.TLabel").pack(anchor="w")
        ttk.Button(head, text="Help", command=self.open_help).pack(side="right")
        ttk.Button(head, text="Settings", command=self.open_settings).pack(side="right", padx=6)

        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(10, 4))
        lf = ttk.LabelFrame(top, text="Scribd links (one per line)", padding=6)
        lf.pack(side="left", fill="both", expand=True)
        self.links = ScrolledText(lf, pal, height=6, wrap="none", font=(fam, size))
        self.links.pack(fill="both", expand=True)
        bl = ttk.Frame(lf)
        bl.pack(fill="x", pady=(6, 0))
        ttk.Button(bl, text="Paste", command=self.paste_links).pack(side="left")
        ttk.Button(bl, text="Load file...", command=self.load_links_file).pack(side="left", padx=6)
        ttk.Button(bl, text="Clear", command=lambda: self.links.text.delete("1.0", "end")).pack(side="left")
        self.count_lbl = ttk.Label(bl, text="0 links", style="Muted.TLabel")
        self.count_lbl.pack(side="right")
        self.links.text.bind("<<Modified>>", self._links_changed)

        opt = ttk.LabelFrame(top, text="Output", padding=8)
        opt.pack(side="left", fill="y", padx=(10, 0))
        ttk.Label(opt, text="Formats").grid(row=0, column=0, sticky="w")
        ff = ttk.Frame(opt)
        ff.grid(row=0, column=1, sticky="w")
        self.fmt = {}
        for f in ("pdf", "docx", "txt"):
            v = tk.BooleanVar(value=f in self.s["formats"])
            ttk.Checkbutton(ff, text=f.upper(), variable=v, command=self._formats_changed).pack(side="left", padx=(0, 8))
            self.fmt[f] = v
        ttk.Label(opt, text="Folder").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.out_var = tk.StringVar(value=self.s["output_dir"] or config.default_output_dir())
        of = ttk.Frame(opt)
        of.grid(row=1, column=1, sticky="we", pady=(8, 0))
        ttk.Entry(of, textvariable=self.out_var, width=34).pack(side="left", fill="x", expand=True)
        ttk.Button(of, text="Browse...", command=self.browse_out).pack(side="left", padx=(4, 0))
        ttk.Label(opt, text="Device").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.dev_var = tk.StringVar(value=config.DEVICE_CHOICES[self.s["device"]])
        dc = ttk.Combobox(opt, textvariable=self.dev_var, state="readonly", width=44,
                          values=list(config.DEVICE_CHOICES.values()))
        dc.grid(row=2, column=1, sticky="we", pady=(8, 0))
        dc.bind("<<ComboboxSelected>>", self._device_changed)
        btns = ttk.Frame(opt)
        btns.grid(row=3, column=0, columnspan=2, sticky="we", pady=(12, 0))
        self.start_btn = ttk.Button(btns, text="Start download", style="Accent.TButton", command=self.start)
        self.start_btn.pack(side="left", fill="x", expand=True)
        self.cancel_btn = ttk.Button(btns, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_btn.pack(side="left", padx=(6, 0))

        pw = ttk.PanedWindow(outer, orient="vertical")
        pw.pack(fill="both", expand=True, pady=(6, 4))
        qf = ttk.LabelFrame(pw, text="Queue", padding=4)
        cols = ("doc", "status", "pages", "device", "time", "output")
        self.tree = ttk.Treeview(qf, columns=cols, show="headings", height=7, selectmode="extended")
        for c, label, w, st in (("doc", "Document", 300, True), ("status", "Status", 150, False),
                                ("pages", "Pages", 90, False), ("device", "Device", 70, False),
                                ("time", "Time", 70, False), ("output", "Saved files", 260, True)):
            self.tree.heading(c, text=label)
            self.tree.column(c, width=w, stretch=st, anchor="w" if st else "center")
        tsb = ttk.Scrollbar(qf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        tsb.pack(side="right", fill="y")
        self.tree.tag_configure("ok", foreground=pal["ok"])
        self.tree.tag_configure("bad", foreground=pal["bad"])
        self.tree.bind("<Double-1>", lambda e: self.open_selected())
        self.tree.bind("<Button-3>", self._row_menu)
        pw.add(qf, weight=3)
        lgf = ttk.LabelFrame(pw, text="Log", padding=4)
        self.logw = ScrolledText(lgf, pal, height=8, wrap="word",
                                 font=(self.s["log_font_family"], self.s["log_font_size"]))
        self.logw.pack(fill="both", expand=True)
        self.logw.text.configure(state="disabled")
        self.logw.text.tag_configure("err", foreground=pal["bad"])
        self.logw.text.tag_configure("ok", foreground=pal["ok"])
        pw.add(lgf, weight=2)

        pf = ttk.Frame(outer)
        pf.pack(fill="x", pady=(0, 4))
        self.prog = ttk.Progressbar(pf, mode="determinate", maximum=1000)
        self.prog.pack(side="left", fill="x", expand=True)
        self.prog_lbl = ttk.Label(pf, text="Idle", width=28, anchor="e", style="Muted.TLabel")
        self.prog_lbl.pack(side="left", padx=(8, 0))
        self.status = ttk.Label(self.root, text="", style="Status.TLabel", anchor="w")
        self.status.pack(fill="x", side="bottom")
        self._update_status()

    def _bind_keys(self):
        r = self.root
        r.bind_all("<Control-Return>", lambda e: self.start())
        r.bind_all("<Escape>", lambda e: self.cancel() if self.mgr and self.mgr.running else None)
        r.bind_all("<Control-o>", lambda e: self.load_links_file())
        r.bind_all("<Control-comma>", lambda e: self.open_settings())
        r.bind_all("<Control-h>", lambda e: self.open_history())
        r.bind_all("<F1>", lambda e: self.open_help())
        r.bind_all("<Control-q>", lambda e: self.on_exit())

    # ---------- small helpers ----------
    def _update_status(self):
        chrome, _, note = config.resolve_chrome(self.s)
        gpu = ", ".join(self.gpus) if self.gpus else "no NVIDIA GPU reported"
        self.status.configure(text=f"Device: {config.DEVICE_CHOICES[self.s['device']].split(':')[0]}   |   "
                                   f"GPU: {gpu}   |   Browser: {note}   |   Parallel: {self.s['parallel_jobs']}"
                                   f"   |   {engine.engine_version_label()}")

    def _detect_gpu(self):
        gpus = worker.detect_gpus()
        self.call_soon(lambda: (setattr(self, "gpus", gpus), self._update_status()))

    def call_soon(self, fn):
        """Thread-safe: run fn on the Tk thread at the next poll."""
        self.ui_calls.put(fn)

    def log_line(self, text, tag=None):
        fmt = self.s.get("log_time_format") or "%H:%M:%S"
        stamp = "" if fmt == "(none)" else dt.datetime.now().strftime(fmt) + "  "
        t = self.logw.text
        t.configure(state="normal")
        t.insert("end", f"{stamp}{text}\n", tag or ())
        lines = int(t.index("end-1c").split(".")[0])
        if lines > MAX_LOG_LINES:
            t.delete("1.0", f"{lines - MAX_LOG_LINES}.0")
        t.see("end")
        t.configure(state="disabled")
        log.info(worker.redact(text))

    def _links_changed(self, _e=None):
        self.links.text.edit_modified(False)
        n = len(engine.split_links(self.links.text.get("1.0", "end")))
        self.count_lbl.configure(text=f"{n} link" + ("" if n == 1 else "s"))

    def _formats_changed(self):
        self.s["formats"] = [f for f, v in self.fmt.items() if v.get()] or ["pdf"]
        config.save_settings(self.s)

    def _device_changed(self, _e=None):
        label = self.dev_var.get()
        self.s["device"] = next(k for k, v in config.DEVICE_CHOICES.items() if v == label)
        config.save_settings(self.s)
        self._update_status()

    def paste_links(self):
        try:
            data = self.root.clipboard_get()
        except tk.TclError:
            return
        t = self.links.text
        cur = t.get("1.0", "end").strip()
        t.insert("end", ("\n" if cur else "") + data.strip()[:2_000_000] + "\n")

    def load_links_file(self):
        p = filedialog.askopenfilename(title="Load links", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not p:
            return
        try:
            if os.path.getsize(p) > 5_000_000:
                raise ValueError("file is larger than 5 MB")
            with open(p, "r", encoding="utf-8-sig", errors="replace") as fh:
                data = fh.read()
        except (OSError, ValueError) as exc:
            messagebox.showerror(APP_NAME, f"Could not read the file:\n{exc}")
            return
        self.links.text.insert("end", "\n" + data)
        self.log_line(f"Loaded links from {os.path.basename(p)}")

    def browse_out(self):
        p = filedialog.askdirectory(title="Choose output folder", initialdir=self.out_var.get() or None)
        if p:
            self.out_var.set(os.path.normpath(p))

    def open_output(self):
        p = self.out_var.get().strip() or config.default_output_dir()
        os.makedirs(p, exist_ok=True)
        open_path(p)

    def save_log(self):
        p = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="vu3ini-scribd-log.txt",
                                         filetypes=[("Text", "*.txt")])
        if p:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(self.logw.text.get("1.0", "end"))

    # ---------- downloads ----------
    def start(self):
        if self.mgr and self.mgr.running:
            return
        links = engine.split_links(self.links.text.get("1.0", "end"))
        if not links:
            messagebox.showinfo(APP_NAME, "Paste at least one Scribd document link first.")
            return
        if len(links) > MAX_LINKS:
            messagebox.showwarning(APP_NAME, f"Only the first {MAX_LINKS} links will be used.")
            links = links[:MAX_LINKS]
        formats = [f for f, v in self.fmt.items() if v.get()]
        if not formats:
            messagebox.showinfo(APP_NAME, "Tick at least one format (PDF, DOCX or TXT).")
            return
        out = os.path.normpath(os.path.expanduser(self.out_var.get().strip() or config.default_output_dir()))
        try:
            os.makedirs(out, exist_ok=True)
            probe = os.path.join(out, ".vu3ini-write-test")
            with open(probe, "w") as fh:
                fh.write("ok")
            os.remove(probe)
        except OSError as exc:
            messagebox.showerror(APP_NAME, f"Cannot write to the output folder:\n{out}\n\n{exc}")
            return
        self.s["output_dir"] = out
        self.s["formats"] = formats
        config.save_settings(self.s)
        try:
            jobs, invalid = engine.plan(links, self.s)
        except Exception as exc:  # engine failed to load
            log.exception("engine load")
            messagebox.showerror(APP_NAME, f"The download engine could not be loaded:\n{exc}\n\n"
                                           "Try Settings > Updates > Restore bundled engine.")
            return
        for bad in invalid:
            self.log_line(f"Skipped, not a Scribd document link: {worker.redact(bad)[:200]}", "err")
        if not jobs:
            messagebox.showwarning(APP_NAME, "None of the links is a Scribd document link.\n\n"
                                             "Example: https://www.scribd.com/document/123456789/Title")
            return
        ready = []
        for job in jobs:
            job = dict(job)
            self.counter += 1
            job["key"] = f"j{self.counter}"
            final = engine.resolve_existing(job, formats, self.s["overwrite"])
            self.tree.insert("", "end", iid=job["key"], values=(job["base_name"], "Waiting", "", "", "", ""))
            if final is None:
                self.tree.set(job["key"], "status", "Skipped (exists)")
                self.rows[job["key"]] = dict(job, state="skipped")
                continue
            final["key"] = job["key"]
            self.rows[job["key"]] = dict(final, state="waiting", pages=0, done_pages=0, formats=formats)
            ready.append(final)
        if not ready:
            self.log_line("Nothing to do: every document already exists.")
            return
        self.mgr = worker.JobManager(dict(self.s))
        self.mgr.start(ready, formats)
        self._batch = [j["key"] for j in ready]
        self._batch_started = time.time()
        self.start_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.log_line(f"Started {len(ready)} document(s) as {', '.join(f.upper() for f in formats)} "
                      f"into {out}")

    def cancel(self):
        if self.mgr and self.mgr.running:
            self.log_line("Cancelling...")
            threading.Thread(target=self.mgr.cancel, daemon=True).start()

    def _poll(self):
        while True:
            try:
                fn = self.ui_calls.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception:  # keep the poll loop alive, but record the problem
                log.exception("UI callback failed")
        try:
            for _ in range(400):
                if not self.mgr:
                    break
                kind, key, data = self.mgr.events.get_nowait()
                self._handle(kind, key, data)
        except queue.Empty:
            pass
        self.root.after(120, self._poll)

    def _handle(self, kind, key, data):
        row = self.rows.get(key, {})
        name = row.get("base_name", "")
        if kind == "log":
            self.log_line(f"[{name}] {data}", "err" if "fail" in data.lower() or "error" in data.lower() else None)
        elif kind == "status":
            row.update(data)
            row["state"] = "running"
            if self.tree.exists(key):
                self.tree.set(key, "status", data.get("status", ""))
                if "device" in data:
                    self.tree.set(key, "device", data["device"])
                if row.get("pages"):
                    self.tree.set(key, "pages", f"{row.get('done_pages', 0)}/{row['pages']}")
            if data.get("status") == "Cancelled":
                row["state"] = "cancelled"
        elif kind == "done":
            row.update(state="done", saved=data["saved"])
            if self.tree.exists(key):
                self.tree.item(key, tags=("ok",))
                self.tree.set(key, "status", "Done")
                self.tree.set(key, "device", data["device"])
                self.tree.set(key, "time", f"{data['seconds']:.0f}s")
                if row.get("pages"):
                    self.tree.set(key, "pages", f"{row['pages']}/{row['pages']}")
                self.tree.set(key, "output", ", ".join(os.path.basename(p) for p in data["saved"].values()))
            self.log_line(f"[{name}] Done: " + ", ".join(data["saved"].values()), "ok")
            self._history(row, "done")
        elif kind == "failed":
            row.update(state="failed", reason=data["reason"])
            if self.tree.exists(key):
                self.tree.item(key, tags=("bad",))
                self.tree.set(key, "status", "Failed")
                self.tree.set(key, "device", data["device"])
                self.tree.set(key, "output", data["reason"])
            self.log_line(f"[{name}] Failed: {data['reason']}", "err")
            self._history(row, "failed")
        elif kind == "all_done":
            self._finish_batch()
        self._update_progress()

    def _update_progress(self):
        keys = getattr(self, "_batch", [])
        if not keys:
            return
        total = 0.0
        for k in keys:
            r = self.rows.get(k, {})
            if r.get("state") in ("done", "failed", "cancelled"):
                total += 1
            elif r.get("pages"):
                total += 0.95 * min(1.0, r.get("done_pages", 0) / max(1, r["pages"]))
        self.prog["value"] = int(1000 * total / len(keys))
        finished = sum(1 for k in keys if self.rows.get(k, {}).get("state") in ("done", "failed", "cancelled"))
        self.prog_lbl.configure(text=f"{finished}/{len(keys)} documents")

    def _finish_batch(self):
        self.start_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        keys = getattr(self, "_batch", [])
        ok = sum(1 for k in keys if self.rows.get(k, {}).get("state") == "done")
        bad = sum(1 for k in keys if self.rows.get(k, {}).get("state") == "failed")
        secs = time.time() - getattr(self, "_batch_started", time.time())
        self.log_line(f"Finished: {ok} saved, {bad} failed, in {secs:.0f} s.", "ok" if not bad else "err")
        self.prog_lbl.configure(text=f"Finished: {ok} saved, {bad} failed")
        if self.s.get("sound_when_done"):
            self.root.bell()
        if ok and self.s.get("open_folder_when_done"):
            self.open_output()

    def _history(self, row, state):
        if not self.s.get("keep_history"):
            return
        entry = {"time": dt.datetime.now().isoformat(timespec="seconds"), "state": state,
                 "url": worker.redact(row.get("url", "")), "name": row.get("base_name", ""),
                 "files": list((row.get("saved") or {}).values()), "reason": row.get("reason", "")}
        p = os.path.join(config.local_data_dir(), "history.jsonl")
        try:
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
            if os.path.getsize(p) > 2_000_000:  # keep the file bounded
                with open(p, "r", encoding="utf-8") as fh:
                    keep = fh.readlines()[-2000:]
                with open(p, "w", encoding="utf-8") as fh:
                    fh.writelines(keep)
        except OSError:
            log.warning("history write failed")

    # ---------- queue row actions ----------
    def _selected(self):
        sel = self.tree.selection()
        return [self.rows.get(k) for k in sel if k in self.rows]

    def open_selected(self):
        for r in self._selected()[:1]:
            files = list((r.get("saved") or {}).values())
            if files:
                open_path(files[0])

    def _row_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if iid not in self.tree.selection():
            self.tree.selection_set(iid)
        r = self.rows.get(iid, {})
        m = tk.Menu(self.root, tearoff=False)
        for fmt, path in (r.get("saved") or {}).items():
            m.add_command(label=f"Open {fmt.upper()}", command=lambda p=path: open_path(p))
        m.add_command(label="Open folder", command=lambda: open_path(r.get("out_dir")))
        m.add_command(label="Copy link", command=lambda: (self.root.clipboard_clear(),
                                                          self.root.clipboard_append(r.get("url", ""))))
        m.add_command(label="Retry", command=self.retry_selected,
                      state="normal" if not (self.mgr and self.mgr.running) else "disabled")
        m.add_command(label="Remove from list", command=self.remove_selected)
        m.tk_popup(event.x_root, event.y_root)

    def retry_selected(self):
        urls = [r["url"] for r in self._selected() if r and r.get("state") in ("failed", "cancelled", "done", "skipped")]
        if urls:
            self.links.text.delete("1.0", "end")
            self.links.text.insert("1.0", "\n".join(urls))
            self.remove_selected()
            self.start()

    def remove_selected(self):
        for k in self.tree.selection():
            if self.rows.get(k, {}).get("state") in ("running",):
                continue
            self.tree.delete(k)
            self.rows.pop(k, None)

    # ---------- windows ----------
    def text_window(self, title, content):
        w = tk.Toplevel(self.root)
        w.title(f"{title} - {APP_NAME}")
        w.configure(bg=self.pal["bg"])
        st = ScrolledText(w, self.pal, wrap="word")
        st.pack(fill="both", expand=True, padx=10, pady=10)
        st.set_readonly(content)
        ttk.Button(w, text="Close", command=w.destroy).pack(pady=(0, 10))
        center(w, 720, 560, self.root)

    def open_help(self):
        from .dialogs import HelpWindow
        HelpWindow(self.root, self.pal, HELP)

    def open_about(self):
        from .dialogs import AboutWindow
        AboutWindow(self.root, self.pal)

    def open_settings(self):
        from .dialogs import SettingsWindow
        if self.mgr and self.mgr.running:
            messagebox.showinfo(APP_NAME, "Settings changed now apply to the next download.")
        SettingsWindow(self.root, self.pal, self.s, self._settings_saved, self.gpus)

    def _settings_saved(self, new):
        theme_changed = any(new[k] != self.s[k] for k in ("theme", "font_family", "font_size",
                                                           "log_font_family", "log_font_size"))
        self.s.update(new)
        config.save_settings(self.s)
        self.out_var.set(self.s["output_dir"] or config.default_output_dir())
        for f, v in self.fmt.items():
            v.set(f in self.s["formats"])
        self.dev_var.set(config.DEVICE_CHOICES[self.s["device"]])
        self._update_status()
        if theme_changed:
            messagebox.showinfo(APP_NAME, "The new theme and fonts take full effect after you restart the app.")
            apply_theme(self.root, self.s)
        self.log_line("Settings saved.")

    def open_history(self):
        from .dialogs import HistoryWindow
        HistoryWindow(self.root, self.pal, os.path.join(config.local_data_dir(), "history.jsonl"))

    def show_extension(self):
        msg = ("A copy of the engine project's Chrome extension is installed with this app.\n\n"
               "To add it to Chrome or Edge:\n"
               "1. Open chrome://extensions (or edge://extensions).\n"
               "2. Turn on Developer mode.\n"
               "3. Click Load unpacked and choose the folder that opens now.\n\n"
               "The same Terms of Use apply to the extension.")
        messagebox.showinfo("Chrome extension", msg)
        open_path(config.EXTENSION_DIR)

    def check_updates(self, silent=False):
        from .dialogs import UpdateFlow
        UpdateFlow(self, silent)

    def self_test(self):
        from .selftest import run_self_test
        self.log_line("Running self-test...")

        def work():
            results = run_self_test(self.s)
            self.call_soon(lambda: self._show_selftest(results))
        threading.Thread(target=work, daemon=True).start()

    def _show_selftest(self, results):
        lines = [f"{'PASS' if ok else 'FAIL'}  {name}: {detail}" for name, ok, detail in results]
        for l in lines:
            self.log_line(l, "ok" if l.startswith("PASS") else "err")
        self.text_window("Self-test", "\n".join(lines))

    def on_exit(self):
        if self.mgr and self.mgr.running:
            if self.s.get("confirm_exit_while_busy") and not messagebox.askyesno(
                    APP_NAME, "Downloads are still running. Stop them and exit?"):
                return
            self.mgr.cancel()
        try:
            self.s["window_geometry"] = self.root.geometry()
            config.save_settings(self.s)
        except (OSError, tk.TclError):
            pass
        self.root.destroy()


def run():
    setup_logging()
    if config.IS_WINDOWS:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("VU3INI.ScribdDownloader")
        except (AttributeError, OSError):
            pass
    settings = config.load_settings()
    root = tk.Tk()
    root.withdraw()
    root.report_callback_exception = report_crash
    from .splash import show_splash
    if not show_splash(root):
        log.info("Terms declined, exiting.")
        root.destroy()
        return 0
    settings["accepted_terms_version"] = TERMS_VERSION
    settings["accepted_terms_at"] = dt.datetime.now().isoformat(timespec="seconds")
    config.save_settings(settings)
    log.info("Terms %s accepted.", TERMS_VERSION)
    App(root, settings)
    root.deiconify()
    root.mainloop()
    return 0


def report_crash(exc_type, exc, tb):
    import traceback
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    log.error("Unhandled error:\n%s", text)
    try:
        messagebox.showerror(APP_NAME, f"Something went wrong:\n{exc}\n\nDetails are in the log "
                                       f"(Tools > Open data folder > logs).\nPlease report it to {EMAIL}.")
    except tk.TclError:
        pass


if __name__ == "__main__":
    sys.excepthook = report_crash
    sys.exit(run())
