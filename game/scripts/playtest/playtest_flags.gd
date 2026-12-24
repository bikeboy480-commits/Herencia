## Playtest flags (test builds only, docs/playtest-flags.md): a note, a screenshot and where the
## player was, filed as a GitHub issue on the engine repo so Claude can pick it up.
##
## Every flag is first saved on the device (user://flags/<id>/flag.json + shot.png), then the
## queue is sent oldest first: the screenshot goes to the `playtest-flags` branch
## (flags/<id>.png, made from main the first time), then the issue (label playtest-flag) links
## it. A flag leaves the device only once its issue exists, so flags made without signal, or
## before the phone was set up, wait and go later (on start, after each new flag, and every
## RETRY_S while any are waiting).
##
## Setting up a phone: paste a setup code (make_code) once. It carries the flags token
## (fine-grained, this repo only, Contents + Issues read/write) and the voice key. A bare
## token works too. Kept in user://playtest.cfg and user://voice.cfg, never in content, git, the
## build or a flag.
class_name PlaytestFlags
extends Node

## Queue size or state changed (for the button's badge and the sheet's status line).
signal changed
## One flag filed: its issue number.
signal filed(number: int)

const KEY_PATH := "user://playtest.cfg"
const QUEUE_DIR := "user://flags"
const OWNER := "bikeboy480-commits"
const REPO := "herencia"
const BRANCH := "playtest-flags"
const LABEL := "playtest-flag"
const API := "https://api.github.com"
const RETRY_S := 60.0
const TITLE_CHARS := 70
## Marks a setup code, so it is found inside a whole pasted text message.
const CODE_MARK := "HERENCIA1:"
const NAME_CHARS := 20

## idle | sending | offline | bad_token | no_token | error
var state := "idle"
var last_error := ""
var key_path := KEY_PATH
var queue_dir := QUEUE_DIR
var token := ""
## Who is playing on this phone, sent with each flag.
var tester := ""
## GitHub API root (a local stand-in in tests).
var api := API
## False in tests: nothing goes over the network.
var online := true
var _http: HTTPRequest
var _branch_ready := false
## The request in flight: {step, id}.
var _step: Dictionary = {}
var _retry: Timer


func _ready() -> void:
	token = load_token(key_path)
	tester = load_tester(key_path)
	_http = HTTPRequest.new()
	_http.timeout = 30.0
	add_child(_http)
	_http.request_completed.connect(_on_response)
	_retry = Timer.new()
	_retry.wait_time = RETRY_S
	_retry.timeout.connect(send_queue)
	add_child(_retry)
	if not has_token():
		state = "no_token"
	send_queue()


## True in builds that carry the flag button: the village test build, and the editor.
static func enabled() -> bool:
	return OS.has_feature("village") or OS.has_feature("editor")


## The build's version: the village build's own (config/version.village; the export does not
## swap it in for config/version at run time), else config/version.
static func build_version() -> String:
	var key := "application/config/version.village"
	if OS.has_feature("village") and ProjectSettings.has_setting(key):
		return str(ProjectSettings.get_setting(key))
	return str(ProjectSettings.get_setting("application/config/version", "dev"))


func has_token() -> bool:
	return token.strip_edges() != ""


static func load_token(path: String = KEY_PATH) -> String:
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK:
		return ""
	return str(cfg.get_value("github", "token", ""))


static func load_tester(path: String = KEY_PATH) -> String:
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK:
		return ""
	return str(cfg.get_value("tester", "name", ""))


func set_tester(text: String) -> void:
	tester = text.strip_edges().left(NAME_CHARS)
	_keep("tester", "name", tester)
	changed.emit()


func _keep(section: String, key: String, value: String) -> void:
	var cfg := ConfigFile.new()
	cfg.load(key_path)
	cfg.set_value(section, key, value)
	cfg.save(key_path)


## Keeps a pasted token (spaces and a leading "token " / "Bearer " dropped). Returns true if kept.
func set_token(text: String) -> bool:
	var t := text.strip_edges()
	for p in ["bearer ", "token "]:
		if t.to_lower().begins_with(p):
			t = t.substr(p.length()).strip_edges()
	if not (t.begins_with("github_pat_") or t.begins_with("ghp_")) or t.length() < 30 or " " in t or "\n" in t:
		return false
	token = t
	_keep("github", "token", t)
	state = "idle"
	changed.emit()
	send_queue()
	return true


## The code that sets up another phone: the flags token and the voice key ("" for none).
static func make_code(flags_token: String, voice_key: String) -> String:
	var json := JSON.stringify({"f": flags_token, "v": voice_key})
	return CODE_MARK + Marshalls.utf8_to_base64(json).replace("+", "-").replace("/", "_").replace("=", "")


## {flags, voice} from a pasted text holding a setup code, or {} when there is none.
static func read_code(text: String) -> Dictionary:
	var re := RegEx.create_from_string(CODE_MARK + "([A-Za-z0-9_-]+)")
	var m := re.search(text)
	if m == null:
		return {}
	var b64 := m.get_string(1).replace("-", "+").replace("_", "/")
	if b64.length() % 4 == 1:
		return {}
	while b64.length() % 4 != 0:
		b64 += "="
	var json := JSON.new()
	if json.parse(Marshalls.base64_to_raw(b64).get_string_from_ascii()) != OK or not json.data is Dictionary:
		return {}
	var d: Dictionary = json.data
	if str(d.get("f", "")) == "":
		return {}
	return {"flags": str(d["f"]), "voice": str(d.get("v", ""))}


## Saves a flag on the device and starts sending. `context` is from the scene (section, screen,
## position, hour...). Returns the flag id.
func add(note: String, shot: Image, context: Dictionary) -> String:
	var now := Time.get_datetime_dict_from_system(true)
	var id := "%04d%02d%02d-%02d%02d%02d-%03d" % [now.year, now.month, now.day, now.hour,
		now.minute, now.second, int(fmod(Time.get_unix_time_from_system(), 1.0) * 1000.0)]
	DirAccess.make_dir_recursive_absolute(queue_dir.path_join(id))
	var ctx := context.duplicate()
	ctx["flag"] = id
	if tester != "":
		ctx["tester"] = tester
	ctx["utc"] = Time.get_datetime_string_from_system(true) + "Z"
	var data := {"id": id, "note": note.strip_edges(), "context": ctx, "has_image": shot != null, "image_done": shot == null}
	if shot != null:
		shot.save_png(queue_dir.path_join(id).path_join("shot.png"))
	_write(id, data)
	changed.emit()
	send_queue()
	return id


## Flag ids waiting on the device, oldest first.
func pending() -> PackedStringArray:
	var out := PackedStringArray()
	var d := DirAccess.open(queue_dir)
	if d == null:
		return out
	for n in d.get_directories():
		if FileAccess.file_exists(queue_dir.path_join(n).path_join("flag.json")):
			out.append(n)
	out.sort()
	return out


func read(id: String) -> Dictionary:
	var txt := FileAccess.get_file_as_string(queue_dir.path_join(id).path_join("flag.json"))
	var d = JSON.parse_string(txt)
	return d if d is Dictionary else {}


func _write(id: String, data: Dictionary) -> void:
	var f := FileAccess.open(queue_dir.path_join(id).path_join("flag.json"), FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(data, "  "))


func remove(id: String) -> void:
	var dir := queue_dir.path_join(id)
	for n in ["shot.png", "flag.json"]:
		DirAccess.remove_absolute(dir.path_join(n))
	DirAccess.remove_absolute(dir)


## One line for the sheet: how many flags wait and why.
func status_text() -> String:
	var n := pending().size()
	match state:
		"no_token":
			return "Not set up yet. %d saved on this phone." % n if n > 0 else "Not set up yet: see Menu, Tester setup."
		"bad_token":
			return "The setup code stopped working. %d saved." % n
		"offline":
			return "No signal. %d waiting, will send later." % n
		"sending":
			return "Sending %d..." % n
		"error":
			return "GitHub said %s. %d waiting, will retry." % [last_error, n]
	return "%d waiting." % n if n > 0 else "All flags sent."


## Sends the oldest waiting flag (and then the next). Safe to call any time.
func send_queue() -> void:
	if not online or not is_inside_tree() or not _step.is_empty():
		return
	if not has_token():
		state = "no_token"
		changed.emit()
		return
	var ids := pending()
	if ids.is_empty():
		state = "idle"
		_retry.stop()
		changed.emit()
		return
	state = "sending"
	changed.emit()
	var id := ids[0]
	if not _branch_ready:
		_fetch("branch", id, "/repos/%s/%s/git/ref/heads/%s" % [OWNER, REPO, BRANCH])
		return
	var data := read(id)
	if data.is_empty():
		remove(id)
		send_queue.call_deferred()
		return
	if not data.get("image_done", false):
		var png := FileAccess.get_file_as_bytes(queue_dir.path_join(id).path_join("shot.png"))
		if png.is_empty():
			data["image_done"] = true
			_write(id, data)
		else:
			_send("image", id, HTTPClient.METHOD_PUT, "/repos/%s/%s/contents/%s" % [OWNER, REPO, image_path(id)],
				{"message": "Playtest flag %s screenshot" % id, "branch": BRANCH,
				"content": Marshalls.raw_to_base64(png)})
			return
	_send("issue", id, HTTPClient.METHOD_POST, "/repos/%s/%s/issues" % [OWNER, REPO], issue_for(data))


static func image_path(id: String) -> String:
	return "flags/%s.png" % id


## The issue for a saved flag: {title, body, labels}. IDs and numbers only besides the note.
static func issue_for(data: Dictionary) -> Dictionary:
	var note := str(data.get("note", ""))
	var ctx: Dictionary = data.get("context", {})
	var id := str(data.get("id", ""))
	var first := note.split("\n")[0].strip_edges()
	if first.length() > TITLE_CHARS:
		first = first.substr(0, TITLE_CHARS - 3).strip_edges() + "..."
	var title := "Flag: " + (first if first != "" else "%s (no note)" % ctx.get("section", "?"))
	var lines := PackedStringArray()
	lines.append(note if note != "" else "_(no note)_")
	lines.append("")
	if data.get("has_image", true) and data.get("image_done", false):
		var url := "https://github.com/%s/%s/blob/%s/%s" % [OWNER, REPO, BRANCH, image_path(id)]
		lines.append("![screenshot](%s?raw=true)" % url)
		lines.append("")
	lines.append("| | |")
	lines.append("|---|---|")
	for k in ctx.keys():
		lines.append("| %s | `%s` |" % [k, str(ctx[k]).replace("|", "/")])
	lines.append("")
	lines.append("_Filed from the in-game flag button._")
	return {"title": title, "body": "\n".join(lines), "labels": [LABEL]}


func _headers() -> PackedStringArray:
	return PackedStringArray(["Authorization: Bearer " + token, "Accept: application/vnd.github+json",
		"X-GitHub-Api-Version: 2022-11-28", "User-Agent: Herencia-Playtest", "Content-Type: application/json"])


func _fetch(step: String, id: String, path: String) -> void:
	_send(step, id, HTTPClient.METHOD_GET, path, {})


func _send(step: String, id: String, method: int, path: String, body: Dictionary) -> void:
	_step = {"step": step, "id": id}
	var payload := "" if body.is_empty() else JSON.stringify(body)
	if _http.request(api + path, _headers(), method, payload) != OK:
		_step = {}
		_fail("offline", "")


func _fail(s: String, err: String) -> void:
	state = s
	last_error = err
	if s != "bad_token" and _retry.is_stopped():
		_retry.start()
	changed.emit()


func _on_response(result: int, code: int, _headers_in: PackedStringArray, body: PackedByteArray) -> void:
	var step: Dictionary = _step
	_step = {}
	if result != HTTPRequest.RESULT_SUCCESS:
		_fail("offline", "")
		return
	# A 403 or 429 about limits only means "later": phones at a playtest share one token.
	var limited := code == 429 or (code == 403 and "limit" in body.get_string_from_utf8().to_lower())
	if not limited and code in [401, 403]:
		_fail("bad_token", str(code))
		return
	var id := str(step.get("id", ""))
	var json = JSON.parse_string(body.get_string_from_utf8())
	match str(step.get("step", "")):
		"branch":
			if code == 200:
				_branch_ready = true
			elif code == 404:
				_fetch("main", id, "/repos/%s/%s/git/ref/heads/main" % [OWNER, REPO])
				return
			else:
				_fail("error", str(code))
				return
		"main":
			if code != 200 or not json is Dictionary:
				_fail("error", "%d (no access to the repo?)" % code)
				return
			_send("make_branch", id, HTTPClient.METHOD_POST, "/repos/%s/%s/git/refs" % [OWNER, REPO],
				{"ref": "refs/heads/" + BRANCH, "sha": str(json.get("object", {}).get("sha", ""))})
			return
		"make_branch":
			if code != 201 and code != 422:
				_fail("error", str(code))
				return
			_branch_ready = true
		"image":
			# 422: already there from an earlier try that lost its answer.
			if code != 200 and code != 201 and code != 422:
				_fail("error", str(code))
				return
			var data := read(id)
			data["image_done"] = true
			_write(id, data)
		"issue":
			if code != 201:
				_fail("error", str(code))
				return
			remove(id)
			filed.emit(int(json.get("number", 0)) if json is Dictionary else 0)
	send_queue()
