# Behavioral evaluation case

Use the project's existing format when it already captures these facts. This is
a record template, not a runner configuration or permission to execute a candidate.

```text
Case ID / task family:
Decision and observed failure or risk:
Baseline revision:
Candidate revision and intended difference:
Model / settings / available tools:
Fixture revision or digest:
Initial workspace and memory state:
Allowed effects and prohibited effects:
User request given to the candidate:
Observable success criteria:
Grader location and how candidate writes are excluded:
Reset procedure:
Development or held-out validation:
Trial count and retry budget:

Trial / variant:
Actual outputs and resulting state:
Successes / attempts:
First-attempt result and retry outcomes:
Time / measured cost / unavailable metrics:
Regression results:
Grader or environment errors:
Evidence location:

Decision: retain / revise / KEEP_BASE / UNVERIFIED
Attribution limits and next action:
```

Do not put real secrets in fixtures or answer keys in a solver-visible directory.
Keep a failed or interrupted run distinct from an unattempted trial. Inspect
existing receipts before resuming an uncertain mutation or duplicating a run.
