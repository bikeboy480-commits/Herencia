"""Shared pieces of the two south bank guides (maize_blender.py, road_south_blender.py).

An Area holds one Blender guide: ground with ways cut into it, houses that keep right angles, field rows, the
irrigation ditch, and the walk data that layout_sheet.py checks. Points are given on the screen (square canvas px).
"""
import json

import numpy as np

from guide_kit import COL, Scene, frame
from hillside_kit import DIRT, lamp, samples, steps  # noqa: F401  (lamp, steps: used by the guides)

CONC, WIRE, PLANK, SOIL = (190, 188, 180), (150, 158, 156), (140, 104, 72), (134, 98, 66)
BLOCK, DITCH = (170, 166, 158), (112, 100, 78)
STALK, STALK2, TASSEL, DRY = (92, 142, 58), (112, 156, 62), (222, 178, 74), (204, 176, 110)


class Area:
    def __init__(self, window, base, seed):
        """base(X, Y): the ground's height before ways, plots and the ditch are cut into it."""
        self.S, self.window, self.base = Scene(), window, base
        self.rng = np.random.default_rng(seed)
        self.ways, self.look, self.pads, self.soil, self.ditch = {}, {}, [], [], None
        self.foot, self.yards, self.steps, self.targets, self.labels = [], {}, {}, {}, []

    # ---------------------------------------------------------------- ground
    def at(self, x, y, w=1.0):
        """Way point (X, Y, h, width) on the ground at a screen point."""
        ys = np.linspace(-(y - 60) / 13 + 6, -(y + 60) / 13 + 26, 6001)
        h = self.base(np.full(6001, x / 26), ys)
        i = int(np.abs(-13 * ys - 26 * h - y).argmin())
        return x / 26, float(ys[i]), float(h[i]), w

    def way(self, name, pts, col=DIRT):
        self.ways[name] = samples([self.at(*q) for q in pts]); self.look[name] = col

    def set_ditch(self, pts, w=1.3, deep=0.7):
        self.ditch = samples([self.at(*q, w) for q in pts]); self.deep = deep

    def pad(self, x0, y0, x1, y1, h, col=COL['yard']):
        """Level plot under a house: screen x, screen y of its back and front edge."""
        Y1, Y0 = self.at((x0 + x1) / 2, y0)[1], self.at((x0 + x1) / 2, y1)[1]
        self.pads.append((x0 / 26, x1 / 26, Y0, Y1, h, col))

    @staticmethod
    def near(X, Y, line):
        """Distance past the edge of a way, and the way's height there."""
        best = np.full(np.shape(X), 1e9); h = np.zeros(np.shape(X))
        for q in line[::2]:
            d = np.hypot(X - q[0], Y - q[1]) - q[3] / 2; m = d < best; best[m] = d[m]; h[m] = q[2]
        return best, h

    def ground(self, X, Y):
        X = np.asarray(X, float); Y = np.asarray(Y, float); h = np.array(self.base(X, Y), float)
        for x0, x1, y0, y1, hp, _ in self.pads:
            k = np.clip(1 - np.maximum.reduce([x0 - X, X - x1, y0 - Y, Y - y1]) / 0.7, 0, 1); h = h * (1 - k) + hp * k
        for line in self.ways.values():
            d, hw = self.near(X, Y, line); k = np.clip(1 - d / 0.8, 0, 1) * 0.12; h = h - k      # worn a little into the ground
        if self.ditch is not None:
            d, hw = self.near(X, Y, self.ditch); k = np.clip(1 - d / 0.35, 0, 1); h = h * (1 - k) + (hw - self.deep) * k
        return h

    def g(self, x, y):
        return float(self.ground(np.array([x], float), np.array([y], float))[0])

    def colour(self, X, Y, h):
        X = np.asarray(X, float); Y = np.asarray(Y, float); c = np.tile(np.array((112, 142, 80), float), (len(X), 1))
        for x0, x1, y0, y1, slant, col in self.soil:
            T = Y + slant * (X - (x0 + x1) / 2) + 0.25 * np.sin(X * 1.7)
            c[(X > x0) & (X < x1) & (T > y0) & (T < y1)] = col
        for x0, x1, y0, y1, _, col in self.pads:
            c[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = col
        for name, line in self.ways.items():
            d, _ = self.near(X, Y, line); c[d < 0] = self.look[name]
        if self.ditch is not None:
            d, _ = self.near(X, Y, self.ditch); c[d < 0.3] = DITCH
        return c

    def terrain(self):
        """Call after ways, plots, fields' soil and the ditch are set."""
        x0, y0, x1, y1 = self.window; X0, X1 = x0 / 26 - 1.5, x1 / 26 + 1.5
        Y1 = self.at(x0, y0)[1] + 5; Y0 = self.at(x0, y1)[1] - 8
        self.S.terrain(self.ground, self.colour, X0, X1, Y0, Y1, res=0.16, steep_dz=0.24, steep_col=(150, 128, 92))
        if self.ditch is not None:
            q = self.ditch[::3]; u = np.gradient(q[:, :2], axis=0); u /= np.hypot(*u.T)[:, None] + 1e-9     # one ribbon of water
            n = np.c_[-u[:, 1], u[:, 0]] * (q[:, 3:4] / 2 + 0.2); z = q[:, 2] - self.deep + 0.25; k = len(q)
            verts = [(*p, h) for p, h in zip(q[:, :2] - n, z)] + [(*p, h) for p, h in zip(q[:, :2] + n, z)]
            self.S.add(COL['water'], verts, [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)])

    # ---------------------------------------------------------------- things
    def block(self, name, x0, x1, y0, y1, h, top):
        self.foot.append(dict(name=name, x=[x0, x1], y=[y0, y1], poly=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h=h, top=top))

    def house(self, name, x, y, face, w, dep, h, hgt, col, roof, door_u=0.0, shop=False, tinaco=False, walk=1.6):
        """face: 'front' to the camera, 'left' or 'right' (sideways), 'back'. (x, y): plan, middle of the camera side."""
        S = self.S
        F = dict(front=(0, -1), left=(-1, 0), right=(1, 0), back=(0, 1))[face]
        O = dict(front=(x, y), left=(x - dep / 2, y + w / 2), right=(x + dep / 2, y + w / 2), back=(x, y + dep))[face]
        P = S.house(O, F, w, dep, h, hgt, col, roof, shop=shop, door_u=door_u, sink=2)
        hx, hy = (w / 2, dep) if face in ('front', 'back') else (dep / 2, w); top = h + hgt
        self.block(name, x - hx, x + hx, y, y + hy, h, top + (0.7 if roof == 'flat' else 1.3)); S.mark(name, x, y, top)
        if tinaco:
            S.cyl((36, 36, 40), (x + hx - 1, y + hy - 1.1), 0.55, top + 0.2, top + 1.5)
        if face in ('left', 'right'):                                       # step and small roof on the door side
            S.lbox((226, 150, 70), P, door_u - 0.9, door_u + 0.9, -0.95, 0, h + 2.35, h + 2.5)
            S.lbox(CONC, P, door_u - 0.7, door_u + 0.7, -0.6, 0, h - 0.3, h + 0.16)
        if face != 'front':
            for a in (-0.25, 0.25):
                S.box(COL['win'], x + a * 2 * hx - 0.45, x + a * 2 * hx + 0.45, y - 0.06, y + 0.02, h + 1.0, h + 2.1)
        else:
            self.yard('front_' + name, x - hx + 0.2, x + hx - 0.2, y - walk, y - 0.05, h)
        return P

    def yard(self, name, x0, x1, y0, y1, h):
        self.yards[name] = dict(poly=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], h=h)

    def wall(self, pts, up=0.7, w=0.45, col=None, name='field wall'):
        """Dry stone wall along screen points."""
        for a, b in zip(pts, pts[1:]):
            (x0, y0, h0, _), (x1, y1, h1, _) = self.at(*a), self.at(*b)
            self.S.wall_run(x0, y0, x1, y1, max(h0, h1) + up, min(h0, h1) - 0.6, w, cap=False, col=col)
            self.block(name, min(x0, x1) - w / 2, max(x0, x1) + w / 2, min(y0, y1) - w / 2, max(y0, y1) + w / 2, h0, h0 + up)

    def fence(self, pts, name='post fence'):
        """Wooden posts with two wires along screen points."""
        for a, b in zip(pts, pts[1:]):
            (x0, y0, h0, _), (x1, y1, h1, _) = self.at(*a), self.at(*b); n = max(1, int(np.hypot(x1 - x0, y1 - y0) / 2.0))
            for i in range(n + 1):
                x, y, h = (p + (q - p) * i / n for p, q in ((x0, x1), (y0, y1), (h0, h1)))
                self.S.box(COL['wood'], x - 0.08, x + 0.08, y - 0.08, y + 0.08, h - 0.4, h + 1.2)
            for z in (0.5, 0.95):
                self.S.wall_run(x0, y0, x1, y1, h0 + z + 0.04, h0 + z, 0.05, cap=False, col=WIRE)
            self.block(name, min(x0, x1) - 0.15, max(x0, x1) + 0.15, min(y0, y1) - 0.15, max(y0, y1) + 0.15, h0, h0 + 0.6)

    def tree(self, x, y, r, trunk=2.0, col=None, name=None):
        X, Y, h, _ = self.at(x, y); self.S.tree(X, Y, h, r, col or (COL['leaf'] if r > 1.65 else COL['leaf2']), trunk)
        self.block(name or 'tree', X - 0.3, X + 0.3, Y - 0.25, Y + 0.25, h, h + 0.4)
        if name:
            self.S.mark(name, X, Y, h + trunk + r)

    def field(self, x0, y0, x1, y1, kind='maize', step=26, gaps=(), name=None, slant=0.0):
        """Crop rows. y0 and y1: screen y of the back and the front row's base. gaps: screen boxes left open. slant: px the rows drop per px to the right."""
        S, rng = self.S, self.rng; xm = (x0 + x1) / 2; Ya, Yb = self.at(x0, y0)[1] + 0.8, self.at(x0, y1)[1] - 0.8
        self.soil.append((x0 / 26 - 0.5, x1 / 26 + 0.5, Yb, Ya, 2 * slant, SOIL))      # 26 px across is 1 m, 13 px down is 1 m
        rows = []
        for y in np.arange(y1, y0 - 1, -step):
            for x in np.arange(x0, x1, dict(maize=10, young=13, squash=20, beans=14, stooks=62)[kind]):
                if not any(a < x < c and b < y < d for a, b, c, d in gaps):
                    rows.append((x + rng.uniform(-2, 2), y + slant * (x - xm) + rng.uniform(-2, 2)))
        for y in np.arange(y1, y0 - 1, -step):
            for sx0, sx1 in self._spans(x0, x1, y, gaps):
                for a in np.arange(sx0, sx1, 52):
                    b = min(a + 52, sx1); X0, Y, h, _ = self.at(a, y + slant * ((a + b) / 2 - xm))
                    self.block('crop', X0 - 0.25, b / 26 + 0.25, Y - 0.35, Y + step / 13 - 0.35 if y - step >= y0 else Y + 0.5, h, h + 0.5)
        self.later = getattr(self, 'later', []) + [(kind, rows)]
        if name:
            X, Y, h, _ = self.at((x0 + x1) / 2, (y0 + y1) / 2); S.mark(name, X, Y, h + 1)

    @staticmethod
    def _spans(x0, x1, y, gaps):
        cuts = sorted((max(a, x0), min(c, x1)) for a, b, c, d in gaps if b < y < d and c > x0 and a < x1); out, x = [], x0
        for a, c in cuts:
            if a > x:
                out.append((x, a))
            x = max(x, c)
        return out + ([(x, x1)] if x < x1 else [])

    def plant(self):
        """Draws the rows of every field (after the terrain is fixed)."""
        S, rng = self.S, self.rng
        for kind, rows in getattr(self, 'later', []):
            for x, y in rows:
                X, Y, h, _ = self.at(x, y)
                if kind in ('maize', 'young'):
                    t = rng.uniform(1.95, 2.35) if kind == 'maize' else rng.uniform(0.7, 0.95); col = STALK if rng.random() < 0.6 else STALK2
                    S.cyl(col, (X, Y), 0.05, h, h + t, 5)
                    for z, a in ((0.3, 0.3), (0.45, 3.4), (0.6, 2.0), (0.75, 5.0), (0.85, 3.6)):       # arching leaves
                        a += rng.uniform(-0.5, 0.5); q = t * z; c, s = np.cos(a) * 0.42, np.sin(a) * 0.42; n = (-s * 0.3, c * 0.3)
                        S.add(col, [(X - n[0], Y - n[1], h + q), (X + n[0], Y + n[1], h + q), (X + c + n[0], Y + s + n[1], h + q + 0.28), (X + c - n[0], Y + s - n[1], h + q + 0.28),
                                    (X + c * 1.6, Y + s * 1.6, h + q + 0.05)], [[0, 1, 2, 3], [3, 2, 4]])
                    if kind == 'maize':
                        S.cyl(TASSEL, (X, Y), 0.07, h + t, h + t + 0.3, 5)
                elif kind == 'stooks':                                      # cut maize standing in cones to dry
                    v = [(X + 0.75 * np.cos(k * np.pi / 5), Y + 0.75 * np.sin(k * np.pi / 5), h - 0.05) for k in range(10)]
                    w = [(X + 0.2 * np.cos(k * np.pi / 5), Y + 0.2 * np.sin(k * np.pi / 5), h + 1.55) for k in range(10)]
                    u = [(X + 0.42 * np.cos(k * np.pi / 5), Y + 0.42 * np.sin(k * np.pi / 5), h + 2.05) for k in range(10)]
                    f = [[k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k] for k in range(10)]; f += [[a + 10 for a in q] for q in f] + [list(range(20, 30))]
                    S.add(DRY, v + w + u, f)
                else:
                    r = 0.34 if kind == 'squash' else 0.26
                    S.sphere((72, 128, 62) if kind == 'squash' else (104, 158, 74), (X, Y, h + 0.12), r, 0.8, 4)
                    if kind == 'squash' and rng.random() < 0.3:
                        S.sphere((232, 150, 50), (X + 0.3, Y - 0.25, h + 0.15), 0.17, 0.8, 4)

    def bridge(self, x0, y0, x1, y1, col=PLANK, name='bridge'):
        """Planks (or a slab) over the ditch: screen box."""
        X0, Ya, h, _ = self.at(x0, y0); Yb = self.at(x0, y1)[1]
        for a in np.arange(X0, x1 / 26 - 0.1, 0.45):
            self.S.box(col, a, a + 0.41, Yb, Ya, h - 0.12, h + 0.06)
        self.yard(name, X0, x1 / 26, Yb, Ya, h)

    def person(self, x, y):
        self.S.person(*self.at(x, y)[:3])

    def lamp(self, x, y):
        lamp(self.S, *self.at(x, y)[:3])

    def goal(self, name, x, y, edge=''):
        """A place feet must reach (screen point)."""
        self.targets[name] = (*self.at(x, y)[:3], edge)

    def label(self, x, y, text, style=''):
        k = f'label_{len(self.labels)}'; self.S.marks[k] = (x, y); self.labels.append((k, text, 0, 0, style))

    def finish(self, out, name, scale, samples_):
        x0, y0, x1, y1 = self.window
        ways = {k: np.round(v, 3).tolist() for k, v in self.ways.items()}
        cut = self.ditch
        if cut is not None:                                                 # the ditch stops feet, except on its bridges
            for q in cut[::2]:
                self.foot.append(dict(name='ditch', x=[q[0] - 0.4, q[0] + 0.4], y=[q[1] - q[3] / 2, q[1] + q[3] / 2],
                                      poly=[(q[0] - 0.4, q[1] - q[3] / 2), (q[0] + 0.4, q[1] - q[3] / 2), (q[0] + 0.4, q[1] + q[3] / 2), (q[0] - 0.4, q[1] + q[3] / 2)], h=q[2], top=q[2] + 0.1))
            boxes = [np.array(self.yards[k]['poly']) for k in self.yards if 'bridge' in k]
            self.foot = [f for f in self.foot if f['name'] != 'ditch' or not any(
                b[:, 0].min() < f['x'][1] and f['x'][0] < b[:, 0].max() and b[:, 1].min() - 1 < f['y'][1] and f['y'][0] < b[:, 1].max() + 1 for b in boxes)]
        json.dump(dict(window=self.window, ways=ways, steps=self.steps, yards=self.yards, foot=self.foot, targets=self.targets, labels=self.labels),
                  open(out / f'{name}-walk.json', 'w'), default=float)
        self.S.render(out, name, self.window, scale, samples_)


__all__ = ['Area', 'BLOCK', 'COL', 'CONC', 'DIRT', 'DRY', 'PLANK', 'SOIL', 'WIRE', 'frame', 'steps']
