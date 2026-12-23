"""Shared kit for Blender game-camera area guides (market_blender.py, riverside_blender.py).

Plan metres X east, Y north, h up (square = 0). Screen px (1x, square canvas): x = 26 X, y = -13 Y - 26 h.
Camera: orthographic, pitch atan(0.5), 26 px/m at 1x, sun from the upper left (same as the village model and
the climbing lane guides). Geometry is batched into one mesh per colour. Every box is inset a few mm because
coincident faces render black in Cycles.
"""
import json
import math

import bpy
import bmesh  # noqa: F401  (import after bpy)
import numpy as np
from mathutils import Vector

TH = math.atan(0.5); K = 1 / math.cos(TH)

COL = dict(pave=(204, 194, 176), pave2=(188, 178, 160), yard=(176, 152, 116), grass=(112, 142, 80), garden=(124, 150, 86),
           path=(184, 160, 120), stone=(156, 146, 132), cap=(196, 188, 172), roof=(178, 88, 58), flat=(200, 192, 178),
           tin=(150, 150, 146), door=(86, 56, 40), win=(52, 44, 44), wood=(132, 96, 64), water=(70, 140, 205),
           step=(198, 186, 166), riser=(132, 120, 106), trunk=(96, 70, 52), leaf=(66, 116, 62), leaf2=(84, 130, 66),
           person=(236, 236, 240), tank=(60, 90, 140), iron=(50, 50, 54), gravel=(150, 146, 128), milpa=(176, 168, 72))
HOUSE = [(230, 214, 190), (214, 150, 120), (120, 170, 160), (226, 196, 120), (200, 120, 140), (150, 160, 200),
         (236, 236, 228), (200, 170, 130), (170, 110, 150), (226, 170, 110)]
RAW = [(196, 170, 140), (182, 160, 132), (170, 166, 158), (206, 186, 156)]       # adobe, raw block, lime-washed (fade)
LONA = [(214, 80, 70), (230, 170, 60), (70, 140, 170), (120, 170, 80), (200, 110, 160), (236, 120, 60), (90, 110, 190)]
BOXF = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def scr(X, Y, h):
    return (26.0 * X, -13.0 * Y - 26.0 * h)


def plan(x, y, h):
    return (x / 26.0, -(y + 26.0 * h) / 13.0)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scn = bpy.context.scene
        self.root = bpy.data.objects.new('GAME_SCALE', None); self.scn.collection.objects.link(self.root)
        self.mats, self.parts, self.n, self.marks = {}, {}, 0, {}

    # ---------------------------------------------------------------- primitives
    def mat(self, col):
        key = 'c%d_%d_%d' % tuple(int(c) for c in col)
        if key not in self.mats:
            m = bpy.data.materials.new(key); m.use_nodes = True
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in col], 1); b.inputs['Roughness'].default_value = 1
            self.mats[key] = m
        return self.mats[key]

    def add(self, col, verts, faces):
        v, f = self.parts.setdefault(tuple(int(c) for c in col), ([], []))
        o = len(v); v.extend(verts); f.extend([[i + o for i in fc] for fc in faces])

    def quad_box(self, col, pts, z0, z1):
        """pts: 4 plan corners in order."""
        self.n += 1; e = 0.002 * (1 + self.n % 4)
        cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
        pts = [(x + (cx - x) * e, y + (cy - y) * e) for x, y in pts]
        self.add(col, [(x, y, z0 + e) for x, y in pts] + [(x, y, z1 - e) for x, y in pts], BOXF)

    def box(self, col, X0, X1, Y0, Y1, z0, z1):
        self.quad_box(col, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], z0, z1)

    def lbox(self, col, P, u0, u1, v0, v1, z0, z1):
        self.quad_box(col, [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], z0, z1)

    def gable(self, col, P, u0, u1, v0, v1, z, rise, o=0.35):
        vm = (v0 + v1) / 2
        a, b = P(u0 - o, v0 - o), P(u1 + o, v0 - o); c, d = P(u1 + o, vm), P(u0 - o, vm); e_, f_ = P(u1 + o, v1 + o), P(u0 - o, v1 + o)
        self.add(col, [(*a, z), (*b, z), (*c, z + rise), (*d, z + rise), (*e_, z), (*f_, z)], [[0, 1, 2, 3], [3, 2, 4, 5], [0, 3, 5], [1, 4, 2]])

    def sphere(self, col, c, r, sz=0.85, n=8):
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

    def cyl(self, col, c, r, z0, z1, n=12):
        v = [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n), z) for z in (z0, z1) for k in range(n)]
        self.add(col, v, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))])

    def mark(self, name, X, Y, h):
        self.marks[name] = scr(X, Y, h)

    # ---------------------------------------------------------------- composites
    def wall_run(self, X0, Y0, X1, Y1, z_top, z_bot, w=0.5, cap=True, par=0.0, col=None):
        L = math.hypot(X1 - X0, Y1 - Y0); U = ((X1 - X0) / L, (Y1 - Y0) / L); N = (-U[1], U[0])
        p = lambda a, b: (X0 + U[0] * a + N[0] * b, Y0 + U[1] * a + N[1] * b)  # noqa: E731
        self.quad_box(col or COL['stone'], [p(0, -w / 2), p(L, -w / 2), p(L, w / 2), p(0, w / 2)], z_bot, z_top + par)
        if cap:
            self.quad_box(COL['cap'], [p(-0.05, -w / 2 - 0.08), p(L + 0.05, -w / 2 - 0.08), p(L + 0.05, w / 2 + 0.08), p(-0.05, w / 2 + 0.08)],
                          z_top + par, z_top + par + 0.12)

    def house(self, O, F, w, depth, base, height, col, roof='gable', shop=False, door_u=None, sink=6):
        """O: front centre (plan), F: unit vector out of the front. Returns the local frame P(u, v)."""
        U = np.array([-F[1], F[0]]); P = frame(O, U, F); hw = w / 2
        self.lbox(col, P, -hw, hw, 0, depth, base - sink, base + height)
        top = base + height
        if roof == 'gable':
            self.gable(COL['roof'], P, -hw, hw, 0, depth, top, 1.3 if depth < 10 else 1.8, 0.35)
        elif roof == 'tin':
            self.gable(COL['tin'], P, -hw, hw, 0, depth, top, 0.45, 0.25)
        else:
            self.lbox(COL['flat'], P, -hw, hw, 0, depth, top, top + 0.2)
            self.lbox(COL['cap'], P, -hw, hw, 0, 0.25, top + 0.2, top + 0.7)
        du = -w * 0.22 if door_u is None else door_u
        self.lbox(COL['door'], P, du - 0.5, du + 0.5, -0.06, 0.01, base, base + 2.2)
        for fl in range(4):
            if 1.0 + fl * 3.0 + 1.2 > height - 0.3:
                break
            for wu in ((w * 0.22,) if fl == 0 else (-w * 0.22, w * 0.22)):
                if abs(wu - du) < 1.0:
                    continue
                z0 = base + 1.0 + fl * 3.0
                self.lbox(COL['win'], P, wu - 0.45, wu + 0.45, -0.06, 0.01, z0, z0 + 1.2)
        if shop:
            self.lbox((226, 150, 70), P, du - 1.0, du + 1.9, -1.0, 0.0, base + 2.5, base + 2.7)
        return P

    def tree(self, X, Y, h, r=1.8, col=None, trunk=2.4):
        self.cyl(COL['trunk'], (X, Y), 0.18 + 0.04 * r, h, h + trunk, 6)
        self.sphere(col or (COL['leaf'] if r > 1.7 else COL['leaf2']), (X, Y, h + trunk + r * 0.8), r)

    def person(self, X, Y, h):
        self.cyl(COL['person'], (X, Y), 0.25, h, h + 1.4, 8); self.sphere(COL['person'], (X, Y, h + 1.55), 0.17, 1.0, 6)

    def terrain(self, ground, colour, X0, X1, Y0, Y1, res=0.2, steep_dz=0.5, steep_col=None):
        """Height field mesh. ground(GX, GY) -> heights (vectorised); colour(X, Y, h) -> RGB per face."""
        gx = np.arange(X0, X1, res); gy = np.arange(Y0, Y1, res)
        GX, GY = np.meshgrid(gx, gy); H = ground(GX, GY)
        ny, nx = H.shape
        verts = np.c_[GX.ravel(), GY.ravel(), H.ravel()]
        ii = np.arange(ny * nx).reshape(ny, nx)
        faces = np.stack([ii[:-1, :-1], ii[:-1, 1:], ii[1:, 1:], ii[1:, :-1]], -1).reshape(-1, 4)
        cx = (GX[:-1, :-1] + res / 2).ravel(); cy = (GY[:-1, :-1] + res / 2).ravel()
        hq = np.stack([H[:-1, :-1], H[:-1, 1:], H[1:, 1:], H[1:, :-1]], -1).reshape(-1, 4)
        fcol = np.asarray(colour(cx, cy, hq.mean(1)), float)
        fcol[(hq.max(1) - hq.min(1)) > steep_dz] = steep_col or COL['stone']
        fcol *= (0.96 + 0.08 * np.random.default_rng(3).random((len(fcol), 1)))
        me = bpy.data.meshes.new('terrain')
        me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
        me.loops.add(len(faces) * 4); me.loops.foreach_set('vertex_index', faces.ravel())
        me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, len(faces) * 4, 4))
        me.polygons.foreach_set('loop_total', np.full(len(faces), 4))
        me.update(); me.validate()
        ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', np.repeat(np.c_[(fcol / 255) ** 2.2, np.ones(len(fcol))], 4, axis=0).ravel())
        o = bpy.data.objects.new('terrain', me); self.scn.collection.objects.link(o); o.parent = self.root
        mt = bpy.data.materials.new('terrain'); mt.use_nodes = True
        bs = mt.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 1.0
        vc = mt.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'col'; mt.node_tree.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
        o.data.materials.append(mt)

    # ---------------------------------------------------------------- render
    def render(self, out, name, window, scale=2.0, samples=20):
        self.objects(self.parts)
        self.stage(window, scale, samples)
        self.scn.render.filepath = str(out / f'{name}-model-2x.png')
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{name}.blend'))
        json.dump(dict(window=list(window), scale=scale, marks=self.marks), open(out / f'{name}-marks.json', 'w'), indent=1)
        bpy.ops.render.render(write_still=True)

    def objects(self, parts):
        """One mesh object per colour of parts; returns them."""
        out = []
        for col, (v, f) in parts.items():
            me = bpy.data.meshes.new('m'); me.from_pydata(v, [], f); me.update()
            o = bpy.data.objects.new('m', me); self.scn.collection.objects.link(o); o.parent = self.root
            o.data.materials.append(self.mat(col)); out.append(o)
        return out

    def stage(self, window, scale, samples):
        """Sun, sky, render settings and the game camera over window."""
        scn = self.scn
        sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 4.5; sd.angle = math.radians(2)
        sun = bpy.data.objects.new('sun', sd); scn.collection.objects.link(sun)
        sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat('Z', 'Y').to_euler()
        w = bpy.data.worlds.new('sky'); w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.68, 0.85, 1)
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
        scn.world = w
        scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = samples; scn.cycles.use_denoising = True
        scn.view_settings.view_transform = 'Standard'
        self.root.scale = (1, K, K)
        SX0, SY0, SX1, SY1 = window
        cd = bpy.data.cameras.new('game_camera'); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'; cd.clip_end = 3000
        cd.ortho_scale = (SX1 - SX0) / 26
        cam = bpy.data.objects.new('game_camera', cd); scn.collection.objects.link(cam); scn.camera = cam
        cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
        up = Vector((0, math.sin(TH), math.cos(TH))); fwd = Vector((0, math.cos(TH), -math.sin(TH)))
        cam.location = Vector(((SX0 + SX1) / 2 / 26, 0, 0)) + up * (-((SY0 + SY1) / 2) / 26.0) - fwd * 900
        scn.render.resolution_x, scn.render.resolution_y = int((SX1 - SX0) * scale), int((SY1 - SY0) * scale)


def frame(O, U, F):
    """Local frame: O origin (plan), U unit along the front, F unit pointing OUT of the front. P(u, v): v goes inward."""
    O, U, F = map(np.asarray, (O, U, F))
    return lambda u, v: tuple(O + U * u - F * v)
