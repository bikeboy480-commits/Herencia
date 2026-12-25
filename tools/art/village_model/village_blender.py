"""Whole-village massing model in Blender (rough). Data: village_data.py next to this file.

python village_blender.py [--scale=0.5] [--samples=16] [--res=0.25] [--view=game,top] OUTDIR

Writes OUTDIR/village.blend, village-game.png (game camera, screen px x scale),
village-top.png (top-down plan, 6 px per metre) and village-labels.json for village_compose.py.
Camera: orthographic, pitch atan(0.5), 26 px/m across, ground depth 13 px/m, height 26 px/m (1x).
"""
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh  # noqa: F401  (import after bpy)
import numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import village_data as V  # noqa: E402

ARGS = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv if a.startswith('--') and '=' in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SCALE = float(ARGS.get('scale', 0.5))
SAMPLES = int(ARGS.get('samples', 16))
RES = float(ARGS.get('res', 0.25))
VIEWS = ARGS.get('view', 'game,top').split(',')
TOP_PPM = 6
SX0, SY0, SX1, SY1 = -1500, -1700, 3500, 3150          # screen window of the game view
TH = math.atan(0.5); K = 1 / math.cos(TH)


def plan(x, y, h):
    return (x / 26.0, -(y + 26.0 * h) / 13.0)


def zh(z, y):
    h = z['h']
    if isinstance(h, tuple):
        a, b = h[1]; return a + b * y
    return h


# ------------------------------------------------------------------ climbing lane geometry (plan metres)
C = V.CLIMB
a_ = math.radians(C['head'])
DUP = np.array([math.sin(a_), math.cos(a_)]); RIGHT = np.array([math.cos(a_), -math.sin(a_)])
foot = np.array(plan(C['foot'][0], C['foot'][1], C['foot_h']))
climb_samples, climb_sides, s, z = [], [], 0.0, C['foot_h']
for f in range(C['flights']):
    for k in range(C['steps']):
        for t in np.linspace(0, C['tread'], 4, endpoint=False):
            climb_samples.append((*(foot + DUP * (s + t)), z))
        s += C['tread']; z += C['riser']
    for t in np.linspace(0, C['land'], 6):
        climb_samples.append((*(foot + DUP * (s + t)), z))
    if f in C['side_after']:
        climb_sides.append((foot + DUP * (s + C['land'] / 2), z))
    s += C['land']
CLIMB_TOP = (foot + DUP * s, z)


def screen(X, Y, h):
    return (X * 26.0, -13.0 * Y - 26.0 * h)


# lane area outline + beyond arrow + open lot from the geometry
pts = [screen(X, Y, h) for X, Y, h in climb_samples]
for (p, h) in climb_sides:
    e = p - RIGHT * C['side_len']; pts.append(screen(e[0], e[1], h))
xs, ys = [p[0] for p in pts], [p[1] for p in pts]
for a in V.AREAS:
    if a['id'] == 'climbing_lane':
        a['rect'] = (int(min(xs) - 120), int(min(ys) - 160), int(max(xs) + 120), int(max(ys) - 10))
top_scr = screen(*CLIMB_TOP[0], CLIMB_TOP[1])
for b in V.BEYOND:
    if b['id'] == 'hill_top':
        b['at'] = (top_scr[0] + 40, top_scr[1] - 120); b['h'] = CLIMB_TOP[1]
p2, h2 = climb_sides[1]
e2 = p2 - RIGHT * C['side_len']
for o in V.OPEN_LOTS:
    if o['id'] == 'OL6':
        cx, cy = screen(e2[0], e2[1], h2)
        o['poly'] = [(cx - 170, cy - 60), (cx + 10, cy - 60), (cx + 10, cy + 40), (cx - 170, cy + 40)]

# ------------------------------------------------------------------ point in polygon
def pip(px, py, poly):
    poly = np.asarray(poly, float); inside = np.zeros(np.shape(px), bool); j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        inside ^= ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi)
        j = i
    return inside


for z_ in V.Z:
    z_['plan'] = [plan(x, y, zh(z_, y)) for x, y in z_['poly']]


def h_ground(x, y):
    """Zone height under screen point (x, y), lanes ignored."""
    for z_ in reversed(V.Z):
        h = zh(z_, y); P = plan(x, y, h)
        if pip(np.array([P[0]]), np.array([P[1]]), z_['plan'])[0]:
            return h
    return V.PLAIN


# ------------------------------------------------------------------ terrain raster
allP = np.array([p for z_ in V.Z for p in z_['plan']])
X = np.arange(SX0 / 26 - 2, SX1 / 26 + 2, RES)
Ymin = max(allP[:, 1].min(), plan(0, SY1 + 200, V.PLAIN)[1]); Ymax = min(allP[:, 1].max(), plan(0, SY0 - 400, 24)[1])
Y = np.arange(Ymin, Ymax, RES)
GX, GY = np.meshgrid(X, Y)
H = np.full(GX.shape, V.PLAIN); ZI = np.zeros(GX.shape, int)
for i, z_ in enumerate(V.Z):
    m = pip(GX, GY, z_['plan'])
    if isinstance(z_['h'], tuple):
        a, b = z_['h'][1]; yy = (-13 * GY[m] - 26 * a) / (1 + 26 * b); H[m] = a + b * yy
    else:
        H[m] = z_['h']
    ZI[m] = i
ZCOL = np.array([z_['col'] for z_ in V.Z], float)

# ------------------------------------------------------------------ fade: distance from the centre (Matt: fade, not stop)
from scipy import ndimage  # noqa: E402
_cm = np.isin(ZI, [i for i, z_ in enumerate(V.Z) if z_['name'] in V.FADE['centre']])
DIST = ndimage.distance_transform_edt(~_cm) * RES
_nz = np.random.default_rng(11).random((H.shape[0] // 24 + 3, H.shape[1] // 24 + 3))
NOISE = ndimage.zoom(_nz, (H.shape[0] / _nz.shape[0], H.shape[1] / _nz.shape[1]), order=1)[:H.shape[0], :H.shape[1]]
NOISE = np.pad(NOISE, ((0, H.shape[0] - NOISE.shape[0]), (0, H.shape[1] - NOISE.shape[1])), mode='edge')


def dist_at(Xp, Yp):
    i = int(np.clip((Yp - Y[0]) / RES, 0, H.shape[0] - 1)); j = int(np.clip((Xp - X[0]) / RES, 0, H.shape[1] - 1))
    return float(DIST[i, j])


def fade_col(d):
    st = V.FADE['stops']; ds = np.array([a for a, _ in st]); cs = np.array([c for _, c in st], float)
    d = np.clip(d, ds[0], ds[-1]); return np.stack([np.interp(d, ds, cs[:, k]) for k in range(3)], -1)


def cr(p, n=24):
    P = [p[0]] + list(p) + [p[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, P[i - 1:i + 3])
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(p[-1])); return np.array(out)


MATCOL = dict(dirt=(176, 146, 104), stone=(160, 154, 146), stair=(196, 184, 166), wall=(150, 142, 130))
LM = np.full(GX.shape, '', dtype=object)


LD = np.full(GX.shape, np.nan)


def carve(samples, w, labels, carry=0.0):
    """samples: plan (X, Y, h); w: width or per-sample widths; labels: per-sample material."""
    S = np.asarray(samples, float); W = np.broadcast_to(np.asarray(w, float), (len(S),))
    d, idx = cKDTree(S[:, :2]).query(np.c_[GX.ravel(), GY.ravel()], distance_upper_bound=W.max() / 2 + 0.01)
    ok = np.where(np.isfinite(d))[0]
    ok = ok[d[ok] <= W[idx[ok]] / 2 + 0.01]
    H.ravel()[ok] = S[idx[ok], 2]
    LM.ravel()[ok] = np.asarray(labels, dtype=object)[idx[ok]]
    LD.ravel()[ok] = np.maximum(0, DIST.ravel()[ok] - carry)


for L in V.LANES:
    p = L['pts']; hs = [q[2] if q[2] is not None else h_ground(q[0], q[1]) for q in p]
    spl = cr([q[:2] for q in p], 80); S, lab = [], []
    for i in range(len(p) - 1):
        seg = spl[i * 80:(i + 1) * 80 + 1]
        Ls = np.r_[0, np.cumsum(np.hypot(*np.diff(seg, axis=0).T))]; t = Ls / max(Ls[-1], 1e-6)
        hh = hs[i] + (hs[i + 1] - hs[i]) * t
        if i in L.get('stairs', ()):
            n = max(1, int(round(abs(hs[i + 1] - hs[i]) / 0.17)))
            hh = hs[i] + np.floor(t * n + 1e-9).clip(0, n) * (hs[i + 1] - hs[i]) / n
            m = 'stair'
        else:
            m = L['mat'] if L.get('fixed') else 'lane'
        for (sx, sy), h in zip(seg, hh):
            S.append((*plan(sx, sy, h), h)); lab.append(m)
    L['plan_samples'] = S
    if L.get('fixed'):
        wid = L['w']
    else:   # lanes narrow as they leave the centre
        f = V.FADE
        wid = [L['w'] * float(np.clip(1 - max(0, dist_at(q[0], q[1]) - L.get('carry_m', 0)) / f['narrow_m'], f['min_w'], 1)) for q in S]
    L['widths'] = wid
    carve(S, wid, lab, L.get('carry_m', 0.0))
# climbing lane + side lanes
carve(climb_samples, C['w'], ['stair'] * len(climb_samples))
for (p, h) in climb_sides:
    sm = [(*(p - RIGHT * t), h) for t in np.linspace(0, C['side_len'], 60)]
    carve(sm, 3.0, ['lane'] * len(sm))

# ------------------------------------------------------------------ Blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
root = bpy.data.objects.new('GAME_SCALE', None); scn.collection.objects.link(root)
MATS = {}


def mat(col):
    key = 'c%d_%d_%d' % tuple(int(c) for c in col)
    if key not in MATS:
        m = bpy.data.materials.new(key); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in col], 1); b.inputs['Roughness'].default_value = 1
        MATS[key] = m
    return MATS[key]


class Batch:
    """Collects geometry per colour, one mesh object per colour (fast)."""
    def __init__(self, name):
        self.name = name; self.parts = {}

    def add(self, col, verts, faces):
        v, f = self.parts.setdefault(tuple(int(c) for c in col), ([], []))
        o = len(v); v.extend(verts); f.extend([[i + o for i in fc] for fc in faces])

    def box(self, col, x0, x1, y0, y1, z0, z1, ang=0.0, c=None):
        e = 0.004
        x0, x1, y0, y1 = x0 + e, x1 - e, y0 + e, y1 - e
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if ang:
            cx, cy = c; ca, sa = math.cos(ang), math.sin(ang)
            pts = [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]
        v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
        self.add(col, v, [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])

    def gable(self, col, x0, x1, y0, y1, z, rise, o=0.3):
        ym = (y0 + y1) / 2
        v = [(x0 - o, y0 - o, z), (x1 + o, y0 - o, z), (x1 + o, ym, z + rise), (x0 - o, ym, z + rise), (x1 + o, y1 + o, z), (x0 - o, y1 + o, z)]
        self.add(col, v, [[0, 1, 2, 3], [3, 2, 4, 5], [0, 3, 5], [1, 4, 2]])

    def sphere(self, col, c, r, sz=1.0, n=8):
        v, f = [], []
        for i in range(n + 1):
            th = math.pi * i / n
            for j in range(n * 2):
                ph = 2 * math.pi * j / (n * 2)
                v.append((c[0] + r * math.sin(th) * math.cos(ph), c[1] + r * math.sin(th) * math.sin(ph), c[2] + r * sz * math.cos(th)))
        for i in range(n):
            for j in range(n * 2):
                a = i * n * 2 + j; b = i * n * 2 + (j + 1) % (n * 2)
                f.append([a, b, b + n * 2, a + n * 2])
        self.add(col, v, f)

    def cyl(self, col, c, r, z0, z1, n=16, r_top=None):
        rt = r if r_top is None else r_top
        v = [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n), z0) for k in range(n)]
        v += [(c[0] + rt * math.cos(2 * math.pi * k / n), c[1] + rt * math.sin(2 * math.pi * k / n), z1) for k in range(n)]
        f = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))]
        self.add(col, v, f)

    def poly(self, col, pl, z):
        self.add(col, [(x, y, z) for x, y in pl], [list(range(len(pl)))])

    def build(self):
        for col, (v, f) in self.parts.items():
            me = bpy.data.meshes.new(self.name); me.from_pydata(v, [], f); me.update()
            o = bpy.data.objects.new(self.name, me); scn.collection.objects.link(o); o.parent = root
            o.data.materials.append(mat(col))


# terrain mesh with per-face colours
ny, nx = H.shape
verts = np.zeros((ny * nx, 3)); verts[:, 0] = GX.ravel(); verts[:, 1] = GY.ravel(); verts[:, 2] = H.ravel()
ii = np.arange(ny * nx).reshape(ny, nx)
faces = np.stack([ii[:-1, :-1], ii[:-1, 1:], ii[1:, 1:], ii[1:, :-1]], -1).reshape(-1, 4)
hq = (H[:-1, :-1], H[:-1, 1:], H[1:, 1:], H[1:, :-1])
steep = ((np.maximum.reduce(hq) - np.minimum.reduce(hq)) > 0.35 * RES / 0.125).ravel()
fcol = ZCOL[ZI[:-1, :-1].ravel()].copy()
fl = LM[:-1, :-1].ravel()
for k, c in MATCOL.items():
    fcol[fl == k] = c
lane_m = (fl == 'lane')
ldf = LD[:-1, :-1].ravel(); nzf = NOISE[:-1, :-1].ravel()
fcol[lane_m] = fade_col(ldf[lane_m] + (nzf[lane_m] - 0.5) * V.FADE['patchy_m'])
fcol[steep & (fl == '')] = MATCOL['wall']
fcol *= (0.96 + 0.08 * np.random.default_rng(3).random((len(fcol), 1)))
me = bpy.data.meshes.new('terrain')
me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
me.loops.add(len(faces) * 4); me.loops.foreach_set('vertex_index', faces.ravel())
me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, len(faces) * 4, 4)); me.polygons.foreach_set('loop_total', np.full(len(faces), 4))
me.update(); me.validate()
ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER')
ca.data.foreach_set('color', np.repeat(np.c_[(fcol / 255) ** 2.2, np.ones(len(fcol))], 4, axis=0).ravel())
terr = bpy.data.objects.new('terrain', me); scn.collection.objects.link(terr); terr.parent = root
mt = bpy.data.materials.new('terrain'); mt.use_nodes = True
nt = mt.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 1.0
vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'col'; nt.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
terr.data.materials.append(mt)

G = Batch('things')
LABELS = []          # (text, screen x, screen y, h, kind)

# water
G.poly((70, 140, 205), [plan(x, y, V.WATER['h']) for x, y in V.WATER['poly']], V.WATER['h'])
# buildings
ROOF = (178, 88, 58); FLATR = (196, 186, 170)


def b_rect(b):
    h = b['h'] if b['h'] is not None else h_ground((b['x0'] + b['x1']) / 2, b['ybase'] - 3)
    yf = plan(0, b['ybase'], h)[1]; return (b['x0'] / 26, b['x1'] / 26, yf, yf + b['dep'])


# houses thin out along the fading streets: gaps grow and houses shrink with distance from the centre
_rects = [b_rect(b) for b in V.B]
_lane_pts = np.array([q[:2] for L in V.LANES for q in L['plan_samples']])
_lane_tree = cKDTree(_lane_pts)
for L in V.LANES:
    if not L.get('houses'):
        continue
    S = np.array(L['plan_samples']); acc, nxt, side = 0.0, 4.0, 1
    for k in range(1, len(S)):
        acc += float(np.hypot(*(S[k, :2] - S[k - 1, :2])))
        if acc < nxt:
            continue
        d = dist_at(S[k, 0], S[k, 1]); nxt = acc + 7 + d * V.FADE['gap_per_m']
        if d > V.FADE['last_house_m']:
            break
        wdt = float(np.clip(9 - d * 0.03, 5, 9)); dep = float(np.clip(8 - d * 0.03, 4.5, 8))
        wl = (L['widths'][k] if isinstance(L['widths'], list) else L['w']) / 2
        yfront = S[k, 1] + wl + 1.2 if side > 0 else S[k, 1] - wl - 1.2 - dep
        r = (S[k, 0] - wdt / 2, S[k, 0] + wdt / 2, yfront, yfront + dep)
        side = 1 if L.get('north_only') else -side
        hz = [h_ground(xx * 26, -13 * yy - 26 * S[k, 2]) for xx in (r[0], r[1]) for yy in (yfront, yfront + dep)]
        if min(hz) < -2.6 or max(abs(v - S[k, 2]) for v in hz) > 2.0:
            continue
        if any(not (r[1] < q[0] - 1 or r[0] > q[1] + 1 or r[3] < q[2] - 1 or r[2] > q[3] + 1) for q in _rects):
            continue
        cx, cy = (r[0] + r[1]) / 2, (r[2] + r[3]) / 2
        if _lane_tree.query([cx, cy])[0] < dep / 2 + 1.5:
            continue
        ybase = -13 * r[2] - 26 * S[k, 2]
        V.B.append(dict(area='fringe', x0=r[0] * 26, x1=r[1] * 26, ybase=ybase, h=S[k, 2], st=2 if d < 30 else 1, dep=dep,
                        roof='gable', tag=''))
        _rects.append(r)
for n, b in enumerate(V.B):
    xm = (b['x0'] + b['x1']) / 2
    h = b['h'] if b['h'] is not None else h_ground(xm, b['ybase'] - 3)
    yf = plan(0, b['ybase'], h)[1]
    col = np.array(V.HOUSE_COLS[(n * 7) % len(V.HOUSE_COLS)], float)
    st = b['st']
    if b['area'] not in V.FADE['as_built']:   # buildings fade too: fewer storeys, faded paint, plain roofs
        fd = float(np.clip((dist_at(xm / 26, yf + b['dep'] / 2) - 5) / 70, 0, 1))
        st = min(st, max(1, round(3 - 2.2 * fd)))
        raw = np.array(V.FADE['raw_cols'][n % len(V.FADE['raw_cols'])], float)
        col = col + (raw - col) * fd * 0.85
        if fd > 0.5 and b['roof'] == 'gable':
            b['roof'] = 'tin'
    col = tuple(col)
    wh = 3.5 * st; X0, X1 = b['x0'] / 26 + 0.05, b['x1'] / 26 - 0.05
    G.box(col, X0, X1, yf, yf + b['dep'], h - 3, h + wh)
    if b['roof'] == 'gable':
        G.gable(ROOF, X0, X1, yf, yf + b['dep'], h + wh, 1.3 if b['dep'] < 10 else 1.8)
    elif b['roof'] == 'tin':
        G.gable((150, 150, 146), X0, X1, yf, yf + b['dep'], h + wh, 0.5, 0.2)
    else:
        G.box(FLATR, X0 + 0.15, X1 - 0.15, yf + 0.15, yf + b['dep'] - 0.15, h + wh, h + wh + 0.25)
    G.box((60, 50, 46), xm / 26 - 0.5, xm / 26 + 0.5, yf - 0.06, yf + 0.02, h, h + 2.2)
    if b['tag']:
        LABELS.append((b['tag'], xm, b['ybase'] - 26 * (wh + 1) - 10, h + wh + 1, 'tag'))
    b['h_used'] = h
# church (terrace v5 position): nave, transept, dome, tower
ch_h = 2.5; yf = plan(0, -186, ch_h)[1]
G.box((232, 222, 200), 30.5, 44.0, yf, yf + 24, ch_h - 1, ch_h + 9)
G.gable(ROOF, 30.5, 44.0, yf + 1, yf + 24, ch_h + 9, 3.0)
G.box((232, 222, 200), 27.5, 47.0, yf + 11, yf + 19, ch_h - 1, ch_h + 9.5)
G.cyl((232, 222, 200), (37.25, yf + 15), 4.2, ch_h + 9, ch_h + 12.5, 24)
G.sphere((50, 80, 170), (37.25, yf + 15, ch_h + 12.5), 4.2, 0.85, 10)
G.box((90, 84, 96), 29.5, 33.5, yf, yf + 4, ch_h - 1, ch_h + 16)
G.box((232, 222, 200), 30.0, 33.0, yf + 0.5, yf + 3.5, ch_h + 16, ch_h + 19)
G.box((80, 52, 40), 36.2, 38.3, yf - 0.06, yf + 0.02, ch_h, ch_h + 4)
LABELS.append(('church', 980, -186 - 26 * 21, ch_h + 21, 'tag'))
# grotto: rocky recess in the hillside between the climbing lane and the church tower
gz = V.GROTTO; gh = gz['h']; gx0, gx1 = gz['x0'] / 26, gz['x1'] / 26; gy = plan(0, gz['yfront'], gh)[1]
ROCK = (128, 116, 100); ROCK2 = (112, 104, 92)
G.box(ROCK, gx0, gx1, gy + 4.0, gy + 8.0, gh - 1, gh + 5.0)                       # back of the recess
G.box(ROCK2, gx0 - 0.5, gx0 + 1.4, gy + 0.8, gy + 5.0, gh - 1, gh + 4.2)            # west cheek
G.box(ROCK2, gx1 - 1.4, gx1 + 0.3, gy + 0.8, gy + 5.0, gh - 1, gh + 3.6)            # east cheek
G.box(ROCK, gx0 + 0.6, gx1 - 0.6, gy + 1.2, gy + 4.4, gh + 3.4, gh + 4.6)           # overhang
gm = (gx0 + gx1) / 2
G.box((226, 226, 236), gm - 0.3, gm + 0.3, gy + 3.4, gy + 3.9, gh + 0.9, gh + 2.5)   # statue in the niche
G.box((150, 140, 124), gm - 0.7, gm + 0.7, gy + 3.2, gy + 4.0, gh, gh + 0.9)        # niche ledge
for k in range(-3, 4):
    G.box((250, 214, 90), gm + k * 0.22 - 0.05, gm + k * 0.22 + 0.05, gy + 2.9, gy + 3.0, gh, gh + 0.3)   # candles
for bx in (gx0 + 0.6, gx1 - 2.4):
    G.box((120, 84, 56), bx, bx + 1.8, gy - 1.6, gy - 1.1, gh, gh + 0.45)              # benches outside
G.sphere((70, 130, 70), (gx0 + 0.6, gy + 1.0, gh + 4.4), 1.0, 0.8, 6); G.sphere((70, 130, 70), (gx1 - 0.6, gy + 1.0, gh + 3.9), 0.9, 0.8, 6)
LABELS.append(('grotto', (gz['x0'] + gz['x1']) / 2, gz['yfront'] - 26 * 6, gh + 6, 'tag'))
# kiosk garden on the square
for (gx0, gy0, gx1, gy1) in [(533, 560, 940, 760), (1060, 560, 1333, 760)]:
    a = plan(gx0, gy1, 0); c2 = plan(gx1, gy0, 0); G.box((80, 120, 64), a[0], c2[0], a[1], c2[1], 0, 0.5)
kc = plan(1000, 520, 0.6)
G.cyl((220, 214, 200), kc, 3.6, 0, 0.6, 16); G.cyl((236, 230, 220), kc, 3.0, 0.6, 3.6, 12); G.cyl((60, 140, 140), kc, 3.6, 3.6, 5.2, 12, 0.2)
# bridge, arch, bus shelter, water towers
P0 = V.PLAIN   # bridge deck and arrival level
b0 = plan(945, 2020, P0); b1 = plan(1055, 1860, P0)
G.box((200, 186, 160), b0[0], b1[0], b0[1], b1[1], P0 - 0.6, P0)
for xx in (945, 1050):
    G.box((214, 200, 176), xx / 26, xx / 26 + 0.25, b0[1], b1[1], P0, P0 + 0.9)
ac = plan(0, 2655, P0)[1]
for xx in (930, 1050):
    G.box((236, 226, 206), xx / 26, xx / 26 + 0.8, ac, ac + 0.8, P0, P0 + 4.0)
G.box((236, 226, 206), 930 / 26, 1070 / 26, ac, ac + 0.8, P0 + 4.0, P0 + 5.0)
tw = plan(-560, 575, 4.5)
for dx in (-1.2, 1.2):
    for dy in (-1.0, 1.0):
        G.box((80, 80, 80), tw[0] + dx - .12, tw[0] + dx + .12, tw[1] + dy - .12, tw[1] + dy + .12, 4.5, 9)
G.box((150, 220, 200), tw[0] - 1.7, tw[0] + 1.7, tw[1] - 1.4, tw[1] + 1.4, 9, 12.5)
# fields: maize (arrival west), agave rows, coffee hedgerows (loop B)
for yy in range(2310, 2840, 22):
    p0 = plan(662, yy, P0); p1 = plan(900, yy, P0); G.box((170, 160, 70), p0[0], p1[0], p0[1] - 0.4, p0[1] + 0.4, P0, P0 + 1.6)
for yy in range(2420, 2490, 24):
    p0 = plan(1350, yy, P0); p1 = plan(1995, yy, P0); G.box((70, 120, 110), p0[0], p1[0], p0[1] - 0.4, p0[1] + 0.4, P0, P0 + 0.7)
rng = np.random.default_rng(7)
b_lane = cKDTree(np.array([q[:2] for L in V.LANES if L['name'].startswith('b_') for q in L['plan_samples']]))
houseP = [(b['x0'] / 26 - 2, b['x1'] / 26 + 2, plan(0, b['ybase'], b['h_used'])[1] - 2, plan(0, b['ybase'], b['h_used'])[1] + b['dep'] + 2) for b in V.B]
lotP = [[plan(x, y, h_ground(x, y)) for x, y in o['poly']] for o in V.OPEN_LOTS]


def free(Xp, Yp, lane_tree=None, clear=2.5):
    if lane_tree is not None and lane_tree.query([Xp, Yp])[0] < clear:
        return False
    if any(a <= Xp <= b and c <= Yp <= d for a, b, c, d in houseP):
        return False
    return not any(pip(np.array([Xp]), np.array([Yp]), lp)[0] for lp in lotP)


def no_plant(x, y):
    return any(a <= x <= c and b <= y <= d for a, b, c, d in getattr(V, 'NO_PLANT', []))


for yy in range(120, 1060, 36):
    for xs_ in range(2030, 3480, 7):
        hh = V.COFFEE[0] + V.COFFEE[1] * yy
        Xp, Yp = plan(xs_, yy, hh)
        if free(Xp, Yp, b_lane, 2.4) and not no_plant(xs_, yy):
            G.box((40, 100, 60), Xp - 0.14, Xp + 0.14, Yp - 0.45, Yp + 0.45, hh - 0.2, hh + 1.0)
# trees: forest on the hill and beyond the coffee, scattered elsewhere
TREE_G, TREE_D = (66, 116, 62), (52, 96, 56)


def tree(x, y, r=1.7, col=TREE_G, h=None):
    if no_plant(x, y):
        return
    h = h_ground(x, y) if h is None else h
    Xp, Yp = plan(x, y, h)
    G.box((96, 70, 52), Xp - .15, Xp + .15, Yp - .15, Yp + .15, h, h + 2.6)
    G.sphere(col, (Xp, Yp, h + 2.6 + r * 0.8), r, 0.85, 6)


climb_tree = cKDTree(np.array([q[:2] for q in climb_samples]))
for _ in range(700):
    x = rng.uniform(SX0, SX1); y = rng.uniform(-1700, -420)
    if 400 < x < 1650 and y > -900:
        continue
    h = h_ground(x, y); Xp, Yp = plan(x, y, h)
    if climb_tree.query([Xp, Yp])[0] < 8 or not free(Xp, Yp):
        continue
    tree(x, y, rng.uniform(1.6, 2.6), TREE_D if rng.random() < .5 else TREE_G, h)
for _ in range(90):   # shade trees in the coffee
    x = rng.uniform(2050, 3450); y = rng.uniform(100, 1000); h = h_ground(x, y); Xp, Yp = plan(x, y, h)
    if free(Xp, Yp, b_lane, 3.5):
        tree(x, y, rng.uniform(2.0, 3.0), TREE_D, h)
for (x, y) in [(800, 380), (1180, 380), (2350, 520), (-1300, 860), (-1200, 960), (-700, 840), (-600, 870), (-1050, 1360), (-400, 1320),
               (-1100, 560), (-1300, 520), (1150, 2560), (1200, 2700), (1280, 2620), (1700, 2690), (300, 1640), (-200, 1620), (2500, 1650), (3000, 1620)]:
    tree(x, y, 2.6 if (x, y) == (2350, 520) else 1.8)
# draft 2 detail: yard walls and trees (village_data.YARD_WALLS, DETAIL_TREES)
AWN = [(214, 80, 70), (230, 170, 60), (70, 140, 170), (120, 170, 80), (200, 110, 160)]
for i, (sx_, sy_) in enumerate(getattr(V, 'MARKET_STALLS', [])):
    h = h_ground(sx_, sy_); Xp, Yp = plan(sx_, sy_, h)
    G.box((150, 110, 80), Xp - 1.0, Xp + 1.0, Yp, Yp + 1.4, h, h + 1.0)
    G.box(AWN[i % len(AWN)], Xp - 1.2, Xp + 1.2, Yp - 0.3, Yp + 1.6, h + 2.0, h + 2.2)
if hasattr(V, 'CEMETERY'):
    cx0, cy0, cx1, cy1 = V.CEMETERY['rect']; csx, csy = V.CEMETERY['step']
    for yy in range(cy0 + 20, cy1 - 10, csy):
        for xs_ in range(cx0 + 20, cx1 - 15, csx):
            if 2290 < xs_ < 2400 and yy > -270:
                continue   # chapel and gate
            h = h_ground(xs_, yy); Xp, Yp = plan(xs_, yy, h)
            G.box((236, 236, 230), Xp - 0.35, Xp + 0.35, Yp - 0.6, Yp + 0.6, h, h + 0.5)
            G.box((236, 236, 230), Xp - 0.06, Xp + 0.06, Yp + 0.5, Yp + 0.62, h, h + 1.2)
            G.box((236, 236, 230), Xp - 0.3, Xp + 0.3, Yp + 0.5, Yp + 0.62, h + 0.8, h + 0.92)
for (hx, hy) in getattr(V, 'COURT_HOOPS', []):
    h = h_ground(hx, hy); Xp, Yp = plan(hx, hy, h)
    G.box((60, 60, 60), Xp - 0.08, Xp + 0.08, Yp - 0.08, Yp + 0.08, h, h + 3.0)
    G.box((240, 240, 240), Xp - 0.6, Xp + 0.6, Yp - 0.05, Yp + 0.05, h + 2.8, h + 3.6)
all_lane = cKDTree(np.concatenate([_lane_pts, np.array([q[:2] for q in climb_samples])]))
FIELD_COL = dict(milpa=(176, 168, 72), coffee=(40, 100, 60))
for fr in getattr(V, 'FIELD_ROWS', []):
    fx0, fy0, fx1, fy1 = fr['rect']; sx, sy = fr['step']
    for yy in range(fy0, fy1, sy):
        for xs_ in range(fx0, fx1, sx):
            h = h_ground(xs_, yy); Xp, Yp = plan(xs_, yy, h)
            if no_plant(xs_, yy) or not free(Xp, Yp, all_lane, 2.6):
                continue
            # organic edges and plots (fade, not stop): ragged border, field paths between plots
            edge = min(xs_ - fx0, fx1 - xs_, (yy - fy0) * 2, (fy1 - yy) * 2)
            if edge < 50 + 45 * math.sin(xs_ / 97.0 + yy / 61.0) + 30 * math.sin(yy / 43.0 - xs_ / 131.0):
                continue
            if fr['kind'] == 'milpa' and (xs_ - fx0) % 330 < 16 + 8 * math.sin(yy / 50.0):
                continue
            if fr['kind'] == 'orchard':
                tree(xs_, yy, 1.2, TREE_G, h)
            elif fr['kind'] == 'milpa':
                G.box(FIELD_COL['milpa'], Xp - 0.22, Xp + 0.22, Yp - 0.3, Yp + 0.3, h - 0.1, h + 1.6)
            else:
                G.box(FIELD_COL['coffee'], Xp - 0.14, Xp + 0.14, Yp - 0.45, Yp + 0.45, h - 0.2, h + 1.0)
for wl in getattr(V, 'YARD_WALLS', []) + getattr(V, 'YARD_WALLS_D2', []):
    for (xa, ya), (xb, yb_) in zip(wl[:-1], wl[1:]):
        n = max(1, int(math.hypot((xb - xa) / 26, (yb_ - ya) / 13)))
        for k in range(n):
            x = xa + (xb - xa) * (k + 0.5) / n; y = ya + (yb_ - ya) * (k + 0.5) / n
            h = h_ground(x, y); Xp, Yp = plan(x, y, h)
            G.box((206, 192, 170), Xp - 0.55, Xp + 0.55, Yp - 0.55, Yp + 0.55, h - 0.5, h + 1.8)
for (x, y, r) in getattr(V, 'DETAIL_TREES', []) + getattr(V, 'RIVER_E_TREES', []):
    tree(x, y, r, TREE_G if r < 2.4 else TREE_D)
LABELS.append(('old liquidambar', 2350, 520 - 26 * 8, 8, 'tag'))
# climbing lane: houses on the left of each flight, stream on the right wall, houses up the side lanes
for f in range(C['flights']):
    s0 = f * (C['steps'] * C['tread'] + C['land']) + 1.0
    zf = C['foot_h'] + f * C['steps'] * C['riser']
    if f in (C['side_after'][0] + 1, C['side_after'][1] + 1):
        continue
    c0 = foot + DUP * (s0 + 2.0) - RIGHT * (C['w'] / 2 + 4.0)
    col = V.HOUSE_COLS[(f * 5 + 3) % len(V.HOUSE_COLS)]; st = 1 + (f % 3)
    G.box(col, c0[0] - 3.5, c0[0] + 3.5, c0[1] - 2.6, c0[1] + 2.6, zf - 4, zf + 3.5 * st, ang=-a_, c=c0)
    G.box(ROOF, c0[0] - 3.7, c0[0] + 3.7, c0[1] - 2.8, c0[1] + 2.8, zf + 3.5 * st, zf + 3.5 * st + 0.4, ang=-a_, c=c0)
wall_s = np.array([q[:2] for q in climb_samples]); wall_h = np.array([q[2] for q in climb_samples])
for i in range(0, len(wall_s), 6):
    p = wall_s[i] + RIGHT * (C['w'] / 2 + 0.55)
    G.box((150, 142, 130), p[0] - 0.55, p[0] + 0.55, p[1] - 0.6, p[1] + 0.6, wall_h[i] - 4, wall_h[i] + 0.45, ang=-a_, c=p)
    G.box((70, 140, 205), p[0] - 0.25, p[0] + 0.25, p[1] - 0.6, p[1] + 0.6, wall_h[i] + 0.45, wall_h[i] + 0.5, ang=-a_, c=p)
for (p, h) in climb_sides:
    for k in range(3):
        c0 = p - RIGHT * (6 + 7.5 * k) + DUP * 5.5
        col = V.HOUSE_COLS[(k * 3 + int(h)) % len(V.HOUSE_COLS)]
        G.box(col, c0[0] - 3.2, c0[0] + 3.2, c0[1] - 3.0, c0[1] + 3.0, h - 3, h + 3.5 * (1 + k % 2), ang=-a_, c=c0)
        G.box(ROOF, c0[0] - 3.4, c0[0] + 3.4, c0[1] - 3.2, c0[1] + 3.2, h + 3.5 * (1 + k % 2), h + 3.5 * (1 + k % 2) + 0.4, ang=-a_, c=c0)
sx, sy = screen(*(climb_sides[0][0] - RIGHT * C['side_len']), climb_sides[0][1])
LABELS.append(('side lane 1, +%.1f m' % climb_sides[0][1], sx, sy - 30, climb_sides[0][1], 'tag'))
sx, sy = screen(*(climb_sides[1][0] - RIGHT * C['side_len']), climb_sides[1][1])
LABELS.append(('side lane 2, +%.1f m' % climb_sides[1][1], sx, sy - 30, climb_sides[1][1], 'tag'))
LABELS.append(('climbing lane top +%.1f m' % CLIMB_TOP[1], top_scr[0], top_scr[1] - 30, CLIMB_TOP[1], 'tag'))
# open lots: pale yellow pads
for o, lp in zip(V.OPEN_LOTS, lotP):
    hh = max(h_ground(*o['poly'][0]), -10)
    G.poly((236, 214, 110), lp, hh + 0.06)
    cx = sum(p[0] for p in o['poly']) / 4; cy = sum(p[1] for p in o['poly']) / 4
    LABELS.append((o['id'], cx, cy, hh, 'lot'))
# beyond arrows (orange, flat on the ground)
for bo in V.BEYOND:
    x, y = bo['at']; h = bo['h'] if bo['h'] is not None else h_ground(x, y)
    P = np.array(plan(x, y, h)); dv = np.array([bo['dir'][0], -bo['dir'][1]], float); dv /= np.linalg.norm(dv); nv = np.array([-dv[1], dv[0]])
    tail = P - dv * 8
    G.poly((240, 130, 40), [tuple(tail + nv * 1.2), tuple(P + nv * 1.2), tuple(P + nv * 3), tuple(P + dv * 4), tuple(P - nv * 3), tuple(P - nv * 1.2), tuple(tail - nv * 1.2)], h + 0.15)
    LABELS.append((bo['label'], x, y, h, 'beyond'))
# finding pins (red posts)
for (n, (x, y), h, txt) in V.FINDINGS:
    h = h_ground(x, y) if h is None else h
    Xp, Yp = plan(x, y, h)
    G.cyl((220, 40, 40), (Xp, Yp), 0.3, h, h + 4, 8); G.sphere((220, 40, 40), (Xp, Yp, h + 4.6), 0.9, 1.0, 6)
    LABELS.append((str(n), x, y - 26 * 4.6, h + 4.6, 'finding'))
G.build()

# ------------------------------------------------------------------ cameras, light, render
sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 4.5; sd.angle = math.radians(2)
sun = bpy.data.objects.new('sun', sd); scn.collection.objects.link(sun)
sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('sky'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.68, 0.85, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
scn.world = w
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
scn.view_settings.view_transform = 'Standard'
cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_end = 3000
cam = bpy.data.objects.new('cam', cd); scn.collection.objects.link(cam); scn.camera = cam

terrX = (X[0], X[-1]); terrY = (Y[0], Y[-1])


def game_view():
    root.scale = (1, K, K)
    cd.ortho_scale = (SX1 - SX0) / 26
    cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
    up = Vector((0, math.sin(TH), math.cos(TH))); fwd = Vector((0, math.cos(TH), -math.sin(TH)))
    cam.location = Vector(((SX0 + SX1) / 2 / 26, 0, 0)) + up * (-((SY0 + SY1) / 2) / 26.0) - fwd * 900
    scn.render.resolution_x, scn.render.resolution_y = int((SX1 - SX0) * SCALE), int((SY1 - SY0) * SCALE)


TOP = dict(x0=SX0 / 26, x1=SX1 / 26, y0=plan(0, 3150, V.PLAIN)[1], y1=plan(0, -1700, 18)[1])


def top_view():
    root.scale = (1, 1, 1)
    cd.ortho_scale = TOP['x1'] - TOP['x0']
    cam.rotation_euler = (0, 0, 0)
    cam.location = ((TOP['x0'] + TOP['x1']) / 2, (TOP['y0'] + TOP['y1']) / 2, 400)
    scn.render.resolution_x = int((TOP['x1'] - TOP['x0']) * TOP_PPM); scn.render.resolution_y = int((TOP['y1'] - TOP['y0']) * TOP_PPM)


game_view()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'village.blend'))
json.dump(dict(game=dict(window=[SX0, SY0, SX1, SY1], scale=SCALE), top=dict(TOP, ppm=TOP_PPM),
               labels=LABELS, areas=V.AREAS, findings=[(n, list(p), h, t) for n, p, h, t in V.FINDINGS],
               lots=[dict(id=o['id'], note=o['note'], poly=o['poly'], area=o['area']) for o in V.OPEN_LOTS],
               climb=dict(foot=list(C['foot']), top=list(top_scr), top_h=CLIMB_TOP[1], sides=[[*screen(*(p - RIGHT * C['side_len']), h), h] for p, h in climb_sides])),
          open(OUT / 'village-labels.json', 'w'), indent=1)
if 'game' in VIEWS:
    scn.render.filepath = str(OUT / 'village-game.png'); bpy.ops.render.render(write_still=True)
if 'top' in VIEWS:
    top_view(); scn.render.filepath = str(OUT / 'village-top.png'); bpy.ops.render.render(write_still=True)
print('done', 'climb top', top_scr, CLIMB_TOP[1])
