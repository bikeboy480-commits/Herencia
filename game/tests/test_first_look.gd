extends RefCounted
## First-look establishing shots (D-065, docs/painted/first-look.md): the view eases between path
## keys, the shot fades in, blends away at the end or on a skip, plays once per save, holds the
## player while it plays, and the test shop's grey-box shot starts on the first arrival only.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const STORE := "vgb.section.test_store"
const STORE_SCREEN := "vgb.screen.test_store_01"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _keys() -> Array:
	return [{"t": 0, "at": [0, 0]}, {"t": 2, "at": [100, 200]}, {"t": 4, "at": [100, 300]}]


func _shot(spec_extra: Dictionary = {}) -> FirstLook:
	var spec := {"image": "x.png", "path": _keys(), "fade_in_s": 0.5, "blend_out_s": 1.0}
	spec.merge(spec_extra, true)
	var img := Image.create(740, 660, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	var f := FirstLook.new()
	f.setup({"id": "tst.screen.look", "first_look": spec}, ImageTexture.create_from_image(img))
	return f


func test_view_eases_between_keys() -> String:
	var k := _keys()
	var checks := [
		[FirstLook.view_at(k, 0.0), Vector2(0, 0)],
		[FirstLook.view_at(k, 1.0), Vector2(50, 100)],     # smoothstep is 0.5 at the middle
		[FirstLook.view_at(k, 2.0), Vector2(100, 200)],
		[FirstLook.view_at(k, 9.0), Vector2(100, 300)],
	]
	for c in checks:
		if c[0] != c[1]:
			return "view %s, expected %s" % [c[0], c[1]]
	var early := FirstLook.view_at(k, 0.2)
	if early.y >= 20.0:
		return "pan does not ease in: %s at 10%% of the first leg" % early
	return "" if FirstLook.duration(k) == 4.0 else "duration %s" % FirstLook.duration(k)


func test_plays_through_and_marks_seen() -> String:
	FirstLook.reset_seen()
	var f := _shot()
	f.step(0.0)
	var start_shade := f.root.modulate.r
	f.step(0.5)
	var lit := f.root.modulate.r
	var pos_mid := f.canvas.position
	for i in 40:
		f.step(0.1)
	var blending := f.blending
	var seen_while_blending := FirstLook.seen.has("tst.screen.look")
	for i in 12:
		f.step(0.1)
	var done := f.done
	f.free()
	if start_shade > 0.01 or lit < 0.99:
		return "fade in wrong: %s then %s" % [start_shade, lit]
	if pos_mid.is_equal_approx(Vector2.ZERO):
		return "canvas did not pan"
	if not blending or not seen_while_blending:
		return "no blend at the end of the path"
	return "" if done else "shot did not finish after the blend"


func test_skip_guard_and_skip() -> String:
	FirstLook.reset_seen()
	var f := _shot()
	f.step(0.1)
	var too_soon := f.skip()
	f.step(0.5)
	var skipped := f.skip()
	var again := f.skip()
	for i in 4:
		f.step(0.1)
	var done := f.done
	f.free()
	if too_soon:
		return "skip taken in the first moment (the tap that opened the door)"
	if not skipped or again:
		return "skip %s, second skip %s" % [skipped, again]
	return "" if done and FirstLook.seen.has("tst.screen.look") else "skip did not end the shot quickly"


func test_seen_saves_and_loads() -> String:
	FirstLook.reset_seen()
	FirstLook.mark("b")
	FirstLook.mark("a")
	var d := FirstLook.save_dict()
	FirstLook.reset_seen()
	FirstLook.load_dict(d)
	var sc := {"id": "a", "first_look": {}}
	var wants_seen := FirstLook.wants(sc)
	var wants_new := FirstLook.wants({"id": "c", "first_look": {}})
	var wants_none := FirstLook.wants({"id": "d"})
	FirstLook.reset_seen()
	if d != {"seen": ["a", "b"]}:
		return "saved %s" % d
	return "" if not wants_seen and wants_new and not wants_none else "wants() wrong"


func test_first_arrival_plays_once_and_holds_the_player() -> String:
	FirstLook.reset_seen()
	PaintedTravel.go(STORE, STORE_SCREEN, "from_street", 10.0)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	var shot: FirstLook = s.first_look
	var start: Vector2 = s.player.position
	Input.action_press("move_up")
	s._process(0.2)
	Input.action_release("move_up")
	var held: bool = s.player.position.is_equal_approx(start)
	if shot != null:
		shot.set_process(false)
		for i in 100:
			shot.step(0.1)
	var cleared: bool = s.first_look == null
	s.queue_free()
	PaintedTravel.go(STORE, STORE_SCREEN, "from_street", 10.0)
	var s2: Node = load(SCENE).instantiate()
	tree.root.add_child(s2)
	s2.set_process(false)
	var second: FirstLook = s2.first_look
	s2.queue_free()
	FirstLook.reset_seen()
	if shot == null:
		return "no first look on the first arrival in the test shop"
	if not held:
		return "player moved during the shot"
	if not cleared:
		return "scene still holds the shot after it finished"
	return "" if second == null else "the shot played a second time"
