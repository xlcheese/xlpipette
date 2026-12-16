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
one, and the Menu key or Shift+F10 opens its menu, as a right-click does. A color can be dragged out of
a grid, and dropped into one that can change (see dnd.py)."""

import math

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

import colors
import dnd
import names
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
    on_menu(index, event): a right-click (event may be None, from the keyboard).
    on_drop(index, color, moved_from): a color was dropped on a slot, from another app or another grid
    (moved_from is None), or from a slot of this grid (moved_from is that slot's index).

    fit_rows: the grid keeps the size of that many rows of cells, and when more colors than that are
    shown, the cells get smaller and the rows longer, so that all of them fit (down to MIN_CELL).

    rows (set_colors): a palette laid out in rows of its own, such as one tone ramp per hue: the length
    of each. Each row starts on a line of its own, and the cells are sized so that the longest fits."""

    MIN_CELL = 6

    def __init__(self, columns, cell=34, gap=4, name="", on_use=None, on_empty=None, on_menu=None, blanks=False,
                 on_drop=None, fit_rows=None):
        super().__init__(can_focus=True, has_tooltip=True, halign=Gtk.Align.START)
        self.columns, self.cell, self.gap = columns, cell, gap
        self.fit_rows = fit_rows
        self.layout = (columns, cell, cell, gap)   # as laid out: columns, cell width and height, gap
        self.on_use, self.on_empty, self.on_menu, self.on_drop = on_use, on_empty, on_menu, on_drop
        self.colors = []
        self.rows = None        # the length of each row, when the colors come in rows
        self.places = None      # then each shown cell's (row, column)
        self.editable = False
        self.blanks = blanks    # empty slots shown, without a "+", where they can't be filled (Recent)
        self.current = None     # the window's color: a ring marks the cells that have it
        self.hover = None
        self.pressed = None
        self.drop_index = None  # the slot a dragged color is over
        self.focus_index = 0
        self.get_accessible().set_name(name)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("leave-notify-event", self.on_leave)
        self.connect("query-tooltip", self.on_tooltip)
        self.connect("key-press-event", self.on_key)
        self.connect("popup-menu", lambda _w: self.open_menu(self.focus_index, None) or True)
        self.resize()
        self.dnd = dnd.Source(self, self.color_at)
        if on_drop:
            dnd.Target(self, self.dropped, self.can_drop, self.drop_hover)

    # --- drag and drop

    def color_at(self, x, y):
        index = self.index_at(x, y)
        if index is None or self.colors[index] is None:
            return None
        return rgb_of_hex(self.colors[index]), 1.0, index

    def moved_from(self, source):
        """The slot a color is being dragged from, if it's this grid's."""
        return source.dragged[2] if source is self.dnd and source.dragged else None

    def can_drop(self, x, y, source):
        index = self.index_at(x, y)
        return self.editable and index is not None and index != self.moved_from(source)

    def drop_hover(self, x, y):
        index = None if x is None else self.index_at(x, y)
        if index != self.drop_index:
            self.drop_index = index
            self.queue_draw()

    def dropped(self, parsed, x, y, source):
        index = self.index_at(x, y)
        self.drop_hover(None, None)
        if not self.editable or index is None:
            return False
        self.on_drop(index, dnd.hex_of(parsed), self.moved_from(source))
        return True

    def set_colors(self, colors_, editable=None, rows=None):
        self.colors = list(colors_)
        if editable is not None:
            self.editable = editable
        self.rows = rows if rows and sum(rows) == len(self.shown()) else None
        self.places = [(row, column) for row, length in enumerate(self.rows) for column in range(length)] \
            if self.rows else None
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
        if self.rows:
            self.layout = self.fit_grid(max(self.rows), len(self.rows))
            rows = len(self.rows)
        else:
            self.layout = self.fit(count)
            rows = -(-count // self.layout[0])
        columns, width, height, gap = self.layout
        self.set_size_request(round(columns * width + (columns - 1) * gap) + 2,
                              round(rows * height + (rows - 1) * gap) + 2)

    def fit(self, count):
        """(columns, cell width, cell height, gap) for count cells."""
        if not self.fit_rows or count <= self.columns * self.fit_rows:
            return self.columns, self.cell, self.cell, self.gap
        box_w = self.columns * self.cell + (self.columns - 1) * self.gap
        box_h = self.fit_rows * self.cell + (self.fit_rows - 1) * self.gap
        for size in range(self.cell - 1, self.MIN_CELL - 1, -1):
            gap = max(1, round(self.gap * size / self.cell))
            columns = (box_w + gap) // (size + gap)
            rows = -(-count // columns)
            if rows * (size + gap) - gap <= box_h:
                # the biggest square cells that fit, then stretched a little to fill the box
                return (columns, (box_w - (columns - 1) * gap) / columns,
                        (box_h - (rows - 1) * gap) / rows, gap)
        gap = 1
        columns = (box_w + gap) // (self.MIN_CELL + gap)
        return columns, (box_w - (columns - 1) * gap) / columns, self.MIN_CELL, gap   # too many: it scrolls

    def fit_grid(self, columns, rows):
        """(columns, cell width, cell height, gap) for rows of their own: as they are if they fit in the
        box, else stretched or squeezed to fill its width and fit its height."""
        if not self.fit_rows or (columns <= self.columns and rows <= self.fit_rows):
            return columns, self.cell, self.cell, self.gap
        box_w = self.columns * self.cell + (self.columns - 1) * self.gap
        box_h = self.fit_rows * self.cell + (self.fit_rows - 1) * self.gap
        gap = max(1, round(self.gap / 2))
        width = (box_w - (columns - 1) * gap) / columns
        height = min(self.cell, max(self.MIN_CELL, (box_h - (rows - 1) * gap) / rows))
        return columns, width, height, gap

    def place(self, position):
        """(row, column) of the position-th cell shown."""
        return self.places[position] if self.places else divmod(position, self.layout[0])

    def position_at(self, row, column):
        """The cell at (row, column), or the last one in that row if it's shorter; None off the grid."""
        if self.places:
            if not 0 <= row < len(self.rows):
                return None
            return sum(self.rows[:row]) + min(column, self.rows[row] - 1)
        position = row * self.layout[0] + column
        return position if row >= 0 and position < len(self.shown()) else None

    def cell_rect(self, position):
        columns, width, height, gap = self.layout
        row, col = self.place(position)
        if width == int(width) and height == int(height):
            return (1 + col * (width + gap), 1 + row * (height + gap), width, height)
        x, y = round(1 + col * (width + gap)), round(1 + row * (height + gap))
        return (x, y, round(1 + (col + 1) * (width + gap) - gap) - x, round(1 + (row + 1) * (height + gap) - gap) - y)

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
        small = min(self.layout[1], self.layout[2])
        radius = min(4, small / 4)
        for position, index in enumerate(self.shown()):
            x, y, w, h = self.cell_rect(position)
            color = self.colors[index]
            if color is None and not self.editable:
                rounded(cr, x + 0.5, y + 0.5, w - 1, h - 1, radius)
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.15)
                cr.set_line_width(1)
                cr.set_dash([3, 2])
                cr.stroke()
                cr.set_dash([])
            elif color is None:
                rounded(cr, x + 0.5, y + 0.5, w - 1, h - 1, radius)
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.35 if index == self.hover else 0.2)
                cr.set_line_width(1)
                cr.set_dash([3, 2])
                cr.stroke()
                cr.set_dash([])
                cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.55 if index == self.hover else 0.35)
                cr.set_line_width(1.5)
                cx, cy, arm = x + w / 2, y + h / 2, min(5, small / 4)
                cr.move_to(cx - arm, cy)
                cr.line_to(cx + arm, cy)
                cr.move_to(cx, cy - arm)
                cr.line_to(cx, cy + arm)
                cr.stroke()
            else:
                rgb = rgb_of_hex(color)
                rounded(cr, x, y, w, h, radius)
                cr.set_source_rgb(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)
                cr.fill()
                rounded(cr, x + 0.5, y + 0.5, w - 1, h - 1, radius)
                cr.set_source_rgba(0, 0, 0, 0.18)
                cr.set_line_width(1)
                cr.stroke()
                if index == self.hover and small >= 10:
                    rounded(cr, x + 1.5, y + 1.5, w - 3, h - 3, min(3, radius))
                    cr.set_source_rgba(1, 1, 1, 0.6)
                    cr.stroke()
                if self.current and color.lower() == self.current.lower():
                    ink = (0, 0, 0) if sum(c * k for c, k in zip(rgb, (0.299, 0.587, 0.114))) > 140 else (1, 1, 1)
                    cr.arc(x + w / 2, y + h / 2, min(4, small / 4), 0, 2 * math.pi)
                    cr.set_source_rgb(*ink)
                    cr.fill()
            if index == self.drop_index:
                found, accent = style.lookup_color("theme_selected_bg_color")
                rounded(cr, x - 1, y - 1, w + 2, h + 2, radius + 1)
                cr.set_source_rgb(*((accent.red, accent.green, accent.blue) if found else (0.2, 0.4, 0.8)))
                cr.set_line_width(3)
                cr.stroke()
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
            self.pressed = index    # used when the button comes up, unless the color was dragged away
            return True
        return False

    def on_release(self, _widget, event):
        if event.button != 1 or self.pressed is None:
            return False
        index, self.pressed = self.pressed, None
        if self.index_at(event.x, event.y) == index:
            self.activate_cell(index)
        return True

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
            tooltip.set_text(_("Empty: click to keep the current color here, or drop a color on it"))
        else:
            name, exact = names.describe(rgb_of_hex(color))
            tooltip.set_text(f"{color.upper()}  {name}" if exact else color.upper())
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
        if event.keyval in (Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Up, Gdk.KEY_Down):
            row, column = self.place(position)
            if event.keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
                target = position + (1 if event.keyval == Gdk.KEY_Right else -1)
            else:
                target = self.position_at(row + (1 if event.keyval == Gdk.KEY_Down else -1), column)
            if target is None or not 0 <= target < len(shown):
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
    goes back to it. A "!" in the corner when the OKLCH color asked for is past the screen's limit.
    Either color can be dragged out; on_drop(parsed, source), if given, takes a color dropped on it
    (source: the dnd.Source it came from in this window, or None from another app)."""

    def __init__(self, state, on_back, on_drop=None):
        super().__init__(has_tooltip=True, hexpand=True)
        self.state = state
        self.on_back = on_back
        self.previous = state.rgb_bytes
        self.previous_alpha = state.alpha
        self.set_size_request(-1, 34)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
        self.pressed = False
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("query-tooltip", self.on_tooltip)
        state.connect(lambda _source: self.queue_draw())
        self.dnd = dnd.Source(self, self.color_at)
        if on_drop:
            dnd.Target(self, lambda parsed, _x, _y, source: on_drop(parsed, source) or True)

    def color_at(self, x, _y):
        if x >= self.halves()[1][0]:
            return self.previous, self.previous_alpha, "previous"
        return self.state.rgb, self.state.alpha, "current"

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
        # going back waits for the button to come up: the previous color may be dragged instead
        self.pressed = (event.button == 1 and event.type == Gdk.EventType.BUTTON_PRESS
                        and event.x >= self.halves()[1][0])
        return self.pressed

    def on_release(self, _widget, event):
        if event.button == 1 and self.pressed:
            self.pressed = False
            if event.x >= self.halves()[1][0]:
                self.on_back()
            return True
        return False

    def on_tooltip(self, _widget, x, y, _keyboard, tooltip):
        (x1, _y1, _w1, _h1) = self.halves()[1]
        if x >= x1:
            previous = colors.hex_of(self.previous).upper()
            tooltip.set_text(_("Previous color, %s: click to go back, or drag it") % previous)
        elif self.state.out_of_gamut and x < 24:
            tooltip.set_text(_("Outside sRGB: shown as the nearest color"))
        else:
            tooltip.set_text(_("Current color, %s: drag it to keep it, or drop a color here") % self.state.hex.upper())
        return True


MARK_WEIGHT = 2.4       # how much wider a color a search picked out is drawn


def sample(colors_, most, marked=()):
    """At most `most` of a palette's colors, spread evenly over it, and every marked one."""
    colors_ = [c for c in colors_ if c]
    if len(colors_) <= most:
        return colors_
    keep = {round(i * (len(colors_) - 1) / (most - 1)) for i in range(most)}
    keep |= {i for i, c in enumerate(colors_) if c in marked}
    return [colors_[i] for i in sorted(keep)]


class MiniStrip(Gtk.DrawingArea):
    """A small picture of a palette, for a list of them: its colors side by side, the marked ones wider."""

    def __init__(self, width, height, most=12):
        super().__init__()
        self.most = most
        self.colors, self.marked = [], set()
        self.set_size_request(width, height)
        self.set_valign(Gtk.Align.CENTER)
        self.connect("draw", self.on_draw)

    def set_colors(self, colors_, marked=()):
        self.marked = set(marked)
        self.colors = sample(colors_, self.most, self.marked)
        self.queue_draw()

    def on_draw(self, _widget, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        weights = [MARK_WEIGHT if c in self.marked else 1.0 for c in self.colors]
        total = sum(weights) or 1
        cr.save()
        rounded(cr, 0, 0, width, height, 3)
        cr.clip()
        x = 0
        for color, weight in zip(self.colors, weights):
            w = width * weight / total
            cr.rectangle(x, 0, w + 0.6, height)
            cr.set_source_rgb(*(c / 255 for c in rgb_of_hex(color)))
            cr.fill()
            x += w
        cr.restore()
        rounded(cr, 0.5, 0.5, width - 1, height - 1, 3)
        cr.set_source_rgba(0, 0, 0, 0.15)
        cr.set_line_width(1)
        cr.stroke()
        return True
