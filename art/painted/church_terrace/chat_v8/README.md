# Herencia — Church terrace expanded composition / layer handoff

**Status:** approved composition, registered art handoff for Claude's Placer and in-game review. No changes to narrative or engine data.

## Import

- **2440 × 2230 at 2×**, equivalent to 1220 × 1115 native. This differs from the 1312 × 1199 artistic approval image because keeping the old church's actual 986 × 1000 2× footprint requires a larger export raster. The preview framing is retained; use nearest-neighbor, no filtering. All new artwork is nearest mapped to the supplied village palette; church and grotto gate are original unchanged RGBA art.
- Place `layers/ground.png` at (0,0). Read `registration.json`: cropped transparent layers have upper-left **origin_2x**, dimensions, and both global and local base points. Divide all units by two in the native scene. Back-to-front order reconstructs the composition exactly. Render `composition-2x.png` as placement QA, not as a second ground plate.
- Use same scene fixed world-scale reference as the legacy church sprite. Church and tower are split visible cuts with exact original pixels. Do not move them relative to one another.
- Grotto threshold is **(406,1622)** 2×; three gate PNGs are the actual VM-03 v3 gate arch and two open metal leaves. Connect threshold to the separate grotto area. A shrine glimpse is retained in the ground backing as part of permanent setting; the deep grotto is not baked into the terrace.
- Front stairs are anchored via `front_stair_top_center_2x`, `front_stair_foot_center_2x` and span. Register its foot against the square stair in the Placer; retain actual existing collision/transition measurements. The expanded review is a new footprint, so don't shrink the entire painting to the former terrace canvas.
- Lookout is a rounded stone bastion attached to a planted hillside. Front and rear balustrade have separate layers. Use rear rail behind player and front rail in foreground. The shade tree trunk and canopy are separate; fade canopy when appropriate. Rooted slope vegetation, distant clouds/forest and permanent planted beds remain terrain.
- Ground includes fixed walls, stair flights, channel, catch pila, iron covered drain, atrial cross, fixed fountain and planted beds. Vendor stall inventory is attached to that stall; freestanding candles/stool, benches and pots are separate transparent props. Window boxes are part of facades.
- East hillside buildings that extend out of frame are visible-only scene-bound cuts; avoid using them as reusable standalone complete houses. Occlusion-hidden areas behind freestanding props are approximate reconstructed backing, and some foreground foliage silhouettes are visible-source cuts. Minor cut-edge cleanup may be needed if moving assets far from the provided positions.
- `review/walk-guide-2x.png` is a conservative visual route guide only, not a validated navigation/collision mask. Use Claude's Blender layout and engine collision data as authoritative. The named terrace-v8-labelled-2x file itself was not available here; the earlier supplied labelled Blender view and approved painting governed composition. This handoff does not assert collision-fit against v8.

## Package contents

- 37 registered PNGs: ground + transparent church, tower, houses, three gate pieces, two balustrade pieces, orchard trees, shade tree trunk/canopy, benches, freestanding planters, stall and candle stool.
- `registration.json` placement manifest, `validation.txt` independent asset checks.
- `composition-2x.png` exact registered reassembly; `review/` native-size, approval-size, gameplay and enlarged review images.
- `source/` contains the revised non-pixel source, approved pixel review and clean backing render. These are reference files only, not engine import assets.

Checks passed: binary alpha, 2x native pixel cells, even placement/dimensions, bounds, opaque reassembly, pixel-exact complete locked church and all three grotto gate pieces, and exact reassembly of the final composition from the PNGs. Visual review at native and 3x completed. D-063 repository checker and Godot/Placer integration were not available in this environment; run them in-engine before marking accepted.
