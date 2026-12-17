"""Whole-village massing data (rough). Edit this file, then re-run village_blender.py.

Coordinates: square-canvas SCREEN px at 1x (x right, y down) plus ground height h in metres (square = 0).
Plan metres: X = x / 26, Y = -(y + 26 h) / 13 (Y = north). Screen grid cell cX rY starts at
x = (X - 2) * 656, y = (Y - 1) * 352 and is 688 x 384 (32 px overlap).

Status of each area: built (painted, in game), planned (layout approved, not painted),
proposed (this model's first guess, needs Matt's OK), beyond (outside the village: arrow only).
Spoiler-free: places are IDs and roles only.
"""
import math

# ------------------------------------------------------------------ helpers
def lin(y0, h0, y1, h1):
    """Height that changes linearly with screen y: returns (a, b) for h = a + b * y."""
    b = (h1 - h0) / (y1 - y0)
    return (h0 - b * y0, b)

MAIN_SLOPE = lin(1056, 0.0, 1850, -2.0)       # main street falls from the square to the river
HILL = lin(-450, 6.0, -2600, 23.0)            # the hill above the village
COFFEE = lin(1062, 0.0, -450, 6.0)            # coffee edge slope, east of the square
CLIMB_E = lin(-180, 2.0, -700, 8.0)           # terrace east switchback hillside
RIVER_W = -4.0                                # water surface
PLAIN = -2.0                                  # river plain, arrival

# ------------------------------------------------------------------ areas (outline rects, screen px)
AREAS = [
    dict(id='church_hill', name='Church terrace v5', status='built', rect=(496, -896, 1600, 32), label_at=(1050, -860)),
    dict(id='climbing_lane', name='Climbing lane', status='planned', rect=None),   # rect set from the lane geometry
    dict(id='square', name='Square', status='built', rect=(0, 0, 2000, 1088), label_at=(1000, 860)),
    dict(id='main_street', name='Main street + bridge', status='built', rect=(656, 1056, 1344, 2144), label_at=(1000, 1450)),
    dict(id='arrival', name='Arrival', status='built', rect=(656, 2112, 2000, 2848), label_at=(1300, 2580)),
    dict(id='loop_a', name='Hillside homes (loop A)', status='planned', rect=(-1312, 0, 0, 1440), extra=[(0, 1056, 688, 1440)], label_at=(-650, 40)),
    dict(id='loop_b', name='Coffee edge (loop B)', status='proposed', rect=(2000, 0, 3312, 1440), extra=[(1344, 1056, 2000, 1440)], label_at=(2650, 40)),
    dict(id='river_w', name='Riverside west', status='proposed', rect=(-1312, 1440, 656, 2144), label_at=(-150, 1520)),
    dict(id='river_e', name='Riverside east', status='proposed', rect=(1344, 1440, 3312, 2112), label_at=(2900, 1520)),
]

# ------------------------------------------------------------------ ground zones, painted in order (later wins)
# h: number, or ('lin', (a, b)). col: plan colour.
Z = []
def zone(name, poly, h, col, status='proposed'):
    Z.append(dict(name=name, poly=poly, h=h, col=col, status=status))

GRASS, DRY, FIELD = (104, 132, 78), (150, 150, 96), (118, 146, 80)
zone('plain', [(-1500, 1400), (3500, 1400), (3500, 3200), (-1500, 3200)], PLAIN, (112, 140, 82))
zone('riverside', [(-1500, 1300), (3500, 1300), (3500, 1880), (-1500, 1880)], ('lin', MAIN_SLOPE), (108, 138, 80))
zone('hill', [(-1500, -3200), (3500, -3200), (3500, -450), (-1500, -450)], ('lin', HILL), (84, 112, 66))
zone('square_backs', [(0, -450), (2000, -450), (2000, -20), (0, -20)], ('lin', lin(-20, 0.5, -450, 6.0)), (96, 124, 72))
zone('coffee', [(2000, -450), (3500, -450), (3500, 1062), (2000, 1062)], ('lin', COFFEE), (92, 122, 70))
zone('b_low', [(1344, 1040), (3500, 1040), (3500, 1460), (1344, 1460)], ('lin', MAIN_SLOPE), (150, 132, 104))
# loop A (from hillside_blender.py v2, the hillside thread's model; north edge clipped to the hill)
zone('a_gardens', [(-1500, -450), (-170, -450), (-170, 302), (-1500, 330)], 6.0, (120, 150, 84), 'planned')
zone('a_upper', [(-1500, 330), (-170, 302), (-170, 745), (-700, 770), (-880, 830), (-1000, 930), (-1120, 1060), (-1500, 1090)], 3.0, (118, 142, 82), 'planned')
zone('a_home', [(-1000, 930), (-880, 830), (-700, 770), (-170, 745), (-170, 1062), (-100, 1140), (-600, 1125), (-900, 1110), (-1000, 1070)], 1.5, (112, 136, 80), 'planned')
zone('a_lower', [(-1500, 1090), (-1120, 1060), (-1000, 1070), (-900, 1110), (-600, 1125), (-100, 1140), (32, 1062), (32, 1100), (-200, 1215), (-500, 1230), (-1500, 1240)], 0.0, (106, 130, 78), 'planned')
zone('a_backs', [(-170, -450), (32, -450), (32, 1062), (-170, 1062)], 0.0, (160, 136, 112), 'planned')
zone('a_south', [(-1500, 1240), (-500, 1230), (-200, 1215), (32, 1100), (656, 1100), (656, 1500), (-1500, 1500)], -1.5, (98, 122, 74), 'planned')
zone('a_court', [(-350, 560), (-170, 560), (-170, 1062), (-350, 1062)], 0.0, (160, 154, 146), 'planned')
# built
zone('square', [(0, -20), (2000, -20), (2000, 1062), (0, 1062)], 0.0, (150, 146, 140), 'built')
zone('main_street', [(656, 1040), (1344, 1040), (1344, 1860), (656, 1860)], ('lin', MAIN_SLOPE), (150, 146, 140), 'built')
zone('b_street', [(2000, 760), (2320, 760), (2320, 910), (2000, 910)], 0.0, (150, 146, 140), 'proposed')
zone('terrace_e', [(1200, -900), (1600, -900), (1600, -170), (1200, -170)], ('lin', CLIMB_E), (110, 136, 82), 'built')
zone('church_platform', [(656, -640), (1250, -640), (1250, -186), (656, -186)], 2.5, (196, 180, 150), 'built')
zone('grotto', [(496, -620), (760, -620), (760, -186), (496, -186)], 2.5, (150, 140, 120), 'built')
zone('atrio', [(656, -200), (1344, -200), (1344, -2), (656, -2)], 2.0, (205, 186, 150), 'built')
zone('mirador', [(1400, -700), (1580, -700), (1580, -580), (1400, -580)], 7.5, (205, 196, 180), 'built')
# river: bed and banks
def river_poly(y_top, y_bot, amp=40, x0=-1500, x1=3500, step=100):
    top, bot = [], []
    for x in range(x0, x1 + 1, step):
        k = 0 if 600 < x < 1400 else amp * math.sin((x - 1400) / 520.0)
        top.append((x, y_top + k)); bot.append((x, y_bot + k * 0.8))
    return top + bot[::-1]
zone('bank', river_poly(1850, 2060), -3.2, (120, 116, 92), 'built')
zone('riverbed', river_poly(1885, 2010), -5.0, (90, 96, 90), 'built')
WATER = dict(poly=river_poly(1880, 2015), h=RIVER_W)

# ------------------------------------------------------------------ lanes and streets carved into the ground
# pts: (x, y, h or None = follow the ground). stairs: segment indices that are flights of steps.
LANES = [
    # loop A (hillside thread v2)
    dict(name='a_main', w=2.8, mat='dirt', stone={0, 1, 2, 10, 11, 12, 13}, stairs={1, 9},
         pts=[(40, 700, 0), (-320, 702, 0), (-450, 688, 3), (-540, 670, 3), (-700, 700, 3), (-950, 790, 3), (-1090, 950, 1.5), (-980, 1110, 0), (-720, 1170, 0), (-480, 1200, 0), (-260, 1240, -1.5), (-60, 1260, -1.5), (180, 1240, -1.5), (430, 1195, -1.5), (700, 1170, -1.5)]),
    dict(name='a_callejon', w=1.5, mat='stone', stairs={1, 2},
         pts=[(30, 408, 0), (-190, 402, 0), (-300, 310, 4.5), (-270, 160, 6), (-190, 20, 6)]),
    dict(name='a_gardens', w=1.3, mat='dirt', pts=[(-280, 230, 6), (-500, 200, 6), (-760, 230, 6), (-1000, 180, 6)]),
    # square stair up to the atrio
    dict(name='atrio_stair', w=7.6, mat='stair', stairs={0}, pts=[(980, 150, 0), (980, -10, 2.0)]),
    # terrace v5 east switchback to the mirador (from the v5 grey-box)
    dict(name='terrace_climb', w=2.4, mat='stone', stairs={0, 2},
         pts=[(1316, -196, 2.0), (1556, -376, 3.5), (1216, -476, 5.0), (1476, -620, 7.5)]),
    # loop B (proposed): square east street, up into the coffee, hairpin, down to main street
    dict(name='b_main', w=2.8, mat='dirt', stone={0, 1, 9, 10}, stairs={6},
         pts=[(2000, 835, 0), (2320, 835, 0), (2560, 760, None), (2820, 650, None), (3080, 580, None), (3220, 680, None),
              (3150, 900, None), (2850, 1010, None), (2500, 1120, None), (2150, 1200, None), (1700, 1215, None), (1344, 1100, None)]),
    dict(name='b_lookout', w=1.6, mat='dirt', pts=[(2820, 650, None), (2760, 420, None), (2700, 200, None)]),
    # riverside walks (proposed): continue main street's bottom cross street along the river
    dict(name='river_walk_w', w=2.4, mat='dirt', pts=[(656, 1770, None), (300, 1780, None), (-200, 1760, None), (-700, 1770, None), (-1300, 1760, None)]),
    dict(name='river_walk_e', w=2.4, mat='dirt', pts=[(1344, 1770, None), (1800, 1780, None), (2400, 1760, None), (3300, 1770, None)]),
    # arrival road out
    dict(name='road_out', w=4.0, mat='dirt', pts=[(1000, 2840, PLAIN), (1000, 3150, PLAIN)]),
]

# ------------------------------------------------------------------ buildings
# (x0, x1, ybase, h, storeys, depth_m, roof) ybase = screen y of the front wall base. roof: gable / flat / hip
HOUSE_COLS = [(230, 214, 190), (214, 150, 120), (120, 170, 160), (226, 196, 120), (200, 120, 140), (150, 160, 200),
              (236, 236, 228), (200, 170, 130), (170, 110, 150), (226, 170, 110), (160, 200, 150), (210, 140, 120)]
B = []
def bld(area, x0, x1, ybase, h, st, dep=9, roof='gable', tag=''):
    B.append(dict(area=area, x0=x0, x1=x1, ybase=ybase, h=h, st=st, dep=dep, roof=roof, tag=tag))

# square (built), traced from the painted screens
for (x0, x1, st, rf) in [(0, 180, 2, 'flat'), (180, 400, 1, 'gable'), (400, 560, 2, 'flat'), (560, 720, 2, 'gable'), (720, 880, 1, 'flat'),
                         (1080, 1290, 2, 'gable'), (1290, 1560, 2, 'gable'), (1560, 1750, 2, 'flat'), (1750, 2000, 2, 'gable')]:
    bld('square', x0, x1, 215, 0, st, 9, rf)
bld('square', 0, 245, 385, 0, 1, 7); bld('square', 0, 245, 655, 0, 2, 12); bld('square', 0, 245, 890, 0, 2, 9)
bld('square', 1540, 1830, 460, 0, 1, 9, 'gable', 'portal cafe'); bld('square', 1830, 2000, 590, 0, 2, 11); bld('square', 1830, 2000, 750, 0, 1, 7)
for (x0, x1, st) in [(0, 125, 1), (125, 240, 1), (240, 400, 2), (400, 650, 1), (650, 900, 2),
                     (1110, 1340, 1), (1340, 1500, 2), (1500, 1650, 1), (1650, 1800, 2), (1800, 2000, 1)]:
    bld('square', x0, x1, 1062, 0, st, 8)
# main street (built)
def ms_h(y): return MAIN_SLOPE[0] + MAIN_SLOPE[1] * y
for (x0, x1, yb, st, dep) in [(656, 770, 1255, 2, 8), (770, 850, 1270, 1, 7), (850, 925, 1270, 1, 7), (656, 752, 1505, 1, 8), (762, 930, 1505, 1, 10),
                              (1093, 1215, 1270, 1, 9), (1215, 1344, 1260, 1, 9), (1110, 1205, 1505, 2, 9), (1205, 1344, 1505, 1, 9),
                              (1090, 1215, 1705, 1, 9), (1218, 1344, 1705, 1, 9)]:
    bld('main_street', x0, x1, yb, ms_h(yb), st, dep)
# arrival (built)
for (x0, x1, yb, st, dep, rf) in [(690, 860, 2270, 1, 8, 'gable'), (1100, 1245, 2280, 1, 8, 'flat'), (1360, 1460, 2290, 1, 7, 'flat'),
                                  (1620, 1890, 2310, 1, 9, 'gable'), (1845, 1950, 2745, 1, 6, 'gable')]:
    bld('arrival', x0, x1, yb, PLAIN, st, dep, rf)
# terrace back rows (behind the square's top row, from the v5 grey-box)
bld('church_hill', 496, 656, -16, 0, 2, 9, 'gable'); bld('church_hill', 1344, 1600, -16, 0, 2, 9, 'gable')
# loop A (hillside thread v2): (x0, x1, base, storeys, depth); ground height looked up
LOOP_A_HOUSES = [(-160, 20, 382, 2, 6), (-170, -20, 664, 2, 6), (-340, -180, 664, 1, 6), (-160, 20, 1010, 2, 6), (-760, -610, 640, 1, 7),
                 (-960, -800, 690, 2, 7), (-1300, -1150, 760, 1, 7), (-1300, -1170, 1062, 1, 6), (-860, -680, 1080, 1, 8),
                 (-580, -410, 1090, 1, 7), (-370, -200, 1128, 1, 7), (-1280, -1110, 1420, 1, 7), (-960, -790, 1430, 1, 7),
                 (-640, -470, 1430, 1, 7), (-250, -90, 1440, 1, 7), (130, 310, 1440, 1, 6), (370, 600, 1440, 1, 6)]
for (x0, x1, yb, st, dep) in LOOP_A_HOUSES:
    bld('loop_a', x0, x1, yb, None, st, dep, 'gable', 'home' if x0 == -860 else ('neighbour' if x0 == -580 else ''))
# loop B (proposed): farmhouses in the coffee, beneficio (coffee mill) by the drying patio, plank house, lower street
for (x0, x1, yb, st, dep, rf, tag) in [(2230, 2390, 745, 1, 8, 'gable', ''), (2900, 3060, 545, 1, 8, 'gable', ''),
                                       (3120, 3260, 820, 1, 7, 'gable', ''), (2720, 2920, 960, 1, 10, 'gable', 'beneficio'),
                                       (1400, 1560, 1420, 1, 7, 'flat', ''), (1600, 1760, 1430, 2, 7, 'gable', ''),
                                       (1800, 1950, 1420, 1, 7, 'flat', ''), (2150, 2300, 1440, 1, 7, 'gable', ''),
                                       (2600, 2780, 1420, 1, 7, 'gable', 'plank house'), (2000, 2120, 1150, 1, 7, 'gable', '')]:
    bld('loop_b', x0, x1, yb, None, st, dep, rf, tag)
# riverside (proposed): a few houses and sheds
for (x0, x1, yb, st, dep) in [(-1100, -960, 1700, 1, 6), (-420, -300, 1690, 1, 6), (1700, 1840, 1700, 1, 6), (2700, 2840, 1690, 1, 6)]:
    bld('river', x0, x1, yb, None, st, dep, 'gable')

# ------------------------------------------------------------------ open lots (room kept for story and curriculum places)
OPEN_LOTS = [
    dict(id='OL1', area='loop_b', poly=[(2380, 880), (2700, 880), (2700, 1010), (2380, 1010)], note='drying patio, open ground'),
    dict(id='OL2', area='loop_b', poly=[(2560, 120), (2860, 120), (2860, 300), (2560, 300)], note='forest lookout plateau'),
    dict(id='OL3', area='river_w', poly=[(-860, 1560), (-520, 1560), (-520, 1720), (-860, 1720)], note='riverside lot west'),
    dict(id='OL4', area='river_e', poly=[(2000, 1540), (2400, 1540), (2400, 1720), (2000, 1720)], note='riverside lot east'),
    dict(id='OL5', area='main_street', poly=[(660, 1600), (940, 1600), (940, 1700), (660, 1700)], note='green lot (exists, painted)'),
    dict(id='OL6', area='climbing_lane', poly=None, note='end of upper side lane'),
]

# ------------------------------------------------------------------ edges: ways out of the village (arrows only)
BEYOND = [
    dict(id='road_out', at=(1000, 2990), dir=(0, 1), h=PLAIN, label='road out (bus)'),
    dict(id='river_up', at=(-1380, 1945), dir=(-1, 0), h=RIVER_W, label='river upstream'),
    dict(id='river_down', at=(3380, 1945), dir=(1, 0), h=RIVER_W, label='river downstream'),
    dict(id='hill_top', at=None, dir=(0.3, -1), h=None, label='up the hill (later)'),     # set from the lane top
    dict(id='forest', at=(3380, 300), dir=(1, 0), h=None, label='forest (later)'),
    dict(id='fields_w', at=(-1380, 2500), dir=(-1, 0), h=PLAIN, label='fields'),
]

# ------------------------------------------------------------------ climbing lane (church thread decisions, Matt)
CLIMB = dict(head=15.0, w=3.6, tread=0.45, riser=0.17, flights=9, steps=8, land=1.6, side_after=(2, 5), side_len=24.0,
             foot=(526, -446), foot_h=2.5)

# ------------------------------------------------------------------ findings: what has to change (numbered pins)
# at = screen point (x, y); h = ground there (None = look up). Text is short; the legend repeats it.
FINDINGS = [
    (1, (656, 1340), None, 'Main street: side street at y1340 opens west into nothing'),
    (2, (1344, 1340), None, 'Main street: side street at y1340 opens east into nothing'),
    (3, (656, 1575), None, 'Main street: side street at y1575 opens west'),
    (4, (1344, 1575), None, 'Main street: side street at y1575 opens east'),
    (5, (656, 1765), None, 'Main street: river street at y1765 opens west (becomes the west river walk)'),
    (6, (1344, 1765), None, 'Main street: river street at y1765 opens east (becomes the east river walk)'),
    (7, (500, 1940), RIVER_W, 'River stops at the main street screen edges; it must run the full width'),
    (8, (2000, 835), 0.0, 'Square: the east way out is the street at y770-900, not through the portal (loop B starts here)'),
    (9, (0, 225), 0.0, 'Square: top sidewalk reaches the west edge at y200-250 with nothing behind it'),
    (10, (656, 1110), None, 'Loop A street behind the square is at -1.5 m; main street top is at 0: needs 1.5 m of steps in loop A'),
    (11, (980, 20), 0.0, 'Square is kept as built: the terrace v5 front must meet the square\'s existing gate and stair (x880-1080), not a wider one'),
    (12, (1150, 1650), None, 'Grocery interior has no door yet (EP-03 names a main street front)'),
    (13, (-60, -700), None, 'Idea: climbing lane side lane 1 (+6.6 m) can reach loop A back gardens (+6 m) by a level path of about 30 m'),
]
