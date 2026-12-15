"""Rotated 3D preview of the blockout (any orthographic yaw/pitch), from layout.json."""
import json, math, sys
import numpy as np
from PIL import Image
lay = json.load(open(sys.argv[1])); out = sys.argv[2]
yaw, pitch, scale = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
groups = set(sys.argv[6].split(","))
MAT = {k: tuple(tuple(c) if c else None for c in v) for k, v in lay["materials"].items()}
cy, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
def proj(P):  # P: (n,3) metres X east, Y up, Z south -> screen x, y, depth
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    x1 = X * cy - Z * sy_; z1 = X * sy_ + Z * cy
    return np.stack([x1, z1 * sp - Y * cp, z1 * cp + Y * sp], 1)
L = np.array([-0.55, 0.75, 0.35]); L /= np.linalg.norm(L)
quads = []
for b in lay["boxes"]:
    if b["group"] not in groups or b["mat"] == "void": continue
    x0, x1 = b["x0"] / 26, b["x1"] / 26; z0, z1 = b["z0"] / 13, b["z1"] / 13
    h0, h1 = b["h0"] / 26, max(b["h1"], b["h0"] + 0.3) / 26
    top, front = MAT[b["mat"]]; front = front or top
    F = [((0, 1, 0), [(x0, h1, z0), (x1, h1, z0), (x1, h1, z1), (x0, h1, z1)], top),
         ((0, 0, 1), [(x0, h0, z1), (x1, h0, z1), (x1, h1, z1), (x0, h1, z1)], front),
         ((0, 0, -1), [(x0, h0, z0), (x1, h0, z0), (x1, h1, z0), (x0, h1, z0)], front),
         ((1, 0, 0), [(x1, h0, z0), (x1, h0, z1), (x1, h1, z1), (x1, h1, z0)], front),
         ((-1, 0, 0), [(x0, h0, z0), (x0, h0, z1), (x0, h1, z1), (x0, h1, z0)], front)]
    for n, pts, col in F:
        quads.append((np.array(n, float), np.array(pts, float), col, b["name"] == "floor"))
allp = proj(np.concatenate([q[1] for q in quads]))
mn, mx = allp[:, :2].min(0), allp[:, :2].max(0)
Wd, Hd = [int((mx[i] - mn[i]) * scale) + 20 for i in (0, 1)]
img = np.zeros((Hd, Wd, 3), np.float32); img[:] = (176, 220, 236)
dep = np.full((Hd, Wd), -1e9, np.float32)
view = proj(np.array([[0, 0, 0], [0, 0, 1.0]]))  # unused
for n, pts, col, isfloor in quads:
    # back-face cull: camera looks along -(view dir); view dir in world = (sy*cp... ) compute via depth gradient
    p = proj(pts); p[:, :2] = (p[:, :2] - mn) * scale + 10
    nd = proj(np.array([n]))[0, 2]
    if nd <= 1e-6: continue
    shade = 0.55 + 0.45 * max(0.0, float(n @ L))
    for tri in ((0, 1, 2), (0, 2, 3)):
        a, b_, c = p[list(tri)]; wa, wb, wc = pts[list(tri)]
        xs0, xs1 = int(max(0, min(a[0], b_[0], c[0]))), int(min(Wd - 1, max(a[0], b_[0], c[0]))) + 1
        ys0, ys1 = int(max(0, min(a[1], b_[1], c[1]))), int(min(Hd - 1, max(a[1], b_[1], c[1]))) + 1
        if xs1 <= xs0 or ys1 <= ys0: continue
        Y, X = np.mgrid[ys0:ys1, xs0:xs1] + 0.5
        den = (b_[1] - c[1]) * (a[0] - c[0]) + (c[0] - b_[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        l1 = ((b_[1] - c[1]) * (X - c[0]) + (c[0] - b_[0]) * (Y - c[1])) / den
        l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        d = l1 * a[2] + l2 * b_[2] + l3 * c[2]
        sub = dep[ys0:ys1, xs0:xs1]; m &= d > sub
        if not m.any(): continue
        sub[m] = d[m]
        cc = np.empty(X.shape + (3,), np.float32); cc[:] = np.array(col) * shade
        if isfloor:
            wx = l1 * wa[0] + l2 * wb[0] + l3 * wc[0]; wz = l1 * wa[2] + l2 * wb[2] + l3 * wc[2]
            chk = (np.floor(wx * 26 / 12) + np.floor(wz * 13 / 6)) % 2 == 1
            cc[chk] = np.array(MAT["floor_b"][0]) * shade
        img[ys0:ys1, xs0:xs1][m] = cc[m]
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)
print(out, Wd, Hd)
