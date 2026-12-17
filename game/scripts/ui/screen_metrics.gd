## Screen geometry for phones: how wide the viewport is on the physical screen (wide view),
## where it sits (integer scale, any leftover bars), the display safe area and the software
## keyboard, mapped into viewport pixels. Pure functions take explicit sizes so tests can check
## them headless.
##
## Wide view: the viewport is always 360 px tall at a whole-number scale, and widens past 640
## to fill a wider screen (up to MAX_WIDTH), so a 20:9 phone shows more of the world instead of
## black side bars. A Pixel 9 (2424x1080, 3x) gets 808x360. fit() applies it to the window.
class_name ScreenMetrics
extends RefCounted

## The base (narrowest) viewport. UI overlays are laid out in this box, centred in the view.
const VIEW := Vector2i(640, 360)
## Widest view (2.4:1). Screens wider than this keep small side bars.
const MAX_WIDTH := 864


## Largest whole scale that fits `screen` (at least 1), matching stretch scale_mode integer.
static func integer_scale(screen: Vector2i) -> int:
	return maxi(1, mini(screen.x / VIEW.x, screen.y / VIEW.y))


## The viewport size for `screen`: 360 tall, as wide as the screen allows at the integer scale
## (640 to MAX_WIDTH). Width is even so the centre stays on a whole pixel.
static func view_for(screen: Vector2i) -> Vector2i:
	var w := clampi(screen.x / integer_scale(screen), VIEW.x, MAX_WIDTH)
	return Vector2i(w - w % 2, VIEW.y)


## The viewport's rectangle on the screen, centered (bars only where the view cannot fill).
static func game_rect(screen: Vector2i) -> Rect2i:
	var s := integer_scale(screen)
	var size := view_for(screen) * s
	return Rect2i((screen - size) / 2, size)


## Left edge of the centred 640-wide UI box inside a view `view_w` wide.
static func ui_left(view_w: int) -> int:
	return (view_w - VIEW.x) / 2


## Centres a 640-wide UI overlay (a Control at the top of a CanvasLayer) in its viewport and
## keeps it centred when the window changes size. Touch handlers then subtract position.x.
static func center_ui(c: Control) -> void:
	var vp := c.get_viewport()
	if vp == null:
		return
	var recenter := func() -> void:
		c.position.x = ui_left(int(c.get_viewport_rect().size.x))
		c.queue_redraw()
	recenter.call()
	if not c.has_meta("_ui_centred"):
		c.set_meta("_ui_centred", true)
		vp.size_changed.connect(recenter)


## A touch or mouse event in viewport pixels, moved into a centred overlay's box (x only).
static func local_event(c: Control, e: InputEvent) -> InputEvent:
	if c.position.x == 0.0 or not ("position" in e):
		return e
	var l := e.duplicate() as InputEvent
	l.set("position", e.get("position") - Vector2(c.position.x, 0))
	return l


## The whole view in `c`'s local coordinates, for dimming shades behind a centred overlay.
static func view_rect_local(c: Control) -> Rect2:
	var v := c.get_viewport_rect().size if c.is_inside_tree() else Vector2(VIEW)
	return Rect2(-c.position.x, 0, v.x, v.y)


## Sizes `win`'s viewport for its current size (wide view). Safe to call repeatedly.
static func fit(win: Window) -> void:
	var want := view_for(win.size)
	if win.content_scale_size != want:
		win.content_scale_size = want


## A screen-pixel rectangle mapped into viewport pixels, clipped to the viewport.
static func to_view(screen: Vector2i, r: Rect2i) -> Rect2i:
	var g := game_rect(screen)
	var s := integer_scale(screen)
	var pos := Vector2(r.position - g.position) / s
	var end := Vector2(r.end - g.position) / s
	var out := Rect2i(Vector2i(ceili(pos.x), ceili(pos.y)), Vector2i.ZERO)
	out.end = Vector2i(floori(end.x), floori(end.y))
	return out.intersection(Rect2i(Vector2i.ZERO, view_for(screen)))


## Keyboard top edge in viewport pixels for a keyboard `height` px tall (360 or more: hidden).
static func keyboard_top_for(screen: Vector2i, height: int) -> float:
	if height <= 0:
		return float(VIEW.y)
	var g := game_rect(screen)
	return float(screen.y - height - g.position.y) / integer_scale(screen)


static func screen_size() -> Vector2i:
	return DisplayServer.window_get_size()


## The live view size in viewport pixels.
static func view() -> Vector2i:
	return view_for(screen_size())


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
		return Rect2i(Vector2i.ZERO, view_for(screen))
	return to_view(screen, safe)


## One spoiler-free line for the device report: screen, scale, bars, safe area, cut-ins.
static func report() -> String:
	var screen := screen_size()
	var g := game_rect(screen)
	var v := view_for(screen)
	var safe := safe_view_rect()
	var cut := ""
	if safe != Rect2i(Vector2i.ZERO, v):
		cut = " recorte %d,%d,%d,%d" % [safe.position.x, safe.position.y, v.x - safe.end.x, v.y - safe.end.y]
	return "Pantalla %dx%d  vista %dx%d  escala %dx  bordes %d/%d px  zona segura %s%s  dpi %d" % [
		screen.x, screen.y, v.x, v.y, integer_scale(screen), g.position.x, g.position.y,
		"completa" if cut == "" else "parcial", cut, DisplayServer.screen_get_dpi()]
