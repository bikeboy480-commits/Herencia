# game/

Godot 4 project (4.7.2, pinned in CI). Planned runtime systems: ContentRegistry, GameState, DialogueRunner, EncounterRunner, LearnerModel, FieldGuide, SaveSystem.

## What exists

- `project.godot`: kept in the exact format the Godot 4.7 editor writes, so opening the editor leaves it unchanged. Change settings in the editor, not by hand. 640x360 viewport, integer scaling, nearest filtering, pixel snapping, texture importer defaults. See docs/art-asset-contract.md.
- `scripts/camera/pixel_camera_2d.gd`: bounded, pixel-aligned follow camera.
- `scripts/art/corner_terrain.gd`: corner16 autotile layout to Godot terrain peering bits.
- `scripts/movement/`: `PlayerController` and `WalkAnimator` (field movement, D-017).
- `scripts/content/`: `ContentRegistry` (manifests and `sprites` documents for now) and `SpriteDef`.
- `scripts/world/grid_map_builder.gd`: placeholder test maps from ASCII layouts.
- `scenes/testing_village/movement_test.tscn`: main scene for now. Noncanonical movement sandbox.
- `config/tuning.json`: walk speed, corner assist, turn in place.
- `tests/`: headless GDScript tests.

## Playtest the movement sandbox

1. Install Godot 4.7.2 (standard build, not .NET).
2. Put both repos side by side so the real protagonist loads:
   ```
   some_folder/Herencia
   some_folder/herencia-content
   ```
   Without `herencia-content` (or before the core_art pack is merged there) a placeholder sheet is used and a warning is printed.
3. Open `Herencia/game/project.godot` in Godot and press F5, or run `godot --path game` from the repo root.

Controls: arrows or WASD move, E frames a conversation with a nearby NPC (press again to release), F2 toggles camera smoothing, F3 toggles the debug line, 1/2/3 (top row or numpad) set the window to 1x/2x/3x, Esc quits.

The scale keys need the game in its own window. Godot 4.7 runs the game inside the editor's Game tab by default, and the editor then controls its size. To get a separate window, open the Game tab, turn off "Embed Game on Next Play" (in the three-dot menu at the right of its toolbar), and press F5 again.

What to look for: feet planted while walking (AC-ART-01), no shimmer or jitter at 1x to 3x with smoothing off and on (AC-ART-02), doorways and the corridor on the right do not snag (AC-ART-05), the player sorts behind and in front of trees and passes under the red arch (AC-ART-06), and the protagonist reads clearly at 1x (AC-ART-09, final check waits for the real tileset).

Screenshots at 1x (needs a display, not `--headless`):
```
godot --path game --script res://../tools/godot/capture_movement.gd -- /path/to/out
```

## Tests

```
godot --headless --path game --import
godot --headless --path game --script res://tests/run_tests.gd
```

Add a test file to `TEST_FILES` in `tests/run_tests.gd`. Test methods are named `test_*` and return an empty string on success or a failure message.
