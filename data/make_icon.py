#!/usr/bin/python3
"""Write the xl-Pipette app icon: Theme Roller's color vortex, with the pipette drawing from its eye.

    python3 data/make_icon.py > usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg
    python3 data/make_icon.py --png 32 usr/share/icons/hicolor/32x32/apps/io.github.xlcheese.XlPipette.png
    python3 data/make_icon.py --pipette 2.1 --liquid '#5b2bd6' '#e53935'   # bigger, purple to red

With --png (or --size), the icon is drawn for that many pixels: the border is one whole pixel, on the
pixel grid, as in Theme Roller's small icons, and the pipette's outline is thick enough to see.

data/vortex.jpg is the picture in Theme Roller's icon (theme-roller/data/icons/xl-cheeselooks.svg);
the tile, its rims and the rounded corners are drawn the same way.

Copyright (C) 2026 Wesley Hayslip. GPL-3.0-or-later.
"""
import argparse, base64, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIEW = 256                  # the drawing is 256 units square
TILE = (8, 240, 52)         # Theme Roller's tile: where it starts, how wide it is, its corner radius
EYE = (175, 174)            # the eye of the vortex, where the pipette's tip is

# The pipette lying down, tip at the left (x = 0), drawn small: --pipette makes it big
SHAPE = '''
      <path d="M0 -2.2 L14 -7 H60 V7 H14 L0 2.2 Z"/>
      <rect x="58" y="-10" width="9" height="20" rx="2"/>
      <rect x="65" y="-11" width="22" height="22" rx="11"/>'''

SVG = '''<!-- xl-Pipette icon: Theme Roller's color vortex, with the pipette drawing from its eye.
     Copyright (C) 2026 Wesley Hayslip. GPL-3.0-or-later. Made by data/make_icon.py. -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%(pixels)s" height="%(pixels)s" viewBox="0 0 256 256">
  <defs>
    <clipPath id="c"><rect x="%(t)s" y="%(t)s" width="%(tw)s" height="%(tw)s" rx="%(r)s"/></clipPath>
    <g id="shape">%(shape)s
    </g>
    <linearGradient id="glass" x1="0" y1="-7" x2="0" y2="7" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dcdcdc"/>
    </linearGradient>
    <linearGradient id="liquid" x1="0" y1="0" x2="44" y2="0" gradientUnits="userSpaceOnUse">
      %(stops)s
    </linearGradient>
  </defs>
  <image x="%(t)s" y="%(t)s" width="%(tw)s" height="%(tw)s" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)" xlink:href="data:image/jpeg;base64,%(picture)s"/>
%(rims)s
  <!-- the pipette: its tip in the eye, pointing down and right; a white outline with a dark edge,
       so it stands out from light and dark colors alike -->
  <g transform="translate(%(x)s %(y)s) rotate(45) scale(-%(size)s %(size)s)">
    <use xlink:href="#shape" transform="translate(-2 0)" opacity="0.35"/>
    <use xlink:href="#shape" fill="#1e1e1e" stroke="#1e1e1e" stroke-width="%(edge)s" stroke-linejoin="round" opacity="0.75"/>
    <use xlink:href="#shape" fill="#ffffff" stroke="#ffffff" stroke-width="%(halo)s" stroke-linejoin="round"/>
    <path d="M0 -2.2 L14 -7 H60 V7 H14 L0 2.2 Z" fill="url(#glass)" stroke="#8a8a8a" stroke-width="%(line)s"/>
    <path d="M1.5 -1.4 L14 -5.6 H44 V5.6 H14 L1.5 1.4 Z" fill="url(#liquid)"/>
    <path d="M14 -5.6 H44" stroke="#ffffff" stroke-opacity="0.7" stroke-width="0.9"/>
    <rect x="58" y="-10" width="9" height="20" rx="2" fill="#5a5a5a" stroke="#2a2a2a" stroke-width="0.6"/>
    <rect x="65" y="-11" width="22" height="22" rx="11" fill="#3a3a3a" stroke="#1e1e1e" stroke-width="0.6"/>
    <rect x="69" y="-7.5" width="13" height="4" rx="2" fill="#ffffff" opacity="0.25"/>
  </g>
</svg>
'''


def number(value):
    return ("%.3f" % value).rstrip("0").rstrip(".")


def svg(pixels=None, pipette=1.95, liquid=("#d81b60", "#ff9800")):
    """The icon as SVG text: for any size (pixels None), or drawn for that many pixels."""
    unit = VIEW / (pixels or 128)               # units per pixel (the scalable one is tuned for 128 px)
    if pixels:
        # The tile on whole pixels: one pixel in from the edge, none at 16 px
        t = (1 if pixels > 16 else 0) * unit
        tw = VIEW - 2 * t
    else:
        t, tw = TILE[0], TILE[1]
    stretch = tw / TILE[1]
    r = TILE[2] * stretch
    if pixels:
        # One pixel of dark border, its outside on the tile's edge; a faint light line inside, from 48 px
        rims = ('  <rect x="{0}" y="{0}" width="{1}" height="{1}" rx="{2}" fill="none" stroke="#000000" '
                'stroke-opacity="0.5" stroke-width="{3}"/>').format(
                    number(t + unit / 2), number(tw - unit), number(r - unit / 2), number(unit))
        if pixels >= 48:
            rims += ('\n  <rect x="{0}" y="{0}" width="{1}" height="{1}" rx="{2}" fill="none" stroke="#FFFFFF" '
                     'stroke-opacity="0.25" stroke-width="{3}"/>').format(
                         number(t + unit * 1.5), number(tw - unit * 3), number(r - unit * 1.5), number(unit))
    else:
        rims = ('  <rect x="8.75" y="8.75" width="238.5" height="238.5" rx="51.25" fill="none" stroke="#000000" '
                'stroke-opacity="0.38" stroke-width="1.5"/>\n'
                '  <rect x="10.5" y="10.5" width="235" height="235" rx="49.5" fill="none" stroke="#FFFFFF" '
                'stroke-opacity="0.30" stroke-width="1.5"/>')
    size = pipette * stretch
    local = unit / size                         # the pipette's units per pixel
    # each side of the outline: white, then the dark edge, in pixels; more of both when small
    if pixels and pixels <= 16:
        white, dark = 0.6, 0.6
    elif pixels and pixels <= 32:
        white, dark = 1.0, 0.8
    else:
        white, dark = 1.2, 0.7
    picture = base64.b64encode(open(os.path.join(HERE, "vortex.jpg"), "rb").read()).decode()
    return SVG % {
        "pixels": pixels or VIEW, "t": number(t), "tw": number(tw), "r": number(r), "rims": rims,
        "shape": SHAPE, "picture": picture,
        "x": number(t + (EYE[0] - TILE[0]) * stretch), "y": number(t + (EYE[1] - TILE[0]) * stretch),
        "size": number(size),
        "halo": number(2 * white * local), "edge": number(2 * (white + dark) * local),
        "line": number(max(0.6, 0.5 * local)),
        "stops": "".join('<stop offset="%s" stop-color="%s"/>' % (number(i / max(1, len(liquid) - 1)), c)
                         for i, c in enumerate(liquid)),
    }


def main():
    parser = argparse.ArgumentParser(description="Write the xl-Pipette icon.")
    parser.add_argument("--size", type=int, help="draw it for this many pixels (SVG on stdout)")
    parser.add_argument("--png", nargs=2, metavar=("PIXELS", "FILE"), help="draw it for PIXELS and save a PNG")
    parser.add_argument("--pipette", type=float, default=1.95, help="how big the pipette is")
    parser.add_argument("--liquid", nargs="+", default=["#d81b60", "#ff9800"],
                        help="the liquid's colors, from the tip up")
    args = parser.parse_args()
    if args.png:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        pixels = int(args.png[0])
        loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
        loader.set_size(pixels, pixels)
        loader.write(svg(pixels, args.pipette, args.liquid).encode())
        loader.close()
        loader.get_pixbuf().savev(args.png[1], "png", [], [])     # keeps the corners transparent
    else:
        sys.stdout.write(svg(args.size, args.pipette, args.liquid))


if __name__ == "__main__":
    main()
