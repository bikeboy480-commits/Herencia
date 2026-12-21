"""Church terrace v8: v7's pieces at v6b's scale (Matt 2026-12-21 16:17Z: v7 "too crowded", lost the first one's
scale; the parish house must sit at the very top of the hill).

v7 notes:

Matt: get much closer to the layout of Chat's terrace painting (uploads 2a784954) so Chat has an accurate model to
paint on. Every place below was measured off that painting (scaled 0.9 per 1200-px-wide thumbnail px, gate on the
square stair x980, atrio front wall on the square's top edge) and turned into plan coordinates:
  - compact church: facade crest ~10 m, dome right behind the facade, bell tower to the west, low sacristy east;
  - atrio wider to the west (walk on to the climbing lane foot), atrial cross west of the portal;
  - grotto = the walled garden west of the tower: on the terrace only its wall and gate show (Matt 16:00Z),
    inside is its own section;
  - east climb: stairs off the atrio's NE corner, bench alcove beside the east house, S-bends with two more flights,
    fork at the top: round look-out right, parish garden gate left;
  - parish garden home right behind the church on the hill (+6 m): woodshed, house, fountain, vegetable beds;
  - east houses (teal house at the square's edge, a house beside the bench alcove).

Coordinates: square-canvas screen px + height h (m), plan X = x/26, Y = -(y + 26 h)/13 (village_data.py).
Camera: the game camera (orthographic, depth half), 52 px/m at 2x.

    /tmp/bpyenv/bin/python tools/art/terrace_v8_blender.py [--samples=N] OUTDIR
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

ARGS = {a.split("=")[0][2:]: a.split("=")[1] for a in sys.argv if a.startswith("--") and "=" in a}
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SX0, SX1, SY0, SY1 = 480, 1800, -1240, 48          # window, square-canvas screen px (1x)
PPM = 52
TH = math.atan(0.5); K = 1 / math.cos(TH)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
root = bpy.data.objects.new("GAME_SCALE", None); scn.collection.objects.link(root); root.scale = (1, K, K)
MATS = {}
N_ = [0]


def plan(x, y, h):
    return np.array([x / 26.0, -(y + 26.0 * h) / 13.0])


def mat(col):
    key = str(col)
    if key not in MATS:
        m = bpy.data.materials.new(key); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in col], 1)
        b.inputs["Roughness"].default_value = 1.0
        MATS[key] = m
    return MATS[key]


def mesh(name, verts, faces, col, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); o.parent = root
    o.data.materials.append(mat(col))
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(col, x0, x1, y0, y1, z0, z1, name="box"):
    N_[0] += 1
    e = 0.002 * (1 + N_[0] % 4)                       # Cycles renders coincident faces black: inset
    x0, x1, y0, y1, z0, z1 = x0 + e, x1 - e, y0 + e, y1 - e, z0 + e, z1 - e
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(name, v, f, col)


def obox(col, c, d, lat, along, z0, z1, name="obox"):
    """Box centred at plan point c, long axis along unit vector d."""
    N_[0] += 1
    e = 0.002 * (1 + N_[0] % 4)
    d = np.asarray(d, float); d = d / np.linalg.norm(d); r = np.array([d[1], -d[0]])
    hl, hw = along / 2 - e, lat / 2 - e
    pts = [c - d * hl - r * hw, c - d * hl + r * hw, c + d * hl + r * hw, c + d * hl - r * hw]
    v = [(p[0], p[1], z0 + e) for p in pts] + [(p[0], p[1], z1 - e) for p in pts]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(name, v, f, col)


def gable(col, x0, x1, y0, y1, z, rise, along_y=False, over=0.4):
    """Gable roof over a rectangle; ridge along x (default) or along y."""
    x0, x1, y0, y1 = x0 - over, x1 + over, y0 - over, y1 + over
    if along_y:
        m = (x0 + x1) / 2
        v = [(x0, y0, z), (m, y0, z + rise), (x1, y0, z), (x0, y1, z), (m, y1, z + rise), (x1, y1, z)]
        f = [(0, 1, 4, 3), (1, 2, 5, 4), (2, 1, 0), (3, 4, 5)]
    else:
        m = (y0 + y1) / 2
        v = [(x0, y0, z), (x1, y0, z), (x1, m, z + rise), (x0, m, z + rise), (x0, y1, z), (x1, y1, z)]
        f = [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)]
    return mesh("roof", v, f, col)


def cyl(col, c, r, z0, z1, n=24, name="cyl"):
    v = [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n), z) for z in (z0, z1)
         for k in range(n)]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return mesh(name, v, f, col)


def dome(col, c, r, z, squash=0.9, n=24, rings=8, name="dome"):
    v = []
    for j in range(rings + 1):
        a = (math.pi / 2) * j / rings
        for k in range(n):
            t = 2 * math.pi * k / n
            v.append((c[0] + r * math.cos(a) * math.cos(t), c[1] + r * math.cos(a) * math.sin(t), z + r * squash * math.sin(a)))
    f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(rings) for k in range(n)]
    return mesh(name, v, f, col, smooth=True)


def blob(col, c, z, r, squash=0.8, name="blob"):
    o = dome(col, c, r, z - r * squash * 0.35, squash, 12, 5, name)
    return o


C = dict(
    pave=(206, 188, 156), pave2=(190, 172, 142), square=(196, 184, 160), wall=(160, 148, 132), cap=(206, 196, 178),
    stone=(178, 166, 148), step=(198, 186, 166), lime=(236, 228, 210), cream=(228, 214, 186), tower=(104, 98, 108),
    roof=(178, 88, 58), dome=(52, 84, 170), domerib=(230, 226, 214), door=(92, 50, 38), win=(52, 44, 44),
    earth=(150, 128, 96), grass=(112, 142, 80), hill=(92, 128, 70), trunk=(96, 70, 48), leaf=(70, 120, 62),
    leaf2=(96, 146, 70), jac=(150, 120, 200), bougain=(206, 60, 130), orange=(230, 150, 60), water=(70, 140, 205),
    rock=(128, 116, 100), wood=(140, 98, 62), shed=(170, 120, 80), statue=(232, 232, 240), candle=(250, 214, 90),
)

# ------------------------------------------------------------------ levels and places (village_data.py, draft 2)
ATRIO_H, PLAT_H = 2.0, 2.5
A_X0, A_X1 = 580 / 26, 1344 / 26                    # atrio x
A_Y0, A_Y1 = plan(0, -2, ATRIO_H)[1], plan(0, -200, ATRIO_H)[1]   # front edge, back edge
P_Y0, P_Y1 = plan(0, -186, PLAT_H)[1], plan(0, -640, PLAT_H)[1]   # church platform
STAIR_X0, STAIR_X1 = (980 - 99) / 26, (980 + 99) / 26              # square stair (7.6 m) up to the atrio
# East climb, measured off Chat's painting: atrio NE corner, first flight, bench alcove turn, flight, hairpin right,
# hairpin left, last flight, parish garden gate.
CLIMB_PLAN = [(50.6, 11.1, 2.0), (59.0, 16.5, 3.4), (50.5, 23.0, 4.9), (58.0, 30.0, 6.6), (50.8, 37.0, 8.2),
              (53.0, 42.5, 9.4), (47.7, 47.0, 10.5)]
CLIMB_STAIRS = {0, 2, 4}
STOP_C, STOP_R, STOP_H = np.array([61.4, 17.4]), 2.0, 3.4          # bench alcove at the first hairpin
GARD = dict(x0=33.0, x1=52.0, y0=47.0, y1=61.0, h=10.5, gate=(46.8, 48.6))   # parish garden home, the hilltop
CLIMB_W = 3.0
MIR_C, MIR_R, MIR_H = np.array([62.0, 33.6]), 3.6, 6.6   # round look-out off the third hairpin
MIR_SY = 0.85
GRT = dict(x0=20.6, x1=29.2, y0=11.7, y1=23.6, h=2.5, gate=(25.3, 28.5))   # grotto enclosure west of the tower
LANE = dict(foot=plan(450, -276, 2.5), z=2.5, head=15.0, w=3.6, T=0.45, R=0.17, flights=9, steps=8, land=1.6,
            side_after=(2, 5))
CH_X0, CH_X1, CH_Y = 30.5, 44.0, P_Y0               # nave, front at the platform edge


def east_h(Y):
    """Terraced hillside east of the church: 2.0 at the atrio, rising to the mirador (village CLIMB_E)."""
    return max(2.0, 2.0 + (Y - 9.8) * 0.214)


def hill_h(X, Y):
    """Hillside behind everything: up to the garden's level behind the church, then on up."""
    if Y < GARD["y0"]:
        return PLAT_H + max(0.0, Y - (GARD["y0"] - 5.0)) / 5.0 * (GARD["h"] - PLAT_H)
    return GARD["h"] - max(0.0, Y - GARD["y1"]) * 0.12                 # the garden is the hilltop: falls away behind


# ------------------------------------------------------------------ the climbing lane's first flights (west edge)
la = math.radians(LANE["head"]); LD = np.array([math.sin(la), math.cos(la)]); LR = np.array([math.cos(la), -math.sin(la)])
lane_prof = [(-4.0, LANE["z"])]
s, z = 0.0, LANE["z"]
segs = []
for f in range(LANE["flights"]):
    for k in range(LANE["steps"]):
        segs.append((s + k * LANE["T"], s + (k + 1) * LANE["T"], z + (k + 1) * LANE["R"], "step"))
    s += LANE["steps"] * LANE["T"]; z += LANE["steps"] * LANE["R"]; lane_prof.append((s, z))
    ln = 3.6 if f in LANE["side_after"] else LANE["land"]
    segs.append((s, s + ln, z, "land")); s += ln; lane_prof.append((s, z))
LPS = np.array([p[0] for p in lane_prof]); LPZ = np.array([p[1] for p in lane_prof])
OFF_WALL = LANE["w"] / 2 + 0.55
for s0, s1, top, kind in [(-4.0, 0.0, LANE["z"], "land")] + segs:
    c = LANE["foot"] + LD * (s0 + s1) / 2
    if c[0] - LANE["w"] > SX1 / 26 or c[1] > 80:
        continue
    obox(C["step"] if kind == "step" else C["pave2"], c, LD, LANE["w"], s1 - s0, top - 3, top, "lane")
    obox(C["wall"], c + LR * OFF_WALL, LD, 1.1, s1 - s0, -1, top + 0.45, "lane_wall")
    obox(C["water"], c + LR * OFF_WALL, LD, 0.5, s1 - s0, top + 0.45, top + 0.5, "lane_water")
    for sd in (-1, 1):
        obox(C["cap"], c + LR * (OFF_WALL + sd * 0.4), LD, 0.3, s1 - s0, top + 0.45, top + 0.57, "lane_cap")


def lane_at(p):
    q = p - LANE["foot"]
    return float(q @ LD), float(q @ LR)


# ------------------------------------------------------------------ east climb: one smooth curve through the grey-box points
def catmull(pts, n=40):
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, (P[i - 1], P[i], P[i + 1], P[i + 2]))
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-1]))
    return out


cp = [np.array([x, y, h]) for x, y, h in CLIMB_PLAN]
curve = catmull(cp, 50)
# arc length, height: linear in arc per leg, stepped on stair legs
L = [0.0]
for a, b in zip(curve, curve[1:]):
    L.append(L[-1] + float(np.linalg.norm((b - a)[:2])))
L = np.array(L); leg_of = np.repeat(np.arange(len(cp) - 1), 50).tolist() + [len(cp) - 2]
CLIMB = []                                           # (plan xy, z, direction)
for i, p in enumerate(curve):
    leg = leg_of[i]
    i0, i1 = leg * 50, min((leg + 1) * 50, len(curve) - 1)
    t = (L[i] - L[i0]) / max(1e-6, L[i1] - L[i0])
    z0, z1 = cp[leg][2], cp[leg + 1][2]
    zz = z0 + (z1 - z0) * t
    if leg in CLIMB_STAIRS:
        zz = z0 + math.floor((zz - z0) / 0.17 + 1e-6) * 0.17
    d = curve[min(i + 1, len(curve) - 1)][:2] - curve[max(i - 1, 0)][:2]
    CLIMB.append((p[:2], zz, d / max(1e-6, np.linalg.norm(d))))
CLIMB_XY = np.array([c[0] for c in CLIMB]); CLIMB_Z = np.array([c[1] for c in CLIMB])


def climb_near(p):
    d = np.linalg.norm(CLIMB_XY - p, axis=1); i = int(d.argmin())
    return float(d[i]), float(CLIMB_Z[i]), i


# ------------------------------------------------------------------ ground: one heightfield
def ground_h(X, Y):
    p = np.array([X, Y])
    if Y < A_Y0 - 0.2:
        return 0.0                                                    # square
    sv, lat = lane_at(p)
    if lat < -LANE["w"] / 2 - 0.3 and sv > -6:
        return float(np.interp(sv, LPS, LPZ)) - 0.25                  # lane houses' ground, west of the lane
    if abs(lat) <= OFF_WALL + 0.6 and sv > -6:
        return float(np.interp(sv, LPS, LPZ)) - 3.0                   # under the lane and its wall
    if Y < A_Y1 and A_X0 - 3 <= X <= A_X1 + 0.5:
        h = ATRIO_H
    elif X < CH_X0 - 0.5 and Y < GRT["y1"] + 1.0:
        h = PLAT_H                                                    # grotto enclosure, against the lane wall
    elif GARD["x0"] <= X <= GARD["x1"] and GARD["y0"] <= Y <= GARD["y1"]:
        h = GARD["h"]
    elif (X <= 48.0 and Y < GARD["y0"]) or X > 48.0:
        # Matt 16:35Z: no hard cliff between the church ground and the east slope. A soft bank: flat church
        # ground west of X45, the terraced east slope from X51, smoothstep between.
        west = PLAT_H if Y < GARD["y0"] - 5.0 else hill_h(X, Y)
        east = east_h(Y)
        if Y > P_Y1:
            east = max(east, hill_h(X, Y))
        t = min(1.0, max(0.0, (X - 45.0) / 6.0)); t = t * t * (3 - 2 * t)
        h = west + (east - west) * t
    else:
        h = hill_h(X, Y)
    dc, zc, _ = climb_near(p)
    if X > 45 and dc < CLIMB_W / 2 + 0.4:
        h = zc - 0.03                                                 # the climb is cut into the slope
    if np.linalg.norm((p - MIR_C) / (1.0, MIR_SY)) < MIR_R + 0.3:
        h = min(h, MIR_H - 0.15)
    if np.linalg.norm(p - STOP_C) < STOP_R + 0.3:
        h = min(h, STOP_H - 0.15)
    return h


GX0, GX1, GY0, GY1 = SX0 / 26 - 2, SX1 / 26 + 2, -16.0, 92.0
NX, NY = 200, 320
bm = bmesh.new(); vs = []
for j in range(NY + 1):
    row = []
    for i in range(NX + 1):
        X = GX0 + (GX1 - GX0) * i / NX; Y = GY0 + (GY1 - GY0) * j / NY
        row.append(bm.verts.new((X, Y, ground_h(X, Y))))
    vs.append(row)
for j in range(NY):
    for i in range(NX):
        bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
me = bpy.data.meshes.new("ground"); bm.to_mesh(me)
g = bpy.data.objects.new("ground", me); scn.collection.objects.link(g); g.parent = root
for c in ("pave", "square", "grass", "earth", "hill"):
    g.data.materials.append(mat(C[c]))
for poly in g.data.polygons:
    cx = sum(g.data.vertices[v].co.x for v in poly.vertices) / 4
    cy = sum(g.data.vertices[v].co.y for v in poly.vertices) / 4
    cz = sum(g.data.vertices[v].co.z for v in poly.vertices) / 4
    flat = max(g.data.vertices[v].co.z for v in poly.vertices) - min(g.data.vertices[v].co.z for v in poly.vertices) < 0.05
    if cy < A_Y0 - 0.2:
        poly.material_index = 1
    elif flat and (cz in (ATRIO_H, PLAT_H) or abs(cz - ATRIO_H) < 0.01 or abs(cz - PLAT_H) < 0.01) and cx < 48.5:
        poly.material_index = 0
    elif cy > P_Y1 + 6 or (cx > 48 and cy > 40):
        poly.material_index = 4
    elif cx > 48 or cy > P_Y1:
        poly.material_index = 2
    else:
        poly.material_index = 3

# ------------------------------------------------------------------ atrio: front wall over the square, gate, stair
FW_Y = A_Y0
for x0, x1 in ((A_X0, STAIR_X0 - 0.4), (STAIR_X1 + 0.4, A_X1)):
    box(C["wall"], x0, x1, FW_Y - 0.6, FW_Y + 0.15, 0.0, ATRIO_H + 0.9, "front_wall")
    box(C["cap"], x0 - 0.05, x1 + 0.05, FW_Y - 0.68, FW_Y + 0.22, ATRIO_H + 0.9, ATRIO_H + 1.05, "front_cap")
for px in (STAIR_X0 - 0.9, STAIR_X1 - 0.1):
    box(C["cap"], px, px + 1.0, FW_Y - 0.75, FW_Y + 0.3, 0.0, ATRIO_H + 2.2, "gate_pier")
    box(C["stone"], px - 0.1, px + 1.1, FW_Y - 0.85, FW_Y + 0.4, ATRIO_H + 2.2, ATRIO_H + 2.45, "pier_cap")
n_st = 12
for k in range(n_st):
    y0 = plan(0, 150, 0)[1] + (FW_Y - plan(0, 150, 0)[1]) * k / n_st
    y1 = plan(0, 150, 0)[1] + (FW_Y - plan(0, 150, 0)[1]) * (k + 1) / n_st
    box(C["step"], STAIR_X0, STAIR_X1, y0, y1 + 0.02, -1.0, ATRIO_H * (k + 1) / n_st, "atrio_stair")
box(C["stone"], STAIR_X0, STAIR_X1, FW_Y, FW_Y + 1.2, ATRIO_H - 1, ATRIO_H + 0.01, "atrio_landing")
# platform step along the church front, and the atrial cross
box(C["cap"], A_X0, 48.0, P_Y0 - 0.35, P_Y0 + 0.02, ATRIO_H - 0.2, PLAT_H, "platform_step")
xc = np.array([33.9, 3.9])                                          # atrial cross, west of the portal (painting)
box(C["stone"], xc[0] - 1.0, xc[0] + 1.0, xc[1] - 1.0, xc[1] + 1.0, ATRIO_H, ATRIO_H + 0.6, "cross_base")
box(C["stone"], xc[0] - 0.15, xc[0] + 0.15, xc[1] - 0.15, xc[1] + 0.15, ATRIO_H + 0.6, ATRIO_H + 3.0, "cross")
box(C["stone"], xc[0] - 0.7, xc[0] + 0.7, xc[1] - 0.12, xc[1] + 0.12, ATRIO_H + 2.2, ATRIO_H + 2.45, "cross_arm")

# ------------------------------------------------------------------ church: nave, facade, tower, transept, dome, apse, sacristy
NV_D, NV_H = 24.0, 9.0
box(C["cream"], CH_X0, CH_X1, CH_Y, CH_Y + NV_D, PLAT_H - 1, PLAT_H + NV_H, "nave")
gable(C["roof"], CH_X0, CH_X1, CH_Y + 1.5, CH_Y + NV_D, PLAT_H + NV_H, 2.8, along_y=True, over=0.3)
# facade: raised curved gable (espadana) in front of the roof
fx0, fx1 = CH_X0 + 1.2, CH_X1 - 0.3
box(C["lime"], fx0, fx1, CH_Y - 0.4, CH_Y + 1.2, PLAT_H, PLAT_H + NV_H + 1.0, "facade")
for k, (dx, dz) in enumerate([(1.6, 2.0), (3.0, 3.4), (4.6, 4.3)]):
    box(C["lime"], fx0 + dx, fx1 - dx, CH_Y - 0.35, CH_Y + 1.15, PLAT_H + NV_H + 1.0, PLAT_H + NV_H + 1.0 + dz - k * 0.3,
        "facade_crest")
cxm = (fx0 + fx1) / 2
box(C["door"], cxm - 1.2, cxm + 1.2, CH_Y - 0.48, CH_Y - 0.36, PLAT_H, PLAT_H + 4.2, "portal")
box(C["cap"], cxm - 1.8, cxm + 1.8, CH_Y - 0.55, CH_Y - 0.4, PLAT_H + 4.2, PLAT_H + 5.0, "portal_arch")
cyl(C["win"], (cxm, CH_Y - 0.45), 0.9, PLAT_H + 6.4, PLAT_H + 6.45, 16, "rose")
cyl(C["dome"], (cxm, CH_Y - 0.47), 0.0001, PLAT_H + 6.4, PLAT_H + 6.41, 3)
for wx in (fx0 + 1.4, fx1 - 2.0):
    box(C["win"], wx, wx + 0.6, CH_Y - 0.45, CH_Y - 0.38, PLAT_H + 5.6, PLAT_H + 7.0, "facade_win")
# transept + drum + dome + lantern
TR_Y0, TR_Y1 = CH_Y + 11, CH_Y + 19
box(C["cream"], CH_X0 - 3.0, CH_X1 + 3.0, TR_Y0, TR_Y1, PLAT_H - 1, PLAT_H + NV_H + 0.5, "transept")
gable(C["roof"], CH_X0 - 3.0, CH_X1 + 3.0, TR_Y0, TR_Y1, PLAT_H + NV_H + 0.5, 2.4, over=0.3)
DC = (37.25, CH_Y + 15)
cyl(C["cream"], DC, 4.4, PLAT_H + NV_H, PLAT_H + NV_H + 3.6, 32, "drum")
cyl(C["cap"], DC, 4.6, PLAT_H + NV_H + 3.6, PLAT_H + NV_H + 3.9, 32, "drum_cornice")
dome(C["dome"], DC, 4.4, PLAT_H + NV_H + 3.9, 0.95, 32, 10)
cyl(C["lime"], DC, 0.9, PLAT_H + NV_H + 8.0, PLAT_H + NV_H + 9.6, 12, "lantern")
dome(C["dome"], DC, 0.95, PLAT_H + NV_H + 9.6, 0.9, 12, 4)
# apse behind
cyl(C["cream"], (37.25, CH_Y + NV_D), 5.0, PLAT_H - 1, PLAT_H + NV_H - 1.0, 24, "apse")
dome(C["roof"], (37.25, CH_Y + NV_D), 5.2, PLAT_H + NV_H - 1.0, 0.35, 24, 4)
# bell tower at the west front corner
TW_X0, TW_X1, TW_Y0, TW_Y1 = CH_X0 - 1.0, CH_X0 + 3.6, CH_Y - 0.6, CH_Y + 4.0
box(C["tower"], TW_X0, TW_X1, TW_Y0, TW_Y1, PLAT_H - 1, PLAT_H + 15.0, "tower")
box(C["cap"], TW_X0 - 0.2, TW_X1 + 0.2, TW_Y0 - 0.2, TW_Y1 + 0.2, PLAT_H + 15.0, PLAT_H + 15.4, "tower_cornice")
for (bx, by) in ((TW_X0, TW_Y0), (TW_X1 - 0.8, TW_Y0), (TW_X0, TW_Y1 - 0.8), (TW_X1 - 0.8, TW_Y1 - 0.8)):
    box(C["lime"], bx, bx + 0.8, by, by + 0.8, PLAT_H + 15.4, PLAT_H + 18.2, "belfry_post")
box(C["lime"], TW_X0 - 0.1, TW_X1 + 0.1, TW_Y0 - 0.1, TW_Y1 + 0.1, PLAT_H + 18.2, PLAT_H + 18.8, "belfry_top")
box((200, 170, 70), (TW_X0 + TW_X1) / 2 - 0.5, (TW_X0 + TW_X1) / 2 + 0.5, (TW_Y0 + TW_Y1) / 2 - 0.5,
    (TW_Y0 + TW_Y1) / 2 + 0.5, PLAT_H + 15.9, PLAT_H + 17.2, "bell")
tx_, ty_ = (TW_X0 + TW_X1) / 2, (TW_Y0 + TW_Y1) / 2
mesh("tower_roof", [(TW_X0 - 0.3, TW_Y0 - 0.3, PLAT_H + 18.8), (TW_X1 + 0.3, TW_Y0 - 0.3, PLAT_H + 18.8),
                    (TW_X1 + 0.3, TW_Y1 + 0.3, PLAT_H + 18.8), (TW_X0 - 0.3, TW_Y1 + 0.3, PLAT_H + 18.8),
                    (tx_, ty_, PLAT_H + 20.4)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], C["roof"])
box(C["stone"], (TW_X0 + TW_X1) / 2 - 0.06, (TW_X0 + TW_X1) / 2 + 0.06, (TW_Y0 + TW_Y1) / 2 - 0.06,
    (TW_Y0 + TW_Y1) / 2 + 0.06, PLAT_H + 20.2, PLAT_H + 21.6, "tower_cross")
for k in range(3):
    box(C["win"], TW_X0 + 1.9, TW_X0 + 2.6, TW_Y0 - 0.06, TW_Y0 + 0.02, PLAT_H + 4 + k * 3.5, PLAT_H + 5.4 + k * 3.5)
# sacristy wing on the east side, lower, tiled
box(C["lime"], CH_X1, CH_X1 + 4.6, CH_Y + 2.0, CH_Y + 10.5, PLAT_H - 1, PLAT_H + 4.6, "sacristy")
gable(C["roof"], CH_X1, CH_X1 + 4.6, CH_Y + 2.0, CH_Y + 10.5, PLAT_H + 4.6, 1.4, along_y=True, over=0.3)
box(C["door"], CH_X1 + 1.6, CH_X1 + 2.8, CH_Y + 1.94, CH_Y + 2.02, PLAT_H, PLAT_H + 2.3)

# ------------------------------------------------------------------ grotto: walled enclosure west of the tower (own section)
# Matt 16:00Z: the terrace shows only its wall and gate; inside is the grotto area you enter.
gx0, gx1, gy0, gy1, gh = GRT["x0"], GRT["x1"], GRT["y0"], GRT["y1"], GRT["h"]
g0, g1 = GRT["gate"]
for x0, x1 in ((gx0, g0), (g1, gx1)):
    box(C["wall"], x0, x1, gy0 - 0.5, gy0, gh - 0.6, gh + 2.4, "grotto_front_wall")
    box(C["cap"], x0 - 0.05, x1 + 0.05, gy0 - 0.58, gy0 + 0.08, gh + 2.4, gh + 2.55, "grotto_wall_cap")
for x0, x1, y0, y1 in ((gx0, gx0 + 0.5, gy0, gy1), (gx0, gx1, gy1 - 0.5, gy1)):
    box(C["wall"], x0, x1, y0, y1, gh - 0.6, gh + 2.4, "grotto_wall")
for gp in (g0, g1):
    box(C["cap"], gp - 0.4, gp + 0.4, gy0 - 0.65, gy0 + 0.15, gh - 0.6, gh + 3.2, "grotto_gate_pier")
box(C["cap"], g0 - 0.4, g1 + 0.4, gy0 - 0.65, gy0 + 0.15, gh + 3.2, gh + 3.7, "grotto_gate_arch")
for k in range(9):                                                   # iron gate bars
    bx_ = g0 + 0.25 + k * (g1 - g0 - 0.5) / 8
    box(C["tower"], bx_ - 0.04, bx_ + 0.04, gy0 - 0.35, gy0 - 0.27, gh, gh + 2.9, "gate_bar")
box(C["pave"], g0, g1, gy0 - 1.6, gy0 + 0.1, ATRIO_H - 0.1, gh + 0.01, "grotto_threshold")
gm = (gx0 + gx1) / 2                                                 # inside (its own section): shrine, trees
box(C["rock"], gm - 2.5, gm + 2.5, gy1 - 2.0, gy1 - 0.5, gh - 0.5, gh + 3.6, "grotto_rock")
box(C["stone"], gm - 0.8, gm + 0.8, gy1 - 2.3, gy1 - 1.9, gh, gh + 2.4, "niche")
box(C["statue"], gm - 0.25, gm + 0.25, gy1 - 2.4, gy1 - 2.2, gh + 0.8, gh + 2.2, "virgin")
for (tx, ty) in ((gx0 + 1.8, gy0 + 3.5), (gx1 - 1.6, gy0 + 6.5), (gx0 + 2.0, gy1 - 3.0)):
    box(C["trunk"], tx - 0.15, tx + 0.15, ty - 0.15, ty + 0.15, gh, gh + 2.4)
    blob(C["leaf"], (tx, ty), gh + 3.2, 1.6, 0.8)
for k in range(7):                                                   # bougainvillea over the front wall
    blob(C["bougain"], (gx0 + 0.8 + k * 0.7, gy0 - 0.1), gh + 2.5 + 0.2 * (k % 3), 0.5, 0.8)
# walk west from the atrio to the climbing lane foot, along the enclosure's front
pa, pb = np.array([A_X0 + 0.5, 8.0]), LANE["foot"] + LD * -1.0
obox(C["pave2"], (pa + pb) / 2, pb - pa, 3.0, float(np.linalg.norm(pb - pa)) + 1.0, ATRIO_H - 0.5, ATRIO_H + 0.02)

# ------------------------------------------------------------------ east houses (painting): teal house, house by the alcove
for (x0, x1, y0, y1, z0, ht, col) in ((59.0, 67.0, -2.0, 4.0, 0.0, 7.0, (96, 178, 160)),
                                      (63.8, 70.0, 17.0, 23.0, 3.4, 5.0, C["cream"])):
    box(col, x0, x1, y0, y1, z0 - 1, z0 + ht, "east_house")
    gable(C["roof"], x0, x1, y0, y1, z0 + ht, 1.4, over=0.4)
    for wx in (x0 + 1.2, x1 - 2.2):
        box(C["win"], wx, wx + 1.0, y0 - 0.06, y0 + 0.02, z0 + 1.2, z0 + 2.6)

# ------------------------------------------------------------------ east climb: steps, ramps, retaining walls, planting
for i in range(len(CLIMB) - 1):
    (p, zz, d), (q, z2, _) = CLIMB[i], CLIMB[i + 1]
    c = (p + q) / 2; ln = float(np.linalg.norm(q - p)) + 0.05
    leg = leg_of[i]
    col = C["step"] if leg in CLIMB_STAIRS else C["pave2"]
    top = zz if leg in CLIMB_STAIRS else (zz + z2) / 2
    obox(col, c, d, CLIMB_W, ln, top - 3.0, top, "climb")
    rgt = np.array([d[1], -d[0]])
    for side in (-1, 1):
        o = c + rgt * side * (CLIMB_W / 2 + 0.35)
        gz = east_h(o[1])
        if gz > top + 0.4:                                            # cut: retaining wall holds the slope up
            obox(C["wall"], o, d, 0.5, ln, top - 0.5, min(gz, top + 3.5), "climb_wall")
        else:                                                         # fill: low parapet on the drop side
            obox(C["cap"], o, d, 0.4, ln, top - 1.5, top + 0.6, "climb_parapet")
# planting on the terraces between the legs
rng = np.random.default_rng(7)
for k in range(70):
    X = rng.uniform(47.5, SX1 / 26 + 1); Y = rng.uniform(9.0, 40.0)
    p = np.array([X, Y])
    if climb_near(p)[0] < CLIMB_W / 2 + 1.0 or np.linalg.norm(p - MIR_C) < MIR_R + 1.0:
        continue
    if X < CH_X1 + 5.0 and Y < CH_Y + 11:
        continue
    if (63 < X < 71 and 16 < Y < 24) or np.linalg.norm(p - STOP_C) < STOP_R + 1.2:
        continue
    if X < GARD["x1"] + 0.5 and Y > GARD["y0"] - 1.0:
        continue
    z0 = east_h(Y)
    if k % 3 == 0:
        blob(C["bougain"], (X, Y), z0 + 0.5, rng.uniform(0.5, 0.9), 0.8)
    elif k % 3 == 1:
        blob(C["leaf2"], (X, Y), z0 + 0.4, rng.uniform(0.4, 0.8), 0.7)
    else:
        box(C["trunk"], X - 0.12, X + 0.12, Y - 0.12, Y + 0.12, z0, z0 + 1.6)
        blob(C["leaf"], (X, Y), z0 + 2.2, rng.uniform(1.0, 1.6), 0.8)
# bench alcove off the first turn: paved niche against the east house, lamp on the wall, bougainvillea arch
cyl(C["wall"], STOP_C, STOP_R, STOP_H - 4, STOP_H - 0.02, 24, "stop_wall")
cyl(C["pave"], STOP_C, STOP_R - 0.05, STOP_H - 0.3, STOP_H + 0.03, 24, "stop_floor")
box(C["cream"], STOP_C[0] - 1.6, STOP_C[0] + 2.4, STOP_C[1] + 1.4, STOP_C[1] + 1.9, STOP_H - 0.5, STOP_H + 2.8, "stop_back")
box(C["wood"], STOP_C[0] - 0.9, STOP_C[0] + 0.9, STOP_C[1] + 0.8, STOP_C[1] + 1.3, STOP_H, STOP_H + 0.45, "stop_bench")
box(C["tower"], STOP_C[0] - 1.4, STOP_C[0] - 1.1, STOP_C[1] + 1.3, STOP_C[1] + 1.4, STOP_H + 2.0, STOP_H + 2.5, "stop_lamp")
box(C["candle"], STOP_C[0] - 1.38, STOP_C[0] - 1.12, STOP_C[1] + 1.24, STOP_C[1] + 1.3, STOP_H + 2.05, STOP_H + 2.4)
for k in range(7):
    blob(C["bougain"], (STOP_C[0] - 1.8 + k * 0.7, STOP_C[1] + 1.6), STOP_H + 2.6 + 0.3 * math.sin(k), 0.65, 0.8)
for k in range(3):
    blob(C["leaf2"], (STOP_C[0] - 2.2 + k * 0.3, STOP_C[1] - 0.8 + k * 0.9), STOP_H + 0.4, 0.6, 0.8)
spur0, spur1 = np.array(CLIMB_PLAN[3][:2]), MIR_C
obox(C["pave2"], (spur0 + spur1) / 2, spur1 - spur0, 2.0, float(np.linalg.norm(spur1 - spur0)), MIR_H - 3, MIR_H, "mirador_spur")

# ------------------------------------------------------------------ mirador: round platform, balustrade, bench, chapel, tree
for o_ in (cyl(C["wall"], (0, 0), MIR_R, MIR_H - 6, MIR_H - 0.02, 32, "mirador_wall"),
           cyl(C["pave"], (0, 0), MIR_R - 0.05, MIR_H - 0.3, MIR_H + 0.03, 32, "mirador_floor")):
    for v_ in o_.data.vertices:
        v_.co.x += MIR_C[0]; v_.co.y = MIR_C[1] + v_.co.y * MIR_SY
for k in range(36):
    t = 2 * math.pi * k / 36
    sd = spur0 - MIR_C
    if abs((t - math.atan2(sd[1], sd[0]) + math.pi) % (2 * math.pi) - math.pi) < 0.35:   # opening to the spur
        continue
    px, py = MIR_C[0] + (MIR_R - 0.2) * math.cos(t), MIR_C[1] + (MIR_R - 0.2) * MIR_SY * math.sin(t)
    box(C["cap"], px - 0.09, px + 0.09, py - 0.09, py + 0.09, MIR_H, MIR_H + 0.85, "baluster")
    t2 = 2 * math.pi * (k + 1) / 36
    qx, qy = MIR_C[0] + (MIR_R - 0.2) * math.cos(t2), MIR_C[1] + (MIR_R - 0.2) * MIR_SY * math.sin(t2)
    obox(C["cap"], ((px + qx) / 2, (py + qy) / 2), (qx - px, qy - py), 0.22, math.hypot(qx - px, qy - py) + 0.05,
         MIR_H + 0.85, MIR_H + 1.0, "rail")
box(C["wood"], MIR_C[0] - 1.0, MIR_C[0] + 1.0, MIR_C[1] + 1.4, MIR_C[1] + 1.9, MIR_H, MIR_H + 0.45, "mirador_bench")
box(C["trunk"], MIR_C[0] + 0.6, MIR_C[0] + 1.1, MIR_C[1] + 3.6, MIR_C[1] + 4.1, MIR_H - 1, MIR_H + 4.0)
blob(C["leaf2"], (MIR_C[0] + 0.9, MIR_C[1] + 3.9), MIR_H + 5.6, 4.0, 0.6)          # the big shade tree behind

# ------------------------------------------------------------------ parish garden home above the church (where the climb ends)
gx0, gx1, gy0, gy1, gh = GARD["x0"], GARD["x1"], GARD["y0"], GARD["y1"], GARD["h"]
for x0, x1 in ((gx0, GARD["gate"][0]), (GARD["gate"][1], gx1)):           # front retaining wall, seen over the dome
    box(C["wall"], x0, x1, gy0 - 0.8, gy0, PLAT_H - 0.5, gh + 0.9, "garden_front_wall")
    box(C["cap"], x0 - 0.05, x1 + 0.05, gy0 - 0.88, gy0 + 0.08, gh + 0.9, gh + 1.05, "garden_wall_cap")
for gxp in GARD["gate"]:
    box(C["cap"], gxp - 0.35, gxp + 0.35, gy0 - 0.9, gy0 + 0.1, gh, gh + 2.2, "garden_gate_pier")
box(C["wood"], GARD["gate"][0] + 0.3, GARD["gate"][1] - 0.3, gy0 - 0.5, gy0 - 0.4, gh, gh + 1.7, "garden_gate")
for (x0, x1, y0, y1) in ((gx0, gx0 + 0.5, gy0, gy1), (gx1 - 0.5, gx1, gy0, gy1)):
    box(C["wall"], x0, x1, y0, y1, gh - 0.5, gh + 1.2, "garden_side_wall")
HF = GARD["y1"] - 4.6                                                              # house front (painting)
box(C["lime"], 38.7, 43.9, HF, HF + 3.8, gh - 0.5, gh + 3.2, "parish_home")
gable(C["roof"], 38.7, 43.9, HF, HF + 3.8, gh + 3.2, 1.2, over=0.4)
box(C["door"], 40.0, 41.0, HF - 0.06, HF + 0.02, gh, gh + 2.2)
box(C["win"], 42.3, 43.2, HF - 0.06, HF + 0.02, gh + 1.0, gh + 2.2)
box(C["shed"], 35.6, 38.7, HF + 0.6, HF + 3.4, gh, gh + 2.4, "woodshed")          # open-fronted, left of the house
gable(C["roof"], 35.4, 38.7, HF - 0.2, HF + 3.4, gh + 2.4, 0.8, over=0.2)
box(C["wood"], 35.9, 38.4, HF + 0.3, HF + 1.2, gh, gh + 1.6, "woodpile")
cyl(C["stone"], (36.8, gy0 + 6.0), 1.0, gh, gh + 0.6, 16, "fountain")
cyl(C["water"], (36.8, gy0 + 6.0), 0.8, gh + 0.6, gh + 0.62, 16)
for k in range(5):                                                     # vegetable beds, right of the path
    bx = 40.6 + k * 1.5
    box(C["earth"], bx, bx + 1.1, gy0 + 2.0, gy0 + 7.5, gh, gh + 0.3, "bed")
    for j in range(3):
        blob(C["leaf2"], (bx + 0.55, gy0 + 2.2 + j * 1.4), gh + 0.5, 0.45, 0.7)
box(C["pave2"], 37.6, 39.4, gy0 + 1.0, HF, gh - 0.05, gh + 0.02, "garden_path")
box(C["pave2"], 37.6, GARD["gate"][1], gy0, gy0 + 1.2, gh - 0.05, gh + 0.02, "garden_path_gate")
for (tx, ty, col) in ((34.4, gy0 + 2.5, C["orange"]), (34.8, gy1 - 1.5, C["leaf"]), (46.5, gy1 - 2.0, C["orange"]),
                      (50.4, gy0 + 4.5, C["orange"]), (34.6, gy0 + 7.0, C["leaf"]), (50.6, gy1 - 6.0, C["leaf"])):
    box(C["trunk"], tx - 0.15, tx + 0.15, ty - 0.15, ty + 0.15, gh, gh + 2.0)
    blob(C["leaf"], (tx, ty), gh + 2.8, 1.5, 0.8)
    if col == C["orange"]:
        for k in range(6):
            blob(C["orange"], (tx - 0.9 + 0.36 * k, ty - 1.2), gh + 2.4 + 0.2 * (k % 2), 0.18, 1.0)

# ------------------------------------------------------------------ hillside behind: trees fading up the slope
for k in range(160):
    X = rng.uniform(SX0 / 26 - 1, SX1 / 26 + 1); Y = rng.uniform(P_Y1 - 2, 90)
    p = np.array([X, Y])
    sv, lat = lane_at(p)
    if lat > -LANE["w"] / 2 - 1 and lat < OFF_WALL + 1 and sv > -6:
        continue
    if GARD["x0"] - 1 < X < GARD["x1"] + 1 and Y < GARD["y1"] + 1:
        continue
    if np.linalg.norm(p - STOP_C) < STOP_R + 2.5 or climb_near(p)[0] < CLIMB_W / 2 + 1.0:
        continue
    if np.linalg.norm(p - MIR_C) < MIR_R + 4.5:
        continue
    if X < CH_X1 + 3 and Y < CH_Y + NV_D + 6:
        continue
    z0 = ground_h(X, Y)
    box(C["trunk"], X - 0.15, X + 0.15, Y - 0.15, Y + 0.15, z0, z0 + 2.0)
    blob(C["leaf"] if k % 2 else C["leaf2"], (X, Y), z0 + 2.8, rng.uniform(1.4, 2.4), 0.8)

# ------------------------------------------------------------------ camera (game camera), sun, render
W_M = (SX1 - SX0) / 26
cd = bpy.data.cameras.new("game_camera"); cd.type = "ORTHO"; cd.sensor_fit = "HORIZONTAL"
cd.ortho_scale = W_M; cd.clip_end = 3000
cam = bpy.data.objects.new("game_camera", cd); scn.collection.objects.link(cam); scn.camera = cam
cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
up = Vector((0, math.sin(TH), math.cos(TH))); fwd = Vector((0, math.cos(TH), -math.sin(TH)))
cam.location = Vector(((SX0 + SX1) / 2 / 26, 0, 0)) + up * (-((SY0 + SY1) / 2) / 26) - fwd * 900
sd = bpy.data.lights.new("sun", "SUN"); sd.energy = 4.5; sd.angle = math.radians(2)
sun = bpy.data.objects.new("sun", sd); scn.collection.objects.link(sun)
sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat("Z", "Y").to_euler()
w = bpy.data.worlds.new("sky"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
scn.world = w
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"
scn.cycles.samples = int(ARGS.get("samples", 20)); scn.cycles.use_denoising = True
scn.view_settings.view_transform = "Standard"
scn.render.resolution_x, scn.render.resolution_y = (SX1 - SX0) * 2, (SY1 - SY0) * 2
scn.render.filepath = str(OUT / "terrace-v8-2x.png")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "terrace-v8.blend"))
bpy.ops.render.render(write_still=True)
print("done", scn.render.resolution_x, scn.render.resolution_y)
