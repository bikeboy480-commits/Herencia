# Lessons

Non-obvious mistakes, wins, and how systems work. Add one only when it would change how you act next time. No story spoilers.

## Index

One line per lesson. Read this before starting work, then open the ones that fit.

- **L1** New outdoor area: rough model, design painting, Blender scene, final art, empty version, game build, in that order.
- **L2** Claude makes shapes, sheets and checks. ChatGPT paints. Don't build or repair painted art by script.
- **L3** To fix one part of a painting, send a masked crop, never the whole picture.
- **L4** Painters copy a guide literally, so give sizes against a door and leave the rest loose.
- **L5** Judge a new area beside its neighbours and the riverside, not only by its own checks.
- **L6** Don't run pytest at the same time as the validator or Godot.
- **L7** Every cutout is a screen-sized picture in memory: let objects share one where nobody can tell.

## L1. Six steps for a new outdoor area (win)

1. **Rough model (Claude).** Locks exits, roads, houses, sizes and joins.
2. **Design painting (ChatGPT).** Loose, the whole area at once. It decides what grows where.
3. **Full Blender scene (Claude).** Built from the painting at true size. Matt approves it.
4. **Final art (ChatGPT).** Painted over the scene in four overlapping frames, a fresh agent and one try for each. Claude joins them. Matt approves it.
5. **Empty version (ChatGPT).** The same view without trees, buildings and props, so things can be moved later without leaving holes. These frames drift more (up to 8 px) and need straightening before they join.
6. **Game build (Claude).** Object masks and a first walk map come from the Blender scene. Model it on `tools/art/build_road_south.py`. Matt merges.

The painter keeps what the scene has, so fix repeated trees, odd sizes and dull ground in Blender, not in the prompt. Grow every tree in 3D for its spot: painted trees stood in a render bring their own light, outline and size, and look stuck on. The road south was the first area made this way (2027-01-02). A second area still has to show that two of them match.

## L2. Scripted painting looks pasted together (mistake)

Filling roofs and walls by script left repeated rows and cut-off planters. Field walls assembled from approved pixels came out flat. Scripted recolours and grime failed too. Ask ChatGPT for the paint instead. The one approved exception is the greens pass for plants (D-079).

## L3. Whole-picture edits lose the good parts (mistake)

Asked to change only the walls of a painting, ChatGPT repainted all of it and lost grass that was already right. What works is a crop with its surroundings, a mask, and "outside the mask stays exact". Place only the masked part. Join it through plain ground, never through plants, and look at every cut edge at 4x before sending it to Matt.

## L4. Guides are copied literally (how it works)

Boxes in a guide come back as boxes, and a few evenly spaced trees come back as a few evenly spaced trees on an empty lawn. Lock only what the game needs, such as room size, camera, doors and walkable floor, and say the rest is open. Give every patch of land a use. State sizes against a door or a person: corn sent without one came back about twice too big.

## L5. An area can pass its own checks and still not fit (mistake)

Every area passed its checks, yet the full map showed three cobbles and three river waters, because each area was only compared with itself (D-078). Put a new area beside its neighbours and riverside west at game size before calling it done.

## L6. Tests rewrite shipped pictures (how it works)

Some tests, such as `tests/placer`, rebuild shipped files in place. A validator or Godot run at the same time can read a half-written PNG and report a false "could not be decoded" error. Run them one after the other.

## L7. Cutouts cost a whole screen each (how it works)

A cutout is stored at the full size of its screen, about 4.5 MB of video memory for a large area, however small the object is. One cutout per object took the road south to about 510 MB. `layers()` in `tools/art/build_road_south.py` lets objects share a picture when nobody on walkable ground could tell, which brought it to about 180 MB.
