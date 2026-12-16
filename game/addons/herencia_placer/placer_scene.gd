@tool
class_name PlacerScene
extends RefCounted
## The editable placement scene of one painted section (docs/tools/placer.md), built from the
## listing that `tools/placer/placer.py list <section>` prints, and the moves read back from it.
##
## Layout, bottom to top: the section painting (locked), the walk area (hidden, locked), yards,
## then the movable things sorted by their base like the game does, then the overhead layer and
## hanging things. Every movable node's position is its "at": the bottom centre of its art.

const KEY := "placer_key"
const SECTION := "placer_section"
## Library art path of a thing added in the editor (its key is "new:<source>").
const IMAGE := "placer_image"


## `texture_for` is called as texture_for(path, use) with use "canvas", "walk", "shadow", "light"
## or "art" and returns a Texture2D (or null to leave the layer out).
static func build(listing: Dictionary, texture_for: Callable) -> Node2D:
	var root := Node2D.new()
	root.name = str(listing["section"]).to_pascal_case().validate_node_name()
	root.set_meta(SECTION, str(listing["section"]))
	_layer(root, "Painting", texture_for.call(str(listing.get("canvas", "")), "canvas"), -10, true)
	_layer(root, "WalkArea", texture_for.call(str(listing.get("walk", "")), "walk"), -9, false)
	var yards := _group(root, "Yards", -8, false)
	var things := _group(root, "Things", 0, true)
	_layer(root, "Overhead", texture_for.call(str(listing.get("overhead", "")), "canvas"), 20, true)
	var hanging := _group(root, "Hanging", 21, true)
	for it in listing.get("items", []):
		var kind := str(it.get("kind", "prop"))
		var s := Sprite2D.new()
		s.name = str(it["id"]).validate_node_name()
		s.centered = false
		s.position = Vector2(it["at"][0], it["at"][1])
		s.set_meta(KEY, "%d:%s" % [int(it.get("source", 0)), str(it["id"])])
		if it.has("image"):
			s.texture = texture_for.call(str(it["image"]), "art")
			s.offset = Vector2(it["offset"][0], it["offset"][1])
			s.flip_h = bool(it.get("flip", false))
		else:
			# no art (a light): a ring marker centred on the point
			s.texture = texture_for.call("", "light")
			if s.texture != null:
				s.offset = -(s.texture.get_size() / 2.0).floor()
		if it.has("shadow"):
			var sh := Sprite2D.new()
			sh.name = "Shadow"
			sh.centered = false
			sh.texture = texture_for.call(str(it["shadow"]), "shadow")
			sh.offset = Vector2(it["shadow_offset"][0], it["shadow_offset"][1]) if it.has("shadow_offset") else s.offset
			sh.z_index = -5
			sh.set_meta("_edit_lock_", true)
			s.add_child(sh)
		if kind == "yard":
			yards.add_child(s)
		elif bool(it.get("overhead", false)):
			hanging.add_child(s)
		else:
			things.add_child(s)
	_own(root, root)
	return root


## Every movable thing in the scene: its key ("source:id"), node name and position in whole pixels.
## A copy made with Ctrl+D keeps its original's key under a new name; a deleted thing is missing.
static func things(root: Node) -> Array:
	var out := []
	for n in root.find_children("*", "Node2D", true, false):
		if n.has_meta(KEY):
			var p: Vector2 = (n as Node2D).position.round()
			var t := {"key": str(n.get_meta(KEY)), "name": str(n.name), "at": [int(p.x), int(p.y)]}
			if n.has_meta(IMAGE):
				t["image"] = str(n.get_meta(IMAGE))
			out.append(t)
	return out


## Turns a white-on-black or alpha mask into a see-through overlay of `color`.
static func tint_mask(img: Image, color: Color) -> Image:
	var out := Image.create(img.get_width(), img.get_height(), false, Image.FORMAT_RGBA8)
	var has_alpha := img.detect_alpha() != Image.ALPHA_NONE
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			if (c.a > 0.5) if has_alpha else (c.get_luminance() > 0.5):
				out.set_pixel(x, y, color)
	return out


## A small ring that marks a point (a light) so it can be seen and dragged.
static func ring() -> Image:
	var img := Image.create(17, 17, false, Image.FORMAT_RGBA8)
	for y in 17:
		for x in 17:
			var d := Vector2(x - 8, y - 8).length()
			if d <= 8.5 and d >= 6.0:
				img.set_pixel(x, y, Color(1.0, 0.85, 0.2, 1.0))
			elif d < 2.0:
				img.set_pixel(x, y, Color(1.0, 0.95, 0.6, 1.0))
	return img


static func _layer(root: Node, name: String, tex: Texture2D, z: int, visible: bool) -> void:
	if tex == null:
		return
	var s := Sprite2D.new()
	s.name = name
	s.centered = false
	s.texture = tex
	s.z_index = z
	s.visible = visible
	s.set_meta("_edit_lock_", true)
	root.add_child(s)


static func _group(root: Node, name: String, z: int, y_sort: bool) -> Node2D:
	var g := Node2D.new()
	g.name = name
	g.z_index = z
	g.y_sort_enabled = y_sort
	g.set_meta("_edit_lock_", true)
	root.add_child(g)
	return g


static func _own(node: Node, root: Node) -> void:
	for c in node.get_children():
		c.owner = root
		_own(c, root)
