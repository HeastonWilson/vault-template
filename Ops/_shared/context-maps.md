# Workspace and project maps

Each active workspace and project has one concise map that helps a human or agent find the right source and understand how to work there.

## Placement and entry

Use the workspace's `CONTEXT.md` and the project's `CONTEXT.md`. A documented existing README or other entry file may serve as the map if it meets this contract; do not maintain two competing maps. A single-project workspace may use one map for both levels and say so.

A map is reached by link, not loaded on every turn: a workspace's `CLAUDE.md` points at its
`AGENTS.md` (standing rules only), which links the map. Rules that must hold on every task in
the workspace live in `AGENTS.md`; routes, tables and procedure live in the map
([harness-rules.md](harness-rules.md), rule 1).

Keep `CURRENT.md` as live state and link its project map near the top. The normal entry remains workspace context and project current state, followed by relevant map routes. A delegated worker starts from its bounded assignment and named routes; it does not boot the whole vault.

## Project handoff

Write for yourself returning after a few weeks. Aim for 100–200 words with a link to the project map. Keep established headings when a project's tools or readers rely on them.

| What the reader needs | What to write |
| --- | --- |
| Done when | The outcome you want and what will show it is complete. |
| Last verified | One dated observation and a direct link to the result, check or working artifact. Distinguish what is running from what has only been prepared. |
| Next | One action, where to take it and what result to look for. A parked project gets a restart condition. A finished project can say "Complete" and point to the result. |
| Waiting on | Include only a decision or dependency that affects that action. Say who or what can unblock it. |

For concurrent work, use one short row per active effort and identify who owns any shared resource. A project map can route readers to independent efforts with their own handoffs. Detailed proof goes with the evidence, decisions with the design, open backlog with the existing task list, and useful history with the log. Link a detail when it changes what the reader should do. A terminal transcript rarely needs a permanent home.

As a reading test, open the handoff in a fresh session. Can you tell what worked, where to go and how to recognize success? Run `python -B Ops/scripts/check-context-docs.py --current-only --project <folder>` from the vault root to check an edited handoff. Omit `--project` to check handoffs across workspaces. The checker warns above 250 visible words and fails above 300. The reading test catches vague or stale advice even on a short page.

## Project documents

- Project documents (`CURRENT`, `BRIEF`, `DESIGN`, `CONTEXT`, `LOG`) are read to make decisions,
  so machine proof stays out of them: UUIDs, long hashes, process numbers, run/revision/interaction
  IDs and build file names go in a file under the project's `evidence/` folder (create it if missing).
  The document gets a plain sentence and a link to that file. A short commit id is fine. Session
  logs in `Ops/sessions/` are exempt.
- `BRIEF` and `DESIGN` hold only what is in force. When a decision replaces an earlier one,
  rewrite the section in the same edit; note what was replaced in one `LOG.md` line, or move
  long text to the project's `status-history/`. Never stack the new decision above the old
  one. Link to another document instead of copying its text.
- `python -B Ops/scripts/check-context-docs.py --project <project folder>` checks both rules.
  Fix its failures before finishing work that edited those documents.

## Minimum contents

| Map | Required guidance |
| --- | --- |
| Workspace | Purpose and boundaries; projects or work areas with entry links; which shared references to use for which tasks; related workspace owners; existing approval and verification rules or links to them. |
| Project | Purpose; canonical scope, design and state sources; a task-to-source table; existing systems to reuse; implementation and evidence locations; responsible roles; how to proceed when information is missing or conflicting. |

Write route labels in the language of the task: "resume an interrupted task", "change the interface", "find an existing adapter". Folder names alone do not explain when to follow a route. Use relative Markdown links and section anchors where practical. Keep the initial map to a short orientation and a task-route table; move specialist detail into existing referenced documents when it grows.

## Sources and relationships

Name one authoritative source for each kind of information. State stays in `CURRENT`, intent in `BRIEF`, accepted design in `DESIGN`, and history in `LOG` or the owning session record, unless the workspace documents another arrangement. Point to remote canonical records when applicable instead of copying their live inventory.

Show important dependencies and boundaries explicitly: what exists already, which project owns it, when to reuse it, and where to ask a question. Map entries describe role responsibility; they do not authorize messaging, delegation or new access.

When a claim needs a maturity label, distinguish observation, verified finding, accepted decision and superseded material, with supporting source/evidence. These labels describe knowledge; they grant no permission.

## Maintenance and verification

Use [vault-context-maintenance](../skills/vault-context-maintenance/SKILL.md) for
material context changes or failed lookups during project work and handoffs. Keep
the pass scoped to affected routes and source records; routine edits need no audit.

- Create a map with a new workspace or project. For an existing area, repair its map during relevant work; no automatic bulk migration.
- Whoever changes a referenced path, entry point or role updates the affected map in the same task. After moving or renaming files, search for the old path and repair live references.
- Check changed local links and section anchors. Identify remote or unavailable targets rather than claiming they were verified.
- Follow representative task routes from the actual entry point. An intact link is necessary, but the destination must also answer the intended question.
- Missing context means report the missing source and what can still proceed. Conflicting sources mean consult current scope and authenticated owner direction. A map cannot resolve conflict by inventing authority.
