# Android test build

Spoiler-safe. The test APK holds only the noncanonical testing village (`pueblo_de_pruebas`) and the public protagonist art (`core_art`). Sealed packs are refused at build time and checked again in the finished APK. Decision: DECISIONS.md D-022.

## Install on a phone (Matt)

**Usual way (Windows PC with Android Studio, phone on USB):** keep `tools/android/Install-Herencia.bat` on the PC (also in project files `android/`). For each build:

1. Download the new APK from the Claude thread into Downloads.
2. Plug in and unlock the phone, then double-click `Install-Herencia.bat`.

It finds adb, picks the newest `herencia-pueblo-de-pruebas-*.apk` in Downloads, installs it over the old one (save kept), opens the game and shows the installed version. If the phone is not found it says what to tap. If the phone has a build signed with a different key it offers to remove the old one first (that resets the village save). The phone needs USB debugging on (already set on Matt's Pixel 9). The Claude app's file viewer cannot install APKs, and Claude's remote sessions may be blocked from running adb, so the double-click file is the reliable route.

**Without a PC:**

1. Get the APK onto the phone: download it from the project files (`android/herencia-pueblo-de-pruebas-<version>-debug.apk`) on the phone, or download it on the computer and copy it over (USB, Google Drive or email to yourself). GitHub releases cannot be created from Claude's sessions, so builds are shared as files.
2. Tap the downloaded file. Android asks to allow installs from that app (browser or Files): allow it, go back and tap Install. If Play Protect warns about an unknown developer, choose "Install anyway": the build is signed with a debug key, not a store key.
3. Open "Herencia Pruebas". It runs in landscape, fullscreen.
4. To update, install the new APK over the old one. To remove, long-press the icon and uninstall.

Android 7.0 or newer, 64-bit or 32-bit ARM.

## Controls on the phone

- Move: touch and drag anywhere in the left part of the screen (a stick appears under your thumb).
- Talk: walk next to someone and tap "Hablar" (bottom right), or tap the character.
- Read: tap the panel to continue.
- Replies: tap a reply to select it, tap it again to say it. Drag the list or tap the arrows to scroll.
- Typed Spanish: the keyboard opens when the field appears (tap the field if it does not). Type and press Done or "Decir". Long-press a letter for accents and ñ, or add a Spanish keyboard.
- "Pistas" and "Salir" at the bottom of the panel toggle hints and leave the conversation.
- Menu (top right, or the Android back button outside a conversation): hints, large text, keyboard autocorrect, music and sound volume, touch controls, test data overlay, reset the village. The bottom of the menu shows the screen size, scale and safe area: include it in a screenshot when reporting a layout problem.

## Signing key

Every test APK is signed with the pinned key `tools/android/herencia-test.keystore` (debug-style, alias `androiddebugkey`, password `android`, certificate SHA-256 `aa72bd4c...e181ab9b`). `setup_cloud.sh` points Godot at it and `build_apk.sh` refuses an APK signed with anything else, so each build installs over the previous one. Builds up to 0.1.1 used a per-machine key and need one uninstall. It is a test key only, never a store key.

## Device test checklist

| # | Check | Note |
|---|---|---|
| D-01 | Installs and opens in landscape; rotating the phone 180 degrees flips the picture | |
| D-02 | Picture is sharp (no blur or uneven pixels); black bars on the sides are fine | AC-ART-11 |
| D-03 | Nothing important sits under the camera cutout or rounded corners | Menu shows the safe area |
| D-04 | Stick movement feels responsive; doorways and the river crossings do not snag | AC-ART-05 |
| D-05 | Trees sort in front of and behind the player; bushes and water edges block walking | AC-ART-06 |
| D-06 | "Hablar" lights up near a character; tapping a character also starts talking | |
| D-07 | Dialogue text is readable at normal size for a few minutes; compare "Letra grande" | C-5 |
| D-08 | Accents, ñ, ¿ and ¡ display correctly | |
| D-09 | Reply selection by tap works without wrong picks; scrolling long replies works | |
| D-10 | Typing: keyboard opens, a short typing panel sits just above it with the name, the question, your text, Decir, Salir and the hint (if on) | |
| D-11 | Typing accents works; no autocorrect changes your words (try the menu switch both ways) | |
| D-12 | Done key and "Decir" both send the reply; hints and "Salir" work | |
| D-13 | Creature encounters: menu commands, Hablar typing, meters readable | |
| D-14 | Back leaves a conversation, then opens and closes the menu | In full-screen mode Android needs two edge swipes: the first shows the bars, the second is Back. The ☰ button always works |
| D-15 | Placeholder music and sounds play; volumes in the menu work | |
| D-16 | Leaving the app (home button) and coming back resumes without stuck movement | |

Report the phone model, Android version, the menu's screen line and any check that fails.

## Build it

On Linux (cloud sandbox or CI-like machine), with `herencia-content` checked out beside this repo:

```
tools/android/setup_cloud.sh     # once: Godot 4.7.2, Android templates, apksigner, editor settings
tools/android/build_apk.sh       # build/herencia-pueblo-de-pruebas-<version>-debug.apk
```

The script assembles content (`tools/build_content.py --profile android_test`), imports, exports with the `Android` preset in `game/export_presets.cfg`, verifies the APK (`tools/verify_apk.py`), checks the signature and writes a SHA-256 file. `game/content/` is removed afterwards (set `KEEP_CONTENT=1` to keep it; while it exists, editor runs load packs from it first).

Art review build (D-027): `PROFILE=android_art_review tools/android/build_apk.sh` adds the sealed art-only packs that profile names and writes `herencia-pueblo-de-pruebas-<version>-art-review-debug.apk`. Their creature sprites walk loops east of the river in the testing village. Only with Matt's approval for that art.

From the Godot editor: install the 4.7.2 export templates, set the Android SDK path and debug keystore in Editor Settings, run `python tools/build_content.py`, then Project > Export > Android.

Release signing, store packaging (AAB) and a final package name are not set up; they wait on Matt's platform and naming decisions.

## Screenshots

`tools/godot/capture_mobile.gd` renders the touch interface at 1x (stick, both text sizes, the compact typing view above a 52 % keyboard and a Pixel 9 keyboard, menu):

```
xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_mobile.gd -- /tmp/out
```
