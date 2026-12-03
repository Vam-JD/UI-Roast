# UI Roast - HCI Audit System

A Python app (window and console versions) that audits student web pages
against HCI guidelines. You enter a page's colors, font size, button size and
answers to 10 Nielsen heuristic questions, or measure them on a screenshot. UI Roast checks them, gives a score out of 100, lists
issues with fix suggestions, and saves everything in `audits.json`.

Python 3 standard library only. No installs needed.

## Screenshots

**Home.** Explains what the app does in three steps, with one clear button to start.

![Home](screenshots/home.png)

**Step-by-step audit.** A progress bar shows where you are. Back and Next stay in the same
place on every step, and nothing is saved until the last step.

![Step 1: About the page](screenshots/wizard_step1_page.png)

**Each step explains itself**: why it matters, how to find the value, and a live PASS/FAIL as you type.

![Step 2: Colors](screenshots/wizard_step2_colors.png)

![Step 4: Button](screenshots/wizard_step4_button.png)

**Checklist** with a "Look for..." hint under every question.

![Step 5: Checklist](screenshots/wizard_step5_checklist.png)

**Review and save.** See your score before saving and edit any part with one click.

![Step 7: Review](screenshots/wizard_step7_review.png)

**Measure from a screenshot.** Drag around text to get its colors, contrast and font size, click
to pick colors, or drag around the button to measure it. "Use" sends the values to your audit.

![Measure from screenshot tool](screenshots/measure_tool.png)

**Results.** A color-coded score, what changed since the last check, and what to fix.

![Results](screenshots/results.png)

![What to fix](screenshots/results_fixes.png)

**All audits, Search, Summary report, Settings, Help**

![All audits](screenshots/all_audits.png)

![Search](screenshots/search.png)

![Summary report](screenshots/summary_report.png)

![Settings](screenshots/settings.png)

![Help](screenshots/help.png)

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
You can also double-click `gui.py`. The app always keeps `audits.json` in its own folder,
however it is started.

In the console, type `cancel` at any prompt to go back to the menu without
saving. In the window version, press Cancel or Esc.

## Measuring from a screenshot (window version)

1. Take a screenshot of your web page and save it as **PNG** (Windows: Win + Shift + S,
   then save; standard tkinter cannot open JPG, so re-save a JPG as PNG in Paint).
2. In the Colors, Text size or Button step of a new audit, press **Measure on a screenshot...**
   and open the PNG. The tool opens with the right tool already chosen and remembers the file.
3. Set **Screen scale** to your Windows display scale (Settings > Display) when the
   screenshot was taken, e.g. 125%, so sizes are in real CSS pixels.
4. Use the tools:
   - **Select text**: drag a box around one line of body text (with letters like h and g).
     The most common color is the background, the strongest other color is the text,
     and the font size is estimated from the letter height.
   - **Pick colors**: click a letter, then the background. Clicks on thin letters snap to
     the strongest text color nearby, because letter edges are blurry (anti-aliased).
   - **Measure button**: drag a box tightly around the main button.
5. Press **Use colors** (choose pair 1-3), **Use font size** and **Use button size**, then
   check the values in the form. The font size is an estimate; check it in the
   browser's developer tools if you can.

The checklist questions still need a person to answer them.

## How to run the tests

```
python -m unittest test_rules -v
```

## Files

| File | What it does |
|------|--------------|
| gui.py | Window (GUI) version: main window, sidebar, Home, All audits, Search, Report, Settings, Help |
| gui_wizard.py | GUI step-by-step audit (new audit, re-audit, edit) |
| gui_results.py | GUI results page of one audit |
| gui_common.py | GUI shared look, helpers and navigation |
| screenshot_tool.py | "Measure from Screenshot" window (color picker, text and button measuring) |
| image_tools.py | Pixel math for the screenshot tool (colors, letter height, font size) |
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
