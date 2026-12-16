@tool
extends EditorPlugin
## Adds the Placer panel to the editor (docs/tools/placer.md).

var dock: Control


func _enter_tree() -> void:
	dock = preload("res://addons/herencia_placer/placer_dock.gd").new()
	dock.name = "Placer"
	add_control_to_dock(DOCK_SLOT_RIGHT_UL, dock)


func _exit_tree() -> void:
	if dock != null:
		remove_control_from_docks(dock)
		dock.queue_free()
		dock = null
