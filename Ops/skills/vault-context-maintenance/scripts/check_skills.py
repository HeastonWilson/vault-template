"""Read-only checks of explicit SKILL.md routes, required metadata and local links.

Validates a bounded YAML string subset for name/description, not full YAML. Other
metadata is outside scope. No inventory, skill-code import or skill execution.
Exit 0: supported checks pass; 1: findings; 2: invalid inputs. JSON on stdout.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote

# The CLI remains read-only even when callers omit Python's -B option.
sys.dont_write_bytecode = True
import check_links


class InputError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InputError(message)


def absolute(path):
    """Normalize dot segments without following symlinks or Windows junctions."""
    return Path(os.path.abspath(path))


def finding(report, source, line, code, message, status='failure'):
    report['findings'].append(dict(source=source, line=line, code=code,
                                   message=message, status=status))


def scalar(raw):
    """Return a required single-line string, rejecting ambiguous YAML constructs."""
    raw = raw.strip()
    if raw.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)'(?:\s+#.*|\s*)", raw)
        if not match:
            raise ValueError('unsupported-scalar')
        return match[1].replace("''", "'")
    if raw.startswith('"'):
        try:
            value, end = json.JSONDecoder().raw_decode(raw)
        except ValueError:
            raise ValueError('unsupported-scalar') from None
        if raw[end:].strip() and not re.fullmatch(r'\s+#.*', raw[end:]):
            raise ValueError('unsupported-scalar')
        return value
    value = re.split(r'\s+#', raw, maxsplit=1)[0].strip()
    if (not value or value.startswith('#') or value.casefold() in {'null', '~', 'true', 'false', 'yes',
                                         'no', 'on', 'off'}
            or re.fullmatch(r'[-+]?(?:\d[\d_.]*|\.\d+)(?:e[-+]?\d+)?', value, re.I)
            or re.fullmatch(r'[-+]?0(?:x[\da-f_]+|o[0-7_]+|b[01_]+)', value, re.I)
            or re.fullmatch(r'[-+]?\.(?:inf|nan)', value, re.I)):
        raise ValueError('required-string')
    if value[0] in '!&*[{|>@`%,?:-' or ': ' in value or '\t' in value:
        raise ValueError('unsupported-scalar')
    return value


def metadata(text, source, report):
    lines = text.splitlines()
    if not lines or lines[0] != '---':
        finding(report, source, 1, 'missing-frontmatter', 'Expected opening --- frontmatter delimiter.')
        return None
    end = next((i for i in range(1, len(lines)) if lines[i] == '---'), None)
    if end is None:
        finding(report, source, 1, 'unterminated-frontmatter', 'Expected closing --- frontmatter delimiter.')
        return None
    seen, values = {}, {}
    i = 1
    while i < end:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith('#') or line[0].isspace():
            i += 1
            continue
        match = re.fullmatch(r'([A-Za-z_][\w-]*):(?:\s+(.*))?', line)
        if not match:
            finding(report, source, i + 1, 'unsupported-frontmatter',
                    'Unsupported top-level field syntax; required metadata cannot be fully verified.')
            i += 1
            continue
        key, raw = match[1], match[2] or ''
        field_line = i + 1
        i += 1
        if key not in {'name', 'description'}:
            continue  # Optional metadata is explicitly outside this checker's scope.
        if key in seen:
            finding(report, source, field_line, 'duplicate-field', f'Duplicate required field: {key}.')
        seen[key] = field_line
        try:
            block = re.fullmatch(r'([|>])([+-]?)(?:\s+#.*)?', raw)
            if block:
                content = []
                indent = None
                while i < end and (not lines[i].strip() or lines[i][0].isspace()):
                    part = lines[i]
                    if part.strip():
                        width = len(part) - len(part.lstrip(' '))
                        if not width or '\t' in part[:width + 1]:
                            raise ValueError('unsupported-scalar')
                        if indent is None:
                            indent = width
                        if width < indent:
                            raise ValueError('unsupported-scalar')
                        content.append(part[indent:])
                    else:
                        content.append('')
                    i += 1
                value = ('\n' if block[1] == '|' else ' ').join(content)
            else:
                value = scalar(raw)
                continuation = i
                while continuation < end and (not lines[continuation].strip()
                        or lines[continuation].lstrip().startswith('#')):
                    continuation += 1
                if continuation < end and lines[continuation][0].isspace():
                    raise ValueError('unsupported-scalar')
            if not isinstance(value, str) or not value.strip():
                raise ValueError('required-string')
            values[key] = value
            report['counts']['checked_metadata_fields'] += 1
        except ValueError as error:
            message = ('Required field must be a nonempty string.' if str(error) == 'required-string'
                       else 'Unsupported required-field syntax; use a plain, quoted or |/> block string.')
            finding(report, source, field_line, str(error), message)
    for key in ('name', 'description'):
        if key not in seen:
            finding(report, source, 1, 'missing-field', f'Missing required field: {key}.')
    return values, seen


def adapter_reference(text, source, canonical, root, lexical_root):
    """Check explicit body references without reading or following their contents."""
    body = check_links.prose(text)
    references = re.findall(r'`([^`\n]+)`', body)
    hrefs = [href for href, wiki in check_links.links(text) if not wiki]
    paths = references + [unquote(href.partition('#')[0]) for href in references + hrefs]
    for path in paths:
        if not path or path.startswith('//') or (re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', path)
                                                  and not re.match(r'^[A-Za-z]:[/\\]', path)):
            continue
        candidate = absolute(source.parent / path)
        if not (check_links.within(candidate, root) or check_links.within(candidate, lexical_root)):
            continue
        try:
            resolved = candidate.resolve()
        except (OSError, RuntimeError, ValueError):
            continue
        if check_links.within(resolved, root) and resolved == canonical:
            return True
    return False


def validate(args, report):
    lexical_root = absolute(args.root)
    try:
        root = lexical_root.resolve(strict=True)
    except (OSError, RuntimeError):
        raise InputError('--root must be an existing directory') from None
    if not root.is_dir():
        raise InputError('--root must be an existing directory')
    report['root'] = str(root)
    if not args.files and not args.adapter:
        raise InputError('Provide at least one explicit SKILL.md path')
    canonical, resolved_routes = {}, {}
    supplied_routes = args.files + [path for pair in args.adapter for path in pair]
    for supplied in supplied_routes:
        route = absolute(lexical_root / supplied)
        label = str(route)
        if not check_links.within(route, lexical_root) or route.name.casefold() != 'skill.md':
            finding(report, label, 1, 'invalid-input', 'Expected an explicit SKILL.md path lexically within root.', 'input-error')
            continue
        label = route.relative_to(lexical_root).as_posix()
        selected = {'route': label, 'canonical': None}
        report['selected_routes'].append(selected)
        try:
            target = route.resolve()
        except (OSError, RuntimeError):
            finding(report, label, 1, 'broken-route', 'Cannot resolve the selected discovery route.')
            continue
        if not check_links.within(target, root):
            finding(report, label, 1, 'outside-root', 'Resolved route is outside root; target was not read.', 'input-error')
            continue
        selected['canonical'] = target.relative_to(root).as_posix()
        if target.name.casefold() != 'skill.md':
            finding(report, label, 1, 'broken-route', 'Discovery route must resolve to a canonical SKILL.md file.')
            continue
        if not target.is_file():
            status = 'input-error' if target.is_dir() else 'failure'
            finding(report, label, 1, 'broken-route', 'Selected route does not target a regular SKILL.md file.', status)
            continue
        canonical.setdefault(target, selected['canonical'])
        resolved_routes[route] = target
    mappings = {}
    for adapter_route, canonical_route in args.adapter:
        adapter = resolved_routes.get(absolute(lexical_root / adapter_route))
        target = resolved_routes.get(absolute(lexical_root / canonical_route))
        if adapter is None or target is None or adapter == target or (adapter in mappings and mappings[adapter] != target):
            finding(report, '', 1, 'invalid-adapter-map',
                    'Adapter mappings require distinct valid routes and one canonical destination per adapter.', 'input-error')
            continue
        mappings[adapter] = target
    if set(mappings) & set(mappings.values()):
        finding(report, '', 1, 'invalid-adapter-map', 'Chained or cyclic adapter mappings are unsupported.', 'input-error')
    # Invalid declarations never authorize reading even an otherwise valid route.
    if any(item['status'] == 'input-error' for item in report['findings']):
        return
    for selected in report['selected_routes']:
        target = resolved_routes.get(absolute(lexical_root / selected['route']))
        if target in mappings:
            selected['canonical'] = canonical[mappings[target]]
            selected['adapter'] = True
    report['counts']['canonical_skills'] = len(set(canonical) - set(mappings))
    report['counts']['checked_adapters'] = len(mappings)
    names, records, duplicate_pairs = {}, {}, set()
    for target, source in canonical.items():
        try:
            text = target.read_text(encoding='utf-8-sig')
        except (OSError, UnicodeError):
            finding(report, source, 1, 'unreadable-skill', 'Cannot read skill as UTF-8.')
            continue
        info = metadata(text, source, report)
        records[target] = (text, info)
        if info and 'name' in info[0]:
            values, lines = info
            name, line = values['name'], lines['name']
            if len(name) > 64 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
                finding(report, source, line, 'invalid-name', 'Name must be lowercase letters/digits separated by hyphens, at most 64 characters.')
            if name != target.parent.name:
                finding(report, source, line, 'name-directory-mismatch', 'Required name does not match the canonical skill directory.')
            identity = mappings.get(target, target)
            if name in names and names[name][0] != identity:
                pair = frozenset((identity, names[name][0]))
                if pair not in duplicate_pairs:
                    duplicate_pairs.add(pair)
                    finding(report, source, line, 'duplicate-name', f'Distinct canonical skill shares a name with {names[name][1]}.')
            else:
                names[name] = identity, source
        for href, wiki, line in check_links.links(text, with_lines=True):
            try:
                status, code = check_links.inspect(target, href, wiki, root)
            except (OSError, RuntimeError, ValueError):
                status, code = 'unverified', 'unreadable-link-target'
            if status == 'checked':
                report['counts']['checked_links'] += 1
            else:
                finding(report, source, line, code,
                        'Local link check: ' + code + '.',
                        'failure' if status == 'failure' else 'unverified')
    for adapter, target in mappings.items():
        if adapter not in records or target not in records:
            continue  # Read failures already carry source diagnostics.
        text, adapter_info = records[adapter]
        _, canonical_info = records[target]
        if adapter_info and canonical_info:
            for field in ('name', 'description'):
                if field in adapter_info[0] and field in canonical_info[0] and adapter_info[0][field] != canonical_info[0][field]:
                    finding(report, canonical[adapter], adapter_info[1][field], 'adapter-metadata-mismatch',
                            f'Adapter {field} does not match its declared canonical skill.')
        if not adapter_reference(text, adapter, target, root, lexical_root):
            finding(report, canonical[adapter], 1, 'adapter-missing-reference',
                    'Adapter body does not reference its declared canonical SKILL.md.')


def main(argv=None):
    report = {'root': None, 'selected_routes': [], 'counts': {
        'canonical_skills': 0, 'checked_adapters': 0, 'checked_metadata_fields': 0, 'checked_links': 0}, 'findings': []}
    parser = Parser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument('--adapter', nargs=2, action='append', default=[], metavar=('ADAPTER', 'CANONICAL'),
                        help='Explicit thin-adapter relationship; repeat as needed. Both routes are selected.')
    parser.add_argument('files', nargs='*', help='Explicit SKILL.md routes relative to root or absolute')
    try:
        validate(parser.parse_args(argv), report)
    except (InputError, OSError, RuntimeError) as error:
        # Avoid echoing parser-supplied input values, which may contain sensitive text.
        message = str(error) if isinstance(error, InputError) and not str(error).startswith(('unrecognized', 'argument')) else 'Invalid checker input.'
        finding(report, '', 1, 'invalid-input', message, 'input-error')
    for status, key in [('failure', 'failures'), ('unverified', 'unverified'),
                        ('input-error', 'input_errors')]:
        report['counts'][key] = sum(
            item['status'] == status for item in report['findings'])
    report['counts']['selected_routes'] = len(report['selected_routes'])
    report['checks_ok'] = not (report['counts']['failures'] or report['counts']['input_errors'])
    report['fully_verified'] = report['checks_ok'] and not report['counts']['unverified']
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 2 if report['counts']['input_errors'] else int(not report['checks_ok'])


if __name__ == '__main__':
    sys.exit(main())
