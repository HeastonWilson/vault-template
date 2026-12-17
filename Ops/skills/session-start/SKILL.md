---
name: session-start
description: "Continue a task, recover relevant context, or inspect the queue. Use for /session-start, load context, or where we left off; not automatically before a supplied edit."
metadata:
  vault-effort: low
  vault-min-tier: "2"
  vault-tools: '{"required": ["read"]}'
---

# Session Start

## Purpose
Continue work or answer a context/queue request using the relevant current state. A supplied
edit or new task can proceed directly without this skill.

## Inputs
Use the user's task and any supplied handoff first. `Ops/STATE.md` holds cross-project position;
`Ops/todo.md` holds the queue; the project's `CURRENT.md` owns project status and settled pointers.

## Workflow
1. If a project or task is named, read its relevant `CURRENT.md` and matching `STATE`/`todo` sections only
   when they help continuation. Reuse the supplied handoff. For an unspecified continuation,
   read `STATE`'s Current Focus, Last Session and Live Blockers, plus `todo`'s Active list.
2. Compare relevant timestamps and evidence if state may be stale. A newer unrelated log does not
   invalidate this project's state. Retrieve the exact named session or decision needed to resolve
   a gap; do not inherit the newest session indiscriminately. Pending proposals are not approval.
   If a named route fails or sources conflict, use the bounded review in
   [vault-context-maintenance](../vault-context-maintenance/SKILL.md); repairing the
   context follows the current task's authorization. Do not audit other projects at boot.
3. State the relevant focus, decisions, blockers and next action briefly. Ask focus only if the
   user and available state do not establish it. Preserve prior task approval; ask only if its
   scope or source is missing, changed or revoked.
4. Do not create a session log at start. If this task already has one, note it so later notes extend
   it; whether a log is needed is decided when the work ends ([AGENTS.md](../../../AGENTS.md)).
5. Continue at the established project or skill entry; use [Ops/CONTEXT.md](../../CONTEXT.md) only if routing is unclear.

## Outputs
Relevant continuation context and next action.
No unrelated history, duplicated approval request, or edits to `STATE`/`todo` during ordinary boot.
