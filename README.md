<img src="usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg" alt="" width="96" align="right">

# xl-Pipette

A color picker for Linux Mint and the Cinnamon, MATE and XFCE desktops, on X11 and Wayland. It is a
color picker of its own, and a helper other programs (such as Theme Roller) call to ask for a color.
Its menus are a [Buffet menu](https://github.com/xlcheese/buffet-menu): every menu at once, from one
button in the title bar.

![xl-Pipette](screenshots/main.png)

- Four ways to choose a color: a hue ring and triangle, a hue bar and square, a spectrum, and an OKLCH
  area that shows which colors the screen can't show.
- Sliders drawn as GIMP draws them: HSV, HSL or OKLCH, then RGB and Alpha, each with a number box and
  up and down arrows (Shift: ten steps).
- The value as Hex, RGB, HSL or OKLCH, in CSS syntax. OKLCH values are written with the fewest digits
  that give back exactly the same color.
- 103 built-in palettes in collections: Basics (Tango, grays, Gruvbox, Material, Material Static and
  Material Baseline, CSS named colors, web-safe and ISCC–NBS colors), The Kitchen (28 of xl-Pipette's
  own), Linux Mint's Mint-Y and Mint-X accents, Charts (Okabe–Ito, Viridis and friends, colorblind-friendly
  colors), ColorBrewer, and Retro & Web (old computers and consoles, desktops and web frameworks, from
  Robert-96/gimp-color-palettes). Material Static and Baseline are Google's tonal palettes, one hue to a
  row, dark to light. The Pantry keeps 12 colors for later, and Recent shows your last colors.
- My Palettes, your bookmarks: the palettes you made and the built-in ones you starred (Tango, Grays,
  Gruvbox and Material to start, 36 colors each). The button beside the Palette heading shows the palette
  shown as a strip of its colors; click it to choose another from Recent or My Palettes, or search them and the Extended Library by name or color.
  Palette → In My Palettes adds the palette shown to My Palettes, or takes it out.
- The Palette Rack (Ctrl+R) has two pages, switched in its title bar. My Palettes is in your order: drag a
  palette by its handle to move it. The Extended Library is every built-in palette, in two columns, with
  a search by name and by color: a word such as blue, pastel or warm, or a code such as #e63946. The
  colors that matched are drawn wider. A star on each card adds it to My Palettes.
- A palette always takes the same room in the window: a long one gets smaller swatches, so even 256 colors
  show at once. The number of colors shows beside its name.
- Palettes of your own, changed in place: click a "+" to keep the current color there, right-click a color
  to replace, clear or remove it. Changes are saved as you go, and Undo and Redo take them back.
- GIMP palettes (.gpl) of any length can be imported and exported.
- Generate, above the Palette heading: a new palette from the current Color, an Image, or a screen
  Selection, in one click.
- Generate a palette from the current color (Ctrl+G), or from a color picked with its eyedropper: Shades, Analogous,
  Complementary, Split Complementary, Triadic or Square, 2 to 36 colors, worked out in OKLCH so the steps
  look even. The color itself is always in it; Shuffle varies the hues, lightness and chroma a little.
- A palette from a picture: draw a box around colors anywhere on the screen (Ctrl+Shift+D), such as a
  palette on a web page, or open an image file. A picture of a palette gives its swatches, in order,
  leaving out the background and the text; a photo gives its most common or most vivid colors, up to 36.
  xl-Pipette guesses which suits the picture. Threshold, as in GIMP's Select by Color, is the smallest
  difference between two colors in the palette: to the right, look-alikes are left out (and a photo's
  palette refilled with more distinct colors); to the left, never fewer colors. Everything is worked out on your computer.
- An eyedropper that works on Cinnamon, MATE and XFCE, on X11 and Wayland, without GNOME's screenshot
  service: the screen is frozen and shown with a magnifier, so you can pick the exact pixel.
- The color's name: its CSS, Tango or X11 name, or the nearest one ("Close to Steel Blue 3"), judged
  in OKLab as your eye would, and written as a name ("Dark Olive Green", not "darkolivegreen"). CSS and
  X11 names can be typed into the value box, with or without spaces.
- The color in plain words, from the ISCC–NBS System of Color Designation: 267 names made of a few
  simple words, such as "Moderate greenish blue" or "Greenish white".
- Contrast: the color as text on a background of your choice, with the contrast ratio and whether it is
  enough for text (WCAG 2 AA and AAA) and for large text and icons. Swap the two to try it the other way.
- In the Rack, each palette is a strip of its colors: hover a color to see its value, click a strip to
  show that palette in the picker. Duplicate, rename, sort, export or delete one from its menu. Drag a
  color to a new place in its strip to arrange a palette by hand, or drop one in just where you want it.
  Sorting a built-in palette makes a sorted copy.
- Drag and drop: drag any swatch, the current or previous color, or the Contrast background, and drop it
  on the Pantry, one of your palettes, the color area or the background. Inside a palette or the Pantry a
  drag moves a color (hold Ctrl to copy it instead), and Undo takes it back. Colors also travel to and
  from other apps: GTK color buttons, GIMP and Inkscape take the exact color, and a text editor gets
  the value in your chosen format.
- All the menus at once in a Buffet menu.
- Tips: each time the picker starts, a short tip points at one of its features, until you've seen them
  all. Help > Tips shows them again, and a checkbox in the tip turns them off. Tips never show when
  another program asks for a color.

| ![The OKLCH area](screenshots/oklch.png) | ![The Buffet menu](screenshots/buffet-menu.png) |
|:---:|:---:|
| The OKLCH area: the faded part is beyond what the screen can show | The Buffet menu |

![The eyedropper](screenshots/eyedropper.png)

The eyedropper: the screen is frozen, and the loupe shows each pixel. Scroll to zoom, and the arrow keys
move one pixel at a time.

## Install

### Linux Mint, Ubuntu, and Debian

Download the `.deb` from the [latest release](https://github.com/xlcheese/xlpipette/releases/latest)
and open it, or install it from a terminal:

```bash
sudo apt install ./xl-pipette_0.1_all.deb
```

xl-Pipette then appears in the menu under **Graphics**.

## Running it from the source folder

xl-Pipette needs Python 3 and GTK 3 with PyGObject (on Linux Mint: `python3-gi`, `gir1.2-gtk-3.0` and
`python3-gi-cairo`). `python3-numpy` makes the OKLCH area sharper; it works without it.

```bash
python3 usr/lib/xl-pipette/xl_pipette.py
```

## Asking for a color from another program

![Helper mode](screenshots/helper.png)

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

## Build the package

```bash
sudo apt install debhelper dh-python gettext
```

```bash
dpkg-buildpackage -us -uc -b
```

The package is written to the folder above this one. `debian/rules` uses the Makefile, which can also be
used on its own:

- `make` compiles the translations and writes the menu entry
- `make install` installs everything under `/usr` (or `PREFIX`, into `DESTDIR`)
- `make pot` updates `po/xl-pipette.pot` after any text in the program changes

The icon is made by `data/make_icon.py`: Theme Roller's color vortex (`data/vortex.jpg`, the picture in
Theme Roller's icon), with the pipette drawing from its eye. Each PNG is drawn for its own size, so the
border stays one sharp pixel and the pipette's outline stays visible:

```bash
python3 data/make_icon.py > usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg
```

```bash
python3 data/make_icon.py --png 32 usr/share/icons/hicolor/32x32/apps/io.github.xlcheese.XlPipette.png
```

## Translate

xl-Pipette uses gettext. German, Spanish, French, Italian, Dutch, Brazilian Portuguese and Russian are
included as drafts that still need a review by native speakers: corrections are very welcome.

To start a new language, for example Polish:

```bash
msginit -i po/xl-pipette.pot -l pl -o po/pl.po
```

Translate the `msgstr` lines in `po/pl.po` (with Poedit, or any text editor), add `pl` to `po/LINGUAS`,
and run `make`. To try it from the source folder:

```bash
make
```

```bash
LANGUAGE=pl python3 usr/lib/xl-pipette/xl_pipette.py
```

Color notation stays as it is: Hex, RGB, HSL, OKLCH, `rgb(…)` and the like are the same in every
language. Text such as `%s` or `{shortcut}` must be kept exactly.

## License

GPL-3.0-or-later. Copyright © 2026 Wesley Hayslip.
