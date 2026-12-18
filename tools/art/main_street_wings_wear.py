"""Light wear at the outer ends of main street's wing side streets (Matt 2026-12-18: fade slowly).

    python tools/art/main_street_wings_wear.py

Takes short stretches of worn cobble (dirt in the joints, the odd stone gone) from ChatGPT's crumble strip
(art/painted/main_street/sources/crumble_side_street_v1_1x.png, the side street wearing out; its cobble band is
rows 77..110) and lays them into the outer end of side streets 1 and 2 in both wings, joined to the existing
cobbles by a minimum-error cut. Only the cobble band between the kerb lines changes. Edits ground.png in place;
running it twice gives the same result (it starts from the quilted wing ground of main_street_wings_ground.py).
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'tools/art'))
from main_street_wings_ground import min_cut  # noqa: E402

MS = REPO / 'art/painted/main_street'
CRUMBLE = MS / 'sources/crumble_side_street_v1_1x.png'
CY0 = 79                          # crumble rows 79..108 = cobbles inside the kerb lines
ROWS = {'street_1': 324, 'street_2': 542}   # section row of the same band
H = 29
END, OV = 56, 16                  # worn stretch at each wing's far end, cut overlap
# crumble columns (light wear: dirt in the joints, a stone or two gone), one per street end
SRC = {('street_1', 'e'): 836, ('street_2', 'e'): 858, ('street_1', 'w'): 880, ('street_2', 'w'): 816}


def main():
    subprocess.run([sys.executable, str(REPO / 'tools/art/main_street_wings_ground.py'), str(MS / 'ground.png'), '--seed=7'], check=True)
    g = np.asarray(Image.open(MS / 'ground.png').convert('RGB')).astype(np.int32).copy()
    c = np.asarray(Image.open(CRUMBLE).convert('RGB')).astype(np.int32)
    W = g.shape[1]
    for (street, side), sx in SRC.items():
        y = ROWS[street]
        chunk = c[CY0:CY0 + H, sx:sx + END + OV]
        if side == 'e':
            x0 = W - END - OV
            cur = g[y:y + H, x0:x0 + OV]
            cut = min_cut(cur, chunk[:, :OV])
            for r in range(H):
                g[y + r, x0 + cut[r]:W] = chunk[r, cut[r]:]
        else:
            ov = g[y:y + H, END:END + OV]
            cut = min_cut(chunk[:, END:], ov)          # chunk on the left, painted cobbles on the right
            for r in range(H):
                g[y + r, 0:END + cut[r]] = chunk[r, :END + cut[r]]
    Image.fromarray(g.astype(np.uint8)).save(MS / 'ground.png')
    print('wear laid at', len(SRC), 'street ends')


if __name__ == '__main__':
    main()
