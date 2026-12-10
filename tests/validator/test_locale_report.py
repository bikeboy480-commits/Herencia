"""tools/locale_report.py (D-051 locale audit): reachability through calls, mixed flag, hashing."""
import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "tools" / "locale_report.py"


def _pack(tmp: Path, visibility: str = "public") -> Path:
    d = tmp / "p"
    (d / "dialogue").mkdir(parents=True)
    (d / "maps").mkdir()
    (d / "manifest.json").write_text(json.dumps({"format": "herencia.pack", "id": "p", "namespace": "lr",
        "version": "0.1.0", "schema_version": "0.1", "classification": "canonical", "visibility": visibility}))
    (d / "dialogue" / "a.json").write_text(json.dumps({"kind": "dialogue", "schema_version": "0.1", "dialogues": [
        {"id": "lr.dlg.home", "locale": "en", "start": "c", "nodes": [{"id": "c", "type": "call", "dialogue": "lr.dlg.frag", "next": "e"}, {"id": "e", "type": "end"}]},
        {"id": "lr.dlg.frag", "fragment": True, "start": "e", "nodes": [{"id": "e", "type": "end"}]}]}))
    (d / "maps" / "m.json").write_text(json.dumps({"kind": "maps", "schema_version": "0.1", "maps": [
        {"id": "lr.map.m", "objects": [{"id": "o", "cell": [1, 1], "dialogue": "lr.dlg.home"}]}]}))
    return d


def _run(*args):
    out = subprocess.run([sys.executable, str(TOOL), "--json", *args], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_called_fragment_and_mixed(tmp_path):
    rep = _run(str(_pack(tmp_path)))
    rows = rep[0]["rows"]
    assert rep[0]["en"] == 1 and len(rows) == 2
    frag = [r for r in rows if r["dialogue"] == "lr.dlg.frag"][0]
    assert frag["locale"] == "es-MX" and frag["mixed"] and frag["called_from"] == "lr.dlg.home"


def test_sealed_ids_hashed_unless_reveal(tmp_path):
    d = _pack(tmp_path, "sealed")
    assert all(r["dialogue"].startswith("sealed:") for r in _run(str(d))[0]["rows"])
    assert any(r["dialogue"] == "lr.dlg.home" for r in _run(str(d), "--reveal")[0]["rows"])
