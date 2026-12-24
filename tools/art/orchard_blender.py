"""Walled orchards and the open river walk, east end of the village: Blender guide at the game camera.

python tools/art/orchard_blender.py [--samples=20] [--scale=2] OUTDIR

Window x 2700..4012, y 1144..1944 (square canvas px). The game section starts at x 2912, the school section's right
edge. The first 212 px repeat the school's painted right side, because its two trails have to be carried on to the edge
there (orchard_sheet.py pastes the finished school art into that strip). The open lot OL4 lies in that strip: keep free.
Layout source: village model draft 2 (approved 2026-12-18), orchards x 2640..3250 and river walk east (no houses on it).

A loop, no dead ends: the lane goes in between two walled orchards, bends down at the end house and comes back along the
river. A path through the lower orchard cuts the loop in half. Houses keep right angles and look different ways.

Levels: lane -2.6 to -1.7, upper orchard -0.9, lower orchard -3.1, river walk -4.5, gravel beach -6.4, water -7.

Ways in and out:
  left edge   orchard lane (y about 1546), river walk (y about 1746), both from the school section

Writes OUTDIR/orchard.blend, -model-2x.png, -marks.json and -walk.json (read by layout_sheet.py).
"""
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, Scene, frame, plan  # noqa: E402
from hillside_kit import fade, lamp, samples, steps  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
WINDOW = (2700, 1144, 4012, 1944)
S = Scene(); FOOT = []; YARDS = {}
rng = np.random.default_rng(7)
UPPER_H, LOWER_H, WALK_H, BEACH_H, WATER_H = -0.9, -3.1, -4.5, -6.4, -7.0
CONC, WIRE, PLANK = (190, 188, 180), (150, 158, 156), (140, 104, 72)
ORANGE, PEACH, AVOCADO = (58, 112, 52), (118, 150, 74), (46, 92, 60)


def wp(x, y, h, w):
    """Way point given on the screen."""
    return (*plan(x, y, h), h, w)


LANE = samples([wp(*q) for q in [(2700, 1530, -2.3, 1.8), (2800, 1540, -2.5, 1.8), (2912, 1546, -2.6, 2.0), (3020, 1530, -2.5, 2.2), (3140, 1490, -2.2, 2.3), (3300, 1458, -1.9, 2.3),
                                 (3460, 1450, -1.7, 2.3), (3620, 1470, -1.7, 2.3), (3760, 1502, -1.9, 2.2)]])
BEND = samples([wp(*q) for q in [(3760, 1502, -1.9, 2.2), (3836, 1556, -2.5, 2.1), (3862, 1636, -3.4, 2.0), (3838, 1708, -4.1, 2.0), (3780, 1752, -4.5, 2.2)]])
WALK = samples([wp(*q) for q in [(2700, 1742, -4.4, 1.7), (2800, 1744, -4.4, 1.7), (2912, 1746, -4.4, 1.9), (3060, 1752, -4.5, 2.1), (3250, 1758, -4.5, 2.4), (3500, 1752, -4.5, 2.4),
                                 (3700, 1754, -4.5, 2.4), (3860, 1762, -4.5, 2.2), (3925, 1764, -4.5, 2.0)]])


def along(line, k):
    q = line[np.argsort(line[:, 0])]
    return lambda X: np.interp(X, q[:, 0], q[:, k])


LY, LH, WY = along(LANE, 1), along(LANE, 2), along(WALK, 1)
STEPS = dict(upper_steps=(124.8, 126.3, -105.6, -107.4, UPPER_H, -1.93, 6), lower_steps=(131.0, 132.4, -123.4, -125.2, LOWER_H, WALK_H, 7),
             beach_steps=(128.4, 129.8, -127.3, -129.5, WALK_H, BEACH_H, 9))
WAYS = {
    'lane': LANE, 'bend': BEND, 'river_walk': WALK,
    'upper_foot': samples([(125.55, float(LY(125.55)), -1.95, 1.8), (125.55, -107.9, -1.93, 1.7)]),
    'upper_in': samples([(125.55, -105.2, UPPER_H, 1.6), (125.55, -99.2, -0.6, 1.8)]),
    'upper_aisle_1': samples([(114.6, -99.0, -0.6, 1.8), (125.55, -99.0, -0.6, 1.8), (132.4, -99.0, -0.6, 1.8)]),
    'upper_aisle_2': samples([(114.6, -93.8, -0.35, 1.7), (120.0, -93.8, -0.35, 1.7), (132.4, -93.8, -0.35, 1.7)]),
    'upper_link': samples([(119.6, -99.0, -0.6, 1.7), (119.6, -93.8, -0.35, 1.7)]),
    'lower_in': samples([(131.7, float(LY(131.7)), -1.8, 1.8), (131.7, -111.6, -2.7, 1.8), (131.7, -114.8, LOWER_H, 1.8), (131.7, -123.2, LOWER_H, 1.7)]),
    'lower_aisle_1': samples([(118.8, -115.0, LOWER_H, 1.7), (125, -115.0, LOWER_H, 1.7), (134.6, -115.0, LOWER_H, 1.7)]),
    'lower_aisle_2': samples([(116.6, -120.0, LOWER_H, 1.7), (125, -120.0, LOWER_H, 1.7), (131.7, -120.0, LOWER_H, 1.7)]),
    'lower_link': samples([(118.9, -115.0, LOWER_H, 1.6), (118.9, -120.0, LOWER_H, 1.6)]),
    'farm_door': samples([(138.0, float(LY(138.0)), -1.7, 1.8), (138.0, -105.6, -1.3, 1.8)]),
    'shed_way': samples([(144.6, float(LY(144.6)), -1.9, 2.2), (144.8, -106.0, -1.3, 2.4)]),
    'back_door': samples([(139.2, float(LY(139.2)), -1.7, 1.5), (139.2, -114.6, -2.9, 1.5)]),
    'end_door': samples([(146.6, -112.6, -2.1, 1.7), (149.2, -110.9, -2.1, 1.6)]),
    'beach_top': samples([(129.1, -126.0, WALK_H, 1.7), (129.1, -127.2, WALK_H, 1.6)]),
}
BEACH = [(126.8, -129.4), (136.6, -129.3), (139.0, -130.6), (136.0, -132.2), (131.0, -132.6), (127.2, -131.6)]
YARDS.update(farm_yard=dict(poly=[(135.2, -107.6), (148.4, -107.6), (148.4, -105.2), (135.2, -105.2)], h=-1.3), beach=dict(poly=[(*q, BEACH_H if q[1] > -130 else -6.75) for q in BEACH]),
             sitting=dict(poly=[(143.0, -122.6), (147.0, -122.6), (147.4, -125.4), (142.4, -125.4)], h=-4.4))
ROUGH = ('lower_in', 'lower_link', 'lower_aisle_1', 'lower_aisle_2', 'upper_in', 'upper_link', 'upper_aisle_1', 'upper_aisle_2', 'back_door')     # trodden grass


def near(X, Y, line):
    """Distance past the edge of a way, and the way's height there."""
    best = np.full(np.shape(X), 1e9); h = np.zeros(np.shape(X))
    for q in line[::2]:
        d = np.hypot(X - q[0], Y - q[1]) - q[3] / 2; m = d < best; best[m] = d[m]; h[m] = q[2]
    return best, h


def bank(X):
    """Water's edge: a natural bank that swings in for the gravel beach."""
    X = np.asarray(X, float); return -130.7 - 2.3 * np.exp(-((X - 132.2) / 5.6) ** 4) + 0.25 * np.sin(X * 0.7)


def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); ly, lh, wy = LY(X), LH(X), WY(X)
    up = UPPER_H + 0.05 * np.clip(Y + 105.6, 0, 99) + 0.3 * np.clip(Y + 89.5, 0, 99)
    k = smooth((X - 133.2) / 1.2); up = up * (1 - k) + k * (-1.3 + 0.12 * np.clip(Y + 99.5, 0, 9) + 0.3 * np.clip(Y + 91, 0, 99))
    k = smooth((116 - X) / 3); north = lh + (up - lh) * smooth((Y - ly - 1.3) / np.where(X < 133.2, 0.35 + 3 * k, 3.0))
    low = LOWER_H * np.ones_like(X); low = np.where(X > 141, LOWER_H - 0.3 * smooth((X - 141) / 5), low)
    south = lh + (low - lh) * smooth((ly - 1.2 - Y) / 3.4)
    south = WALK_H + (south - WALK_H) * smooth((Y - wy - 1.3) / np.where((X > 115.4) & (X < 135.4), 0.5, 4.0))
    b = bank(X); beach = np.exp(-((X - 132.2) / 5.4) ** 4)
    river = WALK_H + (BEACH_H + 0.2 * (Y + 129.5) - WALK_H) * smooth((wy - 1.3 - Y) / 1.0) * beach
    river = np.where(beach > 0.3, river, WALK_H - 1.7 * smooth((wy - 1.5 - Y) / 2.6))
    h = np.where(Y > ly, north, np.where(Y > wy, south, river))
    for x0, x1, y0, y1, hp in PADS:                                         # house plots are dug level
        k = np.clip(1 - np.maximum.reduce([x0 - X, X - x1, y0 - Y, Y - y1]) / 0.8, 0, 1); h = h * (1 - k) + hp * k
    for line in WAYS.values():
        d, hw = near(X, Y, line); k = np.clip(1 - d / 0.8, 0, 1)
        h = h * (1 - k) + hw * k
    for x0, x1, yt, yf, _, hf, _ in STEPS.values():
        h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), hf - 0.4, h)
    return np.where(Y < b, WATER_H - 0.5, h)


PADS = [(135.2, 148.6, -107.4, -99.6, -1.3), (149.2, 154.5, -114.2, -107, -2.1), (136.4, 142.4, -120.6, -114.4, -3.0)]


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float); c = np.tile(np.array((116, 146, 82), float), (len(X), 1))
    c[(Y < WY(X) - 1.3) & (h < -5.9)] = COL['gravel']
    for x0, x1, y0, y1 in ((135.2, 148.6, -108.4, -104.6), (149.0, 150.4, -112.8, -108.6), (136.6, 142.2, -121.6, -119.4), (142.8, 147.2, -125.2, -122.8)):
        c[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = COL['yard']
    for name, line in WAYS.items():
        d, _ = near(X, Y, line); c[d < 0] = (150, 154, 92) if name in ROUGH else COL['path']
    return c


S.terrain(ground, colour, 102, 156.5, -137, -80, res=0.14, steep_dz=0.24)
S.box(COL['water'], 100, 158, -144, -129.0, WATER_H - 0.2, WATER_H)


# ------------------------------------------------------------------ helpers
def gh(x, y):
    return float(ground(np.array([x]), np.array([y]))[0])


def block(name, poly, h, top):
    xs, ys = zip(*poly); FOOT.append(dict(name=name, x=[min(xs), max(xs)], y=[min(ys), max(ys)], poly=[tuple(map(float, q)) for q in poly], h=h, top=top))


def rect(P, u0, u1, v0, v1):
    return [tuple(float(c) for c in P(u, v)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


def stone_wall(name, pts, tall=0.85, sink=1.6):
    """Dry-stone wall that follows the ground, in short runs with a slightly uneven top."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(round(np.hypot(x1 - x0, y1 - y0) / 2.2))); q = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
        for a, b in zip(q, q[1:]):
            z = max(gh(*a), gh(*b)); S.wall_run(*a, *b, z + tall + rng.uniform(-0.1, 0.08), z - sink, 0.45, cap=False)
            L = np.hypot(b[0] - a[0], b[1] - a[1]); nx, ny = -(b[1] - a[1]) / L * 0.26, (b[0] - a[0]) / L * 0.26
            block(name, [(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)], z, z + tall)


def house(name, x, y, deg, w, dep, h, hgt, col, roof, door_u=None, tinaco=False):
    t = np.radians(deg); f = (float(np.sin(t)), float(-np.cos(t))); P = frame((x, y), (-f[1], f[0]), f)
    S.house((x, y), f, w, dep, h, hgt, col, roof, door_u=door_u, sink=3); block(name, rect(P, -w / 2, w / 2, 0, dep), h, h + hgt + (0.7 if roof == 'flat' else 1.3)); S.mark(name, *P(0, dep / 2), h + hgt)
    if tinaco:
        S.cyl((36, 36, 40), P(w / 2 - 1.0, dep - 1.1), 0.55, h + hgt + 0.2, h + hgt + 1.5)
    return P


def fruit_tree(x, y, r, leaf, fruit=None, trunk=1.3):
    h = gh(x, y); S.tree(x, y, h, r, leaf, trunk); block('tree', [(x - 0.22, y - 0.22), (x + 0.22, y - 0.22), (x + 0.22, y + 0.22), (x - 0.22, y + 0.22)], h, h + 1)
    for _ in range(11 if fruit else 0):                                     # fruit on the side we see
        a, b = rng.uniform(-1.2, 1.2), rng.uniform(-0.5, 0.9); c = np.cos(b)
        S.sphere(fruit, (x + r * np.sin(a) * c, y - r * np.cos(a) * c, h + trunk + r * 0.8 + 0.85 * r * np.sin(b)), 0.13, 1.0, 4)


# ------------------------------------------------------------------ orchard walls, a gap at each way in
lane_n = lambda x: (x, float(LY(x)) + 1.55)  # noqa: E731
lane_s = lambda x: (x, float(LY(x)) - 1.55)  # noqa: E731
stone_wall('upper wall', [lane_n(x) for x in (115.6, 118, 120.4, 122.8, 124.5)], 0.7); stone_wall('upper wall', [lane_n(x) for x in (126.6, 129, 131.4, 133.4)], 0.7)
stone_wall('upper wall side', [(133.6, -106.2), (133.6, -91.6)]); stone_wall('upper wall west', [(113.4, -106.6), (113.2, -91.6)])
stone_wall('lower wall', [lane_s(x) for x in (117.2, 120, 123, 126, 128.6, 130.6)], 0.75); stone_wall('lower wall', [lane_s(x) for x in (132.8, 135.2)], 0.75)
stone_wall('lower wall west', [(117.0, -114.8), (115.4, -123.2)]); stone_wall('lower wall east', [(135.4, -110.6), (135.4, -123.2)])
stone_wall('river wall', [(115.4, -123.4), (130.8, -123.5)], 0.35, 2.4); stone_wall('river wall', [(132.6, -123.5), (135.4, -123.4)], 0.35, 2.4)
for x in (124.6, 126.5):                                                    # gate posts, painted
    S.box((236, 232, 220), x - 0.22, x + 0.22, -107.3, -106.9, -3, 0.9)
for x in (130.5, 132.9):
    y = float(LY(x)) - 1.6; S.box(PLANK, x - 0.12, x + 0.12, y - 0.12, y + 0.12, -4, -0.2)

# ------------------------------------------------------------------ fruit trees: rows, but uneven, with gaps
for r, (y, cols, xs) in enumerate([(-101.6, 5, (115.4, 119.0, 122.6, 128.6, 132.0)), (-96.4, 5, (116.6, 122.4, 126.2, 129.6)), (-91.2, 5, (123.6, 127.4, 131.6))]):
    for x in xs:
        fruit_tree(x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), rng.uniform(1.15, 1.45), ORANGE, (240, 140, 40))
for y, xs in ((-112.7, (120.6, 124.2, 127.8)), (-117.5, (121.4, 125.0, 128.6, 133.8)), (-122.2, (117.4, 121.0, 124.4, 128.0, 134.0))):
    for x in xs:
        fruit_tree(x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.2, 0.2), rng.uniform(1.05, 1.3), PEACH, (236, 120, 96), 1.1)
for x, y, r in ((144.4, -118.2, 2.0), (136.8, -97.8, 2.1), (149.0, -101.4, 1.9), (152.6, -119.6, 1.8), (152.0, -103.6, 1.7), (142.6, -96.6, 1.8)):
    S.tree(x, y, gh(x, y), r, AVOCADO, 2.0)
S.mark('upper', 123, -98.6, -0.6); S.mark('lower', 125, -117.0, LOWER_H)
for i, col in enumerate([(236, 236, 230), (230, 190, 70), (110, 160, 190), (236, 236, 230)]):                       # beehives, against the back of the orchard
    x = 115.4 + i * 1.4; z = gh(x, -90.9); S.box(col, x - 0.35, x + 0.35, -91.2, -90.6, z + 0.3, z + 1.2); S.box(COL['tin'], x - 0.42, x + 0.42, -91.3, -90.5, z + 1.2, z + 1.3)
S.mark('hives', 117.5, -91.2, 0.2)

# ------------------------------------------------------------------ the orchard family's house, packing shed, two more houses
house('farm', 138.6, -105.0, 0, 6.4, 5.0, -1.3, 3.0, (236, 226, 200), 'gable', door_u=-0.6)
S.gable(COL['roof'], frame((138.6, -105.0), (1, 0), (0, -1)), -3.2, 3.2, -1.7, 0.1, 1.35, 0.5, 0.1)
for x in (135.6, 138.9, 141.6):
    S.box(COL['wood'], x - 0.07, x + 0.07, -106.75, -106.6, -1.3, 1.4)
x0, x1, yf, h = 142.9, 148.0, -104.8, -1.3                                  # packing shed, open front
S.box(PLANK, x0, x1, yf + 3.4, yf + 3.6, h - 1, h + 2.6); S.box(PLANK, x0, x0 + 0.15, yf, yf + 3.5, h - 1, h + 2.6); S.box(PLANK, x1 - 0.15, x1, yf, yf + 3.5, h - 1, h + 2.6)
S.gable(COL['tin'], frame(((x0 + x1) / 2, yf), (1, 0), (0, -1)), -2.6, 2.6, -0.4, 3.6, h + 2.6, 0.5, 0.2)
S.box(COL['wood'], x0 + 2.4, x0 + 2.55, yf - 0.2, yf - 0.05, h, h + 2.6); S.box(PLANK, x0 + 2.9, x1 - 0.4, yf + 0.7, yf + 1.7, h, h + 0.9)       # sorting table
for i, (cx, cz) in enumerate([(0.6, 0), (1.4, 0), (1.0, 0.5), (3.3, 0.9), (4.2, 0.9)]):
    S.box((214, 160, 96), x0 + cx - 0.36, x0 + cx + 0.36, yf + 0.6, yf + 1.2, h + cz, h + cz + 0.42); S.box([(240, 140, 40), (236, 120, 96)][i % 2], x0 + cx - 0.3, x0 + cx + 0.3, yf + 0.65, yf + 1.15, h + cz + 0.4, h + cz + 0.5)
block('packing shed', [(x0, yf + 0.5), (x1, yf + 0.5), (x1, yf + 3.6), (x0, yf + 3.6)], h, h + 3.1); S.mark('shed', (x0 + x1) / 2, yf, h + 3.4)
S.cyl((36, 36, 40), (134.7, -103.6), 0.6, -1.3, 0.2); block('tank', [(134.1, -104.2), (135.3, -104.2), (135.3, -103), (134.1, -103)], -1.3, 0.2)
P = house('end_house', 150.0, -110.9, -90, 4.8, 3.6, -2.1, 2.8, fade(1, -30), 'gable', door_u=0.0)                   # sideways, door on the left
S.lbox((226, 150, 70), P, -0.9, 0.9, -0.95, 0, 0.25, 0.4); S.lbox(CONC, P, -0.7, 0.7, -0.6, 0, -2.4, -1.94)
for a in (151.0, 152.6):
    S.box(COL['win'], a - 0.4, a + 0.4, -113.36, -113.28, -1.1, -0.1)
house('back_house', 139.4, -115.2, 180, 5.0, 4.4, -3.0, 2.7, fade(4, -34), 'tin', door_u=0.4)                          # looks up at the lane, we see its back
yb, h = -119.6, -3.0
S.box(COL['win'], 140.2, 141.2, yb - 0.08, yb, h + 1.1, h + 2.0); S.box(CONC, 137.4, 138.4, yb - 0.75, yb - 0.05, h, h + 0.85)
for x in (137.0, 142.0):
    S.box(COL['wood'], x - 0.05, x + 0.05, yb - 1.5, yb - 1.4, h - 0.6, h + 1.9)
for i, col in enumerate([(90, 140, 190), (236, 236, 230), (230, 150, 170), (236, 200, 90)]):
    S.box(col, 137.4 + i * 1.1, 138.2 + i * 1.1, yb - 1.47, yb - 1.43, h + 0.9, h + 1.8)
S.box(WIRE, 137.0, 142.0, yb - 1.47, yb - 1.43, h + 1.8, h + 1.84); S.mark('back', 139.4, yb, h + 1.8)

# ------------------------------------------------------------------ fruit table by the farm gate, against the orchard wall
S.box(PLANK, 133.9, 135.3, -107.5, -106.7, -1.5, -0.7); S.box((230, 170, 60), 133.7, 135.5, -107.7, -106.5, 0.6, 0.72)
for x in (133.85, 135.35):
    S.box(COL['wood'], x - 0.04, x + 0.04, -107.6, -107.5, -1.6, 0.6)
for i, col in enumerate([(240, 140, 40), (236, 120, 96), (120, 160, 70)]):
    S.box(col, 134.0 + i * 0.42, 134.36 + i * 0.42, -107.4, -106.9, -0.7, -0.5)
block('fruit table', [(133.8, -107.6), (135.4, -107.6), (135.4, -106.6), (133.8, -106.6)], -1.5, 0.7); S.mark('table', 134.6, -107.6, -1.5)

# ------------------------------------------------------------------ river side
for sp in STEPS.values():
    steps(S, sp, None, sink=sp[5] - 1)
S.tree(115.2, -128.6, gh(115.2, -128.6), 2.9, (92, 142, 84), 3.6); S.cyl(COL['trunk'], (115.2, -128.6), 0.55, -7, -1.2, 9); S.mark('sabino', 115.2, -128.6, 1.4)
S.box(COL['trunk'], 115.2, 118.6, -128.8, -128.6, -1.6, -1.4); S.box(WIRE, 118.3, 118.36, -128.8, -128.7, -5.6, -1.5)          # limb and rope
for x, y, h, r in ((121.6, -129.0, -5.4, 1.3), (142.4, -129.0, -5.6, 1.3), (147.8, -129.2, -5.8, 1.6), (152.6, -127.6, -5.2, 1.9)):
    S.tree(x, y, h, r, COL['leaf2'], 1.2)
for x in np.r_[np.arange(103, 126, 1.0), np.arange(139.6, 156, 1.0)]:       # bushes and reeds along the natural bank
    S.sphere(COL['leaf2'] if rng.random() < 0.6 else (132, 160, 80), (x + rng.uniform(-0.3, 0.3), float(bank(x)) + 0.55, -6.6), rng.uniform(0.45, 0.75), 0.9, 6)
for x, y, r in ((127.4, -131.9, 0.6), (137.6, -131.4, 0.7), (138.9, -132.6, 0.5), (134.4, -133.6, 0.45), (131.6, -134.4, 0.4), (145.0, -132.0, 0.5), (121.0, -132.2, 0.5)):
    S.sphere((150, 146, 138), (x, y, -6.85), r, 0.7, 6)
for x, y in ((122.4, -124.5), (137.6, -124.35), (149.6, -124.6)):           # benches with their backs to the bank, facing the water
    z = gh(x, y - 0.4); S.box(CONC, x - 0.9, x + 0.9, y - 0.25, y + 0.2, z, z + 0.48); block('bench', [(x - 0.9, y - 0.25), (x + 0.9, y - 0.25), (x + 0.9, y + 0.2), (x - 0.9, y + 0.2)], z, z + 0.5)
S.box(PLANK, 144.0, 146.0, -123.9, -123.1, -3.75, -3.62); S.box(PLANK, 144.0, 146.0, -124.5, -124.2, -4.1, -4.0); S.box(PLANK, 144.0, 146.0, -122.8, -122.5, -4.1, -4.0)
for x in (144.4, 145.6):
    S.box(PLANK, x - 0.06, x + 0.06, -124.4, -122.6, -4.5, -3.75)
block('picnic table', [(143.9, -124.5), (146.1, -124.5), (146.1, -122.5), (143.9, -122.5)], -4.4, -3.6); S.mark('picnic', 145, -124.4, -4.4)
for x, y in ((114.4, -112.6), (136.4, -111.7), (146.6, -118.4), (119.6, -124.6), (134.9, -124.9), (147.6, -124.4)):
    lamp(S, x, y, gh(x, y))
for x, y in ((116.0, float(LY(116))), (123.0, -99.0), (137.6, -107.2), (146.2, -106.6), (124.0, -115.0), (133.6, float(LY(133.6))), (127.0, -126.0), (133.0, -130.6), (149.8, -126.0), (148.5, -119.4)):
    S.person(x, y, gh(x, y))
S.mark('lane', 114.2, float(LY(114.2)), -2.6); S.mark('walk', 114.2, float(WY(114.2)), WALK_H); S.mark('beach', 133.2, -131.0, -6.6); S.mark('bend', 148.4, -119.6, -3.3); S.mark('lot', 106.8, -121.6, -3.9)
TARGETS = {
    'orchard lane, left edge': (113, float(LY(113)), -2.6, ''), 'river walk, left edge': (113, float(WY(113)), -4.4, ''), 'upper orchard': (123, -99.0, -0.6, ''), 'upper orchard, back aisle': (124, -93.8, -0.35, ''),
    'lower orchard': (125, -115.0, LOWER_H, ''), 'lower orchard, front aisle': (124, -120.0, LOWER_H, ''), 'orchard steps to the river': (131.7, -124.4, -3.8, ''), 'farmhouse door': (138.0, -105.9, -1.3, ''),
    'packing shed': (144.8, -106.0, -1.3, ''), 'back house door': (139.2, -114.4, -2.9, ''), 'end house door': (148.8, -110.9, -2.1, ''), 'bend': (148.4, -119.6, -3.4, ''), 'beach': (133, -131, -6.6, ''), 'end bench': (149.8, -126.2, WALK_H, ''),
}
LABELS = [
    ('lane', 'orchard lane, from the school', 60, 0, 'link'), ('walk', 'river walk, from the court', 60, 0, 'link'), ('upper', 'UPPER ORCHARD: oranges', 0, 0, 'big'), ('lower', 'LOWER ORCHARD: peaches', 0, 0, 'big'),
    ('hives', 'beehives', 0, 14, ''), ('farm', 'orchard farmhouse', 0, -20, ''), ('shed', 'packing shed', 0, -14, ''), ('table', 'fruit table', 0, 14, ''), ('back', 'back of a house', 0, -30, ''), ('end_house', 'end house, sideways', 0, -20, ''),
    ('sabino', 'big river tree, rope swing', 30, -30, ''), ('beach', 'gravel beach', 0, 0, 'big'), ('picnic', 'picnic table', 0, 14, ''), ('bend', 'lane bends down to the river', 0, 0, ''), ('lot', 'open lot, kept free', 0, 0, ''),
]
json.dump(dict(window=WINDOW, ways={k: np.round(v, 3).tolist() for k, v in WAYS.items()}, steps=STEPS, yards=YARDS, foot=FOOT, targets=TARGETS, labels=LABELS), open(OUT / 'orchard-walk.json', 'w'), default=float)
S.render(OUT, 'orchard', WINDOW, float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done')
