# Village tree set (D-078)

Matt, 2026-12-24: no yellow leaves, a mix of green and olive so it never looks homogenous, "make some trees and then stick to those", and more kinds than the first nine. The village uses these 27 kinds. A new kind is added here first.

Sizes, shapes and leaf colours, all to scale (placeholder shapes, not a style reference):

![Tree chart](village-tree-chart.png)

The five that set the drawing:

![Tree set](village-trees.png)

| Id | Tree | Leaves | Where | Art |
|---|---|---|---|---|
| T1 | Laurel, clipped round | green | Square, church | In game: `props/laurel.png` |
| T2 | Orange, small | green | Yards, orchards | In game: arrival (cut from the painting, so clean before reuse) |
| T3 | Huizache | pale green | Pasture, dry edges, south fields | In game: arrival (same) |
| T4 | Market fig | olive, the yellowest allowed | Plazas. One per place | In game: market |
| T5 | Jacaranda | purple flowers | Square, arrival. A landmark, few | In game: `props/jacaranda.png` |
| T6 | River ahuehuete, very old | deep green | Riverbanks. One or two in all | Tree pack |
| T7 | Jinicuil (Inga), flat umbrella crown | deep green | Coffee, lanes, benches | Coffee edge pack |
| T8 | Orange, large and old | green, dark inside | Hillside orchards | Tree pack |
| T9 | Avocado | darkest green | Behind houses, farms | Coffee edge pack |
| T10 | Banana clump | green | Yards, coffee, wet corners | In game: climbing lane, church terrace. A clean one comes with the coffee edge |
| T11 | Mossy forest tree | blue green | Forest edge, cemetery | Cemetery painting |
| T12 | Cypress, narrow column | dark green | Cemetery, church, hilltops | Tree pack |
| T13 | River willow, weeping | pale green | Riverbanks | Tree pack |
| T14 | Pine, open and uneven | blue green | Forest, high ground | Tree pack |
| T15 | Sweetgum (liquidambar), tall and pointed | green | Forest, hillside | Tree pack |
| T16 | Hill oak, wide, with moss and bromeliads | olive | Forest, hillside, pasture | Tree pack |
| T17 | Mango, big dense dome | dark green | Farms, south fields | Tree pack |
| T18 | Guava, small, spotted trunk | olive | Yards | Coffee edge pack |
| T19 | Palm, tall | green | Centre, school. Few | Tree pack |
| T20 | Coral tree (colorin), open and crooked | mid green, a few red flowers | Coffee, living fences | Coffee edge pack |
| T21 | Papaya | pale green | Yards | Tree pack |
| T22 | Araucaria, in tiers | blue green | One in the centre or by the church | Tree pack |
| T23 | Gumbo-limbo (palo mulato), red-brown trunk | olive | Lanes, benches, coffee | Coffee edge pack |
| T24 | Trumpet tree (guarumo), thin pale trunk | grey green | Coffee, forest edge | Coffee edge pack |
| T25 | Tree fern | deep green | Shade, forest edge | Coffee edge pack |
| T26 | Lime, small | pale green | Yards, pots | Tree pack |
| T27 | Prickly pear, tall shrub | pale green | South fields, dry walls | Tree pack |

Use:
- Judge a tree standing in its area, never alone on a sheet. It needs the same warm sun as the area, a contact shadow and a few grass blades over its foot.
- Each area uses at least four kinds, with at least one green and one olive, and at least two clearly different outlines (round, flat, tall, weeping, palm). A planted orchard row may be one kind.
- No two of the same shape side by side: use another shape of the kind, or flip it.
- Leaf highlights are pale green or dull olive, never lemon yellow. `tools/art/look_check.py` measures it (`tree_crown`, at most 3%). Bushes and grass follow the same rule.
- Trees are clean pieces (ART_STANDARDS section 10): trunk and crown in one PNG, no ground, no baked shadow.
- Plants special to one place, such as the peach trees in the lower orchard and the coffee rows, come with that area's painting under the same colour rule. The flowering look-out tree on the church terrace stays: those are blossoms, not leaves.
