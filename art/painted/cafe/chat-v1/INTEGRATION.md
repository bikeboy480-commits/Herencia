# Herencia — Portal café painted room

All seven PNGs share the exact 704 × 544 canvas (2× native). Origin is the upper-left pixel, with no registration offsets.

- `cafe-full.png`: reference composite.
- `cafe-base.png`: architecture, fully painted floor underneath all removable objects, staff door, blank menu, back counter, wall decor and fixed dressing. Hanging art is excluded.
- `bar.png`: front service bar, espresso machine, register, jars and east-end pastry display.
- `booths.png`: five east-wall booths.
- `tables.png`: four indoor tables in the west, three in the middle-east, two patio tables, with chairs and small table accessories.
- `fountain.png`: patio fountain with the supplied Cafeto tile repeated at 2× nearest-neighbor scale.
- `hanging.png`: pendant lights and papel picado on solid #FF00FF. Key that exact color out before compositing.

Composition order for exact reference: base, bar, booths, tables, fountain, hanging (magenta keyed to transparency). Each transparent prop layer has only alpha 0 or 255. The walkthrough from bottom doorway to ordering counter remains clear. The chalkboard intentionally contains no lettering.

Validation: all seven PNGs passed tools/art/edge_check.py; exact canvas and binary alpha verified; the keyed layers reconstruct the full composite pixel-for-pixel. No collision/occlusion metadata is included; Claude should retain the locked floorplan positions and assign engine-side depth sorting/collision regions during integration.
