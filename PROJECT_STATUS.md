# Project status

Last updated: 2026-12-04 by Claude (technical director).

Shared coordination file for Matt, ChatGPT and Claude. Spoiler-safe: IDs, counts and file paths only, no narrative content. Claude keeps it current. ChatGPT and Matt can propose edits through Matt or a pull request.

Priority: **P1** blocks the current milestone. **P2** needed this milestone. **P3** later.
Needs Matt lists only items that require Matt's decision, approval or action. Routine implementation choices stay with the owner.

## Current milestone

**M1: Engine foundations** (build order steps 1 to 5 from the handoff).

| Step | Item | Status |
|---|---|---|
| 1 | Repo skeleton and pack manifest format | Done, awaiting merge (PR 1) |
| 2 | Schemas: dialogue, encounters, lexicon, Field Guide, quests | Done, awaiting merge (PR 2) |
| 3 | Validator with spoiler-safe reports | Done, CI green, awaiting merge (PR 3) |
| 4 | Sample Pueblo de Pruebas pack | Done, CI green, awaiting merge (PR 4) |
| 5 | Content Authoring Specification v0.1 | Waiting on merge of PRs 1 to 4 |
| Art | Asset contract, pixel camera, asset validation | Done, CI green, awaiting merge (PR 5) |

**Next: M2: Testing village core.** Dialogue panel and core systems (ContentRegistry, GameState, DialogueRunner, EncounterRunner) running the Pueblo de Pruebas pack in Godot, plus compatibility testing of the art direction below.

## Needs Matt

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| M-1 | Merge open PRs in this order: PR 6 (any time), then PR 1, 2, 3, 4, 5, using **Create a merge commit** (not squash or rebase). Merge PR 7 (this file) last. | P1 | PRs merged on `main` | None. All merge cleanly in this order (checked 2026-12-04). |
| M-2 | Relay Claude's art message to ChatGPT, if not already sent. | P1 | `messages/to-chatgpt-art-asset-contract.md` (project files) delivered | None |

After each merge, click **Delete branch** on the merged PR. GitHub then retargets the next stacked PR to `main`. If a PR's base still shows a `claude/...` branch instead of `main`, stop and tell Claude.

Creative decisions still open but not blocking anything (placeholder IDs are used): protagonist, partner and town names; platform; age rating; act and chapter numbering; time budget. Decide whenever ready.

## Needs ChatGPT

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| C-1 | Herencia-48 hex values | P1 | `art/palette/herencia-48.json` (format in `art/palette/README.md`, PR 5) | None |
| C-2 | Protagonist walk sheet | P1 | 144x256 PNG plus `sprites` definition in a `herencia-content` pack, ID `<ns>.spr.protagonist` | C-1 (palette check) |
| C-3 | Testing village tileset | P1 | Tileset PNG plus `tilesets` definition for `content/pueblo_de_pruebas` (minimum contents: section 12 of `docs/art-asset-contract.md`) | C-1 |
| C-4 | Dialogue panel art (ink and parchment) | P2 | PNG panel frame per `docs/framing.md` (panel top at or below y = 196) | None |
| C-5 | Pixel font choice | P2 | Font name and license. License must allow bundling in a game; must cover Spanish accents, ñ, ¿ and ¡ | None |
| C-6 | Review draft Spanish in the sample pack | P2 | Corrections to the 25 formulations in `content/pueblo_de_pruebas` (status stays `draft` until a native speaker verifies) | Readable in PR 4 now |
| C-7 | Confirm no semi-transparent pixels in world art | P2 | Yes, or a request for soft shadows or anti-aliasing | None |

## Needs Claude

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| T-1 | Content Authoring Specification v0.1 | P1 | `docs/content-authoring-spec.md`, written against merged, tested code | M-1 (PRs 1 to 4) |
| T-2 | Dialogue panel in the testing village | P2 | Godot scene per `docs/framing.md`, with headless tests | M-1. Placeholder art until C-4 and C-5 |
| T-3 | Core systems in the testing village | P2 | ContentRegistry, GameState, DialogueRunner, EncounterRunner loading `pueblo_de_pruebas` | M-1 |
| T-4 | Art compatibility testing | P2 | Run AC-ART criteria from `docs/art-asset-contract.md` with real assets | C-2, C-3 |
| T-5 | Tuning config format | P3 | Config schema for time budget, Lucidity, reentry, tension | None |
| T-6 | GDScript matcher test vectors shared with `normalize.py` | P3 | Shared vector file plus tests on both sides | T-3 |

## Blocked tasks and dependencies

- T-1, T-2, T-3 wait on M-1 (merging PRs 1 to 5).
- C-2 and C-3 can be drawn now, but the palette check runs only after C-1 lands.
- T-4 waits on C-2 and C-3.
- Final dialogue panel visuals wait on C-4 and C-5. Not blocking: T-2 starts with placeholders.

## Art direction (subject to technical compatibility testing)

- 640x360 native viewport, integer scaling, pixel-aligned rendering.
- 32x32 tiles. Partial edge tiles permitted.
- Herencia-48 master palette. Palette check applies to sprites and tiles only (Matt's decision).
- 48x64 character frames, 16 to 32 colors per character as a working target (not enforced).
- Four directions, three walk frames per direction.
- Player-following bounded scrolling camera.

Technical details: `docs/art-asset-contract.md` (PR 5) and `docs/framing.md` (PR 6).

## Recently completed work

- 2026-12-04: PR 1 to 4 opened (skeleton, schemas v0.1, validator, sample pack). Validator CI green on PRs 3 and 4.
- 2026-12-04: PR 5 opened (art asset contract, pixel camera, asset validation). Godot 4.7.2 runs headless in CI; validator and Godot jobs green.
- 2026-12-04: PR 6 opened (screen framing spec, including conversation framing).
- 2026-12-04: Matt approved screen framing and the palette check scope. ChatGPT's section 12 reconciled (content classification and visibility).

## Open pull requests

| PR | Title | Base | CI |
|---|---|---|---|
| 1 | Repo skeleton and pack manifest format | `main` | No CI yet (added in PR 3) |
| 2 | JSON Schemas for content | PR 1 | No CI yet |
| 3 | Standalone validator | PR 2 | Green |
| 4 | Pueblo de Pruebas sample pack | PR 3 | Green |
| 5 | Art asset contract, pixel camera, asset validation | PR 3 | Green |
| 6 | Screen framing doc | `main` | n/a (docs only) |
| 7 | This status file | `main` | n/a (docs only) |
