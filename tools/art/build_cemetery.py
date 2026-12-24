"""Cemetery, Calvario chapel and look-out: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/cemetery_blender.py). One way in: the path at the bottom, which
will come up from the coffee edge. Until that is built it joins the school's log steps directly.

Source (art/painted/cemetery/chat_v1/): full canvas 1920x1584 layers with hard alpha; stack-order.txt gives the draw
order and rebuilds composition-2x.png; walk-mask.png and stairs-mask.png mark the ground. Conversion, palette and
layer rules are the hillside's (build_hillside_lower.py): what nobody can walk behind is painted into the ground, the
rest are cut-outs. The candles are painted unlit; art/painted/cemetery/night.json lights some of them.

    python tools/art/build_cemetery.py
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image

import night_kit
from greens import greener
from build_hillside_lower import PLAN, half, over, section_palette, snap, write_plan
from build_riverside_west import ROOT, _dump, rects
from build_school_court import LAMP_GLASS

SRC = ROOT / "art/painted/cemetery/chat_v1"
LAMP = ROOT / "art/painted/school_court/chat_v1/lights/street-lamp.png"
REL = "assets/painted/cemetery"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/cemetery.json"
W, H = 960, 792
SECTION = "vgb.section.cemetery"
SCREEN = "vgb.screen.cemetery_01"
PALETTE = "vgb.palette.cemetery"

# Cut-outs: layer -> base row (1x). Everything else is painted into the ground. The graves go row by row, 01 at the back.
CUTOUTS = {
    "big-cross": 164, "gate-arch": 454, "chapel": 230, "chapel-pot-left": 232, "chapel-pot-right": 233,
    "chapel-cross-left": 224, "chapel-cross-middle": 228, "chapel-cross-right": 247,
    "graves-left-01": 214, "graves-right-01": 214, "graves-left-02": 264, "graves-right-02": 264,
    "graves-left-03": 311, "graves-right-03": 311, "graves-left-04": 357, "graves-right-04": 357,
    "graves-left-05": 399, "graves-right-05": 399,
    "lookout-bench-left": 482, "lookout-bench-right": 481, "lookout-rail": 565, "tree-trunk-lookout": 474,
}
LAMPS = {"lamp_fork": (555, 567)}                       # foot, on the grass where the paths part

SPAWNS = [
    {"id": "start", "at": [576, 740], "facing": "up"},
    {"id": "from_path", "at": [579, 768], "facing": "up"},
]
# The coffee edge comes between the two once it is painted; then this exit and the school's to_cemetery go there.
EXITS = [
    {"id": "to_path", "rect": {"x": 554, "y": 786, "w": 48, "h": 6}, "to": "vgb.screen.school_court_01",
     "spawn": "from_cemetery"},
]


def mask(name: str) -> np.ndarray:
    return np.asarray(Image.open(SRC / f"{name}.png").convert("L"))[::2, ::2] > 127


def flight() -> list[list[int]]:
    ys, xs = np.nonzero(mask("stairs-mask"))
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def main() -> None:
    order = [l.strip()[:-4] for l in (SRC / "stack-order.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    layers = {n: half(SRC / "layers" / f"{n}.png") for n in order}
    comp = np.zeros((H, W, 4), np.uint8)
    for a in layers.values():
        over(comp, a)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = section_palette(plan, comp, greener(comp))

    ground = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, np.ndarray] = {}
    overhead = None
    for n, a in layers.items():
        a = snap(greener(a), pal)
        if n in CUTOUTS:
            cut[n] = a
        elif n == "overhead":
            overhead = a
        else:
            for c in cut.values():                      # over a cut-out it goes onto the cut-out
                over(c, a, c[..., 3] > 0)
            over(ground, a)
    assert ground[..., 3].min() == 255, "ground has holes"
    pieces = [(n.replace("-", "_"), a, CUTOUTS[n]) for n, a in cut.items()]

    walk_on = mask("walk-mask")
    lights = []
    lamp = snap(half(LAMP), pal)
    ys, xs = np.nonzero(lamp[..., 3])
    foot_x = int(round((xs[ys >= ys.max() - 1].min() + xs[ys >= ys.max() - 1].max()) / 2))
    for name, (x, y) in LAMPS.items():
        dx, dy = x - foot_x, y - int(ys.max())
        a = np.zeros((H, W, 4), np.uint8)
        a[ys + dy, xs + dx] = lamp[ys, xs]
        pieces.append((name, a, y))
        x0, y0, x1, y1 = LAMP_GLASS
        lights.append({"id": name, "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True})
        walk_on[y - 5:y + 3, x - 5:x + 6] = False

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    Image.fromarray(overhead).save(OUT / "overhead.png")
    for n, a, _ in pieces:
        Image.fromarray(a).save(OUT / f"{n}.png")
    cutouts = sorted(({"image": f"{REL}/{n}.png", "base_y": base} for n, _, base in pieces),
                     key=lambda c: (c["base_y"], c["image"]))
    walk = rects(walk_on)
    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png", "overhead": f"{REL}/overhead.png", "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk],
        "stairs": [{"id": "chapel_steps", "area": flight()}],
        "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "cemetery", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps, ["vgb.section.school_court"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk))


if __name__ == "__main__":
    main()
