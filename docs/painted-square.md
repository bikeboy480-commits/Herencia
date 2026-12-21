# Painted square: the main village square at final quality

Vertical slice (Matt, 2026-12-11): take the main village square to final painted quality in the game, prove it on the Pixel 9, then move outward. Rules: `docs/painted-area-standard.md` (approved). Village palette: `docs/painted/village-palette.png` (62 colours, approved). Layout and life: `docs/painted/square-recipe.md` (approved sketch v7).

## Steps
1. Still of one screen. Done: approved at the larger scale (doors about person height). The first try at sketch scale was too small ("it all gets lost").
2. That screen in the game, day and night, on the phone. **Built** (this document).
3. A second painted screen joined beside it; check the seam.
4. The whole square (3x3 screens), crowd and frame rate. **Built** (0.5.0-village, see below).

## Step 2 as built
- Scene: `game/scenes/painted_square/square_screen.tscn`, the main scene of the village app (`dev.herencia.village`, `PROFILE=android_village tools/android/build_apk.sh`). The menu button opens the grey-box village.
- Data (D-055, since step 1 of the workflow): both screens are content in `content/village_greybox/painted/square.json` (walk outline, solids, cutouts, lights, spawn, spots), planned in `content/village_greybox/world_plan/main_village.json` (area, palette, section, join ledger), checked by the validator. Art: `content/village_greybox/assets/painted/square/`. `screen_01.png` is the PixelLab painting (create_image_pro, 688x384, palette locked to the village palette, layout reference `docs/painted/screen-01-layout.png`, 25 generations). `front_*.png` are pieces cut from it that pass in front of people (pole, lamp, stalls). `night_glow.png` lights windows, the shop front and the lamp at night.
- Walking: feet stay inside a free-form outline (the screen's `ground` polygons), not tiles. Villagers on short rounds, two standing at their work; the crowd and the day length are routines content (`content/village_greybox/routines/square.json`, docs/routines.md).
- Day and night loop: 35 s day, 15 s dusk, 45 s night, 15 s dawn. Warm lights at the lamp and shop fronts.
- Readout: frame rate and its low point over five seconds, top left, for the phone test.
- Tests: `game/tests/test_painted_square.gd`. Captures: `tools/godot/capture_square_screen.gd`.

It is a trial scene, not the content format. Painted maps, outlines and front pieces move into the map schema with validator checks once step 3 shows screens can be joined. Built from the painted gorge benchmark (branch `prototype/benchmark-greybox`), which stays unmerged.

## Phone test 1 (Matt, Pixel 9, 0.2.0-village)
- 61 fps, low 60, at night with six villagers. "It looks REALLY good."
- Fixed in 0.2.1: people slid without stepping (each person's own idle step reset the walk every frame); wires drew under people while the pole drew over them (wires and papel picado are now an overhead layer, poles are cut out pixel-exact and sort at their real base); the walk boundary stopped short of the walls (now the house fronts, with pots and post bases as solid spots); you could walk behind the shopkeeper (people are now solid to the player).

## Step 3 as built: screen 2 joined
- `screen_02.png` sits 656 px east of screen 1 (world 1344x384). Painted with create_image_pro (688x384, village palette, layout from the square sketch east of screen 1, screen 1 as style image; 25 generations).
- The raw painting did not line up with screen 1 (sidewalk lower, cooler cobbles). The join was fixed by: copying screen 1's last 32 px into screen 2's first 32 px (the shared strip), repainting the next 64 px with PixelLab `inpaint_image` in two 128x256 halves (10 generations each; it painted a small side alley there), snapping to the palette, and mapping screen 2's grey stone ramp onto screen 1's warm stone ramp.
- Per-screen layers: `s2_front_posts.png`, `s2_front_bench.png`, `s2_front_rod.png` (sort with people), `s2_overhead.png` (papel picado strings over people), `s2_night_glow.png`. Two walk outlines that overlap across the join; feet may be in either.
- Three more villagers walk screen 2, one crosses the join. Test: `test_player_walks_across_the_join_into_screen_two`.
- Tooling note: the cloud sandbox cannot upload to PixelLab, so images go as inline base64, which fails above about 5k characters. Inpaint is limited to 256 px a side on this plan. Keep seam patches small (128x256, 24 colours).
- Known: the papel picado string in screen 1 ends at the join; the church steps are not walkable yet.

## Step 4 as built: the whole square (0.5.0-village)
- Approved by Matt as square v22 (2026-12-13). One section canvas, 2000x1088, in `art/painted/square/`: `ground.png`, `overhead.png`, `night.json` (light sources, [night-light-standard.md](night-light-standard.md)), `walk.png` (where feet go, 4 px grid), `cutouts/` (masks of painted poles, posts and a roof edge), `props.json` (78 placed props with owner, purpose and anchor).
- `python tools/art/build_square.py` cuts the nine 688x384 screens (step 656x352) into `content/village_greybox/assets/painted/square/`, turns the walk mask into rectangles per screen, prop footprints into solids, lamps into lights, and writes `painted/square.json` plus the section's screens and 12 joins in the world plan. Every screen is a crop of one canvas, so seams are pixel identical and walk outlines agree on every join (validator: E_SEAM_PIXELS, E_JOIN_WALK). Edit the props, then rerun the script. The canvas layers themselves are rebuilt from sources in herencia-content `art-src/main_village/square/` (`rebuild.py --engine ../herencia`, `--check` proves an exact match); the crowd is planned there by `plan_crowd.py`.
- Props are drawn by the scene from the painted file's `props` list (bottom centre of the art at `at`), depth sorted with the people. Library pieces live in `content/village_greybox/assets/painted/props/`, snapped to the village palette.
- Garden trees stand in the planting beds inside the hedges (anchor `bed`); beds and hedges are not walkable.
- Crowd: 25 people (11 vendors at their stalls and carts, 14 walkers), routes planned on the walk mask so no straight walk crosses blocked ground.
- Feet are tested against a bitmap of the outline (one lookup), not polygon by polygon.

## Known limits
- A few stray pixels in the painting still need hand clean-up.
- No normal map yet, so lamps light the ground evenly rather than shaping the walls.
- Signs: the game writes the text on blank painted signs (D-058, `docs/painted/signs.md`). Screen 1 carries two test-only placeholder signs until the real wording is approved.
