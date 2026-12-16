extends RefCounted
## Hand placement tool (docs/tools/placer.md): the editable scene puts each thing's node at its
## "at", sorts things by their base, keeps the painting locked, and reads things back by key (copies share
## their original's key under a new name).

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _listing() -> Dictionary:
	return {"section": "square", "title": "Village square", "canvas": "c", "items": [
		{"id": "lamp_1", "source": 0, "kind": "prop", "at": [100, 200], "image": "a", "offset": [-5, -40]},
		{"id": "yard_a", "source": 1, "kind": "yard", "at": [50, 60], "image": "a", "offset": [-5, -40]},
		{"id": "fonda_porch", "source": 2, "kind": "light", "at": [7, 9]},
		{"id": "wires", "source": 0, "kind": "prop", "at": [1, 2], "image": "a", "offset": [0, -4], "overhead": true},
	]}


func _tex(_path: String, _use: String) -> Texture2D:
	return ImageTexture.create_from_image(Image.create(10, 10, false, Image.FORMAT_RGBA8))


func test_scene_places_things_at_their_base() -> String:
	var root := PlacerScene.build(_listing(), _tex)
	var msg := ""
	var lamp: Sprite2D = root.find_child("lamp_1", true, false)
	if root.get_meta(PlacerScene.SECTION) != "square":
		msg = "root should carry its section"
	elif lamp == null or lamp.position != Vector2(100, 200) or lamp.offset != Vector2(-5, -40):
		msg = "lamp should sit at its at with the art above its base"
	elif lamp.get_parent().name != "Things" or not (lamp.get_parent() as Node2D).y_sort_enabled:
		msg = "ground things sort by base like the game"
	elif root.find_child("yard_a", true, false).get_parent().name != "Yards":
		msg = "yards go under everything"
	elif root.find_child("wires", true, false).get_parent().name != "Hanging":
		msg = "overhead props hang above"
	elif not root.get_node("Painting").get_meta("_edit_lock_", false):
		msg = "the painting must be locked so it cannot be dragged"
	elif lamp.owner != root:
		msg = "every node must be owned by the root so it is saved and selectable"
	root.free()
	return msg


func test_things_read_back_with_copies() -> String:
	var root := PlacerScene.build(_listing(), _tex)
	var lamp: Node2D = root.find_child("lamp_1", true, false)
	lamp.position = Vector2(103.6, 199.2)
	var copy := lamp.duplicate()
	copy.name = "lamp_2"
	lamp.get_parent().add_child(copy)
	(copy as Node2D).position = Vector2(300, 200)
	root.find_child("wires", true, false).free()
	var t := PlacerScene.things(root)
	root.free()
	var got := {}
	for x in t:
		got[x["name"]] = x
	if t.size() != 4:
		return "expected 4 things (one copied, one deleted), got %d" % t.size()
	if got["lamp_1"]["at"] != [104, 199] or got["lamp_1"]["key"] != "0:lamp_1":
		return "positions should be whole pixels with their key, got %s" % got["lamp_1"]
	if got["lamp_2"]["key"] != "0:lamp_1" or got["lamp_2"]["at"] != [300, 200]:
		return "a copy keeps its original's key under its own name, got %s" % got["lamp_2"]
	return ""
