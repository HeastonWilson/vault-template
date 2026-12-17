---
name: mcp-codemode
description: "Convert a large or chatty stdio MCP server into Code Mode (two compact tools: search_tools and execute_code over a sandboxed JS VM) before registering it into a workspace. Covers dependency gating, automated config wrapping for .mcp.json and .codex/config.toml, and stdio smoke verification."
---

# MCP Code Mode Conversion

Wrap a large or chatty stdio MCP server behind two compact tools (`<name>_search_tools` and
`<name>_execute_code`) so agents discover TypeScript signatures progressively and batch/filter
calls locally in a restricted `node:vm` sandbox instead of flooding context with dozens of schemas
and raw JSON responses.

## When to Convert vs. Skip

| MCP profile | Pattern | Why |
| --- | --- | --- |
| **Large / chatty stdio MCPs** (~15–20+ tools, big JSON payloads, N+1 loops) | **Convert to Code Mode** | Cuts schema and payload tokens by ~90–99% while keeping persistent backends warm across turns. |
| **Small or interactive UI MCPs** (<15 tools, simple single-shot calls) | **Keep direct MCP** | Already lightweight; direct per-tool calls map cleanly to host approval prompts. |
| **Non-standard / experimental handshakes or HTTP-only servers** | **Keep direct MCP** | `scripts/proxy.mjs` speaks standard MCP stdio (`initialize` → `tools/list` → `tools/call`, plus resources/prompts passthrough). |
| **Stateless local utilities** | **Skill + CLI script** | No MCP daemon needed at all. |

## Prerequisites & Boundaries

- **Runtime:** Node.js 22+ (uses built-in `node:child_process`, `node:readline`, `node:vm` — zero npm packages).
- **Workspace-scoped only:** Never register MCP servers in the vault root. Always target an owning
  workspace (`Ops/workspaces/<Workspace>/.mcp.json` and/or `.codex/config.toml`).
- **Static review first:** Before adopting or wrapping a new MCP server, run
  [mcp-dependency-review](../mcp-dependency-review/SKILL.md) on its launcher/package selectors.
  Do not wrap unreviewed mutable (`@latest`) packages without explicit owner confirmation.
- **No secret leakage:** Credentials stay in the upstream server's `env` block or secure launcher,
  never inside generated scripts, reports or `execute_code` snippets.
- **Sandbox limit:** `node:vm` with `codeGeneration: { strings: false, wasm: false }` and no
  `process`/`require`/`fs`/`fetch` globals is a **soft guard** against accidental host access,
  not an OS security container for untrusted code.

## Workflow

### 1. Decide and choose a short `<prefix>`
Confirm the server is a stdio MCP that benefits from Code Mode. Pick a short, valid JS identifier
for `<prefix>` (letters, digits, underscores; starting with a letter/underscore — e.g. `github`,
`linear`, `db`). This exposes `<prefix>_search_tools` and `<prefix>_execute_code` with sandbox
binding `await <prefix>.<upstream_tool>(args)` (aliased as `await api.<upstream_tool>(args)`).

### 2. Review dependencies
Run [mcp-dependency-review](../mcp-dependency-review/SKILL.md) on the upstream launcher/package
command before wrapping. Resolve mutable tags or missing version pins with the owner first.

### 3. Generate the wrapped workspace configuration
Use [scripts/wrap_mcp.py](scripts/wrap_mcp.py) (stdlib Python; `--dry-run` is the default read-only
preview, pass `--apply` only when writing the authorized workspace config):

- **Convert an existing direct entry from a workspace `.mcp.json`:**
  ```text
  python -B Ops/skills/mcp-codemode/scripts/wrap_mcp.py --workspace Ops/workspaces/<Workspace> --from-mcp-json Ops/workspaces/<Workspace>/.mcp.json --server <server-key> --name <prefix> --format both
  ```
- **Wrap a new upstream stdio command directly:**
  ```text
  python -B Ops/skills/mcp-codemode/scripts/wrap_mcp.py --workspace Ops/workspaces/<Workspace> --name <prefix> --format both [--result-hint "<shape>"] -- <upstream-cmd> [upstream-args...]
  ```
Pass `--apply` after reviewing the preview to update the workspace's `.mcp.json` and/or
`.codex/config.toml`. The helper refuses vault-root writes and redacts `env` values in stdout.

### 4. Smoke-test the wrapped proxy before finalizing registration
Run [scripts/smoke_proxy.py](scripts/smoke_proxy.py) to verify the wrapped server over stdio:

```text
python -B Ops/skills/mcp-codemode/scripts/smoke_proxy.py --name <prefix> [--result-hint "<shape>"] -- <upstream-cmd> [upstream-args...]
```

Confirm the JSON report shows:
- `ok: true`
- `tools: ["<prefix>_search_tools", "<prefix>_execute_code"]` (exactly 2 tools)
- `upstream_total_tools > 0` and sensible `domains` grouping

### 5. Document in the owning workspace & reconnect
Add a concise route note in the owning workspace's `CONTEXT.md` (server key, prefix, purpose and
how to verify) without duplicating raw tool inventories or secret values. Tell the owner to restart
or reconnect their harness in that workspace so the 2 compact Code Mode tools load.

## Agent Steering Rhythm (After Registration)

1. Call `<prefix>_search_tools({})` once to see domains and counts, then narrow with
   `{ domain, query }` to retrieve compact TypeScript signatures.
2. Call `<prefix>_execute_code({ code })` to chain calls, loop, filter and aggregate locally,
   returning only the small distilled result.

## Outputs & Validation

Return the workspace config path(s) previewed or updated, the `<prefix>` tool names, the
[smoke_proxy.py](scripts/smoke_proxy.py) pass/fail result (including upstream tool count and
domains), any redacted `env` key names preserved, and any `UNVERIFIED` gaps (such as Node.js
unavailable or live harness restart not yet performed).
