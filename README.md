# xl-Pipette

A color picker for Linux Mint and the Cinnamon, MATE and XFCE desktops, on X11 and Wayland.

xl-Pipette is a work in progress. It will be both a color picker of its own and a helper other programs
(such as Theme Roller) call to ask for a color.

- Four ways to choose a color: a hue ring and triangle, a hue bar and square, a spectrum, and an OKLCH
  area that shows which colors the screen can't show.
- Sliders drawn as GIMP draws them: HSV, HSL or OKLCH, then RGB and Alpha.
- The value as Hex, RGB, HSL or OKLCH, in CSS syntax. OKLCH values are written with the fewest digits
  that give back exactly the same color.
- The Tango palette, a palette of grays, the Pantry (colors you keep) and your Recent colors.
- Palettes of your own, changed in place: click a "+" to keep the current color there, right-click a color
  to replace, clear or remove it. Changes are saved as you go, and Undo and Redo take them back.
- GIMP palettes (.gpl) can be imported and exported.
- An eyedropper that works on Cinnamon, MATE and XFCE, on X11 and Wayland, without GNOME's screenshot
  service: the screen is frozen and shown with a magnifier, so you can pick the exact pixel.
- All the menus at once in a Buffet menu.

## Running it from the source folder

xl-Pipette needs Python 3 and GTK 3 with PyGObject (on Linux Mint: `python3-gi`, `gir1.2-gtk-3.0` and
`python3-gi-cairo`). `python3-numpy` makes the OKLCH area sharper; it works without it.

```bash
python3 usr/lib/xl-pipette/xl_pipette.py
```

## Asking for a color from another program

```bash
xl-pipette --color '#1c6872' --title 'Accent color'
```

xl-Pipette opens in helper mode (the palettes, without the sliders, with Cancel and Select). Select prints
the color, such as `#1c6872`, and exits with 0; Cancel, Esc or closing the window prints nothing and exits
with 1. Other options:

- `--alpha`: an Alpha slider, and `#rrggbbaa` when the color isn't opaque.
- `--live`: each change is printed too, one per line, for a live preview (no more than one every 50 ms).
  The last line is the chosen color; on Cancel, go back to the color you started with.
- `--format hex|rgb|hsl|oklch`: how the color is printed.
- `--barebones`: only the color area and the value. `--standard`: everything, nothing printed.

## Tests

The color tests need nothing else. The window tests need a display, and the eyedropper tests a D-Bus
session of their own (they put a fake Cinnamon screenshot service on it); without them, those tests are
skipped.

```bash
python3 -m unittest discover -s tests
```

```bash
dbus-run-session -- xvfb-run -a python3 -m unittest discover -s tests
```

## License

GPL-3.0-or-later. Copyright © 2026 Wesley Hayslip.
