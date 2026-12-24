"""Orchards and east river walk: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/orchard_blender.py); art approved by Matt 2026-12-24. It sits
straight east of the school: the lane by the tin-roof house and the river walk both carry on into it.

Source (art/painted/orchards/chat_v3/): full canvas 2624x1600 layers with hard alpha; stack-order.txt gives the draw
order and rebuilds composition-2x.png pixel for pixel. The first 212 px (1x) of the canvas repeat the school's right
side. The section starts after them; build_school_court.py takes the two trails and its half of the big river tree from
the same files (school_strip), so the tree stands across the join.

Conversion, palette and layer rules are the hillside's (build_hillside_lower.py) and the greens are the village's
(greens.py). What nobody can walk behind is painted into the ground. Every tree is a cut-out of its own with its trunk.
Walls that run at a slant are cut into upright slices, each with a base row between the feet behind it and the feet in
front of it (SLICED). Cut-outs whose base rows are within MERGE px share one picture, to save memory on the phone.

    python tools/art/build_orchards.py
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import night_kit
from build_hillside_lower import PLAN, half, over, section_palette, snap, write_plan
from build_riverside_west import ROOT, _dump, rects
from greens import greener

SRC = ROOT / "art/painted/orchards/chat_v3"
LAMP = ROOT / "art/painted/school_court/chat_v1/lights/street-lamp.png"
LAMP_GLASS = (11, 17, 21, 19)                           # on the 44x115 picture
REL = "assets/painted/orchards"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/orchards.json"
STRIP = 212                                             # px of the school at the left of the painting
W, H = 1100, 800
SECTION = "vgb.section.orchards"
SCREEN = "vgb.screen.orchards_01"
PALETTE = "vgb.palette.orchards"
MERGE = 3

# Painted into the ground: out of reach, or a wall that people only ever pass beside.
GROUND = {"avocado", "sweetgum", "hill-oak", "end-house-tree", "hive-1", "hive-2", "hive-3", "hive-4", "school-tree-01",
          "school-tree-02", "west-sapling", "wall-orange-west", "wall-orange-east", "wall-peach-east", "water-tank",
          "wall-beach-west-return", "wall-beach-east-return"}
SLICED = {"wall-orange-southwest", "wall-peach-west", "wall-peach-northwest"}
SLICE = 32
# Stands on another cut-out and goes with it.
JOINED = {"shed-back-crate-1": "packing-shed", "shed-back-crate-2": "packing-shed", "shed-back-crate-3": "packing-shed",
          "shed-back-crate-4": "packing-shed", "shed-crate": "packing-shed", "sorting-table": "packing-shed",
          "scale-table": "packing-shed", "scale": "packing-shed", "sack-1": "packing-shed", "sack-2": "packing-shed",
          "pot-3": "farmhouse", "chair-porch-left": "farmhouse", "chair-porch-right": "farmhouse", "hammock": "farmhouse",
          "sink": "pink-house", "bucket": "pink-house", "washing-line": "pink-house", "laundry-pole-1": "pink-house",
          "laundry-pole-2": "pink-house", "market-crate": "market-stall",
          "orange-crate-2": "orange-crate-1", "orange-crate-3": "orange-crate-1", "orange-crate-4": "orange-crate-1"}
# Base rows that are not the picture's lowest row.
BASES = {"farmhouse": 274, "packing-shed": 272,
         "peach-gatepost-1": 347, "peach-gatepost-2": 347,  # over the wall ends, which are rough under them
         "rope-swing": 740}                             # hangs in front of the river tree (736), a picture of its own

# Greener greens (greens.py), section px: crowns that turn olive instead, and yellow things that stay.
GREENS = {"olive": [(840, -30, 1084, 200), (170, 292, 272, 402), (258, 308, 360, 400), (364, 318, 468, 408),
                    (173, 378, 281, 465), (284, 374, 386, 463), (389, 370, 498, 464), (504, 380, 605, 469),
                    (174, 438, 274, 533), (273, 435, 376, 531), (370, 439, 471, 533), (505, 447, 606, 531)],
          "keep": [(76, 0, 212, 44), (552, 218, 614, 308), (744, 456, 776, 496)]}

LAMPS = {"lamp_lane": ((108, 402), False), "lamp_farm": ((630, 336), True), "lamp_bend": ((914, 470), False),
         "lamp_wall": ((352, 598), False), "lamp_river": ((634, 598), True), "lamp_seat": ((924, 588), False)}

# Dirt of the lane and the yard that Chat's walk mask leaves closed (section px).
WALK_MORE = [[(852, 306), (884, 316), (924, 340), (958, 380), (984, 424), (990, 462), (980, 500), (956, 536), (930, 560), (900, 560),
              (920, 520), (930, 440), (900, 370)],
             # Between the two walls the lane is 5 px on the mask; the ground runs on behind the lower walls.
             [(418, 304), (482, 304), (482, 317), (418, 319)],
             [(526, 308), (616, 308), (616, 317), (526, 317)],
             # The river walk passes behind the big tree, which stands on the bank below it.
             [(20, 556), (101, 556), (101, 616), (20, 616)]]
WALK_LESS = [(655, 534, 690, 542)]                      # under the sink of the pink house
SPAWNS = [
    {"id": "start", "at": [560, 316], "facing": "down"},
    {"id": "from_school_lane", "at": [18, 402], "facing": "right"},
    {"id": "from_school_lot_top", "at": [18, 455], "facing": "right"},
    {"id": "from_school_lot_low", "at": [18, 545], "facing": "right"},
    {"id": "from_school_river", "at": [18, 603], "facing": "right"},
]
# Left edge, top to bottom: rows, and the school's spawn they lead to. The school has the same four the other way.
JOIN = [("lane", 376, 420), ("lot_top", 420, 500), ("lot_low", 500, 587), ("river", 587, 622)]
FLIGHT_NAMES = ("orange_gate", "peach_lane_gate", "peach_river_gate", "beach_steps")


def dirt(a: np.ndarray) -> np.ndarray:
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return (r > g + 18) & (g > b + 12) & (r > 120)


def school_strip() -> tuple[np.ndarray, np.ndarray]:
    """For build_school_court.py, 1x and STRIP wide: the two new trails, and the school's half of the river tree."""
    ground = half(SRC / "ground.png")[:, :STRIP]
    im = Image.new("L", (STRIP, H), 0)
    d = ImageDraw.Draw(im)
    d.polygon([(70, 372), (STRIP, 378), (STRIP, 414), (188, 405), (70, 402)], fill=255)
    d.polygon([(0, 612), (60, 602), (STRIP, 584), (STRIP, 626), (100, 634), (0, 654)], fill=255)
    m = ndimage.binary_opening(dirt(ground) & (np.asarray(im) > 0), np.ones((2, 2)))
    lab, _ = ndimage.label(m)
    size = np.bincount(lab.ravel())
    size[0] = 0
    m = ndimage.binary_closing(np.pad((size > 300)[lab], 3, mode="edge"), np.ones((5, 5)))[3:-3, 3:-3]
    ground[~m] = 0
    return ground, half(SRC / "layers/ahuehuete.png")[:, :STRIP]


def masks() -> tuple[np.ndarray, list[dict]]:
    walk = np.asarray(Image.open(SRC / "walk-mask.png").convert("L"))[::2, ::2][:, STRIP:] > 127
    im = Image.new("L", (W, H), 0)
    for poly in WALK_MORE:
        ImageDraw.Draw(im).polygon(poly, fill=255)
    walk = walk | (np.asarray(im) > 0)
    for x0, y0, x1, y1 in WALK_LESS:
        walk[y0:y1, x0:x1] = False
    lab, _ = ndimage.label(np.asarray(Image.open(SRC / "stairs-mask.png").convert("L"))[::2, ::2][:, STRIP:] > 127)
    flights = []
    for name, (ys, xs) in zip(FLIGHT_NAMES, ndimage.find_objects(lab), strict=True):
        x0, y0, x1, y1 = xs.start, ys.start, xs.stop - 1, ys.stop - 1
        flights.append({"id": name, "area": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]})
    return walk, flights


def slice_base(p: np.ndarray, walk: np.ndarray) -> int:
    """A row below every foot behind this piece of wall and above every foot in front of it."""
    cols = np.nonzero(p[..., 3].any(0))[0]
    behind, front = [], []
    for x in cols:
        ys = np.nonzero(p[:, x, 3])[0]
        feet = np.nonzero(walk[:, x])[0]
        behind += feet[(feet < ys.max()) & (feet > ys.min() - 60)].tolist()
        front += feet[(feet > ys.max()) & (feet < ys.max() + 60)].tolist()
    lowest = int(np.nonzero(p[..., 3].any(1))[0].max())
    base = min(lowest, min(front) - 1) if front else lowest
    return max(base, max(behind) + 1) if behind and front and max(behind) < min(front) else base


def stood(im: np.ndarray, foot: tuple[int, int]) -> tuple[np.ndarray, int, int]:
    """A picture on the section canvas, the middle of its lowest rows at `foot`; and how far it moved."""
    ys, xs = np.nonzero(im[..., 3])
    low = xs[ys >= ys.max() - 1]
    dx, dy = foot[0] - int(round((low.min() + low.max()) / 2)), foot[1] - int(ys.max())
    a = np.zeros((H, W, 4), np.uint8)
    a[ys + dy, xs + dx] = im[ys, xs]
    return a, dx, dy


def merged(pieces: list) -> list:
    """Pieces with nearly the same base row in one picture, in their old draw order."""
    out: list = []
    for name, a, base in sorted(pieces, key=lambda p: p[2]):
        if out and base - out[-1][2] <= MERGE and not name.startswith("lamp"):
            out[-1][1].append((name, a))
        else:
            out.append((name, [(name, a)], base))
    rank = {name: i for i, (name, _, _) in enumerate(pieces)}
    done = []
    for name, parts, base in out:
        sheet = np.zeros((H, W, 4), np.uint8)
        for _, a in sorted(parts, key=lambda q: rank[q[0]]):
            over(sheet, a)
        done.append((name if len(parts) == 1 else f"row_{base:03d}", sheet, base))
    return done


def main() -> None:
    order = [l.strip()[:-4].removeprefix("layers/") for l in (SRC / "stack-order.txt").read_text(encoding="utf-8").splitlines()
             if l.strip()]
    layers = {}
    for n in order:
        a = half(SRC / "ground.png" if n == "ground" else SRC / "layers" / f"{n}.png")[:, STRIP:]
        if a[..., 3].any():
            layers[n] = a
    comp = np.zeros((H, W, 4), np.uint8)
    for a in layers.values():
        over(comp, a)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = section_palette(plan, comp, greener(comp, **GREENS))
    walk_on, flights = masks()

    ground = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, np.ndarray] = {}
    for n, a in layers.items():
        a = snap(greener(a, **GREENS), pal)
        if n == "ground" or n in GROUND:
            over(ground, a)
        elif n in JOINED:
            over(cut[JOINED[n]], a)
        else:
            cut[n] = a
    assert ground[..., 3].min() == 255, "ground has holes"

    pieces = []
    for n, a in cut.items():
        name = n.replace("-", "_")
        if n not in SLICED:
            pieces.append((name, a, BASES.get(n, int(np.nonzero(a[..., 3].any(1))[0].max()))))
            continue
        xs = np.nonzero(a[..., 3].any(0))[0]
        for i, x in enumerate(range(int(xs.min()), int(xs.max()) + 1, SLICE)):
            p = np.zeros_like(a)
            p[:, x:x + SLICE] = a[:, x:x + SLICE]
            pieces.append((f"{name}_{i + 1}", p, slice_base(p, walk_on)))
    pieces = merged(pieces)

    lights = []
    lamp = snap(half(LAMP), pal)
    for name, (foot, mirrored) in LAMPS.items():
        a, dx, dy = stood(lamp[:, ::-1] if mirrored else lamp, foot)
        pieces.append((name, a, foot[1]))
        x0, y0, x1, y1 = LAMP_GLASS
        if mirrored:
            x0, x1 = lamp.shape[1] - x1, lamp.shape[1] - x0
        lights.append({"id": name, "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True})
        walk_on[foot[1] - 5:foot[1] + 3, foot[0] - 5:foot[0] + 6] = False

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    for n, a, _ in pieces:
        Image.fromarray(a).save(OUT / f"{n}.png")
    cutouts = sorted(({"image": f"{REL}/{n}.png", "base_y": base} for n, _, base in pieces),
                     key=lambda c: (c["base_y"], c["image"]))
    walk = rects(walk_on)
    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png", "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk],
        "stairs": flights, "spawns": SPAWNS,
        "exits": [{"id": f"to_school_{n}", "rect": {"x": 0, "y": y0, "w": 6, "h": y1 - y0},
                   "to": "vgb.screen.school_court_01", "spawn": f"from_orchards_{n}"} for n, y0, y1 in JOIN],
        "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "orchards", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps, ["vgb.section.school_court"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk))


if __name__ == "__main__":
    main()
