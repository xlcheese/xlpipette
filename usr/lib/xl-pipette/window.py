# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The xl-Pipette window: the color area and its switch on the left, with the swatch, the value box and
Recent and Contrast under it; the sliders, the palette and the Pantry on the right."""

import os

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango

import areas
import colors
import config
import contrast
import dnd
import eyedropper
import menus
import names
import palettes
import paths
import generate
import picture
import rack
import sliders
import swatches
import switcher
import tips
from i18n import _, keys, ngettext

HERE = paths.HERE

def primary_only(display, state):
    """Whether the shortcut key alone is held: Ctrl, or ⌘ on a Mac (where ⌘ sets two modifiers at once)."""
    primary = Gdk.Keymap.get_for_display(display).get_modifier_mask(Gdk.ModifierIntent.PRIMARY_ACCELERATOR)
    others = (Gtk.accelerator_get_default_mod_mask() | primary) & ~primary
    if paths.MAC:
        others &= ~(Gdk.ModifierType.META_MASK | Gdk.ModifierType.MOD2_MASK)
    return bool(state & primary) and not state & others


CSS = b"""
.xl-step { min-width: 0; min-height: 0; padding: 1px 0; }
.xl-spin { min-width: 0; min-height: 0; padding: 0 3px; border-radius: 0; }
.linked.vertical > .xl-spin:first-child { border-top-left-radius: 4px; border-top-right-radius: 4px; }
.linked.vertical > .xl-spin:last-child { border-bottom-left-radius: 4px; border-bottom-right-radius: 4px; }
.xl-value { font-family: "Ubuntu Mono", monospace; padding-left: 6px; padding-right: 4px; }
.xl-format { padding-left: 6px; padding-right: 4px; }
.xl-format button { padding-left: 6px; padding-right: 4px; }
.xl-number { padding-left: 4px; padding-right: 4px; min-width: 0; }
.xl-heading { font-weight: bold; }
.xl-ratio { font-weight: bold; font-size: 15pt; }
.xl-mark { border-radius: 4px; padding: 1px 6px; font-size: 8.5pt; font-weight: bold; }
.xl-pass { background-color: #4e9a06; color: #ffffff; }
.xl-fail { background-color: alpha(@theme_fg_color, 0.10); color: alpha(@theme_fg_color, 0.6); }
.xl-chip { padding: 3px 5px; min-height: 0; }
.xl-badge { background-color: @theme_selected_bg_color; color: @theme_selected_fg_color; border-radius: 8px;
            padding: 0 7px; font-size: 8.5pt; }
.xl-small { font-size: 9pt; }
.xl-tip-title { font-weight: bold; font-size: 11pt; }
.xl-starred { color: #e5a50a; }
.xl-palette-button { padding-left: 6px; padding-right: 4px; }
"""

VIEW_NAMES = {"triangle": _("Triangle: a hue ring and a saturation/value triangle"),
              "square": _("Square: a hue bar and a saturation/value square"),
              "spectrum": _("Spectrum: a brightness bar and a hue/saturation square"),
              "oklch": _("OKLCH: a lightness bar and a hue/chroma square, for even steps of color")}
FORMAT_NAMES = {"hex": _("Hex"), "rgb": "RGB", "hsl": "HSL", "oklch": "OKLCH"}
MODEL_NAMES = {"hsv": "HSV", "hsl": "HSL", "oklch": "OKLCH"}

HIDE_DELAY_MS = 300     # before picturing the screen: for the hidden windows to go
RECENT_PALETTES = 3     # palettes shown lately, at the top of the switcher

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

    def __init__(self, app, settings, mode="standard", title=None, color=None, alpha=None, live=False,
                 out_format="hex", on_done=None):
        """mode: "standard", everything; "helper", for a program that asks for a color (no sliders, with
        Cancel and Select); "barebones", the color area and the value only. In helper and barebones modes,
        on_done(value) is called with the chosen color as out_format, or None when cancelled; live: also each
        change, as on_done(value, live=True). alpha: whether the color has an Alpha slider (always in standard
        mode)."""
        super().__init__(application=app, title=title or config.APP_NAME, resizable=False)
        set_up_style()
        self.mode = mode
        self.standard = mode == "standard"
        self.alpha_on = True if self.standard else bool(alpha)
        self.live = False           # set at the end: only changes are sent, not the color it starts with
        self.out_format = out_format
        self.on_done = on_done
        self.finished = False
        self.live_pending = False
        self.settings = settings
        self.state = colors.ColorState()
        start = color or colors.parse(settings["color"]) or colors.parse("#3465a4")
        if not self.alpha_on:
            start = dict(start, alpha=1.0)
        self.state.set_parsed(start)
        self.format = settings["format"] if settings["format"] in colors.FORMATS else "hex"
        dnd.text_of = self.value_of     # a dragged color carries its value as text in this format
        self.recent = [c for c in settings["recent"] if isinstance(c, str) and colors.parse(c)][:config.RECENT_COUNT]
        pantry = [c if isinstance(c, str) and colors.parse(c) else None for c in settings["pantry"]]
        self.pantry = (pantry + [None] * config.PANTRY_COUNT)[:config.PANTRY_COUNT]
        self.rack = None        # the Palette Rack, made the first time it is opened
        self.tips = tips.Tips(self)
        self.store = palettes.Store(os.path.join(config.CONFIG_DIR, "palettes.json"))
        self.palette_id = settings["palette"] if settings["palette"] in self.store.keys() else "tango"
        # My Palettes, in their order: yours and the built-in ones you starred (the picker's list)
        self.mine = [key for key in settings["my_palettes"] if isinstance(key, str)]
        self.recent_palettes = [key for key in settings["recent_palettes"]
                                if isinstance(key, str) and key in self.store.keys()][:RECENT_PALETTES]
        self.undo_stack, self.redo_stack = [], []     # palette and Pantry edits: (what, before, after)
        self.model = settings["sliders"] if settings["sliders"] in sliders.MODELS else "hsv"
        self.model_before_oklch = self.model
        self.view = None
        self.syncing = False
        self.picking = False

        self.header = Gtk.HeaderBar(show_close_button=True, title=title or config.APP_NAME)
        if paths.MAC:       # on the left, as on a Mac
            self.header.set_decoration_layout("close,minimize:" if self.standard else "close:")
        else:
            self.header.set_decoration_layout(":minimize,close" if self.standard else ":close")
        self.set_titlebar(self.header)
        # The menus' shortcuts work in every mode; the Buffet menu itself is in standard mode
        self.menus = menus.Menus(self, self.header)
        if self.standard:
            self.header.pack_start(self.menus.button)
        self.undo_button = icon_button("edit-undo-symbolic", "", flat=True)
        self.redo_button = icon_button("edit-redo-symbolic", "", flat=True)
        self.undo_button.connect("clicked", lambda _b: self.undo())
        self.redo_button.connect("clicked", lambda _b: self.redo())
        for button in (self.undo_button, self.redo_button):
            button.set_focus_on_click(False)
            if mode != "barebones":
                self.header.pack_start(button)
        keys = Gtk.AccelGroup()
        for accel, run in (("<Primary>z", self.undo), ("<Primary><Shift>z", self.redo), ("<Primary>y", self.redo)):
            key, mods = Gtk.accelerator_parse(accel)
            keys.connect(key, mods, 0, lambda *_a, run=run: run() or True)
        self.add_accel_group(keys)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=12)
        columns = Gtk.Box(spacing=18)
        self.recent_grid = swatches.SwatchGrid(config.RECENT_COUNT, cell=44 if self.standard else 37,
                                               gap=7 if self.standard else 3, name=_("Recent colors"),
                                               on_use=self.use_swatch, on_menu=self.recent_menu, blanks=True)
        self.recent_grid.set_colors(self.recent + [None] * (config.RECENT_COUNT - len(self.recent)))
        columns.pack_start(self.make_left(), False, False, 0)
        right = self.make_right()
        if mode != "barebones":
            columns.pack_start(right, True, True, 0)
        outer.pack_start(columns, True, True, 0)
        outer.pack_start(self.make_footer(), False, False, 0)
        self.add(outer)

        self.state.connect(self.on_color_changed)
        self.set_view(settings["view"] if settings["view"] in areas.VIEWS else "square")
        self.set_format(self.format)
        self.set_model(self.model)
        self.on_color_changed(None)
        self.update_undo()
        self.menus.set_sensitive("tips", self.standard)     # they point at parts only the full picker has
        self.connect("delete-event", self.on_delete)
        outer.show_all()
        self.header.show_all()
        if not self.standard:
            self.set_default(self.select_button)     # Enter selects
        self.live = live

    # --- building the window

    def make_left(self):
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6 if self.standard else 8)
        column.set_size_request(areas.AREA_SIZE, -1)
        self.view_buttons = {}
        first = None
        for view in areas.VIEWS:
            button = Gtk.RadioButton.new_from_widget(first)
            button.set_mode(False)      # drawn as a button, not a round radio
            button.set_image(Gtk.Image.new_from_icon_name(f"xl-pipette-{view}-symbolic", Gtk.IconSize.BUTTON))
            accel = areas.VIEWS.index(view) + 1
            button.set_tooltip_text(f"{VIEW_NAMES[view]} ({keys(f'Ctrl+{accel}')})")
            button.get_accessible().set_name(VIEW_NAMES[view].split(":")[0])
            button.connect("toggled", self.on_view_button, view)
            first = first or button
            self.view_buttons[view] = button
        switch = linked(*self.view_buttons.values())
        switch.set_halign(Gtk.Align.CENTER)
        column.pack_start(switch, False, False, 0)

        self.area = areas.ColorArea(self.state)
        dnd.Target(self.area, lambda parsed, _x, _y, source: self.drop_color(parsed, source))
        column.pack_start(self.area, False, False, 0)

        swatch_row = Gtk.Box(spacing=6)
        self.pick_button = icon_button("xl-pipette-pick-symbolic", _("Pick a color from the screen (Ctrl+D)"))
        self.pick_button.connect("clicked", lambda _b: self.do_action("pick"))
        swatch_row.pack_start(self.pick_button, False, False, 0)
        self.swatch = swatches.CurrentSwatch(self.state, lambda: self.do_action("back"), self.drop_color)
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
        # a color dropped on the box is used, not typed into it
        dnd.Target(self.value_entry, lambda parsed, _x, _y, source: self.drop_color(parsed, source))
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
        value_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        value_box.pack_start(value_row, False, False, 0)
        column.pack_start(value_box, False, False, 0)

        # The color's name, or the nearest one
        self.name_label = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.name_label.get_style_context().add_class("dim-label")
        self.name_label.set_tooltip_text(_("The color's name, or the nearest one: CSS, Tango and X11 names. "
                                           "CSS and X11 names can be typed into the value box."))
        value_box.pack_start(self.name_label, False, False, 0)
        # and in plain words
        self.plain_label = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.plain_label.get_style_context().add_class("dim-label")
        self.plain_label.set_tooltip_text(_("The color in plain words, from the ISCC–NBS System of Color "
                                            "Designation: 267 names made of a few simple words"))
        value_box.pack_start(self.plain_label, False, False, 0)

        if self.standard:
            column.pack_start(heading(_("Recent")), False, False, 2)
            column.pack_start(self.recent_grid, False, False, 0)
            self.contrast = contrast.ContrastPanel(self.state, self.settings["against"], self.set_against,
                                                   lambda: self.swatch.previous, self.swap_with_background)
            column.pack_start(self.contrast, False, False, 0)
        elif self.alpha_on:
            alpha = sliders.Group(self.state, "alpha")
            grid = Gtk.Grid(column_spacing=6)
            for row in alpha.rows:
                row.attach(grid, 0)
            self.state.connect(alpha.refresh)
            column.pack_start(grid, False, False, 0)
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
        self.sliders = sliders.Sliders(self.state, alpha=True)
        if self.standard:
            column.pack_start(switch, False, False, 0)
            column.pack_start(self.sliders, False, False, 0)

        if self.standard:
            # Generate: a new palette from the color, an image or a box drawn on the screen, in one click
            generate_row = Gtk.Box(spacing=6, margin_top=6)
            generate_row.pack_start(heading(_("Generate")), False, False, 0)
            self.generate_buttons = {}
            for action, label, tip in (
                    ("palette-generate", _("Color"),
                     _("A palette from the current color, by a color harmony (Ctrl+G)")),
                    ("palette-image", _("Image"), _("A palette from the colors in an image")),
                    ("palette-screen", _("Selection"),
                     _("A palette from a screen selection: draw a box around colors anywhere on the screen, "
                       "such as a palette on a web page (Ctrl+Shift+D)"))):
                button = Gtk.Button(label=label, tooltip_text=tip, focus_on_click=False)
                button.connect("clicked", lambda _b, action=action: self.do_action(action))
                self.generate_buttons[action] = button
            generate_row.pack_end(linked(*self.generate_buttons.values()), False, False, 0)
            column.pack_start(generate_row, False, False, 0)

        palette_row = Gtk.Box(spacing=6, margin_top=4 if self.standard else 0)
        palette_row.pack_start(heading(_("Palette")), False, False, 0)
        self.lock = Gtk.Image.new_from_icon_name("changes-prevent-symbolic", Gtk.IconSize.MENU)
        self.lock.set_tooltip_text(_("Built in: make a copy to change it"))
        self.lock.set_no_show_all(True)     # shown only for a built-in palette, whatever show_all() does
        lock_room = Gtk.Box()          # the same room with or without the lock, so the window keeps its width
        lock_room.set_size_request(16, -1)
        lock_room.pack_start(self.lock, False, False, 0)
        palette_row.pack_start(lock_room, False, False, 0)
        widest = ngettext("%d color", "%d colors", 888) % 888
        self.count_label = Gtk.Label(xalign=0, width_chars=len(widest), max_width_chars=len(widest))
        self.count_label.get_style_context().add_class("dim-label")
        self.count_label.get_style_context().add_class("xl-small")
        palette_row.pack_start(self.count_label, False, False, 0)
        # The palette shown, as a strip and its name: a click opens the switcher, to choose another
        self.palette_button = Gtk.MenuButton(tooltip_text=_("The palette shown: click to choose another"))
        self.palette_button.get_style_context().add_class("xl-palette-button")
        inside = Gtk.Box(spacing=6)
        self.palette_strip = swatches.MiniStrip(36, 14, most=8)
        inside.pack_start(self.palette_strip, False, False, 0)
        self.palette_label = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, width_chars=9,
                                       max_width_chars=9)      # always this wide: names don't move things
        inside.pack_start(self.palette_label, True, True, 0)
        inside.pack_start(Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.BUTTON), False, False, 0)
        self.palette_button.add(inside)
        self.switcher = switcher.Switcher(self, self.palette_button)
        self.palette_button.set_popover(self.switcher)
        self.rack_button = icon_button("xl-pipette-rack-symbolic", _("Palette Rack: see all your palettes (Ctrl+R)"))
        self.rack_button.connect("clicked", lambda _b: self.do_action("rack"))
        column.pack_start(palette_row, False, False, 0)
        if self.standard:
            palette_row.pack_end(self.palette_button, True, True, 0)
            palette_row.pack_end(self.rack_button, False, False, 0)
        else:
            # the helper's column is narrower: the two buttons get a line of their own, under the heading
            buttons_row = Gtk.Box(spacing=6)
            buttons_row.pack_start(self.rack_button, False, False, 0)
            buttons_row.pack_start(self.palette_button, True, True, 0)
            column.pack_start(buttons_row, False, False, 0)

        cell, gap = (34, 4) if self.standard else (24, 3)
        self.palette_grid = swatches.SwatchGrid(palettes.COLUMNS, cell=cell, gap=gap, name=_("Palette"),
                                                on_use=self.use_swatch, on_empty=self.fill_palette_slot,
                                                on_menu=self.palette_menu, on_drop=self.palette_drop, fit_rows=4)
        # Four rows' room: a longer palette gets smaller swatches, and only a huge one scrolls
        rows = 4
        height = rows * self.palette_grid.cell + (rows - 1) * self.palette_grid.gap + 2
        scroller = Gtk.ScrolledWindow(min_content_height=height, max_content_height=height,
                                      hscrollbar_policy=Gtk.PolicyType.NEVER, overlay_scrolling=True)
        scroller.add(self.palette_grid)
        self.palette_grid.scroller = scroller
        column.pack_start(scroller, False, False, 0)

        pantry_label = heading(_("Pantry"))
        pantry_label.set_tooltip_text(_("Pantry: colors you keep for later"))
        column.pack_start(pantry_label, False, False, 4)
        # One row, as wide as the palette's
        pantry_gap = 3 if self.standard else 2
        width = palettes.COLUMNS * cell + (palettes.COLUMNS - 1) * gap
        pantry_cell = (width - (config.PANTRY_COUNT - 1) * pantry_gap) // config.PANTRY_COUNT
        self.pantry_grid = swatches.SwatchGrid(config.PANTRY_COUNT, cell=pantry_cell, gap=pantry_gap,
                                               name=_("Pantry"),
                                               on_use=self.use_swatch, on_empty=self.fill_pantry,
                                               on_menu=self.pantry_menu, on_drop=self.pantry_drop)
        self.pantry_grid.set_colors(self.pantry, editable=True)
        column.pack_start(self.pantry_grid, False, False, 0)
        if self.mode == "helper":
            column.pack_start(heading(_("Recent")), False, False, 4)
            column.pack_start(self.recent_grid, False, False, 0)
        self.set_palette(self.palette_id)
        return column

    def make_footer(self):
        box = Gtk.Box(spacing=6)
        if not self.standard:
            cancel = Gtk.Button.new_with_mnemonic(_("_Cancel"))
            cancel.connect("clicked", lambda _b: self.finish(None))
            select = Gtk.Button.new_with_mnemonic(_("_Select"))
            select.set_can_default(True)
            select.get_style_context().add_class("suggested-action")
            select.connect("clicked", lambda _b: self.finish(self.output_value()))
            box.pack_end(select, False, False, 0)
            box.pack_end(cancel, False, False, 0)
            self.select_button = select
            return box
        close = Gtk.Button.new_with_mnemonic(_("_Close"))
        close.connect("clicked", lambda _b: self.close())
        copy = Gtk.Button.new_with_mnemonic(_("C_opy"))
        copy.get_style_context().add_class("suggested-action")
        copy.set_tooltip_text(_("Copy the value (Ctrl+C)"))
        copy.connect("clicked", lambda _b: self.do_action("copy"))
        box.pack_end(copy, False, False, 0)
        box.pack_end(close, False, False, 0)
        return box

    # --- answering the program that asked (helper and barebones modes)

    def output_value(self):
        """The color as the program that asked wants it: "#rrggbb" unless --format says otherwise; with
        Alpha only if --alpha."""
        fmt = self.out_format
        alpha = self.state.alpha if self.alpha_on else 1.0
        value = colors.format_value(fmt, self.state.rgb, alpha, self.state.oklch if fmt == "oklch" else None,
                                    self.state.h)
        return value.lower() if fmt == "hex" else value

    def finish(self, value):
        if self.finished:
            return
        self.finished = True
        if value is not None:
            self.add_recent()
        self.save()
        if self.on_done:
            self.on_done(value)
        self.destroy()

    def send_live(self):
        """--live: the color after each change, no more often than every 50 ms."""
        if self.live and not self.live_pending and not self.finished:
            self.live_pending = True

            def send():
                self.live_pending = False
                if not self.finished and self.on_done:
                    self.on_done(self.output_value(), live=True)
                return False
            GLib.timeout_add(50, send)

    # --- the color

    def on_color_changed(self, source):
        self.send_live()
        if source is not self.value_entry:
            self.show_value()
        current = self.state.hex.lower()
        for grid in (self.palette_grid, self.pantry_grid, self.recent_grid):
            grid.set_current(current)
        self.show_name()

    def show_name(self):
        name, exact = names.describe(self.state.rgb)
        # A name is written as a name ("Dark Olive Green"); the plain words as a description ("Deep
        # yellow green"). Each line starts with a capital.
        self.name_label.set_text(names.sentence(name if exact else _("close to %s") % name))
        words = names.plain(self.state.rgb)
        # not "Black" twice; the line stays, empty, so the window keeps its size
        self.plain_label.set_text(names.sentence(words) if words.lower() != name.lower() else "")

    def set_against(self, color):
        self.settings["against"] = color

    def swap_with_background(self, color):
        """Contrast's swap: the background color becomes the current color."""
        parsed = colors.parse(color)
        if parsed:
            parsed["alpha"] = 1.0
            self.jump(parsed)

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

    def drop_color(self, parsed, source=None):
        """A color dropped on the color area, the big swatch or the value box becomes the color."""
        parsed = dict(parsed)
        if parsed["alpha"] == 1.0:
            parsed["alpha"] = self.state.alpha      # an opaque color keeps the alpha, as a swatch does
        self.jump(parsed)
        if source is None:
            self.add_recent()       # from another app, as a paste is

    def value_of(self, rgb, alpha=1.0):
        """A color's value, in the chosen format: what a dragged color carries as text."""
        return colors.format_value(self.format, rgb, alpha,
                                   colors.rgb_to_oklch(*rgb) if self.format == "oklch" else None)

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

    # --- My Palettes: the picker's list, in your order

    def my_palettes(self):
        """The keys of My Palettes, in order: the ones listed, then any of yours that aren't yet (new ones)."""
        keys = self.store.keys()
        known = set(keys)
        listed = [key for key in dict.fromkeys(self.mine) if key in known]
        return listed + [key for key in keys if key not in palettes.BUILT_IN and key not in listed]

    def in_mine(self, key):
        return key not in palettes.BUILT_IN or key in self.mine

    def set_in_mine(self, key, starred):
        """Stars a built-in palette, to put it in My Palettes (at the end), or takes it out. Yours are
        always there."""
        if key not in palettes.BUILT_IN or self.in_mine(key) == starred:
            return
        order = self.my_palettes()
        self.mine = order + [key] if starred else [k for k in order if k != key]
        self.mine_changed()

    def move_in_mine(self, key, beside, after=False):
        """Moves a palette in My Palettes to just before (or after) another."""
        order = self.my_palettes()
        if key not in order or beside not in order or key == beside:
            return
        order.remove(key)
        order.insert(order.index(beside) + (1 if after else 0), key)
        self.mine = order
        self.mine_changed()

    def set_mine_order(self, order):
        """My Palettes in a new order: from dragging one in the Rack."""
        if sorted(order) == sorted(self.my_palettes()):
            self.mine = list(order)
            self.mine_changed()

    def mine_changed(self):
        self.show_in_mine(self.palette())
        if self.rack:
            self.rack.refresh()
        self.save()

    def browse_library(self):
        """The Extended Library, in the Rack."""
        if self.rack is None:
            self.rack = rack.Rack(self)
        self.rack.open_rack(rack.LIBRARY)

    def show_in_mine(self, palette):
        """Palette > In My Palettes: ticked for one of My Palettes, and greyed out for yours (always there)."""
        self.menus.set_sensitive("palette-mine", palette.built_in)
        self.menus.set_active("palette-mine", self.in_mine(palette.key))

    def show_count(self, palette):
        count = sum(1 for c in palette.colors if c)
        self.count_label.set_text(ngettext("%d color", "%d colors", count) % count)

    def set_palette(self, key):
        palette = self.store.get(key) or self.store.get("tango")
        self.palette_id = palette.key
        self.palette_grid.set_colors(palette.colors, editable=not palette.built_in, rows=palette.rows)
        self.palette_grid.set_current(self.state.hex.lower())
        self.lock.set_visible(palette.built_in)
        self.show_count(palette)
        name = self.shown_name(palette)
        self.palette_label.set_text(name)
        self.palette_strip.set_colors(palette.colors)
        self.palette_button.get_accessible().set_name(_("Palette: %s") % name)
        if not self.recent_palettes or self.recent_palettes[0] != palette.key:
            self.recent_palettes = ([palette.key] + [k for k in self.recent_palettes if k != palette.key])[
                :RECENT_PALETTES]
        for action in ("palette-rename", "palette-delete"):
            self.menus.set_sensitive(action, not palette.built_in)
        self.show_in_mine(palette)
        if self.rack:
            self.rack.refresh()

    def palette(self):
        return self.store.get(self.palette_id)

    # --- edits, which can be undone

    def snapshot(self):
        return {"palettes": self.store.snapshot(), "pantry": list(self.pantry), "shown": self.palette_id}

    def edit(self, what, change):
        """Makes a change to the palettes or the Pantry that Undo can take back. what: its name, for the
        Undo button's tooltip."""
        before = self.snapshot()
        change()
        after = self.snapshot()
        if after["palettes"] != before["palettes"] or after["pantry"] != before["pantry"]:
            self.undo_stack.append((what, before, after))
            del self.undo_stack[:-200]
            self.redo_stack.clear()
        self.refresh_palettes()

    def refresh_palettes(self):
        self.pantry_grid.set_colors(self.pantry)
        if self.rack:
            self.rack.refresh()
        self.set_palette(self.palette_id)
        self.update_undo()
        self.save()

    def restore(self, snapshot):
        self.store.restore(snapshot["palettes"])
        self.pantry = list(snapshot["pantry"])
        self.palette_id = snapshot["shown"]
        self.refresh_palettes()

    def undo(self):
        if self.undo_stack:
            step = self.undo_stack.pop()
            self.redo_stack.append(step)
            self.restore(step[1])

    def redo(self):
        if self.redo_stack:
            step = self.redo_stack.pop()
            self.undo_stack.append(step)
            self.restore(step[2])

    def update_undo(self):
        self.undo_button.set_sensitive(bool(self.undo_stack))
        self.redo_button.set_sensitive(bool(self.redo_stack))
        self.undo_button.set_tooltip_text(_("Undo: %s (Ctrl+Z)") % self.undo_stack[-1][0] if self.undo_stack
                                          else _("Undo (Ctrl+Z)"))
        self.redo_button.set_tooltip_text(_("Redo: %s (Ctrl+Shift+Z)") % self.redo_stack[-1][0] if self.redo_stack
                                          else _("Redo (Ctrl+Shift+Z)"))

    # --- palette slots

    def fill_palette_slot(self, index):
        current = self.state.hex.lower()
        self.edit(_("Keep a color"), lambda: self.store.set_color(self.palette_id, index, current))

    def set_palette_slot(self, index, color, what):
        self.edit(what, lambda: self.store.set_color(self.palette_id, index, color))

    def palette_drop(self, index, color, moved_from):
        """A color dropped on a slot of your palette. From elsewhere, or with Ctrl held, it's kept there;
        from this palette, it moves: in among the colors, or to an empty slot."""
        palette = self.palette()
        if palette.built_in:
            return
        if moved_from is None or dnd.ctrl_held():
            self.set_palette_slot(index, color, _("Replace a color") if palette.colors[index] else _("Keep a color"))
        elif palette.colors[index] is None:
            def change():
                self.store.set_color(self.palette_id, index, color)
                self.store.set_color(self.palette_id, moved_from, None)
            self.edit(_("Move a color"), change)
        else:
            self.edit(_("Move a color"), lambda: self.store.move_color(self.palette_id, moved_from, index))

    def add_to_palette(self, key, color, place=None):
        """A color dropped on a palette in the Rack: in among its colors before the place-th, or with no
        place, in its first empty slot."""
        palette = self.store.get(key)
        if palette is None or palette.built_in:
            return
        if place is not None:
            self.edit(_("Keep a color"), lambda: self.store.insert_color(key, place, color))
            return
        index = palette.colors.index(None) if None in palette.colors else len(palette.colors)
        self.edit(_("Keep a color"), lambda: self.store.set_color(key, index, color))

    def arrange_palette(self, key, start, place):
        """A color dragged to a new place in its own palette, in the Rack."""
        palette = self.store.get(key)
        if palette is None or palette.built_in or place in (start, start + 1):
            return
        self.edit(_("Move a color"), lambda: self.store.arrange(key, start, place))

    def sort_palette(self, key, how):
        """Sorts a palette's colors for good (Undo takes it back). A built-in palette can't change, so it
        gets a sorted copy, which is then shown."""
        palette = self.store.get(key)
        if palette is None:
            return
        names = {"hue": _("Sort by hue"), "lightness": _("Sort by lightness"), "chroma": _("Sort by chroma"),
                 "reverse": _("Reverse the order")}
        if not palette.built_in:
            self.edit(names[how], lambda: self.store.sort(key, how))
            return

        def change():
            copy = self.store.duplicate(key, self.store.unique_name(_("%s (sorted)") % self.shown_name(palette)))
            self.store.sort(copy, how)
            self.palette_id = copy
        self.edit(names[how], change)

    def remove_palette_slot(self, index):
        self.edit(_("Remove a slot"), lambda: self.store.remove_slot(self.palette_id, index))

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
        palette = self.palette()
        color = palette.colors[index]
        entries = []
        if color:
            entries += [(_("_Use This Color"), lambda: self.use_swatch(index, color)),
                        (_("_Copy Its Value"), lambda: self.copy_text(self.swatch_value(color))),
                        (_("_Keep in the Pantry"), lambda: self.keep_in_pantry(color))]
        if palette.built_in:
            entries += [(None, None), (_("_Make an Editable Copy"), lambda: self.do_action("palette-duplicate"))]
        else:
            current = self.state.hex.lower()
            entries += [(None, None),
                        (_("_Replace with Current Color") if color else _("_Keep the Current Color Here"),
                         lambda: self.set_palette_slot(index, current, _("Replace a color") if color
                                                       else _("Keep a color")))]
            if color:
                entries.append((_("C_lear"), lambda: self.set_palette_slot(index, None, _("Clear a color"))))
            entries.append((_("_Remove Slot"), lambda: self.remove_palette_slot(index)))
        self.popup(entries, event)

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
        what = _("Clear a color") if color is None else _("Keep a color")

        def change():
            self.pantry[index] = color
        self.edit(what, change)

    def pantry_drop(self, index, color, moved_from):
        """A color dropped on a Pantry slot. From elsewhere, or with Ctrl held, it's kept there; from the
        Pantry, it changes places with the slot's color."""
        if moved_from is None or dnd.ctrl_held():
            self.set_pantry(index, color)
            return

        def change():
            self.pantry[index], self.pantry[moved_from] = self.pantry[moved_from], self.pantry[index]
        self.edit(_("Move a color"), change)

    def keep_in_pantry(self, color):
        if color in self.pantry:
            return

        def change():
            if None in self.pantry:
                self.pantry[self.pantry.index(None)] = color
            else:
                self.pantry = self.pantry[1:] + [color]     # full: the oldest makes room
        self.edit(_("Keep a color"), change)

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
        elif action == "pantry-clear":
            self.edit(_("Clear the Pantry"), lambda: setattr(self, "pantry", [None] * config.PANTRY_COUNT))
        elif action == "palette-new":
            self.new_palette()
        elif action == "palette-mine":
            self.set_in_mine(self.palette_id, not self.in_mine(self.palette_id))
        elif action == "palette-generate":
            self.generate_palette()
        elif action == "palette-image":
            self.picture_palette(start="image")
        elif action == "palette-screen":
            self.picture_palette(start="screen")
        elif action == "palette-duplicate":
            self.duplicate_palette(self.palette_id)
        elif action == "palette-rename":
            self.rename_palette(self.palette_id)
        elif action == "palette-delete":
            self.delete_palette(self.palette_id)
        elif action == "palette-import":
            self.import_palette()
        elif action == "palette-export":
            self.export_palette(self.palette_id)
        elif action == "rack":
            self.toggle_rack()
        elif action.startswith("sort-"):
            self.sort_palette(self.palette_id, action[5:])
        elif action == "tips":
            self.tips.show_next()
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

    def pick_region(self, parent, done):
        """Hides xl-Pipette's windows, lets the user draw a box on a picture of the screen, then shows them
        again: done(pixbuf), done(None) when cancelled, done(False) when the screen can't be pictured."""
        hidden = [(w, w.get_position()) for w in (parent, self.rack, self) if w is not None and w.get_visible()]
        for shown, _where in hidden:
            shown.hide()

        def finished(pixbuf):
            # back where they were: some window managers forget a hidden window's place (Muffin puts it
            # at the top left). On Wayland a program can't place its windows, and the desktop does it.
            for shown, (x, y) in reversed(hidden):
                shown.move(x, y)
                shown.show()
                shown.move(x, y)
            if hidden:
                hidden[0][0].present()     # the one on top; a dialog not shown yet shows when it runs
            done(pixbuf)

        # a moment for the compositor to take the windows away before the screen is pictured
        GLib.timeout_add(HIDE_DELAY_MS, lambda: eyedropper.pick_region(self, finished) and False)

    # --- keys

    def do_key_press_event(self, event):
        if self.standard and self.menus.key(event):
            return True
        focus = self.get_focus()
        if isinstance(focus, Gtk.Entry):
            # The value box and the number boxes get their own editing keys (Ctrl+C copies the text chosen in
            # them, Ctrl+V pastes there) before the menus' shortcuts do
            copy_without_selection = (primary_only(self.get_display(), event.state) and
                                      Gdk.keyval_to_lower(event.keyval) == Gdk.KEY_c and
                                      not focus.get_selection_bounds())
            if not copy_without_selection and self.propagate_key_event(event):
                return True
        if not self.standard and event.keyval == Gdk.KEY_Escape:
            self.finish(None)
            return True
        return Gtk.ApplicationWindow.do_key_press_event(self, event)

    # --- palette dialogs

    # --- the Palette Rack

    def toggle_rack(self):
        if self.rack and self.rack.get_visible():
            self.rack.close_rack()
            return
        if self.rack is None:
            self.rack = rack.Rack(self)
        self.rack.open_rack()

    # --- whole palettes: from the menus, for the palette shown, or from the Rack, for any

    def shown_name(self, palette):
        return _(palette.name) if palette.built_in else palette.name

    def new_palette(self, parent=None):
        name = self.ask_name(_("New Palette"), _("Name of the new palette:"), _("My palette"), _("C_reate"), parent)
        if name:
            self.edit(_("New palette"), lambda: setattr(self, "palette_id", self.store.add(name)))

    def generate_palette(self, parent=None):
        """A palette made from the current color by a color harmony, in a dialog."""
        made = generate.GenerateDialog(parent or self, self.state.rgb).run_dialog()
        if made:
            name, found = made
            name = self.store.unique_name(name)
            self.edit(_("Generate a palette"), lambda: setattr(self, "palette_id", self.store.add(name, found)))

    def picture_palette(self, parent=None, start=None):
        """A palette of the colors in an image, or in a box drawn on the screen. start: "image" or "screen"."""
        made = picture.PictureDialog(self, parent or self).run_dialog(start)
        if made:
            name, found = made
            name = self.store.unique_name(name)
            self.edit(_("Palette from a picture"), lambda: setattr(self, "palette_id", self.store.add(name, found)))

    def duplicate_palette(self, key, parent=None):
        name = self.ask_name(_("Duplicate Palette"), _("Name of the copy:"),
                             _("%s (copy)") % self.shown_name(self.store.get(key)), _("_Duplicate"), parent)
        if name:
            self.edit(_("Duplicate a palette"), lambda: setattr(self, "palette_id", self.store.duplicate(key, name)))

    def rename_palette(self, key, parent=None):
        palette = self.store.get(key)
        if palette is None or palette.built_in:
            return
        name = self.ask_name(_("Rename Palette"), _("New name:"), palette.name, _("_Rename"), parent)
        if name:
            self.edit(_("Rename a palette"), lambda: self.store.rename(key, name))

    def delete_palette(self, key):
        palette = self.store.get(key)
        if palette is None or palette.built_in:
            return

        def change():
            keys = self.store.keys()
            index = keys.index(key)
            self.store.delete(key)
            if self.palette_id == key:      # the palette shown goes: its neighbor is shown
                keys = self.store.keys()
                self.palette_id = keys[min(index, len(keys) - 1)]
        self.edit(_("Delete a palette"), change)

    def ask_name(self, title, prompt, suggestion, button, parent=None):
        """A name typed in a small dialog, or None if cancelled."""
        dialog = Gtk.Dialog(title=title, transient_for=parent or self, modal=True, resizable=False)
        dialog.add_button(_("_Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(button, Gtk.ResponseType.OK).get_style_context().add_class("suggested-action")
        dialog.set_default_response(Gtk.ResponseType.OK)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=12)
        box.pack_start(Gtk.Label(label=prompt, xalign=0), False, False, 0)
        entry = Gtk.Entry(text=suggestion, activates_default=True, width_chars=30)
        box.pack_start(entry, False, False, 0)
        dialog.get_content_area().add(box)
        dialog.show_all()
        entry.grab_focus()
        answer = dialog.run()
        name = entry.get_text().strip()
        dialog.destroy()
        return name if answer == Gtk.ResponseType.OK and name else None

    def gpl_filter(self):
        gpl = Gtk.FileFilter()
        gpl.set_name(_("GIMP palettes"))
        gpl.add_pattern("*.gpl")
        gpl.add_pattern("*.GPL")
        return gpl

    def import_palette(self, parent=None):
        chooser = Gtk.FileChooserNative.new(_("Import a GIMP Palette"), parent or self, Gtk.FileChooserAction.OPEN,
                                            _("_Import"), _("_Cancel"))
        chooser.add_filter(self.gpl_filter())
        gimp = os.path.join(GLib.get_user_config_dir(), "GIMP")
        if os.path.isdir(gimp):
            chooser.set_current_folder(gimp)
        answer = chooser.run()
        path = chooser.get_filename()
        chooser.destroy()
        if answer != Gtk.ResponseType.ACCEPT or not path:
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as file:
                name, found = palettes.read_gpl(file.read(), os.path.splitext(os.path.basename(path))[0])
        except (OSError, palettes.NotAPalette) as error:
            self.tell(_("Couldn't import the palette"), str(error.strerror if isinstance(error, OSError) else error))
            return
        self.edit(_("Import a palette"), lambda: setattr(self, "palette_id", self.store.add(name, found)))

    def export_palette(self, key, parent=None):
        palette = self.store.get(key)
        name = self.shown_name(palette)
        chooser = Gtk.FileChooserNative.new(_("Export the Palette"), parent or self, Gtk.FileChooserAction.SAVE,
                                            _("_Export"), _("_Cancel"))
        chooser.add_filter(self.gpl_filter())
        chooser.set_do_overwrite_confirmation(True)
        chooser.set_current_name(f"{name}.gpl")
        answer = chooser.run()
        path = chooser.get_filename()
        chooser.destroy()
        if answer != Gtk.ResponseType.ACCEPT or not path:
            return
        if not path.lower().endswith(".gpl"):
            path += ".gpl"
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(palettes.write_gpl(name, palette.colors))
        except OSError as error:
            self.tell(_("Couldn't export the palette"), error.strerror or str(error))

    def tell(self, text, detail):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING,
                                   buttons=Gtk.ButtonsType.CLOSE, text=text)
        dialog.format_secondary_text(detail)
        dialog.run()
        dialog.destroy()

    # --- the Help menu

    def show_shortcuts(self):
        rows = [
            (_("Copy the value"), keys("Ctrl+C")), (_("Paste a color"), keys("Ctrl+V")),
            (_("Pick a color from the screen"), keys("Ctrl+D")),
            (_("Write the value as Hex, RGB, HSL or OKLCH"), keys("Alt+1 … Alt+4")),
            (_("Triangle, Square, Spectrum or OKLCH area"), keys("Ctrl+1 … Ctrl+4")),
            (_("Move the marker in the color area"), _("Arrow keys")),
            (_("Move it ten times as far"), _("Shift+Arrow keys")),
            (_("Change a slider"), _("Arrow keys, or scroll")),
            (_("Use a swatch"), _("Enter or Space")),
            (_("A swatch's menu"), _("Menu key or Shift+F10")),
            (_("Copy a dragged color instead of moving it"), _("Ctrl while dropping")),
            (_("Undo or redo a change to the palettes"), keys("Ctrl+Z, Ctrl+Shift+Z")),
            (_("Generate a palette from the color"), keys("Ctrl+G")),
            (_("Make a palette from a screen selection"), keys("Ctrl+Shift+D")),
            (_("Open or close the Palette Rack"), keys("Ctrl+R")),
            (_("Search the Extended Library, in the Rack"), keys("Ctrl+F")),
            (_("Open the menu"), keys("F10")),
        ]
        dialog = Gtk.Dialog(title=_("Keyboard Shortcuts"), transient_for=self, modal=True)
        dialog.add_button(_("_Close"), Gtk.ResponseType.CLOSE)
        grid = Gtk.Grid(column_spacing=24, row_spacing=6, margin=12)
        for line, (what, shortcut) in enumerate(rows):
            grid.attach(Gtk.Label(label=what, xalign=0), 0, line, 1, 1)
            key = Gtk.Label(label=shortcut, xalign=0)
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
        if config.TIP_URL:
            self.add_tip(dialog)
        dialog.run()
        dialog.destroy()

    def add_tip(self, dialog):
        """A tip for the author, as in Theme Roller's About: a line and an accent button, under the
        Website link of the About page (or at the bottom, should GTK lay the page out otherwise)."""
        tip = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=4, margin_bottom=4)
        line = Gtk.Label(wrap=True, max_width_chars=60, justify=Gtk.Justification.CENTER)
        line.set_markup("<small>{}</small>".format(GLib.markup_escape_text(
            _("Enjoying {app}? It's free and always will be.").format(app=config.APP_NAME))))
        line.get_style_context().add_class("dim-label")
        button = Gtk.Button(label=_("Leave a tip ☕"), halign=Gtk.Align.CENTER, tooltip_text=config.TIP_URL)
        button.get_style_context().add_class("suggested-action")     # an accent button, in your theme
        button.connect("clicked", lambda b: Gtk.show_uri_on_window(dialog, config.TIP_URL,
                                                                   Gtk.get_current_event_time()))
        tip.pack_start(line, False, False, 0)
        tip.pack_start(button, False, False, 0)
        tip.show_all()
        page, place = None, None
        for box in self.descendants(dialog.get_content_area()):
            if isinstance(box, Gtk.Stack):
                page = box.get_children()[0] if box.get_children() else None
                break
        if isinstance(page, Gtk.Box):
            for i, child in enumerate(page.get_children()):
                if isinstance(child, Gtk.Label) and config.APP_WEBSITE in (child.get_label() or ""):
                    place = i + 1
        if place is None:
            page = dialog.get_content_area()
            place = -1
        page.pack_start(tip, False, False, 0)
        page.reorder_child(tip, place)
        dialog.tip_button = button

    @staticmethod
    def descendants(widget):
        yield widget
        if isinstance(widget, Gtk.Container):
            for child in widget.get_children():
                yield from PipetteWindow.descendants(child)

    # --- closing

    def save(self):
        if self.standard:
            self.settings["color"] = colors.hex_of(self.state.rgb, self.state.alpha).lower()
        self.settings.update({
            "view": self.view, "sliders": self.model_before_oklch if self.view == "oklch" else self.model,
            "format": self.format,
            "recent": self.recent, "pantry": self.pantry, "palette": self.palette_id,
            "my_palettes": self.my_palettes(), "recent_palettes": self.recent_palettes,
        })
        if self.rack and self.rack.get_visible():
            self.settings["rack_size"] = list(self.rack.get_size())
        config.save_settings(self.settings)

    def on_delete(self, *_args):
        self.menus.close()
        if not self.standard:
            self.finish(None)
            return True
        self.save()
        return False
