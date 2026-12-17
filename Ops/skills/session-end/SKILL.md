---
name: session-end
description: "Close out a session on request (/session-end, end session, wrap up). Refresh the affected project handoff and relevant vault state. Honor summary-only and log-only requests."
metadata:
  vault-effort: medium
  vault-min-tier: "2"
  vault-tools: '{"required": ["read", "write"]}'
---

# Session End

Make it easy to resume the project from its entry page.

## Scope
For a summary-only request, answer in chat and stop. For a log-only request, write only the task
log and stop. Neither updates `STATE`/`todo` or commits. A requested full closeout authorizes the
following session maintenance within the current task. Workers return evidence to the
orchestrator instead of running this skill.

## Process

### 1. Reconcile Planned vs. Actual
Before summarizing, reconcile planned vs. actual using the current task and its handoff as the
plan; read matching `Ops/STATE.md` items only when needed. Assign each item a status:
- **DONE** — completed as intended
- **DONE_WITH_CONCERNS** — completed with a deviation or issue worth noting
- **DEFERRED** — not started, intentionally pushed
- **BLOCKED** — attempted but cannot proceed; state the blocker

Re-read the owning project's `CURRENT.md` or documented equivalent. If the starting point
changed, replace the affected handoff using the [project handoff format](../../_shared/context-maps.md#project-handoff).
Keep concurrent work intact. Give the last verified result, who can act next, where and how
to tell it worked. On a pause, give the restart condition. On completion, link the result.

### 2. Draft Session Summary
Review the conversation and draft:
- What was completed
- What was started but not finished
- Decisions made
- Anything worth proposing for `Wiki/` (Wiki writes require explicit owner approval)

Use concrete anchors (exact file paths, symbol names, skill names, URLs) rather than vague prose.

### 3. Preserve Decisions and Authorization
Record settled decisions, named approved scope, completed evidence and exact remaining actions.
Remove permissions that ended with a completed task from the handoff. Ask only about an essential
unresolved decision or a proposed Wiki promotion/new effect. A log entry cannot create permission.

### 4. Update `Ops/todo.md`
Re-read the live queue and reconcile this task against the owning handoff. Keep `## Active`
first: each unchecked row names a decision, approval, review or hands-on action that needs the
owner now, with a direct link. Remove resolved asks from `Active`. Keep every other open item
reachable from `## Backlog` by topic or project, preserving unrelated concurrent work.

### 5. Update `Ops/STATE.md`
- Re-read `STATE.md` before writing. Keep `## Current Focus` to one screen, replacing stale lines
  from the owning handoff and preserving concurrent edits.
- Update `## Last Session` to today's ISO date and a one-line outcome.
- Keep `## Live Blockers` for cross-vault blockers and `## Accumulated Decisions` for cross-project
  decisions. Project-only details belong in the owning project's handoff or decision record.

### 6. Write Session Log (only when it earns one)
Write or extend a session log in `Ops/sessions/` only when future sessions need a decision or
owner approval, unfinished work with a next step, a non-obvious finding or failure, or changes
to the vault itself or several projects. Otherwise add one line to the project's `LOG.md` (or
nothing for trivial edits) and skip to step 7. Keep one log per topic using
[_templates/session.md](../../../_templates/session.md); fill frontmatter including
`agent: <model + harness>`. Never create a log merely because a session started.

Retain reusable owner corrections and verified procedures under
[continuous learning](../../_shared/continuous-learning.md); reconcile duplicates and preserve
unrelated facts. For material context changes or unresolved lookup gaps, run
[vault-context-maintenance](../vault-context-maintenance/SKILL.md) before handoff.

### 7. Verify Edited Context Docs and Skill Adapters
- If this session edited a project's `CURRENT`, `BRIEF`, `DESIGN`, `CONTEXT` or `LOG`, run
  `python -B Ops/scripts/check-context-docs.py --project <project folder>` from the vault root.
  Fix failures this session introduced and report inherited warnings that affect the task.
- If this session added, moved or removed a skill route, run
  `python -B Ops/scripts/sync-harness-skills.py --check` from the vault root and re-sync if authorized.

### 8. Commit (only within owner authorization)
If the owner authorized committing for this session (or established a standing Git policy in
`AGENTS.md`):
- Stage only the task's source, updated handoff and log by name — never `git add -A`. Keep
  ignored files, raw captures, generated skill adapters, credentials and unrelated work out.
- Commit with `git commit -m "session-end: YYYY-MM-DD <short title>"` and report the short commit
  ID (`git rev-parse --short HEAD`).
- Do not push automatically unless explicitly approved or covered by an owner-configured remote policy.

## Output
Give the outcome, a link to the project handoff and any next action or owner decision.
Report any verification, commit or publishing issue that affects the result.
