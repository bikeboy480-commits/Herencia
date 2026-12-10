"""Art review: quality metrics per asset, rater calibration and a spoiler-safe rating sheet.

    python tools/art_review.py [paths...]            metrics and flags for every sprite and tileset
    python tools/art_review.py --agreement           how closely the raters in ratings.json agree
    python tools/art_review.py --sheet out.html      rating sheet of public assets, for Matt

Sealed packs: IDs are redacted unless --reveal, and sealed assets never appear in a sheet.
Process: docs/art-review.md.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import statistics
import sys
from pathlib import Path

from PIL import Image

from . import loader, quality
from .art import png_header_problem
from .report import _hash

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_RATINGS = REPO_ROOT / "art" / "review" / "ratings.json"
DEFAULT_LOOSE = REPO_ROOT / "art" / "review" / "calibration"
APPROVED = 4  # overall rating at or above which Matt's assets become references
TAGS = ("off_style", "unreadable_1x", "anatomy", "stiff_animation", "broken_animation",
        "inconsistent_frames", "noisy_artifacts", "too_plain", "seams", "standout")
TRUST_BAR = {"min_shared": 10, "within_one": 0.8, "spearman": 0.6}


# ---------------------------------------------------------------------- collection

def _open(path: Path):
    if not path.is_file() or png_header_problem(path):
        return None
    try:
        with Image.open(path) as im:
            return im.convert("RGBA")
    except (OSError, ValueError):
        return None


def collect(paths, loose_dir: Path | None = None):
    """Return [(AssetReport, image, definition)] for sprites, tilesets and loose images."""
    out = []
    for p in loader.discover(paths):
        pack = loader.load_pack(p)
        sealed = pack.sealed
        for doc in pack.documents:
            if doc.kind not in ("sprites", "tilesets") or not isinstance(doc.data, dict):
                continue
            for d in doc.data.get(doc.kind, []):
                if not isinstance(d, dict) or "image" not in d or "id" not in d:
                    continue
                img = _open(pack.path / d["image"])
                if img is None:
                    continue
                try:
                    if doc.kind == "sprites":
                        kind, m = f"sprite:{d.get('class', 'unknown')}", quality.sprite_metrics(img, d)
                    else:
                        kind, m = "tileset", quality.tileset_metrics(img, d)
                except (KeyError, TypeError, ValueError):
                    continue  # malformed definitions are the validator's job
                out.append((quality.AssetReport(d["id"], pack.id, kind, sealed, m), img, d))
    if loose_dir and loose_dir.is_dir():
        for f in sorted(loose_dir.glob("*.png")):
            img = _open(f)
            if img is not None:
                rep = quality.AssetReport(f"file:{f.stem}", None, "loose", False, quality.image_metrics(img))
                out.append((rep, img, None))
    return out


def rating_key(rep, reveal=False) -> str:
    return _hash(rep.asset) if rep.sealed and not reveal else rep.asset


def apply_flags(items, ratings: dict):
    matt = ratings.get("raters", {}).get("matt", {})
    refs = [rep for rep, _, _ in items if matt.get(rating_key(rep), {}).get("overall", 0) >= APPROVED]
    for rep, _, _ in items:
        rep.flags = quality.threshold_flags(rep.metrics) + quality.outlier_flags(rep, refs)
    return refs


# ---------------------------------------------------------------------- ratings

def load_ratings(path: Path) -> dict:
    if not path.is_file():
        return {"format": "herencia.art_ratings", "raters": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != "herencia.art_ratings":
        raise ValueError("ratings file format must be herencia.art_ratings")
    return data


def _ranks(vals):
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2
        i = j + 1
    return ranks


def spearman(a, b):
    if len(a) < 3:
        return None
    ra, rb = _ranks(a), _ranks(b)
    if statistics.pstdev(ra) == 0 or statistics.pstdev(rb) == 0:
        return None
    return round(statistics.correlation(ra, rb), 3)


def agreement(ratings: dict, a="matt", b="claude") -> dict:
    ra, rb = ratings.get("raters", {}).get(a, {}), ratings.get("raters", {}).get(b, {})
    shared = sorted(k for k in ra if k in rb and "overall" in ra[k] and "overall" in rb[k])
    rows = [{"asset": k, a: ra[k]["overall"], b: rb[k]["overall"],
             "diff": rb[k]["overall"] - ra[k]["overall"],
             "tags_only_" + a: sorted(set(ra[k].get("tags", [])) - set(rb[k].get("tags", []))),
             "tags_only_" + b: sorted(set(rb[k].get("tags", [])) - set(ra[k].get("tags", [])))}
            for k in shared]
    n = len(rows)
    va, vb = [r[a] for r in rows], [r[b] for r in rows]
    summary = {
        "shared": n,
        "mean_abs_diff": round(statistics.fmean(abs(r["diff"]) for r in rows), 2) if n else None,
        "exact": round(sum(r["diff"] == 0 for r in rows) / n, 2) if n else None,
        "within_one": round(sum(abs(r["diff"]) <= 1 for r in rows) / n, 2) if n else None,
        "spearman": spearman(va, vb),
        "opposite_calls": sum(1 for r in rows if min(r[a], r[b]) <= 2 and max(r[a], r[b]) >= APPROVED),
    }
    summary["meets_trust_bar"] = bool(
        n >= TRUST_BAR["min_shared"] and summary["within_one"] >= TRUST_BAR["within_one"]
        and (summary["spearman"] or 0) >= TRUST_BAR["spearman"] and summary["opposite_calls"] == 0)
    return {"raters": [a, b], "summary": summary, "rows": rows}


# ---------------------------------------------------------------------- output

def report_dict(items, reveal=False):
    assets = []
    for rep, _, _ in items:
        assets.append({
            "asset": rating_key(rep, reveal),
            "pack": _hash(rep.pack) if rep.sealed and not reveal and rep.pack else rep.pack,
            "kind": rep.kind, "metrics": rep.metrics, "flags": rep.flags})
    return {"assets": assets, "flagged": sum(1 for a in assets if a["flags"])}


def report_text(d, refs) -> str:
    lines = [f"Art review: {len(d['assets'])} assets, {d['flagged']} flagged, {len(refs)} approved references", ""]
    for a in d["assets"]:
        lines.append(f"{a['asset']}  [{a['kind']}]  {'FLAGS: ' + ', '.join(a['flags']) if a['flags'] else 'ok'}")
        lines.append("    " + "  ".join(f"{k}={v}" for k, v in a["metrics"].items()))
    return "\n".join(lines) + "\n"


def agreement_text(g) -> str:
    a, b = g["raters"]
    s = g["summary"]
    lines = [f"Agreement {a} vs {b}: {s['shared']} shared assets"]
    if s["shared"]:
        lines.append(f"  mean |diff| {s['mean_abs_diff']}  exact {s['exact']:.0%}  within one {s['within_one']:.0%}"
                     f"  spearman {s['spearman']}  opposite calls {s['opposite_calls']}")
    bar = TRUST_BAR
    lines.append(f"  trust bar ({bar['min_shared']}+ assets, within one {bar['within_one']:.0%}+, spearman "
                 f"{bar['spearman']}+, no opposite calls): {'MET' if s['meets_trust_bar'] else 'not met'}")
    for r in g["rows"]:
        extra = []
        if r["tags_only_" + a]:
            extra.append(f"only {a}: {', '.join(r['tags_only_' + a])}")
        if r["tags_only_" + b]:
            extra.append(f"only {b}: {', '.join(r['tags_only_' + b])}")
        lines.append(f"  {r['asset']}: {a} {r[a]}  {b} {r[b]}  ({r['diff']:+d})  {'; '.join(extra)}")
    return "\n".join(lines) + "\n"


def _data_uri(img) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def sheet_html(items) -> str:
    entries = []
    for rep, img, d in items:
        if rep.sealed:
            continue  # never show sealed art to Matt
        e = {"id": rep.asset, "kind": rep.kind, "src": _data_uri(img), "w": img.width, "h": img.height}
        if d and rep.kind.startswith("sprite:"):
            e["frame"] = d["frame_size"]
            walk = d.get("animations", {}).get("walk")
            if walk and "rows" in walk:
                e["walk"] = {"rows": walk["rows"], "sequence": walk["sequence"],
                             "ms": walk.get("frame_ms", 133)}
        entries.append(e)
    return SHEET_TEMPLATE.replace("__DATA__", json.dumps(entries)).replace("__TAGS__", json.dumps(TAGS))


SHEET_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Herencia art calibration</title>
<style>
body{font:15px/1.45 system-ui,sans-serif;background:#1d2029;color:#e8e6e1;margin:0;padding:24px 32px}
h1{font-size:22px;margin:0 0 4px}p.lead{color:#b9b6ad;max-width:70ch}
.card{background:#272b36;border-radius:8px;padding:16px;margin:18px 0;display:grid;grid-template-columns:auto minmax(280px,1fr);gap:20px}
.art{display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap}
canvas{image-rendering:pixelated;background:#6f7a5a;border-radius:4px}
.walks{display:grid;grid-template-columns:repeat(2,auto);gap:8px}
.id{font-family:ui-monospace,monospace;color:#9fb3c8}
.scale label{margin-right:10px;cursor:pointer}.tags label{display:inline-block;margin:2px 12px 2px 0;cursor:pointer}
textarea{width:100%;min-height:44px;background:#1d2029;color:inherit;border:1px solid #444;border-radius:4px}
button{font:inherit;padding:8px 16px;border-radius:6px;border:0;background:#d9a441;color:#1d2029;cursor:pointer}
#out{width:100%;min-height:120px;margin-top:10px;font-family:ui-monospace,monospace;font-size:12px}
.bg label{margin-right:10px}
</style></head><body>
<h1>Art calibration</h1>
<p class="lead">Rate each asset on your own taste before you look at anyone else's ratings.
1 reject, 2 needs rework, 3 usable placeholder, 4 ship with polish, 5 ship as is.
Tick what is wrong (or <em>standout</em> for what is great). Ratings save in this browser as you go.
When done, press Copy and paste the result to Claude.</p>
<p class="bg">Background: <label><input type="radio" name="bg" value="#6f7a5a" checked> grass</label>
<label><input type="radio" name="bg" value="#8a6a4a"> dirt</label>
<label><input type="radio" name="bg" value="#2b2f3a"> dark</label>
<label><input type="radio" name="bg" value="#d8d2c4"> light</label></p>
<div id="cards"></div>
<button id="copy">Copy my ratings</button>
<textarea id="out" readonly></textarea>
<script>
const DATA=__DATA__, TAGS=__TAGS__, KEY="herencia-art-ratings", S=3;
let store=null;try{store=window.localStorage;store.getItem(KEY);}catch(e){store=null;}
const saved=JSON.parse((store&&store.getItem(KEY))||"{}");
const save=()=>{if(store)store.setItem(KEY,JSON.stringify(saved));};
const cards=document.getElementById("cards"), anims=[];
for(const e of DATA){
  const r=saved[e.id]||(saved[e.id]={tags:[]});
  const card=document.createElement("div");card.className="card";
  const art=document.createElement("div");art.className="art";
  const img=new Image();img.src=e.src;
  const full=document.createElement("canvas");
  const fs=Math.min(S,Math.max(1,Math.floor(640/e.w)));
  full.width=e.w*fs;full.height=e.h*fs;art.appendChild(full);
  let walks=null;
  if(e.walk){walks=document.createElement("div");walks.className="walks";art.appendChild(walks);}
  img.onload=()=>{
    const draw=()=>{const c=full.getContext("2d");c.imageSmoothingEnabled=false;c.clearRect(0,0,full.width,full.height);c.drawImage(img,0,0,full.width,full.height);};
    draw();
    if(e.walk){const [fw,fh]=e.frame;
      for(const [dir,row] of Object.entries(e.walk.rows)){
        const cv=document.createElement("canvas");cv.width=fw*S;cv.height=fh*S;cv.title=dir;walks.appendChild(cv);
        anims.push({cv,img,fw,fh,row,seq:e.walk.sequence,ms:e.walk.ms});}}
  };
  const form=document.createElement("div");
  form.innerHTML=`<div class="id">${e.id} <small>(${e.kind})</small></div>`;
  const sc=document.createElement("div");sc.className="scale";
  for(let v=1;v<=5;v++){const l=document.createElement("label");
    l.innerHTML=`<input type="radio" name="s-${e.id}" value="${v}" ${r.overall==v?"checked":""}> ${v}`;
    l.firstChild.onchange=()=>{r.overall=v;save();};sc.appendChild(l);}
  const tg=document.createElement("div");tg.className="tags";
  for(const t of TAGS){const l=document.createElement("label");
    l.innerHTML=`<input type="checkbox" ${r.tags.includes(t)?"checked":""}> ${t.replace(/_/g," ")}`;
    l.firstChild.onchange=ev=>{r.tags=r.tags.filter(x=>x!==t);if(ev.target.checked)r.tags.push(t);save();};tg.appendChild(l);}
  const note=document.createElement("textarea");note.placeholder="Optional note";note.value=r.note||"";
  note.oninput=()=>{r.note=note.value;save();};
  form.append(sc,tg,note);card.append(art,form);cards.appendChild(card);
}
let t0=performance.now();
function tick(now){for(const a of anims){const i=Math.floor((now-t0)/a.ms)%a.seq.length;
  const c=a.cv.getContext("2d");c.imageSmoothingEnabled=false;c.clearRect(0,0,a.cv.width,a.cv.height);
  c.drawImage(a.img,a.seq[i]*a.fw,a.row*a.fh,a.fw,a.fh,0,0,a.cv.width,a.cv.height);}
  requestAnimationFrame(tick);}
requestAnimationFrame(tick);
for(const b of document.querySelectorAll("input[name=bg]"))b.onchange=()=>{
  for(const c of document.querySelectorAll("canvas"))c.style.background=b.value;};
document.getElementById("copy").onclick=()=>{
  const out={};for(const [k,v] of Object.entries(saved)){if(v.overall){out[k]={overall:v.overall,tags:v.tags};if(v.note)out[k].note=v.note;}}
  const txt=JSON.stringify({matt:out},null,1);const ta=document.getElementById("out");ta.value=txt;ta.select();
  navigator.clipboard&&navigator.clipboard.writeText(txt);};
</script></body></html>
"""


# ---------------------------------------------------------------------- cli

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="herencia-art-review", description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", type=Path,
                    help="pack folders or folders containing packs (default: content/ and a sibling "
                         "herencia-content/content/ if present)")
    ap.add_argument("--ratings", type=Path, default=DEFAULT_RATINGS)
    ap.add_argument("--loose", type=Path, default=DEFAULT_LOOSE,
                    help="folder of loose calibration PNGs (default: art/review/calibration/)")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--agreement", action="store_true", help="compare matt and claude ratings")
    ap.add_argument("--sheet", type=Path, help="write the rating sheet of public assets to this HTML file")
    ap.add_argument("--reveal", action="store_true", help="do not redact sealed IDs (content authors only)")
    args = ap.parse_args(argv)

    try:
        ratings = load_ratings(args.ratings)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.agreement:
        g = agreement(ratings)
        sys.stdout.write(json.dumps(g, indent=1) + "\n" if args.format == "json" else agreement_text(g))
        return 0

    paths = args.paths or [p for p in (REPO_ROOT / "content", REPO_ROOT.parent / "herencia-content" / "content")
                           if p.is_dir()]
    items = collect(paths, args.loose)
    refs = apply_flags(items, ratings)
    if args.sheet:
        args.sheet.parent.mkdir(parents=True, exist_ok=True)
        args.sheet.write_text(sheet_html(items), encoding="utf-8")
        shown = sum(1 for rep, _, _ in items if not rep.sealed)
        print(f"wrote rating sheet with {shown} public assets to {args.sheet}")
        return 0
    d = report_dict(items, args.reveal)
    sys.stdout.write(json.dumps(d, indent=1) + "\n" if args.format == "json" else report_text(d, refs))
    return 0
