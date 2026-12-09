"""Runs download jobs in child processes, one per document, off the UI thread."""

import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

from . import config

CREATE_NO_WINDOW = 0x08000000
RUNNER_MODULE = "vu3ini_scribd.runner"
RE_TOTAL = re.compile(r"Viewer ready: (\d+) page")
RE_PAGE = re.compile(r"^\s*Page (\d+)/(\d+)")
RE_BATCH = re.compile(r"Loading page batch (\d+)-(\d+)/(\d+)")
RE_SAVED = re.compile(r"^VU3INI-SAVED (\w+) (.+)$")
RE_SECRET = re.compile(r"(secret_password=)[^&#\s]*")
GPU_FAILURE_HINTS = ("gpu", "out of memory", "oom", "crashed", "session deleted", "not reachable",
                     "devtoolsactiveport", "renderer", "disconnected")
NO_RETRY_HINTS = ("not found", "bot check", "access denied", "secret_password", "private",
                  "not a valid scribd", "login")


def redact(text):
    return RE_SECRET.sub(r"\1REDACTED", text or "")


def short_reason(tail, code):
    """One readable line for the queue: prefer the engine's 'Reason:' text."""
    lines = [l.strip() for l in (tail or "").splitlines() if l.strip()]
    for l in reversed(lines):
        if "Reason:" in l:
            return l.split("Reason:", 1)[1].strip()[:300]
    for l in reversed(lines):
        if "fail" in l.lower() or "error" in l.lower():
            return l.replace("Export failed:", "").strip()[:300]
    return lines[-1][:300] if lines else f"exit code {code}"


def python_executable():
    exe = sys.executable or "python"
    if config.IS_WINDOWS and os.path.basename(exe).lower() == "pythonw.exe":
        cand = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.isfile(cand):
            return cand
    return exe


def detect_gpus():
    """Best-effort NVIDIA detection through nvidia-smi. Returns a list of names."""
    smi = shutil.which("nvidia-smi")
    if not smi and config.IS_WINDOWS:
        cand = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe")
        smi = cand if os.path.isfile(cand) else None
    if not smi:
        return []
    try:
        out = subprocess.run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=6,
                             creationflags=CREATE_NO_WINDOW if config.IS_WINDOWS else 0)
    except (OSError, subprocess.SubprocessError):
        return []
    return [l.strip() for l in out.stdout.splitlines() if l.strip()]


def device_plan(device, worker_index):
    if device == "cpu":
        return ["cpu"]
    if device == "gpu":
        return ["gpu"]
    if device == "both":
        return ["gpu", "cpu"] if worker_index % 2 == 0 else ["cpu"]
    return ["gpu", "cpu"]  # auto


def build_env(settings, device):
    env = dict(os.environ)
    chrome, driver, _ = config.resolve_chrome(settings)
    env.update({
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUNBUFFERED": "1",
        "PYTHONPATH": config.APP_DIR,
        "SCRIBD_HEADLESS": "0" if settings.get("show_browser") else "1",
        "SCRIBD_EXPORT_BATCH_SIZE": str(settings["batch_size"]),
        "SCRIBD_PAGE_LOAD_CONCURRENCY": str(settings["page_load_concurrency"]),
        "SCRIBD_PAGE_LOAD_TIMEOUT": str(settings["page_load_timeout"]),
        "SCRIBD_DOCUMENT_READY_TIMEOUT": str(settings["ready_timeout"]),
        "SCRIBD_CDP_TIMEOUT": str(settings["cdp_timeout"]),
        "SCRIBD_RENDER_SETTLE_TIMEOUT": str(settings["render_settle_timeout"]),
        "VU3INI_DEVICE": device,
        "VU3INI_CHROME": chrome,
        "VU3INI_CHROMEDRIVER": driver,
        "SE_OFFLINE": "true" if chrome and driver else "false",
        "VU3INI_KEEP_DEBUG": "1" if settings.get("keep_debug_files", True) else "0",
    })
    tmp = settings.get("temp_dir") or ""
    if tmp and os.path.isdir(tmp):
        env["TMP"] = env["TEMP"] = env["TMPDIR"] = tmp
    return env


class JobManager:
    """Queue of jobs processed by N worker threads; events go to self.events."""

    def __init__(self, settings):
        self.settings = settings
        self.events = queue.Queue()
        self.jobs = queue.Queue()
        self._procs = {}
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._threads = []
        self.running = False

    def start(self, jobs, formats):
        self._cancel.clear()
        for j in jobs:
            self.jobs.put(j)
        n = max(1, min(self.settings["parallel_jobs"], len(jobs)))
        self.running = True
        self._threads = [threading.Thread(target=self._worker, args=(i, formats), daemon=True)
                         for i in range(n)]
        for t in self._threads:
            t.start()
        threading.Thread(target=self._join_all, daemon=True).start()

    def _join_all(self):
        for t in self._threads:
            t.join()
        self.running = False
        self.events.put(("all_done", None, None))

    def cancel(self):
        self._cancel.set()
        while True:
            try:
                job = self.jobs.get_nowait()
                self.events.put(("status", job["key"], {"status": "Cancelled"}))
            except queue.Empty:
                break
        with self._lock:
            procs = list(self._procs.values())
        for p in procs:
            self._kill(p)

    @staticmethod
    def _kill(proc):
        if proc.poll() is not None:
            return
        try:
            if config.IS_WINDOWS:
                taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
                subprocess.run([taskkill, "/PID", str(proc.pid), "/T", "/F"],
                               capture_output=True, timeout=15, creationflags=CREATE_NO_WINDOW)
            else:
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        except (OSError, subprocess.SubprocessError):
            pass

    def _worker(self, index, formats):
        while not self._cancel.is_set():
            try:
                job = self.jobs.get_nowait()
            except queue.Empty:
                return
            self._run_job(job, formats, index)

    def _run_job(self, job, formats, index):
        key = job["key"]
        devices = device_plan(self.settings["device"], index)
        retries = self.settings["retries"]
        attempt = 0
        started = time.time()
        while not self._cancel.is_set():
            device = devices[0]
            self.events.put(("status", key, {"status": "Starting", "device": device.upper()}))
            code, tail, saved = self._spawn(job, formats, device)
            if self._cancel.is_set():
                self.events.put(("status", key, {"status": "Cancelled"}))
                return
            if code == 0 and saved:
                self.events.put(("done", key, {"saved": saved, "device": device.upper(),
                                               "seconds": time.time() - started}))
                return
            low = tail.lower()
            final = any(h in low for h in NO_RETRY_HINTS)   # e.g. not found: no point retrying
            if not final and device == "gpu" and len(devices) > 1 and any(h in low for h in GPU_FAILURE_HINTS):
                self.events.put(("log", key, "GPU attempt failed, switching to CPU rendering."))
                devices = devices[1:]
                continue
            if not final and attempt < retries:
                attempt += 1
                self.events.put(("log", key, f"Retrying ({attempt}/{retries})..."))
                time.sleep(2)
                continue
            if not final and device == "gpu" and len(devices) > 1:
                self.events.put(("log", key, "Trying once more on CPU."))
                devices = devices[1:]
                continue
            self.events.put(("failed", key, {"reason": short_reason(tail, code), "device": device.upper()}))
            return

    def _spawn(self, job, formats, device):
        key = job["key"]
        cmd = [python_executable(), "-m", RUNNER_MODULE, "--url", job["url"],
               "--out", job["out_dir"], "--name", job["base_name"], "--formats", ",".join(formats)]
        try:
            os.makedirs(job["out_dir"], exist_ok=True)
            proc = subprocess.Popen(
                cmd, cwd=config.APP_DIR, env=build_env(self.settings, device),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=CREATE_NO_WINDOW if config.IS_WINDOWS else 0)
        except OSError as exc:
            return 1, f"Could not start the download process: {exc}", {}
        with self._lock:
            self._procs[key] = proc
        tail, saved, total = [], {}, 0
        try:
            for line in proc.stdout:
                line = redact(line.rstrip("\r\n"))
                if not line:
                    continue
                tail.append(line)
                if len(tail) > 60:
                    tail = tail[-60:]
                m = RE_SAVED.match(line)
                if m:
                    saved[m.group(1)] = m.group(2)
                    continue
                self.events.put(("log", key, line))
                m = RE_TOTAL.search(line)
                if m:
                    total = int(m.group(1))
                    self.events.put(("status", key, {"status": "Loading", "pages": total, "done_pages": 0}))
                    continue
                m = RE_PAGE.match(line)
                if m:
                    self.events.put(("status", key, {"status": "Printing", "pages": int(m.group(2)),
                                                     "done_pages": int(m.group(1))}))
                    continue
                m = RE_BATCH.search(line)
                if m and "pdf" not in formats:
                    self.events.put(("status", key, {"status": "Reading", "pages": int(m.group(3)),
                                                     "done_pages": int(m.group(2))}))
                elif "Merging" in line:
                    self.events.put(("status", key, {"status": "Merging"}))
                elif "Building DOCX" in line:
                    self.events.put(("status", key, {"status": "Writing DOCX"}))
            proc.wait()
        finally:
            with self._lock:
                self._procs.pop(key, None)
        return proc.returncode, "\n".join(tail), saved
