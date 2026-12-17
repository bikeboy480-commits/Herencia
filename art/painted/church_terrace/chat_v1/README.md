# HERENCIA — Church atrio | Layer handoff

## Integration
- composition-2x.png is the revised complete painting, exactly 1376 × 1472 pixels.
- ground.png is a clean full-canvas terrain plate (transparent in non-ground areas). Concealed paving is reconstructed from approved cobbles. It contains no buildings, props, or intentionally baked cast shadows.
- backdrop.png holds the remaining registered static hillside/background and is transparent under separate fixed scenery.
- surface-registration.png is the fixed original visible paving/edge-detail overlay over the reconstructed ground. Preserve it for the exact scene reconstruction. When relocating a prop, use the clean ground plate around its former location and review/remove associated detail and shadow pixels. This layer is not a movable object.
- shadows.png is a separate full-canvas original visible shadow/detail overlay, not baked into the clean ground.
- overhead.png is intentionally transparent: there is no independent hanging decoration in this terrace. The vendor canopies are integral vendor assets; square-side wire fragments remain in the locked adjacent strip.
- assets/ contains 30 individually registered cropped PNG pieces. placement.json and placement.csv give each top-left x,y, dimensions, z-order, full-canvas base point, sprite-local base point, and fixed/movable classification. All numbers are in the supplied 2× pixels. Divide positions and dimensions by two exactly once for native 688 × 736 placement, using nearest-neighbor texture filtering.
- walk-mask.png: white = intended walkable foot-contact surface, black = nonwalkable. Treat as an art-side collision proposal, not engine-validated navigation. Character clearance/y-sort remain to be checked in-game.
- walkability-preview.png and preview-with-square.png are review-only, never game assets. The latter shows Matt's square screenshot under the revised terrace for alignment.
- reference/ holds the approved artistic render, previous pixel composition, original locked church/edge, and village palette; do not import as new game assets.

## Revised geometry (2×, half-open pixel ranges)
| Component | Bounds | Clear width |
| --- | --- | ---: |
| West stair flight | x40–196, y320–1044 | 156 px |
| East stair flight | x1196–1376, y438–1108 | 180 px |
| Front entrance / broad landing | x466–832, y1348–1472 | 366 px |

Both side flights have straight horizontal treads and constant width. They reuse the existing stone texture at its original pixel scale. The front entrance matches the existing broad square staircase. The original stone posts were moved outward (slightly narrowed to avoid covering the nearby bench) and the narrow iron leaves removed. Only the authorized x466–832 portion of the original bottom strip was repainted with the existing pale square-landing treatment; all remaining strip pixels and the entire locked church remain unchanged. West lane's top is a proposed future rear access/transition, not an implemented new map.

## Validation
validation.json records exact reassembly from the saved layer files (zero differing pixels), binary alpha, exact 2× grid, original church pixel preservation, unmodified bottom strip outside the authorized entrance, palette adherence for the terrace, and connected walk-mask checks. No Godot runtime testing or source repository changes were performed.

## Completion / limits
The source was an accepted flattened scene. Foreground props are individually hand-traced; integrated merchandise, votives, canopy frames and flowers stay grouped with their stand or shrine. Hidden portions behind overlapping assets have plausible reconstructed material where possible; those inferred pixels are flagged in the manifest. Static edge-cropped houses, walls, gardens and tree retain natural scene boundaries rather than inventing unseen off-canvas architecture. Therefore the registered composition is exact, but not every background fragment is a full independent all-sided reusable building or tree sprite. Minor contour/occlusion and registration-overlay edge detail may need review during integration, particularly if relocating props. This is an art handoff, not an already-tested Godot build.
