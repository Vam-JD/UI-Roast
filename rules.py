# rules.py
# Measurable HCI rule checks: color contrast (WCAG), font size, button size.

CONTRAST_REQUIRED = 4.5   # WCAG AA for normal body text
FONT_REQUIRED = 16        # px
TOUCH_BUTTON_MIN = 44     # px, for touch (mobile) screens
POINTER_BUTTON_MIN = 24   # px, for mouse/keyboard screens


# Convert "#RRGGBB" into a list of three numbers [red, green, blue] from 0 to 255.
def hex_to_rgb(hex_color):
    red = int(hex_color[1:3], 16)
    green = int(hex_color[3:5], 16)
    blue = int(hex_color[5:7], 16)
    return [red, green, blue]


# Convert one color channel (0-255) to its linear value, as in the WCAG formula.
def channel_to_linear(channel):
    value = channel / 255
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


# WCAG relative luminance of a hex color (0 = black, 1 = white).
def relative_luminance(hex_color):
    rgb = hex_to_rgb(hex_color)
    red = channel_to_linear(rgb[0])
    green = channel_to_linear(rgb[1])
    blue = channel_to_linear(rgb[2])
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


# Contrast ratio between two colors, from 1 (no contrast) to 21 (black on white).
def contrast_ratio(text_color, background_color):
    light = relative_luminance(text_color)
    dark = relative_luminance(background_color)
    if dark > light:
        light, dark = dark, light
    return (light + 0.05) / (dark + 0.05)


# Check every color pair separately. Returns a list of result dictionaries.
def check_contrast(color_pairs):
    results = []
    pair_number = 1
    for pair in color_pairs:
        ratio = contrast_ratio(pair["text"], pair["background"])
        results.append({
            "rule": "contrast",
            "pair": pair_number,
            "text": pair["text"],
            "background": pair["background"],
            "value": round(ratio, 2),
            "required": CONTRAST_REQUIRED,
            # compare the unrounded ratio so 4.48 never sneaks up to 4.5
            "passed": ratio >= CONTRAST_REQUIRED
        })
        pair_number = pair_number + 1
    return results


# Check the body font size in px.
def check_font_size(font_size_px):
    return {
        "rule": "font_size",
        "value": font_size_px,
        "required": FONT_REQUIRED,
        "passed": font_size_px >= FONT_REQUIRED
    }


# Check the main button size. Touch screens need bigger targets.
def check_button_size(width_px, height_px, touch):
    if touch:
        minimum = TOUCH_BUTTON_MIN
    else:
        minimum = POINTER_BUTTON_MIN
    return {
        "rule": "button_size",
        "value": str(width_px) + "x" + str(height_px),
        "required": str(minimum) + "x" + str(minimum),
        "touch": touch,
        "passed": width_px >= minimum and height_px >= minimum
    }


# Run all rule checks on a measurements dictionary.
# Returns one list: contrast results first, then font, then button.
def run_all_checks(measurements):
    results = check_contrast(measurements["color_pairs"])
    results.append(check_font_size(measurements["font_size_px"]))
    button = measurements["button"]
    results.append(check_button_size(button["width_px"], button["height_px"], button["touch"]))
    return results
