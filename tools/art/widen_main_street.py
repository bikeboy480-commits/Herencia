"""One-off migration (Matt 2026-12-18): widen the main street section from 688 to 1200 px, 256 px each side, so its
side streets carry on instead of stopping at the section edge (thread "Fade main street side streets out").

    python tools/art/widen_main_street.py <herencia-content repo> [--seed=7]

- ground.png      -> main_street_wings_ground.py output (old ground at x 256..944, wings quilted from it)
- pieces.json     -> size 1200 x 1088, every piece shifted +256, plus the wing houses: Chat's unused spares
                     (terraces-v1 and alternates-v2-repainted in the content repo), flush against the end houses
- routines        -> every point shifted +256
Run once, then tools/art/build_main_street.py. Running it again on a widened section does nothing.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
CONTENT = Path(sys.argv[1]).resolve()
SEED = next((a for a in sys.argv if a.startswith('--seed=')), '--seed=7')
MS = 'art/painted/main_street'
DX, NEW_W = 256, 1200
SPARES = CONTENT / 'art-src/main_village/main_street'
CAST, CONTACT, HOOK_Y = (10, 3), 2, -74     # same ground shadow as the other main street houses (import_alone.py)

# wing houses, from the painted row's end house outward. (id, source, row at_y, side)
WINGS = [
    ('row_a_w', 'a1_house', 'w', 255, ['t08_counter', 't05_posters', 't10_blue_band']),
    ('row_b_w', 't03_tin_shop', 'w', 491, ['alt06_pink_passage']),
    ('row_a_e', 'a4_house', 'e', 255, ['alt03_turquoise_pair']),
    ('row_b_e', 'b4_estetica', 'e', 491, ['t17_zinc_fence', 't16_corner_store']),
    ('row_c_e', 't07_zaguan', 'e', 692, ['alt04_produce_pair']),
]
LOOSE = [('t12_shutter', 20, 692)]          # west row C: the painted garden runs on, one shop at the wing's far end
ALT = {'alt06_pink_passage': '06-pink-residence-and-arched-passage', 'alt03_turquoise_pair': '03-turquoise-and-cream-residences',
       'alt04_produce_pair': '04-produce-shop-and-residence'}


def spare(pid):
    if pid in ALT:          # exact 2x paintings: halve
        im = Image.open(SPARES / 'alternates-v2-repainted' / f'{ALT[pid]}.png').convert('RGBA')
        im = im.resize((im.width // 2, im.height // 2), Image.NEAREST)
    else:
        im = Image.open(SPARES / 'terraces-v1/1x' / f'{pid}.png').convert('RGBA')
    a = np.array(im)
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    out = np.zeros((ys.max() - ys.min() + 3, xs.max() - xs.min() + 3, 4), np.uint8)   # 1 px clear margin
    out[1:-1, 1:-1] = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return out


def shadow_mask(op):
    h, w = op.shape
    cols = [x for x in range(w) if op[:, x].sum() > 20]
    front = h - 2
    dx, dy = CAST
    sh = np.zeros((h + dy + CONTACT + 1, w + dx + 1), bool)
    x0, x1 = min(cols), max(cols) + 1
    sh[front + 1:front + 1 + CONTACT, x0:x1] = True
    rows = np.where(op[:, x1 - 1])[0]
    for t in np.linspace(0, 1, dx + 1):
        ox, oy = int(round(t * dx)), int(round(t * dy))
        sh[rows.min() + oy + int(0.5 * (front - rows.min())):front + 1 + oy, x1 - 1 + ox] = True
        sh[front + 1:front + 1 + oy, x0 + ox:x1 + ox] = True
    sh[:h, :w] &= ~op
    return sh


def main():
    path = REPO / MS / 'pieces.json'
    plan = json.loads(path.read_text(encoding='utf-8'))
    if plan['size'][0] == NEW_W:
        print('already wide'); return
    subprocess.run([sys.executable, str(REPO / 'tools/art/main_street_wings_ground.py'), str(REPO / MS / 'ground.png'), SEED], check=True)
    for p in plan['pieces']:
        p['at'][0] += DX
    plan['size'] = [NEW_W, plan['size'][1]]
    P = {p['id']: p for p in plan['pieces']}

    def width(pid):
        return Image.open(REPO / P[pid]['image']).width

    def add(pid, x_left, at_y, hook_side):
        a = spare(pid); op = a[..., 3] > 0; h, w = op.shape
        Image.fromarray(a).save(REPO / MS / 'pieces' / f'{pid}.png')
        Image.fromarray((shadow_mask(op) * 255).astype(np.uint8), 'L').save(REPO / MS / 'pieces' / f'{pid}_shadow.png')
        p = {'id': pid, 'kind': 'building', 'image': f'{MS}/pieces/{pid}.png', 'at': [int(x_left + (w - 1) // 2), int(at_y)],
             'shadow': f'{MS}/pieces/{pid}_shadow.png', 'shadow_offset': [0, 0], 'margin': 1,
             'hook': [[int(hook_side * (w // 2 - 8)), HOOK_Y]]}
        P[pid] = p; plan['pieces'].append(p)
        return w

    for _, end, side, at_y, ids in WINGS:
        left = P[end]['at'][0] - (width(end) - 1) // 2
        if side == 'w':
            x = left + 2                         # 1 px margins overlap: flush walls
            for pid in ids:
                w = spare(pid).shape[1]
                x -= w; add(pid, x, at_y, +1); x += 2
        else:
            x = left + width(end) - 2
            for pid in ids:
                x += add(pid, x, at_y, -1) - 2
    for pid, x, at_y in LOOSE:
        add(pid, x, at_y, +1)
    path.write_text(json.dumps(plan, indent=1) + '\n', encoding='utf-8')

    rpath = REPO / 'content/village_greybox/routines/main_street.json'
    rt = json.loads(rpath.read_text(encoding='utf-8'))
    for c in rt['crowds']:
        if c['section'] != 'vgb.section.main_street':
            continue
        for person in c['people']:
            person['start'][0] += DX
            for steps in person['routine'].values():
                for s in steps:
                    if s[0] == 'go':
                        s[1][0] += DX
    rpath.write_text(json.dumps(rt, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('widened: pieces', len(plan['pieces']))


if __name__ == '__main__':
    main()
