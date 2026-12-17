# Stairs on painted screens (D-071)

Painted stairs are part of the ground painting, so without help the player crosses a long flight at full
walking pace, in a second or two, with no sense of climbing. A screen's `stairs` list marks each flight;
on a flight the engine (`game/scripts/world/painted_stairs.gd`, used by the painted scene):

- **Slows the walk.** Heading straight up the flight the walk speed is `climb_speed` (default 0.35, Matt 2026-12-17: 0.5 still felt like walking) of
  normal, straight down `descend_speed` (default 0.5). The share is weighted by how much of the heading
  runs along the flight, so crossing a step sideways barely slows. The pace eases in and out over about
  an eighth of a second. The legs follow the ground speed, so the walk cycle slows too.
- **Bobs.** The sprite lifts up to `bob_px` (default 3) between footfalls and lands on each step frame of
  the walk cycle, scaled by the same along-the-flight share.
- **Sounds.** Each step frame landed on a flight plays the footstep of its `surface` (default `stone`), a
  key of the `footsteps` table in `game/config/audio.json`.

Off the stairs nothing changes; painted ground stays silent. Only the player is affected for now (crowd
people keep their routine speed).

## Data

```json
"stairs": [
  {"id": "east_stairs", "area": [[598, 219], [687, 219], [687, 553], [598, 553]]},
  {"id": "lane_flight_2", "mask": "assets/painted/climbing_lane/stairs_2.png", "rises": "up",
   "climb_speed": 0.3, "descend_speed": 0.45, "bob_px": 3, "surface": "stone"}
]
```

- `area`: polygon in screen pixels, corners inclusive (like the walk outline).
- `mask`: an image the size of the screen; every pixel with alpha above 0 is the flight. This is the
  form for step masks painted with a scene (Chat's stairs mask): one mask per flight, or one mask for
  all flights when they share settings. Masks are not palette or edge checked. A flight may give both;
  the union counts.
- `rises`: the screen direction you walk to climb (`up`, `down`, `left`, `right`; default `up`). Side-on
  flights rise `left` or `right`.
- Tuning ranges: speeds 0.2 to 1.0, `bob_px` 0 to 4.

The stair mask marks where the feet are on steps, not the stair art's full box: leave landings out so
the player walks them at full pace.

## Checks

Validator: `E_STAIRS_OFF_GROUND` (a flight covers no open ground), `E_PAINTED_BOUNDS` (area point outside
the screen), `E_PAINTED_SIZE` (mask not the screen size), `W_ASSET_MISSING` (mask missing),
`W_STAIRS_SURFACE` (surface not in the footsteps table), `E_LOCAL_DUPLICATE` (id clashes with another
local id on the screen). Godot tests: `game/tests/test_painted_stairs.gd`. Clip:
`tools/godot/capture_stairs.gd` (frames plus footfall frames for an MP4 with sound).

## Church terrace

`tools/art/build_church_terrace.py` writes the two side flights from the boxes of Chat's
`west-side-stairs` and `east-side-stairs` layers. West flight 360 px, east 335 px: about 3 s each at
walking pace before, about 8 s climbing now.
