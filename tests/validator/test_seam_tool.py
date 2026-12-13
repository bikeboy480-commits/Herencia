"""tools/art/seam_check.py: screen previews cut from one canvas pass, independent paintings fail."""
import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location("seam_check", Path(__file__).parents[2] / "tools" / "art" / "seam_check.py")
seam_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seam_check)


def _cut(tmp_path, canvas):
    for c in (0, 1):
        for r in (0, 1):
            Image.fromarray(canvas[r * 20:r * 20 + 24, c * 30:c * 30 + 34]).save(tmp_path / f"c{c}r{r}.png")


def test_crops_of_one_canvas_pass(tmp_path):
    rng = np.random.default_rng(1)
    _cut(tmp_path, rng.integers(0, 255, (44, 64, 4), dtype=np.uint8) | np.uint8(1))
    assert seam_check.main([str(tmp_path), "--step", "30", "20"]) == 0


def test_repainted_screen_fails(tmp_path):
    rng = np.random.default_rng(2)
    _cut(tmp_path, rng.integers(0, 255, (44, 64, 4), dtype=np.uint8))
    Image.new("RGBA", (34, 24), (9, 9, 9, 255)).save(tmp_path / "c1r1.png")
    assert seam_check.main([str(tmp_path), "--step", "30", "20"]) == 1
