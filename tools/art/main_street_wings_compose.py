"""Compose the main street wings guide. python tools/art/main_street_wings_compose.py OUTDIR

Reads OUTDIR/wings-ground-1x.png + wings-render-2x.png (main_street_wings_blender.py) and the painted
art/painted/main_street/composite.png, writes:
  wings-guide-2x.png       Blender wings with the painted street dropped in the middle (2400 x 2176)
  wings-guide-labelled-2x.png  same with the slow-fade notes and the new section frame
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[-1]); REPO = Path(__file__).resolve().parents[2]
W, H, WING = 1200, 1088, 256
sys.path.insert(0, str(Path(__file__).resolve().parent))
from main_street_wings_blender import STREETS  # noqa: E402


def F(s):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
    except OSError:
        return ImageFont.load_default()


g = Image.open(OUT / 'wings-ground-1x.png').convert('RGBA').resize((W * 2, H * 2), Image.NEAREST)
r = Image.open(OUT / 'wings-render-2x.png').convert('RGBA')
im = Image.alpha_composite(g, r)
ms = Image.open(REPO / 'art/painted/main_street/composite.png').convert('RGBA').resize((688 * 2, H * 2), Image.NEAREST)
im.paste(ms, (WING * 2, 0))
im.convert('RGB').save(OUT / 'wings-guide-2x.png')

ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
# light wear begins only in the outer ~64 px of each wing (Matt: it should not fade or crumble fast)
for name, (y0, y1) in STREETS.items():
    for x0, x1 in ((0, 64), (W - 64, W)):
        d.rectangle((x0 * 2, y0 * 2, x1 * 2 - 1, y1 * 2 - 1), fill=(240, 170, 40, 70))
im2 = Image.alpha_composite(im, ov); d = ImageDraw.Draw(im2)
for x in (WING * 2, (W - WING) * 2):
    for y in range(0, H * 2, 28):
        d.line((x, y, x, y + 14), fill=(255, 230, 60), width=4)


def tag(xy, t, s=30, bg=(20, 20, 28, 235)):
    bb = d.textbbox(xy, t, font=F(s), anchor='mm')
    d.rounded_rectangle((bb[0] - 10, bb[1] - 6, bb[2] + 10, bb[3] + 6), 8, fill=bg)
    d.text(xy, t, font=F(s), fill='white', anchor='mm')


tag((WING, 40 * 2), 'NEW WEST WING', 32, (120, 95, 0, 235))
tag(((W - WING / 2) * 2, 40 * 2), 'NEW EAST WING', 32, (120, 95, 0, 235))
for name, (y0, y1) in STREETS.items():
    tag((WING * 2 // 2, (y0 + y1)), name, 22)
    tag(((W - WING / 2) * 2, (y0 + y1)), name, 22)
tag((W, 2 * 1030), 'river continues both ways', 24)
y = H * 2 - 150
d.rounded_rectangle((20, y - 14, 1100, H * 2 - 20), 10, fill=(20, 20, 28, 235))
d.rectangle((40, y + 4, 80, y + 36), fill=(240, 170, 40))
d.text((96, y + 20), 'light wear starts here (a few loose stones, weeds in joints)', font=F(26), fill='white', anchor='lm')
d.text((40, y + 70), 'everything else: same cobbles and sidewalks as main street', font=F(26), fill='white', anchor='lm')
im2.convert('RGB').save(OUT / 'wings-guide-labelled-2x.png')
print('ok')
