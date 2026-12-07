"""Build content assembly and APK verification: sealed packs never ship (D-022)."""
import json
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import build_content  # noqa: E402
import verify_apk  # noqa: E402

PDP = ROOT / "content" / "pueblo_de_pruebas"


def _pack(root: Path, name: str, visibility="public", classification="noncanonical") -> Path:
    shutil.copytree(PDP, root / name)
    m = json.loads((root / name / "manifest.json").read_text())
    m["visibility"] = visibility
    m["classification"] = classification
    (root / name / "manifest.json").write_text(json.dumps(m))
    return root / name


def test_assemble_copies_only_profile_packs(tmp_path):
    src = tmp_path / "src"
    _pack(src, "pueblo_de_pruebas")
    (src / "pueblo_de_pruebas" / "assets" / "tilesets" / "village.png.import").write_text("x")
    out = tmp_path / "out"
    m = build_content.assemble(["pueblo_de_pruebas"], [src], out)
    assert [p["id"] for p in m["packs"]] == ["pueblo_de_pruebas"]
    assert (out / "BUILD_MANIFEST.json").is_file()
    assert not list(out.rglob("*.import"))
    build_content.check_report(build_content.validate(out), ["pueblo_de_pruebas"])


def test_profile_naming_a_sealed_pack_fails(tmp_path):
    src = tmp_path / "src"
    p = _pack(src, "pueblo_de_pruebas", visibility="sealed", classification="canonical")
    with pytest.raises(build_content.BuildError, match="sealed"):
        build_content.assemble(["pueblo_de_pruebas"], [src], tmp_path / "out")
    assert not (tmp_path / "out").exists()
    assert p.exists()


def test_missing_pack_fails(tmp_path):
    with pytest.raises(build_content.BuildError, match="missing"):
        build_content.assemble(["nope"], [tmp_path], tmp_path / "out")


def test_android_profile_has_no_sealed_pack():
    found = build_content.find_packs(build_content.DEFAULT_ROOTS)
    for pid in build_content.PROFILES["android_test"]:
        if pid in found:
            assert not build_content.is_sealed(build_content.read_manifest(found[pid]))


def _apk(tmp_path: Path, packs: dict[str, Path], manifest_ids=None, with_imports=True) -> Path:
    apk = tmp_path / "t.apk"
    with zipfile.ZipFile(apk, "w") as z:
        ids = []
        for folder, d in packs.items():
            ids.append(json.loads((d / "manifest.json").read_text())["id"])
            for f in d.rglob("*"):
                if not f.is_file():
                    continue
                rel = f.relative_to(d).as_posix()
                name = "assets/content/%s/%s" % (folder, rel)
                if f.suffix == ".png":
                    if with_imports:
                        z.writestr(name + ".import", "[remap]")
                    continue
                z.write(f, name)
        z.writestr("assets/content/BUILD_MANIFEST.json",
                   json.dumps({"packs": [{"id": i} for i in (manifest_ids or ids)]}))
    return apk


def test_verify_apk_passes_public_build(tmp_path):
    p = _pack(tmp_path / "src", "pueblo_de_pruebas")
    r = verify_apk.verify(_apk(tmp_path, {"pueblo_de_pruebas": p}))
    assert r["packs"] == ["pueblo_de_pruebas"]


def test_verify_apk_rejects_sealed_pack(tmp_path):
    p = _pack(tmp_path / "src", "pueblo_de_pruebas", visibility="sealed", classification="canonical")
    with pytest.raises(verify_apk.ApkError, match="sealed"):
        verify_apk.verify(_apk(tmp_path, {"x": p}))


def test_verify_apk_rejects_pack_not_in_build_manifest(tmp_path):
    p = _pack(tmp_path / "src", "pueblo_de_pruebas")
    with pytest.raises(verify_apk.ApkError, match="differ"):
        verify_apk.verify(_apk(tmp_path, {"pueblo_de_pruebas": p}, manifest_ids=["other"]))


def test_verify_apk_rejects_missing_images(tmp_path):
    p = _pack(tmp_path / "src", "pueblo_de_pruebas")
    with pytest.raises(verify_apk.ApkError, match="W_ASSET_MISSING"):
        verify_apk.verify(_apk(tmp_path, {"pueblo_de_pruebas": p}, with_imports=False))


# Art review profile (D-027): named sealed packs may ship, only as art.

def _art_pack(root: Path, name: str, pid: str = "field_01", extra: str = "") -> Path:
    d = root / name
    (d / "sprites").mkdir(parents=True)
    shutil.copytree(PDP / "assets" / "sprites", d / "assets" / "sprites")
    shutil.copy2(PDP / "sprites" / "inhabitants.json", d / "sprites" / "inhabitants.json")
    m = json.loads((PDP / "manifest.json").read_text())
    m.update({"id": pid, "visibility": "sealed", "classification": "canonical"})
    (d / "manifest.json").write_text(json.dumps(m))
    if extra:
        (d / extra).parent.mkdir(parents=True, exist_ok=True)
        (d / extra).write_text("{}")
    return d


def test_art_review_profile_ships_sealed_art_only_pack(tmp_path):
    src = tmp_path / "src"
    _art_pack(src, "field_01")
    out = tmp_path / "out"
    m = build_content.assemble(["field_01"], [src], out, {"field_01"})
    assert m["sealed_art_review"] == ["field_01"]
    build_content.check_report(build_content.validate(out), ["field_01"], sealed_count=1)


def test_art_review_refuses_sealed_pack_with_story_files(tmp_path):
    src = tmp_path / "src"
    _art_pack(src, "field_01", extra="dialogue/d.json")
    with pytest.raises(build_content.BuildError, match="not art only"):
        build_content.assemble(["field_01"], [src], tmp_path / "out", {"field_01"})
    assert not (tmp_path / "out").exists()


def test_sealed_pack_not_on_review_list_still_fails(tmp_path):
    src = tmp_path / "src"
    _art_pack(src, "other", pid="other")
    with pytest.raises(build_content.BuildError, match="never built"):
        build_content.assemble(["other"], [src], tmp_path / "out", {"field_01"})


def test_check_report_counts_sealed_packs(tmp_path):
    src = tmp_path / "src"
    _art_pack(src, "field_01")
    out = tmp_path / "out"
    build_content.assemble(["field_01"], [src], out, {"field_01"})
    with pytest.raises(build_content.BuildError, match="sealed"):
        build_content.check_report(build_content.validate(out), ["field_01"])


def test_android_test_profile_unchanged():
    assert build_content.PROFILES["android_test"] == ["pueblo_de_pruebas", "core_art"]
    assert "android_test" not in build_content.SEALED_ART_REVIEW


def test_verify_apk_art_review_accepts_art_only_sealed_pack(tmp_path):
    a = _art_pack(tmp_path / "src", "field_01")
    apk = _apk(tmp_path, {"field_01": a})
    with pytest.raises(verify_apk.ApkError, match="sealed"):
        verify_apk.verify(apk)  # default profile android_test
    r = verify_apk.verify(apk, "android_art_review")
    assert r["sealed"] == 1


def test_verify_apk_art_review_rejects_sealed_story_files(tmp_path):
    a = _art_pack(tmp_path / "src", "field_01", extra="dialogue/d.json")
    with pytest.raises(verify_apk.ApkError, match="not art only"):
        verify_apk.verify(_apk(tmp_path, {"field_01": a}), "android_art_review")
