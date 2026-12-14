# Section art pipeline v0.1 (D-061)

Adopted by Matt on 2026-12-13 from the square retrospective ([art-retrospective-square.md](art-retrospective-square.md), recommendations R1 to R9). It sets the order in which a painted section is made and the work done before any PixelLab generation. The rules each image must meet stay in [ART_STANDARDS.md](ART_STANDARDS.md); this page says when they are applied.

Starts with the next section. The square is already past structure and is not redone.

## 1. Gates (R1)

Nothing from a later gate is made before the earlier gate passes. A change to structure after gate 2 reopens gate 2 for that building or stretch only.

| Gate | What exists | Checks | Approval |
|---|---|---|---|
| 0. Brief | Reference board (section 4) and pre-generation brief (section 6) | none | Claude |
| 1. Plan | Flat layout from kit blocks at true scale on the section canvas; building ledger (wall rect, storeys, doors, windows, roof) and prop ledger (owner, purpose, anchor) drawn on the plan; join ledger lines | ledger fields complete; sizes from the size table | **Matt** |
| 2. Structure | Buildings from the facade kit (section 2) and ground materials on the section canvas, screens cut as crops. No props, no people. | `seam_check.py`, `scale_check.py`, palette; detail parity along each row | **Matt** |
| 3. Dressing | Props and people placed from the approved prop ledger | prop ledger checks, walkable ground for props and people | Spot check (Matt sees it if he asks) |
| 4. In game | Section data, lights, routines, crowd; captures by day and night | `tools/validate.py` clean; phone fps when built | Spot check (Matt plays it when he chooses) |

Default (2026-12-13): Matt approves gates 1 and 2 every time; gates 3 and 4 are spot checks. He can ask to see any gate, or change this split.

## 2. Facade kit (R2)

Buildings are assembled from parts, not generated whole. This replaces "a facade is generated at its exact wall rect as one piece per building" as the default method.

- **Parts.** Per area, one library of facade parts at table size, in the area palette, each with its anchor: single and double doors, shop shutters (open and closed), windows (bars, shutters, arch), balconies, awnings, base band, top trims and cornices, roof edges (tile eave, gable end, flat azotea with parapet), and wall extras (niche, sign band, meter box, lamp bracket, downpipe).
- **First parts are free.** Cut them from the approved square facades (the v19 houses and the north row). PixelLab makes only the missing parts, at table size with margin, about 60 to 100 generations once per area.
- **Assembly.** A script builds each facade from the building ledger: wall at its rect and colour, wall texture from the area's wall material, then parts placed at ledger positions. Door and window sizes are right by construction, and detail density matches because every building shares parts.
- **Unique per building.** The recipe rule holds: no two neighbours share a combination of colour, roof, top edge, door, windows and extras. After assembly, PixelLab adds weathering and unique extras by inpaint (stains, vines, murals, signs left blank), with the neighbour as the style reference.
- **Backstop.** The building ledger checks in ART_STANDARDS section 4 (`E_BUILDING_SCALE`, `W_BUILDING_DETAIL` and the rest) still run on every facade.

Where the kit lives: herencia-content `art-src/<area>/facade-kit/` (PNG per part) and `art/catalog/props.json` entries with kind `facade_part`.

## 3. Visual style sheet (R3)

One image per area, `art-src/<area>/style-sheet.png`, made before gate 1 of that area's second section and updated when a rule changes:

- scale lineup: adult, child, door, window, storey, step, bench, lamp, stall, tree;
- the ground materials as swatches;
- three approved facades;
- do and don't pairs. The village sheet starts with the square's: window cut by a join, two sidewalks at a join, a floating planter, a 1.4x door, a person on a roof, stalls at 45 degrees.

It is the reference in every review and a style source for PixelLab crops.

## 4. Reference board (R4)

Before gate 1, a page of real photo references for the section's places (market rows, arcade cafés, curb life, street ends, doorways), with one line each on what to copy (layout logic, not the image). Matt adds any photos he knows. Layout and prop logic are checked against it at gate 1. Images stay in project files, not the repos, unless they are our own.

## 5. Build scripts in the repo (R5)

The section build (materials, seams, facade assembly, compose, preview, screen crops) lives in herencia-content `art-src/<area>/<section>/` with one command that rebuilds every screen and preview from sources. Scratch scripts are not a source of truth. The square's scripts move there as part of the square's engine port.

## 6. Pre-generation brief (R9)

Before any PixelLab call, the brief states:

1. Size from the size table (or the new table row, added first).
2. View and light (high three-quarter, sun upper left; sidescroller view for flat sides).
3. Owner, purpose and anchor (props) or building ledger entry (buildings).
4. Real-world reference from the board.
5. Style anchor: which approved crop.
6. Estimated generations.

If any line is blank, the generation does not run.

## 7. Provenance and budget (R6, R8)

- Every catalog entry records: PixelLab job id, tool, reference files, generations used, gate approved. Budget per section is summed from the catalog, not recalled.
- Estimate for the remaining 17 village screens: 40 to 60 generations per screen with the gates, the kit and scripted materials (about 700 to 1,000). The plan's 890 figure for the whole village is replaced by the measured cost of the next section.

## 8. Pipeline checks (R6, R7)

Built 2026-12-13. Codes in [validator.md](validator.md).

| Task | What | Where | Gate |
|---|---|---|---|
| T-37 | People on walkable ground: feet never off the walk outline, on a wall face or roof, and nobody stops where a prop in front hides them | validator on section crowds (`E_PERSON_ON_BUILDING`, `W_PERSON_HIDDEN`); `tools/art/people_check.py` on preview people and gate ledgers (adds `E_PERSON_OFF_WALK`) | 3, 4 |
| T-38 | Pixel density: art made of repeated 2x2 (or larger) blocks is a scaled asset (mixels) | validator on props, sprite sheets, painted layers and ledger wall faces (`E_PROP_DENSITY`, `E_SPRITE_DENSITY`, `W_PAINTED_DENSITY`, `W_BUILDING_DENSITY`); `tools/art/density_check.py` on any PNG | 2, 3 |
| T-39 | Catalog schema with provenance (PixelLab ids, tool, references, generations, gate, section) and a spend report per section | `schemas/art-catalog.schema.json`, `tools/art/catalog_check.py [--spend]`, [art-catalog.md](art-catalog.md) | every gate |

At gate 3 a preview passes `people_check.py` before Matt sees it; at every gate the section's spend comes from `catalog_check.py --spend`.
