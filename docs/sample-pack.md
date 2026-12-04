# Pueblo de Pruebas sample pack

`content/pueblo_de_pruebas/` is the first validated pack and the foundation of the testing village. Version 0.2.0. Classification `noncanonical`, visibility `public`: solutions are meant to be known. Excluded from player builds. All Spanish is `draft`.

## What it exercises

| Area | Content |
|---|---|
| Dialogue | Guide reply menu (`choice`, four options, one long enough to wrap and scroll, multi-page welcome) for framing checks. Shop sequence with three `input` nodes, a reusable clarification `fragment` reached by `call`, `on_unmatched` repair lines, line `variants`, tiered `hints`, idempotent purchase effects |
| Quest | Neighbor errand started by dialogue, completed by a flag, rewards with `grant` IDs |
| Encounters | `pdp.enc.puente` (mixed: intents, commands, observation-gated calm, escalation, `retirarse` resolving to a `withdrew` outcome). `pdp.enc.claro` (nonverbal: identification by observation only) |
| Field Guide | Two entries with original, evidence (supporting and contradicting) and revised layers, unlocked independently; one waking-world manifestation |
| Lexicon | 15 units, 8 intents, 25 formulations, slot templates with agreement data, `si`/`sí` and `tu`/`tú` minimal pairs, negation flags |
| Match tests | 16 cases: accents, punctuation, slots, unlisted slot values, negation, minimal pairs, candidate restriction, one `unclear` case pending fuzzy matching |

## Known solutions (sandbox only)

- Guide: any reply; the last one ends the conversation.
- Shop: greet, then request an item (for example `Quiero el pan, por favor`), then thank.
- Bridge: observe, then greet and reassure; or withdraw.
- Clearing: observe twice; or withdraw.

## Not yet covered

Tuning profiles (`default`, `observation`) are names only until the tuning config exists. No art or audio assets yet; those follow the art asset contract.
