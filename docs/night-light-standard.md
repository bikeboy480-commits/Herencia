# Night light standard (D-073)

One look for every lit window, lamp and candle in the game. Matt, 2026-12-21, on ragged glowing windows on the church terrace: "We need a cohesive, uniform standard".

## The rules

1. **No source, no light.** Every glow comes from something you can point at: a window, an open shop front, an open door, a lantern, a bulb over a door, a candle. Closed shutters stay dark.
2. **Light stays inside its opening.** A lit window is the glass and nothing else: whole panes, clean edges, dark bars. The frame, the sill and the flowers in front are never lit pixels.
3. **One set of lamp colours.** Warm white glass with an amber edge. No lime, no orange doors, no second lamp colour. A window is brighter than a lit room, and a lit room is brighter than its floor.
4. **Soft light is faint and smooth.** A tight halo on the wall round the opening and a wide, weaker one. Shop fronts and open doors also spill onto the ground in front of them.
5. **Small things make small points of light.** A candle glows at its flame, not its wax. A door gets one small bulb above it, not a lit door.
6. **Electric light is steady.** Only candle flames move, slowly and a little (about 5%).
7. **What stands in front stays in front.** People, plants and houses cover the light behind them. A house that turns see-through takes its lights with it.
8. **Rooms** (cafe, shops, church) use soft lamp pools only, no glow layer.

Every lamp and every business lights up at night (Matt, 2026-12-18).

## How to light something

List the source; never paint a glow. `tools/art/night_kit.py` draws all of it the same way everywhere.

| Section | Where its sources are listed |
|---|---|
| Arrival, church terrace, climbing lane, grotto, riverside west, square | `art/painted/<name>/night.json`, section pixels (square street lamps come from `props.json`) |
| Main street, market | the piece's own `night` list in `art/painted/<name>/pieces.json`, local to the piece image, so the light moves with it in the Placer |

| Kind | Use for | Lit shape | Engine light (radius, strength) |
|---|---|---|---|
| `window` | glass at home; `panes` [across, down] or `grille` | whole panes | none, halo only |
| `shop` | open shop front | its own painted goods in lamp light | 90, 0.9 |
| `room` | dim space seen into (belfry) | the same, dimmer | none |
| `open` | open doorway | even bands, light at the top | 64, 0.8 |
| `tracery` | rose window | glass between the stone | none |
| `tube` | shop tube light | thin bar | none |
| `bulb` | over a door | 3 px fixture | 60, 0.8 |
| `candles` | flames only | 1 x 3 px each | 48, 0.7, flickers |
| `post` / `wall` / `low` | street lamp / wall lantern / pier or stair lantern | its glass | 140, 0.95 / 90, 1.0 / 70, 0.8 |
| `flood` | sports floodlight on a tall pole; `aim` is the ground it lights; leave `rect` out when it is seen from behind | its glass | 170, 0.8 |

`rect` is the opening itself, inside its frame. Exact colours, halo strengths and options are the constants at the top of `night_kit.py`; change them there and rebuild, never per section. Relight without a full rebuild: `python tools/art/night_kit.py <section>`.

## Checks

The validator reads every `night_glow` layer:

| Code | Catches |
|---|---|
| `E_GLOW_HALF` | pixels neither lit nor soft: a semi-transparent mask |
| `E_GLOW_STRAY` | lit specks under 3 px |
| `E_GLOW_RAGGED` | lit shapes with comb-like or broken edges |
| `E_GLOW_PATCHY` | hard jumps in the soft light |

They catch bad masks, not bad placement. Look at the section at night as well: `tools/godot/capture_new_areas_night.gd` takes every area and room. 17 of the 19 layers in the game before this standard failed.
