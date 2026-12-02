# image_tools.py
# Pixel math for measuring things on a screenshot (no windows here,
# so it can be unit tested). Used by screenshot_tool.py.
#
# A pixel is a list [red, green, blue] with numbers from 0 to 255.

import rules

# From the top of tall letters (h, k) to the bottom of low letters (g, y)
# is about 0.93 of the font size in common fonts such as Arial and Roboto.
INK_TO_FONT_SIZE = 0.93


# Turn [r, g, b] into "#RRGGBB".
def rgb_to_hex(pixel):
    return "#" + format(pixel[0], "02X") + format(pixel[1], "02X") + format(pixel[2], "02X")


# Count how many times each color appears. Returns a dictionary {hex: count}.
def count_colors(pixels):
    counts = {}
    for pixel in pixels:
        hex_color = rgb_to_hex(pixel)
        if hex_color in counts:
            counts[hex_color] = counts[hex_color] + 1
        else:
            counts[hex_color] = 1
    return counts


# Find the background and text colors in a selected area.
# Background = the most common color.
# Text = among colors that appear often enough (not just a stray pixel),
#        the one with the highest contrast against the background.
#        Letters have blurry (anti-aliased) edges, so only a few pixels are the
#        exact text color; "often enough" means at least 2% of the
#        non-background pixels (and at least 3), unless minimum_count is given.
# Returns [background_hex, text_hex]. text_hex is None if the area is one color.
def find_background_and_text(pixels, minimum_count=0):
    counts = count_colors(pixels)

    background = None
    for hex_color in counts:
        if background is None or counts[hex_color] > counts[background]:
            background = hex_color

    if minimum_count == 0:
        other_pixels = len(pixels) - counts[background]
        minimum_count = max(3, other_pixels // 50)
    text = None
    best_ratio = 1.0
    for hex_color in counts:
        if hex_color == background or counts[hex_color] < minimum_count:
            continue
        ratio = rules.contrast_ratio(hex_color, background)
        if ratio > best_ratio:
            best_ratio = ratio
            text = hex_color
    return [background, text]


# For a click on text: pixels is the small area around the click.
# A click on thin text often lands on a blurry letter edge. If the clicked
# color is NOT the most common color nearby (so it is part of a letter), return
# the strongest text color in the area. Otherwise (a click inside a thick
# letter or on the background) keep the exact clicked color.
def snap_to_text_color(pixels, clicked_pixel):
    clicked = rgb_to_hex(clicked_pixel)
    colors = find_background_and_text(pixels, 1)
    if clicked == colors[0] or colors[1] is None:
        return clicked
    return colors[1]


# Measure the height of the letters ("ink") in a selected area.
# rows is a list of rows, each row a list of pixels.
# A pixel counts as ink if its contrast with the background is at least
# halfway to the text color's contrast (this ignores faint edge pixels).
# Returns the number of rows from the first ink row to the last (0 if none).
def ink_height(rows, background, text):
    if text is None:
        return 0
    text_ratio = rules.contrast_ratio(text, background)
    threshold = 1 + (text_ratio - 1) / 2

    ratio_cache = {}  # remember ratios so each color is only computed once
    first_row = -1
    last_row = -1
    for row_number in range(len(rows)):
        for pixel in rows[row_number]:
            hex_color = rgb_to_hex(pixel)
            if hex_color not in ratio_cache:
                ratio_cache[hex_color] = rules.contrast_ratio(hex_color, background)
            if ratio_cache[hex_color] >= threshold:
                if first_row == -1:
                    first_row = row_number
                last_row = row_number
                break
    if first_row == -1:
        return 0
    return last_row - first_row + 1


# Estimate the CSS font size in px from the ink height in screenshot pixels.
# scale is the screen scaling, e.g. 1.25 for Windows set to 125%.
def estimate_font_size(ink_height_px, scale):
    if ink_height_px <= 0:
        return 0
    css_height = ink_height_px / scale
    return int(css_height / INK_TO_FONT_SIZE + 0.5)


# Convert a size measured on the screenshot into CSS px (whole number).
def to_css_pixels(screenshot_px, scale):
    return int(screenshot_px / scale + 0.5)
