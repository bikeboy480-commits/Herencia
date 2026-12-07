extends RefCounted
## SaveSystem: slots, namespaces, backups, format and content migrations (T-11a).

const VECTORS := "res://../tests/vectors/saves"
const TMP_ROOT := "user://test_saves"

var reg: ContentRegistry


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func _clean() -> void:
	for ns in ["sandbox", "canonical"]:
		var dir := TMP_ROOT.path_join(ns)
		if DirAccess.dir_exists_absolute(dir):
			for f in DirAccess.get_files_at(dir):
				DirAccess.remove_absolute(dir.path_join(f))


func _system(st: GameState) -> SaveSystem:
	var s := SaveSystem.new(st)
	s.root = TMP_ROOT
	return s


static func _vector(name: String) -> Dictionary:
	var path := ProjectSettings.globalize_path("res://").path_join("../tests/vectors/saves").path_join(name).simplify_path()
	return JSON.parse_string(FileAccess.get_file_as_string(path))


## Pack manifest with migrations, as a later pack version would ship it.
func _migrating_registry() -> ContentRegistry:
	var r := ContentRegistry.new()
	r.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())
	var m: Dictionary = r.packs["pueblo_de_pruebas"]["manifest"].duplicate(true)
	m["migrations"] = {
		"renamed": {"pdp.flag.old_met": "pdp.flag.older", "pdp.flag.older": "pdp.flag.met_vendor",
			"pdp.dlg.old_dialogue": "pdp.dlg.guia"},
		"retired": ["pdp.flag.gone"],
	}
	r.packs["pueblo_de_pruebas"]["manifest"] = m
	return r


func test_save_and_load_round_trip() -> String:
	_clean()
	var st := GameState.new(reg)
	var saves := _system(st)
	st.apply([{"op": "set_flag", "flag": "pdp.flag.met_vendor", "value": true},
		{"op": "add_counter", "counter": "pdp.ctr.coins", "amount": -2, "grant": "pdp.grant.compra_pan"},
		{"op": "unlock_guide", "entry": "pdp.fg.criatura_a", "part": "orig1"}])
	var learner := LearnerModel.new(reg)
	st.learner = learner
	saves.register_system(LearnerModel.SYSTEM_ID, learner.to_dict, learner.load_dict)
	learner.observe_typed({"result": "intent", "intent": "pdp.int.greet", "formulation": "pdp.frm.greet_hola"}, [], "pdp.dlg.tienda", false)
	saves.location = {"area": "testing_village", "x": 100, "y": 200, "facing": "up"}
	saves.play_time_s = 61.5
	if not saves.save("1"):
		return "save failed %s" % saves.errors
	var st2 := GameState.new(reg)
	var loads := _system(st2)
	var learner2 := LearnerModel.new(reg)
	st2.learner = learner2
	loads.register_system(LearnerModel.SYSTEM_ID, learner2.to_dict, learner2.load_dict)
	if not loads.load_slot("1"):
		return "load failed %s" % loads.errors
	var msg := ""
	if not st2.flags["pdp.flag.met_vendor"] or st2.counters["pdp.ctr.coins"] != 8:
		msg += "state lost; "
	if not st2.check({"op": "guide_unlocked", "entry": "pdp.fg.criatura_a", "part": "orig1"}):
		msg += "guide lost; "
	if learner2.score("pdp.frm.greet_hola", "independent_recall") != learner.score("pdp.frm.greet_hola", "independent_recall") \
			or learner2.score("pdp.frm.greet_hola", "independent_recall") <= 0.0 \
			or not st2.check({"op": "mastery", "target": "pdp.int.greet", "skill": "supported_recall", "at_least": 0.2}):
		msg += "mastery lost; "
	if loads.location.get("area") != "testing_village" or int(loads.location.get("x")) != 100 or loads.location.get("facing") != "up":
		msg += "location %s; " % loads.location
	if int(loads.play_time_s) != 61:
		msg += "play time %s; " % loads.play_time_s
	# A grant recorded before saving never applies again after loading.
	st2.apply([{"op": "add_counter", "counter": "pdp.ctr.coins", "amount": -2, "grant": "pdp.grant.compra_pan"}])
	if st2.counters["pdp.ctr.coins"] != 8:
		msg += "grant reapplied after load; "
	if not loads.warnings.is_empty():
		msg += "warnings %s; " % loads.warnings
	return msg


func test_file_is_ids_and_versions_only() -> String:
	_clean()
	var st := GameState.new(reg)
	var saves := _system(st)
	st.apply([{"op": "set_flag", "flag": "pdp.flag.met_vendor", "value": true}])
	saves.save("2")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(saves.slot_path("2")))
	var msg := ""
	for k in ["format", "format_version", "namespace", "slot", "saved_at", "packs", "state", "systems"]:
		if not data.has(k):
			msg += "missing %s; " % k
	if data.get("format_version") != SaveSystem.FORMAT_VERSION or data.get("namespace") != "sandbox":
		msg += "header %s %s; " % [data.get("format_version"), data.get("namespace")]
	if data["packs"].get("pueblo_de_pruebas") != reg.packs["pueblo_de_pruebas"]["manifest"]["version"]:
		msg += "pack version; "
	# No display text: strings from the pack must not appear in the file.
	var raw := FileAccess.get_file_as_string(saves.slot_path("2"))
	var table: Dictionary = reg.strings.get("es-MX", {})
	for key in table:
		var text := str(table[key])
		if text.length() >= 6 and raw.contains(text):
			msg += "content text in save; "
			break
	return msg


func test_namespaces_are_separate() -> String:
	_clean()
	var st := GameState.new(reg)
	var saves := _system(st)
	saves.save("1")
	var msg := ""
	if not saves.slot_path("1").contains("/sandbox/"):
		msg += "path %s; " % saves.slot_path("1")
	var data := saves.snapshot("1")
	data["namespace"] = "canonical"
	if saves.load_data(data) or not "E_SAVE_NAMESPACE" in saves.errors:
		msg += "loaded a canonical save into the sandbox; "
	# A canonical runtime with a noncanonical pack loaded refuses to save or load.
	st.save_namespace = "canonical"
	if saves.save("1") or not "E_SAVE_MIXED_CONTENT" in saves.errors:
		msg += "canonical save with sandbox content; "
	if saves.has_slot("1"):
		msg += "canonical folder sees the sandbox slot; "
	return msg


func test_backup_and_damaged_slot() -> String:
	_clean()
	var st := GameState.new(reg)
	var saves := _system(st)
	st.apply([{"op": "set_counter", "counter": "pdp.ctr.coins", "value": 5}])
	saves.save("1")
	st.apply([{"op": "set_counter", "counter": "pdp.ctr.coins", "value": 6}])
	saves.save("1")
	var msg := ""
	if not FileAccess.file_exists(saves.slot_path("1") + ".bak"):
		msg += "no backup; "
	if FileAccess.file_exists(saves.slot_path("1") + ".tmp"):
		msg += "temp file left; "
	var f := FileAccess.open(saves.slot_path("1"), FileAccess.WRITE)
	f.store_string("{not json")
	f.close()
	var st2 := GameState.new(reg)
	var loads := _system(st2)
	if not loads.load_slot("1") or st2.counters["pdp.ctr.coins"] != 5:
		msg += "backup not used: %s %s; " % [loads.errors, st2.counters]
	if not "W_SAVE_BACKUP_USED 1" in loads.warnings:
		msg += "no backup warning %s; " % loads.warnings
	if loads.load_slot("9") or not "E_SAVE_MISSING 9" in loads.errors:
		msg += "missing slot %s; " % loads.errors
	if loads.save("../x") or loads.load_slot("Bad Slot"):
		msg += "accepted a bad slot name; "
	var slots := loads.list_slots()
	if slots.size() != 1 or slots[0]["slot"] != "1":
		msg += "list %s; " % [slots]
	loads.delete_slot("1")
	if loads.has_slot("1"):
		msg += "delete left files; "
	return msg


func test_content_migrations() -> String:
	var r := _migrating_registry()
	var st := GameState.new(r)
	var saves := _system(st)
	var learner := LearnerModel.new(r)
	saves.register_system(LearnerModel.SYSTEM_ID, learner.to_dict, learner.load_dict)
	var guide := FieldGuide.new(r, st)
	saves.register_system(FieldGuide.SYSTEM_ID, guide.to_dict, guide.load_dict)
	if not saves.load_data(_vector("migration_v1.json")):
		return "load failed %s" % saves.errors
	var msg := ""
	if guide.seen.keys() != ["pdp.fg.criatura_a"]:
		msg += "guide seen %s; " % [guide.seen.keys()]
	if learner.score("pdp.int.greet", "independent_recall") != 0.5 or learner.items.has("pdp.frm.greet_gone") \
			or not learner.items.has("zzz.int.kept"):
		msg += "learner items %s; " % [learner.items.keys()]
	elif learner.items["pdp.int.greet"]["contexts"] != ["pdp.dlg.tienda", "pdp.dlg.guia"]:
		msg += "learner contexts %s; " % [learner.items["pdp.int.greet"]["contexts"]]
	if not st.flags.get("pdp.flag.met_vendor", false):
		msg += "chained rename not applied; "
	for gone in ["pdp.flag.old_met", "pdp.flag.older", "pdp.flag.gone", "pdp.flag.removed"]:
		if st.flags.has(gone):
			msg += "%s kept; " % gone
	if not st.flags.get("zzz.flag.kept", false):
		msg += "unloaded namespace dropped; "
	if st.variants.has("pdp.dlg.old_dialogue#start") or not st.variants.has("pdp.dlg.guia#start"):
		msg += "variant keys %s; " % st.variants
	# Quest saved at a stage that no longer exists starts over without paying its reward twice.
	if st.quest_status("pdp.qst.pan") != "inactive":
		msg += "quest %s; " % st.quests
	for w in ["W_SAVE_ID_RENAMED 2", "W_SAVE_ID_RETIRED 1", "W_SAVE_ID_UNKNOWN 1", "W_SAVE_ID_STAGE 1", "W_SAVE_PACK_MISSING"]:
		if not w in saves.warnings:
			msg += "no %s in %s; " % [w, saves.warnings]
	if saves.location.get("area") != "testing_village":
		msg += "location; "
	# Sections of systems that are not registered survive the next save.
	if saves.snapshot("1")["systems"].get("zzz_future_system", {}).get("value") != 3:
		msg += "unclaimed system section lost; "
	return msg


func test_format_0_upgrade_and_newer_refused() -> String:
	var st := GameState.new(reg)
	var saves := _system(st)
	var msg := ""
	if not saves.load_data(_vector("legacy_v0.json")):
		msg += "legacy load failed %s; " % saves.errors
	elif not st.flags["pdp.flag.met_vendor"] or st.counters["pdp.ctr.coins"] != 9:
		msg += "legacy state lost; "
	var future := saves.snapshot("1")
	future["format_version"] = SaveSystem.FORMAT_VERSION + 1
	if saves.load_data(future) or not ("E_SAVE_FORMAT_NEWER %d" % (SaveSystem.FORMAT_VERSION + 1)) in saves.errors:
		msg += "newer format accepted; "
	var newer_pack := saves.snapshot("1")
	newer_pack["packs"]["pueblo_de_pruebas"] = "99.0.0"
	if saves.load_data(newer_pack) or not "E_SAVE_PACK_NEWER" in saves.errors:
		msg += "newer pack accepted; "
	if saves.load_data({"hello": 1}) or not "E_SAVE_FORMAT" in saves.errors:
		msg += "garbage accepted; "
	return msg


func test_registered_system_section() -> String:
	_clean()
	var st := GameState.new(reg)
	var saves := _system(st)
	var box := {"n": 4, "id": "pdp.flag.old_met"}
	saves.register_system("probe", func(): return box.duplicate(),
		func(d: Dictionary, s: SaveSystem): box["n"] = int(d["n"]); box["id"] = s.migrate_id(str(d["id"])))
	saves.save("3")
	box["n"] = 0
	var r := _migrating_registry()
	var st2 := GameState.new(r)
	var loads := _system(st2)
	var got := {}
	loads.register_system("probe", func(): return got,
		func(d: Dictionary, s: SaveSystem): got["n"] = int(d["n"]); got["id"] = s.migrate_id(str(d["id"])))
	if not loads.load_slot("3"):
		return "load failed %s" % loads.errors
	return "" if got.get("n") == 4 and got.get("id") == "pdp.flag.met_vendor" else "section %s" % got


func test_compare_versions() -> String:
	var t := [["0.1.0", "0.1.0", 0], ["0.2.0", "0.10.0", -1], ["1.0.0", "0.9.9", 1], ["0.4.1", "0.4.0", 1]]
	for c in t:
		if SaveSystem.compare_versions(c[0], c[1]) != c[2]:
			return "compare %s" % [c]
	return ""
