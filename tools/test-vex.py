#!/usr/bin/env python3
#
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""tools/vex.py on made-up advisories pages, in a tree of their own.

A page's statements are written as OpenVEX: the advisory's name, its description and its day from the
first table; status, justification, components, impact and action from the section's own table, its
Markdown as plain text. --check passes on what was written and fails on a page changed after it, a file
changed by hand, a file missing. Written again unchanged, the version and dates stay; with a statement
changed, the version goes up by one and last_updated is the time of writing. Every way a page can be
wrong - an advisory with no statement, a statement or a section with no row, an unknown row, status or
justification, a not_affected with no impact, an affected with no action, a component that is not a
purl or a CPE, a day that is not one - is said, and nothing is written. And the repository's own page
and file agree.

    python3 tools/test-vex.py
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('vex', os.path.join(HERE, 'vex.py'))
vex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vex)

STATEMENT = """
### Its VEX statement

| field | value |
|---|---|
| status | `not_affected` |
| justification | `vulnerable_code_not_in_execute_path` |
| component | `pkg:generic/demo@1.2.3`, `cpe:2.3:a:demo:demo:1.2.3:*:*:*:*:*:*:*` |
| impact | The *demo* parser is never called: see [the page](other.md) and `demo_parse()`. |
"""

PAGE = """<!-- reviewed: 2026-12-01 -->
# Advisories

| advisory | in short | checked | result |
|---|---|---|---|
| [CVE-2026-11111](#cve-2026-11111) | demo, a parser: an overflow | 2026-12-01 | not reached |

## CVE-2026-11111

What was read.
""" + STATEMENT


def run(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = vex.main(['--root', root] + list(args))
    return rc, out.getvalue()


class Tree(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='test-vex-')
        os.makedirs(os.path.join(self.root, 'docs'))
        self.page(PAGE)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def page(self, text):
        with open(os.path.join(self.root, vex.PAGE), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def out_path(self):
        return os.path.join(self.root, vex.OUT)

    def read(self):
        with open(self.out_path(), encoding='utf-8') as f:
            return f.read()

    def write_raw(self, text):
        with open(self.out_path(), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)


class Written(Tree):
    def test_the_statement_from_the_page(self):
        rc, said = run(self.root, '--now', '2026-12-02T10:00:00Z')
        self.assertEqual(rc, 0, said)
        doc = json.loads(self.read())
        self.assertEqual(doc['@context'], 'https://openvex.dev/ns/v0.2.0')
        self.assertEqual(doc['version'], 1)
        self.assertEqual(doc['timestamp'], '2026-12-02T10:00:00Z')
        self.assertNotIn('last_updated', doc)
        for key in ('@id', 'author'):
            self.assertTrue(doc[key])
        [s] = doc['statements']
        self.assertEqual(s['vulnerability'], {'@id': 'https://www.cve.org/CVERecord?id=CVE-2026-11111',
                                              'name': 'CVE-2026-11111',
                                              'description': 'demo, a parser: an overflow'})
        self.assertEqual(s['timestamp'], '2026-12-01T00:00:00Z')
        self.assertEqual(s['status'], 'not_affected')
        self.assertEqual(s['justification'], 'vulnerable_code_not_in_execute_path')
        self.assertEqual(s['products'], [{'@id': vex.PRODUCT, 'subcomponents': [
            {'@id': 'pkg:generic/demo@1.2.3'}, {'@id': 'cpe:2.3:a:demo:demo:1.2.3:*:*:*:*:*:*:*'}]}])
        # Markdown is written as its plain text
        self.assertEqual(s['impact_statement'], 'The demo parser is never called: see the page and demo_parse().')
        self.assertNotIn('action_statement', s)
        self.assertTrue(s['status_notes'].endswith('/blob/main/docs/advisories.md#cve-2026-11111'), s['status_notes'])

    def test_affected_takes_its_action(self):
        self.page(PAGE.replace('| status | `not_affected` |', '| status | `affected` |')
                  .replace('| justification | `vulnerable_code_not_in_execute_path` |\n', '')
                  .replace('| impact |', '| action | Update to 1.2.4. |\n| impact |'))
        rc, said = run(self.root, '--now', '2026-12-02T10:00:00Z')
        self.assertEqual(rc, 0, said)
        [s] = json.loads(self.read())['statements']
        self.assertEqual((s['status'], s['action_statement']), ('affected', 'Update to 1.2.4.'))
        self.assertNotIn('justification', s)


class Check(Tree):
    def setUp(self):
        super().setUp()
        rc, said = run(self.root, '--now', '2026-12-02T10:00:00Z')
        self.assertEqual(rc, 0, said)

    def test_what_was_written_passes(self):
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 0, said)

    def test_the_page_changed_after_it(self):
        self.page(PAGE.replace('never called', 'never reached'))
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1)
        self.assertIn('does not say what', said)

    def test_an_advisory_added_after_it(self):
        self.page(PAGE.replace(
            '| not reached |\n',
            '| not reached |\n| [CVE-2026-22222](#cve-2026-22222) | demo again | 2026-12-03 | not reached |\n')
            + '\n## CVE-2026-22222\n' + STATEMENT)
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1)
        self.assertIn('does not say what', said)

    def test_the_file_changed_by_hand(self):
        self.write_raw(self.read().replace('"not_affected"', '"affected"'))
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1)
        self.assertIn('does not say what', said)

    def test_the_file_formatted_by_hand(self):
        doc = json.loads(self.read())
        self.write_raw(json.dumps(doc, sort_keys=True))
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1)
        self.assertIn('not as python3 tools/vex.py writes it', said)

    def test_the_file_missing(self):
        os.remove(self.out_path())
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1)
        self.assertIn('is missing', said)

    def test_the_file_not_json(self):
        self.write_raw('{')
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1)
        self.assertIn('is not JSON', said)


class Version(Tree):
    def test_unchanged_keeps_version_and_dates(self):
        run(self.root, '--now', '2026-12-02T10:00:00Z')
        before = self.read()
        rc, said = run(self.root, '--now', '2026-12-09T10:00:00Z')
        self.assertEqual(rc, 0, said)
        self.assertIn('is current', said)
        self.assertEqual(self.read(), before)

    def test_a_statement_changed_moves_the_version(self):
        run(self.root, '--now', '2026-12-02T10:00:00Z')
        self.page(PAGE.replace('never called', 'never reached'))
        rc, said = run(self.root, '--now', '2026-12-09T10:00:00Z')
        self.assertEqual(rc, 0, said)
        doc = json.loads(self.read())
        self.assertEqual((doc['version'], doc['timestamp'], doc['last_updated']),
                         (2, '2026-12-02T10:00:00Z', '2026-12-09T10:00:00Z'))
        self.page(PAGE.replace('never called', 'never run'))
        run(self.root, '--now', '2026-12-10T10:00:00Z')
        doc = json.loads(self.read())
        self.assertEqual((doc['version'], doc['timestamp'], doc['last_updated']),
                         (3, '2026-12-02T10:00:00Z', '2026-12-10T10:00:00Z'))
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 0, said)

    def test_formatting_alone_keeps_the_version(self):
        run(self.root, '--now', '2026-12-02T10:00:00Z')
        before = self.read()
        self.write_raw(json.dumps(json.loads(before), sort_keys=True))
        rc, said = run(self.root, '--now', '2026-12-09T10:00:00Z')
        self.assertEqual(rc, 0, said)
        self.assertEqual(self.read(), before)

    def test_whitespace_alone_keeps_the_version(self):
        run(self.root, '--now', '2026-12-02T10:00:00Z')
        before = self.read()
        self.write_raw(before.replace('  "version"', '    "version"'))
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1, said)
        rc, said = run(self.root, '--now', '2026-12-09T10:00:00Z')
        self.assertEqual(rc, 0, said)
        self.assertEqual(self.read(), before)

    def test_a_document_field_changed_moves_the_version(self):
        run(self.root, '--now', '2026-12-02T10:00:00Z')
        self.write_raw(self.read().replace(vex.AUTHOR, 'someone else'))
        rc, said = run(self.root, '--check')
        self.assertEqual(rc, 1, said)
        run(self.root, '--now', '2026-12-09T10:00:00Z')
        doc = json.loads(self.read())
        self.assertEqual((doc['author'], doc['version'], doc['last_updated']),
                         (vex.AUTHOR, 2, '2026-12-09T10:00:00Z'))

    def test_now_must_be_a_time(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as stop:
                run(self.root, '--now', '2026-12-02')
        self.assertEqual(stop.exception.code, 2)


class Refused(Tree):
    """Each wrong page is said, and nothing is written."""

    def refused(self, text, words):
        self.page(text)
        rc, said = run(self.root, '--now', '2026-12-02T10:00:00Z')
        self.assertEqual(rc, 1, said)
        self.assertIn(words, said)
        self.assertFalse(os.path.exists(self.out_path()), 'written although the page is wrong')

    def test_no_first_table(self):
        self.refused(PAGE.replace('| advisory | in short |', '| name | in short |'), 'no table headed')

    def test_an_advisory_without_a_section(self):
        self.refused(PAGE.replace('## CVE-2026-11111', '## Something else'), 'has no section')

    def test_a_section_without_a_statement(self):
        self.refused(PAGE.replace('### Its VEX statement', '### Notes'), 'VEX statement" heading')

    def test_a_statement_without_a_row(self):
        self.refused(PAGE + '\n## CVE-2026-33333\n' + STATEMENT, 'has a VEX statement and no row')

    def test_a_section_without_a_row(self):
        self.refused(PAGE + '\n## CVE-2026-33333\n\nWhat was read.\n', 'every section of the page is an advisory')

    def test_a_statement_without_its_table(self):
        self.refused(PAGE.replace('| field | value |', '| key | value |'), 'no | field | value | table')

    def test_an_unknown_row(self):
        self.refused(PAGE.replace('| impact |', '| severity | high |\n| impact |'), 'has a row "severity"')

    def test_a_row_twice(self):
        self.refused(PAGE.replace('| impact |', '| status | `fixed` |\n| impact |'), 'twice')

    def test_an_unknown_status(self):
        self.refused(PAGE.replace('`not_affected`', '`safe`'), 'the status of CVE-2026-11111 is "safe"')

    def test_an_unknown_justification(self):
        self.refused(PAGE.replace('`vulnerable_code_not_in_execute_path`', '`unreachable`'),
                     'the justification of CVE-2026-11111 is "unreachable"')

    def test_a_justification_on_another_status(self):
        self.refused(PAGE.replace('`not_affected`', '`fixed`'), 'only not_affected takes')

    def test_not_affected_without_impact(self):
        self.refused(PAGE.replace('| impact | The *demo* parser is never called: see [the page](other.md) and '
                                  '`demo_parse()`. |\n', ''), 'says no impact')

    def test_affected_without_action(self):
        self.refused(PAGE.replace('`not_affected`', '`affected`')
                     .replace('| justification | `vulnerable_code_not_in_execute_path` |\n', ''), 'says no action')

    def test_no_component(self):
        self.refused(PAGE.replace('| component | `pkg:generic/demo@1.2.3`, `cpe:2.3:a:demo:demo:1.2.3:*:*:*:*:*:*:*` |\n',
                                  ''), 'names no component')

    def test_a_component_that_is_neither(self):
        self.refused(PAGE.replace('`pkg:generic/demo@1.2.3`', 'demo 1.2.3'), 'neither a purl')

    def test_a_day_that_is_not_one(self):
        self.refused(PAGE.replace('| 2026-12-01 |', '| last week |'), 'not a day')

    def test_a_day_that_does_not_exist(self):
        self.refused(PAGE.replace('| 2026-12-01 |', '| 2026-02-30 |'), 'does not exist')

    def test_an_advisory_listed_twice(self):
        row = '| [CVE-2026-11111](#cve-2026-11111) | demo, a parser: an overflow | 2026-12-01 | not reached |\n'
        self.refused(PAGE.replace(row, row + row), 'more than once')


class Repository(unittest.TestCase):
    def test_the_page_and_the_file_agree(self):
        root = os.path.dirname(HERE)
        rc, said = run(root, '--check')
        self.assertEqual(rc, 0, said)
        with open(os.path.join(root, vex.OUT), encoding='utf-8') as f:
            doc = json.load(f)
        self.assertTrue(doc['statements'])
        for s in doc['statements']:
            self.assertIn(s['status'], vex.STATUSES)


if __name__ == '__main__':
    unittest.main(verbosity=2)
