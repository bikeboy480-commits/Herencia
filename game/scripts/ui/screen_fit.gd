## Autoload: keeps the root window's viewport sized for the screen (ScreenMetrics wide view).
## A 20:9 phone gets a wider view instead of black side bars; scaling stays whole-pixel.
## Checked every frame (one size compare): the window's size_changed signal does not fire for
## every way the window can change size.
extends Node

var _last := Vector2i.ZERO


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = -1000
	_fit()


func _process(_delta: float) -> void:
	_fit()


func _fit() -> void:
	var win := get_tree().root
	if win.size == _last:
		return
	_last = win.size
	ScreenMetrics.fit(win)
