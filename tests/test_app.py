"""Tests for the VU3INI layer: settings, planning, safety checks, updates and full runs."""

import json
import os
import time

import pytest
from docx import Document
from pypdf import PdfReader

from vu3ini_scribd import config, engine, runner, updates, worker
from vu3ini_scribd.texts import TERMS_OF_USE, credits_text


# ---------- settings ----------
def test_settings_defaults_and_clamping():
    s = config.load_settings()
    assert s == config.DEFAULTS
    s["parallel_jobs"] = 99
    s["batch_size"] = -5
    s["device"] = "quantum"
    s["formats"] = ["exe", "pdf"]
    saved = config.save_settings(s)
    assert saved["parallel_jobs"] == 4 and saved["batch_size"] == 1
    assert saved["device"] == "auto" and saved["formats"] == ["pdf"]
    assert config.load_settings() == saved


def test_corrupt_settings_file_falls_back():
    with open(config.settings_path(), "w") as fh:
        fh.write("{not json")
    assert config.load_settings() == config.DEFAULTS


def test_pattern_without_title_or_id_is_reset():
    s = dict(config.DEFAULTS, filename_pattern="{date}")
    assert config._clean(s)["filename_pattern"] == "{title}"


# ---------- planning and names ----------
def S(**kw):
    return {**config.DEFAULTS, "output_dir": "/tmp/out", **kw}


def test_plan_valid_invalid_duplicates():
    links = engine.split_links("""
        https://www.scribd.com/document/111/Report
        # comment
        scribd.com/document/111
        https://de.scribd.com/doc/222/Report
        https://scribd.com.evil.example/document/333/x
        https://notscribd.com/document/444/x
        file:///C:/Windows/win.ini
        http://127.0.0.1:22
        https://www.scribd.com/book/555/x
    """)
    jobs, invalid = engine.plan(links, S())
    assert [j["doc_id"] for j in jobs] == ["111", "222"]
    assert [j["base_name"] for j in jobs] == ["Report", "Report-222"]
    assert len(invalid) == 5


def test_names_are_safe_on_windows():
    assert engine.safe_base_name("..\\..\\Windows\\win.ini") == "_.._Windows_win.ini"
    assert engine.safe_base_name("CON") == "_CON"
    assert engine.safe_base_name("nul.txt") == "_nul.txt"
    assert len(engine.safe_base_name("x" * 500)) == engine.MAX_BASE_NAME
    assert engine.safe_base_name("") == "scribd_document"
    assert engine.safe_base_name("অসম গান & notes") == "অসম গান & notes"


def test_traversal_in_slug_stays_in_folder():
    jobs, _ = engine.plan(["https://www.scribd.com/document/77/..%2F..%2Fevil"], S())
    out = os.path.join(jobs[0]["out_dir"], jobs[0]["base_name"] + ".pdf")
    assert os.path.dirname(os.path.abspath(out)) == os.path.abspath("/tmp/out")


def test_filename_patterns():
    import datetime as dt
    now = dt.datetime(2026, 12, 9, 13, 5)
    jobs, _ = engine.plan(["https://www.scribd.com/document/42/My-Title"],
                          S(filename_pattern="{date}_{title}_{id}", date_format="%Y%m%d"), now=now)
    assert jobs[0]["base_name"] == "20261209_My-Title_42"
    jobs, _ = engine.plan(["https://www.scribd.com/document/42/My-Title"],
                          S(filename_pattern="{title}{bogus}"), now=now)
    assert jobs[0]["base_name"] == "My-Title"


def test_overlong_link_rejected():
    jobs, invalid = engine.plan(["https://www.scribd.com/document/1/" + "a" * 3000], S())
    assert not jobs and invalid


def test_overwrite_policies(tmp_path):
    job = {"base_name": "Doc", "out_dir": str(tmp_path)}
    (tmp_path / "Doc.pdf").write_text("x")
    assert engine.resolve_existing(job, ["pdf"], "overwrite")["base_name"] == "Doc"
    assert engine.resolve_existing(job, ["pdf"], "skip") is None
    assert engine.resolve_existing(job, ["pdf"], "rename")["base_name"] == "Doc (2)"
    assert engine.resolve_existing(job, ["txt"], "skip")["base_name"] == "Doc"


def test_subfolder_per_document():
    jobs, _ = engine.plan(["https://www.scribd.com/document/9/Abc"], S(subfolder_per_document=True))
    assert jobs[0]["out_dir"].endswith(os.path.join("out", "Abc"))


# ---------- safety ----------
def test_image_fetcher_refuses_local_schemes():
    calls = []
    fetch = runner._safe_fetcher(lambda src, t=30: calls.append(src) or b"ok")
    assert fetch("https://example.com/a.png") == b"ok"
    assert fetch("data:image/png;base64,AA==") == b"ok"
    for bad in ("file:///etc/passwd", "C:\\Windows\\win.ini", "ftp://x/y", "javascript:alert(1)"):
        with pytest.raises(ValueError):
            fetch(bad)
    assert len(calls) == 2


def test_secret_password_redacted():
    assert worker.redact("x?secret_password=AbC123&y=1") == "x?secret_password=REDACTED&y=1"


def test_update_hosts_restricted():
    with pytest.raises(ValueError):
        updates._get("https://evil.example.com/scribd-downloader.py")
    with pytest.raises(ValueError):
        updates._get("http://raw.githubusercontent.com/x")


def test_engine_validation():
    good = open(config.BUNDLED_ENGINE, encoding="utf-8").read()
    assert engine.validate_engine_source(good) is None
    assert "syntax" in engine.validate_engine_source("def main(:\n")
    assert "missing" in engine.validate_engine_source("def main():\n    pass\n")
    assert engine.validate_engine_source("") is not None


def test_bad_updated_engine_is_ignored():
    p = config.updated_engine_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write("broken(")
    assert engine.engine_path() == config.BUNDLED_ENGINE
    updates.restore_bundled_engine()
    assert not os.path.exists(p)


def test_install_engine_rejects_invalid():
    with pytest.raises(ValueError):
        updates.install_engine("print('not an engine')")


def test_version_compare():
    assert updates._version_tuple("v1.2.0") > updates._version_tuple("1.0.0")
    assert updates._version_tuple("") == (0,)


def test_device_plan():
    assert worker.device_plan("auto", 0) == ["gpu", "cpu"]
    assert worker.device_plan("cpu", 0) == ["cpu"]
    assert worker.device_plan("gpu", 1) == ["gpu"]
    assert worker.device_plan("both", 0) == ["gpu", "cpu"]
    assert worker.device_plan("both", 1) == ["cpu"]


def test_texts_are_present_and_humanised():
    assert "personal" in TERMS_OF_USE.lower() and "I Agree" in TERMS_OF_USE
    assert "Usama Nazir" in credits_text()
    for t in (TERMS_OF_USE, credits_text()):
        assert "\u2014" not in t  # no em dashes


# ---------- full runs against the mock Scribd server ----------
def run_jobs(links, settings, formats, timeout=240, cancel_after=None):
    worker.RUNNER_MODULE = "tests.mock_runner"
    jobs, invalid = engine.plan(links, settings)
    for i, j in enumerate(jobs):
        j["key"] = f"k{i}"
    mgr = worker.JobManager(settings)
    mgr.start(jobs, formats)
    events, t0 = [], time.time()
    while True:
        kind, key, data = mgr.events.get(timeout=timeout)
        events.append((kind, key, data))
        if cancel_after and kind == "status" and data.get("status") in cancel_after:
            mgr.cancel()
            cancel_after = None
        if kind == "all_done":
            return jobs, events
        assert time.time() - t0 < timeout


def test_e2e_all_formats_cpu(mock_scribd, tmp_path):
    out = tmp_path / "অসম গান & out"
    s = S(output_dir=str(out), device="cpu")
    jobs, ev = run_jobs(["https://www.scribd.com/document/1004/Mock-Doc"], s, ["pdf", "txt", "docx"])
    done = [d for k, _, d in ev if k == "done"]
    assert done, [e for e in ev if e[0] in ("failed", "log")][-15:]
    saved = done[0]["saved"]
    assert set(saved) == {"pdf", "txt", "docx"}
    assert len(PdfReader(saved["pdf"]).pages) == 4
    txt = open(saved["txt"], encoding="utf-8").read()
    assert txt.count("===== Page") == 4 and "অসম গান" in txt and "Mock document page 4" in txt
    paras = " ".join(p.text for p in Document(saved["docx"]).paragraphs)
    assert "Mock document page 1" in paras
    assert any(k == "status" and d.get("status") == "Printing" for k, _, d in ev)


def test_e2e_auto_device_and_parallel_both(mock_scribd, tmp_path):
    s = S(output_dir=str(tmp_path), device="both", parallel_jobs=2)
    links = [f"https://www.scribd.com/document/{n}/Doc-{n}" for n in (1002, 1003, 1005)]
    jobs, ev = run_jobs(links, s, ["pdf"])
    done = {key: d for k, key, d in ev if k == "done"}
    assert len(done) == 3, [e for e in ev if e[0] == "failed"]
    assert {d["device"] for d in done.values()} <= {"GPU", "CPU"}
    for j in jobs:
        assert os.path.isfile(os.path.join(str(tmp_path), j["base_name"] + ".pdf"))


def test_e2e_not_found_fails_cleanly_without_retry(mock_scribd, tmp_path):
    s = S(output_dir=str(tmp_path), device="auto", retries=2, ready_timeout=5)
    jobs, ev = run_jobs(["https://www.scribd.com/document/1404/Gone"], s, ["pdf"])
    failed = [d for k, _, d in ev if k == "failed"]
    assert failed and "not found" in failed[0]["reason"].lower()
    assert not any(k == "log" and "CPU" in d for k, _, d in ev)
    assert not any(k == "log" and "Retrying" in d for k, _, d in ev)
    assert any(f.startswith("scribd-debug-1404") for f in os.listdir(tmp_path))


def test_e2e_debug_files_can_be_turned_off(mock_scribd, tmp_path):
    s = S(output_dir=str(tmp_path), device="cpu", retries=0, ready_timeout=5, keep_debug_files=False)
    run_jobs(["https://www.scribd.com/document/2404/Gone"], s, ["pdf"])
    assert not any(f.startswith("scribd-debug") for f in os.listdir(tmp_path))


def test_e2e_cancel(mock_scribd, tmp_path):
    s = S(output_dir=str(tmp_path), device="cpu", parallel_jobs=1)
    links = [f"https://www.scribd.com/document/{n}/C{n}" for n in (3009, 3008, 3007)]
    jobs, ev = run_jobs(links, s, ["pdf"], cancel_after=("Loading", "Printing"))
    states = [d.get("status") for k, _, d in ev if k == "status"]
    assert "Cancelled" in states
    assert not [d for k, _, d in ev if k == "done"] or len([d for k, _, d in ev if k == "done"]) < 3


def test_e2e_missing_chrome_reports_error(mock_scribd, tmp_path, monkeypatch):
    s = S(output_dir=str(tmp_path), device="cpu", retries=0,
          chrome_path="", chromedriver_path="")
    monkeypatch.setattr(config, "resolve_chrome", lambda st: ("/nonexistent/chrome", "/nonexistent/driver", "x"))
    jobs, ev = run_jobs(["https://www.scribd.com/document/1003/X"], s, ["pdf"], timeout=120)
    failed = [d for k, _, d in ev if k == "failed"]
    assert failed and failed[0]["reason"]


def test_history_json_lines(tmp_path):
    p = tmp_path / "h.jsonl"
    p.write_text(json.dumps({"state": "done"}) + "\nnot json\n")
    lines = [l for l in p.read_text().splitlines() if l.startswith("{")]
    assert json.loads(lines[0])["state"] == "done"


def test_e2e_gpu_out_of_memory_falls_back_to_cpu(mock_scribd, tmp_path, monkeypatch):
    monkeypatch.setenv("MOCK_FAIL_GPU", "1")
    s = S(output_dir=str(tmp_path), device="auto", retries=0)
    jobs, ev = run_jobs(["https://www.scribd.com/document/1002/Gpu-Test"], s, ["pdf"])
    done = [d for k, _, d in ev if k == "done"]
    assert done and done[0]["device"] == "CPU"
    assert any(k == "log" and "switching to CPU" in d for k, _, d in ev)


def test_e2e_gpu_only_has_no_fallback(mock_scribd, tmp_path, monkeypatch):
    monkeypatch.setenv("MOCK_FAIL_GPU", "1")
    s = S(output_dir=str(tmp_path), device="gpu", retries=0)
    jobs, ev = run_jobs(["https://www.scribd.com/document/1002/Gpu-Only"], s, ["pdf"])
    assert [d for k, _, d in ev if k == "failed"]
