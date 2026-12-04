"""Writes a corner16 guide image: a 128x128 PNG showing which corners of each tile
are the upper terrain. Artists paint over it; it is never shipped in a pack.

    python tools/art/terrain_template.py out.png [--scale 4]

Mask = NW*1 + NE*2 + SW*4 + SE*8. Tile for mask m sits at column m % 4, row m // 4.
"""
import argparse

from PIL import Image, ImageDraw

LOWER = (90, 140, 70, 255)
UPPER = (170, 120, 70, 255)
GRID = (20, 20, 20, 255)


def build(scale=1):
    img = Image.new("RGBA", (128, 128), LOWER)
    d = ImageDraw.Draw(img)
    for mask in range(16):
        tx, ty = (mask % 4) * 32, (mask // 4) * 32
        for bit, (qx, qy) in zip((1, 2, 4, 8), ((0, 0), (16, 0), (0, 16), (16, 16))):
            if mask & bit:
                d.rectangle([tx + qx, ty + qy, tx + qx + 15, ty + qy + 15], fill=UPPER)
        d.rectangle([tx, ty, tx + 31, ty + 31], outline=GRID)
    return img.resize((128 * scale, 128 * scale), Image.NEAREST) if scale > 1 else img


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--scale", type=int, default=1)
    a = ap.parse_args()
    build(a.scale).save(a.out)
