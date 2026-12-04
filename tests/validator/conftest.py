import json
import shutil
from pathlib import Path

import pytest

from herencia_validator.semantic import Validator

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "packs"


@pytest.fixture(scope="session")
def validator():
    return Validator(ROOT / "schemas")


class Workspace:
    """A temporary content root holding copies of fixture packs."""

    def __init__(self, root: Path, validator):
        self.root = root
        self.validator = validator

    def add(self, name="tst_core", as_name=None):
        dst = self.root / (as_name or name)
        shutil.copytree(FIXTURES / name, dst)
        return dst

    def edit(self, rel, fn, pack="tst_core"):
        path = self.root / pack / rel
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)  # mutates in place; return value ignored
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def write(self, rel, data, pack="tst_core"):
        path = self.root / pack / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def run(self):
        return self.validator.run([self.root])

    def codes(self):
        return sorted({i.code for i in self.run().issues})


@pytest.fixture
def ws(tmp_path, validator):
    w = Workspace(tmp_path / "content", validator)
    w.root.mkdir()
    w.add()
    return w
