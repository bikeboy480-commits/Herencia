# Validator

Standalone Python tool. Checks content packs against the JSON Schemas, then runs cross-reference, graph and matching checks. Runs without Godot.

## Usage

```
pip install -r requirements.txt
python tools/validate.py                     # validates content/
python tools/validate.py path/to/packs       # a pack folder or a folder of packs
python tools/validate.py --format json --output reports/validation.json
python tools/validate.py --strict            # warnings also fail
python tools/validate.py --schemas ../herencia/schemas ../herencia-content/content
python tools/validate.py --palette art/palette/herencia-48.json   # default path; skipped if absent
```

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` bad arguments or missing schemas.

## Spoiler safety

- Reports contain IDs, JSON pointers, counts and error codes. They never print content strings: display text, Spanish formulations, lemmas or slot values.
- Schema errors are rebuilt from the schema side; the offending value is never echoed.
- Sealed packs (`"visibility": "sealed"`, canonical only) are redacted by default: pack ID, IDs in that namespace, file names and author-chosen pointer segments become `sealed:<hash>`. Folder names (the content kind) stay visible. `--reveal` disables redaction for content authors working locally.
- A pack whose manifest cannot be read is treated as sealed.
- Tests in `tests/validator/test_spoiler_safety.py` enforce this with a sentinel string.

## Checks

Errors (`E_`) block. Warnings (`W_`) flag likely mistakes.

| Code | Meaning |
|---|---|
| E_JSON | File is not valid UTF-8 JSON |
| E_SCHEMA | Document does not match its schema |
| E_KIND_MISMATCH | Document `kind` does not match its folder |
| E_SCHEMA_VERSION | Unsupported schema version, or document differs from manifest |
| E_PACK_FOLDER | Manifest `id` differs from folder name |
| E_PACK_DUPLICATE | Two packs share an ID |
| E_NAMESPACE_DUPLICATE | Two packs share a namespace |
| E_NAMESPACE | ID or string key outside the pack namespace |
| E_DUPLICATE_ID | ID defined twice across all packs |
| E_DUPLICATE_STRING | String key defined twice for one locale |
| E_DEP_MISSING / E_DEP_VERSION / E_DEP_CYCLE | Dependency not loaded, wrong version, or cyclic |
| E_DEP_CLASSIFICATION | Canonical pack depends on a noncanonical or test_only pack |
| E_REF_MISSING / E_REF_TYPE | Reference to an undefined ID, or to the wrong type |
| E_REF_SCOPE | Reference into a pack that is not a dependency |
| E_REF_RENAMED / E_REF_RETIRED | Reference to an ID listed in migrations |
| E_MIGRATION_TARGET / E_MIGRATION_REDEFINED | Rename target missing, or migrated ID still defined |
| E_LOCAL_MISSING / E_LOCAL_DUPLICATE | Undefined or duplicate node, stage, part, observation or outcome |
| E_CONDITION_CONTEXT | `meter` or `observed` used outside an encounter |
| E_GRANT_DUPLICATE | Grant ID used by more than one effect |
| E_NO_CLARIFICATION | Speech-accepting encounter without `on_unclear` |
| E_COMMAND_UNAVAILABLE | Response or observation uses a command the encounter does not offer |
| E_DEAD_END / E_NO_TERMINAL | Quest stage with no way forward, or quest with no ending |
| E_RANGE | Counter min, max or default inconsistent |
| E_MINIMAL_PAIR | Minimal pair forms differ by more than accents |
| E_INPUT_MENU | An input's `menu` names a node that is not a `choice` (D-045) |
| E_AMBIGUOUS_FORMULATION | Formulations of different intents normalize to the same input, and one loaded pack can see both intents (D-046) |
| E_SLOT | Slot used but not declared, declared but unused, or declared twice; a slot value ID listed twice |
| E_STRING_MISSING / E_STRINGS_TABLE_MISSING | Text key missing from es-MX, or no es-MX table |
| E_STRINGS_LOCALE | Strings file name differs from its locale |
| E_MAP_SHAPE / E_MAP_BOUNDS | Map rows of different widths, or a cell or exit outside the map |
| E_MAP_OBJECT_SPRITE | Map object `sprite` is not a creature or prop sprite, or lacks the named `animation` (default `idle`) (D-054) |
| E_MAP_BLOCKED / E_MAP_OVERLAP | Spawn or placement on a solid cell (terrain or solid authored tile), two unconditional placements on one cell, or a solid object over an unconditional placement |
| E_MATCH_TEST | A match test case got a different intent or result than expected |
| E_WORLD_REALM | World catalog: specimen region or parent region in another realm |
| E_WORLD_MAP_REGION | World catalog: a map listed by two regions |
| E_WORLD_CYCLE | World catalog: region is its own parent |
| E_CURRICULUM_ORDER / E_CURRICULUM_DUPLICATE / E_CURRICULUM_ITEM | Curriculum inventory: duplicate stage order, ref listed twice, competency item not in the inventory |
| E_CRITICAL_GATE | Main-path quest or exit condition reads mastery or the Field Guide, or passes on only some outcomes of an encounter (spec 5.2) |
| E_MAP_REALM | Exit between realms, or a `sleep` destination in the wrong realm |
| E_MAP_TILESET / E_MAP_TILE_SOLID | Map uses tiles (authored `tiles` or an object `tile`) without a tileset, or marks a non-ground tile solid (D-041) |
| E_PALETTE_LOCKED / E_PALETTE_SIZE / E_PALETTE_DUPLICATE | World plan palettes: a section palette changes its base's shadow, stone, ground or structure ramps; more than 64 colours (80 for a section palette with a base, D-066); a colour listed twice (D-055) |
| E_PLAN_ROUTE / E_PLAN_UNPLACED | Route back to its own area; a placed need of a section at status `data` or `approved` has no spot in that section's screens (D-055) |
| E_PAINTED_SIZE / E_PAINTED_ALPHA / E_PAINTED_PALETTE | Painted screen layer not the screen size, ground painting not opaque or other layers with partial alpha (night glow exempt), colours outside the screen's palette (screen, section, then area) (D-055) |
| E_GLOW_HALF / E_GLOW_STRAY / E_GLOW_RAGGED / E_GLOW_PATCHY | Night glow layer breaks the [night light standard](night-light-standard.md): half-lit pixels, lit specks under 3 px, lit shapes with ragged edges, hard jumps in the soft light |
| E_PAINTED_BOUNDS / E_PAINTED_BLOCKED / E_PAINTED_UNREACHABLE | Point outside the screen; spawn, spot or exit not on open ground; spawn, spot or exit that cannot be walked to from the section's first spawn across all its screens (D-055) |
| E_SIGN_FIT / E_SIGN_GLYPH / E_SIGN_INK / E_SIGN_SURFACE / E_SIGN_EMPTY | Painted sign (D-058): letters of the Spanish text fall outside the sign rect in the sign font, a character has no glyph, ink colour outside the screen palette, no pixel of the rect has a `surface` colour, blank text. A sign rect outside the screen is E_PAINTED_BOUNDS; a `read_at` off open ground is E_PAINTED_BLOCKED |
| E_FIRST_LOOK_SIZE / E_FIRST_LOOK_BOUNDS / E_FIRST_LOOK_PATH | First-look shot (D-065): canvas smaller than the 640x360 view, or a light layer not the canvas size; the view at a path key reaches past the canvas; keys do not start at t 0 or run forward, or the shot is over 20 s. The canvas must also be opaque (`E_PAINTED_ALPHA`) and in the screen palette (`E_PAINTED_PALETTE`) |
| E_DOOR_STATE / E_DOOR_EXIT / E_DOOR_SIGN / E_DOOR_IMAGE | Building ledger door (D-062): an open door lacks `interior` or `exit`, a door that is not open names an exit, a `closed_sign` door lacks `sign`; the exit is more than 16 px from the door; the sign is not on the door or has no `read_at`; `open_image` is not the door rect's size |
| E_STAIRS_OFF_GROUND | Stair flight (docs/painted/stairs.md) whose area and mask cover no open ground. An area point outside the screen is E_PAINTED_BOUNDS; a mask not the screen size is E_PAINTED_SIZE |
| E_VIEW_SIZE | Camera view (docs/painted/doors.md "Views") whose `show` is larger than the 640x360 game view |
| E_VIEW_FEET | Camera view whose `area` has no open ground, or whose `show` leaves out open ground in the area |
| E_EXIT_RETURN | Exit into another painted section with no exit of that section leading back, and not marked `one_way` (D-062) |
| E_EXIT_HOURS | Exit with `hours` whose open equals close, with no `closed_sign` on its screen, or whose closed sign has no `read_at`; or a `closed_sign` without hours (D-070) |
| E_CUTOUT_CLOSED | Cutout `while_closed` names no exit with `hours` in its section (D-070) |
| E_SIGN_BOARD | Sign `board` colour outside the palette, or a board sign that also sets `surface` (D-062) |
| E_JOIN_GEOMETRY / E_JOIN_WALK / E_JOIN_LEDGER | Join ledger: screen b not placed where the join and overlap put it; the two walk outlines disagree on more than 8 px of the shared edge; either outline differs from the ledger `walk` (D-055) |
| E_SEAM_PIXELS | Two screens of one section differ anywhere they overlap on the ground painting: screens must be crops of one section canvas (docs/ART_STANDARDS.md 3) |
| E_PROP_LEDGER / E_PROP_SECTION / E_PROP_BOUNDS | Placed prop: owner left as none; section has no painted screens; part of the prop falls outside the section's screens (docs/ART_STANDARDS.md 5) |
| E_PROP_CLIPPED / E_PROP_SCALE / E_PROP_ALPHA / E_PROP_PALETTE | Prop art touches its canvas edge (cut off); trimmed size more than the tolerance off `art/scale/size-table.json`; partial alpha or empty image; colours outside the section palette |
| E_BUILDING_SCALE / E_BUILDING_EDGE / E_BUILDING_BOUNDS / E_BUILDING_ROOF | Building ledger (docs/ART_STANDARDS.md 4): door, window or wall face off the size table by more than its tolerance; the painting shows an edge on under 35% of a door or window rect's outline (not measured from the painting); rect outside the screen or its wall face; roof bottom more than 4 px from the wall top or roof sides more than 8 px past the wall sides |
| E_PROP_DENSITY / E_SPRITE_DENSITY | Prop art or a sprite sheet drawn in 2x2 (or larger) blocks: it was scaled up (mixels). Art is drawn at 1x (T-38) |
| E_PERSON_ON_BUILDING | A person in a section crowd starts, stops or walks onto a building's wall face or roof (screen `buildings` ledger), even where the walk outline is wrong (T-37) |
| E_PROP_FLOATING | Ground prop whose base is more than 12 px from the walk outline, or a roof prop standing on walkable ground |
| E_ROUTINE_STEP / E_ROUTINE_PLACE / E_ROUTINE_PHASE / E_ROUTINE_CLOCK | Routine step with the wrong arguments; unknown place; routine for a part of the day its clock does not have; clock phases out of order (D-057) |
| E_ROUTINE_BOUNDS / E_ROUTINE_BLOCKED / E_ROUTINE_UNREACHABLE | Routine point outside the map or section, not on open ground (a person may stand on a solid painted spot), or not reachable from the person's start (D-057) |
| E_ROUTINE_TARGET / E_ROUTINE_UNSUPPORTED / E_ROUTINE_SPRITE / E_ROUTINE_SPEED | Two crowds on one map or section, or a section without painted screens; a step or creature painted sections do not run yet; person with no sprite; speed 0 with a `go` step (D-057) |
| E_CROWD_TALKABLE | More talkable people can be on one screen than tuning `crowds.max_talkable_per_screen` (start or any point they walk to) (D-057) |
| E_MAP_GROUND / E_MAP_DROP | Legend `speed` or `cover` on solid ground, `drop` on walkable ground; a drop with no open ground where it lands (D-059) |
| E_TRIGGER_LOOP | A repeating `ready` trigger without conditions (D-038) |
| E_STAGE_ACTION | Staging action missing a field its `do` needs (D-039) |
| E_SLOT_VALUE | `accept` slot routing names a slot or value ID the intent's formulations do not have (D-040) |
| E_VOICE_KEY | A dialogue voice file (`assets/audio/voice/<locale>/<key>.ogg`, lower case, `-` and `.` as `_`) names no string key of that locale (docs/painted/talk.md) |
| W_SEAM_PIXELS / W_SEAM_LAYER | Overhead layers of two screens differ where they overlap, or only one screen has one (both draw there, so wires double) |
| W_BUILDING_ROOF | Tile roof whose tiles repeat outside 9 to 16 px across, or with no repeat at all (mark flat roofs `roof_kind: flat`) |
| W_BUILDING_DETAIL / W_BUILDING_LEDGER | A wall face with under 70% of its section's median detail (flatter than its neighbours); a screen of a section at status data or approved with no building ledger |
| W_PAINTED_DENSITY / W_BUILDING_DENSITY | A box of a painting (image, overhead or cutout layer), or a ledger wall face, drawn in 2x2 (or larger) blocks: a scaled part pasted in (T-38) |
| W_PERSON_HIDDEN | A person stops (start, or a `go` followed by `wait`, `work`, `look` or `say`) where a ground prop drawn in front of them covers 60% or more of their body (T-37) |
| W_PROP_KIND | Prop `kind` is not in the size table |
| W_PROP_EDGE | Painted prop misses the edge standard (ART_STANDARDS section 9, D-063): closed near-black outline including the lit top edge, no outline at all, a shadow-side line only 1 px thick, single-pixel speckle inside, soft (anti-aliased) edges, or more than 5 shades per colour family. Papel picado, strings, wires and flags are exempt from the outline test |
| W_PAINTED_EDGE | Ground painting of a room has soft edges (smooth ramps on more than 5% of strong changes; the square is 1 to 2%), speckle (over 8% single pixels; the square is 2 to 4%) or more than 5 shades per colour family (D-063) |
| W_STYLE_AREA / W_STYLE_STALE | An outdoor area, composed at game size, is outside the riverside's limits (line weight and count, blurry edges, stray pixels, shades, detail, shadow, near black) in a way not listed in `art/style/areas.json`: stop until Matt has looked; a listed miss is gone, so its entry can go (D-063, ART_STANDARDS section 9) |
| W_LOOK_MATERIAL / W_LOOK_STALE / W_LOOK_BOX | A measured surface (cobble, fieldstone, river water, cut steps, tree crowns) does not match the one village look; a planned fix has landed, so its entry can go; a box is off its image (D-078, `art/materials/village-look.json`) |
| W_UNREACHABLE | Dialogue node or quest stage unreachable from start |
| W_NO_EXIT | No `end` or `jump` reachable in a dialogue |
| W_CALL_NOT_FRAGMENT | `call` node targets a dialogue not marked `fragment` |
| W_SPEAKER_NOT_PARTICIPANT | Speaker missing from the dialogue's participants |
| W_NONVERBAL_INTENT | Nonverbal encounter responds to an intent |
| W_OUTCOME_UNREACHABLE | Encounter outcome with no `when` that no response resolves to |
| W_NO_WITHDRAW / W_NO_WITHDRAW_OUTCOME | No `retirarse`, or no outcome with safety `withdrew` |
| W_GUIDE_LOCKED | Field Guide entry or part never unlocked by any effect |
| W_DUPLICATE_NUMBER | Two guide entries share a number |
| W_QUEST_NEVER_STARTS | Nothing ever starts a quest |
| W_TERMINAL_HAS_NEXT | Terminal quest stage has transitions |
| W_UNUSED_STATE | Flag or counter never used |
| W_STRING_UNUSED | es-MX string key never referenced |
| W_STRING_NO_EN | canonical pack: es-MX string key with no `en` text (D-050: the tester English switch shows a marker) |
| W_DUPLICATE_FORMULATION | Two formulations of one intent normalize identically |
| W_NEGATION | Negation words and the `negated` flag disagree |
| W_ASSET_MISSING | Referenced asset file not found |
| W_STRAY_FILE | File outside the known pack layout |
| W_DISCOVERY_SPECIMEN | Specimen discovery without a specimen |
| W_CURRICULUM_STATUS / W_CURRICULUM_ORDER / W_CURRICULUM_TIER | Planned ref already defined; target stage before first stage; production target on a receptive item |
| W_ALLY_IS_PARTICIPANT | Encounter ally hint names a participant |
| W_PARTIAL | Unused and unlock checks skipped because of schema errors |
| W_TUNING_PROFILE | Encounter names a tuning profile the engine tuning (`game/config/tuning.json`) does not define |
| W_TIME_KIND | `spend_time` names an activity `kind` with no `reentry.per_hour` rate in the engine tuning; the default rate applies (D-044) |
| W_MAP_SPAWN_OCCUPIED / W_MAP_TREE_CROWN | Spawn shares a cell with a placement, or a tree on the top row has its crown off the map |
| W_MAP_EXIT_BLOCKED | No cell of an exit is walkable, so the player can never take it |
| W_MAP_OBJECT_EMPTY | Map object with no dialogue, encounter, tile or sprite |
| W_ROUTINE_PATH / W_ROUTINE_SIGNAL / W_ROUTINE_REPLY / W_ROUTINE_REQUIRED / W_CROWD_DENSE | Straight painted walk crosses blocked ground (sections: `day` from the start point; other parts from their first stop, D-072); await of a signal nobody in the crowd sends; reply before any await; required contact with an `enter` step; more people start on one screen than tuning `crowds.max_people_per_screen` (D-057) |
| W_MAP_DROP | A drop with no open ground above it, so nobody can take it (D-059) |
| W_TRIGGER_CELL | `cell` on a trigger that is not `step` |
| W_EXIT_NEVER_CLOSED | Exit has a `closed_dialogue` but no conditions |
| W_STAGE_FIELD | Staging action field its `do` ignores |
| W_PLAN_ORDER / W_PLAN_AREA_UNREACHABLE | Area missing from the play order, or no route reaches it from the first area. Checked separately for canonical, noncanonical and test_only packs (D-055) |
| W_PLAN_SECTION_ISOLATED / W_PLAN_LINK_AREA / W_PLAN_NO_SCREENS / W_PLAN_NO_PALETTE | Section without links in a multi-section area, linked to another area's section, at `painted` or later with no screens, or with no palette (D-055) |
| W_SIGN_HIDDEN | More than a quarter of a sign's letter pixels fall on pixels other than its blank face (wires, vines, frame), so the word is hard to read (D-058) |
| W_FIRST_LOOK_LONG / W_FIRST_LOOK_FAST / W_FIRST_LOOK_CUE | First-look shot (D-065) over 12 s; a pan faster than 160 px/s between keys; audio cue not in game/config/audio.json |
| W_WALK_ISLAND / _TRAP / _PINCH / _EXIT / _STAIRS / _SOLID_EMPTY / _SOLID_PUSH / _THROUGH / _ROOF / _WATER / _STALE | Walk path checks on painted sections: unreachable ground, traps, openings under 10 px, exits and stairs without a way on, invisible walls, walking through things or over painted roofs and water (docs/painted/walk-paths.md). Findings kept on purpose are in `art/walk/accepted.json` |
| W_STAIRS_SURFACE | Stair flight `surface` is not a key of the footsteps table in game/config/audio.json (the default footstep plays) |
| W_PAINTED_NO_PALETTE / W_PAINTED_NO_SPAWN / W_PAINTED_LIGHTS / W_PAINTED_UNPLANNED / W_PALETTE_BASE | Painted screen colours not checked, section reachability not checked, more than 8 lights on a screen, spot placement not a need of its section, base palette that is itself a section palette (D-055) |

Art asset codes (E_ASSET_PATH, E_IMAGE_*, E_PALETTE, E_SPRITE_*, E_TILESET_*, E_TILE_*, W_SPRITE_*, W_ASSET_UNUSED) are listed in [art-asset-contract.md](art-asset-contract.md#10-validation-codes). Reports show the palette status (`enforced`, `not_configured`, `invalid`) and per-pack image and audio counts. Pixel colors are never printed.

## Matching normalization

`herencia_validator/normalize.py` is the reference for the runtime matcher: case-folded, punctuation removed, whitespace collapsed, accents stripped except on tokens listed in any `minimal_pairs`, `ñ` always kept. The GDScript matcher must reproduce it; shared test vectors will be added when the runtime matcher exists.

## Match tests

Cases in `match_tests/*.json` run against exact matching after normalization, with every slot value expanded. A case passes when exactly one candidate intent matches (or none, for `no_match`). `unclear` cases are skipped until the fuzzy matcher exists. Counts appear in the pack summary; inputs are never printed.

## Not yet checked

- Full reachability (whether conditions can ever become true).
- Deterministic encounter outcome tests (needs the EncounterRunner).
- Multiple valid paths to an objective (needs condition analysis).
- Encounter outcome coverage against tuning thresholds (needs the tuning config format).

## Art pipeline tools (T-37 to T-39)

These run on art before it is in data (previews, gate ledgers) and on the art catalog, which lives outside the packs. Same codes as the validator where they overlap.

| Tool | Checks |
|---|---|
| `tools/art/people_check.py` | People placed in a preview or ledger, or a section crowd: `E_PERSON_OFF_WALK`, `E_PERSON_ON_BUILDING`, `W_PERSON_HIDDEN`; `--out` overlay at 2x |
| `tools/art/density_check.py` | Mixels in any PNG: whole image for props and sprites, boxes for paintings; `--out` overlay |
| `tools/art/material_check.py` | Leftover pixels of an older painting inside a scripted material (village sidewalk): `W_MATERIAL_DEBRIS` boxes. Review aid, run on the section's sidewalk bands with `--box` |
| `tools/art/catalog_check.py` | Art catalog files: `E_CATALOG_SCHEMA`, `E_CATALOG_DUPLICATE`, `E_CATALOG_PROVENANCE` / `W_CATALOG_PROVENANCE`, `W_CATALOG_BUDGET`, `W_CATALOG_LEGACY`, `W_CATALOG_SOURCE`; `--spend` per section ([art-catalog.md](art-catalog.md)) |

