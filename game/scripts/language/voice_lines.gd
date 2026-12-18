## Recorded voice for dialogue text (listening practice). A line is voiced when its pack holds
## `assets/audio/voice/<locale>/<text key>.ogg` (or .wav; locale and key lower case, '-' and '.'
## as '_'); e.g. the café barista's vgb.str.cafe_01_01 is
## content/village_greybox/assets/audio/voice/es_mx/vgb_str_cafe_01_01.ogg. A slow take of the
## same line (a real slower reading) is in the `slow/` folder beside it.
## Files are made by tools/voice/make_voice_lines.py (Deepgram Aura-2) and are content like
## any image. A key without a file is simply not voiced.
class_name VoiceLines
extends RefCounted

const EXTS := ["ogg", "wav"]

var registry: ContentRegistry
var _cache := {}


func _init(reg: ContentRegistry) -> void:
	registry = reg


## Path of the voice file for `key`, or "".
func path_for(key: String, locale: String = ContentRegistry.LOCALE, slow: bool = false) -> String:
	if key == "":
		return ""
	var ck := locale + "|" + key + ("|slow" if slow else "")
	if _cache.has(ck):
		return _cache[ck]
	var found := ""
	for pid in registry.packs:
		var base := str(registry.packs[pid]["dir"]).path_join("assets/audio/voice").path_join(locale.to_lower().replace("-", "_"))
		if slow:
			base = base.path_join("slow")
		for ext in EXTS:
			var p := base.path_join("%s.%s" % [key.to_lower().replace(".", "_"), ext])
			if _exists(p):
				found = p
				break
		if found != "":
			break
	_cache[ck] = found
	return found


func has_voice(key: String, locale: String = ContentRegistry.LOCALE) -> bool:
	return path_for(key, locale) != ""


## The voice stream for `key` (its slow take when `slow`), or null.
func stream_for(key: String, locale: String = ContentRegistry.LOCALE, slow: bool = false) -> AudioStream:
	var p := path_for(key, locale, slow)
	if p == "":
		return null
	if p.begins_with("res://") and ResourceLoader.exists(p):
		return load(p)
	var abs := p if not p.begins_with("res://") else ProjectSettings.globalize_path(p)
	match p.get_extension():
		"ogg":
			return AudioStreamOggVorbis.load_from_file(abs)
		"wav":
			return AudioStreamWAV.load_from_file(abs)
	return null


static func _exists(p: String) -> bool:
	if p.begins_with("res://"):
		return ResourceLoader.exists(p) or FileAccess.file_exists(p)
	return FileAccess.file_exists(p)
