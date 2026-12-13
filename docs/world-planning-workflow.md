# World planning workflow v0.1 (proposal, for Matt's approval)

How Herencia's world is planned from the whole game down to one painted screen, and what Matt approves at each step. It works with [painted-area-standard.md](painted-area-standard.md) (how a screen is painted) and [art-production-workflow.md](art-production-workflow.md) (sprites and moving things).

Spoilers: every plan uses IDs for story beats, sealed places, encounters and curriculum units. Matt sees every map, sketch and picture, and never sees plot text. Sealed details stay in herencia-content `sealed/` and are named here by ID only.

## Levels

| Level | What it is | Example |
|---|---|---|
| World | Every area, the routes between them, play order | waking world, dream world |
| Area | One place with its own palette and character | main village |
| Section | One part of an area with its own job and look | square, main street and bridge |
| Screen | One painted 688x384 image (640x360 plus 32 px overlap on each joined edge) | square screen 01 |

The world must feel like one place. That comes from shared design rules, so each level inherits the rules above it and may only narrow them:

- **Game rules**, the same everywhere: scale, camera, sun direction, value structure, outline rules, layers, joins. These live in the painted-area standard.
- **Area rules**: the area palette (64 colours or fewer, in ramps with fixed roles), building kit, ground materials and a life recipe (like `painted/square-recipe.md`).
- **Section rules**: a section palette taken from the area palette. It keeps the area's ground, stone, structure and shadow ramps and may change the accent, foliage and light ramps, so a section can feel different but still be the same place.

## Stages and approvals

Matt approves every stage of every section until he decides that spot checks are enough. A phone walk is optional at every stage and never a gate.

### 1. World map
- **Inputs:** HQ's area list and connections from canon (IDs, play order, story and curriculum needs by ID, waking or dream).
- **Output:** `world/plan/world-map.json` plus a diagram: areas, routes, gates, which areas the player revisits, and rough size in sections. No map count or schedule is committed until the village has shown what an area costs.
- **Matt approves:** the area list, connections and play order.

### 2. Area plan
- **Inputs:** HQ's area sheet (residents, story needs, usable Spanish, sound), as the village already has.
- **Output:** an area plan with:
  - Section map: the sections, how they connect, exits to other areas, and the player's main route through them.
  - Landmarks: what can be seen from where, so the player can find their way.
  - Placement list: every story, encounter, specimen and curriculum need by ID, with the section that holds it.
  - Area rules: palette, building kit, ground material swatches and a life recipe.
  - Screen estimate and PixelLab budget for the area.
- **Matt approves:** the section map, and then the palette and area rules.

### 3. Section sketch
- **Output:** a layout sketch at true scale (like square v7), a section palette, and the section's entries in the area's **join ledger**.
- **Join ledger** (`joins.json` per area): one entry per shared screen edge, with:
  - the y (or x) of every ground line that crosses it (kerbs, sidewalk edges, steps, walls);
  - the ground material on each stretch;
  - every object that crosses the edge (wires, strings, paths), with its position;
  - which screen is painted first and which one copies the strip.
  Every sketch is drawn to match the ledger, which is how screens join without the cobble and edge-height mismatch found at the first join. The sketch is gate 1 (plan) of the section pipeline, so it also carries the building ledger and the prop ledger.
- **Matt approves:** the sketch, the section palette and the screen cut lines.

### 4. Paint (gated, D-061)
- Painting follows the gates in [art-section-pipeline.md](art-section-pipeline.md): brief and reference board, plan (building and prop ledgers on the section canvas), structure (facade kit plus scripted ground, screens cut as crops of one canvas), dressing (props and people), then in game. Screens are never painted one at a time (D-060).
- **Matt approves:** the plan and the structure of every section. Dressing and the in-game section are spot checks unless he asks to see them.

### 5. Section data and validation
- **Output:** each screen's walk outline, solid areas, walk-behind cutouts with base lines, overhead layer, light map, lamps, NPC spots, routines and exits, as content JSON. Nothing is hand-placed in a script any more.
- **Validator checks:**
  - every walkable point can be reached from the entry, and every exit leads back;
  - every placement on the area plan is in its section and can be reached;
  - the joins match the ledger (same ground lines on both sides, and the walk outline continues across the edge);
  - images are the right size, use the section palette, and stay within the phone budget;
  - the lights on screen stay within budget.
- Reports show IDs, counts and errors only.
- **Matt approves:** the section in the game. When he plays it, he decides whether that is on the phone or the desktop.

An area is done when all its sections are approved. A section that changes after approval goes back to the stage the change touches.

## Where things live

- **Engine repo** (`herencia`): this workflow, the painted standard, schemas, validator checks, tools, and the Pueblo de Pruebas test area.
- **Content repo** (`herencia-content`): `world/plan/` (world map, area plans, join ledgers, sketches), area palettes and recipes, and the canonical painted packs. Sealed references stay in `sealed/` and are cited by ID.

## Engine work

1. Done (D-055): schemas for the world plan (areas, routes, palettes, sections, join ledger) and painted screens (layers, outline, solids, cutouts, lights, spots, spawns, exits).
2. Done (D-055): validator checks from stage 5, listed in [validator.md](validator.md).
3. Done (D-055): square screens 01 and 02 read from `content/village_greybox/painted/square.json`.
4. Not started: a tool that draws a join-ledger overlay onto layout sketches and checks a finished painting against the ledger.
