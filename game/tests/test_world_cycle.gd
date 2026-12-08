extends RefCounted
## WorldCycle: day budget, readiness from in-game activity, dreams, wakes, saves (T-11e).

const REENTRY := {"max": 10, "start": 2, "threshold": 6, "cost": 6, "per_hour": {"default": 1, "practice": 2},
	"night_without_dream": 3, "after_forced_wake": 1}

var reg: ContentRegistry


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func _world() -> WorldCycle:
	return WorldCycle.new(GameState.new(reg), {"activity_hours": 8}, {"lucidity_start": 5, "lucidity_max": 5}, REENTRY)


func test_activities_restore_readiness_within_the_day() -> String:
	var w := _world()
	var msg := ""
	if w.readiness() != 2 or w.can_dream():
		msg += "start readiness %d; " % w.readiness()
	if not w.spend_time(2, "practice") or w.readiness() != 6:
		msg += "practice hours gave %d; " % w.readiness()
	if not w.spend_time(1, "chat") or w.readiness() != 7:
		msg += "default rate gave %d; " % w.readiness()
	if w.spend_time(6) or w.hours_left() != 5.0:
		msg += "spent past the day budget (%s left); " % w.hours_left()
	w.spend_time(5, "practice")
	if w.readiness() != 10:
		msg += "readiness not capped at max: %d; " % w.readiness()
	return msg


func test_sleep_dreams_only_when_ready() -> String:
	var w := _world()
	var msg := ""
	if w.sleep() != "rested" or w.readiness() != 5 or w.day != 2:
		msg += "night without dream: %d day %d; " % [w.readiness(), w.day]
	w.spend_time(1)
	if w.sleep() != "dream" or not w.is_dreaming() or w.lucidity != 5 or w.readiness() != 0:
		msg += "dream entry: %s lucidity %d readiness %d; " % [w.mode, w.lucidity, w.readiness()]
	if w.spend_time(1) or w.sleep() != "":
		msg += "waking actions allowed in a dream; "
	return msg


func test_forced_wake_delays_reentry_voluntary_does_not() -> String:
	var w := _world()
	w.state.reentry = 10
	w.sleep()
	w.state.reentry = 4
	w.wake(false)
	var msg := ""
	if w.readiness() != 4 or w.last_wake != "voluntary":
		msg += "voluntary wake changed readiness: %d; " % w.readiness()
	w.state.reentry = 10
	w.sleep()
	w.state.reentry = 4
	w.lucidity_from_encounter(0)
	if w.is_dreaming() or w.readiness() != 1 or w.last_wake != "forced":
		msg += "forced wake: %s readiness %d; " % [w.mode, w.readiness()]
	return msg


func test_content_effect_moves_readiness_and_save_round_trip() -> String:
	var w := _world()
	w.state.apply([{"op": "adjust_reentry", "amount": 3}])
	var msg := ""
	if w.readiness() != 5:
		msg += "adjust_reentry gave %d; " % w.readiness()
	w.spend_time(3, "practice")
	w.sleep()
	var saves := SaveSystem.new(w.state)
	saves.register_system(WorldCycle.SYSTEM_ID, w.to_dict, w.load_dict)
	var snap := saves.snapshot("1")
	var st2 := GameState.new(reg)
	var w2 := WorldCycle.new(st2, {}, {}, REENTRY)
	var loads := SaveSystem.new(st2)
	loads.register_system(WorldCycle.SYSTEM_ID, w2.to_dict, w2.load_dict)
	if not loads.load_data(snap):
		return msg + "load failed %s" % loads.errors
	if not w2.is_dreaming() or w2.day != 2 or w2.lucidity != 5 or w2.readiness() != w.readiness():
		msg += "after load: %s; " % w2.summary()
	return msg


func test_separate_from_other_systems() -> String:
	var w := _world()
	w.spend_time(4, "practice")
	w.sleep()
	w.lucidity_from_encounter(0)
	if not w.state.understanding.is_empty() or not w.state.relationships.is_empty() or not w.state.flags.values().all(func(v): return v == false):
		return "world cycle touched other systems"
	return ""
