# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Picking a color from the screen, without GNOME's screenshot service.

GTK's own color chooser shows its eyedropper only where GNOME Shell's screenshot service (or, in
Flatpak, the desktop portal) is found, so on Cinnamon, MATE and XFCE it has none. xl-Pipette brings
its own, in two kinds:

With zoom (pick()): the screen is frozen for a moment and shown full-screen, with a magnifier that
follows the pointer: the center square is the pixel you get. Scroll to zoom, the arrow keys move one
pixel (Shift: ten), Enter or a click picks, Esc or a right-click cancels. The still picture comes from:

 1. on X11, the screen itself;
 2. on Wayland, Cinnamon's screenshot service (org.cinnamon.Screenshot Screenshot), the way
    xl-Screenshot freezes the screen for its Selection;
 3. else the desktop portal's Screenshot, without asking (where its backend allows that).

Without zoom (pick_plain()), used when there's no still picture to be had:

 1. Cinnamon's service, org.cinnamon.Screenshot PickColor (X11 and Wayland);
 2. the desktop portal, org.freedesktop.portal.Screenshot PickColor (xdg-desktop-portal-xapp on
    Cinnamon, GNOME's…);
 3. on X11, a crosshair, and the pixel under the click is read from the screen.

The plain pick comes from Theme Roller (cheeselooks/eyedropper.py); the frozen screen from
xl-Screenshot (xlscreenshot/selection.py and cinnamon_service.py), by the same author and under the
same license. Copied, not shared: xl-Pipette doesn't need either program.

Either way, done("#rrggbb") is called once, or done(None) when cancelled or nothing could pick.

A box (pick_region()), for a palette from a screen selection: the same frozen screen, dimmed outside
the box, without the magnifier; a box is dragged (or Enter at one corner, then the other). done(pixbuf) with the picture inside it,
done(None) when cancelled, or done(False) when no still picture of the screen can be had."""

import itertools
import math
import os
import secrets
import subprocess

import cairo
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo

import paths
from i18n import _

CINNAMON = ("org.cinnamon.Screenshot", "/org/cinnamon/Screenshot", "org.cinnamon.Screenshot")
PORTAL = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
          "org.freedesktop.portal.Screenshot")
PICK_TIMEOUT_MS = 5 * 60 * 1000     # picking: the user takes their time
CAPTURE_TIMEOUT_MS = 30 * 1000      # taking a still picture

LOUPE_SIZE = 156                    # the magnifier's width, in screen units
ZOOMS = (4, 6, 8, 10, 12, 14, 16, 20, 24)    # screen units per pixel
DEFAULT_ZOOM = 14                   # 11 pixels across

_counter = itertools.count()


def to_hex(r, g, b):
    """(0..1, 0..1, 0..1) as "#rrggbb"."""
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02x}" for c in (r, g, b))


def _bus():
    try:
        return Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except GLib.Error:
        return None


def _has_name(bus, name):
    try:
        reply = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                              "NameHasOwner", GLib.Variant("(s)", (name,)), GLib.VariantType("(b)"),
                              Gio.DBusCallFlags.NONE, 1000, None)
        return reply.unpack()[0]
    except GLib.Error:
        return False


def _is_cancel(error):
    return error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED) or "cancel" in (error.message or "").lower()


def _parent_handle(widget):
    toplevel = widget.get_toplevel() if widget is not None else None
    window = toplevel.get_window() if toplevel else None
    if window is not None and hasattr(window, "get_xid"):
        return f"x11:{window.get_xid():x}"
    return ""


def can_grab():
    """Whether xl-Pipette can read the screen itself: on X11, but not through XWayland on a Wayland desktop,
    where the other programs' windows can't be seen."""
    display = Gdk.Display.get_default()
    if display is None or type(display).__name__ != "X11Display":
        return False
    return not wayland_session()


def wayland_session():
    return os.environ.get("XDG_SESSION_TYPE") == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY"))


# --- with zoom

def pick(widget, done):
    """Let the user pick a color from a still picture of the screen, with a magnifier; if no picture can
    be had, the plain pick. done("#rrggbb") or done(None)."""
    def got_still(still, own_grab):
        if still is CANCELLED:
            GLib.idle_add(lambda: done(None) and False)
        elif still is None:
            pick_plain(widget, done)
        else:
            show_loupe(still, own_grab=own_grab, done=done)
    take_still(widget, got_still)


def pick_region(widget, done):
    """Let the user draw a box on a still picture of the screen, with the magnifier for its corners.
    done(pixbuf) with the picture in the box, or done(None) when cancelled; done(False) if no picture of
    the screen can be had."""
    def got_still(still, own_grab):
        if still is CANCELLED:
            GLib.idle_add(lambda: done(None) and False)
        elif still is None:
            GLib.idle_add(lambda: done(False) and False)
        else:
            show_loupe(still, own_grab=own_grab, done=done, region=True)
    take_still(widget, got_still)


# take_still's answer when the user said no to the screenshot (a portal's dialog, Cancel): stop, rather than
# try another way, which would ask again
CANCELLED = "cancelled"


def take_still(widget, got_still):
    """A still picture of the whole screen: got_still(pixbuf, own_grab); got_still(None, False) when none can
    be had, or got_still(CANCELLED, False) when the user said no (or, on a Mac, xl-Pipette may not record
    the screen: it has said where to allow it)."""
    if paths.MAC:
        if not mac_may_record():
            mac_explain_permission(widget)
            got_still(CANCELLED, False)
        else:
            got_still(mac_still(), False)
        return
    if can_grab():
        root = Gdk.get_default_root_window()
        still = Gdk.pixbuf_get_from_window(root, 0, 0, root.get_width(), root.get_height())
        if still is not None:
            got_still(still, True)
            return
    bus = _bus()
    if bus is None:
        got_still(None, False)
    elif _has_name(bus, CINNAMON[0]):
        _cinnamon_still(bus, widget, lambda still: got_still(still, False))
    else:
        _portal_still(bus, widget, lambda still: got_still(still, False))


def _tempfile():
    folder = GLib.get_user_runtime_dir() or GLib.get_tmp_dir()
    return os.path.join(folder, f"xl-pipette-{os.getpid()}-{next(_counter)}.png")


def _load_and_remove(path):
    try:
        return GdkPixbuf.Pixbuf.new_from_file(path)
    except GLib.Error as error:
        print(f"Couldn't read the still picture of the screen: {error.message}")
        return None
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def _cinnamon_still(bus, widget, done):
    """A picture of the whole desktop from Cinnamon, without the pointer. Its Screenshot method has taken
    (include_cursor, flash, filename) and, in newer Cinnamon, (include_cursor, filename, copy): the
    service says which."""
    try:
        reply = bus.call_sync(CINNAMON[0], CINNAMON[1], "org.freedesktop.DBus.Introspectable", "Introspect", None,
                              GLib.VariantType("(s)"), Gio.DBusCallFlags.NONE, 1500, None)
        info = Gio.DBusNodeInfo.new_for_xml(reply.unpack()[0]).lookup_interface(CINNAMON[2])
        method = info.lookup_method("Screenshot") if info else None
    except GLib.Error:
        method = None
    signature = "".join(arg.signature for arg in method.in_args) if method else ""
    path = _tempfile()
    if signature == "bsb":
        params = GLib.Variant("(bsb)", (False, path, False))
    elif signature == "bbs":
        params = GLib.Variant("(bbs)", (False, False, path))
    else:
        _portal_still(bus, widget, done)
        return

    def finish(conn, result):
        try:
            values = conn.call_finish(result).unpack()
        except GLib.Error as error:
            if _is_cancel(error):
                done(CANCELLED)
            else:
                _portal_still(bus, widget, done)
            return
        if not values or not values[0]:
            _portal_still(bus, widget, done)
            return
        used = values[1] if len(values) > 1 and values[1] else path
        still = _load_and_remove(used)
        if used != path:
            try:
                os.unlink(path)
            except OSError:
                pass
        done(still) if still is not None else _portal_still(bus, widget, done)

    bus.call(*CINNAMON, "Screenshot", params, None, Gio.DBusCallFlags.NONE, CAPTURE_TIMEOUT_MS, None, finish)


def _portal_request(bus, widget, method, options, on_response, on_failed):
    """Calls a portal Screenshot method: its answer comes as a Response signal on a Request object."""
    token = "xl_pipette_" + secrets.token_hex(6)
    sender = bus.get_unique_name()[1:].replace(".", "_")
    request = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
    subscription = [0]

    def response(_conn, _sender, _path, _iface, _signal, params):
        bus.signal_unsubscribe(subscription[0])
        code, results = params.unpack()
        on_response(code, results)

    subscription[0] = bus.signal_subscribe(PORTAL[0], "org.freedesktop.portal.Request", "Response", request,
                                           None, Gio.DBusSignalFlags.NONE, response)

    def called(conn, result):
        try:
            conn.call_finish(result)
        except GLib.Error:              # no portal, or its backend has no such method
            bus.signal_unsubscribe(subscription[0])
            on_failed()

    options = dict(options, handle_token=GLib.Variant("s", token))
    bus.call(*PORTAL, method, GLib.Variant("(sa{sv})", (_parent_handle(widget), options)),
             GLib.VariantType("(o)"), Gio.DBusCallFlags.NONE, -1, None, called)


def _portal_still(bus, widget, done):
    """A picture of the screen from the portal, without asking: some backends ask anyway, or refuse."""
    def response(code, results):
        if code == 1:
            done(CANCELLED)
            return
        uri = results.get("uri") if code == 0 else None
        path = Gio.File.new_for_uri(uri).get_path() if uri else None
        done(_load_and_remove(path) if path else None)

    _portal_request(bus, widget, "Screenshot", {"interactive": GLib.Variant("b", False),
                                                "modal": GLib.Variant("b", False)},
                    response, lambda: done(None))


# --- without zoom

def pick_plain(widget, done):
    """Let the user pick a color the desktop's way; done("#rrggbb") or done(None)."""
    bus = _bus()
    if bus and _has_name(bus, CINNAMON[0]):
        _cinnamon_pick(bus, widget, done)
    elif bus:
        _portal_pick(bus, widget, done)
    else:
        _x11_pick(widget, done)


def _color_of(results):
    color = results.get("color")
    return to_hex(*color) if color and len(color) == 3 else None


def _cinnamon_pick(bus, widget, done):
    def finish(conn, result):
        try:
            done(_color_of(conn.call_finish(result).unpack()[0]))
        except GLib.Error as error:
            done(None) if _is_cancel(error) else _portal_pick(bus, widget, done)
    bus.call(*CINNAMON, "PickColor", None, GLib.VariantType("(a{sv})"), Gio.DBusCallFlags.NONE, PICK_TIMEOUT_MS,
             None, finish)


def _portal_pick(bus, widget, done):
    def response(code, results):
        if code == 2 and can_grab():    # 1 is cancelled; 2 is the backend failing (xdg-desktop-portal-gtk
            _x11_pick(widget, done)     # asks GNOME Shell, absent on MATE)
        else:
            done(_color_of(results) if code == 0 else None)
    _portal_request(bus, widget, "PickColor", {}, response, lambda: _x11_pick(widget, done))


def screen_pixel(x, y):
    """The color at root-window point (x, y), X11 only."""
    root = Gdk.get_default_root_window()
    pixbuf = Gdk.pixbuf_get_from_window(root, x, y, 1, 1) if root else None
    if pixbuf is None:
        return None
    data = pixbuf.get_pixels()
    return to_hex(data[0] / 255, data[1] / 255, data[2] / 255)


def _x11_pick(widget, done):
    """GTK 2's old way: an invisible window grabs the pointer with a crosshair."""
    if not can_grab():
        done(None)
        return
    display = Gdk.Display.get_default()
    seat = display.get_default_seat()
    invisible = Gtk.Invisible()
    invisible.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                         | Gdk.EventMask.KEY_PRESS_MASK)
    invisible.show()
    state = {"done": False}

    def end(color):
        if state["done"]:
            return
        state["done"] = True
        seat.ungrab()
        invisible.destroy()
        done(color)

    def released(_widget, event):
        end(screen_pixel(int(event.x_root), int(event.y_root)) if event.button == 1 else None)
        return True

    def key(_widget, event):
        if event.keyval == Gdk.KEY_Escape:
            end(None)
        return True

    invisible.connect("button-release-event", released)
    invisible.connect("key-press-event", key)
    cursor = Gdk.Cursor.new_from_name(display, "crosshair")
    status = seat.grab(invisible.get_window(), Gdk.SeatCapabilities.ALL, False, cursor, None, None, None)
    if status != Gdk.GrabStatus.SUCCESS:
        state["done"] = True
        invisible.destroy()
        done(None)


# --- on a Mac

def _core_graphics():
    import ctypes
    import ctypes.util
    return ctypes.CDLL(ctypes.util.find_library("CoreGraphics")
                       or "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")


def mac_may_record():
    """Whether macOS lets xl-Pipette picture the screen (System Settings, Privacy & Security, Screen &
    System Audio Recording). Without it, a picture shows the desktop but none of the windows."""
    try:
        preflight = _core_graphics().CGPreflightScreenCaptureAccess
        preflight.restype = __import__("ctypes").c_bool
        return bool(preflight())
    except (OSError, AttributeError):
        return True         # can't tell: try, and see


def mac_explain_permission(widget):
    """Asks macOS for the permission (the first time, macOS asks the user itself) and says where to give it."""
    try:
        request = _core_graphics().CGRequestScreenCaptureAccess
        request.restype = __import__("ctypes").c_bool
        request()
    except (OSError, AttributeError):
        pass
    toplevel = widget.get_toplevel() if widget is not None else None
    dialog = Gtk.MessageDialog(transient_for=toplevel if isinstance(toplevel, Gtk.Window) else None,
                               modal=True, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.OK,
                               text=_("Allow xl-Pipette to see the screen"))
    dialog.format_secondary_text(_(
        "To pick colors from the screen, xl-Pipette needs macOS's permission. Open System Settings, then "
        "Privacy & Security, then Screen & System Audio Recording, and turn on xl-Pipette. Then quit "
        "xl-Pipette and open it again."))
    dialog.run()
    dialog.destroy()


def mac_still():
    """The whole desktop as one picture, from macOS's screencapture: one picture a display, put where GTK
    sees that display, at the sharpest display's scale (2 on a Retina screen). None if it fails."""
    display = Gdk.Display.get_default()
    count = display.get_n_monitors()
    files = [_tempfile() for _i in range(count)]
    try:
        subprocess.run(["/usr/sbin/screencapture", "-x", "-t", "png", *files], check=True, timeout=20,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Couldn't take a picture of the screen: {error}")
        for path in files:
            if os.path.exists(path):
                os.unlink(path)
        return None
    shots = [_load_and_remove(path) if os.path.exists(path) else None for path in files]
    # screencapture writes the main display first, then the others, as macOS lists them, and GTK lists
    # the displays in the same order; should the sizes not fit, match each picture to a display by shape
    geometries = [display.get_monitor(i).get_geometry() for i in range(count)]

    def fits(shot, geometry):
        return shot is not None and abs(shot.get_width() * geometry.height
                                        - shot.get_height() * geometry.width) <= max(shot.get_width(), 1)

    if not all(fits(shot, geometry) for shot, geometry in zip(shots, geometries)):
        left = [shot for shot in shots if shot is not None]
        shots = []
        for geometry in geometries:
            match = next((shot for shot in left if fits(shot, geometry)), None)
            if match is not None:
                left.remove(match)
            shots.append(match)
    if not any(shots):
        return None
    scale = max(shot.get_width() / max(1, geometry.width) for shot, geometry in zip(shots, geometries) if shot)
    left, top = min(g.x for g in geometries), min(g.y for g in geometries)    # the desktop's corner
    width = max(g.x + g.width for g in geometries) - left
    height = max(g.y + g.height for g in geometries) - top
    still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, round(width * scale), round(height * scale))
    still.fill(0x000000ff)
    for shot, geometry in zip(shots, geometries):
        if shot is None:
            continue
        w, h = round(geometry.width * scale), round(geometry.height * scale)
        if (shot.get_width(), shot.get_height()) != (w, h):
            shot = shot.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
        if not shot.get_has_alpha():
            shot = shot.add_alpha(False, 0, 0, 0)
        shot.copy_area(0, 0, w, h, still, round((geometry.x - left) * scale), round((geometry.y - top) * scale))
    return still


# --- the magnifier over the still picture

def monitors():
    display = Gdk.Display.get_default()
    return [display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())]


def show_loupe(still, own_grab, done, region=False):
    """Shows the still picture with the magnifier: on X11 one window over every monitor; else one
    full-screen window per monitor (a program can't place its windows on Wayland). region: a box is
    drawn, not a pixel picked."""
    session = LoupeSession(still, done, region)
    if own_grab:
        session.windows.append(LoupeWindow(session, None))
    else:
        for index in range(len(monitors())):
            session.windows.append(LoupeWindow(session, index))
    for window in session.windows:
        window.show_all()
        window.present()


class LoupeSession:
    """What the loupe windows share: the picture, the point being looked at, the zoom, and the ending."""

    def __init__(self, still, done, region=False):
        self.still = still
        self.region = region
        self.anchor = None          # a box: the corner it was started from, and the opposite one
        self.corner = None
        self.surface = Gdk.cairo_surface_create_from_pixbuf(still, 1, None)
        self.pixels = still.get_pixels()
        self.rowstride = still.get_rowstride()
        self.channels = still.get_n_channels()
        desktop = monitors()
        # The picture is of the whole desktop, from its top left corner, which isn't 0, 0 where a monitor
        # is placed to the left of or above the one at 0, 0 (some Wayland desktops)
        self.left = min((g.x for g in desktop), default=0)
        self.top = min((g.y for g in desktop), default=0)
        width = max(g.x + g.width for g in desktop) - self.left if desktop else still.get_width()
        self.scale = still.get_width() / max(1, width)     # picture pixels per screen unit
        self.point = None           # the pixel looked at, in picture pixels
        self.zoom = DEFAULT_ZOOM
        self.done = done
        self.ended = False
        self.windows = []

    def color_at(self, x, y):
        x = max(0, min(self.still.get_width() - 1, int(x)))
        y = max(0, min(self.still.get_height() - 1, int(y)))
        i = y * self.rowstride + x * self.channels
        return "#%02x%02x%02x" % (self.pixels[i], self.pixels[i + 1], self.pixels[i + 2])

    def move_to(self, x, y):
        width, height = self.still.get_width(), self.still.get_height()
        point = (max(0, min(width - 1, int(x))), max(0, min(height - 1, int(y))))
        if point != self.point:
            self.point = point
            for window in self.windows:
                window.queue_draw()

    def set_zoom(self, step):
        index = ZOOMS.index(self.zoom) if self.zoom in ZOOMS else ZOOMS.index(DEFAULT_ZOOM)
        index = max(0, min(len(ZOOMS) - 1, index + step))
        if ZOOMS[index] != self.zoom:
            self.zoom = ZOOMS[index]
            for window in self.windows:
                window.queue_draw()

    def box(self):
        """The box drawn, in picture pixels: (x, y, width, height), or None."""
        if self.anchor is None or self.corner is None:
            return None
        (x1, y1), (x2, y2) = self.anchor, self.corner
        x, y = min(x1, x2), min(y1, y2)
        return x, y, abs(x2 - x1) + 1, abs(y2 - y1) + 1

    def take_box(self):
        """Ends with the picture in the box, if it's big enough to hold a few colors."""
        box = self.box()
        if box is None or box[2] < 3 or box[3] < 3:
            self.anchor = self.corner = None
            for window in self.windows:
                window.queue_draw()
            return
        self.end(self.still.new_subpixbuf(*box).copy())

    def end(self, color):
        if self.ended:
            return
        self.ended = True
        for window in self.windows:
            window.release()
            window.destroy()
        GLib.idle_add(lambda: self.done(color) and False)


class LoupeWindow(Gtk.Window):
    """The still picture, a hint at the top, and the magnifier with the color's value under it."""

    def __init__(self, session, monitor):
        self.own_grab = monitor is None
        super().__init__(type=Gtk.WindowType.POPUP if self.own_grab else Gtk.WindowType.TOPLEVEL)
        self.session = session
        # A group of its own: a modal dialog's grab (Generate a Palette's, while it runs) would otherwise
        # take the loupe's clicks, keys and motion, and it couldn't pick or be cancelled
        self.group = Gtk.WindowGroup()
        self.group.add_window(self)
        self.set_title(_("Draw a box around the colors") if session.region else _("Pick a color"))
        self.set_app_paintable(True)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_can_focus(True)
        self.grabbed = False
        self.grab_tries = 0
        if self.own_grab:
            root = Gdk.get_default_root_window()
            self.origin = (0, 0)
            self.set_default_size(root.get_width(), root.get_height())
            self.move(0, 0)
        else:
            geometry = monitors()[monitor]
            self.origin = (geometry.x - session.left, geometry.y - session.top)     # from the desktop corner
            self.place = (geometry.x, geometry.y)
            self.set_default_size(geometry.width, geometry.height)
            if paths.MAC:
                # over the display, not full-screen: that would be a Space of its own, slid in. A pop-up
                # menu's level puts it over the menu bar and the Dock, and it still takes the keys
                self.set_type_hint(Gdk.WindowTypeHint.POPUP_MENU)
                self.move(geometry.x, geometry.y)
                self.set_skip_taskbar_hint(True)
            else:
                self.fullscreen_on_monitor(self.get_screen(), monitor)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK
                        | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK | Gdk.EventMask.KEY_PRESS_MASK)
        self.scroll_left = 0.0
        self.connect("draw", self.on_draw)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("scroll-event", self.on_scroll)
        self.connect("key-press-event", self.on_key)
        self.connect("realize", self.on_realize)
        self.connect("map-event", lambda *_a: self.grab_input())

    def on_realize(self, _widget):
        self.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "crosshair"))
        # Start where the pointer is
        pointer = self.get_display().get_default_seat().get_pointer()
        _screen, x, y = pointer.get_position()
        if self.session.point is None:
            self.session.move_to((x - self.session.left) * self.session.scale,
                                 (y - self.session.top) * self.session.scale)

    def grab_input(self):
        """Take the mouse and keyboard, so Esc and clicks reach the loupe; another program can hold a grab
        for a moment, so try again a few times. (Full-screen on Wayland, the window simply has the focus.)"""
        if not self.own_grab:
            if paths.MAC:
                self.mac_settle()
            return False
        seat = self.get_display().get_default_seat()
        status = seat.grab(self.get_window(), Gdk.SeatCapabilities.ALL, True, None, None, None, None)
        self.grabbed = status == Gdk.GrabStatus.SUCCESS
        if not self.grabbed and self.grab_tries < 20:
            self.grab_tries += 1
            GLib.timeout_add(50, lambda: (self.get_mapped() and self.grab_input(), False)[1])
        return False

    def mac_settle(self):
        """On a Mac, put the window back where it belongs (losing its title bar on the way can leave it a
        title bar's height too high) and make it the key window, so Esc and the arrow keys reach it."""
        if tuple(self.get_position()) != self.place:
            self.move(*self.place)
        self.get_window().focus(Gdk.CURRENT_TIME)

    def release(self):
        if self.grabbed:
            self.get_display().get_default_seat().ungrab()
            self.grabbed = False

    # --- events

    def to_picture(self, x, y):
        scale = self.session.scale
        return (x + self.origin[0]) * scale, (y + self.origin[1]) * scale

    def on_motion(self, _widget, event):
        session = self.session
        session.move_to(*self.to_picture(event.x, event.y))
        if session.region and session.anchor is not None and event.state & Gdk.ModifierType.BUTTON1_MASK:
            session.corner = session.point
        return True

    def on_press(self, _widget, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return True
        session = self.session
        if session.region and event.button == 1:
            session.move_to(*self.to_picture(event.x, event.y))
            session.anchor = session.corner = session.point
            for window in session.windows:
                window.queue_draw()
            return True
        if event.button == 1:
            self.session.move_to(*self.to_picture(event.x, event.y))
            self.session.end(self.session.color_at(*self.session.point))
        else:
            self.session.end(None)
        return True

    def on_release(self, _widget, event):
        session = self.session
        if session.region and event.button == 1 and session.anchor is not None:
            session.move_to(*self.to_picture(event.x, event.y))
            session.corner = session.point
            session.take_box()
        return True

    def on_scroll(self, _widget, event):
        if self.session.region:
            return True
        if event.direction == Gdk.ScrollDirection.UP:
            self.session.set_zoom(1)
        elif event.direction == Gdk.ScrollDirection.DOWN:
            self.session.set_zoom(-1)
        elif event.direction == Gdk.ScrollDirection.SMOOTH:
            ok, _dx, dy = event.get_scroll_deltas()
            self.scroll_left += dy if ok else 0
            while abs(self.scroll_left) >= 1:
                self.session.set_zoom(-1 if self.scroll_left > 0 else 1)
                self.scroll_left -= math.copysign(1, self.scroll_left)
        return True

    def on_key(self, _widget, event):
        session = self.session
        moves = {Gdk.KEY_Left: (-1, 0), Gdk.KEY_Right: (1, 0), Gdk.KEY_Up: (0, -1), Gdk.KEY_Down: (0, 1),
                 Gdk.KEY_KP_Left: (-1, 0), Gdk.KEY_KP_Right: (1, 0), Gdk.KEY_KP_Up: (0, -1),
                 Gdk.KEY_KP_Down: (0, 1)}
        if event.keyval in moves and session.point is not None:
            step = 10 if event.state & Gdk.ModifierType.SHIFT_MASK else 1
            dx, dy = moves[event.keyval]
            session.move_to(session.point[0] + dx * step, session.point[1] + dy * step)
            if session.region and session.anchor is not None:
                session.corner = session.point
            self.warp_pointer()
        elif event.keyval in (Gdk.KEY_plus, Gdk.KEY_KP_Add, Gdk.KEY_equal):
            session.set_zoom(1)
        elif event.keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
            session.set_zoom(-1)
        elif event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space) and session.region:
            # by keyboard: the first press sets a corner, the next takes the box to where the point is now
            if session.anchor is None and session.point is not None:
                session.anchor = session.corner = session.point
                for window in session.windows:
                    window.queue_draw()
            elif session.anchor is not None:
                session.corner = session.point
                session.take_box()
        elif event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space) and session.point is not None:
            session.end(session.color_at(*session.point))
        elif event.keyval == Gdk.KEY_Escape:
            session.end(None)
        return True

    def warp_pointer(self):
        """The pointer follows the arrow keys, where the desktop lets a program move it (X11)."""
        if not self.own_grab:
            return
        x, y = self.session.point
        scale = self.session.scale
        pointer = self.get_display().get_default_seat().get_pointer()
        pointer.warp(self.get_screen(), int((x + 0.5) / scale), int((y + 0.5) / scale))

    # --- drawing

    def on_draw(self, _widget, cr):
        session = self.session
        scale = session.scale
        cr.save()
        cr.scale(1 / scale, 1 / scale)
        cr.set_source_surface(session.surface, -self.origin[0] * scale, -self.origin[1] * scale)
        cr.paint()
        cr.restore()
        if session.region:
            self.draw_box(cr)
        if session.point is None:
            return True
        # The point, in this window's units
        px = session.point[0] / scale - self.origin[0]
        py = session.point[1] / scale - self.origin[1]
        width, height = self.get_allocated_width(), self.get_allocated_height()
        self.draw_hint(cr, px, py)
        if session.region:
            return True     # a box needs no magnifier: the colors are found well inside it
        if -LOUPE_SIZE <= px <= width + LOUPE_SIZE and -LOUPE_SIZE <= py <= height + LOUPE_SIZE:
            self.draw_loupe(cr, px, py, width, height)
        return True

    def draw_box(self, cr):
        """Outside the box, the screen is dimmed; the box has a white and dark outline, and its size."""
        session = self.session
        scale = session.scale
        width, height = self.get_allocated_width(), self.get_allocated_height()
        box = session.box()
        cr.save()
        cr.rectangle(0, 0, width, height)
        if box:
            x, y = box[0] / scale - self.origin[0], box[1] / scale - self.origin[1]
            w, h = box[2] / scale, box[3] / scale
            cr.rectangle(x + w, y, -w, h)       # the other way around: a hole in the dimming
        cr.set_fill_rule(cairo.FILL_RULE_WINDING)
        cr.set_source_rgba(0, 0, 0, 0.38)
        cr.fill()
        cr.restore()
        if not box:
            return
        cr.rectangle(x - 0.5, y - 0.5, w + 1, h + 1)
        cr.set_source_rgba(0, 0, 0, 0.6)
        cr.set_line_width(3)
        cr.stroke()
        cr.rectangle(x - 0.5, y - 0.5, w + 1, h + 1)
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(1)
        cr.stroke()
        size = self.layout(cr, f"{box[2]} × {box[3]}", "Sans 9")
        sw, sh = size.get_pixel_size()
        label_y = y - sh - 12 if y - sh - 12 > 0 else y + h + 6
        self.pill(cr, x, label_y, sw + 14, sh + 6, (sh + 6) / 2)
        cr.set_source_rgba(0.12, 0.12, 0.12, 0.88)
        cr.fill()
        cr.move_to(x + 7, label_y + 3)
        cr.set_source_rgb(1, 1, 1)
        PangoCairo.show_layout(cr, size)

    def monitor_of(self, px, py):
        """The monitor the point is on, in this window's units."""
        for geometry in monitors():
            gx = geometry.x - self.session.left - self.origin[0]
            gy = geometry.y - self.session.top - self.origin[1]
            if gx <= px < gx + geometry.width and gy <= py < gy + geometry.height:
                return gx, gy, geometry.width, geometry.height
        return 0, 0, self.get_allocated_width(), self.get_allocated_height()

    def pill(self, cr, x, y, width, height, radius):
        cr.new_sub_path()
        cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
        cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
        cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
        cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def layout(self, cr, text, font="Sans 10"):
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(Pango.FontDescription.from_string(font))
        layout.set_text(text, -1)
        return layout

    def draw_hint(self, cr, px, py):
        mx, my, mw, _mh = self.monitor_of(px, py)
        if self.session.region:
            text = _("Drag a box around the colors · Esc to cancel")
        else:
            text = _("Click to pick · Scroll to zoom · Arrow keys move one pixel · Esc to cancel")
        layout = self.layout(cr, text)
        tw, th = layout.get_pixel_size()
        x, y = mx + (mw - tw) / 2, my + 12
        if y - 8 <= py <= y + th + 16 and x - 14 <= px <= x + tw + 14:
            return      # out of the way while the pointer is over it
        self.pill(cr, x - 14, y, tw + 28, th + 16, (th + 16) / 2)
        cr.set_source_rgba(0.12, 0.12, 0.12, 0.88)
        cr.fill()
        cr.move_to(x, y + 8)
        cr.set_source_rgb(1, 1, 1)
        PangoCairo.show_layout(cr, layout)

    def draw_loupe(self, cr, px, py, width, height):
        session = self.session
        zoom = session.zoom
        cells = LOUPE_SIZE // zoom
        cells += 1 - cells % 2          # an odd number, so one pixel is in the middle
        size = cells * zoom
        radius = size / 2
        # Above and to the right of the pointer, where the hand doesn't cover it: below only at the top
        # of the monitor, and to the left only at its right edge
        mx, my, mw, mh = self.monitor_of(px, py)
        gap = 24
        readout_height = 34
        cx = px + gap + radius
        cy = py - gap - radius - readout_height     # the value shows under the loupe, above the pointer
        if cx + radius + 4 > mx + mw:
            cx = px - gap - radius
        if cy - radius - 4 < my:
            cy = py + gap + radius
        left, top = cx - radius, cy - radius
        # the pixels, each a square
        point_x, point_y = session.point
        cr.save()
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.clip()
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        cr.translate(left, top)
        cr.scale(zoom, zoom)
        first_x, first_y = point_x - cells // 2, point_y - cells // 2
        cr.set_source_surface(session.surface, -first_x, -first_y)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        cr.restore()
        # faint lines between the pixels, when they're big enough to see
        if zoom >= 8:
            cr.save()
            cr.arc(cx, cy, radius, 0, 2 * math.pi)
            cr.clip()
            cr.set_source_rgba(0, 0, 0, 0.08)
            cr.set_line_width(1)
            for i in range(1, cells):
                cr.move_to(left + i * zoom + 0.5, top)
                cr.line_to(left + i * zoom + 0.5, top + size)
                cr.move_to(left, top + i * zoom + 0.5)
                cr.line_to(left + size, top + i * zoom + 0.5)
            cr.stroke()
            cr.restore()
        # the middle pixel: the one you get
        mid_x, mid_y = left + (cells // 2) * zoom, top + (cells // 2) * zoom
        cr.rectangle(mid_x + 0.5, mid_y + 0.5, zoom - 1, zoom - 1)
        cr.set_source_rgb(0, 0, 0)
        cr.set_line_width(2)
        cr.stroke()
        cr.rectangle(mid_x + 1.5, mid_y + 1.5, zoom - 3, zoom - 3)
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(1)
        cr.stroke()
        # the rim
        cr.arc(cx, cy, radius + 1.5, 0, 2 * math.pi)
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(3)
        cr.stroke()
        cr.arc(cx, cy, radius + 3.5, 0, 2 * math.pi)
        cr.set_source_rgba(0, 0, 0, 0.5)
        cr.set_line_width(1)
        cr.stroke()
        # the readout: the color, its value and the zoom
        color = session.color_at(point_x, point_y)
        value = self.layout(cr, color.upper(), "Monospace 11")
        times = self.layout(cr, f"{zoom}×", "Sans 9")
        vw, vh = value.get_pixel_size()
        zw, zh = times.get_pixel_size()
        box_w = 6 + 22 + 8 + vw + 8 + zw + 10
        box_x, box_y = cx - box_w / 2, cy + radius + 10
        self.pill(cr, box_x, box_y, box_w, readout_height, 6)
        cr.set_source_rgba(0.12, 0.12, 0.12, 0.88)
        cr.fill()
        r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
        self.pill(cr, box_x + 6, box_y + 6, 22, 22, 4)
        cr.set_source_rgb(r, g, b)
        cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, 0.6)
        cr.set_line_width(1)
        cr.stroke()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(box_x + 36, box_y + (readout_height - vh) / 2)
        PangoCairo.show_layout(cr, value)
        cr.set_source_rgb(0.78, 0.78, 0.78)
        cr.move_to(box_x + 36 + vw + 8, box_y + (readout_height - zh) / 2)
        PangoCairo.show_layout(cr, times)
