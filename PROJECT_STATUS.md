# Project status

Last updated: 2026-12-13 by Claude (technical director).

Shared coordination file for Matt, ChatGPT and Claude. Spoiler-safe: IDs, counts and file paths only, no narrative content. Claude keeps it current. ChatGPT and Matt can propose edits through Matt or a pull request.

Team roles: plot, world and curriculum develop independently and Headquarters reconciles them (Matt, 2026-12-08). Briefs for each specialist: [docs/team-roles.md](docs/team-roles.md).

Priority: **P1** blocks the current milestone. **P2** needed this milestone. **P3** later.
Needs Matt lists only items that require Matt's decision, approval or action. Routine implementation choices stay with the owner.

## Current milestone

**Now: world production, step 2 (main village grey-box).** Built in [engine PR 61](https://github.com/bikeboy480-commits/Herencia/pull/61) (T-33, merged); waiting on Matt's phone playtest (M-14). Painted corner only after his yes. New map layouts, tilesets and scenery elsewhere stay paused.

**M3: Android testing village: initial milestone complete.** Debug APKs built and initial physical phone testing passed; PR 22 merged at `dbfc4d77`, PR 24 (compact typing view) merged. M1 (engine foundations) is complete and the M2 core playtest passed. T-11 canonical gameplay systems and the T-16 engine features are complete, with remaining art and device acceptance follow-ups tracked separately.

| Item | Status |
|---|---|
| Real terrain, cast sprites and parchment panel in the village (T-4) | PR 22 |
| Touch movement, interaction, dialogue and encounter controls | PR 22 |
| Typed Spanish with the Android software keyboard | PR 22 |
| Landscape framing, integer scaling, safe areas | PR 22 (headless); device check M-2 |
| Departure Mono kept provisionally, 11 px and 22 px sizes to compare | PR 22 |
| Placeholder music and sound kept | Yes |
| No sealed canonical content in the build | Checked at build time and in the APK |
| Debug APK 0.1.2 | Built with the compact typing view; project files `android/`; passed on a Pixel 9 |

CI on `main` is green. Mobile is the primary player target; desktop stays the development target (D-022).

## Needs Matt

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| M-2 | Phone test | Done | Pixel 9, Android 17, 0.1.0 and 0.1.1: walking, talking, both text sizes, typing with accents, encounters, menu, sound pass. Fixed in 0.1.1: water edges and bush now solid | None |
| M-3 | Review and merge PR 22 | Done | Merged at `dbfc4d77` | None |
| M-14 | Play the main village grey-box on the Pixel 9: download `herencia-village-0.1.0-village-debug.apk` and `Install-Village.bat` (project files `android/`) to Downloads, double-click the .bat. Answer the five questions in `docs/village-greybox.md`, read the frame rate top left. Engine PR 61 merged 2026-12-11 | P1 | Yes or changes | None |
| M-13 | Merge A07 in the game: [engine PR 60](https://github.com/bikeboy480-commits/Herencia/pull/60) (D-054, map object sprites) first, then [content PR 47](https://github.com/bikeboy480-commits/herencia-content/pull/47) (A07 sprite placed in B08) | P2 | Merged PRs | None |
| M-4 | Phone check of the compact typing view, then merge its PR | Done | Phone check passed (APK 0.1.2, Pixel 9); PR 24 merged 2026-12-07 | None |
| M-5 | Review and merge PR 30 (art review build) | P3 | Phone art review already passed | None |
| M-6 | Merge Production Batch 02 in order: engine PR 49, content PRs 18, 27, 29 | Done | All merged 2026-12-10; main CI green. Content 26 (shared language) retargeted to main, next to merge | None |
| M-7 | Phone check of test APK (spoiler-free test village; shop "Elegir", compact keyboard fallback D-048, Tester English D-050) | Done | Passed 2026-12-10 on the Pixel 9 with APK 0.1.6 (main plus PR 51 branch): all 7 checks, no `[no EN]` markers | None |
| M-8 | Merge Batch 03 integration | Done | All merged by 2026-12-11: engine 51, 54; content 25, 28, 30 to 37. Main rechecked: strict 0/0, 13/13 checkpoints, Godot 205 passed, home map fully English | None |
| M-9 | Merge engine PR 52 (tester English switch, D-050) | Done | Merged 2026-12-10; the switch rides in the next test APK | None |
| M-10 | Art calibration round 3 (`docs/art-review.md`). Rounds 1 and 2 done 2026-12-10; round 2 (PixelLab villagers, engine PR 58) did not meet the trust bar (Spearman 0.50, needs 0.6) | P3 | More assets that show nothing sealed, good and bad, in `art/review/calibration/`; rate them in the sheet after Claude has | None |
| M-11 | Merge Batch 04 TD work: content PR 40, engine PR 55 | Done | Merged 2026-12-10 (content `53d4b8e2`, engine `9a0e96d1`) | None |
| M-12 | Merge Batch 04: content PRs 42 (with TD wiring 44) and engine 59 | Done | Merged 2026-12-11. Content PR 41 (CM audit) can merge after its review | None |
| M-15 | Merge Batch 05: content 43, 58 and engine 65, 67 | Done | Merged 2026-12-11 | None |
| M-16 | Phone check of spoiler-free APK 0.1.7 (project files `android/`, install with `Install-Herencia.bat`): English help button on Spanish lines, choices and typing, both text sizes, keyboard view, setting remembered | Done | Passed 2026-12-11 on the Pixel 9: all checks | None |
| M-12 | Review the redrafted sound direction (`docs/sound-direction.md`, D-053) | Done | Approved 2026-12-10. Still open, not blocking: where Rosalía's *LUX* belongs | T-29 |
| M-18 | Approve the art standards (D-060): docs/ART_STANDARDS.md in engine PR (this): one material per surface, screens cut from one canvas, prop owner/purpose/anchor, building kit sizes and ledger, size table, review checklist | P1 | Done: approved in words 2026-12-13, engine PR 76 merged | None |
| M-19 | Approve the edge and shading standard (`docs/ART_STANDARDS.md` section 9, D-063) and pick which audit fix batches run (project files art-consistency/edge-audit.md) | P1 | Yes, changes, or batch picks | T-41 |

Creative decisions still open but not blocking anything (placeholder IDs are used): protagonist, partner and town names; final app and package name (placeholder `dev.herencia.pueblodepruebas`); platform and store plans; age rating; act and chapter numbering; time budget. Production music is deferred until the story is mostly complete (Matt, 2026-12-05); placeholders stay.

## Needs ChatGPT

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| C-1 | Herencia-48 palette | Done | PR 10 | None |
| C-2 | Protagonist walk sheet | Done | herencia-content PR 2, glasses revision PR 4 | None |
| C-3 | Testing village tileset | Done | PR 11; in the village since PR 22 | None |
| C-4 | Dialogue panel art | Done | PR 17; drawn in the panel since PR 22 | None |
| C-5 | Pixel font choice | Deferred | Departure Mono provisional; phone test (2026-12-07): 11 px and 22 px both read well | None |
| C-6 | Review draft Spanish in the sample pack | Done | PR 21 merged at `d06a5dc7`; `content/pueblo_de_pruebas` 0.4.0, 15 lexical units, 8 intents, 33 draft formulations, 33 matcher cases; [post-merge CI passed](https://github.com/bikeboy480-commits/Herencia/actions/runs/47570990074). Native-speaker verification and C-6-specific hands-on language acceptance remain separate follow-ups. | None |
| C-7 | Binary alpha in world art | Done | Release 0.1 | None |
| C-8 | Village inhabitant sprites | Done | PR 18 (pack 0.3.0) | None |
| C-9 | Canonical Creature Art 0.1 | Done | herencia-content PR 6 (pack `field_01`, sealed, 3 sprites). Strict validation 0 errors, 0 warnings, palette enforced. Matt's phone art review passed 2026-12-07 (APK 0.1.3 art review, D-027) | None |
| C-11 | Dialogue for the three testing village villagers (`pdp.spr.anciana`, `pdp.spr.herrera`, `pdp.spr.muchacho`, pack `pueblo_de_pruebas` 0.6.0): a character, placement and short conversation each, so they become talkable | P3 | Pueblo de Pruebas PR (engine repo); [request on issue 9](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925725185) | None |
| C-10 | HQ with Curriculum: decide the beginner onramp for day one (UI language, which home scenes use `locale: en`, ramp into Spanish). Raised by Matt | P1 | Decision on issue 9 ([TD comment](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925723587)) | None |
| C-12 | World and Dialogue: check all existing A07 text (encounter `sl1.enc.e001`, `sl1.dlg.w14` to `w16`, Guide `sl1.fg.f01`, A07 lines in content PRs 42/43) against Matt's constraint: never say it listens, understands or signals; no movement a static sprite cannot show. TD read: current B08 text describes movement | P2 | Content PR with text edits ([plan](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925726317)) | None |
| C-13 | Art: draw the Field Guide page for `sl1.fg.f01` from the approved A07 design; suggest a role for Creature X01 (Matt decides) | P2 | Guide art PR in herencia-content; role suggestion on issue 9 ([plan](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925726317)) | None |
| C-15 | Everyday conversations for ten outdoor villagers, two in each of arrival, square, main street, market and church terrace | P1 | Five engine PRs, one at a time ([request](docs/content/villager-talk-brief.md)) | Engine side: D-080 |

## Needs Claude

| # | Action | Priority | Deliverable | Depends on |
|---|---|---|---|---|
| T-4 | Art compatibility testing | Done | PR 22: real terrain, untinted cast, parchment panel; AC-ART-05, 06, 08 tested headless, 09 reviewed in 1x captures; AC-ART-02, 10, 11 need Matt's screens (M-2) | None |
| T-9 | Android test build | Done | PR 22: touch controls, keyboard handling, text sizes, safe area readout, build and APK checks, APK 0.1.0 | None |
| T-10 | Fix issues from the phone test | Done | Water edges and bush solid (PR 22, APK 0.1.1) | None |
| T-13 | Compact typing view: a short panel sits just above the phone keyboard (name, meters, Salir and Pistas, end of the prompt with scroll back, field and Decir, hint). Also: pinned test signing key and a double-click Windows installer (`tools/android/Install-Herencia.bat`) | Done | PR 24 merged, APK 0.1.2 passed on the Pixel 9 | None |
| T-5 | Tuning config format | Done | PR 32: `schemas/tuning.schema.json`, D-028. Values are placeholders | None |
| T-11 | Canonical gameplay systems: SaveSystem, learner mastery, player Field Guide, maps content kind, world cycle (Lucidity, reentry) | Done | PRs 27, 28, 29, 31, 32 (D-023 to D-026, D-028, D-029); plan `docs/canonical-systems.md` | None |
| T-15 | Intake formats for World and Curriculum: world catalog and curriculum inventory kinds, validator checks, spec sections 7.10 and 7.11 (D-030) | Done | PR 37 merged | None |
| T-16 | Decided engine features: ally hint at encounter start, post-ending free play, quiet Field Guide parts, critical-path validator rules, map exits and waking and dream transitions with mode and day conditions (covers the runtime parts of T-14) | Done | PR 39 merged | None |
| T-17 | Production feasibility report: content counts per category against target budgets, counts only | Done | PR 37 merged | None |
| T-18 | HQ-09 storyboard technical vocabulary (first slice, Gate A) | Done | PR 41 merged 2026-12-09 | None |
| T-19 | HQ-06a first-slice engine work (Gate B): inspectable objects and closed exits (D-037), scene triggers (D-038), staging and view nodes (D-039), slot routing (D-040), authored map tiles (D-041), canonical 3 slots + autosave (D-042), stage checkpoints and `tools/reachability.py` (D-043) | Done | PR 41 merged 2026-12-09 | None |
| T-21 | Gate B technical review and conversion plan for SB-001, IR-001, AR-001 (HQ issue 9 comment 7564116233): sealed plan TD-001 in herencia-content; repeatable waking recovery `spend_time` and `reentry_ready` (D-044, TD-IR3) | Done | Engine PR 44 merged 2026-12-10; TD-001 plus v0.1.1 addendum in herencia-content PR 22. Waiting only on HQ's Gate B decision, not on Claude | None |
| T-22 | Review batch 2026-12-10: World Gate B dispositions (content 14), CM-003 (content 13), planned world and curriculum catalogs (content 17, 18), charter links (content 12); Field Guide illustration drawing (engine issue 36) | Done | Reviews posted 2026-12-10 on content PRs 12, 13, 14, 17, 18 and issue 9; Field Guide illustrations in PR 45 (merged) | None |
| T-23 | Gate B production (HQ issue 9 comment 7592878045): D-045 neutral unmatched input and "Elegir", D-046 scoped ambiguity for the shared language pack, D-047 dialogue display language, checkpoint `closed` targets, slice smoke tests; sealed `sl1` four-map blockout with wrappers, quest/state and 13 checkpoints (herencia-content PR 22) | Done | Engine PR 47 and herencia-content PRs 24 and 22 merged 2026-12-10 | None |
| T-24 | Production Batch 02 TD work (HQ issue 9 comment 7594356280): compact keyboard fallback and canonical typed-input checks with T03 (D-048), per-map terrain legend (D-049), B01 art wired into `calle` and `bosque` with the shared two-cell prop footprint, Batch 02 fragment calls with cancel tests, art integration contract (TD-001 section 12), cp_01 and Dialogue coordination, reachability and slice regression rerun | Done | Engine PR 49 and herencia-content PRs 27 and 29 merged 2026-12-10 | None |
| T-25 | Production Batch 03 TD work and integration (HQ issue 9 comments 7595650231, 7597489454): runtime match coverage, typed cancel checks, shop "Elegir"; interiors, B06 to B08 wiring and observation encounter integrated; typed pilot verified; D-051 English menus by default with optional Spanish; locale audit tool | Done | Engine PRs 51 (merged) and 54, content PR 37 (PR 35 merged at its earlier head); [TD report](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925723967). All merged; home locale fix is content PR 40 | None |
| T-27 | Art quality review and calibration | Done | Engine PR 53 merged: `tools/art_review.py`, `docs/art-review.md`, blind ratings | None |
| T-29 | Production Batch 05 TD work: B13 to B16 and X01/X12 wired (content 58, merged), tests (engine 65), full-route acceptance suite (engine 67): all 16 beats play through, typed, early wake, save/reload | Done | [TD report](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925728682) | None |
| T-26 | Tester English switch for test builds (Matt): English for every menu label and content line, `[no EN]` marks missing glosses, validator `W_STRING_NO_EN` (D-050); beginner onramp question raised to HQ (C-10) | Done | Engine PR 52 | None |
| T-30 | Test runner: a script error fails the test that raised it (before, a crashed test counted as passed); one exposed test fixed | Done | Engine PR 57 merged 2026-12-10, CI 183 passed | None |
| T-31 | Pueblo de Pruebas 0.6.0: three PixelLab villagers walk loops in the testing village, `docs/character-art-recipe.md`, art calibration round 2 | Done | Engine PR 58 merged 2026-12-10 (stricter runner: Godot 184, pytest 355). Rides in the next phone build. Not talkable yet: dialogue needs ChatGPT (C-11) | None |
| T-28 | Production Batch 04 TD work: home locale verified (content 40), D-052 English meaning help (engine 55), d007 wired before the w17 commit (content 44) with B10 and D-052 route tests (engine 59) | Done | [TD report](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925726044) | None |
| T-29 | Production Batch 05 TD work (HQ issue 9 comment 7601326985): wire B13 to B16 and optional X01/X12 into wrappers/state/maps, bind approved art, then the full-route acceptance suite after all content merges; then ask Matt about a playable first-slice phone build | P1 | Integration PRs and acceptance report | Dialogue B13 to B16 PR |
| T-33 | Main village grey-box (world production step 2): layout, routines, looping day, crowd and lane checks, required contacts, phone app with fps readout (`docs/village-greybox.md`); Windows audio test fix | Done | [Engine PR 61](https://github.com/bikeboy480-commits/Herencia/pull/61), APK 0.1.0-village. Godot 195, pytest 359. Pixel 9 fps not tested yet (M-14) | None |
| T-34 | Routines (D-057) and ground rules (D-059) as content with validator checks; grey-box village and painted square read them from data. Left for later: talkable people on painted sections | Done | Engine PR 73 merged; ground rules PR (this thread) | None |
| T-35 | Sign text on painted screens (D-058): schema, validator fit checks, rendering on blank painted signs, reading up close with English; contract and measured faces for Curriculum's wording register (content PR 60) | Done | Engine PR 72 merged 2026-12-13 | None |
| T-36 | Art standards (D-060): docs/ART_STANDARDS.md, one material per surface, screens cut from one section canvas, prop ledger fields in painted data, size table JSON, validator seam and prop checks, seam_check tool | P1 | Done: engine PR 76 merged 2026-12-13 | None |
| T-37 to T-39 | Section art pipeline checks (D-061 section 8): people on walkable ground, pixel density (mixels), art catalog provenance and spend per section | P1 | Done: engine PR (this thread). herencia-content catalog entries still lack tool and gate (warnings) until they are back-filled | None |
| T-40 | Doors and exits on painted sections (D-062): exit triggers with fade, section load and spawn, small-room camera, door states in the building ledger, closed-door signs on boards, validator exit and door checks, grey-box test shop off the square. Left: autosave on area change, interior lighting, time-dependent signs | P1 | Engine PR (this thread); screenshots in project files doors/ | None |
| T-41 | Edge and shading standard (D-063): anchor the square; edge check, validator warnings `W_PROP_EDGE` / `W_PAINTED_EDGE`, one-asset fix pilot, full asset audit with fix plan and cost, then fix batches Matt approves | P1 | Engine PR (thread "Unify edge and shading across all art"); audit in project files art-consistency/ | M-19 |
| T-42 | First-look establishing shots (D-065): engine feature, validator, tests; church shot art by ChatGPT over the looking-up guide (project files church-terrace/interior/first-look/), then Claude palettes it and authors the path | P2 | Engine PR (thread "Build church first-look ceiling sweep"), then content data with the church interior | Chat's ceiling painting |
| T-43 | Talking on painted sections (D-069): crowd people with a dialogue are talkable, dialogue help as in the village; test conversation with the café barista; village APK + Pixel 9 checklist for Matt | P1 | Engine PR (thread "Build doors into building interiors"); screenshots in project files doors/talk/ | None |
| T-32 | A07 in the game: D-054 map object sprites ([engine PR 60](https://github.com/bikeboy480-commits/Herencia/pull/60)); `sl1.spr.a07` from R008/R009 placed on the B08 object, pose `low`, framing checked from all 7 inspect cells ([content PR 47](https://github.com/bikeboy480-commits/herencia-content/pull/47)) | Done | PRs open, awaiting Matt (M-13). Godot 188, pytest 364 | None |

Done earlier: T-1 (PR 8), T-2 and T-3 (PRs 15, 16), T-7 (PR 12), T-8 (PR 19).

## Backlog

Claude's engine follow-ups, done when content needs them. Not waiting on anyone and not part of the current milestone; an item moves back to Needs Claude when it becomes active.

- **T-6** (P3): Port the near-miss (`unclear`) rule to the Python validator. Deliverable: Validator change and tests. Depends on: None.
- **T-12** (P3): Android back swipe in full-screen mode: Android uses the first edge swipe to reveal the hidden bars, a second swipe is Back (confirmed in the phone log; game handles Back correctly). The ☰ button is the primary way to open the menu. Deliverable: Revisit only if a one-swipe Back is wanted. Depends on: None.
- **T-14** (P3): Remaining T-11 follow-ups, as content needs them: reply-option intent for recognition evidence (needs ChatGPT) and large text in the Guide. Guide illustrations: T-22. Map exits, transitions and mode or day conditions are covered by T-16. Deliverable: One PR each. Depends on: Content that needs them.
- **T-20** (P2): HQ-06b quality follow-ups, staged by need: recognition evidence (reply option intent), T-6, prompt replay and rephrase, audio replay, large text in the Guide, phone load test; slice production measurement. Deliverable: Later PRs. Depends on: First slice storyboard.

## Blocked tasks and dependencies

- C-5: Matt found both text sizes readable on the phone; final font choice can proceed whenever ChatGPT and Matt want.
- Release signing, store packaging and a final package name wait on Matt's naming and platform decisions. Not needed for testing.
- GitHub releases cannot be created from Claude's sessions; APKs are shared through project files.

## Art direction (subject to technical compatibility testing)

- Mobile first (phones, landscape); desktop for development.
- 640x360 native viewport, integer scaling, pixel-aligned rendering.
- 32x32 tiles. Partial edge tiles permitted.
- Herencia-48 master palette. Palette check applies to sprites and tiles only (Matt's decision).
- 48x64 character frames, 16 to 32 colors per character as a working target (not enforced).
- Four directions, three walk frames per direction.
- Player-following bounded scrolling camera.

Technical details: `docs/art-asset-contract.md` and `docs/framing.md`.

## Recently completed work
- 2026-12-21: One night light standard (D-073): every outdoor window, lamp and candle redrawn from listed sources by one tool, validator `E_GLOW_*`, `docs/night-light-standard.md`. Next free D-074, T-45, M-20.
- 2026-12-15: Store hours on painted entrances (D-070, Matt: per shop, café first): the café portal is open 7:00 to 21:00; outside it shows a true closed sign instead of entering. Next free D-071, T-44, M-20.
- 2026-12-15: Talking on painted sections (D-069, T-43): the café barista is talkable from the counter with typed replies, hints, English meaning and the reply list; test dialogue only. Next free D-070, T-44, M-20 (D-067 and D-068 are taken by open PRs 99 and 100).
- 2026-12-15: Edge batch 1 (library props) landed: 75 of 91 images meet the edge standard after the fixer (Matt OK); 32 placed square props replaced; 14 left for hand fixes (2 dark-metal exceptions). Grocery painting added to the audit list as batch B3.
- 2026-12-15: First-look shots (D-065, T-42): one-time skippable establishing pan on a screen's first arrival, played once per save; grey-box test shot in the test shop. Church guide and sweep mock approved by Matt. Next free D-066, T-43, M-20.
- 2026-12-14: Edge and shading audit started (D-063, T-41): anchor is the square (Matt); edge check and validator warnings built; 46 of 48 placed square prop images miss it (closed dark outline, 1 px lines, speckle). Stone from the stone ramps (D-064, Matt): bridge deck continues the street cobble; tools/art/stone_check.py. Next free D-065, T-42, M-20.
- 2026-12-14: Door system (D-062, T-40): painted exits load interiors and back with a fade, door states and closed-door signs in the building ledger, validator return-path and door checks; grey-box test shop entered from the square. Godot 222, pytest 516. Next free D-063, T-41.
- 2026-12-13: Art pipeline checks T-37 to T-39: people on walkable ground, mixel check, art catalog schema with provenance and a per-section spend report. Run on the square: 4 crowd stops hidden behind laurels and the kiosk (moved), no mixels, catalog 646 generations recorded across 102 entries, none tagged by section.
- 2026-12-13: Whole painted square in the game (9 screens cut from one canvas, 77 placed props, 25 villagers; tools/art/build_square.py). Pixel 9: 60 fps, low 60 (village app 0.5.1). Phone frame rate for a busy painted area is proven.
- 2026-12-13: Art standards written after the square seams (D-060, T-36): materials, seams, prop ledger, PixelLab rules, review checklist; validator seam and prop checks. Next free D-061, T-37.

- 2026-12-12: Ground rules are map data (D-059): slow ground, ground over feet and drops in the map legend, see-through and hop timing in tuning; painted `say`/`enter`. T-34 done. Next free D-060.

- 2026-12-12: Routines are content (D-057, T-34 first part): `routines` kind, validator checks, crowd limits in tuning; grey-box village (18 people, 14 creatures) and painted square (14 people) driven by data. Next free D-058, T-35.

- 2026-12-11: Spoiler-free APK 0.1.7 (D-052 English help) passed the phone check on the Pixel 9 (M-16).
- 2026-12-11: First slice authored and wired end to end (content 43 and 58 merged). Full-route acceptance tests in engine PR 67: Godot 208, pytest 368, 13/13 checkpoints. Diagnostic: about 42 min reading and deciding, walking not included.

- 2026-12-11: Main village grey-box built from the HQ-reviewed area sheet (content PR 49): [engine PR 61](https://github.com/bikeboy480-commits/Herencia/pull/61), APK 0.1.0-village in project files. Center screens median 4, max 9 people; stop to church 13.8 s with no bumps; church on screen from only 20% of town (painting-step decision). Next free D-055, T-35, C-14, M-15.

- 2026-12-10: A07 concept approval recorded (content PR 46, merged). TD: [engine PR 60](https://github.com/bikeboy480-commits/Herencia/pull/60) (D-054) and [content PR 47](https://github.com/bikeboy480-commits/herencia-content/pull/47); A07 [plan](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925726317) posted to World, Dialogue and Art (C-12, C-13). Next free D-055, T-33, C-14, M-14.
- 2026-12-10: Batch 04 closeout TD: content PR 44 (d007 wiring, stacked on 42), engine PR 59 (B10 and D-052 route tests); reviews on content 41 and 42. Godot 185, pytest 355, 13/13 checkpoints.

- 2026-12-10: Engine PR 57 merged (test runner fails tests on script errors, T-30) and engine PR 58 merged (Pueblo de Pruebas 0.6.0, three PixelLab villagers, T-31). Godot tests 184, pytest 355. Next phone build includes the villagers. Next free D-054, T-32, C-12, M-13.
- 2026-12-10: Batch 04 TD first pass: content PR 40 verified (US home 5/5 English, tester switch off), engine PR 55 D-052 English meaning help. Godot tests 183, pytest 355, reachability 13/13. Next free decision D-053 (taken by the sound direction redraft, PR 56; next free D-054).

- 2026-12-10: Production Batch 02 TD work T-24 delivered in PRs (D-048 compact keyboard fallback and typed-input checks, D-049 terrain legend, B01 art wired, Batch 02 fragment calls). Godot tests 166, pytest 337. Next free decision D-050.
- 2026-12-10: Gate B production T-23 landed: engine PR 47 (D-045 choose instead, D-046 scoped ambiguity, D-047 display language, closed checkpoint targets, slice smoke tests), content PR 24 (Dialogue slice pack) and content PR 22 (sl1 four-map blockout, 13 checkpoints, pack ownership). Godot tests 161, pytest 326. Next free decision D-048.
- 2026-12-10: PR 44 merged (D-044 repeatable waking recovery, TD-IR3 closed). PR 45 merged: Field Guide draws unlocked illustrations. Review batch T-22 returned: World Gate B (content 14), CM-003 (13), catalogs (17, 18), charter links (12). No reviews are waiting on Claude. Godot tests 156, pytest 318.
- 2026-12-08: PR 32 merged: T-5 tuning config format and T-11e world cycle. T-11 complete. Godot tests 134, pytest 230.
- 2026-12-08: Head start for the specialist tracks: intake formats for World and Curriculum (T-15), decided engine features (T-16) and a feasibility count report (T-17). T-15 and T-17: PR 37 merged. T-16: PR 39 merged.
- 2026-12-08: PR 31 merged: T-11d maps content kind; the testing village is built from Pueblo de Pruebas map content (pack 0.5.0). Godot tests 126, pytest 210.
- 2026-12-08: Org change (Matt): plot, world and curriculum are separate disciplines reconciled by Headquarters. Specialist briefs in `docs/team-roles.md`.
- 2026-12-07: Canonical Creature Art 0.1 (C-9) passed Matt's phone art review on the Pixel 9: APK 0.1.3 art review build (PR 30, D-027), sealed art-only pack `field_01` with 3 sprites walking loops in the testing village. Normal test builds still refuse sealed packs.
- 2026-12-07: PR 29 merged: T-11c player Field Guide (runtime and screen, D-025). Godot tests 125, pytest 195.
- 2026-12-07: PR 28 merged: T-11b learner mastery (LearnerModel, D-024). Godot tests 118, pytest 194.
- 2026-12-07: PR 27 merged: T-11a SaveSystem (save slots, format and content migrations, save and load in the testing village menu). Godot tests 111, pytest 192.
- 2026-12-07: Matt decided canonical saves: three manual slots plus an autosave on area change and after encounters (D-023).
- 2026-12-07: PR 24 merged: compact typing view (T-13), pinned test signing key, double-click Windows installer. APK 0.1.2 passed on the Pixel 9.
- 2026-12-07: PR 22 verified merged (`dbfc4d77`); M-3 complete. General Android playtest passed; retain C-5 and remaining acceptance follow-ups.
- 2026-12-05: C-6 accepted and PR 21 merged (`d06a5dc7`); pack 0.4.0. [Closeout and runtime follow-ups](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925716890); [Headquarters acceptance](https://github.com/bikeboy480-commits/herencia-content/issues/85#issuecomment-7925717031). T-6 remains outstanding.
- 2026-12-07: Phone test on a Pixel 9 (Android 17) passed except the back swipe (T-12). APK 0.1.1 fixes water edges and the bush.

- 2026-12-05: PR 22 opened: Android test build of the testing village (touch, keyboard, real art, sealed-content checks). Debug APK 0.1.0 built in the cloud; Godot tests 99, pytest 180.
- 2026-12-05: PRs 17, 18, 19 merged (dialogue art, inhabitant sprites, audio placeholders). Music production deferred by Matt.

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

- PR 26: art handbook link in the README (ChatGPT).
- PR 23: superseded by PR 25 (merged); can be closed.
- PR 20: Suno music import tool (separate; not needed for the phone test).
