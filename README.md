# Herencia

A single-player, 16-bit-style JRPG that teaches practical Mexican Spanish. Built in Godot 4 with GDScript.

This repository holds the engine, schemas, validator, sandbox content and technical specs. It is spoiler-free by policy. Canonical and sealed narrative content lives in the separate `herencia-content` repository and is merged at build time.

## Layout

| Path | Purpose |
|---|---|
| `game/` | Godot 4 project (engine code, scenes, runtime systems) |
| `content/` | Content packs, one folder per pack (`content/<pack_id>/`) |
| `schemas/` | JSON Schemas for manifests and content documents |
| `tools/` | Standalone tooling, including the Python validator |
| `tests/` | Validator tests and fixtures (placeholder IDs only) |
| `docs/` | Technical reference (pack format, schemas, validator) |

## Project documents

- [Art production handbook and Visual Reference Library](https://github.com/bikeboy480-commits/herencia-content/blob/main/ART_DIRECTION.md) (private content repository)
- [PROJECT_STATUS.md](PROJECT_STATUS.md): where things stand and what is next
- [DECISIONS.md](DECISIONS.md): technical decisions and their reasons
- [COLLABORATION.md](COLLABORATION.md): roles, workflow and spoiler rules
- [docs/team-roles.md](docs/team-roles.md): authoritative specialist charter (plot, world, curriculum, critique, art, dialogue and encounters, Headquarters, technical) and production gates
- [CHANGELOG.md](CHANGELOG.md): notable changes
- [DEVNOTES.md](DEVNOTES.md): what changed and why, in plain words
- [LESSONS.md](LESSONS.md): mistakes, wins and how systems work, with an index
- [docs/content-authoring-spec.md](docs/content-authoring-spec.md): Content Authoring Specification v0.1 (start here to author content)
- [docs/storyboard-vocabulary.md](docs/storyboard-vocabulary.md): engine terms and the per-beat record for storyboards (HQ-09)
- [docs/pack-format.md](docs/pack-format.md): content pack layout and manifest
- [docs/schemas.md](docs/schemas.md): schema reference
- [docs/validator.md](docs/validator.md): validator usage and check codes
- [docs/art-asset-contract.md](docs/art-asset-contract.md): sprite, tile, camera and asset rules
- [docs/character-art-recipe.md](docs/character-art-recipe.md): how to make townsfolk sprites with PixelLab
- [docs/art-review.md](docs/art-review.md): art quality metrics, rating calibration and spoiler-safe review of sealed art

## Requirements

- Godot 4.7.2 for the game. Runs headless in CI.
- Python 3.11 or newer with `jsonschema` and `Pillow` for the validator.

## Quick start

```
pip install -r requirements.txt
python -m pytest -q
python tools/validate.py
```

## Spoiler policy (short version)

No plot, hidden content, encounter solutions or narrative text in code, docs, commit messages, PRs or tool output. Tools report IDs, counts and errors only. See [COLLABORATION.md](COLLABORATION.md).
