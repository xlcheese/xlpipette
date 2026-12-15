# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The xl-Pipette window: the color area and its switch on the left, with the swatch, the value box and
Recent under it; the sliders, the palette and the Pantry on the right."""

import os

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango

import areas
import colors
import config
import eyedropper
import menus
import palettes
import sliders
import swatches
from i18n import _

HERE = os.path.dirname(os.path.abspath(__file__))

CSS = b"""
.xl-step { min-width: 0; min-height: 0; padding: 1px 0; }
.xl-value { font-family: "Ubuntu Mono", monospace; padding-left: 6px; padding-right: 4px; }
.xl-format { padding-left: 6px; padding-right: 4px; }
.xl-format button { padding-left: 6px; padding-right: 4px; }
.xl-number { padding-left: 4px; padding-right: 4px; min-width: 0; }
.xl-heading { font-weight: bold; }
"""

VIEW_NAMES = {"triangle": _("Triangle: a hue ring and a saturation/value triangle"),
              "square": _("Square: a hue bar and a saturation/value square"),
              "spectrum": _("Spectrum: a brightness bar and a hue/saturation square"),
              "oklch": _("OKLCH: a lightness bar and a hue/chroma square, for even steps of color")}
FORMAT_NAMES = {"hex": _("Hex"), "rgb": "RGB", "hsl": "HSL", "oklch": "OKLCH"}
MODEL_NAMES = {"hsv": "HSV", "hsl": "HSL", "oklch": "OKLCH"}

style_ready = False


def set_up_style():
    global style_ready
    if style_ready:
        return
    Gtk.IconTheme.get_default().append_search_path(os.path.join(HERE, "icons"))
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    style_ready = True


def icon_button(icon, tip, flat=False, toggle=False):
    button = (Gtk.ToggleButton if toggle else Gtk.Button)(tooltip_text=tip)
    button.set_image(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.BUTTON))
    if flat:
        button.set_relief(Gtk.ReliefStyle.NONE)
    return button


def heading(text):
    label = Gtk.Label(label=text, xalign=0)
    label.get_style_context().add_class("xl-heading")
    return label


def linked(*widgets):
    box = Gtk.Box()
    box.get_style_context().add_class("linked")
    for widget in widgets:
        box.pack_start(widget, False, False, 0)
    return box


class PipetteWindow(Gtk.ApplicationWindow):

    def __init__(self, app, settings):
        super().__init__(application=app, title=config.APP_NAME, resizable=False)
        set_up_style()
        self.settings = settings
        self.state = colors.ColorState()
        start = colors.parse(settings["color"]) or colors.parse("#3465a4")
        self.state.set_parsed(start)
        self.format = settings["format"] if settings["format"] in colors.FORMATS else "hex"
        self.recent = [c for c in settings["recent"] if isinstance(c, str) and colors.parse(c)][:config.RECENT_COUNT]
        pantry = [c if isinstance(c, str) and colors.parse(c) else None for c in settings["pantry"]]
        self.pantry = (pantry + [None] * config.PANTRY_COUNT)[:config.PANTRY_COUNT]
        self.palette_id = settings["palette"] if settings["palette"] in palettes.BUILT_IN else "tango"
        self.model = settings["sliders"] if settings["sliders"] in sliders.MODELS else "hsv"
        self.model_before_oklch = self.model
        self.view = None
        self.syncing = False
        self.picking = False

        self.header = Gtk.HeaderBar(show_close_button=True, title=config.APP_NAME)
        self.header.set_decoration_layout(":minimize,close")
        self.set_titlebar(self.header)
        self.menus = menus.Menus(self, self.header)
        self.header.pack_start(self.menus.button)
        self.undo_button = icon_button("edit-undo-symbolic", _("Undo (Ctrl+Z)"), flat=True)
        self.redo_button = icon_button("edit-redo-symbolic", _("Redo (Ctrl+Shift+Z)"), flat=True)
        for button in (self.undo_button, self.redo_button):
            button.set_sensitive(False)     # palette edits come with the palettes
            button.set_focus_on_click(False)
            self.header.pack_start(button)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=12)
        columns = Gtk.Box(spacing=18)
        columns.pack_start(self.make_left(), False, False, 0)
        columns.pack_start(self.make_right(), True, True, 0)
        outer.pack_start(columns, True, True, 0)
        outer.pack_start(self.make_footer(), False, False, 0)
        self.add(outer)

        self.state.connect(self.on_color_changed)
        self.set_view(settings["view"] if settings["view"] in areas.VIEWS else "square")
        self.set_format(self.format)
        self.set_model(self.model)
        if settings["above"]:
            self.menus.set_active("above")
            self.set_keep_above(True)
        self.on_color_changed(None)
        for action in ("palette-new", "palette-duplicate", "palette-rename", "palette-delete", "palette-import",
                       "palette-export", "sort", "rack"):
            self.menus.set_sensitive(action, False)     # they come with the palettes
        self.connect("delete-event", self.on_delete)
        outer.show_all()
        self.header.show_all()

    # --- building the window

    def make_left(self):
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        column.set_size_request(areas.AREA_SIZE, -1)
        self.view_buttons = {}
        first = None
        for view in areas.VIEWS:
            button = Gtk.RadioButton.new_from_widget(first)
            button.set_mode(False)      # drawn as a button, not a round radio
            button.set_image(Gtk.Image.new_from_icon_name(f"xl-pipette-{view}-symbolic", Gtk.IconSize.BUTTON))
            accel = areas.VIEWS.index(view) + 1
            button.set_tooltip_text(f"{VIEW_NAMES[view]} (Ctrl+{accel})")
            button.get_accessible().set_name(VIEW_NAMES[view].split(":")[0])
            button.connect("toggled", self.on_view_button, view)
            first = first or button
            self.view_buttons[view] = button
        switch = linked(*self.view_buttons.values())
        switch.set_halign(Gtk.Align.CENTER)
        column.pack_start(switch, False, False, 0)

        self.area = areas.ColorArea(self.state)
        column.pack_start(self.area, False, False, 0)

        swatch_row = Gtk.Box(spacing=6)
        self.pick_button = icon_button("xl-pipette-pick-symbolic", _("Pick a color from the screen (Ctrl+D)"))
        self.pick_button.connect("clicked", lambda _b: self.do_action("pick"))
        swatch_row.pack_start(self.pick_button, False, False, 0)
        self.swatch = swatches.CurrentSwatch(self.state, lambda: self.do_action("back"))
        swatch_row.pack_start(self.swatch, True, True, 0)
        column.pack_start(swatch_row, False, False, 0)

        value_row = Gtk.Box(spacing=6)
        self.value_entry = Gtk.Entry(hexpand=True, width_chars=12, max_width_chars=12)
        self.value_entry.get_style_context().add_class("xl-value")
        self.value_entry.set_tooltip_text(_("Type or paste a color: #3465A4, rgb(…), hsl(…), oklch(…) or a name"))
        self.value_entry.get_accessible().set_name(_("Color value"))
        self.value_entry.connect("activate", lambda _e: self.read_value())
        self.value_entry.connect("focus-out-event", lambda *_a: self.read_value() and False)
        self.value_entry.connect("key-press-event", self.on_value_key)
        # The copy button is inside the box, so the box has room for the longest values
        self.value_entry.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY, "edit-copy-symbolic")
        self.value_entry.set_icon_tooltip_text(Gtk.EntryIconPosition.SECONDARY, _("Copy the value (Ctrl+C)"))
        self.value_entry.connect("icon-press", lambda *_a: self.do_action("copy"))
        value_row.pack_start(self.value_entry, True, True, 0)
        self.format_combo = Gtk.ComboBoxText(tooltip_text=_("How the value is written (Alt+1 to Alt+4)"))
        self.format_combo.get_style_context().add_class("xl-format")
        for fmt in colors.FORMATS:
            self.format_combo.append(fmt, FORMAT_NAMES[fmt])
        self.format_combo.connect("changed", lambda combo: self.set_format(combo.get_active_id()))
        value_row.pack_start(self.format_combo, False, False, 0)
        column.pack_start(value_row, False, False, 0)

        column.pack_start(heading(_("Recent")), False, False, 4)
        self.recent_grid = swatches.SwatchGrid(config.RECENT_COUNT, cell=44, gap=7, name=_("Recent colors"),
                                               on_use=self.use_swatch, on_menu=self.recent_menu, blanks=True)
        column.pack_start(self.recent_grid, False, False, 0)
        return column

    def make_right(self):
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.model_buttons = {}
        first = None
        for model in sliders.MODELS:
            button = Gtk.RadioButton.new_with_label_from_widget(first, MODEL_NAMES[model])
            button.set_mode(False)
            button.set_tooltip_text(_("Show the %s sliders") % MODEL_NAMES[model])
            button.connect("toggled", self.on_model_button, model)
            first = first or button
            self.model_buttons[model] = button
        switch = linked(*self.model_buttons.values())
        switch.set_halign(Gtk.Align.CENTER)
        column.pack_start(switch, False, False, 0)

        self.sliders = sliders.Sliders(self.state, alpha=True)
        column.pack_start(self.sliders, False, False, 0)

        palette_row = Gtk.Box(spacing=6, margin_top=6)
        palette_row.pack_start(heading(_("Palette")), False, False, 0)
        self.lock = Gtk.Image.new_from_icon_name("changes-prevent-symbolic", Gtk.IconSize.MENU)
        self.lock.set_tooltip_text(_("Built in: make a copy to change it"))
        palette_row.pack_start(self.lock, False, False, 0)
        self.palette_combo = Gtk.ComboBoxText()
        for key, (name, _colors) in palettes.BUILT_IN.items():
            self.palette_combo.append(key, _(name))
        self.palette_combo.connect("changed", lambda combo: self.set_palette(combo.get_active_id()))
        palette_row.pack_end(self.palette_combo, False, False, 0)
        self.rack_button = icon_button("xl-pipette-rack-symbolic", _("Palette Rack: see all your palettes (Ctrl+R)"))
        self.rack_button.set_sensitive(False)
        palette_row.pack_end(self.rack_button, False, False, 0)
        column.pack_start(palette_row, False, False, 0)

        self.palette_grid = swatches.SwatchGrid(palettes.COLUMNS, name=_("Palette"),
                                                on_use=self.use_swatch, on_menu=self.palette_menu)
        column.pack_start(self.palette_grid, False, False, 0)

        pantry_label = heading(_("Pantry"))
        pantry_label.set_tooltip_text(_("Pantry: colors you keep for later"))
        column.pack_start(pantry_label, False, False, 4)
        self.pantry_grid = swatches.SwatchGrid(palettes.COLUMNS, name=_("Pantry"), on_use=self.use_swatch,
                                               on_empty=self.fill_pantry, on_menu=self.pantry_menu)
        self.pantry_grid.set_colors(self.pantry, editable=True)
        column.pack_start(self.pantry_grid, False, False, 0)
        self.palette_combo.set_active_id(self.palette_id)
        self.set_palette(self.palette_id)
        self.recent_grid.set_colors(self.recent + [None] * (config.RECENT_COUNT - len(self.recent)))
        return column

    def make_footer(self):
        box = Gtk.Box(spacing=6)
        close = Gtk.Button.new_with_mnemonic(_("_Close"))
        close.connect("clicked", lambda _b: self.close())
        copy = Gtk.Button.new_with_mnemonic(_("C_opy"))
        copy.get_style_context().add_class("suggested-action")
        copy.set_tooltip_text(_("Copy the value (Ctrl+C)"))
        copy.connect("clicked", lambda _b: self.do_action("copy"))
        box.pack_end(copy, False, False, 0)
        box.pack_end(close, False, False, 0)
        return box

    # --- the color

    def on_color_changed(self, source):
        if source is not self.value_entry:
            self.show_value()
        current = self.state.hex.lower()
        for grid in (self.palette_grid, self.pantry_grid, self.recent_grid):
            grid.set_current(current)

    def show_value(self):
        text = self.state.value(self.format)
        if self.value_entry.get_text() != text:
            self.value_entry.set_text(text)
        self.value_entry.get_style_context().remove_class("error")

    def read_value(self):
        text = self.value_entry.get_text()
        if text.strip() == self.state.value(self.format):
            return False
        parsed = colors.parse(text)
        if parsed is None:
            self.value_entry.get_style_context().add_class("error")
            return False
        self.jump(parsed)       # and the box shows it again in the chosen format
        return False

    def on_value_key(self, entry, event):
        if event.keyval == Gdk.KEY_Escape and entry.get_text() != self.state.value(self.format):
            self.show_value()
            return True
        return False

    def jump(self, parsed, source=None):
        """A new color from elsewhere (a swatch, the screen, the clipboard, the value box): the color it
        replaces becomes the previous color, to go back to."""
        self.swatch.set_previous(self.state.rgb, self.state.alpha)
        self.state.set_parsed(parsed, source=source)

    def use_swatch(self, _index, color):
        parsed = colors.parse(color)
        if parsed:
            parsed["alpha"] = self.state.alpha if parsed["alpha"] == 1.0 else parsed["alpha"]
            self.jump(parsed)

    def add_recent(self):
        color = self.state.hex.lower()
        self.recent = [color] + [c for c in self.recent if c != color]
        self.recent = self.recent[:config.RECENT_COUNT]
        self.recent_grid.set_colors(self.recent + [None] * (config.RECENT_COUNT - len(self.recent)))
        self.recent_grid.set_current(color)

    # --- the switches

    def on_view_button(self, button, view):
        if button.get_active() and not self.syncing:
            self.set_view(view)

    def set_view(self, view):
        if view == self.view:
            return
        leaving_oklch = self.view == "oklch"
        self.view = view
        self.area.set_view(view)
        self.syncing = True
        self.view_buttons[view].set_active(True)
        self.syncing = False
        self.menus.set_active(f"view-{view}")
        # The OKLCH area goes with the OKLCH sliders; leaving it brings back the sliders used before
        if view == "oklch":
            if self.model != "oklch":
                self.model_before_oklch = self.model
            self.set_model("oklch")
        elif leaving_oklch:
            self.set_model(self.model_before_oklch)

    def on_model_button(self, button, model):
        if button.get_active() and not self.syncing:
            self.set_model(model)
            if self.view != "oklch":
                self.model_before_oklch = model

    def set_model(self, model):
        self.model = model
        self.sliders.set_model(model)
        self.syncing = True
        self.model_buttons[model].set_active(True)
        self.syncing = False
        self.menus.set_active(f"sliders-{model}")

    def set_format(self, fmt):
        if fmt not in colors.FORMATS:
            return
        self.format = fmt
        if self.format_combo.get_active_id() != fmt:
            self.format_combo.set_active_id(fmt)
        self.menus.set_active(f"format-{fmt}")
        self.show_value()

    def set_palette(self, key):
        if key not in palettes.BUILT_IN:
            return
        self.palette_id = key
        self.palette_grid.set_colors(palettes.BUILT_IN[key][1], editable=False)
        self.palette_grid.set_current(self.state.hex.lower())
        self.lock.set_visible(True)

    # --- swatch menus

    def popup(self, entries, event):
        menu = Gtk.Menu()
        for label, action in entries:
            if label is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            item = Gtk.MenuItem.new_with_mnemonic(label)
            if action is None:
                item.set_sensitive(False)
            else:
                item.connect("activate", lambda _i, a: a(), action)
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self, None)
        if event is not None:
            menu.popup_at_pointer(event)
        else:
            focus = self.get_focus()
            menu.popup_at_widget(focus or self, Gdk.Gravity.CENTER, Gdk.Gravity.NORTH_WEST, None)

    def copy_text(self, text):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(text, -1)

    def swatch_value(self, color):
        parsed = colors.parse(color)
        return colors.format_value(self.format, parsed["rgb"], parsed["alpha"],
                                   colors.rgb_to_oklch(*parsed["rgb"]) if self.format == "oklch" else None)

    def palette_menu(self, index, event):
        color = self.palette_grid.colors[index]
        if color is None:
            return
        self.popup([(_("_Use This Color"), lambda: self.use_swatch(index, color)),
                    (_("_Copy Its Value"), lambda: self.copy_text(self.swatch_value(color))),
                    (None, None),
                    (_("_Make an Editable Copy"), None)], event)

    def recent_menu(self, index, event):
        color = self.recent_grid.colors[index]
        if color is None:
            return
        self.popup([(_("_Use This Color"), lambda: self.use_swatch(index, color)),
                    (_("_Copy Its Value"), lambda: self.copy_text(self.swatch_value(color))),
                    (_("_Keep in the Pantry"), lambda: self.keep_in_pantry(color)),
                    (None, None),
                    (_("_Forget"), lambda: self.forget_recent(color))], event)

    def pantry_menu(self, index, event):
        color = self.pantry[index]
        current = _("_Replace with Current Color") if color else _("_Keep the Current Color Here")
        entries = []
        if color:
            entries += [(_("_Use This Color"), lambda: self.use_swatch(index, color)),
                        (_("_Copy Its Value"), lambda: self.copy_text(self.swatch_value(color)))]
        entries.append((current, lambda: self.fill_pantry(index)))
        if color:
            entries += [(None, None), (_("C_lear"), lambda: self.set_pantry(index, None))]
        self.popup(entries, event)

    def fill_pantry(self, index):
        self.set_pantry(index, self.state.hex.lower())

    def set_pantry(self, index, color):
        self.pantry[index] = color
        self.pantry_grid.set_colors(self.pantry)
        self.save()

    def keep_in_pantry(self, color):
        if color in self.pantry:
            return
        if None in self.pantry:
            self.set_pantry(self.pantry.index(None), color)
        else:
            self.pantry = self.pantry[1:] + [color]     # full: the oldest makes room
            self.set_pantry(len(self.pantry) - 1, color)

    def forget_recent(self, color):
        self.recent = [c for c in self.recent if c != color]
        self.recent_grid.set_colors(self.recent + [None] * (config.RECENT_COUNT - len(self.recent)))

    # --- the menus' actions

    def do_action(self, action):
        if action == "copy":
            self.copy_text(self.state.value(self.format))
            self.add_recent()
        elif action == "paste":
            Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).request_text(self.on_paste)
        elif action == "pick":
            self.pick_from_screen()
        elif action == "back":
            old_rgb, old_alpha = self.swatch.previous, self.swatch.previous_alpha
            self.swatch.set_previous(self.state.rgb, self.state.alpha)
            self.state.set_parsed({"rgb": old_rgb, "alpha": old_alpha})
        elif action.startswith("format-"):
            self.set_format(action[7:])
        elif action.startswith("view-"):
            self.set_view(action[5:])
        elif action.startswith("sliders-"):
            self.set_model(action[8:])
            if self.view != "oklch":
                self.model_before_oklch = self.model
        elif action == "above":
            self.set_keep_above(self.menus.items["above"].get_active())
        elif action == "pantry-clear":
            self.pantry = [None] * config.PANTRY_COUNT
            self.pantry_grid.set_colors(self.pantry)
        elif action == "shortcuts":
            self.show_shortcuts()
        elif action == "oklch-help":
            self.show_oklch_help()
        elif action == "about":
            self.show_about()

    def on_paste(self, _clipboard, text):
        parsed = colors.parse(text or "")
        if parsed is None:
            self.value_entry.set_text((text or "").strip()[:64])
            self.value_entry.get_style_context().add_class("error")
            return
        self.jump(parsed)
        self.add_recent()

    def pick_from_screen(self):
        if self.picking:
            return
        self.picking = True
        self.pick_button.set_sensitive(False)
        eyedropper.pick(self, self.on_picked)

    def on_picked(self, color):
        self.picking = False
        self.pick_button.set_sensitive(True)
        parsed = colors.parse(color) if color else None
        if parsed is None:
            return
        parsed["alpha"] = 1.0
        self.jump(parsed)
        self.add_recent()
        self.present()

    # --- keys

    def do_key_press_event(self, event):
        if self.menus.key(event):
            return True
        focus = self.get_focus()
        if isinstance(focus, Gtk.Entry):
            # The value box and the number boxes get their own editing keys (Ctrl+C copies the text chosen in
            # them, Ctrl+V pastes there) before the menus' shortcuts do
            mods = event.state & Gtk.accelerator_get_default_mod_mask()
            copy_without_selection = (mods == Gdk.ModifierType.CONTROL_MASK and
                                      Gdk.keyval_to_lower(event.keyval) == Gdk.KEY_c and
                                      not focus.get_selection_bounds())
            if not copy_without_selection and self.propagate_key_event(event):
                return True
        return Gtk.ApplicationWindow.do_key_press_event(self, event)

    # --- the Help menu

    def show_shortcuts(self):
        rows = [
            (_("Copy the value"), "Ctrl+C"), (_("Paste a color"), "Ctrl+V"),
            (_("Pick a color from the screen"), "Ctrl+D"),
            (_("Write the value as Hex, RGB, HSL or OKLCH"), "Alt+1 … Alt+4"),
            (_("Triangle, Square, Spectrum or OKLCH area"), "Ctrl+1 … Ctrl+4"),
            (_("Move the marker in the color area"), _("Arrow keys")),
            (_("Move it ten times as far"), _("Shift+Arrow keys")),
            (_("Change a slider"), _("Arrow keys, or scroll")),
            (_("Use a swatch"), _("Enter or Space")),
            (_("A swatch's menu"), _("Menu key or Shift+F10")),
            (_("Open the menu"), "F10"),
        ]
        dialog = Gtk.Dialog(title=_("Keyboard Shortcuts"), transient_for=self, modal=True)
        dialog.add_button(_("_Close"), Gtk.ResponseType.CLOSE)
        grid = Gtk.Grid(column_spacing=24, row_spacing=6, margin=12)
        for line, (what, keys) in enumerate(rows):
            grid.attach(Gtk.Label(label=what, xalign=0), 0, line, 1, 1)
            key = Gtk.Label(label=keys, xalign=0)
            key.get_style_context().add_class("dim-label")
            grid.attach(key, 1, line, 1, 1)
        dialog.get_content_area().add(grid)
        dialog.show_all()
        dialog.run()
        dialog.destroy()

    def show_oklch_help(self):
        text = _(
            "OKLCH describes a color the way people see it, with three numbers:\n\n"
            "• L, lightness, from 0% (black) to 100% (white)\n"
            "• C, chroma: how colorful it is, from 0 (gray) up to about 0.37\n"
            "• H, hue: the angle around the color wheel, from 0 to 360\n\n"
            "In HSV and HSL, a yellow and a blue with the same \"lightness\" don't look equally light. In OKLCH "
            "they do: change the hue and keep the lightness, and the new color looks just as light. That makes "
            "it good for sets of colors that belong together, such as the shades of a theme.\n\n"
            "Not every OKLCH color fits on the screen. In the OKLCH area, the faded part over the checkerboard "
            "is past what an ordinary (sRGB) screen can show. If you choose a color there, xl-Pipette keeps the "
            "chroma you asked for in the value, and shows the strongest color the screen has at that lightness "
            "and hue: the \"!\" on the swatch tells you so. Wide-gamut (Display P3) screens and CSS oklch() can "
            "use the chroma you asked for.")
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.INFO,
                                   buttons=Gtk.ButtonsType.CLOSE, text=_("What Is OKLCH?"))
        dialog.format_secondary_text(text)
        for label in dialog.get_message_area().get_children():
            if isinstance(label, Gtk.Label):
                label.set_max_width_chars(60)
        dialog.run()
        dialog.destroy()

    def show_about(self):
        dialog = Gtk.AboutDialog(transient_for=self, modal=True, program_name=config.APP_NAME,
                                 version=config.APP_VERSION, logo_icon_name=config.APP_ID,
                                 comments=_("Pick colors from anywhere on the screen, and keep them in palettes"),
                                 website=config.APP_WEBSITE, copyright=config.APP_COPYRIGHT,
                                 authors=config.APP_AUTHORS, license_type=Gtk.License.GPL_3_0)
        translators = _("translator-credits")       # the translators' names, in each translation
        if translators != "translator-credits":
            dialog.set_translator_credits(translators)
        dialog.add_credit_section(_("Thanks"), [config.APP_CREDIT])
        dialog.run()
        dialog.destroy()

    # --- closing

    def save(self):
        self.settings.update({
            "view": self.view, "sliders": self.model_before_oklch if self.view == "oklch" else self.model,
            "format": self.format, "color": colors.hex_of(self.state.rgb, self.state.alpha).lower(),
            "recent": self.recent, "pantry": self.pantry, "palette": self.palette_id,
            "above": self.menus.items["above"].get_active(),
        })
        config.save_settings(self.settings)

    def on_delete(self, *_args):
        self.menus.close()
        self.save()
        return False
