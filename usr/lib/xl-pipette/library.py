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
# The 15 colorblind-friendly colors: the Jackson Lab, University of Wisconsin (via Robert-96, MIT).
# Retro & Web: github.com/Robert-96/gimp-color-palettes (MIT License).
# Gruvbox: by morhetz, github.com/morhetz/gruvbox (MIT License).
# Material: Google's Material Design 3 reference palettes, from github.com/material-components/material-web
# (tokens/versions/latest/sass/_md-ref-palette.scss), under the Apache License, Version 2.0.
# This file was made by a script from those sources; the Kitchen palettes are xl-Pipette's own.
"""The built-in palettes, in collections. Each palette: (key, name, colors). The keys are kept in
settings, so they never change. Names marked N_() are translated. ColorBrewer's short names are
written out (RdYlBu is "Red Yellow Blue"); the short name is still in each key."""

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
    ("color-blind-15", N_("15 Colorblind-Friendly Colors"), [
        "#000000", "#004949", "#009292", "#ff6db6", "#ffb6db", "#490092", "#006ddb", "#b66dff",
        "#6db6ff", "#b6dbff", "#920000", "#924900", "#db6d00", "#24ff24", "#ffff6d",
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
    ("brewer-set1", N_("Set 1"), [
        "#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00", "#ffff33", "#a65628", "#f781bf",
        "#999999",
    ]),
    ("brewer-set2", N_("Set 2"), [
        "#66c2a5", "#fc8d62", "#8da0cb", "#e78ac3", "#a6d854", "#ffd92f", "#e5c494", "#b3b3b3",
    ]),
    ("brewer-set3", N_("Set 3"), [
        "#8dd3c7", "#ffffb3", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5",
        "#d9d9d9", "#bc80bd", "#ccebc5", "#ffed6f",
    ]),
    ("brewer-pastel1", N_("Pastel 1"), [
        "#fbb4ae", "#b3cde3", "#ccebc5", "#decbe4", "#fed9a6", "#ffffcc", "#e5d8bd", "#fddaec",
        "#f2f2f2",
    ]),
    ("brewer-pastel2", N_("Pastel 2"), [
        "#b3e2cd", "#fdcdac", "#cbd5e8", "#f4cae4", "#e6f5c9", "#fff2ae", "#f1e2cc", "#cccccc",
    ]),
    ("brewer-dark2", N_("Dark 2"), [
        "#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#666666",
    ]),
    ("brewer-accent", N_("Accent"), [
        "#7fc97f", "#beaed4", "#fdc086", "#ffff99", "#386cb0", "#f0027f", "#bf5b17", "#666666",
    ]),
    ("brewer-paired", N_("Paired"), [
        "#a6cee3", "#1f78b4", "#b2df8a", "#33a02c", "#fb9a99", "#e31a1c", "#fdbf6f", "#ff7f00",
        "#cab2d6", "#6a3d9a", "#ffff99", "#b15928",
    ]),
    ("brewer-spectral", N_("Spectral"), [
        "#9e0142", "#d53e4f", "#f46d43", "#fdae61", "#fee08b", "#ffffbf", "#e6f598", "#abdda4",
        "#66c2a5", "#3288bd", "#5e4fa2",
    ]),
    ("brewer-rdylbu", N_("Red Yellow Blue"), [
        "#a50026", "#d73027", "#f46d43", "#fdae61", "#fee090", "#ffffbf", "#e0f3f8", "#abd9e9",
        "#74add1", "#4575b4", "#313695",
    ]),
    ("brewer-rdylgn", N_("Red Yellow Green"), [
        "#a50026", "#d73027", "#f46d43", "#fdae61", "#fee08b", "#ffffbf", "#d9ef8b", "#a6d96a",
        "#66bd63", "#1a9850", "#006837",
    ]),
    ("brewer-rdbu", N_("Red Blue"), [
        "#67001f", "#b2182b", "#d6604d", "#f4a582", "#fddbc7", "#f7f7f7", "#d1e5f0", "#92c5de",
        "#4393c3", "#2166ac", "#053061",
    ]),
    ("brewer-rdgy", N_("Red Gray"), [
        "#67001f", "#b2182b", "#d6604d", "#f4a582", "#fddbc7", "#ffffff", "#e0e0e0", "#bababa",
        "#878787", "#4d4d4d", "#1a1a1a",
    ]),
    ("brewer-piyg", N_("Pink Yellow Green"), [
        "#8e0152", "#c51b7d", "#de77ae", "#f1b6da", "#fde0ef", "#f7f7f7", "#e6f5d0", "#b8e186",
        "#7fbc41", "#4d9221", "#276419",
    ]),
    ("brewer-prgn", N_("Purple Green"), [
        "#40004b", "#762a83", "#9970ab", "#c2a5cf", "#e7d4e8", "#f7f7f7", "#d9f0d3", "#a6dba0",
        "#5aae61", "#1b7837", "#00441b",
    ]),
    ("brewer-brbg", N_("Brown Blue Green"), [
        "#543005", "#8c510a", "#bf812d", "#dfc27d", "#f6e8c3", "#f5f5f5", "#c7eae5", "#80cdc1",
        "#35978f", "#01665e", "#003c30",
    ]),
    ("brewer-puor", N_("Purple Orange"), [
        "#2d004b", "#542788", "#8073ac", "#b2abd2", "#d8daeb", "#f7f7f7", "#fee0b6", "#fdb863",
        "#e08214", "#b35806", "#7f3b08",
    ]),
    ("brewer-blues", N_("Blues"), [
        "#f7fbff", "#deebf7", "#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c",
        "#08306b",
    ]),
    ("brewer-greens", N_("Greens"), [
        "#f7fcf5", "#e5f5e0", "#c7e9c0", "#a1d99b", "#74c476", "#41ab5d", "#238b45", "#006d2c",
        "#00441b",
    ]),
    ("brewer-greys", N_("Gray Ramp"), [
        "#ffffff", "#f0f0f0", "#d9d9d9", "#bdbdbd", "#969696", "#737373", "#525252", "#252525",
        "#000000",
    ]),
    ("brewer-oranges", N_("Oranges"), [
        "#fff5eb", "#fee6ce", "#fdd0a2", "#fdae6b", "#fd8d3c", "#f16913", "#d94801", "#a63603",
        "#7f2704",
    ]),
    ("brewer-purples", N_("Purples"), [
        "#fcfbfd", "#efedf5", "#dadaeb", "#bcbddc", "#9e9ac8", "#807dba", "#6a51a3", "#54278f",
        "#3f007d",
    ]),
    ("brewer-reds", N_("Reds"), [
        "#fff5f0", "#fee0d2", "#fcbba1", "#fc9272", "#fb6a4a", "#ef3b2c", "#cb181d", "#a50f15",
        "#67000d",
    ]),
    ("brewer-bugn", N_("Blue Green"), [
        "#f7fcfd", "#e5f5f9", "#ccece6", "#99d8c9", "#66c2a4", "#41ae76", "#238b45", "#006d2c",
        "#00441b",
    ]),
    ("brewer-bupu", N_("Blue Purple"), [
        "#f7fcfd", "#e0ecf4", "#bfd3e6", "#9ebcda", "#8c96c6", "#8c6bb1", "#88419d", "#810f7c",
        "#4d004b",
    ]),
    ("brewer-gnbu", N_("Green Blue"), [
        "#f7fcf0", "#e0f3db", "#ccebc5", "#a8ddb5", "#7bccc4", "#4eb3d3", "#2b8cbe", "#0868ac",
        "#084081",
    ]),
    ("brewer-orrd", N_("Orange Red"), [
        "#fff7ec", "#fee8c8", "#fdd49e", "#fdbb84", "#fc8d59", "#ef6548", "#d7301f", "#b30000",
        "#7f0000",
    ]),
    ("brewer-pubu", N_("Purple Blue"), [
        "#fff7fb", "#ece7f2", "#d0d1e6", "#a6bddb", "#74a9cf", "#3690c0", "#0570b0", "#045a8d",
        "#023858",
    ]),
    ("brewer-pubugn", N_("Purple Blue Green"), [
        "#fff7fb", "#ece2f0", "#d0d1e6", "#a6bddb", "#67a9cf", "#3690c0", "#02818a", "#016c59",
        "#014636",
    ]),
    ("brewer-purd", N_("Purple Red"), [
        "#f7f4f9", "#e7e1ef", "#d4b9da", "#c994c7", "#df65b0", "#e7298a", "#ce1256", "#980043",
        "#67001f",
    ]),
    ("brewer-rdpu", N_("Red Purple"), [
        "#fff7f3", "#fde0dd", "#fcc5c0", "#fa9fb5", "#f768a1", "#dd3497", "#ae017e", "#7a0177",
        "#49006a",
    ]),
    ("brewer-ylgn", N_("Yellow Green"), [
        "#ffffe5", "#f7fcb9", "#d9f0a3", "#addd8e", "#78c679", "#41ab5d", "#238443", "#006837",
        "#004529",
    ]),
    ("brewer-ylgnbu", N_("Yellow Green Blue"), [
        "#ffffd9", "#edf8b1", "#c7e9b4", "#7fcdbb", "#41b6c4", "#1d91c0", "#225ea8", "#253494",
        "#081d58",
    ]),
    ("brewer-ylorbr", N_("Yellow Orange Brown"), [
        "#ffffe5", "#fff7bc", "#fee391", "#fec44f", "#fe9929", "#ec7014", "#cc4c02", "#993404",
        "#662506",
    ]),
    ("brewer-ylorrd", N_("Yellow Orange Red"), [
        "#ffffcc", "#ffeda0", "#fed976", "#feb24c", "#fd8d3c", "#fc4e2a", "#e31a1c", "#bd0026",
        "#800026",
    ]),
]

# Google's Material Design 3 palettes: the baseline scheme's six tonal palettes, then the static colors.
# From material-components/material-web (Apache License 2.0); see debian/copyright.
MATERIAL = [
    ("material-primary", N_("Baseline Primary"), [
        "#000000", "#21005d", "#381e72", "#4f378b", "#6750a4", "#7f67be",
        "#9a82db", "#b69df8", "#d0bcff", "#eaddff", "#f6edff", "#fef7ff",
        "#fffbfe", "#ffffff",
    ]),
    ("material-secondary", N_("Baseline Secondary"), [
        "#000000", "#1d192b", "#332d41", "#4a4458", "#625b71", "#7a7289",
        "#958da5", "#b0a7c0", "#ccc2dc", "#e8def8", "#f6edff", "#fef7ff",
        "#fffbfe", "#ffffff",
    ]),
    ("material-tertiary", N_("Baseline Tertiary"), [
        "#000000", "#31111d", "#492532", "#633b48", "#7d5260", "#986977",
        "#b58392", "#d29dac", "#efb8c8", "#ffd8e4", "#ffecf1", "#fff8f8",
        "#fffbfa", "#ffffff",
    ]),
    ("material-error", N_("Baseline Error"), [
        "#000000", "#410e0b", "#601410", "#8c1d18", "#b3261e", "#dc362e",
        "#e46962", "#ec928e", "#f2b8b5", "#f9dedc", "#fceeee", "#fff8f7",
        "#fffbf9", "#ffffff",
    ]),
    ("material-neutral", N_("Baseline Neutral"), [
        "#000000", "#0f0d13", "#141218", "#1d1b20", "#211f26", "#2b2930",
        "#322f35", "#36343b", "#3b383e", "#48464c", "#605d64", "#79767d",
        "#938f96", "#aea9b1", "#cac5cd", "#ded8e1", "#e6e0e9", "#ece6f0",
        "#f3edf7", "#f5eff7", "#f7f2fa", "#fef7ff", "#fffbff", "#ffffff",
    ]),
    ("material-neutral-variant", N_("Baseline Neutral Variant"), [
        "#000000", "#1d1a22", "#322f37", "#49454f", "#605d66", "#79747e",
        "#938f99", "#aea9b4", "#cac4d0", "#e7e0ec", "#f5eefa", "#fdf7ff",
        "#fffbfe", "#ffffff",
    ]),
    ("material-black-white", N_("Static Black and White"), [
        "#000000", "#ffffff",
    ]),
    ("material-blue", N_("Static Blue"), [
        "#000000", "#001944", "#012c6f", "#04409f", "#1157ce", "#3271ea",
        "#4e8ff8", "#76acff", "#a1c9ff", "#d0e4ff", "#e7f2ff", "#f5faff",
        "#ffffff",
    ]),
    ("material-yellow", N_("Static Yellow"), [
        "#000000", "#2f1400", "#4d2600", "#6d3a01", "#8f4e06", "#b16300",
        "#d37b00", "#ef9800", "#fcbd00", "#ffe07c", "#fff2b4", "#fffade",
        "#ffffff",
    ]),
    ("material-red", N_("Static Red"), [
        "#000000", "#3a0907", "#60150f", "#8a1a16", "#b3251e", "#db372d",
        "#f55e57", "#ff8983", "#ffb3ae", "#ffdadc", "#ffecee", "#fff8f8",
        "#ffffff",
    ]),
    ("material-purple", N_("Static Purple"), [
        "#000000", "#280255", "#400b84", "#5629a4", "#7438d2", "#9254ea",
        "#ad72ff", "#c597ff", "#d9bafd", "#eedcfe", "#f7ecfe", "#fdf8ff",
        "#ffffff",
    ]),
    ("material-blue-variant", N_("Static Blue Variant"), [
        "#000000", "#001f2d", "#003549", "#004d68", "#006788", "#0081a8",
        "#009dc9", "#00bbea", "#67d4ff", "#bde9ff", "#e0f4ff", "#f4faff",
        "#ffffff",
    ]),
    ("material-cyan", N_("Static Cyan"), [
        "#000000", "#001f26", "#003641", "#004e5d", "#00687c", "#00839b",
        "#009ebb", "#00bbdf", "#60d5f3", "#acedff", "#d8f6ff", "#f0fbff",
        "#ffffff",
    ]),
    ("material-grey", N_("Static Gray"), [
        "#000000", "#1b1b1c", "#303030", "#474747", "#5e5e5e", "#777777",
        "#919191", "#ababab", "#c7c7c7", "#e3e3e3", "#f2f2f2", "#f9f9f9",
        "#ffffff",
    ]),
    ("material-green", N_("Static Green"), [
        "#000000", "#002110", "#00381f", "#00522c", "#006c35", "#128937",
        "#1aa64a", "#44c265", "#80da88", "#beefbb", "#ddf8d8", "#f2fcef",
        "#ffffff",
    ]),
    ("material-grey-variant", N_("Static Gray Variant"), [
        "#000000", "#191d1c", "#2d312f", "#444746", "#5c5f5e", "#747775",
        "#8e918f", "#a9acaa", "#c4c7c5", "#e1e3e1", "#eff2ef", "#f7faf7",
        "#ffffff",
    ]),
    ("material-orange", N_("Static Orange"), [
        "#000000", "#321200", "#522302", "#753403", "#9a4600", "#c05a01",
        "#e86e00", "#ff8d41", "#ffb683", "#ffdcc3", "#ffede1", "#fff8f4",
        "#ffffff",
    ]),
    ("material-pink", N_("Static Pink"), [
        "#000000", "#3d0023", "#620438", "#8d0053", "#b60d6e", "#dc258d",
        "#f94aab", "#ff7dd2", "#ffaee4", "#ffd8ef", "#ffecf6", "#fff7fc",
        "#ffffff",
    ]),
]

# Two more for Basics, 36 colors each like Tango and Grays, four rows of nine: Gruvbox (light, middle and
# dark tones of its seven colors, then its warm grays) and Material (nine of Google's static colors at
# tones 80, 60 and 40, then their grays)
GRUVBOX = [
        "#fb4934", "#fe8019", "#fabd2f", "#b8bb26", "#8ec07c", "#83a598", "#d3869b", "#f9f5d7", "#fbf1c7",
        "#cc241d", "#d65d0e", "#d79921", "#98971a", "#689d6a", "#458588", "#b16286", "#f2e5bc", "#ebdbb2",
        "#9d0006", "#af3a03", "#b57614", "#79740e", "#427b58", "#076678", "#8f3f71", "#d5c4a1", "#bdae93",
        "#a89984", "#928374", "#7c6f64", "#665c54", "#504945", "#3c3836", "#32302f", "#282828", "#1d2021",
]

MATERIAL_36 = [
        "#ffb3ae", "#ffb683", "#fcbd00", "#80da88", "#60d5f3", "#67d4ff", "#a1c9ff", "#d9bafd", "#ffaee4",
        "#f55e57", "#e86e00", "#d37b00", "#1aa64a", "#009ebb", "#009dc9", "#4e8ff8", "#ad72ff", "#f94aab",
        "#b3251e", "#9a4600", "#8f4e06", "#006c35", "#00687c", "#006788", "#1157ce", "#7438d2", "#b60d6e",
        "#ffffff", "#f2f2f2", "#e3e3e3", "#ababab", "#777777", "#474747", "#303030", "#1b1b1c", "#000000",
]

# From Robert-96/gimp-color-palettes (MIT License, Copyright (c) 2020 Dezmerean Robert);
# see debian/copyright. Old computers and consoles, then desktops and web frameworks.
RETRO_WEB = [
    ("game-boy", "Game Boy", [
        "#0f380f", "#306230", "#8bac0f", "#9bbc0f", "#000000", "#555555", "#aaaaaa", "#ffffff",
    ]),
    ("teletex", "Teletext", [
        "#000000", "#0000ff", "#ff0000", "#ff00ff", "#00ff00", "#00ffff", "#ffff00", "#ffffff",
    ]),
    ("apple-2", "Apple II", [
        "#000000", "#722640", "#40337f", "#e434fe", "#0e5940", "#808080", "#1b9afe", "#bfb3ff",
        "#404c00", "#e46501", "#808080", "#f1a6bf", "#1bcb01", "#bfcc80", "#8dd9bf", "#ffffff",
    ]),
    ("c-64", "Commodore 64", [
        "#000000", "#ffffff", "#883932", "#67b6bd", "#8b3f96", "#55a049", "#40318d", "#bfce72",
        "#8b5429", "#574200", "#b86962", "#505050", "#787878", "#94e089", "#7869c4", "#9f9f9f",
    ]),
    ("vic-20", "Commodore VIC-20", [
        "#000000", "#ffffff", "#8d3e37", "#72c1c8", "#80348b", "#55a049", "#40318d", "#aab95d",
        "#8b5429", "#d59f74", "#b86962", "#87d6dd", "#aa5fb6", "#94e089", "#8071cc", "#ffffb2",
    ]),
    ("c-16", "Commodore 16", [
        "#202020", "#404040", "#606060", "#808080", "#9f9f9f", "#bfbfbf", "#dfdfdf", "#ffffff",
        "#580902", "#782922", "#984942", "#b86962", "#d88882", "#f7a8a2", "#ffc8c2", "#ffe8e2",
        "#00373d", "#08575d", "#27777d", "#47969d", "#67b6bd", "#87d6dd", "#a7f6fd", "#c7ffff",
        "#4b0056", "#6b1f76", "#8b3f96", "#aa5fb6", "#ca7fd6", "#ea9ff6", "#ffbfff", "#ffdfff",
        "#004000", "#156009", "#358029", "#55a049", "#74c069", "#94e089", "#b4ffa9", "#d4ffc9",
        "#20116d", "#40318d", "#6051ac", "#8071cc", "#9f90ec", "#bfb0ff", "#dfd0ff", "#fff0ff",
        "#202f00", "#404f00", "#606f13", "#808e33", "#9fae53", "#bfce72", "#dfee92", "#ffffb2",
        "#4b1500", "#6b3409", "#8b5429", "#aa7449", "#ca9469", "#eab489", "#ffd4a9", "#fff4c9",
        "#372200", "#574200", "#776219", "#978139", "#b7a158", "#d7c178", "#f6e198", "#ffffb8",
        "#093a00", "#285900", "#487919", "#689939", "#88b958", "#a8d978", "#c8f998", "#e8ffb8",
        "#5d0120", "#7d2140", "#9c4160", "#bc6180", "#dc809f", "#fca0bf", "#ffc0df", "#ffe0ff",
        "#003f20", "#035f40", "#237f60", "#439e80", "#63be9f", "#82debf", "#a2fedf", "#c2ffff",
        "#002b56", "#154b76", "#356b96", "#558bb6", "#74abd6", "#94cbf6", "#b4eaff", "#d4ffff",
        "#370667", "#572687", "#7746a7", "#9766c6", "#b786e6", "#d7a6ff", "#f6c5ff", "#ffe5ff",
        "#004202", "#086222", "#278242", "#47a262", "#67c282", "#87e2a2", "#a7ffc2", "#c7ffe2",
        "#000000",
    ]),
    ("mattel-aquarius", "Mattel Aquarius", [
        "#000000", "#c3001b", "#07bf00", "#c8b907", "#0006b7", "#b700d1", "#00c6a4", "#ffffff",
        "#bfbfbf", "#40a695", "#832790", "#050d68", "#b9b156", "#3b972e", "#7e192a", "#000000",
    ]),
    ("ega", "EGA", [
        "#000000", "#0000aa", "#00aa00", "#00aaaa", "#aa0000", "#aa00aa", "#aa5500", "#aaaaaa",
        "#555555", "#5555ff", "#55ff55", "#55ffff", "#ff5555", "#ff55ff", "#ffff55", "#ffffff",
    ]),
    ("master-system", "Sega Master System", [
        "#000000", "#000055", "#0000aa", "#0000ff", "#550000", "#550055", "#5500aa", "#5500ff",
        "#aa0000", "#aa0055", "#aa00aa", "#aa00ff", "#ff0000", "#ff0055", "#ff00aa", "#ff00ff",
        "#005500", "#005555", "#0055aa", "#0055ff", "#555500", "#555555", "#5555aa", "#5555ff",
        "#aa5500", "#aa5555", "#aa55aa", "#aa55ff", "#ff5500", "#ff5555", "#ff55aa", "#ff55ff",
        "#00aa00", "#00aa55", "#00aaaa", "#00aaff", "#55aa00", "#55aa55", "#55aaaa", "#55aaff",
        "#aaaa00", "#aaaa55", "#aaaaaa", "#aaaaff", "#ffaa00", "#ffaa55", "#ffaaaa", "#ffaaff",
        "#00ff00", "#00ff55", "#00ffaa", "#00ffff", "#55ff00", "#55ff55", "#55ffaa", "#55ffff",
        "#aaff00", "#aaff55", "#aaffaa", "#aaffff", "#ffff00", "#ffff55", "#ffffaa", "#ffffff",
    ]),
    ("nes", "NES", [
        "#484848", "#000858", "#000878", "#000870", "#380050", "#580010", "#580000", "#400000",
        "#100000", "#001800", "#001e00", "#00230a", "#001820", "#000000", "#080808", "#080808",
        "#080808", "#a0a0a0", "#0048b8", "#0830e0", "#5818d8", "#a008a8", "#d00058", "#d01000",
        "#a02000", "#604000", "#085800", "#006800", "#006810", "#006070", "#080808", "#080808",
        "#080808", "#f8f8f8", "#20a0f8", "#5078f8", "#9868f8", "#f868f8", "#f870b0", "#f87068",
        "#f88018", "#c09800", "#70b000", "#28c020", "#00c870", "#00c0d0", "#282828", "#080808",
        "#080808", "#f8f8f8", "#a0d8f8", "#b0c0f8", "#d0b0f8", "#f8c0f8", "#f8c0e0", "#f8c0c0",
        "#f8c8a0", "#e8d888", "#c8e090", "#a8e8a0", "#90e8c8", "#90e0e8", "#a8a8a8", "#080808",
        "#080808",
    ]),
    ("pico-8", "PICO-8", [
        "#000000", "#1d2b53", "#7e2553", "#008751", "#ab5236", "#5f574f", "#c2c3c7", "#fff1e8",
        "#ff004d", "#ffa300", "#ffec27", "#00e436", "#29adff", "#83769c", "#ff77a8", "#ffccaa",
        "#291814", "#111d35", "#422136", "#125359", "#742f29", "#49333b", "#a28879", "#f3ef7d",
        "#be1250", "#ff6c24", "#a8e72e", "#00b543", "#065ab5", "#754665", "#ff6e59", "#ff9d81",
    ]),
    ("breeze", "KDE Breeze", [
        "#e74c3c", "#da4453", "#ed1515", "#c0392b", "#f47750", "#d35400", "#d35400", "#fdbc4b",
        "#f67400", "#c9ce3b", "#f39c1f", "#1cdc9a", "#11d116", "#2ecc71", "#27ae60", "#1abc9c",
        "#16a085", "#3498db", "#3498db", "#2980b9", "#3daee9", "#1d99f3", "#9b59b6", "#8e44ad",
        "#34495e", "#2c3e50", "#31363b", "#232629", "#7f8c8d", "#4d4d4d", "#bdc3c7", "#95a5a6",
        "#fcfcfc", "#eff0f1",
    ]),
    ("elementary-os", "elementary OS", [
        "#ff8c82", "#ed5353", "#c6262e", "#a10705", "#7a0000", "#ffc27d", "#ffa154", "#f37329",
        "#cc3b02", "#a62100", "#fff394", "#ffe16b", "#f9c440", "#d48e15", "#ad5f00", "#d1ff82",
        "#9bdb4d", "#68b723", "#3a9104", "#206b00", "#89ffdd", "#43d6b5", "#28bca3", "#0e9a83",
        "#007367", "#8cd5ff", "#64baff", "#3689e6", "#0d52bf", "#002e99", "#e4c6fa", "#cd9ef7",
        "#a56de2", "#7239b3", "#452981", "#fe9ab8", "#f4679d", "#de3e80", "#bc245d", "#910e38",
        "#efdfc4", "#e7c591", "#cfa25e", "#b6802e", "#804b00", "#a3907c", "#8a715e", "#715344",
        "#57392d", "#3d211b", "#fafafa", "#d4d4d4", "#abacae", "#7e8087", "#555761", "#95a3ab",
        "#667885", "#485a6c", "#273445", "#0e141f", "#666666", "#4d4d4d", "#333333", "#1a1a1a",
        "#000000",
    ]),
    ("metro-ui", "Metro UI", [
        "#99b433", "#00a300", "#1e7145", "#ff0097", "#9f00a7", "#7e3878", "#603cba", "#1d1d1d",
        "#00aba9", "#eff4ff", "#2d89ef", "#2b5797", "#ffc40d", "#e3a21a", "#da532c", "#ee1111",
        "#b91d47",
    ]),
    ("flat-ui", "Flat UI", [
        "#1abc9c", "#16a085", "#2ecc71", "#27ae60", "#3498db", "#2980b9", "#9b59b6", "#8e44ad",
        "#34495e", "#2c3e50", "#f1c40f", "#f39c12", "#e67e22", "#d35400", "#e74c3c", "#c0392b",
        "#ecf0f1", "#bdc3c7", "#95a5a6", "#7f8c8d",
    ]),
    ("semantic-ui", "Semantic UI", [
        "#b03060", "#fe9a76", "#ffd700", "#32cd32", "#016936", "#008080", "#0e6eb8", "#ee82ee",
        "#b413ec", "#ff1493", "#a52a2a", "#a0a0a0", "#000000", "#ffffff",
    ]),
    ("colors-css", "Colors CSS", [
        "#001f3f", "#0074d9", "#7fdbff", "#39cccc", "#3d9970", "#2ecc40", "#01ff70", "#ffdc00",
        "#ff851b", "#ff4136", "#f012be", "#b10dc9", "#85144b", "#ffffff", "#dddddd", "#aaaaaa",
        "#111111",
    ]),
    ("tachyons", "Tachyons", [
        "#e7040f", "#ff4136", "#ff725c", "#ff6300", "#ffb700", "#ffde37", "#fbf1a9", "#5e2ca5",
        "#a463f2", "#d5008f", "#ff41b4", "#ff80cc", "#ffa3d7", "#137752", "#19a974", "#9eebcf",
        "#001b44", "#00449e", "#357edd", "#96ccff", "#cdecff", "#f6fffe", "#e8fdf5", "#fffceb",
        "#ffdfdf",
    ]),
    ("bootstrap", "Bootstrap", [
        "#cfe2ff", "#9ec5fe", "#6ea8fe", "#3d8bfd", "#0d6efd", "#0a58ca", "#084298", "#052c65",
        "#031633", "#e0cffc", "#c29ffa", "#a370f7", "#8540f5", "#6610f2", "#520dc2", "#3d0a91",
        "#290661", "#140330", "#e2d9f3", "#c5b3e6", "#a98eda", "#8c68cd", "#6f42c1", "#59359a",
        "#432874", "#2c1a4d", "#160d27", "#f7d6e6", "#efadce", "#e685b5", "#de5c9d", "#d63384",
        "#ab296a", "#801f4f", "#561435", "#2b0a1a", "#f8d7da", "#f1aeb5", "#ea868f", "#e35d6a",
        "#dc3545", "#b02a37", "#842029", "#58151c", "#2c0b0e", "#ffe5d0", "#fecba1", "#feb272",
        "#fd9843", "#fd7e14", "#ca6510", "#984c0c", "#653208", "#331904", "#fff3cd", "#ffe69c",
        "#ffda6a", "#ffcd39", "#ffc107", "#cc9a06", "#997404", "#664d03", "#332701", "#d1e7dd",
        "#a3cfbb", "#75b798", "#479f76", "#198754", "#146c43", "#0f5132", "#0a3622", "#051b11",
        "#d2f4ea", "#a6e9d5", "#79dfc1", "#4dd4ac", "#20c997", "#1aa179", "#13795b", "#0d503c",
        "#06281e", "#cff4fc", "#9eeaf9", "#6edff6", "#3dd5f3", "#0dcaf0", "#0aa2c0", "#087990",
        "#055160", "#032830", "#f8f9fa", "#e9ecef", "#dee2e6", "#ced4da", "#adb5bd", "#6c757d",
        "#495057", "#343a40", "#212529", "#000000", "#ffffff",
    ]),
    ("tailwind-css-v1", "Tailwind CSS v1", [
        "#f7fafc", "#edf2f7", "#e2e8f0", "#cbd5e0", "#a0aec0", "#718096", "#4a5568", "#2d3748",
        "#1a202c", "#fff5f5", "#fed7d7", "#feb2b2", "#fc8181", "#f56565", "#e53e3e", "#c53030",
        "#9b2c2c", "#742a2a", "#fffaf0", "#feebc8", "#fbd38d", "#f6ad55", "#ed8936", "#dd6b20",
        "#c05621", "#9c4221", "#7b341e", "#fffff0", "#fefcbf", "#faf089", "#f6e05e", "#ecc94b",
        "#d69e2e", "#b7791f", "#975a16", "#744210", "#f0fff4", "#c6f6d5", "#9ae6b4", "#68d391",
        "#48bb78", "#38a169", "#2f855a", "#276749", "#22543d", "#e6fffa", "#b2f5ea", "#81e6d9",
        "#4fd1c5", "#38b2ac", "#319795", "#2c7a7b", "#285e61", "#234e52", "#ebf8ff", "#bee3f8",
        "#90cdf4", "#63b3ed", "#4299e1", "#3182ce", "#2b6cb0", "#2c5282", "#2a4365", "#ebf4ff",
        "#c3dafe", "#a3bffa", "#7f9cf5", "#667eea", "#5a67d8", "#4c51bf", "#434190", "#3c366b",
        "#fff5f7", "#fed7e2", "#fbb6ce", "#f687b3", "#ed64a6", "#d53f8c", "#b83280", "#97266d",
        "#702459", "#000000", "#ffffff",
    ]),
    ("tailwind-css-v2", "Tailwind CSS v2", [
        "#f9fafb", "#f3f4f6", "#e5e7eb", "#d1d5db", "#9ca3af", "#6b7280", "#4b5563", "#374151",
        "#1f2937", "#111827", "#f9fafb", "#f3f4f6", "#e5e7eb", "#d1d5db", "#9ca3af", "#6b7280",
        "#4b5563", "#374151", "#1f2937", "#111827", "#fafafa", "#f4f4f5", "#e4e4e7", "#d4d4d8",
        "#a1a1aa", "#71717a", "#52525b", "#3f3f46", "#27272a", "#18181b", "#fafafa", "#f5f5f5",
        "#e5e5e5", "#d4d4d4", "#a3a3a3", "#737373", "#525252", "#404040", "#262626", "#171717",
        "#fafaf9", "#f5f5f4", "#e7e5e4", "#d6d3d1", "#a8a29e", "#78716c", "#57534e", "#44403c",
        "#292524", "#1c1917", "#fef2f2", "#fee2e2", "#fecaca", "#fca5a5", "#f87171", "#ef4444",
        "#dc2626", "#b91c1c", "#991b1b", "#7f1d1d", "#fff7ed", "#ffedd5", "#fed7aa", "#fdba74",
        "#fb923c", "#f97316", "#ea580c", "#c2410c", "#9a3412", "#7c2d12", "#fffbeb", "#fef3c7",
        "#fde68a", "#fcd34d", "#fbbf24", "#f59e0b", "#d97706", "#b45309", "#92400e", "#78350f",
        "#fefce8", "#fef9c3", "#fef08a", "#fde047", "#facc15", "#eab308", "#ca8a04", "#a16207",
        "#854d0e", "#713f12", "#f7fee7", "#ecfccb", "#d9f99d", "#bef264", "#a3e635", "#84cc16",
        "#65a30d", "#4d7c0f", "#3f6212", "#365314", "#f0fdf4", "#dcfce7", "#bbf7d0", "#86efac",
        "#4ade80", "#22c55e", "#16a34a", "#15803d", "#166534", "#14532d", "#ecfdf5", "#d1fae5",
        "#a7f3d0", "#6ee7b7", "#34d399", "#10b981", "#059669", "#047857", "#065f46", "#064e3b",
        "#f0fdfa", "#ccfbf1", "#99f6e4", "#5eead4", "#2dd4bf", "#14b8a6", "#0d9488", "#0f766e",
        "#115e59", "#134e4a", "#ecfeff", "#cffafe", "#a5f3fc", "#67e8f9", "#22d3ee", "#06b6d4",
        "#0891b2", "#0e7490", "#155e75", "#164e63", "#f0f9ff", "#e0f2fe", "#bae6fd", "#7dd3fc",
        "#38bdf8", "#0ea5e9", "#0284c7", "#0369a1", "#075985", "#0c4a6e", "#eff6ff", "#dbeafe",
        "#bfdbfe", "#93c5fd", "#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8", "#1e40af", "#1e3a8a",
        "#eef2ff", "#e0e7ff", "#c7d2fe", "#a5b4fc", "#818cf8", "#6366f1", "#4f46e5", "#4338ca",
        "#3730a3", "#312e81", "#f5f3ff", "#ede9fe", "#ddd6fe", "#c4b5fd", "#a78bfa", "#8b5cf6",
        "#7c3aed", "#6d28d9", "#5b21b6", "#4c1d95", "#faf5ff", "#f3e8ff", "#e9d5ff", "#d8b4fe",
        "#c084fc", "#a855f7", "#9333ea", "#7e22ce", "#6b21a8", "#581c87", "#fdf4ff", "#fae8ff",
        "#f5d0fe", "#f0abfc", "#e879f9", "#d946ef", "#c026d3", "#a21caf", "#86198f", "#701a75",
        "#fdf2f8", "#fce7f3", "#fbcfe8", "#f9a8d4", "#f472b6", "#ec4899", "#db2777", "#be185d",
        "#9d174d", "#831843", "#fff1f2", "#ffe4e6", "#fecdd3", "#fda4af", "#fb7185", "#f43f5e",
        "#e11d48", "#be123c", "#9f1239", "#881337", "#000000", "#ffffff",
    ]),
    ("materialize-css", "Materialize CSS", [
        "#ffebee", "#ffcdd2", "#ef9a9a", "#e57373", "#ef5350", "#f44336", "#e53935", "#d32f2f",
        "#c62828", "#b71c1c", "#ff8a80", "#ff5252", "#ff1744", "#d50000", "#fce4ec", "#f8bbd0",
        "#f48fb1", "#f06292", "#ec407a", "#e91e63", "#d81b60", "#c2185b", "#ad1457", "#880e4f",
        "#ff80ab", "#ff4081", "#f50057", "#c51162", "#f3e5f5", "#e1bee7", "#ce93d8", "#ba68c8",
        "#ab47bc", "#9c27b0", "#8e24aa", "#7b1fa2", "#6a1b9a", "#4a148c", "#ea80fc", "#e040fb",
        "#d500f9", "#aa00ff", "#ede7f6", "#d1c4e9", "#b39ddb", "#9575cd", "#7e57c2", "#673ab7",
        "#5e35b1", "#512da8", "#4527a0", "#311b92", "#b388ff", "#7c4dff", "#651fff", "#6200ea",
        "#e8eaf6", "#c5cae9", "#9fa8da", "#7986cb", "#5c6bc0", "#3f51b5", "#3949ab", "#303f9f",
        "#283593", "#1a237e", "#8c9eff", "#536dfe", "#3d5afe", "#304ffe", "#e3f2fd", "#bbdefb",
        "#90caf9", "#64b5f6", "#42a5f5", "#2196f3", "#1e88e5", "#1976d2", "#1565c0", "#0d47a1",
        "#82b1ff", "#448aff", "#2979ff", "#2962ff", "#e1f5fe", "#b3e5fc", "#81d4fa", "#4fc3f7",
        "#29b6f6", "#03a9f4", "#039be5", "#0288d1", "#0277bd", "#01579b", "#80d8ff", "#40c4ff",
        "#00b0ff", "#0091ea", "#e0f7fa", "#b2ebf2", "#80deea", "#4dd0e1", "#26c6da", "#00bcd4",
        "#00acc1", "#0097a7", "#00838f", "#006064", "#84ffff", "#18ffff", "#00e5ff", "#00b8d4",
        "#e0f2f1", "#b2dfdb", "#80cbc4", "#4db6ac", "#26a69a", "#009688", "#00897b", "#00796b",
        "#00695c", "#004d40", "#a7ffeb", "#64ffda", "#1de9b6", "#00bfa5", "#e8f5e9", "#c8e6c9",
        "#a5d6a7", "#81c784", "#66bb6a", "#4caf50", "#43a047", "#388e3c", "#2e7d32", "#1b5e20",
        "#b9f6ca", "#69f0ae", "#00e676", "#00c853", "#f1f8e9", "#dcedc8", "#c5e1a5", "#aed581",
        "#9ccc65", "#8bc34a", "#7cb342", "#689f38", "#558b2f", "#33691e", "#ccff90", "#b2ff59",
        "#76ff03", "#64dd17", "#f9fbe7", "#f0f4c3", "#e6ee9c", "#dce775", "#d4e157", "#cddc39",
        "#c0ca33", "#afb42b", "#9e9d24", "#827717", "#f4ff81", "#eeff41", "#c6ff00", "#aeea00",
        "#fffde7", "#fff9c4", "#fff59d", "#fff176", "#ffee58", "#ffeb3b", "#fdd835", "#fbc02d",
        "#f9a825", "#f57f17", "#ffff8d", "#ffff00", "#ffea00", "#ffd600", "#fff8e1", "#ffecb3",
        "#ffe082", "#ffd54f", "#ffca28", "#ffc107", "#ffb300", "#ffa000", "#ff8f00", "#ff6f00",
        "#ffe57f", "#ffd740", "#ffc400", "#ffab00", "#fff3e0", "#ffe0b2", "#ffcc80", "#ffb74d",
        "#ffa726", "#ff9800", "#fb8c00", "#f57c00", "#ef6c00", "#e65100", "#ffd180", "#ffab40",
        "#ff9100", "#ff6d00", "#fbe9e7", "#ffccbc", "#ffab91", "#ff8a65", "#ff7043", "#ff5722",
        "#f4511e", "#e64a19", "#d84315", "#bf360c", "#ff9e80", "#ff6e40", "#ff3d00", "#dd2c00",
        "#efebe9", "#d7ccc8", "#bcaaa4", "#a1887f", "#8d6e63", "#795548", "#6d4c41", "#5d4037",
        "#4e342e", "#3e2723", "#fafafa", "#f5f5f5", "#eeeeee", "#e0e0e0", "#bdbdbd", "#9e9e9e",
        "#757575", "#616161", "#424242", "#212121", "#eceff1", "#cfd8dc", "#b0bec5", "#90a4ae",
        "#78909c", "#607d8b", "#546e7a", "#455a64", "#37474f", "#263238", "#000000", "#ffffff",
    ]),
    ("uswds", "U.S. Web Design System", [
        "#f0f0f0", "#dfe1e2", "#a9aeb1", "#71767a", "#565c65", "#3d4551", "#1b1b1b", "#1b1b1b",
        "#d9e8f6", "#73b3e7", "#005ea2", "#0050d8", "#1a4480", "#162e51", "#f8dfe2", "#f2938c",
        "#d83933", "#e41d3d", "#b50909", "#8b0a03", "#e1f3f8", "#97d4ea", "#00bde3", "#28a0cb",
        "#07648d", "#f2e4d4", "#ffbc78", "#fa9441", "#c05600", "#775540", "#9c3d10", "#332d29",
        "#ffffff", "#f0f0f0", "#e6e6e6", "#adadad", "#757575", "#454545", "#171717", "#000000",
        "#e52207", "#e66f0e", "#ffbe2e", "#fee685", "#538200", "#04c585", "#009ec1", "#0076d6",
        "#676cc8", "#8168b3", "#d72d79",
    ]),
]
