# Benchmark: a wild path into a market village at dusk

Status: approved by Matt 2026-12-11. Stage 1 (grey-box) is built and waiting for his first playtest.

One short playable journey, from a wild path into a village, that shows how good Herencia can look and feel, and what that costs to make. It is an invented test village, not the canonical one, so it contains no spoilers. New map art waits until this passes.

**The feeling:** every part of the world is inhabited. Wherever you are, something was going on before you arrived and carries on after you leave. The village is one test of that, and the wild path is the other. Neither is the star.

Inhabited does not always mean crowded. A quiet place can show it through animals, tracks, a smoking campfire, a mended fence or a distant bell.

**References:** Eastward for dense, lived-in places. Sea of Stars for light, height and movement. Rain World for creatures with their own lives.

## The wild path

About two screens long, with few or no people. Three heights, joined by stairs, vines and one-way drops, give three ways to the village: a ridge, a middle shelf and the valley floor.

- **Creatures with business of their own.** Birds lift off as you approach. Something grazes and keeps its distance. Something else is hunting it.
- **Signs of people.** A campfire still smoking, a repaired footbridge, a shrine with fresh flowers, cart tracks heading downhill.
- **One person passing through**, such as a forager filling a basket, who later turns up in the market selling what they picked.
- **Depth.** The path winds above a misty valley, and you see the village lights before you reach them.
- **One detour that pays off**, found by following tracks.

## The village

About three screens wide and three high, on three connected levels. You walk through it, not around it.

| Level | What is there |
|---|---|
| Lower: the road in | Stone steps, a washing place by the water, carts, the first sounds and lights of the market above |
| Middle: the square | Market stalls in rows, a well, a bakery and a general store with open fronts, a narrow alley behind the buildings |
| Upper: the rooftops and ledge | Balconies, laundry lines, a lookout over a misty valley, a cliff path |

- The road passes between stalls and under an arch or awning, so things cross in front of you as well as behind.
- You can enter one building, the bakery.
- From the square you can see the upper ledge, but not how to reach it.

## The people in the village

12 to 15 villagers, each with a reason to be there. Most are busy and have one short line or none. Four or five have a real conversation.

| Who | What they are doing |
|---|---|
| Baker | Carries trays from the oven to the counter |
| Two stallholders | Call out to passers-by, restock, argue about price with a customer |
| Shoppers | Move between stalls, stop, look, move on |
| Children | Chase each other through the square and around you |
| Older neighbours | Play a board game on a bench and comment on what they see |
| Lamplighter | Walks the square as it gets dark, and the lamps come on behind them |

## The creatures in the village

- **In the village:** a small scavenger works the market edge. It waits for dropped food, grabs it and runs for the alley. It avoids people, including you.
- **On the ledge:** a shy creature comes out at dusk to feed, then goes home. You find tracks and chewed plants first. Come close while moving and it hides. Stand still and it carries on (the game has one walking speed, no running).

Neither stands still waiting to be talked to.

## The discovery

1. You notice the ledge from the square.
2. Two neighbours mention, in Spanish, how the cats get up there: behind the bakery.
3. A worn sign in the alley confirms it.
4. You climb up, reach the view, and catch the creature in its routine.

The way up is never locked, so a curious player can find it without the clue. Understanding the Spanish gets you there sooner.

## What has to be built

| Needed | Today |
|---|---|
| Buildings and large props | Supported, up to 256x256 pixels each |
| Passing behind and under things | Supported |
| Animated props such as flags, fire and water | Supported |
| People and creatures with routines | Not supported. Maps place each character on one tile; the only walker is an art-review tool that follows a fixed square and passes through walls |
| Height, stairs and ledges | Prototype in the benchmark: levels are drawn, and joined by stairs, vines and hops. No true height, so paths cannot cross over each other |
| Lamps, dusk colors and glow | Not supported |
| Mist, distant valley, falling leaves, smoke | Not supported |
| Ground shadows under characters | Planned in the art contract, not built |
| Market sound that changes as you move | Not checked yet |

## Build order

1. **Grey-box.** Plain shapes, real walking, real routines, for both the path and the village. Is it fun to walk through with no art, and does the quiet part feel as alive as the busy part? Fix the layout here, where changes are cheap.
2. **Two finished corners**, about one screen each: the bakery front with two stalls and four people, and a stretch of the wild path with its creatures. Both with full lighting. Matt compares them with the references.
3. **The whole journey.** Only after both corners are approved.
4. **A small contrasting place**, such as a misty wetland or a cave, to test variety and how much can be reused.

Steps 2 and 3 get up to three feedback rounds each. If the corners still do not excite Matt after three, the approach changes before anything else is made.

## Stage 1 feedback

**Round 1 (Matt, 2026-12-11):** "Massive improvement", feels "occupied", night and the street lamps worked. Wanted next: terrain that is varied and navigable.

**Round 2 (built):** the wild stretch is rebuilt as a ridge, a shelf and a valley floor with a gorge, a waterfall, a cave, stepping stones, a ford to a sandbank and tall grass. Vines climb both ways, drops go down only, and ground changes walking speed. There is no jump button: pushing against a drop or a gap between stones hops it. The upper ledge also has a drop back to the alley.

## Stage 2 trial: one painted screen (2026-12-11)

Question: can we reach the look of the references at all? Result: the gorge, `game/scenes/benchmark/gorge.tscn`, approved by Matt the same day: "THATS what were talking about!!!" It shows the quality we can reach, not a style every area must copy. Matt: "We can still have Game Standards, and then define palettes and rules for each area." He also said seeing art does not spoil anything for him.

- **Method that worked:** draw our own layout as flat shapes, then PixelLab `create_image_pro` at 688x384 with that layout as a labelled reference ("layout and composition only"). It kept every area in place. 25 generations, first try. A `create_image_pixen` draft from words alone cost 1 and was also strong.
- **No screenshots of other games were uploaded.** They are for comparison only.
- **Made into a place:** a free-form outline for the feet instead of tiles, near rope and posts cut from the painting so they pass in front, water moved by a shader, mist, and a normal map (0.2 generations) so a lantern lights the rock at night.
- **Cost:** 26.2 generations.
- **Known limits:** it breaks three current art rules (48 colors, 32-pixel tiles, one atlas). The sunset glow on the water is painted in, so it stays at night. Joining several paintings into one larger area is not tested.

## Stage 1 as built

- Map, blocks and creature shapes: `tools/benchmark/build_greybox.py` writes the generated parts of the pack `content/benchmark_01` (public, noncanonical).
- Scene: `game/scenes/benchmark/`. Everyone's routines and the evening's timing are in `routines.json` there. It is a prototype file, not the content format; it moves into the map schema once the scene is approved.
- Behavior: `game/scripts/movement/routine_actor.gd` (people) and `creature_actor.gd` (animals).
- Tests: `game/tests/test_benchmark.gd` runs ten minutes of village life and walks the route.
- Phone app: `PROFILE=android_benchmark tools/android/build_apk.sh`, package `dev.herencia.benchmark`, installs beside the test app.
- The evening lasts five minutes, then stays at night. Progress is not kept between visits.
- All Spanish is draft and needs review.

## How we judge it

Matt plays it on the Pixel 9 and answers:

1. Did every part feel inhabited, the quiet path as much as the village?
2. Did you want to see what was around the corner?
3. Did anyone, or anything, look like they were just standing there?
4. Put a screenshot beside the references. Does it belong?
5. Would you spend a year making more of this?

Question 5 decides it. Technical bar: smooth on the Pixel 9 (target 60 frames per second), with text and paths easy to read in the dark.

We also record time, art credits used, pieces thrown away and Matt's review time. Those numbers set the size of the real game.
