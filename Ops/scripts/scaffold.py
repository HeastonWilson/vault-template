"""Automated workspace and project scaffolder for deployed vaults (stdlib only).

Usage:
  python -B Ops/scripts/scaffold.py workspace <Name> [--purpose "..."] [--root VAULT]
  python -B Ops/scripts/scaffold.py project <Workspace> <slug> [--purpose "..."] [--external-repo] [--root VAULT]

Copies from `_templates/workspace/` or `_templates/project/` without overwriting existing
files, registers routes in `Ops/CONTEXT.md`, workspace `CONTEXT.md` and
`Ops/workspace-registry.json`, optionally creates `<slug>-dev/<project-slug>` using
`Ops/host.local.json`, and validates the generated documents.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

VAULT = Path(__file__).resolve().parents[2]
WS_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def _load_host_local(root):
    path = root / "Ops/host.local.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _load_registry(root):
    path = root / "Ops/workspace-registry.json"
    return path, json.loads(path.read_text(encoding="utf-8"))


def _save_registry(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def _register_workspace_in_router(root, name, purpose):
    router = root / "Ops/CONTEXT.md"
    text = router.read_text(encoding="utf-8")
    link = f"[{name}](workspaces/{name}/CONTEXT.md)"
    if link in text:
        return
    row = f"| {name} | {purpose} | {link} |"
    if "| Workspace | Purpose | Map |" in text:
        lines = text.splitlines()
        out = []
        inserted = False
        for i, line in enumerate(lines):
            out.append(line)
            if not inserted and line.startswith("| --- | --- | --- |"):
                # Insert after existing table rows
                j = i + 1
                while j < len(lines) and lines[j].startswith("| "):
                    j += 1
                if j == i + 1:
                    out.append(row)
                    inserted = True
            elif not inserted and i > 0 and lines[i - 1].startswith("| ") and not line.startswith("| "):
                out.insert(len(out) - 1, row)
                inserted = True
        if not inserted:
            out.append(row)
        router.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
        return

    marker = "## Workspaces"
    if marker in text:
        head, tail = text.split(marker, 1)
        table = (
            f"{marker}\n\n"
            "| Workspace | Purpose | Map |\n"
            "| --- | --- | --- |\n"
            f"{row}\n"
        )
        # Replace the initial empty-workspace placeholder block up to next ## section
        next_sec = tail.find("\n## ")
        if next_sec != -1:
            updated = head + table + tail[next_sec:]
        else:
            updated = head + table + "\n"
        router.write_text(updated, encoding="utf-8", newline="\n")


def create_workspace(root, name, purpose):
    root = Path(root).resolve()
    if not WS_NAME_RE.match(name):
        raise ValueError(f"Invalid workspace name {name!r}: use letters, digits, hyphens or underscores.")
    ws_dir = root / "Ops/workspaces" / name
    if ws_dir.exists():
        raise ValueError(f"Workspace already exists: {ws_dir}")
    tmpl_dir = root / "_templates/workspace"
    if not tmpl_dir.is_dir():
        raise ValueError(f"Missing workspace template directory: {tmpl_dir}")

    ws_dir.mkdir(parents=True, exist_ok=False)
    (ws_dir / "projects").mkdir()
    for item in sorted(tmpl_dir.iterdir()):
        if item.is_file():
            shutil.copyfile(item, ws_dir / item.name)

    purpose_text = purpose.strip() or f"Projects and tools for {name}."
    ctx = ws_dir / "CONTEXT.md"
    ctx.write_text(
        f"# {name} — Workspace map\n\n"
        f"{purpose_text}\n\n"
        "## Projects\n\n"
        "| Project | Current state | Project map |\n"
        "| --- | --- | --- |\n\n"
        "## Working rules\n\n"
        "Follow ancestor rules and [workspace constraints](AGENTS.md). Scope workspace MCP servers\n"
        "and tool configurations locally; never register MCP services at the vault root.\n",
        encoding="utf-8",
        newline="\n",
    )

    reg_path, reg = _load_registry(root)
    workspaces = reg.setdefault("workspaces", [])
    if not any(w.get("name") == name for w in workspaces):
        workspaces.append(
            {
                "name": name,
                "path": f"Ops/workspaces/{name}/CONTEXT.md",
                "projects": [],
            }
        )
        workspaces.sort(key=lambda w: w["name"].lower())
        _save_registry(reg_path, reg)

    _register_workspace_in_router(root, name, purpose_text)

    link_checker = root / "Ops/skills/vault-context-maintenance/scripts/check_links.py"
    lres = subprocess.run(
        [sys.executable, "-B", str(link_checker), "--root", str(root), str(root / "Ops/CONTEXT.md"), str(ctx)],
        capture_output=True,
        text=True,
    )
    if lres.returncode:
        raise ValueError("Link check failed after workspace creation: " + (lres.stdout or lres.stderr).strip())

    return {
        "result": "workspace_created",
        "workspace": name,
        "path": str(ws_dir),
        "links_verified": True,
    }


def _register_project_in_workspace_map(ws_dir, slug):
    ctx = ws_dir / "CONTEXT.md"
    if not ctx.is_file():
        return
    text = ctx.read_text(encoding="utf-8")
    row = f"| `{slug}` | [CURRENT](projects/{slug}/CURRENT.md) | [CONTEXT](projects/{slug}/CONTEXT.md) |"
    if f"projects/{slug}/CONTEXT.md" in text:
        return
    lines = text.splitlines()
    out = []
    inserted = False
    for line in lines:
        out.append(line)
        if not inserted and line.strip() == "| --- | --- | --- |":
            out.append(row)
            inserted = True
    if not inserted:
        out.extend(["", "## Projects", "", "| Project | Current state | Project map |", "| --- | --- | --- |", row])
    ctx.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


def create_project(root, workspace, slug, purpose, external_repo=False):
    root = Path(root).resolve()
    if not WS_NAME_RE.match(workspace):
        raise ValueError(f"Invalid workspace name: {workspace!r}")
    if not SLUG_RE.match(slug):
        raise ValueError(f"Invalid project slug {slug!r}: use lowercase letters, digits and hyphens.")
    ws_dir = root / "Ops/workspaces" / workspace
    if not ws_dir.is_dir():
        raise ValueError(f"Workspace does not exist: {ws_dir} (create it first with `scaffold.py workspace {workspace}`)")
    proj_dir = ws_dir / "projects" / slug
    if proj_dir.exists():
        raise ValueError(f"Project already exists: {proj_dir}")
    tmpl_dir = root / "_templates/project"
    if not tmpl_dir.is_dir():
        raise ValueError(f"Missing project template directory: {tmpl_dir}")

    proj_dir.mkdir(parents=True, exist_ok=False)
    for item in sorted(tmpl_dir.iterdir()):
        if item.is_file():
            shutil.copyfile(item, proj_dir / item.name)

    ext_path = None
    if external_repo:
        host_local = _load_host_local(root)
        dev_root_str = host_local.get("dev_root")
        if not dev_root_str:
            dev_root = root.parent / f"{root.name}-dev"
        else:
            dev_root = Path(dev_root_str)
        ext_path = dev_root / slug
        ext_path.mkdir(parents=True, exist_ok=True)
        readme = ext_path / "README.md"
        if not readme.exists():
            readme.write_text(
                f"# {slug}\n\nStandalone repository for project `{slug}` (vault pointer: `Ops/workspaces/{workspace}/projects/{slug}/`).\n",
                encoding="utf-8",
                newline="\n",
            )

    purpose_text = purpose.strip() or f"Project `{slug}` inside workspace `{workspace}`."
    code_cell = (
        f"External repository at `{ext_path.as_posix()}` (document build/test command here)."
        if ext_path is not None
        else "In-project `.app/` checkout (or link an external repository path when graduated)."
    )
    (proj_dir / "CONTEXT.md").write_text(
        f"# {slug} — Project map\n\n"
        f"{purpose_text}\n\n"
        "Start with [CURRENT](CURRENT.md) for live state and next steps.\n\n"
        "## Find by task\n\n"
        "| Need | Authority / location |\n"
        "| --- | --- |\n"
        "| Resume or check live state | [CURRENT](CURRENT.md) |\n"
        "| Scope, requirements and constraints | [BRIEF](BRIEF.md) |\n"
        "| Accepted design (in force only) | [DESIGN](DESIGN.md) |\n"
        "| Material history | [LOG](LOG.md) |\n"
        "| Machine proof and run logs | `evidence/` (concise Markdown summaries linked from docs) |\n"
        f"| Change or verify implementation | {code_cell} |\n",
        encoding="utf-8",
        newline="\n",
    )
    (proj_dir / "CURRENT.md").write_text(
        f"# {slug}\n\n"
        "Use the [project map](CONTEXT.md) for working paths, commands and evidence.\n\n"
        f"**Done when** — {purpose_text}\n\n"
        "**Last verified** — Newly scaffolded; no implementation or verification claimed yet.\n\n"
        "**Next** — Clarify scope in [BRIEF](BRIEF.md) or define the first verified increment.\n",
        encoding="utf-8",
        newline="\n",
    )

    _register_project_in_workspace_map(ws_dir, slug)

    reg_path, reg = _load_registry(root)
    for ws in reg.setdefault("workspaces", []):
        if ws.get("name") == workspace:
            projects = ws.setdefault("projects", [])
            if not any(p.get("name") == slug for p in projects):
                projects.append(
                    {
                        "name": slug,
                        "path": f"Ops/workspaces/{workspace}/projects/{slug}/CONTEXT.md",
                        **({"external_repo": ext_path.as_posix()} if ext_path is not None else {}),
                    }
                )
                projects.sort(key=lambda p: p["name"].lower())
            break
    _save_registry(reg_path, reg)

    doc_checker = root / "Ops/scripts/check-context-docs.py"
    dres = subprocess.run(
        [sys.executable, "-B", str(doc_checker), "--root", str(root), "--project", str(proj_dir)],
        capture_output=True,
        text=True,
    )
    if dres.returncode:
        raise ValueError("Context doc check failed: " + (dres.stdout or dres.stderr).strip())

    link_checker = root / "Ops/skills/vault-context-maintenance/scripts/check_links.py"
    lres = subprocess.run(
        [
            sys.executable,
            "-B",
            str(link_checker),
            "--root",
            str(root),
            str(ws_dir / "CONTEXT.md"),
            str(proj_dir / "CONTEXT.md"),
            str(proj_dir / "CURRENT.md"),
        ],
        capture_output=True,
        text=True,
    )
    if lres.returncode:
        raise ValueError("Link check failed: " + (lres.stdout or lres.stderr).strip())

    return {
        "result": "project_created",
        "workspace": workspace,
        "project": slug,
        "path": str(proj_dir),
        **({"external_repo": str(ext_path)} if ext_path is not None else {}),
        "docs_verified": True,
        "links_verified": True,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="kind", required=True)

    p_ws = sub.add_parser("workspace", help="Create and register a new workspace")
    p_ws.add_argument("name", help="Workspace name (e.g. Apps, Research, Web)")
    p_ws.add_argument("--purpose", default="", help="One-sentence purpose for the workspace")
    p_ws.add_argument("--root", type=Path, default=VAULT, help="Vault root directory")

    p_pr = sub.add_parser("project", help="Create and register a new project inside a workspace")
    p_pr.add_argument("workspace", help="Existing owning workspace name")
    p_pr.add_argument("slug", help="Lowercase hyphenated project slug")
    p_pr.add_argument("--purpose", default="", help="One-sentence goal for the project")
    p_pr.add_argument("--external-repo", action="store_true", help="Also create sibling <vault>-dev/<slug> folder")
    p_pr.add_argument("--root", type=Path, default=VAULT, help="Vault root directory")

    args = parser.parse_args(argv)
    try:
        if args.kind == "workspace":
            report = create_workspace(args.root, args.name, args.purpose)
        else:
            report = create_project(args.root, args.workspace, args.slug, args.purpose, external_repo=args.external_repo)
    except (OSError, ValueError, KeyError) as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
