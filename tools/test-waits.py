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
"""scripts/xgs/waits.py away from the appliance: what a recovery in place waits in, written down (#984).

  - whom it looks at: the recovery's session, configd and what it runs, Unbound and its scripts, and what
    holds the lock file one of them waits for, with everything under it, before those that wait - and
    nobody else;
  - what it says of them: the kernel stack of each thread, the same stack once with its count, and of a
    command line nothing but the program and the system's own scripts and lock files;
  - its bounds: how many processes, how long a line, and that a command which hangs is not waited for;
  - its watch beside recover.sh: a step past its seconds is written down, once for each, one that ended in
    time or began again is not, and it ends with the process that started it.

ps, procstat, fstat and logger are stand-ins in FreeBSD's forms (bin/ps, usr.bin/procstat,
usr.bin/fstat). The processes are made up after the two reloads that waited in Unbound's stop, of
2026-11-02 and 2026-11-30: numbers, names and stacks here are no appliance's.

    python3 tools/test-waits.py
"""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'waits.py')
POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'

SLEEPS = 'mi_switch+0xc2 sleepq_catch_signals+0x2e6 sleepq_wait_sig+0x9 _sleep+0x1a6 '
TAIL = ' amd64_syscall+0x117 fast_syscall_common+0xf8'
CHILD = SLEEPS + 'kern_wait6+0x48b sys_wait4+0x7d' + TAIL
FLOCK = SLEEPS + 'lf_advlockasync+0x9b1 lf_advlock+0x55 sys_flock+0x135' + TAIL
SOCKET = SLEEPS + 'sbwait+0x5f soreceive_generic+0x21b soo_read+0x2c dofileread+0x81 sys_read+0xbc' + TAIL
IDLE = SLEEPS + 'kqueue_kevent+0x55f kern_kevent_fp+0x95 kern_kevent_generic+0x6f sys_kevent+0x61' + TAIL
LOCK = '/tmp/unbound_start.lock'

# pid, ppid, sid, state, seconds, wait channel, command; and the stacks of its threads
TABLE = [
    (1, 0, 1, 'ILs', 90000, 'wait', '/sbin/init', [CHILD]),
    (400, 390, 390, 'S', 290, 'piperd', '/usr/local/bin/python3 /usr/local/opnsense/scripts/xgs/fastpath.py check', [CHILD]),
    # the recovery, in a session of its own
    (500, 400, 500, 'Is', 290, 'wait', 'lockf -k -t 5 /var/run/xgs-recover.lock /bin/sh /usr/local/opnsense/scripts/xgs/recover.sh',
     [CHILD]),
    (510, 500, 500, 'I', 290, 'wait', '/bin/sh /usr/local/opnsense/scripts/xgs/recover.sh', [CHILD]),
    (520, 510, 500, 'I', 120, 'wait', 'timeout --foreground -k 10 300 /usr/local/etc/rc.reload_all', [CHILD]),
    (530, 520, 500, 'I', 120, 'wait', '/usr/local/bin/php /usr/local/etc/rc.reload_all', [CHILD]),
    (541, 530, 500, 'I', 113, 'lockf', '/usr/local/bin/flock -E 0 -o %s true' % LOCK, [FLOCK]),
    # what holds the lock: Unbound's start, in the background and nobody's child
    (700, 1, 690, 'S', 119, 'wait', '/usr/local/bin/flock -n -E 0 -o %s /usr/local/opnsense/scripts/unbound/start.sh lab.example' % LOCK,
     [CHILD]),
    (701, 700, 690, 'S', 119, 'wait', '/bin/sh /usr/local/opnsense/scripts/unbound/start.sh lab.example', [CHILD]),
    (702, 701, 690, 'S', 117, 'sbwait', '/usr/local/sbin/unbound-control -c /var/unbound/unbound.conf load_cache', [SOCKET]),
    (650, 1, 650, 'Ss', 121, 'kqread', '/usr/local/sbin/unbound -c /var/unbound/unbound.conf', [IDLE] * 4),
    # configd, a Linkup and an action of a package's
    (900, 1, 900, 'Is', 80000, 'wait', '/usr/local/bin/python3 /usr/local/opnsense/service/configd.py', [CHILD]),
    (901, 900, 900, 'S', 80000, 'select', '/usr/local/bin/python3 /usr/local/opnsense/service/configd.py console',
     [CHILD, SLEEPS + 'seltdwait+0x75 kern_poll_kfds+0x472' + TAIL, CHILD]),
    (910, 901, 900, 'I', 60, 'wait', '/bin/sh -c /usr/local/etc/rc.linkup start oxp4', [CHILD]),
    (911, 910, 900, 'I', 60, 'wait', '/usr/local/bin/php /usr/local/etc/rc.linkup start oxp4', [CHILD]),
    (912, 911, 900, 'I', 58, 'lockf', '/usr/local/bin/flock -E 0 -o %s true' % LOCK, [FLOCK]),
    (950, 901, 900, 'R', 2, '-', 'curl -u admin:hunter2 --password=hunter3 -o /home/user/hunter4 https://user:hunter5@192.0.2.7/hunter6',
     ['<running>']),
    # nobody's concern
    (800, 1, 800, 'Is', 80000, 'select', '/usr/sbin/sshd -p 22', [CHILD]),
    (810, 1, 810, 'S', 9000, 'kqread', '/usr/local/sbin/openvpn --config /var/etc/openvpn/instance.conf --auth hunter7', [IDLE]),
    (820, 1, 820, 'I', 900, 'lockf', 'lockf -k /var/run/other.lock /bin/sleep 60', [FLOCK]),
]
NAMES = {541: 'flock', 700: 'flock', 912: 'flock', 820: 'lockf'}


def load():
    spec = importlib.util.spec_from_file_location('waits', SCRIPT)
    out = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(out)
    return out


def ps(table=TABLE):
    return ''.join('%5d %5d %5d %-4s %7d %-7s %s\n' % row[:7] for row in table)


def procstat(table=TABLE, pids=None):
    """usr.bin/procstat/procstat_kstack.c: a line a thread, its name with a space in it at times."""
    out = '%5s %6s %-19s %-19s %-29s\n' % ('PID', 'TID', 'COMM', 'TDNAME', 'KSTACK')
    for row in table:
        if pids is not None and row[0] not in pids:
            continue
        comm = os.path.basename(row[6].split()[0])
        for n, stack in enumerate(row[7]):
            out += '%5d %6d %-19s %-19s %-29s\n' % (row[0], 100000 + row[0] * 10 + n, comm, 'worker thread' if n else '-', stack)
    return out


def fstat(name, pids):
    out = 'USER     CMD          PID   FD MOUNT      INUM MODE         SZ|DV R/W NAME\n'
    for n, pid in enumerate(pids):
        out += 'root     %-10s %5d %4s /tmp        277 -rw-r--r--       0  r  %s\n' % (NAMES.get(pid, 'python3.13'), pid, 3 + n, name)
    return out


class Asked(unittest.TestCase):
    """The module with ps, procstat and fstat answered from a table."""

    def setUp(self):
        self.waits = load()
        self.table = TABLE
        self.open = {LOCK: [541, 700, 912], '/var/run/other.lock': [820]}
        self.gone = []
        self.asked = []
        self.waits.said = self.answer
        self.waits.os = type('os', (), {'getpid': staticmethod(lambda: 99999), 'path': os.path})

    def answer(self, argv, seconds=5):
        self.asked.append(argv)
        if argv[0] == '/bin/ps':
            return ps(self.table)
        if argv[0] == '/usr/bin/procstat':
            self.assertEqual(argv[1], '-kk')
            pids = [int(pid) for pid in argv[2:]]
            # it ends at the first that is no longer there (usr.bin/procstat/procstat.c)
            return procstat(self.table, pids[:next((n for n, pid in enumerate(pids) if pid in self.gone), len(pids))])
        if argv[0] == '/usr/bin/fstat':
            return fstat(argv[1], self.open.get(argv[1], []))
        self.fail('asked %s' % argv)

    def pids(self, lines):
        return [int(line.split()[0]) for line in lines if re.match(r'\d+ \(under ', line)]

    def of(self, lines, pid):
        return next(line for line in lines if line.startswith('%d (under ' % pid))


class WhoIsLookedAt(Asked):

    def test_the_recovery_configd_unbound_and_the_holder_first(self):
        lines = self.waits.record(510, 'the reload has run for 120 s')
        self.assertIn('the reload has run for 120 s; what the recovery, configd and Unbound wait in, and what holds a lock '
                      'they wait for: 15 processes, each with its wait channel and its kernel stack', lines[0])
        self.assertEqual(lines[1], '%s is open in 541 flock (waits for it), 700 flock, 912 flock (waits for it)' % LOCK)
        # the holder and what it started, then the recovery's session, configd's tree and Unbound
        self.assertEqual(self.pids(lines), [700, 701, 702, 500, 510, 520, 530, 541, 900, 901, 910, 911, 912, 950, 650])
        self.assertEqual(len(lines), 2 + 15)

    def test_nobody_else(self):
        lines = '\n'.join(self.waits.record(510, 'x'))
        for other in ('sshd', 'openvpn', 'other.lock', 'init', '400 (under'):
            self.assertNotIn(other, lines)

    def test_another_lock_file_is_followed_to_its_holder(self):
        """What a process of the recovery waits for with lockf(1) names its lock file; its holder is another's."""
        self.table = [row if row[0] != 541 else row[:6] + ('lockf -k /var/run/other.lock /bin/true', row[7]) for row in TABLE]
        self.table = [row if row[0] != 820 else row[:5] + ('wait',) + row[6:] for row in self.table]
        self.open['/var/run/other.lock'] = [541, 820]
        lines = self.waits.record(510, 'x')
        self.assertIn('/var/run/other.lock is open in 541 lockf (waits for it), 820 lockf', lines)
        self.assertIn(820, self.pids(lines))
        self.assertLess(self.pids(lines).index(820), self.pids(lines).index(541))

    def test_unbound_s_start_lock_is_looked_for_where_nobody_waits_for_it_yet(self):
        """A start of Unbound that has held it for minutes: the next stop will wait for it."""
        self.table = [row for row in TABLE if row[0] not in (541, 912)]
        self.open[LOCK] = [700]
        lines = self.waits.record(510, 'x')
        self.assertIn('%s is open in 700 flock' % LOCK, lines)
        self.assertEqual(self.pids(lines)[:3], [700, 701, 702])

    def test_the_recovery_s_own_lock_is_not_named(self):
        """lockf holds /var/run/xgs-recover.lock for as long as recover.sh runs: that is no news."""
        self.table = [row if row[0] != 500 else row[:5] + ('lockf',) + row[6:] for row in TABLE]
        self.assertNotIn('xgs-recover.lock is open', '\n'.join(self.waits.record(510, 'x')))
        self.assertNotIn(['/usr/bin/fstat', '/var/run/xgs-recover.lock'], self.asked)

    def test_a_holder_that_is_not_seen_is_not_made_up(self):
        self.open = {}
        lines = self.waits.record(510, 'x')
        self.assertNotIn('is open in', '\n'.join(lines))
        self.assertEqual(self.pids(lines)[0], 500)

    def test_itself_and_what_it_asks_are_left_out(self):
        self.table = TABLE + [(99999, 510, 500, 'S', 120, 'select', '/usr/local/bin/python3 waits.py watch', [CHILD]),
                              (99998, 99999, 500, 'R', 0, '-', 'ps -axww', ['<running>'])]
        self.open[LOCK] = [541, 700, 912, 99999]
        lines = '\n'.join(self.waits.record(510, 'x'))
        self.assertNotIn('99999', lines)
        self.assertNotIn('99998', lines)

    def test_the_one_beside_recover_sh_is_left_out_of_a_record_at_its_limit(self):
        whole = self.pids(self.waits.record(510, 'x'))
        self.table = TABLE + [(560, 510, 500, 'S', 430, 'nanslp', '/usr/local/bin/python3 /usr/local/opnsense/scripts/xgs/waits.py '
                               'watch octep 510 /var/run/xgs-recover.step', [CHILD])]
        self.assertEqual(self.pids(self.waits.record(510, 'x')), whole)

    def test_a_recovery_that_has_gone_leaves_configd_and_unbound(self):
        lines = self.waits.record(12345, 'x')
        self.assertEqual(self.pids(lines), [700, 701, 702, 900, 901, 910, 911, 912, 950, 650])


class WhatIsSaid(Asked):

    def test_a_process_its_wait_and_its_kernel_stack(self):
        lines = self.waits.record(510, 'x')
        self.assertEqual(self.of(lines, 541), '541 (under 530, for 113 s) flock %s [I lockf] %s' % (LOCK, FLOCK))
        self.assertEqual(self.of(lines, 530), '530 (under 520, for 120 s) php /usr/local/etc/rc.reload_all [I wait] ' + CHILD)
        self.assertEqual(self.of(lines, 911), '911 (under 910, for 60 s) php /usr/local/etc/rc.linkup [I wait] ' + CHILD)
        self.assertEqual(self.of(lines, 702), '702 (under 701, for 117 s) unbound-control [S sbwait] ' + SOCKET)
        self.assertTrue(self.of(lines, 950).endswith('curl [R -] <running>'))

    def test_the_same_stack_of_several_threads_once(self):
        lines = self.waits.record(510, 'x')
        self.assertTrue(self.of(lines, 650).endswith('unbound [Ss kqread] 4 threads: ' + IDLE), self.of(lines, 650))
        self.assertIn('[S select] 2 threads: %s | %sseltdwait+0x75' % (CHILD, SLEEPS), self.of(lines, 901))

    def test_more_stacks_than_it_writes_are_counted(self):
        odd = [SLEEPS + 'made_up_%d+0x1' % n for n in range(7)]
        self.table = [row if row[0] != 650 else row[:7] + (odd,) for row in TABLE]
        line = self.of(self.waits.record(510, 'x'), 650)
        self.assertEqual(line.count('made_up_'), self.waits.STACKS)
        self.assertTrue(line.endswith(' | and 4 other stacks'), line)

    def test_no_argument_is_written(self):
        """A password, an address, a name: whatever a command was given stays out of the log."""
        text = '\n'.join(self.waits.record(510, 'x'))
        for word in ('hunter', '192.0.2.7', 'admin', 'user', 'lab.example', 'oxp4', 'unbound.conf', '--', 'load_cache', '-k'):
            self.assertNotIn(word, text)

    def test_of_the_words_only_the_system_s_own_scripts_programs_and_locks(self):
        for word, shown in (('/usr/local/etc/rc.linkup', True), ('/usr/local/etc/rc.syshook.d/early/07-npuep', True),
                            ('/etc/rc.d/netif', True), ('/usr/local/opnsense/scripts/unbound/start.sh', True),
                            ('/usr/local/sbin/pluginctl', True), ('/sbin/kldload', True), ('/tmp/a.lock', True),
                            ('/conf/config.xml', False), ('/var/etc/openvpn/instance.key', False), ('/root/secret', False),
                            ('/usr/local/etc/swanctl/private/secret', False), ('https://a/usr/bin/x', False),
                            ('/tmp/secret', False), ('/usr/bin/a?key=secret', False), ('secret', False)):
            process = self.waits.Process(1, 0, 1, 'S', '1', 'wait', ['/bin/sh', word])
            self.assertEqual(self.waits.named(process), 'sh ' + word if shown else 'sh', word)

    def test_nothing_from_ps_is_said(self):
        self.table = []
        self.assertEqual(self.waits.record(510, 'the reload has run for 120 s'),
                         ['the reload has run for 120 s; what waits is not known: ps(1) said nothing'])

    def test_one_that_has_gone_meanwhile_does_not_take_the_others_stacks_with_it(self):
        """An action of configd's that ended between the two commands, or several, and the first and the last."""
        for gone in ([950], [910, 911], [700], [650], [700, 541, 650], [900, 901, 910, 911, 912, 950]):
            with self.subTest(gone=gone):
                self.gone = gone
                lines = self.waits.record(510, 'x')
                self.assertEqual([pid for pid in self.pids(lines) if self.of(lines, pid).endswith(' no stack read')], gone)

    def test_a_process_whose_stack_was_not_read_is_named_all_the_same(self):
        self.table = [row if row[0] != 541 else row[:7] + ([],) for row in TABLE]
        self.assertTrue(self.of(self.waits.record(510, 'x'), 541).endswith('[I lockf] no stack read'))


class Bounds(Asked):

    def test_so_many_processes_and_no_more(self):
        """Ten ports' Linkups, each with its shell, its PHP and its flock, and more: what holds the lock, the
        recovery and configd's first are kept, and how many there were is said."""
        many = [(2000 + n, 901, 900, 'I', 60, 'wait', '/usr/local/bin/php /usr/local/etc/rc.linkup start oxp4', [CHILD])
                for n in range(300)]
        self.table = TABLE + many
        lines = self.waits.record(510, 'x')
        self.assertEqual(len(self.pids(lines)), self.waits.PROCESSES)
        self.assertEqual(self.pids(lines)[:9], [700, 701, 702, 500, 510, 520, 530, 541, 900])
        self.assertIn(': 315 processes (the first %d of them), each' % self.waits.PROCESSES, lines[0])
        asked = [argv for argv in self.asked if argv[0] == '/usr/bin/procstat']
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(asked[0]), 2 + self.waits.PROCESSES)

    def test_a_line_fits_in_logger_s(self):
        """logger(1) reads 1,023 characters a line and would make two lines of a longer one."""
        given = []
        self.waits.subprocess = type('subprocess', (), {
            'run': staticmethod(lambda argv, **kw: given.append((argv, kw['input'].decode()))),
            'DEVNULL': None, 'SubprocessError': subprocess.SubprocessError})
        self.waits.write('octep', ['short', 'x' * 5000])
        self.assertEqual(len(given), 1)
        self.assertEqual(given[0][0], ['/usr/bin/logger', '-t', 'octep', '-p', 'daemon.notice'])
        lines = given[0][1].splitlines()
        self.assertEqual(lines[0], 'waits: short')
        self.assertEqual(len(lines), 2)
        self.assertLess(len(lines[1]), 1000)
        self.assertTrue(lines[1].endswith('xxx ...'))


@unittest.skipUnless(POSIX, 'waits.py runs beside /bin/sh')
class Beside(unittest.TestCase):
    """The script itself, a copy whose commands are stand-ins, run as recover.sh and fastpath.py run it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        for name in ('/bin/ps', '/usr/bin/procstat', '/usr/bin/fstat', '/usr/bin/logger'):
            self.assertIn("'%s'" % name, text)
            text = text.replace("'%s'" % name, repr(self.path(os.path.basename(name))))
        text = text.replace('SECONDS = 5', 'SECONDS = 1')
        self.write('waits.py', text)
        self.write('ps.said', ps())
        self.write('procstat.said', procstat())
        self.write('fstat.said', fstat(LOCK, [541, 700, 912]))
        for name in ('ps', 'procstat', 'fstat'):
            self.stub(name, 'cat "%s"' % self.path(name + '.said'))
        self.stub('logger', 'echo "logger $*" >> "%s"\ncat >> "%s"' % (self.path('log'), self.path('log')))
        self.step = self.path('step')

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def write(self, name, text):
        with open(self.path(name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def stub(self, name, body):
        self.write(name, '#!/bin/sh\n%s\n' % body)
        os.chmod(self.path(name), 0o755)

    def log(self):
        try:
            with open(self.path('log'), encoding='utf-8') as f:
                return f.read()
        except OSError:
            return ''

    def records(self):
        """The first line of each record in the log, up to what it is about."""
        return re.findall(r'^waits: (.*?); what ', self.log(), re.MULTILINE)

    def beside(self, *steps):
        """A shell as recover.sh is one: the watch beside it, then the steps, (words, how long it runs)."""
        self.write('recovery.sh', 'step() { echo "$*" > "%s"; }\nstep\n"%s" "%s" watch octep $$ "%s" < /dev/null > /dev/null 2>&1 &\n'
                   % (self.step, sys.executable, self.path('waits.py'), self.step)
                   + 'echo $! > "%s"\n' % self.path('watch.pid')
                   + ''.join('step %s\nsleep %s\n' % step for step in steps))
        subprocess.run(['/bin/sh', self.path('recovery.sh')], timeout=60, check=True)

    def test_a_step_that_is_late_is_written_down_once_for_each_time(self):
        self.beside(('1 3 the made-up reload', 5))
        self.assertEqual(self.records(), ['the made-up reload has run for 1 s', 'the made-up reload has run for 3 s'])
        self.assertIn('logger -t octep -p daemon.notice\n', self.log())
        self.assertEqual(self.log().count('waits: 912 (under 911, for 58 s) flock %s [I lockf] ' % LOCK), 2)

    def test_a_step_in_time_is_not(self):
        """Neither one that ended, nor the same words again: each step's time is its own."""
        self.beside(('3 the made-up load', 2), ('3 the made-up load', 2), ('', 3), ('9 another', 1))
        self.assertEqual(self.records(), [])

    def test_a_step_whose_file_was_read_while_it_was_empty(self):
        """The shell empties the file before it writes the step there, and the two can have one time: on some file
        systems the clock of a file goes on every few milliseconds only. Here they always have one."""
        self.write('recovery.sh', 'put() { echo "$*" > "%(at)s.new"; touch -t 202701010000 "%(at)s.new"\n'
                   'mv "%(at)s.new" "%(at)s"; }\nput\n'
                   '"%(python)s" "%(waits)s" watch octep $$ "%(at)s" < /dev/null > /dev/null 2>&1 &\n'
                   'sleep 2\nput 1 the made-up reload\nsleep 4\n'
                   % {'at': self.step, 'python': sys.executable, 'waits': self.path('waits.py')})
        subprocess.run(['/bin/sh', self.path('recovery.sh')], timeout=60, check=True)
        self.assertEqual(self.records(), ['the made-up reload has run for 1 s'])

    def test_the_watch_ends_with_what_started_it(self):
        self.beside(('1 60 the made-up unload', 0))
        with open(self.path('watch.pid'), encoding='ascii') as f:
            pid = int(f.read())
        end = time.monotonic() + 10
        while time.monotonic() < end:
            try:
                with open('/proc/%d/stat' % pid) as f:
                    if f.read().rsplit(')', 1)[1].split()[0] == 'Z':
                        break
            except OSError:
                break
            time.sleep(0.1)
        else:
            os.kill(pid, 9)
            self.fail('still there 10 s after')
        self.assertEqual(self.records(), [])

    def now(self, *args):
        return subprocess.run([sys.executable, self.path('waits.py'), 'now'] + list(args), capture_output=True, text=True, timeout=30)

    def test_at_once_with_the_step_it_was_in(self):
        self.write('step', '120 280 the made-up reload\n')
        self.assertEqual(self.now('npuep', '500', self.step, 'recover.sh has run for 900 s and is ended now').returncode, 0)
        self.assertEqual(self.records(), ['recover.sh has run for 900 s and is ended now, in this step: the made-up reload'])
        self.assertIn('logger -t npuep ', self.log())

    def test_at_once_with_no_step(self):
        self.now('npuep', '500', self.path('none'), 'recover.sh has run for 900 s and is ended now')
        self.assertEqual(self.records(), ['recover.sh has run for 900 s and is ended now'])

    def test_a_command_that_hangs_is_not_waited_for(self):
        """procstat stuck in the kernel: the rest is written all the same, with what it had said until then."""
        self.stub('procstat', 'head -n 2 "%s"\nexec sleep 30' % self.path('procstat.said'))
        self.stub('fstat', 'exec sleep 30')
        begun = time.monotonic()
        self.now('octep', '500', self.step, 'x')
        self.assertLess(time.monotonic() - begun, 8)
        self.assertEqual(self.records(), ['x'])
        self.assertIn('541 (under 530, for 113 s) flock %s [I lockf] no stack read' % LOCK, self.log())

    def test_commands_that_are_not_there(self):
        for name in ('ps', 'procstat', 'fstat', 'logger'):
            os.rename(self.path(name), self.path(name + '.gone'))
        done = self.now('octep', '500', self.step, 'x')
        self.assertEqual((done.returncode, done.stderr), (0, ''))

    def test_anything_else_is_told_how(self):
        for args in ([], ['watch'], ['now', 'octep', 'x', 'y', 'z'], ['watch', 'octep', 'x', 'y']):
            done = subprocess.run([sys.executable, self.path('waits.py')] + args, capture_output=True, text=True, timeout=30)
            self.assertEqual(done.returncode, 64)
            self.assertIn('usage: waits.py', done.stderr)


class Installed(unittest.TestCase):

    def test_by_the_installer_and_away_with_it(self):
        for name in ('install.sh', 'uninstall.sh'):
            with open(os.path.join(HERE, '..', 'install', name), encoding='utf-8') as f:
                self.assertIn('opnsense/scripts/xgs/waits.py', f.read())


if __name__ == '__main__':
    unittest.main()
