"""Plan a skill's supporting files and check the delivered directory."""

import argparse
from pathlib import Path, PurePosixPath
import sys


def resource_path(group, value):
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path == PurePosixPath("SKILL.md"):
        return Path("SKILL.md")
    if path.is_absolute() or not path.name or ".." in path.parts or ":" in normalized:
        raise ValueError(f"Expected a path inside {group}/, got {value!r}")
    parts = path.parts
    prefix = parts[0].casefold()
    if prefix in ("scripts", "references", "assets"):
        if prefix != group or len(parts) == 1:
            raise ValueError(f"Expected a file in {group}/, got {value!r}")
        parts = parts[1:]
    return Path(group, *parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in ("script", "reference", "asset"):
        parser.add_argument(f"--{role}", action="append", default=[], metavar="FILE")
    parser.add_argument(
        "--check",
        type=Path,
        metavar="SKILL_DIR",
        help="verify that each proposed file exists inside the delivered skill",
    )
    args = parser.parse_args()
    paths = [Path("SKILL.md")]
    try:
        for group, values in (
            ("scripts", args.script),
            ("references", args.reference),
            ("assets", args.asset),
        ):
            paths.extend(resource_path(group, value) for value in values)
    except ValueError as error:
        parser.error(str(error))

    root = args.check.resolve() if args.check is not None else None
    failed = False
    for path in dict.fromkeys(paths):
        print(path.as_posix())
        if root is None:
            continue
        target = (root / path).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            print(f"Missing from delivered skill: {path.as_posix()}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
