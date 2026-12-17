"""Grey-box plan of the main street grocery (tienda de abarrotes) interior, v2: gate 1, D-061;
doors D-062. Zero generations.

Behind the blue one-storey shop ms.c_e1 of the main street row (herencia-content PR 68 plan v3); in game that is
c1_abarrotes, whose door (art/painted/main_street/pieces.json) leads here.
v2 (Matt 2026-12-14, "these are starting to get pretty repetitive"): not a box with a counter
across it. A deep, narrow tiendita in the front room of a family house:
- the back wall steps: the left part sits far back with a curtained doorway to the family's patio
  (bright through the gap, private, shut); the right part comes forward and holds the stock;
- the counter runs front to back down the east side, the shopkeeper behind it, so you walk in
  alongside it instead of facing it;
- goods hang on strings across the room (chip bags, dried chiles) on the overhead layer, with a
  bare bulb, so you walk under them;
- grey cement floor with a painted red border, an ice-cream chest and a bench by the door, a
  drinks fridge beside the curtain, sacks of beans and rice along the counter.

Cutaway 3/4 at 26 px/m, wall faces 90 px. Room 240x320 (8 x 7.5 m of floor).
Writes content/village_greybox/assets/painted/grocery/ground.png and overhead.png. The counter runs
front to back, so it stays in the ground painting (no cutout): people beside it are never behind it.
Run from the repo root:

    python tools/greybox/build_grocery_interior.py --force

Gate 2 (2026-12-14): the room now has its finished painting (engine PR 85), so the grey-box would
overwrite it. The script refuses unless --force is given; keep the painting, re-run only to redo
the plan.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path("content/village_greybox/assets/painted/grocery")
W, H = 240, 320
SIDE = 16
FRONT = 304
GAP = (88, 140)                      # the shop front's double door
BACK_L = (16, 8, 112, 90)            # far back wall face (x, y, w, h): the curtained doorway
BACK_R = (128, 40, 96, 90)           # nearer wall face: the stock
CURTAIN = (52, 42, 30, 56)
COUNTER = (166, 142, 20, 120)        # runs front to back; top only, south end face below
FRIDGE = (88, 64, 30, 48)            # standing beside the curtain, against the back wall
CHEST = (24, 262, 40, 22)
BENCH = (180, 284, 36, 10)
SACKS = [(152, 172), (152, 196), (152, 220)]

INK, INK2, CAP, CAP_LIGHT = "#1b1725", "#3d3445", "#6e5f63", "#8c7a72"
WALL, BAND = "#f7f1e3", "#3452a8"
CEMENT, CEMENT_D, RED = "#9a9893", "#7a7a80", "#b8322e"
WOOD_D, WOOD, WOOD_L = "#3f2a22", "#5f3f2d", "#83593b"
GOODS = ["#e0a92f", "#b8322e", "#2a9c98", "#4f8644", "#3452a8", "#f4d36a", "#c4336f", "#f1e6d2", "#c45a24"]
GLASS, METAL = "#9cc6cf", "#bab5aa"
SACK, SACK_D = "#d4ae80", "#b38a5e"
PATIO = ["#79a653", "#a9c46a", "#f7f1e3", "#e48e62"]
CURTAIN_C = ["#c4336f", "#e0a92f", "#2a9c98"]


def floor(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([0, 0, W - 1, H - 1], fill=CEMENT)
    for y in range(BACK_L[1] + BACK_L[3], H, 9):              # trowel lines
        d.line([SIDE, y, W - SIDE, y], fill=CEMENT_D)
    # painted red border round the floor
    d.rectangle([SIDE + 2, BACK_L[1] + BACK_L[3] + 2, W - SIDE - 3, FRONT - 3], outline=RED, width=3)


def wall_face(d: ImageDraw.ImageDraw, rect) -> None:
    x, y, w, h = rect
    d.rectangle([x, y - 8, x + w - 1, y - 1], fill=CAP)                     # wall top
    d.line([x, y - 1, x + w - 1, y - 1], fill=INK2)
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WALL)
    d.rectangle([x, y + 50, x + w - 1, y + h - 1], fill=BAND)              # blue lower wall, like outside
    d.line([x, y + 49, x + w - 1, y + 49], fill=INK2)
    d.line([x, y + h - 1, x + w - 1, y + h - 1], fill=INK2)


def back(d: ImageDraw.ImageDraw) -> None:
    wall_face(d, BACK_L)
    # curtained doorway to the family patio: bright patio behind a striped curtain drawn aside
    x, y, w, h = CURTAIN
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WALL)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 1], fill=PATIO[0])
    d.rectangle([x + 3, y + 3, x + w - 4, y + 18], fill=PATIO[2])
    d.rectangle([x + 10, y + 22, x + 22, y + 34], fill=PATIO[1])
    for k, cx in enumerate(range(x + 3, x + 12, 3)):
        d.rectangle([cx, y + 3, cx + 2, y + h - 1], fill=CURTAIN_C[k % 3])
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)
    fx, fy, fw, fh = FRIDGE
    d.rectangle([fx, fy, fx + fw - 1, fy + fh - 1], fill="#c4b29f", outline=INK2)
    d.rectangle([fx, fy - 6, fx + fw - 1, fy], fill=RED)
    d.rectangle([fx + 3, fy + 4, fx + fw - 4, fy + fh - 6], fill=GLASS)
    for k, gy in enumerate(range(fy + 7, fy + fh - 10, 10)):
        for j, gx in enumerate(range(fx + 5, fx + fw - 6, 6)):
            d.rectangle([gx, gy, gx + 3, gy + 6], fill=GOODS[(k * 3 + j) % len(GOODS)])
    # the nearer face, with the stock from floor to ceiling
    wall_face(d, BACK_R)
    x, y, w, h = BACK_R
    d.rectangle([x + 4, y + 4, x + w - 5, y + h - 3], fill=WOOD)
    for row, sy in enumerate(range(y + 7, y + h - 12, 13)):
        d.rectangle([x + 7, sy, x + w - 8, sy + 10], fill=WOOD_D)
        for k, gx in enumerate(range(x + 9, x + w - 12, 7)):
            d.rectangle([gx, sy + 3 + (k % 2), gx + 4, sy + 10], fill=GOODS[(k * 4 + row * 3) % len(GOODS)])
        d.line([x + 7, sy + 10, x + w - 8, sy + 10], fill=WOOD_L)
    # the step between the two faces: a short side wall top
    d.rectangle([x - 4, BACK_L[1] + BACK_L[3], x + 3, y + h - 1], fill=CAP)
    d.line([x - 4, BACK_L[1] + BACK_L[3], x - 4, y + h - 1], fill=INK2)


def sides_and_front(d: ImageDraw.ImageDraw) -> None:
    for x0 in (0, W - SIDE):
        d.rectangle([x0, 0, x0 + SIDE - 1, H - 1], fill=CAP)
        d.rectangle([x0 + 3, 0, x0 + SIDE - 4, H - 1], fill=CAP_LIGHT)
        d.line([x0, 0, x0, H - 1], fill=INK2)
        d.line([x0 + SIDE - 1, 0, x0 + SIDE - 1, H - 1], fill=INK2)
    d.rectangle([BACK_R[0], 0, W - SIDE - 1, BACK_R[1] - 9], fill=CAP)     # solid block over the nearer face
    d.rectangle([BACK_R[0] + 4, 4, W - SIDE - 5, BACK_R[1] - 13], fill=CAP_LIGHT)
    for x0, x1 in ((0, GAP[0] - 1), (GAP[1], W - 1)):
        d.rectangle([x0, FRONT, x1, H - 1], fill=CAP)
        d.rectangle([x0, FRONT + 3, x1, H - 4], fill=CAP_LIGHT)
        d.line([x0, FRONT, x1, FRONT], fill=INK2)
    for jx in (GAP[0] - 4, GAP[1]):
        d.rectangle([jx, FRONT - 2, jx + 3, H - 1], fill=METAL)          # roll-up shutter rails
    d.rectangle([GAP[0] - 4, FRONT - 3, GAP[1] + 3, FRONT], fill=METAL)


def furniture(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = CHEST                                                   # ice-cream chest
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WALL, outline=INK2)
    d.rectangle([x + 3, y + 3, x + w - 4, y + 10], fill=GLASS)
    d.rectangle([x + 2, y + 13, x + w - 3, y + 16], fill="#e8669a")
    x, y, w, h = BENCH
    d.rectangle([x, y, x + w - 1, y + 4], fill=WOOD_L)
    d.rectangle([x, y + 5, x + w - 1, y + h - 1], fill=WOOD)
    for sx, sy in SACKS:
        d.ellipse([sx - 8, sy - 10, sx + 8, sy + 6], fill=SACK, outline=SACK_D)
        d.ellipse([sx - 5, sy - 10, sx + 5, sy - 4], fill=["#6b4a33", "#f7f1e3", "#ad4e36"][(sy // 24) % 3])


def counter(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = COUNTER
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WOOD_L, outline=INK2)        # long top
    d.rectangle([x, y + h, x + w - 1, y + h + 18], fill=WOOD, outline=INK2)     # south end face
    d.rectangle([x + 3, y + 10, x + w - 4, y + 26], fill=METAL)                 # scale
    d.rectangle([x + 4, y + 40, x + w - 5, y + 52], fill=GLASS)                 # sweets jars
    d.rectangle([x + 6, y + 44, x + w - 7, y + 50], fill="#e8669a")
    d.rectangle([x + 4, y + 70, x + w - 5, y + 80], fill=INK2)                  # register
    d.rectangle([x + 2, y + 92, x + w - 3, y + 112], fill=GLASS)                # egg and bread case
    d.rectangle([x + 5, y + 96, x + w - 6, y + 108], fill="#f4d36a")


def overhead(d: ImageDraw.ImageDraw) -> None:
    """Strings of chip bags and dried chiles across the room, and a bare bulb on its wire."""
    for sy in (176, 236):
        d.line([SIDE, sy, W - SIDE - 1, sy + 4], fill=INK2)
        for k, bx in enumerate(range(SIDE + 8, W - SIDE - 8, 11)):
            by = sy + 1 + (bx - SIDE) * 4 // (W - 2 * SIDE)
            if (k + sy // 60) % 3 == 2:
                d.rectangle([bx + 1, by, bx + 3, by + 9], fill="#b8322e")       # chiles
            else:
                d.rectangle([bx, by, bx + 6, by + 9], fill=GOODS[(k * 2 + sy // 60) % len(GOODS)])
                d.line([bx, by, bx + 6, by], fill=INK2)
    d.line([120, 0, 120, 128], fill=INK2)
    d.ellipse([116, 128, 124, 136], fill="#fff2c8", outline="#ffb84a")


def main() -> None:
    if (OUT / "ground.png").exists() and "--force" not in sys.argv:
        sys.exit(f"{OUT}/ground.png is the finished gate 2 painting; pass --force to overwrite it")
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    floor(d)
    back(d)
    sides_and_front(d)
    furniture(d)
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    counter(ImageDraw.Draw(front))
    img = img.convert("RGBA")
    img.alpha_composite(front)
    img.save(OUT / "ground.png")
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    overhead(ImageDraw.Draw(over))
    over.save(OUT / "overhead.png")
    print(f"wrote {OUT}/ground.png, overhead.png {W}x{H}")


if __name__ == "__main__":
    main()
