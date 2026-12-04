## Loads content packs for the runtime. First slice: pack manifests and `sprites` documents.
## T-3 extends this to the remaining document kinds.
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

## pack id -> {manifest: Dictionary, dir: String}
var packs: Dictionary = {}
## sprite id -> {def: Dictionary, pack: String, dir: String}
var _sprite_docs: Dictionary = {}
var _sprite_cache: Dictionary = {}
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
	var sprites_dir := pack_dir.path_join("sprites")
	var d := DirAccess.open(sprites_dir)
	if d != null:
		for f in d.get_files():
			if not f.ends_with(".json"):
				continue
			var doc = _read_json(sprites_dir.path_join(f))
			if not doc is Dictionary or doc.get("kind") != "sprites":
				errors.append("E_DOC %s/sprites/%s" % [pid, f])
				continue
			for s in doc.get("sprites", []):
				var sid := str(s.get("id", ""))
				if _sprite_docs.has(sid):
					errors.append("E_DUPLICATE_ID %s" % sid)
					continue
				_sprite_docs[sid] = {"def": s, "pack": pid, "dir": pack_dir}
	return true


func has_sprite(sprite_id: String) -> bool:
	return _sprite_docs.has(sprite_id)


func sprite_ids() -> PackedStringArray:
	return PackedStringArray(_sprite_docs.keys())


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


## Sprite from the registry, or the engine placeholder sheet when it is missing.
func get_sprite_or_placeholder(sprite_id: String) -> SpriteDef:
	var s := get_sprite(sprite_id)
	return s if s != null else SpriteDef.placeholder(sprite_id)


func summary() -> String:
	return "content: %d packs, %d sprites, %d errors" % [packs.size(), _sprite_docs.size(), errors.size()]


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
