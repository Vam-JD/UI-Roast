# gui.py
# UI Roast - window (GUI) version, built with tkinter (part of Python).
# Run with:  python gui.py
# It uses the same data file and the same checks as the console app (main.py).
#
# The window code is split into four files:
#   gui.py         - main window, sidebar, Home, All Audits, Search, Report, Settings, Help
#   gui_wizard.py  - the step-by-step audit (new audit, re-audit, edit)
#   gui_results.py - the results page of one audit
#   gui_common.py  - shared look, helpers and navigation

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog

import storage
import checklist
import tones
import ai_review
import report
import audit_tools
import gui_common
import gui_wizard
import gui_results

app = gui_common.app


# ---------------------------------------------------------------
# Shared pieces for the list screens
# ---------------------------------------------------------------

# Make a table of audits. Each row's id is the audit's position in data["audits"].
def make_audit_table(parent, audits_with_index):
    columns = ["id", "page", "auditor", "score", "band", "issues", "date"]
    headings = ["ID", "Page", "Auditor", "Score", "Band", "To fix", "Date"]
    widths = [80, 210, 190, 70, 70, 70, 110]
    frame = tk.Frame(parent, bg=gui_common.PAGE_BG)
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
    # double-click or Enter opens the results
    table.bind("<Double-1>", lambda event: open_selected(table, "details"))
    table.bind("<Return>", lambda event: open_selected(table, "details"))
    return table


# Open the selected audit on a screen ("details", "edit" or "reaudit").
def open_selected(table, screen):
    selection = table.selection()
    if len(selection) == 0:
        messagebox.showinfo("Choose an audit", "First click an audit in the table, then press the button.")
        return
    gui_common.go(screen, int(selection[0]))


# Delete the selected audit after asking.
def delete_selected(table):
    selection = table.selection()
    if len(selection) == 0:
        messagebox.showinfo("Choose an audit", "First click an audit in the table, then press Delete.")
        return
    gui_results.delete_audit(int(selection[0]))


# Buttons under a table: Open, Re-audit, Edit, Delete.
def table_buttons(parent, table):
    buttons = tk.Frame(parent, bg=gui_common.PAGE_BG)
    buttons.pack(fill="x", pady=10)
    gui_common.make_button(buttons, "Open results", lambda: open_selected(table, "details"),
                           "primary").pack(side="left")
    gui_common.make_button(buttons, "Re-audit after fixing", lambda: open_selected(table, "reaudit")).pack(
        side="left", padx=8)
    gui_common.make_button(buttons, "Edit (fix a typo)", lambda: open_selected(table, "edit")).pack(side="left")
    gui_common.make_button(buttons, "Delete", lambda: delete_selected(table), "danger").pack(side="right")


# A list of [index, audit] pairs for all audits.
def all_audits_with_index():
    result = []
    for i in range(len(app["data"]["audits"])):
        result.append([i, app["data"]["audits"][i]])
    return result


# ---------------------------------------------------------------
# Home
# ---------------------------------------------------------------

# Home: what the app does, how it works in 3 steps, and a big Start button.
def show_home():
    gui_common.clear_content("Is your web page easy to use?",
                             "UI Roast checks a web page against HCI guidelines and tells you exactly what to fix.",
                             "home")
    body = gui_common.make_scroll_area(app["content"])

    tk.Label(body, text="How it works", font=gui_common.SECTION_FONT, bg=gui_common.PAGE_BG,
             anchor="w").pack(fill="x", pady=(0, 4))
    steps = tk.Frame(body, bg=gui_common.PAGE_BG)
    steps.pack(fill="x")
    how = [
        ["1", "Measure the page", "Colors, text size and button size. Type them, or measure them "
                                  "on a screenshot with the mouse."],
        ["2", "Answer 10 questions", "Short Yes / Partly / No questions about how easy the page is "
                                     "to use, with hints on what to look for."],
        ["3", "Get your score", "A score out of 100 and a list of what to fix. Check the page "
                                "again later to see what improved."]
    ]
    for item in how:
        outer = tk.Frame(steps, bg=gui_common.BORDER, padx=1, pady=1)
        outer.pack(side="left", fill="both", expand=True, padx=(0, 10))
        card = tk.Frame(outer, bg=gui_common.CARD_BG, padx=14, pady=12)
        card.pack(fill="both", expand=True)
        tk.Label(card, text=item[0], font=("Segoe UI", 18, "bold"), bg=gui_common.ACCENT, fg="white",
                 width=2).pack(anchor="w")
        tk.Label(card, text=item[1], font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w").pack(
            fill="x", pady=(8, 2))
        tk.Label(card, text=item[2], font=gui_common.SMALL_FONT, bg=gui_common.CARD_BG, fg=gui_common.MUTED,
                 anchor="w", justify="left", wraplength=240).pack(fill="x")

    start = tk.Frame(body, bg=gui_common.PAGE_BG)
    start.pack(fill="x", pady=18)
    tk.Button(start, text="Start a new audit  >", command=lambda: navigate("new"), font=("Segoe UI", 14, "bold"),
              bg=gui_common.ACCENT, fg="white", activebackground=gui_common.ACCENT_DARK,
              activeforeground="white", relief="flat", padx=26, pady=10, cursor="hand2").pack(side="left")
    tk.Label(start, text="Takes about 5 minutes. Nothing is saved until the last step.",
             font=gui_common.SMALL_FONT, bg=gui_common.PAGE_BG, fg=gui_common.MUTED).pack(side="left", padx=14)

    audits = app["data"]["audits"]
    if len(audits) > 0:
        tk.Label(body, text="Recent audits", font=gui_common.SECTION_FONT, bg=gui_common.PAGE_BG,
                 anchor="w").pack(fill="x", pady=(8, 4))
        recent = []
        for i in range(len(audits) - 1, -1, -1):
            if len(recent) < 3:
                recent.append(i)
        for index in recent:
            audit = audits[index]
            card = gui_common.make_card(body, 10)
            band = checklist.get_band(audit["score"])
            gui_common.badge(card, str(audit["score"]) + " " + band, gui_common.BAND_COLORS[band]).pack(side="left")
            tk.Label(card, text="  " + audit["page_name"] + "   (" + audit["id"] + ", " + audit["date"] + ")",
                     font=gui_common.BODY_FONT, bg=gui_common.CARD_BG).pack(side="left")
            # default argument keeps the right audit for each button
            gui_common.make_button(card, "Open results",
                                   lambda number=index: gui_common.go("details", number)).pack(side="right")
        gui_common.make_button(body, "See all " + str(len(audits)) + " audits",
                               lambda: navigate("list")).pack(anchor="w", pady=6)


# ---------------------------------------------------------------
# All audits
# ---------------------------------------------------------------

def show_display_all():
    gui_common.clear_content("All audits", "Click an audit, then choose a button below. "
                             "Double-click to open its results.", "list")
    content = app["content"]
    if len(app["data"]["audits"]) == 0:
        card = gui_common.make_card(content)
        gui_common.paragraph(card, "No records found. You have not audited any pages yet.")
        gui_common.make_button(card, "Start a new audit", lambda: navigate("new"), "primary").pack(
            anchor="w", pady=(10, 0))
        return
    table = make_audit_table(content, all_audits_with_index())
    table_buttons(content, table)
    gui_common.paragraph(content, "Re-audit: check the page again after fixing it (a new audit is made "
                         "and compared with this one).   Edit: correct a mistake in this audit.",
                         color=gui_common.MUTED, font=gui_common.SMALL_FONT)


# ---------------------------------------------------------------
# Search
# ---------------------------------------------------------------

SEARCH_HINTS = {
    "Page name": "Type part of a page name, e.g. login",
    "Auditor": "Type part of a person's name, e.g. juan",
    "Score band": "Type Good, Fair or Poor",
    "Issue keyword": "Type a problem word, e.g. contrast, button, font, error"
}


def show_search():
    gui_common.clear_content("Search audits", "1. Choose what to search by.   2. Type a word.   "
                             "3. Press Search or Enter.", "search")
    content = app["content"]
    bar = tk.Frame(content, bg=gui_common.PAGE_BG)
    bar.pack(fill="x", pady=(0, 4))
    tk.Label(bar, text="Search by", font=gui_common.BODY_FONT, bg=gui_common.PAGE_BG).pack(side="left")
    field = ttk.Combobox(bar, values=list(SEARCH_HINTS.keys()), state="readonly", font=gui_common.BODY_FONT,
                         width=14)
    field.current(0)
    field.pack(side="left", padx=8)
    keyword = tk.StringVar()
    entry = tk.Entry(bar, textvariable=keyword, font=gui_common.BODY_FONT, width=26, relief="solid", borderwidth=1)
    entry.pack(side="left", padx=4, ipady=4)
    hint = tk.Label(content, text=SEARCH_HINTS["Page name"], font=gui_common.SMALL_FONT,
                    bg=gui_common.PAGE_BG, fg=gui_common.MUTED, anchor="w")
    hint.pack(fill="x")
    field.bind("<<ComboboxSelected>>", lambda event: hint.config(text=SEARCH_HINTS[field.get()]))
    results = tk.Frame(content, bg=gui_common.PAGE_BG)
    results.pack(fill="both", expand=True, pady=8)

    # run the search and show the results table
    def run_search():
        for widget in results.winfo_children():
            widget.destroy()
        text = keyword.get().strip().lower()
        choice = field.get()
        if text == "":
            gui_common.paragraph(results, "Type something to search for first.", color=gui_common.FAIL_COLOR)
            return
        if choice == "Score band" and text not in ["good", "fair", "poor"]:
            gui_common.paragraph(results, "For Score band, type Good, Fair or Poor.", color=gui_common.FAIL_COLOR)
            return
        matches = []
        for i in range(len(app["data"]["audits"])):
            if audit_tools.audit_matches(app["data"]["audits"][i], choice, text):
                matches.append([i, app["data"]["audits"][i]])
        if len(matches) == 0:
            gui_common.paragraph(results, "No matching audits. Try a shorter word or another 'Search by'.")
            return
        gui_common.paragraph(results, str(len(matches)) + " matching audit(s).")
        table = make_audit_table(results, matches)
        table_buttons(results, table)

    gui_common.make_button(bar, "Search", run_search, "primary").pack(side="left", padx=8)
    entry.bind("<Return>", lambda event: run_search())
    entry.focus_set()


# ---------------------------------------------------------------
# Summary report
# ---------------------------------------------------------------

# Find the fix suggestion for an issue title (used for the most common issue).
def fix_for_issue(title):
    for audit in app["data"]["audits"]:
        for issue in checklist.build_issues(audit["rule_results"], audit["checklist"]):
            if issue["title"] == title:
                return issue["fix"]
    return ""


# A small number card for the report.
def stat_card(parent, label, value, note):
    outer = tk.Frame(parent, bg=gui_common.BORDER, padx=1, pady=1)
    outer.pack(side="left", fill="both", expand=True, padx=(0, 10))
    card = tk.Frame(outer, bg=gui_common.CARD_BG, padx=14, pady=10)
    card.pack(fill="both", expand=True)
    tk.Label(card, text=label, font=gui_common.SMALL_FONT, bg=gui_common.CARD_BG, fg=gui_common.MUTED,
             anchor="w").pack(fill="x")
    tk.Label(card, text=value, font=("Segoe UI", 22, "bold"), bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
    tk.Label(card, text=note, font=gui_common.SMALL_FONT, bg=gui_common.CARD_BG, anchor="w",
             justify="left", wraplength=200).pack(fill="x")


def show_report():
    gui_common.clear_content("Summary report", "An overview of every audit saved so far.", "report")
    content = app["content"]
    numbers = report.summary_numbers(app["data"]["audits"])
    if numbers is None:
        card = gui_common.make_card(content)
        gui_common.paragraph(card, "No records found. The report appears after your first audit.")
        return

    # save the report as a text file
    def save_report_file():
        filename = filedialog.asksaveasfilename(title="Save report", defaultextension=".txt",
                                                initialfile="report.txt", filetypes=[("Text files", "*.txt")])
        if filename:
            if report.save_report(report.build_report(app["data"]["audits"]), filename):
                messagebox.showinfo("Report saved", "The report was saved to:\n" + filename)
            else:
                messagebox.showerror("Report", "Could not save the report.")

    buttons = tk.Frame(content, bg=gui_common.PAGE_BG)
    buttons.pack(side="bottom", fill="x", pady=10)
    gui_common.make_button(buttons, "Save report as a text file...", save_report_file, "primary").pack(side="left")

    body = gui_common.make_scroll_area(content)
    row = tk.Frame(body, bg=gui_common.PAGE_BG)
    row.pack(fill="x", pady=4)
    stat_card(row, "Total audits", str(numbers["total"]), "pages checked")
    stat_card(row, "Average score", format(numbers["average"], ".1f"),
              checklist.get_band(int(numbers["average"] + 0.5)))
    stat_card(row, "Highest", str(numbers["highest"]["score"]), numbers["highest"]["page_name"])
    stat_card(row, "Lowest", str(numbers["lowest"]["score"]), numbers["lowest"]["page_name"])

    tk.Label(body, text="Audits per band", font=gui_common.SECTION_FONT, bg=gui_common.PAGE_BG,
             anchor="w").pack(fill="x", pady=(16, 4))
    card = gui_common.make_card(body, 12)
    for band in [["Good", "80 to 100"], ["Fair", "60 to 79"], ["Poor", "below 60"]]:
        line = tk.Frame(card, bg=gui_common.CARD_BG)
        line.pack(fill="x", pady=3)
        gui_common.badge(line, band[0], gui_common.BAND_COLORS[band[0]]).pack(side="left")
        tk.Label(line, text="  " + str(numbers["bands"][band[0]]) + " audit(s)   (score " + band[1] + ")",
                 font=gui_common.BODY_FONT, bg=gui_common.CARD_BG).pack(side="left")

    tk.Label(body, text="Most common problem", font=gui_common.SECTION_FONT, bg=gui_common.PAGE_BG,
             anchor="w").pack(fill="x", pady=(16, 4))
    card = gui_common.make_card(body, 12)
    if numbers["most_common_count"] == 0:
        gui_common.paragraph(card, "None. No problems were found in any audit.")
    else:
        tk.Label(card, text=numbers["most_common"] + "  (found in " + str(numbers["most_common_count"])
                 + " audits)", font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, fg=gui_common.FAIL_COLOR,
                 anchor="w").pack(fill="x")
        gui_common.paragraph(card, "How to fix: " + fix_for_issue(numbers["most_common"]))


# ---------------------------------------------------------------
# Settings
# ---------------------------------------------------------------

def show_settings():
    gui_common.clear_content("Settings", "Changes are saved as soon as you click them.", "settings")
    body = gui_common.make_scroll_area(app["content"])
    settings = app["data"]["settings"]

    tk.Label(body, text="Feedback tone", font=gui_common.SECTION_FONT, bg=gui_common.PAGE_BG,
             anchor="w").pack(fill="x")
    gui_common.paragraph(body, "How the comments on your results sound. The fix suggestions are always "
                         "plain and professional.", color=gui_common.MUTED)
    tone_var = tk.StringVar(value=settings["tone"])

    # save the new tone as soon as it is picked
    def change_tone():
        settings["tone"] = tone_var.get()
        gui_common.save()

    descriptions = {
        "professional": "Professional: neutral, formal wording",
        "light_roast": "Light Roast: playful jokes about the problems",
        "full_roast": "Full Roast: sarcastic, for people who can take it"
    }
    for tone in ["professional", "light_roast", "full_roast"]:
        card = gui_common.make_card(body, 10)
        tk.Radiobutton(card, text=descriptions[tone], value=tone, variable=tone_var, command=change_tone,
                       font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
        gui_common.paragraph(card, "Example: \"" + tones.TONES[tone]["band_fair"][0] + "\"",
                             color=gui_common.MUTED, font=gui_common.SMALL_FONT)

    tk.Label(body, text="AI screenshot review (optional)", font=gui_common.SECTION_FONT,
             bg=gui_common.PAGE_BG, anchor="w").pack(fill="x", pady=(18, 0))
    gui_common.paragraph(body, "When this is on, a new audit gets an extra optional step where Google "
                         "Gemini looks at a screenshot and suggests improvements. Advice only: it never "
                         "changes the score.", color=gui_common.MUTED)
    card = gui_common.make_card(body, 12)
    ai_var = tk.BooleanVar(value=settings["ai_enabled"])

    # save the AI setting
    def change_ai():
        settings["ai_enabled"] = ai_var.get()
        gui_common.save()

    tk.Checkbutton(card, text="Turn on the AI screenshot review", variable=ai_var, command=change_ai,
                   font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
    if ai_review.get_api_key() == "":
        gui_common.paragraph(card, "No API key found on this computer. To use the AI, set the "
                             "GEMINI_API_KEY environment variable and restart the app (see README.md).",
                             color=gui_common.FAIL_COLOR, font=gui_common.SMALL_FONT)
    else:
        gui_common.paragraph(card, "API key found.", color=gui_common.PASS_COLOR, font=gui_common.SMALL_FONT)


# ---------------------------------------------------------------
# Help
# ---------------------------------------------------------------

HELP_TOPICS = [
    ["How do I check a page?",
     "Press 'New audit' and follow the steps. Each step explains what to enter and how to find it. "
     "Use Next and Back to move, and check everything on the Review step before saving."],
    ["How do I find colors and sizes?",
     "Press 'Measure on a screenshot' in the wizard. Open a PNG screenshot of your page (Win + Shift + S, "
     "then save it), then drag a box around text or the button and press the 'Use' buttons. "
     "Or right-click the page in Chrome/Edge and choose Inspect."],
    ["What is a contrast ratio?",
     "How different the text color is from the background, from 1 : 1 (same color) to 21 : 1 (black on "
     "white). Body text needs at least 4.5 : 1 to be readable for most people."],
    ["What does the score mean?",
     "Up to 50 points for the measured checks (contrast, text size, button size) and up to 50 for the "
     "checklist (Yes = 5, Partly = 2.5, No = 0 per question). Good: 80 or more. Fair: 60 to 79. Poor: below 60."],
    ["I fixed my page. How do I check it again?",
     "Open the old audit and press 'Re-audit this page after fixing it'. The old values are copied in, "
     "so you only change what you fixed. The results then show what was fixed, what is still open and what is new."],
    ["I made a typo in an audit.",
     "Open the audit and press 'Edit (fix a typo)'. You get the Review step with an Edit button for each "
     "part. The score is recalculated when you save."],
    ["Where is my data?",
     "In the file audits.json next to the app. It is saved after every change and loaded when the app "
     "starts. The console version (python main.py) uses the same file."],
    ["What is the AI review?",
     "An optional extra (Settings). Google Gemini looks at a screenshot and gives suggestions. They are "
     "advice only, may be wrong, and never change the score."]
]


def show_help():
    gui_common.clear_content("Help", "Answers to common questions.", "help")
    body = gui_common.make_scroll_area(app["content"])
    for topic in HELP_TOPICS:
        card = gui_common.make_card(body, 12)
        tk.Label(card, text=topic[0], font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG, anchor="w").pack(fill="x")
        gui_common.paragraph(card, topic[1])


# ---------------------------------------------------------------
# Main window
# ---------------------------------------------------------------

# Go to a screen from the sidebar (asks first if an audit is unfinished).
def navigate(name):
    if not gui_common.ok_to_leave():
        return
    gui_common.go(name)


# Save and close the window (asks first if an audit is unfinished).
def save_and_exit():
    if not gui_common.ok_to_leave():
        return
    storage.save_data(app["data"])
    app["root"].destroy()


# Add one sidebar button.
def add_sidebar_button(sidebar, key, text, command):
    button = tk.Button(sidebar, text="   " + text, command=command, font=gui_common.BODY_FONT, anchor="w",
                       bg=gui_common.SIDEBAR_BG, fg="white", activebackground=gui_common.SIDEBAR_HOVER,
                       activeforeground="white", relief="flat", padx=12, pady=9, cursor="hand2")
    button.pack(fill="x")
    # hover effect, but keep the highlight of the current screen
    button.bind("<Enter>", lambda event: hover(key, True))
    button.bind("<Leave>", lambda event: hover(key, False))
    if key != "":
        app["sidebar_buttons"][key] = button
    return button


# Change a sidebar button's color when the mouse is over it.
def hover(key, inside):
    if key == "" or key == app["active"]:
        return
    if inside:
        app["sidebar_buttons"][key].config(bg=gui_common.SIDEBAR_HOVER)
    else:
        app["sidebar_buttons"][key].config(bg=gui_common.SIDEBAR_BG)


# Build the window, load the data and start the app.
def main():
    app["data"] = storage.load_data()
    root = tk.Tk()
    app["root"] = root
    root.title("UI Roast - HCI Audit System")
    root.geometry("1180x800")
    root.minsize(1000, 640)
    root.configure(bg=gui_common.PAGE_BG)

    style = ttk.Style()
    style.configure("Treeview", font=gui_common.BODY_FONT, rowheight=32)
    style.configure("Treeview.Heading", font=gui_common.BOLD_FONT)

    # register every screen so other files can open them with gui_common.go(...)
    app["pages"] = {
        "home": show_home,
        "new": gui_wizard.start_new,
        "list": show_display_all,
        "search": show_search,
        "report": show_report,
        "settings": show_settings,
        "help": show_help,
        "details": gui_results.show_details,
        "edit": gui_wizard.start_edit,
        "reaudit": gui_wizard.start_reaudit
    }

    sidebar = tk.Frame(root, bg=gui_common.SIDEBAR_BG, width=230)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)
    tk.Label(sidebar, text="UI Roast", font=("Segoe UI", 20, "bold"), bg=gui_common.SIDEBAR_BG,
             fg="white").pack(anchor="w", padx=20, pady=(20, 0))
    tk.Label(sidebar, text="HCI Audit System", font=gui_common.BODY_FONT, bg=gui_common.SIDEBAR_BG,
             fg="#CBD5E1").pack(anchor="w", padx=20, pady=(0, 20))
    add_sidebar_button(sidebar, "home", "Home", lambda: navigate("home"))
    add_sidebar_button(sidebar, "new", "New audit", lambda: navigate("new"))
    add_sidebar_button(sidebar, "list", "All audits", lambda: navigate("list"))
    add_sidebar_button(sidebar, "search", "Search", lambda: navigate("search"))
    add_sidebar_button(sidebar, "report", "Summary report", lambda: navigate("report"))
    add_sidebar_button(sidebar, "settings", "Settings", lambda: navigate("settings"))
    add_sidebar_button(sidebar, "help", "Help", lambda: navigate("help"))
    exit_button = add_sidebar_button(sidebar, "", "Save and exit", save_and_exit)
    exit_button.pack_forget()
    exit_button.pack(side="bottom", fill="x", pady=(0, 12))

    app["status"] = tk.Label(root, text="", font=gui_common.SMALL_FONT, bg="#E2E8F0", fg=gui_common.TEXT,
                             anchor="w", pady=4)
    app["status"].pack(side="bottom", fill="x")

    main_area = tk.Frame(root, bg=gui_common.PAGE_BG)
    main_area.pack(side="left", fill="both", expand=True, padx=26, pady=16)
    app["title"] = tk.Label(main_area, text="", font=gui_common.TITLE_FONT, bg=gui_common.PAGE_BG,
                            fg=gui_common.TEXT, anchor="w")
    app["title"].pack(fill="x")
    app["subtitle"] = tk.Label(main_area, text="", font=gui_common.BODY_FONT, bg=gui_common.PAGE_BG,
                               fg=gui_common.MUTED, anchor="w", justify="left", wraplength=880)
    app["content"] = tk.Frame(main_area, bg=gui_common.PAGE_BG)
    app["content"].pack(fill="both", expand=True, pady=(8, 0))

    root.protocol("WM_DELETE_WINDOW", save_and_exit)
    gui_common.update_status()
    show_home()
    root.mainloop()


if __name__ == "__main__":
    main()
