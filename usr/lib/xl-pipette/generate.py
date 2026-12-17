# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Palettes made from one color by the rules of color harmony, worked out in OKLCH so that the steps
between the colors look even.

A harmony picks the hues: the color's own (Shades), its neighbors (Analogous), the hue opposite
(Complementary), the two beside the opposite (Split Complementary), three or four evenly around the
wheel (Triadic, Square). Each hue gets a run of lightnesses, dark to light, centered on the color's own
lightness (and as wide as the lightest and darkest allow when the run is long), with as much chroma as
it can take up to the color's own. The color itself takes its place in its own hue's run. Shuffle varies the hues a
little, the run of lightness and the chroma, from a number (seed): the same seed gives the same palette."""

import random

import colors
from i18n import N_

# key: (name, the hues as turns from the color's own, in degrees)
HARMONIES = {
    "shades": (N_("Shades"), [0]),
    "analogous": (N_("Analogous"), [0, -30, 30]),
    "complementary": (N_("Complementary"), [0, 180]),
    "split": (N_("Split Complementary"), [0, 150, 210]),
    "triadic": (N_("Triadic"), [0, 120, 240]),
    "square": (N_("Square"), [0, 90, 180, 270]),
}
MOST = 36           # the most colors a generated palette has: four rows of the picker's nine
GRAY = 0.02         # under this chroma, a color counts as gray: its harmonies are grays too


def fewest(harmony):
    """The fewest colors a harmony can have: one for each of its hues."""
    return len(HARMONIES[harmony][1])


def generate(rgb, harmony, count, seed=0):
    """count "#rrggbb" colors in harmony with rgb (0..255): the run of the color's own hue (with the color
    itself in it), then each other hue's, each run dark to light. seed 0 is the plain harmony; any other
    number varies it."""
    count = max(fewest(harmony), min(MOST, count))
    base_hex = colors.hex_of(rgb).lower()
    lightness, chroma, hue = colors.rgb_to_oklch(*rgb)
    gray = hue is None or chroma < GRAY
    hue = hue or 0.0
    turns = list(HARMONIES[harmony][1])
    if gray:
        turns = [0]     # a gray has no hue to turn: its palette is grays
    rng = random.Random(seed) if seed else None
    if rng:
        turns = [turns[0]] + [t + rng.uniform(-12, 12) for t in turns[1:]]
    darkest, lightest = (rng.uniform(0.22, 0.36), rng.uniform(0.86, 0.96)) if rng else (0.28, 0.93)
    strength = rng.uniform(0.75, 1.2) if rng else 1.0

    # the colors each hue gets: the color's own hue the most
    shares = [count // len(turns)] * len(turns)
    for i in range(count - sum(shares)):
        shares[i] += 1

    result = []
    for turn, share in zip(turns, shares):
        h = (hue + turn) % 360
        low, high = min(darkest, lightness), max(lightest, lightness)
        step = min((high - low) / (share - 1), 0.16) if share > 1 else 0
        span = step * (share - 1)
        start = min(max(lightness - span / 2, low), high - span)
        steps = [start + step * i for i in range(share)]
        run = []
        for step in steps:
            c = 0.0 if gray else min(chroma * strength, colors.max_chroma(step, h) * 0.92)
            run.append(colors.hex_of(colors.oklch_to_rgb(step, c, h)).lower())
        if turn == 0:
            # the color itself, in place of the step nearest its lightness
            nearest = min(range(len(steps)), key=lambda i: abs(steps[i] - lightness))
            run[nearest] = base_hex
        result += run
    # no color twice (a dark step can round to the same as the next): nudge repeats along
    seen = set()
    for i, color in enumerate(result):
        while color in seen:
            r, g, b = (int(color[k:k + 2], 16) for k in (1, 3, 5))
            color = colors.hex_of((min(255, r + 1), min(255, g + 1), min(255, b + 1))).lower()
        seen.add(color)
        result[i] = color
    return result


# --- the dialog

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

import choice
import eyedropper
import names
import swatches
from i18n import _

SHUFFLE = 1     # the Shuffle button's response: it doesn't close the dialog


class GenerateDialog(Gtk.Dialog):
    """Makes a palette from a color. run_dialog() gives (name, colors), or None if cancelled."""

    def __init__(self, parent, rgb):
        super().__init__(title=_("Generate a Palette"), transient_for=parent, modal=True, resizable=False)
        self.rgb = tuple(round(x) for x in rgb)
        self.seed = 0
        self.closed = False         # destroyed: a pick that ends later has nowhere to go
        self.connect("destroy", lambda _d: setattr(self, "closed", True))
        self.named_by_hand = False
        self.setting_name = False
        shuffle = self.add_button(_("_Shuffle"), SHUFFLE)
        shuffle.set_tooltip_text(_("Vary the hues, lightness and chroma a little"))
        self.add_button(_("_Cancel"), Gtk.ResponseType.CANCEL)
        self.add_button(_("C_reate"), Gtk.ResponseType.OK).get_style_context().add_class("suggested-action")
        self.set_default_response(Gtk.ResponseType.OK)
        action_area = shuffle.get_parent()
        if isinstance(action_area, Gtk.ButtonBox):
            action_area.set_child_secondary(shuffle, True)      # on its own, at the start

        grid = Gtk.Grid(row_spacing=10, column_spacing=12, margin=16)
        label = Gtk.Label(label=_("_Start from:"), use_underline=True, xalign=1)
        grid.attach(label, 0, 0, 1, 1)
        start = Gtk.Box(spacing=8)
        self.base = swatches.SwatchGrid(1, cell=30, name=_("The color to start from"),
                                        on_drop=lambda _i, color, _m: self.set_base_text(color))
        self.base.editable = True
        start.pack_start(self.base, False, False, 0)
        self.base_entry = Gtk.Entry(width_chars=12, tooltip_text=_("A color in any format, or drop one here"))
        self.base_entry.connect("changed", lambda _e: self.read_base())
        label.set_mnemonic_widget(self.base_entry)
        start.pack_start(self.base_entry, False, False, 0)
        self.pick_button = Gtk.Button(tooltip_text=_("Pick the color to start from, from the screen"))
        self.pick_button.set_image(Gtk.Image.new_from_icon_name("xl-pipette-pick-symbolic", Gtk.IconSize.BUTTON))
        self.pick_button.connect("clicked", lambda _b: self.pick())
        start.pack_start(self.pick_button, False, False, 0)
        self.base_name = Gtk.Label(xalign=0)
        self.base_name.get_style_context().add_class("dim-label")
        start.pack_start(self.base_name, False, False, 0)
        grid.attach(start, 1, 0, 1, 1)

        label = Gtk.Label(label=_("_Harmony:"), use_underline=True, xalign=1)
        grid.attach(label, 0, 1, 1, 1)
        label.set_valign(Gtk.Align.START)
        label.set_margin_top(6)     # beside the first row
        self.harmony = choice.Choice([(key, _(title), None) for key, (title, _turns) in HARMONIES.items()],
                                     on_change=lambda _key: self.update(), per_row=3, name=_("Harmony"))
        self.harmony.set_halign(Gtk.Align.START)
        self.harmony.set_quietly("analogous")
        label.set_mnemonic_widget(self.harmony.first())
        grid.attach(self.harmony, 1, 1, 1, 1)

        label = Gtk.Label(label=_("C_olors:"), use_underline=True, xalign=1)
        grid.attach(label, 0, 2, 1, 1)
        self.count = Gtk.SpinButton.new_with_range(1, MOST, 1)
        self.count.set_value(8)
        self.count.set_halign(Gtk.Align.START)
        self.count.connect("value-changed", lambda _s: self.update())
        label.set_mnemonic_widget(self.count)
        grid.attach(self.count, 1, 2, 1, 1)

        self.preview = swatches.SwatchGrid(9, cell=30, gap=3, name=_("The new palette"))     # as the picker shows it
        grid.attach(self.preview, 0, 3, 2, 1)

        label = Gtk.Label(label=_("_Name:"), use_underline=True, xalign=1)
        grid.attach(label, 0, 4, 1, 1)
        self.name = Gtk.Entry(activates_default=True, hexpand=True)
        self.name.connect("changed", lambda _e: self.setting_name or setattr(self, "named_by_hand", True))
        label.set_mnemonic_widget(self.name)
        grid.attach(self.name, 1, 4, 1, 1)
        self.get_content_area().add(grid)

        self.base_entry.set_text(colors.hex_of(self.rgb))
        self.update()
        self.show_all()

    def pick(self):
        self.pick_button.set_sensitive(False)
        eyedropper.pick(self, self.on_picked)

    def on_picked(self, color):
        if self.closed:
            return
        self.pick_button.set_sensitive(True)
        if color:
            self.set_base_text(color)
        self.present()

    def set_base_text(self, color):
        self.base_entry.set_text(color.upper())

    def read_base(self):
        parsed = colors.parse(self.base_entry.get_text())
        self.base_entry.get_style_context().remove_class("error")
        if not parsed:
            self.base_entry.get_style_context().add_class("error")
            return
        self.rgb = tuple(round(x) for x in parsed["rgb"])
        self.update()

    def colors(self):
        return generate(self.rgb, self.harmony.get_active_id(), self.count.get_value_as_int(), self.seed)

    def update(self):
        harmony = self.harmony.get_active_id()
        least = fewest(harmony)
        self.count.get_adjustment().set_lower(least)
        if self.count.get_value_as_int() < least:
            self.count.set_value(least)     # comes back here with the new number
            return
        hex_ = colors.hex_of(self.rgb).lower()
        self.base.set_colors([hex_])
        name = names.describe(self.rgb)[0]
        self.base_name.set_text(name)
        self.preview.set_colors(self.colors())
        if not self.named_by_hand:
            self.setting_name = True
            # Translators: a generated palette's name: a color's name and a harmony, "Teal Triadic"
            self.name.set_text(_("%(color)s %(harmony)s") % {"color": name, "harmony": _(HARMONIES[harmony][0])})
            self.setting_name = False

    def run_dialog(self):
        while True:
            answer = self.run()
            if answer == SHUFFLE:
                self.seed = random.randrange(1, 1 << 30)
                self.update()
                continue
            name = self.name.get_text().strip()
            result = (name or _("My palette"), self.colors()) if answer == Gtk.ResponseType.OK else None
            self.destroy()
            return result
