# tools/

Standalone tooling that runs without Godot.

- `validate.py`: content validator entry point. See [docs/validator.md](../docs/validator.md).
- `feasibility.py`: content counts per category against a target budget, counts only. See [docs/feasibility.md](../docs/feasibility.md).
- `validator/herencia_validator/`: validator package (Python 3.11+, `jsonschema`, `Pillow`).
- `art/terrain_template.py`: writes a corner16 autotile guide image. See [docs/art-asset-contract.md](../docs/art-asset-contract.md).
- `audio/generate_placeholders.py`: synthesizes the placeholder music and SFX in `game/assets/audio/placeholder/` (needs numpy and ffmpeg). See [docs/sound-direction.md](../docs/sound-direction.md).
