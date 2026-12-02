# tones.py
# All message text for UI Roast lives here, keyed by tone mode.
# To add more lines, just add strings to the lists below.
# {subject} is replaced with what was found, e.g. "color pair 1 (4.48:1)".
# Comparison lines may use {old}, {new} and {diff}.

import random

TONE_NAMES = {
    "professional": "Professional",
    "light_roast": "Light Roast",
    "full_roast": "Full Roast"
}

DEFAULT_TONE = "light_roast"

TONES = {
    "professional": {
        "contrast": [
            "Text contrast is below the WCAG AA minimum for {subject}.",
            "The contrast of {subject} does not meet the 4.5:1 requirement."
        ],
        "font_size": [
            "Body text size ({subject}) is below the recommended 16 px.",
            "The body font ({subject}) may be hard to read for many users."
        ],
        "button_size": [
            "The main button ({subject}) is smaller than the recommended target size.",
            "The button target ({subject}) may be difficult to click or tap accurately."
        ],
        "heuristic_p": [
            "'{subject}' is only partly supported.",
            "'{subject}' is partially addressed and could be improved."
        ],
        "heuristic_n": [
            "'{subject}' is not supported on this page.",
            "'{subject}' was not met."
        ],
        "no_issues": [
            "No issues were found. The page meets all checked guidelines."
        ],
        "band_good": ["Overall result: Good. The page follows most guidelines."],
        "band_fair": ["Overall result: Fair. Several improvements are recommended."],
        "band_poor": ["Overall result: Poor. Significant usability work is needed."],
        "cmp_better": ["The score improved from {old} to {new} (+{diff})."],
        "cmp_worse": ["The score decreased from {old} to {new} ({diff})."],
        "cmp_same": ["The score is unchanged at {new}."],
        "cmp_fixed": ["The following issues were resolved:"],
        "cmp_none_fixed": ["None of the previous issues were resolved."],
        "cmp_open": ["The following issues remain open:"],
        "cmp_new": ["The following new issues were introduced:"],
        "cmp_no_new": ["No new issues were introduced."]
    },

    "light_roast": {
        "contrast": [
            "{subject} is playing hide and seek with your readers. Readers are losing.",
            "{subject}: that text is whispering. Let it speak up a little.",
            "Squint test failed for {subject}. Eyes everywhere say ouch."
        ],
        "font_size": [
            "{subject} body text? Bold choice. Tiny, but bold.",
            "Your text at {subject} looks like the fine print on a contract.",
            "{subject} text: great for ants, less great for humans."
        ],
        "button_size": [
            "The {subject} button is so shy it barely wants to be clicked.",
            "A {subject} button. Fingers everywhere are nervous.",
            "Finding the {subject} button feels like a mini-game."
        ],
        "heuristic_p": [
            "'{subject}' is halfway there. Like a half-charged phone.",
            "'{subject}': you tried, and we see it. Almost!"
        ],
        "heuristic_n": [
            "'{subject}' went missing. Have you checked under the couch?",
            "'{subject}': not found. The page forgot this one."
        ],
        "no_issues": [
            "Nothing to roast here. Honestly, a little disappointing for us. Great job!"
        ],
        "band_good": ["Good score! The page is mostly cooked to perfection."],
        "band_fair": ["Fair score. Medium-rare: edible, but it needs a bit more time."],
        "band_poor": ["Poor score. This page needs to go back in the oven."],
        "cmp_better": ["Look at you! Score went from {old} to {new} (+{diff})."],
        "cmp_worse": ["Uh oh, the score slid from {old} to {new} ({diff}). What happened?"],
        "cmp_same": ["Same score as last time ({new}). Consistency, at least!"],
        "cmp_fixed": ["Nice fixes since last time:"],
        "cmp_none_fixed": ["None of the old issues got fixed. They feel right at home."],
        "cmp_open": ["Still hanging around:"],
        "cmp_new": ["Fresh new issues just dropped:"],
        "cmp_no_new": ["No new issues. Nothing new broke!"]
    },

    "full_roast": {
        "contrast": [
            "{subject}? Did you pick these colors with your eyes closed?",
            "{subject}: the text and background are basically the same person.",
            "{subject} is a contrast crime. Readers deserve better."
        ],
        "font_size": [
            "{subject} body text. Are you charging users per pixel?",
            "{subject}? Hope your users brought a magnifying glass.",
            "Ah yes, {subject} text, the preferred size of nobody."
        ],
        "button_size": [
            "A {subject} button. Clicking it is now an Olympic sport.",
            "{subject}? That button is a rumor, not a target.",
            "The {subject} button is hiding from users. It is winning."
        ],
        "heuristic_p": [
            "'{subject}' is only partly there. Participation trophy awarded.",
            "'{subject}': half done, which is also half not done."
        ],
        "heuristic_n": [
            "'{subject}'? Never heard of it, apparently.",
            "'{subject}' is completely absent. Bold strategy."
        ],
        "no_issues": [
            "I came here to roast and found nothing. Fine. It is actually good."
        ],
        "band_good": ["Good. Annoyingly good. I have nothing mean to say about the score."],
        "band_fair": ["Fair. The usability equivalent of lukewarm coffee."],
        "band_poor": ["Poor. Users will leave faster than this page loads its excuses."],
        "cmp_better": ["Oh wow, {old} to {new} (+{diff}). Someone actually read the last report."],
        "cmp_worse": ["From {old} to {new} ({diff}). Impressive, you made it worse."],
        "cmp_same": ["Still {new}. Did you change anything at all?"],
        "cmp_fixed": ["Fine, you fixed these. Applause, I guess:"],
        "cmp_none_fixed": ["Zero old issues fixed. Were you on vacation?"],
        "cmp_open": ["Still broken, still waiting for you:"],
        "cmp_new": ["And you somehow added new problems:"],
        "cmp_no_new": ["At least you did not break anything new. Low bar, cleared."]
    }
}

# Plain, professional fix suggestions. These are the SAME in every tone.
RULE_FIXES = {
    "contrast": "Darken the text or lighten the background (or the reverse) until the "
                "contrast ratio is at least 4.5:1. Check it with a contrast checker.",
    "font_size": "Set the body font size to at least 16 px (1rem) so text is easy to read.",
    "button_size": "Make the main button at least 44x44 px on touch screens and at least "
                   "24x24 px on other screens, for example with more padding."
}

# One fix suggestion per Nielsen heuristic (1 to 10).
HEURISTIC_FIXES = {
    1: "Show clear feedback for actions, such as loading indicators, success messages, "
       "and highlighting the current page in the navigation.",
    2: "Use words and icons your users know. Avoid technical jargon and order content logically.",
    3: "Give users an easy way out: add Back, Cancel, and Undo options and a clear link to Home.",
    4: "Keep colors, button styles, labels, and layout the same on every page.",
    5: "Prevent mistakes before they happen: validate forms as users type and ask for "
       "confirmation before destructive actions.",
    6: "Keep options visible. Use clear labels, menus, and hints instead of making users remember.",
    7: "Add shortcuts for frequent users, such as a search bar, quick links, or keyboard shortcuts.",
    8: "Remove clutter. Keep only the content users need and use whitespace to group items.",
    9: "Write error messages in plain language that say what went wrong and how to fix it.",
    10: "Provide help where users need it, such as tooltips, an FAQ, or short instructions."
}


# Return the display name of a tone, e.g. "Light Roast".
def tone_name(tone):
    if tone in TONE_NAMES:
        return TONE_NAMES[tone]
    return TONE_NAMES[DEFAULT_TONE]


# Pick a random line of the given kind for the given tone.
# Falls back to the default tone if the tone is unknown.
def pick_line(tone, kind):
    if tone not in TONES:
        tone = DEFAULT_TONE
    return random.choice(TONES[tone][kind])


# Build the tone-flavored sentence for one issue.
def issue_line(tone, issue):
    template = pick_line(tone, issue["kind"])
    line = template.format(subject=issue["subject"])
    # make sure the sentence starts with a capital letter
    return line[0].upper() + line[1:]
