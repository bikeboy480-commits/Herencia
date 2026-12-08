## WorldCycle (T-11e, D-029): waking days, dreams, Lucidity and reentry readiness. Separate
## from learner mastery, Understanding and the encounter meters (handoff: six systems).
##
## - Waking: each day has `day.activity_hours`. spend_time() uses hours for an activity and
##   restores reentry readiness by `reentry.per_hour[kind]` (or `default`) per hour, so any
##   in-game activity recovers readiness. Real-world time never counts.
## - Readiness is GameState.reentry (content can also move it with `adjust_reentry`), kept
##   within 0..`reentry.max`.
## - sleep() ends the day. With readiness at `reentry.threshold` or more, the player dreams:
##   readiness drops by `reentry.cost` and Lucidity starts at `dream.lucidity_start`. Otherwise
##   the night restores `reentry.night_without_dream`.
## - Dream encounters (tuning profile with `dream: true`) start with the dream's Lucidity and
##   hand it back when they end (EncounterRunner calls lucidity_from_encounter). Lucidity 0
##   wakes the player: a forced wake caps readiness at `reentry.after_forced_wake`, so a rough
##   dream delays the next one. wake() without force (withdrawal, waking on purpose) keeps
##   readiness: voluntary withdrawal is always valid.
## - Saved as the "world" save section. Reports carry numbers only.
class_name WorldCycle
extends RefCounted

const SYSTEM_ID := "world"
const WAKING := "waking"
const DREAM := "dream"

var state: GameState
var day_tuning: Dictionary
var dream_tuning: Dictionary
var reentry_tuning: Dictionary
var mode := WAKING
var day := 1
var hours_used := 0.0
var lucidity := 0
## How the last dream ended: "", "voluntary" or "forced".
var last_wake := ""
## Where the player wakes after a dream: {map, spawn}, set by the `sleep` effect. Waking
## (voluntary or forced) asks the scene to travel there through state.pending_travel.
var return_to: Dictionary = {}


func _init(st: GameState, day_section: Dictionary = {}, dream_section: Dictionary = {}, reentry_section: Dictionary = {}) -> void:
	state = st
	day_tuning = Tuning.DEFAULTS["day"].duplicate()
	day_tuning.merge(day_section, true)
	dream_tuning = Tuning.DEFAULTS["dream"].duplicate()
	dream_tuning.merge(dream_section, true)
	reentry_tuning = Tuning.DEFAULTS["reentry"].duplicate(true)
	reentry_tuning.merge(reentry_section, true)
	reset()


## Start of play: day 1, waking, readiness at `reentry.start`.
func reset() -> void:
	mode = WAKING
	day = 1
	hours_used = 0.0
	lucidity = 0
	last_wake = ""
	return_to = {}
	state.reentry = clampi(int(reentry_tuning["start"]), 0, int(reentry_tuning["max"]))


func is_dreaming() -> bool:
	return mode == DREAM


func readiness() -> int:
	return clampi(state.reentry, 0, int(reentry_tuning["max"]))


func can_dream() -> bool:
	return readiness() >= int(reentry_tuning["threshold"])


func hours_left() -> float:
	return maxf(float(day_tuning["activity_hours"]) - hours_used, 0.0)


## Uses waking hours for an activity. False (and nothing changes) when dreaming or when the
## day does not have that many hours left.
func spend_time(hours: float, kind: String = "default") -> bool:
	if mode != WAKING or hours <= 0.0 or hours > hours_left() + 0.0001:
		return false
	hours_used += hours
	var rates: Dictionary = reentry_tuning["per_hour"]
	var rate := float(rates.get(kind, rates.get("default", 0)))
	_set_readiness(state.reentry + int(floor(rate * hours + 0.0001)))
	return true


## Ends the waking day. Returns "dream" or "rested".
func sleep() -> String:
	if mode != WAKING:
		return ""
	day += 1
	hours_used = 0.0
	if can_dream():
		_set_readiness(state.reentry - int(reentry_tuning["cost"]))
		mode = DREAM
		lucidity = int(dream_tuning["lucidity_start"])
		last_wake = ""
		return DREAM
	_set_readiness(state.reentry + int(reentry_tuning["night_without_dream"]))
	return "rested"


## Leaves the dream. `forced`: Lucidity ran out.
func wake(forced: bool = false) -> void:
	if mode != DREAM:
		return
	mode = WAKING
	last_wake = "forced" if forced else "voluntary"
	if forced:
		_set_readiness(mini(state.reentry, int(reentry_tuning["after_forced_wake"])))
	lucidity = 0
	if not return_to.is_empty():
		state.pending_travel = return_to.duplicate()
	return_to = {}


## The `sleep` effect (D-032): ends the day and asks the scene to travel to `dream` when the
## night brings a dream (waking later returns to `morning`), otherwise straight to `morning`.
func sleep_to(dream: Dictionary, morning: Dictionary) -> String:
	var result := sleep()
	if result == DREAM:
		return_to = morning.duplicate()
		state.pending_travel = dream.duplicate()
	elif result != "":
		state.pending_travel = morning.duplicate()
	return result


## Lucidity a dream encounter starts with, or -1 outside a dream (use the profile's start).
func lucidity_for_encounter() -> int:
	return lucidity if mode == DREAM else -1


## A dream encounter ended with this Lucidity. 0 wakes the player (forced).
func lucidity_from_encounter(value: int) -> void:
	if mode != DREAM:
		return
	lucidity = clampi(value, 0, int(dream_tuning["lucidity_max"]))
	if lucidity <= 0:
		wake(true)


func _set_readiness(v: int) -> void:
	state.reentry = clampi(v, 0, int(reentry_tuning["max"]))


## One-line readout for the debug overlay. Numbers only.
func summary() -> String:
	if mode == DREAM:
		return "dream day %d  lucidity %d  readiness %d" % [day, lucidity, readiness()]
	return "waking day %d  hours left %s  readiness %d%s" % [day, str(snappedf(hours_left(), 0.1)), readiness(),
		"  (can dream)" if can_dream() else ""]


# --- Saves (SaveSystem section "world") -------------------------------------------------

func to_dict() -> Dictionary:
	var d := {"mode": mode, "day": day, "hours_used": hours_used, "lucidity": lucidity, "last_wake": last_wake}
	if not return_to.is_empty():
		d["return_to"] = return_to.duplicate()
	return d


func load_dict(d: Dictionary, saves: SaveSystem) -> void:
	return_to = {}
	var rt = d.get("return_to")
	if rt is Dictionary and rt.has("map") and rt.has("spawn"):
		var mid := saves.migrate_id(str(rt["map"])) if saves else str(rt["map"])
		if mid != "":
			return_to = {"map": mid, "spawn": str(rt["spawn"])}
	mode = DREAM if d.get("mode") == DREAM else WAKING
	day = maxi(int(d.get("day", 1)), 1)
	hours_used = clampf(float(d.get("hours_used", 0.0)), 0.0, float(day_tuning["activity_hours"]))
	lucidity = clampi(int(d.get("lucidity", 0)), 0, int(dream_tuning["lucidity_max"]))
	last_wake = str(d.get("last_wake", "")) if d.get("last_wake") in ["voluntary", "forced"] else ""
	if mode == DREAM and lucidity <= 0:
		wake(true)
