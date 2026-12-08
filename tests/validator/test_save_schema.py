"""schemas/save.schema.json against the shared save vectors (T-11a)."""
import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas" / "save.schema.json").read_text(encoding="utf-8"))
VECTORS = ROOT / "tests" / "vectors" / "saves"


def errors(doc):
    return list(Draft202012Validator(SCHEMA).iter_errors(doc))


def test_schema_is_valid():
    Draft202012Validator.check_schema(SCHEMA)


def test_format_1_vector_validates():
    assert errors(json.loads((VECTORS / "migration_v1.json").read_text(encoding="utf-8"))) == []


def test_format_0_is_not_format_1():
    assert errors(json.loads((VECTORS / "legacy_v0.json").read_text(encoding="utf-8")))


@pytest.mark.parametrize("path, value", [
    (("namespace",), "both"),
    (("slot",), "../x"),
    (("format_version",), 2),
    (("state", "flags"), {"NotAnId": True}),
    (("state", "flags"), {"pdp.flag.x": "yes"}),
    (("state", "quests"), {"pdp.qst.pan": {"status": "done", "stage": "a"}}),
    (("state", "mastery_scores"), {"pdp.int.greet": {"recognition": 0.5}}),
    (("systems", "learner"), {"items": {"pdp.int.greet": {"scores": {"recognition": 2}, "seen": 1, "ok": 1, "last_ok_s": 0, "contexts": []}}}),
    (("systems", "learner"), {"items": {"pdp.int.greet": {"scores": {"guessing": 0.5}, "seen": 1, "ok": 1, "last_ok_s": 0, "contexts": []}}}),
    (("state", "text"), {"pdp.str.x": "words"}),
    (("location",), {"area": "a", "facing": "north"}),
    (("systems", "field_guide"), {"seen": {"pdp.fg.x": {"part": False}}}),
    (("systems", "world"), {"mode": "asleep", "day": 1, "hours_used": 0, "lucidity": 0, "last_wake": ""}),
])
def test_rejects(path, value):
    doc = json.loads((VECTORS / "migration_v1.json").read_text(encoding="utf-8"))
    target = doc
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = copy.deepcopy(value)
    assert errors(doc)
