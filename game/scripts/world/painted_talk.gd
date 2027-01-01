## Talking to people on painted sections (D-069): a crowd person with a `dialogue` (routines
## content) can be talked to. Standing within RANGE of their feet, E (or the talk button) frames
## both people above the panel and plays the dialogue through the same DialogueRunner and
## DialoguePanel as the tile-map village, with the same help: hints (F1 or the panel's hint
## button) and the English meaning (F2 or the panel's English button), both saved as interface
## settings. Range is measured feet to feet, so a person behind a counter is reached from its
## front (the café barista: 24 px across the bar).
##
## Line, choice and input views are supported. Encounter, stage and full-screen view nodes are
## not on painted sections yet: the conversation ends there with a warning.
class_name PaintedTalk
extends Node

## How close (px, feet to feet) the player must be to talk, unless the person sets `reach`.
const RANGE := 44.0

var registry: ContentRegistry
var state: GameState
var runner: DialogueRunner
var panel: DialoguePanel
var settings: UiSettings
var player: PlayerController
var camera: PixelCamera2D
## Talkable people: [{id, who: PlayerController, dialogue, facing}].
var people: Array[Dictionary] = []
## The person being talked to, or {}.
var partner: Dictionary = {}
## Unsupported node kinds met, for tests and the debug readout. IDs only.
var warnings: PackedStringArray = []
## Recorded voices for lines (listening). Plays each new line or prompt once; Oír / Lento replay.
var voices: VoiceLines
var voice_player: AudioStreamPlayer
## Spoken replies (speaking): Deepgram speech-to-text into the matcher.
var speech: SpeechInput
## Text key of the last voiced view, so a choice or input that repeats the line stays quiet.
var _voiced_key := ""
## Slow replay speed when a line has no recorded slow take (pitch kept by the Voice bus shift).
const SLOW := 0.8
## Recording keeps going this long after the talk button is let go, so the last syllable is kept.
const TAIL := 0.25


func setup(reg: ContentRegistry, ui: CanvasLayer, who: PlayerController, cam: PixelCamera2D,
		settings_path: String = UiSettings.PATH) -> void:
	registry = reg
	player = who
	camera = cam
	state = GameState.new(registry)
	runner = DialogueRunner.new(registry, state)
	settings = UiSettings.new().load_file(settings_path)
	camera.panel_top = DialoguePanel.PANEL.position.y
	panel = DialoguePanel.new()
	panel.advanced.connect(func(): _show(runner.advance()))
	panel.chosen.connect(func(i: int): _show(runner.choose(i)))
	panel.submitted.connect(_on_submitted)
	panel.exit_requested.connect(end)
	panel.menu_requested.connect(choose_instead)
	panel.hints_toggled.connect(func(on: bool): settings.set_flag("hints", on))
	panel.english_toggled.connect(func(on: bool): settings.set_flag("english_help", on))
	ui.add_child(panel)
	voices = VoiceLines.new(registry)
	voice_player = AudioStreamPlayer.new()
	voice_player.bus = _voice_bus()
	add_child(voice_player)
	speech = SpeechInput.new()
	add_child(speech)
	panel.talk_enabled = true
	panel.replay_requested.connect(replay)
	panel.talk_toggled.connect(toggle_talk)
	panel.talk_pressed.connect(talk_down)
	panel.talk_released.connect(talk_up)
	panel.key_submitted.connect(_on_key_submitted)
	speech.listening_changed.connect(func(on: bool):
		panel.listening = on
		panel.set_note("" if on else TesterLanguage.ui("Entendiendo...")))
	speech.heard.connect(_on_heard)
	speech.failed.connect(_on_speech_failed)
	panel.touch_mode = settings.get_flag("touch_controls") or OS.has_feature("mobile")
	panel.set_large_text(settings.get_flag("large_text"))
	panel.hints_enabled = settings.get_flag("hints")
	panel.english_help = settings.get_flag("english_help")


## Adds a crowd person when their entry names a dialogue that can start.
func add_person(id: String, who: PlayerController, entry: Dictionary) -> bool:
	var dlg := str(entry.get("dialogue", ""))
	if dlg == "" or not runner.can_start(dlg):
		return false
	people.append({"id": id, "who": who, "dialogue": dlg, "facing": who.facing,
		"reach": float(entry.get("reach", RANGE))})
	return true


func is_open() -> bool:
	return panel.is_open()


## The talkable person nearest the player within their reach (RANGE unless the routine sets
## `reach`, for a shopkeeper behind a deep counter), or {}.
func in_reach() -> Dictionary:
	var best: Dictionary = {}
	var best_d := INF
	for p in people:
		var who: PlayerController = p["who"]
		if not who.visible:
			continue
		var d := who.position.distance_to(player.position)
		if d <= float(p.get("reach", RANGE)) and d < best_d:
			best = p
			best_d = d
	return best


## Starts talking to the person in reach. Replies are spoken (the hold-to-talk mic) unless
## `typing`, which opens the keyboard instead; either can switch to the other mid-conversation.
## Returns true when a conversation opened.
func start(typing: bool = false) -> bool:
	var p := in_reach()
	if p.is_empty():
		return false
	var who: PlayerController = p["who"]
	var r := camera.begin_talk([player, who])
	if not r["fits"]:
		push_warning("talk: %s and the player do not fit above the panel" % p["id"])
	partner = p
	p["facing"] = who.facing
	player.step(Vector2.ZERO, 0.0)
	player.face_toward(who.position)
	who.face_toward(player.position)
	panel.typing = typing
	_show(runner.start(str(p["dialogue"])))
	return panel.is_open()


func end() -> void:
	if speech != null:
		speech.cancel()
	if voice_player != null:
		voice_player.stop()
	_voiced_key = ""
	if runner.is_active():
		runner.abort()
	panel.close()
	camera.end_conversation()
	if not partner.is_empty():
		var who: PlayerController = partner["who"]
		who.facing = str(partner["facing"])
		who.step(Vector2.ZERO, 0.0)
		partner = {}


func choose_instead() -> bool:
	if not runner.is_active() or runner.view.get("kind") != "input" or not runner.view.get("menu", false):
		return false
	_show(runner.choose_instead())
	return true


func toggle_hints() -> void:
	panel.hints_enabled = not panel.hints_enabled
	settings.set_flag("hints", panel.hints_enabled)
	panel.queue_redraw()


func toggle_english() -> bool:
	if not panel.has_gloss():
		return false
	panel.toggle_english()
	return true


func _on_submitted(text: String) -> void:
	runner.hint_visible = not panel.current_hint().is_empty() or panel.english_shown()
	_show(runner.submit(text))


func _show(v: Dictionary) -> void:
	var kind := str(v.get("kind", ""))
	if kind in ["encounter", "stage", "view"]:
		warnings.append("%s node not supported on painted sections: %s" % [kind, v.get("node", "")])
		push_warning(warnings[-1])
		end()
		return
	v = _fold_line_into_prompt(v)
	var key := str(v.get("text_key", ""))
	panel.voice_available = voices != null and voices.has_voice(key)
	if not panel.show_view(v):
		end()
		return
	if panel.voice_available and key != _voiced_key:
		_voiced_key = key
		play_voice(key, false)


## A line that leads straight into a reply prompt repeating it (the greeting "¡Buenas! ¿Qué le
## sirvo?" then the prompt "¿Qué le sirvo?") is shown as that prompt with the line's words: one
## view, voiced once, and the reply (mic or keyboard) is up at once instead of after a tap.
func _fold_line_into_prompt(v: Dictionary) -> Dictionary:
	if v.get("kind") != "line":
		return v
	var nxt := runner.peek_next()
	if not str(nxt.get("type", "")) in ["input", "choice"]:
		return v
	if nxt.has("prompt"):
		var said := SpanishText.normalize(str(v.get("text", "")))
		var asked := SpanishText.normalize(registry.text(str(nxt["prompt"])))
		if asked == "" or not (" " + said + " ").contains(" " + asked + " "):
			return v
	var line := v
	var p := runner.advance()
	if not str(p.get("kind", "")) in ["input", "choice"]:
		return p
	for k in ["text", "text_en", "text_key"]:
		p[k] = line.get(k, "")
	return p


## Plays the voice for `key`. Slow plays the recorded slow take; a line without one falls back
## to the normal take at SLOW speed with the pitch kept (sounds processed, so only a fallback).
## Returns false when unvoiced.
func play_voice(key: String, slow: bool) -> bool:
	var st: AudioStream = voices.stream_for(key, ContentRegistry.LOCALE, true) if voices != null and slow else null
	var stretch := false
	if st == null:
		st = voices.stream_for(key) if voices != null else null
		stretch = slow
	if st == null:
		return false
	voice_player.stream = st
	slow = stretch
	voice_player.pitch_scale = SLOW if slow else 1.0
	var bi := AudioServer.get_bus_index(voice_player.bus)
	if bi >= 0 and AudioServer.get_bus_effect_count(bi) > 0:
		var shift := AudioServer.get_bus_effect(bi, 0) as AudioEffectPitchShift
		if shift != null:
			shift.pitch_scale = 1.0 / SLOW if slow else 1.0
			AudioServer.set_bus_effect_enabled(bi, 0, slow)
	voice_player.play()
	return true


## The Oír / Lento buttons and F3 / F4.
func replay(slow: bool = false) -> bool:
	return play_voice(str(runner.view.get("text_key", "")), slow)


## The Hablar / Listo button and F5: start recording, or stop and send.
func toggle_talk() -> void:
	if not runner.is_active() or runner.view.get("kind") != "input":
		return
	if speech.listening:
		speech.stop()
		return
	if not speech.has_key():
		panel.set_key_entry(true)
		panel.input.grab_focus()
		return
	voice_player.stop()
	speech.start()


## The hold-to-talk mic (touch) and F5 held: starts recording. Without a key, asks for one.
func talk_down() -> void:
	if not runner.is_active() or not runner.view.get("kind") in ["input", "choice"] or speech.listening:
		return
	if not speech.has_key():
		panel.set_typing(true)
		panel.set_key_entry(true)
		return
	voice_player.stop()
	speech.start()


## Mic or F5 let go: stops after TAIL and sends.
func talk_up() -> void:
	if not speech.listening:
		return
	get_tree().create_timer(TAIL).timeout.connect(func():
		if speech.listening:
			speech.stop())


## A heard reply: shown, then matched like typing. Unsure recognition asks again, no penalty.
func _on_heard(text: String, confidence: float) -> void:
	if not runner.is_active() or not runner.view.get("kind") in ["input", "choice"]:
		return
	if text.strip_edges() == "":
		panel.set_note(TesterLanguage.ui("No te oí bien. Inténtalo otra vez."))
		return
	if runner.view.get("kind") == "choice":
		var i := pick_option(text, runner.view.get("options", []))
		if i < 0:
			# A list that leads back to a reply prompt ("¿Mande?" > "Intentar otra vez"): words
			# that name no option are taken as that reply, as if "try again" had been picked.
			for o in runner.view.get("options", []):
				if str(runner.peek_option(int(o["index"])).get("type", "")) == "input":
					_show(runner.choose(int(o["index"])))
					_on_heard(text, confidence)
					return
			panel.set_note(TesterLanguage.ui("Te oí: ") + text + TesterLanguage.ui(". Di una de las respuestas."))
			return
		_show(runner.choose(i))
		if panel.is_open():
			panel.set_note(TesterLanguage.ui("Te oí: ") + text)
		return
	runner.hint_visible = not panel.current_hint().is_empty() or panel.english_shown()
	var v := runner.submit(text, SpeechInput.is_unsure(text, confidence))
	_show(v)
	if panel.is_open():
		panel.set_note(TesterLanguage.ui("Te oí: ") + text)


## The reply list option the spoken words name: its `index`, or -1 when none is close enough.
## Words are compared without case, accents or punctuation; the heard words may also contain the
## whole option ("sí, muy bonito, gracias"). Two options about as close is -1 (say it again).
static func pick_option(heard: String, options: Array) -> int:
	var h := SpanishText.normalize(heard)
	if h == "":
		return -1
	var best := -1
	var best_score := 0.0
	var second := 0.0
	for o in options:
		var t := SpanishText.normalize(str(o.get("text", "")))
		if t == "":
			continue
		var score := 1.0 - float(IntentMatcher._distance(h, t, maxi(h.length(), t.length()))) / maxi(h.length(), t.length())
		if (" " + h + " ").contains(" " + t + " "):
			score = maxf(score, 0.95)
		if score > best_score:
			second = best_score
			best_score = score
			best = int(o.get("index", -1))
		elif score > second:
			second = score
	if best_score < 0.6 or best_score - second < 0.1:
		return -1
	return best


func _on_speech_failed(reason: String) -> void:
	match reason:
		"no_key":
			panel.set_key_entry(true)
		"bad_key":
			panel.set_note(TesterLanguage.ui("La clave de Deepgram no funciona."))
			panel.set_key_entry(true)
		"permission":
			panel.set_note(TesterLanguage.ui("Permite el micrófono y vuelve a mantener el botón."))
		"too_short":
			panel.set_note(TesterLanguage.ui("No te oí bien. Inténtalo otra vez."))
		_:
			panel.set_note(TesterLanguage.ui("Sin conexión con el servicio de voz."))


func _on_key_submitted(text: String) -> void:
	panel.set_note(TesterLanguage.ui("Clave guardada. Mantén el micro para hablar.") if speech.set_key(text) else TesterLanguage.ui("Esa clave no parece válida."))


## "Voice" bus (under Master) with a disabled pitch shift for slow replay.
static func _voice_bus() -> String:
	var i := AudioServer.get_bus_index("Voice")
	if i < 0:
		AudioServer.add_bus()
		i = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, "Voice")
		AudioServer.set_bus_send(i, "Master")
	if AudioServer.get_bus_effect_count(i) == 0:
		AudioServer.add_bus_effect(i, AudioEffectPitchShift.new())
		AudioServer.set_bus_effect_enabled(i, 0, false)
	return "Voice"
