# Changelog

Format follows Keep a Changelog. Versions refer to the schema and tooling set.

## [Unreleased]

### Added
- `EncounterRunner`: turn-based encounters in the same panel (command menu, typed Spanish after Hablar, observations, responses, meters with tuning profiles in `game/config/tuning.json`, outcome selection by priority, evidence and relationship applied once, withdrawal fallback, dream wake). Dialogue `encounter` nodes hand over to it and resume afterwards. Both Pueblo de Pruebas creatures are placed in the testing village.
- Dialogue runtime in the testing village: `ContentRegistry` loads every pack kind, `GameState` (conditions, idempotent effects with grants, counter clamps, quests, reset, sandbox save namespace), `IntentMatcher` (runtime port of the reference normalization plus a near-miss check that only routes to clarification), `DialogueRunner` (fragments, variants, hints, input routing) and `DialoguePanel` (two-line pages, three stacked replies with scrolling, typed Spanish input) with a stand-in OFL pixel font (Departure Mono). Shared normalization vectors in `tests/vectors/normalize.json` are checked by pytest and Godot.
- Pueblo de Pruebas 0.2.0: test guide character with a reply menu that exercises paging, wrapping and scrolling.
- Godot field movement: `PlayerController` (footprint collision, wall sliding, corner assist, walk cycle tied to distance), `WalkAnimator`, `SpriteDef`, a first `ContentRegistry` slice (manifests and sprites), tuning config, and a noncanonical testing village movement scene with placeholder map art. Headless tests cover AC-ART-01, 05 and 06.
- Content Authoring Specification v0.1 (`docs/content-authoring-spec.md`), with its JSON examples checked by tests.
- Repository skeleton, project documents and Godot project placeholder.
- Pack manifest schema and pack format reference.
- JSON Schemas (v0.1) for state, characters, strings, dialogue, lexicon, encounters, Field Guide and quests.
- Section 12 support: manifest `classification` and `visibility`, dialogue fragments and `call` nodes, optional hints, line variants, audio refs, `match_tests` run by the validator.
- Pueblo de Pruebas sample pack (noncanonical): shop dialogue with intent input and clarification fragment, neighbor quest, spoken and nonverbal encounters, two Field Guide entries, 25 formulations, 16 match tests.
- Encounter responses can `resolve` to a named outcome; outcome `when` is optional for such outcomes.
- Standalone Python validator with spoiler-safe text and JSON reports, sealed-pack redaction, tests and CI.
- Art asset contract v0.1 (docs/art-asset-contract.md): sprite sheet layout, anchors, footprint, animation timing, corner16 autotiling, layer order, import settings, naming.
- `sprites` and `tilesets` schemas; characters may reference a field sprite.
- Validator art checks with Pillow: asset naming, PNG format, size, binary alpha, master palette, sprite sheet and tileset geometry.
- Godot: importer defaults, `PixelCamera2D`, corner16 terrain helper, headless GDScript tests and a CI job on Godot 4.7.2.

- Herencia-48 master palette (`art/palette/herencia-48.json`), enforced for sprites and tilesets. Camera clear color #191D27.

### Changed
- Asset paths now use category folders (`assets/sprites/...`, `assets/portraits/...`, `assets/guide/...`, `assets/audio/<type>/...`).
- `.import` files are committed for `game/`; only pack imports are ignored.
