"""Grotto v2: the walled shrine garden west of the bell tower, inside view at real scale (Matt 2026-12-21).

The terrace v7 model (tools/art/terrace_v7_blender.py on the terrace branch, saved as terrace-v7.blend) already holds
the grotto's outside: front wall with the arched iron gate, the west wall under the climbing lane, the tower and
transept to the east. This script opens that .blend, drops v7's token shrine and trees, builds the inside at real
size (rock shrine set into a retaining back wall, forecourt, curving flagstone path from the gate, benches, votive
rack, planting) and renders it from the game camera for the Chat pack.

    /tmp/bpyenv/bin/python tools/art/grotto_blender.py --base=terrace-v7.blend [--samples=N] [--figures] OUTDIR

Window (square-canvas screen px, 1x): x 500..800, y -540..-170 (300x370; 2x render 600x740).
Plan coords as in village_data.py: screen x = 26 X, screen y = -(13 Y + 26 h).
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ARGS = {a.split("=")[0][2:]: a.split("=")[1] for a in sys.argv if a.startswith("--") and "=" in a}
FIG = "--figures" in sys.argv
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
SX0, SX1, SY0, SY1 = 500, 800, -540, -170
TH = math.atan(0.5)

bpy.ops.wm.open_mainfile(filepath=ARGS["base"])
scn = bpy.context.scene
root = bpy.data.objects["GAME_SCALE"]
# v7's token shrine and trees go; so do the front wall, its bougainvillea and the gate bars (see CUTAWAY below)
DROP = {"grotto_rock", "niche", "virgin", "blob", "blob.001", "blob.002", "box.003", "box.004", "box.005",
        "grotto_front_wall", "grotto_front_wall.001", "grotto_wall_cap", "grotto_wall_cap.001"}
DROP |= {f"blob.{k:03d}" for k in range(3, 10)} | {"gate_bar"} | {f"gate_bar.{k:03d}" for k in range(1, 9)}
for n in DROP:
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
MATS = {}
N_ = [0]


def mat(col):
    key = "g" + str(col)
    if key not in MATS:
        m = bpy.data.materials.new(key); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in col], 1)
        b.inputs["Roughness"].default_value = 1.0
        MATS[key] = m
    return MATS[key]


def mesh(name, verts, faces, col, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); o.parent = root
    o.data.materials.append(mat(col))
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(col, x0, x1, y0, y1, z0, z1, name="gbox"):
    N_[0] += 1
    e = 0.002 * (1 + N_[0] % 4)
    x0, x1, y0, y1, z0, z1 = x0 + e, x1 - e, y0 + e, y1 - e, z0 + e, z1 - e
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(name, v, f, col)


def obox(col, c, d, lat, along, z0, z1, name="gobox"):
    N_[0] += 1
    e = 0.002 * (1 + N_[0] % 4)
    d = np.asarray(d, float); d = d / np.linalg.norm(d); r = np.array([d[1], -d[0]])
    hl, hw = along / 2 - e, lat / 2 - e
    pts = [c - d * hl - r * hw, c - d * hl + r * hw, c + d * hl + r * hw, c + d * hl - r * hw]
    v = [(p[0], p[1], z0 + e) for p in pts] + [(p[0], p[1], z1 - e) for p in pts]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(name, v, f, col)


def cyl(col, c, r, z0, z1, n=16, name="gcyl"):
    v = [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n), z) for z in (z0, z1)
         for k in range(n)]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return mesh(name, v, f, col)


def blob(col, c, z, r, squash=0.8, n=16, rings=6, name="gblob"):
    zc = z - r * squash * 0.35
    v = []
    for j in range(-rings, rings + 1):
        a = (math.pi / 2) * j / rings
        for k in range(n):
            t = 2 * math.pi * k / n
            v.append((c[0] + r * math.cos(a) * math.cos(t), c[1] + r * math.cos(a) * math.sin(t), zc + r * squash * math.sin(a)))
    f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(2 * rings) for k in range(n)]
    return mesh(name, v, f, col, smooth=True)


C = dict(
    pave=(206, 188, 156), flag=(184, 168, 140), wall=(160, 148, 132), cap=(206, 196, 178), rock=(120, 108, 96),
    rock2=(104, 94, 86), niche=(70, 72, 92), statue=(236, 236, 244), mantle=(120, 160, 214), earth=(124, 100, 74),
    trunk=(96, 70, 48), leaf=(70, 120, 62), leaf2=(96, 146, 70), fern=(80, 140, 70), bougain=(206, 60, 130),
    orange=(230, 150, 60), guava=(200, 210, 120), iron=(52, 50, 54), candle=(250, 214, 90), wood=(140, 98, 62),
    pot=(178, 96, 62), flower=(240, 240, 230), red=(200, 50, 60), fig=(220, 40, 40),
)
GX0, GX1, GY0, GY1, GH = 20.6, 29.2, 11.7, 23.6, 2.5      # v7 GRT
G0, G1 = 25.3, 28.5                                         # gate

# CUTAWAY: the front wall (2.4 m) would hide ~5 m of the garden from the game camera, so inside the grotto it is
# drawn as a low course only; the gate piers and arch stay full height (a cut-out the player walks behind).
for x0, x1 in ((GX0, G0), (G1, GX1)):
    box(C["wall"], x0, x1, GY0 - 0.5, GY0, GH - 0.6, GH + 0.5, "front_course")
    box(C["cap"], x0 - 0.05, x1 + 0.05, GY0 - 0.58, GY0 + 0.08, GH + 0.5, GH + 0.62, "front_course_cap")
# lane stream: open question (market thread card), so the guide shows the lane wall's top as plain stone
for o in bpy.data.objects:
    if o.name.startswith("lane_water"):
        o.data.materials.clear(); o.data.materials.append(mat(C["cap"]))
# beyond the back wall the ground stays at +2.5 until ~Y42 (terrace v8): neighbours' trees, no bank
for (tx, ty, r) in ((22.0, 26.0, 1.8), (25.6, 27.2, 2.2), (28.6, 25.6, 1.7)):
    box(C["trunk"], tx - 0.15, tx + 0.15, ty - 0.15, ty + 0.15, GH, GH + 3.2)
    blob(C["leaf"], (tx, ty), GH + 4.4, r, 0.8)

# rock shrine (Lourdes-style stacked stone) set into the back wall: two piers, lintel, deep niche, ledge
RX0, RX1, RY0 = 22.2, 27.8, 21.3
NX0, NX1 = 24.2, 25.8
box(C["rock"], RX0, NX0, RY0, GY1 - 0.5, GH, GH + 4.1, "shrine_rock_l")
box(C["rock"], NX1, RX1, RY0, GY1 - 0.5, GH, GH + 4.3, "shrine_rock_r")
box(C["rock"], NX0, NX1, RY0, GY1 - 0.5, GH + 3.3, GH + 4.5, "shrine_lintel")
box(C["rock"], NX0, NX1, RY0 + 0.2, GY1 - 0.5, GH, GH + 1.2, "shrine_ledge")
box(C["niche"], NX0, NX1, GY1 - 0.9, GY1 - 0.5, GH + 1.2, GH + 3.3, "shrine_niche_back")
for (cx, cy, z, r) in ((22.6, 22.0, GH + 4.0, 0.8), (23.5, 21.8, GH + 4.4, 0.9), (25.0, 21.9, GH + 4.7, 0.9),
                       (26.5, 21.8, GH + 4.5, 0.9), (27.4, 22.0, GH + 4.1, 0.8), (22.4, 21.6, GH + 1.0, 0.6),
                       (27.6, 21.6, GH + 1.2, 0.7)):
    blob(C["rock2"], (cx, cy), z, r, 0.7)
cyl(C["mantle"], (25.0, 22.4), 0.28, GH + 1.2, GH + 2.2, 12, "statue_mantle")
cyl(C["statue"], (25.0, 22.4), 0.2, GH + 1.2, GH + 2.25, 12, "statue")
blob(C["statue"], (25.0, 22.4), GH + 2.5, 0.17, 1.0, name="statue_head")
for k, x in enumerate((24.4, 24.75, 25.25, 25.6)):                 # flowers in jars on the ledge
    cyl(C["flower"] if k % 2 else C["red"], (x, 21.75), 0.1, GH + 1.2, GH + 1.55, 8, "jar_flowers")
for (fx, fy) in ((22.5, 21.0), (27.5, 21.0), (23.3, 20.9), (26.7, 20.9)):  # ferns and pots at the rock's foot
    blob(C["fern"], (fx, fy), GH + 0.6, 0.45, 0.7)

# forecourt, kneeler, votive rack, benches
box(C["pave"], 22.0, 28.2, 17.6, RY0 + 0.1, GH - 0.05, GH + 0.02, "forecourt")
box(C["cap"], 23.4, 26.6, 20.7, 21.15, GH, GH + 0.22, "kneeler_step")
box(C["iron"], 26.9, 28.0, 19.9, 20.3, GH, GH + 0.95, "votive_rack")
for k in range(10):
    box(C["candle"], 26.98 + (k % 5) * 0.2, 27.1 + (k % 5) * 0.2, 19.95 + (k // 5) * 0.18, 20.08 + (k // 5) * 0.18,
        GH + 0.95, GH + 1.08, "votive")
for (x0, x1, y0, y1, facing) in ((21.6, 22.2, 17.9, 19.9, "E"), (22.6, 24.4, 17.7, 18.2, "N")):
    box(C["wood"], x0, x1, y0, y1, GH + 0.42, GH + 0.5, "bench_seat")
    for (lx, ly) in ((x0 + 0.05, y0 + 0.05), (x1 - 0.12, y1 - 0.12)):
        box(C["iron"], lx, lx + 0.07, ly, ly + 0.07, GH, GH + 0.42)
    if facing == "E":
        box(C["wood"], x0, x0 + 0.08, y0, y1, GH + 0.5, GH + 0.95, "bench_back")
    else:
        box(C["wood"], x0, x1, y0, y0 + 0.08, GH + 0.5, GH + 0.95, "bench_back")

# flagstone path: gate, curving up and left to the forecourt (curves, not angles)
pts = [np.array(p) for p in ((26.9, 11.6), (27.1, 13.6), (26.4, 15.6), (25.2, 17.7))]


def catmull(P, n=12):
    P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out


cv = catmull(pts)
for a, b in zip(cv, cv[1:]):
    obox(C["flag"], (a + b) / 2, b - a, 1.8, float(np.linalg.norm(b - a)) + 0.08, GH - 0.05, GH + 0.03, "path")

# planting: beds along the walls, orange tree (west), guava (east), bougainvillea up the west wall, pots by the tower
box(C["earth"], GX0 + 0.5, 25.6, GY0, 17.4, GH - 0.05, GH + 0.12, "bed_west")
box(C["earth"], 27.9, GX1, 13.8, 17.4, GH - 0.05, GH + 0.12, "bed_east")
for (tx, ty, r, fruit) in ((22.4, 13.4, 1.4, "orange"),):
    box(C["trunk"], tx - 0.13, tx + 0.13, ty - 0.13, ty + 0.13, GH, GH + 2.2)
    blob(C["leaf2"] if fruit == "orange" else C["leaf"], (tx, ty), GH + 3.0, r, 0.8)
    for k in range(6):
        a = k * 1.05
        blob(C[fruit], (tx + math.cos(a) * r * 0.8, ty - 0.6 + math.sin(a) * 0.3), GH + 2.4 + (k % 3) * 0.35, 0.1, 1.0)
for k in range(12):
    blob(C["bougain"], (GX0 + 0.75, GY0 + 0.8 + k * 0.85), GH + 1.6 + 0.6 * (k % 3), 0.55, 0.8)
for k in range(6):
    blob(C["fern"], (23.0 + k * 0.45 + (k % 2) * 0.2, 12.4 + (k % 3) * 0.5), GH + 0.5, 0.42, 0.7)
for (px, py) in ((28.9, 14.4), (28.9, 15.6), (28.9, 16.8), (28.3, 21.0)):
    cyl(C["pot"], (px, py), 0.28, GH, GH + 0.5, 12, "pot")
    blob(C["fern"], (px, py), GH + 0.95, 0.4, 0.8)

if FIG:   # player-size figures (1.7 m) for the review sheet only, never in Chat's guide
    for (fx, fy) in ((26.9, 12.8), (25.0, 19.4)):
        box(C["fig"], fx - 0.25, fx + 0.25, fy - 0.15, fy + 0.15, GH, GH + 1.45, "figure")
        blob(C["fig"], (fx, fy), GH + 1.75, 0.15, 1.0)

# camera: game camera over the window
cam = scn.camera
cam.data.ortho_scale = (SX1 - SX0) / 26
up = Vector((0, math.sin(TH), math.cos(TH))); fwd = Vector((0, math.cos(TH), -math.sin(TH)))
cam.location = Vector(((SX0 + SX1) / 2 / 26, 0, 0)) + up * (-((SY0 + SY1) / 2) / 26) - fwd * 900
scn.cycles.samples = int(ARGS.get("samples", 24))
scn.render.resolution_x, scn.render.resolution_y = (SX1 - SX0) * 2, (SY1 - SY0) * 2
name = "grotto-v2-figures-2x.png" if FIG else "grotto-v2-2x.png"
scn.render.filepath = str(OUT / name)
if not FIG:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "grotto-v2.blend"))
bpy.ops.render.render(write_still=True)
print("done", name)
