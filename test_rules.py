# test_rules.py
# Unit tests for the rule math, scoring and validators.
# Run with:  python -m unittest test_rules -v

import unittest

import rules
import checklist
import validators
import image_tools


# Make a checklist list from a string of answers like "yyyyyyyypp".
def make_checklist(answers):
    items = []
    number = 1
    for answer in answers:
        items.append({"heuristic": number, "answer": answer})
        number = number + 1
    return items


class TestContrast(unittest.TestCase):

    def test_black_on_white_is_21_and_passes(self):
        ratio = rules.contrast_ratio("#000000", "#FFFFFF")
        self.assertEqual(format(ratio, ".2f"), "21.00")
        result = rules.check_contrast([{"text": "#000000", "background": "#FFFFFF"}])[0]
        self.assertTrue(result["passed"])

    def test_777777_on_white_is_4_48_and_fails(self):
        ratio = rules.contrast_ratio("#777777", "#FFFFFF")
        self.assertEqual(format(ratio, ".2f"), "4.48")
        result = rules.check_contrast([{"text": "#777777", "background": "#FFFFFF"}])[0]
        self.assertEqual(result["value"], 4.48)
        self.assertFalse(result["passed"])

    def test_order_of_colors_does_not_matter(self):
        self.assertAlmostEqual(rules.contrast_ratio("#FFFFFF", "#777777"),
                               rules.contrast_ratio("#777777", "#FFFFFF"))

    def test_each_pair_is_checked_separately(self):
        results = rules.check_contrast([
            {"text": "#000000", "background": "#FFFFFF"},
            {"text": "#777777", "background": "#FFFFFF"}
        ])
        self.assertEqual(len(results), 2)
        self.assertTrue(results[0]["passed"])
        self.assertFalse(results[1]["passed"])


class TestButtonAndFont(unittest.TestCase):

    def test_button_40_touch_fails(self):
        self.assertFalse(rules.check_button_size(40, 40, True)["passed"])

    def test_button_48_touch_passes(self):
        self.assertTrue(rules.check_button_size(48, 48, True)["passed"])

    def test_button_30_non_touch_passes(self):
        self.assertTrue(rules.check_button_size(30, 30, False)["passed"])

    def test_font_14_fails(self):
        self.assertFalse(rules.check_font_size(14)["passed"])

    def test_font_16_passes(self):
        self.assertTrue(rules.check_font_size(16)["passed"])


class TestScoring(unittest.TestCase):

    def test_all_yes_and_all_rules_pass_scores_100(self):
        measurements = {
            "color_pairs": [{"text": "#000000", "background": "#FFFFFF"}],
            "font_size_px": 16,
            "button": {"width_px": 48, "height_px": 48, "touch": True}
        }
        results = rules.run_all_checks(measurements)
        answers = make_checklist("yyyyyyyyyy")
        self.assertEqual(checklist.calculate_score(results, answers), 100)
        self.assertEqual(len(checklist.build_issues(results, answers)), 0)

    def test_login_page_example_scores_62_with_4_issues(self):
        measurements = {
            "color_pairs": [{"text": "#777777", "background": "#FFFFFF"}],
            "font_size_px": 14,
            "button": {"width_px": 48, "height_px": 48, "touch": True}
        }
        results = rules.run_all_checks(measurements)
        answers = make_checklist("yyyyyyyypp")
        self.assertEqual(checklist.calculate_score(results, answers), 62)
        self.assertEqual(len(checklist.build_issues(results, answers)), 4)

    def test_contrast_share_is_proportional(self):
        # 1 of 2 pairs pass, font and button pass: 50/3 * 2.5 = 41.67 rule points
        measurements = {
            "color_pairs": [{"text": "#000000", "background": "#FFFFFF"},
                            {"text": "#777777", "background": "#FFFFFF"}],
            "font_size_px": 16,
            "button": {"width_px": 48, "height_px": 48, "touch": True}
        }
        results = rules.run_all_checks(measurements)
        self.assertAlmostEqual(checklist.rule_points(results), 125 / 3)

    def test_bands(self):
        self.assertEqual(checklist.get_band(80), "Good")
        self.assertEqual(checklist.get_band(79), "Fair")
        self.assertEqual(checklist.get_band(60), "Fair")
        self.assertEqual(checklist.get_band(59), "Poor")


class TestValidators(unittest.TestCase):

    def test_valid_hex(self):
        self.assertTrue(validators.is_valid_hex("#1A2b3C"))

    def test_invalid_hex_rejected(self):
        for text in ["123456", "#12345", "#1234567", "#GGGGGG", "", "#12 456"]:
            self.assertFalse(validators.is_valid_hex(text), text)

    def test_positive_numbers_accepted(self):
        self.assertEqual(validators.parse_positive_number("16"), 16)
        self.assertEqual(validators.parse_positive_number("44.5"), 44.5)

    def test_non_positive_numbers_rejected(self):
        for text in ["0", "-5", "abc", "", "nan", "inf"]:
            self.assertIsNone(validators.parse_positive_number(text), text)


class TestImageTools(unittest.TestCase):

    # Make a fake 40x30 picture: white background with black "letters" on
    # rows 8 to 22 (15 rows) and a few grey blurry edge pixels around them.
    def make_text_picture(self):
        white = [255, 255, 255]
        black = [0, 0, 0]
        grey = [230, 230, 230]
        rows = []
        for y in range(30):
            row = []
            for x in range(40):
                if 8 <= y <= 22 and x % 4 == 0:
                    row.append(black)
                elif (y == 7 or y == 23) and x % 4 == 0:
                    row.append(grey)   # faint edge, should not count as ink
                else:
                    row.append(white)
            rows.append(row)
        return rows

    def test_rgb_to_hex(self):
        self.assertEqual(image_tools.rgb_to_hex([26, 77, 143]), "#1A4D8F")

    def test_finds_background_and_text_color(self):
        rows = self.make_text_picture()
        pixels = []
        for row in rows:
            for pixel in row:
                pixels.append(pixel)
        colors = image_tools.find_background_and_text(pixels)
        self.assertEqual(colors, ["#FFFFFF", "#000000"])

    def test_one_color_area_has_no_text(self):
        colors = image_tools.find_background_and_text([[255, 255, 255]] * 50)
        self.assertEqual(colors, ["#FFFFFF", None])

    def test_click_on_letter_edge_snaps_to_text_color(self):
        # mostly white, a few solid #AAAAAA pixels, clicked on a lighter edge pixel
        area = [[255, 255, 255]] * 40 + [[170, 170, 170]] * 3 + [[200, 200, 200]] * 6
        self.assertEqual(image_tools.snap_to_text_color(area, [200, 200, 200]), "#AAAAAA")

    def test_click_inside_thick_letter_keeps_exact_color(self):
        # mostly black (inside a bold letter), some white around it
        area = [[0, 0, 0]] * 40 + [[255, 255, 255]] * 9
        self.assertEqual(image_tools.snap_to_text_color(area, [0, 0, 0]), "#000000")

    def test_click_on_background_keeps_background(self):
        area = [[255, 255, 255]] * 40 + [[0, 0, 0]] * 9
        self.assertEqual(image_tools.snap_to_text_color(area, [255, 255, 255]), "#FFFFFF")

    def test_ink_height_ignores_faint_edges(self):
        rows = self.make_text_picture()
        self.assertEqual(image_tools.ink_height(rows, "#FFFFFF", "#000000"), 15)

    def test_font_size_estimate(self):
        self.assertEqual(image_tools.estimate_font_size(15, 1.0), 16)
        self.assertEqual(image_tools.estimate_font_size(30, 2.0), 16)   # 200% screen scale
        self.assertEqual(image_tools.estimate_font_size(0, 1.0), 0)

    def test_css_pixels_use_screen_scale(self):
        self.assertEqual(image_tools.to_css_pixels(96, 2.0), 48)
        self.assertEqual(image_tools.to_css_pixels(60, 1.25), 48)


if __name__ == "__main__":
    unittest.main()
