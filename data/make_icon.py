#!/usr/bin/python3
"""Write the xl-Pipette app icon: Theme Roller's color vortex with the pipette on it.

    python3 data/make_icon.py > usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg
    python3 data/make_icon.py --small > icon-16.svg    # a bigger, bolder pipette for 16 px

Copyright (C) 2026 Wesley Hayslip. GPL-3.0-or-later.
"""
import colorsys, math, random, sys

CX, CY = 76, 76          # the eye of the vortex
R = 100                   # far enough to reach every corner of the tile
TWIST = 1.4               # how far the bands turn as they near the eye
BANDS = 120               # thin bands of color, like fibers
HUE0 = 0.95               # where the hues start: purple top left, orange right
SMALL = "--small" in sys.argv

def hexcolor(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1, s, v)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

def point(theta, r):
    t = theta + TWIST * math.log(r / R)
    return CX + r * math.cos(t), CY + r * math.sin(t)

def band(i):
    a0 = 2 * math.pi * i / BANDS
    a1 = 2 * math.pi * (i + 1.08) / BANDS      # a hair of overlap: no seams
    rs = [R * (0.94 ** k) for k in range(0, 58)]   # down to about 1 px
    out = [point(a0, r) for r in rs] + [point(a1, r) for r in reversed(rs)]
    return "M" + " L".join("%.1f %.1f" % p for p in out) + " Z"

FIBERS = random.Random(7)   # fixed seed: the same fibers every time

def bands():
    parts = []
    for i in range(BANDS):
        # hue runs round the eye; a soft ripple of brightness gives the streaks
        h = HUE0 + i / BANDS
        v = min(1, 0.84 + 0.16 * FIBERS.random())
        s = 0.66 + 0.26 * FIBERS.random()
        parts.append('<path d="%s" fill="%s"/>' % (band(i), hexcolor(h, s, v)))
    return "\n      ".join(parts)

PIPETTE = '''
  <!-- the pipette, its tip at the eye, drawing the color up -->
  <g transform="translate(%(x)s %(y)s) rotate(-45) scale(%(scale)s) translate(38 0)">
    <g fill="#ffffff" stroke="#ffffff" stroke-width="%(halo)s" stroke-linejoin="round" opacity="0.85">
      <path d="M-38 -2.2 L-24 -7 H22 V7 H-24 L-38 2.2 Z"/>
      <rect x="20" y="-10" width="9" height="20" rx="2"/>
      <rect x="27" y="-11" width="22" height="22" rx="11"/>
    </g>
    <g transform="translate(-1.6 1.6)" opacity="0.35">
      <path d="M-38 -2.2 L-24 -7 H22 V7 H-24 L-38 2.2 Z"/>
      <rect x="20" y="-10" width="9" height="20" rx="2"/>
      <rect x="27" y="-11" width="22" height="22" rx="11"/>
    </g>
    <path d="M-38 -2.2 L-24 -7 H22 V7 H-24 L-38 2.2 Z" fill="url(#glass)" stroke="#4a4a4a" stroke-width="1.2"/>
    <path d="M-36.5 -1.4 L-24 -5.6 H6 V5.6 H-24 L-36.5 1.4 Z" fill="url(#liquid)"/>
    <path d="M-24 -5.6 H6" stroke="#ffffff" stroke-opacity="0.7" stroke-width="1.2"/>
    <rect x="20" y="-10" width="9" height="20" rx="2" fill="#5a5a5a" stroke="#2a2a2a" stroke-width="0.8"/>
    <rect x="27" y="-11" width="22" height="22" rx="11" fill="#3a3a3a" stroke="#1e1e1e" stroke-width="0.8"/>
    <rect x="31" y="-7.5" width="13" height="4" rx="2" fill="#ffffff" opacity="0.25"/>
  </g>'''

SVG = '''<!-- xl-Pipette icon: Theme Roller's color vortex, with the pipette.
     Copyright (C) 2026 Wesley Hayslip. GPL-3.0-or-later.
     Made by data/make_icon.py; the bands are spirals round the eye at (%(cx)s, %(cy)s). -->
<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
  <defs>
    <clipPath id="tile"><rect x="8" y="8" width="112" height="112" rx="22"/></clipPath>
    <radialGradient id="eye" cx="%(cx)s" cy="%(cy)s" r="40" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#0b0820" stop-opacity="0.95"/>
      <stop offset="0.3" stop-color="#140c38" stop-opacity="0.55"/>
      <stop offset="1" stop-color="#140c38" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.22"/>
      <stop offset="0.5" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="1" stop-color="#000000" stop-opacity="0.12"/>
    </linearGradient>
    <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dedede"/>
    </linearGradient>
    <linearGradient id="liquid" gradientUnits="userSpaceOnUse" x1="-38" y1="0" x2="6" y2="0">
      <stop offset="0" stop-color="#ff5a1f"/><stop offset="1" stop-color="#ffb21f"/>
    </linearGradient>
  </defs>
  <rect x="8" y="9.5" width="112" height="112" rx="22" fill="#000" opacity="0.2"/>
  <g clip-path="url(#tile)">
    <g>
      %(bands)s
    </g>
    <rect x="0" y="0" width="128" height="128" fill="url(#eye)"/>
    <rect x="8" y="8" width="112" height="112" fill="url(#sheen)"/>
  </g>
  <rect x="8.5" y="8.5" width="111" height="111" rx="21.5" fill="none" stroke="#3c3c3c" stroke-opacity="0.7" stroke-width="1"/>
  <rect x="9.5" y="9.5" width="109" height="109" rx="20.5" fill="none" stroke="#ffffff" stroke-opacity="0.3" stroke-width="1"/>
  %(pipette)s
</svg>
'''

pip = PIPETTE % ({"x": CX - 22, "y": CY + 18, "scale": 1.05, "halo": 9} if SMALL
                 else {"x": CX - 7, "y": CY + 7, "scale": 0.72, "halo": 4})
sys.stdout.write(SVG % {"cx": CX, "cy": CY, "bands": bands(), "pipette": pip})
