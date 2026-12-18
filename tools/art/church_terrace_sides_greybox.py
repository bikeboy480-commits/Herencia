"""Church terrace v5 grey-box (gate 1, 2026-12-17): church and atrio kept, both sides redesigned.

Matt's direction: drop the straight west stair and make the west a walled church garden (huerto) entered through a
gate; make the east climb meander (switchback ramps, short stair flights, landings) and let the section grow taller
than one screen, so the look-out stays out of sight until the last turn.

New section 1104 x 928. The kept painting (Chat v1 layers: church + atrio + square strip) sits at (160, 192).
Everything new is drawn as muted grey-box shapes in screen space (game camera, yaw 0: a box shows its top and its
front face; front face height = object height in px, 26 px per metre).

Writes:
  - guide images to <outdir> (labelled 2x, plain 1x, walk/stairs overlay)
  - with --wire: the grey-box as the live section (assets + content/village_greybox/painted/church_terrace.json)
    so it can be walked in game. Review only; the painted build (build_church_terrace.py) replaces it.

    python tools/art/church_terrace_sides_greybox.py <outdir> [--wire]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/church_terrace/chat_v1"
sys.path.insert(0, str(Path(__file__).parent))
from build_church_terrace import _dump, rects  # noqa: E402

W, H = 1104, 928
OX, OY = 160, 192                       # kept painting offset
OLD_W, OLD_H = 688, 736

# ---------------------------------------------------------------- kept painting
KEEP_CUTS = {  # atrio cut-outs that stay (people walk behind them)
    "parish-church-locked", "atrio-flowering-hedge", "atrio-west-bench", "atrial-cross-votive-shrine",
    "flower-candle-vendor-stall", "tamales-atole-cart", "atrio-blue-ceramic-fern", "red-parked-motorcycle",
    "atrio-front-bench", "front-atrio-wall-west", "front-atrio-wall-east", "entrance-pier-west", "entrance-pier-east",
    "west-atrio-boundary-wall",
}


def kept_layers():
    place = json.loads((SRC / "placement.json").read_text())
    whole = Image.new("RGBA", (OLD_W, OLD_H), (0, 0, 0, 0))
    cuts = []
    for layer in sorted(place["layers"], key=lambda l: l["z"]):
        if layer["id"] == "overhead":
            continue
        im = Image.open(SRC / "layers" / Path(layer["file"]).name).convert("RGBA")
        x, y = layer["x"] // 2, layer["y"] // 2
        whole.alpha_composite(im, (x, y))
        if layer["id"] in KEEP_CUTS:
            cuts.append((layer["id"], im, x, y, layer["base_y"] // 2))
    church = next(c for c in cuts if c[0] == "parish-church-locked")
    a = np.array(whole)
    yy, xx = np.mgrid[0:OLD_H, 0:OLD_W]
    keep = ((yy >= 522) & (xx < 598)) | (yy >= 556)
    ca = np.zeros((OLD_H, OLD_W), bool)
    ca[church[3]:church[3] + church[1].height, church[2]:church[2] + church[1].width] = np.array(church[1])[:, :, 3] > 0
    keep |= ca
    a[~keep] = 0
    return Image.fromarray(a), cuts, keep


# ---------------------------------------------------------------- grey-box palette (muted, colour-coded)
C = {
    "sky": (200, 212, 222), "hill_far": (160, 172, 166), "hill": (132, 148, 128), "slope": (120, 134, 112),
    "pave": (190, 184, 176), "ramp": (176, 170, 162), "stair": (164, 158, 150), "landing": (196, 190, 180),
    "mirador": (204, 196, 186), "garden": (128, 146, 112), "gravel": (186, 178, 160), "soil": (132, 116, 98),
    "wall": (172, 166, 160), "wall_f": (146, 140, 134), "roof": (168, 136, 124), "roof_f": (140, 112, 102),
    "house": (184, 178, 172), "house_f": (160, 154, 148), "tree": (108, 132, 96), "trunk": (100, 88, 78),
    "bush": (116, 138, 100), "flower": (176, 128, 150), "wood": (150, 130, 112), "stone": (180, 176, 170),
    "water": (150, 176, 196), "lamp": (90, 90, 96), "people": (210, 90, 80),
}


def shade(c, k):
    return tuple(int(min(255, v * k)) for v in c)


img = Image.new("RGBA", (W, H), C["sky"] + (255,))
d = ImageDraw.Draw(img)
labels: list[tuple[str, int, int, tuple]] = []   # text, x, y (1x), colour
objects: list[dict] = []                          # tall things: own cut-out, drawn in base order

# ---------------------------------------------------------------- backdrop (not walked)
d.rectangle([0, 60, W, 130], fill=C["hill_far"])
d.polygon([(0, 130), (W, 110), (W, 220), (0, 230)], fill=C["hill"])
d.polygon([(0, 230), (W, 220), (W, H), (0, H)], fill=C["slope"])
labels.append(("far hills + cloud forest", 300, 90, (255, 255, 255)))
# village houses climbing the hill, top left (not walked)
for x0, y0, w, h in ((0, 150, 70, 60), (78, 130, 80, 64), (0, 250, 96, 70), (110, 230, 90, 70), (196, 170, 60, 50),
                     (0, 340, 120, 80), (130, 330, 110, 80)):
    d.rectangle([x0, y0 + h * 0.45, x0 + w, y0 + h], fill=C["house_f"])
    d.rectangle([x0 - 4, y0, x0 + w + 4, y0 + h * 0.45], fill=C["roof"])
labels.append(("village houses climb the hill", 120, 210, (255, 255, 255)))
# rectory roof + trees behind the church (mostly hidden)
d.rectangle([300, 230, 470, 300], fill=C["house_f"])
d.rectangle([294, 200, 476, 236], fill=C["roof"])
for cx, cy, r in ((520, 250, 40), (600, 240, 46), (690, 200, 40), (780, 170, 44), (230, 120, 36), (480, 150, 40)):
    d.ellipse([cx - r, cy - r * 1.1, cx + r, cy + r * 1.1], fill=C["tree"])

# ---------------------------------------------------------------- terraces (drawn back to front)


def slab(name, pts, mat, drop=0, face="wall_f", stairs=None, label=None):
    """Walked surface (screen polygon) + its front face (retaining wall) `drop` px tall under the front edge."""
    if drop:
        bl, br = pts[3], pts[2]
        d.polygon([bl, br, (br[0], br[1] + drop), (bl[0], bl[1] + drop)], fill=C[face])
        d.line([bl, br], fill=shade(C[face], 0.8), width=1)
    d.polygon(pts, fill=C[mat])
    if stairs:  # riser lines every `stairs` px across the flight
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)) + stairs, int(max(ys)), stairs):
            d.line([(min(xs), y), (max(xs) - 1, y)], fill=shade(C[mat], 0.72))
    if label:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        labels.append((label, int(sum(xs) / len(xs)), int(sum(ys) / len(ys)), (255, 255, 255)))


# east: slope plantings between the bends (painted ground, not walked)
d.polygon([(600, 300), (W, 280), (W, 700), (760, 700), (760, 560), (600, 440)], fill=C["slope"])


def catmull(pts, step=3.0):
    """Smooth path through the points: samples (x, y, t) where t is the control index (fractional)."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[j], float) for j in (i - 1, i, i + 1, i + 2))
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for k in range(n):
            u = k / n
            q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
            out.append((q[0], q[1], i - 1 + u))
    out.append((*pts[-1], len(pts) - 1))
    return out


def band(samples, half):
    """Left/right edge points of a path `half` px either side of the centre line."""
    L_, R_ = [], []
    for i, (x, y, _) in enumerate(samples):
        a = samples[max(0, i - 1)]
        b = samples[min(len(samples) - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        n = (tx * tx + ty * ty) ** 0.5 or 1
        nx, ny = -ty / n, tx / n
        L_.append((x + nx * half, y + ny * half))
        R_.append((x - nx * half, y - ny * half))
    return L_, R_


# THE CLIMB: one winding cobbled path, two hairpin bends, no corners (Matt 15:07Z: curves, not angles)
CLIMB = [(812, 722), (812, 690), (822, 656), (860, 628), (940, 606), (1020, 586), (1064, 562), (1080, 530),
         (1066, 498), (1030, 480), (960, 470), (880, 462), (800, 452), (748, 436), (722, 410), (722, 378),
         (740, 352), (780, 334), (850, 318), (910, 300), (952, 280)]
CLIMB_STAIRS = [(0, 2.2), (6.2, 8.6), (13.3, 16.2)]   # control-index ranges built as steps
HALF = 22
climb = catmull(CLIMB)
cl, cr = band(climb, HALF)
MIRADOR = (988, 262, 106, 54)   # round look-out: centre x, y, radii
mx, my, mrx, mry = MIRADOR
mir_pts = [(mx + mrx * np.cos(a), my + mry * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 64, endpoint=False)]
arc = [(mx + mrx * np.cos(a), my + mry * np.sin(a)) for a in np.linspace(0, np.pi, 32)]
d.polygon(arc + [(x, y + 50) for x, y in reversed(arc)], fill=C["wall_f"])   # round retaining wall
d.polygon(mir_pts, fill=C["mirador"])


def in_stairs(t):
    return any(a <= t <= b for a, b in CLIMB_STAIRS)


for i in range(len(climb) - 2, -1, -1):  # from the top down, so lower legs cover the faces of higher ones
    l0, l1, r0, r1 = cl[i], cl[i + 1], cr[i], cr[i + 1]
    front = (l0, l1) if (l0[1] + l1[1]) > (r0[1] + r1[1]) else (r0, r1)
    drop = 30
    d.polygon([front[0], front[1], (front[1][0], front[1][1] + drop), (front[0][0], front[0][1] + drop)],
              fill=C["wall_f"])
for i in range(len(climb) - 2, -1, -1):
    l0, l1, r0, r1 = cl[i], cl[i + 1], cr[i], cr[i + 1]
    st = in_stairs(climb[i][2])
    d.polygon([l0, l1, r1, r0], fill=C["stair" if st else "ramp"])
    front = (l0, l1) if (l0[1] + l1[1]) > (r0[1] + r1[1]) else (r0, r1)
    d.line(front, fill=C["wall"], width=4)                    # low parapet on the downhill edge
    if st and i % 3 == 0:
        d.line([l0, r0], fill=shade(C["stair"], 0.7))         # step nosing across the path
d.polygon(mir_pts, outline=C["wall"], fill=None)
d.rectangle([752, 712, 848, 752], fill=C["pave"])  # atrio paving reaches the old stair foot
# below R2: roofs of the houses that front the square (not walked)
for x0, x1, y0 in ((848, 980, 700), (980, 1104, 690)):
    d.rectangle([x0, y0, x1, 840], fill=C["roof"])
    d.line([(x0, y0), (x0, 840)], fill=C["roof_f"])
    d.rectangle([x0, 840, x1, 896], fill=C["house_f"])
labels.append(("roofs of houses on the square", 976, 780, (255, 255, 255)))
d.rectangle([848, 896, W, H], fill=(150, 146, 140))  # square ground continues (painted from the square)

# west: walled church garden at atrio level, entered through a gate from the atrio's north-west corner
d.rectangle([0, 420, 262, 444], fill=C["wall"])          # north wall top
d.rectangle([0, 444, 262, 460], fill=C["wall_f"])        # north wall face (seen from the garden)
slab("garden", [(6, 460), (262, 460), (262, 712), (6, 712)], "garden")
GARDEN_WALK = [(216, 716), (224, 664), (206, 604), (222, 546), (196, 506), (130, 492), (60, 496)]
gw = catmull(GARDEN_WALK)
gl, gr = band(gw, 12)
for i in range(len(gw) - 1):                              # winding gravel walk gate -> arbour
    d.polygon([gl[i], gl[i + 1], gr[i + 1], gr[i]], fill=C["gravel"])
# neighbour house roofs west of the atrio, below the garden (not walked)
d.rectangle([0, 724, 158, 880], fill=C["roof"])
d.rectangle([0, 880, 158, 928], fill=C["house_f"])
labels.append(("neighbour roof", 78, 800, (255, 255, 255)))

# ---------------------------------------------------------------- objects (tall things, own cut-outs)


def obj(name, x0, x1, y_back, y_front, h, top, front, kind="box"):
    objects.append(dict(name=name, kind=kind, x0=x0, x1=x1, yb=y_back, yf=y_front, h=h, top=top, front=front))


def tree(name, x, y, trunk, r, col=None):
    objects.append(dict(name=name, kind="tree", x=x, y=y, trunk=trunk, r=r, col=col or C["tree"]))


def wall(name, x0, x1, y, h, thick=6):
    obj(name, x0, x1, y - thick, y, h, C["wall"], C["wall_f"])


# garden: south wall with the gate, beds, fruit trees, pila, arbour with a bench (conversation spot)
wall("garden wall (south)", 0, 192, 716, 34)
wall("garden wall (south)", 240, 262, 716, 34)
obj("gate pier", 186, 196, 708, 718, 52, C["stone"], shade(C["stone"], 0.85))
obj("gate pier", 236, 246, 708, 718, 52, C["stone"], shade(C["stone"], 0.85))
wall("garden wall (west)", 0, 8, 712, 34, thick=252)
obj("raised bed", 26, 96, 560, 630, 8, C["soil"], shade(C["soil"], 0.8))
obj("raised bed", 110, 180, 560, 630, 8, C["soil"], shade(C["soil"], 0.8))
obj("raised bed", 26, 96, 648, 690, 8, C["soil"], shade(C["soil"], 0.8))
obj("pila (stone basin)", 120, 170, 652, 684, 18, C["water"], C["stone"])
tree("orange", 60, 536, 30, 26)
tree("lime", 150, 536, 26, 22)
tree("avocado", 40, 704, 44, 30)
obj("arbour (vine on posts)", 20, 196, 462, 500, 56, (120, 150, 100), (90, 84, 76), kind="canopy")
obj("bench under the arbour", 70, 140, 482, 492, 14, C["wood"], shade(C["wood"], 0.8))
tree("bougainvillea on the wall", 236, 450, 24, 18, C["flower"])
# east climb: lamps, a shade tree inside the first bend, bench, wall shrine on the second bend
obj("lamp", 846, 852, 606, 610, 70, C["lamp"], C["lamp"])
tree("jacaranda (inside the first bend)", 1004, 548, 30, 28, (150, 140, 186))
obj("bench (first bend)", 1000, 1044, 452, 458, 14, C["wood"], shade(C["wood"], 0.8))
obj("nicho (wall shrine, second bend)", 688, 708, 416, 422, 40, C["stone"], (196, 170, 120))
tree("bougainvillea", 696, 356, 26, 20, C["flower"])
obj("lamp", 860, 864, 294, 298, 70, C["lamp"], C["lamp"])
# mirador: round balustrade on the view side, big tree, bench facing out, pots
for a0 in np.linspace(np.pi, 2 * np.pi, 9)[:-1]:
    a1 = a0 + np.pi / 8
    xa, xb = mx + mrx * np.cos(a0), mx + mrx * np.cos(a1)
    ya = my + mry * np.sin((a0 + a1) / 2)
    wall("balustrade", int(min(xa, xb)), int(max(xa, xb)) + 1, int(ya) + 3, 20)
tree("big shade tree (old look-out tree)", 1050, 268, 64, 52, (112, 138, 92))
obj("bench facing the view", 930, 980, 226, 232, 14, C["wood"], shade(C["wood"], 0.8))
obj("pot", 900, 916, 236, 244, 16, C["flower"], (170, 110, 90))
obj("pot", 1066, 1082, 236, 244, 16, C["flower"], (170, 110, 90))

# ---------------------------------------------------------------- walk data (section coords)
def climb_mask(half, stairs_only=False):
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    for i in range(len(climb) - 1):
        if stairs_only and not in_stairs(climb[i][2]):
            continue
        ql, qr = band(climb, half)
        md.polygon([ql[i], ql[i + 1], qr[i + 1], qr[i]], fill=255)
    if not stairs_only:
        md.ellipse([mx - mrx + 8, my - mry + 26, mx + mrx - 8, my + mry - 6], fill=255)  # balustrade + feet room
    return np.asarray(m) > 127


CLIMB_WALK = rects(climb_mask(HALF - 4))            # the path less its parapets, as 4 px rects
STAIRS = [("stairs", r) for r in rects(climb_mask(HALF - 4, stairs_only=True))]  # slow zones (step 4)
SPAWNS = [
    {"id": "from_square", "at": [324 + OX, 712 + OY], "facing": "up"},
    {"id": "from_church", "at": [327 + OX, 532 + OY], "facing": "down"},
]
EXITS = [
    {"id": "to_square", "rect": {"x": 236 + OX, "y": 728 + OY, "w": 178, "h": 8}, "to": "vgb.screen.square_02",
     "spawn": "from_church"},
    {"id": "to_church", "rect": {"x": 300 + OX, "y": 520 + OY, "w": 54, "h": 6}, "to": "vgb.screen.church_01",
     "spawn": "from_square"},
]
NEW_WALK = [  # polygons, pixel centres inclusive
    [(198, 694), (234, 694), (234, 716), (198, 716)],                      # garden gate
    [(14, 500), (254, 500), (254, 704), (14, 704)],                        # garden floor
    [(198, 470), (234, 470), (234, 500), (198, 500)],                      # walk to the arbour
    [(28, 494), (196, 494), (196, 500), (28, 500)],                        # in front of the arbour bench
]
SOLIDS = [  # garden things you walk round (x, y, w, h)
    (26, 560, 70, 70), (110, 560, 70, 70), (26, 648, 70, 42), (120, 652, 50, 32), (54, 528, 12, 10),
    (144, 528, 12, 10), (34, 696, 12, 10),
]


def old_walk():
    """The atrio's walk rects from the painted build (old rows >= 520), moved into the new canvas."""
    doc = json.loads((ROOT / "content/village_greybox/painted/church_terrace.json").read_text())
    out = []
    for g in doc["screens"][0]["ground"]:
        xs = [p[0] for p in g]
        ys = [p[1] for p in g]
        if min(ys) >= 520 and min(ys) < 2000:
            out.append([(x + OX, y + OY) for x, y in g])
    return out


# ---------------------------------------------------------------- render
def draw_object(dd: ImageDraw.ImageDraw, o: dict):
    if o["kind"] == "tree":
        x, y, t, r = o["x"], o["y"], o["trunk"], o["r"]
        dd.rectangle([x - 3, y - t, x + 3, y], fill=C["trunk"])
        cy = y - t - r * 0.6
        dd.ellipse([x - r, cy - r, x + r, cy + r], fill=o["col"], outline=shade(o["col"], 0.7))
        dd.ellipse([x - r * 0.6, cy - r * 0.8, x + r * 0.2, cy - r * 0.1], fill=shade(o["col"], 1.12))
        return
    x0, x1, yb, yf, h = o["x0"], o["x1"], o["yb"], o["yf"], o["h"]
    if o["kind"] == "canopy":  # vine roof on posts: you see through to the bench
        for px in (x0, x1 - 4, (x0 + x1) // 2):
            dd.rectangle([px, yf - h, px + 3, yf], fill=o["front"])
        dd.rectangle([x0 - 4, yb - h, x1 + 3, yf - h + 6], fill=o["top"], outline=shade(o["top"], 0.75))
        return
    dd.rectangle([x0, yb - h, x1 - 1, yf - h], fill=o["top"], outline=shade(o["top"], 0.75))
    dd.rectangle([x0, yf - h, x1 - 1, yf], fill=o["front"], outline=shade(o["front"], 0.75))


def base_of(o):
    return o["y"] if o["kind"] == "tree" else o["yf"]


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
    except OSError:
        return ImageFont.load_default()


def main():
    outdir = Path(sys.argv[1])
    wire = "--wire" in sys.argv
    outdir.mkdir(parents=True, exist_ok=True)
    kept, cuts, _ = kept_layers()
    ground = img.copy()
    ground.alpha_composite(kept, (OX, OY))

    # full picture: ground + objects + kept cut-outs, in base order
    full = ground.copy()
    items = [("obj", base_of(o), o) for o in objects] + [("cut", c[4] + OY, c) for c in cuts]
    for kind, _, it in sorted(items, key=lambda t: t[1]):
        if kind == "obj":
            draw_object(ImageDraw.Draw(full), it)
        else:
            full.alpha_composite(it[1], (it[2] + OX, it[3] + OY))
    full.save(outdir / "terrace-v5-greybox-1x.png")

    walk = old_walk() + NEW_WALK + [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in CLIMB_WALK]
    # walk + stairs overlay
    S = 2
    ov = full.resize((W * S, H * S), Image.NEAREST)
    dd = ImageDraw.Draw(ov, "RGBA")
    for g in walk:
        dd.polygon([(x * S, y * S) for x, y in g], fill=(80, 255, 140, 60))
    for name, (x0, y0, x1, y1) in STAIRS:
        dd.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], outline=(255, 200, 40, 255), width=3)
    ov.save(outdir / "terrace-v5-walk-2x.png")

    # labelled guide
    lab = full.resize((W * S, H * S), Image.NEAREST)
    dd = ImageDraw.Draw(lab, "RGBA")
    f, fb = font(15), font(20)

    def text(s, x, y, col=(255, 255, 255), fnt=f):
        tw = dd.textlength(s, font=fnt)
        dd.text((x * S - tw / 2, y * S - 10), s, fill=col, font=fnt, stroke_width=3, stroke_fill=(0, 0, 0))

    route = [(484, 712), (812, 712)] + [(x, y) for x, y, _ in climb] + [(985, 250)]
    dd.line([(x * S, y * S) for x, y in route], fill=(255, 220, 60, 230), width=4)
    for i, (x, y) in enumerate(route[1:], 1):
        pass
    yel = (255, 230, 60)
    text("KEPT: church + atrio (Chat painting, unchanged)", 480, 760, yel, fb)
    text("1  steps up out of the atrio corner", 930, 700, yel)
    text("2  path winds east (lamp)", 940, 646, yel)
    text("3  first hairpin: steps, jacaranda, bench", 950, 600, yel)
    text("4  long winding stretch back west, over the sacristy roof", 830, 508, yel)
    text("5  second hairpin: steps beside the dome, wall shrine", 640, 392, yel)
    text("6  last curve up to the look-out", 830, 352, yel)
    text("MIRADOR, round (out of sight until the last turn)", 960, 196, yel, fb)
    text("big tree, bench facing the view, pots", 990, 330, (255, 255, 255))
    text("CHURCH GARDEN (huerto)", 130, 440, (140, 255, 160), fb)
    text("gate from the atrio", 216, 734, (140, 255, 160))
    text("fruit trees, beds, pila", 110, 600, (255, 255, 255))
    text("arbour + bench: quiet talk spot", 110, 512, (255, 255, 255))
    text("dead end", 60, 680, (255, 255, 255))
    for s_, x, y, col in labels:
        text(s_, x, y, col)
    dd.text((12, H * S - 60), "yellow line = route  |  coloured = kept painting  |  grey/muted = new, for Chat to paint",
            fill=(255, 255, 255), font=f, stroke_width=3, stroke_fill=(0, 0, 0))
    lab.save(outdir / "terrace-v5-guide-labelled-2x.png")

    layout = dict(note="Section 1104x928 screen coords. Kept Chat v1 painting at (160,192).", size=[W, H],
                  offset_kept=[OX, OY], walk=[[list(p) for p in g] for g in walk], stairs=STAIRS,
                  solids=SOLIDS, objects=objects, spawns=SPAWNS, exits=EXITS)
    (outdir / "layout.json").write_text(json.dumps(layout, indent=1))
    length = int(sum(np.hypot(climb[i + 1][0] - climb[i][0], climb[i + 1][1] - climb[i][1]) for i in range(len(climb) - 1)))
    print("ok objects", len(objects), "walk polys", len(walk), "climb px", length, "stair rects", len(STAIRS))

    if wire:
        wire_section(ground, cuts, walk)


def wire_section(ground: Image.Image, cuts, walk):
    out = ROOT / "content/village_greybox/assets/painted/church_terrace"
    rel = "assets/painted/church_terrace"
    for p in out.glob("*.png"):
        p.unlink()
    ground.convert("RGBA").save(out / "ground.png")
    cutouts = []
    for lid, im, x, y, base in cuts:
        full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        full.alpha_composite(im, (x + OX, y + OY))
        name = lid.replace("-", "_")
        full.save(out / f"{name}.png")
        cutouts.append({"image": f"{rel}/{name}.png", "base_y": base + OY})
    for i, o in enumerate(objects):
        full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_object(ImageDraw.Draw(full), o)
        name = f"gb_{i:02d}"
        full.save(out / f"{name}.png")
        cutouts.append({"image": f"{rel}/{name}.png", "base_y": int(base_of(o))})
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))
    screen = {
        "id": "vgb.screen.church_terrace_01", "section": "vgb.section.church_terrace", "origin": [0, 0],
        "size": [W, H], "image": f"{rel}/ground.png", "cutouts": cutouts,
        "ground": [[list(p) for p in g] for g in walk],
        "solids": [{"x": x, "y": y, "w": w, "h": h} for x, y, w, h in SOLIDS],
        "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    (ROOT / "content/village_greybox/painted/church_terrace.json").write_text(_dump(doc), encoding="utf-8")
    plan_path = ROOT / "content/village_greybox/world_plan/main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    for sec in plan["sections"]:
        if sec["id"] == "vgb.section.church_terrace":
            sec["screens"] = [{"id": "vgb.screen.church_terrace_01", "origin": [0, 0], "size": [W, H]}]
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print("wired grey-box section", len(cutouts), "cut-outs")


if __name__ == "__main__":
    main()
