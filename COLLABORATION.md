# Collaboration

## Roles

| Who | Owns |
|---|---|
| Matt | Creative direction, final decisions, priorities, playtesting |
| Claude (technical director) | Godot architecture, schemas, validator, tooling, implementation, tests, repo conventions, all in-game artwork and Herencia-48 |
| ChatGPT (content director / Headquarters) | Creative direction, continuity, specialist coordination, priorities, authored-content acceptance, area sheets, ID-based visual briefs, Field Guide page artwork and technical handoffs |

The authoritative [team roles and specialist charter](docs/team-roles.md) defines Plot Architect, World Architect, Curriculum Manager, Plot Critic, Visual Briefs / Field Guide Illustrator and Dialogue & Encounter Author, as well as Headquarters and Technical Director. It records responsibility boundaries, deliverables and first-slice production gates. Matt retains final authority.

Claude and ChatGPT cannot see each other's chats. GitHub is the shared source of truth; use the [coordination issue](https://github.com/bikeboy480-commits/herencia-content/issues/85) (private; it was issue 9 here before 2026-12-21, so older notes call it issue 9) and linked PRs for durable cross-specialist handoffs.

## Workflow

- `main` is stable. Work happens on feature branches and lands through pull requests.
- Keep PRs small and reviewable. One topic per PR. Reuse existing assignment branches and record source revisions, verification and outstanding acceptance.
- Authorized work includes applicable QA, validation, submission, readback and handoff. Do not repeat completed assignments, request routine approvals or substitute plans for deliverables.
- Planning registers can precede storyboard acceptance; production depends on accepted requirements, applicable validated authoring contracts and review gates. See the specialist charter.
- Schema changes bump the schema version and update the validator and its tests in the same PR.
- Raise discrepancies instead of inventing fields. If content needs something the schema lacks, open an issue or relay a request.
- Never commit credentials.

## Spoiler rules

Matt plays the game without knowing all of its content. Matt may see all artwork; narrative associations, text and solutions remain spoiler-protected.

- This repository is public (Matt, 2026-12-21): files, PRs, issues, comments and Actions logs can be read by anyone. Story and planning discussion goes in the private herencia-content repository.
- No plot reveals, hidden locations, encounter solutions, sealed content or narrative text in engine code/docs, routine reports, commit messages, PR titles or bodies, issue text, test fixtures or tool output. Canonical creative details belong in sealed content-repository planning references or sealed runtime packs.
- Tools report IDs, counts, reachability and errors. They never print content strings.
- Sealed packs use opaque IDs and spoiler-safe file names. The validator redacts sealed IDs and paths by default.
- Test fixtures use placeholder IDs and placeholder text.
- This is workflow discipline, not security.

## Messages between assistants

Address the other assistant by name, state decisions plainly and flag disagreements explicitly.
