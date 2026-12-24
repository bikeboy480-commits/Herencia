"""Forest look-out, cemetery and Calvario chapel, uphill from the coffee edge: Blender guide at the game camera.

python tools/art/cemetery_blender.py [--samples=20] [--scale=2] OUTDIR

Window x 2160..3120, y -400..392 (square canvas px). The bottom edge is the top of the coffee edge (coffee_blender.py):
its path (x about 2740) runs straight on. Layout source: village model draft 2, places 'cemetery' and open lot OL2.

Levels: path +5.2 at the bottom, look-out +6.4, cemetery +7.4, chapel +9.2. Dirt only: this is the far end of the village.
The look-out faces down the hill, towards the camera, so its open side stays free of trees.

Writes OUTDIR/cemetery.blend, -model-2x.png, -marks.json and -walk.json (read by layout_sheet.py).
"""
import json
import sys
from pathlib import Path

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guide_kit import COL, Scene, frame, plan  # noqa: E402
from hillside_kit import samples, steps  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
WINDOW = (2160, -400, 3120, 392)
S = Scene(); FOOT = []; YARDS = {}
rng = np.random.default_rng(4)
CONC, WHITE, TILE = (190, 188, 180), (240, 236, 226), (150, 196, 206)
LOW, LOOK, YARD, TOP = 5.2, 6.4, 7.4, 9.2                                   # levels


def wp(x, y, h, w):
    """Way point given in window px."""
    return (*plan(x + WINDOW[0], y + WINDOW[1], h), h, w)


def level(x0, x1, y0, y1, h):
    """Window px rectangle on a level, as plan x0, x1, y0 (front), y1 (back)."""
    (a, c), (b, d) = plan(x0 + WINDOW[0], y1 + WINDOW[1], h), plan(x1 + WINDOW[0], y0 + WINDOW[1], h); return a, b, c, d


CEM = level(56, 520, 128, 436, YARD); LOT = level(640, 900, 452, 566, LOOK); HILL = level(610, 850, 172, 262, TOP)
GATE = (CEM[0] + CEM[1]) / 2 + 2.2; CX = (HILL[0] + HILL[1]) / 2 + 0.6
CH_STEPS = (CX - 0.8, CX + 0.8, HILL[2] + 0.1, HILL[2] - 4.6, TOP, 7.3, 10)
WAYS = {
    'path': samples([wp(578, 830, LOW - 0.1, 1.6), wp(580, 760, LOW, 1.6), wp(566, 690, 5.4, 1.7), wp(560, 625, 5.8, 1.8), wp(520, 560, 6.4, 1.9), wp(440, 505, 7.1, 2.0),
                     (GATE, CEM[2] - 1.6, YARD, 2.2), (GATE, CEM[2] + 1.0, YARD, 2.2)]),
    'lookout_way': samples([wp(560, 632, 5.8, 1.7), wp(596, 576, 6.2, 1.8), wp(636, 530, LOOK, 1.9), wp(690, 512, LOOK, 2.0)]),
    'chapel_way': samples([wp(460, 512, 7.1, 1.7), wp(560, 455, 7.1, 1.6), wp(640, 410, 7.2, 1.6), (CX, HILL[2] - 5.6, 7.3, 1.7), (CX, HILL[2] - 4.4, 7.3, 1.7)]),
}
STEPS = dict(chapel_steps=CH_STEPS)
YARDS.update(lookout=dict(poly=[(LOT[0], LOT[2]), (LOT[1], LOT[2]), (LOT[1], LOT[3]), (LOT[0], LOT[3])], h=LOOK),
             chapel_yard=dict(poly=[(HILL[0], HILL[2]), (HILL[1], HILL[2]), (HILL[1], HILL[3]), (HILL[0], HILL[3])], h=TOP),
             cemetery=dict(poly=[(CEM[0] + 0.3, CEM[2] + 0.3), (CEM[1] - 0.3, CEM[2] + 0.3), (CEM[1] - 0.3, CEM[3] - 0.3), (CEM[0] + 0.3, CEM[3] - 0.3)], h=YARD))


def near(X, Y, line):
    best = np.full(np.shape(X), 1e9); h = np.zeros(np.shape(X))
    for q in line[::2]:
        d = np.hypot(X - q[0], Y - q[1]) - q[3] / 2; m = d < best; best[m] = d[m]; h[m] = q[2]
    return best, h


def ground(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    y0 = float(plan(0, WINDOW[3], LOW)[1]); h = LOW + np.interp(Y - y0, [0, 5, 14, 22, 47, 62], [0, 0.2, 1.4, 2.2, 3.2, 5.5]) + 0.25 * np.sin(X / 3.1) * np.sin(Y / 4.3)
    for (x0, x1, a, b), hp, soft in ((CEM, YARD, 0.8), (LOT, LOOK, 1.0), (HILL, TOP, 1.2)):
        k = np.clip(1 - np.maximum.reduce([x0 - X, X - x1, a - Y, Y - b]) / soft, 0, 1); h = h * (1 - k) + hp * k
    for name, line in WAYS.items():
        d, hw = near(X, Y, line); k = np.clip(1 - d / 1.1, 0, 1); h = h * (1 - k) + hw * k
    for x0, x1, yt, yf, _, hf, _ in STEPS.values():
        h = np.where((X > x0 - 0.36) & (X < x1 + 0.36) & (Y < yt) & (Y > yf), hf - 0.4, h)
    return h


g1 = lambda x, y: float(ground(np.array([x], float), np.array([y], float))[0])  # noqa: E731


def at(x, y):
    X = (x + WINDOW[0]) / 26; ys = np.linspace(-60, 40, 10001); i = int(np.abs(-13 * ys - 26 * ground(np.full(10001, X), ys) - y - WINDOW[1]).argmin())
    return X, float(ys[i])


def colour(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float); c = np.tile(np.array((104, 134, 78), float), (len(X), 1))
    c[Y > HILL[3] - 1] = (92, 116, 72)
    for x0, x1, a, b in (LOT, HILL):
        c[(X > x0) & (X < x1) & (Y > a) & (Y < b)] = COL['yard']
    c[(X > CEM[0]) & (X < CEM[1]) & (Y > CEM[2]) & (Y < CEM[3])] = (150, 156, 96)
    c[(np.abs(X - GATE) < 1.1) & (Y > CEM[2]) & (Y < CEM[3] - 1)] = COL['path']
    for line in WAYS.values():
        c[near(X, Y, line)[0] < 0] = COL['path']
    return c


S.terrain(ground, colour, 80, 123, -47, 26, res=0.14, steep_dz=0.26)


def block(name, x0, x1, y0, y1, h, top):
    FOOT.append(dict(name=name, x=[x0, x1], y=[y0, y1], poly=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h=h, top=top))


def wall(x0, y0, x1, y1, h, up, col=WHITE, w=0.35, name='cemetery wall'):
    S.wall_run(x0, y0, x1, y1, h + up, h - 1.2, w, col=col); block(name, min(x0, x1) - w / 2, max(x0, x1) + w / 2, min(y0, y1) - w / 2, max(y0, y1) + w / 2, h, h + up)


# ------------------------------------------------------------------ cemetery: whitewashed wall, gate arch, graves in uneven rows
a, b, c, d = CEM
wall(a, c, GATE - 1.25, c, YARD, 1.1); wall(GATE + 1.25, c, b, c, YARD, 1.1); wall(a, d, b, d, YARD, 1.5); wall(a, c, a, d, YARD, 1.2); wall(b, c, b, d, YARD, 1.2)
for q in (-1.45, 1.45):
    S.box(WHITE, GATE + q - 0.3, GATE + q + 0.3, c - 0.3, c + 0.3, YARD - 1, YARD + 2.9)
S.box(WHITE, GATE - 1.75, GATE + 1.75, c - 0.25, c + 0.25, YARD + 2.6, YARD + 3.2); S.box(COL['stone'], GATE - 0.06, GATE + 0.06, c - 0.05, c + 0.05, YARD + 3.2, YARD + 4.1)
S.box(COL['stone'], GATE - 0.35, GATE + 0.35, c - 0.05, c + 0.05, YARD + 3.65, YARD + 3.8); S.mark('gate', GATE, c, YARD + 3)
PAL = [(236, 236, 230), (120, 170, 190), (226, 150, 160), (150, 190, 150), (236, 206, 120), (190, 190, 184), (170, 150, 200)]
xs = [x for x in np.arange(a + 1.5, b - 1.0, 2.0) if abs(x - GATE) > 1.9]; n = 0
for j, y in enumerate(np.arange(c + 2.4, d - 3.0, 3.7)):
    for x in xs:
        if rng.random() < 0.07:
            continue
        x_ = x + rng.uniform(-0.14, 0.14); y_ = y + rng.uniform(-0.15, 0.15); col = PAL[int(rng.integers(len(PAL)))]; n += 1; kind = rng.random()
        if kind < 0.16:                                                     # small family tomb with a roof
            S.box(col, x_ - 0.65, x_ + 0.65, y_, y_ + 1.7, YARD - 0.3, YARD + 1.7); S.box(COL['win'], x_ - 0.35, x_ + 0.35, y_ - 0.05, y_ + 0.02, YARD + 0.2, YARD + 1.3)
            S.gable(TILE, frame((x_, y_), (1, 0), (0, -1)), -0.65, 0.65, 0, 1.7, YARD + 1.7, 0.45, 0.1); top = 2.2
        else:
            hh = 0.55 if kind < 0.7 else 0.18
            S.box(col, x_ - 0.5, x_ + 0.5, y_, y_ + 1.8, YARD - 0.3, YARD + hh); top = 1.6
            S.box(WHITE, x_ - 0.07, x_ + 0.07, y_ + 1.6, y_ + 1.72, YARD, YARD + 1.6); S.box(WHITE, x_ - 0.32, x_ + 0.32, y_ + 1.6, y_ + 1.72, YARD + 1.1, YARD + 1.24)
        S.sphere([(240, 150, 40), (214, 70, 110), (246, 200, 70)][n % 3], (x_, y_ + 0.3, YARD + (0.7 if kind >= 0.16 else 0.15)), 0.24, 0.8, 4)
        block('grave', x_ - 0.65, x_ + 0.65, y_, y_ + 1.8, YARD, YARD + top)
S.box(CONC, GATE - 0.9, GATE + 0.9, d - 2.4, d - 1.2, YARD, YARD + 0.4); S.box(COL['stone'], GATE - 0.12, GATE + 0.12, d - 1.9, d - 1.7, YARD, YARD + 3.2); S.box(COL['stone'], GATE - 0.75, GATE + 0.75, d - 1.9, d - 1.7, YARD + 2.1, YARD + 2.35)
block('big cross', GATE - 0.9, GATE + 0.9, d - 2.4, d - 1.2, YARD, YARD + 0.4); S.mark('cross', GATE, d - 2, YARD + 3)
S.box(CONC, b - 1.6, b - 0.5, c + 0.5, c + 1.2, YARD, YARD + 0.8); S.box(COL['water'], b - 1.45, b - 0.65, c + 0.6, c + 1.1, YARD + 0.8, YARD + 0.84); block('tap', b - 1.6, b - 0.5, c + 0.5, c + 1.2, YARD, YARD + 0.8)
S.mark('tap', b - 1.0, c + 0.6, YARD + 0.8); S.mark('cemetery', (a + b) / 2, (c + d) / 2, YARD)

# ------------------------------------------------------------------ Calvario chapel on its rise, three crosses beside it
CY = HILL[2] + 2.6; P = S.house((CX, CY), (0, -1), 4.6, 5.0, TOP, 3.4, (232, 196, 120), 'gable', door_u=0.0, sink=3)
S.box(WHITE, CX - 1.0, CX + 1.0, CY - 0.12, CY + 0.5, TOP + 3.2, TOP + 5.0); S.box(COL['win'], CX - 0.4, CX + 0.4, CY - 0.16, CY + 0.4, TOP + 3.7, TOP + 4.6); S.box(COL['iron'], CX - 0.05, CX + 0.05, CY, CY + 0.1, TOP + 5.0, TOP + 5.8)
S.box(COL['iron'], CX - 0.28, CX + 0.28, CY, CY + 0.1, TOP + 5.38, TOP + 5.48); block('chapel', CX - 2.3, CX + 2.3, CY, CY + 5, TOP, TOP + 4.7); S.mark('chapel', CX, CY, TOP + 5)
for x, hh in ((CX + 3.4, 2.0), (CX + 4.3, 2.6), (CX + 5.2, 2.0)):
    g = g1(x, CY + 0.6); S.box(COL['wood'], x - 0.08, x + 0.08, CY + 0.5, CY + 0.65, g, g + hh); S.box(COL['wood'], x - 0.42, x + 0.42, CY + 0.5, CY + 0.65, g + hh * 0.68, g + hh * 0.68 + 0.14)
block('crosses', CX + 3.2, CX + 5.4, CY + 0.4, CY + 0.8, TOP, TOP + 2.6)
steps(S, CH_STEPS, None, sink=6.0)

# ------------------------------------------------------------------ look-out: clearing with a log rail on the open side, two benches, big tree behind
a, b, c, d = LOT
for x in np.arange(a + 0.3, b, 1.6):
    S.cyl(COL['wood'], (x, c + 0.15), 0.09, LOOK - 0.6, LOOK + 1.0, 6)
for z in (0.5, 0.92):
    S.box(COL['wood'], a + 0.2, b - 0.1, c + 0.1, c + 0.2, LOOK + z, LOOK + z + 0.1)
block('rail', a + 0.2, b - 0.1, c, c + 0.3, LOOK, LOOK + 1)
for x in (a + 5.0, a + 7.8):
    S.box(COL['wood'], x - 0.8, x + 0.8, d - 1.6, d - 1.15, LOOK, LOOK + 0.45); block('bench', x - 0.8, x + 0.8, d - 1.6, d - 1.15, LOOK, LOOK + 0.45)
S.mark('lookout', (a + b) / 2, (c + d) / 2, LOOK)

# ------------------------------------------------------------------ forest, last coffee rows, people
KEEP = [(CEM[0] - 0.6, CEM[1] + 0.8, CEM[2] - 3.0, CEM[3] + 0.6), (HILL[0] - 0.8, HILL[1] + 0.8, HILL[2] - 6, HILL[3] + 1.0), (LOT[0] - 1, LOT[1] + 0.6, LOT[2] - 9.0, LOT[3] + 0.2)]
CLEAR = [(40, 70, 536, 452), (606, 90, 862, 400), (630, 440, 912, 600)]   # crowns stay off these, window px
SEEN = [(26 * q[0] - WINDOW[0], -13 * q[1] - 26 * q[2] - WINDOW[1]) for l in WAYS.values() for q in l]
for x in np.arange(83, 122, 3.0):
    for y in np.arange(-36, 26, 3.4):
        x_, y_ = x + rng.uniform(-1.1, 1.1), y + rng.uniform(-1.2, 1.2); q = np.array([x_]), np.array([y_])
        if any(p < x_ < r and s < y_ < t for p, r, s, t in KEEP) or min(float(near(*q, l)[0][0]) for l in WAYS.values()) < 1.3:
            continue
        h = g1(x_, y_); sy = -13 * y_ - 26 * h - WINDOW[1]
        r = rng.uniform(1.5, 2.3); box = (26 * x_ - WINDOW[0] - 26 * r, sy - 26 * (3 + 1.75 * r), 26 * x_ - WINDOW[0] + 26 * r, sy - 60)
        if (sy > 560 and rng.random() < 0.55) or any(box[0] < q[2] and q[0] < box[2] and box[1] < q[3] and q[1] < box[3] for q in CLEAR):
            continue
        if sum(box[0] < u < box[2] and box[1] < v < box[3] for u, v in SEEN) > 12:                    # a crown may lean over a path, not swallow it
            continue
        S.tree(x_, y_, h, r, [(66, 116, 62), (52, 98, 58), (84, 130, 66)][int(rng.integers(3))], 3.0)
for d_ in np.arange(0.4, 12, 2.25):                                         # coffee rows end under the look-out
    for x in np.arange(83, 121, 0.72):
        y = -37.6 + d_ + 0.5 * np.sin(x / 4.3 + d_); q = np.array([x]), np.array([y])
        if min(float(near(*q, l)[0][0]) for l in WAYS.values()) < 0.8 or y > LOT[2] - 1.6 - (0 if x > LOT[0] - 1 else 4 + 2 * np.sin(x)):
            continue
        S.sphere((52, 96, 54), (x, y, g1(x, y) + 0.5), rng.uniform(0.48, 0.6), 1.05, 4)
for x, y in [(GATE, CEM[2] - 2.6), (GATE - 0.4, CEM[2] + 9), (LOT[0] + 6.4, LOT[2] + 1.0), (CX, CY - 1.4)]:
    S.person(x, y, g1(x, y))
S.marks['down'] = (580 + WINDOW[0], 772 + WINDOW[1])
TARGETS = {
    'path from the coffee, bottom edge': (*plan(2740, 0, LOW), LOW, 'bottom'), 'cemetery gate': (GATE, CEM[2], YARD, ''), 'big cross': (GATE, CEM[3] - 3.2, YARD, ''),
    'cemetery, far left': (CEM[0] + 0.9, CEM[2] + 6.0, YARD, ''), 'cemetery, right': (CEM[1] - 1.0, CEM[2] + 5.4, YARD, ''), 'look-out rail': (LOT[0] + 6, LOT[2] + 1.2, LOOK, ''), 'chapel door': (CX, CY - 1.0, TOP, ''),
}
LABELS = [('down', 'down to the coffee edge', 0, 0, 'link'), ('cemetery', 'CEMETERY', 0, 0, 'big'), ('gate', 'gate', 0, -30, ''), ('cross', 'big cross', 0, -20, ''), ('tap', 'water tap', 0, 0, ''),
          ('chapel', 'CALVARIO CHAPEL', 0, -36, 'big'), ('lookout', 'LOOK-OUT', 0, 0, 'big')]
json.dump(dict(window=WINDOW, ways={k: np.round(v, 3).tolist() for k, v in WAYS.items()}, steps=STEPS, yards=YARDS, foot=FOOT, targets=TARGETS, labels=LABELS),
          open(OUT / 'cemetery-walk.json', 'w'), default=float)
S.render(OUT, 'cemetery', WINDOW, float(ARGS.get('scale', 2)), int(ARGS.get('samples', 20)))
print('done', n, 'graves')
