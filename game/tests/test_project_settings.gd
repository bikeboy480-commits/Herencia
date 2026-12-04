extends RefCounted
## Guards the display contract in project.godot.


func _check(key: String, want) -> String:
	var got = ProjectSettings.get_setting(key)
	return "" if got == want else "%s = %s, want %s; " % [key, got, want]


func test_display_contract() -> String:
	return (_check("display/window/size/viewport_width", 640)
		+ _check("display/window/size/viewport_height", 360)
		+ _check("display/window/stretch/mode", "viewport")
		+ _check("display/window/stretch/scale_mode", "integer")
		+ _check("rendering/textures/canvas_textures/default_texture_filter", 0)
		+ _check("rendering/2d/snap/snap_2d_transforms_to_pixel", true)
		+ _check("rendering/2d/snap/snap_2d_vertices_to_pixel", true))


func test_texture_import_defaults() -> String:
	var d: Dictionary = ProjectSettings.get_setting("importer_defaults/texture", {})
	var want := {
		"compress/mode": 0,
		"detect_3d/compress_to": 0,
		"mipmaps/generate": false,
		"process/premult_alpha": false,
		"process/size_limit": 0,
	}
	var msg := ""
	for k in want:
		if d.get(k) != want[k]:
			msg += "%s = %s, want %s; " % [k, d.get(k), want[k]]
	return msg


func test_clear_color_is_palette_ink() -> String:
	# #191D27, proposed by the Art Studio. Shows past the map edge and around small rooms.
	var c: Color = ProjectSettings.get_setting("rendering/environment/defaults/default_clear_color")
	return "" if c.to_html(false) == "191d27" else "clear color %s, want 191d27" % c.to_html(false)
