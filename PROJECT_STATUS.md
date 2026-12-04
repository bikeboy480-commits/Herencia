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

## Art pipeline

- Art asset contract, viewport and camera, asset validation: in review (130 validator tests, 16 Godot tests). See docs/art-asset-contract.md.

## Open technical items

- Godot 4.7.2 runs headless in the sandbox and in CI (import plus GDScript tests). The editor UI has not been opened on Matt's machine yet.
- Art deferred acceptance criteria AC-ART-01 to AC-ART-12 are listed in docs/art-asset-contract.md.
- Tuning config format (time budget, Lucidity, reentry, tension thresholds) is not defined yet. Encounters reference a tuning profile by name only.
- The GDScript matcher must reproduce `normalize.py`; shared test vectors are pending.
- `herencia-content` is empty. Its pack layout should mirror `content/` here.

## Open decisions (Matt)

- Names (protagonist, partner, town), platform, age rating, act and chapter numbering. None of these are hardcoded.

## Waiting on others

- ChatGPT: Herencia-48 palette hex values (`art/palette/herencia-48.json`), protagonist walking sheet, testing village tileset.

- Nothing. ChatGPT's section 12 arrived on 2026-12-04 and is reconciled (DECISIONS.md D-004, docs/schemas.md).
