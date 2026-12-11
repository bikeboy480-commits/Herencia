"""Main village grey-box layout (tools/greybox/build_village.py, docs/village-greybox.md).
Runs without Godot: routes, loops, lane widths, and the committed pack and routines match the
generator."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "greybox"))

import build_village  # noqa: E402


def test_layout_checks_pass(capsys):
    assert build_village.check(build_village.layout()), capsys.readouterr().out


def test_committed_map_matches_the_generator():
    g = build_village.layout()
    doc = json.loads((build_village.PACK / "maps/village.json").read_text(encoding="utf-8"))
    assert doc["maps"] == build_village.maps(g), "rerun python tools/greybox/build_village.py"


def test_routine_places_match_the_generator():
    life = json.loads(build_village.ROUTINES.read_text(encoding="utf-8"))
    assert life["places"] == build_village.PLACES, "rerun python tools/greybox/build_village.py"


def test_required_contacts_never_go_indoors():
    life = json.loads(build_village.ROUTINES.read_text(encoding="utf-8"))
    actors = life["maps"]["vgb.map.village"]["actors"]
    required = [a for a in actors if a.get("required")]
    assert len(required) == 2
    for a in required:
        assert a.get("dialogue"), a["id"]
        for phase in ("day", "dusk", "night"):
            assert all(step[0] != "enter" for step in a.get(phase, [])), (a["id"], phase)
