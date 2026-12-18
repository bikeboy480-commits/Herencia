"""Small market at the climbing lane foot: Blender guide at the game camera.

python tools/art/market_blender.py [--samples=20] [--scale=2] OUTDIR

Layout source: village model draft 2 (approved 2026-12-18, engine PR 137, tools/art/village_model/village_data.py):
market terrace 'mercado' at +2.5 m behind the square's NW row, lane foot (450,-276) +2.5, walk from the atrio
west corner, west steps up to the loop A garden path. Climbing lane flights and its first houses are copied
from climbing_lane_straight_blender.py (head 15, the pack v3 render) so both paintings agree.

Coordinates: plan metres X east, Y north, h up (square = 0). Screen px (1x, square canvas):
x = 26 X, y = -13 Y - 26 h. Window = market section (SX0, SY0)-(SX1, SY1).
Writes OUTDIR/market.blend, market-model-2x.png, market-marks.json (screen points for labels).
"""
import math
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SAMPLES = int(ARGS.get('samples', 20)); SCALE = float(ARGS.get('scale', 2))
SX0, SY0, SX1, SY1 = -320, -512, 560, 32          # market section window (screen px, 1x)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, HOUSE, LONA, BOXF, Scene, frame, plan  # noqa: E402

S = Scene()
add, quad_box, box, lbox, gable, sphere, cyl, mark, wall_run = (S.add, S.quad_box, S.box, S.lbox, S.gable, S.sphere, S.cyl,
                                                                 S.mark, S.wall_run)


# ------------------------------------------------------------------ levels (village model draft 2)
TERR = 2.5                       # market terrace = church platform = lane foot
T_X0, T_X1, T_Y0 = 1.5, 19.0, 0.8   # terrace west edge, east edge (back-row house), front retaining wall
HALL = dict(X0=1.8, X1=8.6, Y0=16.4, dep=5.2, h=4.2)
GARD_X = -6.5                    # loop A back gardens terrace (+7.5) starts west of here


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    h = np.clip(0.197 * Y + 1.85, 0, None)                       # loop A NW slope (rises to the north)
    bank = TERR + np.clip((T_X0 - X) / (T_X0 - GARD_X), 0, 1) * 4.9   # bank climbs west to the gardens (fade, no cliff)
    h = np.where(X < T_X0, np.maximum(h, bank), h)
    h = np.where(X < GARD_X, 7.5, h)                              # back gardens
    h = np.where((X >= -0.3) & (Y < T_Y0), 0.0, h)                # square row back yards
    north = TERR + np.clip(Y - (HALL['Y0'] + HALL['dep']), 0, None) * 0.6
    terr = (X >= T_X0) & (X <= T_X1) & (Y >= T_Y0)
    h = np.where(terr, np.where(X < 9.0, north, TERR + np.clip(Y - 16.0, 0, None) * 0.3), h)
    east = (X > T_X1) & (Y >= 10.4)
    h = np.where(east, TERR + np.clip(Y - 16.0, 0, None) * 0.3, h)
    h = np.where((X > T_X1) & (Y < 10.4), 0.0, h)                 # terrace back-row house plot (square level)
    return np.maximum(h, np.where(X < GARD_X, 7.5, 0))


def zone_col(X, Y, h):
    if X < GARD_X:
        return COL['path'] if abs(X - (-8.6 + 0.04 * Y)) < 0.8 else COL['garden']
    if X >= -0.3 and Y < T_Y0:
        return COL['yard']
    if (T_X0 <= X <= T_X1 and T_Y0 <= Y <= 16.2) or (X > T_X1 and 10.4 <= Y <= 16.2):
        return COL['pave'] if (int(X / 1.2) + int(Y / 1.2)) % 2 else COL['pave2']
    return COL['grass']


S.terrain(ground, lambda X, Y, h: np.array([zone_col(x, y, 0) for x, y in zip(X, Y)]), SX0 / 26 - 2, SX1 / 26 + 2, -24, 42)

# ------------------------------------------------------------------ retaining walls with caps (crisp edges over the terrain steps)
wall_run(T_X0, T_Y0, T_X1, T_Y0, TERR, -0.5, 0.6, par=0.75)            # front wall + parapet over the back yards
wall_run(T_X0, T_Y0, T_X0, 9.6, TERR, -0.5, 0.6, par=0.75)             # west parapet (low end of the slope)
wall_run(T_X0, 12.4, T_X0, HALL['Y0'], 0.197 * 16 + 1.85, TERR - 0.5, 0.6)   # west side cut into the slope
wall_run(GARD_X, -24, GARD_X, 9.9, 7.5, 6.0, 0.5, par=0.6)                # loop A gardens edge: low garden wall
wall_run(GARD_X, 12.1, GARD_X, 40, 7.5, 6.0, 0.5, par=0.6)
mark('front_wall', 10, T_Y0, TERR + 0.9)

# ------------------------------------------------------------------ the square's NW row: back halves (front + bottom 32 px are painted)
SQ_ROW = [(0, 180, 2, 'flat'), (180, 400, 1, 'gable'), (400, 560, 2, 'flat'), (560, 720, 2, 'gable')]
for n, (x0, x1, st, rf) in enumerate(SQ_ROW):
    X0, X1 = x0 / 26 + 0.05, x1 / 26 - 0.05; Yf = -215 / 13; Yb = Yf + 9; wh = 3.5 * st
    box(HOUSE[(n * 3 + 1) % len(HOUSE)], X0, X1, Yf, Yb, -1, wh)
    P = frame(((X0 + X1) / 2, Yb), (-1, 0), (0, 1))          # back wall faces north, onto the yards
    lbox(COL['door'], P, -0.5, 0.5, -0.06, 0.01, 0, 2.1)
    for fl in range(st):
        lbox(COL['win'], P, 1.4, 2.3, -0.06, 0.01, 1.0 + fl * 3.2, 2.1 + fl * 3.2)
    if rf == 'gable':
        gable(COL['roof'], frame(((X0 + X1) / 2, Yf), (1, 0), (0, -1)), -(X1 - X0) / 2, (X1 - X0) / 2, 0, 9, wh, 1.4)
    else:
        box(COL['flat'], X0, X1, Yf, Yb, wh, wh + 0.2)
        box(COL['cap'], X0, X1, Yb - 0.25, Yb, wh + 0.2, wh + 0.8)        # back parapet
        cyl(COL['tank'], (X0 + 1.5, Yb - 2.2), 0.6, wh + 0.2, wh + 1.5)   # tinaco
# yard walls between the plots and a few yard things
for xw in (0, 180, 400, 560):
    box(COL['cap'], xw / 26 - 0.1, xw / 26 + 0.1, -7.5, T_Y0 - 0.3, 0, 1.8)
for (X, Y) in [(4.0, -3.0), (17.5, -2.5)]:
    box(COL['trunk'], X - .12, X + .12, Y - .12, Y + .12, 0, 2.2); sphere(COL['leaf2'], (X, Y, 3.2), 1.5)
mark('square_row', 9, -12, 7)

# terrace back-row house (village model 496..656, base -16, 2 storeys, its back to the lane-foot walk)
X0, X1, Yf = 496 / 26, 656 / 26, 16 / 13
box(HOUSE[3], X0 + 0.05, X1, Yf, Yf + 9, -1, 7.0)
gable(COL['roof'], frame(((X0 + X1) / 2, Yf), (1, 0), (0, -1)), -(X1 - X0) / 2, (X1 - X0) / 2, 0, 9, 7.0, 1.5)
P = frame((X0, Yf + 4.5), (0, 1), (-1, 0))                                # west gable end faces the market
lbox(COL['win'], P, -1.2, -0.3, -0.06, 0.01, 4.2, 5.3)

# ------------------------------------------------------------------ climbing lane foot (same geometry as climbing_lane_straight_blender.py)
HEAD = 15.0; LANE_W = 3.6; T, R = 0.45, 0.17; STEPS, LAND = 8, 1.6
a_ = math.radians(HEAD); D = np.array([math.sin(a_), math.cos(a_)]); RT = np.array([math.cos(a_), -math.sin(a_)])
START = np.array(plan(450, -276, TERR))       # lane foot (Matt's pin)
off_wall = LANE_W / 2 + 0.55


def lane_piece(s0, s1, top):
    c = START + D * (s0 + s1) / 2; ln = s1 - s0
    P = frame(c, D, -RT)                       # u along the lane, v to the right
    lbox(COL['step'] if s1 - s0 < 1 else COL['pave'], P, -ln / 2, ln / 2, -LANE_W / 2, LANE_W / 2, top - 3, top)
    lbox(COL['stone'], P, -ln / 2, ln / 2, off_wall - 0.55, off_wall + 0.55, top - 5, top + 0.45)
    for sd in (-0.4, 0.4):
        lbox(COL['cap'], P, -ln / 2, ln / 2, off_wall + sd - 0.15, off_wall + sd + 0.15, top + 0.45, top + 0.57)
    lbox(COL['water'], P, -ln / 2, ln / 2, off_wall - 0.25, off_wall + 0.25, top + 0.45, top + 0.5)


lane_piece(-4.0, 0.0, TERR)
s, z = 0.0, TERR
for f in range(4):
    for k in range(STEPS):
        lane_piece(s + k * T, s + (k + 1) * T, z + (k + 1) * R)
        P = frame(START + D * (s + k * T + 0.03), D, -RT)
        lbox(COL['riser'], P, -0.04, 0.04, -LANE_W / 2, LANE_W / 2, z + k * R, z + (k + 1) * R + 0.005)
    s += STEPS * T; z += STEPS * R
    lane_piece(s, s + LAND, z); s += LAND
mark('lane_foot', *START, TERR)


def lane_z(sv):
    if sv <= 0:
        return TERR
    ss, zz = 0.0, TERR
    for f in range(4):
        if sv <= ss + STEPS * T:
            return zz + math.ceil((sv - ss) / T - 1e-6) * R
        ss += STEPS * T; zz += STEPS * R
        if sv <= ss + LAND:
            return zz
        ss += LAND
    return zz


def house(O, F, w, depth, base, height, col, shop=False):
    return S.house(O, F, w, depth, base, height, col, 'gable', shop)


MAIN = [(1.0, 4.4, 3.4, True), (5.7, 4.6, 6.2, False), (10.9, 5.4, 8.6, False), (20.0, 3.8, 3.4, False)]
for n, (sc, w, hh, shop) in enumerate(MAIN):
    O = START + D * sc - RT * (LANE_W / 2 + 0.7)
    P = house(O, RT, w, 6.0, lane_z(sc) - 0.1, hh, HOUSE[n % len(HOUSE)], shop)
    if n == 0:   # its south side wall faces the market: a side door and a window onto it
        Ps = frame(START + D * (sc - w / 2) - RT * (LANE_W / 2 + 0.7 + 3.0), RT, -D)
        lbox(COL['door'], Ps, -0.5, 0.5, -0.06, 0.01, TERR, TERR + 2.1)
mark('lane_house', *(START + D * 1.0 - RT * 5.5), TERR + 5)

# ------------------------------------------------------------------ the market
# covered hall (mercado): open arcade facing south onto the plaza, built into the bank behind
Hx0, Hx1, Hy0, Hd, Hh = HALL['X0'], HALL['X1'], HALL['Y0'], HALL['dep'], HALL['h']
WALLC = (232, 222, 200)
box(WALLC, Hx0, Hx1, Hy0 + Hd - 0.4, Hy0 + Hd, TERR - 0.5, TERR + Hh)               # back wall
for xs in (Hx0, Hx1 - 0.4):
    box(WALLC, xs, xs + 0.4, Hy0, Hy0 + Hd, TERR - 0.5, TERR + Hh)                  # end walls
for k in range(5):                                                                 # arcade piers
    xp = Hx0 + 0.2 + k * (Hx1 - Hx0 - 0.4) / 4
    box(WALLC, xp - 0.3, xp + 0.3, Hy0 - 0.04, Hy0 + 0.46, TERR, TERR + Hh - 0.95)
box(WALLC, Hx0, Hx1, Hy0, Hy0 + 0.5, TERR + Hh - 0.9, TERR + Hh)                    # lintel band (sign space)
box(COL['pave2'], Hx0 + 0.4, Hx1 - 0.4, Hy0 + 0.5, Hy0 + Hd - 0.4, TERR - 0.3, TERR + 0.15)
gable(COL['roof'], frame(((Hx0 + Hx1) / 2, Hy0), (1, 0), (0, -1)), -(Hx1 - Hx0) / 2, (Hx1 - Hx0) / 2, 0, Hd, TERR + Hh, 1.5, 0.5)
for k in range(3):                                                                 # counters inside (fondas, carne, queso)
    xc = Hx0 + 0.9 + k * 2.15
    box(COL['wood'], xc, xc + 1.7, Hy0 + 2.6, Hy0 + 3.4, TERR + 0.15, TERR + 1.05)
mark('hall', (Hx0 + Hx1) / 2, Hy0, TERR + Hh + 1.6)

# stalls (puestos) with lonas along the edges, open aisle through the middle (tianguis rule)
def stall(n, X, Y, face, w=2.2, d=1.5):
    F = {'N': (0, 1), 'S': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[face]
    U = (-F[1], F[0]); P = frame((X, Y), U, F)
    lbox(COL['wood'], P, -w / 2, w / 2, 0.2, 0.2 + 0.8, TERR, TERR + 0.9)                 # table
    for (u, v) in [(-w / 2, 0), (w / 2, 0), (-w / 2, d), (w / 2, d)]:
        lbox(COL['iron'], P, u - 0.04, u + 0.04, v - 0.04, v + 0.04, TERR, TERR + 2.2 + 0.25 * (v > 0))
    c = LONA[n % len(LONA)]                                                                  # sloped lona
    a, b, cc, dd = P(-w / 2 - 0.2, -0.3), P(w / 2 + 0.2, -0.3), P(w / 2 + 0.2, d + 0.1), P(-w / 2 - 0.2, d + 0.1)
    z0, z1 = TERR + 2.15, TERR + 2.5
    add(c, [(*a, z0), (*b, z0), (*cc, z1), (*dd, z1), (*a, z0 + 0.06), (*b, z0 + 0.06), (*cc, z1 + 0.06), (*dd, z1 + 0.06)], BOXF)


STALLS = [(2.9, 4.0, 'E'), (2.9, 7.2, 'E'),                         # west row (backs to the parapet)
          (5.6, 2.2, 'N'), (8.4, 2.2, 'N'), (11.2, 2.2, 'N'), (14.0, 2.2, 'N'),   # south row (backs to the front wall)
          (17.4, 4.2, 'W'), (17.4, 7.0, 'W'),                       # east row, south of the walk in
          (10.6, 14.6, 'S')]                                        # one under the lane house's side wall
for n, (X, Y, fc) in enumerate(STALLS):
    stall(n, X, Y, fc)
mark('stalls_s', 9.8, 2.2, TERR + 2.6); mark('stalls_w', 2.9, 5.6, TERR + 2.6); mark('stalls_e', 17.4, 5.6, TERR + 2.6)
mark('aisle', 9.5, 9.5, TERR)

# big shade tree, public tap (pila), two lamps, benches
TX, TY = -0.6, 5.2                       # on the bank at the plaza's west edge, shading the west stalls
TZ = float(ground(TX, TY))
cyl(COL['trunk'], (TX, TY), 0.3, TZ, TZ + 3.4, 8)
sphere(COL['leaf'], (TX, TY, TZ + 5.0), 3.0, 0.7, 10); sphere(COL['leaf2'], (TX + 1.4, TY - 0.6, TZ + 4.5), 1.8, 0.7, 8)
mark('tree', TX, TY, TZ + 7.4)
box(COL['stone'], 13.4, 14.8, 13.0, 13.9, TERR, TERR + 0.7); box(COL['water'], 13.55, 14.65, 13.15, 13.75, TERR + 0.7, TERR + 0.72)
box(COL['iron'], 14.05, 14.15, 13.7, 13.85, TERR + 0.7, TERR + 1.4)
mark('pila', 14.1, 13.4, TERR + 1.4)
for (X, Y) in [(9.3, 12.8), (16.0, 10.0)]:
    cyl(COL['iron'], (X, Y), 0.08, TERR, TERR + 3.6, 6); box((250, 220, 140), X - 0.2, X + 0.2, Y - 0.2, Y + 0.2, TERR + 3.6, TERR + 4.0)
box(COL['wood'], 3.0, 4.8, 13.4, 13.8, TERR, TERR + 0.45)

# west steps: up from the terrace onto the slope and on to the back gardens' path (+7.5)
SX_A, SX_B, SY_ = T_X0, GARD_X, 11.0
n_st = int(round((7.3 - TERR) / 0.18)); run = (SX_A - SX_B - 1.4) / n_st
for k in range(n_st):
    xa = SX_A - k * run
    xl = xa - run if k != n_st // 2 else xa - run - 1.4
    top = TERR + (k + 1) * 0.18
    box(COL['step'], xl, xa, SY_ - 0.9, SY_ + 0.9, TERR - 1, top)
    box(COL['riser'], xa - 0.05, xa, SY_ - 0.9, SY_ + 0.9, top - 0.18, top + 0.004)
    for sd in (-1.05, 1.05):                                     # low side walls stepping up with the flight
        box(COL['cap'], xl, xa, SY_ + sd - 0.15, SY_ + sd + 0.15, TERR - 1, top + 0.7)
    if k == n_st // 2:
        SX_A -= 1.4
mark('west_steps', -2.5, SY_, 5.4)
mark('garden_path', -8.6, 22, 7.5)

# people for scale (1.65 m)
for (X, Y) in [(8.0, 9.0), (12.0, 7.0), (15.0, 13.0)]:
    cyl(COL['person'], (X, Y), 0.25, TERR, TERR + 1.4, 8); sphere(COL['person'], (X, Y, TERR + 1.55), 0.17, 1.0, 6)

# trees: hill behind, gardens, west slope
rng = np.random.default_rng(5)
for (X, Y, r) in [(-9.5, 30, 2.0), (-11, 16, 1.6), (-10.2, 4, 1.5), (-3.5, 24, 1.8), (-1.0, 30, 2.2), (4.0, 27, 2.0),
                  (-4, 0, 1.3), (-11.5, -8, 1.7), (-2.0, 20.5, 1.4), (7.0, 30, 2.3)]:
    h = float(ground(X, Y)); cyl(COL['trunk'], (X, Y), 0.18, h, h + 2.4, 6); sphere(COL['leaf'] if r > 1.7 else COL['leaf2'], (X, Y, h + 2.4 + r * 0.8), r)
for (X, Y) in [(-11.0, 10), (-11.4, 13), (-10.8, 21)]:              # huerto rows in the back gardens
    for k in range(5):
        h = 7.5; box((90, 140, 70), X - 0.3 + k * 0.7 - 1.4, X + 0.0 + k * 0.7 - 1.4, Y - 1.2, Y + 1.2, h, h + 0.5)

S.render(OUT, 'market', (SX0, SY0, SX1, SY1), SCALE, SAMPLES)
print('done')
