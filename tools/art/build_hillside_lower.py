"""Hillside homes, lower half: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/hillside_lower_blender.py). The section sits straight above
riverside west (same left edge), so both of its alleys come out at riverside's two callejones; its right edge meets
main street's west side streets, and the dirt lane goes on up to the upper half (build_hillside_upper.py).

Source (art/painted/hillside_lower/chat_v1/): Chat's 2x pack, full canvas 2624x1440, hard alpha, STACK_ORDER.txt gives
the draw order (it rebuilds the approved painting pixel for pixel). The art is not in exact 2x2 blocks, so colours are
box-averaged (only over the pixels the layer has) and the alpha is a majority vote.

Palette: vgb.palette.hillside_lower = the village's locked ramps plus up to 50 of Chat's colours (see
build_riverside_west.py for the fit).

Layers: whatever nobody can walk behind is painted into the ground, in Chat's order. The rest are cut-outs at their
base lines (CUTOUTS). Where a painted-in layer lies over a cut-out (a crown over the home's roof, a wire over the teal
wall) that part goes onto the cut-out. Only the maize tree's crown and the lane wire are overhead.

    python tools/art/build_hillside_lower.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import night_kit
from greens import greener, refit
from build_riverside_west import LOCKED, FREE, _dump, _hex, _lab, fit_palette, rects

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/hillside_lower/chat_v1"
REL = "assets/painted/hillside_lower"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/hillside_lower.json"
PLAN = ROOT / "content/village_greybox/world_plan/main_village.json"
W, H = 1312, 720
SECTION = "vgb.section.hillside_lower"
SCREEN = "vgb.screen.hillside_lower_01"
PALETTE = "vgb.palette.hillside_lower"

# Cut-outs: layer -> base row (1x). Everything else is painted into the ground.
CUTOUTS = {
    "home": 342, "neighbor_teal": 344,
    "house_lower_peach": 642, "house_lower_rose": 642, "house_lower_ochre": 642, "corner_shop": 642,
    "pot_chapel_bougainvillea": 279, "pot_chapel_right": 279,
    "pot_home_terracotta": 347, "pot_home_silver": 347, "pot_teal_bougainvillea": 348,
    "pot_salmon": 418, "pot_ochre_yellow": 407, "pot_lower_peach": 644, "pot_lower_gray": 644,
    "pot_lower_gray_empty": 644, "public_tap": 629, "motorbike_lower": 644,
    "lamp_farm": 299, "lamp_middle": 486, "lamp_lower_pink": 651, "lamp_shop": 651,
    "plazuela_tree_bench": 644,
    "dog": 354, "hen_01": 301, "hen_02": 326, "hen_03": 315, "hen_04": 329,
}
# Pieces of a layer that stand further forward than the rest: name -> (layer, box, base row).
SPLIT = {
    "home_post_west": ("home", [(433, 285, 441, 350), (432, 350, 444, 358)], 357),
    "home_post_middle": ("home", [(521, 285, 528, 350), (520, 350, 530, 358)], 357),
    "home_post_east": ("home", [(624, 285, 630, 350), (621, 350, 632, 358)], 357),
    "yard_pole": ("wire_supports", [(660, 200, 668, 345)], 342),
    "blue_rail_west_top": ("ground", [(725, 437, 730, 467)], 466),
    "blue_rail_east_top": ("ground", [(797, 437, 803, 467)], 466),
    "yard_pillar_home": ("ground", [(556, 357, 569, 374)], 373),
    "yard_pillar_west": ("ground", [(739, 356, 752, 374)], 373),
    "yard_pillar_east": ("ground", [(790, 356, 802, 374)], 373),
}
# Chat's crown and roof-top layers carry slivers of the paving seen between the leaves and irons. Where someone can
# walk behind them only the real thing stays: the crown and its boughs, or irons, tanks and dishes.
TREE = "plazuela_tree_bench"
TREE_TOP = 590                                          # above this row it is all tree; below it the round bench
BOUGHS = [(996, 592), (999, 575), (996, 562), (984, 556), (970, 538), (976, 531), (990, 540), (1000, 533), (1005, 512),
          (1030, 516), (1046, 526), (1030, 545), (1020, 560), (1018, 575), (1021, 592)]
ROOF_TOPS = {                                           # layer -> row of the roof's back edge, dishes, tanks above it
    "house_lower_peach": (459, [(381, 451, 413, 484)], []),
    "house_lower_rose": (459, [], [(652, 444, 687, 500)]),
    "house_lower_ochre": (459, [(856, 451, 886, 484)], [(900, 444, 935, 500)]),
    "corner_shop": (450, [], [(1280, 426, 1316, 482)]),
}
OVERHEAD_CROWN = (105, 285, 195, 364)                   # the maize tree's crown
LANE_WIRE = [(143, 218), (152, 225), (170, 231), (187, 231), (204, 228), (225, 220), (246, 211)]

# Walk, 1x, traced by hand on the painting.
WALK = [
    [(212, 0), (285, 0), (264, 62), (252, 100), (240, 126), (232, 165), (214, 205), (207, 260), (210, 274), (396, 274), (396, 262),
     (428, 262), (430, 272), (430, 345), (636, 345), (636, 318), (686, 318), (686, 347), (866, 347), (866, 318), (887, 318),
     (887, 373), (400, 373), (396, 326), (330, 326), (262, 326), (232, 330), (226, 336), (238, 358), (252, 376), (264, 394),
     (290, 414), (322, 430), (400, 435), (900, 436), (900, 443), (990, 443), (990, 456), (727, 456), (727, 458), (335, 458),
     (300, 452), (270, 450), (246, 437), (228, 420), (210, 406), (196, 388), (184, 366), (166, 345), (152, 320),
     (147, 280), (158, 215), (172, 160), (188, 100), (208, 62)],                                      # lane, chapel, yard
    [(252, 446), (285, 448), (285, 456), (250, 474), (238, 488), (232, 506), (214, 506), (214, 480), (212, 458)],  # old trail
    [(515, 370), (556, 370), (556, 440), (515, 440)], [(749, 370), (791, 370), (791, 440), (749, 440)],           # yard steps
    [(932, 417), (987, 417), (987, 450), (932, 450)], [(916, 417), (976, 417), (976, 420), (916, 420)],         # coral step
    [(735, 440), (794, 440), (794, 660), (735, 660)],                                      # the blue steps
    [(1088, 404), (1312, 404), (1312, 443), (1168, 443), (1168, 500), (1152, 506), (1150, 548), (1130, 550), (1128, 646),
     (974, 646), (974, 492), (1080, 492), (1080, 422)],                                    # upper street and plazuela
    [(0, 604), (126, 604), (130, 592), (155, 592), (151, 612),
     (160, 634), (190, 646), (240, 652), (330, 648), (1312, 646), (1312, 692), (848, 692), (848, 720), (801, 720),
     (801, 692), (262, 692), (254, 704), (252, 720), (192, 720), (188, 700), (150, 688), (118, 676), (92, 656),
     (52, 644), (0, 640)],                                                                 # street and the two alleys
]
# The neighbour's firewood, stacked across the gap beside the yard fence: the gap ended at a wall (Matt's flag 223).
# The coffee edge's pile; (x, y) is the middle of its foot.
FIREWOOD = ROOT / "art/painted/coffee_edge/chat_v1/layers/firewood.png"
FIREWOOD_AT = (143, 590)
# What stands on the walk: rectangles x0, y0, x1, y1 and the round bench.
STANDS = [(268, 270, 293, 281), (369, 270, 390, 281), (430, 350, 444, 359), (518, 350, 531, 359), (618, 350, 633, 359),
          (442, 340, 602, 349), (655, 335, 675, 344), (642, 300, 662, 326), (694, 340, 712, 350), (738, 366, 752, 374),
          (789, 366, 802, 374), (556, 366, 569, 374), (978, 410, 1000, 421), (1145, 400, 1200, 412), (690, 645, 705, 654),
          (1290, 645, 1303, 654)]
BENCH = [(967, 610), (978, 596), (1000, 588), (1022, 588), (1042, 596), (1053, 610), (1052, 632), (1035, 643), (985, 643),
         (968, 632)]
DOORSTEP = (538, 343, 570, 350)                         # in front of the home's door, between the chairs
FLIGHTS = {
    "yard_steps_west": [[515, 384], [557, 384], [557, 432], [515, 432]],
    "yard_steps_east": [[749, 384], [793, 384], [793, 432], [749, 432]],
    "coral_steps": [[932, 422], [987, 422], [987, 445], [932, 445]],
    "blue_steps": [[735, 468], [794, 468], [794, 652], [735, 652]],
}
SPAWNS = [
    {"id": "start", "at": [900, 672], "facing": "down"},
    {"id": "from_riverside_alley", "at": [825, 700], "facing": "up"},
    {"id": "from_riverside_path", "at": [222, 702], "facing": "up"},
    {"id": "from_upper", "at": [246, 28], "facing": "down"},
    {"id": "from_main_street_top", "at": [1294, 424], "facing": "left"},
    {"id": "from_main_street", "at": [1294, 672], "facing": "left"},
    {"id": "from_casa_teal", "at": [804, 360], "facing": "down"},
    {"id": "from_capilla", "at": [334, 290], "facing": "down"},
]
RIVERSIDE, MAIN = "vgb.screen.riverside_west_01", "vgb.screen.main_street_01"
EXITS = [
    {"id": "to_upper", "rect": {"x": 212, "y": 0, "w": 73, "h": 6}, "to": "vgb.screen.hillside_upper_01",
     "spawn": "from_lower"},
    {"id": "to_riverside_alley", "rect": {"x": 801, "y": 714, "w": 47, "h": 6}, "to": RIVERSIDE,
     "spawn": "from_hillside_alley"},
    {"id": "to_riverside_path", "rect": {"x": 192, "y": 714, "w": 60, "h": 6}, "to": RIVERSIDE,
     "spawn": "from_hillside_path"},
    {"id": "to_main_street_top", "rect": {"x": 1306, "y": 404, "w": 6, "h": 39}, "to": MAIN,
     "spawn": "from_hillside_top"},
    {"id": "to_main_street", "rect": {"x": 1306, "y": 646, "w": 6, "h": 46}, "to": MAIN, "spawn": "from_hillside"},
    {"id": "to_casa_teal", "rect": {"x": 791, "y": 345, "w": 26, "h": 6}, "to": "vgb.screen.casa_teal_01",
     "spawn": "from_street"},
    {"id": "to_capilla", "rect": {"x": 321, "y": 274, "w": 26, "h": 6}, "to": "vgb.screen.capilla_01",
     "spawn": "from_street"},
]
# Greener greens (greens.py): crowns that turn olive instead, and yellow things among the leaves that stay.
GREENS = {"olive": [(930, 434, 1110, 594), (370, 138, 442, 250), (836, -30, 966, 104), (1100, -30, 1215, 100)]}

def half(path: Path) -> np.ndarray:
    """2x layer to 1x: colour averaged over the pixels the layer has, alpha by majority."""
    a = np.asarray(Image.open(path).convert("RGBA")).astype(np.uint16)
    h, w = a.shape[0] // 2, a.shape[1] // 2
    a = a.reshape(h, 2, w, 2, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, 4, 4)
    on = a[..., 3] > 127
    n = on.sum(2)
    rgb = (a[..., :3] * on[..., None]).sum(2) / np.maximum(n, 1)[..., None]
    out = np.zeros((h, w, 4), np.uint8)
    keep = n >= 2
    out[keep, :3] = np.round(rgb[keep]).astype(np.uint8)
    out[keep, 3] = 255
    return out


def snap(a: np.ndarray, pal: np.ndarray) -> np.ndarray:
    out = a.copy()
    vis = a[..., 3] > 0
    if not vis.any():
        return out
    u, inv = np.unique(a[vis][:, :3], axis=0, return_inverse=True)
    lab, plab = _lab(u), _lab(pal)
    near = np.concatenate([((lab[i:i + 20000, None] - plab[None]) ** 2).sum(2).argmin(1)
                           for i in range(0, len(lab), 20000)])
    out[vis, :3] = pal[near][inv.reshape(-1)]
    return out


def box_mask(boxes) -> np.ndarray:
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] = True
    return m


def poly_mask(points) -> np.ndarray:
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon(points, fill=255)
    return np.asarray(im) > 0


def tidy(m: np.ndarray, hole: int, speck: int) -> np.ndarray:
    """Fills holes up to `hole` px (flower hearts, highlights) and drops loose bits under `speck` px."""
    for want, least in ((False, hole), (True, speck)):
        lab, _ = ndimage.label(m == want)
        size = np.bincount(lab.ravel())
        size[0] = least + 1
        m = m ^ (size <= least)[lab]
    return m


def leaves(a: np.ndarray) -> np.ndarray:
    r, g, b = (a[..., i].astype(int) for i in range(3))
    green = (g > r - 6) & (g > b + 14) | (g > 150) & (b < g * 0.5) & (r < g * 1.35)
    return a[..., 3:].any(-1) & (green | (r + g + b < 130))


def boughs(a: np.ndarray) -> np.ndarray:
    r, g, b = (a[..., i].astype(int) for i in range(3))
    return poly_mask(BOUGHS) & ((r > b * 1.5) & (r + g + b < 420) | (r + g + b < 190))


def roof_top(a: np.ndarray, dishes, tanks) -> np.ndarray:
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for box in dishes:
        d.ellipse(box, fill=255)
    for x0, y0, x1, y1 in tanks:                        # neck, shoulder, drum
        mid = (x0 + x1) // 2
        d.rectangle((mid - 8, y0, mid + 8, y0 + 9), fill=255)
        d.ellipse((x0, y0 + 6, x1, y0 + 32), fill=255)
        d.rectangle((x0, y0 + 18, x1, y1), fill=255)
    r, g, b = (a[..., i].astype(int) for i in range(3))
    iron = tidy((r + g + b < 330) & (r - b < 24) & (a[..., 3] > 0), 0, 4)
    return (np.asarray(im) > 0) | iron


def wire_of(a: np.ndarray) -> np.ndarray:
    """The lane wire alone: the darkest pixel of each column along its line."""
    m = np.zeros((H, W), bool)
    lum = a[..., :3].astype(int).sum(-1) + 999 * (a[..., 3] == 0)
    for (x0, y0), (x1, y1) in zip(LANE_WIRE, LANE_WIRE[1:]):
        for x in range(x0, x1 + 1):
            y = round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
            m[y - 2 + int(lum[y - 2:y + 3, x].argmin()), x] = True
    return m & (a[..., 3] > 0)


def over(dst: np.ndarray, src: np.ndarray, where: np.ndarray | None = None) -> None:
    m = src[..., 3] > 0
    if where is not None:
        m &= where
    dst[m] = src[m]


def section_palette(plan: dict, comp: np.ndarray, turned: np.ndarray) -> tuple[np.ndarray, list]:
    """The village's locked colours plus FREE of the painting's own, and the palette's ramps. turned = greener(comp, **GREENS)."""
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    locked_ramps = [r for r in village["ramps"] if r["group"] in LOCKED]
    locked = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in locked_ramps for c in r["colors"]])
    # near-equal colours counted together (5 bits a channel) so the fit stays small
    px = comp[..., :3].reshape(-1, 3)
    _, inv, cnt = np.unique(px >> 3, axis=0, return_inverse=True, return_counts=True)
    mean = np.stack([np.bincount(inv.reshape(-1), px[:, k]) for k in range(3)], 1) / cnt[:, None]
    free = fit_palette(np.round(mean).astype(int), cnt.astype(float), locked, FREE)
    free = refit(px, turned[..., :3].reshape(-1, 3), locked, free, fit_palette, _lab)
    pal = np.vstack([locked, free])
    ramps = [dict(r) for r in locked_ramps]
    lab = _lab(free)
    hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    by_hue = list(np.lexsort((lab[:, 0], hue)))
    for i in range(0, len(by_hue), 12):
        ramps.append({"group": "accent", "colors": [_hex(free[j]) for j in by_hue[i:i + 12]]})
    return pal, ramps


def write_plan(plan: dict, section: str, screen: str, size, palette: str, ramps: list, links: list) -> None:
    """The section and its palette in the world plan, replaced where they stand."""
    pentry = {"id": palette, "base": "vgb.palette.village", "ramps": ramps}
    ids = [p["id"] for p in plan["palettes"]]
    if palette in ids:
        plan["palettes"][ids.index(palette)] = pentry
    else:                                               # build_arrival.py keeps its own palette last
        plan["palettes"].insert(ids.index("vgb.palette.arrival"), pentry)
    entry = {"id": section, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 1,
             "links": links, "palette": palette, "tags": ["sandbox"],
             "screens": [{"id": screen, "origin": [0, 0], "size": list(size)}]}
    ids = [s["id"] for s in plan["sections"]]
    if section in ids:
        plan["sections"][ids.index(section)] = entry
    else:
        plan["sections"].append(entry)
    PLAN.write_text(_dump(plan), encoding="utf-8")


def main() -> None:
    order = [l.strip()[:-4] for l in (SRC / "STACK_ORDER.txt").read_text(encoding="utf-8").splitlines()
             if l.strip().endswith(".png") and " " not in l.strip()]
    layers = {n: half(SRC / f"{n}.png") for n in order}
    # the lamp in front of the pink house left a faint print of itself on the wall: the same wall, 20 rows down
    rose = layers["house_lower_rose"]
    rose[532:546, 679:694] = rose[552:566, 679:694]

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    comp = np.zeros((H, W, 4), np.uint8)
    for n in order:
        over(comp, layers[n])
    pal, ramps = section_palette(plan, comp, greener(comp, **GREENS))

    # cut the layers: ground, cut-outs, overhead
    ground = np.zeros((H, W, 4), np.uint8)
    top = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, np.ndarray] = {}
    bases: dict[str, int] = {}
    parts = {n: [(k, box_mask(b), base) for k, (l, b, base) in SPLIT.items() if l == n] for n in order}
    for n in order:
        raw = layers[n]
        a = snap(greener(raw, **GREENS), pal)
        above = np.arange(H)[:, None]
        if n == "overhead":
            box = box_mask([OVERHEAD_CROWN])
            over(top, a, box & tidy(leaves(raw) & box, 40, 12) | wire_of(raw))
            a[box | box_mask([(143, 205, 262, 245)])] = 0
        if n == TREE:
            a[(above < TREE_TOP) & ~tidy(leaves(raw) | boughs(raw), 40, 12)] = 0
        if n in ROOF_TOPS:
            edge, dishes, tanks = ROOF_TOPS[n]
            a[(above < edge) & ~roof_top(raw, dishes, tanks)] = 0
        for key, m, base in parts[n]:
            if n != "ground":
                piece = a.copy()
                piece[~m] = 0
                cut[key], bases[key] = piece, base
        if n == "wire_supports":
            a[parts[n][0][1]] = 0
        if n in CUTOUTS:
            cut[n], bases[n] = a, CUTOUTS[n]
            continue
        # painted into the ground, and onto any cut-out it lies over
        for c in cut.values():
            over(c, a, c[..., 3] > 0)
        over(ground, a)
        if n == "terrain_visible":
            for key, m, base in parts["ground"]:
                piece = ground.copy()
                piece[~m] = 0
                cut[key], bases[key] = piece, base
    assert ground[..., 3].min() == 255, "ground has holes"
    pile = Image.fromarray(half(FIREWOOD))
    pile = pile.crop(pile.getbbox())
    sheet = Image.new("RGBA", (W, H))
    sheet.paste(pile, (FIREWOOD_AT[0] - pile.width // 2, FIREWOOD_AT[1] - pile.height))
    cut["firewood"], bases["firewood"] = snap(np.array(sheet), pal), FIREWOOD_AT[1] - 1

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    Image.fromarray(top).save(OUT / "overhead.png")
    cutouts = []
    for n, a in cut.items():
        Image.fromarray(a).save(OUT / f"{n}.png")
        cutouts.append({"image": f"{REL}/{n}.png", "base_y": bases[n]})
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))

    walk_im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(walk_im)
    for poly in WALK:
        d.polygon(poly, fill=255)
    for x0, y0, x1, y1 in STANDS:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=0)
    d.polygon(BENCH, fill=0)
    d.rectangle((DOORSTEP[0], DOORSTEP[1], DOORSTEP[2] - 1, DOORSTEP[3] - 1), fill=255)
    walk_rects = rects(np.asarray(walk_im) > 0)

    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png", "overhead": f"{REL}/overhead.png", "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk_rects],
        "stairs": [{"id": k, "area": v} for k, v in FLIGHTS.items()],
        "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "hillside_lower")["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps,
               ["vgb.section.riverside_west", "vgb.section.main_street", "vgb.section.hillside_upper",
                "vgb.section.casa_teal", "vgb.section.capilla"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk_rects))


if __name__ == "__main__":
    main()
