"""Labelled guide sheets for the small market pack.

python tools/art/market_sheet.py RENDER_DIR WORLD_1X OUTDIR

RENDER_DIR: output of market_blender.py (market-model-2x.png, market-marks.json).
WORLD_1X: town-map village-map-full-1x (square canvas frame, origin x 0, y -704).
Writes 01-market-model-2x.png (clean), 02-market-labelled-2x.png, 03-locked-bottom-edge-2x.png.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RD, WORLD, OUT = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
J = json.load(open(RD / 'market-marks.json'))
SX0, SY0, SX1, SY1 = J['window']; S = J['scale']; M = J['marks']
model = Image.open(RD / 'market-model-2x.png').convert('RGBA')
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)


def px(x, y):
    return ((x - SX0) * S, (y - SY0) * S)


# locked bottom band: the painted square, x 0..SX1, y 0..32 (square canvas)
world = Image.open(WORLD).convert('RGBA')
band = world.crop((0, 704, SX1, 704 + SY1)).resize((SX1 * 2, SY1 * 2), Image.NEAREST)
clean = model.copy(); clean.alpha_composite(band, (int(px(0, 0)[0]), int(px(0, 0)[1])))
clean.convert('RGB').save(OUT / '01-market-model-2x.png')
band.save(OUT / '03-locked-bottom-edge-2x.png')

im = clean.copy(); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
# lane painting overlap (its window x -176..880, y -1344..-256)
x0, y0 = px(-176, SY0); x1, y1 = px(SX1, -256)
for k in range(int(x0) - 600, int(x1), 28):
    d.line([(k, y1), (k + (y1 - y0), y0)], fill=(255, 255, 255, 40), width=3)
d.rectangle([x0, y0, x1, y1], outline=(255, 210, 60, 230), width=4)
# locked square band
bx0, by0 = px(0, 0); d.rectangle([bx0, by0, px(SX1, SY1)[0] - 1, px(SX1, SY1)[1] - 1], outline=(240, 60, 60, 255), width=4)
im.alpha_composite(ov); d = ImageDraw.Draw(im)


def tag(text, x, y, col=(255, 255, 255), font=F, anchor='mm'):
    d.text((x, y), text, font=font, fill=col, anchor=anchor, stroke_width=4, stroke_fill=(20, 20, 24))


def at(name, text, dx=0, dy=0, col=(255, 255, 255)):
    x, y = px(*M[name]); tag(text, x + dx, y + dy, col)


tag('OVERLAPS THE CLIMBING LANE PAINTING (yellow box): lane, stair and lane houses match that painting', (x0 + x1) / 2, y0 + 26, (255, 220, 90), FS)
tag('LOCKED: painted square (bottom 32 px). Continue its roofs upward, never restart', (bx0 + px(SX1, 0)[0]) / 2, by0 - 24, (255, 120, 110), FS)
at('hall', 'covered market hall: open arcade facing the plaza', 0, -20)
at('lane_house', 'first lane house (shop faces the lane)', 60, -30)
at('lane_foot', 'lane foot +2.5 m', 40, 40, (255, 220, 90))
at('stalls_s', 'stalls along the front parapet', 0, 110)
at('stalls_w', 'stalls', -10, -40)
at('stalls_e', 'stalls', 0, -40)
at('aisle', 'open plaza +2.5 m: walk-through aisle', 40, -10)
tag('white figures = people (1.65 m) for scale', px(330, -150)[0], px(330, -150)[1], (230, 230, 230), FS)
at('pila', 'public tap', 0, -40)
at('tree', 'big shade tree on the bank', 0, -30)
at('west_steps', 'steps up to the garden path', -40, -60)
at('garden_path', 'path to the back gardens (loop A)', 150, 0)
at('front_wall', '2.5 m retaining wall + parapet, back yards below (hidden by roofs)', 0, 70)
tag('walk in from the atrio ->', px(SX1, -215)[0] - 150, px(SX1, -215)[1] + 10, (255, 220, 90), FS)
tag('back of the square row: roofs, tinacos, yards', px(240, -40)[0], px(240, -40)[1], (255, 255, 255), FS)
im.convert('RGB').save(OUT / '02-market-labelled-2x.png')
print('ok', im.size)
