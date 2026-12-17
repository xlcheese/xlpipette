# xl-Pipette on a Mac

xl-Pipette runs on macOS 15 (Sequoia) or newer as an ordinary app, `xl-Pipette.app`: Python, GTK 3 and
xl-Pipette's files packed into one bundle by [PyInstaller](https://pyinstaller.org/). It is the same
program as on Linux; the few things a Mac does differently are behind `paths.MAC`:

- The eyedropper and the Screen Grab picture the screen with macOS's own `screencapture`. The first
  time, macOS asks for the permission to record the screen: turn on xl-Pipette in System Settings →
  Privacy & Security → Screen & System Audio Recording, then quit xl-Pipette and open it again.
- Shortcuts use ⌘ where Linux uses Ctrl, and read the Mac's way (Ctrl+Shift+D is ⇧⌘D); hold ⌥ Option,
  not Ctrl, to copy a dragged color.
- The window's buttons are on the left, Dark Mode is followed, and the language is the one chosen in
  System Settings.
- X.Org's color names ("Steel Blue 3") come with the app, as `rgb.txt` (MIT license, from X.Org).

## Build it

GitHub builds it on each change (`.github/workflows/mac.yml`): the `.dmg` is in the run's Artifacts, and
the check's test results and screenshots are on the `mac-ci` branch. To build it on a Mac yourself, with
[Homebrew](https://brew.sh):

```bash
sh mac/build.sh
```

That installs GTK 3 and the rest with Homebrew, and writes `mac/dist/xl-Pipette.app` and
`mac/dist/xl-Pipette-VERSION.dmg`.

## Opening it the first time

The app isn't signed with an Apple developer account, so macOS won't open it with a double-click the
first time. Open the `.dmg` and drag xl-Pipette to Applications. Open xl-Pipette once; macOS says it
can't check it, so click **Done**. Then open System Settings → Privacy & Security, scroll to "xl-Pipette
was blocked", click **Open Anyway**, and confirm with your password. After that it opens normally.
