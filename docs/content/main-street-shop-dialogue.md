# Main street shop conversations — technical handoff (D-069)

Scope: the existing **noncanonical** `village_greybox` pack (no narrative or inventory effects). The four actor bindings reuse the existing crowd entries and their feet positions; no room geometry, time schedules, routes, sprites or engine code are changed. Do not infer canonical NPC identities from these role labels.

## Binding / curriculum crosswalk

| Room and existing person ID | Dialogue ID | Existing CP-01 domain(s) to reconcile on canonical promotion | Test feet |
|---|---|---|---|
| panadería / cajera | `vgb.dlg.shop_cajera` | K01, K02, K05, K06, K15, K16 | (60,150) |
| panadería / panadero | `vgb.dlg.shop_panadero` | K01, K02, K03, K06, K07, K09, K13 | (262,164) |
| farmacia / farmaceutica | `vgb.dlg.shop_farmaceutica` | K01, K02, K03, K07, K10, K13, K16 | (200,138) |
| tlapalería / tlapalero | `vgb.dlg.shop_tlapalero` | K01, K02, K03, K06, K07, K09, K15 | (144,164) |

Planning bands P0/P1 are informational only. `curriculum/shops.json` is the machine-readable sandbox inventory; no CP-01 changes or learning-model gates. Reused common intents come from the existing `pueblo_de_pruebas` dependency. Newly authored Mexican Spanish remains **draft** pending native review. No voice recorded or implied. Every input has a choice fallback, tier 1/2 hints and an English gloss. The menu presents the same actionable outcomes; both thanks and polite refusal close the conversation. Unsupported painted node kinds (view, stage, encounter) are not used.

## Service and scope

- Bakery: self-service bread, tray and tongs, checkout on the customer side; oven area is staff-only. The cashier's **provisional sandbox-only spoken quote** (10 MXN/piece for pan dulce, estimates for 1–3 pieces) exercises counting and price comprehension without currency, receipt, stock or purchase mutation. Not a canon price list. The baker describes fresh bread and procedure; no bread granted.
- Pharmacy: service/referral language, general discomfort, allergy disclosure and a request for discretion. No medicine recommendations, dosage, diagnosis or purchase. No specific clinic/location asserted.
- Tlapalería: behind-counter tool/screw service; basic size distinctions. No tool grant, payment, repair order or promise of a stock mechanic.
- Revisit is voluntary. No unrecognized input, refusal, exit, or repeat changes world state or penalizes the player.

## QA (Claude / TD)

1. Open each existing room via its street door. On the customer side, approach each actor; verify talk button lights within 44 px, camera fits both people, speaker name is localized, and each of the four correct graphs opens. Confirm the two bakery actors cannot accidentally select each other.
2. For each actor: one successful typed reply, a second distinct contextual reply, an unmatched reply then retry, a repeat request, and a polite exit. Test each count or size alternative where relevant. Verify quoted subtotal math, no money or items changed. No medical recommendation.
3. Use English scaffold, tiered hints, and Elegir; compare the choice routes to typed routes. Scroll the longest choice list and open the Android keyboard. Verify all options visible/reachable including the bottom exit, and that leaving typing for the list records no penalty. Cancel using both keyboard and phone UI.
4. Leave and re-enter every shop, and talk again. Confirm the player and actors resume normal facing/routines and doors remain reciprocal. Repeat during allowed opening hours; do not alter hours for the test.
5. Run strict validator and Godot tests. Any failure of camera framing/reach is an integration issue: retain the authored dialogue, adjust the spot/solid only through TD review if needed.

Source boundaries: current engine `a9b2584f3533815b738990a3ff9bdd4d5bb14689`, docs/painted/talk.md, docs/content-authoring-spec.md §§7.1–7.2, 7.6–7.7, 7.11 and 8, existing builders and actor entries, World EPR-001 (content PR #71). Canonical promotion and CP-01 inventory reconciliation are separate from this sandbox integration.

## Bakery follow-up — two existing actors (shop 3/5)

The existing baker and cashier bindings are retained. The additional practice is a self-service exchange: ask about the bread, what is fresh, where to find the tray/tongs, where to pay, and say something friendly or leave without buying. The previous sandbox-only spoken 1–3-piece quote remains unchanged; no item, cash, receipt, or stock state is written. No promise of a specifically named pastry beyond the already-authorized broad pan dulce category.

Typing is the entry after each greeting; the choice list is a fallback. New aliases deliberately cover short beginner responses as well as complete questions. The baker and cashier use the existing `vgb.int.cafe_01_i03` in both initial inputs for shared sweet-bread requests (different service responses, same learner intent). **Do not duplicate that vocabulary under a separate bakery intent:** D-045 disallows colliding visible formulations. The café expansion in PR #144 will automatically broaden accepted sweet-bread requests, and its shared refusal expansion enables the additional short refusal. The count prompt stays separate; do not infer a numeric quantity from a bare product request. The three new practice intents are mapped to the existing shop competencies; no new CP-01 domain.

TD acceptance: both actors open typing-first, both respond appropriately to shared sweet-bread requests, cashier accepts spoken and numeric quantities 1–3, baker explains self-service and staff boundary, short forms and fallback choices reach the same actions, and an unsupported quantity/off-topic or negative input remains clarification rather than a sale. Try natural Spanish from both #144 and this branch after combining them. Check no unintentional cross-talk between actors; no room changes are required. Spanish is draft pending native review. 
