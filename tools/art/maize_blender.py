"""Maize fields on the south bank, west of the arrival area: Blender guide at the game camera.

python tools/art/maize_blender.py [--samples=20] [--scale=2] OUTDIR

Window x -656..656, y 2112..2944 (square canvas px). The right edge is the arrival area's left edge. Layout source:
village model draft 2 (approved 2026-12-18), field pin 9 and the two south bank houses.

A cart track passes the two houses, which back onto the river. Below it, field paths run between blocks of maize at
different stages: tall and in tassel, young, cut and stacked, and a mixed plot with squash and beans. An irrigation
ditch runs along the bottom; the path beyond it goes on to the road south.

Level: river plain, -5, falling half a metre to the ditch.

Ways in and out:
  top edge     river path to the bridge and main street (x about 380)
  right edge   grass behind the arrival farmhouse (y about 2200), the footpath through its maize (y about 2584),
               the ditch path to the road south (y about 2908)
  left edge    the cart track, closed by a field gate

Writes OUTDIR/maize.blend, -model-2x.png, -marks.json and -walk.json (read by layout_sheet.py).
"""
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fields_kit import BLOCK, COL, CONC, DIRT, DRY, PLANK, WIRE, Area, frame  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)


def plain(X, Y):
    return -5.0 - 0.6 * np.clip((-168 - np.asarray(Y, float)) / 48, 0, 1)


A = Area((-656, 2112, 656, 2944), plain, 9); S = A.S
PATH = COL['path']
# ------------------------------------------------------------------ ways
A.way('cart_track', [(690, 2196, 2.6), (600, 2204, 2.8), (500, 2262, 3.0), (380, 2322, 3.0), (200, 2338, 3.0), (0, 2330, 3.0), (-200, 2342, 3.0), (-420, 2362, 3.0), (-560, 2352, 3.0), (-700, 2346, 3.0)])
A.way('river_path', [(384, 2070, 1.8), (384, 2120, 1.8), (398, 2200, 1.8), (400, 2300, 1.9)], PATH)
A.way('alley_east', [(112, 2340, 1.9), (120, 2440, 1.8), (108, 2540, 1.8), (110, 2630, 1.9), (128, 2740, 1.8), (130, 2830, 1.8)], PATH)
A.way('alley_west', [(-330, 2350, 1.8), (-326, 2460, 1.7), (-338, 2560, 1.7), (-330, 2660, 1.8)], PATH)
A.way('cross_path', [(700, 2584, 1.5), (600, 2584, 1.6), (440, 2598, 1.7), (260, 2616, 1.7), (110, 2622, 1.8), (-100, 2634, 1.7), (-330, 2650, 1.7), (-480, 2690, 1.7), (-572, 2620, 1.7), (-590, 2500, 1.7), (-570, 2360, 1.8)], PATH)
A.way('shade_path', [(-420, 2682, 1.6), (-400, 2760, 1.6), (-330, 2806, 1.6), (-160, 2806, 1.6), (0, 2790, 1.6), (120, 2786, 1.6)], PATH)
A.way('ditch_path', [(130, 2892, 1.7), (260, 2900, 1.7), (440, 2896, 1.7), (700, 2904, 1.7)], PATH)
A.way('ditch_path_west', [(140, 2894, 1.6), (0, 2900, 1.6), (-160, 2898, 1.6), (-260, 2892, 1.5)], PATH)
A.set_ditch([(-720, 2838), (-560, 2846), (-380, 2858), (-180, 2852), (60, 2858), (300, 2864), (500, 2858), (740, 2866)])
# ------------------------------------------------------------------ house plots and fields (soil is part of the ground)
A.pad(214, 2210, 366, 2318, -4.95); A.pad(-214, 2190, -56, 2318, -4.9); A.pad(-470, 2240, -380, 2318, -5.0)
A.field(164, 2424, 614, 2554, gaps=[(330, 2440, 490, 2600)], name='tall', slant=-0.04)
A.field(-286, 2430, 66, 2586, name='tall_west', slant=-0.035)
A.field(-546, 2424, -376, 2620, kind='squash', step=30, name='mixed')
A.field(182, 2664, 616, 2820, kind='young', name='young', slant=-0.04)
A.field(-350, 2716, 70, 2772, kind='stooks', step=52, name='stooks')
A.terrain()
A.bridge(108, 2836, 152, 2882, name='plank bridge')
for x in range(-540, -380, 40):                                             # a few maize stalks among the squash
    A.later.append(('maize', [(x + 10, 2470), (x + 24, 2560)]))
A.plant()

# ------------------------------------------------------------------ house 1: fronts the track, tiled roof, porch
X, Y, _, _ = A.at(290, 2284); h = -4.95
A.house('house_east', X, Y, 'front', 5.4, 5.0, h, 3.0, (196, 170, 140), 'gable', door_u=-0.9, walk=2.0)
S.box(COL['tin'], X - 2.7, X + 2.7, Y - 1.5, Y, h + 2.4, h + 2.52)
for q in (-2.55, 2.55):
    S.box(PLANK, X + q - 0.08, X + q + 0.08, Y - 1.45, Y - 1.3, h, h + 2.4)
# house 2: sideways, raw block, door on the right
X2, Y2, _, _ = A.at(-150, 2286); h2 = -4.9
A.house('house_west', X2, Y2, 'right', 5.4, 4.8, h2, 3.0, BLOCK, 'flat', 0.2, tinaco=True)
A.yard('house_west_door', X2 + 2.5, X2 + 4.3, Y2 + 0.2, Y2 + 4.6, h2); A.yard('house_west_path', X2 + 2.4, X2 + 4.2, Y2 - 3.4, Y2 + 0.4, h2); A.yard('house_west_front', X2 - 2.4, X2 + 4.3, Y2 - 2.0, Y2 - 0.1, h2)
XL, YL, hl, _ = A.at(6, 2262)                                             # washing line and wash basin in the yard
for u in (-1.0, 2.2):
    S.box(COL['wood'], XL + u - 0.05, XL + u + 0.05, YL, YL + 0.1, hl - 0.3, hl + 2.0)
S.box(WIRE, XL - 1.0, XL + 2.2, YL + 0.03, YL + 0.07, hl + 1.9, hl + 1.94)
for i, col in enumerate([(236, 236, 230), (90, 140, 190), (214, 90, 80)]):
    S.box(col, XL - 0.7 + i, XL + i, YL + 0.03, YL + 0.07, hl + 1.0, hl + 1.9)
A.block('washing', XL - 1.1, XL + 2.3, YL, YL + 0.1, hl, hl + 1)
# corn crib (cincolote): tall slatted box on legs, full of cobs
XC, YC, hc, _ = A.at(172, 2296)
S.box((226, 184, 92), XC - 0.75, XC + 0.75, YC, YC + 1.2, hc + 0.5, hc + 3.1)
for z in np.arange(0.5, 3.2, 0.4):
    S.box(PLANK, XC - 0.85, XC + 0.85, YC - 0.08, YC + 1.28, hc + z, hc + z + 0.13)
for q in (-0.75, 0.75):
    S.box(PLANK, XC + q - 0.08, XC + q + 0.08, YC - 0.06, YC + 0.1, hc, hc + 3.2)
S.gable(COL['tin'], frame((XC, YC), (1, 0), (0, -1)), -0.9, 0.9, 0, 1.2, hc + 3.2, 0.45, 0.25)
A.block('corn crib', XC - 0.85, XC + 0.85, YC, YC + 1.2, hc, hc + 3.6)
A.yard('shed_path', -444 / 26, -406 / 26, A.at(-425, 2360)[1], A.at(-425, 2303)[1], -5.0)
# tool shed, planks and tin, with a hand cart
XS, YS, hs, _ = A.at(-425, 2300)
A.house('shed', XS, YS, 'front', 3.0, 3.0, hs, 2.4, PLANK, 'tin', door_u=0.2, walk=1.4)
XT, YT, ht, _ = A.at(-352, 2296)
S.box(PLANK, XT - 0.8, XT + 0.8, YT, YT + 0.9, ht + 0.45, ht + 0.75); S.cyl((60, 56, 52), (XT - 0.4, YT - 0.05), 0.3, ht, ht + 0.6, 8); A.block('cart', XT - 0.8, XT + 0.8, YT, YT + 0.9, ht, ht + 0.8)

# ------------------------------------------------------------------ scarecrow in the open bay of the tall maize
X, Y, h, _ = A.at(410, 2486)
S.box(PLANK, X - 0.06, X + 0.06, Y - 0.05, Y + 0.05, h, h + 2.0); S.box((190, 80, 70), X - 0.35, X + 0.35, Y - 0.12, Y + 0.12, h + 0.9, h + 1.65)
S.box((190, 80, 70), X - 0.95, X + 0.95, Y - 0.07, Y + 0.07, h + 1.4, h + 1.6); S.sphere(DRY, (X, Y, h + 1.9), 0.24, 1, 6); S.cyl((214, 186, 120), (X, Y), 0.5, h + 2.02, h + 2.08, 12); S.cyl((214, 186, 120), (X, Y), 0.24, h + 2.05, h + 2.3, 10)
A.block('scarecrow', X - 0.3, X + 0.3, Y - 0.15, Y + 0.15, h, h + 0.5); A.yard('bay', 352 / 26, 470 / 26, A.at(400, 2590)[1], A.at(400, 2500)[1], h)
# ------------------------------------------------------------------ the big tree where people eat, with a log and a table
A.tree(-440, 2790, 3.0, 2.6, (124, 150, 62), 'big_tree')
X, Y, h, _ = A.at(-520, 2806); S.box(PLANK, X - 1.1, X + 1.1, Y - 0.25, Y + 0.25, h, h + 0.4); A.block('log seat', X - 1.1, X + 1.1, Y - 0.25, Y + 0.25, h, h + 0.4)
A.yard('shade', -560 / 26, -400 / 26, A.at(-440, 2822)[1], A.at(-440, 2776)[1], h)
# sluice in the ditch, well-worn concrete
X, Y, h, _ = A.at(-60, 2856)
for q in (-0.7, 0.7):
    S.box(CONC, X + q - 0.12, X + q + 0.12, Y - 0.8, Y + 0.8, h - 0.8, h + 0.7)
S.box((90, 110, 120), X - 0.6, X + 0.6, Y - 0.05, Y + 0.05, h - 0.6, h + 0.5); S.box(CONC, X - 0.8, X + 0.8, Y - 0.15, Y + 0.15, h + 0.7, h + 0.85); S.mark('sluice', X, Y, h + 0.6)

# ------------------------------------------------------------------ edges: river trees, field gate, stone wall, hedge
for x, y, r in [(-580, 2232, 1.9), (-500, 2160, 1.6), (-300, 2236, 1.9), (-250, 2150, 1.5), (30, 2210, 1.8), (110, 2160, 1.5), (480, 2186, 1.6), (590, 2150, 1.4)]:
    A.tree(x, y, r, 1.8)
A.wall([(-640, 2300), (-640, 2150)]); A.wall([(-640, 2390), (-640, 2700)])
X, Y, h, _ = A.at(-640, 2306); Yb = A.at(-640, 2388)[1]                     # field gate over the track, shut
for y in (Y, Yb):
    S.box(COL['wood'], X - 0.12, X + 0.12, y - 0.12, y + 0.12, h - 0.4, h + 1.5)
for z in (0.35, 0.75, 1.15):
    S.box(PLANK, X - 0.05, X + 0.05, Yb, Y, h + z, h + z + 0.12)
A.block('field gate', X - 0.2, X + 0.2, Yb, Y, h, h + 1.3); S.mark('gate', X, Y, h + 1.6)
for x in np.arange(-640, 660, 24):                                          # low scrub closes the bottom edge, below the path
    X, Y, h, _ = A.at(x, 2944 + A.rng.uniform(-4, 6)); S.sphere(COL['leaf2'] if A.rng.random() < 0.6 else COL['leaf'], (X, Y, h + 0.2), A.rng.uniform(0.4, 0.62))
for x in np.arange(-630, -300, 26):
    X, Y, h, _ = A.at(x, 2912 + 6 * np.sin(x)); S.sphere(COL['leaf2'], (X, Y, h + 0.3), 0.6)
for x, y in [(330, 2338), (-70, 2336), (112, 2580), (-420, 2822), (560, 2604), (396, 2160), (300, 2906)]:
    A.person(x, y)
for x, y in [(440, 2262), (-250, 2320)]:
    A.lamp(x, y)

# ------------------------------------------------------------------ sheet data
A.goal('river path, top edge', 384, 2122, 'top'); A.goal('arrival grass, right edge', 650, 2200, 'right'); A.goal('arrival footpath, right edge', 650, 2584, 'right')
A.goal('ditch path, right edge', 650, 2907, 'right'); A.goal('house east door', 268, 2296); A.goal('house west door', -72, 2272); A.goal('shed door', -420, 2312)
A.goal('scarecrow bay', 440, 2530); A.goal('alley east', 118, 2480); A.goal('alley west', -330, 2500); A.goal('big tree', -470, 2816); A.goal('gate, inside', -590, 2352); A.goal('west end of the ditch path', -200, 2898)
for x, y, t, st in [(390, 2128, '^ river path to the bridge', 'link'), (600, 2222, 'behind the farmhouse ->', 'link'), (590, 2584, 'arrival footpath ->', 'link'), (560, 2926, 'to the road south ->', 'link'),
                    (-590, 2328, 'field gate, shut', 'link'), (390, 2440, 'TALL MAIZE, IN TASSEL', 'big'), (-110, 2470, 'TALL MAIZE', 'big'), (-462, 2510, 'squash, beans, some maize', ''), (400, 2740, 'YOUNG MAIZE', 'big'),
                    (-140, 2722, 'CUT MAIZE, STACKED TO DRY', 'big'), (290, 2170, 'house, porch', ''), (-150, 2170, 'sideways house', ''), (172, 2196, 'corn crib', ''), (-425, 2222, 'tool shed', ''), (410, 2536, 'scarecrow, open bay', ''),
                    (-440, 2690, 'big shade tree', ''), (-60, 2872, 'sluice gate', ''), (130, 2866, 'planks', ''), (330, 2864, 'irrigation ditch', ''), (0, 2332, 'cart track', '')]:
    A.label(x, y, t, st)
A.finish(OUT, 'maize', float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done')
