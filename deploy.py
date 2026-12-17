#!/usr/bin/env python3
"""Cross-OS standard-library launcher for deploying and validating this vault template.

Examples:
  python deploy.py                                                # Interactive setup wizard
  python deploy.py --name my-vault --parent /path/to/parent       # Creates my-vault, my-vault-dev, my-vault-tools
  python deploy.py /path/to/new-vault --sync-skills --init-git    # Direct single-folder install
  python deploy.py --validate
  python deploy.py --refresh-manifest
  python deploy.py --bundle /path/to/deploy-vault.py
"""
import argparse
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
MANAGE_PATH = ROOT / "Ops/tools/vault-template/manage.py"


def _load_manage():
    spec = importlib.util.spec_from_file_location("vault_template_manage", MANAGE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _prompt_bool(prompt, default=True):
    suffix = "[Y/n]" if default else "[y/N]"
    answer = input(f"{prompt} {suffix}: ").strip().lower()
    if not answer:
        return default
    return answer in ("y", "yes")


def _interactive_wizard(manage):
    print("Portable Vault Setup Wizard")
    print("---------------------------")
    raw_name = input("Vault name (e.g. atlas): ").strip()
    if not raw_name:
        raise ValueError("Vault name is required.")
    slug = manage.normalize_vault_slug(raw_name)
    default_parent = str(Path.home())
    parent_input = input(f"Parent directory for '{slug}', '{slug}-dev', '{slug}-tools' [{default_parent}]: ").strip()
    parent_dir = Path(parent_input or default_parent).expanduser()
    create_siblings = _prompt_bool(f"Create sibling folders '{slug}-dev' and '{slug}-tools'?", default=True)
    sync_skills = _prompt_bool("Sync multi-harness skill adapters (.agents/skills & .claude/skills)?", default=True)
    init_git = _prompt_bool("Initialize an empty local Git repo in the new vault?", default=False)

    cli = ["deploy", "--name", raw_name, "--parent", str(parent_dir)]
    if not create_siblings:
        cli.append("--no-siblings")
    if not sync_skills:
        cli.append("--no-sync-skills")
    if init_git:
        cli.append("--init-git")
    return manage.main(cli)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("destination", nargs="?", type=Path, help="Direct destination directory (skips sibling naming)")
    parser.add_argument("--name", help="Vault name (creates <slug>, <slug>-dev, <slug>-tools under --parent)")
    parser.add_argument("--parent", type=Path, help="Parent directory for named sibling deployment")
    parser.add_argument("--no-siblings", action="store_true", help="Skip creating <slug>-dev and <slug>-tools")
    parser.add_argument("--sync-skills", action="store_true", help="Generate .agents/skills and .claude/skills adapters")
    parser.add_argument("--no-sync-skills", action="store_true", help="Skip adapter sync during named deployment")
    parser.add_argument("--init-git", action="store_true", help="Initialize Git in the installed vault")
    parser.add_argument("--validate", action="store_true", help="Validate this template without installing")
    parser.add_argument("--refresh-manifest", action="store_true", help="Rebuild Ops/template-manifest.json and validate")
    parser.add_argument("--bundle", type=Path, metavar="OUT.py", help="Export a single-file portable Python installer")
    args = parser.parse_args(argv)

    manage = _load_manage()
    if args.validate:
        return manage.main(["validate"])
    if args.refresh_manifest:
        return manage.main(["refresh-manifest"])
    if args.bundle is not None:
        return manage.main(["bundle", str(args.bundle)])
    if args.name or args.parent is not None:
        if not args.name or args.parent is None:
            parser.error("Named deployment requires both --name and --parent")
        cli = ["deploy", "--name", args.name, "--parent", str(args.parent)]
        if args.no_siblings:
            cli.append("--no-siblings")
        if args.no_sync_skills:
            cli.append("--no-sync-skills")
        if args.init_git:
            cli.append("--init-git")
        return manage.main(cli)
    if args.destination is not None:
        cli = ["install", str(args.destination)]
        if args.sync_skills:
            cli.append("--sync-skills")
        if args.init_git:
            cli.append("--init-git")
        return manage.main(cli)
    return _interactive_wizard(manage)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, KeyboardInterrupt) as error:
        print("FAILED: " + str(error), file=sys.stderr)
        sys.exit(1)
