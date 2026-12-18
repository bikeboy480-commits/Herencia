# Herencia climbing lane

Art handoff for the VM area `climbing_lane`. All scene and mask files share a 2112 × 2176 canvas, at 2×, with the origin at the top left.

## Composition

Composite `ground.png`, `church-context.png`, `houses/01-*.png` through `houses/14-*.png` in filename order, then `overhead.png`. This reproduces `climbing-lane-2x.png`. Ground includes the retaining wall, continuous water channel, two branches and the shaded grotto slot. The separately painted grotto can be placed in that slot. The church flank is isolated on its own layer for alignment with the existing terrace art.

On the lower branch the cobbles continue left toward the back gardens. The upper branch ends at the dirt shoulder. Both branches pass behind the corner-house artwork at their mouths. The walk mask follows the ground through that occlusion. Sort the player against the house footprint when visible on these routes, using the engine's existing depth rules.

House PNGs contain the projected façades and roof outlines. Hidden wall and roof sections use finishes sampled from each house. The lowest left-edge house and uppermost indigo house meet the canvas boundary. Attached lamps, awnings and stoop details travel with their houses. Suspended laundry and cables are on the overhead layer.

## Registration

| Point | X | Y |
| --- | ---: | ---: |
| Atrio connection | 1252 | 2136 |
| Lower branch mouth | 1320 | 1480 |
| Upper branch mouth | 1555 | 845 |
| Top landing | 1880 | 320 |

`walk-mask.png` uses white for the traversable corridor. `stairs-mask.png` uses white on the nine stair flights. Black is off in both masks. The water channel, tall retaining wall and shaded grotto slot are outside the walk mask.

Local checks cover dimensions, binary masks and alpha, connectivity, all four anchors, and exact PNG-stack reconstruction. Engine depth sorting and movement still need a playtest at the branch mouths and the atrio seam.
