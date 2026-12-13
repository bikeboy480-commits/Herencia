"""Layered section canvases (Matt, 2026-12-13: layers, not one flat painting).

A section's painting is a stack of full-size PNG layers, like layers in Krita or Aseprite. The stack file
names them bottom to top:

    {"size": [2000, 1088], "layers": [
        {"name": "ground", "file": "ground.png"},          # opaque: materials and ground marks
        {"name": "buildings", "file": "buildings.png"},    # transparent outside the facades
        {"name": "objects", "file": "objects.png", "index": "objects.json"}]}

Every fix names the layer it changes; the guard refuses a change anywhere else, so fixing one thing can no
longer paint over another. Commands:

    python tools/art/layers.py compose stack.json out.png
    python tools/art/layers.py guard stack.json --base OLD_DIR [--allow LAYER ...] [--out changes.png]
    python tools/art/layers.py ora stack.json out.ora          # open in Krita or GIMP as layers
    python tools/art/layers.py unora in.ora stack.json         # read edited layers back (same names)

guard compares each layer with the same file in OLD_DIR (a copy of the layer folder before the change). It
prints the changed pixels per layer and exits 1 when a layer that is not allowed changed. --out writes the
composed canvas at 2x with every changed pixel marked, for review. Alpha is 0 or 255 in every layer.
Prints names, counts and boxes only.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image


def load_stack(path):
    path = Path(path)
    stack = json.loads(path.read_text(encoding="utf-8"))
    return stack, path.parent


def layer_images(stack, root):
    w, h = stack["size"]
    out = []
    for layer in stack["layers"]:
        img = Image.open(root / layer["file"]).convert("RGBA")
        if img.size != (w, h):
            raise SystemExit(f"layer {layer['name']} is {img.size[0]}x{img.size[1]}, stack is {w}x{h}")
        out.append((layer["name"], img))
    return out


def compose(stack, root):
    w, h = stack["size"]
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for _, img in layer_images(stack, root):
        canvas.alpha_composite(img)
    return canvas


def soft_alpha(img):
    a = np.asarray(img.getchannel("A"))
    return int(((a > 0) & (a < 255)).sum())


def guard(stack, root, base, allow, out=None):
    """Changed pixels per layer against the same layer files in base. Returns (report rows, failed)."""
    rows, failed = [], False
    changed_any = None
    for layer, img in zip(stack["layers"], (im for _, im in layer_images(stack, root))):
        old_path = Path(base) / layer["file"]
        new = np.asarray(img)
        if not old_path.is_file():
            rows.append((layer["name"], "new layer", None))
            failed |= layer["name"] not in allow
            continue
        old = np.asarray(Image.open(old_path).convert("RGBA"))
        diff = (old != new).any(axis=2) & ~((old[..., 3] == 0) & (new[..., 3] == 0))
        n = int(diff.sum())
        box = None
        if n:
            ys, xs = np.nonzero(diff)
            box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
            changed_any = diff if changed_any is None else (changed_any | diff)
            failed |= layer["name"] not in allow
        rows.append((layer["name"], n, box))
        sa = soft_alpha(img)
        if sa:
            rows.append((layer["name"], f"{sa} px with partial alpha", None))
            failed = True
    if out:
        canvas = compose(stack, root).convert("RGB")
        big = canvas.resize((canvas.width * 2, canvas.height * 2), Image.NEAREST)
        if changed_any is not None:
            a = np.asarray(big).copy()
            m = np.repeat(np.repeat(changed_any, 2, axis=0), 2, axis=1)
            a[m] = (a[m] * 0.35 + np.array([255, 0, 160]) * 0.65).astype(np.uint8)
            big = Image.fromarray(a)
        big.save(out)
    return rows, failed


def write_ora(stack, root, out):
    w, h = stack["size"]
    layers = layer_images(stack, root)
    merged = compose(stack, root)
    xml = [f'<?xml version="1.0" encoding="UTF-8"?>\n<image version="0.0.3" w="{w}" h="{h}">\n<stack>']
    for name, _ in reversed(layers):   # OpenRaster lists the top layer first
        xml.append(f'<layer name="{name}" src="data/{name}.png" x="0" y="0" opacity="1.0" visibility="visible"/>')
    xml.append("</stack>\n</image>\n")

    def png(img):
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()

    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "image/openraster")   # first and stored, as the format asks
        z.writestr("stack.xml", "\n".join(xml), compress_type=zipfile.ZIP_DEFLATED)
        for name, img in layers:
            z.writestr(f"data/{name}.png", png(img), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("mergedimage.png", png(merged), compress_type=zipfile.ZIP_DEFLATED)
        thumb = merged.copy()
        thumb.thumbnail((256, 256))
        z.writestr("Thumbnails/thumbnail.png", png(thumb), compress_type=zipfile.ZIP_DEFLATED)


def read_ora(src, stack, root):
    """Write each layer of an edited .ora back to its file. Layers are matched by name; partial alpha from a
    soft brush is snapped to 0 or 255."""
    names = {layer["name"]: layer["file"] for layer in stack["layers"]}
    done = []
    with zipfile.ZipFile(src) as z:
        import xml.etree.ElementTree as ET
        for el in ET.fromstring(z.read("stack.xml")).iter("layer"):
            name = el.get("name")
            if name not in names:
                continue
            img = Image.open(io.BytesIO(z.read(el.get("src")))).convert("RGBA")
            full = Image.new("RGBA", tuple(stack["size"]), (0, 0, 0, 0))
            full.paste(img, (int(float(el.get("x", 0))), int(float(el.get("y", 0)))))
            a = np.asarray(full).copy()
            a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
            Image.fromarray(a).save(root / names[name])
            done.append(name)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compose"); c.add_argument("stack"); c.add_argument("out")
    g = sub.add_parser("guard"); g.add_argument("stack"); g.add_argument("--base", required=True)
    g.add_argument("--allow", nargs="*", default=[]); g.add_argument("--out")
    o = sub.add_parser("ora"); o.add_argument("stack"); o.add_argument("out")
    u = sub.add_parser("unora"); u.add_argument("ora"); u.add_argument("stack")
    a = ap.parse_args(argv)
    stack, root = load_stack(a.stack)
    if a.cmd == "compose":
        compose(stack, root).save(a.out)
        return 0
    if a.cmd == "guard":
        rows, failed = guard(stack, root, a.base, set(a.allow), a.out)
        for name, n, box in rows:
            print(f"{name}: {n}" + (f" changed px, box {box[0]},{box[1]}-{box[2]},{box[3]}" if box else
                                    (" changed px" if isinstance(n, int) else "")))
        print("guard: " + ("FAILED, a layer outside --allow changed" if failed else "ok"))
        return 1 if failed else 0
    if a.cmd == "ora":
        write_ora(stack, root, a.out)
        return 0
    if a.cmd == "unora":
        print("read back:", ", ".join(read_ora(a.ora, stack, root)) or "no matching layers")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
