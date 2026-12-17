# Operations router

For a named project, go directly to its workspace `CONTEXT.md` and project `CURRENT.md`.
Use this page when the destination or procedure is unclear.

## Workspaces

No active workspaces are shipped. Create one for a real task using
`python -B Ops/scripts/scaffold.py workspace <Name> --purpose "<scope>"` (or the
[workspace template](../_templates/workspace/CONTEXT.md)), which links its real
`CONTEXT.md` here and updates [workspace-registry](workspace-registry.json) together.
Do not create domain folders or projects simply to fill the tree.

## Skills

Load only the selected `SKILL.md`. [Skills index](skills/_Index.md) owns detailed descriptions.

| Task | Skill |
| --- | --- |
| Set up a new vault on any device, configure siblings and start day-one work | [vault-setup](skills/vault-setup/SKILL.md) |
| Continue named work, recover context or inspect the queue | [session-start](skills/session-start/SKILL.md) |
| Close a session, refresh handoffs and vault state | [session-end](skills/session-end/SKILL.md) |
| Search past session logs in `Ops/sessions/` | [session-search](skills/session-search/SKILL.md) |
| Clarify or deliver a bounded technical project increment | [project-engineering](skills/project-engineering/SKILL.md) |
| Repair maps, source authority or handoffs after context changes | [vault-context-maintenance](skills/vault-context-maintenance/SKILL.md) |
| Research a question across local sources, docs and web | [research](skills/research/SKILL.md) |
| Interrogate a plan, architecture or spec one branch at a time | [grill-me](skills/grill-me/SKILL.md) |
| Interrogate a creative or UI design brief across visual/UX axes | [design-grill](skills/design-grill/SKILL.md) |
| Compare a project's `DESIGN.md` against its current code | [design-drift](skills/design-drift/SKILL.md) |
| Create, revise or audit a reusable vault skill | [skill-creator](skills/skill-creator/SKILL.md) |
| Statically review MCP configs for mutable deps and launchers | [mcp-dependency-review](skills/mcp-dependency-review/SKILL.md) |
| Convert a large stdio MCP server into Code Mode before workspace registration | [mcp-codemode](skills/mcp-codemode/SKILL.md) |
| Design and run bounded behavioral checks for harness/skill changes | [eval-harness](skills/eval-harness/SKILL.md) |

## Shared references and scripts (load for a concrete need)

- [context-maps](_shared/context-maps.md) — map contract, 1-screen handoff and project document rules.
- [agent-conventions](_shared/agent-conventions.md) — writing style, shared-file ownership and worker delegation.
- [harness-rules](_shared/harness-rules.md) — four rules for changing instructions, skills, subagents or hooks.
- [continuous-learning](_shared/continuous-learning.md) — retaining verified corrections and procedures.
- [backup-policy](_shared/backup-policy.md) — one verified operational backup set policy.
- `Ops/scripts/scaffold.py` — create and register workspaces/projects (plus optional `<slug>-dev` repos).
- `Ops/scripts/check-context-docs.py` — check project `CURRENT`/`BRIEF`/`DESIGN`/`CONTEXT`/`LOG` rules.
- `Ops/scripts/sync-harness-skills.py` — generate or `--check` `.agents/skills/` and `.claude/skills/` adapters from [workspace-registry.json](workspace-registry.json).

[STATE](STATE.md) owns cross-project position; [todo](todo.md) owns the queue.
Do not bulk-load `Wiki/`, unrelated workspaces or `workspace-registry.json` at session boot.
