# Assignment reporting standard (v1)

This standard applies to both Herencia repositories and every delegated specialist, including Headquarters (HQ) and the Technical Director (TD). It supplements the [specialist charter](team-roles.md), [collaboration policy](../COLLABORATION.md) and [project status](../PROJECT_STATUS.md). Matt retains final authority. The purpose is to make handoffs visible and machine-readable without exposing story content or requiring Matt to inspect individual chats.

## 1. One durable assignment record

HQ or TD, within their existing authority, identifies the assignment's canonical GitHub issue when authorizing work. For new independent assignments, use one spoiler-safe issue per independently accountable deliverable; reuse an existing dedicated issue instead of duplicating it. Keep scope, accountable owner, acceptance criteria, priority, dependencies and the intended reviewer in that issue. Link related PRs rather than treating each PR as a separate assignment. Keep PROJECT_STATUS.md as the existing high-level status/decision summary; do not maintain a second detailed task ledger there.

New issue IDs are `engine#<number>` or `content#<number>` (the two repository aliases). For an existing assignment coordinated through [HQ issue #9](https://github.com/bikeboy480-commits/Herencia/issues/9), retain its established stable assignment ID and report on that issue until it is resolved or HQ explicitly migrates it. Never assign two independent work items the same ID. Joint work has one accountable lead; separately commissioned contributions may have their own linked assignment IDs. Other contributors send evidence to the lead without independently changing the lead's status.

When handing work to another specialist, provide the assignment issue URL and ID. Posting a GitHub assignment does not launch a specialist conversation.

## 2. Lifecycle and reporting boundaries

The canonical assignment record remains open until the applicable acceptance gates are satisfied or the authorized owner/reviewer cancels it. Do not equate a pull request, green CI or merge with completed acceptance.

| State | Meaning |
|---|---|
| assigned | Authorized, scoped and assigned; execution not yet confirmed. |
| in_progress | Execution has started; work is not ready for review. |
| blocked | Work cannot proceed without a specified dependency, decision, capability or correction. |
| delivered | Accountable author submitted the deliverable, completed applicable author QA/readback, and requested the next review; acceptance is not implied. |
| in_review | Authorized reviewer has taken up the submission. |
| changes_requested | Reviewer identified required revisions; the next owner/action are explicit. |
| approved | Applicable reviewer accepted the deliverable; any remaining integration or playtest is explicit. |
| integrated | Required integration is verified; any remaining acceptance or playtest is explicit. |
| done | All required acceptance gates are verified; no required action remains. Non-runtime work may skip integration. |
| cancelled | Authorized cancellation or supersession; give reason and replacement ID if any. |

The accountable assignment owner or authorized reviewer records actual transitions, not projected progress. An author cannot approve their own work where independent review is required. HQ/TD record decisions actually made by Matt, not decisions inferred from silence. Skip only states that genuinely do not apply. Reopen a previously accepted task if new evidence invalidates acceptance; record why. Do not close a shared legacy coordination issue on completion of one assignment.

Report at authorization, confirmed start, material state changes (including blockers, delivery, review disposition, integration and completion), and before yielding control at the end of an active work turn if the current state or next action has not been recorded. Avoid duplicate identical reports. A long assignment may remain in progress across turns, but no completed, blocked or paused assignment may end silently. No periodic agent heartbeat or background execution is implied.

## 3. Standard report (one issue comment)

Append a new comment to the canonical assignment issue rather than editing away prior events. Use the following exact marker, JSON key names, and state tokens. Write only a valid JSON object in the fenced JSON block (no Markdown bullets inside it, no comments or trailing commas). A short human-readable spoiler-safe summary outside the block is optional. GitHub supplies the report timestamp and comment URL. The latest authorized valid report for each assignment ID represents its recorded state; the history remains auditable.

Example format, with fictional issue numbers and illustrative values only:

<!-- herencia-assignment-report:v1 -->
```json
{
  "assignment_id": "engine#123",
  "owner": "WORLD",
  "reporter": "WORLD",
  "state": "delivered",
  "summary": "Requested ID-keyed register submitted and read back.",
  "evidence": ["<spoiler-safe PR or file URL pinned to its verified revision>"],
  "validation": "passed",
  "validation_detail": "Author QA: required rows checked; PR head read back. Independent review pending.",
  "blockers": [],
  "next_owner": "HQ",
  "next_action": "Review against the assignment acceptance criteria.",
  "needs_matt": false,
  "availability": "ready"
}
```

Field rules:

- `assignment_id`: the canonical stable ID; identical in all reports for the work item.
- `owner`: accountable discipline; `reporter`: actual reporting discipline. Use role codes `HQ`, `PLOT`, `WORLD`, `CURRICULUM`, `CRITIC`, `VISUAL_GUIDE`, `DIALOGUE`, `TD`, or `MATT`. Do not ask Matt to write JSON; HQ/TD can record his verified decisions with their own reporter code.
- `state`: one of the lifecycle tokens above. `summary`: a short non-revealing statement of actual work/status.
- `evidence`: array of spoiler-safe references; include PR URLs and exact commit/head SHA for delivered repository work, or immutable artifact/decision links as applicable. Use an empty array when none exists yet and explain material missing evidence. Never expose sealed paths, narrative details or hidden IDs.
- `validation`: `passed`, `failed`, `pending`, or `not_applicable`. `validation_detail`: what was actually checked, its scope, and outstanding checks; link CI/tests or exact review evidence where applicable. A pass covers only the stated checks, not overall acceptance. Never invent validation or claim tests ran when they did not.
- `blockers`: array of explicit unresolved impediments (empty if none). A blocked report must name the blocker and what would unblock it.
- `next_owner`: role code or `NONE`; `next_action`: one concrete immediate action (use `None` only when terminal). A delivered report identifies its reviewer. For other required work, record dependencies in the issue.
- `needs_matt`: true only for a specific immediate decision, approval, playtest or action by Matt; then `next_owner` is `MATT` and the next action contains the question and recommendation where relevant. Routine approvals within delegated authority go to HQ/TD.
- `availability`: `ready`, `busy`, or `unknown`. An assignment owner can declare readiness for additional assignments; other reporters use `unknown`. This is a last-reported capacity signal, not proof a conversation is active, idle, or able to self-start.

A pause before delivery stays `in_progress` or `blocked` as appropriate, with the actual resume action. No assignment is marked `done` merely because its author has finished. For terminal reports, `next_owner` is `NONE`, `next_action` is `None`, and `needs_matt` is false.

## 4. Definition of a successful handoff

Before reporting delivery, verify the submission was actually saved to the intended branch or PR, carry out the assignment's applicable QA and validation, and record scope, evidence, remaining checks and the accountable next action. Post the standard issue comment and read it back (or confirm the returned comment and its contents) before declaring the handoff complete. Cross-link the assignment from the PR when applicable. Retain the existing spoiler-safe review process. Keep the current project status summary consistent with verified decisions.

When the report cannot be posted or verified, explicitly disclose that failure in the active chat, supply the same spoiler-safe report for HQ to post/reconcile, and do not claim that GitHub reporting succeeded. On the next invocation, reconcile incomplete handoffs before starting duplicate work. The final chat message should identify the state, next owner/action, and verified report link (or the reporting failure); it must not disclose sealed content.

## 5. Adoption and future dashboard

Every specialist reads this standard from the current default branch when starting or resuming a Herencia assignment. The charter is the authoritative entry point in both repositories. Matt can add a short pointer to persistent project instructions for ChatGPT and Claude; do not rely on conversational memory alone. Do not rewrite this standard independently in individual chats or sealed documents.

Adopt prospectively after merge; HQ/TD may backfill still-active assignments with verified evidence and explicitly identify any unknown status, without reconstructing the closed historical backlog. Keep the existing coordination issue for HQ handoffs. A dashboard can later consume these structured comments and display recorded status, blockers, last update, Matt's action queue and evidence links. Missing or stale reports mean unknown/stale, not inferred inactivity or completion. No automatic notification, dashboard, task launcher, or validator is installed by this document; those are separate integration steps. Preserve both repositories' private access and spoiler rules, and never send narrative material or credentials to a dashboard or notification channel.
