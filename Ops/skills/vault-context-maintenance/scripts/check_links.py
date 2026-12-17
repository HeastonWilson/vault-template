"""Check explicit Markdown files; read-only, standard library, no recursive discovery.

Supports inline/reference Markdown links and images, wikilinks, ATX/Setext headings,
HTML anchors and Obsidian heading/block fragments. Skips code and external targets.
"""
import argparse
import html
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote


def _remove(text, origins, pattern, *, count=0, flags=0):
    """Remove matches while retaining any supplied per-character source lines."""
    if origins is not None:
        matches = list(re.finditer(pattern, text, flags=flags))
        if count:
            matches = matches[:count]
        cursor, kept = 0, []
        for match in matches:
            kept.extend(origins[cursor:match.start()])
            cursor = match.end()
        kept.extend(origins[cursor:])
        origins = kept
    return re.sub(pattern, '', text, count=count, flags=flags), origins


def prose(text, *, with_lines=False, with_origins=False):
    """Optionally return retained lines paired with source lines or char origins."""
    frontmatter = re.match(r'\A\ufeff?---\r?\n.*?\r?\n---\r?\n', text, re.S)
    start_line = 1
    if frontmatter:
        start_line += frontmatter.group().count('\n')
        text = text[frontmatter.end():]
    # A complete inline code span shields its literal HTML delimiters.
    token = re.compile(r'(?<!`)(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`)|<!--')
    in_comment = False
    lines, fence, code_indent, list_indent, blank = [], None, None, None, True
    for number, line in enumerate(text.splitlines(), start_line):
        continued = in_comment
        if in_comment:
            _, closing, line = line.partition('-->')
            if not closing:
                continue
            in_comment = False
        indent = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip(' '))
        if code_indent is not None:
            if not line.strip() or indent >= code_indent:
                continue
            code_indent = None
            blank = True
        bullet = re.match(r'^ *(?:[-+*]|\d+[.)])\s+', line)
        if fence is None and bullet:
            list_indent = bullet.end()
        elif line.strip() and indent == 0:
            list_indent = None
        threshold = (list_indent or 0) + 4
        if fence is None and blank and not bullet and indent >= threshold:
            code_indent = threshold
            continue
        m = re.match(r'^\s*(`{3,}|~{3,})(.*)$', line)
        if m:
            if fence is None:
                fence = (m[1][0], len(m[1]))
            elif m[1][0] == fence[0] and len(m[1]) >= fence[1] and not m[2].strip():
                fence = None
            continue
        if fence is not None:
            continue
        cursor = 0
        parts = []
        while match := token.search(line, cursor):
            if match.group('ticks'):
                parts.append(line[cursor:match.end()])
                cursor = match.end()
                continue
            parts.append(line[cursor:match.start()])
            close = line.find('-->', match.end())
            if close < 0:
                in_comment = True
                cursor = len(line)
                break
            cursor = close + 3
        parts.append(line[cursor:])
        visible = ''.join(parts)
        if continued and lines:
            old, first, origins = lines.pop()
            lines.append((old + visible, first if old else number,
                          origins + [number] * len(visible) if with_origins else None))
        else:
            lines.append((visible, number, [number] * len(visible) if with_origins else None))
        blank = not lines[-1][0].strip()
    if with_origins:
        return [(line, origins) for line, _, origins in lines]
    if with_lines:
        return [(line, first) for line, first, _ in lines]
    return '\n'.join(line for line, _, _ in lines)


def plain(text):
    text = re.sub(r'\[([^]]+)\]\([^)]*\)', r'\1', text)
    return html.unescape(re.sub(r'<[^>]+>|[`*_]', '', text))


def slug(text):
    return ''.join(c for c in plain(text).lower()
                   if c in '- ' or unicodedata.category(c)[0] in 'LN').replace(' ', '-')


def anchors(text):
    text = prose(text)
    names = re.findall(r'^\s{0,3}#{1,6}\s+(.+?)\s*#*$', text, re.M)
    names += re.findall(r'^([^\n]+)\n\s{0,3}(?:={3,}|-{3,})\s*$', text, re.M)
    result, seen = set(), {}
    for name in names:
        base = slug(name); n = seen.get(base, 0); seen[base] = n + 1
        result.add(base + (f'-{n}' if n else ''))
        result.add(plain(name))  # Obsidian's human-readable heading fragments
    result.update(re.findall(r'<[^>]+\b(?:id|name)=[\"\x27]([^\"\x27]+)', text))
    result.update('^' + x for x in re.findall(r'\^([A-Za-z0-9-]+)\s*$', text, re.M))
    return result


def links(text, *, with_lines=False):
    """Return (href, wiki) pairs, optionally with the original link-use line."""
    origins = None
    if with_lines:
        retained = prose(text, with_origins=True)
        text = '\n'.join(line for line, _ in retained)
        origins = []
        for index, (line, numbers) in enumerate(retained):
            if index:
                origins.append(numbers[0] if numbers else 1)
            origins.extend(numbers)
    else:
        text = prose(text)
    text, origins = _remove(text, origins, r'(`+).*?\1')

    def entry(href, wiki, offset, positions=origins):
        return (href, wiki, positions[offset]) if with_lines else (href, wiki)

    refs = {m[1].casefold(): m[2].strip('<>') for m in re.finditer(
        r'^\s{0,3}\[([^]\n]+)\]:\s*(<[^>]+>|\S+)', text, re.M)}
    # Common inline syntax, including one nested parenthesis in a path/fragment.
    pattern = r'!?\[[^]\n]*\]\(\s*(<[^>\n]+>|(?:[^\s()]|\([^()]*\))+)\s*(?:[\"\x27][^\n]*?[\"\x27]\s*)?\)'
    result = [entry(m[1].strip('<>'), False, m.start()) for m in re.finditer(pattern, text)]
    result += [entry(m[1].split('|', 1)[0], True, m.start()) for m in re.finditer(r'\[\[([^]\n]+)\]\]', text)]
    for m in re.finditer(r'!?\[([^]\n]+)\]\[([^]\n]*)\]', text):
        key = (m[2] or m[1]).casefold()
        result.append(entry(refs.get(key, 'reference-not-defined:' + key), False, m.start()))
    # A shortcut is a link only when a matching definition exists. Exclude the
    # labels already consumed by inline/full-reference links and definitions.
    shortcut_text, shortcut_origins = _remove(text, origins, r'^\s{0,3}\[[^]\n]+\]:\s*\S+.*$', flags=re.M)
    for m in re.finditer(r'(?<![\[\]])\[([^\[\]\n]+)\](?![\[(])', shortcut_text):
        key = m[1].casefold()
        if key in refs:
            result.append(entry(refs[key], False, m.start(), shortcut_origins))
    return result


def within(path, root):
    return path == root or root in path.parents


def inspect(source, href, wiki, root):
    if href.startswith('reference-not-defined:'):
        return 'failure', 'undefined-reference'
    # Decode paths/fragments separately: %23 in a filename is not a fragment.
    raw_path, mark, raw_fragment = href.partition('#')
    path, fragment = unquote(raw_path), unquote(raw_fragment)
    if path.startswith('//') or (re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', path)
                                 and not re.match(r'^[A-Za-z]:[/\\]', path)):
        return 'unverified', 'external-target'
    if not path:
        target = source
    else:
        p = Path(path)
        if wiki and not p.suffix:
            p = p.with_suffix('.md')
        candidates = [source.parent / p]
        if wiki:
            candidates.append(root / p)
        resolved = [p.resolve() for p in candidates]
        local = [p for p in resolved if within(p, root)]
        if not local:
            return 'unverified', 'outside-root'
        target = next((p for p in local if p.exists()), None)
        if target is None:
            return 'failure', 'unresolved-wikilink' if wiki else 'missing-target'
    if mark and fragment:
        if target.suffix.lower() != '.md' or not target.is_file():
            return 'unverified', 'unsupported-fragment-target'
        try:
            if fragment not in anchors(target.read_text(encoding='utf-8-sig')):
                return 'failure', 'missing-anchor'
        except (OSError, UnicodeError) as e:
            return 'unverified', type(e).__name__
    return 'checked', ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument('files', nargs='+', help='Explicit Markdown files relative to root or absolute')
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error('--root must be an existing directory')
    sources = list(dict.fromkeys((root / p).resolve() for p in args.files))
    for p in sources:
        if not within(p, root) or not p.is_file() or p.suffix.lower() != '.md':
            parser.error(f'expected an explicit Markdown file within root: {p}')
    report = {'sources': [p.relative_to(root).as_posix() for p in sources],
              'checked_links': 0, 'failures': [], 'unverified': []}
    for source in sources:
        try:
            text = source.read_text(encoding='utf-8-sig')
        except (OSError, UnicodeError) as e:
            report['unverified'].append({'source': source.relative_to(root).as_posix(),
                                         'reason': type(e).__name__})
            continue
        for href, wiki in links(text):
            status, reason = inspect(source, href, wiki, root)
            if status == 'checked':
                report['checked_links'] += 1
            else:
                report['failures' if status == 'failure' else 'unverified'].append(
                    {'source': source.relative_to(root).as_posix(), 'target': href, 'reason': reason})
    report['local_links_ok'] = not report['failures']
    report['fully_verified'] = not (report['failures'] or report['unverified'])
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return int(bool(report['failures']))


if __name__ == '__main__':
    raise SystemExit(main())
