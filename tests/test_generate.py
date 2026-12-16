# xl-Pipette tests: palettes generated from a color by a harmony.
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))

import colors
import generate

STEEL = (79, 148, 205)


def hue(color):
    return colors.rgb_to_oklch(*(int(color[i:i + 2], 16) for i in (1, 3, 5)))[2]


def turn(a, b):
    return abs((a - b + 180) % 360 - 180)


class Generate(unittest.TestCase):

    def test_every_harmony_keeps_the_color_and_the_count(self):
        for harmony in generate.HARMONIES:
            for count in range(generate.fewest(harmony), generate.MOST + 1):
                found = generate.generate(STEEL, harmony, count)
                self.assertEqual(len(found), count, (harmony, count))
                self.assertEqual(len(set(found)), count, (harmony, count))
                self.assertIn("#4f94cd", found, (harmony, count))
                for color in found:
                    self.assertRegex(color, "^#[0-9a-f]{6}$")

    def test_count_is_kept_in_bounds(self):
        self.assertEqual(len(generate.generate(STEEL, "square", 1)), 4)
        self.assertEqual(len(generate.generate(STEEL, "shades", 40)), generate.MOST)

    def test_hues_follow_the_harmony(self):
        base = hue("#4f94cd")
        found = generate.generate(STEEL, "complementary", 2)
        self.assertLess(turn(hue(found[1]), base + 180), 12)
        found = generate.generate(STEEL, "triadic", 3)
        self.assertLess(turn(hue(found[1]), base + 120), 12)
        self.assertLess(turn(hue(found[2]), base + 240), 12)

    def test_shades_run_dark_to_light(self):
        found = generate.generate(STEEL, "shades", 8)
        lightness = [colors.rgb_to_oklch(*(int(c[i:i + 2], 16) for i in (1, 3, 5)))[0] for c in found]
        self.assertEqual(lightness, sorted(lightness))

    def test_shuffle_is_repeatable_and_different(self):
        plain = generate.generate(STEEL, "triadic", 8)
        once = generate.generate(STEEL, "triadic", 8, seed=7)
        self.assertEqual(once, generate.generate(STEEL, "triadic", 8, seed=7))
        self.assertNotEqual(once, plain)
        self.assertIn("#4f94cd", once)

    def test_a_gray_gives_grays(self):
        for color in generate.generate((128, 128, 128), "triadic", 6):
            r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
            self.assertTrue(r == g == b, color)


if __name__ == "__main__":
    unittest.main()
