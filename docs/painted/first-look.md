# First-look shots on painted screens (D-065)

A first look is a one-time establishing shot: the first time the player arrives on a screen, a
painting bigger than the view fades in, the view pans slowly across it, and then it blends into the
ordinary game view with the player already standing at the arrival spawn. First use: the church
interior (stained glass and the painted, gilded vault). Any screen may have one. What a shot means
for the story is for Plot/HQ; the engine treats it as pictures only.

## Data

`screens[].first_look`:

| Field | Use |
|---|---|
| `image` | The canvas. Painted at game scale (1 px = 1 game px), opaque, at least 640x360, colours from the screen palette. A different camera than the game view is fine (perspective, looking up) |
| `light` | Optional additive layer the size of the canvas: light shafts, glow. Soft alpha allowed, any colour |
| `light_strength` | 0 to 2, default 1 |
| `light_pulse_s` | Optional: the light breathes slowly (plus or minus 20 %) with this period |
| `path` | 2 to 12 keys `{t, at}`: at `t` seconds the view's top-left is at `at` on the canvas. First key at t 0, times rising. Each leg eases in and out, so every key is a soft stop |
| `fade_in_s` | From black, default 0.6 |
| `blend_out_s` | Cross-blend from the canvas to the game view, default 1.0 |
| `audio` | Optional cue id from `game/config/audio.json`, played as a stinger at the start |

The shot plays on arrival through an exit into that screen, or on opening the section directly
when it is the first screen with a spawn.

## Playing

- The player is held (no walking, no exits) until the shot has blended away.
- A tap, click or key skips: a 0.35 s blend. Taps in the first 0.3 s are ignored, so the tap that
  walked through the door does not skip it.
- Seen shots are recorded per save (SaveSystem section `first_look`: `{"seen": [screen ids]}`), so a
  new game shows them again and a loaded game does not.
- Pans move in whole pixels. Keep pans slow (under 160 px/s); fast pans judder on pixel art.

## Validator

| Code | Meaning |
|---|---|
| E_FIRST_LOOK_SIZE | Canvas smaller than the 640x360 view; light layer not the canvas size |
| E_FIRST_LOOK_BOUNDS | The view at a key reaches past the canvas |
| E_FIRST_LOOK_PATH | First key not at t 0, keys not rising, or the shot is over 20 s |
| W_FIRST_LOOK_LONG | Shot over 12 s |
| W_FIRST_LOOK_FAST | A leg pans faster than 160 px/s |
| W_FIRST_LOOK_CUE | Audio cue not in game/config/audio.json |

The canvas is also checked like a ground painting: opaque (`E_PAINTED_ALPHA`), in the palette
(`E_PAINTED_PALETTE`), no scaled blocks (`W_PAINTED_DENSITY`).

## Making the art

1. Extend the room's 3D blockout with what the game camera never shows (vaults, dome, upper
   windows) and render it from the shot's fixed camera as a perspective guide at canvas size.
2. The painter paints over the guide, keeping its lines; for ChatGPT's image model, 1024x1536 maps
   to a 768x1152 canvas at 0.75.
3. Reduce to the palette at 1x, check edges by eye at 3x, then author the path against the canvas
   and preview it.

## Test shot

`vgb.screen.test_store_01` (test only) has a grey-box shot looking up at the shop's beams and down to
its shelves, with one light shaft (`tools/greybox/build_test_first_look.py`). Screenshots:
`xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_first_look.gd -- <out_dir>`.
