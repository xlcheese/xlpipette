# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Translations (gettext): _() for text people see, N_() for names translated when shown."""
import gettext
import locale
import os

import paths


# Translations: share/locale/<language>/LC_MESSAGES/xl-pipette.mo (see paths.py). That is
# /usr/share/locale once installed, and usr/share/locale in the source folder after "make".
TEXT_DOMAIN = "xl-pipette"


def _mac_languages():
    """An app opened from the Finder gets no LANG: the languages chosen in System Settings, for gettext."""
    import subprocess
    try:
        listed = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLanguages"], capture_output=True,
                                text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return
    # ( "de-DE", "en-US" ): de_DE, de, en_US, en; Brazilian Portuguese is pt-BR
    names = []
    for item in listed.replace("(", "").replace(")", "").split(","):
        code = item.strip().strip('"').replace("-", "_")
        if code:
            names += [code, code.split("_")[0]]
    if names:
        os.environ["LANGUAGE"] = ":".join(dict.fromkeys(names))


if paths.MAC and not any(os.environ.get(name) for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")):
    _mac_languages()
LOCALE_DIR = os.path.join(paths.SHARE, "locale")
try:
    locale.setlocale(locale.LC_ALL, "")
except locale.Error:
    pass
gettext.bindtextdomain(TEXT_DOMAIN, LOCALE_DIR)
gettext.textdomain(TEXT_DOMAIN)
# Looked up once: gettext.gettext() looks for the files again for each piece of text
_translation = gettext.translation(TEXT_DOMAIN, LOCALE_DIR, fallback=True)
_ = _translation.gettext
ngettext = _translation.ngettext    # for text with a number in it: "1 day", "3 days"


def keys(text):
    """Keyboard shortcuts written in the code, not translated, such as "Ctrl+G": as they read here."""
    return text


if paths.MAC:
    import re

    # On a Mac, shortcuts read the Mac's way: Ctrl+Shift+D is ⇧⌘D (the menus' ⌘ is GTK's "primary" key),
    # and the Ctrl held to copy a dragged color is ⌥ Option. In every language: German writes Strg and
    # Umschalt, Spanish Mayús, French Maj, Italian Maiusc.
    _MODIFIERS = {"ctrl": "⌘", "strg": "⌘", "shift": "⇧", "umschalt": "⇧", "mayús": "⇧", "maj": "⇧",
                  "maiusc": "⇧", "alt": "⌥"}
    _ORDER = "⌥⇧⌘"
    _SHORTCUT = re.compile(r"\b((?:(?:Ctrl|Strg|Shift|Umschalt|Mayús|Maj|Maiusc|Alt)\+)+)(\w+|\S)")
    _HELD = re.compile(r"\b(?:Ctrl|Strg)\b(?!\+)")

    def mac_keys(text):
        def shortcut(match):
            held = {_MODIFIERS[word.lower()] for word in match.group(1).split("+") if word}
            key = match.group(2)
            # ⇧⌘D and ⇧F10, but ⇧ Arrow keys
            return "".join(k for k in _ORDER if k in held) + (" " if len(key) > 3 else "") + key
        return _HELD.sub("⌥ Option", _SHORTCUT.sub(shortcut, text))

    def _(text):
        return mac_keys(_translation.gettext(text))

    def ngettext(one, many, count):
        return mac_keys(_translation.ngettext(one, many, count))

    keys = mac_keys


def N_(text):
    """Marks text for translation where it is also used as a name in the code (a view, a
    format, a palette); it is translated with _() only when shown."""
    return text


