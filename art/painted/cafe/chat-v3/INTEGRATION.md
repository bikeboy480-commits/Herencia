# Herencia — Portal Café v3: furniture anatomy revision

## Production
All eight production PNGs are exactly **704 × 544** (2× native 352 × 272), unchanged world origin and camera. No resizing or color reduction was applied to the room or its approved layers. Only the new furniture photo reference cutouts were converted to target-size pixel sprites.

- cafe-full.png — assembled café.
- tables.png — replacement photo-derived wooden and wrought-iron chair sets (all four facings, physically connected seats, frame and backrests), round four-foot pedestal tables, square four-legged tables, the long communal table, and the unchanged patio bench. Existing tabletop belongings, jacket, and sleeping dog retained; accessories repositioned to sit on the newly shaped furniture. Two reliable chair styles are used rather than the previous plastic chair.
- booths.png — replacement three high-backed facing-bench booth sprites, based on a realistic stand-alone booth photographed from the desired orientation. Distinct tufting, upholstery, paneling, size and table belongings.
- cafe-base.png, plants.png, bar.png, fountain.png, hanging.png — **byte-identical to Café v2**, including approved walls, floors, patio/sky, plants, pastry case, fountain and lighting/flags.

Composition order: base, plants, booths, tables, bar, fountain, hanging. Key exact #FF00FF out of hanging.png. All transparent layers contain alpha 0 or 255.

## Reference-first art workflow
Built-in ImageGen generated two non-pixel product photography studies. Actual photo silhouettes were isolated, scaled as individual pieces to the game's 2× furniture footprints, converted to the approved village palette, and repaired by clustering materials, doubling selective shadow-side edges and painting crisp details derived from the references. Source photographs and generation prompts are supplied in the separate furniture-reference ZIP, not in the engine-ready production package.

## Checks
All eight PNGs pass tools/art/edge_check.py. Dimensions, binary alpha, palette, exact layer recomposition, and five unchanged source-layer checks passed. Fixed bar/fountain pixels are untouched and no new furniture overlaps them. The central approach remains clear (native x150–198, y163–258).

Matt should review furniture shape/scale in the playable room. Existing furniture collision/y-sort metadata may require revision for the new silhouettes. No engine implementation changes are supplied.
