# Art production workflow v0.1 (proposal, for Matt's approval)

How sprites and other in-game assets are planned, made, checked and approved. Scenery is covered by [world-planning-workflow.md](world-planning-workflow.md) and [painted-area-standard.md](painted-area-standard.md).

## Who makes what (Matt, 2026-12-11)

- **Claude:** all game art, including painted scenery, sprites and everything that moves (characters, NPCs, creatures, effects, animated props), plus anything else drawn inside the game world.
- **ChatGPT:** Field Guide pages, and other non-animated illustrations Matt gives it case by case.
- **Shared reference:** every character or creature that appears both in the game and in the Guide gets a reference sheet from Claude (all four directions, palette, key details), so the Guide pages match the sprite.

## Asset kinds

| Kind | Examples | Made as |
|---|---|---|
| Character | protagonist, named NPCs | 48x64 sheet, 4 directions x 3 walk frames, extra animation rows |
| Background person | crowd and townsfolk | a few base bodies with outfit and colour variants |
| Creature | specimens and animals | sheet sized to the creature, animation list per creature |
| Animated prop | flags, fountain, papel picado, doors | small sheet, loop |
| Effect | light, dust, sparkle | short sheet, made with PixelLab's effect tools or by hand |
| Portrait | dialogue portraits, if used | one image per expression |
| UI | menus, icons, dialogue box, touch controls | sliced images |

Props that never move or get picked up are painted into the screen and are not separate assets.

## Standards

- The frame, anchor, sheet layout, timing and file rules in [art-asset-contract.md](art-asset-contract.md) stay as they are.
- **Palette (Matt, 2026-12-11):** one **character palette** for the whole game, made from the same ramps as the area palettes, so the cast looks the same everywhere and still sits right in every area. Each area's lighting tints characters in the game, not in the art. Made and approved 2026-12-11: `art/palette/herencia-cast.json`, 62 colours in 20 ramps, 40 of them shared with the village palette (D-056). 2026-12-12: + Leaf green ramp (4 colours from the village palette) for leafy creatures and props worn by characters, now 66 colours in 21 ramps, 44 shared.
- **Animation list per kind:** characters walk in 4 directions, with idle and talk as optional rows. Background people walk and idle. Creatures each get a list in their brief.
- **Variants:** background people are made from 3 to 4 base bodies per area. A variant changes the outfit, hair or colours, never the body, so the crowd looks varied without new walks.

## Stages and approvals

Matt approves every batch until he decides spot checks are enough.

1. **Catalog.** Each area plan produces the asset list for that area. Every asset gets an ID, kind, area, status (planned, draft, approved, in game), estimated generations, and a brief. The brief comes from HQ by ID; it says what the asset looks like and gives no story. The catalog lives in herencia-content `art/catalog/`.
2. **Style frame.** The first asset of each kind in each area is made alone, shown standing at 1x and 6x on the painted area it belongs in. **Matt approves.**
3. **Batch.** Further assets are made in batches of up to about 8, following the approved style frame and the method for that kind (for townsfolk, [character-art-recipe.md](character-art-recipe.md)). Claude reviews each one against [art-review.md](art-review.md) and redoes the failures before Matt sees them.
4. **Contact sheet.** Each batch is shown as one sheet: every asset in every direction at 1x and 3x, on its area background, with the walk cycle as a GIF. **Matt approves.**
5. **Validate and wire in.** The asset gets its JSON definition and passes the validator (frame size, anchor, feet row, alpha 0 or 255, palette, naming, sheet layout). Then it goes into the game, and the catalog status becomes "in game".

## PixelLab

- **Plan:** Tier 1, 2,000 generations a month. On 2026-12-11 there were 1,645 left until the reset on 2027-01-10.
- **Typical costs measured so far:** a painted screen is about 25 generations; a join repaint is about 20; a character is 6 to stand and 12 to walk (18 in all).
- **Budget:** each area plan sets an art budget in generations. The catalog logs what each asset used. If an asset reaches twice its estimate, or the month's remainder drops below the next planned area's budget, Claude stops and asks Matt.
- **Free tools first:** recolours, palette snaps, frame fixes and small edits are done with free local tools or PixelLab's free pixel workbench, never by paying for a new generation.
- **Library names:** assets in PixelLab are named by ID only, never by a story name.

## Engine work this implies (not started)

1. A catalog schema and a validator check that each asset in the game is in the catalog.
2. A contact sheet tool (sheet, scales, area background, GIF).
3. ~~The game-wide character palette~~ done (D-056). The catalog lives in herencia-content `art/catalog/cast.json` (format `herencia.art_catalog` 0.1); its schema and check are still to come.
