"""Stdio JSON-RPC smoke verifier for a Code Mode MCP proxy (stdlib only).

Usage:
  python -B smoke_proxy.py --name <prefix> [--node node] [--proxy path/to/proxy.mjs] [--timeout-sec 20] -- <upstream-cmd> [args...]

Verifies that the wrapped proxy completes `initialize`, exposes exactly 2 tools
(`<prefix>_search_tools` and `<prefix>_execute_code`), and responds to a domain discovery call.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
DEFAULT_PROXY = HERE / "proxy.mjs"


def _send(proc, payload):
    proc.stdin.write(json.dumps(payload) + "\n")
    proc.stdin.flush()


def _recv_id(proc, expected_id):
    while True:
        line = proc.stdout.readline()
        if not line:
            stderr = proc.stderr.read() if proc.stderr else ""
            raise RuntimeError(f"Proxy closed stdout early while waiting for id={expected_id}. Stderr: {stderr[-400:]}")
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg.get("id") == expected_id:
            if "error" in msg:
                raise RuntimeError(f"JSON-RPC error: {msg['error']}")
            return msg.get("result", {})


def smoke(name, upstream_cmd, upstream_args, node_cmd="node", proxy_path=DEFAULT_PROXY, result_hint="", timeout_sec=20):
    cmd = [node_cmd, str(Path(proxy_path).resolve()), "--name", name]
    if result_hint:
        cmd.extend(["--result-hint", result_hint])
    cmd.extend(["--", upstream_cmd, *upstream_args])

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        _send(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "codemode-smoke", "version": "1.0.0"},
                },
            },
        )
        init_res = _recv_id(proc, 1)
        _send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        _send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        list_res = _recv_id(proc, 2)
        tool_names = [t.get("name") for t in list_res.get("tools", [])]
        expected = [f"{name}_search_tools", f"{name}_execute_code"]
        if tool_names != expected:
            raise RuntimeError(f"Expected tools {expected}, got {tool_names}")

        _send(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": expected[0], "arguments": {}},
            },
        )
        call_res = _recv_id(proc, 3)
        if call_res.get("isError"):
            raise RuntimeError(f"search_tools returned error: {call_res}")
        text = "\n".join(c.get("text", "") for c in call_res.get("content", []) if c.get("type") == "text")
        discovery = json.loads(text)
        return {
            "ok": True,
            "server_info": init_res.get("serverInfo", {}),
            "tools": tool_names,
            "upstream_total_tools": discovery.get("total_tools", 0),
            "domains": discovery.get("domains", {}),
        }
    finally:
        try:
            if proc.stdin:
                proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=min(timeout_sec, 5))
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def main(argv=None):
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in raw_argv:
        print("FAILED: Usage: smoke_proxy.py --name <prefix> [--node node] -- <upstream-cmd> [args...]", file=sys.stderr)
        return 2
    idx = raw_argv.index("--")
    upstream_tail = raw_argv[idx + 1 :]
    raw_argv = raw_argv[:idx]
    if not upstream_tail:
        print("FAILED: Missing upstream command after `--`", file=sys.stderr)
        return 2

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name", required=True, help="Code Mode prefix")
    parser.add_argument("--node", default="node", help="Node.js 22+ command or path")
    parser.add_argument("--proxy", type=Path, default=DEFAULT_PROXY)
    parser.add_argument("--result-hint", default="")
    parser.add_argument("--timeout-sec", type=int, default=20)
    args = parser.parse_args(raw_argv)

    try:
        report = smoke(
            name=args.name,
            upstream_cmd=upstream_tail[0],
            upstream_args=upstream_tail[1:],
            node_cmd=args.node,
            proxy_path=args.proxy,
            result_hint=args.result_hint,
            timeout_sec=args.timeout_sec,
        )
        print(json.dumps(report, indent=2))
        return 0
    except Exception as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
