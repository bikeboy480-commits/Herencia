# Riverside West game art handoff

All PNGs are full canvas at **2144 × 1408 px** (2×); place them at `(0, 0)` and
use nearest-neighbor filtering. The logical art grid is 1072 × 704 px. Use
`registration.json` for the exact back-to-front assembly order. The stack
reproduces `composition-2x.png` pixel for pixel.

`ground.png` contains the walk, wall, shore, river, alleys, gardens, lot and
south bank. Hidden areas beneath separated objects use an inferred terrain
plate. Each `house-*.png`, `juice-stand.png`, and `sabino-tree.png` has binary
alpha on the full canvas. Occluded portions of individual cutouts have inferred
material fill; the approved assembled view does not expose that fill.

`overhead.png` carries the central sabino crown. Rooftop laundry and lines stay
with their registered houses. The smaller edge trees stay in the fixed ground
scenery. `scene-figures.png` carries the illustrated people and dog as placement
reference; replace or animate them separately if needed for gameplay.

`walk-mask.png` and `stairs-mask.png` are single-channel 0/255 images. White in
the first denotes the connected traversal route through both callejones, the
riverside walk, hangout, central steps and shore. White in the second marks the
three stair flights and is a subset of the walk mask. The route squeezes behind
the bank-side houses and should be checked with the player collider and house
occlusion in the engine. `movement-review.png` overlays the masks in green and
amber for inspection.

The layer pack does not edit a Godot scene or collision shapes.
