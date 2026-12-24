"""One village look (D-078): same material, same look, in every area."""
import subprocess
import sys

from PIL import Image

from conftest import ROOT
from herencia_validator import look

TOOL = ROOT / "tools" / "art" / "look_check.py"


def test_shipped_areas_match_or_have_a_plan():
    r = subprocess.run([sys.executable, str(TOOL)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_known_misses_have_a_fix():
    for mat in look.load()["materials"].values():
        for sf in mat["surfaces"]:
            assert ("miss" in sf) == ("fix" in sf)


def test_other_water_and_lemon_leaves_miss(tmp_path):
    img = tmp_path / "new.png"
    im = Image.new("RGBA", (60, 30), (0, 0, 0, 0))
    im.paste((30, 80, 130, 255), (0, 0, 30, 30))          # blue water
    im.paste((243, 228, 35, 255), (30, 0, 60, 30))        # lemon yellow leaves
    im.save(img)
    r = subprocess.run([sys.executable, str(TOOL), str(img), "--box", "0,0,30,30:river_water",
                        "--box", "30,0,30,30:tree_crown"], capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout.count("MISS") == 2


def test_olive_leaves_pass_and_empty_boxes_do_not():
    olive = Image.new("RGBA", (30, 30), (171, 159, 45, 255))
    limits = look.load()["materials"]["tree_crown"]["limits"]
    assert look.misses(look.measure(olive, [0, 0, 30, 30]), limits) == []
    assert look.measure(olive, [10, 0, 30, 30]) is None
    assert look.measure(Image.new("RGBA", (30, 30)), [0, 0, 30, 30]) is None
