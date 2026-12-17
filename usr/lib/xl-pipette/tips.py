# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tips: a short note pointing at one part of the window, one each time the picker starts, until
each has been seen once. Help > Tips shows them again at any time, and they can be turned off.

They show only in the full picker, never when another program has asked for a color."""

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from i18n import N_, _

# Each tip: the part of the window it points at (a function of the window), its title and its text
TIPS = [
    (lambda w: w.pantry_grid, N_("Drag and drop color swatches!"),
     N_("Grab any swatch and drop it on the Pantry, a palette, the big swatch or the Contrast background. "
        "Inside a palette it moves; hold Ctrl to copy it instead.")),
    (lambda w: w.pick_button, N_("Sip a color from the screen"),
     N_("Click the pipette or press Ctrl+D, then pick any pixel on your screen. The magnifier helps you "
        "land on exactly the one you want.")),
    (lambda w: w.value_entry, N_("It speaks every color language"),
     N_("Type or paste #3465a4, rgb(52 101 164), hsl(…), oklch(…), or just a name like “steel blue”.")),
    (lambda w: w.swatch, N_("Changed your mind?"),
     N_("The right half of the big swatch is the color you had before. Click it to go back.")),
    (lambda w: w.rack_button, N_("Rack ’em up"),
     N_("Press Ctrl+R for the Palette Rack. Star a palette in the Extended Library to keep it in My "
        "Palettes, the picker's list, and drag palettes by their handles to put them in your order.")),
    (lambda w: w.generate_buttons["palette-screen"], N_("Take a palette to go"),
     N_("Found a palette you love on a web page? Click Selection or press Ctrl+Shift+D, then drag a box "
        "around it. Its colors become a palette of your own.")),
    (lambda w: w.contrast, N_("Can you read it?"),
     N_("Contrast shows your color as text on a background, and checks it the way the WCAG guidelines "
        "do. Green marks mean easy reading.")),
    (lambda w: w.view_buttons["oklch"], N_("Even steps for your eyes"),
     N_("The OKLCH area spaces colors the way you see them, so a step lighter really looks a step "
        "lighter. Try Ctrl+4.")),
    (lambda w: w.undo_button, N_("Oops is fine"),
     N_("Ctrl+Z takes back changes to your palettes and the Pantry, drags and drops included.")),
    (lambda w: w.menus.button, N_("Everything on one plate"),
     N_("The Buffet menu lays out every menu at once. Press F10 to dig in.")),
]

FIRST_DELAY = 900       # ms after the window opens: time for it to settle on the screen


class Tips:
    """The tips of one picker window. Settings: "tips" (shown at start, or not) and "tip_next" (the
    next tip to show; past the last, none show at start)."""

    def __init__(self, window):
        self.window = window
        self.popover = None
        self.index = None

    def at_start(self):
        settings = self.window.settings
        if settings["tips"] and settings["tip_next"] < len(TIPS):
            GLib.timeout_add(FIRST_DELAY, lambda: self.show(settings["tip_next"]) and False)

    def show_next(self):
        """Help > Tips: the next tip, round and round."""
        self.show(self.window.settings["tip_next"] % len(TIPS))

    def show(self, index):
        if not self.window.get_visible():
            return
        self.close()
        index %= len(TIPS)
        anchor, title, text = TIPS[index]
        try:
            widget = anchor(self.window)
        except (AttributeError, KeyError):
            return      # not in this kind of window
        if widget is None or not widget.get_mapped():
            return
        self.index = index
        self.window.settings["tip_next"] = max(self.window.settings["tip_next"], index + 1)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14)
        heading = Gtk.Box(spacing=8)
        icon = Gtk.Image.new_from_icon_name("xl-pipette-pick-symbolic", Gtk.IconSize.LARGE_TOOLBAR)
        heading.pack_start(icon, False, False, 0)
        label = Gtk.Label(label=_(title), xalign=0, wrap=True, max_width_chars=34)
        label.get_style_context().add_class("xl-tip-title")
        heading.pack_start(label, True, True, 0)
        box.pack_start(heading, False, False, 0)
        body = Gtk.Label(label=_(text), xalign=0, wrap=True, max_width_chars=40, width_chars=34)
        box.pack_start(body, False, False, 0)

        self.at_start_check = Gtk.CheckButton.new_with_mnemonic(_("Show a tip when xl-Pipette _starts"))
        self.at_start_check.set_active(self.window.settings["tips"])
        self.at_start_check.connect("toggled", self.on_at_start)
        box.pack_start(self.at_start_check, False, False, 0)

        buttons = Gtk.Box(spacing=6)
        count = Gtk.Label(label=_("Tip %d of %d") % (index + 1, len(TIPS)))
        count.get_style_context().add_class("dim-label")
        buttons.pack_start(count, False, False, 0)
        done = Gtk.Button.new_with_mnemonic(_("_Got It"))
        done.get_style_context().add_class("suggested-action")
        done.connect("clicked", lambda _b: self.close())
        buttons.pack_end(done, False, False, 0)
        more = Gtk.Button.new_with_mnemonic(_("_Next Tip"))
        more.connect("clicked", lambda _b: self.show(index + 1))
        buttons.pack_end(more, False, False, 0)
        box.pack_start(buttons, False, False, 0)

        self.popover = Gtk.Popover(position=Gtk.PositionType.BOTTOM)
        place = widget
        while not place.is_sensitive() and place.get_parent():
            place = place.get_parent()      # a popover greys out with a greyed-out widget (Undo, at first)
        self.popover.set_relative_to(place)
        if place is not widget:
            x, y = widget.translate_coordinates(place, 0, 0)
            area = Gdk.Rectangle()
            area.x, area.y = x, y
            area.width, area.height = widget.get_allocated_width(), widget.get_allocated_height()
            self.popover.set_pointing_to(area)
        self.popover.get_style_context().add_class("xl-tip")
        self.popover.add(box)
        self.popover.connect("closed", self.on_closed)
        box.show_all()
        self.popover.popup()
        done.grab_focus()

    def on_at_start(self, check):
        self.window.settings["tips"] = check.get_active()

    def on_closed(self, popover):
        if popover is self.popover:
            self.popover = None
            self.index = None
            self.window.save()
        GLib.idle_add(lambda: popover.destroy() and False)

    def close(self):
        if self.popover:
            self.popover.popdown()
