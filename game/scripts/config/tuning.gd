## Tuning values from res://config/tuning.json (DECISIONS.md D-013: tuning lives in config).
## Format: schemas/tuning.schema.json (T-5, D-028). Missing keys use DEFAULTS.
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
	## LearnerModel (D-024): share of the gap to 1 gained on a success, share of the score lost
	## on a clear miss, play time between successes that counts as retention, and how many
	## distinct contexts are remembered per target for transfer.
	"learner": {"gain": 0.25, "loss": 0.1, "retention_gap_s": 1800, "max_contexts": 8},
	## WorldCycle (D-029): waking day budget, dream Lucidity and reentry readiness.
	## Placeholders until playtests (schemas/tuning.schema.json describes each key).
	"day": {"activity_hours": 8},
	"dream": {"lucidity_start": 5, "lucidity_max": 5},
	"reentry": {"max": 10, "start": 10, "threshold": 6, "cost": 6, "per_hour": {"default": 1},
		"night_without_dream": 4, "after_forced_wake": 0},
	## Crowd limits (D-057): talkable people who can share one screen, and people who start on
	## one. The validator checks routines against them; the grey-box readout uses them too.
	"crowds": {"max_talkable_per_screen": 3, "max_people_per_screen": 12},
	## Living areas (D-059): props at least this tall (overhead pieces: this tall) fade to
	## see_through_alpha while the player is behind them; pushing against a drop this long hops it.
	"living": {"see_through_alpha": 0.35, "see_through_prop_px": 96, "see_through_overhead_px": 64,
		"hop_after_s": 0.12},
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
