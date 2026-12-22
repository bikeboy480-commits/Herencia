"""Hillside homes, lower half (loop A): Blender guide at the game camera.

python tools/art/hillside_lower_blender.py [--samples=20] [--scale=2] OUTDIR

Layout source: village model draft 2 (approved 2026-12-18, engine PR 137, tools/art/village_model/village_data.py, area
'loop_a'), detailed here for the half below the upper lane. Window x -1312..0, y 720..1440 (square canvas px).
Terraces step down toward the camera: upper garden +4.5, home +3, lane +1.5, side street about -2 (square = 0).

Ways in and out (all six meet something that exists or is planned):
  bottom edge   callejon 1 and callejon 2 of riverside west (the alley of flag 187 is callejon 1)
  right edge    side street 1 and the street behind the square's south row, both from main street's west edge
  top edge      the lane up to the plazuela and the water tower (upper half, next guide)
  blue steps    side street up to the lane, straight across from callejon 1

Writes OUTDIR/hillside_lower.blend, hillside_lower-model-2x.png, hillside_lower-marks.json and hillside_lower-walk.json
(walkable strips and house footprints in plan metres, read by hillside_sheet.py).
"""
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, Scene, frame  # noqa: E402
from hillside_kit import BLUE, fade, lamp, on_way, samples, steps, street_h, way_colour  # noqa: E402
from hillside_kit import house as kit_house  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SAMPLES = int(ARGS.get('samples', 20)); SCALE = float(ARGS.get('scale', 2))
WINDOW = (-1312, 720, 0, 1440)
S = Scene()
rng = np.random.default_rng(12)
LANE_H, HOME_H, UPPER_H = 1.5, 3.0, 4.5
WALL_Y = -99.5                                          # face of the big retaining wall along the side street


# ------------------------------------------------------------------ ways: (X, Y, h or None = street slope, width)
WAYS = {
    'side_street': [(2, -102, None, 4.6), (-12, -102, None, 4.6), (-24, -102, None, 4.2), (-34, -102, None, 3.4),
                    (-41, -101.8, None, 2.8), (-45, -100.6, None, 2.2), (-47.2, -98.6, None, 2.0)],
    'callejon_1': [(-18.4, -102, None, 1.5), (-18.4, -108, None, 1.5)],
    'callejon_2': [(-41.2, -101.8, None, 1.5), (-41.4, -108, None, 1.3)],
    'front_street': [(2, -86.6, -0.45, 3.4), (-3.5, -87.2, -0.55, 3.4), (-6.6, -89.6, -0.8, 3.4), (-8.2, -93.5, -1.2, 3.4),
                     (-8.6, -98, -1.65, 3.6), (-8.6, -101, None, 3.8)],
    'lane': [(-40.4, -62, 4.5, 2.4), (-41.2, -69, 4.3, 2.4), (-42.4, -75, 3.8, 2.4), (-43.2, -81, 3.1, 2.4), (-42.6, -87, 2.3, 2.4),
             (-39.6, -91.4, 1.7, 2.5), (-35, -93.1, 1.5, 2.6), (-26, -93.2, 1.5, 2.7), (-17, -93.2, 1.4, 2.7), (-12.5, -93.4, 0.1, 2.7),
             (-8.4, -93.6, -1.2, 2.7)],
}
AZOTEAS = [(-36.2, -30.6, 'flat'), (-28.9, -23.0, 'flat'), (-18.4, -13.8, 'flat')]     # houses under the lane, roof = lane level
STEPS = dict(blue_steps=(-21.7, -19.5, -94.6, -100.9, 1.5, -1.93, 20),       # X0, X1, top Y, foot Y, top h, foot h, risers
             home_steps=(-29.9, -28.5, -88.9, -91.9, 3.0, 1.5, 9),
             neighbour_steps=(-20.9, -19.5, -88.9, -91.9, 3.0, 1.5, 9))
YARDS = dict(plazuela=(-13.2, -4.9, -100.0, -95.2, None), home_yard=(-34.2, -25.0, -90.9, -86.0, 3.0),
             neighbour_yard=(-24.4, -16.6, -90.9, -86.0, 3.0), chapel_yard=(-42.6, -35.4, -86.0, -82.0, 3.0))


SAMPLES_OF = {k: samples(v) for k, v in WAYS.items()}


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    # terraces between the hairpin and the front street
    ter = np.where(Y < WALL_Y, street_h(Y), np.where(Y < -91.3, LANE_H, np.where(Y < -77.5, HOME_H, UPPER_H)))
    # west of the hairpin: open hillside, one soft slope with a bank at the street
    hill = np.interp(Y, [-108, -99.8, -98, -92, -78, -66], [-2.6, -1.8, 0.2, 1.4, 3.6, 4.5])
    k = np.clip((X + 41.5) / 2.0, 0, 1); k = k * k * (3 - 2 * k)
    h = hill * (1 - k) + ter * k
    # east end: down to the front street and the plazuela
    east = X > -15.8
    h = np.where(east & (Y >= -91.8) & (Y < -77.5), np.where(X > -8.9, -0.4, LANE_H), h)
    h = np.where(east & (Y < -91.8) & (Y > WALL_Y), np.interp(X, [-15.8, -13.4, -13.2], [LANE_H, 0.8, -1.4]), h)
    h = np.where((X > -13.3) & (Y < -94.6) & (Y > WALL_Y - 0.1), street_h(Y), h)
    h = np.where((X > -8.9) & (Y < -84.0) & (Y > -97), np.interp(Y, [-97, -88, -84], [-1.6, -0.6, -0.4]), h)
    for name in ('side_street', 'front_street', 'lane'):
        m, hh = on_way(X, Y, SAMPLES_OF[name], 0.15); h = np.where(m, street_h(Y) if name == 'side_street' else hh, h)
    for a, b, _ in AZOTEAS:                                          # the houses under the lane are dug into the terrace
        h = np.where((X > a - 0.1) & (X < b + 0.1) & (Y < WALL_Y + 4.5) & (Y > WALL_Y - 0.1), -2.5, h)
    h = np.where((X < -43.6) & (Y > -100.0) & (Y < -91.0) & (h > -1.7), -1.7, h)      # farm yard, level with the street
    x0, x1, yt, yf, _, _, _ = STEPS['blue_steps']
    h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), -2.5, h)
    return h


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    c = np.tile(np.array((118, 144, 82), float), (len(X), 1))
    c[(Y < -77.5) & (Y > -91.3) & (X > -34.5) & (X < -16)] = COL['yard']
    c[(X < -43.6) & (Y > -100.0) & (Y < -91.0)] = COL['yard']
    c[(X > -15.8) & (X < -8.9) & (Y > -91.8) & (Y < -77.5)] = COL['yard']
    way = way_colour(X)
    x0, x1, y0, y1, _ = YARDS['plazuela']
    m = (X > x0) & (X < x1) & (Y > y0) & (Y < y1); c[m] = COL['pave']
    x0, x1, y0, y1, _ = YARDS['chapel_yard']
    m = (X > x0) & (X < x1) & (Y > y0) & (Y < y1); c[m] = COL['pave2']
    for name in WAYS:
        m, _ = on_way(X, Y, SAMPLES_OF[name]); c[m] = way[m]
    return c


S.terrain(ground, colour, -53, 3, -110, -56, res=0.12, steep_dz=0.24)

# ------------------------------------------------------------------ walls: clean capped faces over the terrain steps

def wall(xa, xb, y, top, bot, par=0.0):  # noqa: E302
    S.wall_run(xa, y, xb, y, top, bot, 0.45, par=par)


for a, b in ((-40.0, -36.2), (-30.6, -28.9), (-23.0, -22.1), (-19.1, -18.4)):
    wall(a, b, WALL_Y, LANE_H, -2.6, 0.35)
for a, b in ((-37.5, -30.1), (-28.3, -21.1), (-19.3, -15.9)):
    wall(a, b, -91.35, HOME_H, 1.0, 0.45)                                  # home terrace, low parapet along the yard
wall(-37.0, -16.2, -77.5, UPPER_H, 2.6, 0.0)
wall(-16.2, -8.5, -77.5, UPPER_H, 0.6, 0.0)
wall(-15.9, -9.0, -91.4, LANE_H, -1.6, 0.3)
S.wall_run(-9.0, -91.4, -9.0, -78.0, LANE_H, -1.6, 0.4, par=0.3)
S.wall_run(-51.8, -90.9, -44.0, -90.9, 1.7, -2.0, 0.45)                                    # behind the farm yard
for a, b, _ in AZOTEAS:                                                                    # lane kerb wall above the azoteas
    S.wall_run(a, -94.85, b, -94.85, LANE_H, -2.0, 0.3, par=0.35)
S.wall_run(-15.9, -91.3, -15.9, -78.0, HOME_H, 0.8, 0.4, par=0.4)
S.wall_run(-13.45, -95.2, -13.45, -99.5, 0.6, -2.4, 0.4)
# low garden wall along the south side of the street, open at the two callejones
for a, b in ((-40.2, -30.0), (-30.0, -19.5), (-17.3, -6.0), (-6.0, 1.0)):
    S.wall_run(a, -104.75, b, -104.75, -2.2, -3.4, 0.3, par=0.0, col=(206, 192, 170))
for x in (-19.4, -17.4):
    S.wall_run(x, -104.8, x, -108.5, -2.0, -3.6, 0.3, col=(206, 192, 170))


for n, rail in (('blue_steps', BLUE), ('home_steps', None), ('neighbour_steps', None)):
    steps(S, STEPS[n], rail)
S.mark('blue_steps', -20.6, -98, 0)

# ------------------------------------------------------------------ houses. FOOT = solid footprints for the walk check
FOOT = []


def house(*a, **k):
    kit_house(S, FOOT, *a, **k)


house('home', -33.0, -26.2, -86.0, 7.6, HOME_H, 3.5, (236, 206, 150), 'gable', door_u=0.9)
S.box((186, 98, 66), -33.2, -26.0, -88.2, -86.0, HOME_H + 2.5, HOME_H + 2.65)                # porch roof
for x in (-33.0, -29.9, -26.3):
    S.box(COL['wood'], x, x + 0.16, -88.1, -87.94, HOME_H, HOME_H + 2.5)
house('neighbour', -23.6, -17.2, -86.2, 7.2, HOME_H, 3.4, (128, 176, 168), 'flat', door_u=1.0)
house('house_by_ramp', -14.8, -9.6, -89.0, 7.0, LANE_H, 3.4, (214, 150, 120), 'gable')
house('front_a', -8.4, -4.0, -84.3, 7.5, -0.4, 6.6, (226, 196, 120), 'flat')
house('front_b', -4.0, 1.5, -84.3, 7.5, -0.4, 5.0, (200, 120, 140), 'gable')
house('corner', -4.8, 1.5, -98.9, 5.4, -1.75, 3.4, (150, 160, 200), 'flat', door_u=-1.2, shop=True)
for i, (a, b, rf) in enumerate(AZOTEAS):                                                       # roofs at lane level
    house('under_lane_%d' % (i + 1), a, b, WALL_Y - 0.15, 4.4, -1.85, 3.1, fade(i * 3 + 1, a), rf, tinaco=i != 0)
house('chapel', -39.2, -35.4, -82.0, 6.0, HOME_H, 4.4, (240, 236, 224), 'gable', door_u=0.0, tinaco=False)
S.box((240, 236, 224), -38.0, -36.6, -82.0, -81.6, HOME_H + 5.0, HOME_H + 7.0)                 # small bell gable
S.box((170, 120, 50), -37.5, -37.1, -82.06, -81.98, HOME_H + 5.6, HOME_H + 6.2)
house('west_upper', -51.5, -46.4, -76.0, 6.0, 3.7, 3.0, fade(5, -49), 'tin')
house('farm', -51.2, -46.6, -96.4, 4.6, -1.7, 2.9, fade(2, -48), 'tin')
# roof of the yellow house at the top of riverside west (its front is on that screen)
P = frame((-14.6, -117.0), (1, 0), (0, -1))
S.lbox((226, 170, 70), P, -3.1, 3.1, 0, 4, -4, 2.1); S.gable(COL['roof'], P, -3.1, 3.1, 0, 4, 2.1, 1.0)

# ------------------------------------------------------------------ plazuela: tree with a round bench, public tap
TX, TY = -12.0, -98.0
S.cyl(COL['stone'], (TX, TY), 0.95, -2.2, float(street_h(TY)) + 0.45, 16)
S.tree(TX, TY, float(street_h(TY)) + 0.2, 1.9, COL['leaf'], 2.0)
S.box(COL['stone'], -5.9, -5.2, -97.4, -96.8, -2, -0.6); S.box(BLUE, -5.62, -5.5, -97.5, -97.4, -1.0, -0.8)
S.mark('plazuela', -9, -100.6, -1.8); S.mark('tap', -5.5, -97.2, -0.4)
FOOT.append(dict(name='tree_bench', x=[TX - 0.95, TX + 0.95], y=[TY - 0.95, TY + 0.95], h=-1.6, top=-1.2))
FOOT.append(dict(name='tap', x=[-5.9, -5.2], y=[-97.4, -96.8], h=-1.6, top=-0.6))

# ------------------------------------------------------------------ dressing: everyday, present day
def car(x, y, h, col):  # noqa: E302
    S.box(col, x, x + 4.1, y, y + 1.7, h + 0.25, h + 0.95); S.box((60, 66, 76), x + 0.9, x + 3.2, y + 0.12, y + 1.58, h + 0.95, h + 1.5)
    for wx in (x + 0.5, x + 2.9):
        S.box((30, 30, 32), wx, wx + 0.65, y - 0.03, y + 1.73, h, h + 0.6)


car(-29.2, -101.6, -1.98, (190, 60, 50)); FOOT.append(dict(name='car', x=[-29.2, -25.1], y=[-101.6, -99.9], h=-2, top=-0.5))
for x, y, h in [(-23.6, -100.2, -1.85), (-10.4, -92.0, 0.0), (-37.6, -95.0, 1.5), (-1.5, -100.0, -1.8), (-44.8, -84.0, 2.9)]:   # lamps
    lamp(S, x, y, h)
for x in (-32.4, -31.6):                                                                            # yard bits
    S.cyl((178, 96, 60), (x, -86.7), 0.25, HOME_H, HOME_H + 0.5); S.sphere(COL['leaf2'], (x, -86.7, HOME_H + 0.8), 0.4)
S.box((200, 200, 196), -25.7, -24.7, -84.4, -83.6, HOME_H, HOME_H + 0.9)                              # home lavadero
S.box(COL['wood'], -24.6, -24.4, -87.0, -80.0, HOME_H, HOME_H + 1.2)                                 # fence to the neighbour
for x, y, h, r in [(-34.2, -79.6, 3, 1.1), (-15.0, -79.3, 1.5, 1.1), (-33.5, -72.0, 4.5, 1.5), (-29, -69.5, 4.5, 1.4), (-24.5, -72.5, 4.5, 1.6),
                   (-20, -69.5, 4.5, 1.5), (-15.6, -72.6, 4.5, 1.5), (-11, -70.0, 4.5, 1.4), (-6.5, -71.5, 4.5, 1.5), (-1.5, -70, 4.5, 1.5),
                   (-47.2, -69.5, 4.2, 1.6), (-51.5, -84.5, 2.6, 1.7), (-44.6, -89.2, 1.6, 1.3)]:
    S.tree(x, y, float(ground(np.array([x]), np.array([y]))[0]), r, COL['leaf'] if r > 1.45 else COL['leaf2'], 1.7)
for x in np.arange(-51, -45.6, 0.5):                                                               # maize patch
    for y in np.arange(-93.4, -86.4, 1.0):
        if y > -90.2:
            S.box(COL['milpa'], x - 0.18, x + 0.18, y - 0.3, y + 0.3, float(np.interp(y, [-98, -92, -78], [0.2, 1.4, 3.6])) - 0.2,
                  float(np.interp(y, [-98, -92, -78], [0.2, 1.4, 3.6])) + 1.4)
for x in np.concatenate([np.arange(-39, -20, 1.3), np.arange(-16.6, -0, 1.4)]):                     # bushes below the street
    S.sphere(COL['leaf2'] if int(x) % 2 else COL['leaf'], (x + rng.uniform(-0.3, 0.3), -106.4, -2.7), 0.62)
for x, y, h in [(-28.2, -93.0, 1.5), (-9.5, -101.5, -2), (-40.6, -83.5, 3.0), (-18.4, -103.0, -2.1), (-2.5, -86.8, -0.5)]:
    S.person(x, y, h)
S.mark('alley', -18.4, -105.5, -2.3); S.mark('callejon_2', -41.4, -105.5, -2.3); S.mark('street_e', -2, -102, -2)
S.mark('front_e', -1.5, -86.8, -0.5); S.mark('lane_top', -40.7, -65.5, 4.4); S.mark('lane', -25, -93.2, 1.5)
S.mark('farm_gate', -47.2, -98.6, -1.7)

# walk check: name -> plan point that must be reachable ('edge' pins it to that side of the window)
TARGETS = {
    'alley (callejon 1)': (-18.4, -104, 0, 'bottom'), 'callejon 2': (-41.4, -104, 0, 'bottom'),
    'side street, right edge': (0, -102, float(street_h(-102)), 'right'), 'front street, right edge': (0, -86.8, -0.5, 'right'),
    'lane, top edge': (-40.7, 0, 0, 'top'), 'blue steps': (-20.6, -98, -0.3, ''), 'home door': (-28.7, -86.8, 3, ''),
    'neighbour door': (-19.4, -87, 3, ''), 'chapel door': (-37.3, -82.8, 3, ''), 'farm yard': (-47.2, -98.6, -1.7, ''),
    'plazuela': (-9, -99, float(street_h(-99)), ''),
}
LABELS = [  # mark, text, dx, dy (1x px), style
    ('alley', 'the alley from the riverside', 0, -8, 'link big'), ('callejon_2', 'second alley from the riverside', 0, -8, 'link'),
    ('street_e', 'to main street ->', -50, 0, 'link'), ('front_e', 'to main street ->', -50, 0, 'link'),
    ('lane_top', 'up to the water tower and gardens (next guide)', 120, 0, 'link'), ('blue_steps', 'blue-rail steps', 0, 0, 'big'),
    ('home', 'HOME', 0, 24, 'big'), ('neighbour', 'neighbour', 0, -30, 'big'), ('chapel', 'chapel', 0, 30, 'big'),
    ('under_lane_1', 'houses under the lane: roofs at lane level', 90, 50, ''), ('plazuela', 'plazuela: big tree, bench, tap', -20, 0, ''),
    ('corner', 'corner shop', 0, 60, ''), ('farm', 'farm yard', 0, 66, ''), ('lane', 'lane', -90, 0, ''),
]
json.dump(dict(window=WINDOW, ways={k: np.round(v[:, :4], 3).tolist() for k, v in SAMPLES_OF.items()},
               steps=STEPS, yards={k: list(v) for k, v in YARDS.items()}, foot=FOOT, targets=TARGETS, labels=LABELS), open(OUT / 'hillside_lower-walk.json', 'w'))
S.render(OUT, 'hillside_lower', WINDOW, SCALE, SAMPLES)
print('done')
