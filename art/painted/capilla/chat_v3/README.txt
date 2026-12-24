Capilla v3 | 208 x 312 native pixels

Draw capilla_background.png at (0,0). It includes the entire unlit floor and runner.
Draw capilla_sunlight.png at (0,0) using normal alpha blending below all props. Fade opacity from 1 in daylight to 0 at night. The overlay contains the lit pixel colours.
Place the seven props using placements.json. All coordinates are top left, native pixels. Each pew now measures 68 x 31. The feet are unchanged, so retain the old collision footprints. The door and center aisle span x 84 through 123 inclusive.
