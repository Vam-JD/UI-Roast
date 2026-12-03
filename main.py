# main.py
# UI Roast - an HCI audit system for student web projects.
# Run with:  python main.py
# This file has the main menu loop and all the screens.

import copy
import os

import storage
import validators
import checklist
import tones
import ai_review
import report
import audit_tools

MAX_COLOR_PAIRS = 3


# ---------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------

# Print a title with a line under it.
def print_header(title):
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


# Tell the user that the action was cancelled.
def show_cancelled():
    print("\nCancelled. Nothing was saved. Returning to the main menu.")


# Wait for Enter so the user can read the screen before the menu returns.
def pause():
    validators.get_input("\nPress Enter to return to the menu...")


# Cut text to a maximum length so the table columns stay lined up.
def shorten(text, length):
    if len(text) > length:
        return text[:length - 3] + "..."
    return text


# Save and tell the user if it worked.
def save(data):
    if storage.save_data(data):
        print("Saved to " + storage.DATA_FILE + ".")


# ---------------------------------------------------------------
# Input screens used by Add and Update
# ---------------------------------------------------------------

# Ask for 1 to 3 text/background color pairs. Returns a list or None (cancel).
def ask_color_pairs():
    pairs = []
    print("\nColor pairs: enter colors as hex #RRGGBB, e.g. #333333 (text) on #FFFFFF (background).")
    while len(pairs) < MAX_COLOR_PAIRS:
        number = str(len(pairs) + 1)
        text_color = validators.ask_hex("  Pair " + number + " text color (#RRGGBB, e.g. #333333): ")
        if text_color is None:
            return None
        background = validators.ask_hex("  Pair " + number + " background color (#RRGGBB, e.g. #FFFFFF): ")
        if background is None:
            return None
        pairs.append({"text": text_color, "background": background})

        if len(pairs) < MAX_COLOR_PAIRS:
            more = validators.ask_yes_no("  Add another color pair? (y/n): ")
            if more is None:
                return None
            if not more:
                break
    return pairs


# Ask for the main button size and whether it is a touch screen.
# Returns a button dictionary or None (cancel).
def ask_button():
    width = validators.ask_positive_number("Main button width in px (number, e.g. 48): ")
    if width is None:
        return None
    height = validators.ask_positive_number("Main button height in px (number, e.g. 48): ")
    if height is None:
        return None
    touch = validators.ask_yes_no("Is this a touch (mobile) screen? (y/n): ")
    if touch is None:
        return None
    return {"width_px": width, "height_px": height, "touch": touch}


# Ask the 10 Nielsen questions. If old answers are given, Enter keeps them.
# Returns a checklist list or None (cancel).
def ask_checklist(old_checklist=None):
    print("\nNielsen heuristics checklist. Answer y (yes), p (partly), or n (no).")
    if old_checklist is not None:
        print("Press Enter to keep the current answer shown in [brackets].")
    answers = []
    for heuristic in checklist.HEURISTICS:
        number = heuristic["number"]
        print("\n" + str(number) + ". " + heuristic["name"])
        print("   (" + heuristic["hint"] + ")")
        prompt = "   " + heuristic["question"] + " (y/p/n"
        if old_checklist is not None:
            current = old_checklist[number - 1]["answer"]
            prompt = prompt + ", current [" + current + "]"
        prompt = prompt + "): "
        answer = validators.ask_choice(prompt, ["y", "p", "n"], old_checklist is not None)
        if answer is None:
            return None
        if answer == "":
            answer = old_checklist[number - 1]["answer"]
        answers.append({"heuristic": number, "answer": answer})
    return answers



# ---------------------------------------------------------------
# Showing an audit
# ---------------------------------------------------------------

# Print the full details of one audit, using the current tone.
def show_audit_details(record, tone):
    print()
    print("=" * 60)
    for line in audit_tools.detail_lines(record, tone):
        print(line)


# Print a table of audits. Row numbers start at 1.
def show_table(audits):
    print("#".rjust(3) + "  " + "ID".ljust(8) + "Page".ljust(22) + "Auditor".ljust(20)
          + "Score".rjust(5) + "  " + "Issues".rjust(6) + "  " + "Date")
    print("-" * 80)
    row = 1
    for audit in audits:
        issue_count = len(checklist.build_issues(audit["rule_results"], audit["checklist"]))
        print(str(row).rjust(3) + "  " + audit["id"].ljust(8)
              + shorten(audit["page_name"], 20).ljust(22)
              + shorten(audit["auditor"], 18).ljust(20)
              + str(audit["score"]).rjust(5) + "  " + str(issue_count).rjust(6) + "  " + audit["date"])
        row = row + 1


# Ask the user to pick a record by its row number. Returns the index or None.
def pick_record(audits, action):
    show_table(audits)
    number = validators.ask_whole_number("\nEnter the # of the audit to " + action
                                         + " (1-" + str(len(audits)) + ", or 'cancel'): ",
                                         1, len(audits))
    if number is None:
        return None
    return number - 1


# ---------------------------------------------------------------
# Menu 1: Add new audit
# ---------------------------------------------------------------

# Ask for all the details of a page, check it, score it and save it.
def add_audit(data):
    print_header("ADD NEW AUDIT   (type 'cancel' at any prompt to go back)")
    tone = data["settings"]["tone"]

    page_name = validators.ask_text("Page name (text, e.g. Home): ")
    if page_name is None:
        show_cancelled()
        return
    auditor = validators.ask_text("Auditor name (text, e.g. Juan Dela Cruz): ")
    if auditor is None:
        show_cancelled()
        return

    pairs = ask_color_pairs()
    if pairs is None:
        show_cancelled()
        return

    font_size = validators.ask_positive_number("\nBody font size in px (number, e.g. 16): ")
    if font_size is None:
        show_cancelled()
        return

    button = ask_button()
    if button is None:
        show_cancelled()
        return

    answers = ask_checklist()
    if answers is None:
        show_cancelled()
        return

    screenshot = ""
    if data["settings"]["ai_enabled"]:
        screenshot = validators.ask_text("\nScreenshot path for AI review (png/jpg/jpeg, max 4 MB, "
                                         "e.g. C:\\shots\\home.png), or press Enter to skip: ",
                                         allow_empty=True)
        if screenshot is None:
            show_cancelled()
            return

    record = audit_tools.new_record(data["audits"], page_name, auditor, pairs,
                                    font_size, button, answers)
    # compare with the latest earlier audit of the same page, if there is one
    audit_tools.add_comparison(data["audits"], record, tone)
    # optional AI step: advice only, never changes the score
    audit_tools.add_ai_review(record, screenshot)

    data["audits"].append(record)
    save(data)
    show_audit_details(record, tone)
    pause()


# ---------------------------------------------------------------
# Menu 2: Display all audits
# ---------------------------------------------------------------

# Show the table of all audits and let the user open one for details.
def display_all(data):
    print_header("ALL AUDITS")
    audits = data["audits"]
    if len(audits) == 0:
        print("No records found.")
        pause()
        return
    while True:
        show_table(audits)
        text = validators.get_input("\nEnter a # to view full details, or press Enter to go back: ")
        if text is None or text == "":
            return
        if text.isdigit() and 1 <= int(text) <= len(audits):
            show_audit_details(audits[int(text) - 1], data["settings"]["tone"])
            validators.get_input("\nPress Enter to go back to the list...")
            print()
        else:
            print("  Error: enter a number from 1 to " + str(len(audits)) + ".")


# ---------------------------------------------------------------
# Menu 3: Search audits
# ---------------------------------------------------------------

# Search by page name, auditor, score band or issue keyword (case-insensitive).
def search_audits(data):
    print_header("SEARCH AUDITS")
    print("1 By page name")
    print("2 By auditor")
    print("3 By score band (Good, Fair, Poor)")
    print("4 By issue keyword (e.g. contrast, button, error)")
    choice = validators.ask_choice("Choose 1-4 (or 'cancel'): ", ["1", "2", "3", "4"])
    if choice is None:
        show_cancelled()
        return

    if choice == "3":
        keyword = validators.ask_choice("Band (good/fair/poor): ", ["good", "fair", "poor"])
    else:
        keyword = validators.ask_text("Search text (e.g. login): ")
    if keyword is None:
        show_cancelled()
        return
    keyword = keyword.lower()

    field_names = {"1": "Page name", "2": "Auditor", "3": "Score band", "4": "Issue keyword"}
    matches = []
    for audit in data["audits"]:
        if audit_tools.audit_matches(audit, field_names[choice], keyword):
            matches.append(audit)

    print()
    if len(matches) == 0:
        print("No matching audits.")
    else:
        print(str(len(matches)) + " matching audit(s):")
        show_table(matches)
    pause()


# ---------------------------------------------------------------
# Menu 4: Update an audit
# ---------------------------------------------------------------

# Print the current values of a record so the user knows what to change.
def show_current_values(record):
    measurements = record["measurements"]
    print("\nCurrent values of " + record["id"] + ":")
    print("  1 Page name:   " + record["page_name"])
    print("  2 Auditor:     " + record["auditor"])
    pair_texts = []
    for pair in measurements["color_pairs"]:
        pair_texts.append(pair["text"] + " on " + pair["background"])
    print("  3 Color pairs: " + "; ".join(pair_texts))
    print("  4 Font size:   " + str(measurements["font_size_px"]) + " px")
    button = measurements["button"]
    if button["touch"]:
        touch_text = "touch"
    else:
        touch_text = "non-touch"
    print("  5 Button:      " + str(button["width_px"]) + "x" + str(button["height_px"])
          + " px, " + touch_text)
    answer_text = ""
    for item in record["checklist"]:
        answer_text = answer_text + item["answer"]
    print("  6 Checklist:   " + " ".join(answer_text) + "  (questions 1-10)")
    print("  7 Save changes")
    print("  0 Go back without saving")


# Edit an existing record in place, re-run checks, recompute and save.
def update_audit(data):
    print_header("UPDATE AN AUDIT   (type 'cancel' at any prompt to go back)")
    if len(data["audits"]) == 0:
        print("No records found.")
        pause()
        return
    index = pick_record(data["audits"], "update")
    if index is None:
        show_cancelled()
        return

    original = data["audits"][index]
    edited = copy.deepcopy(original)   # work on a copy so cancel loses nothing

    while True:
        show_current_values(edited)
        choice = validators.ask_choice("Field to change (0-7): ",
                                       ["0", "1", "2", "3", "4", "5", "6", "7"])
        if choice is None or choice == "0":
            show_cancelled()
            return

        if choice == "1":
            value = validators.ask_text("New page name (text, e.g. Home): ")
            if value is None:
                show_cancelled()
                return
            edited["page_name"] = value
        elif choice == "2":
            value = validators.ask_text("New auditor name (text, e.g. Juan Dela Cruz): ")
            if value is None:
                show_cancelled()
                return
            edited["auditor"] = value
        elif choice == "3":
            value = ask_color_pairs()
            if value is None:
                show_cancelled()
                return
            edited["measurements"]["color_pairs"] = value
        elif choice == "4":
            value = validators.ask_positive_number("New body font size in px (number, e.g. 16): ")
            if value is None:
                show_cancelled()
                return
            edited["measurements"]["font_size_px"] = value
        elif choice == "5":
            value = ask_button()
            if value is None:
                show_cancelled()
                return
            edited["measurements"]["button"] = value
        elif choice == "6":
            value = ask_checklist(edited["checklist"])
            if value is None:
                show_cancelled()
                return
            edited["checklist"] = value
        elif choice == "7":
            break

    # re-run the checks, recompute the score and update score_history
    old_score = audit_tools.finish_update(original, edited)

    data["audits"][index] = edited
    save(data)
    print("Score changed from " + str(old_score) + " to " + str(edited["score"]) + ".")
    show_audit_details(edited, data["settings"]["tone"])
    pause()


# ---------------------------------------------------------------
# Menu 5: Delete an audit
# ---------------------------------------------------------------

# Pick a record, show a summary, confirm, then delete and save.
def delete_audit(data):
    print_header("DELETE AN AUDIT   (type 'cancel' at any prompt to go back)")
    if len(data["audits"]) == 0:
        print("No records found.")
        pause()
        return
    index = pick_record(data["audits"], "delete")
    if index is None:
        show_cancelled()
        return

    audit = data["audits"][index]
    print("\nYou are about to delete:")
    print("  " + audit["id"] + " - " + audit["page_name"] + " by " + audit["auditor"]
          + ", score " + str(audit["score"]) + ", " + audit["date"])
    sure = validators.ask_yes_no("Are you sure? (y/n): ")
    if sure is None or not sure:
        print("Delete cancelled. Nothing was changed.")
        pause()
        return
    data["audits"].pop(index)
    save(data)
    print("Audit " + audit["id"] + " deleted.")
    pause()


# ---------------------------------------------------------------
# Menu 6: Summary report
# ---------------------------------------------------------------

# Show the summary report and offer to save it to a text file.
def summary_report(data):
    lines = report.build_report(data["audits"])
    print()
    for line in lines:
        print(line)
    if len(data["audits"]) == 0:
        pause()
        return
    want_file = validators.ask_yes_no("\nSave this report to a text file? (y/n): ")
    if want_file:
        filename = validators.ask_text("File name (ends with .txt, e.g. report.txt; Enter for report.txt): ",
                                       allow_empty=True)
        if filename is None:
            show_cancelled()
            return
        if filename == "":
            filename = "report.txt"
        if not filename.lower().endswith(".txt"):
            filename = filename + ".txt"
        # a plain file name is saved in the app's folder, next to audits.json
        if os.path.dirname(filename) == "":
            filename = os.path.join(storage.APP_FOLDER, filename)
        if report.save_report(lines, filename):
            print("Report saved to " + filename + ".")
    pause()


# ---------------------------------------------------------------
# Menu 7: Settings
# ---------------------------------------------------------------

# Change the tone mode or switch the AI review on/off. Saves after each change.
def settings_menu(data):
    while True:
        settings = data["settings"]
        print_header("SETTINGS")
        if settings["ai_enabled"]:
            ai_text = "ON"
        else:
            ai_text = "OFF"
        print("1 Tone mode       (current: " + tones.tone_name(settings["tone"]) + ")")
        print("2 AI screenshot review (current: " + ai_text + ")")
        print("0 Back to main menu")
        choice = validators.ask_choice("Choose 0-2: ", ["0", "1", "2"])
        if choice is None or choice == "0":
            return

        if choice == "1":
            print("\n1 Professional  - neutral, formal wording")
            print("2 Light Roast   - playful, still with a clear fix")
            print("3 Full Roast    - sarcastic, still with a clear fix")
            tone_choice = validators.ask_choice("Choose 1-3: ", ["1", "2", "3"])
            if tone_choice is None:
                continue
            if tone_choice == "1":
                settings["tone"] = "professional"
            elif tone_choice == "2":
                settings["tone"] = "light_roast"
            else:
                settings["tone"] = "full_roast"
            print("Tone set to " + tones.tone_name(settings["tone"]) + ".")
            save(data)
        else:
            settings["ai_enabled"] = not settings["ai_enabled"]
            if settings["ai_enabled"]:
                print("AI screenshot review is now ON.")
                if ai_review.get_api_key() == "":
                    print("Note: " + ai_review.API_KEY_ENV_VAR + " is not set, so the AI step "
                          "will be skipped until you set it (see README.md).")
            else:
                print("AI screenshot review is now OFF.")
            save(data)


# ---------------------------------------------------------------
# Menu 8: Help
# ---------------------------------------------------------------

# Explain how the app works and what the checks mean.
def show_help():
    print_header("HELP")
    print("UI Roast checks a web page against HCI guidelines and gives it a score.")
    print()
    print("Rule checks (50 points, 3 checks worth 16.7 points each):")
    print("  - Contrast: each text/background pair needs a WCAG ratio of 4.5:1 or more.")
    print("    Contrast points are shared by the pairs, e.g. 2 of 3 passing = 2/3 of the points.")
    print("  - Font size: body text must be 16 px or more.")
    print("  - Button size: 44x44 px or more on touch screens, 24x24 px otherwise.")
    print("Checklist (50 points): 10 Nielsen heuristics, y = 1, p = 0.5, n = 0, total x 5.")
    print("Bands: Good 80-100, Fair 60-79, Poor below 60.")
    print()
    print("Tips:")
    print("  - Colors use the format #RRGGBB, e.g. #333333. Use your browser's")
    print("    developer tools (Inspect) to find colors and sizes.")
    print("  - Type 'cancel' at any prompt to return to the menu without saving.")
    print("  - Auditing a page name again creates a new audit and shows what changed.")
    print("  - Use Update to correct mistakes in an existing audit.")
    print("  - Settings: choose Professional, Light Roast or Full Roast tone, and turn the")
    print("    optional AI screenshot review on or off (needs GEMINI_API_KEY).")
    print("  - AI suggestions are advice only and never change the score.")
    pause()


# ---------------------------------------------------------------
# Main menu loop
# ---------------------------------------------------------------

# Print the main menu.
def show_menu(data):
    print_header("UI ROAST - HCI Audit System")
    print("Records loaded: " + str(len(data["audits"])) + "    Tone: "
          + tones.tone_name(data["settings"]["tone"]))
    print("1 Add new audit")
    print("2 Display all audits")
    print("3 Search audits")
    print("4 Update an audit")
    print("5 Delete an audit")
    print("6 Generate summary report")
    print("7 Settings (tone mode, AI on/off)")
    print("8 Help")
    print("0 Save and exit")


# Load the data, then keep showing the menu until the user exits.
def main():
    data = storage.load_data()
    while True:
        show_menu(data)
        try:
            choice = input("Choose an option (0-8): ").strip()
        except (EOFError, KeyboardInterrupt):
            choice = "0"
            print()

        if choice == "1":
            add_audit(data)
        elif choice == "2":
            display_all(data)
        elif choice == "3":
            search_audits(data)
        elif choice == "4":
            update_audit(data)
        elif choice == "5":
            delete_audit(data)
        elif choice == "6":
            summary_report(data)
        elif choice == "7":
            settings_menu(data)
        elif choice == "8":
            show_help()
        elif choice == "0":
            save(data)
            print("Goodbye!")
            break
        else:
            print("\nError: '" + choice + "' is not a valid option. Please enter a number from 0 to 8.")


if __name__ == "__main__":
    main()
