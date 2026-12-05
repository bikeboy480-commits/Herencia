## Screen geometry for phones: where the 640x360 viewport sits on the physical screen
## (integer scale and letterbox), the display safe area and the software keyboard, mapped
## into viewport pixels. Pure functions take explicit sizes so tests can check them headless.
class_name ScreenMetrics
extends RefCounted

const VIEW := Vector2i(640, 360)


## Largest whole scale that fits `screen` (at least 1), matching stretch scale_mode integer.
static func integer_scale(screen: Vector2i) -> int:
	return maxi(1, mini(screen.x / VIEW.x, screen.y / VIEW.y))


## The viewport's rectangle on the screen, centered with black bars.
static func game_rect(screen: Vector2i) -> Rect2i:
	var s := integer_scale(screen)
	var size := VIEW * s
	return Rect2i((screen - size) / 2, size)


## A screen-pixel rectangle mapped into viewport pixels, clipped to the viewport.
static func to_view(screen: Vector2i, r: Rect2i) -> Rect2i:
	var g := game_rect(screen)
	var s := integer_scale(screen)
	var pos := Vector2(r.position - g.position) / s
	var end := Vector2(r.end - g.position) / s
	var out := Rect2i(Vector2i(ceili(pos.x), ceili(pos.y)), Vector2i.ZERO)
	out.end = Vector2i(floori(end.x), floori(end.y))
	return out.intersection(Rect2i(Vector2i.ZERO, VIEW))


## Keyboard top edge in viewport pixels for a keyboard `height` px tall (360 or more: hidden).
static func keyboard_top_for(screen: Vector2i, height: int) -> float:
	if height <= 0:
		return float(VIEW.y)
	var g := game_rect(screen)
	return float(screen.y - height - g.position.y) / integer_scale(screen)


static func screen_size() -> Vector2i:
	return DisplayServer.window_get_size()


## Live keyboard top in viewport pixels.
static func keyboard_top() -> float:
	if not DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD):
		return float(VIEW.y)
	return keyboard_top_for(screen_size(), DisplayServer.virtual_keyboard_get_height())


## Safe area in viewport pixels (the whole viewport when the platform reports none).
static func safe_view_rect() -> Rect2i:
	var screen := screen_size()
	var safe := DisplayServer.get_display_safe_area()
	if safe.size.x <= 0 or safe.size.y <= 0:
		return Rect2i(Vector2i.ZERO, VIEW)
	return to_view(screen, safe)


## One spoiler-free line for the device report: screen, scale, bars, safe area, cut-ins.
static func report() -> String:
	var screen := screen_size()
	var g := game_rect(screen)
	var safe := safe_view_rect()
	var cut := ""
	if safe != Rect2i(Vector2i.ZERO, VIEW):
		cut = " recorte %d,%d,%d,%d" % [safe.position.x, safe.position.y, VIEW.x - safe.end.x, VIEW.y - safe.end.y]
	return "Pantalla %dx%d  escala %dx  bordes %d/%d px  zona segura %s%s  dpi %d" % [
		screen.x, screen.y, integer_scale(screen), g.position.x, g.position.y,
		"completa" if cut == "" else "parcial", cut, DisplayServer.screen_get_dpi()]
