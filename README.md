# Portable Vault Template

A name-agnostic, cross-OS (Windows / macOS / Linux) architecture seed for personal
AI-assisted workspaces: operating contract (`AGENTS.md`), task routing, 1-screen project
handoffs, **14 portable agent skills** (including `vault-setup`, `grill-me`, `design-grill`,
`design-drift`, `skill-creator`, `mcp-dependency-review`, `mcp-codemode`, and `eval-harness`),
standard-library validators, and multi-harness skill adapter sync (`.agents/skills/` and
`.claude/skills/`).

It contains zero personal notes, projects, host inventory, credentials, binaries, or
inherited approvals.

---

## Option 1 — One-File Python Deploy (Recommended, Python 3.9+ stdlib only)

Download [`deploy-vault.py`](deploy-vault.py) — it embeds the entire validated 65-file
architecture seed and requires **zero** third-party packages.

```bash
# Interactive setup wizard (asks for vault name, parent folder, siblings, skill sync, Git init)
python deploy-vault.py

# Non-interactive named deployment (creates <slug>, <slug>-dev, <slug>-tools side by side)
python deploy-vault.py --name my-vault --parent /path/to/parent
python deploy-vault.py --name my-vault --parent /path/to/parent --init-git
```

### Sibling Folder Layout
Named deployment normalizes your chosen name to `<slug>` and creates three sibling folders
so everything stays grouped together in any file browser:

```text
<parent>/
  <slug>/         Vault root (AGENTS.md, Ops/, 14 skills, templates, Wiki/, Human/)
  <slug>-dev/     Standalone / graduated code repositories
  <slug>-tools/   External third-party tools, SDKs and runtimes
```

It also populates `<slug>/Ops/HOST.md` with local OS/path info (zero inherited approvals),
syncs `.agents/skills/` and `.claude/skills/` adapters for multi-harness discovery, and
includes `Ops/scripts/scaffold.py` to create and register new workspaces/projects cleanly:

```bash
python -B Ops/scripts/scaffold.py workspace Apps --purpose "Software utilities."
python -B Ops/scripts/scaffold.py project Apps my-tool --purpose "CLI helper." --external-repo
```

---

## Option 2 — Full LLM Prompt (No Script Required)

Prefer not to run a Python script? Open [`PROMPT-ONLY-SETUP.md`](PROMPT-ONLY-SETUP.md),
copy everything below the horizontal rule, and paste it into Claude, ChatGPT, Gemini,
Codex, or Antigravity on your target device. The assistant will ask for your vault name
and parent folder, then construct the entire directory tree, operating rules, shared
guides, templates, and all 14 skills directly.

---

## Included Skills (14)

| Skill | Purpose |
| --- | --- |
| `vault-setup` | Day-zero setup, sibling folder naming, `Ops/HOST.md`, scaffolding and day-one routing |
| `session-start` | Resume named work, recover context or inspect the queue |
| `session-end` | Reconcile planned vs. actual, refresh 1-screen `CURRENT.md`, honor summary/log-only |
| `session-search` | Bounded read-only search across `Ops/sessions/` |
| `project-engineering` | Engineering discovery and bounded verified project increments |
| `vault-context-maintenance` | Repair maps, source authority and handoffs with stdlib link & skill checkers |
| `research` | Bounded vault/web/doc synthesis with primary-source citations |
| `grill-me` | One-branch-at-a-time plan/architecture interview into a locked decision record |
| `design-grill` | Seven-axis creative/UI design interview into a locked creative brief |
| `design-drift` | Read-only check comparing `DESIGN.md` against actual code |
| `skill-creator` | Author, revise or audit reusable vault skills with stdlib validation |
| `mcp-dependency-review` | Static review of `.mcp.json` and `.codex/config.toml` for mutable deps/launchers |
| `mcp-codemode` | Convert large/chatty stdio MCP servers into 2-tool Code Mode (`search_tools` + `execute_code`) |
| `eval-harness` | Bounded before/after behavioral comparisons for prompt, skill or harness changes |
