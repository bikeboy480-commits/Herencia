"""Regenerates the placeholder art in tests/fixtures. Run from the repo root:

    python tests/fixtures/make_art_fixtures.py

Shapes are flat placeholder blocks. Colors come from tests/fixtures/palette/test-48.json,
a test palette that is not the Herencia-48 master palette.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PACK = ROOT / "packs" / "tst_core" / "assets"
PAL = ROOT / "palette" / "test-48.json"

# 48 distinct colors: 16 hues x 3 values.
COLORS = [f"#{r:02x}{g:02x}{b:02x}" for r in (0x20, 0x80, 0xe0) for g in (0x20, 0x60, 0xa0, 0xe0)
          for b in (0x40, 0xc0, 0xff, 0x00)][:48]
assert len(set(COLORS)) == 48


def rgb(i):
    c = COLORS[i]
    return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) + (255,)


GRASS, DIRT, BODY, HEAD, TRUNK, WATER_A, WATER_B, INK = (rgb(i) for i in (6, 33, 3, 44, 17, 2, 14, 0))


def character_sheet():
    """144x256: 3 columns (neutral, step A, step B) x 4 rows (down, left, right, up)."""
    img = Image.new("RGBA", (144, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row in range(4):
        for col in range(3):
            x0, y0 = col * 48, row * 64
            d.rectangle([x0 + 16, y0 + 14, x0 + 31, y0 + 25], fill=HEAD)   # rows 14..25
            d.rectangle([x0 + 15, y0 + 26, x0 + 32, y0 + 59], fill=BODY)   # rows 26..59, baseline 59
            if col:  # stepping foot one pixel lower, inside the foot margin
                fx = x0 + (16 if col == 1 else 28)
                d.rectangle([fx, y0 + 60, fx + 3, y0 + 60], fill=INK)
    return img


def tileset():
    """256x128 atlas: corner16 block at (0,0), tree 1x2 at (4,0), water 2 frames at (5,0), grass variant (7,0),
    overhead canopy (5,1), pebble decal (6,1)."""
    img = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for mask in range(16):
        tx, ty = (mask % 4) * 32, (mask // 4) * 32
        for bit, (qx, qy) in zip((1, 2, 4, 8), ((0, 0), (16, 0), (0, 16), (16, 16))):
            d.rectangle([tx + qx, ty + qy, tx + qx + 15, ty + qy + 15], fill=DIRT if mask & bit else GRASS)
    d.rectangle([128 + 4, 0 + 2, 128 + 27, 30], fill=HEAD)        # canopy
    d.rectangle([128 + 12, 31, 128 + 19, 63], fill=TRUNK)          # trunk
    d.rectangle([160, 0, 191, 31], fill=WATER_A)
    d.rectangle([192, 0, 223, 31], fill=WATER_B)
    d.rectangle([224, 0, 255, 31], fill=GRASS)
    d.point((240, 16), fill=INK)
    d.rectangle([160 + 2, 32 + 2, 160 + 29, 32 + 20], fill=HEAD)   # overhead canopy
    d.rectangle([192 + 10, 32 + 12, 192 + 13, 32 + 15], fill=INK)  # pebbles
    d.rectangle([192 + 20, 32 + 20, 192 + 22, 32 + 22], fill=TRUNK)
    return img


def flat(size, color):
    return Image.new("RGBA", size, color)


def main():
    PAL.write_text(json.dumps({"format": "herencia.palette", "id": "test_48", "colors": COLORS,
                               "applies_to": ["sprites", "tilesets", "portraits"]}, indent=2) + "\n")
    out = {
        "sprites/characters/chr_a.png": character_sheet(),
        "tilesets/tst_village.png": tileset(),
        "portraits/chr_b.png": flat((32, 32), BODY),
        "guide/fg_a_0.png": flat((64, 48), TRUNK),
    }
    for rel, img in out.items():
        path = PACK / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path, optimize=True)


if __name__ == "__main__":
    main()
