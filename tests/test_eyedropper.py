# xl-Pipette tests: picking from the screen, against a fake Cinnamon screenshot service and a fake desktop
# portal, and the loupe's sums for a desktop that doesn't start at 0, 0.
# Run with a session bus of its own:  dbus-run-session -- python3 -m unittest tests.test_eyedropper
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))

import gi
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib

import eyedropper

XML = """<node><interface name="org.cinnamon.Screenshot">
<method name="PickColor"><arg type="a{sv}" direction="out"/></method>
<method name="Screenshot">%s<arg type="b" direction="out"/><arg type="s" direction="out"/></method>
</interface></node>"""
ARGS = {"bsb": '<arg type="b" direction="in"/><arg type="s" direction="in"/><arg type="b" direction="in"/>',
        "bbs": '<arg type="b" direction="in"/><arg type="b" direction="in"/><arg type="s" direction="in"/>'}


class FakeCinnamon:
    """org.cinnamon.Screenshot on a connection of its own: PickColor answers a color (or cancels), and
    Screenshot writes a 4 × 3 picture where it's asked to."""

    def __init__(self, signature="bsb", color=(0.2, 0.4, 0.6), cancel=False):
        self.signature, self.color, self.cancel = signature, color, cancel
        self.calls = []
        address = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
        self.bus = Gio.DBusConnection.new_for_address_sync(
            address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, None)
        info = Gio.DBusNodeInfo.new_for_xml(XML % ARGS[signature]).interfaces[0]
        self.object = self.bus.register_object("/org/cinnamon/Screenshot", info, self.on_call, None, None)
        self.owner = Gio.bus_own_name_on_connection(self.bus, "org.cinnamon.Screenshot",
                                                    Gio.BusNameOwnerFlags.NONE, None, None)
        wait_until(lambda: eyedropper._has_name(eyedropper._bus(), "org.cinnamon.Screenshot"))

    def on_call(self, _conn, _sender, _path, _iface, method, params, invocation):
        self.calls.append((method, params.unpack()))
        if self.cancel:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.Failed", "Operation was cancelled")
        elif method == "PickColor":
            invocation.return_value(GLib.Variant("(a{sv})", ({"color": GLib.Variant("(ddd)", self.color)},)))
        else:
            args = params.unpack()
            path = args[1] if self.signature == "bsb" else args[2]
            picture = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 4, 3)
            picture.fill(0x11223300)
            picture.savev(path, "png", [], [])
            invocation.return_value(GLib.Variant("(bs)", (True, path)))

    def close(self):
        Gio.bus_unown_name(self.owner)
        self.bus.unregister_object(self.object)
        self.bus.close_sync(None)
        wait_until(lambda: not eyedropper._has_name(eyedropper._bus(), "org.cinnamon.Screenshot"))


PORTAL_XML = """<node><interface name="org.freedesktop.portal.Screenshot">
<method name="Screenshot"><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/>
<arg type="o" direction="out"/></method>
<method name="PickColor"><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/>
<arg type="o" direction="out"/></method>
</interface></node>"""


class FakePortal:
    """org.freedesktop.portal.Desktop's Screenshot interface: each method answers with a Request object's
    path, then a Response signal on it, as the real portal does. code: 0 done, 1 cancelled, 2 failed;
    missing: these methods fail, as with a portal backend that has no screenshots."""

    def __init__(self, code=0, color=(0.2, 0.4, 0.6), missing=False):
        self.code, self.color, self.missing = code, color, missing
        self.calls = []
        address = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
        self.bus = Gio.DBusConnection.new_for_address_sync(
            address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, None)
        info = Gio.DBusNodeInfo.new_for_xml(PORTAL_XML).interfaces[0]
        self.object = self.bus.register_object(eyedropper.PORTAL[1], info, self.on_call, None, None)
        self.owner = Gio.bus_own_name_on_connection(self.bus, eyedropper.PORTAL[0], Gio.BusNameOwnerFlags.NONE,
                                                    None, None)
        wait_until(lambda: eyedropper._has_name(eyedropper._bus(), eyedropper.PORTAL[0]))

    def on_call(self, _conn, sender, _path, _iface, method, params, invocation):
        _parent, options = params.unpack()
        self.calls.append((method, options))
        if self.missing:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", "No such method")
            return
        request = "/org/freedesktop/portal/desktop/request/%s/%s" % (sender[1:].replace(".", "_"),
                                                                    options["handle_token"])
        invocation.return_value(GLib.Variant("(o)", (request,)))
        results = {}
        if self.code == 0 and method == "PickColor":
            results["color"] = GLib.Variant("(ddd)", self.color)
        elif self.code == 0:
            path = os.path.join(tempfile.mkdtemp(), "Screenshot.png")
            picture = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 4, 3)
            picture.fill(0x44556600)
            picture.savev(path, "png", [], [])
            results["uri"] = GLib.Variant("s", Gio.File.new_for_path(path).get_uri())
        response = GLib.Variant("(ua{sv})", (self.code, results))
        GLib.timeout_add(20, lambda: self.bus.emit_signal(sender, request, "org.freedesktop.portal.Request",
                                                          "Response", response) and False)

    def methods(self):
        return [method for method, _options in self.calls]

    def close(self):
        Gio.bus_unown_name(self.owner)
        self.bus.unregister_object(self.object)
        self.bus.close_sync(None)
        wait_until(lambda: not eyedropper._has_name(eyedropper._bus(), eyedropper.PORTAL[0]))


def wait_until(test, seconds=5):
    context = GLib.MainContext.default()
    deadline = GLib.get_monotonic_time() + seconds * 1000000
    while not test() and GLib.get_monotonic_time() < deadline:
        context.iteration(False)
    return test()


def run(start):
    """Calls start(done) and waits for done's answer."""
    answers = []
    start(answers.append)
    wait_until(lambda: answers)
    return answers[0] if answers else "no answer"


@unittest.skipUnless(os.environ.get("DBUS_SESSION_BUS_ADDRESS"), "needs a session bus: run under dbus-run-session")
class Cinnamon(unittest.TestCase):

    def test_pick_color(self):
        service = FakeCinnamon(color=(0.2, 0.4, 0.6))
        try:
            color = run(lambda done: eyedropper.pick_plain(None, done))
        finally:
            service.close()
        self.assertEqual(color, "#336699")

    def test_cancelled_pick_is_none(self):
        service = FakeCinnamon(cancel=True)
        try:
            color = run(lambda done: eyedropper.pick_plain(None, done))
        finally:
            service.close()
        self.assertIsNone(color)

    def check_still(self, signature):
        service = FakeCinnamon(signature=signature)
        os.environ["XDG_RUNTIME_DIR"] = tempfile.mkdtemp()
        try:
            still = run(lambda done: eyedropper._cinnamon_still(eyedropper._bus(), None, done))
        finally:
            service.close()
        self.assertEqual((still.get_width(), still.get_height()), (4, 3))
        self.assertEqual(bytes(still.get_pixels()[:3]), b"\x11\x22\x33")
        method, args = service.calls[0]
        self.assertEqual(method, "Screenshot")
        self.assertFalse(args[0], "the still picture is taken without the pointer")
        path = args[1] if signature == "bsb" else args[2]
        self.assertFalse(os.path.exists(path), "the picture's file is removed")

    def test_still_picture_newer_cinnamon(self):
        self.check_still("bsb")

    def test_still_picture_older_cinnamon(self):
        self.check_still("bbs")


@unittest.skipUnless(os.environ.get("DBUS_SESSION_BUS_ADDRESS"), "needs a session bus: run under dbus-run-session")
class Portal(unittest.TestCase):
    """Where there's no Cinnamon (MATE, XFCE, GNOME on Wayland): the desktop portal."""

    def setUp(self):
        os.environ["XDG_RUNTIME_DIR"] = tempfile.mkdtemp()
        self.can_grab = eyedropper.can_grab
        self.show_loupe = eyedropper.show_loupe
        eyedropper.can_grab = lambda: False         # as on Wayland: the screen can't be read directly
        self.loupes = []
        eyedropper.show_loupe = lambda still, own_grab, done, region=False: self.loupes.append(still)

    def tearDown(self):
        eyedropper.can_grab = self.can_grab
        eyedropper.show_loupe = self.show_loupe

    def with_portal(self, start, **kwargs):
        portal = FakePortal(**kwargs)
        try:
            answer = run(start)
            wait_until(lambda: False, 0.1)          # anything asked after the answer is asked by now
        finally:
            portal.close()
        return answer, portal

    def test_pick_color(self):
        color, portal = self.with_portal(lambda done: eyedropper.pick_plain(None, done))
        self.assertEqual(color, "#336699")
        self.assertEqual(portal.methods(), ["PickColor"])

    def test_cancelled_pick_is_none(self):
        color, _portal = self.with_portal(lambda done: eyedropper.pick_plain(None, done), code=1)
        self.assertIsNone(color)

    def test_failed_pick_is_none(self):
        color, _portal = self.with_portal(lambda done: eyedropper.pick_plain(None, done), code=2)
        self.assertIsNone(color)

    def test_still_picture(self):
        (still, own_grab), portal = self.with_portal(
            lambda done: eyedropper.take_still(None, lambda still, own: done((still, own))))
        self.assertEqual((still.get_width(), still.get_height()), (4, 3))
        self.assertEqual(bytes(still.get_pixels()[:3]), b"\x44\x55\x66")
        self.assertFalse(own_grab)
        method, options = portal.calls[0]
        self.assertEqual(method, "Screenshot")
        self.assertFalse(options["interactive"], "no dialog to choose what to take")

    def test_pick_shows_the_loupe_over_the_still_picture(self):
        portal = FakePortal()
        try:
            eyedropper.pick(None, lambda color: None)
            wait_until(lambda: self.loupes)
        finally:
            portal.close()
        self.assertEqual(len(self.loupes), 1)
        self.assertEqual(portal.methods(), ["Screenshot"])

    def test_cancelled_still_picture_stops(self):
        """Saying no to the screenshot ends the pick: it doesn't go on to ask for a color another way."""
        color, portal = self.with_portal(lambda done: eyedropper.pick(None, done), code=1)
        self.assertIsNone(color)
        self.assertEqual(portal.methods(), ["Screenshot"])
        self.assertEqual(self.loupes, [])

    def test_cancelled_box_is_none_not_no_picture(self):
        box, portal = self.with_portal(lambda done: eyedropper.pick_region(None, done), code=1)
        self.assertIsNone(box, "None is cancelled; False would say no picture could be had")

    def test_failed_still_picture_picks_the_plain_way(self):
        """No picture (the backend can't take one): the portal's own color picker, without the loupe."""
        color, portal = self.with_portal(lambda done: eyedropper.pick(None, done), code=2)
        self.assertEqual(portal.methods(), ["Screenshot", "PickColor"])
        self.assertIsNone(color, "the fake fails PickColor too")

    def test_no_screenshots_at_all(self):
        box, _portal = self.with_portal(lambda done: eyedropper.pick_region(None, done), missing=True)
        self.assertIs(box, False)


@unittest.skipUnless(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"),
                     "needs a display: run under xvfb-run")
class Desktop(unittest.TestCase):
    """The loupe's sums: the still picture covers the whole desktop from its top left corner."""

    def setUp(self):
        self.monitors = eyedropper.monitors

    def tearDown(self):
        eyedropper.monitors = self.monitors

    def session(self, rectangles, size):
        def rectangle(x, y, width, height):
            r = Gdk.Rectangle()
            r.x, r.y, r.width, r.height = x, y, width, height
            return r
        eyedropper.monitors = lambda: [rectangle(*r) for r in rectangles]
        still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, *size)
        return eyedropper.LoupeSession(still, lambda answer: None)

    def test_one_monitor(self):
        session = self.session([(0, 0, 1920, 1080)], (1920, 1080))
        self.assertEqual((session.left, session.top, session.scale), (0, 0, 1.0))

    def test_hidpi_picture(self):
        session = self.session([(0, 0, 1920, 1080)], (3840, 2160))
        self.assertEqual(session.scale, 2.0)

    def test_monitor_to_the_left(self):
        session = self.session([(0, 0, 1920, 1080), (-1920, 0, 1920, 1080)], (3840, 1080))
        self.assertEqual((session.left, session.top, session.scale), (-1920, 0, 1.0))

    def test_monitor_above(self):
        session = self.session([(0, 0, 1920, 1080), (0, -1080, 1920, 1080)], (1920, 2160))
        self.assertEqual((session.left, session.top, session.scale), (0, -1080, 1.0))


if __name__ == "__main__":
    unittest.main()
