# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Where xl-Pipette keeps its settings, and facts about the program."""
import json
import os

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib

from i18n import _

CONFIG_DIR = os.path.join(GLib.get_user_config_dir(), "xl-pipette")     # ~/.config/xl-pipette
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")

APP_ID = "io.github.xlcheese.XlPipette"     # also the name of the .desktop and metainfo files
APP_NAME = "xl-Pipette"
APP_VERSION = "0.1.1"
APP_WEBSITE = "https://github.com/xlcheese/xlpipette"
APP_AUTHORS = ["Wesley Hayslip"]
APP_COPYRIGHT = "Copyright © 2026 Wesley Hayslip"
TIP_URL = "https://www.paypal.com/donate/?hosted_button_id=SDDYDENKXPCWN"   # About: a tip for the author ("" hides it)
APP_CREDIT = _("Developed with the help of Claude, an AI assistant by Anthropic")

RECENT_COUNT = 6        # colors in the Recent row
PANTRY_COUNT = 12       # slots in the Pantry: one row

DEFAULTS = {
    "view": "square",           # the color area: triangle, square, spectrum or oklch
    "sliders": "hsv",           # hsv, hsl or oklch
    "format": "hex",            # the value box: hex, rgb, hsl or oklch
    "color": "#3465a4",         # the color it had when last closed
    "recent": [],
    "pantry": [None] * PANTRY_COUNT,
    "palette": "tango",
    "my_palettes": ["tango", "grays", "gruvbox", "material"],   # the picker's list: yours and the starred
    "recent_palettes": [],      # the palettes shown lately, newest first
    "against": "#ffffff",       # Contrast: the background color
    "rack_size": [],            # the Palette Rack's width and height, once it has been opened
    "rack_page": "mine",        # the Rack's page: mine (My Palettes) or library (the Extended Library)
    "picture_folder": "",       # Palette from a Picture: the folder an image was last opened from
    "picture_threshold": 20,    # and its Threshold, 0 to 100
    "tips": True,               # a tip when the picker starts, until each has been seen once
    "tip_next": 0,              # the next tip to show
}


def load_settings():
    """The saved settings, each checked against its default's type: a missing or odd one is the default."""
    settings = json.loads(json.dumps(DEFAULTS))
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as file:
            saved = json.load(file)
    except (OSError, ValueError):
        return settings
    if isinstance(saved, dict):
        for key, default in DEFAULTS.items():
            if key in saved and isinstance(saved[key], type(default)):
                settings[key] = saved[key]
        if "my_palettes" not in saved and isinstance(saved.get("favorites"), list):
            settings["my_palettes"] = saved["favorites"]    # the favorites of version 0.1's first builds
    return settings


def save_settings(settings):
    """Saves to a new file first and then swaps it in, so a crash can't leave half a file."""
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        temporary = SETTINGS_FILE + ".new"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=1)
        os.replace(temporary, SETTINGS_FILE)
    except OSError as error:
        print(f"Couldn't save the settings in {SETTINGS_FILE}: {error}")
