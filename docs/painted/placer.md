# Placing things by hand in Godot (Placer)

Drag props, lamps and building pieces on a painted section in the Godot editor, then press one
button to put them in the game. The checks run on every save, and a move that breaks a rule is
not kept.

## One-time setup

1. Install **Godot 4.7** (standard version, not .NET) from godotengine.org.
2. Install **Python 3** from python.org. Tick "Add python.exe to PATH" in the installer.
3. In a terminal in the Herencia folder run: `py -m pip install -r requirements.txt`

## Moving things

1. In Godot, open the `game` folder of the Herencia repo (Import > `game/project.godot`).
2. Find the **Placer** panel (top right, next to Scene/Import). Pick a section and press
   **Open section**. The section opens in the 2D view.
3. Click a thing and drag it. Arrow keys nudge the selected thing 1 px. The painting itself is
   locked, so you can't move it by accident.
   - The green walk area is hidden. Click the eye next to **WalkArea** in the Scene panel to see
     where feet can go.
   - A thing's position is its base (bottom centre), the spot it stands on.
   - **Copy:** select a thing and press **Ctrl+D**, then drag the copy into place. It becomes a new
     thing with its own name (lamp_5), the same picture, and for a house the same shadow, owner
     and purpose.
   - **Delete:** select a thing and press **Delete**.
   - **Add from library:** pick a prop in the list under Save positions (cars, carts, planters,
     benches, pots, lamps, stalls) and press **Add from library**. It appears in the middle of the
     view, selected; drag it into place. It takes the owner and purpose of the same prop elsewhere.
4. Press **Save positions**. Takes 10 to 20 seconds. The panel shows what moved, was added or was
   removed, then either
   "Saved. Checks passed." or "NOT SAVED" with the reason (for example a lamp not standing on
   paving). Nothing is changed when it says NOT SAVED: move it somewhere valid and save again.
5. Commit and push the changed files (GitHub Desktop is fine), or tell Claude "I moved things on
   the square", and Claude will take it from there.

## What can move where

| Section | Movable |
|---|---|
| Village square | the 77 placed props: lamps, planters, benches, trees, carts, kiosk |
| Arrival (bus stop) | the 4 night lights (yellow rings). Its buildings are part of the painting. |
| Main street | every house, yard and lamp (pieces). Shows up once the main street work is merged. |

Buildings on the square and in the arrival area are painted into the scene, so they can't move.
Main street houses are separate pieces on a clean ground, so they can.

## How it works (for Claude)

- `game/addons/herencia_placer/`: editor plugin. `placer_scene.gd` builds the scene; the panel
  saves it to `game/placer_work/` (ignored by git and left out of exports).
- `tools/placer/sections.json`: per section, the canvas to show and the source files of movable
  things (`file`, `list` = key path of the list, `kind`, `image_root`, `anchor` = `opaque` for
  game props or `image` for main street pieces). A section appears only when its files exist.
- `tools/placer/placer.py save`: makes the sources match the scene (moved `at`; a node sharing
  another's `placer_key` is a Ctrl+D copy and becomes a deep copy with a fresh id; an item with no
  node is deleted; nothing else in the files changes), then reopens the section after adds or
  removes so keys stay right. Then it runs the
  section's build scripts, then the validator. New errors put every file back (exit 1).
- Builders must rebuild byte for byte when nothing moved (`tests/placer`), or a save would undo
  hand edits. To add a section: make its builder re-runnable, then add an entry to sections.json.
