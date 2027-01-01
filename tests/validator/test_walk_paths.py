"""Walk path checks (docs/painted/walk-paths.md) on small made-up sections."""
import json

import pytest
from PIL import Image, ImageDraw

from herencia_validator import walk
from test_painted import PAINTED, pws  # noqa: F401  (pws is a fixture)

W, H = 200, 160
STONE, ROOF, WATER = (150, 140, 130, 255), (190, 80, 50, 255), (40, 90, 150, 255)


def rect(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def section(ground, paint=(), pieces=(), props=(), size=(W, H), **keys):
    """`paint` colours boxes of the ground, `pieces` are (box, base_y, extra) cutouts, `props` are (box size, at)."""
    pics = {"g": Image.new("RGBA", size, STONE)}
    for box, col in paint:
        ImageDraw.Draw(pics["g"]).rectangle(box, fill=col)
    cutouts = []
    for i, (box, base, extra) in enumerate(pieces):
        pics[f"c{i}"] = Image.new("RGBA", size, (0, 0, 0, 0))
        ImageDraw.Draw(pics[f"c{i}"]).rectangle(box, fill=ROOF)
        cutouts.append({"image": f"c{i}", "base_y": base, **extra})
    placed = []
    for i, (dim, at) in enumerate(props):
        pics[f"p{i}"] = Image.new("RGBA", dim, ROOF)
        placed.append({"id": f"p{i}", "image": f"p{i}", "at": at})
    s = {"origin": [0, 0], "size": list(size), "image": "g", "ground": ground, "cutouts": cutouts,
         "spawns": [{"id": "start", "at": [20, 20]}], **keys}
    return walk.Section([s], placed, pics.get)


def checks(area):
    return sorted({f.check for f in area.findings()})


def test_plain_ground_is_clean():
    assert checks(section([rect(0, 0, 199, 159)])) == []


def test_island():
    a = section([rect(0, 0, 90, 159), rect(110, 0, 199, 159)])
    assert checks(a) == ["island"]


def test_one_pixel_gap_is_stepped_over_as_in_the_game():
    a = section([rect(0, 0, 90, 159), rect(92, 0, 199, 159)])
    assert a.reached[80, 150] and "island" not in checks(a)


def test_pinch_only_when_narrow():
    halves = [rect(0, 0, 90, 159), rect(110, 0, 199, 159)]
    assert checks(section(halves + [rect(88, 60, 112, 65)])) == ["pinch"]
    assert checks(section(halves + [rect(88, 60, 112, 75)])) == []


def test_exit_reach():
    exits = [{"id": "out", "rect": {"x": 100, "y": 150, "w": 60, "h": 10}}]
    assert checks(section([rect(0, 0, 199, 159)], exits=exits)) == []
    assert checks(section([rect(0, 0, 105, 159)], exits=exits)) == ["exit"]


def test_stairs_need_both_ends():
    flight = [{"id": "steps", "area": rect(60, 60, 100, 100)}]
    assert checks(section([rect(0, 0, 199, 50), rect(60, 50, 100, 150)], stairs=flight)) == []
    assert checks(section([rect(0, 0, 199, 50), rect(60, 50, 100, 100)], stairs=flight)) == ["stairs"]
    side = [{**flight[0], "rises": "left"}]
    assert checks(section([rect(0, 0, 40, 159), rect(40, 60, 160, 100)], stairs=side)) == []


def test_solid_needs_something_in_it():
    solid = [{"x": 80, "y": 80, "w": 30, "h": 12}]
    assert checks(section([rect(0, 0, 199, 159)], solids=solid)) == ["solid_empty"]
    assert checks(section([rect(0, 0, 199, 159)], solids=solid, props=[((30, 40), [95, 92])])) == []
    assert checks(section([rect(0, 0, 199, 159)], solids=solid, tags=["interior"])) == []


def test_walking_through_a_prop():
    assert checks(section([rect(0, 0, 199, 159)], props=[((40, 40), [100, 100])])) == ["through"]


def test_house_a_lane_passes_behind_is_fine():
    box = ((60, 40, 140, 100), 100, {"fade_behind": True})
    assert checks(section([rect(0, 0, 199, 159)], pieces=[box])) == []
    assert checks(section([rect(0, 0, 199, 159)], pieces=[(box[0], box[1], {})])) == ["through"]


def test_roof_and_water_colours():
    ground = [rect(0, 0, 199, 159)]
    assert checks(section(ground, paint=[((80, 60, 140, 110), ROOF)])) == ["roof"]
    assert checks(section(ground, paint=[((80, 60, 140, 110), WATER)])) == ["water"]
    assert checks(section(ground, paint=[((80, 60, 140, 110), ROOF)], tags=["interior"])) == []


def test_touching_solids_hold_as_one():
    # a counter drawn in steps (the grocery): nobody slips along the line where two solids touch
    solids = [{"x": 90, "y": 0, "w": 30, "h": 80}, {"x": 95, "y": 80, "w": 30, "h": 80}]
    got = checks(section([rect(0, 0, 199, 159)], solids=solids))
    assert "island" in got and "solid_push" not in got


def test_out_of_sight_is_not_a_warning():
    a = section([rect(0, 0, 199, 100)], pieces=[((40, 20, 180, 140), 140, {})])
    assert checks(a) == []
    assert [f.check for f in a.findings(walk.LOOK_CHECKS)] == ["hidden"]


def test_missing_pictures_leave_the_outline_checks():
    s = {"origin": [0, 0], "size": [W, H], "image": "g", "ground": [rect(0, 0, 90, 159), rect(110, 0, 199, 159)],
         "solids": [{"x": 40, "y": 80, "w": 20, "h": 12}], "spawns": [{"id": "a", "at": [20, 20]}]}
    a = walk.Section([s], [], lambda rel: None)
    assert not a.complete and checks(a) == ["island"]


def test_accepted_and_stale():
    f = walk.Finding("island", (100, 100, 120, 120), 400)
    near, far = ({"check": "island", "at": [118, 100], "why": ""}, {"check": "island", "at": [10, 10], "why": ""})
    assert walk.split_accepted([f], [near, far]) == ([], [far])
    assert walk.split_accepted([f], [{**near, "check": "pinch"}])[0] == [f]


def test_validator_reports_and_accepts(pws, tmp_path, monkeypatch):  # noqa: F811
    from herencia_validator import painted

    def edit(d):
        d["screens"][0]["ground"].append([[2, 50], [22, 50], [22, 60], [2, 60]])
        d["screens"][0]["ground"][0] = [[0, 0], [63, 0], [63, 40], [0, 40]]
    pws.edit(PAINTED, edit)
    found = [i for i in pws.run().issues if i.code == "W_WALK_ISLAND"]
    assert len(found) == 1
    doc = tmp_path / "accepted.json"
    section_id = json.loads((pws.root / "tst_core" / PAINTED).read_text())["screens"][0]["section"]
    doc.write_text(json.dumps({"sections": {section_id: [{"check": "island", "at": [12, 55], "why": "test"}]}}))
    monkeypatch.setattr(painted, "WALK_ACCEPTED", doc)
    assert not [i for i in pws.run().issues if i.code.startswith("W_WALK_ISLAND")]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
