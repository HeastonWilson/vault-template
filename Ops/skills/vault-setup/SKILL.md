---
name: vault-setup
description: Set up a new portable vault on any device with automated naming across sibling vault, dev and tools folders, configure Ops/HOST.md, sync multi-harness skills, scaffold the first workspace/project, and guide day-one operation.
---

# Vault Setup & Onboarding

Automate deploying a fresh vault on any OS (Windows, macOS, Linux) and guide day-one
operation using the bundled standard-library scripts.

## Purpose

Turn the clean template into a ready-to-use local vault with matching sibling directories
so the vault, external code repositories and third-party tools stay grouped together in
the filesystem:

```text
<parent>/
  <slug>/         Vault root (rules, maps, handoffs, skills, Wiki, Human/)
  <slug>-dev/     Graduated / standalone code repositories
  <slug>-tools/   External third-party tools, SDKs and downloaded runtimes
```

## Operating Mode

- **Template stays clean:** Never edit the clean template to hardcode a vault name. Only
  the deployed instance receives the chosen name, sibling paths and local `Ops/HOST.md`.
- **No inherited approvals:** Setup records device paths and OS metadata only. It never
  installs external packages, configures global `~/.claude`/`~/.codex` settings, registers
  MCP servers, creates background services or pushes to remote Git repositories without
  separate owner approval.
- **Non-overwriting:** Refuses unrelated non-empty target directories, symlinks/junctions
  and overlapping paths.

## Mode 1 — Deploy a New Vault from Scratch

1. **Ask two focused questions (if not already provided):**
   - What should the vault be **named**? (Normalized to a lowercase hyphenated slug, e.g.
     `atlas` → `atlas`, `atlas-dev`, `atlas-tools`.)
   - Which **parent directory** should hold `<slug>`, `<slug>-dev` and `<slug>-tools`?
   - Optional: whether to initialize an empty local Git repo (`--init-git`; default off
     unless requested).
2. **Run the automated deployer (stdlib Python 3.9+):**
   - From the template folder (non-interactive for agents):
     ```text
     python -B deploy.py --name "<vault-name>" --parent "<parent-dir>" [--init-git]
     ```
   - Or interactively for a human:
     ```text
     python -B deploy.py
     ```
   - Or from an exported single-file bundle (`python deploy.py --bundle deploy-vault.py`):
     ```text
     python -B deploy-vault.py --name "<vault-name>" --parent "<parent-dir>" [--init-git]
     ```
   The script automatically:
   - Validates the template manifest, links and skills before copying.
   - Installs the vault atomically into `<parent>/<slug>`.
   - Creates `<parent>/<slug>-dev` and `<parent>/<slug>-tools` (with minimal `README.md` indexes).
   - Populates `<parent>/<slug>/Ops/HOST.md` with the local OS, hostname, Python version and
     exact sibling paths (keeping administrative approvals explicitly unconfigured).
   - Writes gitignored `<parent>/<slug>/Ops/host.local.json` so local scaffolding scripts
     know the sibling paths automatically.
   - Runs `Ops/scripts/sync-harness-skills.py` to generate `.agents/skills/` and
     `.claude/skills/` adapters for multi-harness discovery (pass `--no-sync-skills` to skip).
3. **Verify the deployed vault:**
   - Run `python -B Ops/scripts/sync-harness-skills.py --check` from `<parent>/<slug>`.
   - Inspect `Ops/HOST.md` with the owner and record any host-specific elevation/backup notes
     only if needed.

## Mode 2 — Day-One Operation & Scaffolding

Do not invent placeholder workspaces or projects. When the owner is ready to start real work:

1. **Create a workspace** (automated via [Ops/scripts/scaffold.py](../../scripts/scaffold.py)):
   ```text
   python -B Ops/scripts/scaffold.py workspace "<WorkspaceName>" --purpose "<one-sentence scope>"
   ```
   Creates `Ops/workspaces/<WorkspaceName>/{AGENTS.md,CLAUDE.md,CONTEXT.md,projects/}` from
   `_templates/workspace/` and registers the route in [Ops/CONTEXT.md](../../CONTEXT.md) and
   [Ops/workspace-registry.json](../../workspace-registry.json).
2. **Create a project inside a workspace:**
   ```text
   python -B Ops/scripts/scaffold.py project "<WorkspaceName>" "<project-slug>" --purpose "<one-sentence goal>" [--external-repo]
   ```
   Creates `Ops/workspaces/<WorkspaceName>/projects/<project-slug>/{CONTEXT.md,CURRENT.md,BRIEF.md,DESIGN.md,LOG.md}`
   from `_templates/project/`, links it in the workspace's `CONTEXT.md`, optionally creates
   `<parent>/<slug>-dev/<project-slug>` when `--external-repo` is passed (reading `<slug>-dev`
   from `Ops/host.local.json`), and validates the new docs with `check-context-docs.py` and
   `check_links.py`.
3. **Know the core operating rhythm:**
   - **Start a named task:** open workspace `CONTEXT.md` + project `CURRENT.md` (load `BRIEF`/`DESIGN` only as needed).
   - **Vague request:** give a short readback (outcome, filled-in guesses, exclusions) and wait for go-ahead.
   - **Uncertain plan / UI design:** run [grill-me](../grill-me/SKILL.md) or [design-grill](../design-grill/SKILL.md) before building.
   - **Execute a project increment:** run [project-engineering](../project-engineering/SKILL.md); check code vs. spec with [design-drift](../design-drift/SKILL.md).
   - **Adopt an MCP server:** audit with [mcp-dependency-review](../mcp-dependency-review/SKILL.md); wrap large/chatty stdio servers (20+ tools) with [mcp-codemode](../mcp-codemode/SKILL.md) inside the owning workspace (never vault root).
   - **Add a new reusable workflow:** author and validate it with [skill-creator](../skill-creator/SKILL.md).
   - **Verify edited project docs:** `python -B Ops/scripts/check-context-docs.py --project <project-dir>`.
   - **Close out or hand off:** run [session-end](../session-end/SKILL.md); resume later with [session-start](../session-start/SKILL.md) or search history with [session-search](../session-search/SKILL.md).

## Outputs and Verification

Report the created vault root, `<slug>-dev` and `<slug>-tools` paths, checks actually run
(`validate`, `sync-harness-skills.py --check`, `check-context-docs.py`), any skipped optional
steps (`--init-git`, native harness slash-command pickup) marked as `UNVERIFIED`, and the exact
next step.
