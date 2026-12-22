"""School and basketball court (cancha), east side of the village: Blender guide at the game camera.

python tools/art/school_blender.py [--samples=20] [--scale=2] OUTDIR

Window x 1600..2912, y 1144..1944 (square canvas px). The left edge is main street's right edge (main street section
x 1200), so its two side streets and the river walk run straight on. Layout source: village model draft 2 (approved
2026-12-18), places 'small school', 'cancha' and open lot OL4.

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
from guide_kit import COL, Scene  # noqa: E402
from hillside_kit import fade, lamp, on_way, samples, steps, street_h, way_colour  # noqa: E402
from hillside_kit import house as kit_house  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
WINDOW = (1600, 1144, 2912, 1944)
S = Scene(); FOOT = []
rng = np.random.default_rng(5)
YARD_H, STREET_H, COURT_H, WALK_H, WATER_H = -1.7, -2.1, -3.9, -4.6, -7.0
CX0, CX1, CY0, CY1 = 76.0, 100.0, -124.6, -111.0          # court slab, 24 x 13.6 m
BANK_Y = -131.2                                           # river wall face
GREEN, CLAY, LINE = (70, 128, 104), (176, 96, 70), (240, 238, 226)
WIRE, CONC = (150, 158, 156), (190, 188, 180)

WAYS = {
    'street_1': [(60, -100.6, None, 5.6), (67, -101.2, None, 5.0), (73, -103.8, STREET_H, 4.4), (80, -106.5, STREET_H, 3.8), (92, -106.8, STREET_H, 3.5),
                 (101, -106.6, STREET_H, 3.0), (105.5, -105.4, -2.0, 2.4), (108.6, -104.0, -1.9, 2.0)],
    'street_2': [(60, -115.3, None, 4.8), (67, -115.6, None, 4.2), (72.6, -116.8, None, 3.2), (77.5, -117.2, COURT_H, 2.8)],
    'west_path': [(73.0, -104.2, STREET_H, 2.4), (72.2, -110, None, 2.2), (72.4, -116, None, 2.2), (71.8, -122, None, 2.2), (71.6, -127.6, WALK_H, 2.4)],
    'river_walk': [(60, -128.2, WALK_H, 5.2), (69, -128.2, WALK_H, 4.6), (80, -128.4, WALK_H, 3.6), (92, -128.5, WALK_H, 2.8), (102.4, -128.2, WALK_H, 2.2)],
    'east_path': [(101.9, -107.0, STREET_H, 2.0), (102.0, -111.6, COURT_H, 1.9), (101.7, -118, COURT_H, 1.8), (101.9, -124.4, COURT_H, 1.7), (102.4, -128.2, WALK_H, 1.7)],
    'east_door': [(98.8, -117.4, COURT_H, 2.2), (102.0, -117.4, COURT_H, 1.8)],
    'coffee_path': [(103.8, -82, 0.6, 1.4), (103.6, -88, 0.4, 1.4), (103.6, -93.4, 0.2, 1.5)],
    'coffee_foot': [(103.6, -98.8, YARD_H, 1.5), (103.6, -102.4, -1.9, 1.6), (103.4, -105.8, STREET_H, 1.8)],
}
STEPS = dict(coffee_steps=(102.9, 104.3, -93.2, -99.0, 0.2, YARD_H, 11), court_steps=(87.0, 89.0, -108.8, -111.2, STREET_H, COURT_H, 9),
             river_steps=(87.0, 89.0, -124.8, -126.2, COURT_H, WALK_H, 4))
YARDS = dict(patio=(75.9, 101.2, -103.5, -97.7, YARD_H), gate=(77.6, 80.4, -105.6, -103.0, -1.9), court=(CX0, CX1, CY0, CY1, COURT_H),
             front_shop=(67.4, 73.2, -100.8, -98.3, -1.75), front_r1=(62.0, 67.4, -99.6, -97.7, -1.7), front_r2=(62.3, 68.8, -114.0, -112.4, -3.1),
             front_r3=(62.0, 68.5, -127.2, -126.0, -4.45), front_end=(105.6, 111.0, -103.8, -101.9, -1.85), lot=(102.4, 111.0, -124.0, -112.6, COURT_H))
LINES = {k: samples(v) for k, v in WAYS.items()}


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    low = [-131.2, -126.2, -124.9]; lowh = [WALK_H - 0.1, WALK_H, COURT_H]
    east = np.interp(Y, low + [-111.2, -108.7, -104.2, -103.8, -90.6, -88.0, -82], lowh + [COURT_H, STREET_H, STREET_H, YARD_H, YARD_H, 0.2, 0.6])
    far = np.interp(Y, low + [-112.2, -108.2, -103.0, -99.0, -93.2, -82], lowh + [COURT_H, STREET_H, -1.9, YARD_H, 0.2, 0.6])
    west = np.where(Y < -126, WALK_H, street_h(Y)); west = np.where((Y < -125) & (Y > -127), np.interp(Y, [-127, -125], [WALK_H, float(street_h(-125.0))]), west)
    k = np.clip((X - 73.4) / 2.2, 0, 1); h = west * (1 - k) + east * k
    k = np.clip((X - 101.4) / 1.0, 0, 1); h = h * (1 - k) + far * k
    for n in STEPS:
        x0, x1, yt, yf = STEPS[n][:4]; h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), STEPS[n][5] - 0.4, h)
    return np.where(Y < BANK_Y, WATER_H - 0.5, h)


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    c = np.tile(np.array((116, 142, 82), float), (len(X), 1))
    way = way_colour(-((X - 62) * 1.7 + 14))
    for n, (x0, x1, y0, y1, _) in YARDS.items():
        if n == 'lot':                                                                    # open lot stays grass
            continue
        m = (X > x0) & (X < x1) & (Y > y0) & (Y < y1); c[m] = CONC if n in ('patio', 'court') else COL['yard']
    c[(X > 62) & (X < 73) & (Y > -111.4) & (Y < -103.6)] = COL['yard']                    # back yards, as on main street
    c[(X > 62) & (X < 71) & (Y > -125) & (Y < -118)] = COL['yard']
    for name, line in LINES.items():
        m, _ = on_way(X, Y, line); m &= c[:, 0] != CONC[0]; c[m] = way[m]
    return c


S.terrain(ground, colour, 60, 114, -139, -80, res=0.14, steep_dz=0.3)
S.box(COL['water'], 58, 116, -142, BANK_Y - 0.02, WATER_H - 0.2, WATER_H)
S.wall_run(60, BANK_Y, 96, BANK_Y, WALK_H, WATER_H - 0.6, 0.5, par=0.1)                    # town wall, then a plain earth bank


# ------------------------------------------------------------------ helpers
def block(name, x0, x1, y0, y1, h, top):
    FOOT.append(dict(name=name, x=[x0, x1], y=[y0, y1], h=h, top=top))


def fence(x0, y0, x1, y1, h, low=0.5, hi=1.9, name='fence'):
    """Block base with wire mesh on posts. Drawn as posts and rails so the ground behind stays readable."""
    S.wall_run(x0, y0, x1, y1, h + low, h - 0.6, 0.22, cap=False, col=CONC)
    L = float(np.hypot(x1 - x0, y1 - y0)); n = max(1, int(round(L / 2.2)))
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n; S.box(WIRE, x - 0.04, x + 0.04, y - 0.04, y + 0.04, h + low, h + hi)
    for z in (hi - 0.05, (hi + low) / 2):
        S.wall_run(x0, y0, x1, y1, h + z + 0.03, h + z - 0.02, 0.05, cap=False, col=WIRE)
    block(name, min(x0, x1) - 0.12, max(x0, x1) + 0.12, min(y0, y1) - 0.12, max(y0, y1) + 0.12, h, h + low)


def house(*a, **k):
    kit_house(S, FOOT, *a, **k)


# ------------------------------------------------------------------ the last houses of the east block, thinning out
house('row1_a', 62.2, 67.3, -97.6, 5.6, street_h(-97.6), 3.3, fade(3, -6), 'gable', door_u=-1.0)
house('gate_shop', 67.9, 73.0, -98.2, 5.6, street_h(-98.2), 3.2, fade(6, -10), 'flat', door_u=-0.6, shop=True)
house('row2', 62.4, 68.6, -112.3, 4.6, street_h(-112.3), 3.0, fade(5, -10), 'gable', door_u=1.0)
house('row3', 62.2, 68.4, -126.0, 4.4, -4.4, 3.0, fade(2, -12), 'flat', door_u=-1.0)
house('street_end', 105.8, 110.8, -101.8, 5.0, -1.85, 2.9, fade(1, -46), 'tin', door_u=-0.6)

# ------------------------------------------------------------------ school: three classrooms, office, toilets, yard with the flag
WALL, BASE = (232, 226, 206), (46, 122, 112)


def school_block(name, x0, x1, yf, dep, hgt, rooms, porch=1.5):
    top = YARD_H + hgt
    S.box(WALL, x0, x1, yf, yf + dep, YARD_H - 1, top); S.box(BASE, x0 - 0.02, x1 + 0.02, yf - 0.04, yf + 0.1, YARD_H, YARD_H + 1.0)
    S.box(CONC, x0 - 0.3, x1 + 0.3, yf - porch, yf + dep + 0.2, top, top + 0.22)
    w = (x1 - x0) / rooms
    for i in range(rooms):
        a = x0 + i * w
        S.box(COL['door'], a + 0.5, a + 1.5, yf - 0.1, yf, YARD_H, YARD_H + 2.15)
        if w > 3:
            S.box(COL['win'], a + 2.0, a + w - 0.4, yf - 0.1, yf, YARD_H + 1.1, YARD_H + 2.3)
            for x in np.linspace(a + 2.0, a + w - 0.4, 4)[1:-1]:
                S.box((226, 226, 220), x - 0.05, x + 0.05, yf - 0.13, yf, YARD_H + 1.1, YARD_H + 2.3)
        if porch > 1:
            S.box((210, 206, 190), a + 0.05, a + 0.25, yf - porch + 0.1, yf - porch + 0.3, YARD_H, top)
    block(name, x0, x1, yf, yf + dep, YARD_H, top + 0.2); S.mark(name, (x0 + x1) / 2, yf, top)


school_block('classrooms', 81.2, 97.4, -97.6, 5.6, 3.1, 3)
school_block('office', 75.9, 79.9, -97.0, 4.8, 2.9, 1, 0.5)
school_block('toilets', 98.6, 101.0, -96.8, 3.6, 2.5, 2, 0.4)
S.cyl((36, 36, 40), (99.8, -94.4), 0.6, YARD_H + 2.7, YARD_H + 4.1)
S.box(CONC, 87.6, 89.6, -101.6, -100.2, YARD_H, YARD_H + 0.35); S.cyl((214, 214, 210), (88.6, -100.9), 0.06, YARD_H, YARD_H + 7.0, 6)
for i, col in enumerate([(30, 120, 76), (240, 240, 236), (196, 48, 52)]):
    S.box(col, 88.66 + i * 0.5, 89.16 + i * 0.5, -100.93, -100.88, YARD_H + 6.0, YARD_H + 6.95)
S.mark('flag', 88.6, -100.9, YARD_H + 7.4); block('flag base', 87.6, 89.6, -101.6, -100.2, YARD_H, YARD_H + 0.4)
for i in range(6):                                                          # hopscotch painted on the yard
    for dx in ((-0.45, 0.45) if i in (1, 4) else (0,)):
        S.box([(236, 200, 80), (90, 160, 200), (230, 120, 110)][i % 3], 92.6 + i * 0.85, 93.4 + i * 0.85, -101.4 + dx - 0.4, -101.4 + dx + 0.4, YARD_H, YARD_H + 0.02)
fence(75.6, -103.8, 77.8, -103.8, YARD_H, name='school fence w'); fence(80.2, -103.8, 101.4, -103.8, YARD_H, name='school fence e')
fence(101.4, -103.8, 101.4, -92.4, YARD_H, name='school fence side'); fence(75.6, -103.8, 75.6, -97.2, YARD_H, name='school fence west side')
for x in (77.7, 80.3):
    S.box(BASE, x - 0.18, x + 0.18, -104.0, -103.64, YARD_H - 0.4, YARD_H + 2.7)
S.box((236, 232, 214), 77.5, 80.5, -103.9, -103.75, YARD_H + 2.35, YARD_H + 3.0); S.mark('gate', 79, -103.8, YARD_H + 2.7)
# snack stand against the school fence, clear street in front
S.box((214, 80, 70), 83.0, 85.2, -104.9, -104.0, STREET_H, STREET_H + 0.95); S.box((236, 180, 70), 82.8, 85.4, -105.1, -103.95, STREET_H + 2.2, STREET_H + 2.32)
for x in (83.0, 85.15):
    S.box(WIRE, x - 0.03, x + 0.03, -105.0, -104.94, STREET_H, STREET_H + 2.2)
S.mark('stand', 84.1, -104.9, STREET_H + 2.5); block('snack stand', 83.0, 85.2, -104.9, -104.0, STREET_H, STREET_H + 2.3)

# ------------------------------------------------------------------ court
Z = COURT_H
S.box(CLAY, CX0 + 0.1, CX1 - 0.1, CY0 + 0.1, CY1 - 0.4, Z - 0.3, Z + 0.03)
X0, X1, Y0, Y1 = 77.4, 98.6, -123.8, -112.2; XM, YM = (X0 + X1) / 2, (Y0 + Y1) / 2
S.box(GREEN, X0, X1, Y0, Y1, Z, Z + 0.05)


def line(x0, x1, y0, y1):
    S.box(LINE, x0, x1, y0, y1, Z, Z + 0.08)


def ring(cx, cy, r, a0=0.0, a1=2 * np.pi, w=0.09):
    t = np.linspace(a0, a1, 40)
    for a, b in zip(t[:-1], t[1:]):
        S.quad_box(LINE, [(cx + q * np.cos(u), cy + q * np.sin(u)) for q, u in ((r - w, a), (r + w, a), (r + w, b), (r - w, b))], Z, Z + 0.08)


for y in (Y0, Y1):
    line(X0, X1, y - 0.08, y + 0.08)
for x in (X0, XM, X1):
    line(x - 0.08, x + 0.08, Y0, Y1)
ring(XM, YM, 1.7)
for x, s in ((X0, 1), (X1, -1)):
    S.box(CLAY, min(x, x + s * 5.0), max(x, x + s * 5.0), YM - 2.1, YM + 2.1, Z, Z + 0.065)
    line(min(x + s * 4.92, x + s * 5.08), max(x + s * 4.92, x + s * 5.08), YM - 2.1, YM + 2.1)
    for y in (YM - 2.1, YM + 2.1):
        line(min(x, x + s * 5), max(x, x + s * 5), y - 0.08, y + 0.08)
    ring(x + s * 5.0, YM, 1.7, -np.pi / 2 if s > 0 else np.pi / 2, np.pi / 2 if s > 0 else 3 * np.pi / 2)
    p = x - s * 0.6; b = x + s * 0.75                                       # hoop seen from the side, football goal under it
    S.box((60, 74, 130), p - 0.1, p + 0.1, YM - 0.1, YM + 0.1, Z, Z + 3.5); S.box((60, 74, 130), min(p, b), max(p, b), YM - 0.07, YM + 0.07, Z + 3.3, Z + 3.45)
    S.box((244, 244, 240), b - 0.06, b + 0.06, YM - 0.9, YM + 0.9, Z + 2.85, Z + 3.95)
    S.cyl((226, 100, 40), (b + s * 0.35, YM), 0.27, Z + 3.0, Z + 3.07, 14); S.cyl((236, 236, 232), (b + s * 0.35, YM), 0.2, Z + 2.55, Z + 2.98, 10)
    for y in (YM - 1.5, YM + 1.5):
        S.box((236, 236, 232), x - 0.05, x + 0.05, y - 0.05, y + 0.05, Z, Z + 2.0)
    S.box((236, 236, 232), x - 0.05, x + 0.05, YM - 1.5, YM + 1.5, Z + 1.92, Z + 2.02)
    S.mark('hoop_w' if s > 0 else 'hoop_e', x, YM, Z + 4.2); block(f'hoop {"w" if s > 0 else "e"}', p - 0.15, p + 0.15, YM - 0.15, YM + 0.15, Z, Z + 1)
S.mark('court', XM, YM - 3.0, Z)
for a, b in ((78.2, 86.6), (89.4, 97.8)):                                   # benches cut into the bank, stairs between
    for k in range(3):
        S.box(CONC if k % 2 else (202, 200, 190), a, b, -108.9 - 0.72 * (k + 1), -108.9, Z - 0.5, STREET_H + 0.12 - 0.55 * k)
    block('benches', a, b, -111.1, -108.9, Z, STREET_H)
S.mark('benches', 82.4, -109.8, STREET_H - 0.4)
fence(75.8, -122.6, 75.8, -118.8, Z, 0.3, 2.6, 'court fence w1'); fence(75.8, -115.6, 75.8, -112.0, Z, 0.3, 2.6, 'court fence w2')
fence(100.2, -122.6, 100.2, -118.6, Z, 0.3, 2.6, 'court fence e1'); fence(100.2, -116.2, 100.2, -112.0, Z, 0.3, 2.6, 'court fence e2')
for a, b in ((75.8, 86.6), (89.4, 100.2)):                                  # low wall, keeps the ball out of the river
    S.wall_run(a, -124.7, b, -124.7, Z + 0.55, WALK_H - 0.3, 0.3, cap=False, col=CONC); block('court wall', a, b, -124.9, -124.5, Z, Z + 0.6)
for x, y, h in ((77.4, -109.6, -2.6), (98.6, -109.6, -2.6), (75.2, -125.3, -4.2), (100.8, -125.3, -4.2)):     # floodlights
    S.cyl(COL['iron'], (x, y), 0.09, h, Z + 7.2, 6); S.box((250, 232, 170), x - 0.5, x + 0.5, y - 0.1, y + 0.1, Z + 7.0, Z + 7.5)
for (n, sp) in STEPS.items():
    steps(S, sp, None, sink=sp[5] - 1)

# ------------------------------------------------------------------ trees, orchard edge, river bank, people
for x, y, h, r in [(75.0, -110.8, -3.2, 1.9), (70.4, -107.2, -2.6, 1.5), (70.6, -123.4, -4.2, 1.4), (80.55, -94.6, YARD_H, 1.3), (104.6, -130.4, WALK_H, 1.6),
                   (108.6, -129.8, WALK_H, 1.9), (105.8, -94.4, -0.4, 1.7), (109.8, -92.6, 0.2, 1.8), (110.6, -97.6, -1.2, 1.4), (110.9, -110.4, -3.0, 1.7), (106.6, -110.8, -3.3, 1.5),
                   (111.0, -125.6, -4.0, 1.7), (78.5, -88.8, 0, 1.7), (85.6, -88.6, 0, 1.9), (93.4, -88.8, 0, 1.6), (100.0, -88.4, 0, 1.7)]:
    S.tree(x, y, h, r, COL['leaf'] if r > 1.55 else COL['leaf2'], 1.9)
for x in np.arange(97, 113, 1.1):
    S.sphere(COL['leaf2'], (x + rng.uniform(-0.3, 0.3), -131.0, WALK_H - 0.3), 0.65)
for y in np.arange(-125.0, -111.5, 2.2):                                    # stick and wire fence at the far side of the open lot
    S.box(COL['wood'], 111.3, 111.45, y - 0.07, y + 0.07, Z, Z + 1.2)
S.mark('lot', 106.6, -118.5, Z)
for x, y, h in [(67.6, -103.9, -2.2), (81.6, -109.0, STREET_H), (71.0, -118.9, -3.7), (93.6, -130.4, WALK_H)]:
    lamp(S, x, y, h)
for x, y, h in [(64.5, -101.0, -1.9), (79, -102.4, YARD_H), (91.0, -99.9, YARD_H), (84.6, -106.4, STREET_H), (84, -118, Z), (92, -115.6, Z), (72.0, -112, -3.0), (82, -128.3, WALK_H), (103.4, -101, -1.8)]:
    S.person(x, y, h)
S.mark('street_1', 62, -100.9, -1.9); S.mark('street_2', 62, -115.3, -3.3); S.mark('river_walk', 62, -128.2, WALK_H); S.mark('coffee', 103.7, -92, 0.4)
S.mark('patio', 84.4, -101.2, YARD_H); S.mark('street_mid', 93, -106.7, STREET_H)
TARGETS = {
    'side street 1, left edge': (62, -101.0, -1.93, 'left'), 'side street 2, left edge': (62, -115.3, -3.33, 'left'), 'river walk, left edge': (62, -128.2, WALK_H, 'left'),
    'coffee path, top edge': (103.7, 0, 0, 'top'), 'school yard': (84, -101, YARD_H, ''), 'classroom doors': (87.6, -98.6, YARD_H, ''), 'office door': (77, -98.4, YARD_H, ''),
    'toilets': (100, -98.6, YARD_H, ''), 'gate shop door': (69.8, -99.4, -1.8, ''), 'court': (84, -118, Z, ''), 'court steps': (88, -110, -3, ''), 'river steps': (88, -125.5, -4.2, ''),
    'house 1 door': (63.7, -98.8, -1.75, ''), 'house 2 door': (66.5, -113.2, -3.1, ''), 'house 3 door': (64.3, -127.2, -4.5, ''), 'end house door': (107.7, -103.0, -1.9, ''), 'east path': (101.7, -121, Z, ''), 'open lot': (106.5, -118, Z, ''),
}
LABELS = [
    ('street_1', '<- main street, side street 1', 0, 0, 'link'), ('street_2', '<- main street, side street 2', 0, 0, 'link'),
    ('river_walk', '<- river walk, to the bridge', 0, 0, 'link'), ('coffee', 'steps to the coffee edge (later)', 0, 0, 'link'),
    ('classrooms', 'SCHOOL: 3 classrooms', 0, -34, 'big'), ('office', 'office', 0, -22, ''), ('toilets', 'toilets', 0, -14, ''), ('patio', 'school yard', 0, 0, ''),
    ('gate', 'gate', 0, -14, ''), ('gate_shop', 'corner shop', 0, -26, ''), ('stand', 'snack stand', 0, 78, ''), ('street_mid', 'street turns to dirt', 0, 0, ''),
    ('benches', 'concrete benches in the bank', 0, 0, ''), ('court', 'BASKETBALL COURT', 0, 0, 'big'), ('lot', 'open lot, kept free', 0, 0, ''),
]
json.dump(dict(window=WINDOW, ways={k: np.round(v, 3).tolist() for k, v in LINES.items()}, steps=STEPS,
               yards={k: list(v) for k, v in YARDS.items()}, foot=FOOT, targets=TARGETS, labels=LABELS), open(OUT / 'school-walk.json', 'w'), default=float)
S.render(OUT, 'school', WINDOW, float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done')
