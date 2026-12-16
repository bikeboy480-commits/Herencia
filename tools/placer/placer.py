"""Hand placement of painted-section pieces from the Godot editor (docs/tools/placer.md).

    python tools/placer/placer.py sections
    python tools/placer/placer.py list <section>
    python tools/placer/placer.py save <section> <moves.json>

tools/placer/sections.json names, per section, the canvas to show and the source files that hold
movable things (props, lights, building pieces). Each movable thing is an object with an "id" and
an "at" ([x, y] in section pixels; for art, the bottom centre of its opaque box, as the game places
props). `list` prints what the editor needs as JSON. `save` makes the source files match the scene:
new "at" values, copies made with Ctrl+D (new items with fresh ids) and deleted things; then it runs the section's build scripts, then the validator.
If the validator finds errors that were not there before the save, every file the save touched is
put back and the exit code is 1, so a bad move never stays in the game data.
"""
from __future__ import annotations

import copy
import io
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
SECTIONS = Path(__file__).resolve().parent / "sections.json"
# Library art that "Add from library" offers on every section with an "add" entry.
LIBRARY = ["content/village_greybox/assets/painted/props"]


def sections() -> dict:
    """Sections whose files are in this checkout (a section another branch adds stays hidden until merged)."""
    every = json.loads(SECTIONS.read_text(encoding="utf-8"))
    return {k: v for k, v in every.items()
            if (REPO / v["canvas"]).exists() and all((REPO / s["file"]).exists() for s in v["sources"])}


def _items_of(doc, path: str) -> list:
    node = doc
    for key in [k for k in path.split(".") if k]:
        node = node[key]
    return node


def _offset(image: Path, flip: bool, anchor: str = "opaque") -> list[int]:
    """Sprite offset that puts the art's base at the node position, the way its builder reads "at":
    "opaque" = bottom centre of the opaque box (game props), "image" = the whole image's bottom
    centre, x - (width - 1) // 2 (main street pieces)."""
    with Image.open(image) as im:
        if anchor == "image":
            return [-((im.width - 1) // 2), -im.height]
        box = im.convert("RGBA").getchannel("A").getbbox() or (0, 0, im.width, im.height)
        width = im.width
    cx = box[0] + (box[2] - box[0]) / 2.0
    if flip:
        cx = width - cx
    return [-int(cx // 1), -box[3]]


def list_section(name: str) -> dict:
    sec = sections()[name]
    out = {"section": name, "title": sec.get("title", name), "repo": str(REPO), "items": []}
    for key in ("canvas", "overhead", "walk"):
        if sec.get(key) and (REPO / sec[key]).exists():
            out[key] = str(REPO / sec[key])
    for si, src in enumerate(sec["sources"]):
        doc = json.loads((REPO / src["file"]).read_text(encoding="utf-8"))
        for item in _items_of(doc, src.get("list", "")):
            entry = {"id": item["id"], "source": si, "kind": item.get("kind", src.get("kind", "prop")),
                     "at": [int(item["at"][0]), int(item["at"][1])]}
            if "image" in item:
                image = REPO / src.get("image_root", "") / item["image"]
                entry["image"] = str(image)
                entry["offset"] = _offset(image, bool(item.get("flip", False)), src.get("anchor", "opaque"))
                entry["flip"] = bool(item.get("flip", False))
                if item.get("shadow"):
                    # a shadow mask has the same box as its image, so it moves with the same offset
                    entry["shadow"] = str(REPO / src.get("image_root", "") / item["shadow"])
                    dx, dy = item.get("shadow_offset", [0, 0])
                    entry["shadow_offset"] = [entry["offset"][0] + dx, entry["offset"][1] + dy]
                if item.get("layer") == "overhead":
                    entry["overhead"] = True
            out["items"].append(entry)
    if "add" in sec:
        src = sec["sources"][int(sec["add"].get("source", 0))]
        out["library"] = [{"name": p.stem, "image": str(p),
                           "offset": _offset(p, False, src.get("anchor", "opaque"))}
                          for d in LIBRARY for p in sorted((REPO / d).glob("*.png"))]
    return out


def _new_item(sec: dict, items: list, image: str, used: set, name: str, at) -> dict:
    """A thing added from the library: a copy of the first item that already uses the same art (so it
    keeps that item's owner, purpose and anchor), else the section's "add" defaults."""
    add = sec["add"]
    src = sec["sources"][int(add.get("source", 0))]
    path = Path(image).resolve()
    root = (REPO / src.get("image_root", "")).resolve()
    rel = path.relative_to(root).as_posix()
    same = next((i for i in items if i.get("image") == rel), None)
    new = copy.deepcopy(same) if same is not None else dict(add.get("defaults", {}))
    new["id"] = _fresh_id(name, path.stem, used)
    new["image"] = rel
    new["at"] = [int(round(at[0])), int(round(at[1]))]
    return {"id": new.pop("id"), **new}


def dump_like(text: str, doc) -> str:
    """Writes `doc` in the file's own style: indent 1, number pairs on one line when the file does that."""
    out = json.dumps(doc, indent=1, ensure_ascii=False)
    if re.search(r"\[-?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?\]", text):
        out = re.sub(r"\[\s+(-?\d+(?:\.\d+)?),\s+(-?\d+(?:\.\d+)?)\s+\]", r"[\1, \2]", out)
    return out + "\n"


def apply_moves(name: str, moves: dict) -> list[str]:
    """Writes moved "at" values into the source files. Returns the ids that moved."""
    sec = sections()[name]
    moved = []
    for si, src in enumerate(sec["sources"]):
        path = REPO / src["file"]
        text = path.read_text(encoding="utf-8")
        doc = json.loads(text)
        changed = False
        for item in _items_of(doc, src.get("list", "")):
            key = f"{si}:{item['id']}"
            if key not in moves:
                continue
            at = [int(round(moves[key][0])), int(round(moves[key][1]))]
            if list(item["at"]) != at:
                item["at"] = at
                moved.append(str(item["id"]))
                changed = True
        if changed:
            path.write_text(dump_like(text, doc), encoding="utf-8")
    return moved


def _git_files() -> dict[str, bytes]:
    """Every file under content/ and art/painted/ with its bytes, to put back after a failed save."""
    keep = {}
    for root in ("content", "art/painted"):
        for p in (REPO / root).rglob("*"):
            if p.is_file() and p.suffix in (".json", ".png"):
                keep[str(p)] = p.read_bytes()
    return keep


def _restore(before: dict[str, bytes]) -> None:
    for root in ("content", "art/painted"):
        for p in (REPO / root).rglob("*"):
            if p.is_file() and p.suffix in (".json", ".png") and str(p) not in before:
                p.unlink()
    for path, data in before.items():
        p = Path(path)
        if not p.exists() or p.read_bytes() != data:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)


def _errors() -> list[str]:
    sys.path.insert(0, str(REPO / "tools" / "validator"))
    from herencia_validator import report
    from herencia_validator.cli import DEFAULT_EXTRA, DEFAULT_PALETTE
    from herencia_validator.semantic import Validator
    result = Validator(REPO / "schemas", DEFAULT_PALETTE, extra_palettes=DEFAULT_EXTRA).run([REPO / "content"])
    issues = report.to_dict(result, redact=True)["issues"]
    return sorted({f"{i['code']} {i['file']}#{i['pointer']}: {i['message']}" for i in issues
                   if i["severity"] == "error"})


def _fresh_id(wanted: str, original: str, used: set) -> str:
    """The node's own name when it makes a good new id (Godot names a copy lamp_2 -> lamp_3), else the
    original's id with the next free number."""
    cand = re.sub(r"[^a-z0-9_]", "_", wanted.lower()).strip("_")
    if cand and cand not in used and re.fullmatch(r"[a-z0-9_]+", cand):
        return cand
    base = re.sub(r"_?\d+$", "", original) or original
    n = 2
    while f"{base}_{n}" in used:
        n += 1
    return f"{base}_{n}"


def apply_scene(name: str, things: list) -> tuple[list, list, list]:
    """Makes the source files match the scene: moves, copies (Ctrl+D in the editor: a node sharing
    another's key becomes a new item copied from it, with a fresh id) and deletions (an item with no
    node left). Returns (moved, added, removed) ids."""
    sec = sections()[name]
    by_key: dict[str, list] = {}
    for t in things:
        by_key.setdefault(str(t["key"]), []).append(t)
    moved, added, removed = [], [], []
    for si, src in enumerate(sec["sources"]):
        path = REPO / src["file"]
        text = path.read_text(encoding="utf-8")
        doc = json.loads(text)
        items = _items_of(doc, src.get("list", ""))
        used = {str(i["id"]) for i in items}
        out = []
        changed = False
        for item in items:
            nodes = by_key.get(f"{si}:{item['id']}", [])
            if not nodes:
                removed.append(str(item["id"]))
                continue
            # the node still named like the item keeps it; any other node with its key is a copy
            keep = next((n for n in nodes if str(n.get("name", "")) == str(item["id"])), nodes[0])
            at = [int(round(keep["at"][0])), int(round(keep["at"][1]))]
            if list(item["at"]) != at:
                item["at"] = at
                moved.append(str(item["id"]))
                changed = True
            out.append(item)
            for n in nodes:
                if n is keep:
                    continue
                new = copy.deepcopy(item)
                new["id"] = _fresh_id(str(n.get("name", "")), str(item["id"]), used)
                used.add(new["id"])
                new["at"] = [int(round(n["at"][0])), int(round(n["at"][1]))]
                out.append(new)
                added.append(f"{new['id']} (copy of {item['id']})")
        if "add" in sec and int(sec["add"].get("source", 0)) == si:
            for n in by_key.get(f"new:{si}", []):
                new = _new_item(sec, items, str(n["image"]), used, str(n.get("name", "")), n["at"])
                used.add(new["id"])
                out.append(new)
                added.append(f"{new['id']} (new {Path(str(n['image'])).stem})")
        # items are changed in place, so compare ids too: a move alone leaves out == items
        if changed or [i["id"] for i in out] != [i["id"] for i in items]:
            items[:] = out
            path.write_text(dump_like(text, doc), encoding="utf-8")
    return moved, added, removed


def save(name: str, moves) -> int:
    sec = sections()[name]
    before = _git_files()
    if isinstance(moves, dict) and "things" in moves:
        moved, added, removed = apply_scene(name, moves["things"])
    else:
        moved, added, removed = apply_moves(name, moves), [], []
    if not (moved or added or removed):
        print("Nothing changed, nothing saved.")
        return 0
    if moved:
        print(f"Moved {len(moved)}: {', '.join(moved)}")
    if added:
        print(f"Added {len(added)}: {', '.join(added)}")
    if removed:
        print(f"Removed {len(removed)}: {', '.join(removed)}")
    for script in sec.get("build", []):
        run = subprocess.run([sys.executable, str(REPO / script)], capture_output=True, text=True, cwd=REPO)
        if run.returncode != 0:
            _restore(before)
            print(f"NOT SAVED: {script} failed, everything was put back.\n{run.stdout}{run.stderr}")
            return 1
        print(run.stdout.strip())
    _keep_same_pixels(before)
    after = _errors()
    if after:
        now = _snapshot_errors_before(before)
        new = [e for e in after if e not in now]
        if new:
            _restore(before)
            print(f"NOT SAVED: the checks found {len(new)} new problem(s); everything was put back.")
            for e in new[:20]:
                print("  " + e)
            return 1
    print("Saved. Checks passed.")
    return 0


def _keep_same_pixels(before: dict[str, bytes]) -> None:
    """A rebuild re-encodes every PNG, and another Pillow or OS writes other bytes for the same
    pixels. Puts the old bytes back where the pixels did not change, so a save only touches what moved."""
    for path, data in before.items():
        p = Path(path)
        if p.suffix != ".png" or not p.exists():
            continue
        new = p.read_bytes()
        if new == data:
            continue
        try:
            with Image.open(p) as a, Image.open(io.BytesIO(data)) as b:
                same = a.mode == b.mode and a.size == b.size and a.tobytes() == b.tobytes()
        except OSError:
            continue
        if same:
            p.write_bytes(data)


def _snapshot_errors_before(before: dict[str, bytes]) -> list[str]:
    """Errors the data had before this save (only worked out when the save shows errors)."""
    current = _git_files()
    _restore(before)
    try:
        return _errors()
    finally:
        _restore(current)


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("sections", "list", "save"):
        print(__doc__)
        return 2
    if argv[0] == "sections":
        print(json.dumps([{"name": k, "title": v.get("title", k)} for k, v in sections().items()]))
        return 0
    if argv[1] not in sections():
        print(f"unknown section {argv[1]}; known: {', '.join(sections())}")
        return 2
    if argv[0] == "list":
        print(json.dumps(list_section(argv[1])))
        return 0
    moves = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    return save(argv[1], moves)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
