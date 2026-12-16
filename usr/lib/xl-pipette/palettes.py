# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The palettes that come with xl-Pipette. They can't be changed, but each can be copied into a palette
of your own."""

from i18n import N_, _

COLUMNS = 9     # colors in each row of the palette grid

# The Tango palette, with a teal and a pink added so each row has nine colors: light, base and dark
# rows of each hue, then grays from black to white
TANGO = [
    "#ef2929", "#fcaf3e", "#fce94f", "#8ae234", "#5fd3bc", "#729fcf", "#ad7fa8", "#f49ac1", "#e9b96e",
    "#cc0000", "#f57900", "#edd400", "#73d216", "#1fa38c", "#3465a4", "#75507b", "#e0457b", "#c17d11",
    "#a40000", "#ce5c00", "#c4a000", "#4e9a06", "#11705f", "#204a87", "#5c3566", "#a8235a", "#8f5902",
    "#000000", "#2e3436", "#555753", "#6e706b", "#888a85", "#babdb6", "#d3d7cf", "#eeeeec", "#ffffff",
]

# 36 even steps from black to white
GRAYS = ["#%02x%02x%02x" % ((round(i * 255 / 35),) * 3) for i in range(36)]

# The 216 "web-safe" colors of the early web: each of red, green and blue a multiple of 51
WEB_SAFE = ["#%02x%02x%02x" % (r, g, b) for r in range(0, 256, 51) for g in range(0, 256, 51)
            for b in range(0, 256, 51)]


def _css_named():
    """CSS's named colors, each color once, around the color wheel."""
    import colors
    unique = sorted({"#" + code.lower() for code in colors.CSS_NAMES.values()})
    return sorted(unique, key=_by_hue)


def _iscc_nbs():
    import iscc_nbs
    return [code for _number, _modifier, _hue, code in iscc_nbs.CENTROIDS]


def _collections():
    import library
    basics = [("tango", N_("Tango"), TANGO), ("grays", N_("Grays"), GRAYS),
              ("gruvbox", N_("Gruvbox"), library.GRUVBOX), ("material", N_("Material"), library.MATERIAL_36),
              ("material-static", N_("Material Static"), library.MATERIAL_STATIC),
              ("material-baseline", N_("Material Baseline"), library.MATERIAL_BASELINE),
              ("css", N_("CSS Named Colors"), _css_named()), ("web-safe", N_("Web Safe"), WEB_SAFE),
              ("iscc-nbs", N_("ISCC–NBS Colors"), _iscc_nbs())]
    return [(N_("Basics"), basics), (N_("The Kitchen"), library.KITCHEN), (N_("Linux Mint"), library.LINUX_MINT),
            (N_("Charts"), library.CHARTS),
            ("ColorBrewer", library.COLORBREWER),
            (N_("Retro & Web"), library.RETRO_WEB)]


# The built-in palettes, in collections: [(collection, [key, …])], and each by its key: (name, colors).
# A palette given as rows of colors (a list of lists) is kept flat, with the length of each row in ROWS:
# the palette grid starts each row on a line of its own.
COLLECTIONS = []
BUILT_IN = {}
COLLECTION_OF = {}
ROWS = {}


def _load_built_in():
    for title, members in _collections():
        COLLECTIONS.append((title, [key for key, _name, _colors in members]))
        for key, name, colors_ in members:
            if colors_ and isinstance(colors_[0], list):
                ROWS[key] = [len(row) for row in colors_]
                colors_ = [color for row in colors_ for color in row]
            BUILT_IN[key] = (name, colors_)
            COLLECTION_OF[key] = title


# --- your own palettes, kept in palettes.json in the settings folder

import copy
import json
import os
import re

import colors

NEW_SIZE = 36       # slots in a new palette: four rows


class Palette:
    """rows: the length of each row of the grid, for a built-in palette laid out in rows; else None."""

    def __init__(self, key, name, colors_, built_in=False, rows=None):
        self.key, self.name, self.colors, self.built_in, self.rows = key, name, colors_, built_in, rows


class Store:
    """The built-in palettes and your own. Yours can be changed; each change is saved right away. Each of
    yours ends with at least one empty slot, so there's always somewhere to keep another color."""

    def __init__(self, path):
        self.path = path
        self.user = []      # [{"id": "user-3", "name": "Kitchen", "colors": ["#rrggbb" or None, …]}]
        self.load()

    # --- reading and saving

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError):
            data = []
        self.user = []
        for item in data if isinstance(data, list) else []:
            if isinstance(item, dict) and isinstance(item.get("id"), str) and isinstance(item.get("name"), str) \
                    and isinstance(item.get("colors"), list):
                colors_ = [clean(c) for c in item["colors"]]
                self.user.append({"id": item["id"], "name": item["name"], "colors": with_room(colors_)})

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            temporary = self.path + ".new"
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(self.user, file, indent=1)
            os.replace(temporary, self.path)
        except OSError as error:
            print(f"Couldn't save the palettes in {self.path}: {error}")

    def snapshot(self):
        return copy.deepcopy(self.user)

    def restore(self, snapshot):
        self.user = copy.deepcopy(snapshot)
        self.save()

    # --- looking up

    def keys(self):
        return list(BUILT_IN) + [item["id"] for item in self.user]

    def get(self, key):
        if key in BUILT_IN:
            name, colors_ = BUILT_IN[key]
            return Palette(key, name, list(colors_), built_in=True, rows=ROWS.get(key))
        for item in self.user:
            if item["id"] == key:
                return Palette(key, item["name"], item["colors"])
        return None

    def _item(self, key):
        return next(item for item in self.user if item["id"] == key)

    def names(self):
        return {item["name"] for item in self.user}

    def unique_name(self, name):
        """The name, or "Name 2", "Name 3"… if one of yours has it already."""
        if name not in self.names():
            return name
        base = re.sub(r" \d+$", "", name)
        number = 2
        while f"{base} {number}" in self.names():
            number += 1
        return f"{base} {number}"

    def _new_key(self):
        used = {item["id"] for item in self.user}
        number = 1
        while f"user-{number}" in used:
            number += 1
        return f"user-{number}"

    # --- changing

    def add(self, name, colors_=None):
        key = self._new_key()
        colors_ = [clean(c) for c in colors_] if colors_ else [None] * NEW_SIZE
        self.user.append({"id": key, "name": self.unique_name(name), "colors": with_room(colors_)})
        self.save()
        return key

    def duplicate(self, key, name):
        return self.add(name, [c for c in self.get(key).colors])

    def rename(self, key, name):
        item = self._item(key)
        if name != item["name"]:
            item["name"] = self.unique_name(name)
            self.save()

    def delete(self, key):
        self.user = [item for item in self.user if item["id"] != key]
        self.save()

    def set_color(self, key, index, color):
        item = self._item(key)
        item["colors"][index] = clean(color)
        item["colors"] = with_room(item["colors"])
        self.save()

    def move_color(self, key, start, end):
        """Takes the color in slot start out and puts it in at slot end; the colors between move up one."""
        item = self._item(key)
        color = item["colors"].pop(start)
        item["colors"].insert(end, color)
        item["colors"] = with_room(item["colors"])
        self.save()

    def remove_slot(self, key, index):
        item = self._item(key)
        del item["colors"][index]
        item["colors"] = with_room(item["colors"])
        self.save()

    # In the Rack a palette shows its colors only, without its empty slots: these take places counted
    # that way, and keep the empty slots where they are

    def insert_color(self, key, place, color):
        """Puts a color in among the others, before the place-th color (or after the last)."""
        item = self._item(key)
        filled = [i for i, c in enumerate(item["colors"]) if c]
        index = filled[place] if place < len(filled) else (filled[-1] + 1 if filled else 0)
        item["colors"].insert(index, clean(color))
        item["colors"] = with_room(item["colors"])
        self.save()

    def arrange(self, key, start, place):
        """Moves the start-th color to before the place-th (counted before it moves)."""
        item = self._item(key)
        filled = [i for i, c in enumerate(item["colors"]) if c]
        color = item["colors"].pop(filled[start])
        self.insert_color(key, place - 1 if place > start else place, color)

    def sort(self, key, how):
        item = self._item(key)
        filled = [c for c in item["colors"] if c]
        if how == "reverse":
            filled.reverse()
        else:
            filled.sort(key=SORT_KEYS[how])
        item["colors"] = with_room(filled + [None] * (len(item["colors"]) - len(filled)))
        self.save()


def clean(color):
    """"#rrggbb", or None for an empty slot or anything that isn't a color."""
    if not isinstance(color, str):
        return None
    parsed = colors.parse(color)
    return colors.hex_of(parsed["rgb"]).lower() if parsed else None


def with_room(colors_):
    """The colors, with at least one empty slot (shown as "+") to keep another color in."""
    colors_ = list(colors_)
    if None not in colors_:
        colors_.append(None)
    return colors_


def _oklch_of(color):
    rgb = colors.parse(color)["rgb"]
    return colors.rgb_to_oklch(*rgb)


def _by_hue(color):
    l, c, h = _oklch_of(color)
    # grays last, from dark to light; colors around the wheel from red
    return (1, 0, l) if c < 0.02 or h is None else (0, (h - 20) % 360, l)


SORT_KEYS = {
    "hue": _by_hue,
    "lightness": lambda color: _oklch_of(color)[0],
    "chroma": lambda color: -_oklch_of(color)[1],
}


# --- GIMP palettes (.gpl)

class NotAPalette(ValueError):
    pass


def read_gpl(text, fallback_name):
    """(name, colors) from the text of a GIMP palette. Raises NotAPalette."""
    lines = text.splitlines()
    if not lines or not lines[0].strip().startswith("GIMP Palette"):
        raise NotAPalette(_("This isn't a GIMP palette: its first line isn't \"GIMP Palette\"."))
    name = fallback_name
    found = []
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.lower().startswith("name:"):
            name = stripped[5:].strip() or name
            continue
        if stripped.lower().startswith("columns:"):
            continue
        parts = stripped.split(None, 3)
        try:
            rgb = tuple(int(p) for p in parts[:3])
        except ValueError:
            continue
        if len(rgb) == 3 and all(0 <= c <= 255 for c in rgb):
            found.append("#%02x%02x%02x" % rgb)
    if not found:
        raise NotAPalette(_("This GIMP palette has no colors in it."))
    return name, found


def write_gpl(name, colors_):
    """The text of a GIMP palette: its empty slots are left out."""
    lines = ["GIMP Palette", f"Name: {name}", f"Columns: {COLUMNS}", "#"]
    for color in colors_:
        if color:
            rgb = colors.to_bytes(colors.parse(color)["rgb"])
            label = colors.name_of(color) or color.lower()
            lines.append("%3d %3d %3d\t%s" % (rgb + (label,)))
    return "\n".join(lines) + "\n"


_load_built_in()
