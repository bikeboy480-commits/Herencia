import json
from pathlib import Path

from jsonschema import Draft202012Validator

from herencia_validator.cli import main
from conftest import FIXTURES, ROOT

# Fixture art uses a test palette, not Herencia-48.
TEST_PALETTE = ["--palette", str(FIXTURES.parent / "palette" / "test-48.json")]


def test_all_schemas_are_valid_draft_2020_12():
    for path in (ROOT / "schemas").glob("*.schema.json"):
        Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))


def test_fixture_pack_is_clean(validator):
    result = validator.run([FIXTURES])
    assert [(i.code, i.pointer) for i in result.issues] == []
    stats = result.stats["tst_core"]
    assert stats["counts"]["intents"] == 4
    assert stats["review_status"] == {"draft": 8}


def test_cli_exit_codes(tmp_path, capsys):
    assert main([str(FIXTURES), "--strict", *TEST_PALETTE]) == 0
    assert main([str(tmp_path / "missing")]) == 2


def test_cli_json_output(tmp_path):
    out = tmp_path / "r.json"
    assert main([str(FIXTURES), "--format", "json", "--output", str(out), *TEST_PALETTE]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["summary"]["errors"] == 0
    assert data["packs"][0]["id"] == "tst_core"


def test_empty_content_root_passes(tmp_path):
    assert main([str(tmp_path)]) == 0


def test_shipped_content_is_clean(validator):
    result = validator.run([ROOT / "content"])
    assert [(i.code, i.pointer) for i in result.issues] == []
    assert result.stats["pueblo_de_pruebas"]["match_tests"]["passed"] >= 15
