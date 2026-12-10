# Storyboard technical vocabulary (HQ-09)

For the Plot Architect, World Architect, Curriculum Manager and Headquarters. It lists the engine terms a first-slice storyboard should use, so each beat converts into content without rework. It is not an implementation spec: field-level rules live in the [Content Authoring Specification](content-authoring-spec.md), which wins where the two differ. Spoiler-free: examples use placeholder IDs (`exm.*`).

Status column: **available** means merged on `main` (D-037 to D-043 merged in PR 41); **this PR** means added with D-045 to D-047 and usable once merged; **request** means not supported yet (ask Claude through Headquarters with the need, not a solution).

## 1. What a storyboard records per beat

One row (or card) per beat. Story text stays in the sealed storyboard; the columns below are what engineering needs.

| Column | Write | Example (placeholders) |
|---|---|---|
| Beat ID | Stable opaque planning ID | `exm.beat.010` |
| Map | Crosswalk location ID, and the area if one location needs several maps | `W02` / `exm.map.plaza` |
| Realm | waking or dream | waking |
| Starts by | talk to placement, inspect object, trigger (`enter`, `ready`, `step`), or chained from the previous beat | trigger `enter` |
| Who is present | Placements (character + where) and the conditions for being there | `vendedor` at the stall, from stage `buscar` |
| Player does | Agency in verbs: talk, answer (input), choose, observe, inspect, walk, withdraw | answer in Spanish, or withdraw |
| Content type | dialogue, encounter (spoken / nonverbal / observation), view (readable or image), staging | encounter, spoken |
| Communication | Curriculum function labels (G01 to G11 etc.), required or optional, receptive or productive, the supported route | G05 productive, required; menu route |
| Outcomes | Every outcome the beat can end in, including understood refusal and withdrawal, and where each leads | understood, withdrew |
| State change | Quest stage entered, flags, counters, Field Guide unlock (quiet or not) | stage `buscar` -> `volver` |
| Checkpoint | Is this a safe point the player must be able to resume from? Name it | `exm.cp.010` |
| Required / optional | Main path (critical) or optional | critical |
| Depends on | Beat IDs or states that must be true first | `exm.beat.005` |
| Feedback | What tells the player a route is closed or an objective changed | closed-exit line |
| Notes for art and audio | New sprite, tile, illustration, music context needed | stall tile, plaza music |

## 2. Vocabulary

### Places and movement

| Term | Meaning | Status |
|---|---|---|
| Map | One area: terrain, spawns, exits, placements, objects, triggers, tiles (spec 7.9) | available (D-026) |
| Spawn | A named point where the player arrives on a map | available |
| Exit | A cell rectangle that moves the player to a spawn on another map of the same realm. Each side of a connection is its own exit with its own conditions, so physical adjacency (World) and availability by stage (Plot) are separate | available (D-032) |
| Closed exit | An exit whose conditions fail; with `closed_dialogue` it says why, once per visit | available (D-037) |
| Realm | waking or dream; crossing realms only through sleep and wake | available (D-032) |
| Travel | Content moves the player to a map and spawn (after the conversation ends) | available (D-032) |
| Sleep / wake / forced wake | Sleep ends the day and dreams if reentry readiness allows; wake and forced wake (Lucidity 0) return to the saved morning point | available (D-029, D-032) |
| Recovery activity | A repeatable in-game activity (rest, tidy, sketch) that spends waking hours and restores reentry readiness; "ready to return" feedback without numbers | available (D-044) |
| Authored tiles | Ground, decal, prop and overhead tiles placed by hand on a map | available (D-041) |
| Map visibility (atlas, discovered areas) | Player-facing map of visited places | request |

### People, things and scenes

| Term | Meaning | Status |
|---|---|---|
| Placement | A character standing on a cell, with a dialogue or encounter and optional presence conditions. Fixed spots by stage, no schedules or wandering | available (D-026) |
| Object (inspectable) | A thing on the map the player examines: sign, note, bed, painting, specimen spot. Optional tile, optional solid, presence conditions | available (D-037) |
| Trigger | A scene that starts by itself: `enter` (on arrival), `ready` (when the player is free and conditions hold, for example right after a quest stage changes), `step` (walking into cells). One-time by default | available (D-038) |
| Staging | Inside a dialogue: face, move (straight lines), place, fade to black and back, wait | available (D-039) |
| View | Full-screen illustration and/or readable text with an English toggle | available (D-039) |
| Camera pans, emotes, animated cutscene moves, NPC following | | request |

### Conversation and encounters

| Term | Meaning | Status |
|---|---|---|
| Dialogue | Lines, choices, typed Spanish input with clarification and retry, branches, effects | available (spec 7.2) |
| Input routing by item | One intent with slot values that lead to different results (which item, how many) | available (D-040) |
| Home-language scene | A dialogue shown in English (the US opening), with no Spanish task | this PR (D-047) |
| Choose instead | From typed input, "Elegir" returns to the same meanings as a menu; misses never lower learner scores | this PR (D-045) |
| Encounter | Turn-based exchange with meters, observation, commands, outcomes; spoken, nonverbal or observation | available (D-019, spec 7.3) |
| Ally hint | A present ally speaks one hint at the start of an encounter; presence is a condition | available (D-033) |
| Withdrawal | `retirarse` always valid; an outcome with safety `withdrew` | available |
| Listening, speech, word assembly | | request (curriculum framework section 10) |

### Progress and state

| Term | Meaning | Status |
|---|---|---|
| Quest, stage, objective | Authored progression; stages change on conditions; objectives are checklist items | available (spec 7.5) |
| Critical | A quest or exit on the main path: its conditions may not read mastery, the Field Guide, or only some encounter outcomes | available (D-036) |
| Flag, counter, relationship | Bounded recorded state for reactive lines and variants | available |
| Field Guide unlock, quiet unlock | Adds a part to a guide entry; quiet unlocks show no "new" marker | available (D-025, D-035) |
| Checkpoint | A named state plus what must be reachable in it and a safe return point; proven by `tools/reachability.py` | available (D-043) |
| Autosave | Written after an area change and after an encounter ends; three manual slots | available (D-042) |
| Post-ending | `complete_story` moves the player to the free-play start; content can check `story_complete` | available (D-034) |
| Day and time-of-day schedules, real-time countdowns | Not planned; use quest stages | not planned |

## 3. Rules storyboards must respect

1. **No gates on learning.** A critical beat never needs mastery, a Field Guide entry, a collected specimen or a successful outcome. Every outcome of a critical encounter leads forward or back to a retry (D-036).
2. **Every required input has a supported route**: a menu choice, a hint or a clarification path. Unclear input never costs anything.
3. **Withdrawal and refusal are valid.** Show where each leads.
4. **Checkpoints at every stage change on the main path.** A forced wake or reload resumes from the last quest stage; completed objectives stay completed. Name the checkpoint in the beat row.
5. **Recovery is reachable.** From any checkpoint the player can reach a safe point (lodging or a reentry spot) and an in-game recovery activity.
6. **One scene at a time.** Two triggers that could fire together play in list order; storyboard their order.
7. **State variants, not simulation.** Different presence, lines or exits by stage. No schedules, crowds, weather or follower AI.
8. **Closed routes say they are closed** (closed exit feedback), and optional routes never bypass a required story step.
9. **IDs, not text, outside sealed files.** Beat, map, character and checkpoint IDs are opaque.

## 4. Conversion process

1. Storyboard rows reference crosswalk IDs (HQ-02s) and curriculum labels (HQ-04s).
2. Claude drafts the map list, placeholder content IDs and checkpoint list from the rows, flags any term marked **request**, and estimates effort.
3. Authors write content in `herencia-content` against the spec; the validator runs in CI.
4. Checkpoints are added for each main-path stage, withdrawal, refusal, forced wake and post-ending; `tools/reachability.py` must pass.
5. Claude adds scripted fixture tests for combinations the map walk cannot see (variant lines, retries).
6. Phone build, playtest, then native review of the Spanish before production lock (HQ-07).
