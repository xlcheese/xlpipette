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

import colors
import config
import paths
from i18n import _
from window import PipetteWindow


class PipetteApplication(Gtk.Application):
    """Each start is its own program, so a program that asks for a color gets its own window and answer."""

    def __init__(self, options):
        super().__init__(application_id=config.APP_ID, flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.options = options
        self.exit_code = 0

    def do_activate(self):
        options = self.options
        if options.mode == "standard":
            window = PipetteWindow(self, config.load_settings(), color=options.color, title=options.title)
            if paths.MAC:       # not at the top left, under the menu bar
                window.set_position(Gtk.WindowPosition.CENTER)
            window.present()
            window.tips.at_start()      # only here: never when another program asks for a color
            return
        else:
            window = PipetteWindow(self, config.load_settings(), mode=options.mode, title=options.title,
                                   color=options.color, alpha=options.alpha, live=options.live,
                                   out_format=options.format, on_done=self.answer)
            window.set_position(Gtk.WindowPosition.CENTER)
        window.present()

    def answer(self, value, live=False):
        """The chosen color on standard output: exit 0. Cancelled: nothing, exit 1. With --live, each change
        as well, one per line."""
        if value is not None:
            try:
                print(value, flush=True)
            except (BrokenPipeError, OSError):
                pass        # the program that asked has gone
        if not live:
            self.exit_code = 0 if value is not None else 1


def parse_arguments(argv):
    import argparse
    parser = argparse.ArgumentParser(
        prog="xl-pipette",
        description=_("Pick a color. Run by another program (with --color or --title), it prints the chosen "
                      "color and exits with 0, or prints nothing and exits with 1 when cancelled."))
    parser.add_argument("--color", metavar=_("COLOR"),
                        help=_("the color to start with: #rrggbb, rgb(…), hsl(…), oklch(…) or a CSS name"))
    parser.add_argument("--title", metavar=_("TITLE"), help=_("the window's title, such as \"Accent color\""))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--helper", dest="mode", action="store_const", const="helper",
                       help=_("the picker another program asks for: palettes, no sliders, Cancel and Select "
                              "(the default with --color or --title)"))
    modes.add_argument("--barebones", dest="mode", action="store_const", const="barebones",
                       help=_("only the color area and the value, with Cancel and Select"))
    modes.add_argument("--standard", dest="mode", action="store_const", const="standard",
                       help=_("everything, with nothing printed (the default on its own)"))
    parser.add_argument("--alpha", action="store_true", help=_("with an Alpha slider: #rrggbbaa when not opaque"))
    parser.add_argument("--live", action="store_true", help=_("print each change too, one per line"))
    parser.add_argument("--format", choices=("hex", "rgb", "hsl", "oklch"), default="hex",
                        help=_("how to print the color (default: hex, #rrggbb)"))
    parser.add_argument("--version", action="version", version=f"{config.APP_NAME} {config.APP_VERSION}")
    options = parser.parse_args(argv)
    if options.mode is None:
        asked = options.color or options.title or options.live or options.alpha
        options.mode = "helper" if asked else "standard"
    if options.color is not None:
        parsed = colors.parse(options.color)
        if parsed is None:
            parser.error(_("not a color: %s") % options.color)
        options.color = parsed
    return options


def mac_settings():
    """On a Mac: the window's buttons on the left, as there, and the dark theme in Dark Mode."""
    import subprocess
    settings = Gtk.Settings.get_default()
    settings.set_property("gtk-decoration-layout", "close,minimize,maximize:")
    try:
        style = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True,
                               text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        style = ""
    settings.set_property("gtk-application-prefer-dark-theme", style == "Dark")


def main(argv):
    options = parse_arguments(argv[1:])
    GLib.set_prgname("xl-pipette")          # the window's class matches the .desktop file,
    Gdk.set_program_class("xl-pipette")     # so the panel groups the window with its menu entry
    GLib.set_application_name(config.APP_NAME)
    # the icon is installed under the app's ID; from the source folder, it's in usr/share/icons
    Gtk.IconTheme.get_default().append_search_path(os.path.join(paths.SHARE, "icons"))
    Gtk.Window.set_default_icon_name(config.APP_ID)
    if paths.MAC:
        mac_settings()
    app = PipetteApplication(options)
    app.run(argv[:1])
    return app.exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
