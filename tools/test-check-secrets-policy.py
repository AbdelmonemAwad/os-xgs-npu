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
"""tools/check-secrets-policy.py on made-up trees: a workflow that takes the page's one secret through
env: passes, and a comment that names another is not a use; a secret the page does not name, one it
names outside the table, a row no workflow uses, a secret written into a run: script or set in a job's
or a workflow's env:, secrets: inherit, secrets[...], the whole secrets context, a workflow with no
permissions: at its top and a Worker secret set under website/ that the page does not name each fail,
named; no workflow, or no row in the table, fails; and this repository passes.

    python3 tools/test-check-secrets-policy.py
"""

import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('csp', os.path.join(HERE, 'check-secrets-policy.py'))
csp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(csp)

PAGE = '''<!-- reviewed: 2026-12-11 -->
# Secrets

## This repository's secrets

| secret | what it is for |
|---|---|
| `MADE_UP_TOKEN` | starts a made-up workflow |

The token GitHub makes for each job, `GITHUB_TOKEN`, is not stored.

## Held elsewhere

| secret | where |
|---|---|
| `WORKER_SECRET` | a Worker |
'''

GOOD = '''on: push
permissions:
  contents: read
jobs:
  start:
    runs-on: ubuntu-latest
    steps:
      # secrets.NOT_A_USE is only named in a comment
      - name: Start it
        env:
          GH_TOKEN: ${{ secrets.MADE_UP_TOKEN }}
        run: |
          [ -n "${GH_TOKEN}" ] || exit 0
          echo started
'''

UNLISTED = GOOD.replace('secrets.MADE_UP_TOKEN', 'secrets.ANOTHER_TOKEN')

IN_RUN = '''on: push
permissions:
  contents: read
jobs:
  start:
    runs-on: ubuntu-latest
    steps:
      - name: Start it
        run: gh workflow run x.yml --token "${{ secrets.MADE_UP_TOKEN }}"
'''

INHERIT = '''on: push
permissions:
  contents: read
jobs:
  start:
    uses: ./.github/workflows/other.yml
    secrets: inherit
  also:
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ secrets.MADE_UP_TOKEN }}
        run: echo started
'''

DYNAMIC = '''on: push
permissions:
  contents: read
jobs:
  start:
    runs-on: ubuntu-latest
    steps:
      - env:
          GH_TOKEN: ${{ secrets.MADE_UP_TOKEN }}
          OTHER: ${{ secrets[format('{0}_TOKEN', 'X')] }}
        run: echo started
'''

NO_PERMISSIONS = GOOD.replace('permissions:\n  contents: read\n', '')

# GITHUB_TOKEN is named in the section's prose and in no row; WORKER_SECRET only in another section.
ONLY_MENTIONED = GOOD.replace('secrets.MADE_UP_TOKEN', 'secrets.WORKER_SECRET')

WHOLE_CONTEXT = GOOD.replace('          echo started\n',
                             '          echo started\n'
                             '      - env:\n'
                             '          ALL: ${{ toJSON(secrets) }}\n'
                             '        run: echo all\n')

JOB_ENV = '''on: push
permissions:
  contents: read
jobs:
  start:
    runs-on: ubuntu-latest
    env:
      GH_TOKEN: ${{ secrets.MADE_UP_TOKEN }}
    steps:
      - run: echo started
'''

WORKFLOW_ENV = JOB_ENV.replace('jobs:\n', 'env:\n  GH_TOKEN: ${{ secrets.MADE_UP_TOKEN }}\njobs:\n').replace(
    '    env:\n      GH_TOKEN: ${{ secrets.MADE_UP_TOKEN }}\n', '')


class Checked(unittest.TestCase):

    def run_on(self, workflows, page=PAGE, files=None):
        with tempfile.TemporaryDirectory(prefix='check-secrets-policy-test-') as root:
            os.makedirs(os.path.join(root, '.github', 'workflows'))
            for name, text in workflows.items():
                with open(os.path.join(root, '.github', 'workflows', name), 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(text)
            if page is not None:
                os.makedirs(os.path.join(root, 'docs'))
                with open(os.path.join(root, 'docs', 'secrets.md'), 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(page)
            for name, text in (files or {}).items():
                path = os.path.join(root, name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = csp.main([root])
        return rc, out.getvalue()

    def test_a_secret_through_env_passes_and_a_comment_is_not_a_use(self):
        rc, out = self.run_on({'start.yml': GOOD})
        self.assertEqual(rc, 0, out)
        self.assertIn('1 workflows read, 1 secrets they use, 1 rows in the table, 0 refused', out)

    def test_a_secret_the_page_does_not_name_fails(self):
        rc, out = self.run_on({'start.yml': GOOD, 'other.yml': UNLISTED})
        self.assertEqual(rc, 1, out)
        self.assertIn('other.yml: secrets.ANOTHER_TOKEN is not in', out)

    def test_a_row_no_workflow_uses_fails(self):
        rc, out = self.run_on({'start.yml': UNLISTED.replace('ANOTHER_TOKEN', 'GITHUB_TOKEN')})
        self.assertEqual(rc, 1, out)
        self.assertIn('MADE_UP_TOKEN is in the table, and no workflow uses it', out)
        self.assertNotIn('secrets.GITHUB_TOKEN is not in', out)

    def test_a_name_outside_the_table_fails(self):
        rc, out = self.run_on({'start.yml': GOOD, 'other.yml': ONLY_MENTIONED})
        self.assertEqual(rc, 1, out)
        self.assertIn('other.yml: secrets.WORKER_SECRET is not in the table', out)

    def test_the_whole_secrets_context_fails(self):
        rc, out = self.run_on({'start.yml': WHOLE_CONTEXT})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml:16: the whole secrets context', out)

    def test_a_secret_in_a_job_or_workflow_env_fails(self):
        rc, out = self.run_on({'start.yml': JOB_ENV})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml, job start: a secret in the env: of the whole job', out)
        rc, out = self.run_on({'start.yml': WORKFLOW_ENV})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml: a secret in the env: of the whole workflow', out)

    def test_a_secret_in_a_run_script_fails(self):
        rc, out = self.run_on({'start.yml': IN_RUN})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml, job start, "Start it": a secret written into its run: script', out)

    def test_secrets_inherit_fails(self):
        rc, out = self.run_on({'start.yml': INHERIT})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml, job start: secrets: inherit', out)

    def test_secrets_by_expression_fails(self):
        rc, out = self.run_on({'start.yml': DYNAMIC})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml:10: secrets[...]', out)

    def test_no_permissions_at_the_top_fails(self):
        rc, out = self.run_on({'start.yml': NO_PERMISSIONS})
        self.assertEqual(rc, 1, out)
        self.assertIn('start.yml: no permissions: at its top', out)

    def test_a_worker_secret_the_page_does_not_name_fails(self):
        named = {'website/README.md': 'npx wrangler secret put WORKER_SECRET\n'}
        rc, out = self.run_on({'start.yml': GOOD}, files=named)
        self.assertEqual(rc, 0, out)
        unnamed = {'relay/README.md': 'npx wrangler secret put RELAY_KEY < key.pem\n'}
        rc, out = self.run_on({'start.yml': GOOD}, files=unnamed)
        self.assertEqual(rc, 1, out)
        self.assertIn('relay/README.md: the Worker secret RELAY_KEY is not named in', out)

    def test_no_workflow_or_no_row_fails(self):
        rc, out = self.run_on({})
        self.assertEqual(rc, 1, out)
        self.assertIn('no workflow read', out)
        rc, out = self.run_on({'start.yml': GOOD}, page=PAGE.replace('| `MADE_UP_TOKEN` |', '| MADE_UP_TOKEN |'))
        self.assertEqual(rc, 1, out)
        self.assertIn('no row read in the table', out)
        rc, out = self.run_on({'start.yml': GOOD}, page=None)
        self.assertEqual(rc, 1, out)
        self.assertIn('is not there', out)

    def test_this_repository_passes(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = csp.main([])
        self.assertEqual(rc, 0, out.getvalue())


if __name__ == '__main__':
    unittest.main(verbosity=2)
