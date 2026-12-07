extends RefCounted
## AudioDirector (D-020): config, buses, music context and crossfades, stingers, volumes,
## SFX cues, footsteps, typing pitches, and the testing village wiring.

const SCENE := "res://scenes/testing_village/movement_test.tscn"
const SETTINGS := "user://test_audio_settings.cfg"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _director() -> AudioDirector:
	var a := AudioDirector.new()
	a.settings_path = SETTINGS
	if FileAccess.file_exists(SETTINGS):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SETTINGS))
	tree.root.add_child(a)
	return a


func test_config_streams_all_load() -> String:
	var cfg := AudioDirector.load_config()
	var msg := ""
	if int(cfg.get("version", 0)) != 1:
		msg += "config version %s; " % cfg.get("version")
	for id in cfg.get("music", {}):
		var cue: Dictionary = cfg["music"][id]
		if not ResourceLoader.exists(str(cue["stream"])):
			msg += "%s stream missing; " % id
			continue
		if cue.get("stinger", false):
			continue
		# Loops end on a bar line (brief: loop point on a bar line, no fade-out).
		var bars: float = (load(str(cue["stream"])) as AudioStream).get_length() * float(cue["bpm"]) / 60.0 / 4.0
		if absf(bars - roundf(bars)) > 0.01 or bars < 15.5:
			msg += "%s loop is %.3f bars; " % [id, bars]
	for id in cfg.get("sfx", {}):
		var paths: Array = cfg["sfx"][id].get("streams", [])
		if paths.is_empty():
			msg += "%s has no streams; " % id
		for p in paths:
			if not ResourceLoader.exists(str(p)):
				msg += "%s stream %s missing; " % [id, p]
	return msg


func test_context_cues_are_defined() -> String:
	var a := _director()
	var msg := ""
	var ctx: Dictionary = a.config["contexts"]
	var refs: Array = ctx["areas"].values() + ctx["dialogues"].values()
	refs += [ctx["conversation"], ctx["encounter"], ctx["victory"], ctx["failure"]]
	refs += a.config["footsteps"].values()
	refs += [a.config["typing"]["key_cue"], a.config["typing"]["accent_cue"]]
	for r in refs:
		if not a.has_cue(str(r)):
			msg += "undefined cue %s; " % r
	a.queue_free()
	return msg


func test_buses_exist() -> String:
	AudioDirector.ensure_buses()
	for b in ["Music", "SFX"]:
		var i := AudioServer.get_bus_index(b)
		if i < 0:
			return "bus %s missing" % b
		if AudioServer.get_bus_send(i) != &"Master":
			return "bus %s sends to %s" % [b, AudioServer.get_bus_send(i)]
	return ""


func test_area_override_and_crossfade() -> String:
	var a := _director()
	var msg := ""
	a.set_area("testing_village")
	if a.current_cue != "mus.village":
		msg += "area cue %s; " % a.current_cue
	var first := a._active
	a.set_override(a.dialogue_cue("pdp.dlg.tienda"))
	if a.current_cue != "mus.shop":
		msg += "shop dialogue cue %s; " % a.current_cue
	if a._active == first:
		msg += "crossfade did not switch players; "
	a.set_override(a.dialogue_cue("pdp.dlg.unknown"))
	if a.current_cue != "mus.conversation":
		msg += "default conversation cue %s; " % a.current_cue
	a.set_override("")
	if a.current_cue != "mus.village":
		msg += "back to area %s; " % a.current_cue
	var active := a._active
	a.play_music("mus.village")
	if a._active != active:
		msg += "same cue restarted; "
	a.queue_free()
	return msg


func test_crossfade_reaches_target_volumes() -> String:
	var a := _director()
	a.config["crossfade_s"] = 0.05
	a.set_area("testing_village")
	var start := Time.get_ticks_msec()
	while Time.get_ticks_msec() - start < 300:
		await tree.process_frame
	a.set_override("mus.encounter")
	start = Time.get_ticks_msec()
	while Time.get_ticks_msec() - start < 300:
		await tree.process_frame
	var on: AudioStreamPlayer = a._music[a._active]
	var off: AudioStreamPlayer = a._music[1 - a._active]
	var msg := ""
	if absf(on.volume_db - float(a.config["music"]["mus.encounter"]["volume_db"])) > 0.5:
		msg += "incoming at %.1f dB; " % on.volume_db
	if off.volume_db > AudioDirector.SILENT_DB + 0.5 or off.playing:
		msg += "outgoing still at %.1f dB, playing %s; " % [off.volume_db, off.playing]
	if not (on.stream as AudioStreamOggVorbis).loop:
		msg += "looped cue not set to loop; "
	a.queue_free()
	return msg


func test_stinger_ducks_and_returns() -> String:
	var a := _director()
	var msg := ""
	a.set_area("testing_village")
	a.set_override("mus.encounter")
	var cue := a.stinger_for_result({"objective": "achieved", "safety": "safe"})
	if cue != "mus.victory":
		msg += "achieved -> %s; " % cue
	if a.stinger_for_result({"objective": "not_achieved", "safety": "withdrew"}) != "mus.failure":
		msg += "not achieved should be failure; "
	a.set_override("")  # the encounter ended: the area comes back after the stinger
	a.play_stinger(cue)
	if a.stinger_cue != "mus.victory" or a.current_cue != "":
		msg += "stinger %s, music %s while it plays; " % [a.stinger_cue, a.current_cue]
	if (a._stinger_player.stream as AudioStreamOggVorbis).loop:
		msg += "stinger loops; "
	var len_s: float = a._stinger_player.stream.get_length()
	if len_s < 3.0 or len_s > 8.0:
		msg += "victory stinger %.1fs, want 3 to 8; " % len_s
	a.set_override("mus.shop")  # context changes during the stinger wait for it
	if a.current_cue != "":
		msg += "music started during stinger; "
	a._process(len_s + 0.1)
	if a.stinger_cue != "" or a.current_cue != "mus.shop":
		msg += "after stinger: stinger %s, music %s; " % [a.stinger_cue, a.current_cue]
	a.queue_free()
	return msg


func test_resume_position() -> String:
	var a := _director()
	a.set_area("testing_village")
	a._resume["mus.village"] = {"pos": 12.5, "at": Time.get_ticks_msec()}
	a.set_override("mus.conversation")
	a._resume["mus.village"] = {"pos": 12.5, "at": Time.get_ticks_msec()}
	a.set_override("")
	var p: AudioStreamPlayer = a._music[a._active]
	var pos := p.get_playback_position()
	a.queue_free()
	return "" if pos >= 12.0 else "village resumed at %.2fs, want about 12.5" % pos


func test_volumes_persist() -> String:
	var a := _director()
	var msg := ""
	if absf(a.volumes["music"] - 0.7) > 0.001:
		msg += "default music volume %s; " % a.volumes["music"]
	a.set_volume("music", 0.25)
	a.set_volume("sfx", 2.0)
	var i := AudioServer.get_bus_index("Music")
	if absf(AudioServer.get_bus_volume_db(i) - linear_to_db(0.25)) > 0.01:
		msg += "Music bus at %.2f dB; " % AudioServer.get_bus_volume_db(i)
	var b := AudioDirector.new()
	b.settings_path = SETTINGS
	b.load_settings()
	if absf(b.volumes["music"] - 0.25) > 0.001 or absf(b.volumes["sfx"] - 1.0) > 0.001:
		msg += "reloaded %s; " % b.volumes
	b.set_volume("music", 0.0)
	if not AudioServer.is_bus_mute(i):
		msg += "zero volume did not mute; "
	if absf(b.cycle_volume("music") - 1.0) > 0.001 or absf(b.cycle_volume("music") - 0.75) > 0.001:
		msg += "cycle order wrong; "
	b.set_volume("music", 0.7)
	b.set_volume("sfx", 0.8)
	b.free()
	a.queue_free()
	return msg


func test_sfx_cues_play() -> String:
	var a := _director()
	var msg := ""
	for id in a.config["sfx"]:
		var v := a.play_sfx(id)
		if v == null or v.stream == null:
			msg += "%s did not play; " % id
		elif v.bus != &"SFX":
			msg += "%s on bus %s; " % [id, v.bus]
	if a.play_sfx("sfx.nope") != null:
		msg += "unknown cue played; "
	var v := a.play_sfx("sfx.step.dirt")
	if absf(v.pitch_scale - 1.0) > 0.05 + 0.0001:
		msg += "step jitter %.3f beyond 5%%; " % v.pitch_scale
	a.queue_free()
	return msg


func test_footstep_and_typing_mapping() -> String:
	var a := _director()
	var msg := ""
	if a.footstep_cue("grass") != "sfx.step.dirt" or a.footstep_cue("path") != "sfx.step.stone":
		msg += "surfaces %s/%s; " % [a.footstep_cue("grass"), a.footstep_cue("path")]
	if a.footstep_cue("lava") != "sfx.step.dirt":
		msg += "unknown surface -> %s; " % a.footstep_cue("lava")
	var scale: Array = a.config["typing"]["scale_semitones"]
	var allowed := []
	for s in scale:
		allowed.append(snappedf(pow(2.0, float(s) / 12.0), 0.0001))
	for ch in "holaqué":
		var s: Array = a.typing_sound(ch)
		if not snappedf(s[1], 0.0001) in allowed:
			msg += "'%s' pitch %.4f off the scale; " % [ch, s[1]]
	if a.typing_sound("a")[0] != "sfx.type.key" or a.typing_sound("á")[0] != "sfx.type.accent":
		msg += "accent cue mapping; "
	if a.typing_sound("ñ")[0] != "sfx.type.accent":
		msg += "ñ should ring the accent bell; "
	if a.typing_sound("e")[1] != a.typing_sound("é")[1]:
		msg += "é should share e's pitch; "
	a.queue_free()
	return msg


func test_jukebox_cycles_loops_only() -> String:
	var a := _director()
	a.set_area("testing_village")
	var seen := []
	for i in 20:
		var c := a.jukebox_next()
		if c == "":
			break
		seen.append(c)
		if a.config["music"][c].get("stinger", false):
			return "jukebox played stinger %s" % c
	var msg := ""
	if seen.size() != 7:
		msg += "jukebox saw %d cues; " % seen.size()
	if a.current_cue != "mus.village":
		msg += "after the jukebox the area should play, got %s; " % a.current_cue
	a.queue_free()
	return msg


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	tree.root.add_child(s)
	s.audio.settings_path = SETTINGS
	return s


func test_village_music_and_footsteps() -> String:
	var s := _spawn()
	await tree.physics_frame
	var msg := ""
	if s.audio.current_cue != "mus.village":
		msg += "village plays %s; " % s.audio.current_cue
	var used: Array = []
	s.audio._next_voice = 0
	for i in 40:
		s.player.step(Vector2.RIGHT, 1.0 / 60.0)
		s._footsteps()
	for v in s.audio._sfx:
		if v.stream != null:
			used.append(v.stream.resource_path.get_file())
	var steps := used.filter(func(f): return str(f).begins_with("step_"))
	if steps.is_empty():
		msg += "walking played no footsteps; "
	s.queue_free()
	return msg


func test_shop_conversation_music_and_answer_sounds() -> String:
	var s := _spawn()
	await tree.physics_frame
	var msg := ""
	var shop: PlayerController
	for n in s.npcs:
		if s.cast_of[n].get("dialogue", "") == "pdp.dlg.tienda":
			shop = n
	s.player.position = shop.position + Vector2(0, 40)
	s.toggle_conversation()
	if s.audio.current_cue != "mus.shop":
		msg += "shop talk plays %s; " % s.audio.current_cue
	# Advance to the typed input, then answer something unmatched.
	for i in 10:
		if s.panel.view.get("kind") == "input":
			break
		s.panel.page = s.panel.pages.size() - 1
		if s.panel.view.get("kind") == "line":
			s._show(s.active.advance())
		else:
			s._show(s.active.choose(0))
	if s.panel.view.get("kind") == "input":
		s.audio._next_voice = 0
		s._on_submitted("zzzz qqqq")
		var f: String = s.audio._sfx[0].stream.resource_path.get_file()
		if f != "answer_wrong.ogg" and f != "answer_unclear.ogg":
			msg += "unmatched reply played %s; " % f
	else:
		msg += "never reached the shop input (%s); " % s.panel.view.get("kind")
	s.end_conversation()
	if s.audio.override_cue != "" or s.audio.current_cue != "mus.village":
		msg += "after talk: override %s, music %s; " % [s.audio.override_cue, s.audio.current_cue]
	s.queue_free()
	return msg


func test_creature_encounter_music_and_stinger() -> String:
	var s := _spawn()
	await tree.physics_frame
	var msg := ""
	var creature: PlayerController
	for n in s.npcs:
		if s.cast_of[n].get("encounter", "") == "pdp.enc.puente":
			creature = n
	s.player.position = creature.position + Vector2(0, 40)
	s.toggle_conversation()
	if s.audio.current_cue != "mus.encounter":
		msg += "encounter plays %s; " % s.audio.current_cue
	# Leave calmly: retirarse resolves to a withdrew outcome (not achieved -> failure stinger).
	for i in 20:
		var v: Dictionary = s.panel.view
		if s.encounter_runner.outcome != "" or v.is_empty():
			break
		if v.get("kind") == "choice":
			var idx: int = s.encounter_runner.enc["commands"].find("retirarse")
			s.panel.page = s.panel.pages.size() - 1
			s._show(s.active.choose(idx))
		elif v.get("kind") == "line":
			s._show(s.active.advance())
		else:
			break
	if s.encounter_runner.outcome == "":
		msg += "encounter did not resolve; "
	elif s.audio.stinger_cue == "":
		msg += "no stinger after outcome %s; " % s.encounter_runner.outcome
	s.end_conversation()
	s.queue_free()
	return msg
