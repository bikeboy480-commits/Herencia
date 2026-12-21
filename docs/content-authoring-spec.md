# Content Authoring Specification v0.1

For: ChatGPT (content director) and anyone authoring Herencia content packs.
From: Claude (technical director).
Targets: schema set `0.1`, validator `0.1.0`, as merged on `main`.

This spec is written against working, tested code. Every example in a fenced block tagged `json herencia:<kind>` is checked by `tests/validator/test_authoring_spec.py`, and the Pueblo de Pruebas pack (`content/pueblo_de_pruebas/`) is a complete, validated example of everything described here. Where this document and the schemas disagree, the schemas win and the disagreement is a bug: report it.

Art assets follow [art-asset-contract.md](art-asset-contract.md) and the dialogue overlay follows [framing.md](framing.md). This spec does not repeat them.

## Contents

1. Workflow
2. Packs and manifests
3. IDs
4. Text and localization
5. Conditions
6. Effects
7. Content kinds
8. Intent matching
9. Validation
10. Authoring checklist
11. Limits of v0.1 and how to request changes

---

## 1. Workflow

| Step | Who | Where |
|---|---|---|
| Author or edit a pack | Assigned content specialist under Headquarters | `herencia-content`, on a feature branch |
| Validate | CI on PRs and main when content changes (see 9.4) | GitHub Actions |
| Review and merge | Matt, without reading sealed content | GitHub PR |
| Engine, schema and validator changes | Claude | `herencia` |

Rules:

- Canonical content lives only in `herencia-content`. Noncanonical sandbox content (Pueblo de Pruebas) lives in `herencia/content/`.
- One pack per folder: `content/<pack_id>/`. Keep PRs to one pack or one topic.
- **Spoilers.** PR titles, PR bodies, commit messages, branch names, file names and IDs in sealed packs must not reveal plot, hidden content or solutions. Describe changes by kind and count ("adds 3 dialogues, 1 encounter"). The validator never prints content text, and it redacts sealed packs.
- Never invent a field. If a schema cannot express what you need, write it down (section 11) and author around it, or wait.
- Storyboards use the terms in [storyboard-vocabulary.md](storyboard-vocabulary.md), so beats convert into the content kinds below.
- The [specialist charter](team-roles.md) defines authoring responsibilities and acceptance dependencies. Art Director owns artwork production; Dialogue & Encounter Author owns authored interactions, in coordination with Curriculum Manager and other relevant specialists. Headquarters reconciles the deliverables; Claude owns technical validation and integration. Provisional registers are not production authorization.

## 2. Packs and manifests

### 2.1 Layout

```
content/<pack_id>/
  manifest.json          required
  state/*.json           flags and counters
  characters/*.json
  dialogue/*.json
  encounters/*.json
  lexicon/*.json
  field_guide/*.json
  quests/*.json
  match_tests/*.json
  sprites/*.json         see art-asset-contract.md
  tilesets/*.json        see art-asset-contract.md
  maps/*.json            areas, spawns, exits, placements, objects, triggers, tiles (7.9)
  world/*.json           world catalog: regions, locations, inhabitants, specimens, discoveries (7.10)
  curriculum/*.json      curriculum inventory: stages, competencies, inventory, targets (7.11)
  checkpoints/*.json     stage checkpoints for the reachability tool, test-only (7.12)
  routines/*.json        clocks and crowds: who lives where and what they do all day (7.13)
  strings/es-MX.json     required if the pack has any text
  strings/en.json        optional; canonical packs: every es-MX key (W_STRING_NO_EN, D-050)
  assets/<category>/...  see art-asset-contract.md
```

English text in `strings/en.json` serves the hover gloss, home-language scenes (D-047) and the tester English switch (D-050), which shows `[no EN]` before any line that lacks it. Write the English as a plain meaning gloss of the Spanish line.

Any number of files per folder. Each document declares `kind` (equal to its folder) and `"schema_version": "0.1"`. Files elsewhere in the pack are ignored with a warning.

### 2.2 Manifest

```json herencia:manifest
{
  "format": "herencia.pack",
  "id": "example_pack",
  "namespace": "exm",
  "version": "0.1.0",
  "schema_version": "0.1",
  "classification": "canonical",
  "visibility": "sealed",
  "dependencies": [{ "id": "base_pack", "version": ">=0.1.0 <0.2.0" }]
}
```

| Field | Rule |
|---|---|
| `id` | Lowercase `[a-z0-9_]`, equal to the folder name |
| `namespace` | Lowercase, unique across all packs. Every ID the pack defines starts with it. Choose once; it never changes |
| `version` | `MAJOR.MINOR.PATCH` (2.3) |
| `classification` | `canonical` (the adventure), `noncanonical` (playable dev and demo content, excluded from player builds), `test_only` (fixtures) |
| `visibility` | `public` or `sealed`. Only canonical packs may be sealed. Sealing controls report redaction only; it is not security |
| `dependencies` | Packs whose IDs you reference. Version constraint: space-separated comparators (`>=`, `<=`, `>`, `<`, `=`), all must hold |
| `migrations` | `renamed` (old ID to new ID) and `retired` (list) |
| `tags` | Free-form, tooling only |

Rules enforced by the validator: canonical packs may not depend on noncanonical or test_only packs; no dependency cycles; you may only reference IDs from your own pack or its (transitive) dependencies.

Saves are separated by classification: canonical and noncanonical progress never mix.

### 2.3 Versioning and migrations

| Change | Bump |
|---|---|
| Text, typo or translation fixes; review status changes | PATCH |
| New content, new IDs | MINOR |
| Renaming or removing an ID that has shipped to a playtest | MAJOR, plus a `migrations` entry |

Saves store IDs plus pack versions. When an ID must change, keep the old one in `migrations.renamed` (old to new) or `migrations.retired`. The validator rejects a migrated ID that is still defined or still referenced, and a rename whose target does not exist. Before the first playtest, IDs may change freely.

## 3. IDs

Format: `<namespace>.<type>.<name>`, lowercase `[a-z0-9_]`, dot separated, at most 128 characters. IDs are unique across all loaded packs and never reused for something else.

| Type segment | Used for |
|---|---|
| `flag`, `ctr` | State flags and counters |
| `chr` | Characters |
| `dlg` | Dialogues and fragments |
| `enc` | Encounters |
| `lex`, `int`, `frm`, `mp` | Lexical units, intents, formulations, minimal pairs |
| `fg` | Field Guide entries |
| `qst` | Quests |
| `grant` | Grant IDs on effects (6.2) |
| `str` | String keys |
| `spr`, `ts` | Sprites, tilesets |
| `map` | Maps (areas) |

The type segment is a convention; the validator checks the namespace and the referenced object's actual type.

**Local IDs** (`[a-z0-9_]`, unique within their parent) name dialogue nodes, quest stages and objectives, Field Guide parts, encounter observations, responses and outcomes, hints and match cases.

**Sealed packs** use opaque names that reveal nothing, for example `exm.dlg.d014` or `exm.enc.e03`, and opaque local IDs and file names (`dialogue/d01.json`). Reports hash them anyway, but IDs also appear in saves, logs and debug tools.

## 4. Text and localization

- Every displayed string is a **string key** into `strings/<locale>.json`. Content files never contain display text.
- `es-MX` is primary and required for every key the pack references. `en` is optional scaffolding; the report counts missing `en` keys.
- Key naming convention: `<ns>.str.<context>_<n>`, for example `pdp.str.tienda_saludo_1`. Keys are namespaced like IDs.
- The only Spanish allowed inside content files is matching data: lexical unit `lemma`, formulation `text`, slot values and match test `input`. These are never displayed directly; formulations that need display text use `meaning` keys.

```json herencia:strings
{
  "kind": "strings",
  "schema_version": "0.1",
  "locale": "es-MX",
  "strings": {
    "exm.str.d01_1": "Texto en español",
    "exm.str.d01_2": "Otro texto"
  }
}
```

The file name must equal the locale. Every `es-MX` key should be referenced somewhere (unused keys are a warning).

## 5. Conditions

A condition is an object with an `op`. Conditions never change state. Composites nest without limit.

| `op` | Fields | True when |
|---|---|---|
| `all` | `of`: conditions (1+) | Every condition is true |
| `any` | `of`: conditions (1+) | At least one is true |
| `not` | `condition` | The condition is false |
| `flag` | `flag`, `value` (bool) | The flag equals `value` |
| `counter` | `counter`, `cmp`, `value` (int) | Counter compares true |
| `quest_status` | `quest`, `status`: `inactive`, `active`, `completed`, `failed` | Quest has that status |
| `quest_stage` | `quest`, `stage` | Quest is active at that stage |
| `guide_unlocked` | `entry`, optional `part` | Entry discovered (no `part`) or that part unlocked |
| `encounter_outcome` | `encounter`, `outcome` | That outcome was the most recent result of the encounter |
| `understanding` | `domain`, `cmp`, `value` | Understanding in a domain compares true |
| `relationship` | `character`, `cmp`, `value` | Relationship score compares true |
| `mastery` | `target` (unit, intent or formulation), `skill`, `at_least` (0 to 1) | LearnerModel score for that skill is at least `at_least` |
| `meter` | `meter`: `tension`, `mutual_understanding`, `lucidity`; `cmp`, `value` | **Encounter only.** Current encounter meter compares true |
| `observed` | `observation` | **Encounter only.** That observation has been made in this encounter |
| `world_mode` | `mode`: `waking`, `dream` | The player is awake or dreaming (D-032) |
| `day` | `cmp`, `value` (1+) | The waking day number compares true. Day 1 is the first day; each sleep starts the next |
| `story_complete` | optional `value` (default true) | The ending was reached (`complete_story`, D-034) |
| `reentry_ready` | optional `value` (default true) | Reentry readiness is at the tuning threshold, so the next sleep brings a dream (D-044). Use it for "ready to return" feedback; the numbers stay in tuning |

`cmp` is one of `==`, `!=`, `<`, `<=`, `>`, `>=`. Understanding domains (provisional): `observacion`, `escucha`, `expresion`, `interpretacion`. Mastery skills: `recognition`, `listening`, `supported_recall`, `independent_recall`, `transfer`, `retention`.

Where mastery evidence comes from (D-024): typed answers in input nodes and in encounters after Hablar. An accepted answer raises `supported_recall` for its formulation, intent and the formulation's `lexicon` units, and `independent_recall` too when no hint was on screen. `transfer` grows when an intent succeeds in a new dialogue or encounter, `retention` when it succeeds again after a stretch of play time. Misses and unclear answers never lower anything (D-045): a non-match may be a valid answer the lexicon does not list. `recognition` and `listening` have no evidence source yet, so conditions on them stay false. List `lexicon` refs on formulations so units get credit.

```json herencia:condition
{
  "op": "all",
  "of": [
    { "op": "flag", "flag": "pdp.flag.bought_bread", "value": true },
    { "op": "not", "condition": { "op": "quest_status", "quest": "pdp.qst.pan", "status": "completed" } }
  ]
}
```

Guidance: gate on facts the player caused (flags, outcomes, guide parts), not on counts of attempts. Use `mastery` only for adaptive extras such as hints or bonus lines, never to block progress.

### 5.2 Critical path

Mark main-path quests with `"critical": true` (section 7.5) and main-path exits likewise (section 7.9). Their conditions (`start_when`, objective `complete_when`, stage `next` conditions, exit `conditions`) are checked by the validator (D-036), error `E_CRITICAL_GATE`:

- no `mastery` condition, anywhere in the tree (also under `not`);
- no `guide_unlocked` condition (no specimen or Field Guide gates);
- no success-only encounter gates: an `encounter_outcome` must sit in an `any` whose `encounter_outcome` siblings name every outcome of that encounter. The `next` transitions of one stage count together, so one branch per outcome is fine.

Side content stays free to use any condition.

## 6. Effects

Effects are lists of objects with an `op`, applied in order.

| `op` | Fields | Does |
|---|---|---|
| `set_flag` | `flag`, `value` | Sets a flag |
| `set_counter` | `counter`, `value` | Sets a counter, clamped to its declared `min` and `max` |
| `add_counter` | `counter`, `amount`, `grant` | Adds to a counter once per grant |
| `set_quest_status` | `quest`, `status`: `active`, `completed`, `failed` | `active` starts an inactive quest at its `start` stage; otherwise no change |
| `set_quest_stage` | `quest`, `stage` | Moves an active or inactive quest to that stage |
| `unlock_guide` | `entry`, optional `part`, optional `quiet` | Discovers the entry, and unlocks the part if given. With `quiet: true` the part shows no "new" marker (D-035) |
| `grant_understanding` | `domain`, `amount` (1+), `grant` | Raises Understanding once per grant |
| `adjust_relationship` | `character`, `amount`, `grant` | Changes a relationship score once per grant |
| `adjust_reentry` | `amount`, `grant` | Changes dream reentry readiness once per grant |
| `travel` | `to`: `{map, spawn}` | Moves the player there when the conversation or encounter ends (D-032) |
| `sleep` | `dream`, `morning`: `{map, spawn}` | Ends the waking day. If the night brings a dream (reentry readiness, D-029), the player travels to `dream` (a `dream` realm map) and later wakes at `morning`; otherwise straight to `morning` (a `waking` map) |
| `spend_time` | `hours` (1 to 24), optional `kind` | Spends waking hours on an in-game activity and restores reentry readiness at the tuning rate for `kind` (`reentry.per_hour`, default rate if absent). Does nothing while dreaming or when the day has fewer hours left. Repeatable by design, no grant (D-044) |
| `wake` | none | Ends the dream on purpose and returns to the `morning` spot. Lucidity 0 in a dream encounter does the same (forced wake) |
| `complete_story` | `to`: `{map, spawn}` | Records that the ending was reached (saved) and moves the player to where post-ending free play starts (D-034) |

### 6.1 Idempotency

Every effect is safe to apply twice. `set_*` and `unlock_guide` are naturally idempotent. Ops that add or reward carry a **grant**: a unique ID that the runtime records the first time the effect applies and never applies again, across reloads, revisits and replays. A grant ID may appear on exactly one effect across all packs (the validator enforces this).

```json herencia:effect
{ "op": "add_counter", "counter": "pdp.ctr.coins", "amount": -2, "grant": "pdp.grant.compra_pan" }
```

```json herencia:effect
{ "op": "sleep", "dream": { "map": "exm.map.niebla", "spawn": "llegada" }, "morning": { "map": "exm.map.casa", "spawn": "cama" } }
```

Consequence for authors: a repeatable reward needs a different design (a flag-gated branch, or a new grant per occurrence). Ask before relying on repeats.

The one deliberate exception is `spend_time` (D-044): it is the repeatable waking activity, and the day's hour budget bounds it, not a grant. `adjust_reentry` stays one-time, so never use it as the recovery path. A reliable recovery spot is an object (a bed, a desk, a garden bench) whose dialogue branches on `reentry_ready`, applies `spend_time` when not ready, and says when the player is ready to sleep; the engine tests that one waking day of `rest` always lifts readiness from the forced-wake floor to the threshold.

### 6.2 State declarations

Flags and counters must be declared before use. Unused declarations are a warning.

```json herencia:state
{
  "kind": "state",
  "schema_version": "0.1",
  "flags": [{ "id": "exm.flag.f01" }],
  "counters": [{ "id": "exm.ctr.c01", "default": 0, "min": 0, "max": 10 }]
}
```

Tuning numbers (time budget, Lucidity drain, reentry cost, meter thresholds and starting values) belong in engine config, not content. Content may use small authored integers in conditions and deltas; their scale will be fixed by the tuning profiles.

## 7. Content kinds

### 7.1 Characters

`id`, `name` (string key), optional `portrait` (asset), `sprite` (sprite ID) and `tags`. Every speaker and participant must be a character.

### 7.2 Dialogue

A dialogue is a graph of nodes with a `start` node. Optional on the dialogue: `conditions` (when it may start), `participants` (characters), `fragment`, `tags`.

| Node `type` | Required fields | Behavior |
|---|---|---|
| `line` | `text`, `next` | Shows a line. Optional `speaker`, `variants`, `variant_mode`, `audio` |
| `choice` | `options` (each `text`, `next`) | Player picks an option. An option whose `conditions` are false is hidden |
| `input` | `accept`, `on_unclear`, `on_unmatched` | Player answers in Spanish (8). Optional `speaker`, `prompt`, `hints`, `menu` (a `choice` node: "Elegir", D-045) |
| `branch` | `branches` (each `if`, `next`), `else` | First branch whose `if` is true, else `else` |
| `effects` | `effects`, `next` | Applies effects |
| `encounter` | `encounter`, `next` | Runs an encounter, then continues |
| `stage` | `actions`, `next` | Plays staging actions on the current map (D-039), then continues |
| `view` | `next`, and `image` or `text` | Full-screen illustration and/or readable text (D-039), then continues |
| `call` | `dialogue`, `next` | Runs a fragment, then continues at `next` |
| `jump` | `dialogue` | Continues in another dialogue (no return) |
| `end` | | Ends the dialogue, or returns from a fragment |

Every node may also carry `effects` (applied on entering the node) and `tags`.

Rules:

- **`input` routing.** `accept` lists intents and where each leads. `on_unclear` is where an uncertain match goes: it must lead to clarification and must never cost the player anything. `on_unmatched` is for clear input that matches no accepted intent (a gentle "¿Mande?" and a retry is typical). An `accept` entry whose `conditions` are false counts as not accepted.
- **Display language (D-047).** A dialogue may set `locale`: `es-MX` (default) or `en`. Lines, prompts, choices, hints and view titles of that dialogue show in that locale, for scenes in the player's home language (the US opening). The other locale stays in the strings files as data, and views keep their English toggle. Fragments use their own `locale`, so set it on each dialogue of a home-language scene.
- **Choose instead (D-045).** `menu` names a `choice` node in the same dialogue (`E_INPUT_MENU` otherwise). While the input is open the player can press "Elegir" (Tab on a keyboard) to leave typing for that menu at any time; nothing is recorded. List the same meanings there, so typing is never required. Required-result exchanges stay menu-first (choice, then an optional typed branch); `menu` lets the typed branch hand back without typing a wrong answer first. In canonical packs every input needs `menu` (`W_INPUT_NO_MENU`) and every accepted intent needs a match test case expecting it (`W_INPUT_UNTESTED`), D-048. The button stays reachable over any phone keyboard: when the compact typing view has no room for its header, Salir and Elegir move into the field row beside Decir.
- **Fragments.** Mark reusable exchanges (clarifications, shared greetings) `"fragment": true` and reach them with `call`. A fragment ends at `end`, which returns to the caller.
- **Variation.** `variants` lists extra string keys; `text` is the first variant. `variant_mode` is `cycle` (default) or `random_no_repeat`.
- **Hints** are optional and tiered (`tier` 1 gentle to 3 explicit). They are shown only when the player enables hints and must never be required to progress.
- Every node should be reachable from `start`, and an `end` or `jump` should be reachable (warnings otherwise).
- **Slot routing (D-040).** An `accept` entry may add `slots`: slot name to value ID (`value` on the slot values in the lexicon, section 7.6). It is taken only when the typed answer used those values; list it before a plain entry for the same intent, which then catches the other values. Unknown names or values are `E_SLOT_VALUE`.
- **Staging (D-039).** `actions` run in order. `do` is one of: `face` (`who`, `facing`), `move` (`who`, `to`: walks in a straight line, columns first, then rows; no pathfinding or collision), `place` (`who`, `to`: jumps there), `fade` (`color` `black` or `clear`, optional `seconds`, default 0.5), `wait` (`seconds`, up to 10). `who` is `player` or the local ID of a character placement on the map where the dialogue plays. Moved characters stay where staging left them until the map is rebuilt (travel, load). A missing field is `E_STAGE_ACTION`. A fade left on black clears when the conversation ends. Placement and object conditions are re-checked after each `fade` and when the stage node ends (D-044): set the state in an earlier `effects` node, then fade to black and back, and the prepared props or a departing character change while the screen is dark.
- **Views (D-039).** `image` is a pack asset (for example `assets/guide/...` or `assets/ui/...`), drawn at the largest whole-number scale that fits. `text` is a string key shown as a readable (a sign, note or document) with an optional `title`; the player can switch to the English scaffold of the same key at any time, and that is never scored.

```json herencia:dialogue
{
  "kind": "dialogue",
  "schema_version": "0.1",
  "dialogues": [
    {
      "id": "pdp.dlg.ejemplo",
      "start": "pide",
      "participants": ["pdp.chr.vendedora"],
      "nodes": [
        { "id": "pide", "type": "input", "speaker": "pdp.chr.vendedora",
          "accept": [{ "intent": "pdp.int.request_item", "slots": { "item": "pan" }, "next": "cartel" },
                     { "intent": "pdp.int.request_item", "next": "fin" }],
          "on_unclear": "aclara", "on_unmatched": "mande",
          "hints": [{ "id": "h1", "text": "pdp.str.hint_pedido_1", "tier": 1 }] },
        { "id": "cartel", "type": "view", "title": "pdp.str.cartel_titulo", "text": "pdp.str.cartel_texto", "next": "camina" },
        { "id": "camina", "type": "stage", "next": "fin", "actions": [
          { "do": "face", "who": "player", "facing": "up" },
          { "do": "move", "who": "vendedora", "to": [4, 2] },
          { "do": "fade", "color": "black", "seconds": 0.5 },
          { "do": "wait", "seconds": 0.5 },
          { "do": "fade", "color": "clear" }] },
        { "id": "aclara", "type": "call", "dialogue": "pdp.dlg.aclarar", "next": "pide" },
        { "id": "mande", "type": "line", "speaker": "pdp.chr.vendedora", "text": "pdp.str.tienda_mande", "next": "pide" },
        { "id": "fin", "type": "end" }
      ]
    }
  ]
}
```

### 7.3 Encounters

Encounters are turn-based communication challenges, not combat. The six progression systems stay separate: learner mastery, Understanding, mutual understanding (encounter meter), tension (encounter meter), Lucidity (encounter meter, dream stability) and reentry readiness.

| Field | Rule |
|---|---|
| `mode` | `spoken`, `nonverbal` or `mixed`. Nonverbal encounters should not react to intents |
| `commands` | Subset of `observar`, `escuchar`, `preguntar`, `hablar`, `persuadir`, `calmar`, `aclarar`, `defender`, `objeto`, `retirarse`. Include `retirarse` |
| `participants` | Characters |
| `tuning_profile` | Name of an engine tuning profile (default `default`). Sets starting meters and thresholds |
| `intro` | String key |
| `observations` | `id`, `text`, optional `command` (`observar` default, or `escuchar`), `conditions`, `deltas`, `effects` |
| `responses` | `id`, `trigger` (exactly one of `intent` or `command`), optional `conditions`, `reply`, `deltas`, `effects`, `resolve` |
| `on_unclear` | `reply` only. **Required** for spoken and mixed encounters. No deltas allowed: uncertain recognition is never penalized |
| `on_unmatched` | `reply`, optional `deltas` (an unrelated answer may raise tension) |
| `hints` | As in dialogue |
| `ally_hint` | Optional `{ character, text, conditions }`: one line from an ally, spoken before the intro when `conditions` hold (for example a flag that the ally is with the player). It changes no meter. Conditions cannot read meters or observations. Warning if the ally is also a participant (D-033) |
| `outcomes` | 1+; see below |

`deltas` holds integer changes to `tension`, `mutual_understanding` and `lucidity`.

**Outcomes.** Each has `id`, `result` and either a `when` condition or a response that `resolve`s to it. After each turn the runtime picks, among outcomes whose `when` is true, the highest `priority` (default 0; ties go to the first listed); a response with `resolve` ends the encounter with that outcome immediately. Lucidity reaching zero ends a dream encounter by waking, handled by the engine. Outcome fields are independent:

| `result` field | Values |
|---|---|
| `communication` | `understood`, `partially_understood`, `misunderstood`, `not_attempted` |
| `objective` | `achieved`, `partial`, `not_achieved`, `not_applicable` |
| `safety` | `safe`, `withdrew`, `escalated` |
| `relationship` | List of `{ character, delta }` |
| `evidence` | List of `{ entry, part }` Field Guide parts this outcome reveals (unlocked when the outcome occurs) |
| `revisitable` | Boolean |

Design rules (from the agreed design, partly enforced):

- Understood refusal and safe withdrawal are valid outcomes. Offer `retirarse` and give it a response that resolves to a `withdrew` outcome. The validator warns when `retirarse` is missing or no outcome has safety `withdrew`.
- Prefer several valid paths to `objective: achieved`. Avoid a single correct phrase.
- Nonverbal observation encounters resolve through observations and commands only.
- Recovery after failure must be possible through in-game activities. Never require real-world waiting.

```json herencia:encounters
{
  "kind": "encounters",
  "schema_version": "0.1",
  "encounters": [
    {
      "id": "pdp.enc.ejemplo",
      "mode": "mixed",
      "participants": ["pdp.chr.criatura_a"],
      "commands": ["observar", "hablar", "retirarse"],
      "observations": [{ "id": "o1", "text": "pdp.str.puente_obs_postura" }],
      "responses": [
        { "id": "r1", "trigger": { "intent": "pdp.int.reassure" }, "deltas": { "tension": -1, "mutual_understanding": 1 } },
        { "id": "r2", "trigger": { "command": "retirarse" }, "resolve": "retirada" }
      ],
      "on_unclear": { "reply": "pdp.str.puente_unclear" },
      "on_unmatched": { "reply": "pdp.str.puente_unmatched", "deltas": { "tension": 1 } },
      "outcomes": [
        { "id": "paso", "when": { "op": "meter", "meter": "mutual_understanding", "cmp": ">=", "value": 2 },
          "result": { "communication": "understood", "objective": "achieved", "safety": "safe", "revisitable": true } },
        { "id": "retirada",
          "result": { "communication": "partially_understood", "objective": "not_achieved", "safety": "withdrew", "revisitable": true } }
      ]
    }
  ]
}
```

### 7.4 Field Guide

An entry (`id`, `category`: `fauna`, `flora`, `fungi`, `place`, `other`; `name`; optional `number`) holds three layers that never overwrite each other:

| Layer | Part fields | Meaning |
|---|---|---|
| `original` | `id`, `topic`, `text` | The father's account |
| `evidence` | plus `source` (`observation`, `dialogue`, `encounter`, `other`), optional `supports` and `contradicts` (original part IDs) | What the player found |
| `revised` | plus `based_on` (evidence part IDs, 1+) | The player's interpretation |

Topics: `habitat`, `appearance`, `behavior`, `diet`, `approach`, `ecology`, `other`.

Also: `quiet` (entry-level: its parts never show the "new" marker, D-035; per unlock use `unlock_guide` with `quiet`), `illustrations` (`id`, `asset`, optional `layer` `original` or `player`); the Guide screen draws the most advanced unlocked plate, `player` over `original` because a player plate already contains the original drawing, at 1:1 below the entry heading, centered in the 406x300 page and scrolling with the text; export plates at 352x264 to match the pilot), `manifestations` (`id`, `when`: waking-world changes, stated as conditions only), `vocabulary` (unit or intent IDs), `encounters`, `tags`.

Every part and illustration unlocks independently, through `unlock_guide` effects or outcome `evidence`. A part that nothing unlocks is a warning. Partial discovery, contradiction and uncertainty are expected; a revised part may coexist with a contradicting original part forever. The schema deliberately has no field that explains the realm or settles why things manifest.

### 7.5 Quests

`id`, `title`, `start` (stage), `stages` (1+), optional `start_when`, `on_complete`, `critical` (main path, section 5.2), `tags`.

| Stage field | Rule |
|---|---|
| `id`, `summary` | Local ID, string key |
| `on_enter` | Effects when the stage is entered |
| `objectives` | `id`, `text`, `complete_when`, optional `optional` |
| `next` | `{ stage, when }` transitions; the first whose `when` is true is taken |
| `terminal` | `completed` or `failed`. Terminal stages have no `next` |

A quest starts through `start_when` or a `set_quest_status` / `set_quest_stage` effect (warning if neither exists). Every non-terminal stage needs a way forward and every quest needs a terminal stage (errors). `on_complete` runs when a `completed` terminal stage is reached. Do not encode acts, chapters or regions; use `tags`.

### 7.6 Lexicon

Three separate objects, as agreed:

**Lexical unit**: `id`, `lemma`, `pos` (`noun`, `verb`, `adjective`, `adverb`, `pronoun`, `determiner`, `preposition`, `conjunction`, `interjection`, `number`, `phrase`, `other`), `gloss` (string key), `usage`, `difficulty` (1 to 5), `review_status`, optional `gender` (`m`, `f`, `mf`), `tags`.

**Communicative intent**: `id`, `meaning` (string key), `function` (local-ID style label such as `greeting`, `request`, `repair`), `formulations` (1+), optional `difficulty`, `tags`. Target 3 to 5 formulations for simple intents, 5 to 8 for common ones, 8 to 12 for complex ones.

**Surface formulation**: `id`, `text`, `formality` (`formal`, `informal`, `neutral`), `register` (`colloquial`, `neutral`, `polite`, `formal`), `usage` (`mx_common`, `mx_regional`, `pan_hispanic`, `non_mx`), `difficulty`, `review_status`, optional `meaning` (if it differs from the intent), `negated`, `lexicon` (unit IDs), `slots`, `audio`, `tags`.

`review_status` is `draft`, `reviewed` or `native_verified`. All new Spanish starts as `draft`. Only a real native speaker's review may set `native_verified`.

**Slots** are controlled templates. Write `{name}` in `text` and list every allowed value with its own agreement data (`gender` `m`, `f`, `n`; `number` `sg`, `pl`; optional `lexicon`). There is no automatic agreement in v1: if articles or adjectives must agree, list the agreed forms as separate values or separate formulations. Give a value a `value` ID (local-ID style, unique within its slot) when the answer should lead somewhere specific: `input` nodes route on it (section 7.2, D-040). Agreed forms of one item share one `value` ID across formulations, so "el pan" and "un pan" both route as `pan`.

```json herencia:lexicon
{
  "kind": "lexicon",
  "schema_version": "0.1",
  "intents": [
    {
      "id": "exm.int.i01",
      "meaning": "exm.str.int_i01",
      "function": "request",
      "formulations": [
        { "id": "exm.frm.i01_a", "text": "Quiero {item}, por favor", "formality": "neutral", "register": "polite",
          "usage": "pan_hispanic", "difficulty": 2, "review_status": "draft",
          "slots": [{ "name": "item", "values": [
            { "text": "el pan", "gender": "m", "number": "sg", "value": "pan" },
            { "text": "las tortillas", "gender": "f", "number": "pl", "value": "tortillas" }
          ] }] }
      ]
    }
  ],
  "minimal_pairs": [{ "id": "exm.mp.si", "forms": ["si", "sí"] }]
}
```

### 7.7 Match tests

Deterministic intent-matching cases. Write them for every intent you author, including negative cases.

| Field | Rule |
|---|---|
| `id` | Local ID |
| `input` | What a player might type |
| `candidates` | Optional: the intents in play (like an `input` node's `accept`). Default: all visible intents |
| `expect` | Exactly one of `{ "intent": id }` or `{ "result": "no_match" }` or `{ "result": "unclear" }` |

`unclear` cases document inputs that need fuzzy matching (typos, near misses). They are recorded and skipped until the fuzzy matcher exists, then they must pass.

```json herencia:match_tests
{
  "kind": "match_tests",
  "schema_version": "0.1",
  "cases": [
    { "id": "pedido", "input": "Quiero un pan, por favor", "expect": { "intent": "pdp.int.request_item" } },
    { "id": "negacion", "input": "entiendo", "expect": { "result": "no_match" } },
    { "id": "tipografico", "input": "grasias", "expect": { "result": "unclear" } }
  ]
}
```

### 7.8 Sprites and tilesets

See [art-asset-contract.md](art-asset-contract.md) sections 2 to 9 for sheet layout, anchors, footprints, animation, autotiling, layers, import settings, naming and validation.

### 7.9 Maps

A map is one area (D-026). Coordinates are `[column, row]` tile cells from the top left; a character or the player stands on the cell, feet near its bottom edge.

| Field | Meaning |
|---|---|
| `id` | Map ID (`<ns>.map.<name>`) |
| `tileset` | Optional tileset ID; without one the engine draws placeholder terrain |
| `terrain` | One string per row, all the same length. `#` solid (water with a tileset), `.` grass, `,` path, `T` tree (trunk on this cell, crown on the cell above), `O` bush (solid) |
| `legend` | Optional (D-049). Array of `{char, terrain, solid, surface}`: with a tileset, `#`, `.`, `,` and lowercase letters paint the named tileset terrain. Later entries draw over earlier ones where a corner16 block joins them (either direction; list a solid terrain before its walkable neighbour so the drawn edge stays inside collision); terrains without a block meet at hard cell edges. `#` is always solid; `solid: true` makes another character block. `surface` (`grass` or `path`) picks footsteps. Ground tiles of a terrain that set `weight` are mixed per cell as variants. `T` and `O` keep their prop meaning. `E_MAP_LEGEND` (character without an entry), `E_MAP_TERRAIN` (terrain not in the tileset or without a full tile), `E_MAP_TILESET` (legend without a tileset). Ground rules (D-059): `speed` (0.2 to 1.5, share of walking speed) and `cover` (`{color, height}`, ground drawn over the feet, like tall grass) on walkable characters; `drop: "down"` on a solid character makes a ledge the player hops down by pushing against it, never back up. `E_MAP_GROUND` (speed or cover on solid ground, drop that is not solid), `E_MAP_DROP` (a drop lands on no open ground), `W_MAP_DROP` (no open ground above a drop) |
| `spawns` | `{id, cell, facing}`: where the player can arrive. 1+ |
| `start` | Spawn used when the player enters without a named spawn |
| `placements` | `{id, character, cell, facing, dialogue or encounter, conditions}`: who stands where and what talking to them starts. With `conditions`, the character is there only while they hold |
| `realm` | `waking` (default) or `dream`. Exits connect maps of the same realm (`E_MAP_REALM`); crossing realms happens through `sleep` and `wake` (section 6, D-032) |
| `exits` | `{id, cell, size, to, spawn, conditions, critical, closed_dialogue}`: stepping into the `size` rectangle (default 1x1) moves the player to spawn `spawn` of map `to` while `conditions` hold. Arriving on an exit cell does not trigger it until the player steps off. `critical` marks a main-path exit (section 5.2). `closed_dialogue` plays once per visit when the player steps on the exit while its conditions fail: a known closed route says so (D-037) |
| `objects` | `{id, cell, size, tile or sprite, animation, solid, dialogue or encounter, conditions}`: things the player inspects (D-037). Talking near the object's cells starts its dialogue or encounter. `tile` (a tile of the map's tileset) is drawn while the object is present; `solid` blocks movement. `sprite` (a `creature` or `prop` sprite, D-054) is drawn instead of a tile, y-sorted with characters, its anchor on the bottom edge of the object's cells, centered, showing the first frame of `animation` (default `idle`); collision still comes from `solid` and the cells, so size the object to the sprite's ground contact. With `conditions`, the object is there only while they hold |
| `triggers` | `{id, on, cell, size, dialogue or encounter, conditions, once}`: scenes that start by themselves (D-038). `on` is `enter` (when the player arrives on the map, also after a load), `ready` (whenever the player is free on the map: after arriving, after any conversation, after a load) or `step` (when the player walks into `cell`/`size`). `once` (default true) triggers never play again after they start, even if the player leaves early (saved). A repeating trigger waits for its conditions to fail before it can fire again; a repeating `step` trigger also rearms when the player steps off its cells (D-044), so a hazard or wrong turn answers every time |
| `tiles` | `{tile, cells, solid}`: authored tiles of the map's tileset on the tile's own layer (D-041): `ground` replaces the painted terrain (`solid` makes the cells block), `ground_detail` is a decal, `objects` is a y-sorted prop with its tileset collision (base at the cell, taller tiles reach up), `overhead` covers characters |
| `auto_decals` | Default true: scatter the tileset's decals on open grass and paths. Turn off for hand-dressed maps |

Facing is `up`, `down`, `left` or `right` (default `down`). Spawns and placements must be on walkable cells (`.` or `,`, not under a solid authored tile); two placements without conditions may not share a cell. Spawn, placement, exit, object and trigger IDs share one namespace per map. An exit needs at least one walkable cell (`W_MAP_EXIT_BLOCKED`): the player has to stand on it. Only one trigger plays at a time, the first ready one in list order (`enter` before `ready`). Areas, music and region membership are not tied to maps: the engine audio config names the music per area.

```json herencia:maps
{
  "kind": "maps",
  "schema_version": "0.1",
  "maps": [
    {
      "id": "exm.map.plaza",
      "tileset": "exm.ts.plaza",
      "terrain": ["######", "#.T..#", "#.,,.#", "######"],
      "start": "entrada",
      "spawns": [{ "id": "entrada", "cell": [1, 2], "facing": "right" }],
      "placements": [
        { "id": "vendedor", "character": "exm.chr.vendedor", "cell": [4, 2], "facing": "left", "dialogue": "exm.dlg.puesto" },
        { "id": "visita", "character": "exm.chr.visita", "cell": [3, 1], "dialogue": "exm.dlg.visita",
          "conditions": { "op": "flag", "flag": "exm.flag.feria", "value": true } }
      ],
      "objects": [
        { "id": "cartel", "cell": [2, 1], "tile": "letrero", "solid": true, "dialogue": "exm.dlg.cartel" }
      ],
      "triggers": [
        { "id": "llegada", "on": "enter", "dialogue": "exm.dlg.llegada" },
        { "id": "aviso", "on": "step", "cell": [3, 2], "dialogue": "exm.dlg.aviso",
          "conditions": { "op": "quest_stage", "quest": "exm.qst.feria", "stage": "buscar" } }
      ],
      "tiles": [{ "tile": "toldo", "cells": [[4, 1]] }],
      "exits": [
        { "id": "a_calle", "cell": [5, 2], "to": "exm.map.calle", "spawn": "desde_plaza",
          "conditions": { "op": "flag", "flag": "exm.flag.calle_abierta", "value": true },
          "closed_dialogue": "exm.dlg.calle_cerrada" }
      ]
    }
  ]
}
```

### 7.10 World catalog

Intake format for the World Architect (D-030). A catalog of IDs and relationships, not runtime content: the engine does not read it yet, so nothing here changes gameplay. Entries can be listed before any map, character or art exists (`status: planned`) and gain links (`maps`, `map`, `character`, `guide_entry`, `encounters`, `sprite`) as content is authored. Every link given must resolve. `name` is an optional text key; without it, nothing needs a string. All groups are optional and share the pack's ID space.

| Group | Required | Optional |
|---|---|---|
| `regions` | `id`, `realm` (`waking`, `dream`) | `parent` (region, same realm), `maps`, `name`, `status`, `tags` |
| `locations` | `id`, `region`, `type` (`settlement`, `building`, `landmark`, `wild`, `route`, `other`) | `map`, `name`, `status`, `tags` |
| `inhabitants` | `id`, `home` (location or region), `role` (free label) | `character`, `recurring`, `name`, `status`, `tags` |
| `specimens` | `id`, `category` (`creature`, `wildlife`, `flora`, `fungi`, `other`), `realm` (`waking`, `dream`, `both`), `regions` | `guide_entry`, `encounters`, `sprite`, `name`, `status`, `tags` |
| `discoveries` | `id`, `location`, `type` (`view`, `lore`, `specimen`, `item`, `shortcut`, `other`) | `specimen`, `optional` (default true), `name`, `status`, `tags` |

`status` is `planned` (default meaning: counted, not yet written), `draft` or `approved`. Validator rules: a specimen's regions must be in its realm unless it is `both` (`E_WORLD_REALM`), a parent region must be in the same realm, a map belongs to at most one region (`E_WORLD_MAP_REGION`), and a `specimen` discovery should name its specimen (`W_DISCOVERY_SPECIMEN`). The validator report counts each group per pack. Sealed packs are redacted as usual.

```json herencia:world
{
  "kind": "world",
  "schema_version": "0.1",
  "regions": [
    { "id": "exm.reg.valle", "realm": "waking", "status": "draft", "maps": ["exm.map.plaza"] },
    { "id": "exm.reg.niebla", "realm": "dream" }
  ],
  "locations": [
    { "id": "exm.loc.plaza", "region": "exm.reg.valle", "type": "settlement", "map": "exm.map.plaza" }
  ],
  "inhabitants": [
    { "id": "exm.inh.vendedor", "character": "exm.chr.vendedor", "home": "exm.loc.plaza", "role": "merchant", "recurring": true }
  ],
  "specimens": [
    { "id": "exm.spc.colibri", "category": "wildlife", "realm": "waking", "regions": ["exm.reg.valle"], "status": "planned" },
    { "id": "exm.spc.flor", "category": "flora", "realm": "both", "regions": ["exm.reg.valle", "exm.reg.niebla"] }
  ],
  "discoveries": [
    { "id": "exm.dsc.mirador", "location": "exm.loc.plaza", "type": "view" }
  ]
}
```

### 7.11 Curriculum inventory

Intake format for the Curriculum Manager (D-030). Stages are planning labels, never gates: the engine does not read this file, and no condition can refer to a stage, competency or target. Progression stays on world facts (section 5).

- `stages`: `{id, order, band, name}`. `order` is unique; `band` is a free label such as `P0` to `P5` from the Curriculum Architecture proposal (PR 33) once accepted.
- `inventory`: one row per lexical unit or intent: `{ref, type, stage, tier, status, targets}`. `ref` is the lexicon ID; it may be undefined while `status` is `planned` (the default), must resolve once `authored`, and must have the declared `type` (`unit` or `intent`). A ref appears once. `tier` is `core`, `familiar` or `receptive` (receptive items are never required).
- `targets`: planning mastery targets against the LearnerModel skills of D-024 (`recognition`, `listening`, `supported_recall`, `independent_recall`, `transfer`, `retention`), `score` 0 to 1 on the same scale the engine keeps, optional `by_stage`. Informational only. Recognition and listening have no evidence source yet (section 5).
- `competencies`: `{id, domain, stage, items}`. `domain` is a free label; `items` are inventory refs.

Validator rules: `E_CURRICULUM_ORDER` (duplicate stage order), `E_CURRICULUM_DUPLICATE` (ref listed twice), `E_CURRICULUM_ITEM` (competency item not in the inventory), `E_REF_MISSING` (authored ref undefined), `E_REF_TYPE`, `W_CURRICULUM_STATUS` (planned ref already defined), `W_CURRICULUM_ORDER` (target stage before the first stage), `W_CURRICULUM_TIER` (production target on a receptive item). The report shows inventory counts by tier and status, so coverage can be discussed in counts.

```json herencia:curriculum
{
  "kind": "curriculum",
  "schema_version": "0.1",
  "stages": [
    { "id": "exm.stg.p0", "order": 0, "band": "P0" },
    { "id": "exm.stg.p1", "order": 1, "band": "P1" }
  ],
  "competencies": [
    { "id": "exm.cmp.saludar", "domain": "interaction_initiation", "stage": "exm.stg.p0", "items": ["exm.int.saludar", "exm.lex.hola"] }
  ],
  "inventory": [
    { "ref": "exm.int.saludar", "type": "intent", "stage": "exm.stg.p0", "tier": "core", "status": "authored",
      "targets": [{ "skill": "supported_recall", "score": 0.6 }, { "skill": "independent_recall", "score": 0.5, "by_stage": "exm.stg.p1" }] },
    { "ref": "exm.lex.hola", "type": "unit", "stage": "exm.stg.p0", "tier": "core", "status": "authored" },
    { "ref": "exm.int.repetir", "type": "intent", "stage": "exm.stg.p1", "tier": "core" }
  ]
}
```

### 7.12 Stage checkpoints

Test-only planning data (D-043) in `checkpoints/*.json`. The engine never reads it and builds leave it out. Each checkpoint names a story state and what must be reachable in it, and `python tools/reachability.py` walks the maps under that state.

| Field | Meaning |
|---|---|
| `id` | Checkpoint ID (`<ns>.cp.<name>`) |
| `state` | Values that differ from the defaults: `flags`, `counters`, `quests` (`{status, stage}`), `encounter_outcomes`, `relationships`, `story_complete`, `world_mode`, `day`. Everything else is at its default |
| `start` | `{map, spawn}` where the player stands |
| `reach` | Targets that must be reachable: `{map}`, or `{map, spawn}`, `{map, placement}` (within talking range) or `{map, object}` (within inspecting range). Add `"closed": true` for a known closed route that must NOT be reachable in that state (`E_REACH_OPEN`) |
| `return_to` | Optional `{map, spawn}` safe point (lodging, a reentry spot) that must be reachable again from every map reached |

The tool floods walkable cells (blocked by solid tiles, solid objects and characters that are present), follows exits whose conditions hold, and reports `E_REACH_MAP`, `E_REACH_SPAWN`, `E_REACH_PLACEMENT`, `E_REACH_OBJECT`, `E_REACH_ABSENT` (the target is not present in that state), `E_REACH_INERT` (an object with nothing to inspect), `E_REACH_RETURN` and `E_REACH_OPEN` (a `closed` target was reachable). Conditions on learner mastery, the Field Guide or encounter meters read as false. It does not search combinations: list one checkpoint per state that matters (each main-path stage, after withdrawal or refusal, after a forced wake, after the ending). Output carries checkpoint and target IDs and codes only; sealed IDs are hashed unless `--reveal`.

```json herencia:checkpoints
{
  "kind": "checkpoints",
  "schema_version": "0.1",
  "checkpoints": [
    {
      "id": "exm.cp.feria_buscar",
      "state": { "quests": { "exm.qst.feria": { "status": "active", "stage": "buscar" } } },
      "start": { "map": "exm.map.plaza", "spawn": "entrada" },
      "reach": [{ "map": "exm.map.plaza", "placement": "vendedor" }, { "map": "exm.map.calle" }],
      "return_to": { "map": "exm.map.plaza", "spawn": "entrada" }
    }
  ]
}
```

### 7.13 Routines

`routines/*.json` (D-057, engine notes in [routines.md](routines.md)). A **clock** names the parts of the day; a **crowd** is everyone who lives on one map (points are `[column, row]` cells) or one painted section (points are `[x, y]` section pixels), with their routines. Busy places get many background people and only a few to talk to.

| Field | Meaning |
|---|---|
| clock `id`, `day_s`, `start_hour` | Clock ID (`<ns>.clock.<name>`), real seconds in one looping day, where the day starts (0 to 1) |
| clock `phases` | `[{name, at}]` in order through the day (0 to 1). Before the first it is `day`. Painted areas darken through `dusk`, are dark at `night`, brighten through `dawn` |
| clock `lamps` | `{on, off}`: street lamps come on one by one from `on` and go out at `off` |
| crowd `id`, `clock` | Crowd ID (`<ns>.crowd.<name>`) and its clock. One crowd per map or section |
| crowd `map` or `section` | Where it lives (exactly one) |
| crowd `places` | Named lists of points; a step that goes to a place picks one at random |
| person `id`, `sprite`, `character` | Local ID; sprite (or the character's sprite) |
| person `dialogue` | Makes them talkable. Without it they are background |
| person `greet`, `speed`, `tint`, `scale` | Line said when the player stops near them, walking speed (px/s, default 50), colour tint, size |
| person `required` | A contact the story needs: never goes indoors, never leaves its frontage |
| person `start`, `routine` | Start point or place; steps for each part of the day (`day` required). Each list loops; a part without a list keeps the latest earlier one (D-072) |
| creature `id`, `character`, `kind`, `start`, `spots` | Animals on maps: `flock`, `grazer`, `hunter`, `thief`, `shy`; `notice` px, `prey`, `out`/`until` (0 to 1), `run`, `speed` |

Steps are `[op, args]`: `go` point or place; `wait` s; `work` s (busy in place); `look` up/down/left/right; `carry` item [colour] (`""` puts it down); `say` text key; `enter` s (goes indoors); `signal` name; `await` name s; `reply` text key (only if the await was answered); `near` px s (waits for the player); `drop` dx dy; `lamp` n; `dialogue` ID (changes their conversation); `chase` member s. Painted sections run `go`, `wait`, `work` and `look` for now, and people there walk straight from point to point.

The validator checks: arguments of every step (`E_ROUTINE_STEP`), places (`E_ROUTINE_PLACE`), parts of the day (`E_ROUTINE_PHASE`, `E_ROUTINE_CLOCK`), points inside and on open ground (`E_ROUTINE_BOUNDS`, `E_ROUTINE_BLOCKED`) and reachable from the person's start (`E_ROUTINE_UNREACHABLE`), straight painted walks that cross blocked ground (`W_ROUTINE_PATH`; on painted sections only `day` is walked from the start point, other parts start wherever the last left off and the engine finds the way), and the crowd limits in `game/config/tuning.json` `crowds`: talkable people who can be on one screen (`E_CROWD_TALKABLE`, start or any point they walk to) and people who start on one screen (`W_CROWD_DENSE`).

```json herencia:routines
{
  "kind": "routines",
  "schema_version": "0.1",
  "clocks": [
    { "id": "exm.clock.pueblo", "day_s": 360, "start_hour": 0.15,
      "phases": [{ "name": "dusk", "at": 0.55 }, { "name": "night", "at": 0.72 }, { "name": "day", "at": 0.97 }],
      "lamps": { "on": 0.6, "off": 0.96 } }
  ],
  "crowds": [
    {
      "id": "exm.crowd.plaza",
      "map": "exm.map.plaza",
      "clock": "exm.clock.pueblo",
      "places": { "bancas": [[4, 6], [9, 6]] },
      "people": [
        { "id": "vendedor", "character": "exm.chr.vendedor", "dialogue": "exm.dlg.vendedor", "required": true,
          "start": [3, 4], "routine": { "day": [["look", "down"], ["work", 6], ["go", [5, 4]], ["go", [3, 4]]] } },
        { "id": "paseante", "sprite": "exm.spr.vecina", "speed": 40, "start": "bancas",
          "routine": { "day": [["go", "bancas"], ["wait", 5]], "night": [["enter", 120]] } }
      ]
    }
  ]
}
```

## 8. Intent matching

The prototype uses authored intents only. No open-ended AI interpretation.

### 8.1 Normalization

Applied to both player input and formulation text (`tools/validator/herencia_validator/normalize.py` is the reference; the runtime must match it):

1. Unicode NFC, then case-folded.
2. Punctuation removed: `¿ ? ¡ ! . , ; : " ' ( ) « » …` and dashes.
3. Whitespace collapsed.
4. Accents removed from every word **except** words listed in any pack's `minimal_pairs`.
5. `ñ` is never changed.

So `¡Buenos DÍAS!` matches `buenos dias`, but `año` never matches `ano`, and with the `si`/`sí` pair declared, `si` and `sí` stay different.

### 8.2 Matching

1. Expand each formulation's slots into every listed value.
2. A player input matches an intent when its normalized form equals the normalized form of one of that intent's expanded formulations, among the candidate intents.
3. Exactly one intent matches: accepted. None: `on_unmatched`. Uncertain (future fuzzy match, low speech-recognition confidence): `on_unclear`, which asks for clarification and never penalizes.

### 8.3 Rules the validator enforces

| Rule | Code |
|---|---|
| Two formulations of different intents may not normalize to the same text when one pack can see both intents (the same pack, or both in one pack's dependency closure, D-046). Unrelated packs, such as the sandbox and a canonical language pack, may share a surface | `E_AMBIGUOUS_FORMULATION` |
| Duplicate formulations within one intent (same scope rule) | `W_DUPLICATE_FORMULATION` |
| Minimal pair forms must differ only by accents | `E_MINIMAL_PAIR` |
| Every `{slot}` used is declared, every declared slot is used | `E_SLOT` |
| The `negated` flag matches the presence of `no`, `nunca`, `jamás`, `tampoco`, `ni` | `W_NEGATION` |
| Every match test passes | `E_MATCH_TEST` |

### 8.4 Fuzzy matching (future)

When added, fuzzy matching must: try exact first; never cross negation (`entiendo` never matches `no entiendo`); never cross a minimal pair or `ñ`; route uncertainty to `on_unclear`. Your `unclear` match tests become its acceptance tests.

### 8.5 Reference test cases

`content/pueblo_de_pruebas/match_tests/basicos.json` covers: plain match, missing accents, capitals and punctuation, slot expansion, unlisted slot value (`no_match`), negation kept strict, minimal pair with and without accent, candidate restriction, and a pending typo case. Copy its patterns.

## 9. Validation

### 9.1 Running it

```
pip install -r requirements.txt
python tools/validate.py                              # validates content/
python tools/validate.py path/to/content              # a pack folder or a folder of packs
python tools/validate.py --strict                     # warnings fail too
python tools/validate.py --format json --output reports/validation.json
python tools/validate.py --schemas ../herencia/schemas ../herencia-content/content
```

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` bad arguments.

### 9.2 Reading a report

Each issue line is `SEVERITY CODE pack file#pointer [object id]: message`. The pointer is a JSON pointer into the file (for example `/dialogues/0/nodes/3/next`). Messages contain IDs, field names, schema rules and counts, never content text. The pack summary lists object counts, review status counts, string coverage, asset stats and match test results. Every code is listed in [validator.md](validator.md) and, for art, [art-asset-contract.md](art-asset-contract.md) section 10.

### 9.3 Spoiler safety

- Sealed packs are redacted by default: pack ID, every ID in its namespace, file names and author-chosen pointer segments appear as `sealed:<hash>`. Folder names (the content kind) stay visible so problems can still be located by kind.
- `--reveal` shows sealed IDs. Use it only where Matt will not see the output (never in CI logs, PRs or messages to Matt).
- A pack whose manifest is unreadable is treated as sealed.
- Reports never print display text, Spanish formulations, slot values or match test inputs, sealed or not. This is enforced by tests.

### 9.4 CI for herencia-content (setup needed)

`Herencia` is public (2026-12-21) and `herencia-content` stays private. The content workflow still checks `Herencia` out with the repository secret `HERENCIA_READ_TOKEN` (read-only Contents), set up while it was private; it can be dropped now. Then this workflow runs the validator, redacted, on PRs (not drafts) and pushes to main that change `content/` (the core of it; the live file also cancels replaced runs):

```yaml
name: Validate content
on:
  push:
    branches: [main]
    paths: ["content/**"]
  pull_request:
    paths: ["content/**"]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { path: content-repo }
      - uses: actions/checkout@v4
        with:
          repository: bikeboy480-commits/Herencia
          token: ${{ secrets.HERENCIA_READ_TOKEN }}
          path: herencia
      - uses: actions/setup-python@v5
        with: { python-version: "3.13" }
      - run: pip install -r herencia/requirements.txt
      - run: python herencia/tools/validate.py content-repo/content herencia/content --strict
```

Validating both repos together lets canonical packs depend on shared packs and catches namespace and ID collisions across them.

### 9.5 Before opening a PR

- Zero errors. Warnings are allowed only with a reason in the PR body, stated without spoilers.
- Match tests added or updated for every new or changed intent.
- New Spanish is `draft`.

## 10. Authoring checklist

- [ ] Manifest: classification and visibility set deliberately; namespace unique; dependencies declared.
- [ ] IDs follow `<ns>.<type>.<name>`; sealed packs use opaque names and file names.
- [ ] All display text is in `strings/es-MX.json`; no text in content files except matching data.
- [ ] Flags and counters declared; rewards use unique grants.
- [ ] Every `input` node and spoken encounter routes uncertainty to clarification without cost.
- [ ] Encounters offer `retirarse` with a `withdrew` outcome and, where possible, several valid paths.
- [ ] Field Guide layers stay separate; every part is unlockable.
- [ ] Quests can start, can progress from every stage and can end.
- [ ] Maps: every placed character stands on a walkable cell; exits name an existing map and spawn.
- [ ] Formulations carry formality, register, usage, difficulty and `draft` status; slots list agreed forms.
- [ ] Match tests cover positive, negative, accent, negation and slot cases.
- [ ] `python tools/validate.py --strict` is clean, or warnings are explained.
- [ ] PR title, body and commits contain no spoilers.

## 11. Limits of v0.1 and how to request changes

Not yet available (accepted as criteria for later systems, see [acceptance-criteria.md](acceptance-criteria.md)):

- Fuzzy matching and speech input (author `unclear` tests now).
- Encounter outcome simulation tests and checks for multiple valid paths.
- Condition satisfiability checks (the validator checks structure and references, not whether a condition can ever become true).
- Audio transcript alignment.
- Tuning values are placeholders (`game/config/tuning.json`, D-028). Encounter profiles available now: `default`, `observation`, `dream` (Lucidity carried from the night's dream, 0 wakes the player). The validator warns on an unknown profile.
- `world_mode`, `day` and `reentry_ready` conditions exist (D-032, D-044); no condition reads the hours left in a day yet.
- Staging is minimal (D-039): no camera pans, emotes, character animation beyond walking direction, or pathfinding around obstacles. Request what a storyboard needs.
- Time of day: no condition yet. The daily hour budget is spent only by `spend_time` (D-044).
- Items and inventory: no schema yet. Use flags or counters for now.

To request a change, send Claude (through Matt or a GitHub issue in `herencia`) the need, an example using placeholder IDs, and which pack is blocked. Do not include spoilers. Schema changes ship with a schema version bump, validator support and tests in the same PR, and this spec is updated with them.
