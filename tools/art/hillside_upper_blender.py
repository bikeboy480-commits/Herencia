"""Hillside homes, upper half (loop A): Blender guide at the game camera.

python tools/art/hillside_upper_blender.py [--samples=20] [--scale=2] OUTDIR

Window x -1312..0, y 0..736 (square canvas px), right above the lower half (hillside_lower_blender.py) and left of the
square. Layout source: village model draft 2 (approved 2026-12-18), area 'loop_a'. Terraces step down toward the camera:
back gardens +7.5, plazuela and lane +4.5, court at the square's level 0.

Ways in and out:
  right edge    the square's west lane (y about 700)
  top edge      the walled path that runs down the left side of the small market, a dead end there today
  bottom edge   the lane down to the chapel and the home (lower half)
Two flights join the gardens to the lane, so the gardens are a loop, not a dead end.

Writes OUTDIR/hillside_upper.blend, -model-2x.png, -marks.json and -walk.json (read by hillside_sheet.py).
"""
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, Scene  # noqa: E402
from hillside_kit import fade, lamp, on_way, samples, steps, way_colour  # noqa: E402
from hillside_kit import house as kit_house  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
WINDOW = (-1312, 0, 0, 736)
S = Scene(); FOOT = []
rng = np.random.default_rng(21)
LANE_H, GARDEN_H = 4.5, 7.5
GARDEN_Y, COURT_Y, COURT_X = -33.0, -50.6, -13.2         # garden wall face, court's back wall, court's left wall

WAYS = {
    'square_lane': [(2, -54.0, 0, 4.4), (-6, -54.0, 0, 4.4), (-11.4, -54.0, 0, 3.6)],
    'lane': [(-9.5, -44.2, 4.5, 2.8), (-19, -44.8, 4.5, 2.8), (-29, -45.4, 4.5, 2.6), (-35.4, -46.4, 4.5, 2.6), (-39.0, -51.0, 4.5, 2.5), (-40.2, -56.5, 4.5, 2.4),
             (-40.4, -62, 4.5, 2.4), (-40.6, -68, 4.4, 2.4)],
    'yard_path': [(-40.4, -61.8, 4.5, 1.8), (-32, -62.1, 4.5, 1.8), (-17.5, -62.1, 4.5, 1.8)],
    'garden_path': [(-9.0, -13, 7.5, 2.0), (-9.1, -20, 7.5, 2.0), (-9.4, -26.0, 7.5, 2.0), (-9.4, -31, 7.5, 1.8)],
    'garden_walk': [(-9.6, -26.8, 7.5, 1.5), (-18, -27.2, 7.5, 1.4), (-27, -26.6, 7.5, 1.3), (-35.6, -28.0, 7.5, 1.3), (-35.8, -31, 7.5, 1.3)],
    'garden_foot_w': [(-35.8, -36.6, 4.5, 1.4), (-35.8, -42, 4.5, 1.4), (-35.6, -46.4, 4.5, 1.6)],
    'garden_foot_e': [(-9.4, -36.6, 4.5, 1.8), (-9.4, -43, 4.5, 2.0)],
}
STEPS = dict(square_steps=(-11.6, -8.4, -46.0, -53.0, 4.5, 0.0, 26), garden_steps_e=(-10.3, -8.5, -31.4, -36.8, 7.5, 4.5, 18),
             garden_steps_w=(-36.6, -35.0, -31.4, -36.8, 7.5, 4.5, 18))
YARDS = dict(plazuela=(-20.6, -7.4, -46.0, -39.4, 4.5), court=(-12.8, 0, -56.4, -51.4, 0.0),
             front_lane=(-33.4, -21.8, -45.0, -42.6, 4.5), front_west_a=(-44.2, -36.2, -48.4, -46.0, 4.5), front_west_b=(-51.0, -39.6, -59.6, -57.6, 4.4))
LINES = {k: samples(v) for k, v in WAYS.items()}


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    h = np.where(Y > GARDEN_Y, GARDEN_H, LANE_H)
    # west of the houses the garden wall fades into a grass bank
    k = np.clip((-X - 40.5) / 3.0, 0, 1); bank = np.interp(Y, [-60, -44, -28, -20], [4.3, 4.6, 7.2, 7.5]); h = h * (1 - k) + bank * k
    h = np.where((X > COURT_X) & (Y < COURT_Y), 0.0, h)
    h = np.where(X > -7.0, 0.0, h)                             # the backs of the square's west row
    for n in ('square_steps', 'garden_steps_e', 'garden_steps_w'):
        x0, x1, yt, yf = STEPS[n][:4]; h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), STEPS[n][5] - 0.6, h)
    return h


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    c = np.tile(np.array((118, 144, 82), float), (len(X), 1)); c[h > 6.5] = COL['garden']; c[(X > -7.0) & (h < 1)] = COL['yard']
    for n, (x0, x1, y0, y1, _) in YARDS.items():
        c[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = COL['yard'] if n.startswith('front') else COL['pave']
    way = way_colour(X)
    for name, line in LINES.items():
        m, _ = on_way(X, Y, line); c[m] = COL['path'] if name.startswith('garden_walk') else way[m]
    return c


S.terrain(ground, colour, -53, 3, -72, -8, res=0.12, steep_dz=0.24)

# ------------------------------------------------------------------ walls
def wall(xa, xb, y, top, bot, par=0.0):  # noqa: E302
    S.wall_run(xa, y, xb, y, top, bot, 0.45, par=par)


wall(-35.0, -10.6, GARDEN_Y, GARDEN_H, 4.0, 0.35); wall(-41.0, -36.9, GARDEN_Y, GARDEN_H, 4.0, 0.35); wall(-8.2, -7.0, GARDEN_Y, GARDEN_H, 0, 0.35)
wall(COURT_X, -12.0, COURT_Y, LANE_H, -0.5, 0.5); wall(-8.0, -7.0, COURT_Y, LANE_H, -0.5, 0.5)
S.wall_run(COURT_X, -50.6, COURT_X, -60, LANE_H, -0.5, 0.45, par=0.5)
S.wall_run(-7.1, -14, -7.1, -32.8, GARDEN_H, -0.5, 0.4, par=0.5); S.wall_run(-7.1, -33.2, -7.1, -50.4, LANE_H, -0.5, 0.4, par=0.7)
for (n, sp) in STEPS.items():
    steps(S, sp, COL['iron'] if n == 'square_steps' else None, sink=sp[5] - 1)


# ------------------------------------------------------------------ houses
def house(*a, **k):
    kit_house(S, FOOT, *a, **k)


house('row_front', -6.6, 1.5, -50.4, 6, 0, 3.5, (196, 92, 130), 'gable', door_u=-1.5)       # square's west row, seen from the lane
house('row_mid', -6.6, 1.5, -29.6, 6, 0, 3.5, (226, 150, 100), 'gable')
house('row_back', -6.6, 1.5, -15.4, 6, 0, 3.5, (150, 160, 200), 'flat')
house('lane_a', -33.4, -27.4, -42.6, 6.5, LANE_H, 3.4, fade(1, -28), 'gable', door_u=0.8)
house('lane_b', -26.6, -21.8, -41.6, 6.0, LANE_H, 5.4, fade(2, -22), 'flat', door_u=-0.8)
house('west_a', -44.4, -38.9, -46.0, 5.5, LANE_H, 3.0, fade(4, -42), 'tin', door_u=1.0)
house('west_b', -51.8, -46.6, -57.6, 5.5, 4.4, 3.0, fade(7, -49), 'tin', door_u=1.2)
house('yard_a', -34.8, -29.2, -60.4, 6.0, LANE_H, 3.3, fade(3, -32), 'flat', door_u=0.8)
house('yard_b', -28.0, -22.2, -60.2, 6.0, LANE_H, 3.3, fade(8, -25), 'gable', door_u=-0.8)
house('yard_c', -20.8, -15.4, -60.5, 6.0, LANE_H, 3.3, fade(5, -18), 'flat', door_u=-0.6)

# ------------------------------------------------------------------ plazuela: mint water tower, bench, low parapet over the court
TX, TY = -18.6, -40.6; MINT = (150, 220, 200)
for dx in (-1.3, 1.3):
    for dy in (-0.9, 0.9):
        S.box((90, 96, 96), TX + dx - 0.13, TX + dx + 0.13, TY + dy - 0.13, TY + dy + 0.13, LANE_H, LANE_H + 5.0)
S.box((90, 96, 96), TX - 1.5, TX + 1.5, TY - 1.1, TY + 1.1, LANE_H + 4.9, LANE_H + 5.1)
S.cyl(MINT, (TX, TY), 1.7, LANE_H + 5.1, LANE_H + 8.0, 20); S.cyl((120, 190, 172), (TX, TY), 1.8, LANE_H + 8.0, LANE_H + 8.2, 20)
S.mark('tower', TX, TY, LANE_H + 6.4); FOOT.append(dict(name='tower legs', x=[TX - 1.45, TX + 1.45], y=[TY - 1.05, TY + 1.05], h=LANE_H, top=LANE_H + 1))
for x in (-15.4, -12.8):
    S.box(COL['wood'], x, x + 1.8, -40.0, -39.6, LANE_H, LANE_H + 0.45); S.box(COL['wood'], x, x + 1.8, -39.6, -39.5, LANE_H + 0.45, LANE_H + 0.9)
FOOT.append(dict(name='benches', x=[-15.4, -11.0], y=[-40.0, -39.5], h=LANE_H, top=LANE_H + 0.9))
for x in np.arange(-18.4, -12.2, 0.9):                                      # look-out railing, view over the lower lane
    S.box(COL['iron'], x - 0.03, x + 0.03, -46.4, -46.34, LANE_H, LANE_H + 1.0)
S.box(COL['iron'], -18.5, -12.1, -46.42, -46.32, LANE_H + 0.95, LANE_H + 1.03)

# ------------------------------------------------------------------ back gardens: beds, fruit trees, a tool shed
for x0, x1, y0, y1, col in [(-33.5, -29.0, -24.6, -21.6, (126, 98, 66)), (-27.4, -23.0, -24.4, -21.6, (126, 98, 66)), (-20.6, -16.4, -25.0, -22.0, (126, 98, 66)),
                            (-33.8, -29.0, -31.6, -29.4, (126, 98, 66)), (-17.0, -12.4, -31.6, -29.6, (126, 98, 66))]:
    S.box(col, x0, x1, y0, y1, GARDEN_H - 0.1, GARDEN_H + 0.18)
    for x in np.arange(x0 + 0.4, x1 - 0.2, 0.7):
        for y in np.arange(y0 + 0.4, y1 - 0.2, 0.8):
            S.sphere(COL['leaf2'] if int(x0) % 2 else (96, 150, 76), (x, y, GARDEN_H + 0.35), 0.26, 0.9, 5)
S.box((150, 112, 78), -14.8, -11.8, -22.6, -20.6, GARDEN_H, GARDEN_H + 2.2); S.box(COL['tin'], -15.0, -11.6, -22.9, -20.4, GARDEN_H + 2.2, GARDEN_H + 2.35)
S.mark('gardens', -24, -20.0, GARDEN_H)
for x, y, h, r in [(-38.6, -21.5, 7.5, 1.7), (-31, -17.5, 7.5, 1.5), (-24.5, -17.0, 7.5, 1.6), (-18, -17.4, 7.5, 1.5), (-44.5, -27, 7.0, 1.8), (-49.5, -22, 7.4, 1.8),
                   (-50, -36, 6, 1.7), (-46.5, -40.5, 5.2, 1.4), (-13.8, -49.2, 4.5, 1.1), (-45.3, -64.2, 4.3, 1.4), (-50.5, -65.6, 4.2, 1.6)]:
    S.tree(x, y, h, r, COL['leaf'] if r > 1.45 else COL['leaf2'], 1.7)
for x in np.arange(-52, -45.4, 0.5):                                        # maize behind the far house
    for y in np.arange(-50.5, -45, 1.0):
        S.box(COL['milpa'], x - 0.18, x + 0.18, y - 0.3, y + 0.3, 4.4, 5.9)
for x in np.arange(-37.5, -14.5, 1.5):                                      # bushes at the bottom edge, the orchard starts below
    S.sphere(COL['leaf2'], (x + rng.uniform(-0.3, 0.3), -64.8, LANE_H + 0.2), 0.6)
for x, y, h in [(-12.4, -51.6, 0), (-21.2, -46.8, 4.5), (-37.6, -55.6, 4.5), (-10.8, -28.4, 7.5), (-28.6, -60.6, 4.5)]:
    lamp(S, x, y, h)
for x, y, h in [(-4, -54.4, 0), (-13.6, -44.4, 4.5), (-30, -46.5, 4.5), (-22, -26.9, 7.5), (-24, -62.0, 4.5)]:
    S.person(x, y, h)
S.mark('square', -3, -54, 0.4); S.mark('square_steps', -10, -49.5, 2.2); S.mark('market', -9, -16.4, 7.5); S.mark('plazuela', -13.5, -43, 4.5)
S.mark('lane', -25, -45.6, 4.5); S.mark('lane_foot', -40.5, -64.4, 4.5); S.mark('garden_w', -35.8, -34, 6); S.mark('yard', -27, -62.1, 4.5)
TARGETS = {
    'square lane, right edge': (0, -54, 0, 'right'), 'market path, top edge': (-9.0, 0, 0, 'top'), 'lane, bottom edge': (-40.5, 0, 0, 'bottom'),
    'steps from the square': (-10, -49.5, 2.2, ''), 'garden steps east': (-9.4, -34, 6, ''), 'garden steps west': (-35.8, -34, 6, ''),
    'plazuela': (-13, -44, 4.5, ''), 'garden walk': (-24, -26.8, 7.5, ''), 'lane house doors': (-27, -43.4, 4.5, ''), 'far house doors': (-41, -47.4, 4.5, ''), 'west house door': (-48.0, -58.6, 4.4, ''), 'yard path end': (-18.5, -62.1, 4.5, ''),
}
LABELS = [
    ('square', 'to the square ->', -10, 0, 'link big'), ('market', 'path from the small market', 0, 0, 'link'),
    ('lane_foot', 'down to the chapel and HOME', 0, 0, 'link big'), ('square_steps', 'steps up from the square', 0, 0, 'big'),
    ('tower', 'mint water tower', 0, 0, 'big'), ('plazuela', 'plazuela: look-out, benches', 0, 10, ''), ('gardens', 'back gardens (highest level)', 0, 0, 'big'),
    ('lane', 'upper lane', 0, 0, ''), ('yard', 'shared yard path', 0, 8, ''), ('garden_w', 'steps to the gardens', 0, 0, ''),
]
json.dump(dict(window=WINDOW, ways={k: np.round(v, 3).tolist() for k, v in LINES.items()}, steps=STEPS,
               yards={k: list(v) for k, v in YARDS.items()}, foot=FOOT, targets=TARGETS, labels=LABELS), open(OUT / 'hillside_upper-walk.json', 'w'))
S.render(OUT, 'hillside_upper', WINDOW, float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done')
