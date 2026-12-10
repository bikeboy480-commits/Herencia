"""D-050: every engine UI label routed through TesterLanguage.ui() has an English entry."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / "game"
TL = GAME / "scripts" / "language" / "tester_language.gd"

# Constants whose values reach ui() indirectly (ui(CONST), ui(TABLE.get(...))).
INDIRECT = {
    "scripts/encounter/encounter_runner.gd": ["COMMAND_LABELS", "METER_LABELS", "TXT_"],
    "scripts/ui/field_guide_screen.gd": ["LAYER_TITLES", "TOPICS", "CATEGORIES"],
}


def _en_table() -> dict:
    src = TL.read_text(encoding="utf-8")
    block = src[src.index("const EN := {"):src.index("\n}\n", src.index("const EN := {"))]
    return dict(re.findall(r'^\t"((?:[^"\\]|\\.)*)": "((?:[^"\\]|\\.)*)",', block, re.M))


def _const_strings(src: str, name: str) -> list:
    out = []
    if name.endswith("_"):
        out += re.findall(r'^const %s\w* := "([^"]*)"' % name, src, re.M)
        return out
    m = re.search(r"^const %s := \{(.*?)\}" % name, src, re.M | re.S)
    assert m, name
    out += re.findall(r'"\w+": "([^"]*)"', m.group(1))
    return out


def test_every_ui_literal_has_english():
    en = _en_table()
    assert len(en) > 50
    missing = []
    for f in GAME.rglob("*.gd"):
        if f == TL or "tests" in f.relative_to(GAME).parts:
            continue
        src = f.read_text(encoding="utf-8")
        for lit in re.findall(r'TesterLanguage\.ui\("((?:[^"\\]|\\.)*)"\)', src):
            if lit not in en:
                missing.append(f"{f.relative_to(GAME)}: {lit}")
        for name in INDIRECT.get(str(f.relative_to(GAME)), []):
            for lit in _const_strings(src, name):
                if lit not in en:
                    missing.append(f"{f.relative_to(GAME)} {name}: {lit}")
    assert not missing, missing


def test_format_placeholders_match():
    for es, en in _en_table().items():
        assert re.findall(r"%[a-z%]", es.replace("%%", "")) == re.findall(r"%[a-z%]", en.replace("%%", "")), es
