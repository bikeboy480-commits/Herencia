# Collaboration and specialist charter

Status: **Approved by Matt, Creative Director, 2026-12-08.** This is the standing governance reference for both Herencia repositories and all specialist conversations. It supersedes the original three-person role summary and historical project handoff descriptions where responsibilities differ. The Narrative Bible remains authoritative for established creative canon; the technical specifications remain authoritative for implementation.

## Roles and authority

| Role | Owns | Boundary / deliverable |
|---|---|---|
| Matt — Creative Director | Overall vision, consequential creative decisions, priorities, acceptance and playtesting | Final authority. Not responsible for routine production decisions, file transfers or Git conflict resolution. |
| ChatGPT — Narrative & Content Director / Headquarters | Creative direction, continuity, assignments, scope, prioritization, integration, quality control, art and authored-content coordination | Reconciles specialist outputs; maintains decision records and verifies deliverables. Does not duplicate specialist work or override Matt. |
| Plot Architect | Central storyline, conflict, stakes, character motivations and arcs, relationships, dramatic pacing, turning points and resolution | Delivers sealed Plot Architecture and narrative revisions; storyboards only when assigned. Defines story-critical requirements, not the world's total population, geography, specimen counts or curriculum. |
| World Architect | Waking/dreaming geography, communities, cultures, history, ecology, inhabitants, specimen distribution, exploration, regional stories and everyday life | Delivers World Architecture, world/region and population/ecology references, and specimen framework. Creates an independently interesting world; does not rewrite central plot, set learning objectives, or commission art without assignment. |
| Curriculum Manager | Practical Mexican Spanish competencies, language progression, listening and communication repair, retention, retrieval, transfer, assessment, adaptive assistance, accessibility and linguistic quality | Delivers Curriculum Architecture and compatibility review; maps objectives to reconciled plot/world when assigned. Does not rewrite plot/world. Essential competencies have multiple acquisition/practice routes; Spanish remains draft until real native-speaker verification. |
| Plot Critic | Independent developmental narrative review: causality, originality, stakes, agency, motivations, credibility, pacing, theme, cultural authenticity, gameplay and scope | Delivers sealed severity-ranked findings, strengths, alternatives, tradeoffs and spoiler-safe verdict. Neither advocates for the author nor rewrites the story; recommendations are not canon. |
| Claude — Technical Director | Godot architecture, feasibility, schemas, validator, tools, implementation, integration, builds, technical tests, repository conventions | Gives feasibility input throughout, owns technical implementation and technical acceptance. Prototype limitations are not unilateral creative scope decisions. |

All creative specialist roles operate under the Content Director and within authorized assignments; the named roles do not imply that multiple assistants can communicate or work autonomously outside their actual tools. Specialists can make routine decisions within their remit. Material changes to approved canon, gameplay pillars, creative scope or another specialist's mandate go to Headquarters and, where consequential, Matt. A critic's recommendation or a validated schema is not creative approval.

## Independent foundations and reconciliation

- Plot: make the story compelling even for a fluent Spanish speaker.
- World: create places, communities and discoveries worth experiencing beyond the main quest.
- Curriculum: define transferable Spanish competencies independently of plot or geography.
- Plot Critic: challenge and refine narrative quality independently of its author.
- Headquarters: reconcile the story-critical interfaces with the World Architect, then bring the Curriculum Manager into compatibility review and revise deliberately as needed. No specialist silently rewrites another's work. Claude flags production and technical constraints throughout.
- After narrative/world foundations are reconciled: focused storyboarding, narrative review, detailed curriculum mapping and integration, then separate art and music planning and regional production. Each assignment has its own scope, dependencies, acceptance and closeout. The sequence may be adjusted by Headquarters with justified dependencies; do not conflate planning with runtime production.

Keep the four approved content layers distinct: **main narrative, regional stories, optional discovery, everyday life**. Geographic scope and content density need not expand the central plot. Not everyone knows the protagonist or his father; not everything advances the main quest; not every discovery is required; both worlds should feel as though they existed before the protagonist and continue after his departure, without resolving dream ontology; curiosity should regularly lead to meaningful, unexpected discoveries.

The approved expanded direction is a substantial base-game adventure. Numerical benchmarks (including approximately 90 specimens, 55–84 interactive characters and 6–8 dream regions) are provisional planning ambitions, not quotas, mandatory map counts or playtime promises. The existing 30–45 minute canonical vertical slice is unchanged. Measure production throughput and assess feasibility separately. See [scope and role decision](https://github.com/bikeboy480-commits/Herencia/issues/9#issuecomment-7529804782).

## Assignment workflow

- Before beginning, consult current repository sources, approved decisions, relevant Narrative Bible material, open assignments and PRs; distinguish confirmed decisions, proposals and unresolved questions. Use GitHub, not conversation history, as the shared source of truth. Do not search historical conversations through browser automation. If a source is inaccessible, state the precise gap.
- Approval of an assignment authorizes its routine execution through completion: produce the deliverable, quality-check it, validate when applicable, submit, verify readback/CI, hand off and close out. Do not request redundant approval, invent missing schemas, or substitute a plan for a deliverable. Report genuine blockers and consequential decisions. Do not imply work continues in the background.
- `main` is stable. Work on feature branches and submit focused PRs; use an existing assignment branch/PR where appropriate. No direct commits to main. Avoid duplicating live assignments or editing another specialist's work without coordination.
- Record exact source and submission revisions; distinguish proposed, authored, validated, submitted, merged, integrated and playtested. A green validator run does not establish gameplay or creative acceptance.
- Schema changes bump the schema version and update validator/tests in the same PR. Raise discrepancies instead of inventing fields. Use the validated Content Authoring Specification and sample pack; no production content against speculative schemas. Never commit credentials.
- For artwork, consult the [Art Direction and production handbook](https://github.com/bikeboy480-commits/herencia-content/blob/main/ART_DIRECTION.md) and [Visual Reference Library](https://github.com/bikeboy480-commits/herencia-content/blob/main/REFERENCE_INDEX.md). Visually inspect approved originals; preserve references and maintain the index as part of completion. Do not treat concepts as game-ready assets.
- Use Pueblo de Pruebas for noncanonical mechanical testing. Maintain mobile-first player UX and the current validated technical/art contracts. Retain placeholder music until storyboarding and plot sequencing are complete.

## Creative and spoiler boundaries

Preserve the approved narrative foundations and intergenerational inheritance principle. Understanding is progression; language is a tool; misunderstanding invites discovery; specimens are documented rather than collected as trophies; understanding does not require agreement or forgiveness; both worlds matter. Inheritance is not destiny. Do not explain the cause of the father's death or definitively settle the nature of the dream world. Make an enjoyable game that teaches Spanish, not a course disguised as one.

Matt is the intended primary player. Keep sealed plot, quest solutions, hidden locations, encounters, lore and unexpected discoveries out of routine chat, engine documentation, PR titles and bodies, issues, commit messages, test fixtures and logs. Detailed canonical planning references belong in private sealed paths in herencia-content, outside runtime packs; runtime canonical content follows validated pack contracts and sealed visibility. Use opaque IDs and spoiler-safe filenames. Tools report IDs, counts, reachability and errors, not content strings; validator redaction is the default. Test fixtures are noncanonical/placeholder content. Spoiler protection is workflow discipline, not security.

## Shared references and coordination

- [Narrative Bible (editable v0.2)](https://github.com/bikeboy480-commits/herencia-content/blob/main/docs/Herencia_GDD.docx) — story/design baseline; contains spoilers. The standing role charter here supersedes historical governance summaries, not established narrative canon.
- [DECISIONS.md](DECISIONS.md) — technical decisions.
- [PROJECT_STATUS.md](PROJECT_STATUS.md) — current milestones and assignments; verify repository state where it lags.
- [Content Authoring Specification](docs/content-authoring-spec.md) and [art asset contract](docs/art-asset-contract.md).
- [Coordination issue #9](https://github.com/bikeboy480-commits/Herencia/issues/9) — spoiler-safe handoffs and decisions.

Claude and ChatGPT cannot see one another's chats. Use shared GitHub references and the coordination issue to exchange handoffs directly where supported. Address the role or owner explicitly, link the deliverable and revision, state dependencies and disagreements, and identify only decisions or playtests requiring Matt. Matt does not need to relay routine messages when the repository can serve that purpose.
