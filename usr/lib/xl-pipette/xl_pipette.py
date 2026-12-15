# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE, on X11 and Wayland.

Start it with "python3 xl_pipette.py", or "xl-pipette" once it is installed."""
import os
import sys

# The Buffet menu places its pop-ups itself on the screen, which Wayland doesn't let a program do. So on a
# Wayland desktop, run through XWayland (X11), as xl-Calculator and Buffet Menu do; on Wayland itself only if
# there's no XWayland (no DISPLAY). GTK chooses when Gdk is first imported, so this comes before any gi
# import. It's taken back right after, so the programs xl-Pipette starts choose for themselves. (Picking a
# color from the screen doesn't depend on it: see eyedropper.py.)
CHOOSING_X11 = "GDK_BACKEND" not in os.environ and bool(os.environ.get("DISPLAY"))
if CHOOSING_X11:
    os.environ["GDK_BACKEND"] = "x11"

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

if CHOOSING_X11:
    del os.environ["GDK_BACKEND"]

import config
from window import PipetteWindow


class PipetteApplication(Gtk.Application):
    """Each start is its own program, so a program that asks for a color gets its own window and answer."""

    def __init__(self):
        super().__init__(application_id=config.APP_ID, flags=Gio.ApplicationFlags.NON_UNIQUE)

    def do_activate(self):
        PipetteWindow(self, config.load_settings()).present()


def main(argv):
    if "--version" in argv[1:]:
        print(f"{config.APP_NAME} {config.APP_VERSION}")
        return 0
    GLib.set_prgname("xl-pipette")          # the window's class matches the .desktop file,
    Gdk.set_program_class("xl-pipette")     # so the panel groups the window with its menu entry
    GLib.set_application_name(config.APP_NAME)
    # the icon is installed under the app's ID; from the source folder, it's in usr/share/icons
    Gtk.IconTheme.get_default().append_search_path(
        os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "share", "icons")))
    Gtk.Window.set_default_icon_name(config.APP_ID)
    return PipetteApplication().run(argv[:1])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
