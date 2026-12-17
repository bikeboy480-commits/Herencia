# Art asset contract v0.1

Technical contract between the Art Studio and the engine. It answers ChatGPT's Art Direction Handoff 0.2. The validator enforces every rule marked **[checked]**. Rules marked **[runtime]** are implemented in `game/`. Everything else is a convention that review catches.

Approved by Matt (Handoff 0.2): 640x360 native viewport, 32x32 tiles, partial tiles at the viewport edge, bounded player-following pixel-aligned camera, centered small interiors, independent UI overlays, 48x64 character frame, 40 to 48 px visible height, four directions, three walk frames, bottom-center anchor (D-067, 2026-12-15: character sheets may add four diagonal rows, all four or none). The rest of this document is the technical director's proposal built on those decisions.

Benchmark illustrations are references only and never go in a pack.

## 1. Viewport and camera [runtime]

| Setting | Value |
|---|---|
| Native viewport | 640x360 minimum. Wide view: always 360 tall, widened to fill wider screens up to 864x360 (2.4:1). Pixel 9 (2424x1080) = 808x360. |
| Stretch | `viewport` mode, `integer` scale (1280x720 = 2x, 1920x1080 = 3x, 2560x1440 = 4x). The `ScreenFit` autoload sets the width (`ScreenMetrics.view_for`); bars remain only where the screen is not a whole multiple of 360 tall or is wider than 2.4:1. |
| Texture filter | Nearest, project-wide |
| Pixel snap | `snap_2d_transforms_to_pixel` and `snap_2d_vertices_to_pixel` on |
| Visible area | 20 x 11.25 tiles. Partial tiles at the edges are expected. |

Camera: `game/scripts/camera/pixel_camera_2d.gd` (`PixelCamera2D`).

- Follows a target node whose position is the feet anchor. Framing point is the anchor plus `follow_offset`, default `(0, -16)`, so the body sits at screen center rather than the feet.
- The target position is rounded before use and the camera position applied each frame is always whole pixels.
- Bounded by the map rectangle `bounds` (pixels). When the map is narrower or shorter than the viewport on an axis, the camera centers the map on that axis. This covers small interiors and corridors.
- Smoothing is off by default. When on (`smoothing_speed > 0`), it runs on an internal unrounded position and only the rounded value is applied, so it cannot produce subpixel offsets.
- Godot's built-in Camera2D smoothing and limits stay off. Call `snap_now()` after teleports and room changes.
- UI lives on `CanvasLayer` nodes, so it is positioned in viewport pixels independent of the camera. Overlays (dialogue panel, sign view, menu, Field Guide) keep their 640x360 layout, centred in the wide view (`ScreenMetrics.center_ui`); their dim shades cover the whole view. Touch controls use the whole width (stick at the left edge, buttons at the right).
- Section width: a section narrower than the view is centred with the backdrop showing at its sides. On a 20:9 phone a 688 px section shows about 60 px of backdrop per side. Outdoor sections meant to fill phones should be at least 864 px wide (or join neighbours across the screen edge).
- Dialogue overlay and conversation framing follow `docs/framing.md` (approved): panel top edge at or below y = 196, both speakers' full 48x64 frames on screen with at least 10 px between frame bottoms and the panel top. With the `[24, 60]` anchor, each speaker's anchor must sit between screen y 60 and 182 and screen x 24 and (view width - 24), 616 on a 640 view.
- `begin_conversation(speakers)` moves the camera the least distance that satisfies this, snaps there before the panel opens and holds until `end_conversation()`. It stays inside the map when it can. When it cannot, it passes the map edge (Matt, 2026-12-04) and reports `out_of_bounds`; the area past the edge shows the clear color, #191D27 (Art Studio Release 0.1). It reports `fits = false` if the speakers are too far apart to frame at all; the camera still holds a best-effort center, so the dialogue caller must check `fits` before opening the panel and apply a fallback that restores full visibility first (for example bringing the speakers closer).
- Level design rule, so the fallback stays rare: in scrolling maps, conversation spots (speaker anchors) sit at least 178 px (about 6 tiles) above the map's bottom edge and 60 px below its top. In small centered interiors, they sit no lower than 2 px below the room's vertical center.

## 2. Character sprites

### Frame and anchor [checked]

| Item | Value |
|---|---|
| Frame cell | 48 x 64 px |
| Anchor | `[24, 60]`, a pixel edge inside the cell. Column 24 is the boundary between pixel columns 23 and 24; row 60 is the boundary below pixel row 59. |
| Feet baseline | Pixel row 59 is the lowest opaque row of every idle frame. |
| Foot margin | Rows 60 to 63 stay empty in idle frames. Walk frames may use them for a stepping foot drawn lower in three-quarter view. |
| Visible height | 40 to 48 px measured on the idle down frame, so the head starts between rows 12 and 20. Rows above are headroom for hair, hats and props. Checked as a warning. A sprite with `"build": "child"` expects 28 to 39 px (D-056); `"build": "short"` (a short or squat adult) expects 32 to 40 px. |
| Horizontal | Center the body on column 24. Not checked, because poses are asymmetric. |

In Godot: `Sprite2D.centered = false`, `offset = (-24, -60)`. The node position is the feet contact point, the y-sort key and the camera target.

### Sheet layout and frame order [checked]

One PNG per character, frames packed on a grid of 48x64 cells with no gutters or margins.

| | Column 0 | Column 1 | Column 2 |
|---|---|---|---|
| Row 0 | down, neutral | down, step A | down, step B |
| Row 1 | left, neutral | left, step A | left, step B |
| Row 2 | right, neutral | right, step A | right, step B |
| Row 3 | up, neutral | up, step A | up, step B |

- Row order is always down, left, right, up.
- Column 0 is the neutral standing pose and doubles as the idle frame. Step A has the character's left foot forward, step B the right foot.
- The base walk sheet is 144 x 256 px. Further animations (interact, emotes, later idles) add rows below, each declared in the sprite definition.
- No runtime mirroring for the protagonist: the satchel makes left and right different, so both are drawn. Symmetric NPCs may declare `"mirror": {"left": "right"}` and omit the left row.
- No ground shadow in the sheet. The engine draws one shared shadow at the anchor (asset to be supplied later as `assets/fx/shadow_small.png`).

### Animation timing and idle [runtime defaults, data in the sprite definition]

| Animation | Sequence | Timing |
|---|---|---|
| `walk` | columns `1, 0, 2, 0` (step A, neutral, step B, neutral), looping | One step per 16 px moved (`advance_px: 16`). At the default walk speed of 120 px/s that is 133 ms per step and one full cycle per 2 tiles. `frame_ms: 133` is the fallback for walking in place. |
| `idle` | column `0`, one frame | Static. `frame_ms` is ignored for single frames. |

- Starting to move shows step A immediately. Stopping returns to column 0 of the current direction immediately.
- Turning in place changes the row and keeps column 0.
- Walk speed is a tuning value in config (D-013), not in art data. If it changes, `advance_px` keeps strides matched.
- Idle variations (blink, breathing, fidget) are optional extra rows, named `idle_<name>`, and are deferred until the movement system exists.

### Collision footprint [checked for bounds]

| Item | Value (relative to anchor) |
|---|---|
| Footprint | `{ "x": -10, "y": -10, "w": 20, "h": 10 }`, cell pixels 14 to 33 by 50 to 59 |
| Interaction probe (proposed) | 16 x 16 box touching the footprint on the facing side |

A 20 px wide footprint passes a one-tile (32 px) doorway with 6 px clearance on each side. The 10 px depth lets characters overlap in three-quarter view without merging. The footprint is per sprite data, so wide NPCs can differ; the validator only checks it stays inside the frame.

## 3. Other sprite classes

`class` is one of `character`, `creature`, `prop`, `effect`. Only `character` is held to the 48x64 frame and `[24, 60]` anchor. Other classes choose a frame size in multiples of 8 px (up to 256) and an anchor, and follow the same sheet rules. Grounded classes (`character`, `creature`) get the idle baseline check.

Static creatures and props on a map are map objects with a `sprite` (D-054):

- The node position (the anchor) is the bottom center of the object's cells, on their bottom edge like object tiles, so a player standing in the same row sorts behind it.
- Non-directional sheets use `"row"` animations. One animation per pose (for example `idle` and `low`), single frame. The object shows the first frame of its `animation`.
- Draw facing left when there is a choice; the engine does not mirror object sprites.
- Collision is the object's `solid` cells, not the sprite `footprint`. Size the object to the ground contact (legs or base), not the full silhouette.
- Conversation framing keeps the sprite's whole frame rectangle (not 48x64) on screen and above the dialogue panel, with the usual 10 px clearance. Keep frames tight: empty frame rows still count.

## 4. Terrain atlas and autotiling

### Atlas [checked]

- One PNG per tileset, 32x32 cells, no margins or spacing. Width and height are multiples of 32, at most 2048. A width of 256 px (8 columns) is recommended.
- Every region a definition uses must be inside the atlas, non-empty and not overlap another region.
- Ground-layer tiles are fully opaque. Other layers may use transparency (alpha 0 only, see section 7).

### corner16 autotile block [checked, runtime helper tested]

Each terrain transition is a 4x4 block of 16 tiles. A tile's mask records which of its four corners show the upper terrain:

```
mask = NW*1 + NE*2 + SW*4 + SE*8
tile for mask m sits at column m % 4, row m // 4 inside the block
```

| | col 0 | col 1 | col 2 | col 3 |
|---|---|---|---|---|
| row 0 | 0 none | 1 NW | 2 NE | 3 NW+NE |
| row 1 | 4 SW | 5 NW+SW | 6 NE+SW | 7 NW+NE+SW |
| row 2 | 8 SE | 9 NW+SE | 10 NE+SE | 11 NW+NE+SE |
| row 3 | 12 SW+SE | 13 NW+SW+SE | 14 NE+SW+SE | 15 all |

- Mask 0 is plain lower terrain, mask 15 plain upper terrain.
- This maps to Godot's "Match Corners" terrain mode. `game/scripts/art/corner_terrain.gd` assigns the peering bits, and a headless test paints terrain in Godot 4.7.2 and confirms it picks the expected tiles.
- Godot leaves cells at the edge of a painted area empty when unpainted neighbors are ignored. Tools paint with `ignore_empty_terrains = false`, and map authors paint one ring of cells beyond the camera bounds.
- `python tools/art/terrain_template.py out.png --scale 4` writes a guide image of the 16 masks for artists to paint over.
- Full-cell variants of a terrain are separate 1x1 ground tiles with `"terrain"` and an optional `"weight"`.
- Animated tiles (water) put their frames to the right of the origin, one region apart, matching Godot's atlas animation layout.

Why corner16 and not the 47-tile blob set: one third the drawing per transition, and corner matching suits soft natural edges such as grass, dirt, sand and water. Hard architectural edges are drawn as individual tiles.

## 5. Layer ordering and occlusion

Back to front inside a map scene:

| Order | Node | Contents | Y-sort | z_index |
|---|---|---|---|---|
| 1 | `Ground` (TileMapLayer) | Opaque terrain, corner16 ground blocks, water | no | -20 |
| 2 | `GroundDetail` (TileMapLayer) | Decals, paths, flowers, transition overlays with transparency | no | -10 |
| 3 | `Objects` (y-sorted Node2D) | Object tiles (y-sorted TileMapLayer), characters, props | yes, by anchor y | 0 |
| 4 | `Overhead` (TileMapLayer) | Canopies, roof eaves, arches: always above characters | no | 20 |
| 5 | Effects overlay | Weather, lighting, world tint (later) | no | 30 |
| UI | `CanvasLayer` layer 10 | Dialogue, Field Guide, HUD (screen space) | n/a | n/a |
| Debug | `CanvasLayer` layer 100 | Debug overlays | n/a | n/a |

- Tall objects (trees, signs, market stalls) are single multi-cell tiles (`size`, for example `[1, 2]`) on the `objects` layer, sorted by their bottom edge. Splitting a tree into separate tiles breaks sorting.
- Collision for tall objects covers only their base, so characters can walk behind the upper part.
- Structures taller than two cells put their upper part on `Overhead`. The player then passes fully behind it.
- Interactable spots must never be fully hidden by `Overhead`. Whether a hidden player needs a silhouette is decided in playtesting (see acceptance criteria).
- Waking and dreaming maps use the same layer stack.
- Proposed physics layers: 1 world, 2 characters, 3 interactables, 4 triggers.

## 6. Texture import settings [runtime, guarded by a Godot test]

Project defaults in `game/project.godot` (`[importer_defaults] texture`):

| Setting | Value |
|---|---|
| `compress/mode` | 0 Lossless |
| `mipmaps/generate` | false |
| `detect_3d/compress_to` | 0 Disabled (never switch to VRAM compression) |
| `process/fix_alpha_border` | true |
| `process/premult_alpha` | false |
| `process/size_limit` | 0 |

Filtering is not an import setting in Godot 4: the project default canvas texture filter is Nearest and repeat stays off. Pack PNGs are imported with these defaults when the build copies packs into `game/content/`, so no per-file `.import` is needed in packs. Files under `game/` commit their `.import` and `.uid` files. Bitmap UI fonts, when they arrive, use antialiasing off, hinting none and subpixel positioning off.

## 7. Image format [checked]

- PNG, 8-bit RGBA or indexed color. 16-bit, grayscale and RGB without alpha are rejected.
- At most 2048 x 2048 px (keeps Android open).
- `sprites` and `tilesets` use alpha 0 or 255 only. No soft edges or semi-transparent shadows; the engine draws shadows and effects.
- Colors: only Herencia-48 palette colors in the categories the palette file lists (default `sprites`, `tilesets`). Enforced once `art/palette/herencia-48.json` exists; see `art/palette/README.md`.
- No color profile is relied on. Author in sRGB.

## 8. Directories and naming [checked]

Inside a pack:

```
assets/
  sprites/characters/<name>.png
  sprites/creatures/<name>.png
  sprites/props/<name>.png
  sprites/effects/<name>.png
  tilesets/<name>.png
  portraits/<name>.png
  guide/<name>.png           Field Guide illustrations
  ui/<name>.png
  fx/<name>.png
  audio/voice|sfx|music|ambience/<name>.ogg|.wav
sprites/*.json               sprite definitions (kind "sprites")
tilesets/*.json              tileset definitions (kind "tilesets")
```

- Names are lowercase `[a-z0-9_]`, no spaces, hyphens or capitals. Subfolders are allowed under each category with the same rule.
- Sprite image folders match the sprite class.
- Recommended IDs: `<ns>.spr.<name>` for a sprite and `<ns>.ts.<name>` for a tileset, with `<name>` equal to the image file name. The protagonist is `<ns>.spr.protagonist` until names are decided.
- Variants use a suffix: `<name>_alt`, `<name>_02`.
- Sealed packs use opaque file names.
- Art source files (`.aseprite`, `.psd`, `.kra`, loose frames such as `protagonist_walk_down_0.png`) never go in a pack. Keep them in an `art-src/` folder outside `content/`.
- Every asset file must be referenced by a document, or the validator warns.

## 9. Definitions

Sprite definition (placeholder IDs):

```json
{
  "kind": "sprites",
  "schema_version": "0.1",
  "sprites": [{
    "id": "smp.spr.protagonist",
    "class": "character",
    "image": "assets/sprites/characters/protagonist.png",
    "frame_size": [48, 64],
    "anchor": [24, 60],
    "footprint": { "x": -10, "y": -10, "w": 20, "h": 10 },
    "animations": {
      "idle": { "rows": { "down": 0, "left": 1, "right": 2, "up": 3 }, "sequence": [0], "frame_ms": 1000, "loop": true },
      "walk": { "rows": { "down": 0, "left": 1, "right": 2, "up": 3 }, "sequence": [1, 0, 2, 0], "frame_ms": 133, "advance_px": 16, "loop": true }
    }
  }]
}
```

Tileset definition:

```json
{
  "kind": "tilesets",
  "schema_version": "0.1",
  "tilesets": [{
    "id": "smp.ts.village",
    "image": "assets/tilesets/village.png",
    "tile_size": 32,
    "terrains": ["grass", "dirt", "water"],
    "blocks": [
      { "id": "dirt_on_grass", "layout": "corner16", "origin": [0, 0], "lower": "grass", "upper": "dirt", "layer": "ground" }
    ],
    "tiles": [
      { "id": "tree_a", "origin": [4, 0], "size": [1, 2], "layer": "objects", "collision": [{ "x": 8, "y": 40, "w": 16, "h": 24 }] },
      { "id": "water_a", "origin": [5, 0], "layer": "ground", "terrain": "water", "animation": { "frames": 2, "frame_ms": 250 } }
    ]
  }]
}
```

Characters link to their field sprite with `"sprite": "<ns>.spr.<name>"`. Schemas: `schemas/sprites.schema.json`, `schemas/tilesets.schema.json`.

## 10. Validation codes

| Code | Rule |
|---|---|
| E_ASSET_PATH | Asset path, name, extension or category folder breaks section 8 |
| E_IMAGE_FORMAT | Not a PNG, or not 8-bit RGBA or indexed |
| E_IMAGE_SIZE | Larger than 2048 x 2048 |
| E_IMAGE_ALPHA | Semi-transparent pixels in `sprites` or `tilesets` |
| E_IMAGE_PALETTE | Colors outside the master palette (count only) |
| E_PALETTE | Palette file invalid |
| E_SPRITE_CONTRACT | Character frame, anchor, required animations or directions wrong; bad mirror |
| E_SPRITE_SHEET_SIZE | Sheet is not a whole number of frames |
| E_SPRITE_FRAME_RANGE | Animation row or column outside the sheet |
| E_SPRITE_EMPTY_FRAME | Referenced frame is fully transparent |
| E_SPRITE_FOOTPRINT | Anchor or footprint outside the frame |
| E_TILESET_GRID | Atlas size not a multiple of 32 |
| E_TILESET_BOUNDS / E_TILESET_OVERLAP | Region outside the atlas, or two regions share cells |
| E_TILESET_TERRAIN | Block terrains equal, or terrain variant not 1x1 ground |
| E_TILE_EMPTY / E_TILE_NOT_OPAQUE | Empty region, or ground tile with transparency |
| E_TILE_COLLISION | Collision rectangle outside its tile |
| W_SPRITE_BASELINE | Idle frame's lowest opaque row is not anchor row minus 1 |
| W_SPRITE_HEIGHT | Character idle down frame outside 40 to 48 px tall |
| W_ASSET_UNUSED | Asset file not referenced (not raised for `assets/painted/props/`, the Placer's prop library) |

CI runs the validator with `--strict`, so warnings also block a merge.

## 11. Deferred acceptance criteria

Gameplay checks that need systems not built yet. Each must pass before its system is marked done.

| ID | System | Criterion |
|---|---|---|
| AC-ART-01 | Movement | At the default walk speed, the walk cycle shows no foot sliding; one cycle covers 2 tiles. |
| AC-ART-02 | Camera | Walking in all eight input directions at 1x, 2x and 3x shows no shimmer, seams or player jitter against tiles, with smoothing off and on. Checked on Matt's machine. |
| AC-ART-03 | Camera, UI | Partial tile rows at the top and bottom read as intentional; dialogue and HUD overlays never cover the player in any camera position. |
| AC-ART-04 | Camera | Small interiors are centered; the out-of-bounds area shows the clear color #191D27. |
| AC-ART-05 | Movement | The 20x10 footprint passes one-tile doorways and corridors without snagging and slides along walls. |
| AC-ART-06 | Rendering | Characters sort correctly in front of and behind 1x2 objects and each other; `Overhead` always covers characters. |
| AC-ART-07 | Rendering | No interactable spot is fully hidden; decide whether a silhouette for hidden characters is needed. |
| AC-ART-08 | Tile tooling | A TileSet builder generates Godot TileSets from `tilesets` documents, including corner16 terrains, multi-cell texture and y-sort origins at the base row, collision and animation. |
| AC-ART-09 | Art review | The protagonist at 40 to 48 px reads clearly against the testing village tiles at 1x, in both waking and dreaming palettes. |
| AC-ART-10 | Display | Non-integer window sizes letterbox cleanly; fullscreen at common monitor sizes picks the largest integer scale. |
| AC-ART-11 | Android | Phone resolutions (for example 2400x1080 at 3x) letterbox cleanly and all textures stay within 2048 px. |
| AC-ART-12 | Dialogue UI | Camera framing is implemented and tested headless. Remaining: the dialogue caller checks `fits` and never opens the panel on `fits = false` without a fallback that restores full visibility; with the real panel, both speakers stay fully visible with 10 px clearance throughout; verified with a two-line prompt plus three replies, a multi-page prompt and scrolling wrapped replies. |

## 12. Next Art Studio deliverables

1. Protagonist walking sheet: `assets/sprites/characters/protagonist.png`, 144 x 256, layout in section 2, plus its `sprites` definition. Canonical, so it lands in a `herencia-content` pack.
2. Noncanonical testing village tileset: `assets/tilesets/<name>.png` plus a `tilesets` definition, in the Pueblo de Pruebas pack in this repo. Minimum: grass, dirt and water terrains, two corner16 blocks, one 1x2 tree, one animated water tile, a few ground decals and one overhead piece.
3. `art/palette/herencia-48.json` with the 48 approved colors and the categories they apply to.
