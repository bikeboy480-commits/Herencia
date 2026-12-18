## Android speech recording through Android's own MediaRecorder (JavaClassWrapper +
## AndroidRuntime, Godot 4.4+), pinned to the phone's built-in microphone.
##
## Why not Godot's microphone stream: with Bluetooth earbuds in, opening the mic the usual way can
## pull the earbuds into headset ("call") mode. Game audio then sounds like a phone call, and when
## the mic closes the earbuds switch back and may send "play", which starts Spotify. Recording from
## the built-in mic leaves the earbuds on music audio the whole time.
##
## The recording is AAC in an .m4a file in user:// (deleted after reading); Deepgram takes it as is.
class_name AndroidMic
extends RefCounted

const FILE := "user://speech_input.m4a"
const AUDIO_SOURCE_VOICE_RECOGNITION := 6
const OUTPUT_FORMAT_MPEG_4 := 2
const AUDIO_ENCODER_AAC := 3
const GET_DEVICES_INPUTS := 1
const TYPE_BUILTIN_MIC := 15

var _rec = null
## What the last start() used, for the debug readout: "builtin", "default" or "".
var device := ""
var last_error := ""


static func available() -> bool:
	return OS.has_feature("android") and Engine.has_singleton("AndroidRuntime")


func start() -> bool:
	last_error = ""
	device = ""
	var rt = Engine.get_singleton("AndroidRuntime")
	if rt == null:
		last_error = "no AndroidRuntime"
		return false
	var ctx = rt.getApplicationContext()
	var MR = JavaClassWrapper.wrap("android.media.MediaRecorder")
	var sdk: int = JavaClassWrapper.wrap("android.os.Build$VERSION").SDK_INT
	_rec = MR.MediaRecorder(ctx) if sdk >= 31 else MR.MediaRecorder()
	if _failed("create") or _rec == null:
		return false
	_rec.setAudioSource(AUDIO_SOURCE_VOICE_RECOGNITION)
	_rec.setOutputFormat(OUTPUT_FORMAT_MPEG_4)
	_rec.setAudioEncoder(AUDIO_ENCODER_AAC)
	_rec.setAudioChannels(1)
	_rec.setAudioSamplingRate(16000)
	_rec.setAudioEncodingBitRate(64000)
	_rec.setOutputFile(ProjectSettings.globalize_path(FILE))
	if _failed("configure"):
		return false
	var mic = _builtin_mic(ctx)
	device = "default"
	if mic != null:
		_rec.setPreferredDevice(mic)
		if not _failed("prefer"):
			device = "builtin"
	_rec.prepare()
	if _failed("prepare"):
		return false
	_rec.start()
	return not _failed("start")


## Stops and returns the recording's bytes (empty when it failed or was too short).
func stop() -> PackedByteArray:
	if _rec == null:
		return PackedByteArray()
	_rec.stop()
	var ok := not _failed("stop")
	_rec.release()
	JavaClassWrapper.get_exception()
	_rec = null
	var bytes := FileAccess.get_file_as_bytes(FILE) if ok else PackedByteArray()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE))
	return bytes


func cancel() -> void:
	if _rec != null:
		stop()


func _builtin_mic(ctx):
	var am = ctx.getSystemService("audio")
	if am == null:
		return null
	for d in am.getDevices(GET_DEVICES_INPUTS):
		if d != null and int(d.getType()) == TYPE_BUILTIN_MIC:
			return d
	return null


func _failed(step: String) -> bool:
	var e = JavaClassWrapper.get_exception()
	if e == null:
		return false
	last_error = "%s: %s" % [step, str(e)]
	push_warning("AndroidMic " + last_error)
	if _rec != null and step != "stop":
		_rec.release()
		JavaClassWrapper.get_exception()
		_rec = null
	return true
