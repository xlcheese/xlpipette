#!/usr/bin/python3
"""Write the xl-Pipette app icon: Theme Roller's color vortex, with the pipette drawing from its eye.

    python3 data/make_icon.py > usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg
    python3 data/make_icon.py 2.1 '#5b2bd6' '#e53935'    # a bigger pipette, its liquid purple to red

data/vortex.jpg is the picture in Theme Roller's icon (theme-roller/data/icons/xl-cheeselooks.svg);
the tile, its rims and the rounded corners are drawn the same way.

Copyright (C) 2026 Wesley Hayslip. GPL-3.0-or-later.
"""
import base64, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EYE = (175, 174)      # the eye of the vortex, where the pipette's tip is
SIZE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.95     # how big the pipette is
LIQUID = sys.argv[2:] or ["#d81b60", "#ff9800"]     # the liquid's colors, from the tip up

# The pipette lying down, tip at the left (x = 0), drawn small: SIZE makes it big
SHAPE = '''
      <path d="M0 -2.2 L14 -7 H60 V7 H14 L0 2.2 Z"/>
      <rect x="58" y="-10" width="9" height="20" rx="2"/>
      <rect x="65" y="-11" width="22" height="22" rx="11"/>'''

SVG = '''<!-- xl-Pipette icon: Theme Roller's color vortex, with the pipette drawing from its eye.
     Copyright (C) 2026 Wesley Hayslip. GPL-3.0-or-later. Made by data/make_icon.py. -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="256" height="256" viewBox="0 0 256 256">
  <defs>
    <clipPath id="c"><rect x="8" y="8" width="240" height="240" rx="52"/></clipPath>
    <g id="shape">%(shape)s
    </g>
    <linearGradient id="glass" x1="0" y1="-7" x2="0" y2="7" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dcdcdc"/>
    </linearGradient>
    <linearGradient id="liquid" x1="0" y1="0" x2="44" y2="0" gradientUnits="userSpaceOnUse">
      %(stops)s
    </linearGradient>
  </defs>
  <image x="8" y="8" width="240" height="240" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)" xlink:href="data:image/jpeg;base64,%(picture)s"/>
  <rect x="8.75" y="8.75" width="238.5" height="238.5" rx="51.25" fill="none" stroke="#000000" stroke-opacity="0.38" stroke-width="1.5"/>
  <rect x="10.5" y="10.5" width="235" height="235" rx="49.5" fill="none" stroke="#FFFFFF" stroke-opacity="0.30" stroke-width="1.5"/>
  <!-- the pipette: its tip in the eye, pointing down and right -->
  <g transform="translate(%(x)s %(y)s) rotate(45) scale(-%(size)s %(size)s)">
    <use xlink:href="#shape" transform="translate(-2 0)" opacity="0.35"/>
    <use xlink:href="#shape" fill="#ffffff" stroke="#ffffff" stroke-width="3.2" stroke-linejoin="round" opacity="0.9"/>
    <path d="M0 -2.2 L14 -7 H60 V7 H14 L0 2.2 Z" fill="url(#glass)" stroke="#4a4a4a" stroke-width="0.8"/>
    <path d="M1.5 -1.4 L14 -5.6 H44 V5.6 H14 L1.5 1.4 Z" fill="url(#liquid)"/>
    <path d="M14 -5.6 H44" stroke="#ffffff" stroke-opacity="0.7" stroke-width="0.9"/>
    <rect x="58" y="-10" width="9" height="20" rx="2" fill="#5a5a5a" stroke="#2a2a2a" stroke-width="0.6"/>
    <rect x="65" y="-11" width="22" height="22" rx="11" fill="#3a3a3a" stroke="#1e1e1e" stroke-width="0.6"/>
    <rect x="69" y="-7.5" width="13" height="4" rx="2" fill="#ffffff" opacity="0.25"/>
  </g>
</svg>
'''

picture = base64.b64encode(open(os.path.join(HERE, "vortex.jpg"), "rb").read()).decode()
sys.stdout.write(SVG % {"shape": SHAPE, "picture": picture, "x": EYE[0], "y": EYE[1], "size": SIZE,
                        "stops": "".join('<stop offset="%.3f" stop-color="%s"/>' % (i / max(1, len(LIQUID) - 1), c)
                                                 for i, c in enumerate(LIQUID))})
