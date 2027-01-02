"""Road south, south bank: one whole painting wired as a painted section.

Made in five steps (herencia-content docs/art-rnd/): Claude's rough model, ChatGPT's design painting, Claude's full Blender
scene, ChatGPT's final art over it, and the same view painted empty. Matt approved the final art on 2027-01-02. It sits
straight south of the arrival area: the road and the pasture track come down from there, the ditch path comes from the
maize fields, and the highway is the end. Feet stay on the near side of it.

Source (art/painted/road_south/, 1344 x 832, game size):

- painting.png    the finished art, put into the village's colours here, nothing else
- empty.png       the same place without trees, buildings and props: it lies under every object, so one can be moved
- objects.png     which object each pixel belongs to; objects.json gives its number and the row it stands on
- walk.png        where feet may go (white)
- night.json      what lights up at night

The first two come from the frames in herencia-content docs/art-rnd/runs/road-south-*-stage2/, the next three from the
Blender scene (docs/art-rnd/rig/area_layers.py and cut_objects.py).

    python tools/art/build_road_south.py
"""
from __future__ import annotations

import json
import re

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import night_kit
from build_coffee_edge import LAMP
from build_hillside_lower import FREE, LOCKED, PLAN, half, snap, write_plan
from build_riverside_west import ROOT, _dump, _hex, _lab, rects
from build_school_court import LAMP_GLASS

SRC = ROOT / "art/painted/road_south"
REL = "assets/painted/road_south"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/road_south.json"
W, H = 1344, 832
SECTION = "vgb.section.road_south"
SCREEN = "vgb.screen.road_south_01"
PALETTE = "vgb.palette.road_south"

LAMPS = {"lamp_junction": ((484, 322), False), "lamp_lane": ((1012, 350), True), "lamp_mouth": ((606, 598), False)}
# The pasture's side walls run up to the top edge, and wire fences: nobody crosses them.
SHUT = [(694, 0, 714, 142), (1316, 0, 1344, 142), (998, 556, 1344, 568), (864, 328, 992, 338), (1100, 208, 1106, 344)]
# Only leaf shade lies here, and it would close off the east half of the lime plot.
OPEN = [(1194, 508, 1228, 528)]
SPAWNS = [
    {"id": "start", "at": [346, 130], "facing": "down"},
    {"id": "from_arrival", "at": [346, 24], "facing": "down"},
    {"id": "from_pasture", "at": [1041, 24], "facing": "down"},
    {"id": "from_fields", "at": [16, 56], "facing": "right"},
]


# Small things in colours of their own: the blue, dark gold and red cloth, the two lights of the house wall, the oranges.
KEEP = [(34, 112, 123), (46, 94, 156), (63, 135, 164), (182, 137, 46), (164, 43, 27), (231, 165, 114), (233, 184, 136),
        (230, 134, 19), (229, 167, 45)]


def palette(plan: dict, art: np.ndarray) -> tuple[np.ndarray, list]:
    """The village's locked colours plus FREE of the painting's own 80. One of the painting's colours is let go at a time,
    each time the one whose pixels move least, so what stays is exact (fit_palette would average them)."""
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    ramps = [dict(r) for r in village["ramps"] if r["group"] in LOCKED]
    locked = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in ramps for c in r["colors"]])
    col, count = np.unique(art.reshape(-1, 3), axis=0, return_counts=True)
    lab, n = _lab(col.astype(int)), len(locked)
    far = ((lab[:, None] - np.vstack([_lab(locked), lab])[None]) ** 2).sum(2)
    stay = [k for k in range(len(col)) if tuple(int(v) for v in col[k]) in KEEP]
    live = [k for k in range(len(col)) if k not in stay]
    while len(live) + len(stay) > FREE:
        cost = [(count * far[:, [*range(n), *(n + j for j in stay + live if j != k)]].min(1)).sum() for k in live]
        live.pop(int(np.argmin(cost)))
    free = col[sorted(stay + live)].astype(int)
    lab = _lab(free)
    by = list(np.lexsort((lab[:, 0], np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360)))
    ramps += [{"group": "accent", "colors": [_hex(free[j]) for j in by[i:i + 12]]} for i in range(0, len(by), 12)]
    return np.vstack([locked, free]), ramps


def stood(im: np.ndarray, foot: tuple[int, int]) -> tuple[np.ndarray, int, int]:
    """A picture on the section canvas, the middle of its lowest rows at `foot`; and how far it moved."""
    ys, xs = np.nonzero(im[..., 3])
    low = xs[ys >= ys.max() - 1]
    dx, dy = foot[0] - int(round((low.min() + low.max()) / 2)), foot[1] - int(ys.max())
    a = np.zeros((H, W, 4), np.uint8)
    a[ys + dy, xs + dx] = im[ys, xs]
    return a, dx, dy


def layers(pieces: list, lamps: list, walk_on: np.ndarray) -> list:
    """The objects as few screen-sized pictures as possible (each costs 4.5 MB of video memory and a full draw).

    An object may take another base line as long as nobody can tell: for everyone with feet on walkable ground whose
    body (28 x 56) touches the object, and for every lamp that touches it, who stands in front must stay the same, give
    or take 2 rows. That leaves each object a span of base lines; objects whose spans share a line share a picture. The objects never overlap
    each other (one number per pixel). What nobody can stand behind needs no layer: it goes into the ground picture."""
    spans = []
    for name, a, base in pieces:
        m = a[..., 3] > 0
        ys, xs = np.nonzero(m)
        near = np.zeros_like(m)                        # feet whose picture touches the object
        y0, y1, x0, x1 = ys.min(), min(H, ys.max() + 57), max(0, xs.min() - 14), min(W, xs.max() + 15)
        t = ndimage.maximum_filter(m, size=(57, 29), origin=(28, 0), mode="constant")
        near[y0:y1, x0:x1] = t[y0:y1, x0:x1]
        rows = list(np.nonzero((near & walk_on).any(1))[0])
        for _, lamp, foot in lamps:
            if (m & (lamp[..., 3] > 0)).any():
                rows.append(foot)
        behind, front = [y for y in rows if y < base], [y for y in rows if y >= base]
        if behind:
            spans.append((max(behind) - 1, min(front, default=H) + 2, a))
    out = []
    spans.sort(key=lambda s: s[1])
    while spans:                                       # the earliest end, and everything that can share it
        line = spans[0][1]
        pic = np.zeros((H, W, 4), np.uint8)
        for lo, _, a in spans:
            if lo <= line:
                pic[a[..., 3] > 0] = a[a[..., 3] > 0]
        out.append((f"layer_{len(out) + 1:02d}", pic, int(line)))
        spans = [s for s in spans if s[0] > line]
    return out


def main() -> None:
    art = np.asarray(Image.open(SRC / "painting.png").convert("RGB"))
    empty = np.asarray(Image.open(SRC / "empty.png").convert("RGB"))
    index = np.asarray(Image.open(SRC / "objects.png"))
    objects = json.loads((SRC / "objects.json").read_text(encoding="utf-8"))
    walk_im = Image.open(SRC / "walk.png").convert("L")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = palette(plan, art)
    alpha = np.full((H, W, 1), 255, np.uint8)
    art = snap(np.dstack([art, alpha]), pal)[..., :3]
    ground = np.dstack([art, alpha])
    under = index > 0
    ground[under] = snap(np.dstack([empty, alpha]), pal)[under]

    pieces = []
    for name, o in objects.items():
        a = np.zeros((H, W, 4), np.uint8)
        m = index == o["id"]
        a[m, :3], a[m, 3] = art[m], 255
        pieces.append((re.sub(r"[^a-z0-9]+", "_", name), a, o["base"]))
    lights, lamps = [], []
    lamp = snap(half(LAMP), pal)
    d = ImageDraw.Draw(walk_im)
    for name, (foot, mirrored) in LAMPS.items():
        a, dx, dy = stood(lamp[:, ::-1] if mirrored else lamp, foot)
        lamps.append((name, a, foot[1]))
        x0, y0, x1, y1 = LAMP_GLASS
        if mirrored:
            x0, x1 = lamp.shape[1] - x1, lamp.shape[1] - x0
        lights.append({"id": name, "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True})
        d.rectangle((foot[0] - 5, foot[1] - 5, foot[0] + 5, foot[1] + 2), fill=0)
    for x0, y0, x1, y1 in OPEN:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)
    for x0, y0, x1, y1 in SHUT:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=0)
    walk_on = np.asarray(walk_im) > 127
    count = len(pieces)
    pieces = layers(pieces, lamps, walk_on)
    layered = np.any([a[..., 3] > 0 for _, a, _ in pieces], axis=0)
    ground[under & ~layered, :3] = art[under & ~layered]
    shown = ground[..., :3].copy()
    for _, a, _ in pieces:
        shown[a[..., 3] > 0] = a[a[..., 3] > 0][:, :3]
    assert (shown == art).all(), "the layers over the ground must give the finished art back"
    pieces += lamps

    f, g = (int(v) for v in np.nonzero(walk_on[:120, 2])[0][[0, -1]])
    exits = [
        {"id": "to_arrival", "rect": {"x": 290, "y": 0, "w": 404, "h": 6}, "to": "vgb.screen.arrival_03",
         "spawn": "from_road_south"},
        {"id": "to_pasture", "rect": {"x": 714, "y": 0, "w": 602, "h": 6}, "to": "vgb.screen.arrival_04",
         "spawn": "from_road_south"},
        {"id": "to_fields", "rect": {"x": 0, "y": f, "w": 6, "h": g - f + 1}, "to": "vgb.screen.maize_fields_01",
         "spawn": "from_road_south"},
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    for p in OUT.glob("*.png"):
        p.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    for n, a, _ in pieces:
        Image.fromarray(a).save(OUT / f"{n}.png")
    cutouts = sorted(({"image": f"{REL}/{n}.png", "base_y": base} for n, _, base in pieces),
                     key=lambda q: (q["base_y"], q["image"]))
    walk = rects(walk_on)
    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H], "image": f"{REL}/ground.png",
        "cutouts": cutouts, "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk],
        "spawns": SPAWNS, "exits": exits, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "road_south", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps,
               ["vgb.section.arrival", "vgb.section.maize_fields"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "objects", count, "in cutouts", len(cutouts), "walk rects", len(walk),
          "exits", [x["rect"] for x in exits])


if __name__ == "__main__":
    main()
