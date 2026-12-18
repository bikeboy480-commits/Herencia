"""Climbing lane, lane + wall only (Blender). python tools/art/climbing_lane_straight_blender.py [--samples=N] OUTDIR

One STRAIGHT stepped lane (it only looks bent from the game angle): flights of steps with short flat
landings, heading up the hill and to the right in plan. Stream channel along the right edge (small
cascades at every step), stone retaining wall on the right holding the lane up, hillside below it. No houses.
Same camera and scale as climbing_lane_blender.py: orthographic, depth half, 52 px/m at 2x.
"""
import math
import sys
from pathlib import Path


import bpy
import bmesh
import numpy as np
from mathutils import Vector

OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
W_PX, H_PX, PPM = int(next((x.split("=")[1] for x in sys.argv if x.startswith("--wpx=")), 2048)), 2176, 52
W_M, H_M = W_PX / PPM, H_PX / PPM
TH = math.atan(0.5); K = 1 / math.cos(TH)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
root = bpy.data.objects.new("GAME_SCALE", None); scn.collection.objects.link(root); root.scale = (1, K, K)

HOUSE = [(230, 214, 190), (214, 150, 120), (120, 170, 160), (226, 196, 120), (200, 120, 140), (150, 160, 200),
         (236, 236, 228), (200, 170, 130), (170, 110, 150), (226, 170, 110)]
C = dict(roof=(178, 88, 58), door=(86, 56, 40), win=(52, 44, 44), awning=(226, 150, 70), step=(196, 184, 166), riser=(132, 120, 106), land=(180, 170, 152), curb=(214, 206, 188),
         wall=(150, 142, 130), wallcap=(190, 182, 168), water=(70, 140, 205), hill=(112, 140, 78),
         ground=(176, 150, 112))
MATS = {}


def mat(name):
    if isinstance(name, tuple):
        C.setdefault(str(name), name); name = str(name)
    if name not in MATS:
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in C[name]], 1)
        b.inputs["Roughness"].default_value = 1.0
        MATS[name] = m
    return MATS[name]


N_ = [0]


def obox(name, c, heading, lat, along, z0, z1, col):
    """Box centred at plan point c, rotated so its 'along' axis follows heading (deg from north toward east)."""
    N_[0] += 1
    e = 0.002 * (1 + N_[0] % 4)      # tiny inset: Cycles renders coincident faces black
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object; o.name = name
    o.scale = (lat - 2 * e, along - 2 * e, z1 - z0)
    o.location = (c[0], c[1], (z0 + z1) / 2)
    o.rotation_euler = (0, 0, -math.radians(heading))
    o.data.materials.append(mat(col)); o.parent = root
    return o


# ------------------------------------------------------------------ the lane
HEAD = float(next((x.split("=")[1] for x in sys.argv if x.startswith("--head=")), 30))  # straight, up and to the right
LANE_W = 3.6
T, R = 0.45, 0.17                 # tread, riser
FLIGHTS, STEPS, LAND = 9, 8, 1.6
SIDE_AFTER, SIDE_W = (2, 5), 3.6   # side lanes branch left from the landings a third and two thirds up
SIDES = []                         # (s0, s1, z) of each side-lane landing
CH_W, WALL_W, PAR_H, DROP = 0.0, 1.1, 0.45, 3.5   # parapet above the lane, wall drop to the hillside
a = math.radians(HEAD)
D = np.array([math.sin(a), math.cos(a)])         # up the lane
RT = np.array([math.cos(a), -math.sin(a)])       # to the right
START = np.array([float(next((x.split("=")[1] for x in sys.argv if x.startswith("--startx=")), 8)),
                  float(next((x.split("=")[1] for x in sys.argv if x.startswith("--starty=")), 4.0))])

off_ch = LANE_W / 2 + CH_W / 2
off_wall = LANE_W / 2 + CH_W + WALL_W / 2
off_curb = -(LANE_W / 2 + 0.15)
s = 0.0                            # distance along the lane
z = 0.0
profile = []                       # (s, z) for the ground


def piece(tag, s0, s1, top):
    c = START + D * (s0 + s1) / 2
    ln = s1 - s0
    obox(tag, c, HEAD, LANE_W, ln, -2, top, "land" if tag.startswith("land") else "step")
    obox(tag + "_wall", c + RT * off_wall, HEAD, WALL_W, ln, -8, top + PAR_H, "wall")
    # stream runs in a channel along the top of the wall, between two cap stones
    for side in (-1, 1):
        obox(tag + "_cap", c + RT * (off_wall + side * 0.4), HEAD, 0.3, ln, top + PAR_H, top + PAR_H + 0.12, "wallcap")
    obox(tag + "_water", c + RT * off_wall, HEAD, 0.5, ln, top + PAR_H, top + PAR_H + 0.05, "water")
    if not any(abs(s0 - a) < 1e-6 for a, _, _ in SIDES):        # no left curb where a side lane opens
        obox(tag + "_curb", c + RT * off_curb, HEAD, 0.3, ln, -2, top + 0.25, "curb")


piece("land_0", -4.0, 0.0, 0.0)                                  # foot of the lane
profile.append((-4.0, 0.0))
for f in range(FLIGHTS):
    for k in range(STEPS):
        top = z + (k + 1) * R
        piece(f"step_{f}_{k}", s + k * T, s + (k + 1) * T, top)
        # riser face strip (darker nosing) so every step reads
        c = START + D * (s + k * T + 0.03)
        obox(f"nose_{f}_{k}", c, HEAD, LANE_W, 0.08, top - R, top + 0.005, "riser")
    s += STEPS * T; z += STEPS * R
    profile.append((s, z))
    ln = LAND if f < FLIGHTS - 1 else 12.0                       # top: runs on out of the picture
    if f in SIDE_AFTER:
        ln = SIDE_W
        SIDES.append((s, s + ln, z))
    piece(f"land_{f + 1}", s, s + ln, z)
    s += ln
    profile.append((s, z))
TOP_S, TOP_Z = s, z

# side lanes: flat cobbled streets running off to the left (up-left on screen), level with their landing
SIDE_HEAD = HEAD - 90
SIDE_LEN = 30.0
for n, (s0, s1, sz) in enumerate(SIDES):
    o = START + D * (s0 + s1) / 2 - RT * (LANE_W / 2 + 0.3)     # where it leaves the lane (past the curb)
    c = o - RT * SIDE_LEN / 2
    obox(f"side_{n}", c, SIDE_HEAD, SIDE_W, SIDE_LEN, -2, sz, "land")
    obox(f"side_{n}_mouth", START + D * (s0 + s1) / 2 - RT * (LANE_W / 2 + 0.15), HEAD, 0.32, SIDE_W, -2, sz, "land")
    for side in (-1, 1):   # curbs along both edges
        obox(f"side_{n}_curb", c + D * side * (SIDE_W / 2 + 0.15), SIDE_HEAD, 0.3, SIDE_LEN, -2, sz + 0.2, "curb")

# ------------------------------------------------------------------ ground (plain), left low, right up behind the wall
def lane_z(sv):
    sv = float(np.clip(sv, -4.0, TOP_S))
    if sv <= 0: return 0.0
    ss = 0.0; zz = 0.0
    for f in range(FLIGHTS):
        fl = STEPS * T
        if sv <= ss + fl:
            return zz + math.ceil((sv - ss) / T - 1e-6) * R
        ss += fl; zz += STEPS * R
        ln = LAND if f < FLIGHTS - 1 else 12.0
        if f in SIDE_AFTER: ln = SIDE_W
        if sv <= ss + ln: return zz
        ss += ln
    return zz


PS = np.array([p[0] for p in profile]); PZ = np.array([p[1] for p in profile])


def smooth_z(sv):
    """Ground follows the lane's average slope (no stair steps in the terrain)."""
    if sv > TOP_S:
        return TOP_Z + 0.25 * (sv - TOP_S)
    return float(np.interp(sv, PS, PZ))


me = bpy.data.meshes.new("ground"); bm = bmesh.new()
NX, NY = 90, 110
X0, X1, Y0, Y1 = -1.0, W_M + 1, -20.0, 80.0
verts = []
for j in range(NY + 1):
    row = []
    for i in range(NX + 1):
        p = np.array([X0 + (X1 - X0) * i / NX, Y0 + (Y1 - Y0) * j / NY])
        q = p - START
        sv, lat = float(q @ D), float(q @ RT)
        lz = smooth_z(sv)
        if lat > off_wall:                 # right: hillside falling away below the wall
            hz = lz - DROP - 0.12 * (lat - off_wall)
        elif lat < -(LANE_W / 2 + 0.3):    # left: ground just below lane level (houses later)
            hz = lz - 0.25
        else:                              # under the lane: keep the ground out of the steps
            hz = lz - 2.0
        row.append(bm.verts.new((p[0], p[1], hz)))
    verts.append(row)
for j in range(NY):
    for i in range(NX):
        bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
bm.to_mesh(me)
g = bpy.data.objects.new("ground", me); scn.collection.objects.link(g); g.parent = root
g.data.materials.append(mat("ground")); g.data.materials.append(mat("hill"))
for poly in g.data.polygons:
    poly.use_smooth = True
for poly in g.data.polygons:      # right side green, left side bare earth
    cx = sum(g.data.vertices[v].co.x for v in poly.vertices) / 4
    cy = sum(g.data.vertices[v].co.y for v in poly.vertices) / 4
    poly.material_index = 1 if float((np.array([cx, cy]) - START) @ RT) > off_wall else 0

# ------------------------------------------------------------------ houses (blocks only: size, placement, facing)
def lmesh(name, O, F, quads, col):
    """Mesh from local (u, v, z) faces: u along the front, v into the house (away from F), z up; O = front centre."""
    U = np.array([-F[1], F[0]])
    me = bpy.data.meshes.new(name); bm = bmesh.new(); cache = {}

    def V(p):
        if p not in cache:
            xy = O + U * p[0] - F * p[1]
            cache[p] = bm.verts.new((float(xy[0]), float(xy[1]), p[2]))
        return cache[p]
    for q in quads:
        bm.faces.new([V(p) for p in q])
    bm.normal_update(); bm.to_mesh(me)
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); o.parent = root
    o.data.materials.append(mat(col))
    return o


def lbox(name, O, F, u0, u1, v0, v1, z0, z1, col):
    P = lambda u, v, z: (u, v, z)  # noqa: E731
    a, b, c, d = P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)
    e, f, g, h = P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)
    return lmesh(name, O, F, [(a, b, f, e), (b, c, g, f), (c, d, h, g), (d, a, e, h), (e, f, g, h), (a, d, c, b)], col)


def house(name, O, F, w, depth, base, height, col, shop=False, floors=None):
    hw = w / 2
    lbox(name, O, F, -hw, hw, 0, depth, base - 6, base + height, col)
    # gable roof, ridge parallel to the front, eaves overhang
    r0, r1, zr, rise = -0.4, depth + 0.3, base + height, 1.3
    m = depth / 2
    q = [((-hw - .3, r0, zr), (hw + .3, r0, zr), (hw + .3, m, zr + rise), (-hw - .3, m, zr + rise)),
         ((hw + .3, r1, zr), (-hw - .3, r1, zr), (-hw - .3, m, zr + rise), (hw + .3, m, zr + rise)),
         ((-hw - .3, r0, zr), (-hw - .3, m, zr + rise), (-hw - .3, r1, zr)),
         ((hw + .3, r0, zr), (hw + .3, r1, zr), (hw + .3, m, zr + rise))]
    lmesh(name + "_roof", O, F, q, "roof")
    du = -w * 0.22
    lbox(name + "_door", O, F, du - 0.5, du + 0.5, -0.06, 0.01, base, base + 2.2, "door")
    n = floors or 4
    for fl in range(n):
        if 1.0 + fl * 3.0 + 1.2 > height - 0.3:      # window must fit under the eaves
            break
        for wu in ((w * 0.22,) if fl == 0 else (-w * 0.22, w * 0.22)):
            z0 = base + 1.0 + fl * 3.0
            lbox(name + f"_win{fl}", O, F, wu - 0.45, wu + 0.45, -0.06, 0.01, z0, z0 + 1.2, "win")
    if shop:
        lbox(name + "_awning", O, F, du - 1.0, du + 1.9, -1.0, 0.0, base + 2.5, base + 2.7, "awning")


# facing the main walk (left side, fronts toward the lane): (s centre, width, height, shop)
FRONT = LANE_W / 2 + 0.7
MAIN = [(1.0, 4.4, 3.4, True), (5.7, 4.6, 6.2, False), (10.9, 5.4, 8.6, False),
        (20.0, 3.8, 3.4, False), (24.6, 5.0, 6.4, True), (29.3, 4.0, 5.0, False),
        (37.7, 4.0, 6.2, False), (42.0, 4.2, 3.6, True), (46.6, 4.6, 7.0, False)]
for n, (sc, w, h, shop) in enumerate(MAIN):
    O = START + D * sc - RT * FRONT
    house(f"main_{n}", O, RT, w, 6.0, lane_z(sc) - 0.1, h, HOUSE[n % len(HOUSE)], shop)
# along the side lanes (uphill side, fronts facing down onto the lane): (distance along the side lane, width, height, shop)
SIDE_HOUSES = [[(10.0, 4.6, 6.2, False), (15.2, 5.2, 3.6, True), (20.6, 4.8, 7.4, False), (25.6, 4.4, 3.6, False)],
               [(9.8, 4.2, 3.6, True), (14.7, 5.0, 6.6, False), (19.8, 4.6, 3.8, False), (24.8, 4.8, 6.0, False)]]
for n, ((s0, s1, sz), row) in enumerate(zip(SIDES, SIDE_HOUSES)):
    for k, (t, w, h, shop) in enumerate(row):
        O = START + D * (s1 + 0.6) - RT * (LANE_W / 2 + 0.3 + t)
        house(f"side{n}_{k}", O, -D, w, 6.0, sz - 0.1, h, HOUSE[(n * 4 + k + 3) % len(HOUSE)], shop)

# ------------------------------------------------------------------ camera, sun, render (same as climbing_lane_blender.py)
cd = bpy.data.cameras.new("game_camera"); cd.type = "ORTHO"; cd.sensor_fit = "HORIZONTAL"
cd.ortho_scale = W_M; cd.clip_end = 1000
cam = bpy.data.objects.new("game_camera", cd); scn.collection.objects.link(cam); scn.camera = cam
cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
tx, tz = W_M / 2, (H_M / 2) / math.cos(TH)
cam.location = (tx, -math.cos(TH) * 200, tz + math.sin(TH) * 200)
sd = bpy.data.lights.new("sun", "SUN"); sd.energy = 4.5; sd.angle = math.radians(2)
sun = bpy.data.objects.new("sun", sd); scn.collection.objects.link(sun)
sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat("Z", "Y").to_euler()
w = bpy.data.worlds.new("sky"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
scn.world = w
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"
scn.cycles.samples = int(next((x.split("=")[1] for x in sys.argv if x.startswith("--samples=")), 24))
scn.cycles.use_denoising = True
scn.view_settings.view_transform = "Standard"
scn.render.resolution_x, scn.render.resolution_y = W_PX, H_PX
scn.render.filepath = str(OUT / "lane-straight-2x.png")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "climbing-lane-straight.blend"))
bpy.ops.render.render(write_still=True)
end = START + D * TOP_S
print("done; top at", end, "z", TOP_Z, "screen up", 0.5 * end[1] + TOP_Z)
