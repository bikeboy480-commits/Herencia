# Herencia framing spec

## Viewport and sprites

- Use a 640×360 logical viewport with a 16:9 aspect ratio. Scale by whole-number multiples where the display allows, preserving the aspect ratio.
- Use 32×32 world tiles. The viewport spans 20 tiles horizontally and 11¼ vertically. Allow partial tiles at the screen edges.
- Use 48×64 character sprite frames. Anchor each sprite at its feet and size collision to the character’s ground footprint.

## Dialogue overlay

- Draw the panel in screen space along the bottom. Keep the world viewport at 640×360 while dialogue is open.
- Wrap Spanish dialogue at word boundaries and preserve accents and punctuation. Show up to two lines per page and paginate longer prompts. Show replies on the final page.
- Stack up to three replies in a single column and clearly highlight the selected reply. Wrap long replies at word boundaries. If the list exceeds the available height, scroll within the reply area and keep the selected reply fully visible.
- Use the approved three-reply mockup as the panel height limit. The panel’s top edge stays at or below y = 196 in viewport coordinates, measured from the top. Fit additional content through pagination or scrolling within the panel.

## Conversation framing

Before opening the overlay, check both full sprite frames against the tallest panel. Keep both frames fully on screen with at least 10 px between their bottom edges and the panel’s top edge. Adjust the camera before showing the panel if needed, then hold the framing while the player reads and chooses.

At 640×360, verify that a two-line Spanish prompt and three stacked replies fit with both frames fully visible. Repeat with a prompt that needs multiple pages and with wrapped replies that require scrolling. Check that the selected reply stays visible and both sprites retain the same clearance throughout.
