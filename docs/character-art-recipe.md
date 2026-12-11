# Character art recipe (PixelLab and ChatGPT)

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

Use this for important characters and for anyone who carries something: the prop stays steady, which PixelLab does not manage while walking. Workflow found by Matt (2026-12-10):

1. Describe the character and have ChatGPT make one full-size image. Settle the design there.
2. Have it reduce that design to game proportions, then expand it to a sheet: 4 rows (front, left, right, back) of 3 poses (standing, step A, step B).
3. Import it. The result is still a picture of pixel art, with tens of thousands of colors and no pixel grid.

```
python tools/import_sheet.py picture.png out.png --fix auto --preview preview.png
```

This samples the picture down to 48x64 frames (46 px tall unless `--height` says otherwise), snaps it to Herencia-48, sets the feet on the baseline, and checks two mistakes ChatGPT makes often:

| Check | Mistake | What `--fix auto` does |
|---|---|---|
| `swapped_sides` | Something carried on one side is on the wrong arm in the side views | Mirrors both side rows and trades them |
| `limp_front`, `limp_left`, `limp_right`, `limp_back` | The same foot leads both steps | Rebuilds step B's legs from step A. The upper body stays |

`--fix sides` and `--fix steps` force a fix. `--eyes X1,X2,Y X1,X2,Y X1,X2,Y` redraws eyes lost in the three front frames. `--legs-from ROW` keeps everything above that frame row, for a bag or bottle that hangs below the hips (otherwise it is cut in half). A finished 144x256 sheet can be the source too, and `--check` tests one without writing anything. Output never contains file names or descriptions.

The checks read shapes and shading, so they can miss things or be wrong. They do not see faces, hands or small details: look at every frame at 5x or larger. Glasses and other thin facial details usually need redrawing by hand, and a converted outline may need darkening to `#191d27` to match the cast. Mirroring the side rows also mirrors details that are not carried, such as a hair streak or a closure.

Add this to the ChatGPT prompt for the sheet:

> Before drawing the sheet, write down which side of the body each asymmetric detail is on (hair streak, bag, carried item), from the character's point of view. Keep it on that side in every view. When they face left we see their left side; when they face right we see their right side. In each row, the second and third frames must be opposite steps: the left foot leads in one, the right foot leads in the other. Arms swing opposite to the legs. Make the eyes large, dark and simple so they survive at 46 pixels tall. Leave at least one full head of empty space between rows.

## What did not work

- **Props in hands.** A notebook changed shape, disappeared, or turned into an extra hand during the walk.
- **The basic `template` walk.** It left red blotches, changed clothing colors and used colors outside the palette. It does not accept a palette.
- **A style reference from outside the approved cast.** The result was clean but did not match the townsfolk as well.

## Spoilers

Everything made this way appears by name and picture in the PixelLab library of whoever owns the account. Do not make sealed characters on Matt's account until there is an agreed way to keep them out of his sight.
