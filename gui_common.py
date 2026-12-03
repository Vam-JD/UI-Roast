# gui_common.py
# Shared look, helpers and navigation for the window (GUI) version.
# gui.py, gui_wizard.py and gui_results.py all use these.

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox

import storage
import tones

# ---------------------------------------------------------------
# Look and feel. 12 pt is about 16 px, our own font-size rule.
# Every text/background color pair below passes the 4.5:1 contrast rule.
# ---------------------------------------------------------------
BODY_FONT = ("Segoe UI", 12)
BOLD_FONT = ("Segoe UI", 12, "bold")
SMALL_FONT = ("Segoe UI", 11)
SECTION_FONT = ("Segoe UI", 14, "bold")
TITLE_FONT = ("Segoe UI", 20, "bold")
BIG_NUMBER_FONT = ("Segoe UI", 40, "bold")

PAGE_BG = "#F8FAFC"          # light grey page background
CARD_BG = "#FFFFFF"          # white cards
BORDER = "#CBD5E1"
TEXT = "#0F172A"             # near-black text (17:1 on white)
MUTED = "#475569"            # grey helper text (7.5:1 on white)
ACCENT = "#1D4ED8"           # blue buttons (white text 6.7:1)
ACCENT_DARK = "#1E40AF"
ACCENT_LIGHT = "#DBEAFE"     # light blue info boxes
SIDEBAR_BG = "#1E293B"       # white text 14:1
SIDEBAR_HOVER = "#334155"
PASS_COLOR = "#15803D"       # green (5.0:1 on white)
FAIL_COLOR = "#B91C1C"       # red (6.5:1 on white)
ERROR_BG = "#FEE2E2"
SUCCESS_BG = "#DCFCE7"
BAND_COLORS = {"Good": "#15803D", "Fair": "#B45309", "Poor": "#B91C1C"}  # white text on each passes

# ---------------------------------------------------------------
# Shared state. One dictionary, no classes.
#   data       - everything loaded from audits.json
#   root       - the main window
#   content    - the area on the right where each screen is drawn
#   pages      - screen name -> function that shows it (filled in by gui.py)
#   wizard_active - True while the user is in the middle of an audit
# ---------------------------------------------------------------
app = {
    "data": None,
    "root": None,
    "content": None,
    "title": None,
    "subtitle": None,
    "status": None,
    "sidebar_buttons": {},
    "active": "",
    "pages": {},
    "wizard_active": False
}


# Show a screen by name, e.g. go("list") or go("details", 3).
def go(name, value=None):
    if value is None:
        app["pages"][name]()
    else:
        app["pages"][name](value)


# Save the data file and refresh the status bar. Shows an error if saving fails.
def save():
    if not storage.save_data(app["data"]):
        messagebox.showerror("Save failed", "Could not save to " + storage.DATA_FILE + ".")
    update_status()


# Show "Records loaded: N", the tone and the AI status at the bottom.
def update_status():
    settings = app["data"]["settings"]
    if settings["ai_enabled"]:
        ai_text = "ON"
    else:
        ai_text = "OFF"
    app["status"].config(text="  Records loaded: " + str(len(app["data"]["audits"]))
                         + "      Tone: " + tones.tone_name(settings["tone"])
                         + "      AI review: " + ai_text
                         + "      All changes are saved automatically.")


# Highlight the sidebar button of the current screen.
def set_active(name):
    app["active"] = name
    for key in app["sidebar_buttons"]:
        button = app["sidebar_buttons"][key]
        if key == name:
            button.config(bg=ACCENT)
        else:
            button.config(bg=SIDEBAR_BG)


# Remove the current screen and show a new title (and optional subtitle).
def clear_content(title, subtitle="", active=""):
    root = app["root"]
    root.unbind_all("<MouseWheel>")
    root.unbind("<Escape>")
    root.unbind("<Return>")
    for widget in app["content"].winfo_children():
        widget.destroy()
    app["title"].config(text=title)
    app["subtitle"].config(text=subtitle)
    if subtitle == "":
        app["subtitle"].pack_forget()
    else:
        app["subtitle"].pack(fill="x", before=app["content"], pady=(0, 10))
    if active != "":
        set_active(active)


# Make a scrollable area inside parent. Returns the inner frame to put widgets in.
def make_scroll_area(parent):
    canvas = tk.Canvas(parent, bg=PAGE_BG, highlightthickness=0)
    scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=PAGE_BG)
    inner.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
    # make the inner frame as wide as the canvas so text can wrap nicely
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window_id, width=event.width))
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    app["root"].bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(int(-event.delta / 120), "units"))
    return inner


# Make a button. kind is "primary" (blue), "secondary" (grey) or "danger" (red text).
def make_button(parent, text, command, kind="secondary"):
    if kind == "primary":
        return tk.Button(parent, text=text, command=command, font=BOLD_FONT, bg=ACCENT, fg="white",
                         activebackground=ACCENT_DARK, activeforeground="white",
                         relief="flat", padx=18, pady=7, cursor="hand2")
    if kind == "danger":
        return tk.Button(parent, text=text, command=command, font=BODY_FONT, bg="#FEE2E2",
                         fg=FAIL_COLOR, activebackground="#FECACA", relief="flat",
                         padx=18, pady=7, cursor="hand2")
    return tk.Button(parent, text=text, command=command, font=BODY_FONT, bg="#E2E8F0", fg=TEXT,
                     activebackground="#CBD5E1", relief="flat", padx=18, pady=7, cursor="hand2")


# Make a white card with a thin border. Returns the inner frame.
def make_card(parent, padding=16):
    outer = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
    outer.pack(fill="x", pady=6)
    inner = tk.Frame(outer, bg=CARD_BG, padx=padding, pady=padding)
    inner.pack(fill="both", expand=True)
    return inner


# Make a label's text wrap to however wide the label really is
# (so text never gets cut off, whatever the window size).
def auto_wrap(label):
    label.bind("<Configure>", lambda event: event.widget.config(wraplength=max(150, event.width - 6)))


# Write a paragraph of text that wraps to the available width.
def paragraph(parent, text, color=TEXT, font=BODY_FONT, bg=None):
    if bg is None:
        bg = parent.cget("bg")
    label = tk.Label(parent, text=text, font=font, fg=color, bg=bg, justify="left", anchor="w")
    label.pack(fill="x", anchor="w")
    auto_wrap(label)
    return label


# A light blue box with a bold title and an explanation ("Why it matters", "How to find it").
def info_box(parent, title, text):
    box = tk.Frame(parent, bg=ACCENT_LIGHT, padx=14, pady=10)
    box.pack(fill="x", pady=5)
    tk.Label(box, text=title, font=BOLD_FONT, bg=ACCENT_LIGHT, fg="#1E3A8A", anchor="w").pack(fill="x")
    paragraph(box, text, color="#1E3A8A", bg=ACCENT_LIGHT)
    return box


# A small colored label like a badge, e.g. PASS in green.
def badge(parent, text, color):
    return tk.Label(parent, text="  " + text + "  ", font=BOLD_FONT, bg=color, fg="white")


# Ask before leaving an unfinished audit. Returns True if it is OK to leave.
def ok_to_leave():
    if not app["wizard_active"]:
        return True
    leave = messagebox.askyesno("Leave this audit?",
                                "You have not saved this audit yet.\n\n"
                                "Leave anyway? What you entered will be lost.")
    if leave:
        app["wizard_active"] = False
    return leave
