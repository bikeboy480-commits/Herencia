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
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh  # noqa: F401  (import after bpy)
import numpy as np
from mathutils import Vector

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SAMPLES = int(ARGS.get('samples', 20)); SCALE = float(ARGS.get('scale', 2))
SX0, SY0, SX1, SY1 = -320, -512, 560, 32          # market section window (screen px, 1x)
TH = math.atan(0.5); K = 1 / math.cos(TH)


def scr(X, Y, h):
    return (26.0 * X, -13.0 * Y - 26.0 * h)


def plan(x, y, h):
    return (x / 26.0, -(y + 26.0 * h) / 13.0)


# ------------------------------------------------------------------ scene + batched geometry
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
root = bpy.data.objects.new('GAME_SCALE', None); scn.collection.objects.link(root)
MATS = {}


def mat(col):
    key = 'c%d_%d_%d' % tuple(int(c) for c in col)
    if key not in MATS:
        m = bpy.data.materials.new(key); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in col], 1); b.inputs['Roughness'].default_value = 1
        MATS[key] = m
    return MATS[key]


PARTS = {}
_n = [0]


def add(col, verts, faces):
    v, f = PARTS.setdefault(tuple(int(c) for c in col), ([], []))
    o = len(v); v.extend(verts); f.extend([[i + o for i in fc] for fc in faces])


BOXF = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def quad_box(col, pts, z0, z1):
    """pts: 4 plan corners (counter-clockwise)."""
    _n[0] += 1; e = 0.002 * (1 + _n[0] % 4)            # coincident faces render black in Cycles
    cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
    pts = [(x + (cx - x) * e, y + (cy - y) * e) for x, y in pts]
    add(col, [(x, y, z0 + e) for x, y in pts] + [(x, y, z1 - e) for x, y in pts], BOXF)


def box(col, X0, X1, Y0, Y1, z0, z1):
    quad_box(col, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], z0, z1)


def frame(O, U, F):
    """Local frame: O origin (plan), U unit along the front, F unit pointing OUT of the front."""
    O, U, F = map(np.asarray, (O, U, F))
    return lambda u, v: tuple(O + U * u - F * v)


def lbox(col, P, u0, u1, v0, v1, z0, z1):
    quad_box(col, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], z0, z1)


def gable(col, P, u0, u1, v0, v1, z, rise, o=0.35):
    vm = (v0 + v1) / 2
    a, b = P(u0 - o, v0 - o), P(u1 + o, v0 - o); c, d = P(u1 + o, vm), P(u0 - o, vm); e_, f_ = P(u1 + o, v1 + o), P(u0 - o, v1 + o)
    add(col, [(*a, z), (*b, z), (*c, z + rise), (*d, z + rise), (*e_, z), (*f_, z)], [[0, 1, 2, 3], [3, 2, 4, 5], [0, 3, 5], [1, 4, 2]])


def sphere(col, c, r, sz=0.85, n=8):
    v, f = [], []
    for i in range(n + 1):
        th = math.pi * i / n
        for j in range(n * 2):
            ph = 2 * math.pi * j / (n * 2)
            v.append((c[0] + r * math.sin(th) * math.cos(ph), c[1] + r * math.sin(th) * math.sin(ph), c[2] + r * sz * math.cos(th)))
    for i in range(n):
        for j in range(n * 2):
            a = i * n * 2 + j; b = i * n * 2 + (j + 1) % (n * 2)
            f.append([a, b, b + n * 2, a + n * 2])
    add(col, v, f)


def cyl(col, c, r, z0, z1, n=12):
    v = [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n), z) for z in (z0, z1) for k in range(n)]
    add(col, v, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))])


COL = dict(pave=(204, 194, 176), pave2=(188, 178, 160), yard=(176, 152, 116), grass=(112, 142, 80), garden=(124, 150, 86),
           path=(184, 160, 120), stone=(156, 146, 132), cap=(196, 188, 172), roof=(178, 88, 58), flat=(200, 192, 178),
           door=(86, 56, 40), win=(52, 44, 44), wood=(132, 96, 64), water=(70, 140, 205), step=(198, 186, 166),
           riser=(132, 120, 106), trunk=(96, 70, 52), leaf=(66, 116, 62), leaf2=(84, 130, 66), person=(236, 236, 240),
           tank=(60, 90, 140), iron=(50, 50, 54))
HOUSE = [(230, 214, 190), (214, 150, 120), (120, 170, 160), (226, 196, 120), (200, 120, 140), (150, 160, 200),
         (236, 236, 228), (200, 170, 130), (170, 110, 150), (226, 170, 110)]
LONA = [(214, 80, 70), (230, 170, 60), (70, 140, 170), (120, 170, 80), (200, 110, 160), (236, 120, 60), (90, 110, 190)]
MARKS = {}           # name -> screen (x, y) 1x, for the labelled sheet


def mark(name, X, Y, h):
    MARKS[name] = scr(X, Y, h)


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


# terrain grid with per-face colours; steep faces read as stone walls
RES = 0.2
gx = np.arange(SX0 / 26 - 2, SX1 / 26 + 2, RES); gy = np.arange(-24, 42, RES)
GX, GY = np.meshgrid(gx, gy); H = ground(GX, GY)
ny, nx = H.shape
verts = np.c_[GX.ravel(), GY.ravel(), H.ravel()]
ii = np.arange(ny * nx).reshape(ny, nx)
faces = np.stack([ii[:-1, :-1], ii[:-1, 1:], ii[1:, 1:], ii[1:, :-1]], -1).reshape(-1, 4)
cxs = (GX[:-1, :-1] + RES / 2).ravel(); cys = (GY[:-1, :-1] + RES / 2).ravel()
hq = np.stack([H[:-1, :-1], H[:-1, 1:], H[1:, 1:], H[1:, :-1]], -1).reshape(-1, 4)
steep = (hq.max(1) - hq.min(1)) > 0.5
fcol = np.array([zone_col(x, y, 0) for x, y in zip(cxs, cys)], float)
fcol[steep] = COL['stone']
fcol *= (0.96 + 0.08 * np.random.default_rng(3).random((len(fcol), 1)))
me = bpy.data.meshes.new('terrain')
me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
me.loops.add(len(faces) * 4); me.loops.foreach_set('vertex_index', faces.ravel())
me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, len(faces) * 4, 4)); me.polygons.foreach_set('loop_total', np.full(len(faces), 4))
me.update(); me.validate()
ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER')
ca.data.foreach_set('color', np.repeat(np.c_[(fcol / 255) ** 2.2, np.ones(len(fcol))], 4, axis=0).ravel())
terr = bpy.data.objects.new('terrain', me); scn.collection.objects.link(terr); terr.parent = root
mt = bpy.data.materials.new('terrain'); mt.use_nodes = True
bs = mt.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 1.0
vc = mt.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'col'; mt.node_tree.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
terr.data.materials.append(mt)

# ------------------------------------------------------------------ retaining walls with caps (crisp edges over the terrain steps)
def wall_run(X0, Y0, X1, Y1, z_top, z_bot, w=0.5, cap=True, par=0.0):
    L = math.hypot(X1 - X0, Y1 - Y0); U = ((X1 - X0) / L, (Y1 - Y0) / L); N = (-U[1], U[0])
    p = lambda a, b: (X0 + U[0] * a + N[0] * b, Y0 + U[1] * a + N[1] * b)  # noqa: E731
    quad_box(COL['stone'], [p(0, -w / 2), p(L, -w / 2), p(L, w / 2), p(0, w / 2)], z_bot, z_top + par)
    if cap:
        quad_box(COL['cap'], [p(-0.05, -w / 2 - 0.08), p(L + 0.05, -w / 2 - 0.08), p(L + 0.05, w / 2 + 0.08), p(-0.05, w / 2 + 0.08)], z_top + par, z_top + par + 0.12)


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
    U = np.array([-F[1], F[0]]); P = frame(O, U, F); hw = w / 2
    lbox(col, P, -hw, hw, 0, depth, base - 6, base + height)
    gable(COL['roof'], P, -hw, hw, 0, depth, base + height, 1.3, 0.35)
    du = -w * 0.22
    lbox(COL['door'], P, du - 0.5, du + 0.5, -0.06, 0.01, base, base + 2.2)
    for fl in range(4):
        if 1.0 + fl * 3.0 + 1.2 > height - 0.3:
            break
        for wu in ((w * 0.22,) if fl == 0 else (-w * 0.22, w * 0.22)):
            z0 = base + 1.0 + fl * 3.0
            lbox(COL['win'], P, wu - 0.45, wu + 0.45, -0.06, 0.01, z0, z0 + 1.2)
    if shop:
        lbox((226, 150, 70), P, du - 1.0, du + 1.9, -1.0, 0.0, base + 2.5, base + 2.7)
    return P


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

# ------------------------------------------------------------------ build meshes, light, camera, render
for col, (v, f) in PARTS.items():
    me = bpy.data.meshes.new('m'); me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new('m', me); scn.collection.objects.link(o); o.parent = root
    o.data.materials.append(mat(col))
sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 4.5; sd.angle = math.radians(2)
sun = bpy.data.objects.new('sun', sd); scn.collection.objects.link(sun)
sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('sky'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.68, 0.85, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
scn.world = w
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
scn.view_settings.view_transform = 'Standard'
root.scale = (1, K, K)
cd = bpy.data.cameras.new('game_camera'); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_end = 3000
cd.ortho_scale = (SX1 - SX0) / 26
cam = bpy.data.objects.new('game_camera', cd); scn.collection.objects.link(cam); scn.camera = cam
cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
up = Vector((0, math.sin(TH), math.cos(TH))); fwd = Vector((0, math.cos(TH), -math.sin(TH)))
cam.location = Vector(((SX0 + SX1) / 2 / 26, 0, 0)) + up * (-((SY0 + SY1) / 2) / 26.0) - fwd * 900
scn.render.resolution_x, scn.render.resolution_y = int((SX1 - SX0) * SCALE), int((SY1 - SY0) * SCALE)
scn.render.filepath = str(OUT / 'market-model-2x.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'market.blend'))
json.dump(dict(window=[SX0, SY0, SX1, SY1], scale=SCALE, marks=MARKS), open(OUT / 'market-marks.json', 'w'), indent=1)
bpy.ops.render.render(write_still=True)
print('done')
