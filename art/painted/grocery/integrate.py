"""Builds the grocery room (vgb.section.grocery) from Chat's v1 kit (2026-12-17, 352 x 448).

    python art/painted/grocery/integrate.py

chat-v1/ holds Chat's empty shell (grocery_empty_pixel.png), 21 native pixel assets (pixel_assets/) and their
top-left placements (placements.json). Wall pieces are baked into the ground, hanging pieces go to the overhead,
floor pieces become walk-behind cutouts (full-room RGBA, base_y = bottom row + 1). MOVE nudges a piece away from
Chat's spot (the shell has nothing under the pieces, so moving them is free): the counter and islands sit a little
left so the owner has a strip behind the counter.

The counter runs front to back, so one base row can't sort it: shoppers in the aisle west of it stand in front of
its glass face, the owner east of it stands behind it. It is cut at column SPLIT_X: the west part draws under
anyone standing on the floor (base_y = floor top), the east part keeps the counter's own base and hides the owner's
legs.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "chat-v1"
REPO = HERE.parents[2]
OUT = REPO / "content" / "village_greybox" / "assets" / "painted" / "grocery"
SIZE = (352, 448)

WALL = ["patio_plants", "bead_curtain", "wall_baskets_and_plant", "rear_stock_shelves", "guadalupe_picture",
        "calendar", "produce_run"]          # produce leans on the left wall: everything in the aisle is in front of it
OVERHEAD = ["hanging_chiles", "hanging_snacks", "bare_bulb"]
SPLIT_X = 300
FLOOR_TOP = 152
MOVE = {"glass_counter": (-12, 0), "dry_goods_island_back": (-8, 0), "dry_goods_island_front": (-8, 0)}


def main() -> None:
    places = {p["name"]: p for p in json.loads((SRC / "placements.json").read_text())}
    ground = Image.open(SRC / "grocery_empty_pixel.png").convert("RGBA")
    over = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    cutouts = []
    for name, p in sorted(places.items(), key=lambda kv: kv[1]["order"]):
        img = Image.open(SRC / "pixel_assets" / f"{name}.png").convert("RGBA")
        dx, dy = MOVE.get(name, (0, 0))
        at = (p["x"] + dx, p["y"] + dy)
        if name in WALL:
            ground.alpha_composite(img, at)
        elif name in OVERHEAD:
            over.alpha_composite(img, at)
        else:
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
    over.save(OUT / "overhead.png")
    print(json.dumps(cutouts, indent=1))


if __name__ == "__main__":
    main()
