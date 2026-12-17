"""Generate or update workspace .mcp.json and .codex/config.toml Code Mode wrappers (stdlib only).

Read-only preview by default; pass --apply to write into the target workspace.
Refuses to register MCP servers in the vault root and never prints env secret values.
"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
DEFAULT_PROXY = HERE / "proxy.mjs"
VAULT = Path(__file__).resolve().parents[4]
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
KEY_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def _toml_quote(value):
    return json.dumps(str(value))


def _render_toml_block(server_key, node_cmd, args_list, env_dict, startup_timeout=30.0):
    lines = [
        f"[mcp_servers.{server_key}]",
        f"command = {_toml_quote(node_cmd)}",
        "args = [",
    ]
    for item in args_list:
        lines.append(f"  {_toml_quote(item)},")
    lines.append("]")
    lines.append(f"startup_timeout_sec = {startup_timeout}")
    if env_dict:
        lines.append("")
        lines.append(f"[mcp_servers.{server_key}.env]")
        for k, v in sorted(env_dict.items()):
            lines.append(f"{k} = {_toml_quote(v)}")
    return "\n".join(lines) + "\n"


def _upsert_toml_section(existing_text, server_key, new_block):
    header = f"[mcp_servers.{server_key}]"
    env_header = f"[mcp_servers.{server_key}.env]"
    lines = existing_text.splitlines()
    kept = []
    skipping = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if stripped in (header, env_header):
                skipping = True
                continue
            skipping = False
        if not skipping:
            kept.append(line)
    base = "\n".join(kept).rstrip()
    if base:
        return base + "\n\n" + new_block
    return new_block


def _assert_not_vault_root(workspace, vault_root):
    ws = Path(workspace).resolve()
    vr = Path(vault_root).resolve()
    if ws == vr:
        raise ValueError("Refusing to register an MCP server in the vault root; choose a workspace folder.")
    if not ws.is_dir():
        raise ValueError(f"Workspace directory does not exist: {ws}")
    return ws


def build_wrapped_entry(prefix, proxy_path, node_cmd, upstream_cmd, upstream_args, env_dict, result_hint="", timeout_ms=None, max_output_chars=None):
    if not IDENT_RE.match(prefix):
        raise ValueError(f"Invalid --name {prefix!r}: must be a valid JS identifier (letters, digits, underscore).")
    if not upstream_cmd:
        raise ValueError("Missing upstream MCP command.")
    args = [Path(proxy_path).resolve().as_posix(), "--name", prefix]
    if result_hint:
        args.extend(["--result-hint", result_hint])
    if timeout_ms is not None:
        args.extend(["--timeout-ms", str(timeout_ms)])
    if max_output_chars is not None:
        args.extend(["--max-output-chars", str(max_output_chars)])
    args.extend(["--", upstream_cmd, *upstream_args])
    entry = {
        "type": "stdio",
        "command": node_cmd,
        "args": args,
    }
    if env_dict:
        entry["env"] = dict(env_dict)
    return entry


def main(argv=None):
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    upstream_tail = []
    if "--" in raw_argv:
        idx = raw_argv.index("--")
        upstream_tail = raw_argv[idx + 1 :]
        raw_argv = raw_argv[:idx]

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workspace", required=True, type=Path, help="Owning workspace folder (never vault root)")
    parser.add_argument("--vault-root", type=Path, default=VAULT, help="Vault root guard")
    parser.add_argument("--name", required=True, help="Code Mode JS prefix (e.g. github, linear)")
    parser.add_argument("--server-key", default="", help="MCP server key in config (defaults to --name)")
    parser.add_argument("--from-mcp-json", type=Path, help="Existing .mcp.json to convert an entry from")
    parser.add_argument("--server", default="", help="Server key to read from --from-mcp-json")
    parser.add_argument("--node", default="node", help="Node.js 22+ executable path or command (default: node)")
    parser.add_argument("--proxy", type=Path, default=DEFAULT_PROXY, help="Path to proxy.mjs")
    parser.add_argument("--result-hint", default="", help="Optional one-sentence return shape hint")
    parser.add_argument("--timeout-ms", type=int, default=None, help="Optional default script timeout ms")
    parser.add_argument("--max-output-chars", type=int, default=None, help="Optional max output JSON chars")
    parser.add_argument("--format", choices=["json", "toml", "both"], default="both")
    parser.add_argument("--apply", action="store_true", help="Write changes to workspace config (default is dry-run)")
    args = parser.parse_args(raw_argv)

    try:
        ws = _assert_not_vault_root(args.workspace, args.vault_root)
        server_key = args.server_key or args.server or args.name
        if not KEY_RE.match(server_key):
            raise ValueError(f"Invalid server key: {server_key!r}")

        env_dict = {}
        if args.from_mcp_json:
            src_data = json.loads(args.from_mcp_json.read_text(encoding="utf-8-sig"))
            servers = src_data.get("mcpServers", {})
            src_key = args.server or server_key
            if src_key not in servers:
                raise ValueError(f"Server {src_key!r} not found in {args.from_mcp_json}")
            existing = servers[src_key]
            if existing.get("type", "stdio") != "stdio" or "command" not in existing:
                raise ValueError(f"Server {src_key!r} is not a stdio MCP server and cannot be wrapped by proxy.mjs")
            upstream_cmd = existing["command"]
            upstream_args = list(existing.get("args", []))
            if any(str(a).endswith("proxy.mjs") for a in upstream_args):
                raise ValueError(f"Server {src_key!r} appears to already be wrapped with proxy.mjs")
            env_dict = dict(existing.get("env", {}))
        else:
            if not upstream_tail:
                raise ValueError("Provide an upstream command after `--`, or use --from-mcp-json.")
            upstream_cmd = upstream_tail[0]
            upstream_args = upstream_tail[1:]

        wrapped = build_wrapped_entry(
            prefix=args.name,
            proxy_path=args.proxy,
            node_cmd=args.node,
            upstream_cmd=upstream_cmd,
            upstream_args=upstream_args,
            env_dict=env_dict,
            result_hint=args.result_hint,
            timeout_ms=args.timeout_ms,
            max_output_chars=args.max_output_chars,
        )

        written_files = []
        if args.apply:
            if args.format in ("json", "both"):
                mcp_path = ws / ".mcp.json"
                if mcp_path.is_file():
                    doc = json.loads(mcp_path.read_text(encoding="utf-8-sig"))
                else:
                    doc = {}
                doc.setdefault("mcpServers", {})[server_key] = wrapped
                mcp_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
                written_files.append(str(mcp_path))
            if args.format in ("toml", "both"):
                toml_path = ws / ".codex/config.toml"
                toml_path.parent.mkdir(parents=True, exist_ok=True)
                existing_toml = toml_path.read_text(encoding="utf-8-sig") if toml_path.is_file() else ""
                block = _render_toml_block(server_key, args.node, wrapped["args"], env_dict)
                updated_toml = _upsert_toml_section(existing_toml, server_key, block)
                toml_path.write_text(updated_toml, encoding="utf-8", newline="\n")
                written_files.append(str(toml_path))

        # Safe summary without leaking any env secret values
        safe_entry = {k: v for k, v in wrapped.items() if k != "env"}
        report = {
            "mode": "applied" if args.apply else "dry-run",
            "workspace": str(ws),
            "server_key": server_key,
            "tools": [f"{args.name}_search_tools", f"{args.name}_execute_code"],
            "config_preview": safe_entry,
            "preserved_env_keys": sorted(env_dict.keys()),
            "written_files": written_files,
        }
        print(json.dumps(report, indent=2))
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
