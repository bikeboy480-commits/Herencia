"""Shared normalization vectors (T-6). The Godot runtime checks the same file."""
import json
from pathlib import Path

import pytest

from herencia_validator import normalize

VECTORS = json.loads((Path(__file__).resolve().parents[1] / "vectors" / "normalize.json").read_text(encoding="utf-8"))
PROTECTED = normalize.protected_forms(VECTORS["minimal_pairs"])


@pytest.mark.parametrize("case", VECTORS["cases"], ids=lambda c: repr(c["input"]))
def test_vector(case):
    assert normalize.normalize(case["input"], PROTECTED) == case["expect"]
