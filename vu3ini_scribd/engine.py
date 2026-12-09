"""Loading the upstream scribd-downloader engine and planning jobs."""

import datetime as _dt
import importlib.util
import os
import re

from . import config

REQUIRED_NAMES = ("main", "parse_scribd_url", "plan_downloads", "build_chrome_options",
                  "sanitize_filename", "download_document", "write_docx_file")
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                    *(f"LPT{i}" for i in range(1, 10))}
MAX_BASE_NAME = 120
_engine_cache = {}


def engine_path():
    """Prefer an engine the user updated, if it passes the check; else the bundled one."""
    upd = config.updated_engine_path()
    if os.path.isfile(upd) and validate_engine_source(_read(upd)) is None:
        return upd
    return config.BUNDLED_ENGINE


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def validate_engine_source(source):
    """Return None when the source looks like a usable engine, else a reason."""
    if not source or len(source) > 5_000_000:
        return "empty or too large"
    try:
        compile(source, "scribd-downloader.py", "exec")
    except SyntaxError as exc:
        return f"syntax error on line {exc.lineno}"
    for name in REQUIRED_NAMES:
        if not re.search(rf"^def {name}\(", source, re.M):
            return f"function {name}() is missing"
    return None


def load_engine(path=None):
    path = path or engine_path()
    if path in _engine_cache:
        return _engine_cache[path]
    spec = importlib.util.spec_from_file_location("scribd_engine", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _engine_cache[path] = mod
    return mod


def engine_version_label(path=None):
    path = path or engine_path()
    where = "updated" if path != config.BUNDLED_ENGINE else "bundled"
    try:
        ts = _dt.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d")
    except OSError:
        ts = "?"
    return f"{where} engine ({ts})"


def safe_base_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name or "").strip().strip(".")
    name = re.sub(r"\s+", " ", name)[:MAX_BASE_NAME].rstrip(" .")
    if not name:
        name = "scribd_document"
    if name.split(".")[0].upper() in WINDOWS_RESERVED:
        name = "_" + name
    return name


def split_links(text):
    """Pull candidate links out of pasted text (one per line, or separated by spaces)."""
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.extend(p for p in re.split(r"[\s,;]+", line) if p)
    return out


def plan(links, settings, mod=None, now=None):
    """Validate, de-duplicate and name the jobs.

    Returns (jobs, invalid) where each job has url, doc_id, base_name, out_dir.
    """
    mod = mod or load_engine()
    now = now or _dt.datetime.now()
    out_root = settings.get("output_dir") or config.default_output_dir()
    jobs, invalid = [], []
    seen, used = set(), set()
    for url in links:
        if len(url) > 2048:
            invalid.append(url[:80] + "...")
            continue
        info = mod.parse_scribd_url(url)
        if not info:
            invalid.append(url)
            continue
        if info["doc_id"] in seen:
            continue
        seen.add(info["doc_id"])
        title = info["slug"] or info["doc_id"]
        try:
            date = now.strftime(settings.get("date_format") or "%Y-%m-%d")
        except ValueError:
            date = now.strftime("%Y-%m-%d")
        pattern = settings.get("filename_pattern") or "{title}"
        try:
            raw = pattern.format(title=title, id=info["doc_id"], date=date)
        except (KeyError, IndexError, ValueError):
            raw = title
        base = safe_base_name(raw)
        if base.lower() in used:
            base = safe_base_name(f"{base}-{info['doc_id']}")
        used.add(base.lower())
        out_dir = os.path.join(out_root, base) if settings.get("subfolder_per_document") else out_root
        jobs.append({"url": url, "doc_id": info["doc_id"], "base_name": base, "out_dir": out_dir,
                     "has_secret": bool(info.get("secret_password"))})
    return jobs, invalid


def resolve_existing(job, formats, policy):
    """Apply the overwrite policy. Returns the job (possibly renamed) or None to skip."""
    def exists(base):
        return any(os.path.exists(os.path.join(job["out_dir"], f"{base}.{f}")) for f in formats)
    if policy == "overwrite" or not exists(job["base_name"]):
        return job
    if policy == "skip":
        return None
    n = 2
    while exists(f"{job['base_name']} ({n})") and n < 1000:
        n += 1
    return dict(job, base_name=f"{job['base_name']} ({n})")
