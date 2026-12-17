"""Bounded fixture/CLI verification; run with python -B -m unittest discover."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import check_skills


class SkillChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sources = {}

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        self.sources[path] = path.read_bytes()
        return path

    def skill(self, directory='demo', fields='name: demo\ndescription: Useful work', body='# Demo\n'):
        return self.write(directory + '/SKILL.md', '---\n' + fields + '\n---\n' + body)

    def run_check(self, *paths, root=None, adapters=()):
        output = io.StringIO()
        declarations = [item for pair in adapters for item in ('--adapter', *map(str, pair))]
        with contextlib.redirect_stdout(output):
            code = check_skills.main(['--root', str(root or self.root), *map(str, paths), *declarations])
        for path, before in self.sources.items():
            self.assertEqual(path.read_bytes(), before, f'Checker wrote to {path}')
        return code, json.loads(output.getvalue())

    def codes(self, report):
        return [item['code'] for item in report['findings']]

    def test_valid_plain_quoted_and_block(self):
        examples = [
            'name: demo\ndescription: Useful work # comment',
            'name: "demo"\ndescription: "Useful: work \\"quoted\\""',
            "name: 'demo'\ndescription: 'It''s useful'",
            'name: demo\ndescription: >-\n  Useful work\n  over two lines',
            'name: demo\ndescription: |+\n  Useful work\n\n  More work',
        ]
        for fields in examples:
            with self.subTest(fields=fields):
                path = self.skill(fields=fields)
                code, report = self.run_check(path)
                self.assertEqual(code, 0, report)
                self.assertTrue(report['fully_verified'])
                self.assertEqual(report['counts']['checked_metadata_fields'], 2)

    def test_quoted_comments_require_separation(self):
        for quote in ('"', "'"):
            for separator, expected in [('', 1), (' ', 0), ('\t', 0)]:
                with self.subTest(quote=quote, separator=separator):
                    path = self.skill(fields=f'name: demo\ndescription: {quote}Work{quote}{separator}#comment')
                    code, report = self.run_check(path)
                    self.assertEqual(code, expected, report)
                    self.assertEqual('unsupported-scalar' in self.codes(report), not separator)

    def test_optional_metadata_not_validated(self):
        path = self.skill(fields='name: demo\ndescription: Work\nmetadata:\n  title: Optional\nallowed-tools: [Read, Write]')
        code, report = self.run_check(path)
        self.assertEqual((code, report['findings']), (0, []))

    def test_missing_and_unterminated_frontmatter(self):
        for text, expected in [('name: demo', 'missing-frontmatter'),
                               ('---\nname: demo', 'unterminated-frontmatter')]:
            path = self.write('demo/SKILL.md', text)
            code, report = self.run_check(path)
            self.assertEqual(code, 1)
            self.assertIn(expected, self.codes(report))

    def test_missing_duplicate_and_empty_fields(self):
        for fields, expected, line in [
            ('name: demo', 'missing-field', 1),
            ('name: demo\nname: demo\ndescription: Work', 'duplicate-field', 3),
            ('name: demo\ndescription: ""', 'required-string', 3),
            ('name: demo\ndescription: # only comment', 'required-string', 3),
            ('name: demo\ndescription: |\n\n', 'required-string', 3),
        ]:
            with self.subTest(fields=fields):
                code, report = self.run_check(self.skill(fields=fields))
                self.assertEqual(code, 1)
                self.assertTrue(any(x['code'] == expected and x['line'] == line
                                    for x in report['findings']), report)

    def test_unsupported_or_non_string_required_fields_fail(self):
        for raw in ['null', 'false', '42', '0x10', '0o77', '[work]', '{x: y}', '*alias', '!tag work',
                    '"unterminated', 'work: ambiguous', '>2', 'work\n  continued']:
            with self.subTest(raw=raw):
                code, report = self.run_check(self.skill(fields='name: demo\ndescription: ' + raw))
                self.assertEqual(code, 1, report)
                self.assertTrue(set(self.codes(report)) & {'unsupported-scalar', 'required-string'})

    def test_malformed_field(self):
        code, report = self.run_check(self.skill(fields='name demo\ndescription: Work'))
        self.assertEqual(code, 1)
        self.assertIn('unsupported-frontmatter', self.codes(report))
        self.assertIn('missing-field', self.codes(report))

    def test_name_rules_and_canonical_directory(self):
        code, report = self.run_check(self.skill('other'))
        self.assertEqual(code, 1)
        self.assertIn('name-directory-mismatch', self.codes(report))
        code, report = self.run_check(self.skill(fields='name: Demo\ndescription: Work'))
        self.assertEqual(code, 1)
        self.assertIn('invalid-name', self.codes(report))

    def test_name_length_boundary(self):
        for length, expected in [(64, 0), (65, 1)]:
            with self.subTest(length=length):
                name = 'a' * length
                path = self.skill(name, fields=f'name: {name}\ndescription: Work')
                code, report = self.run_check(path)
                self.assertEqual(code, expected, report)
                self.assertEqual('invalid-name' in self.codes(report), length == 65)

    def test_indented_comments_do_not_make_plain_field_multiline(self):
        path = self.skill(fields='name: demo\n  # Comment about the name\ndescription: Work\n  # Another comment')
        code, report = self.run_check(path)
        self.assertEqual((code, report['findings']), (0, []))

    def test_real_plain_continuation_after_comment_remains_unsupported(self):
        path = self.skill(fields='name: demo\n  # Comment\n\n  actual continuation\ndescription: Work')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertTrue(any(x['code'] == 'unsupported-scalar' and x['line'] == 2
                            for x in report['findings']), report)

    def test_distinct_duplicate_names(self):
        first = self.skill('one/demo')
        second = self.skill('two/demo')
        code, report = self.run_check(first, second)
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(report), ['duplicate-name'])
        self.assertEqual(report['counts']['canonical_skills'], 2)

    def adapter_pair(self, body=None, fields='name: demo\ndescription: Useful work'):
        canonical = self.skill('canonical/demo', body='[resource](resource.md#exists)\n')
        self.write('canonical/demo/resource.md', '# Exists\n')
        adapter = self.skill('discovery/demo', fields=fields,
                             body=body if body is not None else f'Read `{canonical.as_posix()}` and follow its workflow.\n')
        return adapter, canonical

    def test_explicit_adapter_can_select_both_without_positionals(self):
        adapter, canonical = self.adapter_pair()
        code, report = self.run_check(adapters=[(adapter, canonical)])
        self.assertEqual(code, 0, report)
        self.assertEqual(report['counts']['checked_adapters'], 1)
        self.assertEqual(report['counts']['canonical_skills'], 1)
        self.assertEqual(report['counts']['checked_metadata_fields'], 4)
        self.assertEqual(report['counts']['checked_links'], 1)
        self.assertEqual(report['selected_routes'][0]['canonical'], 'canonical/demo/SKILL.md')

    def test_explicit_adapter_ordinary_link_and_repeated_inputs(self):
        adapter, canonical = self.adapter_pair(body='Read [the skill](../../canonical/demo/SKILL.md).\n')
        code, report = self.run_check(adapter, canonical, canonical,
                                      adapters=[(adapter, canonical), (adapter, canonical)])
        self.assertEqual(code, 0, report)
        self.assertEqual(report['counts']['checked_adapters'], 1)
        self.assertEqual(report['counts']['checked_metadata_fields'], 4)
        self.assertEqual(report['counts']['checked_links'], 2)

    def test_explicit_adapter_requires_body_pointer(self):
        for body in ['No pointer.\n', 'Read `../../wrong/SKILL.md`.\n',
                     '```\nRead `../../canonical/demo/SKILL.md`.\n```\n']:
            with self.subTest(body=body):
                adapter, canonical = self.adapter_pair(body=body)
                code, report = self.run_check(adapters=[(adapter, canonical)])
                self.assertEqual(code, 1)
                self.assertIn('adapter-missing-reference', self.codes(report))

    def test_explicit_adapter_requires_matching_metadata(self):
        for fields in ['name: demo\ndescription: Different work',
                       'name: other\ndescription: Useful work']:
            with self.subTest(fields=fields):
                adapter, canonical = self.adapter_pair(fields=fields)
                code, report = self.run_check(adapters=[(adapter, canonical)])
                self.assertEqual(code, 1)
                self.assertIn('adapter-metadata-mismatch', self.codes(report))

    def test_explicit_adapter_does_not_hide_undeclared_duplicate(self):
        adapter, canonical = self.adapter_pair()
        undeclared = self.skill('undeclared/demo')
        code, report = self.run_check(undeclared, adapters=[(adapter, canonical)])
        self.assertEqual(code, 1)
        self.assertIn('duplicate-name', self.codes(report))

    def test_duplicate_diagnostics_use_distinct_canonical_identity_pairs(self):
        adapter, canonical = self.adapter_pair()
        duplicate = self.skill('duplicate/demo')
        code, report = self.run_check(duplicate, adapters=[(adapter, canonical)])
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(report).count('duplicate-name'), 1)
        self.assertEqual(report['counts']['canonical_skills'], 2)
        third = self.skill('third/demo')
        code, report = self.run_check(duplicate, canonical, third)
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(report).count('duplicate-name'), 2)
        self.assertEqual(report['counts']['canonical_skills'], 3)

    def test_adapter_self_conflict_chain_and_cycle_are_invalid(self):
        adapter, canonical = self.adapter_pair()
        other = self.skill('other/demo')
        for pairs in [[(adapter, adapter)], [(adapter, canonical), (adapter, other)],
                      [(adapter, canonical), (canonical, other)],
                      [(adapter, canonical), (canonical, adapter)]]:
            with self.subTest(pairs=pairs):
                code, report = self.run_check(adapters=pairs)
                self.assertEqual(code, 2, report)
                self.assertIn('invalid-adapter-map', self.codes(report))

    def test_adapter_outside_root_is_not_read(self):
        adapter, canonical = self.adapter_pair()
        boundary = self.root / 'discovery'
        with mock.patch.object(Path, 'read_text', side_effect=AssertionError('Unexpected read')):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = check_skills.main(['--root', str(boundary), '--adapter', str(adapter), str(canonical)])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertIn('invalid-input', self.codes(report))

    def test_adapter_missing_mapping_path_fails(self):
        adapter, canonical = self.adapter_pair()
        code, report = self.run_check(adapters=[(adapter, self.root / 'absent/SKILL.md')])
        self.assertEqual(code, 2)
        self.assertIn('invalid-adapter-map', self.codes(report))

    def test_same_canonical_selected_twice(self):
        path = self.skill()
        code, report = self.run_check(path, 'demo/SKILL.md')
        self.assertEqual(code, 0)
        self.assertEqual(report['counts']['canonical_skills'], 1)
        self.assertEqual(report['counts']['checked_metadata_fields'], 2)

    def directory_alias(self, alias, target):
        if os.name == 'nt':
            result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(alias), str(target)],
                                    capture_output=True, timeout=30)
            if result.returncode:
                self.skipTest('Directory junction unavailable: ' + result.stderr.decode(errors='replace').strip())
        else:
            alias.symlink_to(target, target_is_directory=True)
        self.addCleanup(lambda: os.rmdir(alias) if os.name == 'nt' else alias.unlink())

    def test_alias_counts_once_and_uses_canonical_directory(self):
        path = self.skill(body='[resource](resource.md#exists)\n')
        self.write('demo/resource.md', '# Exists\n')
        alias = self.root / 'discovery-route'
        self.directory_alias(alias, path.parent)
        code, report = self.run_check(path, alias / 'SKILL.md')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['counts']['canonical_skills'], 1)
        self.assertEqual(report['counts']['checked_links'], 1)
        self.assertEqual(report['selected_routes'][1]['canonical'], 'demo/SKILL.md')

    def test_broken_route(self):
        code, report = self.run_check('absent/SKILL.md')
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(report), ['broken-route'])

    def test_broken_directory_alias(self):
        target = self.root / 'target'
        target.mkdir()
        alias = self.root / 'discovery'
        self.directory_alias(alias, target)
        target.rmdir()
        code, report = self.run_check(alias / 'SKILL.md')
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(report), ['broken-route'])

    def test_broken_local_link_and_anchor_with_source_lines(self):
        path = self.skill(body='# Demo\n[missing](absent.md)\n[anchor](resource.md#absent)\n')
        self.write('demo/resource.md', '# Exists\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([(x['source'], x['line'], x['code']) for x in report['findings']],
                         [('demo/SKILL.md', 6, 'missing-target'),
                          ('demo/SKILL.md', 7, 'missing-anchor')])

    def test_repeated_link_lines_ignore_code_and_frontmatter(self):
        path = self.skill(fields='name: demo\ndescription: absent.md',
                          body='```\n[code](absent.md)\n```\n<!-- hidden -->\n[first](absent.md)\n[second](absent.md)\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([x['line'] for x in report['findings']], [9, 10])

    def test_identical_fenced_content_cannot_steal_link_location(self):
        path = self.skill(body='~~~\n[guide](absent.md)\n~~~\n[guide](absent.md)\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([(x['code'], x['line']) for x in report['findings']],
                         [('missing-target', 8)])

    def test_literal_comment_in_two_fences_keeps_the_real_link(self):
        path = self.skill(body='~~~html\n<!--\n~~~\n[guide](absent.md)\n~~~html\n-->\n~~~\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([(x['code'], x['line']) for x in report['findings']],
                         [('missing-target', 8)])

    def test_literal_adapter_path_can_include_hash(self):
        canonical = self.skill('canonical#area/demo')
        adapter = self.skill('discovery/demo', body=f'Read `{canonical.as_posix()}` for the workflow.\n')
        code, report = self.run_check(adapters=[(adapter, canonical)])
        self.assertEqual(code, 0, report)

    def test_optional_prose_locations_preserve_default_output(self):
        text = '---\nname: demo\n---\n<!-- hidden\ncomment -->\n~~~\n[guide](absent.md)\n~~~\n[guide](absent.md)\n'
        positioned = check_skills.check_links.prose(text, with_lines=True)
        self.assertEqual('\n'.join(line for line, _ in positioned), check_skills.check_links.prose(text))
        self.assertIn(('[guide](absent.md)', 9), positioned)

    def test_link_after_multiline_comment_uses_its_original_line(self):
        path = self.skill(body='Prefix <!-- hidden\ncomment -->[guide](absent.md)\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([(x['code'], x['line']) for x in report['findings']],
                         [('missing-target', 6)])

    def test_multiple_links_joined_across_comment_keep_distinct_lines(self):
        path = self.skill(body='~~~\n[guide](absent.md)\n~~~\n[first](absent.md) <!-- hidden\ncomment -->[second](absent.md) [third](other.md)\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([x['line'] for x in report['findings']], [8, 9, 9])

    def test_located_links_preserve_native_extraction_across_link_forms(self):
        text = '[one](absent.md)<!-- hidden\n-->`[ignored](code.md)` [two][target] [shortcut]\n[[wiki]]\n[target]: other.md\n[shortcut]: shortcut.md\n'
        located = check_skills.check_links.links(text, with_lines=True)
        self.assertEqual([(href, wiki) for href, wiki, _ in located],
                         check_skills.check_links.links(text))
        self.assertEqual(located, [('absent.md', False, 1), ('wiki', True, 3),
                                   ('other.md', False, 2), ('shortcut.md', False, 2)])

    def test_reference_link_locations_are_uses_not_definition_or_prose(self):
        path = self.skill(body='absent.md is mentioned here.\n[first][target]\n[second][target]\n\n[target]: absent.md\n')
        code, report = self.run_check(path)
        self.assertEqual(code, 1)
        self.assertEqual([x['line'] for x in report['findings']], [6, 7])

    def test_external_and_unsupported_fragments_unverified_without_content(self):
        secret = 'DO-NOT-OUTPUT-THIS'
        path = self.skill(fields='name: demo\ndescription: ' + secret,
                          body='[web](https://example.invalid/' + secret + ')\n[file](asset.txt#fragment)\n')
        self.write('demo/asset.txt', secret)
        code, report = self.run_check(path)
        self.assertEqual(code, 0)
        self.assertFalse(report['fully_verified'])
        self.assertEqual(report['counts']['unverified'], 2)
        self.assertNotIn(secret, json.dumps(report))

    def test_outside_root_junction_never_read(self):
        path = self.skill('outside/demo')
        boundary = self.root / 'selected-root'
        boundary.mkdir()
        alias = boundary / 'alias'
        self.directory_alias(alias, path.parent)
        with mock.patch.object(Path, 'read_text', side_effect=AssertionError('Outside target read')):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = check_skills.main(['--root', str(boundary), str(alias / 'SKILL.md')])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2)
        self.assertEqual(self.codes(report), ['outside-root'])

    def test_outside_root_link_never_read(self):
        path = self.skill('selected/demo', body='[outside](../../outside.md#secret)\n')
        outside = self.write('outside.md', '# Secret\n')
        original = Path.read_text

        def guarded(target, *args, **kwargs):
            self.assertNotEqual(target, outside)
            return original(target, *args, **kwargs)

        with mock.patch.object(Path, 'read_text', guarded):
            code, report = self.run_check(path, root=self.root / 'selected')
        self.assertEqual(code, 0)
        self.assertEqual(self.codes(report), ['outside-root'])

    def test_invalid_inputs_are_json_and_exit_two(self):
        path = self.skill()
        for paths, root in [((), None), ((path.parent,), None), (('*.md',), None),
                            ((path,), self.root / 'absent'), (('../SKILL.md',), None),
                            ((path,), path)]:
            with self.subTest(paths=paths, root=root):
                code, report = self.run_check(*paths, root=root)
                self.assertEqual(code, 2, report)
                self.assertTrue(report['counts']['input_errors'])

    def test_cli_nonzero_json_and_no_pycache(self):
        path = self.skill(fields='name: demo')
        script = Path(check_skills.__file__)
        for args, expected in [(['--root', str(self.root), str(path)], 1),
                               (['--root', str(self.root)], 2), (['--bogus'], 2)]:
            result = subprocess.run([sys.executable, '-B', str(script), *args],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertTrue(json.loads(result.stdout)['findings'])
        self.assertEqual(path.read_bytes(), self.sources[path])
        self.assertFalse((self.root / 'demo/__pycache__').exists())


if __name__ == '__main__':
    unittest.main()
