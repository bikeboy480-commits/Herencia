## Android "game mode" for sound: while the game is in front it owns the audio, so other apps
## stay quiet. Two parts, both through JavaClassWrapper + AndroidRuntime (Godot 4.4+):
## - audio focus (AUDIOFOCUS_GAIN): music apps such as Spotify pause and are not resumed by the
##   system while the game holds it;
## - an active MediaSession in the "playing" state: Android sends media buttons (play / pause from
##   earbuds, including the stray "play" some earbuds send when the mic opens or closes) to the
##   game, which ignores them, instead of to the last music app.
## Released when the game goes to the background, claimed again when it comes back. No-op off
## Android. Autoload.
extends Node

const STREAM_MUSIC := 3
const AUDIOFOCUS_GAIN := 1
const STATE_PLAYING := 3

var _am = null
var _listener = null
var _session = null
## What worked, for the debug readout and phone checks: "focus", "session".
var claimed := PackedStringArray()
var last_error := ""


func _ready() -> void:
	claim()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED:
		release()
	elif what == NOTIFICATION_APPLICATION_RESUMED:
		claim()


func claim() -> void:
	if not OS.has_feature("android") or not Engine.has_singleton("AndroidRuntime"):
		return
	claimed = PackedStringArray()
	var ctx = Engine.get_singleton("AndroidRuntime").getApplicationContext()
	if ctx == null:
		return
	_am = ctx.getSystemService("audio")
	if _am != null:
		_listener = JavaClassWrapper.create_sam_callback(
			"android.media.AudioManager$OnAudioFocusChangeListener", func(_change: int) -> void: pass)
		_am.requestAudioFocus(_listener, STREAM_MUSIC, AUDIOFOCUS_GAIN)
		if _ok("focus"):
			claimed.append("focus")
	if _session == null:
		var MS = JavaClassWrapper.wrap("android.media.session.MediaSession")
		_session = MS.MediaSession(ctx, "Herencia")
		if not _ok("session"):
			_session = null
	if _session != null:
		var PSB = JavaClassWrapper.wrap("android.media.session.PlaybackState$Builder")
		var b = PSB.call("PlaybackState$Builder")
		if _ok("state builder") and b != null:
			b.setState(STATE_PLAYING, 0, 1.0)
			b.setActions(0)
			_session.setPlaybackState(b.build())
			_ok("state")
		_session.setActive(true)
		if _ok("activate"):
			claimed.append("session")
	print("AndroidAudioClaim: ", ",".join(claimed), " ", last_error)


func release() -> void:
	if _am != null and _listener != null:
		_am.abandonAudioFocus(_listener)
		_ok("abandon")
	if _session != null:
		_session.setActive(false)
		_ok("deactivate")


func _ok(step: String) -> bool:
	var e = JavaClassWrapper.get_exception()
	if e == null:
		return true
	last_error = "%s: %s" % [step, str(e)]
	push_warning("AndroidAudioClaim " + last_error)
	return false
