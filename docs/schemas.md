# Schema reference (v0.1)

Technical summary of what each schema models and why. Not the Content Authoring Specification.

## Common

- **IDs**: `<namespace>.<type>.<name>`. Suggested type segments: `flag`, `ctr`, `chr`, `dlg`, `enc`, `lex`, `int`, `frm`, `fg`, `qst`, `grant`, `str`.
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

A dialogue is a node graph with a `start` node. Node types: `line`, `choice`, `input`, `branch`, `effects`, `encounter`, `jump`, `end`. An `input` node lists accepted intents and must route `on_unclear` (clarification) and `on_unmatched`.

## Lexicon

Three objects, as agreed:

- **Lexical unit**: lemma, part of speech, gloss key, usage, difficulty, review status.
- **Communicative intent**: meaning key, function, and one or more formulations.
- **Surface formulation**: Spanish text with optional `{slot}` markers, formality, register, regional usage, difficulty, lexicon refs, review status, `negated` flag.

`minimal_pairs` lists forms whose accents change meaning (for example `si` and `sí`). Matching normalizes accents except on those forms. `ñ` and negation are always strict. Slots list every allowed value with its own agreement data; there is no automatic agreement in v1. Review status is `draft`, `reviewed` or `native_verified`; only a real native speaker may set the last.

## Encounters

`mode` is `spoken`, `nonverbal` or `mixed`. Commands come from the agreed list (`observar` ... `retirarse`). Observations, responses (triggered by an intent or a command) and meter deltas drive state. `on_unclear` has no deltas by schema: uncertain recognition never costs anything. Outcomes carry independent fields: communication, objective, safety, relationship changes, evidence and revisitable. Numbers for thresholds live in a config tuning profile, referenced by name.

## Field Guide

Entries hold three layers that never overwrite each other: `original` (the father's account), `evidence` (player findings, which may support or contradict original parts) and `revised` (interpretations based on evidence). Parts and illustrations unlock independently through `unlock_guide`. `manifestations` mark waking-world changes by condition only; the schema takes no position on their cause.

## Quests

A quest is a stage graph with a `start` stage, conditional transitions and at least one terminal stage (`completed` or `failed`). Objectives complete by condition.
