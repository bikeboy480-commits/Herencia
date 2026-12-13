# Retrospective: the main village square, and our art rules against industry practice

Date: 2026-12-13. Scope: the painted square (9 screens, c2r1 to c4r3), from the first still on 2026-12-11 to preview v19. Rules reviewed: [ART_STANDARDS.md](ART_STANDARDS.md) (engine PR 76, D-060), [painted/scale-and-props.md](painted/scale-and-props.md), [painted-area-standard.md](painted-area-standard.md), [painted/square-recipe.md](painted/square-recipe.md), [art-production-workflow.md](art-production-workflow.md), [world-planning-workflow.md](world-planning-workflow.md). Spoiler safe: art and process only.

Matt adopted all nine recommendations on 2026-12-13 (D-061). How they apply: [art-section-pipeline.md](art-section-pipeline.md).

## 1. Verdict

Starting with the square was the right call. It is the densest, most varied section of the village, so it hit nearly every problem the rest of the game will hit: scale, seams, building quality, prop logic, crowds, frame rate on the phone. Every one of those now has a written rule, and most have an automatic check. The result looks like one place, at the quality of the gorge benchmark, and it ran at 60 fps on the Pixel 9.

It was also expensive, and most rules were written after Matt found the problem, not before. By my count from the notes, the square used about **860 PixelLab generations** (stills, screen paintings, repaints, about 400 on props and stalls). The village plan estimated about 890 for all 26 screens. It took **19 preview versions**, and Matt caught about 15 issues himself that my own review should have caught. The rules we have now would have prevented most of them. The remaining gap is mainly about *order of work* and *building facades*, covered below.

## 2. What worked

| Practice | Why it worked | Industry equivalent |
|---|---|---|
| Grey-box first, then one style frame, then the phone | Proved the painted look and 60 fps before committing | Blockout, then style frame and vertical slice |
| One scale: 26 px = 1 m, person 45 px, step 8 px | Ended the drift between screens (kiosk steps 5 px vs church 11 px) | Metrics or scale guide, the first page of any art bible |
| Size table plus prop library, same image everywhere | Benches, lamps and stalls now match in every screen at zero extra cost | Prop kit or asset library |
| One palette per area in locked ramps; one cast palette | Colours hold across screens; characters fit every area | Palette lock, LPC-style shared ramps |
| Ground laid by script on one section canvas, screens cut as crops | Seams identical by construction; quilting from one sample is free | Tilesets and autotiling solve the same problem; image quilting (Efros and Freeman) is the established method for textures |
| Validator checks in CI (seams, prop ledger, size, palette, clipping) | Rules are enforced, not remembered | Most indie teams rely on eyes only; this is ahead of typical practice |
| Prop ledger: owner, purpose, anchor | Turned "it feels off" into a rule a script can check | Set dressing and environmental storytelling briefs |
| Composition by script, not by hand | Any fix re-renders everything; nothing is lost | Non-destructive layered source files |
| Matt pin-comments on previews | Precise, located feedback | Paint-over feedback on screenshots (used on The Sims) |

## 3. What failed, and why

| Problem | Versions to fix | Root cause |
|---|---|---|
| Freehand screens drifted in scale | v1 to v3 of c3r2 | No metrics before painting. Fixed by the scale table and prop library. |
| Props cut off at canvas edges (7 of 9) | 2 rounds | Prompts said "fill the canvas". Fixed by margin rule and prop_check. |
| Market stall layout rejected twice, then the angle | about 270 generations | We generated before deciding how a real tianguis is laid out. Layout logic came after art. |
| Floating props (planters, tables, stands in open plaza) | v15 to v16 | Props were placed to fill space, not for a reason. Fixed by the ledger rule. |
| Person standing on a roof | v16 | People were placed by hand with no walkable-ground check. Now a rule; validator covers props, not yet preview people. |
| Two cobbles, two sidewalks, cut windows at joins | v16 to v19 | Each screen was painted alone and "matched" afterwards. Fixed by one canvas and scripted materials. |
| Three buildings off scale or lower detail (one at 1.4x) | v18 to v19 | Facades are generated whole by PixelLab and nothing measured them. The 2026-12-11 scale audit of screens 01 and 02 measured doors once, but it was a one-off, not a standing gate. Being closed now with a buildings ledger and E_BUILDING_SCALE in PR 76. |

Three patterns sit under the table:

1. **Rules arrived reactively.** Six of the seven rows became rules only after Matt saw the problem. The cheap time to write a rule is before the first generation.
2. **Structure and dressing were mixed.** We placed props and people (dressing) while the ground and buildings (structure) were still changing, so each structural fix forced re-dressing. v13 to v19 were mostly this.
3. **Self-review checked what had rules and missed what did not.** My review passed things no checklist line covered (building scale, real-world logic). Matt was doing the art director's job and QA at once.

## 4. Gaps against industry practice

| Area | Industry practice | Us now | Gap |
|---|---|---|---|
| **Building construction** | Modular kits on a grid: wall, door, window, balcony, roof and trim pieces at fixed sizes, then unique paint-over and decals. Few pieces, many combinations. | Each facade generated whole by PixelLab; sizes checked after | **Biggest gap.** Whole-facade generation is where scale and detail drift come from. We already have the kit rules in text (square-recipe: shared kit plus unique combination) but not as parts. |
| **Pipeline gates** | Blockout, proxy, approved concept, final assets, set dressing, lighting. Each gate approved before the next starts. | Gates for style frame and batches; not for structure vs dressing inside a section | Dressing started before structure was locked (pattern 2) |
| **Visual style guide** | Art bible with pictures: scale lineup, do and don't pairs, golden references per asset kind | Strong text rules, few pictures | No single sheet showing "this is right, this is wrong" |
| **Reference** | Photo reference boards per location, used before layout | Matt's knowledge, found in review | Real-world layout logic (tianguis, arcades, curb life) is learned at review time |
| **Pixel density** | One pixel scale across the screen; no mixels | Implicit; PixelLab outputs at native size | Not checked; a downscaled or upscaled asset would pass |
| **Provenance** | Each asset records source, prompt, refs, seed, cost | Job ids in thread notes; generation counts estimated | No per-asset record in the catalog; budget is reconstructed from memory |
| **Source of truth** | Layered sources in version control; one build command | Composition scripts are scratch files in project files (square_preview to square_preview13, compose_cXrY) | Not in a repo, not reproducible from a clean checkout |
| **Tiles vs painted** | Tile-based JRPGs get seams and reuse for free; hand-painted games (Eastward) get uniqueness at a high hand cost | Hybrid: scripted ground (tile-like), painted architecture, prop library | Good hybrid. The weak layer is architecture, which is the only fully freehand layer left |
| **AI QA** | Anchor references, curation, palette lock, human cleanup, technical checks | All present and written in ART_STANDARDS section 6 | At or above common practice. Missing only provenance and a density check |
| **Feedback loop** | Recurring feedback becomes an "aesthetic checklist" (The Sims); feedback is front-loaded where change is cheap | Same-day rule capture (ART_STANDARDS section 8) | Good. Missing: a pre-production pass that asks "what will Matt flag?" before generation |

## 5. Recommendations (Matt decides)

In priority order. Costs are my estimates.

**R1. Section gates: structure before dressing.** (Recommended, no cost.) Each section goes through four approvals, and nothing from a later gate is made before the earlier one passes:
1. *Plan:* flat layout from the kit at true scale, with the building ledger (sizes, storeys, door and window counts) and the prop ledger (owner, purpose, anchor) on the plan. Matt approves the plan, not pixels.
2. *Structure:* buildings and ground on the section canvas. Automatic seam and scale checks pass. Matt approves.
3. *Dressing:* props and people placed from the approved ledger. Ledger checks pass. Matt approves.
4. *In game:* lighting, crowd, phone capture.
A change to structure after gate 2 reopens gate 2 only for that building.

**R2. Village facade kit.** (Recommended, about 60 to 100 generations once, then savings on every section.) Cut doors, windows, balconies, awnings, base bands, trims and roof edges out of the best approved facades (free), add missing parts with PixelLab at table size, and build facades by composing parts on a wall of the right height and colour. PixelLab then only adds weathering and unique extras by inpaint. Door and window sizes become correct by construction, and detail density matches because every building shares parts. This is the standard modular-kit approach and the same logic as our prop library. A 10-generation test of PixelLab's `create_building_kit` is optional; it is built for interiors and grids, so I expect our own kit to fit better.

**R3. One-page visual style sheet per area.** (Recommended, free.) Scale lineup (person, child, door, window, storey, step, bench, lamp, stall, tree), the two ground materials, three approved facades, and four do and don't pairs taken from this square's history (cut window, two sidewalks, floating planter, 1.4x door). Used as the reference in review and as a style source for PixelLab.

**R4. Reference board before each section plan.** (Recommended, free for me; a few minutes for Matt.) Real photos for the section's places (market rows, arcade cafés, curb life, street ends). Matt adds any photos he knows. Layout logic is checked against it at gate 1, not at gate 3.

**R5. Put the compositor in the content repo.** (Recommended, half a day.) Move the section build (materials, seams, compose, preview) from scratch scripts into herencia-content `art-src/main_village/square/` with one command that rebuilds every screen and preview from sources. Needed anyway for the engine port, and every later section reuses it.

**R6. Provenance and budget in the catalog.** (Recommended, small engine change.) Each catalog entry records PixelLab job id, tool, reference files, generations used and gate approved. A short script sums spend per section, so budget is measured, not recalled.

**R7. Extra automatic checks.** (Recommended, small.) People in previews use the same walkable-ground check as props (no feet on roofs). A pixel-density check flags assets that were scaled (repeated 2x2 blocks). Both go in the validator and the preview tools.

**R8. Re-estimate the village budget.** (For Matt's information.) The square used about as many generations as the plan gave the whole village. With R1, R2 and the material scripts, I expect remaining sections at roughly 40 to 60 generations per screen, about 700 to 1,000 for the other 17 screens. That fits the Tier 3 month (10,000) easily, but the plan's 890 figure should be replaced by a measured one after the next section.

**R9. Pre-generation checklist.** (Recommended, free.) Before any generation, the brief answers: what size (table), what view, who owns it, where it stands, what real-world reference, which style anchor. This is the "what would Matt flag" pass done before spending, not after.

Not recommended: switching the village to a full tileset. Our scripted ground already gives tile-level seam safety, and the painted architecture is what makes the square look as it does. The fix is to make architecture modular, not to drop painting.

## 6. Sources

- LPC style guide (shared scale, perspective, palette and light rules for many artists): https://lpc.opengameart.org/static/LPC-Style-Guide/build/styleguide.html
- 80 Level, "The stages of environment art in gamedev" (blockout, proxy, modular kits on a grid, gates): https://80.lv/articles/the-stages-of-environment-art-in-gamedev
- Game Developer, "Keeping up with The Sims: managing large scale game content production" (aesthetic checklist, fixed review stages, screenshot paint-over, sample runs): https://www.gamedeveloper.com/business/keeping-up-with-the-sims-managing-large-scale-game-content-production
- Relish Games, "Generative AI for 2D game art" (anchor references, curation, palette standardisation, human cleanup, technical checks): https://relishgames.com/journal/generative-ai-for-2d-game-art-tools-and-techniques/
- Game Developer, Eastward creators on pixel art (hand-made environments, cost of full handcraft): https://www.gamedeveloper.com/art/eastward-s-creators-share-insights-on-making-pixel-art-adventures
- Boris the Brave, "Beyond basic autotiling" (tile-based seam solutions): https://www.boristhebrave.com/2021/09/12/beyond-basic-autotiling/
- Efros and Freeman, "Image quilting for texture synthesis and transfer" (the method our cobble material uses): https://people.eecs.berkeley.edu/~efros/research/synthesis.html
- "My fascination with mixels" (consistent pixel density rule): https://yari-pixels.github.io/Articles/mixels.html
