# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Contrast: the current color as text on a background color of your choice, with the contrast ratio
and whether it's enough for text, as WCAG 2 measures it (AA 4.5 : 1, AAA 7 : 1, large text 3 : 1)."""

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gtk, Pango, PangoCairo

import colors
import dnd
import swatches
from i18n import _

MARKS = (("AA", colors.AA, _("AA: enough contrast for text (4.5 : 1)")),
         ("AAA", colors.AAA, _("AAA: enough contrast for text, to the higher standard (7 : 1)")),
         (_("Large"), colors.LARGE, _("Large: enough contrast for large text and icons (3 : 1)")))


class Sample(Gtk.DrawingArea):
    """"Aa Text" in the current color, on the background color."""

    def __init__(self, panel):
        super().__init__(tooltip_text=_("The current color as text, on the background color. Drop a color "
                                        "here for a new background."))
        self.panel = panel
        self.set_size_request(108, 48)
        self.connect("draw", self.on_draw)

    def on_draw(self, _widget, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        back = self.panel.against
        swatches.rounded(cr, 0, 0, width, height, 5)
        cr.set_source_rgb(*(c / 255 for c in back))
        cr.fill_preserve()
        cr.set_source_rgba(0, 0, 0, 0.25)
        cr.set_line_width(1)
        cr.stroke()
        state = self.panel.state
        cr.set_source_rgba(*(c / 255 for c in state.rgb), state.alpha)
        big = self.layout(cr, "Aa", "Sans Bold 21")
        small = self.layout(cr, _("Text"), "Sans 10")
        bw, bh = big.get_pixel_size()
        sw, _sh = small.get_pixel_size()
        x = (width - bw - 6 - sw) / 2
        y = (height - bh) / 2
        baseline = y + big.get_baseline() / Pango.SCALE
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, big)
        cr.move_to(x + bw + 6, baseline - small.get_baseline() / Pango.SCALE)
        PangoCairo.show_layout(cr, small)
        return True

    @staticmethod
    def layout(cr, text, font):
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(Pango.FontDescription.from_string(font))
        layout.set_text(text, -1)
        return layout


class ColorChip(Gtk.DrawingArea):
    """A small swatch inside a button."""

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.set_size_request(28, 16)
        self.connect("draw", self.on_draw)

    def on_draw(self, _widget, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        swatches.rounded(cr, 0.5, 0.5, width - 1, height - 1, 3)
        cr.set_source_rgb(*(c / 255 for c in self.panel.against))
        cr.fill_preserve()
        cr.set_source_rgba(0, 0, 0, 0.35)
        cr.set_line_width(1)
        cr.stroke()
        return True


class ContrastPanel(Gtk.Box):
    """state: the current color; against: the background color, "#rrggbb"; on_against(hex) is called
    when it changes; previous() gives the previous color's (r, g, b); on_swap(hex) makes the background
    the current color."""

    def __init__(self, state, against, on_against, previous, on_swap):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.state = state
        self.against = colors.parse(against)["rgb"] if colors.parse(against) else (255, 255, 255)
        self.on_against = on_against
        self.previous = previous
        self.on_swap = on_swap

        top = Gtk.Box(spacing=6)
        title = Gtk.Label(label=_("Contrast"), xalign=0)
        title.get_style_context().add_class("xl-heading")
        title.set_tooltip_text(_("How well the current color reads on a background color, as WCAG 2 "
                                 "measures it: from 1 : 1 (no contrast) to 21 : 1 (black on white)"))
        top.pack_start(title, False, False, 0)
        self.swap_button = Gtk.Button(tooltip_text=_("Swap: the background becomes the current color"),
                                      relief=Gtk.ReliefStyle.NONE)
        self.swap_button.set_image(Gtk.Image.new_from_icon_name("xl-pipette-swap-symbolic", Gtk.IconSize.MENU))
        self.swap_button.set_focus_on_click(False)
        self.swap_button.connect("clicked", lambda _b: self.swap())
        top.pack_end(self.swap_button, False, False, 0)
        self.against_button = Gtk.Button()
        self.against_button.add(ColorChip(self))
        self.against_button.get_style_context().add_class("xl-chip")
        self.against_button.connect("clicked", lambda button: self.open_menu(button))
        # the background can be dragged out, and a color dropped on it or on the sample
        dnd.Source(self.against_button, lambda _x, _y: (self.against, 1.0, "background"))
        dnd.Target(self.against_button, self.dropped)
        top.pack_end(self.against_button, False, False, 0)
        background = Gtk.Label(label=_("Background"))
        background.get_style_context().add_class("dim-label")
        top.pack_end(background, False, False, 0)
        self.pack_start(top, False, False, 0)

        row = Gtk.Box(spacing=12)
        self.sample = Sample(self)
        dnd.Target(self.sample, self.dropped)
        row.pack_start(self.sample, False, False, 0)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
        self.ratio = Gtk.Label(xalign=0, selectable=False)
        self.ratio.get_style_context().add_class("xl-ratio")
        info.pack_start(self.ratio, False, False, 0)
        marks = Gtk.Box(spacing=4)
        self.marks = []
        for text, need, tip in MARKS:
            mark = Gtk.Label(tooltip_text=tip)
            mark.get_style_context().add_class("xl-mark")
            marks.pack_start(mark, False, False, 0)
            self.marks.append((mark, text, need))
        info.pack_start(marks, False, False, 0)
        row.pack_start(info, True, True, 0)
        self.pack_start(row, False, False, 0)

        state.connect(lambda _source: self.refresh())
        self.refresh()

    def text_color(self):
        """The current color as it shows on the background (a see-through color mixes with it)."""
        return colors.over(self.state.rgb, self.state.alpha, self.against)

    def ratio_now(self):
        return colors.contrast(self.text_color(), self.against)

    def refresh(self):
        ratio = self.ratio_now()
        self.ratio.set_text(colors.ratio_text(ratio))
        passed = []
        for mark, text, need in self.marks:
            ok = ratio >= need
            mark.set_text(("✓ " if ok else "✗ ") + text)
            style = mark.get_style_context()
            style.remove_class("xl-fail" if ok else "xl-pass")
            style.add_class("xl-pass" if ok else "xl-fail")
            if ok:
                passed.append(text)
        summary = (_("Contrast %s, enough for: %s") % (colors.ratio_text(ratio), ", ".join(passed)) if passed
                   else _("Contrast %s, not enough for text") % colors.ratio_text(ratio))
        self.ratio.get_accessible().set_name(summary)
        hex_ = colors.hex_of(self.against)
        self.against_button.set_tooltip_text(
            _("Background color, %s: click to change it, or drop a color on it") % hex_)
        self.against_button.get_accessible().set_name(_("Background color, %s") % hex_)
        self.sample.queue_draw()
        self.against_button.queue_draw()

    # --- the background color

    def set_against(self, rgb):
        self.against = tuple(colors.to_bytes(rgb))
        self.on_against(colors.hex_of(self.against).lower())
        self.refresh()

    def dropped(self, parsed, _x, _y, _source):
        self.set_against(colors.over(parsed["rgb"], parsed["alpha"], self.against))
        return True

    def swap(self):
        old = self.against
        self.set_against(colors.over(self.state.rgb, self.state.alpha, old))
        self.on_swap(colors.hex_of(old).lower())

    def open_menu(self, button):
        menu = Gtk.Menu()
        entries = [(_("Use the _current color"), lambda: self.set_against(self.state.rgb)),
                   (_("_White"), lambda: self.set_against((255, 255, 255))),
                   (_("_Black"), lambda: self.set_against((0, 0, 0))),
                   (_("The _previous color"), lambda: self.set_against(self.previous())),
                   None,
                   (_("_Swap with the current color"), self.swap)]
        for entry in entries:
            if entry is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            item = Gtk.MenuItem.new_with_mnemonic(entry[0])
            item.connect("activate", lambda _i, run=entry[1]: run())
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(button, None)
        menu.popup_at_widget(button, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)
