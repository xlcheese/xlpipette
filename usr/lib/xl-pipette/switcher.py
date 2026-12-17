# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The palette switcher: the button beside the Palette heading, which shows the palette shown, and the
popover it opens to choose another.

The popover lists the palettes shown lately and My Palettes, each as a strip of its colors and its name.
A search looks in My Palettes and in the Extended Library, by name and by color; the colors that matched
are drawn wider. At the bottom, a way into the Extended Library, in the Rack."""

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, Gtk, Pango

import palettes
import search
import swatches
from i18n import _


class Row(Gtk.ListBoxRow):
    def __init__(self, key, section, name, tag, colors_, marked=()):
        super().__init__()
        self.key, self.section = key, section
        box = Gtk.Box(spacing=8, margin_start=6, margin_end=6, margin_top=3, margin_bottom=3)
        strip = swatches.MiniStrip(64, 14)
        strip.set_colors(colors_, marked)
        box.pack_start(strip, False, False, 0)
        label = Gtk.Label(label=name, xalign=0, ellipsize=Pango.EllipsizeMode.END)
        box.pack_start(label, True, True, 0)
        if tag:
            where = Gtk.Label(label=tag, xalign=1, ellipsize=Pango.EllipsizeMode.END, max_width_chars=14)
            where.get_style_context().add_class("dim-label")
            where.get_style_context().add_class("xl-small")
            box.pack_start(where, False, False, 0)
        self.add(box)
        self.get_accessible().set_name(f"{name}, {tag}" if tag else name)


class Switcher(Gtk.Popover):
    """The popover. window gives the palettes: store, my_palettes(), recent_palettes, palette_id, and
    set_palette(key) and browse_library() for the choice."""

    def __init__(self, window, relative_to):
        super().__init__(relative_to=relative_to, position=Gtk.PositionType.BOTTOM)
        self.window = window
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=8)
        self.search = Gtk.SearchEntry(placeholder_text=_("A name or a color: blue, pastel, #e63946"),
                                      width_chars=34)
        self.search.get_accessible().set_name(_("Search palettes by name or color"))
        self.search.connect("search-changed", lambda _e: self.fill())
        self.search.connect("activate", self.on_activate)
        self.search.connect("key-press-event", self.on_search_key)
        box.pack_start(self.search, False, False, 0)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.BROWSE, activate_on_single_click=True)
        self.list.set_header_func(self.header)
        self.list.connect("row-activated", lambda _l, row: self.choose(row.key))
        self.list.get_accessible().set_name(_("Palettes"))
        self.scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                           max_content_height=380, min_content_width=300)
        self.scroller.add(self.list)
        box.pack_start(self.scroller, True, True, 0)
        self.nothing = Gtk.Label(label=_("No palettes match."), margin=10, xalign=0)
        self.nothing.get_style_context().add_class("dim-label")
        self.nothing.set_no_show_all(True)
        box.pack_start(self.nothing, False, False, 0)
        box.pack_start(Gtk.Separator(), False, False, 0)
        browse = Gtk.ModelButton(text=_("Browse the Extended Library…"))
        browse.set_tooltip_text(_("Every palette that comes with xl-Pipette, in the Palette Rack"))
        browse.connect("clicked", lambda _b: self.browse())
        box.pack_start(browse, False, False, 0)
        box.show_all()
        self.add(box)
        self.connect("show", self.on_show)
        self.connect("key-press-event", self.on_key)

    # --- what's listed

    def named(self, key):
        palette = self.window.store.get(key)
        return self.window.shown_name(palette), palette

    def where(self, key):
        """A palette's place, as a tag: its collection; nothing for one of My Palettes."""
        if self.window.in_mine(key):
            return ""
        return _(palettes.COLLECTION_OF.get(key, ""))

    def fill(self):
        for row in self.list.get_children():
            self.list.remove(row)
        query = self.search.get_text().strip()
        mine = self.window.my_palettes()
        rows = []
        if query:
            def found(keys, section, tagged):
                hits = []
                for key in keys:
                    name, palette = self.named(key)
                    where = _(palettes.COLLECTION_OF[key]) if palette.built_in else _("Yours")
                    match = search.search(query, name, where, palette.colors)
                    if match:
                        hits.append((-match.score, len(hits), key, name, where, palette, match))
                for _score, _n, key, name, where, palette, match in sorted(hits):
                    rows.append(Row(key, section, name, where if tagged else "", palette.colors, match.marked))
            found(mine, _("My Palettes"), False)
            found([key for key in palettes.BUILT_IN if key not in mine], _("In the Extended Library"), True)
        else:
            for key in self.window.recent_palettes:
                if self.window.store.get(key):
                    name, palette = self.named(key)
                    rows.append(Row(key, _("Recent"), name, self.where(key), palette.colors))
            for key in mine:
                name, palette = self.named(key)
                rows.append(Row(key, _("My Palettes"), name, "", palette.colors))
        for row in rows:
            self.list.add(row)
            row.show_all()
        shown = next((row for row in rows if row.key == self.window.palette_id), None)
        if shown is not None and not query:
            self.list.select_row(shown)
        else:
            self.list.unselect_all()
        self.nothing.set_visible(not rows)
        self.scroller.set_visible(bool(rows))

    @staticmethod
    def header(row, before):
        if before is not None and before.section == row.section:
            row.set_header(None)
            return
        label = Gtk.Label(label=row.section, xalign=0, margin_start=6, margin_top=8 if before else 2,
                          margin_bottom=2)
        label.get_style_context().add_class("dim-label")
        label.get_style_context().add_class("xl-small")
        label.get_style_context().add_class("xl-heading")
        row.set_header(label)

    # --- choosing

    def on_show(self, _popover):
        """The palette shown has the focus, so the search's hint shows; typing goes to the search."""
        self.search.set_text("")
        self.fill()
        row = self.list.get_selected_row() or (self.list.get_children() or [None])[0]
        (row or self.search).grab_focus()

    def on_key(self, _popover, event):
        if self.search.has_focus() or not event.string or not event.string.isprintable() or event.state & (
                Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK | Gdk.ModifierType.META_MASK):
            return False
        self.search.grab_focus_without_selecting()
        return self.search.handle_event(event)

    def choose(self, key):
        self.popdown()
        self.window.set_palette(key)
        self.window.save()

    def browse(self):
        self.popdown()
        self.window.browse_library()

    def on_activate(self, _entry):
        rows = self.list.get_children()
        if rows and self.search.get_text().strip():
            self.choose(rows[0].key)        # Enter takes the best match

    def on_search_key(self, _entry, event):
        if event.keyval == Gdk.KEY_Down:
            rows = self.list.get_children()
            if rows:
                selected = self.list.get_selected_row() or rows[0]
                selected.grab_focus()
                return True
        return False
