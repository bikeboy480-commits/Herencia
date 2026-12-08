"""Feasibility report (tools/feasibility.py): counts per category against budgets, never IDs."""
import json
import sys

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import feasibility  # noqa: E402


def write_budget(tmp_path, targets, fmt="herencia.budget"):
    p = tmp_path / "budget.json"
    p.write_text(json.dumps({"format": fmt, "targets": targets}), encoding="utf-8")
    return p


def test_counts_split_authored_and_planned(ws):
    cats, packs, errors = feasibility.count([ws.root])
    assert (packs, errors) == (1, 0)
    assert cats["regions"] == {"authored": 1, "planned": 2}
    assert cats["regions.dream"]["planned"] == 1
    assert cats["specimens.creature"]["authored"] == 1
    assert cats["inventory.core"] == {"authored": 2, "planned": 1}
    assert cats["maps"]["authored"] == 2


def test_budget_rows_and_status(ws, tmp_path):
    budget = feasibility.load_budget(write_budget(tmp_path, {"maps": 4, "regions": 3, "specimens": 1, "quests": 0}))
    rows = {r["category"]: r for r in feasibility.report(feasibility.count([ws.root])[0], budget)}
    assert rows["maps"] == {"category": "maps", "authored": 2, "planned": 0, "target": 4, "authored_pct": 50,
                            "status": "short", "gap": 2}
    assert rows["regions"]["status"] == "covered"
    assert rows["specimens"]["status"] == "over" and rows["specimens"]["gap"] == -1
    assert rows["quests"]["authored_pct"] is None


def test_budget_category_without_content(ws, tmp_path):
    budget = feasibility.load_budget(write_budget(tmp_path, {"side_quests": 5}))
    rows = feasibility.report(feasibility.count([ws.root])[0], budget)
    assert rows[0] == {"category": "side_quests", "authored": 0, "planned": 0, "target": 5, "authored_pct": 0,
                       "status": "short", "gap": 5}


@pytest.mark.parametrize("targets,fmt", [({"maps": -1}, "herencia.budget"), ({"maps": 1.5}, "herencia.budget"),
                                         ({"maps": 1}, "other")])
def test_bad_budget(tmp_path, targets, fmt):
    with pytest.raises(ValueError):
        feasibility.load_budget(write_budget(tmp_path, targets, fmt))


def test_output_never_names_ids(ws, tmp_path, capsys):
    ws.edit("manifest.json", lambda d: d.update(visibility="sealed", classification="canonical"))
    assert feasibility.main([str(ws.root), "--budget", str(write_budget(tmp_path, {"maps": 3}))]) == 0
    text = capsys.readouterr().out
    assert "maps" in text and "tst." not in text and "tst_core" not in text
    assert feasibility.main([str(ws.root), "--json"]) == 0
    assert "tst." not in capsys.readouterr().out
