# xl-Pipette tests: finding palettes by name and color (python3 -m unittest tests.test_search).
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))

import search

SUMMER = ["#3e5c76", "#5e81ac", "#88a9c3", "#e3ecf2", None]
CANDY = ["#ffe3f1", "#ffc4e1", "#f79acb", "#a5d8ff", "#74c0fc", "#f8f9fa"]


class Search(unittest.TestCase):

    def test_by_name_and_place(self):
        self.assertIsNotNone(search.search("summer", "Summer Rain", "Yours", SUMMER))
        self.assertIsNotNone(search.search("yours", "Summer Rain", "Yours", SUMMER))
        self.assertIsNone(search.search("winter", "Summer Rain", "Yours", SUMMER))
        self.assertIsNotNone(search.search("", "Summer Rain", "Yours", SUMMER))     # nothing typed: all

    def test_every_word_must_match(self):
        self.assertIsNotNone(search.search("summer blue", "Summer Rain", "Yours", SUMMER))
        self.assertIsNone(search.search("summer red", "Summer Rain", "Yours", SUMMER))

    def test_hues_mark_their_colors(self):
        found = search.search("pink", "Cotton Candy", "The Kitchen", CANDY)
        self.assertIn("#f79acb", found.marked)
        self.assertNotIn("#74c0fc", found.marked)
        self.assertGreater(found.score, 0)

    def test_moods_need_most_of_the_palette(self):
        self.assertIsNotNone(search.search("pastel", "Cotton Candy", "The Kitchen", CANDY))
        self.assertIsNone(search.search("dark", "Cotton Candy", "The Kitchen", CANDY))
        self.assertFalse(search.search("pastel", "Cotton Candy", "The Kitchen", CANDY).marked)

    def test_codes(self):
        self.assertIn("#5e81ac", search.search("#5E81AC", "Summer Rain", "Yours", SUMMER).marked)
        self.assertIn("#5e81ac", search.search("5f82ad", "Summer Rain", "Yours", SUMMER).marked)   # close is enough
        self.assertIsNone(search.search("#ff0000", "Summer Rain", "Yours", SUMMER))
        self.assertIsNone(search.code_of("bad"))          # three letters without "#" are a word
        self.assertIsNotNone(search.code_of("#bad"))

    def test_word_spellings(self):
        self.assertEqual(search.word_of("Grey"), "gray")
        self.assertEqual(search.word_of("bright"), "vivid")
        self.assertIsNone(search.word_of("summer"))
