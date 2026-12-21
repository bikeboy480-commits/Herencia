# Walk paths

Where the player's feet may go on a painted section, how it is checked, and how to fix it.

## Rules

- Trace the walk outline by hand on the 1x painting. Generated walk masks sit beside the paving often enough that they are only a first draft.
- Feet stop at the foot of a wall, at a kerb's edge and at the bush line. Never on roofs, wall tops, kerb stones, water or planting beds.
- Everything painted as path is walkable, unless something visible blocks it.
- An opening is at least 10 px wide, better 16.
- A stair flight covers only the treads, `rises` names the side it climbs to, and there is open ground at both ends.
- A solid sits under something you can see. When a prop moves or goes, its solid goes with it.

## The audit

```
python tools/art/walk_audit.py                            # findings of every section
python tools/art/walk_audit.py market --sheets /tmp/walk  # and the picture to look at
```

The picture shows what a check cannot decide: paving that is painted but closed, and walls the outline cuts across. Look at it for every new or changed section, at 2x or more, before it goes to Matt.

The validator runs the same checks on every section (`--strict` fails on them):

| Code | Meaning |
|---|---|
| W_WALK_ISLAND | Walkable ground nobody can reach |
| W_WALK_TRAP | The player can get in but not out |
| W_WALK_PINCH | Ground behind an opening narrower than 10 px |
| W_WALK_EXIT | Feet reach less than 12 px of an exit |
| W_WALK_STAIRS | A flight without open ground at its foot or head |
| W_WALK_SOLID_EMPTY | Outdoors: a solid with no prop or cutout in it, an invisible wall |
| W_WALK_SOLID_PUSH | Solids push the feet onto closed ground |
| W_WALK_THROUGH | Feet walk through the foot of a prop or cutout |
| W_WALK_ROOF / W_WALK_WATER | Outdoors: walkable ground painted in roof tile or water colours |
| W_WALK_STALE | An accepted finding that is gone; remove the entry |

Reaching is worked out with the game's own movement (2 px steps, landing on the nearest open pixel, solids pushing sideways). Checks that need pictures are skipped where the pictures are not there (the APK check). A section without a cutout for a building cannot be checked for walking over it except by colour, so the picture still matters.

A finding that is right as it is goes into `art/walk/accepted.json` with its middle point and one line on why. An entry matches findings of the same check within 16 px.

The sheets also mark places where the player is completely out of sight behind something. That is not a warning.

## Behind houses

Walking behind a house is allowed. The engine shows the player faintly through whatever covers them (D-074), so ground behind a building does not need closing just because it is out of sight. Pictures: `tools/godot/capture_behind_houses.gd`.
