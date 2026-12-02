# compare.py
# "What changed" logic: compare a new audit with the latest earlier
# audit of the same page name.

import checklist
import tones


# Turn an ID like "A-0012" into the number 12 (0 if the ID is broken).
def id_number(audit_id):
    try:
        return int(audit_id[2:])
    except (ValueError, TypeError):
        return 0


# Find the latest earlier audit with the same page name (case insensitive).
# IDs count up, so the highest ID number is the latest. Returns None if none.
def find_previous_audit(audits, page_name):
    latest = None
    for audit in audits:
        if audit["page_name"].lower() == page_name.lower():
            if latest is None or id_number(audit["id"]) > id_number(latest["id"]):
                latest = audit
    return latest


# Compare an old and a new audit. Returns a comparison dictionary that is
# saved inside the new record. The comment lines use the given tone.
def compare_audits(old_audit, new_audit, tone):
    old_issues = checklist.build_issues(old_audit["rule_results"], old_audit["checklist"])
    new_issues = checklist.build_issues(new_audit["rule_results"], new_audit["checklist"])

    # collect the keys so we can see which issues are in both lists
    old_keys = []
    for issue in old_issues:
        old_keys.append(issue["key"])
    new_keys = []
    for issue in new_issues:
        new_keys.append(issue["key"])

    fixed = []
    still_open = []
    new = []
    for issue in old_issues:
        if issue["key"] in new_keys:
            still_open.append(issue["title"])
        else:
            fixed.append(issue["title"])
    for issue in new_issues:
        if issue["key"] not in old_keys:
            new.append(issue["title"])

    old_score = old_audit["score"]
    new_score = new_audit["score"]
    difference = new_score - old_score

    # write the comments with simple rules
    comments = []
    if difference > 0:
        line = tones.pick_line(tone, "cmp_better")
    elif difference < 0:
        line = tones.pick_line(tone, "cmp_worse")
    else:
        line = tones.pick_line(tone, "cmp_same")
    comments.append(line.format(old=old_score, new=new_score, diff=difference))

    if len(fixed) > 0:
        comments.append(tones.pick_line(tone, "cmp_fixed") + " " + ", ".join(fixed) + ".")
    elif len(old_issues) > 0:
        comments.append(tones.pick_line(tone, "cmp_none_fixed"))

    if len(still_open) > 0:
        comments.append(tones.pick_line(tone, "cmp_open") + " " + ", ".join(still_open) + ".")

    if len(new) > 0:
        comments.append(tones.pick_line(tone, "cmp_new") + " " + ", ".join(new) + ".")
    else:
        comments.append(tones.pick_line(tone, "cmp_no_new"))

    return {
        "previous_id": old_audit["id"],
        "previous_date": old_audit["date"],
        "previous_score": old_score,
        "score_change": difference,
        "fixed": fixed,
        "still_open": still_open,
        "new": new,
        "comments": comments,
        "ai_remark": None
    }
