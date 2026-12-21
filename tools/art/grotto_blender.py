"""Grotto v3: the shrine garden and the deep passage behind the church to a cave mouth (Matt 2026-12-21).

Matt: much deeper, wrapping round the back of the church; the shrine garden is the front, the back real tall, dark,
a little spooky, ending at the mouth of an actual cave. The terrace v8 model (tools/art/terrace_v8_blender.py on the
terrace branch, saved as terrace-v8.blend) holds the outside: front wall and arched iron gate, the climbing lane's
retaining wall (west side), the church (tower, nave, transept, apse) and the parish garden's front wall on the hill.
This script opens that .blend, drops v8's token grotto, and builds the inside:
  - front: shrine garden (rock shrine in the NW corner facing the gate, forecourt, benches, votive rack, planting);
  - the passage: squeezes between the shrine and the transept's west arm, past an old half-open iron grille, up
    between the lane wall (rising, 0.27 m east per m north) and the nave, overhung by an amate tree;
  - the back: a yard behind the apse closed by a wall at X46, ending at a sheer rock face (Y42, up to +10.5 under the
    parish garden wall) with the cave mouth west of the apse (seen past it), shut by an iron grate.

    /tmp/bpyenv/bin/python tools/art/grotto_blender.py --base=terrace-v8.blend [--samples=N] [--figures] OUTDIR

Window (square-canvas screen px, 1x): x 500..920, y -940..-170 (420x770; 2x render 840x1540).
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
SX0, SX1, SY0, SY1 = 500, 920, -940, -170
TH = math.atan(0.5)

bpy.ops.wm.open_mainfile(filepath=ARGS["base"])
scn = bpy.context.scene
root = bpy.data.objects["GAME_SCALE"]
# v7's token shrine and trees go; so do the front wall, its bougainvillea and the gate bars (see CUTAWAY below)
DROP = {"grotto_rock", "niche", "virgin", "grotto_wall", "grotto_wall.001", "blob", "blob.001", "blob.002",
        "box.004", "box.005", "box.006", "grotto_front_wall", "grotto_front_wall.001", "grotto_wall_cap",
        "grotto_wall_cap.001"}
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
    pave=(206, 188, 156), flag=(184, 168, 140), dirt=(132, 112, 88), wall=(160, 148, 132), cap=(206, 196, 178),
    rock=(120, 108, 96), rock2=(104, 94, 86), cliff=(92, 84, 78), cave=(18, 16, 20), niche=(70, 72, 92),
    statue=(236, 236, 244), mantle=(120, 160, 214), earth=(124, 100, 74), trunk=(96, 70, 48), amate=(150, 140, 120),
    leaf=(70, 120, 62), leaf2=(96, 146, 70), dark=(46, 78, 50), fern=(80, 140, 70), bougain=(206, 60, 130),
    orange=(230, 150, 60), iron=(52, 50, 54), rust=(120, 70, 46), candle=(250, 214, 90), wood=(140, 98, 62),
    pot=(178, 96, 62), tile=(170, 86, 58), flower=(240, 240, 230), red=(200, 50, 60), fig=(220, 40, 40),
)
GX0, GY0, GH = 20.6, 11.7, 2.5                              # v8 GRT front
G0, G1 = 25.3, 28.5                                         # gate
NAVE_X, TR_X, TR_Y0, TR_Y1, NAVE_Y1, APSE_Y1 = 30.5, 27.5, 20.3, 28.3, 33.3, 38.3
CLIFF_Y, CLIFF_TOP, EAST_X = 42.0, 10.5, 46.0


def lane_x(Y):
    """East face of the climbing lane's retaining wall (terrace thread, v8)."""
    return 19.6 + 0.27 * (Y - 16.2)


# CUTAWAY: the front wall (2.4 m) would hide ~5 m of the garden from the game camera, so inside it is drawn as a
# low course only; the gate piers and arch stay full height (a cut-out the player walks behind).
for x0, x1 in ((GX0, G0), (G1, 29.4)):
    box(C["wall"], x0, x1, GY0 - 0.5, GY0, GH - 0.6, GH + 0.5, "front_course")
    box(C["cap"], x0 - 0.05, x1 + 0.05, GY0 - 0.58, GY0 + 0.08, GH + 0.5, GH + 0.62, "front_course_cap")
box(C["wall"], GX0, GX0 + 0.5, GY0, 19.6, GH - 0.6, GH + 2.4, "west_wall")    # until it meets the lane wall
# lane stream: open question (market thread card), so the guide shows the lane wall's top as plain stone
for o in bpy.data.objects:
    if o.name.startswith("lane_water"):
        o.data.materials.clear(); o.data.materials.append(mat(C["cap"]))

# CUTAWAY, church: from the game camera the church (tower 15 m, nave 9 m, dome) hides the whole passage and the back
# yard. This is its own area, so the church is not drawn (Matt 16:43Z): only a 1 m plinth of its walls stays as the
# passage's east edge, and everything past it is dark (fades out like the edges of the room views).
CUT = GH + 1.0
for o in list(bpy.data.objects):
    if o.type != "MESH" or o.name == "ground" or o.name.startswith(("lane", "climb", "grotto", "gate", "garden")):
        continue
    lc = [Vector(c) for c in o.bound_box]
    cx = (min(v.x for v in lc) + max(v.x for v in lc)) / 2; cy = (min(v.y for v in lc) + max(v.y for v in lc)) / 2
    if 29.0 <= cx <= 49.0 and 8.0 <= cy <= 39.0 and max(v.z for v in lc) > GH + 0.3:
        bpy.data.objects.remove(o, do_unlink=True)
for (col, x0, x1, y0, y1) in (((104, 98, 108), 29.5, 34.1, 8.7, 13.3), ((150, 140, 126), 30.5, 44.0, 9.3, 33.3),
                              ((150, 140, 126), 27.5, 47.0, 20.3, 28.3), ((150, 140, 126), 44.0, 48.6, 11.3, 19.8)):
    box(col, x0, x1, y0, y1, GH - 1, CUT, "church_stub")
    box((14, 12, 16), x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, CUT, CUT + 0.05, "church_cut")
cyl((150, 140, 126), (37.25, 33.3), 5.0, GH - 1, CUT, 24, "apse_stub")
cyl((14, 12, 16), (37.25, 33.3), 4.95, CUT, CUT + 0.05, 24, "apse_cut")

# ---------------------------------------------------------------- front: the shrine garden
RX0, RX1, RY0, RY1 = 21.0, 25.0, 18.6, 21.0                 # rock shrine in the NW corner, facing the gate
NX0, NX1 = 22.3, 23.7
box(C["rock"], RX0, NX0, RY0, RY1, GH, GH + 4.0, "shrine_rock_l")
box(C["rock"], NX1, RX1, RY0, RY1, GH, GH + 4.2, "shrine_rock_r")
box(C["rock"], NX0, NX1, RY0, RY1, GH + 3.2, GH + 4.4, "shrine_lintel")
box(C["rock"], NX0, NX1, RY0 + 0.2, RY1, GH, GH + 1.2, "shrine_ledge")
box(C["niche"], NX0, NX1, RY0 + 0.9, RY0 + 1.0, GH + 1.2, GH + 3.2, "shrine_niche_back")
for (cx, cy, z, r) in ((21.4, 19.4, GH + 3.9, 0.8), (22.4, 19.3, GH + 4.3, 0.9), (23.6, 19.4, GH + 4.5, 0.9),
                       (24.6, 19.4, GH + 4.0, 0.8), (21.3, 18.9, GH + 1.0, 0.6), (24.8, 18.9, GH + 1.1, 0.6)):
    blob(C["rock2"], (cx, cy), z, r, 0.7)
cyl(C["mantle"], (23.0, 19.3), 0.28, GH + 1.2, GH + 2.2, 12, "statue_mantle")
cyl(C["statue"], (23.0, 19.3), 0.2, GH + 1.2, GH + 2.25, 12, "statue")
blob(C["statue"], (23.0, 19.3), GH + 2.5, 0.17, 1.0, name="statue_head")
for k, x in enumerate((22.45, 22.8, 23.2, 23.55)):
    cyl(C["flower"] if k % 2 else C["red"], (x, 18.85), 0.1, GH + 1.2, GH + 1.55, 8, "jar_flowers")
box(C["pave"], 21.0, 26.0, 15.2, RY0 + 0.1, GH - 0.05, GH + 0.02, "forecourt")
box(C["cap"], 21.8, 24.2, 18.1, 18.55, GH, GH + 0.22, "kneeler_step")
box(C["iron"], 24.7, 25.8, 17.4, 17.8, GH, GH + 0.95, "votive_rack")
for k in range(10):
    box(C["candle"], 24.78 + (k % 5) * 0.2, 24.9 + (k % 5) * 0.2, 17.45 + (k // 5) * 0.18, 17.58 + (k // 5) * 0.18,
        GH + 0.95, GH + 1.08, "votive")
for (x0, x1, y0, y1) in ((21.3, 23.3, 15.4, 15.9),):           # bench facing the shrine
    box(C["wood"], x0, x1, y0, y1, GH + 0.42, GH + 0.5, "bench_seat")
    box(C["wood"], x0, x1, y0, y0 + 0.08, GH + 0.5, GH + 0.95, "bench_back")
    for lx in (x0 + 0.05, x1 - 0.12):
        box(C["iron"], lx, lx + 0.07, y0 + 0.05, y0 + 0.12, GH, GH + 0.42)
box(C["earth"], GX0 + 0.5, 24.6, GY0, 15.0, GH - 0.05, GH + 0.12, "bed_front")
for k in range(10):
    blob(C["bougain"], (GX0 + 0.75, GY0 + 0.6 + k * 0.75), GH + 1.6 + 0.6 * (k % 3), 0.5, 0.8)
for k in range(6):
    blob(C["fern"], (21.8 + k * 0.5, 12.4 + (k % 3) * 0.6), GH + 0.5, 0.42, 0.7)
tx, ty = 28.4, 15.6                                           # orange tree by the nave wall
box(C["trunk"], tx - 0.13, tx + 0.13, ty - 0.13, ty + 0.13, GH, GH + 2.2)
blob(C["leaf2"], (tx, ty), GH + 3.0, 1.3, 0.8)
for k in range(6):
    blob(C["orange"], (tx + math.cos(k * 1.05), ty - 0.6 + math.sin(k * 1.05) * 0.3), GH + 2.4 + (k % 3) * 0.35, 0.1, 1.0)
for (px, py) in ((29.8, 17.6), (29.8, 18.8), (29.0, 19.8)):
    cyl(C["pot"], (px, py), 0.28, GH, GH + 0.5, 12, "pot")
    blob(C["fern"], (px, py), GH + 0.95, 0.4, 0.8)

# ---------------------------------------------------------------- the passage: past the shrine, an old grille, up the side
GR0, GR1, GRY = 25.4, 27.0, 23.4                              # old iron grille between the lane wall and the transept
box(C["wall"], lane_x(GRY) - 0.2, GR0, GRY - 0.25, GRY + 0.25, GH - 0.3, GH + 1.3, "passage_wall")
box(C["wall"], GR1, TR_X, GRY - 0.25, GRY + 0.25, GH - 0.3, GH + 1.3, "passage_wall")
for gp in (GR0, GR1):
    box(C["wall"], gp - 0.3, gp + 0.3, GRY - 0.3, GRY + 0.3, GH - 0.3, GH + 2.8, "grille_pier")
for k in range(5):                                            # one leaf hanging half open, rusty
    a = math.radians(55); bx = GR0 + 0.15 + k * 0.16 * math.cos(a); by = GRY + 0.1 + k * 0.16 * math.sin(a)
    box(C["rust"], bx - 0.03, bx + 0.03, by - 0.03, by + 0.03, GH + 0.05, GH + 2.3, "grille_bar")
box(C["rust"], GR0 + 0.1, GR0 + 0.1 + 0.8 * math.cos(math.radians(55)), GRY + 0.05, GRY + 0.1 + 0.8 * math.sin(math.radians(55)),
    GH + 2.25, GH + 2.35, "grille_rail")


def catmull(P, n=12):
    P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out


def path(pts, col, w, name):
    cv = catmull([np.array(p) for p in pts])
    for a, b in zip(cv, cv[1:]):
        obox(col, (a + b) / 2, b - a, w, float(np.linalg.norm(b - a)) + 0.08, GH - 0.05, GH + 0.03, name)


path([(26.9, 11.6), (27.0, 13.4), (26.2, 15.4)], C["flag"], 1.8, "path")                       # gate to forecourt
path([(25.6, 18.0), (26.2, 21.0), (26.2, 23.4), (25.4, 27.0), (26.6, 31.5), (28.0, 36.0), (29.3, 40.6)],
     C["dirt"], 1.3, "trail")                                                                    # on into the dark
for k in range(16):                                           # ferns and moss along the lane wall's foot
    Y = 24.5 + k * 1.05
    blob(C["fern"] if k % 2 else C["dark"], (lane_x(Y) + 0.5, Y), GH + 0.5, 0.5, 0.7)
for k in range(8):                                            # ivy down the nave wall
    blob(C["dark"], (NAVE_X - 0.2, 29.0 + k * 0.55), GH + 1.5 + 2.5 * (k % 3), 0.45, 0.8)
ax, ay = 24.6, 33.6                                           # amate fig, roots over the lane wall, canopy overhead
box(C["amate"], ax - 0.45, ax + 0.45, ay - 0.45, ay + 0.45, GH, GH + 5.5, "amate_trunk")
for k in range(5):
    obox(C["amate"], np.array([ax - 0.5 - 0.3 * k, ay - 1.0 + 0.5 * k]), (1.0, -0.3), 0.18, 1.6, GH + 0.3 * k, GH + 0.3 * k + 0.25, "root")
blob(C["dark"], (ax + 0.6, ay - 0.5), GH + 8.6, 3.2, 0.7, name="amate_canopy")

# ---------------------------------------------------------------- the back: yard behind the apse, rock face, cave mouth
box(C["wall"], 44.0, EAST_X, NAVE_Y1 - 0.4, NAVE_Y1, GH - 0.6, GH + 3.4, "back_east_wall")
box(C["wall"], EAST_X - 0.5, EAST_X, NAVE_Y1, CLIFF_Y + 0.2, GH - 0.6, GH + 3.4, "back_east_wall")
cx0 = lane_x(CLIFF_Y) - 0.4
box(C["cliff"], cx0, EAST_X, CLIFF_Y - 0.4, 46.0, GH - 0.6, CLIFF_TOP - 0.2, "rock_face")
for k in range(14):
    X = cx0 + 0.6 + k * (EAST_X - cx0 - 1.0) / 13
    blob(C["rock2"] if k % 2 else C["cliff"], (X, CLIFF_Y - 0.2), GH + 2.5 + 3.6 * ((k * 7) % 5) / 4, 0.9, 0.8)
MX0, MX1 = 27.6, 31.0                                         # cave mouth, west of the apse (seen past it)
box(C["cave"], MX0, MX1, CLIFF_Y - 0.55, CLIFF_Y - 0.45, GH, GH + 3.2, "cave_mouth")
blob(C["cave"], ((MX0 + MX1) / 2, CLIFF_Y - 0.5), GH + 3.6, 1.7, 0.45, name="cave_mouth_arch")
for k in range(9):                                            # iron grate across the mouth
    bx = MX0 + 0.2 + k * (MX1 - MX0 - 0.4) / 8
    box(C["iron"], bx - 0.04, bx + 0.04, CLIFF_Y - 0.85, CLIFF_Y - 0.75, GH, GH + 3.3, "cave_grate")
for zz in (GH + 0.3, GH + 1.6, GH + 3.0):
    box(C["iron"], MX0, MX1, CLIFF_Y - 0.86, CLIFF_Y - 0.74, zz, zz + 0.08, "cave_grate_rail")
for (dx, dy) in ((28.2, 40.4), (30.4, 40.5)):                 # a few candles left at the grate
    cyl(C["candle"], (dx, dy), 0.07, GH, GH + 0.2, 8, "mouth_candle")
for k in range(4):                                            # church junk behind the apse
    box(C["tile"], 39.5 + k * 0.5, 39.9 + k * 0.5, 39.6, 40.4, GH, GH + 0.5 + 0.1 * k, "tile_stack")
box(C["wood"], 34.0, 35.4, 39.4, 40.1, GH, GH + 0.6, "barrow")
box(C["wood"], 42.4, 44.6, 40.6, 41.0, GH, GH + 0.9, "old_pew")
bx_, by_ = 44.0, 37.0                                         # a dark tree in the back corner
box(C["trunk"], bx_ - 0.2, bx_ + 0.2, by_ - 0.2, by_ + 0.2, GH, GH + 4.0)
blob(C["dark"], (bx_, by_), GH + 6.0, 2.2, 0.8)

if FIG:   # player-size figures (1.7 m) for the review sheet only, never in Chat's guide
    for (fx, fy) in ((26.9, 12.8), (23.0, 16.8), (26.4, 30.0), (29.3, 39.6)):
        box(C["fig"], fx - 0.25, fx + 0.25, fy - 0.15, fy + 0.15, GH, GH + 1.45, "figure")
        blob(C["fig"], (fx, fy), GH + 1.75, 0.15, 1.0)

# camera: game camera over the window
cam = scn.camera
cam.data.ortho_scale = (SX1 - SX0) / 26
up = Vector((0, math.sin(TH), math.cos(TH))); fwd = Vector((0, math.cos(TH), -math.sin(TH)))
cam.location = Vector(((SX0 + SX1) / 2 / 26, 0, 0)) + up * (-((SY0 + SY1) / 2) / 26) - fwd * 900
scn.cycles.samples = int(ARGS.get("samples", 24))
scn.render.resolution_x, scn.render.resolution_y = (SX1 - SX0) * 2, (SY1 - SY0) * 2
name = "grotto-v3-figures-2x.png" if FIG else "grotto-v3-2x.png"
scn.render.filepath = str(OUT / name)
if not FIG:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "grotto-v3.blend"))
bpy.ops.render.render(write_still=True)
print("done", name)
