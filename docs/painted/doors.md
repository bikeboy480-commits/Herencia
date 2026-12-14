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
| E_LOCAL_MISSING | Door `exit` or `sign` not defined on the screen |
| E_PAINTED_BOUNDS | Exit rect, or a sign board, outside the screen |

Existing checks still apply: target screen and spawn exist, spawn and exit on open ground, exits
and spawns reachable inside their section.

## Test interior

`vgb.section.test_store` (test only): a 320x240 grey-box shop reached through the open doorway of
the turquoise shop on the north side of the square (square screen 2, exit `to_store`). Its back door
is `closed_sign` with a test "Privado" card. Built by `tools/greybox/build_test_interior.py`.
Screenshots: `xvfb-run godot --path game --rendering-driver opengl3 --script
res://../tools/godot/capture_doors.gd -- <out_dir>`.

## Café grey-box (gate 1 plan)

`vgb.section.cafe` (sandbox): the portal café, 352x272, entered through the middle arch of the east
portal on the square (screen 6, exit `to_cafe`). Bar with espresso machine and pastry case as a
cutout so the barista stands behind it, blank menu board for Curriculum's wording, staff door
`closed_sign` ("Solo personal", test text), restroom door shut, five tables, a window bench, and a
crowd of three (`routines/cafe.json`). Built by `tools/greybox/build_cafe_interior.py`; screenshots
by `tools/godot/capture_cafe.gd`. The portal itself is not in the building ledger: its arcade face is
65 px tall, lower than a storey, so it needs an arcade rule before its arch can carry a door state.

## Grocery grey-box (gate 1 plan)

`vgb.section.grocery` (sandbox): the tienda de abarrotes behind the blue shop `ms.c_e1` of the
main street row (content PR 68 plan v3), 288x240. Counter service: stock on shelves behind the
counter (cutout, base line 160) with the shopkeeper behind it, scale and sweets jar on the counter,
drinks fridge, sacks of beans, rice and sugar, produce crates, water jugs, snack rack, back-room door
shut. Doorway on the left of the front, matching the facade's double door. The main street is not in
the game yet, so its way out is a `one_way` exit to the square for now. Built by
`tools/greybox/build_grocery_interior.py`; screenshots by `tools/godot/capture_grocery.gd`.

## Not yet

- Autosave on area change (D-023): the painted scenes do not run the save system yet.
- Interior lighting: the night tint applies indoors too.
- Signs that change with the time of day (open and closed hours).
- Exits between painted sections and tile maps.
