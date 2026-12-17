# Herencia — Tlapalería interior (front rack removed)

Handoff for Claude / Matt. Native resolution 288 × 272, top-left origin.

- Import `tlapaleria_background.png` as the room background.
- Use `placements.json` for the three trimmed transparent props; keep the stocked counter above the clerk at the existing owner anchor, and keep the approved collision geometry. The counter art footprint is 240 px wide, x24–263, floor contact y182 (exclusive bottom y183).
- Keep the street entry open at x56–231, and retain the existing back wall and side-wall registration. The customer strip is clear of stock in the center.
- `tlapaleria_overhead.png` is intentionally entirely #ff00ff. Matt requested removal of the front hanging bar and all hanging merchandise. Treat this as an empty keyed layer; no overhead collider.
- Dog and upturned blue bucket remain on the peripheral floor. Their art was scaled from the integrated room to suit the camera; use the floorplan for solid areas rather than full sprite bounds.
- All wall stock and shelf racks remain baked into the background. No people, dialogue, signs or words are authored into the art.
- Preview in chat is composed at native resolution and nearest-neighbor 3×. Engine integration / live playtest and Matt's artistic approval remain pending.

The initial painterly source (with front rack) is in the separate source archive; the revised pixel render removes it. This kit is not a substitute for the engine's collision and NPC setup.

## Readability revision
Only `tlapaleria_background.png` changed. Replace that image in the existing integrated room; no other imports, placement coordinates or collision changes are required. The adjusted region is x16–271, y8–153 inclusive; side walls, top cap, room outline, entrance and customer floor pixels remain identical. The rear stock has fewer larger silhouettes, uniform bins, muted tan pegboard and plain concrete block courses. Existing counter retains its original glass display, and all independent props and placement data are byte-identical. Pending live in-game playtest/Matt approval.

## Revised counter
The counter is the only changed asset versus the prior readability kit. Replace `props/counter_stocked.png` in the existing integrated room. Exact 240×57 RGBA, x24/y126, same baseline and draw order; no collisions or placement changes. New display case has subdued glass, grouped normal-scale hardware, fewer competing highlights, readable fixtures. All other images and placements are byte-identical to the previous readability kit. Live playtest and artistic approval pending.
