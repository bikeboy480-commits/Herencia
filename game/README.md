# game/

Godot 4 project (4.7.2, pinned in CI). Planned runtime systems: ContentRegistry, GameState, DialogueRunner, EncounterRunner, LearnerModel, FieldGuide, SaveSystem.

## What exists

- `project.godot`: 640x360 viewport, integer scaling, nearest filtering, pixel snapping, texture importer defaults. See docs/art-asset-contract.md.
- `scripts/camera/pixel_camera_2d.gd`: bounded, pixel-aligned follow camera.
- `scripts/art/corner_terrain.gd`: corner16 autotile layout to Godot terrain peering bits.
- `tests/`: headless GDScript tests.

## Tests

```
godot --headless --path game --import
godot --headless --path game --script res://tests/run_tests.gd
```

Add a test file to `TEST_FILES` in `tests/run_tests.gd`. Test methods are named `test_*` and return an empty string on success or a failure message.
