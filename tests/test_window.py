# xl-Pipette tests: the window, under a display (on a server: xvfb-run python3 -m unittest tests.test_window).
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
    import window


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
        self.assertEqual(w.name_label.get_text(), "teal")
        self.assertEqual(w.plain_label.get_text(), "strong bluish green")
        w.use_swatch(0, "#fe0102")
        self.assertEqual(w.name_label.get_text(), "close to red")
        self.assertEqual(w.plain_label.get_text(), "vivid reddish orange")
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

    def test_zoom_stays_in_range(self):
        still = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 4, 4)
        session = eyedropper.LoupeSession(still, lambda color: None)
        for _ in range(20):
            session.set_zoom(1)
        self.assertEqual(session.zoom, eyedropper.ZOOMS[-1])
        for _ in range(20):
            session.set_zoom(-1)
        self.assertEqual(session.zoom, eyedropper.ZOOMS[0])


if __name__ == "__main__":
    unittest.main()
