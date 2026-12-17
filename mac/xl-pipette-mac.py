# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE, and the Mac.
# Copyright (C) 2026 Wesley Hayslip
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Mac app's start: PyInstaller makes xl-Pipette.app from this (see xl-pipette.spec)."""
import sys

import xl_pipette

sys.exit(xl_pipette.main(sys.argv))
