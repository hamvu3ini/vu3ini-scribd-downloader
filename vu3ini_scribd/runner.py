"""Child process that runs one download with the upstream engine.

Usage: python -m vu3ini_scribd.runner --url URL --out DIR --name BASE --formats pdf,docx
Settings arrive as environment variables set by the app (SCRIBD_* for the engine,
VU3INI_* for this shim). Output goes to stdout, which the app reads line by line.
"""

import argparse
import os
import sys
from urllib.parse import urlparse

GPU_ARGS = ["--enable-gpu-rasterization", "--ignore-gpu-blocklist", "--enable-zero-copy"]


def _safe_fetcher(original):
    """Only fetch http(s) and data: image URLs (no file://, ftp:// or local paths)."""
    def fetch(src, timeout_seconds=30):
        src = (src or "").strip()
        if src.startswith("data:"):
            return original(src, timeout_seconds)
        scheme = urlparse(src).scheme.lower()
        if scheme not in ("http", "https"):
            raise ValueError(f"refused image URL scheme: {scheme or 'none'}")
        return original(src, timeout_seconds)
    return fetch


def patch_engine(mod, device, chrome, driver):
    from selenium.webdriver.chrome.service import Service

    original_options = mod.build_chrome_options

    def build_options(profile_dir):
        opts = original_options(profile_dir)
        if chrome:
            opts.binary_location = chrome
        if device == "gpu":
            args = [a for a in opts.arguments if a != "--disable-gpu"]
            opts._arguments = args + GPU_ARGS
        return opts

    mod.build_chrome_options = build_options

    real_chrome = mod.webdriver.Chrome

    class _Webdriver:
        @staticmethod
        def Chrome(options=None, **kw):
            if driver and "service" not in kw:
                kw["service"] = Service(executable_path=driver)
            return real_chrome(options=options, **kw)

    mod.webdriver = _Webdriver

    if os.environ.get("VU3INI_KEEP_DEBUG", "1") == "0":
        original_diag = mod.diagnose_load_failure

        def diagnose(drv, debug_basename=None):
            return original_diag(drv, None)
        mod.diagnose_load_failure = diagnose

    safe = _safe_fetcher(mod.fetch_image_bytes)
    mod.fetch_image_bytes = safe
    if mod.write_docx_file.__defaults__:
        mod.write_docx_file.__defaults__ = (safe,)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--formats", default="pdf")
    p.add_argument("--engine", default="")
    a = p.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

    device = os.environ.get("VU3INI_DEVICE", "cpu")
    chrome = os.environ.get("VU3INI_CHROME", "")
    driver = os.environ.get("VU3INI_CHROMEDRIVER", "")

    from vu3ini_scribd import engine as eng
    mod = eng.load_engine(a.engine or None)
    patch_engine(mod, device, chrome, driver)

    info = mod.parse_scribd_url(a.url)
    if not info:
        print("Error: not a valid Scribd document link.")
        return 2
    formats = [f for f in a.formats.split(",") if f in mod.SUPPORTED_FORMATS] or ["pdf"]
    os.makedirs(a.out, exist_ok=True)
    job = {"url": a.url, "info": info, "base_name": eng.safe_base_name(a.name)}
    print(f"VU3INI: device={device} chrome={'bundled/custom' if chrome else 'system'}")
    try:
        saved = mod.download_document(job, formats, a.out)
    except KeyboardInterrupt:
        print("Cancelled.")
        return 130
    except Exception as error:  # report every failure as one clear line for the app
        lines = [l.strip() for l in str(error).splitlines() if l.strip()] or [type(error).__name__]
        for extra in lines[1:8]:
            print(f"  {extra}")
        reason = next((l.split(":", 1)[1].strip() for l in lines if l.startswith("Reason:")), "")
        summary = lines[0] + (f" Reason: {reason}" if reason else "")
        print(f"Export failed: {type(error).__name__}: {summary}")
        return 1
    for fmt, path in saved.items():
        print(f"VU3INI-SAVED {fmt} {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
