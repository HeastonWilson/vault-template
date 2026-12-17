"""Check project state documents for machine noise and stale structure, read-only.

Usage: python -B Ops/scripts/check-context-docs.py [--current-only] [--project DIR ...]
                                                   [--root VAULT] [--quiet] [--log-after YYYY-MM-DD]

Without --project it checks every `Ops/workspaces/*/projects/*/` folder (fixed depth, no
recursive walk). In each project it reads CURRENT.md, BRIEF.md, DESIGN.md and CONTEXT.md in
full, and LOG.md entries dated after LOG_BASELINE (older entries are history and are left
alone). Use --current-only to check only CURRENT.md. With no explicit project, this mode
checks existing workspace and project handoffs, including nested projects/ directories.
It skips templates, archives, fixtures, hidden directories, symlinks and junctions.
Nothing is written. The rule it enforces is in the vault `AGENTS.md`, "Maps, state and history".
Exit 0: no failures (warnings allowed); 1: failures; 2: invalid input.

Failures (objective; fix before closing the session)
  id-uuid        a run, revision or interaction UUID
  id-hash        a hex string of 32+ characters, an elided hash (abc123…def) or a sha256 value
  id-pid         a process number ("PID 1234")
  garbled        mis-decoded characters (a dash or quote saved in the wrong encoding)
  broken-link    a relative Markdown link whose file does not exist
  long-handoff   CURRENT exceeds 300 visible words
  empty-handoff  CURRENT contains no readable words
  missing-handoff the selected folder has no CURRENT (--current-only)

Warnings (judgment; reported, never fail)
  long-handoff        CURRENT exceeds 250 visible words
  handoff-map         a sibling CONTEXT.md exists but CURRENT does not link to it
  long-line           a paragraph line over 700 characters (1000 in LOG)
  superseded          BRIEF or DESIGN still carries text it labels superseded or historical
  duplicate           8+ long lines repeated between two documents of one project
  external-unverified a link target outside the vault root or unreadable due to host permissions

Link targets and URLs are ignored by the id checks, and short hex such as a commit id passes.
"""
import argparse
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import unquote

sys.dont_write_bytecode = True

VAULT = Path(__file__).resolve().parents[2]
DOCS = ('CURRENT.md', 'BRIEF.md', 'DESIGN.md', 'CONTEXT.md')
LOG_BASELINE = '2000-01-01'  # LOG entries dated after this must follow the rule

LINK = re.compile(r'\]\((<[^>\n]+>|(?:[^\s()]|\([^\s()]*\))+)(?:\s+"[^"\n]*")?\)')
URL = re.compile(r'https?://\S+')
FRONTMATTER = re.compile(r'\A---[ \t]*\n.*?^(?:---|\.\.\.)[ \t]*(?:\n|\Z)', re.M | re.S)
COMMENT = re.compile(r'<!--.*?-->', re.S)
REFERENCE_DEFINITION = re.compile(r'^ {0,3}\[[^\]\n]+\]:[ \t]+\S.*$', re.M)
REFERENCE_LINK = re.compile(r'\[([^\]\n]*)\]\[[^\]\n]*\]')
WIKI_ALIAS = re.compile(r'\[\[[^|\]\n]+\|([^\]\n]+)\]\]')
HANDOFF_TARGET = 250
HANDOFF_LIMIT = 300
DATED = re.compile(r'^(?:[-*]\s*)?(\d{4}-\d{2}-\d{2})\b')
FAILS = (
    ('id-uuid', re.compile(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', re.I)),
    ('id-hash', re.compile(r'\b[0-9a-f]{32,}\b'
                           r'|(?:sha-?256\W{0,12})?\b[0-9a-f]{4,}(?:…|\.{3})[0-9a-f]{2,}\b'
                           r'|sha-?256\W{0,12}[0-9a-f]{8,}', re.I)),
    ('id-pid', re.compile(r'\bPIDs?\s*:?\s*\d{2,}')),
    ('garbled', re.compile('â€|Ã[\u0080-¿]|ï¿½|�')),
)
SUPERSEDED = re.compile(r'\bsupersed(?:ed|es)\b|\bhistorical\b', re.I)


def read_lines(path):
    try:
        return path.read_text(encoding='utf-8-sig').splitlines()
    except (OSError, UnicodeError) as error:
        return [f'� unreadable: {error}']


def check_link_target(project, file_part, vault_root, extra_existing=None):
    """Return None if target exists inside vault_root, else (level, code)."""
    try:
        candidate = project / file_part
        lexical = Path(os.path.abspath(candidate))
    except (OSError, ValueError):
        return ('FAIL', 'broken-link')
    if not lexical.is_relative_to(vault_root):
        return ('WARN', 'external-unverified')
    if extra_existing:
        try:
            rel = lexical.relative_to(vault_root).as_posix()
            if rel in extra_existing:
                return None
        except ValueError:
            pass
    try:
        resolved = candidate.resolve()
    except PermissionError:
        return ('WARN', 'external-unverified')
    except (OSError, RuntimeError, ValueError):
        return ('FAIL', 'broken-link')
    if not resolved.is_relative_to(vault_root):
        return ('WARN', 'external-unverified')
    try:
        if not resolved.exists():
            return ('FAIL', 'broken-link')
    except PermissionError:
        return ('WARN', 'external-unverified')
    except OSError:
        return ('FAIL', 'broken-link')
    return None


def effective_vault_root(project, root=None):
    project_resolved = Path(os.path.abspath(project))
    try:
        project_resolved = Path(project).resolve()
    except OSError:
        pass
    vault_root = Path(root).resolve() if root is not None else VAULT
    if not project_resolved.is_relative_to(vault_root):
        return project_resolved
    return vault_root


def check_lines(name, numbered, project, findings, long_limit, root=None, extra_existing=None):
    vault_root = effective_vault_root(project, root)
    for number, line in numbered:
        for target in LINK.findall(line):
            target = target.removeprefix('<').removesuffix('>')
            if re.match(r'(?:[a-z][a-z0-9+.-]*:|#)', target, re.I) and not re.match(r'[A-Za-z]:[\\/]', target):
                continue
            file_part = unquote(target.split('#', 1)[0])
            if file_part:
                outcome = check_link_target(project, file_part, vault_root, extra_existing)
                if outcome is not None:
                    findings.append((outcome[0], outcome[1], name, number, target))
        bare = URL.sub('', LINK.sub(']', line))
        for code, pattern in FAILS:
            match = pattern.search(bare)
            if match:
                findings.append(('FAIL', code, name, number, match.group(0)[:60]))
        if len(line) > long_limit and not line.lstrip().startswith('|'):
            findings.append(('WARN', 'long-line', name, number, f'{len(line)} characters'))
        if name in ('BRIEF.md', 'DESIGN.md') and SUPERSEDED.search(line):
            findings.append(('WARN', 'superseded', name, number, SUPERSEDED.search(line).group(0)))


def check_handoff(project, lines):
    text = COMMENT.sub(' ', FRONTMATTER.sub('', '\n'.join(lines)))
    visible = REFERENCE_DEFINITION.sub('', text)
    visible = WIKI_ALIAS.sub(r'\1', REFERENCE_LINK.sub(r'\1', visible))
    visible = URL.sub('', LINK.sub(']', visible)).replace('|', ' ')
    words = sum(any(c.isalnum() for c in token) for token in visible.split())
    findings = []
    if not words:
        findings.append(('FAIL', 'empty-handoff', 'CURRENT.md', 1, 'No readable handoff text.'))
    elif words > HANDOFF_TARGET:
        level = 'FAIL' if words > HANDOFF_LIMIT else 'WARN'
        findings.append((level, 'long-handoff', 'CURRENT.md', 1,
                         f'{words} visible words (target {HANDOFF_TARGET}, maximum {HANDOFF_LIMIT}).'))
    if (project / 'CONTEXT.md').is_file():
        # An equivalent README or workspace map may be intentional. This is an advisory.
        if not re.search(r'(?:\]\(<?(?:\./)?|\[\[)CONTEXT(?:\.md)?(?:[>#|)\]]|$)', text, re.I):
            findings.append(('WARN', 'handoff-map', 'CURRENT.md', 1, 'Check the route to the project map.'))
    return findings


def check_project(project, log_after=LOG_BASELINE, current_only=False, root=None):
    findings, bodies = [], {}
    vault_root = effective_vault_root(project, root)
    names_to_check = ('CURRENT.md',) if current_only else DOCS
    for name in names_to_check:
        path = project / name
        if path.is_file():
            lines = read_lines(path)
            bodies[name] = lines
            if name == 'CURRENT.md':
                findings.extend(check_handoff(project, lines))
            check_lines(name, list(enumerate(lines, 1)), project, findings, 700, root=vault_root)
    if current_only:
        if not bodies:
            findings.append(('FAIL', 'missing-handoff', 'CURRENT.md', 0, 'File does not exist.'))
        return findings
    log = project / 'LOG.md'
    if log.is_file():
        recent = []
        for number, line in enumerate(read_lines(log), 1):
            dated = DATED.match(line)
            if dated and dated.group(1) > log_after:
                recent.append((number, line))
        check_lines('LOG.md', recent, project, findings, 1000, root=vault_root)
    names = list(bodies)
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            shared = {l for l in bodies[first] if len(l) >= 80} & {l for l in bodies[second] if len(l) >= 80}
            if len(shared) >= 8:
                findings.append(('WARN', 'duplicate', first, 0, f'{len(shared)} long lines also in {second}'))
    return findings


def discover(root):
    return sorted(p for p in (root / 'Ops' / 'workspaces').glob('*/projects/*') if p.is_dir())


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0)
                                             & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0))


def discover_handoffs(container):
    """Follow only workspace/project structure, never arbitrary project or runtime trees."""
    if not container.is_dir() or is_link(container):
        return
    for folder in sorted(container.iterdir()):
        if folder.name.startswith(('.', '_')) or folder.name.lower() in ('archive', 'fixtures'):
            continue
        if is_link(folder) or not folder.is_dir():
            continue
        current = folder / 'CURRENT.md'
        if current.is_file() and not is_link(current):
            yield folder
        yield from discover_handoffs(folder / 'projects')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--project', action='append', type=Path, help='project folder (repeatable)')
    parser.add_argument('--root', type=Path, default=VAULT)
    parser.add_argument('--current-only', action='store_true',
                        help='only check handoffs (workspace and nested projects when no --project)')
    parser.add_argument('--quiet', action='store_true', help='show failures only')
    parser.add_argument('--log-after', default=LOG_BASELINE, metavar='YYYY-MM-DD',
                        help=f'check LOG entries dated after this (default {LOG_BASELINE})')
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if args.project:
        projects = [p.resolve() for p in args.project]
    elif args.current_only:
        projects = list(discover_handoffs(args.root / 'Ops' / 'workspaces'))
    else:
        projects = discover(args.root)
    missing = [p for p in projects if not p.is_dir()]
    if missing or not projects:
        print('not a folder: ' + ', '.join(map(str, missing)) if missing else 'no projects found')
        return 2
    fails = warns = 0
    for project in projects:
        findings = check_project(project, args.log_after, args.current_only, root=args.root)
        shown = [f for f in findings if f[0] == 'FAIL' or not args.quiet]
        fails += sum(f[0] == 'FAIL' for f in findings)
        warns += sum(f[0] == 'WARN' for f in findings)
        if shown:
            try:
                label = project.relative_to(args.root.resolve()).as_posix()
            except ValueError:
                label = str(project)
            print(label)
            for level, code, name, number, detail in shown:
                where = f'{name}:{number}' if number else name
                print(f'  {level}  {code:<12} {where:<16} {detail}')
    print(f'{len(projects)} project(s): {fails} failure(s), {warns} warning(s)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
