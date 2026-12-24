extends RefCounted
## Playtest flags (docs/playtest-flags.md): the flag button sits clear of the touch controls,
## a flag is saved on the device with a screenshot and where the player stood, the queue
## survives a restart, and the GitHub issue carries the note, the screenshot link and the
## context. No network here: PlaytestFlags.online is false.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const KEY := "user://test_playtest.cfg"
const QUEUE := "user://test_flags"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _clean() -> void:
	DirAccess.remove_absolute(KEY)
	var d := DirAccess.open(QUEUE)
	if d != null:
		for n in d.get_directories():
			for f in ["shot.png", "flag.json"]:
				DirAccess.remove_absolute(QUEUE.path_join(n).path_join(f))
			DirAccess.remove_absolute(QUEUE.path_join(n))


func _flags() -> PlaytestFlags:
	_clean()
	var f := PlaytestFlags.new()
	f.key_path = KEY
	f.queue_dir = QUEUE
	f.online = false
	tree.root.add_child(f)
	return f


func _scene() -> Node:
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.flag_sheet.flags.online = false
	s.flag_sheet.flags.queue_dir = QUEUE
	s.flag_sheet.flags.key_path = KEY
	s.flag_sheet.flags.token = ""
	return s


func test_button_is_clear_of_the_touch_controls() -> String:
	var s := _scene()
	var fs: FlagSheet = s.flag_sheet
	var b := fs.button_rect()
	var t: TouchControls = s.touch
	var msg := ""
	if b.intersects(t.menu_rect()):
		msg = "flag button overlaps the menu button"
	elif b.position.y > 60:
		msg = "flag button not at the top: %s" % b
	elif b.grow(8).has_point(t.talk_center()) or b.grow(8).has_point(t.stick_home()):
		msg = "flag button near the stick or talk button"
	elif b.position.x < t.safe.position.x + TouchControls.STICK_ZONE_W:
		msg = "flag button inside the stick zone"
	s.queue_free()
	return msg


func test_tap_opens_sheet_and_send_queues_a_flag_with_context() -> String:
	var s := _scene()
	await tree.process_frame
	var fs: FlagSheet = s.flag_sheet
	_clean()
	fs.flags.token = "github_pat_" + "x".repeat(40)
	var c := fs.button_rect().get_center()
	var down := InputEventScreenTouch.new()
	down.position = c
	down.pressed = true
	var up := down.duplicate()
	up.pressed = false
	fs.handle_touch(down)
	fs.handle_touch(up)
	if not fs.is_open:
		s.queue_free()
		return "tap did not open the sheet"
	if s.touch.active:
		s.queue_free()
		return "touch controls still active under the sheet"
	fs.note.text = "Wall seam looks off here"
	fs._primary()
	var ids := fs.flags.pending()
	var msg := ""
	if fs.is_open:
		msg = "send did not close the sheet"
	elif ids.size() != 1:
		msg = "expected 1 waiting flag, got %d" % ids.size()
	else:
		var d := fs.flags.read(ids[0])
		var ctx: Dictionary = d.get("context", {})
		for k in ["build", "section", "screen", "position", "game_time", "day_part", "device", "utc"]:
			if not ctx.has(k):
				msg = "context lacks %s" % k
		if str(ctx.get("section", "")) != s.section_id:
			msg = "section %s, scene is in %s" % [ctx.get("section"), s.section_id]
		if d.get("note") != "Wall seam looks off here":
			msg = "note not kept"
	if not s.touch.active and msg == "":
		msg = "touch controls not given back after send"
	s.queue_free()
	_clean()
	return msg


func test_queue_survives_restart_until_issue_is_filed() -> String:
	var f := _flags()
	var img := Image.create(64, 36, false, Image.FORMAT_RGB8)
	var id := f.add("note", img, {"section": "vgb.section.x"})
	f.queue_free()
	var g := PlaytestFlags.new()
	g.key_path = KEY
	g.queue_dir = QUEUE
	g.online = false
	tree.root.add_child(g)
	var msg := ""
	if g.pending() != PackedStringArray([id]):
		msg = "flag lost on restart: %s" % g.pending()
	elif not FileAccess.file_exists(QUEUE.path_join(id).path_join("shot.png")):
		msg = "screenshot not saved"
	g.remove(id)
	if msg == "" and not g.pending().is_empty():
		msg = "remove left the flag"
	g.queue_free()
	_clean()
	return msg


func test_issue_has_note_screenshot_label_and_context() -> String:
	var data := {"id": "20261221-190000-001", "note": "Door leads nowhere\nsecond line",
		"has_image": true, "image_done": true,
		"context": {"section": "vgb.section.market", "position": "10, 20"}}
	var iss := PlaytestFlags.issue_for(data)
	if iss["title"] != "Flag: Door leads nowhere":
		return "title %s" % iss["title"]
	if iss["labels"] != [PlaytestFlags.LABEL]:
		return "labels %s" % [iss["labels"]]
	var body: String = iss["body"]
	if not "flags/20261221-190000-001.png?raw=true" in body:
		return "no screenshot link"
	if not "vgb.section.market" in body or not "second line" in body:
		return "body lacks context or note"
	var empty := PlaytestFlags.issue_for({"id": "a", "note": "", "has_image": false, "context": {"section": "s"}})
	if empty["title"] != "Flag: s (no note)":
		return "empty title %s" % empty["title"]
	if "raw=true" in str(empty["body"]):
		return "screenshot link without a screenshot"
	return ""


func test_token_paste_is_checked_and_kept_on_device() -> String:
	var f := _flags()
	var msg := ""
	if f.set_token("hello"):
		msg = "short junk accepted"
	elif not f.set_token("  Bearer github_pat_" + "a".repeat(40) + "  "):
		msg = "good token refused"
	elif f.set_token("x".repeat(60)):
		msg = "a voice key was taken for a GitHub token"
	elif PlaytestFlags.load_token(KEY) != "github_pat_" + "a".repeat(40):
		msg = "token not saved cleanly"
	f.queue_free()
	_clean()
	return msg


func test_setup_code_survives_a_text_message() -> String:
	var pat := "github_pat_" + "aB3_".repeat(20)
	var code := PlaytestFlags.make_code(pat, "voicekey+/123")
	var got := PlaytestFlags.read_code("Hi! Herencia setup:\n%s\nSee you Saturday" % code)
	if got != {"flags": pat, "voice": "voicekey+/123"}:
		return "code did not survive"
	for junk in ["", "hello", "HERENCIA1:", "HERENCIA1:abcde", "HERENCIA1:abcd", code.left(40)]:
		if not PlaytestFlags.read_code(junk).is_empty():
			return "junk or cut code accepted: %d chars" % junk.length()
	return ""


func test_setup_steps_set_up_a_phone() -> String:
	var s := _scene()
	await tree.process_frame
	var fs: FlagSheet = s.flag_sheet
	fs.speech.key_path = "user://test_flag_voice.cfg"
	s.talk.speech.key_path = fs.speech.key_path
	s.talk.settings.path = ""
	s.talk.panel.english_help = false
	_clean()
	fs.flags.tester = ""
	var msg := ""
	# before setup a flag is still kept
	fs.open()
	fs.note.text = "early"
	fs._primary()
	if fs.flags.pending().size() != 1:
		msg = "flag before setup was lost"
	if fs.invite() != "":
		msg = "invite without a token"
	fs.open_setup()
	if fs.use_code("not it") or fs.step != "code":
		msg = "junk code accepted"
	var pat := "github_pat_" + "c".repeat(60)
	fs.use_code("Setup " + PlaytestFlags.make_code(pat, "v".repeat(40)))
	if fs.step != "name" or fs.flags.token != pat:
		msg = "code not taken"
	if s.talk.speech.api_key != "v".repeat(40):
		msg = "talk mic did not get the voice key"
	fs.note.text = "Ana"
	fs._primary()
	if fs.step != "english" or PlaytestFlags.load_tester(KEY) != "Ana":
		msg = "name not kept"
	var b: Rect2 = fs.buttons()["english_yes"]
	for down in [true, false]:
		var e := InputEventScreenTouch.new()
		e.position = b.get_center()
		e.pressed = down
		fs.handle_touch(e)
	if fs.is_open or not s.talk.panel.english_help or fs.needs_setup():
		msg = "setup did not finish"
	var id := fs.flags.add("later", null, {"section": "s"})
	if str(fs.flags.read(id)["context"].get("tester")) != "Ana":
		msg = "flag lacks the tester"
	if PlaytestFlags.read_code(fs.invite()) != {"flags": pat, "voice": "v".repeat(40)}:
		msg = "invite does not carry the setup"
	DirAccess.remove_absolute(fs.speech.key_path)
	s.queue_free()
	_clean()
	return msg


func test_shared_token_limits_retry_instead_of_asking_again() -> String:
	var f := _flags()
	f.token = "t"
	f._step = {"step": "issue", "id": "x"}
	f._on_response(HTTPRequest.RESULT_SUCCESS, 403, PackedStringArray(), "{\"message\": \"You have exceeded a secondary rate limit\"}".to_utf8_buffer())
	var msg := "" if f.state == "error" else "rate limit read as %s" % f.state
	f._on_response(HTTPRequest.RESULT_SUCCESS, 401, PackedStringArray(), "{}".to_utf8_buffer())
	if f.state != "bad_token":
		msg = "refused token read as %s" % f.state
	f.queue_free()
	_clean()
	return msg
