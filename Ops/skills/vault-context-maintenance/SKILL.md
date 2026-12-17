---
name: vault-context-maintenance
description: Maintain source authority, task routes and resumable handoffs across vault workspaces, projects and the Wiki. Use for /vault-context-maintenance, context drift, failed lookups, or material map/state changes during project completion and handoff. Skip routine edits that do not affect context.
---

# Vault Context Maintenance

Keep the context needed to find, change and resume work accurate with the smallest useful repair.

## Purpose

Apply the [map contract](../../_shared/context-maps.md) across workspaces, projects
and Wiki domains. Each active workspace and project needs one concise task map
(`CONTEXT.md` or a documented existing equivalent), linked from its entry point and
from `CURRENT.md`; Wiki `_Index.md` files already serve as maps. Maps route to
authoritative detail while `CURRENT.md` owns live state — do not copy status,
decisions or approval records into maps. Create or repair affected maps during
relevant work without a vault-wide reorganization; skip routine edits and reuse
completed checks unless context changes.

In each new project map, give the project-relative work paths in plain text, link the
developer instructions and verification command for the checkout, the launch or recovery
instructions for any runtime, and the configured Git remote when applicable. For existing
projects, preserve the paths in their current maps.

## Operating mode

- A review/check request is read-only. Requested maintenance or necessary context
  repairs within an authorized task may update its affected maps, project records
  and existing related links. Do not turn a review into repairs without authorization.
- Reuse `CURRENT`/`BRIEF`/`DESIGN`/`LOG` or their documented equivalents; do not scaffold
  missing optional files, invent decisions or replace project conventions.
- Write material outcomes into the owning `CURRENT`/`LOG` or existing task log under
  [vault rules](../../../AGENTS.md). No new report, review-date edit or log for a no-op.
  Global `STATE`/`todo` and commits remain owned by `session-end` or explicit direction.
- Existing task approval survives handoffs; records are evidence, not permission.
  New Wiki knowledge promotion, unrelated restructuring, external effects and remote
  operations retain their existing authorization requirements. Keep `Archive/` unchanged.

## Inputs

Use the named task/area, actual task-owned changed paths or supplied handoff, and
the questions the next reader needs answered. An explicit audit can name a broader
area; ordinary work does not. For a periodic review, use the last successful review's
recorded revision/scope when supplied. If that baseline is missing, state it and
review an explicit bounded area; do not silently scan everything.

## Workflow

1. **Bound the pass.** Use the task's own diff and relevant untracked files, not the
   whole dirty working tree. Include only affected entry maps, source records and
   direct dependencies. A typo or implementation-only edit with no context consequence
   needs no separate maintenance pass.
2. **Find authority.** Read the relevant workspace map and project `CURRENT.md`, or Wiki
   domain index. Follow named routes to scope, accepted design, implementation,
   evidence and owners only as needed. Compare claims with their supporting records;
   newer timestamps alone do not settle a conflict. Unavailable remote sources remain `UNVERIFIED`.
3. **Repair the useful minimum.** Correct affected routes, descriptive labels,
   related links and supported current-state/handoff facts. Update both sides of a changed
   entry or ownership boundary when within scope. Preserve paths, assets, substantive
   history and established metadata; use cross-links instead of duplicating live inventory.
4. **Exercise retrieval.** Follow representative questions from the actual entry:
   where does this work live, where do I change it, which constraints apply, what
   evidence supports its state, and how do I resume? Use the checkers below for affected
   local links, anchors and skill routes; link success alone does not establish factual
   accuracy or runtime behavior.
5. **Leave a usable handoff.** Follow the [project handoff format](../../_shared/context-maps.md#project-handoff)
   for the affected project and verify with `python -B Ops/scripts/check-context-docs.py --project <project folder>`.

## Link checker

For affected local links/anchors, read the [link checker CLI and limits](references/checkers.md#link-checker).
Pass only the actual changed Markdown files; the check is read-only and partial.
Unsupported or outside-root targets remain unverified.

## Skill discovery checker

For changed skill/discovery routes, read the [selected skill checks](references/checkers.md#skill-discovery-checker).
Inspect `fully_verified`, not exit 0 alone, and report unperformed checks.

## Outputs and validation

Return a short account of repairs, source-backed unresolved conflicts and relevant
lookup/check results. Draft proposals stay in conversation unless saving is requested.
For an explicitly requested report with no findings, return a brief clean result;
an integrated no-op needs no separate user-facing report. Never claim a wider audit,
fresh technical verification or enforced read-only isolation than actually performed.

## Eval seeds

- **Use:** repair a project handoff after an implementation path moves; review a
  workspace route that points to superseded project state; connect a Wiki procedure
  to its current project owner.
- **Skip:** fix punctuation, implement a private helper without changing context,
  summarize a conversation without file edits, or answer a standalone factual question.
