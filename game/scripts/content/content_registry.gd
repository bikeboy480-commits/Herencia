## Loads content packs for the runtime: manifests and every document kind the dialogue
## runtime needs (state, characters, dialogue, lexicon, quests, field_guide, encounters,
## strings, match_tests, sprites, tilesets, maps, painted screens, routines). The Python validator is the authority on content
## correctness; this loader only reports what it cannot use (bad JSON, duplicate IDs).
##
## Roots are folders that contain one folder per pack (each with manifest.json).
## Default roots, in order:
##   1. res://content           packs copied in by the build (docs/art-asset-contract.md section 6)
##   2. <repo>/content          engine repo packs (development runs only)
##   3. <repo>/../herencia-content/content   content repo checked out beside the engine repo
##   4. Extra roots from the HERENCIA_CONTENT_ROOTS environment variable, separated by ";"
## Roots 2 to 4 are skipped in exported builds. The first pack with a given id wins.
## Logs show pack IDs and counts only, never content text.
class_name ContentRegistry
extends RefCounted

const ROOTS_ENV := "HERENCIA_CONTENT_ROOTS"

const LOCALE := "es-MX"
## Document kinds loaded from <pack>/<kind>/*.json, and the list field each one holds.
const KIND_LISTS := {
	"state": ["flags", "counters"],
	"characters": ["characters"],
	"dialogue": ["dialogues"],
	"lexicon": ["units", "intents", "minimal_pairs"],
	"quests": ["quests"],
	"field_guide": ["entries"],
	"encounters": ["encounters"],
	"match_tests": ["cases"],
	"maps": ["maps"],
	"painted": ["screens"],
	"routines": ["clocks", "crowds"],
}

## pack id -> {manifest: Dictionary, dir: String}
var packs: Dictionary = {}
## id -> definition, per kind. Each definition gets a "_pack" key with its pack id.
var flags: Dictionary = {}
var counters: Dictionary = {}
var characters: Dictionary = {}
var dialogues: Dictionary = {}
var units: Dictionary = {}
var intents: Dictionary = {}
var quests: Dictionary = {}
var guide_entries: Dictionary = {}
var encounters: Dictionary = {}
var maps: Dictionary = {}
## Painted screens (docs/painted-area-standard.md), by id. Image paths are pack-relative:
## load them with pack_texture().
var painted_screens: Dictionary = {}
## Props placed on painted sections (docs/ART_STANDARDS.md): local ids, so kept as a list, each with "_pack".
var painted_props: Array = []
## Routines (docs/routines.md, D-057): clocks and crowds by id.
var clocks: Dictionary = {}
var crowds: Dictionary = {}
## Arrays of minimal pair form lists, e.g. [["si", "sí"]].
var minimal_pairs: Array = []
## Match test documents: [{pack, file, cases}].
var match_tests: Array = []
## locale -> {key: text}
var strings: Dictionary = {}
## sprite id -> {def: Dictionary, pack: String, dir: String}
var _sprite_docs: Dictionary = {}
var _sprite_cache: Dictionary = {}
## tileset id -> {def: Dictionary, pack: String, dir: String}
var _tileset_docs: Dictionary = {}
var _tileset_cache: Dictionary = {}
var errors: PackedStringArray = []


static func default_roots() -> PackedStringArray:
	var roots: PackedStringArray = ["res://content"]
	if not OS.has_feature("template"):
		var game_dir := ProjectSettings.globalize_path("res://").trim_suffix("/")
		var repo := game_dir.get_base_dir()
		roots.append(repo.path_join("content"))
		roots.append(repo.get_base_dir().path_join("herencia-content").path_join("content"))
		for extra in OS.get_environment(ROOTS_ENV).split(";", false):
			roots.append(extra.strip_edges())
	return roots


func load_roots(roots: PackedStringArray) -> void:
	for root in roots:
		var dir := DirAccess.open(root)
		if dir == null:
			continue
		var names := dir.get_directories()
		names.sort()
		for name in names:
			var pack_dir := root.path_join(name)
			if FileAccess.file_exists(pack_dir.path_join("manifest.json")):
				load_pack(pack_dir)


func load_pack(pack_dir: String) -> bool:
	var manifest = _read_json(pack_dir.path_join("manifest.json"))
	if not manifest is Dictionary or manifest.get("format") != "herencia.pack":
		errors.append("E_MANIFEST %s" % pack_dir.get_file())
		return false
	var pid := str(manifest.get("id", ""))
	if packs.has(pid):
		return false
	packs[pid] = {"manifest": manifest, "dir": pack_dir}
	for kind in KIND_LISTS:
		for f in _json_files(pack_dir.path_join(kind)):
			var doc = _read_json(pack_dir.path_join(kind).path_join(f))
			if not doc is Dictionary or doc.get("kind") != kind:
				errors.append("E_DOC %s/%s/%s" % [pid, kind, f])
				continue
			_add_doc(pid, kind, f, doc)
	for f in _json_files(pack_dir.path_join("strings")):
		var doc = _read_json(pack_dir.path_join("strings").path_join(f))
		if not doc is Dictionary or doc.get("kind") != "strings":
			errors.append("E_DOC %s/strings/%s" % [pid, f])
			continue
		var table: Dictionary = strings.get_or_add(str(doc.get("locale", f.get_basename())), {})
		table.merge(doc.get("strings", {}), false)
	_load_art_docs(pid, pack_dir, "sprites", _sprite_docs)
	_load_art_docs(pid, pack_dir, "tilesets", _tileset_docs)
	return true


## Reads <pack>/<kind>/*.json art documents (sprites, tilesets) into `into` by id.
func _load_art_docs(pid: String, pack_dir: String, kind: String, into: Dictionary) -> void:
	for f in _json_files(pack_dir.path_join(kind)):
		var doc = _read_json(pack_dir.path_join(kind).path_join(f))
		if not doc is Dictionary or doc.get("kind") != kind:
			errors.append("E_DOC %s/%s/%s" % [pid, kind, f])
			continue
		for s in doc.get(kind, []):
			var sid := str(s.get("id", ""))
			if into.has(sid):
				errors.append("E_DUPLICATE_ID %s" % sid)
				continue
			into[sid] = {"def": s, "pack": pid, "dir": pack_dir}


func _add_doc(pid: String, kind: String, file: String, doc: Dictionary) -> void:
	match kind:
		"state":
			_add_all(pid, doc.get("flags", []), flags)
			_add_all(pid, doc.get("counters", []), counters)
		"characters":
			_add_all(pid, doc.get("characters", []), characters)
		"dialogue":
			_add_all(pid, doc.get("dialogues", []), dialogues)
		"lexicon":
			_add_all(pid, doc.get("units", []), units)
			_add_all(pid, doc.get("intents", []), intents)
			for mp in doc.get("minimal_pairs", []):
				minimal_pairs.append(mp.get("forms", []))
		"quests":
			_add_all(pid, doc.get("quests", []), quests)
		"field_guide":
			_add_all(pid, doc.get("entries", []), guide_entries)
		"encounters":
			_add_all(pid, doc.get("encounters", []), encounters)
		"maps":
			_add_all(pid, doc.get("maps", []), maps)
		"painted":
			_add_all(pid, doc.get("screens", []), painted_screens)
			for pr in doc.get("props", []):
				if pr is Dictionary:
					pr["_pack"] = pid
					painted_props.append(pr)
		"routines":
			_add_all(pid, doc.get("clocks", []), clocks)
			_add_all(pid, doc.get("crowds", []), crowds)
		"match_tests":
			match_tests.append({"pack": pid, "file": file, "cases": doc.get("cases", [])})


func _add_all(pid: String, items: Array, into: Dictionary) -> void:
	for item in items:
		if not item is Dictionary:
			continue
		var id := str(item.get("id", ""))
		if into.has(id):
			errors.append("E_DUPLICATE_ID %s" % id)
			continue
		item["_pack"] = pid
		if into == dialogues:
			# Index nodes by local id for the runner.
			var by_id := {}
			for n in item.get("nodes", []):
				by_id[str(n.get("id", ""))] = n
			item["_nodes"] = by_id
		into[id] = item


## Display text for a string key. Falls back to `en`, then to the key in brackets so a
## missing string is visible in the sandbox instead of silently blank. With the tester English
## switch on (D-050, test builds only) every key shows its `en` text, or TesterLanguage.MISSING
## before the text in `locale` when the pack has no English for it.
func text(key: String, locale: String = LOCALE) -> String:
	if TesterLanguage.active() and key != "":
		var e = strings.get("en", {}).get(key)
		if e != null:
			return str(e)
		var s = strings.get(locale, {}).get(key)
		return TesterLanguage.MISSING + (str(s) if s != null else "[%s]" % key)
	var t = strings.get(locale, {}).get(key)
	if t == null:
		t = strings.get("en", {}).get(key)
	return str(t) if t != null else "[%s]" % key


## Player-facing English meaning of a content string (D-052): the pack's `en` text for a
## line shown in `locale`, or "" when there is nothing to add (home-language locale, the tester
## switch already shows English, or the key has no English). Never affects matching.
func gloss(key: String, locale: String = LOCALE) -> String:
	if key == "" or locale.begins_with("en") or TesterLanguage.active():
		return ""
	var e = strings.get("en", {}).get(key)
	if e == null:
		return ""
	var t := str(e)
	var shown = strings.get(locale, {}).get(key)
	return "" if shown != null and str(shown).strip_edges().to_lower() == t.strip_edges().to_lower() else t


func character_name(character_id: String, locale: String = LOCALE) -> String:
	var c: Dictionary = characters.get(character_id, {})
	return text(str(c["name"]), locale) if c.has("name") else ""


## Classification of the pack that defines `id` ("canonical", "noncanonical", "test_only").
func classification_of_pack(pack_id: String) -> String:
	return str(packs.get(pack_id, {}).get("manifest", {}).get("classification", ""))


static func _json_files(dir_path: String) -> PackedStringArray:
	var d := DirAccess.open(dir_path)
	if d == null:
		return PackedStringArray()
	var out := PackedStringArray()
	for f in d.get_files():
		if f.ends_with(".json"):
			out.append(f)
	out.sort()
	return out


func has_sprite(sprite_id: String) -> bool:
	return _sprite_docs.has(sprite_id)


func sprite_ids() -> PackedStringArray:
	return PackedStringArray(_sprite_docs.keys())


## The sprite's class ("character", "creature", ...), or "" if it is not loaded.
func sprite_class(sprite_id: String) -> String:
	return str(_sprite_docs.get(sprite_id, {}).get("def", {}).get("class", ""))


func pack_of(sprite_id: String) -> String:
	return _sprite_docs.get(sprite_id, {}).get("pack", "")


## Returns the sprite, or null if it is not loaded or its image cannot be read.
func get_sprite(sprite_id: String) -> SpriteDef:
	if _sprite_cache.has(sprite_id):
		return _sprite_cache[sprite_id]
	if not _sprite_docs.has(sprite_id):
		return null
	var entry: Dictionary = _sprite_docs[sprite_id]
	var tex := _load_texture(str(entry["dir"]).path_join(str(entry["def"].get("image", ""))))
	if tex == null:
		errors.append("E_IMAGE_LOAD %s" % sprite_id)
		return null
	var s := SpriteDef.from_dict(entry["def"], tex)
	_sprite_cache[sprite_id] = s
	return s


## Returns the tileset, or null if it is not loaded or its image cannot be read.
func get_tileset(tileset_id: String) -> PackTileset:
	if _tileset_cache.has(tileset_id):
		return _tileset_cache[tileset_id]
	if not _tileset_docs.has(tileset_id):
		return null
	var entry: Dictionary = _tileset_docs[tileset_id]
	var tex := _load_texture(str(entry["dir"]).path_join(str(entry["def"].get("image", ""))))
	if tex == null:
		errors.append("E_IMAGE_LOAD %s" % tileset_id)
		return null
	var t := PackTileset.from_dict(entry["def"], tex)
	_tileset_cache[tileset_id] = t
	return t


## Sprite from the registry, or the engine placeholder sheet when it is missing.
func get_sprite_or_placeholder(sprite_id: String) -> SpriteDef:
	var s := get_sprite(sprite_id)
	return s if s != null else SpriteDef.placeholder(sprite_id)


## The painted screens of one section, in id order.
func section_screens(section_id: String) -> Array:
	var ids := painted_screens.keys()
	ids.sort()
	var out := []
	for id in ids:
		if str(painted_screens[id].get("section", "")) == section_id:
			out.append(painted_screens[id])
	return out


## The props placed on one section, in file order.
func section_props(section_id: String) -> Array:
	return painted_props.filter(func(pr): return str(pr.get("section", "")) == section_id)


## The crowd that lives on a map or a painted section, or {} when there is none.
func crowd_for(place_id: String) -> Dictionary:
	for id in crowds:
		var c: Dictionary = crowds[id]
		if str(c.get("map", c.get("section", ""))) == place_id:
			return c
	return {}


## An image from a pack, by pack-relative path. Null if it cannot be read.
func pack_texture(pack_id: String, rel: String) -> Texture2D:
	if not packs.has(pack_id) or rel == "":
		return null
	var tex := _load_texture(str(packs[pack_id]["dir"]).path_join(rel))
	if tex == null:
		errors.append("E_IMAGE_LOAD %s" % rel.get_file())
	return tex


func summary() -> String:
	return "content: %d packs, %d sprites, %d tilesets, %d characters, %d dialogues, %d intents, %d errors" % [
		packs.size(), _sprite_docs.size(), _tileset_docs.size(), characters.size(), dialogues.size(), intents.size(), errors.size()]


static func _load_texture(path: String) -> Texture2D:
	# Imported resources (packs copied into res://content and imported) load normally.
	if path.begins_with("res://") and ResourceLoader.exists(path):
		return load(path)
	# Development roots outside res:// are read as raw PNGs. Filtering is project-wide Nearest.
	var img := Image.load_from_file(path if not path.begins_with("res://") else ProjectSettings.globalize_path(path))
	if img == null or img.is_empty():
		return null
	return ImageTexture.create_from_image(img)


static func _read_json(path: String):
	if not FileAccess.file_exists(path):
		return null
	return JSON.parse_string(FileAccess.get_file_as_string(path))
