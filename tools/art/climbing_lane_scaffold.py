"""Climbing lane (callejon de escalones) block scaffold, 2026-12-17: a LOOSE spatial guide for ChatGPT.

Section 1024 x 1088 (1x). Matt's sketches: one-sided lane climbing diagonally from bottom left to top right; houses
stacked on the left with side streets branching left at the landings; on the right only a retaining wall with the
stream and the hillside. Game camera (walls straight-on, roofs seen from above); boxes show top + front face.

    python tools/art/climbing_lane_scaffold.py <outdir>
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1088
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
C = dict(sky=(200, 212, 222), hill=(120, 140, 110), hill2=(104, 128, 96), lane=(196, 188, 176), step=(150, 142, 132),
         street=(186, 180, 170), wall=(160, 156, 150), wall_f=(132, 128, 122), water=(120, 170, 210),
         roof=(190, 120, 96), roof2=(176, 108, 88), face=(214, 206, 196), door=(110, 84, 66), shop=(236, 170, 90),
         tree=(96, 130, 84))
img = Image.new("RGB", (W, H), C["sky"])
d = ImageDraw.Draw(img)
labels = []

# backdrop: hill rising to the right (the wall/stream side), sky top
d.polygon([(0, 120), (W, 40), (W, H), (0, H)], fill=C["hill2"])
d.polygon([(560, H), (W, 260), (W, H)], fill=C["hill"])

LANE = [  # landings: (x0, y0, x1, y1) screen boxes; flights join consecutive landings
    (120, 1000, 330, 1088),    # arrival from the terrace (arch)
    (360, 730, 540, 800),      # landing 1 + side street 1 to the left
    (590, 470, 760, 540),      # landing 2 + side street 2
    (820, 170, 1024, 250),     # top landing, leaves to the right
]
STREETS = [(0, 742, 380, 790, "side street 1"), (0, 484, 600, 530, "side street 2")]


def flight(a, b, width_top, width_bot):
    """A stair flight from landing a (lower) up to landing b, as a band with horizontal risers."""
    ax = (a[0] + a[2]) / 2; bx = (b[0] + b[2]) / 2
    y0, y1 = b[3], a[1]
    poly = [(bx - width_top / 2, y0), (bx + width_top / 2, y0), (ax + width_bot / 2, y1), (ax - width_bot / 2, y1)]
    # right edge: wall + stream below it
    rx0, rx1 = poly[1], poly[2]
    d.polygon([rx0, rx1, (rx1[0] + 60, rx1[1] + 150), (rx0[0] + 60, rx0[1] + 150)], fill=C["wall_f"])
    d.polygon(poly, fill=C["lane"])
    for y in range(int(y0) + 8, int(y1), 9):
        t = (y - y0) / (y1 - y0)
        xl = poly[0][0] + (poly[3][0] - poly[0][0]) * t
        xr = poly[1][0] + (poly[2][0] - poly[1][0]) * t
        d.line([(xl, y), (xr, y)], fill=C["step"])
    d.line([(rx0[0] - 6, rx0[1]), (rx1[0] - 6, rx1[1])], fill=C["water"], width=6)
    d.line([rx0, rx1], fill=C["wall"], width=5)


# side streets (flat), houses behind each, drawn back to front
def house(x0, x1, base, storeys, col, shop=None):
    h = 46 * storeys
    d.rectangle([x0, base - h, x1, base], fill=col, outline=(90, 80, 70))
    d.rectangle([x0 - 4, base - h - 34, x1 + 4, base - h], fill=C["roof"], outline=C["roof2"])
    cx = (x0 + x1) // 2
    if shop:
        d.rectangle([cx - 22, base - 40, cx + 22, base - 30], fill=C["shop"])
        labels.append((shop, cx, base - h - 50))
    d.rectangle([cx - 8, base - 28, cx + 8, base], fill=C["door"])


# top-left village rows (scenery)
for x, b, s, c in ((0, 200, 2, (220, 190, 150)), (130, 230, 1, (200, 150, 170)), (250, 180, 2, (150, 190, 200)),
                   (400, 210, 1, (230, 200, 120)), (520, 160, 2, (200, 170, 200))):
    house(x, x + 110, b, s, c)
# row facing side street 2 (behind it)
for x, s, c, shop in ((10, 2, (230, 150, 150), None), (140, 1, (150, 200, 190), "fonda"), (260, 2, (240, 210, 120), None),
                      (390, 2, (190, 160, 210), "papeleria"), (520, 1, (240, 170, 120), None)):
    house(x, x + 116, 482, s, c, shop)
d.rectangle(STREETS[1][:4], fill=C["street"])
# row facing side street 1
for x, s, c, shop in ((10, 1, (160, 180, 220), None), (140, 2, (230, 150, 170), "tortilleria"), (270, 1, (150, 200, 190), None)):
    house(x, x + 116, 740, s, c, shop)
# houses fronting the lane between the streets (stepping up with it)
for x0, b, s, c, shop in ((330, 640, 1, (240, 200, 120), None),):
    house(x0, x0 + 90, b, s, c, shop)
d.rectangle(STREETS[0][:4], fill=C["street"])
# lowest row (scenery below side street 1, beside the arrival)
for x, s, c, shop in ((0, 2, (230, 190, 140), "tiendita"),):
    house(x, x + 110, 1000, s, c, shop)

# the lane: flights back to front (top first)
flight(LANE[2], LANE[3], 90, 100)
flight(LANE[1], LANE[2], 100, 110)
flight(LANE[0], LANE[1], 110, 130)
for i, (x0, y0, x1, y1) in enumerate(LANE):
    d.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=C["lane"])
d.rectangle([150, 1060, 300, 1088], fill=(120, 100, 90))  # arch opening hint
# trees / greenery on the hill side
for cx, cy, r in ((900, 520, 40), (960, 760, 50), (820, 900, 46), (980, 980, 40), (700, 1020, 44), (760, 330, 34)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C["tree"])

img.save(OUT / "lane-scaffold-1x.png")

# labelled 2x with the camera path
S = 2
L = img.resize((W * S, H * S), Image.NEAREST)
dd = ImageDraw.Draw(L, "RGBA")
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)


def t(s, x, y, col=(255, 255, 255), fn=f):
    w = dd.textlength(s, font=fn)
    dd.text((x * S - w / 2, y * S), s, fill=col, font=fn, stroke_width=4, stroke_fill=(0, 0, 0))


for i, (cx, cy) in enumerate(((320, 900), (512, 620), (704, 330))):
    x0, y0 = max(0, min(W - 640, cx - 320)), max(0, min(H - 360, cy - 180))
    dd.rectangle([x0 * S + 4 * i, y0 * S + 4 * i, (x0 + 640) * S - 4 * i, (y0 + 360) * S - 4 * i],
                 outline=(255, 220, 60, 255), width=4)
    t(f"view {i + 1}", x0 + 60, y0 + 6, (255, 220, 60))
for s_, x, y in labels:
    t(s_, x, y, (255, 230, 150))
t("arrive from the church terrace (arch)", 225, 1040, (255, 220, 60))
t("landing 1", 450, 740); t("landing 2", 675, 480); t("top: out to the right / view", 900, 180, (255, 220, 60))
t("side street 1  <-", 190, 752); t("side street 2  <-", 300, 494)
t("retaining wall + stream", 760, 800); t("hillside, no houses", 900, 620)
t("SPATIAL GUIDE ONLY: sizes, angle, where things go. Paint it your way.", W / 2, 20, (255, 255, 255), fb)
L.save(OUT / "lane-scaffold-labelled-2x.png")
print("ok")
