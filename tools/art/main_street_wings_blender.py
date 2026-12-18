"""Main street wings guide (Blender). Matt 2026-12-18: widen main street 256 px each side so its side streets
carry on and fade slowly instead of stopping at the section edge.

python tools/art/main_street_wings_blender.py [--samples=N] OUTDIR

New section = 1200 x 1088 at 1x (old 688 section sits at x 256..944, i.e. world x 400..1600, y 1056..2144).
Writes OUTDIR/wings-ground-1x.png (flat band plan of the ground), wings-render-2x.png (buildings + shadows,
transparent), wings.blend. tools/art/main_street_wings_compose.py turns them into the guide sheets.
Camera as the other Blender guides: orthographic, pitch atan(0.5), 52 px/m at 2x, screen up = 0.5*Y + z.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # noqa: F401  (import after bpy)
from mathutils import Vector
from PIL import Image, ImageDraw

OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=True)
REPO = Path(__file__).resolve().parents[2]
W, H, WING = 1200, 1088, 256          # 1x px
PPM = 52                               # 2x px per metre
W_M, H_M = W * 2 / PPM, H * 2 / PPM
TH = math.atan(0.5); K = 1 / math.cos(TH)
STOREY = 90 / 26                       # size table: storey 90 px at 1x

# ------------------------------------------------------------------ ground bands (section-local y, measured on the
# painted edge columns of art/painted/main_street/ground.png, same both sides)
COL = dict(cobble=(124, 122, 126), side=(226, 214, 190), lot=(176, 150, 112), grass=(112, 150, 80),
           coping=(206, 196, 176), bank=(132, 110, 88), river=(70, 140, 205), south=(124, 150, 84), path=(170, 140, 100))
BANDS = [(0, 29, 'side'), (29, 114, 'cobble'), (114, 141, 'side'), (141, 253, 'lot'), (253, 322, 'side'),
         (322, 355, 'cobble'), (355, 380, 'side'), (380, 489, 'lot'), (489, 540, 'side'), (540, 573, 'cobble'),
         (573, 597, 'side'), (597, 690, 'lot'), (690, 718, 'side'), (718, 766, 'cobble'), (766, 780, 'coping'),
         (780, 832, 'bank'), (832, 990, 'river'), (990, 1000, 'path'), (1000, 1088, 'south')]
STREETS = {'top band': (29, 114), 'side street 1': (322, 355), 'side street 2': (540, 573), 'river walk': (718, 766)}

# ------------------------------------------------------------------ wing houses (x0, x1, base_y, storeys, depth_m, roof)
# Row bases = the painted lot lines (A 253, B 489, C 690), staggered a few px. Every wing house is low (1 to 1.3
# storeys, 4 m deep like the painted rows) so the street behind each row stays in view (main street spacing rule):
# row A must not hide the top band, which is the through street to the plazuela and loop B. Wall to wall with the painted rows (first ring).
HOUSES = [
    # west wing
    (0, 118, 249, 1, 4.0, 'gable'), (118, 256, 253, 1.3, 4.0, 'flat'),
    (0, 104, 486, 1, 4.0, 'flat'), (104, 256, 489, 1, 4.0, 'gable'),
    (14, 150, 688, 1, 4.0, 'gable'),
    # east wing
    (944, 1066, 252, 1.3, 4.0, 'flat'), (1066, 1200, 248, 1, 4.0, 'gable'),
    (944, 1082, 489, 1, 4.0, 'gable'), (1082, 1200, 485, 1, 4.0, 'flat'),
    (944, 1062, 690, 1, 4.0, 'gable'),
]
TREES = [(206, 672, 1.7), (1140, 676, 1.9)]     # west garden (continues the painted one), east open yard by the bank
GARDEN = [(150, 256, 600, 688)]                  # west row C garden carries on from the painted garden
HOUSE_COLS = [(230, 214, 190), (214, 150, 120), (120, 170, 160), (226, 196, 120), (200, 120, 140), (150, 160, 200),
              (236, 236, 228), (200, 170, 130), (170, 110, 150), (226, 170, 110)]


def ground_png():
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y0, y1, k in BANDS:
        d.rectangle((0, min(y0, y1), W - 1, max(y0, y1) - 1), fill=COL[k])
    for x0, x1, y0, y1 in GARDEN:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=COL['grass'])
    d.rectangle((1062, 600, W - 1, 688), fill=COL['grass'])
    # locked: rows 0-32 come from the square canvas (x 400..1600 world = 400..1600 on the square's ground)
    sq = Image.open(REPO / 'art/painted/square/ground.png').convert('RGB').crop((400, 1056, 1600, 1088))
    im.paste(sq, (0, 0))
    return im


def plan(x, y, z=0.0):
    """section 1x px -> object coords (pre GAME_SCALE): X across, Y = ground depth so screen up = 0.5*Y + z"""
    return (x / 26.0, (H - y) / 13.0, z)


if __name__ == '__main__':
    g = ground_png(); g.save(OUT / 'wings-ground-1x.png')

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    root = bpy.data.objects.new('GAME_SCALE', None); scn.collection.objects.link(root); root.scale = (1, K, K)
    MATS = {}

    def mat(col):
        k = str(col)
        if k not in MATS:
            m = bpy.data.materials.new(k); m.use_nodes = True
            b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in col], 1)
            b.inputs['Roughness'].default_value = 1.0
            MATS[k] = m
        return MATS[k]

    n = [0]

    def box(name, x0, x1, y0, y1, z0, z1, col):
        n[0] += 1; e = 0.002 * (1 + n[0] % 4)     # inset: coincident faces render black in Cycles
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.active_object; o.name = name
        o.scale = (abs(x1 - x0) - 2 * e, abs(y1 - y0) - 2 * e, z1 - z0)
        o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        o.data.materials.append(mat(col)); o.parent = root
        return o

    def gable(name, x0, x1, y0, y1, z, rise, col, o=0.3):
        me = bpy.data.meshes.new(name)
        v = [(x0 - o, y0 - o, z), (x1 + o, y0 - o, z), (x1 + o, y1 + o, z), (x0 - o, y1 + o, z),
             (x0 - o, (y0 + y1) / 2, z + rise), (x1 + o, (y0 + y1) / 2, z + rise)]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
        me.from_pydata(v, [], f); ob = bpy.data.objects.new(name, me); scn.collection.objects.link(ob)
        ob.data.materials.append(mat(col)); ob.parent = root

    ROOF, DOOR, WIN, PARAPET = (178, 88, 58), (86, 56, 40), (52, 44, 44), (214, 204, 186)
    for i, (x0, x1, yb, st, dep, rf) in enumerate(HOUSES):
        X0, Yf, _ = plan(x0, yb); X1 = x1 / 26.0; Yb = Yf + dep
        hz = st * STOREY; col = HOUSE_COLS[(i * 3 + 1) % len(HOUSE_COLS)]
        box(f'h{i}', X0, X1, Yf, Yb, 0, hz, col)
        if rf == 'gable':
            gable(f'h{i}_roof', X0, X1, Yf, Yb, hz, 1.4, ROOF)
        else:
            box(f'h{i}_par', X0, X1, Yf, Yf + 0.25, hz, hz + 0.45, PARAPET)
        # door + windows on the front face (slightly proud of the wall)
        w = X1 - X0; dx = X0 + w * (0.3 if i % 2 else 0.68)
        box(f'h{i}_door', dx - 0.55, dx + 0.55, Yf - 0.05, Yf + 0.02, 0, 2.15, DOOR)
        for s in range(int(math.ceil(st))):
            for wx in ([X0 + w * 0.72] if i % 2 else [X0 + w * 0.26]) + ([X0 + w * 0.3] if s else []):
                box(f'h{i}_w{s}_{wx:.1f}', wx - 0.55, wx + 0.55, Yf - 0.05, Yf + 0.02, 1.1 + s * STOREY, 2.2 + s * STOREY, WIN)
    for j, (x, y, r) in enumerate(TREES):
        X, Y, _ = plan(x, y)
        box(f't{j}_trunk', X - 0.15, X + 0.15, Y - 0.15, Y + 0.15, 0, 2.2, (110, 80, 56))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(X, Y, 2.2 + r * 0.8))
        o = bpy.context.active_object; o.data.materials.append(mat((80, 128, 70))); o.parent = root
    # low garden wall between the west wing house and the garden, along the river walk sidewalk
    gx0, gx1 = 150 / 26, 256 / 26; gy = plan(0, 690)[1]
    box('garden_wall', gx0, gx1, gy, gy + 0.3, 0, 0.8, (206, 196, 176))

    # no ground plane: cast shadows are generated per placement in game, so the guide shows none

    cd = bpy.data.cameras.new('game_camera'); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'
    cd.ortho_scale = W_M; cd.clip_end = 1000
    cam = bpy.data.objects.new('game_camera', cd); scn.collection.objects.link(cam); scn.camera = cam
    cam.rotation_euler = (math.pi / 2 - TH, 0, 0)
    tx, tz = W_M / 2, (H_M / 2) / math.cos(TH)
    cam.location = (tx, -math.cos(TH) * 200, tz + math.sin(TH) * 200)
    sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 4.5; sd.angle = math.radians(2)
    sun = bpy.data.objects.new('sun', sd); scn.collection.objects.link(sun)
    sun.rotation_euler = Vector((-0.5, 0.55, 0.75)).to_track_quat('Z', 'Y').to_euler()
    wd = bpy.data.worlds.new('sky'); wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.68, 0.85, 1)
    wd.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
    scn.world = wd
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
    scn.cycles.samples = int(next((a.split('=')[1] for a in sys.argv if a.startswith('--samples=')), 20))
    scn.cycles.use_denoising = True
    scn.render.film_transparent = True
    scn.view_settings.view_transform = 'Standard'
    scn.render.resolution_x, scn.render.resolution_y = W * 2, H * 2
    scn.render.filepath = str(OUT / 'wings-render-2x.png')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'wings.blend'))
    bpy.ops.render.render(write_still=True)
    print('done')
