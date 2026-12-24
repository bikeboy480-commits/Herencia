"""Coffee edge (loop B), east side of the village: Blender guide at the game camera.

python tools/art/coffee_blender.py [--samples=20] [--scale=2] OUTDIR

Window x 2000..3312, y 368..1200 (square canvas px). Layout source: village model draft 2 (approved 2026-12-18): loop B,
the corn mill (molino), the coffee mill (beneficio) and its drying patio.

One road goes round: in from the square's east street, up through the coffee, round a bend, down past the coffee mill and
back along the lower street to main street. Houses keep right angles and look different ways (Matt 2026-12-22).

Levels: square 0, road +2.8 at the farmhouse, patio +0.35, lower street 0. Paving fades to dirt going east.

Ways in and out:
  left edge    the square's east street (y about 828), main street's top road (y about 1116)
  bottom edge  path to the log steps by the school (x about 2769)
  top edge     path to the look-out and the cemetery (x about 2740), closed until they exist

Writes OUTDIR/coffee.blend, -model-2x.png, -marks.json and -walk.json (read by layout_sheet.py).
"""
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, Scene, frame, plan  # noqa: E402
from hillside_kit import fade, lamp, samples, steps, way_colour  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
WINDOW = (2000, 368, 3312, 1200)
S = Scene(); FOOT = []; YARDS = {}
rng = np.random.default_rng(11)
CONC, WIRE, PLANK = (190, 188, 180), (150, 158, 156), (140, 104, 72)
COFFEE, COFFEE2, CHERRY = (52, 96, 54), (62, 108, 58), (186, 52, 44)
PAD_H = 0.35


def wp(x, y, h, w):
    """Way point given on the screen."""
    return (*plan(x, y, h), h, w)


UPPER = [wp(*q) for q in [(1960, 828, 0, 9.2), (2060, 828, 0, 7.6), (2150, 826, 0.05, 5.4), (2260, 818, 0.3, 4.2), (2400, 790, 1.0, 3.6), (2560, 740, 1.6, 3.2),
                          (2720, 690, 2.1, 3.0), (2880, 652, 2.5, 3.0), (3020, 640, 2.8, 3.0), (3140, 670, 2.7, 3.0), (3215, 750, 2.2, 3.0)]]
LOWER = [wp(*q) for q in [(3215, 750, 2.2, 3.0), (3205, 840, 1.6, 3.0), (3110, 920, 1.1, 3.0), (2960, 980, 0.8, 3.2), (2780, 1030, 0.5, 3.4), (2600, 1062, 0.3, 3.6),
                          (2400, 1088, 0.15, 3.8), (2200, 1106, 0.0, 4.2), (2100, 1114, -0.05, 4.4), (1960, 1116, -0.1, 4.4)]]
LU, LL = samples(UPPER), samples(LOWER)


def edge(line, x_max):
    """Centre line of a road as functions of X, for the ground between the two roads."""
    q = line[line[:, 0] < x_max]; q = q[np.argsort(q[:, 0])]
    return lambda X: (np.interp(X, q[:, 0], q[:, 1]), np.interp(X, q[:, 0], q[:, 2]))


UP, LO = edge(LU, 121.5), edge(LL, 121.5)


def base(X, Y):
    """The hillside before roads are cut into it."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    (yu, hu), (yl, hl) = UP(X), LO(X); d = Y - yu; t = np.clip((d - 7.5) / 1.8, 0, 1)
    north = hu + 0.12 * d + 1.2 * t * t * (3 - 2 * t)                       # a natural step in the slope, 8 m above the road
    mid = hl + (hu - hl) * np.clip((Y - yl) / np.maximum(yu - yl, 0.1), 0, 1)
    k = np.clip((X - 102.5) / 2, 0, 1); d = yl - Y                          # school side: drops to its yard, stays up at the log steps
    south = hl + np.interp(d, [0, 3, 6.5, 9.5], [0, 0, -0.5, -2.2]) * (1 - k) + np.interp(d, [0, 12], [0, -0.35]) * k
    return np.where(Y > yu, north, np.where(Y > yl, mid, south))


def at(x, y, w):
    """Way point on the hillside at a screen point."""
    X = x / 26; ys = np.linspace(-100, -30, 7001); h = base(np.full(7001, X), ys)
    i = int(np.abs(-13 * ys - 26 * h - y).argmin()); return (X, float(ys[i]), float(h[i]), w)


FLIGHT_X = (105.7, 107.1); YA, HA = at(2766, 588, 1)[1:3]; YB, HB = at(2766, 520, 1)[1:3]
WAYS = {
    'upper_road': LU, 'lower_road': LL,
    'lookout_foot': samples([at(2800, 668, 1.8), at(2780, 625, 1.7), (106.4, YA, HA, 1.6)]),
    'lookout_path': samples([(106.4, YB, HB, 1.6), at(2752, 440, 1.6), at(2740, 372, 1.6), at(2738, 345, 1.6)]),
    'coffee_trail': samples([at(2326, 806, 1.6), at(2338, 700, 1.4), at(2408, 610, 1.4), at(2520, 560, 1.4), at(2600, 500, 1.4), at(2690, 478, 1.4), at(2752, 462, 1.5)]),
    'school_path': samples([at(2775, 1032, 2.0), at(2772, 1090, 1.8), at(2769, 1150, 1.6), at(2769, 1215, 1.6)]),
    'patio_top': samples([at(2540, 744, 1.6), (97.8, -63.4, 1.5, 1.5), (97.8, -64.9, 1.45, 1.5)]),
    'nursery_way': samples([at(3205, 800, 1.8), at(3140, 815, 1.7), at(3095, 815, 1.7)]),
    'plank_door': samples([at(3180, 868, 1.8), at(3190, 930, 1.8)]),
}
STEPS = dict(patio_steps=(97.1, 98.5, -64.9, -68.6, 1.45, PAD_H, 6), lookout_steps=(*FLIGHT_X, YB, YA, HB, HA, 9))
PATIO, MILL_YARD = [(89, -77.6), (102.9, -77.6), (102.9, -68.4), (89, -68.4)], [(101.4, -79.6), (112.8, -78.4), (112.8, -74.5), (101.4, -74.5)]
YARDS.update(patio=dict(poly=PATIO, h=PAD_H), mill_yard=dict(poly=MILL_YARD, h=PAD_H))


def near(X, Y, line):
    """Distance past the edge of a way, and the way's height there."""
    best = np.full(np.shape(X), 1e9); h = np.zeros(np.shape(X))
    for q in line[::2]:
        d = np.hypot(X - q[0], Y - q[1]) - q[3] / 2; m = d < best; best[m] = d[m]; h[m] = q[2]
    return best, h


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); h = base(X, Y)
    pad = (X > 88.6) & (X < 113) & (Y > -78.4) & (Y < -66.4); h = np.where(pad, PAD_H, h)
    for x0, x1, y0, y1, hp in PADS:                                         # house plots are dug level
        k = np.clip(1 - np.maximum.reduce([x0 - X, X - x1, y0 - Y, Y - y1]) / 0.6, 0, 1); h = h * (1 - k) + hp * k
    for name, line in WAYS.items():
        d, hw = near(X, Y, line); k = np.clip(1 - d / 0.9, 0, 1)
        if name in ('nursery_way', 'plank_door', 'patio_top'):
            k = np.where(pad, 0, k)
        if name == 'coffee_trail':                                          # stays off the side house's plot
            k = np.where((X < 89.3) & (Y > -58.4) & (Y < -51.4), 0, k)
        h = h * (1 - k) + hw * k
    for x0, x1, yt, yf, _, hf, _ in STEPS.values():
        h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), hf - 0.4, h)
    return h


SOIL = []
PADS = [(76, 83.4, -60, -50.4, 0.0), (83.4, 89.3, -60, -51.4, 0.12), (76, 88.8, -84, -76, 0.0)]


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float); c = np.tile(np.array((112, 142, 80), float), (len(X), 1))
    yu, _ = UP(X); c[(Y > yu) & (X > 91) & (X < 124)] = (130, 122, 82)      # leaf litter under the coffee
    way = way_colour(-((X - 77) * 1.25 + 8))
    for poly in SOIL:
        x0, x1, y0, y1 = poly; c[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = COL['yard']
    for name, line in WAYS.items():
        d, _ = near(X, Y, line); m = d < 0; c[m] = way[m] if 'road' in name else COL['path']
    c[(X > 101.4) & (X < 112.8) & (Y > -79) & (Y < -74.5)] = COL['yard']
    c[(X > 89) & (X < 102.9) & (Y > -77.6) & (Y < -68.4)] = CONC
    c[(X < 84) & (Y > -56.9 - 2.2) & (Y < -56.6)] = (226, 218, 200); c[(X < 81) & (Y > -84) & (Y < -81.4)] = (226, 218, 200)      # sidewalks from the square and main street
    return c


SOIL += [(83, 90, -60.4, -57), (110.6, 119, -54.4, -52), (112.6, 119.6, -68, -60.6), (119.4, 127, -86, -77.6), (84, 89, -84, -73), (108, 113.6, -85.2, -79)]
S.terrain(ground, colour, 75.5, 129.5, -99, -30, res=0.14, steep_dz=0.24)


# ------------------------------------------------------------------ helpers
def block(name, x0, x1, y0, y1, h, top):
    FOOT.append(dict(name=name, x=[x0, x1], y=[y0, y1], poly=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h=h, top=top))


def house(name, x, y, face, w, dep, h, hgt, col, roof, door_u=0.0, shop=False, tinaco=False, walk=1.6):
    """face: 'front' to the camera, 'left' or 'right' for a sideways house, 'back'. (x, y): middle of the camera side."""
    F = dict(front=(0, -1), left=(-1, 0), right=(1, 0), back=(0, 1))[face]
    O = dict(front=(x, y), left=(x - dep / 2, y + w / 2), right=(x + dep / 2, y + w / 2), back=(x, y + dep))[face]
    P = S.house(O, F, w, dep, h, hgt, col, roof, shop=shop, door_u=door_u, sink=3)
    hx, hy = (w / 2, dep) if face in ('front', 'back') else (dep / 2, w); top = h + hgt
    block(name, x - hx, x + hx, y, y + hy, h, top + (0.7 if roof == 'flat' else 1.3)); S.mark(name, x, y, top)
    if tinaco:
        S.cyl((36, 36, 40), (x + hx - 1, y + hy - 1.1), 0.55, top + 0.2, top + 1.5)
    if face in ('left', 'right'):                                           # step and small roof on the door side, windows on ours
        S.lbox((226, 150, 70), P, door_u - 0.9, door_u + 0.9, -0.95, 0, h + 2.35, h + 2.5); S.lbox(CONC, P, door_u - 0.7, door_u + 0.7, -0.6, 0, h - 0.3, h + 0.16)
    if face != 'front':
        for a in (-0.25, 0.25):
            S.box(COL['win'], x + a * 2 * hx - 0.45, x + a * 2 * hx + 0.45, y - 0.06, y + 0.02, h + 1.0, h + 2.1)
    else:
        YARDS['front_' + name] = dict(poly=[(x - hx + 0.2, y - walk), (x + hx - 0.2, y - walk), (x + hx - 0.2, y - 0.05), (x - hx + 0.2, y - 0.05)], h=h)
    return P


def wall(pts, up, down=0.8, w=0.4, col=None, name=None, h=None):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        g = float(max(ground(np.array([x0]), np.array([y0]))[0], ground(np.array([x1]), np.array([y1]))[0])) if h is None else h
        S.wall_run(x0, y0, x1, y1, g + up, g - down, w, cap=False, col=col)
        if name:
            block(name, min(x0, x1) - w / 2, max(x0, x1) + w / 2, min(y0, y1) - w / 2, max(y0, y1) + w / 2, g, g + up)


g1 = lambda x, y: float(ground(np.array([x], float), np.array([y], float))[0])  # noqa: E731

# ------------------------------------------------------------------ street end of the square, and the corn mill on the lower street
house('row_house', 79.2, -56.8, 'front', 4.9, 6.0, 0.0, 3.2, fade(3, -6), 'gable', door_u=0.9, walk=3.0)
house('side_house', 86.6, -57.4, 'right', 5.6, 4.8, 0.12, 3.0, fade(5, -12), 'gable', 0.6)
house('molino', 80.2, -81.5, 'front', 6.0, 6.6, 0.0, 3.5, fade(7, -6), 'flat', door_u=-1.2, tinaco=True, walk=2.8)
S.box((226, 150, 70), 77.4, 83.0, -82.6, -81.5, 2.5, 2.65)                  # awning over the counter
S.cyl(WIRE, (82.0, -78.0), 0.16, 3.5, 5.3, 8)                               # flue
house('low_house', 86.4, -82.0, 'front', 4.4, 5.0, 0.05, 2.9, fade(1, -16), 'tin', door_u=0.8)
wall([(83.3, -75.0), (88.8, -75.0)], 1.5, col=(170, 166, 158), name='yard wall')

# ------------------------------------------------------------------ coffee mill and drying patio
B0, B1, BY, BD = 103.6, 112.4, -74.4, 6.8
S.box((206, 186, 156), B0, B1, BY + 0.6, BY + BD, PAD_H - 1, PAD_H + 3.6); S.box((52, 44, 44), B0 + 0.7, B0 + 5.6, BY + 0.5, BY + 0.62, PAD_H, PAD_H + 3.0)
S.box((206, 186, 156), B0 + 5.8, B1, BY, BY + 1, PAD_H - 1, PAD_H + 3.6); S.box(COL['door'], B1 - 2.2, B1 - 1.1, BY - 0.06, BY + 0.01, PAD_H, PAD_H + 2.2)
for q in (B0 + 0.1, B0 + 2.9, B0 + 5.6):
    S.box(PLANK, q - 0.1, q + 0.1, BY - 1.1, BY - 0.9, PAD_H, PAD_H + 3.4)
frm = frame(((B0 + B1) / 2, BY), (1, 0), (0, -1)); S.gable(COL['tin'], frm, -(B1 - B0) / 2, (B1 - B0) / 2, -1.0, BD, PAD_H + 3.6, 1.1, 0.35)
S.cyl((196, 60, 50), (B0 + 2.0, BY + 0.1), 0.5, PAD_H, PAD_H + 1.5); S.box((70, 120, 90), B0 + 3.4, B0 + 4.9, BY - 0.1, BY + 0.5, PAD_H, PAD_H + 1.3)     # pulper and drum
block('coffee mill', B0, B1, BY - 0.1, BY + BD, PAD_H, PAD_H + 4.6); S.mark('mill', (B0 + B1) / 2, BY, PAD_H + 3.6)
for i, x in enumerate((90.2, 94.4, 98.6)):                                  # beans drying, raked in lines
    for j, y in enumerate((-72.6, -76.5)):
        col = [(214, 186, 130), (176, 110, 70), (200, 168, 110), CHERRY, (214, 186, 130), (190, 150, 96)][i + 3 * j]
        S.box(col, x, x + 2.7, y, y + 2.6, PAD_H, PAD_H + 0.09); block('beans', x, x + 2.7, y, y + 2.6, PAD_H, PAD_H + 0.1)
        for r in np.arange(0.3, 2.5, 0.45):
            S.box(tuple(int(c * 0.88) for c in col), x + 0.1, x + 2.6, y + r, y + r + 0.12, PAD_H + 0.09, PAD_H + 0.14)
wall([(89.0, -68.2), (97.0, -68.2)], 1.05, name='patio wall', h=PAD_H); wall([(98.6, -68.2), (103.4, -68.2)], 1.05, name='patio wall', h=PAD_H)
wall([(88.8, -77.8), (88.8, -68.2)], 0.5, name='patio side', h=PAD_H, col=CONC); wall([(88.8, -77.8), (101.2, -77.8)], 0.25, name='patio kerb', h=PAD_H, col=CONC)
for x, y in ((114.2, -73.6), (116.2, -73.2)):                               # washing tanks
    h = g1(x, y); S.box(CONC, x - 0.9, x + 0.9, y - 0.8, y + 0.8, h - 0.6, h + 0.8); S.box(COL['water'], x - 0.7, x + 0.7, y - 0.6, y + 0.6, h + 0.8, h + 0.84); block('tank', x - 0.9, x + 0.9, y - 0.8, y + 0.8, h, h + 0.8)
S.mark('tanks', 115.2, -73.5, 1.6)
TH_ = g1(110.8, -83.7)
S.box((200, 60, 52), 108.8, 112.8, -84.6, -82.8, TH_ + 0.4, TH_ + 1.1); S.box((200, 60, 52), 111.2, 112.4, -84.5, -82.9, TH_ + 1.1, TH_ + 1.8)              # pickup
block('pickup', 108.8, 112.8, -84.6, -82.8, TH_, TH_ + 1.8); S.mark('pickup', 110.8, -84.6, TH_)

# ------------------------------------------------------------------ farmhouse, seedling nursery, plank house seen from behind
fx, fy, fh, _ = at(2968, 606, 1); house('farmhouse', fx, fy, 'front', 6.4, 5.4, fh, 3.1, (236, 236, 228), 'gable', door_u=-1.0)
S.box(COL['roof'], fx - 3.2, fx + 3.2, fy - 1.5, fy, fh + 2.55, fh + 2.7)
for q in (-3.0, 0.4, 3.0):
    S.box(PLANK, fx + q - 0.08, fx + q + 0.08, fy - 1.4, fy - 1.25, fh, fh + 2.55)
nx0, nx1 = 112.8, 118.0; ny, nh = at(3030, 822, 1)[1:3]
for i in range(4):
    for j in range(3):
        S.box((40, 40, 44), nx0 + 0.3 + i * 1.25, nx0 + 1.2 + i * 1.25, ny + 0.3 + j * 1.2, ny + 1.0 + j * 1.2, nh, nh + 0.25); S.box((110, 168, 78), nx0 + 0.35 + i * 1.25, nx0 + 1.15 + i * 1.25, ny + 0.35 + j * 1.2, ny + 0.95 + j * 1.2, nh + 0.25, nh + 0.5)
for x in (nx0, nx1):
    for y in (ny, ny + 4):
        S.box(PLANK, x - 0.06, x + 0.06, y - 0.06, y + 0.06, nh, nh + 2.3)
S.box((58, 74, 70), nx0 - 0.2, nx1 + 0.2, ny + 1.9, ny + 4.2, nh + 2.3, nh + 2.36); block('nursery', nx0, nx1, ny, ny + 4, nh, nh + 2.3); S.mark('nursery', 115.4, ny, nh + 1.0)
px_, py_, ph, _ = at(3215, 1080, 1); house('plank_house', px_, py_, 'back', 6.0, 5.0, ph, 2.9, PLANK, 'tin', door_u=0.8)
for u in (-2.6, 2.6):
    S.box(COL['wood'], px_ + u - 0.05, px_ + u + 0.05, py_ - 1.5, py_ - 1.4, ph - 0.4, ph + 2.0)
for i, col in enumerate([(236, 236, 230), (90, 140, 190), (236, 200, 90), (214, 90, 80)]):
    S.box(col, px_ - 2.2 + i * 1.1, px_ - 1.4 + i * 1.1, py_ - 1.47, py_ - 1.43, ph + 1.0, ph + 1.9)
S.mark('plank_back', px_, py_, ph + 2.9)
for n, sp in STEPS.items():
    steps(S, sp, None, sink=sp[5] - 1)

# ------------------------------------------------------------------ coffee: bushy rows that bend with the slope, left open round paths and houses
TRUNKS = [(93.4, -52.5, 2.3), (100.8, -49.6, 1.9), (111.2, -45.0, 2.1), (120.6, -46.8, 2.0), (96.6, -41.6, 2.0), (88.6, -46.4, 1.9), (81.6, -45.0, 2.2),
          (103.4, -40.0, 1.8), (115.6, -40.0, 2.2), (124.8, -52.2, 2.2), (126.0, -62.4, 2.0), (120.6, -61.8, 1.5), (108.6, -65.0, 1.6)]
KEEP = [(f['x'][0] - 0.9, f['x'][1] + 0.9, f['y'][0] - 1.7, f['y'][1] + 0.6) for f in FOOT] + [(105.0, 107.8, YA - 0.5, YB + 0.5), (83, 90.8, -61, -51), (89, 95.4, -62, -56.2)]
rows = [(77.5, 128.0, d) for d in np.arange(2.6, 27, 2.25)]; n_bush = 0
for x0, x1, d in rows:
    for x in np.arange(x0, x1, 0.72):
        y = float(UP(np.array([x]))[0][0]) * 0.75 - 0.25 * 57 + d + 0.5 * np.sin(x / 4.3 + d); x_ = x + rng.uniform(-0.12, 0.12)
        q = np.array([x_]), np.array([y])
        if any(a < x_ < b and c < y < e for a, b, c, e in KEEP) or min(float(near(*q, l)[0][0]) for l in WAYS.values()) < 0.75 or (x_ < 91 and y < -50):
            continue
        S.sphere(COFFEE if (n_bush // 9) % 3 else COFFEE2, (x_, y, g1(x_, y) + 0.5), rng.uniform(0.5, 0.62), 1.05, 4); n_bush += 1
for x0, x1, yy in [(110.6, 120.4, -59.0), (104.0, 119.0, -61.2), (116.6, 121.4, -70.4), (90.0, 101.0, -80.0)]:                                    # short rows inside the loop
    for x in np.arange(x0, x1, 0.72):
        q = np.array([x]), np.array([yy + 0.3 * np.sin(x / 3)])
        if any(a + 0.3 < x < b - 0.3 and c + 0.9 < yy < e for a, b, c, e in KEEP) or min(float(near(*q, l)[0][0]) for l in WAYS.values()) < 0.75:
            continue
        S.sphere(COFFEE, (x, float(q[1][0]), g1(x, yy) + 0.5), 0.56, 1.05, 4)
for x, y, r in TRUNKS:                                                      # shade trees over the coffee
    S.tree(x, y, g1(x, y), r, COL['leaf'] if r > 1.9 else COL['leaf2'], 3.2)
bx, by = 92.4, -57.4; bh = g1(bx, by)
S.tree(bx, by, bh, 3.0, (124, 150, 62), 3.6); block('big tree', bx - 0.5, bx + 0.5, by - 0.4, by + 0.4, bh, bh + 1); S.mark('big_tree', bx, by, bh + 6.4)
S.box(CONC, bx - 1.5, bx + 1.5, by - 1.5, by - 1.1, bh, bh + 0.45)            # bench under it
for x, y, r in [(90.0, -90.6, 1.7), (97.4, -91.4, 1.8), (111.4, -93.4, 1.5), (84.0, -91.0, 1.5), (102.4, -91.6, 1.4), (127.0, -76.0, 1.9), (121.8, -90.4, 1.8), (86.0, -71.8, 1.4)]:
    S.tree(x, y, g1(x, y), r, COL['leaf'] if r > 1.65 else COL['leaf2'], 1.9)
for a, b in ((84, 88), (88, 92), (92, 96), (96, 100), (100, 104)):           # low stone wall over the school's bank
    ya, yb = float(LO(np.array([a]))[0][0]) - 2.7, float(LO(np.array([b]))[0][0]) - 2.7; wall([(a, ya), (b, yb)], 0.45, 0.6, 0.35)
for i in range(4):                                                          # vegetable patch and hen house by the plank house
    for x in np.arange(113.2, 118.4, 0.6):
        y = -84.6 - i * 1.15; S.sphere([(96, 150, 70), (124, 160, 76), (70, 124, 66), (150, 160, 80)][i], (x, y, g1(x, y) + 0.12), 0.27, 0.9, 4)
hh = g1(118.6, -81.4); S.box(PLANK, 117.8, 119.6, -82.0, -80.8, hh, hh + 1.3); S.gable(COL['tin'], frame((118.7, -82.0), (1, 0), (0, -1)), -0.9, 0.9, 0, 1.2, hh + 1.3, 0.35, 0.2)
block('hen house', 117.8, 119.6, -82.0, -80.8, hh, hh + 1.6); S.mark('garden', 115.8, -86.6, 0.5)
LAMPS = [(84.4, -60.6), (92.2, -80.0), (112.8, -81.2), (103.2, -52.4), (124.8, -66.8)]
for x, y in LAMPS:
    lamp(S, x, y, g1(x, y))
for x, y in [(80, -63), (92.3, -59.4), (97.8, -73.2), (106.2, -76.2), (80, -84.6), (118, -56.4), (106.4, -89), (101.5, -44.6), (123.4, -64)]:
    S.person(x, y, g1(x, y))

# ------------------------------------------------------------------ sheet data
for n, (x, y) in dict(square=(2070, 828), main_street=(2070, 1116), school=(2769, 1182), lookout=(2740, 392), trail=(2470, 580), patio_mid=(2500, 940), bend=(3215, 760), road=(2640, 712), low_road=(2480, 1080)).items():
    S.marks[n] = (x, y)
T = lambda x, y: (*at(x, y, 1)[:3], '')  # noqa: E731
TARGETS = {
    "square's east street, left edge": (*plan(2000, 828, 0), 0, 'left'), 'main street top road, left edge': (*plan(2000, 1116, -0.1), -0.1, 'left'),
    'school log steps, bottom edge': (2769 / 26, 0, 0, 'bottom'), 'look-out path, top edge': (2739 / 26, 0, 0, 'top'),
    'row house door': (80.1, -57.8, 0, ''), 'side house door': (89.6, -54.9 - 4.2, 0.12, ''), 'corn mill door': (79.0, -82.6, 0, ''), 'low house door': (87.2, -83.0, 0.05, ''),
    'patio, middle': (93.7, -73.3, PAD_H, ''), 'patio steps': (97.8, -67, 0.9, ''), 'coffee mill door': (110.8, -75.6, PAD_H, ''), 'farmhouse door': (fx - 1, fy - 1.2, fh, ''),
    'nursery': (118.6, ny + 0.6, nh, ''), 'plank house door': (3190 / 26, *at(3190, 925, 1)[1:3], ''), 'coffee trail': T(2520, 560), 'bend': (*plan(3215, 750, 2.2), 2.2, ''),
}
LABELS = [
    ('square', "<- the square's east street", 0, 0, 'link'), ('main_street', "<- main street's top road", 0, 0, 'link'), ('school', 'to the log steps by the school', 0, 0, 'link'),
    ('lookout', 'to the look-out and cemetery (later)', 0, 0, 'link'), ('mill', 'COFFEE MILL', 0, -40, 'big'), ('patio_mid', 'DRYING PATIO', 0, 0, 'big'), ('molino', 'CORN MILL', 0, -34, 'big'),
    ('tanks', 'washing tanks', 0, 0, ''), ('farmhouse', 'farmhouse', 0, -30, ''), ('nursery', 'coffee seedlings', 0, 0, ''), ('plank_back', 'back of a plank house', 0, -26, ''), ('garden', 'vegetables, hens', 0, 0, ''), ('pickup', 'pickup', 0, 12, ''),
    ('trail', 'trail through the coffee', 0, 0, ''), ('big_tree', 'big tree, bench', 0, 0, ''), ('road', 'road climbs, dirt', 0, 0, ''), ('low_road', 'lower street', 0, 0, ''),
]
json.dump(dict(window=WINDOW, ways={k: np.round(v, 3).tolist() for k, v in WAYS.items()}, steps=STEPS, yards=YARDS, foot=FOOT, targets=TARGETS, labels=LABELS),
          open(OUT / 'coffee-walk.json', 'w'), default=float)
S.render(OUT, 'coffee', WINDOW, float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done', n_bush, 'bushes')
