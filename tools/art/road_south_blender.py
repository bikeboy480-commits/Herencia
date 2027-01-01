"""The road out of the village, south of the arrival area: Blender guide at the game camera.

python tools/art/road_south_blender.py [--samples=20] [--scale=2] OUTDIR

Window x 656..2000, y 2848..3680 (square canvas px). The top edge is the arrival area's bottom edge. Layout source:
village model draft 2 (approved 2026-12-18), 'road_out'.

The dirt road leaves the welcome arch, bends downhill past the last plots and comes out at a paved two-lane highway.
The highway is where the village stops: it runs off both sides, and feet stay on its near shoulder.

Levels: arrival -5, highway -7. Away from the road the land falls in one step, an earth and stone bank: the last house and
the unfinished one stand above it, the tyre shop and the food stand below. The road runs down between on a ramp.

Every piece of land has a use and trees stand in groves, hedges and thickets (v6, 2027-01-01): the first guide had
single trees spread evenly over empty grass, and the painting came back looking like stickers on a lawn.

Ways in and out:
  top edge     the road (x about 1002), the pasture's cart track (x about 1700)
  left edge    the ditch path from the maize fields (y about 2904)

Writes OUTDIR/road_south.blend, -model-2x.png, -marks.json and -walk.json (read by layout_sheet.py).
"""
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fields_kit import BLOCK, COL, CONC, PLANK, Area, frame  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
ASPHALT, YELLOW, WHITE = (92, 92, 96), (222, 180, 70), (226, 224, 214)


def fall(X, Y):
    """Flat at the arrival, 2 m down to the highway, then the valley drops away behind the guard rail.
    By the road an even slope; to both sides a level terrace that ends in a bank 1.4 m high."""
    X, D = np.asarray(X, float), -np.asarray(Y, float)
    slope = np.interp(D, [214, 222, 252, 270, 271.5, 290], [-5.0, -5.15, -7.0, -7.0, -7.4, -14.0])
    edge = np.where(X > 1150 / 26, 238.6, 241.6) + 0.45 * np.sin(X * 0.55) + 0.25 * np.sin(X * 1.3 + 1)
    step = -5.1 - 1.4 * np.clip((D - edge) / 0.9, 0, 1) - 0.5 * np.clip((D - edge - 0.9) / (251 - edge), 0, 1)
    side = np.clip(np.maximum(X - 1262 / 26, 1030 / 26 - X) / 3.0, 0, 1) * np.clip((D - 222) / 5, 0, 1) * (D < 252)
    return slope * (1 - side) + step * side


A = Area((656, 2848, 2000, 3680), fall, 21); S = A.S
PATH, GRAVEL = COL['path'], (184, 172, 148)
HY = A.at(1200, 3556)[1]                                                    # middle of the highway
# ------------------------------------------------------------------ ways
A.way('shoulder', [(600, 3470, 2.6), (900, 3468, 2.8), (1200, 3466, 3.0), (1500, 3466, 3.0), (1800, 3468, 2.8), (2060, 3470, 2.6)], GRAVEL)
A.way('road', [(1002, 2800, 4.4), (1002, 2860, 4.4), (1004, 2950, 4.3), (1040, 3060, 4.2), (1120, 3170, 4.2), (1182, 3280, 4.3), (1200, 3390, 4.8), (1200, 3480, 6.4)])
A.way('ditch_path', [(610, 2904, 1.7), (700, 2904, 1.7), (800, 2918, 1.7), (900, 2938, 1.7), (1000, 2948, 1.8)], PATH)
A.way('pasture_track', [(1694, 2800, 1.7), (1694, 2860, 1.7), (1708, 3000, 1.9), (1722, 3090, 1.9), (1690, 3176, 1.9), (1570, 3212, 1.9), (1400, 3212, 2.0), (1150, 3218, 2.2)])
A.way('plot_path', [(1130, 3190, 1.8), (1010, 3224, 1.8), (870, 3236, 1.8)], PATH)
A.way('roadside', [(1190, 3400, 2.4), (1090, 3432, 2.2), (960, 3440, 2.2)], GRAVEL)
A.way('forecourt', [(1210, 3420, 3.0), (1330, 3436, 3.2), (1480, 3440, 3.2)], GRAVEL)
A.set_ditch([(590, 2866), (720, 2868), (840, 2880), (912, 2920), (944, 3000), (985, 3090), (1052, 3172), (1104, 3270), (1112, 3360), (1108, 3404)], 1.2)
# ------------------------------------------------------------------ plots
A.pad(1446, 3080, 1640, 3196, A.at(1560, 3170)[2]); A.pad(752, 3140, 930, 3250, A.at(840, 3215)[2], (172, 156, 128)); A.pad(1318, 3330, 1530, 3420, A.at(1420, 3404)[2], GRAVEL)
A.field(676, 2976, 868, 3080, kind='beans', name='beans', slant=0.03)
A.field(1772, 3098, 1936, 3176, kind='squash', name='squash')
A.way('mud', [(1846, 2922, 2.4), (1890, 2930, 3.0), (1926, 2926, 2.0)], (126, 100, 72))        # where the animals drink
A.way('shrine', [(1180, 3196, 1.2), (1240, 3184, 2.0), (1330, 3160, 3.0)], COL['yard']); A.way('stand_yard', [(760, 3428, 2.4), (960, 3428, 2.4)], COL['yard'])
A.terrain()
A.bridge(888, 2918, 960, 2968, col=CONC, name='slab bridge'); A.bridge(1066, 3180, 1128, 3240, col=PLANK, name='plank bridge')
A.plant()

# ------------------------------------------------------------------ the highway
def lane(col, x0, x1, dy0, dy1, up):
    S.box(col, x0 / 26, x1 / 26, HY + dy0, HY + dy1, -7.4, -7.0 + up)


lane(ASPHALT, 600, 2060, -3.6, 3.6, 0.04); lane(YELLOW, 600, 2060, -0.16, -0.05, 0.06); lane(YELLOW, 600, 2060, 0.05, 0.16, 0.06)
for dy in (-3.3, 3.3):
    lane(WHITE, 600, 2060, dy - 0.06, dy + 0.06, 0.06)
for x in np.arange(1060, 1350, 280):                                        # speed bumps each side of the junction
    lane(YELLOW, x, x + 14, -3.3, 3.3, 0.1)
A.block('highway', 600 / 26, 2060 / 26, HY - 6, HY + 3.7, -7.0, -6.9); S.mark('highway', 1330 / 26, HY - 1.7, -7.0)
for x in np.arange(650, 2030, 52):                                          # guard rail over the valley
    S.box((120, 124, 126), x / 26 - 0.06, x / 26 + 0.06, HY - 4.6, HY - 4.5, -7.6, -6.3)
S.box((196, 200, 200), 600 / 26, 2060 / 26, HY - 4.45, HY - 4.38, -6.65, -6.3)
for x in np.arange(640, 2040, 46):                                          # tree tops in the valley
    X, Y, h, _ = A.at(x + A.rng.uniform(-10, 10), 3676 + A.rng.uniform(-22, 14)); S.sphere(COL['leaf'] if A.rng.random() < 0.6 else COL['leaf2'], (X, Y, h + 0.2), A.rng.uniform(0.9, 1.9))
for y0, y1 in ((3404, 3452),):                                              # culvert that takes the ditch under the shoulder
    X, Y, h, _ = A.at(1108, y0); S.box(CONC, X - 1.1, X + 1.1, Y - 0.5, Y + 0.1, h - 1, h + 0.35); S.box((40, 40, 44), X - 0.5, X + 0.5, Y + 0.09, Y + 0.13, h - 0.9, h - 0.1)
    A.block('culvert', X - 1.1, X + 1.1, Y - 0.5, Y + 0.1, h, h + 0.35)

# ------------------------------------------------------------------ tyre shop at the junction: open bay, tyres, compressor
X, Y, h, _ = A.at(1420, 3396); h = A.at(1420, 3404)[2]
A.house('tyre_shop', X, Y, 'front', 7.0, 4.6, h, 3.3, (120, 170, 160), 'tin', door_u=-2.4, walk=1.8)
S.box((44, 42, 46), X - 1.2, X + 2.9, Y - 0.07, Y + 0.02, h, h + 2.6); S.box(COL['tin'], X - 1.5, X + 3.2, Y - 1.5, Y, h + 2.75, h + 2.87)
for q in (-1.4, 3.1):
    S.box(COL['iron'], X + q - 0.06, X + q + 0.06, Y - 1.45, Y - 1.33, h, h + 2.75)
for i, (dx, n) in enumerate([(4.0, 4), (4.75, 3), (5.5, 2)]):
    for k in range(n):
        S.cyl((44, 44, 48), (X + dx, Y - 0.1), 0.38, h + 0.24 * k, h + 0.24 * k + 0.22, 12)
A.block('tyres', X + 3.6, X + 5.9, Y - 0.5, Y + 0.3, h, h + 1)
S.cyl((196, 60, 50), (X - 4.2, Y + 0.3), 0.35, h + 0.3, h + 1.2); A.block('compressor', X - 4.6, X - 3.8, Y - 0.1, Y + 0.7, h, h + 1.2)
# ------------------------------------------------------------------ roadside food stand under a tin roof
X, Y, h, _ = A.at(850, 3408)
for a in (-2.8, 2.8):
    for b in (0.0, 3.0):
        S.box(PLANK, X + a - 0.08, X + a + 0.08, Y + b - 0.08, Y + b + 0.08, h, h + 2.6 + b * 0.12)
S.gable(COL['tin'], frame((X, Y), (1, 0), (0, -1)), -2.9, 2.9, 0, 3.0, h + 2.6, 0.5, 0.3)
S.box((230, 170, 60), X - 2.5, X + 0.9, Y + 0.3, Y + 1.0, h - 0.3, h + 0.95); S.box(CONC, X + 1.3, X + 2.4, Y + 0.4, Y + 1.2, h - 0.3, h + 0.85)      # counter, clay griddle
for i, col in enumerate([(236, 120, 60), (226, 196, 60), (120, 170, 80), (214, 80, 70)]):
    S.box(col, X - 2.4 + i * 0.8, X - 1.75 + i * 0.8, Y + 0.35, Y + 0.95, h + 0.95, h + 1.15)
A.block('food stand', X - 2.9, X + 2.9, Y + 0.1, Y + 3.1, h, h + 2.9); S.mark('stand', X, Y, h + 2.4)
A.yard('stand_front', X - 2.8, X + 4.6, Y - 2.4, Y, h)
# ------------------------------------------------------------------ house still being built: grey block, steel rods up from the roof
X, Y, _, _ = A.at(840, 3216); h = A.at(840, 3215)[2]
S.box(BLOCK, X - 2.9, X + 2.9, Y, Y + 5.0, h - 1.5, h + 2.9); S.box(CONC, X - 3.0, X + 3.0, Y - 0.1, Y + 5.1, h + 2.9, h + 3.12)
S.box((44, 42, 46), X - 1.9, X - 0.9, Y - 0.05, Y + 0.02, h, h + 2.2); S.box((44, 42, 46), X + 0.7, X + 2.0, Y - 0.05, Y + 0.02, h + 1.0, h + 2.2)
for a in (-2.7, 0, 2.7):
    for b in (0.2, 4.8):
        S.box(CONC, X + a - 0.14, X + a + 0.14, Y + b - 0.14, Y + b + 0.14, h + 3.1, h + 3.5)
        for e in (-0.09, 0.09):
            S.box((120, 70, 50), X + a + e - 0.02, X + a + e + 0.02, Y + b - 0.02, Y + b + 0.02, h + 3.4, h + 4.5)
S.box(BLOCK, X + 1.5, X + 2.9, Y + 0.1, Y + 0.3, h + 3.1, h + 3.9)          # the upstairs wall, just begun
A.block('house in progress', X - 2.9, X + 2.9, Y, Y + 5.0, h, h + 3.2); S.mark('unfinished', X, Y, h + 3.2); A.yard('unfinished_front', X - 2.8, X + 3.4, Y - 1.8, Y - 0.05, h)
S.gable((206, 190, 150), frame((X + 4.0, Y - 0.9), (1, 0), (0, -1)), -0.7, 0.7, 0, 1.3, h, 0.7, 0.1); A.block('sand', X + 3.3, X + 4.7, Y - 0.9, Y + 0.4, h, h + 0.5)
S.box(BLOCK, X - 4.0, X - 3.1, Y - 0.6, Y + 0.3, h, h + 0.9); A.block('stacked block', X - 4.0, X - 3.1, Y - 0.6, Y + 0.3, h, h + 0.9)
# ------------------------------------------------------------------ last lived-in house: sideways, door on the left, yard fence
X, Y, _, _ = A.at(1560, 3172); h = A.at(1560, 3170)[2]
A.house('last_house', X, Y, 'left', 5.4, 4.8, h, 3.0, (206, 150, 120), 'gable', -0.2, tinaco=False)
A.yard('last_house_door', X - 4.2, X - 2.5, Y - 2.6, Y + 4.4, h); S.cyl((36, 36, 40), (X + 3.2, Y + 3.0), 0.55, h, h + 1.4); A.block('water tank', X + 2.65, X + 3.75, Y + 2.4, Y + 3.6, h, h + 1.4)
# ------------------------------------------------------------------ roadside chapel and the back of the blank road sign
X, Y, h, _ = A.at(1240, 3166)
S.box((236, 232, 220), X - 0.7, X + 0.7, Y, Y + 1.0, h - 0.4, h + 1.5); S.box((70, 110, 170), X - 0.4, X + 0.4, Y - 0.04, Y + 0.02, h + 0.5, h + 1.2)
S.gable(COL['roof'], frame((X, Y), (1, 0), (0, -1)), -0.7, 0.7, 0, 1.0, h + 1.5, 0.45, 0.12); S.box((236, 232, 220), X - 0.04, X + 0.04, Y + 0.4, Y + 0.48, h + 1.9, h + 2.7); S.box((236, 232, 220), X - 0.24, X + 0.24, Y + 0.4, Y + 0.48, h + 2.3, h + 2.38)
A.block('roadside chapel', X - 0.7, X + 0.7, Y, Y + 1.0, h, h + 1.9); S.mark('chapel', X, Y, h + 2.6)
X, Y, h, _ = A.at(1040, 3414)
for q in (-0.9, 0.9):
    S.box(COL['iron'], X + q - 0.05, X + q + 0.05, Y - 0.05, Y + 0.05, h, h + 2.9)
S.box((40, 110, 84), X - 1.3, X + 1.3, Y - 0.1, Y - 0.05, h + 1.8, h + 2.9); A.block('road sign', X - 1.0, X + 1.0, Y - 0.1, Y + 0.1, h, h + 0.4); S.mark('sign', X, Y, h + 2.3)

# ------------------------------------------------------------------ pasture end wall with its gate, orchard trees, big trees, agaves
A.wall([(1361, 2840), (1361, 2992), (1500, 3000), (1676, 3006)]); A.wall([(1744, 3006), (1860, 3000), (1981, 2990)]); A.wall([(1981, 2840), (1981, 2990)])
for x in (1676, 1744):
    X, Y, h, _ = A.at(x, 3006); S.box(COL['wood'], X - 0.14, X + 0.14, Y - 0.14, Y + 0.14, h - 0.3, h + 1.5)


def bush(x, y, r, col=None):
    X, Y, h, _ = A.at(x, y); S.sphere(col or (COL['leaf'] if A.rng.random() < 0.5 else COL['leaf2']), (X, Y, h + r * 0.35), r, 0.8, 5)
    A.block('bush', X - r * 0.8, X + r * 0.8, Y - 0.3, Y + 0.3, h, h + 0.4)


def hedge(pts, r=0.6, step=20):
    """Bushes run into each other along screen points, uneven in size."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(np.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            bush(x0 + (x1 - x0) * k / n + A.rng.uniform(-5, 5), y0 + (y1 - y0) * k / n + A.rng.uniform(-4, 4), r * A.rng.uniform(0.65, 1.25))


# the orange grove comes down from the arrival; no crown may cross the top edge, the arrival's art ends there
for x, y in [(1106, 2962), (1168, 2956), (1232, 2964), (1300, 2958), (1134, 3004), (1198, 3000), (1264, 3008), (1326, 3002), (1126, 3050), (1190, 3046),
             (1256, 3054), (1156, 3094)]:
    A.tree(x, y, A.rng.uniform(1.15, 1.4), 1.4)
for x, y in [(1712, 3306), (1772, 3298), (1832, 3308), (1890, 3296), (1682, 3348), (1742, 3350), (1802, 3346), (1862, 3354), (1716, 3392), (1778, 3390), (1838, 3396), (1900, 3388)]:
    A.tree(x, y, A.rng.uniform(1.0, 1.3), 1.0)                                # lime plot below the bank
for x, y, r in [(1982, 3060, 2.0), (1960, 3118, 1.6), (1990, 3170, 2.1), (1956, 3226, 1.8), (1992, 3290, 2.0), (1966, 3350, 1.7), (1990, 3410, 1.9),     # thicket closing the right edge
                (1400, 2980, 1.4), (1446, 2984, 1.2), (1944, 2978, 1.3),                     # shade for the animals
                (672, 3120, 2.0), (690, 3176, 2.3), (664, 3232, 1.9), (676, 3300, 2.0), (716, 3318, 1.6), (664, 3372, 1.7),     # thicket on the left edge
                (946, 3160, 1.2), (976, 3338, 1.4), (1020, 3356, 1.2),                                         # by the ditch
                (1268, 3340, 1.7), (1290, 3296, 1.4), (1572, 3326, 1.7), (1610, 3300, 1.5)]:  # house yard, both sides of the tyre shop
    A.tree(x, y, r, 1.8)
A.tree(1338, 3136, 2.7, 2.6, (124, 150, 62), 'big_tree')
hedge([(1570, 3244), (1650, 3248)]); hedge([(1800, 3240), (1940, 3246)], 0.5); hedge([(1250, 3246), (1310, 3250)], 0.5); hedge([(724, 3290), (770, 3288)], 0.5); hedge([(930, 3292), (976, 3294)], 0.5)   # top of the bank
hedge([(1940, 3080), (1946, 3200), (1936, 3400)], 0.7); hedge([(668, 3100), (664, 3400)], 0.7, 26)
hedge([(892, 2990), (928, 3076), (980, 3160)], 0.4, 24); hedge([(1370, 2880), (1374, 2984), (1480, 2990)], 0.45, 26); hedge([(1776, 3068), (1930, 3062)], 0.4)
A.fence([(1758, 3082), (1758, 3196), (1930, 3196)]); A.fence([(1480, 3196), (1480, 3206)]); A.fence([(1660, 3424), (1940, 3424)])
for x0, x1, y in [(1670, 1940, 3434), (700, 770, 3392)]:                    # agave hedges
    for x in np.arange(x0, x1, 30):
        X, Y, h, _ = A.at(x, y)
        for k in range(7):
            a = k * 0.9; S.add((70, 128, 124), [(X - 0.1 * np.sin(a), Y + 0.1 * np.cos(a), h), (X + 0.1 * np.sin(a), Y - 0.1 * np.cos(a), h), (X + 0.5 * np.cos(a), Y + 0.5 * np.sin(a), h + 0.75)], [[0, 1, 2]])
        A.block('agave', X - 0.4, X + 0.4, Y - 0.2, Y + 0.2, h, h + 0.5)
for x, y in [(1010, 3000), (1180, 3350), (1360, 3440), (930, 3440), (1716, 3060), (760, 2912), (1000, 3228)]:
    A.person(x, y)
for x, y in [(1076, 3050), (1270, 3430), (1000, 3416), (1470, 3240)]:
    A.lamp(x, y)

# ------------------------------------------------------------------ sheet data
A.goal('road, top edge', 1002, 2860, 'top'); A.goal('pasture track, top edge', 1700, 2860, 'top'); A.goal('ditch path, left edge', 664, 2904, 'left')
A.goal('tyre shop door', 1358, 3408); A.goal('food stand', 850, 3426); A.goal('house in progress', 830, 3230); A.goal('last house door', 1474, 3180)
A.goal('highway shoulder, west', 700, 3468); A.goal('highway shoulder, east', 1950, 3468)
for x, y, t, st in [(1002, 2866, '^ the welcome arch', 'link'), (1700, 2866, '^ pasture', 'link'), (730, 2892, '<- ditch path, maize fields', 'link'), (1330, 3586, 'PAVED HIGHWAY: the edge of the area, nobody crosses', 'big'),
                    (1430, 3280, 'TYRE SHOP', 'big'), (850, 3322, 'food stand', ''), (840, 3110, 'house still being built', ''), (1560, 3048, 'sideways house', ''), (1240, 3088, 'roadside chapel', ''),
                    (1338, 3030, 'big shade tree', ''), (1040, 3360, 'blank road sign', ''), (1110, 3250, 'planks', ''), (925, 2976, 'slab', ''), (780, 3040, 'beans', ''), (980, 3060, 'ditch', ''),
                    (1800, 3446, 'fence and agaves', ''), (1800, 3340, 'lime plot', ''), (1216, 2950, 'orange grove', ''), (1854, 3132, 'squash', ''), (1700, 3268, 'earth and stone bank', ''), (860, 3306, 'earth and stone bank', ''), (1886, 2940, 'mud', ''), (1340, 3660, 'guard rail, valley falls away', ''), (1710, 3020, 'pasture gate', '')]:
    A.label(x, y, t, st)
A.finish(OUT, 'road_south', float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done')
