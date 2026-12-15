# Scale table and prop library v0.1 (proposal, for Matt's approval)

Decided by Matt (2026-12-11): scenery is built to scale from a **prop library**, not painted freehand screen by screen. The first painted screens drifted (kiosk steps 5 px against church steps 11 px, trees the size of planters), because each painting picked its own scale.

## 1. One scale

**26 px = 1 metre**, everywhere, in every area. A person (1.7 m) is 45 px tall. The view is the same high three-quarter view, so heights read at full size and depths at about half.

## 2. Size table (fixed sizes, pixels)

Everything of one kind is the same size. Where a kind has a size here, every copy in the game is that size. Sizes of library props are the trimmed size of the approved image (library v2, 2026-12-12: batch 1 regenerated where the art had been cut off by its canvas).

| Thing | Size (w x h) | Notes |
|---|---|---|
| Adult / child | 45 / 33 tall | 48x64 frame, feet on row 59. Kids 31 to 34 (vgb.spr.nino_*) |
| Stair step | 8 per step | Every stair in the game: church, kiosk, houses |
| Kerb | 6 | |
| Door, single / double | 30x56 / 52x56 | |
| Window | 30x30 | |
| Storey (wall) | 90 | Measured from the approved square (82 to 101 per storey, 2026-12-14). One storey plus roof 110 to 130 |
| Bench | 58x37 | Front-facing, parallel to the path; Same image everywhere (library: vil.prop.bench) |
| Street lamp | 30x134 | Same image everywhere (vil.prop.lamp) |
| Wooden pole (wires) | 28x151 | Post 10 wide, crossarm 28 (vil.prop.pole) |
| Large planter with bougainvillea | 46x91 | (vil.prop.planter) |
| Pot plant, small / medium | 12x16 / 24x30 | Height set by the pot; plant spread varies (14 medium, 8 small: vil.prop.pot_m_*, vil.prop.pot_s_*) |
| Market stall | 91x103 | Awning colours vary by recolour (vil.prop.stall) |
| Food cart with umbrella | 59x83 | Sign left blank for engine text (vil.prop.food_cart) |
| Bandstand kiosk | 194x251 | 6 steps of 8 px (vil.prop.kiosk) |
| Clipped laurel tree | 236x250 | (vil.prop.laurel) |
| Jacaranda | 264x295 | (vil.prop.jacaranda) |
| Orange tree | 77x99 | (vil.prop.orange_tree, _b) |
| Banana plant | 92x115 | (vil.prop.banana, _b) |
| Parked car, side view | 109x44 (39 to 48) | Mirror for the other direction (vil.prop.car_*: white, taxi, rack, primer) |
| Papel picado flag | 14x14 incl. string | Overhead layer; 11 colours, tile along the wire (vil.prop.papel_picado_*) |
| Café table / chair | 25x23 / 14x27 | Round top 25x7 on legs; wrought-iron chair. Measured from the portal café terrace set; used inside the café too (Matt, 2026-12-15) |

New kinds are added here before they are made.

## 3. How a screen is built

1. **Layout from the kit.** The section sketch is assembled by the generator from kit blocks at their table sizes, so a layout can only be drawn to scale.
2. **Ground painting.** Each screen's painting carries only what is flat or built in: ground, kerbs, walls, roofs, stairs (8 px steps), and small clutter (weeds, cracks, stains). Places where props will stand are left plain.
3. **Props placed.** Kiosks, trees, benches, lamps, planters, stalls and carts come from the prop library and are placed by position, each with its base line for sorting. The same bench is the same image in every screen. Props can cross a screen seam without any seam repair, because they are not part of either painting.
4. **Scale check (automatic).** Before Matt sees a screen, a tool checks each prop against the table and measures the painted stairs, doors and storeys in the ground painting. Anything more than 10% off is redone.

## 4. Prop library

- One PNG per prop, transparent, with its anchor (bottom centre of the base) and size, in the area's palette. Props shared by several areas use only the shared ramps.
- Made with PixelLab (`create_object_pro_flash` or `create_map_object`) on a canvas cut to the table size, with an approved screen as the style reference, then trimmed, palette snapped and measured. Variants (awning colours, flowers) are recolours, not new generations.
- Props already painted into screens 01 and 02 that Matt has approved (bench, lamp, planter, stall) are cut out and become the first library entries where they fit the table.
- Catalog: herencia-content `art/catalog/props.json` (id, kind, size, anchor, palette, status), with the validator check that a placed prop is in the catalog and its size matches the table.

## 5. First batch: the square

Kiosk, clipped laurel, jacaranda, bench, street lamp, wooden pole, large planter, market stall, food cart, balloon seller's stand, blanket of goods, kiosk garden hedge pieces. About 12 props, 5 to 9 generations each.

## 6. Screens 01 and 02

The church stairs in screen 02 are 11 px a step; they are repainted to 8 px when the stairs are rebuilt by this method. Benches, lamps and planters in both screens are replaced by library props so they match everything after.

## 7. No clipping (rules from the first square previews)

Matt found props cut off at their edges twice. Three causes, three rules:

1. **Generate with margin.** A prop is generated on a canvas about 15 to 25% bigger than its size, and the prompt asks for an empty margin on every side. Never ask the model to "fill the canvas": it cuts the art off at the edge.
2. **Prop check before the library.** `art-src/props/prop_check.py` in the content repo rejects any image whose art touches the canvas edge, and flags a trimmed size more than 10% off this table. Only passing images enter the library; the table records the trimmed size of the approved image.
3. **Place props in section space, never inside one screen.** Props are separate objects in the game, so a tree near a seam draws over the neighbouring screen. Previews are composed the same way, on a canvas with margin, and the preview script fails if any prop would extend past it. Screen paintings carry only ground and walls; anything that could cross a seam (trees, stalls, kiosks, carts) is a prop, not painted in.
4. **Place on the right surface.** A prop's whole base sits on open paving or lawn, never on a hedge, kerb or another prop's base. Benches and stalls face straight along their path.

Large objects already painted into screens 01 and 02 near a seam (the stalls at the bottom of screen 01) are replaced by props when the neighbouring screen is painted.
