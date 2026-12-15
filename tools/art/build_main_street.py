"""Builds the painted main street (vgb.section.main_street) from its one section canvas.

    python tools/art/build_main_street.py

The main street runs from the square's south mouth over the bridge to the arrival area. It was painted ground
first (Matt, 2026-12-15): one ChatGPT painting of the whole street ground, then one painting of every building
on top of it, both over a 3D blockout at the game camera (herencia-content art-src/main_village/main_street/).
art/painted/main_street/ holds the section layers (688 x 1088; origin = square canvas (656, 1056)):

- ground.png      the painting (rows 0-32 = square bottom rows, 760-1056 river + bridge, 1056-1088 arrival top)
- overhead.png    pieces always drawn over people (wires, lamp arms)
- walk.png        where feet may go (white)
- cutouts/*.png   masks of painted things people walk behind; cutouts/bases.json gives each base row

Screens: 01 cross street and row A, 02 row B, 03 river walk and bridge. The street replaces the test link that
joined the square's main street mouth (square screen 08) straight to the arrival area.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "art"))
from build_square import rects, _spans, _dump  # noqa: E402

SRC = REPO / "art" / "painted" / "main_street"
PACK = REPO / "content" / "village_greybox"
OUT = PACK / "assets" / "painted" / "main_street"
SECTION = "vgb.section.main_street"
PALETTE = "vgb.palette.arrival"
SIZE = (688, 384)
OVERLAP = 32
CELLS = {1: (0, 0), 2: (0, 352), 3: (0, 704)}
ROAD_X = (296, 100)   # exit rect x and width at both ends (road 286-405)

EXTRA = {
    1: {"spawns": [{"id": "from_square", "at": [346, 40], "facing": "down"}],
        "exits": [{"id": "to_square", "rect": {"x": ROAD_X[0], "y": 0, "w": ROAD_X[1], "h": 6},
                   "to": "vgb.screen.square_08", "spawn": "from_main_street"}]},
    3: {"spawns": [{"id": "from_arrival", "at": [346, 360], "facing": "up"}],
        "exits": [{"id": "to_arrival", "rect": {"x": ROAD_X[0], "y": 378, "w": ROAD_X[1], "h": 6},
                   "to": "vgb.screen.arrival_01", "spawn": "from_main_street"}]},
}


def screen_id(n: int) -> str:
    return f"vgb.screen.main_street_{n:02d}"


def cell_of(base: int) -> int:
    """The screen that owns a cutout: the lowest screen whose rows hold its base row."""
    for n in sorted(CELLS, reverse=True):
        oy = CELLS[n][1]
        if oy <= base - 1 < oy + SIZE[1]:
            return n
    return 1


def main() -> None:
    ground = Image.open(SRC / "ground.png").convert("RGBA")
    overhead = Image.open(SRC / "overhead.png").convert("RGBA")
    walk = np.asarray(Image.open(SRC / "walk.png").convert("L")) > 127
    bases = json.loads((SRC / "cutouts" / "bases.json").read_text(encoding="utf-8"))
    g = np.asarray(ground)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()

    screens = []
    for n, (ox, oy) in CELLS.items():
        box = (ox, oy, ox + SIZE[0], oy + SIZE[1])
        ground.crop(box).save(OUT / f"screen_{n:02d}.png")
        sc = {"id": screen_id(n), "section": SECTION, "origin": [ox, oy], "size": list(SIZE),
              "image": f"assets/painted/main_street/screen_{n:02d}.png"}
        overhead.crop(box).save(OUT / f"overhead_{n:02d}.png")
        sc["overhead"] = f"assets/painted/main_street/overhead_{n:02d}.png"
        cutouts = []
        for name, base in sorted(bases.items(), key=lambda kv: kv[1]):
            # a cutout is drawn on every screen it reaches, so walk-behind holds across the overlaps
            m = np.asarray(Image.open(SRC / "cutouts" / f"{name}.png").convert("RGBA"))[..., 3] > 0
            sub = m[oy:oy + SIZE[1], ox:ox + SIZE[0]]
            if not sub.any():
                continue
            local = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
            local[sub] = g[oy:oy + SIZE[1], ox:ox + SIZE[0]][sub]
            Image.fromarray(local).save(OUT / f"front_{n:02d}_{name}.png")
            cutouts.append({"image": f"assets/painted/main_street/front_{n:02d}_{name}.png", "base_y": max(0, base - oy)})
        if cutouts:
            sc["cutouts"] = cutouts
        sc["ground"] = [[[x0, y0], [x1 - 1, y0], [x1 - 1, y1 - 1], [x0, y1 - 1]]
                        for x0, y0, x1, y1 in rects(walk[oy:oy + SIZE[1], ox:ox + SIZE[0]])]
        sc.update(EXTRA.get(n, {}))
        screens.append(sc)

    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": screens}
    (PACK / "painted" / "main_street.json").write_text(_dump(doc), encoding="utf-8")

    plan_path = PACK / "world_plan" / "main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 3,
             "links": ["vgb.section.square", "vgb.section.arrival"], "palette": PALETTE,
             "screens": [{"id": s["id"], "origin": s["origin"]} for s in screens]}
    plan["sections"] = [s for s in plan["sections"] if s["id"] != SECTION] + [entry]
    joins = [j for j in plan.get("joins", []) if not j["id"].startswith("vgb.join.main_street_")]
    for a, b in ((1, 2), (2, 3)):
        ax, ay = CELLS[a]
        prof = walk[ay + SIZE[1] - OVERLAP // 2, ax:ax + SIZE[0]]
        joins.append({"id": f"vgb.join.main_street_{a:02d}_{b:02d}", "a": screen_id(a), "b": screen_id(b),
                      "edge": "south", "overlap": OVERLAP, "first": "a", "walk": _spans(prof)})
    plan["joins"] = joins
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print(f"{len(screens)} screens, {sum(len(s['ground']) for s in screens)} walk rects, "
          f"{sum(len(s.get('cutouts', [])) for s in screens)} cutouts, {len(joins)} joins in plan")


if __name__ == "__main__":
    main()
