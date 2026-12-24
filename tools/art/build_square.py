"""Builds the painted village square (vgb.section.square) from its one section canvas.

    python tools/art/build_square.py

The square is painted as ONE canvas (docs/ART_STANDARDS.md section 2): art/painted/square/ holds
the section layers in section pixels (2000 x 1088):

- ground.png      the ground painting (materials laid by script, facades, roofs; the church stair and wall at the top
                  are the church terrace's own pixels, laid by square_church_stair.py)
- overhead.png    wires and papel picado strings drawn over people
- night.json      what lights up at night (night_kit.py draws the glow and places the lights)
- walk.png        where feet may go (white), on a 4 px grid so every screen cuts it the same way
- cutouts/*.png   masks of painted things people walk behind (poles, posts, a roof edge)
- props.json      the placed prop library pieces with owner, purpose and anchor

This script cuts the nine 688 x 384 screens (step 656 x 352, 32 px shared strips), turns the walk
mask into rectangles per screen, turns prop footprints into solids, places lights at the lamps and
writes content/village_greybox/painted/square.json plus the section's screens and joins in
content/village_greybox/world_plan/main_village.json. Because every screen is a crop of the same
canvas, seams are pixel identical and walk outlines agree along every join by construction.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "art" / "painted" / "square"
PACK = REPO / "content" / "village_greybox"
OUT = PACK / "assets" / "painted" / "square"
SECTION = "vgb.section.square"
SIZE = (688, 384)
STEP = (656, 352)
COLS, ROWS = 3, 3
OVERLAP = 32

# Painted things people walk behind: mask file -> (base row in section y, index of the screen that holds it).
CUTOUTS = {
    "front_pole": (383, 0), "front_pole_w": (248, 0), "front_lamp": (231, 0), "front_planter_pink": (267, 0),
    "front_roof": (272, 0), "front_posts": (235, 1), "front_planters": (227, 1), "front_rod": (384, 1),
}

# What a prop blocks: (width, depth) of its footprint above its base, by image name prefix.
# A width of None means the art's own width less 6 px.
FOOT = [
    ("kiosk", (176, 70)), ("laurel", (26, 12)), ("jacaranda", (26, 12)), ("lamp", (10, 6)),
    ("planter", (40, 14)), ("bench", (52, 12)), ("food_cart", (56, 16)), ("front_", (None, 24)),
    ("side2_", (None, 40)), ("cafe", (50, 16)), ("fuente", (80, 30)), ("paletas", (38, 12)),
    ("news", (50, 14)), ("shine", (30, 10)), ("car", (106, 22)), ("globos", (20, 8)),
    ("tamales", (50, 6)), ("flowers", (None, 4)), ("", (None, 8)),
]

# Screen ids by grid cell (column, row); square_01/02 keep the ids of the first two paintings.
ORDER = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2)]

# Screen keys the build makes from the canvas; any other key in square.json that EXTRA does not set is kept.
GENERATED = {"id", "section", "origin", "size", "image", "overhead", "night_glow", "cutouts", "ground", "solids",
             "lights"}

LAMP_GLASS = -118   # the light of a lamp prop, above its base (its glass is painted lit)

# Hand-placed data of the first two screens (screen-local), kept through rebuilds. Their solids
# are painted pots, posts and pole bases; prop footprints are added after them.
EXTRA = {
    "vgb.screen.square_01": {
        "solids": [[270, 190, 24, 18], [0, 176, 64, 36], [134, 176, 52, 37], [370, 190, 34, 14], [406, 196, 56, 28],
                   [640, 196, 30, 16], [270, 378, 14, 10], [106, 240, 12, 12], [674, 200, 14, 12]],
        "spawns": [{"id": "start", "at": [330, 222]}],
        "spots": [{"id": "shopkeeper", "at": [282, 204], "solid": True}, {"id": "smith", "at": [446, 318]}],
        "signs": [
            {"id": "sign_test_shop", "rect": {"x": 226, "y": 48, "w": 140, "h": 19},
             "text": "vgb.str.sign_test_shop", "ink": "#7a1e22", "surface": ["#ddcdb7"], "scale": 2,
             "case": "upper", "read_at": [316, 222], "tags": ["test_only"]},
            {"id": "sign_test_band", "rect": {"x": 84, "y": 301, "w": 79, "h": 10},
             "text": "vgb.str.sign_test_band", "ink": "#5e2a22", "surface": ["#e5dccb", "#ddcdb7", "#f1e6d2"],
             "tags": ["test_only"]},
        ],
    },
    "vgb.screen.square_02": {
        "solids": [[0, 232, 46, 30]],
    },
    # the west lane leads up into the hillside homes (tools/art/build_hillside_upper.py)
    "vgb.screen.square_04": {
        "spawns": [{"id": "from_hillside", "at": [20, 346], "facing": "right"}],
        "exits": [{"id": "to_hillside", "rect": {"x": 0, "y": 316, "w": 6, "h": 64},
                   "to": "vgb.screen.hillside_upper_01", "spawn": "from_square"}],
    },
    # the main street mouth leads down the main street (tools/art/build_main_street.py)
    "vgb.screen.square_08": {
        "spawns": [{"id": "from_main_street", "at": [348, 358], "facing": "up"}],
        "exits": [{"id": "to_main_street", "rect": {"x": 300, "y": 378, "w": 96, "h": 6},
                   "to": "vgb.screen.main_street_01", "spawn": "from_square"}],
    },
    # the east street goes on to the coffee edge (tools/art/build_coffee_edge.py)
    "vgb.screen.square_09": {
        "spawns": [{"id": "from_coffee", "at": [662, 122], "facing": "left"}],
        "exits": [{"id": "to_coffee", "rect": {"x": 682, "y": 36, "w": 6, "h": 148},
                   "to": "vgb.screen.coffee_edge_01", "spawn": "from_square"}],
    },
}


def screen_id(i: int) -> str:
    return f"vgb.screen.square_{i + 1:02d}"


def rects(m: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Exact cover of a mask by rectangles (x0, y0, x1, y1, ends exclusive): row runs merged downwards."""
    h = m.shape[0]
    out, open_ = [], {}
    for y in range(h + 1):
        runs = set()
        if y < h:
            d = np.diff(np.concatenate([[0], m[y].astype(np.int8), [0]]))
            runs = set(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))
        nxt = {}
        for k, y0 in open_.items():
            if k in runs:
                nxt[k] = y0
            else:
                out.append((k[0], y0, k[1], y))
        for k in runs:
            nxt.setdefault(k, y)
        open_ = nxt
    return sorted(out, key=lambda r: (r[1], r[0]))


def art_box(path: Path) -> tuple[int, int]:
    box = Image.open(path).getchannel("A").getbbox()
    return box[2] - box[0], box[3] - box[1]


def footprint(prop: dict) -> tuple[int, int, int, int]:
    name = Path(prop["image"]).stem
    aw, _ = art_box(PACK / prop["image"])
    for prefix, (w, d) in FOOT:
        if name.startswith(prefix):
            w = aw - 6 if w is None else w
            x, y = prop["at"]
            return x - w // 2, y - d, x - w // 2 + w, y
    raise AssertionError(name)


def clip(r, ox, oy):
    x0, y0, x1, y1 = r
    x0, y0, x1, y1 = max(x0 - ox, 0), max(y0 - oy, 0), min(x1 - ox, SIZE[0]), min(y1 - oy, SIZE[1])
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None


def lamp_sources(props: list) -> list:
    """The street lamps placed as props, as light sources (night_kit)."""
    return [{"id": p["id"], "kind": "post", "at": [p["at"][0], p["at"][1] + LAMP_GLASS]}
            for p in props if Path(p["image"]).stem == "lamp"]


def main() -> None:
    ground = Image.open(SRC / "ground.png").convert("RGB")
    overhead = Image.open(SRC / "overhead.png").convert("RGBA")
    walk = np.asarray(Image.open(SRC / "walk.png").convert("L")) > 127
    props = json.loads((SRC / "props.json").read_text(encoding="utf-8"))
    assert ground.size == (STEP[0] * (COLS - 1) + SIZE[0], STEP[1] * (ROWS - 1) + SIZE[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()

    shipped = PACK / "painted" / "square.json"
    kept = {sc["id"]: sc for sc in json.loads(shipped.read_text(encoding="utf-8"))["screens"]} \
        if shipped.exists() else {}
    feet = [footprint(p) for p in props]
    cut_masks = {k: np.asarray(Image.open(SRC / "cutouts" / f"{k}.png").convert("L")) > 127 for k in CUTOUTS}
    g_rgba = np.asarray(ground.convert("RGBA"))

    screens = []
    for i, (c, r) in enumerate(ORDER):
        ox, oy = c * STEP[0], r * STEP[1]
        box = (ox, oy, ox + SIZE[0], oy + SIZE[1])
        sid = screen_id(i)
        n = f"{i + 1:02d}"
        ground.crop(box).convert("RGBA").save(OUT / f"screen_{n}.png")
        overhead.crop(box).save(OUT / f"overhead_{n}.png")
        sc = {
            "id": sid, "section": SECTION, "origin": [ox, oy], "size": list(SIZE),
            "image": f"assets/painted/square/screen_{n}.png",
            "overhead": f"assets/painted/square/overhead_{n}.png",
        }
        cutouts = []
        for k, (base, owner) in CUTOUTS.items():
            if owner != i:
                continue
            m = cut_masks[k]
            local = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
            sub = m[oy:oy + SIZE[1], ox:ox + SIZE[0]]
            local[sub] = g_rgba[oy:oy + SIZE[1], ox:ox + SIZE[0]][sub]
            Image.fromarray(local).save(OUT / f"{k}.png")
            cutouts.append({"image": f"assets/painted/square/{k}.png", "base_y": base - oy})
        if cutouts:
            sc["cutouts"] = cutouts
        sc["ground"] = [[[x0, y0], [x1 - 1, y0], [x1 - 1, y1 - 1], [x0, y1 - 1]]
                        for x0, y0, x1, y1 in rects(walk[oy:oy + SIZE[1], ox:ox + SIZE[0]])]
        extra = dict(EXTRA.get(sid, {}))
        solids = [{"x": x, "y": y, "w": w, "h": h} for x, y, w, h in extra.pop("solids", [])]
        for f in feet:
            cr = clip(f, ox, oy)
            if cr is not None:
                solids.append({"x": cr[0], "y": cr[1], "w": cr[2] - cr[0], "h": cr[3] - cr[1]})
        if solids:
            sc["solids"] = solids
        sc.update(extra)
        # hand-authored data added straight to square.json (doors, exits, spawns, signs) is kept:
        # a key that neither the canvas nor EXTRA makes comes back from the shipped file
        for key, value in kept.get(sid, {}).items():
            if key not in GENERATED and key not in sc:
                sc[key] = value
        screens.append(sc)

    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": screens, "props": props}
    import night_kit  # lit windows, lamps and shop fronts (art/painted/square/night.json)
    night_kit.light_doc(doc, "square", lamp_sources(props))
    (PACK / "painted" / "square.json").write_text(_dump(doc), encoding="utf-8")

    plan_path = PACK / "world_plan" / "main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    for sec in plan["sections"]:
        if sec["id"] == SECTION:
            sec["screens"] = [{"id": s["id"], "origin": s["origin"]} for s in screens]
            sec["palette"] = "vgb.palette.arrival"  # village colours plus the church terrace's stone (square_church_stair.py)
    by_cell = {cell: screens[i] for i, cell in enumerate(ORDER)}
    joins = [j for j in plan.get("joins", []) if not j["id"].startswith("vgb.join.square_")]
    for (c, r), a in sorted(by_cell.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        for edge, (dc, dr) in (("east", (1, 0)), ("south", (0, 1))):
            b = by_cell.get((c + dc, r + dr))
            if b is None:
                continue
            spans = _spans(_edge(walk, a, edge))
            joins.append({"id": f"vgb.join.{a['id'].split('.')[-1]}_{b['id'].split('.')[-1][-2:]}",
                          "a": a["id"], "b": b["id"], "edge": edge, "overlap": OVERLAP, "first": "a",
                          "walk": spans})
    plan["joins"] = sorted(joins, key=lambda j: j["id"])  # id order, so every builder writes the same file
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print(f"{len(screens)} screens, {sum(len(s['ground']) for s in screens)} walk rects, "
          f"{sum(len(s.get('solids', [])) for s in screens)} solids, {len(props)} props, {len(joins)} joins")


def _edge(walk, a, edge):
    """The walk profile along a's shared edge, measured the way the validator does (the strip's middle)."""
    ax, ay = a["origin"]
    if edge == "east":
        return walk[ay:ay + SIZE[1], ax + SIZE[0] - OVERLAP // 2]
    return walk[ay + SIZE[1] - OVERLAP // 2, ax:ax + SIZE[0]]


def _spans(prof):
    d = np.diff(np.concatenate([[0], prof.astype(np.int8), [0]]))
    return [[int(s), int(e)] for s, e in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]


def _dump(doc) -> str:
    """One item per line for short lists of numbers, so diffs stay readable."""
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    return re.sub(r"\[\s+(-?\d+(?:\.\d+)?),\s+(-?\d+(?:\.\d+)?)\s+\]", r"[\1, \2]", text) + "\n"


if __name__ == "__main__":
    main()
