# GitHub's Mac check: can xl-Pipette picture the screen? Saves what it got, smaller, in the folder given.
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "usr", "lib", "xl-pipette"))
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gtk  # noqa: E402

import eyedropper  # noqa: E402

out = sys.argv[1]
display = Gdk.Display.get_default()
for i in range(display.get_n_monitors()):
    monitor = display.get_monitor(i)
    g = monitor.get_geometry()
    print(f"monitor {i}: {g.x},{g.y} {g.width}x{g.height} scale {monitor.get_scale_factor()}")
print("may record:", eyedropper.mac_may_record())
still = eyedropper.mac_still()
if still is None:
    print("no picture")
    sys.exit(1)
print(f"picture: {still.get_width()}x{still.get_height()}")
small = still.scale_simple(still.get_width() // 2, still.get_height() // 2, GdkPixbuf.InterpType.BILINEAR)
small.savev(os.path.join(out, "still.png"), "png", [], [])
