"""Label the village renders. python village_compose.py RENDER_DIR [WORLD_RAW_PNG]

Reads village-game.png, village-top.png, village-labels.json from RENDER_DIR. Writes:
  village-game-labelled.png   game camera, screen grid, areas, findings, open lots, edges
  village-game-painted.png    same with the painted (built) areas laid over the model, to check joins
  village-top-labelled.png    top-down plan in metres with levels
WORLD_RAW_PNG: the painted village composite (town-map compose.py), origin (-1200, -760) in screen px.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import village_data as V  # noqa: E402

D = Path(sys.argv[1]); J = json.load(open(D / 'village-labels.json'))
RAW = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None
RAW_ORG = (-1200, -760)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'


def F(s, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), s)


RES_COL = dict(required=(0, 120, 130), likely=(40, 90, 150), maybe=(90, 80, 130))
STATUS = dict(built=(255, 255, 255), planned=(90, 220, 255), proposed=(255, 206, 60))


def plan(x, y, h):
    return (x / 26.0, -(y + 26.0 * h) / 13.0)


def zh(z, y):
    h = z['h']
    if isinstance(h, tuple):
        a, b = h[1]; return a + b * y
    return h


def pip1(p, poly):
    x, y = p; inside = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


for z_ in V.Z:
    z_['plan'] = [plan(x, y, zh(z_, y)) for x, y in z_['poly']]


def hg(x, y):
    for z_ in reversed(V.Z):
        h = zh(z_, y)
        if pip1(plan(x, y, h), z_['plan']):
            return h
    return V.PLAIN


g = J['game']; SX0, SY0, SX1, SY1 = g['window']; S = g['scale']


def gp(x, y):
    return ((x - SX0) * S, (y - SY0) * S)


T = J['top']


def tp(x, y, h=None):
    h = hg(x, y) if h is None else h
    X, Y = plan(x, y, h); return ((X - T['x0']) * T['ppm'], (T['y1'] - Y) * T['ppm'])


def tag(d, xy, text, fill=(255, 255, 255), bg=(20, 20, 28, 225), f=None, outline=None):
    f = f or F(20); bb = d.textbbox(xy, text, font=f, anchor='mm')
    d.rounded_rectangle((bb[0] - 7, bb[1] - 4, bb[2] + 7, bb[3] + 4), 6, fill=bg, outline=outline, width=2 if outline else 0)
    d.text(xy, text, font=f, fill=fill, anchor='mm')


def pin(d, xy, n, r=17):
    d.ellipse((xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r), fill=(210, 30, 30), outline=(255, 255, 255), width=3)
    d.text(xy, str(n), font=F(int(r * 1.15)), fill=(255, 255, 255), anchor='mm')


def dashed(d, pts, col, w=4, dash=18):
    for (a, b) in zip(pts, pts[1:] + pts[:1]):
        L = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) // dash))
        for k in range(0, L, 2):
            t0, t1 = k / L, min(1, (k + 1) / L)
            d.line((a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0, a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1), fill=col, width=w)


def area_rects(a):
    return ([a['rect']] if a['rect'] else []) + a.get('extra', [])


LEVELS = [(1000, 640), (980, -100), (1490, -640), (-900, 140), (-1060, 600), (-300, 930), (-1250, 1170), (-850, 1330), (2700, 520),
          (3000, 980), (2400, 1300), (1000, 1110), (1000, 1700), (1300, 2400), (-600, 1660), (2900, 1660)]


def legend(width, title, sub):
    rows = [(str(n), t) for n, _, _, t in J['findings']]
    lots = [(o['id'], o['note']) for o in J['lots']]
    hh = 280 + 40 * (len(rows) + len(lots) + 6)
    im = Image.new('RGBA', (width, hh), (18, 18, 26, 255)); d = ImageDraw.Draw(im)
    d.text((24, 18), title, font=F(34), fill=(255, 255, 255)); d.text((24, 66), sub, font=F(20, False), fill=(200, 200, 210))
    x, y = 24, 110
    for st, col in STATUS.items():
        d.rectangle((x, y + 6, x + 40, y + 22), outline=col, width=4); d.text((x + 52, y + 14), st, font=F(20), fill=col, anchor='lm'); x += 200
    d.rectangle((x, y + 4, x + 40, y + 24), fill=(236, 214, 110)); d.text((x + 52, y + 14), 'open lot (kept free for story)', font=F(20), fill=(236, 214, 110), anchor='lm')
    x += 420; d.polygon([(x, y + 6), (x + 30, y + 6), (x + 30, y), (x + 44, y + 14), (x + 30, y + 28), (x + 30, y + 22), (x, y + 22)], fill=(240, 130, 40))
    d.text((x + 56, y + 14), 'way out of the village (arrow only)', font=F(20), fill=(240, 150, 70), anchor='lm')
    y += 56; d.text((24, y + 12), 'Fade, not stop:', font=F(22), fill=(255, 255, 255), anchor='lm'); x = 230
    for (dm, col), nm in zip(V.FADE['stops'], ['cobble', 'worn', 'crumbling', 'gravel', 'dirt', 'trail', 'grass']):
        d.rectangle((x, y, x + 150, y + 24), fill=tuple(col)); d.text((x + 75, y + 12), '%s %dm' % (nm, dm), font=F(15), fill=(20, 20, 20), anchor='mm'); x += 156
    d.text((x + 10, y + 12), 'lanes narrow, houses thin out', font=F(18, False), fill=(220, 220, 230), anchor='lm')
    y += 44; d.text((24, y + 12), 'Place IDs (ChatGPT brief):', font=F(22), fill=(255, 255, 255), anchor='lm'); x = 340
    for st, col in RES_COL.items():
        d.rounded_rectangle((x, y, x + 130, y + 26), 6, fill=col); d.text((x + 65, y + 13), st, font=F(16), fill=(255, 255, 255), anchor='mm'); x += 145
    y += 50; d.text((24, y), 'What has to change or be decided', font=F(24), fill=(255, 120, 120)); y += 40
    for n, t in rows:
        pin(d, (44, y + 12), n, 15); d.text((76, y + 12), t, font=F(20, False), fill=(235, 235, 240), anchor='lm'); y += 40
    y += 10; d.text((24, y), 'Open lots', font=F(24), fill=(236, 214, 110)); y += 40
    for n, t in lots:
        d.text((30, y + 12), n, font=F(20), fill=(236, 214, 110), anchor='lm'); d.text((96, y + 12), t, font=F(20, False), fill=(235, 235, 240), anchor='lm'); y += 40
    return im.crop((0, 0, width, y + 20))


def game(painted):
    im = Image.open(D / 'village-game.png').convert('RGBA')
    if painted and RAW:
        raw = Image.open(RAW).convert('RGBA'); raw = raw.resize((int(raw.width * S), int(raw.height * S)), Image.LANCZOS)
        im.alpha_composite(raw, (int((RAW_ORG[0] - SX0) * S), int((RAW_ORG[1] - SY0) * S)))
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # screen grid
    for c in range(-1, 8):
        for r in range(-4, 10):
            x, y = (c - 2) * 656, (r - 1) * 352
            if not (SX0 <= x <= SX1 and SY0 <= y <= SY1):
                continue
            p0 = gp(x, y); p1 = gp(x + 688, y + 384)
            d.rectangle((*p0, *p1), outline=(255, 255, 255, 70), width=1)
            d.text((p0[0] + 6, p0[1] + 4), 'c%dr%d' % (c, r), font=F(14), fill=(255, 255, 255, 150))
    for a in J['areas']:
        col = STATUS[a['status']]
        for rc in area_rects(a):
            p0, p1 = gp(rc[0], rc[1]), gp(rc[2], rc[3])
            if a['status'] == 'built':
                d.rectangle((*p0, *p1), outline=col + (255,), width=4)
            else:
                dashed(d, [p0, (p1[0], p0[1]), p1, (p0[0], p1[1])], col + (255,), 4)
    for o in J['lots']:
        dashed(d, [gp(*p) for p in o['poly']], (236, 214, 110, 255), 3, 10)
    im.alpha_composite(ov); d = ImageDraw.Draw(im)
    for a in J['areas']:
        rc = a['rect']; la = a.get('label_at') or ((rc[0] + rc[2]) / 2, rc[3] - 60)
        tag(d, gp(*la), a['name'], STATUS[a['status']], f=F(24), outline=STATUS[a['status']])
    for (t, x, y, h, kind) in J['labels']:
        if kind == 'tag':
            tag(d, gp(x, y), t, f=F(16))
        elif kind == 'lot':
            tag(d, gp(x, y), t, (40, 30, 0), (236, 214, 110, 235), F(18))
        elif kind == 'beyond':
            tag(d, gp(x, y - 70), t, (255, 200, 150), f=F(18))
    for (ids, x, y, st) in V.RESERVE:
        tag(d, gp(x, y), ids, (255, 255, 255), RES_COL[st] + (235,), F(15))
    for (x, y) in LEVELS:
        h = hg(x, y); tag(d, gp(x, y), '%+.1f m' % h if abs(h) > 0.05 else '0 m', (255, 236, 160), (30, 25, 10, 220), F(16))
    for (n, (x, y), h, t) in J['findings']:
        h = hg(x, y) if h is None else h; pin(d, gp(x, y - 26 * 4.6), n)
    return im


def top():
    im = Image.open(D / 'village-top.png').convert('RGBA'); d = ImageDraw.Draw(im)
    for o in J['lots']:
        dashed(d, [tp(*p) for p in o['poly']], (236, 214, 110, 255), 3, 10)
    for a in J['areas']:
        col = STATUS[a['status']]
        for rc in area_rects(a):
            pts = [tp(rc[0], rc[1]), tp(rc[2], rc[1]), tp(rc[2], rc[3]), tp(rc[0], rc[3])]
            (d.polygon(pts, outline=col, width=3) if a['status'] == 'built' else dashed(d, pts, col, 3, 14))
    for a in J['areas']:
        rc = a['rect']; la = a.get('label_at') or ((rc[0] + rc[2]) / 2, rc[3] - 60)
        tag(d, tp(*la), a['name'], STATUS[a['status']], f=F(18), outline=STATUS[a['status']])
    for (x, y) in LEVELS:
        h = hg(x, y); tag(d, tp(x, y + 60), '%+.1f m' % h if abs(h) > 0.05 else '0 m', (255, 236, 160), (30, 25, 10, 220), F(14))
    for (t, x, y, h, kind) in J['labels']:
        if kind == 'lot':
            tag(d, tp(x, y), t, (40, 30, 0), (236, 214, 110, 235), F(14))
        elif kind == 'beyond':
            tag(d, tp(x, y), t, (255, 200, 150), f=F(14))
    for (ids, x, y, st) in V.RESERVE:
        tag(d, tp(x, y), ids, (255, 255, 255), RES_COL[st] + (235,), F(12))
    for (n, (x, y), h, t) in J['findings']:
        pin(d, tp(x, y, h), n, 13)
    # scale bar + north
    x0, y0 = 30, im.height - 50
    d.rectangle((x0, y0, x0 + 50 * T['ppm'], y0 + 10), fill=(255, 255, 255)); d.text((x0, y0 - 26), '50 m', font=F(18), fill=(255, 255, 255))
    d.polygon([(im.width - 50, 30), (im.width - 64, 70), (im.width - 36, 70)], fill=(255, 255, 255)); d.text((im.width - 50, 84), 'N', font=F(20), fill=(255, 255, 255), anchor='mm')
    return im


if '--clean' in sys.argv:   # plain map: paintings laid in, area names and ways out only
    im = Image.open(D / 'village-game.png').convert('RGBA')
    if RAW:
        raw = Image.open(RAW).convert('RGBA'); raw = raw.resize((int(raw.width * S), int(raw.height * S)), Image.LANCZOS)
        im.alpha_composite(raw, (int((RAW_ORG[0] - SX0) * S), int((RAW_ORG[1] - SY0) * S)))
    d = ImageDraw.Draw(im); k = S / 0.5
    for a in J['areas']:
        rc = a['rect']; la = a.get('label_at') or ((rc[0] + rc[2]) / 2, rc[3] - 60)
        tag(d, gp(*la), a['name'], STATUS[a['status']], f=F(int(26 * k)), outline=STATUS[a['status']])
    for (t, x, y, h, kind) in J['labels']:
        if kind == 'beyond' or t in ('church', 'grotto', 'old liquidambar', 'plank house', 'beneficio', 'portal cafe'):
            tag(d, gp(x, y - (70 if kind == 'beyond' else 0)), t, (255, 200, 150) if kind == 'beyond' else (255, 255, 255), f=F(int(18 * k)))
    im.convert('RGB').save(D / 'village-map-clean.png'); print('clean'); sys.exit()
lg = legend(1500, 'Whole village: rough massing model v2 (fade, not stop)', 'Game camera. Heights vs the square (0 m). Grid = screens (cXrY). Rough boxes, not art.')
for painted, name in ((False, 'village-game-labelled.png'), (True, 'village-game-painted.png')):
    im = game(painted)
    k = im.width / lg.width; l2 = lg.resize((im.width, int(lg.height * k)), Image.LANCZOS) if k < 1 else lg
    out = Image.new('RGBA', (im.width, im.height + l2.height), (18, 18, 26, 255)); out.paste(im, (0, 0)); out.paste(l2, (0, im.height))
    out.convert('RGB').save(D / name)
tp_ = top(); tp_.convert('RGB').save(D / 'village-top-labelled.png')
print('ok')
