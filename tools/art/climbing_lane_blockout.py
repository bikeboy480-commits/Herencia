"""Climbing lane 3D blockout (2026-12-17), rendered from the game camera: a spatial guide for ChatGPT.

Section 1024 x 1088 (1x). Coordinates as the church blockout: x = screen x, z = ground depth (screen y of a point
on the ground at height 0), h = height (26 px per metre). Game camera yaw 0, pitch atan(0.5): screen_y = z - h.

Matt's sketches: one-sided lane climbing from bottom left to top right in curving flights that fan out at the
landings; houses stepped up the slope on the left with side streets branching left at the landings; on the right
only a tall retaining wall with the stream along its top, and the hillside.

    python tools/art/climbing_lane_blockout.py <outdir>
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1088
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
L = np.array([-0.55, 0.75, 0.35]); L /= np.linalg.norm(L)
img = np.zeros((H, W, 3), np.uint8)
dep = np.full((H, W), -1e9)
fid = np.full((H, W), -1)
n_faces = [0]
labels = []

COL = dict(sky=(196, 212, 224), hill=(112, 140, 100), hill_far=(146, 166, 150), pave=(206, 196, 182),
           step=(196, 186, 172), riser=(150, 140, 128), wall=(170, 164, 156), water=(110, 165, 210),
           roof=(196, 112, 84), trunk=(96, 72, 56), tree=(84, 128, 74), bloom=(206, 80, 150), door=(104, 74, 56),
           awning=(236, 160, 70), lamp=(50, 50, 56))
HOUSES = [(232, 160, 150), (150, 200, 190), (240, 206, 120), (186, 156, 210), (240, 168, 116), (150, 180, 224),
          (230, 150, 176), (224, 214, 196)]


def shade(col, n):
    n = np.array(n, float); n /= np.linalg.norm(n)
    s = 0.62 + 0.42 * max(0.0, float(n @ L))
    return tuple(int(min(255, c * s)) for c in col)


GROUP = [None]  # set to share one face id (no outline between pieces)


def raster(P, col):
    """P: 3 or 4 points (x, z, h) of a planar face."""
    n_faces[0] += 1
    idx = GROUP[0] or n_faces[0]
    S = np.array([(x, z - h, z + h) for x, z, h in P], float)
    tris = [(0, 1, 2)] + ([(0, 2, 3)] if len(P) == 4 else [])
    for t in tris:
        a, b, c = S[list(t)]
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        x0, x1 = int(max(0, math.floor(min(a[0], b[0], c[0])))), int(min(W, math.ceil(max(a[0], b[0], c[0])) + 1))
        y0, y1 = int(max(0, math.floor(min(a[1], b[1], c[1])))), int(min(H, math.ceil(max(a[1], b[1], c[1])) + 1))
        if x1 <= x0 or y1 <= y0:
            continue
        Y, X = np.mgrid[y0:y1, x0:x1] + 0.5
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        dd = l1 * a[2] + l2 * b[2] + l3 * c[2]
        sub = dep[y0:y1, x0:x1]; m &= dd >= sub - 0.01
        sub[m] = dd[m]; fid[y0:y1, x0:x1][m] = idx
        img[y0:y1, x0:x1][m] = col


def quad(P, col, n):
    raster(P, shade(col, n))


def box(x0, x1, z0, z1, h0, h1, col, top=None):
    quad([(x0, z0, h1), (x1, z0, h1), (x1, z1, h1), (x0, z1, h1)], top or col, (0, 1, 0))
    quad([(x0, z1, h0), (x1, z1, h0), (x1, z1, h1), (x0, z1, h1)], col, (0, 0, 1))
    quad([(x1, z0, h0), (x1, z1, h0), (x1, z1, h1), (x1, z0, h1)], col, (1, 0, 0))
    quad([(x0, z0, h0), (x0, z1, h0), (x0, z1, h1), (x0, z0, h1)], col, (-1, 0, 0))


def house(x0, x1, z1, depth, h0, height, col, shop=None, name=None):
    """Box house with a gable roof (ridge along x), door + optional shop awning on the front."""
    z0 = z1 - depth
    box(x0, x1, z0, z1, h0, h0 + height, col)
    r = 26
    hm = h0 + height
    zm = (z0 + z1) / 2
    quad([(x0 - 3, z1 + 3, hm), (x1 + 3, z1 + 3, hm), (x1 + 3, zm, hm + r), (x0 - 3, zm, hm + r)], COL["roof"], (0, 0.7, 0.7))
    quad([(x0 - 3, zm, hm + r), (x1 + 3, zm, hm + r), (x1 + 3, z0 - 3, hm), (x0 - 3, z0 - 3, hm)], COL["roof"], (0, 0.7, -0.7))
    quad([(x1 + 3, z1 + 3, hm), (x1 + 3, z0 - 3, hm), (x1 + 3, zm, hm + r)][:3], col, (1, 0, 0))
    cx = (x0 + x1) / 2
    quad([(cx - 9, z1 + 0.5, h0), (cx + 9, z1 + 0.5, h0), (cx + 9, z1 + 0.5, h0 + 56), (cx - 9, z1 + 0.5, h0 + 56)],
         COL["door"], (0, 0, 1))
    if shop:
        quad([(cx - 30, z1 + 12, h0 + 62), (cx + 30, z1 + 12, h0 + 62), (cx + 30, z1 + 0.5, h0 + 74), (cx - 30, z1 + 0.5, h0 + 74)],
             COL["awning"], (0, 0.8, 0.6))
        labels.append((shop, cx, z1 - h0 - height - r - 22, (255, 232, 150)))


def tree(x, z, h0, trunk, r, col=None):
    box(x - 3, x + 3, z - 3, z + 3, h0, h0 + trunk + r * 0.4, COL["trunk"])
    cx, cy = x, z - h0 - trunk - r
    rx, ry = r, r * 1.1
    y0, y1, xa, xb = int(cy - ry - 1), int(cy + ry + 2), int(cx - rx - 1), int(cx + rx + 2)
    Y, X = np.mgrid[max(0, y0):min(H, y1), max(0, xa):min(W, xb)] + 0.5
    u, v = (X - cx) / rx, (Y - cy) / ry
    rr = u * u + v * v; m = rr <= 1
    w = np.sqrt(np.clip(1 - rr, 0, 1))
    dd = z + h0 + trunk + r + r * w
    sub = dep[max(0, y0):min(H, y1), max(0, xa):min(W, xb)]; m &= dd >= sub; sub[m] = dd[m]
    n_faces[0] += 1; fid[max(0, y0):min(H, y1), max(0, xa):min(W, xb)][m] = n_faces[0]
    lit = np.clip(0.62 + 0.5 * (-0.55 * u - 0.75 * v + 0.35 * w), 0.45, 1.15)
    img[max(0, y0):min(H, y1), max(0, xa):min(W, xb)][m] = np.clip(np.array(col or COL["tree"], float)[None] * lit[m][:, None], 0, 255).astype(np.uint8)


def lamp(x, z, h0):
    box(x - 1.5, x + 1.5, z - 1.5, z + 1.5, h0, h0 + 88, COL["lamp"])
    box(x - 5, x + 5, z - 4, z + 4, h0 + 88, h0 + 100, COL["lamp"], (236, 214, 140))


def catmull(pts, n=40):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[j], float) for j in (i - 1, i, i + 1, i + 2))
        for k in range(n):
            u = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    out.append(np.array(pts[-1], float))
    return out


# ---------------------------------------------------------------- sky + far hills (backdrop, flat)
img[:] = COL["sky"]
dep[:] = -1e8
for y in range(H):
    if y > 60 - 0.06 * np.arange(W).mean():
        pass
yy, xx = np.mgrid[0:H, 0:W]
img[yy > 120 - 0.08 * xx] = COL["hill_far"]

# ---------------------------------------------------------------- the lane: landings (flat discs) + curving flights
# landings: centre (x, z), radius in plan, height
LAND = [((225, 1060), 70, 0), ((450, 900), 64, 120), ((660, 760), 64, 240), ((900, 600), 80, 360)]
HALF = 46     # half width of the stair in plan
RISE = 6      # px per step
STEPS = 20


def plan_disc(cx, cz, r, h, col):
    pts = [(cx + r * math.cos(a), cz + r * 0.6 * math.sin(a), h) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    for i in range(len(pts)):  # fan of triangles
        raster([(cx, cz, h), pts[i], pts[(i + 1) % len(pts)]], shade(col, (0, 1, 0)))
    return pts


def flight(a, b, bend):
    """Curving stair from landing a up to landing b; `bend` pushes the middle sideways so the flight curves."""
    (ax, az), ar, ah = a
    (bx, bz), br, bh = b
    mx, mz = (ax + bx) / 2 + bend[0], (az + bz) / 2 + bend[1]
    path = catmull([(ax, az), (mx, mz), (bx, bz)], n=STEPS * 8)

    def inside(p, cx, cz, r):  # landing discs are ellipses in plan (r, 0.6 r)
        return ((p[0] - cx) / r) ** 2 + ((p[1] - cz) / (0.6 * r)) ** 2 < 1.0

    path = [p for p in path if not inside(p, ax, az, ar) and not inside(p, bx, bz, br)]
    idx = np.linspace(0, len(path) - 1, STEPS + 1).astype(int)
    pts = [path[i] for i in idx]
    rights = []
    # per-point tangent and width so neighbouring steps share their edges (no gaps in the wall)
    L_, R_ = [], []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, STEPS)] - pts[max(i - 1, 0)]; t = t / np.linalg.norm(t)
        nrm = np.array([-t[1], t[0]])
        fan = 1 + 0.45 * (max(0, 1 - i / 3) + max(0, 1 - (STEPS - i) / 3))   # wider near the landings
        L_.append(p + nrm * HALF * fan); R_.append(p - nrm * HALF * fan)
    for i in range(STEPS):
        h = ah + (i + 1) * RISE
        l0, r0, l1, r1 = L_[i], R_[i], L_[i + 1], R_[i + 1]
        quad([(*l1, h), (*r1, h), (*r0, h), (*l0, h)], COL["step"], (0, 1, 0))           # tread
        quad([(*l0, h - RISE), (*r0, h - RISE), (*r0, h), (*l0, h)], COL["riser"], (0, 0, 1))  # riser
        rights.append((l0, l1, h))
    # retaining wall + stream on the right (downhill) side: wall drops to the hillside 90 px below
    # (the downhill side is +nrm, the lower-right edge as the lane climbs up-right)
    n_faces[0] += 1; wall_id = n_faces[0]; n_faces[0] += 1; water_id = n_faces[0]
    for r0, r1, h in rights:
        o = np.array([12, 3])
        zc = (r0[1] + r1[1]) / 2
        foot = 0 if zc > 760 else 110 if zc > 620 else 230   # hillside height below
        GROUP[0] = wall_id
        quad([(*(r0 + o), foot), (*(r1 + o), foot), (*(r1 + o), h), (*(r0 + o), h)], COL["wall"], (0.6, 0, 0.8))
        GROUP[0] = water_id
        quad([(*r0, h + 0.5), (*r1, h + 0.5), (*(r1 + o), h + 0.5), (*(r0 + o), h + 0.5)], COL["water"], (0, 1, 0))
        GROUP[0] = None


# side streets (flat terraces at landing height) with their front retaining walls, and house rows behind them
def terrace(x0, x1, z0, z1, h, drop, col=COL["pave"]):
    quad([(x0, z0, h), (x1, z0, h), (x1, z1, h), (x0, z1, h)], col, (0, 1, 0))
    quad([(x0, z1, h - drop), (x1, z1, h - drop), (x1, z1, h), (x0, z1, h)], COL["wall"], (0, 0, 1))


# top-left: highest row of houses (scenery) on the hill
terrace(0, 820, 470, 560, 360, 120, COL["hill"])
for i, (x0, x1) in enumerate(((10, 120), (140, 240), (262, 382), (400, 500), (520, 640))):
    house(x0, x1, 552, 56, 360, 58 if i % 2 else 96, HOUSES[(i + 3) % 8])
# side street 2 at landing 2 height, houses behind it
terrace(0, 640, 690, 770, 240, 120)
for i, ((x0, x1), shop) in enumerate((((10, 126), None), ((140, 250), "fonda"), ((266, 380), None),
                                      ((396, 520), "papeleria"))):
    house(x0, x1, 694, 60, 240, 96 if i % 2 == 0 else 62, HOUSES[i], shop)
# side street 1 at landing 1 height
terrace(0, 420, 840, 920, 120, 120)
for i, ((x0, x1), shop) in enumerate((((10, 124), None), ((140, 260), "tortilleria"), ((276, 380), None))):
    house(x0, x1, 844, 60, 120, 62 if i % 2 == 0 else 96, HOUSES[(i + 4) % 8], shop)
# arrival: ground level, the tiendita and the arch from the church terrace
terrace(0, 360, 990, 1088, 0, 0)
house(0, 120, 994, 60, 0, 96, HOUSES[6], "tiendita")
box(150, 166, 1076, 1088, 0, 110, COL["wall"]); box(286, 302, 1076, 1088, 0, 110, COL["wall"])
box(150, 302, 1076, 1088, 92, 110, COL["wall"])

# hillside right of the wall: rising ground plane under everything
for x0, z0, x1, z1, h in ((360, 760, W, 1088, 0), (560, 620, W, 760, 110), (760, 480, W, 620, 230)):
    quad([(x0, z0, h), (x1, z0, h), (x1, z1, h), (x0, z1, h)], COL["hill"], (0, 1, 0))

for i, a in enumerate(LAND):
    plan_disc(*a[0], a[1], a[2], COL["pave"])
flight(LAND[0], LAND[1], (60, 30))
flight(LAND[1], LAND[2], (-30, 10))
flight(LAND[2], LAND[3], (60, 30))
# top landing runs off the right edge
quad([(900, 560, 360), (W, 560, 360), (W, 640, 360), (900, 640, 360)], COL["pave"], (0, 1, 0))

# greenery, lamps
for x, z, h0, t, r, c in ((840, 900, 0, 50, 46, None), (960, 1000, 0, 40, 40, None), (900, 760, 110, 40, 42, None),
                          (990, 700, 110, 30, 34, COL["bloom"]), (720, 980, 0, 30, 34, COL["bloom"]),
                          (980, 540, 230, 44, 40, None), (700, 460, 360, 40, 40, None), (610, 690, 240, 20, 22, COL["bloom"])):
    tree(x, z, h0, t, r, c)
lamp(500, 880, 120); lamp(700, 742, 240); lamp(300, 1000, 0)

# outline between faces
e = np.zeros(fid.shape, bool)
e[1:] |= fid[1:] != fid[:-1]; e[:, 1:] |= fid[:, 1:] != fid[:, :-1]
e &= fid >= 0
img[e] = (img[e] * 0.6).astype(np.uint8)
Image.fromarray(img).save(OUT / "lane-blockout-1x.png")

# labelled 2x
S = 2
lab = Image.fromarray(img).resize((W * S, H * S), Image.NEAREST)
d = ImageDraw.Draw(lab, "RGBA")
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)


def t(s, x, y, col=(255, 255, 255), fn=f):
    w = d.textlength(s, font=fn)
    d.text((x * S - w / 2, y * S), s, fill=col, font=fn, stroke_width=4, stroke_fill=(0, 0, 0))


for s_, x, y, c in labels:
    t(s_, x, y, c)
t("arch from the church terrace", 226, 1050, (255, 220, 60))
t("landing 1", 450, 790); t("landing 2", 660, 530); t("top landing, out to the right", 880, 225, (255, 220, 60))
t("side street 1  <-", 200, 742); t("side street 2  <-", 330, 466)
t("retaining wall, stream on top", 720, 900); t("hillside, no houses", 900, 640)
t("3D BLOCKOUT: sizes, angle and layout only. Paint it your way.", W / 2, 14, (255, 255, 255), fb)
lab.save(OUT / "lane-blockout-labelled-2x.png")
print("faces", n_faces[0])
