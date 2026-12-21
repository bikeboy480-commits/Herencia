"""Church terrace v6: the whole terrace as ONE 3D scene around the church (Blender), the guide for one Chat repaint.

Matt 2026-12-18: the built terrace "put everything in a box. Box of church, box of stair, box of flower". This model
places everything in the village model's (draft 2, approved) coordinates so the pieces overlap and step back into the
hill: the atrio and its front wall over the square stair, the church (nave, transept, dome, bell tower, sacristy,
apse), the grotto garden behind the tower in the slot against the climbing lane's stream wall, the lane's first
flights, the east switchback climbing the terraced hillside (curved, Catmull-Rom; steps on legs 1 and 3) to the
round mirador with the calvario chapel, and the walled upper garden with a woodshed behind the church.

Coordinates: square-canvas screen px + height h (m), plan X = x/26, Y = -(y + 26 h)/13 (village_data.py).
Camera: the game camera (orthographic, depth half), 52 px/m at 2x.

    /tmp/bpyenv/bin/python tools/art/terrace_v6_blender.py [--samples=N] OUTDIR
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
SX0, SX1, SY0, SY1 = 480, 1680, -1180, 48          # window, square-canvas screen px (1x)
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
A_X0, A_X1 = 656 / 26, 1344 / 26                    # atrio x
A_Y0, A_Y1 = plan(0, -2, ATRIO_H)[1], plan(0, -200, ATRIO_H)[1]   # front edge, back edge
P_Y0, P_Y1 = plan(0, -186, PLAT_H)[1], plan(0, -640, PLAT_H)[1]   # church platform
STAIR_X0, STAIR_X1 = (980 - 99) / 26, (980 + 99) / 26              # square stair (7.6 m) up to the atrio
# Matt 2026-12-21: like Chat's east climb he liked (2026-12-17): it winds up the right side with a small stop-off,
# and ends ABOVE the church on the hill at the little parish garden home. Plan (X, Y, h): atrio NE corner, bench
# stop-off hairpin, hairpin, mirador hairpin (the round look-out branches right), garden gate.
CLIMB_PLAN = [(50.6, 11.1, 2.0), (59.0, 16.5, 3.4), (50.5, 23.0, 4.9), (58.0, 30.0, 6.6), (50.8, 38.0, 8.2),
              (47.7, 43.6, 9.0)]
CLIMB_STAIRS = {0, 2, 4}
STOP_C, STOP_R, STOP_H = np.array([61.0, 16.4]), 2.0, 3.4          # bench stop-off at the first hairpin
GARD = dict(x0=33.0, x1=52.0, y0=44.0, y1=58.0, h=9.0, gate=(46.8, 48.6))   # parish garden home, above the church
CLIMB_W = 2.4
MIR_C, MIR_R, MIR_H = np.array([61.4, 33.4]), 3.6, 6.8   # round look-out off the third hairpin
G = dict(x0=617 / 26, x1=742 / 26, yf=plan(0, -500, 2.5)[1], h=2.5)  # grotto slot
LANE = dict(foot=plan(450, -276, 2.5), z=2.5, head=15.0, w=3.6, T=0.45, R=0.17, flights=9, steps=8, land=1.6,
            side_after=(2, 5))
CH_X0, CH_X1, CH_Y = 30.5, 44.0, P_Y0               # nave, front at the platform edge


def east_h(Y):
    """Terraced hillside east of the church: 2.0 at the atrio, rising to the mirador (village CLIMB_E)."""
    return max(2.0, 2.0 + (Y - 9.8) * 0.214)


def hill_h(X, Y):
    """Hillside behind everything: up to the garden's level behind the church, then on up."""
    if Y < 44.0:
        return PLAT_H + max(0.0, Y - 40.0) / 4.0 * (GARD["h"] - PLAT_H)
    return GARD["h"] + max(0.0, Y - GARD["y1"]) * 0.38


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
    elif X < CH_X0 - 0.5 and Y < G["yf"] + 8.5:
        h = PLAT_H                                                    # grotto walk + grotto, against the lane wall
    elif GARD["x0"] <= X <= GARD["x1"] and GARD["y0"] <= Y <= GARD["y1"]:
        h = GARD["h"]
    elif X <= 48.0 and Y < GARD["y0"]:
        h = PLAT_H if Y < 40.0 else hill_h(X, Y)
    elif X > 48.0:
        h = east_h(Y)
        if Y > P_Y1:
            h = max(h, hill_h(X, Y))
    else:
        h = hill_h(X, Y)
    dc, zc, _ = climb_near(p)
    if X > 45 and dc < CLIMB_W / 2 + 0.4:
        h = zc - 0.03                                                 # the climb is cut into the slope
    if np.linalg.norm(p - MIR_C) < MIR_R + 0.3:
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
xc = np.array([37.25, (A_Y0 + A_Y1) / 2 + 1.0])
box(C["stone"], xc[0] - 1.2, xc[0] + 1.2, xc[1] - 1.2, xc[1] + 1.2, ATRIO_H, ATRIO_H + 0.5, "cross_base")
box(C["stone"], xc[0] - 0.15, xc[0] + 0.15, xc[1] - 0.15, xc[1] + 0.15, ATRIO_H + 0.5, ATRIO_H + 3.0, "cross")
box(C["stone"], xc[0] - 0.7, xc[0] + 0.7, xc[1] - 0.12, xc[1] + 0.12, ATRIO_H + 2.2, ATRIO_H + 2.45, "cross_arm")
for tx in (A_X0 + 2.5, A_X1 - 2.5):                                 # atrio trees (shade over the paving)
    box(C["trunk"], tx - 0.2, tx + 0.2, A_Y1 - 3.2, A_Y1 - 2.8, ATRIO_H, ATRIO_H + 2.6)
    blob(C["leaf2"], (tx, A_Y1 - 3.0), ATRIO_H + 3.6, 2.2, 0.7)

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

# ------------------------------------------------------------------ grotto garden behind the tower (VM-03 slot)
gx0, gx1, gy, gh = G["x0"], G["x1"], G["yf"], G["h"]
box(C["wall"], gx0, gx1, gy - 0.4, gy + 0.2, gh - 1, gh + 2.0, "grotto_front_wall")
gm = (gx0 + gx1) / 2
for side in (-1, 1):
    box(C["cap"], gm + side * 1.2 - 0.35, gm + side * 1.2 + 0.35, gy - 0.5, gy + 0.3, gh, gh + 3.0, "grotto_jamb")
box(C["cap"], gm - 1.6, gm + 1.6, gy - 0.5, gy + 0.3, gh + 3.0, gh + 3.6, "grotto_arch")
# opening in the front wall: paving through the gate
box(C["pave"], gm - 0.85, gm + 0.85, gy - 0.45, gy + 0.25, gh - 0.1, gh + 0.01, "grotto_threshold")
box(C["rock"], gx0, gx1, gy + 6.5, gy + 8.0, gh - 1, gh + 4.6, "grotto_back")
box(C["stone"], gm - 0.8, gm + 0.8, gy + 6.0, gy + 6.6, gh, gh + 2.6, "niche")
box(C["statue"], gm - 0.25, gm + 0.25, gy + 5.9, gy + 6.2, gh + 0.8, gh + 2.3, "virgin")
for k in range(-2, 3):
    box(C["candle"], gm + k * 0.25 - 0.05, gm + k * 0.25 + 0.05, gy + 5.6, gy + 5.7, gh, gh + 0.3)
for (tx, ty, col) in ((gx0 + 1.2, gy + 3.0, C["leaf2"]), (gx1 - 1.0, gy + 4.6, C["orange"])):
    box(C["trunk"], tx - 0.12, tx + 0.12, ty - 0.12, ty + 0.12, gh, gh + 2.0)
    blob(col if col != C["orange"] else C["leaf"], (tx, ty), gh + 2.6, 1.4, 0.8)
box(C["wood"], gx0 + 0.6, gx0 + 2.2, gy + 1.4, gy + 1.9, gh, gh + 0.45, "grotto_bench")
for k in range(8):                                                   # bougainvillea spilling over the lane wall
    blob(C["bougain"], (gx0 + 0.2, gy - 1.0 + k * 1.1), gh + 3.4 + 0.2 * (k % 3), 0.7, 0.8)
# the stone walk up from the atrio's west corner, along the church's west side, to the gate
for a, b in zip([(715, -190), (707, -340), (692, -490)][:-1], [(715, -190), (707, -340), (692, -490)][1:]):
    pa, pb = plan(*a, PLAT_H), plan(*b, PLAT_H)
    obox(C["pave2"], (pa + pb) / 2, pb - pa, 2.2, float(np.linalg.norm(pb - pa)) + 0.4, PLAT_H - 0.2, PLAT_H + 0.02)
# lane foot walk west of the atrio (to the climbing lane and the small market)
for a, b in (((690, -195), (560, -225)), ((560, -225), (455, -270))):
    pa, pb = plan(*a, PLAT_H), plan(*b, PLAT_H)
    obox(C["pave2"], (pa + pb) / 2, pb - pa, 3.0, float(np.linalg.norm(pb - pa)) + 0.4, PLAT_H - 0.5, PLAT_H + 0.02)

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
    z0 = east_h(Y)
    if k % 3 == 0:
        blob(C["bougain"], (X, Y), z0 + 0.5, rng.uniform(0.5, 0.9), 0.8)
    elif k % 3 == 1:
        blob(C["leaf2"], (X, Y), z0 + 0.4, rng.uniform(0.4, 0.8), 0.7)
    else:
        box(C["trunk"], X - 0.12, X + 0.12, Y - 0.12, Y + 0.12, z0, z0 + 1.6)
        blob(C["leaf"], (X, Y), z0 + 2.2, rng.uniform(1.0, 1.6), 0.8)
# jacaranda on the first landing
cyl(C["wall"], STOP_C, STOP_R, STOP_H - 4, STOP_H - 0.02, 24, "stop_wall")
cyl(C["pave"], STOP_C, STOP_R - 0.05, STOP_H - 0.3, STOP_H + 0.03, 24, "stop_floor")
box(C["wood"], STOP_C[0] - 0.9, STOP_C[0] + 0.9, STOP_C[1] + 0.9, STOP_C[1] + 1.4, STOP_H, STOP_H + 0.45, "stop_bench")
box(C["tower"], STOP_C[0] + 1.3, STOP_C[0] + 1.42, STOP_C[1] + 1.0, STOP_C[1] + 1.12, STOP_H, STOP_H + 3.0, "stop_lamp")
box(C["candle"], STOP_C[0] + 1.2, STOP_C[0] + 1.52, STOP_C[1] + 0.9, STOP_C[1] + 1.22, STOP_H + 3.0, STOP_H + 3.4)
for k in range(5):
    blob(C["bougain"], (STOP_C[0] - 1.6 + k * 0.8, STOP_C[1] + 2.2), STOP_H + 0.9, 0.7, 0.8)
box(C["trunk"], STOP_C[0] + 1.8, STOP_C[0] + 2.2, STOP_C[1] - 1.6, STOP_C[1] - 1.2, STOP_H, STOP_H + 3.0)
blob(C["jac"], (STOP_C[0] + 2.0, STOP_C[1] - 1.4), STOP_H + 3.9, 2.4, 0.7)
spur0, spur1 = np.array(CLIMB_PLAN[3][:2]), MIR_C
obox(C["pave2"], (spur0 + spur1) / 2, spur1 - spur0, 2.0, float(np.linalg.norm(spur1 - spur0)), MIR_H - 3, MIR_H, "mirador_spur")

# ------------------------------------------------------------------ mirador: round platform, balustrade, bench, chapel, tree
cyl(C["wall"], MIR_C, MIR_R, MIR_H - 6, MIR_H - 0.02, 32, "mirador_wall")
cyl(C["pave"], MIR_C, MIR_R - 0.05, MIR_H - 0.3, MIR_H + 0.03, 32, "mirador_floor")
for k in range(36):
    t = 2 * math.pi * k / 36
    sd = spur0 - MIR_C
    if abs((t - math.atan2(sd[1], sd[0]) + math.pi) % (2 * math.pi) - math.pi) < 0.35:   # opening to the spur
        continue
    px, py = MIR_C[0] + (MIR_R - 0.2) * math.cos(t), MIR_C[1] + (MIR_R - 0.2) * math.sin(t)
    box(C["cap"], px - 0.09, px + 0.09, py - 0.09, py + 0.09, MIR_H, MIR_H + 0.85, "baluster")
    t2 = 2 * math.pi * (k + 1) / 36
    qx, qy = MIR_C[0] + (MIR_R - 0.2) * math.cos(t2), MIR_C[1] + (MIR_R - 0.2) * math.sin(t2)
    obox(C["cap"], ((px + qx) / 2, (py + qy) / 2), (qx - px, qy - py), 0.22, math.hypot(qx - px, qy - py) + 0.05,
         MIR_H + 0.85, MIR_H + 1.0, "rail")
box(C["wood"], MIR_C[0] - 1.0, MIR_C[0] + 1.0, MIR_C[1] + 1.6, MIR_C[1] + 2.1, MIR_H, MIR_H + 0.45, "mirador_bench")
box(C["trunk"], MIR_C[0] + 3.0, MIR_C[0] + 3.4, MIR_C[1] + 2.6, MIR_C[1] + 3.0, MIR_H - 1, MIR_H + 3.0)
blob(C["leaf2"], (MIR_C[0] + 3.2, MIR_C[1] + 2.8), MIR_H + 4.6, 3.4, 0.7)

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
box(C["lime"], 36.0, 44.0, gy1 - 4.8, gy1 - 0.5, gh - 0.5, gh + 3.6, "parish_home")
gable(C["roof"], 36.0, 44.0, gy1 - 4.8, gy1 - 0.5, gh + 3.6, 1.4, over=0.4)
box(C["door"], 39.4, 40.5, gy1 - 4.86, gy1 - 4.78, gh, gh + 2.2)
for wx in (37.2, 42.2):
    box(C["win"], wx, wx + 0.9, gy1 - 4.86, gy1 - 4.78, gh + 1.0, gh + 2.2)
box(C["shed"], 44.0, 47.4, gy1 - 3.6, gy1 - 0.5, gh, gh + 2.6, "woodshed")
gable(C["roof"], 44.0, 47.4, gy1 - 3.6, gy1 - 0.5, gh + 2.6, 0.7, over=0.3)
box(C["wood"], 44.3, 47.1, gy1 - 3.9, gy1 - 3.6, gh, gh + 1.4, "woodpile")
cyl(C["stone"], (40.0, gy0 + 5.0), 1.0, gh, gh + 0.6, 16, "fountain")
cyl(C["water"], (40.0, gy0 + 5.0), 0.8, gh + 0.6, gh + 0.62, 16)
for k in range(4):                                                     # vegetable beds
    bx = 42.5 + k * 1.6
    box(C["earth"], bx, bx + 1.2, gy0 + 2.5, gy0 + 7.5, gh, gh + 0.3, "bed")
    for j in range(4):
        blob(C["leaf2"], (bx + 0.6, gy0 + 3.1 + j * 1.2), gh + 0.5, 0.45, 0.7)
box(C["pave2"], 39.2, 40.8, gy0, gy1 - 4.8, gh - 0.05, gh + 0.02, "garden_path")
box(C["pave2"], 40.8, GARD["gate"][1], gy0, gy0 + 1.4, gh - 0.05, gh + 0.02, "garden_path_gate")
for (tx, ty, col) in ((34.6, gy0 + 3.0, C["orange"]), (35.0, gy1 - 2.0, C["leaf"]), (50.6, gy1 - 2.5, C["leaf2"]),
                      (50.4, gy0 + 4.0, C["orange"])):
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
scn.render.filepath = str(OUT / "terrace-v6-2x.png")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "terrace-v6.blend"))
bpy.ops.render.render(write_still=True)
print("done", scn.render.resolution_x, scn.render.resolution_y)
