# Technical decisions

Each entry: decision, reason, status. Status is Accepted (agreed by Matt, Claude and ChatGPT), Proposed (Claude's call, open to review) or Open (needs Matt).

## D-001 Engine: Godot 4, GDScript
Accepted. Desktop first, Android export kept in mind.

## D-002 Two repositories
Accepted. `herencia` holds engine, schemas, validator, sandbox content and specs, and stays spoiler-free. `herencia-content` holds canonical and sealed content. The build merges them. Spoiler protection is workflow, not security.

## D-003 Content packs
Accepted. Each pack is `content/<pack_id>/` with a `manifest.json` (id, version, schema version, dependencies). All content is JSON validated by JSON Schema. Details in docs/pack-format.md.

## D-004 Classification and visibility
Accepted (ChatGPT section 12). Two independent manifest fields. `classification`: `canonical` (the adventure), `noncanonical` (playable dev and demo content, including Pueblo de Pruebas) or `test_only` (fixtures and intentionally invalid samples). `visibility`: `public` or `sealed`; only canonical packs may be sealed. Sealed packs have IDs and file names redacted in validator reports by default. Canonical packs may not depend on noncanonical or test_only packs. The save namespace derives from classification.

## D-005 IDs
Accepted (format Proposed). Stable namespaced IDs, lowercase, dot separated: `<namespace>.<type>.<name>`, for example `sbx.dlg.market_intro`. The first segment must equal the pack's `namespace`. Content refers to other content by ID only. Sealed packs should use opaque names.

## D-006 Text as string keys
Accepted. Display text lives in per-locale string tables (`strings/es-MX.json`, `strings/en.json`). Content holds keys. Spanish (es-MX) is primary and required; English is optional scaffolding.

## D-007 Declarative conditions and effects
Accepted. No code in content. Effects are idempotent: non-idempotent effects (counter increments, rewards) carry a unique `grant` ID that the runtime records once.

## D-008 Content location at build time
Proposed. Packs live in `content/` at repo root, not inside `game/`. A build step will copy packs from both repos into `game/content/` (git-ignored). Keeps the validator independent of Godot.

## D-009 Validator is standalone Python
Accepted. Runs without Godot so it works in CI and for any collaborator with Python 3.11+.

## D-010 Screen framing
Accepted (Matt, Art Direction Handoff 0.2, 2026-12-04). 640x360 native viewport, 32x32 tiles, partial tiles allowed at viewport edges. Bounded, player-following, pixel-aligned camera; centered framing for small interiors; UI overlays positioned independently. Character frames 48x64, bottom-center anchor. Asset details belong to the art asset contract. For dialogue overlay behavior and character clearance, see the [approved framing spec in PR #6](https://github.com/bikeboy480-commits/Herencia/blob/8cd14c3b0d6d630173332b011f9481335a9b4001/docs/framing.md#dialogue-overlay).

## D-011 No hardcoded story structure
Accepted. No schema field ties content to acts, chapters or regions. Packs and content use free-form `tags` instead.

## D-012 Ambiguity is structural
Accepted. The engine has no field for the cause of the father's death or whether the dream world is real.

## D-013 Tuning in config
Accepted. Time budget, Lucidity drain, reentry cost, tension thresholds and similar values live in config files, never in code or content.

## D-014 Art asset contract
Accepted in part, rest Proposed. Matt approved the 48x64 character frame, 40 to 48 px visible height, four directions, three walk frames and bottom-center anchor. Proposed by Claude: anchor `[24, 60]`, sheet rows down/left/right/up with columns neutral/step A/step B, walk sequence `1, 0, 2, 0` advancing every 16 px, 20x10 footprint, corner16 autotile layout, layer stack, binary alpha for world art, asset folder layout. Matt decided (2026-12-04) that palette checks apply to sprites and tilesets only for now. Matt decided (2026-12-04) that conversation framing follows a level design rule (talk spots about 6 tiles above a map's bottom edge) with the camera allowed past the map edge as a fallback. Full text: docs/art-asset-contract.md. Camera: `game/scripts/camera/pixel_camera_2d.gd`. Sprites and tilesets are pack documents (kinds `sprites`, `tilesets`) added to schema set 0.1, which is still unreleased.

## D-015 Godot version
Proposed. Godot 4.7.2 stable, pinned in CI. It runs headless in Claude's cloud sandbox and in GitHub Actions. Headless tests: `godot --headless --path game --script res://tests/run_tests.gd`.

## D-016 Texture import
Proposed. Project-wide importer defaults: lossless, no mipmaps, 3D detection off, no premultiplied alpha. Pack PNGs carry no `.import` files and take these defaults at build time. Files under `game/` commit their `.import` and `.uid` files.

## D-017 Field movement
Proposed. `PlayerController` (CharacterBody2D) moves in `_process`, once per rendered frame, with eight-way input normalized to `walk_speed_px_s` from `game/config/tuning.json` (provisional format until T-5). Collision is the sprite footprint. Head-on blocked cardinal moves get corner assist up to `corner_assist_px` (default 10) toward an opening, so near-miss doorways do not snag. Turning in place from rest is supported but off by default (`turn_in_place_ms: 0`). Development runs read packs straight from `content/` and a sibling `herencia-content/content/` checkout; exported builds read only `res://content`. Placeholder map art comes from `GridMapBuilder` until the testing village tileset (C-3) and the TileSet builder (AC-ART-08) exist.

## D-018 Dialogue runtime
Proposed. `DialogueRunner` is a UI-agnostic pull runner: the panel shows `view`, answers with advance, choose or submit. Node effects apply on entering a node, option and accept effects when chosen. An input node without `prompt` keeps the last line on screen. Typed input is matched exactly after normalization; a conservative near-miss (edit distance 1, or 2 for 8+ letters, never across negation, minimal pairs or ñ, one candidate only) returns `unclear`, which routes to clarification and is never accepted. The Python validator still skips `unclear` match tests until it gets the same rule (T-6). Hints are off by default; when on, the lowest tier shows first and each failed attempt reveals the next. Map placement of characters has no content schema yet, so the testing village scene owns its cast table. Engine UI labels (footer controls) are hardcoded stand-ins until a UI strings table exists. Stand-in font: Departure Mono 11 px (SIL OFL 1.1), until C-5.

## D-019 Encounter runtime
Proposed. `EncounterRunner` shares DialogueRunner's interface, so one panel shows both. A turn is one command or one spoken line. `observar` and `escuchar` make the first authored observation for that command not yet made (conditions permitting), then fall back to command responses. Other commands use the first matching response whose conditions hold. Hablar opens typed input matched against intent responses: unclear replies with `on_unclear` and never costs anything; no match applies `on_unmatched`. A turn with no effect shows a neutral notice and costs nothing. `retirarse` without an authored response resolves to the first `withdrew` outcome. Outcome relationship deltas apply once per encounter outcome (synthetic grant), evidence through `unlock_guide`. Meters start and clamp per tuning profile (`encounter_profiles` in `game/config/tuning.json`, provisional until T-5); a `dream` profile wakes the player when lucidity reaches 0. Meters are shown in the panel's name row (tension and mutual understanding; lucidity in dreams; none for nonverbal encounters). Esc leaves without recording an outcome.

## D-020 Audio runtime and placeholder sound
Proposed. Sound follows `docs/sound-direction.md` (Matt's brief). All audio is addressed by cue IDs (`mus.*`, `sfx.*`) in `game/config/audio.json`; code and content never name audio files directly. `AudioDirector` resolves music from context (area cue, replaced by a conversation or encounter override), crossfades changes, resumes a looped cue where it stopped within a window, and ducks music under victory and failure stingers, picked by matching an encounter outcome's `result` against `victory_when` (default: objective achieved). SFX play on a voice pool on the SFX bus with optional pitch jitter. Buses are Master, Music and SFX; volumes are linear and saved in `user://settings.cfg`. Until maps have a content schema, the engine config maps area and dialogue IDs to cues. Every current file is an original placeholder synthesized by `tools/audio/generate_placeholders.py` (no samples). Who composes the final music is Matt's decision; final files replace placeholders by changing `stream` paths only.

## D-022 Android test build and touch controls
Proposed. Mobile is the primary player target (Matt, 2026-12-04); desktop stays the development target. The testing village ships as a debug-signed APK for phone tests.
- Build: `tools/android/build_apk.sh`. `tools/build_content.py` copies only the packs a build profile names into `game/content/` (profile `android_test`: `pueblo_de_pruebas`, `core_art`), refuses any sealed pack, writes `BUILD_MANIFEST.json` and validates strictly. `tools/verify_apk.py` re-checks the exported APK (no sealed pack, packs match the manifest, content validates). Export uses Godot's non-Gradle path (templates plus apksigner), so no Android Studio or Google SDK download is needed; `tools/android/setup_cloud.sh` sets it up on Linux. Architectures arm64-v8a and armeabi-v7a. Package `dev.herencia.pueblodepruebas` (placeholder until a final name).
- Display: 640x360, integer scaling and letterbox unchanged; sensor landscape; immersive fullscreen; mobile renderer Compatibility (OpenGL ES 3). Safe area and letterbox are reported in the menu for device reports (`ScreenMetrics`); on 20:9 phones the bars hold the camera cutout.
- Touch: floating stick in the left part of the screen drives the move actions; "Hablar" button and tap on a character to talk; tap the panel to continue; tap a reply to select it and again to say it; drag or arrow taps scroll replies; footer buttons for hints and leave; menu button (top right) and Android back (leaves a conversation, closes or opens the menu). Keyboard and mouse controls are unchanged; Tab opens the menu on desktop.
- Typed Spanish: the field opens the software keyboard on focus; a short keyboard (top edge at or below y = 240) lifts the whole panel above it; a phone keyboard switches to the compact typing view (T-13): a short panel anchored just above the keyboard with a header row (name, meters, Salir and Pistas buttons), the end of the prompt (as many lines as fit, tap or drag to scroll back), the field with "Decir" and the hint row. Rows give way in this order: extra prompt lines, hint, header. Godot's Android keyboard never uses fullscreen extract mode. Default keyboard type has no autocorrect or suggestions (URL type), so the learner's spelling reaches the matcher; the menu switches to the normal keyboard. A "Decir" button submits besides the keyboard's Done key.
- Text size: Departure Mono stays provisional (C-5 deferred). Two sizes on its 11 px grid: 11 px (two text rows, three reply rows) and 22 px (two text rows, two reply rows, hint in the second row). Larger text paginates and scrolls; the panel never grows above y = 196. Chosen in the menu, saved in `user://ui_settings.cfg`.
- Terrain: `PackTileset` builds the TileSet from the pack `tilesets` document (AC-ART-08). `GridMapBuilder` paints corner16 terrain from the layout (a vertex shows water if any neighbouring cell is water, else dirt; dirt and water stay a cell apart), uses full-cell variants for plain cells, animates water, places decals deterministically, draws tileset trees with their base collision. The release's overhead "canopy" tile reads as a bush, so after the first phone test it stands as a solid, y-sorted prop; a true overhead piece (arch, awning) needs new art. Open water is solid, and shoreline tiles are solid in each quadrant that shows water. Without a tileset it keeps the placeholder art for movement tests.

## D-023 Save system
Proposed. `SaveSystem` (T-11a) writes one JSON file per slot under `user://saves/<namespace>/<slot>.json` (`schemas/save.schema.json`): format and version, namespace, slot, time, game version, play time, pack versions, optional location (area, x, y, facing), the GameState section and one section per later system (`systems`, registered with `register_system`). IDs, versions and numbers only. Writes are atomic (temp file, previous file kept as `.bak`); a damaged slot loads from the backup. Each format version has a one-step upgrade; format 0 is the bare GameState snapshot. On load every ID goes through the loaded packs' manifest `migrations` (renames followed transitively, retired IDs dropped); IDs a loaded namespace no longer defines are dropped, IDs from packs that are not loaded and unclaimed system sections are kept so a re-save loses nothing. A quest saved at a stage its definition lost starts over; grants stop rewards from repeating. Refused: another namespace, a newer format, a newer version of a loaded pack, and a canonical runtime with noncanonical or test_only packs loaded. Reports carry codes, slot names and counts only. The testing village has one manual slot in the menu. Canonical saves (Matt, 2026-12-07): three manual slots plus one autosave slot written on area change and after encounters.

## D-024 Learner model
Proposed. `LearnerModel` (T-11b) keeps learner mastery apart from Understanding, encounter meters, Lucidity and reentry. Targets are formulation, intent and lexical unit IDs; each holds a 0 to 1 score per mastery skill plus counts, last success (play time) and recent contexts. Evidence is typed Spanish only: an accepted answer raises `supported_recall` for the matched formulation, its intent and its `lexicon` units, and `independent_recall` as well when no hint was on screen (the owner sets `hint_visible` on the runner before `submit`). `transfer` grows on success in a dialogue or encounter where the target had not succeeded before; `retention` on success after `retention_gap_s` of play time, never real-world time. A no-match lowers recall only when exactly one intent was possible; unclear never lowers anything. Scores move by `gain` toward 1 and `loss` toward 0 (`learner` in `game/config/tuning.json`, provisional until T-5). `recognition` and `listening` have no evidence source yet (reply options name no intent, no voiced audio). Saved as the `learner` SaveSystem section, IDs mapped through content migrations. `GameState.mastery_scores` is gone; the `mastery` condition reads the model. The testing village's reset clears mastery with the village state.

## D-025 Player Field Guide
Proposed. `FieldGuide` (T-11c) is a UI-agnostic view over Field Guide content and `GameState.guide`. Only discovered entries and unlocked parts show; locked parts appear as counts per layer. The three layers stay separate and nothing hides a part: an original part with unlocked contradicting evidence is marked contested, with supporting evidence supported, possibly both. `supports`, `contradicts` and `based_on` links are shown only between unlocked parts. Illustrations unlock like parts. Manifestations are evaluated on request for world code (`active_manifestations`), never shown as explanations. Parts the player has not opened are marked new until the entry is viewed; the seen set is the `field_guide` save section. Debug summaries carry counts, with sealed entry IDs hashed like the validator. `FieldGuideScreen` (testing village menu, G on desktop): entry list with unlocked/total, page with the layers, drag or PgUp/PgDn to scroll. Its labels (layer titles, topics, categories, markers) are Spanish stand-ins until a UI strings table exists; illustrations are counted, not drawn, until an entry has art. Large text is not applied to the guide yet.

