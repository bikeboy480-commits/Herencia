## Tuning values from res://config/tuning.json (DECISIONS.md D-013: tuning lives in config).
## Provisional format until T-5 defines the tuning config schema. Missing keys use DEFAULTS.
class_name Tuning
extends RefCounted

const PATH := "res://config/tuning.json"
const DEFAULTS := {
	"movement": {
		"walk_speed_px_s": 120.0,
		"corner_assist_px": 10,
		"turn_in_place_ms": 0.0,
	},
	## Encounter tuning profiles, named by encounters' `tuning_profile`. Starting meters, the
	## meter cap and whether lucidity running out wakes the player (dream encounters).
	"encounter_profiles": {
		"default": {"start": {"tension": 1, "mutual_understanding": 0, "lucidity": 0}, "max": 5, "dream": false},
	},
}


static func load_section(section: String, path: String = PATH) -> Dictionary:
	var out: Dictionary = DEFAULTS.get(section, {}).duplicate()
	if FileAccess.file_exists(path):
		var data = JSON.parse_string(FileAccess.get_file_as_string(path))
		if data is Dictionary and data.get(section) is Dictionary:
			out.merge(data[section], true)
		else:
			push_warning("tuning: %s has no '%s' section, using defaults" % [path, section])
	return out
