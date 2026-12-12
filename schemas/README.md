# schemas/

JSON Schema (draft 2020-12) for schema set `0.1`.

| File | Validates |
|---|---|
| `pack-manifest.schema.json` | `content/<pack>/manifest.json` |
| `common.schema.json` | Shared definitions: IDs, text keys, conditions, effects, enums |
| `state.schema.json` | `state/*.json` flags and counters |
| `maps.schema.json` | `maps/*.json` areas: terrain, spawns, exits, character placements |
| `world.schema.json` | `world/*.json` world catalog intake (planning, not read by the engine) |
| `world-plan.schema.json` | `world_plan/*.json` areas, routes, palettes, sections and join ledger (planning, not read by the engine). See docs/world-planning-workflow.md |
| `painted.schema.json` | `painted/*.json` painted screens: layers, walk outline, solids, lights, spots, spawns, exits |
| `routines.schema.json` | `routines/*.json` clocks and crowds: people and creatures on a map or painted section and their daily routines (D-057). See docs/routines.md |
| `curriculum.schema.json` | `curriculum/*.json` curriculum inventory intake (planning, not read by the engine) |
| `save.schema.json` | Save files written by the engine (`user://saves/`), not content. See D-023 |
| `characters.schema.json` | `characters/*.json` |
| `strings.schema.json` | `strings/<locale>.json` |
| `dialogue.schema.json` | `dialogue/*.json` |
| `encounters.schema.json` | `encounters/*.json` |
| `lexicon.schema.json` | `lexicon/*.json` |
| `field-guide.schema.json` | `field_guide/*.json` |
| `quests.schema.json` | `quests/*.json` |
| `match-tests.schema.json` | `match_tests/*.json` deterministic intent-matching cases |

Refs between files are relative (`common.schema.json#/$defs/id`) so editors resolve them from disk. Content files may set `"$schema"` to a relative path for editor support.

JSON Schema covers shape only. Cross-references, graph checks and Spanish matching rules are enforced by the validator. See [docs/schemas.md](../docs/schemas.md).
