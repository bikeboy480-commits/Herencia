"""Greener greens (D-079): plants turn green, everything else keeps its colour."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "art"))
from greens import greener  # noqa: E402

LEMON, LEAF, OCHRE, STONE = (236, 228, 30), (60, 100, 30), (240, 170, 50), (150, 140, 125)


def picture(*rows):
    a = np.zeros((len(rows) * 20, 40, 4), np.uint8)
    for i, (left, right) in enumerate(rows):
        a[i * 20:i * 20 + 20, ::2, :3], a[i * 20:i * 20 + 20, 1::2, :3] = left, right
    a[..., 3] = 255
    return a


def test_yellow_leaves_turn_green():
    out = greener(picture((LEMON, LEAF)))[10, 20].astype(int)
    assert out[1] > out[0] * 1.2


def test_walls_and_stone_stay():
    a = picture((OCHRE, OCHRE), (STONE, STONE))
    assert (greener(a) == a).all()


def test_kept_box_and_transparent_pixels_stay():
    a = picture((LEMON, LEAF))
    a[:, 30:, 3] = 0
    out = greener(a, keep=[(0, 0, 10, 20)])
    assert (out[:, :10] == a[:, :10]).all() and (out[:, 30:] == a[:, 30:]).all()


def test_olive_crown_is_duller_than_green():
    a = picture((LEMON, LEAF))
    green, olive = greener(a)[10, 20].astype(int), greener(a, olive=[(-20, -20, 60, 40)])[10, 20].astype(int)
    assert np.ptp(olive) < np.ptp(green) and olive[0] / olive[1] > green[0] / green[1]
