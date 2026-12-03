# report.py
# Builds the summary report for all audits and can save it to a text file.

import checklist


# Work out the report numbers. Returns a dictionary, or None if there are no audits.
def summary_numbers(audits):
    if len(audits) == 0:
        return None

    total_score = 0
    highest = audits[0]
    lowest = audits[0]
    band_counts = {"Good": 0, "Fair": 0, "Poor": 0}
    issue_counts = {}

    for audit in audits:
        total_score = total_score + audit["score"]
        if audit["score"] > highest["score"]:
            highest = audit
        if audit["score"] < lowest["score"]:
            lowest = audit
        band = checklist.get_band(audit["score"])
        band_counts[band] = band_counts[band] + 1

        # count how often each issue title appears
        for issue in checklist.build_issues(audit["rule_results"], audit["checklist"]):
            title = issue["title"]
            if title in issue_counts:
                issue_counts[title] = issue_counts[title] + 1
            else:
                issue_counts[title] = 1

    # find the most common issue (the first one wins a tie)
    most_common = ""
    most_count = 0
    for title in issue_counts:
        if issue_counts[title] > most_count:
            most_common = title
            most_count = issue_counts[title]

    return {
        "total": len(audits),
        "average": total_score / len(audits),
        "highest": highest,
        "lowest": lowest,
        "bands": band_counts,
        "most_common": most_common,
        "most_common_count": most_count
    }


# Build the summary report as a list of text lines.
def build_report(audits):
    lines = []
    lines.append("=" * 50)
    lines.append("UI ROAST - SUMMARY REPORT")
    lines.append("=" * 50)

    numbers = summary_numbers(audits)
    if numbers is None:
        lines.append("No records found.")
        return lines

    highest = numbers["highest"]
    lowest = numbers["lowest"]
    lines.append("Total audits:   " + str(numbers["total"]))
    lines.append("Average score:  " + format(numbers["average"], ".1f"))
    lines.append("Highest:        " + highest["page_name"] + " (" + str(highest["score"]) + ", " + highest["id"] + ")")
    lines.append("Lowest:         " + lowest["page_name"] + " (" + str(lowest["score"]) + ", " + lowest["id"] + ")")
    lines.append("")
    lines.append("Audits per band:")
    lines.append("  Good (80-100): " + str(numbers["bands"]["Good"]))
    lines.append("  Fair (60-79):  " + str(numbers["bands"]["Fair"]))
    lines.append("  Poor (0-59):   " + str(numbers["bands"]["Poor"]))
    lines.append("")
    if numbers["most_common_count"] == 0:
        lines.append("Most common issue: none (no issues found)")
    else:
        lines.append("Most common issue: " + numbers["most_common"] + " (found in "
                     + str(numbers["most_common_count"]) + " audit(s))")
    lines.append("=" * 50)
    return lines


# Save the report lines to a text file. Returns True if it worked.
def save_report(lines, filename):
    try:
        with open(filename, "w", encoding="utf-8") as file:
            for line in lines:
                file.write(line + "\n")
        return True
    except OSError as error:
        print("  Error: could not write " + filename + " (" + str(error) + ").")
        return False
