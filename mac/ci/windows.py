# GitHub's Mac check: opens xl-Pipette's parts one after another from the source folder, and pictures the
# screen with each (the Buffet menu, the Palette Rack, the eyedropper's loupe and the Screen Grab's box),
# into the folder given. The loupe can't be clicked here, so each is closed after its picture.
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "usr", "lib", "xl-pipette"))
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

import config  # noqa: E402
import eyedropper  # noqa: E402
import xl_pipette  # noqa: E402
from window import PipetteWindow  # noqa: E402

OUT = sys.argv[1]
xl_pipette.mac_settings()
Gtk.IconTheme.get_default().append_search_path(os.path.join(xl_pipette.paths.SHARE, "icons"))
settings = config.load_settings()
settings["tips"] = False
window = PipetteWindow(None, settings)
window.set_position(Gtk.WindowPosition.CENTER)
window.show()
log = open(os.path.join(OUT, "windows.txt"), "w")


def shot(name):
    subprocess.run(["screencapture", "-x", os.path.join(OUT, name + ".png")])
    log.write(f"{name}\n")
    log.flush()


def loupe_windows():
    return [w for w in Gtk.Window.list_toplevels() if isinstance(w, eyedropper.LoupeWindow) and w.get_visible()]


steps = []


def step(seconds):
    def add(function):
        steps.append((seconds, function))
        return function
    return add


@step(3)
def buffet_open():
    window.menus.open()


@step(2)
def buffet_shot():
    shot("buffet")
    window.menus.close()


@step(1)
def rack_open():
    window.do_action("rack")


@step(3)
def rack_shot():
    shot("rack")
    window.do_action("rack")


@step(1)
def pick():
    eyedropper.pick(window, lambda color: log.write(f"picked {color}\n"))


@step(3)
def pick_shot():
    """The loupe, after it settles."""
    found = loupe_windows()
    log.write(f"loupe windows: {len(found)}\n")
    for w in found:
        log.write(f"  at {w.get_position()} size {w.get_size()} active {w.is_active()} "
                  f"focus {w.has_toplevel_focus()}\n")
    shot("loupe")
    for w in found:
        w.session.end(None)


@step(1)
def region():
    eyedropper.pick_region(window, lambda pixbuf: log.write(f"region {pixbuf}\n"))


@step(3)
def region_shot():
    found = loupe_windows()
    for w in found:
        session = w.session
        session.move_to(200 * session.scale, 150 * session.scale)
        session.anchor = session.point
        session.move_to(600 * session.scale, 450 * session.scale)
        session.corner = session.point
        w.queue_draw()
    GLib.timeout_add(500, lambda: (shot("region"), [w.session.end(None) for w in found], False)[-1])


@step(2)
def done():
    log.close()
    Gtk.main_quit()


def run(index=0):
    if index < len(steps):
        seconds, function = steps[index]

        def go():
            try:
                function()
            except Exception as error:      # noqa: BLE001 - keep going, and say what failed
                log.write(f"{function.__name__} failed: {error!r}\n")
            run(index + 1)
            return False
        GLib.timeout_add(seconds * 1000, go)


run()
GLib.timeout_add(90 * 1000, Gtk.main_quit)
Gtk.main()
