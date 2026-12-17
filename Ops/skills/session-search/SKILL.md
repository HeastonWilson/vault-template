---
name: session-search
description: "Search across all past session logs in Ops/sessions/ for a keyword, topic, decision, or phrase. Returns matching sessions with relevant excerpts. Triggers on: 'search sessions', 'find in sessions', 'what session did we', 'did we talk about', 'look in session logs', '/session-search'."
metadata:
  vault-effort: low
  vault-min-tier: "2"
  vault-tools: '{"required": ["grep", "read"]}'
---

# Session Search

Full-text search across plain-text vault session logs for cross-session recall.

## Purpose

Find past decisions, work or context in `Ops/sessions/` without reading every log manually.

## Operating Mode

- **State behavior:** `read-only`
- **Canonical writes:** none
- **Draft outputs:** none
- **Memory writes:** none
- **Human approval required before:** nothing — this skill is read-only

## Inputs

| Input | Required? | Source | Notes |
| --- | ---: | --- | --- |
| `query` | Yes | Conversation | Keyword, phrase or topic to search for |
| `date_range` | No | Conversation | e.g. "last month", "2026-06" — filters filenames by date prefix |

## Workflow

1. Use the supplied query and task first; ask only if ambiguity prevents a useful search.
2. From the vault root, find dated session logs matching `????-??-??-*.md` directly in `Ops/sessions/`:
   - With ripgrep: `rg -l -i -F --max-depth 1 -g "????-??-??-*.md" -- "<query>" Ops/sessions`
   - If `rg` is unavailable, use the harness search tool or standard-library Python limited to top-level `Ops/sessions/????-??-??-*.md`.
   - Pass the query as a literal string. Nested evidence bundles can hold copies of logs and fixtures; search them separately only when named.
   - If `date_range` is provided, scope to matching filename prefixes (e.g. `2026-06-*.md`).
   - Prefer explicitly named records and relevant task matches, then recency; a newer unrelated log does not supersede the owning task record.
3. Read targeted headings and excerpts from up to five relevant files by default. Return one to three short, non-overlapping excerpts per file rather than every match. Check the latest completion or status section before reporting an earlier proposal or pending item. Label superseded statements as historical; do not infer approval.
4. Present filename, date, section/line anchor and relevant outcome, grouped by file. Disclose search scope and the number of matching files omitted from the first answer.
5. Expand only for an unresolved question or an explicit broader-history request.

## Outputs

| Output | Location | Review needed? | Notes |
| --- | --- | ---: | --- |
| Search results | Conversation only | No | Grouped by session; cited excerpts only |

## Validation

- Query was non-empty.
- Filename discovery covered `Ops/sessions/` or the disclosed scoped range.
- Default results are bounded; omitted matches and search scope are disclosed.
- Results show filename, date, section/line anchor and outcome, not raw grep dumps.
- Later completion entries were checked before reporting pending work.
- No session files were modified.

## Gotchas

- Session logs use varied heading styles — search the full file body, not just headings.
- Empty `Ops/sessions/` directory: report "no session logs found yet" and stop.
- Very broad single-word queries may return too many matches — suggest narrowing.

## Eval Seeds

- **Should trigger:** "Search sessions for our backup policy decision"; "Did we talk about worker delegation in a past session?"; "Find sessions from last month where we planned the migration".
- **Should not trigger:** "What are we working on today?" (`session-start`); "Search the Wiki for networking" (Wiki search, not session logs).
