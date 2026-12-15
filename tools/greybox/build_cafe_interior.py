"""Grey-box plan of the portal café interior (gate 1, D-061; doors D-062). Zero generations.

v2 (Matt 2026-12-14, rooms too repetitive): the back right of the room opens through a pilaster
onto a small open-air patio with a low garden wall, bougainvillea, a tiled fountain and two tables,
so the café is an L of indoor room and bright patio instead of one box.

The café sits behind the east portal of the square. You enter through the portal's middle arch and
arrive at the front of the room facing north. Cutaway 3/4 view at 26 px/m like the street: the back
wall stands up as a one-storey face (90 px), side and front walls show only their tops, the front
wall has the doorway gap.

Room: 352x272 screen (floor about 12.5 x 6.5 m). Pieces, all plain shapes for the plan:
- bar counter with the espresso machine and a glass pastry case, barista behind it (talkable later);
- menu board on the back wall (blank: Curriculum writes the wording, D-058 sign later);
- kitchen door behind the bar (staff only, closed with a true sign);
- five small tables with chairs (two in the patio), a window bench along the east wall top,
  plants, a ceiling fan (overhead layer when painted).

Writes content/village_greybox/assets/painted/cafe/ground.png and front_bar.png (cutout). Run from the repo root:

    python tools/greybox/build_cafe_interior.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path("content/village_greybox/assets/painted/cafe")
W, H = 352, 272
WALL_TOP, WALL_BASE = 8, 98          # back wall face: 90 px, one storey
SIDE = 16
FRONT = 256
GAP = (152, 200)                     # doorway to the portal arch
KITCHEN_DOOR = (40, 42, 30, 56)      # behind the bar, staff only
MENU = (96, 20, 88, 40)              # blank menu board on the back wall
BAR = (40, 132, 152, 31)             # bar counter: top 132-141, front face down to the floor at 162
CASE = (128, 132, 64, 31)            # glass pastry case, part of the bar's run
TABLES = [(226, 84), (312, 84), (240, 160), (306, 196), (100, 204)]    # table centres; first two in the patio
PATIO = (204, 336)                   # x range of the open-air patio at the back right
PATIO_WALL = 40                      # its low garden wall face runs from y 8 to here
FOUNTAIN = (268, 68)

INK, INK2, CAP, CAP_LIGHT = "#1b1725", "#3d3445", "#6e5f63", "#8c7a72"
WALL, WALL_LIGHT, BASE = "#e5dccb", "#f7f1e3", "#b8322e"
TILE_A, TILE_B, GROUT = "#c4b29f", "#a8968a", "#8c7a72"
WOOD_D, WOOD, WOOD_L = "#3f2a22", "#5f3f2d", "#83593b"
GLASS, GLASS_L = "#9cc6cf", "#f7f1e3"
CHALK, CHALK_EDGE = "#2b2433", "#83593b"
PLANT_D, PLANT = "#234a2a", "#4f8644"
TILE_FLOOR, TERRA, TERRA_L = "#86392b", "#cc6a45", "#e48e62"
METAL = "#7a7a80"
CUP = ["#f7f1e3", "#e0a92f", "#c45a24", "#e8669a"]


def floor(d: ImageDraw.ImageDraw) -> None:
    """Checker of cantera and darker tiles, 0.5 m (13 px)."""
    d.rectangle([0, WALL_BASE, W - 1, H - 1], fill=GROUT)
    step = 13
    for ty, y in enumerate(range(WALL_BASE + 1, H, step)):
        for tx, x in enumerate(range(SIDE + 1 - step, W, step)):
            d.rectangle([x, y, x + step - 2, y + step - 2], fill=TILE_A if (tx + ty) % 2 else TILE_B)


def door(d: ImageDraw.ImageDraw, rect) -> None:
    x, y, w, h = rect
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=WALL_LIGHT)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 1], fill=WOOD)
    d.rectangle([x + 6, y + 8, x + w - 7, y + 24], fill=WOOD_L)
    d.rectangle([x + 6, y + 30, x + w - 7, y + h - 6], fill=WOOD_L)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)


def back_wall(d: ImageDraw.ImageDraw) -> None:
    d.rectangle([0, 0, W - 1, WALL_TOP - 1], fill=CAP)
    d.line([0, WALL_TOP - 1, W - 1, WALL_TOP - 1], fill=INK2)
    d.rectangle([SIDE, WALL_TOP, W - SIDE - 1, WALL_BASE - 1], fill=WALL)
    d.rectangle([SIDE, WALL_TOP, W - SIDE - 1, WALL_TOP + 2], fill=WALL_LIGHT)
    d.rectangle([SIDE, WALL_BASE - 10, W - SIDE - 1, WALL_BASE - 1], fill=BASE)   # red wainscot band
    d.line([SIDE, WALL_BASE - 1, W - SIDE - 1, WALL_BASE - 1], fill=INK2)
    x, y, w, h = MENU
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=CHALK_EDGE)
    d.rectangle([x + 3, y + 3, x + w - 4, y + h - 4], fill=CHALK)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)
    d.line([x + 3, y + h - 5, x + w - 4, y + h - 5], fill=WOOD_L)          # chalk ledge
    # shelf of cups beside the menu
    d.rectangle([110, 66, 180, 69], fill=WOOD)
    for k, cx in enumerate(range(114, 176, 7)):
        d.rectangle([cx, 61, cx + 4, 65], fill=CUP[k % len(CUP)])
    door(d, KITCHEN_DOOR)
    patio(d)


def patio(d: ImageDraw.ImageDraw) -> None:
    """Open-air patio behind the back right: low garden wall, bougainvillea, tiled floor, fountain."""
    x0, x1 = PATIO
    d.rectangle([x0, 0, x1 - 1, WALL_BASE - 1], fill=TILE_FLOOR)
    for ty, y in enumerate(range(PATIO_WALL + 1, WALL_BASE, 13)):
        for tx, x in enumerate(range(x0 + 1, x1, 13)):
            d.rectangle([x, y, x + 11, y + 11], fill=TERRA if (tx + ty) % 2 else TERRA_L)
    d.rectangle([x0, 0, x1 - 1, 7], fill=CAP)
    d.rectangle([x0, 8, x1 - 1, PATIO_WALL - 1], fill="#e48e62")                # garden wall
    d.line([x0, PATIO_WALL - 1, x1 - 1, PATIO_WALL - 1], fill=INK2)
    for bx in range(x0 + 6, x1 - 8, 17):                                       # bougainvillea over it
        d.ellipse([bx, 2, bx + 16, 18], fill="#c4336f", outline="#8a1f4f")
        d.ellipse([bx + 5, 12, bx + 13, 26], fill=PLANT, outline=PLANT_D)
    fx, fy = FOUNTAIN
    d.ellipse([fx - 16, fy - 10, fx + 16, fy + 12], fill="#2a9c98", outline=INK2)
    d.ellipse([fx - 11, fy - 6, fx + 11, fy + 7], fill="#9cc6cf")
    d.rectangle([fx - 2, fy - 14, fx + 2, fy], fill="#f7f1e3")
    # pilaster between the room and the patio
    d.rectangle([x0 - 6, WALL_TOP, x0 + 1, WALL_BASE + 4], fill=CAP)
    d.line([x0 - 6, WALL_TOP, x0 - 6, WALL_BASE + 4], fill=INK2)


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
    # window bench along the east wall top
    d.rectangle([W - SIDE - 10, 116, W - SIDE - 1, 236], fill=WOOD)
    d.rectangle([W - SIDE - 10, 116, W - SIDE - 8, 236], fill=WOOD_L)


def bar(d: ImageDraw.ImageDraw) -> None:
    x, y, w, h = BAR
    d.rectangle([x, y, x + w - 1, y + 9], fill=WOOD_L)
    d.rectangle([x, y + 10, x + w - 1, y + h - 1], fill=WOOD)
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=INK2)
    cx, cy, cw, ch = CASE
    d.rectangle([cx, cy - 6, cx + cw - 1, cy + ch - 1], fill=GLASS)
    d.rectangle([cx + 2, cy - 4, cx + cw - 3, cy - 2], fill=GLASS_L)
    for k, px in enumerate(range(cx + 4, cx + cw - 8, 10)):
        d.rectangle([px, cy + 6, px + 7, cy + 11], fill=CUP[(k + 1) % len(CUP)])
        d.rectangle([px, cy + 16, px + 7, cy + 21], fill="#e48e62")
    d.rectangle([cx, cy - 6, cx + cw - 1, cy + ch - 1], outline=INK2)
    # espresso machine and register on the bar top
    d.rectangle([48, 120, 76, 134], fill=METAL)
    d.rectangle([52, 123, 72, 126], fill="#bab5aa")
    d.rectangle([100, 124, 114, 133], fill=INK2)


def tables(d: ImageDraw.ImageDraw) -> None:
    for tx, ty in TABLES:
        for cx in (tx - 16, tx + 12):                       # chairs either side
            d.rectangle([cx, ty - 6, cx + 4, ty + 4], fill=WOOD_D)
        d.ellipse([tx - 10, ty - 8, tx + 10, ty + 4], fill=WOOD_L, outline=INK2)
        d.rectangle([tx - 2, ty - 5, tx + 2, ty - 2], fill=CUP[0])


def plants(d: ImageDraw.ImageDraw) -> None:
    for px, py in ((SIDE + 4, 236), (PATIO[0] + 6, 50), (W - SIDE - 22, 50)):
        d.rectangle([px + 2, py + 6, px + 12, py + 16], fill="#ad4e36")
        d.ellipse([px - 2, py - 8, px + 16, py + 8], fill=PLANT, outline=PLANT_D)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    floor(d)
    back_wall(d)
    side_and_front(d)
    tables(d)
    plants(d)
    # the bar is also a cutout (base line 162) so the barista behind it is drawn behind it
    front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bar(ImageDraw.Draw(front))
    img = img.convert("RGBA")
    img.alpha_composite(front)
    img.save(OUT / "ground.png")
    front.save(OUT / "front_bar.png")
    print(f"wrote {OUT / 'ground.png'} and front_bar.png {W}x{H}")


if __name__ == "__main__":
    main()
