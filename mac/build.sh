#!/bin/sh
# Builds xl-Pipette.app and its disk image (xl-Pipette-VERSION.dmg) in mac/dist, on a Mac with Homebrew.
# GitHub builds it the same way (.github/workflows/mac.yml). See README.md here.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd)
BUILD=$ROOT/mac/build
DIST=$ROOT/mac/dist
VERSION=$(sed -n '1s/.*(\(.*\)).*/\1/p' debian/changelog)

# GTK 3, PyGObject, the SVG loader for the icons, the icon theme, and gettext for the translations
brew install gtk+3 pygobject3 librsvg adwaita-icon-theme gettext

# The Python that Homebrew's PyGObject is made for, and PyInstaller beside it
PYTHON_FORMULA=$(brew deps pygobject3 | grep '^python@' | sort -V | tail -1)
PYTHON=$(brew --prefix "$PYTHON_FORMULA")/bin/python${PYTHON_FORMULA#python@}
mkdir -p "$BUILD"
"$PYTHON" -m venv --system-site-packages "$BUILD/venv"
"$BUILD/venv/bin/pip" install --quiet --upgrade pip pyinstaller

# The translations, as on Linux
PATH="$(brew --prefix gettext)/bin:$PATH" make all

# The app's icon, from the scalable one, at the sizes macOS asks for
ICONSET=$BUILD/xl-pipette.iconset
SVG=usr/share/icons/hicolor/scalable/apps/io.github.xlcheese.XlPipette.svg
rm -rf "$ICONSET"
mkdir -p "$ICONSET"
for size in 16 32 128 256 512; do
    rsvg-convert -w $size -h $size "$SVG" -o "$ICONSET/icon_${size}x${size}.png"
    rsvg-convert -w $((size * 2)) -h $((size * 2)) "$SVG" -o "$ICONSET/icon_${size}x${size}@2x.png"
done
iconutil -c icns "$ICONSET" -o "$BUILD/xl-pipette.icns"

# The app
"$BUILD/venv/bin/pyinstaller" --noconfirm --clean --workpath "$BUILD/pyinstaller" --distpath "$DIST" \
    mac/xl-pipette.spec

# The disk image: the app and a link to Applications, to drag it onto
STAGE=$BUILD/dmg
rm -rf "$STAGE"
mkdir -p "$STAGE"
cp -R "$DIST/xl-Pipette.app" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
rm -f "$DIST/xl-Pipette-$VERSION.dmg"
hdiutil create -volname "xl-Pipette $VERSION" -srcfolder "$STAGE" -ov -format UDZO "$DIST/xl-Pipette-$VERSION.dmg"
echo "Built $DIST/xl-Pipette.app and $DIST/xl-Pipette-$VERSION.dmg"
