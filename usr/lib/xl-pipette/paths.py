# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Where xl-Pipette's files are, and which system it runs on.

HERE is the program's folder (its icons are in HERE/icons); SHARE is share/, two folders up: the
translations and the app icon. In the source folder that is usr/lib/xl-pipette and usr/share, once
installed /usr/lib/xl-pipette and /usr/share, and in the Mac app (made by PyInstaller, see mac/) the same
two folders inside the bundle."""
import os
import sys

MAC = sys.platform == "darwin"

if getattr(sys, "frozen", False):           # the Mac app: its files are inside the bundle
    HERE = os.path.join(sys._MEIPASS, "lib", "xl-pipette")
else:
    HERE = os.path.dirname(os.path.abspath(__file__))
SHARE = os.path.normpath(os.path.join(HERE, "..", "..", "share"))
