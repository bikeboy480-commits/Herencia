# tools/

Standalone tooling that runs without Godot.

- `board/`: Matt's status board, four columns live from GitHub (`Start-Board.bat`, needs `HERENCIA_GH_TOKEN`). Cards live in [status/board.json](../status/board.json); a card whose PRs all merge moves to Done by itself. Keep that file current when work needs Matt, starts, or lands.
- `validate.py`: content validator entry point. See [docs/validator.md](../docs/validator.md).
- `reachability.py`: stage checkpoint reachability (D-043): per declared story state, are the listed targets and the safe return point reachable. IDs and codes only, sealed IDs hashed. See spec section 7.12.
- `feasibility.py`: content counts per category against a target budget, counts only. See [docs/feasibility.md](../docs/feasibility.md).
- `validator/herencia_validator/`: validator package (Python 3.11+, `jsonschema`, `Pillow`).
- `godot/capture_scenes.gd`: 1x captures of objects, authored tiles and the readable view on the test fixture map.
- `art/terrain_template.py`: writes a corner16 autotile guide image. See [docs/art-asset-contract.md](../docs/art-asset-contract.md).
- `audio/generate_placeholders.py`: synthesizes the placeholder music and SFX in `game/assets/audio/placeholder/` (needs numpy and ffmpeg). See [docs/sound-direction.md](../docs/sound-direction.md).
