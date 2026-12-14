# Herencia — grocery interior, Gate 2 artwork handoff

Asset: `vgb.screen.grocery_01` / `vgb.section.grocery` (noncanonical test village).
Reference: approved GROCERY-BRIEF.md; engine PR #84 head `9f132818de5cc19048d6740d4e91aa073fe2089d`, `content/village_greybox/painted/grocery.json`; `docs/painted/village-palette.json` (62 colors); `docs/painted-area-standard.md`; `docs/painted/doors.md`.

## Drop-in textures
Copy `ground.png` and `overhead.png` to `content/village_greybox/assets/painted/grocery/` on the branch containing the approved v2 layout. They are already named to match the screen definition. Preserve nearest-neighbor sampling, no smoothing, and 1 art pixel = 1 game pixel. The keyed RGBA overhead is ready for the existing overhead pass; do not place it on the ground layer. `overhead-magenta.png` is the requested unkeyed source for archival/re-keying, not an additional runtime texture.

## Processing and review
The approved 1086x1448 image-generation pixel-art interpretation was the source. Its original perspective and artwork were retained; native-resolution texture remapping corrected the stepped wall, door, fridge, shelf, counter, sacks, freezer, bench and opening to the v2 layout. The shelf section formerly covered by the scale was repaired from existing painted merchandise. The two hanging goods strings and bare bulb were detailed on the approved guide positions at native resolution. Retained the approved painting's countertop scale rather than substituting a hanging balance. Palette snapping used perceptual nearest-color matching with no dithering. The room is opaque and the overhead has binary transparency. No gameplay JSON or collision changes made. The art-only files contain no characters, labels or text.

## QA (local raster checks)
- Ground: 240x320 RGBA, fully opaque, 60/62 approved RGB colors, zero out-of-palette pixels.
- Overhead: 240x320 RGBA, alpha values only 0 and 255, 33/62 approved colors on visible pixels, zero out-of-palette visible pixels. No magenta fringe.
- Unkeyed overhead: 240x320 RGB; exact #FF00FF background; exact pixel-for-pixel equivalence to keyed layer.
- Overhead bounds: both strings at guide positions y176 and y236, wire at x120, bulb y128–136. No visible overlay pixels outside approved feature bands.
- Geometry: corrected 16px side caps, 90px back wall faces, 30x56 patio doorway, 52px street opening and furniture footprints aligned to the grey-box. The layout QA overlay depicts existing ground polygon (green), solids (red), patio door (blue), and 45px character-scale markers (white).
- Preview: `preview-3x.png` is the nearest-neighbor composite of the two actual runtime textures, not a separate generated rendering. Preview and QA images are not runtime assets.

## Remaining integration checks (Claude)
Use the existing validator and runtime scene, verify actual 45px villager scale and occlusion, walking through the front threshold, shopkeeper corridor, counter and sack collisions, above-character layering and day/night lighting. Capture in-game screenshots for Matt. Local raster checks are passed; Godot integration/validator and on-device rendering were not run here. No repository changes have been made.
