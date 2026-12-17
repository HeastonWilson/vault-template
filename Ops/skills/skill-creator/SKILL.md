---
name: skill-creator
description: Create, revise or audit a reusable vault skill when a workflow should become repeatable. Covers the skill file, folder layout, local harness discovery and stdlib validation.
---

# Author a vault skill

Start with one real request the skill should handle. Identify what a future agent needs to know to make a better decision. Check the [Skills Index](../_Index.md) first for an existing skill that already owns that work. For an audit, report findings. For a settled creation or revision request, make the change.

## Skill template and naming

Use [_templates/skill.md](../../../_templates/skill.md) for a new skill or substantial revision.
Give each skill a short, lowercase hyphenated directory and matching frontmatter `name:` (for
example `Ops/skills/<skill-name>/SKILL.md`). Preserve an existing skill's name and callers when
revising it; a rename needs its own migration. Describe the trigger precisely enough to
distinguish nearby requests. Remove author comments and empty sections.

Write the outcome, actual input fields, decisions in the order they apply, and expected output.
Keep a sentence only when removing it would change what an agent chooses, does, records or
verifies. Cut repeated policy and process narration. Follow [harness rules](../../_shared/harness-rules.md).

## Outputs and permissions

Name the destination and any approval the action actually requires. Write authorized changes at
their canonical location. Runtime inputs and generated deliverables stay out of the skill package.
Wiki writes, destructive operations, deployments and external effects retain their existing gates.

For tool-dependent steps, state prerequisites and degraded behavior clearly. Optional local hints
may live under string-valued frontmatter `metadata` (`vault-effort`, `vault-min-tier`,
`vault-tools`). Tool permissions belong to the host, never to the skill file.

## Choose the folder layout

For a self-contained procedure, propose only `SKILL.md`. For a multi-file skill, run
[scripts/layout.py](scripts/layout.py) from this skill's directory with
`python -B scripts/layout.py`:

| What the worker does | Layout argument | Destination |
| --- | --- | --- |
| Runs a program | `--script FILE` | `scripts/` |
| Reads a lookup or policy at a decision | `--reference FILE` | `references/` |
| Copies a starter file into the result | `--asset FILE` | `assets/` |

Keep the core workflow in `SKILL.md` and link each resource relative to the skill directory at its
point of use. Before scaffolding a multi-file skill, confirm the resulting file paths and reason
for each supporting file.

## Test, register and validate

1. **Derive expected cases before drafting:** include an ordinary success, each consequential
   decision branch, and a boundary/should-not-trigger case. Keep test fixtures outside the skill
   package.
2. **Exercise the skill:** run any bundled script directly from the skill directory, and for
   multi-file skills verify layout with `python -B Ops/skills/skill-creator/scripts/layout.py --check Ops/skills/<name> ...`.
3. **Register routes together:** add or update entries in [Ops/CONTEXT.md](../../CONTEXT.md),
   [Ops/skills/_Index.md](../_Index.md) and [Ops/workspace-registry.json](../../workspace-registry.json).
4. **Sync and validate (stdlib-only, cross-OS):** from the vault root run:
   - `python -B Ops/scripts/sync-harness-skills.py` (or `--check` for a read-only audit) to keep
     `.agents/skills/` and `.claude/skills/` adapters aligned.
   - `python -B Ops/skills/vault-context-maintenance/scripts/check_skills.py Ops/skills/<name>/SKILL.md --adapter .agents/skills/<name>/SKILL.md Ops/skills/<name>/SKILL.md --adapter .claude/skills/<name>/SKILL.md Ops/skills/<name>/SKILL.md`
   Inspect `fully_verified`, not exit 0 alone.
5. **Behavioral comparison:** to claim a revision improved agent behavior rather than just passing
   lint checks, compare baseline and candidate on the same cases using
   [eval-harness](../eval-harness/SKILL.md) and record the evidence block from
   [harness rules](../../_shared/harness-rules.md#3-record-the-evidence-not-just-the-rule).
