# Herencia church atrio assets

Use `png-1x/` for native Godot placement at 26 px/m or `png-2x/` for the 52 px/m terrace painting workflow. Each folder contains the same 21 assets. Sample with nearest-neighbor at integer positions. The cobblestone patch is opaque. All other files have transparent backgrounds, with no cast shadows or neighbouring scenery baked in.

`asset-anchors.csv` lists exact dimensions and local placement anchors for both sets. Coordinates start at the PNG's upper left. For standing pieces the anchor is the bottom-center pixel boundary. Use it as the placement point and the initial Y-sort origin. The ground patch uses an upper-left origin. Set collision from each physical ground footprint and set stair walk geometry in the map.

- The flower stall, candle table and tamales cart are stocked designs. The loose flower bucket, votives and wicker basket can move independently. The cross includes its stone plinth.
- The two benches share a 58 px native seating width. The two market designs use custom footprints for the terrace crop.
- The left and right stair families share a 48 px native height. Preserve the clear widths of 65 px and 72 px respectively. The 6 px curbs sit outside the clear widths. At 2× the clear portions are 130 px and 144 px wide.
- The gate piers and the open iron leaves are separate placements. In the fixed 2× church frame, align the inside of the piers to the existing opening at x=600 and x=708, and keep the approach to the main door clear. The parapet can repeat with neighbouring modules sharing a baseline.
- Use the 64×48 native cobblestone patch as a small repeating sample. The current map's church and square edge retain their original artwork.

`contact-sheet.png` shows the full set. `placement-preview.png` shows one arrangement around the locked church. `validation.txt` records palette, transparency, edge and stone checks. Claude can place the individual files into the map using the current scene's collision and Y-sort setup.
