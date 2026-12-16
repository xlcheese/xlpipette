# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Finding palettes by name and by color.

A search is a few words, and a palette matches when every word does. A word matches the palette's name or
its collection ("retro", "kitchen", "yours"), or its colors: a hue (red, blue, teal…) matches a palette with
a color of that hue; a mood (pastel, dark, warm, muted…) one where at least half the colors are so; a code
(#e63946, or e63946) one with a color close to it. The colors a word picked out are returned, so they can
be marked, with a score: how much of the palette fits, so the best fits can come first. The words work in
English and in the language of the window."""

import math

import colors
from i18n import _, N_

# The hues, by their angle in OKLCH
HUES = {"red": 25, "orange": 60, "yellow": 100, "green": 145, "teal": 185, "cyan": 205, "blue": 255,
        "purple": 305, "violet": 295, "pink": 350, "magenta": 330}


def _near(hue, at, width):
    return hue is not None and abs((hue - at + 540) % 360 - 180) <= width


def _hue(at):
    return lambda l, c, h: c > 0.06 and _near(h, at, 22)


# Each word: (does a color, as (lightness, chroma, hue), fit it; must most of the palette fit it, a mood)
WORDS = {word: (_hue(at), False) for word, at in HUES.items()}
WORDS.update({
    "brown": (lambda l, c, h: c > 0.03 and l < 0.6 and _near(h, 60, 30), False),
    "gray": (lambda l, c, h: c < 0.025 and 0.2 < l < 0.92, False),
    "black": (lambda l, c, h: l < 0.2, False),
    "white": (lambda l, c, h: l > 0.96 and c < 0.02, False),
    "pastel": (lambda l, c, h: l > 0.72 and 0.02 < c < 0.15, True),
    "light": (lambda l, c, h: l > 0.75, True),
    "dark": (lambda l, c, h: l < 0.45, True),
    "warm": (lambda l, c, h: c > 0.04 and h is not None and (h < 100 or h > 330), True),
    "cool": (lambda l, c, h: c > 0.04 and h is not None and 150 < h < 300, True),
    "vivid": (lambda l, c, h: c > 0.13, True),
    "muted": (lambda l, c, h: 0.015 < c < 0.08, True),
})
SAME_AS = {"grey": "gray", "bright": "vivid"}

# The words as they're shown to translators. TRANSLATORS: words to search palettes by, typed in lowercase;
# a single word each. English works too.
WORD_NAMES = {
    "red": N_("red"), "orange": N_("orange"), "yellow": N_("yellow"), "green": N_("green"), "teal": N_("teal"),
    "cyan": N_("cyan"), "blue": N_("blue"), "purple": N_("purple"), "violet": N_("violet"), "pink": N_("pink"),
    "magenta": N_("magenta"), "brown": N_("brown"), "gray": N_("gray"), "black": N_("black"),
    "white": N_("white"), "pastel": N_("pastel"), "light": N_("light"), "dark": N_("dark"), "warm": N_("warm"),
    "cool": N_("cool"), "vivid": N_("vivid"), "muted": N_("muted"),
}
CLOSE = 0.06        # how near (in OKLab) a color must be to a code to match it


def word_of(text):
    """The color word a typed word is, in English or translated, or None."""
    text = text.casefold()
    for word, name in WORD_NAMES.items():
        if text in (word, _(name).casefold()):
            return word
    return SAME_AS.get(text)


def code_of(text):
    """The color a typed word is a code for: "#e63946", "e63946" or "#e39"; None if it isn't one."""
    digits = text[1:] if text.startswith("#") else text
    if len(digits) not in ((3, 6) if text.startswith("#") else (6,)):
        return None
    if any(d not in "0123456789abcdef" for d in digits.lower()):
        return None
    return colors.parse("#" + digits)


class Found:
    """A match: the colors (as written in the palette) that a color word picked out, and the score."""

    def __init__(self):
        self.marked = set()
        self.score = 0.0


def search(query, name, where, colors_):
    """A palette's match for a search, or None. name and where (its collection, or "Yours") as shown;
    colors_ its colors, "#rrggbb" (None for an empty slot)."""
    words = query.casefold().split()
    text = f"{name} {where}".casefold()
    found = Found()
    if not words:
        return found
    shades = [(c, colors.rgb_to_oklch(*colors.parse(c)["rgb"])) for c in colors_ if c]
    for typed in words:
        word = word_of(typed)
        code = None if word else code_of(typed)
        if code:
            target = colors.rgb_to_oklab(*code["rgb"])
            hits = [c for c, _shade in shades
                    if math.dist(colors.rgb_to_oklab(*colors.parse(c)["rgb"]), target) < CLOSE]
        elif word:
            fits, mood = WORDS[word]
            hits = [c for c, shade in shades if fits(*shade)]
            if mood and len(hits) < len(shades) * 0.5:
                hits = []
        else:
            hits = []
        if hits:
            if not (word and WORDS[word][1]):
                found.marked.update(hits)       # a mood fits most of the palette: no colors stand out
            found.score += len(hits) / len(shades)
        elif typed not in text:
            return None
    return found
