"""Each test breaks one rule in a copy of the fixture pack and expects its code."""
import pytest

DLG = "dialogue/dialogue.json"
ENC = "encounters/encounters.json"
LEX = "lexicon/lexicon.json"
FG = "field_guide/field_guide.json"
QST = "quests/quests.json"


def nodes(d):
    return d["dialogues"][0]["nodes"]


def test_invalid_json(ws):
    ws.write(DLG, "{ not json")
    assert "E_JSON" in ws.codes()


def test_kind_mismatch(ws):
    ws.edit(DLG, lambda d: d.update(kind="quests"))
    assert "E_KIND_MISMATCH" in ws.codes()


def test_schema_error_missing_property(ws):
    ws.edit(DLG, lambda d: nodes(d)[0].pop("next"))
    issues = [i for i in ws.run().issues if i.code == "E_SCHEMA"]
    assert issues and issues[0].pointer == "/dialogues/0/nodes/0"
    assert "next" in issues[0].args["props"]


def test_schema_error_unknown_effect_op(ws):
    ws.edit(DLG, lambda d: nodes(d)[2]["effects"].append({"op": "run_code"}))
    assert "E_SCHEMA" in ws.codes()


def test_manifest_folder_mismatch(ws):
    ws.edit("manifest.json", lambda m: m.update(id="other"))
    assert "E_PACK_FOLDER" in ws.codes()


def test_unsupported_schema_version(ws):
    ws.edit("manifest.json", lambda m: m.update(schema_version="9.9"))
    assert "E_SCHEMA_VERSION" in ws.codes()


def test_namespace_violation(ws):
    ws.edit("state/state.json", lambda d: d["flags"].append({"id": "zzz.flag.b"}))
    assert "E_NAMESPACE" in ws.codes()


def test_duplicate_id(ws):
    ws.edit("state/state.json", lambda d: d["counters"].append({"id": "tst.flag.a"}))
    assert "E_DUPLICATE_ID" in ws.codes()


def test_missing_reference(ws):
    ws.edit(DLG, lambda d: nodes(d)[1]["accept"][0].update(intent="tst.int.nope"))
    assert "E_REF_MISSING" in ws.codes()


def test_wrong_reference_type(ws):
    ws.edit(DLG, lambda d: nodes(d)[6].update(encounter="tst.qst.a"))
    assert "E_REF_TYPE" in ws.codes()


def test_missing_node_and_unreachable(ws):
    def f(d):
        nodes(d)[0]["next"] = "n99"
    ws.edit(DLG, f)
    codes = ws.codes()
    assert "E_LOCAL_MISSING" in codes and "W_UNREACHABLE" in codes


def test_duplicate_node(ws):
    ws.edit(DLG, lambda d: nodes(d).append({"id": "n8", "type": "end"}))
    assert "E_LOCAL_DUPLICATE" in ws.codes()


def test_no_exit(ws):
    def f(d):
        d["dialogues"][0]["nodes"] = [{"id": "n1", "type": "line", "text": "tst.str.dlg_a_1", "next": "n1"}]
    ws.edit(DLG, f)
    assert "W_NO_EXIT" in ws.codes()


def test_input_requires_clarification_route(ws):
    ws.edit(DLG, lambda d: nodes(d)[1].pop("on_unclear"))
    assert "E_SCHEMA" in ws.codes()


def test_encounter_meter_outside_encounter(ws):
    ws.edit(DLG, lambda d: nodes(d)[5]["branches"][0].update(
        {"if": {"op": "meter", "meter": "tension", "cmp": ">", "value": 0}}))
    assert "E_CONDITION_CONTEXT" in ws.codes()


def test_encounter_observed_unknown(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["responses"][1]["conditions"].update(observation="o9"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_encounter_needs_on_unclear(ws):
    ws.edit(ENC, lambda d: d["encounters"][0].pop("on_unclear"))
    assert "E_NO_CLARIFICATION" in ws.codes()


def test_on_unclear_cannot_penalize(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["on_unclear"].update(deltas={"lucidity": -1}))
    assert "E_SCHEMA" in ws.codes()


def test_command_unavailable(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["commands"].remove("aclarar"))
    assert "E_COMMAND_UNAVAILABLE" in ws.codes()


def test_withdraw_warnings(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["outcomes"][1]["result"].update(safety="safe"))
    assert "W_NO_WITHDRAW_OUTCOME" in ws.codes()
    ws.edit(ENC, lambda d: d["encounters"][0]["commands"].remove("retirarse"))
    assert "W_NO_WITHDRAW" in ws.codes()


def test_encounter_outcome_ref(ws):
    ws.edit(QST, lambda d: d["quests"][0]["stages"][0]["next"][0]["when"].update(outcome="nope"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_grant_duplicate(ws):
    ws.edit(QST, lambda d: d["quests"][0]["on_complete"][0].update(grant="tst.grant.a"))
    assert "E_GRANT_DUPLICATE" in ws.codes()


def test_guide_layer_refs(ws):
    ws.edit(FG, lambda d: d["entries"][0]["revised"][0].update(based_on=["orig1"]))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_guide_part_ref(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["observations"][0]["effects"][0].update(part="nope"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_guide_part_never_unlocked(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["outcomes"][0]["effects"].pop())
    assert "W_GUIDE_LOCKED" in ws.codes()


def test_asset_missing(ws):
    (ws.root / "tst_core" / "assets" / "guide" / "fg_a_0.png").unlink()
    assert "W_ASSET_MISSING" in ws.codes()


def test_quest_dead_end_and_no_terminal(ws):
    def f(d):
        d["quests"][0]["stages"] = [{"id": "s1"}]
    ws.edit(QST, f)
    codes = ws.codes()
    assert "E_DEAD_END" in codes and "E_NO_TERMINAL" in codes


def test_quest_never_starts(ws):
    ws.edit(DLG, lambda d: nodes(d)[2]["effects"].pop())
    assert "W_QUEST_NEVER_STARTS" in ws.codes()


def test_quest_stage_ref(ws):
    ws.edit(DLG, lambda d: nodes(d)[2]["effects"].append({"op": "set_quest_stage", "quest": "tst.qst.a", "stage": "s9"}))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_counter_range(ws):
    ws.edit("state/state.json", lambda d: d["counters"][0].update(default=11))
    assert "E_RANGE" in ws.codes()


def test_unused_state(ws):
    ws.edit("state/state.json", lambda d: d["flags"].append({"id": "tst.flag.unused"}))
    assert "W_UNUSED_STATE" in ws.codes()


def test_string_missing_and_unused(ws):
    def f(d):
        d["strings"].pop("tst.str.chr_a")
        d["strings"]["tst.str.extra"] = "TEXTO"
    ws.edit("strings/es-MX.json", f)
    codes = ws.codes()
    assert "E_STRING_MISSING" in codes and "W_STRING_UNUSED" in codes


def test_strings_table_missing(ws):
    (ws.root / "tst_core" / "strings" / "es-MX.json").unlink()
    assert "E_STRINGS_TABLE_MISSING" in ws.codes()


def test_strings_locale_filename(ws):
    (ws.root / "tst_core" / "strings" / "en.json").rename(ws.root / "tst_core" / "strings" / "english.json")
    assert "E_STRINGS_LOCALE" in ws.codes()


def test_stray_file(ws):
    ws.write("notes.txt", "x")
    assert "W_STRAY_FILE" in ws.codes()


# Lexicon and matching rules

def test_minimal_pair_must_differ_only_by_accent(ws):
    ws.edit(LEX, lambda d: d["minimal_pairs"][0].update(forms=["si", "no"]))
    assert "E_MINIMAL_PAIR" in ws.codes()


def test_minimal_pair_keeps_si_and_si_accent_distinct(ws):
    assert "E_AMBIGUOUS_FORMULATION" not in ws.codes()


def test_without_minimal_pair_si_collides(ws):
    ws.edit(LEX, lambda d: d.pop("minimal_pairs"))
    assert "E_AMBIGUOUS_FORMULATION" in ws.codes()


def test_ambiguous_across_intents(ws):
    ws.edit(LEX, lambda d: d["intents"][3]["formulations"][0].update(text="¡HOLA!", negated=False))
    assert "E_AMBIGUOUS_FORMULATION" in ws.codes()


def test_duplicate_within_intent_is_warning(ws):
    ws.edit(LEX, lambda d: d["intents"][0]["formulations"][1].update(text="hola", slots=[]))
    codes = ws.codes()
    assert "W_DUPLICATE_FORMULATION" in codes and "E_AMBIGUOUS_FORMULATION" not in codes


def test_slot_mismatch(ws):
    ws.edit(LEX, lambda d: d["intents"][0]["formulations"][1].update(text="Hola, {nombre}"))
    assert "E_SLOT" in ws.codes()


def test_negation_flag(ws):
    ws.edit(LEX, lambda d: d["intents"][3]["formulations"][0].update(negated=False))
    assert "W_NEGATION" in ws.codes()


# Packs, dependencies, migrations

def _second_pack(ws, kind="test_only", deps=None, ns="tsx"):
    ws.write("manifest.json", {"format": "herencia.pack", "id": "tst_ext", "namespace": ns, "version": "0.2.0",
                               "schema_version": "0.1", "classification": kind, "visibility": "public",
                               "dependencies": deps or []}, pack="tst_ext")


def test_dependency_missing(ws):
    _second_pack(ws, deps=[{"id": "nope", "version": ">=0.1.0"}])
    assert "E_DEP_MISSING" in ws.codes()


def test_dependency_version(ws):
    _second_pack(ws, deps=[{"id": "tst_core", "version": ">=0.2.0"}])
    assert "E_DEP_VERSION" in ws.codes()


def test_canonical_cannot_depend_on_test(ws):
    _second_pack(ws, kind="canonical", deps=[{"id": "tst_core", "version": ">=0.1.0 <0.2.0"}])
    assert "E_DEP_CLASSIFICATION" in ws.codes()


def test_dependency_cycle(ws):
    _second_pack(ws, deps=[{"id": "tst_core", "version": ">=0.1.0"}])
    ws.edit("manifest.json", lambda m: m.update(dependencies=[{"id": "tst_ext", "version": ">=0.1.0"}]))
    assert "E_DEP_CYCLE" in ws.codes()


def test_namespace_duplicate(ws):
    _second_pack(ws, ns="tst")
    assert "E_NAMESPACE_DUPLICATE" in ws.codes()


def test_reference_scope(ws):
    _second_pack(ws)
    ws.write("state/state.json", {"kind": "state", "schema_version": "0.1", "flags": [{"id": "tsx.flag.x"}]},
             pack="tst_ext")
    ws.edit(DLG, lambda d: nodes(d)[1]["accept"][0]["effects"][0].update(flag="tsx.flag.x"))
    ws.edit("state/state.json", lambda d: d.update(flags=[]))
    assert "E_REF_SCOPE" in ws.codes()


def test_dependency_reference_ok(ws):
    _second_pack(ws, deps=[{"id": "tst_core", "version": ">=0.1.0 <0.2.0"}])
    ws.write("state/state.json", {"kind": "state", "schema_version": "0.1", "flags": []}, pack="tst_ext")
    ws.write("quests/q.json", {"kind": "quests", "schema_version": "0.1", "quests": [{
        "id": "tsx.qst.b", "title": "tst.str.qst_a_title", "start": "s1",
        "start_when": {"op": "flag", "flag": "tst.flag.a", "value": True},
        "stages": [{"id": "s1", "terminal": "completed"}]}]}, pack="tst_ext")
    errors = [i.code for i in ws.run().errors]
    assert errors == []


def test_migration_rename(ws):
    ws.edit("manifest.json", lambda m: m.update(migrations={"renamed": {"tst.flag.old": "tst.flag.a"}}))
    ws.edit(DLG, lambda d: nodes(d)[1]["accept"][0]["effects"].append({"op": "set_flag", "flag": "tst.flag.old", "value": True}))
    assert "E_REF_RENAMED" in ws.codes()


def test_migration_target_and_redefined(ws):
    ws.edit("manifest.json", lambda m: m.update(migrations={"renamed": {"tst.flag.a": "tst.flag.gone"},
                                                             "retired": ["tst.ctr.a"]}))
    codes = ws.codes()
    assert "E_MIGRATION_TARGET" in codes and "E_MIGRATION_REDEFINED" in codes


def test_schema_failure_suppresses_unused_noise(ws):
    ws.edit(DLG, lambda d: nodes(d)[0].update(bogus=1))
    codes = ws.codes()
    assert "W_PARTIAL" in codes and "W_STRING_UNUSED" not in codes and "W_UNUSED_STATE" not in codes


def test_duplicate_string_key(ws):
    ws.write("strings/es-MX.json", {"kind": "strings", "schema_version": "0.1", "locale": "es-MX",
                                     "strings": {"tst.str.chr_a": "X"}}, pack="tst_core/strings/extra")
    # A second es-MX table in a subfolder still counts as the same locale.
    assert "E_DUPLICATE_STRING" in ws.codes()


def test_pack_duplicate(ws):
    ws.add(as_name="tst_copy")
    codes = ws.codes()
    assert "E_PACK_DUPLICATE" in codes and "E_PACK_FOLDER" in codes


def test_reference_to_retired_id(ws):
    ws.edit("manifest.json", lambda m: m.update(migrations={"retired": ["tst.flag.old"]}))
    ws.edit(DLG, lambda d: nodes(d)[1]["accept"][0]["effects"].append({"op": "set_flag", "flag": "tst.flag.old", "value": True}))
    assert "E_REF_RETIRED" in ws.codes()


def test_duplicate_guide_number(ws):
    def f(d):
        e = dict(d["entries"][0], id="tst.fg.b")
        d["entries"].append(e)
    ws.edit(FG, f)
    assert "W_DUPLICATE_NUMBER" in ws.codes()


def test_nonverbal_with_intent(ws):
    ws.edit(ENC, lambda d: d["encounters"][0].update(mode="nonverbal"))
    assert "W_NONVERBAL_INTENT" in ws.codes()


def test_speaker_not_participant(ws):
    ws.edit(DLG, lambda d: nodes(d)[0].update(speaker="tst.chr.b"))
    assert "W_SPEAKER_NOT_PARTICIPANT" in ws.codes()


def test_terminal_with_next(ws):
    ws.edit(QST, lambda d: d["quests"][0]["stages"][1].update(
        next=[{"stage": "s3", "when": {"op": "flag", "flag": "tst.flag.a", "value": True}}]))
    assert "W_TERMINAL_HAS_NEXT" in ws.codes()


# Classification and visibility

def test_only_canonical_may_be_sealed(ws):
    ws.edit("manifest.json", lambda m: m.update(visibility="sealed"))
    assert "E_SCHEMA" in ws.codes()
    ws.edit("manifest.json", lambda m: m.update(classification="canonical"))
    assert "E_SCHEMA" not in ws.codes()


# Section 12 additions

def test_call_target_should_be_fragment(ws):
    ws.edit(DLG, lambda d: d["dialogues"][1].update(fragment=False))
    assert "W_CALL_NOT_FRAGMENT" in ws.codes()


def test_hint_duplicate_and_missing_text(ws):
    def f(d):
        nodes(d)[1]["hints"].append({"id": "h1", "text": "tst.str.nope"})
    ws.edit(DLG, f)
    codes = ws.codes()
    assert "E_LOCAL_DUPLICATE" in codes and "E_STRING_MISSING" in codes


def test_variant_text_must_exist(ws):
    ws.edit(DLG, lambda d: nodes(d)[0]["variants"].append("tst.str.nope"))
    assert "E_STRING_MISSING" in ws.codes()


def test_audio_asset_checked(ws):
    ws.edit(DLG, lambda d: nodes(d)[0].update(audio="assets/audio/voice/missing.ogg"))
    assert "W_ASSET_MISSING" in ws.codes()


MT = "match_tests/greetings.json"


def test_match_tests_pass_and_skip_unclear(ws):
    result = ws.run()
    assert result.stats["tst_core"]["match_tests"] == {"passed": 8, "skipped": 1}


def test_match_test_failure(ws):
    ws.edit(MT, lambda d: d["cases"][0].update(expect={"intent": "tst.int.deny"}))
    issues = [i for i in ws.run().issues if i.code == "E_MATCH_TEST"]
    assert len(issues) == 1 and issues[0].args["got"] == "tst.int.greet"


def test_match_test_enye_is_strict(ws):
    ws.edit(MT, lambda d: d["cases"].append({"id": "enye", "input": "Hola, amina", "expect": {"result": "no_match"}}))
    assert "E_MATCH_TEST" not in ws.codes()


def test_match_test_unknown_intent(ws):
    ws.edit(MT, lambda d: d["cases"][0].update(expect={"intent": "tst.int.nope"}))
    assert "E_REF_MISSING" in ws.codes()


def test_response_resolve_must_name_outcome(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["responses"][1].update(resolve="nope"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_outcome_without_condition_needs_resolve(ws):
    ws.edit(ENC, lambda d: d["encounters"][0]["outcomes"][1].pop("when"))
    assert "W_OUTCOME_UNREACHABLE" in ws.codes()
    ws.edit(ENC, lambda d: d["encounters"][0]["responses"][1].update(resolve="left"))
    assert "W_OUTCOME_UNREACHABLE" not in ws.codes()


# Ambiguity is checked only between intents one pack can see together (D-045)

def _other_pack(ws, name, ns, deps, classification="test_only"):
    ws.write("manifest.json", {"format": "herencia.pack", "id": name, "namespace": ns, "version": "0.1.0",
                               "schema_version": "0.1", "classification": classification,
                               "visibility": "public", "dependencies": deps}, pack=name)
    ws.write("lexicon/lexicon.json", {"kind": "lexicon", "schema_version": "0.1", "intents": [
        {"id": f"{ns}.int.saludo", "meaning": f"{ns}.str.saludo", "function": "greeting", "formulations": [
            {"id": f"{ns}.frm.saludo", "text": "¡Hola!", "formality": "neutral", "register": "neutral",
             "usage": "pan_hispanic", "difficulty": 1, "review_status": "draft"}]}]}, pack=name)
    for loc in ("es-MX", "en"):
        ws.write(f"strings/{loc}.json", {"kind": "strings", "schema_version": "0.1", "locale": loc,
                                         "strings": {f"{ns}.str.saludo": "TEXTO"}}, pack=name)


def _amb(ws):
    return [i.pack for i in ws.run().issues if i.code == "E_AMBIGUOUS_FORMULATION"]


def test_unrelated_packs_may_share_a_surface(ws):
    _other_pack(ws, "otr_core", "otr", [], classification="canonical")
    assert _amb(ws) == []


def test_dependent_pack_may_not_share_a_surface(ws):
    _other_pack(ws, "otr_core", "otr", [{"id": "tst_core", "version": ">=0.1.0"}])
    assert _amb(ws)


def test_pack_seeing_both_makes_them_compete(ws):
    _other_pack(ws, "otr_core", "otr", [], classification="canonical")
    ws.write("manifest.json", {"format": "herencia.pack", "id": "mix_core", "namespace": "mix", "version": "0.1.0",
                               "schema_version": "0.1", "classification": "test_only", "visibility": "public",
                               "dependencies": [{"id": "tst_core", "version": ">=0.1.0"},
                                                {"id": "otr_core", "version": ">=0.1.0"}]}, pack="mix_core")
    assert _amb(ws)
