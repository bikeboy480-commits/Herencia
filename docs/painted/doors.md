# Doors and exits on painted sections (D-062)

Painted sections link to each other through screen `exits`. A door on a building is described in
the screen's building ledger, so its state lives with the measured door rect. Exits are the
gameplay part (where you go), doors are the picture part (what the door looks like and why it is
shut). Interiors are ordinary painted sections, usually one screen.

## Exits

`screens[].exits[]`: `{id, rect, to, spawn, one_way?}`.

- `rect`: screen pixels, on open ground at the door's foot (or at a street edge).
- `to`: a painted screen id. The engine loads that screen's section. Exits to tile maps are
  accepted by the schema but not joined to painted sections yet; the engine ignores them.
- `spawn`: a spawn id on the target screen. Spawns may set `facing` (`up`, `down`, `left`,
  `right`; default `down`): face into the room on the way in, out to the street on the way out.
- `one_way`: no way back is expected. Otherwise the target section must have an exit back.

In the game: the feet enter the rect, the screen fades to black (0.25 s), the target section loads
and fades in with the player at the spawn. An exit does not fire until the feet have been outside
every exit rect once, so arriving on or next to a door never sends you straight back. The time of
day carries over. A room without its own crowd keeps the street's clock.

## Small rooms

A section smaller than the 640x360 view is centred by the camera on a dark backdrop (`#1b1725`).
Interiors use the same cutaway 3/4 view and scale as the street: 26 px per metre, people 45 px tall,
one storey 90 px. Back walls stand up as wall faces; side and front walls show only their tops; the
front wall has a gap at the street door.

## Room view

Rooms (screens tagged `interior`) are drawn closer than the street and their walls sink into soft
shade, so a room does not sit as a small box on an empty screen (Matt, 2026-12-17).

- Zoom: `indoor_zoom` in `square_screen.gd`: 2x (Matt picked it over 4/3, 2026-12-17; rooms scroll as you walk). Any zoom is rounded so a world pixel covers a
  whole number of screen pixels at the window's integer scale (`room_zoom`; 4/3 would be 4 screen px per world px
  on a phone at 3x, 3 on a PC at 2x). A zoom that is not whole switches the window to canvas items
  stretch while in the room; the street and every other scene use the plain viewport stretch.
  The camera frames in world pixels (`world_view` = viewport / zoom), and conversation framing
  divides the dialogue panel line by the zoom, so speakers still clear the panel.
- Soft walls: one rectangle (`room_edge.gdshader`, z 30, over the room, its overhead layer and the
  people) is solid backdrop `#0c0a0f` outside the room and fades in over the walls, per world pixel:
  22 px from the sides and back, 10 px from the front wall so the door stays clear.
- Rooms taller or wider than the zoomed view scroll with the player, like the street.
- Screenshots: `tools/godot/capture_room_view.gd` (phone size 2400x1080, before and after).

## Views

At 2x a room's follow camera never reaches the top of a tall back wall (the church's stands 240 px, the
view is 180 px tall). A screen may list `views` (D-075): `{id, area, show}`, both screen pixel rects.
While the player's feet are in `area` the camera eases (1.1 s) back to a fixed framing of `show`, at the
closest whole zoom that fits it; when they leave (10 px past the line) it eases back to following.

- `show` is at most 640x360, inside the screen, and holds all open ground in `area`, so the player
  never leaves the picture. Wider phones see more on each side.
- At rest the zoom is whole, so pixels stay even. Conversations are framed from the settled view.
- A view that reaches the top of the room drops the soft shade on the back wall there.
- Church: `altar_wall`, from the front of the pews to the altar. Clip: `tools/godot/capture_church_view.gd`.

## Door states

`screens[].buildings[].doors[]` items are either a plain pixel rect (the door stays shut) or:

| Field | Use |
|---|---|
| `rect` | Door rect including the frame, measured from the painting (size table checks apply) |
| `state` | `open`, `closed_sign`, `shut`, `candidate` (undecided; plays as shut) |
| `interior` | `store`, `fonda`, `cafe`, `market`, `pharmacy`, `post`, `papeleria`, `home`, `church`, `other`. Required when open |
| `exit` | Id of the screen exit at the door's foot. Required when open, not allowed otherwise |
| `sign` | Id of a screen sign on the door. Required for `closed_sign` |
| `open_image` | Optional door-rect sized picture of the open doorway, drawn over the painting while open |

A closed door's sign is an ordinary screen sign (D-058, `docs/painted/signs.md`) with `read_at`,
so the player can read it up close with English help. It may set `board: {fill, edge}`: the engine
then draws a small card (the rect grown by 2 px, 1 px edge) behind the text instead of writing on a
painted blank face. Sign wording follows Curriculum's register; signs must be true in the game.

## Validator

| Code | Meaning |
|---|---|
| E_DOOR_STATE | Open door without `interior` or `exit`; a door that is not open names an exit; `closed_sign` without `sign` |
| E_DOOR_EXIT | The door's exit rect is more than 16 px from the door rect |
| E_DOOR_SIGN | The door's sign is not on the door, or has no `read_at` |
| E_DOOR_IMAGE | `open_image` is not the size of the door rect |
| E_EXIT_RETURN | No exit of the target section leads back (mark `one_way` if meant) |
| E_SIGN_BOARD | Board colour outside the palette, or a board sign that also sets `surface` |
| E_VIEW_SIZE | A view's `show` is larger than the 640x360 game view |
| E_VIEW_FEET | A view's `area` has no open ground, or `show` leaves some of it out of the picture |
| E_LOCAL_MISSING | Door `exit` or `sign` not defined on the screen |
| E_PAINTED_BOUNDS | Exit rect, view rect, or a sign board, outside the screen |

Existing checks still apply: target screen and spawn exist, spawn and exit on open ground, exits
and spawns reachable inside their section.

## Test interior

`vgb.section.test_store` (test only): a 320x240 grey-box shop reached through the open doorway of
the turquoise shop on the north side of the square (square screen 2, exit `to_store`). Its back door
is `closed_sign` with a test "Privado" card. Built by `tools/greybox/build_test_interior.py`.
Screenshots: `xvfb-run godot --path game --rendering-driver opengl3 --script
res://../tools/godot/capture_doors.gd -- <out_dir>`.

## Variety rules for interiors (Matt, 2026-12-14)

Matt found the first three rooms too alike (one box, back wall, counter across). Every interior
plan now changes at least three of these from the rooms before it, and the plan says which:

1. **Footprint:** box, deep and narrow, wide and shallow, L, stepped back wall, two rooms.
2. **Entry:** front centre, front side, corner, through another room or a patio.
3. **Where the exchange happens:** counter across, counter along the side, island, window
   hatch, table service, standing at a stall inside.
4. **Depth layers:** a nearer and a farther wall face, a step or platform, a doorway glimpse of
   another space (patio, kitchen, home), an open-air part.
5. **Overhead:** hanging goods, beams, a fan, a bulb, papel picado, plants; something you walk under.
6. **Floor and walls:** a material and colour scheme no neighbour interior uses.
7. **Life:** one thing that says who lives or works here (a bench for a neighbour, a radio, a
   family doorway, a pet bed, a calendar), never only stock.

Interiors may be bigger inside than outside (Matt, 2026-12-14).

## Café grey-box (gate 1 plan)

`vgb.section.cafe` (sandbox): the portal café, 352x272, entered through the middle arch of the east
portal on the square (screen 6, exit `to_cafe`). Bar with espresso machine and pastry case as a
cutout so the barista stands behind it, blank menu board for Curriculum's wording, staff door
`closed_sign` ("Solo personal", test text), v2 open-air patio with a fountain at the back right, five tables, a window bench, and a
crowd of three (`routines/cafe.json`). Built by `tools/greybox/build_cafe_interior.py`; screenshots
by `tools/godot/capture_cafe.gd`. The portal itself is not in the building ledger: its arcade face is
65 px tall, lower than a storey, so it needs an arcade rule before its arch can carry a door state.

## Grocery grey-box (gate 1 plan)

`vgb.section.grocery` (sandbox): the tienda de abarrotes behind the blue shop `ms.c_e1` of the
main street row (content PR 68 plan v3), v2 240x320: a deep, narrow tiendita in the front room of
a family house. Stepped back wall (curtained doorway to the family patio far back, stock shelves on
the nearer face), counter running front to back with the shopkeeper behind it, goods and chiles
hanging on strings overhead, cement floor with a red border, ice-cream chest, bench by the door. Its street door
is the open doorway of `c1_abarrotes` on main street row C (screen 02, exit `to_grocery`, spawn `from_grocery`);
the way out lands there (it was a `one_way` exit to the square before the main street existed). Built by
`tools/greybox/build_grocery_interior.py`; screenshots by `tools/godot/capture_grocery.gd`.

v3 (2026-12-17, Matt: "double this size", room for produce and dry goods): 352x448, Chat's kit
(background, overhead and 12 floor props, `art/painted/grocery/chat-v2/`) built by
`art/painted/grocery/integrate.py`: the produce run baked into the ground, the magenta-keyed overhead (chiles, snacks,
bulb, clip strings), floor pieces as cutouts. The front-to-back counter is cut in two at x 300 so
shoppers in the aisle draw in front of its glass face and the owner behind it is hidden to the waist. The
counter and islands sit 12 and 8 px left of Chat's spots to leave the owner a strip. Chat's first kit missed
the D-063 edge check (soft, speckled); his redo (chat-v2) passes it except for 6 shades per colour family in the
packed stock, tracked in art/edges/audit.json.

Gate 2 (2026-12-14): the finished painting (ground and overhead, made by ChatGPT from the gate 2
brief, engine PR 85, `docs/painted/grocery/INTEGRATION.md`) replaces the grey-box at the same
paths, same layout, so solids and ground are unchanged. The grey-box script now refuses to
overwrite it without `--force`. One warm light under the bare bulb (`lights`) so the shop stays lit
at night.

## Store hours (D-070)

An exit can keep hours: `"hours": {"open": 7, "close": 21}` in game hours (0 to 24; close before
open runs past midnight) with `"closed_sign": "<sign id>"`, a sign on the same screen with
`read_at` (usually on a `board`). Outside the hours the exit does not fire: walking into it opens
the sign up close once, and the sign is only drawn while the place is closed, so it is always true.
Put hours only on the way in; the way out of a room always works. The game hour comes from the
section clock's `first_hour` (the hour when the looping day starts, default 9). Validator
`E_EXIT_HOURS`. Hours are set per shop as each one is added (Matt, 2026-12-15); the café is open
7:00 to 21:00. Not yet: a door in the building ledger switching between `open` and `closed_sign`
by hours (the portal arch has no ledger door), and opening hours on a sign while open.

Main street shops (2026-12-17): panadería 7-21, farmacia 8-22, tlapalería 9-19 (provisional, Matt
can change them). In `art/painted/main_street/pieces.json` a piece's `door` takes `hours` and
`closed_sign` {`rect` local to the piece, `text`}; `build_main_street.py` writes the exit hours and a
board card (read from the doorstep spawn). Two piece layers follow the hours and the night:

- `closed_image`: the piece as it looks shut (same size). The builder keeps only the pixels that
  differ (the tin shop's shutter) as a cutout with `"while_closed": "<exit id>"`, drawn only while that
  exit is closed (validator E_CUTOUT_CLOSED: the exit must have hours in the same section).
- `night_image` {`image`, `at`}: a lit sign (the farmacia's green cross) as a cutout with
  `"night": true`, drawn as light (added, unshaded) and faded in with the night like window glow.

A board card over a piece people walk behind is moved into the depth-sorted layer at that piece's
base line, so the piece does not hide it. Open-door light spill is baked into the night glow, so it
is not used on doors with hours (it would shine on a closed door). Capture:
`tools/godot/capture_shop_hours.gd` (each door at 12:00, 19:30, 21:30, 2:00).

## Main street shops (gate 1 grey-boxes)

Matt (2026-12-16): open more main street shops, plot or not, for more chances to talk. Three rooms,
each a different kind of exchange, built by `tools/greybox/build_main_street_shops.py` (zero gens;
`--plans DIR` writes labelled plan pictures; screenshots `tools/godot/capture_shops.gd`):

| Room | Street building | Exchange | Spots |
|---|---|---|---|
| `vgb.section.panaderia` 336x256 | `b2_panaderia` (row B west) | self-service: tray and tongs, racks, glass island, pay at the till; bakery behind a half wall | `cajera`, `panadero` |
| `vgb.section.farmacia` 304x224 | `a4_house` (row A east) | everything behind a glass counter; waiting nook, coin scale, consulting-room door | `farmaceutica` |
| `vgb.section.tlapaleria` 288x272 | `t03_tin_shop` (row B west) | shutter-wide front, customer strip, stock behind a long counter: ask or describe | `tlapalero` |

The street side is data on the building piece: `"door": {rect, to, exit, spawn}` in
`art/painted/main_street/pieces.json`; `build_main_street.py` writes the exit at the door's foot and a
`from_<room>` spawn, so the door moves with its building. Spots are left for Curriculum to fill.

Panadería gate 2 (2026-12-17): Chat's dress-up painting as a modular kit (background with the fixed
shelves and oven, eight floor pieces each a full-canvas cutout at its contact base, overhead keyed
from magenta). Matt: a short brief that locks only the floorplan (size, back wall, door, counters,
shopkeeper spots, clear floor) gets richer art than a detailed guide. The grey-box script refuses to
overwrite the painting; `painted/panaderia.json` walk, solids and cutouts are now kept by hand.

## Hillside homes rooms (gate 1 grey-boxes)

Matt (2026-12-22): a few hillside buildings open, "even if nothing happens in them". Three rooms modelled in Blender at the
game camera by `tools/greybox/build_hillside_rooms.py` (`--plans=DIR` saves renders, labelled plans and .blend files;
screenshots `tools/godot/capture_hillside_rooms.gd`). The street doors are exits in `build_hillside_lower.py` and
`build_hillside_upper.py`.

| Room | Building | What differs |
|---|---|---|
| `vgb.section.casa_teal` 352x224 | teal house, lower half | two rooms over a half wall, glimpse of the yard, painted plaster |
| `vgb.section.casa_lamina` 256x216 | tin-roof block house, upper half | everything in one bare block room, wood stove, bed behind a curtain |
| `vgb.section.capilla` 208x312 | chapel, lower half | deep and narrow, aisle between benches, altar at the end |

One quiet person in each, no dialogue yet.

Painted (2026-12-23): all three rooms now use Chat's layered paintings (`art/painted/<room>/`), built by
`tools/art/build_hillside_interiors.py`; the grey-box script refuses to overwrite them. The chapel's sunlight is a separate
`daylight` layer (D-076) that fades out at night. In the two houses the sun is still painted into the floor.

## Not yet

- Autosave on area change (D-023): the painted scenes do not run the save system yet.
- Interior lighting: the night tint applies indoors too.
- Exits between painted sections and tile maps.
