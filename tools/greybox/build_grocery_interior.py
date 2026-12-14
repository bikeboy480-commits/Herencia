"""Grey-box plan of the main street grocery (tienda de abarrotes) interior: gate 1, D-061; doors
D-062. Zero generations.

Behind the blue one-storey shop ms.c_e1 of the main street row (herencia-content PR 68 plan v3):
double door on the left of its front, a window on the right. Counter service, as in a real
tiendita: the stock sits on shelves behind the counter and you ask the shopkeeper for it, which is
the exchange this room exists for (ask for an item, a quantity and a price).

Cutaway 3/4 at 26 px/m: back wall face 90 px with the stock shelves; side and front walls show
their tops; the front wall gap sits where the double door is. Room 288x240.
Pieces: counter across the room with a scale and a jar of sweets (cutout, base line 160) and the
shopkeeper behind it; a back-room door behind the counter (shut); a drinks fridge on the east wall;
sacks of beans, rice and sugar by the counter's front; produce crates and stacked water jugs by the
door; a snack rack. Plain shapes only.

Writes content/village_greybox/assets/painted/grocery/ground.png and front_counter.png.
Run from the repo root:

    python tools/greybox/build_grocery_interior.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path("content/village_greybox/assets/painted/grocery")
W, H = 288, 240
WALL_TOP, WALL_BASE = 8, 98
SIDE = 16
FRONT = 224
GAP = (36, 88)                       # double door, left of the front like the facade
BACK_DOOR = (232, 42, 30, 56)
COUNTER = (16, 128, 196, 32)         # top 128-137, front face to the floor at 159
FRIDGE = (238, 104, 34, 56)          # on the east wall, front face
SACKS = [(40, 172), (60, 174), (80, 172)]
CRATES = [(108, 204), (128, 204)]
JUGS = (244, 196)
RACK = (196, 176, 24, 26)

INK, INK2, CAP, CAP_LIGHT = "#1b1725", "#3d3445", "#6e5f63", "#8c7a72"
WALL, WALL_LIGHT, BAND = "#f7f1e3", "#f7f1e3", "#3452a8"
TILE_A, TILE_B, GROUT = "#9a9893", "#bab5aa", "#7a7a80"
WOOD_D, WOOD, WOOD_L = "#3f2a22", "#5f3f2d", "#83593b"
GOODS = ["#e0a92f", "#b8322e", "#2a9c98", "#4f8644", "#3452a8", "#f4d36a", "#c4336f", "#f1e6d2", "#c45a24"]
GLASS, METAL = "#9cc6cf", "#7a7a80"
SACK, SACK_D = "#d4ae80", "#b38a5e"


def floor(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([0, WALL_BASE, W - 1, H - 1], fill=GROUT)
    step = 13
    for ty, y in enumerate(range(WALL_BASE + 1, H, step)):
        for tx, x in enumerate(range(SIDE + 1 - step, W, step)):
            d.rectangle([x, y, x + step - 2, y + step - 2], fill=TILE_B if (tx * 5 + ty * 3) % 7 else TILE_A)


def back_wall(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([0, 0, W - 1, WALL_TOP - 1], fill=CAP)
    d.line([0, WALL_TOP - 1, W - 1, WALL_TOP - 1], fill=INK2)
    d.rectangle([SIDE, WALL_TOP, W - SIDE - 1, WALL_BASE - 1], fill=WALL)
    d.rectangle([SIDE, 58, W - SIDE - 1, WALL_BASE - 1], fill=BAND)        # blue lower wall, like outside
    d.line([SIDE, 57, W - SIDE - 1, 57], fill=INK2)
    d.line([SIDE, WALL_BASE - 1, W - SIDE - 1, WALL_BASE - 1], fill=INK2)
    # stock shelves floor to ceiling behind the counter
    d.rectangle([22, 14, 222, WALL_BASE - 3], fill=WOOD)
    for row, sy in enumerate(range(18, WALL_BASE - 12, 13)):
        d.rectangle([25, sy, 219, sy + 10], fill=WOOD_D)
        for k, gx in enumerate(range(27, 216, 7)):
            c = GOODS[(k * 4 + row * 3) % len(GOODS)]
            d.rectangle([gx, sy + 3 + (k % 2), gx + 4, sy + 10], fill=c)
        d.line([25, sy + 10, 219, sy + 10], fill=WOOD_L)
    x, y, w, h = BACK_DOOR
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WALL_LIGHT)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 1], fill=WOOD)
    d.rectangle([x + 6, y + 8, x + w - 7, y + 24], fill=WOOD_L)
    d.rectangle([x + 6, y + 30, x + w - 7, y + h - 6], fill=WOOD_L)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)


def side_and_front(d: ImageDraw.ImageDraw) -> None:
    for x0 in (0, W - SIDE):
        d.rectangle([x0, 0, x0 + SIDE - 1, H - 1], fill=CAP)
        d.rectangle([x0 + 3, 0, x0 + SIDE - 4, H - 1], fill=CAP_LIGHT)
        d.line([x0, 0, x0, H - 1], fill=INK2)
        d.line([x0 + SIDE - 1, 0, x0 + SIDE - 1, H - 1], fill=INK2)
    for x0, x1 in ((0, GAP[0] - 1), (GAP[1], W - 1)):
        d.rectangle([x0, FRONT, x1, H - 1], fill=CAP)
        d.rectangle([x0, FRONT + 3, x1, H - 4], fill=CAP_LIGHT)
        d.line([x0, FRONT, x1, FRONT], fill=INK2)
    for jx in (GAP[0] - 4, GAP[1]):
        d.rectangle([jx, FRONT - 2, jx + 3, H - 1], fill=WOOD)
    # front window (the facade's window), seen from inside as a light strip on the wall top
    d.rectangle([180, FRONT + 4, 220, FRONT + 9], fill=GLASS)


def fridge(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = FRIDGE
    d.rectangle([x, y, x + w - 1, y + h - 1], fill="#c4b29f", outline=INK2)
    d.rectangle([x + 3, y + 4, x + w - 4, y + h - 6], fill=GLASS)
    for k, gy in enumerate(range(y + 7, y + h - 10, 11)):
        for j, gx in enumerate(range(x + 5, x + w - 6, 6)):
            d.rectangle([gx, gy, gx + 3, gy + 7], fill=GOODS[(k * 3 + j) % len(GOODS)])
    d.rectangle([x, y - 6, x + w - 1, y], fill="#b8322e")                 # the soft-drink brand band, blank


def produce(d: ImageDraw.ImageDraw) -> None:
    for sx, sy in SACKS:
        d.ellipse([sx - 9, sy - 12, sx + 9, sy + 6], fill=SACK, outline=SACK_D)
        d.ellipse([sx - 6, sy - 12, sx + 6, sy - 5], fill=["#6b4a33", "#f7f1e3", "#f1e6d2"][(sx // 20) % 3])
    for cx, cy in CRATES:
        d.rectangle([cx - 9, cy - 10, cx + 9, cy + 4], fill=WOOD_L, outline=WOOD_D)
        for k in range(3):
            d.ellipse([cx - 7 + 5 * k, cy - 13, cx - 2 + 5 * k, cy - 8], fill=["#4f8644", "#b8322e", "#e0a92f"][k])
    jx, jy = JUGS
    for k, (ox, oy) in enumerate(((0, 0), (12, 0), (6, -10))):
        d.rectangle([jx + ox - 5, jy + oy - 12, jx + ox + 5, jy + oy], fill=GLASS, outline="#4f86a0")
    x, y, w, h = RACK
    d.rectangle([x, y - h, x + w - 1, y], fill=METAL)
    for k, gy in enumerate(range(y - h + 3, y - 3, 6)):
        d.rectangle([x + 2, gy, x + w - 3, gy + 4], fill=GOODS[(k * 2 + 1) % len(GOODS)])


def counter(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = COUNTER
    d.rectangle([x, y, x + w - 1, y + 9], fill=WOOD_L)
    d.rectangle([x, y + 10, x + w - 1, y + h - 1], fill=WOOD)
    d.line([x, y + 9, x + w - 1, y + 9], fill=WOOD_D)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)
    d.rectangle([60, y - 8, 78, y + 2], fill=METAL)                         # scale
    d.rectangle([62, y - 12, 76, y - 9], fill="#bab5aa")
    d.rectangle([120, y - 10, 130, y + 2], fill=GLASS)                      # sweets jar
    d.rectangle([122, y - 6, 128, y], fill="#e8669a")
    d.rectangle([150, y - 6, 166, y + 2], fill=INK2)                        # register


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    floor(d)
    back_wall(d)
    side_and_front(d)
    fridge(d)
    produce(d)
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    counter(ImageDraw.Draw(front))
    img = img.convert("RGBA")
    img.alpha_composite(front)
    img.save(OUT / "ground.png")
    front.save(OUT / "front_counter.png")
    print(f"wrote {OUT / 'ground.png'} and front_counter.png {W}x{H}")


if __name__ == "__main__":
    main()
