#!/usr/bin/env python3
#-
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
"""tools/regression-share.py against a made-up tree: a CHANGELOG.md with two releases and an Unreleased
section, a record, a test CI runs and a lab script, each naming its fix in a line of its own.

What it must do: count the fixes of the window that a CI-run test names, and the lab scripts apart;
write the page and find it current with --check; take a marker naming a pull request newer than the
changelog's as a fix not released yet; and fail when a marker names an older pull request that is no
fix, when a fix has neither a test nor a reason, or when a test is named that no workflow runs.

    python3 tools/test-regression-share.py
"""
import importlib.util
import io
import contextlib
import json
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('regression_share', os.path.join(HERE, 'regression-share.py'))
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

URL = 'https://github.com/AbdelmonemAwad/os-xgs-npu/pull/%d'
# The marker, made up here so that this file names no fix itself.
MARK = 'Regression tests ' + 'for: '
CHANGELOG = '''# Changelog

## Unreleased

### Fixes

- the newest fix, not released yet ([#30](%s))

## 0.2.0 - 2026-11-20

### Fixes

- the second fix, its text
  over two lines ([#20](%s), issue #19)

### Improvements and additions

- not a fix ([#21](%s))

## 0.1.0 - 2026-03-01

### Fixes

- a fix outside the window ([#10](%s))
''' % (URL % 30, URL % 20, URL % 21, URL % 10)

RECORD = {
    'also': {'25': {'date': '2026-11-25', 'title': 'a fix listed under no Fixes heading'}},
    'later': [20],
    'without': {'25': 'needs the coprocessor'},
}

CHECKS = '''jobs:
  syntax:
    steps:
      # tools/test-b.py is named in a comment only
      - name: a
        run: python3 tools/test-a.py
'''


class Share(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='test-regression-share-')
        self.write('CHANGELOG.md', CHANGELOG)
        self.write('tools/regression-fixes.json', json.dumps(RECORD))
        self.write('.github/workflows/checks.yml', CHECKS)
        self.write('.github/workflows/website.yml', 'jobs: {}\n')
        self.write('tools/test-a.py', '"""A test.\n\n' + MARK + '#20, #30\n"""\n')
        self.write('contrib/x/test-lab.sh', '#!/bin/sh\n# ' + MARK + '#10\n')
        os.makedirs(os.path.join(self.root, 'docs'))

    def tearDown(self):
        shutil.rmtree(self.root, True)

    def write(self, path, text):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def run_it(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = rs.main(list(argv), root=self.root)
        return rc, out.getvalue()

    def test_the_share_and_the_page(self):
        rc, out = self.run_it('--write', '--as-of', '2026-12-11')
        self.assertEqual(rc, 0, out)
        # #10 is out of the window; #20 and #30 (Unreleased: the day given) have a CI test; #25 a reason
        self.assertEqual(out.strip(), '2 of 3 fixes released from 2026-06-11 to 2026-12-11 carry a regression '
                                      'test CI runs (66.7 %); 0 more a lab script')
        with open(os.path.join(self.root, 'docs', 'regression-tests.md'), encoding='utf-8') as f:
            page = f.read()
        self.assertTrue(page.startswith('<!-- reviewed: 2026-12-11 -->\n# Regression tests for the fixes'))
        self.assertIn('| [#20](%s) | 2026-11-20 | the second fix, its text over two lines | `tools/test-a.py` | later |'
                      % (URL % 20), page)
        self.assertIn('| [#30](%s) | 2026-12-11 | the newest fix, not released yet | `tools/test-a.py` | with the fix |'
                      % (URL % 30), page)
        self.assertIn('| none: needs the coprocessor |', page)
        self.assertNotIn('#21', page)
        rc, out = self.run_it('--check')
        self.assertEqual(rc, 0, out)

    def test_a_lab_script_counted_apart(self):
        # on 2026-04-01: #10 in the window, with a lab script; #30, unreleased, dated that day
        rc, out = self.run_it('--write', '--as-of', '2026-04-01')
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.strip(), '1 of 2 fixes released from 2025-09-30 to 2026-04-01 carry a regression '
                                      'test CI runs (50.0 %); 1 more a lab script')
        with open(os.path.join(self.root, 'docs', 'regression-tests.md'), encoding='utf-8') as f:
            self.assertIn('| `contrib/x/test-lab.sh` (lab) | with the fix |', f.read())

    def test_check_finds_a_page_out_of_date(self):
        self.run_it('--write', '--as-of', '2026-12-11')
        self.write('tools/test-a.py', '"""A test.\n\n' + MARK + '#20, #30, #25\n"""\n')
        rc, out = self.run_it('--check')
        self.assertEqual(rc, 1)
        self.assertIn('#25 has a test (tools/test-a.py) and a reason', out)

    def test_a_marker_naming_no_fix_fails(self):
        self.write('tools/test-a.py', '"""' + MARK + '#20, #30, #21\n"""\n')
        rc, out = self.run_it('--write', '--as-of', '2026-12-11')
        self.assertEqual(rc, 1)
        self.assertIn('tools/test-a.py names #21, which is no fix', out)

    def test_a_fix_not_released_yet_may_be_named(self):
        # #31 is newer than every pull request the changelog links to: merged, in no release yet
        self.write('tools/test-a.py', '"""' + MARK + '#20, #30, #31\n"""\n')
        rc, out = self.run_it('--write', '--as-of', '2026-12-11')
        self.assertEqual(rc, 0, out)
        self.assertIn('2 of 3 fixes', out)
        with open(os.path.join(self.root, 'docs', 'regression-tests.md'), encoding='utf-8') as f:
            self.assertNotIn('#31', f.read())
        # an older number the changelog does not list as a fix is still refused
        self.write('tools/test-a.py', '"""' + MARK + '#20, #30, #15\n"""\n')
        rc, out = self.run_it('--write', '--as-of', '2026-12-11')
        self.assertEqual(rc, 1)
        self.assertIn('tools/test-a.py names #15, which is no fix', out)

    def test_a_fix_with_neither_a_test_nor_a_reason_fails(self):
        self.write('tools/test-a.py', '"""' + MARK + '#20\n"""\n')
        rc, out = self.run_it('--write', '--as-of', '2026-12-11')
        self.assertEqual(rc, 1)
        self.assertIn('#30 (2026-12-11) has no regression test and no reason', out)

    def test_a_test_no_workflow_runs_is_not_counted(self):
        self.write('tools/test-a.py', '"""' + MARK + '#20\n"""\n')
        self.write('tools/test-b.py', '"""' + MARK + '#30\n"""\n')
        rc, out = self.run_it('--write', '--as-of', '2026-12-11')
        self.assertEqual(rc, 1)
        self.assertIn('#30 (2026-12-11): tools/test-b.py names it, and no step', out)


if __name__ == '__main__':
    unittest.main(verbosity=2)
