"""Shared Tk helpers: images, themes, scrolled text."""

import os
import tkinter as tk
from tkinter import ttk

from . import config

PALETTES = {
    "VU3INI Light": dict(bg="#F4F7FB", panel="#FFFFFF", fg="#1E2A36", muted="#5F6B76", accent="#1F68AA",
                         accent_fg="#FFFFFF", accent2="#D23A2E", border="#C9D6E3", select="#D6E6F5",
                         entry="#FFFFFF", ok="#1E7B34", bad="#B3261E", logbg="#FBFCFE"),
    "VU3INI Dark": dict(bg="#1B2129", panel="#232B35", fg="#E6EDF3", muted="#9AA7B4", accent="#4A92D6",
                        accent_fg="#FFFFFF", accent2="#E0594E", border="#3A4654", select="#2F4A66",
                        entry="#151A20", ok="#5CC27A", bad="#FF7B72", logbg="#151A20"),
    "High Contrast": dict(bg="#000000", panel="#000000", fg="#FFFFFF", muted="#FFFF00", accent="#FFFF00",
                          accent_fg="#000000", accent2="#00FFFF", border="#FFFFFF", select="#0000AA",
                          entry="#000000", ok="#00FF00", bad="#FF5555", logbg="#000000"),
}


def load_image(name, size):
    """Load an asset PNG resized to size (w, h). Returns a PhotoImage or None."""
    path = os.path.join(config.ASSETS_DIR, name)
    try:
        from PIL import Image, ImageTk
        im = Image.open(path).convert("RGBA")
        im.thumbnail(size, Image.LANCZOS)
        return ImageTk.PhotoImage(im)
    except Exception:
        try:
            img = tk.PhotoImage(file=path)
            factor = max(1, img.width() // max(1, size[0]))
            return img.subsample(factor, factor)
        except tk.TclError:
            return None


def apply_theme(root, settings):
    pal = PALETTES.get(settings.get("theme"), PALETTES["VU3INI Light"])
    family = settings.get("font_family") or "Segoe UI"
    size = settings.get("font_size") or 10
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    base = (family, size)
    for cls in ("*Text.Font", "*Listbox.Font", "*Menu.Font", "*TCombobox*Listbox.Font"):
        root.option_add(cls, base)
    root.configure(bg=pal["bg"])
    style.configure(".", background=pal["bg"], foreground=pal["fg"], font=base,
                    fieldbackground=pal["entry"], bordercolor=pal["border"], lightcolor=pal["bg"],
                    darkcolor=pal["border"], troughcolor=pal["panel"], insertcolor=pal["fg"])
    style.configure("TFrame", background=pal["bg"])
    style.configure("Panel.TFrame", background=pal["panel"])
    style.configure("TLabel", background=pal["bg"], foreground=pal["fg"])
    style.configure("Muted.TLabel", foreground=pal["muted"])
    style.configure("Title.TLabel", font=(family, size + 6, "bold"), foreground=pal["fg"])
    style.configure("Sub.TLabel", font=(family, size - 1), foreground=pal["muted"])
    style.configure("TLabelframe", background=pal["bg"], bordercolor=pal["border"])
    style.configure("TLabelframe.Label", background=pal["bg"], foreground=pal["accent"],
                    font=(family, size, "bold"))
    style.configure("TCheckbutton", background=pal["bg"], foreground=pal["fg"])
    style.map("TCheckbutton", background=[("active", pal["bg"])])
    style.configure("TRadiobutton", background=pal["bg"], foreground=pal["fg"])
    style.map("TRadiobutton", background=[("active", pal["bg"])])
    style.configure("TButton", padding=(10, 4), background=pal["panel"], foreground=pal["fg"])
    style.map("TButton", background=[("active", pal["select"]), ("disabled", pal["bg"])],
              foreground=[("disabled", pal["muted"])])
    style.configure("Accent.TButton", background=pal["accent"], foreground=pal["accent_fg"],
                    font=(family, size, "bold"), padding=(14, 6))
    style.map("Accent.TButton", background=[("active", pal["accent2"]), ("disabled", pal["border"])])
    style.configure("TEntry", fieldbackground=pal["entry"], foreground=pal["fg"])
    style.configure("TSpinbox", fieldbackground=pal["entry"], foreground=pal["fg"], arrowcolor=pal["fg"])
    style.configure("TCombobox", fieldbackground=pal["entry"], foreground=pal["fg"], arrowcolor=pal["fg"])
    style.map("TCombobox", fieldbackground=[("readonly", pal["entry"])], foreground=[("readonly", pal["fg"])],
              selectbackground=[("readonly", pal["entry"])], selectforeground=[("readonly", pal["fg"])])
    root.option_add("*TCombobox*Listbox.background", pal["entry"])
    root.option_add("*TCombobox*Listbox.foreground", pal["fg"])
    style.configure("Treeview", background=pal["panel"], fieldbackground=pal["panel"], foreground=pal["fg"],
                    rowheight=int(size * 2.4))
    style.map("Treeview", background=[("selected", pal["select"])], foreground=[("selected", pal["fg"])])
    style.configure("Treeview.Heading", background=pal["accent"], foreground=pal["accent_fg"],
                    font=(family, size, "bold"))
    style.map("Treeview.Heading", background=[("active", pal["accent2"])])
    style.configure("TNotebook", background=pal["bg"])
    style.configure("TNotebook.Tab", padding=(12, 4), background=pal["panel"], foreground=pal["fg"])
    style.map("TNotebook.Tab", background=[("selected", pal["accent"])],
              foreground=[("selected", pal["accent_fg"])])
    style.configure("Horizontal.TProgressbar", background=pal["accent"], troughcolor=pal["panel"])
    style.configure("Status.TLabel", background=pal["panel"], foreground=pal["muted"], padding=(8, 3))
    return pal


class ScrolledText(ttk.Frame):
    def __init__(self, master, pal, height=10, wrap="word", font=None, **kw):
        super().__init__(master)
        self.text = tk.Text(self, height=height, wrap=wrap, bg=pal["logbg"], fg=pal["fg"],
                            insertbackground=pal["fg"], relief="flat", highlightthickness=1,
                            highlightbackground=pal["border"], highlightcolor=pal["accent"],
                            selectbackground=pal["select"], selectforeground=pal["fg"],
                            padx=6, pady=4, font=font, undo=False, **kw)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def set_readonly(self, content):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self.text.configure(state="disabled")


def center(win, w, h, parent=None):
    win.update_idletasks()
    if parent is not None and parent.winfo_viewable():
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
    else:
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 3
    win.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
