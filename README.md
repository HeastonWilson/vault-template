# Portable Vault Template

A plain-text workspace architecture for working with AI coding assistants (Claude Code,
Codex, Antigravity, Cursor, etc.) across Windows, macOS, and Linux — with no database,
cloud lock-in, or personal data baked in.

**Jump to:** [What This Is](#what-this-is) · [How It Helps](#what-it-does--how-it-helps) ·
[Limitations](#limitations-what-it-is-not) · [How to Use It Effectively](#how-to-use-it-effectively) ·
[Installation](#installation) · [Included Skills](#included-skills-14)

---

## What This Is

This template gives you three things inside a simple, portable folder layout:

1. **A short operating contract ([AGENTS.md](AGENTS.md))** that tells any AI assistant how to
   find context, when to ask before acting, how to protect your personal files, and how to
   verify its own work.
2. **A lightweight project structure ([_templates/](_templates/project/CONTEXT.md))** where
   every project keeps a 1-screen handoff (`CURRENT.md`), a task map (`CONTEXT.md`), and
   current-only specs (`BRIEF.md`, `DESIGN.md`) — while heavy code and SDKs live outside the
   vault in sibling folders.
3. **14 reusable agent skills ([Ops/skills/](Ops/skills/_Index.md))** plus standard-library
   Python checks that validate links, handoffs, skill metadata, and multi-harness discovery.

Everything is plain Markdown, JSON, and standard-library Python (plus one zero-dependency
Node.js proxy inside `mcp-codemode`). You can open it in Obsidian, VS Code, any editor, or
any terminal.

---

## What It Does & How It Helps

- **Fixes session amnesia:** Fresh chats normally start cold and waste tokens guessing where
  things live. Here, every project has a 100–200 word `CURRENT.md` (`Done when` /
  `Last verified` / `Next`) and a `CONTEXT.md` task map, so a new session resumes in seconds.
- **Stops agents from guessing or drifting:**
  - Vague requests trigger a short readback (end result, guesses, exclusions) before work starts.
  - `BRIEF.md` and `DESIGN.md` hold only what is currently true (superseded decisions are
    rewritten in place, never stacked).
  - Noisy machine proof (UUIDs, long hashes, PIDs, raw logs) stays in `evidence/`, keeping
    decision docs clean and readable.
  - `check-context-docs.py` catches bloated handoffs, machine noise, and broken relative links.
- **Keeps context small and fast:** Skills load on demand instead of bloating every prompt.
  Heavy code repos live in `<slug>-dev/` and external tools/SDKs live in `<slug>-tools/`
  right beside your vault so the vault itself stays tiny. Large stdio MCP servers (15–20+
  tools) can be wrapped into 2 compact tools via `mcp-codemode`.
- **Works across devices and harnesses:** `sync-harness-skills.py` generates regular-file
  thin adapters in `.agents/skills/` and `.claude/skills/`, so Claude Code, Codex, and
  Antigravity discover the same canonical skills without OS symlink/junction headaches.

---

## Limitations (What It Is NOT)

Be clear-eyed about what plain-text rules can and cannot do:

- **Not an OS security sandbox:** Rules like "`Human/` is off-limits" and "never auto-push"
  are *agent behavior instructions*, not OS-level file permissions. Store real credentials in
  a password manager or OS secret store — never in vault files.
- **Not automatic or self-running:** Installing the template starts no background daemon,
  cron job, cloud sync, or backup schedule. You still control Git commits, pushes, and
  off-device backups.
- **Not immune to LLM mistakes:** Models can still miss prose rules or claim success too
  early. The architecture works best when you actually run the verification scripts
  (`check-context-docs.py`, `check_skills.py`, `sync-harness-skills.py --check`) and inspect
  real outputs.
- **Not for throwaway questions:** Don't create workspaces or project folders for quick
  one-off chats. Only add a workspace or project when real work spans multiple sessions.

---

## How to Use It Effectively

### 1. Keep the 3-folder layout clean
When deployed with a vault name (for example `vault` under `C:\` or `~/`), everything stays
grouped together in your file browser while keeping heavy binaries out of the vault:

```text
<parent>/
  vault/          <- Main vault: rules, maps, handoffs, skills, Wiki/, Human/
  vault-dev/      <- Standalone / graduated code repositories (outside the vault)
  vault-tools/    <- External third-party tools, SDKs, runtimes (outside the vault)
```

### 2. Point the agent — don't dump the whole vault
- **Starting or resuming a project:** Point the agent straight to
  `Ops/workspaces/<Workspace>/projects/<slug>/CURRENT.md` (not "read everything in the vault").
- **Unsure where something goes:** Let the agent check [Ops/CONTEXT.md](Ops/CONTEXT.md).
- **Keep `Human/` strictly yours:** Put personal notes/journals in `Human/`. Agents will
  not read or touch it unless you explicitly point to a specific file or excerpt in chat.
- **Keep `Archive/` read-only:** Move retired material into `Archive/` and don't edit it there.

### 3. Follow a simple project rhythm
1. **Create structure only when needed:**
   ```text
   python -B Ops/scripts/scaffold.py workspace Apps --purpose "Personal software and utilities."
   python -B Ops/scripts/scaffold.py project Apps my-tool --purpose "Small CLI helper." --external-repo
   ```
2. **Lock decisions before building:** Run `grill-me` for technical plans or `design-grill`
   for UI/visual work so ambiguities are resolved before code is written.
3. **Build in verified slices:** Use `project-engineering` to implement one bounded increment
   at a time and verify actual behavior.
4. **Check for drift:** Run `check-context-docs.py --project <folder>` after editing project
   docs, and `design-drift` whenever code has moved ahead of `DESIGN.md`.
5. **Close out cleanly:** Run `session-end` when pausing or finishing so `CURRENT.md` stays
   under 250 words and the next session can pick up cold.

### 4. Quick cheat sheet

| When you want to… | Use |
| --- | --- |
| Set up a new vault or onboard a fresh agent | `vault-setup` |
| Pick up where you left off or check the queue | `session-start` |
| Wrap up, refresh `CURRENT.md`, or write a task log | `session-end` |
| Find a decision from an older session | `session-search` |
| Pressure-test a rough plan or spec before coding | `grill-me` |
| Lock a UI/visual creative brief before building | `design-grill` |
| Turn an idea into a plan or ship a verified increment | `project-engineering` |
| Check whether `DESIGN.md` still matches the code | `design-drift` |
| Repair broken maps, links, or stale handoffs | `vault-context-maintenance` |
| Research a topic with primary-source citations | `research` |
| Create or revise a reusable vault skill | `skill-creator` |
| Audit an MCP config before enabling it | `mcp-dependency-review` |
| Wrap a large stdio MCP (15–20+ tools) into 2-tool Code Mode | `mcp-codemode` |
| Compare whether a prompt/skill change actually helped | `eval-harness` |

---

## Installation

### Option 1 — Python Deploy (Recommended, Python 3.9+ stdlib only)

Zero third-party packages. Works identically on Windows, macOS, and Linux, refuses to
overwrite existing unrelated files or follow symlinks/junctions, and sets up `<slug>`,
`<slug>-dev`, `<slug>-tools`, `Ops/HOST.md`, and multi-harness skill adapters automatically.

**From this template folder:**
```text
python deploy.py                                              # Interactive wizard
python deploy.py --name my-vault --parent /path/to/parent     # Non-interactive named deploy
python deploy.py --name my-vault --parent /path/to/parent --init-git
```

**Or export a single self-contained `.py` file to drop onto any device:**
```text
python deploy.py --bundle /path/to/deploy-vault.py
# On the target machine:
python deploy-vault.py
python deploy-vault.py --name my-vault --parent /path/to/parent
```

**Template maintenance & verification commands:**
```text
python deploy.py --validate
python deploy.py --refresh-manifest
python -B Ops/tools/vault-template/test_manage.py
```

### Option 2 — No-Script LLM Setup (Using Verbatim Template Files)

If you prefer not to run Python, download or clone this repository so your AI assistant can
copy the **exact, verbatim** files from `AGENTS.md`, `Ops/_shared/`, `_templates/`, and all
14 `Ops/skills/<name>/` directories — rather than guessing skill instructions from short
summaries.

Then open [PROMPT-ONLY-SETUP.md](PROMPT-ONLY-SETUP.md), copy everything below the horizontal
rule, and paste it into Claude, ChatGPT, Gemini, Codex, or Antigravity along with the
downloaded template folder (or repo URL).

*(For a shorter architecture-only prompt when attaching the seed or bundle, see
[SCAFFOLD-SKELETON-PROMPT.md](SCAFFOLD-SKELETON-PROMPT.md). For day-one entry inside a
deployed vault, see [START-HERE.md](START-HERE.md).)*

---

## Included Skills (14)

Every skill is name-agnostic and lives canonically under `Ops/skills/<name>/SKILL.md`
(indexed in [Ops/skills/_Index.md](Ops/skills/_Index.md) and
[Ops/workspace-registry.json](Ops/workspace-registry.json)):

- **Operations & continuity:** [vault-setup](Ops/skills/vault-setup/SKILL.md),
  [session-start](Ops/skills/session-start/SKILL.md),
  [session-end](Ops/skills/session-end/SKILL.md),
  [session-search](Ops/skills/session-search/SKILL.md),
  [vault-context-maintenance](Ops/skills/vault-context-maintenance/SKILL.md)
- **Planning, design & engineering:** [grill-me](Ops/skills/grill-me/SKILL.md),
  [design-grill](Ops/skills/design-grill/SKILL.md),
  [project-engineering](Ops/skills/project-engineering/SKILL.md),
  [design-drift](Ops/skills/design-drift/SKILL.md),
  [research](Ops/skills/research/SKILL.md)
- **Skills, MCP & evaluation:** [skill-creator](Ops/skills/skill-creator/SKILL.md),
  [mcp-dependency-review](Ops/skills/mcp-dependency-review/SKILL.md),
  [mcp-codemode](Ops/skills/mcp-codemode/SKILL.md),
  [eval-harness](Ops/skills/eval-harness/SKILL.md)
