# Project status

Last updated: 2026-12-04

## Build order

| Step | Item | Status |
|---|---|---|
| 1 | Repo skeleton and pack manifest format | In review |
| 2 | Schemas: dialogue, encounters, lexicon, Field Guide, quests | In review |
| 3 | Validator with spoiler-safe reports | In review (74 tests) |
| 4 | Sample Pueblo de Pruebas pack | Next |
| 5 | Content Authoring Specification v0.1 | Blocked on steps 2 to 4 |

## Open technical items

- Godot is not installed in Claude's cloud sandbox. Headless Godot tests (import, load, run) are untested. Options: install a Godot binary in CI, or run on Matt's machine.
- `game/project.godot` is hand-written and has not been opened in the editor yet.
- Tuning config format (time budget, Lucidity, reentry, tension thresholds) is not defined yet. Encounters reference a tuning profile by name only.
- The GDScript matcher must reproduce `normalize.py`; shared test vectors are pending.
- `herencia-content` is empty. Its pack layout should mirror `content/` here.

## Open decisions (Matt)

- Screen framing: 640x360 internal resolution with 32px tiles gives 11.25 rows. Configurable; see DECISIONS.md D-010.
- Names (protagonist, partner, town), platform, age rating, act and chapter numbering. None of these are hardcoded.

## Waiting on others

- ChatGPT's last handoff message was cut off in section 12 ("Content classification distinguishin..."). Anything about content classification is unconfirmed until the rest arrives. Current assumption: pack `kind` (canonical, sandbox, test) plus a `sealed` flag. See DECISIONS.md D-004.
