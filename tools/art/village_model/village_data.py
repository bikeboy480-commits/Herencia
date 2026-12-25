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

MAIN_SLOPE = lin(1056, 0.0, 1850, -5.0)       # main street falls 5 m from the square to the river (Matt 2026-12-17 20:46Z, draft 2)
HILL = lin(-450, 6.0, -2600, 23.0)            # the hill above the village
COFFEE = lin(1062, 0.0, -450, 6.0)            # coffee edge slope, east of the square
CLIMB_E = lin(-180, 2.0, -700, 8.0)           # terrace east switchback hillside
RIVER_W = -7.0                                # water surface (2 m below the bridge deck)
PLAIN = -5.0                                  # river plain, arrival (= main street at the bridge)

# ------------------------------------------------------------------ areas (outline rects, screen px)
AREAS = [
    dict(id='church_hill', name='Church terrace v5', status='built', rect=(496, -896, 1600, 32), label_at=(1050, -860)),
    dict(id='climbing_lane', name='Climbing lane', status='planned', rect=None),   # rect set from the lane geometry
    dict(id='square', name='Square', status='built', rect=(0, 0, 2000, 1088), label_at=(1000, 860)),
    dict(id='main_street', name='Main street + bridge', status='built', rect=(656, 1056, 1344, 2144), label_at=(1000, 1450)),
    dict(id='arrival', name='Arrival', status='built', rect=(656, 2112, 2000, 2848), label_at=(1300, 2580)),
    dict(id='loop_a', name='Hillside homes (loop A)', status='planned', rect=(-1312, 0, 0, 1440), extra=[], label_at=(-650, 40)),
    dict(id='loop_b', name='Coffee edge (loop B)', status='proposed', rect=(2000, 0, 3312, 1440), extra=[], label_at=(2650, 40)),
    dict(id='west_block', name='West block (draft 2)', status='proposed', rect=(-240, 1062, 656, 1880), label_at=(200, 1265)),
    dict(id='east_block', name='East block (draft 2)', status='proposed', rect=(1344, 1062, 2000, 1880), label_at=(1680, 1265)),
    dict(id='river_w', name='Riverside west', status='proposed', rect=(-1312, 1440, -240, 2144), label_at=(-700, 1520)),
    dict(id='river_e', name='Riverside east', status='proposed', rect=(2000, 1440, 3312, 2112), label_at=(2900, 1520)),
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
zone('b_low', [(1344, 1040), (3500, 1040), (3500, 1460), (1344, 1460)], ('lin', MAIN_SLOPE), (112, 138, 80))
# loop A (hillside thread v3, content cba857e: raised 1.5 m so every join meets the square at 0; north clipped to the hill)
zone('a_gardens', [(-1500, -450), (-170, -450), (-170, 302), (-1500, 330)], 7.5, (120, 150, 84), 'planned')
zone('a_upper', [(-1500, 330), (-170, 302), (-170, 745), (-700, 770), (-880, 830), (-1000, 930), (-1120, 1060), (-1500, 1090)], 4.5, (118, 142, 82), 'planned')
zone('a_home', [(-1000, 930), (-880, 830), (-700, 770), (-170, 745), (-170, 1062), (-100, 1140), (-600, 1125), (-900, 1110), (-1000, 1070)], 3.0, (112, 136, 80), 'planned')
zone('a_lower', [(-1500, 1090), (-1120, 1060), (-1000, 1070), (-900, 1110), (-600, 1125), (-100, 1140), (-170, 1150), (-200, 1215), (-500, 1230), (-1500, 1240)], 1.5, (106, 130, 78), 'planned')
zone('a_backs', [(-170, 122), (32, 122), (32, 1062), (-170, 1062)], 0.0, (160, 136, 112), 'planned')
# north of the square's NW corner the ground climbs to meet the hill (was a 0 m strip running up the hill: a canyon)
zone('a_nw_slope', [(-170, -476), (32, -476), (32, 122), (-170, 122)], ('lin', lin(122, 0.0, -476, 6.5)), (104, 134, 78), 'planned')
# draft 2 (Matt 21:44Z): small market on a levelled terrace behind the square's NW row, at the climbing lane's foot (+2.5)
zone('mercado', [(40, -330), (440, -335), (450, -90), (40, -80)], 2.5, (176, 164, 146), 'proposed')
zone('a_south', [(-1500, 1240), (-500, 1230), (-200, 1215), (-200, 1310), (656, 1310), (656, 1500), (-1500, 1500)], ('lin', MAIN_SLOPE), (98, 122, 74), 'planned')
zone('a_south_street', [(-200, 1215), (-170, 1062), (760, 1062), (760, 1310), (-200, 1310)], ('lin', MAIN_SLOPE), (124, 136, 92), 'planned')
zone('a_court', [(-350, 560), (-170, 560), (-170, 1062), (-350, 1062)], 0.0, (160, 154, 146), 'planned')
# built
zone('square', [(0, -20), (2000, -20), (2000, 1062), (0, 1062)], 0.0, (150, 146, 140), 'built')
zone('main_street', [(656, 1040), (1344, 1040), (1344, 1860), (656, 1860)], ('lin', MAIN_SLOPE), (150, 146, 140), 'built')
zone('b_street', [(2000, 760), (2320, 760), (2320, 910), (2000, 910)], 0.0, (150, 146, 140), 'proposed')
# edge places (Matt 2026-12-17 23:18Z, "we need them all"): basketball court levelled beside the small school
zone('cancha', [(2070, 1510), (2600, 1510), (2600, 1690), (2070, 1690)], -3.4, (178, 124, 92), 'proposed')
zone('terrace_e', [(1200, -900), (1600, -900), (1600, -170), (1200, -170)], ('lin', CLIMB_E), (110, 136, 82), 'built')
zone('church_platform', [(656, -640), (1250, -640), (1250, -186), (656, -186)], 2.5, (196, 180, 150), 'built')
zone('grotto', [(400, -620), (760, -620), (760, -186), (400, -186)], 2.5, (150, 140, 120), 'built')
zone('atrio', [(656, -200), (1344, -200), (1344, -2), (656, -2)], 2.0, (205, 186, 150), 'built')
zone('mirador', [(1400, -700), (1580, -700), (1580, -580), (1400, -580)], 7.5, (205, 196, 180), 'built')
# river: bed and banks
def river_poly(y_top, y_bot, amp=40, x0=-1500, x1=3500, step=100):
    top, bot = [], []
    for x in range(x0, x1 + 1, step):
        k = 0 if 600 < x < 1400 else amp * math.sin((x - 1400) / 520.0)
        top.append((x, y_top + k)); bot.append((x, y_bot + k * 0.8))
    return top + bot[::-1]
zone('bank', river_poly(1850, 2060), -6.2, (120, 116, 92), 'built')
zone('riverbed', river_poly(1885, 2010), -8.0, (90, 96, 90), 'built')
WATER = dict(poly=river_poly(1880, 2015), h=RIVER_W)

# ------------------------------------------------------------------ fade, not stop (Matt 2026-12-17)
# Streets leave the centre and peter out: paving, crumbling pavement, gravel, dirt, trail. Lanes narrow,
# houses thin out and get plainer. Distance is measured in plan metres from the centre zones.
FADE = dict(
    centre={'square', 'main_street', 'atrio', 'church_platform'},
    stops=[(0, (122, 120, 122)), (6, (128, 124, 122)), (18, (156, 146, 130)), (32, (204, 194, 172)),
           (50, (182, 140, 92)), (75, (156, 128, 84)), (105, (128, 132, 80))],   # cobble > crumbling > gravel > dirt > trail > grass
    patchy_m=30,          # noise in metres, so each change comes in patches instead of a line
    narrow_m=110, min_w=0.35,
    gap_per_m=0.5, last_house_m=100,
    as_built={'square', 'main_street', 'arrival', 'church_hill'},
    raw_cols=[(196, 170, 140), (182, 160, 132), (170, 166, 158), (206, 186, 156)],   # adobe, raw block, lime-washed
)

# ------------------------------------------------------------------ lanes and streets carved into the ground
# pts: (x, y, h or None = follow the ground). stairs: segment indices that are flights of steps.
LANES = [
    # atrio west corner to the climbing lane foot
    dict(name='lane_foot_walk', w=3.0, mat='stone', fixed=True, pts=[(690, -195, 2.5), (560, -225, 2.5), (455, -270, 2.5)]),
    # walk from the atrio up the church's west side to the grotto
    dict(name='grotto_walk', w=2.2, mat='stone', fixed=True, pts=[(715, -190, 2.5), (707, -340, 2.5), (692, -490, 2.5)]),
    # small market (Matt 21:44Z): walk in from the lane foot, steps out west onto loop A's NW slope
    dict(name='mercado_walk', w=3.0, mat='stone', fixed=True, pts=[(455, -270, 2.5), (250, -200, 2.5), (45, -205, 2.5)]),
    dict(name='mercado_steps', w=1.8, mat='stone', stairs={0}, pts=[(45, -205, 2.5), (-60, -235, None), (-120, -300, None)]),
    # riverside west (Matt: too empty): two callejones run from side street 1 down to the river walk, houses along them
    dict(name='rw_callejon_1', w=2.6, carry_m=0, mat='lane', houses=True, pts=[(-470, 1350, None), (-490, 1500, None), (-520, 1640, None), (-500, 1765, None)]),
    dict(name='rw_callejon_2', w=2.4, carry_m=0, mat='lane', houses=True, pts=[(-950, 1350, None), (-990, 1520, None), (-1060, 1650, None), (-1040, 1765, None)]),
    # loop A (hillside thread v3)
    dict(name='a_main', w=2.8, mat='dirt', stone={0, 1, 2, 10, 11, 12, 13, 14, 15}, stairs={1, 9},
         pts=[(40, 700, 0), (-230, 702, 0), (-470, 688, 4.5), (-560, 670, 4.5), (-700, 700, 4.5), (-950, 790, 4.5), (-1090, 950, 3), (-980, 1110, 1.5), (-720, 1170, 1.5), (-480, 1200, 1.5), (-260, 1240, None), (-120, 1290, None)]),
    # draft 2, west block: the square's south row FACES SOUTH onto its sidewalk (y1062-1088) and the cobbled top band
    # (y1088-1145, which runs behind the painted orange house's facade at x656-770). That band carries on west as a
    # proper street, in front of the square row and behind W1's yards, to the plazuela. Then a stepped passage beside
    # the orange house links it down to side street 1. (Was: loop A's lane ran into the orange house at x700.)
    dict(name='w_front_street', w=4.0, carry_m=14, mat='lane',
         pts=[(656, 1116, None), (400, 1118, None), (150, 1130, None), (-40, 1190, None), (-120, 1290, None)]),
    dict(name='w_passage', w=1.5, mat='stone', stairs={0}, pts=[(632, 1150, None), (632, 1345, None)]),
    dict(name='a_callejon', w=1.5, mat='stone', stairs={1, 2},
         pts=[(30, 408, 0), (-190, 402, 0), (-300, 310, 6), (-270, 160, 7.5), (-190, 20, 7.5)]),
    dict(name='a_gardens', w=1.3, mat='dirt', pts=[(-280, 230, 7.5), (-500, 200, 7.5), (-760, 230, 7.5), (-1000, 180, 7.5)]),
    # square stair up to the atrio
    dict(name='atrio_stair', w=7.6, mat='stair', fixed=True, stairs={0}, pts=[(980, 150, 0), (980, -10, 2.0)]),
    # terrace v5 east switchback to the mirador (from the v5 grey-box)
    dict(name='terrace_climb', w=2.4, mat='stone', fixed=True, stairs={0, 2},
         pts=[(1316, -196, 2.0), (1556, -376, 3.5), (1216, -476, 5.0), (1476, -620, 7.5)]),
    # loop B (proposed): square east street, up into the coffee, hairpin, down to main street
    dict(name='b_main', w=3.6, carry_m=10, mat='dirt', stone={0, 1, 9, 10}, stairs={6},
         pts=[(2000, 835, 0), (2320, 835, 0), (2560, 760, None), (2820, 650, None), (3080, 580, None), (3220, 680, None),
              (3150, 900, None), (2850, 1010, None), (2500, 1120, None), (2150, 1165, None), (1750, 1125, None), (1344, 1116, None)]),   # draft 2: lower street = the painted top band (y1088-1145), so the east block fits below it
    dict(name='b_lookout', w=1.6, mat='dirt', pts=[(2820, 650, None), (2760, 420, None), (2700, 200, None)]),
    # path on up from the lookout to the cemetery (uphill, out of town, away from the river)
    dict(name='panteon_path', w=2.0, mat='dirt', pts=[(2700, 200, None), (2560, 40, None), (2420, -120, None), (2300, -190, None)]),
    # riverside walks (proposed): continue main street's bottom cross street along the river
    # link from the climbing lane's lower side lane down to the loop A back gardens (Matt chose it 2026-12-17)
    dict(name='garden_link', w=1.8, mat='lane', pts=[(-53, -649, 6.6), (-120, -500, 6.9), (-200, -330, 7.2), (-240, -160, 7.5), (-190, 20, 7.5)]),
    # main street side streets carry on and peter out. carry_m: the painted street (width, kerbs, cobbles)
    # continues unchanged this far past the painted edge before it starts to decay (Matt: no abrupt cut-off) (no repaint: the painted mouths stay as they are)
    dict(name='side_1340_w', w=5.0, carry_m=14, mat='lane', houses=True, pts=[(656, 1345, None), (420, 1350, None), (100, 1340, None), (-300, 1350, None), (-800, 1345, None), (-1350, 1360, None)]),
    dict(name='side_1340_e', w=5.0, carry_m=14, mat='lane', houses=True, pts=[(1344, 1345, None), (1650, 1340, None), (2100, 1350, None), (2600, 1335, None), (3150, 1350, None), (3450, 1340, None)]),
    dict(name='side_1575_w', w=4.0, carry_m=14, mat='lane', houses=True, pts=[(656, 1578, None), (450, 1590, None), (200, 1640, None), (-50, 1720, None), (-200, 1770, None)]),
    dict(name='side_1575_e', w=4.0, carry_m=14, mat='lane', houses=True, pts=[(1344, 1578, None), (1560, 1590, None), (1800, 1650, None), (2000, 1730, None), (2150, 1772, None)]),
    dict(name='river_walk_w', w=4.0, carry_m=10, mat='dirt', houses=True, north_only=True, pts=[(656, 1770, None), (300, 1780, None), (-200, 1760, None), (-700, 1770, None), (-1300, 1760, None)]),
    dict(name='river_walk_e', w=4.0, carry_m=10, mat='dirt', houses=False, open_view=True, pts=[(1344, 1770, None), (1800, 1780, None), (2400, 1760, None), (3300, 1770, None)]),
    # arrival road out
    dict(name='road_out', w=4.0, mat='dirt', fixed=True, pts=[(1000, 2840, PLAIN), (1000, 3150, PLAIN)]),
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
# loop A (hillside thread v3): (x0, x1, base, storeys, depth); ground height looked up
LOOP_A_HOUSES = [(-160, 20, 200, 1, 6), (-160, 20, 385, 1, 6), (-170, -20, 655, 2, 6), (-340, -180, 650, 1, 6), (-160, 20, 890, 1.3, 6), (-760, -610, 640, 1, 7),
                 (-960, -800, 690, 2, 7), (-1300, -1150, 760, 1, 7), (-1300, -1170, 1062, 1, 6), (-860, -680, 1080, 1, 8),
                 (-580, -410, 1090, 1, 7), (-370, -200, 1128, 1, 7), (-1280, -1110, 1420, 1, 7), (-960, -790, 1430, 1, 7),
                 (-640, -470, 1430, 1, 7)]   # (-250..-90, 1440) removed: that spot is the OL7 plazuela
for (x0, x1, yb, st, dep) in LOOP_A_HOUSES:
    bld('loop_a', x0, x1, yb, None, st, dep, 'gable', 'home' if x0 == -860 else ('neighbour' if x0 == -580 else ''))
# ---- draft 2 detail: WEST BLOCK (between the square's south row, main street's west row and the river; Matt 20:46Z)
# First ring, so wall to wall (fade rule: the gaps only start past the plazuela). Fronts face the camera (south)
# like the painted main street: row W1 fronts side street 1, row W2 fronts side street 2; W2's backs are yard
# walls along street 1 with trees over them. Bases staggered, mixed widths and storeys.
WEST_BLOCK = [
    # row W1 on side street 1 (painted orange house base y1295 sets the line)
    (480, 610, 1300, 2, 7, 'flat'), (380, 480, 1296, 2, 7, 'gable'), (250, 380, 1304, 1, 7, 'gable'), (150, 250, 1299, 2, 7, 'flat'),
    (30, 150, 1306, 1, 7, 'gable'), (-70, 30, 1312, 1, 6, 'gable'),
    # row W2 on side street 2 (painted garage base y1545 sets the line; follows the street's curve). One storey, so
    # their roofs stay below street 1 at this camera (the painted main street row does the same)
    (540, 656, 1550, 1, 8, 'flat'), (430, 540, 1556, 1, 8, 'gable'), (300, 430, 1576, 1.4, 8, 'gable'), (190, 300, 1600, 1, 7, 'gable'),
    (90, 190, 1628, 1, 7, 'flat'),
    # row W3 on the river walk (north side only; the river side stays open)
    (520, 656, 1748, 1, 7, 'gable'), (400, 520, 1752, 1, 7, 'flat'), (260, 340, 1756, 1, 6, 'gable'), (-60, 60, 1745, 1, 6, 'gable'),
]
for (x0, x1, yb, st, dep, rf) in WEST_BLOCK:
    bld('west_block', x0, x1, yb, None, st, dep, rf)
# ---- draft 2: EAST BLOCK (between the square's SE corner, main street's east row and the river; pin 6)
# Same recipe as the west block, its own rhythm: no plazuela; instead the loop B lower street (painted top band) runs
# along its top, a big tree where side street 1 starts to fade, and the river side stays open (riverbank rhythm).
EAST_BLOCK = [
    # row E1 on side street 1 east (painted east row base y1305)
    (1344, 1470, 1302, 2, 7, 'flat'), (1470, 1580, 1308, 1, 7, 'gable'), (1580, 1720, 1298, 2, 7, 'gable'),
    (1720, 1830, 1309, 1, 7, 'flat'), (1830, 1960, 1314, 1, 6, 'gable'),
    # row E2 on side street 2 east (painted base y1545, follows the street's bend)
    (1344, 1480, 1550, 1, 8, 'flat'), (1480, 1600, 1558, 1, 8, 'gable'), (1600, 1720, 1578, 1.4, 8, 'gable'),
    (1720, 1830, 1606, 1, 7, 'gable'), (1830, 1930, 1636, 1, 7, 'flat'),
    # one house on the river walk next to main street, then the east bank stays open
    (1344, 1470, 1748, 1, 7, 'gable'),
]
for (x0, x1, yb, st, dep, rf) in EAST_BLOCK:
    bld('east_block', x0, x1, yb, None, st, dep, rf)
# yard walls (x, y polylines, follow the ground, 1.8 m): W2's back yards along street 1, and the square row's back patios
YARD_WALLS = [
    [(656, 1385), (520, 1388), (380, 1392), (240, 1398), (110, 1405)],            # south side of street 1
    [(540, 1385), (540, 1450)], [(300, 1392), (300, 1470)], [(190, 1400), (190, 1500)],   # between W2 yards
    [(600, 1175), (300, 1172), (60, 1180)],                                        # W1's back yard walls on the front street
    [(1344, 1385), (1500, 1388), (1700, 1395), (1880, 1405)],                      # east: south side of street 1
    [(1480, 1388), (1480, 1460)], [(1720, 1395), (1720, 1500)],
    [(1360, 1170), (1600, 1168), (1900, 1180)],                                    # east: E1's back yard walls on loop B lower street
    [(-300, 1800), (-200, 1802)], [(-700, 1798), (-600, 1800)], [(-1100, 1800), (-1020, 1802)],   # west river walk: retaining walls by the pinches
    [(340, 1760), (400, 1760)], [(60, 1745), (260, 1758)],                         # garden walls between W3 houses
]
# trees: a big one on the plazuela, fruit trees in the yards, river trees
# landmarks you can see from the square down each loop's mouth (ChatGPT review: find where each loop peels off):
# loop A, a big tree just inside the west lane, over the roofs; loop B, one at the end of the east street's view
DETAIL_TREES = [(-90, 640, 3.0), (2390, 745, 3.2), (1990, 1380, 2.8), (1560, 1450, 1.6), (1800, 1470, 1.5), (1420, 1660, 1.5), (1680, 1700, 1.7), (-150, 1350, 2.8), (470, 1440, 1.6), (360, 1450, 1.5), (240, 1480, 1.6), (130, 1500, 1.4), (590, 1660, 1.6),
                (180, 1700, 1.8), (360, 1690, 1.5), (-40, 1660, 1.7), (150, 1830, 2.0), (450, 1835, 1.8), (-250, 1835, 2.1)]
# ---- draft 2: RIVERBANKS GET DIFFERENT RHYTHMS (ChatGPT review 2026-12-17)
# West: houses back onto the river walk from the bank side and pinch it in three places (walk squeezes to ~2 m
# between walls), with short retaining walls. East: no houses on the walk, open grass bank and a few trees so the
# river stays in view; the walk is the place to look at the water.
RIVER_PINCH_W = [(-160, -60, 1848, 1, 4, 'gable'), (-560, -430, 1846, 1, 4, 'flat'), (-980, -880, 1850, 1, 4, 'gable')]
for (x0, x1, yb, st, dep, rf) in RIVER_PINCH_W:
    bld('river_w', x0, x1, yb, None, st, dep, rf, '')
# no trees or coffee rows on the painted square's east street as it carries on into loop B (screen rect)
NO_PLANT = [(1990, 740, 2360, 930), (2060, 1500, 2610, 1700)]   # square east street; school court
RIVER_E_TREES = [(1560, 1830, 2.4), (1900, 1840, 2.0), (2450, 1835, 2.6), (2950, 1830, 2.2)]
# ---- draft 2: the other empty joins get a use (pins 6-9). kind: orchard (tree grid), milpa (maize rows),
# coffee (hedge rows). rect = screen px. Everything skips lanes, houses and open lots.
FIELD_ROWS = [
    dict(pin=6, kind='orchard', rect=(2640, 1470, 3250, 1700), step=(70, 52)),   # walled orchards above the open east walk
    dict(pin=8, kind='coffee', rect=(1640, -440, 1990, -40), step=(7, 36)),      # NE: coffee comes down to the square's back
    dict(pin=0, kind='orchard', rect=(-1280, 1470, -560, 1570), step=(60, 46)),   # riverside west huertos
    dict(pin=9, kind='milpa', rect=(-1000, 2150, 640, 2700), step=(12, 26)),     # across the river, west of the arrival
]
YARD_WALLS_D2 = [
    [(2080, -210), (2290, -212)], [(2400, -214), (2420, -214)], [(2080, -430), (2420, -430)], [(2080, -430), (2080, -210)], [(2420, -430), (2420, -214)],   # cemetery wall
    [(40, -70), (450, -78)],                                                             # market terrace retaining wall
    [(2640, 1475), (3250, 1475)], [(2950, 1475), (2950, 1700)],                          # orchard walls
    [(2060, 1700), (2610, 1700)], [(2610, 1500), (2610, 1700)],                          # court fence/wall
]
# south bank, across from the village: two houses backing onto the river, fronts to the fields
for (x0, x1, yb) in [(300, 430, 2165), (-260, -140, 2160)]:
    bld('river_w', x0, x1, yb, None, 1, 6, 'gable', 'south bank')
# small market: a covered hall along the back, stalls along the edges, open aisle down the middle (tianguis rule)
bld('mercado', 120, 380, -300, 2.5, 1, 4, 'flat', 'small market')
MARKET_STALLS = [(70, -250), (70, -180), (415, -250), (415, -180), (110, -110), (180, -110), (300, -112), (370, -114)]   # (x, base y)
# riverside west, filled out: houses facing the river walk, a public wash house (lavadero) on the bank, huertos
for (x0, x1, yb, st, dep, rf, tag) in [(-460, -340, 1742, 1, 6, 'gable', ''), (-330, -250, 1748, 1, 6, 'flat', ''),
                                       (-1010, -890, 1744, 1, 6, 'gable', ''), (-1250, -1130, 1750, 1, 6, 'flat', ''),
                                       (-820, -720, 1842, 1, 3, 'flat', 'lavadero'),
                                       # along the two callejones, both sides, staggered (plainer: fade)
                                       (-470, -370, 1455, 1, 6, 'gable', ''), (-610, -525, 1470, 1, 6, 'flat', ''),
                                       (-460, -360, 1590, 1.4, 6, 'gable', ''), (-1110, -1015, 1460, 1, 6, 'gable', ''),
                                       (-955, -860, 1475, 1, 6, 'flat', ''), (-1170, -1085, 1600, 1, 5, 'gable', ''),
                                       (-1020, -930, 1630, 1, 6, 'gable', ''), (-300, -200, 1600, 1, 6, 'flat', '')]:
    bld('river_w', x0, x1, yb, None, st, dep, rf, tag)
# ---- EDGE PLACES (village research, Matt 23:18Z wants all seven). Tags show on the map.
EDGE_PLACES = [
    # (area, x0, x1, ybase, h or None, storeys, depth, roof, tag)
    ('loop_b', 2018, 2114, 1128, None, 1, 6, 'gable', 'molino (corn mill)'),     # one street off the square's SE corner
    ('church_hill', 1450, 1540, -640, 7.5, 1, 4, 'gable', 'calvario chapel'),     # on the round look-out (mirador)
    ('loop_a', -1040, -940, 935, None, 1.4, 7, 'gable', 'barrio chapel'),         # inside loop A's hairpin bend, facing the lane
    ('river_e', 2060, 2330, 1488, None, 1, 8, 'flat', 'small school'),           # faces its court
    ('loop_b', 2310, 2380, -205, None, 1, 4, 'gable', 'cemetery chapel'),
]
for (ar, x0, x1, yb, h, st, dep, rf, tag) in EDGE_PLACES:
    bld(ar, x0, x1, yb, h, st, dep, rf, tag)
CEMETERY = dict(rect=(2080, -430, 2420, -210), step=(22, 26))   # walled, rows of graves, uphill of loop B's lookout
COURT_HOOPS = [(2090, 1600), (2580, 1600)]
# lavaderos: the wash house on the riverside west bank (bld 'lavadero') covers this one
# loop B (proposed): farmhouses in the coffee, beneficio (coffee mill) by the drying patio, plank house, lower street
for (x0, x1, yb, st, dep, rf, tag) in [(2230, 2390, 745, 1, 8, 'gable', ''), (2900, 3060, 545, 1, 8, 'gable', ''),
                                       (3120, 3260, 820, 1, 7, 'gable', ''), (2720, 2920, 960, 1, 10, 'gable', 'beneficio'),
                                       (2600, 2780, 1420, 1, 7, 'gable', 'plank house'), (2010, 2120, 1122, 1, 7, 'gable', '')]:
    bld('loop_b', x0, x1, yb, None, st, dep, rf, tag)
# riverside (proposed): a few houses and sheds
# riverside houses come from the fading streets (village_blender.py)

# ------------------------------------------------------------------ open lots (room kept for story and curriculum places)
OPEN_LOTS = [
    dict(id='OL1', area='loop_b', poly=[(2380, 880), (2700, 880), (2700, 1010), (2380, 1010)], note='beneficio drying patio (coffee processing yard, Matt 23:18Z)'),
    dict(id='OL2', area='loop_b', poly=[(2560, 120), (2860, 120), (2860, 300), (2560, 300)], note='forest lookout plateau'),
    dict(id='OL3', area='river_w', poly=[(-860, 1560), (-520, 1560), (-520, 1720), (-860, 1720)], note='riverside lot west'),
    dict(id='OL4', area='river_e', poly=[(2660, 1540), (2940, 1540), (2940, 1720), (2660, 1720)], note='riverside lot east: proposed home for W07 / EP-14 (moved east of the school court)'),
    dict(id='OL5', area='main_street', poly=[(660, 1600), (940, 1600), (940, 1700), (660, 1700)], note='green lot (exists, painted)'),
    dict(id='OL6', area='climbing_lane', poly=None, note='end of upper side lane'),
    dict(id='OL7', area='west_block', poly=[(-240, 1300), (-90, 1300), (-90, 1420), (-240, 1420)], note='plazuela where loop A, the back lane and side street 1 meet: big tree, public tap; room for one story place on its corner'),
    dict(id='OL8', area='west_block', poly=[(60, 1650), (300, 1650), (300, 1735), (60, 1735)], note='walled huerto (fruit trees) between street 2 and the river walk'),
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
             foot=(450, -276), foot_h=2.5)   # Matt's pin 20:27Z

# ------------------------------------------------------------------ grotto (Matt 2026-12-17 20:17Z): between the climbing lane and the church,
# where the terrace's west stairs are now; Matt pinned it (20:21Z) in the slot between the lane's east wall and the
# church's west side, behind the tower. Screen px of the recess opening, ground at church level.
GROTTO = dict(x0=617, x1=742, yfront=-500, h=2.5)   # west side = the lane's east wall (Matt 20:27Z)

# ------------------------------------------------------------------ place reservations (ChatGPT massing brief, 2026-12-17; IDs only)
# (ids, screen x, screen y, status) status: required / likely / maybe
RESERVE = [
    ('W01 W01a EP-10', 1510, 2250, 'required'), ('X01', 1420, 2335, 'likely'), ('EP-06', 1760, 2335, 'likely'), ('EP-17', 1170, 2300, 'likely'),
    ('VM-01', 1000, 2700, 'required'), ('W06', 1000, 1950, 'required'), ('W03', 1000, 1300, 'required'), ('W03a', 1000, 1100, 'required'),
    ('EP-03', 1140, 1745, 'required'), ('EP-04', 1238, 1301, 'required'), ('EP-08', 691, 1546, 'required'), ('EP-09', 845, 1546, 'required'),
    ('EP-07', 710, 1250, 'maybe'), ('EP-12 EP-18', 1275, 1505, 'likely'),
    ('W02', 1000, 800, 'required'), ('W02a EP-15', 620, 230, 'required'), ('EP-11', 450, 330, 'likely'), ('EP-05', 1680, 470, 'required'),
    ('test_store', 1296, 232, 'likely'), ('VM-02', 1000, -90, 'required'), ('EP-02', 980, -260, 'required'), ('EP-20', 820, -520, 'required'),
    ('VM-03 grotto', 679, -470, 'likely'), ('VM-04', 1450, -420, 'likely'), ('VM-05', 1490, -700, 'likely'),
    ('W04a EP-01', -770, 1060, 'required'), ('W04b', -770, 1150, 'required'), ('EP-13', -495, 1070, 'maybe'),
    ('W05 EP-16', 2950, 600, 'likely'), ('c1r1 gardens', -700, 150, 'likely'), ('c5r1 lookout', 2710, 180, 'likely'),
    ('VM-06 roof way', 1980, 60, 'maybe'), ('W07 EP-14', 2800, 1630, 'maybe'),
]

# ------------------------------------------------------------------ findings: what has to change (numbered pins)
# at = screen point (x, y); h = ground there (None = look up). Text is short; the legend repeats it.
FINDINGS = [
    (1, (500, 1940), RIVER_W, 'River stops at the main street screen edges; it must run the full width'),
    (2, (2000, 835), 0.0, 'Square: the east way out is the street at y770-900, not through the portal (loop B starts here)'),
    (3, (980, 20), 0.0, 'Square is kept as built: the terrace v5 front must meet the square\'s existing gate and stair (x880-1080), not a wider one'),
    (4, (600, -380), None, "ChatGPT's brief keeps a walled garden west of the atrio (VM-03); Matt moved the grotto into the slot between the climbing lane and the church's west side"),
    (5, (1880, 400), 0.0, "ChatGPT's brief has loop B leave at c4r2 (portal); the painted square only opens east at c4r3 (y770-900), as modelled"),
    # draft 2: join zones still empty (detail these next, the way the west block was done)
    (6, (2050, 1560), None, 'Draft 2: small school + basketball court below loop B lower street; walled orchards further east; east river walk open'),
    (7, (250, -360), 2.5, 'Draft 2 (Matt): small market on a levelled terrace behind the square NW row, at the climbing lane foot'),
    (8, (1750, -300), None, 'Draft 2 proposal: coffee rows come down the slope behind the square NE row, east of the terrace climb'),
    (9, (300, 2300), None, 'Draft 2 proposal: maize fields across the river west of the arrival, two houses on the south bank'),
]
