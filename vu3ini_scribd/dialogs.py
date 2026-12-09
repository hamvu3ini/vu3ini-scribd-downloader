"""Secondary windows: Help, About, Settings, History, update flow."""

import json
import os
import threading
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import config, engine, updates
from .texts import (APP_NAME, APP_RELEASES_PAGE, APP_VERSION, AUTHOR, CALLSIGN, EMAIL, UPSTREAM_REPO,
                    credits_text)
from .ui_common import ScrolledText, center, load_image


class HelpWindow:
    def __init__(self, root, pal, content):
        self.w = w = tk.Toplevel(root)
        w.title(f"Help - {APP_NAME}")
        w.configure(bg=pal["bg"])
        self.pal = pal
        bar = ttk.Frame(w, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="Search:").pack(side="left")
        self.q = tk.StringVar()
        e = ttk.Entry(bar, textvariable=self.q, width=40)
        e.pack(side="left", padx=6)
        ttk.Button(bar, text="Find next", command=self.find_next).pack(side="left")
        self.hits = ttk.Label(bar, text="", style="Muted.TLabel")
        self.hits.pack(side="left", padx=8)
        body = ttk.PanedWindow(w, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        toc_frame = ttk.Frame(body)
        self.toc = tk.Listbox(toc_frame, activestyle="none", bg=pal["panel"], fg=pal["fg"],
                              selectbackground=pal["select"], selectforeground=pal["fg"],
                              highlightthickness=0, relief="flat", width=26)
        self.toc.pack(fill="both", expand=True)
        body.add(toc_frame, weight=1)
        st = ScrolledText(body, pal, wrap="word")
        body.add(st, weight=4)
        self.t = st.text
        base = tkfont.nametofont("TkDefaultFont").actual()
        self.t.tag_configure("h", font=(base["family"], base["size"] + 3, "bold"), foreground=pal["accent"],
                             spacing1=10, spacing3=4)
        self.t.tag_configure("hit", background="#FFE066", foreground="#000000")
        self.t.tag_configure("cur", background="#FF9F1C", foreground="#000000")
        self.sections = []
        for line in content.strip().splitlines():
            if line.startswith("## "):
                self.sections.append((line[3:], self.t.index("end-1c")))
                self.t.insert("end", line[3:] + "\n", "h")
            else:
                self.t.insert("end", line + "\n")
        self.t.configure(state="disabled")
        for name, _ in self.sections:
            self.toc.insert("end", name)
        self.toc.bind("<<ListboxSelect>>", self.goto)
        self.q.trace_add("write", lambda *_: self.highlight())
        e.bind("<Return>", lambda _e: self.find_next())
        w.bind("<Control-f>", lambda _e: e.focus_set())
        w.bind("<Escape>", lambda _e: w.destroy())
        self._pos = "1.0"
        center(w, 900, 640, root)
        e.focus_set()

    def goto(self, _e=None):
        sel = self.toc.curselection()
        if sel:
            idx = self.sections[sel[0]][1]
            self.t.yview(idx)

    def highlight(self):
        t, q = self.t, self.q.get().strip()
        t.tag_remove("hit", "1.0", "end")
        t.tag_remove("cur", "1.0", "end")
        self._pos = "1.0"
        if len(q) < 2:
            self.hits.configure(text="")
            return
        count, idx = 0, "1.0"
        while count < 2000:
            idx = t.search(q, idx, "end", nocase=True)
            if not idx:
                break
            end = f"{idx}+{len(q)}c"
            t.tag_add("hit", idx, end)
            idx = end
            count += 1
        self.hits.configure(text=f"{count} match" + ("" if count == 1 else "es"))
        if count:
            self.find_next()

    def find_next(self):
        t, q = self.t, self.q.get().strip()
        if len(q) < 2:
            return
        idx = t.search(q, self._pos, "end", nocase=True) or t.search(q, "1.0", "end", nocase=True)
        if not idx:
            return
        t.tag_remove("cur", "1.0", "end")
        end = f"{idx}+{len(q)}c"
        t.tag_add("cur", idx, end)
        t.see(idx)
        self._pos = end


class AboutWindow:
    def __init__(self, root, pal):
        w = tk.Toplevel(root)
        w.title(f"About - {APP_NAME}")
        w.configure(bg=pal["bg"])
        w.resizable(False, False)
        f = ttk.Frame(w, padding=16)
        f.pack(fill="both", expand=True)
        self._img = load_image("logo_round_256.png", (128, 128))
        ttk.Label(f, image=self._img).grid(row=0, column=0, rowspan=6, padx=(0, 16), sticky="n")
        ttk.Label(f, text=APP_NAME, style="Title.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(f, text=f"Version {APP_VERSION}").grid(row=1, column=1, sticky="w")
        ttk.Label(f, text=f"Made by {AUTHOR}, {CALLSIGN}").grid(row=2, column=1, sticky="w", pady=(8, 0))
        mail = ttk.Label(f, text=f"Contact: {EMAIL}", foreground=pal["accent"], cursor="hand2")
        mail.grid(row=3, column=1, sticky="w")
        mail.bind("<Button-1>", lambda _e: webbrowser.open(f"mailto:{EMAIL}"))
        eng = engine.engine_version_label()
        chrome, _, note = config.resolve_chrome(config.load_settings())
        ttk.Label(f, text=f"Engine: scribd-downloader, {eng}\nBrowser: {note}"
                          + (f" {config.CHROME_VERSION}" if chrome == config.BUNDLED_CHROME else ""),
                  style="Muted.TLabel", justify="left").grid(row=4, column=1, sticky="w", pady=(8, 0))
        link = ttk.Label(f, text=UPSTREAM_REPO, foreground=pal["accent"], cursor="hand2")
        link.grid(row=5, column=1, sticky="w")
        link.bind("<Button-1>", lambda _e: webbrowser.open(UPSTREAM_REPO))
        st = ScrolledText(f, pal, height=10, wrap="word")
        st.grid(row=6, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        st.set_readonly(credits_text() + "\n\nFor personal use only. See Help > Terms of Use.")
        ttk.Button(f, text="OK", command=w.destroy).grid(row=7, column=1, sticky="e", pady=(10, 0))
        center(w, 620, 520, root)
        w.transient(root)
        w.grab_set()


class SettingsWindow:
    """Every user option, in tabs. Calls on_save(new_settings) when saved."""

    def __init__(self, root, pal, settings, on_save, gpus):
        self.root, self.on_save = root, on_save
        self.v = {}
        self.cur = dict(settings)
        w = self.w = tk.Toplevel(root)
        w.title(f"Settings - {APP_NAME}")
        w.configure(bg=pal["bg"])
        nb = ttk.Notebook(w)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        g = self._tab(nb, "General")
        self._folder(g, 0, "Output folder", "output_dir", config.default_output_dir())
        fm = ttk.Frame(g)
        ttk.Label(g, text="Default formats").grid(row=1, column=0, sticky="w", pady=4)
        fm.grid(row=1, column=1, sticky="w")
        self.fmt = {}
        for f in ("pdf", "docx", "txt"):
            v = tk.BooleanVar(value=f in settings["formats"])
            ttk.Checkbutton(fm, text=f.upper(), variable=v).pack(side="left", padx=(0, 10))
            self.fmt[f] = v
        self._combo(g, 2, "File name pattern", "filename_pattern", config.FILENAME_PATTERNS, editable=True,
                    hint="Use {title}, {id} and {date}")
        self._combo(g, 3, "Date format in names", "date_format", config.DATE_FORMATS, editable=True,
                    hint="Python strftime codes, e.g. %Y-%m-%d")
        self._choice(g, 4, "If a file already exists", "overwrite", config.OVERWRITE_CHOICES)
        self._check(g, 5, "Put each document in its own subfolder", "subfolder_per_document")
        self._check(g, 6, "Open the output folder when downloads finish", "open_folder_when_done")
        self._check(g, 7, "Play a sound when downloads finish", "sound_when_done")
        self._check(g, 8, "Keep download history", "keep_history")
        self._check(g, 9, "Keep debug files when Scribd shows no pages", "keep_debug_files")
        self._check(g, 10, "Ask before exiting while downloads run", "confirm_exit_while_busy")

        c = self._tab(nb, "Compute")
        self._choice(c, 0, "Compute device", "device", config.DEVICE_CHOICES)
        ttk.Label(c, text="GPU found: " + (", ".join(gpus) if gpus else "no NVIDIA GPU reported by nvidia-smi"),
                  style="Muted.TLabel").grid(row=1, column=1, columnspan=2, sticky="w")
        self._spin(c, 2, "Parallel documents", "parallel_jobs", "1 to 4. Each Chrome copy may use up to 2.5 GB RAM")
        self._spin(c, 3, "Retries after a failure", "retries", "0 to 5 (not used for 'not found' or bot checks)")
        self._check(c, 4, "Show the browser window while downloading (for troubleshooting)", "show_browser")
        self._file(c, 5, "Custom Chrome (blank = bundled)", "chrome_path")
        self._file(c, 6, "Custom ChromeDriver (blank = bundled)", "chromedriver_path")
        self._folder(c, 7, "Temporary folder (blank = Windows default)", "temp_dir", "")

        e = self._tab(nb, "Engine")
        self._spin(e, 0, "Page batch size", "batch_size", "Pages kept loaded at once. Lower if memory runs out")
        self._spin(e, 1, "Page loading concurrency", "page_load_concurrency", "1 to 32")
        self._spin(e, 2, "Page load time limit (s)", "page_load_timeout", "Raise for slow images or blank pages")
        self._spin(e, 3, "Viewer wait time (s)", "ready_timeout", "How long to wait for Scribd to show pages")
        self._spin(e, 4, "Print time limit (s)", "cdp_timeout", "Raise for very large documents")
        self._spin(e, 5, "Render settle time (s)", "render_settle_timeout", "Wait for fonts and images to settle")

        a = self._tab(nb, "Appearance")
        self._combo(a, 0, "Theme", "theme", config.THEMES)
        fams = sorted(set(tkfont.families(root)))
        self._combo(a, 1, "Interface font", "font_family", fams, editable=True)
        self._spin(a, 2, "Interface font size", "font_size")
        self._combo(a, 3, "Log font", "log_font_family", fams, editable=True)
        self._spin(a, 4, "Log font size", "log_font_size")
        self._combo(a, 5, "Log time format", "log_time_format", config.LOG_TIME_FORMATS, editable=True)
        ttk.Label(a, text="Language: English (the only interface language in this version).",
                  style="Muted.TLabel").grid(row=6, column=0, columnspan=2, sticky="w", pady=(10, 0))

        u = self._tab(nb, "Updates")
        self._check(u, 0, "Check for updates when the app starts (needs internet)", "check_updates_on_start")
        ttk.Label(u, text=f"Current engine: {engine.engine_version_label()}").grid(row=1, column=0, columnspan=2,
                                                                                  sticky="w", pady=(10, 0))
        ttk.Button(u, text="Check for updates now", command=lambda: root.event_generate("<<CheckUpdates>>")).grid(
            row=2, column=0, sticky="w", pady=6)
        ttk.Button(u, text="Restore bundled engine", command=self.restore_engine).grid(row=3, column=0, sticky="w")
        ttk.Label(u, text=f"App releases: {APP_RELEASES_PAGE}", style="Muted.TLabel").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))

        b = ttk.Frame(w, padding=(10, 0, 10, 10))
        b.pack(fill="x")
        ttk.Button(b, text="Restore defaults", command=self.defaults).pack(side="left")
        ttk.Button(b, text="Cancel", command=w.destroy).pack(side="right")
        ttk.Button(b, text="Save", style="Accent.TButton", command=self.save).pack(side="right", padx=6)
        center(w, 780, 560, root)
        w.transient(root)
        w.grab_set()

    # widget builders
    def _tab(self, nb, name):
        f = ttk.Frame(nb, padding=12)
        f.columnconfigure(1, weight=1)
        nb.add(f, text=name)
        return f

    def _hint(self, parent, row, hint):
        if hint:
            ttk.Label(parent, text=hint, style="Muted.TLabel").grid(row=row, column=2, sticky="w", padx=6)

    def _check(self, p, row, label, key):
        v = tk.BooleanVar(value=bool(self.cur[key]))
        ttk.Checkbutton(p, text=label, variable=v).grid(row=row, column=0, columnspan=3, sticky="w", pady=3)
        self.v[key] = v

    def _spin(self, p, row, label, key, hint=""):
        lo, hi = config.LIMITS[key]
        v = tk.StringVar(value=str(self.cur[key]))
        ttk.Label(p, text=label).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Spinbox(p, from_=lo, to=hi, textvariable=v, width=8).grid(row=row, column=1, sticky="w")
        self._hint(p, row, hint)
        self.v[key] = v

    def _combo(self, p, row, label, key, values, editable=False, hint=""):
        v = tk.StringVar(value=str(self.cur[key]))
        ttk.Label(p, text=label).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Combobox(p, textvariable=v, values=values, state="normal" if editable else "readonly",
                     width=32).grid(row=row, column=1, sticky="w")
        self._hint(p, row, hint)
        self.v[key] = v

    def _choice(self, p, row, label, key, mapping):
        v = tk.StringVar(value=mapping[self.cur[key]])
        ttk.Label(p, text=label).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Combobox(p, textvariable=v, values=list(mapping.values()), state="readonly", width=50).grid(
            row=row, column=1, columnspan=2, sticky="w")
        self.v[key] = (v, mapping)

    def _folder(self, p, row, label, key, placeholder):
        v = tk.StringVar(value=self.cur[key] or placeholder)
        ttk.Label(p, text=label).grid(row=row, column=0, sticky="w", pady=4)
        f = ttk.Frame(p)
        f.grid(row=row, column=1, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=v).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Browse...", command=lambda: v.set(
            filedialog.askdirectory(parent=self.w) or v.get())).pack(side="left", padx=4)
        self.v[key] = v

    def _file(self, p, row, label, key):
        v = tk.StringVar(value=self.cur[key])
        ttk.Label(p, text=label).grid(row=row, column=0, sticky="w", pady=4)
        f = ttk.Frame(p)
        f.grid(row=row, column=1, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=v).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Browse...", command=lambda: v.set(filedialog.askopenfilename(
            parent=self.w, filetypes=[("Programs", "*.exe"), ("All files", "*.*")]) or v.get())).pack(
            side="left", padx=4)
        self.v[key] = v

    def collect(self):
        new = dict(self.cur)
        for key, v in self.v.items():
            if isinstance(v, tuple):
                var, mapping = v
                new[key] = next(k for k, lab in mapping.items() if lab == var.get())
            elif isinstance(v, tk.BooleanVar):
                new[key] = v.get()
            else:
                val = v.get().strip()
                if key in config.LIMITS:
                    try:
                        val = int(val)
                    except ValueError:
                        raise ValueError(f"'{val}' is not a whole number") from None
                new[key] = val
        new["formats"] = [f for f, v in self.fmt.items() if v.get()] or ["pdf"]
        for key in ("chrome_path", "chromedriver_path"):
            if new[key] and not os.path.isfile(new[key]):
                raise ValueError(f"File not found: {new[key]}")
        if new["temp_dir"] and not os.path.isdir(new["temp_dir"]):
            raise ValueError(f"Temporary folder not found: {new['temp_dir']}")
        if "{title}" not in new["filename_pattern"] and "{id}" not in new["filename_pattern"]:
            raise ValueError("The file name pattern needs {title} or {id}.")
        try:
            new["filename_pattern"].format(title="t", id="1", date="d")
        except (KeyError, IndexError, ValueError):
            raise ValueError("The file name pattern may only use {title}, {id} and {date}.") from None
        return new

    def save(self):
        try:
            new = self.collect()
        except ValueError as exc:
            messagebox.showerror(APP_NAME, str(exc), parent=self.w)
            return
        self.on_save(config._clean(new))
        self.w.destroy()

    def defaults(self):
        if messagebox.askyesno(APP_NAME, "Put every setting back to its default?", parent=self.w):
            keep = {k: self.cur[k] for k in ("accepted_terms_version", "accepted_terms_at")}
            self.on_save(dict(config.DEFAULTS, **keep))
            self.w.destroy()

    def restore_engine(self):
        if updates.restore_bundled_engine():
            engine._engine_cache.clear()
            messagebox.showinfo(APP_NAME, "The bundled engine is back in use.", parent=self.w)
        else:
            messagebox.showinfo(APP_NAME, "The bundled engine is already in use.", parent=self.w)


class HistoryWindow:
    def __init__(self, root, pal, path):
        w = tk.Toplevel(root)
        w.title(f"History - {APP_NAME}")
        w.configure(bg=pal["bg"])
        cols = ("time", "state", "name", "files")
        tv = ttk.Treeview(w, columns=cols, show="headings")
        for c, wd in zip(cols, (150, 70, 260, 380)):
            tv.heading(c, text=c.title())
            tv.column(c, width=wd, anchor="w")
        tv.pack(fill="both", expand=True, padx=10, pady=10)
        self.entries = {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                lines = fh.readlines()[-500:]
        except OSError:
            lines = []
        for i, line in enumerate(reversed(lines)):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            iid = f"h{i}"
            self.entries[iid] = e
            tv.insert("", "end", iid=iid, values=(e.get("time", ""), e.get("state", ""), e.get("name", ""),
                                                   ", ".join(e.get("files") or []) or e.get("reason", "")))

        def open_first(_e=None):
            from .gui import open_path
            for iid in tv.selection()[:1]:
                files = self.entries[iid].get("files") or []
                if files and not open_path(files[0]):
                    messagebox.showinfo(APP_NAME, "That file is no longer there.", parent=w)
        tv.bind("<Double-1>", open_first)
        b = ttk.Frame(w, padding=(10, 0, 10, 10))
        b.pack(fill="x")

        def clear():
            if messagebox.askyesno(APP_NAME, "Clear the whole history? Downloaded files are not touched.", parent=w):
                try:
                    os.remove(path)
                except OSError:
                    pass
                tv.delete(*tv.get_children())
        ttk.Button(b, text="Clear history", command=clear).pack(side="left")
        ttk.Button(b, text="Close", command=w.destroy).pack(side="right")
        center(w, 900, 480, root)


class UpdateFlow:
    """Checks the engine and app release in a thread, then asks before installing."""

    def __init__(self, app, silent):
        self.app, self.silent = app, silent
        if not silent:
            app.log_line("Checking for updates...")
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        res = {}
        try:
            res["engine"] = updates.fetch_engine()
        except Exception as exc:
            res["engine_err"] = str(exc)
        try:
            res["app"] = updates.check_app_release()
        except Exception as exc:
            res["app_err"] = str(exc)
        self.app.call_soon(lambda: self._done(res))

    def _done(self, res):
        app = self.app
        msgs = []
        if "engine" in res:
            src, url = res["engine"]
            different, changed, bad = updates.compare_engine(src)
            if bad:
                msgs.append(f"The engine on GitHub did not pass the safety check ({bad}), so it was not offered.")
            elif different:
                if messagebox.askyesno(APP_NAME, f"A newer download engine is available on GitHub "
                                                 f"({changed} lines changed).\n\nIt comes from the open-source "
                                                 f"project, not from {AUTHOR}. Install it now?\n\n"
                                                 "You can go back with Settings > Updates > Restore bundled engine."):
                    try:
                        updates.install_engine(src)
                        engine._engine_cache.clear()
                        msgs.append("New engine installed. It is used from the next download.")
                    except (OSError, ValueError) as exc:
                        msgs.append(f"Could not install the engine: {exc}")
            else:
                msgs.append("The download engine is up to date.")
        elif not self.silent:
            msgs.append(f"Engine check failed: {res.get('engine_err')}")
        if "app" in res:
            newer, tag, page = res["app"]
            if newer and page:
                if messagebox.askyesno(APP_NAME, f"{APP_NAME} {tag} is available. Open the download page?"):
                    webbrowser.open(page)
            elif tag is None:
                msgs.append("No published app releases found on GitHub yet.")
            else:
                msgs.append(f"{APP_NAME} is up to date ({APP_VERSION}).")
        elif not self.silent:
            msgs.append(f"App update check failed: {res.get('app_err')}")
        for m in msgs:
            app.log_line(m)
        if msgs and not self.silent:
            messagebox.showinfo(APP_NAME, "\n".join(msgs))
        app._update_status()
