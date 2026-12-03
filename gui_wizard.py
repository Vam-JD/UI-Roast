# gui_wizard.py
# The step-by-step audit ("wizard") for the window version.
# Steps: Page -> Colors -> Text size -> Button -> Checklist 1 -> Checklist 2
#        -> (AI screenshot, only if AI is on) -> Review and save.
# Each step explains why it matters and how to find the values.
# The same wizard is used to edit an audit and to re-audit a page.

import os
import copy
import tkinter as tk
from tkinter import filedialog
from tkinter import colorchooser

import gui_common
import validators
import rules
import checklist
import compare
import audit_tools
import ai_review
import screenshot_tool

app = gui_common.app

# Everything the wizard remembers while the user moves between steps.
#   mode   - "new", "reaudit" or "edit"
#   index  - the audit being edited (edit mode) or copied (re-audit mode)
#   step   - the number of the current step (0 = first)
#   values - what the user typed so far (all as text until the end)
#   form   - the tkinter variables of the widgets on the current step
wizard = {}

PAIR_LABELS = [
    "Color pair 1 (required): the main body text",
    "Color pair 2 (optional): for example links or button text",
    "Color pair 3 (optional): for example headings or footer text"
]


# ---------------------------------------------------------------
# Starting the wizard
# ---------------------------------------------------------------

# An empty set of values for a brand new audit.
def empty_values():
    return {
        "page_name": "",
        "auditor": "",
        "color_pairs": [["", ""], ["", ""], ["", ""]],
        "font": "",
        "width": "",
        "height": "",
        "touch": "",
        "answers": ["", "", "", "", "", "", "", "", "", ""],
        "screenshot": ""
    }


# Copy the values of a saved audit into wizard values (as text).
def values_from_record(record):
    values = empty_values()
    values["page_name"] = record["page_name"]
    values["auditor"] = record["auditor"]
    pairs = record["measurements"]["color_pairs"]
    for i in range(len(pairs)):
        values["color_pairs"][i] = [pairs[i]["text"], pairs[i]["background"]]
    values["font"] = str(record["measurements"]["font_size_px"])
    button = record["measurements"]["button"]
    values["width"] = str(button["width_px"])
    values["height"] = str(button["height_px"])
    if button["touch"]:
        values["touch"] = "yes"
    else:
        values["touch"] = "no"
    for item in record["checklist"]:
        values["answers"][item["heuristic"] - 1] = item["answer"]
    return values


# Start a brand new audit at step 1.
def start_new():
    wizard.clear()
    wizard["mode"] = "new"
    wizard["index"] = None
    wizard["step"] = 0
    wizard["values"] = empty_values()
    app["wizard_active"] = True
    show_step()


# Start a new audit of a page that was checked before, with its old values
# copied in, so the user only changes what was fixed.
def start_reaudit(index):
    wizard.clear()
    wizard["mode"] = "reaudit"
    wizard["index"] = index
    wizard["step"] = 0
    wizard["values"] = values_from_record(app["data"]["audits"][index])
    app["wizard_active"] = True
    show_step()


# Edit a saved audit. Opens on the Review step, where each part has an Edit button.
def start_edit(index):
    wizard.clear()
    wizard["mode"] = "edit"
    wizard["index"] = index
    wizard["values"] = values_from_record(app["data"]["audits"][index])
    wizard["step"] = len(get_steps()) - 1
    app["wizard_active"] = True
    show_step()


# The list of steps. The AI step only appears for new audits with AI switched on.
def get_steps():
    steps = [
        {"name": "Page", "title": "About the page", "build": build_page_step, "save": save_page_step},
        {"name": "Colors", "title": "Text colors and contrast", "build": build_colors_step,
         "save": save_colors_step},
        {"name": "Text size", "title": "Body text size", "build": build_font_step, "save": save_font_step},
        {"name": "Button", "title": "Main button size", "build": build_button_step,
         "save": save_button_step},
        {"name": "Checklist 1", "title": "Usability checklist (questions 1 to 5)",
         "build": build_checklist_part_1, "save": save_checklist_part_1},
        {"name": "Checklist 2", "title": "Usability checklist (questions 6 to 10)",
         "build": build_checklist_part_2, "save": save_checklist_part_2}
    ]
    if wizard["mode"] != "edit" and app["data"]["settings"]["ai_enabled"]:
        steps.append({"name": "AI (optional)", "title": "AI screenshot review (optional)",
                      "build": build_ai_step, "save": save_ai_step})
    steps.append({"name": "Review", "title": "Review and save", "build": build_review_step,
                  "save": save_review_step})
    return steps


# ---------------------------------------------------------------
# Drawing a step
# ---------------------------------------------------------------

# Draw the current step: progress bar, explanation, fields and the Back/Next buttons.
def show_step():
    steps = get_steps()
    step = steps[wizard["step"]]
    values = wizard["values"]

    if wizard["mode"] == "edit":
        audit = app["data"]["audits"][wizard["index"]]
        title = "Edit audit " + audit["id"]
        active = "list"
    elif wizard["mode"] == "reaudit":
        title = "Re-audit: " + values["page_name"]
        active = "new"
    else:
        title = "New audit"
        active = "new"
    gui_common.clear_content(title, "Step " + str(wizard["step"] + 1) + " of " + str(len(steps))
                             + ":  " + step["title"], active)
    content = app["content"]

    draw_progress(content, steps)

    # Back / Next buttons always at the bottom, in the same place on every step
    nav = tk.Frame(content, bg=gui_common.PAGE_BG)
    nav.pack(side="bottom", fill="x", pady=(10, 0))
    if wizard["step"] == len(steps) - 1:
        if wizard["mode"] == "edit":
            next_text = "Save changes"
        else:
            next_text = "Save audit and see results"
    else:
        next_text = "Next: " + steps[wizard["step"] + 1]["name"] + "  >"
    gui_common.make_button(nav, next_text, next_step, "primary").pack(side="right")
    if wizard["step"] > 0:
        gui_common.make_button(nav, "<  Back", back_step).pack(side="right", padx=8)
    gui_common.make_button(nav, "Cancel", cancel_wizard).pack(side="left")
    tk.Label(nav, text="Enter = Next     Esc = Cancel", font=gui_common.SMALL_FONT,
             bg=gui_common.PAGE_BG, fg=gui_common.MUTED).pack(side="left", padx=12)

    # a reserved row above the buttons for the red problem box (empty until needed)
    error_row = tk.Frame(content, bg=gui_common.PAGE_BG)
    error_row.pack(side="bottom", fill="x")
    wizard["error_box"] = tk.Frame(error_row, bg=gui_common.ERROR_BG, padx=14, pady=8)

    body = gui_common.make_scroll_area(content)
    wizard["form"] = {}
    step["build"](body)

    app["root"].bind("<Return>", lambda event: next_step())
    app["root"].bind("<Escape>", lambda event: cancel_wizard())


# Draw the row of step "chips" at the top. Done steps are green and can be
# clicked to go back; when editing or re-auditing (everything is already
# filled in) every step can be clicked.
def draw_progress(parent, steps):
    bar = tk.Frame(parent, bg=gui_common.PAGE_BG)
    bar.pack(fill="x", pady=(0, 10))
    for i in range(len(steps)):
        name = str(i + 1) + ". " + steps[i]["name"]
        if i == wizard["step"]:
            chip = tk.Label(bar, text=name, font=gui_common.BOLD_FONT, bg=gui_common.ACCENT, fg="white",
                            padx=10, pady=5)
        elif i < wizard["step"] or wizard["mode"] != "new":
            chip = tk.Label(bar, text="Done: " + steps[i]["name"], font=gui_common.SMALL_FONT,
                            bg=gui_common.SUCCESS_BG, fg=gui_common.PASS_COLOR, padx=10, pady=5,
                            cursor="hand2")
            # remember which step this chip opens (default argument keeps the right number)
            chip.bind("<Button-1>", lambda event, number=i: jump_to(number))
        else:
            chip = tk.Label(bar, text=name, font=gui_common.SMALL_FONT, bg="#E2E8F0",
                            fg=gui_common.MUTED, padx=10, pady=5)
        chip.pack(side="left", padx=(0, 4))


# Show a list of problems in the red box.
def show_errors(errors):
    box = wizard["error_box"]
    for widget in box.winfo_children():
        widget.destroy()
    tk.Label(box, text="Please fix this before you continue:", font=gui_common.BOLD_FONT,
             bg=gui_common.ERROR_BG, fg=gui_common.FAIL_COLOR, anchor="w").pack(fill="x")
    for error in errors:
        line = tk.Label(box, text="  - " + error, font=gui_common.BODY_FONT, bg=gui_common.ERROR_BG,
                        fg=gui_common.FAIL_COLOR, anchor="w", justify="left")
        line.pack(fill="x")
        gui_common.auto_wrap(line)
    box.pack(fill="x", pady=(8, 0))


# ---------------------------------------------------------------
# Moving between steps
# ---------------------------------------------------------------

# Check the current step; if it is fine, go to the next step (or save at the end).
def next_step():
    steps = get_steps()
    errors = steps[wizard["step"]]["save"]()
    if len(errors) > 0:
        show_errors(errors)
        return
    if wizard["step"] == len(steps) - 1:
        finish()
    else:
        wizard["step"] = wizard["step"] + 1
        show_step()


# Go back one step. What was typed is kept, even if it is not finished yet.
def back_step():
    steps = get_steps()
    steps[wizard["step"]]["save"]()
    wizard["step"] = wizard["step"] - 1
    show_step()


# Jump to a step by clicking its chip (or an Edit button on the Review step).
def jump_to(number):
    steps = get_steps()
    errors = steps[wizard["step"]]["save"]()
    if number > wizard["step"] and len(errors) > 0:
        show_errors(errors)
        return
    wizard["step"] = number
    show_step()


# Leave the wizard (asks first, because the audit is not saved yet).
def cancel_wizard():
    if not gui_common.ok_to_leave():
        return
    if wizard["mode"] == "edit":
        gui_common.go("details", wizard["index"])
    else:
        gui_common.go("home")


# ---------------------------------------------------------------
# Small building blocks for the steps
# ---------------------------------------------------------------

# A labelled text box with a helper line under the label. Returns [variable, row frame].
def field(parent, label, help_text, value, width=30, suffix=""):
    tk.Label(parent, text=label, font=gui_common.BOLD_FONT, bg=parent.cget("bg"),
             fg=gui_common.TEXT, anchor="w").pack(fill="x", pady=(10, 0))
    if help_text != "":
        gui_common.paragraph(parent, help_text, color=gui_common.MUTED, font=gui_common.SMALL_FONT)
    row = tk.Frame(parent, bg=parent.cget("bg"))
    row.pack(fill="x", pady=(4, 0))
    variable = tk.StringVar(value=value)
    entry = tk.Entry(row, textvariable=variable, font=gui_common.BODY_FONT, width=width,
                     relief="solid", borderwidth=1)
    entry.pack(side="left", ipady=4)
    if suffix != "":
        tk.Label(row, text=suffix, font=gui_common.BODY_FONT, bg=parent.cget("bg")).pack(side="left", padx=6)
    return [variable, row]


# The "Measure on a screenshot" button, opening the tool with the right tool chosen.
def measure_button(parent, mode, text):
    row = tk.Frame(parent, bg=parent.cget("bg"))
    row.pack(fill="x", pady=8)
    gui_common.make_button(row, "Measure on a screenshot...",
                           lambda: open_screenshot_tool(mode), "primary").pack(side="left")
    tk.Label(row, text=text, font=gui_common.SMALL_FONT, bg=parent.cget("bg"),
             fg=gui_common.MUTED, justify="left", wraplength=560).pack(side="left", padx=10)


# Open the screenshot tool. Its "Use" buttons call apply_measurement.
def open_screenshot_tool(mode):
    screenshot_tool.open_tool(app["root"], apply_measurement, mode)


# Receive a value from the screenshot tool and put it into the audit
# (and into the boxes on screen, if they are on the current step).
def apply_measurement(kind, value):
    values = wizard["values"]
    form = wizard["form"]
    if kind == "colors":
        pair = value[0] - 1
        values["color_pairs"][pair] = [value[1], value[2]]
        if "pairs" in form:
            form["pairs"][pair][0].set(value[1])
            form["pairs"][pair][1].set(value[2])
    elif kind == "font":
        values["font"] = str(value)
        if "font" in form:
            form["font"].set(str(value))
    elif kind == "button":
        values["width"] = str(value[0])
        values["height"] = str(value[1])
        if "width" in form:
            form["width"].set(str(value[0]))
            form["height"].set(str(value[1]))
    elif kind == "screenshot":
        # the same screenshot can be used for the optional AI review
        if wizard["mode"] != "edit" and app["data"]["settings"]["ai_enabled"] and values["screenshot"] == "":
            values["screenshot"] = value


# Show a PASS / FAIL line in a label, or nothing if the value is not valid yet.
def show_result(label, passed, text):
    if passed is None:
        label.config(text="", bg=label.master.cget("bg"))
    elif passed:
        label.config(text="  PASS: " + text + "  ", fg="white", bg=gui_common.PASS_COLOR)
    else:
        label.config(text="  FAIL: " + text + "  ", fg="white", bg=gui_common.FAIL_COLOR)


# ---------------------------------------------------------------
# Step 1: Page
# ---------------------------------------------------------------

def build_page_step(body):
    values = wizard["values"]
    gui_common.info_box(body, "What happens in an audit?",
                        "You check one web page against HCI guidelines. UI Roast asks for a few "
                        "measurements (colors, text size, button size) and 10 short questions, "
                        "then gives a score out of 100 and tells you exactly what to fix. "
                        "It takes about 5 minutes. You can go back to any step before saving.")
    if wizard["mode"] == "reaudit":
        old = app["data"]["audits"][wizard["index"]]
        gui_common.info_box(body, "Re-audit: values copied from " + old["id"],
                            "Everything from the last check of this page (score " + str(old["score"])
                            + ") is already filled in. Go through the steps and change only what "
                            "you fixed. After saving you will see what changed.")
    card = gui_common.make_card(body)
    result = field(card, "Page name", "The web page you are checking, e.g. Home, Login Page. "
                   "Use the same name when you check it again, so UI Roast can show what changed.",
                   values["page_name"])
    wizard["form"]["page_name"] = result[0]
    result[1].winfo_children()[0].focus_set()
    result = field(card, "Your name", "The person doing this audit, e.g. Juan Dela Cruz.", values["auditor"])
    wizard["form"]["auditor"] = result[0]


def save_page_step():
    values = wizard["values"]
    values["page_name"] = wizard["form"]["page_name"].get().strip()
    values["auditor"] = wizard["form"]["auditor"].get().strip()
    errors = []
    if values["page_name"] == "":
        errors.append("Type the page name, e.g. Home.")
    if values["auditor"] == "":
        errors.append("Type your name.")
    return errors


# ---------------------------------------------------------------
# Step 2: Colors
# ---------------------------------------------------------------

def build_colors_step(body):
    values = wizard["values"]
    gui_common.info_box(body, "Why it matters",
                        "Text needs enough contrast with its background to be readable, especially "
                        "for people with low vision or on a phone in sunlight. The WCAG rule: the "
                        "contrast ratio must be at least 4.5 : 1.")
    gui_common.info_box(body, "How to find the colors",
                        "Easiest: press 'Measure on a screenshot' and drag a box around some text. "
                        "Or in Chrome/Edge: right-click the text and choose Inspect; in the Styles "
                        "panel, 'color' is the text color and 'background-color' is the background. "
                        "Or press 'Choose...' to pick a color by eye.")
    measure_button(body, "text", "Opens your screenshot. Drag a box around a line of text, "
                   "then press 'Use colors'.")
    gui_common.paragraph(body, "Colors are written as # and 6 characters, e.g. #333333 (dark grey) "
                         "or #FFFFFF (white).", color=gui_common.MUTED, font=gui_common.SMALL_FONT)

    wizard["form"]["pairs"] = []
    wizard["form"]["previews"] = []
    wizard["form"]["results"] = []
    for i in range(3):
        card = gui_common.make_card(body, 12)
        tk.Label(card, text=PAIR_LABELS[i], font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG,
                 anchor="w").pack(fill="x")
        row = tk.Frame(card, bg=gui_common.CARD_BG)
        row.pack(fill="x", pady=(6, 0))
        text_var = tk.StringVar(value=values["color_pairs"][i][0])
        background_var = tk.StringVar(value=values["color_pairs"][i][1])
        for part in [["Text color", text_var], ["Background", background_var]]:
            tk.Label(row, text=part[0], font=gui_common.BODY_FONT, bg=gui_common.CARD_BG).pack(side="left")
            tk.Entry(row, textvariable=part[1], font=gui_common.BODY_FONT, width=9, relief="solid",
                     borderwidth=1).pack(side="left", padx=(6, 2), ipady=3)
            # default argument keeps the right variable for each button
            tk.Button(row, text="Choose...", font=gui_common.SMALL_FONT, relief="flat", bg="#E2E8F0",
                      cursor="hand2", command=lambda variable=part[1]: choose_color(variable)).pack(
                side="left", padx=(0, 14))
        preview = tk.Label(row, text=" Aa Sample ", font=gui_common.BOLD_FONT, width=10,
                           relief="solid", borderwidth=1)
        preview.pack(side="left", padx=4)
        result = tk.Label(card, text="", font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w")
        result.pack(anchor="w", pady=(6, 0))
        text_var.trace_add("write", update_color_previews)
        background_var.trace_add("write", update_color_previews)
        wizard["form"]["pairs"].append([text_var, background_var])
        wizard["form"]["previews"].append(preview)
        wizard["form"]["results"].append(result)
    update_color_previews("", "", "")


# Open the system color picker and write the chosen color into the box.
def choose_color(variable):
    current = variable.get().strip()
    if not validators.is_valid_hex(current):
        current = "#FFFFFF"
    chosen = colorchooser.askcolor(color=current, title="Choose a color", parent=app["root"])
    if chosen[1] is not None:
        variable.set(chosen[1].upper())


# Refresh every "Aa Sample" preview and contrast result.
# (tkinter passes three values to this function; we do not need them.)
def update_color_previews(name, index, mode):
    form = wizard["form"]
    for i in range(3):
        text_color = form["pairs"][i][0].get().strip()
        background = form["pairs"][i][1].get().strip()
        if validators.is_valid_hex(text_color) and validators.is_valid_hex(background):
            form["previews"][i].config(fg=text_color, bg=background)
            ratio = rules.contrast_ratio(text_color, background)
            show_result(form["results"][i], ratio >= rules.CONTRAST_REQUIRED,
                        "contrast " + format(ratio, ".2f") + " : 1 (needs 4.5 : 1)")
        else:
            form["previews"][i].config(fg=gui_common.MUTED, bg="#E2E8F0")
            show_result(form["results"][i], None, "")


def save_colors_step():
    values = wizard["values"]
    errors = []
    for i in range(3):
        text_color = wizard["form"]["pairs"][i][0].get().strip().upper()
        background = wizard["form"]["pairs"][i][1].get().strip().upper()
        values["color_pairs"][i] = [text_color, background]
        name = "Color pair " + str(i + 1)
        if text_color == "" and background == "":
            if i == 0:
                errors.append("Color pair 1 is needed: enter the main text color and its background "
                              "(e.g. #333333 on #FFFFFF).")
            continue
        if not validators.is_valid_hex(text_color):
            errors.append(name + ": the text color must look like #333333 (# and 6 characters, 0-9 and A-F).")
        if not validators.is_valid_hex(background):
            errors.append(name + ": the background must look like #FFFFFF (# and 6 characters, 0-9 and A-F).")
    return errors


# ---------------------------------------------------------------
# Step 3: Text size
# ---------------------------------------------------------------

def build_font_step(body):
    gui_common.info_box(body, "Why it matters",
                        "Small text is tiring to read, especially for older users and on phones. "
                        "Body text (normal paragraphs) should be at least 16 px.")
    gui_common.info_box(body, "How to find the text size",
                        "Measure on a screenshot: drag a box around one line of paragraph text and "
                        "press 'Use font size'. Or in Chrome/Edge: right-click a paragraph, choose "
                        "Inspect, open the 'Computed' tab and find font-size.")
    measure_button(body, "text", "Drag a box around one line of paragraph text.")
    card = gui_common.make_card(body)
    result = field(card, "Body text size", "The size of normal paragraph text, not headings. Example: 16",
                   wizard["values"]["font"], width=8, suffix="px")
    wizard["form"]["font"] = result[0]
    result[1].winfo_children()[0].focus_set()
    wizard["form"]["font_result"] = tk.Label(card, text="", font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG)
    wizard["form"]["font_result"].pack(anchor="w", pady=(10, 0))
    result[0].trace_add("write", update_font_result)
    update_font_result("", "", "")


# Show PASS/FAIL for the text size while the user types.
def update_font_result(name, index, mode):
    size = validators.parse_positive_number(wizard["form"]["font"].get().strip())
    if size is None:
        show_result(wizard["form"]["font_result"], None, "")
    else:
        show_result(wizard["form"]["font_result"], size >= rules.FONT_REQUIRED,
                    str(size) + " px (needs 16 px or more)")


def save_font_step():
    wizard["values"]["font"] = wizard["form"]["font"].get().strip()
    if validators.parse_positive_number(wizard["values"]["font"]) is None:
        return ["Enter the body text size as a number greater than 0, e.g. 16."]
    return []


# ---------------------------------------------------------------
# Step 4: Button
# ---------------------------------------------------------------

def build_button_step(body):
    values = wizard["values"]
    gui_common.info_box(body, "Why it matters",
                        "Small buttons are easy to miss, especially with a finger. Minimum size: "
                        "44 x 44 px on touch screens, 24 x 24 px when people use a mouse.")
    card = gui_common.make_card(body)
    tk.Label(card, text="Will people use this page on a phone or tablet (touch screen)?",
             font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
    wizard["form"]["touch"] = tk.StringVar(value=values["touch"])
    row = tk.Frame(card, bg=gui_common.CARD_BG)
    row.pack(fill="x", pady=6)
    for choice in [["yes", "Yes, touch screen (needs 44 x 44 px)"], ["no", "No, mouse only (needs 24 x 24 px)"]]:
        tk.Radiobutton(row, text=choice[1], value=choice[0], variable=wizard["form"]["touch"],
                       indicatoron=0, tristatevalue="none", font=gui_common.BODY_FONT, padx=12, pady=6,
                       selectcolor="#BFDBFE", bg="#F1F5F9", relief="flat", cursor="hand2",
                       command=lambda: update_button_result("", "", "")).pack(side="left", padx=(0, 8))

    gui_common.info_box(body, "How to find the button size",
                        "Measure on a screenshot: drag a box around the main button (e.g. Sign in, "
                        "Submit) and press 'Use button size'. Or in Chrome/Edge: right-click the "
                        "button, choose Inspect, and read width and height in the 'Computed' tab.")
    measure_button(body, "button", "Drag a box tightly around the main button.")
    card = gui_common.make_card(body)
    result = field(card, "Button width", "", values["width"], width=8, suffix="px")
    wizard["form"]["width"] = result[0]
    result = field(card, "Button height", "", values["height"], width=8, suffix="px")
    wizard["form"]["height"] = result[0]
    wizard["form"]["button_result"] = tk.Label(card, text="", font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG)
    wizard["form"]["button_result"].pack(anchor="w", pady=(10, 0))
    wizard["form"]["width"].trace_add("write", update_button_result)
    wizard["form"]["height"].trace_add("write", update_button_result)
    update_button_result("", "", "")


# Show PASS/FAIL for the button size while the user types.
def update_button_result(name, index, mode):
    form = wizard["form"]
    width = validators.parse_positive_number(form["width"].get().strip())
    height = validators.parse_positive_number(form["height"].get().strip())
    touch = form["touch"].get()
    if width is None or height is None or touch == "":
        show_result(form["button_result"], None, "")
        return
    check = rules.check_button_size(width, height, touch == "yes")
    show_result(form["button_result"], check["passed"],
                check["value"] + " px (needs " + check["required"] + " px or more)")


def save_button_step():
    values = wizard["values"]
    form = wizard["form"]
    values["touch"] = form["touch"].get()
    values["width"] = form["width"].get().strip()
    values["height"] = form["height"].get().strip()
    errors = []
    if values["touch"] == "":
        errors.append("Choose whether the page is used on a touch screen (Yes or No).")
    if validators.parse_positive_number(values["width"]) is None:
        errors.append("Enter the button width as a number greater than 0, e.g. 48.")
    if validators.parse_positive_number(values["height"]) is None:
        errors.append("Enter the button height as a number greater than 0, e.g. 48.")
    return errors


# ---------------------------------------------------------------
# Steps 5 and 6: Checklist (5 questions per step)
# ---------------------------------------------------------------

def build_checklist_step(body, first, last):
    gui_common.paragraph(body, "Look at the page and answer each question. 'Partly' means it is there "
                         "but could be better. Each question is worth 5 points of the score.",
                         color=gui_common.MUTED)
    wizard["form"]["answers"] = {}
    for number in range(first, last + 1):
        heuristic = checklist.get_heuristic(number)
        card = gui_common.make_card(body, 12)
        tk.Label(card, text="Question " + str(number) + " of 10:  " + heuristic["name"],
                 font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
        gui_common.paragraph(card, heuristic["question"])
        gui_common.paragraph(card, heuristic["hint"], color=gui_common.MUTED, font=gui_common.SMALL_FONT)
        answer = tk.StringVar(value=wizard["values"]["answers"][number - 1])
        row = tk.Frame(card, bg=gui_common.CARD_BG)
        row.pack(anchor="w", pady=(8, 0))
        for choice in [["y", "Yes"], ["p", "Partly"], ["n", "No"]]:
            tk.Radiobutton(row, text=choice[1], value=choice[0], variable=answer, indicatoron=0,
                           tristatevalue="none", width=9, font=gui_common.BOLD_FONT, pady=5,
                           selectcolor="#BFDBFE", bg="#F1F5F9", relief="flat",
                           cursor="hand2").pack(side="left", padx=(0, 8))
        wizard["form"]["answers"][number] = answer


def save_checklist_step(first, last):
    missing = []
    for number in range(first, last + 1):
        answer = wizard["form"]["answers"][number].get()
        wizard["values"]["answers"][number - 1] = answer
        if answer == "":
            missing.append(str(number))
    if len(missing) > 0:
        return ["Answer question(s) " + ", ".join(missing) + " (Yes, Partly or No)."]
    return []


def build_checklist_part_1(body):
    build_checklist_step(body, 1, 5)


def save_checklist_part_1():
    return save_checklist_step(1, 5)


def build_checklist_part_2(body):
    build_checklist_step(body, 6, 10)


def save_checklist_part_2():
    return save_checklist_step(6, 10)


# ---------------------------------------------------------------
# Optional step: AI screenshot review
# ---------------------------------------------------------------

def build_ai_step(body):
    gui_common.info_box(body, "Optional: ask an AI for extra suggestions",
                        "Google Gemini looks at a screenshot of the page and suggests more "
                        "improvements. Its suggestions are advice only, may be wrong, and never "
                        "change your score. Leave the box empty to skip this step.")
    if ai_review.get_api_key() == "":
        gui_common.paragraph(body, "Note: no GEMINI_API_KEY is set on this computer, so the AI step "
                             "will be skipped. See README.md to set it up.", color=gui_common.FAIL_COLOR)
    card = gui_common.make_card(body)
    result = field(card, "Screenshot file (optional)", "A .png, .jpg or .jpeg file, at most 4 MB.",
                   wizard["values"]["screenshot"])
    wizard["form"]["screenshot"] = result[0]
    gui_common.make_button(result[1], "Browse...", browse_screenshot).pack(side="left", padx=8)


# Let the user pick the screenshot with a file dialog.
def browse_screenshot():
    path = filedialog.askopenfilename(title="Choose a screenshot",
                                      filetypes=[("Images", "*.png *.jpg *.jpeg")])
    if path:
        wizard["form"]["screenshot"].set(path)


def save_ai_step():
    path = wizard["form"]["screenshot"].get().strip()
    wizard["values"]["screenshot"] = path
    if path == "":
        return []
    extension = os.path.splitext(path)[1].lower()
    if not os.path.isfile(path):
        return ["That screenshot file was not found. Press Browse to choose it, or clear the box to skip."]
    if extension not in [".png", ".jpg", ".jpeg"]:
        return ["The screenshot must be a .png, .jpg or .jpeg file."]
    return []


# ---------------------------------------------------------------
# Last step: Review and save
# ---------------------------------------------------------------

# Turn the typed values into real numbers and lists. Only called after every step is valid.
def converted_inputs():
    values = wizard["values"]
    pairs = []
    for pair in values["color_pairs"]:
        if pair[0] != "" and pair[1] != "":
            pairs.append({"text": pair[0], "background": pair[1]})
    answers = []
    for i in range(10):
        answers.append({"heuristic": i + 1, "answer": values["answers"][i]})
    return {
        "color_pairs": pairs,
        "font": validators.parse_positive_number(values["font"]),
        "button": {"width_px": validators.parse_positive_number(values["width"]),
                   "height_px": validators.parse_positive_number(values["height"]),
                   "touch": values["touch"] == "yes"},
        "checklist": answers
    }


# Find the step number of a step by its name (for the Edit buttons).
def step_number(name):
    steps = get_steps()
    for i in range(len(steps)):
        if steps[i]["name"] == name:
            return i
    return 0


# One summary section on the Review step, with an Edit button that jumps to that step.
def review_section(body, title, lines, step_name):
    card = gui_common.make_card(body, 12)
    top = tk.Frame(card, bg=gui_common.CARD_BG)
    top.pack(fill="x")
    tk.Label(top, text=title, font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG).pack(side="left")
    tk.Button(top, text="Edit", font=gui_common.BODY_FONT, bg="#E2E8F0", relief="flat", padx=12,
              cursor="hand2", command=lambda: jump_to(step_number(step_name))).pack(side="right")
    for line in lines:
        color = gui_common.TEXT
        if line.endswith("PASS"):
            color = gui_common.PASS_COLOR
        elif "FAIL" in line:
            color = gui_common.FAIL_COLOR
        tk.Label(card, text=line, font=gui_common.BODY_FONT, bg=gui_common.CARD_BG, fg=color,
                 anchor="w", justify="left").pack(fill="x")


# Check that every earlier step is complete (e.g. after jumping around in edit mode).
def all_steps_complete():
    values = wizard["values"]
    if values["page_name"] == "" or values["auditor"] == "":
        return False
    pair = values["color_pairs"][0]
    if not validators.is_valid_hex(pair[0]) or not validators.is_valid_hex(pair[1]):
        return False
    for number in [values["font"], values["width"], values["height"]]:
        if validators.parse_positive_number(number) is None:
            return False
    if values["touch"] == "" or "" in values["answers"]:
        return False
    return True


def build_review_step(body):
    values = wizard["values"]
    if not all_steps_complete():
        gui_common.paragraph(body, "Some steps are not finished yet. Use Back or the step buttons at the "
                             "top to complete them.", color=gui_common.FAIL_COLOR)
        return
    inputs = converted_inputs()
    measurements = {"color_pairs": inputs["color_pairs"], "font_size_px": inputs["font"],
                    "button": inputs["button"]}
    rule_results = rules.run_all_checks(measurements)
    score = checklist.calculate_score(rule_results, inputs["checklist"])
    band = checklist.get_band(score)
    issues = checklist.build_issues(rule_results, inputs["checklist"])

    # score preview
    card = gui_common.make_card(body)
    row = tk.Frame(card, bg=gui_common.CARD_BG)
    row.pack(fill="x")
    score_box = tk.Frame(row, bg=gui_common.BAND_COLORS[band], padx=18, pady=8)
    score_box.pack(side="left")
    tk.Label(score_box, text=str(score), font=gui_common.BIG_NUMBER_FONT, bg=gui_common.BAND_COLORS[band],
             fg="white").pack()
    tk.Label(score_box, text="out of 100", font=gui_common.SMALL_FONT, bg=gui_common.BAND_COLORS[band],
             fg="white").pack()
    text = tk.Frame(row, bg=gui_common.CARD_BG, padx=16)
    text.pack(side="left", fill="x", expand=True)
    tk.Label(text, text="Your score if you save now: " + band, font=gui_common.SECTION_FONT,
             bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
    gui_common.paragraph(text, str(len(issues)) + " thing(s) to fix. Check your answers below, press "
                         "Edit to change anything, then save to see the full results with fix suggestions.")

    if wizard["mode"] != "edit":
        previous = compare.find_previous_audit(app["data"]["audits"], values["page_name"])
        if previous is not None:
            gui_common.info_box(body, "This page was checked before",
                                "Audit " + previous["id"] + " (" + previous["date"] + ") scored "
                                + str(previous["score"]) + ". After saving you will see what you "
                                "fixed, what is still open, and what is new.")

    review_section(body, "About the page", ["Page name: " + values["page_name"],
                                            "Your name: " + values["auditor"]], "Page")
    lines = []
    for result in rule_results:
        if result["rule"] == "contrast":
            if result["passed"]:
                status = "PASS"
            else:
                status = "FAIL"
            lines.append("Pair " + str(result["pair"]) + ": " + result["text"] + " on " + result["background"]
                         + "  =  " + format(result["value"], ".2f") + " : 1   " + status)
    review_section(body, "Colors", lines, "Colors")
    font_check = rules.check_font_size(inputs["font"])
    if font_check["passed"]:
        status = "PASS"
    else:
        status = "FAIL (needs 16 px)"
    review_section(body, "Text size", [str(inputs["font"]) + " px   " + status], "Text size")
    button_check = rules.check_button_size(inputs["button"]["width_px"], inputs["button"]["height_px"],
                                           inputs["button"]["touch"])
    if inputs["button"]["touch"]:
        screen = "touch screen"
    else:
        screen = "mouse only"
    if button_check["passed"]:
        status = "PASS"
    else:
        status = "FAIL (needs " + button_check["required"] + " px)"
    review_section(body, "Button", [button_check["value"] + " px, " + screen + "   " + status], "Button")
    counts = {"y": 0, "p": 0, "n": 0}
    for answer in values["answers"]:
        counts[answer] = counts[answer] + 1
    review_section(body, "Checklist", [str(counts["y"]) + " Yes,  " + str(counts["p"]) + " Partly,  "
                                       + str(counts["n"]) + " No"], "Checklist 1")
    if step_number("AI (optional)") != 0:
        if values["screenshot"] == "":
            shot = "No screenshot (AI review skipped)"
        else:
            shot = os.path.basename(values["screenshot"])
        review_section(body, "AI screenshot review", [shot], "AI (optional)")


def save_review_step():
    if not all_steps_complete():
        return ["Some steps are not finished yet. Use the step buttons at the top to complete them."]
    return []


# ---------------------------------------------------------------
# Saving
# ---------------------------------------------------------------

# Save the audit (new, re-audit or edit) and show the results page.
def finish():
    data = app["data"]
    values = wizard["values"]
    inputs = converted_inputs()

    if wizard["mode"] == "edit":
        index = wizard["index"]
        original = data["audits"][index]
        edited = copy.deepcopy(original)
        edited["page_name"] = values["page_name"]
        edited["auditor"] = values["auditor"]
        edited["measurements"]["color_pairs"] = inputs["color_pairs"]
        edited["measurements"]["font_size_px"] = inputs["font"]
        edited["measurements"]["button"] = inputs["button"]
        edited["checklist"] = inputs["checklist"]
        old_score = audit_tools.finish_update(original, edited)
        data["audits"][index] = edited
        gui_common.save()
        app["wizard_active"] = False
        app["banner"] = ("Changes saved. The score changed from " + str(old_score) + " to "
                         + str(edited["score"]) + ".")
        gui_common.go("details", index)
        return

    record = audit_tools.new_record(data["audits"], values["page_name"], values["auditor"],
                                    inputs["color_pairs"], inputs["font"], inputs["button"],
                                    inputs["checklist"])
    audit_tools.add_comparison(data["audits"], record, data["settings"]["tone"])
    ai_note = ""
    if values["screenshot"] != "":
        app["status"].config(text="  Asking the AI to review the screenshot (up to 30 seconds)... please wait.")
        app["root"].config(cursor="watch")
        app["root"].update()
        worked = audit_tools.add_ai_review(record, values["screenshot"])
        app["root"].config(cursor="")
        if worked:
            ai_note = "  AI suggestions were added at the bottom."
        else:
            # show why the AI step was skipped (but not the "Asking..." progress line)
            problems = []
            for message in ai_review.messages:
                if not message.startswith("Asking"):
                    problems.append(message)
            ai_note = "  AI review skipped: " + " ".join(problems)
    data["audits"].append(record)
    gui_common.save()
    app["wizard_active"] = False
    banner = "Audit saved as " + record["id"] + "." + ai_note
    app["banner"] = banner
    gui_common.go("details", len(data["audits"]) - 1)
