# tools/

Standalone tooling that runs without Godot.

- `validate.py`: content validator entry point. See [docs/validator.md](../docs/validator.md).
- `validator/herencia_validator/`: validator package (Python 3.11+, `jsonschema`, `Pillow`).
- `art/terrain_template.py`: writes a corner16 autotile guide image. See [docs/art-asset-contract.md](../docs/art-asset-contract.md).
- `audio/generate_placeholders.py`: synthesizes the placeholder music and SFX in `game/assets/audio/placeholder/` (needs numpy and ffmpeg). See [docs/sound-direction.md](../docs/sound-direction.md).
- `audio/import_music.py`: turns finished music files (for example Suno downloads) named by cue ID into looped, leveled OGG cues and updates `game/config/audio.json`. See docs/sound-direction.md.
