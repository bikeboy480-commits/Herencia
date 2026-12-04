"""Every `json herencia:<kind>` block in the authoring spec must match its schema."""
import json
import re

import pytest
from jsonschema import Draft202012Validator

from conftest import ROOT
from herencia_validator.schema_check import BASE

SPEC = ROOT / "docs" / "content-authoring-spec.md"
BLOCK = re.compile(r"```json herencia:(\w+)\n(.*?)\n```", re.S)


def _blocks():
    return [(kind, body) for kind, body in BLOCK.findall(SPEC.read_text(encoding="utf-8"))]


def test_spec_has_examples():
    kinds = {k for k, _ in _blocks()}
    assert {"manifest", "condition", "effect", "dialogue", "encounters", "lexicon", "match_tests"} <= kinds


@pytest.mark.parametrize("kind,body", _blocks(), ids=lambda v: v if isinstance(v, str) and len(v) < 20 else "")
def test_spec_example_is_valid(validator, kind, body):
    data = json.loads(body)
    schemas = validator.schemas
    if kind in ("condition", "effect"):
        v = Draft202012Validator({"$ref": f"{BASE}common.schema.json#/$defs/{kind}"}, registry=schemas.registry)
        errors = list(v.iter_errors(data))
    else:
        errors = list(schemas.errors(kind, data))
    assert errors == []
