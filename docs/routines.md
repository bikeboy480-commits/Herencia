# Routines

Who lives where and what they do all day, as content (D-057, T-34). Format and authoring rules: [content-authoring-spec.md 7.13](content-authoring-spec.md#713-routines). Schema: `schemas/routines.schema.json`. Checks: `tools/validator/herencia_validator/routines.py`.

## Shape

- A **clock** (`<ns>.clock.<name>`) sets the length of a looping day and names its parts (`day` until the first phase, then `dusk`, `night`, ...). Lamps come on and go off on the clock.
- A **crowd** (`<ns>.crowd.<name>`) is everyone on one tile map or one painted section: named places, people and (maps only) creatures. One crowd per map or section.
- A **person** is background unless they have a `dialogue`. Busy places are many background people and few talkable ones (Matt, 2026-12-11).
- A routine is a list of `[op, args]` steps for each part of the day; it loops, and switches when the part of the day changes. A person without a list for the current part keeps the list of the latest earlier part they have one for (`day` at the latest), so a `dusk` list that walks home and ends in `["enter", 999]` keeps them indoors through the night (D-072).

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
| Painted sections (`game/scenes/painted_square/square_screen.gd`) | `go`, `wait`, `work`, `look`, `say`, `enter` | Lists switch with the clock's parts of the day (each person up to 4 s apart, starting the new list from wherever they are; someone indoors stays in when the new list starts with `enter`). `go` walks straight when the line is open ground and otherwise finds a way round on a 4 px grid that keeps 3 px off solids and skips gaps narrower than a cell (D-072); someone held against an edge looks again after 0.8 s and gives up the step after 4 s. Darkness follows `dusk`, `night` and `dawn` |

`ContentRegistry.crowd_for(map_or_section_id)` returns the crowd; `registry.clocks` holds the clocks.

## Data in this repo

| File | What |
|---|---|
| `content/village_greybox/routines/village.json` | `vgb.clock.village`, `vgb.crowd.village`: 18 people (3 talkable, 2 required contacts), 14 creatures on the grey-box map. Places are written by `tools/greybox/build_village.py` |
| `content/village_greybox/routines/square.json` | `vgb.clock.square` (110 s day), `vgb.crowd.square`: 33 background people on the nine painted square screens. Market vendors stay through dusk (paletas, periódico, jugos, verdura, telas and the café customer leave at dusk), kids go home at dusk, six people come out for the evening paseo round the garden and go home at night; two stay out late |
| `content/village_greybox/routines/main_street.json` | `vgb.crowd.main_street`: 19 background people. Stalls pack up at dusk and come back at dawn, errands into the grocery, pharmacy, bakery and hardware store, kids chasing round the lot, two neighbours chatting, a man by the bench, a couple who walk up to the square at dusk, a municipal worker who walks the street at night |

`python tools/routines_picture.py <out.png>` draws a section crowd's routes over its paintings, for review.

## Ground and walking behind things (D-059)

Map legend entries carry the ground rules: `speed` (slows the player), `cover` (ground over the feet), `drop: "down"` (hop down a ledge by pushing against it). Tall props fade while the player is behind them; the heights, the fade and the hop delay are tuning (`living`).

## Authoring parts of the day on painted sections

- `day` is walked from the person's `start`, so its walks are checked leg by leg from there (`W_ROUTINE_PATH`). Other parts begin wherever the last part left the person: their first `go` is only checked for open ground and reach; the engine finds the way. Write it as the destination (a door, an exit), not as waypoints planned from the start.
- Going home: `[["go", door], ["enter", 999]]` in `dusk` or `night`; `dawn` (or the next `day`) brings them out again. Vendors: `day` starts with `["go", stall]` so they walk back after a night away.
- Mind pinched sidewalks: a gap narrower than 4 px is skipped by way-finding (the square's south row west of the planters at x 844 to 900 is only reachable through a 2 px gap, so nobody lives there yet).

## Next

- Conversations for ten outdoor villagers: [request for ChatGPT](content/villager-talk-brief.md). Talking on painted sections: [painted/talk.md](painted/talk.md).
