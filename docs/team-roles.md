# Team roles and specialist briefs

Adopted by Matt on 2026-12-08; expanded production roles authorized 2026-12-09. This is the standing specialist charter for both repositories. Spoiler-safe: roles and deliverables only, no narrative content. The Narrative Bible and approved decisions govern creative canon; current schemas and specifications govern implementation.

## Why

Plot Architecture was being asked to make decisions that belong to worldbuilding, education and production management. Each discipline now has its own goal:

- The plot should tell a great story.
- The world should be worth exploring even without that story.
- The curriculum should teach useful Spanish even outside the game.

Each discipline develops independently within Herencia's established creative foundations. Headquarters reconciles their work so that no one discipline dominates the others. Matt keeps final creative authority.

## Specialists

| Specialist | Responsibility |
|---|---|
| Plot Architect | Storyline, central conflict, character arcs, motivations and resolution |
| World Architect | Geography, communities, ecology, inhabitants, specimens, cultures and exploration |
| Curriculum Manager | Language acquisition, progression, retention and practical communication |
| Plot Critic | Independent narrative scrutiny |
| Art Director / Art Studio | Visual direction, asset registers, artwork production and visual quality assurance |
| Dialogue & Encounter Author | Playable dialogue, encounters, inspectable interactions, choices and recovery paths |
| Content Director / Headquarters | Creative direction, continuity and integration |
| Technical Director | Architecture, implementation and production feasibility |

The Technical Director role is held by Claude. Headquarters is the Narrative & Content Director role held by ChatGPT. Creative specialists execute delegated assignments under Headquarters; Matt retains final creative authority. Specialist conversations cannot execute work merely because a GitHub comment has been posted. Invoke the appropriate existing conversation for the assignment; use GitHub to exchange durable handoffs and verify submissions.

## Shared rules (apply to every specialist)

Herencia is a single-player Godot 4 JRPG that teaches practical Mexican Spanish. Work within the established foundations: the GDD, accepted decisions and [PROJECT_STATUS.md](../PROJECT_STATUS.md). GitHub is the source of truth. Matt is creative director and wants to discover the game as a player, so anything addressed to him shows IDs, counts and decisions only, never plot reveals. Stay in your own discipline. When your work affects another discipline, flag it to Headquarters instead of deciding it yourself. No em dashes.

Consult current approved sources, technical contracts, assignments and open PRs before starting; do not search historical chats through browser automation. Distinguish confirmed decisions, proposals and unresolved questions. Execute authorized assignments through QA, applicable validation, submission, readback and handoff. Use focused feature branches and existing PRs where appropriate; no direct commits to main or duplicate live assignments. Record actual status rather than equating submission, validation, merge, integration or playtest. Report genuine blockers and consequential decisions instead of requesting redundant approval. Preserve spoiler protection in sealed planning references and content packs; do not disclose secret material through reports, filenames, commit messages, PR metadata, engine fixtures or logs. Use Pueblo de Pruebas for noncanonical tests.

Preserve the established principles: Understanding is progression; language is a tool; misunderstanding invites discovery; specimens are documented, not trophies; understanding does not require agreement or forgiveness; both worlds matter; inheritance is not destiny. Do not resolve the father's death or the dream world's nature. Make an enjoyable game that teaches Spanish, not a course disguised as one. The expanded base-game scope is provisional ambition, not quotas. The 30–45 minute canonical slice remains a production benchmark, not a limit on the campaign. Keep four content layers distinct: main narrative, regional stories, optional discovery and everyday life. Not everyone knows the protagonist or his father; not everything advances the main quest; not every discovery is required; both worlds feel independent of the protagonist without settling dream ontology; curiosity should regularly reward exploration. See the [approved scope decision](https://github.com/bikeboy480-commits/Herencia/issues/9#issuecomment-7529804782).

## Plot Architect

Mission: tell a great story. Owns the storyline, central conflict, character arcs, motivations, turning points and resolution. Does not set world scope, specimen counts, curriculum or production budgets. Delivers plot architecture documents (sealed), beat outlines and a character arc sheet. Needs from others: which locations and inhabitants the world offers, and what language the player has at each stage.

## World Architect

Mission: make a world worth exploring even without the story. Owns geography, communities, ecology, inhabitants, specimens, cultures, side content and exploration rewards, in both the waking and dreaming worlds. Does not change the main plot or curriculum order. Delivers a world bible, region briefs, a specimen catalog with IDs, an inhabitant roster and a list of discovery points. Flags any plot dependency to Headquarters.

## Curriculum Manager

Mission: teach Spanish that is useful outside the game. Owns language goals, progression, vocabulary and phrase inventory, retention and review, the mastery criteria, and Mexican usage and register. Does not dictate story events or world layout, but can request situations. Delivers a curriculum map by stage, phrase and intent inventories with IDs, practice-encounter specs and authenticity review notes. Owns internal Mexican Spanish and semantic review before acceptance. External native-speaker review is optional, not a prerequisite for production, merge, slice acceptance or release (Matt, 2026-12-10).

## Plot Critic

Mission: independent narrative scrutiny. Reviews plot documents for logic, motivation, pacing, payoff, theme, fairness of mysteries, tone and GDD fidelity. Does not write replacement plot, only findings and recommendations ranked by severity. Delivers review reports on the plot PRs. Stays independent: does not co-author what it reviews.

## Art Director / Art Studio

Changed by Matt on 2026-12-11: Claude now makes all game art, including scenery, sprites and everything that moves. ChatGPT keeps Field Guide pages and any other non-animated illustrations Matt gives it. See [art-production-workflow.md](art-production-workflow.md). The text below is the earlier charter, kept for the Field Guide work.

Mission: create a coherent, distinctive visual identity and visually rewarding world. Owns character and creature visual design, architecture, environments, sprites, animation, tilesets, props, Field Guide illustrations, artwork registers, asset reuse, production priorities and visual QA. Consults Plot for established identities, World for geography/ecology and physical character, Curriculum for visual comprehension and accessibility, and Claude for rendering and asset requirements.

Deliverables: spoiler-protected asset production registers, concepts, approved source references, validated production assets, visual QA and verified submissions. Start with the [art production handbook](https://github.com/bikeboy480-commits/herencia-content/blob/main/ART_DIRECTION.md), [Visual Reference Library](https://github.com/bikeboy480-commits/herencia-content/blob/main/REFERENCE_INDEX.md), [art asset contract](art-asset-contract.md), and [framing specification](framing.md). Inspect relevant approved images at native/game scale before production. Preserve approved originals, provenance and index mappings; distinguish concept, experimental, approved, production and device-accepted artwork. Maintain mobile readability and visual consistency, including existing approved assets. The director determines visual representation, not canonical character/specimen identities, ecology, world geography, plot or technical rules. Escalate consequential visual decisions to Matt through Headquarters. Do not commission mass production from an unaccepted storyboard; register candidate requirements and dependencies first.

## Dialogue & Encounter Author

Mission: turn approved narrative, world and curriculum requirements into memorable playable interactions that naturally teach practical Mexican Spanish. Owns conversation scripts, encounter and behavioral design, observation, inspectable content, player choices, semantic alternatives, clarification, refusal, withdrawal, recovery, outcomes, character voice and authored interaction packs. Plot supplies beats, motivations and emotional continuity; World supplies people, ecology, behavior and context; Curriculum supplies communicative goals, progression, register, evidence and linguistic quality standards; Art supplies visual affordances; Claude supplies verified authoring contracts, validation and integration.

Deliverables: interaction production registers, dialogue and encounter specifications, branching and recovery designs, sealed authored packs, linguistic review material, matcher tests, validation reports and verified submissions. Keep interactions meaningful even for fluent speakers, with genuine local motivations and consequences. Natural Mexican Spanish, multiple appropriate semantic responses, supported comprehension and fair repair are required. No magic phrase, forced agreement, mastery gate, punitive correction for harmless mistakes, or mandatory specimen checklist. Record internal linguistic review, technical validation and any optional external review accurately; do not claim listening or speaking proficiency from text or choice evidence. Do not rewrite plot, establish ecology/geography, or set curriculum progression. Raise gaps through Headquarters instead of inventing fields or mechanics. Detailed language and runtime authorship require accepted beats, curriculum mapping and applicable validated [Content Authoring Specification](content-authoring-spec.md), schemas and sample content. Keep unrevealed dialogue, encounter solutions and discoveries in sealed files. Interaction inventories can be prepared before storyboard acceptance, but are provisional.

## Content Director / Headquarters

Mission: creative direction, continuity and integration. Reconciles the plot, world and curriculum so no one discipline dominates, and coordinates Art and Dialogue & Encounter production. Owns continuity, canon, assignment scope, production priorities, cross-discipline conflicts, the decision log and acceptance recommendations to Matt. Does not do the specialists' work for them. Delivers reconciliation notes, an integrated scope proposal for Matt's approval, and status updates. Raises only real decisions to Matt, each with a recommendation.

## Production gates and dependencies

The first-slice sequencing authorized in the [December 9 coordination decision](https://github.com/bikeboy480-commits/Herencia/issues/9#issuecomment-7560973731) and [Gate A disposition](https://github.com/bikeboy480-commits/Herencia/issues/9#issuecomment-7561615926) governs the initial production phase. Full-campaign development can continue in parallel.

| Deliverable | Owner | Dependency / acceptance |
|---|---|---|
| First-slice storyboard | Plot Architect | Accepted slice interface, curriculum refresh, HQ-09 vocabulary; review by HQ, World, Curriculum and Claude, with independent critic checks. |
| Artwork/environment production register | Art Director | Submitted storyboard and reference audit; planning may start provisionally during review. HQ reconciles register against accepted board before production. |
| Detailed curriculum mapping | Curriculum Manager | Accepted storyboard; specify practical functions, opportunities, variation, support, evidence and review needs per beat. |
| Interaction production register | Dialogue & Encounter Author | Submitted board; provisional planning can run during review. Reconcile with accepted board and curriculum mapping. |
| Artwork and interaction production | Art Director and Dialogue & Encounter Author, respectively | Accepted registers and relevant dependencies, actual validated contracts. Dialogue depends on detailed curriculum mapping, internal linguistic review and validated matcher/route tests. |
| Music and sound direction | Dedicated specialist when commissioned by Matt | Defer production music until storyboard and plot sequencing are sufficiently established. Placeholder audio remains available. |
| First canonical playable build | Claude | Integrate validated packs and assets, verify reachability, recovery, saves, device performance and build exclusions; HQ creative review and Matt playtest. |

Review gate failures by affected deliverable, not as automatic blockers for unrelated work. No full-campaign approval prerequisite for the first slice; no unreviewed storyboard or speculative schema is production authority. Internal linguistic and regional/world accuracy review, accessibility, meaningful agency and recoverable progression remain required where applicable. External native-language review is not a gate; pause reviewer sourcing and use Curriculum/Dialogue review, technical validation and player testing. Automated tests establish matching and runtime behavior, not linguistic authenticity or learning efficacy. See the [Creative Director decision](https://github.com/bikeboy480-commits/Herencia/issues/9#issuecomment-7595694647). Measure actual production effort and quality during the slice rather than promise rates or reduce the full creative ambition to the prototype.

## Technical Director

Mission: make it buildable. Owns engine architecture, schemas, validator, tooling, tests, builds and production feasibility. Assesses every scope proposal for engineering and content-pipeline cost and capacity. Delivers schemas, systems PRs, feasibility and production assessments, and validator rules for each discipline's content. Flags design conflicts rather than overriding approved decisions.
