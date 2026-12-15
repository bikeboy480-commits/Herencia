import datetime as dt
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("board_server", ROOT / "tools/board/server.py")
srv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srv)
TODAY = dt.date(2026, 12, 15)


def board(cards_you, done=()):
    return {"updated": "x", "columns": [
        {"key": "you", "title": "Your move", "cards": cards_you},
        {"key": "done", "title": "Done lately", "cards": list(done)}]}


def test_card_moves_to_done_when_all_prs_merged():
    b = board([{"tag": "Engine", "title": "A", "pick": "Merge.", "prs": [["engine", 87]]}])
    m = srv.assemble(b, {("engine", 87): {"state": "closed", "merged_at": "2026-12-15T01:00:00Z"}}, [], TODAY)
    assert m["columns"][0]["cards"] == []
    d = m["columns"][1]["cards"][0]
    assert d["title"] == "A" and d["auto"] == "merged" and "pick" not in d
    assert d["links"][0] == ["Engine PR 87", "https://github.com/bikeboy480-commits/Herencia/pull/87"]


def test_card_stays_until_every_pr_merged():
    b = board([{"tag": "S", "title": "A", "prs": [["engine", 1], ["content", 2]]}])
    st = {("engine", 1): {"state": "closed", "merged_at": "2026-12-15T00:00:00Z"}, ("content", 2): {"state": "open", "merged_at": None}}
    m = srv.assemble(b, st, [], TODAY)
    assert [c["title"] for c in m["columns"][0]["cards"]] == ["A"]


def test_closed_unmerged_is_flagged():
    b = board([{"tag": "S", "title": "A", "prs": [["content", 2]]}])
    m = srv.assemble(b, {("content", 2): {"state": "closed", "merged_at": None}}, [], TODAY)
    assert "flag" in m["columns"][0]["cards"][0]


def test_recent_merges_added_once_and_old_dropped():
    b = board([{"tag": "S", "title": "A", "prs": [["engine", 5]]}], done=[{"tag": "E", "title": "old", "date": "2026-11-01"}])
    recent = [{"repo": "engine", "n": 5, "title": "PR five", "merged_at": "2026-12-14T00:00:00Z"},
              {"repo": "content", "n": 9, "title": "PR nine", "merged_at": "2026-12-13T00:00:00Z"}]
    st = {("engine", 5): {"state": "closed", "merged_at": "2026-12-14T00:00:00Z"}}
    titles = [c["title"] for c in srv.assemble(b, st, recent, TODAY)["columns"][1]["cards"]]
    assert titles == ["A", "PR nine"]


def test_shipped_board_json_is_valid():
    b = json.loads((ROOT / "status/board.json").read_text(encoding="utf-8"))
    keys = [c["key"] for c in b["columns"]]
    assert keys == ["you", "claude", "chat", "done"]
    for col in b["columns"]:
        for c in col["cards"]:
            assert c["tag"] and c["title"]
            for r, n in c.get("prs", []):
                assert r in srv.REPOS and int(n) > 0
            for label, url in c.get("links", []):
                assert url.startswith("https://")
