# Full LLM Setup Prompt (No Script Required)

Use this file if you want an AI assistant (Claude, ChatGPT, Gemini, Codex, Antigravity,
etc.) to set up this portable vault **without running `deploy.py` or `deploy-vault.py`**.

**Important:** Keep this repository (cloned or downloaded as a ZIP) available to the
assistant so it copies the **exact, verbatim** `AGENTS.md`, `Ops/_shared/*.md`,
`_templates/*`, and all **14 `Ops/skills/<name>/`** folders instead of inventing skills
from short descriptions.

Copy everything below the horizontal rule and paste it into your AI assistant on the
destination device.

---

You are setting up a clean, portable, name-agnostic **personal AI-assisted workspace vault**
on this device **without running any Python bootstrap scripts**.

## Step 1 — Locate the Source Template & Ask Before Writing

First check whether you have access to the downloaded/cloned `vault-template` source folder
(or repository URL) containing `AGENTS.md`, `Ops/_shared/`, `_templates/`, and
`Ops/skills/`.

- **If you have the source files:** You MUST copy `AGENTS.md`, `CLAUDE.md`, `_Index.md`,
  `_inbox.md`, `START-HERE.md`, `.gitignore`, `Wiki/_Index.md`, `Ops/_shared/*`,
  `_templates/*`, `Ops/CONTEXT.md`, `Ops/STATE.md`, `Ops/todo.md`,
  `Ops/workspace-registry.json`, and all 14 `Ops/skills/<name>/` directories **verbatim**
  (do NOT rewrite, shorten, or improvise skill files from memory).
- **If you do NOT have the source files:** Stop and ask me to attach or download the
  `vault-template` repository folder (especially `AGENTS.md`, `Ops/_shared/`, `_templates/`,
  and `Ops/skills/`) before creating skills, because summarizing 14 skills from a short list
  loses their actual gates, checks, and references. Only improvise from the fallback outline
  below if I explicitly tell you to proceed without the source files.

If I have not already given you these inputs, ask **one short message** for them and wait:

1. **Vault name** (normalized to a lowercase hyphenated slug `<slug>`, e.g. `vault` or `atlas`).
2. **Parent directory** that will hold three sibling folders side by side so the vault,
   code repos, and external tools stay grouped together (with dev and tools **outside** the
   main vault):
   - `<parent>/<slug>/` — main vault
   - `<parent>/<slug>-dev/` — standalone / graduated code repositories
   - `<parent>/<slug>-tools/` — external third-party tools, SDKs, and runtimes
3. **Optional:** Whether to run `git init` in `<parent>/<slug>/` (default: **no**), whether
   to generate `.agents/skills/` and `.claude/skills/` adapters (default: **yes**), and
   whether to also copy the optional helper scripts in `Ops/scripts/` and
   `Ops/skills/*/scripts/` (default: **yes** if present in the source folder).

## Step 2 — Hard Safety & Preservation Boundaries

- **Never overwrite unrelated existing files.** If `<parent>/<slug>/` already contains
  unrelated content, stop and propose a bounded merge instead of replacing files.
- **Refuse symlinks/junctions** as target paths and refuse overlapping source/destination paths.
- **Zero inherited data or approvals:** Never import personal notes, live projects,
  credentials, API tokens, SSH keys, host inventories, or administrative approvals.
- **Never modify global user settings** (`~/.claude`, `~/.codex`, OS environment variables,
  schedulers, or installed packages) unless I explicitly ask separately.
- **Vault root loads no MCP servers:** Never create `.mcp.json` or register MCP servers at
  `<parent>/<slug>/`.
- **`Human/` stays empty and off-limits** to routine agent browsing, reading, searching,
  indexing, summarizing, or editing.

## Step 3 — Create the Sibling & Vault Layout

Create the three sibling folders under `<parent>/`:

```text
<parent>/
  <slug>/           <- Main vault
  <slug>-dev/       <- Standalone / graduated code repositories (outside vault)
    README.md
  <slug>-tools/     <- External third-party tools, SDKs, runtimes (outside vault)
    README.md
```

Inside `<parent>/<slug>-dev/README.md`, write a one-line header stating it holds standalone /
graduated code repositories for `<slug>`. Inside `<parent>/<slug>-tools/README.md`, write a
one-line header stating it holds external third-party tools, SDKs, and runtimes for `<slug>`
(flat, one folder per tool).

Inside `<parent>/<slug>/`, ensure these folders exist:
- `Archive/` (with empty `Archive/.gitkeep`)
- `Human/` (empty)
- `Tools/` (empty)
- `Wiki/` (with `Wiki/_Index.md`)
- `_Wiki_images/` (empty)
- `_templates/` (`workspace/`, `project/`, `session.md`, `skill.md`)
- `Ops/` (`_shared/`, `sessions/`, `workspaces/`, `skills/`, and optionally `scripts/` if copying helpers)

## Step 4 — Copy the Verbatim Core Files & All 14 Skills

Copy the following **verbatim** from the source `vault-template` folder into `<parent>/<slug>/`
(never copying `Human/`, `.git/`, or `__pycache__/`):

1. **Root files:** `AGENTS.md`, `CLAUDE.md`, `README.md`, `START-HERE.md`, `_Index.md`,
   `_inbox.md`, `.gitignore`.
2. **Templates & Wiki map:** `Wiki/_Index.md`, `_templates/session.md`, `_templates/skill.md`,
   `_templates/workspace/{AGENTS.md, CLAUDE.md, CONTEXT.md}`,
   `_templates/project/{CONTEXT.md, CURRENT.md, BRIEF.md, DESIGN.md, LOG.md}`.
3. **Operations & shared guides:** `Ops/CONTEXT.md`, `Ops/STATE.md`, `Ops/todo.md`,
   `Ops/workspace-registry.json`, and all 5 files in `Ops/_shared/`:
   - `context-maps.md`
   - `agent-conventions.md`
   - `harness-rules.md`
   - `continuous-learning.md`
   - `backup-policy.md`
4. **All 14 skills verbatim (`Ops/skills/_Index.md` + every skill folder, including any `references/`, `LICENSE.txt`, and `scripts/` inside them):**
   - `Ops/skills/vault-setup/`
   - `Ops/skills/session-start/`
   - `Ops/skills/session-end/`
   - `Ops/skills/session-search/`
   - `Ops/skills/project-engineering/` (includes `references/discovery.md`)
   - `Ops/skills/vault-context-maintenance/` (includes `references/checkers.md` and `scripts/`)
   - `Ops/skills/research/`
   - `Ops/skills/grill-me/`
   - `Ops/skills/design-grill/`
   - `Ops/skills/design-drift/`
   - `Ops/skills/skill-creator/` (includes `scripts/layout.py`)
   - `Ops/skills/mcp-dependency-review/` (includes `LICENSE.txt` and `scripts/json_members.py`)
   - `Ops/skills/mcp-codemode/` (includes `scripts/proxy.mjs`, `wrap_mcp.py`, `smoke_proxy.py`)
   - `Ops/skills/eval-harness/` (includes `LICENSE.txt` and `references/eval-case.md`)
5. **Optional helper scripts (if requested):** `Ops/scripts/{scaffold.py, check-context-docs.py, sync-harness-skills.py}`.

## Step 5 — Customize Local `Ops/HOST.md` (and `Ops/host.local.json`)

Write `<parent>/<slug>/Ops/HOST.md` tailored to **this device** with:
- Today's ISO date, actual hostname and OS
- Exact paths of `<parent>/<slug>`, `<parent>/<slug>-dev`, and `<parent>/<slug>-tools`
- An explicit statement that **no administrative, deployment, or publishing approvals are granted**

Also write gitignored `<parent>/<slug>/Ops/host.local.json`:
```json
{
  "schema_version": 1,
  "vault_name": "<chosen name>",
  "slug": "<slug>",
  "vault_root": "<parent>/<slug>",
  "dev_root": "<parent>/<slug>-dev",
  "tools_root": "<parent>/<slug>-tools"
}
```

## Step 6 — Generate Multi-Harness Skill Adapters (Default: Yes)

For each of the 14 skills in `Ops/workspace-registry.json`, create a regular-file thin
Markdown adapter (no OS symlinks or NTFS junctions needed) at BOTH:
- `<parent>/<slug>/.agents/skills/<name>/SKILL.md`
- `<parent>/<slug>/.claude/skills/<name>/SKILL.md`

Each adapter keeps the exact `name:` and quoted `description:` frontmatter from the
canonical `Ops/skills/<name>/SKILL.md` and this body:

```markdown
# <Title Case Skill Name>

Read [../../../Ops/skills/<name>/SKILL.md](../../../Ops/skills/<name>/SKILL.md) and follow its workflow. Resolve relative resources from that canonical directory.

This generated thin adapter exposes the canonical skill across harnesses without OS link/junction issues. It adds no independent authorization or policy.
```

## Step 7 — Verify & Report

Inspect what was actually created on disk and verify:
1. `<parent>/<slug>`, `<parent>/<slug>-dev`, and `<parent>/<slug>-tools` exist side by side
   and no pre-existing unrelated files were overwritten.
2. `Human/` and `Ops/workspaces/` are empty; `Archive/.gitkeep` exists.
3. All 14 `Ops/skills/<name>/SKILL.md` files were copied verbatim and match
   `Ops/workspace-registry.json` (plus their `.agents/skills/` and `.claude/skills/` adapters
   if generated).
4. `Ops/HOST.md` records the real local paths and explicitly grants zero approvals.
5. Relative links in `AGENTS.md`, `START-HERE.md`, `_Index.md`, `Ops/CONTEXT.md`, and
   `Ops/skills/_Index.md` point to real files.

Report the exact created paths, confirm whether the skills were copied verbatim from the
source template, list what remains `UNVERIFIED` (such as native harness slash-command pickup
until restarted), and ask what first real workspace or project I want to create.
