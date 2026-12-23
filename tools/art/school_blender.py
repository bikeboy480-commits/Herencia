"""School and basketball court (cancha), east side of the village: Blender guide at the game camera.

python tools/art/school_blender.py [--samples=20] [--scale=2] OUTDIR

Window x 1600..2912, y 1144..1944 (square canvas px). The left edge is main street's right edge (main street section
x 1200), so its two side streets and the river walk run straight on. Layout source: village model draft 2 (approved
2026-12-18), places 'small school', 'cancha' and open lot OL4.

Not every front faces the camera (Matt 2026-12-22: that looks "videogamey"). The court and the street run at an angle and
the two school blocks open around the yard like a V. Houses keep right angles (Matt, same day): forward, sideways (gable
end to the camera, the door side shows only as a step and a small roof) or seen from the back.

Levels: school yard -1.7, street -2.1, court -3.9, river walk -4.6, water -7. The benches are cut into the bank between
the street and the court. Paving fades to dirt going east.

Ways in and out:
  left edge   side street 1 (y about 1360), side street 2 (y about 1585), river walk (y about 1785)
  top edge    path up to the coffee edge (loop B), closed until that area exists

Writes OUTDIR/school.blend, -model-2x.png, -marks.json and -walk.json (read by layout_sheet.py).
"""
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, Scene, frame  # noqa: E402
from hillside_kit import fade, lamp, on_way, samples, steps, street_h, way_colour  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
WINDOW = (1600, 1144, 2912, 1944)
S = Scene(); FOOT = []
rng = np.random.default_rng(5)
YARD_H, STREET_H, COURT_H, WALK_H, WATER_H = -1.7, -2.1, -3.9, -4.6, -7.0
GREEN, CLAY, LINE = (70, 128, 104), (176, 96, 70), (240, 238, 226)
WIRE, CONC = (150, 158, 156), (190, 188, 180)
CA = np.radians(-11.0); CC = np.array((87.5, -118.3))     # court: angle and centre; slab 22 x 12 m
CU, CN = np.array((np.cos(CA), np.sin(CA))), np.array((-np.sin(CA), np.cos(CA)))
HU, HV = 11.0, 6.0
C = frame(CC, CU, -CN)                                    # court frame: u along the court, v up the bank to the street


def rect(P, u0, u1, v0, v1):
    return [tuple(float(c) for c in P(u, v)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


def slope(u0, u1, v0, v1, h0, h1):
    return [(*q, h) for q, h in zip(rect(C, u0, u1, v0, v1), (h0, h0, h1, h1))]


def turned(x, y, deg):
    """Frame of a building whose front centre is (x, y) and whose front is turned deg from the camera (+ = looks right)."""
    t = np.radians(deg); f = np.array((np.sin(t), -np.cos(t)))
    return frame((x, y), (-f[1], f[0]), f), tuple(f)


def bank(X):
    """River wall face: straight at main street, swinging out east of the court."""
    t = np.clip((np.asarray(X, float) - 82) / 18, 0, 1); return -131.2 - 1.7 * t * t * (3 - 2 * t)


WAYS = {
    'street_1': [(60, -100.6, None, 5.6), (67, -101.6, None, 5.0), (73, -104.6, STREET_H, 4.2), (80, -106.5, STREET_H, 3.6), (88, -108.0, STREET_H, 3.4),
                 (96, -109.7, STREET_H, 3.0), (102.4, -110.4, STREET_H, 2.6)],
    'street_2': [(60, -115.3, None, 4.8), (66, -115.8, None, 4.2), (71.6, -117.4, None, 3.2), (77.2, -116.6, COURT_H, 2.6)],
    'west_path': [(73.0, -104.8, STREET_H, 2.4), (71.9, -110.4, None, 2.2), (72.0, -116, None, 2.2), (70.9, -122, None, 2.2), (71.4, -127.6, WALK_H, 2.4)],
    'river_walk': [(60, -128.2, WALK_H, 5.2), (69, -128.2, WALK_H, 4.4), (80, -128.0, WALK_H, 3.2), (90, -128.8, WALK_H, 2.6), (98, -130.0, WALK_H, 2.2), (103.4, -129.8, WALK_H, 2.0)],
    'east_path': [(102.0, -110.6, STREET_H, 2.0), (102.0, -115.0, COURT_H, 1.9), (101.2, -120, COURT_H, 1.8), (102.0, -125.4, COURT_H, 1.7), (103.4, -129.8, WALK_H, 1.7)],
    'east_door': [(97.4, -120.1, COURT_H, 2.0), (101.4, -120.0, COURT_H, 1.8)],
    'coffee_path': [(106.6, -82, 0.6, 1.4), (106.3, -88, 0.4, 1.4), (106.3, -93.4, 0.2, 1.5)],
    'coffee_foot': [(106.3, -98.8, YARD_H, 1.5), (105.6, -102.2, -1.9, 1.6), (103.6, -106.4, -2.0, 1.7), (102.2, -110.2, STREET_H, 1.9)],
    'row2_door': [(69.9, -109.6, None, 1.5), (71.9, -110.2, None, 1.6)],
    'end_door': [(105.6, -110.8, -2.3, 1.5), (102.2, -110.8, -2.2, 1.8)],
    'lot_way': [(101.4, -121.5, COURT_H, 1.6), (105.5, -121.5, COURT_H, 1.6)],
    'river_stairs_foot': [(82.2, -124.8, WALK_H, 1.8), (81.8, -128.0, WALK_H, 1.8)],
    'back_door': [(71.4, -119.6, None, 1.6), (66.2, -119.2, None, 1.5)],
}
STEPS = dict(coffee_steps=(105.6, 107.0, -93.2, -99.0, 0.2, YARD_H, 11))
SCHOOL = [(75.0, -96.0), (75.4, -102.6), (89.6, -105.6), (102.6, -107.6), (104.2, -98.4), (98.0, -90.9), (75.0, -90.9)]       # school grounds
PATIO = [(75.6, -99.8), (75.9, -102.7), (89.6, -105.5), (102.2, -107.4), (101.2, -103.6), (93.2, -97.1), (89.4, -97.3), (78.0, -100.0)]
YARDS = dict(patio=dict(poly=PATIO, h=YARD_H), gate=dict(poly=[(77.4, -102.2), (80.2, -102.8), (79.6, -106.2), (77.0, -105.6)], h=-1.9),
             court=dict(poly=rect(C, -HU, HU, -HV, HV), h=COURT_H), court_stairs=dict(poly=slope(-1.0, 1.0, HV - 0.6, HV + 3.2, COURT_H, STREET_H)),
             river_stairs=dict(poly=slope(-5.0, -3.2, -HV - 4.2, -HV + 0.6, WALK_H, COURT_H)))
LINES = {k: samples(v) for k, v in WAYS.items()}


def inside(X, Y, poly):
    c = np.zeros(np.shape(X), bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if y0 != y1:
            c ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return c


def court_uv(X, Y):
    dx, dy = X - CC[0], Y - CC[1]; return dx * CU[0] + dy * CU[1], dx * CN[0] + dy * CN[1]


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float); u, v = court_uv(X, Y)
    h = np.interp(v, [-8.4, -6.2, 6.1, 8.3], [WALK_H, COURT_H, COURT_H, STREET_H])
    h = np.where(v > 8.3, np.interp(Y, [-108, -103, -90.6, -88.0, -82], [STREET_H, -1.8, YARD_H, 0.2, 0.6]), h)
    h = np.where(inside(X, Y, SCHOOL), YARD_H, h)
    k = np.clip(X - 104.6, 0, 1); hill = np.interp(Y, [-103.0, -99.0, -93.2, -82], [-1.9, YARD_H, 0.2, 0.6]); h = np.where(Y > -103, h * (1 - k) + hill * k, h)
    west = np.where(Y < -127, WALK_H, np.where(Y < -125, np.interp(Y, [-127, -125], [WALK_H, float(street_h(-125.0))]), street_h(Y)))
    k = np.clip((X - 73.0) / 2.2, 0, 1); h = west * (1 - k) + h * k
    for x0, x1, yt, yf, _, hf, _ in STEPS.values():
        h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), hf - 0.4, h)
    h = np.where((np.abs(u) < 1.3) & (v > HV) & (v < HV + 2.4), COURT_H - 0.3, h); h = np.where((np.abs(u + 4.1) < 1.2) & (v < -HV) & (v > -HV - 2.0), WALK_H - 0.3, h)
    return np.where(Y < bank(X), WATER_H - 0.5, h)


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    c = np.tile(np.array((116, 142, 82), float), (len(X), 1)); way = way_colour(-((X - 62) * 1.7 + 14))
    c[(X > 61) & (X < 73) & (Y > -112.6) & (Y < -103.6)] = COL['yard']; c[(X > 61) & (X < 71) & (Y > -126.6) & (Y < -118)] = COL['yard']      # yards, as on main street
    c[(X > 61) & (X < 73) & (Y > -101) & (Y < -97.4)] = COL['yard']; c[inside(X, Y, [(104.4, -107.8), (111.6, -107.8), (111.6, -114.2), (104.4, -114.2)])] = COL['yard']
    c[inside(X, Y, PATIO)] = CONC; c[inside(X, Y, YARDS['court']['poly'])] = CONC
    for name, line in LINES.items():
        m, _ = on_way(X, Y, line); m &= c[:, 0] != CONC[0]; c[m] = way[m]
    return c


S.terrain(ground, colour, 60, 114, -140, -80, res=0.14, steep_dz=0.3)
S.box(COL['water'], 58, 116, -144, -131.22, WATER_H - 0.2, WATER_H)
for a in np.arange(60, 97, 3.0):                                            # town wall, then a plain earth bank
    S.wall_run(a, float(bank(a)), a + 3.0, float(bank(a + 3.0)), WALK_H, WATER_H - 0.6, 0.5, par=0.1)


# ------------------------------------------------------------------ helpers
def block(name, poly, h, top):
    xs, ys = zip(*poly); FOOT.append(dict(name=name, x=[min(xs), max(xs)], y=[min(ys), max(ys)], poly=[tuple(map(float, q)) for q in poly], h=h, top=top))


def fence(x0, y0, x1, y1, h, low=0.5, hi=1.9, name='fence'):
    """Block base with wire mesh on posts. Drawn as posts and rails so the ground behind stays readable."""
    S.wall_run(x0, y0, x1, y1, h + low, h - 0.9, 0.22, cap=False, col=CONC)
    L = float(np.hypot(x1 - x0, y1 - y0)); n = max(1, int(round(L / 2.2)))
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n; S.box(WIRE, x - 0.04, x + 0.04, y - 0.04, y + 0.04, h + low, h + hi)
    for z in (hi - 0.05, (hi + low) / 2):
        S.wall_run(x0, y0, x1, y1, h + z + 0.03, h + z - 0.02, 0.05, cap=False, col=WIRE)
    nx, ny = -(y1 - y0) / L * 0.14, (x1 - x0) / L * 0.14
    block(name, [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], h, h + low)


def house(name, x, y, deg, w, dep, h, hgt, col, roof, door_u=None, shop=False, tinaco=True):
    P, f = turned(x, y, deg); S.house((x, y), f, w, dep, h, hgt, col, roof, shop=shop, door_u=door_u, sink=3); top = h + hgt
    block(name, rect(P, -w / 2, w / 2, 0, dep), h, top + (0.7 if roof == 'flat' else 1.3)); S.mark(name, x, y, top)
    if roof == 'flat' and tinaco:
        S.cyl((36, 36, 40), P(w / 2 - 1.0, dep - 1.1), 0.55, top + 0.2, top + 1.5)
    if abs(deg) <= 90:                                                      # swept earth in front of the door
        YARDS['front_' + name] = dict(poly=rect(P, -w / 2 + 0.2, w / 2 - 0.2, -1.5, -0.05), h=h)
    return P


def sideways(name, x, y, deg, w, dep, h, hgt, col, roof, door_u):
    """House turned a quarter: windows in the wall we see, a step and a small roof stick out on the door side."""
    P = house(name, x, y, deg, w, dep, h, hgt, col, roof, door_u=door_u)
    S.lbox((226, 150, 70), P, door_u - 0.9, door_u + 0.9, -0.95, 0, h + 2.35, h + 2.5); S.lbox(CONC, P, door_u - 0.7, door_u + 0.7, -0.6, 0, h - 0.3, h + 0.16)
    x0, x1 = sorted((x, P(0, dep)[0])); y0 = y - w / 2
    for a in (x0 + dep * 0.28, x0 + dep * 0.72):
        S.box(COL['win'], a - 0.45, a + 0.45, y0 - 0.06, y0 + 0.02, h + 1.0, h + 2.1)


# ------------------------------------------------------------------ the last houses of the east block, each its own way
house('row1_a', 64.7, -97.6, 0, 5.0, 5.6, street_h(-97.6), 3.3, fade(3, -6), 'gable', door_u=-1.0)
house('gate_shop', 70.6, -98.3, 0, 5.0, 5.4, street_h(-98.6), 3.2, fade(6, -10), 'flat', door_u=-0.6, shop=True)
sideways('row2', 69.2, -109.8, 90, 5.4, 6.0, float(street_h(-110.4)), 3.0, fade(5, -10), 'gable', 0.4)
# this one looks up at side street 2, so the river walk sees its back: washing line, sink, back window
house('row3', 65.4, -120.4, 180, 6.0, 4.6, float(street_h(-122.0)), 3.0, fade(2, -12), 'flat', door_u=0.8)
BF, _ = turned(65.4, -125.0, 0); bh = float(street_h(-124.6))
S.lbox(COL['win'], BF, 0.6, 1.7, -0.08, 0.02, bh + 1.2, bh + 2.1); S.lbox(COL['door'], BF, -1.9, -1.0, -0.08, 0.02, bh, bh + 2.1)
S.lbox(CONC, BF, -0.6, 0.4, -0.75, -0.05, bh, bh + 0.85)
for u in (-2.6, 2.6):
    S.lbox(COL['wood'], BF, u - 0.05, u + 0.05, -1.5, -1.4, bh - 0.4, bh + 2.0)
for i, col in enumerate([(236, 236, 230), (214, 90, 80), (90, 140, 190), (236, 200, 90)]):
    S.lbox(col, BF, -2.2 + i * 1.1, -1.4 + i * 1.1, -1.47, -1.43, bh + 1.0, bh + 1.9)
S.lbox(WIRE, BF, -2.6, 2.6, -1.47, -1.43, bh + 1.9, bh + 1.94)
sideways('street_end', 106.4, -110.4, -90, 5.0, 5.0, -2.3, 2.9, fade(1, -46), 'tin', 0.3)

# ------------------------------------------------------------------ school: two blocks that open around the yard, toilets, flag
WALL, BASE = (232, 226, 206), (46, 122, 112)


def school_block(name, x, y, deg, w, dep, hgt, rooms, porch=1.4):
    """rooms: list of (width, door first?) from left to right."""
    P, _ = turned(x, y, deg); top = YARD_H + hgt; hw = w / 2
    S.lbox(WALL, P, -hw, hw, 0, dep, YARD_H - 1, top); S.lbox(BASE, P, -hw - 0.02, hw + 0.02, -0.04, 0.1, YARD_H, YARD_H + 1.0)
    S.lbox(BASE, P, -hw - 0.04, -hw + 0.1, 0, dep, YARD_H, YARD_H + 1.0); S.lbox(BASE, P, hw - 0.1, hw + 0.04, 0, dep, YARD_H, YARD_H + 1.0)
    S.lbox(CONC, P, -hw - 0.3, hw + 0.3, -porch, dep + 0.2, top, top + 0.22); a = -hw
    for rw in rooms:
        S.lbox(COL['door'], P, a + 0.5, a + 1.5, -0.1, 0, YARD_H, YARD_H + 2.15)
        if rw > 3:
            S.lbox(COL['win'], P, a + 2.0, a + rw - 0.4, -0.1, 0, YARD_H + 1.1, YARD_H + 2.3)
            for q in np.linspace(a + 2.0, a + rw - 0.4, 4)[1:-1]:
                S.lbox((226, 226, 220), P, q - 0.05, q + 0.05, -0.13, 0, YARD_H + 1.1, YARD_H + 2.3)
        if porch > 1:
            S.lbox((210, 206, 190), P, a + 0.05, a + 0.25, -porch + 0.1, -porch + 0.3, YARD_H, top)
        a += rw
    block(name, rect(P, -hw, hw, 0, dep), YARD_H, top + 0.2); S.mark(name, *P(0, 0), top)
    YARDS['walk_' + name] = dict(poly=rect(P, -hw, hw, -1.6, -0.05), h=YARD_H)


school_block('classrooms', 84.8, -98.8, 13, 10.8, 5.4, 3.1, [5.4, 5.4])
school_block('classroom_b', 97.0, -100.4, -36, 9.4, 5.2, 3.1, [5.6, 3.8])
school_block('toilets', 76.9, -98.6, 6, 2.2, 3.4, 2.5, [1.1, 1.1], 0.3)
S.cyl((36, 36, 40), (76.8, -96.4), 0.55, YARD_H + 2.7, YARD_H + 4.0)
FX, FY = 91.4, -101.6
S.box(CONC, FX - 1, FX + 1, FY - 0.7, FY + 0.7, YARD_H, YARD_H + 0.35); S.cyl((214, 214, 210), (FX, FY), 0.06, YARD_H, YARD_H + 7.0, 6)
for i, col in enumerate([(30, 120, 76), (240, 240, 236), (196, 48, 52)]):
    S.box(col, FX + 0.06 + i * 0.5, FX + 0.56 + i * 0.5, FY - 0.03, FY + 0.02, YARD_H + 6.0, YARD_H + 6.95)
S.mark('flag', FX, FY, YARD_H + 7.4); block('flag base', [(FX - 1, FY - 0.7), (FX + 1, FY - 0.7), (FX + 1, FY + 0.7), (FX - 1, FY + 0.7)], YARD_H, YARD_H + 0.4)
HP, _ = turned(84.6, -102.6, -13)                                           # hopscotch painted on the yard
for i in range(6):
    for dv in ((-0.45, 0.45) if i in (1, 4) else (0,)):
        S.lbox([(236, 200, 80), (90, 160, 200), (230, 120, 110)][i % 3], HP, i * 0.72 - 2, i * 0.72 - 1.32, dv - 0.4, dv + 0.4, YARD_H, YARD_H + 0.02)
fence(75.4, -102.9, 77.2, -103.3, YARD_H, name='school fence w'); fence(80.2, -103.9, 89.6, -105.9, YARD_H, name='school fence mid')
fence(89.6, -105.9, 102.7, -107.8, YARD_H, name='school fence e'); fence(102.7, -107.8, 104.0, -99.0, YARD_H, name='school fence side'); fence(75.4, -102.9, 75.0, -96.0, YARD_H, name='school fence west side')
GP, _ = turned(78.7, -103.6, -11)
for q in (-1.5, 1.5):
    S.lbox(BASE, GP, q - 0.18, q + 0.18, -0.18, 0.18, YARD_H - 0.4, YARD_H + 2.7)
S.lbox((236, 232, 214), GP, -1.6, 1.6, -0.08, 0.08, YARD_H + 2.35, YARD_H + 3.0); S.mark('gate', 78.7, -103.6, YARD_H + 2.7)
SP, _ = turned(84.0, -104.95, -11)                                          # snack stand, back to the school fence, clear street in front
S.lbox((214, 80, 70), SP, -1.1, 1.1, -0.9, 0, STREET_H, STREET_H + 0.95); S.lbox((236, 180, 70), SP, -1.3, 1.3, -1.1, 0.05, STREET_H + 2.2, STREET_H + 2.32)
for q in (-1.1, 1.1):
    S.lbox(WIRE, SP, q - 0.03, q + 0.03, -1.0, -0.94, STREET_H, STREET_H + 2.2)
S.mark('stand', 84.0, -105.6, STREET_H); block('snack stand', rect(SP, -1.1, 1.1, -0.9, 0), STREET_H, STREET_H + 2.3)

# ------------------------------------------------------------------ court, in its own frame
Z = COURT_H; PU, PV = HU - 1.2, HV - 0.7
S.lbox(CLAY, C, -HU + 0.1, HU - 0.1, -HV + 0.1, HV - 0.2, Z - 0.3, Z + 0.03); S.lbox(GREEN, C, -PU, PU, -PV, PV, Z, Z + 0.05)


def line(u0, u1, v0, v1):
    S.lbox(LINE, C, u0, u1, v0, v1, Z, Z + 0.08)


def ring(cu, cv, r, a0=0.0, a1=2 * np.pi, w=0.09):
    t = np.linspace(a0, a1, 40)
    for a, b in zip(t[:-1], t[1:]):
        S.quad_box(LINE, [C(cu + q * np.cos(k), cv + q * np.sin(k)) for q, k in ((r - w, a), (r + w, a), (r + w, b), (r - w, b))], Z, Z + 0.08)


for v in (-PV, PV):
    line(-PU, PU, v - 0.08, v + 0.08)
for u in (-PU, 0, PU):
    line(u - 0.08, u + 0.08, -PV, PV)
ring(0, 0, 1.6)
for s in (1, -1):                                                           # s: direction from the baseline into the court
    u = -s * PU; lo = lambda a, b: (min(u + s * a, u + s * b), max(u + s * a, u + s * b))  # noqa: E731
    S.lbox(CLAY, C, *lo(0, 4.6), -2, 2, Z, Z + 0.065); line(*lo(4.52, 4.68), -2, 2)
    for v in (-2, 2):
        line(*lo(0, 4.6), v - 0.08, v + 0.08)
    ring(u + s * 4.6, 0, 1.6, -np.pi / 2 if s > 0 else np.pi / 2, np.pi / 2 if s > 0 else 3 * np.pi / 2)
    S.lbox((60, 74, 130), C, *lo(-0.7, -0.5), -0.1, 0.1, Z, Z + 3.5); S.lbox((60, 74, 130), C, *lo(-0.6, 0.75), -0.07, 0.07, Z + 3.3, Z + 3.45)
    S.lbox((244, 244, 240), C, *lo(0.7, 0.8), -0.9, 0.9, Z + 2.85, Z + 3.95); rim = C(u + s * 1.1, 0)
    S.cyl((226, 100, 40), rim, 0.27, Z + 3.0, Z + 3.07, 14); S.cyl((236, 236, 232), rim, 0.2, Z + 2.55, Z + 2.98, 10)
    for v in (-1.5, 1.5):                                                   # small football goal under the hoop
        S.lbox((236, 236, 232), C, *lo(-0.05, 0.05), v - 0.05, v + 0.05, Z, Z + 2.0)
    S.lbox((236, 236, 232), C, *lo(-0.05, 0.05), -1.5, 1.5, Z + 1.92, Z + 2.02)
    block('hoop', rect(C, *lo(-0.75, -0.45), -0.15, 0.15), Z, Z + 1)
S.mark('court', *C(0, -3.2), Z)


def flight(u0, u1, v0, v1, h0, h1, n):
    """Stairs in the court frame, climbing from (v0, h0) to (v1, h1)."""
    for k in range(n):
        S.lbox(COL['step'] if k % 2 else (210, 198, 180), C, u0, u1, v0 + (v1 - v0) * k / n, v1, h0 - 1, h0 + (h1 - h0) * (k + 1) / n)


flight(-1.0, 1.0, HV, HV + 2.3, Z, STREET_H, 9); flight(-5.0, -3.2, -HV - 1.8, -HV - 0.1, WALK_H, Z, 4)
for a, b in ((-9.6, -1.3), (1.3, 9.2)):                                     # benches cut into the bank, stairs between
    for k in range(3):
        S.lbox(CONC if k % 2 else (202, 200, 190), C, a, b, HV + 0.1 + 0.72 * k, HV + 2.3, Z - 0.5, Z + 0.58 + 0.58 * k)
    block('benches', rect(C, a, b, HV + 0.1, HV + 2.3), Z, STREET_H)
S.mark('benches', *C(-5.4, HV + 1.4), -3.0)
for n, (a, b, u) in dict(w1=(-5.4, -1.2, -HU - 0.2), w2=(1.6, 5.4, -HU - 0.2), e1=(-5.4, -1.4, HU + 0.2), e2=(1.0, 5.4, HU + 0.2)).items():
    fence(*C(u, a), *C(u, b), Z, 0.3, 2.6, 'court fence ' + n)
for a, b in ((-HU - 0.2, -5.2), (-3.0, HU + 0.2)):                          # low wall, keeps the ball out of the river
    p, q = C(a, -HV - 0.1), C(b, -HV - 0.1); S.wall_run(*p, *q, Z + 0.55, WALK_H - 0.3, 0.3, cap=False, col=CONC); block('court wall', rect(C, a, b, -HV - 0.3, -HV + 0.1), Z, Z + 0.6)
for u, v, h in ((-10.4, HV + 1.6, -2.9), (10.2, HV + 1.6, -2.9), (-HU - 0.9, -HV - 0.6, -4.2), (HU + 0.9, -HV - 0.4, -4.2)):        # floodlights
    x, y = C(u, v); S.cyl(COL['iron'], (x, y), 0.09, h, Z + 7.2, 6); S.box((250, 232, 170), x - 0.5, x + 0.5, y - 0.1, y + 0.1, Z + 7.0, Z + 7.5)
for (n, sp) in STEPS.items():
    steps(S, sp, None, sink=sp[5] - 1)

# ------------------------------------------------------------------ trees, orchard edge, river bank, people
for x, y, h, r in [(74.6, -110.0, -3.0, 1.9), (69.4, -106.6, -2.6, 1.3), (74.4, -126.0, -4.5, 1.3), (92.0, -95.0, YARD_H, 1.6), (106.6, -131.0, WALK_H, 1.7),
                   (110.2, -129.4, WALK_H, 1.9), (109.4, -95.0, -0.3, 1.8), (102.9, -92.0, 0.0, 1.8), (110.8, -100.4, -1.8, 1.5), (111.4, -119.6, Z, 1.4),
                   (111.2, -124.0, Z, 1.6), (79.5, -88.8, 0, 1.7), (72.6, -92.2, -0.9, 1.6), (93.4, -89.4, 0, 1.6), (98.2, -88.4, 0, 1.7)]:
    S.tree(x, y, h, r, COL['leaf'] if r > 1.55 else COL['leaf2'], 1.9)
for x in np.arange(100, 113, 1.1):
    S.sphere(COL['leaf2'], (x + rng.uniform(-0.3, 0.3), -132.5, WALK_H - 0.3), 0.65)
YARDS['lot'] = dict(poly=[(102.6, -117.0), (110.4, -118.4), (110.4, -126.4), (103.0, -125.6)], h=Z); S.mark('lot', 106.8, -121.6, Z)
for x, y, h in [(67.8, -104.4, -2.3), (81.4, -108.6, STREET_H), (70.0, -119.2, -3.7), (93.0, -130.6, WALK_H)]:
    lamp(S, x, y, h)
for x, y, h in [(64.5, -101.0, -1.9), (78.6, -101.6, YARD_H), (92.6, -100.6, YARD_H), (85.0, -107.2, STREET_H), (*C(-3, 0.6), Z), (*C(5, 1.6), Z), (71.8, -112, -3.0), (82, -127.9, WALK_H), (105.4, -102.4, -1.9)]:
    S.person(x, y, h)
S.mark('street_1', 62, -100.9, -1.9); S.mark('street_2', 62, -115.3, -3.3); S.mark('river_walk', 62, -128.6, WALK_H); S.mark('coffee', 106.4, -92, 0.4)
S.mark('patio', 86.6, -103.6, YARD_H); S.mark('street_mid', 95, -109.6, STREET_H); S.mark('back', 65.3, -125.0, bh + 3)
TARGETS = {
    'side street 1, left edge': (62, -101.0, -1.93, 'left'), 'side street 2, left edge': (62, -115.3, -3.33, 'left'), 'river walk, left edge': (62, -128.2, WALK_H, 'left'),
    'coffee path, top edge': (106.6, 0, 0, 'top'), 'school yard': (86, -101.8, YARD_H, ''), 'classroom doors': (86.2, -99.6, YARD_H, ''), 'second block doors': (94.4, -99.8, YARD_H, ''),
    'toilets': (77.2, -100.2, YARD_H, ''), 'corner shop door': (70.6, -100.4, -1.8, ''), 'court': (*C(-3, 0), Z, ''), 'court steps': (*C(0, HV + 1), -3, ''), 'river steps': (*C(-4.1, -HV - 1), -4.3, ''),
    'house 1 door': (63.7, -98.8, -1.75, ''), 'house 2 door': (70.4, -109.6, -2.8, ''), 'house 3 door': (65.4, -119.4, -3.7, ''), 'end house door': (105.4, -110.8, -2.3, ''), 'east path': (101.3, -121, Z, ''), 'open lot': (106.5, -121.5, Z, ''),
}
LABELS = [
    ('street_1', '<- main street, side street 1', 0, 0, 'link'), ('street_2', '<- main street, side street 2', 0, 0, 'link'),
    ('river_walk', '<- river walk, to the bridge', 0, 0, 'link'), ('coffee', 'steps to the coffee edge (later)', 0, 0, 'link'),
    ('classrooms', 'SCHOOL: 2 classrooms', 0, -34, 'big'), ('classroom_b', 'classroom + office', 26, -40, ''), ('toilets', 'toilets', 0, -14, ''), ('patio', 'school yard', 0, 0, ''),
    ('gate', 'gate', 0, -14, ''), ('gate_shop', 'corner shop', -6, -34, ''), ('stand', 'snack stand', 0, 14, ''), ('street_mid', 'street turns to dirt', 0, 0, ''),
    ('benches', 'concrete benches in the bank', 0, 0, ''), ('court', 'BASKETBALL COURT', 0, 0, 'big'), ('lot', 'open lot, kept free', 0, 0, ''), ('back', 'back of a house', 0, -30, ''),
]
json.dump(dict(window=WINDOW, ways={k: np.round(v, 3).tolist() for k, v in LINES.items()}, steps=STEPS, yards=YARDS, foot=FOOT, targets=TARGETS, labels=LABELS),
          open(OUT / 'school-walk.json', 'w'), default=float)
S.render(OUT, 'school', WINDOW, float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done')
