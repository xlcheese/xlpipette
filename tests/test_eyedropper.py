# xl-Pipette tests: picking from the screen, against a fake Cinnamon screenshot service.
# Run with a session bus of its own:  dbus-run-session -- python3 -m unittest tests.test_eyedropper
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))

import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib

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


if __name__ == "__main__":
    unittest.main()
