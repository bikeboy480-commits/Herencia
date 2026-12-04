# Changelog

Format follows Keep a Changelog. Versions refer to the schema and tooling set.

## [Unreleased]

### Added
- Repository skeleton, project documents and Godot project placeholder.
- Pack manifest schema and pack format reference.
- JSON Schemas (v0.1) for state, characters, strings, dialogue, lexicon, encounters, Field Guide and quests.
- Section 12 support: manifest `classification` and `visibility`, dialogue fragments and `call` nodes, optional hints, line variants, audio refs, `match_tests` run by the validator.
- Standalone Python validator with spoiler-safe text and JSON reports, sealed-pack redaction, tests and CI.
- Art asset contract v0.1 (docs/art-asset-contract.md): sprite sheet layout, anchors, footprint, animation timing, corner16 autotiling, layer order, import settings, naming.
- `sprites` and `tilesets` schemas; characters may reference a field sprite.
- Validator art checks with Pillow: asset naming, PNG format, size, binary alpha, master palette, sprite sheet and tileset geometry.
- Godot: importer defaults, `PixelCamera2D`, corner16 terrain helper, headless GDScript tests and a CI job on Godot 4.7.2.

- Herencia-48 master palette (`art/palette/herencia-48.json`), enforced for sprites and tilesets. Camera clear color #191D27.

### Changed
- Asset paths now use category folders (`assets/sprites/...`, `assets/portraits/...`, `assets/guide/...`, `assets/audio/<type>/...`).
- `.import` files are committed for `game/`; only pack imports are ignored.
