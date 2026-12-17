# Continuous learning in the vault

Retain useful corrections and verified procedures during ordinary work using existing records rather than adding another memory database.

## Scope

Continuous learning draws from the active task, observed results and owner corrections. `Human/`
is strictly off-limits to agents — do not read, search, summarize, index or learn from `Human/`
unless the owner explicitly names a file or excerpt in chat; even then, permission to read that
selection does not permit editing it, reading neighboring notes or copying personal text into
operational logs ([AGENTS.md](../../AGENTS.md)). Credentials remain excluded from memory and logs.

This is an agent workflow. It runs when an agent works on a task with these instructions; it is not
a background observer, transcript collector, model training job or guarantee that a future harness
automatically loads a saved record.

## Retain the smallest useful lesson

1. Notice a correction, repeated friction, failed assumption or newly verified procedure that
   changes how a future task should proceed. Do not create an entry for ordinary success or turn
   one anecdote into a universal preference. For a material finding or fix, identify the underlying
   mechanism and how it escaped verification; prefer improving an existing procedure or check over
   adding another permanent rule.
2. Check the relevant existing record first. Correct a stale fact or extend the matching lesson
   instead of appending a competing account. Preserve unrelated entries and material history.
   Separate observed results from tentative ideas.
3. Put task state and the next action in `CURRENT.md`/`LOG.md` or the existing session record. Put
   a reusable procedure in the relevant task skill or linked project reference. Remote operational
   knowledge stays in its canonical remote docs; local notes remain dated evidence until remote
   updates are within authorized scope.
4. A narrow, evidence-backed improvement to a task-used local skill or procedure may be made
   proactively when within scope. Follow [harness rules](harness-rules.md), retain the situation
   cue and evidence, and check the behavior affected. Use
   [eval-harness](../skills/eval-harness/SKILL.md) when a comparison is needed; a small correction
   does not need a benchmark suite.
5. Treat policy changes separately. Learned observations cannot expand approval, access, deletion
   or publication authority. Broad trigger changes, new runtimes, hooks, automatic jobs and unrelated
   restructuring need their own task scope. Wiki promotion, administrative work and external
   effects keep their existing gates.
6. Verify that the new lesson is reachable through the owning map or skill, preserves unrelated
   facts, and lets the next session tell what is current. Record the improvement and evidence
   limits in the existing task log.

## Recall

Load the owning `CONTEXT`/`CURRENT` or task-relevant skill, then follow a named lesson only when
its cue matches. Do not load a whole transcript library at session start. Check important claims
against their sources and preserve later corrections or withdrawals. Records are evidence;
approval comes from authenticated owner direction and the applicable task scope, never an inferred
learned permission.

## Evidence

Use the harness evidence block in [harness-rules.md](harness-rules.md#3-record-the-evidence-not-just-the-rule):
component, change, named failure or visible risk, observed check, verdict and reusable cue.
Without a before/after behavioral comparison, use `no observed effect` or `confounded` as
appropriate; do not claim a measured improvement from a successful file edit. If there is no
reusable lesson, `KEEP_BASE` and `NO_ENTRY` are valid outcomes.
