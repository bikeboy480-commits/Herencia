## Hand-over between painted sections (D-062, docs/painted/doors.md). An exit stores where the player
## is going and the time of day here, then the painted section scene is loaded again; the new scene
## reads it in _ready, places the player at the spawn and clears it. Static, so it survives the
## scene change without an autoload.
class_name PaintedTravel
extends RefCounted

## {section, screen, spawn, clock} while a trip is under way, else empty.
static var pending: Dictionary = {}


static func go(section: String, screen: String, spawn: String, clock: float) -> void:
	pending = {"section": section, "screen": screen, "spawn": spawn, "clock": clock}


## The pending trip, cleared. Empty when the scene was opened directly.
static func take() -> Dictionary:
	var p := pending
	pending = {}
	return p
