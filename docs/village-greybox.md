# Main village grey-box

Status: built 2026-12-11, waiting for Matt's first playtest (world production plan, step 2). A reversible layout trial: plain shapes, neutral stand-in people, no story content. Spoiler-safe.

Brief: the reviewed area sheet, herencia-content `art-areas/main-village/AREA_SHEET.md` (content PR 49), and the approved plan, `docs/world-production-plan.md` on branch `prototype/benchmark-greybox`. That branch stays unmerged; this one brings over only what the trial needs (see "Where things are").

## What is in it

One map, about 4.5 screens wide and 5 high (90 x 54 cells of 32 px).

| Part | What is there |
|---|---|
| Approach road (west bank) | Road from the valley edge, bus stop frontage with a route board and parcels, parked car, plank house, shade coffee, roadside birds |
| Bridge | Over the ravine; the only built crossing on the main line |
| Main street | Shops with fronts to the street, two awnings, parked car and lamps off the lane |
| Square and church | Cafe with tables, kiosk, notice board, benches; church on a terrace above the square, up wide steps |
| Hillside homes | A lane above the shops with houses, a home with a door mat, a garden strip, laundry and water tanks |
| Coffee edge | Shade coffee below the square, a grower's plank house, hummingbirds at flowers |
| Optional ways | Back gardens to a plank footbridge, a forest path from the stop to a clearing, rooftops with a one-way drop, an east forest lookout. Each has a find marker |

**People (17):** 2 required contacts (transport worker at the stop, gardener at the garden strip), 1 optional talkable (cafe owner), 14 with short answers or none. All neutral stand-ins with test sprites and tints; none is a story character.

**Animals (14):** hummingbirds, birds on the road, the roofs and in the forest, insects by the water, and an opossum that comes out at dusk and hides if you approach while moving.

**Day:** one loop lasts 6 minutes and starts in the morning: day, a long blue dusk, night, and morning again. Lamps come on by schedule at dusk and go off at dawn (no lamplighter). People go home at night; the two required contacts never do.

**Readout:** top left, always on in this trial: frame rate, its lowest point over the last 5 seconds, people on screen, talkable people on screen. A small yellow marker shows over people who have a conversation when you are near.

## Measured (headless, 2026-12-11)

From `python tools/greybox/build_village.py` and the Godot tests (`test_village_greybox.gd`). Walk speed 120 px/s.

| Measure | Result | Trial limit |
|---|---|---|
| Stop to church door, walked with the village running | 13.8 s, 0 bumps by people | Layout changes at 2 bumps |
| Road end to church door (shortest route) | 20.5 s | |
| Hillside loop / coffee loop, walked | 18.7 s (2 bumps) / 25.7 s (0 bumps) | |
| Main street, bridge, road clear width | 4, 4, 3 cells (128, 128, 96 px) | at least 96 px |
| Side lanes and paths | 2 cells (64 px) or more | at least 64 px |
| People on a center screen, over a day | median 4, 90th percentile 7, max 9 | about 8 |
| People on an edge screen | median 0, 90th percentile 3, max 4 | 2 to 4 |
| Talkable people on one screen | max 1 | at most 3 |
| Longest stretch with nothing alive on screen | main line 0.5 s, loops 1.1 s, optional ways up to 3.1 s | about 5 s (design cue) |
| Standing in a walking lane | none (checked every 0.1 s for a day) | never |
| Required contacts present and reachable | every second of a day | always |
| Church on screen | from 20% of town cells | see below |
| Pixel 9 frame rate | not tested yet | 60 fps |

**Finding, church sight lines.** At 640x360 the screen shows about 5.6 rows above and below the player, so a building is only on screen from close by. The church is visible from the square, the terrace and the east of the hillside lane, not from the street, the coffee edge or the road. Making it visible "from most of the town" needs a decision at the painting step: a much taller tower that reaches into view, gaps in the skyline, or signposts and the church bell as orientation instead. Not a grey-box blocker.

## How Matt plays it

It is its own app ("Herencia Village", `dev.herencia.village`), installed beside the test build. Install like the test build: download the APK and `Install-Village.bat` into Downloads, plug in the phone, double-click the .bat. Desktop: run `game/scenes/village_greybox/village_greybox.tscn` with herencia-content checked out beside this repo.

Questions for the playtest:

1. Is it fun and alive to walk through, the quiet edges as much as the middle?
2. Can you find your way to the church, the home and back to the stop without thinking?
3. Is the middle busy without getting in your way? Did anyone block you?
4. Did you want to explore the optional ways, and could you always get back?
5. Size: does it feel tiny enough, or too big or too small?

## Where things are

| What | Where |
|---|---|
| Layout, routes, widths, sight lines | `tools/greybox/build_village.py` (rerun after edits) |
| Shared block kit (terrain, props, route checks, overview picture) | `tools/greybox/kit.py` |
| Pack (public, noncanonical, namespace `vgb`) | `content/village_greybox/` |
| Routines (content, D-057, docs/routines.md) | `content/village_greybox/routines/village.json` |
| Living area (routines, day loop, lamps, see-through, drops) | `game/scenes/greybox/living_area.gd` |
| Village scene, readout, talk markers | `game/scenes/village_greybox/` |
| People and animals | `game/scripts/movement/routine_actor.gd`, `creature_actor.gd` |
| Tests | `game/tests/test_village_greybox.gd`, `tests/greybox/test_build_village.py` |
| Captures | `tools/godot/capture_village.gd`, `capture_village_clip.gd` |
| Phone app | `PROFILE=android_village tools/android/build_apk.sh`, `tools/android/Install-Village.bat` |

## Not done here (on purpose)

- No painting, tileset or scenery production. Labels on blocks are for orientation only.
- Routines stay in a trial file. They move into the map schema with validator checks after Matt plays the layout (plan, engine work 2).
- No story content: the required contacts say a placeholder line. The real conversations, the home interior and save points stay in the first-slice story maps, which are unchanged.
- All Spanish is draft: short greetings and work talk only, listed in `vgb.dlg.voces` for review.
- No true height: the roofs are a raised area with stairs up and a drop down.
