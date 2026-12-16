# xl-Pipette tests: palettes, your own and GIMP's .gpl files (no display needed).
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))

import palettes


class BuiltIn(unittest.TestCase):

    def test_tango_and_grays(self):
        self.assertEqual(len(palettes.TANGO), 36)
        self.assertEqual(len(set(palettes.TANGO)), 36)
        self.assertEqual(palettes.GRAYS[0], "#000000")
        self.assertEqual(palettes.GRAYS[-1], "#ffffff")
        self.assertEqual(len(palettes.GRAYS), 36)

    def test_collections(self):
        titles = [title for title, _keys in palettes.COLLECTIONS]
        self.assertEqual(titles[0], "Basics")
        self.assertIn("Retro & Web", titles)
        keys = [key for _title, members in palettes.COLLECTIONS for key in members]
        self.assertEqual(len(keys), len(set(keys)))     # each key is in one collection only
        self.assertEqual(set(keys), set(palettes.BUILT_IN))
        for key, (name, colors_) in palettes.BUILT_IN.items():
            self.assertTrue(name and colors_, key)
            for color in colors_:
                self.assertRegex(color, "^#[0-9a-f]{6}$", key)
        self.assertEqual(len(palettes.BUILT_IN["materialize-css"][1]), 256)
        self.assertEqual(palettes.COLLECTION_OF["nes"], "Retro & Web")

    def test_material_comes_in_rows(self):
        self.assertEqual([palettes.COLLECTION_OF[k] for k in ("gruvbox", "material", "material-static",
                                                               "material-baseline")], ["Basics"] * 4)
        self.assertEqual(palettes.ROWS["material-static"], [2] + [11] * 11)     # black and white, then 11 hues
        self.assertEqual(palettes.ROWS["material-baseline"], [2, 12, 12, 12, 12, 11, 11, 12])
        for key, rows in palettes.ROWS.items():
            self.assertEqual(sum(rows), len(palettes.BUILT_IN[key][1]), key)
        static = palettes.BUILT_IN["material-static"][1]
        self.assertEqual(static.count("#000000") + static.count("#ffffff"), 2)
        self.assertIsNone(palettes.Store(os.path.join(tempfile.mkdtemp(), "p.json")).get("tango").rows)


class Store(unittest.TestCase):

    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "palettes.json")
        self.store = palettes.Store(self.path)

    def test_new_palette_has_36_empty_slots_and_is_saved(self):
        key = self.store.add("Kitchen")
        self.assertEqual(self.store.get(key).colors, [None] * 36)
        again = palettes.Store(self.path)
        self.assertEqual(again.get(key).name, "Kitchen")

    def test_names_stay_unique(self):
        self.store.add("Kitchen")
        second = self.store.add("Kitchen")
        self.assertEqual(self.store.get(second).name, "Kitchen 2")

    def test_filling_the_last_slot_makes_room(self):
        key = self.store.add("Small", ["#ff0000"])
        self.assertEqual(self.store.get(key).colors, ["#ff0000", None])
        self.store.set_color(key, 1, "#00FF00")
        self.assertEqual(self.store.get(key).colors, ["#ff0000", "#00ff00", None])

    def test_built_in_cannot_be_found_among_yours(self):
        self.assertTrue(self.store.get("tango").built_in)
        copy = self.store.duplicate("tango", "Tango copy")
        self.assertFalse(self.store.get(copy).built_in)
        self.assertEqual(self.store.get(copy).colors[:36], palettes.TANGO)

    def test_sort_by_lightness(self):
        key = self.store.add("Grays", ["#ffffff", "#000000", "#808080"])
        self.store.sort(key, "lightness")
        self.assertEqual(self.store.get(key).colors[:3], ["#000000", "#808080", "#ffffff"])
        self.store.sort(key, "reverse")
        self.assertEqual(self.store.get(key).colors[:3], ["#ffffff", "#808080", "#000000"])

    def test_damaged_file_is_ignored(self):
        with open(self.path, "w") as file:
            file.write("{not json")
        self.assertEqual(palettes.Store(self.path).user, [])


class Gimp(unittest.TestCase):

    def test_round_trip(self):
        text = palettes.write_gpl("Test", ["#ff7f50", None, "#3465a4"])
        self.assertIn("255 127  80\tcoral", text)
        self.assertEqual(palettes.read_gpl(text, "x"), ("Test", ["#ff7f50", "#3465a4"]))

    def test_reads_gimp_files(self):
        text = "GIMP Palette\nName: Bears\nColumns: 4\n# a comment\n 10  20  30\tDark\n255 255 255 White\nbad line\n"
        self.assertEqual(palettes.read_gpl(text, "file"), ("Bears", ["#0a141e", "#ffffff"]))

    def test_not_a_palette(self):
        with self.assertRaises(palettes.NotAPalette):
            palettes.read_gpl("hello", "x")
        with self.assertRaises(palettes.NotAPalette):
            palettes.read_gpl("GIMP Palette\nName: Empty\n", "x")


if __name__ == "__main__":
    unittest.main()
