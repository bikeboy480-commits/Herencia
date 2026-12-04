# Schema reference (v0.1)

Technical summary of what each schema models and why. Not the Content Authoring Specification.

## Common

- **IDs**: `<namespace>.<type>.<name>`. Suggested type segments: `flag`, `ctr`, `chr`, `dlg`, `enc`, `lex`, `int`, `frm`, `fg`, `qst`, `grant`, `str`, `spr`, `ts`.
- **Local IDs**: nodes, stages, objectives, guide parts, observations and outcomes use IDs unique within their parent.
- **Text keys**: every displayed string is a key into `strings/<locale>.json`.
- **Tags**: free-form `word` or `group:word`. Used instead of act, chapter or region fields.

### Conditions

Objects with an `op` field. Composites: `all`, `any`, `not`. Leaves: `flag`, `counter`, `quest_status`, `quest_stage`, `guide_unlocked`, `encounter_outcome`, `understanding`, `relationship`, `mastery`. Encounter-only: `meter`, `observed`.

### Effects

Objects with an `op` field: `set_flag`, `set_counter`, `add_counter`, `set_quest_status`, `set_quest_stage`, `unlock_guide`, `grant_understanding`, `adjust_relationship`, `adjust_reentry`. Ops that are not naturally idempotent require a `grant` ID, unique across all packs, which the runtime applies once.

## Separate systems

The schemas keep these apart, matching the agreed design: learner mastery (`mastery` condition, LearnerModel), Understanding (`understanding`, four provisional domains), per-encounter mutual understanding and tension (`meter`), Lucidity (`meter`), reentry readiness (`adjust_reentry`).

## Dialogue

A dialogue is a node graph with a `start` node. Node types: `line`, `choice`, `input`, `branch`, `effects`, `encounter`, `jump`, `call`, `end`. An `input` node lists accepted intents, must route `on_unclear` (clarification) and `on_unmatched`, and may carry optional `hints`.

- **Fragments**: a dialogue marked `fragment: true` is reusable. A `call` node runs it and resumes at `next` when the fragment reaches `end`. Use this for shared clarification exchanges.
- **Variation**: a `line` may list `variants` (extra text keys) with `variant_mode` `cycle` or `random_no_repeat`, so repeat visits do not repeat the same line.
- **Audio**: `line` nodes and formulations take an optional `audio` asset path.

## Lexicon

Three objects, as agreed:

- **Lexical unit**: lemma, part of speech, gloss key, usage, difficulty, review status.
- **Communicative intent**: meaning key, function, and one or more formulations.
- **Surface formulation**: Spanish text with optional `{slot}` markers, formality, register, regional usage, difficulty, lexicon refs, review status, `negated` flag.

`minimal_pairs` lists forms whose accents change meaning (for example `si` and `sí`). Matching normalizes accents except on those forms. `ñ` and negation are always strict. Slots list every allowed value with its own agreement data; there is no automatic agreement in v1. Review status is `draft`, `reviewed` or `native_verified`; only a real native speaker may set the last.

## Encounters

`mode` is `spoken`, `nonverbal` or `mixed`. Commands come from the agreed list (`observar` ... `retirarse`). Observations, responses (triggered by an intent or a command) and meter deltas drive state. A response may `resolve` the encounter with a named outcome, which is how `retirarse` ends it with a `withdrew` outcome. `on_unclear` has no deltas by schema: uncertain recognition never costs anything. Outcomes carry independent fields: communication, objective, safety, relationship changes, evidence and revisitable. Numbers for thresholds live in a config tuning profile, referenced by name.

## Field Guide

Entries hold three layers that never overwrite each other: `original` (the father's account), `evidence` (player findings, which may support or contradict original parts) and `revised` (interpretations based on evidence). Parts and illustrations unlock independently through `unlock_guide`. `manifestations` mark waking-world changes by condition only; the schema takes no position on their cause.

Encounters may also carry optional `hints` (tiered 1 to 3). Hints never gate progress and are separate from responses and outcomes.

## Match tests

`match_tests/*.json` lists deterministic cases: an input string, optional candidate intents, and the expected intent, `no_match` or `unclear`. The validator runs them against the reference normalization (exact match after normalization, slots expanded). `unclear` cases are recorded but not evaluated until the fuzzy matcher exists.

## Quests

A quest is a stage graph with a `start` stage, conditional transitions and at least one terminal stage (`completed` or `failed`). Objectives complete by condition.

## ChatGPT section 12 coverage

| Request | Status |
|---|---|
| Reusable dialogue fragments and clarification actions | Supported: `fragment` dialogues and `call` nodes; `on_unclear` routes |
| Parameterized phrase templates with controlled slots | Supported: formulation `slots` with listed values and agreement data |
| Optional hints independent of solutions | Supported: `hints` on input nodes and encounters |
| Multiple valid paths to the same objective | Supported: several accepts, responses and outcomes may reach `objective: achieved`. No validator check yet |
| NPC dialogue variation | Supported: line `variants` and `variant_mode` |
| Audio references and transcript alignment | Partial: `audio` on lines and formulations. Alignment deferred until the audio format is chosen |
| Content-version migrations, renamed or retired IDs | Supported: manifest `migrations`, validator enforces |
| Dependency validation and cross-pack references | Supported: validator enforces versions, cycles, scope and classification |
| Reachability across dialogue and quest branches | Partial: graph reachability, dead ends and missing exits. Condition satisfiability deferred |
| Deterministic tests for intent matching | Supported: `match_tests` run by the validator (exact cases) |
| Deterministic tests for encounter outcomes | Deferred: needs the EncounterRunner and tuning config |
| Idempotent effects | Supported: `grant` IDs, unique across packs |
| Independent sandbox and canonical save namespaces | Specified: namespace derives from `classification`; implemented with SaveSystem |
| Classification: canonical, noncanonical, test-only | Supported: manifest `classification`, independent of `visibility` |

## Sprites and tilesets

Art geometry lives in data so the validator can check it and the engine can build Godot resources from it. A sprite defines its sheet image, frame size, anchor, collision footprint and named animations (rows per direction, column sequence, timing). A tileset defines its atlas image, terrains, corner16 autotile blocks and individual tiles with layer, size, collision and animation. Characters may reference a sprite. Full rules: docs/art-asset-contract.md.
