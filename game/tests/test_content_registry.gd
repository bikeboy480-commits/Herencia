extends RefCounted
## ContentRegistry: loads manifests and sprite definitions through the pack pipeline.

const FIXTURES := "res://../tests/fixtures/packs"


func _fixture_root() -> String:
	return ProjectSettings.globalize_path("res://").path_join("../tests/fixtures/packs").simplify_path()


func _registry() -> ContentRegistry:
	var r := ContentRegistry.new()
	r.load_roots(PackedStringArray([_fixture_root()]))
	return r


func test_loads_fixture_sprite() -> String:
	var r := _registry()
	var s := r.get_sprite("tst.spr.chr_a")
	if s == null:
		return "tst.spr.chr_a not loaded (%s, %s)" % [r.summary(), r.errors]
	if s.frame_size != Vector2i(48, 64) or s.anchor != Vector2i(24, 60):
		return "frame %s anchor %s" % [s.frame_size, s.anchor]
	if s.footprint != Rect2i(-10, -10, 20, 10):
		return "footprint %s" % s.footprint
	if s.grid() != Vector2i(3, 4):
		return "grid %s" % s.grid()
	return "" if s.sequence("walk") == [1, 0, 2, 0] else "walk sequence %s" % [s.sequence("walk")]


func test_frame_rows_follow_contract() -> String:
	var s := _registry().get_sprite("tst.spr.chr_a")
	var want := {"down": 0, "left": 1, "right": 2, "up": 3}
	for d in want:
		var f := s.frame("walk", d, 2)
		if f["coords"] != Vector2i(2, want[d]) or f["flip_h"]:
			return "%s -> %s" % [d, f]
	return ""


func test_mirror_flips_source_row() -> String:
	var s := SpriteDef.placeholder()
	s.mirror = {"left": "right"}
	var f := s.frame("walk", "left", 1)
	return "" if f["coords"] == Vector2i(1, 2) and f["flip_h"] else "mirror %s" % f


func test_missing_sprite_falls_back_to_placeholder() -> String:
	var r := _registry()
	if r.get_sprite("tst.spr.none") != null:
		return "missing id returned a sprite"
	var s := r.get_sprite_or_placeholder("tst.spr.none")
	if not s.is_placeholder or s.texture.get_size() != Vector2(144, 256):
		return "placeholder sheet %s" % s.texture.get_size()
	return ""


func test_placeholder_sheet_meets_frame_contract() -> String:
	# Idle frames: lowest opaque row is 59, rows 60 to 63 empty.
	var img := SpriteDef.placeholder().texture.get_image()
	for row in 4:
		var lowest := -1
		for y in 64:
			for x in 48:
				if img.get_pixel(x, row * 64 + y).a > 0.0:
					lowest = y
		if lowest != 59:
			return "row %d idle baseline %d" % [row, lowest]
	return ""


func test_duplicate_pack_is_loaded_once() -> String:
	var r := ContentRegistry.new()
	r.load_roots(PackedStringArray([_fixture_root(), _fixture_root()]))
	return "" if r.packs.size() == 1 and r.errors.is_empty() else "%s %s" % [r.summary(), r.errors]


func test_core_art_protagonist_when_checked_out() -> String:
	# Runs against herencia-content when it is checked out beside this repo; otherwise passes.
	var r := ContentRegistry.new()
	r.load_roots(ContentRegistry.default_roots())
	if not r.packs.has("core_art"):
		print("  (skip: core_art not present)")
		return ""
	var s := r.get_sprite("coreart.spr.protagonist")
	if s == null:
		return "coreart.spr.protagonist not loaded: %s" % [r.errors]
	# 144x256 four-way, or 144x512 with the diagonal rows (D-067).
	if s.texture.get_size() != Vector2(144, 256) and s.texture.get_size() != Vector2(144, 512):
		return "sheet %s" % s.texture.get_size()
	if not s.mirror.is_empty():
		return "protagonist must not mirror"
	return "" if s.anchor == Vector2i(24, 60) and s.footprint == Rect2i(-10, -10, 20, 10) else "anchor or footprint"
