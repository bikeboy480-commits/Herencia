# game/

Godot 4 project (4.7.2, pinned in CI). Planned runtime systems: ContentRegistry, GameState, DialogueRunner, EncounterRunner, LearnerModel, FieldGuide, SaveSystem.

## What exists

- `project.godot`: kept in the exact format the Godot 4.7 editor writes, so opening the editor leaves it unchanged. Change settings in the editor, not by hand. 640x360 viewport, integer scaling, nearest filtering, pixel snapping, texture importer defaults. See docs/art-asset-contract.md.
- `scripts/camera/pixel_camera_2d.gd`: bounded, pixel-aligned follow camera.
- `scripts/art/corner_terrain.gd`: corner16 autotile layout to Godot terrain peering bits.
- `scripts/movement/`: `PlayerController` and `WalkAnimator` (field movement, D-017).
- `scripts/content/`: `ContentRegistry` (every pack document kind) and `SpriteDef`.
- `scripts/state/game_state.gd`: flags, counters, quests, Field Guide unlocks, grants; conditions and idempotent effects; sandbox save namespace.
- `scripts/language/`: `SpanishText` (normalization, port of `normalize.py`) and `IntentMatcher`.
- `scripts/dialogue/dialogue_runner.gd`: runs dialogue graphs (DECISIONS.md D-018).
- `scripts/encounter/encounter_runner.gd`: runs encounters (DECISIONS.md D-019); tuning profiles in `config/tuning.json`.
- `scripts/audio/audio_director.gd`: music and SFX by cue ID (DECISIONS.md D-020); cue table in `config/audio.json`, placeholder audio in `assets/audio/placeholder/`, buses in `default_bus_layout.tres`. See docs/sound-direction.md.
- `scripts/ui/dialogue_panel.gd`: dialogue panel per docs/framing.md, ink and parchment frame (`assets/ui/dialogue_panel.png`), provisional font (`assets/fonts/departure_mono`, SIL OFL 1.1), 11 px and 22 px text, touch handling, lifts above the software keyboard.
- `scripts/ui/touch_controls.gd`, `pause_menu.gd`, `ui_settings.gd`, `screen_metrics.gd`: phone controls, menu, saved interface settings, safe area and keyboard geometry (DECISIONS.md D-022).
- `scripts/world/pack_tileset.gd`: TileSet from a pack `tilesets` document (AC-ART-08).
- `scripts/world/grid_map_builder.gd`: test maps from ASCII layouts, painted with a pack tileset (corner16 terrain, water, decals, trees, bushes) or placeholder art.
- `export_presets.cfg`: the Android debug export preset. Build steps: docs/android-build.md.
- `scenes/testing_village/movement_test.tscn`: main scene for now. Noncanonical testing village: movement plus the Pueblo de Pruebas cast and conversations.
- `config/tuning.json`: walk speed, corner assist, turn in place.
- `tests/`: headless GDScript tests.

## Playtest the testing village

1. Install Godot 4.7.2 (standard build, not .NET).
2. Put both repos side by side so the real protagonist loads:
   ```
   some_folder/Herencia
   some_folder/herencia-content
   ```
   Without `herencia-content` (or before the core_art pack is merged there) a placeholder sheet is used and a warning is printed.
3. Open `Herencia/game/project.godot` in Godot and press F5, or run `godot --path game` from the repo root.

Controls (phone: see docs/android-build.md): arrows or WASD move. E next to a character starts a conversation; E (or Enter or Space) continues, Up/Down pick a reply, and when a text box appears you type your answer in Spanish and press Enter. Esc leaves a conversation (outside one it quits). Tab opens the menu (text size, hints, keyboard, volumes, touch controls, test data, reset; the mouse works there and on the panel). F1 toggles hints, F2 in a Spanish conversation shows or hides the English meaning under the Spanish (D-052), F4 resets the village (coins, flags, quest), F2 outside a conversation toggles camera smoothing, F3 toggles the debug lines, 1/2/3 (top row or numpad) set the window to 1x/2x/3x. M and N step the music and SFX volume (75, 50, 25, off, 100; saved), J steps through every music cue (after the last one the scene's own music returns).

Sound (all placeholders, generated in code): village music while walking, shop music with the shopkeeper, conversation music with the others, encounter music with the creatures and a short victory or failure sting when an encounter ends, footsteps (softer on grass, harder on the path), menu ticks, typing notes (accented letters ring a bell), a strum for an understood reply, a soft "hm?" for an unclear one, a soft bonk for no match, and a coin sound.

Map: the Pueblo de Pruebas tileset (grass, dirt path, water, trees, a bush, decals). Water is solid up to its drawn edge; the river has two crossings.

Cast (Pueblo de Pruebas inhabitant sprites): the guide (upper left area) has a reply menu; the shopkeeper (near the start) expects typed Spanish; the neighbor (right half) gives an errand. Two test creatures start encounters (top and bottom of the right half). Pick actions from the menu; Hablar opens a text box for Spanish. The tension and understanding meters show at the top right of the panel. The debug lines show coins, the errand status and how your last typed reply was understood (an intent ID, `unclear` or `no_match`), and the last result of each encounter. Accents are optional except in pairs like sí/si.

The scale keys need the game in its own window. Godot 4.7 runs the game inside the editor's Game tab by default, and the editor then controls its size. To get a separate window, open the Game tab, turn off "Embed Game on Next Play" (in the three-dot menu at the right of its toolbar), and press F5 again.

What to look for: feet planted while walking (AC-ART-01), no shimmer or jitter at 1x to 3x with smoothing off and on (AC-ART-02), the river crossings do not snag (AC-ART-05), the player sorts behind and in front of trees, and cannot walk through the bush (AC-ART-06), and the protagonist reads clearly against the village tiles at 1x (AC-ART-09).

Screenshots at 1x (needs a display, not `--headless`):
```
godot --path game --script res://../tools/godot/capture_movement.gd -- /path/to/out
godot --path game --script res://../tools/godot/capture_dialogue.gd -- /path/to/out
godot --path game --script res://../tools/godot/capture_mobile.gd -- /path/to/out
```

## Tests

```
godot --headless --path game --import
godot --headless --path game --script res://tests/run_tests.gd
```

Add a test file to `TEST_FILES` in `tests/run_tests.gd`. Test methods are named `test_*` and return an empty string on success or a failure message.
