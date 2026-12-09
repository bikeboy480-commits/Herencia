"""Maps (T-11d): schema and semantic checks on the fixture pack's maps."""
MAP = "maps/maps.json"


def m0(d):
    return d["maps"][0]


def test_fixture_maps_are_clean(ws):
    issues = [i for i in ws.run().issues if "map" in i.file or i.code.startswith("E_MAP")]
    assert issues == []


def test_ragged_terrain(ws):
    ws.edit(MAP, lambda d: m0(d)["terrain"].__setitem__(2, "#.,,.#"))
    assert "E_MAP_SHAPE" in ws.codes()


def test_unknown_terrain_char(ws):
    ws.edit(MAP, lambda d: m0(d)["terrain"].__setitem__(2, "#.,X,.#"))
    assert "E_SCHEMA" in ws.codes()


def test_placement_out_of_bounds(ws):
    ws.edit(MAP, lambda d: m0(d)["placements"][0].update(cell=[20, 2]))
    assert "E_MAP_BOUNDS" in ws.codes()


def test_placement_on_solid_cell(ws):
    ws.edit(MAP, lambda d: m0(d)["placements"][0].update(cell=[3, 1]))
    assert "E_MAP_BLOCKED" in ws.codes()


def test_spawn_on_bush(ws):
    ws.edit(MAP, lambda d: m0(d)["spawns"][0].update(cell=[3, 3]))
    assert "E_MAP_BLOCKED" in ws.codes()


def test_two_unconditional_placements_on_one_cell(ws):
    def fn(d):
        m0(d)["placements"][1].pop("conditions")
        m0(d)["placements"][1]["cell"] = [5, 1]
    ws.edit(MAP, fn)
    assert "E_MAP_OVERLAP" in ws.codes()


def test_conditional_placements_may_share_a_cell(ws):
    ws.edit(MAP, lambda d: m0(d)["placements"][1].update(cell=[5, 1]))
    assert "E_MAP_OVERLAP" not in ws.codes()


def test_dialogue_and_encounter_together(ws):
    ws.edit(MAP, lambda d: m0(d)["placements"][0].update(encounter="tst.enc.a"))
    assert "E_SCHEMA" in ws.codes()


def test_missing_references(ws):
    def fn(d):
        m0(d)["placements"][0]["character"] = "tst.chr.nobody"
        m0(d)["placements"][0]["dialogue"] = "tst.enc.a"
        m0(d)["tileset"] = "tst.ts.none"
    ws.edit(MAP, fn)
    codes = ws.codes()
    assert "E_REF_MISSING" in codes and "E_REF_TYPE" in codes


def test_start_and_exit_spawns(ws):
    def fn(d):
        m0(d)["start"] = "nowhere"
        m0(d)["exits"][0]["spawn"] = "nowhere"
    ws.edit(MAP, fn)
    issues = [i for i in ws.run().issues if i.code == "E_LOCAL_MISSING"]
    assert {i.pointer for i in issues} == {"/maps/0/start", "/maps/0/exits/0/spawn"}


def test_exit_outside_map(ws):
    ws.edit(MAP, lambda d: d["maps"][1]["exits"][0].update(size=[1, 3]))
    assert "E_MAP_BOUNDS" in ws.codes()


def test_duplicate_local_ids(ws):
    ws.edit(MAP, lambda d: m0(d)["placements"][1].update(id="inicio"))
    assert "E_LOCAL_DUPLICATE" in ws.codes()


def test_placement_condition_refs_checked(ws):
    ws.edit(MAP, lambda d: m0(d)["placements"][1]["conditions"].update(flag="tst.flag.none"))
    assert "E_REF_MISSING" in ws.codes()
