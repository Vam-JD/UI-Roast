# validators.py
# Input validation helpers for UI Roast.
# Every "ask_" function keeps asking until the input is valid.
# If the user types "cancel", the function returns None so the caller
# can go back to the main menu without saving.

CANCEL_WORD = "cancel"
MAX_PIXELS = 10000  # anything bigger than this is almost surely a typo


# Read one line from the user. Returns None if they typed "cancel"
# (or if the input stream ended / Ctrl+C was pressed).
def get_input(prompt):
    try:
        text = input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None
    text = text.strip()
    if text.lower() == CANCEL_WORD:
        return None
    return text


# Return True if text looks like a hex color in the form #RRGGBB.
def is_valid_hex(text):
    if len(text) != 7:
        return False
    if text[0] != "#":
        return False
    for character in text[1:]:
        if character not in "0123456789abcdefABCDEF":
            return False
    return True


# Turn text into a positive number (int if it is whole, else float).
# Returns None if the text is not a number, is zero/negative, or is too big.
def parse_positive_number(text):
    try:
        number = float(text)
    except ValueError:
        return None
    # float() accepts "nan" and "inf", so reject those too
    if number != number or number == float("inf"):
        return None
    if number <= 0 or number > MAX_PIXELS:
        return None
    if number == int(number):
        number = int(number)
    return number


# Ask for text. Empty text is rejected unless allow_empty is True.
def ask_text(prompt, allow_empty=False):
    while True:
        text = get_input(prompt)
        if text is None:
            return None
        if text == "" and not allow_empty:
            print("  Error: this field cannot be empty. Please type something (or 'cancel').")
            continue
        return text


# Ask for a hex color like #1A2B3C. Returns it in upper case.
def ask_hex(prompt):
    while True:
        text = get_input(prompt)
        if text is None:
            return None
        if is_valid_hex(text):
            return text.upper()
        print("  Error: use the format #RRGGBB with 6 hex digits (0-9, A-F), e.g. #1A2B3C.")


# Ask for a positive number such as a size in pixels.
def ask_positive_number(prompt):
    while True:
        text = get_input(prompt)
        if text is None:
            return None
        number = parse_positive_number(text)
        if number is not None:
            return number
        print("  Error: enter a number greater than 0 (and at most " + str(MAX_PIXELS) + "), e.g. 16.")


# Ask a yes/no question. Returns True for yes, False for no.
def ask_yes_no(prompt):
    while True:
        text = get_input(prompt)
        if text is None:
            return None
        answer = text.lower()
        if answer == "y" or answer == "yes":
            return True
        if answer == "n" or answer == "no":
            return False
        print("  Error: please type y (yes) or n (no).")


# Ask the user to pick one of the given letters/words, e.g. ["y", "p", "n"].
# If allow_empty is True, pressing Enter returns "" (used for "keep current").
def ask_choice(prompt, choices, allow_empty=False):
    while True:
        text = get_input(prompt)
        if text is None:
            return None
        answer = text.lower()
        if answer in choices:
            return answer
        if answer == "" and allow_empty:
            return ""
        print("  Error: please type one of: " + ", ".join(choices))


# Ask for a whole number between low and high (used to pick menu items/records).
def ask_whole_number(prompt, low, high):
    while True:
        text = get_input(prompt)
        if text is None:
            return None
        if text.isdigit() and low <= int(text) <= high:
            return int(text)
        print("  Error: enter a whole number from " + str(low) + " to " + str(high) + ".")
