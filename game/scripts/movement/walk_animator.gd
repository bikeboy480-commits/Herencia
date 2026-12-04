## Walk cycle timing. Contract: docs/art-asset-contract.md "Animation timing and idle".
## - Starting to move shows the first sequence entry (step A) immediately.
## - While moving, the sequence advances one entry per `advance_px` of actual displacement,
##   so strides match ground speed (no foot sliding, AC-ART-01).
## - Walking in place (input held, no displacement) advances every `frame_ms`.
## - Stopping returns to the idle column immediately.
class_name WalkAnimator
extends RefCounted

var sequence: Array = [1, 0, 2, 0]
var advance_px := 16.0
var frame_ms := 133.0
var idle_column := 0

var walking := false
var index := 0
var _dist := 0.0
var _ms := 0.0


func configure(walk: Dictionary, idle: Dictionary = {}) -> void:
	sequence = walk.get("sequence", sequence)
	advance_px = float(walk.get("advance_px", advance_px))
	frame_ms = float(walk.get("frame_ms", frame_ms))
	idle_column = int(idle.get("sequence", [0])[0])


## Returns the sheet column to show this frame.
func update(input_active: bool, moved_px: float, delta: float) -> int:
	if not input_active:
		walking = false
		index = 0
		_dist = 0.0
		_ms = 0.0
		return idle_column
	if not walking:
		walking = true
		index = 0
		_dist = 0.0
		_ms = 0.0
	if moved_px > 0.001:
		_ms = 0.0
		_dist += moved_px
		while _dist >= advance_px:
			_dist -= advance_px
			index = (index + 1) % sequence.size()
	else:
		_ms += delta * 1000.0
		while _ms >= frame_ms:
			_ms -= frame_ms
			index = (index + 1) % sequence.size()
	return int(sequence[index])


func column() -> int:
	return int(sequence[index]) if walking else idle_column
