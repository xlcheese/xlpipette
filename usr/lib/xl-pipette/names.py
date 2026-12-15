# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""A name for any color: its CSS name or its Tango name if it has one, else the nearest of them.

"Nearest" is measured in OKLab, where the distance between two colors is about how different they
look, so the name is the one your eye would pick."""

import math

import colors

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


def _entries():
    global _ENTRIES
    if _ENTRIES is None:
        _ENTRIES = []
        # One CSS name per color (the first: "aqua", not "cyan"; "gray", not "grey"), then Tango's
        for code, name in colors._NAME_OF.items():
            _ENTRIES.append((name, colors.rgb_to_oklab(*_bytes(code))))
        for code, name in TANGO_NAMES.items():
            _ENTRIES.append(("Tango " + name, colors.rgb_to_oklab(*_bytes(code))))
    return _ENTRIES


def _bytes(code):
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


def describe(rgb):
    """(name, exact) for an sRGB color 0..255: ("teal", True), or ("Tango Sky Blue 2", False) for the
    nearest name to a color that has none."""
    code = colors.hex_of(rgb)[1:].lower()
    if code in colors._NAME_OF:
        return colors._NAME_OF[code], True
    if code in TANGO_NAMES:
        return "Tango " + TANGO_NAMES[code], True
    lab = colors.rgb_to_oklab(*colors.to_bytes(rgb))
    name, _lab = min(_entries(), key=lambda entry: math.dist(entry[1], lab))
    return name, False
