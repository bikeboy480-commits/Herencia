"""Section art pipeline checks T-37 to T-39 (docs/art-section-pipeline.md section 8): people on walkable ground,
pixel density (mixels), and the art catalog with provenance and section spend."""
import json
import subprocess
import sys

import numpy as np
import pytest
from PIL import Image

from conftest import ROOT
from herencia_validator import catalog, density, people
from test_painted import C1, C3, PAINTED, _issues, _prop_png, _with_prop, pws  # noqa: F401
from test_routines import ROUTINES, _codes, _section_doc, _walker

TOOLS = ROOT / "tools" / "art"


def _art(w=40, h=30, seed=1, colors=((32, 32, 48), (192, 160, 128), (128, 128, 128))):
    """Native 1x pixel art: random pixels from a few colours."""
    rng = np.random.default_rng(seed)
    pal = np.array(colors, dtype=np.uint8)
    a = pal[rng.integers(0, len(pal), size=(h, w))]
    return Image.fromarray(np.dstack([a, np.full((h, w), 255, np.uint8)]), "RGBA")


def _up(img, kx, ky=None):
    return img.resize((img.width * kx, img.height * (ky or kx)), Image.NEAREST)


# ---------------------------------------------------------------- T-38 pixel density
def test_native_art_is_1x():
    assert density.block_scale(_art()) == (1, 1)
    assert not density.scaled(density.block_scale(_art()))


@pytest.mark.parametrize("k", [2, 3, 4])
def test_scaled_art_is_found(k):
    assert density.block_scale(_up(_art(), k)) == (k, k)


def test_scaled_art_found_at_any_offset():
    big = _up(_art(), 2)
    shifted = Image.new("RGBA", (big.width + 1, big.height + 1), (0, 0, 0, 0))
    shifted.paste(big, (1, 1))
    assert density.block_scale(shifted) == (2, 2)


def test_flat_or_one_axis_patterns_are_not_mixels():
    assert density.block_scale(Image.new("RGBA", (64, 64), (9, 9, 9, 255))) is None
    stripes = _up(_art(60, 20), 1, 3)          # rows repeat 3 times (tile courses), columns are native
    assert not density.scaled(density.block_scale(stripes))


def test_scaled_part_in_a_painting():
    painting = _art(256, 192, seed=2)
    painting.paste(_up(_art(40, 40, seed=3), 2), (101, 61))
    found = density.merge_boxes(density.scaled_windows(painting))
    assert len(found) == 1
    (x0, y0, x1, y1), k, _ = found[0]
    assert k == (2, 2) and x0 <= 140 <= x1 and y0 <= 100 <= y1
    assert density.scaled_windows(_art(256, 192, seed=2)) == []


def test_scaled_prop_is_an_error(pws):
    small = _art(29, 18, colors=((0x20, 0x20, 0x30), (0xc0, 0xa0, 0x80)))
    canvas = Image.new("RGBA", (62, 41), (0, 0, 0, 0))
    canvas.paste(_up(small, 2), (2, 2))
    path = pws.root / "tst_core" / "assets/painted/props/bench.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)
    assert _with_prop(pws) == ["E_PROP_DENSITY"]


def test_scaled_part_in_screen_warns(pws):
    path = pws.root / "tst_core" / "assets/painted/p1_ground.png"
    img = Image.open(path).convert("RGBA")
    img.paste(_up(_art(16, 16, colors=((0x20, 0x20, 0x30), (0xc0, 0xa0, 0x80), (0x80, 0x80, 0x80))), 2), (4, 0))
    img.save(path)
    codes = {i.code for i in pws.run().issues}
    assert "W_PAINTED_DENSITY" in codes


# ---------------------------------------------------------------- T-37 people
def test_people_helpers():
    boxes = people.building_boxes([{"id": "casa", "wall": [10, 0, 60, 40], "roof": {"x": 8, "y": -20, "w": 54, "h": 20}}])
    assert people.on_building((20, 20), boxes) == ("casa", "wall")
    assert people.on_building((20, -5), boxes) == ("casa", "roof")
    assert people.on_building((20, 39), boxes) is None     # standing against the wall base
    assert people.on_building((70, 20), boxes) is None
    walk = np.zeros((50, 50), bool)
    walk[30:, :] = True
    assert people.off_walk((10, 10), walk) and not people.off_walk((10, 29), walk) and people.off_walk((99, 40), walk)
    art = (np.ones((40, 60), bool), 0, 10, 50)            # a stall: base y 50
    assert people.hidden_by((30, 45), [("stall", art)])[0] == "stall"
    assert people.hidden_by((30, 55), [("stall", art)]) is None   # in front of it
    assert people.hidden_by((80, 45), [("stall", art)]) is None   # beside it


def _ledger_on_screen(ws):
    ws.edit(PAINTED, lambda d: d["screens"][0].update(
        buildings=[{"id": "casa", "wall": {"x": 20, "y": 0, "w": 30, "h": 25}}]))


def _people_codes(ws):
    return sorted({i.code for i in ws.run().issues if "PERSON" in i.code})


def test_person_on_building_in_section_data(pws):
    _ledger_on_screen(pws)
    pws.write(ROUTINES, _section_doc([_walker([["go", [30, 30]], ["wait", 2], ["go", [10, 30]]])]))
    assert _people_codes(pws) == []
    pws.write(ROUTINES, _section_doc([_walker([["go", [30, 20]], ["wait", 2], ["go", [10, 30]]])]))
    assert _people_codes(pws) == ["E_PERSON_ON_BUILDING"]
    pws.write(ROUTINES, _section_doc([_walker([["wait", 2]], start=(30, 20))]))
    assert _people_codes(pws) == ["E_PERSON_ON_BUILDING"]


def test_person_hidden_behind_prop(pws):
    _prop_png(pws)
    _with_prop(pws)                                   # bench, art 58x37, base at y 50
    pws.write(ROUTINES, _section_doc([_walker([["go", [80, 56]], ["wait", 5], ["go", [10, 30]]])]))
    assert _people_codes(pws) == []
    pws.write(ROUTINES, _section_doc([_walker([["go", [80, 45]], ["wait", 5], ["go", [10, 30]]])]))
    assert _people_codes(pws) == ["W_PERSON_HIDDEN"]
    pws.write(ROUTINES, _section_doc([_walker([["go", [80, 45]], ["go", [10, 30]]])]))   # walks past
    assert _people_codes(pws) == []


def test_people_check_tool(tmp_path):
    walk = np.zeros((200, 300), np.uint8)
    walk[120:, :] = 255
    Image.fromarray(walk).save(tmp_path / "walk.png")
    ledger = {"buildings": [{"id": "casa", "wall": [20, 40, 120, 120], "roof": [16, 0, 124, 40]}],
              "props": [{"id": "stall", "kind": "stall_south", "at": [200, 170]}],
              "people": [{"id": "ok", "at": [60, 150]}, {"id": "roof", "at": [60, 20]},
                         {"id": "grass", "at": [250, 100]}, {"id": "behind", "at": [200, 160]}]}
    (tmp_path / "ledger.json").write_text(json.dumps(ledger))
    run = subprocess.run([sys.executable, str(TOOLS / "people_check.py"), "--walk", str(tmp_path / "walk.png"),
                          "--ledger", str(tmp_path / "ledger.json"), "--out", str(tmp_path / "o.png")],
                         capture_output=True, text=True)
    assert run.returncode == 1
    out = run.stdout
    assert "E_PERSON_ON_BUILDING roof" in out and "E_PERSON_OFF_WALK grass" in out
    assert "W_PERSON_HIDDEN behind" in out and " ok " not in out
    assert (tmp_path / "o.png").is_file()


# ---------------------------------------------------------------- T-39 catalog
def _entry(**over):
    e = {"id": "vil.prop.bench", "kind": "prop", "area": "main_village", "section": "vil.section.main_street",
         "status": "approved", "est_generations": 6, "used_generations": 4, "pixellab_ids": ["abc"],
         "tool": "create_map_object", "references": ["art-src/x.png"], "gate": 3, "source": "art-src/x.png"}
    e.update(over)
    return {k: v for k, v in e.items() if v is not None}


def _catalog(tmp_path, items, version="0.2", name="props.json", **extra):
    d = {"format": "herencia.art_catalog", "version": version, "items": items, **extra}
    (tmp_path / name).write_text(json.dumps(d))
    return catalog.check(catalog.load([tmp_path]))


def _cat_codes(cat):
    return sorted(i.code for i in cat.issues)


def test_catalog_clean(tmp_path):
    assert _cat_codes(_catalog(tmp_path, [_entry()])) == []
    assert _cat_codes(_catalog(tmp_path, [_entry(tool="kit", pixellab_ids=None)])) == []   # assembled: no ids


def test_catalog_provenance(tmp_path):
    assert _cat_codes(_catalog(tmp_path, [_entry(gate=None, tool=None)])) == ["E_CATALOG_PROVENANCE"]
    # an old file (version 0.1) and an entry with no section only warn
    old = _entry(gate=None, tool=None, section=None)
    assert _cat_codes(_catalog(tmp_path, [old], version="0.1")) == ["W_CATALOG_PROVENANCE"]
    assert _cat_codes(_catalog(tmp_path, [_entry(status="draft", gate=None, tool=None)])) == []


def test_catalog_schema_duplicates_budget_legacy(tmp_path):
    cat = _catalog(tmp_path, [_entry(), _entry(used_generations=13, gate=7)])
    assert _cat_codes(cat) == ["E_CATALOG_DUPLICATE", "E_CATALOG_SCHEMA", "W_CATALOG_BUDGET"]
    cat = _catalog(tmp_path, [_entry(pixellab_ids=None, pixellab_jobs=["j1"])])
    assert _cat_codes(cat) == ["W_CATALOG_LEGACY"]


def test_catalog_spend(tmp_path):
    items = [_entry(), _entry(id="vil.prop.cart", used_generations=10, est_generations=8),
             _entry(id="vil.prop.lamp", section=None, used_generations=3),
             _entry(id="vil.prop.later", status="planned", used_generations=None, est_generations=5)]
    log = [{"section": "vil.section.main_street", "gate": 2, "generations": 7, "note": "cobble sample"}]
    rows = catalog.spend(_catalog(tmp_path, items, spend=log))
    ms = rows["vil.section.main_street"]
    assert (ms["items"], ms["used"], ms["log"], ms["total"], ms["est"]) == (2, 14, 7, 21, 19)
    assert rows["main_village (no section)"]["used"] == 3


def test_catalog_tool(tmp_path):
    _catalog(tmp_path, [_entry()], spend=[{"section": "vil.section.main_street", "generations": 2}])
    (tmp_path / "README.json").write_text("{}")         # not a catalog file: skipped
    run = subprocess.run([sys.executable, str(TOOLS / "catalog_check.py"), str(tmp_path), "--spend"],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout
    assert "vil.section.main_street" in run.stdout and "1 files, 1 entries, 0 errors" in run.stdout
    _catalog(tmp_path, [_entry(gate=None)])
    run = subprocess.run([sys.executable, str(TOOLS / "catalog_check.py"), str(tmp_path)], capture_output=True, text=True)
    assert run.returncode == 1 and "E_CATALOG_PROVENANCE" in run.stdout


# ---------------------------------------------------------------- leftover pixels in a laid material
def _sidewalk(w=88, h=44):
    yy, xx = np.mgrid[0:h, 0:w]
    off = ((yy // 11) % 2) * 11
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = (241, 230, 210)
    a[(((xx + off) % 22) == 21) | ((yy % 11) == 10)] = (196, 178, 159)
    return a


def test_material_check_finds_leftovers():
    sys.path.insert(0, str(TOOLS))
    import material_check as mc
    clean = _sidewalk()
    assert not mc.debris(clean).any()
    dirty = clean.copy()
    dirty[20:22, 30:32] = (110, 95, 99)          # a grey stone speck
    dirty[5, 60] = (255, 242, 200)                # the old painting's pale fringe colour
    dirty[25:40, 70:85] = (180, 60, 40)           # a pot standing on the sidewalk: kept
    found = mc.debris(dirty)
    assert found[20, 30] and found[5, 60] and not found[30, 75]
    assert len(mc.clusters(found)) == 2


# ---------------------------------------------------------------- layered section canvases
def test_layers_compose_guard_and_ora(tmp_path):
    sys.path.insert(0, str(TOOLS))
    import layers as L
    ground = Image.new("RGBA", (40, 30), (200, 190, 180, 255))
    obj = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
    obj.paste(Image.new("RGBA", (6, 6), (180, 60, 40, 255)), (10, 10))
    for d in ("new", "old"):
        (tmp_path / d).mkdir()
        ground.save(tmp_path / d / "ground.png")
        obj.save(tmp_path / d / "objects.png")
    stack = {"size": [40, 30], "layers": [{"name": "ground", "file": "ground.png"},
                                          {"name": "objects", "file": "objects.png"}]}
    (tmp_path / "new" / "stack.json").write_text(json.dumps(stack))
    st, root = L.load_stack(tmp_path / "new" / "stack.json")
    assert L.compose(st, root).getpixel((12, 12)) == (180, 60, 40, 255)
    rows, failed = L.guard(st, root, tmp_path / "old", set())
    assert not failed and all(n == 0 for _, n, _ in rows)
    g = ground.copy(); g.putpixel((1, 1), (0, 0, 0, 255)); g.save(tmp_path / "new" / "ground.png")
    rows, failed = L.guard(st, root, tmp_path / "old", {"objects"})
    assert failed and rows[0][1] == 1                       # ground changed but only objects was allowed
    assert not L.guard(st, root, tmp_path / "old", {"ground"})[1]
    L.write_ora(st, root, tmp_path / "s.ora")
    g.putpixel((2, 2), (9, 9, 9, 255)); g.save(tmp_path / "new" / "ground.png")
    assert L.read_ora(tmp_path / "s.ora", st, root) == ["objects", "ground"]
    assert Image.open(tmp_path / "new" / "ground.png").getpixel((2, 2)) == (200, 190, 180, 255)


def test_layers_hung_objects_follow_their_holder(tmp_path):
    sys.path.insert(0, str(TOOLS))
    import layers as L
    (tmp_path / "objects").mkdir()
    ground = Image.new("RGBA", (40, 30), (200, 190, 180, 255))
    objs = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
    over = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
    lamp = Image.new("RGBA", (2, 20), (30, 30, 40, 255))
    objs.paste(lamp, (5, 5)); lamp.save(tmp_path / "objects" / "lamp.png")
    string = Image.new("RGBA", (20, 1), (200, 50, 50, 255))
    over.paste(string, (7, 8)); string.save(tmp_path / "objects" / "string.png")
    ground.save(tmp_path / "ground.png"); objs.save(tmp_path / "objects.png"); over.save(tmp_path / "overhead.png")
    index = {"objects": [{"id": "lamp", "layer": "objects", "file": "objects/lamp.png", "at": [5, 5]},
                         {"id": "string", "layer": "overhead", "file": "objects/string.png", "at": [7, 8],
                          "hangs_from": [{"id": "lamp", "at": [7, 8]}]}]}
    (tmp_path / "objects.json").write_text(json.dumps(index))
    stack = {"size": [40, 30], "objects": "objects.json",
             "layers": [{"name": n, "file": n + ".png"} for n in ("ground", "objects", "overhead")]}
    (tmp_path / "stack.json").write_text(json.dumps(stack))
    st, root = L.load_stack(tmp_path / "stack.json")
    assert L.check_objects(st, root) == []
    img, gone = L.compose_hidden(st, root, ["lamp"])
    assert gone == ["lamp", "string"] and img.getpixel((10, 8)) == (200, 190, 180, 255)
    # move the lamp 3 px in its layer and in the index, but not the string: the end floats
    moved = Image.new("RGBA", (40, 30), (0, 0, 0, 0)); moved.paste(lamp, (2, 5)); moved.save(tmp_path / "objects.png")
    index["objects"][0]["at"] = [2, 5]
    (tmp_path / "objects.json").write_text(json.dumps(index))
    probs = L.check_objects(st, root)
    assert len(probs) == 1 and "floating" in probs[0]
    # move only the layer pixels: the object index no longer matches
    index["objects"][0]["at"] = [5, 5]
    (tmp_path / "objects.json").write_text(json.dumps(index))
    assert any("moved or painted over" in p for p in L.check_objects(st, root))
