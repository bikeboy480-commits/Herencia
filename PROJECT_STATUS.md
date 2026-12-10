# Project status

Last updated: 2026-12-05 by Claude (technical director).

Shared coordination file for Matt, ChatGPT and Claude. Spoiler-safe: IDs, counts and file paths only, no narrative content. Claude keeps it current. ChatGPT and Matt can propose edits through Matt or a pull request.

Priority: **P1** blocks the current milestone. **P2** needed this milestone. **P3** later.
Needs Matt lists only items that require Matt's decision, approval or action. Routine implementation choices stay with the owner.

## Current milestone

**M1: Engine foundations** (build order steps 1 to 5 from the handoff).

| Step | Item | Status |
|---|---|---|
| 1 | Repo skeleton and pack manifest format | Merged (PR 1) |
| 2 | Schemas: dialogue, encounters, lexicon, Field Guide, quests | Merged (PR 2) |
| 3 | Validator with spoiler-safe reports | Merged (PR 3) |
| 4 | Sample Pueblo de Pruebas pack | Merged (PR 4) |
| 5 | Content Authoring Specification v0.1 | Next (T-1), now unblocked |
| Art | Asset contract, pixel camera, asset validation | Merged (PR 5) |

CI on `main` is green (validator and Godot jobs).

**Next: M2: Testing village core.** Dialogue panel and core systems (ContentRegistry, GameState, DialogueRunner, EncounterRunner) running the Pueblo de Pruebas pack in Godot, plus compatibility testing of the art direction below.

## Needs Matt

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| M-1 | Relay Claude's art message to ChatGPT, if not already sent. | P1 | `messages/to-chatgpt-art-asset-contract.md` (project files) delivered | None |
| M-2 | Art calibration round 2 (`docs/art-review.md`). Round 1 done 2026-12-10. | P2 | 5+ earlier ChatGPT drafts that show nothing sealed, good and bad, added to `art/review/calibration/`; then rate them in the sheet after Claude has | T-9 |

Creative decisions still open but not blocking anything (placeholder IDs are used): protagonist, partner and town names; platform; age rating; act and chapter numbering; time budget; who composes the final music (placeholders are generated in code until then, see `docs/sound-direction.md`). Decide whenever ready.

## Needs ChatGPT

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| C-1 | Herencia-48 hex values | Done | Installed at `art/palette/herencia-48.json` (Release 0.1); enforced for sprites and tilesets | None |
| C-2 | Protagonist walk sheet | Done | Merged in herencia-content PR 2; loads in the movement sandbox. Pack `core_art`, namespace `coreart` (approved), ID `coreart.spr.protagonist`, in `herencia-content` | None |
| C-3 | Testing village tileset | P1 | Tileset PNG plus `tilesets` definition for `content/pueblo_de_pruebas` (minimum contents: section 12 of `docs/art-asset-contract.md`) | C-1 |
| C-4 | Dialogue panel art (ink and parchment) | P2 | PNG panel frame per `docs/framing.md` (panel top at or below y = 196) | None |
| C-5 | Pixel font choice | P2 | Font name and license. License must allow bundling in a game; must cover Spanish accents, ñ, ¿ and ¡ | None |
| C-6 | Review draft Spanish in the sample pack | P2 | Corrections to the 25 formulations and the new guide strings (`pdp.str.guia_*`, pack 0.2.0 in PR 15) in `content/pueblo_de_pruebas` (status stays `draft` until a native speaker verifies) | None |
| C-7 | Confirm no semi-transparent pixels in world art | Done | Confirmed in Release 0.1 | None |

## Needs Claude

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| T-1 | Content Authoring Specification v0.1 | P1 | `docs/content-authoring-spec.md`, written against merged, tested code | None |
| T-2 | Dialogue panel in the testing village | Done | PR 15 merged: panel per `docs/framing.md`, stand-in art and font, framing tests | Final look waits on C-4 and C-5 |
| T-3 | Core systems in the testing village | Done | ContentRegistry, GameState, DialogueRunner (PR 15) and EncounterRunner (PR 16) merged | None |
| T-4 | Art compatibility testing | P2 | Run AC-ART-01 to 12 (`docs/art-asset-contract.md`) and `docs/acceptance-criteria.md` checks with real assets | C-2, C-3 |
| T-7 | Field movement in the testing village | Done | PR 12 merged: player movement, collision, walk cycle, movement sandbox scene; AC-ART-01, 05, 06 tested headless | None |
| T-5 | Tuning config format | P3 | Config schema for time budget, Lucidity, reentry, tension | None |
| T-8 | Sound system and placeholder audio | P2 | PR 19: AudioDirector, cue table `game/config/audio.json`, generated placeholder music and SFX wired into the testing village, `docs/sound-direction.md` (Matt's brief). Needs Matt's merge and a listening playtest | None |
| T-9 | Art quality review and calibration | P2 | `tools/art_review.py`, `docs/art-review.md`, Claude's blind ratings of the 7 public assets. Needs Matt's merge, then M-2 | None |
| T-6 | GDScript matcher test vectors shared with `normalize.py` | P3 | Shared vectors done in PR 15. Remaining: port the runtime near-miss (`unclear`) rule to the Python validator | None |

## Blocked tasks and dependencies

- The palette check is live. Camera clear color is #191D27 (palette entry 1).
- T-4 waits on C-2 and C-3.
- Final dialogue panel visuals wait on C-4 and C-5. Not blocking: T-2 starts with placeholders.

## Art direction (subject to technical compatibility testing)

- 640x360 native viewport, integer scaling, pixel-aligned rendering.
- 32x32 tiles. Partial edge tiles permitted.
- Herencia-48 master palette. Palette check applies to sprites and tiles only (Matt's decision).
- 48x64 character frames, 16 to 32 colors per character as a working target (not enforced).
- Four directions, three walk frames per direction.
- Player-following bounded scrolling camera.

Technical details: `docs/art-asset-contract.md` and `docs/framing.md`.

## Recently completed work

- 2026-12-05: Matt playtested the testing village (PRs 15 and 16): conversations, typed Spanish, reply menu, hints and both creature encounters work.

- 2026-12-04: PR 16 merged: creature encounters playable in the testing village (EncounterRunner, tuning profiles). Godot tests 72 passing.

- 2026-12-04: PR 15 merged: pressing E near a testing village character plays its Pueblo de Pruebas conversation (typed Spanish matched to intents, reply menu, hints). Godot tests 66 passing, pytest 165.

- 2026-12-04: Matt playtested the movement sandbox: movement, collision, depth sorting and conversation framing approved. Window scale keys did nothing in the editor-embedded Game tab; PR 14 merged (on-screen hint, numpad keys, README). The dialogue box is a blank placeholder until T-2.
- 2026-12-04: PR 13 merged: project.godot stored in Godot 4.7 editor format.

- 2026-12-04: PR 12 merged: field movement and movement sandbox. Godot tests 44 passing. AC-ART-09 waits on the testing village tileset (C-3).

- 2026-12-04: PR 7 merged (this status file).
- 2026-12-04: PRs 1 to 6 merged: repo skeleton and manifest, schemas v0.1, validator (CI), Pueblo de Pruebas sample pack, art asset contract with pixel camera and asset validation, screen framing spec. Build order steps 1 to 4 complete.
- 2026-12-04: Godot 4.7.2 runs headless in CI; validator and Godot jobs green on `main`.
- 2026-12-04: Matt approved screen framing and the palette check scope. ChatGPT's section 12 reconciled (content classification and visibility).

## Open pull requests

- PR 19: audio system and placeholder sound (T-8).
