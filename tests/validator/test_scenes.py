"""First-slice authoring features (D-037 to D-043): map objects, scene triggers, closed exits,
staging and view nodes, slot routing, authored tiles, stage checkpoints and the reachability
tool. Checks codes only; content text is never compared."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import build_content  # noqa: E402
import reachability  # noqa: E402

MAP = "maps/maps.json"
DLG = "dialogue/dialogue.json"
LEX = "lexicon/lexicon.json"
CPS = "checkpoints/checkpoints.json"


def mc(d):
    return d["maps"][2]


def dlg(d, did):
    return next(x for x in d["dialogues"] if x["id"] == did)


# --- objects, triggers, closed exits (D-037, D-038) --------------------------------------

def test_fixture_scene_features_are_clean(ws):
    assert ws.codes() == []


def test_object_tile_must_exist(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][0].update(tile="nope"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_object_without_anything_warns(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"].append({"id": "vacio", "cell": [2, 1]}))
    assert "W_MAP_OBJECT_EMPTY" in ws.codes()


def test_object_with_dialogue_and_encounter_is_rejected(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][0].update(encounter="tst.enc.a"))
    assert "E_SCHEMA" in ws.codes()


def test_solid_object_over_a_placement(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][0].update(cell=[6, 3]))
    assert "E_MAP_OVERLAP" in ws.codes()


def test_object_out_of_bounds(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][0].update(cell=[7, 5], size=[2, 1]))
    assert "E_MAP_BOUNDS" in ws.codes()


def test_object_reference_must_resolve(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][0].update(dialogue="tst.dlg.none"))
    assert "E_REF_MISSING" in ws.codes()


# --- object sprites (D-054) ---------------------------------------------------------------

SPR = "sprites/sprites.json"


def _creature(ws, cls="creature"):
    """Adds sprite tst.spr.cr (class `cls`, animations idle and low) to the fixture pack."""
    src = ws.root / "tst_core" / "assets" / "sprites" / "characters" / "chr_a.png"
    folder = {"creature": "creatures", "prop": "props", "character": "characters"}[cls]
    dst = ws.root / "tst_core" / "assets" / "sprites" / folder / "cr.png"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)
    rows = {"down": 0, "left": 1, "right": 2, "up": 3}
    anims = {"idle": {"row": 0, "sequence": [0], "frame_ms": 1000, "loop": True},
             "low": {"row": 1, "sequence": [0], "frame_ms": 1000, "loop": True}}
    if cls == "character":
        anims = {"idle": {"rows": rows, "sequence": [0], "frame_ms": 1000, "loop": True},
                 "walk": {"rows": rows, "sequence": [1, 0, 2, 0], "frame_ms": 133, "advance_px": 16, "loop": True}}
    ws.edit(SPR, lambda d: d["sprites"].append({
        "id": "tst.spr.cr", "class": cls, "image": f"assets/sprites/{folder}/cr.png",
        "frame_size": [48, 64], "anchor": [24, 60], "animations": anims}))


def test_object_sprite_is_clean(ws):
    _creature(ws)
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(sprite="tst.spr.cr", animation="low", solid=True))
    assert ws.codes() == []


def test_object_sprite_alone_is_not_empty(ws):
    _creature(ws)
    ws.edit(MAP, lambda d: mc(d)["objects"].append({"id": "bicho", "cell": [2, 1], "sprite": "tst.spr.cr"}))
    assert ws.codes() == []


def test_object_sprite_must_resolve(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(sprite="tst.spr.none"))
    assert "E_REF_MISSING" in ws.codes()


def test_object_sprite_must_be_a_sprite(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(sprite="tst.dlg.rest"))
    assert "E_REF_TYPE" in ws.codes()


def test_object_sprite_rejects_character_class(ws):
    _creature(ws, "character")
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(sprite="tst.spr.cr"))
    assert ws.codes() == ["E_MAP_OBJECT_SPRITE"]


def test_object_sprite_prop_class_is_accepted(ws):
    _creature(ws, "prop")
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(sprite="tst.spr.cr"))
    assert ws.codes() == []


def test_object_sprite_animation_must_exist(ws):
    _creature(ws)
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(sprite="tst.spr.cr", animation="nope"))
    assert ws.codes() == ["E_MAP_OBJECT_SPRITE"]


def test_object_tile_and_sprite_are_exclusive(ws):
    _creature(ws)
    ws.edit(MAP, lambda d: mc(d)["objects"][0].update(sprite="tst.spr.cr"))
    assert "E_SCHEMA" in ws.codes()


def test_object_animation_needs_a_sprite(ws):
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(animation="idle"))
    assert "E_SCHEMA" in ws.codes()


def test_step_trigger_needs_a_cell(ws):
    ws.edit(MAP, lambda d: mc(d)["triggers"][1].pop("cell"))
    assert "E_SCHEMA" in ws.codes()


def test_trigger_needs_exactly_one_of_dialogue_or_encounter(ws):
    ws.edit(MAP, lambda d: mc(d)["triggers"][0].update(encounter="tst.enc.a"))
    assert "E_SCHEMA" in ws.codes()
    ws.edit(MAP, lambda d: mc(d)["triggers"][0].pop("encounter") and mc(d)["triggers"][0].pop("dialogue"))
    assert "E_SCHEMA" in ws.codes()


def test_repeating_ready_trigger_without_conditions_loops(ws):
    ws.edit(MAP, lambda d: mc(d)["triggers"][0].update(on="ready", once=False))
    assert "E_TRIGGER_LOOP" in ws.codes()


def test_cell_on_a_non_step_trigger_warns(ws):
    ws.edit(MAP, lambda d: mc(d)["triggers"][0].update(cell=[2, 2]))
    assert "W_TRIGGER_CELL" in ws.codes()


def test_trigger_and_object_ids_share_the_map_namespace(ws):
    ws.edit(MAP, lambda d: mc(d)["triggers"][0].update(id="letrero"))
    assert "E_LOCAL_DUPLICATE" in ws.codes()


def test_closed_exit_needs_conditions_to_ever_close(ws):
    ws.edit(MAP, lambda d: mc(d)["exits"][1].pop("conditions"))
    assert "W_EXIT_NEVER_CLOSED" in ws.codes()


def test_closed_dialogue_must_resolve(ws):
    ws.edit(MAP, lambda d: mc(d)["exits"][1].update(closed_dialogue="tst.dlg.none"))
    assert "E_REF_MISSING" in ws.codes()


def test_exit_on_solid_cells_warns(ws):
    ws.edit(MAP, lambda d: mc(d)["exits"][0].update(cell=[0, 1]))
    assert "W_MAP_EXIT_BLOCKED" in ws.codes()


# --- authored tiles (D-041) --------------------------------------------------------------

def test_spawn_on_a_solid_ground_tile(ws):
    ws.edit(MAP, lambda d: mc(d)["spawns"][0].update(cell=[1, 4]))
    assert "E_MAP_BLOCKED" in ws.codes()


def test_only_ground_tiles_can_be_solid(ws):
    ws.edit(MAP, lambda d: mc(d)["tiles"][1].update(solid=True))
    assert "E_MAP_TILE_SOLID" in ws.codes()


def test_tiles_need_a_map_tileset(ws):
    ws.edit(MAP, lambda d: d["maps"][1].update(tiles=[{"tile": "canopy", "cells": [[0, 0]]}]))
    assert "E_MAP_TILESET" in ws.codes()


def test_tile_cell_out_of_bounds(ws):
    ws.edit(MAP, lambda d: mc(d)["tiles"][1]["cells"].append([9, 9]))
    assert "E_MAP_BOUNDS" in ws.codes()


def test_object_layer_tile_blocks_its_base_row(ws):
    # A placement on the tree object's base cell is blocked by the tree's collision.
    ws.edit(MAP, lambda d: mc(d)["tiles"].append({"tile": "tree_a", "cells": [[6, 3]]}))
    assert "E_MAP_BLOCKED" in ws.codes()


# --- staging and view nodes (D-039) ------------------------------------------------------

def test_stage_action_needs_its_fields(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.scene")["nodes"][0]["actions"].append({"do": "move", "who": "c1"}))
    assert "E_STAGE_ACTION" in ws.codes()


def test_stage_action_extra_field_warns(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.scene")["nodes"][0]["actions"].append(
        {"do": "wait", "seconds": 1, "who": "c1"}))
    assert "W_STAGE_FIELD" in ws.codes()


def test_unknown_stage_action_is_rejected(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.scene")["nodes"][0]["actions"].append({"do": "teleport"}))
    assert "E_SCHEMA" in ws.codes()


def test_view_needs_an_image_or_text(ws):
    def fn(d):
        n = dlg(d, "tst.dlg.sign")["nodes"][0]
        n.pop("image")
        n.pop("text")
    ws.edit(DLG, fn)
    assert "E_SCHEMA" in ws.codes()


def test_view_text_must_exist(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.sign")["nodes"][0].update(text="tst.str.none"))
    assert "E_STRING_MISSING" in ws.codes()


def test_view_image_must_exist(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.sign")["nodes"][0].update(image="assets/guide/none.png"))
    assert "W_ASSET_MISSING" in ws.codes()


# --- slot routing (D-040) ----------------------------------------------------------------

def test_accept_slot_value_must_exist(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.slots")["nodes"][0]["accept"][0].update(slots={"name": "nadie"}))
    assert "E_SLOT_VALUE" in ws.codes()


def test_accept_slot_name_must_exist(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.slots")["nodes"][0]["accept"][0].update(slots={"otro": "amiga"}))
    assert "E_SLOT_VALUE" in ws.codes()


def test_duplicate_slot_value_id(ws):
    def fn(d):
        for it in d["intents"]:
            for fm in it["formulations"]:
                for sl in fm.get("slots", []):
                    for v in sl["values"]:
                        v["value"] = "igual"
    ws.edit(LEX, fn)
    assert "E_SLOT" in ws.codes()


# --- checkpoints (D-043) -----------------------------------------------------------------

def test_checkpoint_refs_must_resolve(ws):
    ws.edit(CPS, lambda d: d["checkpoints"][1]["state"]["flags"].update({"tst.flag.none": True}))
    assert "E_REF_MISSING" in ws.codes()


def test_checkpoint_targets_must_exist(ws):
    ws.edit(CPS, lambda d: d["checkpoints"][1]["reach"].append({"map": "tst.map.c", "object": "nada"}))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_checkpoint_quest_stage_must_exist(ws):
    ws.edit(CPS, lambda d: d["checkpoints"][0].update(state={"quests": {"tst.qst.a": {"status": "active", "stage": "zz"}}}))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_checkpoints_are_not_built(tmp_path):
    src = tmp_path / "src"
    shutil.copytree(ROOT / "content" / "pueblo_de_pruebas", src / "pueblo_de_pruebas")
    cp = src / "pueblo_de_pruebas" / "checkpoints"
    cp.mkdir()
    (cp / "c.json").write_text(json.dumps({"kind": "checkpoints", "schema_version": "0.1", "checkpoints": [
        {"id": "pdp.cp.x", "start": {"map": "pdp.map.village", "spawn": "inicio"}, "reach": [{"map": "pdp.map.village"}]}]}))
    out = tmp_path / "out"
    build_content.assemble(["pueblo_de_pruebas"], [src], out)
    assert not (out / "pueblo_de_pruebas" / "checkpoints").exists()


# --- reachability tool -------------------------------------------------------------------

def _reach(ws):
    _, rows = reachability.run([ws.root])
    return {r["checkpoint"]: sorted(i["code"] for i in r["issues"]) for r in rows}


def test_fixture_checkpoints_pass(ws):
    assert _reach(ws) == {"tst.cp.open": [], "tst.cp.start": []}


def test_closed_exit_makes_a_map_unreachable(ws):
    ws.edit(CPS, lambda d: d["checkpoints"][1]["state"]["flags"].update({"tst.flag.scene": False}))
    assert _reach(ws)["tst.cp.open"] == ["E_REACH_MAP"] * 4


def test_absent_placement_is_reported(ws):
    ws.edit(CPS, lambda d: d["checkpoints"][1]["state"]["counters"].update({"tst.ctr.a": 0}))
    assert _reach(ws)["tst.cp.open"] == ["E_REACH_ABSENT"]


def test_blocked_corridor_is_reported(ws):
    # A solid object across map c's corridor cuts the placement off from the arrival spawn.
    ws.edit(MAP, lambda d: mc(d)["objects"].append({"id": "muro", "cell": [2, 1], "size": [1, 3], "solid": True,
                                                    "dialogue": "tst.dlg.sign"}))
    codes = _reach(ws)["tst.cp.open"]
    assert "E_REACH_PLACEMENT" in codes and "E_REACH_OBJECT" in codes


def test_return_path_is_checked(ws):
    def fn(d):
        mc(d)["exits"][0]["conditions"] = {"op": "flag", "flag": "tst.flag.a", "value": True}
    ws.edit(MAP, fn)
    assert "E_REACH_RETURN" in _reach(ws)["tst.cp.open"]


def test_runtime_only_conditions_read_false(ws):
    ws.edit(MAP, lambda d: d["maps"][1]["exits"][1].update(
        conditions={"op": "mastery", "target": "tst.int.greet", "skill": "supported_recall", "at_least": 0.1}))
    assert _reach(ws)["tst.cp.open"] == ["E_REACH_MAP"] * 4


def test_reachability_report_hashes_sealed_ids(ws, capsys):
    ws.edit("manifest.json", lambda m: m.update(visibility="sealed", classification="canonical"))
    ws.edit(CPS, lambda d: d["checkpoints"][1]["state"]["flags"].update({"tst.flag.scene": False}))
    assert reachability.main([str(ws.root)]) == 1
    out = capsys.readouterr().out
    assert "tst." not in out and "sealed:" in out and "E_REACH_MAP" in out
    assert reachability.main([str(ws.root), "--reveal", "--json"]) == 1
    assert "tst.cp.open" in capsys.readouterr().out


# --- waking recovery (D-044) -------------------------------------------------------------

def test_spend_time_and_reentry_ready_are_valid(ws):
    rest = dlg(json.loads((ws.root / "tst_core" / DLG).read_text(encoding="utf-8")), "tst.dlg.rest")
    assert [e["op"] for n in rest["nodes"] for e in n.get("effects", [])] == ["spend_time"]
    assert ws.codes() == []


def test_spend_time_needs_whole_hours(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.rest")["nodes"][1]["effects"][0].update(hours=0))
    assert "E_SCHEMA" in ws.codes()


def test_spend_time_takes_no_grant(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.rest")["nodes"][1]["effects"][0].update(grant="tst.grant.rest"))
    assert "E_SCHEMA" in ws.codes()


def test_unknown_activity_kind_warns(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.rest")["nodes"][1]["effects"][0].update(kind="siesta_larga"))
    assert ws.codes() == ["W_TIME_KIND"]


def test_reentry_ready_reads_the_checkpoint_state(ws):
    gate = {"op": "reentry_ready"}
    ws.edit(MAP, lambda d: mc(d)["objects"][2].update(conditions=gate))
    assert _reach(ws)["tst.cp.open"] == ["E_REACH_ABSENT"]
    ws.edit(CPS, lambda d: d["checkpoints"][1]["state"].update(reentry_ready=True))
    assert _reach(ws)["tst.cp.open"] == []


# --- "choose instead" (D-045) -------------------------------------------------------------

def _input_node(d):
    return next(n for n in dlg(d, "tst.dlg.a")["nodes"] if n["id"] == "n2")


def test_input_menu_is_valid(ws):
    assert _input_node(json.loads((ws.root / "tst_core" / DLG).read_text(encoding="utf-8")))["menu"] == "n5"
    assert ws.codes() == []


def test_input_menu_must_exist(ws):
    ws.edit(DLG, lambda d: _input_node(d).update(menu="nada"))
    assert "E_LOCAL_MISSING" in ws.codes()


def test_input_menu_must_be_a_choice(ws):
    ws.edit(DLG, lambda d: _input_node(d).update(menu="n3"))
    assert ws.codes() == ["E_INPUT_MENU"]


def test_closed_target_must_stay_shut(ws):
    def shut(d):
        d["checkpoints"][0]["reach"].append({"map": "tst.map.c", "closed": True})
    ws.edit(CPS, shut)
    assert _reach(ws)["tst.cp.start"] == []
    ws.edit(CPS, lambda d: d["checkpoints"][1]["reach"].append({"map": "tst.map.c", "closed": True}))
    assert _reach(ws)["tst.cp.open"] == ["E_REACH_OPEN"]


def test_dialogue_locale_is_es_or_en(ws):
    ws.edit(DLG, lambda d: dlg(d, "tst.dlg.closed").update(locale="fr"))
    assert "E_SCHEMA" in ws.codes()


# --- canonical typed inputs (D-048) ------------------------------------------------------

def _canonical(ws):
    ws.edit("manifest.json", lambda d: d.update(classification="canonical"))


def test_canonical_input_with_menu_and_tests_is_clean(ws):
    _canonical(ws)
    a_nodes = {i.pointer for i in ws.run().issues if i.code == "W_INPUT_NO_MENU"}
    ws.edit(DLG, lambda d: _input_node(d).pop("menu"))
    b_nodes = {i.pointer for i in ws.run().issues if i.code == "W_INPUT_NO_MENU"}
    assert len(b_nodes - a_nodes) == 1  # tst.dlg.a n2 was clean while it had its menu


def test_canonical_input_without_menu_warns(ws):
    _canonical(ws)
    before = sum(1 for i in ws.run().issues if i.code == "W_INPUT_NO_MENU")
    ws.edit(DLG, lambda d: _input_node(d).pop("menu"))
    after = sum(1 for i in ws.run().issues if i.code == "W_INPUT_NO_MENU")
    assert after == before + 1


def test_canonical_untested_accept_warns(ws):
    _canonical(ws)
    assert "W_INPUT_UNTESTED" not in ws.codes()
    ws.edit("match_tests/greetings.json",
            lambda d: d.update(cases=[c for c in d["cases"] if c["expect"].get("intent") != "tst.int.deny"]))
    assert "W_INPUT_UNTESTED" in ws.codes()


def test_noncanonical_inputs_need_neither(ws):
    ws.edit(DLG, lambda d: _input_node(d).pop("menu"))
    codes = ws.codes()
    assert "W_INPUT_NO_MENU" not in codes and "W_INPUT_UNTESTED" not in codes


# --- per-map terrain legend (D-049) -------------------------------------------------------

LEGEND = [{"char": ".", "terrain": "grass"}, {"char": ",", "terrain": "dirt"},
          {"char": "#", "terrain": "water"}, {"char": "k", "terrain": "grass", "solid": True}]


def test_legend_map_is_clean(ws):
    ws.edit(MAP, lambda d: mc(d).update(legend=LEGEND))
    assert ws.codes() == []


def test_legend_needs_a_tileset(ws):
    ws.edit(MAP, lambda d: d["maps"][1].update(legend=LEGEND))
    assert "E_MAP_TILESET" in ws.codes()


def test_legend_terrain_must_be_in_the_tileset(ws):
    ws.edit(MAP, lambda d: mc(d).update(legend=LEGEND + [{"char": "p", "terrain": "paving"}]))
    assert ws.codes() == ["E_MAP_TERRAIN"]


def test_legend_char_defined_twice(ws):
    ws.edit(MAP, lambda d: mc(d).update(legend=LEGEND + [{"char": "k", "terrain": "dirt"}]))
    assert "E_LOCAL_DUPLICATE" in ws.codes()


def test_terrain_letters_need_a_legend(ws):
    def letters(d):
        mc(d)["terrain"][1] = "#....q.#"
    ws.edit(MAP, letters)
    assert ws.codes() == ["E_MAP_LEGEND"]
    ws.edit(MAP, lambda d: mc(d).update(legend=LEGEND))
    assert ws.codes() == ["E_MAP_LEGEND"]
    ws.edit(MAP, lambda d: mc(d)["legend"].append({"char": "q", "terrain": "dirt"}))
    assert ws.codes() == []


def test_solid_legend_char_blocks_spawns_and_reachability(ws):
    def solid_spawn(d):
        mc(d).update(legend=LEGEND)
        row = list(mc(d)["terrain"][2])
        row[1] = "k"
        mc(d)["terrain"][2] = "".join(row)
    ws.edit(MAP, solid_spawn)
    assert "E_MAP_BLOCKED" in ws.codes()


def test_walkable_legend_letter_is_walkable(ws):
    def walk_letter(d):
        mc(d).update(legend=LEGEND + [{"char": "m", "terrain": "dirt"}])
        row = list(mc(d)["terrain"][2])
        row[1] = "m"
        mc(d)["terrain"][2] = "".join(row)
    ws.edit(MAP, walk_letter)
    assert ws.codes() == []
    assert all(v == [] for v in _reach(ws).values())


# --- English glosses for the tester switch (D-050) -----------------------------------------

def _no_en(ws):
    return {i.args["id"] for i in ws.run().issues if i.code == "W_STRING_NO_EN"}


def test_canonical_string_without_en_warns(ws):
    assert _no_en(ws) == set()  # test_only packs are not checked
    _canonical(ws)
    en = json.loads((ws.root / "tst_core" / "strings" / "en.json").read_text(encoding="utf-8"))["strings"]
    es = json.loads((ws.root / "tst_core" / "strings" / "es-MX.json").read_text(encoding="utf-8"))["strings"]
    before = _no_en(ws)
    assert before == set(es) - set(en)
    key = next(iter(set(es) & set(en)))
    ws.edit("strings/en.json", lambda d: d["strings"].pop(key))
    assert _no_en(ws) == before | {key}
