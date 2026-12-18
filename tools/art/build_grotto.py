"""Grotto: the walled shrine garden behind the bell tower, ChatGPT's VM-03 layer pack wired as a small painted section.

Sources (art/painted/grotto/chat_v1/, 160x176 at 1x, 14 layers in registration.json order, walk-mask-1x.png).
The pack's colours are the church terrace palette (arrival) but for a few pixels; those snap to the nearest colour.

Until terrace v5 paints the grotto into the terrace, it is its own place (Matt 2026-12-18 "plug in the grotto"):
the old west stair at the atrio's top-left corner leads up to it. The screen is tagged "closeup" so it is drawn at
room zoom with soft dark edges, under the outdoor day and night.

Layers people pass in front of or behind (front wall, gate arch, gate leaves) are cut-outs at their registered
bases; the two tree canopies hang overhead; everything else is flattened into the ground.

    python tools/art/build_grotto.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_church_terrace import _dump, arrival_palette, rects, snap

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/grotto/chat_v1"
OUT = ROOT / "content/village_greybox/assets/painted/grotto"
DATA = ROOT / "content/village_greybox/painted/grotto.json"
PLAN = ROOT / "content/village_greybox/world_plan/main_village.json"
REL = "assets/painted/grotto"
W, H = 160, 176
SECTION = "vgb.section.grotto"
SCREEN = "vgb.screen.grotto_01"
CUTOUTS = {"09-front-wall", "10-gate-leaf-left-open", "11-gate-leaf-right-open", "12-gate-arch"}
OVERHEAD = {"04-orange-tree-canopy", "08-guava-canopy"}
PAVING = (4, 156, 152, 176)   # x0, x1, y0, y1: the paving outside the gate is walkable edge to edge
SPAWNS = [{"id": "from_terrace", "at": [102, 168], "facing": "up"}]
EXITS = [{"id": "to_terrace", "rect": {"x": 60, "y": 172, "w": 84, "h": 4}, "to": "vgb.screen.church_terrace_01",
          "spawn": "from_grotto"}]
# The shrine: where a visitor stops to look (README approach marker).
SPOTS = [{"id": "shrine", "at": [103, 104]}]


def main() -> None:
    reg = json.loads((SRC / "registration.json").read_text(encoding="utf-8"))
    pal = arrival_palette()
    OUT.mkdir(parents=True, exist_ok=True)
    ground = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    overhead = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cutouts = []
    for layer in reg["preview_stack_back_to_front"]:
        stem = Path(layer["file"]).stem
        im = snap(Image.open(SRC / layer["file"]).convert("RGBA"), pal)
        assert im.size == (W, H), stem
        if stem in OVERHEAD:
            overhead.alpha_composite(im)
        elif stem in CUTOUTS:
            name = stem.split("-", 1)[1].replace("-", "_")
            im.save(OUT / f"{name}.png")
            cutouts.append({"image": f"{REL}/{name}.png", "base_y": int(layer["base"][1])})
        else:
            ground.alpha_composite(im)
    assert np.array(ground)[:, :, 3].min() == 255, "ground has holes"
    ground.save(OUT / "ground.png")
    overhead.save(OUT / "overhead.png")
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))

    walk = np.asarray(Image.open(SRC / "walk-mask-1x.png").convert("L")) > 127
    walk = walk.copy()
    x0, x1, y0, y1 = PAVING
    walk[y0:y1, x0:x1] = True
    walk_rects = rects(walk)
    screen = {
        "id": SCREEN,
        "section": SECTION,
        "origin": [0, 0],
        "size": [W, H],
        "image": f"{REL}/ground.png",
        "overhead": f"{REL}/overhead.png",
        "cutouts": cutouts,
        "ground": [[[a, b], [c, b], [c, d], [a, d]] for a, b, c, d in walk_rects],
        "spawns": SPAWNS,
        "spots": SPOTS,
        "exits": EXITS,
        "tags": ["sandbox", "closeup"],
    }
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 1,
             "links": ["vgb.section.church_terrace"], "palette": "vgb.palette.arrival", "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].insert(ids.index("vgb.section.church_terrace") + 1, entry)
    PLAN.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "cutouts", len(cutouts), "walk rects", len(walk_rects))


if __name__ == "__main__":
    main()
