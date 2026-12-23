"""Tests for colors.py: the color models, reading and writing values, and the OKLCH limit."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))
import colors  # noqa: E402


class Models(unittest.TestCase):
    def test_hsv_round_trip(self):
        for rgb in [(255, 132, 103), (0, 0, 0), (255, 255, 255), (28, 104, 114), (0, 255, 0)]:
            h, s, v = colors.rgb_to_hsv(*rgb)
            self.assertEqual(colors.to_bytes(colors.hsv_to_rgb(h or 0, s, v)), rgb)

    def test_hsl_round_trip(self):
        for rgb in [(255, 132, 103), (206, 92, 0), (128, 128, 128)]:
            h, s, l = colors.rgb_to_hsl(*rgb)
            self.assertEqual(colors.to_bytes(colors.hsl_to_rgb(h or 0, s, l)), rgb)

    def test_gray_has_no_hue(self):
        self.assertIsNone(colors.rgb_to_hsv(90, 90, 90)[0])
        self.assertIsNone(colors.rgb_to_oklch(90, 90, 90)[2])

    def test_oklch_known_values(self):
        # white, and #FF0000 (CSS: oklch(62.8% 0.2577 29.23))
        l, c, _h = colors.rgb_to_oklch(255, 255, 255)
        self.assertAlmostEqual(l, 1.0, places=3)
        self.assertLess(c, 1e-3)
        l, c, h = colors.rgb_to_oklch(255, 0, 0)
        self.assertAlmostEqual(l, 0.628, places=3)
        self.assertAlmostEqual(c, 0.2577, places=3)
        self.assertAlmostEqual(h, 29.23, places=1)

    def test_oklch_round_trip(self):
        for rgb in [(255, 132, 103), (28, 104, 114), (79, 162, 124)]:
            self.assertEqual(colors.to_bytes(colors.oklch_to_rgb(*colors.rgb_to_oklch(*rgb))), rgb)

    def test_past_the_limit_keeps_lightness_and_hue(self):
        # the OKLCH site's example: oklch(0.65 0.32 162) is past sRGB's limit
        self.assertFalse(colors.in_gamut(0.65, 0.32, 162))
        rgb = colors.oklch_to_rgb(0.65, 0.32, 162)
        l, c, h = colors.rgb_to_oklch(*rgb)
        self.assertAlmostEqual(l, 0.65, places=2)
        self.assertAlmostEqual(h, 162, delta=1.5)
        self.assertAlmostEqual(c, colors.max_chroma(0.65, 162), delta=0.004)


class Values(unittest.TestCase):
    def rgb(self, text):
        return colors.to_bytes(colors.parse(text)["rgb"])

    def test_hex(self):
        self.assertEqual(self.rgb("#FF8467"), (255, 132, 103))
        self.assertEqual(self.rgb("ff8467"), (255, 132, 103))
        self.assertEqual(self.rgb("#f80"), (255, 136, 0))
        self.assertAlmostEqual(colors.parse("#ff846780")["alpha"], 128 / 255)

    def test_css_functions(self):
        self.assertEqual(self.rgb("rgb(255 132 103)"), (255, 132, 103))
        self.assertEqual(self.rgb("rgba(255, 132, 103, 0.5)"), (255, 132, 103))
        self.assertEqual(colors.parse("rgb(255 132 103 / 50%)")["alpha"], 0.5)
        self.assertEqual(self.rgb("hsl(11 100% 70%)"), (255, 130, 102))
        self.assertEqual(self.rgb("teal"), (0, 128, 128))
        parsed = colors.parse("oklch(65% 0.32 162)")
        self.assertEqual(parsed["oklch"], (0.65, 0.32, 162))

    def test_not_colors(self):
        for text in ["", "hello", "#12345", "rgb(1 2)", "rgb(a b c)", "oklch(1 2 3"]:
            self.assertIsNone(colors.parse(text), text)

    def test_numbers_too_big_are_not_colors(self):
        """1e999 reads as infinity: not a color, and no crash."""
        for text in ["hsl(1e999 100% 50%)", "hsl(-1e999, 100%, 50%)", "rgb(1e999 0 0)", "oklch(0.5 1e999 20)",
                     "oklch(0.5 0.1 1e999)", "rgb(1 2 3 / 1e999)"]:
            self.assertIsNone(colors.parse(text), text)

    def test_formats(self):
        rgb = (255, 132, 103)
        self.assertEqual(colors.format_value("hex", rgb), "#FF8467")
        self.assertEqual(colors.format_value("hex", rgb, 0.5), "#FF846780")
        self.assertEqual(colors.format_value("rgb", rgb), "rgb(255 132 103)")
        self.assertEqual(colors.format_value("rgb", rgb, 0.5), "rgb(255 132 103 / 50%)")
        self.assertEqual(colors.format_value("hsl", rgb), "hsl(11.4 100% 70.2%)")
        self.assertEqual(colors.format_value("oklch", rgb), "oklch(74.6% 0.156 34.4)")
        self.assertEqual(colors.format_value("oklch", rgb, oklch=(0.65, 0.32, 162)), "oklch(65% 0.32 162)")

    def test_whole_numbers_keep_their_zeros(self):
        self.assertEqual(colors.format_value("hsl", (0, 255, 0)), "hsl(120 100% 50%)")
        state = colors.ColorState()
        state.set_oklch(0.7, 0.36, 160)
        self.assertEqual(state.value("oklch"), "oklch(70% 0.36 160)")

    def test_every_format_reads_back(self):
        state = colors.ColorState((28, 104, 114))
        for fmt in colors.FORMATS:
            self.assertEqual(self.rgb(state.value(fmt)), (28, 104, 114), fmt)


class State(unittest.TestCase):
    def test_hue_survives_gray(self):
        state = colors.ColorState((255, 0, 0))
        state.set_hsv(120, 0, 50)
        state.set_hsv(state.h, 100, 100)
        self.assertEqual(state.rgb_bytes, (0, 255, 0))

    def test_oklch_asked_is_kept(self):
        state = colors.ColorState()
        heard = []
        state.connect(heard.append)
        state.set_oklch(0.65, 0.32, 162, source="area")
        self.assertEqual(heard, ["area"])
        self.assertTrue(state.out_of_gamut)
        self.assertEqual(state.oklch, (0.65, 0.32, 162))
        self.assertLess(state.oklch_shown[1], 0.2)
        state.set_rgb((10, 20, 30))
        self.assertIsNone(state.oklch_asked)
        self.assertFalse(state.out_of_gamut)


class Contrast(unittest.TestCase):
    def test_black_on_white_and_same(self):
        self.assertAlmostEqual(colors.contrast((0, 0, 0), (255, 255, 255)), 21.0)
        self.assertAlmostEqual(colors.contrast((52, 101, 164), (52, 101, 164)), 1.0)

    def test_known_ratios(self):
        # WebAIM's checker: #767676 on white is 4.54 : 1, the lightest gray that passes AA
        self.assertAlmostEqual(colors.contrast((0x76, 0x76, 0x76), (255, 255, 255)), 4.54, places=2)
        self.assertLess(colors.contrast((0x77, 0x77, 0x77), (255, 255, 255)), colors.AA)

    def test_ratio_text_never_rounds_up(self):
        self.assertEqual(colors.ratio_text(4.4999), "4.49 : 1")
        self.assertEqual(colors.ratio_text(21.0), "21 : 1")
        self.assertEqual(colors.ratio_text(7.2), "7.2 : 1")

    def test_see_through_mixes_with_background(self):
        self.assertEqual(colors.over((0, 0, 0), 0.5, (255, 255, 255)), (127.5, 127.5, 127.5))


X11 = any(os.path.exists(path) for path in colors.X11_FILES)


class Names(unittest.TestCase):
    def test_exact_names(self):
        import names
        self.assertEqual(names.describe((0, 128, 128)), ("Teal", True))
        self.assertEqual(names.describe((0x34, 0x65, 0xa4)), ("Tango Sky Blue 2", True))

    def test_nearest_name(self):
        import names
        self.assertEqual(names.describe((0xfe, 0x01, 0x02)), ("Red", False))

    def test_names_read_as_words(self):
        import names
        self.assertEqual(names.describe((0x55, 0x6b, 0x2f)), ("Dark Olive Green", True))
        self.assertEqual(colors.spoken("darkolivegreen"), "dark olive green")
        self.assertEqual(colors.spoken("rebeccapurple"), "rebecca purple")
        self.assertEqual(colors.spoken("red"), "red")
        self.assertEqual(names.title("light goldenrod yellow"), "Light Goldenrod Yellow")
        self.assertEqual(names.sentence("close to Teal"), "Close to Teal")

    def test_spaced_names_parse(self):
        rgb = lambda text: colors.to_bytes(colors.parse(text)["rgb"])  # noqa: E731
        self.assertEqual(rgb("dark olive green"), (0x55, 0x6b, 0x2f))
        self.assertEqual(rgb("Rebecca-Purple"), (0x66, 0x33, 0x99))

    @unittest.skipUnless(X11, "no X11 rgb.txt")
    def test_x11_names(self):
        import names
        self.assertEqual(colors.to_bytes(colors.parse("Steel Blue 3")["rgb"]), (0x4f, 0x94, 0xcd))
        self.assertEqual(colors.x11_spoken("steelblue3"), "steel blue 3")
        self.assertEqual(names.describe((0x4f, 0x94, 0xcd)), ("Steel Blue 3", True))
        # X11's gray is not CSS's gray: the CSS one wins
        self.assertEqual(colors.to_bytes(colors.parse("gray")["rgb"]), (128, 128, 128))

    def test_plain_words(self):
        import names
        self.assertEqual(names.plain((0x55, 0x6b, 0x2f)), "deep yellow green")
        self.assertEqual(names.plain((0, 0, 0)), "black")
        self.assertEqual(names.plain((255, 255, 255)), "white")
        self.assertEqual(names.plain((0x77, 0x77, 0x77)), "medium gray")
        self.assertEqual(names.plain((0xd3, 0xd7, 0xcf)), "greenish white")

    def test_every_iscc_nbs_centroid_names_itself(self):
        import iscc_nbs
        import names
        self.assertEqual(len(iscc_nbs.CENTROIDS), 267)
        for _number, modifier, hue, code in iscc_nbs.CENTROIDS:
            rgb = colors.to_bytes(colors.parse(code)["rgb"])
            self.assertEqual(names.plain_parts(rgb), (modifier, hue), code)


class DragAndDrop(unittest.TestCase):
    def test_x_color_both_ways(self):
        import dnd
        data = dnd.pack_x_color((102, 51, 153), 0.5)
        self.assertEqual(len(data), 8)
        parsed = dnd.unpack_x_color(data)
        self.assertEqual(colors.to_bytes(parsed["rgb"]), (102, 51, 153))
        self.assertEqual(parsed["alpha"], 0.5)
        self.assertIsNone(dnd.unpack_x_color(b"\x00\x01"))

    def test_dropped_text(self):
        import dnd
        self.assertEqual(colors.to_bytes(dnd.parse_text("  #3465a4\n")["rgb"]), (0x34, 0x65, 0xa4))
        self.assertEqual(colors.to_bytes(dnd.parse_text("dark olive green")["rgb"]), (0x55, 0x6b, 0x2f))
        self.assertIsNone(dnd.parse_text("a whole paragraph of words, " * 20))
        self.assertIsNone(dnd.parse_text(""))


if __name__ == "__main__":
    unittest.main()
