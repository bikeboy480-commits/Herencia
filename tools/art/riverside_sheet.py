"""Labelled guide sheet for the riverside west pack.

python tools/art/riverside_sheet.py RENDER_DIR OUTDIR
RENDER_DIR: output of riverside_blender.py. Writes 01-riverside-model-2x.png (clean) and 02-riverside-labelled-2x.png.
"""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RD, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
J = json.load(open(RD / 'riverside-marks.json'))
SX0, SY0, SX1, SY1 = J['window']; S = J['scale']; M = J['marks']
shutil.copy(RD / 'riverside-model-2x.png', OUT / '01-riverside-model-2x.png')
im = Image.open(RD / 'riverside-model-2x.png').convert('RGB'); d = ImageDraw.Draw(im)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 28)
FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)


def tag(text, x, y, col=(255, 255, 255), font=F):
    d.text((x, y), text, font=font, fill=col, anchor='mm', stroke_width=4, stroke_fill=(20, 20, 24))


def at(name, text, dx=0, dy=0, col=(255, 255, 255), font=F):
    x, y = M[name]; tag(text, (x - SX0) * S + dx, (y - SY0) * S + dy, col, font)


at('spot', 'RIVERSIDE HANGOUT: benches, juice stand, big tree, steps to the water', 60, 190, (255, 220, 90))
at('pinch_-560', 'bank-side house: walk squeezes behind it', 0, -40)
at('pinch_-980', 'bank-side house', 0, -40)
at('walk', 'river walk behind the parapet', -140, 0, font=FS)
at('walk_w', 'walk narrows to dirt going west', 140, -40, font=FS)
at('callejon_1', 'callejon 1 down from side street 1', 0, -60, font=FS)
at('callejon_2', 'callejon 2', 0, -60, font=FS)
at('huertos', 'huertos (fruit trees behind low walls)', 0, 0)
at('lot', 'OPEN LOT OL3: keep open (future place)', 0, 0, (255, 220, 90))
at('house_top', 'houses face the river side, plainer going west; lavaderos + tinacos on azoteas', 0, -40, font=FS)
at('south', 'south bank: path, a few trees, milpa', 0, -40)
at('upstream', '<- river upstream (later)', 140, 0, (255, 220, 90))
at('east', 'on to main street ->', -130, 60, (255, 220, 90), FS)
tag('river (2 m below the walk)', im.width / 2, (1975 - SY0) * S, (255, 255, 255))
tag('white figures = people (1.65 m) for scale', im.width - 330, 40, (230, 230, 230), FS)
im.save(OUT / '02-riverside-labelled-2x.png')
print('ok', im.size)
