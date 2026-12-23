<p align="center">
  <img src="usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg" width="128" alt="xl-Pipette's icon: a pipette drawing from a swirl of colors">
</p>

<h1 align="center">xl-Pipette</h1>

<p align="center"><b>A color picker and palette kitchen for Linux Mint: Cinnamon, MATE and XFCE, on X11 and Wayland.</b></p>

<p align="center">
  <a href="https://github.com/xlcheese/xlpipette/releases/latest"><b>⬇&nbsp;Download for Linux&nbsp;Mint (.deb)</b></a>
</p>

<p align="center">
  <a href="#install">How to install</a>
  &nbsp;·&nbsp; <a href="#choosing-a-color">What it does</a>
  &nbsp;·&nbsp; Free and open source
  &nbsp;·&nbsp; <a href="https://www.paypal.com/donate/?hosted_button_id=SDDYDENKXPCWN">Like xl-Pipette? Leave a tip!&nbsp;☕</a>
</p>

<p align="center">
  <img src="screenshots/main.png" alt="xl-Pipette's window: a color square and sliders on the left, the Gruvbox palette, the Pantry and the Generate buttons on the right">
  <br><i>The picker with the Gruvbox palette: pick, name, check contrast and keep colors in one window.</i>
</p>

Use xl-Pipette on its own, or as the helper other programs (such as [Theme Roller](https://github.com/xlcheese/theme-roller)) call when they need a
color. It has an eyedropper that works without GNOME, 100+ built-in palettes, palettes of your own, and
palettes made for you from a color, an image or anything on the screen.

## Choosing a color

- **Four color areas:** a hue ring and triangle, a hue bar and square, a spectrum, and an OKLCH area that
  shows which colors the screen can't show.
- **Sliders painted with their colors:** HSV, HSL or OKLCH, then RGB and Alpha, each with a number box and
  up and down arrows (Shift: ten steps).
- **The value in Hex, RGB, HSL or OKLCH,** in CSS syntax. OKLCH values are written with the fewest digits
  that give back exactly the same color.
- **The color's name:** its CSS, Tango or X11 name, or the nearest one ("Close to Steel Blue 3"), judged in
  OKLab as your eye would. CSS and X11 names can be typed into the value box, with or without spaces.
- **The color in plain words,** from the ISCC–NBS System of Color Designation, such as "Moderate greenish
  blue" or "Greenish white".
- **Contrast checker:** the color as text on a background of your choice, with the contrast ratio and whether it is
  enough for text (WCAG 2 AA and AAA) and for large text and icons. Swap the two to try it the other way.
- **Recent** shows your last colors, and the **Pantry** keeps 12 for later.

| ![The OKLCH area](screenshots/oklch.png) | ![The Buffet menu](screenshots/buffet-menu.png) |
|:---:|:---:|
| The OKLCH area: the faded part is beyond what the screen can show | Every menu at once, in a [Buffet menu](https://github.com/xlcheese/buffet-menu) |

## The eyedropper with a loupe

![The eyedropper](screenshots/eyedropper.png)

Pick a color from anywhere on the screen (Ctrl+D), on Cinnamon, MATE and XFCE, on X11 and Wayland,
without GNOME's screenshot service. The screen is frozen and the loupe shows each pixel for precise picking: scroll to zoom,
and the arrow keys move one pixel at a time.

## Palettes

![The Palette Rack](screenshots/rack.png)

- **100+ built-in palettes in collections:** Basics (Tango, Grays, Gruvbox, Material, Google's Material
  Static and Material Baseline tonal palettes, CSS named colors, web-safe and ISCC–NBS colors), The
  Kitchen (28 of xl-Pipette's own), Linux Mint's Mint-Y and Mint-X accents, Charts (Okabe–Ito, Viridis
  and other colorblind-friendly colors), ColorBrewer, and Retro & Web (old computers and consoles,
  desktops and web frameworks).
- **My Palettes, your bookmarks:** the palettes you made and the built-in ones you starred (Tango, Grays,
  Gruvbox and Material to start). The button beside the Palette heading shows the palette as a strip
  of its colors: click it to choose another, or search all of them by name or by color.
- **The Palette Rack (Ctrl+R):** My Palettes in your order (drag one by its handle to move it), and the
  Extended Library of every built-in palette, searchable by a word such as blue, pastel or warm, or a
  code such as #e63946. Hover a color to see its value; click a palette to show it in the picker.
- **Palettes of your own, changed in place:** click a "+" to keep the current color there, right-click a
  color to replace, clear or remove it. Changes are saved as you go, and Undo and Redo take them back.
  Duplicate, rename, sort, export or delete a palette from its menu in the Rack.
- **A palette always takes the same room in the window:** a long one gets smaller swatches, so even 256
  colors show at once. Tonal palettes keep one hue to a row.
- **Drag and drop:** drag any swatch onto the Pantry, one of your palettes, the color area or the Contrast
  background. Inside a palette a drag moves a color (hold Ctrl to copy it). Colors also travel to and
  from other apps: GTK color buttons, GIMP and Inkscape take the exact color, and a text editor gets the
  value in your chosen format.
- **GIMP palettes** (.gpl) of any length can be imported and exported.

## Making palettes

The Generate row, above the palette, makes a new palette in one click: from the current **Color**, from
an **Image**, or from a screen **Selection**.

| ![Generate a palette from a color](screenshots/generate.png) | ![A palette from a screen selection](screenshots/picture.png) |
|:---:|:---:|
| From a color (Ctrl+G) | From a screen selection (Ctrl+Shift+D) or an image |

- **From a color:** Shades, Analogous, Complementary, Split Complementary, Triadic or Square, 2 to 36
  colors, worked out in OKLCH so the steps look even. Start from the current color or pick one with the
  eyedropper; Shuffle varies the hues, lightness and chroma a little.
- **From a picture:** found a palette you love on a web page? Drag a box around it, or open an image
  file. A picture of a palette gives its swatches in order, leaving out the background and the text; a
  photo gives its most common or most vivid colors, up to 36. Threshold, as in GIMP's Select by Color,
  sets how different two colors must be to both stay. Everything is worked out on your computer.

## Tips

Each time the picker starts, a short tip points at one of its features, until you've seen them all.
Help → Tips shows them again, and a checkbox in the tip turns them off. Tips never show when another
program asks for a color.

## Install

### Linux Mint and Ubuntu, from the PPA

For Linux Mint 22 and Ubuntu 24.04 (noble), and for Ubuntu 26.04 (resolute) and the Mint built on it.
Add the xl-apps PPA once, and xl-Pipette then updates with the rest of the system:

```bash
sudo add-apt-repository ppa:xl-cheese/xl-apps
```

```bash
sudo apt update
```

```bash
sudo apt install xl-pipette
```

The same PPA also has [Theme Roller](https://github.com/xlcheese/theme-roller).

### Any Debian-based system, from the .deb

Download the `.deb` from the [latest release](https://github.com/xlcheese/xlpipette/releases/latest)
and open it, or install it from a terminal:

```bash
sudo apt install ./xl-pipette_0.1.1_all.deb
```

xl-Pipette then appears in the menu under **Graphics**.

### Mac

xl-Pipette also runs on macOS 15 (Sequoia) or newer as an ordinary app, on Apple silicon (M1 and later).
Download `xl-Pipette-0.1.dmg` from the
[latest release](https://github.com/xlcheese/xlpipette/releases/latest), open it, and drag xl-Pipette to Applications. The app isn't signed with
an Apple developer account, so the first time macOS won't open it: try once, then go to System Settings →
Privacy & Security, find "xl-Pipette was blocked", and click **Open Anyway**. The first time you pick
from the screen, allow xl-Pipette under Screen & System Audio Recording. More in
[mac/README.md](mac/README.md).

## Running it from the source folder

xl-Pipette needs Python 3 and GTK 3 with PyGObject (on Linux Mint: `python3-gi`, `gir1.2-gtk-3.0` and
`python3-gi-cairo`). `python3-numpy` makes the OKLCH area sharper; it works without it.

```bash
python3 usr/lib/xl-pipette/xl_pipette.py
```

## Asking for a color from another program

| ![Helper mode](screenshots/helper.png) | ![Barebones mode](screenshots/barebones.png) |
|:---:|:---:|
| Helper mode | Barebones mode (`--barebones`) |

```bash
xl-pipette --color '#1c6872' --title 'Accent color'
```

xl-Pipette opens in helper mode (the palettes, without the sliders, with Cancel and Select). Select prints
the color, such as `#1c6872`, and exits with 0; Cancel, Esc or closing the window prints nothing and exits
with 1. Other options:

- `--alpha`: an Alpha slider, and `#rrggbbaa` when the color isn't opaque.
- `--live`: each change is printed too, one per line, for a live preview (no more than one every 50 ms).
  The last line is the chosen color. Cancel still prints nothing and exits with 1, so the program that
  asked puts back the color it had (it knows it, and what else went with it).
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

The icon is made by `data/make_icon.py`: [Theme Roller](https://github.com/xlcheese/theme-roller)'s color vortex (`data/vortex.jpg`, the picture in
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
