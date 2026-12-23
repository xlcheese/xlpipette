# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Color math, with no GTK: the color models (RGB, HSV, HSL, OKLCH), reading and writing color
values ("#ff8467", "rgb(255 132 103)", "oklch(74.6% 0.156 34.4)", CSS names), and the screen's
limit (gamut) in OKLCH.

RGB here is sRGB with channels 0..255; HSV and HSL use hue 0..360 and percentages 0..100;
OKLCH uses lightness 0..1, chroma 0..CHROMA_MAX and hue 0..360. OKLCH is Björn Ottosson's
OKLab (2020) in polar form: its lightness matches how bright a color looks, so two colors with
the same L look equally bright, which HSL's lightness doesn't promise.
"""

import math
import os
import re

import paths

CHROMA_MAX = 0.37   # a little past the most colorful sRGB color (about 0.32): the OKLCH area's top

# The CSS color names (CSS Color Module Level 4), for reading values such as "teal"
CSS_NAMES = {
    "aliceblue": "f0f8ff", "antiquewhite": "faebd7", "aqua": "00ffff", "aquamarine": "7fffd4",
    "azure": "f0ffff", "beige": "f5f5dc", "bisque": "ffe4c4", "black": "000000",
    "blanchedalmond": "ffebcd", "blue": "0000ff", "blueviolet": "8a2be2", "brown": "a52a2a",
    "burlywood": "deb887", "cadetblue": "5f9ea0", "chartreuse": "7fff00", "chocolate": "d2691e",
    "coral": "ff7f50", "cornflowerblue": "6495ed", "cornsilk": "fff8dc", "crimson": "dc143c",
    "cyan": "00ffff", "darkblue": "00008b", "darkcyan": "008b8b", "darkgoldenrod": "b8860b",
    "darkgray": "a9a9a9", "darkgreen": "006400", "darkgrey": "a9a9a9", "darkkhaki": "bdb76b",
    "darkmagenta": "8b008b", "darkolivegreen": "556b2f", "darkorange": "ff8c00", "darkorchid": "9932cc",
    "darkred": "8b0000", "darksalmon": "e9967a", "darkseagreen": "8fbc8f", "darkslateblue": "483d8b",
    "darkslategray": "2f4f4f", "darkslategrey": "2f4f4f", "darkturquoise": "00ced1",
    "darkviolet": "9400d3", "deeppink": "ff1493", "deepskyblue": "00bfff", "dimgray": "696969",
    "dimgrey": "696969", "dodgerblue": "1e90ff", "firebrick": "b22222", "floralwhite": "fffaf0",
    "forestgreen": "228b22", "fuchsia": "ff00ff", "gainsboro": "dcdcdc", "ghostwhite": "f8f8ff",
    "gold": "ffd700", "goldenrod": "daa520", "gray": "808080", "green": "008000",
    "greenyellow": "adff2f", "grey": "808080", "honeydew": "f0fff0", "hotpink": "ff69b4",
    "indianred": "cd5c5c", "indigo": "4b0082", "ivory": "fffff0", "khaki": "f0e68c",
    "lavender": "e6e6fa", "lavenderblush": "fff0f5", "lawngreen": "7cfc00", "lemonchiffon": "fffacd",
    "lightblue": "add8e6", "lightcoral": "f08080", "lightcyan": "e0ffff",
    "lightgoldenrodyellow": "fafad2", "lightgray": "d3d3d3", "lightgreen": "90ee90",
    "lightgrey": "d3d3d3", "lightpink": "ffb6c1", "lightsalmon": "ffa07a", "lightseagreen": "20b2aa",
    "lightskyblue": "87cefa", "lightslategray": "778899", "lightslategrey": "778899",
    "lightsteelblue": "b0c4de", "lightyellow": "ffffe0", "lime": "00ff00", "limegreen": "32cd32",
    "linen": "faf0e6", "magenta": "ff00ff", "maroon": "800000", "mediumaquamarine": "66cdaa",
    "mediumblue": "0000cd", "mediumorchid": "ba55d3", "mediumpurple": "9370db",
    "mediumseagreen": "3cb371", "mediumslateblue": "7b68ee", "mediumspringgreen": "00fa9a",
    "mediumturquoise": "48d1cc", "mediumvioletred": "c71585", "midnightblue": "191970",
    "mintcream": "f5fffa", "mistyrose": "ffe4e1", "moccasin": "ffe4b5", "navajowhite": "ffdead",
    "navy": "000080", "oldlace": "fdf5e6", "olive": "808000", "olivedrab": "6b8e23",
    "orange": "ffa500", "orangered": "ff4500", "orchid": "da70d6", "palegoldenrod": "eee8aa",
    "palegreen": "98fb98", "paleturquoise": "afeeee", "palevioletred": "db7093",
    "papayawhip": "ffefd5", "peachpuff": "ffdab9", "peru": "cd853f", "pink": "ffc0cb",
    "plum": "dda0dd", "powderblue": "b0e0e6", "purple": "800080", "rebeccapurple": "663399",
    "red": "ff0000", "rosybrown": "bc8f8f", "royalblue": "4169e1", "saddlebrown": "8b4513",
    "salmon": "fa8072", "sandybrown": "f4a460", "seagreen": "2e8b57", "seashell": "fff5ee",
    "sienna": "a0522d", "silver": "c0c0c0", "skyblue": "87ceeb", "slateblue": "6a5acd",
    "slategray": "708090", "slategrey": "708090", "snow": "fffafa", "springgreen": "00ff7f",
    "steelblue": "4682b4", "tan": "d2b48c", "teal": "008080", "thistle": "d8bfd8",
    "tomato": "ff6347", "turquoise": "40e0d0", "violet": "ee82ee", "wheat": "f5deb3",
    "white": "ffffff", "whitesmoke": "f5f5f5", "yellow": "ffff00", "yellowgreen": "9acd32",
}

# The CSS names with more than one word, as they read: "darkolivegreen" is "dark olive green"
CSS_SPOKEN = {
    "aliceblue": "alice blue", "antiquewhite": "antique white", "blanchedalmond": "blanched almond",
    "blueviolet": "blue violet", "cadetblue": "cadet blue", "cornflowerblue": "cornflower blue",
    "darkblue": "dark blue", "darkcyan": "dark cyan", "darkgoldenrod": "dark goldenrod",
    "darkgray": "dark gray", "darkgreen": "dark green", "darkgrey": "dark grey", "darkkhaki": "dark khaki",
    "darkmagenta": "dark magenta", "darkolivegreen": "dark olive green", "darkorange": "dark orange",
    "darkorchid": "dark orchid", "darkred": "dark red", "darksalmon": "dark salmon",
    "darkseagreen": "dark sea green", "darkslateblue": "dark slate blue",
    "darkslategray": "dark slate gray", "darkslategrey": "dark slate grey",
    "darkturquoise": "dark turquoise", "darkviolet": "dark violet", "deeppink": "deep pink",
    "deepskyblue": "deep sky blue", "dimgray": "dim gray", "dimgrey": "dim grey",
    "dodgerblue": "dodger blue", "floralwhite": "floral white", "forestgreen": "forest green",
    "ghostwhite": "ghost white", "greenyellow": "green yellow", "hotpink": "hot pink",
    "indianred": "indian red", "lavenderblush": "lavender blush", "lawngreen": "lawn green",
    "lemonchiffon": "lemon chiffon", "lightblue": "light blue", "lightcoral": "light coral",
    "lightcyan": "light cyan", "lightgoldenrodyellow": "light goldenrod yellow", "lightgray": "light gray",
    "lightgreen": "light green", "lightgrey": "light grey", "lightpink": "light pink",
    "lightsalmon": "light salmon", "lightseagreen": "light sea green", "lightskyblue": "light sky blue",
    "lightslategray": "light slate gray", "lightslategrey": "light slate grey",
    "lightsteelblue": "light steel blue", "lightyellow": "light yellow", "limegreen": "lime green",
    "mediumaquamarine": "medium aquamarine", "mediumblue": "medium blue", "mediumorchid": "medium orchid",
    "mediumpurple": "medium purple", "mediumseagreen": "medium sea green",
    "mediumslateblue": "medium slate blue", "mediumspringgreen": "medium spring green",
    "mediumturquoise": "medium turquoise", "mediumvioletred": "medium violet red",
    "midnightblue": "midnight blue", "mintcream": "mint cream", "mistyrose": "misty rose",
    "navajowhite": "navajo white", "oldlace": "old lace", "olivedrab": "olive drab",
    "orangered": "orange red", "palegoldenrod": "pale goldenrod", "palegreen": "pale green",
    "paleturquoise": "pale turquoise", "palevioletred": "pale violet red", "papayawhip": "papaya whip",
    "peachpuff": "peach puff", "powderblue": "powder blue", "rebeccapurple": "rebecca purple",
    "rosybrown": "rosy brown", "royalblue": "royal blue", "saddlebrown": "saddle brown",
    "sandybrown": "sandy brown", "seagreen": "sea green", "skyblue": "sky blue", "slateblue": "slate blue",
    "slategray": "slate gray", "slategrey": "slate grey", "springgreen": "spring green",
    "steelblue": "steel blue", "whitesmoke": "white smoke", "yellowgreen": "yellow green",
}

FORMATS = ("hex", "rgb", "hsl", "oklch")   # what the value box shows and Copy copies


def clamp(x, low, high):
    return low if x < low else high if x > high else x


# --- RGB, HSV and HSL

def hsv_to_rgb(h, s, v):
    """Hue 0..360, saturation and value 0..100 → (r, g, b) as floats 0..255."""
    s /= 100.0
    v /= 100.0
    h = (h % 360.0) / 60.0
    c = v * s
    x = c * (1 - abs(h % 2 - 1))
    m = v - c
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(h) % 6]
    return ((r + m) * 255, (g + m) * 255, (b + m) * 255)


def rgb_to_hsv(r, g, b):
    """(r, g, b) 0..255 → (hue, saturation, value). A gray has no hue: hue is None."""
    r, g, b = r / 255.0, g / 255.0, b / 255.0
    high, low = max(r, g, b), min(r, g, b)
    d = high - low
    if d < 1e-9:
        h = None
    elif high == r:
        h = 60 * (((g - b) / d) % 6)
    elif high == g:
        h = 60 * ((b - r) / d + 2)
    else:
        h = 60 * ((r - g) / d + 4)
    return (h, (d / high * 100) if high > 0 else 0.0, high * 100)


def hsl_to_rgb(h, s, l):
    """Hue 0..360, saturation and lightness 0..100 → (r, g, b) floats 0..255."""
    s /= 100.0
    l /= 100.0
    v = l + s * min(l, 1 - l)
    sv = 2 * (1 - l / v) if v > 0 else 0.0
    return hsv_to_rgb(h, sv * 100, v * 100)


def rgb_to_hsl(r, g, b):
    """(r, g, b) 0..255 → (hue or None, saturation, lightness)."""
    h, _s, v = rgb_to_hsv(r, g, b)
    high, low = max(r, g, b) / 255.0, min(r, g, b) / 255.0
    l = (high + low) / 2
    d = high - low
    s = d / (1 - abs(2 * l - 1)) if d > 1e-9 and 0 < l < 1 else 0.0
    return (h, s * 100, l * 100)


def to_bytes(rgb):
    """(r, g, b) floats → ints 0..255, rounded."""
    return tuple(int(clamp(round(c), 0, 255)) for c in rgb)


_NAME_OF = {}
for _name, _hex in CSS_NAMES.items():
    _NAME_OF.setdefault(_hex, _name)       # "aqua" before "cyan", "gray" before "grey"


def spoken(name):
    """A CSS name as it reads: "dark olive green"."""
    return CSS_SPOKEN.get(name, name)


# The X11 color names, from the X server's list: the CSS names came from it, and it has more, such as
# "steel blue 3" and "gray 50". Read when first needed; a name that is also a CSS name keeps the CSS
# color (X11's "gray" is lighter).
X11_FILES = ("/usr/share/X11/rgb.txt",                    # Linux
             os.path.join(paths.SHARE, "X11", "rgb.txt"),  # the Mac app carries a copy of it,
             os.path.join(paths.SHARE, "..", "..", "mac", "rgb.txt"))     # which is here in the source
_X11 = None


def x11_names():
    """{"steelblue3": "#4f94cd", …}, or {} where there's no X11 list."""
    global _X11
    if _X11 is None:
        _X11 = {}
        _X11_SPOKEN.clear()
        lines = []
        for path in X11_FILES:
            try:
                with open(path, encoding="latin-1") as file:
                    lines = file.read().splitlines()
                break
            except OSError:
                continue
        for line in lines:
            parts = line.split()
            if len(parts) < 4 or line.startswith("!") or not all(p.isdigit() for p in parts[:3]):
                continue
            name = " ".join(parts[3:])
            key = name.replace(" ", "").lower()
            if key in CSS_NAMES or key.startswith("grey") or "grey" in key:
                continue
            _X11.setdefault(key, "#%02x%02x%02x" % tuple(min(255, int(p)) for p in parts[:3]))
            # "SteelBlue3" reads "steel blue 3", "gray50" "gray 50"
            words = name if " " in name else re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", name)
            if " " in name or key not in _X11_SPOKEN:
                _X11_SPOKEN[key] = words.lower()
    return _X11


_X11_SPOKEN = {}


def x11_spoken(key):
    x11_names()
    return _X11_SPOKEN.get(key, key)


def name_of(color):
    """The CSS name of a "#rrggbb" color, if it has one: "#ff7f50" is "coral"."""
    return _NAME_OF.get(color.lstrip("#").lower()[:6]) if len(color.lstrip("#")) == 6 else None


def hex_of(rgb, alpha=1.0):
    """"#RRGGBB", or "#RRGGBBAA" if the color isn't fully opaque."""
    text = "#%02X%02X%02X" % to_bytes(rgb)
    if alpha < 1.0:
        text += "%02X" % int(round(clamp(alpha, 0, 1) * 255))
    return text


# --- OKLCH (OKLab in polar form)

def srgb_to_linear(c):
    """One sRGB channel 0..1 → linear light."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c):
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1 / 2.4)) - 0.055 if c > 0 else 12.92 * c


def oklch_to_linear(l, c, h):
    """OKLCH → linear sRGB (r, g, b), each 0..1 when the color is on the screen (in gamut), else past it."""
    a = c * math.cos(math.radians(h))
    b = c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)


def in_gamut(l, c, h, slack=0.0005):
    """Whether the OKLCH color can be shown on an sRGB screen."""
    return all(-slack <= x <= 1 + slack for x in oklch_to_linear(l, c, h))


def max_chroma(l, h, steps=18):
    """The most chroma an sRGB screen can show at this lightness and hue (a binary search)."""
    if l <= 0 or l >= 1:
        return 0.0
    low, high = 0.0, CHROMA_MAX
    for _ in range(steps):
        mid = (low + high) / 2
        if in_gamut(l, mid, h):
            low = mid
        else:
            high = mid
    return low


def oklch_to_rgb(l, c, h):
    """OKLCH → sRGB floats 0..255. A color past the screen's limit loses chroma until it fits,
    keeping its lightness and hue (what the OKLCH area shows on the curve)."""
    # Just past the limit (a value rounded to 4 decimals, say) only clips its channels; further
    # past, the chroma is cut
    if not in_gamut(l, c, h, slack=0.01):
        c = min(c, max_chroma(l, h))
    return tuple(clamp(linear_to_srgb(clamp(x, 0.0, 1.0)), 0.0, 1.0) * 255 for x in oklch_to_linear(l, c, h))


def rgb_to_oklab(r, g, b):
    """sRGB 0..255 → OKLab (lightness 0..1, a, b): the distance between two colors in OKLab is about
    how different they look."""
    r, g, b = (srgb_to_linear(x / 255.0) for x in (r, g, b))
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def rgb_to_oklch(r, g, b):
    """sRGB 0..255 → (lightness 0..1, chroma, hue or None for a gray)."""
    lightness, a, b2 = rgb_to_oklab(r, g, b)
    chroma = math.hypot(a, b2)
    hue = math.degrees(math.atan2(b2, a)) % 360 if chroma > 2e-4 else None
    return (lightness, chroma, hue)


# --- contrast, as WCAG 2 measures it

AA, AAA, LARGE = 4.5, 7.0, 3.0      # enough for text (AA), for AAA, and for large text and icons (AA)


def luminance(rgb):
    """The relative luminance of an sRGB color 0..255: 0 for black, 1 for white."""
    r, g, b = (srgb_to_linear(clamp(x, 0, 255) / 255.0) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(rgb1, rgb2):
    """The contrast ratio of two colors, from 1 (the same) to 21 (black and white)."""
    a, b = luminance(rgb1), luminance(rgb2)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def over(rgb, alpha, background):
    """A see-through color as it shows on a background."""
    return tuple(alpha * c + (1 - alpha) * d for c, d in zip(rgb, background))


def ratio_text(ratio):
    """"7.2 : 1": two decimals at most, cut and not rounded, so 4.499 never shows as a pass of 4.5."""
    text = ("%.2f" % (math.floor(ratio * 100) / 100)).rstrip("0").rstrip(".")
    return "%s : 1" % text


# --- reading and writing values

_NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?"


def _numbers(body):
    """The parts of a CSS function's body: "255 132 103 / 50%" or "255, 132, 103, 0.5" →
    ([("255", ""), ...], alpha part or None)."""
    body = body.strip()
    alpha = None
    if "/" in body:
        body, alpha = body.split("/", 1)
    parts = [p for p in re.split(r"[\s,]+", body.strip()) if p]
    if alpha is None and len(parts) == 4:
        parts, alpha = parts[:3], parts[3]
    found = []
    for part in parts:
        m = re.fullmatch(rf"({_NUMBER})(%|deg)?", part, re.IGNORECASE)
        if not m:
            return None, None
        value = float(m.group(1))
        if not math.isfinite(value):        # 1e999: too big to be a color
            return None, None
        found.append((value, (m.group(2) or "").lower()))
    if alpha is not None:
        m = re.fullmatch(rf"\s*({_NUMBER})(%?)\s*", alpha)
        if not m:
            return None, None
        alpha = float(m.group(1)) / (100 if m.group(2) else 1)
        if not math.isfinite(alpha):
            return None, None
        alpha = clamp(alpha, 0.0, 1.0)
    return found, alpha


def parse(text):
    """A typed or pasted color → a dict with "rgb" (floats 0..255) and "alpha" (0..1), and for
    an oklch() value also "oklch" (l, c, h) as written, past the screen's limit or not.
    None if the text isn't a color. Reads #rgb, #rrggbb, #rrggbbaa (with or without #),
    rgb(), rgba(), hsl(), hsla(), oklch(), the CSS color names and the X11 ones (with or
    without spaces)."""
    t = text.strip().lower()
    if not t:
        return None
    m = re.fullmatch(r"#?([0-9a-f]{3}|[0-9a-f]{4}|[0-9a-f]{6}|[0-9a-f]{8})", t)
    if m:
        digits = m.group(1)
        if len(digits) in (3, 4):
            digits = "".join(ch * 2 for ch in digits)
        rgb = tuple(float(int(digits[i:i + 2], 16)) for i in (0, 2, 4))
        alpha = int(digits[6:8], 16) / 255.0 if len(digits) == 8 else 1.0
        return {"rgb": rgb, "alpha": alpha}
    squashed = re.sub(r"[\s_-]+", "", t)       # "dark olive green" is "darkolivegreen"
    if squashed in CSS_NAMES:
        return parse(CSS_NAMES[squashed])
    if squashed in x11_names():
        return parse(x11_names()[squashed])
    m = re.fullmatch(r"(rgba?|hsla?|oklch)\((.*)\)", t)
    if not m:
        return None
    kind, (values, alpha) = m.group(1), _numbers(m.group(2))
    if not values or len(values) != 3:
        return None
    alpha = 1.0 if alpha is None else alpha
    if kind.startswith("rgb"):
        rgb = tuple(clamp(v * 2.55 if unit == "%" else v, 0, 255) for v, unit in values)
        return {"rgb": rgb, "alpha": alpha}
    if kind.startswith("hsl"):
        (h, _u), (s, _u2), (l, _u3) = values
        return {"rgb": hsl_to_rgb(h % 360, clamp(s, 0, 100), clamp(l, 0, 100)), "alpha": alpha}
    (l, lu), (c, cu), (h, _hu) = values
    l = l / 100 if lu == "%" else l
    c = c / 100 * 0.4 if cu == "%" else c      # CSS: 100% chroma is 0.4
    l, c, h = clamp(l, 0.0, 1.0), clamp(c, 0.0, CHROMA_MAX), h % 360
    return {"rgb": oklch_to_rgb(l, c, h), "alpha": alpha, "oklch": (l, c, h)}


def _trim(x, places):
    """A number with up to this many decimals, without trailing zeros: 74.6, 0.156, 34."""
    text = f"{x:.{places}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


# Decimals to try for L (as a percentage), C and H, shortest first
_OKLCH_PLACES = sorted(((lp, cp, hp) for lp in (1, 2) for cp in (3, 4, 5) for hp in (0, 1, 2)), key=sum)


def _oklch_numbers(l, c, h, target):
    """"74.6% 0.156 34.4": the fewest decimals that still give exactly the same screen color (target, as
    bytes) when read back."""
    for lp, cp, hp in _OKLCH_PLACES:
        if to_bytes(oklch_to_rgb(round(l * 100, lp) / 100, round(c, cp), round(h, hp))) == target:
            break
    return f"{_trim(l * 100, lp)}% {_trim(c, cp)} {_trim(h, hp)}"


def format_value(fmt, rgb, alpha=1.0, oklch=None, hue=None):
    """The color as the value box shows it and Copy copies it, in CSS syntax: hex, rgb(), hsl()
    or oklch(). For oklch(), the requested (l, c, h) if given, so a chroma past the screen's limit
    is kept as asked; hue is the hue to use for a gray."""
    tail = f" / {_trim(alpha * 100, 1)}%" if alpha < 1.0 else ""
    if fmt == "rgb":
        return "rgb(%d %d %d%s)" % (to_bytes(rgb) + (tail,))
    if fmt == "hsl":
        h, s, l = rgb_to_hsl(*to_bytes(rgb))
        h = hue if h is None else h
        return f"hsl({_trim(h or 0, 1)} {_trim(s, 1)}% {_trim(l, 1)}%{tail})"
    if fmt == "oklch":
        if oklch is None:
            l, c, h = rgb_to_oklch(*to_bytes(rgb))
            h = hue if h is None else h
        else:
            l, c, h = oklch
        return f"oklch({_oklch_numbers(l, c, h or 0, to_bytes(rgb))}{tail})"
    return hex_of(rgb, alpha)


class ColorState:
    """The color being picked, shared by the window's parts: the color areas, the sliders, the
    swatches and the value box. Each part calls a set_…() method, and every listener hears about
    the change (with the part that made it, so that part need not redraw itself from rounding).

    HSV is kept as floats, so a hue survives a trip through gray and back. An OKLCH color chosen in
    the OKLCH area or sliders is kept as asked (self.oklch_asked): its chroma may be past the
    screen's limit, and changing its lightness or hue then finds the stronger color again."""

    def __init__(self, rgb=(255, 132, 103), alpha=1.0):
        self.h, self.s, self.v = 0.0, 0.0, 0.0
        self.alpha = alpha
        self.oklch_asked = None
        self.oklch_hue = 0.0        # the OKLCH hue to show for a gray
        self.listeners = []
        self.set_rgb(rgb, notify=False)

    def connect(self, listener):
        """listener(source) is called after each change; source is whoever made it, or None."""
        self.listeners.append(listener)

    def notify(self, source=None):
        for listener in list(self.listeners):
            listener(source)

    @property
    def rgb(self):
        return hsv_to_rgb(self.h, self.s, self.v)

    @property
    def rgb_bytes(self):
        return to_bytes(self.rgb)

    @property
    def hex(self):
        return hex_of(self.rgb)

    @property
    def hsl(self):
        h, s, l = rgb_to_hsl(*self.rgb)
        return (self.h if h is None or s < 1e-6 else h, s, l)

    @property
    def oklch(self):
        """(l, c, h) as asked if the color was chosen in OKLCH, else from the RGB color."""
        if self.oklch_asked is not None:
            return self.oklch_asked
        l, c, h = rgb_to_oklch(*self.rgb)
        return (l, c, self.oklch_hue if h is None else h)

    @property
    def oklch_shown(self):
        """(l, c, h) of the color as the screen shows it: the chroma cut to the screen's limit."""
        l, c, h = self.oklch
        return (l, min(c, max_chroma(l, h)) if not in_gamut(l, c, h) else c, h)

    @property
    def out_of_gamut(self):
        """Whether the OKLCH color asked for is past what the screen can show."""
        if self.oklch_asked is None:
            return False
        l, c, h = self.oklch_asked
        return not in_gamut(l, c, h, slack=0.002)

    def set_hsv(self, h, s, v, source=None, notify=True):
        self.h = clamp(h, 0.0, 360.0) % 360.0
        self.s = clamp(s, 0.0, 100.0)
        self.v = clamp(v, 0.0, 100.0)
        self.oklch_asked = None
        if notify:
            self.notify(source)

    def set_rgb(self, rgb, source=None, notify=True):
        h, s, v = rgb_to_hsv(*(clamp(c, 0, 255) for c in rgb))
        self.set_hsv(self.h if h is None else h, s, v, source, notify=False)
        _l, _c, okh = rgb_to_oklch(*self.rgb)
        if okh is not None:
            self.oklch_hue = okh
        if notify:
            self.notify(source)

    def set_hsl(self, h, s, l, source=None):
        r, g, b = hsl_to_rgb(h, clamp(s, 0, 100), clamp(l, 0, 100))
        _h, sv, v = rgb_to_hsv(r, g, b)
        self.set_hsv(h, sv, v, source)

    def set_oklch(self, l, c, h, source=None):
        l, c, h = clamp(l, 0.0, 1.0), clamp(c, 0.0, CHROMA_MAX), h % 360.0
        rgb = oklch_to_rgb(l, c, h)
        hh, s, v = rgb_to_hsv(*rgb)
        self.h, self.s, self.v = (self.h if hh is None else hh), s, v
        self.oklch_asked = (l, c, h)
        self.oklch_hue = h
        self.notify(source)

    def set_alpha(self, alpha, source=None):
        self.alpha = clamp(alpha, 0.0, 1.0)
        self.notify(source)

    def set_parsed(self, parsed, source=None):
        """A value from parse(): RGB and alpha, kept in OKLCH if it was written as oklch()."""
        self.alpha = parsed["alpha"]
        if "oklch" in parsed:
            self.set_oklch(*parsed["oklch"], source=source)
        else:
            self.set_rgb(parsed["rgb"], source=source)

    def value(self, fmt):
        """The color as text in a format (see FORMATS)."""
        return format_value(fmt, self.rgb, self.alpha, self.oklch if fmt == "oklch" else None, self.h)
