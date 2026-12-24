"""Hillside homes, upper half: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/hillside_upper_blender.py, layout approved by Matt 2026-12-22).
Rougher than the lower half on purpose: mostly dirt, home-made steps and walls. It sits above the lower half (the
bottom 16 rows are the same place as its top 16), left of the square and below the small market's walled path.

Source (art/painted/hillside_upper/chat_v1/): full canvas 2624x1472 layers with hard alpha; stack-order.txt gives the
draw order and rebuilds composition-2x.png pixel for pixel. Conversion, palette and layer rules are the lower half's
(build_hillside_lower.py): what nobody can walk behind is painted into the ground, the rest are cut-outs.

Street lamps: Chat's two posts have no lamp on them, so they are left out and the lower half's own lamp stands in their
place (LAMPS), plus three more where the lane would be dark.

    python tools/art/build_hillside_upper.py
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw

import night_kit
from greens import greener
from build_hillside_lower import PLAN, half, leaves, over, section_palette, snap, tidy, write_plan
from build_riverside_west import ROOT, _dump, rects

SRC = ROOT / "art/painted/hillside_upper/chat_v1"
LAMP = ROOT / "art/painted/hillside_lower/chat_v1/lamp_farm.png"
REL = "assets/painted/hillside_upper"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/hillside_upper.json"
W, H = 1312, 736
SECTION = "vgb.section.hillside_upper"
SCREEN = "vgb.screen.hillside_upper_01"
PALETTE = "vgb.palette.hillside_upper"

# Cut-outs: layer -> base row (1x). Everything else is painted into the ground.
CUTOUTS = {
    "03-east-orange": 383, "04-east-rose": 652, "05-west": 629, "06-tin": 479, "07-coral": 434, "08-teal": 419,
    "09-yellow": 663, "10-rose": 662, "11-blue": 664, "12-mint-tower": 421, "13-bench-0": 401, "13-bench-1": 401,
    "14-lookout-rail": 484, "19-wash-west": 710, "20-wash-east": 710, "21-lavadero": 711, "22-yard-sink": 711,
    "23-patio-flowers": 712, "24-buckets": 711, "25-tins": 710, "26-front-pots": 483, "27-bougainvillea": 437,
    "28-blue-pot": 668, "trunk-1": 521, "trunk-5": 703, "trunk-6": 719,
}
# Parts of the overhead layer that belong to a cut-out, so people in front of it are not covered: box -> cut-out.
OVERHEAD_OF = {
    (915, 420, 1000, 510): "trunk-1", (92, 605, 172, 672): "trunk-5", (0, 605, 62, 702): "trunk-6",
    (360, 670, 505, 690): "19-wash-west", (730, 670, 890, 690): "20-wash-east",
}
LEFT_OUT = {"17-lane-post", "18-garden-post"}
LAMP_BASE = (141, 299)                                  # foot of the lower half's lamp on its own canvas
LAMP_GLASS = (123, 212, 133, 218)
LAMPS = {"lane": (762, 479), "garden": (1107, 188), "bend": (345, 644), "square_steps": (994, 690),
         "benches": (1036, 402)}

# The tops of the stair rails, so people crossing above the steps pass behind them.
RAIL_TOPS = {"square_rail_west": (1021, 457, 1026, 480), "square_rail_east": (1097, 457, 1102, 480)}
# The plazuela's dirt runs off the right edge, where there is nothing to walk to: the bush from beside the west house
# (the same painting) closes it off. Box to copy (rounded off on the left), and how far it moves.
BUSH, BUSH_BY = (100, 488, 204, 602), (1134, -126)

# Walk, 1x, traced by hand on the painting.
WALK = [
    [(1046, 0), (1096, 0), (1092, 110), (1090, 170), (1094, 206), (1090, 216), (1048, 216), (1050, 192), (1040, 176),
     (700, 170), (620, 164), (420, 160), (394, 172), (388, 190), (400, 214), (357, 214), (352, 192), (320, 184),
     (326, 172), (350, 160), (380, 148), (700, 148), (776, 156), (1040, 146), (1056, 120), (1056, 60)],           # gardens
    [(357, 210), (402, 210), (402, 352), (357, 352)], [(1053, 212), (1086, 212), (1086, 370), (1053, 370)],       # their steps
    [(1108, 226), (1134, 226), (1134, 388), (1108, 388)],                                  # beside the orange house
    [(357, 348), (400, 348), (392, 376), (376, 396), (400, 416), (420, 440), (612, 438), (612, 380), (620, 380), (622, 424),
     (745, 424), (748, 356), (790, 356), (880, 352), (1040, 352), (1050, 366), (1106, 370), (1136, 386), (1234, 386),
     (1240, 430), (1236, 478), (1140, 480), (1134, 690), (1119, 690), (1117, 640), (1104, 470), (1096, 470), (1092, 480), (1030, 480),
     (1026, 470), (1000, 476), (831, 478), (770, 492), (770, 660), (772, 670), (884, 670), (912, 672), (914, 545), (960, 546),
     (1006, 540), (1004, 690), (1120, 690), (1140, 658), (1312, 660), (1312, 716), (1110, 716), (985, 700), (930, 690),
     (898, 682), (290, 684), (276, 700), (278, 736), (208, 736), (204, 700), (196, 690), (150, 668), (150, 650), (108, 640),
     (30, 640), (30, 631), (76, 632), (78, 612), (150, 598), (190, 580), (212, 550), (232, 516), (228, 504), (190, 494),
     (150, 490), (106, 498), (106, 482), (300, 480), (302, 400), (306, 366), (330, 356)],                          # lane and yard
    [(552, 490), (574, 490), (574, 676), (552, 676)], [(745, 490), (770, 490), (770, 676), (745, 676)],            # house gaps
    [(1022, 476), (1098, 476), (1104, 694), (1012, 694)],                                  # steps up from the square
]
# Inside the outline above but not walkable: banks and weeds between the lane and the lower row, and the houses.
CLOSED = [
    [(300, 575), (352, 520), (408, 502), (408, 664), (408, 668), (300, 660), (292, 630)],
    [(408, 492), (552, 492), (552, 664), (408, 664)], [(574, 499), (745, 499), (745, 663), (574, 663)],
    [(770, 492), (914, 492), (914, 665), (770, 665)], [(744, 340), (756, 340), (756, 352), (744, 352)],
    [(434, 340), (608, 340), (608, 436), (434, 436)], [(620, 340), (745, 340), (745, 421), (620, 421)],
    [(155, 440), (298, 440), (298, 481), (155, 481)],
]
# What stands on the walk: rectangles x0, y0, x1, y1.
STANDS = [(782, 396, 796, 405), (792, 414, 808, 424), (849, 396, 861, 405), (863, 412, 876, 422),                  # tower legs
          (911, 390, 960, 403), (979, 390, 1026, 403), (297, 474, 327, 486), (436, 430, 464, 440), (588, 430, 604, 438),
          (882, 660, 904, 671), (712, 412, 730, 422)]
STANDS += [(x - 5, y - 5, x + 6, y + 3) for x, y in LAMPS.values()]
FLIGHTS = {
    "garden_steps_west": [[357, 226], [402, 226], [402, 346], [357, 346]],
    "garden_steps_east": [[1053, 218], [1086, 218], [1086, 362], [1053, 362]],
    "square_steps": [[1012, 480], [1104, 480], [1104, 690], [1012, 690]],
}
SPAWNS = [
    {"id": "start", "at": [700, 450], "facing": "down"},
    {"id": "from_lower", "at": [242, 712], "facing": "up"},
    {"id": "from_market", "at": [1071, 24], "facing": "down"},
    {"id": "from_square", "at": [1294, 690], "facing": "left"},
    {"id": "from_casa_lamina", "at": [253, 496], "facing": "down"},
]
EXITS = [
    {"id": "to_lower", "rect": {"x": 208, "y": 730, "w": 70, "h": 6}, "to": "vgb.screen.hillside_lower_01",
     "spawn": "from_upper"},
    {"id": "to_market", "rect": {"x": 1046, "y": 0, "w": 50, "h": 6}, "to": "vgb.screen.market_01",
     "spawn": "from_hillside"},
    {"id": "to_square", "rect": {"x": 1306, "y": 660, "w": 6, "h": 56}, "to": "vgb.screen.square_04",
     "spawn": "from_hillside"},
    {"id": "to_casa_lamina", "rect": {"x": 240, "y": 480, "w": 26, "h": 6}, "to": "vgb.screen.casa_lamina_01",
     "spawn": "from_street"},
]


def box(x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    return m


def walk_mask() -> np.ndarray:
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for polys, value in ((WALK[:5], 255), (CLOSED, 0), (WALK[5:], 255)):
        for poly in polys:
            d.polygon(poly, fill=value)
    for x0, y0, x1, y1 in STANDS:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=0)
    return np.asarray(im) > 0


# Greener greens (greens.py): crowns that turn olive instead, and yellow things among the leaves that stay.
GREENS = {"olive": [(60, 283, 142, 367), (920, 426, 997, 502), (-60, 190, 66, 292)],
          "keep": [(0, 444, 106, 522)]}

def main() -> None:
    order = [l.strip()[:-4] for l in (SRC / "stack-order.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    layers = {n: half(SRC / "layers" / f"{n}.png") for n in order if n not in LEFT_OUT}
    comp = np.zeros((H, W, 4), np.uint8)
    for a in layers.values():
        over(comp, a)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = section_palette(plan, comp, greener(comp, **GREENS))

    ground = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, np.ndarray] = {}
    for n, a in layers.items():
        a = snap(greener(a, **GREENS), pal)
        if n in CUTOUTS:
            cut[n] = a
            continue
        if n == "overhead":
            for b, owner in OVERHEAD_OF.items():
                over(cut[owner], a, box(*b))
                a[box(*b)] = 0
        for c in cut.values():                          # over a cut-out it goes onto the cut-out
            over(c, a, c[..., 3] > 0)
        over(ground, a)
    assert ground[..., 3].min() == 255, "ground has holes"

    pieces = [(n[3:].replace("-", "_") if n[0].isdigit() else n.replace("-", "_"), a, CUTOUTS[n]) for n, a in cut.items()]
    lamp = snap(half(LAMP), pal)
    ys, xs = np.nonzero(lamp[..., 3])
    lights = []
    for name, (x, y) in LAMPS.items():
        dx, dy = x - LAMP_BASE[0], y - LAMP_BASE[1]
        a = np.zeros((H, W, 4), np.uint8)
        a[ys + dy, xs + dx] = lamp[ys, xs]
        pieces.append((f"lamp_{name}", a, y))
        x0, y0, x1, y1 = LAMP_GLASS
        lights.append({"id": f"lamp_{name}", "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy]})

    for name, b in RAIL_TOPS.items():
        a = ground.copy()
        a[~box(*b)] = 0
        pieces.append((name, a, b[3] - 1))
    raw = comp.astype(int)
    pink = (raw[..., 0] > 150) & (raw[..., 2] > 90) & (raw[..., 1] < 130)
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).ellipse((BUSH[0], BUSH[1] - 14, BUSH[2] + 50, BUSH[3] + 6), fill=255)
    m = tidy((leaves(comp) | pink) & box(*BUSH) & (np.asarray(im) > 0) & ~box(100, 508, 110, 524), 60, 40)  # not the house's corner post
    ys, xs = np.nonzero(m)
    keep = xs + BUSH_BY[0] < W
    ys, xs = ys[keep], xs[keep]
    a = np.zeros((H, W, 4), np.uint8)
    a[ys + BUSH_BY[1], xs + BUSH_BY[0]] = snap(greener(comp, **GREENS), pal)[ys, xs]
    pieces.append(("yard_bush", a, int(ys.max()) + BUSH_BY[1]))

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    for n, a, _ in pieces:
        Image.fromarray(a).save(OUT / f"{n}.png")
    cutouts = sorted(({"image": f"{REL}/{n}.png", "base_y": base} for n, _, base in pieces),
                     key=lambda c: (c["base_y"], c["image"]))
    walk = rects(walk_mask())
    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png", "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk],
        "stairs": [{"id": k, "area": v} for k, v in FLIGHTS.items()],
        "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "hillside_upper", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps,
               ["vgb.section.hillside_lower", "vgb.section.market", "vgb.section.square",
                "vgb.section.casa_lamina"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk))


if __name__ == "__main__":
    main()
