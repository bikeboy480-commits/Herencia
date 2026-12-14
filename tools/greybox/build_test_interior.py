"""Grey-box test interior for the door system (D-062, docs/painted/doors.md).

Draws one small room, a shop seen in the village's cutaway 3/4 view at 26 px/m: the back wall
stands up as a one-storey face (90 px) with shelves and a double door to a back room, the side and
front walls show only their tops, and the floor is terracotta tile. The front wall has a gap for the
street door. The room is 320x240 (12 x 9 m), smaller than the 640x360 view, so it tests the centred camera.

Colours come from the village palette only, so the validator's palette check passes. Writes
content/village_greybox/assets/painted/test_store/ground.png. Run from the repo root:

    python tools/greybox/build_test_interior.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path("content/village_greybox/assets/painted/test_store")
W, H = 320, 240
WALL_TOP, WALL_BASE = 8, 98          # back wall face: 90 px, one storey
SIDE = 16                            # side wall tops
FRONT = 224                          # front wall top starts here
GAP = (136, 184)                     # street doorway in the front wall
BACK_DOOR = (240, 42, 52, 56)        # double door, frame included
COUNTER = (72, 128, 140, 24)        # counter top and front, x y w h

INK, INK2, CAP, CAP_LIGHT = "#1b1725", "#3d3445", "#6e5f63", "#8c7a72"
WALL, WALL_LIGHT, BASE = "#ddcdb7", "#f1e6d2", "#8c7a72"
TILE, TILE_LIGHT, GROUT = "#cc6a45", "#e48e62", "#ad4e36"
WOOD_D, WOOD, WOOD_L = "#3f2a22", "#5f3f2d", "#83593b"
GOODS = ["#e0a92f", "#b8322e", "#2a9c98", "#4f8644", "#3452a8", "#f4d36a", "#c4336f", "#f7f1e3"]


def floor(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([0, WALL_BASE, W - 1, H - 1], fill=GROUT)
    step = 13                        # 0.5 m tiles at 26 px/m
    for ty, y in enumerate(range(WALL_BASE + 1, H, step)):
        for tx, x in enumerate(range(SIDE + 1 - step, W, step)):
            c = TILE_LIGHT if (tx * 7 + ty * 3) % 11 == 0 else TILE
            d.rectangle([x, y, x + step - 2, y + step - 2], fill=c)


def back_wall(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([0, 0, W - 1, WALL_TOP - 1], fill=CAP)
    d.line([0, WALL_TOP - 1, W - 1, WALL_TOP - 1], fill=INK2)
    d.rectangle([SIDE, WALL_TOP, W - SIDE - 1, WALL_BASE - 1], fill=WALL)
    d.rectangle([SIDE, WALL_TOP, W - SIDE - 1, WALL_TOP + 2], fill=WALL_LIGHT)
    d.rectangle([SIDE, WALL_BASE - 8, W - SIDE - 1, WALL_BASE - 1], fill=BASE)
    d.line([SIDE, WALL_BASE - 1, W - SIDE - 1, WALL_BASE - 1], fill=INK2)
    # shelves along the wall, goods on them
    for sx in (28, 132):
        d.rectangle([sx, 18, sx + 96, WALL_BASE - 9], fill=WOOD)
        for row, sy in enumerate((24, 44, 64)):
            d.rectangle([sx + 4, sy, sx + 92, sy + 14], fill=WOOD_D)
            for k, gx in enumerate(range(sx + 6, sx + 88, 9)):
                c = GOODS[(k * 3 + row * 5 + sx) % len(GOODS)]
                d.rectangle([gx, sy + 4, gx + 6, sy + 13], fill=c)
            d.line([sx + 4, sy + 14, sx + 92, sy + 14], fill=WOOD_L)


def back_door(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = BACK_DOOR
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WALL_LIGHT)            # frame
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 1], fill=WOOD)          # leaves
    d.line([x + w // 2, y + 3, x + w // 2, y + h - 1], fill=WOOD_D)
    for px in (x + 6, x + w // 2 + 3):
        d.rectangle([px, y + 8, px + w // 2 - 10, y + 24], fill=WOOD_L)
        d.rectangle([px, y + 30, px + w // 2 - 10, y + h - 6], fill=WOOD_L)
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
    # door jambs either side of the street doorway
    for jx in (GAP[0] - 4, GAP[1]):
        d.rectangle([jx, FRONT - 2, jx + 3, H - 1], fill=WOOD)


def counter(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = COUNTER
    d.rectangle([x, y, x + w - 1, y + 8], fill=WOOD_L)                    # top
    d.rectangle([x, y + 9, x + w - 1, y + h - 1], fill=WOOD)              # front
    d.line([x, y + 8, x + w - 1, y + 8], fill=WOOD_D)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)
    for k, gx in enumerate(range(x + 10, x + w - 10, 22)):                # jars on the counter
        d.rectangle([gx, y + 1, gx + 6, y + 6], fill=GOODS[k % len(GOODS)])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    floor(d)
    back_wall(d)
    back_door(d)
    side_and_front(d)
    counter(d)
    img.convert("RGBA").save(OUT / "ground.png")
    print(f"wrote {OUT / 'ground.png'} {W}x{H}")


if __name__ == "__main__":
    main()
