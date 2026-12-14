# Herencia — grocery reusable prop candidates

17 separate, transparent PNGs extracted from the finished grocery painting in engine PR #85. This is a candidate source-art kit, not a replacement for the room's existing baked ground and overhead layers. No gameplay changes or new image generations.

- **Native scale:** 26 px/m; 45 px adult; 1 art pixel = 1 game pixel. Use nearest-neighbor sampling and the approved `village_painted` palette.
- **Files:** Each prop is an RGBA PNG with binary alpha and a 2 px transparent margin. `prop-candidates.json` records visible size, full canvas, anchor, attachment layer and origin in the original room. `preview.png` is a labeled inspection sheet, not runtime artwork.
- **Floor/wall props:** Anchor at bottom center of the visible base, coordinates in the padded PNG (inclusive last visible row). Shelf modules are south-facing wall units, not freestanding fixtures.
- **Countertop props:** Anchor at bottom center on the support surface; do not give them floor collision or stack them over the already-stocked counter. The stocked counter is a single alternative to arranging individual items on a future empty counter.
- **Overhead props:** Goods strings use the left endpoint as anchor; the bulb uses its top-center suspension point. Render above characters. Keep at native size; do not stretch strings to fit a different room.
- **Scope:** Original colors retained, room background and contact shadows cut away; the shelf modules have finished inner uprights copied from the outer frame. No hidden faces, alternate facings, or empty shelf/counter versions have been invented. The low indoor bench is distinct from the existing 58×37 street bench. Glass remains opaque within the original painted silhouettes.
- **Validation:** Local checks on every PNG: exact palette membership of visible pixels, alpha values 0/255 only, transparent 2 px margins, measured nonempty bounds. Existing prop size table and runtime catalog do not yet contain these new kinds; Claude and Matt must approve the entries and establish collision/occlusion placement before catalog registration.

Source image provenance: `content/village_greybox/assets/painted/grocery/ground.png` and `overhead.png`, PR #85 commit `3ac424398fa8d1c72300693160299060de61f855`. Do not add these on top of existing grocery art without removing the equivalent baked pixels.
