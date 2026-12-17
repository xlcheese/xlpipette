# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""A choice of a few, as linked buttons: one is down at a time. In place of a drop-down where every
choice fits on screen, so all of them show and one click picks."""

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


class Choice(Gtk.Box):
    """items: [(id, label, tooltip or None)], in rows of per_row (all in one row if None); the rows are
    as wide as each other. on_change(id) when another is chosen.
    get_active_id() and set_active_id(id), as a Gtk.ComboBox has them."""

    def __init__(self, items, on_change=None, per_row=None, name=""):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.on_change = on_change
        self.buttons = {}
        self.active = items[0][0]
        self.setting = False
        per_row = per_row or len(items)
        group = None
        for start in range(0, len(items), per_row):
            row = Gtk.Box()     # as wide as the widest row: each button its own width, and a share of the rest
            row.get_style_context().add_class("linked")
            for key, label, tip in items[start:start + per_row]:
                button = Gtk.RadioButton.new_with_label_from_widget(group, label)
                group = group or button
                button.set_mode(False)      # a button, not a round dot
                if tip:
                    button.set_tooltip_text(tip)
                button.connect("toggled", self.on_toggled, key)
                self.buttons[key] = button
                row.pack_start(button, True, True, 0)
            self.pack_start(row, False, False, 0)
        if name:
            self.get_accessible().set_name(name)

    def on_toggled(self, button, key):
        if not button.get_active() or key == self.active:
            return
        self.active = key
        if self.on_change and not self.setting:
            self.on_change(key)

    def get_active_id(self):
        return self.active

    def set_active_id(self, key):
        """Chooses it, as a click would (on_change is called if it's another)."""
        self.buttons[key].set_active(True)

    def set_quietly(self, key):
        """Chooses it without calling on_change."""
        self.setting = True
        self.buttons[key].set_active(True)
        self.setting = False

    def first(self):
        """The button to give the focus to, as from a label's access key."""
        return self.buttons[self.active]
