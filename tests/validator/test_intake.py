"""World catalog and curriculum inventory intake kinds (D-030)."""
WORLD = "world/world.json"
CUR = "curriculum/curriculum.json"


def intake_issues(ws):
    return [i for i in ws.run().issues if i.file and (i.file.startswith("world/") or i.file.startswith("curriculum/"))]


def test_fixture_intake_is_clean(ws):
    assert intake_issues(ws) == []


def test_intake_counts_and_inventory_stats(ws):
    stats = ws.run().stats["tst_core"]
    assert stats["counts"]["regions"] == 3
    assert stats["counts"]["specimens"] == 2
    assert stats["counts"]["curriculum_stages"] == 2
    assert stats["curriculum_inventory"] == {"core.authored": 2, "core.planned": 1, "familiar.authored": 1,
                                             "receptive.planned": 1}


def test_unknown_specimen_category(ws):
    ws.edit(WORLD, lambda d: d["specimens"][0].update(category="dragon"))
    assert "E_SCHEMA" in ws.codes()


def test_missing_world_references(ws):
    def fn(d):
        d["locations"][0]["region"] = "tst.reg.nowhere"
        d["specimens"][0]["guide_entry"] = "tst.fg.none"
        d["inhabitants"][0]["home"] = "tst.chr.a"
    ws.edit(WORLD, fn)
    issues = intake_issues(ws)
    assert sum(i.code == "E_REF_MISSING" for i in issues) == 2
    assert any(i.code == "E_REF_TYPE" for i in issues)


def test_specimen_realm_must_match_region(ws):
    ws.edit(WORLD, lambda d: d["specimens"][0]["regions"].append("tst.reg.mist"))
    assert "E_WORLD_REALM" in ws.codes()


def test_parent_region_in_other_realm(ws):
    ws.edit(WORLD, lambda d: d["regions"][1].update(parent="tst.reg.mist"))
    assert "E_WORLD_REALM" in ws.codes()


def test_map_in_two_regions(ws):
    ws.edit(WORLD, lambda d: d["regions"][2].update(maps=["tst.map.a"]))
    assert "E_WORLD_MAP_REGION" in ws.codes()


def test_specimen_discovery_without_specimen(ws):
    ws.edit(WORLD, lambda d: d["discoveries"][0].pop("specimen"))
    assert "W_DISCOVERY_SPECIMEN" in ws.codes()


def test_duplicate_world_id_across_kinds(ws):
    ws.edit(WORLD, lambda d: d["locations"][1].update(id="tst.reg.mist"))
    assert "E_DUPLICATE_ID" in ws.codes()


def test_authored_item_must_exist(ws):
    ws.edit(CUR, lambda d: d["inventory"][3].update(status="authored"))
    assert "E_REF_MISSING" in ws.codes()


def test_planned_item_already_defined_warns(ws):
    ws.edit(CUR, lambda d: d["inventory"][1].update(status="planned"))
    assert "W_CURRICULUM_STATUS" in ws.codes()


def test_inventory_type_mismatch(ws):
    ws.edit(CUR, lambda d: d["inventory"][1].update(type="intent"))
    assert "E_REF_TYPE" in ws.codes()


def test_duplicate_inventory_item(ws):
    ws.edit(CUR, lambda d: d["inventory"].append(dict(d["inventory"][0])))
    assert "E_CURRICULUM_DUPLICATE" in ws.codes()


def test_competency_item_outside_inventory(ws):
    ws.edit(CUR, lambda d: d["competencies"][0]["items"].append("tst.int.deny"))
    assert "E_CURRICULUM_ITEM" in ws.codes()


def test_duplicate_stage_order(ws):
    ws.edit(CUR, lambda d: d["stages"][1].update(order=0))
    assert "E_CURRICULUM_ORDER" in ws.codes()


def test_target_before_first_stage(ws):
    def fn(d):
        d["inventory"][2]["targets"] = [{"skill": "transfer", "score": 0.5, "by_stage": "tst.stg.p0"}]
    ws.edit(CUR, fn)
    assert "W_CURRICULUM_ORDER" in ws.codes()


def test_unknown_mastery_skill(ws):
    ws.edit(CUR, lambda d: d["inventory"][0]["targets"][0].update(skill="fluency"))
    assert "E_SCHEMA" in ws.codes()


def test_receptive_item_with_production_target(ws):
    ws.edit(CUR, lambda d: d["inventory"][4].update(targets=[{"skill": "independent_recall", "score": 0.4}]))
    assert "W_CURRICULUM_TIER" in ws.codes()


def test_intake_ids_stay_redacted_when_sealed(ws, validator):
    from herencia_validator.report import to_text
    ws.edit("manifest.json", lambda d: d.update(visibility="sealed", classification="canonical"))
    ws.edit(WORLD, lambda d: d["specimens"][0].update(guide_entry="tst.fg.none"))
    text = to_text(ws.run(), redact=True)
    assert "E_REF_MISSING" in text
    assert "tst.fg.none" not in text and "tst.spc.a" not in text
