"""Pack loading, schema validation and cross-reference checks."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import SUPPORTED_SCHEMA_VERSIONS, normalize, semver
from .art import ArtChecker, PaletteError, load_palette
from .loader import Pack, discover, load_pack
from .painted import PLAN_GROUPS, PaintedChecker
from .routines import RoutineChecker
from .model import ERROR, WARNING, Id, Issue, Local, pointer
from .schema_check import SchemaSet

PRIMARY_LOCALE = "es-MX"
SLOT_RE = re.compile(r"\{([^{}]*)\}")
DEF_TYPE_LABELS = {
    "flag": "flags", "counter": "counters", "character": "characters", "dialogue": "dialogues",
    "encounter": "encounters", "unit": "lexical_units", "intent": "intents",
    "formulation": "formulations", "minimal_pair": "minimal_pairs", "guide_entry": "guide_entries",
    "quest": "quests", "sprite": "sprites", "tileset": "tilesets", "map": "maps",
    "region": "regions", "location": "locations", "inhabitant": "inhabitants", "specimen": "specimens",
    "discovery": "discoveries", "stage": "curriculum_stages", "competency": "competencies",
    "checkpoint": "checkpoints",
    "area": "areas", "route": "routes", "palette": "palettes", "section": "sections", "join": "joins",
    "screen": "painted_screens", "clock": "clocks", "crowd": "crowds",
}

WORLD_GROUPS = (("regions", "region"), ("locations", "location"), ("inhabitants", "inhabitant"),
                ("specimens", "specimen"), ("discoveries", "discovery"))
PRODUCTION_SKILLS = ("supported_recall", "independent_recall")


@dataclass
class Def:
    type: str
    pack: Pack
    file: str
    ptr: str
    data: dict


def map_walkable_chars(m) -> set:
    """Terrain characters the player can walk on (D-049): '.' and ',' plus non-solid legend
    characters. '#' is always solid; 'T' and 'O' are props."""
    out = {".", ","}
    for e in m.get("legend", []) if isinstance(m, dict) else []:
        ch = e.get("char")
        if ch == "#":
            continue
        if e.get("solid"):
            out.discard(ch)
        else:
            out.add(ch)
    return out


@dataclass
class Ctx:
    pack: Pack
    file: str
    owner: str | None = None
    encounter: dict | None = None


@dataclass
class Result:
    packs: list[Pack]
    issues: list[Issue]
    stats: dict
    property_names: frozenset = frozenset()
    palette: str = "not_configured"

    @property
    def errors(self):
        return [i for i in self.issues if i.severity == ERROR]

    @property
    def warnings(self):
        return [i for i in self.issues if i.severity == WARNING]


class Validator:
    def __init__(self, schema_dir: Path, palette_path: Path | None = None, tuning_path: Path | None = None,
                 extra_palettes=()):
        self.schemas = SchemaSet(schema_dir)
        self.palette_path = palette_path
        self.extra_palette_paths = [Path(p) for p in extra_palettes]
        # Engine tuning (T-5): encounter profile names that content may use. None: not checked.
        tuning_path = tuning_path or Path(schema_dir).parent / "game" / "config" / "tuning.json"
        self.tuning_profiles = None
        # Activity kinds with their own reentry rate (D-044). None: not checked.
        self.tuning_time_kinds = None
        # Crowd limits (D-057). Engine defaults when the tuning file has none.
        self.tuning_crowds = {}
        try:
            import json
            tuning = json.loads(tuning_path.read_text(encoding="utf-8"))
            self.tuning_profiles = set(tuning["encounter_profiles"])
            self.tuning_time_kinds = set(tuning.get("reentry", {}).get("per_hour", {}))
            self.tuning_crowds = dict(tuning.get("crowds", {}))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    # ------------------------------------------------------------------ helpers
    def _issue(self, severity, code, pack, file, ptr, owner, template, **args):
        self.issues.append(Issue(severity, code, pack.id if pack else None, file, ptr or "",
                                 owner, template, args))

    def err(self, code, ctx_or_pack, ptr, template, file=None, owner=None, **args):
        self._emit(ERROR, code, ctx_or_pack, ptr, template, file, owner, args)

    def warn(self, code, ctx_or_pack, ptr, template, file=None, owner=None, **args):
        self._emit(WARNING, code, ctx_or_pack, ptr, template, file, owner, args)

    def _emit(self, sev, code, ctx_or_pack, ptr, template, file, owner, args):
        if isinstance(ctx_or_pack, Ctx):
            pack, file, owner = ctx_or_pack.pack, file or ctx_or_pack.file, owner or ctx_or_pack.owner
        else:
            pack = ctx_or_pack
        self._issue(sev, code, pack, file, ptr, owner, template, **args)

    # ------------------------------------------------------------------ run
    def run(self, paths: list[Path]) -> Result:
        self.issues: list[Issue] = []
        self.defs: dict[str, Def] = {}
        self.strings: dict[str, dict[str, tuple[Pack, str]]] = defaultdict(dict)
        self.string_values: dict[str, dict[str, str]] = defaultdict(dict)   # locale -> key -> text (D-058 sign fit)
        self.refs = []          # (types, id, ctx, ptr)
        self.object_sprites = []  # (sprite id, animation, ctx, ptr) of map objects (D-054)
        self.text_refs = []     # (key, ctx, ptr)
        self.local_refs = []    # (kind, parent_id, local, ctx, ptr)
        self.grants: dict[str, tuple] = {}
        self.guide_unlocks: set[tuple[str, str | None]] = set()
        self.quest_starters: set[str] = set()
        self.used_ids: set[str] = set()
        self.formulation_texts = []  # (formulation_id, intent_id, text, ctx, ptr)
        self.minimal_pair_forms = []
        self.match_cases = []        # (case, ctx, ptr)
        self.canonical_accepts = []  # (intent, ctx, ptr) of canonical input accepts (D-048)
        self.fragment_calls = []     # (dialogue_id, ctx, ptr)
        self.match_stats: dict[str, Counter] = defaultdict(Counter)
        self.asset_refs: dict[str, set[str]] = defaultdict(set)
        self.inventory: dict[tuple[str, str], tuple] = {}  # (type, ref) -> (ctx, ptr, item)
        self.inventory_checks = []   # (item, ctx, ptr)
        self.competency_items = []   # (ref, ctx, ptr)
        self.region_maps: dict[str, str] = {}
        self.realm_checks = []       # (map id, expected realm or None, source map id or None, ctx, ptr)
        self.map_blocked: dict[str, set] = {}  # map id -> cells blocked by solid tiles and objects
        palette, scope, self.palette_status = None, (), "not_configured"
        if self.palette_path is not None and self.palette_path.is_file():
            try:
                palette, scope = load_palette(self.palette_path)
                self.palette_status = "enforced"
            except PaletteError as e:
                self.palette_status = "invalid"
                self._issue(ERROR, "E_PALETTE", None, self.palette_path.name, "", None, str(e))
        extra = []
        for ep in self.extra_palette_paths:
            if not ep.is_file():
                continue
            try:
                extra.append(load_palette(ep, size=None))
            except PaletteError as e:
                self.palette_status = "invalid"
                self._issue(ERROR, "E_PALETTE", None, ep.name, "", None, str(e))
        self.art = ArtChecker(self, palette, scope, extra)
        self.painted = PaintedChecker(self)
        self.routines = RoutineChecker(self)

        packs = [load_pack(p) for p in discover(paths)]
        self.packs = packs
        for pack in packs:
            self._check_manifest(pack)
        self._check_pack_set(packs)
        for pack in packs:
            for doc in pack.documents:
                self._check_document(pack, doc)
            for rel in pack.stray_files:
                self.warn("W_STRAY_FILE", pack, "", "file is outside the known pack layout and was ignored", file=rel)
        for pack in packs:
            for doc in pack.documents:
                if doc.data is not None and isinstance(doc.data, dict):
                    self._index(pack, doc)
        self._check_migrations(packs)
        for pack in packs:
            for doc in pack.documents:
                if doc.schema_ok:
                    self._walk(pack, doc)
        self._resolve_refs()
        self.painted.check()
        self.routines.check()
        self._check_curriculum()
        self._check_realms()
        self._check_ambiguity()
        self._check_calls()
        self._run_match_tests()
        self._check_untested_accepts()
        self._check_unused(packs)
        for pack in packs:
            self.art.check_files(pack, self.asset_refs[pack.id],
                                 warn_unused=all(d.schema_ok for d in pack.documents))
        self._check_voice_keys(packs)
        stats = self._stats(packs)
        order = {ERROR: 0, WARNING: 1}
        self.issues.sort(key=lambda i: (order[i.severity], i.pack or "", i.file or "", i.pointer, i.code))
        return Result(packs, self.issues, stats, self.schemas.property_names, self.palette_status)

    # ------------------------------------------------------------------ manifest and pack set
    def _check_manifest(self, pack: Pack):
        f = "manifest.json"
        if pack.manifest_error:
            self.err("E_JSON", pack, "", pack.manifest_error, file=f)
            pack.manifest = None
            return
        errs = list(self.schemas.errors("manifest", pack.manifest))
        for path, tmpl, args in errs:
            self.err("E_SCHEMA", pack, pointer(*path), tmpl, file=f, **args)
        if errs:
            return
        pack.manifest_ok = True
        m = pack.manifest
        if m["id"] != pack.folder:
            self.err("E_PACK_FOLDER", pack, "/id", "pack id must equal its folder name", file=f)
        if m["schema_version"] not in SUPPORTED_SCHEMA_VERSIONS:
            self.err("E_SCHEMA_VERSION", pack, "/schema_version",
                     "unsupported schema version {v}", file=f, v=m["schema_version"])

    def _check_pack_set(self, packs):
        ok = [p for p in packs if p.manifest_ok]
        by_id = defaultdict(list)
        by_ns = defaultdict(list)
        for p in ok:
            by_id[p.manifest["id"]].append(p)
            by_ns[p.manifest["namespace"]].append(p)
        for pid, ps in by_id.items():
            for p in ps[1:]:
                self.err("E_PACK_DUPLICATE", p, "/id", "pack id is loaded more than once", file="manifest.json")
        for ns, ps in by_ns.items():
            for p in ps[1:]:
                self.err("E_NAMESPACE_DUPLICATE", p, "/namespace", "namespace is used by another pack",
                         file="manifest.json")
        self.pack_by_id = {pid: ps[0] for pid, ps in by_id.items()}
        self.pack_by_ns = {ns: ps[0] for ns, ps in by_ns.items()}
        for p in ok:
            for i, dep in enumerate(p.manifest.get("dependencies", [])):
                ptr = pointer("dependencies", i)
                target = self.pack_by_id.get(dep["id"])
                if target is None:
                    self.err("E_DEP_MISSING", p, ptr, "dependency {dep} is not loaded",
                             file="manifest.json", dep=Id(dep["id"]))
                    continue
                if not semver.satisfies(target.manifest["version"], dep["version"]):
                    self.err("E_DEP_VERSION", p, ptr, "dependency {dep} version does not satisfy {c}",
                             file="manifest.json", dep=Id(dep["id"]), c=dep["version"])
                if (p.manifest["classification"] == "canonical"
                        and target.manifest["classification"] != "canonical"):
                    self.err("E_DEP_CLASSIFICATION", p, ptr, "canonical pack may not depend on a {k} pack",
                             file="manifest.json", k=target.manifest["classification"])
        # cycles and visibility
        self.visible: dict[str, set[str]] = {}
        for p in ok:
            seen, stack, cyclic = set(), [p.manifest["id"]], False
            while stack:
                cur = stack.pop()
                if cur in seen:
                    continue
                seen.add(cur)
                cp = self.pack_by_id.get(cur)
                if not cp:
                    continue
                for d in cp.manifest.get("dependencies", []):
                    if d["id"] == p.manifest["id"]:
                        cyclic = True
                    stack.append(d["id"])
            if cyclic:
                self.err("E_DEP_CYCLE", p, "/dependencies", "dependency cycle detected", file="manifest.json")
            self.visible[p.manifest["id"]] = seen

    # ------------------------------------------------------------------ documents
    def _check_document(self, pack: Pack, doc):
        if doc.load_error:
            self.err("E_JSON", pack, "", doc.load_error, file=doc.rel)
            return
        data = doc.data
        if not isinstance(data, dict):
            self.err("E_SCHEMA", pack, "", "document must be a JSON object", file=doc.rel)
            return
        if data.get("kind") != doc.kind:
            self.err("E_KIND_MISMATCH", pack, "/kind", "document kind must be {k} in this folder",
                     file=doc.rel, k=doc.kind)
            return
        errs = list(self.schemas.errors(doc.kind, data))
        for path, tmpl, args in errs:
            self.err("E_SCHEMA", pack, pointer(*path), tmpl, file=doc.rel, **args)
        if errs:
            return
        doc.schema_ok = True
        if pack.manifest_ok and data["schema_version"] != pack.manifest["schema_version"]:
            self.err("E_SCHEMA_VERSION", pack, "/schema_version",
                     "document schema version differs from the manifest", file=doc.rel)
        if doc.kind == "strings" and Path(doc.rel).stem != data["locale"]:
            self.err("E_STRINGS_LOCALE", pack, "/locale", "strings file name must equal its locale",
                     file=doc.rel)

    # ------------------------------------------------------------------ indexing
    def _define(self, typ, ident, pack, file, ptr, data):
        if not isinstance(ident, str):
            return
        ns = pack.namespace
        if ns and ident.split(".", 1)[0] != ns:
            self.err("E_NAMESPACE", pack, ptr + "/id", "id {id} is outside the pack namespace",
                     file=file, id=Id(ident))
        prev = self.defs.get(ident)
        if prev:
            self.err("E_DUPLICATE_ID", pack, ptr + "/id", "id {id} is already defined in pack {other}",
                     file=file, id=Id(ident), other=Id(prev.pack.id))
            return
        self.defs[ident] = Def(typ, pack, file, ptr, data)

    def _index(self, pack: Pack, doc):
        d, f = doc.data, doc.rel

        def items(key):
            v = d.get(key)
            if isinstance(v, list):
                for i, it in enumerate(v):
                    if isinstance(it, dict):
                        yield i, it

        k = doc.kind
        if k == "state":
            for i, it in items("flags"):
                self._define("flag", it.get("id"), pack, f, pointer("flags", i), it)
            for i, it in items("counters"):
                self._define("counter", it.get("id"), pack, f, pointer("counters", i), it)
        elif k == "sprites":
            for i, it in items("sprites"):
                self._define("sprite", it.get("id"), pack, f, pointer("sprites", i), it)
        elif k == "tilesets":
            for i, it in items("tilesets"):
                self._define("tileset", it.get("id"), pack, f, pointer("tilesets", i), it)
        elif k == "maps":
            for i, it in items("maps"):
                self._define("map", it.get("id"), pack, f, pointer("maps", i), it)
        elif k == "world":
            for key, typ in WORLD_GROUPS:
                for i, it in items(key):
                    self._define(typ, it.get("id"), pack, f, pointer(key, i), it)
        elif k == "world_plan":
            for key, typ in PLAN_GROUPS:
                for i, it in items(key):
                    self._define(typ, it.get("id"), pack, f, pointer(key, i), it)
        elif k == "painted":
            for i, it in items("screens"):
                self._define("screen", it.get("id"), pack, f, pointer("screens", i), it)
        elif k == "routines":
            for key, typ in (("clocks", "clock"), ("crowds", "crowd")):
                for i, it in items(key):
                    self._define(typ, it.get("id"), pack, f, pointer(key, i), it)
        elif k == "curriculum":
            for i, it in items("stages"):
                self._define("stage", it.get("id"), pack, f, pointer("stages", i), it)
            for i, it in items("competencies"):
                self._define("competency", it.get("id"), pack, f, pointer("competencies", i), it)
        elif k == "checkpoints":
            for i, it in items("checkpoints"):
                self._define("checkpoint", it.get("id"), pack, f, pointer("checkpoints", i), it)
        elif k == "characters":
            for i, it in items("characters"):
                self._define("character", it.get("id"), pack, f, pointer("characters", i), it)
        elif k == "dialogue":
            for i, it in items("dialogues"):
                self._define("dialogue", it.get("id"), pack, f, pointer("dialogues", i), it)
        elif k == "encounters":
            for i, it in items("encounters"):
                self._define("encounter", it.get("id"), pack, f, pointer("encounters", i), it)
        elif k == "field_guide":
            for i, it in items("entries"):
                self._define("guide_entry", it.get("id"), pack, f, pointer("entries", i), it)
        elif k == "quests":
            for i, it in items("quests"):
                self._define("quest", it.get("id"), pack, f, pointer("quests", i), it)
        elif k == "lexicon":
            for i, it in items("units"):
                self._define("unit", it.get("id"), pack, f, pointer("units", i), it)
            for i, it in items("intents"):
                self._define("intent", it.get("id"), pack, f, pointer("intents", i), it)
                for j, fm in enumerate(it.get("formulations") or []):
                    if isinstance(fm, dict):
                        self._define("formulation", fm.get("id"), pack, f,
                                     pointer("intents", i, "formulations", j), fm)
            for i, it in items("minimal_pairs"):
                self._define("minimal_pair", it.get("id"), pack, f, pointer("minimal_pairs", i), it)
        elif k == "strings" and doc.schema_ok:
            table = self.strings[d["locale"]]
            for key in d["strings"]:
                ptr = pointer("strings", key)
                if pack.namespace and key.split(".", 1)[0] != pack.namespace:
                    self.err("E_NAMESPACE", pack, ptr, "string key {id} is outside the pack namespace",
                             file=f, id=Id(key))
                if key in table:
                    self.err("E_DUPLICATE_STRING", pack, ptr, "string key {id} is already defined for this locale",
                             file=f, id=Id(key))
                else:
                    table[key] = (pack, f)
                    self.string_values[d["locale"]][key] = d["strings"][key]

    # ------------------------------------------------------------------ migrations
    def _check_migrations(self, packs):
        self.renamed, self.retired = {}, set()
        for p in packs:
            if not p.manifest_ok:
                continue
            mig = p.manifest.get("migrations", {})
            for old, new in mig.get("renamed", {}).items():
                ptr = pointer("migrations", "renamed", old)
                self.renamed[old] = new
                if old in self.defs:
                    self.err("E_MIGRATION_REDEFINED", p, ptr, "renamed id {id} is still defined",
                             file="manifest.json", id=Id(old))
                if new not in self.defs:
                    self.err("E_MIGRATION_TARGET", p, ptr, "rename target {id} is not defined",
                             file="manifest.json", id=Id(new))
            for i, old in enumerate(mig.get("retired", [])):
                self.retired.add(old)
                if old in self.defs:
                    self.err("E_MIGRATION_REDEFINED", p, pointer("migrations", "retired", i),
                             "retired id {id} is still defined", file="manifest.json", id=Id(old))

    # ------------------------------------------------------------------ walking
    def ref(self, types, ident, ctx, ptr):
        self.refs.append((types, ident, ctx, ptr))

    def text(self, key, ctx, ptr):
        if key is not None:
            self.text_refs.append((key, ctx, ptr))

    def local(self, kind, parent, loc, ctx, ptr):
        self.local_refs.append((kind, parent, loc, ctx, ptr))

    def asset(self, rel, ctx, ptr):
        if rel:
            self.asset_refs[ctx.pack.id].add(rel)
        if rel and not (ctx.pack.path / rel).is_file():
            self.warn("W_ASSET_MISSING", ctx, ptr, "referenced asset file is missing")

    def grant(self, gid, ctx, ptr):
        prev = self.grants.get(gid)
        if prev:
            self.err("E_GRANT_DUPLICATE", ctx, ptr, "grant {id} is used by more than one effect", id=Id(gid))
        else:
            self.grants[gid] = (ctx, ptr)

    def condition(self, c, ctx, ptr):
        op = c["op"]
        if op in ("all", "any"):
            for i, sub in enumerate(c["of"]):
                self.condition(sub, ctx, f"{ptr}/of/{i}")
        elif op == "not":
            self.condition(c["condition"], ctx, f"{ptr}/condition")
        elif op == "flag":
            self.ref(("flag",), c["flag"], ctx, ptr + "/flag")
        elif op == "counter":
            self.ref(("counter",), c["counter"], ctx, ptr + "/counter")
        elif op == "quest_status":
            self.ref(("quest",), c["quest"], ctx, ptr + "/quest")
        elif op == "quest_stage":
            self.ref(("quest",), c["quest"], ctx, ptr + "/quest")
            self.local("quest_stage", c["quest"], c["stage"], ctx, ptr + "/stage")
        elif op == "guide_unlocked":
            self.ref(("guide_entry",), c["entry"], ctx, ptr + "/entry")
            if "part" in c:
                self.local("guide_part", c["entry"], c["part"], ctx, ptr + "/part")
        elif op == "encounter_outcome":
            self.ref(("encounter",), c["encounter"], ctx, ptr + "/encounter")
            self.local("enc_outcome", c["encounter"], c["outcome"], ctx, ptr + "/outcome")
        elif op == "relationship":
            self.ref(("character",), c["character"], ctx, ptr + "/character")
        elif op == "mastery":
            self.ref(("unit", "intent", "formulation"), c["target"], ctx, ptr + "/target")
        elif op in ("meter", "observed"):
            if ctx.encounter is None:
                self.err("E_CONDITION_CONTEXT", ctx, ptr, "condition {op} is only valid inside an encounter", op=op)
            elif op == "observed":
                obs = {o["id"] for o in ctx.encounter.get("observations", [])}
                if c["observation"] not in obs:
                    self.err("E_LOCAL_MISSING", ctx, ptr + "/observation",
                             "observation {loc} is not defined in this encounter", loc=Local(c["observation"]))

    def effects(self, effs, ctx, ptr):
        for i, e in enumerate(effs or []):
            p = f"{ptr}/{i}"
            op = e["op"]
            if "grant" in e:
                self.grant(e["grant"], ctx, p + "/grant")
            if op in ("set_flag",):
                self.ref(("flag",), e["flag"], ctx, p + "/flag")
            elif op in ("set_counter", "add_counter"):
                self.ref(("counter",), e["counter"], ctx, p + "/counter")
            elif op == "set_quest_status":
                self.ref(("quest",), e["quest"], ctx, p + "/quest")
                if e["status"] == "active":
                    self.quest_starters.add(e["quest"])
            elif op == "set_quest_stage":
                self.ref(("quest",), e["quest"], ctx, p + "/quest")
                self.local("quest_stage", e["quest"], e["stage"], ctx, p + "/stage")
                self.quest_starters.add(e["quest"])
            elif op == "unlock_guide":
                self.ref(("guide_entry",), e["entry"], ctx, p + "/entry")
                self.guide_unlocks.add((e["entry"], e.get("part")))
                if "part" in e:
                    self.local("guide_part", e["entry"], e["part"], ctx, p + "/part")
            elif op == "adjust_relationship":
                self.ref(("character",), e["character"], ctx, p + "/character")
            elif op in ("travel", "complete_story"):
                self.destination(e["to"], ctx, p + "/to")
            elif op == "sleep":
                self.destination(e["dream"], ctx, p + "/dream", realm="dream")
                self.destination(e["morning"], ctx, p + "/morning", realm="waking")
            elif op == "spend_time":
                kind = e.get("kind")
                if kind is not None and self.tuning_time_kinds is not None and kind not in self.tuning_time_kinds:
                    self.warn("W_TIME_KIND", ctx, p + "/kind",
                              "activity kind {k} has no reentry rate in the engine tuning; the default rate applies",
                              k=Local(kind))

    def destination(self, dest, ctx, ptr, realm=None, source=None):
        self.ref(("map",), dest["map"], ctx, ptr + "/map")
        self.local("map_spawn", dest["map"], dest["spawn"], ctx, ptr + "/spawn")
        if realm or source:
            self.realm_checks.append((dest["map"], realm, source, ctx, ptr + "/map"))

    def critical(self, c, ctx, ptr, cover=None):
        """Main-path conditions: no mastery, Field Guide or success-only encounter gates (D-036)."""
        op = c["op"]
        if op in ("all", "any", "not"):
            subs = c["of"] if op != "not" else [c["condition"]]
            here = {}
            if op == "any":
                for sub in subs:
                    if sub["op"] == "encounter_outcome":
                        here.setdefault(sub["encounter"], set()).add(sub["outcome"])
            for i, sub in enumerate(subs):
                self.critical(sub, ctx, f"{ptr}/of/{i}" if op != "not" else f"{ptr}/condition", here)
        elif op == "mastery":
            self.err("E_CRITICAL_GATE", ctx, ptr, "main-path condition reads learner mastery")
        elif op == "guide_unlocked":
            self.err("E_CRITICAL_GATE", ctx, ptr, "main-path condition reads the Field Guide")
        elif op == "encounter_outcome":
            enc = self.defs.get(c["encounter"])
            if enc is None or enc.type != "encounter":
                return
            ids = {o.get("id") for o in enc.data.get("outcomes", [])}
            covered = (cover or {}).get(c["encounter"], {c["outcome"]})
            if not ids <= covered:
                self.err("E_CRITICAL_GATE", ctx, ptr,
                         "main-path condition passes on only {n} of {total} outcomes of {id}",
                         n=len(ids & covered), total=len(ids), id=Id(c["encounter"]))

    def _walk(self, pack: Pack, doc):
        d, f = doc.data, doc.rel
        getattr(self, f"_walk_{doc.kind}")(pack, f, d)

    def _walk_strings(self, pack, f, d):
        pass

    def hints(self, hints, ctx, ptr):
        seen = set()
        for i, h in enumerate(hints or []):
            hp = f"{ptr}/{i}"
            if h["id"] in seen:
                self.err("E_LOCAL_DUPLICATE", ctx, hp + "/id", "hint {loc} is defined twice", loc=Local(h["id"]))
            seen.add(h["id"])
            self.text(h["text"], ctx, hp + "/text")
            if "conditions" in h:
                self.condition(h["conditions"], ctx, hp + "/conditions")

    def _walk_match_tests(self, pack, f, d):
        seen = set()
        for i, c in enumerate(d["cases"]):
            cp = pointer("cases", i)
            ctx = Ctx(pack, f, None)
            if c["id"] in seen:
                self.err("E_LOCAL_DUPLICATE", ctx, cp + "/id", "case {loc} is defined twice", loc=Local(c["id"]))
            seen.add(c["id"])
            for j, iid in enumerate(c.get("candidates", [])):
                self.ref(("intent",), iid, ctx, f"{cp}/candidates/{j}")
            if "intent" in c["expect"]:
                self.ref(("intent",), c["expect"]["intent"], ctx, cp + "/expect/intent")
            self.match_cases.append((c, ctx, cp))

    def _walk_state(self, pack, f, d):
        for i, c in enumerate(d.get("counters", [])):
            ctx, ptr = Ctx(pack, f, c["id"]), pointer("counters", i)
            lo, hi, dv = c.get("min"), c.get("max"), c.get("default", 0)
            if lo is not None and hi is not None and lo > hi:
                self.err("E_RANGE", ctx, ptr, "counter min is greater than max")
            if (lo is not None and dv < lo) or (hi is not None and dv > hi):
                self.err("E_RANGE", ctx, ptr + "/default", "counter default is outside min and max")

    def _walk_characters(self, pack, f, d):
        for i, c in enumerate(d["characters"]):
            ctx, ptr = Ctx(pack, f, c["id"]), pointer("characters", i)
            self.text(c["name"], ctx, ptr + "/name")
            self.asset(c.get("portrait"), ctx, ptr + "/portrait")
            if "sprite" in c:
                self.ref(("sprite",), c["sprite"], ctx, ptr + "/sprite")

    def _walk_sprites(self, pack, f, d):
        for i, s in enumerate(d["sprites"]):
            ctx, ptr = Ctx(pack, f, s["id"]), pointer("sprites", i)
            self.asset(s["image"], ctx, ptr + "/image")
            self.art.check_sprite(s, ctx, ptr)

    def _walk_tilesets(self, pack, f, d):
        for i, t in enumerate(d["tilesets"]):
            ctx, ptr = Ctx(pack, f, t["id"]), pointer("tilesets", i)
            self.asset(t["image"], ctx, ptr + "/image")
            self.art.check_tileset(t, ctx, ptr)

    def _walk_maps(self, pack, f, d):
        for i, m in enumerate(d["maps"]):
            base = pointer("maps", i)
            ctx = Ctx(pack, f, m["id"])
            if "tileset" in m:
                self.ref(("tileset",), m["tileset"], ctx, base + "/tileset")
            walkable = map_walkable_chars(m)
            rows = m["terrain"]
            self._map_legend(m, ctx, base, rows)
            width = len(rows[0])
            for r, row in enumerate(rows):
                if len(row) != width:
                    self.err("E_MAP_SHAPE", ctx, f"{base}/terrain/{r}", "row is {n} cells wide, expected {w}",
                             n=len(row), w=width)
            for r, row in enumerate(rows):
                for c, ch in enumerate(row):
                    if ch == "T" and r == 0:
                        self.warn("W_MAP_TREE_CROWN", ctx, f"{base}/terrain/{r}",
                                  "tree at column {c} has its crown outside the map", c=c)

            def in_bounds(cell):
                x, y = cell
                return y < len(rows) and x < len(rows[y])

            # Cells blocked by authored tiles (D-041): solid ground tiles and object tiles with collision.
            blocked = self._map_tiles(m, ctx, base, in_bounds)
            self.map_blocked[m["id"]] = set(blocked)

            def cell_ok(cell, ptr, need_walkable=True):
                x, y = cell
                if not in_bounds(cell):
                    self.err("E_MAP_BOUNDS", ctx, ptr, "cell is outside the map")
                    return False
                if need_walkable and (rows[y][x] not in walkable or (x, y) in blocked):
                    self.err("E_MAP_BLOCKED", ctx, ptr, "cell is not walkable")
                    return False
                return True

            def rect_ok(cell, size, ptr, need_walkable=False):
                w, h = size or [1, 1]
                if w < 1 or h < 1:
                    self.err("E_MAP_BOUNDS", ctx, ptr + "/size", "size must be at least 1x1")
                    return False
                return (cell_ok(cell, ptr + "/cell", need_walkable)
                        and cell_ok([cell[0] + w - 1, cell[1] + h - 1], ptr + "/size", need_walkable))

            seen, occupied = set(), {}
            for group in ("spawns", "placements", "exits", "objects", "triggers"):
                for j, it in enumerate(m.get(group, [])):
                    if it["id"] in seen:
                        self.err("E_LOCAL_DUPLICATE", ctx, f"{base}/{group}/{j}/id",
                                 "{loc} is defined twice in this map", loc=Local(it["id"]))
                    seen.add(it["id"])
            spawns = {s["id"] for s in m["spawns"]}
            if m["start"] not in spawns:
                self.err("E_LOCAL_MISSING", ctx, base + "/start", "start spawn {loc} is not defined",
                         loc=Local(m["start"]))
            for j, s in enumerate(m["spawns"]):
                cell_ok(s["cell"], f"{base}/spawns/{j}/cell")
            for j, p in enumerate(m.get("placements", [])):
                pp = f"{base}/placements/{j}"
                self.ref(("character",), p["character"], ctx, pp + "/character")
                if "dialogue" in p:
                    self.ref(("dialogue",), p["dialogue"], ctx, pp + "/dialogue")
                if "encounter" in p:
                    self.ref(("encounter",), p["encounter"], ctx, pp + "/encounter")
                if "conditions" in p:
                    self.condition(p["conditions"], ctx, pp + "/conditions")
                if cell_ok(p["cell"], pp + "/cell"):
                    key = tuple(p["cell"])
                    if key in occupied and "conditions" not in p and "conditions" not in occupied[key]:
                        self.err("E_MAP_OVERLAP", ctx, pp + "/cell", "cell is already used by {loc}",
                                 loc=Local(occupied[key]["id"]))
                    occupied.setdefault(key, p)
            for j, o in enumerate(m.get("objects", [])):
                op = f"{base}/objects/{j}"
                if "dialogue" in o:
                    self.ref(("dialogue",), o["dialogue"], ctx, op + "/dialogue")
                if "encounter" in o:
                    self.ref(("encounter",), o["encounter"], ctx, op + "/encounter")
                if "conditions" in o:
                    self.condition(o["conditions"], ctx, op + "/conditions")
                if "tile" in o:
                    self._map_tile_ref(m, o["tile"], ctx, op + "/tile")
                if "sprite" in o:
                    self.ref(("sprite",), o["sprite"], ctx, op + "/sprite")
                    self.object_sprites.append((o["sprite"], o.get("animation", "idle"), ctx, op))
                if not ("dialogue" in o or "encounter" in o or "tile" in o or "sprite" in o):
                    self.warn("W_MAP_OBJECT_EMPTY", ctx, op, "object has no dialogue, encounter, tile or sprite")
                if rect_ok(o["cell"], o.get("size"), op) and o.get("solid"):
                    w, h = o.get("size", [1, 1])
                    self.map_blocked[m["id"]].update((xx, yy) for yy in range(o["cell"][1], o["cell"][1] + h)
                                   for xx in range(o["cell"][0], o["cell"][0] + w))
                    for yy in range(o["cell"][1], o["cell"][1] + h):
                        for xx in range(o["cell"][0], o["cell"][0] + w):
                            if (xx, yy) in occupied and "conditions" not in o:
                                self.err("E_MAP_OVERLAP", ctx, op + "/cell", "solid object covers placement {loc}",
                                         loc=Local(occupied[(xx, yy)]["id"]))
            for j, t in enumerate(m.get("triggers", [])):
                tp = f"{base}/triggers/{j}"
                if "dialogue" in t:
                    self.ref(("dialogue",), t["dialogue"], ctx, tp + "/dialogue")
                if "encounter" in t:
                    self.ref(("encounter",), t["encounter"], ctx, tp + "/encounter")
                if "conditions" in t:
                    self.condition(t["conditions"], ctx, tp + "/conditions")
                if "cell" in t:
                    if t["on"] != "step":
                        self.warn("W_TRIGGER_CELL", ctx, tp + "/cell", "cell is only used by step triggers")
                    rect_ok(t["cell"], t.get("size"), tp)
                if t["on"] == "ready" and not t.get("once", True) and "conditions" not in t:
                    self.err("E_TRIGGER_LOOP", ctx, tp, "a repeating ready trigger needs conditions")
            for j, s in enumerate(m["spawns"]):
                if tuple(s["cell"]) in occupied:
                    self.warn("W_MAP_SPAWN_OCCUPIED", ctx, f"{base}/spawns/{j}/cell",
                              "spawn shares a cell with placement {loc}", loc=Local(occupied[tuple(s["cell"])]["id"]))
            for j, e in enumerate(m.get("exits", [])):
                ep = f"{base}/exits/{j}"
                if rect_ok(e["cell"], e.get("size"), ep):
                    ecells = [(x, y) for x in range(e["cell"][0], e["cell"][0] + e.get("size", [1, 1])[0])
                              for y in range(e["cell"][1], e["cell"][1] + e.get("size", [1, 1])[1])]
                    if not any(rows[y][x] in walkable and (x, y) not in blocked for x, y in ecells):
                        self.warn("W_MAP_EXIT_BLOCKED", ctx, ep + "/cell",
                                  "no cell of this exit is walkable, so the player can never take it")
                self.ref(("map",), e["to"], ctx, ep + "/to")
                self.local("map_spawn", e["to"], e["spawn"], ctx, ep + "/spawn")
                self.realm_checks.append((e["to"], None, m["id"], ctx, ep + "/to"))
                if "conditions" in e:
                    self.condition(e["conditions"], ctx, ep + "/conditions")
                    if e.get("critical"):
                        self.critical(e["conditions"], ctx, ep + "/conditions")
                if "closed_dialogue" in e:
                    self.ref(("dialogue",), e["closed_dialogue"], ctx, ep + "/closed_dialogue")
                    if "conditions" not in e:
                        self.warn("W_EXIT_NEVER_CLOSED", ctx, ep + "/closed_dialogue",
                                  "exit has no conditions, so it is never closed")

    def _map_legend(self, m, ctx, base, rows):
        """D-049: legend characters, their tileset terrains and the characters the rows use."""
        legend = m.get("legend")
        chars = {}
        if legend is not None:
            if "tileset" not in m:
                self.err("E_MAP_TILESET", ctx, base + "/legend", "a terrain legend needs a map tileset")
            ts = self.defs.get(m.get("tileset", ""))
            tdata = ts.data if ts is not None and ts.type == "tileset" else None
            for j, e in enumerate(legend):
                lp = f"{base}/legend/{j}"
                if e["char"] in chars:
                    self.err("E_LOCAL_DUPLICATE", ctx, lp + "/char", "legend character {c} is defined twice", c=e["char"])
                chars[e["char"]] = e
                if tdata is None:
                    continue
                full = [t for t in tdata.get("tiles", []) if isinstance(t, dict)
                        and t.get("terrain") == e["terrain"] and t.get("layer") == "ground"]
                full += [b for b in tdata.get("blocks", []) if isinstance(b, dict) and b.get("upper") == e["terrain"]]
                if e["terrain"] not in tdata.get("terrains", []) or not full:
                    self.err("E_MAP_TERRAIN", ctx, lp + "/terrain",
                             "terrain {loc} is not a tileset terrain with a full tile in {id}",
                             loc=Local(e["terrain"]), id=Id(m["tileset"]))
        self._map_ground_rules(m, ctx, base, rows, chars)
        missing = sorted({ch for row in rows for ch in row if ch not in "TO" and ch not in chars
                          and (legend is not None or ch not in "#.,")})
        for ch in missing:
            self.err("E_MAP_LEGEND", ctx, base + "/terrain", "terrain character {c} has no legend entry", c=ch)

    def _map_ground_rules(self, m, ctx, base, rows, chars):
        """D-059: slow ground and covers on walkable ground only; drops are solid and land on open ground."""
        walkable = map_walkable_chars(m)
        for j, e in enumerate(m.get("legend") or []):
            lp = f"{base}/legend/{j}"
            solid = e["char"] == "#" or e.get("solid", False)
            for key in ("speed", "cover"):
                if key in e and solid:
                    self.err("E_MAP_GROUND", ctx, f"{lp}/{key}", "{key} needs walkable ground, {c} is solid",
                             key=key, c=e["char"])
            if "drop" in e and not solid:
                self.err("E_MAP_GROUND", ctx, lp + "/drop", "a drop must be solid, or people walk onto it")
        drops = {c for c, e in chars.items() if "drop" in e}
        if not drops:
            return
        h = len(rows)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch not in drops or (y > 0 and x < len(rows[y - 1]) and rows[y - 1][x] in drops):
                    continue  # only the top of each run of drop cells
                end = y
                while end < h and x < len(rows[end]) and rows[end][x] in drops:
                    end += 1
                if end >= h or x >= len(rows[end]) or rows[end][x] not in walkable:
                    self.err("E_MAP_DROP", ctx, f"{base}/terrain/{y}", "drop at column {c} lands on no open ground",
                             c=x)
                elif y == 0 or x >= len(rows[y - 1]) or rows[y - 1][x] not in walkable:
                    self.warn("W_MAP_DROP", ctx, f"{base}/terrain/{y}",
                              "drop at column {c} has no open ground above it, so nobody can take it", c=x)

    def _tileset_tiles(self, m):
        ts = self.defs.get(m.get("tileset", ""))
        if ts is None or ts.type != "tileset":
            return None
        return {t.get("id"): t for t in ts.data.get("tiles", []) if isinstance(t, dict)}

    def _map_tile_ref(self, m, tile_id, ctx, ptr):
        tiles = self._tileset_tiles(m)
        if "tileset" not in m:
            self.err("E_MAP_TILESET", ctx, ptr, "tiles need a map tileset")
        elif tiles is not None and tile_id not in tiles:
            self.err("E_LOCAL_MISSING", ctx, ptr, "tile {loc} is not defined in {id}", loc=Local(tile_id),
                     id=Id(m["tileset"]))
        return (tiles or {}).get(tile_id)

    def _map_tiles(self, m, ctx, base, in_bounds):
        blocked = set()
        for j, t in enumerate(m.get("tiles", [])):
            tp = f"{base}/tiles/{j}"
            tdef = self._map_tile_ref(m, t["tile"], ctx, tp + "/tile")
            layer = tdef.get("layer") if tdef else None
            if t.get("solid") and tdef and layer != "ground":
                self.err("E_MAP_TILE_SOLID", ctx, tp + "/solid", "only ground tiles can be solid; {layer} tiles use their tileset collision",
                         layer=layer)
            w, h = (tdef or {}).get("size", [1, 1])
            for k, cell in enumerate(t["cells"]):
                if not in_bounds(cell):
                    self.err("E_MAP_BOUNDS", ctx, f"{tp}/cells/{k}", "cell is outside the map")
                    continue
                if t.get("solid") and layer == "ground":
                    blocked.add(tuple(cell))
                if layer == "objects" and tdef.get("collision"):
                    for xx in range(cell[0], cell[0] + w):
                        blocked.add((xx, cell[1]))
        return blocked

    def _walk_dialogue(self, pack, f, d):
        for i, dlg in enumerate(d["dialogues"]):
            base = pointer("dialogues", i)
            ctx = Ctx(pack, f, dlg["id"])
            if "conditions" in dlg:
                self.condition(dlg["conditions"], ctx, base + "/conditions")
            participants = set(dlg.get("participants", []))
            for j, pid in enumerate(dlg.get("participants", [])):
                self.ref(("character",), pid, ctx, f"{base}/participants/{j}")
            nodes, edges = {}, defaultdict(list)
            for j, n in enumerate(dlg["nodes"]):
                if n["id"] in nodes:
                    self.err("E_LOCAL_DUPLICATE", ctx, f"{base}/nodes/{j}/id", "node {loc} is defined twice",
                             loc=Local(n["id"]))
                nodes.setdefault(n["id"], j)
            menu_checks = []
            for j, n in enumerate(dlg["nodes"]):
                np = f"{base}/nodes/{j}"
                t = n["type"]
                targets = []
                self.effects(n.get("effects"), ctx, np + "/effects")
                if "speaker" in n:
                    self.ref(("character",), n["speaker"], ctx, np + "/speaker")
                    if participants and n["speaker"] not in participants:
                        self.warn("W_SPEAKER_NOT_PARTICIPANT", ctx, np + "/speaker",
                                  "speaker is not listed in participants")
                for key in ("text", "prompt"):
                    if key in n:
                        self.text(n[key], ctx, f"{np}/{key}")
                for k, v in enumerate(n.get("variants", [])):
                    self.text(v, ctx, f"{np}/variants/{k}")
                self.asset(n.get("audio"), ctx, np + "/audio")
                self.hints(n.get("hints"), ctx, np + "/hints")
                if "next" in n:
                    targets.append((n["next"], np + "/next"))
                if t == "choice":
                    for k, o in enumerate(n["options"]):
                        op = f"{np}/options/{k}"
                        self.text(o["text"], ctx, op + "/text")
                        if "conditions" in o:
                            self.condition(o["conditions"], ctx, op + "/conditions")
                        self.effects(o.get("effects"), ctx, op + "/effects")
                        targets.append((o["next"], op + "/next"))
                elif t == "input":
                    for k, a in enumerate(n["accept"]):
                        ap = f"{np}/accept/{k}"
                        self.ref(("intent",), a["intent"], ctx, ap + "/intent")
                        if "slots" in a:
                            self._accept_slots(a["intent"], a["slots"], ctx, ap + "/slots")
                        if "conditions" in a:
                            self.condition(a["conditions"], ctx, ap + "/conditions")
                        self.effects(a.get("effects"), ctx, ap + "/effects")
                        targets.append((a["next"], ap + "/next"))
                    targets.append((n["on_unclear"], np + "/on_unclear"))
                    targets.append((n["on_unmatched"], np + "/on_unmatched"))
                    if "menu" in n:
                        targets.append((n["menu"], np + "/menu"))
                        menu_checks.append((n["menu"], np + "/menu"))
                    if (pack.manifest or {}).get("classification") == "canonical":
                        # D-048: canonical typed branches are offered beside a menu (CM-B1)
                        # and every accepted intent needs a match test (T03).
                        if "menu" not in n:
                            self.warn("W_INPUT_NO_MENU", ctx, np,
                                      "input {loc} has no menu: canonical typed inputs need \"choose instead\"",
                                      loc=Local(n["id"]))
                        for k, a in enumerate(n["accept"]):
                            self.canonical_accepts.append((a["intent"], ctx, f"{np}/accept/{k}/intent"))
                elif t == "branch":
                    for k, b in enumerate(n["branches"]):
                        bp = f"{np}/branches/{k}"
                        self.condition(b["if"], ctx, bp + "/if")
                        targets.append((b["next"], bp + "/next"))
                    targets.append((n["else"], np + "/else"))
                elif t == "encounter":
                    self.ref(("encounter",), n["encounter"], ctx, np + "/encounter")
                elif t == "stage":
                    self._stage_actions(n["actions"], ctx, np + "/actions")
                elif t == "view":
                    self.asset(n.get("image"), ctx, np + "/image")
                    self.text(n.get("title"), ctx, np + "/title")
                elif t == "jump":
                    self.ref(("dialogue",), n["dialogue"], ctx, np + "/dialogue")
                elif t == "call":
                    self.ref(("dialogue",), n["dialogue"], ctx, np + "/dialogue")
                    self.fragment_calls.append((n["dialogue"], ctx, np + "/dialogue"))
                for tgt, tp in targets:
                    if tgt not in nodes:
                        self.err("E_LOCAL_MISSING", ctx, tp, "node {loc} is not defined", loc=Local(tgt))
                    else:
                        edges[n["id"]].append(tgt)
            for tgt, tp in menu_checks:
                if tgt in nodes and dlg["nodes"][nodes[tgt]]["type"] != "choice":
                    self.err("E_INPUT_MENU", ctx, tp, "menu {loc} must be a choice node", loc=Local(tgt))
            if dlg["start"] not in nodes:
                self.err("E_LOCAL_MISSING", ctx, base + "/start", "start node {loc} is not defined",
                         loc=Local(dlg["start"]))
                continue
            reach = _reachable(dlg["start"], edges)
            for j, n in enumerate(dlg["nodes"]):
                if n["id"] not in reach:
                    self.warn("W_UNREACHABLE", ctx, f"{base}/nodes/{j}", "node {loc} is unreachable from start",
                              loc=Local(n["id"]))
            exits = [n for n in dlg["nodes"] if n["id"] in reach and n["type"] in ("end", "jump")]
            if not exits:
                self.warn("W_NO_EXIT", ctx, base, "no end or jump node is reachable from start")

    STAGE_NEEDS = {"face": ("who", "facing"), "move": ("who", "to"), "place": ("who", "to"),
                   "fade": ("color",), "wait": ("seconds",)}

    def _stage_actions(self, actions, ctx, ptr):
        """Staging actions (D-039): each `do` needs its own fields and no others."""
        for k, a in enumerate(actions):
            need = self.STAGE_NEEDS[a["do"]]
            for key in need:
                if key not in a:
                    self.err("E_STAGE_ACTION", ctx, f"{ptr}/{k}", "{do} needs {key}", do=a["do"], key=key)
            for key in a:
                if key != "do" and key not in need and not (a["do"] == "fade" and key == "seconds"):
                    self.warn("W_STAGE_FIELD", ctx, f"{ptr}/{k}/{key}", "{key} is ignored by {do}", key=key, do=a["do"])

    def _accept_slots(self, intent_id, wanted, ctx, ptr):
        """Answer routing by slot value (D-040): every named value must exist in the intent's formulations."""
        it = self.defs.get(intent_id)
        if it is None or it.type != "intent":
            return
        have = defaultdict(set)
        for fm in it.data.get("formulations", []):
            for sl in fm.get("slots", []):
                for v in sl.get("values", []):
                    if "value" in v:
                        have[sl["name"]].add(v["value"])
        for name, value in wanted.items():
            if value not in have.get(name, set()):
                self.err("E_SLOT_VALUE", ctx, f"{ptr}/{name}", "slot {loc} has no value {value} in {id}",
                         loc=Local(name), value=Local(value), id=Id(intent_id))

    def _walk_checkpoints(self, pack, f, d):
        """Stage checkpoints (D-043): every reference must resolve; reachability is tools/reachability.py."""
        for i, cp in enumerate(d["checkpoints"]):
            base = pointer("checkpoints", i)
            ctx = Ctx(pack, f, cp["id"])
            st = cp.get("state", {})
            for fid in st.get("flags", {}):
                self.ref(("flag",), fid, ctx, f"{base}/state/flags/{fid}")
            for cid in st.get("counters", {}):
                self.ref(("counter",), cid, ctx, f"{base}/state/counters/{cid}")
            for qid, q in st.get("quests", {}).items():
                self.ref(("quest",), qid, ctx, f"{base}/state/quests/{qid}")
                if "stage" in q:
                    self.local("quest_stage", qid, q["stage"], ctx, f"{base}/state/quests/{qid}/stage")
            for eid, oc in st.get("encounter_outcomes", {}).items():
                self.ref(("encounter",), eid, ctx, f"{base}/state/encounter_outcomes/{eid}")
                self.local("enc_outcome", eid, oc, ctx, f"{base}/state/encounter_outcomes/{eid}")
            for cid in st.get("relationships", {}):
                self.ref(("character",), cid, ctx, f"{base}/state/relationships/{cid}")
            self.destination(cp["start"], ctx, base + "/start")
            if "return_to" in cp:
                self.destination(cp["return_to"], ctx, base + "/return_to")
            for j, t in enumerate(cp["reach"]):
                tp = f"{base}/reach/{j}"
                self.ref(("map",), t["map"], ctx, tp + "/map")
                for key, kind in (("spawn", "map_spawn"), ("placement", "map_placement"), ("object", "map_object")):
                    if key in t:
                        self.local(kind, t["map"], t[key], ctx, f"{tp}/{key}")

    def _walk_encounters(self, pack, f, d):
        for i, enc in enumerate(d["encounters"]):
            base = pointer("encounters", i)
            ctx = Ctx(pack, f, enc["id"], encounter=enc)
            commands = set(enc["commands"])
            prof = enc.get("tuning_profile", "default")
            if self.tuning_profiles is not None and prof not in self.tuning_profiles:
                self.warn("W_TUNING_PROFILE", ctx, base + "/tuning_profile",
                          "tuning profile {p} is not defined in the engine tuning", p=Local(prof))
            self.text(enc.get("intro"), ctx, base + "/intro")
            for j, pid in enumerate(enc.get("participants", [])):
                self.ref(("character",), pid, ctx, f"{base}/participants/{j}")
            if "ally_hint" in enc:
                ah, ap = enc["ally_hint"], base + "/ally_hint"
                self.ref(("character",), ah["character"], ctx, ap + "/character")
                self.text(ah["text"], ctx, ap + "/text")
                if "conditions" in ah:
                    # Checked before the encounter starts: no meters or observations yet.
                    self.condition(ah["conditions"], Ctx(pack, f, enc["id"]), ap + "/conditions")
                if ah["character"] in enc.get("participants", []):
                    self.warn("W_ALLY_IS_PARTICIPANT", ctx, ap + "/character", "ally is also a participant")
            for group in ("observations", "responses", "outcomes"):
                seen = set()
                for j, it in enumerate(enc.get(group, [])):
                    if it["id"] in seen:
                        self.err("E_LOCAL_DUPLICATE", ctx, f"{base}/{group}/{j}/id",
                                 "{loc} is defined twice in {group}", loc=Local(it["id"]), group=group)
                    seen.add(it["id"])
            for j, o in enumerate(enc.get("observations", [])):
                op = f"{base}/observations/{j}"
                cmd = o.get("command", "observar")
                if cmd not in commands:
                    self.err("E_COMMAND_UNAVAILABLE", ctx, op, "observation uses command {cmd} which is not available",
                             cmd=cmd)
                self.text(o["text"], ctx, op + "/text")
                if "conditions" in o:
                    self.condition(o["conditions"], ctx, op + "/conditions")
                self.effects(o.get("effects"), ctx, op + "/effects")
            uses_intents = False
            for j, r in enumerate(enc.get("responses", [])):
                rp = f"{base}/responses/{j}"
                trig = r["trigger"]
                if "intent" in trig:
                    uses_intents = True
                    self.ref(("intent",), trig["intent"], ctx, rp + "/trigger/intent")
                    if enc["mode"] == "nonverbal":
                        self.warn("W_NONVERBAL_INTENT", ctx, rp + "/trigger",
                                  "nonverbal encounter has an intent-triggered response")
                elif trig["command"] not in commands:
                    self.err("E_COMMAND_UNAVAILABLE", ctx, rp + "/trigger",
                             "response uses command {cmd} which is not available", cmd=trig["command"])
                self.text(r.get("reply"), ctx, rp + "/reply")
                if "resolve" in r and r["resolve"] not in {o["id"] for o in enc["outcomes"]}:
                    self.err("E_LOCAL_MISSING", ctx, rp + "/resolve", "outcome {loc} is not defined in this encounter",
                             loc=Local(r["resolve"]))
                if "conditions" in r:
                    self.condition(r["conditions"], ctx, rp + "/conditions")
                self.effects(r.get("effects"), ctx, rp + "/effects")
            if (uses_intents or enc["mode"] != "nonverbal") and "on_unclear" not in enc:
                self.err("E_NO_CLARIFICATION", ctx, base,
                         "encounter accepts speech but has no on_unclear clarification")
            self.hints(enc.get("hints"), ctx, base + "/hints")
            for key in ("on_unclear", "on_unmatched"):
                if key in enc:
                    self.text(enc[key]["reply"], ctx, f"{base}/{key}/reply")
            withdraw_outcome = False
            resolved = {r["resolve"] for r in enc.get("responses", []) if "resolve" in r}
            for j, oc in enumerate(enc["outcomes"]):
                op = f"{base}/outcomes/{j}"
                if "when" in oc:
                    self.condition(oc["when"], ctx, op + "/when")
                elif oc["id"] not in resolved:
                    self.warn("W_OUTCOME_UNREACHABLE", ctx, op,
                              "outcome {loc} has no condition and no response resolves to it", loc=Local(oc["id"]))
                self.text(oc.get("text"), ctx, op + "/text")
                self.effects(oc.get("effects"), ctx, op + "/effects")
                res = oc["result"]
                withdraw_outcome |= res["safety"] == "withdrew"
                for k, rel in enumerate(res.get("relationship", [])):
                    self.ref(("character",), rel["character"], ctx, f"{op}/result/relationship/{k}/character")
                for k, ev in enumerate(res.get("evidence", [])):
                    ep = f"{op}/result/evidence/{k}"
                    self.ref(("guide_entry",), ev["entry"], ctx, ep + "/entry")
                    self.local("guide_part", ev["entry"], ev["part"], ctx, ep + "/part")
                    self.guide_unlocks.add((ev["entry"], ev["part"]))
            if "retirarse" not in commands:
                self.warn("W_NO_WITHDRAW", ctx, base + "/commands", "encounter does not offer retirarse")
            elif not withdraw_outcome:
                self.warn("W_NO_WITHDRAW_OUTCOME", ctx, base + "/outcomes",
                          "retirarse is available but no outcome has safety withdrew")

    def _walk_world(self, pack, f, d):
        def realm_of(region_id):
            r = self.defs.get(region_id)
            return r.data.get("realm") if r is not None and r.type == "region" else None

        for i, r in enumerate(d.get("regions", [])):
            base, ctx = pointer("regions", i), Ctx(pack, f, r["id"])
            self.text(r.get("name"), ctx, base + "/name")
            if "parent" in r:
                self.ref(("region",), r["parent"], ctx, base + "/parent")
                if r["parent"] == r["id"]:
                    self.err("E_WORLD_CYCLE", ctx, base + "/parent", "region is its own parent")
                elif realm_of(r["parent"]) not in (None, r["realm"]):
                    self.err("E_WORLD_REALM", ctx, base + "/parent", "parent region {id} is in another realm",
                             id=Id(r["parent"]))
            for j, m in enumerate(r.get("maps", [])):
                self.ref(("map",), m, ctx, f"{base}/maps/{j}")
                other = self.region_maps.setdefault(m, r["id"])
                if other != r["id"]:
                    self.err("E_WORLD_MAP_REGION", ctx, f"{base}/maps/{j}", "map {id} already belongs to region {other}",
                             id=Id(m), other=Id(other))
        for i, loc in enumerate(d.get("locations", [])):
            base, ctx = pointer("locations", i), Ctx(pack, f, loc["id"])
            self.text(loc.get("name"), ctx, base + "/name")
            self.ref(("region",), loc["region"], ctx, base + "/region")
            if "map" in loc:
                self.ref(("map",), loc["map"], ctx, base + "/map")
        for i, inh in enumerate(d.get("inhabitants", [])):
            base, ctx = pointer("inhabitants", i), Ctx(pack, f, inh["id"])
            self.text(inh.get("name"), ctx, base + "/name")
            self.ref(("location", "region"), inh["home"], ctx, base + "/home")
            if "character" in inh:
                self.ref(("character",), inh["character"], ctx, base + "/character")
        for i, sp in enumerate(d.get("specimens", [])):
            base, ctx = pointer("specimens", i), Ctx(pack, f, sp["id"])
            self.text(sp.get("name"), ctx, base + "/name")
            for j, rid in enumerate(sp["regions"]):
                self.ref(("region",), rid, ctx, f"{base}/regions/{j}")
                realm = realm_of(rid)
                if sp["realm"] != "both" and realm not in (None, sp["realm"]):
                    self.err("E_WORLD_REALM", ctx, f"{base}/regions/{j}",
                             "region {id} is in the {realm} realm, specimen is {mine}", id=Id(rid), realm=realm,
                             mine=sp["realm"])
            if "guide_entry" in sp:
                self.ref(("guide_entry",), sp["guide_entry"], ctx, base + "/guide_entry")
            for j, e in enumerate(sp.get("encounters", [])):
                self.ref(("encounter",), e, ctx, f"{base}/encounters/{j}")
            if "sprite" in sp:
                self.ref(("sprite",), sp["sprite"], ctx, base + "/sprite")
        for i, ds in enumerate(d.get("discoveries", [])):
            base, ctx = pointer("discoveries", i), Ctx(pack, f, ds["id"])
            self.text(ds.get("name"), ctx, base + "/name")
            self.ref(("location",), ds["location"], ctx, base + "/location")
            if "specimen" in ds:
                self.ref(("specimen",), ds["specimen"], ctx, base + "/specimen")
            elif ds["type"] == "specimen":
                self.warn("W_DISCOVERY_SPECIMEN", ctx, base, "specimen discovery names no specimen")

    def _walk_world_plan(self, pack, f, d):
        self.painted.walk_plan(lambda owner: Ctx(pack, f, owner), d)

    def _walk_painted(self, pack, f, d):
        self.painted.walk_painted(lambda owner: Ctx(pack, f, owner), d)

    def _walk_routines(self, pack, f, d):
        self.routines.walk(lambda owner: Ctx(pack, f, owner), d)

    def _walk_curriculum(self, pack, f, d):
        orders = {}
        for i, st in enumerate(d.get("stages", [])):
            base, ctx = pointer("stages", i), Ctx(pack, f, st["id"])
            self.text(st.get("name"), ctx, base + "/name")
            if st["order"] in orders:
                self.err("E_CURRICULUM_ORDER", ctx, base + "/order", "stage order is already used by {other}",
                         other=Id(orders[st["order"]]))
            orders.setdefault(st["order"], st["id"])
        for i, item in enumerate(d.get("inventory", [])):
            base, ctx = pointer("inventory", i), Ctx(pack, f, item["ref"])
            self.ref(("stage",), item["stage"], ctx, base + "/stage")
            key = (item["type"], item["ref"])
            if key in self.inventory:
                self.err("E_CURRICULUM_DUPLICATE", ctx, base + "/ref", "{id} is already in the inventory",
                         id=Id(item["ref"]))
            else:
                self.inventory[key] = (ctx, base, item)
            self.inventory_checks.append((item, ctx, base))
            for j, t in enumerate(item.get("targets", [])):
                if "by_stage" in t:
                    self.ref(("stage",), t["by_stage"], ctx, f"{base}/targets/{j}/by_stage")
                if item["tier"] == "receptive" and t["skill"] in PRODUCTION_SKILLS:
                    self.warn("W_CURRICULUM_TIER", ctx, f"{base}/targets/{j}/skill",
                              "receptive item has a production target")
        for i, c in enumerate(d.get("competencies", [])):
            base, ctx = pointer("competencies", i), Ctx(pack, f, c["id"])
            self.text(c.get("name"), ctx, base + "/name")
            self.ref(("stage",), c["stage"], ctx, base + "/stage")
            for j, r in enumerate(c["items"]):
                self.competency_items.append((r, ctx, f"{base}/items/{j}"))

    def _check_curriculum(self):
        type_names = {"unit": "lexical unit", "intent": "intent"}
        for item, ctx, base in self.inventory_checks:
            ident, want = item["ref"], item["type"]
            target = self.defs.get(ident)
            self.used_ids.add(ident)
            stage = self.defs.get(item["stage"])
            for j, t in enumerate(item.get("targets", [])):
                by = self.defs.get(t.get("by_stage", ""))
                if stage and by and stage.type == by.type == "stage" and by.data["order"] < stage.data["order"]:
                    self.warn("W_CURRICULUM_ORDER", ctx, f"{base}/targets/{j}/by_stage",
                              "target stage comes before the item's first stage")
            if target is None:
                if item.get("status", "planned") == "authored":
                    self.err("E_REF_MISSING", ctx, base + "/ref", "{id} is not defined", id=Id(ident))
                continue
            if target.type != want:
                self.err("E_REF_TYPE", ctx, base + "/ref", "{id} is a {actual}, expected {expected}", id=Id(ident),
                         actual=target.type, expected=type_names[want])
            elif item.get("status", "planned") == "planned":
                self.warn("W_CURRICULUM_STATUS", ctx, base + "/status", "{id} is defined; set status authored",
                          id=Id(ident))
        refs = {r for (_, r) in self.inventory}
        for r, ctx, ptr in self.competency_items:
            if r not in refs:
                self.err("E_CURRICULUM_ITEM", ctx, ptr, "{id} is not in the curriculum inventory", id=Id(r))

    def _walk_field_guide(self, pack, f, d):
        numbers = {}
        for i, e in enumerate(d["entries"]):
            base = pointer("entries", i)
            ctx = Ctx(pack, f, e["id"])
            self.text(e["name"], ctx, base + "/name")
            if "number" in e:
                if e["number"] in numbers:
                    self.warn("W_DUPLICATE_NUMBER", ctx, base + "/number", "entry number is used by {other}",
                              other=Id(numbers[e["number"]]))
                numbers.setdefault(e["number"], e["id"])
            seen = set()
            for group in ("original", "evidence", "revised", "illustrations", "manifestations"):
                for j, part in enumerate(e.get(group, [])):
                    if part["id"] in seen:
                        self.err("E_LOCAL_DUPLICATE", ctx, f"{base}/{group}/{j}/id",
                                 "part {loc} is defined twice in this entry", loc=Local(part["id"]))
                    seen.add(part["id"])
            orig = {p["id"] for p in e.get("original", [])}
            evid = {p["id"] for p in e.get("evidence", [])}
            for group in ("original", "evidence", "revised"):
                for j, part in enumerate(e.get(group, [])):
                    self.text(part["text"], ctx, f"{base}/{group}/{j}/text")
            for j, part in enumerate(e.get("evidence", [])):
                for key in ("supports", "contradicts"):
                    for k, loc in enumerate(part.get(key, [])):
                        if loc not in orig:
                            self.err("E_LOCAL_MISSING", ctx, f"{base}/evidence/{j}/{key}/{k}",
                                     "original part {loc} is not defined in this entry", loc=Local(loc))
            for j, part in enumerate(e.get("revised", [])):
                for k, loc in enumerate(part["based_on"]):
                    if loc not in evid:
                        self.err("E_LOCAL_MISSING", ctx, f"{base}/revised/{j}/based_on/{k}",
                                 "evidence part {loc} is not defined in this entry", loc=Local(loc))
            for j, ill in enumerate(e.get("illustrations", [])):
                self.asset(ill["asset"], ctx, f"{base}/illustrations/{j}/asset")
            for j, m in enumerate(e.get("manifestations", [])):
                self.condition(m["when"], ctx, f"{base}/manifestations/{j}/when")
            for j, v in enumerate(e.get("vocabulary", [])):
                self.ref(("unit", "intent"), v, ctx, f"{base}/vocabulary/{j}")
            for j, v in enumerate(e.get("encounters", [])):
                self.ref(("encounter",), v, ctx, f"{base}/encounters/{j}")

    def _walk_quests(self, pack, f, d):
        for i, q in enumerate(d["quests"]):
            base = pointer("quests", i)
            ctx = Ctx(pack, f, q["id"])
            self.text(q["title"], ctx, base + "/title")
            crit = q.get("critical", False)
            if "start_when" in q:
                self.condition(q["start_when"], ctx, base + "/start_when")
                self.quest_starters.add(q["id"])
                if crit:
                    self.critical(q["start_when"], ctx, base + "/start_when")
            self.effects(q.get("on_complete"), ctx, base + "/on_complete")
            stages, edges = {}, defaultdict(list)
            for j, s in enumerate(q["stages"]):
                if s["id"] in stages:
                    self.err("E_LOCAL_DUPLICATE", ctx, f"{base}/stages/{j}/id", "stage {loc} is defined twice",
                             loc=Local(s["id"]))
                stages.setdefault(s["id"], s)
            for j, s in enumerate(q["stages"]):
                sp = f"{base}/stages/{j}"
                self.text(s.get("summary"), ctx, sp + "/summary")
                self.effects(s.get("on_enter"), ctx, sp + "/on_enter")
                obj_seen = set()
                for k, o in enumerate(s.get("objectives", [])):
                    if o["id"] in obj_seen:
                        self.err("E_LOCAL_DUPLICATE", ctx, f"{sp}/objectives/{k}/id",
                                 "objective {loc} is defined twice", loc=Local(o["id"]))
                    obj_seen.add(o["id"])
                    self.text(o["text"], ctx, f"{sp}/objectives/{k}/text")
                    self.condition(o["complete_when"], ctx, f"{sp}/objectives/{k}/complete_when")
                    if crit:
                        self.critical(o["complete_when"], ctx, f"{sp}/objectives/{k}/complete_when")
                # Transitions of one stage act as alternatives: together they may cover every outcome.
                branch_cover = {}
                for n in s.get("next", []):
                    if n["when"]["op"] == "encounter_outcome":
                        branch_cover.setdefault(n["when"]["encounter"], set()).add(n["when"]["outcome"])
                for k, n in enumerate(s.get("next", [])):
                    self.condition(n["when"], ctx, f"{sp}/next/{k}/when")
                    if crit:
                        self.critical(n["when"], ctx, f"{sp}/next/{k}/when", branch_cover)
                    if n["stage"] not in stages:
                        self.err("E_LOCAL_MISSING", ctx, f"{sp}/next/{k}/stage", "stage {loc} is not defined",
                                 loc=Local(n["stage"]))
                    else:
                        edges[s["id"]].append(n["stage"])
                if "terminal" in s and s.get("next"):
                    self.warn("W_TERMINAL_HAS_NEXT", ctx, sp, "terminal stage has transitions")
                if "terminal" not in s and not s.get("next"):
                    self.err("E_DEAD_END", ctx, sp, "non-terminal stage {loc} has no transitions",
                             loc=Local(s["id"]))
            if q["start"] not in stages:
                self.err("E_LOCAL_MISSING", ctx, base + "/start", "start stage {loc} is not defined",
                         loc=Local(q["start"]))
                continue
            if not any("terminal" in s for s in q["stages"]):
                self.err("E_NO_TERMINAL", ctx, base + "/stages", "quest has no terminal stage")
            reach = _reachable(q["start"], edges)
            for j, s in enumerate(q["stages"]):
                if s["id"] not in reach:
                    self.warn("W_UNREACHABLE", ctx, f"{base}/stages/{j}", "stage {loc} is unreachable from start",
                              loc=Local(s["id"]))

    def _walk_lexicon(self, pack, f, d):
        pairs = d.get("minimal_pairs", [])
        for i, mp in enumerate(pairs):
            ctx = Ctx(pack, f, mp["id"])
            self.minimal_pair_forms.append(mp["forms"])
            normed = {normalize.normalize(x) for x in mp["forms"]}
            if len(normed) != 1:
                self.err("E_MINIMAL_PAIR", ctx, pointer("minimal_pairs", i, "forms"),
                         "minimal pair forms must differ only by accents")
        for i, u in enumerate(d.get("units", [])):
            self.text(u["gloss"], Ctx(pack, f, u["id"]), pointer("units", i, "gloss"))
        for i, it in enumerate(d.get("intents", [])):
            ip = pointer("intents", i)
            ctx = Ctx(pack, f, it["id"])
            self.text(it["meaning"], ctx, ip + "/meaning")
            for j, fm in enumerate(it["formulations"]):
                fp = f"{ip}/formulations/{j}"
                fctx = Ctx(pack, f, fm["id"])
                self.formulation_texts.append((fm["id"], it["id"], fm["text"], fctx, fp))
                self.text(fm.get("meaning"), fctx, fp + "/meaning")
                self.asset(fm.get("audio"), fctx, fp + "/audio")
                for k, u in enumerate(fm.get("lexicon", [])):
                    self.ref(("unit",), u, fctx, f"{fp}/lexicon/{k}")
                used = set(SLOT_RE.findall(fm["text"]))
                declared = [s["name"] for s in fm.get("slots", [])]
                for name in sorted(used - set(declared)):
                    self.err("E_SLOT", fctx, fp + "/text", "slot {loc} is used but not declared", loc=Local(name))
                for k, name in enumerate(declared):
                    if name not in used:
                        self.err("E_SLOT", fctx, f"{fp}/slots/{k}", "slot {loc} is declared but not used",
                                 loc=Local(name))
                    if declared.count(name) > 1 and declared.index(name) != k:
                        self.err("E_SLOT", fctx, f"{fp}/slots/{k}", "slot {loc} is declared twice", loc=Local(name))
                for k, s in enumerate(fm.get("slots", [])):
                    vids = [v["value"] for v in s["values"] if "value" in v]
                    for vid in sorted({x for x in vids if vids.count(x) > 1}):
                        self.err("E_SLOT", fctx, f"{fp}/slots/{k}", "value {loc} is listed twice", loc=Local(vid))
                    for m, v in enumerate(s["values"]):
                        for n, u in enumerate(v.get("lexicon", [])):
                            self.ref(("unit",), u, fctx, f"{fp}/slots/{k}/values/{m}/lexicon/{n}")
                neg = normalize.has_negation(SLOT_RE.sub(" ", fm["text"]))
                if neg != fm.get("negated", False):
                    self.warn("W_NEGATION", fctx, fp, "negation words and the negated flag disagree")

    # ------------------------------------------------------------------ resolution
    def _resolve_refs(self):
        for types, ident, ctx, ptr in self.refs:
            self.used_ids.add(ident)
            target = self.defs.get(ident)
            if target is None:
                if ident in self.renamed:
                    self.err("E_REF_RENAMED", ctx, ptr, "{id} was renamed to {new}", id=Id(ident),
                             new=Id(self.renamed[ident]))
                elif ident in self.retired:
                    self.err("E_REF_RETIRED", ctx, ptr, "{id} is retired", id=Id(ident))
                else:
                    self.err("E_REF_MISSING", ctx, ptr, "{id} is not defined", id=Id(ident))
                continue
            if target.type not in types:
                self.err("E_REF_TYPE", ctx, ptr, "{id} is a {actual}, expected {expected}", id=Id(ident),
                         actual=target.type, expected=" or ".join(types))
            vis = self.visible.get(ctx.pack.id)
            if vis is not None and target.pack.id not in vis:
                self.err("E_REF_SCOPE", ctx, ptr, "{id} belongs to pack {other} which is not a dependency",
                         id=Id(ident), other=Id(target.pack.id))

        for sid, anim, ctx, ptr in self.object_sprites:
            target = self.defs.get(sid)
            if target is None or target.type != "sprite":
                continue  # reported above
            cls = target.data.get("class")
            if cls not in ("creature", "prop"):
                self.err("E_MAP_OBJECT_SPRITE", ctx, ptr + "/sprite",
                         "sprite {id} is class {cls}; map objects take creature or prop sprites", id=Id(sid), cls=cls)
            if anim not in target.data.get("animations", {}):
                self.err("E_MAP_OBJECT_SPRITE", ctx, ptr + ("/animation" if anim != "idle" else "/sprite"),
                         "sprite {id} has no animation {anim}", id=Id(sid), anim=Local(anim))

        for kind, parent, loc, ctx, ptr in self.local_refs:
            target = self.defs.get(parent)
            if target is None:
                continue  # parent already reported
            data = target.data
            if kind == "quest_stage" and target.type == "quest":
                names = {s.get("id") for s in data.get("stages", [])}
                what = "stage"
            elif kind == "guide_part" and target.type == "guide_entry":
                names = {p.get("id") for g in ("original", "evidence", "revised", "illustrations", "manifestations")
                         for p in data.get(g, [])}
                what = "part"
            elif kind == "map_spawn" and target.type == "map":
                names = {s.get("id") for s in data.get("spawns", [])}
                what = "spawn"
            elif kind in ("map_placement", "map_object") and target.type == "map":
                names = {p.get("id") for p in data.get("placements" if kind == "map_placement" else "objects", [])}
                what = "placement" if kind == "map_placement" else "object"
            elif kind == "enc_outcome" and target.type == "encounter":
                names = {o.get("id") for o in data.get("outcomes", [])}
                what = "outcome"
            else:
                continue
            if loc not in names:
                self.err("E_LOCAL_MISSING", ctx, ptr, "{what} {loc} is not defined in {id}", what=what,
                         loc=Local(loc), id=Id(parent))

        self.missing_en: Counter = Counter()
        self.packs_without_primary = set()
        primary, en = self.strings.get(PRIMARY_LOCALE, {}), self.strings.get("en", {})
        has_primary = {p.id for (p, _) in primary.values()}
        for key, ctx, ptr in self.text_refs:
            self.used_ids.add(key)
            if key not in primary:
                if ctx.pack.id not in has_primary:
                    if ctx.pack.id not in self.packs_without_primary:
                        self.packs_without_primary.add(ctx.pack.id)
                        self.err("E_STRINGS_TABLE_MISSING", ctx.pack, "",
                                 "pack references text but has no " + PRIMARY_LOCALE + " string table",
                                 file="strings/")
                    continue
                self.err("E_STRING_MISSING", ctx, ptr, "string key {id} is missing from " + PRIMARY_LOCALE,
                         id=Id(key))
            if key not in en:
                self.missing_en[ctx.pack.id] += 1

    def _check_realms(self):
        def realm(mid):
            d = self.defs.get(mid)
            return d.data.get("realm", "waking") if d is not None and d.type == "map" else None

        for mid, want, source, ctx, ptr in self.realm_checks:
            got = realm(mid)
            if want is None:
                want = realm(source)
            if got is not None and want is not None and got != want:
                self.err("E_MAP_REALM", ctx, ptr, "map {id} is in the {got} realm, expected {want}",
                         id=Id(mid), got=got, want=want)

    def _check_ambiguity(self):
        """Formulations of different intents must never normalize to the same text when one pack
        can see both intents (D-045). A dialogue or encounter only offers intents its own pack can
        see (itself and its dependencies, E_REF_SCOPE), so packs that no loaded pack sees together,
        such as a sandbox pack and an unrelated canonical pack, never compete at one prompt."""
        protected = normalize.protected_forms(self.minimal_pair_forms)
        scopes = [vis | {pid} for pid, vis in self.visible.items()]

        def co_visible(a, b):
            if a == b:
                return True
            if a not in self.visible or b not in self.visible:
                return True  # manifest problems: stay strict
            return any(a in s and b in s for s in scopes)

        seen = defaultdict(list)  # normalized text -> [(formulation, intent, pack)]
        for fid, intent, text, ctx, ptr in self.formulation_texts:
            key = normalize.normalize(text, protected)
            pid = ctx.pack.id
            for prev_fid, prev_intent, prev_pid in seen[key]:
                if not co_visible(pid, prev_pid):
                    continue
                if prev_intent != intent:
                    self.err("E_AMBIGUOUS_FORMULATION", ctx, ptr + "/text",
                             "matches the same normalized input as {other} of intent {intent}",
                             other=Id(prev_fid), intent=Id(prev_intent))
                else:
                    self.warn("W_DUPLICATE_FORMULATION", ctx, ptr + "/text",
                              "duplicates {other} after normalization", other=Id(prev_fid))
                break
            seen[key].append((fid, intent, pid))

    def _check_calls(self):
        for did, ctx, ptr in self.fragment_calls:
            d = self.defs.get(did)
            if d and d.type == "dialogue" and not d.data.get("fragment", False):
                self.warn("W_CALL_NOT_FRAGMENT", ctx, ptr, "{id} is called but not marked as a fragment", id=Id(did))

    def _check_voice_keys(self, packs):
        """Voice files (assets/audio/voice/<locale>/<key>.ogg, lower case, '-' and '.' as '_') must name a string key.
        Slow takes live in assets/audio/voice/<locale>/slow/<key>.ogg under the same rule."""
        names = {loc.lower().replace("-", "_"): {k.lower().replace(".", "_") for k in table}
                 for loc, table in self.strings.items()}
        for pack in packs:
            for rel in pack.asset_files:
                parts = rel.split("/")
                if len(parts) == 6 and parts[4] == "slow":
                    parts = parts[:4] + parts[5:]
                if len(parts) != 5 or parts[:3] != ["assets", "audio", "voice"]:
                    continue
                stem = parts[4].rsplit(".", 1)[0]
                if stem not in names.get(parts[3], set()):
                    self.err("E_VOICE_KEY", pack, "", "voice file names no {loc} string key", file=rel, loc=parts[3])

    def _run_match_tests(self):
        """Exact matching after normalization, with slots expanded. Fuzzy cases ('unclear') are skipped."""
        if not self.match_cases:
            return
        protected = normalize.protected_forms(self.minimal_pair_forms)
        table = defaultdict(set)  # normalized text -> intent ids
        for fid, intent, text, ctx, ptr in self.formulation_texts:
            fm = self.defs[fid].data if fid in self.defs else {}
            for surface in _expand(text, fm.get("slots", [])):
                table[normalize.normalize(surface, protected)].add(intent)
        for case, ctx, ptr in self.match_cases:
            stats = self.match_stats[ctx.pack.id]
            expect = case["expect"]
            if expect.get("result") == "unclear":
                stats["skipped"] += 1
                continue
            visible = self.visible.get(ctx.pack.id, {ctx.pack.id})
            hits = {i for i in table.get(normalize.normalize(case["input"], protected), set())
                    if i in self.defs and self.defs[i].pack.id in visible}
            if "candidates" in case:
                hits &= set(case["candidates"])
            got = next(iter(hits)) if len(hits) == 1 else ("no_match" if not hits else "ambiguous")
            want = expect.get("intent") or expect.get("result")
            if got == want:
                stats["passed"] += 1
            else:
                stats["failed"] += 1
                self.err("E_MATCH_TEST", ctx, ptr, "case {loc} expected {want}, got {got}", loc=Local(case["id"]),
                         want=Id(want) if "intent" in expect else want,
                         got=Id(got) if got not in ("no_match", "ambiguous") else got)

    def _check_untested_accepts(self):
        """D-048: a canonical input's accepted intent needs a match test case expecting it."""
        tested = defaultdict(set)  # intent -> packs holding a case that expects it
        for case, ctx, _ptr in self.match_cases:
            if "intent" in case["expect"]:
                tested[case["expect"]["intent"]].add(ctx.pack.id)
        for intent, ctx, ptr in self.canonical_accepts:
            visible = self.visible.get(ctx.pack.id, {ctx.pack.id})
            if not tested.get(intent, set()) & visible:
                self.warn("W_INPUT_UNTESTED", ctx, ptr, "accepted intent {id} has no match test case",
                          id=Id(intent))

    def _check_unused(self, packs):
        # Unused checks need every document walked; skip packs with schema failures to avoid noise.
        partial = {p.id for p in packs if any(not d.schema_ok for d in p.documents)}
        for p in packs:
            if p.id in partial:
                self.warn("W_PARTIAL", p, "", "unused and unlock checks skipped until schema errors are fixed",
                          file="")
        for ident, d in self.defs.items():
            if d.pack.id in partial:
                continue
            ctx = Ctx(d.pack, d.file, ident)
            if d.type in ("flag", "counter") and ident not in self.used_ids:
                self.warn("W_UNUSED_STATE", ctx, d.ptr, "{t} is declared but never used", t=d.type)
            elif d.type == "quest" and ident not in self.quest_starters:
                self.warn("W_QUEST_NEVER_STARTS", ctx, d.ptr, "no start_when or effect ever starts this quest")
            elif d.type == "guide_entry":
                unlocked_parts = {p for (e, p) in self.guide_unlocks if e == ident}
                if not unlocked_parts:
                    self.warn("W_GUIDE_LOCKED", ctx, d.ptr, "no effect ever unlocks this entry")
                    continue
                for g in ("original", "evidence", "revised", "illustrations"):
                    for j, part in enumerate(d.data.get(g, [])):
                        if part.get("id") not in unlocked_parts:
                            self.warn("W_GUIDE_LOCKED", ctx, f"{d.ptr}/{g}/{j}",
                                      "part {loc} is never unlocked", loc=Local(part.get("id", "")))
        for locale, table in self.strings.items():
            if locale != PRIMARY_LOCALE:
                continue
            for key, (pack, f) in table.items():
                if pack.id not in partial and key not in self.used_ids:
                    self.warn("W_STRING_UNUSED", pack, pointer("strings", key), "string key {id} is never referenced",
                              file=f, id=Id(key))
                if (pack.manifest or {}).get("classification") == "canonical" and key not in self.strings.get("en", {}):
                    self.warn("W_STRING_NO_EN", pack, pointer("strings", key),
                              "string key {id} has no en text (D-050 tester English shows a marker)",
                              file=f, id=Id(key))

    # ------------------------------------------------------------------ stats
    def _stats(self, packs):
        out = {}
        for p in packs:
            counts = Counter()
            review = Counter()
            for d in self.defs.values():
                if d.pack is p:
                    counts[DEF_TYPE_LABELS[d.type]] += 1
                    if d.type in ("unit", "formulation"):
                        review[d.data.get("review_status", "unknown")] += 1
            strings = {loc: sum(1 for (pk, _) in t.values() if pk is p) for loc, t in self.strings.items()}
            out[p.id] = {
                "documents": len(p.documents),
                "counts": dict(sorted(counts.items())),
                "review_status": dict(sorted(review.items())),
                "strings": dict(sorted(strings.items())),
                "text_refs_missing_en": self.missing_en.get(p.id, 0),
            }
            if self.art.stats.get(p.id):
                out[p.id]["assets"] = self.art.stats[p.id]
            inv = Counter()
            for (_, _), (ctx, _, item) in self.inventory.items():
                if ctx.pack is p:
                    inv[f"{item['tier']}.{item.get('status', 'planned')}"] += 1
            if inv:
                out[p.id]["curriculum_inventory"] = dict(sorted(inv.items()))
            if self.match_stats.get(p.id):
                out[p.id]["match_tests"] = dict(sorted(self.match_stats[p.id].items()))
        return out


def _expand(text, slots, limit=500):
    """All surface forms of a formulation, slots filled with their listed values."""
    forms = [text]
    for slot in slots:
        marker = "{" + slot["name"] + "}"
        forms = [f.replace(marker, v["text"]) for f in forms for v in slot["values"]][:limit]
    return forms


def _reachable(start, edges):
    seen, stack = set(), [start]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(edges.get(cur, []))
    return seen
