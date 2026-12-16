# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Palette Rack: every palette at once, in a window of its own beside the picker.

Each palette is a strip of its colors. Hovering a color widens it and shows its value; clicking the
strip shows that palette in the picker. Your palettes come first, then each collection of built-in
ones, each in a section that opens and closes. The palettes flow into more columns as the window is
made wider. New, Import, a search and a sort sit above them, and each palette has a menu for the rest.

Colors can be dragged out of a strip, and dropped on one of your own palettes to add them to it."""

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gtk, Pango, PangoCairo

import colors
import dnd
import names
import palettes
import swatches
from i18n import _, ngettext

STRIP_HEIGHT = 56
CARD_WIDTH = 260        # the narrowest a palette gets: a wider window fits more columns
RING = 4                # room around a strip for the ring that marks the palette shown
SORTS = {"mine": _("Original order"), "name": _("By name")}
YOURS = "yours"         # the section of your own palettes; the others are named after their collection


def accent(widget):
    found, color = widget.get_style_context().lookup_color("theme_selected_bg_color")
    return (color.red, color.green, color.blue) if found else (0.24, 0.56, 0.82)


class Strip(Gtk.DrawingArea):
    """A palette's colors side by side. The one under the pointer grows, to show its value."""

    def __init__(self, card):
        super().__init__(has_tooltip=True)
        self.card = card
        self.colors = []
        self.weights = []
        self.hover = None
        self.drop_over = False
        self.drop_place = None      # where a dropped color would go: before the drop_place-th color
        self.ticking = False
        self.set_size_request(CARD_WIDTH, STRIP_HEIGHT + 2 * RING)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.pressed = False
        self.connect("draw", self.on_draw)
        self.connect("button-press-event", self.on_press)
        self.connect("button-release-event", self.on_release)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("leave-notify-event", lambda *_a: self.set_hover(None) or False)
        self.connect("query-tooltip", self.on_tooltip)
        self.dnd = dnd.Source(self, self.color_at)
        dnd.Target(self, self.dropped, lambda *_a: not self.card.palette.built_in, self.drop_hover)

    def set_colors(self, colors_):
        colors_ = [c for c in colors_ if c]
        if colors_ != self.colors:
            self.colors = colors_
            self.weights = [1.0] * len(colors_)
            self.hover = None
            self.queue_draw()

    # --- the stripes, and the one that grows

    def grown(self):
        """How much wider the color under the pointer gets: more in a long palette, so its value fits."""
        return 9.0 if len(self.colors) > 12 else 2.2

    def targets(self):
        return [self.grown() if i == self.hover else 1.0 for i in range(len(self.colors))]

    def set_hover(self, index):
        if index != self.hover:
            self.hover = index
            if not self.ticking:
                self.ticking = True
                self.add_tick_callback(self.on_tick)

    def on_tick(self, _widget, _clock):
        done = True
        for i, target in enumerate(self.targets()):
            step = (target - self.weights[i]) * 0.35
            if abs(step) > 0.01:
                done = False
                self.weights[i] += step
            else:
                self.weights[i] = target
        self.queue_draw()
        self.ticking = not done
        return not done

    def stripes(self):
        """(x, width) of each color."""
        width = self.get_allocated_width() - 2 * RING
        total = sum(self.weights) or 1
        x, out = RING, []
        for weight in self.weights:
            w = width * weight / total
            out.append((x, w))
            x += w
        return out

    def index_at(self, x, y):
        if not RING <= y < self.get_allocated_height() - RING:
            return None
        for i, (left, w) in enumerate(self.stripes()):
            if left <= x < left + w:
                return i
        return None

    def color_at(self, x, y):
        index = self.index_at(x, y)
        if index is None:
            return None
        return colors.parse(self.colors[index])["rgb"], 1.0, (self.card.key, index)

    # --- drawing

    def on_draw(self, _widget, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        inner = (RING, RING, width - 2 * RING, height - 2 * RING)
        fg = self.get_style_context().get_color(self.get_state_flags())
        if not self.colors:
            swatches.rounded(cr, inner[0] + 0.5, inner[1] + 0.5, inner[2] - 1, inner[3] - 1, 6)
            cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.3)
            cr.set_line_width(1)
            cr.set_dash([3, 2])
            cr.stroke()
            cr.set_dash([])
            self.centered(cr, _("Empty: drop colors here") if not self.card.palette.built_in else "",
                          width / 2, height / 2, (fg.red, fg.green, fg.blue, 0.55))
        else:
            cr.save()
            swatches.rounded(cr, *inner, 6)
            cr.clip()
            for color, (x, w) in zip(self.colors, self.stripes()):
                rgb = colors.parse(color)["rgb"]
                cr.rectangle(x, RING, w + 0.6, inner[3])     # a hair wider: no seams between them
                cr.set_source_rgb(*(c / 255 for c in rgb))
                cr.fill()
            cr.restore()
            swatches.rounded(cr, inner[0] + 0.5, inner[1] + 0.5, inner[2] - 1, inner[3] - 1, 6)
            cr.set_source_rgba(0, 0, 0, 0.15)
            cr.set_line_width(1)
            cr.stroke()
            if self.hover is not None and self.hover < len(self.colors):
                x, w = self.stripes()[self.hover]
                color = self.colors[self.hover]
                rgb = colors.parse(color)["rgb"]
                ink = (0.1, 0.1, 0.1, 1) if colors.luminance(rgb) > 0.36 else (1, 1, 1, 1)
                self.centered(cr, color.upper().lstrip("#"), x + w / 2, height / 2, ink, w - 4, mono=True)
        if self.drop_over and self.drop_place is not None and self.colors:
            # where the color will go: a bar between two colors
            stripes = self.stripes()
            x = stripes[self.drop_place][0] if self.drop_place < len(stripes) else stripes[-1][0] + stripes[-1][1]
            x = min(max(x, RING + 2), width - RING - 2)
            cr.rectangle(x - 2, RING - 3, 4, height - 2 * RING + 6)
            cr.set_source_rgb(1, 1, 1)
            cr.fill()
            cr.rectangle(x - 1, RING - 2, 2, height - 2 * RING + 4)
            cr.set_source_rgb(*accent(self))
            cr.fill()
        if self.card.loaded or self.drop_over:
            swatches.rounded(cr, 1, 1, width - 2, height - 2, 9)
            cr.set_source_rgb(*accent(self))
            cr.set_line_width(2)
            if self.drop_over and not self.card.loaded:
                cr.set_dash([5, 3])
            cr.stroke()
            cr.set_dash([])
        return True

    def centered(self, cr, text, x, y, rgba, room=None, mono=False):
        if not text:
            return
        layout = PangoCairo.create_layout(cr)
        font = self.get_style_context().get_font(Gtk.StateFlags.NORMAL)
        if mono:
            font = Pango.FontDescription.from_string("Ubuntu Mono, monospace 10")
        layout.set_font_description(font)
        layout.set_text(text, -1)
        w, h = layout.get_pixel_size()
        if room is not None and w > room:
            return      # still growing: the value shows once it fits
        cr.set_source_rgba(*rgba)
        cr.move_to(x - w / 2, y - h / 2)
        PangoCairo.show_layout(cr, layout)

    # --- the pointer

    def on_motion(self, _widget, event):
        self.set_hover(self.index_at(event.x, event.y))
        return False

    def on_press(self, _widget, event):
        if event.type != Gdk.EventType.BUTTON_PRESS:
            return True
        if event.button == 3 or event.triggers_context_menu():
            self.card.rack.open_menu(self.card.key, event)
            return True
        self.pressed = event.button == 1
        return self.pressed

    def on_release(self, _widget, event):
        if event.button == 1 and self.pressed:
            self.pressed = False
            self.card.rack.load(self.card.key)
            return True
        return False

    def on_tooltip(self, _widget, x, y, _keyboard, tooltip):
        """The color's name, if it has one: its value is already showing."""
        index = self.index_at(x, y)
        if index is None:
            return False
        name, exact = names.describe(colors.parse(self.colors[index])["rgb"])
        if not exact:
            return False
        tooltip.set_text(name)
        return True

    # --- drops: onto your own palettes only

    def place_at(self, x):
        """Where a color dropped at x goes: before the first color whose middle is right of x."""
        return sum(1 for left, w in self.stripes() if left + w / 2 < x)

    def drop_hover(self, x, _y):
        over = x is not None
        place = self.place_at(x) if over else None
        if over != self.drop_over or place != self.drop_place:
            self.drop_over, self.drop_place = over, place
            self.queue_draw()

    def dropped(self, parsed, x, _y, source):
        place = self.place_at(x)
        self.drop_hover(None, None)
        if self.card.palette.built_in:
            return False
        window = self.card.rack.window
        if source is self.dnd and source.dragged:
            window.arrange_palette(self.card.key, source.dragged[2][1], place)     # moved within the strip
        else:
            window.add_to_palette(self.card.key, dnd.hex_of(parsed), place if self.colors else None)
        return True


class Card(Gtk.FlowBoxChild):
    """One palette in the Rack: its strip, and under it its name, a lock if it's built in, "Shown" if
    it's the palette in the picker, how many colors it has, and its menu."""

    def __init__(self, rack, key):
        super().__init__()
        self.rack, self.key = rack, key
        self.palette = None
        self.loaded = False
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.strip = Strip(self)
        box.pack_start(self.strip, False, False, 0)
        row = Gtk.Box(spacing=6, margin_start=RING, margin_end=RING - 2)
        self.name = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.name.get_style_context().add_class("xl-heading")
        row.pack_start(self.name, False, False, 0)
        self.lock = Gtk.Image.new_from_icon_name("changes-prevent-symbolic", Gtk.IconSize.MENU)
        self.lock.set_tooltip_text(_("Built in: make a copy to change it"))
        self.lock.set_no_show_all(True)
        row.pack_start(self.lock, False, False, 0)
        self.star = Gtk.Image.new_from_icon_name("starred-symbolic", Gtk.IconSize.MENU)
        self.star.set_tooltip_text(_("A favorite: in the picker's palette list"))
        self.star.set_no_show_all(True)
        row.pack_start(self.star, False, False, 0)
        self.badge = Gtk.Label(label=_("Shown"), tooltip_text=_("The palette shown in the picker"),
                               valign=Gtk.Align.CENTER)
        self.badge.get_style_context().add_class("xl-badge")
        self.badge.set_no_show_all(True)
        row.pack_start(self.badge, False, False, 0)
        self.more = Gtk.Button(relief=Gtk.ReliefStyle.NONE, focus_on_click=False)
        self.more.set_image(Gtk.Image.new_from_icon_name("view-more-symbolic", Gtk.IconSize.MENU))
        self.more.connect("clicked", lambda button: self.rack.open_menu(self.key, None, button))
        row.pack_end(self.more, False, False, 0)
        self.count = Gtk.Label()
        self.count.get_style_context().add_class("dim-label")
        row.pack_end(self.count, False, False, 0)
        box.pack_start(row, False, False, 0)
        self.add(box)
        self.connect("popup-menu", lambda _c: self.rack.open_menu(self.key, None, self.more) or True)
        box.show_all()

    def update(self, palette, loaded):
        self.palette, self.loaded = palette, loaded
        name = _(palette.name) if palette.built_in else palette.name
        self.name.set_text(name)
        self.name.set_tooltip_text(name)
        self.lock.set_visible(palette.built_in)
        self.star.set_visible(palette.built_in and self.rack.window.is_favorite(palette.key))
        self.badge.set_visible(loaded)
        count = sum(1 for c in palette.colors if c)
        self.count.set_text(ngettext("%d color", "%d colors", count) % count)
        self.more.set_tooltip_text(_("More for %s") % name)
        self.more.get_accessible().set_name(_("More for %s") % name)
        self.get_accessible().set_name(name)
        self.strip.set_colors(palette.colors)
        self.strip.queue_draw()

    def shown_name(self):
        return self.name.get_text()


class Section(Gtk.Box):
    """A heading that opens and closes, with the palettes of one collection (or your own) under it."""

    def __init__(self, rack, key, title):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, margin_start=12, margin_end=12)
        self.key = key
        heading = Gtk.Box(spacing=8)
        self.title = Gtk.Label(label=title, xalign=0)
        self.title.get_style_context().add_class("xl-heading")
        heading.pack_start(self.title, False, False, 0)
        self.count = Gtk.Label(xalign=0)
        self.count.get_style_context().add_class("dim-label")
        self.count.get_style_context().add_class("xl-small")
        heading.pack_start(self.count, False, False, 0)
        self.expander = Gtk.Expander(label_widget=heading, margin_top=6, margin_bottom=6)
        self.flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, valign=Gtk.Align.START,
                                min_children_per_line=1, max_children_per_line=8, column_spacing=18,
                                row_spacing=12, margin_top=8, margin_bottom=6, activate_on_single_click=False)
        self.flow.set_sort_func(rack.order)
        self.flow.set_filter_func(rack.matches)
        self.flow.connect("child-activated", lambda _f, card: rack.load(card.key))
        self.flow.get_accessible().set_name(title)
        self.expander.add(self.flow)
        self.expander.connect("notify::expanded", lambda *_a: rack.section_toggled(self))
        self.pack_start(self.expander, False, False, 0)
        self.cards = 0

    def show_count(self, count):
        self.count.set_text(ngettext("%d palette", "%d palettes", count) % count)


class Rack(Gtk.Window):
    """The Rack, for a picker window: it reads and changes the picker's palettes through it, so each
    change can be undone there."""

    def __init__(self, window):
        super().__init__(title=_("Palette Rack"), transient_for=window, destroy_with_parent=True,
                         type_hint=Gdk.WindowTypeHint.NORMAL, skip_taskbar_hint=True)
        self.window = window
        self.cards = {}
        settings = window.settings
        width, height = settings.get("rack_size") or [0, 0]
        self.set_default_size(max(width, 340) if width else 460,
                              max(height, 300) if height else window.get_size()[1])
        self.sort = settings.get("rack_sort") if settings.get("rack_sort") in SORTS else "mine"
        self.open = set(settings.get("rack_open") or [])    # the sections left open
        self.searching = False

        header = Gtk.HeaderBar(title=_("Palette Rack"), show_close_button=True)
        self.set_titlebar(header)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        tools = Gtk.Box(spacing=6, margin_start=16, margin_end=16, margin_top=12, margin_bottom=6)
        new = Gtk.Button.new_with_mnemonic(_("_New…"))
        new.set_tooltip_text(_("A new, empty palette (Ctrl+N)"))
        new.connect("clicked", lambda _b: self.window.new_palette(self))
        tools.pack_start(new, False, False, 0)
        made = Gtk.Button.new_with_mnemonic(_("_Generate…"))
        made.set_tooltip_text(_("A palette made from the picker's color by a color harmony (Ctrl+G)"))
        made.connect("clicked", lambda _b: self.window.generate_palette(self))
        tools.pack_start(made, False, False, 0)
        imports = Gtk.Button.new_with_mnemonic(_("_Import…"))
        imports.set_tooltip_text(_("Import a GIMP palette (Ctrl+O)"))
        imports.connect("clicked", lambda _b: self.window.import_palette(self))
        tools.pack_start(imports, False, False, 0)
        self.search = Gtk.SearchEntry(placeholder_text=_("Search"), hexpand=True, width_chars=8)
        self.search.set_tooltip_text(_("Find a palette by its name, or by a color in it: #3465a4 (Ctrl+F)"))
        self.search.connect("search-changed", lambda _e: self.refilter())
        self.sort_combo = Gtk.ComboBoxText(tooltip_text=_("The order of the palettes"))
        for key, label in SORTS.items():
            self.sort_combo.append(key, label)
        self.sort_combo.set_active_id(self.sort)
        self.sort_combo.connect("changed", self.on_sort)
        tools.pack_end(self.sort_combo, False, False, 0)
        outer.pack_start(tools, False, False, 0)
        finding = Gtk.Box(margin_start=16, margin_end=16, margin_bottom=8)     # the search, on a row of its own
        finding.pack_start(self.search, True, True, 0)
        outer.pack_start(finding, False, False, 0)

        stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_bottom=12)
        self.sections = {}
        for key, title in [(YOURS, _("Your Palettes"))] + [(t, _(t)) for t, _keys in palettes.COLLECTIONS]:
            section = self.sections[key] = Section(self, key, title)
            section.expander.set_expanded(key in self.open)
            stack.pack_start(section, False, False, 0)
        self.nothing = Gtk.Label(label=_("No palettes match."), margin=24)
        self.nothing.get_style_context().add_class("dim-label")
        self.nothing.set_no_show_all(True)
        stack.pack_start(self.nothing, False, False, 0)
        scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        scroller.add(stack)
        outer.pack_start(scroller, True, True, 0)

        outer.pack_start(Gtk.Separator(), False, False, 0)
        hint = Gtk.Label(label=_("Click a palette to show it in the picker. Hover a color to see its value; drag "
                                 "it to a new place in its palette, onto another, the Pantry or the picker."),
                         xalign=0, wrap=True, margin_start=16, margin_end=16, margin_top=8, margin_bottom=8)
        hint.get_style_context().add_class("dim-label")
        hint.get_style_context().add_class("xl-small")
        outer.pack_start(hint, False, False, 0)
        self.add(outer)

        keys = Gtk.AccelGroup()
        for accel, run in (("<Primary>z", window.undo), ("<Primary><Shift>z", window.redo),
                           ("<Primary>y", window.redo), ("<Primary>r", self.close_rack),
                           ("<Primary>w", self.close_rack), ("<Primary>f", self.search.grab_focus),
                           ("<Primary>n", lambda: self.window.new_palette(self)),
                           ("<Primary>g", lambda: self.window.generate_palette(self)),
                           ("<Primary>o", lambda: self.window.import_palette(self))):
            key, mods = Gtk.accelerator_parse(accel)
            keys.connect(key, mods, 0, lambda *_a, run=run: run() or True)
        self.add_accel_group(keys)
        self.connect("key-press-event", self.on_key)
        self.connect("delete-event", lambda *_a: self.close_rack() or True)
        outer.show_all()
        header.show_all()
        self.refresh()

    # --- showing it

    def open_rack(self):
        if not self.get_visible():
            self.place()
            self.open_section(self.section_of(self.window.palette_id))
        self.present()

    def close_rack(self):
        if self.get_visible():
            self.window.settings["rack_size"] = list(self.get_size())
            self.hide()
            self.window.present()

    def place(self):
        """Beside the picker, where there's room. (On Wayland the desktop places windows itself.)"""
        x, y = self.window.get_position()
        width, _height = self.window.get_size()
        own, _h = self.get_size()
        display = self.get_display()
        monitor = display.get_monitor_at_window(self.window.get_window()) if self.window.get_window() else None
        area = monitor.get_workarea() if monitor else None
        right = x + width + 12
        if area and right + own > area.x + area.width and x - own - 12 >= area.x:
            right = x - own - 12        # no room on the right: on the left instead
        self.move(right, y)

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            if self.search.get_text():
                self.search.set_text("")
            else:
                self.close_rack()
            return True
        return False

    # --- the palettes

    # --- the sections

    @staticmethod
    def section_of(key):
        return palettes.COLLECTION_OF.get(key, YOURS)

    def section_toggled(self, section):
        if self.searching:
            return      # a search opens the sections with matches; it doesn't change which are left open
        if section.expander.get_expanded():
            self.open.add(section.key)
        else:
            self.open.discard(section.key)
        self.window.settings["rack_open"] = [key for key in self.sections if key in self.open]

    def open_section(self, key):
        if key in self.sections and not self.sections[key].expander.get_expanded():
            self.sections[key].expander.set_expanded(True)

    # --- the palettes

    def refresh(self):
        """Brings the cards up to date with the palettes: called whenever they change."""
        store = self.window.store
        keys = store.keys()
        for key in list(self.cards):
            if key not in keys:
                card = self.cards.pop(key)
                card.get_parent().remove(card)
        for key in keys:
            card = self.cards.get(key)
            if card is None:
                card = self.cards[key] = Card(self, key)
                card.update(store.get(key), key == self.window.palette_id)     # before it's sorted
                self.sections[self.section_of(key)].flow.add(card)
                card.show()
            card.update(store.get(key), key == self.window.palette_id)
        for section in self.sections.values():
            section.flow.invalidate_sort()
        self.refilter()

    def order(self, one, other):
        """Within a section: in the order they were made (or are listed in), or by name."""
        def place(card):
            index = self.window.store.keys().index(card.key)
            if self.sort == "name":
                return (card.shown_name().casefold(), index)
            return (index,)
        a, b = place(one), place(other)
        return (a > b) - (a < b)

    def matches(self, card):
        query = self.search.get_text().strip().casefold()
        if not query:
            return True
        if query in card.shown_name().casefold():
            return True
        found = colors.parse(query) if query.startswith("#") or query.startswith("rgb") else None
        if found:
            wanted = colors.hex_of(found["rgb"]).lower()
            return any(c and c.lower() == wanted for c in card.palette.colors)
        return False

    def refilter(self):
        """Shows the palettes that match the search. While searching, only the sections with a match
        show, and they're open; afterwards, the sections are as they were."""
        searching = bool(self.search.get_text().strip())
        found = {key: 0 for key in self.sections}
        total = {key: 0 for key in self.sections}
        for card in self.cards.values():
            key = self.section_of(card.key)
            total[key] += 1
            found[key] += self.matches(card)
        self.searching = True
        for key, section in self.sections.items():
            section.flow.invalidate_filter()
            section.show_count(found[key] if searching else total[key])
            section.set_visible(found[key] > 0 if searching else total[key] > 0)
            section.expander.set_expanded(searching or key in self.open)
        self.searching = False
        self.nothing.set_visible(sum(found.values()) == 0)

    def on_sort(self, combo):
        self.sort = combo.get_active_id() or "mine"
        self.window.settings["rack_sort"] = self.sort
        for section in self.sections.values():
            section.flow.invalidate_sort()

    def load(self, key):
        self.open_section(self.section_of(key))
        self.window.set_palette(key)
        self.window.save()

    def open_menu(self, key, event, button=None):
        palette = self.window.store.get(key)
        if palette is None:
            return
        menu = Gtk.Menu()
        entries = [(_("_Show in the Picker"), lambda: self.load(key)),
                   (_("_Duplicate…"), lambda: self.window.duplicate_palette(key, self))]
        if palette.built_in:
            favorite = self.window.is_favorite(key)
            entries.append((_("Remove from _Favorites") if favorite else _("Add to _Favorites"),
                            lambda: self.window.set_favorite(key, not favorite)))
        else:
            entries.append((_("_Rename…"), lambda: self.window.rename_palette(key, self)))
        sorts = [(_("By _Hue"), "hue"), (_("By _Lightness"), "lightness"), (_("By _Chroma"), "chroma"),
                 (_("_Reverse"), "reverse")]
        entries.append((_("Sort a _Copy") if palette.built_in else _("_Sort Colors"),
                        [(label, lambda how=how: self.window.sort_palette(key, how)) for label, how in sorts]))
        entries.append((_("_Export as a GIMP Palette…"), lambda: self.window.export_palette(key, self)))
        if not palette.built_in:
            entries += [None, (_("De_lete"), lambda: self.window.delete_palette(key))]
        for entry in entries:
            if entry is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            item = Gtk.MenuItem.new_with_mnemonic(entry[0])
            if isinstance(entry[1], list):
                submenu = Gtk.Menu()
                for label, run in entry[1]:
                    sub = Gtk.MenuItem.new_with_mnemonic(label)
                    sub.connect("activate", lambda _i, run=run: run())
                    submenu.append(sub)
                item.set_submenu(submenu)
            else:
                item.connect("activate", lambda _i, run=entry[1]: run())
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self, None)
        if event is not None:
            menu.popup_at_pointer(event)
        else:
            anchor = button or self.cards[key]
            menu.popup_at_widget(anchor, Gdk.Gravity.SOUTH_EAST, Gdk.Gravity.NORTH_EAST, None)
