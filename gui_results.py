# gui_results.py
# The results page of one audit: a big color-coded score, what changed since
# the last check, the measured checks, and a list of what to fix with clear
# suggestions. Buttons at the bottom: back, re-audit, edit, delete.

import tkinter as tk
from tkinter import messagebox

import gui_common
import checklist
import tones
import ai_review

app = gui_common.app

ANSWER_COLORS = {"y": "#15803D", "p": "#B45309", "n": "#B91C1C"}


# Show the results of the audit at position index in the list.
def show_details(index):
    record = app["data"]["audits"][index]
    tone = app["data"]["settings"]["tone"]
    issues = checklist.build_issues(record["rule_results"], record["checklist"])
    band = checklist.get_band(record["score"])

    gui_common.clear_content("Results: " + record["page_name"],
                             "Audit " + record["id"] + " by " + record["auditor"] + " on " + record["date"],
                             "list")
    content = app["content"]

    # action buttons always at the bottom
    actions = tk.Frame(content, bg=gui_common.PAGE_BG)
    actions.pack(side="bottom", fill="x", pady=(10, 0))
    gui_common.make_button(actions, "<  All audits", lambda: gui_common.go("list")).pack(side="left")
    gui_common.make_button(actions, "Delete", lambda: delete_audit(index), "danger").pack(side="right")
    gui_common.make_button(actions, "Edit (fix a typo)", lambda: gui_common.go("edit", index)).pack(
        side="right", padx=8)
    gui_common.make_button(actions, "Re-audit this page after fixing it",
                           lambda: gui_common.go("reaudit", index), "primary").pack(side="right")

    body = gui_common.make_scroll_area(content)

    # green "saved" message right after saving
    if app.get("banner"):
        box = tk.Frame(body, bg=gui_common.SUCCESS_BG, padx=14, pady=8)
        box.pack(fill="x", pady=(0, 6))
        tk.Label(box, text=app["banner"], font=gui_common.BOLD_FONT, bg=gui_common.SUCCESS_BG,
                 fg="#14532D", anchor="w", justify="left", wraplength=800).pack(fill="x")
        app["banner"] = ""

    draw_score_card(body, record, band, issues, tone)
    if record.get("comparison") is not None:
        draw_comparison(body, record["comparison"])
    draw_fix_list(body, issues, tone)
    draw_rule_checks(body, record)
    draw_checklist(body, record)
    if len(record.get("ai_findings", [])) > 0:
        draw_ai_findings(body, record["ai_findings"])
    if len(record.get("score_history", [])) > 1:
        draw_history(body, record["score_history"])


# A section title above a group of cards.
def section_title(parent, text):
    tk.Label(parent, text=text, font=gui_common.SECTION_FONT, bg=gui_common.PAGE_BG,
             fg=gui_common.TEXT, anchor="w").pack(fill="x", pady=(16, 2))


# The big score box with the band, the tone comment and a short explanation.
def draw_score_card(body, record, band, issues, tone):
    card = gui_common.make_card(body)
    row = tk.Frame(card, bg=gui_common.CARD_BG)
    row.pack(fill="x")
    color = gui_common.BAND_COLORS[band]
    score_box = tk.Frame(row, bg=color, padx=22, pady=10)
    score_box.pack(side="left")
    tk.Label(score_box, text=str(record["score"]), font=gui_common.BIG_NUMBER_FONT, bg=color,
             fg="white").pack()
    tk.Label(score_box, text="out of 100", font=gui_common.SMALL_FONT, bg=color, fg="white").pack()
    tk.Label(score_box, text=band.upper(), font=gui_common.BOLD_FONT, bg=color, fg="white").pack()

    text = tk.Frame(row, bg=gui_common.CARD_BG, padx=18)
    text.pack(side="left", fill="both", expand=True)
    tk.Label(text, text=tones.pick_line(tone, "band_" + band.lower()), font=gui_common.SECTION_FONT,
             bg=gui_common.CARD_BG, anchor="w", justify="left", wraplength=600).pack(fill="x")
    if len(issues) == 0:
        summary = "Nothing to fix."
    else:
        summary = str(len(issues)) + " thing(s) to fix. They are listed below with a suggestion for each."
    gui_common.paragraph(text, summary)
    gui_common.paragraph(text, "Score = measured checks (50 points: contrast, text size, button size) "
                         "+ checklist (50 points). Good is 80 or more, Fair 60 to 79, Poor below 60.",
                         color=gui_common.MUTED, font=gui_common.SMALL_FONT)


# What changed since the last audit of this page.
def draw_comparison(body, comparison):
    section_title(body, "What changed since your last check (" + comparison["previous_id"] + ", "
                  + comparison["previous_date"] + ")")
    card = gui_common.make_card(body)
    change = comparison["score_change"]
    if change > 0:
        badge_text = "Score +" + str(change)
        badge_color = gui_common.PASS_COLOR
    elif change < 0:
        badge_text = "Score " + str(change)
        badge_color = gui_common.FAIL_COLOR
    else:
        badge_text = "Score unchanged"
        badge_color = gui_common.MUTED
    top = tk.Frame(card, bg=gui_common.CARD_BG)
    top.pack(fill="x")
    gui_common.badge(top, badge_text, badge_color).pack(side="left")
    tk.Label(top, text="  from " + str(comparison["previous_score"]) + " to "
             + str(comparison["previous_score"] + change), font=gui_common.BODY_FONT,
             bg=gui_common.CARD_BG).pack(side="left")

    groups = [["Fixed", comparison["fixed"], gui_common.PASS_COLOR],
              ["Still open", comparison["still_open"], "#B45309"],
              ["New problems", comparison["new"], gui_common.FAIL_COLOR]]
    columns = tk.Frame(card, bg=gui_common.CARD_BG)
    columns.pack(fill="x", pady=(10, 4))
    for group in groups:
        column = tk.Frame(columns, bg=gui_common.CARD_BG)
        column.pack(side="left", fill="both", expand=True, anchor="n")
        tk.Label(column, text=group[0] + " (" + str(len(group[1])) + ")", font=gui_common.BOLD_FONT,
                 bg=gui_common.CARD_BG, fg=group[2], anchor="w").pack(fill="x")
        if len(group[1]) == 0:
            tk.Label(column, text="none", font=gui_common.SMALL_FONT, bg=gui_common.CARD_BG,
                     fg=gui_common.MUTED, anchor="w").pack(fill="x")
        for title in group[1]:
            tk.Label(column, text="- " + title, font=gui_common.SMALL_FONT, bg=gui_common.CARD_BG,
                     anchor="w", justify="left", wraplength=260).pack(fill="x")
    for line in comparison["comments"][:1]:
        gui_common.paragraph(card, line, color=gui_common.MUTED, font=gui_common.SMALL_FONT)
    if comparison.get("ai_remark"):
        gui_common.paragraph(card, "AI remark (advice only, may be inaccurate): " + comparison["ai_remark"],
                             color=gui_common.MUTED, font=gui_common.SMALL_FONT)


# Every issue as a card: title, the tone comment and how to fix it.
def draw_fix_list(body, issues, tone):
    section_title(body, "What to fix (" + str(len(issues)) + ")")
    if len(issues) == 0:
        card = gui_common.make_card(body)
        gui_common.paragraph(card, tones.pick_line(tone, "no_issues"), color=gui_common.PASS_COLOR)
        return
    number = 1
    for issue in issues:
        card = gui_common.make_card(body, 12)
        tk.Label(card, text=str(number) + ".  " + issue["title"], font=gui_common.BOLD_FONT,
                 bg=gui_common.CARD_BG, fg=gui_common.FAIL_COLOR, anchor="w").pack(fill="x")
        gui_common.paragraph(card, tones.issue_line(tone, issue), color=gui_common.MUTED,
                             font=("Segoe UI", 11, "italic"))
        fix_row = tk.Frame(card, bg=gui_common.CARD_BG)
        fix_row.pack(fill="x", pady=(4, 0))
        tk.Label(fix_row, text="How to fix:", font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG,
                 anchor="nw").pack(side="left", anchor="n")
        tk.Label(fix_row, text=issue["fix"], font=gui_common.BODY_FONT, bg=gui_common.CARD_BG,
                 anchor="w", justify="left", wraplength=680).pack(side="left", padx=8)
        number = number + 1


# The three measured checks with PASS/FAIL badges.
def draw_rule_checks(body, record):
    section_title(body, "Measured checks")
    card = gui_common.make_card(body, 12)
    for result in record["rule_results"]:
        row = tk.Frame(card, bg=gui_common.CARD_BG)
        row.pack(fill="x", pady=3)
        if result["passed"]:
            gui_common.badge(row, "PASS", gui_common.PASS_COLOR).pack(side="left")
        else:
            gui_common.badge(row, "FAIL", gui_common.FAIL_COLOR).pack(side="left")
        if result["rule"] == "contrast":
            text = ("Text contrast, pair " + str(result["pair"]) + ":  " + result["text"] + " on "
                    + result["background"] + "  =  " + format(result["value"], ".2f") + " : 1   (needs 4.5 : 1)")
        elif result["rule"] == "font_size":
            text = "Body text size:  " + str(result["value"]) + " px   (needs 16 px)"
        else:
            if result["touch"]:
                screen = "touch screen"
            else:
                screen = "mouse"
            text = ("Main button:  " + result["value"] + " px   (needs " + result["required"]
                    + " px on a " + screen + ")")
        tk.Label(row, text=text, font=gui_common.BODY_FONT, bg=gui_common.CARD_BG, anchor="w").pack(
            side="left", padx=10)


# The 10 checklist answers in two columns.
def draw_checklist(body, record):
    section_title(body, "Checklist answers")
    card = gui_common.make_card(body, 12)
    grid = tk.Frame(card, bg=gui_common.CARD_BG)
    grid.pack(fill="x")
    for item in record["checklist"]:
        heuristic = checklist.get_heuristic(item["heuristic"])
        position = item["heuristic"] - 1
        row = position % 5
        column = (position // 5) * 2
        tk.Label(grid, text=str(item["heuristic"]) + ". " + heuristic["name"], font=gui_common.BODY_FONT,
                 bg=gui_common.CARD_BG, anchor="w").grid(row=row, column=column, sticky="w", padx=(0, 8), pady=2)
        tk.Label(grid, text=checklist.ANSWER_WORDS[item["answer"]].capitalize(), font=gui_common.BOLD_FONT,
                 bg=gui_common.CARD_BG, fg=ANSWER_COLORS[item["answer"]]).grid(
            row=row, column=column + 1, sticky="w", padx=(0, 30))


# The optional AI suggestions, clearly labeled as advice.
def draw_ai_findings(body, findings):
    section_title(body, ai_review.AI_LABEL)
    for finding in findings:
        card = gui_common.make_card(body, 12)
        top = tk.Frame(card, bg=gui_common.CARD_BG)
        top.pack(fill="x")
        gui_common.badge(top, finding["severity"].upper(), gui_common.MUTED).pack(side="left")
        tk.Label(top, text=finding["issue"], font=gui_common.BOLD_FONT, bg=gui_common.CARD_BG,
                 anchor="w", justify="left", wraplength=680).pack(side="left", padx=10)
        gui_common.paragraph(card, "Suggestion: " + finding["suggestion"])


# Every score this audit has had (after edits).
def draw_history(body, history):
    section_title(body, "Score history (after edits)")
    card = gui_common.make_card(body, 12)
    for entry in history:
        tk.Label(card, text=entry["date"] + ":  " + str(entry["score"]), font=gui_common.BODY_FONT,
                 bg=gui_common.CARD_BG, anchor="w").pack(fill="x")


# Confirm, delete, save and go back to the list.
def delete_audit(index):
    audit = app["data"]["audits"][index]
    question = ("Delete this audit?\n\n" + audit["id"] + " - " + audit["page_name"] + "\nBy "
                + audit["auditor"] + ", score " + str(audit["score"]) + ", " + audit["date"]
                + "\n\nThis cannot be undone.")
    if messagebox.askyesno("Delete audit?", question, icon="warning"):
        app["data"]["audits"].pop(index)
        gui_common.save()
        gui_common.go("list")
