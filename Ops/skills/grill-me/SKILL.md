---
name: grill-me
description: Relentlessly interview the owner about a plan, architecture, or design — one decision branch at a time — until every material ambiguity is resolved into a shared decision record before implementation.
---

# Grill Me

## Purpose

Resolve hidden assumptions, competing tradeoffs and edge cases through a focused, interactive interview before writing code, specs or infrastructure changes. Skip this skill for clear one-line edits, pure factual lookups or already-locked specifications.

## Inputs

Start with the owner's rough idea, plan or problem statement and any named project or files. Before asking a question, inspect the relevant local codebase, `BRIEF.md`, `DESIGN.md` or config files to answer whatever can already be verified from disk.

## Workflow

1. **Map the decision tree silently.** Identify the highest-leverage unknowns first (goal, non-goals, target environment, hard constraints), then their downstream branches (interfaces, data/state, failure modes, security/ops, verification).
2. **Interrogate one branch at a time.** Ask one sharp question per turn (or two tightly coupled sub-questions only when inseparable). Do not dump a wall of questions at once.
3. **Always offer a recommended default.** For every question, state your concrete recommendation and the tradeoff behind it so the owner can accept quickly or steer.
4. **Explore disk instead of asking.** If a question depends on how an existing file, repo or service actually works, read it first and cite what you found.
5. **Challenge contradictions and scope creep.** If two stated preferences collide (for example, zero maintenance vs. a custom real-time pipeline), surface the tension explicitly and force a choice instead of blending both into a vague compromise.
6. **Follow every open branch to resolution.** Keep drilling down into each accepted choice's consequences (edge cases, error states, rollback, acceptance check) until no consequential ambiguity remains.
7. **Stop when aligned.** Do not start editing code, installing tools or deploying during the interview.

## Outputs

Deliver a concise **Decision Record** in chat (or write it to an owner-named file only when explicitly requested) containing:
- **Goal & Success Check:** what the owner will see or be able to do when finished, and how to verify it.
- **Locked Decisions:** each resolved branch and the chosen option.
- **Explicit Non-Goals:** what is intentionally left out.
- **Constraints, Risks & Dependencies:** verified facts from disk plus remaining external blockers.
- **Next Action:** the exact follow-up step (for example, drafting `BRIEF.md`/`DESIGN.md`, running `design-grill` or starting implementation).
