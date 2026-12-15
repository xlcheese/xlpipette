# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The palettes that come with xl-Pipette. They can't be changed, but each can be copied into a palette
of your own."""

from i18n import N_

COLUMNS = 9     # colors in each row of the palette grid

# The Tango palette, with a teal and a pink added so each row has nine colors: light, base and dark
# rows of each hue, then grays from black to white
TANGO = [
    "#ef2929", "#fcaf3e", "#fce94f", "#8ae234", "#5fd3bc", "#729fcf", "#ad7fa8", "#f49ac1", "#e9b96e",
    "#cc0000", "#f57900", "#edd400", "#73d216", "#1fa38c", "#3465a4", "#75507b", "#e0457b", "#c17d11",
    "#a40000", "#ce5c00", "#c4a000", "#4e9a06", "#11705f", "#204a87", "#5c3566", "#a8235a", "#8f5902",
    "#000000", "#2e3436", "#555753", "#6e706b", "#888a85", "#babdb6", "#d3d7cf", "#eeeeec", "#ffffff",
]

# 36 even steps from black to white
GRAYS = ["#%02x%02x%02x" % ((round(i * 255 / 35),) * 3) for i in range(36)]

BUILT_IN = {
    "tango": (N_("Tango"), TANGO),
    "grays": (N_("Grays"), GRAYS),
}
