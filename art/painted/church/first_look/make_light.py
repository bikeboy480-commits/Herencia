"""Mock of the church first-look sweep: light shafts over the guide, a pan path, MP4 + GIF.

usage: firstlook_mock.py out_dir gameplay_view.png
"""
import math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

OUT = Path(sys.argv[1]); VIEW = Path(sys.argv[2])
guide = np.asarray(Image.open(OUT / "firstlook-guide-768x1152-1x.png").convert("RGB"))
rays = np.load(OUT / "_rays.npy")
H, W = guide.shape[:2]
CAM = np.array([344 / 26, 580 / 13, 1.6], np.float32)
SUN = np.array([0.62, -0.12, -0.78], np.float32); SUN /= np.linalg.norm(SUN)
WEST_X = 80 / 26
WEST_WIN = [(407 / 13, 434 / 13), (563 / 13, 590 / 13), (641 / 13, 668 / 13)]
WIN_U = (115 / 26, 220 / 26)
ARC_X = 148 / 26
ARC_WIN = [(367 / 13, 394 / 13), (445 / 13, 472 / 13)]
ARC_U = (140 / 26, 215 / 26)
OPEN_U = 104 / 26


def lit(p):
    """p (...,3): True where the point is in a sunbeam through a west clerestory window
    or through the drum windows of the crossing dome."""
    t = (p[..., 0] - 160 / 26) / SUN[0]
    q = p - t[..., None] * SUN
    ok = (t > 0) & (q[..., 2] > ARC_U[0]) & (q[..., 2] < ARC_U[1])
    inw = np.zeros(ok.shape, bool)
    for a, b in ARC_WIN:
        inw |= (q[..., 1] > a + 0.1) & (q[..., 1] < b - 0.1)
    ok &= inw
    # drum: light entering the windows on the west side of the drum
    cu = 16.31 + 1.2
    t3 = (p[..., 2] - cu) / SUN[2]
    r = p - t3[..., None] * SUN
    rr = np.hypot(r[..., 0] - 344 / 26, r[..., 1] - 290 / 13)
    ang = np.degrees(np.arctan2(r[..., 1] - 290 / 13, r[..., 0] - 344 / 26)) % 45
    dr = (t3 > 0) & (np.abs(rr - 3.4) < 0.25) & (np.abs(ang - 22.5) < 8) & (r[..., 0] < 344 / 26)
    tint = ((np.floor(q[..., 1] / 0.5) + np.floor(q[..., 2] / 0.5)) % 3).astype(np.int8)
    return ok | dr, tint


# volumetric shafts at quarter size
q = 4
P = rays[::q, ::q, :3]; T = np.minimum(rays[::q, ::q, 3], 45)
d = P - CAM; d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9
acc = np.zeros(P.shape[:2], np.float32)
for s in np.linspace(0.02, 1, 56):
    pt = CAM + d * (T * s)[..., None]
    ok, _ = lit(pt)
    acc += ok * (T / 56)
acc = np.clip(acc / 2.5, 0, 1)
shaft = Image.fromarray((acc * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))
shaft = np.asarray(shaft).astype(np.float32)[..., None] / 255
# lit patches on surfaces, tinted by the glass
df = rays[..., :3] - CAM; df /= np.linalg.norm(df, axis=-1, keepdims=True) + 1e-9
ok, tint = lit(rays[..., :3] - df * 0.02)
ok &= rays[..., 3] < 1e8
TINT = np.array([(255, 210, 120), (255, 150, 140), (150, 190, 255)], np.float32)

# engine light layer: additive RGBA, warm shafts + tinted patches where light lands
a = np.clip(shaft[..., 0] * 0.75 + ok * 0.30, 0, 1)
col = np.zeros((H, W, 3), np.float32) + np.array([255, 226, 160], np.float32)
col = np.where(ok[..., None], TINT[tint], col)
rgba = np.dstack([col, a * 255]).astype(np.uint8)
Image.fromarray(rgba, "RGBA").save(OUT / "first_look_light_768x1152.png")
print("light ok")
