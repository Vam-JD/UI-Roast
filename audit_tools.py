# audit_tools.py
# Shared audit logic used by BOTH the console app (main.py) and the
# window app (gui.py): building a record, checking and scoring it,
# comparing with the previous audit, the AI step, and the detail text.

import datetime

import rules
import checklist
import compare
import tones
import ai_review
import storage


# Today's date as text, e.g. "2026-12-03".
def today():
    return datetime.date.today().isoformat()


# Run the rule checks and compute the score for a record (changes the record).
def evaluate(record):
    record["rule_results"] = rules.run_all_checks(record["measurements"])
    record["score"] = checklist.calculate_score(record["rule_results"], record["checklist"])


# Create a new, checked and scored audit record (not saved yet).
def new_record(audits, page_name, auditor, color_pairs, font_size, button, answers):
    date = today()
    record = {
        "id": storage.next_id(audits),
        "page_name": page_name,
        "auditor": auditor,
        "date": date,
        "measurements": {
            "color_pairs": color_pairs,
            "font_size_px": font_size,
            "button": button
        },
        "rule_results": [],
        "checklist": answers,
        "ai_findings": [],
        "comparison": None,
        "score": 0,
        "score_history": []
    }
    evaluate(record)
    record["score_history"].append({"date": date, "score": record["score"]})
    return record


# If this page name was audited before, compare with the latest earlier audit
# and save the comparison inside the new record.
def add_comparison(audits, record, tone):
    previous = compare.find_previous_audit(audits, record["page_name"])
    if previous is not None:
        record["comparison"] = compare.compare_audits(previous, record, tone)


# Join a list of words with commas, or return "none" if the list is empty.
def join_or_none(items):
    if len(items) == 0:
        return "none"
    return ", ".join(items)


# Build a short text describing the comparison, for the AI prompt.
def change_summary_text(comparison):
    if comparison is None:
        return ""
    new_score = comparison["previous_score"] + comparison["score_change"]
    text = "score " + str(comparison["previous_score"]) + " -> " + str(new_score) + "; "
    text = text + "fixed: " + join_or_none(comparison["fixed"]) + "; "
    text = text + "still open: " + join_or_none(comparison["still_open"]) + "; "
    text = text + "new: " + join_or_none(comparison["new"]) + "."
    return text


# Optional AI step: advice only, it never changes the score.
# Returns True if AI findings were added.
def add_ai_review(record, screenshot):
    if screenshot == "":
        return False
    ai_result = ai_review.review_screenshot(screenshot, record["page_name"],
                                            change_summary_text(record["comparison"]))
    if ai_result is None:
        return False
    record["ai_findings"] = ai_result["findings"]
    if record["comparison"] is not None and ai_result["remark"] != "":
        record["comparison"]["ai_remark"] = ai_result["remark"]
    return True


# After an update: re-run the checks, recompute the score and push the
# scores into score_history. Returns the old score.
def finish_update(original, edited):
    old_score = original["score"]
    evaluate(edited)
    history = edited.get("score_history", [])
    if len(history) == 0:
        history.append({"date": original["date"], "score": old_score})
    history.append({"date": today(), "score": edited["score"]})
    edited["score_history"] = history
    return old_score


# Build the full details of one audit as a list of text lines (current tone).
def detail_lines(record, tone):
    lines = []
    issues = checklist.build_issues(record["rule_results"], record["checklist"])
    band = checklist.get_band(record["score"])

    lines.append("Audit " + record["id"] + " - " + record["page_name"])
    lines.append("Auditor: " + record["auditor"])
    lines.append("Date:    " + record["date"])
    lines.append("Score:   " + str(record["score"]) + "/100  (" + band + ")  -  Issues: " + str(len(issues)))
    lines.append(tones.pick_line(tone, "band_" + band.lower()))

    lines.append("")
    lines.append("Rule checks:")
    for result in record["rule_results"]:
        if result["passed"]:
            status = "PASS"
        else:
            status = "FAIL"
        if result["rule"] == "contrast":
            lines.append("  [" + status + "] Contrast pair " + str(result["pair"]) + ": " + result["text"]
                         + " on " + result["background"] + " = " + format(result["value"], ".2f")
                         + ":1 (needs 4.5:1)")
        elif result["rule"] == "font_size":
            lines.append("  [" + status + "] Body font size: " + str(result["value"]) + " px (needs 16 px)")
        elif result["rule"] == "button_size":
            if result["touch"]:
                screen = "touch screen"
            else:
                screen = "non-touch screen"
            lines.append("  [" + status + "] Main button: " + result["value"] + " px (needs "
                         + result["required"] + " on a " + screen + ")")

    lines.append("")
    lines.append("Checklist answers:")
    for item in record["checklist"]:
        heuristic = checklist.get_heuristic(item["heuristic"])
        lines.append("  " + str(item["heuristic"]).rjust(2) + ". " + heuristic["name"].ljust(36)
                     + checklist.ANSWER_WORDS[item["answer"]])

    lines.append("")
    lines.append("Issues and fixes:")
    if len(issues) == 0:
        lines.append("  " + tones.pick_line(tone, "no_issues"))
    number = 1
    for issue in issues:
        lines.append("  " + str(number) + ") " + issue["title"])
        lines.append("     " + tones.issue_line(tone, issue))
        lines.append("     Fix: " + issue["fix"])
        number = number + 1

    comparison = record.get("comparison")
    if comparison is not None:
        lines.append("")
        lines.append("What changed since " + comparison["previous_id"] + " (" + comparison["previous_date"] + "):")
        for line in comparison["comments"]:
            lines.append("  - " + line)
        if comparison.get("ai_remark"):
            lines.append("  AI remark (advice only, may be inaccurate): " + comparison["ai_remark"])

    if len(record.get("ai_findings", [])) > 0:
        lines.append("")
        lines.append(ai_review.AI_LABEL + ":")
        for finding in record["ai_findings"]:
            lines.append("  [" + finding["severity"].upper() + "] " + finding["issue"])
            lines.append("     Suggestion: " + finding["suggestion"])

    history = record.get("score_history", [])
    if len(history) > 1:
        lines.append("")
        lines.append("Score history:")
        for entry in history:
            lines.append("  " + entry["date"] + ": " + str(entry["score"]))
    return lines


# Return True if an audit matches a search (case-insensitive).
# field is "Page name", "Auditor", "Score band" or "Issue keyword".
def audit_matches(audit, field, keyword):
    keyword = keyword.lower()
    if field == "Page name":
        return keyword in audit["page_name"].lower()
    if field == "Auditor":
        return keyword in audit["auditor"].lower()
    if field == "Score band":
        return checklist.get_band(audit["score"]).lower() == keyword
    for issue in checklist.build_issues(audit["rule_results"], audit["checklist"]):
        if keyword in issue["title"].lower() or keyword in issue["fix"].lower():
            return True
    return False
