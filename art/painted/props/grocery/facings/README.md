# Herencia — grocery prop kit, three facings

17 source-art candidates, 51 separate PNGs: south (original), east and west. No rear/north artwork.

- South PNGs preserve the original extracted files byte-for-byte. The new facing artwork was produced from one generated side-profile reference, rectified/reconstructed at native resolution against the original silhouettes, palette and orthographic camera. The opaque pixels use only the village palette; all PNGs have binary alpha and a two-pixel clear margin. Import with nearest-neighbor sampling.
- Fixed scale: 26 px/m, 45 px adult. Depth along screen Y is about half its physical extent. Turn the prop in plan, not by rotating its rendered image; e.g., the long counter becomes wider horizontally. Original wall and object depths were not specified individually, so these are candidate measurements and require scale-table approval.
- South means the source view as painted, including the short end of the longitudinal counter and the depth-running egg/pan case. East/west are corresponding alternate orientations; floor placement and merchant-service orientation must be checked in game.
- `prop-facings.json` records per-view canvas, visible size, anchor, placement and digest. Floor/wall anchors are bottom-center of visible base; countertop anchors attach to the support; strings anchor at the top endpoint in side views; bulb at its suspension point.
- Round bulb is unchanged. Round jars share independently lit silhouettes with reversed ordering. Opposite-facing register and scale use mirrored geometry; minor directional lighting differences remain a review item. Side cabinet, fridge, freezer and counter surfaces are newly inferred; do not treat them as approved hidden faces. The low indoor bench is distinct from the existing street bench.
- Long stocked counter is an alternative to assembling the individual accessories; do not duplicate them. Shelf modules are wall units. Hanging merchandise and bulb remain above people.
- This kit does not modify the existing grocery textures, gameplay or official `herencia-content` catalog. Claude must check dimensions/anchors, collision and occlusion before adding official kinds.

Source: engine PR #86 prop kit, engine PR #85 approved grocery painting.
