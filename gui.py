# gui.py
# UI Roast - window (GUI) version, built with tkinter (part of Python).
# Run with:  python gui.py
# It uses the same data file and the same checks as the console app (main.py).

import copy
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog

import storage
import validators
import rules
import checklist
import tones
import ai_review
import report
import audit_tools
import screenshot_tool

# ---------------------------------------------------------------
# Look and feel (12 pt is about 16 px, our own font-size rule!)
# ---------------------------------------------------------------
BODY_FONT = ("Segoe UI", 12)
BOLD_FONT = ("Segoe UI", 12, "bold")
TITLE_FONT = ("Segoe UI", 18, "bold")
MONO_FONT = ("Consolas", 11)
SIDEBAR_BG = "#1E293B"      # dark navy, white text on it is 14:1 contrast
SIDEBAR_HOVER = "#334155"
CONTENT_BG = "#F8FAFC"
ACCENT = "#1D4ED8"           # blue, white text on it is 6.7:1 contrast
PASS_COLOR = "#15803D"
FAIL_COLOR = "#B91C1C"

# ---------------------------------------------------------------
# Global state (kept simple: one data dictionary and a few widgets)
# ---------------------------------------------------------------
data = None          # everything loaded from audits.json
root = None          # the main window
content = None       # the right-hand area where each screen is drawn
title_label = None   # the big title at the top of the content area
status_label = None  # the status bar at the bottom
form = {}            # the variables of the add/update form


# ---------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------

# Save the data file and refresh the status bar. Shows an error if saving fails.
def save():
    if not storage.save_data(data):
        messagebox.showerror("Save failed", "Could not save to " + storage.DATA_FILE + ".")
    update_status()


# Show "Records loaded: N", the tone and AI status at the bottom.
def update_status():
    if data["settings"]["ai_enabled"]:
        ai_text = "ON"
    else:
        ai_text = "OFF"
    status_label.config(text="  Records loaded: " + str(len(data["audits"]))
                        + "     Tone: " + tones.tone_name(data["settings"]["tone"])
                        + "     AI review: " + ai_text)


# Remove the current screen and show a new title.
def clear_content(title):
    root.unbind_all("<MouseWheel>")
    root.unbind("<Escape>")
    for widget in content.winfo_children():
        widget.destroy()
    title_label.config(text=title)


# Make a scrollable area inside parent. Returns the inner frame to put widgets in.
def make_scroll_area(parent):
    canvas = tk.Canvas(parent, bg=CONTENT_BG, highlightthickness=0)
    scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=CONTENT_BG)
    inner.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    # scroll with the mouse wheel
    root.bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(int(-event.delta / 120), "units"))
    return inner


# Make a read-only text box with a scrollbar and fill it with lines.
# Lines with [PASS] are green, [FAIL] red, and lines ending with ":" bold.
def make_text_box(parent, lines):
    frame = tk.Frame(parent, bg=CONTENT_BG)
    frame.pack(fill="both", expand=True)
    text = tk.Text(frame, font=MONO_FONT, wrap="word", padx=12, pady=10, relief="solid", borderwidth=1)
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scrollbar.set)
    text.tag_configure("pass", foreground=PASS_COLOR)
    text.tag_configure("fail", foreground=FAIL_COLOR)
    text.tag_configure("heading", font=("Consolas", 11, "bold"))
    for line in lines:
        tag = ""
        if "[PASS]" in line:
            tag = "pass"
        elif "[FAIL]" in line:
            tag = "fail"
        elif line.endswith(":") and not line.startswith(" "):
            tag = "heading"
        text.insert("end", line + "\n", tag)
    text.configure(state="disabled")
    text.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return text


# Make a normal button for the content area.
def make_button(parent, text, command, primary=False):
    if primary:
        button = tk.Button(parent, text=text, command=command, font=BOLD_FONT, bg=ACCENT, fg="white",
                           activebackground="#1E40AF", activeforeground="white",
                           relief="flat", padx=16, pady=6, cursor="hand2")
    else:
        button = tk.Button(parent, text=text, command=command, font=BODY_FONT, bg="#E2E8F0",
                           fg="#0F172A", relief="flat", padx=16, pady=6, cursor="hand2")
    return button


# Make a table (Treeview) of audits. Each row's id is the audit's index in data["audits"].
def make_audit_table(parent, audits_with_index):
    columns = ["id", "page", "auditor", "score", "band", "issues", "date"]
    headings = ["ID", "Page", "Auditor", "Score", "Band", "Issues", "Date"]
    widths = [80, 200, 180, 70, 70, 70, 110]
    frame = tk.Frame(parent, bg=CONTENT_BG)
    frame.pack(fill="both", expand=True)
    table = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
    for i in range(len(columns)):
        table.heading(columns[i], text=headings[i])
        if columns[i] in ["page", "auditor"]:
            table.column(columns[i], width=widths[i], anchor="w")
        else:
            table.column(columns[i], width=widths[i], anchor="center")
    for pair in audits_with_index:
        index = pair[0]
        audit = pair[1]
        issue_count = len(checklist.build_issues(audit["rule_results"], audit["checklist"]))
        table.insert("", "end", iid=str(index), values=[
            audit["id"], audit["page_name"], audit["auditor"], audit["score"],
            checklist.get_band(audit["score"]), issue_count, audit["date"]])
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    table.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return table


# Return the selected audit index from a table, or None (with a message).
def selected_index(table):
    selection = table.selection()
    if len(selection) == 0:
        messagebox.showinfo("Pick an audit", "Please click an audit in the table first.")
        return None
    return int(selection[0])


# A list of [index, audit] pairs for all audits.
def all_audits_with_index():
    result = []
    for i in range(len(data["audits"])):
        result.append([i, data["audits"][i]])
    return result


# ---------------------------------------------------------------
# Add / Update form
# ---------------------------------------------------------------

# Refresh the "Aa Sample" previews and live contrast ratio of every color pair.
# (tkinter passes three values to this function; we do not need them.)
def update_color_previews(name, index, mode):
    for i in range(3):
        text_color = form["pairs"][i][0].get().strip()
        background = form["pairs"][i][1].get().strip()
        preview = form["previews"][i]
        ratio_label = form["ratio_labels"][i]
        if validators.is_valid_hex(text_color) and validators.is_valid_hex(background):
            preview.config(fg=text_color, bg=background)
            ratio = rules.contrast_ratio(text_color, background)
            if ratio >= rules.CONTRAST_REQUIRED:
                ratio_label.config(text=format(ratio, ".2f") + ":1  PASS", fg=PASS_COLOR)
            else:
                ratio_label.config(text=format(ratio, ".2f") + ":1  FAIL", fg=FAIL_COLOR)
        else:
            preview.config(fg="#475569", bg="#E2E8F0")
            ratio_label.config(text="", fg="#475569")


# Add one labelled entry row to the form grid. Returns the StringVar.
def add_entry_row(parent, row, label, hint, value=""):
    tk.Label(parent, text=label, font=BOLD_FONT, bg=CONTENT_BG).grid(row=row, column=0, sticky="w", pady=4)
    variable = tk.StringVar(value=value)
    tk.Entry(parent, textvariable=variable, font=BODY_FONT, width=28).grid(row=row, column=1, sticky="w", pady=4)
    tk.Label(parent, text=hint, font=BODY_FONT, fg="#475569", bg=CONTENT_BG).grid(
        row=row, column=2, columnspan=3, sticky="w", padx=8)
    return variable


# Let the user choose a screenshot file with a file dialog.
def browse_screenshot():
    path = filedialog.askopenfilename(title="Choose a screenshot",
                                      filetypes=[("Images", "*.png *.jpg *.jpeg")])
    if path:
        form["screenshot"].set(path)


# Draw the add/update form. record is None for a new audit.
def show_form(record, index):
    if record is None:
        clear_content("Add New Audit")
    else:
        clear_content("Update Audit " + record["id"])
    root.bind("<Escape>", lambda event: cancel_form())

    inner = make_scroll_area(content)
    grid = tk.Frame(inner, bg=CONTENT_BG)
    grid.pack(fill="x", padx=4, pady=4)

    # starting values (empty for a new audit)
    page = ""
    auditor = ""
    pairs = []
    font_size = ""
    width = ""
    height = ""
    touch = False
    answers = ["", "", "", "", "", "", "", "", "", ""]
    if record is not None:
        page = record["page_name"]
        auditor = record["auditor"]
        pairs = record["measurements"]["color_pairs"]
        font_size = str(record["measurements"]["font_size_px"])
        width = str(record["measurements"]["button"]["width_px"])
        height = str(record["measurements"]["button"]["height_px"])
        touch = record["measurements"]["button"]["touch"]
        for item in record["checklist"]:
            answers[item["heuristic"] - 1] = item["answer"]

    form.clear()
    form["record"] = record
    form["index"] = index

    row = 0
    form["page"] = add_entry_row(grid, row, "Page name", "text, e.g. Home", page)
    row = row + 1
    form["auditor"] = add_entry_row(grid, row, "Auditor name", "text, e.g. Juan Dela Cruz", auditor)
    row = row + 1

    # optional: measure the colors and sizes on a screenshot instead of typing them
    measure_row = tk.Frame(grid, bg="#E0E7FF", padx=10, pady=8)
    measure_row.grid(row=row, column=0, columnspan=5, sticky="we", pady=(14, 0))
    make_button(measure_row, "Measure from Screenshot...", open_screenshot_tool, primary=True).pack(side="left")
    tk.Label(measure_row, text="Pick colors, font size and button size from a PNG screenshot.",
             font=BODY_FONT, bg="#E0E7FF", fg="#1E1B4B").pack(side="left", padx=10)
    row = row + 1

    # color pairs with a live preview and contrast ratio
    tk.Label(grid, text="Color pairs (hex #RRGGBB). Pair 1 is required, pairs 2-3 are optional.",
             font=BOLD_FONT, bg=CONTENT_BG).grid(row=row, column=0, columnspan=5, sticky="w", pady=(14, 4))
    row = row + 1
    form["pairs"] = []
    form["previews"] = []
    form["ratio_labels"] = []
    for i in range(3):
        text_value = ""
        background_value = ""
        if i < len(pairs):
            text_value = pairs[i]["text"]
            background_value = pairs[i]["background"]
        tk.Label(grid, text="  Pair " + str(i + 1), font=BODY_FONT, bg=CONTENT_BG).grid(row=row, column=0, sticky="w")
        pair_frame = tk.Frame(grid, bg=CONTENT_BG)
        pair_frame.grid(row=row, column=1, columnspan=4, sticky="w", pady=3)
        text_var = tk.StringVar(value=text_value)
        background_var = tk.StringVar(value=background_value)
        tk.Label(pair_frame, text="Text", font=BODY_FONT, bg=CONTENT_BG).pack(side="left")
        tk.Entry(pair_frame, textvariable=text_var, font=BODY_FONT, width=9).pack(side="left", padx=(4, 12))
        tk.Label(pair_frame, text="Background", font=BODY_FONT, bg=CONTENT_BG).pack(side="left")
        tk.Entry(pair_frame, textvariable=background_var, font=BODY_FONT, width=9).pack(side="left", padx=(4, 12))
        preview = tk.Label(pair_frame, text=" Aa Sample ", font=BOLD_FONT, width=11, relief="solid", borderwidth=1)
        preview.pack(side="left", padx=4)
        ratio_label = tk.Label(pair_frame, text="", font=BOLD_FONT, bg=CONTENT_BG, width=14, anchor="w")
        ratio_label.pack(side="left", padx=6)
        text_var.trace_add("write", update_color_previews)
        background_var.trace_add("write", update_color_previews)
        form["pairs"].append([text_var, background_var])
        form["previews"].append(preview)
        form["ratio_labels"].append(ratio_label)
        row = row + 1
    update_color_previews("", "", "")

    tk.Label(grid, text="Sizes", font=BOLD_FONT, bg=CONTENT_BG).grid(row=row, column=0, sticky="w", pady=(14, 4))
    row = row + 1
    form["font"] = add_entry_row(grid, row, "  Body font size", "px, number, e.g. 16 (16 or more passes)", font_size)
    row = row + 1
    form["width"] = add_entry_row(grid, row, "  Button width", "px, number, e.g. 48", width)
    row = row + 1
    form["height"] = add_entry_row(grid, row, "  Button height", "px, number, e.g. 48", height)
    row = row + 1
    form["touch"] = tk.BooleanVar(value=touch)
    tk.Checkbutton(grid, text="This is a touch (mobile) screen  (buttons need 44x44 px, otherwise 24x24 px)",
                   variable=form["touch"], font=BODY_FONT, bg=CONTENT_BG).grid(
        row=row, column=0, columnspan=5, sticky="w", pady=4)
    row = row + 1

    # the 10 Nielsen questions with yes / partly / no buttons
    tk.Label(grid, text="Nielsen heuristics checklist", font=BOLD_FONT, bg=CONTENT_BG).grid(
        row=row, column=0, columnspan=5, sticky="w", pady=(14, 4))
    row = row + 1
    form["answers"] = []
    for heuristic in checklist.HEURISTICS:
        number = heuristic["number"]
        question = tk.Label(grid, text=str(number) + ". " + heuristic["name"] + "\n     " + heuristic["question"],
                            font=BODY_FONT, bg=CONTENT_BG, justify="left", anchor="w")
        question.grid(row=row, column=0, columnspan=2, sticky="w", pady=4)
        answer_var = tk.StringVar(value=answers[number - 1])
        column = 2
        for choice in [["y", "Yes"], ["p", "Partly"], ["n", "No"]]:
            # tristatevalue="none" stops tkinter from showing all three as half-selected
            # while the question is still unanswered
            tk.Radiobutton(grid, text=choice[1], value=choice[0], variable=answer_var,
                           tristatevalue="none", font=BODY_FONT, bg=CONTENT_BG).grid(row=row, column=column, sticky="w", padx=6)
            column = column + 1
        form["answers"].append(answer_var)
        row = row + 1

    # optional screenshot, only for a new audit and only if AI is ON
    form["screenshot"] = tk.StringVar(value="")
    if record is None and data["settings"]["ai_enabled"]:
        tk.Label(grid, text="Screenshot for AI review (optional, png/jpg/jpeg, max 4 MB)",
                 font=BOLD_FONT, bg=CONTENT_BG).grid(row=row, column=0, columnspan=5, sticky="w", pady=(14, 4))
        row = row + 1
        tk.Entry(grid, textvariable=form["screenshot"], font=BODY_FONT, width=50).grid(
            row=row, column=0, columnspan=2, sticky="w")
        make_button(grid, "Browse...", browse_screenshot).grid(row=row, column=2, sticky="w", padx=6)
        row = row + 1

    buttons = tk.Frame(grid, bg=CONTENT_BG)
    buttons.grid(row=row, column=0, columnspan=5, sticky="w", pady=20)
    if record is None:
        make_button(buttons, "Check and Save Audit", submit_form, primary=True).pack(side="left")
    else:
        make_button(buttons, "Save Changes", submit_form, primary=True).pack(side="left")
    make_button(buttons, "Cancel (Esc)", cancel_form).pack(side="left", padx=10)


# Open the "Measure from Screenshot" window. Its "Use" buttons fill in this form.
# For a new audit with AI on, the screenshot is also used for the AI review.
def open_screenshot_tool():
    use_for_ai = form["record"] is None and data["settings"]["ai_enabled"]
    screenshot_tool.open_tool(root, form, use_for_ai)


# Leave the form without saving.
def cancel_form():
    if form.get("record") is None:
        show_home()
    else:
        show_display_all()


# Read and validate every field of the form.
# Returns (values, errors). values is None if there are errors.
def read_form():
    errors = []
    page = form["page"].get().strip()
    auditor = form["auditor"].get().strip()
    if page == "":
        errors.append("Page name cannot be empty.")
    if auditor == "":
        errors.append("Auditor name cannot be empty.")

    pairs = []
    for i in range(3):
        text_color = form["pairs"][i][0].get().strip()
        background = form["pairs"][i][1].get().strip()
        name = "Color pair " + str(i + 1)
        if text_color == "" and background == "":
            if i == 0:
                errors.append("Color pair 1 is required (e.g. #333333 on #FFFFFF).")
            continue
        if not validators.is_valid_hex(text_color):
            errors.append(name + ": text color must be #RRGGBB, e.g. #333333.")
        if not validators.is_valid_hex(background):
            errors.append(name + ": background must be #RRGGBB, e.g. #FFFFFF.")
        if validators.is_valid_hex(text_color) and validators.is_valid_hex(background):
            pairs.append({"text": text_color.upper(), "background": background.upper()})

    font_size = validators.parse_positive_number(form["font"].get().strip())
    width = validators.parse_positive_number(form["width"].get().strip())
    height = validators.parse_positive_number(form["height"].get().strip())
    if font_size is None:
        errors.append("Body font size must be a number greater than 0, e.g. 16.")
    if width is None:
        errors.append("Button width must be a number greater than 0, e.g. 48.")
    if height is None:
        errors.append("Button height must be a number greater than 0, e.g. 48.")

    answers = []
    missing = []
    for i in range(10):
        answer = form["answers"][i].get()
        if answer == "":
            missing.append(str(i + 1))
        answers.append({"heuristic": i + 1, "answer": answer})
    if len(missing) > 0:
        errors.append("Please answer checklist question(s): " + ", ".join(missing) + ".")

    if len(errors) > 0:
        return None, errors

    values = {
        "page_name": page,
        "auditor": auditor,
        "color_pairs": pairs,
        "font_size": font_size,
        "button": {"width_px": width, "height_px": height, "touch": form["touch"].get()},
        "checklist": answers,
        "screenshot": form["screenshot"].get().strip()
    }
    return values, []


# Validate the form, then create a new audit or update the existing one.
def submit_form():
    values, errors = read_form()
    if values is None:
        messagebox.showerror("Please fix these fields", "\n".join(errors))
        return

    tone = data["settings"]["tone"]
    if form["record"] is None:
        # NEW AUDIT (compares with the latest earlier audit of the same page)
        record = audit_tools.new_record(data["audits"], values["page_name"], values["auditor"],
                                        values["color_pairs"], values["font_size"],
                                        values["button"], values["checklist"])
        audit_tools.add_comparison(data["audits"], record, tone)
        if values["screenshot"] != "":
            status_label.config(text="  Asking the AI to review the screenshot (up to 30 seconds)...")
            root.config(cursor="watch")
            root.update()
            audit_tools.add_ai_review(record, values["screenshot"])
            root.config(cursor="")
            if len(ai_review.messages) > 0:
                messagebox.showinfo("AI review", "\n".join(ai_review.messages))
        data["audits"].append(record)
        save()
        show_details(len(data["audits"]) - 1)
    else:
        # UPDATE: edit the record in place, re-check and re-score it
        index = form["index"]
        original = data["audits"][index]
        edited = copy.deepcopy(original)
        edited["page_name"] = values["page_name"]
        edited["auditor"] = values["auditor"]
        edited["measurements"]["color_pairs"] = values["color_pairs"]
        edited["measurements"]["font_size_px"] = values["font_size"]
        edited["measurements"]["button"] = values["button"]
        edited["checklist"] = values["checklist"]
        old_score = audit_tools.finish_update(original, edited)
        data["audits"][index] = edited
        save()
        messagebox.showinfo("Audit updated", "Score changed from " + str(old_score)
                            + " to " + str(edited["score"]) + ".")
        show_details(index)


# ---------------------------------------------------------------
# Screens
# ---------------------------------------------------------------

# Home screen: a short welcome.
def show_home():
    clear_content("Welcome to UI Roast")
    lines = [
        "UI Roast checks a web page against HCI guidelines, scores it out of 100,",
        "lists issues with fix suggestions, and saves every audit.",
        "",
        "Start with 'Add New Audit' on the left, or open 'All Audits' to see saved ones.",
        "",
        "Records loaded: " + str(len(data["audits"])),
        "Tone mode: " + tones.tone_name(data["settings"]["tone"])
    ]
    for line in lines:
        tk.Label(content, text=line, font=BODY_FONT, bg=CONTENT_BG, anchor="w").pack(fill="x")
    make_button(content, "Add New Audit", lambda: show_form(None, None), primary=True).pack(anchor="w", pady=16)


# All audits in a table with View / Update / Delete buttons.
def show_display_all():
    clear_content("All Audits")
    if len(data["audits"]) == 0:
        tk.Label(content, text="No records found.", font=BODY_FONT, bg=CONTENT_BG).pack(anchor="w")
        return
    tk.Label(content, text="Double-click an audit to see its full details.", font=BODY_FONT,
             bg=CONTENT_BG, fg="#475569").pack(anchor="w", pady=(0, 6))
    table = make_audit_table(content, all_audits_with_index())
    table.bind("<Double-1>", lambda event: view_selected(table))

    buttons = tk.Frame(content, bg=CONTENT_BG)
    buttons.pack(anchor="w", pady=10)
    make_button(buttons, "View Details", lambda: view_selected(table), primary=True).pack(side="left")
    make_button(buttons, "Update", lambda: update_selected(table)).pack(side="left", padx=8)
    make_button(buttons, "Delete", lambda: delete_selected(table)).pack(side="left")


# Open the details of the selected audit.
def view_selected(table):
    index = selected_index(table)
    if index is not None:
        show_details(index)


# Open the update form for the selected audit.
def update_selected(table):
    index = selected_index(table)
    if index is not None:
        show_form(data["audits"][index], index)


# Ask for confirmation, then delete the selected audit.
def delete_selected(table):
    index = selected_index(table)
    if index is not None:
        delete_audit(index)


# Show a summary, confirm, delete and save.
def delete_audit(index):
    audit = data["audits"][index]
    summary = (audit["id"] + " - " + audit["page_name"] + "\nAuditor: " + audit["auditor"]
               + "\nScore: " + str(audit["score"]) + "\nDate: " + audit["date"])
    if messagebox.askyesno("Delete audit?", "Delete this audit?\n\n" + summary):
        data["audits"].pop(index)
        save()
        messagebox.showinfo("Deleted", "Audit " + audit["id"] + " was deleted.")
        show_display_all()


# Full details of one audit.
def show_details(index):
    record = data["audits"][index]
    clear_content("Audit " + record["id"] + " - " + record["page_name"])
    buttons = tk.Frame(content, bg=CONTENT_BG)
    buttons.pack(side="bottom", anchor="w", pady=10)
    make_button(buttons, "Back to All Audits", show_display_all, primary=True).pack(side="left")
    make_button(buttons, "Update", lambda: show_form(record, index)).pack(side="left", padx=8)
    make_button(buttons, "Delete", lambda: delete_audit(index)).pack(side="left")
    lines = audit_tools.detail_lines(record, data["settings"]["tone"])
    make_text_box(content, lines[1:])  # skip the first line, it is already the title


# Search by page name, auditor, score band or issue keyword.
def show_search():
    clear_content("Search Audits")
    bar = tk.Frame(content, bg=CONTENT_BG)
    bar.pack(anchor="w", pady=(0, 10))
    tk.Label(bar, text="Search by", font=BODY_FONT, bg=CONTENT_BG).pack(side="left")
    field = ttk.Combobox(bar, values=["Page name", "Auditor", "Score band", "Issue keyword"],
                         state="readonly", font=BODY_FONT, width=14)
    field.current(0)
    field.pack(side="left", padx=8)
    keyword = tk.StringVar()
    entry = tk.Entry(bar, textvariable=keyword, font=BODY_FONT, width=24)
    entry.pack(side="left", padx=4)
    hint = tk.Label(content, text="Tip: for Score band type Good, Fair or Poor. "
                    "For issues try contrast, button, font or error.",
                    font=BODY_FONT, bg=CONTENT_BG, fg="#475569")
    hint.pack(anchor="w")
    results = tk.Frame(content, bg=CONTENT_BG)
    results.pack(fill="both", expand=True, pady=8)

    # run the search and show the results table
    def run_search():
        for widget in results.winfo_children():
            widget.destroy()
        text = keyword.get().strip().lower()
        choice = field.get()
        if text == "":
            messagebox.showerror("Search", "Please type something to search for.")
            return
        if choice == "Score band" and text not in ["good", "fair", "poor"]:
            messagebox.showerror("Search", "Score band must be Good, Fair or Poor.")
            return
        matches = []
        for i in range(len(data["audits"])):
            if audit_tools.audit_matches(data["audits"][i], choice, text):
                matches.append([i, data["audits"][i]])
        if len(matches) == 0:
            tk.Label(results, text="No matching audits.", font=BODY_FONT, bg=CONTENT_BG).pack(anchor="w")
            return
        tk.Label(results, text=str(len(matches)) + " matching audit(s). Double-click one to open it.",
                 font=BODY_FONT, bg=CONTENT_BG).pack(anchor="w")
        table = make_audit_table(results, matches)
        table.bind("<Double-1>", lambda event: view_selected(table))

    make_button(bar, "Search", run_search, primary=True).pack(side="left", padx=8)
    entry.bind("<Return>", lambda event: run_search())
    entry.focus_set()


# Summary report with a button to save it as a text file.
def show_report():
    clear_content("Summary Report")
    lines = report.build_report(data["audits"])

    # ask where to save, then write the file
    def save_report_file():
        filename = filedialog.asksaveasfilename(title="Save report", defaultextension=".txt",
                                                initialfile="report.txt",
                                                filetypes=[("Text files", "*.txt")])
        if filename:
            if report.save_report(lines, filename):
                messagebox.showinfo("Report saved", "Report saved to:\n" + filename)
            else:
                messagebox.showerror("Report", "Could not save the report.")

    if len(data["audits"]) > 0:
        buttons = tk.Frame(content, bg=CONTENT_BG)
        buttons.pack(side="bottom", anchor="w", pady=10)
        make_button(buttons, "Save Report to Text File", save_report_file, primary=True).pack(side="left")
    make_text_box(content, lines)


# Settings: tone mode and AI on/off. Saved right away.
def show_settings():
    clear_content("Settings")
    tk.Label(content, text="Tone mode", font=BOLD_FONT, bg=CONTENT_BG).pack(anchor="w")
    tone_var = tk.StringVar(value=data["settings"]["tone"])

    # save the new tone as soon as it is picked
    def change_tone():
        data["settings"]["tone"] = tone_var.get()
        save()

    descriptions = {
        "professional": "Professional - neutral, formal wording",
        "light_roast": "Light Roast - playful, still with a clear fix",
        "full_roast": "Full Roast - sarcastic, still with a clear fix"
    }
    for tone in ["professional", "light_roast", "full_roast"]:
        tk.Radiobutton(content, text=descriptions[tone], value=tone, variable=tone_var,
                       command=change_tone, font=BODY_FONT, bg=CONTENT_BG).pack(anchor="w", padx=12)

    tk.Label(content, text="AI screenshot review (Google Gemini)", font=BOLD_FONT,
             bg=CONTENT_BG).pack(anchor="w", pady=(20, 0))
    ai_var = tk.BooleanVar(value=data["settings"]["ai_enabled"])

    # save the AI setting and warn if the key is missing
    def change_ai():
        data["settings"]["ai_enabled"] = ai_var.get()
        save()
        if ai_var.get() and ai_review.get_api_key() == "":
            messagebox.showwarning("No API key", ai_review.API_KEY_ENV_VAR + " is not set, so the AI step "
                                   "will be skipped until you set it. See README.md.")

    tk.Checkbutton(content, text="Turn on AI review (advice only, never changes the score)",
                   variable=ai_var, command=change_ai, font=BODY_FONT, bg=CONTENT_BG).pack(anchor="w", padx=12)
    tk.Label(content, text="Settings are saved to audits.json as soon as you change them.",
             font=BODY_FONT, bg=CONTENT_BG, fg="#475569").pack(anchor="w", pady=(20, 0))


# Help screen.
def show_help():
    clear_content("Help")
    lines = [
        "HOW THE SCORE WORKS",
        "Rule checks (50 points, 3 checks worth 16.7 points each):",
        "  - Contrast: each text/background pair needs a WCAG ratio of 4.5:1 or more.",
        "    The contrast points are shared by the pairs (2 of 3 passing = 2/3 of the points).",
        "  - Font size: body text must be 16 px or more.",
        "  - Button size: 44x44 px or more on touch screens, 24x24 px otherwise.",
        "Checklist (50 points): 10 Nielsen heuristics, Yes = 1, Partly = 0.5, No = 0, total x 5.",
        "Bands: Good 80-100, Fair 60-79, Poor below 60.",
        "",
        "TIPS:",
        "  - Use your browser's developer tools (right-click > Inspect) to find colors and sizes.",
        "  - The 'Aa Sample' box in the form shows your colors and the contrast ratio live.",
        "  - Press Esc or Cancel to leave a form without saving.",
        "  - Adding a page name that already exists creates a new audit and shows what changed.",
        "  - Use Update to correct mistakes in an existing audit.",
        "  - AI suggestions are advice only and never change the score.",
        "  - The console version (python main.py) uses the same audits.json file."
    ]
    make_text_box(content, lines)


# Save and close the window.
def save_and_exit():
    storage.save_data(data)
    root.destroy()


# ---------------------------------------------------------------
# Main window
# ---------------------------------------------------------------

# Add one sidebar button.
def add_sidebar_button(sidebar, text, command):
    button = tk.Button(sidebar, text="  " + text, command=command, font=BODY_FONT, anchor="w",
                       bg=SIDEBAR_BG, fg="white", activebackground=SIDEBAR_HOVER,
                       activeforeground="white", relief="flat", padx=12, pady=8, cursor="hand2")
    button.pack(fill="x")
    button.bind("<Enter>", lambda event: button.config(bg=SIDEBAR_HOVER))
    button.bind("<Leave>", lambda event: button.config(bg=SIDEBAR_BG))


# Build the window, load the data and start the app.
def main():
    global data, root, content, title_label, status_label

    data = storage.load_data()

    root = tk.Tk()
    root.title("UI Roast - HCI Audit System")
    root.geometry("1150x760")
    root.minsize(950, 600)
    root.configure(bg=CONTENT_BG)

    style = ttk.Style()
    style.configure("Treeview", font=BODY_FONT, rowheight=30)
    style.configure("Treeview.Heading", font=BOLD_FONT)

    sidebar = tk.Frame(root, bg=SIDEBAR_BG, width=230)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)
    tk.Label(sidebar, text="UI Roast", font=("Segoe UI", 20, "bold"), bg=SIDEBAR_BG, fg="white").pack(
        anchor="w", padx=20, pady=(20, 0))
    tk.Label(sidebar, text="HCI Audit System", font=BODY_FONT, bg=SIDEBAR_BG, fg="#CBD5E1").pack(
        anchor="w", padx=20, pady=(0, 20))
    add_sidebar_button(sidebar, "Home", show_home)
    add_sidebar_button(sidebar, "Add New Audit", lambda: show_form(None, None))
    add_sidebar_button(sidebar, "All Audits", show_display_all)
    add_sidebar_button(sidebar, "Search", show_search)
    add_sidebar_button(sidebar, "Summary Report", show_report)
    add_sidebar_button(sidebar, "Settings", show_settings)
    add_sidebar_button(sidebar, "Help", show_help)
    add_sidebar_button(sidebar, "Save and Exit", save_and_exit)

    status_label = tk.Label(root, text="", font=BODY_FONT, bg="#E2E8F0", fg="#0F172A", anchor="w")
    status_label.pack(side="bottom", fill="x")

    main_area = tk.Frame(root, bg=CONTENT_BG)
    main_area.pack(side="left", fill="both", expand=True, padx=24, pady=16)
    title_label = tk.Label(main_area, text="", font=TITLE_FONT, bg=CONTENT_BG, fg="#0F172A", anchor="w")
    title_label.pack(fill="x", pady=(0, 12))
    content = tk.Frame(main_area, bg=CONTENT_BG)
    content.pack(fill="both", expand=True)

    root.protocol("WM_DELETE_WINDOW", save_and_exit)
    update_status()
    show_home()
    root.mainloop()


if __name__ == "__main__":
    main()
