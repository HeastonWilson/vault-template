"""Deterministic, cross-OS multi-harness skill discovery sync (stdlib only).

Usage:
  python -B Ops/scripts/sync-harness-skills.py [--check] [--root VAULT]

Reads `Ops/workspace-registry.json` and generates portable relative-path thin
Markdown adapters in `.agents/skills/<name>/SKILL.md` and
`.claude/skills/<name>/SKILL.md` (regular files/directories on all OSes so
Windows, macOS and Linux harnesses discover every skill without symlink or
NTFS junction permission issues).

Pass `--check` for a read-only parity audit (exit 0 when synced, exit 1 on drift).
"""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys

sys.dont_write_bytecode = True

VAULT = Path(__file__).resolve().parents[2]
REGISTRY = "Ops/workspace-registry.json"
ADAPTER_MARKER = "This generated thin adapter exposes the canonical skill across harnesses without OS link/junction issues."
HARNESS_ROOTS = (".agents/skills", ".claude/skills")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def is_link(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        return True
    try:
        return bool(
            getattr(path.lstat(), "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        )
    except OSError:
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
        raise ValueError(f"Unsafe path in registry: {relative!r}")
    current = Path(root)
    for component in part.parts:
        current = current / component
        if is_link(current):
            raise ValueError(f"Refusing symlink/junction in managed skill path: {relative!r}")
    if not current.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError(f"Registry path escapes vault root: {relative!r}")
    return current


def parse_frontmatter(skill_path):
    text = skill_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError(f"Missing YAML frontmatter in {skill_path}")
    header = text.split("---\n", 2)[1]
    fields = {}
    key = None
    for raw_line in header.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw_line)
        if match:
            key = match.group(1)
            val = match.group(2).strip()
            fields[key] = "" if val in (">", ">-", "|", "|-") else val
        elif key and raw_line.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + raw_line.strip()).strip()
    name = _unquote(fields.get("name", ""))
    desc = _unquote(fields.get("description", ""))
    if not name or not desc:
        raise ValueError(f"Missing required name or description in {skill_path}")
    return name, desc


def _unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        inner = value[1:-1]
        if value[0] == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    return value


def _yaml_quote(value):
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def render_adapter(name, description, adapter_file, canonical_file):
    rel_target = os.path.relpath(canonical_file, adapter_file.parent).replace("\\", "/")
    title = " ".join(part.capitalize() for part in name.split("-"))
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {_yaml_quote(description)}\n"
        "---\n\n"
        f"# {title}\n\n"
        f"Read [{rel_target}]({rel_target}) and follow its workflow. "
        "Resolve relative resources from that canonical directory.\n\n"
        f"{ADAPTER_MARKER} It adds no independent authorization or policy.\n"
    )


def load_registry_skills(root):
    registry_path = guarded_path(root, REGISTRY)
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    skills = {}
    for item in data.get("skills", []):
        name = item["name"]
        rel_path = item["path"]
        if not NAME_RE.match(name):
            raise ValueError(f"Invalid skill name in registry: {name!r}")
        if name in skills:
            raise ValueError(f"Duplicate skill name in registry: {name!r}")
        canonical = guarded_path(root, rel_path)
        if not canonical.is_file():
            raise ValueError(f"Missing canonical skill file: {rel_path}")
        fm_name, fm_desc = parse_frontmatter(canonical)
        if fm_name != name:
            raise ValueError(f"Frontmatter name {fm_name!r} != registry name {name!r}")
        skills[name] = (canonical, fm_desc)
    return skills


def sync(root, check_only=False):
    root = Path(root).resolve()
    skills = load_registry_skills(root)
    drift = []
    written = 0
    removed = 0

    for harness_rel in HARNESS_ROOTS:
        harness_dir = root / harness_rel
        if is_link(harness_dir):
            raise ValueError(f"Refusing symlink/junction harness directory: {harness_rel}")
        expected_names = set(skills.keys())

        if harness_dir.exists():
            for child in sorted(harness_dir.iterdir()):
                if child.name in expected_names:
                    continue
                if is_link(child):
                    drift.append(f"stale-link:{harness_rel}/{child.name}")
                    continue
                candidate = child / "SKILL.md"
                if candidate.is_file() and ADAPTER_MARKER in candidate.read_text(encoding="utf-8", errors="replace"):
                    drift.append(f"stale-adapter:{harness_rel}/{child.name}")
                    if not check_only:
                        shutil.rmtree(child)
                        removed += 1

        for name, (canonical, description) in sorted(skills.items()):
            adapter_dir = harness_dir / name
            adapter_file = adapter_dir / "SKILL.md"
            expected_text = render_adapter(name, description, adapter_file, canonical)
            if is_link(adapter_dir) or is_link(adapter_file):
                drift.append(f"link-instead-of-adapter:{harness_rel}/{name}")
                if not check_only:
                    if adapter_dir.is_symlink() or is_link(adapter_dir):
                        adapter_dir.unlink()
                    elif adapter_file.is_symlink() or is_link(adapter_file):
                        adapter_file.unlink()
                else:
                    continue
            current_text = None
            if adapter_file.is_file():
                current_text = adapter_file.read_text(encoding="utf-8").replace("\r\n", "\n")
            if current_text != expected_text:
                drift.append(f"out-of-sync:{harness_rel}/{name}/SKILL.md")
                if not check_only:
                    adapter_dir.mkdir(parents=True, exist_ok=True)
                    adapter_file.write_text(expected_text, encoding="utf-8", newline="\n")
                    written += 1

    return {
        "mode": "check" if check_only else "sync",
        "skills": len(skills),
        "harnesses": list(HARNESS_ROOTS),
        "written": written,
        "removed": removed,
        "drift": drift if check_only else [],
        "in_sync": (not drift) if check_only else True,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="read-only parity check")
    parser.add_argument("--root", type=Path, default=VAULT, help="vault root directory")
    args = parser.parse_args(argv)
    try:
        report = sync(args.root, check_only=args.check)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["in_sync"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
