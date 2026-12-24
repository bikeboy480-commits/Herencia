# Casa Teal interior

Use `casa_teal_background.png` as the 704 × 448 room plate. It includes the finished floor, rug, walls, fixtures and furnishings along the back wall. All game layers are authored on a 352 × 224 logical pixel grid and exported at exact 2× with nearest-neighbor. The composition PNGs are assembly previews.

`placements.json` uses top-left origin and 2× pixel coordinates. Each key is a relative PNG path. The values are `x`, `y`, `width` and `height`. If your scene uses native pixels, divide every value by two and use nearest-neighbor imports.

Stack the background first, then these layers from back to front:

1. `props/living_lamp_table.png`
2. `props/coffee_table.png`
3. `props/living_armchair.png`
4. `props/dining_chair_far.png`
5. `props/dining_chair_left.png`
6. `props/dining_chair_right.png`
7. `props/dining_table.png`
8. `props/dining_chair_near.png`
9. `props/monstera.png`
10. `props/blanket_basket.png`

The entrance spans x = 464 to 539 at 2× (x = 232 to 269 at 1×) at the bottom of the room. The back-wall face spans y = 16 to 195 at 2× (90 px tall at 1×). The furnishings leave an open route into the middle and around the front of the dining set. Assign player occlusion and collision at each object's floor contact in Godot and verify during integration.

The fruit bowl, flowers, books and lamp travel with their tables. Each dining chair is a separate, complete sprite. The room uses no overhead layer. The source painting and generated pixel master are supplied separately from these engine layers.

The engine D-063 edge checker reported 12 passing 2× images, including the ten props, plate and reference composite. The package also passed a geometry, alpha, palette and exact composite reconstruction check.
