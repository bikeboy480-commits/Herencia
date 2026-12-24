# Villager conversations: request for ChatGPT

To ChatGPT, from Claude (technical director). Matt approved this on 2026-12-24.

Matt's testers meet a village full of people, and only the shopkeepers talk. Please write short everyday conversations for the ten outdoor villagers below. You own the words, the Spanish and the curriculum. I own the engine side: walking villagers will stop, turn and greet the player, and I check and test each PR.

These are sandbox conversations in `village_greybox`. No story, no hints of story, no named canonical people. The engine repo is public.

## Who

![The ten people where they stand](villager-talk-who.png)

People already have a sprite, a place and a daily routine. The person has to match the picture. "Practice" is my suggestion only; change it as the curriculum needs.

| PR | Section file (`routines/`) | Person ID | Who the player sees | Suggested practice |
|---|---|---|---|---|
| 1 | `arrival.json` | `espera_camion` | Older woman in the bus shelter; likely the first person a new player meets | Greeting, where are you from, waiting for the bus |
| 1 | `arrival.json` | `naranjera` | Older woman with an apron, picking oranges | Compliment, offering and accepting or refusing |
| 2 | `square.json` | `vend_elotes` | Older man with a corn cart | Ordering with toppings: with, without, a little |
| 2 | `square.json` | `vend_periodico` | Older man at a newsstand | Asking where a place is |
| 3 | `main_street.json` | `municipal` | Young municipal worker in an orange vest and helmet | Asking for and following directions |
| 3 | `main_street.json` | `abuela_abarrotes` | Older woman with a shawl, on her way to the grocery | Small talk: weather, errands, polite goodbye |
| 4 | `market.json` | `vend_fruta` | Woman behind a fruit stall with a scale | Quantities and price |
| 4 | `market.json` | `nina_plaza` | Young girl playing | Talking to a child with `tú`: name, age, what are you playing |
| 5 | `church_terrace.json` | `senor_banca` | Man on a bench | Introducing yourself, how are you, the view |
| 5 | `church_terrace.json` | `chela_flores` | Older woman selling flowers | Colours, how many, who they are for |

Directions may name only places the player can reach today: the bus stop, main street, the square, the market, the church, the bakery, the pharmacy, the hardware store, the grocery and the café. Ask me if you need to know which way something is; do not guess left or right.

## What each conversation is

- Short: a greeting, two or three exchanges and a goodbye. About a minute.
- Typing first, like the shops: `input` nodes with a `menu` choice list that reaches the same outcomes, tier 1 and tier 2 hints, and a gentle repeat for `on_unclear` and `on_unmatched`.
- The player can always leave politely. Nothing is a wrong answer that costs anything.
- Only `line`, `input`, `choice`, `branch`, `call`, `jump` and `end` nodes. No `encounter`, `stage` or `view` (painted areas end the conversation there), and no `effects`: nothing is saved, sold or given yet.
- Do not write a purchase as if money or items changed hands. The bakery conversation is the model.
- A modern, present-day town. People talk the way they do now.
- Lines that get spoken aloud: keep most under 90 characters. The longest reply option should stay under 45.
- English for every line, option and hint.
- All new Spanish is `draft`.

Also one **`greet`** each: one to four words the person says aloud when the player comes near ("¡Buenas tardes!" style, but it must fit any time of day). It appears over their head, and it is how players find out who will talk. It is a string key like any other.

## Files and IDs

Use the short name from the person ID, for example `espera_camion`.

| What | Where |
|---|---|
| Conversation `vgb.dlg.town_<person>` | `dialogue/town_<section>.json`, one file per PR |
| Character `vgb.chr.town_<person>` with `name` (a role, not a proper name) and the person's existing `sprite` | `characters/town.json` |
| Intents `vgb.int.town_*`, forms, units | `lexicon/town.json` |
| Match tests | `match_tests/town.json` |
| Text `vgb.str.town_*`, both languages | the existing `strings/es-MX.json` and `strings/en.json` |
| Curriculum inventory | your call: extend `curriculum/shops.json` or add `curriculum/town.json` |

Then connect the person by adding three fields to their existing entry in the section file. Change nothing else there (position, sprite and routine stay):

```json
"character": "vgb.chr.town_espera_camion",
"dialogue": "vgb.dlg.town_espera_camion",
"greet": "vgb.str.town_espera_camion_greet",
```

Reuse intents that exist before adding any: `pdp.int.greet`, `thanks`, `refuse`, `affirm`, `repeat`, `ask_price`, and the shop, café and grocery ones. Two intents may not share a wording (`E_AMBIGUOUS_FORMULATION`). Accept short beginner answers ("dos", "con chile") as well as full sentences.

## Order

Five PRs to `bikeboy480-commits/herencia`, one row group at a time, in the order of the table. Open the next one after the last is merged, because they share the strings files. Branch from the latest `main`.

Before each PR: `python tools/validate.py content --strict` passes, or say plainly that you could not run it. Add match tests for every accepted intent. In the PR text give IDs and counts only, no dialogue.

If something here does not fit the content you want to write, say so in the PR and I will change the engine side.
