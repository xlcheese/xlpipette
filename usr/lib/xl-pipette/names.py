# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Names for any color:

- its name, or the nearest one: the CSS names ("dark olive green"), the Tango palette's ("Tango Sky Blue
  2") and the X11 ones ("steel blue 3");
- in plain words, from the ISCC-NBS System of Color Designation ("moderate olive green"): the name of
  the nearest of its 267 colors, translated.

"Nearest" is measured in OKLab, where the distance between two colors is about how different they
look, so the name is the one your eye would pick. (ISCC-NBS really divides the Munsell color solid into
267 blocks; the nearest block's centroid picks the same block nearly always.)"""

import math

import colors
import iscc_nbs
from i18n import _

# The Tango palette's own names, 1 the lightest (xl-Pipette's teal and pink aren't Tango's)
TANGO_NAMES = {
    "fce94f": "Butter 1", "edd400": "Butter 2", "c4a000": "Butter 3",
    "fcaf3e": "Orange 1", "f57900": "Orange 2", "ce5c00": "Orange 3",
    "e9b96e": "Chocolate 1", "c17d11": "Chocolate 2", "8f5902": "Chocolate 3",
    "8ae234": "Chameleon 1", "73d216": "Chameleon 2", "4e9a06": "Chameleon 3",
    "729fcf": "Sky Blue 1", "3465a4": "Sky Blue 2", "204a87": "Sky Blue 3",
    "ad7fa8": "Plum 1", "75507b": "Plum 2", "5c3566": "Plum 3",
    "ef2929": "Scarlet Red 1", "cc0000": "Scarlet Red 2", "a40000": "Scarlet Red 3",
    "eeeeec": "Aluminium 1", "d3d7cf": "Aluminium 2", "babdb6": "Aluminium 3",
    "888a85": "Aluminium 4", "555753": "Aluminium 5", "2e3436": "Aluminium 6",
}

_ENTRIES = None     # [(name, (L, a, b))], made the first time they're needed
_EXACT = None       # {"rrggbb": name}
_PLAIN = None       # [((L, a, b), modifier, hue)]


def _bytes(code):
    return tuple(int(code.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def title(words):
    """A name as a name is written: "dark olive green" is "Dark Olive Green", as on a paint chip."""
    return " ".join(word[:1].upper() + word[1:] for word in words.split())


def sentence(text):
    """Text that starts a line starts with a capital: "close to Teal" is "Close to Teal"."""
    return text[:1].upper() + text[1:]


def _names():
    global _ENTRIES, _EXACT
    if _ENTRIES is None:
        _ENTRIES, _EXACT = [], {}

        def add(code, name):
            code = code.lstrip("#").lower()
            if code not in _EXACT:          # the first name wins: CSS, then Tango, then X11
                _EXACT[code] = name
                _ENTRIES.append((name, colors.rgb_to_oklab(*_bytes(code))))
        for code, name in colors._NAME_OF.items():
            add(code, title(colors.spoken(name)))
        for code, name in TANGO_NAMES.items():
            add(code, "Tango " + name)
        for key, code in colors.x11_names().items():
            add(code, title(colors.x11_spoken(key)))
    return _ENTRIES, _EXACT


def describe(rgb):
    """(name, exact) for an sRGB color 0..255: ("Teal", True), or ("Steel Blue 3", False) for the nearest
    name to a color that has none."""
    entries, exact = _names()
    code = colors.hex_of(rgb)[1:].lower()
    if code in exact:
        return exact[code], True
    lab = colors.rgb_to_oklab(*colors.to_bytes(rgb))
    name, _lab = min(entries, key=lambda entry: math.dist(entry[1], lab))
    return name, False


GRAY = 0.004       # OKLCH chroma below which a color is plainly a gray
NEAR_GRAY = 0.03   # ... and below which it is a tinted gray ("greenish white", "bluish gray")
TINTED = 0.04      # the chroma of ISCC-NBS's tinted grays and pale colors, to choose from

# ISCC-NBS's grays by Munsell value (lightness, 0 to 10): white from 8.5, black below 2.5
NEUTRALS = ((8.5, "", "white"), (6.5, "light", "gray"), (4.5, "medium", "gray"), (2.5, "dark", "gray"),
            (0, "", "black"))


def munsell_value(rgb):
    """About the Munsell value of a color: its CIE lightness L* over 10."""
    y = colors.luminance(rgb)
    lightness = 116 * y ** (1 / 3) - 16 if y > 216 / 24389 else y * 24389 / 27
    return lightness / 10


def plain_parts(rgb):
    """(modifier, hue) of the color's ISCC-NBS name: ("moderate", "olive green")."""
    global _PLAIN
    rgb = colors.to_bytes(rgb)
    if colors.rgb_to_oklch(*rgb)[1] < GRAY:
        # A gray's block is long and thin, so its centroid can be farther than another color's: name
        # the grays by their lightness, as ISCC-NBS does
        value = munsell_value(rgb)
        return next((modifier, hue) for least, modifier, hue in NEUTRALS if value >= least)
    if _PLAIN is None:
        _PLAIN = []
        for _number, modifier, hue, code in iscc_nbs.CENTROIDS:
            lab = colors.rgb_to_oklab(*_bytes(code))
            _PLAIN.append((lab, math.hypot(lab[1], lab[2]), math.atan2(lab[2], lab[1]), modifier, hue))
    lab = colors.rgb_to_oklab(*rgb)
    if math.hypot(lab[1], lab[2]) >= NEAR_GRAY:
        entry = min(_PLAIN, key=lambda entry: math.dist(entry[0], lab))
    else:
        # A hint of color: a plain distance would care mostly about lightness, and call a
        # greenish gray "pale pink". Choose among the tinted grays and weigh the tint's hue too
        chroma, angle = math.hypot(lab[1], lab[2]), math.atan2(lab[2], lab[1])

        def score(entry):
            turn = abs(entry[2] - angle) % math.tau
            turn = min(turn, math.tau - turn)
            return ((entry[0][0] - lab[0]) ** 2 + (3 * (entry[1] - chroma)) ** 2
                    + (0.06 * turn) ** 2)
        entry = min((entry for entry in _PLAIN if entry[1] < TINTED), key=score)
    return entry[3], entry[4]


def plain(rgb):
    """The color in plain words, translated: "moderate olive green"."""
    modifier, hue = plain_parts(rgb)
    hue = _(iscc_nbs.HUES[hue])
    return _(iscc_nbs.MODIFIERS[modifier]) % hue if modifier else hue
