# storage.py
# Load and save audits.json. If the file is missing it is created.
# If it is damaged, it is renamed to a backup file and we start empty.

import json
import os
import datetime

# The folder this program is in. audits.json is always kept here, so the app
# finds its data no matter where it is started from (double-click, VS Code,
# a terminal in another folder...).
APP_FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(APP_FOLDER, "audits.json")


# Return a brand new, empty data dictionary with default settings.
def empty_data():
    return {
        "settings": {"tone": "light_roast", "ai_enabled": False},
        "audits": []
    }


# Save the data dictionary to the JSON file. Returns True if it worked.
def save_data(data, filename=DATA_FILE):
    try:
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        return True
    except OSError as error:
        print("  Error: could not save to " + filename + " (" + str(error) + ").")
        return False


# Rename a damaged file to e.g. audits_backup_20261203_141500.json.
# Returns the backup name, or None if renaming failed.
def backup_damaged_file(filename):
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = filename
    if base_name.endswith(".json"):
        base_name = base_name[:-5]
    backup_name = base_name + "_backup_" + stamp + ".json"
    try:
        os.rename(filename, backup_name)
        return backup_name
    except OSError:
        return None


# Check that loaded data has the shape we expect. Returns True if it does.
def is_valid_data(data):
    if not isinstance(data, dict):
        return False
    if "audits" not in data or not isinstance(data["audits"], list):
        return False
    for audit in data["audits"]:
        if not isinstance(audit, dict):
            return False
        for field in ["id", "page_name", "auditor", "date", "measurements",
                      "rule_results", "checklist", "score"]:
            if field not in audit:
                return False
    return True


# Load the data from the JSON file when the program starts.
def load_data(filename=DATA_FILE):
    # missing file: create a new empty one
    if not os.path.exists(filename):
        print("No data file found. Creating a new " + filename + ".")
        data = empty_data()
        save_data(data, filename)
        return data

    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        data = None

    if data is None or not is_valid_data(data):
        print("WARNING: " + filename + " is damaged and cannot be read.")
        backup_name = backup_damaged_file(filename)
        if backup_name is not None:
            print("The damaged file was saved as " + backup_name + ".")
        else:
            print("The damaged file could not be renamed.")
        print("Starting with an empty list of audits.")
        data = empty_data()
        save_data(data, filename)
        return data

    # fill in any missing settings with the defaults
    if "settings" not in data or not isinstance(data["settings"], dict):
        data["settings"] = {}
    if data["settings"].get("tone") not in ["professional", "light_roast", "full_roast"]:
        data["settings"]["tone"] = "light_roast"
    if not isinstance(data["settings"].get("ai_enabled"), bool):
        data["settings"]["ai_enabled"] = False
    return data


# Make the next ID, counting up from the highest existing ID (A-0001, A-0002...).
def next_id(audits):
    highest = 0
    for audit in audits:
        try:
            number = int(audit["id"][2:])
        except (ValueError, TypeError, KeyError):
            number = 0
        if number > highest:
            highest = number
    return "A-" + str(highest + 1).zfill(4)
