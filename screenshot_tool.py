# screenshot_tool.py
# "Measure from Screenshot" window for the GUI version (gui.py).
# Open a PNG screenshot and:
#   1. Select text   - drag a box around a line of text to get its text color,
#                      background color, contrast ratio and estimated font size
#   2. Pick colors   - click a pixel to pick an exact color
#   3. Measure button - drag a box around the main button to get its size
# The "Use" buttons send the results back to the audit (through on_use).
# Standard tkinter can only open PNG (and GIF) images, not JPG.

import os
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog

import rules
import image_tools

BODY_FONT = ("Segoe UI", 12)
BOLD_FONT = ("Segoe UI", 12, "bold")
SMALL_FONT = ("Segoe UI", 10)
PASS_COLOR = "#15803D"
FAIL_COLOR = "#B91C1C"
MAX_SELECTION_PIXELS = 250000   # bigger text selections are too slow to read

SCALE_CHOICES = ["100% (1x)", "125% (1.25x)", "150% (1.5x)", "175% (1.75x)", "200% (2x)"]
SCALE_VALUES = [1.0, 1.25, 1.5, 1.75, 2.0]
ZOOM_CHOICES = ["50%", "100%", "200%"]

INSTRUCTIONS = {
    "text": "Drag a box around ONE line of body text. Include letters that go up "
            "and down (like h and g) for a better font size estimate.",
    "pick": "Click to pick colors. Clicks take turns: first click a letter (it snaps "
            "to the strongest text color nearby, because letter edges are blurry), "
            "then click the background.",
    "button": "Drag a box tightly around the main button, from its top-left "
              "corner to its bottom-right corner."
}

# Everything the tool window needs to remember (one dictionary, no classes).
tool = {}

# The last screenshot opened, so it opens again automatically next time.
last_path = {"path": ""}


# ---------------------------------------------------------------
# Reading pixels from the image
# ---------------------------------------------------------------

# Read one pixel from the original image as [r, g, b].
# (Depending on the Python version, tkinter returns a tuple or a text "r g b".)
def get_pixel(x, y):
    value = tool["image"].get(x, y)
    if isinstance(value, str):
        parts = value.split()
        return [int(parts[0]), int(parts[1]), int(parts[2])]
    return [int(value[0]), int(value[1]), int(value[2])]


# Read a rectangle of pixels as a list of rows.
def get_rows(x1, y1, x2, y2):
    rows = []
    for y in range(y1, y2):
        row = []
        for x in range(x1, x2):
            row.append(get_pixel(x, y))
        rows.append(row)
    return rows


# Convert a mouse position on the canvas into image coordinates (inside the image).
def to_image_xy(event):
    canvas = tool["canvas"]
    x = int(canvas.canvasx(event.x) / tool["zoom"])
    y = int(canvas.canvasy(event.y) / tool["zoom"])
    x = max(0, min(x, tool["image"].width() - 1))
    y = max(0, min(y, tool["image"].height() - 1))
    return [x, y]


# The screen scaling chosen by the user, e.g. 1.25.
def current_scale():
    return SCALE_VALUES[SCALE_CHOICES.index(tool["scale_box"].get())]


# ---------------------------------------------------------------
# Showing results
# ---------------------------------------------------------------

# Show a color in a swatch label with its hex code.
def show_swatch(label, hex_color):
    if hex_color is None:
        label.config(text="  (none)  ", bg="#E2E8F0", fg="#0F172A")
        return
    # write the hex code in black or white, whichever is easier to read
    if rules.contrast_ratio("#000000", hex_color) >= rules.contrast_ratio("#FFFFFF", hex_color):
        label.config(text="  " + hex_color + "  ", bg=hex_color, fg="#000000")
    else:
        label.config(text="  " + hex_color + "  ", bg=hex_color, fg="#FFFFFF")


# Refresh every result on the right-hand panel.
def refresh_results():
    show_swatch(tool["text_swatch"], tool["text_color"])
    show_swatch(tool["background_swatch"], tool["background"])

    if tool["text_color"] is not None and tool["background"] is not None:
        ratio = rules.contrast_ratio(tool["text_color"], tool["background"])
        if ratio >= rules.CONTRAST_REQUIRED:
            tool["ratio_label"].config(text="Contrast: " + format(ratio, ".2f") + ":1  PASS", fg=PASS_COLOR)
        else:
            tool["ratio_label"].config(text="Contrast: " + format(ratio, ".2f") + ":1  FAIL", fg=FAIL_COLOR)
    else:
        tool["ratio_label"].config(text="Contrast: -", fg="#0F172A")

    scale = current_scale()
    if tool["ink_px"] > 0:
        font_size = image_tools.estimate_font_size(tool["ink_px"], scale)
        tool["font_label"].config(text="Font size (estimate): about " + str(font_size) + " px")
    else:
        tool["font_label"].config(text="Font size (estimate): -")

    if tool["button_px"] is not None:
        width = image_tools.to_css_pixels(tool["button_px"][0], scale)
        height = image_tools.to_css_pixels(tool["button_px"][1], scale)
        tool["button_label"].config(text="Button size: " + str(width) + " x " + str(height) + " px")
    else:
        tool["button_label"].config(text="Button size: -")


# Show a short message at the bottom of the panel.
def show_message(text):
    tool["message_label"].config(text=text)


# ---------------------------------------------------------------
# Mouse actions on the screenshot
# ---------------------------------------------------------------

# Mouse button pressed: pick a color, or start drawing a box.
def on_press(event):
    if tool["image"] is None:
        return
    point = to_image_xy(event)
    mode = tool["mode"].get()

    if mode == "pick":
        clicked_pixel = get_pixel(point[0], point[1])
        hex_color = image_tools.rgb_to_hex(clicked_pixel)
        if tool["next_pick"] == "text":
            # look at the 7x7 area around the click to find the real text color
            x1 = max(0, point[0] - 3)
            y1 = max(0, point[1] - 3)
            x2 = min(tool["image"].width(), point[0] + 4)
            y2 = min(tool["image"].height(), point[1] + 4)
            nearby = []
            for row in get_rows(x1, y1, x2, y2):
                for pixel in row:
                    nearby.append(pixel)
            tool["text_color"] = image_tools.snap_to_text_color(nearby, clicked_pixel)
            tool["next_pick"] = "background"
            show_message("Text color picked. Now click the background.")
        else:
            tool["background"] = hex_color
            tool["next_pick"] = "text"
            show_message("Background picked. Click again to pick a new text color.")
        refresh_results()
        return

    # start a selection box
    tool["start"] = point
    canvas = tool["canvas"]
    if tool["box"] is not None:
        canvas.delete(tool["box"])
    x = point[0] * tool["zoom"]
    y = point[1] * tool["zoom"]
    if mode == "text":
        color = "#DB2777"
    else:
        color = "#2563EB"
    tool["box"] = canvas.create_rectangle(x, y, x, y, outline=color, width=2, dash=(4, 2))


# Mouse moved with the button held: stretch the box.
def on_drag(event):
    if tool["image"] is None or tool["start"] is None or tool["box"] is None:
        return
    point = to_image_xy(event)
    zoom = tool["zoom"]
    tool["canvas"].coords(tool["box"], tool["start"][0] * zoom, tool["start"][1] * zoom,
                          point[0] * zoom, point[1] * zoom)


# Mouse button released: measure what is inside the box.
def on_release(event):
    if tool["image"] is None or tool["start"] is None:
        return
    point = to_image_xy(event)
    x1 = min(tool["start"][0], point[0])
    y1 = min(tool["start"][1], point[1])
    x2 = max(tool["start"][0], point[0]) + 1
    y2 = max(tool["start"][1], point[1]) + 1
    tool["start"] = None

    if x2 - x1 < 3 or y2 - y1 < 3:
        show_message("That box is too small. Drag a bigger box.")
        return

    if tool["mode"].get() == "button":
        tool["button_px"] = [x2 - x1, y2 - y1]
        show_message("Button measured. Press 'Use button size' to send it to your audit.")
        refresh_results()
        return

    # select text mode
    if (x2 - x1) * (y2 - y1) > MAX_SELECTION_PIXELS:
        show_message("That area is too big. Select just one line of text.")
        return
    tool["window"].config(cursor="watch")
    tool["window"].update()
    rows = get_rows(x1, y1, x2, y2)
    all_pixels = []
    for row in rows:
        for pixel in row:
            all_pixels.append(pixel)
    colors = image_tools.find_background_and_text(all_pixels)
    tool["background"] = colors[0]
    tool["text_color"] = colors[1]
    tool["ink_px"] = image_tools.ink_height(rows, colors[0], colors[1])
    tool["window"].config(cursor="")
    if colors[1] is None:
        show_message("Only one color found. Drag the box over some text.")
    else:
        show_message("Text measured. Check the colors and size, then press the 'Use' buttons.")
    refresh_results()


# Scroll the screenshot with the mouse wheel ("break" stops the form behind from scrolling too).
def on_wheel(event):
    tool["canvas"].yview_scroll(int(-event.delta / 120), "units")
    return "break"


# Shift + mouse wheel scrolls sideways.
def on_shift_wheel(event):
    tool["canvas"].xview_scroll(int(-event.delta / 120), "units")
    return "break"


# ---------------------------------------------------------------
# Opening and showing the image
# ---------------------------------------------------------------

# Draw the image on the canvas at the chosen zoom level.
def show_image():
    canvas = tool["canvas"]
    canvas.delete("all")
    tool["box"] = None
    if tool["image"] is None:
        return
    zoom_text = tool["zoom_box"].get()
    if zoom_text == "50%":
        tool["zoom"] = 0.5
        tool["shown_image"] = tool["image"].subsample(2)
    elif zoom_text == "200%":
        tool["zoom"] = 2
        tool["shown_image"] = tool["image"].zoom(2)
    else:
        tool["zoom"] = 1
        tool["shown_image"] = tool["image"]
    canvas.create_image(0, 0, image=tool["shown_image"], anchor="nw")
    canvas.configure(scrollregion=(0, 0, tool["shown_image"].width(), tool["shown_image"].height()))


# Load a PNG file into the tool. Returns True if it worked.
def load_image(path):
    try:
        image = tk.PhotoImage(file=path)
    except tk.TclError:
        messagebox.showerror("Cannot open image",
                             "This file could not be opened. Please use a PNG screenshot.\n"
                             "Tip: open a JPG in Paint and use 'Save as > PNG'.",
                             parent=tool["window"])
        return False
    tool["image"] = image
    tool["path"] = path
    last_path["path"] = path
    tool["file_label"].config(text=os.path.basename(path) + "  (" + str(image.width()) + " x "
                              + str(image.height()) + " px)")
    show_image()
    show_message("Screenshot opened. Now use the mouse on the picture (step 2).")
    # tell the audit which screenshot was used (for the optional AI review)
    tool["on_use"]("screenshot", path)
    return True


# Ask for a PNG file and open it.
def open_image():
    path = filedialog.askopenfilename(parent=tool["window"], title="Choose a screenshot (PNG)",
                                      filetypes=[("PNG images", "*.png"), ("GIF images", "*.gif")])
    if path:
        load_image(path)


# Change the instructions when another tool is chosen.
def change_mode():
    tool["instructions"].config(text=INSTRUCTIONS[tool["mode"].get()])
    if tool["mode"].get() == "pick":
        tool["next_pick"] = "text"
        tool["canvas"].config(cursor="crosshair")
    else:
        tool["canvas"].config(cursor="tcross")


# ---------------------------------------------------------------
# Putting results into the form
# ---------------------------------------------------------------

# Put the text and background colors into the chosen color pair.
def use_colors():
    if tool["text_color"] is None or tool["background"] is None:
        show_message("Pick both a text color and a background color first.")
        return
    pair_number = int(tool["pair_box"].get())
    tool["on_use"]("colors", [pair_number, tool["text_color"], tool["background"]])
    show_message("Sent to color pair " + str(pair_number) + " of your audit.")


# Put the estimated font size into the form.
def use_font_size():
    if tool["ink_px"] <= 0:
        show_message("Select a line of text first.")
        return
    font_size = image_tools.estimate_font_size(tool["ink_px"], current_scale())
    tool["on_use"]("font", font_size)
    show_message("Font size " + str(font_size) + " px sent to your audit.")


# Put the measured button width and height into the form.
def use_button_size():
    if tool["button_px"] is None:
        show_message("Measure the button first.")
        return
    scale = current_scale()
    width = image_tools.to_css_pixels(tool["button_px"][0], scale)
    height = image_tools.to_css_pixels(tool["button_px"][1], scale)
    tool["on_use"]("button", [width, height])
    show_message("Button size sent to your audit.")


# Close the tool window.
def close_tool():
    tool["window"].grab_release()
    tool["window"].destroy()


# ---------------------------------------------------------------
# Building the window
# ---------------------------------------------------------------

# Make a bold heading on the side panel.
def panel_heading(panel, text):
    tk.Label(panel, text=text, font=BOLD_FONT, bg="#F8FAFC", anchor="w").pack(fill="x", pady=(12, 2))


# Make a button on the side panel.
def panel_button(parent, text, command):
    return tk.Button(parent, text=text, command=command, font=BODY_FONT, bg="#1D4ED8", fg="white",
                     activebackground="#1E40AF", activeforeground="white", relief="flat",
                     padx=10, pady=4, cursor="hand2")


# Open the tool window.
# on_use(kind, value) is called by the "Use" buttons, with kind "colors"
# ([pair, text, background]), "font" (px), "button" ([width, height]) or
# "screenshot" (the file path). start_mode is "text", "pick" or "button".
def open_tool(root, on_use, start_mode):
    tool.clear()
    tool["on_use"] = on_use
    tool["image"] = None
    tool["shown_image"] = None
    tool["path"] = ""
    tool["zoom"] = 1
    tool["start"] = None
    tool["box"] = None
    tool["text_color"] = None
    tool["background"] = None
    tool["ink_px"] = 0
    tool["button_px"] = None
    tool["next_pick"] = "text"

    window = tk.Toplevel(root)
    window.title("Measure from Screenshot")
    window.geometry("1180x760")
    window.configure(bg="#F8FAFC")
    window.transient(root)
    tool["window"] = window

    # top bar: open file, scale and zoom
    top = tk.Frame(window, bg="#F8FAFC")
    top.pack(fill="x", padx=12, pady=8)
    panel_button(top, "1. Open PNG Screenshot...", open_image).pack(side="left")
    tk.Button(top, text="Done", command=close_tool, font=BOLD_FONT, bg="#E2E8F0", relief="flat",
              padx=20, pady=4, cursor="hand2").pack(side="right", padx=(16, 0))
    tool["zoom_box"] = ttk.Combobox(top, values=ZOOM_CHOICES, state="readonly", width=6, font=BODY_FONT)
    tool["zoom_box"].set("100%")
    tool["zoom_box"].pack(side="right", padx=(4, 0))
    tool["zoom_box"].bind("<<ComboboxSelected>>", lambda event: show_image())
    tk.Label(top, text="Zoom", font=BODY_FONT, bg="#F8FAFC").pack(side="right")
    tool["scale_box"] = ttk.Combobox(top, values=SCALE_CHOICES, state="readonly", width=13, font=BODY_FONT)
    tool["scale_box"].set(SCALE_CHOICES[0])
    tool["scale_box"].pack(side="right", padx=(4, 16))
    tool["scale_box"].bind("<<ComboboxSelected>>", lambda event: refresh_results())
    tk.Label(top, text="Screen scale", font=BODY_FONT, bg="#F8FAFC").pack(side="right")
    tool["file_label"] = tk.Label(top, text="No screenshot opened yet", font=BODY_FONT, bg="#F8FAFC",
                                  anchor="w")
    tool["file_label"].pack(side="left", padx=10, fill="x", expand=True)

    # right-hand panel with tools and results
    panel = tk.Frame(window, bg="#F8FAFC", width=330)
    panel.pack(side="right", fill="y", padx=12)
    panel.pack_propagate(False)

    panel_heading(panel, "2. Choose a tool")
    tool["mode"] = tk.StringVar(value=start_mode)
    tk.Radiobutton(panel, text="Select text (colors + font size)", value="text", variable=tool["mode"],
                   command=change_mode, font=BODY_FONT, bg="#F8FAFC").pack(anchor="w")
    tk.Radiobutton(panel, text="Pick colors (click)", value="pick", variable=tool["mode"],
                   command=change_mode, font=BODY_FONT, bg="#F8FAFC").pack(anchor="w")
    tk.Radiobutton(panel, text="Measure button (drag)", value="button", variable=tool["mode"],
                   command=change_mode, font=BODY_FONT, bg="#F8FAFC").pack(anchor="w")
    tool["instructions"] = tk.Label(panel, text="", font=SMALL_FONT, bg="#F8FAFC", fg="#334155",
                                    wraplength=310, justify="left", anchor="w")
    tool["instructions"].pack(fill="x", pady=(4, 0))

    panel_heading(panel, "Results")
    row = tk.Frame(panel, bg="#F8FAFC")
    row.pack(fill="x", pady=2)
    tk.Label(row, text="Text color", font=BODY_FONT, bg="#F8FAFC", width=11, anchor="w").pack(side="left")
    tool["text_swatch"] = tk.Label(row, font=("Consolas", 11, "bold"), relief="solid", borderwidth=1)
    tool["text_swatch"].pack(side="left")
    row = tk.Frame(panel, bg="#F8FAFC")
    row.pack(fill="x", pady=2)
    tk.Label(row, text="Background", font=BODY_FONT, bg="#F8FAFC", width=11, anchor="w").pack(side="left")
    tool["background_swatch"] = tk.Label(row, font=("Consolas", 11, "bold"), relief="solid", borderwidth=1)
    tool["background_swatch"].pack(side="left")
    tool["ratio_label"] = tk.Label(panel, text="", font=BOLD_FONT, bg="#F8FAFC", anchor="w")
    tool["ratio_label"].pack(fill="x", pady=(4, 0))
    tool["font_label"] = tk.Label(panel, text="", font=BODY_FONT, bg="#F8FAFC", anchor="w")
    tool["font_label"].pack(fill="x")
    tool["button_label"] = tk.Label(panel, text="", font=BODY_FONT, bg="#F8FAFC", anchor="w")
    tool["button_label"].pack(fill="x")

    panel_heading(panel, "3. Send to your audit")
    row = tk.Frame(panel, bg="#F8FAFC")
    row.pack(fill="x", pady=3)
    panel_button(row, "Use colors", use_colors).pack(side="left")
    tk.Label(row, text="  in pair", font=BODY_FONT, bg="#F8FAFC").pack(side="left")
    tool["pair_box"] = ttk.Combobox(row, values=["1", "2", "3"], state="readonly", width=3, font=BODY_FONT)
    tool["pair_box"].set("1")
    tool["pair_box"].pack(side="left", padx=4)
    panel_button(panel, "Use font size", use_font_size).pack(anchor="w", pady=3)
    panel_button(panel, "Use button size", use_button_size).pack(anchor="w", pady=3)

    tool["message_label"] = tk.Label(panel, text="Step 1: open a PNG screenshot of your page (button at the top left).", font=SMALL_FONT,
                                     bg="#F8FAFC", fg="#1D4ED8", wraplength=310, justify="left", anchor="w")
    tool["message_label"].pack(fill="x", pady=(12, 0))
    tk.Label(panel, text="Screen scale = your Windows display scale (Settings > Display) when the "
             "screenshot was taken. Font size is an estimate.", font=SMALL_FONT, bg="#F8FAFC", fg="#475569",
             wraplength=310, justify="left", anchor="w").pack(fill="x", pady=(8, 0))

    # the screenshot area with scrollbars
    area = tk.Frame(window, bg="#F8FAFC")
    area.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=(0, 12))
    canvas = tk.Canvas(area, bg="#CBD5E1", highlightthickness=0)
    y_scroll = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
    x_scroll = ttk.Scrollbar(area, orient="horizontal", command=canvas.xview)
    canvas.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
    y_scroll.pack(side="right", fill="y")
    x_scroll.pack(side="bottom", fill="x")
    canvas.pack(side="left", fill="both", expand=True)
    tool["canvas"] = canvas
    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    canvas.bind("<MouseWheel>", on_wheel)
    canvas.bind("<Shift-MouseWheel>", on_shift_wheel)

    change_mode()
    refresh_results()
    window.protocol("WM_DELETE_WINDOW", close_tool)
    window.grab_set()   # keep the focus on this window until Done
    # open the last screenshot again so the user does not have to find it twice
    if last_path["path"] != "" and os.path.exists(last_path["path"]):
        load_image(last_path["path"])
