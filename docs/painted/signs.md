# Sign text on painted screens (D-058)

Painted screens leave shop, cafe, stop and notice boards blank. The engine writes the Spanish on
them from content data, so the words can change without repainting and every sign uses the same
pixel font at the same scale.

## Authoring a sign

Add an entry to the screen's `signs` in `painted/*.json` (schema `schemas/painted.schema.json`) and
put the text in the pack's string tables, Spanish in `es-MX.json`, its English meaning in `en.json`.

```json
{"id": "sign_tienda", "rect": {"x": 226, "y": 48, "w": 140, "h": 19},
 "text": "vil.str.sign_tienda", "ink": "#7a1e22", "surface": ["#ddcdb7"],
 "scale": 2, "case": "upper", "read_at": [316, 222]}
```

| Field | Meaning |
|---|---|
| `id` | Local ID, unique in the screen (shares the namespace of spawns, spots and exits). |
| `rect` | Safe text area on the blank face, screen pixels. Every letter pixel, accents and descenders included, must fall inside it. |
| `text` | String key. Shown in Spanish always: a sign is part of the place, so neither the tester English switch (D-050) nor the menu language (D-051) changes it. A line break in the string starts a new line; lines never wrap on their own. |
| `ink` | Letter colour, a colour of the screen's palette. |
| `surface` | Colours of the blank face (up to 4). A letter pixel shows only where the painting has one of them, so a wire, vine or awning painted across the board stays in front of the words. Omit to draw over everything. |
| `scale` | 1 = 11 px font, 2 = 22 px font. Nothing in between, so letters stay pixel-crisp. |
| `align` | `left`, `center` (default) or `right`, per line. |
| `case` | `as_is` (default) or `upper`. Upper case keeps accents (CAFÉ, PANADERÍA). |
| `read_at` | Optional feet position on open ground. Standing within 28 px of it, E (or the talk button) opens the sign up close in the readable view with the D-039 English toggle. Leave it out for scenery-only signs. |

## Font and fit

Departure Mono (the game's UI font), monospaced.

| Scale | Letter width | Capitals | Accent above capitals | Descender | Line pitch |
|---|---|---|---|---|---|
| 1 | 7 px | 8 px | 3 px | 3 px | 14 px |
| 2 | 14 px | 16 px | 6 px | 6 px | 28 px |

Characters per line = rect width / letter width. The block of capitals is centred vertically in the
rect, so a one-line sign needs a rect about capitals + 2 x accent tall when the text has accents
(scale 1: 14 px, scale 2: 28 px); text without accents or descenders fits in less. Check a sign
before wiring it: `python tools/sign_preview.py <pack> <screen id> out.png --rects --zoom 3` draws the
text exactly as the game does and says whether each sign fits. The validator runs the same layout.

All Spanish letters, accents, ñ, ü, ¿ and ¡ have glyphs.

## Validator

`E_SIGN_FIT` (letters outside the rect), `E_SIGN_GLYPH` (a character the font cannot draw),
`E_SIGN_INK` (ink not in the palette), `E_SIGN_SURFACE` (no rect pixel has a surface colour),
`E_SIGN_EMPTY` (blank text), `W_SIGN_HIDDEN` (more than a quarter of the letters fall off the blank
face), plus `E_PAINTED_BOUNDS` for a rect off the screen, `E_PAINTED_BLOCKED` for a `read_at` off
open ground and the usual string checks (`E_STRING_MISSING`, `W_STRING_NO_EN` in canonical packs).
Reports carry IDs and counts, never the sign text.

## In the game

`game/scripts/world/painted_sign.gd` (`PaintedSign`), one node per sign at its screen's origin, drawn
just above the ground painting: people, front pieces and the overhead layer pass in front, and the
night tint darkens the letters like the paint around them.

## Blank faces measured so far

On the engine's current `vgb.screen.square_01` painting (these move if the painting is redone):

| Face | Rect | Surface | Fits |
|---|---|---|---|
| Yellow shop, cream board over the awning | x 226, y 48, w 140, h 19 (a painted wire crosses it) | `#ddcdb7` | 1 line: 10 letters at scale 2 (no accents), or 20 at scale 1 |
| Orange building, lower left, cream band | x 54, y 317, w 140, h 16 | `#ddcdb7` | 1 line: 20 letters at scale 1 |

Both carry test-only placeholder text (`vgb.str.sign_test_*`) until Curriculum's wording is approved
and World confirms what each building is.

## Not yet

- Signs that change with state (open and closed) need conditions; added when a shop has real state.
- Lit signs at night (letters stay as dark as the paint).
- A compact up-close view: reading uses the full readable view for now.
