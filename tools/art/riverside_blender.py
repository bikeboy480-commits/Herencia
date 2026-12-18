"""Riverside west: Blender guide at the game camera.

python tools/art/riverside_blender.py [--samples=20] [--scale=2] OUTDIR

Layout source: village model draft 2 (approved 2026-12-18, engine PR 137, tools/art/village_model/village_data.py):
area 'river_w' rect x -1312..-240, y 1440..2144. River walk west along the north bank (narrows and turns to dirt
going west: fade, not stop), houses on its north side, bank-side houses that pinch it, a riverside
hangout on the bank (benches, juice stand, big tree; the model's lavadero was dropped by Matt 2026-12-18), two callejones down from side street 1, huertos, open lot OL3, south bank fields.
House positions are the model's (values copied from a draft 2 run); detail (doors, windows, roof lavaderos, the hangout) is added here.
Writes OUTDIR/riverside.blend, riverside-model-2x.png, riverside-marks.json.
"""
import math
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, HOUSE, RAW, Scene, frame  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SAMPLES = int(ARGS.get('samples', 20)); SCALE = float(ARGS.get('scale', 2))
SX0, SY0, SX1, SY1 = -1312, 1440, -240, 2144       # area river_w (village model)
S = Scene()
rng = np.random.default_rng(4)

# ------------------------------------------------------------------ levels
PLAIN, WATER, BANK = -5.0, -7.0, -6.2


def slope_h(Y):
    """Main street slope (0 at the square, -5 at the river) re-expressed in plan Y."""
    return 7.951 + 0.09789 * np.asarray(Y, float)


def k_of(X):
    return 40 * np.sin((26 * np.asarray(X, float) - 1400) / 520.0)


def y_water_n(X):
    return -(1698 + k_of(X)) / 13


def y_water_s(X):
    return -(1833 + 0.8 * k_of(X)) / 13


def y_bank_s(X):
    return -(1898.8 + 0.8 * k_of(X)) / 13


# river walk west: centre line and width (model samples, east -> west)
WALK = [(-7.2, -126.6, 3.4), (-9.1, -126.5, 3.1), (-14.7, -126.7, 2.9), (-20.4, -127.0, 2.7), (-26.4, -127.2, 2.5),
        (-33.3, -127.1, 2.3), (-41.3, -126.8, 2.1), (-48.0, -126.6, 2.0), (-53.0, -126.5, 1.9)]
WX = np.array([p[0] for p in WALK])[::-1]; WY = np.array([p[1] for p in WALK])[::-1]; WW = np.array([p[2] for p in WALK])[::-1]


def walk_y(X):
    return np.interp(X, WX, WY)


def walk_w(X):
    return np.interp(X, WX, WW)


def walk_edge(X):
    return walk_y(X) - walk_w(X) / 2


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    h = slope_h(Y)
    e = walk_edge(X) - 0.3
    h = np.where(Y < e, BANK, h)
    h = np.where(Y < y_water_n(X) + 0.2, -8.0, h)
    h = np.where(Y < y_water_s(X) - 0.2, BANK, h)
    ys = y_bank_s(X)
    h = np.where(Y < ys, np.minimum(PLAIN, BANK + (ys - Y) * 0.4), h)
    return h


# callejones (model samples, top = side street 1, bottom = river walk)
CALLEJON = {
    1: [(-18.1, -100.1, 2.0), (-18.5, -105.5, 1.9), (-19.1, -111.5, 1.8), (-19.9, -117.0, 1.6), (-19.8, -122.2, 1.5), (-19.2, -126.7, 1.5)],
    2: [(-36.5, -100.1, 1.5), (-37.3, -106.4, 1.4), (-38.6, -112.8, 1.3), (-40.4, -117.8, 1.2), (-40.7, -122.6, 1.1), (-40.0, -126.7, 1.1)],
}


def dist_poly(X, Y, pts):
    """Distance from points to a polyline, plus the interpolated width there."""
    P = np.array([(p[0], p[1]) for p in pts]); Wd = np.array([p[2] for p in pts])
    best = np.full(np.shape(X), 1e9); wid = np.zeros(np.shape(X))
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; ab = b - a
        t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(X - a[0] - t * ab[0], Y - a[1] - t * ab[1])
        m = d < best; best = np.where(m, d, best); wid = np.where(m, Wd[i] + (Wd[i + 1] - Wd[i]) * t, wid)
    return best, wid


LOT = (-33.1, -20.0, -123.7, -113.0)                   # OL3, riverside open lot (kept for a story/curriculum place)


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    c = np.tile(np.array(COL['grass'], float), (len(X), 1))
    west = np.clip((-X - 10) / 40, 0, 1)[:, None]                       # fade: stone -> gravel -> dirt going west
    walk = np.abs(Y - walk_y(X)) < walk_w(X) / 2
    wc = (np.array((176, 168, 150)) * (1 - west) + np.array((182, 156, 116)) * west)
    c[walk] = wc[walk]
    for n, pts in CALLEJON.items():
        d, w = dist_poly(X, Y, pts)
        m = d < w / 2
        base = np.array((168, 160, 148)) if n == 1 else np.array((180, 158, 120))
        c[m] = base
    c[(h < -5.8) & (h > -6.6)] = COL['gravel']
    c[h < -7.5] = (96, 100, 92)
    lot = (X > LOT[0]) & (X < LOT[1]) & (Y > LOT[2]) & (Y < LOT[3])
    c[lot] = (134, 150, 92)
    south = Y < y_bank_s(X) - 3
    c[south] = (118, 146, 80)
    return c


S.terrain(ground, colour, SX0 / 26 - 2, SX1 / 26 + 2, -170, -96, res=0.2, steep_dz=0.6)
# water surface
Xs = np.linspace(SX0 / 26 - 2, SX1 / 26 + 2, 60)
S.add(COL['water'], [(x, y_water_n(x) + 0.3, WATER) for x in Xs] + [(x, y_water_s(x) - 0.3, WATER) for x in Xs],
      [[i, i + 1, 60 + i + 1, 60 + i] for i in range(59)])

# ------------------------------------------------------------------ river wall along the walk, with a low parapet where it is open
PINCH = [(-560, -430, 1846, 'flat'), (-980, -880, 1850, 'tin')]
SPOT = (-870, -690)                                        # riverside hangout (was the model's lavadero, -820..-720; dropped by Matt 2026-12-18)
gaps = [(x0 / 26 - 0.3, x1 / 26 + 0.3) for x0, x1, _, _ in PINCH] + [(SPOT[0] / 26 - 0.3, SPOT[1] / 26 + 0.3)]
xs = np.arange(SX0 / 26 - 2, SX1 / 26 + 2, 1.0)
for xa, xb in zip(xs[:-1], xs[1:]):
    xm = (xa + xb) / 2
    if any(a < xm < b for a, b in gaps):
        continue
    ya, yb = walk_edge(xa) - 0.25, walk_edge(xb) - 0.25
    top = float(slope_h(walk_y(xm)))
    S.wall_run(xa, ya, xb, yb, top, BANK - 0.6, 0.5, par=0.45 if xm > -38 else 0.0)
S.mark('walk', -24, -126.8, -4.5)
S.mark('walk_w', -48, -126.6, -4.4)

# ------------------------------------------------------------------ houses (model positions; fronts face the camera / the river)
HOUSES = [  # (x0, x1, ybase, h, storeys, depth, roof)
    (-1280, -1110, 1420, -2.3, 1, 7, 'tin'), (-960, -790, 1430, -2.3, 1, 7, 'gable'), (-640, -470, 1430, -2.3, 1, 7, 'gable'),
    (-460, -340, 1742, -4.3, 1, 6, 'tin'), (-330, -250, 1748, -4.3, 1, 6, 'flat'), (-1010, -890, 1744, -4.3, 1, 6, 'tin'),
    (-1250, -1130, 1750, -4.4, 1, 6, 'flat'),
    (-470, -370, 1455, -2.5, 1, 6, 'gable'), (-610, -525, 1470, -2.6, 1, 6, 'flat'), (-460, -360, 1590, -3.3, 1.4, 6, 'gable'),
    (-1110, -1015, 1460, -2.5, 1, 6, 'tin'), (-955, -860, 1475, -2.6, 1, 6, 'flat'), (-1170, -1085, 1600, -3.4, 1, 5, 'tin'),
    (-1020, -930, 1630, -3.6, 1, 6, 'tin'), (-300, -200, 1600, -3.4, 1, 6, 'flat'),
    (-260, -140, 2160, -5.0, 1, 6, 'tin'),                 # south bank, backing onto the river
]
for n, (x0, x1, yb, h, st, dep, rf) in enumerate(HOUSES):
    Xc = (x0 + x1) / 52; w = (x1 - x0) / 26 - 0.1; Yf = -(yb + 26 * h) / 13
    fd = float(np.clip((-Xc - 8) / 40, 0, 1)) * 0.7                # plainer going west (fade)
    col = tuple(np.array(HOUSE[(n * 7) % len(HOUSE)], float) * (1 - fd) + np.array(RAW[n % 4], float) * fd)
    S.house((Xc, Yf), (0, -1), w, dep, h, 3.5 * st, col, rf)
    top = h + 3.5 * st + 0.2
    if rf == 'flat':                                     # everyday laundry: home lavadero, tinaco and a line on the azotea
        S.box((200, 200, 196), Xc - w / 2 + 0.4, Xc - w / 2 + 1.4, Yf + 1.0, Yf + 1.7, top, top + 0.9)
        S.cyl(COL['tank'], (Xc + w / 2 - 1.0, Yf + dep - 1.2), 0.55, top, top + 1.2)
        S.box((236, 236, 240), Xc - w / 2 + 0.5, Xc + w / 2 - 1.8, Yf + dep / 2, Yf + dep / 2 + 0.05, top + 0.6, top + 1.5)
    else:                                                # back yards get the lavadero and the line
        S.box((200, 200, 196), Xc + w / 2 - 1.4, Xc + w / 2 - 0.4, Yf + dep + 0.6, Yf + dep + 1.3, h, h + 0.9)
    if n == 2:
        S.mark('house_top', Xc, Yf, h + 4.5)
# bank-side houses that pinch the walk: their backs on the walk edge, feet on the bank, fronts to the water
for x0, x1, yb, rf in PINCH:
    Xc = (x0 + x1) / 52; w = (x1 - x0) / 26 - 0.1; Yb = walk_edge(Xc) - 0.1; Yf = Yb - 4.0
    col = tuple(np.array(HOUSE[int(-Xc) % len(HOUSE)], float) * 0.6 + np.array(RAW[int(-Xc) % 4], float) * 0.4)
    P = S.house((Xc, Yf), (0, -1), w, 4.0, BANK, 3.5 + (-4.5 - BANK), col, rf, door_u=w * 0.25, sink=2)
    S.lbox(COL['door'], frame((Xc, Yb), (-1, 0), (0, 1)), -0.5, 0.5, -0.06, 0.01, -4.5, -2.4)   # back door onto the walk
    S.mark('pinch_%d' % x0, Xc, Yf, BANK + 5.5)

# ------------------------------------------------------------------ riverside hangout on the bank (Matt 2026-12-18: no public lavadero)
# paved platform out over the bank under a big riverside tree, benches facing the water, a juice stand, steps to the water
LX0, LX1 = SPOT[0] / 26, SPOT[1] / 26; LYb = float(walk_edge((LX0 + LX1) / 2)) - 0.1; LYf = LYb - 3.4; LZ = -4.6
S.box(COL['stone'], LX0, LX1, LYf, LYb, BANK - 0.8, LZ)                         # stone platform out over the bank
S.box(COL['pave'], LX0, LX1, LYf, LYb, LZ, LZ + 0.08)
for X in np.arange(LX0 + 0.1, LX1 - 0.1, 0.9):                                  # iron railing on the river side
    S.box(COL['iron'], X - 0.03, X + 0.03, LYf + 0.05, LYf + 0.11, LZ, LZ + 1.0)
S.box(COL['iron'], LX0 + 0.1, LX1 - 0.1, LYf + 0.05, LYf + 0.11, LZ + 0.95, LZ + 1.02)
for X in (LX0 + 1.0, LX0 + 3.6):                                                # benches facing the water
    S.box(COL['wood'], X, X + 1.8, LYf + 0.8, LYf + 1.2, LZ, LZ + 0.45)
    S.box(COL['wood'], X, X + 1.8, LYf + 1.15, LYf + 1.25, LZ + 0.45, LZ + 0.9)
TXs = LX1 - 1.0                                                                 # big riverside tree (sabino) at the east end
S.cyl(COL['stone'], (TXs, LYf + 1.7), 0.9, LZ, LZ + 0.4, 12)
S.tree(TXs, LYf + 1.7, LZ, 2.6, COL['leaf'], 3.2)
JX = LX0 + 0.3                                                                   # juice stand (jugos y licuados) at the west end, under a lona
S.box((214, 214, 220), JX, JX + 1.6, LYb - 1.3, LYb - 0.6, LZ, LZ + 1.0)
S.box((70, 140, 170), JX - 0.2, JX + 1.8, LYb - 1.6, LYb - 0.3, LZ + 2.2, LZ + 2.3)
for X in (JX - 0.1, JX + 1.7):
    S.box(COL['iron'], X - 0.03, X + 0.03, LYb - 1.5, LYb - 1.44, LZ, LZ + 2.2)
for k in range(8):                                                              # steps down to the water at the east end
    S.box(COL['step'], LX1 + 0.1, LX1 + 1.4, LYf + 2.6 - k * 0.42 - 0.42, LYf + 2.6 - k * 0.42, BANK - 1, LZ - k * 0.25)
S.mark('spot', (LX0 + LX1) / 2, LYf, LZ + 4.0)
S.person(LX0 + 1.6, LYf + 1.0, LZ); S.person(JX + 0.8, LYb - 0.2, LZ)

# ------------------------------------------------------------------ callejon edges: low garden walls, a few steps where they drop
for n, pts in CALLEJON.items():
    for (xa, ya, wa), (xb, yb, wb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(xb - xa, yb - ya); nx, ny = -(yb - ya) / L, (xb - xa) / L
        for side in (-1, 1):
            if rng.random() > 0.75:
                continue
            m = max(1, int(L / 1.5))                            # short stepped pieces following the slope
            for k in range(m):
                t0, t1 = k / m, (k + 1) / m
                pa = (xa + (xb - xa) * t0, ya + (yb - ya) * t0); pb = (xa + (xb - xa) * t1, ya + (yb - ya) * t1)
                o = side * ((wa + (wb - wa) * (t0 + t1) / 2) / 2 + 0.3)
                hh = float(slope_h(max(pa[1], pb[1])))
                S.wall_run(pa[0] + nx * o, pa[1] + ny * o, pb[0] + nx * o, pb[1] + ny * o, hh, hh - 1.0, 0.3, par=0.7, col=(206, 192, 170))
    S.mark('callejon_%d' % n, pts[-2][0], pts[-2][1], float(slope_h(pts[-2][1])))

# ------------------------------------------------------------------ huertos (fruit trees behind low walls) and the open lot
for yy in range(1470, 1570, 46):
    for xx in range(-1280, -560, 60):
        X, Y0 = xx / 26 + rng.uniform(-0.5, 0.5), yy
        h = -3.0; Y = -(Y0 + 26 * h) / 13
        if any(dist_poly(np.array([X]), np.array([Y]), p)[0][0] < 2.6 for p in CALLEJON.values()):
            continue
        if any(x0 / 26 - 1.5 < X < x1 / 26 + 1.5 and -(yb + 26 * hh) / 13 - 1 < Y < -(yb + 26 * hh) / 13 + dep + 1
               for x0, x1, yb, hh, st, dep, rf in HOUSES):
            continue
        S.tree(X, Y, float(slope_h(Y)), 1.2, COL['leaf2'], 1.6)
S.mark('huertos', -40, -110, -1)
lx0, lx1, ly0, ly1 = LOT
for (a, b, c, d) in [(lx0, ly0, lx1, ly0), (lx0, ly0, lx0, ly1), (lx1, ly0, lx1, ly1)]:
    S.wall_run(a, b, c, d, float(slope_h(min(b, d))) + 0.2, float(slope_h(min(b, d))) - 1.2, 0.35, par=0.8, col=(206, 192, 170))
S.mark('lot', (lx0 + lx1) / 2, (ly0 + ly1) / 2, float(slope_h((ly0 + ly1) / 2)))

# ------------------------------------------------------------------ trees: river trees on both banks, yard trees
for (X, Y, r) in [(-49, -130.6, 2.2), (-44.5, -130.4, 1.9), (-9.6, -129.7, 1.8)]:
    S.tree(X, Y, BANK, r, COL['leaf'], 2.8)
for (X, Y, r) in [(-48, -150.5, 2.0), (-14, -151, 1.6)]:                      # few on the south bank: keep the water in view
    S.tree(X, Y, float(ground(X, Y)), r, COL['leaf'], 2.2)
for (X, Y, r) in [(-7.7, -118.6, 1.8), (-29, -124.5, 1.4), (-47, -123.0, 1.5), (-12.0, -112.0, 1.6)]:
    S.tree(X, Y, float(slope_h(Y)), r)
# south bank: a footpath along the water, milpa starting at the bottom edge
for X in np.arange(SX0 / 26, SX1 / 26, 0.46):
    for Y in np.arange(-162, -153.5, 1.0):
        if (X * 7 + Y * 3) % 13 < 1.2:
            continue
        S.box(COL['milpa'], X - 0.18, X + 0.18, Y - 0.3, Y + 0.3, PLAIN - 0.1, PLAIN + 1.6)
S.mark('south', -30, -151, PLAIN)
# people for scale on the walk
for X in (-15.0, -34.0):
    S.person(X, float(walk_y(X)), float(slope_h(walk_y(X))))
S.mark('upstream', SX0 / 26 + 3, float(walk_y(SX0 / 26)) - 8, WATER)
S.mark('east', SX1 / 26 - 2, float(walk_y(SX1 / 26)), -4.5)

S.render(OUT, 'riverside', (SX0, SY0, SX1, SY1), SCALE, SAMPLES)
print('done')
