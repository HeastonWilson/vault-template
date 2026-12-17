# Selected context and skill checks

Read the relevant checker section when validating affected links or skill routes.
All commands below run from the vault root using only the Python standard library.

## Link checker

[check_links.py](../scripts/check_links.py) reads explicit Markdown files and linked
local heading targets, prints JSON and writes nothing. From the vault root:

```text
python -B Ops/skills/vault-context-maintenance/scripts/check_links.py Ops/skills/vault-context-maintenance/SKILL.md
```

Pass the actual changed maps/records as positional files. Directories and sources
outside the selected root are rejected; there is no recursive discovery. `--root`
supports isolated fixtures. Exit 0 means supported local links resolve, 1 means
failures, 2 means invalid inputs. Remote/outside-root targets and unsupported
fragments are reported as unverified.

## Skill discovery checker

[check_skills.py](../scripts/check_skills.py) checks explicit `SKILL.md` routes for
required `name`/`description` strings, valid names matching canonical directories,
conflicting names, broken routes and local Markdown links. Symlinks or junctions to
the same canonical file are counted once. It reads no skill code and runs none.

Generated thin text adapters (`.agents/skills/` and `.claude/skills/`) are separate
files. Declare their relationship explicitly; the checker validates both files,
matching required metadata and a body reference to the canonical file:

```text
python -B Ops/skills/vault-context-maintenance/scripts/check_skills.py Ops/skills/vault-context-maintenance/SKILL.md --adapter .agents/skills/vault-context-maintenance/SKILL.md Ops/skills/vault-context-maintenance/SKILL.md
```

Pass only affected routes. `--adapter ADAPTER CANONICAL` may repeat. `--root`
supports disposable fixtures. JSON includes source lines, diagnostic codes and
counts without leaking field/body values. Exit 0 means supported checks passed,
1 means findings, 2 means invalid input. Inspect `fully_verified` rather than
treating exit 0 as a wider validation claim.

Development verification uses Python's built-in unittest runner and
[fixture tests](../scripts/test_check_skills.py):

```text
python -B -m unittest discover -s Ops/skills/vault-context-maintenance/scripts -p test_check_skills.py
```

## Multi-harness adapter sync

[sync-harness-skills.py](../../../scripts/sync-harness-skills.py) reads
[Ops/workspace-registry.json](../../../workspace-registry.json) and generates
portable relative-path thin adapters in `.agents/skills/` and `.claude/skills/`:

```text
python -B Ops/scripts/sync-harness-skills.py
python -B Ops/scripts/sync-harness-skills.py --check
```

Use `--check` for a read-only parity audit (exit 0 when synced, exit 1 on drift).

## Project document checker

[check-context-docs.py](../../../scripts/check-context-docs.py) checks `CURRENT.md`,
`BRIEF.md`, `DESIGN.md`, `CONTEXT.md` and `LOG.md` for handoff length, machine noise
(UUIDs, long hashes, PIDs), garbled encoding and broken local links:

```text
python -B Ops/scripts/check-context-docs.py --project <project folder>
python -B Ops/scripts/check-context-docs.py --current-only
```
