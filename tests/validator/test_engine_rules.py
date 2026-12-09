"""Validator rules for T-15 engine features: critical path, realms, travel effects, ally hint, quiet guide."""
QUESTS = "quests/quests.json"
MAPS = "maps/maps.json"
ENC = "encounters/encounters.json"
STATE = "state/state.json"


def codes_of(ws, code):
    return [i for i in ws.run().issues if i.code == code]


def test_fixture_has_no_new_issues(ws):
    assert not {"E_CRITICAL_GATE", "E_MAP_REALM", "W_ALLY_IS_PARTICIPANT"} & set(ws.codes())


def test_critical_quest_success_only_objective(ws):
    ws.edit(QUESTS, lambda d: d["quests"][0].update(critical=True))
    errs = codes_of(ws, "E_CRITICAL_GATE")
    assert len(errs) == 1 and errs[0].pointer.endswith("/objectives/0/complete_when")


def test_critical_quest_covering_all_outcomes_is_clean(ws):
    def fn(d):
        q = d["quests"][0]
        q["critical"] = True
        q["stages"][0]["objectives"][0]["complete_when"] = {"op": "any", "of": [
            {"op": "encounter_outcome", "encounter": "tst.enc.a", "outcome": "ok"},
            {"op": "encounter_outcome", "encounter": "tst.enc.a", "outcome": "left"}]}
    ws.edit(QUESTS, fn)
    assert codes_of(ws, "E_CRITICAL_GATE") == []


def test_critical_quest_mastery_and_guide_gates(ws):
    def fn(d):
        q = d["quests"][0]
        q["critical"] = True
        q["start_when"] = {"op": "all", "of": [
            {"op": "mastery", "target": "tst.int.greet", "skill": "supported_recall", "at_least": 0.5},
            {"op": "not", "condition": {"op": "guide_unlocked", "entry": "tst.fg.a"}}]}
    ws.edit(QUESTS, fn)
    ptrs = {i.pointer.rsplit("/start_when", 1)[1] for i in codes_of(ws, "E_CRITICAL_GATE") if "/start_when" in i.pointer}
    assert {"/of/0", "/of/1/condition"} <= ptrs


def test_noncritical_quest_may_gate(ws):
    ws.edit(QUESTS, lambda d: d["quests"][0].update(start_when={
        "op": "mastery", "target": "tst.int.greet", "skill": "supported_recall", "at_least": 0.5}))
    assert codes_of(ws, "E_CRITICAL_GATE") == []


def test_critical_exit(ws):
    ws.edit(MAPS, lambda d: d["maps"][0]["exits"][0].update(critical=True, conditions={
        "op": "guide_unlocked", "entry": "tst.fg.a"}))
    assert len(codes_of(ws, "E_CRITICAL_GATE")) == 1


def test_exit_across_realms(ws):
    ws.edit(MAPS, lambda d: d["maps"][1].update(realm="dream"))
    assert len(codes_of(ws, "E_MAP_REALM")) == 4  # both directions, to map a and to map c


def _add_effects(ws, effects):
    ws.edit(QUESTS, lambda d: d["quests"][0]["stages"][0].update(on_enter=effects))


def test_sleep_destinations_must_match_realms(ws):
    def fn(d):
        d["maps"][1].update(realm="dream", exits=[])
        d["maps"][0]["exits"] = []
        d["maps"][2]["exits"] = []
    ws.edit(MAPS, fn)
    _add_effects(ws, [{"op": "sleep", "dream": {"map": "tst.map.b", "spawn": "llegada"},
                       "morning": {"map": "tst.map.a", "spawn": "inicio"}}])
    assert codes_of(ws, "E_MAP_REALM") == []
    _add_effects(ws, [{"op": "sleep", "dream": {"map": "tst.map.a", "spawn": "inicio"},
                       "morning": {"map": "tst.map.b", "spawn": "llegada"}}])
    assert len(codes_of(ws, "E_MAP_REALM")) == 2


def test_travel_and_complete_story_check_targets(ws):
    _add_effects(ws, [{"op": "travel", "to": {"map": "tst.map.none", "spawn": "x"}},
                      {"op": "complete_story", "to": {"map": "tst.map.b", "spawn": "nope"}},
                      {"op": "wake"}])
    codes = ws.codes()
    assert "E_REF_MISSING" in codes and "E_LOCAL_MISSING" in codes and "E_SCHEMA" not in codes


def test_new_conditions_are_valid(ws):
    ws.edit(MAPS, lambda d: d["maps"][0]["exits"][0].update(conditions={"op": "all", "of": [
        {"op": "world_mode", "mode": "waking"}, {"op": "day", "cmp": ">=", "value": 2},
        {"op": "story_complete"}]}))
    assert "E_SCHEMA" not in ws.codes()


def test_quiet_unlock_is_valid(ws):
    _add_effects(ws, [{"op": "unlock_guide", "entry": "tst.fg.a", "part": "orig1", "quiet": True}])
    ws.edit("field_guide/field_guide.json", lambda d: d["entries"][0].update(quiet=True))
    assert "E_SCHEMA" not in ws.codes()


def test_ally_hint(ws):
    ws.edit(ENC, lambda d: d["encounters"][0].update(ally_hint={
        "character": "tst.chr.a", "text": "tst.str.chr_a", "conditions": {"op": "flag", "flag": "tst.flag.a", "value": True}}))
    assert "E_SCHEMA" not in ws.codes() and "E_REF_MISSING" not in ws.codes()


def test_ally_hint_checks(ws):
    ws.edit(ENC, lambda d: d["encounters"][0].update(ally_hint={
        "character": "tst.chr.b", "text": "tst.str.nope",
        "conditions": {"op": "meter", "meter": "tension", "cmp": ">=", "value": 1}}))
    codes = ws.codes()
    assert {"W_ALLY_IS_PARTICIPANT", "E_STRING_MISSING", "E_CONDITION_CONTEXT"} <= set(codes)
