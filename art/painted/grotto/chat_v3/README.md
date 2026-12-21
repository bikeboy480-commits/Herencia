# Herencia VM-03 Grotto

This pack gives Claude the full Shaded Rear grotto stack with the wall-top stream and the two additional trees. The 16 layer PNGs share the same upper-left origin on an 840 × 1540 canvas at exact 2×. Use integer nearest-neighbor conversion and the existing VM-03 placement.

## Assemble the scene

Use the draw order and contact points in `registration.json`. `composition-2x.png` is the reference for the fully assembled art with both trees and the closed grate visible.

| Layer | Placement and behavior |
| --- | --- |
| `layers/lane-water-channel.png` | Place immediately above `ground.png`, behind the shrine, exposed roots and vegetation. This is static background scenery. The water reaches the left edge at y1310–1329 in 2× coordinates. Its outlet belongs to the terrace. |
| `layers/tree-back-corner.png` | Draw after `overhead.png`. Root contact is (754, 682). Use an independent drawable and fade its alpha when the canopy covers the player. |
| `layers/tree-left-fig.png` | Draw above the back corner tree. Root contact is (266, 897). Keep it on an independent drawable. |

Use the supplied walk mask as the existing placement guide. Review the two gate openings, the back-tree fade and the independent cave grate in the game scene. Continue using the existing story flag and barrier behavior for the grate.

## Source and checks

The channel comes from Matt’s approved `herencia-grotto-stone-channel.png`. The two trees use the existing painterly tree sources and registered silhouettes, with native-size edge and shade cleanup. See `validation.txt` for the import, reconstruction and edge checks.
