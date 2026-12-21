# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The color area: four ways to choose a color with the mouse, switched by the linked buttons
above it.

- Triangle: a hue ring with a saturation/value triangle inside, like MATE's color tool.
- Square: a hue bar, and a square of saturation (across) and value (up), like GTK's chooser.
- Spectrum: a brightness bar, and a square of hue (across) and saturation (up), like KDE's.
- OKLCH: a lightness bar, and a square of hue (across) and chroma (up). Colors the screen can't
  show are faded over a checkerboard; a click there keeps the chroma asked for, and the color
  shown is the strongest the screen has at that lightness and hue.

Each bar has a step button at each end (Shift: ten steps). The areas take the keyboard too:
the arrow keys move the marker, with Shift ten times as far."""

import math

import cairo
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

import colors
from i18n import _

_numpy = []


def numpy():
    """NumPy, or None without it (the OKLCH square is then drawn coarser, in plain Python). Loaded the first
    time the OKLCH square is drawn, not at start: loading it takes longer than opening the window."""
    if not _numpy:
        try:
            import numpy as module
        except ImportError:
            module = None
        _numpy.append(module)
    return _numpy[0]

AREA_SIZE = 300         # the color area is this many pixels square, like GTK's chooser
BAR_WIDTH = 20
BORDER = (0, 0, 0, 0.28)
HUE_STOPS = [(i / 6, colors.hsv_to_rgb(i * 60, 100, 100)) for i in range(7)]

VIEWS = ("triangle", "square", "spectrum", "oklch")


def set_rgb(cr, rgb, alpha=1.0):
    cr.set_source_rgba(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, alpha)


def gradient(x0, y0, x1, y1, stops):
    pattern = cairo.LinearGradient(x0, y0, x1, y1)
    for offset, rgb in stops:
        pattern.add_color_stop_rgb(offset, rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)
    return pattern


def marker_ink(rgb):
    """Black on light colors, white on dark ones."""
    return (0, 0, 0) if 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 140 else (255, 255, 255)


def draw_ring_marker(cr, x, y, rgb, radius=6):
    cr.arc(x, y, radius, 0, 2 * math.pi)
    cr.set_line_width(2.2)
    set_rgb(cr, marker_ink(rgb))
    cr.stroke()


def checkerboard(cr, width, height, size=6):
    cr.set_source_rgb(1, 1, 1)
    cr.paint()
    cr.set_source_rgb(0.85, 0.85, 0.85)
    for row in range(int(height // size) + 1):
        for col in range(int(width // size) + 1):
            if (row + col) % 2:
                cr.rectangle(col * size, row * size, size, size)
    cr.fill()


def step_size(event_or_state):
    """One step, or ten with Shift held."""
    state = event_or_state if isinstance(event_or_state, Gdk.ModifierType) else event_or_state.state
    return 10 if state & Gdk.ModifierType.SHIFT_MASK else 1


class Pad(Gtk.DrawingArea):
    """A square or bar that's dragged in: paint(cr, w, h) draws it, pick(fx, fy, starting)
    chooses from where the pointer is (0..1 across and down), and keys(dx, dy) moves the marker."""

    def __init__(self, paint, pick, keys, width=-1, height=-1, name=None):
        super().__init__(can_focus=True)
        self.paint, self.pick, self.keys = paint, pick, keys
        self.set_size_request(width, height)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        if name:
            self.get_accessible().set_name(name)
        self.dragging = False
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("key-press-event", self.on_key)

    def fractions(self, event):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        return (colors.clamp(event.x / max(1, width - 1), 0, 1), colors.clamp(event.y / max(1, height - 1), 0, 1))

    def on_draw(self, _widget, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        cr.save()
        self.paint(cr, width, height)
        cr.restore()
        if self.has_focus():
            Gtk.render_focus(self.get_style_context(), cr, 1, 1, width - 2, height - 2)
        return True

    def on_press(self, _widget, event):
        if event.button != 1:
            return False
        self.grab_focus()
        self.dragging = True
        self.pick(*self.fractions(event), True)
        return True

    def on_release(self, _widget, event):
        if event.button == 1:
            self.dragging = False
        return False

    def on_motion(self, _widget, event):
        if self.dragging and event.state & Gdk.ModifierType.BUTTON1_MASK:
            self.pick(*self.fractions(event), False)
            return True
        return False

    def on_key(self, _widget, event):
        moves = {Gdk.KEY_Left: (-1, 0), Gdk.KEY_Right: (1, 0), Gdk.KEY_Up: (0, -1), Gdk.KEY_Down: (0, 1),
                 Gdk.KEY_KP_Left: (-1, 0), Gdk.KEY_KP_Right: (1, 0), Gdk.KEY_KP_Up: (0, -1),
                 Gdk.KEY_KP_Down: (0, 1)}
        if event.keyval in moves:
            dx, dy = moves[event.keyval]
            n = step_size(event)
            self.keys(dx * n, dy * n)
            return True
        return False


class Bar(Gtk.Box):
    """A vertical bar with a step button at each end."""

    def __init__(self, paint, pick, step, name):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.step = step
        up = self.arrow_button("pan-up-symbolic", _("%s up (Shift: ten steps)") % name, -1)
        down = self.arrow_button("pan-down-symbolic", _("%s down (Shift: ten steps)") % name, 1)
        self.pad = Pad(paint, pick, lambda dx, dy: step(dy), width=BAR_WIDTH, name=name)
        self.pack_start(up, False, False, 0)
        self.pack_start(self.pad, True, True, 0)
        self.pack_start(down, False, False, 0)

    def arrow_button(self, icon, tip, direction):
        button = Gtk.Button(tooltip_text=tip, focus_on_click=False)
        button.set_image(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU))
        button.get_style_context().add_class("xl-step")
        # held down, it repeats, like a scrollbar's arrows
        button.connect("pressed", self.on_pressed, direction)
        button.connect("released", self.on_released)
        self.repeat = None
        return button

    def on_pressed(self, button, direction):
        state = Gtk.get_current_event_state()[1] if Gtk.get_current_event_state()[0] else Gdk.ModifierType(0)
        n = step_size(state)
        self.step(direction * n)

        def again():
            self.step(direction * n)
            self.repeat = GLib.timeout_add(60, lambda: (self.step(direction * n), True)[1])
            return False
        self.stop_repeat()
        self.repeat = GLib.timeout_add(400, again)

    def on_released(self, _button):
        self.stop_repeat()

    def stop_repeat(self):
        if self.repeat:
            GLib.source_remove(self.repeat)
            self.repeat = None

    def queue_draw(self):
        self.pad.queue_draw()


def bar_marker(cr, width, height, fraction):
    y = 0.5 + fraction * (height - 1)
    cr.rectangle(-0.5, y - 2.5, width + 1, 5)
    cr.set_source_rgb(1, 1, 1)
    cr.fill_preserve()
    cr.set_source_rgb(0.18, 0.2, 0.21)
    cr.set_line_width(1)
    cr.stroke()


def framed(cr, width, height):
    cr.rectangle(0.5, 0.5, width - 1, height - 1)
    cr.set_source_rgba(*BORDER)
    cr.set_line_width(1)
    cr.stroke()


class ColorArea(Gtk.Stack):
    """The four views in a stack; the window switches them with set_view()."""

    def __init__(self, state, on_view_changed=None):
        super().__init__(transition_type=Gtk.StackTransitionType.NONE)
        self.state = state
        self.set_size_request(AREA_SIZE, AREA_SIZE)
        self.oklch_cache = {}
        self.add_named(self.make_triangle(), "triangle")
        self.add_named(self.make_bar_and_square(self.square_bar_paint, self.square_bar_pick, self.square_bar_step,
                                                _("Hue"), self.square_paint, self.square_pick, self.square_keys,
                                                _("Saturation and value")), "square")
        self.add_named(self.make_bar_and_square(self.value_bar_paint, self.value_bar_pick, self.value_bar_step,
                                                _("Brightness"), self.spectrum_paint, self.spectrum_pick,
                                                self.spectrum_keys, _("Hue and saturation")), "spectrum")
        self.add_named(self.make_bar_and_square(self.light_bar_paint, self.light_bar_pick, self.light_bar_step,
                                                _("Lightness"), self.oklch_paint, self.oklch_pick, self.oklch_keys,
                                                _("Hue and chroma")), "oklch")
        for child in self.get_children():
            child.show_all()    # a stack only switches to children that are shown
        state.connect(lambda source: self.redraw())

    def set_view(self, view):
        self.set_visible_child_name(view)

    def redraw(self):
        child = self.get_visible_child()
        if child is not None:
            child.foreach(lambda w: w.queue_draw()) if isinstance(child, Gtk.Container) else child.queue_draw()

    def make_bar_and_square(self, bar_paint, bar_pick, bar_step, bar_name, paint, pick, keys, name):
        box = Gtk.Box(spacing=10)
        box.pack_start(Bar(bar_paint, bar_pick, bar_step, bar_name), False, False, 0)
        box.pack_start(Pad(paint, pick, keys, name=name), True, True, 0)
        return box

    # --- Triangle: a hue ring and a saturation/value triangle

    def make_triangle(self):
        self.ring_surface = None
        self.ring_drag = False
        return Pad(self.triangle_paint, self.triangle_pick, self.triangle_keys,
                   name=_("Hue ring and saturation/value triangle"))

    def triangle_geometry(self, width, height):
        size = min(width, height)
        cx, cy = width / 2, height / 2
        outer = size / 2 - 1
        inner = outer * 0.84
        return cx, cy, outer, inner, inner - 3

    def triangle_corners(self, cx, cy, radius):
        def at(angle):
            return (cx + radius * math.cos(math.radians(angle)), cy - radius * math.sin(math.radians(angle)))
        h = self.state.h
        return at(h), at(h + 120), at(h + 240)     # the pure hue, white, black

    def ring(self, width, height, outer, inner):
        key = (width, height)
        if self.ring_surface is None or self.ring_surface[0] != key:
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
            cr = cairo.Context(surface)
            cx, cy = width / 2, height / 2
            steps = 720
            for i in range(steps):
                a0, a1 = i / steps * 2 * math.pi, (i + 1.6) / steps * 2 * math.pi
                set_rgb(cr, colors.hsv_to_rgb(i / steps * 360, 100, 100))
                # hue goes counterclockwise from red on the right, as in GTK's and MATE's wheels
                cr.arc_negative(cx, cy, outer, -a0, -a1)
                cr.arc(cx, cy, inner, -a1, -a0)
                cr.close_path()
                cr.fill()
            self.ring_surface = (key, surface)
        return self.ring_surface[1]

    def triangle_paint(self, cr, width, height):
        cx, cy, outer, inner, radius = self.triangle_geometry(width, height)
        cr.set_source_surface(self.ring(width, height, outer, inner), 0, 0)
        cr.paint()
        hue_rgb = colors.hsv_to_rgb(self.state.h, 100, 100)
        corners = self.triangle_corners(cx, cy, radius)
        # Each point of the triangle is hue × s·v + white × (1 − s)·v + black × (1 − v): exactly what a
        # mesh with those three corner colors paints
        mesh = cairo.MeshPattern()
        mesh.begin_patch()
        mesh.move_to(*corners[0])
        mesh.line_to(*corners[1])
        mesh.line_to(*corners[2])
        for i, rgb in enumerate((hue_rgb, (255, 255, 255), (0, 0, 0))):
            mesh.set_corner_color_rgb(i, rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)
        mesh.end_patch()
        cr.set_source(mesh)
        cr.move_to(*corners[0])
        cr.line_to(*corners[1])
        cr.line_to(*corners[2])
        cr.close_path()
        cr.fill()
        # the hue marker on the ring
        mid = (outer + inner) / 2
        angle = math.radians(self.state.h)
        hx, hy = cx + mid * math.cos(angle), cy - mid * math.sin(angle)
        cr.arc(hx, hy, (outer - inner) / 2 - 1, 0, 2 * math.pi)
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(2.5)
        cr.stroke_preserve()
        cr.set_source_rgb(0, 0, 0)
        cr.set_line_width(1)
        cr.stroke()
        # the color's marker in the triangle
        s, v = self.state.s / 100, self.state.v / 100
        a, b, c = s * v, (1 - s) * v, 1 - v
        px = a * corners[0][0] + b * corners[1][0] + c * corners[2][0]
        py = a * corners[0][1] + b * corners[1][1] + c * corners[2][1]
        draw_ring_marker(cr, px, py, self.state.rgb)

    def triangle_pick(self, fx, fy, starting):
        widget = self.get_child_by_name("triangle")
        width, height = widget.get_allocated_width(), widget.get_allocated_height()
        x, y = fx * (width - 1), fy * (height - 1)
        cx, cy, _outer, inner, radius = self.triangle_geometry(width, height)
        if starting:
            self.ring_drag = math.hypot(x - cx, y - cy) > radius + 2
        if self.ring_drag:
            hue = math.degrees(math.atan2(cy - y, x - cx)) % 360
            self.state.set_hsv(hue, self.state.s, self.state.v, source=self)
            return
        (hx, hy), (wx, wy), (bx, by) = self.triangle_corners(cx, cy, radius)
        den = (wy - by) * (hx - bx) + (bx - wx) * (hy - by)
        a = ((wy - by) * (x - bx) + (bx - wx) * (y - by)) / den
        b = ((by - hy) * (x - bx) + (hx - bx) * (y - by)) / den
        a, b = max(0.0, a), max(0.0, b)
        c = max(0.0, 1 - a - b)
        total = a + b + c
        a, b = a / total, b / total
        v = a + b
        self.state.set_hsv(self.state.h, a / v * 100 if v > 0 else self.state.s, v * 100, source=self)

    def triangle_keys(self, dx, dy):
        # left and right turn the hue; up and down change the value
        self.state.set_hsv((self.state.h - dx) % 360, self.state.s, self.state.v - dy, source=self)

    # --- Square: hue bar, saturation across and value up

    def square_bar_paint(self, cr, width, height):
        cr.set_source(gradient(0, 0, 0, height, HUE_STOPS))
        cr.paint()
        framed(cr, width, height)
        bar_marker(cr, width, height, self.state.h / 360)

    def square_bar_pick(self, _fx, fy, _starting):
        self.state.set_hsv(min(fy * 360, 359.999), self.state.s, self.state.v, source=self)

    def square_bar_step(self, n):
        self.state.set_hsv((self.state.h + n) % 360, self.state.s, self.state.v, source=self)

    def square_paint(self, cr, width, height):
        cr.set_source(gradient(0, 0, width, 0, [(0, (255, 255, 255)), (1, colors.hsv_to_rgb(self.state.h, 100, 100))]))
        cr.paint()
        dark = cairo.LinearGradient(0, 0, 0, height)
        dark.add_color_stop_rgba(0, 0, 0, 0, 0)
        dark.add_color_stop_rgba(1, 0, 0, 0, 1)
        cr.set_source(dark)
        cr.paint()
        framed(cr, width, height)
        draw_ring_marker(cr, self.state.s / 100 * (width - 1), (1 - self.state.v / 100) * (height - 1), self.state.rgb)

    def square_pick(self, fx, fy, _starting):
        self.state.set_hsv(self.state.h, fx * 100, (1 - fy) * 100, source=self)

    def square_keys(self, dx, dy):
        self.state.set_hsv(self.state.h, self.state.s + dx, self.state.v - dy, source=self)

    # --- Spectrum: brightness bar, hue across and saturation up

    def value_bar_paint(self, cr, width, height):
        cr.set_source(gradient(0, 0, 0, height, [(0, colors.hsv_to_rgb(self.state.h, self.state.s, 100)),
                                                 (1, (0, 0, 0))]))
        cr.paint()
        framed(cr, width, height)
        bar_marker(cr, width, height, 1 - self.state.v / 100)

    def value_bar_pick(self, _fx, fy, _starting):
        self.state.set_hsv(self.state.h, self.state.s, (1 - fy) * 100, source=self)

    def value_bar_step(self, n):
        self.state.set_hsv(self.state.h, self.state.s, self.state.v - n, source=self)

    def spectrum_paint(self, cr, width, height):
        cr.set_source(gradient(0, 0, width, 0, HUE_STOPS))
        cr.paint()
        pale = cairo.LinearGradient(0, 0, 0, height)
        pale.add_color_stop_rgba(0, 1, 1, 1, 0)
        pale.add_color_stop_rgba(1, 1, 1, 1, 1)
        cr.set_source(pale)
        cr.paint()
        cr.set_source_rgba(0, 0, 0, 1 - self.state.v / 100)
        cr.paint()
        framed(cr, width, height)
        draw_ring_marker(cr, self.state.h / 360 * (width - 1), (1 - self.state.s / 100) * (height - 1), self.state.rgb)

    def spectrum_pick(self, fx, fy, _starting):
        self.state.set_hsv(min(fx * 360, 359.999), (1 - fy) * 100, self.state.v, source=self)

    def spectrum_keys(self, dx, dy):
        self.state.set_hsv((self.state.h + dx) % 360, self.state.s - dy, self.state.v, source=self)

    # --- OKLCH: lightness bar, hue across and chroma up

    def light_bar_paint(self, cr, width, height):
        _l, c, h = self.state.oklch
        stops = [(i / 12, colors.oklch_to_rgb(1 - i / 12, c, h)) for i in range(13)]
        cr.set_source(gradient(0, 0, 0, height, stops))
        cr.paint()
        framed(cr, width, height)
        bar_marker(cr, width, height, 1 - self.state.oklch[0])

    def light_bar_pick(self, _fx, fy, _starting):
        _l, c, h = self.state.oklch
        self.state.set_oklch(1 - fy, c, h, source=self)

    def light_bar_step(self, n):
        l, c, h = self.state.oklch
        self.state.set_oklch(l - n / 100, c, h, source=self)

    def oklch_image(self, lightness, width, height):
        """The hue × chroma square at a lightness, as a cairo surface (kept for the next draw)."""
        key = (round(lightness, 4), width, height)
        if key in self.oklch_cache:
            return self.oklch_cache[key]
        if len(self.oklch_cache) > 8:
            self.oklch_cache.clear()
        if numpy() is not None:
            surface = oklch_square_numpy(lightness, width, height)
        else:
            surface = oklch_square_plain(lightness, width, height)
        self.oklch_cache[key] = surface
        return surface

    def oklch_paint(self, cr, width, height):
        scale = self.get_scale_factor()
        surface = self.oklch_image(self.state.oklch[0], width * scale, height * scale)
        cr.save()
        cr.scale(1 / scale, 1 / scale)
        cr.set_source_surface(surface, 0, 0)
        cr.paint()
        cr.restore()
        framed(cr, width, height)
        _l, c, h = self.state.oklch
        x, y = h / 360 * (width - 1), (1 - c / colors.CHROMA_MAX) * (height - 1)
        cr.rectangle(x - 6, y - 6, 12, 12)
        set_rgb(cr, marker_ink(self.state.rgb))
        cr.set_line_width(2)
        cr.stroke()

    def oklch_pick(self, fx, fy, _starting):
        self.state.set_oklch(self.state.oklch[0], (1 - fy) * colors.CHROMA_MAX, min(fx * 360, 359.999), source=self)

    def oklch_keys(self, dx, dy):
        l, c, h = self.state.oklch
        self.state.set_oklch(l, c - dy * 0.002, (h + dx) % 360, source=self)


GHOST = 0.38      # how strongly a color past the screen's limit shows over the checkerboard


def oklch_square_numpy(lightness, width, height):
    """The OKLCH square, one pixel at a time, with NumPy: a few milliseconds for 300 × 300."""
    np = numpy()
    hue = (np.arange(width) + 0.5) / width * 2 * np.pi
    chroma = (1 - (np.arange(height) + 0.5) / height) * colors.CHROMA_MAX

    def linear(l, c, h):
        a, b = c * np.cos(h), c * np.sin(h)
        l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
        return np.stack([4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
                         -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
                         -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_], axis=-1)

    def srgb(lin):
        lin = np.clip(lin, 0, 1)
        return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1 / 2.4) - 0.055)

    grid_c, grid_h = np.meshgrid(chroma, hue, indexing="ij")
    lin = linear(lightness, grid_c, grid_h)
    inside = np.all((lin >= -0.0005) & (lin <= 1.0005), axis=-1)
    # each column's strongest color on the screen, for the faded part above it
    low, high = np.zeros(width), np.full(width, colors.CHROMA_MAX)
    for _ in range(16):
        mid = (low + high) / 2
        fits = np.all(np.abs(linear(lightness, mid, hue) - 0.5) <= 0.5005, axis=-1)
        low, high = np.where(fits, mid, low), np.where(fits, high, mid)
    ghost = srgb(linear(lightness, low, hue))          # width × 3
    ys, xs = np.mgrid[0:height, 0:width]
    checker = np.where(((xs // 6) + (ys // 6)) % 2 == 1, 0.85, 1.0)[..., None]
    faded = ghost[None, :, :] * GHOST + checker * (1 - GHOST)
    rgb = np.where(inside[..., None], srgb(lin), faded)
    if not 0 < lightness < 1:
        rgb = np.where(inside[..., None], rgb, checker)
    pixels = np.round(rgb * 255).astype(np.uint32)
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_RGB24, width)
    data = np.zeros((height, stride // 4), dtype=np.uint32)
    data[:, :width] = (pixels[..., 0] << 16) | (pixels[..., 1] << 8) | pixels[..., 2]
    return cairo.ImageSurface.create_for_data(bytearray(data.tobytes()), cairo.FORMAT_RGB24, width, height, stride)


def oklch_square_plain(lightness, width, height, cell=4):
    """The OKLCH square without NumPy: blocks of cell × cell pixels."""
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
    cr = cairo.Context(surface)
    checkerboard(cr, width, height)
    for x in range(0, width, cell):
        h = (x + cell / 2) / width * 360
        top = colors.max_chroma(lightness, h)
        ghost = colors.oklch_to_rgb(lightness, top, h)
        for y in range(0, height, cell):
            c = (1 - (y + cell / 2) / height) * colors.CHROMA_MAX
            if c <= top:
                set_rgb(cr, colors.oklch_to_rgb(lightness, c, h))
            else:
                set_rgb(cr, ghost, GHOST)
            cr.rectangle(x, y, cell, cell)
            cr.fill()
    return surface
