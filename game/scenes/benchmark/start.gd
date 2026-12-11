## First screen of the benchmark app: pick what to look at.
extends Control

const FONT := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const CHOICES := [["Painted gorge", "One finished screen. Walk the bridge; night falls after a minute.", "res://scenes/benchmark/gorge.tscn"],
	["Grey-box village", "The wild path and the market, in plain shapes.", "res://scenes/benchmark/benchmark.tscn"]]


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var font: Font = load(FONT)
	for i in CHOICES.size():
		var b := Button.new()
		b.text = "%s\n%s" % [CHOICES[i][0], CHOICES[i][1]]
		b.add_theme_font_override("font", font)
		b.add_theme_font_size_override("font_size", 11)
		b.position = Vector2(80, 90 + i * 95)
		b.size = Vector2(480, 75)
		b.pressed.connect(func(): get_tree().change_scene_to_file(CHOICES[i][2]))
		add_child(b)
