# Grocery interior: empty shell and standalone assets

This package supersedes the first grocery pixel delivery. The approved full-room painting was used as the reference for a clean architectural shell with a Saltillo clay-tile floor and separate transparent assets.

## Files

- `grocery_empty_painting.png`: 1112 × 1415 painted walls, doorways, patio glimpse and tile floor; no merchandise or furnishings.
- `grocery_empty_pixel.png`: 352 × 448 palette-locked native-size shell.
- `standalone_paintings/`: 21 separate transparent painted assets, trimmed and cleaned.
- `pixel_assets/`: the same 21 assets at native-size placements, village palette only, with alpha 0 or 255.
- `placements.json`: addition order and x, y, width, height for each native pixel asset.
- `stages/`: `00_empty.png` through `21_street_gate_right.png`; each image adds exactly one asset to the preceding image.
- `grocery_build_sequence.gif`: animated one-by-one placement preview.
- `grocery_assembled_painting.png` and `grocery_assembled_pixel.png`: assembled previews, with a 2× nearest-neighbor pixel preview.

The package is ready for compositing from the empty shell, standalone PNGs, and `placements.json`. The workspace also contains `rebuild_from_standalones.py` and the source crops used to prepare these exports.

The extraction process repainted some object details while isolating them from the full scene. The high-resolution standalones and pixel assets are aligned by `placements.json`; the latter have hard transparent edges for game use.
