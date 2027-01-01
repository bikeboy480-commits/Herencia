"""Church terrace v8: ChatGPT's expanded terrace painting (one scene over Claude's Blender v8 model) as a painted section.

Matt 2026-12-21: the old terrace "put everything in a box". The Blender v8 model (tools/art/terrace_v8_blender.py)
laid out the whole hillside; Chat painted it as one scene and cut it into 37 registered layers
(art/painted/church_terrace/chat_v8/, 2440x2230 at 2x, registration.json): the climbing lane's lower flights with its
stream, catch basin and covered drain on the west; the grotto gateway (VM-03 gate pieces) with the shrine glimpse;
the atrio with its front stair down to the square; the church (Matt's take 2, pixel-exact); the east switchback past
the bench alcove to the round look-out and the parish garden home on the hilltop.

Import: every layer halved (exact 2x cells, nearest) and snapped to the arrival palette (6 stray colours, mostly the
grotto gate's glow). Ground = the opaque backing. Buildings, gate, balustrades, trunk and orchard trees are cut-outs at
their registered base lines; the look-out tree's canopy is the overhead layer; benches, pots, the flower stall and the
candle stool are movable props (props.json, Placer).

Walk: outlines traced by hand on the painted paving (Chat's review/walk-guide-2x.png is offset from the painting). Stairs: the lane, the front stair and the east climb are flights.

Writes content/village_greybox/assets/painted/church_terrace/, assets/painted/props/terrace_*.png,
content/village_greybox/painted/church_terrace.json, art/painted/church_terrace/props.json (when missing) and the
world plan entry.

    python tools/art/build_church_terrace.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/church_terrace/chat_v8"
OUT = ROOT / "content/village_greybox/assets/painted/church_terrace"
PROP_OUT = ROOT / "content/village_greybox/assets/painted/props"
DATA = ROOT / "content/village_greybox/painted/church_terrace.json"
PROPS = ROOT / "art/painted/church_terrace/props.json"
REL = "assets/painted/church_terrace"
W, H = 1220, 1115
GRID = 4
SCREEN = "vgb.screen.church_terrace_01"

# Who owns each movable prop (painted props ledger: owner, purpose, anchor; docs/painted/scale-and-props.md).
PROP_INFO = {
    "atrio_flower_stall": ("Doña Chela (flowers)", "Flowers and candles for Mass, by the bell tower", "stall"),
    "atrio_candle_stool": ("Doña Chela (flowers)", "Votive candles beside the stall", "stall"),
    "atrio_pot_west_rear": ("Parroquia", "Geraniums by the grotto gate", "wall"),
    "atrio_pot_west_front": ("Doña Chela (flowers)", "Bougainvillea pot at the stall", "stall"),
    "atrio_pot_east": ("Parroquia", "Geraniums at the foot of the east climb", "wall"),
    "atrio_bench_east": ("Parroquia", "Seat by the east climb", "sidewalk"),
    "atrio_bench_west": ("Parroquia", "Seat facing the cross", "sidewalk"),
    "alcove_pot": ("Familia del alcove", "Pot at the bench alcove", "wall"),
    "alcove_bench": ("Parroquia", "Rest on the way up the climb", "wall"),
    "mirador_bench": ("Parroquia", "Seat at the look-out", "wall"),
    "mirador_pot_east": ("Parroquia", "Bougainvillea on the look-out rail", "wall"),
    "mirador_pot_west": ("Parroquia", "Bougainvillea on the look-out rail", "wall"),
    "parish_pot_left": ("Padre (casa cural)", "Herbs at the parish house", "wall"),
    "parish_pot_middle": ("Padre (casa cural)", "Herbs at the parish house", "wall"),
    "parish_pot_right": ("Padre (casa cural)", "Herbs at the parish house", "wall"),
    "teal_pot_bougainvillea": ("Familia de la casa turquesa", "Bougainvillea by the door", "wall"),
    "teal_pot_fern_left": ("Familia de la casa turquesa", "Fern at the house front", "wall"),
    "teal_pot_fern_right": ("Familia de la casa turquesa", "Fern at the house front", "wall"),
}
# What a prop blocks above its base: (width, depth) at 1x.
FOOT = {"atrio_flower_stall": (140, 24), "atrio_bench_east": (56, 8), "atrio_bench_west": (60, 8),
        "alcove_bench": (60, 8), "mirador_bench": (56, 8),
        "atrio_pot_west_rear": (26, 8), "atrio_pot_west_front": (24, 5), "atrio_pot_east": (26, 8),
        "alcove_pot": (22, 8), "mirador_pot_east": (30, 8), "mirador_pot_west": (30, 8)}
OVERHEAD = {"mirador_tree_canopy"}
# Pots on the teal house's raised front ledge: no feet reach them, so they join the house cut-out.
FLATTEN = {"teal_pot_bougainvillea": "house_east_teal", "teal_pot_fern_left": "house_east_teal",
           "teal_pot_fern_right": "house_east_teal"}

# Walk, 1x, traced by hand on the painting (Matt's flags 181 and 190: Chat's route guide sits left of the painted
# climb, so the walk ran over walls and grass). Outlines follow the paving: feet stop at wall bases and wall tops.
ATRIO = [(112, 808), (262, 808), (262, 842), (754, 842), (754, 838), (766, 838), (722, 862), (716, 889), (716, 978),
         (60, 978), (60, 898), (80, 868), (96, 836)]
GROTTO_DOOR = [(176, 800), (232, 800), (232, 810), (176, 810)]   # between the grotto gate's piers
# From the lane's last step past the basin's left side to the paving (flag 230: people used to wade across the stream)
LANE_FOOT = [(0, 868), (20, 868), (18, 876), (11, 892), (11, 944), (0, 944)]
# past the basin, down the paving beside the wall's west end, and along the street to the front stair's foot
LANE_FRONT = [(0, 944), (62, 944), (62, 976), (15, 976), (15, 1094), (340, 1096), (340, 1112), (0, 1112)]
FRONT_STAIR = (340, 960, 532, 1115)            # x0, y0, x1, y1: the stair down to the square's top street
CLIMB = [
    # foot of the climb and the first flight, up to the bench landing
    [(700, 891), (738, 891), (738, 878), (768, 860), (800, 844), (830, 829), (860, 812), (878, 806), (922, 812),
     (896, 826), (850, 848), (815, 869), (788, 886), (752, 888), (745, 904), (700, 904)],
    # landing, and the ramp back up to the lantern steps
    [(878, 808), (878, 764), (853, 760), (835, 750), (810, 740), (780, 728), (754, 718), (750, 692), (732, 692),
     (742, 670), (794, 670), (796, 714), (806, 716), (840, 733), (865, 743), (890, 756), (920, 768), (938, 778),
     (950, 790), (950, 814), (922, 814)],
    # lantern steps, ramp up to the right
    [(738, 680), (742, 670), (764, 653), (774, 643), (804, 622), (846, 604), (924, 601), (932, 603), (908, 613),
     (888, 625), (867, 637), (835, 656), (812, 671), (797, 680)],
    # the long flight up to the left
    [(844, 608), (844, 562), (820, 553), (787, 538), (757, 521), (727, 505), (694, 491), (773, 489), (787, 498),
     (820, 514), (853, 531), (887, 551), (916, 573), (924, 584), (927, 603)],
    # steps up to the look-out
    [(696, 494), (697, 468), (724, 428), (752, 412), (792, 434), (780, 443), (768, 456), (773, 468), (773, 494)],
    # look-out floor
    [(748, 414), (868, 415), (886, 405), (1064, 399), (1085, 403), (1087, 410), (1070, 421), (1040, 432), (1000, 440),
     (917, 442), (853, 435), (790, 435)],
    # steps and ramp up to the garden gate
    [(748, 416), (748, 374), (735, 370), (707, 354), (673, 338), (642, 322), (642, 317), (676, 318), (717, 320),
     (740, 336), (773, 350), (797, 366), (808, 382), (840, 414)],
]
GARDEN = [                                     # parish garden: gate, dirt path, the strip by the house, fountain path
    [(646, 320), (646, 280), (644, 240), (636, 228), (430, 228), (430, 216), (640, 216), (662, 226), (670, 250), (670, 320)],
    [(434, 216), (470, 216), (470, 276), (434, 276)],
]
ALCOVE = [(944, 790), (1050, 790), (1072, 834), (1066, 838), (964, 838), (944, 814)]
CROSS = (384, 926, 452, 948)                   # the atrial cross's stone base
TREE_TRUNK = (984, 408, 1018, 417)             # the look-out tree
PIERS = [(302, 958, 341, 1100), (531, 958, 570, 1100), (148, 800, 174, 813), (234, 800, 256, 813)]   # stair and grotto gate
# Painted into the ground, but people pass behind them: cut out of the ground again, pixel for pixel, at their base
# line. name -> (base_y, polygons).
STANDING = {
    "atrial_cross": (945, [[(411, 832), (427, 832), (427, 847), (442, 847), (442, 861), (427, 861), (427, 900),
                            (431, 900), (431, 908), (436, 908), (436, 914), (442, 914), (442, 921), (451, 921),
                            (451, 945), (385, 945), (385, 921), (393, 921), (393, 914), (401, 914), (401, 908),
                            (407, 908), (407, 900), (411, 900), (411, 861), (396, 861), (396, 847), (411, 847)]]),
    "stair_pier_west": (1000, [[(310, 945), (337, 945), (338, 961), (336, 964), (336, 1097), (306, 1097), (306, 1060),
                                (310, 1048), (310, 964), (308, 961)]]),
    "stair_pier_east": (1000, [[(533, 945), (561, 945), (563, 961), (561, 964), (561, 1048), (564, 1060), (564, 1097),
                                (536, 1097), (536, 964), (532, 961)]]),
    # The stair's inner wall stands in front of the church's corner (flag 180). It climbs away to the right, so only
    # its foot is a cut-out, at a base line above the feet of anyone on the steps beside it.
    "climb_wall_post": (876, [[(719, 852), (722, 849), (734, 845), (737, 844), (737, 890), (719, 890)]]),
    "climb_wall": (856, [[(738, 843), (750, 837), (757, 833), (757, 861), (738, 873)]]),
}
NOT_WALK = [(11, 901, 56, 943)]                # the lane's catch basin
LANE_EXIT_Y = 800                              # the lane is walked up to here, then the lane section takes over
# Flights (docs/painted/stairs.md): the walk inside these polygons is stairs.
FLIGHTS = {
    "lane_flights": [(0, 760), (48, 760), (18, 876), (0, 876)],       # west of the stream
    "front_stair": [(334, 980), (536, 980), (536, 1098), (334, 1098)],
    "east_climb": [(728, 326), (860, 326), (860, 414), (790, 414), (790, 484), (960, 560), (960, 760), (900, 790),
                   (930, 840), (760, 892), (744, 892), (744, 870), (790, 838), (790, 740),
                   (690, 740), (690, 416), (728, 416)],
}
CARVE_FROM_CLIMB = [((985, 428), (122, 40))]   # the look-out floor is flat, not stairs

SPAWNS = [
    {"id": "from_square", "at": [435, 1090], "facing": "up"},
    {"id": "from_church", "at": [490, 856], "facing": "down"},
    {"id": "from_lane", "at": [0, 0], "facing": "down"},          # set on the lane band below the exit
    {"id": "from_grotto", "at": [203, 826], "facing": "down"},
    {"id": "from_market", "at": [26, 961], "facing": "right"},
]
EXITS = [
    {"id": "to_square", "rect": {"x": 338, "y": 1106, "w": 194, "h": 8}, "to": "vgb.screen.square_02",
     "spawn": "from_church"},
    {"id": "to_church", "rect": {"x": 462, "y": 838, "w": 56, "h": 6}, "to": "vgb.screen.church_01",
     "spawn": "from_square"},
    {"id": "to_grotto", "rect": {"x": 182, "y": 802, "w": 44, "h": 6}, "to": "vgb.screen.grotto_01",
     "spawn": "from_terrace"},
    {"id": "to_lane", "rect": {"x": 0, "y": LANE_EXIT_Y, "w": 0, "h": 6}, "to": "vgb.screen.climbing_lane_01",
     "spawn": "from_terrace"},                                      # x, w set from the lane band
    # the paving runs on west into the market plaza (flag 228)
    {"id": "to_market", "rect": {"x": 0, "y": 950, "w": 4, "h": 150}, "to": "vgb.screen.market_01",
     "spawn": "from_atrio"},
]


def arrival_palette() -> np.ndarray:
    plan = json.loads((ROOT / "content/village_greybox/world_plan/main_village.json").read_text(encoding="utf-8"))
    pal = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.arrival")
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in pal["ramps"] for c in r["colors"]])


def to_1x(im: Image.Image, pal: np.ndarray) -> Image.Image:
    """Chat's 2x cells are exact: nearest halving, hard alpha, stray colours to the nearest arrival colour."""
    a = np.array(im.convert("RGBA").resize((im.width // 2, im.height // 2), Image.NEAREST))
    a[:, :, 3] = np.where(a[:, :, 3] >= 128, 255, 0)
    rgb = a[:, :, :3].reshape(-1, 3).astype(int)
    known = {tuple(c) for c in pal}
    for c in {tuple(x) for x in np.unique(rgb[a[:, :, 3].reshape(-1) > 0], axis=0)} - known:
        m = np.all(rgb == c, axis=1)
        rgb[m] = pal[((pal - np.array(c)) ** 2).sum(1).argmin()]
    a[:, :, :3] = rgb.reshape(a.shape[0], a.shape[1], 3)
    a[a[:, :, 3] == 0] = 0
    return Image.fromarray(a)


def rects(mask: np.ndarray) -> list[list[int]]:
    """Walkable 4 px cells merged into rectangles (row runs, then equal runs stacked)."""
    hh, ww = mask.shape[0] // GRID, mask.shape[1] // GRID
    cells = mask[:hh * GRID, :ww * GRID].reshape(hh, GRID, ww, GRID).mean(axis=(1, 3)) >= 0.5
    open_runs: dict[tuple[int, int], int] = {}
    out = []
    for y in range(hh + 1):
        runs = set()
        if y < hh:
            x = 0
            while x < ww:
                if cells[y, x]:
                    x0 = x
                    while x < ww and cells[y, x]:
                        x += 1
                    runs.add((x0, x))
                else:
                    x += 1
        for r in list(open_runs):
            if r not in runs:
                out.append([r[0] * GRID, open_runs.pop(r) * GRID, r[1] * GRID, y * GRID])
        for r in runs:
            open_runs.setdefault(r, y)
    out.sort(key=lambda r: (r[1], r[0]))
    return out


def poly_mask(polys, ellipses=()) -> np.ndarray:
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon(p, fill=255)
    for (cx, cy), (rx, ry) in ellipses:
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    return np.asarray(im) > 0


def walk_mask() -> np.ndarray:
    walk = poly_mask([ATRIO, GROTTO_DOOR, ALCOVE, LANE_FRONT, FLIGHTS["lane_flights"], *CLIMB, *GARDEN])
    for x0, y0, x1, y1 in NOT_WALK:
        walk[y0:y1, x0:x1] = False
    walk |= poly_mask([LANE_FOOT])
    x0, y0, x1, y1 = FRONT_STAIR
    walk[y0:y1, x0:x1] = True
    for x0, y0, x1, y1 in PIERS + [CROSS]:
        walk[y0:y1, x0:x1] = False
    lane = poly_mask([FLIGHTS["lane_flights"]])
    walk[:LANE_EXIT_Y][lane[:LANE_EXIT_Y]] = False        # above the exit the lane section takes over
    return walk


def standing_cutouts(ground: Image.Image) -> list[dict]:
    """STANDING things copied out of the ground, so people behind them are covered."""
    out = []
    for name, (base, polys) in STANDING.items():
        a = np.array(ground)
        a[~poly_mask(polys)] = 0
        Image.fromarray(a).save(OUT / f"{name}.png")
        out.append({"image": f"{REL}/{name}.png", "base_y": base})
    return out


def main() -> None:
    reg = json.loads((SRC / "registration.json").read_text(encoding="utf-8"))
    assert tuple(reg["canvas_1x"]) == (W, H)
    pal = arrival_palette()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):                  # the v1 pack's files: rebuilt from scratch
        old.unlink()
    ground = None
    overhead = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cutouts, props = [], []
    for layer in reg["assembly_back_to_front"]:
        name = Path(layer["file"]).stem
        im = to_1x(Image.open(SRC / layer["file"]), pal)
        x, y = layer["origin_2x"][0] // 2, layer["origin_2x"][1] // 2
        if layer["category"] == "ground":
            ground = im
            continue
        bx, by = (layer["base_point_2x"][0] // 2, layer["base_point_2x"][1] // 2)
        if name in OVERHEAD:
            overhead.alpha_composite(im, (x, y))
        elif name in FLATTEN:
            target = OUT / f"{FLATTEN[name]}.png"
            full = Image.open(target).convert("RGBA")
            full.alpha_composite(im, (x, y))
            full.save(target)
        elif layer["category"] == "prop":
            bb = im.getbbox()
            im = im.crop((bb[0] - 1, bb[1] - 1, bb[2] + 1, bb[3] + 1))   # 1 px clear margin (E_PROP_CLIPPED)
            im.save(PROP_OUT / f"terrace_{name}.png")
            owner, purpose, anchor = PROP_INFO[name]
            props.append({"id": name, "section": "vgb.section.church_terrace",
                          "image": f"assets/painted/props/terrace_{name}.png", "at": [bx, by],
                          "owner": owner, "purpose": purpose, "anchor": anchor})
        else:
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            full.alpha_composite(im, (x, y))
            full.save(OUT / f"{name}.png")
            c = {"image": f"{REL}/{name}.png", "base_y": by}
            if layer["category"] in ("house", "tree") or name == "church":
                c["fade_behind"] = True
            cutouts.append(c)
    assert ground is not None and np.array(ground)[:, :, 3].min() == 255, "ground has holes"
    ground.save(OUT / "ground.png")
    ground.save(ROOT / "art/painted/church_terrace/placer_canvas.png")
    overhead.save(OUT / "overhead.png")
    cutouts += standing_cutouts(ground)
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))

    # Props: the Placer owns props.json once it exists (Matt moves things); a fresh build seeds it from Chat's spots.
    if PROPS.exists() and all(p["image"].startswith("assets/painted/props/terrace_") for p in
                              json.loads(PROPS.read_text(encoding="utf-8"))):
        props = json.loads(PROPS.read_text(encoding="utf-8"))
    else:
        PROPS.write_text(_dump(props), encoding="utf-8")

    walk = walk_mask()
    flights = []
    climb_carve = poly_mask([], CARVE_FROM_CLIMB)
    stairs_img = np.zeros((H, W), np.uint8)
    for fid, poly in FLIGHTS.items():
        m = poly_mask([poly]) & walk
        if fid == "east_climb":
            m &= ~climb_carve
        stairs_img[m] = 255
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[stairs_img > 0] = 255
    Image.fromarray(rgba).save(OUT / "stairs.png")
    flights.append({"id": "terrace_flights", "mask": f"{REL}/stairs.png", "rises": "up", "surface": "stone"})

    # The lane exit sits across the lane band's top row; the lane's own spawn is a few steps below it.
    lane = poly_mask([FLIGHTS["lane_flights"]])
    band = np.nonzero(walk[LANE_EXIT_Y] & lane[LANE_EXIT_Y])[0]
    lx0, lx1 = int(band.min()), int(band.max()) + 1
    for e in EXITS:
        if e["id"] == "to_lane":
            e["rect"]["x"], e["rect"]["w"] = lx0, lx1 - lx0
    below = np.nonzero(walk[LANE_EXIT_Y + 24] & lane[LANE_EXIT_Y + 24])[0]
    for s in SPAWNS:
        if s["id"] == "from_lane":
            s["at"] = [min(7, int(below.mean())), LANE_EXIT_Y + 24]      # straight down leads past the basin

    solids = []
    for pr in props:
        if pr["id"] in FOOT:
            w, dpt = FOOT[pr["id"]]
            x, y = pr["at"]
            solids.append({"x": x - w // 2, "y": y - dpt, "w": w, "h": dpt})
    x0, y0, x1, y1 = TREE_TRUNK
    solids.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
    walk_rects = rects(walk)
    screen = {
        "id": SCREEN,
        "section": "vgb.section.church_terrace",
        "origin": [0, 0],
        "size": [W, H],
        "image": f"{REL}/ground.png",
        "overhead": f"{REL}/overhead.png",
        "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk_rects],
        "solids": solids,
        "stairs": flights,
        "spawns": SPAWNS,
        "exits": EXITS,
        "tags": ["sandbox"],
    }
    import night_kit  # windows and lamps that light up at night (art/painted/church_terrace/night.json)
    screen = night_kit.light_doc({"screens": [screen]}, "church_terrace")["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen], "props": props}
    DATA.write_text(_dump(doc), encoding="utf-8")

    plan_path = ROOT / "content/village_greybox/world_plan/main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": "vgb.section.church_terrace", "area": "vgb.area.main_village", "status": "painted",
             "screens_estimate": 1, "links": ["vgb.section.square", "vgb.section.church", "vgb.section.climbing_lane",
                                              "vgb.section.grotto", "vgb.section.market"],
             "palette": "vgb.palette.arrival", "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if entry["id"] in ids:  # replaced where it stands, so rebuilding never reorders the plan
        plan["sections"][ids.index(entry["id"])] = entry
    else:
        plan["sections"].insert(ids.index("vgb.section.church") + 1, entry)
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "cutouts", len(cutouts), "props", len(props), "walk rects", len(walk_rects),
          "lane exit x", lx0, lx1)


def _dump(doc) -> str:
    """Same layout as the other builders: short number pairs on one line."""
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    return re.sub(r"\[\s+(-?\d+(?:\.\d+)?),\s+(-?\d+(?:\.\d+)?)\s+\]", r"[\1, \2]", text) + "\n"


if __name__ == "__main__":
    main()
