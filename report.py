# report.py
# Builds the summary report for all audits and can save it to a text file.

import checklist


# Build the summary report as a list of text lines.
def build_report(audits):
    lines = []
    lines.append("=" * 50)
    lines.append("UI ROAST - SUMMARY REPORT")
    lines.append("=" * 50)

    if len(audits) == 0:
        lines.append("No records found.")
        return lines

    # totals, average, highest and lowest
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

    average = total_score / len(audits)

    lines.append("Total audits:   " + str(len(audits)))
    lines.append("Average score:  " + format(average, ".1f"))
    lines.append("Highest:        " + highest["page_name"] + " (" + str(highest["score"]) + ", " + highest["id"] + ")")
    lines.append("Lowest:         " + lowest["page_name"] + " (" + str(lowest["score"]) + ", " + lowest["id"] + ")")
    lines.append("")
    lines.append("Audits per band:")
    lines.append("  Good (80-100): " + str(band_counts["Good"]))
    lines.append("  Fair (60-79):  " + str(band_counts["Fair"]))
    lines.append("  Poor (0-59):   " + str(band_counts["Poor"]))
    lines.append("")

    # find the most common issue (the first one wins a tie)
    most_common = ""
    most_count = 0
    for title in issue_counts:
        if issue_counts[title] > most_count:
            most_common = title
            most_count = issue_counts[title]
    if most_count == 0:
        lines.append("Most common issue: none (no issues found)")
    else:
        lines.append("Most common issue: " + most_common + " (found in " + str(most_count) + " audit(s))")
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
