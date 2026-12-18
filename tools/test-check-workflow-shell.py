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
"""tools/check-workflow-shell.py on made-up workflows: a shell step that parses, ${{ }} expressions in
it, passes; a step another shell runs is not read; the step upstream.yml had until 2026-12-08 - an
apostrophe in ${x:-word} inside double quotes - fails, named; a workflow with no shell step fails.

    python3 tools/test-check-workflow-shell.py
"""

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cws', os.path.join(HERE, 'check-workflow-shell.py'))
cws = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cws)

GOOD = '''on: push
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - name: Reads
        env:
          LATEST: ${{ steps.compare.outputs.latest }}
        run: |
          set -u
          old=$(python3 -c "print('x')")
          if [ -z "${old}" ]; then
            echo "no commit for ${old:-the kernel compat.json records} or ${LATEST}"
          fi
          echo "${{ github.token }}" > /dev/null
      - name: Not bash
        shell: python
        run: |
          print("it's python, and if: is not bash")
'''

BAD = '''on: push
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - name: Read the new kernel's sources against the drivers
        run: |
          if [ -z "${old_full}" ]; then
            echo "no commit in opnsense/src for ${old:-compat.json's kernel} or for the tag ${LATEST}"
            exit 0
          fi
'''

NONE = '''on: push
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
'''


class Checked(unittest.TestCase):

    def run_on(self, text):
        with tempfile.TemporaryDirectory(prefix='check-workflow-shell-test-') as d:
            path = os.path.join(d, 'made-up.yml')
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cws.main([path])
        return rc, out.getvalue()

    def test_a_step_that_parses_passes_and_another_shell_is_not_read(self):
        rc, out = self.run_on(GOOD)
        self.assertEqual(rc, 0, out)
        self.assertIn('1 shell steps read, 0 do not parse', out)

    def test_the_apostrophe_upstream_yml_had_fails_and_is_named(self):
        rc, out = self.run_on(BAD)
        self.assertEqual(rc, 1, out)
        self.assertIn('made-up.yml, job check, "Read the new kernel\'s sources against the drivers": ', out)
        self.assertIn('1 shell steps read, 1 do not parse', out)

    def test_no_shell_step_at_all_fails(self):
        rc, out = self.run_on(NONE)
        self.assertEqual(rc, 1, out)
        self.assertIn('no shell step read', out)

    def test_every_workflow_here_parses(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cws.main([])
        self.assertEqual(rc, 0, out.getvalue())


if __name__ == '__main__':
    unittest.main(verbosity=2)
