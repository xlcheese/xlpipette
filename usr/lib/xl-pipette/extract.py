# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
"""Finding a palette in a picture: an image file, or a box drawn on the screen.

Two ways, for two kinds of picture:

swatches(): a palette shown as blocks of flat color, on a web page or in an image of one. Each color
that fills a block of its own is kept exactly, and they come in reading order: left to right, then top
to bottom. The background (the color around the edge of the picture) is left out, and so are text and
the soft edges between colors, which fill no block.

main_colors(): a photo or a painting, where no two pixels are quite the same. The pixels are grouped
by how alike they look (k-means, in OKLab), and each group gives a color: the most common colors, or,
with vivid, the most colorful ones, as a few bright spots count for more. They come sorted by hue.

A picture is given as its pixels: (data, width, height, rowstride, channels), as a GdkPixbuf has them.
Everything runs on the local machine: no picture goes anywhere."""

import copy
import math
import random

import colors

MOST = 36                   # the most colors either way gives
SWATCH_SAMPLES = 300_000    # pixels looked at, at most, for swatches: a big picture is sampled evenly
BLOCK_FILL = 0.35           # a swatch fills at least this much of the box around it (text fills far less)
BLOCK_SHARE = 0.002         # and at least this much of the picture
SAME = 0.02                 # colors nearer than this (OKLab) are one color: a picture's slight noise
REFILLS = 5                 # main colors: at most this many more tries for enough colors far enough apart
BACKGROUND_EDGE = 0.4       # a color on this much of the edge is the background


class Picture:
    def __init__(self, data, width, height, rowstride, channels):
        self.data, self.width, self.height = data, width, height
        self.rowstride, self.channels = rowstride, channels
        self.cache = {}     # the work that doesn't change with the options: done once a picture

    @classmethod
    def from_pixbuf(cls, pixbuf):
        return cls(pixbuf.get_pixels(), pixbuf.get_width(), pixbuf.get_height(), pixbuf.get_rowstride(),
                   pixbuf.get_n_channels())

    def step_for(self, most):
        """Every step-th pixel, across and down, to look at no more than about `most` of them."""
        return max(1, math.ceil(math.sqrt(self.width * self.height / most)))

    def rows(self, step):
        """(y, [(x, (r, g, b)), …]) for every step-th row and column."""
        data, channels = self.data, self.channels
        stride = step * channels
        xs = range(0, self.width, step)
        for y in range(0, self.height, step):
            start = y * self.rowstride
            row = data[start:start + self.width * channels]
            yield y, zip(xs, zip(row[0::stride], row[1::stride], row[2::stride]))


def to_hex(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c)) for c in rgb)


def _lab(rgb):
    return colors.rgb_to_oklab(*rgb)


# --- swatches: flat blocks of color, in reading order

class _Block:
    """Where one exact color is in the picture."""

    def __init__(self, x, y):
        self.count = 0
        self.left = self.right = x
        self.top = self.bottom = y
        self.sum_x = self.sum_y = 0
        self.edge = 0           # its pixels on the picture's edge

    def add(self, x, y, on_edge):
        self.count += 1
        self.sum_x += x
        self.sum_y += y
        self.edge += on_edge
        if x < self.left:
            self.left = x
        elif x > self.right:
            self.right = x
        if y > self.bottom:
            self.bottom = y

    def merge(self, other):
        """Counts a nearly-same color's pixels as this one's. Where they are doesn't change this block:
        a few of them far away (a soft edge elsewhere) mustn't stretch it."""
        self.count += other.count
        self.edge += other.edge

    def center(self):
        return self.sum_x / self.count, self.sum_y / self.count

    def fill(self, step):
        """How much of the box around it the color fills."""
        area = (self.right - self.left + step) * (self.bottom - self.top + step)
        return self.count * step * step / max(1, area)


def swatches(picture, most=MOST, background=False, same=SAME, apart=0.0):
    """The flat colors of a picture, as "#rrggbb", in reading order; the background too if asked.
    same: pixels nearer than this (in OKLab) are one color, a picture's slight noise. apart: no two
    swatches are nearer than this; of two that are, the bigger stays."""
    step, kept, total, edge_total = _blocks(picture, same)
    found = []
    for rgb, lab, block in sorted(kept, key=lambda item: -item[2].count):
        if block.count / total < BLOCK_SHARE or block.fill(step) < BLOCK_FILL:
            continue
        if not background and edge_total and block.edge / edge_total > BACKGROUND_EDGE:
            continue
        if apart and any(math.dist(lab, other_lab) < apart for _rgb, other_lab, _block in found):
            continue
        found.append((rgb, lab, block))
    found = [(rgb, block) for rgb, _lab_, block in found[:most]]
    return [to_hex(rgb) for rgb, _block in reading_order(found)]


def _blocks(picture, same):
    """Each color of the picture with where it is, alike colors as one: (step, [(rgb, lab, _Block)],
    pixels looked at, of them on the edge). The pixels are read once a picture, and merged once for
    each threshold."""
    if "scan" not in picture.cache:
        picture.cache["scan"] = _scan(picture)
    step, blocks, edge_total = picture.cache["scan"]
    if ("merged", same) in picture.cache:
        return picture.cache[("merged", same)]
    total = sum(block.count for block in blocks.values()) or 1
    # one color for each set of nearly the same: the most common of them stands for the rest
    kept = []
    for rgb, block in sorted(blocks.items(), key=lambda item: -item[1].count):
        if block.count < 3:
            break
        lab = _lab(rgb)
        for other in kept:
            if math.dist(lab, other[1]) < same:
                other[2].merge(block)
                break
        else:
            kept.append((rgb, lab, copy.copy(block)))     # a copy: merging adds to it
    picture.cache[("merged", same)] = found = (step, kept, total, edge_total)
    return found


def _scan(picture):
    """Each exact color of the picture, and where it is: (step, {rgb: _Block}, pixels on the edge)."""
    step = picture.step_for(SWATCH_SAMPLES)
    blocks = {}
    last_x = (picture.width - 1) // step * step
    last_y = (picture.height - 1) // step * step
    edge_total = 0
    for y, pixels in picture.rows(step):
        edge_row = y in (0, last_y)
        for x, rgb in pixels:
            on_edge = edge_row or x in (0, last_x)
            edge_total += on_edge
            block = blocks.get(rgb)
            if block is None:
                block = blocks[rgb] = _Block(x, y)
            block.add(x, y, on_edge)
    return step, blocks, edge_total


def reading_order(found):
    """Left to right, then top to bottom: blocks whose middles are within half a block's height of each
    other are on one line."""
    lines = []
    for item in sorted(found, key=lambda item: item[1].center()[1]):
        _x, y = item[1].center()
        height = item[1].bottom - item[1].top + 1
        if lines and abs(y - lines[-1][0]) <= max(height, lines[-1][1]) / 2:
            lines[-1][2].append(item)
        else:
            lines.append([y, height, [item]])
    return [item for _y, _h, line in lines for item in sorted(line, key=lambda item: item[1].center()[0])]


def coverage(picture, found):
    """How much of the picture the found colors fill (exactly, or nearly): near 1 for an image of a
    palette, low for a photo."""
    step = picture.step_for(40_000)
    wanted = [_lab(colors.parse(c)["rgb"]) for c in found]
    exact = {colors.parse(c)["rgb"] for c in found}
    hit = seen = 0
    near = {}
    for _y, pixels in picture.rows(step):
        for _x, rgb in pixels:
            seen += 1
            if rgb in exact:
                hit += 1
                continue
            if rgb not in near:
                lab = _lab(rgb)
                near[rgb] = any(math.dist(lab, w) < SAME for w in wanted)
            hit += near[rgb]
    return hit / max(1, seen)


# --- main colors: k-means in OKLab

def main_colors(picture, count, vivid=False, seed=1, apart=SAME):
    """count colors that stand for a picture, as "#rrggbb", sorted by hue (grays last). No two are
    nearer than apart (in OKLab): when some are, the nearer ones are dropped and the picture grouped
    again into more groups, until there are count colors that far apart, or no more to be had."""
    count = max(1, min(MOST, count))
    if "bins" not in picture.cache:
        picture.cache["bins"] = _bins(picture)
    points = []
    for n, r, g, b in picture.cache["bins"]:
        rgb = (r / n, g / n, b / n)
        lab = _lab(rgb)
        weight = n
        if vivid:
            chroma = math.hypot(lab[1], lab[2])
            weight = n * (0.02 + chroma) ** 2      # a colorful bin counts for much more than a dull one
        points.append((lab, weight, n, rgb))
    if not points:
        return []
    groups = count
    kept = []
    for _try in range(REFILLS + 1):
        kept = []
        # the biggest groups first: of two alike colors, the one that stands for more of the picture stays
        for lab, weight, code in sorted(_kmeans(points, min(groups, len(points)), seed), key=lambda c: -c[1]):
            if all(code != other[2] and math.dist(lab, other[0]) >= apart for other in kept):
                kept.append((lab, weight, code))
        if len(kept) >= count or groups >= len(points):
            break
        groups += count - len(kept)
    import palettes
    return sorted([code for _lab_, _weight, code in kept[:count]], key=palettes.SORT_KEYS["hue"])


def _kmeans(points, count, seed):
    """k-means in OKLab: [(lab, weight, "#rrggbb")] for each group, its color the average of its pixels,
    weighted the same way the groups were found."""
    centers = _seeds(points, count, random.Random(seed))
    groups = []
    for _round in range(14):
        groups = [[] for _c in centers]
        numbered = list(enumerate(centers))
        for point in points:
            l, a, b = point[0]
            best, nearest = 0, math.inf
            for i, (cl, ca, cb) in numbered:     # written out: this loop is most of the time taken
                d = (l - cl) * (l - cl) + (a - ca) * (a - ca) + (b - cb) * (b - cb)
                if d < nearest:
                    best, nearest = i, d
            groups[best].append(point)
        moved = []
        for center, group in zip(centers, groups):
            total = sum(p[1] for p in group)
            if total <= 0:
                moved.append(center)
                continue
            moved.append(tuple(sum(p[0][k] * p[1] for p in group) / total for k in range(3)))
        if all(_distance2(a, b) < 1e-8 for a, b in zip(moved, centers)):
            break
        centers = moved
    found = []
    for group in groups:
        if group:
            total = sum(p[1] for p in group)
            rgb = tuple(sum(p[3][k] * p[1] for p in group) / total for k in range(3))
            found.append((_lab(rgb), total, to_hex(rgb)))
    return found


def _bins(picture):
    """Alike pixels share a bin (16 levels a channel); each bin keeps the true average of its pixels:
    [(pixels, red total, green total, blue total)]."""
    bins = {}
    for _y, pixels in picture.rows(picture.step_for(120_000)):
        for _x, (r, g, b) in pixels:
            key = (r >> 4, g >> 4, b >> 4)
            found = bins.get(key)
            if found is None:
                bins[key] = [1, r, g, b]
            else:
                found[0] += 1
                found[1] += r
                found[2] += g
                found[3] += b
    return list(bins.values())


def _distance2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _seeds(points, count, rng):
    """k-means++: the first center by weight, each next one far from those chosen, so small but
    distinct colors get a center of their own."""
    centers = [rng.choices(points, weights=[p[1] for p in points])[0][0]]
    nearest = [_distance2(p[0], centers[0]) for p in points]
    while len(centers) < count:
        weights = [d * p[1] for d, p in zip(nearest, points)]
        if sum(weights) <= 0:
            break
        center = rng.choices(points, weights=weights)[0][0]
        centers.append(center)
        nearest = [min(d, _distance2(p[0], center)) for d, p in zip(nearest, points)]
    return centers
