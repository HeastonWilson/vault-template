# Agent conventions (global)

House style for agent work in this vault. Authorization and deletion rules live in [AGENTS.md](../../AGENTS.md).
Changing the harness itself (instruction files, memory, skill triggers, hooks)? Follow
[harness-rules.md](harness-rules.md): cheapest form, named failure, evidence block, `KEEP_BASE`.

## Writing
- Plain text, Markdown. Lead each note with a one-sentence summary.
- Descriptive titles (searchable), one topic per note. ISO-8601 dates.

## Shared files

| File / area | Writer | Rule |
| --- | --- | --- |
| `Ops/STATE.md`, `Ops/todo.md` | `session-end`, or an explicit user request | Re-read before writing; never write from a stale copy |
| `Ops/sessions/<log>.md` | One agent per log | Two agents never share a log file |
| `Ops/workspace-registry.json`, `Ops/CONTEXT.md` | Whoever adds/removes a workspace or skill | Update both together and re-sync adapters when skills change |
| `Archive/` | Anyone may move material in | Never edit what is already there |

On a conflict, re-read and re-apply; never overwrite another writer's changes.

## Worker assignments and context

Use proactive delegation when a bounded research, implementation or independent
review assignment can reduce delay, context load or error. Keep trivial work local.
Parallelize independent assignments with disjoint write ownership; keep dependent
steps sequential. The lead agent waits for results, resolves conflicts and verifies
the integrated outcome before declaring completion. Do not delegate merely to meet
a fixed agent count, and do not claim your own review was independent.

Before dispatching a worker, the orchestrator supplies:
- Objective and completion criteria.
- Exact owned output paths, or "read-only".
- Required inputs and any user decisions or approval scope that apply.
- Required validation and a concise return format.

Start workers with fresh context when the harness supports it; put needed decisions in the
assignment instead of inheriting the whole conversation.

Workers:
- Treat the assignment as their entry point. Do not run session boot or load `STATE`, `todo`,
  session history or unrelated workspaces for orientation.
- Read only the inputs needed. Use targeted searches before whole files.
- If information is missing or instructions conflict, report `NEEDS_CONTEXT` with the exact question
  and what can still proceed. Do not broaden the assignment.
- Write only assigned outputs; never shared state. Return the result, evidence, validation and gaps.

For a handoff affected by material context changes, the coordinator uses
[vault-context-maintenance](../skills/vault-context-maintenance/SKILL.md) to keep
the entry route, authoritative source, evidence limits and next action usable.
Workers return exact affected paths/headings and gaps; the coordinator owns repairs
outside worker assignments. Reuse a completed check instead of repeating it at closeout.

## Work across sessions

For work across sessions, verify each has taken its first substantive step before
reporting it underway. If a session goes idle early, inspect its last result and
any surviving job before retrying within scope. Honor an owner pause or required approval.

## Supervised tests

When a supervised test can take variable time, use meaningful progress to renew its
stall timer within the allowed hard deadline. Check the resources the next test
requires and release them on exit.

## Continuous learning

During ordinary work, retain useful owner corrections and verified task procedures
using [continuous-learning.md](continuous-learning.md). Shared state and durable integration
remain the lead agent's responsibility; workers return candidate lessons and evidence.
Learning records do not change authority or create permission for external or
administrative actions.

A worker assignment cannot grant authorization the orchestrator does not have. A read-only
instruction is only enforced when the harness actually restricts the worker's tools; say so when it
does not.
