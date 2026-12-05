extends RefCounted
## ScreenMetrics: integer scale, letterbox, safe area and keyboard mapping on phone sizes.


func test_phone_scales() -> String:
	var cases := {
		Vector2i(2400, 1080): [3, Rect2i(240, 0, 1920, 1080)],
		Vector2i(1600, 720): [2, Rect2i(160, 0, 1280, 720)],
		Vector2i(3200, 1440): [4, Rect2i(320, 0, 2560, 1440)],
		Vector2i(2340, 1080): [3, Rect2i(210, 0, 1920, 1080)],
		Vector2i(1920, 1080): [3, Rect2i(0, 0, 1920, 1080)],
	}
	var msg := ""
	for screen in cases:
		var s := ScreenMetrics.integer_scale(screen)
		var g := ScreenMetrics.game_rect(screen)
		if s != cases[screen][0] or g != cases[screen][1]:
			msg += "%s -> %dx %s; " % [screen, s, g]
	return msg


func test_safe_area_maps_to_view() -> String:
	# A 20:9 phone with a 100 px cutout on the left: it falls inside the 240 px bar.
	var full := ScreenMetrics.to_view(Vector2i(2400, 1080), Rect2i(100, 0, 2300, 1080))
	# A 16:9 phone with the same cutout eats 34 viewport pixels.
	var cut := ScreenMetrics.to_view(Vector2i(1920, 1080), Rect2i(100, 0, 1820, 1080))
	var msg := ""
	if full != Rect2i(0, 0, 640, 360):
		msg += "20:9 safe %s; " % full
	if cut.position.x != 34 or cut.end.x != 640:
		msg += "16:9 safe %s; " % cut
	return msg


func test_keyboard_top() -> String:
	var msg := ""
	if ScreenMetrics.keyboard_top_for(Vector2i(2400, 1080), 0) != 360.0:
		msg += "hidden keyboard; "
	var top := ScreenMetrics.keyboard_top_for(Vector2i(2400, 1080), 540)
	if not is_equal_approx(top, 180.0):
		msg += "keyboard top %.1f, want 180; " % top
	return msg
