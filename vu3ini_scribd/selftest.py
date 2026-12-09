"""Tools > Run self-test: checks the installation works, offline."""

import base64
import os
import subprocess
import tempfile
import time

from . import config, engine, worker


def run_self_test(settings):
    results = []

    def add(name, ok, detail):
        results.append((name, bool(ok), detail))

    try:
        mod = engine.load_engine()
        add("Engine", True, engine.engine_version_label())
    except Exception as exc:
        add("Engine", False, str(exc))
        return results

    for lib in ("selenium", "pypdf", "docx", "PIL", "lxml", "trio", "websocket", "certifi"):
        try:
            m = __import__(lib)
            add(f"Library {lib}", True, getattr(m, "__version__", "ok"))
        except Exception as exc:
            add(f"Library {lib}", False, str(exc))

    good = mod.parse_scribd_url("https://de.scribd.com/document/123456789/Test-Title")
    bad = mod.parse_scribd_url("https://scribd.com.evil.example/document/1/x")
    add("Link check", bool(good) and bad is None, "accepts Scribd links, refuses lookalikes")

    chrome, driver, note = config.resolve_chrome(settings)
    add("Browser files", bool(chrome) or note.startswith("Chrome installed"), note + (f": {chrome}" if chrome else ""))
    if driver:
        try:
            out = subprocess.run([driver, "--version"], capture_output=True, text=True, timeout=20,
                                 creationflags=worker.CREATE_NO_WINDOW if config.IS_WINDOWS else 0)
            add("ChromeDriver", out.returncode == 0, out.stdout.strip()[:80])
        except (OSError, subprocess.SubprocessError) as exc:
            add("ChromeDriver", False, str(exc))

    for device in ("cpu", "gpu"):
        t0 = time.time()
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            with tempfile.TemporaryDirectory(prefix="vu3ini-selftest-") as prof:
                old = os.environ.get("SCRIBD_HEADLESS")
                os.environ["SCRIBD_HEADLESS"] = "1"
                opts = mod.build_chrome_options(prof)
                if old is None:
                    os.environ.pop("SCRIBD_HEADLESS", None)
                if chrome:
                    opts.binary_location = chrome
                if device == "gpu":
                    opts._arguments = [a for a in opts.arguments if a != "--disable-gpu"] + [
                        "--enable-gpu-rasterization", "--ignore-gpu-blocklist"]
                kw = {"service": Service(executable_path=driver)} if driver else {}
                drv = webdriver.Chrome(options=opts, **kw)
                try:
                    drv.get("data:text/html,<h1>VU3INI self-test</h1><p>Page one</p>")
                    pdf = drv.execute_cdp_cmd("Page.printToPDF", {"printBackground": True})
                    data = base64.b64decode(pdf["data"])
                    ok = data.startswith(b"%PDF")
                finally:
                    drv.quit()
            add(f"Chrome print test ({device.upper()})", ok, f"{len(data)} bytes in {time.time() - t0:.1f}s")
        except Exception as exc:
            add(f"Chrome print test ({device.upper()})", device == "gpu",
                ("GPU path not usable here, the app will use CPU: " if device == "gpu" else "") +
                str(exc).splitlines()[0][:200])

    out = settings.get("output_dir") or config.default_output_dir()
    try:
        os.makedirs(out, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=out, delete=True):
            pass
        add("Output folder", True, out)
    except OSError as exc:
        add("Output folder", False, f"{out}: {exc}")

    gpus = worker.detect_gpus()
    add("NVIDIA GPU", True, ", ".join(gpus) if gpus else "none reported (CPU will be used)")
    return results
