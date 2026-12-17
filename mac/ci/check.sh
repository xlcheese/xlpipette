#!/bin/sh
# GitHub's Mac check, after build.sh: the tests, the screen picture, and the app's windows, written to
# the folder given (the workflow keeps it on the mac-ci branch, to look at).
set -u
cd "$(dirname "$0")/../.."
OUT=$1
mkdir -p "$OUT"
PY=mac/build/venv/bin/python
APP=mac/dist/xl-Pipette.app/Contents/MacOS/xl-Pipette
limit() { perl -e 'alarm shift; exec @ARGV' "$@"; }

sw_vers > "$OUT/system.txt" 2>&1
du -sh mac/dist/xl-Pipette.app mac/dist/*.dmg >> "$OUT/system.txt" 2>&1

limit 900 $PY -m unittest discover -s tests > "$OUT/tests.txt" 2>&1
echo "exit $?" >> "$OUT/tests.txt"

limit 120 $PY mac/ci/still.py "$OUT" > "$OUT/still.txt" 2>&1
echo "exit $?" >> "$OUT/still.txt"

limit 150 $PY mac/ci/windows.py "$OUT" > "$OUT/windows.out.txt" 2>&1
echo "exit $?" >> "$OUT/windows.out.txt"

limit 60 "$APP" --version > "$OUT/version.txt" 2>&1
echo "exit $?" >> "$OUT/version.txt"

shot() {        # shot NAME ARGS...: open the app, wait, picture the screen, close it
    name=$1; shift
    "$APP" "$@" > "$OUT/$name.out.txt" 2>&1 &
    pid=$!
    sleep 20
    screencapture -x "$OUT/$name.png"
    kill $pid 2>/dev/null
    sleep 2
    kill -9 $pid 2>/dev/null
    echo "--" >> "$OUT/$name.out.txt"
}
shot standard
shot helper --color '#d65d0e' --title 'Accent color'
ls -la "$OUT" > "$OUT/files.txt"
exit 0
