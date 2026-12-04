# Project status

Last updated: 2026-12-04

## Build order

| Step | Item | Status |
|---|---|---|
| 1 | Repo skeleton and pack manifest format | In review |
| 2 | Schemas: dialogue, encounters, lexicon, Field Guide, quests | In review |
| 3 | Validator with spoiler-safe reports | In review (86 tests) |
| 4 | Sample Pueblo de Pruebas pack | In review |
| 5 | Content Authoring Specification v0.1 | Next, once steps 1 to 4 merge |

## Acceptance criteria for deferred checks

See [docs/acceptance-criteria.md](docs/acceptance-criteria.md). Each deferred check is a requirement of the system that will make it possible.

## Open technical items

- Godot is not installed in Claude's cloud sandbox. Headless Godot tests (import, load, run) are untested. Options: install a Godot binary in CI, or run on Matt's machine.
- `game/project.godot` is hand-written and has not been opened in the editor yet.
- Tuning config format (time budget, Lucidity, reentry, tension thresholds) is not defined yet. Encounters reference a tuning profile by name only.
- The GDScript matcher must reproduce `normalize.py`; shared test vectors are pending.
- `herencia-content` is empty. Its pack layout should mirror `content/` here.

## Open decisions (Matt)

- Names (protagonist, partner, town), platform, age rating, act and chapter numbering. None of these are hardcoded.

## Waiting on others

- Nothing. ChatGPT's section 12 arrived on 2026-12-04 and is reconciled (DECISIONS.md D-004, docs/schemas.md).
