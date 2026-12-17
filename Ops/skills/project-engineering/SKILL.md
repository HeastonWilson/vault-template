---
name: project-engineering
description: "Guide a software or technical project from an uncertain idea to a verified increment using its existing workspace conventions. Use for /project-engineering, engineering discovery, turning a rough idea into a project plan, or executing an agreed project task with verification and handoff. Excludes standalone factual questions, simple edits needing no workflow, and replacing specialized design or operations procedures."
metadata:
  vault-effort: medium
  vault-min-tier: "2"
  vault-tools: '{"required": ["read", "write"], "enhanced": ["grep", "shell", "web_search", "web_fetch"], "degraded_behavior": "Use supplied project context when search or shell is unavailable; report missing repository access and unrun checks explicitly."}'
---

# Project Engineering

Help the owner discover a useful direction, then deliver small verified changes without imposing a second project structure.

## Purpose

Make incomplete ideas workable and agreed tasks executable. A complete specification is not an entry requirement: reducing uncertainty can be the next deliverable. Reuse the same method across software, tooling and technical setup projects while leaving domain decisions with their owning workspace.

## Operating Mode

- **State behavior:** discovery in conversation or authorized project notes; execution within the requested task and existing project gates.
- **Canonical writes:** only the named project's authoritative documentation, implementation, tests and evidence paths established by its own contract. No application writes for a planning-only request.
- **Draft outputs:** options, assumptions, brief proposals and experiment plans in conversation unless saving is requested or covered by the project workflow. Never put project outputs inside this skill.
- **Memory writes:** relevant project `CURRENT`/`LOG` or their existing equivalents when the contract requires them; vault task findings belong in `Ops/sessions/`. Global `STATE`/`todo` remain owned by `session-end` or explicit owner requests.
- **Approval boundary:** a work request covers necessary local implementation and validation within its scope. Skill invocation alone does not authorize a new workspace, routing change, installation, administrative action, destructive change, publication, purchase or external message. Apply existing task-wide authorization and host policy; ask only for an essential decision, expanded effects or a mandatory gate. Do not reopen settled approvals for ordinary fixes, retries or handoffs.

## Inputs

Required: an idea, problem, desired behavior or agreed task, plus an identifiable project when accessing project files. A vague idea is sufficient for conversation-only discovery. Resolve a named target from available context; ask if multiple destinations are plausible rather than choosing an unrelated project.

Optional: examples of current friction, intended users, references, constraints, priority, accepted decisions and desired autonomy. Do not require the owner to fill a template before helping.

## Workflow

### Enter through the existing project

Read applicable instructions and the relevant workspace `CONTEXT.md`, then the project's `CURRENT.md` or documented entry point. Load `BRIEF.md` for scope/constraints and `DESIGN.md` for accepted design only when relevant. Use `ROADMAP`, `LOG`, manifests and code as concrete dependencies require. Do not bulk-load the vault or bootstrap session history for an ordinary task.

Keep existing names and ownership. `BRIEF` normally owns intent and constraints, `DESIGN` accepted decisions, `CURRENT` live position, `ROADMAP` milestones when present, and `LOG` meaningful history. Follow the owning entry point for source and evidence paths (whether in-project `.app/` / `evidence/`, or an external standalone repository). An existing project missing `CURRENT` is not a new scaffold. Do not create optional records, numbered stages, a new tracker or duplicate live inventory.

Select the path from the current request and actual uncertainty:

| Situation | Path |
| --- | --- |
| Idea, frustration, unclear users or direction | Discovery |
| Rough direction with an unresolved consequential choice | Focused discovery, then scope the next increment |
| Agreed feature, bug fix or bounded task | Execution |
| Explicit planning/review only | Discovery or review only; preserve that boundary |

### Readiness and feedback

Check readiness for the **next useful step** from existing context: intended result, constraints, consequential choices and evidence of success. Help shape these when uncertain; do not require a complete workflow up front. Ask only questions whose answers could change that step, explaining why they matter. Investigate technical facts yourself; ask the owner about goals and consequential tradeoffs.

- **Proceed** when enough is known and the step is authorized.
- **Investigate** when bounded research or an authorized experiment can resolve an unknown; name the question and evidence needed.
- **Pause dependent work** when essential input, a decision or approval is missing; specify what is needed and continue independent useful work where possible.

Well-defined approved work proceeds directly without repeated approval rituals. After a meaningful result or new evidence, report what changed, what passed or failed, remaining agreed budget when applicable and the next stopping point.

### Discovery

For uncertain direction or a consequential unresolved choice, read the
[discovery procedure](references/discovery.md). Inspect available evidence, ask only material questions and choose the smallest useful next deliverable. Planning does not authorize implementation. Enter execution only when the current request and existing project gates cover it; preserve settled approvals.

### Execution

1. Define the next increment's compact task contract: deliverable, required acceptance checks, acceptable limitations, stopping condition, constraints, canonical files, uncertainty and authorized effects. Reuse existing requirements and discovery outcomes. Ask only about essential missing decisions; settle routine reversible choices with stated assumptions.
2. Inspect the live working tree and relevant implementation. Preserve concurrent edits, existing behavior and project invariants. Choose one complete, reviewable increment. Fix discoveries that prevent delivery or undermine its result; defer unrelated refactoring and convenience work to the existing backlog.
3. For a coding change, find the repository's documented verification command. Run the focused failing case before and after a bug fix, then the common check before delivery. For a feasibility question, test the uncertain behavior before committing the design. Preserve passing and protected cases; re-run checks when a change invalidates results.
4. Review the diff against scope, acceptance criteria and likely regressions; repair actionable findings within scope before final validation. After two unsuccessful repair cycles following the initial failure, stop repairs and report evidence and options for a decision. Use bounded subagents when useful under [agent conventions](../../_shared/agent-conventions.md). Never claim independent review of your own work.
5. After development checks and review, run remaining acceptance checks and verify claims through actual behavior, tests or runtime observation. Separate pre-existing failures and unavailable checks from verified results.
6. Stop when agreed checks and project gates pass. Update required status/log with decisions, evidence, limitations and next stopping point. Run `python -B Ops/scripts/check-context-docs.py --project <project folder>` when editing project docs. Use `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT` or `UNVERIFIED` where appropriate. For material path, authority or handoff changes, use [vault-context-maintenance](../vault-context-maintenance/SKILL.md).

## Outputs

| Output | Location | Review or acceptance |
| --- | --- | --- |
| Discovery recommendation / proposed next increment | Conversation; named project's `BRIEF`/`DESIGN` only when saving is authorized | Distinguish proposals from accepted decisions |
| Working change and focused tests | Existing canonical code/config/test locations | Observable acceptance checks; owning project gates |
| Verification evidence | Project `evidence/` folder; commands/results in log | Actual output supports the claim |
| Handoff | Project `CURRENT.md` / `LOG.md`; vault findings under `Ops/sessions/` | Concise 1-screen position, verification limits and next action |

Retain verified corrections and narrow improvements to task-used procedures under [continuous learning](../../_shared/continuous-learning.md). Keep credentials out of all records.

## Validation

Before reporting, check that the selected path matches user intent, context came from the actual project, assumptions did not become requirements, writes stayed in owned locations, existing gates and authorization were honored, and each completion claim has evidence.

## Eval Seeds

- **Should trigger:** "Help me explore how to structure this CLI tool"; "Turn this rough feature idea into the next testable increment"; "Use `/project-engineering` to fix this agreed bug, verify it and leave a handoff."
- **Should not trigger automatically:** "What does HTTP 409 mean?"; "Fix this typo in `CURRENT.md`."
