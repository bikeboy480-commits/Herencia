"""Routines content kind (docs/routines.md, D-057): clocks, crowds, steps, ground and crowd limits."""
import pytest
from test_painted import PAINTED, pws  # noqa: F401  (painted section fixture)

ROUTINES = "routines/routines.json"
MAPS = "maps/rt.json"
# Two rooms with no way between them: cells x 1-3 and x 5-7.
ROOMS = ["#########",
         "#...#...#",
         "#...#...#",
         "#########"]


def _clock(**kw):
    c = {"id": "tst.clock.day", "day_s": 60, "phases": [{"name": "dusk", "at": 0.5}, {"name": "night", "at": 0.7}]}
    c.update(kw)
    return c


def _person(pid="p1", start=(1, 1), steps=None, **kw):
    p = {"id": pid, "sprite": "tst.spr.chr_a", "start": start if isinstance(start, str) else list(start),
         "routine": {"day": steps or [["go", [3, 2]], ["wait", 2], ["go", list(start)]]}}
    p.update(kw)
    return p


def _doc(people=None, creatures=None, places=None, clocks=None, **crowd):
    c = {"id": "tst.crowd.rooms", "map": "tst.map.rooms", "clock": "tst.clock.day",
         "places": places if places is not None else {"corner": [[1, 2], [3, 1]]},
         "people": people if people is not None else [_person()]}
    if creatures is not None:
        c["creatures"] = creatures
    c.update(crowd)
    return {"kind": "routines", "schema_version": "0.1", "clocks": clocks or [_clock()], "crowds": [c]}


@pytest.fixture
def rws(ws):
    ws.write(MAPS, {"kind": "maps", "schema_version": "0.1", "maps": [
        {"id": "tst.map.rooms", "terrain": ROOMS, "start": "a", "spawns": [{"id": "a", "cell": [1, 1]}]}]})
    ws.write(ROUTINES, _doc())
    return ws


def _codes(ws):
    return sorted({i.code for i in ws.run().issues
                   if i.code.startswith(("E_ROUTINE", "W_ROUTINE", "E_CROWD", "W_CROWD", "E_LOCAL", "E_REF",
                                         "E_SCHEMA", "E_TEXT", "E_STRING"))})


def _with(ws, doc):
    ws.write(ROUTINES, doc)
    return _codes(ws)


def test_clean_map_crowd(rws):
    assert _codes(rws) == []


def test_places_and_every_step_kind(rws):
    steps = [["go", "corner"], ["look", "left"], ["work", 3], ["carry", "cesta", "#bd9149"], ["say", "tst.str.chr_a"],
             ["signal", "listo"], ["enter", 5], ["carry", ""], ["drop", 1, 0], ["lamp", 0],
             ["dialogue", "tst.dlg.a"], ["chase", "p2", 4], ["near", 40, 3]]
    other = _person("p2", (2, 2), [["await", "listo", 9], ["reply", "tst.str.chr_b"], ["wait", 1]])
    doc = _doc(people=[_person(steps=steps), other])
    doc["crowds"][0]["people"][0]["routine"]["night"] = [["wait", 5]]
    assert _with(rws, doc) == []


def test_schema_needs_map_or_section(rws):
    doc = _doc()
    del doc["crowds"][0]["map"]
    assert "E_SCHEMA" in _with(rws, doc)
    doc["crowds"][0].update(map="tst.map.rooms", section="tst.section.plaza")
    assert "E_SCHEMA" in _with(rws, doc)


def test_unknown_op_is_a_schema_error(rws):
    assert "E_SCHEMA" in _with(rws, _doc(people=[_person(steps=[["fly", 3]])]))


@pytest.mark.parametrize("step", [["wait"], ["wait", 0], ["look", "north"], ["go", [1]], ["await", "x"],
                                  ["carry", "Cesta"], ["say", "hola"], ["wait", 1, 2]])
def test_step_arguments(rws, step):
    assert "E_ROUTINE_STEP" in _with(rws, _doc(people=[_person(steps=[step])]))


def test_unknown_place(rws):
    assert "E_ROUTINE_PLACE" in _with(rws, _doc(people=[_person(steps=[["go", "plaza"]])]))
    assert "E_ROUTINE_PLACE" in _with(rws, _doc(people=[_person(start="plaza", steps=[["wait", 1]])]))


def test_phase_must_be_a_part_of_the_clock(rws):
    doc = _doc()
    doc["crowds"][0]["people"][0]["routine"]["siesta"] = [["wait", 1]]
    assert "E_ROUTINE_PHASE" in _with(rws, doc)


def test_clock_phases_in_order(rws):
    assert "E_ROUTINE_CLOCK" in _with(rws, _doc(clocks=[_clock(phases=[{"name": "night", "at": 0.7},
                                                                      {"name": "dusk", "at": 0.5}])]))
    assert "E_LOCAL_DUPLICATE" in _with(rws, _doc(clocks=[_clock(phases=[{"name": "dusk", "at": 0.5},
                                                                        {"name": "dusk", "at": 0.6}])]))


def test_unknown_clock_map_sprite_dialogue(rws):
    assert "E_REF_MISSING" in _with(rws, _doc(clock="tst.clock.none"))
    assert "E_REF_MISSING" in _with(rws, _doc(map="tst.map.none"))
    assert "E_REF_MISSING" in _with(rws, _doc(people=[_person(sprite="tst.spr.none")]))
    assert "E_REF_MISSING" in _with(rws, _doc(people=[_person(dialogue="tst.dlg.none")]))


def test_sprite_from_character_or_none(rws):
    p = _person(character="tst.chr.a")
    del p["sprite"]
    assert _with(rws, _doc(people=[p])) == []
    p["character"] = "tst.chr.b"  # has no sprite
    assert "E_ROUTINE_SPRITE" in _with(rws, _doc(people=[p]))
    del p["character"]
    assert "E_ROUTINE_SPRITE" in _with(rws, _doc(people=[p]))


def test_blocked_and_outside_cells(rws):
    assert "E_ROUTINE_BLOCKED" in _with(rws, _doc(people=[_person(steps=[["go", [4, 1]]])]))
    assert "E_ROUTINE_BLOCKED" in _with(rws, _doc(places={"wall": [[0, 0]]}))
    assert "E_ROUTINE_BOUNDS" in _with(rws, _doc(people=[_person(start=(20, 1))]))


def test_other_room_cannot_be_reached(rws):
    assert "E_ROUTINE_UNREACHABLE" in _with(rws, _doc(people=[_person(steps=[["go", [6, 1]]])]))
    assert "E_ROUTINE_UNREACHABLE" in _with(rws, _doc(places={"far": [[6, 2]]},
                                                      people=[_person(steps=[["go", "far"]])]))


def test_duplicate_ids_and_two_crowds_on_one_map(rws):
    assert "E_LOCAL_DUPLICATE" in _with(rws, _doc(people=[_person(), _person()]))
    doc = _doc()
    doc["crowds"].append(dict(doc["crowds"][0], id="tst.crowd.again"))
    assert "E_ROUTINE_TARGET" in _with(rws, doc)


def test_chase_prey_signal_reply(rws):
    assert "E_LOCAL_MISSING" in _with(rws, _doc(people=[_person(steps=[["chase", "nadie", 3]])]))
    assert "E_LOCAL_MISSING" in _with(rws, _doc(people=[_person(steps=[["chase", "p1", 3]])]))
    assert "W_ROUTINE_SIGNAL" in _with(rws, _doc(people=[_person(steps=[["await", "nunca", 3]])]))
    assert "W_ROUTINE_REPLY" in _with(rws, _doc(people=[_person(steps=[["reply", "tst.str.chr_a"]])]))
    bird = {"id": "ave", "character": "tst.chr.a", "kind": "hunter", "start": [2, 1], "prey": "nadie"}
    assert "E_LOCAL_MISSING" in _with(rws, _doc(creatures=[bird]))


def test_required_contact_never_goes_indoors(rws):
    assert "W_ROUTINE_REQUIRED" in _with(rws, _doc(people=[_person(required=True, steps=[["enter", 5]])]))


def test_walking_needs_speed(rws):
    assert "E_ROUTINE_SPEED" in _with(rws, _doc(people=[_person(speed=0)]))
    assert _with(rws, _doc(people=[_person(speed=0, steps=[["wait", 9]])])) == []


def test_talkable_limit_per_screen(rws):
    talk = [_person(f"t{i}", (1 + i % 3, 1), [["wait", 1]], dialogue="tst.dlg.a") for i in range(4)]
    assert "E_CROWD_TALKABLE" in _with(rws, _doc(people=talk))
    assert "E_CROWD_TALKABLE" not in _with(rws, _doc(people=talk[:3]))
    # A talkable person counts on every screen they can walk to, and so does a dialogue step.
    talk[3] = _person("t3", (1, 1), [["dialogue", "tst.dlg.a"]])
    assert "E_CROWD_TALKABLE" in _with(rws, _doc(people=talk))


def test_background_crowd_may_be_busy_but_not_packed(rws):
    many = [_person(f"b{i}", (1 + i % 3, 1 + i % 2), [["wait", 1]]) for i in range(12)]
    assert _with(rws, _doc(people=many)) == []
    many.append(_person("b12", (2, 2), [["wait", 1]]))
    assert "W_CROWD_DENSE" in _with(rws, _doc(people=many))


def test_limits_come_from_tuning(rws, validator):
    talk = [_person(f"t{i}", (1 + i % 3, 1), [["wait", 1]], dialogue="tst.dlg.a") for i in range(4)]
    rws.write(ROUTINES, _doc(people=talk))
    old = validator.tuning_crowds
    validator.tuning_crowds = {"max_talkable_per_screen": 5}
    try:
        assert "E_CROWD_TALKABLE" not in _codes(rws)
    finally:
        validator.tuning_crowds = old


# ---------------------------------------------------------------------- painted sections

def _section_doc(people, **crowd):
    c = {"id": "tst.crowd.plaza", "section": "tst.section.plaza", "clock": "tst.clock.day", "people": people}
    c.update(crowd)
    return {"kind": "routines", "schema_version": "0.1", "clocks": [_clock()], "crowds": [c]}


def _walker(steps, start=(10, 30), pid="w1"):
    return {"id": pid, "sprite": "tst.spr.chr_a", "speed": 30, "start": list(start), "routine": {"day": steps}}


def test_clean_section_crowd(pws):
    pws.write(ROUTINES, _section_doc([_walker([["go", [120, 40]], ["wait", 2], ["look", "up"], ["go", [10, 30]]]),
                                      _walker([["wait", 60]], (40, 30), "seller")]))  # stands on the solid spot
    assert _codes(pws) == []


def test_section_points_must_be_on_open_ground(pws):
    pws.write(ROUTINES, _section_doc([_walker([["go", [20, 5]]])]))
    assert "E_ROUTINE_BLOCKED" in _codes(pws)
    pws.write(ROUTINES, _section_doc([_walker([["go", [500, 30]]])]))
    assert "E_ROUTINE_BOUNDS" in _codes(pws)


def test_section_without_screens(pws):
    pws.write(ROUTINES, _section_doc([_walker([["wait", 1]])], section="tst.section.lane"))
    assert "E_ROUTINE_TARGET" in _codes(pws)


def test_section_runs_only_simple_steps(pws):
    pws.write(ROUTINES, _section_doc([_walker([["say", "tst.str.chr_a"], ["enter", 5]])]))
    assert "E_ROUTINE_UNSUPPORTED" not in _codes(pws)
    pws.write(ROUTINES, _section_doc([_walker([["signal", "listo"]])]))
    assert "E_ROUTINE_UNSUPPORTED" in _codes(pws)
    doc = _section_doc([_walker([["wait", 1]])])
    doc["crowds"][0]["creatures"] = [{"id": "ave", "character": "tst.chr.a", "kind": "flock", "start": [20, 30]}]
    pws.write(ROUTINES, doc)
    assert "E_ROUTINE_UNSUPPORTED" in _codes(pws)


def test_straight_walk_through_a_wall_is_reported(pws):
    pws.edit(PAINTED, lambda d: d["screens"][0]["solids"].append({"x": 60, "y": 20, "w": 6, "h": 30}))
    pws.write(ROUTINES, _section_doc([_walker([["go", [80, 30]], ["go", [80, 55]], ["go", [10, 55]]])]))
    codes = _codes(pws)
    assert "W_ROUTINE_PATH" in codes
    assert "E_ROUTINE_UNREACHABLE" not in codes   # there is a way round, people just do not take it


def test_reports_carry_no_content_text(rws):
    rws.write(ROUTINES, _doc(people=[_person(steps=[["go", "plaza"], ["say", "tst.str.none"]])]))
    for issue in rws.run().issues:
        if issue.code.startswith(("E_ROUTINE", "W_ROUTINE")):
            assert all(not isinstance(v, str) or v in ("plaza", "go", "map", "section", "cell", "point")
                       or v.startswith("tst.") for v in issue.args.values())
