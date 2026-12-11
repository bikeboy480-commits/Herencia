# Painted square: the main village square at final quality

Vertical slice (Matt, 2026-12-11): take the main village square to final painted quality in the game, prove it on the Pixel 9, then move outward. Rules: `docs/painted-area-standard.md` (approved). Village palette: `docs/painted/village-palette.png` (62 colours, approved). Layout and life: `docs/painted/square-recipe.md` (approved sketch v7).

## Steps
1. Still of one screen. Done: approved at the larger scale (doors about person height). The first try at sketch scale was too small ("it all gets lost").
2. That screen in the game, day and night, on the phone. **Built** (this document).
3. A second painted screen joined beside it; check the seam.
4. The whole square (about 3x3 screens), crowd and frame rate.

## Step 2 as built
- Scene: `game/scenes/painted_square/square_screen.tscn`, the main scene of the village app (`dev.herencia.village`, `PROFILE=android_village tools/android/build_apk.sh`). The menu button opens the grey-box village.
- Art: `game/assets/painted_square/`. `screen_01.png` is the PixelLab painting (create_image_pro, 688x384, palette locked to the village palette, layout reference `docs/painted/screen-01-layout.png`, 25 generations). `front_*.png` are pieces cut from it that pass in front of people (pole, lamp, stalls). `night_glow.png` lights windows, the shop front and the lamp at night.
- Walking: feet stay inside a free-form outline (`GROUND`), not tiles. Six villagers on short rounds, two standing at their work.
- Day and night loop: 35 s day, 15 s dusk, 45 s night, 15 s dawn. Warm lights at the lamp and shop fronts.
- Readout: frame rate and its low point over five seconds, top left, for the phone test.
- Tests: `game/tests/test_painted_square.gd`. Captures: `tools/godot/capture_square_screen.gd`.

It is a trial scene, not the content format. Painted maps, outlines and front pieces move into the map schema with validator checks once step 3 shows screens can be joined. Built from the painted gorge benchmark (branch `prototype/benchmark-greybox`), which stays unmerged.

## Phone test 1 (Matt, Pixel 9, 0.2.0-village)
- 61 fps, low 60, at night with six villagers. "It looks REALLY good."
- Fixed in 0.2.1: people slid without stepping (each person's own idle step reset the walk every frame); wires drew under people while the pole drew over them (wires and papel picado are now an overhead layer, poles are cut out pixel-exact and sort at their real base); the walk boundary stopped short of the walls (now the house fronts, with pots and post bases as solid spots); you could walk behind the shopkeeper (people are now solid to the player).

## Known limits
- A few stray pixels in the painting still need hand clean-up.
- No normal map yet, so lamps light the ground evenly rather than shaping the walls.
- Signs are blank; the game will draw real Spanish on them later.
