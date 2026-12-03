# checklist.py
# The 10 Nielsen usability heuristics, scoring, score bands and the issue list.

import tones

# Each heuristic has a number, a short name, a yes/partly/no question,
# and a plain-language hint of what to look for on the page.
HEURISTICS = [
    {"number": 1, "name": "Visibility of system status",
     "question": "Does the page show feedback for actions (loading, success, current page)?",
     "hint": "Look for a loading spinner or message after clicking, a 'Saved!' or 'Sent!' message, the current page highlighted in the menu."},
    {"number": 2, "name": "Match with the real world",
     "question": "Does the page use familiar words and icons instead of jargon?",
     "hint": "Look for everyday words (not code words), icons people recognise (home, search, cart), steps in a natural order."},
    {"number": 3, "name": "User control and freedom",
     "question": "Can users easily go back, cancel, or undo actions?",
     "hint": "Look for a Back or Cancel button, a way to undo, a logo or Home link that goes back to the start."},
    {"number": 4, "name": "Consistency and standards",
     "question": "Are colors, buttons, and labels consistent across the page?",
     "hint": "Look for the same button style, colors and fonts everywhere, links that look like links, menus in the same place."},
    {"number": 5, "name": "Error prevention",
     "question": "Does the page prevent mistakes (e.g. form checks, confirmations)?",
     "hint": "Look for required fields marked, a check before submitting a form, 'Are you sure?' before deleting."},
    {"number": 6, "name": "Recognition rather than recall",
     "question": "Are options and instructions visible so users do not need to remember them?",
     "hint": "Look for visible menus and labels, placeholder or helper text in forms, no need to remember things from another page."},
    {"number": 7, "name": "Flexibility and efficiency of use",
     "question": "Are there shortcuts for frequent users (search, quick links)?",
     "hint": "Look for a search bar, quick links, keyboard shortcuts, or a way to skip steps for people who visit often."},
    {"number": 8, "name": "Aesthetic and minimalist design",
     "question": "Is the page free of clutter and unnecessary content?",
     "hint": "Look for enough white space, short text, no decorations or pop-ups that distract from the main task."},
    {"number": 9, "name": "Help users recover from errors",
     "question": "Are error messages clear and do they explain how to fix the problem?",
     "hint": "Look for error messages in plain words that say what went wrong AND how to fix it (not just 'Error 400')."},
    {"number": 10, "name": "Help and documentation",
     "question": "Is help (tooltips, FAQ, instructions) available when needed?",
     "hint": "Look for tooltips, an FAQ or Help page, or short instructions near difficult parts."}
]

ANSWER_POINTS = {"y": 1, "p": 0.5, "n": 0}
ANSWER_WORDS = {"y": "yes", "p": "partly", "n": "no"}

RULE_PART_POINTS = 50       # the three rule checks share these points
CHECKLIST_PART_POINTS = 50  # the ten checklist questions share these points


# Return the heuristic dictionary for a number from 1 to 10.
def get_heuristic(number):
    for heuristic in HEURISTICS:
        if heuristic["number"] == number:
            return heuristic
    return None


# Points from the rule checks (out of 50).
# Each of the 3 checks is worth 50/3. Contrast earns its share in
# proportion to the fraction of color pairs that passed.
def rule_points(rule_results):
    contrast_total = 0
    contrast_passed = 0
    font_score = 0
    button_score = 0
    for result in rule_results:
        if result["rule"] == "contrast":
            contrast_total = contrast_total + 1
            if result["passed"]:
                contrast_passed = contrast_passed + 1
        elif result["rule"] == "font_size" and result["passed"]:
            font_score = 1
        elif result["rule"] == "button_size" and result["passed"]:
            button_score = 1

    contrast_score = 0
    if contrast_total > 0:
        contrast_score = contrast_passed / contrast_total

    return (contrast_score + font_score + button_score) * RULE_PART_POINTS / 3


# Points from the checklist (out of 50): y = 1, p = 0.5, n = 0, sum x 5.
def checklist_points(checklist):
    total = 0
    for item in checklist:
        total = total + ANSWER_POINTS[item["answer"]]
    return total * 5


# Final score out of 100, rounded to a whole number (halves round up).
def calculate_score(rule_results, checklist):
    total = rule_points(rule_results) + checklist_points(checklist)
    return int(total + 0.5)


# Score band: Good (80+), Fair (60-79), Poor (below 60).
def get_band(score):
    if score >= 80:
        return "Good"
    elif score >= 60:
        return "Fair"
    else:
        return "Poor"


# Build the list of issues from the rule results and checklist answers.
# Each failing color pair is its own issue; each p or n answer is an issue.
# Every issue has a key (used to compare audits), a title, a subject for
# the tone lines, and a plain fix suggestion.
def build_issues(rule_results, checklist):
    issues = []
    for result in rule_results:
        if result["passed"]:
            continue
        if result["rule"] == "contrast":
            issues.append({
                "key": "contrast_" + str(result["pair"]),
                "kind": "contrast",
                "title": "Low contrast in color pair " + str(result["pair"]),
                "subject": "color pair " + str(result["pair"]) + " (" + result["text"] + " on "
                           + result["background"] + ", " + format(result["value"], ".2f") + ":1)",
                "fix": tones.RULE_FIXES["contrast"]
            })
        elif result["rule"] == "font_size":
            issues.append({
                "key": "font_size",
                "kind": "font_size",
                "title": "Body font too small",
                "subject": str(result["value"]) + " px",
                "fix": tones.RULE_FIXES["font_size"]
            })
        elif result["rule"] == "button_size":
            issues.append({
                "key": "button_size",
                "kind": "button_size",
                "title": "Main button too small",
                "subject": result["value"] + " px",
                "fix": tones.RULE_FIXES["button_size"]
            })

    for item in checklist:
        if item["answer"] == "y":
            continue
        heuristic = get_heuristic(item["heuristic"])
        issues.append({
            "key": "heuristic_" + str(heuristic["number"]),
            "kind": "heuristic_" + item["answer"],
            "title": "Heuristic " + str(heuristic["number"]) + ": " + heuristic["name"],
            "subject": heuristic["name"],
            "fix": tones.HEURISTIC_FIXES[heuristic["number"]]
        })
    return issues
