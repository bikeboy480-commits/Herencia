"""Hand placement tool (tools/placer, docs/tools/placer.md): listing, writing moves, and builders
that rebuild the shipped data byte for byte when nothing moved (so a save changes only what moved)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "placer"))

import placer  # noqa: E402


def test_every_section_lists_its_canvas_and_items():
    for name, sec in placer.sections().items():
        out = placer.list_section(name)
        assert Path(out["canvas"]).exists(), name
        assert out["items"], name
        ids = [(i["source"], i["id"]) for i in out["items"]]
        assert len(ids) == len(set(ids)), f"{name}: ids must be unique"
        for i in out["items"]:
            if "image" in i:
                assert Path(i["image"]).exists()
                assert i["offset"][1] < 0, "art stands above its base"


def test_square_prop_offset_puts_base_at_bottom_centre():
    item = next(i for i in placer.list_section("square")["items"] if i["id"] == "planter_1")
    from PIL import Image
    im = Image.open(item["image"]).getchannel("A")
    x0, y0, x1, y1 = im.getbbox()
    assert item["offset"] == [-int((x0 + x1) / 2), -y1]


def test_dump_like_keeps_each_file_style():
    multi = '{\n "at": [\n  1,\n  2\n ]\n}\n'
    assert placer.dump_like(multi, json.loads(multi)) == multi
    inline = '{\n "at": [1, 2]\n}\n'
    assert placer.dump_like(inline, json.loads(inline)) == inline


def test_apply_moves_changes_only_the_moved_at(tmp_path, monkeypatch):
    src = tmp_path / "props.json"
    src.write_text('[\n {\n  "id": "a",\n  "at": [\n   1,\n   2\n  ],\n  "owner": "x"\n },\n'
                   ' {\n  "id": "b",\n  "at": [\n   5,\n   6\n  ]\n }\n]\n', encoding="utf-8")
    cfg = tmp_path / "sections.json"
    cfg.write_text(json.dumps({"t": {"canvas": "", "sources": [{"file": str(src), "list": ""}]}}))
    monkeypatch.setattr(placer, "SECTIONS", cfg)
    monkeypatch.setattr(placer, "REPO", tmp_path)
    assert placer.apply_moves("t", {"0:a": [3.4, 2], "0:b": [5, 6]}) == ["a"]
    doc = json.loads(src.read_text(encoding="utf-8"))
    assert doc[0] == {"id": "a", "at": [3, 2], "owner": "x"} and doc[1]["at"] == [5, 6]


@pytest.mark.parametrize("name", sorted(placer.sections()))
def test_builders_rebuild_shipped_data_unchanged(name):
    watched = [ROOT / "content" / "village_greybox" / "painted" / f"{name}.json",
               ROOT / "content" / "village_greybox" / "world_plan" / "main_village.json"]
    before = {p: p.read_bytes() for p in watched if p.exists()}
    try:
        for script in placer.sections()[name]["build"]:
            subprocess.run([sys.executable, str(ROOT / script)], check=True, capture_output=True, cwd=ROOT)
        changed = [p.name for p, data in before.items() if p.read_bytes() != data]
        assert not changed, f"rebuilding {name} changed {changed}: a save would lose hand edits"
    finally:
        for p, data in before.items():
            p.write_bytes(data)


def test_apply_scene_copies_and_deletes(tmp_path, monkeypatch):
    src = tmp_path / "pieces.json"
    src.write_text(json.dumps({"pieces": [
        {"id": "lamp_1", "kind": "lamp", "image": "l.png", "at": [10, 20]},
        {"id": "lamp_2", "kind": "lamp", "image": "l.png", "at": [30, 20]},
        {"id": "a1_house", "kind": "building", "image": "h.png", "shadow": "s.png", "at": [50, 90]},
    ]}, indent=1) + "\n", encoding="utf-8")
    cfg = tmp_path / "sections.json"
    cfg.write_text(json.dumps({"t": {"canvas": "", "sources": [{"file": str(src), "list": "pieces"}]}}))
    monkeypatch.setattr(placer, "SECTIONS", cfg)
    monkeypatch.setattr(placer, "REPO", tmp_path)
    things = [
        {"key": "0:lamp_1", "name": "lamp_1", "at": [11, 20]},
        {"key": "0:lamp_1", "name": "lamp_2", "at": [70, 20]},   # Ctrl+D copy; lamp_2 is taken
        {"key": "0:a1_house", "name": "a1_house", "at": [50, 90]},
        {"key": "0:a1_house", "name": "a1_house2", "at": [150, 90]},
    ]
    moved, added, removed = placer.apply_scene("t", things)
    assert moved == ["lamp_1"] and removed == ["lamp_2"]
    doc = json.loads(src.read_text(encoding="utf-8"))["pieces"]
    ids = [p["id"] for p in doc]
    assert ids == ["lamp_1", "lamp_3", "a1_house", "a1_house2"], ids
    assert doc[1]["at"] == [70, 20] and doc[1]["image"] == "l.png"
    assert doc[3]["shadow"] == "s.png" and doc[3]["at"] == [150, 90]


def test_new_from_library_copies_an_existing_use_or_defaults(tmp_path, monkeypatch):
    lib = tmp_path / "content" / "props"
    lib.mkdir(parents=True)
    from PIL import Image
    for n in ("car_white", "bench"):
        Image.new("RGBA", (8, 6), (0, 0, 0, 0)).save(lib / f"{n}.png")
    src = tmp_path / "props.json"
    src.write_text(json.dumps([{"id": "car_1", "section": "s", "image": "props/car_white.png", "at": [1, 2],
                                "owner": "Familia", "purpose": "Parked", "anchor": "curb"}], indent=1) + "\n")
    cfg = tmp_path / "sections.json"
    cfg.write_text(json.dumps({"t": {"canvas": "", "sources": [{"file": str(src), "list": "", "image_root": "content"}],
                                     "add": {"source": 0, "defaults": {"section": "s", "owner": "Municipio",
                                                                       "purpose": "x", "anchor": "sidewalk"}}}}))
    monkeypatch.setattr(placer, "SECTIONS", cfg)
    monkeypatch.setattr(placer, "REPO", tmp_path)
    things = [{"key": "0:car_1", "name": "car_1", "at": [1, 2]},
              {"key": "new:0", "name": "car_white", "image": str(lib / "car_white.png"), "at": [40, 50]},
              {"key": "new:0", "name": "bench", "image": str(lib / "bench.png"), "at": [60, 70]}]
    moved, added, removed = placer.apply_scene("t", things)
    doc = json.loads(src.read_text(encoding="utf-8"))
    assert [d["id"] for d in doc] == ["car_1", "car_white", "bench"] and not removed
    assert doc[1]["owner"] == "Familia" and doc[1]["anchor"] == "curb" and doc[1]["at"] == [40, 50]
    assert doc[2]["owner"] == "Municipio" and doc[2]["image"] == "props/bench.png"


def test_keep_same_pixels_puts_back_old_bytes(tmp_path):
    from PIL import Image
    p = tmp_path / "a.png"
    Image.new("RGBA", (4, 4), (1, 2, 3, 255)).save(p, compress_level=1)
    old = p.read_bytes()
    Image.new("RGBA", (4, 4), (1, 2, 3, 255)).save(p, compress_level=9)
    q = tmp_path / "b.png"
    Image.new("RGBA", (4, 4), (0, 0, 0, 255)).save(q)
    q_old = q.read_bytes()
    Image.new("RGBA", (4, 4), (9, 9, 9, 255)).save(q)
    placer._keep_same_pixels({str(p): old, str(q): q_old})
    assert p.read_bytes() == old and q.read_bytes() != q_old


def test_apply_scene_writes_a_plain_move(tmp_path, monkeypatch):
    """A move with no copy or delete must reach the file (it once compared the list to itself)."""
    src = tmp_path / "pieces.json"
    src.write_text(json.dumps({"pieces": [{"id": "a", "image": "a.png", "at": [1, 2]}]}, indent=1) + "\n")
    cfg = tmp_path / "sections.json"
    cfg.write_text(json.dumps({"t": {"canvas": "", "sources": [{"file": str(src), "list": "pieces"}]}}))
    monkeypatch.setattr(placer, "SECTIONS", cfg)
    monkeypatch.setattr(placer, "REPO", tmp_path)
    assert placer.apply_scene("t", [{"key": "0:a", "name": "a", "at": [9, 2]}])[0] == ["a"]
    assert json.loads(src.read_text(encoding="utf-8"))["pieces"][0]["at"] == [9, 2]
