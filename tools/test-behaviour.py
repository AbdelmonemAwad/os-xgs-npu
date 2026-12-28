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
"""tools/behaviour/run.py against a made-up plugin, a stand-in for ssh and stand-ins for the FreeBSD commands
the runner reads a box with, no appliance: each step sent as `env ... lockf ... timeout ... sh -s`, a line
csh reads, in the order state, test, restore; restore sent after a test that failed, could not measure or
was cut at --timeout, and not after one the box lacks what it needs for; restore held back until a test
whose ssh was cut has ended on the box; config.xml kept before state and read after restore, one left
changed failed and put back, one put back by the test passed; the backups put back without a failure; an
interface or a jail a test left behind found; a box not read before (nothing sent) or after; a test whose
header lacks a field refused before anything is sent; nothing in a test reading the rest of it as its
input; --only, --check, --local, --json and --log; the exit codes; and tools/behaviour/template.sh passing
as it is.

    python3 tools/test-behaviour.py

Regression tests for: #1423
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

# Stands in for ssh: notes the box, the test, the step or the runner's own job and the remote line, then
# runs the line with sh here, the test's text on standard input as ssh would pass it. The line runs as it
# would on the box: in a session of its own, which a kill of this ssh does not reach. The box
# "unreachable", or any box once $BOX_ROOT/gone is there, is ssh failing to connect; on the box "drops"
# the session of a test step is cut half a second in, the step going on there with its output lost.
FAKE_SSH = '''
import os, re, subprocess, sys, time
box, remote = sys.argv[-2], sys.argv[-1]
data = sys.stdin.buffer.read()
step = re.search(r'\\bSTEP=(\\S+)', remote)
job = re.search(r'\\bJOB=(\\S+)', remote)
name = re.search(r'\\bBEHAVIOUR=(\\S+)', remote)
with open(os.environ['FAKE_SSH_LOG'], 'a') as f:
    f.write('%s\\t%s\\t%s\\t%s\\n' % (box, name.group(1) if name else '-',
                                    step.group(1) if step else job.group(1) if job else '-', remote))
if box == 'unreachable' or os.path.exists(os.path.join(os.environ['BOX_ROOT'], 'gone')):
    sys.stderr.write('ssh: connect to host %s port 22: No route to host\\n' % box)
    sys.exit(255)
drop = box == 'drops' and step is not None and step.group(1) == 'test'
out = subprocess.DEVNULL if drop else subprocess.PIPE
p = subprocess.Popen(['sh', '-c', remote], stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT,
                     start_new_session=True)
p.stdin.write(data)
p.stdin.close()
if drop:
    time.sleep(0.5)
    sys.stderr.write('Connection to drops closed by remote host.\\n')
    sys.exit(255)
sys.stdout.buffer.write(p.stdout.read())
sys.exit(p.wait())
'''

# Stands in for FreeBSD's lockf(1) where there is none: -k, -s, -n and -w taken and left, -t its wait,
# then the file, held with flock(2) while the command runs; 75 when the wait runs out.
FAKE_LOCKF = '''
import fcntl, os, subprocess, sys, time
args = sys.argv[1:]
wait = None
while args and args[0].startswith('-'):
    a = args.pop(0)
    if a == '-t':
        wait = float(args.pop(0))
fd = os.open(args.pop(0), os.O_RDWR | os.O_CREAT, 0o600)
until = None if wait is None else time.monotonic() + wait
while True:
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        break
    except BlockingIOError:
        if until is not None and time.monotonic() >= until:
            sys.stderr.write('lockf: already locked\\n')
            sys.exit(75)
        time.sleep(0.05)
sys.exit(subprocess.call(args))
'''

# Stands in for a command the runner reads a box with: prints the file named after the command and its
# words under $BOX_ROOT/runtime, and fails when there is none.
FAKE_READ = '''#!/bin/sh
f="$BOX_ROOT/runtime/$(basename "$0")${*:+ $*}"
[ -f "$f" ] || exit 1
cat "$f"
'''
READS = ('pfctl', 'kldstat', 'ifconfig', 'jls', 'ps', 'ipfw', 'dnctl')
RUNTIME = {
    'pfctl -sr': 'pass in all\nblock in all\n',
    'pfctl -sn': '',
    'pfctl -sA': '',
    'pfctl -sT': 'bogons\nvirusprot\n',
    'kldstat': 'Id Refs Address                Size Name\n 1   20 0xffffffff80200000  1f3c6c8 kernel\n'
               ' 2    1 0xffffffff82200000    5d8b8 pf.ko\n',
    'ifconfig -l': 'em0 lo0\n',
    'jls name': '',
    'ps -A -o ppid= -o comm=': '    0 kernel\n    1 cron\n    1 sshd\n  512 sh\n',
    'ps -A -o ppid= -o etimes= -o comm=': '    0 90000 kernel\n    1 86400 cron\n    1 86400 sshd\n  512 3 sh\n',
}
PS = 'ps -A -o ppid= -o comm='
PS_AGE = 'ps -A -o ppid= -o etimes= -o comm='


def processes(*procs):
    """The two ps answers for (ppid, seconds running, name), as a test writes them on the fake box."""
    plain = ''.join('%5d %s\n' % (ppid, name) for ppid, _, name in procs)
    aged = ''.join('%5d %d %s\n' % (ppid, age, name) for ppid, age, name in procs)
    return ('printf %%s %s > "$BOX_ROOT/runtime/%s"\nprintf %%s %s > "$BOX_ROOT/runtime/%s"'
            % (shlex.quote(plain), PS, shlex.quote(aged), PS_AGE))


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
    'j-backups': test_file('j-backups', test='rm "$BOX_ROOT/backup/config-1.xml"\n'
                                             'echo "<saved/>" > "$BOX_ROOT/backup/config-3.xml"\n'
                                             'echo "measured: 2:2"'),
    'k-leftover': test_file('k-leftover', test='echo "em0 epair0a lo0" > "$BOX_ROOT/runtime/ifconfig -l"\n'
                                               'echo "bt_quota_c" > "$BOX_ROOT/runtime/jls name"\n'
                                               'echo "measured: 4:4"'),
    # A command that reads its standard input: given the rest of the script, it would take it whole. sh
    # reads a script from a pipe a block at a time, so the file is made longer than a block.
    'm-reads-input': test_file('m-reads-input', test='got=$(cat)\necho "read: [${got}]"') +
                     '# more of the script, past what sh reads from a pipe at once\n' * 600,
}


class Runner(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.tree = os.path.join(self.tmp, 'plugin')
        os.makedirs(os.path.join(self.tree, 'tests', 'behaviour'))
        with open(os.path.join(self.tree, 'Makefile'), 'w') as f:
            f.write('PLUGIN_NAME=\t\tsample\nPLUGIN_VERSION=\t\t1.0\n')
        for name, text in TESTS.items():
            self.add_test(name, text)
        shutil.copy(TEMPLATE, os.path.join(self.tree, 'tests', 'behaviour', 'template.sh'))
        self.box = os.path.join(self.tmp, 'box')
        os.makedirs(os.path.join(self.box, 'backup'))
        os.makedirs(os.path.join(self.box, 'runtime'))
        self.conf = os.path.join(self.box, 'config.xml')
        with open(self.conf, 'w') as f:
            f.write('<opnsense/>\n')
        for n in (1, 2):
            with open(os.path.join(self.box, 'backup', 'config-%d.xml' % n), 'w') as f:
                f.write('<opnsense>%d</opnsense>\n' % n)
        for read, text in RUNTIME.items():
            with open(os.path.join(self.box, 'runtime', read), 'w') as f:
                f.write(text)
        self.bin = os.path.join(self.tmp, 'bin')
        os.makedirs(self.bin)
        for cmd in READS:
            self.script(os.path.join(self.bin, cmd), FAKE_READ)
        self.script(os.path.join(self.bin, 'lockf'), '#!%s\n%s' % (sys.executable, FAKE_LOCKF))
        self.fake = os.path.join(self.tmp, 'fake_ssh.py')
        with open(self.fake, 'w') as f:
            f.write(FAKE_SSH)
        self.keep = os.path.join(self.tmp, 'keep')
        self.lock = os.path.join(self.tmp, 'behaviour.lock')
        self.log = os.path.join(self.tmp, 'ssh.log')
        open(self.log, 'w').close()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def script(path, text):
        with open(path, 'w', newline='\n') as f:
            f.write(text)
        os.chmod(path, 0o755)

    def add_test(self, name, text):
        with open(os.path.join(self.tree, 'tests', 'behaviour', name + '.sh'), 'w', newline='\n') as f:
            f.write(text)

    def run_it(self, *args, box='appliance', tree=None):
        env = dict(os.environ, FAKE_SSH_LOG=self.log, BOX_ROOT=self.box,
                   PATH=self.bin + os.pathsep + os.environ.get('PATH', ''))
        cmd = [sys.executable, RUN, tree or self.tree]
        if box:
            cmd.append(box)
        cmd += ['--ssh', '%s %s' % (shlex.quote(sys.executable), shlex.quote(self.fake)), '--conf', self.conf,
                '--keep', self.keep, '--lock', self.lock]
        cmd += list(args)
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=180)
        return p.returncode, p.stdout.decode('utf-8', 'replace')

    def calls(self):
        with open(self.log) as f:
            return [line.rstrip('\n').split('\t') for line in f if line.strip()]

    def steps_of(self, name):
        return [c[2] for c in self.calls() if c[1] == name]

    def read(self, *path):
        with open(os.path.join(self.box, *path)) as f:
            return f.read()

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
                'h-error': ('FAIL', 'error'), 'i-put-back': ('PASS', None), 'j-backups': ('PASS', None),
                'k-leftover': ('FAIL', 'leftover'), 'm-reads-input': ('PASS', None), 'template': ('PASS', None)}
        self.assertEqual({k: (v['status'], v['why']) for k, v in by.items()}, want, out)
        self.assertEqual((summary['plugin'], summary['box']), ('os-sample', 'appliance'))
        self.assertEqual((summary['passed'], summary['failed'], summary['skipped']), (5, 7, 1))
        # one line a test, in the tests' order, its last line or why
        self.assertEqual(len(lines), len(want), out)
        self.assertEqual(lines[0], 'PASS  os-sample/a-pass: counted: 10:5')
        self.assertIn('FAIL  os-sample/b-differs: counted the other way: 5:10', lines)
        self.assertIn('SKIP  os-sample/c-skip: no ipfw on this box', lines)
        self.assertIn('PASS  os-sample/template: measured: nothing - a template', lines)
        self.assertIn('restore: exit 1 - the rule would not go', by['d-restore-fails']['detail'])
        self.assertIn('test: exit 3 - could not start the jail', by['h-error']['detail'])
        self.assertIn('test: cut at --timeout on the box', by['f-timeout']['detail'])
        self.assertIn('no "# restore:" line', by['g-bad-header']['detail'])
        # config.xml: left changed, failed and put back; put back by the test, passed
        self.assertIs(by['e-leaves-config']['config_same'], False)
        self.assertEqual(by['e-leaves-config']['put_back'], ['config.xml'])
        self.assertIn('put back from the runner\'s copy', by['e-leaves-config']['detail'])
        self.assertEqual(self.read('config.xml'), '<opnsense/>\n')
        self.assertIs(by['i-put-back']['config_same'], True)
        self.assertEqual(by['i-put-back']['detail'], 'measured: 3:3')
        # the backups put back, one made since removed, one removed taken back; the test still passes
        self.assertEqual(by['j-backups']['put_back'], ['the backups, 1 made since removed'])
        self.assertEqual(by['j-backups']['detail'],
                         'measured: 2:2 (put back by the runner: the backups, 1 made since removed)')
        self.assertEqual(sorted(os.listdir(os.path.join(self.box, 'backup'))), ['config-1.xml', 'config-2.xml'])
        self.assertEqual(self.read('backup', 'config-1.xml'), '<opnsense>1</opnsense>\n')
        # what runs: an interface and a jail left behind, each named
        self.assertIn('left changed on the box: interfaces +epair0a; jails +bt_quota_c', by['k-leftover']['detail'])
        self.assertEqual(by['k-leftover']['left']['interfaces'], ['em0 lo0', 'em0 epair0a lo0'])
        # a command reading its standard input reads nothing of the script
        self.assertEqual(by['m-reads-input']['detail'], 'read: []')
        # state -> test -> restore with the runner's own reads around them; restore after a failure and
        # a timeout; nothing after a skip but the copy taken away; a bad header never sent at all
        steps = ['look', 'keep', 'state', 'test', 'restore', 'look', 'clean']
        for name in ('a-pass', 'b-differs', 'd-restore-fails', 'f-timeout', 'h-error', 'i-put-back', 'k-leftover',
                     'm-reads-input', 'template'):
            self.assertEqual(self.steps_of(name), steps, name)
        put_back = ['look', 'keep', 'state', 'test', 'restore', 'look', 'put-back', 'look', 'clean']
        self.assertEqual(self.steps_of('e-leaves-config'), put_back)
        self.assertEqual(self.steps_of('j-backups'), put_back)
        self.assertEqual(self.steps_of('c-skip'), ['look', 'keep', 'state', 'clean'])
        self.assertEqual(self.steps_of('g-bad-header'), [])
        self.assertTrue(os.path.exists(os.path.join(self.box, 'f-restored')))
        self.assertLess(took, 60, 'the timed-out test was not cut at --timeout')
        # every remote line is one a csh reads as it is: env, plain words, lockf, timeout, sh -s
        for box, _, _, remote in self.calls():
            self.assertEqual(box, 'appliance')
            self.assertRegex(remote, r'^env( [A-Z]+=[A-Za-z0-9_./-]+)+ lockf -k -t \d+ [A-Za-z0-9_./-]+ '
                                     r'timeout -k 5 \d+ sh -s$')
        # the box read before state: config.xml, its backups, the OPNsense version, the plugin, what runs
        self.assertEqual(sorted(by['a-pass']['box']),
                         ['backup', 'conf', 'daemons', 'daemons-settled', 'dummynet', 'interfaces', 'ipfw', 'jails',
                          'modules', 'opnsense', 'pf-anchors', 'pf-nat', 'pf-rules', 'pf-tables', 'plugin'])
        self.assertEqual(by['a-pass']['box']['plugin'], 'not installed')
        self.assertEqual(by['a-pass']['box']['pf-rules'], '2')
        self.assertEqual(by['a-pass']['box']['modules'].split(), ['kernel', 'pf.ko'])
        self.assertEqual(by['a-pass']['box']['daemons'].split(), ['cron', 'sshd'])
        self.assertEqual(by['a-pass']['box']['ipfw'], 'not loaded')
        # the runner's copies are gone once each test is back, and after the last test its directory and
        # the lock file, from a step of its own that holds the lock
        self.assertFalse(os.path.exists(self.keep))
        self.assertFalse(os.path.exists(self.lock))
        self.assertEqual([c[2] for c in self.calls()][-1], 'tidy')
        self.assertIn(' LOCK=%s ' % self.lock, self.calls()[-1][3])

    def test_restore_waits_for_a_cut_session(self):
        self.add_test('n-slow', test_file('n-slow', test='sleep 2\necho ended >> "$BOX_ROOT/order"',
                                          restore='echo restored >> "$BOX_ROOT/order"'))
        rc, out = self.run_it('--only', 'n-slow', '--timeout', '10', box='drops')
        self.assertEqual(rc, 1, out)
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((t['status'], t['why']), ('FAIL', 'error'), out)
        self.assertIn('test: exit 255, ssh: the box not reached or the session cut', t['detail'])
        # the test went on on the box after its session was cut, and restore waited for it
        self.assertEqual(self.read('order').split(), ['ended', 'restored'])

    def test_a_daemon_gone_by_the_end_counts_only_if_it_had_run_a_minute(self):
        # issue 1377: a short-lived process with init as its parent, gone during the test, is not left
        before = ((0, 90000, 'kernel'), (1, 86400, 'cron'), (1, 86400, 'sshd'), (1, 600, 'ping'), (1, 5, 'strings'))
        with open(os.path.join(self.box, 'runtime', PS), 'w') as f:
            f.write(''.join('%5d %s\n' % (p, n) for p, _, n in before))
        with open(os.path.join(self.box, 'runtime', PS_AGE), 'w') as f:
            f.write(''.join('%5d %d %s\n' % (p, a, n) for p, a, n in before))
        self.add_test('o-short-lived', test_file('o-short-lived',
                                                 test=processes(*before[:4]) + '\necho "measured: 1:1"'))
        rc, out = self.run_it('--only', 'o-short-lived')
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((rc, t['status'], t['why']), (0, 'PASS', None), out)
        # a daemon that had run ten minutes and was stopped is still left, and so is one the test started
        self.add_test('p-stopped', test_file('p-stopped', test=processes(*(before[:3] + ((1, 2, 'lighttpd'),))) +
                                             '\necho "measured: 1:1"'))
        rc, out = self.run_it('--only', 'p-stopped')
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((rc, t['status'], t['why']), (1, 'FAIL', 'leftover'), out)
        self.assertIn('left changed on the box: daemons +lighttpd -ping', t['detail'])

    def test_a_table_pf_makes_by_itself_is_not_left(self):
        # a filter reload before the test: the older rules' own table goes when their last state has ended
        with open(os.path.join(self.box, 'runtime', 'pfctl -sT'), 'w') as f:
            f.write('__automatic_3ca27cae_0\n__automatic_d31aa27f_0\nbogons\nvirusprot\n')

        def tables(*names):
            return ('printf "%%s\\n" %s > "$BOX_ROOT/runtime/pfctl -sT"\necho "measured: 1:1"' % ' '.join(names))

        gone = tables('__automatic_3ca27cae_0', '__automatic_77c1f00d_0', 'bogons', 'virusprot')
        self.add_test('q-reloaded', test_file('q-reloaded', test=gone))
        rc, out = self.run_it('--only', 'q-reloaded')
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((rc, t['status'], t['why']), (0, 'PASS', None), out)
        # a table of anybody else's that is gone, and one the test made, are left all the same
        self.add_test('r-table', test_file('r-table', test=tables('__automatic_3ca27cae_0', 'bogons', 'trial')))
        rc, out = self.run_it('--only', 'r-table')
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((rc, t['status'], t['why']), (1, 'FAIL', 'leftover'), out)
        self.assertIn('left changed on the box: pf-tables +trial -virusprot', t['detail'])

    def test_only_and_exit_codes(self):
        self.assertEqual(self.run_it('--only', 'a-pass')[0], 0)
        self.assertEqual(self.run_it('--only', 'c-skip')[0], 3)
        self.assertEqual(self.run_it('--only', 'a-pass', '--only', 'c-skip')[0], 3)
        self.assertEqual(self.run_it('--only', 'b-differs', '--only', 'a-pass')[0], 1)
        rc, out = self.run_it('--only', 'no-such')
        self.assertEqual(rc, 2)
        self.assertIn('no such test: no-such', out)
        self.assertEqual(self.run_it(box=None)[0], 2)
        rc, out = self.run_it('--keep', 'relative/dir')
        self.assertEqual(rc, 2)
        self.assertIn('not a plain absolute path', out)

    def test_unreachable_box(self):
        rc, out = self.run_it('--only', 'a-pass', box='unreachable')
        self.assertEqual(rc, 1)
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((t['status'], t['why']), ('FAIL', 'look'))
        self.assertIn('not read before the test, nothing sent', t['detail'])
        self.assertIn('look: exit 255, ssh: the box not reached', t['detail'])
        self.assertEqual(t['box'], {})
        # the box not read: nothing else sent to it
        self.assertEqual(self.steps_of('a-pass'), ['look'])

    def test_box_lost_after_the_test(self):
        self.add_test('l-lost', test_file('l-lost', restore='touch "$BOX_ROOT/gone"'))
        rc, out = self.run_it('--only', 'l-lost')
        self.assertEqual(rc, 1, out)
        t = self.split(out)[1]['tests'][0]
        self.assertEqual((t['status'], t['why']), ('FAIL', 'look'))
        self.assertIn('not read after the test, config.xml and what runs unchecked', t['detail'])
        self.assertIn(os.path.join(self.keep, 'os-sample-l-lost'), t['detail'])
        self.assertIsNone(t['config_same'])
        # the copy is left on the box, not cleaned away
        self.assertEqual(self.steps_of('l-lost'), ['look', 'keep', 'state', 'test', 'restore', 'look'])
        self.assertTrue(os.path.exists(os.path.join(self.keep, 'os-sample-l-lost', 'config.xml')))
        # the copy left there keeps its directory: the tidy step takes away only an empty one
        self.assertTrue(os.path.isdir(self.keep))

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
        rc, out = self.run_it('--only', 'e-leaves-config', '--only', 'a-pass', '--local', '--json', out_json,
                              '--log', logs, box='here')
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.calls(), [], 'a --local run went through ssh')
        with open(out_json) as f:
            summary = json.load(f)
        self.assertEqual(summary, self.split(out)[1])
        self.assertEqual(summary['box'], 'here')
        self.assertTrue(re.match(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$', summary['finished']))
        by = {t['name']: t for t in summary['tests']}
        self.assertEqual((by['a-pass']['status'], by['e-leaves-config']['why']), ('PASS', 'config'))
        self.assertEqual(self.read('config.xml'), '<opnsense/>\n')
        self.assertEqual(sorted(os.listdir(logs)),
                         ['os-sample-a-pass-restore.txt', 'os-sample-a-pass-state.txt', 'os-sample-a-pass-test.txt',
                          'os-sample-e-leaves-config-restore.txt', 'os-sample-e-leaves-config-state.txt',
                          'os-sample-e-leaves-config-test.txt'])
        with open(os.path.join(logs, 'os-sample-a-pass-test.txt')) as f:
            self.assertEqual(f.read(), 'counted: 10:5\n')


if __name__ == '__main__':
    unittest.main(verbosity=2)
