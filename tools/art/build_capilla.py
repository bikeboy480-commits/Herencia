"""The hillside chapel, from Chat's painting (art/painted/capilla/chat_v1/composition-2x.png, 416x624, exact 2x blocks in
the village palette).

The painting is one flat picture, so it is used whole as the ground. The pieces people can walk behind are copied out of it,
pixel for pixel, as cut-outs that lie exactly over themselves: nothing under them needs repainting.
Writes content/village_greybox/assets/painted/capilla/, painted/capilla.json, routines/capilla.json and the plan entry.
Run from the repo root:

    python tools/art/build_capilla.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "greybox"))
from build_main_street_shops import Room, write_data  # noqa: E402

SRC = ROOT / "art/painted/capilla/chat_v1/composition-2x.png"
OUT = ROOT / "content/village_greybox/assets/painted/capilla"
W, H = 208, 312
GAP = (84, 124)                                         # street door
# Standing pieces: name -> box x0, y0, x1, y1 (1x) and the row the piece stands on.
PIECES = {
    "pew_left_1": ((16, 150, 85, 178), 177), "pew_right_1": ((123, 150, 192, 178), 177),
    "pew_left_2": ((16, 218, 85, 246), 245), "pew_right_2": ((123, 218, 192, 246), 245),
    "candle_table": ((22, 254, 61, 290), 289), "flower_pot": ((144, 254, 172, 292), 291), "broom": ((172, 247, 191, 293), 292),
}
SOLIDS = [(66, 98, 78, 10), (28, 98, 19, 9), (16, 166, 68, 11), (124, 166, 68, 11), (16, 234, 68, 11), (124, 234, 68, 11),
          (23, 279, 37, 10), (147, 283, 24, 8), (173, 285, 15, 7)]                        # altar, plant, then PIECES
FLOOR = [(126, 180, 190, 216), (62, 110, 74, 122), (84, 284, 122, 296), (26, 172, 46, 175)]  # tiles, sunlight, pew shadow


def cut(a: np.ndarray, box, floor: set) -> np.ndarray:
    """The piece in the box: everything but the floor that reaches the box's edge."""
    x0, y0, x1, y1 = box
    part = a[y0:y1, x0:x1]
    bare = np.array([[tuple(c) in floor for c in row] for row in part])
    lab, _ = ndimage.label(np.pad(bare, 1, constant_values=True))
    piece = (lab != lab[0, 0])[1:-1, 1:-1]
    lab, n = ndimage.label(piece, np.ones((3, 3)))
    piece = lab == 1 + np.argmax(ndimage.sum(piece, lab, range(1, n + 1)))
    out = np.zeros((H, W, 4), np.uint8)
    out[y0:y1, x0:x1][piece] = np.dstack([part, np.full(part.shape[:2], 255, np.uint8)])[piece]
    return out


def main() -> None:
    big = np.asarray(Image.open(SRC).convert("RGB"))
    a = big[::2, ::2]
    if big.shape[:2] != (2 * H, 2 * W) or not (np.kron(a, np.ones((2, 2, 1), np.uint8)) == big).all():
        raise SystemExit(f"{SRC} is not a {2 * W}x{2 * H} picture made of 2x2 blocks")
    floor = {tuple(c) for x0, y0, x1, y1 in FLOOR for c in a[y0:y1, x0:x1].reshape(-1, 3)}
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("front_*.png"):
        old.unlink()
    Image.fromarray(a).convert("RGBA").save(OUT / "ground.png")
    r = Room("capilla", W, H)
    for name, (box, base) in PIECES.items():
        Image.fromarray(cut(a, box, floor)).save(OUT / f"front_{name}.png")
        r.cuts.append((name, None, base))
    r.walk = [(16, 98, W - 16, H - 16), (GAP[0], H - 16, GAP[1], H)]
    r.solids = SOLIDS
    r.backs = [("back_wall", (16, 8, W - 32, 90), [])]
    r.people = [("rezando", "vgb.spr.abuela_3", 134, 142, "up")]
    r.spots = [("rezando", 134, 142)]
    r.lights = [(104, 84, 100), (41, 266, 70), (104, 200, 120)]
    r.spawn, r.exit = (104, 288), (GAP[0], H - 10, GAP[1] - GAP[0], 10)
    r.street = ("vgb.screen.hillside_lower_01", "from_capilla")
    write_data("capilla", r, over=False, links=["vgb.section.hillside_lower"])
    print("wrote capilla", W, H, "pieces", len(PIECES))


if __name__ == "__main__":
    main()
