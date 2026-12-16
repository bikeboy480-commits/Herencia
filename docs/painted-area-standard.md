# Painted Area Standard v0.1 (approved by Matt 2026-12-11)

One standard every painted area meets. Each area then adds its own palette and rules (village palette: `docs/painted/village-palette.png` and `.json`). Painted areas replace the old 32 px tile look and may exceed the old scenery limits (48 colours, tiles, one atlas). Characters and UI keep Herencia-48 and the 48x64 frame everywhere, so the cast reads the same in every area.

## 1. Scale and camera
- 640x360 screen, 1 art pixel = 1 game pixel, no smoothing or mixed pixel sizes.
- Same high three-quarter view everywhere. Sun from the upper left, always.
- Characters 40 to 48 px tall. Doors 52 to 60 px (taller than a person), windows about 30 px, one storey with its roof about 100 to 120 px, steps 8 px. Decided by Matt 2026-12-11 after the first still: at smaller scale "it all gets lost".
- Layout sketches may be drawn smaller. Every painting is made at this scale, and a scale check with villagers at true size goes with each still.
- 32 px cells stay as the hidden grid for walking, routines and checks. The art no longer has to line up with it.

## 2. Palette
- Each area has one palette of up to 64 colours, built as ramps with fixed roles: shadow, stone, ground, structure, foliage, water and sky, accents, light.
- Generated paintings are snapped to the area palette, with no dithering unless the area allows it.
- Shadows are cool and coloured, never pure black. Each area has one warm light colour for lamps and windows.

## 3. Readability
- Walkable ground stays in the middle values, so people stand out by value as well as colour.
- No hard black outlines on scenery. Characters keep their darker outline.
- Where you can walk must be readable at a glance. Edges, steps and drops look different from the floor.

## 4. Layers (every screen)
1. Ground painting: everything flat.
2. In-front pieces cut from the painting, for anything a person can pass behind (posts, awnings, tree tops, roof eaves).
3. Overhead: wires, papel picado, canopies.
4. Light: a light map for night glow, plus lamps placed as game objects.
5. Walk outline: drawn over the painting, not taken from tiles.

## 5. Joining screens
- Each screen is painted with a 32 px overlap on every shared edge. The neighbour is painted with that strip as its starting reference.
- No seam may show at 1x on the phone. Checked before any third screen is made.
- Learned at the first join (step 3, 2026-12-11): a free painting of the neighbour does not line up by itself, and the join can only hide the difference in a narrow strip. So each area fixes these before painting, and every screen follows them:
  - Ground lines: the y of each sidewalk edge, kerb and step at every shared edge, written down per area and drawn into each layout reference.
  - Ground materials: one cobble, paving and sidewalk swatch per area (stone size, mortar, ramp), given to every painting as its style reference and checked after.
  - Cross-edge objects: strings, wires and paths that cross a shared edge are placed in both layouts at the same points.
  - Fix tools: the shared strip is copied, the next 64 px are repainted to blend, and the stone ramp is matched by palette remap.

## 6. Day and night
- Paint in neutral daylight. Dusk and night come from the game's lighting, never painted in.
- Lamps, windows and shop fronts glow at night from the light map. Glow colour comes from the area palette.
- Painted sun light (cast shadows, lit highlights) is flattened and colour graded as light falls (D-068, `painted_light.gdshader`), so paintings keep their daylight shading and still read as dusk and night.
- A screen may carry a `normal` layer (walls face the street, ground and roofs face up; the main street builder writes one from its pieces). Its lights then carry a `height`, and each lamp lights the walls that face it, pools on the ground under it and leaves roofs dark. Screens without one keep the flat pool.

## 7. Life and detail
- Follows the area recipe (village: `square-recipe.md`). No dead patch bigger than about 3x3 cells except open spaces that are designed to be open.
- No painted text. Signs are painted blank, and the game draws real Spanish on them so the curriculum controls the words.

## 8. Phone budget (checked on the Pixel 9)
- Each image at most 2048 px on a side.
- Target 60 fps with the full crowd and night lighting. 45 fps is the floor.
- About 8 glowing lights on screen at most, until measured.

## 9. Approval per area
Palette, then a still of one screen, then that screen in the game (day and night), then a joined second screen, then the rest of the area.
