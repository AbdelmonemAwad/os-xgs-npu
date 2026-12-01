#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""tools/behaviour/run.py against a made-up plugin and a stand-in for ssh, no appliance: each test sent as
`env ... sh -s`, a line csh reads, in the order state, test, restore; restore sent after a test that
failed, could not measure or ran out of time, and not after one the box lacks what it needs for; a
config.xml left changed found, and one put back not; a test whose header lacks a field refused before
anything is sent; a box that cannot be reached; --only, --check, --local, --json and --log; the exit
codes; and tools/behaviour/template.sh passing as it is.

    python3 tools/test-behaviour.py
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, 'behaviour', 'run.py')
TEMPLATE = os.path.join(HERE, 'behaviour', 'template.sh')

# Stands in for ssh: notes the box, the remote line and the step, then runs the line with sh here, the
# test's text on standard input as ssh would pass it. The box "unreachable" is ssh failing to connect.
FAKE_SSH = '''
import os, re, subprocess, sys
box, remote = sys.argv[-2], sys.argv[-1]
data = sys.stdin.buffer.read()
step = re.search(r'STEP=(\\w+)', remote)
name = re.search(r'BEHAVIOUR=(\\S+)', remote)
with open(os.environ['FAKE_SSH_LOG'], 'a') as f:
    f.write('%s\\t%s\\t%s\\t%s\\n' % (box, name.group(1) if name else '-', step.group(1) if step else 'look', remote))
if box == 'unreachable':
    sys.stderr.write('ssh: connect to host unreachable port 22: No route to host\\n')
    sys.exit(255)
sys.exit(subprocess.run(['sh', '-c', remote], input=data).returncode)
'''


def test_file(name, state='echo "have: everything"', test='echo "measured: 10:5"',
              restore='echo "nothing to put back"', head=None):
    if head is None:
        head = ('# behaviour: %s\n# needs:     nothing\n# restore:   nothing to put back\n' % name)
    return ('#!/bin/sh\n#-\n# SPDX-License-Identifier: BSD-2-Clause\n#\n' + head + '\n'
            'case ${STEP:-} in\nstate)\n%s\n\t;;\ntest)\n%s\n\t;;\nrestore)\n%s\n\t;;\nesac\n'
            % (textwrap.indent(state, '\t'), textwrap.indent(test, '\t'), textwrap.indent(restore, '\t')))


TESTS = {
    'a-pass': test_file('a-pass', test='echo "counted: 10:5"'),
    'b-differs': test_file('b-differs', test='echo "counted the other way: 5:10"\nexit 1'),
    'c-skip': test_file('c-skip', state='echo "no ipfw on this box"\nexit 2'),
    'd-restore-fails': test_file('d-restore-fails', restore='echo "the rule would not go"\nexit 1'),
    'e-leaves-config': test_file('e-leaves-config', test='echo "<changed/>" >> "$BOX_ROOT/config.xml"'),
    'f-timeout': test_file('f-timeout', test='sleep 30', restore='touch "$BOX_ROOT/f-restored"'),
    'g-bad-header': test_file('g-bad-header', head='# behaviour: no restore line\n# needs: nothing\n'),
    'h-error': test_file('h-error', test='echo "could not start the jail"\nexit 3'),
    'i-put-back': test_file('i-put-back',
                            state='cp "$BOX_ROOT/config.xml" "$BOX_ROOT/kept.xml"',
                            test='echo "<changed/>" >> "$BOX_ROOT/config.xml"\necho "measured: 3:3"',
                            restore='mv -f "$BOX_ROOT/kept.xml" "$BOX_ROOT/config.xml"'),
}


class Runner(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.tree = os.path.join(self.tmp, 'plugin')
        os.makedirs(os.path.join(self.tree, 'tests', 'behaviour'))
        with open(os.path.join(self.tree, 'Makefile'), 'w') as f:
            f.write('PLUGIN_NAME=\t\tsample\nPLUGIN_VERSION=\t\t1.0\n')
        for name, text in TESTS.items():
            with open(os.path.join(self.tree, 'tests', 'behaviour', name + '.sh'), 'w', newline='\n') as f:
                f.write(text)
        shutil.copy(TEMPLATE, os.path.join(self.tree, 'tests', 'behaviour', 'template.sh'))
        self.box = os.path.join(self.tmp, 'box')
        os.makedirs(self.box)
        self.conf = os.path.join(self.box, 'config.xml')
        with open(self.conf, 'w') as f:
            f.write('<opnsense/>\n')
        self.fake = os.path.join(self.tmp, 'fake_ssh.py')
        with open(self.fake, 'w') as f:
            f.write(FAKE_SSH)
        self.log = os.path.join(self.tmp, 'ssh.log')
        open(self.log, 'w').close()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, *args, box='appliance', tree=None):
        env = dict(os.environ, FAKE_SSH_LOG=self.log, BOX_ROOT=self.box)
        cmd = [sys.executable, RUN, tree or self.tree]
        if box:
            cmd.append(box)
        cmd += ['--ssh', '%s %s' % (shlex.quote(sys.executable), shlex.quote(self.fake)), '--conf', self.conf]
        cmd += list(args)
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=120)
        return p.returncode, p.stdout.decode('utf-8', 'replace')

    def calls(self):
        with open(self.log) as f:
            return [line.rstrip('\n').split('\t') for line in f if line.strip()]

    def steps_of(self, name):
        return [c[2] for c in self.calls() if c[1] == name]

    @staticmethod
    def split(out):
        lines, _, rest = out.partition('\n{')
        return lines.splitlines(), json.loads('{' + rest)

    def test_every_test_in_order(self):
        started = time.monotonic()
        rc, out = self.run_it('--timeout', '3')
        took = time.monotonic() - started
        self.assertEqual(rc, 1, out)
        lines, summary = self.split(out)
        by = {t['name']: t for t in summary['tests']}
        want = {'a-pass': ('PASS', None), 'b-differs': ('FAIL', 'differs'), 'c-skip': ('SKIP', 'needs'),
                'd-restore-fails': ('FAIL', 'restore'), 'e-leaves-config': ('FAIL', 'config'),
                'f-timeout': ('FAIL', 'timeout'), 'g-bad-header': ('FAIL', 'header'),
                'h-error': ('FAIL', 'error'), 'i-put-back': ('PASS', None), 'template': ('PASS', None)}
        self.assertEqual({k: (v['status'], v['why']) for k, v in by.items()}, want)
        self.assertEqual((summary['plugin'], summary['box']), ('os-sample', 'appliance'))
        self.assertEqual((summary['passed'], summary['failed'], summary['skipped']), (3, 6, 1))
        # one line a test, in the tests' order, its last line or why
        self.assertEqual(len(lines), len(want), out)
        self.assertEqual(lines[0], 'PASS  os-sample/a-pass: counted: 10:5')
        self.assertIn('FAIL  os-sample/b-differs: counted the other way: 5:10', lines)
        self.assertIn('SKIP  os-sample/c-skip: no ipfw on this box', lines)
        self.assertIn('PASS  os-sample/template: measured: nothing - a template', lines)
        self.assertIn('restore: exit 1 - the rule would not go', by['d-restore-fails']['detail'])
        self.assertIn('test: exit 3 - could not start the jail', by['h-error']['detail'])
        self.assertIn('no "# restore:" line', by['g-bad-header']['detail'])
        self.assertIs(by['e-leaves-config']['config_same'], False)
        self.assertIs(by['i-put-back']['config_same'], True)
        self.assertEqual(by['i-put-back']['detail'], 'measured: 3:3')
        # state -> test -> restore, restore after a failure and a timeout; nothing after a skip; a bad
        # header never sent at all
        for name in ('a-pass', 'b-differs', 'd-restore-fails', 'e-leaves-config', 'f-timeout', 'h-error',
                     'i-put-back', 'template'):
            self.assertEqual(self.steps_of(name), ['state', 'test', 'restore'], name)
        self.assertEqual(self.steps_of('c-skip'), ['state'])
        self.assertEqual(self.steps_of('g-bad-header'), [])
        self.assertTrue(os.path.exists(os.path.join(self.box, 'f-restored')))
        self.assertLess(took, 25, 'the timed-out test was not cut at --timeout')
        # every remote line is one a csh reads as it is: env, plain words, sh -s
        for box, _, _, remote in self.calls():
            self.assertEqual(box, 'appliance')
            self.assertRegex(remote, r'^env( [A-Z]+=[A-Za-z0-9_./-]+)+ sh -s$')
        # the box read before state and after restore: config.xml, the OPNsense version, the plugin
        self.assertEqual(sorted(by['a-pass']['box']), ['conf', 'opnsense', 'plugin'])
        self.assertEqual(by['a-pass']['box']['plugin'], 'not installed')
        self.assertEqual(sum(1 for c in self.calls() if c[2] == 'look'), 2 * 8 + 1)

    def test_only_and_exit_codes(self):
        self.assertEqual(self.run_it('--only', 'a-pass')[0], 0)
        self.assertEqual(self.run_it('--only', 'c-skip')[0], 3)
        self.assertEqual(self.run_it('--only', 'a-pass', '--only', 'c-skip')[0], 3)
        self.assertEqual(self.run_it('--only', 'b-differs', '--only', 'a-pass')[0], 1)
        rc, out = self.run_it('--only', 'no-such')
        self.assertEqual(rc, 2)
        self.assertIn('no such test: no-such', out)
        self.assertEqual(self.run_it(box=None)[0], 2)

    def test_unreachable_box(self):
        rc, out = self.run_it('--only', 'a-pass', box='unreachable')
        self.assertEqual(rc, 1)
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((t['status'], t['why']), ('FAIL', 'error'))
        self.assertIn('state: exit 255, the box not reached', t['detail'])
        self.assertEqual(t['box'], {})

    def test_check(self):
        rc, out = self.run_it('--check', box=None)
        self.assertEqual(rc, 1, out)
        self.assertIn('BAD   tests/behaviour/g-bad-header.sh: its header has no "# restore:" line', out)
        self.assertIn('ok    tests/behaviour/a-pass.sh: a-pass', out)
        self.assertEqual(self.calls(), [])
        good = os.path.join(self.tmp, 'good')
        os.makedirs(os.path.join(good, 'tests', 'behaviour'))
        shutil.copy(TEMPLATE, os.path.join(good, 'tests', 'behaviour', 'template.sh'))
        self.assertEqual(self.run_it('--check', box=None, tree=good)[0], 0)
        broken = os.path.join(good, 'tests', 'behaviour', 'Broken_Name.sh')
        with open(broken, 'w', newline='\n') as f:
            f.write(TESTS['a-pass'].replace('restore)', 'restore'))
        rc, out = self.run_it('--check', box=None, tree=good)
        self.assertEqual(rc, 1, out)
        self.assertIn('lower-case letters', out)
        self.assertIn('no restore) case', out)
        self.assertIn('sh -n:', out)
        empty = os.path.join(self.tmp, 'empty')
        os.makedirs(empty)
        self.assertEqual(self.run_it('--check', box=None, tree=empty)[0], 0)
        self.assertEqual(self.run_it(tree=empty)[0], 0)

    def test_local_json_and_log(self):
        out_json = os.path.join(self.tmp, 'summary.json')
        logs = os.path.join(self.tmp, 'logs')
        rc, out = self.run_it('--only', 'a-pass', '--local', '--json', out_json, '--log', logs, box='here')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.calls(), [], 'a --local run went through ssh')
        with open(out_json) as f:
            summary = json.load(f)
        self.assertEqual(summary, self.split(out)[1])
        self.assertEqual(summary['box'], 'here')
        self.assertTrue(re.match(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$', summary['finished']))
        self.assertEqual(sorted(os.listdir(logs)),
                         ['os-sample-a-pass-restore.txt', 'os-sample-a-pass-state.txt', 'os-sample-a-pass-test.txt'])
        with open(os.path.join(logs, 'os-sample-a-pass-test.txt')) as f:
            self.assertEqual(f.read(), 'counted: 10:5\n')


if __name__ == '__main__':
    unittest.main(verbosity=2)
