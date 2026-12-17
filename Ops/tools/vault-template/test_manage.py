"""Exercise filesystem, validator, named sibling deploy, scaffolding, skill-sync, bundle and MCP Code Mode in temp fixtures."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("vault_template_manage", HERE / "manage.py")
manage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manage)
SCRATCH = None


def _find_node22():
    candidates = []
    which_node = shutil.which("node")
    if which_node:
        candidates.append(which_node)
    # Also check common local tool installations without hardcoding a vault name
    for env_key in ("NODE_EXE", "NODE_PATH"):
        val = os.environ.get(env_key)
        if val and Path(val).is_file():
            candidates.append(val)
    for cand in candidates:
        try:
            res = subprocess.run([cand, "-v"], capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                major = int(res.stdout.strip().lstrip("v").split(".")[0])
                if major >= 22:
                    return cand
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
    return None


MOCK_UPSTREAM_MCP = r'''
import readline from "node:readline";
const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
const tools = [
  {
    name: "issues_list",
    description: "List repository issues with optional state filter.",
    inputSchema: { type: "object", properties: { state: { type: "string" } } }
  },
  {
    name: "issues_get",
    description: "Get one issue by number.",
    inputSchema: { type: "object", properties: { number: { type: "integer" } }, required: ["number"] }
  },
  {
    name: "repos_list",
    description: "List repositories.",
    inputSchema: { type: "object", properties: {} }
  },
  {
    name: "page_screenshot",
    description: "Capture a PNG screenshot of the page.",
    inputSchema: { type: "object", properties: {} }
  }
];
function send(obj) { process.stdout.write(JSON.stringify(obj) + "\n"); }
rl.on("line", (line) => {
  if (!line.trim()) return;
  const req = JSON.parse(line);
  if (req.id === undefined) return;
  if (req.method === "initialize") {
    send({ jsonrpc: "2.0", id: req.id, result: { protocolVersion: "2024-11-05", capabilities: { tools: {} }, serverInfo: { name: "mock-upstream", version: "1.0.0" } } });
  } else if (req.method === "tools/list") {
    send({ jsonrpc: "2.0", id: req.id, result: { tools } });
  } else if (req.method === "tools/call") {
    if (req.params?.name === "page_screenshot") {
      send({ jsonrpc: "2.0", id: req.id, result: { content: [{ type: "text", text: "Captured viewport" }, { type: "image", mimeType: "image/png", data: "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=" }] } });
    } else {
      send({ jsonrpc: "2.0", id: req.id, result: { content: [{ type: "text", text: JSON.stringify({ echoed: req.params }) }] } });
    }
  }
});
'''


class BootstrapChecks(unittest.TestCase):
    def setUp(self):
        self.area = tempfile.TemporaryDirectory(prefix="portable-vault-test-", dir=SCRATCH)
        self.base = Path(self.area.name)
        self.target = self.base / "installed"

    def tearDown(self):
        self.area.cleanup()

    def test_fresh_install_and_manifest_routes(self):
        result = manage.install(manage.ROOT, self.target)
        self.assertEqual(result["skills"], len(manage.REQUIRED_SKILLS))
        checked = manage.validate(self.target)
        self.assertGreater(checked["checked_links"], 0)
        self.assertEqual(checked["checked_skills"], len(manage.REQUIRED_SKILLS))
        self.assertTrue((self.target / "Human").is_dir())
        self.assertFalse(any((self.target / "Ops/workspaces").iterdir()))

    def test_named_sibling_deploy_and_scaffold(self):
        res = subprocess.run(
            [sys.executable, "-B", str(manage.ROOT / "deploy.py"), "--name", "My Atlas", "--parent", str(self.base)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report["slug"], "my-atlas")
        vault_dir = self.base / "my-atlas"
        dev_dir = self.base / "my-atlas-dev"
        tools_dir = self.base / "my-atlas-tools"
        self.assertTrue(vault_dir.is_dir())
        self.assertTrue((dev_dir / "README.md").is_file())
        self.assertTrue((tools_dir / "README.md").is_file())
        self.assertTrue((vault_dir / ".agents/skills/vault-setup/SKILL.md").is_file())
        self.assertTrue((vault_dir / ".claude/skills/mcp-codemode/SKILL.md").is_file())
        host_md = (vault_dir / "Ops/HOST.md").read_text(encoding="utf-8")
        self.assertIn("my-atlas-dev", host_md)
        self.assertIn("my-atlas-tools", host_md)

        # Scaffold workspace and project with --external-repo
        scaffolder = vault_dir / "Ops/scripts/scaffold.py"
        wres = subprocess.run(
            [sys.executable, "-B", str(scaffolder), "workspace", "Apps", "--purpose", "Software utilities.", "--root", str(vault_dir)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(wres.returncode, 0, wres.stdout + wres.stderr)
        pres = subprocess.run(
            [
                sys.executable,
                "-B",
                str(scaffolder),
                "project",
                "Apps",
                "demo-cli",
                "--purpose",
                "Build a demo CLI.",
                "--external-repo",
                "--root",
                str(vault_dir),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(pres.returncode, 0, pres.stdout + pres.stderr)
        self.assertTrue((dev_dir / "demo-cli" / "README.md").is_file())
        reg = json.loads((vault_dir / "Ops/workspace-registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["workspaces"][0]["name"], "Apps")
        self.assertEqual(reg["workspaces"][0]["projects"][0]["name"], "demo-cli")

    def test_install_with_sync_skills_and_skill_checker(self):
        result = manage.install(manage.ROOT, self.target, sync_skills=True)
        self.assertTrue(result.get("skills_synced"))
        syncer = self.target / "Ops/scripts/sync-harness-skills.py"
        check_res = subprocess.run(
            [sys.executable, "-B", str(syncer), "--check", "--root", str(self.target)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(check_res.returncode, 0, check_res.stdout + check_res.stderr)
        report = json.loads(check_res.stdout)
        self.assertTrue(report["in_sync"])
        self.assertEqual(report["skills"], len(manage.REQUIRED_SKILLS))

        skill_checker = self.target / "Ops/skills/vault-context-maintenance/scripts/check_skills.py"
        sres = subprocess.run(
            [
                sys.executable,
                "-B",
                str(skill_checker),
                "--root",
                str(self.target),
                "--adapter",
                str(self.target / ".agents/skills/design-grill/SKILL.md"),
                str(self.target / "Ops/skills/design-grill/SKILL.md"),
                "--adapter",
                str(self.target / ".claude/skills/mcp-codemode/SKILL.md"),
                str(self.target / "Ops/skills/mcp-codemode/SKILL.md"),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(sres.returncode, 0, sres.stdout + sres.stderr)
        sreport = json.loads(sres.stdout)
        self.assertTrue(sreport["fully_verified"])

    def test_single_file_bundle_named_deploy(self):
        bundle_file = self.base / "deploy-vault.py"
        binfo = manage.bundle(manage.ROOT, bundle_file)
        self.assertEqual(binfo["result"], "bundled")
        self.assertTrue(bundle_file.is_file())
        res = subprocess.run(
            [sys.executable, "-B", str(bundle_file), "--name", "Orion", "--parent", str(self.base)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        vault_dir = self.base / "orion"
        self.assertTrue((vault_dir / ".agents/skills/grill-me/SKILL.md").is_file())
        self.assertTrue((self.base / "orion-dev" / "README.md").is_file())
        self.assertTrue((self.base / "orion-tools" / "README.md").is_file())

    def test_mcp_codemode_wrap_and_live_smoke(self):
        manage.install(manage.ROOT, self.target)
        ws = self.target / "Ops/workspaces/Apps"
        ws.mkdir(parents=True)
        wrap_script = self.target / "Ops/skills/mcp-codemode/scripts/wrap_mcp.py"

        # 1. Must refuse vault root registration
        root_refusal = subprocess.run(
            [
                sys.executable,
                "-B",
                str(wrap_script),
                "--workspace",
                str(self.target),
                "--vault-root",
                str(self.target),
                "--name",
                "demo",
                "--",
                "node",
                "server.js",
            ],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(root_refusal.returncode, 0)

        # 2. Wrap an existing direct .mcp.json entry with a secret env var (must not leak secret to stdout)
        secret_value = "TEST_DUMMY_SECRET_SHOULD_NOT_ECHO"
        direct_cfg = ws / ".mcp.json"
        direct_cfg.write_text(
            json.dumps(
                {
                    "mcpServers": {
                        "tracker": {
                            "type": "stdio",
                            "command": "node",
                            "args": ["tracker-mcp.mjs"],
                            "env": {"API_TOKEN": secret_value},
                        }
                    }
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        wres = subprocess.run(
            [
                sys.executable,
                "-B",
                str(wrap_script),
                "--workspace",
                str(ws),
                "--vault-root",
                str(self.target),
                "--from-mcp-json",
                str(direct_cfg),
                "--server",
                "tracker",
                "--name",
                "tracker",
                "--format",
                "both",
                "--apply",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(wres.returncode, 0, wres.stdout + wres.stderr)
        self.assertNotIn(secret_value, wres.stdout)
        self.assertNotIn(secret_value, wres.stderr)
        report = json.loads(wres.stdout)
        self.assertEqual(report["tools"], ["tracker_search_tools", "tracker_execute_code"])
        self.assertEqual(report["preserved_env_keys"], ["API_TOKEN"])
        updated_json = json.loads(direct_cfg.read_text(encoding="utf-8"))
        self.assertEqual(updated_json["mcpServers"]["tracker"]["env"]["API_TOKEN"], secret_value)
        self.assertTrue((ws / ".codex/config.toml").is_file())
        self.assertIn("[mcp_servers.tracker]", (ws / ".codex/config.toml").read_text(encoding="utf-8"))

        # 3. Live stdio smoke test through proxy.mjs if Node.js 22+ is available
        node_exe = _find_node22()
        if not node_exe:
            self.skipTest("Node.js 22+ not found on PATH; live proxy smoke test skipped")
        mock_srv = self.base / "mock_upstream.mjs"
        mock_srv.write_text(MOCK_UPSTREAM_MCP, encoding="utf-8")
        smoke_script = self.target / "Ops/skills/mcp-codemode/scripts/smoke_proxy.py"
        sres = subprocess.run(
            [
                sys.executable,
                "-B",
                str(smoke_script),
                "--name",
                "mock",
                "--node",
                node_exe,
                "--",
                node_exe,
                str(mock_srv),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(sres.returncode, 0, sres.stdout + sres.stderr)
        sreport = json.loads(sres.stdout)
        self.assertTrue(sreport["ok"])
        self.assertEqual(sreport["tools"], ["mock_search_tools", "mock_execute_code"])
        self.assertEqual(sreport["upstream_total_tools"], 4)
        self.assertEqual(sreport["domains"], {"issues": 2, "page": 1, "repos": 1})

        # 4. Verify native MCP image block passthrough via mock_execute_code
        proxy_js = self.target / "Ops/skills/mcp-codemode/scripts/proxy.mjs"
        proc = subprocess.Popen(
            [node_exe, str(proxy_js), "--name", "mock", "--", node_exe, str(mock_srv)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        try:
            def _rpc(msg):
                proc.stdin.write(json.dumps(msg) + "\n")
                proc.stdin.flush()
            def _wait_id(req_id):
                while True:
                    line = proc.stdout.readline()
                    if not line:
                        raise AssertionError(f"Proxy exited before id={req_id}: {proc.stderr.read()}")
                    parsed = json.loads(line)
                    if parsed.get("id") == req_id:
                        return parsed["result"]
            _rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}})
            _wait_id(1)
            _rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})
            _rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "mock_execute_code", "arguments": {"code": "return await mock.page_screenshot({});"}}})
            exec_res = _wait_id(2)
            content = exec_res["content"]
            self.assertEqual(content[0]["type"], "text")
            self.assertNotIn("iVBORw0KGgo", content[0]["text"])
            self.assertEqual(content[1]["type"], "image")
            self.assertEqual(content[1]["mimeType"], "image/png")
            self.assertTrue(content[1]["data"].startswith("iVBORw0KGgo"))
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass
            proc.wait(timeout=5)

    def test_context_doc_checker_on_sample_project(self):
        manage.install(manage.ROOT, self.target)
        proj = self.target / "Ops/workspaces/Demo/projects/sample"
        proj.mkdir(parents=True)
        for fname in ("CONTEXT.md", "CURRENT.md", "BRIEF.md", "DESIGN.md", "LOG.md"):
            shutil.copyfile(self.target / "_templates/project" / fname, proj / fname)
        checker = self.target / "Ops/scripts/check-context-docs.py"
        good = subprocess.run(
            [sys.executable, "-B", str(checker), "--root", str(self.target), "--project", str(proj)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        (proj / "CURRENT.md").write_text(
            "Map: [CONTEXT](CONTEXT.md). Bad run id 12345678-1234-1234-1234-1234567890ab.\n",
            encoding="utf-8",
        )
        bad = subprocess.run(
            [sys.executable, "-B", str(checker), "--root", str(self.target), "--project", str(proj)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(bad.returncode, 1)
        self.assertIn("id-uuid", bad.stdout)

    def test_repeat_install_preserves_unlisted_owner_material(self):
        manage.install(manage.ROOT, self.target)
        own = self.target / "Human" / "owner-fixture.md"
        own.write_text("test-only owner material", encoding="utf-8")
        result = manage.install(manage.ROOT, self.target)
        self.assertFalse(result["changed"])
        self.assertEqual(own.read_text(encoding="utf-8"), "test-only owner material")

    def test_unrelated_destination_is_unchanged(self):
        self.target.mkdir()
        own = self.target / "existing.md"
        own.write_text("preserve", encoding="utf-8")
        with self.assertRaises(ValueError):
            manage.install(manage.ROOT, self.target)
        self.assertEqual(own.read_text(encoding="utf-8"), "preserve")
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_changed_managed_file_is_not_overwritten(self):
        manage.install(manage.ROOT, self.target)
        rules = self.target / "AGENTS.md"
        rules.write_text("owner changed rules", encoding="utf-8")
        with self.assertRaises(ValueError):
            manage.install(manage.ROOT, self.target)
        self.assertEqual(rules.read_text(encoding="utf-8"), "owner changed rules")

    def test_stray_file_in_seed_fails_strict_validation(self):
        manage.install(manage.ROOT, self.target)
        (self.target / "Ops/stray-unmanaged.txt").write_text("unexpected", encoding="utf-8")
        with self.assertRaises(ValueError):
            manage.validate(self.target, strict_tree=True)

    def test_source_human_material_is_never_exported(self):
        source = self.base / "source"
        source.mkdir()
        data = json.loads((manage.ROOT / manage.MANIFEST).read_text(encoding="utf-8"))
        for directory in data["directories"]:
            (source / directory).mkdir(parents=True, exist_ok=True)
        for entry in data["files"]:
            shutil.copyfile(manage.ROOT / entry["path"], source / entry["path"])
        shutil.copyfile(manage.ROOT / manage.MANIFEST, source / manage.MANIFEST)
        (source / "Human" / "private-fixture.md").write_text("test-only, not in manifest", encoding="utf-8")
        manage.install(source, self.target)
        self.assertFalse((self.target / "Human" / "private-fixture.md").exists())

    def test_traversal_and_overlap_are_rejected(self):
        with self.assertRaises(ValueError):
            manage.guarded_path(self.base, "../escape")
        with self.assertRaises(ValueError):
            manage.install(manage.ROOT, manage.ROOT / "nested")

    def test_link_destination_is_rejected_when_os_supports_it(self):
        actual = self.base / "actual"
        actual.mkdir()
        try:
            self.target.symlink_to(actual, target_is_directory=True)
        except OSError as error:
            self.skipTest("Symlink creation unavailable on this host: " + str(error))
        with self.assertRaises(ValueError):
            manage.install(manage.ROOT, self.target)
        self.assertFalse(any(actual.iterdir()))

    @unittest.skipUnless(os.name == "nt", "Windows junction case")
    def test_windows_junction_is_rejected(self):
        actual = self.base / "actual"
        actual.mkdir()
        assert self.target.resolve().parent == self.base.resolve()
        assert actual.resolve().parent == self.base.resolve()
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(self.target), str(actual)],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            self.skipTest("Junction creation unavailable on this host")
        with self.assertRaises(ValueError):
            manage.install(manage.ROOT, self.target)
        self.assertFalse(any(actual.iterdir()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scratch", type=Path)
    options, remaining = parser.parse_known_args()
    if options.scratch:
        options.scratch.mkdir(parents=True, exist_ok=True)
        SCRATCH = options.scratch.resolve()
    unittest.main(argv=[str(__file__), *remaining], verbosity=2)
