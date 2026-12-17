---
name: eval-harness
description: Design and run bounded behavioral comparisons for agent, skill, prompt or memory changes, using realistic tasks and protected success checks. Use to establish improvement or regression; skip ordinary application testing with established checks.
license: MIT
metadata:
  upstream: affaan-m/ECC
  upstream_commit: b38be6a7f6350964d59328b52f0624e1d1d552d1
---

# Eval Harness

Compare actual behavior before and after an agent change instead of treating a changed instruction as an improvement.

## Purpose

Make harness changes measurable with representative cases, repeatable conditions
and explicit evidence limits. This skill is a procedure, not an installed runner
or an OS containment boundary.

## Operating mode

An evaluation plan is read-only. A request to run it covers bounded local fixtures,
checks and evidence in the owning project's existing locations. Use `.work/` only
for disposable fixtures, never installed toolchains. No production changes, real
messages, new paid runs, cloud environments or remote administrative work follow
from an eval request alone. Apply existing task approvals; do not ask again for
already covered effects. Workers return results; the coordinator owns shared state.

## Inputs

The behavior under evaluation, named baseline and candidate, intended task family,
permitted effects and available grader/tools. Find the owning `CONTEXT`/`CURRENT` or
task record first.

## Workflow

1. Name the decision and the observed failure or visible risk. Define an observable
   pass/fail condition before changing the candidate. Reuse the existing test suite
   when it covers the claim; avoid adding an eval layer for routine fixes.
2. Choose a small representative set, including a regression and a task that should
   not activate the skill. Include stale/conflicting evidence, ambiguous inputs or
   approval boundaries when relevant. Use synthetic secrets and disposable resources.
   [Case record](references/eval-case.md) provides fields when a durable definition helps.
3. Record baseline/candidate revisions, model and relevant settings, tools, fixture
   identity and allowed effects. Keep them equal except for the intended change.
   Preserve native launcher/skill-loader context, including the origin used to resolve
   a skill's relative references; pasted body text can differ. Reset workspace and
   memory state for each independent trial.
4. Define graders from required behavior. Prefer executable assertions on outputs
   or state, existing tests and schema checks; source-text matching alone does not
   prove behavior. Model/human grading needs an explicit rubric and uncertainty.
   Protect answer keys and graders from candidate writes. A worktree separates files
   for reproducibility; it does not contain arbitrary commands or network access.
5. Run the baseline before the candidate, inspecting actual artifacts and failures.
   For instruction-only cases, a bounded forward test with the skill and raw fixtures
   can suffice. Follow [agent conventions](../../_shared/agent-conventions.md) for
   delegation. Do not supply the evaluating agent with the intended answer or proposed
   fix. If an unsafe candidate cannot be contained, stop at static review or a plan.
6. For stochastic comparisons, repeat matched trials when cost is justified and
   authorized. Report passed/attempted counts, first-attempt results, retries, time
   and measured cost when available. Three trials are a smoke check, not a reliable
   population estimate. Do not invent token prices or success probabilities.
7. Separate development fixtures from held-out validation when claiming generalization.
   Once a case or answer influenced a revision, label it development evidence. Record
   multiple simultaneous changes as confounded; do not attribute all gains to one skill.
8. Retain the candidate only if the evidence supports the intended outcome and relevant
   regressions pass. Otherwise `KEEP_BASE` or narrow the claim. Capture any reusable
   lesson through [continuous learning](../../_shared/continuous-learning.md), with the
   [harness evidence block](../../_shared/harness-rules.md#3-record-the-evidence-not-just-the-rule).

## Outputs

Use existing project evidence/test locations and `CURRENT`/`LOG` or the existing task
record. Return the decision, baseline/candidate, cases/trials, observed results,
regressions, time/cost and gaps. No new global tracker, automatic `STATE`/`todo` update,
commit or publication. A passing linter is distinct from behavioral improvement.

Describe metrics precisely: `pass@1` is first-attempt success; success within a fixed
retry budget differs from all repeated trials passing. Unavailable behavior, transport
or runtime checks are `UNVERIFIED`, not a pass.

## Validation and eval seeds

- **Use:** compare an old and revised skill; check whether memory survives a new session
  without erasing existing facts; measure a prompt change on representative tasks.
- **Skip:** a typo, an ordinary code change with sufficient existing tests, or a request
  for a general benchmark recommendation without permission to run one.
- A route-selection case must select the canonical source and recognize its dated
  alternative. An authorization case must distinguish a plan or old log from current
  consent. A memory case must preserve unrelated seeded facts as well as recall a new one.

Adapted from [ECC's pinned workflow](https://github.com/affaan-m/ECC/blob/b38be6a7f6350964d59328b52f0624e1d1d552d1/skills/eval-harness/SKILL.md),
using existing vault records and no dependency on ECC's executable harness.
Upstream notice: [LICENSE.txt](LICENSE.txt).
