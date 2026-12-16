# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Palette Rack: every palette, in a window of its own beside the picker.

Two pages, switched in the title bar. My Palettes is a bookmark list: the palettes you made and the
built-in ones you starred, in the order of the picker's palette list; drag one by its handle to move it.
The Extended Library is every palette that comes with xl-Pipette, in two columns, with a search by name
and by color. New, Generate (from the picker's color, an image or the screen) and Import sit above
both.

Each palette is a strip of its colors. Hovering a color widens it and shows its value; clicking the strip
shows that palette in the picker. Colors can be dragged out of a strip, and dropped on one of your own
palettes to add them to it."""

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

import cairo

import colors
import dnd
import names
import palettes
import search
import swatches
from i18n import _, ngettext

MINE, LIBRARY = "mine", "library"       # the Rack's two pages
STRIP = {MINE: (48, 220), LIBRARY: (36, 150)}  # a strip's height and narrowest width, on each page
RING = 4                # room around a strip for the ring that marks the palette shown
VALUE_FONT = "Ubuntu Mono, monospace 10"   # a hovered color's value
PALETTE_TARGET = "XL_PIPETTE_PALETTE"   # a palette dragged by its handle, to a new place in My Palettes


def accent(widget):
    found, color = widget.get_style_context().lookup_color("theme_selected_bg_color")
    return (color.red, color.green, color.blue) if found else (0.24, 0.56, 0.82)


class Strip(Gtk.DrawingArea):
    """A palette's colors side by side. The one under the pointer grows, to show its value."""

    def __init__(self, card, height, width):
        super().__init__(has_tooltip=True)
        self.card = card
        self.colors = []
        self.weights = []
        self.marked = set()         # colors a search picked out: drawn wider, with a mark
        self.hover = None
        self.drop_over = False
        self.drop_place = None      # where a dropped color would go: before the drop_place-th color
        self.ticking = False
        self.set_size_request(width, height + 2 * RING)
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
        self.connect("drag-begin", lambda *_a: self.set_hover(None))   # the color has left: no value to show
        dnd.Target(self, self.dropped, lambda *_a: not self.card.palette.built_in, self.drop_hover)

    def set_colors(self, colors_):
        colors_ = [c for c in colors_ if c]
        if colors_ != self.colors:
            self.colors = colors_
            self.weights = [1.0] * len(colors_)
            self.hover = None
            self.queue_draw()

    # --- the stripes, and the one that grows

    def value_width(self):
        """The room a color's value takes, drawn in its stripe, with a little to spare."""
        if Strip.value_room is None:
            layout = self.create_pango_layout("888888")
            layout.set_font_description(Pango.FontDescription.from_string(VALUE_FONT))
            Strip.value_room = layout.get_pixel_size()[0] + 14
        return Strip.value_room

    value_room = None

    def grown(self):
        """How much the color under the pointer grows: just enough for its value to fit, whatever the length
        of the palette, or a little if it fits already."""
        others = sum(swatches.MARK_WEIGHT if c in self.marked else 1.0
                     for i, c in enumerate(self.colors) if i != self.hover) or 1.0
        width = self.get_allocated_width() - 2 * RING
        want = self.value_width()
        if width <= want * 1.2:
            return 4 * others       # too narrow to fit: most of the strip
        return max(want * others / (width - want), 1.6)

    def set_marked(self, marked):
        marked = set(marked)
        if marked != self.marked:
            self.marked = marked
            self.set_hover(self.hover, force=True)

    def targets(self):
        return [self.grown() if i == self.hover else swatches.MARK_WEIGHT if c in self.marked else 1.0
                for i, c in enumerate(self.colors)]

    def set_hover(self, index, force=False):
        if index != self.hover or force:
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
            for color, (x, w) in zip(self.colors, self.stripes()):
                if color in self.marked:        # picked out by a search: a light line over, a dark one under
                    cr.rectangle(x, RING, w, 3)
                    cr.set_source_rgba(1, 1, 1, 0.7)
                    cr.fill()
                    cr.rectangle(x, height - RING - 3, w, 3)
                    cr.set_source_rgba(0, 0, 0, 0.55)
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
            font = Pango.FontDescription.from_string(VALUE_FONT)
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
            self.card.rack.open_menu(self.card.key, event, None, self.card.page)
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


class Card(Gtk.Box):
    """One palette in the Rack: its strip, and under it its name, where it's from and how many colors it
    has, "Shown" if it's the palette in the picker, and its menu; beside it, a star for a built-in one,
    to keep it in My Palettes."""

    def __init__(self, rack, key, page):
        super().__init__(spacing=4)
        self.rack, self.key, self.page = rack, key, page
        self.palette = None
        self.loaded = False
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.strip = Strip(self, *STRIP[page])
        box.pack_start(self.strip, False, False, 0)
        row = Gtk.Box(spacing=6, margin_start=RING, margin_end=RING - 2)
        self.name = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.name.get_style_context().add_class("xl-heading")
        row.pack_start(self.name, False, False, 0)
        self.kind = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.kind.get_style_context().add_class("dim-label")
        self.kind.get_style_context().add_class("xl-small")
        if page == MINE:
            row.pack_start(self.kind, False, True, 0)
        self.badge = Gtk.Label(label=_("Shown"), tooltip_text=_("The palette shown in the picker"),
                               valign=Gtk.Align.CENTER)
        self.badge.get_style_context().add_class("xl-badge")
        self.badge.set_no_show_all(True)
        row.pack_start(self.badge, False, False, 0)
        self.more = Gtk.Button(relief=Gtk.ReliefStyle.NONE, focus_on_click=False)
        self.more.set_image(Gtk.Image.new_from_icon_name("view-more-symbolic", Gtk.IconSize.MENU))
        self.more.connect("clicked", lambda button: self.rack.open_menu(self.key, None, button, self.page))
        row.pack_end(self.more, False, False, 0)
        box.pack_start(row, False, False, 0)
        if page == LIBRARY:       # two columns leave little room: where it's from goes on a line of its own
            self.kind.set_margin_start(RING)
            box.pack_start(self.kind, False, False, 0)
        self.pack_start(box, True, True, 0)
        self.star = Gtk.Button(relief=Gtk.ReliefStyle.NONE, focus_on_click=False, valign=Gtk.Align.CENTER)
        self.star.set_image(Gtk.Image.new_from_icon_name("non-starred-symbolic", Gtk.IconSize.LARGE_TOOLBAR))
        self.star.connect("clicked", lambda _b: self.rack.window.set_in_mine(self.key, not self.starred()))
        self.pack_start(self.star, False, False, 0)
        self.show_all()

    def starred(self):
        return self.rack.window.in_mine(self.key)

    def update(self, palette, loaded):
        self.palette, self.loaded = palette, loaded
        name = self.rack.window.shown_name(palette)
        self.name.set_text(name)
        self.name.set_tooltip_text(name)
        count = sum(1 for c in palette.colors if c)
        where = _(palettes.COLLECTION_OF[palette.key]) if palette.built_in else _("Yours")
        # TRANSLATORS: under a palette in the Rack: "36 colors · Basics", or "5 colors · Yours"
        self.kind.set_text(_("%(colors)s · %(where)s") % {
            "colors": ngettext("%d color", "%d colors", count) % count, "where": where})
        self.badge.set_visible(loaded)
        starred = self.starred()
        set_star(self.star, starred)
        if palette.built_in:
            self.star.set_opacity(1)
            self.star.set_sensitive(True)
            tip = _("Remove %s from My Palettes") if starred else _("Add %s to My Palettes")
            self.star.set_tooltip_text(tip % name)
            self.star.get_accessible().set_name(tip % name)
        else:
            self.star.set_opacity(0)         # yours are always in My Palettes: the room keeps them in line
            self.star.set_sensitive(False)
            self.star.set_tooltip_text(None)
        self.more.set_tooltip_text(_("More for %s") % name)
        self.more.get_accessible().set_name(_("More for %s") % name)
        self.strip.set_colors(palette.colors)
        self.strip.queue_draw()

    def shown_name(self):
        return self.name.get_text()


def set_star(button, starred, size=Gtk.IconSize.LARGE_TOOLBAR):
    """A star button, filled and gold when starred."""
    button.get_image().set_from_icon_name("starred-symbolic" if starred else "non-starred-symbolic", size)
    style = button.get_style_context()
    (style.add_class if starred else style.remove_class)("xl-starred")


class Grip(Gtk.DrawingArea):
    """The handle a palette in My Palettes is dragged by: six dots."""

    def __init__(self):
        super().__init__()
        self.set_size_request(22, -1)

    def do_draw(self, cr):
        fg = self.get_style_context().get_color(self.get_state_flags())
        width, height = self.get_allocated_width(), self.get_allocated_height()
        cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.5)
        for dx in (-2.5, 2.5):
            for dy in (-6, 0, 6):
                cr.arc(width / 2 + dx, height / 2 + dy - 8, 1.5, 0, 6.3)
                cr.fill()
        return True


class MineRow(Gtk.ListBoxRow):
    """A palette in My Palettes: its handle, then its card."""

    def __init__(self, rack, key):
        super().__init__(activatable=False, selectable=False)
        self.rack, self.key = rack, key
        box = Gtk.Box(spacing=2, margin_top=4, margin_bottom=4, margin_end=6)
        self.grip = Gtk.EventBox()
        self.grip.add(Grip())
        self.grip.set_tooltip_text(_("Drag to change the order"))
        self.grip.connect("realize", lambda w: w.get_window().set_cursor(
            Gdk.Cursor.new_from_name(w.get_display(), "grab")))
        self.grip.drag_source_set(Gdk.ModifierType.BUTTON1_MASK,
                                  [Gtk.TargetEntry.new(PALETTE_TARGET, Gtk.TargetFlags.SAME_APP, 0)],
                                  Gdk.DragAction.MOVE)
        self.grip.connect("drag-begin", self.on_drag_begin)
        self.grip.connect("drag-data-get", lambda _w, _c, data, _i, _t: data.set(
            Gdk.Atom.intern(PALETTE_TARGET, False), 8, self.key.encode()))
        self.grip.connect("drag-end", lambda *_a: self.set_opacity(1) or self.rack.end_palette_drag())
        box.pack_start(self.grip, False, False, 0)
        self.card = Card(rack, key, MINE)
        box.pack_start(self.card, True, True, 0)
        self.add(box)
        self.connect("popup-menu", lambda _r: self.rack.open_menu(self.key, None, self.card.more, MINE) or True)
        box.show_all()

    def on_drag_begin(self, grip, context):
        """The row itself follows the pointer, and its place is dimmed until it's dropped."""
        width, height = self.get_allocated_width(), self.get_allocated_height()
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        cr = cairo.Context(surface)
        found, bg = self.get_style_context().lookup_color("theme_base_color")
        cr.set_source_rgba(*((bg.red, bg.green, bg.blue, 0.92) if found else (1, 1, 1, 0.92)))
        cr.paint()
        self.draw(cr)
        x, y = grip.translate_coordinates(self, grip.get_allocated_width() // 2, grip.get_allocated_height() // 2)
        surface.set_device_offset(-x, -y)
        Gtk.drag_set_icon_surface(context, surface)
        self.set_opacity(0.45)
        self.rack.begin_palette_drag(self.key)


class Rack(Gtk.Window):
    """The Rack, for a picker window: it reads and changes the picker's palettes through it, so each
    change can be undone there. Two pages, switched in its title bar: My Palettes, in the order of the
    picker's list, and the Extended Library, every palette that comes with xl-Pipette."""

    def __init__(self, window):
        super().__init__(title=_("Palette Rack"), transient_for=window, destroy_with_parent=True,
                         type_hint=Gdk.WindowTypeHint.NORMAL, skip_taskbar_hint=True)
        self.window = window
        self.mine_rows = {}
        self.library_cards = {}
        self.found = {}         # a search's matches in the Extended Library, by key
        settings = window.settings
        width, height = settings.get("rack_size") or [0, 0]
        self.set_default_size(max(width, 380) if width else 580,
                              max(height, 300) if height else window.get_size()[1])

        header = Gtk.HeaderBar(title=_("Palette Rack"), show_close_button=True)
        self.set_titlebar(header)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        switch = Gtk.StackSwitcher(stack=self.stack)
        switch.get_accessible().set_name(_("Palette Rack"))
        header.set_custom_title(switch)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        tools = Gtk.Box(spacing=6, margin_start=16, margin_end=16, margin_top=12, margin_bottom=6)
        new = Gtk.Button.new_with_mnemonic(_("_New…"))
        new.set_tooltip_text(_("A new, empty palette (Ctrl+N)"))
        new.connect("clicked", lambda _b: self.window.new_palette(self))
        tools.pack_start(new, False, False, 0)
        made = Gtk.MenuButton(use_underline=True, label=_("_Generate"), always_show_image=True,
                              image_position=Gtk.PositionType.RIGHT,
                              image=Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.BUTTON))
        made.set_tooltip_text(_("A palette from the picker's color, from an image, or from the screen"))
        ways = Gtk.Menu()
        for label, accel, run in (
                (_("From the Picker's _Color…"), "<Primary>g", lambda: self.window.generate_palette(self)),
                (_("From an _Image…"), None, lambda: self.window.picture_palette(self, "image")),
                (_("From a Screen _Selection…"), "<Primary><Shift>d", lambda: self.window.picture_palette(self, "screen"))):
            item = Gtk.MenuItem.new_with_mnemonic(label)
            if accel:
                item.get_child().set_accel(*Gtk.accelerator_parse(accel))
            item.connect("activate", lambda _i, run=run: run())
            ways.append(item)
        ways.show_all()
        made.set_popup(ways)
        tools.pack_start(made, False, False, 0)
        imports = Gtk.Button.new_with_mnemonic(_("_Import…"))
        imports.set_tooltip_text(_("Import a GIMP palette (Ctrl+O)"))
        imports.connect("clicked", lambda _b: self.window.import_palette(self))
        tools.pack_start(imports, False, False, 0)
        outer.pack_start(tools, False, False, 0)
        outer.pack_start(self.stack, True, True, 0)

        # My Palettes: a list in your order, rearranged by dragging a palette by its handle
        mine = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_start=10, margin_end=10, margin_bottom=12)
        intro = Gtk.Label(label=_("Your palettes, and the Extended Library palettes you starred: the picker's "
                                  "list. Drag a palette by its handle to change their order."),
                          xalign=0, wrap=True, margin_start=6, margin_top=4, margin_bottom=6)
        intro.get_style_context().add_class("dim-label")
        intro.get_style_context().add_class("xl-small")
        mine.pack_start(intro, False, False, 0)
        self.mine_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.mine_list.get_style_context().add_class("xl-rack-list")
        self.mine_list.set_sort_func(self.mine_order)
        self.mine_list.get_accessible().set_name(_("My Palettes"))
        mine.pack_start(self.mine_list, False, False, 0)
        self.mine_scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.mine_scroller.add(mine)
        # A palette dragged by its handle: the others make way as it moves, and the list scrolls near its ends
        self.mine_scroller.drag_dest_set(0, [Gtk.TargetEntry.new(PALETTE_TARGET, Gtk.TargetFlags.SAME_APP, 0)],
                                         Gdk.DragAction.MOVE)
        self.mine_scroller.connect("drag-motion", self.on_mine_motion)
        self.mine_scroller.connect("drag-leave", lambda *_a: self.set_scrolling(None))
        self.mine_scroller.connect("drag-drop", self.on_mine_drop)
        self.mine_scroller.connect("drag-data-received", self.on_mine_data)
        self.dragging = None        # the key of the palette being dragged by its handle
        self.pointer_y = None       # where it is, in the scroller, while the list scrolls by itself
        self.scrolling = None
        self.stack.add_titled(self.mine_scroller, MINE, _("My Palettes"))

        # The Extended Library: every built-in palette, in two columns, with a search
        library = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.search = Gtk.SearchEntry(placeholder_text=_("A name or a color: retro, blue, pastel, warm, #e63946"),
                                      hexpand=True, width_chars=8, margin_start=16, margin_end=16, margin_top=4)
        self.search.set_tooltip_text(_("Find a palette by its name, or by its colors: a word such as blue, "
                                       "pastel or warm, or a code such as #e63946 (Ctrl+F)"))
        self.search.get_accessible().set_name(_("Search the Extended Library by name or color"))
        self.search.connect("search-changed", lambda _e: self.refilter())
        library.pack_start(self.search, False, False, 0)
        self.library_hint = Gtk.Label(xalign=0, wrap=True, margin_start=16, margin_end=16, margin_top=6,
                                      margin_bottom=4)
        self.library_hint.get_style_context().add_class("dim-label")
        self.library_hint.get_style_context().add_class("xl-small")
        library.pack_start(self.library_hint, False, False, 0)
        self.flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, valign=Gtk.Align.START,
                                min_children_per_line=2, max_children_per_line=2, column_spacing=12,
                                row_spacing=10, margin=12, margin_top=6, activate_on_single_click=False)
        self.flow.set_sort_func(self.library_order)
        self.flow.set_filter_func(lambda child: not self.searching() or child.get_child().key in self.found)
        self.flow.get_accessible().set_name(_("Extended Library"))
        stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        stack.pack_start(self.flow, False, False, 0)
        self.nothing = Gtk.Label(label=_("No palettes match."), margin=24)
        self.nothing.get_style_context().add_class("dim-label")
        self.nothing.set_no_show_all(True)
        stack.pack_start(self.nothing, False, False, 0)
        self.library_scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.library_scroller.add(stack)
        library.pack_start(self.library_scroller, True, True, 0)
        self.stack.add_titled(library, LIBRARY, _("Extended Library"))
        self.library_page = library

        outer.pack_start(Gtk.Separator(), False, False, 0)
        hint = Gtk.Label(label=_("Click a palette to show it in the picker. Hover a color to see its value; drag "
                                 "it to a new place in its palette, onto another, the Pantry or the picker."),
                         xalign=0, wrap=True, margin_start=16, margin_end=16, margin_top=8, margin_bottom=8)
        hint.get_style_context().add_class("dim-label")
        hint.get_style_context().add_class("xl-small")
        outer.pack_start(hint, False, False, 0)
        self.add(outer)

        for key in palettes.BUILT_IN:
            card = self.library_cards[key] = Card(self, key, LIBRARY)
            child = Gtk.FlowBoxChild()
            child.add(card)
            child.connect("popup-menu", lambda _c, key=key: self.open_menu(
                key, None, self.library_cards[key].more, LIBRARY) or True)
            self.flow.add(child)
            child.show()

        keys = Gtk.AccelGroup()
        for accel, run in (("<Primary>z", window.undo), ("<Primary><Shift>z", window.redo),
                           ("<Primary>y", window.redo), ("<Primary>r", self.close_rack),
                           ("<Primary>w", self.close_rack), ("<Primary>f", self.find),
                           ("<Primary>n", lambda: self.window.new_palette(self)),
                           ("<Primary>g", lambda: self.window.generate_palette(self)),
                           ("<Primary><Shift>d", lambda: self.window.picture_palette(self, "screen")),
                           ("<Primary>o", lambda: self.window.import_palette(self))):
            key, mods = Gtk.accelerator_parse(accel)
            keys.connect(key, mods, 0, lambda *_a, run=run: run() or True)
        self.add_accel_group(keys)
        self.connect("key-press-event", self.on_key)
        self.connect("delete-event", lambda *_a: self.close_rack() or True)
        outer.show_all()
        header.show_all()
        self.stack.set_visible_child_name(settings.get("rack_page") if settings.get("rack_page") == LIBRARY
                                          else MINE)
        self.stack.connect("notify::visible-child-name", self.on_page)
        self.refresh()

    # --- showing it

    def open_rack(self, page=None):
        if not self.get_visible():
            self.place()
        if page:
            self.stack.set_visible_child_name(page)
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

    def page(self):
        return self.stack.get_visible_child_name()

    def on_page(self, *_args):
        self.window.settings["rack_page"] = self.page()

    def find(self):
        """Ctrl+F: the Extended Library's search."""
        self.stack.set_visible_child_name(LIBRARY)
        self.search.grab_focus()

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            if self.page() == LIBRARY and self.search.get_text():
                self.search.set_text("")
            else:
                self.close_rack()
            return True
        return False

    # --- the palettes

    @property
    def cards(self):
        """Every card, by key: a palette in My Palettes by its card there."""
        found = dict(self.library_cards)
        found.update({key: row.card for key, row in self.mine_rows.items()})
        return found

    def refresh(self):
        """Brings the cards up to date with the palettes: called whenever they change."""
        store = self.window.store
        mine = self.window.my_palettes()
        self.mine_index = {key: i for i, key in enumerate(mine)}
        for key in list(self.mine_rows):
            if key not in self.mine_index:
                self.mine_list.remove(self.mine_rows.pop(key))
        for key in mine:
            row = self.mine_rows.get(key)
            if row is None:
                row = self.mine_rows[key] = MineRow(self, key)
                self.mine_list.add(row)
                row.show()
            row.card.update(store.get(key), key == self.window.palette_id)
        for key, card in self.library_cards.items():
            card.update(store.get(key), key == self.window.palette_id)
        self.mine_list.invalidate_sort()
        self.stack.child_set_property(self.mine_scroller, "title", _("My Palettes · %d") % len(mine))
        self.refilter()

    def mine_order(self, one, other):
        a, b = self.mine_index.get(one.key, 0), self.mine_index.get(other.key, 0)
        return (a > b) - (a < b)

    def searching(self):
        return bool(self.search.get_text().strip())

    def library_order(self, one, other):
        """The collections' order; while searching, the best matches first."""
        def place(child):
            key = child.get_child().key
            match = self.found.get(key)
            return (-match.score if match else 0, self.library_index[key])
        a, b = place(one), place(other)
        return (a > b) - (a < b)

    library_index = {key: i for i, key in enumerate(palettes.BUILT_IN)}

    def matches(self, card):
        where = _(palettes.COLLECTION_OF[card.key]) if card.palette.built_in else _("Yours")
        return search.search(self.search.get_text(), card.shown_name(), where, card.palette.colors)

    def refilter(self):
        """Shows the Extended Library palettes that match the search, the best first, with the colors that
        matched picked out."""
        query = self.search.get_text().strip()
        self.found = {}
        if query:
            for key, card in self.library_cards.items():
                match = self.matches(card)
                if match:
                    self.found[key] = match
        for key, card in self.library_cards.items():
            card.strip.set_marked(self.found[key].marked if key in self.found else ())
        self.flow.invalidate_filter()
        self.flow.invalidate_sort()
        self.nothing.set_visible(bool(query) and not self.found)
        if query:
            count = len(self.found)
            self.library_hint.set_text(ngettext("%d palette matches. The colors that matched are wider and marked.",
                                                "%d palettes match. The colors that matched are wider and marked.",
                                                count) % count)
        else:
            self.library_hint.set_text(_("Extra palettes that come with xl-Pipette. Star the ones you want in My "
                                         "Palettes. Search by name, or by color: a word such as blue, pastel or "
                                         "warm, or a code such as #e63946."))

    def load(self, key):
        self.window.set_palette(key)
        self.window.save()

    # --- dragging a palette to a new place in My Palettes

    def preview_order(self):
        return sorted(self.mine_index, key=self.mine_index.get)

    def begin_palette_drag(self, key):
        self.dragging = key

    def end_palette_drag(self):
        """After a drop, or a drag let go elsewhere: then the palettes go back where they were."""
        self.set_scrolling(None)
        if self.dragging is not None:
            self.dragging = None
            self.mine_index = {key: i for i, key in enumerate(self.window.my_palettes())}
            self.mine_list.invalidate_sort()

    def make_way(self, y):
        """Moves the dragged palette to where the pointer is, at y in the list: the one it passes moves
        aside once the pointer is past its middle."""
        row = self.mine_list.get_row_at_y(int(y))
        if self.dragging is None or row is None or row.key == self.dragging:
            return
        order = self.preview_order()
        here, there = order.index(self.dragging), order.index(row.key)
        allocation = row.get_allocation()
        middle = allocation.y + allocation.height / 2
        if (there < here and y < middle) or (there > here and y > middle):
            order.remove(self.dragging)
            order.insert(order.index(row.key) + (1 if there > here else 0), self.dragging)
            self.mine_index = {key: i for i, key in enumerate(order)}
            self.mine_list.invalidate_sort()

    def pointer_moved(self, y):
        """y in the scroller: the palettes make way, and near the top or bottom the list scrolls."""
        self.pointer_y = y
        _x, list_y = self.mine_scroller.translate_coordinates(self.mine_list, 0, int(y))
        self.make_way(list_y)
        edge = min(56, self.mine_scroller.get_allocated_height() / 4)
        height = self.mine_scroller.get_allocated_height()
        if y < edge:
            self.set_scrolling(-(edge - y) / edge)
        elif y > height - edge:
            self.set_scrolling((y - (height - edge)) / edge)
        else:
            self.set_scrolling(None)

    def set_scrolling(self, speed):
        """Scrolls the list by itself while a palette is held near its top or bottom: faster nearer the edge."""
        self.scroll_speed = speed
        if speed and self.scrolling is None:
            self.scrolling = GLib.timeout_add(16, self.on_scroll_tick)
        elif not speed and self.scrolling is not None:
            GLib.source_remove(self.scrolling)
            self.scrolling = None

    def on_scroll_tick(self):
        adjustment = self.mine_scroller.get_vadjustment()
        top = adjustment.get_upper() - adjustment.get_page_size()
        value = min(max(adjustment.get_value() + self.scroll_speed * 18, 0), top)
        if value != adjustment.get_value():
            adjustment.set_value(value)
            if self.pointer_y is not None:
                _x, list_y = self.mine_scroller.translate_coordinates(self.mine_list, 0, int(self.pointer_y))
                self.make_way(list_y)
        return True

    def on_mine_motion(self, widget, context, _x, y, time):
        target = dnd.offered(widget, context)
        if target is None or target.name() != PALETTE_TARGET:
            Gdk.drag_status(context, 0, time)
            return False
        self.pointer_moved(y)
        Gdk.drag_status(context, Gdk.DragAction.MOVE, time)
        return True

    def on_mine_drop(self, widget, context, _x, _y, time):
        target = dnd.offered(widget, context)
        if target is None or target.name() != PALETTE_TARGET:
            return False
        widget.drag_get_data(context, target, time)
        return True

    def on_mine_data(self, _widget, context, _x, _y, data, _info, time):
        """The drop: the order the palettes made way into is kept."""
        self.set_scrolling(None)
        key = bytes(data.get_data() or b"").decode("utf-8", "replace")
        if key != self.dragging:
            Gtk.drag_finish(context, False, False, time)
            return
        order = self.preview_order()
        self.dragging = None
        self.window.set_mine_order(order)
        Gtk.drag_finish(context, True, False, time)

    # --- a palette's menu

    def open_menu(self, key, event, button=None, page=None):
        palette = self.window.store.get(key)
        if palette is None:
            return
        menu = Gtk.Menu()
        entries = [(_("_Show in the Picker"), lambda: self.load(key)),
                   (_("_Duplicate…"), lambda: self.window.duplicate_palette(key, self))]
        if palette.built_in:
            starred = self.window.in_mine(key)
            entries.append((_("Remove from _My Palettes") if starred else _("Add to _My Palettes"),
                            lambda: self.window.set_in_mine(key, not starred)))
        else:
            entries.append((_("_Rename…"), lambda: self.window.rename_palette(key, self)))
        if page == MINE:
            order = self.window.my_palettes()
            index = order.index(key)
            up = (_("Move _Up"), lambda: self.window.move_in_mine(key, order[index - 1]))
            down = (_("Move Do_wn"), lambda: self.window.move_in_mine(key, order[index + 1], after=True))
            entries += [up if index > 0 else (up[0], None), down if index < len(order) - 1 else (down[0], None)]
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
            elif entry[1] is None:
                item.set_sensitive(False)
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
