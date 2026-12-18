extends RefCounted
## Listening and speaking in conversations: recorded voices for the café barista
## (vgb.dlg.shop_barista, assets/audio/voice/es_mx/) play on each new line and replay normal or
## slow; spoken replies (Deepgram speech-to-text, SpeechInput) go to the matcher like typing,
## and unsure recognition asks again. No microphone or network here: replies are injected.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const KEY_FILE := "user://test_voice.cfg"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _cafe() -> Node:
	PaintedTravel.go("vgb.section.cafe", "vgb.screen.cafe_01", "from_portal", 0.0)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.talk.settings = UiSettings.new().load_file("")
	s.talk.speech.key_path = KEY_FILE
	s.talk.speech.api_key = ""
	s.player.position = Vector2(110, 170)
	return s


func _node(s: Node) -> String:
	return str(s.talk.runner.view.get("node", "")).get_slice("#", 1)


func test_barista_lines_are_voiced_player_replies_are_not() -> String:
	var s := _cafe()
	var v: VoiceLines = s.talk.voices
	var greet := v.stream_for("vgb.str.cafe_01_01")
	var reply := v.has_voice("vgb.str.cafe_01_03")
	s.queue_free()
	if greet == null:
		return "no voice stream for the greeting"
	return "" if not reply else "a player reply option has a voice file"


func test_new_line_plays_once_and_replays_slow() -> String:
	var s := _cafe()
	s.talk.start()
	var first: bool = s.talk.panel.voice_available and s.talk.voice_player.stream != null
	var greet_stream: AudioStream = s.talk.voice_player.stream
	# The greeting folds into the order prompt: one view, voiced once with the greeting.
	var prompt_key := str(s.talk.runner.view.get("text_key", ""))
	var kind := str(s.talk.runner.view.get("kind", ""))
	s.talk._show(s.talk.runner.advance())
	var changed: bool = s.talk.voice_player.stream != greet_stream
	var slow: bool = s.talk.replay(true)
	var pitch: float = s.talk.voice_player.pitch_scale
	var slow_stream: AudioStream = s.talk.voice_player.stream
	s.talk.replay(false)
	var normal: float = s.talk.voice_player.pitch_scale
	var normal_stream: AudioStream = s.talk.voice_player.stream
	s.end_talk()
	s.queue_free()
	if not first:
		return "greeting not voiced"
	if kind != "input" or prompt_key != "vgb.str.cafe_01_01" or changed:
		return "greeting not folded into the order prompt (%s %s, replayed %s)" % [kind, prompt_key, changed]
	# Slow plays the recorded slow take at normal pitch, not a stretched copy.
	if not slow or pitch != 1.0 or normal != 1.0 or slow_stream == normal_stream:
		return "replay slow %s pitch %s then %s" % [slow, pitch, normal]
	if slow_stream.get_length() <= normal_stream.get_length():
		return "slow take is not longer than the normal one"
	return ""


func test_touch_talk_shows_hold_mic_and_keyboard_stays_closed() -> String:
	var s := _cafe()
	s.talk.panel.touch_mode = true
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
	var p: DialoguePanel = s.talk.panel
	var mic := p.mic_visible()
	var field := p.input.visible
	var switch_label := p._button_label("talk") if p.footer_buttons().has("talk") else ""
	s.end_talk()
	s.queue_free()
	if not mic or field:
		return "talk start: mic %s field %s" % [mic, field]
	return "" if switch_label == TesterLanguage.ui("Escribir") else "no Escribir switch (%s)" % switch_label


func test_type_button_opens_keyboard_and_can_switch_back() -> String:
	var s := _cafe()
	s.talk.panel.touch_mode = true
	s.talk.start(true)
	s.talk._show(s.talk.runner.advance())
	var p: DialoguePanel = s.talk.panel
	var typed_field := p.input.visible and not p.mic_visible()
	p.set_typing(false)
	var back := p.mic_visible() and not p.input.visible
	s.end_talk()
	s.queue_free()
	if not typed_field:
		return "Escribir start did not open the field"
	return "" if back else "switching back to talk did not show the mic"


func test_hold_mic_without_key_asks_for_it() -> String:
	DirAccess.remove_absolute(ProjectSettings.globalize_path(KEY_FILE))
	var s := _cafe()
	s.talk.panel.touch_mode = true
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
	var p: DialoguePanel = s.talk.panel
	var press := InputEventScreenTouch.new()
	press.pressed = true
	press.position = p.mic_center()
	var used := p.handle_touch(press)
	var asking := p.key_entry and p.input.visible
	s.end_talk()
	s.queue_free()
	if not used:
		return "mic press not taken"
	return "" if asking else "no key prompt after holding the mic"


func test_heard_reply_is_matched_like_typing() -> String:
	var s := _cafe()
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
	s.talk._on_heard("un americano por favor", 0.93)
	var served := _node(s)
	var note: String = s.talk.panel.note
	s.end_talk()
	s.queue_free()
	if served != "r02":
		return "spoken order went to %s" % served
	return "" if note.ends_with("un americano por favor") else "heard text not shown (%s)" % note


func test_unsure_recognition_asks_again() -> String:
	var s := _cafe()
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
	s.talk._on_heard("un americano por favor", 0.2)
	var unsure := _node(s)
	s.end_talk()
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
	s.talk._on_heard("", 0.0)
	var empty := _node(s)
	s.end_talk()
	s.queue_free()
	if unsure != "n06":
		return "low-confidence reply went to %s, not the ask-again line" % unsure
	return "" if empty == "n04" else "nothing heard moved the talk to %s" % empty


func test_talk_without_key_asks_for_it_and_saves_it() -> String:
	DirAccess.remove_absolute(ProjectSettings.globalize_path(KEY_FILE))
	var s := _cafe()
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
	s.talk.toggle_talk()
	var asking: bool = s.talk.panel.key_entry
	s.talk.panel._on_input_submitted("Token abcdefghijklmnopqrstuvwxyz0123456789")
	var saved := SpeechInput.load_key(KEY_FILE)
	var still_input := _node(s)
	s.end_talk()
	s.queue_free()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(KEY_FILE))
	if not asking:
		return "Hablar without a key did not ask for one"
	if saved != "abcdefghijklmnopqrstuvwxyz0123456789":
		return "key not saved cleanly"
	return "" if still_input == "n04" else "pasting the key moved the talk to %s" % still_input


func test_parse_deepgram_response() -> String:
	var ok := SpeechInput.parse_response('{"results":{"channels":[{"alternatives":[{"transcript":" quiero un café ","confidence":0.97}]}]}}')
	var bad := SpeechInput.parse_response("not json")
	if ok["text"] != "quiero un café" or absf(ok["confidence"] - 0.97) > 0.001:
		return "parsed %s" % ok
	if bad["text"] != "" or bad["confidence"] != 0.0:
		return "bad body parsed as %s" % bad
	if not SpeechInput.is_unsure("hola", 0.3) or SpeechInput.is_unsure("hola", 0.9):
		return "unsure threshold wrong"
	return ""


func test_wav_bytes_header() -> String:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = 16000
	w.stereo = false
	var pcm := PackedByteArray()
	pcm.resize(3200)
	w.data = pcm
	var b := SpeechInput.wav_bytes(w)
	if b.slice(0, 4).get_string_from_ascii() != "RIFF" or b.slice(8, 12).get_string_from_ascii() != "WAVE":
		return "no RIFF/WAVE header"
	if b.decode_u32(24) != 16000 or b.decode_u32(40) != 3200 or b.size() != 44 + 3200:
		return "rate %d data %d size %d" % [b.decode_u32(24), b.decode_u32(40), b.size()]
	return ""


func test_panel_offers_voice_and_talk_buttons() -> String:
	var s := _cafe()
	s.talk.panel.touch_mode = true
	s.talk.start()
	var on_input: Dictionary = s.talk.panel.footer_buttons()
	s.talk._on_heard("un americano por favor", 0.95)
	var on_line: Dictionary = s.talk.panel.footer_buttons()
	s.end_talk()
	s.queue_free()
	if not on_line.has("voice") or not on_line.has("slow") or on_line.has("talk"):
		return "line buttons %s" % [on_line.keys()]
	return "" if on_input.has("talk") and on_input.has("voice") else "input buttons %s" % [on_input.keys()]


func test_walk_up_offers_talk_and_type_buttons_clear_of_the_corner() -> String:
	var t := TouchControls.new()
	t.safe = Rect2i(0, 0, 640, 360)
	t.type_ready = true
	var got := []
	t.type_pressed.connect(func(): got.append("type"))
	t.interact_pressed.connect(func(): got.append("talk"))
	for c in [t.type_center(), t.talk_center()]:
		for pressed in [true, false]:
			var e := InputEventScreenTouch.new()
			e.pressed = pressed
			e.position = c
			t.handle_touch(e)
	var corner := Vector2(640, 360).distance_to(t.talk_center())
	var stick := Vector2(0, 360).distance_to(t.stick_home())
	t.free()
	if got != ["type", "talk"]:
		return "buttons emitted %s" % [got]
	if corner < 70.0 or stick < 80.0:
		return "too close to the corner: talk %.0f stick %.0f" % [corner, stick]
	return ""


func test_reply_lists_can_be_spoken() -> String:
	var opts := [{"index": 0, "text": "Sí, muy bonito."}, {"index": 1, "text": "Todavía no."}]
	var got := [PaintedTalk.pick_option("si muy bonito", opts), PaintedTalk.pick_option("sí, muy bonito, gracias", opts),
		PaintedTalk.pick_option("todavia no", opts), PaintedTalk.pick_option("quiero un taco", opts)]
	if got != [0, 0, 1, -1]:
		return "picked %s" % [got]
	var p := DialoguePanel.new()
	p.touch_mode = true
	p.talk_enabled = true
	p.show_view({"kind": "choice", "text": "¿Ya vio el patio?", "options": opts})
	var mic := p.mic_visible()
	p.typing = true
	var typed := p.mic_visible()
	p.free()
	return "" if mic and not typed else "choice mic %s (typing %s)" % [mic, typed]


func test_order_spoken_at_the_try_again_list_is_taken() -> String:
	var s := _cafe()
	s.talk.start()
	s.talk._on_heard("americnao", 0.9)
	var mande := _node(s)
	s.talk._on_heard("americano por favor", 0.95)
	var served := _node(s)
	s.end_talk()
	s.queue_free()
	if mande != "n06":
		return "near miss went to %s" % mande
	return "" if served == "r02" else "order at the try-again list went to %s" % served
