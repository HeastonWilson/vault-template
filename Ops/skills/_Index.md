# Core skills

Load only the selected `SKILL.md`. These 14 skills are portable, name-agnostic procedures.
Run `python -B Ops/scripts/sync-harness-skills.py` from the vault root to generate
`.agents/skills/` and `.claude/skills/` adapters for local multi-harness discovery.

| Need | Skill |
| --- | --- |
| Deploy a fresh vault with `<slug>`, `<slug>-dev` and `<slug>-tools` siblings, configure `Ops/HOST.md`, scaffold workspaces/projects and guide day-one operation. | [vault-setup](vault-setup/SKILL.md) |
| Continue named work, recover relevant context or inspect the queue; not automatically before a supplied edit. | [session-start](session-start/SKILL.md) |
| Close a requested session, refresh the 1-screen handoff and vault state, or produce a summary/log-only closeout. | [session-end](session-end/SKILL.md) |
| Find past task decisions or work in `Ops/sessions/` using a bounded read-only search. | [session-search](session-search/SKILL.md) |
| Clarify a technical project or deliver an agreed bounded increment using its existing conventions. | [project-engineering](project-engineering/SKILL.md) |
| Repair affected maps, source authority and resumable handoffs after context changes or failed lookups. | [vault-context-maintenance](vault-context-maintenance/SKILL.md) |
| Answer a question using relevant local sources, official documentation or bounded web research with citations. | [research](research/SKILL.md) |
| Interrogate a plan, architecture or specification one decision branch at a time until ambiguities are locked. | [grill-me](grill-me/SKILL.md) |
| Interrogate a creative or UI design across hierarchy, aesthetic register, density, states and motion before building. | [design-grill](design-grill/SKILL.md) |
| Compare a project's `DESIGN.md` with its current code and report concrete differences read-only. | [design-drift](design-drift/SKILL.md) |
| Create, revise or audit a reusable vault skill with local discovery and validation. | [skill-creator](skill-creator/SKILL.md) |
| Statically review workspace MCP configs (JSON and Codex TOML) for mutable dependencies and uncertain launchers. | [mcp-dependency-review](mcp-dependency-review/SKILL.md) |
| Convert a large or chatty stdio MCP server into Code Mode (`search_tools` + `execute_code`) before registering it into a workspace. | [mcp-codemode](mcp-codemode/SKILL.md) |
| Design and run bounded behavioral comparisons for agent, skill, prompt or memory changes. | [eval-harness](eval-harness/SKILL.md) |

Use `name`/`description` frontmatter; keep procedures concise and supporting scripts beside
the skill. Follow [harness rules](../_shared/harness-rules.md) when changing rules or skills.
Update [Ops/CONTEXT.md](../CONTEXT.md), [Ops/workspace-registry.json](../workspace-registry.json)
and harness adapters together when skill routes change.
