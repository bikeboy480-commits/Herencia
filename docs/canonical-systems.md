# Canonical gameplay systems (T-11)

Systems the engine needs before a canonical slice. One PR per system, in this order, each with tests and a decision record. Spoiler-safe: this plan names systems and IDs only.

| Step | System | Deliverable | Depends on | Status |
|---|---|---|---|---|
| T-11a | SaveSystem with migrations | `SaveSystem`, `schemas/save.schema.json`, D-023, save and load in the testing village menu | None | Merged (PR 27) |
| T-11b | Persistent learner mastery | `LearnerModel`: per formulation, intent and lexical unit evidence (exact, near-miss, hint used, chosen from menu), recognition and production scores with decay rules in tuning config, saved as the `learner` system section. Replaces `GameState.mastery_scores` (D-024) | T-11a | Merged (PR 28) |
| T-11c | Player Field Guide | Runtime view of the three layers (original account, player evidence, revised interpretation), partial and contradictory discoveries, guide screen in the testing village. Sealed parts stay redacted in debug views (D-025) | T-11a | Merged (PR 29) |
| T-11d | Map placement schema | New content kind for areas: tileset, terrain layers, spawn points, exits, and placements of characters, dialogues and encounters with conditions. Validator checks, loader, and the testing village moves its hardcoded cast table into Pueblo de Pruebas content (D-026). Runtime exits come with the first multi-area content | None | Merged (PR 31) |
| T-11e | Waking and dreaming reentry | World mode (waking, dream), Lucidity and reentry readiness kept separate, recovery activities that are always reachable in game, transitions. T-5 tuning format first (D-028, D-029) | T-11a, T-5 | Merged (PR 32) |

## Decided

- **Canonical save slots and autosave** (Matt, 2026-12-07): three manual slots plus one autosave slot, written on area change and after encounters. Built with the first canonical area (needs T-11d). The testing village keeps one manual slot.

## Decisions for Matt (not blocking)

Placeholders are used until these are decided.

1. **Reentry numbers** (time budget, Lucidity drain, reentry cost) stay in tuning config with placeholder values; the design calls are Matt's and ChatGPT's.

## For ChatGPT

- T-11b changes no content schema. The `mastery` condition keeps its shape. Evidence rules are in the authoring spec, section 5.
- T-11c changes no content schema. Guide screen labels (layer titles such as "Relato original", topic and category names) are stand-ins; ChatGPT may propose final wording. Entries with `illustrations` will need the art drawn on the page (follow-up once a pack has guide art).
- Proposal for later (needs ChatGPT's view): an optional `intent` on dialogue reply options, so picking a reply can count as `recognition` evidence. Until then `recognition` and `listening` stay at 0.
- T-11d adds the `maps` content kind: authoring spec section 7.9, example in Pueblo de Pruebas `maps/village.json`. Canonical areas can be authored with it now. Runtime exits, map `realm`, and the `travel`, `sleep`, `wake` effects with `world_mode` and `day` conditions landed with T-15 (D-032).
