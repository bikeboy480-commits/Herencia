"""Puts the church terrace's own front stair and wall into the square's painting (one stair, painted once).

The square used to show an older cream stair and church front at its top edge, while the terrace section has a stone
stair of its own: walking up, the player saw two different stairs. The terrace's art is the approved one, so the square
now shows those same pixels, in the place they take in the village: section pixel (x, y) of the terrace is square
canvas pixel (x + DX, y + DY).

Kept from the square: the pink and turquoise houses, both poles, the lamps and planters (their cut-out masks) and the
sidewalk, which now runs up to the foot of the wall. The wires on the wooden pole are drawn again over the new wall.

    python tools/art/square_church_stair.py      # then python tools/art/build_square.py

Run it again when the terrace's front is repainted; running it twice changes nothing.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SQUARE = ROOT / "art/painted/square"
TERRACE = ROOT / "content/village_greybox/assets/painted/church_terrace/ground.png"

DX, DY = 545, -890                  # terrace section -> square canvas
X0, X1 = 785, 1155                  # the opening between the pink house and the turquoise house
WALL_FOOT, STAIR_FOOT = 1090, 1096  # terrace rows where the wall and the stair (with its piers) meet the ground
STAIR_X = (306, 565)                # terrace columns of the stair with its piers
TILE = 22                           # sidewalk slab
SLABS = (912, 224, 7)               # a clean run of slabs in the square: x, y, how many
SLAB_ROWS = (180, 246)              # rows of slabs laid again below the wall
POLES = [(844, 3, 851, 206), (1145, 3, 1152, 233)]
WIRE = (43, 36, 51)
WIRES = [[(785, 18), (819, 18), (832, 14), (844, 10)],
         [(790, 58), (812, 45), (830, 29), (844, 11)],
         [(790, 62), (808, 55), (829, 40), (844, 23)]]
WALK = (896, 204, 1072, 236)        # feet reach the foot of the stair, between the planters


def main() -> None:
    old = np.array(Image.open(SQUARE / "ground.png").convert("RGB"))
    terrace = np.array(Image.open(TERRACE).convert("RGB"))
    new = old.copy()

    sx, sy, n = SLABS
    for y in range(*SLAB_ROWS):
        row = (y - sy) // TILE
        for x in range(X0, 1153):
            new[y, x] = old[sy + (y - sy) % TILE, sx + (x - sx + 3 * TILE * row) % (n * TILE)]
    for x in range(X0, X1):
        tx = x - DX
        foot = STAIR_FOOT if STAIR_X[0] <= tx < STAIR_X[1] else WALL_FOOT
        new[:foot + DY, x] = terrace[-DY:foot, tx]

    keep = np.zeros(old.shape[:2], bool)
    keep[57:, 1153:X1] = True                                     # the turquoise house's outline
    for x0, y0, x1, y1 in POLES:
        keep[y0:y1, x0:x1] = True
    r, g, b = (old[:, :, i].astype(int) for i in range(3))
    vine = (g > r + 20) & (g > b + 20)
    post = (r + g + b < 240) & (r < g + 40)
    corner = np.zeros_like(keep)
    corner[50:77, X0:795] = True                                  # vine and wire post on the pink house's corner
    keep |= corner & (vine | post)
    bracket = np.zeros_like(keep)
    bracket[20:35, 1141:1145] = True
    keep |= bracket & post
    lines = Image.new("L", (old.shape[1], old.shape[0]))
    for w in WIRES:
        ImageDraw.Draw(lines).line(w, fill=255)
    new[np.asarray(lines) > 0] = min(np.unique(old.reshape(-1, 3), axis=0).tolist(),
                                     key=lambda c: sum((p - q) ** 2 for p, q in zip(c, WIRE)))
    for name in ("front_posts", "front_planters"):
        keep |= np.array(Image.open(SQUARE / "cutouts" / f"{name}.png").convert("L")) > 127
    new[keep] = old[keep]
    new[:53, X0 - 1] = old[120, X0 - 1]                           # the blue house ends in the pink house's outline
    Image.fromarray(new).save(SQUARE / "ground.png")

    # bits of the old purple house were lifted together with the upper wire
    over = np.array(Image.open(SQUARE / "overhead.png").convert("RGBA"))
    part = over[:20, 1100:1130]
    part[part[:, :, 3] > 0] = part[part[:, :, 3] > 0][part[part[:, :, 3] > 0][:, :3].sum(1).argmin()]
    Image.fromarray(over).save(SQUARE / "overhead.png")

    walk = np.array(Image.open(SQUARE / "walk.png").convert("L"))
    x0, y0, x1, y1 = WALK
    walk[y0:y1, x0:x1] = 255
    Image.fromarray(walk).save(SQUARE / "walk.png")
    print("church stair laid into the square,", int((new != old).any(2).sum()), "pixels changed")


if __name__ == "__main__":
    main()
