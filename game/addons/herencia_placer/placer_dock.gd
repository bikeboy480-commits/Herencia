@tool
extends VBoxContainer
## The Placer panel (docs/tools/placer.md): pick a section, Open it as an editable scene, drag
## things in the 2D view, then Save positions. Saving writes the positions into the section's
## source data, rebuilds the section and runs the validator through tools/placer/placer.py; if
## the checks find a new problem nothing is kept and the panel says why.

const WORK := "res://placer_work"

var _sections: OptionButton
var _open: Button
var _save: Button
var _log: RichTextLabel
var _library: OptionButton
var _add: Button
var _shelf: Array = []
var _work_dir := ""
var _python := ""
var _busy := false


func _ready() -> void:
	custom_minimum_size = Vector2(220, 0)
	var title := Label.new()
	title.text = "Place things on a painted section"
	add_child(title)
	_sections = OptionButton.new()
	add_child(_sections)
	_open = Button.new()
	_open.text = "Open section"
	_open.pressed.connect(func(): _run(_open_section))
	add_child(_open)
	_save = Button.new()
	_save.text = "Save positions"
	_save.pressed.connect(func(): _run(_save_positions))
	add_child(_save)
	_library = OptionButton.new()
	_library.disabled = true
	add_child(_library)
	_add = Button.new()
	_add.text = "Add from library"
	_add.disabled = true
	_add.pressed.connect(_add_from_library)
	add_child(_add)
	var help := Label.new()
	help.text = "Drag things in the 2D view. Arrow keys nudge 1 px. Ctrl+D copies, Delete removes. Save puts it all in the game and runs the checks."
	help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(help)
	_log = RichTextLabel.new()
	_log.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_log.custom_minimum_size = Vector2(0, 160)
	_log.scroll_following = true
	_log.selection_enabled = true
	add_child(_log)
	_run(_load_sections)


## Paths of the repository and the placer script, from the game folder.
func repo_dir() -> String:
	return ProjectSettings.globalize_path("res://").path_join("..").simplify_path()


func _script() -> String:
	return repo_dir().path_join("tools/placer/placer.py")


func _say(text: String, color := "") -> void:
	if color == "":
		_log.append_text(text + "\n")
	else:
		_log.append_text("[color=%s]%s[/color]\n" % [color, text])


func _run(job: Callable) -> void:
	if _busy:
		return
	_busy = true
	_open.disabled = true
	_save.disabled = true
	_add.disabled = true
	await job.call()
	_busy = false
	_open.disabled = false
	_save.disabled = false
	_add.disabled = _shelf.is_empty()


## Runs Python off the editor's main thread so the editor keeps drawing. Returns [exit code, output].
func _python_run(args: PackedStringArray) -> Array:
	if _python == "":
		_python = await _find_python()
		if _python == "":
			return [-1, ""]
	var exe := _python
	var full := PackedStringArray(["-X", "utf8"]) + args
	var t := Thread.new()
	t.start(func():
		var out := []
		var code := OS.execute(exe, full, out, true)
		return [code, "".join(out)])
	while t.is_alive():
		await get_tree().process_frame
	return t.wait_to_finish()


func _find_python() -> String:
	OS.set_environment("PYTHONIOENCODING", "utf-8")
	var names := ["py", "python", "python3"] if OS.get_name() == "Windows" else ["python3", "python"]
	for n in names:
		var out := []
		if OS.execute(n, ["--version"], out, true) == 0 and "".join(out).contains("Python 3"):
			var deps := []
			if OS.execute(n, ["-c", "import PIL, numpy, jsonschema"], deps, true) != 0:
				_say("Python is there but some parts are missing. In a terminal in the Herencia folder run:\n  %s -m pip install -r requirements.txt" % n, "orange")
				return ""
			return n
	_say("Python 3 was not found. Install it from python.org (tick 'Add to PATH'), then restart Godot.", "orange")
	return ""


func _load_sections() -> void:
	var r: Array = await _python_run(PackedStringArray([_script(), "sections"]))
	if r[0] != 0:
		if r[1] != "":
			_say(r[1], "orange")
		return
	_sections.clear()
	var list = JSON.parse_string(r[1])
	if list is Array:
		for s in list:
			_sections.add_item(str(s["title"]))
			_sections.set_item_metadata(_sections.item_count - 1, str(s["name"]))
	_say("Folder: " + repo_dir())
	_say("Ready. Pick a section and press Open section.")


func _select(name: String) -> void:
	for i in _sections.item_count:
		if str(_sections.get_item_metadata(i)) == name:
			_sections.select(i)


func _section() -> String:
	if _sections.item_count == 0 or _sections.selected < 0:
		return ""
	return str(_sections.get_item_metadata(_sections.selected))


func _open_section() -> void:
	var name := _section()
	if name == "":
		return
	_say("Opening %s..." % _sections.get_item_text(_sections.selected))
	var r: Array = await _python_run(PackedStringArray([_script(), "list", name]))
	var listing = JSON.parse_string(r[1]) if r[0] == 0 else null
	if not listing is Dictionary:
		_say("Could not read the section.\n" + str(r[1]), "orange")
		return
	var dir := WORK.path_join(name)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir))
	await get_tree().process_frame
	var root := PlacerScene.build(listing, func(path: String, use: String) -> Texture2D:
		return _texture(dir, path, use))
	var packed := PackedScene.new()
	packed.pack(root)
	root.free()
	var scene_path := WORK.path_join(name + ".tscn")
	ResourceSaver.save(packed, scene_path)
	if EditorInterface.get_open_scenes().has(scene_path):
		EditorInterface.reload_scene_from_path(scene_path)
	EditorInterface.open_scene_from_path(scene_path)
	EditorInterface.set_main_screen_editor("2D")
	_work_dir = dir
	_shelf = listing.get("library", [])
	_library.clear()
	for it in _shelf:
		_library.add_item(str(it["name"]))
	_library.disabled = _shelf.is_empty()
	_add.disabled = _shelf.is_empty()
	_say("%d things to place. Drag them, then press Save positions." % listing["items"].size(), "lightgreen")


## A texture for the scene, kept as a .res in the work folder so the scene file stays small. Made
## again only when the source image changes.
func _texture(dir: String, path: String, use: String) -> Texture2D:
	if use != "light" and (path == "" or not FileAccess.file_exists(path)):
		return null
	var stamp := str(FileAccess.get_modified_time(path)) if use != "light" else "ring"
	var res := dir.path_join("%s_%s.res" % [use, (path + stamp).md5_text().substr(0, 12)])
	if ResourceLoader.exists(res):
		return load(res)
	var img: Image
	if use == "light":
		img = PlacerScene.ring()
	else:
		img = Image.load_from_file(path)
		if img == null:
			return null
		if use == "walk":
			img = PlacerScene.tint_mask(img, Color(0.2, 1.0, 0.4, 0.35))
		elif use == "shadow":
			img = PlacerScene.tint_mask(img, Color(0.0, 0.0, 0.1, 0.35))
	ResourceSaver.save(ImageTexture.create_from_image(img), res)
	return load(res)


func _save_positions() -> void:
	var root := EditorInterface.get_edited_scene_root()
	if root == null or not root.has_meta(PlacerScene.SECTION):
		_say("Open a section first, and keep its tab in front.", "orange")
		return
	var name := str(root.get_meta(PlacerScene.SECTION))
	var moves_path := ProjectSettings.globalize_path(WORK.path_join(name + "_moves.json"))
	var f := FileAccess.open(moves_path, FileAccess.WRITE)
	f.store_string(JSON.stringify({"things": PlacerScene.things(root)}))
	f.close()
	_say("Saving into %s (about 10 to 20 seconds)..." % repo_dir())
	var r: Array = await _python_run(PackedStringArray([_script(), "save", name, moves_path]))
	if r[0] == -1:
		return
	_say(str(r[1]).strip_edges(), "lightgreen" if r[0] == 0 else "orange")
	if r[0] == 0:
		EditorInterface.save_scene()
		if str(r[1]).contains("Added") or str(r[1]).contains("Removed"):
			# copies now have their own ids: open again so the next save sees them as themselves
			_select(name)
			await _open_section()


## Puts the picked library art in the middle of the 2D view, selected, ready to drag. Save adds it to
## the section with a fresh id (and the owner, purpose and anchor of the art's other uses).
func _add_from_library() -> void:
	var root := EditorInterface.get_edited_scene_root()
	if root == null or not root.has_meta(PlacerScene.SECTION) or _library.selected < 0:
		_say("Open a section first, and keep its tab in front.", "orange")
		return
	var it: Dictionary = _shelf[_library.selected]
	var s := Sprite2D.new()
	s.name = str(it["name"])
	s.centered = false
	s.texture = _texture(_work_dir, str(it["image"]), "art")
	s.offset = Vector2(it["offset"][0], it["offset"][1])
	s.set_meta(PlacerScene.KEY, "new:0")
	s.set_meta(PlacerScene.IMAGE, str(it["image"]))
	var vp := EditorInterface.get_editor_viewport_2d()
	s.position = (vp.global_canvas_transform.affine_inverse() * (vp.get_visible_rect().size / 2.0)).round()
	root.get_node("Things").add_child(s, true)
	s.owner = root
	EditorInterface.get_selection().clear()
	EditorInterface.get_selection().add_node(s)
	EditorInterface.mark_scene_as_unsaved()
	_say("Added %s in the middle of the view. Drag it into place, then Save positions." % s.name)
