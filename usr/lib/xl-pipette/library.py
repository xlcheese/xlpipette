# xl-Pipette: a color picker for Linux Mint, Cinnamon, MATE and XFCE.
# Copyright (C) 2026 Wesley Hayslip
#
# This program is free software: you can redistribute it and/or modify it under the
# terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.
# It is distributed WITHOUT ANY WARRANTY; see <https://www.gnu.org/licenses/>.
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The ColorBrewer schemes are by Cynthia Brewer, Mark Harrower and The Pennsylvania State
# University (colorbrewer2.org), under the Apache License, Version 2.0; see debian/copyright.
# Viridis, Magma, Inferno and Plasma are by Stéfan van der Walt and Nathaniel Smith (CC0).
# The Mint-Y and Mint-X accents are Linux Mint's (github.com/linuxmint/mint-themes, GPL-3+).
# Okabe-Ito: Masataka Okabe and Kei Ito, "Color Universal Design" (2002).
# This file was made by a script from those sources; the Kitchen palettes are xl-Pipette's own.
"""The built-in palettes, in collections. Each palette: (key, name, colors). The keys are kept in
settings, so they never change. Names marked N_() are translated; ColorBrewer's are its own names."""

from i18n import N_

KITCHEN = [
    ("summer-rain", N_("Summer Rain"), [
        "#3e5c76", "#5e81ac", "#88a9c3", "#b8d0e0", "#e3ecf2", "#7a9e7e", "#c9d6a3", "#f2d492",
        "#d98e73",
    ]),
    ("cheese-board", N_("Cheese Board"), [
        "#fff4cc", "#fbd872", "#f2b134", "#e08a1e", "#b8621b", "#7a3e12", "#4a2c17",
    ]),
    ("mint-morning", N_("Mint Morning"), [
        "#e8f5e9", "#b9e4c9", "#7fc8a9", "#3fa796", "#2a7f75", "#1b4d4a",
    ]),
    ("night-shift", N_("Night Shift"), [
        "#0b1320", "#1c2b3a", "#2e4a62", "#4f7cac", "#c0d6df", "#f2e8cf",
    ]),
    ("desert-road", N_("Desert Road"), [
        "#f4e1c1", "#e2b07e", "#c97b4a", "#9c4f2e", "#5e3023", "#b9a58a",
    ]),
    ("berry-jam", N_("Berry Jam"), [
        "#3b0a2a", "#6d1a4b", "#a8326e", "#d9628f", "#f3a9c0", "#fbe3ea",
    ]),
    ("lemon-tart", N_("Lemon Tart"), [
        "#fff9db", "#ffe066", "#f2c230", "#d99a00", "#8a5a00", "#3d2b1f",
    ]),
    ("espresso", N_("Espresso"), [
        "#1b0f0a", "#3c2415", "#6b4226", "#a47148", "#d9b48f", "#f5e6d3",
    ]),
    ("matcha-latte", N_("Matcha Latte"), [
        "#f4f1e1", "#d8e2b0", "#a9c47f", "#6f8f3a", "#43592a", "#2a3320",
    ]),
    ("tomato-garden", N_("Tomato Garden"), [
        "#fff4e6", "#ffb4a2", "#e5383b", "#a4161a", "#90a955", "#4f772d",
    ]),
    ("blueberry-muffin", N_("Blueberry Muffin"), [
        "#f6efe6", "#e2c9a6", "#b08968", "#4a4e8c", "#2e3168", "#1b1d3a",
    ]),
    ("peach-cobbler", N_("Peach Cobbler"), [
        "#fff1e6", "#ffd7ba", "#fec89a", "#f4a261", "#c8553d", "#6b3e26",
    ]),
    ("plum-wine", N_("Plum Wine"), [
        "#f2e9f1", "#d4b2d8", "#a26ea8", "#6b3074", "#3f1446", "#c9a227",
    ]),
    ("sea-salt", N_("Sea Salt"), [
        "#f8fbfc", "#dbeef2", "#a7d3dc", "#5aa9b8", "#2a6f7f", "#123c48",
    ]),
    ("campfire", N_("Campfire"), [
        "#1d1a1a", "#4a2c2a", "#9b2915", "#e9a03b", "#f4d35e", "#fff3d6",
    ]),
    ("ice-cream-shop", N_("Ice Cream Shop"), [
        "#ffd6e0", "#ffefb5", "#c1f0dc", "#bde0fe", "#e2c6ff", "#fff8f0",
    ]),
    ("autumn-harvest", N_("Autumn Harvest"), [
        "#5c2a0e", "#9c4a1a", "#d97b29", "#e8b04a", "#6b7f3a", "#3b4a24",
    ]),
    ("spring-picnic", N_("Spring Picnic"), [
        "#f7f7e8", "#c7e9b0", "#8fd694", "#ffd166", "#ef8a62", "#5e8b7e",
    ]),
    ("midnight-snack", N_("Midnight Snack"), [
        "#0f1020", "#23264a", "#3d4a8a", "#7b6cd9", "#f2c14e", "#f4f1de",
    ]),
    ("cotton-candy", N_("Cotton Candy"), [
        "#ffe3f1", "#ffc4e1", "#f79acb", "#a5d8ff", "#74c0fc", "#f8f9fa",
    ]),
    ("chili-pepper", N_("Chili Pepper"), [
        "#2b0f0e", "#6a040f", "#9d0208", "#d00000", "#dc2f02", "#f48c06",
    ]),
    ("herb-garden", N_("Herb Garden"), [
        "#e9f5db", "#cfe1b9", "#b5c99a", "#87986a", "#718355", "#3a4a2a",
    ]),
    ("butter-and-toast", N_("Butter and Toast"), [
        "#fffbe6", "#fff0a8", "#f5d77a", "#d9a441", "#a66b2e", "#5b3a1e",
    ]),
    ("ocean-floor", N_("Ocean Floor"), [
        "#04151f", "#0b3c49", "#126e82", "#51c4d3", "#b8e3e9", "#f2c57c",
    ]),
    ("raspberry-lemonade", N_("Raspberry Lemonade"), [
        "#fff5f7", "#ffccd5", "#ff8fa3", "#e63e6d", "#ffe066", "#2d6a4f",
    ]),
    ("gingerbread", N_("Gingerbread"), [
        "#3e2215", "#7b4b2a", "#b07d4f", "#e8c39e", "#f6e9dc", "#c1121f",
    ]),
    ("lavender-fields", N_("Lavender Fields"), [
        "#f5f0ff", "#dcd0ff", "#b8a1e8", "#8a6bc1", "#5b4a8b", "#9bb27c",
    ]),
    ("retro-diner", N_("Retro Diner"), [
        "#f1e3d3", "#e94f37", "#f6c90e", "#3f88c5", "#44bba4", "#393e41",
    ]),
]

LINUX_MINT = [
    ("mint-y", N_("Mint-Y Accents"), [
        "#35a854", "#1f9ede", "#0c75de", "#70737a", "#ff7139", "#e54980", "#8c5dd9", "#e82127",
        "#c5a07c", "#199ca8",
    ]),
    ("mint-x", N_("Mint-X Accents"), [
        "#9ab87c", "#6cabcd", "#5b73c4", "#aa876a", "#9d9d9d", "#db9d61", "#c76199", "#8c6ec9",
        "#c15b58", "#c8ac69", "#5aaa9a",
    ]),
]

CHARTS = [
    ("okabe-ito", "Okabe–Ito", [
        "#e69f00", "#56b4e9", "#009e73", "#f0e442", "#0072b2", "#d55e00", "#cc79a7", "#000000",
    ]),
    ("viridis", "Viridis", [
        "#440154", "#482173", "#433e85", "#38588c", "#2d708e", "#25858e", "#1e9b8a", "#2ab07f",
        "#52c569", "#86d549", "#c2df23", "#fde725",
    ]),
    ("magma", "Magma", [
        "#000004", "#120d31", "#331067", "#59157e", "#7e2482", "#a3307e", "#c83e73", "#e95462",
        "#fa7d5e", "#fea973", "#fed395", "#fcfdbf",
    ]),
    ("inferno", "Inferno", [
        "#000004", "#140b34", "#390963", "#5f136e", "#85216b", "#a92e5e", "#cb4149", "#e65d2f",
        "#f78410", "#fcae12", "#f5db4c", "#fcffa4",
    ]),
    ("plasma", "Plasma", [
        "#0d0887", "#3e049c", "#6300a7", "#8606a6", "#a62098", "#c03a83", "#d5546e", "#e76f5a",
        "#f68d45", "#fdae32", "#fcd225", "#f0f921",
    ]),
]

COLORBREWER = [
    ("brewer-set1", "Set1", [
        "#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00", "#ffff33", "#a65628", "#f781bf",
        "#999999",
    ]),
    ("brewer-set2", "Set2", [
        "#66c2a5", "#fc8d62", "#8da0cb", "#e78ac3", "#a6d854", "#ffd92f", "#e5c494", "#b3b3b3",
    ]),
    ("brewer-set3", "Set3", [
        "#8dd3c7", "#ffffb3", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5",
        "#d9d9d9", "#bc80bd", "#ccebc5", "#ffed6f",
    ]),
    ("brewer-pastel1", "Pastel1", [
        "#fbb4ae", "#b3cde3", "#ccebc5", "#decbe4", "#fed9a6", "#ffffcc", "#e5d8bd", "#fddaec",
        "#f2f2f2",
    ]),
    ("brewer-pastel2", "Pastel2", [
        "#b3e2cd", "#fdcdac", "#cbd5e8", "#f4cae4", "#e6f5c9", "#fff2ae", "#f1e2cc", "#cccccc",
    ]),
    ("brewer-dark2", "Dark2", [
        "#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#666666",
    ]),
    ("brewer-accent", "Accent", [
        "#7fc97f", "#beaed4", "#fdc086", "#ffff99", "#386cb0", "#f0027f", "#bf5b17", "#666666",
    ]),
    ("brewer-paired", "Paired", [
        "#a6cee3", "#1f78b4", "#b2df8a", "#33a02c", "#fb9a99", "#e31a1c", "#fdbf6f", "#ff7f00",
        "#cab2d6", "#6a3d9a", "#ffff99", "#b15928",
    ]),
    ("brewer-spectral", "Spectral", [
        "#9e0142", "#d53e4f", "#f46d43", "#fdae61", "#fee08b", "#ffffbf", "#e6f598", "#abdda4",
        "#66c2a5", "#3288bd", "#5e4fa2",
    ]),
    ("brewer-rdylbu", "RdYlBu", [
        "#a50026", "#d73027", "#f46d43", "#fdae61", "#fee090", "#ffffbf", "#e0f3f8", "#abd9e9",
        "#74add1", "#4575b4", "#313695",
    ]),
    ("brewer-rdylgn", "RdYlGn", [
        "#a50026", "#d73027", "#f46d43", "#fdae61", "#fee08b", "#ffffbf", "#d9ef8b", "#a6d96a",
        "#66bd63", "#1a9850", "#006837",
    ]),
    ("brewer-rdbu", "RdBu", [
        "#67001f", "#b2182b", "#d6604d", "#f4a582", "#fddbc7", "#f7f7f7", "#d1e5f0", "#92c5de",
        "#4393c3", "#2166ac", "#053061",
    ]),
    ("brewer-rdgy", "RdGy", [
        "#67001f", "#b2182b", "#d6604d", "#f4a582", "#fddbc7", "#ffffff", "#e0e0e0", "#bababa",
        "#878787", "#4d4d4d", "#1a1a1a",
    ]),
    ("brewer-piyg", "PiYG", [
        "#8e0152", "#c51b7d", "#de77ae", "#f1b6da", "#fde0ef", "#f7f7f7", "#e6f5d0", "#b8e186",
        "#7fbc41", "#4d9221", "#276419",
    ]),
    ("brewer-prgn", "PRGn", [
        "#40004b", "#762a83", "#9970ab", "#c2a5cf", "#e7d4e8", "#f7f7f7", "#d9f0d3", "#a6dba0",
        "#5aae61", "#1b7837", "#00441b",
    ]),
    ("brewer-brbg", "BrBG", [
        "#543005", "#8c510a", "#bf812d", "#dfc27d", "#f6e8c3", "#f5f5f5", "#c7eae5", "#80cdc1",
        "#35978f", "#01665e", "#003c30",
    ]),
    ("brewer-puor", "PuOr", [
        "#2d004b", "#542788", "#8073ac", "#b2abd2", "#d8daeb", "#f7f7f7", "#fee0b6", "#fdb863",
        "#e08214", "#b35806", "#7f3b08",
    ]),
    ("brewer-blues", "Blues", [
        "#f7fbff", "#deebf7", "#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c",
        "#08306b",
    ]),
    ("brewer-greens", "Greens", [
        "#f7fcf5", "#e5f5e0", "#c7e9c0", "#a1d99b", "#74c476", "#41ab5d", "#238b45", "#006d2c",
        "#00441b",
    ]),
    ("brewer-greys", "Greys", [
        "#ffffff", "#f0f0f0", "#d9d9d9", "#bdbdbd", "#969696", "#737373", "#525252", "#252525",
        "#000000",
    ]),
    ("brewer-oranges", "Oranges", [
        "#fff5eb", "#fee6ce", "#fdd0a2", "#fdae6b", "#fd8d3c", "#f16913", "#d94801", "#a63603",
        "#7f2704",
    ]),
    ("brewer-purples", "Purples", [
        "#fcfbfd", "#efedf5", "#dadaeb", "#bcbddc", "#9e9ac8", "#807dba", "#6a51a3", "#54278f",
        "#3f007d",
    ]),
    ("brewer-reds", "Reds", [
        "#fff5f0", "#fee0d2", "#fcbba1", "#fc9272", "#fb6a4a", "#ef3b2c", "#cb181d", "#a50f15",
        "#67000d",
    ]),
    ("brewer-bugn", "BuGn", [
        "#f7fcfd", "#e5f5f9", "#ccece6", "#99d8c9", "#66c2a4", "#41ae76", "#238b45", "#006d2c",
        "#00441b",
    ]),
    ("brewer-bupu", "BuPu", [
        "#f7fcfd", "#e0ecf4", "#bfd3e6", "#9ebcda", "#8c96c6", "#8c6bb1", "#88419d", "#810f7c",
        "#4d004b",
    ]),
    ("brewer-gnbu", "GnBu", [
        "#f7fcf0", "#e0f3db", "#ccebc5", "#a8ddb5", "#7bccc4", "#4eb3d3", "#2b8cbe", "#0868ac",
        "#084081",
    ]),
    ("brewer-orrd", "OrRd", [
        "#fff7ec", "#fee8c8", "#fdd49e", "#fdbb84", "#fc8d59", "#ef6548", "#d7301f", "#b30000",
        "#7f0000",
    ]),
    ("brewer-pubu", "PuBu", [
        "#fff7fb", "#ece7f2", "#d0d1e6", "#a6bddb", "#74a9cf", "#3690c0", "#0570b0", "#045a8d",
        "#023858",
    ]),
    ("brewer-pubugn", "PuBuGn", [
        "#fff7fb", "#ece2f0", "#d0d1e6", "#a6bddb", "#67a9cf", "#3690c0", "#02818a", "#016c59",
        "#014636",
    ]),
    ("brewer-purd", "PuRd", [
        "#f7f4f9", "#e7e1ef", "#d4b9da", "#c994c7", "#df65b0", "#e7298a", "#ce1256", "#980043",
        "#67001f",
    ]),
    ("brewer-rdpu", "RdPu", [
        "#fff7f3", "#fde0dd", "#fcc5c0", "#fa9fb5", "#f768a1", "#dd3497", "#ae017e", "#7a0177",
        "#49006a",
    ]),
    ("brewer-ylgn", "YlGn", [
        "#ffffe5", "#f7fcb9", "#d9f0a3", "#addd8e", "#78c679", "#41ab5d", "#238443", "#006837",
        "#004529",
    ]),
    ("brewer-ylgnbu", "YlGnBu", [
        "#ffffd9", "#edf8b1", "#c7e9b4", "#7fcdbb", "#41b6c4", "#1d91c0", "#225ea8", "#253494",
        "#081d58",
    ]),
    ("brewer-ylorbr", "YlOrBr", [
        "#ffffe5", "#fff7bc", "#fee391", "#fec44f", "#fe9929", "#ec7014", "#cc4c02", "#993404",
        "#662506",
    ]),
    ("brewer-ylorrd", "YlOrRd", [
        "#ffffcc", "#ffeda0", "#fed976", "#feb24c", "#fd8d3c", "#fc4e2a", "#e31a1c", "#bd0026",
        "#800026",
    ]),
]
