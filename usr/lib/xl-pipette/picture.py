# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Palette from a Picture: a dialog that makes a palette from an image file, or from a box drawn on the
screen (a palette on a web page, say).

The picture shows at the top, with Open an Image… and Select on Screen… to change it. Under it, how to
find its colors (extract.py): the swatches in it, in order, for a picture of a palette; or its most
common or most vivid colors, for a photo. The dialog guesses which suits the picture. Then how many, a
preview as the picker will show it, and a name."""

import os

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
from gi.repository import GdkPixbuf, GLib, Gtk

import choice
import extract
import swatches
from i18n import _, ngettext

THUMB_WIDTH, THUMB_HEIGHT = 360, 180
LOAD_SIZE = 1200        # an image is read at most this big across: plenty for its colors
SWATCHES, COMMON, VIVID = "swatches", "common", "vivid"
WAYS = {SWATCHES: _("Swatches"), COMMON: _("Most common"), VIVID: _("Most vivid")}
TIPS = {SWATCHES: _("Each flat block of color, left to right: for a palette on a web page or in an image"),
        COMMON: _("The colors that fill most of the picture: for a photo"),
        VIVID: _("The brightest, most colorful parts of the picture, even small ones: for a photo")}
LOOKS_LIKE_SWATCHES = 0.6   # swatches that fill this much of a picture (background aside) make it a palette
THRESHOLD_SCALE = 0.001     # the Threshold, 0 to 100, as a distance in OKLab: 100 is plainly different colors
DEFAULT_THRESHOLD = round(extract.SAME / THRESHOLD_SCALE)
THRESHOLD_TIP = _("How alike two colors can be and still both be kept. Higher: more of them count as one "
                  "color, such as the shades of a photo or a blurry swatch. Lower: subtle shades stay apart.")
DEFAULT_COUNT = 8           # Colors for the most common or vivid colors, until it's set by hand
COUNT_DELAY_MS = 150        # Colors or the Threshold changing: the colors are found again once it settles
SCREEN = 1                  # the dialog's response to Select on Screen…, which then comes back to it


class PictureDialog(Gtk.Dialog):
    """window: the picker, for the image chooser's folder and for hiding itself while the screen is
    pictured. run_dialog() gives (name, colors) or None."""

    def __init__(self, window, parent):
        super().__init__(title=_("Palette from a Picture"), transient_for=parent, modal=True,
                         destroy_with_parent=True, window_position=Gtk.WindowPosition.CENTER_ON_PARENT)
        self.picker = window
        self.picture = None         # an extract.Picture
        self.source_name = ""
        self.named_by_hand = False
        self.setting_name = False
        self.found = []
        self.quiet = False
        self.count_by_hand = False  # the user set Colors: kept as it is, whatever the picture or the way
        self.waiting = None         # a count change, worked out once the number stops changing
        self.closed = False
        self.connect("destroy", self.on_destroy)
        self.add_button(_("_Cancel"), Gtk.ResponseType.CANCEL)
        self.create = self.add_button(_("C_reate"), Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)

        grid = Gtk.Grid(row_spacing=10, column_spacing=12, margin=16)
        self.thumb = Gtk.Image(width_request=THUMB_WIDTH, height_request=THUMB_HEIGHT)
        frame = Gtk.Frame()
        frame.add(self.thumb)
        grid.attach(frame, 0, 0, 2, 1)
        sources = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        open_button = Gtk.Button.new_with_mnemonic(_("Open an _Image…"))
        open_button.set_tooltip_text(_("A photo, a painting, or a picture of a palette"))
        open_button.connect("clicked", lambda _b: self.open_image())
        sources.pack_start(open_button, False, False, 0)
        screen_button = Gtk.Button.new_with_mnemonic(_("Select on _Screen…"))
        screen_button.set_tooltip_text(_("Draw a box around colors anywhere on the screen: a palette on a "
                                         "web page, say (Ctrl+Shift+D)"))
        screen_button.connect("clicked", lambda _b: self.response(SCREEN))
        sources.pack_start(screen_button, False, False, 0)
        grid.attach(sources, 0, 1, 2, 1)

        # how to find the colors: the swatches in it, in order, or a photo's most common or vivid colors
        self.way = choice.Choice([(key, title, TIPS[key]) for key, title in WAYS.items()],
                                 on_change=lambda _key: self.update(), name=_("How to find the colors"))
        self.way.set_halign(Gtk.Align.CENTER)
        grid.attach(self.way, 0, 2, 2, 1)

        label = Gtk.Label(label=_("C_olors:"), use_underline=True, xalign=1)
        grid.attach(label, 0, 3, 1, 1)
        count_row = Gtk.Box(spacing=8)
        self.count = Gtk.SpinButton.new_with_range(1, extract.MOST, 1)
        self.count.set_value(DEFAULT_COUNT)
        self.count.connect("value-changed", lambda _s: self.count_changed())
        label.set_mnemonic_widget(self.count)
        count_row.pack_start(self.count, False, False, 0)
        self.background = Gtk.CheckButton.new_with_mnemonic(_("Keep the _background"))
        self.background.set_tooltip_text(_("The color around the edge of the picture, such as a web page's"))
        self.background.connect("toggled", lambda _b: self.update())
        count_row.pack_start(self.background, False, False, 0)
        grid.attach(count_row, 1, 3, 1, 1)

        label = Gtk.Label(label=_("_Threshold:"), use_underline=True, xalign=1)
        label.set_tooltip_text(THRESHOLD_TIP)
        grid.attach(label, 0, 4, 1, 1)
        threshold = self.picker.settings.get("picture_threshold", DEFAULT_THRESHOLD)
        self.threshold = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.threshold.set_value(threshold if isinstance(threshold, int) and 0 <= threshold <= 100
                                 else DEFAULT_THRESHOLD)
        self.threshold.set_digits(0)
        self.threshold.set_value_pos(Gtk.PositionType.RIGHT)
        self.threshold.add_mark(DEFAULT_THRESHOLD, Gtk.PositionType.BOTTOM, None)
        self.threshold.set_tooltip_text(THRESHOLD_TIP)
        self.threshold.connect("value-changed", lambda _s: self.threshold_changed())
        label.set_mnemonic_widget(self.threshold)
        grid.attach(self.threshold, 1, 4, 1, 1)

        self.preview = swatches.SwatchGrid(9, cell=30, gap=3, name=_("The new palette"))
        grid.attach(self.preview, 0, 5, 2, 1)
        self.message = Gtk.Label(xalign=0, wrap=True, max_width_chars=50)
        self.message.get_style_context().add_class("dim-label")
        grid.attach(self.message, 0, 6, 2, 1)

        label = Gtk.Label(label=_("_Name:"), use_underline=True, xalign=1)
        grid.attach(label, 0, 7, 1, 1)
        self.name = Gtk.Entry(activates_default=True, hexpand=True)
        self.name.connect("changed", lambda _e: self.setting_name or setattr(self, "named_by_hand", True))
        label.set_mnemonic_widget(self.name)
        grid.attach(self.name, 1, 7, 1, 1)
        self.get_content_area().add(grid)
        self.update()
        grid.show_all()     # the dialog itself shows when it runs: after the screen selection, if it starts with one

    # --- the picture

    def set_picture(self, pixbuf, name):
        """A new picture: its thumbnail, and the way that suits it best."""
        self.picture = extract.Picture.from_pixbuf(pixbuf)
        self.source_name = name
        scale = min(THUMB_WIDTH / pixbuf.get_width(), THUMB_HEIGHT / pixbuf.get_height(), 1)
        thumb = pixbuf.scale_simple(max(1, int(pixbuf.get_width() * scale)), max(1, int(pixbuf.get_height() * scale)),
                                    GdkPixbuf.InterpType.BILINEAR)
        self.thumb.set_from_pixbuf(thumb)
        found = extract.swatches(self.picture)
        palette_like = len(found) >= 2 and extract.coverage(self.picture, found) >= LOOKS_LIKE_SWATCHES * (
            1 - self.background_share(found))
        self.quiet = True
        self.way.set_active_id(SWATCHES if palette_like else COMMON)
        self.quiet = False
        self.update()

    def background_share(self, found):
        """How much of the picture is the background left out of found: to judge the rest by."""
        with_it = extract.swatches(self.picture, background=True)
        extra = [c for c in with_it if c not in found]
        return extract.coverage(self.picture, extra) if extra else 0.0

    def open_image(self):
        chooser = Gtk.FileChooserNative(title=_("Open an Image"), transient_for=self,
                                        action=Gtk.FileChooserAction.OPEN)
        images = Gtk.FileFilter()
        images.set_name(_("Images"))
        images.add_pixbuf_formats()
        chooser.add_filter(images)
        folder = self.picker.settings.get("picture_folder")
        if folder and os.path.isdir(folder):
            chooser.set_current_folder(folder)
        path = chooser.get_filename() if chooser.run() == Gtk.ResponseType.ACCEPT else None
        chooser.destroy()
        if not path:
            return False
        self.picker.settings["picture_folder"] = os.path.dirname(path)
        return self.load(path)

    def load(self, path):
        try:
            _format, width, height = GdkPixbuf.Pixbuf.get_file_info(path)
            if _format is None:
                raise GLib.Error("not an image")
            if max(width, height) > LOAD_SIZE:      # only ever made smaller: enlarging blurs new colors in
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, LOAD_SIZE, LOAD_SIZE, True)
            else:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file(path)
        except GLib.Error:
            self.message.set_text(_("That file isn't an image xl-Pipette can read."))
            return False
        pixbuf = pixbuf.apply_embedded_orientation() or pixbuf
        if pixbuf.get_has_alpha():      # see-through parts: as on a white page
            flat = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, pixbuf.get_width(), pixbuf.get_height())
            flat.fill(0xffffffff)
            pixbuf.composite(flat, 0, 0, pixbuf.get_width(), pixbuf.get_height(), 0, 0, 1, 1,
                             GdkPixbuf.InterpType.NEAREST, 255)
            pixbuf = flat
        stem = os.path.splitext(os.path.basename(path))[0].replace("_", " ").replace("-", " ").strip()
        self.set_picture(pixbuf, stem[:1].upper() + stem[1:] if stem else _("From an image"))
        return True

    # --- its colors

    def threshold_changed(self):
        self.picker.settings["picture_threshold"] = round(self.threshold.get_value())
        self.later()

    def apart(self):
        """The Threshold, as a distance in OKLab: two colors nearer than this are one."""
        return round(self.threshold.get_value()) * THRESHOLD_SCALE

    def set_count(self, count):
        """Colors, as the way would have it: not counted as set by hand."""
        self.quiet = True
        self.count.set_value(count)
        self.quiet = False
        return count

    def count_changed(self):
        if self.quiet:
            return
        self.count_by_hand = True
        self.later()

    def later(self):
        """Finds the colors again once Colors or the Threshold stops changing."""
        if self.waiting:
            GLib.source_remove(self.waiting)
        self.waiting = GLib.timeout_add(COUNT_DELAY_MS, self.count_settled)

    def count_settled(self):
        self.waiting = None
        if not self.closed:
            self.update()
        return False

    def on_destroy(self, _dialog):
        self.closed = True
        if self.waiting:
            GLib.source_remove(self.waiting)
            self.waiting = None

    def update(self):
        """Finds the colors again, as many as Colors says: for swatches, fewer if there aren't as many."""
        if self.quiet:
            return
        way = self.way.get_active_id()
        self.background.set_visible(way == SWATCHES)
        count = self.count.get_value_as_int()
        if self.picture is None:
            self.found = []
            self.message.set_text(_("Open an image, or select colors on the screen."))
        elif way == SWATCHES:
            every = extract.swatches(self.picture, background=self.background.get_active(), same=self.apart())
            if every and not self.count_by_hand:     # until Colors is set by hand: every swatch
                count = self.set_count(len(every))
            # fewer than were found: the biggest blocks, still in their order
            self.found = extract.swatches(self.picture, most=count, background=self.background.get_active(),
                                          same=self.apart())
            if every:
                self.message.set_text(ngettext("Found %d swatch.", "Found %d swatches.", len(every)) % len(every))
            else:
                self.message.set_text(_("No flat blocks of color found: try Most common."))
        else:
            if not self.count_by_hand:      # until Colors is set by hand: the usual number for a photo
                count = self.set_count(DEFAULT_COUNT)
            self.found = extract.main_colors(self.picture, count, vivid=way == VIVID, apart=self.apart())
            self.message.set_text("")
        self.preview.set_colors(self.found or [None])
        self.create.set_sensitive(bool(self.found))
        if not self.named_by_hand and self.source_name:
            self.setting_name = True
            self.name.set_text(self.source_name)
            self.setting_name = False

    def run_dialog(self, start=None):
        """start: "image" or "screen", to begin with one; else the dialog opens empty."""
        if start == "image" and not self.open_image() and self.picture is None:
            self.destroy()
            return None
        answer = SCREEN if start == "screen" else None
        while True:
            if answer == SCREEN:
                self.select_on_screen()
                if self.picture is None and start == "screen":
                    self.destroy()
                    return None
            answer = self.run()
            if answer == SCREEN:
                continue
            name = self.name.get_text().strip()
            result = (name or _("My palette"), list(self.found)) if answer == Gtk.ResponseType.OK and self.found \
                else None
            self.destroy()
            return result

    def select_on_screen(self):
        """Hides xl-Pipette's windows, lets the user draw a box on a picture of the screen, and shows them
        again. Runs its own main loop until the box is drawn, so it can be called while the dialog runs."""
        loop = GLib.MainLoop()
        got = []
        self.picker.pick_region(self, lambda pixbuf: (got.append(pixbuf), loop.quit()))
        if not got:
            loop.run()
        pixbuf = got[0] if got else None
        if pixbuf is False:
            self.message.set_text(_("xl-Pipette couldn't take a picture of the screen here. Save a screenshot "
                                    "and open it as an image instead."))
        elif pixbuf is not None:
            self.set_picture(pixbuf, _("From the screen"))
