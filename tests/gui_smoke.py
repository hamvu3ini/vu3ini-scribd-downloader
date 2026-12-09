"""Drive the real GUI under Xvfb: splash, a mock download, settings, help search, about.
Takes screenshots into argv[1]. Exits non-zero on any failure."""

import os
import subprocess
import sys
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

import mock_scribd  # noqa: E402
from vu3ini_scribd import config, gui, splash, worker  # noqa: E402

worker.RUNNER_MODULE = "tests.mock_runner"
failures = []


def shot(name):
    time.sleep(0.4)
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        failures.append(msg)


# mock server
import socket  # noqa: E402
d = OUT
cert, key = os.path.join(d, "c.pem"), os.path.join(d, "k.pem")
subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj",
                "/CN=www.scribd.com", "-keyout", key, "-out", cert], check=True, capture_output=True)
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
mock_scribd.serve(port, cert, key)
os.environ["MOCK_SCRIBD_PORT"] = str(port)

gui.setup_logging()
settings = config.load_settings()
settings["output_dir"] = os.path.join(OUT, "downloads")
settings["open_folder_when_done"] = False
settings["formats"] = ["pdf", "txt", "docx"]
root = tk.Tk()
root.withdraw()

# Splash: size must be 4 x 3 inches; click OK through the button.
def press_ok():
    wins = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
    check(len(wins) == 1, "splash window shown")
    w = wins[0]
    inch = w.winfo_fpixels("1i")
    check(abs(w.winfo_width() - 4 * inch) <= 2 and abs(w.winfo_height() - 3 * inch) <= 2,
          f"splash is 4x3 inch ({w.winfo_width()}x{w.winfo_height()} px at {inch:.0f} dpi)")
    shot("01_splash")
    w.protocol_ok = None
    # Window manager close must NOT close it
    w.event_generate("<Escape>")
    root.update()
    check(w.winfo_exists(), "splash stays open until OK")
    btns = [c for c in w.winfo_children()[0].winfo_children() if isinstance(c, tk.Button)]
    ok = [b for b in btns if "Agree" in b.cget("text")][0]
    ok.invoke()

root.after(800, press_ok)
agreed = splash.show_splash(root)
check(agreed, "I Agree returns True")

app = gui.App(root, settings)
root.deiconify()
root.geometry("1180x800+0+0")
root.update()
app.links.text.insert("1.0", "https://www.scribd.com/document/1003/Mock-One\n"
                             "https://www.scribd.com/document/1404/Missing-Doc\n"
                             "https://evil.example.com/document/1/x\n"
                             "https://www.scribd.com/document/1003/Duplicate\n")
root.update()
shot("02_main_ready")
app.start()
t0 = time.time()
while app.mgr and (app.mgr.running or not app.mgr.events.empty()) and time.time() - t0 < 180:
    root.update()
    time.sleep(0.05)
    if 1.5 < time.time() - t0 < 1.6:
        shot("03_main_running")
for _ in range(40):
    root.update()
    time.sleep(0.05)
shot("04_main_finished")
states = {r["base_name"]: r.get("state") for r in app.rows.values()}
check(states.get("Mock-One") == "done", f"mock document saved ({states})")
check(states.get("Missing-Doc") == "failed", "missing document reported as failed")
check(len(states) == 2, "invalid and duplicate links skipped")
check(os.path.isfile(os.path.join(settings["output_dir"], "Mock-One.docx")), "DOCX written")

# Settings window
app.open_settings()
root.update()
shot("05_settings")
sw = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
nb = [c for c in sw.winfo_children() if c.winfo_class() == "TNotebook"][0]
for i in range(len(nb.tabs())):
    nb.select(i)
    root.update()
    shot(f"06_settings_tab{i}")
sw.destroy()

# Help search
from vu3ini_scribd.dialogs import HelpWindow  # noqa: E402
from vu3ini_scribd.helpdoc import HELP  # noqa: E402
hw = HelpWindow(root, app.pal, HELP)
hw.q.set("GPU")
root.update()
check("match" in hw.hits.cget("text") and not hw.hits.cget("text").startswith("0"), f"help search finds GPU ({hw.hits.cget('text')})")
shot("07_help_search")
hw.w.destroy()

app.open_about()
root.update()
aw = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
texts = []
def walk(w):
    for c in w.winfo_children():
        try:
            texts.append(str(c.cget("text")))
        except tk.TclError:
            pass
        walk(c)
walk(aw)
check(any(config_email in t for t in texts for config_email in ["hamvu3ini@gmail.com"]), "About shows contact email")
shot("08_about")
aw.destroy()

# self-test (runs Chrome print checks on CPU and GPU)
gui.messagebox.showinfo = lambda *a, **k: None
app.self_test()
t0 = time.time()
while time.time() - t0 < 120:
    root.update(); time.sleep(0.05)
    tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
    if tops:
        break
st = tops[-1] if tops else None
body = ""
if st:
    for c in st.winfo_children():
        for cc in c.winfo_children():
            if isinstance(cc, tk.Text):
                body = cc.get("1.0", "end")
print(body)
check("PASS  Chrome print test (CPU)" in body, "self-test CPU print works")
check("FAIL" not in body, "self-test has no failures")
shot("08b_selftest")
if st:
    st.destroy()

# theme switch
app._settings_saved(dict(app.s, theme="VU3INI Dark"))
root.update()
for w in root.winfo_children():
    if isinstance(w, tk.Toplevel):
        w.destroy()
shot("09_dark_theme")
root.destroy()
print("FAILURES:", failures)
sys.exit(1 if failures else 0)
