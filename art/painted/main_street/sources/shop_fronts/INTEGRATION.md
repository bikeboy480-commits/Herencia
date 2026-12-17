# Herencia main-street additions

## Game-ready files
All three PNGs in the separate game asset ZIP are native **1× RGBA** with binary alpha and only the supplied arrival palette. Use nearest-neighbor filtering and integer scaling.

- `farmacia_sign.png` — 16×20 canvas. Place its top-left at (58,82) relative to the original supplied 129×157 house sprite, the exact placement shown in the brief. The artwork occupies the center of the canvas, with transparent clearance around the cross. The house itself remains unchanged.
- `farmacia_sign_lit.png` — matching 16×20 day/night variant; alpha and registration identical to daytime sign. Lighting effects outside the sign, if desired, are engine-side.
- `t03_tin_shop_open.png` — 98×137 replacement using the exact existing building origin. The original old shop remains the closed-state asset. Only pixels inside x36–85, y73–131 (inclusive, 1×) were edited; all pixels outside the brief's larger x34–87, y66–135 box are identical. The existing jamb, building silhouette, red side panel, wall texture, roof and base remained in place. No shadow layer is baked outside the aperture.

## Production notes
- Original non-pixel studies were created using built-in ImageGen with the supplied reference images; prompts in `source-prompts.json`.
- The sign was raster-derived from the green-cross product study, with a hand-cleaned silhouette, 1-pixel closed dark edge and a palette-only illumination variant.
- The aperture was derived from the open-shop source, palette-reduced, then selectively redrawn into purposeful pixel clusters at native resolution. The approved building raster was used directly; only the aperture was patched.
- Native sizes, palette, alpha, silhouette, locked pixels and sign variant registration were independently validated (see `validation.json`). No game integration or in-engine test was performed; the repository-specific checker was not located via connected search.

The reference bundle and contact sheet are for review, not engine imports.
