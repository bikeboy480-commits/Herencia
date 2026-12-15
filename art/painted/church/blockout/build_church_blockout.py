"""Church interior 3D blockout: model, exact game-camera render, grid, Blockbench export.

Coordinates are section pixels so the model lines up with the shell brief:
  x  = screen x (26 px per metre)
  z  = floor depth, measured as the screen y of a point on the floor (13 px per metre)
  h  = height above the floor (26 px per metre)
Game camera (docs/painted/scale-and-props.md): heights at full size, depths at half.
That is an orthographic camera with yaw 0 and pitch atan(0.5) = 26.57 deg below
horizontal, so screen_y = z - h and walls running north-south stay vertical.
"""
import json, math, sys, uuid
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W, H = 688, 736
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
OUT.mkdir(parents=True, exist_ok=True)

# material: (top colour, front colour)
MAT = {
    "floor":    ((178, 88, 62), None),
    "floor_b":  ((160, 76, 54), None),
    "runner":   ((222, 196, 150), None),
    "plat":     ((206, 160, 118), (150, 98, 70)),
    "plat_b":   ((92, 118, 150), (70, 92, 120)),
    "wall":     ((238, 232, 214), (214, 204, 182)),
    "wall_top": ((200, 192, 176), (200, 192, 176)),
    "stone":    ((222, 206, 170), (190, 172, 136)),
    "trim":     ((120, 140, 160), (96, 114, 134)),
    "apse":     ((200, 192, 176), (128, 32, 36)),
    "retablo":  ((246, 238, 214), (226, 210, 160)),
    "gold":     ((222, 178, 70), (188, 144, 52)),
    "wood":     ((112, 64, 40), (84, 46, 30)),
    "wood_l":   ((150, 92, 56), (120, 72, 44)),
    "cloth":    ((248, 246, 238), (224, 220, 210)),
    "font":     ((200, 196, 186), (168, 162, 152)),
    "plant":    ((72, 132, 70), (52, 104, 56)),
    "door":     ((98, 58, 38), (98, 58, 38)),
    "loft":     ((200, 184, 150), (150, 110, 74)),
    "void":     ((27, 23, 37), (27, 23, 37)),
}

boxes = []  # dict(name, mat, x0,x1,z0,z1,h0,h1, group)
def box(name, mat, x0, x1, z0, z1, h0, h1, group="shell"):
    boxes.append(dict(name=name, mat=mat, x0=x0, x1=x1, z0=z0, z1=z1, h0=h0, h1=h1, group=group))


def wall(name, mat, x0, x1, z0, z1, h0, h1, holes, axis="z", group="shell"):
    """Wall box with window openings. holes: (a, b, ha, hb) along the wall's run axis."""
    lo = z0 if axis == "z" else x0
    hi = z1 if axis == "z" else x1
    def put(n, a, b, ha, hb, m=mat):
        if b <= a or hb <= ha:
            return
        if axis == "z":
            box(n, m, x0, x1, a, b, ha, hb, group)
        else:
            box(n, m, a, b, z0, z1, ha, hb, group)
    cur = lo
    for i, (a, b, ha, hb) in enumerate(sorted(holes)):
        put(f"{name}_{i}", cur, a, h0, h1)
        put(f"{name}_win{i}_below", a, b, h0, ha - 3)
        put(f"{name}_win{i}_sill", a, b, ha - 3, ha, "gold")
        put(f"{name}_win{i}_above", a, b, hb, h1)
        cur = b
    put(f"{name}_{len(holes)}", cur, hi, h0, h1)

WALL_H = 240          # nave walls 9.2 m, back wall top reaches screen y 0
PART_H = 90           # partitions = one storey (size table)
FLOOR_Z1 = 713        # floor ends at the front wall
WX0, WX1 = 4, 30      # west outer wall
EX0, EX1 = 660, 686   # east outer wall

# ---------------- shell ----------------
# Latin cross plan: the transept (z 216-340) runs wall to wall; the nave + aisles body
# south of it is narrower, so the transept arms stick out past the aisles.
TRANS_Z1 = 340                 # south edge of the transept floor
BW0, BW1 = 54, 80              # body west wall
BE0, BE1 = 608, 634            # body east wall
ARM_CAP = 26                   # transept arm south walls are cut low (cutaway)

box("floor", "floor", WX1, EX0, 216, TRANS_Z1 + 13, -1, 0)
box("floor", "floor", BW1, BE0, TRANS_Z1 + 13, FLOOR_Z1, -1, 0)
box("aisle_runner", "runner", 310, 378, 300, FLOOR_Z1, 0, 0.5)

# back (north) wall with apse opening and two chapel niches
NZ0, NZ1 = 216, 240   # north wall thickness (24 z = ~1.8 m, deep niches)
wall("north_wall_w", "wall", WX1, 110, NZ0, NZ1, 0, WALL_H, [(43, 97, 120, 210)], axis="x")
box("north_wall_wc", "wall", 198, 204, NZ0, NZ1, 0, WALL_H)
wall("chapel_w_lintel", "wall", 110, 198, NZ0, NZ1, 145, WALL_H, [(133, 175, 165, 204)], axis="x")
box("chapel_w_lintel_low", "wall", 110, 198, NZ0, NZ1, 130, 145)
wall("north_wall_e", "wall", 580, EX0, NZ0, NZ1, 0, WALL_H, [(593, 647, 120, 210)], axis="x")
box("north_wall_ec", "wall", 484, 492, NZ0, NZ1, 0, WALL_H)
wall("chapel_e_lintel", "wall", 492, 580, NZ0, NZ1, 145, WALL_H, [(515, 557, 165, 204)], axis="x")
box("chapel_e_lintel_low", "wall", 492, 580, NZ0, NZ1, 130, 145)
box("chapel_w_back", "wall", 110, 198, 200, NZ0, 0, WALL_H)
box("chapel_e_back", "wall", 492, 580, 200, NZ0, 0, WALL_H)
for nm, a, b in (("w", 104, 110), ("w2", 198, 204), ("e", 486, 492), ("e2", 580, 586)):
    box(f"chapel_jamb_{nm}", "stone", a, b, NZ1, NZ1 + 3, 0, 132)
box("chapel_w_arch", "stone", 104, 204, NZ1, NZ1 + 3, 130, 140)
box("chapel_e_arch", "stone", 486, 586, NZ1, NZ1 + 3, 130, 140)

# apse: shallow alcove, red back wall, stone arch piers
APSE_Z = 229
box("apse_back", "apse", 204, 484, 205, APSE_Z, 0, WALL_H + 20)
box("apse_pier_w", "stone", 196, 206, NZ1 - 4, NZ1 + 4, 0, WALL_H)
box("apse_pier_e", "stone", 482, 492, NZ1 - 4, NZ1 + 4, 0, WALL_H)

# presbytery: platform + three 8 px steps
box("presbytery", "plat", 204, 484, APSE_Z, 280, 0, 24)
box("presbytery_border", "plat_b", 214, 474, 238, 274, 24, 24.5)
box("presbytery_inner", "plat", 220, 468, 242, 270, 24.5, 25)
box("step_2", "plat", 204, 484, 280, 290, 0, 16)
box("step_1", "plat", 204, 484, 290, 300, 0, 8)

# transept arm end walls (outer west / east), one window each
WIN_H = (115, 220)
wall("arm_wall_w", "wall", WX0, WX1, NZ0, TRANS_Z1 + 13, 0, WALL_H, [(265, 292, *WIN_H)])
wall("arm_wall_e", "wall", EX0, EX1, NZ0, TRANS_Z1 + 13, 0, WALL_H, [(265, 292, *WIN_H)])
# arm south walls: low cutaway caps, like the front wall
box("arm_cap_w", "wall_top", WX0, BW1, TRANS_Z1, TRANS_Z1 + 13, 0, ARM_CAP)
box("arm_cap_e", "wall_top", BE0, EX1, TRANS_Z1, TRANS_Z1 + 13, 0, ARM_CAP)

# body side walls with windows between pilasters (every 78 px of floor depth)
PIL = list(range(378, 700, 78))
WIN = [(z + 29, z + 56) for z in [300] + PIL if TRANS_Z1 + 13 < z + 29 and z + 56 < FLOOR_Z1 - 10]
DOOR = (470, 500)
holes_w = [(a, b, *WIN_H) for a, b in WIN if b <= DOOR[0] or a >= DOOR[1]]
wall("west_wall_n", "wall", BW0, BW1, TRANS_Z1 + 13, DOOR[0], 0, WALL_H, [h for h in holes_w if h[1] <= DOOR[0]])
box("west_door_head", "wall", BW0, BW1, DOOR[0], DOOR[1], 74, WALL_H)
box("west_door", "void", BW0, BW0 + 4, DOOR[0], DOOR[1], 0, 74)
wall("west_wall_s", "wall", BW0, BW1, DOOR[1], FLOOR_Z1 + 23, 0, WALL_H, [h for h in holes_w if h[0] >= DOOR[1]])
wall("east_wall", "wall", BE0, BE1, TRANS_Z1 + 13, FLOOR_Z1 + 23, 0, WALL_H, [(a, b, *WIN_H) for a, b in WIN])
for i, z in enumerate(PIL):
    box(f"pilaster_w{i}", "trim", BW1, BW1 + 8, z, z + 8, 0, WALL_H)
    box(f"pilaster_e{i}", "trim", BE0 - 8, BE0, z, z + 8, 0, WALL_H)

# front (south) wall: low cap with main door gap
box("front_cap_w", "wall_top", BW0, 300, FLOOR_Z1, FLOOR_Z1 + 23, 0, 26)
box("front_cap_e", "wall_top", 376, BE1, FLOOR_Z1, FLOOR_Z1 + 23, 0, 26)
box("main_door_sill", "stone", 300, 376, FLOOR_Z1, FLOOR_Z1 + 23, 0, 1)

# arcades split the nave from the side aisles (piers + wall above round arches)
ARC_W = ((148, 160), (528, 540))
for side, (a, b) in zip("we", ARC_W):
    box(f"crossing_pier_{side}", "stone", a - 4, b + 4, TRANS_Z1 - 6, TRANS_Z1 + 10, 0, WALL_H)
    for i, z in enumerate((418, 496)):
        box(f"arcade_pier_{side}{i}", "stone", a, b, z - 5, z + 5, 0, 110)
    wall(f"arcade_wall_{side}", "wall", a, b, TRANS_Z1 + 10, 520, 110, WALL_H, [(367, 394, 140, 215), (445, 472, 140, 215)])
    box(f"arcade_arch_{side}", "stone", a, b, TRANS_Z1 + 10, 520, 104, 110)
box("crossing_arch", "stone", 160, 528, TRANS_Z1 - 2, TRANS_Z1 + 6, 200, 214, "overhead")

# south-west baptistery: partition with open arch to the nave
box("bapt_north", "wall", BW1, 148, 520, 528, 0, PART_H)
box("bapt_east_n", "wall", 140, 148, 528, 580, 0, PART_H)
box("bapt_east_arch", "wall", 140, 148, 580, 650, 70, PART_H)
box("bapt_east_s", "wall", 140, 148, 650, FLOOR_Z1, 0, PART_H)
# south-east sacristy: partition with a plain door
box("sacr_north", "wall", 540, BE0, 520, 528, 0, PART_H)
box("sacr_west_n", "wall", 540, 548, 528, 600, 0, PART_H)
box("sacr_west_head", "wall", 540, 548, 600, 614, 56, PART_H)
box("sacr_west_s", "wall", 540, 548, 614, FLOOR_Z1, 0, PART_H)
box("sacr_door", "door", 542, 546, 600, 614, 0, 56)

# ---------------- furniture (simple boxes at kit sizes) ----------------
F = "furniture"
box("retablo", "retablo", 206, 482, APSE_Z, APSE_Z + 6, 24, 229, F)
box("retablo_gold_frame", "gold", 300, 388, APSE_Z + 6, APSE_Z + 8, 60, 200, F)
box("altar", "cloth", 304, 392, 262, 275, 24, 50, F)
box("pot_plant_w", "plant", 230, 250, 238, 246, 24, 77, F)
box("pot_plant_e", "plant", 440, 460, 238, 246, 24, 77, F)
box("chapel_w_altar", "gold", 114, 194, 202, 214, 0, 118, F)
box("chapel_e_altar", "gold", 496, 576, 202, 214, 0, 118, F)
box("candle_rack", "wood_l", 100, 150, 278, 290, 0, 42, F)
box("pot_flowers_orange", "plant", 545, 567, 246, 254, 0, 37, F)
box("pulpit", "wood_l", 502, 528, 402, 416, 0, 96, F)
box("confessional", "wood", 90, 142, 440, 460, 0, 60, F)
PEW_X = ((206, 306), (382, 482))
for r, z in enumerate(range(350, 660, 24)):
    for side, (a, b) in zip("we", PEW_X):
        box(f"pew_{side}{r:02d}_seat", "wood", a, b, z, z + 10, 0, 12, F)
        box(f"pew_{side}{r:02d}_back", "wood", a, b, z + 10, z + 13, 0, 25, F)
box("font", "font", 92, 128, 642, 654, 0, 32, F)
box("wardrobe", "wood", 556, 601, 530, 543, 0, 61, F)
box("vestment_stand", "wood_l", 572, 600, 590, 600, 0, 46, F)
box("vestment_table", "wood_l", 552, 604, 660, 676, 0, 34, F)

# ---------------- overhead: choir loft over the entrance ----------------
O = "overhead"
box("choir_loft", "loft", BW1, BE0, 600, 690, 104, 116, O)
box("choir_loft_rail", "wood", BW1, BE0, 600, 603, 116, 130, O)
for x in (200, 300, 376, 476):
    box(f"loft_column_{x}", "stone", x, x + 10, 686, 692, 0, 104, O)

# ---------------- renderer ----------------
def shade_pattern(name, mat, top, xs, zs):
    """Floor tiles on top faces (in model space, so they foreshorten like the game)."""
    c = np.array(top, np.float32)
    if mat == "floor":
        chk = ((xs // 12) + (zs // 6)) % 2 == 1
        return chk, np.array(MAT["floor_b"][0], np.float32)
    return None, None

def render(groups):
    img = np.zeros((H, W, 3), np.uint8); img[:] = MAT["void"][0]
    depth = np.full((H, W), -1e9, np.float32)
    fid = np.full((H, W), -1, np.int32)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    faces = []
    for b in boxes:
        if b["group"] not in groups:
            continue
        top, front = MAT[b["mat"]]
        # top face at h1: screen y = z - h1 for z in [z0, z1]
        if b["x1"] > b["x0"]:
            faces.append((b, "top", top))
            if b["h1"] > b["h0"]:
                faces.append((b, "front", front or top))
    for i, (b, kind, col) in enumerate(faces):
        x0, x1 = max(0, int(math.floor(b["x0"]))), min(W, int(math.ceil(b["x1"])))
        if kind == "top":
            y0, y1 = b["z0"] - b["h1"], b["z1"] - b["h1"]
        else:
            y0, y1 = b["z1"] - b["h1"], b["z1"] - b["h0"]
        r0, r1 = max(0, int(math.floor(y0))), min(H, int(math.ceil(y1)))
        if r0 >= r1 or x0 >= x1:
            continue
        sy, sx = ys[r0:r1, x0:x1], xs[r0:r1, x0:x1]
        inside = (sy >= y0) & (sy < y1) & (sx >= b["x0"]) & (sx < b["x1"])
        if kind == "top":
            zz = sy + b["h1"]; hh = np.full_like(sy, b["h1"])
        else:
            zz = np.full_like(sy, b["z1"]); hh = b["z1"] - sy
        d = zz + hh  # increases toward the camera along every view ray
        sub_d = depth[r0:r1, x0:x1]
        win = inside & (d > sub_d)
        if not win.any():
            continue
        sub_d[win] = d[win]
        fid[r0:r1, x0:x1][win] = i
        c = np.empty(sy.shape + (3,), np.float32); c[:] = col
        if kind == "top":
            m, alt = shade_pattern(b["name"], b["mat"], col, sx, zz)
            if m is not None:
                c[m] = alt
        img[r0:r1, x0:x1][win] = c[win].astype(np.uint8)
    # 1 px edges where faces meet: darken the lower/right pixel (shadow side, sun upper left)
    edge = np.zeros((H, W), bool)
    edge[1:, :] |= fid[1:, :] != fid[:-1, :]
    edge[:, 1:] |= fid[:, 1:] != fid[:, :-1]
    floor_ids = {i for i, (b, k, _) in enumerate(faces) if b["name"] == "floor"}
    edge &= fid >= 0
    out = img.astype(np.int16)
    out[edge] = (out[edge] * 0.72).astype(np.int16)
    img = np.clip(out, 0, 255).astype(np.uint8)
    alpha = (fid >= 0).astype(np.uint8) * 255
    return img, alpha, fid, faces

def save_rgba(img, alpha, path):
    Image.fromarray(np.dstack([img, alpha])).save(path)

base_img, base_a, _, _ = render({"shell", "furniture"})
shell_img, shell_a, _, _ = render({"shell"})
ov_img, ov_a, _, _ = render({"overhead"})
all_img, all_a, _, _ = render({"shell", "furniture", "overhead"})
save_rgba(base_img, base_a, OUT / "blockout-1x.png")
save_rgba(shell_img, shell_a, OUT / "blockout-shell-only-1x.png")
save_rgba(ov_img, ov_a, OUT / "blockout-overhead-loft-1x.png")

def flat(img, alpha, bg=(27, 23, 37)):
    o = img.copy(); o[alpha == 0] = bg; return Image.fromarray(o)

def grid(im, scale, step=32, label=True):
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, W + 1, step):
        d.line([(x * scale, 0), (x * scale, H * scale)], fill=(0, 255, 255, 120 if x % 160 else 220), width=1)
    for y in range(0, H + 1, step):
        d.line([(0, y * scale), (W * scale, y * scale)], fill=(0, 255, 255, 120 if y % 160 else 220), width=1)
    if label:
        for x in range(0, W, step * 2):
            d.text((x * scale + 2, 2), str(x), fill=(255, 255, 0, 255))
        for y in range(0, H, step * 2):
            d.text((2, y * scale + 2), str(y), fill=(255, 255, 0, 255))
    return im

grid(flat(base_img, base_a), 2).save(OUT / "blockout-grid32-2x.png")
grid(flat(shell_img, shell_a), 2).save(OUT / "blockout-shell-grid32-2x.png")

# in-game views: 640x360 viewport crops with real 45 px people for scale
spr_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else None
def frame(name, col, row):
    s = Image.open(spr_dir / f"{name}.png").convert("RGBA")
    return s.crop((col * 48, row * 64, col * 48 + 48, row * 64 + 64))
def scene(people, with_loft):
    im = flat(base_img, base_a).convert("RGBA")
    # people sorted by feet; feet on row 59, bottom-centre anchor
    for nm, col, row, fx, fy in sorted(people, key=lambda p: p[4]):
        f = frame(nm, col, row)
        im.alpha_composite(f, (fx - 24, fy - 59))
    if with_loft:
        im.alpha_composite(Image.fromarray(np.dstack([ov_img, ov_a])))
    return im
if spr_dir:
    people = [("hombre_1", 1, 3, 344, 520), ("abuela_0", 1, 0, 430, 372),
              ("mujer_1", 1, 0, 120, 300), ("nino_0", 1, 0, 110, 690),
              ("hombre_2", 1, 0, 344, 286), ("mujer_2", 1, 3, 580, 640)]
    full = scene(people, False)
    for nm, top in (("view-altar", 0), ("view-entrance", 376)):
        v = full.crop((24, top, 664, top + 360))
        v.save(OUT / f"{nm}-640x360-1x.png")
        v.resize((1280, 720), Image.NEAREST).save(OUT / f"{nm}-640x360-2x.png")
    scene(people, True).save(OUT / "blockout-with-people-and-loft-1x.png")

# layout data: every box with its screen rect and base line (for sorting / placing kit pieces)
lay = []
for b in boxes:
    lay.append(dict(b, screen_rect=[b["x0"], b["z0"] - b["h1"], b["x1"], b["z1"] - b["h0"]],
                    base_y=b["z1"], size_px=[b["x1"] - b["x0"], (b["z1"] - b["z0"]) + (b["h1"] - b["h0"])]))
(OUT / "layout.json").write_text(json.dumps(dict(
    units="section px: x 26/m, z = floor screen y 13/m, h 26/m; screen_y = z - h",
    camera="orthographic, yaw 0, pitch 26.565 deg down (atan 0.5)", size=[W, H], materials=MAT, boxes=lay), indent=1))

# ---------------- Blockbench export (.bbmodel, free model) ----------------
# 16 Blockbench units = 1 m. Blockbench axes: x east, y up, z south.
U = 16.0
def to_bb(b):
    fx = lambda v: (v - W / 2) / 26 * U
    fz = lambda v: (v - 470) / 13 * U
    fh = lambda v: v / 26 * U
    return [fx(b["x0"]), fh(b["h0"]), fz(b["z0"])], [fx(b["x1"]), fh(b["h1"]), fz(b["z1"])]
COL = {"shell": 0, "furniture": 3, "overhead": 5}
els, groups = [], {}
for b in boxes:
    if b["mat"] == "void":
        continue
    a, c = to_bb(b)
    if c[1] - a[1] < 0.01:
        c[1] = a[1] + 0.05
    u = str(uuid.uuid4())
    faces = {f: {"uv": [0, 0, 1, 1], "texture": None} for f in ("north", "east", "south", "west", "up", "down")}
    els.append({"name": b["name"], "type": "cube", "box_uv": False, "rescale": False, "locked": False,
                "from": [round(v, 3) for v in a], "to": [round(v, 3) for v in c],
                "origin": [0, 0, 0], "color": COL[b["group"]], "uuid": u, "faces": faces})
    groups.setdefault(b["group"], []).append(u)
outliner = [{"name": g, "origin": [0, 0, 0], "uuid": str(uuid.uuid4()), "export": True,
             "isOpen": False, "visibility": True, "children": ch} for g, ch in groups.items()]
bb = {"meta": {"format_version": "4.5", "model_format": "free", "box_uv": False},
      "name": "church_interior_blockout", "resolution": {"width": 16, "height": 16},
      "elements": els, "outliner": outliner, "textures": []}
(OUT / "church_interior_blockout.bbmodel").write_text(json.dumps(bb))
print("boxes", len(boxes), "-> ", OUT)
