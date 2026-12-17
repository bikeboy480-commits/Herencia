# Herencia grocery: native game art

This export uses the approved grocery composition and the later Saltillo-floor direction. All runtime PNGs are 352 × 448 or trimmed native-size sprites at 1x. `grocery_preview_2x.png` is a nearest-neighbor review image; the high-resolution painted sources remain in `../rebuild/standalone_paintings/`.

## Runtime layers

1. `grocery_background.png`: opaque RGBA room with wall-fixed stock, patio details, curtain, calendar and devotional shelf.
2. `props/*.png` plus `placements.json`: twelve trimmed floor fixtures, including the corrected counter and open street gates.
3. `grocery_overhead.png`: hanging goods, bulb and two clip strings on full-size opaque magenta `#ff00ff`.

`standalone_assets/` contains all 23 native-size transparent pieces, including wall-fixed and overhead items. `asset_manifest.json` gives every piece's layer and placement. `grocery_complete.png` is an assembled review image, not a runtime layer.

## Validation

`validation_report.json` records the available checks. The 23 standalones and background pass the shared D-063 edge measurements. The native PNGs use the supplied 62-color village palette; sprites have binary alpha and no transparent padding. Compositing the background, props and magenta-keyed overhead reconstructs `grocery_complete.png` exactly.

Remaining integration checks: the approved broad counter leaves the floorplan's original owner dot inside the fixture, the village palette needs registration in the target pack, and the standalone `tools/art/edge_check.py` entrypoint was not present in this checkout. Review these before engine import.
