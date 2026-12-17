# xl-Pipette tests: finding a palette in a picture, and drawing a box on the screen for one.
import colorsys
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))

import extract

SWATCHES = ["#264653", "#2a9d8f", "#e9c46a", "#f4a261", "#e76f51"]


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5))


class Canvas:
    """A picture to paint rectangles on, as a pixbuf holds its pixels (RGB, no padding)."""

    def __init__(self, width, height, color="#ffffff"):
        self.width, self.height = width, height
        self.data = bytearray(bytes(rgb(color)) * (width * height))

    def fill(self, x, y, width, height, color):
        pixel = bytes(rgb(color))
        for row in range(y, y + height):
            start = (row * self.width + x) * 3
            self.data[start:start + width * 3] = pixel * width

    def dot(self, x, y, color):
        self.fill(x, y, 1, 1, color)

    def picture(self):
        return extract.Picture(bytes(self.data), self.width, self.height, self.width * 3, 3)


def palette_page():
    """A web page's palette: five swatches on white, each with its code written under it (as thin text)."""
    page = Canvas(320, 120)
    for index, code in enumerate(SWATCHES):
        x = 12 + index * 62
        page.fill(x, 10, 52, 70, code)
        for letter in range(6):          # "text": strokes one pixel wide
            page.fill(x + 4 + letter * 7, 88, 1, 9, "#333333")
            page.fill(x + 4 + letter * 7, 92, 5, 1, "#333333")
    return page


def photo():
    """A noisy picture of a gray wall, a blue sky and a small, bright red spot."""
    rng = random.Random(4)
    page = Canvas(200, 150)
    for y in range(150):
        for x in range(200):
            if y < 60:
                base = (70, 120, 200)
            elif 90 <= x < 102 and 100 <= y < 112:
                base = (220, 30, 30)
            else:
                base = (128, 128, 124)
            noisy = tuple(max(0, min(255, c + rng.randint(-8, 8))) for c in base)
            page.dot(x, y, "#%02x%02x%02x" % noisy)
    return page


class Swatches(unittest.TestCase):

    def test_swatches_come_in_reading_order_without_background_or_text(self):
        picture = palette_page().picture()
        self.assertEqual(extract.swatches(picture), SWATCHES)
        self.assertAlmostEqual(extract.coverage(picture, SWATCHES), 5 * 52 * 70 / (320 * 120), delta=0.02)

    def test_the_background_can_be_kept(self):
        found = extract.swatches(palette_page().picture(), background=True)
        self.assertIn("#ffffff", found)
        self.assertNotIn("#333333", found)          # the text is still left out

    def test_fewer_swatches_are_the_biggest_still_in_order(self):
        page = palette_page()
        page.fill(12, 10, 52, 30, "#264653")        # the first swatch, and a smaller one under it
        page.fill(12, 40, 52, 40, "#ffffff")
        found = extract.swatches(page.picture(), most=4)
        self.assertEqual(found, SWATCHES[1:])

    def test_rows_of_swatches_read_left_to_right_then_down(self):
        page = Canvas(200, 200)
        grid = ["#ff0000", "#00ff00", "#0000ff", "#ffff00"]
        for index, code in enumerate(grid):
            page.fill(20 + (index % 2) * 90, 20 + (index // 2) * 90, 70, 70, code)
        self.assertEqual(extract.swatches(page.picture()), grid)

    def test_a_higher_threshold_merges_a_noisy_swatch(self):
        page = palette_page()
        page.fill(12, 10, 18, 70, "#2a4a57")        # a third of the first swatch a shade off, as a JPEG might
        self.assertEqual(len(extract.swatches(page.picture(), same=0.005)), 6)
        self.assertEqual(extract.swatches(page.picture(), same=0.05), SWATCHES)

    def test_apart_leaves_out_look_alikes_and_never_gives_fewer_lower(self):
        picture = palette_page().picture()
        counts = [len(extract.swatches(picture, apart=value / 1000)) for value in (150, 100, 60, 20, 0)]
        self.assertEqual(counts, sorted(counts))
        self.assertEqual(extract.swatches(picture, apart=0.1), ["#264653", "#2a9d8f", "#e9c46a", "#e76f51"])

    def test_never_more_than_most(self):
        page = Canvas(400, 400)
        for index in range(64):         # 32 hues, light and dark: each plainly its own color
            r, g, b = colorsys.hsv_to_rgb(index % 32 / 32, 0.8, 0.95 if index < 32 else 0.5)
            page.fill((index % 8) * 50, (index // 8) * 50, 50, 50, "#%02x%02x%02x" % (int(r * 255), int(g * 255),
                                                                                        int(b * 255)))
        self.assertEqual(len(extract.swatches(page.picture())), extract.MOST)


class MainColors(unittest.TestCase):

    def test_most_common_colors(self):
        found = extract.main_colors(photo().picture(), 2)
        self.assertEqual(len(found), 2)
        reds = [c for c in found if rgb(c)[0] > 180 and rgb(c)[1] < 80]
        self.assertEqual(reds, [])                  # the red spot is too small to be common
        self.assertTrue(any(rgb(c)[2] > 170 and rgb(c)[0] < 110 for c in found))     # the sky

    def test_vivid_colors_find_the_small_bright_spot(self):
        found = extract.main_colors(photo().picture(), 3, vivid=True)
        self.assertTrue(any(rgb(c)[0] > 180 and rgb(c)[1] < 80 for c in found), found)

    def test_count_is_given_or_fewer_for_a_plain_picture(self):
        self.assertEqual(len(extract.main_colors(photo().picture(), 6, apart=0)), 6)
        plain = extract.main_colors(Canvas(50, 50, "#3465a4").picture(), 5)
        self.assertGreaterEqual(len(plain), 1)
        self.assertLessEqual(len(plain), 5)
        self.assertIn("#3465a4", plain)

    def test_a_threshold_keeps_near_duplicates_out(self):
        picture = photo().picture()         # three colors, and noise
        found = extract.main_colors(picture, 6, apart=0.1)
        self.assertLessEqual(len(found), 6)
        for i, a in enumerate(found):
            for b in found[i + 1:]:
                self.assertGreaterEqual(math.dist(extract._lab(rgb(a)), extract._lab(rgb(b))), 0.1)
        # a lower threshold refills the palette with colors that are still apart
        self.assertGreater(len(extract.main_colors(picture, 6, apart=0.01)), len(found))

    def test_repeatable(self):
        picture = photo().picture()
        self.assertEqual(extract.main_colors(picture, 5), extract.main_colors(picture, 5))


if __name__ == "__main__":
    unittest.main()
