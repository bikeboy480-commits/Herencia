## Player interface settings, saved in user://ui_settings.cfg (section "ui").
## Audio volumes stay with AudioDirector. Defaults favour phones: touch controls on mobile,
## no autocorrect on the software keyboard.
class_name UiSettings
extends RefCounted

const PATH := "user://ui_settings.cfg"

var path := PATH
var values := {
	"large_text": false,
	"hints": false,
	"no_autocorrect": true,
	"touch_controls": OS.has_feature("mobile"),
	"debug": not OS.has_feature("mobile"),
	## Tester English switch (D-050). Only honoured in test builds (TesterLanguage.available()).
	"tester_english": false,
	## Player menu language (D-051): false = English menus (default), true = Spanish menus.
	"menus_spanish": false,
	## English meaning under Spanish dialogue (D-052). Player assistance in every build.
	"english_help": false,
}


## Loads `p`. An empty path keeps the defaults in memory and never writes (tests, captures).
func load_file(p: String = PATH) -> UiSettings:
	path = p
	if path == "":
		return self
	var cf := ConfigFile.new()
	if cf.load(path) == OK:
		for k in values:
			values[k] = cf.get_value("ui", k, values[k])
	return self


func save() -> void:
	if path == "":
		return
	var cf := ConfigFile.new()
	cf.load(path)
	for k in values:
		cf.set_value("ui", k, values[k])
	cf.save(path)


func get_flag(key: String) -> bool:
	return bool(values.get(key, false))


func set_flag(key: String, on: bool) -> void:
	values[key] = on
	save()
