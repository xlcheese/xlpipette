# xl-Pipette tests: the window, under a display (on a server: xvfb-run python3 -m unittest tests.test_window).
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "usr", "lib", "xl-pipette"))
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()      # settings saved by the tests go here

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

DISPLAY = Gdk.Display.get_default() is not None
if DISPLAY:
    import colors
    import config
    import eyedropper
    import palettes
    import extract
    import picture
    import window
    from test_extract import SWATCHES, palette_page, photo


def settle():
    while Gtk.events_pending():
        Gtk.main_iteration()


@unittest.skipUnless(DISPLAY, "needs a display: run under xvfb-run")
class Window(unittest.TestCase):

    def setUp(self):
        self.window = window.PipetteWindow(None, config.load_settings())
        self.window.show()
        settle()

    def tearDown(self):
        self.window.destroy()
        settle()
        # each test starts from fresh settings and palettes
        for name in os.listdir(config.CONFIG_DIR) if os.path.isdir(config.CONFIG_DIR) else ():
            os.remove(os.path.join(config.CONFIG_DIR, name))

    def test_about_has_a_tip(self):
        seen = {}

        def run(dialog):
            dialog.show()
            for _ in range(20):
                settle()
                GLib.usleep(10000)
            button = dialog.tip_button
            page = button.get_parent().get_parent()
            labels = [c.get_label() for c in page.get_children() if isinstance(c, Gtk.Label)]
            seen.update(url=button.get_tooltip_text(), label=button.get_label(), visible=button.is_visible(),
                        after_website=page.get_children().index(button.get_parent()) ==
                        1 + next(i for i, c in enumerate(page.get_children()) if isinstance(c, Gtk.Label)
                                 and config.APP_WEBSITE in c.get_label()),
                        copyright=any("Wesley Hayslip" in (t or "") for t in labels))
            if os.environ.get("ABOUT_SHOT"):
                window_ = dialog.get_window()
                Gdk.pixbuf_get_from_window(window_, 0, 0, window_.get_width(), window_.get_height()) \
                    .savev(os.environ["ABOUT_SHOT"], "png", [], [])
            return Gtk.ResponseType.CLOSE

        original = Gtk.AboutDialog.run
        Gtk.AboutDialog.run = run
        try:
            self.window.show_about()
        finally:
            Gtk.AboutDialog.run = original
        self.assertEqual(seen["url"], config.TIP_URL)
        self.assertIn("☕", seen["label"])
        self.assertTrue(seen["visible"])
        self.assertTrue(seen["after_website"])      # between Website and the copyright, as in Theme Roller
        self.assertTrue(seen["copyright"])

    def test_my_palettes_and_the_switcher(self):
        w = self.window
        w.mine = ["tango", "grays"]     # just two, to keep the lists short
        mine = w.store.add("Mine", ["#112233"])
        w.refresh_palettes()
        self.assertEqual(w.my_palettes(), ["tango", "grays", mine])      # a new one of yours goes at the end
        listed = lambda: [(row.section, row.key) for row in w.switcher.list.get_children()]
        w.palette_button.clicked()
        settle()
        self.assertTrue(w.switcher.get_visible())
        self.assertEqual(listed(), [("Recent", "tango"), ("My Palettes", "tango"), ("My Palettes", "grays"),
                                    ("My Palettes", mine)])
        # a search looks in the Extended Library too, by name and by color, the best match first
        w.switcher.search.set_text("red blue")
        w.switcher.fill()
        found = listed()
        self.assertIn(("In the Extended Library", "brewer-rdbu"), found)
        self.assertEqual(found[0], ("My Palettes", "tango"))
        w.switcher.search.set_text("no such palette")
        w.switcher.fill()
        self.assertTrue(w.switcher.nothing.get_visible())
        w.switcher.search.set_text("materialize")
        w.switcher.fill()
        w.switcher.on_activate(w.switcher.search)         # Enter takes the first
        self.assertEqual(w.palette_id, "materialize-css")
        self.assertEqual(w.palette_label.get_text(), "Materialize CSS")
        self.assertEqual(w.count_label.get_text(), "256 colors")
        self.assertEqual(w.recent_palettes, ["materialize-css", "tango"])
        # not in My Palettes yet; adding it puts it at the end, and it's remembered
        self.assertFalse(w.in_mine("materialize-css"))
        w.set_in_mine("materialize-css", True)
        self.assertEqual(w.my_palettes()[-1], "materialize-css")
        self.assertTrue(w.menus.items["palette-mine"].get_active())
        self.assertEqual(config.load_settings()["my_palettes"], ["tango", "grays", mine, "materialize-css"])
        w.menus.items["palette-mine"].activate()        # Palette > In My Palettes, unticked
        self.assertNotIn("materialize-css", w.my_palettes())
        # yours are always in My Palettes
        w.set_palette(mine)
        self.assertFalse(w.menus.items["palette-mine"].get_sensitive())
        w.set_in_mine(mine, False)
        self.assertIn(mine, w.my_palettes())
        # the order is yours to change
        w.move_in_mine(mine, "tango")
        self.assertEqual(w.my_palettes(), [mine, "tango", "grays"])
        w.move_in_mine(mine, "grays", after=True)
        self.assertEqual(w.my_palettes(), ["tango", "grays", mine])
        # "Browse the Extended Library…" opens the Rack there
        w.switcher.browse()
        self.assertEqual(w.rack.page(), "library")

    def test_first_start_shows_tango_with_the_36_color_palettes_in_my_palettes(self):
        w = self.window
        self.assertEqual(w.palette_id, "tango")
        self.assertEqual(w.my_palettes(), ["tango", "grays", "gruvbox", "material"])
        for key in w.my_palettes():
            self.assertEqual(len(w.store.get(key).colors), 36, key)

    def test_a_palette_in_rows(self):
        w = self.window
        w.set_palette("material-static")
        settle()
        grid = w.palette_grid
        self.assertEqual(grid.rows, [2] + [11] * 11)
        x0 = grid.cell_rect(0)[0]
        self.assertEqual(grid.cell_rect(2)[0], x0)                  # red starts a row of its own
        self.assertGreater(grid.cell_rect(2)[1], grid.cell_rect(1)[1])
        self.assertEqual(grid.cell_rect(13)[0], x0)                 # and orange under it
        _x, _y, width, height = grid.cell_rect(12)
        self.assertGreater(width, height)                          # wide, short cells fill the box
        right = max(grid.cell_rect(p)[0] + grid.cell_rect(p)[2] for p in range(len(grid.colors)))
        self.assertLessEqual(right, grid.get_size_request()[0])
        # the arrow keys go down the column, or to the end of a shorter row
        grid.focus_index = 1
        event = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        event.keyval = Gdk.KEY_Down
        grid.on_key(grid, event)
        self.assertEqual(grid.focus_index, 3)
        grid.focus_index = 12
        event.keyval = Gdk.KEY_Up
        grid.on_key(grid, event)
        self.assertEqual(grid.focus_index, 1)
        w.set_palette("tango")
        settle()
        self.assertIsNone(grid.rows)

    def test_generate_buttons_and_a_pantry_row(self):
        w = self.window
        self.assertEqual(list(w.generate_buttons), ["palette-generate", "palette-image", "palette-screen"])
        self.assertEqual(len(w.pantry), 12)
        self.assertEqual(w.pantry_grid.layout[0], 12)
        self.assertLessEqual(w.pantry_grid.get_size_request()[0], w.palette_grid.get_size_request()[0] + 2)
        asked = []
        real = w.picture_palette
        w.picture_palette = lambda parent=None, start=None: asked.append(start)
        try:
            w.generate_buttons["palette-screen"].clicked()
            w.generate_buttons["palette-image"].clicked()
        finally:
            w.picture_palette = real
        self.assertEqual(asked, ["screen", "image"])

    def test_number_boxes_have_arrows(self):
        w = self.window
        red = w.sliders.groups["rgb"].rows[0]
        w.state.set_parsed(colors.parse("#3465a4"))
        settle()
        up, down = red.stepper.get_children()
        self.assertTrue(red.stepper.get_visible())
        red.stepper.on_pressed(up, 1)
        red.stepper.stop()
        self.assertEqual(red.entry.get_text(), "53")
        red.stepper.on_pressed(down, -1)
        red.stepper.stop()
        self.assertEqual(red.entry.get_text(), "52")

    def test_favorites_become_my_palettes(self):
        with open(config.SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump({"favorites": ["tango", "nes"]}, file)
        self.assertEqual(config.load_settings()["my_palettes"], ["tango", "nes"])

    def test_long_palette_fits_in_four_rows(self):
        w = self.window
        w.set_palette("tango")
        settle()
        grid = w.palette_grid
        width, height = grid.get_size_request()
        self.assertEqual(grid.layout[0], 9)
        for key in ("materialize-css", "iscc-nbs", "bootstrap"):
            w.set_palette(key)
            columns, cell_w, cell_h, _gap = grid.layout
            self.assertGreater(columns, 9, key)
            self.assertGreaterEqual(min(cell_w, cell_h), grid.MIN_CELL, key)
            self.assertEqual(grid.get_size_request(), (width, height), key)    # all of it, in the same room
            count = len(palettes.BUILT_IN[key][1])
            last = grid.cell_rect(count - 1)
            self.assertLessEqual(last[1] + last[3], height, key)
            self.assertEqual(grid.index_at(last[0] + 1, last[1] + 1), count - 1)

    def test_sorting_a_library_palette_makes_a_copy(self):
        w = self.window
        w.set_palette("nes")
        w.sort_palette("nes", "hue")
        palette = w.store.get(w.palette_id)
        self.assertFalse(palette.built_in)
        self.assertEqual(palette.name, "NES (sorted)")
        self.assertEqual(sorted(c for c in palette.colors if c), sorted(palettes.BUILT_IN["nes"][1]))

    def test_generate_dialog(self):
        import generate
        dialog = generate.GenerateDialog(self.window, (79, 148, 205))
        self.assertEqual(len(dialog.preview.colors), 8)
        self.assertEqual(dialog.name.get_text(), "Steel Blue 3 Analogous")
        dialog.harmony.set_active_id("square")
        dialog.count.set_value(2)                   # square needs four
        self.assertEqual(dialog.count.get_value_as_int(), 4)
        self.assertEqual(len(dialog.preview.colors), 4)
        self.assertEqual(dialog.name.get_text(), "Steel Blue 3 Square")
        dialog.base_entry.set_text("#808080")
        self.assertTrue(all(c[1:3] == c[3:5] == c[5:7] for c in dialog.preview.colors))
        dialog.name.set_text("Mine")                # a name typed by hand stays
        dialog.harmony.set_active_id("shades")
        self.assertEqual(dialog.name.get_text(), "Mine")
        dialog.destroy()

    def test_value_box_reads_any_format(self):
        w = self.window
        w.value_entry.set_text("rgb(255 0 0)")
        w.value_entry.activate()
        self.assertEqual(w.state.hex, "#FF0000")
        self.assertEqual(w.value_entry.get_text(), "#FF0000")    # written back in the chosen format
        w.do_action("format-oklch")
        self.assertTrue(w.value_entry.get_text().startswith("oklch("))
        self.assertEqual(w.format_combo.get_active_id(), "oklch")

    def test_bad_value_is_marked(self):
        w = self.window
        w.value_entry.set_text("not a color")
        w.value_entry.activate()
        self.assertTrue(w.value_entry.get_style_context().has_class("error"))

    def test_oklch_area_brings_oklch_sliders_and_back(self):
        w = self.window
        w.do_action("sliders-hsl")
        w.do_action("view-oklch")
        self.assertEqual(w.model, "oklch")
        self.assertTrue(w.model_buttons["oklch"].get_active())
        w.do_action("view-square")
        self.assertEqual(w.model, "hsl")

    def test_swatch_click_and_back_to_previous(self):
        w = self.window
        w.state.set_rgb((0, 0, 255))
        w.use_swatch(0, "#cc0000")
        self.assertEqual(w.state.hex, "#CC0000")
        w.do_action("back")
        self.assertEqual(w.state.hex, "#0000FF")
        w.do_action("back")         # and forth again
        self.assertEqual(w.state.hex, "#CC0000")

    def test_copy_puts_value_on_clipboard_and_in_recent(self):
        w = self.window
        w.state.set_rgb((52, 101, 164))
        w.do_action("copy")
        settle()
        text = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()
        self.assertEqual(text, "#3465A4")
        self.assertEqual(w.recent[0], "#3465a4")

    def test_pantry_keeps_color_and_saves(self):
        w = self.window
        w.state.set_rgb((1, 2, 3))
        w.fill_pantry(4)
        self.assertEqual(w.pantry[4], "#010203")
        self.assertEqual(config.load_settings()["pantry"][4], "#010203")

    def test_sliders_follow_and_lead(self):
        w = self.window
        w.state.set_rgb((255, 0, 0))
        rgb = w.sliders.groups["rgb"]
        self.assertEqual([row.entry.get_text() for row in rgb.rows], ["255", "0", "0"])
        rgb.rows[2].entry.set_text("255")
        rgb.rows[2].read_entry()
        self.assertEqual(w.state.hex, "#FF00FF")

    def test_hsv_saturation_keeps_hue_through_gray(self):
        w = self.window
        w.state.set_hsv(200, 50, 50)
        hsv = w.sliders.groups["hsv"]
        hsv.rows[1].set_value(0)
        hsv.rows[1].set_value(60)
        self.assertAlmostEqual(w.state.h, 200)

    def test_alpha_shows_in_value(self):
        w = self.window
        w.state.set_rgb((255, 0, 0))
        w.sliders.groups["alpha"].rows[0].set_value(50)
        self.assertEqual(w.value_entry.get_text(), "#FF000080")


    def test_palette_edits_undo_and_redo(self):
        w = self.window
        w.palette_id = w.store.add("Mine")
        w.refresh_palettes()
        self.assertFalse(w.lock.get_visible())
        w.state.set_rgb((10, 20, 30))
        w.fill_palette_slot(0)
        self.assertEqual(w.palette().colors[0], "#0a141e")
        self.assertIn("Keep a color", w.undo_button.get_tooltip_text())
        w.undo()
        self.assertIsNone(w.palette().colors[0])
        w.redo()
        self.assertEqual(w.palette().colors[0], "#0a141e")
        w.do_action("palette-delete")
        self.assertNotIn("Mine", [w.store.get(k).name for k in w.store.keys()])
        w.undo()
        self.assertEqual(w.palette().name, "Mine")

    def test_built_in_palette_is_locked(self):
        w = self.window
        w.set_palette("grays")
        self.assertTrue(w.lock.get_visible())
        self.assertFalse(w.palette_grid.editable)
        self.assertFalse(w.menus.items["palette-rename"].get_sensitive())

    def cell_middle(self, grid, index):
        x, y, w, h = grid.cell_rect(grid.shown().index(index))
        return x + w / 2, y + h / 2

    def drop_on(self, grid, index, color, moved_from=None):
        """A color dropped on a grid's slot, as a drag would drop it; moved_from: a slot of the same grid."""
        source = None
        if moved_from is not None:
            grid.dnd.dragged = (colors.parse(grid.colors[moved_from])["rgb"], 1.0, moved_from)
            source = grid.dnd
            color = grid.colors[moved_from]
        accepted = grid.can_drop(*self.cell_middle(grid, index), source)
        if accepted:
            grid.dropped(colors.parse(color), *self.cell_middle(grid, index), source)
        grid.dnd.dragged = None
        return accepted

    def test_drop_into_pantry_and_swap(self):
        w = self.window
        self.assertTrue(self.drop_on(w.pantry_grid, 2, "#336699"))
        self.assertEqual(w.pantry[2], "#336699")
        self.drop_on(w.pantry_grid, 0, "#ff0000")
        self.drop_on(w.pantry_grid, 2, None, moved_from=0)      # dragged within: they change places
        self.assertEqual(w.pantry[:3], ["#336699", None, "#ff0000"])
        self.assertIn("Move a color", w.undo_button.get_tooltip_text())
        w.undo()
        self.assertEqual(w.pantry[:3], ["#ff0000", None, "#336699"])
        self.assertFalse(self.drop_on(w.pantry_grid, 0, None, moved_from=0))    # not onto itself

    def test_drop_into_palette_moves_and_keeps(self):
        w = self.window
        w.palette_id = w.store.add("Mine")
        w.refresh_palettes()
        for index, color in enumerate(("#111111", "#222222", "#333333")):
            self.drop_on(w.palette_grid, index, color)
        self.assertEqual(w.palette().colors[:4], ["#111111", "#222222", "#333333", None])
        self.drop_on(w.palette_grid, 2, None, moved_from=0)     # in among the colors: the others move up
        self.assertEqual(w.palette().colors[:3], ["#222222", "#333333", "#111111"])
        self.drop_on(w.palette_grid, 5, None, moved_from=1)     # to an empty slot: it leaves a gap
        self.assertEqual(w.palette().colors[:6], ["#222222", None, "#111111", None, None, "#333333"])
        w.undo()
        self.assertEqual(w.palette().colors[:3], ["#222222", "#333333", "#111111"])
        w.set_palette("tango")
        self.assertFalse(self.drop_on(w.palette_grid, 0, "#123456"))   # built in: no drops

    def test_drop_on_the_color(self):
        w = self.window
        w.state.set_rgb((0, 0, 0))
        w.drop_color({"rgb": (102, 51, 153), "alpha": 0.5})
        self.assertEqual(w.state.hex, "#663399")
        self.assertEqual(w.state.alpha, 0.5)
        self.assertEqual(w.recent[0], "#663399")                 # from another app, so it's in Recent
        self.assertEqual(colors.to_bytes(w.swatch.previous), (0, 0, 0))

    def test_drop_on_the_background(self):
        w = self.window
        w.contrast.dropped({"rgb": (0, 0, 0), "alpha": 1.0}, 0, 0, None)
        self.assertEqual(w.settings["against"], "#000000")

    def test_dragged_color_carries_the_chosen_format(self):
        import dnd
        w = self.window
        w.do_action("format-rgb")
        self.assertTrue(dnd.text_of((255, 0, 0)).startswith("rgb("))
        self.drop_on(w.pantry_grid, 0, "#336699")
        rgb, alpha, index = w.pantry_grid.color_at(*self.cell_middle(w.pantry_grid, 0))
        self.assertEqual((colors.to_bytes(rgb), alpha, index), ((0x33, 0x66, 0x99), 1.0, 0))
        self.assertIsNone(w.pantry_grid.color_at(*self.cell_middle(w.pantry_grid, 5)))   # empty

    def test_lock_hidden_on_your_own_palette_at_start(self):
        w = self.window
        key = w.store.add("Mine")
        settings = config.load_settings()
        settings["palette"] = key
        other = window.PipetteWindow(None, settings)
        other.show()
        settle()
        self.assertEqual(other.palette_id, key)
        self.assertFalse(other.lock.get_visible())
        other.destroy()
        settle()

    def test_rack_shows_every_palette(self):
        w = self.window
        mine = w.store.add("Mine", ["#112233", "#445566"])
        w.do_action("rack")
        settle()
        rack = w.rack
        self.assertTrue(rack.get_visible())
        self.assertEqual(set(rack.cards), set(w.store.keys()))
        self.assertTrue(rack.cards[w.palette_id].loaded)
        self.assertEqual(rack.cards[mine].kind.get_text(), "2 colors · Yours")
        rack.load(mine)
        self.assertEqual(w.palette_id, mine)
        self.assertTrue(rack.cards[mine].badge.get_visible())
        self.assertFalse(rack.cards["tango"].loaded)
        w.do_action("rack")
        self.assertFalse(rack.get_visible())

    def test_rack_library_search(self):
        w = self.window
        w.toggle_rack()
        rack = w.rack
        cards = rack.library_cards
        self.assertEqual(len(cards), len(palettes.BUILT_IN))
        rack.search.set_text("kitchen")                 # by collection
        rack.refilter()
        self.assertIn("cheese-board", rack.found)
        self.assertNotIn("tango", rack.found)
        rack.search.set_text("#FCE94F")                 # by a color in it: Tango's butter yellow
        rack.refilter()
        self.assertIn("tango", rack.found)
        self.assertIn("#fce94f", cards["tango"].strip.marked)
        self.assertIn("palettes match", rack.library_hint.get_text())
        rack.search.set_text("blue")                    # by a color word: the bluest first
        rack.refilter()
        best = min(rack.found, key=lambda key: (-rack.found[key].score, rack.library_index[key]))
        self.assertEqual(best, "brewer-blues")
        rack.search.set_text("no such palette")
        rack.refilter()
        self.assertTrue(rack.nothing.get_visible())
        rack.search.set_text("")
        rack.refilter()
        self.assertFalse(cards["tango"].strip.marked)

    def test_rack_pages_and_stars(self):
        w = self.window
        w.mine = ["tango", "grays"]     # just two, to keep the lists short
        mine = w.store.add("Zebra", ["#2e4a62"])
        w.refresh_palettes()
        w.set_palette("nes")
        w.toggle_rack()
        settle()
        rack = w.rack
        self.assertEqual(list(rack.mine_rows), ["tango", "grays", mine])
        self.assertEqual(rack.cards[mine].kind.get_text(), "1 color · Yours")
        self.assertEqual(rack.cards["nes"].kind.get_text(), "65 colors · Retro & Web")
        self.assertIs(rack.cards["nes"], rack.library_cards["nes"])         # not in My Palettes
        self.assertTrue(rack.library_cards["nes"].badge.get_visible())
        # a star puts a palette in My Palettes, and takes it out
        rack.library_cards["nes"].star.clicked()
        self.assertIn("nes", rack.mine_rows)
        self.assertTrue(rack.mine_rows["nes"].card.badge.get_visible())
        self.assertTrue(w.in_mine("nes"))
        self.assertEqual(rack.stack.child_get_property(rack.mine_scroller, "title"), "My Palettes · 4")
        rack.mine_rows["grays"].card.star.clicked()
        self.assertNotIn("grays", rack.mine_rows)
        self.assertFalse(rack.library_cards["grays"].starred())
        self.assertFalse(rack.mine_rows[mine].card.star.get_sensitive())       # yours stay
        # the page is remembered
        rack.find()
        self.assertEqual(w.settings["rack_page"], "library")
        self.assertIs(rack.get_focus(), rack.search)

    def test_rack_drag_by_the_handle(self):
        w = self.window
        w.mine = ["tango", "grays"]     # just two, to keep the lists short
        mine = w.store.add("Zebra", ["#2e4a62"])
        w.refresh_palettes()
        w.toggle_rack()
        settle()
        rack = w.rack
        rows = rack.mine_rows
        # dragged up past the middle of the one above, they change places; not before the middle
        rack.begin_palette_drag(mine)
        grays = rows["grays"].get_allocation()
        rack.make_way(grays.y + grays.height * 0.75)
        self.assertEqual(rack.preview_order(), ["tango", "grays", mine])
        rack.make_way(grays.y + grays.height * 0.25)
        self.assertEqual(rack.preview_order(), ["tango", mine, "grays"])
        self.assertEqual(w.my_palettes(), ["tango", "grays", mine])     # nothing kept until it's dropped
        rack.end_palette_drag()                                           # let go elsewhere: back as it was
        self.assertEqual(rack.preview_order(), ["tango", "grays", mine])
        # dropped: kept
        rack.begin_palette_drag(mine)
        settle()
        tango = rows["tango"].get_allocation()
        rack.make_way(tango.y + 2)
        self.assertEqual(rack.preview_order(), [mine, "tango", "grays"])
        w.set_mine_order(rack.preview_order())
        rack.dragging = None
        self.assertEqual(w.my_palettes(), [mine, "tango", "grays"])
        self.assertLess(rows[mine].get_index(), rows["tango"].get_index())
        # near the bottom, the list scrolls by itself
        rack.dragging = mine
        rack.pointer_moved(rack.mine_scroller.get_allocated_height() - 2)
        self.assertIsNotNone(rack.scrolling)
        rack.end_palette_drag()
        self.assertIsNone(rack.scrolling)

    def test_rack_drops_and_deletes(self):
        w = self.window
        mine = w.store.add("Mine", ["#112233"])
        w.toggle_rack()
        rack = w.rack
        w.add_to_palette(mine, "#abcdef")
        self.assertEqual([c for c in w.store.get(mine).colors if c], ["#112233", "#abcdef"])
        self.assertEqual(rack.cards[mine].strip.colors, ["#112233", "#abcdef"])
        w.undo()
        self.assertEqual([c for c in w.store.get(mine).colors if c], ["#112233"])
        w.add_to_palette("tango", "#abcdef")      # built in: nothing
        self.assertNotIn("#abcdef", w.store.get("tango").colors)
        shown = w.palette_id
        w.delete_palette(mine)                    # not the one shown: that stays
        self.assertEqual(w.palette_id, shown)
        self.assertNotIn(mine, rack.cards)
        w.undo()
        self.assertIn(mine, rack.cards)

    def test_rack_strip_grows_the_color_under_the_pointer(self):
        w = self.window
        w.toggle_rack()
        settle()
        strip = w.rack.cards["tango"].strip
        self.assertEqual(len(strip.colors), 36)
        strip.set_hover(0)
        strip.weights = strip.targets()
        x, width = strip.stripes()[0]
        self.assertGreaterEqual(width, strip.value_width() - 0.5)       # room for the value, however long the palette
        self.assertEqual(strip.index_at(x + 1, strip.get_allocated_height() / 2), 0)
        rgb, alpha, detail = strip.color_at(x + 1, strip.get_allocated_height() / 2)
        self.assertEqual((colors.to_bytes(rgb), detail), ((0xef, 0x29, 0x29), ("tango", 0)))

    def test_tips_point_at_the_window_and_remember(self):
        import tips
        w = self.window
        self.assertEqual(w.settings["tip_next"], 0)
        for index in range(len(tips.TIPS)):
            w.tips.show(index)
            settle()
            self.assertIsNotNone(w.tips.popover, index)     # each tip finds its part of the window
            self.assertTrue(w.tips.popover.get_relative_to().is_sensitive(), index)
        self.assertEqual(w.settings["tip_next"], len(tips.TIPS))
        w.tips.at_start_check.set_active(False)
        self.assertFalse(w.settings["tips"])
        w.tips.close()
        settle()
        self.assertIsNone(w.tips.popover)
        self.assertFalse(config.load_settings()["tips"])      # saved when the tip closes
        w.do_action("tips")                                    # Help > Tips shows one all the same
        self.assertIsNotNone(w.tips.popover)
        w.tips.close()

    def test_no_tips_for_other_programs(self):
        helper = window.PipetteWindow(None, config.load_settings(), mode="helper", on_done=lambda *_a: None)
        self.assertFalse(helper.menus.items["tips"].get_sensitive())
        helper.destroy()

    def test_rack_arranges_and_sorts(self):
        w = self.window
        mine = w.store.add("Mine", ["#ff0000", None, "#00ff00", "#0000ff"])     # with a gap
        w.toggle_rack()
        strip = w.rack.cards[mine].strip
        filled = lambda: [c for c in w.store.get(mine).colors if c]   # noqa: E731
        w.arrange_palette(mine, 2, 0)                     # blue to the front
        self.assertEqual(filled(), ["#0000ff", "#ff0000", "#00ff00"])
        self.assertIsNone(w.store.get(mine).colors[2])    # the gap stays
        self.assertEqual(strip.colors, filled())
        w.arrange_palette(mine, 0, 3)                     # and to the end
        self.assertEqual(filled(), ["#ff0000", "#00ff00", "#0000ff"])
        w.add_to_palette(mine, "#ffffff", 1)              # dropped between red and green
        self.assertEqual(filled(), ["#ff0000", "#ffffff", "#00ff00", "#0000ff"])
        w.undo()
        self.assertEqual(filled(), ["#ff0000", "#00ff00", "#0000ff"])
        w.sort_palette(mine, "reverse")
        self.assertEqual(filled(), ["#0000ff", "#00ff00", "#ff0000"])
        self.assertIn("Reverse the order", w.undo_button.get_tooltip_text())

    def test_sorting_a_built_in_palette_makes_a_copy(self):
        w = self.window
        keys = w.store.keys()
        w.sort_palette("grays", "reverse")
        copy = w.palette_id
        self.assertNotIn(copy, keys)
        self.assertEqual(w.palette().name, "Grays (sorted)")
        self.assertEqual(w.palette().colors[0], "#ffffff")
        self.assertEqual(w.store.get("grays").colors[0], "#000000")     # the built-in one is as it was
        w.undo()
        self.assertEqual(w.store.keys(), keys)

    def test_rack_drop_goes_where_it_lands(self):
        w = self.window
        mine = w.store.add("Mine", ["#ff0000", "#00ff00"])
        w.toggle_rack()
        settle()
        strip = w.rack.cards[mine].strip
        (x0, w0), (x1, w1) = strip.stripes()
        self.assertEqual(strip.place_at(x0 + 1), 0)
        self.assertEqual(strip.place_at(x1 - 1), 1)
        self.assertEqual(strip.place_at(x1 + w1 - 1), 2)
        strip.dropped({"rgb": (0, 0, 255), "alpha": 1.0}, x1 - 1, 20, None)
        self.assertEqual([c for c in w.store.get(mine).colors if c], ["#ff0000", "#0000ff", "#00ff00"])
        strip.dnd.dragged = ((255, 0, 0), 1.0, (mine, 0))                 # red dragged to the end
        (*_, (xl, wl)) = strip.stripes()
        strip.dropped({"rgb": (255, 0, 0), "alpha": 1.0}, xl + wl - 1, 20, strip.dnd)
        strip.dnd.dragged = None
        self.assertEqual([c for c in w.store.get(mine).colors if c], ["#0000ff", "#00ff00", "#ff0000"])

    def test_pantry_clear_can_be_undone(self):
        w = self.window
        w.state.set_rgb((1, 2, 3))
        w.fill_pantry(0)
        w.do_action("pantry-clear")
        self.assertEqual(w.pantry, [None] * config.PANTRY_COUNT)
        w.undo()
        self.assertEqual(w.pantry[0], "#010203")

    def test_name_line(self):
        w = self.window
        w.use_swatch(0, "#008080")
        self.assertEqual(w.name_label.get_text(), "Teal")
        self.assertEqual(w.plain_label.get_text(), "Strong bluish green")
        w.use_swatch(0, "#fe0102")
        self.assertEqual(w.name_label.get_text(), "Close to Red")
        self.assertEqual(w.plain_label.get_text(), "Vivid reddish orange")
        w.use_swatch(0, "#000000")
        self.assertEqual(w.plain_label.get_text(), "")  # the same words as the name

    def test_contrast_marks_and_swap(self):
        w = self.window
        w.contrast.set_against((255, 255, 255))
        w.use_swatch(0, "#767676")
        self.assertEqual(w.contrast.ratio.get_text(), "4.54 : 1")
        marks = {text: mark.get_style_context().has_class("xl-pass") for mark, text, _need in w.contrast.marks}
        self.assertEqual(list(marks.values()), [True, False, True])      # AA, not AAA, Large
        w.contrast.swap()       # the gray becomes the background, white the current color
        self.assertEqual(w.state.hex, "#FFFFFF")
        self.assertEqual(w.settings["against"], "#767676")
        self.assertEqual(w.contrast.ratio.get_text(), "4.54 : 1")
        w.do_action("back")
        self.assertEqual(w.state.hex, "#767676")


@unittest.skipUnless(DISPLAY, "needs a display: run under xvfb-run")
class Helper(unittest.TestCase):

    def make(self, **options):
        self.answers = []
        options.setdefault("mode", "helper")
        w = window.PipetteWindow(None, config.load_settings(), color=colors.parse("#1c6872"),
                                 on_done=lambda value, live=False: self.answers.append((value, live)), **options)
        w.show()
        settle()
        return w

    def test_select_answers_lowercase_hex(self):
        w = self.make(title="Accent color")
        self.assertEqual(w.get_title(), "Accent color")
        w.select_button.clicked()
        self.assertEqual(self.answers, [("#1c6872", False)])

    def test_cancel_answers_none(self):
        w = self.make()
        w.state.set_rgb((255, 0, 0))
        w.finish(None)
        self.assertEqual(self.answers, [(None, False)])

    def test_alpha_only_when_asked(self):
        w = self.make()
        w.state.set_alpha(0.5)
        self.assertEqual(w.output_value(), "#1c6872")
        w.destroy()
        w = self.make(alpha=True)
        w.state.set_alpha(0.5)
        self.assertEqual(w.output_value(), "#1c687280")
        w.destroy()

    def test_other_formats(self):
        w = self.make(out_format="rgb")
        self.assertEqual(w.output_value(), "rgb(28 104 114)")
        w.destroy()

    def test_live_sends_changes_only(self):
        w = self.make(live=True)
        settle()
        self.assertEqual(self.answers, [])
        w.state.set_rgb((255, 0, 0))
        w.state.set_rgb((0, 255, 0))
        context = GLib.MainContext.default()
        deadline = GLib.get_monotonic_time() + 1000000
        while not self.answers and GLib.get_monotonic_time() < deadline:
            context.iteration(False)
        self.assertEqual(self.answers, [("#00ff00", True)])     # one message for changes close together
        w.destroy()

    def test_helper_has_no_sliders_and_barebones_no_palette(self):
        w = self.make()
        self.assertIsNone(w.sliders.get_parent())
        self.assertIsNotNone(w.palette_grid.get_parent())
        w.destroy()
        w = self.make(mode="barebones")
        self.assertFalse(w.palette_grid.get_toplevel() is w)
        w.destroy()


class CommandLine(unittest.TestCase):

    def parse(self, *args):
        import xl_pipette
        return xl_pipette.parse_arguments(list(args))

    @unittest.skipUnless(DISPLAY, "needs a display: run under xvfb-run")
    def test_modes(self):
        self.assertEqual(self.parse().mode, "standard")
        self.assertEqual(self.parse("--color", "#1c6872", "--title", "Accent color").mode, "helper")
        self.assertEqual(self.parse("--barebones", "--color", "red").mode, "barebones")
        self.assertEqual(self.parse("--color", "red").color["rgb"], (255, 0, 0))

    @unittest.skipUnless(DISPLAY, "needs a display: run under xvfb-run")
    def test_bad_color_is_an_error(self):
        import contextlib
        import io
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            self.parse("--color", "nope")
        self.assertEqual(stop.exception.code, 2)


@unittest.skipUnless(DISPLAY, "needs a display: run under xvfb-run")
class Loupe(unittest.TestCase):

    def test_reads_the_pixel_under_the_point(self):
        still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 10, 10)
        still.fill(0x000000ff)
        corner = still.new_subpixbuf(7, 2, 1, 1)
        corner.fill(0xa1b2c3ff)
        session = eyedropper.LoupeSession(still, lambda color: None)
        self.assertEqual(session.color_at(7, 2), "#a1b2c3")
        self.assertEqual(session.color_at(6, 2), "#000000")
        self.assertEqual(session.color_at(50, -3), "#000000")      # kept on the picture

    def test_a_modal_dialog_doesnt_take_the_loupes_events(self):
        # Generate a Palette runs modal; its grab mustn't reach the loupe (the eyedropper froze in it)
        still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 4, 4)
        dialog = Gtk.Dialog(modal=True)
        dialog.show()
        session = eyedropper.LoupeSession(still, lambda color: None)
        loupe = eyedropper.LoupeWindow(session, None)
        self.assertIsNot(loupe.get_group(), dialog.get_group())
        dialog.grab_add()
        self.assertIsNone(loupe.get_group().get_current_grab())
        dialog.grab_remove()
        loupe.destroy()
        dialog.destroy()

    def test_zoom_stays_in_range(self):
        still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 4, 4)
        session = eyedropper.LoupeSession(still, lambda color: None)
        for _ in range(20):
            session.set_zoom(1)
        self.assertEqual(session.zoom, eyedropper.ZOOMS[-1])
        for _ in range(20):
            session.set_zoom(-1)
        self.assertEqual(session.zoom, eyedropper.ZOOMS[0])


def pixbuf_of(canvas):
    return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(canvas.data)), GdkPixbuf.Colorspace.RGB, False, 8,
                                           canvas.width, canvas.height, canvas.width * 3)


@unittest.skipUnless(DISPLAY, "needs a display: run under xvfb-run")
class PaletteFromAPicture(unittest.TestCase):

    def setUp(self):
        self.window = window.PipetteWindow(None, config.load_settings())
        self.window.show()
        settle()

    def tearDown(self):
        self.window.destroy()
        settle()

    def test_a_picture_of_a_palette_gives_its_swatches(self):
        dialog = picture.PictureDialog(self.window, self.window)
        self.assertFalse(dialog.create.get_sensitive())         # nothing yet
        dialog.set_picture(pixbuf_of(palette_page()), "Sunset")
        self.assertEqual(dialog.way.get_active_id(), picture.SWATCHES)
        self.assertEqual(dialog.found, SWATCHES)
        self.assertEqual(dialog.count.get_value_as_int(), 5)
        self.assertEqual(dialog.name.get_text(), "Sunset")
        self.assertTrue(dialog.create.get_sensitive())
        dialog.count.set_value(3)                               # fewer: the biggest, still in order
        dialog.count_settled()                                  # (found again once the number settles)
        self.assertEqual(len(dialog.found), 3)
        # Colors stays where it was set, whichever way the colors are found
        dialog.count.set_value(20)
        dialog.count_settled()
        self.assertEqual(len(dialog.found), 5)                  # only 5 swatches: all of them
        dialog.way.set_active_id(picture.COMMON)
        self.assertEqual(dialog.count.get_value_as_int(), 20)
        self.assertGreater(len(dialog.found), 5)                # as many as the picture has, up to 20
        dialog.way.set_active_id(picture.SWATCHES)
        self.assertEqual(dialog.count.get_value_as_int(), 20)
        self.assertEqual(dialog.found, SWATCHES)
        dialog.set_picture(pixbuf_of(palette_page()), "Again")  # a new picture keeps it too
        self.assertEqual(dialog.count.get_value_as_int(), 20)
        dialog.count.set_value(3)
        dialog.background.set_active(True)
        self.assertIn("#ffffff", dialog.found)
        dialog.destroy()

    def test_a_photo_gives_its_main_colors(self):
        dialog = picture.PictureDialog(self.window, self.window)
        dialog.name.set_text("Mine")                            # a name typed in is kept
        dialog.set_picture(pixbuf_of(photo()), "Wall")
        self.assertEqual(dialog.way.get_active_id(), picture.COMMON)
        self.assertEqual(dialog.count.get_value_as_int(), 8)
        self.assertGreaterEqual(len(dialog.found), 3)       # three colors and noise: no near-duplicates
        self.assertLessEqual(len(dialog.found), 8)
        dialog.threshold.set_value(0)                       # none count as one: all 8
        dialog.count_settled()
        self.assertEqual(len(dialog.found), 8)
        dialog.way.set_active_id(picture.VIVID)
        self.assertEqual(len(dialog.found), 8)
        self.assertEqual(dialog.name.get_text(), "Mine")
        dialog.destroy()

    def test_the_threshold(self):
        w = self.window
        dialog = picture.PictureDialog(w, w)
        self.assertEqual(dialog.threshold.get_value(), 20)
        page = palette_page()
        page.fill(12, 10, 18, 70, "#2a4a57")                        # a shade off in the first swatch: noise
        dialog.set_picture(pixbuf_of(page), "Noisy")
        self.assertEqual(dialog.found, SWATCHES)
        counts = []
        for value in (100, 60, 20, 2):                              # to the left: never fewer
            dialog.threshold.set_value(value)
            dialog.count_settled()
            counts.append(len(dialog.found))
        self.assertEqual(counts, sorted(counts))
        self.assertLess(counts[0], 5)                               # far right: the orange is like the sand
        self.assertEqual(dialog.found, SWATCHES)                    # far left: the noise stays one swatch
        self.assertEqual(w.settings["picture_threshold"], 2)        # kept for next time
        dialog.destroy()
        again = picture.PictureDialog(w, w)
        self.assertEqual(again.threshold.get_value(), 2)
        again.destroy()

    def test_until_colors_is_set_each_way_shows_its_own_number(self):
        dialog = picture.PictureDialog(self.window, self.window)
        photo_like = photo()                                    # a photo, with one flat block in it
        photo_like.fill(20, 20, 60, 40, "#8a2be2")
        dialog.set_picture(pixbuf_of(photo_like), "Wall")
        self.assertEqual(dialog.way.get_active_id(), picture.COMMON)
        self.assertEqual(dialog.count.get_value_as_int(), 8)
        dialog.way.set_active_id(picture.SWATCHES)               # the swatches found: one
        self.assertEqual(dialog.count.get_value_as_int(), len(extract.swatches(dialog.picture)))
        self.assertLess(dialog.count.get_value_as_int(), 8)
        dialog.way.set_active_id(picture.COMMON)                 # back to 8, not stuck at that
        self.assertEqual(dialog.count.get_value_as_int(), 8)
        dialog.way.set_active_id(picture.VIVID)
        self.assertEqual(dialog.count.get_value_as_int(), 8)
        # once set by hand, it stays
        dialog.count.set_value(12)
        dialog.count_settled()
        dialog.way.set_active_id(picture.SWATCHES)
        dialog.way.set_active_id(picture.COMMON)
        self.assertEqual(dialog.count.get_value_as_int(), 12)
        dialog.destroy()

    def test_an_image_file(self):
        path = os.path.join(tempfile.mkdtemp(), "coffee_shop.png")
        pixbuf_of(palette_page()).savev(path, "png", [], [])
        dialog = picture.PictureDialog(self.window, self.window)
        self.assertTrue(dialog.load(path))
        self.assertEqual(dialog.found, SWATCHES)
        self.assertEqual(dialog.name.get_text(), "Coffee shop")
        with open(path, "w") as text:
            text.write("not a picture")
        self.assertFalse(dialog.load(path))
        dialog.destroy()

    def test_selecting_on_the_screen_hides_the_windows(self):
        w = self.window
        w.toggle_rack()
        settle()
        seen = []

        def fake_pick_region(_widget, done):
            seen.append((w.get_visible(), w.rack.get_visible()))
            done(pixbuf_of(palette_page()))
        w.move(200, 150)
        settle()
        where = w.get_position()
        real, delay = window.eyedropper.pick_region, window.HIDE_DELAY_MS
        window.eyedropper.pick_region, window.HIDE_DELAY_MS = fake_pick_region, 1
        try:
            dialog = picture.PictureDialog(w, w.rack)
            dialog.select_on_screen()
        finally:
            window.eyedropper.pick_region, window.HIDE_DELAY_MS = real, delay
        self.assertEqual(seen, [(False, False)])
        self.assertEqual(w.get_position(), where)              # back where it was
        self.assertTrue(w.get_visible() and w.rack.get_visible())
        self.assertFalse(dialog.get_visible())         # shown when it runs, over the picker: never at 0, 0
        self.assertEqual(dialog.found, SWATCHES)
        self.assertEqual(dialog.name.get_text(), "From the screen")
        dialog.destroy()

    def test_the_palette_is_added(self):
        w = self.window
        real = picture.PictureDialog.run_dialog
        picture.PictureDialog.run_dialog = lambda dialog, start=None: dialog.destroy() or ("Sunset", SWATCHES)
        try:
            w.picture_palette(start="image")
        finally:
            picture.PictureDialog.run_dialog = real
        self.assertEqual(w.palette().name, "Sunset")
        self.assertEqual([c for c in w.palette().colors if c], SWATCHES)
        self.assertIn(w.palette_id, w.my_palettes())
        self.assertIn("palette-screen", w.menus.items)
        self.assertIn("palette-image", w.menus.items)

    def test_a_box_drawn_on_the_screen(self):
        still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 40, 30)
        still.fill(0x000000ff)
        got = []
        session = eyedropper.LoupeSession(still, got.append, region=True)
        session.anchor, session.corner = (12, 20), (11, 19)     # too small: started again
        session.take_box()
        self.assertEqual(got, [])
        self.assertIsNone(session.anchor)
        session.anchor, session.corner = (30, 25), (5, 4)       # drawn up and to the left
        self.assertEqual(session.box(), (5, 4, 26, 22))
        session.take_box()
        settle()
        self.assertEqual((got[0].get_width(), got[0].get_height()), (26, 22))


if __name__ == "__main__":
    unittest.main()
