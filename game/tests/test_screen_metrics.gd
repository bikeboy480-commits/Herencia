extends RefCounted
## ScreenMetrics: integer scale, wide view, bars, safe area and keyboard mapping on phone sizes.


func test_phone_scales() -> String:
	# [scale, view, game rect]: the view widens to fill the screen at the integer scale.
	var cases := {
		Vector2i(2424, 1080): [3, Vector2i(808, 360), Rect2i(0, 0, 2424, 1080)],
		Vector2i(2400, 1080): [3, Vector2i(800, 360), Rect2i(0, 0, 2400, 1080)],
		Vector2i(1600, 720): [2, Vector2i(800, 360), Rect2i(0, 0, 1600, 720)],
		Vector2i(3200, 1440): [4, Vector2i(800, 360), Rect2i(0, 0, 3200, 1440)],
		Vector2i(2340, 1080): [3, Vector2i(780, 360), Rect2i(0, 0, 2340, 1080)],
		Vector2i(1920, 1080): [3, Vector2i(640, 360), Rect2i(0, 0, 1920, 1080)],
		Vector2i(1280, 720): [2, Vector2i(640, 360), Rect2i(0, 0, 1280, 720)],
		# Pixel 9 Pro: 1280 tall is not a whole multiple, so thin bars stay top and bottom.
		Vector2i(2856, 1280): [3, Vector2i(864, 360), Rect2i(132, 100, 2592, 1080)],
		# Wider than 2.4:1 keeps side bars at the cap.
		Vector2i(3000, 1080): [3, Vector2i(864, 360), Rect2i(204, 0, 2592, 1080)],
		# 4:3 tablet: no widening, bars top and bottom.
		Vector2i(2048, 1536): [3, Vector2i(682, 360), Rect2i(1, 228, 2046, 1080)],
	}
	var msg := ""
	for screen in cases:
		var s := ScreenMetrics.integer_scale(screen)
		var v := ScreenMetrics.view_for(screen)
		var g := ScreenMetrics.game_rect(screen)
		if s != cases[screen][0] or v != cases[screen][1] or g != cases[screen][2]:
			msg += "%s -> %dx %s %s; " % [screen, s, v, g]
	return msg


func test_safe_area_maps_to_view() -> String:
	# A 20:9 phone with a 102 px cutout on the left: the view now reaches the screen edge, so the
	# cutout eats 34 viewport pixels on the left of the 800 px view.
	var wide := ScreenMetrics.to_view(Vector2i(2400, 1080), Rect2i(102, 0, 2298, 1080))
	# A 16:9 phone with the same cutout eats 34 viewport pixels of 640.
	var cut := ScreenMetrics.to_view(Vector2i(1920, 1080), Rect2i(102, 0, 1818, 1080))
	var msg := ""
	if wide != Rect2i(34, 0, 766, 360):
		msg += "20:9 safe %s; " % wide
	if cut.position.x != 34 or cut.end.x != 640:
		msg += "16:9 safe %s; " % cut
	return msg


func test_ui_box_centred() -> String:
	var msg := ""
	if ScreenMetrics.ui_left(808) != 84 or ScreenMetrics.ui_left(640) != 0:
		msg += "ui_left %d %d; " % [ScreenMetrics.ui_left(808), ScreenMetrics.ui_left(640)]
	var c := Control.new()
	c.position.x = 84
	var e := InputEventScreenTouch.new()
	e.position = Vector2(100, 50)
	var l := ScreenMetrics.local_event(c, e)
	if l.position != Vector2(16, 50) or e.position != Vector2(100, 50):
		msg += "local event %s (original %s); " % [l.position, e.position]
	c.free()
	return msg


func test_keyboard_top() -> String:
	var msg := ""
	if ScreenMetrics.keyboard_top_for(Vector2i(2400, 1080), 0) != 360.0:
		msg += "hidden keyboard; "
	var top := ScreenMetrics.keyboard_top_for(Vector2i(2400, 1080), 540)
	if not is_equal_approx(top, 180.0):
		msg += "keyboard top %.1f, want 180; " % top
	return msg


func test_screen_fit_autoload() -> String:
	if str(ProjectSettings.get_setting("autoload/ScreenFit", "")) != "*res://scripts/ui/screen_fit.gd":
		return "ScreenFit autoload missing"
	return ""
