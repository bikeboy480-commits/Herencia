"""Walk check and labelled sheet for the hillside homes lower half guide.

python tools/art/hillside_lower_sheet.py RENDER_DIR OUTDIR

RENDER_DIR: output of hillside_lower_blender.py. The layout is not a painted section yet, so tools/art/walk_audit.py cannot
read it. This checks the same things on the model's own strips: every way in, door and yard is reachable through openings
of at least 16 px, and lists where a house in front hides the walker. Exits with 1 when something is cut off.
Writes 01-hillside-lower-model-2x.png, 02-hillside-lower-labelled-2x.png and walk-check.png.
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

RD, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
NAME = 'hillside_lower'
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
for name, (x0, x1, y0, y1, z) in W['yards'].items():
    d.rectangle([*px(x0, y1, z if z is not None else street_h(y1)), *px(x1, y0, z if z is not None else street_h(y0))], fill=1)
for f in W['foot']:
    x0, y0 = px(f['x'][0], f['y'][1], f['h']); x1, y1 = px(f['x'][1], f['y'][0], f['h'])
    d.rectangle([x0, y0, x1, y1], fill=0)
walk = np.asarray(walk)
core = ndimage.binary_erosion(np.pad(walk, OPENING, mode='edge'), np.ones((OPENING // 2, OPENING)))[OPENING:-OPENING, OPENING:-OPENING]
lab, n = ndimage.label(core)
TARGETS = {
    'alley (callejon 1)': (*px(-18.4, -104, 0), 'bottom'), 'callejon 2': (*px(-41.4, -104, 0), 'bottom'),
    'side street, right edge': (w - 10, px(0, -102, street_h(-102))[1], ''), 'front street, right edge': (w - 10, px(0, -86.8, -0.5)[1], ''),
    'lane, top edge': (px(-40.7, 0, 0)[0], 10, ''), 'blue steps': (*px(-20.6, -98, -0.3), ''), 'home door': (*px(-28.7, -86.8, 3), ''),
    'neighbour door': (*px(-19.4, -87, 3), ''), 'chapel door': (*px(-37.3, -82.8, 3), ''), 'farm yard': (*px(-47.2, -98.6, street_h(-98.6)), ''),
    'plazuela': (*px(-9, -99, street_h(-99)), ''),
}
bad, ids = [], {}
for name, (x, y, edge) in TARGETS.items():
    if edge == 'bottom':
        y = h - 10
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
shutil.copy(RD / f'{NAME}-model-2x.png', OUT / '01-hillside-lower-model-2x.png')
im = Image.open(RD / f'{NAME}-model-2x.png').convert('RGB')
a = np.asarray(im.resize((w, h))).astype(int); a[walk] = (a[walk] * 6 + np.array((0, 255, 90)) * 4) // 10
Image.fromarray(a.astype(np.uint8)).save(OUT / 'walk-check.png')
d = ImageDraw.Draw(im)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F, FS = ImageFont.truetype(FONT, int(16 * S)), ImageFont.truetype(FONT, int(12 * S))
YEL = (255, 220, 90)


def at(name, text, dx=0, dy=0, col=(255, 255, 255), font=FS):
    x, y = M[name]; x, y = (x - SX0 + dx) * S, (y - SY0 + dy) * S
    half = d.textlength(text, font=font) / 2 + 8; x = min(max(x, half), im.width - half)
    d.text((x, y), text, font=font, fill=col, anchor='mm', stroke_width=4, stroke_fill=(20, 20, 24))


at('alley', 'the alley from the riverside', 0, -8, YEL, F)
at('callejon_2', 'second alley from the riverside', 0, -8, YEL)
at('street_e', 'to main street ->', -50, 0, YEL); at('front_e', 'to main street ->', -50, 0, YEL)
at('lane_top', 'up to the water tower and gardens (next guide)', 120, 0, YEL)
at('blue_steps', 'blue-rail steps', 0, 0, (150, 200, 255), F)
at('home', 'HOME', 0, 24, font=F); at('neighbour', 'neighbour', 0, -30, font=F); at('chapel', 'chapel', 0, 30, font=F)
at('under_lane_1', 'houses under the lane: roofs at lane level', 90, 50)
at('plazuela', 'plazuela: big tree, bench, tap', -20, 0)
at('corner', 'corner shop', 0, 60); at('farm', 'farm yard', 0, 66)
at('lane', 'lane', -90, 0)
im.save(OUT / '02-hillside-lower-labelled-2x.png')
sys.exit(1 if bad else 0)
