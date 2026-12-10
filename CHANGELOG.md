# Changelog

Format follows Keep a Changelog. Versions refer to the schema and tooling set.

## [Unreleased]

### Added
- Art review (`tools/art_review.py`, `docs/art-review.md`): spoiler-safe quality metrics for sprites and tilesets (art drawn at 2x, outline gaps, stiff or drifting walk cycles, direction drift, tile seams, outliers against approved art), Matt vs Claude rating agreement with a trust bar, and an HTML rating sheet of public assets. Never blocks CI.
- Batch 03 typed-pilot checks: every canonical match test case runs through the runtime matcher (covers the `unclear` cases the Python validator skips); T07 typed check (leaving at a canonical typed input, or an uncertain or unmatched answer, records no evidence and changes no state). Pueblo de Pruebas 0.5.0 shop prompts gain "Elegir" menus with the same meanings, so the spoiler-free phone build exercises the compact fallback. Version 0.1.7 (code 8; 0.1.5 and 0.1.6 were test builds of this branch).
- Tester English switch (D-050): test builds only (debug exports); pause menu row shows every menu label and content line in English, `[no EN]` marks missing glosses; validator warning `W_STRING_NO_EN` for canonical packs.
- Compact keyboard fallback (D-048): Salir and Elegir stay in the field row when the compact typing view drops its header; validator warnings `W_INPUT_NO_MENU` and `W_INPUT_UNTESTED` for canonical typed inputs; slice test T03 runs every canonical input.
- Per-map terrain legend (D-049): map `legend` paints tileset terrains by character with corner16 joins and hard edges; solid legend characters; validator `E_MAP_LEGEND`, `E_MAP_TERRAIN`.
- Dialogue `locale` (D-047): home-language scenes show their text in English. First-slice smoke tests `game/tests/test_slice.gd` (run when herencia-content is beside the repo).
- Checkpoint targets may be `closed: true` (must not be reachable; `E_REACH_OPEN`) for known closed routes.
- Neutral unmatched input and "choose instead" (D-045): misses never lower learner scores; input `menu` (a choice node) with an "Elegir" button and `DialogueRunner.choose_instead()`; validator `E_INPUT_MENU`.
- Repeatable waking recovery (D-044, Gate B TD-IR3): `spend_time` effect, `reentry_ready` condition, checkpoint state `reentry_ready`, validator warning `W_TIME_KIND`; staging re-checks placement and object conditions after fades; repeating `step` triggers rearm when the player steps off. Additive; schema set stays 0.1.
- First-slice authoring features (HQ-06a): inspectable map objects and closed-exit dialogue (D-037), scene triggers on arrival, readiness or a step (D-038), dialogue `stage` and `view` nodes with `ReadableView` for illustrations and readables with an English toggle (D-039), answer routing by slot value (D-040), authored map tiles on the ground, detail, objects and overhead layers (D-041), canonical three save slots plus autosave (D-042), stage checkpoints and `tools/reachability.py` (D-043). Planning folders (`world`, `curriculum`, `checkpoints`) are no longer copied into builds. Additive; schema set stays 0.1. Spec sections 7.2, 7.6, 7.9, 7.12.
- Storyboard technical vocabulary (HQ-09): `docs/storyboard-vocabulary.md`.
- Engine features (T-16): map exits and realm transitions with `travel`, `sleep`, `wake` effects and `world_mode`, `day` conditions (D-032); encounter `ally_hint` (D-033); `complete_story` effect and `story_complete` condition for post-ending free play (D-034); quiet Field Guide unlocks (D-035); critical-path validator rules `E_CRITICAL_GATE` (D-036).
- Production feasibility report `tools/feasibility.py` (D-031): counts per category against a budget, counts only. `docs/feasibility.md`.
- World catalog and curriculum inventory intake kinds with validator checks and spec sections 7.10 and 7.11 (D-030).
- Tuning config format (T-5, D-028): `schemas/tuning.schema.json` for `game/config/tuning.json` (movement, encounter profiles, learner, day, dream, reentry), checked by pytest; the validator warns when an encounter names an unknown tuning profile (`W_TUNING_PROFILE`).
- `WorldCycle` (T-11e, D-029): waking days with an activity-hour budget, reentry readiness restored by in-game activity, sleep into a dream when ready, dream Lucidity carried through dream encounters, forced and voluntary wakes, saved as the `world` save section. New `dream` encounter profile. Placeholder numbers.
- Art review build (D-027): `android_art_review` profile ships named sealed art-only packs; review creature sprites walk loops in the testing village (`PatrolWalker`). APK 0.1.3 (version code 4).
- Maps content kind (T-11d, D-026): `schemas/maps.schema.json` (terrain rows, spawns, start, character placements with dialogue or encounter and conditions, exits), validator checks (`E_MAP_SHAPE`, `E_MAP_BOUNDS`, `E_MAP_BLOCKED`, `E_MAP_OVERLAP`, spawn and reference checks), `ContentRegistry.maps`, `GridMapBuilder.build_map`. The testing village now builds from Pueblo de Pruebas 0.5.0 `maps/village.json`; the cast table left the scene. Authoring spec section 7.9.
- Player Field Guide (T-11c, D-025): `FieldGuide` runtime (discovered entries, three separate layers, links shown only between unlocked parts, contested and supported original parts, locked counts, illustrations, manifestation checks, new-part marks saved as the `field_guide` save section, sealed-safe debug summary) and `FieldGuideScreen` in the testing village (menu row and G).
- `LearnerModel` (T-11b, D-024): persistent mastery per formulation, intent and lexical unit from typed answers (supported and independent recall, transfer across contexts, retention after play time; unclear answers never lower scores), saved as the `learner` save section with content migrations. The `mastery` condition reads it. `IntentMatcher` results name the matched formulation. Tuning in `game/config/tuning.json` `learner`.
- `SaveSystem` (T-11a, D-023): JSON save slots per namespace under `user://saves/`, atomic writes with a backup, save format versions with step migrations (format 0 to 1), content ID migrations from pack manifests on load (renames followed, retired and undefined IDs dropped, unloaded packs and unknown system sections kept), refusal of newer formats, newer pack versions and mixed canonical content. `schemas/save.schema.json` with shared vectors in `tests/vectors/saves/`. Save and load in the testing village menu.
- Sound: `docs/sound-direction.md` (Matt's sound brief), `AudioDirector` (cue IDs from `game/config/audio.json`, music by area, dialogue and encounter with crossfades, victory and failure stingers, SFX voice pool, footsteps by surface, pentatonic typing, saved Music and SFX volumes), and original placeholder music loops and SFX generated by `tools/audio/generate_placeholders.py`, wired into the testing village.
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
- Formulation ambiguity is checked only between intents one pack can see together (D-046), so unrelated packs (the sandbox and a canonical language pack) may share ordinary surfaces in cross-repo strict CI.
- Compact typing view on phones (T-13): when the software keyboard reaches above y = 240 the dialogue panel becomes a short panel just above the keyboard (header with name, meters and buttons; the end of the prompt, scrollable; field and Decir; hint), instead of lifting the full panel. Short keyboards still lift the full panel.
- Pueblo de Pruebas 0.4.0 (C-6): revised es-MX and English scaffolding, added eight draft formulations, and expanded the matcher cases from 16 to 33.
- Asset paths now use category folders (`assets/sprites/...`, `assets/portraits/...`, `assets/guide/...`, `assets/audio/<type>/...`).
- `.import` files are committed for `game/`; only pack imports are ignored.
