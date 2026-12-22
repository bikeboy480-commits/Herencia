"""Walk check and labelled sheet for any game-camera layout guide (same checks as hillside_sheet.py, any name).

python tools/art/layout_sheet.py NAME RENDER_DIR OUTDIR

RENDER_DIR: output of <NAME>_blender.py. The layout is not a painted section yet, so tools/art/walk_audit.py cannot
read it. This checks the same things on the model's own strips: every way in, door and yard is reachable through openings
of at least 16 px, and lists where a house in front hides the walker. Exits with 1 when something is cut off.
Writes 01-<name>-model-2x.png, 02-<name>-labelled-2x.png and walk-check.png.
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

NAME, RD, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
J = json.load(open(RD / f'{NAME}-marks.json')); W = json.load(open(RD / f'{NAME}-walk.json'))
SX0, SY0, SX1, SY1 = J['window']; S = J['scale']; M = J['marks']
w, h = SX1 - SX0, SY1 - SY0
OPENING = 16


def px(X, Y, z):
    return 26 * X - SX0, -13 * Y - 26 * z - SY0


def street_h(Y):
    return 7.951 + 0.09789 * Y


# ------------------------------------------------------------------ walk area, 1x screen px
walk = Image.new('1', (w, h)); d = ImageDraw.Draw(walk); pts = []
for name, s in W['ways'].items():
    for X, Y, z, wd in s:
        x, y = px(X, Y, z); r = wd / 2 * 26
        d.ellipse([x - r, y - r / 2, x + r, y + r / 2], fill=1); pts.append((name, X, Y, z, x, y))
for name, (x0, x1, yt, yf, ht, hf, n) in W['steps'].items():
    d.rectangle([*px(x0, yt + 0.4, ht), *px(x1, yf - 0.3, hf)], fill=1)
for name, yard in W['yards'].items():
    if isinstance(yard, dict):                                              # turned: plan polygon
        d.polygon([px(q[0], q[1], q[2] if len(q) > 2 else yard['h']) for q in yard['poly']], fill=1)
        continue
    x0, x1, y0, y1, z = yard
    d.rectangle([*px(x0, y1, z if z is not None else street_h(y1)), *px(x1, y0, z if z is not None else street_h(y0))], fill=1)
for f in W['foot']:
    if 'poly' in f:
        d.polygon([px(X, Y, f['h']) for X, Y in f['poly']], fill=0)
        continue
    x0, y0 = px(f['x'][0], f['y'][1], f['h']); x1, y1 = px(f['x'][1], f['y'][0], f['h'])
    d.rectangle([x0, y0, x1, y1], fill=0)
walk = np.asarray(walk)
core = ndimage.binary_erosion(np.pad(walk, OPENING, mode='edge'), np.ones((OPENING // 2, OPENING)))[OPENING:-OPENING, OPENING:-OPENING]
lab, n = ndimage.label(core)
bad, ids = [], {}
for name, (X, Y, z, edge) in W['targets'].items():
    x, y = px(X, Y, z)
    x, y = dict(right=(w - 10, y), left=(10, y), top=(x, 10), bottom=(x, h - 10)).get(edge, (x, y))
    x, y = int(x), int(y); near = lab[max(0, y - 12):y + 13, max(0, x - 14):x + 15]; near = near[near > 0]
    ids[name] = int(np.bincount(near).argmax()) if len(near) else 0
main = np.bincount([i for i in ids.values() if i]).argmax()
for name, i in ids.items():
    print(f"{'ok ' if i == main else 'CUT'} {name}")
    if i != main:
        bad.append(name)
hidden = {}
for name, X, Y, z, x, y in pts:
    for f in W['foot']:
        top = px(0, f['y'][1], f['top'])[1]; base = px(0, f['y'][0], f['h'])[1]
        if f['x'][0] < X < f['x'][1] and f['y'][0] < Y and top < y - 40 and y < base and 0 <= x < w and 0 <= y < h:
            hidden.setdefault((name, f['name']), 0); hidden[name, f['name']] += 1
print('walker fully hidden behind a house:', ', '.join(f'{a} behind {b}' for a, b in hidden) or 'nowhere')

# ------------------------------------------------------------------ pictures
shutil.copy(RD / f'{NAME}-model-2x.png', OUT / f'01-{NAME}-model-2x.png')
im = Image.open(RD / f'{NAME}-model-2x.png').convert('RGB')
a = np.asarray(im.resize((w, h))).astype(int); a[walk] = (a[walk] * 6 + np.array((0, 255, 90)) * 4) // 10
Image.fromarray(a.astype(np.uint8)).save(OUT / 'walk-check.png')
d = ImageDraw.Draw(im)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F, FS = ImageFont.truetype(FONT, int(16 * S)), ImageFont.truetype(FONT, int(12 * S))
YEL = (255, 220, 90)


for name, text, dx, dy, style in W['labels']:
    font = F if 'big' in style else FS
    x, y = M[name]; x, y = (x - SX0 + dx) * S, (y - SY0 + dy) * S
    half = d.textlength(text, font=font) / 2 + 8; x = min(max(x, half), im.width - half)
    d.text((x, y), text, font=font, fill=YEL if 'link' in style else (255, 255, 255), anchor='mm', stroke_width=4, stroke_fill=(20, 20, 24))
im.save(OUT / f'02-{NAME}-labelled-2x.png')
sys.exit(1 if bad else 0)
