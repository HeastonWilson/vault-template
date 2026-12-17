"""Portable standard-library vault seed validator, installer, named deployer, manifest builder and bundler."""
import argparse
import base64
from datetime import date
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = "Ops/template-manifest.json"
REQUIRED_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "START-HERE.md",
    "README.md",
    "PROMPT-ONLY-SETUP.md",
    "SCAFFOLD-SKELETON-PROMPT.md",
    "deploy.py",
    ".gitignore",
    "Ops/CONTEXT.md",
    "Ops/STATE.md",
    "Ops/todo.md",
    "Ops/HOST.md",
    "Ops/workspace-registry.json",
    "Ops/scripts/check-context-docs.py",
    "Ops/scripts/scaffold.py",
    "Ops/scripts/sync-harness-skills.py",
    "Ops/tools/vault-template/manage.py",
    "Ops/tools/vault-template/test_manage.py",
}
REQUIRED_SKILLS = {
    "session-start",
    "session-end",
    "session-search",
    "project-engineering",
    "vault-context-maintenance",
    "research",
    "grill-me",
    "design-grill",
    "design-drift",
    "skill-creator",
    "mcp-dependency-review",
    "mcp-codemode",
    "eval-harness",
    "vault-setup",
}
PRIVATE_OR_RUNTIME_ROOTS = {"Human", "Tools", "_Wiki_images"}
IGNORED_TREE_NAMES = {"__pycache__", ".git", ".DS_Store", "Thumbs.db", "desktop.ini"}
LEAK_PATTERNS = (
    r"-----BEGIN (?:OPENSSH|RSA|EC|DSA) PRIVATE KEY-----",
    r"\bhf_[A-Za-z0-9]{20,}\b",
    r"\b(?:ghp|github_pat)_[A-Za-z0-9_]{20,}\b",
    r"[A-Za-z]:[/\\]Users[/\\][A-Za-z0-9_.-]+",
    r"/Users/[A-Za-z0-9_.-]+/",
    r"/home/[A-Za-z0-9_.-]+/",
    r"\b192\.168\.\d{1,3}\.\d{1,3}\b",
    r"\b[a-z0-9-]+\.ts\.net\b",
)


def normalize_vault_slug(raw_name):
    slug = re.sub(r"[^a-z0-9]+", "-", raw_name.strip().lower()).strip("-")
    if not slug or not re.match(r"^[a-z0-9][a-z0-9-]*$", slug):
        raise ValueError(f"Invalid vault name {raw_name!r}: must contain letters or digits.")
    return slug


def is_link(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        return True
    try:
        return bool(
            getattr(path.lstat(), "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        )
    except FileNotFoundError:
        return False


def guarded_path(root, relative):
    part = PurePosixPath(relative)
    if (
        not relative
        or part.is_absolute()
        or ".." in part.parts
        or "\\" in relative
        or re.match(r"^[A-Za-z]:", relative)
    ):
        raise ValueError("Unsafe managed path")
    current = Path(root)
    for component in part.parts:
        current = current / component
        if is_link(current):
            raise ValueError("Refusing a managed symlink or junction")
    if not current.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("Managed path escapes root")
    return current


def _check_stray_entries(root, managed_dirs, managed_files):
    allowed_dirs = set(managed_dirs)
    allowed_files = set(managed_files) | {MANIFEST}
    for current_dir, dirnames, filenames in os.walk(root):
        rel_dir = Path(current_dir).relative_to(root).as_posix()
        if rel_dir == ".":
            rel_dir = ""
        if rel_dir.split("/")[0] in PRIVATE_OR_RUNTIME_ROOTS | {".agents", ".claude", ".git"}:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in sorted(dirnames) if d not in IGNORED_TREE_NAMES]
        for d in dirnames:
            rel = f"{rel_dir}/{d}" if rel_dir else d
            if rel.split("/")[0] in PRIVATE_OR_RUNTIME_ROOTS | {".agents", ".claude"}:
                continue
            if rel not in allowed_dirs:
                raise ValueError(f"Unlisted stray directory in seed: {rel}")
        for f in sorted(filenames):
            if f in IGNORED_TREE_NAMES or f.endswith(".pyc"):
                continue
            rel = f"{rel_dir}/{f}" if rel_dir else f
            if rel not in allowed_files:
                raise ValueError(f"Unlisted stray file in seed: {rel}")


def validate(root, links=True, strict_tree=True):
    root = Path(root).resolve()
    manifest_path = guarded_path(root, MANIFEST)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported manifest")
    listed = {}
    for entry in data["files"]:
        relative = entry["path"]
        if relative in listed or relative == MANIFEST:
            raise ValueError("Duplicate/self manifest entry")
        if PurePosixPath(relative).parts[0] in PRIVATE_OR_RUNTIME_ROOTS:
            raise ValueError("Private/runtime material must not be in the seed manifest")
        path = guarded_path(root, relative)
        if not path.is_file():
            raise ValueError("Missing managed file: " + relative)
        raw = path.read_bytes()
        if len(raw) != entry["bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError("Managed file changed: " + relative)
        text = raw.decode("utf-8")
        for pattern in LEAK_PATTERNS:
            if re.search(pattern, text):
                raise ValueError("Possible device/private data in " + relative)
        listed[relative] = entry

    required = set(REQUIRED_FILES)
    required.update(f"Ops/skills/{name}/SKILL.md" for name in REQUIRED_SKILLS)
    missing_req = sorted(required - listed.keys())
    if missing_req:
        raise ValueError("Required architecture file missing: " + ", ".join(missing_req))

    registry = json.loads((root / "Ops/workspace-registry.json").read_text(encoding="utf-8"))
    if registry.get("workspaces") or {s["name"] for s in registry.get("skills", [])} != REQUIRED_SKILLS:
        raise ValueError("Seed registry must contain the required portable skills and no live workspaces")

    skill_paths = []
    for item in registry["skills"]:
        skill_path = guarded_path(root, item["path"])
        skill_paths.append(str(skill_path))
        skill = skill_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if not skill.startswith("---\n") or "\n---\n" not in skill[4:]:
            raise ValueError("Missing skill frontmatter: " + item["path"])
        header = skill.split("---\n", 2)[1]
        if not re.search(r"^name: " + re.escape(item["name"]) + r"$", header, re.M) or not re.search(
            r"^description: .+", header, re.M
        ):
            raise ValueError("Invalid skill metadata: " + item["path"])

    for directory in data["directories"]:
        if not guarded_path(root, directory).is_dir():
            raise ValueError("Missing seed directory: " + directory)

    if strict_tree:
        _check_stray_entries(root, data["directories"], listed.keys())

    checked_links = 0
    checked_skills = 0
    if links:
        checker = root / "Ops/skills/vault-context-maintenance/scripts/check_links.py"
        sources = [str(root / relative) for relative in sorted(listed) if relative.endswith(".md")]
        result = subprocess.run(
            [sys.executable, "-B", str(checker), "--root", str(root), *sources],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise ValueError("Unresolved seed links: " + (result.stdout or result.stderr).strip())
        report = json.loads(result.stdout)
        non_external_unverified = [
            item for item in report.get("unverified", []) if item.get("reason") != "external-target"
        ]
        if report.get("failures") or non_external_unverified:
            raise ValueError("Unresolved seed links: " + json.dumps(report))
        checked_links = report["checked_links"]

        skill_checker = root / "Ops/skills/vault-context-maintenance/scripts/check_skills.py"
        if skill_checker.is_file():
            sres = subprocess.run(
                [sys.executable, "-B", str(skill_checker), "--root", str(root), *skill_paths],
                capture_output=True,
                text=True,
            )
            if sres.returncode:
                raise ValueError("Skill check failed: " + (sres.stdout or sres.stderr).strip())
            sreport = json.loads(sres.stdout)
            non_external_findings = [
                f
                for f in sreport.get("findings", [])
                if not (f.get("status") == "unverified" and f.get("code") == "external-target")
            ]
            if not sreport.get("checks_ok") or non_external_findings:
                raise ValueError("Skill check findings: " + json.dumps(sreport))
            checked_skills = len(skill_paths)

    return {
        "managed_files": len(listed),
        "skills": len(REQUIRED_SKILLS),
        "checked_links": checked_links,
        "checked_skills": checked_skills,
        "manifest": data,
    }


def refresh_manifest(root):
    root = Path(root).resolve()
    directories = []
    files = []
    for current_dir, dirnames, filenames in os.walk(root):
        rel_dir = Path(current_dir).relative_to(root).as_posix()
        if rel_dir == ".":
            rel_dir = ""
        dirnames[:] = [
            d
            for d in sorted(dirnames)
            if d not in IGNORED_TREE_NAMES and not (rel_dir == "" and d in {".agents", ".claude"})
        ]
        if rel_dir:
            directories.append(rel_dir)
        top = rel_dir.split("/")[0] if rel_dir else ""
        if top in PRIVATE_OR_RUNTIME_ROOTS:
            dirnames[:] = []
            continue
        for f in sorted(filenames):
            if f in IGNORED_TREE_NAMES or f.endswith(".pyc"):
                continue
            rel = f"{rel_dir}/{f}" if rel_dir else f
            if rel == MANIFEST:
                continue
            full = guarded_path(root, rel)
            raw = full.read_bytes()
            files.append(
                {
                    "path": rel,
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
    directories.sort()
    files.sort(key=lambda item: item["path"])
    manifest_data = {
        "schema_version": 1,
        "purpose": "architecture-only name-agnostic clean seed; no inherited approvals",
        "updated": date.today().isoformat(),
        "directories": directories,
        "files": files,
    }
    (root / MANIFEST).write_text(json.dumps(manifest_data, indent=2) + "\n", encoding="utf-8", newline="\n")
    result = validate(root)
    result.pop("manifest")
    return result


def _ensure_safe_target(path, source):
    candidate = Path(path).absolute()
    for p in [candidate, *candidate.parents]:
        if is_link(p):
            raise ValueError(f"Target contains a link/junction: {path}")
    resolved = candidate.resolve()
    if resolved == source or resolved.is_relative_to(source) or source.is_relative_to(resolved):
        raise ValueError(f"Source and target overlap: {resolved}")
    return resolved


def install(source, destination, sync_skills=False, init_git=False):
    source = Path(source).resolve()
    destination = _ensure_safe_target(destination, source)
    result = validate(source)
    data = result["manifest"]
    if destination.exists() and any(destination.iterdir()):
        if not (destination / MANIFEST).is_file():
            raise ValueError("Destination is not empty; bounded manual merge required")
        if (destination / MANIFEST).read_bytes() != (source / MANIFEST).read_bytes():
            raise ValueError("Destination uses another manifest")
        validate(destination, strict_tree=False)
        extras = _post_install_actions(destination, sync_skills=sync_skills, init_git=init_git)
        return {"result": "already_installed", "changed": False, **extras}
    if not destination.parent.is_dir():
        raise ValueError("Destination parent does not exist")
    temporary = Path(tempfile.mkdtemp(prefix="." + destination.name + "-install-", dir=destination.parent))
    try:
        for directory in data["directories"]:
            guarded_path(temporary, directory).mkdir(parents=True, exist_ok=True)
        for entry in data["files"]:
            target = guarded_path(temporary, entry["path"])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(guarded_path(source, entry["path"]), target)
        shutil.copyfile(source / MANIFEST, temporary / MANIFEST)
        validate(temporary)
        if destination.exists():
            destination.rmdir()
        temporary.rename(destination)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
    extras = _post_install_actions(destination, sync_skills=sync_skills, init_git=init_git)
    return {
        "result": "installed",
        "changed": True,
        "managed_files": result["managed_files"],
        "skills": len(REQUIRED_SKILLS),
        **extras,
    }


def deploy_named(source, parent, name, create_siblings=True, sync_skills=True, init_git=False):
    source = Path(source).resolve()
    parent_path = _ensure_safe_target(parent, source)
    if not parent_path.is_dir():
        raise ValueError(f"Parent directory does not exist: {parent_path}")
    slug = normalize_vault_slug(name)
    vault_dir = _ensure_safe_target(parent_path / slug, source)
    dev_dir = _ensure_safe_target(parent_path / f"{slug}-dev", source)
    tools_dir = _ensure_safe_target(parent_path / f"{slug}-tools", source)

    install_report = install(source, vault_dir, sync_skills=sync_skills, init_git=init_git)

    created_siblings = []
    if create_siblings:
        for folder, title, desc in (
            (dev_dir, f"{slug}-dev", f"Standalone / graduated code repositories for vault `{slug}`."),
            (tools_dir, f"{slug}-tools", f"External third-party tools, SDKs and runtimes for vault `{slug}` (flat, one folder per tool)."),
        ):
            folder.mkdir(parents=True, exist_ok=True)
            readme = folder / "README.md"
            if not readme.exists():
                readme.write_text(f"# {title}\n\n{desc}\n", encoding="utf-8", newline="\n")
            created_siblings.append(str(folder))

    # Populate local Ops/HOST.md and gitignored Ops/host.local.json without adding approvals
    os_label = f"{platform.system()} {platform.release()} ({platform.machine()})"
    host_name = socket.gethostname()
    py_ver = platform.python_version()
    host_md = vault_dir / "Ops/HOST.md"
    host_md.write_text(
        f"# Host playbook — {slug} ({host_name})\n\n"
        f"Configured on {date.today().isoformat()} by automated vault setup. No administrative,\n"
        "deployment or external-publishing approvals are granted by setup.\n\n"
        "## Device & sibling roots\n\n"
        f"- **Vault name / slug:** `{name.strip()}` (`{slug}`)\n"
        f"- **Host / OS:** `{host_name}` — {os_label}\n"
        f"- **Python:** `{py_ver}`\n"
        f"- **Vault root:** `{vault_dir.as_posix()}`\n"
        f"- **External dev repos:** `{dev_dir.as_posix()}`\n"
        f"- **External tools / runtimes:** `{tools_dir.as_posix()}`\n\n"
        "## Operational boundaries\n\n"
        "- Keep ordinary work unelevated; record host-specific elevation or backup procedures here when needed.\n"
        "- Never store credential values here; point to the host's secure store.\n"
        "- Scope workspace MCP servers locally; never register MCP services at the vault root.\n",
        encoding="utf-8",
        newline="\n",
    )

    host_local = {
        "schema_version": 1,
        "vault_name": name.strip(),
        "slug": slug,
        "host": host_name,
        "os": os_label,
        "vault_root": vault_dir.as_posix(),
        "dev_root": dev_dir.as_posix(),
        "tools_root": tools_dir.as_posix(),
        "created": date.today().isoformat(),
    }
    (vault_dir / "Ops/host.local.json").write_text(
        json.dumps(host_local, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    return {
        **install_report,
        "vault_name": name.strip(),
        "slug": slug,
        "vault_root": str(vault_dir),
        "dev_root": str(dev_dir),
        "tools_root": str(tools_dir),
        "siblings_created": created_siblings,
        "host_configured": True,
    }


def _post_install_actions(destination, sync_skills=False, init_git=False):
    extras = {}
    if sync_skills:
        syncer = destination / "Ops/scripts/sync-harness-skills.py"
        res = subprocess.run(
            [sys.executable, "-B", str(syncer), "--root", str(destination)],
            capture_output=True,
            text=True,
        )
        if res.returncode:
            raise ValueError("Skill adapter sync failed: " + (res.stderr or res.stdout).strip())
        extras["skills_synced"] = True
    if init_git:
        if not (destination / ".git").exists():
            gres = subprocess.run(["git", "init", str(destination)], capture_output=True, text=True)
            if gres.returncode:
                raise ValueError("git init failed: " + (gres.stderr or gres.stdout).strip())
            extras["git_initialized"] = True
        else:
            extras["git_initialized"] = False
    return extras


BUNDLE_TEMPLATE = '''#!/usr/bin/env python3
"""Self-contained portable vault installer (stdlib only, cross-OS).

Examples:
  python {filename}                                              # Interactive wizard
  python {filename} --name my-vault --parent /path/to/parent     # Creates my-vault, my-vault-dev, my-vault-tools
  python {filename} /path/to/new-vault --sync-skills             # Direct folder install
"""
import argparse
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True
PAYLOAD_B64 = {payload!r}


def main():
    parser = argparse.ArgumentParser(description="Deploy the portable vault architecture.")
    parser.add_argument("destination", nargs="?", type=Path, help="Direct destination folder (optional if using --name/--parent)")
    parser.add_argument("--name", help="Vault name (creates <slug>, <slug>-dev, <slug>-tools under --parent)")
    parser.add_argument("--parent", type=Path, help="Parent directory for <slug>, <slug>-dev, <slug>-tools")
    parser.add_argument("--no-siblings", action="store_true", help="Skip creating <slug>-dev and <slug>-tools")
    parser.add_argument("--sync-skills", action="store_true", help="Generate .agents/skills and .claude/skills adapters")
    parser.add_argument("--no-sync-skills", action="store_true", help="Skip skill adapter sync during named deploy")
    parser.add_argument("--init-git", action="store_true", help="Initialize an empty Git repo in the installed vault")
    args = parser.parse_args()

    payload = json.loads(zlib.decompress(base64.b64decode(PAYLOAD_B64)).decode("utf-8"))
    with tempfile.TemporaryDirectory(prefix="vault-seed-bundle-") as tmp:
        seed = Path(tmp)
        for directory in payload["directories"]:
            (seed / directory).mkdir(parents=True, exist_ok=True)
        for rel, b64content in payload["files"].items():
            target = seed / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(base64.b64decode(b64content))
        cmd = [sys.executable, "-B", str(seed / "deploy.py")]
        if args.name:
            cmd.extend(["--name", args.name])
        if args.parent:
            cmd.extend(["--parent", str(args.parent)])
        if args.destination:
            cmd.append(str(args.destination))
        if args.no_siblings:
            cmd.append("--no-siblings")
        if args.sync_skills:
            cmd.append("--sync-skills")
        if args.no_sync_skills:
            cmd.append("--no-sync-skills")
        if args.init_git:
            cmd.append("--init-git")
        result = subprocess.run(cmd)
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
'''


def bundle(source, output_path):
    source = Path(source).resolve()
    output_path = Path(output_path).resolve()
    if output_path.is_relative_to(source):
        raise ValueError("Bundle output path must be outside the template directory")
    result = validate(source)
    data = result["manifest"]
    files_map = {}
    for entry in data["files"]:
        rel = entry["path"]
        raw = guarded_path(source, rel).read_bytes()
        files_map[rel] = base64.b64encode(raw).decode("ascii")
    files_map[MANIFEST] = base64.b64encode((source / MANIFEST).read_bytes()).decode("ascii")
    payload_bytes = json.dumps(
        {"directories": data["directories"], "files": files_map}, separators=(",", ":")
    ).encode("utf-8")
    compressed = base64.b64encode(zlib.compress(payload_bytes, level=9)).decode("ascii")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    script = BUNDLE_TEMPLATE.format(filename=output_path.name, payload=compressed)
    output_path.write_text(script, encoding="utf-8", newline="\n")
    return {
        "result": "bundled",
        "output": str(output_path),
        "bytes": output_path.stat().st_size,
        "managed_files": result["managed_files"],
        "skills": result["skills"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["validate", "install", "deploy", "refresh-manifest", "bundle"])
    parser.add_argument("target", nargs="?", type=Path)
    parser.add_argument("--name", help="Vault name for `deploy` (creates <slug>, <slug>-dev, <slug>-tools)")
    parser.add_argument("--parent", type=Path, help="Parent directory for `deploy`")
    parser.add_argument("--no-siblings", action="store_true", help="Skip creating <slug>-dev and <slug>-tools")
    parser.add_argument("--sync-skills", action="store_true", help="Generate multi-harness skill adapters")
    parser.add_argument("--no-sync-skills", action="store_true", help="Skip multi-harness skill adapters on `deploy`")
    parser.add_argument("--init-git", action="store_true", help="Run git init in the installed vault")
    options = parser.parse_args(argv)

    if options.action == "install":
        if options.target is None:
            parser.error("install requires the owner-selected destination")
        result = install(ROOT, options.target, sync_skills=options.sync_skills, init_git=options.init_git)
    elif options.action == "deploy":
        if not options.name or options.parent is None:
            parser.error("deploy requires --name and --parent")
        sync_flag = not options.no_sync_skills
        result = deploy_named(
            ROOT,
            options.parent,
            options.name,
            create_siblings=not options.no_siblings,
            sync_skills=sync_flag,
            init_git=options.init_git,
        )
    elif options.action == "bundle":
        if options.target is None:
            parser.error("bundle requires an output .py path outside the template directory")
        result = bundle(ROOT, options.target)
    elif options.action == "refresh-manifest":
        result = refresh_manifest(ROOT)
    else:
        result = validate(ROOT)
        result.pop("manifest")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        print("FAILED: " + str(error), file=sys.stderr)
        sys.exit(1)
