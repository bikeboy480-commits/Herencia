## SaveSystem (T-11a, D-023): save slots for GameState and the systems built on it.
##
## - One JSON file per slot under `user://saves/<namespace>/<slot>.json`. Sandbox and
##   canonical saves live in separate folders and a save never loads into the other
##   namespace. A canonical save refuses to run while noncanonical or test_only packs
##   are loaded.
## - Writes go to `<slot>.json.tmp`, the previous file becomes `<slot>.json.bak`, then the
##   temp file is renamed into place. Loading a damaged slot falls back to the backup.
## - The file holds IDs, pack versions and numbers only (schemas/save.schema.json).
## - Save format migrations: FORMAT_VERSION is the current envelope version; each older
##   version has a step in `_migrate_format` that upgrades it by one. Version 0 is the
##   bare GameState.to_dict() snapshot used before the SaveSystem existed.
## - Content migrations: on load every ID is mapped through the loaded packs' manifest
##   `migrations` (renamed, followed transitively; retired, dropped). IDs whose namespace
##   is loaded but which no pack defines any more are dropped and reported. IDs from packs
##   that are not loaded are kept untouched, so saving again loses nothing.
## - A save made with a newer version of a loaded pack is refused (no downgrades).
## - `systems` carries one section per later system (learner model, Field Guide,
##   reentry), registered with register_system(). Unknown sections are kept as they are.
## Reports (`errors`, `warnings`) carry codes, slot names and counts only, never IDs from
## sealed packs or content text.
class_name SaveSystem
extends RefCounted

const FORMAT := "herencia.save"
const FORMAT_VERSION := 1
const ROOT := "user://saves"
const SLOT_PATTERN := "^[a-z0-9_]{1,32}$"

var state: GameState
var registry: ContentRegistry
## Folder holding one subfolder per namespace. Tests point this at a temp folder.
var root := ROOT
## Seconds played, carried across saves. The owner adds to it.
var play_time_s := 0.0
## Where the player stands: {area, x, y, facing}. The owner fills it before save() and
## reads it after load_slot(). Empty means "use the area's start".
var location: Dictionary = {}
## Engine version written to each save, for reports.
var game_version := ""
## Sections from the last loaded save that no registered system claimed.
var _unclaimed_systems: Dictionary = {}
## system id -> {save: Callable() -> Dictionary, load: Callable(Dictionary, SaveSystem) -> void}
var _systems: Dictionary = {}
var errors: PackedStringArray = []
var warnings: PackedStringArray = []


func _init(game_state: GameState) -> void:
	state = game_state
	registry = game_state.registry
	game_version = str(ProjectSettings.get_setting("application/config/version", "dev"))


## A later system stores its own section. `load_fn` receives the section after content
## migrations, plus this SaveSystem so it can call migrate_id().
func register_system(id: String, save_fn: Callable, load_fn: Callable) -> void:
	_systems[id] = {"save": save_fn, "load": load_fn}


func slot_path(slot: String) -> String:
	return root.path_join(state.save_namespace).path_join(slot + ".json")


static func valid_slot(slot: String) -> bool:
	var re := RegEx.create_from_string(SLOT_PATTERN)
	return re.search(slot) != null


# --- Save -------------------------------------------------------------------------------

## The envelope save() writes. Public so tests and tools can inspect it.
func snapshot(slot: String) -> Dictionary:
	var st := state.to_dict()
	var packs: Dictionary = st["packs"]
	st.erase("packs")
	st.erase("namespace")
	var systems := _unclaimed_systems.duplicate(true)
	for id in _systems:
		systems[id] = _systems[id]["save"].call()
	var env := {
		"format": FORMAT, "format_version": FORMAT_VERSION, "namespace": state.save_namespace,
		"slot": slot, "saved_at": int(Time.get_unix_time_from_system()),
		"game_version": game_version, "play_time_s": int(play_time_s), "packs": packs,
		"state": st, "systems": systems,
	}
	if not location.is_empty():
		env["location"] = location.duplicate()
	return env


func save(slot: String) -> bool:
	errors.clear()
	warnings.clear()
	if not valid_slot(slot):
		errors.append("E_SAVE_SLOT")
		return false
	if not _content_allowed():
		return false
	var path := slot_path(slot)
	var dir := path.get_base_dir()
	if DirAccess.make_dir_recursive_absolute(dir) != OK and not DirAccess.dir_exists_absolute(dir):
		errors.append("E_SAVE_DIR")
		return false
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		errors.append("E_SAVE_WRITE %s" % slot)
		return false
	f.store_string(JSON.stringify(snapshot(slot), "\t", true))
	f.close()
	if FileAccess.file_exists(path):
		var bak := path + ".bak"
		if FileAccess.file_exists(bak):
			DirAccess.remove_absolute(bak)
		DirAccess.rename_absolute(path, bak)
	if DirAccess.rename_absolute(tmp, path) != OK:
		errors.append("E_SAVE_WRITE %s" % slot)
		return false
	return true


# --- Load -------------------------------------------------------------------------------

func has_slot(slot: String) -> bool:
	return valid_slot(slot) and (FileAccess.file_exists(slot_path(slot)) or FileAccess.file_exists(slot_path(slot) + ".bak"))


## Loads a slot into the GameState and registered systems. On refusal nothing changes.
func load_slot(slot: String) -> bool:
	errors.clear()
	warnings.clear()
	if not valid_slot(slot):
		errors.append("E_SAVE_SLOT")
		return false
	var path := slot_path(slot)
	var data = _read(path)
	if data == null and FileAccess.file_exists(path + ".bak"):
		data = _read(path + ".bak")
		if data != null:
			warnings.append("W_SAVE_BACKUP_USED %s" % slot)
	if data == null:
		errors.append("E_SAVE_MISSING %s" % slot if not FileAccess.file_exists(path) else "E_SAVE_CORRUPT %s" % slot)
		return false
	return load_data(data)


## Loads an already-parsed save (any format version). Used by load_slot() and tests.
func load_data(data: Dictionary) -> bool:
	var env := _migrate_format(data)
	if env.is_empty():
		return false
	if str(env.get("namespace", "")) != state.save_namespace:
		errors.append("E_SAVE_NAMESPACE")
		return false
	if not _content_allowed() or not _check_packs(env.get("packs", {})):
		return false
	var st: Dictionary = migrate_state(env.get("state", {}))
	st["namespace"] = state.save_namespace
	if not state.from_dict(st):
		errors.append_array(state.errors)
		return false
	state.update_quests()
	play_time_s = float(env.get("play_time_s", 0))
	location = env.get("location", {}).duplicate()
	if location.has("area"):
		location["area"] = migrate_id(str(location["area"]))
	_unclaimed_systems.clear()
	var systems: Dictionary = env.get("systems", {})
	for id in systems:
		if _systems.has(id):
			_systems[id]["load"].call(systems[id], self)
		else:
			_unclaimed_systems[id] = systems[id]
	return true


## Slot summaries for a load menu: slot, saved_at, play_time_s, area. IDs and numbers only.
func list_slots() -> Array:
	var out: Array = []
	var dir := root.path_join(state.save_namespace)
	if not DirAccess.dir_exists_absolute(dir):
		return out
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".json"):
			continue
		var data = _read(dir.path_join(f))
		if data == null:
			out.append({"slot": f.get_basename(), "damaged": true})
			continue
		out.append({"slot": f.get_basename(), "saved_at": int(data.get("saved_at", 0)),
			"play_time_s": int(data.get("play_time_s", 0)),
			"area": str(data.get("location", {}).get("area", ""))})
	out.sort_custom(func(a, b): return str(a["slot"]) < str(b["slot"]))
	return out


func delete_slot(slot: String) -> void:
	if not valid_slot(slot):
		return
	for p in [slot_path(slot), slot_path(slot) + ".bak", slot_path(slot) + ".tmp"]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(p)


static func _read(path: String):
	if not FileAccess.file_exists(path):
		return null
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		return null
	return data


# --- Format migrations ------------------------------------------------------------------

## Upgrades any known envelope version to FORMAT_VERSION, one step at a time.
func _migrate_format(data: Dictionary) -> Dictionary:
	var env := data.duplicate(true)
	var v := _format_version(env)
	if v < 0:
		errors.append("E_SAVE_FORMAT")
		return {}
	if v > FORMAT_VERSION:
		errors.append("E_SAVE_FORMAT_NEWER %d" % v)
		return {}
	while v < FORMAT_VERSION:
		match v:
			0:
				env = _format_0_to_1(env)
		v += 1
		env["format_version"] = v
	return env


static func _format_version(env: Dictionary) -> int:
	if env.get("format") == FORMAT:
		var v = env.get("format_version")
		return int(v) if (v is int or v is float) else -1
	# Version 0: a bare GameState.to_dict() snapshot.
	if env.has("namespace") and env.has("flags") and env.has("packs"):
		return 0
	return -1


static func _format_0_to_1(old: Dictionary) -> Dictionary:
	var st := old.duplicate(true)
	var packs: Dictionary = st.get("packs", {})
	var ns := str(st.get("namespace", ""))
	st.erase("packs")
	st.erase("namespace")
	return {"format": FORMAT, "namespace": ns, "slot": "legacy", "saved_at": 0,
		"game_version": "", "play_time_s": 0, "packs": packs, "state": st, "systems": {}}


# --- Content checks and ID migrations ---------------------------------------------------

func _content_allowed() -> bool:
	if state.save_namespace != "canonical" or registry == null:
		return true
	for pid in registry.packs:
		if registry.classification_of_pack(pid) != "canonical":
			errors.append("E_SAVE_MIXED_CONTENT")
			return false
	return true


func _check_packs(saved: Dictionary) -> bool:
	if registry == null:
		return true
	var ok := true
	for pid in saved:
		if not registry.packs.has(pid):
			warnings.append("W_SAVE_PACK_MISSING")
			continue
		var now := str(registry.packs[pid]["manifest"].get("version", "0.0.0"))
		if compare_versions(str(saved[pid]), now) > 0:
			errors.append("E_SAVE_PACK_NEWER")
			ok = false
	return ok


## -1, 0 or 1 for semver strings a < b, a == b, a > b.
static func compare_versions(a: String, b: String) -> int:
	var pa := a.split(".")
	var pb := b.split(".")
	for i in 3:
		var x := int(pa[i]) if i < pa.size() else 0
		var y := int(pb[i]) if i < pb.size() else 0
		if x != y:
			return -1 if x < y else 1
	return 0


## Current ID for a saved ID: follows renames, "" when retired or no longer defined by a
## loaded namespace. IDs from namespaces that are not loaded come back unchanged.
func migrate_id(id: String) -> String:
	if registry == null:
		return id
	var seen := {}
	while true:
		if seen.has(id):
			warnings.append("W_SAVE_RENAME_LOOP")
			return ""
		seen[id] = true
		var next := ""
		for pid in registry.packs:
			var mig: Dictionary = registry.packs[pid]["manifest"].get("migrations", {})
			if id in mig.get("retired", []):
				return ""
			if mig.get("renamed", {}).has(id):
				next = str(mig["renamed"][id])
		if next == "":
			return id
		id = next
	return id


## Namespaces (first ID segment) of the loaded packs.
func _loaded_namespaces() -> Dictionary:
	var out := {}
	if registry:
		for pid in registry.packs:
			out[str(registry.packs[pid]["manifest"].get("namespace", ""))] = true
	return out


## Maps a saved ID and checks it against `defined` (a registry table, or null for IDs no
## table declares, such as grants). "" means drop.
func _keep(id: String, defined, namespaces: Dictionary, counts: Dictionary) -> String:
	var new_id := migrate_id(id)
	if new_id == "":
		counts["retired"] = int(counts.get("retired", 0)) + 1
		return ""
	if new_id != id:
		counts["renamed"] = int(counts.get("renamed", 0)) + 1
	if defined is Dictionary and namespaces.has(new_id.get_slice(".", 0)) and not defined.has(new_id):
		counts["unknown"] = int(counts.get("unknown", 0)) + 1
		return ""
	return new_id


## For a system's load function: the current ID for a saved ID, or "" to drop it (retired,
## or no longer in `defined` although its namespace is loaded). `defined` null: no check.
func keep_id(id: String, defined) -> String:
	return _keep(id, defined, _loaded_namespaces(), {})


func _remap(src: Dictionary, defined, namespaces: Dictionary, counts: Dictionary) -> Dictionary:
	var out := {}
	for k in src:
		var nk := _keep(str(k), defined, namespaces, counts)
		if nk != "":
			out[nk] = src[k]
	return out


## Applies content migrations to a saved GameState section.
func migrate_state(st: Dictionary) -> Dictionary:
	if registry == null:
		return st.duplicate(true)
	var ns := _loaded_namespaces()
	var counts := {}
	var out := st.duplicate(true)
	out["flags"] = _remap(st.get("flags", {}), registry.flags, ns, counts)
	out["counters"] = _remap(st.get("counters", {}), registry.counters, ns, counts)
	out["quests"] = _remap(st.get("quests", {}), registry.quests, ns, counts)
	out["guide"] = _remap(st.get("guide", {}), registry.guide_entries, ns, counts)
	out["grants"] = _remap(st.get("grants", {}), null, ns, counts)
	out["relationships"] = _remap(st.get("relationships", {}), registry.characters, ns, counts)
	out["encounter_outcomes"] = _remap(st.get("encounter_outcomes", {}), registry.encounters, ns, counts)
	var variants := {}
	for k in st.get("variants", {}):
		var key := str(k)
		var dlg := _keep(key.get_slice("#", 0), registry.dialogues, ns, counts)
		if dlg != "":
			variants[dlg + "#" + key.get_slice("#", 1)] = st["variants"][k]
	out["variants"] = variants
	# A quest saved at a stage its definition no longer has starts over; grants keep its
	# rewards from applying twice.
	for qid in out["quests"].keys():
		var q: Dictionary = out["quests"][qid]
		var def: Dictionary = registry.quests.get(qid, {})
		if def.is_empty() or q.get("status") != "active":
			continue
		if GameState._stage(def, str(q.get("stage", ""))).is_empty():
			out["quests"].erase(qid)
			counts["stage"] = int(counts.get("stage", 0)) + 1
	for c in ["renamed", "retired", "unknown", "stage"]:
		if counts.has(c):
			warnings.append("W_SAVE_ID_%s %d" % [c.to_upper(), counts[c]])
	return out
