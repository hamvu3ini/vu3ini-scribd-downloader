"""Optional, user-started update checks (engine from GitHub, app release check)."""

import difflib
import json
import os
import re
import shutil
import ssl
import urllib.error
import urllib.request

from . import config, engine
from .texts import APP_RELEASES_API, APP_VERSION

ENGINE_URLS = (
    "https://raw.githubusercontent.com/themrsami/scribd-downloader/main/scribd-downloader.py",
    "https://raw.githubusercontent.com/themrsami/scribd-downloader/master/scribd-downloader.py",
)
ALLOWED_HOSTS = ("raw.githubusercontent.com", "api.github.com")
MAX_BYTES = 5_000_000
TIMEOUT = 20


def _context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _get(url):
    host = re.match(r"https://([^/]+)/", url)
    if not host or host.group(1) not in ALLOWED_HOSTS:
        raise ValueError("update URL not allowed")
    req = urllib.request.Request(url, headers={"User-Agent": f"VU3INI-Scribd-Downloader/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=_context()) as resp:
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("download too large")
    return data


def fetch_engine():
    """Return (source, url) of the newest upstream engine, or raise."""
    last = None
    for url in ENGINE_URLS:
        try:
            return _get(url).decode("utf-8"), url
        except (urllib.error.URLError, OSError, ValueError, UnicodeDecodeError) as exc:
            last = exc
    raise RuntimeError(f"Could not download the engine: {last}")


def compare_engine(new_source):
    """Return (is_different, changed_line_count, reason_if_invalid)."""
    bad = engine.validate_engine_source(new_source)
    with open(engine.engine_path(), "r", encoding="utf-8") as fh:
        current = fh.read()
    if new_source == current:
        return False, 0, bad
    diff = difflib.unified_diff(current.splitlines(), new_source.splitlines(), lineterm="", n=0)
    changed = sum(1 for l in diff if l[:1] in "+-" and not l.startswith(("+++", "---")))
    return True, changed, bad


def install_engine(new_source):
    bad = engine.validate_engine_source(new_source)
    if bad:
        raise ValueError(f"the downloaded engine failed the check: {bad}")
    dest = config.updated_engine_path()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.isfile(dest):
        shutil.copy2(dest, dest + ".previous")
    tmp = dest + ".new"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new_source)
    os.replace(tmp, dest)
    return dest


def restore_bundled_engine():
    dest = config.updated_engine_path()
    removed = False
    for p in (dest, dest + ".previous"):
        if os.path.isfile(p):
            os.remove(p)
            removed = True
    return removed


def _version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)


def check_app_release():
    """Return (newer_available, latest_tag, page_url) or raise RuntimeError."""
    try:
        data = json.loads(_get(APP_RELEASES_API).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False, None, None
        raise RuntimeError(f"GitHub answered {exc.code}") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise RuntimeError(f"Could not reach GitHub: {exc}") from exc
    tag = str(data.get("tag_name") or "")
    page = data.get("html_url") or ""
    if not page.startswith("https://github.com/"):
        page = ""
    return _version_tuple(tag) > _version_tuple(APP_VERSION), tag, page
