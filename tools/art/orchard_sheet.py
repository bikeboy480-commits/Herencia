"""Orchard guide joined to the finished school art: pastes the school's painted right side into the guide's first 212 px,
with the two trails that ChatGPT has to carry on across it, and writes the reference pictures for the pack.

python tools/art/layout_sheet.py orchard RENDER_DIR OUTDIR     (first: walk check and labelled sheet)
python tools/art/orchard_sheet.py OUTDIR
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]; OUT = Path(sys.argv[1])
STRIP = 212                                                                 # px at 1x: school section x 1100..1312
TRAILS = [([(92, 386), (130, 390), (170, 398), (216, 402)], 26), ([(-6, 638), (40, 629), (90, 622), (150, 611), (216, 602)], 24)]


def school():
    """The finished school section as the game stacks it, 1x."""
    doc = json.load(open(ROOT / 'content/village_greybox/painted/school_court.json'))['screens'][0]; base = ROOT / 'content/village_greybox'
    im = Image.open(base / doc['image']).convert('RGBA')
    for c in sorted(doc['cutouts'], key=lambda c: c['base_y']):
        if 'works' not in c['image']:
            im.alpha_composite(Image.open(base / c['image']).convert('RGBA'), tuple(c.get('at', (0, 0))))
    im.alpha_composite(Image.open(base / doc['overhead']).convert('RGBA')); return im.convert('RGB')


art = school(); w, h = art.size
strip = art.crop((w - STRIP, 0, w, h)); big = strip.resize((STRIP * 2, h * 2), Image.NEAREST)
big.save(OUT / 'strip-school-2x.png')
trail = big.copy(); d = ImageDraw.Draw(trail)
for pts, wd in TRAILS:
    p = [(x * 2, y * 2) for x, y in pts]; d.line(p, fill=(200, 160, 112), width=wd * 2, joint='curve')
for name in ('01-orchard-model-2x', '02-orchard-labelled-2x'):
    im = Image.open(OUT / f'{name}.png').convert('RGB'); im.paste(trail, (0, 0)); ImageDraw.Draw(im).line([(STRIP * 2, 0), (STRIP * 2, 24)], fill=(255, 40, 40), width=3); im.save(OUT / f'{name}.png')
guide = Image.open(OUT / '01-orchard-model-2x.png').resize((1312, 800))
joined = Image.new('RGB', (w - STRIP + 1312, h)); joined.paste(art, (0, 0)); joined.paste(guide, (w - STRIP, 0)); joined.save(OUT / '03-joined-to-school-1x.png')
art.crop((w - 700, 0, w, h)).resize((1400, h * 2), Image.NEAREST).save(OUT / 'school-right-side-2x.png')
