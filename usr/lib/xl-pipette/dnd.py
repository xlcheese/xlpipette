# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Drag and drop of colors, inside the window and with other apps.

A color travels two ways at once: as "application/x-color" (four 16-bit numbers, red, green, blue and
alpha: what GTK's color buttons, GIMP and Inkscape send and take), and as text, the color's value in the
window's chosen format, for a text editor or a terminal. A drop takes either; text is read as the value
box reads it, so "#3465a4", "rgb(52 101 164)", "oklch(…)" and "steel blue" all work.

Source makes a widget something to drag a color from; Target makes it somewhere to drop one. Both work
on X11 and Wayland: GTK does the talking with the desktop."""

import struct

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

import colors
import paths

X_COLOR = "application/x-color"
COLOR, TEXT = 1, 2
LONGEST = 200       # a dropped text longer than this isn't a color


def pack_x_color(rgb, alpha=1.0):
    """application/x-color: red, green, blue and alpha, each 0 to 65535, in the machine's byte order."""
    return struct.pack("=4H", *(round(colors.clamp(c, 0, 255) * 257) for c in rgb),
                       round(colors.clamp(alpha, 0, 1) * 65535))


def unpack_x_color(data):
    """The parsed color, {"rgb", "alpha"}, from application/x-color, or None."""
    if data is None or len(data) < 8:
        return None
    red, green, blue, alpha = struct.unpack("=4H", bytes(data[:8]))
    return {"rgb": (red / 257, green / 257, blue / 257), "alpha": round(alpha / 65535, 3)}


def parse_text(text):
    """A dropped text, read as the value box reads it; None if it isn't a color."""
    text = (text or "").strip().strip("\0").strip()
    if not text or len(text) > LONGEST:
        return None
    return colors.parse(text.splitlines()[0])


def hex_of(parsed):
    """"#rrggbb" of a parsed color, for a palette slot."""
    return colors.hex_of(parsed["rgb"]).lower()


# The text a dragged color carries: the window sets this to write it in its chosen format
text_of = colors.hex_of


def targets():
    """What a color is offered as, and what a drop takes: the exact color first, then text."""
    target_list = Gtk.TargetList.new([Gtk.TargetEntry.new(X_COLOR, 0, COLOR)])
    target_list.add_text_targets(TEXT)
    return target_list


def ctrl_held():
    """Whether Ctrl is down (on a Mac, ⌥ Option, as in the Finder): dropping with it copies a color
    instead of moving it."""
    keymap = Gdk.Keymap.get_for_display(Gdk.Display.get_default())
    held = Gdk.ModifierType.MOD1_MASK if paths.MAC else Gdk.ModifierType.CONTROL_MASK
    return bool(keymap.get_modifier_state() & held)


def icon(rgb, alpha=1.0, size=32):
    """The swatch that follows the pointer."""
    import cairo
    import swatches
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surface)
    swatches.rounded(cr, 0, 0, size, size, 6)
    cr.clip()
    swatches.checkerboard(cr, 0, 0, size, size, 4)
    cr.reset_clip()
    swatches.rounded(cr, 0.5, 0.5, size - 1, size - 1, 6)
    cr.set_source_rgba(*(c / 255 for c in rgb), alpha)
    cr.fill_preserve()
    cr.set_source_rgba(0, 0, 0, 0.4)
    cr.set_line_width(1)
    cr.stroke()
    surface.set_device_offset(-size / 2, -size / 2)
    return surface


class Source:
    """Lets a color be dragged out of a widget. color_at(x, y) gives what's under the pointer:
    (rgb, alpha, detail) or None, where detail is anything a drop in the same app may want to know
    (a grid gives the slot's index). The drag starts once the pointer has moved a little with the
    button down, so a click is still a click."""

    def __init__(self, widget, color_at):
        self.widget, self.color_at = widget, color_at
        self.dragged = None         # (rgb, alpha, detail) while a drag is on
        self.press = None
        widget.dnd_source = self    # so a drop in this window knows where the color came from
        widget.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                          | Gdk.EventMask.BUTTON1_MOTION_MASK)
        # Before the widget's own handlers, which may stop the press from going further
        self.gesture = Gtk.GestureDrag.new(widget)
        self.gesture.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.gesture.set_button(Gdk.BUTTON_PRIMARY)
        self.gesture.connect("drag-begin", self.on_press)
        self.gesture.connect("drag-update", self.on_move)
        widget.connect("drag-begin", self.on_drag_begin)
        widget.connect("drag-data-get", self.on_data_get)
        widget.connect("drag-end", self.on_drag_end)

    def on_press(self, _gesture, x, y):
        self.press = (x, y, self.color_at(x, y))

    def on_move(self, gesture, dx, dy):
        if self.press is None or self.press[2] is None or self.dragged is not None:
            return
        x, y, color = self.press
        if not self.widget.drag_check_threshold(int(x), int(y), int(x + dx), int(y + dy)):
            return
        self.press = None
        self.dragged = color
        event = gesture.get_last_event(gesture.get_current_sequence())
        gesture.set_state(Gtk.EventSequenceState.DENIED)
        self.widget.drag_begin_with_coordinates(targets(), Gdk.DragAction.COPY | Gdk.DragAction.MOVE,
                                                Gdk.BUTTON_PRIMARY, event, int(x), int(y))

    def on_drag_begin(self, _widget, context):
        if self.dragged:
            Gtk.drag_set_icon_surface(context, icon(self.dragged[0], self.dragged[1]))

    def on_data_get(self, _widget, _context, data, info, _time):
        if not self.dragged:
            return
        rgb, alpha, _detail = self.dragged
        if info == COLOR:
            data.set(Gdk.Atom.intern(X_COLOR, False), 16, pack_x_color(rgb, alpha))
        else:
            data.set_text(text_of(rgb, alpha), -1)

    def on_drag_end(self, _widget, _context):
        self.dragged = None


def offered(widget, context):
    """The kind of data a drag offers that the widget takes, or None."""
    target = widget.drag_dest_find_target(context, None)
    if target is None or target.name() == "NONE":
        return None
    return target


class Target:
    """Lets a color be dropped on a widget. on_drop(parsed, x, y, source) is called with the color, where
    it fell, and the Source it came from if it came from this window (else None); it returns whether it
    took the color. accepts(x, y, source), if given, says whether a drop there would be taken; on_hover(x,
    y) is told where the pointer is while a color is over the widget, and (None, None) when it leaves."""

    def __init__(self, widget, on_drop, accepts=None, on_hover=None):
        self.widget, self.on_drop = widget, on_drop
        self.accepts, self.on_hover = accepts, on_hover
        self.place = None
        widget.drag_dest_set(0, [], Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        widget.drag_dest_set_target_list(targets())
        widget.connect("drag-motion", self.on_motion)
        widget.connect("drag-leave", self.on_leave)
        widget.connect("drag-drop", self.on_drop_signal)
        widget.connect("drag-data-received", self.on_data)

    @staticmethod
    def source_of(context):
        widget = Gtk.drag_get_source_widget(context)
        return getattr(widget, "dnd_source", None) if widget else None

    def on_motion(self, widget, context, x, y, time):
        if not offered(widget, context):
            return False        # not a color (a palette dragged by its handle, say): for the widget around it
        if self.accepts and not self.accepts(x, y, self.source_of(context)):
            Gdk.drag_status(context, 0, time)
            if self.on_hover:
                self.on_hover(None, None)
            return True
        action = context.get_suggested_action() or Gdk.DragAction.COPY
        Gdk.drag_status(context, action, time)
        if self.on_hover:
            self.on_hover(x, y)
        elif not self.place:
            widget.drag_highlight()
        self.place = (x, y)
        return True

    def on_leave(self, widget, _context, _time):
        if self.on_hover:
            self.on_hover(None, None)
        elif self.place:
            widget.drag_unhighlight()
        self.place = None
        return False

    def on_drop_signal(self, widget, context, x, y, time):
        target = offered(widget, context)
        if not target:
            return False
        widget.drag_get_data(context, target, time)
        return True

    def on_data(self, _widget, context, x, y, data, info, time):
        parsed = None
        if info == COLOR:
            parsed = unpack_x_color(data.get_data())
        elif info == TEXT:
            parsed = parse_text(data.get_text())
        took = bool(parsed) and bool(self.on_drop(parsed, x, y, self.source_of(context)))
        Gtk.drag_finish(context, took, False, time)
