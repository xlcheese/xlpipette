# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The sliders, drawn as GIMP draws them: each track shows the colors it would give, with a small
pointer under it, and a number box beside it.

The sliders come in groups: one of HSV, HSL or OKLCH (the model switch above them chooses), then
RGB and Alpha. A group remembers its own numbers while it's being used, so dragging Saturation
down to 0 and back up keeps the hue, and a number typed in stays as typed."""

import math

import cairo
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

import colors
from i18n import N_, _

TRACK_HEIGHT = 16
POINTER = 6         # the pointer's height under the track
INSET = 5           # room at each end of the track for the pointer
SAMPLES = 32        # points along a track where its color is worked out


class Channel:
    """One slider: its letter, its name, its range and how its number is shown."""

    def __init__(self, letter, name, top, step, places=0, unit="", scale=1.0, wraps=False):
        self.letter, self.name = letter, name
        self.top = top          # the range is 0 to top, in the number box's units
        self.step = step        # one arrow-key step; Shift: ten
        self.places = places    # decimals in the number box
        self.unit = unit
        self.scale = scale      # the number box shows value × scale (OKLCH lightness as a percentage)
        self.wraps = wraps      # a hue goes round: past 360 is 0 again

    def text(self, value):
        shown = value * self.scale
        text = f"{shown:.{self.places}f}"
        if self.places:
            text = text.rstrip("0").rstrip(".")
        return text

    def read(self, text):
        """The value of what was typed in the number box, or None."""
        text = text.strip().rstrip("%°").strip().replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            return None
        if not math.isfinite(number):
            return None
        return number / self.scale


# Each group: its channels, how to read them from the color, how to set the color from them, and how
# to work out the color at a point along each track (the other channels held where they are)
GROUPS = {
    "hsv": (Channel("H", N_("Hue"), 360, 1, unit="°", wraps=True),
            Channel("S", N_("Saturation"), 100, 1, unit="%"),
            Channel("V", N_("Value"), 100, 1, unit="%")),
    "hsl": (Channel("H", N_("Hue"), 360, 1, unit="°", wraps=True),
            Channel("S", N_("Saturation"), 100, 1, unit="%"),
            Channel("L", N_("Lightness"), 100, 1, unit="%")),
    "oklch": (Channel("L", N_("Lightness"), 1, 0.01, places=2, unit="%", scale=100),
              Channel("C", N_("Chroma"), colors.CHROMA_MAX, 0.002, places=3),
              Channel("H", N_("Hue"), 360, 1, places=1, unit="°", wraps=True)),
    "rgb": (Channel("R", N_("Red"), 255, 1),
            Channel("G", N_("Green"), 255, 1),
            Channel("B", N_("Blue"), 255, 1)),
    "alpha": (Channel("A", N_("Alpha"), 100, 1, unit="%"),),
}
MODELS = ("hsv", "hsl", "oklch")    # the groups the model switch chooses between


def read_group(group, state):
    if group == "hsv":
        return [state.h, state.s, state.v]
    if group == "hsl":
        return list(state.hsl)
    if group == "oklch":
        return list(state.oklch)
    if group == "rgb":
        return list(state.rgb)
    return [state.alpha * 100]


def write_group(group, state, values, source):
    if group == "hsv":
        state.set_hsv(*values, source=source)
    elif group == "hsl":
        state.set_hsl(*values, source=source)
    elif group == "oklch":
        state.set_oklch(*values, source=source)
    elif group == "rgb":
        state.set_rgb(values, source=source)
    else:
        state.set_alpha(values[0] / 100, source=source)


def color_at(group, values, index, value):
    """The RGB color with one channel moved to value."""
    values = list(values)
    values[index] = value
    if group == "hsv":
        return colors.hsv_to_rgb(*values)
    if group == "hsl":
        return colors.hsl_to_rgb(*values)
    if group == "oklch":
        return colors.oklch_to_rgb(*values)
    return values


class Track(Gtk.DrawingArea):
    """A slider's track and pointer: dragged, scrolled, or moved with the arrow keys."""

    def __init__(self, row):
        super().__init__(can_focus=True, hexpand=True)
        self.row = row
        self.set_size_request(120, TRACK_HEIGHT + POINTER + 2)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK)
        self.get_accessible().set_name(_(row.channel.name))
        self.dragging = False
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", lambda _w, e: setattr(self, "dragging", False) or False)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("scroll-event", self.on_scroll)
        self.connect("key-press-event", self.on_key)

    def on_draw(self, _widget, cr):
        width = self.get_allocated_width()
        cr.translate(INSET, 0)
        width -= 2 * INSET
        inner = width - 2
        row = self.row
        if row.group == "alpha":
            cr.save()
            cr.rectangle(1, 1, inner, TRACK_HEIGHT)
            cr.clip()
            size = TRACK_HEIGHT // 2
            cr.set_source_rgb(1, 1, 1)
            cr.paint()
            cr.set_source_rgb(0.8, 0.8, 0.8)
            for col in range(inner // size + 2):
                for line in range(2):
                    if (col + line) % 2:
                        cr.rectangle(1 + col * size, 1 + line * size, size, size)
            cr.fill()
            rgb = row.owner.state.rgb
            pattern = cairo.LinearGradient(1, 0, 1 + inner, 0)
            pattern.add_color_stop_rgba(0, rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 0)
            pattern.add_color_stop_rgba(1, rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 1)
            cr.set_source(pattern)
            cr.paint()
            cr.restore()
        else:
            pattern = cairo.LinearGradient(1, 0, 1 + inner, 0)
            values = row.owner.values
            for i in range(SAMPLES + 1):
                rgb = color_at(row.group, values, row.index, row.channel.top * i / SAMPLES)
                pattern.add_color_stop_rgb(i / SAMPLES, *(colors.clamp(c, 0, 255) / 255 for c in rgb))
            cr.set_source(pattern)
            cr.rectangle(1, 1, inner, TRACK_HEIGHT)
            cr.fill()
        cr.rectangle(0.5, 0.5, inner + 1, TRACK_HEIGHT + 1)
        cr.set_source_rgba(0, 0, 0, 0.3)
        cr.set_line_width(1)
        cr.stroke()
        # the pointer: a small triangle under the track, as in GIMP
        x = 1 + colors.clamp(row.value / row.channel.top, 0, 1) * (inner - 1) + 0.5
        top = TRACK_HEIGHT + 2
        cr.move_to(x, top)
        cr.line_to(x - POINTER * 0.8, top + POINTER)
        cr.line_to(x + POINTER * 0.8, top + POINTER)
        cr.close_path()
        fg = self.get_style_context().get_color(self.get_state_flags())
        cr.set_source_rgba(fg.red, fg.green, fg.blue, 1)
        cr.fill()
        if self.has_focus():
            Gtk.render_focus(self.get_style_context(), cr, 0, 0, width, TRACK_HEIGHT + 2)
        return True

    def value_at(self, x):
        x -= INSET
        inner = self.get_allocated_width() - 2 * INSET - 2
        return colors.clamp((x - 1) / max(1, inner - 1), 0, 1) * self.row.channel.top

    def on_press(self, _widget, event):
        if event.button != 1:
            return False
        self.grab_focus()
        self.dragging = True
        self.row.set_value(self.value_at(event.x))
        return True

    def on_motion(self, _widget, event):
        if self.dragging and event.state & Gdk.ModifierType.BUTTON1_MASK:
            self.row.set_value(self.value_at(event.x))
            return True
        return False

    def on_scroll(self, _widget, event):
        direction = {Gdk.ScrollDirection.UP: 1, Gdk.ScrollDirection.RIGHT: 1,
                     Gdk.ScrollDirection.DOWN: -1, Gdk.ScrollDirection.LEFT: -1}.get(event.direction)
        if direction is None:
            ok, _dx, dy = event.get_scroll_deltas()
            if not ok or dy == 0:
                return False
            direction = -1 if dy > 0 else 1
        self.row.nudge(direction, event.state)
        return True

    def on_key(self, _widget, event):
        keys = {Gdk.KEY_Left: -1, Gdk.KEY_Down: -1, Gdk.KEY_KP_Left: -1, Gdk.KEY_KP_Down: -1,
                Gdk.KEY_Right: 1, Gdk.KEY_Up: 1, Gdk.KEY_KP_Right: 1, Gdk.KEY_KP_Up: 1}
        if event.keyval in keys:
            self.row.nudge(keys[event.keyval], event.state)
            return True
        if event.keyval in (Gdk.KEY_Home, Gdk.KEY_End):
            self.row.set_value(0 if event.keyval == Gdk.KEY_Home else self.row.channel.top)
            return True
        return False


class Stepper(Gtk.Box):
    """Up and down arrows beside a number box, as a spin box has: a click steps by one, Shift by ten, and
    held down they repeat."""

    def __init__(self, row):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        self.row = row
        self.repeat = None
        self.get_style_context().add_class("linked")
        name = _(row.channel.name)
        for icon, direction, tip in (("pan-up-symbolic", 1, _("%s up (Shift: ten steps)")),
                                     ("pan-down-symbolic", -1, _("%s down (Shift: ten steps)"))):
            button = Gtk.Button(tooltip_text=tip % name, focus_on_click=False, can_focus=False)
            image = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU)
            image.set_pixel_size(10)
            button.set_image(image)
            button.get_style_context().add_class("xl-spin")
            button.connect("pressed", self.on_pressed, direction)
            button.connect("released", lambda _b: self.stop())
            button.connect("leave-notify-event", lambda *_a: self.stop() or False)
            self.pack_start(button, False, False, 0)
        self.connect("destroy", lambda _w: self.stop())

    def on_pressed(self, _button, direction):
        found, state = Gtk.get_current_event_state()
        state = state if found else Gdk.ModifierType(0)
        self.row.read_entry()
        self.row.nudge(direction, state)

        def again():
            self.row.nudge(direction, state)
            return True
        self.stop()
        self.repeat = GLib.timeout_add(400, lambda: setattr(self, "repeat", GLib.timeout_add(60, again)) or False)

    def stop(self):
        if self.repeat:
            GLib.source_remove(self.repeat)
            self.repeat = None


class Row:
    """A slider's letter, track and number box with its arrows, in a grid row."""

    def __init__(self, owner, group, index, channel):
        self.owner, self.group, self.index, self.channel = owner, group, index, channel
        self.label = Gtk.Label(label=channel.letter, xalign=0.5, width_chars=2, tooltip_text=_(channel.name))
        self.track = Track(self)
        self.entry = Gtk.Entry(width_chars=6, max_width_chars=6, xalign=1, tooltip_text=_(channel.name))
        self.entry.get_style_context().add_class("xl-number")
        self.entry.get_accessible().set_name(_(channel.name))
        self.entry.connect("activate", lambda _e: self.read_entry())
        self.entry.connect("focus-out-event", lambda *_a: self.read_entry() and False)
        self.entry.connect("key-press-event", self.on_entry_key)
        self.entry.connect("scroll-event", self.track.on_scroll)
        self.stepper = Stepper(self)
        self.number = Gtk.Box(spacing=2)
        self.number.pack_start(self.entry, True, True, 0)
        self.number.pack_start(self.stepper, False, False, 0)
        self.unit = Gtk.Label(label=channel.unit, xalign=0, width_chars=1)
        self.unit.get_style_context().add_class("dim-label")

    @property
    def value(self):
        return self.owner.values[self.index]

    def attach(self, grid, line):
        grid.attach(self.label, 0, line, 1, 1)
        grid.attach(self.track, 1, line, 1, 1)
        grid.attach(self.number, 2, line, 1, 1)
        grid.attach(self.unit, 3, line, 1, 1)

    def widgets(self):
        return (self.label, self.track, self.number, self.unit)

    def show_value(self):
        text = self.channel.text(self.value)
        if self.entry.get_text() != text:
            self.entry.set_text(text)
        self.entry.get_style_context().remove_class("error")
        self.track.queue_draw()

    def set_value(self, value):
        if self.channel.wraps:
            value = value % self.channel.top if value != self.channel.top else value
        value = colors.clamp(value, 0, self.channel.top)
        self.owner.set_value(self.index, value)

    def nudge(self, direction, state):
        step = self.channel.step * (10 if state & Gdk.ModifierType.SHIFT_MASK else 1)
        value = self.value + direction * step
        if self.channel.wraps:
            value %= self.channel.top
        self.set_value(value)

    def read_entry(self):
        value = self.channel.read(self.entry.get_text())
        if value is None:
            self.entry.get_style_context().add_class("error")
            return False
        self.entry.get_style_context().remove_class("error")
        if abs(value - self.value) > 1e-9:
            self.set_value(value)
        self.entry.set_text(self.channel.text(self.value))
        return False

    def on_entry_key(self, _entry, event):
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_Down, Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            self.read_entry()
            big = event.keyval in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down)
            state = event.state | (Gdk.ModifierType.SHIFT_MASK if big else 0)
            self.nudge(1 if event.keyval in (Gdk.KEY_Up, Gdk.KEY_Page_Up) else -1, state)
            self.entry.set_text(self.channel.text(self.value))
            return True
        if event.keyval == Gdk.KEY_Escape and self.entry.get_text() != self.channel.text(self.value):
            self.entry.set_text(self.channel.text(self.value))
            self.entry.get_style_context().remove_class("error")
            return True
        return False


class Group:
    """A group's rows, and its numbers: read from the color when someone else changes it, kept as they
    are while this group changes it."""

    def __init__(self, state, group):
        self.state, self.group = state, group
        self.values = read_group(group, state)
        self.rows = [Row(self, group, i, channel) for i, channel in enumerate(GROUPS[group])]
        for row in self.rows:
            row.show_value()

    def set_value(self, index, value):
        self.values[index] = value
        write_group(self.group, self.state, list(self.values), self)
        for row in self.rows:
            row.show_value()

    def refresh(self, source):
        if source is not self:
            self.values = read_group(self.group, self.state)
            for row in self.rows:
                row.show_value()
        else:
            for row in self.rows:
                row.track.queue_draw()


class Sliders(Gtk.Grid):
    """The model's three sliders (HSV, HSL or OKLCH), RGB, and Alpha if wanted."""

    def __init__(self, state, alpha=True):
        super().__init__(column_spacing=6, row_spacing=2)
        self.state = state
        self.groups = {name: Group(state, name) for name in MODELS + ("rgb", "alpha")}
        self.model = "hsv"
        self.alpha = alpha
        self.build()
        state.connect(self.on_changed)

    def build(self):
        for child in self.get_children():
            self.remove(child)
        line = 0
        names = (self.model, "rgb") + (("alpha",) if self.alpha else ())
        for n, name in enumerate(names):
            if n:
                spacer = Gtk.Box(height_request=6)
                self.attach(spacer, 0, line, 4, 1)
                line += 1
            for row in self.groups[name].rows:
                row.attach(self, line)
                line += 1
        self.show_all()

    def set_model(self, model):
        if model != self.model:
            self.model = model
            self.groups[model].refresh(None)
            for row in self.groups[model].rows:
                row.show_value()
            self.build()

    def set_alpha_shown(self, shown):
        if shown != self.alpha:
            self.alpha = shown
            self.build()

    def on_changed(self, source):
        for name, group in self.groups.items():
            if name in (self.model, "rgb", "alpha"):
                group.refresh(source)
            elif source is not group:
                group.values = read_group(name, self.state)
