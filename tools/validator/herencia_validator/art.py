"""Art asset checks. The contract they enforce is docs/art-asset-contract.md.

Reports carry codes, IDs, frame and cell coordinates and counts only. Pixel colors are not
printed. Needs Pillow.
"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

from PIL import Image

from . import density
from .model import Local

CHARACTER_FRAME = (48, 64)
CHARACTER_ANCHOR = (24, 60)
CHARACTER_HEIGHT = (40, 48)
CHILD_HEIGHT = (28, 39)
SHORT_HEIGHT = (32, 40)
BUILD_HEIGHT = {"child": CHILD_HEIGHT, "short": SHORT_HEIGHT}
CHARACTER_REQUIRED = ("idle", "walk")
DIRECTIONS = ("down", "left", "right", "up")
# Optional diagonal facings (D-067): all four or none, per animation.
DIAGONALS = ("down_left", "down_right", "up_left", "up_right")
TILE = 32
MAX_IMAGE = 2048
PALETTE_SIZE = 48
EXTRA_PALETTE_MAX = 64  # cast palette and other added palettes (docs/art-production-workflow.md)

ASSET_PATH_RE = re.compile(
    r"^assets/((sprites|tilesets|portraits|guide|ui|fx|painted)/([a-z0-9_]+/)*[a-z0-9_]+\.png"
    r"|audio/(voice|sfx|music|ambience)/([a-z0-9_]+/)*[a-z0-9_]+\.(ogg|wav))$")
BINARY_ALPHA = {"sprites", "tilesets"}
DEFAULT_PALETTE_SCOPE = ("sprites", "tilesets")
SPRITE_FOLDERS = {"character": "characters", "creature": "creatures", "prop": "props", "effect": "effects"}
GROUND_LAYERS = {"ground"}
PNG_SIG = b"\x89PNG\r\n\x1a\n"


class PaletteError(ValueError):
    pass


def load_palette(path: Path, size: int | None = PALETTE_SIZE):
    """Return (rgb set, scope tuple). Raises PaletteError with a spoiler-free reason.

    size: exact colour count (the master palette), or None for an added palette of 2 to
    EXTRA_PALETTE_MAX colours (the game-wide cast palette)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise PaletteError("palette file is not readable JSON")
    if not isinstance(data, dict) or data.get("format") != "herencia.palette":
        raise PaletteError("palette format must be herencia.palette")
    colors = data.get("colors")
    if size is not None and (not isinstance(colors, list) or len(colors) != size):
        raise PaletteError(f"palette must list exactly {size} colors")
    if size is None and (not isinstance(colors, list) or not 2 <= len(colors) <= EXTRA_PALETTE_MAX):
        raise PaletteError(f"palette must list 2 to {EXTRA_PALETTE_MAX} colors")
    out = set()
    for c in colors:
        if not isinstance(c, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            raise PaletteError("palette colors must be #rrggbb strings")
        out.add(tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
    if len(out) != len(colors):
        raise PaletteError("palette colors must be unique")
    scope = data.get("applies_to", list(DEFAULT_PALETTE_SCOPE))
    if not isinstance(scope, list) or not all(isinstance(s, str) for s in scope):
        raise PaletteError("palette applies_to must be a list of asset categories")
    return out, tuple(scope)


def png_header_problem(path: Path) -> str | None:
    """Contract: 8-bit RGBA (color type 6) or indexed (color type 3) PNG."""
    try:
        head = path.read_bytes()[:33]
    except OSError:
        return "file is not readable"
    if len(head) < 33 or head[:8] != PNG_SIG or head[12:16] != b"IHDR":
        return "file is not a PNG"
    depth, ctype = head[24], head[25]
    if ctype == 6 and depth == 8:
        return None
    if ctype == 3 and depth in (1, 2, 4, 8):
        return None
    return "PNG must be 8-bit RGBA or indexed color"


def _alpha_bbox(img, box):
    return img.crop(box).getchannel("A").getbbox()


def _fully_opaque(img, box):
    return img.crop(box).getchannel("A").getextrema()[0] == 255


class ArtChecker:
    def __init__(self, validator, palette, palette_scope, extra=()):
        """palette/palette_scope: the master palette. extra: added (rgb set, scope) palettes.
        An image passes when all its colours lie inside ONE palette whose scope covers it, so
        sprites may use Herencia-48 or the cast palette, but not a mix of both."""
        self.v = validator
        self.palette = palette
        self.palette_scope = set(palette_scope or ())
        self.palettes = ([(palette, self.palette_scope)] if palette is not None else []) + \
            [(cols, set(scope)) for cols, scope in extra]
        self._images: dict[Path, object] = {}
        self.stats: dict[str, dict] = {}

    # ------------------------------------------------------------------ images
    def image(self, pack, rel):
        path = pack.path / rel
        if path not in self._images:
            img = None
            if path.is_file() and png_header_problem(path) is None:
                try:
                    with Image.open(path) as im:
                        img = im.convert("RGBA")
                except (OSError, ValueError):
                    img = None
            self._images[path] = img
        return self._images[path]

    # ------------------------------------------------------------------ sprites
    def check_sprite(self, s, ctx, ptr):
        err, warn = self.v.err, self.v.warn
        cls = s["class"]
        fw, fh = s["frame_size"]
        ax, ay = s["anchor"]
        anims = s["animations"]
        folder = SPRITE_FOLDERS[cls]
        if not s["image"].startswith(f"assets/sprites/{folder}/"):
            err("E_ASSET_PATH", ctx, ptr + "/image", "{cls} sprite images belong in assets/sprites/{folder}/",
                cls=cls, folder=folder)
        if cls == "character":
            if (fw, fh) != CHARACTER_FRAME:
                err("E_SPRITE_CONTRACT", ctx, ptr + "/frame_size", "character frame must be {w}x{h}",
                    w=CHARACTER_FRAME[0], h=CHARACTER_FRAME[1])
            if (ax, ay) != CHARACTER_ANCHOR:
                err("E_SPRITE_CONTRACT", ctx, ptr + "/anchor", "character anchor must be [{x}, {y}]",
                    x=CHARACTER_ANCHOR[0], y=CHARACTER_ANCHOR[1])
            for name in CHARACTER_REQUIRED:
                if name not in anims:
                    err("E_SPRITE_CONTRACT", ctx, ptr + "/animations", "character needs animation {loc}",
                        loc=Local(name))
        if not (0 <= ax <= fw and 0 <= ay <= fh):
            err("E_SPRITE_FOOTPRINT", ctx, ptr + "/anchor", "anchor is outside the frame")
        fp = s.get("footprint")
        if fp and not (ax + fp["x"] >= 0 and ay + fp["y"] >= 0
                       and ax + fp["x"] + fp["w"] <= fw and ay + fp["y"] + fp["h"] <= fh):
            err("E_SPRITE_FOOTPRINT", ctx, ptr + "/footprint", "footprint extends outside the frame")

        for name, a in anims.items():
            ap = f"{ptr}/animations/{name}"
            rows = a.get("rows", {})
            mirror = a.get("mirror", {})
            for d, src in mirror.items():
                if d in rows or d == src or src not in rows:
                    err("E_SPRITE_CONTRACT", ctx, f"{ap}/mirror/{d}",
                        "mirrored direction must be absent from rows and copy a direction that has a row")
            if cls == "character" and name in CHARACTER_REQUIRED:
                missing = [d for d in DIRECTIONS if d not in rows and d not in mirror]
                if "row" in a:
                    err("E_SPRITE_CONTRACT", ctx, ap, "animation {loc} must be directional", loc=Local(name))
                elif missing:
                    err("E_SPRITE_CONTRACT", ctx, ap, "animation {loc} is missing directions: {dirs}",
                        loc=Local(name), dirs=", ".join(missing))
            have_diag = [d for d in DIAGONALS if d in rows or d in mirror]
            if have_diag and len(have_diag) < len(DIAGONALS):
                err("E_SPRITE_CONTRACT", ctx, ap, "animation {loc} has some diagonal directions but not all: "
                    "missing {dirs}", loc=Local(name),
                    dirs=", ".join(d for d in DIAGONALS if d not in have_diag))

        img = self.image(ctx.pack, s["image"])
        if img is None:
            return
        w, h = img.size
        if w % fw or h % fh:
            err("E_SPRITE_SHEET_SIZE", ctx, ptr + "/image", "sheet size is not a whole number of {fw}x{fh} frames",
                fw=fw, fh=fh)
            return
        cols, nrows = w // fw, h // fh
        k = density.block_scale(img)
        if density.scaled(k):
            err("E_SPRITE_DENSITY", ctx, ptr + "/image", "sheet is drawn in {kx}x{ky} blocks: it was scaled up "
                "(mixels); frames are drawn at 1x", kx=k[0], ky=k[1])
        empty_seen = set()
        for name, a in anims.items():
            ap = f"{ptr}/animations/{name}"
            sheet_rows = [("row", a["row"])] if "row" in a else [(f"rows/{d}", r) for d, r in a["rows"].items()]
            for where, r in sheet_rows:
                if r >= nrows:
                    err("E_SPRITE_FRAME_RANGE", ctx, f"{ap}/{where}", "row {r} is outside the sheet ({n} rows)",
                        r=r, n=nrows)
                    continue
                for i, c in enumerate(a["sequence"]):
                    if c >= cols:
                        err("E_SPRITE_FRAME_RANGE", ctx, f"{ap}/sequence/{i}",
                            "column {c} is outside the sheet ({n} columns)", c=c, n=cols)
                        continue
                    box = (c * fw, r * fh, (c + 1) * fw, (r + 1) * fh)
                    bbox = _alpha_bbox(img, box)
                    if bbox is None:
                        if (r, c) not in empty_seen:
                            empty_seen.add((r, c))
                            err("E_SPRITE_EMPTY_FRAME", ctx, f"{ap}/sequence/{i}",
                                "frame at row {r} column {c} is empty", r=r, c=c)
                        continue
                    if name == "idle" and cls in ("character", "creature") and bbox[3] != ay:
                        warn("W_SPRITE_BASELINE", ctx, f"{ap}/{where}",
                             "idle frame at row {r} column {c}: lowest opaque row is {got}, expected {want}",
                             r=r, c=c, got=bbox[3] - 1, want=ay - 1)
                    if name == "idle" and cls == "character" and where == "rows/down":
                        height = bbox[3] - bbox[1]
                        lo, hi = BUILD_HEIGHT.get(s.get("build"), CHARACTER_HEIGHT)
                        if not lo <= height <= hi:
                            warn("W_SPRITE_HEIGHT", ctx, f"{ap}/{where}",
                                 "visible character height is {got} px, expected {lo} to {hi}",
                                 got=height, lo=lo, hi=hi)

    # ------------------------------------------------------------------ tilesets
    def check_tileset(self, t, ctx, ptr):
        err = self.v.err
        terrains = set(t.get("terrains", []))
        seen = set()
        regions = []  # (owner_ptr, label, cells, layer, boxes)
        for i, b in enumerate(t.get("blocks", [])):
            bp = f"{ptr}/blocks/{i}"
            if b["id"] in seen:
                err("E_LOCAL_DUPLICATE", ctx, bp + "/id", "block or tile {loc} is defined twice", loc=Local(b["id"]))
            seen.add(b["id"])
            for side in ("lower", "upper"):
                if b[side] not in terrains:
                    err("E_LOCAL_MISSING", ctx, f"{bp}/{side}", "terrain {loc} is not declared", loc=Local(b[side]))
            if b["lower"] == b["upper"]:
                err("E_TILESET_TERRAIN", ctx, bp, "block lower and upper terrains must differ")
            ox, oy = b["origin"]
            cells = [(ox + m % 4, oy + m // 4) for m in range(16)]
            regions.append((bp, b["id"], cells, b["layer"], [(c, 1, 1) for c in cells]))
        for i, tl in enumerate(t.get("tiles", [])):
            tp = f"{ptr}/tiles/{i}"
            if tl["id"] in seen:
                err("E_LOCAL_DUPLICATE", ctx, tp + "/id", "block or tile {loc} is defined twice", loc=Local(tl["id"]))
            seen.add(tl["id"])
            cw, ch = tl.get("size", [1, 1])
            frames = tl.get("animation", {}).get("frames", 1)
            ox, oy = tl["origin"]
            if "terrain" in tl:
                if tl["terrain"] not in terrains:
                    err("E_LOCAL_MISSING", ctx, tp + "/terrain", "terrain {loc} is not declared", loc=Local(tl["terrain"]))
                if tl["layer"] != "ground" or (cw, ch) != (1, 1):
                    err("E_TILESET_TERRAIN", ctx, tp, "terrain variant tiles must be 1x1 on the ground layer")
            for j, r in enumerate(tl.get("collision", [])):
                if r["x"] < 0 or r["y"] < 0 or r["x"] + r["w"] > cw * TILE or r["y"] + r["h"] > ch * TILE:
                    err("E_TILE_COLLISION", ctx, f"{tp}/collision/{j}", "collision rectangle extends outside the tile")
            boxes = [((ox + f * cw, oy), cw, ch) for f in range(frames)]
            cells = [(x + dx, y + dy) for (x, y), _, _ in boxes for dx in range(cw) for dy in range(ch)]
            regions.append((tp, tl["id"], cells, tl["layer"], boxes))

        img = self.image(ctx.pack, t["image"])
        if img is None:
            return
        w, h = img.size
        if w % TILE or h % TILE:
            err("E_TILESET_GRID", ctx, ptr + "/image", "atlas size must be a multiple of {t} px", t=TILE)
            return
        cols, rows = w // TILE, h // TILE
        owner = {}
        reported = set()
        for rp, label, cells, layer, boxes in regions:
            out = [c for c in cells if not (c[0] < cols and c[1] < rows)]
            if out:
                err("E_TILESET_BOUNDS", ctx, rp, "{loc} extends outside the atlas ({n} cells)", loc=Local(label),
                    n=len(out))
                continue
            for c in cells:
                if c in owner and (owner[c], label) not in reported:
                    reported.add((owner[c], label))
                    err("E_TILESET_OVERLAP", ctx, rp, "{loc} overlaps {other} at cell [{x}, {y}]", loc=Local(label),
                        other=Local(owner[c]), x=c[0], y=c[1])
                owner.setdefault(c, label)
            for (x, y), cw, ch in boxes:
                box = (x * TILE, y * TILE, (x + cw) * TILE, (y + ch) * TILE)
                if _alpha_bbox(img, box) is None:
                    err("E_TILE_EMPTY", ctx, rp, "{loc} region at cell [{x}, {y}] is empty", loc=Local(label), x=x, y=y)
                elif layer in GROUND_LAYERS and not _fully_opaque(img, box):
                    err("E_TILE_NOT_OPAQUE", ctx, rp, "ground tile {loc} at cell [{x}, {y}] has transparent pixels",
                        loc=Local(label), x=x, y=y)

    # ------------------------------------------------------------------ files
    # The painted prop library (tools/placer/placer.py LIBRARY) holds spares for hand placement in the Placer,
    # so a library prop that no document uses yet is not a stray asset.
    LIBRARY_PREFIX = "assets/painted/props/"
    # Dialogue voices are found by string key (game/scripts/language/voice_lines.gd), not referenced by a
    # document; semantic._check_voice_keys checks each names a real string.
    VOICE_PREFIX = "assets/audio/voice/"

    def check_files(self, pack, referenced: set[str], warn_unused: bool = True):
        err, warn = self.v.err, self.v.warn
        images = audio = 0
        for rel in pack.asset_files:
            if not ASSET_PATH_RE.match(rel):
                err("E_ASSET_PATH", pack, "", "asset path or name breaks the naming convention", file=rel)
                continue
            category = rel.split("/")[1]
            if rel.endswith(".png"):
                images += 1
                problem = png_header_problem(pack.path / rel)
                img = None if problem else self.image(pack, rel)
                if problem or img is None:
                    err("E_IMAGE_FORMAT", pack, "", problem or "PNG could not be decoded", file=rel)
                else:
                    self._check_pixels(pack, rel, category, img)
            else:
                audio += 1
            if warn_unused and rel not in referenced and not rel.startswith((self.LIBRARY_PREFIX, self.VOICE_PREFIX)):
                warn("W_ASSET_UNUSED", pack, "", "asset is not referenced by any document", file=rel)
        self.stats[pack.id] = {"images": images, "audio": audio}

    def _check_pixels(self, pack, rel, category, img):
        err = self.v.err
        w, h = img.size
        if w > MAX_IMAGE or h > MAX_IMAGE:
            err("E_IMAGE_SIZE", pack, "", "image is larger than {m}x{m}", file=rel, m=MAX_IMAGE)
        if category in BINARY_ALPHA:
            hist = img.getchannel("A").histogram()
            partial = sum(hist[1:255])
            if partial:
                err("E_IMAGE_ALPHA", pack, "", "{n} pixels are partly transparent; alpha must be 0 or 255",
                    file=rel, n=partial)
        scoped = [cols for cols, scope in self.palettes if category in scope]
        if scoped:
            colors = img.getcolors(maxcolors=w * h) or []
            used = {c[:3] for _, c in colors if c[3] > 0}
            off = min((used - cols for cols in scoped), key=len)
            if off:
                n = sum(cnt for cnt, c in colors if c[3] > 0 and c[:3] in off)
                err("E_IMAGE_PALETTE", pack, "", "{k} colors ({n} pixels) are outside the master palette",
                    file=rel, k=len(off), n=n)

