# Scale table and prop library v0.1 (proposal, for Matt's approval)

Decided by Matt (2026-12-11): scenery is built to scale from a **prop library**, not painted freehand screen by screen. The first painted screens drifted (kiosk steps 5 px against church steps 11 px, trees the size of planters), because each painting picked its own scale.

## 1. One scale

**26 px = 1 metre**, everywhere, in every area. A person (1.7 m) is 45 px tall. The view is the same high three-quarter view, so heights read at full size and depths at about half.

## 2. Size table (fixed sizes, pixels)

Everything of one kind is the same size. Where a kind has a size here, every copy in the game is that size.

| Thing | Size (w x h) | Notes |
|---|---|---|
| Adult / child | 45 / 33 tall | 48x64 frame, feet on row 59 |
| Stair step | 8 per step | Every stair in the game: church, kiosk, houses |
| Kerb | 6 | |
| Door, single / double | 30x56 / 52x56 | |
| Window | 30x30 | |
| Storey (wall) | 80 | One storey plus roof 100 to 120 |
| Bench | 52x30 | Same image everywhere |
| Street lamp | 24x130 | Same image everywhere |
| Wooden pole (wires) | 12x150 | |
| Large planter with bougainvillea | 48x110 | |
| Pot plant, small / medium | 16x18 / 24x28 | |
| Market stall | 112x90 | Awning colours vary by recolour |
| Food cart with umbrella | 64x90 | |
| Bandstand kiosk | 234x250 | 9 m across, columns 80, 3 steps |
| Clipped laurel tree | 210x260 | |
| Jacaranda | 230x280 | |
| Orange tree | 80x100 | |
| Banana plant | 90x110 | |
| Parked car | 110x70 | |
| Papel picado flag | 12x14 | Overhead layer |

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
