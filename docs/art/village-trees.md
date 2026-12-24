# Village tree set (D-078)

Matt, 2026-12-24: no yellow leaves, a mix of green and olive so it never looks homogenous, "make some trees and then stick to those". The village uses these trees and no others. A new kind is added here first.

![Tree set](village-trees.png)

| Id | Tree | Leaves | Where | State |
|---|---|---|---|---|
| T1 | Laurel, clipped round | green | Square, church | In game: `props/laurel.png` |
| T2 | Orange, small | green | Yards, orchards | In game: arrival, 5 shapes (cut from the painting, so clean before reuse) |
| T3 | Huizache | pale green | Pasture, dry edges | In game: arrival (cut from the painting, so clean before reuse) |
| T4 | Market fig | olive | Plazas | In game: market |
| T5 | Jacaranda | purple flowers | Square, arrival. A landmark, few | In game: `props/jacaranda.png` |
| T6 | River ahuehuete, very old | deep green | Riverbanks. One or two in all | To paint |
| T7 | Yard shade tree | olive | Lanes, benches, school | To paint |
| T8 | Orange, large and old | green, dark inside | Hillside orchards | To paint |
| T9 | Avocado | dark green | Behind houses, hillside | To paint |

Use:
- Each area mixes at least one green and one olive tree. No two of the same shape side by side: use another shape of the kind, or flip it.
- Leaf highlights are pale green or ochre olive, never lemon yellow. `tools/art/look_check.py` measures it (`tree_crown`, at most 3%).
- Bushes and grass follow the same rule.
- Trees are clean pieces (ART_STANDARDS section 10): trunk and crown in one PNG, no ground, no baked shadow.
- Trees special to one place, such as the peach trees in the lower orchard, the coffee rows and the mossy forest trees at the cemetery, come with that area's painting under the same colour rule. The flowering look-out tree on the church terrace stays: those are blossoms, not leaves.
