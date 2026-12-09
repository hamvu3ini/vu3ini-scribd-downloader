"""Start screen: 4 x 3 inch, rounded, credits and terms. Closes only on OK / I Agree."""

import tkinter as tk
from tkinter import ttk

from . import config
from .texts import APP_VERSION, AUTHOR, CALLSIGN, EMAIL, TERMS_OF_USE, credits_text
from .ui_common import load_image

KEY = "#FF00FE"           # transparent colour key for the rounded corners (Windows)
BLUE, RED, INK, PAPER = "#1F68AA", "#D23A2E", "#111111", "#FFFFFF"


def _round_rect(cv, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, splinesteps=24, **kw)


def show_splash(root):
    """Show the splash modally. Returns True if the user agreed."""
    result = {"ok": False}
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    inch = win.winfo_fpixels("1i")
    W, H = int(round(4 * inch)), int(round(3 * inch))
    rad = int(0.16 * inch)
    sx, sy = win.winfo_screenwidth(), win.winfo_screenheight()
    win.geometry(f"{W}x{H}+{(sx - W) // 2}+{(sy - H) // 2}")
    rounded = config.IS_WINDOWS
    if rounded:
        try:
            win.configure(bg=KEY)
            win.attributes("-transparentcolor", KEY)
        except tk.TclError:
            rounded = False
    cv = tk.Canvas(win, width=W, height=H, highlightthickness=0, bd=0, bg=KEY if rounded else PAPER)
    cv.pack(fill="both", expand=True)
    _round_rect(cv, 1, 1, W - 2, H - 2, rad, fill=PAPER, outline=BLUE, width=3)
    cv.create_line(rad, H - int(0.36 * inch), W - rad, H - int(0.36 * inch), fill="#DDE6EF")

    pad = int(0.12 * inch)
    logo_d = int(0.92 * inch)
    win._logo = load_image("logo_round_256.png", (logo_d, logo_d))
    if win._logo:
        cv.create_image(pad, pad, image=win._logo, anchor="nw")
    tx = pad + logo_d + int(0.1 * inch)
    fam = "Segoe UI"
    cv.create_text(tx, pad + 2, anchor="nw", text="VU3INI", fill=BLUE, font=(fam, 9, "bold"))
    cv.create_text(tx, pad + int(0.17 * inch), anchor="nw", width=W - tx - pad,
                   text="Scribd Downloader", fill=INK, font=(fam, 15, "bold"))
    cv.create_text(tx, pad + int(0.47 * inch), anchor="nw", text=f"Version {APP_VERSION}",
                   fill="#5F6B76", font=(fam, 7))
    cv.create_text(tx, pad + int(0.61 * inch), anchor="nw", text=f"{AUTHOR}, {CALLSIGN}",
                   fill=INK, font=(fam, 8, "bold"))
    cv.create_text(tx, pad + int(0.76 * inch), anchor="nw", text=EMAIL, fill=RED, font=(fam, 8))

    box_top = pad + logo_d + int(0.06 * inch)
    box_h = H - box_top - int(0.42 * inch)
    frame = tk.Frame(cv, bg=PAPER, highlightthickness=1, highlightbackground="#C9D6E3")
    txt = tk.Text(frame, wrap="word", font=(fam, 7), bg="#FBFCFE", fg=INK, relief="flat",
                  padx=5, pady=3, cursor="arrow")
    sb = ttk.Scrollbar(frame, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=sb.set)
    txt.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    txt.tag_configure("h", font=(fam, 8, "bold"), foreground=BLUE, spacing1=2, spacing3=2)
    txt.tag_configure("b", font=(fam, 7, "bold"))
    txt.insert("end", "Thanks to the creators\n", "h")
    txt.insert("end", credits_text() + "\n\n")
    txt.insert("end", "Terms of Use (please read)\n", "h")
    txt.insert("end", TERMS_OF_USE)
    txt.configure(state="disabled")
    cv.create_window(pad, box_top, anchor="nw", window=frame, width=W - 2 * pad, height=box_h)

    cv.create_text(pad, H - int(0.19 * inch), anchor="w", width=int(2.25 * inch), fill="#5F6B76",
                   font=(fam, 6), text="By clicking I Agree (OK) you accept the Terms of Use: "
                                        "personal use only, at your own responsibility.")

    def agree(_e=None):
        result["ok"] = True
        win.destroy()

    def decline(_e=None):
        result["ok"] = False
        win.destroy()

    ok = tk.Button(cv, text="I Agree (OK)", command=agree, bg=BLUE, fg="white", activebackground=RED,
                   activeforeground="white", relief="flat", font=(fam, 8, "bold"), padx=8, pady=1,
                   cursor="hand2")
    no = tk.Button(cv, text="Decline", command=decline, bg="#E9EEF3", fg=INK, relief="flat",
                   font=(fam, 8), padx=6, pady=1, cursor="hand2")
    cv.create_window(W - pad, H - int(0.19 * inch), anchor="e", window=ok)
    cv.create_window(W - pad - int(1.02 * inch), H - int(0.19 * inch), anchor="e", window=no)

    # Let the user drag the borderless window.
    drag = {}
    cv.bind("<ButtonPress-1>", lambda e: drag.update(x=e.x, y=e.y))
    cv.bind("<B1-Motion>", lambda e: win.geometry(
        f"+{win.winfo_x() + e.x - drag.get('x', 0)}+{win.winfo_y() + e.y - drag.get('y', 0)}"))
    win.protocol("WM_DELETE_WINDOW", lambda: None)   # closes only through the buttons
    ok.focus_set()
    win.grab_set()
    root.wait_window(win)
    return result["ok"]
