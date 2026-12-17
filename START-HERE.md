# Start here

1. Read [AGENTS](AGENTS.md), the common operating contract, or invoke [vault-setup](Ops/skills/vault-setup/SKILL.md)
   to walk through initial configuration and day-one operation.
2. For a named project, open its workspace map and project `CURRENT.md`. When the
   destination or procedure is unclear, use [Ops/CONTEXT](Ops/CONTEXT.md).
3. A fresh vault ships with no active workspaces or projects. Create them only when real
   work needs them using `Ops/scripts/scaffold.py`:
   - `python -B Ops/scripts/scaffold.py workspace <Name> --purpose "<scope>"`
   - `python -B Ops/scripts/scaffold.py project <Workspace> <slug> --purpose "<goal>" [--external-repo]`
4. Review [Ops/HOST](Ops/HOST.md) on this device before any administrative work. There are
   no inherited host grants, installed tools or configured integrations.
5. Fourteen portable skills ship in [Ops/skills/_Index.md](Ops/skills/_Index.md). Run
   `python -B Ops/scripts/sync-harness-skills.py` from the vault root to generate portable
   `.agents/skills/` and `.claude/skills/` adapters for local harness discovery (automated
   during `deploy.py --name ...`). Do not claim native discovery works until tested in the target harness.
6. Before adding a workspace MCP server, review it with [mcp-dependency-review](Ops/skills/mcp-dependency-review/SKILL.md)
   and wrap large/chatty stdio servers (20+ tools) with [mcp-codemode](Ops/skills/mcp-codemode/SKILL.md).
7. After editing project documents (`CURRENT`, `BRIEF`, `DESIGN`, `CONTEXT`, `LOG`), run
   `python -B Ops/scripts/check-context-docs.py --project <project folder>` from the vault root.
8. Use [session-end](Ops/skills/session-end/SKILL.md) for a requested closeout. Retain the
   one-backup policy in [Ops/_shared/backup-policy.md](Ops/_shared/backup-policy.md).

`Human/` is an empty owner-only boundary. `Wiki/` starts with a map, not imported
knowledge. `Tools/` starts empty. `Archive/` is immutable history, not a second workspace.
