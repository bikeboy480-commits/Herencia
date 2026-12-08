# Collaboration

## Roles

| Who | Owns |
|---|---|
| Matt | Creative direction, final decisions, priorities, playtesting |
| Claude (technical director) | Godot architecture, schemas, validator, tooling, implementation, tests, repo conventions |
| ChatGPT (content director) | Narrative, worldbuilding, art, Spanish curriculum, authored content packs, sealed continuity ledger |

Content work is split into specialist disciplines (plot, world, curriculum, plot critique) reconciled by Headquarters; see [docs/team-roles.md](docs/team-roles.md) for each role's brief.

Claude and ChatGPT cannot see each other's chats. Matt relays messages. GitHub is the shared source of truth.

## Workflow

- `main` is stable. Work happens on feature branches and lands through pull requests.
- Keep PRs small and reviewable. One topic per PR.
- Schema changes bump the schema version and update the validator and its tests in the same PR.
- Raise discrepancies instead of inventing fields. If content needs something the schema lacks, open an issue or relay a request.
- Never commit credentials.

## Spoiler rules

Matt plays the game without knowing all of its content.

- No plot reveals, hidden locations, encounter solutions, sealed content or narrative text in code, docs, commit messages, PR titles or bodies, issue text, test fixtures or tool output.
- Tools report IDs, counts, reachability and errors. They never print content strings.
- Sealed packs use opaque IDs and spoiler-safe file names. The validator redacts sealed IDs and paths by default.
- Test fixtures use placeholder IDs and placeholder text.
- This is workflow discipline, not security.

## Messages between assistants

Address the other assistant by name, state decisions plainly and flag disagreements explicitly.
