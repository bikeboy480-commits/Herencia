# HERENCIA — Farmacia readability revision

This is a focused update to the approved 304 × 224 native dress-up kit (same camera, geometry, origin and approved village palette). Install the following two replacement files at their existing paths:

- `farmacia_background.png` — revised merchandise on the five shelves and selected top-stock zones in the right-hand section. More organized groups of medicine boxes, amber and white bottles, bandages and pharmacy containers. All background pixels outside the stock masks are identical to the previous kit.
- `props/counter_stocked.png` — revised four glass display panes. The counter outline, physical footprint, alpha mask, countertop, register, lollipop jar, vitamin rack and pressure cuff are unchanged. Native dimensions remain 162 × 46, placement x127 y112 and contact base x127 y134, 162 × 24.

The existing `placements.json`, `farmacia_overhead.png` and five other props are included byte-for-byte unchanged for a complete drop-in kit. No collision, interaction, occlusion, geometry or dialogue changes are intended. Preserve nearest-neighbor texture filtering and the current pharmacist talk spot, render order and collision plan. Do not install the non-production source bundle as game layers.

Visual review: native 1x, nearest 3x and a side-by-side comparison of the original with the new composite. Comparative pixel-transition counts in the same native crops, using an RGB Euclidean contrast of at least 80 for strong boundaries:

| Region | All adjacent unequal colors before → after | Strong boundaries before → after |
|---|---:|---:|
| Rear shelves, x124–285 y25–86 | 12,409 → 10,447 (15.8% fewer) | 6,289 → 5,672 (9.8% fewer) |
| Glass recess, local x4–157 y30–41 | 2,198 → 1,818 (17.3% fewer) | 935 → 801 (14.3% fewer) |

These counts are diagnostics, not a readability threshold. No gameplay integration or live-camera testing was performed; Matt's in-game review is the next gate. All eight exported art files and the reconstructed native composite pass D-063; see VALIDATION.txt.
