## Player Field Guide runtime (T-11c, D-025). UI-agnostic: reads Field Guide entries from the
## registry and what the player has unlocked from GameState.guide (unlock_guide effects and
## encounter outcome evidence), and builds views for a guide screen.
##
## - Three layers never overwrite each other: `original` (the father's account), `evidence`
##   (what the player found), `revised` (the player's interpretation). Only unlocked parts are
##   shown; locked parts show up as counts.
## - Links between parts (`supports`, `contradicts`, `based_on`) are shown only between parts
##   the player has unlocked. An original part with an unlocked contradicting evidence part is
##   `contested`; one with supporting evidence is `supported`; it can be both. Nothing resolves
##   a contradiction: every part stays visible.
## - Illustrations unlock like parts (unlock_guide with the illustration ID as `part`).
## - Manifestations are conditions; active_manifestations() evaluates them for world code.
## - Parts the player has not looked at yet are `new` until mark_seen(). The seen set is this
##   system's save section ("field_guide"). Quiet parts (D-035: entry `quiet`, or unlocked by
##   `unlock_guide` with `quiet`) are never `new`, so a hidden discovery shows no marker.
## - debug_summary() reports counts per entry; entry IDs of sealed packs are hashed the way the
##   validator does ("sealed:" + 10 hex of sha256).
class_name FieldGuide
extends RefCounted

const SYSTEM_ID := "field_guide"
const LAYERS := ["original", "evidence", "revised"]

var registry: ContentRegistry
var state: GameState
## entry id -> {part id: true} for parts the player has looked at
var seen: Dictionary = {}


func _init(reg: ContentRegistry, st: GameState) -> void:
	registry = reg
	state = st


func reset() -> void:
	seen.clear()


func is_discovered(entry_id: String) -> bool:
	return bool(state.guide.get(entry_id, {}).get("discovered", false))


func is_unlocked(entry_id: String, part_id: String) -> bool:
	return state.guide.get(entry_id, {}).get("parts", {}).has(part_id)


## Discovered entries, by number then ID: [{id, number, category, name, unlocked, total, new}].
func entries() -> Array:
	var out: Array = []
	for id in registry.guide_entries:
		if not is_discovered(id):
			continue
		var e: Dictionary = registry.guide_entries[id]
		var c := _counts(e)
		out.append({"id": id, "number": int(e.get("number", -1)), "category": str(e.get("category", "other")),
			"name": registry.text(str(e.get("name", ""))), "unlocked": c[0], "total": c[1], "new": c[2] > 0})
	out.sort_custom(func(a, b):
		if a["number"] != b["number"]:
			return a["number"] >= 0 and (b["number"] < 0 or a["number"] < b["number"])
		return str(a["id"]) < str(b["id"]))
	return out


## Number of discovered entries with parts the player has not looked at yet.
func new_count() -> int:
	var n := 0
	for e in entries():
		if e["new"]:
			n += 1
	return n


## Full page for one discovered entry, or {} when it is not discovered.
## {id, number, category, name, layers: {original|evidence|revised: [part]}, locked:
##  {layer: count}, illustrations: [{id, asset, layer}], vocabulary: [id], encounters: [id]}
## part = {id, topic, text, new, and by layer: source, supports, contradicts (evidence);
##   supported_by, contested_by, contested, supported (original); based_on (revised)}
func entry_view(entry_id: String) -> Dictionary:
	if not is_discovered(entry_id):
		return {}
	var e: Dictionary = registry.guide_entries.get(entry_id, {})
	var layers := {}
	var locked := {}
	for layer in LAYERS:
		layers[layer] = []
		locked[layer] = 0
		for p in e.get(layer, []):
			var pid := str(p.get("id", ""))
			if not is_unlocked(entry_id, pid):
				locked[layer] += 1
				continue
			var v := {"id": pid, "topic": str(p.get("topic", "other")), "text": registry.text(str(p.get("text", ""))),
				"new": _is_new(entry_id, pid)}
			match layer:
				"evidence":
					v["source"] = str(p.get("source", "other"))
					v["supports"] = _unlocked_only(entry_id, p.get("supports", []))
					v["contradicts"] = _unlocked_only(entry_id, p.get("contradicts", []))
				"revised":
					v["based_on"] = _unlocked_only(entry_id, p.get("based_on", []))
			layers[layer].append(v)
	for o in layers["original"]:
		o["supported_by"] = []
		o["contested_by"] = []
		for ev in layers["evidence"]:
			if o["id"] in ev["supports"]:
				o["supported_by"].append(ev["id"])
			if o["id"] in ev["contradicts"]:
				o["contested_by"].append(ev["id"])
		o["supported"] = not o["supported_by"].is_empty()
		o["contested"] = not o["contested_by"].is_empty()
	var pics: Array = []
	for il in e.get("illustrations", []):
		if is_unlocked(entry_id, str(il.get("id", ""))):
			pics.append({"id": str(il["id"]), "asset": str(il.get("asset", "")), "layer": str(il.get("layer", "original"))})
	return {"id": entry_id, "number": int(e.get("number", -1)), "category": str(e.get("category", "other")),
		"name": registry.text(str(e.get("name", ""))), "layers": layers, "locked": locked,
		"illustrations": pics, "vocabulary": e.get("vocabulary", []).duplicate(),
		"encounters": e.get("encounters", []).duplicate()}


## Marks every unlocked part of an entry as looked at (the screen calls this on opening it).
func mark_seen(entry_id: String) -> void:
	var e: Dictionary = registry.guide_entries.get(entry_id, {})
	var s: Dictionary = seen.get_or_add(entry_id, {})
	for layer in LAYERS + ["illustrations"]:
		for p in e.get(layer, []):
			var pid := str(p.get("id", ""))
			if is_unlocked(entry_id, pid):
				s[pid] = true


## Manifestation IDs of an entry whose conditions hold now. For world code, not the screen.
func active_manifestations(entry_id: String) -> Array:
	var out: Array = []
	for m in registry.guide_entries.get(entry_id, {}).get("manifestations", []):
		if state.check(m.get("when")):
			out.append(str(m.get("id", "")))
	return out


## Spoiler-safe counts for logs and debug overlays: [{entry, unlocked, total}], sealed IDs hashed.
func debug_summary() -> Array:
	var out: Array = []
	for id in registry.guide_entries:
		if not is_discovered(id):
			continue
		var e: Dictionary = registry.guide_entries[id]
		var c := _counts(e)
		var pid := str(e.get("_pack", ""))
		var sealed: bool = registry.packs.get(pid, {}).get("manifest", {}).get("visibility") == "sealed"
		out.append({"entry": sealed_hash(id) if sealed else id, "unlocked": c[0], "total": c[1]})
	return out


static func sealed_hash(value: String) -> String:
	return "sealed:" + value.sha256_text().substr(0, 10)


## [unlocked parts, total parts, unseen unlocked parts] over layers and illustrations.
func _counts(e: Dictionary) -> Array:
	var id := str(e.get("id", ""))
	var unlocked := 0
	var total := 0
	var fresh := 0
	for layer in LAYERS + ["illustrations"]:
		for p in e.get(layer, []):
			total += 1
			var pid := str(p.get("id", ""))
			if is_unlocked(id, pid):
				unlocked += 1
				if _is_new(id, pid):
					fresh += 1
	return [unlocked, total, fresh]


## Unlocked, not looked at, and not quiet.
func _is_new(entry_id: String, part_id: String) -> bool:
	if seen.get(entry_id, {}).has(part_id):
		return false
	if bool(registry.guide_entries.get(entry_id, {}).get("quiet", false)):
		return false
	return not state.guide.get(entry_id, {}).get("quiet", {}).has(part_id)


func _unlocked_only(entry_id: String, ids: Array) -> Array:
	var out: Array = []
	for i in ids:
		if is_unlocked(entry_id, str(i)):
			out.append(str(i))
	return out


# --- Saves (SaveSystem section "field_guide") -------------------------------------------

func to_dict() -> Dictionary:
	return {"seen": seen.duplicate(true)}


func load_dict(d: Dictionary, saves: SaveSystem) -> void:
	seen.clear()
	var src: Dictionary = d.get("seen", {})
	for id in src:
		var nid := saves.keep_id(str(id), registry.guide_entries) if saves else str(id)
		if nid != "" and src[id] is Dictionary:
			seen[nid] = src[id].duplicate()
