# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The menus, shown as a Buffet menu (buffet.py): every menu at once, from the button at the left of
the header bar.

The menus are built as an ordinary menu bar that is never shown. The Buffet menu is made from its
items each time it opens, so it always shows the chosen format and the greyed-out items.
The menu bar's items do the work, and their keyboard shortcuts work while it's hidden."""

import os

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

import buffet
from i18n import _

style_ready = False


# Each menu: its title, then its items as (action, label, shortcut, kind[, group]). kind is "item", "check",
# "radio" (with the group's name), "sub" (with a list of items in place of the shortcut) or "sep".
def menu_layout():
    return [
        (_("_Color"), [
            ("copy", _("_Copy"), "<Primary>c", "item"),
            ("paste", _("_Paste"), "<Primary>v", "item"),
            ("pick", _("Pick from _Screen"), "<Primary>d", "item"),
            ("back", _("_Back to Previous"), None, "item"),
            (None, None, None, "sep"),
            ("format-hex", _("He_x"), "<Alt>1", "radio", "format"),
            ("format-rgb", _("_RGB"), "<Alt>2", "radio", "format"),
            ("format-hsl", _("_HSL"), "<Alt>3", "radio", "format"),
            ("format-oklch", _("_OKLCH"), "<Alt>4", "radio", "format"),
        ]),
        (_("_Palette"), [
            ("palette-new", _("_New Palette…"), "<Primary>n", "item"),
            ("palette-generate", _("_Generate a Palette…"), "<Primary>g", "item"),
            ("palette-image", _("Palette _from an Image…"), None, "item"),
            ("palette-screen", _("Palette from a Screen Selec_tion…"), "<Primary><Shift>d", "item"),
            ("palette-duplicate", _("_Duplicate"), None, "item"),
            ("palette-rename", _("_Rename…"), "F2", "item"),
            ("palette-delete", _("De_lete"), None, "item"),
            ("palette-mine", _("In _My Palettes"), None, "check"),
            (None, None, None, "sep"),
            ("palette-import", _("_Import GIMP Palette…"), "<Primary>o", "item"),
            ("palette-export", _("_Export Palette…"), "<Primary><Shift>s", "item"),
            (None, None, None, "sep"),
            ("sort", _("_Sort Colors"), [
                ("sort-hue", _("By _Hue"), None, "item"),
                ("sort-lightness", _("By _Lightness"), None, "item"),
                ("sort-chroma", _("By _Chroma"), None, "item"),
                ("sort-reverse", _("_Reverse"), None, "item"),
            ], "sub"),
            ("pantry-clear", _("_Clear Pantry"), None, "item"),
            (None, None, None, "sep"),
            ("rack", _("Palette R_ack"), "<Primary>r", "item"),
        ]),
        (_("_Help"), [
            ("tips", _("_Tips"), None, "item"),
            ("shortcuts", _("_Keyboard Shortcuts"), None, "item"),
            ("oklch-help", _("What Is _OKLCH?"), None, "item"),
            (None, None, None, "sep"),
            ("about", _("_About xl-Pipette"), None, "item"),
        ]),
    ]


# Shortcuts with no menu item: the color areas and the sliders have their own buttons in the window
# (and Always on Top is in the window menu, from the title bar)
SHORTCUTS = [("view-triangle", "<Primary>1"), ("view-square", "<Primary>2"), ("view-spectrum", "<Primary>3"),
             ("view-oklch", "<Primary>4")]


def access_key(label):
    index = label.find("_")
    return label[index + 1].lower() if 0 <= index < len(label) - 1 else None


class Menus:
    """Builds the hidden menu bar and the Buffet button, for the window, which has a do_action(name)
    method and gets a header bar.

    self.items: each action's menu item, so the window can grey one out or tick it."""

    def __init__(self, window, header):
        global style_ready
        if not style_ready:
            buffet.set_up_style()
            style_ready = True
        self.window = window
        self.header = header
        self.items = {}
        self.syncing = False    # set_active() on a radio item activates it, as choosing it would
        self.accels = Gtk.AccelGroup()
        self.menubar = Gtk.MenuBar()
        groups = {}
        for title, entries in menu_layout():
            top = Gtk.MenuItem.new_with_mnemonic(title)
            top.set_submenu(self.build(entries, groups))
            self.menubar.append(top)
        self.menubar.show_all()     # its items; the bar itself is never shown
        self.menubar.hide()
        self.menubar.set_no_show_all(True)
        for action, accel in SHORTCUTS:
            key, mods = Gtk.accelerator_parse(accel)
            self.accels.connect(key, mods, 0, lambda *_a, action=action: self.window.do_action(action) or True)
        window.add_accel_group(self.accels)

        self.button = Gtk.ToggleButton(tooltip_text=_("Menu (F10)"), focus_on_click=False)
        self.button.set_image(Gtk.Image.new_from_icon_name("buffet-menu-symbolic", Gtk.IconSize.BUTTON))
        self.button.connect("toggled", self.on_toggled)
        self.buffet = None
        self.buffet_items = {}
        self.buffet_shape = None

    def build(self, entries, groups):
        menu = Gtk.Menu()
        for action, label, accel, kind, *rest in entries:
            if kind == "sep":
                menu.append(Gtk.SeparatorMenuItem())
                continue
            if kind == "sub":
                item = Gtk.MenuItem.new_with_mnemonic(label)
                item.set_submenu(self.build(accel, groups))
                menu.append(item)
                self.items[action] = item
                continue
            if kind == "radio":
                group = rest[0]
                item = Gtk.RadioMenuItem.new_with_mnemonic_from_widget(groups.get(group), label)
                groups.setdefault(group, item)
                item.connect("toggled", self.on_radio, action)
            elif kind == "check":
                item = Gtk.CheckMenuItem.new_with_mnemonic(label)
                item.connect("toggled", self.on_check, action)
            else:
                item = Gtk.MenuItem.new_with_mnemonic(label)
                item.connect("activate", lambda _item, name: self.window.do_action(name), action)
            item.accel = accel
            if accel:
                # GTK ignores the shortcuts of a hidden menu bar's items: each is the window's own shortcut
                key, mods = Gtk.accelerator_parse(accel)
                self.accels.connect(key, mods, Gtk.AccelFlags.VISIBLE, self.shortcut_runner(item))
            menu.append(item)
            self.items[action] = item
        return menu

    @staticmethod
    def shortcut_runner(item):
        def run(_group, _window, _key, _mods):
            if item.get_sensitive():
                item.activate()
                return True
            return False
        return run

    def on_radio(self, item, action):
        if item.get_active() and not self.syncing:
            self.window.do_action(action)

    def on_check(self, item, action):
        if not self.syncing:
            self.window.do_action(action)

    def set_active(self, action, active=True):
        """Ticks a radio or check item without running its action."""
        item = self.items.get(action)
        if item is not None and item.get_active() != active:
            self.syncing = True
            item.set_active(active)
            self.syncing = False

    def set_sensitive(self, action, sensitive):
        item = self.items.get(action)
        if item is not None:
            item.set_sensitive(sensitive)

    # --- the Buffet menu, made from the menu bar

    def entries(self, menu, path, items, disabled):
        entries = []
        for item in menu.get_children():
            if not item.get_visible():
                continue
            if isinstance(item, Gtk.SeparatorMenuItem):
                if entries and entries[-1] != ("sep",):
                    entries.append(("sep",))
                continue
            label = item.get_label()
            if item.get_submenu():
                entries.append(("sub", label, self.entries(item.get_submenu(), path + [buffet.plain(label)],
                                                           items, disabled)))
                continue
            accel = getattr(item, "accel", None)
            if isinstance(item, Gtk.RadioMenuItem):
                entries.append(("radio", label, accel, item.get_active()))
            elif isinstance(item, Gtk.CheckMenuItem):
                entries.append(("check", label, accel, item.get_active()))
            else:
                entries.append(("item", label, accel))
            item_path = " → ".join(path + [buffet.plain(label)])
            items[item_path] = item
            if not item.get_sensitive():
                disabled.add(item_path)
        while entries and entries[-1] == ("sep",):
            entries.pop()
        return entries

    def refresh(self):
        menus, items, disabled = [], {}, set()
        for top in self.menubar.get_children():
            title = top.get_label()
            menus.append((title, self.entries(top.get_submenu(), [buffet.plain(title)], items, disabled)))
        shape = (menus, sorted(disabled))
        if self.buffet is not None and shape == self.buffet_shape:
            return
        if self.buffet is not None:
            for popup in [self.buffet.popup] + self.buffet.sub_popups:
                popup.destroy()
        self.buffet = buffet.BuffetMenu(self.button, self.header, menus, self.on_chosen, lambda: None)
        self.buffet.align_left = True
        self.buffet.set_layout(buffet.LAYOUT_FIXED, 3)
        self.buffet.set_width(buffet.WIDTH_WINDOW)
        self.buffet.set_no_room(buffet.NO_ROOM_MOVE)
        self.buffet.set_rows(buffet.ROWS_LINED)
        self.buffet.set_shortcuts(buffet.SHORTCUTS_SHOW)
        self.buffet.set_disabled(disabled)
        self.buffet_items = items
        self.buffet_shape = shape

    def open(self, keyboard=False, keyval=None):
        self.refresh()
        column = None
        if keyval is not None:
            column = next((c for c in self.buffet.columns if c.matches(keyval)), None)
            if column is None:
                return False
        self.buffet.open(keyboard=keyboard, column=column)
        return True

    def close(self):
        if self.buffet is not None:
            self.buffet.close()

    def on_toggled(self, button):
        if button.get_active():
            if self.buffet is None or not self.buffet.is_open:
                self.open()
        else:
            self.close()

    def on_chosen(self, path, _accel):
        item = self.buffet_items.get(path)
        if item is None:
            return
        if isinstance(item, Gtk.RadioMenuItem) and item.get_active():
            return
        GLib.idle_add(lambda: item.activate() and False)    # once the menu has closed

    def key(self, event):
        """F10, or Alt and a menu's letter, opens the Buffet menu, as they would open a menu bar."""
        mods = event.state & Gtk.accelerator_get_default_mod_mask()
        if event.keyval == Gdk.KEY_F10 and not mods:
            return self.open(keyboard=True)
        if mods == Gdk.ModifierType.MOD1_MASK and Gdk.keyval_to_unicode(event.keyval) and \
                chr(Gdk.keyval_to_unicode(event.keyval)).isalpha():
            return self.open(keyboard=True, keyval=event.keyval)
        return False


def wayland_session():
    """Whether xl-Pipette is on a Wayland desktop."""
    display = os.environ.get("WAYLAND_DISPLAY")
    if not display:
        return False
    if not os.path.isabs(display):
        display = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), display)
    return os.path.exists(display)
