"""World plan and painted screen checks (docs/world-planning-workflow.md)."""
import json

import numpy as np

import pytest
from PIL import Image

PLAN = "world_plan/plan.json"
PAINTED = "painted/screens.json"
C1, C2, C3 = "#202030", "#808080", "#c0a080"   # shadow, ground, structure
ACCENT = "#c4336f"
W, H = 96, 64


def _png(ws, rel, color=C2, alpha=255, size=(W, H)):
    path = ws.root / "tst_core" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    Image.new("RGBA", size, rgb + (alpha,)).save(path)


def _plan():
    return {
        "kind": "world_plan", "schema_version": "0.1",
        "areas": [{"id": "tst.area.town", "realm": "waking", "status": "painted", "palette": "tst.palette.town"},
                  {"id": "tst.area.road", "realm": "waking", "status": "planned"}],
        "routes": [{"id": "tst.route.town_road", "from": "tst.area.town", "to": "tst.area.road", "kind": "road"}],
        "play_order": ["tst.area.town", "tst.area.road"],
        "palettes": [
            {"id": "tst.palette.town", "ramps": [{"group": "shadow", "colors": [C1]},
                                                 {"group": "ground", "colors": [C2]},
                                                 {"group": "structure", "colors": [C3]}]},
            {"id": "tst.palette.plaza", "base": "tst.palette.town",
             "ramps": [{"group": "shadow", "colors": [C1]}, {"group": "ground", "colors": [C2]},
                       {"group": "structure", "colors": [C3]}, {"group": "accent", "colors": [ACCENT]}]}],
        "sections": [
            {"id": "tst.section.plaza", "area": "tst.area.town", "status": "painted", "palette": "tst.palette.plaza",
             "links": ["tst.section.lane"], "landmarks": [{"id": "tower", "visible_from": ["tst.section.lane"]}],
             "needs": [{"ref": "tst.chr.a"}]},
            {"id": "tst.section.lane", "area": "tst.area.town", "status": "planned"}],
        "joins": [{"id": "tst.join.p1_p2", "a": "tst.screen.p1", "b": "tst.screen.p2", "edge": "east",
                   "overlap": 32, "walk": [[16, 60]]}],
    }


def _screen(sid, origin, prefix):
    return {"id": sid, "section": "tst.section.plaza", "origin": origin, "size": [W, H],
            "image": f"assets/painted/{prefix}_ground.png",
            "cutouts": [{"image": f"assets/painted/{prefix}_front.png", "base_y": 40}],
            "ground": [[[0, 16], [96, 16], [96, 60], [0, 60]]],
            "solids": [], "lights": [{"at": [10, 10], "radius": 40}], "spawns": [], "spots": [], "exits": []}


@pytest.fixture
def pws(ws):
    for p in ("p1", "p2"):
        _png(ws, f"assets/painted/{p}_ground.png")
        _png(ws, f"assets/painted/{p}_front.png", C3, 0)
    s1 = _screen("tst.screen.p1", [0, 0], "p1")
    s1["spawns"] = [{"id": "start", "at": [10, 30]}]
    s1["spots"] = [{"id": "seller", "at": [40, 30], "placement": "tst.chr.a", "solid": True}]
    s2 = _screen("tst.screen.p2", [64, 0], "p2")
    s2["exits"] = [{"id": "east", "rect": {"x": 88, "y": 20, "w": 8, "h": 30}, "to": "tst.screen.p1", "spawn": "start"}]
    ws.write(PLAN, _plan())
    ws.write(PAINTED, {"kind": "painted", "schema_version": "0.1", "screens": [s1, s2]})
    return ws


def _issues(ws, prefix=("E_PAINTED", "E_JOIN", "E_PLAN", "E_PALETTE", "W_PAINTED", "W_PLAN", "W_PALETTE")):
    return sorted({i.code for i in ws.run().issues if i.code.startswith(prefix) or i.code in ("E_SCHEMA", "E_REF_MISSING")})


def edit(ws, rel, fn):
    ws.edit(rel, fn)
    return _issues(ws)


def test_clean_plan_and_screens(pws):
    assert _issues(pws) == []


def test_section_palette_must_keep_locked_ramps(pws):
    assert "E_PALETTE_LOCKED" in edit(pws, PLAN, lambda d: d["palettes"][1]["ramps"][1].update(colors=[ACCENT]))


def test_palette_size(pws):
    many = [f"#0000{i:02x}" for i in range(100)]
    assert "E_PALETTE_SIZE" in edit(pws, PLAN, lambda d: [d["palettes"][1]["ramps"].append({"group": "accent", "colors": many[k:k + 12]})
                                                          for k in range(0, 100, 12)])


def test_area_palette_cap_is_64(pws):
    many = [f"#0000{i:02x}" for i in range(70)]
    assert "E_PALETTE_SIZE" in edit(pws, PLAN, lambda d: [d["palettes"][0]["ramps"].append({"group": "accent", "colors": many[k:k + 12]})
                                                          for k in range(0, 70, 12)])


def test_section_palette_may_add_up_to_16(pws):
    """D-066: a section palette may hold up to 80 colours (its area's 64 plus 16)."""
    def grow(d):
        have = {c for r in d["palettes"][1]["ramps"] for c in r["colors"]}
        new = [f"#00{i:02x}00" for i in range(1, 200) if f"#00{i:02x}00" not in have][:80 - len(have)]
        for k in range(0, len(new), 12):
            d["palettes"][1]["ramps"].append({"group": "accent", "colors": new[k:k + 12]})
    assert "E_PALETTE_SIZE" not in edit(pws, PLAN, grow)


def test_off_palette_painting(pws):
    _png(pws, "assets/painted/p1_ground.png", "#123456")
    assert "E_PAINTED_PALETTE" in _issues(pws)


def test_ground_painting_must_be_opaque(pws):
    _png(pws, "assets/painted/p1_ground.png", C2, 128)
    assert "E_PAINTED_ALPHA" in _issues(pws)


def test_cutout_needs_binary_alpha(pws):
    _png(pws, "assets/painted/p1_front.png", C3, 100)
    assert "E_PAINTED_ALPHA" in _issues(pws)


def test_layer_size_must_match(pws):
    _png(pws, "assets/painted/p2_front.png", C3, 0, size=(90, 64))
    assert "E_PAINTED_SIZE" in _issues(pws)


def test_spawn_off_ground(pws):
    assert "E_PAINTED_BLOCKED" in edit(pws, PAINTED, lambda d: d["screens"][0]["spawns"][0].update(at=[10, 5]))


def test_wall_cuts_off_exit(pws):
    wall = {"x": 50, "y": 0, "w": 6, "h": 64}
    codes = edit(pws, PAINTED, lambda d: d["screens"][0]["solids"].append(wall) or d["screens"][1]["solids"].append(
        {"x": 0, "y": 0, "w": 30, "h": 64}))
    assert "E_PAINTED_UNREACHABLE" in codes


def test_join_geometry(pws):
    assert "E_JOIN_GEOMETRY" in edit(pws, PAINTED, lambda d: d["screens"][1].update(origin=[70, 0]))


def test_join_walk_mismatch(pws):
    codes = edit(pws, PAINTED, lambda d: d["screens"][1].update(ground=[[[0, 30], [96, 30], [96, 60], [0, 60]]]))
    assert "E_JOIN_WALK" in codes and "E_JOIN_LEDGER" in codes


def test_unplaced_need_once_section_has_data(pws):
    def fn(d):
        d["sections"][0]["status"] = "data"
    assert "E_PLAN_UNPLACED" not in edit(pws, PLAN, fn)
    assert "E_PLAN_UNPLACED" in edit(pws, PAINTED, lambda d: d["screens"][0]["spots"][0].pop("placement"))


def test_spot_for_unplanned_need(pws):
    assert "W_PAINTED_UNPLANNED" in edit(pws, PLAN, lambda d: d["sections"][0].update(needs=[]))


def test_too_many_lights(pws):
    assert "W_PAINTED_LIGHTS" in edit(pws, PAINTED, lambda d: d["screens"][0].update(
        lights=[{"at": [5 * i, 5], "radius": 20} for i in range(9)]))


def test_unreachable_area_and_isolated_section(pws):
    def fn(d):
        d["routes"] = []
        d["sections"][0]["links"] = []
    codes = edit(pws, PLAN, fn)
    assert "W_PLAN_AREA_UNREACHABLE" in codes and "W_PLAN_SECTION_ISOLATED" in codes


def test_exit_spawn_must_exist(pws):
    codes = [i.code for i in pws.run().issues]
    assert "E_LOCAL_MISSING" not in codes
    pws.edit(PAINTED, lambda d: d["screens"][1]["exits"][0].update(spawn="nowhere"))
    assert "E_LOCAL_MISSING" in [i.code for i in pws.run().issues]


def test_painted_section_without_screens(pws):
    assert "W_PLAN_NO_SCREENS" in edit(pws, PLAN, lambda d: d["sections"][1].update(status="painted"))


def test_reports_carry_no_colors(pws):
    _png(pws, "assets/painted/p1_ground.png", "#123456")
    for i in pws.run().issues:
        assert "123456" not in json.dumps(i.args) and "123456" not in i.template


def test_screen_section_must_exist_when_a_plan_is_loaded(pws):
    assert "E_REF_MISSING" in edit(pws, PAINTED, lambda d: d["screens"][0].update(section="tst.section.nowhere"))


def test_builds_without_plans_skip_section_links(pws):
    (pws.root / "tst_core" / PLAN).unlink()
    codes = [i.code for i in pws.run().issues]
    assert "E_REF_MISSING" not in codes and "W_PAINTED_NO_PALETTE" not in codes


def test_painted_screen_must_match_its_planned_slot(pws):
    def fn(d):
        d["sections"][0]["screens"] = [{"id": "tst.screen.p1", "origin": [0, 0], "size": [W, H]},
                                       {"id": "tst.screen.p2", "origin": [64, 0], "size": [W, H]}]
    assert "E_PLAN_SCREEN" not in edit(pws, PLAN, fn)
    assert "E_PLAN_SCREEN" in edit(pws, PAINTED, lambda d: d["screens"][1].update(origin=[64, 4]))


def test_joins_may_name_planned_slots_before_painting(pws):
    def fn(d):
        d["sections"][0]["screens"] = [{"id": "tst.screen.p3", "origin": [128, 0], "size": [W, H]}]
        d["joins"].append({"id": "tst.join.p2_p3", "a": "tst.screen.p2", "b": "tst.screen.p3", "edge": "east",
                           "overlap": 32})
    assert edit(pws, PLAN, fn) == []
    assert "E_JOIN_GEOMETRY" in edit(pws, PLAN, lambda d: d["sections"][0]["screens"][0].update(origin=[130, 0]))
    assert "E_REF_MISSING" in edit(pws, PLAN, lambda d: d["joins"][1].update(b="tst.screen.p9"))


def test_sandbox_and_canonical_plans_are_separate_worlds(pws):
    pws.add("tst_core", as_name="tst_canon")
    root = pws.root / "tst_canon"
    m = json.loads((root / "manifest.json").read_text())
    m.update(id="tst_canon", namespace="tcn", classification="canonical")
    (root / "manifest.json").write_text(json.dumps(m))
    import shutil
    for d in root.iterdir():
        if d.is_dir():
            shutil.rmtree(d)
    (root / "world_plan").mkdir()
    (root / "world_plan" / "plan.json").write_text(json.dumps({
        "kind": "world_plan", "schema_version": "0.1",
        "areas": [{"id": "tcn.area.village", "realm": "waking", "status": "planned"}],
        "play_order": ["tcn.area.village"]}))
    codes = [i.code for i in pws.run().issues]
    assert "W_PLAN_AREA_UNREACHABLE" not in codes and "W_PLAN_ORDER" not in codes


# ---------------------------------------------------------------- seams and props (docs/ART_STANDARDS.md)
SEAM = ("E_SEAM", "W_SEAM", "E_PROP", "W_PROP", "E_LOCAL")


def _paint(ws, rel, fn):
    path = ws.root / "tst_core" / rel
    img = Image.open(path).convert("RGBA")
    fn(img)
    img.save(path)


def test_seam_pixels_must_match(pws):
    assert not [c for c in _issues(pws, SEAM)]
    _paint(pws, "assets/painted/p2_ground.png", lambda im: im.putpixel((5, 40), (0xc0, 0xa0, 0x80, 255)))
    assert _issues(pws, SEAM) == ["E_SEAM_PIXELS"]


def test_seam_ignores_pixels_outside_overlap(pws):
    _paint(pws, "assets/painted/p2_ground.png", lambda im: im.putpixel((40, 40), (0xc0, 0xa0, 0x80, 255)))
    assert _issues(pws, SEAM) == []


def test_seam_cutouts_are_free_but_overhead_is_checked(pws):
    def fn(d):
        d["screens"][0]["overhead"] = "assets/painted/p1_front.png"
        d["screens"][1]["overhead"] = "assets/painted/p2_front.png"
    pws.edit(PAINTED, fn)
    assert _issues(pws, SEAM) == []
    _paint(pws, "assets/painted/p1_front.png", lambda im: im.putpixel((80, 5), (0xc0, 0xa0, 0x80, 255)))
    assert _issues(pws, SEAM) == ["W_SEAM_PIXELS"]


def _prop_png(ws, rel="assets/painted/props/bench.png", size=(62, 41), art=(58, 37), color=C3, outline=True):
    path = ws.root / "tst_core" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    x0, y0 = (size[0] - art[0]) // 2, (size[1] - art[1]) // 2
    img.paste(Image.new("RGBA", art, rgb + (255,)), (x0, y0))
    if outline:   # D-063: dark on the shadow side (right, base), own colour on the lit side, like the square
        ink = tuple(int(C1[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
        img.paste(Image.new("RGBA", (2, art[1]), ink), (x0 + art[0] - 2, y0))      # 2 px, like the square
        img.paste(Image.new("RGBA", (art[0], 2), ink), (x0, y0 + art[1] - 2))
    img.save(path)


def _with_prop(ws, **over):
    prop = {"id": "bench_1", "section": "tst.section.plaza", "image": "assets/painted/props/bench.png", "kind": "bench",
            "at": [80, 50], "owner": "municipio", "purpose": "public seating", "anchor": "sidewalk"}
    prop.update(over)
    prop = {k: val for k, val in prop.items() if val is not None}
    ws.edit(PAINTED, lambda d: d.setdefault("props", []).append(prop))
    return _issues(ws, SEAM + ("E_SCHEMA",))


def test_prop_clean(pws):
    _prop_png(pws)
    assert _with_prop(pws) == []


def test_prop_needs_owner_purpose_anchor(pws):
    _prop_png(pws)
    assert _with_prop(pws, owner="none") == ["E_PROP_LEDGER"]


def test_prop_ledger_fields_required(pws):
    _prop_png(pws)
    prop = {"id": "b", "section": "tst.section.plaza", "image": "assets/painted/props/bench.png", "at": [80, 50]}
    pws.edit(PAINTED, lambda d: d.update(props=[prop]))
    assert "E_SCHEMA" in _issues(pws, ("E_SCHEMA",))


def test_prop_clipped_by_canvas(pws):
    _prop_png(pws, size=(58, 41))
    assert "E_PROP_CLIPPED" in _with_prop(pws)


def test_prop_off_size_table(pws):
    _prop_png(pws, art=(40, 37), size=(44, 41))
    assert _with_prop(pws) == ["E_PROP_SCALE"]


def test_prop_unknown_kind(pws):
    _prop_png(pws)
    assert _with_prop(pws, kind="spaceship") == ["W_PROP_KIND"]


def test_prop_outside_section(pws):
    _prop_png(pws)
    assert "E_PROP_BOUNDS" in _with_prop(pws, at=[150, 50])


def test_prop_off_palette(pws):
    _prop_png(pws, color="#3a7a9c")
    assert _with_prop(pws) == ["E_PROP_PALETTE"]


def test_prop_floating(pws):
    _prop_png(pws, art=(20, 10), size=(24, 14))
    low = [[[0, 40], [96, 40], [96, 60], [0, 60]]]
    pws.edit(PAINTED, lambda d: [s.update(ground=low) for s in d["screens"]])
    assert _with_prop(pws, kind=None, at=[80, 45]) == []          # base on the walk outline
    assert _with_prop(pws, id="hung", kind=None, at=[80, 30]) == []  # 10 px above it: against its anchor
    pws.edit(PAINTED, lambda d: d["props"][1].update(at=[80, 20]))
    assert _issues(pws, SEAM) == ["E_PROP_FLOATING"]              # 20 px out over nothing


def test_garden_prop_may_stand_off_the_walk_outline(pws):
    _prop_png(pws, art=(20, 10), size=(24, 14))
    low = [[[0, 40], [96, 40], [96, 60], [0, 60]]]
    pws.edit(PAINTED, lambda d: [s.update(ground=low) for s in d["screens"]])
    assert "E_PROP_FLOATING" in _with_prop(pws, kind=None, at=[80, 20])   # 20 px from the walk outline
    pws.edit(PAINTED, lambda d: d["props"].clear())
    assert _with_prop(pws, kind=None, anchor="bed", at=[80, 20]) == []


def test_roof_prop_must_be_off_ground(pws):
    _prop_png(pws, art=(14, 14), size=(18, 18))
    assert _with_prop(pws, kind="papel_picado", anchor="roof", at=[80, 15]) == []
    assert "E_PROP_FLOATING" in _with_prop(pws, id="y", kind="papel_picado", anchor="roof", at=[80, 40])


def test_prop_duplicate_id(pws):
    _prop_png(pws)
    _with_prop(pws)
    assert "E_LOCAL_DUPLICATE" in _with_prop(pws)


# ---------------------------------------------------------------- building ledger (docs/ART_STANDARDS.md section 4)
BLD = ("E_BUILDING", "W_BUILDING", "E_SCHEMA")
WALL = (10, 0, 70, 40)          # a one-storey face would be 80 tall; tests use a 40 px screen, see storeys below


def _facade(ws, rel="assets/painted/p1_ground.png", doors=((40, 10, 15, 28),), windows=((16, 6, 15, 15),), noisy=True):
    """Paint a wall face with framed dark openings on the screen's ground painting."""
    path = ws.root / "tst_core" / rel
    img = Image.open(path).convert("RGBA")
    px = img.load()
    rng = np.random.default_rng(0)
    x, y, w, h = WALL
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px[xx, yy] = (0xc0, 0xa0, 0x80, 255) if not noisy or rng.random() < 0.6 else (0xb8, 0x98, 0x78, 255)
    for rx, ry, rw, rh in doors + windows:
        for yy in range(ry, ry + rh):
            for xx in range(rx, rx + rw):
                frame = xx in (rx, rx + rw - 1) or yy == ry
                px[xx, yy] = (0xf0, 0xf0, 0xf0, 255) if frame else (0x20, 0x20, 0x30, 255)
    img.save(path)


def _ledger(ws, **over):
    b = {"id": "casa", "wall": dict(zip("xywh", WALL)), "storeys": 1,
         "doors": [{"x": 40, "y": 10, "w": 15, "h": 28}], "windows": [{"x": 16, "y": 6, "w": 15, "h": 15}]}
    b.update(over)
    ws.edit(PAINTED, lambda d: d["screens"][0].update(buildings=[b]))
    return _issues(ws, BLD)


def _half_table(monkeypatch):
    """Half-size table so the 96x64 test screens can hold a storey."""
    from herencia_validator import painted as mod
    monkeypatch.setattr(mod.PaintedChecker, "size_table", lambda self: {
        "tolerance": 0.10,
        "kinds": {"storey": {"h": 40, "tolerance": 0.15}, "door_single": {"w": 15, "h": 28},
                  "door_double": {"w": 26, "h": 28}, "window": {"w": 15, "h": 15, "tolerance": 0.15}}})


def test_building_ledger_clean(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws)
    assert _ledger(pws) == []


def test_building_off_scale(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws, doors=((40, 18, 15, 20),))
    assert _ledger(pws, doors=[{"x": 40, "y": 18, "w": 15, "h": 20}]) == ["E_BUILDING_SCALE"]


def test_building_storeys(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws)
    assert _ledger(pws, storeys=2) == ["E_BUILDING_SCALE"]


def test_building_rect_not_in_painting(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws, windows=())
    codes = _ledger(pws, windows=[{"x": 16, "y": 6, "w": 15, "h": 15}])
    assert codes == ["E_BUILDING_EDGE"]


def test_building_bounds(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws)
    assert _ledger(pws, doors=[{"x": 70, "y": 10, "w": 15, "h": 28}]) == ["E_BUILDING_BOUNDS"]


def test_building_flat_wall_warns(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws)
    flat_face = {"id": "flat", "wall": {"x": 0, "y": 44, "w": 96, "h": 20}}
    detailed = {"id": "busy", "wall": {"x": 10, "y": 0, "w": 30, "h": 40}}

    def fn(d):
        d["screens"][0]["buildings"] = [{"id": "casa", "wall": dict(zip("xywh", WALL)), "doors": [], "windows": []},
                                        detailed, {**flat_face, "storeys": 1}]
        d["screens"][0]["buildings"][2]["wall"]["h"] = 40
        d["screens"][0]["buildings"][2]["wall"]["y"] = 24
    pws.edit(PAINTED, fn)
    assert _issues(pws, BLD) == ["W_BUILDING_DETAIL"]


def test_missing_ledger_warns_once_section_has_data(pws):
    assert "W_BUILDING_LEDGER" not in _issues(pws, BLD)
    pws.edit(PLAN, lambda d: d["sections"][0].update(status="data"))
    assert "W_BUILDING_LEDGER" in _issues(pws, BLD)


def test_find_openings_on_facade(pws):
    from herencia_validator import buildings as bld
    _facade(pws, noisy=False)
    rgb = np.asarray(Image.open(pws.root / "tst_core" / "assets/painted/p1_ground.png").convert("RGBA"))[..., :3]
    found = bld.find_openings(rgb, WALL)
    assert (16, 6, 15, 15) in found and (40, 10, 15, 28) in found


def _roof(ws, period=12, rect=(10, 0, 70, 12)):
    """Paint vertical tile stripes above the wall face, so the roof repeats every `period` px."""
    path = ws.root / "tst_core" / "assets/painted/p1_ground.png"
    img = Image.open(path).convert("RGBA")
    px = img.load()
    x, y, w, h = rect
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px[xx, yy] = (0xc0, 0x50, 0x30, 255) if (xx // (period // 2)) % 2 else (0x80, 0x30, 0x20, 255)
    img.save(path)


def test_roof_on_its_wall(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws, doors=(), windows=())
    pws.edit(PAINTED, lambda d: d["screens"][0].update(size=[96, 64]))
    wall = {"x": 10, "y": 20, "w": 70, "h": 40}
    _roof(pws, rect=(10, 8, 70, 12))
    pws.edit(PAINTED, lambda d: d["screens"][0].update(
        buildings=[{"id": "casa", "wall": wall, "roof": {"x": 10, "y": 8, "w": 70, "h": 12}, "doors": [], "windows": []}]))
    assert _issues(pws, BLD) == []
    pws.edit(PAINTED, lambda d: d["screens"][0]["buildings"][0].update(roof={"x": 10, "y": 0, "w": 70, "h": 12}))
    assert "E_BUILDING_ROOF" in _issues(pws, BLD)          # a gap between roof and wall
    pws.edit(PAINTED, lambda d: d["screens"][0]["buildings"][0].update(roof={"x": 0, "y": 8, "w": 96, "h": 12}))
    assert "E_BUILDING_ROOF" in _issues(pws, BLD)          # roof runs past the building


def test_roof_tile_scale(pws, monkeypatch):
    _half_table(monkeypatch)
    _facade(pws, doors=(), windows=())
    wall = {"x": 10, "y": 20, "w": 70, "h": 40}
    _roof(pws, period=6, rect=(10, 8, 70, 12))
    pws.edit(PAINTED, lambda d: d["screens"][0].update(
        buildings=[{"id": "casa", "wall": wall, "roof": {"x": 10, "y": 8, "w": 70, "h": 12}, "doors": [], "windows": []}]))
    assert _issues(pws, BLD) == ["W_BUILDING_ROOF"]
    pws.edit(PAINTED, lambda d: d["screens"][0]["buildings"][0].update(roof_kind="flat"))
    assert _issues(pws, BLD) == []


# ---------------------------------------------------------------- doors and exits between sections (D-062)
DOOR = ("E_DOOR", "E_EXIT", "E_SIGN", "E_LOCAL_MISSING", "E_SCHEMA", "E_PAINTED_BOUNDS")


def _room(ws, back=True, one_way=False):
    """A second section (a room) with the plaza's p1 screen as its way in."""
    _png(ws, "assets/painted/room_ground.png", C2, size=(48, 40))
    room = {"id": "tst.screen.room", "section": "tst.section.lane", "origin": [0, 0], "size": [48, 40],
            "image": "assets/painted/room_ground.png", "ground": [[[0, 0], [47, 0], [47, 39], [0, 39]]],
            "spawns": [{"id": "in", "at": [24, 20], "facing": "up"}],
            "exits": [{"id": "out", "rect": {"x": 16, "y": 32, "w": 16, "h": 8}, "to": "tst.screen.p1",
                       "spawn": "start"}] if back else []}

    def fn(d):
        d["screens"].append(room)
        d["screens"][0]["exits"] = [{"id": "door", "rect": {"x": 40, "y": 16, "w": 15, "h": 6},
                                     "to": "tst.screen.room", "spawn": "in", **({"one_way": True} if one_way else {})}]
    ws.edit(PAINTED, fn)
    ws.edit(PLAN, lambda d: d["sections"][1].update(status="painted"))


def _door(ws, door, signs=None):
    def fn(d):
        s = d["screens"][0]
        s["buildings"] = [{"id": "casa", "wall": {"x": 10, "y": 0, "w": 70, "h": 40}, "doors": [door]}]
        if signs is not None:
            s["signs"] = signs
    ws.edit(PAINTED, fn)
    return _issues(ws, DOOR)


@pytest.fixture
def dws(pws, monkeypatch):
    from herencia_validator import buildings as bld
    monkeypatch.setattr(bld, "check_building", lambda rgb, b, table: iter(()))   # doors only: no scale checks
    _room(pws)
    return pws


OPEN = {"rect": {"x": 40, "y": 0, "w": 15, "h": 16}, "state": "open", "interior": "store", "exit": "door"}


def test_room_with_a_way_back_is_clean(dws):
    assert _issues(dws, DOOR) == []


def test_exit_needs_a_way_back(pws):
    _room(pws, back=False)
    assert "E_EXIT_RETURN" in _issues(pws, DOOR)


def test_one_way_exit_needs_no_way_back(pws):
    _room(pws, back=False, one_way=True)
    assert _issues(pws, DOOR) == []


def test_exit_rect_outside_screen(dws):
    dws.edit(PAINTED, lambda d: d["screens"][0]["exits"][0]["rect"].update(x=90))
    assert "E_PAINTED_BOUNDS" in _issues(dws, DOOR)


def test_open_door_with_its_exit(dws):
    assert _door(dws, OPEN) == []


def test_plain_rect_door_is_shut(dws):
    assert _door(dws, OPEN["rect"]) == []


def test_open_door_needs_interior_and_exit(dws):
    assert _door(dws, {"rect": OPEN["rect"], "state": "open"}) == ["E_DOOR_STATE"]


def test_open_door_exit_must_exist(dws):
    assert _door(dws, {**OPEN, "exit": "nowhere"}) == ["E_LOCAL_MISSING"]


def test_open_door_exit_at_its_foot(dws):
    dws.edit(PAINTED, lambda d: d["screens"][0]["exits"][0]["rect"].update(x=80, y=50, w=8, h=8))
    assert "E_DOOR_EXIT" in _door(dws, OPEN)


def test_shut_door_cannot_name_an_exit(dws):
    assert _door(dws, {**OPEN, "state": "shut"}) == ["E_DOOR_STATE"]


def test_unknown_door_state_is_schema_error(dws):
    assert "E_SCHEMA" in _door(dws, {**OPEN, "state": "ajar"})


SIGN = {"id": "cerrado", "rect": {"x": 41, "y": 4, "w": 13, "h": 8}, "text": "tst.str.sign", "ink": C1,
        "board": {"fill": C3, "edge": C1}, "read_at": [47, 20]}
CLOSED = {"rect": {"x": 40, "y": 0, "w": 15, "h": 16}, "state": "closed_sign", "interior": "fonda", "sign": "cerrado"}


def _strings(ws):
    for loc, txt in (("es-MX", "A"), ("en", "A")):
        ws.write(f"strings/{loc}.json", {"kind": "strings", "schema_version": "0.1", "locale": loc,
                                          "strings": {"tst.str.sign": txt}})


def test_closed_door_with_its_sign(dws):
    _strings(dws)
    assert _door(dws, CLOSED, [SIGN]) == []


def test_closed_door_needs_a_sign(dws):
    _strings(dws)
    assert _door(dws, {k: v for k, v in CLOSED.items() if k != "sign"}, [SIGN]) == ["E_DOOR_STATE"]


def test_closed_door_sign_must_be_on_the_door_and_readable(dws):
    _strings(dws)
    far = {**SIGN, "rect": {"x": 70, "y": 30, "w": 10, "h": 8}}
    far.pop("read_at")
    assert _door(dws, CLOSED, [far]) == ["E_DOOR_SIGN"]


def test_board_colours_in_palette_and_not_with_surface(dws):
    _strings(dws)
    bad = {**SIGN, "board": {"fill": "#123456", "edge": C1}, "surface": [C2]}
    assert _door(dws, CLOSED, [bad]) == ["E_SIGN_BOARD"]


# ---------------------------------------------------------------- store hours on exits (D-070)
def _hours(ws, hours=None, closed_sign="cerrado", signs=None):
    def fn(d):
        s = d["screens"][0]
        e = s["exits"][0]
        if hours is not None:
            e["hours"] = hours
        if closed_sign is not None:
            e["closed_sign"] = closed_sign
        if signs is not None:
            s["signs"] = signs
    ws.edit(PAINTED, fn)
    return _issues(ws, DOOR)


def test_exit_hours_with_closed_sign(dws):
    _strings(dws)
    assert _hours(dws, {"open": 7, "close": 21}, signs=[SIGN]) == []


def test_exit_hours_past_midnight(dws):
    _strings(dws)
    assert _hours(dws, {"open": 18, "close": 2}, signs=[SIGN]) == []


def test_exit_hours_need_a_closed_sign(dws):
    assert _hours(dws, {"open": 7, "close": 21}, closed_sign=None) == ["E_EXIT_HOURS"]


def test_exit_hours_sign_must_exist_and_be_readable(dws):
    _strings(dws)
    unread = {k: v for k, v in SIGN.items() if k != "read_at"}
    assert _hours(dws, {"open": 7, "close": 21}, signs=[unread]) == ["E_EXIT_HOURS"]
    assert _hours(dws, {"open": 7, "close": 21}, closed_sign="otro", signs=[SIGN]) == ["E_EXIT_HOURS"]


def test_exit_hours_open_equals_close(dws):
    _strings(dws)
    assert _hours(dws, {"open": 9, "close": 9}, signs=[SIGN]) == ["E_EXIT_HOURS"]


def test_closed_sign_without_hours(dws):
    _strings(dws)
    assert _hours(dws, None, signs=[SIGN]) == ["E_EXIT_HOURS"]


def test_exit_hours_out_of_range_is_schema_error(dws):
    _strings(dws)
    assert "E_SCHEMA" in _hours(dws, {"open": 7, "close": 25}, signs=[SIGN])


def test_daylight_layer_is_checked_like_the_painting(pws):
    """D-077: the sunlight layer must be the screen's size and in its palette."""
    rel = "assets/painted/p1_sun.png"
    _png(pws, rel)
    pws.edit(PAINTED, lambda d: d["screens"][0].update(daylight=rel))
    assert not [c for c in pws.codes() if c.startswith(("E_SCHEMA", "E_PAINTED"))]
    _png(pws, rel, size=(W - 2, H))
    assert "E_PAINTED_SIZE" in pws.codes()


# ------------------------------------------------------------------ night light (docs/night-light-standard.md)
GLOW = "assets/painted/p1_glow.png"


def _glow(ws, paint):
    """Codes for screen p1 with a night glow layer: one clean lit window and its halo, then `paint(alpha)`."""
    yy, xx = np.mgrid[0:H, 0:W]
    away = np.hypot(np.maximum(np.maximum(20 - xx, xx - 31), 0), np.maximum(np.maximum(20 - yy, yy - 35), 0))
    alpha = np.clip(96 - 8 * away, 0, 255).astype(np.uint8)
    alpha[20:36, 20:32] = 255
    paint(alpha)
    rgba = np.dstack([np.full((H, W, 3), (255, 210, 136), np.uint8), alpha])
    path = ws.root / "tst_core" / GLOW
    Image.fromarray(rgba, "RGBA").save(path)
    ws.edit(PAINTED, lambda d: d["screens"][0].update(night_glow=GLOW))
    return _issues(ws, "E_GLOW")


def test_clean_night_glow(pws):
    assert _glow(pws, lambda a: None) == []


def test_night_glow_candle_flame_is_not_stray(pws):
    def flame(a):
        a[50:53, 70] = 255
    assert _glow(pws, flame) == []


def test_night_glow_half_lit_window(pws):
    def half(a):
        a[24:30, 22:28] = 180
    assert "E_GLOW_HALF" in _glow(pws, half)


def test_night_glow_stray_pixel(pws):
    def stray(a):
        a[50, 70] = 255
    assert _glow(pws, stray) == ["E_GLOW_STRAY"]


def test_night_glow_ragged_window(pws):
    def fringe(a):   # single pixels sticking out all round, as a mask cut by brightness has
        a[20:36, 20:32] = 60
        a[20:36, 26:28] = 255
        a[20:36:2, 24:30] = 255
    assert "E_GLOW_RAGGED" in _glow(pws, fringe)


def test_night_glow_patchy_halo(pws):
    def hole(a):
        a[22:30, 33:36] = 0
    assert _glow(pws, hole) == ["E_GLOW_PATCHY"]
