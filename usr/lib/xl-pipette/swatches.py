# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Swatches: the grids of colors (a palette, the Pantry, Recent), and the big swatch that shows the
current color beside the previous one.

A grid is drawn in one widget, not a button per color: a palette can have hundreds of colors. It
takes the keyboard like a set of buttons: the arrow keys move between colors, Enter or Space uses
one, and the Menu key or Shift+F10 opens its menu, as a right-click does."""

import math

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

import colors
from i18n import _


def rounded(cr, x, y, width, height, radius):
    radius = min(radius, width / 2, height / 2)
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
    cr.close_path()


def checkerboard(cr, x, y, width, height, size=5):
    cr.save()
    cr.rectangle(x, y, width, height)
    cr.clip()
    cr.set_source_rgb(1, 1, 1)
    cr.paint()
    cr.set_source_rgb(0.8, 0.8, 0.8)
    for row in range(int(height // size) + 1):
        for col in range(int(width // size) + 1):
            if (row + col) % 2:
                cr.rectangle(x + col * size, y + row * size, size, size)
    cr.fill()
    cr.restore()


def rgb_of_hex(text):
    parsed = colors.parse(text)
    return parsed["rgb"] if parsed else (0, 0, 0)


class SwatchGrid(Gtk.DrawingArea):
    """Colors in a grid of cells. Each color is "#rrggbb", or None for an empty slot: shown as a "+"
    where the colors can be changed, and left out where they can't.

    on_use(index, color): a color was clicked. on_empty(index): an empty slot was clicked.
    on_menu(index, event): a right-click (event may be None, from the keyboard)."""

    def __init__(self, columns, cell=34, gap=4, name="", on_use=None, on_empty=None, on_menu=None, blanks=False):
        super().__init__(can_focus=True, has_tooltip=True, halign=Gtk.Align.START)
        self.columns, self.cell, self.gap = columns, cell, gap
        self.on_use, self.on_empty, self.on_menu = on_use, on_empty, on_menu
        self.colors = []
        self.editable = False
        self.blanks = blanks    # empty slots shown, without a "+", where they can't be filled (Recent)
        self.current = None     # the window's color: a ring marks the cells that have it
        self.hover = None
        self.focus_index = 0
        self.get_accessible().set_name(name)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK
                        | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("leave-notify-event", self.on_leave)
        self.connect("query-tooltip", self.on_tooltip)
        self.connect("key-press-event", self.on_key)
        self.connect("popup-menu", lambda _w: self.open_menu(self.focus_index, None) or True)
        self.resize()

    def set_colors(self, colors_, editable=None):
        self.colors = list(colors_)
        if editable is not None:
            self.editable = editable
        self.focus_index = min(self.focus_index, max(0, len(self.shown()) - 1))
        self.resize()
        self.queue_draw()

    def set_current(self, color):
        if color != self.current:
            self.current = color
            self.queue_draw()

    def shown(self):
        """The indexes of the cells that are drawn."""
        return [i for i, c in enumerate(self.colors) if c is not None or self.editable or self.blanks]

    def resize(self):
        count = max(len(self.shown()), 1)
        rows = -(-count // self.columns)
        width = self.columns * self.cell + (self.columns - 1) * self.gap
        self.set_size_request(width + 2, rows * self.cell + (rows - 1) * self.gap + 2)

    def cell_rect(self, position):
        row, col = divmod(position, self.columns)
        return (1 + col * (self.cell + self.gap), 1 + row * (self.cell + self.gap), self.cell, self.cell)

    def index_at(self, x, y):
        shown = self.shown()
        for position, index in enumerate(shown):
            cx, cy, w, h = self.cell_rect(position)
            if cx <= x < cx + w and cy <= y < cy + h:
                return index
        return None

    def scroll_to(self, position):
        """In a scrolled palette, brings the cell with the focus into view."""
        scroller = getattr(self, "scroller", None)
        if scroller is None:
            return
        adjustment = scroller.get_vadjustment()
        _x, y, _w, h = self.cell_rect(position)
        top, page = adjustment.get_value(), adjustment.get_page_size()
        if y < top:
            adjustment.set_value(y - 1)
        elif y + h > top + page:
            adjustment.set_value(y + h + 1 - page)

    def on_draw(self, _widget, cr):
        style = self.get_style_context()
        fg = style.get_color(self.get_state_flags())
        for position, index in enumerate(self.shown()):
            x, y, w, h = self.cell_rect(position)
            color = self.colors[index]
            if color is None and not self.editable:
                rounded(cr, x + 0.5, y + 0.5, w - 1, h - 1, 4)
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.15)
                cr.set_line_width(1)
                cr.set_dash([3, 2])
                cr.stroke()
                cr.set_dash([])
            elif color is None:
                rounded(cr, x + 0.5, y + 0.5, w - 1, h - 1, 4)
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.35 if index == self.hover else 0.2)
                cr.set_line_width(1)
                cr.set_dash([3, 2])
                cr.stroke()
                cr.set_dash([])
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.55 if index == self.hover else 0.35)
                cr.set_line_width(1.5)
                cx, cy = x + w / 2, y + h / 2
                cr.move_to(cx - 5, cy)
                cr.line_to(cx + 5, cy)
                cr.move_to(cx, cy - 5)
                cr.line_to(cx, cy + 5)
                cr.stroke()
            else:
                rgb = rgb_of_hex(color)
                rounded(cr, x, y, w, h, 4)
                cr.set_source_rgb(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)
                cr.fill()
                rounded(cr, x + 0.5, y + 0.5, w - 1, h - 1, 4)
                cr.set_source_rgba(0, 0, 0, 0.18)
                cr.set_line_width(1)
                cr.stroke()
                if index == self.hover:
                    rounded(cr, x + 1.5, y + 1.5, w - 3, h - 3, 3)
                    cr.set_source_rgba(1, 1, 1, 0.6)
                    cr.stroke()
                if self.current and color.lower() == self.current.lower():
                    ink = (0, 0, 0) if sum(c * k for c, k in zip(rgb, (0.299, 0.587, 0.114))) > 140 else (1, 1, 1)
                    cr.arc(x + w / 2, y + h / 2, 4, 0, 2 * math.pi)
                    cr.set_source_rgb(*ink)
                    cr.fill()
            if self.has_focus() and index == self.focus_index:
                Gtk.render_focus(style, cr, x - 1, y - 1, w + 2, h + 2)
        return True

    def on_press(self, _widget, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return True
        index = self.index_at(event.x, event.y)
        if index is None:
            return False
        self.focus_index = index
        if event.button == 3 or event.triggers_context_menu():
            self.open_menu(index, event)
            return True
        if event.button == 1:
            self.activate_cell(index)
            return True
        return False

    def activate_cell(self, index):
        color = self.colors[index]
        if color is None:
            if self.on_empty and self.editable:
                self.on_empty(index)
        elif self.on_use:
            self.on_use(index, color)

    def open_menu(self, index, event):
        if self.on_menu and 0 <= index < len(self.colors):
            self.on_menu(index, event)

    def on_motion(self, _widget, event):
        index = self.index_at(event.x, event.y)
        if index != self.hover:
            self.hover = index
            self.queue_draw()
        return False

    def on_leave(self, _widget, _event):
        if self.hover is not None:
            self.hover = None
            self.queue_draw()
        return False

    def on_tooltip(self, _widget, x, y, keyboard, tooltip):
        index = self.focus_index if keyboard else self.index_at(x, y)
        if index is None or index >= len(self.colors):
            return False
        color = self.colors[index]
        if color is None:
            if not self.editable:
                return False
            tooltip.set_text(_("Empty: click to keep the current color here"))
        else:
            name = colors.name_of(color)
            tooltip.set_text(f"{color.upper()}  {name}" if name else color.upper())
        position = self.shown().index(index)
        x, y, w, h = self.cell_rect(position)
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = x, y, w, h
        tooltip.set_tip_area(rect)
        return True

    def on_key(self, _widget, event):
        shown = self.shown()
        if not shown:
            return False
        position = shown.index(self.focus_index) if self.focus_index in shown else 0
        moves = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -self.columns, Gdk.KEY_Down: self.columns}
        if event.keyval in moves:
            target = position + moves[event.keyval]
            if not 0 <= target < len(shown):
                return False    # off the edge: the focus moves on to the next widget
            self.focus_index = shown[target]
            self.queue_draw()
            self.scroll_to(target)
            self.trigger_tooltip_query()
            return True
        if event.keyval in (Gdk.KEY_Home, Gdk.KEY_End):
            self.focus_index = shown[0 if event.keyval == Gdk.KEY_Home else -1]
            self.queue_draw()
            self.scroll_to(0 if event.keyval == Gdk.KEY_Home else len(shown) - 1)
            return True
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            self.activate_cell(self.focus_index)
            return True
        return False


class CurrentSwatch(Gtk.DrawingArea):
    """The current color on the left and the previous one on the right; clicking the previous color
    goes back to it. A "!" in the corner when the OKLCH color asked for is past the screen's limit."""

    def __init__(self, state, on_back):
        super().__init__(has_tooltip=True, hexpand=True)
        self.state = state
        self.on_back = on_back
        self.previous = state.rgb_bytes
        self.previous_alpha = state.alpha
        self.set_size_request(-1, 34)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("query-tooltip", self.on_tooltip)
        state.connect(lambda _source: self.queue_draw())

    def set_previous(self, rgb, alpha=1.0):
        self.previous = colors.to_bytes(rgb)
        self.previous_alpha = alpha
        self.queue_draw()

    def halves(self):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        half = width // 2
        return (0, 0, half, height), (half, 0, width - half, height)

    def on_draw(self, _widget, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        cr.save()
        rounded(cr, 0, 0, width, height, 5)
        cr.clip()
        checkerboard(cr, 0, 0, width, height)
        (x0, y0, w0, h0), (x1, y1, w1, h1) = self.halves()
        rgb = self.state.rgb
        cr.rectangle(x0, y0, w0, h0)
        cr.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, self.state.alpha)
        cr.fill()
        old = self.previous
        cr.rectangle(x1, y1, w1, h1)
        cr.set_source_rgba(old[0] / 255, old[1] / 255, old[2] / 255, self.previous_alpha)
        cr.fill()
        cr.restore()
        rounded(cr, 0.5, 0.5, width - 1, height - 1, 5)
        cr.set_source_rgba(0, 0, 0, 0.25)
        cr.set_line_width(1)
        cr.stroke()
        if self.state.out_of_gamut:
            # the badge: a small amber circle with "!"
            cx, cy, r = 12, height / 2, 8
            cr.arc(cx, cy, r, 0, 2 * math.pi)
            cr.set_source_rgb(0.96, 0.74, 0.0)
            cr.fill_preserve()
            cr.set_source_rgba(0, 0, 0, 0.45)
            cr.set_line_width(1)
            cr.stroke()
            cr.set_source_rgb(0.1, 0.1, 0.1)
            cr.rectangle(cx - 1, cy - 5, 2, 6)
            cr.rectangle(cx - 1, cy + 3, 2, 2)
            cr.fill()
        return True

    def on_press(self, _widget, event):
        if event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
            (x1, _y1, _w1, _h1) = self.halves()[1]
            if event.x >= x1:
                self.on_back()
                return True
        return False

    def on_tooltip(self, _widget, x, y, _keyboard, tooltip):
        (x1, _y1, _w1, _h1) = self.halves()[1]
        if x >= x1:
            tooltip.set_text(_("Previous color, %s: click to go back") % colors.hex_of(self.previous).upper())
        elif self.state.out_of_gamut and x < 24:
            tooltip.set_text(_("Outside sRGB: shown as the nearest color"))
        else:
            tooltip.set_text(_("Current color, %s") % self.state.hex.upper())
        return True
