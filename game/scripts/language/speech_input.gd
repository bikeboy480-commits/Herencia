## Spoken replies (speaking practice): hold the talk button, speak, let go. The recording goes to
## Deepgram speech-to-text (Nova-3, Spanish) and the words heard go to the same intent matcher
## as typing. Low confidence routes to the dialogue's `on_unclear` ("¿Mande?"), never a penalty
## (content-authoring-spec: never penalize speech-recognition uncertainty). Nothing is saved:
## the recording lives in memory until the request is sent.
##
## The Deepgram key is entered once in the game (the talk button asks for it when missing) and
## kept in user://voice.cfg on the device. It is never in content, git or the build.
class_name SpeechInput
extends Node

signal listening_changed(on: bool)
## Words heard and Deepgram's confidence (0..1). Empty text means nothing was understood.
signal heard(text: String, confidence: float)
## Mic or network problem, for the panel footer. IDs/words only, no audio.
signal failed(reason: String)

const KEY_PATH := "user://voice.cfg"
const URL := "https://api.deepgram.com/v1/listen?model=nova-3&language=%s&smart_format=false&punctuate=false"
## Below this Deepgram confidence a reply is treated as unclear (asks again, no penalty).
const UNSURE_BELOW := 0.55
const MIN_SECONDS := 0.3
const MAX_SECONDS := 12.0
const BUS := "Mic"

var key_path := KEY_PATH
## Deepgram language: "es" for replies; the playtest flag note uses "multi" (English and Spanish).
var language := "es"
var api_key := ""
var listening := false
var busy := false
var _record: AudioEffectRecord
var _mic: AudioStreamPlayer
var _http: HTTPRequest
var _started_ms := 0
## Android: Android's own recorder on the built-in mic (keeps Bluetooth earbuds out of call mode).
var _android: AndroidMic = AndroidMic.new() if AndroidMic.available() else null
var _android_on := false


func _ready() -> void:
	api_key = load_key(key_path)
	_http = HTTPRequest.new()
	_http.timeout = 20.0
	add_child(_http)
	_http.request_completed.connect(_on_response)


func has_key() -> bool:
	return api_key.strip_edges() != ""


static func load_key(path: String = KEY_PATH) -> String:
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK:
		return ""
	return str(cfg.get_value("deepgram", "key", ""))


## Saves a pasted key (whitespace and a leading "Token " are dropped). Returns true if kept.
func set_key(text: String) -> bool:
	var k := text.strip_edges()
	if k.to_lower().begins_with("token "):
		k = k.substr(6).strip_edges()
	if k.length() < 20 or " " in k:
		return false
	api_key = k
	var cfg := ConfigFile.new()
	cfg.load(key_path)
	cfg.set_value("deepgram", "key", k)
	cfg.save(key_path)
	return true


## Mic bus: muted (you never hear yourself), with a recorder on it.
static func ensure_mic_bus() -> AudioEffectRecord:
	var i := AudioServer.get_bus_index(BUS)
	if i < 0:
		AudioServer.add_bus()
		i = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, BUS)
		AudioServer.set_bus_send(i, "Master")
	AudioServer.set_bus_mute(i, true)
	for e in AudioServer.get_bus_effect_count(i):
		var fx := AudioServer.get_bus_effect(i, e)
		if fx is AudioEffectRecord:
			return fx
	var rec := AudioEffectRecord.new()
	rec.format = AudioStreamWAV.FORMAT_16_BITS
	AudioServer.add_bus_effect(i, rec)
	return rec


func start() -> bool:
	if listening or busy:
		return false
	if not has_key():
		failed.emit("no_key")
		return false
	if OS.has_feature("android") and not "android.permission.RECORD_AUDIO" in OS.get_granted_permissions():
		OS.request_permissions()
		failed.emit("permission")
		return false
	_android_on = _android != null and _android.start()
	if not _android_on:
		_start_godot_mic()
	_started_ms = Time.get_ticks_msec()
	listening = true
	listening_changed.emit(true)
	return true


func _start_godot_mic() -> void:
	_record = ensure_mic_bus()
	if _mic == null:
		_mic = AudioStreamPlayer.new()
		_mic.stream = AudioStreamMicrophone.new()
		_mic.bus = BUS
		add_child(_mic)
	_mic.play()
	_record.set_recording_active(true)


## Stops recording and sends it. Returns false when there was nothing to send.
func stop() -> bool:
	if not listening:
		return false
	listening = false
	listening_changed.emit(false)
	var secs := (Time.get_ticks_msec() - _started_ms) / 1000.0
	if _android_on:
		_android_on = false
		var m4a: PackedByteArray = _android.stop()
		if m4a.is_empty() or secs < MIN_SECONDS:
			failed.emit("too_short")
			return false
		return send_audio(m4a, "audio/mp4")
	_record.set_recording_active(false)
	_mic.stop()
	var wav: AudioStreamWAV = _record.get_recording()
	if wav == null or secs < MIN_SECONDS:
		failed.emit("too_short")
		return false
	return send_wav(wav_bytes(wav))


func cancel() -> void:
	if listening:
		listening = false
		if _android_on:
			_android_on = false
			_android.cancel()
		else:
			_record.set_recording_active(false)
			_mic.stop()
		listening_changed.emit(false)
	if busy:
		_http.cancel_request()
		busy = false


## RIFF/WAV bytes of a recording (16-bit PCM), capped at MAX_SECONDS.
static func wav_bytes(wav: AudioStreamWAV) -> PackedByteArray:
	var data := wav.data
	var ch := 2 if wav.stereo else 1
	var rate := wav.mix_rate
	var cap := int(MAX_SECONDS * rate) * ch * 2
	if data.size() > cap:
		data = data.slice(0, cap)
	var out := PackedByteArray()
	out.append_array("RIFF".to_ascii_buffer())
	out.append_array(_u32(36 + data.size()))
	out.append_array("WAVEfmt ".to_ascii_buffer())
	out.append_array(_u32(16))
	out.append_array(_u16(1))
	out.append_array(_u16(ch))
	out.append_array(_u32(rate))
	out.append_array(_u32(rate * ch * 2))
	out.append_array(_u16(ch * 2))
	out.append_array(_u16(16))
	out.append_array("data".to_ascii_buffer())
	out.append_array(_u32(data.size()))
	out.append_array(data)
	return out


static func _u32(v: int) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(4)
	b.encode_u32(0, v)
	return b


static func _u16(v: int) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(2)
	b.encode_u16(0, v)
	return b


func send_wav(bytes: PackedByteArray) -> bool:
	return send_audio(bytes, "audio/wav")


func send_audio(bytes: PackedByteArray, mime: String) -> bool:
	var headers := PackedStringArray(["Authorization: Token " + api_key, "Content-Type: " + mime])
	if _http.request_raw(URL % language, headers, HTTPClient.METHOD_POST, bytes) != OK:
		failed.emit("network")
		return false
	busy = true
	return true


func _on_response(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	busy = false
	if result != HTTPRequest.RESULT_SUCCESS:
		failed.emit("network")
		return
	if code == 401 or code == 403:
		failed.emit("bad_key")
		return
	if code != 200:
		failed.emit("service_%d" % code)
		return
	var r := parse_response(body.get_string_from_utf8())
	heard.emit(r["text"], r["confidence"])


## {text, confidence} from a Deepgram /v1/listen JSON body. Missing parts give "" and 0.
static func parse_response(json: String) -> Dictionary:
	var d = JSON.parse_string(json)
	var out := {"text": "", "confidence": 0.0}
	if not d is Dictionary:
		return out
	var chans = d.get("results", {}).get("channels", [])
	if not chans is Array or chans.is_empty():
		return out
	var alts = chans[0].get("alternatives", [])
	if not alts is Array or alts.is_empty():
		return out
	out["text"] = str(alts[0].get("transcript", "")).strip_edges()
	out["confidence"] = float(alts[0].get("confidence", 0.0))
	return out


## True when a heard reply should go to `on_unclear` instead of the matcher's verdict.
static func is_unsure(text: String, confidence: float) -> bool:
	return text.strip_edges() == "" or confidence < UNSURE_BELOW
