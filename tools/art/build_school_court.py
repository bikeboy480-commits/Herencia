"""School and basketball court: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/school_blender.py, layout approved by Matt 2026-12-22). It sits
straight east of main street: both side streets and the river walk carry on into it and fade from paving to dirt. The
log steps at the top go on to the coffee edge. On the right the lane, the lawn and the river path go on to the orchards:
their painting brings the two trails and the half of the big river tree that stands on this side (school_strip).

Source (art/painted/school_court/chat_v1/): full canvas 2624x1600 layers with hard alpha; stack-order.txt gives the
draw order and rebuilds composition-2x.png pixel for pixel. Conversion, palette and layer rules are the hillside's
(build_hillside_lower.py): what nobody can walk behind is painted into the ground, the rest are cut-outs.

The school and the court stand at a slant, so the base of a long fence is not one row. Those are cut into pieces short
enough that everybody inside a piece stands above its base row and everybody outside stands below it (SPLIT).

The light poles are assets of their own (chat_v1/lights/), unlit, placed here: FLOODS and LAMPS.

    python tools/art/build_school_court.py
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw

import night_kit
from greens import greener
from build_hillside_lower import PLAN, half, over, section_palette, snap, write_plan
from build_orchards import JOIN, STRIP, school_strip
from build_riverside_west import ROOT, _dump, rects

SRC = ROOT / "art/painted/school_court/chat_v1"
REL = "assets/painted/school_court"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/school_court.json"
W, H = 1312, 800
SECTION = "vgb.section.school_court"
SCREEN = "vgb.screen.school_court_01"
PALETTE = "vgb.palette.school_court"

# Cut-outs: layer -> base row (1x). Everything else is painted into the ground.
CUTOUTS = {
    "house-blue": 397, "house-teal": 603, "house-tin": 379, "flagpole": 226, "laundry": 614, "laundry-sink": 610,
    "school-gate": 254, "snack-stand": 295, "stand-planter": 289, "trunk-1": 373, "trunk-2": 611, "trunk-12": 289,
    "trunk-3": 656,
    "cactus": 403, "blue-pots": 398, "teal-pot": 610, "tin-pot": 386, "court-fence-east-lower": 601,
}
# Slanted pieces, cut in parts: layer -> (part, x0, y0, x1, y1, base row).
SPLIT = {
    "school-fence-front": [("west", 0, 0, 680, H, 261), ("middle", 680, 0, 880, H, 280), ("east", 880, 0, W, H, 300)],
    "school-fence-east": [("front", 0, 0, 1090, H, 302), ("back", 1090, 0, W, H, 230)],
    "court-fence-west-lower": [("near", 0, 0, 352, H, 526), ("far", 352, 0, W, H, 494)],
    "court-fence-east-upper": [("near", 0, 0, 970, H, 512), ("far", 970, 0, W, H, 480)],
    "hoop-goal-west": [("goal", 0, 418, W, H, 485), ("pole", 0, 0, 430, 418, 484), ("hoop", 430, 0, W, 418, 462)],
    "hoop-goal-east": [("hoop", 0, 0, 912, 450, 508), ("goal", 0, 450, W, H, 532), ("pole", 912, 0, W, 450, 531)],
}
JOINED = {"flag": "flagpole"}                           # hangs on another cut-out
# Tree crowns next to the paths go with their trunks: box in the overhead layer -> cut-out.
OVERHEAD_OF = {(265, 224, 405, 345): "trunk-1", (244, 474, 372, 572): "trunk-2", (170, 196, 260, 290): "trunk-12",
               (1206, 390, 1312, 480): "trunk-5", (1096, 500, 1226, 616): "trunk-3",
               (1226, 480, 1312, 616): "trunk-4"}
LAWN_PATCH = (1204, 396, 108, 96)
REPLACED = ("trunk-4", "trunk-5")                       # old trees where the orchards' river tree stands now

# Light poles: foot (section px), picture, mirrored.
FLOODS = {"flood_back_west": ((386, 384), "floodlight-front"), "flood_back_east": ((1002, 430), "floodlight-front"),
          "flood_front_west": ((336, 560), "floodlight-back"), "flood_front_east": ((968, 606), "floodlight-back")}
FLOOD_GLASS = (14, 14, 34, 24)                          # on the 48x205 picture
FLOOD_AIM = {"flood_back_west": (540, 460), "flood_back_east": (820, 480), "flood_front_west": (560, 510),
             "flood_front_east": (780, 530)}
LAMPS = {"lamp_school": ((330, 198), False), "lamp_benches": ((506, 318), False), "lamp_street": ((203, 507), True),
         "lamp_bend": ((1095, 588), False), "lamp_corner": ((1120, 332), False)}
LAMP_GLASS = (11, 17, 21, 19)                           # on the 44x115 picture

# Walk, 1x, traced by hand on the painting.
WALK = [
    [(0, 180), (262, 183), (318, 203), (348, 220), (352, 247), (400, 256), (482, 268), (656, 293), (787, 307), (1050, 327),
     (1080, 327), (1090, 300), (1104, 272), (1121, 242), (1141, 212), (1150, 192), (1186, 192), (1180, 215), (1166, 245),
     (1146, 275), (1126, 304), (1112, 326), (1100, 340), (1142, 346), (1143, 389), (1196, 389), (1180, 399), (1130, 397),
     (1090, 384), (1078, 382), (1086, 420), (1066, 462), (1037, 505), (1036, 530), (1052, 550), (1084, 590), (1109, 632),
     (1092, 649), (960, 655), (310, 651), (232, 660), (150, 672), (0, 676), (0, 606), (92, 606), (92, 617), (222, 617),
     (222, 560), (212, 500), (192, 494), (192, 446), (0, 446), (0, 405), (240, 401), (243, 360), (243, 320), (236, 300),
     (232, 264), (202, 262), (0, 262)],                                                    # streets, loop, river path
    [(431, 262), (431, 240), (396, 236), (366, 214), (368, 190), (430, 187), (472, 197), (506, 195), (514, 199), (553, 199),
     (562, 190), (606, 186), (608, 195), (628, 195), (634, 181), (700, 173), (748, 168), (792, 150), (798, 189), (812, 191),
     (880, 207), (918, 224), (940, 227), (1004, 239), (1020, 243), (1036, 240), (1066, 226), (1062, 284), (960, 277),
     (800, 263), (660, 249), (490, 236), (456, 238), (456, 270), (431, 266)],                                  # yard
    [(444, 407), (668, 424), (680, 425), (722, 429), (736, 432), (893, 444), (897, 480), (897, 536), (926, 537), (945, 526),
     (962, 513), (1004, 505), (1012, 532), (962, 534), (948, 545), (934, 562), (918, 574), (700, 558), (556, 547), (553, 554),
     (508, 552), (505, 541), (358, 528), (372, 490), (362, 488), (290, 494), (290, 454), (384, 455), (396, 457),
     (397, 488), (428, 488), (443, 457), (443, 418)],                                                              # court
]
# Inside the outlines but not walkable: the bank with the benches, the banks round the court.
CLOSED = [
    [(284, 297), (420, 301), (460, 318), (682, 334), (742, 338), (951, 357), (1022, 367), (1040, 407), (1034, 446),
     (988, 494), (1004, 505), (1012, 532), (1024, 575), (1054, 618), (1040, 632), (722, 629), (558, 609), (499, 607),
     (289, 617), (262, 604), (269, 505), (296, 496), (290, 455), (276, 440), (278, 350)],
]
FLIGHTS = {
    "coffee_steps": [[1152, 54], [1188, 54], [1188, 196], [1152, 196]],
    "court_steps": [[692, 338], [742, 340], [722, 426], [672, 421]],
    "river_steps": [[508, 552], [553, 554], [548, 608], [498, 606]],
}
TRAIL = [(1150, 44), (1192, 44), (1190, 56), (1152, 56)]                                   # above the log steps
RIVER_TREE = 736                                        # base row of the orchards' big tree
# Lawn and trails between the loop path and the orchards (the open lot: keep it empty).
LOT = [(1070, 392), (1190, 389), (1312, 381), (1312, 616), (1200, 628), (1104, 646), (1076, 590), (1044, 540), (1042, 505),
       (1050, 480), (1072, 430)]
STANDS = [(746, 202, 798, 227), (541, 262, 607, 297), (607, 262, 635, 291), (194, 380, 226, 399), (0, 390, 38, 404), (1152, 640, 1168, 659)]
SPAWNS = [
    {"id": "start", "at": [420, 290], "facing": "up"},
    {"id": "from_main_street", "at": [18, 226], "facing": "right"},
    {"id": "from_main_street_low", "at": [18, 428], "facing": "right"},
    {"id": "from_river_walk", "at": [18, 644], "facing": "right"},
    {"id": "from_coffee", "at": [1170, 72], "facing": "down"},
    {"id": "from_orchards_lane", "at": [1294, 402], "facing": "left"},
    {"id": "from_orchards_lot_top", "at": [1294, 455], "facing": "left"},
    {"id": "from_orchards_lot_low", "at": [1294, 545], "facing": "left"},
    {"id": "from_orchards_river", "at": [1294, 603], "facing": "left"},
]
EXITS = [
    {"id": "to_main_street", "rect": {"x": 0, "y": 180, "w": 6, "h": 82}, "to": "vgb.screen.main_street_01",
     "spawn": "from_school"},
    {"id": "to_main_street_low", "rect": {"x": 0, "y": 405, "w": 6, "h": 41}, "to": "vgb.screen.main_street_02",
     "spawn": "from_school_low"},
    {"id": "to_river_walk", "rect": {"x": 0, "y": 606, "w": 6, "h": 70}, "to": "vgb.screen.main_street_03",
     "spawn": "from_school"},
    {"id": "to_coffee", "rect": {"x": 1150, "y": 44, "w": 42, "h": 6}, "to": "vgb.screen.coffee_edge_01",
     "spawn": "from_school"},
] + [{"id": f"to_orchards_{n}", "rect": {"x": W - 6, "y": y0, "w": 6, "h": y1 - y0}, "to": "vgb.screen.orchards_01",
      "spawn": f"from_school_{n}"} for n, y0, y1 in JOIN]


# Greener greens (greens.py): crowns that turn olive instead, and yellow things among the leaves that stay.
GREENS = {"olive": [(248, 480, 360, 578), (1212, 393, 1312, 487), (1192, -20, 1320, 92)]}

def box(x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    return m


def walk_mask() -> np.ndarray:
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    streets, yard, court = WALK
    flights = [[tuple(p) for p in f] for f in FLIGHTS.values()]
    for polys, value in (([streets], 255), (CLOSED, 0), ([yard, court, TRAIL, LOT, *flights], 255)):
        for poly in polys:
            d.polygon(poly, fill=value)
    poles = [(x - 5, y - 5, x + 6, y + 3) for (x, y), _ in [*FLOODS.values(), *LAMPS.values()]]
    for x0, y0, x1, y1 in STANDS + poles:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=0)
    return np.asarray(im) > 0


def stand(im: np.ndarray, foot: tuple[int, int]) -> tuple[np.ndarray, int, int]:
    """A picture on its own small canvas, stood on the section with the middle of its foot at `foot`."""
    ys, xs = np.nonzero(im[..., 3])
    bottom = xs[ys >= ys.max() - 1]
    dx, dy = foot[0] - int(round((bottom.min() + bottom.max()) / 2)), foot[1] - int(ys.max())
    a = np.zeros((H, W, 4), np.uint8)
    seen = ys + dy >= 0
    a[ys[seen] + dy, xs[seen] + dx] = im[ys[seen], xs[seen]]
    return a, dx, dy


def relay_lawn(ground: np.ndarray) -> None:
    """The ground under the old tree by the lane was only a blurred fill: lawn from beside it, mirrored, with a rough edge."""
    x0, y0, w, h = LAWN_PATCH
    yy, xx = np.mgrid[0:h, 0:w]
    rough = np.random.default_rng(5).normal(0, 0.05, (h, w))
    inside = ((xx - 62) / 64) ** 2 + ((yy - h / 2) / (h / 2)) ** 2 + rough < 0.97
    lawn = ground[y0:y0 + h, x0 - w:x0][:, ::-1].copy()
    ground[y0:y0 + h, x0:x0 + w][inside] = lawn[inside]


# The bank at the main street end was painted in other stone with a blue river under it, cut off in a straight line
# (Matt's flag 226). It is laid again from the bank further east, BANK_FROM px along, below the kerb, which stays.
BANK_FROM = 573
BANK_KERB = [(0, 692), (67, 689), (123, 684), (157, 680), (180, 678)]       # first row under the kerb
BANK_JOIN = (146, 178)                                  # the join wanders between these columns, along the dark gaps


def relay_bank(ground: np.ndarray) -> None:
    x0, x1 = BANK_JOIN
    top = 678
    old, new = ground[top:, :x1].copy(), ground[top:, BANK_FROM:BANK_FROM + x1].copy()
    a, b = (p[:, x0:x1, :3].astype(float) for p in (old, new))
    cost = np.abs(a - b).sum(-1) + 0.6 * (a + b).sum(-1) / 2     # cut where both are alike, or dark
    for y in range(1, len(cost)):
        before = np.pad(cost[y - 1], 1, constant_values=np.inf)
        cost[y] += np.minimum(np.minimum(before[:-2], before[1:-1]), before[2:])
    cut = int(cost[-1].argmin())
    for y in range(len(cost) - 1, -1, -1):
        if y < len(cost) - 1:
            lo = max(0, cut - 1)
            cut = lo + int(cost[y, lo:cut + 2].argmin())
        old[y, :x0 + cut] = new[y, :x0 + cut]
    xs, ys = zip(*BANK_KERB)
    kerb = np.interp(np.arange(x1), xs, ys).round().astype(int)
    below = np.arange(top, H)[:, None] >= kerb
    ground[top:, :x1][below] = old[below]


def main() -> None:
    order = [l.strip()[:-4] for l in (SRC / "stack-order.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    layers = {n: half(SRC / "layers" / f"{n}.png") for n in order}
    comp = np.zeros((H, W, 4), np.uint8)
    for a in layers.values():
        over(comp, a)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = section_palette(plan, comp, greener(comp, **GREENS))

    ground = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, np.ndarray] = {}
    overhead = None
    for n, a in layers.items():
        a = snap(greener(a, **GREENS), pal)
        if n in CUTOUTS or n in SPLIT or n in REPLACED:
            cut[n] = a
            continue
        if n in JOINED:
            over(cut[JOINED[n]], a)
            continue
        if n == "overhead":
            for b, owner in OVERHEAD_OF.items():
                over(cut[owner], a, box(*b))
                a[box(*b)] = 0
            overhead = a
            continue
        for c in cut.values():                          # over a cut-out it goes onto the cut-out
            over(c, a, c[..., 3] > 0)
        over(ground, a)
    assert ground[..., 3].min() == 255, "ground has holes"

    for n in REPLACED:
        del cut[n]
    relay_lawn(ground)
    relay_bank(ground)
    trails, tree = (np.pad(greener(a), ((0, 0), (W - STRIP, 0), (0, 0))) for a in school_strip())
    over(ground, snap(trails, pal))

    pieces = [("orchards_river_tree", snap(tree, pal), RIVER_TREE)]
    for n, a in cut.items():
        name = n.replace("-", "_")
        if n in CUTOUTS:
            pieces.append((name, a, CUTOUTS[n]))
            continue
        for part, x0, y0, x1, y1, base in SPLIT[n]:
            p = a.copy()
            p[~box(x0, y0, x1, y1)] = 0
            pieces.append((f"{name}_{part}", p, base))

    lights = []
    for name, (foot, picture) in FLOODS.items():
        a, dx, dy = stand(snap(half(SRC / "lights" / f"{picture}.png"), pal), foot)
        pieces.append((name, a, foot[1]))
        source = {"id": name, "kind": "flood", "aim": list(FLOOD_AIM[name])}
        if picture == "floodlight-front":               # seen from behind there is no glass to light
            x0, y0, x1, y1 = FLOOD_GLASS
            source |= {"rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True}
        lights.append(source)
    lamp = snap(half(SRC / "lights/street-lamp.png"), pal)
    for name, (foot, mirrored) in LAMPS.items():
        a, dx, dy = stand(lamp[:, ::-1] if mirrored else lamp, foot)
        pieces.append((name, a, foot[1]))
        x0, y0, x1, y1 = LAMP_GLASS
        if mirrored:
            x0, x1 = lamp.shape[1] - x1, lamp.shape[1] - x0
        lights.append({"id": name, "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True})

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    Image.fromarray(overhead).save(OUT / "overhead.png")
    for n, a, _ in pieces:
        Image.fromarray(a).save(OUT / f"{n}.png")
    cutouts = sorted(({"image": f"{REL}/{n}.png", "base_y": base} for n, _, base in pieces),
                     key=lambda c: (c["base_y"], c["image"]))
    walk = rects(walk_mask())
    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png", "overhead": f"{REL}/overhead.png", "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk],
        "stairs": [{"id": k, "area": v} for k, v in FLIGHTS.items()],
        "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "school_court", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps, ["vgb.section.main_street", "vgb.section.coffee_edge",
                                                                   "vgb.section.orchards"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk))


if __name__ == "__main__":
    main()
