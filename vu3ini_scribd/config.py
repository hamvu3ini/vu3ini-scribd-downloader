"""Paths and user settings (JSON in %APPDATA%)."""

import json
import os
import sys
import tempfile

from .texts import APP_NAME

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(PKG_DIR)              # ...\app
INSTALL_DIR = os.path.dirname(APP_DIR)          # install root
ASSETS_DIR = os.path.join(APP_DIR, "assets")
BUNDLED_ENGINE = os.path.join(APP_DIR, "engine", "scribd-downloader.py")
EXTENSION_DIR = os.path.join(APP_DIR, "extension")
LICENSES_DIR = os.path.join(INSTALL_DIR, "licenses")
IS_WINDOWS = sys.platform.startswith("win")
_CHROME_ROOT = os.environ.get("VU3INI_CHROME_ROOT") or os.path.join(INSTALL_DIR, "chrome")
if IS_WINDOWS:
    BUNDLED_CHROME = os.path.join(_CHROME_ROOT, "chrome-win64", "chrome.exe")
    BUNDLED_DRIVER = os.path.join(_CHROME_ROOT, "chromedriver-win64", "chromedriver.exe")
else:  # used only for testing on Linux
    BUNDLED_CHROME = os.path.join(_CHROME_ROOT, "chrome-linux64", "chrome")
    BUNDLED_DRIVER = os.path.join(_CHROME_ROOT, "chromedriver-linux64", "chromedriver")
CHROME_VERSION = "158.0.8127.91"


def _chromedriver_from_package():
    return BUNDLED_DRIVER if os.path.isfile(BUNDLED_DRIVER) else ""


def user_data_dir():
    if IS_WINDOWS:
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def local_data_dir():
    if IS_WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or user_data_dir()
        path = os.path.join(base, APP_NAME)
    else:
        path = os.path.join(user_data_dir(), "local")
    os.makedirs(path, exist_ok=True)
    return path


def updated_engine_path():
    return os.path.join(local_data_dir(), "engine", "scribd-downloader.py")


def default_output_dir():
    home = os.path.expanduser("~")
    for name in ("Downloads", "Documents"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            return os.path.join(p, "Scribd Downloads")
    return os.path.join(home, "Scribd Downloads")


DEVICE_CHOICES = {
    "auto": "Auto: NVIDIA/other GPU first, fall back to CPU",
    "cpu": "CPU only (software rendering)",
    "gpu": "GPU only (hardware acceleration)",
    "both": "Both at once: split parallel jobs between GPU and CPU",
}
FILENAME_PATTERNS = ["{title}", "{title}_{id}", "{date}_{title}", "{id}_{title}", "{title}_{date}"]
DATE_FORMATS = ["%Y-%m-%d", "%Y%m%d", "%d-%m-%Y", "%Y-%m-%d_%H%M", "%d %b %Y"]
LOG_TIME_FORMATS = ["%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%I:%M:%S %p", "%d-%m-%Y %H:%M:%S", "(none)"]
OVERWRITE_CHOICES = {"rename": "Keep both (add a number)", "overwrite": "Overwrite", "skip": "Skip the document"}
THEMES = ["VU3INI Light", "VU3INI Dark", "High Contrast"]

DEFAULTS = {
    "output_dir": "",
    "formats": ["pdf"],
    "filename_pattern": "{title}",
    "date_format": "%Y-%m-%d",
    "overwrite": "rename",
    "subfolder_per_document": False,
    "open_folder_when_done": True,
    "sound_when_done": True,
    "keep_history": True,
    "keep_debug_files": True,
    "confirm_exit_while_busy": True,
    "device": "auto",
    "parallel_jobs": 1,
    "show_browser": False,
    "chrome_path": "",
    "chromedriver_path": "",
    "temp_dir": "",
    "batch_size": 8,
    "page_load_concurrency": 8,
    "page_load_timeout": 120,
    "ready_timeout": 30,
    "cdp_timeout": 600,
    "render_settle_timeout": 30,
    "retries": 1,
    "theme": "VU3INI Light",
    "font_family": "Segoe UI",
    "font_size": 10,
    "log_font_family": "Consolas",
    "log_font_size": 9,
    "log_time_format": "%H:%M:%S",
    "check_updates_on_start": False,
    "accepted_terms_version": "",
    "accepted_terms_at": "",
    "window_geometry": "",
}

LIMITS = {
    "parallel_jobs": (1, 4),
    "batch_size": (1, 64),
    "page_load_concurrency": (1, 32),
    "page_load_timeout": (10, 3600),
    "ready_timeout": (5, 600),
    "cdp_timeout": (60, 7200),
    "render_settle_timeout": (5, 600),
    "retries": (0, 5),
    "font_size": (7, 20),
    "log_font_size": (7, 20),
}


def settings_path():
    return os.path.join(user_data_dir(), "settings.json")


def _clean(data):
    s = dict(DEFAULTS)
    if not isinstance(data, dict):
        return s
    for key, default in DEFAULTS.items():
        if key not in data:
            continue
        val = data[key]
        if isinstance(default, bool):
            s[key] = bool(val)
        elif isinstance(default, int):
            try:
                val = int(val)
            except (TypeError, ValueError):
                continue
            lo, hi = LIMITS.get(key, (val, val))
            s[key] = min(max(val, lo), hi)
        elif isinstance(default, list):
            if isinstance(val, list):
                s[key] = [v for v in val if v in ("pdf", "txt", "docx")] or ["pdf"]
        else:
            s[key] = str(val)[:1024]
    if s["device"] not in DEVICE_CHOICES:
        s["device"] = "auto"
    if s["overwrite"] not in OVERWRITE_CHOICES:
        s["overwrite"] = "rename"
    if s["theme"] not in THEMES:
        s["theme"] = "VU3INI Light"
    if "{title}" not in s["filename_pattern"] and "{id}" not in s["filename_pattern"]:
        s["filename_pattern"] = "{title}"
    return s


def load_settings():
    try:
        with open(settings_path(), "r", encoding="utf-8") as fh:
            return _clean(json.load(fh))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(settings):
    clean = _clean(settings)
    path = settings_path()
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(clean, fh, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return clean


def resolve_chrome(settings):
    """Return (chrome_binary or '', chromedriver or '', note)."""
    chrome = settings.get("chrome_path") or ""
    driver = settings.get("chromedriver_path") or ""
    if chrome and not os.path.isfile(chrome):
        chrome = ""
    if driver and not os.path.isfile(driver):
        driver = ""
    if not chrome and os.path.isfile(BUNDLED_CHROME):
        chrome = BUNDLED_CHROME
        if not driver:
            driver = _chromedriver_from_package()
        return chrome, driver, "bundled Chrome for Testing"
    if chrome:
        return chrome, driver, "custom Chrome"
    # Nothing bundled: let Selenium find the installed Chrome (may need internet for the driver).
    return "", driver, "Chrome installed on this PC"
