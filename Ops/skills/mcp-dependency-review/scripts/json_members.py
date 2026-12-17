"""Read one explicit JSON configuration and report duplicate member positions."""
import argparse
import json
from pathlib import Path


class Members(list):
    """Ordered (key, value) pairs for a JSON object, distinct from a JSON array."""


def load_members(path):
    def reject_constant(_):
        raise ValueError("Non-JSON numeric constant")

    with path.open(encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=Members, parse_constant=reject_constant)


def duplicate_groups(value, location="$"):
    if isinstance(value, Members):
        positions = {}
        for index, (key, child) in enumerate(value, 1):
            positions.setdefault(key, []).append(index)
            yield from duplicate_groups(child, f"{location}.member[{index}]")
        for indexes in positions.values():
            if len(indexes) > 1:
                yield {"object": location, "members": indexes}
    elif isinstance(value, list):
        for index, child in enumerate(value, 1):
            yield from duplicate_groups(child, f"{location}.item[{index}]")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        document = load_members(args.file)
        if not isinstance(document, Members):
            print("Expected a JSON object at the configuration root.")
            return 2
        groups = list(duplicate_groups(document))
    except json.JSONDecodeError as error:
        print(f"Invalid JSON at line {error.lineno}, column {error.colno}.")
        return 2
    except (OSError, UnicodeError, RecursionError, ValueError) as error:
        print(f"Cannot read JSON configuration ({type(error).__name__}).")
        return 2
    print(json.dumps({"duplicate_groups": groups}))
    return int(bool(groups))


if __name__ == "__main__":
    raise SystemExit(main())
