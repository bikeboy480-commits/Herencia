"""Climbing lane 3D blockout in Blender (run with a Python that has `bpy`, e.g. pip install bpy).

    python tools/art/climbing_lane_blender.py OUTDIR

Builds the lane from Matt's step reference: a wide stepped lane whose flights climb straight up the
screen and whose flat landings jog sideways to the right, a tall stone retaining wall on the right with
the stream channel along its top, hillside below it, and stepped terraces with houses and small side
stairs on the left only. Renders from the game camera (orthographic, yaw 0, heights full, depth half,
52 px/m at 2x) with a sun, and saves the .blend.

Units: metres. x east, y north (up the screen), z up. Screen up (in metres) = 0.5 * y + z.
The whole scene sits under the empty GAME_SCALE (1, 1.118, 1.118) so an orthographic camera tilted
26.57 deg reproduces the game's depth-half projection; set its scale to 1 to see true proportions.
"""
import math
import sys
from pathlib import Path

import bpy

OUT = Path(sys.argv[-1])
OUT.mkdir(parents=True, exist_ok=True)
W_PX, H_PX, PPM = 2048, 2176, 52          # 2x canvas, pixels per metre at 2x
W_M, H_M = W_PX / PPM, H_PX / PPM          # 39.4 m wide, 41.8 "screen metres" tall
TH = math.atan(0.5)
K = 1 / math.cos(TH)                       # 1.118

# ------------------------------------------------------------------ scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
root = bpy.data.objects.new("GAME_SCALE", None)
scn.collection.objects.link(root)
root.scale = (1, K, K)

MATS = {}


def mat(name, rgb):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1)
    b.inputs["Roughness"].default_value = 1.0
    MATS[name] = m
    return m


C = dict(step=(196, 184, 166), riser=(150, 138, 122), cobble=(176, 166, 150), curb=(214, 206, 188),
         wall=(150, 142, 130), plaster=(222, 204, 168), water=(70, 140, 205), hill=(112, 140, 78),
         dirt=(160, 112, 72), roof=(178, 88, 58), door=(86, 56, 40), win=(52, 44, 44), trunk=(92, 66, 46),
         leaf=(76, 120, 60), bloom=(200, 70, 140), awning=(226, 150, 70), lamp=(40, 40, 44), rock=(140, 134, 124))
HOUSE = [(230, 214, 190), (214, 150, 120), (120, 170, 160), (226, 196, 120), (200, 120, 140), (150, 160, 200),
         (236, 236, 228), (200, 170, 130)]


BOX_N = [0]


def box(name, x0, x1, y0, y1, z0, z1, col):
    # tiny per-box inset so faces of neighbouring boxes never coincide (Cycles renders coplanar faces black)
    BOX_N[0] += 1
    e = 0.002 * (1 + BOX_N[0] % 4)
    x0, x1, y0, y1 = x0 + e, x1 - e, y0 + e, y1 - e
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (x1 - x0, y1 - y0, z1 - z0)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    o.data.materials.append(mat(col if isinstance(col, str) else str(col), C[col] if isinstance(col, str) else col))
    o.parent = root
    return o


def prism_roof(name, x0, x1, y0, y1, z0, rise, col="roof"):
    """Gable roof, ridge running east-west, eaves overhang 0.3 m."""
    import bmesh
    x0 -= 0.3; x1 += 0.3; y0 -= 0.4; y1 += 0.3
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    ym = (y0 + y1) / 2
    v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                   (x0, ym, z0 + rise), (x1, ym, z0 + rise))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bm.normal_update()
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    scn.collection.objects.link(o)
    o.data.materials.append(mat(col, C[col]))
    o.parent = root
    return o


def house(name, x0, x1, y0, depth, z0, height, col, shop=None):
    box(name, x0, x1, y0, y0 + depth, z0, z0 + height, col)
    prism_roof(name + "_roof", x0, x1, y0, y0 + depth, z0 + height, 1.4)
    w = x1 - x0
    dx = x0 + w * 0.3
    box(name + "_door", dx - 0.5, dx + 0.5, y0 - 0.05, y0, z0, z0 + 2.2, "door")
    wx = x0 + w * 0.72
    box(name + "_win", wx - 0.45, wx + 0.45, y0 - 0.05, y0, z0 + 1.0, z0 + 2.2, "win")
    if height > 4:
        for ux in (dx, wx):
            box(name + "_upwin", ux - 0.45, ux + 0.45, y0 - 0.05, y0, z0 + 3.4, z0 + 4.6, "win")
    if shop:
        box(name + "_awning", dx - 1.2, dx + 1.8, y0 - 0.9, y0, z0 + 2.5, z0 + 2.7, "awning")
    LABELS.append((shop or "", (x0 + x1) / 2, y0, z0 + height + 1.6, bool(shop)))


def tree(x, y, z, trunk=2.2, r=1.6, col="leaf"):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=trunk, location=(x, y, z + trunk / 2))
    t = bpy.context.active_object; t.data.materials.append(mat("trunk", C["trunk"])); t.parent = root
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(x, y, z + trunk + r * 0.7))
    s = bpy.context.active_object; s.data.materials.append(mat(col, C[col])); s.parent = root
    bpy.ops.object.shade_flat()


def lamp(x, y, z):
    box("lamp_post", x - 0.08, x + 0.08, y - 0.08, y + 0.08, z, z + 3.4, "lamp")
    box("lamp_head", x - 0.22, x + 0.22, y - 0.22, y + 0.22, z + 3.4, z + 3.9, "lamp")


def rock(x, y, z, r):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(x, y, z + r * 0.3))
    o = bpy.context.active_object; o.scale = (1.3, 1, 0.7)
    o.data.materials.append(mat("rock", C["rock"])); o.parent = root


LABELS = []

# ------------------------------------------------------------------ the lane
RISE, TREAD, N = 0.17, 0.45, 12            # one flight = 12 steps: 2.04 m up, 5.4 m deep
LANE_W = 5.5
FLIGHT_X = [7.0, 10.5, 14.5, 19.0, 24.0]   # west edge of each flight: landings jog right
LAND_D = 3.0
PAR_W, PAR_H = 0.8, 0.7                    # right parapet (stream channel on top)

y = 8.0
z = 0.0
lane = []                                  # (kind, x0, x1, y0, y1, z)
for i, fx in enumerate(FLIGHT_X):
    for s in range(N):
        sy0, sy1 = y + s * TREAD, y + (s + 1) * TREAD
        top = z + (s + 1) * RISE
        box(f"step_{i}_{s}", fx, fx + LANE_W, sy0, sy1, -1, top, "step")
        box(f"nose_{i}_{s}", fx, fx + LANE_W, sy0 - 0.03, sy0 + 0.06, top - RISE, top + 0.01, "riser")
        # west curb and east parapet step with the flight
        box(f"curb_{i}_{s}", fx - 0.35, fx, sy0, sy1, -1, top + 0.3, "curb")
        box(f"par_{i}_{s}", fx + LANE_W, fx + LANE_W + PAR_W, sy0, sy1, -3, top + PAR_H, "wall")
        box(f"water_{i}_{s}", fx + LANE_W + 0.25, fx + LANE_W + 0.55, sy0, sy1, top + PAR_H - 0.12,
            top + PAR_H + 0.01, "water")
    lane.append(("flight", fx, fx + LANE_W, y, y + N * TREAD, z))
    y += N * TREAD
    z += N * RISE
    if i < len(FLIGHT_X) - 1:
        nx = FLIGHT_X[i + 1]
        lx0, lx1 = fx, nx + LANE_W
        box(f"landing_{i + 1}", lx0, lx1, y, y + LAND_D, -1, z, "cobble")
        box(f"lcurb_{i + 1}", lx0 - 0.35, lx0, y, y + LAND_D, -1, z + 0.3, "curb")
        # parapet: along the jog (south face, east of the flight below) and up the east side
        box(f"lpar_s_{i + 1}", fx + LANE_W, lx1 + PAR_W, y - PAR_W, y, -3, z + PAR_H, "wall")
        box(f"lwat_s_{i + 1}", fx + LANE_W + 0.56, lx1 + 0.55, y - 0.55, y - 0.25, z + PAR_H - 0.12,
            z + PAR_H + 0.01, "water")
        box(f"lpar_e_{i + 1}", lx1, lx1 + PAR_W, y, y + LAND_D, -3, z + PAR_H, "wall")
        box(f"lwat_e_{i + 1}", lx1 + 0.25, lx1 + 0.55, y - 0.25, y + LAND_D, z + PAR_H - 0.12,
            z + PAR_H + 0.01, "water")
        lane.append(("landing", lx0, lx1, y, y + LAND_D, z))
        LABELS.append((f"landing {i + 1}", (lx0 + lx1) / 2, y + LAND_D / 2, z, False))
        y += LAND_D
TOP_Y, TOP_Z = y, z                         # 47.0, 10.2
# top: the lane levels out and runs off to the right (to the look-out / upper village)
box("top_road", 0, W_M + 1, TOP_Y, TOP_Y + 4, -1, TOP_Z, "cobble")
box("top_par", FLIGHT_X[-1] + LANE_W, W_M + 1, TOP_Y - PAR_W, TOP_Y, -3, TOP_Z + PAR_H, "wall")
LABELS.append(("top: out to the right", 32, TOP_Y + 2, TOP_Z, True))

# bottom: little plaza at the lane foot with the arch from the church terrace
box("plaza", -1, W_M + 1, -2, 8, -1, 0, "cobble")
box("arch_l", 6.2, 7.0, 6.6, 7.4, 0, 4.2, "plaster")
box("arch_r", 12.5, 13.3, 6.6, 7.4, 0, 4.2, "plaster")
box("arch_top", 6.2, 13.3, 6.55, 7.45, 3.4, 4.4, "plaster")
LABELS.append(("from the church terrace", 9.7, 6.0, 0.4, True))

# ------------------------------------------------------------------ right: hillside under the wall
import bmesh  # noqa: E402


def lane_z(yy):
    if yy <= 8:
        return 0.0
    t = 0.0
    yy0 = 8.0
    for i in range(len(FLIGHT_X)):
        f = N * TREAD
        if yy <= yy0 + f:
            return t + (yy - yy0) / TREAD * RISE
        yy0 += f; t += N * RISE
        if i < len(FLIGHT_X) - 1:
            if yy <= yy0 + LAND_D:
                return t
            yy0 += LAND_D
    return t


me = bpy.data.meshes.new("hillside")
bm = bmesh.new()
NX, NY = 48, 70
X0, X1, Y0, Y1 = 8.0, W_M + 1, -2.0, 62.0
grid = []
for j in range(NY + 1):
    row = []
    for i in range(NX + 1):
        gx = X0 + (X1 - X0) * i / NX
        gy = Y0 + (Y1 - Y0) * j / NY
        hz = max(-0.5, lane_z(gy + 4) - 4.0 - 0.18 * max(0, gx - 12) + 0.4 * math.sin(gx * 0.7) * math.cos(gy * 0.5))
        row.append(bm.verts.new((gx, gy, hz)))
    grid.append(row)
for j in range(NY):
    for i in range(NX):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bm.to_mesh(me)
hill = bpy.data.objects.new("hillside", me)
scn.collection.objects.link(hill)
hill.data.materials.append(mat("hill", C["hill"]))
hill.parent = root
for x, yy, r in ((22, 14, 0.8), (30, 10, 1.1), (35, 22, 0.9), (27, 26, 0.7), (37, 34, 1.0), (31, 40, 0.8)):
    hz = max(-0.5, lane_z(yy + 4) - 4.0 - 0.18 * max(0, x - 12))
    rock(x, yy, hz, r)
for x, yy, col in ((21, 6, "leaf"), (33, 16, "leaf"), (26, 20, "bloom"), (38, 26, "leaf"), (33, 36, "bloom")):
    hz = max(-0.5, lane_z(yy + 4) - 4.0 - 0.18 * max(0, x - 12))
    tree(x, yy, hz, 2.6, 1.8, col)
LABELS.append(("retaining wall, stream on top", 27, 12, lane_z(16) - 2.0, False))

# ------------------------------------------------------------------ left: terraces, side streets, houses
# terrace = flat block at a level, with a stone retaining wall as its south face
def terrace(name, x0, x1, y0, y1, ztop, col="cobble", face="wall"):
    box(name, x0, x1, y0, y1, -1, ztop, col)
    box(name + "_face", x0, x1, y0 - 0.3, y0, -1, ztop + 0.25, face)


L = [l for l in lane if l[0] == "landing"]    # landing 1..4: y0, z
# lowest corner: tiendita on the plaza, west of the lane foot
house("tiendita", 0.3, 5.8, 8.0, 4.5, 0, 3.6, HOUSE[4], "tiendita")
# side street 1 at landing 1 level, row of houses behind it
k, x0, x1, ly0, ly1, lz = L[0]
terrace("street1", -1, x0 - 0.35, ly0 - 0.5, ly1 + 1.0, lz)
LABELS.append(("side street 1  <-", 3.5, ly0 + 2, lz, False))
row_y = ly1 + 1.0
for n, (hx0, hx1, ht, shop) in enumerate(((0.0, 3.3, 5.6, None), (5.0, 9.0, 3.6, "tortilleria"))):
    terrace(f"lot1_{n}", hx0, hx1, row_y, row_y + 6.5, lz, "cobble", "cobble")
    house(f"house1_{n}", hx0, hx1, row_y, 4.4, lz, ht, HOUSE[n + 1], shop)
# small side stair between those houses up to the garden terrace behind (landing 2 level)
sx0 = 3.4
for s in range(12):
    box(f"side1_{s}", sx0, sx0 + 1.5, row_y + s * 0.35, row_y + (s + 1) * 0.35, -1, lz + (s + 1) * RISE, "step")
k2, _, _, l2y0, l2y1, l2z = L[1]
terrace("garden2", -1, FLIGHT_X[1] - 0.35, row_y + 4.2, L[2][3] - 0.5, l2z, "dirt", "plaster")
tree(2.0, row_y + 6.5, l2z, 2.0, 1.4, "leaf")
# side street 3 at landing 3 level
k, x0, x1, ly0, ly1, lz = L[2]
terrace("street3", -1, x0 - 0.35, ly0 - 0.5, ly1 + 1.0, lz)
LABELS.append(("side street 2  <-", 6.0, ly0 + 2, lz, False))
row_y = ly1 + 1.0
for n, (hx0, hx1, ht, shop) in enumerate(((0.0, 4.0, 3.6, None), (4.2, 8.6, 5.8, "fonda"),
                                          (10.6, 14.4, 3.6, "papeleria"), (14.6, 18.6, 5.2, None))):
    terrace(f"lot3_{n}", hx0, hx1, row_y, row_y + 6.5, lz, "cobble", "cobble")
    house(f"house3_{n}", hx0, hx1, row_y, 4.4, lz, ht, HOUSE[(n + 3) % 8], shop)
for s in range(12):
    box(f"side3_{s}", 8.8, 10.4, row_y + s * 0.35, row_y + (s + 1) * 0.35, -1, lz + (s + 1) * RISE, "step")
k4, _, _, l4y0, l4y1, l4z = L[3]
terrace("garden4", -1, FLIGHT_X[3] - 0.35, row_y + 4.2, TOP_Y - 0.4, l4z, "dirt", "plaster")
tree(12.0, row_y + 6.0, l4z, 2.2, 1.5, "bloom")
# top row of houses above the top road (scenery)
for n, (hx0, hx1, ht) in enumerate(((0.4, 4.6, 5.4), (5.0, 9.4, 3.8), (9.8, 14.6, 5.8), (15.0, 19.2, 3.8),
                                     (19.6, 24.2, 5.4))):
    terrace(f"lot_top_{n}", hx0, hx1, TOP_Y + 4, TOP_Y + 10, TOP_Z, "cobble", "cobble")
    house(f"house_top_{n}", hx0, hx1, TOP_Y + 4, 4.6, TOP_Z, ht, HOUSE[(n + 5) % 8])
# hill behind everything
terrace("backhill", -1, W_M + 1, TOP_Y + 10, 90, TOP_Z + 2, "hill", "hill")
tree(28, TOP_Y + 5.5, TOP_Z, 2.6, 2.0)
tree(35, TOP_Y + 6.5, TOP_Z, 2.4, 1.8, "bloom")

for i, l in enumerate(lane):
    if l[0] == "landing":
        lamp(l[1] + 0.6, l[3] + 0.5, l[5])

# ------------------------------------------------------------------ camera, sun, render
cam_d = bpy.data.cameras.new("game_camera")
cam_d.type = "ORTHO"
cam_d.sensor_fit = "HORIZONTAL"
cam_d.ortho_scale = W_M
cam_d.clip_end = 1000
cam = bpy.data.objects.new("game_camera", cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
# frame centre: screen up = H_M / 2  -> world point (W_M/2, 0, (H_M/2) / cos TH) in scaled space
tx, tz = W_M / 2, (H_M / 2) / math.cos(TH)
d = (0, math.cos(TH), -math.sin(TH))
cam.location = (tx - d[0] * 200, -d[1] * 200, tz - d[2] * 200)

sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = 4.5
sun_d.angle = math.radians(2)
sun = bpy.data.objects.new("sun", sun_d)
scn.collection.objects.link(sun)
# light from the upper left of the screen (north-west, high): treads lit, risers in shade, shadows fall down-right
from mathutils import Vector  # noqa: E402
sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat("Z", "Y").to_euler()

world = bpy.data.worlds.new("sky")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
scn.world = world

scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--samples=")), 24))
scn.cycles.use_denoising = True
scn.view_settings.view_transform = "Standard"
scn.render.resolution_x, scn.render.resolution_y = W_PX, H_PX
scn.render.resolution_percentage = 100
scn.render.filepath = str(OUT / "lane-blender-2x.png")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "climbing-lane.blend"))
bpy.ops.render.render(write_still=True)

# label positions for the overlay script
import json  # noqa: E402
lab = [{"text": t, "px": round(x * PPM), "py": round(H_PX - (0.5 * yy + zz) * PPM), "shop": s}
       for t, x, yy, zz, s in LABELS if t]
(OUT / "labels.json").write_text(json.dumps(lab, indent=1))
print("done", len(bpy.data.objects), "objects")
