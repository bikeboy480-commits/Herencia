# Herencia animal sprite workflow

**Worked examples:** the brown-and-white mother goat, golden kid, and village donkey.  
**Deliverable:** a painted turnaround, painted walk keys, native sprite sheets, a looping review GIF, and a noncanonical Godot review pack.

## 1. Establish the animal and camera

Write a short visual brief before drawing. Specify size beside the protagonist or a known animal, species-defining anatomy, coat markings, and posture. Pick two or three features that will still read at 1×. The mother's floppy ears and hip patch, the kid's upright ears and blaze, and the donkey's long ears and pale muzzle are useful checks.

Record asymmetric markings on the animal's body. For example, the mother's patch is on her right hip. It appears on screen right in her direct rear view and on the exposed flank when she faces east. Track the same feature through both three-quarter views.

Use one slightly elevated camera and rotate the animal in 45-degree increments. Keep the camera, light, physical proportions, and identity fixed. Compare the idle silhouette in the native 640 × 360 viewport with the protagonist and a 32 px tile before committing to scale.

## 2. Paint and check the standing turnaround

Paint one animal eight times in this compass arrangement. Leave the center empty and give each image enough space for the ears, hooves, and tail.

| Northwest | North | Northeast |
| --- | --- | --- |
| Rear three-quarter, head left | Direct rear | Rear three-quarter, head right |
| **West** · Left profile | Empty | **East** · Right profile |
| **Southwest** · Front three-quarter, head left | **South** · Direct front | **Southeast** · Front three-quarter, head right |

Use the painted turnaround to check identity and orientation. Inspect the diagonal views before proceeding. On the first kid sheet, both front diagonals looked right. Correcting the southwest view here gave the motion pass the right reference.

## 3. Paint the walk poses

Use a three-column strip for each facing. Put the standing pose in column 0, step A in column 1, and the opposite step B in column 2. Two directions can share a painted reference plate if the rows and figures have generous gutters.

| Column | Pose | What to inspect |
| --- | --- | --- |
| 0 | Neutral | Natural support stance and a clear reference for the hips, shoulders, and hooves |
| 1 | Step A | One fore hoof advances and the other trails. The hind feet counterstep. |
| 2 | Step B | Opposite phase, with the other fore hoof advancing and the hind feet reversing. |

From the sides, step A and step B should have opposite foreleg silhouettes. In straight-on front and rear views, draw one clearly lifted hoof per step and keep the other near hoof planted. Leave a clear gap below the lifted hoof so it cannot merge with the supporting leg at 1×. Reverse which hoof lifts on step B. Angle the diagonal steps toward or away from the camera as appropriate.

Keep the hips, shoulders, back, and camera registered through the three poses. Ask for a short, grounded walk with a deliberate change of support. Reject a duplicated step or a pose where the legs simply splay. Prototype one profile first when the gait or scale is uncertain.

### Reusable art briefs

**Turnaround** — “Draw the same [animal] at a fixed slightly elevated camera in eight directions arranged as a 3 × 3 compass. NW, N, NE rear views; W, empty, E profiles; SW, S, SE front views. Keep [identifying traits] consistent. Show every ear, hoof, and the tail.”

**Walk keys** — “In this single [facing], paint neutral, step A, and the opposite step B in three aligned columns. Keep the body and camera stable. Show where the support hoof stays planted and which hoof lifts. Match the standing turnaround. No cast shadow in the isolated motion art.”

## 4. Convert to native pixels

Build the native standing sprite first. Translate the silhouette into deliberate pixel clusters and reuse the established cast palette. Keep the body shape, eye, ear, and muzzle readable at actual game size. Preserve the original concept and review board outside the runtime content pack. [Herencia cast palette](https://github.com/bikeboy480-commits/Herencia/blob/main/art/palette/herencia-cast.json)

For each step, crop the painted reference to its silhouette. Sample down to the native grid, make alpha strictly 0 or 255, and map the opaque colors to approved cast ramps. If a generated plate displays a faint colored fringe, inspect its alpha and remove the fringe before sampling. Use nearest-neighbor scaling when enlarging a preview.

Align the step drawings to the native standing torso before joining the legs. The goat work kept the standing head and upper body pixel-for-pixel and used the individually painted legs below the shoulder and hip. Blend the join across a few native rows. Shorten an overextended stride and trace any suspected floating pixels back to their source. Use a stable pivot so changing frames does not slide the body.

**Leg color stays fixed through the loop.** Use the standing sprite's coat, sock, and hoof ramps on the step frames. The far legs alone use the next darker shade in the same ramp. Compare the equivalent leg across all three frames to catch color flicker.

**Finish every frame with a dark, 2 px outline around the full silhouette.** Use dark cast colors and inspect the contour at 1×. Retain intentional gaps between legs and preserve the measured visible height. Keep internal coat markings softer than the silhouette outline. Break up an overly even shoulder stripe with neighboring coat values so it reads as fur.

| Example | Source cell | Anchor | Lowest planted hoof row | Visible height in game |
| --- | --- | --- | --- | --- |
| Adult goat, including the mother | 64 × 64 | [32, 60] | 59 | About 33 px |
| Goat kid, including the golden kid | 64 × 64 | [32, 60] | 59 | About 24 px |
| Village donkey | 80 × 72 | [40, 68] | 67 | 47–54 px |

The anchor is at the pixel edge directly below the planted hoof row. Cell size includes transparent padding. Measure visible height from the top opaque pixel through the planted hoof. The early mother goat and kid source sheets measured 41–46 px and 32–35 px respectively. Use the in-game sizes above when producing or scaling new art. Compare animals on a shared hoof baseline at their real in-game heights.

## 5. Export the sheet and review pack

Pack columns in `neutral, step A, step B` order. Play the loop as `1, 0, 2, 0`. The preview GIF showed the walk at 130–140 ms per frame for the goats. Their starting distance advances were 6 px for the kid and 8 px for the mother. Tune the final increment with in-engine movement. A walk-in-place GIF can show pose changes and jitter. It cannot establish foot contact over distance.

| Export | Row order |
| --- | --- |
| Eight-direction source sheet | S, W, E, N, SW, SE, NW, NE |
| Godot review sheet | Down, left, right, up |
| Compass GIF | NW / N / NE · W / empty / E · SW / S / SE |

Use the existing `creature` sprite definition with frame size, anchor, footprint, and declared idle/walk sequences. Use lowercase file names and a stable namespaced ID. Keep an unapproved test asset in a noncanonical review pack. The engine's current sprite schema names four directions. The source sheet carries all eight for art review and future diagonal bindings. [Art asset contract](https://github.com/bikeboy480-commits/Herencia/blob/main/docs/art-asset-contract.md) · [Sprite schema](https://github.com/bikeboy480-commits/Herencia/blob/main/schemas/sprites.schema.json)

## 6. Accept the work at native scale

- Verify every frame is in bounds, each direction has three distinct poses, the planted hoof reaches the intended baseline, and all heads and bodies stay registered.
- Check for disconnected pixels, semi-transparent strokes, and colors outside the cast palette. Inspect the silhouette with both transparent and representative terrain backgrounds.
- Watch the entire loop at 1× and enlarged. Check for leg-color flicker, unclear lifted hooves, slipping outlines, and abrupt torso jumps. Compare the two-pixel outline, near and far leg colors, and body markings across all three frames. Verify scale beside the protagonist using the in-game height targets.
- Run the strict Herencia validator and test the sprite in Pueblo de Pruebas when the engine is available. Record exported-frame checks, in-engine movement, and creative approval separately. Use the actual build to catch sliding, collision-footprint issues, and direction changes.
- Send Claude the review pack, runtime ID, and frame map for integration after Matt accepts the art. Keep source paintings and preview material with the art handoff. [Validator documentation](https://github.com/bikeboy480-commits/Herencia/blob/main/docs/validator.md)
