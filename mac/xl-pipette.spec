# PyInstaller's recipe for xl-Pipette.app; build.sh runs it. -*- mode: python -*-
# The app holds Python, GTK 3 (from Homebrew) and xl-Pipette's files in the same layout as on Linux:
# lib/xl-pipette/icons and share/ (translations, the app's icon, and X.Org's color names), see paths.py.
import os
import re

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
LIB = os.path.join(ROOT, "usr", "lib", "xl-pipette")
SHARE = os.path.join(ROOT, "usr", "share")
with open(os.path.join(ROOT, "debian", "changelog"), encoding="utf-8") as changelog:
    VERSION = re.search(r"\((.*?)\)", changelog.readline()).group(1)

a = Analysis(
    [os.path.join(SPECPATH, "xl-pipette-mac.py")],
    pathex=[LIB],
    datas=[
        (os.path.join(LIB, "icons"), "lib/xl-pipette/icons"),
        (os.path.join(SHARE, "locale"), "share/locale"),
        (os.path.join(SHARE, "icons"), "share/icons"),
        (os.path.join(SPECPATH, "rgb.txt"), "share/X11"),
    ],
    hooksconfig={
        "gi": {
            "module-versions": {"Gtk": "3.0", "Gdk": "3.0"},
            "icons": ["Adwaita", "hicolor"],
            "themes": ["Adwaita"],
            "languages": ["de", "es", "fr", "it", "nl", "pt_BR", "ru"],
        },
    },
    excludes=["tkinter", "numpy"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="xl-Pipette", console=False,
          argv_emulation=False)
coll = COLLECT(exe, a.binaries, a.datas, name="xl-Pipette")
app = BUNDLE(
    coll,
    name="xl-Pipette.app",
    icon=os.path.join(SPECPATH, "build", "xl-pipette.icns"),
    bundle_identifier="io.github.xlcheese.XlPipette",
    version=VERSION,
    info_plist={
        "CFBundleName": "xl-Pipette",
        "CFBundleDisplayName": "xl-Pipette",
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        "LSApplicationCategoryType": "public.app-category.graphics-design",
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": "Copyright © 2026 Wesley Hayslip. GPL-3.0-or-later.",
    },
)
