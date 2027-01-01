# Art standards v0.1 (proposal, for Matt's approval)

The rules every in-world image meets before Matt sees it. They exist because the first square screens were painted one at a time, and each painting chose its own cobble pattern, cobble colours, sidewalk and edges. Seams, cut buildings and floating props were the result.

Two layers, as decided on 2026-12-11: these game rules apply everywhere, and each area adds its own palette, materials and kit. Detail lives in the linked docs; this page is the checklist of what must be true.

| Topic | Detail |
|---|---|
| Scale, size table, prop library | [painted/scale-and-props.md](painted/scale-and-props.md), machine copy `art/scale/size-table.json` (props, doors, windows, storey) |
| Painted screens, layers, light | [painted-area-standard.md](painted-area-standard.md) |
| Village kit and life | [painted/square-recipe.md](painted/square-recipe.md) |
| Section pipeline, facade kit | [art-section-pipeline.md](art-section-pipeline.md) |
| Night light: windows, lamps, candles | [night-light-standard.md](night-light-standard.md), `tools/art/night_kit.py` |
| One look per material across all areas, swatch page | Section 13 below, `tools/art/look_check.py`, [art/village-trees.md](art/village-trees.md) |
| Style of every outdoor area (master: riverside west) | Section 9 below, `tools/art/style_check.py` |
| Edges of props and rooms | Section 9 below, `tools/art/edge_check.py` |
| Sprites, frames, cast palette | [art-asset-contract.md](art-asset-contract.md), [art-production-workflow.md](art-production-workflow.md), `art/palette/herencia-cast.json` |

## 1. Scale

- 26 px = 1 m in every area. Adult 45 px, child 33, step 8, door 52 to 60, storey 90.
- Every kind in the size table is the same size everywhere. A new kind is added to the table (doc and JSON together) before it is made.
- Anything more than 10% off its table size is redone, not resized by hand.

## 2. Palettes

- Each area has one palette of at most 64 colours, in ramps. Section palettes may add accents (up to 16 more colours, 80 in all, D-066) but never change the locked ramps (shadow, stone, ground, structure), so ground and walls match across a whole area. First case: the arrival palette, village + 15 colours from ChatGPT's painting (dusty rose, olive, dirt tones the village palette lacked).
- Characters and everything that moves use the one cast palette in every area. Area lighting tints them in the game, never in the art.
- Every image is snapped to its palette before review. No dithering unless the area allows it. No soft alpha: 0 or 255 only (night light is the one exception: [night-light-standard.md](night-light-standard.md)).

## 3. Ground materials and seams

**One material per surface per area.** Each area defines, before any screen is painted, one material for each ground surface it uses (cobble, sidewalk, kerb, road, path, lawn edge): the exact colours, the unit size (stone, slab, mortar) and how it is laid. A material is defined once and laid by a script, never painted again by PixelLab per screen.

Village materials (from the square, v19):

| Surface | Unit | Colours | Laid by |
|---|---|---|---|
| Cobble | quilted 24 px blocks, 6 px overlap, best of 160 patches | stone ramp 168,150,138 / 140,122,114 / 110,95,99 / 87,74,92 / 61,52,69, plus moss | patch quilting from one sample (screen 02 crop x 395-548, y 300-384), in section coordinates |
| Sidewalk | 22x11 slab, running bond, half offset per row | base 241,230,210; 18% of slabs 229,220,203; joints 196,178,159 (1 px right and bottom); speckle 221,205,183 at 1.2% | procedural, in section coordinates |


Roofs are not one material. Matt (2026-12-13): different tile colours and styles from house to house are welcome and read as authentic. What must hold: every tile is drawn at the game's scale (a tile repeats every 9 to 16 px across the roof; the approved north row is 11 to 13), and every roof starts on its own wall and stops at its own building's edges (eave within 4 px of the wall top, sides within 8 px of the wall sides, never cut by a join). Both are measured through the building ledger (`roof` rect, section 4).

Scripts: herencia-content `art-src/` alongside each area's screens (village square: `material.py`, `seams.py`).

**Stone comes from the stone ramps** (D-064, Matt, 2026-12-14). Every stone surface in an area is drawn in the area's stone ramps (village: cantera stone, cobbles and concrete, with the shadow ramp for joints and mortar). Earth and adobe, wood and brick ramps are for dirt, adobe, wood and tile, never stone: a tan or brown "stone" reads as a different stone beside its neighbours. The village has three stone kinds:

| Kind | Where | Drawn as |
|---|---|---|
| Street cobble | Roads and the square. The bridge deck keeps its own rounded stones recoloured to the grey cobble ramp, with a threshold line where it meets the street (Matt, 2026-12-14) | The cobble material above, laid from the square sample |
| Cantera dressed stone | Sidewalks, kerbs, steps, parapets, church trim | The sidewalk material or cut cantera blocks |
| Fieldstone | Bank and retaining walls | Round grey-brown stones, pale cap (section 13) |

Where two stone kinds meet, a kerb or threshold line separates them. Check: `python tools/art/stone_check.py image.png --box x0,y0,x1,y1:label` per stone surface; more than 15% of a stone box in the earth, wood or brick ramps is a miss (`art/materials/village-stone.json`). Measured: square cobble 0%, the first bridge draft's deck 67% and bank wall 64%. Approved exceptions are listed in `exceptions` in that file with their box and Matt's approval (first: the river bank wall stays brown fieldstone, Matt 2026-12-15).

**One section canvas.** A section's ground is composed as one canvas (village square: 2000x1088). Materials are laid across the whole canvas, buildings and walls are composed onto it, and screens are cut from it as crops (688x384, step 656x352). So every 32 px overlap is identical by construction. No screen is ever edited on its own after the cut; fixes go into the canvas and all screens are cut again.

**Seam rules**
1. Wherever two screens overlap, their ground paintings are identical pixel for pixel. Overhead layers too.
2. A screen edge or join never cuts a window, door, balcony or sign. A join falls on a building break: each building ends with its own full side edge, with a 1 px ink line (27,23,37) from roof top to wall base.
3. Wall bases along one street row match within 2 px across joins. Sidewalk edges, kerbs and steps sit at the y written in the area's join ledger. Roof heights may differ.
4. At the outer edge of a section, the world carries on: rooftops, street and sidewalk run off the edge. Nothing readable (door, window, sign, prop) is cut by it.
5. Anything that could cross a seam (tree, stall, kiosk, cart, lamp) is a prop, never painted into a screen.

## 4. Area kit and buildings

Each area writes its recipe (village: square-recipe.md): the shared kit that makes it one place (height band, wall finish, base band, trim, roof types, window bars, palette) and the parts that vary per building (colour, roof, top edge, door, windows, one or two extras). No two neighbours share a combination. Clutter (plants, wires, stains, cracks) follows the recipe so no stretch of wall or ground is dead.

**No cookie-cutter rows** (Matt, 2026-12-13). The camera shows south faces, so buildings cannot all turn to their street; variety comes from the massing instead. Along any row of four or more buildings:
- Fronts are staggered: at least one building in four sets back behind a patio wall with a gate, a portal or a porch. No more than three neighbours share the same wall base line.
- Heights mix: at least one building differs in height (a second storey, a rooftop cuarto or a water tank on an azotea). A second storey only goes where its roof hides ground behind it, never a door or sidewalk the player uses.
- Roof directions mix: at least one gable end (ridge running front to back, gable triangle facing the camera) per row.
- Corner buildings answer the corner (chamfered corner door, a wing or a portal along the side street).
- Rows break: an alley, a garden wall or a yard at least every five buildings.
These are checked on the plan at gate 1, before anything is generated.

**Buildings are built to the kit sizes, in pixels, including frames** (added 2026-12-13 after three square houses came out at the wrong scale):

| Part | Size | Tolerance |
|---|---|---|
| Door, single | 30x56 | 10% |
| Door, double or carriage | 52x56 | 10% |
| Window | 30x30 | 15% (arches, shutters, bars inside it) |
| Storey (wall face from under the eave to the wall base) | 90 per storey (measured from the approved square, 82 to 101; was 80) | 15% |
| Guardapolvo band | 12 to 16 | |
| Stair step | 8 | every step in the game |

- Facades are assembled from the area's facade kit of parts at table size, with unique detail added by inpaint (D-061, [art-section-pipeline.md](art-section-pipeline.md) section 2). The building ledger below is the backstop that measures the result.
- **Building ledger.** Every screen lists its buildings in the painted data (`buildings`: wall rect, storeys, roof rect, door rects, window rects), measured from the painting. `python tools/art/scale_check.py screen.png ledger.json --out overlay.png` checks a preview; the validator checks the data the same way: `E_BUILDING_SCALE` (off the table), `E_BUILDING_EDGE` (the painting has no edge where the ledger says, so the numbers were not measured), `E_BUILDING_ROOF` (a roof that does not start on its wall or stop at its edges), `W_BUILDING_ROOF` (tiles that repeat outside 9 to 16 px, or no tiles on a roof not marked flat), `W_BUILDING_DETAIL` (a wall with under 70% of the section's median detail: flatter than its neighbours), `W_BUILDING_LEDGER` (a screen at status data or approved with no ledger). `--find x y w h` proposes the openings on a wall face as a starting ledger.
- A building is reviewed next to its neighbours at 3x, never alone: same door height, same window height, same wall texture density along a row.
- **No wires or strings painted into facades.** Wires and papel picado live on the overhead layer only, strung pole to pole along streets (vil.prop.pole) or lamp to lamp, never across the open square, with one service drop per house that ends at a wall bracket (a drawn insulator knob under the eave), not at a smudge. A facade prompt says "no wires, no cables, no strings". Painted wires that end in mid-wall are inpainted out.

## 5. Props and people

**Every prop has an owner, a purpose and an anchor** (Matt, 2026-12-13). No owner or no anchor means it is not placed.
- Owner: the business, household, vendor or municipio it belongs to. Carts and stands have their vendor next to them.
- Purpose: why it is there (goods on display, seating, lighting, decoration, deliveries).
- Anchor: the real infrastructure it stands against or hangs from: wall, doorway, sidewalk, curb, business, stall, lamp, pole, garden edge, lawn, bed (a planted bed inside a hedge), arcade, fence, roof, eave. Trees and planting in a hedged garden anchor to the bed; the lawn inside a hedge is not made walkable to satisfy a check.

Placement:
- Place things where they would be in real life. Nothing stands alone in the open plaza unless designed to (a fountain with its benches).
- A prop's whole base sits on open paving or lawn, never on a hedge, kerb top or another prop's base.
- Stalls stand square (90 degrees) to the buildings, backs to the wall or sidewalk, and open onto a clear walkway. The player never walks past stall backs.
- Benches and stalls face along their path. No prop or person hides behind a canopy where it reads as clipping.
- Streets (Matt, 2026-12-16): nothing stands in the road or on a walkway, and a river walk is a road. Shop spill (racks, brooms, water jugs, crates, boards) stands on the sidewalk hard against its own building, base at the house base. Stalls and carts stand inside a lot or on a wide corner, never on the sidewalk. Cars park in the road at the kerb, one colour each on a street.
- Squares and markets: the square is a market, so stalls stand in the open there, in rows with clear walkways between them. The hard-against-buildings rule is for streets only.
- People: feet never on roofs, canopies or walls. Background people walk and stand only on walkable ground.
- Animals (goats, donkey and any new creature): made with the [animal sprite workflow](art/animal-sprite-workflow.md) (Matt, 2026-12-15): painted turnaround, walk keys, native sheets, review GIF and review pack.

In data, props are placed in section space in the painted file's `props` list with `owner`, `purpose`, `anchor` and an optional size table `kind`; library images live under `assets/painted/` or `assets/sprites/props/`. The validator rejects a prop with no owner, art touching its canvas edge (cut off), a size off the table, colours off the palette, a prop outside the section, or a ground prop whose base is more than 12 px from walkable ground.

## 6. PixelLab generation

- **Paint only what is unique.** Screen paintings carry walls, roofs and built-in detail. Ground materials are laid by script; props come from the library. For ground continuation, quilting from the neighbour beats repainting.
- **Sizes in the prompt.** State the size table values (door, bench, person, step, cobble) in every screen or prop prompt. Do not ask for sizes the table does not have.
- **Style reference.** Use a crop from an approved screen of the same area (about 128x128, reduced to 10 to 12 colours) with the area palette. Inline references stay under about 3.8k base64 characters or they are cut off.
- **Layout reference.** A small flat colour layout (about 172x96, 6 to 10 colours) drawn from the section ledger, so walls and ground lines land where the ledger says.
- **Margin.** Props are generated on a canvas 15 to 25% bigger than their size, with an empty margin on every side. Never ask to "fill the canvas".
- **Views.** Everything is the game's high three-quarter view, sun from the upper left, neutral daylight. Flat side views use the sidescroller view or they come out at 45 degrees. Stalls and buildings face square to the camera or to their street.
- **No text.** Signs are painted blank; the game writes the Spanish.
- **Snap and check before review.** Palette snap, trim, prop check (no art on the canvas edge, size within 10%), then placement. Variants are recolours, not new generations.
- **Budget.** Ask Matt before an asset reaches twice its estimate.

## 7. Review checklist (before Matt sees a screen or batch)

1. Screens are crops of one section canvas; `python tools/art/seam_check.py <folder>` passes on the previews.
2. Each ground surface uses its area material: same stone size, colours and bond across every screen. Every stone surface passes `tools/art/stone_check.py` (stone ramps only, section 3). No leftover pixels of an older painting inside a laid material (`tools/art/material_check.py` on the section's sidewalk bands). Look at every join at 3x. Roofs may vary in colour and style, but every tile is at scale and every roof starts on its wall and stops at its building's edges.
3. No window, door, balcony or sign is cut by a join or the section edge. Wall bases match within 2 px at each join.
4. Every image is in its palette, alpha 0 or 255.
5. Scale check, measured, not eyeballed: every building has its ledger and `tools/art/scale_check.py` passes (doors, windows, storeys within tolerance); props within 10%; people placed at true size on the overlay.
6. Detail parity: each row of buildings viewed side by side at 3x; no wall flatter than its neighbours (`W_BUILDING_DETAIL` clean); doors and windows drawn at the same level of detail along the row. Rows are not cookie cutter (section 4): staggered fronts, mixed heights, a gable end, a break at least every five buildings.
7. Prop ledger: every prop has owner, purpose and anchor, and stands where it would in real life. Carts and stands have a vendor. Nothing floats.
8. No people on roofs, canopies or walls; no people hidden behind canopies (`tools/art/people_check.py` on the preview's people). No scaled art: `tools/art/density_check.py` finds mixels. No wire or string painted into a wall; every wire ends at a pole, lamp or wall bracket.
9. No painted text, no plot text in names or files.
10. Once in data: `python tools/validate.py` is clean (E_SEAM_*, E_BUILDING_*, E_PROP_*, E_PAINTED_*, E_JOIN_*, E_PERSON_*).
11. Every new asset has its catalog entry with provenance (PixelLab ids, tool, references, generations, gate, section); `tools/art/catalog_check.py` is clean ([art-catalog.md](art-catalog.md)).
12. `tools/art/edge_check.py` is clean on every new or changed image, and each new prop was looked at placed in an approved screen at 3x (section 9).

## 8. Changing these rules

A rule changes when Matt approves it. Every rule Matt adds after a review goes into this page, or into the linked doc that owns it, the same day.

## 9. Style: the riverside (D-063, approved by Matt 2027-01-01)

**Master: riverside west.** Every outdoor area should look drawn by the same artist. Matt picked it as the best mix of video game and realism, and approved the page below with its limits. It replaces the square as the anchor for outdoor areas: 13 of 15 areas missed the square's limits, the riverside included, and were listed as exceptions.

![Style page](art/riverside-style.png)

**The same everywhere:** size of shapes, amount of detail, line width, lines dark in the material's own colour, light from above, the camera, how each material is painted. **May differ by place:** what is there, what grows there, time of day, and age and upkeep. New, lived-in and old buildings stand side by side, so wear is a choice for each house and never a style fault.

| Number | What it sees | Riverside itself | Allowed |
|---|---|---|---|
| `line_weight` | Share of dark lines 2 px or thicker, % | 45 to 55 | 40 or more |
| `line_count` | Dark lines per 1,000 pixels | 28 to 48 | 20 to 50 |
| `blurry_edges` | Strong changes drawn as a smooth ramp, % | up to 13 | up to 18 |
| `stray_pixels` | Pixels unlike all four neighbours, % | up to 23 | up to 28 |
| `shades` | Shades per colour family, median | up to 7 | up to 10 |
| `detail` | Mean lightness difference from a 2 px blur | 7.1 to 9.2 | 7 to 10 |
| `shadow` | Pixels darker than L* 22, % | 8.6 to 20 | 5 to 20 |
| `near_black` | Pixels darker than L* 10, % | up to 2.1 | up to 4 |

Where two areas meet, 200 px strips on each side differ by at most 2.5 in `detail` and 25 in `line_count`. `art/style/limits.json` also has limits for eight materials, and for single buildings and trees.

Rules:
1. **Outside the limits means stop** until Matt has looked at it beside its neighbours. Neither Claude nor ChatGPT adds an exception. The square is the only named one.
2. **Inside the limits is not approval.** Matt's eye decides every painting.
3. **Measure the whole area at game size:** ground, buildings, trees and props together. Never the bare ground layer, never a 2x file. A render goes through `--to` first.
4. **Two stages stay:** the full artistic render first, then the pixel version made from it.
5. **The camera never changes:** 26.57 degrees down, never turned, no vanishing point, no side walls. No number sees this, so check it by eye.
6. **Same zoom for every painting:** the riverside frame, 1072 x 704 game pixels.
7. **Show an image model only right examples:** the clean riverside picture and the "just right" crops (content repo, `handoff/riverside-style/`). It copies what it sees, bad examples included.

How it is enforced:
- `python tools/art/style_check.py` lists every outdoor area. `python tools/art/style_check.py render.png --to 1072x704` checks a new render; `--box stone:x0,y0,x1,y1` one material; `--asset building:x0,y0,x1,y1` one house or tree; `--join a b --edge right` two neighbours.
- The validator composes every outdoor area and warns `W_STYLE_AREA`. `art/style/areas.json` lists the areas outside the limits: orchards, arrival, coffee edge, maize fields and grotto are **waiting**, not accepted. Only Matt's yes adds one.
- `art/style/test-assets/` holds seven permanent examples, right and wrong, with their results. The freshly painted house is a known false alarm (dark window bars). Do not tune the limits to hide it.
- The limits were set on the same 15 areas they judge, and they are weak on walls, roofs and paths.

### Props and rooms

The rest of this section is for standalone props and for rooms. Their anchor is still the approved square (Matt, 2026-12-14): they are drawn the way the square's painted screens draw their objects. Found because props placed in a painting read as stickers (the PixelLab prop library: closed near-black ring) or as blurred illustration (the first ChatGPT interiors: soft, no outline). "No hard black outlines on scenery" and "sun from the upper left" were already rules ([painted-area-standard.md](painted-area-standard.md)); the palette check could not see a black ring because the ink is a palette colour. This section makes the look measurable.

| Rule | What it means | Measured (tools/art/edge_check.py) | Square | Limit |
|---|---|---|---|---|
| Broken outline (selective outline) | The shadow side, the base and the crevices go dark: the area ink (village #1b1725) or the darkest shade of the object's own ramp. The lit top edge and upper-left side use the object's own dark or mid shade, not ink. Never a closed near-black ring | `rim_dark`: share of the outer rim darker than luminance 50; `top_dark`: same on the lit top edge | painted pots 46 to 72% rim | ring: rim 85% or more and top 80% or more; bare: rim under 20% |
| Line weight | The shadow-side line is 2 px: the ink outside, the shadow ramp's second shade (#2b2433) or the object's darkest shade inside it. A 1 px line all round reads too thin beside the square (Matt, 2026-12-14). Buildings keep their 1 px ink side line (section 3) | `line2`: share of dark lines (1 to 6 px runs) that are 2 px or thicker | painted pots and screens 44 to 68% | props: 40% |
| Clusters, not speckle | Colour changes come in clusters of 2 or more pixels, like the square's walls and pots. No single stray pixels of another colour scattered inside an object (Matt, 2026-12-14: the sacks look noisy next to the walls and pots) | `speckle`: share of inside pixels unlike all four neighbours | screens 2 to 4%, painted pots 9 to 17% | props: 20%; room paintings: 8% |
| Hard edges | 1 px clusters, no anti-aliasing, no blur, no halo, alpha 0 or 255. A step between two colours is a step, not a ramp of in-between colours | `soft`: hard steps (60+ luminance over 2 px) with an in-between middle; `ramp`: changes drawn as smooth 2-pixel ramps | screens: soft 12 to 19%, ramp 1 to 2% | props: soft 45%, ramp 15%; room paintings: ramp 5% |
| Light | Sun from the upper left, neutral daylight. Tops are the lightest plane, the right and the underside the darkest. Shadows are cool and coloured (the shadow ramp), never pure black | reviewed at 3x | | |
| Shading | Each material uses 2 to 4 shades of its palette ramp, placed as clusters, not blended gradients. Highlights are a few deliberate pixels | `shades`: median shades per colour family | 2 to 4 | 5 |
| Ground contact | A ground prop touches the paving with a short dark line or contact shadow on its base, like the square's pots | reviewed at 3x | | |

Exceptions:
- Characters and creatures keep their darker cast outline (they move; the cast palette and the game's shadow set them apart). The check reports them but does not judge them.
- Hung paper and strings (papel picado, wires, flags) carry no outline, as in the square. Cut layers (overhead, cutouts, night glow) are crops of a painting and are judged with it.
- Packed merchandise displays (store shelves, coolers, stocked counters, candy jars, hanging goods) skip the speckle and shade limits: rows of tiny product labels are detail (Matt, 2026-12-15). Outline, line weight and hard edges still apply. Do not despeckle them: it merges products into blobs. Names in `MERCHANDISE_KINDS` in `edges.py`.
- Areas with their own look (the dream world) may set other limits in their area rules; the same three ideas (broken outline, hard edges, clustered shading) hold unless Matt says otherwise.

How it is enforced:
- `python tools/art/edge_check.py <png or folder>` before review. It prints the numbers and MISS lines; exit code 1 on a miss.
- The validator warns: `W_PROP_EDGE` on every painted prop, `W_PAINTED_EDGE` on room paintings. Warnings, not errors, until the audit's fixes land.
- Fixes are piloted on one asset (`tools/art/edge_fix.py`, never in place: it changes only rim and in-between pixels and writes a changed-pixel diff), reviewed at 3x placed in an approved screen beside the anchor, then run in batches Matt approves.
- Every new standalone prop is reviewed placed in an approved environment at 3x, not on a blank background.
- Generation briefs for outdoor art carry the riverside pictures (rule 7 above). Every brief carries this line: "selective outline: dark only on the shadow side, base and crevices, 2 px thick there; lit edges in the object's own shade; hard 1 px edges, no anti-aliasing; colour in clusters, no single-pixel speckle; 2 to 4 shades per material; sun upper left".


## 10. Clean pieces (proposal for Matt's approval, 2026-12-16)

Anything that can be moved on its own (a building on a street of pieces, a prop, a lamp) is **one clean PNG**:
- One building or object per image, complete on all sides. Where a neighbour covered part of it in a shared painting, that part is painted finished (corner turned, eave and roof ending in their own edge). No sliver of a neighbour, ever.
- One connected silhouette, closed by its own outline, including along the base. No ground, sidewalk, grass or fringe of them.
- No baked cast shadow. A ground shadow is a separate mask that moves with the piece and darkens the ground under it.
- Transparent background, binary alpha, at least 1 px clear margin on every side (so a cut edge can't pass as a trimmed one).
- If a clean cut can't be made from a shared painting, the piece is **painted again on its own** (ChatGPT, one building per image). We never patch a cut from the shared sheet.

How it is enforced: `python tools/art/piece_check.py <pieces.json or pngs> --sheet out.png` fails on `E_PIECE_SPLIT` (more than one blob), `E_PIECE_BORDER` (opaque pixels on the image border), `E_PIECE_OPEN_EDGE` (a straight run of 8+ light pixels along the silhouette: a cut, or ground that came along) and `E_PIECE_ALPHA` (partial alpha). Every piece is shown to Matt alone at 3x on a checkerboard before it ships. Lesson (Matt, 2026-12-16): messy layers are faster in the moment and cost far more later.

## 11. Environment briefs for ChatGPT (Matt, 2026-12-17)

Every interior or exterior environment brief Claude writes for ChatGPT follows this format. Detailed
box guides got literal, minimal art; short briefs that lock only the layout got rich art (panadería).

- It opens with: **"Invoke the Herencia Art Production skill before beginning any artwork."**
- Order of work: (1) a complete non-pixel artistic render of the whole scene; (2) the pixel-art scene
  derived from that render; (3) only then the split into game layers. Never build a room by
  assembling standalone furniture and stock into the grey-box (standalone assets only when the job is
  standalone or replacement assets).
- The grey-box is the spatial reference (size, camera, architecture, entrances, walkable areas,
  collision, required furniture and talk spots), not the canvas.
- Two sections: **Artistic brief** (atmosphere, character, materials, references, believable
  construction, storytelling) and **Technical delivery** (resolution, registration, layers,
  transparency, depth sorting, collision, validation).
- Layers for a room: background without the floor-standing pieces; each floor piece trimmed on
  transparency with `placements.json` (x, y top-left, w, h); overhead on flat magenta.
- Benchmarks: the approved panadería and farmacia. Passing the validator or edge check is not artistic
  approval; Matt approves the look.

## 12. Readability at native resolution (Matt, 2026-12-17)

A required gate for every painting, room and asset, not a finishing step. Mirrors the readability
gate in ChatGPT's Herencia Art Production skill. Learned on the tlapalería: the first pixel pass
read as "a pixely mess" in game even though it passed every check.

- Detail comes from recognizable forms, not pixel density. A few large, readable objects beat many
  tiny ones (about 12 tools on the pegboard, not 40).
- Use meaningful colour clusters, not scattered highlights and texture specks.
- Group merchandise and stock by material, shape and colour.
- Keep realistic proportions. Simplifying must not turn into cartoonish exaggeration.
- Background surfaces (walls, floors, shelving) stay visually quieter than the objects that matter
  (counters, talk spots, doors, people).
- Judge the art at native resolution in its real game view (camera, zoom, night grade, people in
  the room), not only as an enlarged preview.
- Passing the validator or edge check is not artistic quality. Matt approves the look.

Reference: [readability-tlapaleria-before-after-2x.png](art/readability-tlapaleria-before-after-2x.png)
(left: first pass, right: approved readable version). The farmacia got the same pass (engine PR 131).

## 13. One village look (D-078, Matt, 2026-12-24)

Areas were each checked on their own, so one river had three waters and one village had three cobbles. These materials now look the same everywhere. Where this section and an older one disagree, this one wins.

![Swatch page](art/village-swatches.png)

| Material | The look | Notes |
|---|---|---|
| Street cobble | Main street's: mid-size grey stones, a few warm ones | Streets and the square. Village edges are dirt, not cobble |
| Plaza and stair paving | Flat cut stone | Church, market, climbing lane only |
| Sidewalk | Cream slabs | Centre only, none at the edges |
| Steps | Cut stone, pale front lip | Home-made steps at the edges (dirt, logs, loose stone) are each different |
| Walls and river bank | Round grey-brown fieldstone, pale cap, boulders at the water | Riverside west. Replaces the brown bank wall exception of 2026-12-15 |
| River water | Clear teal, broken white ripples | Riverside west |
| Houses, roofs, outlines | **May differ.** Square and main street crisp, everywhere else worn and painted | Matt: it reads as the main square getting more maintenance. Never repaint houses only to match. Within one row the drawing still matches |
| Trees | Green and olive, mixed. **No lemon yellow leaves** | 27 kinds, only from the [tree set](art/village-trees.md), at least four kinds per area |
| Grass and bushes | Green, in the same light as the trees. **Never yellow** | Builders call `greener` (`tools/art/greens.py`, D-079). A tree looks pasted in when the grass under it has another tone |

- Every ChatGPT environment pack carries `docs/art/village-swatches.png` and the tree page, and says: "match these for drawing, stone size and colour".
- Check a converted painting before Matt sees it: `python tools/art/look_check.py new.png --box x,y,w,h:river_water`. With no arguments it lists every area side by side.
- A new area adds its surfaces to `art/materials/village-look.json` when it is wired. The validator then warns `W_LOOK_MATERIAL` if it drifts.
- Look at a new area on the full village map beside its neighbours, not only alone.

### Retiring the old exceptions

A miss is fixed or planned, never just listed. `village-look.json` holds each known miss with its fix:

| Fix | What | Work |
|---|---|---|
| R1 | River bank and water at main street and the school, as one strip | 1 ChatGPT pack |
| R2 | Street cobble in the square and lower hillside | 1 ChatGPT tile, laid on the ground layer |
| R3 | Church steps in the square; climbing lane and market stair | 2 ChatGPT packs |
| R4 | Yellow trees and grass at riverside west, both hillsides, the school, market, cemetery and climbing lane | Done 2026-12-24: greener greens (D-079). The tree set comes in as new trees |

The square's larger cobble passes on colour; R2 changes its stone size, which the check does not measure. `art/edges/audit.json` (section 9) holds props and rooms only since 2027-01-01; whole outdoor areas are in `art/style/areas.json`. A fix that replaces an image removes its entry in the same pull request. No new entry is added for a new area without a fix and Matt's yes.
