# VM-03 Grotto layer pack

The approved garden with the shrine is split into 14 registered PNGs at **160 × 176 native pixels**. The gate is represented by the masonry arch and two inward-open iron leaves. The rear shrine includes its niche, statue and three candles in one PNG.

## Assemble the scene

- Import the PNGs under `layers/` at **1×**, with nearest-neighbor texture filtering. All canvases share the same top-left origin. Place them at `(0, 0)` in the order in `registration.json` to reproduce `composition-1x.png` exactly. `composition-2x.png` is for review.
- The setting and ground layer holds the continuous retaining wall, vines and the painted church-side context. The bench, planting beds, guava and orange tree pieces, front wall, arch, gate leaves, and foreground bougainvillea have independent layers. The trunk and canopy of each tree share a foot anchor. `visible_bounds_xywh` can be used to crop transparent margins if the origin is offset by the crop coordinates.
- Keep the rear shrine on the wall with a separate approach marker at `(103, 107)` if an interaction is needed. The existing art includes fixed candlelight. The leaves represent the open pose and can be offset or hidden independently. Use the arch, wall and foreground vine for entrance occlusion. Keep the canopies above the player as needed while the trunk and bench use their foot anchors.

## Place the entrance

- The proposed game-view threshold is **(694, −500)** at church-platform grade **+2.5 m**, at the end of the existing west-atrio approach behind the bell tower. Align that point to the preview’s local threshold **(102, 149)**. The model-based gate span is **x669–719** at that threshold. The Blender geometry is from [Herencia PR #137](https://github.com/bikeboy480-commits/Herencia/pull/137), commit `434964f`.
- `vm03-fit-plan.png` gives the footprint and existing outside fork to the climbing lane. Keep the open route at garden grade and use the modeled retaining wall, planter footprints and jambs for collision. `walk-mask-1x.png` is a local walk guide inside the preview. White denotes suggested walkable ground. `walk-review-4x.png` marks the approach, threshold, entry and rear viewing point.
- The fitted painting foreshortens the scene differently from the Blender floor plan. Use the threshold for image registration and the fit plan for the actual footprint. Verify player feet clearance and occlusion at the arch in Godot before locking collision.

## Source and checks

The visible cuts come from the approved shrine composition. Paving and vine texture under the cut objects were filled from neighboring approved pixels. The painted overlaps are cut for the registered arrangement. `validation.txt` records the exact reconstruction, mask connectivity, alpha and palette checks.

[Garden source render](https://chatgpt.com/library?file_id=libfile_fde3_f-d768b1f51eec819189f57dafd129a047_723b9afa227c8191883c75a4a3fa997c&account_id=personal) · [Shrine source render](https://chatgpt.com/library?file_id=libfile_fde3_f-18adba5bccf48191968c87edab15d7d8_723b9afa227c8191883c75a4a3fa997c&account_id=personal)
