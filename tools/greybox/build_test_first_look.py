"""Grey-box first-look shot for the test shop (D-065, docs/painted/first-look.md).

A tall canvas seen from just inside the shop's street door, looking up: wooden ceiling beams
running toward the back wall, then the shelves. Village palette only. The light layer is one soft
shaft from the street door (additive, soft alpha). The canvas is 704x720 so the shot pans down
360 px and sideways 64 px. Writes content/village_greybox/assets/painted/test_store/first_look*.png.
Run from the repo root:

    python tools/greybox/build_test_first_look.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path("content/village_greybox/assets/painted/test_store")
W, H = 704, 720
VP = (352, 470)                      # vanishing point: the middle of the back wall

INK, INK2, CAP = "#1b1725", "#3d3445", "#6e5f63"
WALL, WALL_LIGHT, BASE = "#ddcdb7", "#f1e6d2", "#8c7a72"
WOOD_D, WOOD, WOOD_L = "#3f2a22", "#5f3f2d", "#83593b"
GOODS = ["#e0a92f", "#b8322e", "#2a9c98", "#4f8644", "#3452a8", "#f4d36a", "#c4336f", "#f7f1e3"]
BACK = (212, 400, 492, 560)          # back wall face on the canvas


def toward(p, k):
    """Point k of the way from p to the vanishing point."""
    return (round(p[0] + (VP[0] - p[0]) * k), round(p[1] + (VP[1] - p[1]) * k))


def main() -> None:
    im = Image.new("RGBA", (W, H), WALL)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = BACK
    # ceiling: the plane between the top edge of the canvas and the back wall's top
    d.polygon([(0, 0), (W, 0), (x1, y0), (x0, y0)], fill=WALL_LIGHT)
    # side walls
    d.polygon([(0, 0), (x0, y0), (x0, y1), (0, H)], fill=WALL)
    d.polygon([(W, 0), (x1, y0), (x1, y1), (W, H)], fill=WALL)
    d.polygon([(0, H), (x0, y1), (x1, y1), (W, H)], fill=BASE)
    # beams across the ceiling, closer together toward the back
    for k in (0.0, 0.3, 0.52, 0.68, 0.8, 0.89, 0.95):
        a, b = toward((0, 0), k), toward((W, 0), k)
        t = max(2, round(26 * (1 - k)))
        d.rectangle([a[0], a[1], b[0], a[1] + t], fill=WOOD)
        d.line([a[0], a[1] + t, b[0], a[1] + t], fill=WOOD_D)
    for x in (0, W):                 # wall plates along both sides
        for k0, k1 in ((0.0, 1.0),):
            p0, p1 = toward((x, 0), k0), toward((x, 0), k1 - 0.001)
            d.line([p0, p1], fill=WOOD_D, width=3)
    # back wall with shelves and goods
    d.rectangle(BACK, fill=WALL)
    d.rectangle([x0, y1 - 14, x1, y1], fill=BASE)
    for sx in (x0 + 12, x0 + 146):
        d.rectangle([sx, y0 + 16, sx + 122, y1 - 16], fill=WOOD)
        for row, sy in enumerate(range(y0 + 24, y1 - 30, 30)):
            d.rectangle([sx + 4, sy, sx + 118, sy + 22], fill=WOOD_D)
            for k, gx in enumerate(range(sx + 7, sx + 112, 11)):
                d.rectangle([gx, sy + 6, gx + 7, sy + 21], fill=GOODS[(k * 3 + row * 5 + sx) % len(GOODS)])
            d.line([sx + 4, sy + 22, sx + 118, sy + 22], fill=WOOD_L)
    d.rectangle(BACK, outline=INK2)
    for corner in ((0, 0), (W, 0), (0, H), (W, H)):
        d.line([corner, toward(corner, 1)], fill=INK2)
    d.rectangle([0, 0, W - 1, H - 1], outline=CAP)
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / "first_look.png")
    # light: one warm shaft from the street door behind the viewer, falling on the back wall
    light = Image.new("L", (W, H), 0)
    ImageDraw.Draw(light).polygon([(150, H), (300, H), (430, y0 + 60), (360, y0 + 40)], fill=110)
    light = light.filter(ImageFilter.GaussianBlur(18))
    glow = Image.new("RGBA", (W, H), (244, 211, 106, 0))
    glow.putalpha(light)
    glow.save(OUT / "first_look_light.png")


if __name__ == "__main__":
    main()
