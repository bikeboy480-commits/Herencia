"""game/config/tuning.json against schemas/tuning.schema.json (T-5)."""
import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas" / "tuning.schema.json").read_text(encoding="utf-8"))
TUNING = json.loads((ROOT / "game" / "config" / "tuning.json").read_text(encoding="utf-8"))


def errors(doc):
    return list(Draft202012Validator(SCHEMA).iter_errors(doc))


def test_schema_is_valid():
    Draft202012Validator.check_schema(SCHEMA)


def test_engine_tuning_validates():
    assert errors(TUNING) == []


def test_content_profiles_exist():
    """Every tuning_profile named by a pack in this repo exists."""
    names = set(TUNING["encounter_profiles"])
    for f in (ROOT / "content").glob("*/encounters/*.json"):
        for e in json.loads(f.read_text(encoding="utf-8"))["encounters"]:
            assert e.get("tuning_profile", "default") in names


@pytest.mark.parametrize("path, value", [
    (("encounter_profiles",), {"other": {"start": {}, "max": 5}}),
    (("encounter_profiles", "default", "start", "anger"), 1),
    (("day", "activity_hours"), 0),
    (("reentry", "per_hour"), {"practice": 2}),
    (("learner", "gain"), 2),
    (("dream", "lucidity_start"), 0),
    (("secret_numbers",), {}),
])
def test_rejects(path, value):
    doc = copy.deepcopy(TUNING)
    target = doc
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    assert errors(doc)


def test_validator_warns_on_unknown_profile(ws):
    ws.edit("encounters/encounters.json", lambda d: d["encounters"][0].update(tuning_profile="nope"))
    assert "W_TUNING_PROFILE" in ws.codes()


def test_validator_accepts_known_profile(ws):
    ws.edit("encounters/encounters.json", lambda d: d["encounters"][0].update(tuning_profile="dream"))
    assert "W_TUNING_PROFILE" not in ws.codes()
