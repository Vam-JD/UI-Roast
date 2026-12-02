# UI Roast - HCI Audit System

A Python console app that audits student web pages against HCI guidelines.
You enter a page's colors, font size, button size and answers to 10 Nielsen
heuristic questions. UI Roast checks them, gives a score out of 100, lists
issues with fix suggestions, and saves everything in `audits.json`.

Python 3 standard library only. No installs needed.

## Screenshots

**Add an audit.** Each color pair shows a live preview and its contrast ratio as you type.

![Add audit form](screenshots/add_audit_form.png)

**Audit results.** Passed checks are green, failed checks red, and every issue has a fix suggestion.

![Audit details](screenshots/audit_details.png)

**What changed.** Re-auditing a page compares it with its latest earlier audit.

![What changed comments](screenshots/what_changed.png)

**All audits**

![All audits table](screenshots/all_audits.png)

**Search** by page name, auditor, score band or issue keyword.

![Search screen](screenshots/search.png)

**Summary report**, which can be saved to a text file.

![Summary report](screenshots/summary_report.png)

**Settings**: tone mode (Professional, Light Roast, Full Roast) and the optional AI review.

![Settings screen](screenshots/settings.png)

## How to run

There are two versions. Both use the same `audits.json`, so audits added in
one show up in the other.

**Window (GUI) version** (uses tkinter, which comes with Python):

```
python gui.py
```

**Console version:**

```
python main.py
```

(On some computers the command is `python3` or `py` instead of `python`.)

In the console, type `cancel` at any prompt to go back to the menu without
saving. In the window version, press Cancel or Esc.

## How to run the tests

```
python -m unittest test_rules -v
```

## Files

| File | What it does |
|------|--------------|
| gui.py | Window (GUI) version, built with tkinter |
| main.py | Console version: menu loop and all screens |
| audit_tools.py | Shared audit logic used by both versions |
| storage.py | Loads/saves audits.json, backs up a damaged file |
| validators.py | Input checks (hex color, positive number, y/n, text, cancel) |
| rules.py | Contrast ratio, font size and button size checks |
| checklist.py | 10 Nielsen questions, scoring, bands, issue list |
| compare.py | "What changed" between two audits of the same page |
| tones.py | All message text for the three tone modes |
| ai_review.py | Optional Gemini screenshot review |
| report.py | Summary report |
| test_rules.py | Unit tests |
| audits.json | Saved data (ships with 6 sample audits) |

## Scoring

- Rule checks, 50 points: contrast, font size and button size, 50/3 points each.
  Contrast points are shared by the color pairs (2 of 3 passing = 2/3 of its points).
  - Contrast: WCAG ratio of 4.5:1 or more for each pair.
  - Font: 16 px or more.
  - Button: 44x44 px or more on touch screens, 24x24 px otherwise.
- Checklist, 50 points: y = 1, p = 0.5, n = 0 per question, total x 5.
- Bands: Good 80+, Fair 60-79, Poor below 60.

## Optional AI screenshot review (Google Gemini)

This step is off by default and is advice only. It never changes the score.

1. Get a Gemini API key from Google AI Studio.
2. Set it as an environment variable (do not put it in any file):
   - Windows PowerShell: `$env:GEMINI_API_KEY = "your-key-here"`
   - Windows Command Prompt: `set GEMINI_API_KEY=your-key-here`
   - macOS / Linux: `export GEMINI_API_KEY="your-key-here"`
3. Run `python gui.py` (or `python main.py`) in the same terminal window.
4. Open Settings and turn the AI screenshot review ON.
5. When adding an audit, choose a .png, .jpg or .jpeg screenshot (max 4 MB).

If there is no key, no internet, a timeout (30 seconds), a bad file, or an
invalid answer, the app shows a short message and continues with the normal
results. The model name and endpoint are constants at the top of
`ai_review.py` (`MODEL_NAME`, `API_URL`) in case Google changes them.
