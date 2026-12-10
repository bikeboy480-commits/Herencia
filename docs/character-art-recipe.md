# Character art recipe (PixelLab)

How the three villagers Matt rated 5 out of 5 on 2026-12-10 were made. Proposed as the standard method for townsfolk. Tested on four standing-and-walking humans only: not yet on creatures, portraits, tiles or characters who carry something.

PixelLab's terms (updated 2026-10-30) give the user ownership of the output and allow commercial use. They forbid training other models on it.

## Steps

1. **Style reference.** Crop the front idle frame of `pdp.spr.vendedora` to 48x48 (`crop((0, 13, 48, 61))`). Upload it with `get_upload_url`. Uploads expire after 3 days.
2. **Create** with `create_character_pro_flash`: 48x48, view `low top-down`, the reference as `style_image`, and all 48 Herencia-48 colors as `palette`. Cost: 6 generations.
   - `usage_description`: "Match the proportions, head size, figure height, outline weight, rich shading and level of detail, so both characters belong to the same game. Do not copy the clothes, hairstyle or basket."
   - Description: who they are, hair, clothes with colors, then "standing and facing the viewer straight on. Both hands empty, arms relaxed at the sides, nothing carried, no bag."
3. **Look at the standing views** before paying for walks.
4. **Animate** with `animate_character`: mode `skeleton-v3` (beta), template `walking-4-frames`, directions south, west, east, north, with the same palette. Cost: 12 generations.
5. **Fit to the contract.** Use frames 0, 1 and 3 as neutral, step A and step B. Place them in 48x64 frames with the neutral frame's feet on row 59, rows in the order down, left, right, up.
6. **Review** every frame at 6x and run the metrics in `docs/art-review.md`. Redo only the directions that fail.

## Starting from ChatGPT art

ChatGPT's image of a sprite sheet is a picture of pixel art, not pixel art: one tested on 2026-12-10 had about 49,000 colors and no clean pixel grid. Sampled down to 46 px tall and mapped to Herencia-48 it passed every metric, but the face lost its glasses and both front-view steps led with the same foot. Use these sheets as concept art or as a style reference, or clean them up by hand after converting.

## What did not work

- **Props in hands.** A notebook changed shape, disappeared, or turned into an extra hand during the walk.
- **The basic `template` walk.** It left red blotches, changed clothing colors and used colors outside the palette. It does not accept a palette.
- **A style reference from outside the approved cast.** The result was clean but did not match the townsfolk as well.

## Spoilers

Everything made this way appears by name and picture in the PixelLab library of whoever owns the account. Do not make sealed characters on Matt's account until there is an agreed way to keep them out of his sight.
