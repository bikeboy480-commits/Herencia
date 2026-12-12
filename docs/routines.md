# Routines

Who lives where and what they do all day, as content (D-057, T-34). Format and authoring rules: [content-authoring-spec.md 7.13](content-authoring-spec.md#713-routines). Schema: `schemas/routines.schema.json`. Checks: `tools/validator/herencia_validator/routines.py`.

## Shape

- A **clock** (`<ns>.clock.<name>`) sets the length of a looping day and names its parts (`day` until the first phase, then `dusk`, `night`, ...). Lamps come on and go off on the clock.
- A **crowd** (`<ns>.crowd.<name>`) is everyone on one tile map or one painted section: named places, people and (maps only) creatures. One crowd per map or section.
- A **person** is background unless they have a `dialogue`. Busy places are many background people and few talkable ones (Matt, 2026-12-11).
- A routine is a list of `[op, args]` steps for each part of the day; it loops, and switches when the part of the day changes.

## Crowd limits

`game/config/tuning.json` `crowds`, checked by the validator:

| Key | Default | Check |
|---|---|---|
| `max_talkable_per_screen` | 3 | `E_CROWD_TALKABLE`: talkable people whose start or any point they walk to falls on one screen (painted screens; 20 x 11 cell windows on maps) |
| `max_people_per_screen` | 12 | `W_CROWD_DENSE`: people who start on one screen |

## Engine

| Scene | Runs | Notes |
|---|---|---|
| Grey-box village (`game/scenes/greybox/living_area.gd`, `clock_id`) | Every step and creature kind | Paths on the tile grid; people yield to the player; state carried across map visits |
| Painted square (`game/scenes/painted_square/square_screen.gd`) | `go`, `wait`, `work`, `look`, `say`, `enter` | People walk straight between section points and slide along edges, so the validator warns about straight walks across blocked ground (`W_ROUTINE_PATH`). Darkness follows the clock's `dusk`, `night` and `dawn` |

`ContentRegistry.crowd_for(map_or_section_id)` returns the crowd; `registry.clocks` holds the clocks.

## Data in this repo

| File | What |
|---|---|
| `content/village_greybox/routines/village.json` | `vgb.clock.village`, `vgb.crowd.village`: 18 people (3 talkable, 2 required contacts), 14 creatures on the grey-box map. Places are written by `tools/greybox/build_village.py` |
| `content/village_greybox/routines/square.json` | `vgb.clock.square` (110 s day), `vgb.crowd.square`: 14 background people on the two painted square screens |

`python tools/routines_picture.py <out.png>` draws a section crowd's routes over its paintings, for review.

## Ground and walking behind things (D-059)

Map legend entries carry the ground rules: `speed` (slows the player), `cover` (ground over the feet), `drop: "down"` (hop down a ledge by pushing against it). Tall props fade while the player is behind them; the heights, the fade and the hop delay are tuning (`living`).

## Next

- Talkable people on painted sections (needs the painted square to run conversations).
- Pathfinding on painted ground instead of straight walks, if routes get long.
