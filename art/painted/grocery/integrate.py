"""Builds the grocery room (vgb.section.grocery) from Chat's kit (chat-v2, 2026-12-17, 352 x 448).

    python art/painted/grocery/integrate.py

chat-v2/ holds Chat's game kit: grocery_background.png (room with wall-fixed stock), grocery_overhead.png
(hanging goods, bulb and clip strings on flat magenta #ff00ff), props/*.png with their top-left placements
(placements.json). chat-v1 (the first, softer kit) is in git history.

The produce run leans on the left wall, so it is baked into the ground (everything in the aisle is in front of
it). The other floor props become walk-behind cutouts (full-room RGBA, base_y = bottom row + 1). MOVE nudges a
prop away from Chat's spot (the background has nothing under the props, so moving them is free): the counter
and islands sit a little left so the owner has a strip behind the counter.

The counter runs front to back, so one base row can't sort it: shoppers in the aisle west of it stand in front of
its glass face, the owner east of it stands behind it. It is cut at column SPLIT_X: the west part draws under
anyone standing on the floor (base_y = floor top), the east part keeps the counter's own base and hides the owner's
legs.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "chat-v2"
REPO = HERE.parents[2]
OUT = REPO / "content" / "village_greybox" / "assets" / "painted" / "grocery"
SIZE = (352, 448)

BAKED = {"produce_run"}
SPLIT_X = 300
FLOOR_TOP = 152
MOVE = {"glass_counter": (-12, 0), "dry_goods_island_back": (-8, 0), "dry_goods_island_front": (-8, 0)}


def keyed(path: Path) -> Image.Image:
    """The overhead with its magenta made transparent."""
    a = np.array(Image.open(path).convert("RGBA"))
    a[(a[:, :, :3] == (255, 0, 255)).all(axis=2)] = 0
    return Image.fromarray(a)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("front_*.png"):
        old.unlink()
    ground = Image.open(SRC / "grocery_background.png").convert("RGBA")
    cutouts = []
    for p in json.loads((SRC / "placements.json").read_text(encoding="utf-8")):
        name = Path(p["file"]).stem
        img = Image.open(SRC / p["file"]).convert("RGBA")
        dx, dy = MOVE.get(name, (0, 0))
        at = (p["x"] + dx, p["y"] + dy)
        if name in BAKED:
            ground.alpha_composite(img, at)
            continue
        layer = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        layer.alpha_composite(img, at)
        base = at[1] + img.height
        if name == "glass_counter":
            for part, box, b in (("west", (0, 0, SPLIT_X, SIZE[1]), FLOOR_TOP), ("east", (SPLIT_X, 0) + SIZE, base)):
                piece = Image.new("RGBA", SIZE, (0, 0, 0, 0))
                piece.paste(layer.crop(box), box[:2])
                piece.save(OUT / f"front_{name}_{part}.png")
                cutouts.append({"image": f"assets/painted/grocery/front_{name}_{part}.png", "base_y": b})
            continue
        layer.save(OUT / f"front_{name}.png")
        cutouts.append({"image": f"assets/painted/grocery/front_{name}.png", "base_y": base})
    ground.save(OUT / "ground.png")
    keyed(SRC / "grocery_overhead.png").save(OUT / "overhead.png")
    print(json.dumps(cutouts, indent=1))


if __name__ == "__main__":
    main()
