Orchards and east river walk | v3 | 2x
All PNGs measure 2624 x 1600. Use the top left as (0, 0). Draw ground.png first and the 117 transparent PNGs in stack-order.txt in file order. Use nearest-neighbor display. The reference composition is separate from the stack.

Each orchard tree includes its trunk. Orange 09 is the ladder tree. The four loose orange crates sit to its left. The ahuehuete extends into the school strip and the swing draws last. The west strip is reconstructed by the stack, with its fixed school details separated from the bare ground. Trees and architecture at the outer screen edges stop at the canvas boundary. Concealed surfaces were reconstructed from the painting and an empty terrain pass. Cutout edges and occluded details are approximations.

Use white for candidate player foot positions in walk-mask.png. In stairs-mask.png white marks the four flights, from north to south, at the orange orchard gate, peach orchard lane gate, peach orchard river gate and gravel beach. The existing school steps are scenery in this overlap. Masks are separate from the draw stack. The navigation preview is a review aid only.

Checks completed on the exported images
- An independent paste of all 118 stack entries reproduces the composition exactly.
- Ground is opaque. All object files have alpha and a nonempty bounding box.
- Walkable pixels form one connected region. Four distinct stair regions lie inside it.
- Straight approaches checked through all four flights. Both west paths, the farmhouse, shed, end-house approach and beach are connected.
- Runtime player size, depth sorting and collisions still need testing in the engine.
