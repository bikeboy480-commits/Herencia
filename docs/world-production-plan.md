# World production plan

Status: approved by Matt, 2026-12-11 ("I like the plan"). Spoiler-safe: no plot or place names.

The benchmark (`docs/benchmark-scene.md`) showed that a grey-box can feel lived in and that one painted screen can reach the look Matt wants. This plan turns that into how we build the real game, starting with one area.

## Decisions (Matt, 2026-12-11)

- **First area: the main village**, including the road that leads into it. The US opening comes second.
- **Two layers of rules:** "We can still have Game Standards, and then define palettes and rules for each area." The painted gorge is proof of quality, not a required style.
- **Seeing art is not a spoiler:** "I dont mind seeing art at all, that doesnt 'spoil' anything for me."
- **Time:** he is willing to spend a year if he loves the result, and does not want to rush something boring.

Region count, map count and release date stay open until the first area is finished and measured.

## Game standards (the same everywhere)

| Topic | Standard |
|---|---|
| Screen | 640x360, whole-number scaling, whole-pixel movement |
| Characters | 48x64 frames, 40 to 48 pixels tall, one outline and shading style for the whole cast |
| Camera angle | High three-quarter view, the same in every painting |
| Reading the ground | Walkable, climbable, hoppable and blocked look different at a glance, without labels |
| Movement | No jump button. Stairs, vines, one-way drops and stepping stones behave the same everywhere |
| Light | Paintings use soft, even light where the time of day changes. Strong light comes from the engine |
| Life | Everyone is doing something. Creatures belong to their spot. No place is empty for more than about 5 seconds of walking |
| Exploration | You can always see somewhere you cannot reach yet, and every detour pays off |
| Spanish | Understanding what you hear or read helps you find your way. It never locks the main path |
| Phone | Smooth on the Pixel 9 (target 60 frames per second) and readable in daylight |

## Area sheet (one per area)

1. **Mood** in one sentence, and how it contrasts with its neighbours
2. **Palette**: main, accent and night colors. The shared 48 colors stay for characters, not for scenery
3. **Light and weather**, and what changes through the day
4. **Materials**: ground, rock, walls, roofs, wood
5. **Plants and landforms**
6. **Buildings and objects** people use here
7. **Who lives here**, people and animals, and what they are busy with
8. **Sound**
9. **Ways to move** and the secrets worth finding
10. **One sample picture**, approved by Matt, that the rest of the area must match

## How an area is made

| Step | Result | Gate |
|---|---|---|
| 1. Area sheet | The sheet above, checked against canon by Headquarters | Matt approves the sample picture |
| 2. Grey-box | The whole area in plain shapes, with people and animals living in it | Matt plays it: is it fun and alive? |
| 3. Painted corner | One finished part, about two joined screens | Matt plays it. Seams, crowds and phone speed are checked |
| 4. Painting | The rest of the area | Matches the sample |
| 5. Life and language | Final routines, dialogue, reviewed Spanish, sound | Playtest on the phone |

Nothing visual counts as done without a capture, and a GIF or clip if it moves. Untested things are reported as "not tested".

## The main village

Estimates are guesses until step 3. They assume quick feedback.

| Step | What we learn | Estimate |
|---|---|---|
| 1. Area sheet and two or three sample pictures | What this village looks like, and nowhere else does | 2 to 4 days |
| 2. Grey-box of the village and its road | Layout, size, routes, height inside the village | 1 to 2 weeks |
| 3. Painted corner: market stalls and one shop front | Can painted screens join? Can people walk behind and between painted things? Does it run well? | 1 to 2 weeks |
| 4. Paint the rest | The real cost of an area | 2 to 3 weeks |
| 5. Life and language | | 1 to 2 weeks |

**If screens cannot join without visible seams,** we place natural breaks between them: gates, bends, stairs, tunnels.

**If painted crowds do not work,** buildings and stalls become separate pieces on a painted ground.

After step 5 we know the cost of one area. Then we set the number of regions and the schedule.

## Engine work

Done alongside steps 1 to 3, each with tests, in the shared engine instead of the prototype.

1. **Painted maps.** A map can be one or more paintings with free-form ground, pieces that pass in front, and moving water. Square-tile maps keep working until they are replaced.
2. **Routines and creatures** move from the prototype file into map content, with validator checks.
3. **Moving across the land**: climbing, hopping, wading, and ground that slows you.
4. **Light and time of day**, lamps, mist and shadows.
5. **Speech above heads**, using the same reviewed text as dialogue.
6. **Art rules** in `docs/art-asset-contract.md`: scenery is freed from the 48-color palette, the 32-pixel grid and the one-tileset limit. Character rules stay.
7. **A true height system** (walking over and under the same bridge) only if the village layout needs it.

## What already exists

- **Dialogue, quests, encounters, saves and the language systems stay as they are.** They do not depend on how the land is drawn.
- **The four first-slice maps** keep their story, dialogue and connections. Their places are rebuilt when their area comes up.
- **Work under way** on dialogue and wiring (Batch 05) can finish. New map layouts and scenery should not start.

## Not known yet

- Whether painted screens join cleanly
- Whether a busy painted village works
- How smoothly the painted screen runs on the Pixel 9
- What one finished area costs in weeks, PixelLab generations and Matt's review time
