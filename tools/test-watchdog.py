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
"""scripts/xgs/watchdog.sh, and install/install.sh arming the host's hardware watchdog with it, away
from the appliance.

  - start: the timer armed where the setting is on - as it is in a configuration whose page was never
    saved - its driver loaded and watchdogd started with -t 136 -s 1 and the script's own pidfile, and
    said; nothing armed where the setting says 0 (a watchdogd of the script's own stopped), or where no
    timer attached; once only - a second start, as an update's install makes, leaves the running
    watchdogd as it is, unless that one was started for another time, as by the release before; a timer
    another watchdogd holds - os-watchdog's, or one started by hand - left to it, none started beside it;
    a watchdogd that did not start said. Each exits 0. The setting is read from a configuration that has
    its end: one being saved, empty or cut short, is waited for, so a timer switched off is not armed; one
    that stays so is armed after five seconds, one not there at once.
  - status and stop name the other watchdogd that holds the timer, and stop leaves it running.
  - the record of a stop (stop_record.py, tested in tools/test-stop-record.py): armed after every start
    that leaves this script's watchdogd running, its answer in the log and the script's own answer as it
    was; left as it is by a shutdown, taken away with the setting, before watchdogd ends; not touched
    where another watchdogd holds the timer; and a start is what it is without it.
  - install.sh: watchdog.sh start once, after the script and both its hooks are in place and before
    every exit the run can end on after them; with descriptor 9 closed, which an update's lock is held
    on (scripts/xgs/update.py); its answer said under its own heading, and the install going on under
    its own set -e whatever the script answers - an error, nothing at all, or no script. And the real
    script through those lines twice, an install and then an update: the timer armed once, by a
    watchdogd that does not hold descriptor 9.

watchdog.sh runs in a copy whose kldstat, kldload, sysctl, pgrep, logger and watchdogd are stand-ins
in a temporary directory, its pidfile and config.xml moved there too; any other path it names outside
the few read-only tools it uses stops the test. The watchdogd stand-in leaves a sleep running for the
daemon and writes its process id where -I says; pgrep lists those still alive and the sleeps the test
starts for another watchdogd; all of them are killed at the end. install.sh's lines are cut from it
and run with PREFIX in that directory. /bin/sh, so on Linux.

    python3 tools/test-watchdog.py
"""
import os
import re
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SCRIPT = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'watchdog.sh')
INSTALL = os.path.join(ROOT, 'install', 'install.sh')
UNINSTALL = os.path.join(ROOT, 'install', 'uninstall.sh')
POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'
TIMER = 'AMD FCH Rev 41h+ Watchdog Timer'
HEADING = 'echo "== hardware watchdog =="'
STANDS_IN = ('/usr/sbin/watchdogd', '/sbin/kldstat', '/sbin/kldload', '/sbin/sysctl', '/usr/bin/logger',
             '/bin/pgrep', '/bin/ps')
MOVED = {'/var/run/xgs-watchdogd.pid', '/var/run/os-watchdog.pid', '/conf/config.xml'}
# What the copy may still run of the machine's own: the shell, reads, kill on the stand-ins' pids and rm
# on the moved pidfile.
LEFT = {'/bin/sh', '/bin/kill', '/bin/cat', '/bin/rm', '/usr/bin/awk', '/dev/null'}
PATHS = re.compile(r'(?<![\w.}$/-])(/(?:usr/)?s?bin/[\w.-]+|/(?:var|conf|dev|boot|etc)/[\w./-]*)')


GATE = 'if on_this_machine "the host\'s hardware watchdog armed (watchdog.sh start)"; then'


def installer_lines():
    """install.sh's lines that arm the watchdog: its heading, and the paragraph it opens, as they run
    on the appliance - inside the gate a staged install (DESTDIR) leaves for it, tools/test-destdir.py."""
    with open(INSTALL, encoding='utf-8') as handle:
        lines = handle.read().splitlines()
    start = [line.strip() for line in lines].index(HEADING)
    assert lines[start - 1] == GATE, lines[start - 1]
    end = lines.index('fi', start)
    return textwrap.dedent('\n'.join(lines[start:end])) + '\n'


@unittest.skipUnless(POSIX, 'watchdog.sh runs under /bin/sh')
class Bench(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.realpath(self.tmp.name)
        self.calls = self.path('calls')
        self.pidfile = self.path('xgs-watchdogd.pid')
        self.others = []
        self.orphans = []
        open(self.calls, 'w').close()
        self.config('<opnsense><system/></opnsense>')		# the page never saved
        self.timer(True)
        self.stub('kldstat', '[ -e "%s" ]' % self.path('loaded'))
        self.stub('kldload', ': > "%s"' % self.path('loaded'))
        self.stub('sysctl', '[ -e "%s" ] || { echo "sysctl: unknown oid" >&2; exit 1; }\necho "%s"'
                  % (self.path('timer'), TIMER))
        self.stub('logger', 'exit 0')
        self.stub('pgrep', 'found=1\nfor f in "%s" "%s"; do\n\t[ -f "$f" ] || continue\n'
                           '\twhile read -r p; do\n\t\tif kill -0 "$p" 2>/dev/null; then echo "$p"; found=0; fi\n'
                           '\tdone < "$f"\ndone\nexit $found' % (self.path('daemons'), self.path('others')))
        self.stub('watchdogd', '(true >&9) 2>/dev/null && echo "watchdogd holds 9" >> "%s"\n'
                               '[ -e "%s" ] && { echo "watchdogd: unable to initialize watchdog" >&2; exit 69; }\n'
                               'pidfile="%s"\nwhile [ $# -gt 0 ]; do\n\t[ "$1" = -I ] && { pidfile=$2; shift; }\n'
                               '\tshift\ndone\n/bin/sleep 300 < /dev/null > /dev/null 2>&1 9>&- &\n'
                               'echo $! > "$pidfile"\necho $! >> "%s"'
                  % (self.calls, self.path('fail'), self.path('default.pid'), self.path('daemons')))
        # ps -o args= -p PID: the arguments a test gave a watchdogd it started (args), else a plain one
        self.stub('ps', 'pid=$4\nline=$(grep "^${pid} " "%s" 2>/dev/null | head -1)\n'
                        'if [ -n "$line" ]; then echo "${line#* }"; else echo "/usr/sbin/watchdogd -t 136 -s 1"; fi'
                  % self.path('args'))
        self.oswd = self.path('os-watchdog.pid')
        self.copy = self.patched(self.path('watchdog.sh'))

    def tearDown(self):
        for pid in self.started():
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        for other in self.others:
            other.kill()
            other.wait()
        for pid in self.orphans:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def stub(self, name, body):
        with open(self.path(name), 'w', newline='\n') as handle:
            handle.write('#!/bin/sh\necho "%s $*" >> "%s"\n%s\n' % (name, self.calls, body))
        os.chmod(self.path(name), 0o755)

    def patched(self, where):
        """A copy of watchdog.sh whose tools are the stand-ins and whose files are here."""
        with open(SCRIPT, encoding='utf-8') as handle:
            text = handle.read()
        code = '\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('#'))
        self.assertEqual(sorted(set(PATHS.findall(code)) - set(STANDS_IN) - MOVED - LEFT), [],
                         'a path of the machine the copy would use as it is')
        for real in STANDS_IN:
            text = text.replace(real, self.path(os.path.basename(real)))
        text = text.replace('/var/run/xgs-watchdogd.pid', self.pidfile)
        text = text.replace('/var/run/os-watchdog.pid', self.oswd)
        text = text.replace('/conf/config.xml', self.path('config.xml'))
        text = text.replace('/usr/local/opnsense/scripts/xgs/stop_record.py', self.path('stop_record.py'))
        text = text.replace('/usr/local/bin/python3', sys.executable)
        with open(where, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
        os.chmod(where, 0o755)
        return where

    def recorder(self, says='', ends=0):
        """A stop_record.py beside the copy that notes how it was called, and whether watchdogd ran no more
        then, and answers `says`; until this is called there is none."""
        with open(self.path('stop_record.py'), 'w', encoding='utf-8', newline='\n') as handle:
            handle.write('import os, sys\ntry:\n    os.kill(int(open(%r).read()), 0)\n    late = ""\n'
                         'except (OSError, ValueError):\n    late = " without watchdogd"\n'
                         'open(%r, "a").write("stop_record.py " + " ".join(sys.argv[1:]) + late + "\\n")\n'
                         'print(%r) if %r else None\nsys.exit(%d)\n' % (self.pidfile, self.calls, says, says, ends))

    def config(self, text):
        with open(self.path('config.xml'), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def setting(self, value):
        self.config('<opnsense><OPNsense><XGS version="1.3.0"><general><watchdog>%s</watchdog>'
                    '</general></XGS></OPNsense></opnsense>' % value)

    def timer(self, there):
        if there:
            open(self.path('timer'), 'w').close()
        elif os.path.exists(self.path('timer')):
            os.unlink(self.path('timer'))

    def called(self, name=None):
        with open(self.calls, encoding='utf-8') as handle:
            calls = handle.read().splitlines()
        return [c for c in calls if name is None or c.split()[0] == name]

    def started(self):
        try:
            with open(self.path('daemons'), encoding='utf-8') as handle:
                return [int(p) for p in handle.read().split()]
        except FileNotFoundError:
            return []

    def ours(self):
        with open(self.pidfile, encoding='utf-8') as handle:
            return int(handle.read().strip())

    @staticmethod
    def alive(pid):
        """Running: a child of this process that has ended is reaped here, and where /proc says so, one
        that has ended and waits for its parent to reap it counts as ended."""
        try:
            if os.waitpid(pid, os.WNOHANG) != (0, 0):
                return False
        except ChildProcessError:
            pass
        if os.path.isdir('/proc/self'):
            try:
                with open('/proc/%d/stat' % pid, encoding='utf-8') as handle:
                    return handle.read().rsplit(')', 1)[1].split()[0] != 'Z'
            except (OSError, IndexError):
                return False
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True

    def another(self, args=None, oswatchdog=False):
        """A watchdogd this script did not start: a sleep pgrep names as one; args, what ps says it was
        started with; oswatchdog, os-watchdog's own (its pidfile names it)."""
        if oswatchdog:
            # started as watchdogd -I starts itself: in the background, its parent gone, so that once
            # stopped it is reaped at once and pgrep no longer names it
            pid = int(subprocess.run(['/bin/sh', '-c', 'sleep 300 < /dev/null > /dev/null 2>&1 & echo $!'],
                                     capture_output=True, text=True, timeout=10).stdout)
            self.orphans.append(pid)
        else:
            other = subprocess.Popen(['sleep', '300'])
            self.others.append(other)
            pid = other.pid
        with open(self.path('others'), 'a', encoding='utf-8') as handle:
            handle.write('%d\n' % pid)
        if args:
            with open(self.path('args'), 'a', encoding='utf-8') as handle:
                handle.write('%d %s\n' % (pid, args))
        if oswatchdog:
            with open(self.oswd, 'w', encoding='utf-8') as handle:
                handle.write('%d\n' % pid)
        return pid

    def run_script(self, *args):
        done = subprocess.run(['/bin/sh', self.copy] + list(args), capture_output=True, text=True,
                              errors='replace', timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout.splitlines()


class Script(Bench):

    def test_a_configuration_never_saved_arms_it(self):
        said = self.run_script('start')
        pid = self.ours()
        self.assertEqual(said, ['armed: %s, 136 s, watchdogd %d' % (TIMER, pid)])
        self.assertEqual(self.called('kldload'), ['kldload -n amdsbwd'])
        self.assertEqual(self.called('watchdogd'), ['watchdogd -t 136 -s 1 -I %s' % self.pidfile])
        self.assertIn('logger -t xgs-watchdog %s' % said[0], self.called('logger'))
        self.assertTrue(self.alive(pid))

    def test_the_setting_on_arms_it(self):
        self.setting(1)
        self.assertEqual(self.run_script('start'), ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])

    def test_a_second_start_leaves_the_running_one_as_it_is(self):
        self.run_script('start')
        pid = self.ours()
        self.assertEqual(self.run_script('start'), ['armed already, watchdogd %d' % pid])
        self.assertEqual(len(self.called('watchdogd')), 1)
        self.assertEqual(self.ours(), pid)
        self.assertTrue(self.alive(pid))

    def test_one_started_for_another_time_is_started_again(self):
        """An update's install, over a release that asked for 128 s."""
        self.recorder()
        self.run_script('start')
        pid = self.ours()
        with open(self.path('args'), 'a', encoding='utf-8') as handle:
            handle.write('%d /usr/sbin/watchdogd -t 128 -s 1 -I %s\n' % (pid, self.pidfile))
        said = self.run_script('start')
        self.assertEqual(said, ['watchdogd %d was started for another time; started again' % pid,
                                'armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])
        self.assertNotEqual(self.ours(), pid)
        self.assertFalse(self.alive(pid))
        self.assertTrue(self.alive(self.ours()))
        self.assertEqual(self.called('stop_record.py'), ['stop_record.py arm 136'] * 2)
        self.assertEqual(self.run_script('start'), ['armed already, watchdogd %d' % self.ours()])

    def test_one_whose_time_cannot_be_read_is_left_as_it_is(self):
        self.run_script('start')
        self.stub('ps', 'exit 1')
        self.assertEqual(self.run_script('start'), ['armed already, watchdogd %d' % self.ours()])
        self.assertEqual(len(self.called('watchdogd')), 1)

    def test_the_setting_off_arms_nothing(self):
        self.setting(0)
        self.assertEqual(self.run_script('start'),
                         ['the hardware watchdog is switched off in the settings', 'not armed'])
        self.assertEqual(self.called('watchdogd'), [])

    def armed(self, said):
        """`said` is the one line of a start that armed the timer, whatever its time."""
        self.assertRegex('\n'.join(said), r'\Aarmed: %s, \d+ s, watchdogd %d\Z' % (re.escape(TIMER), self.ours()))

    def test_the_setting_is_read_from_its_own_lines(self):
        """One element a line, as OPNsense writes it, with an element of the same name in another plugin's."""
        text = ('<?xml version="1.0"?>\n<opnsense>\n  <OPNsense>\n    <Before>\n      <watchdog>%d</watchdog>\n    </Before>\n'
                '    <XGS version="1.3.0">\n      <general>\n        <watchdog>%d</watchdog>\n      </general>\n    </XGS>\n'
                '    <After>\n      <watchdog>%d</watchdog>\n    </After>\n  </OPNsense>\n</opnsense>\n')
        self.config(text % (1, 0, 1))
        self.assertEqual(self.run_script('start')[-1], 'not armed')
        self.config(text % (0, 1, 0))
        self.armed(self.run_script('start'))
        # its own never saved: the next plugin's is not taken for it
        self.config(text.replace('        <watchdog>%d</watchdog>\n', '') % (0, 0))
        self.assertEqual(self.run_script('start'), ['armed already, watchdogd %d' % self.ours()])

    def test_a_save_under_way_is_waited_for(self):
        for so_far in ('', '<opnsense><OPNsense><XGS version="1.3.0"><general>'):
            self.config(so_far)
            save = threading.Timer(0.5, self.setting, [0])
            save.start()
            said = self.run_script('start')
            save.join()
            self.assertEqual(said, ['the hardware watchdog is switched off in the settings', 'not armed'])
        self.assertEqual(self.called('watchdogd'), [])

    def test_a_configuration_that_stays_empty_arms_it_after_five_seconds(self):
        self.config('')
        began = time.monotonic()
        self.armed(self.run_script('start'))
        self.assertGreater(time.monotonic() - began, 4.5)

    def test_a_configuration_that_is_not_there_is_not_waited_for(self):
        os.unlink(self.path('config.xml'))
        began = time.monotonic()
        self.armed(self.run_script('start'))
        self.assertLess(time.monotonic() - began, 4)

    def test_the_setting_off_stops_its_own(self):
        self.run_script('start')
        pid = self.ours()
        self.setting(0)
        self.assertEqual(self.run_script('start'),
                         ['the hardware watchdog is switched off in the settings', 'disarmed'])
        self.assertFalse(self.alive(pid))
        self.assertFalse(os.path.exists(self.pidfile))

    def test_no_timer_arms_nothing(self):
        self.timer(False)
        self.assertEqual(self.run_script('start'), ['no hardware watchdog timer on this host; nothing armed'])
        self.assertEqual(self.called('kldload'), ['kldload -n amdsbwd'])
        self.assertEqual(self.called('watchdogd'), [])

    def test_a_timer_another_watchdogd_holds_is_left_to_it(self):
        other = self.another()
        said = self.run_script('start')
        self.assertEqual(said, ['the timer is held by another watchdogd, %d; left to it' % other])
        self.assertIn('logger -t xgs-watchdog %s' % said[0], self.called('logger'))
        self.assertEqual(self.called('watchdogd'), [])
        self.assertEqual(self.run_script('status'), ['held by another watchdogd, %d' % other])
        self.assertEqual(self.run_script('stop'),
                         ['not armed by this script; the timer is held by another watchdogd, %d' % other])
        self.assertTrue(self.alive(other))

    def test_switched_off_with_another_holding_it(self):
        other = self.another()
        self.setting(0)
        self.assertEqual(self.run_script('start'),
                         ['the hardware watchdog is switched off in the settings',
                          'not armed by this script; the timer is held by another watchdogd, %d' % other])
        self.assertTrue(self.alive(other))

    def test_its_own_watchdogd_is_not_another(self):
        self.run_script('start')
        pid = self.ours()
        self.assertIn(str(pid), subprocess.run([self.path('pgrep'), '-x', 'watchdogd'], capture_output=True,
                                               text=True).stdout.split())
        self.assertEqual(self.run_script('status'), ['armed: %s, 136 s, watchdogd %d' % (TIMER, pid)])
        self.assertEqual(self.run_script('start'), ['armed already, watchdogd %d' % pid])
        self.assertEqual(self.run_script('stop'), ['disarmed'])
        self.assertFalse(self.alive(pid))
        self.assertEqual(self.run_script('status'), ['not armed (on in the settings)'])

    def test_os_watchdogs_own_is_taken_over(self):
        """os-watchdog armed first: its Apply would stop its watchdogd and, standing aside while this
        script is installed, start none - so start takes the timer over."""
        ow = self.another(oswatchdog=True)
        self.assertEqual(self.run_script('status'),
                         ["held by os-watchdog's watchdogd %d; the next start takes it over" % ow])
        self.assertEqual(self.run_script('stop'),
                         ["not armed by this script; os-watchdog's watchdogd %d holds the timer" % ow])
        said = self.run_script('start')
        pid = self.ours()
        self.assertEqual(said, ["os-watchdog's watchdogd %d stopped: while this script is installed it arms the "
                                'timer' % ow, 'armed: %s, 136 s, watchdogd %d' % (TIMER, pid)])
        self.assertFalse(self.alive(ow))
        self.assertFalse(os.path.exists(self.oswd))
        self.assertEqual(len(self.called('watchdogd')), 1)

    def test_os_watchdogs_pidfile_of_a_dead_daemon_is_not_a_holder(self):
        open(self.oswd, 'w').write('999999\n')
        said = self.run_script('start')
        self.assertEqual(said, ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])

    def test_a_dry_run_watchdogd_does_not_hold_the_timer(self):
        self.another(args='/usr/sbin/watchdogd -n -t 128')
        self.assertEqual(self.run_script('start'), ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])

    def test_a_dry_run_among_other_flags(self):
        self.another(args='/usr/sbin/watchdogd -dn -t 128 -I /var/run/wd-n.pid')
        self.assertEqual(self.run_script('start'), ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])

    def test_an_argument_with_an_n_is_not_a_dry_run(self):
        other = self.another(args='/usr/sbin/watchdogd -t 128 -I /var/run/wd-n.pid --softtimeout-action log')
        self.assertEqual(self.run_script('start'), ['the timer is held by another watchdogd, %d; left to it' % other])

    def test_a_software_timer_watchdogd_is_left_to_and_said(self):
        """The kernel refuses a watchdogd of the other kind beside it while it is armed: left to, and said to
        leave the hardware timer unarmed."""
        other = self.another(args='/usr/sbin/watchdogd --softtimeout -t 128')
        held = "another watchdogd, %d, on the kernel's software timer only - the hardware timer is not armed" % other
        self.assertEqual(self.run_script('start'), ['the timer is held by %s; left to it' % held])
        self.assertEqual(self.run_script('status'), ['held by %s' % held])
        self.assertEqual(self.run_script('stop'), ['not armed by this script; the timer is held by %s' % held])
        self.assertEqual(self.called('watchdogd'), [])

    def test_a_start_arms_the_record_and_says_so_in_the_log_alone(self):
        self.recorder('a stop of the host is recorded')
        said = self.run_script('start')
        self.assertEqual(said, ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])
        self.assertEqual(self.called('stop_record.py'), ['stop_record.py arm 136'])
        # once watchdogd has the timer: the kernel's time for it is counted from the pats
        order = [c.split()[0] for c in self.called() if c.split()[0] in ('watchdogd', 'stop_record.py')]
        self.assertEqual(order, ['watchdogd', 'stop_record.py'])
        self.assertEqual(self.called('logger')[-1], 'logger -t xgs-watchdog a stop of the host is recorded')
        self.assertEqual(self.run_script('status'), said + ['a stop of the host is recorded'])
        self.assertEqual(self.called('stop_record.py')[-1], 'stop_record.py status')

    def test_a_second_start_arms_the_record_too(self):
        """An update's install, on a host whose watchdogd runs with this release's time already."""
        self.run_script('start')
        self.recorder()
        logged = len(self.called('logger'))
        self.assertEqual(self.run_script('start'), ['armed already, watchdogd %d' % self.ours()])
        self.assertEqual(self.called('stop_record.py'), ['stop_record.py arm 136'])
        self.assertEqual(len(self.called('logger')), logged)		# it had nothing to say

    def test_a_shutdown_leaves_the_record_and_the_setting_takes_it_away(self):
        self.recorder()
        self.run_script('start')
        self.assertEqual(self.run_script('stop'), ['disarmed'])
        self.assertEqual(self.called('stop_record.py'), ['stop_record.py arm 136'])
        self.run_script('start')
        self.setting(0)
        self.assertEqual(self.run_script('stop'), ['disarmed'])		# as Apply calls it
        # while watchdogd still ran: the timer is given its own time back with it
        self.assertEqual(self.called('stop_record.py')[-1], 'stop_record.py disarm')
        self.assertEqual(self.run_script('start'), ['the hardware watchdog is switched off in the settings', 'not armed'])
        self.assertEqual(self.called('stop_record.py'), ['stop_record.py arm 136', 'stop_record.py arm 136',
                                                         'stop_record.py disarm', 'stop_record.py disarm without watchdogd'])

    def test_the_record_is_not_touched_where_another_holds_the_timer(self):
        self.recorder('a stop of the host is recorded')
        for oswatchdog in (False, True):
            other = self.another(oswatchdog=oswatchdog)
            if not oswatchdog:
                self.run_script('start')
            self.run_script('status')
            self.setting(0)
            self.run_script('start')
            self.run_script('stop')
            self.assertTrue(self.alive(other))
            self.setting(1)
        self.assertEqual(self.called('stop_record.py'), [])

    def test_a_record_that_cannot_be_armed_changes_nothing(self):
        self.recorder(ends=1)
        self.assertEqual(self.run_script('start'), ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])
        self.assertEqual(len(self.called('logger')), 1)
        self.assertEqual(self.run_script('status'), ['armed: %s, 136 s, watchdogd %d' % (TIMER, self.ours())])

    def test_a_watchdogd_that_did_not_start_is_said(self):
        self.recorder()
        open(self.path('fail'), 'w').close()
        self.assertEqual(self.run_script('start'), ['watchdogd did not start; the timer is not armed'])
        self.assertEqual(len(self.called('watchdogd')), 1)
        self.assertEqual(self.called('stop_record.py'), [])


class Installer(Bench):

    def setUp(self):
        super().setUp()
        self.prefix = self.path('prefix')
        self.script = os.path.join(self.prefix, 'opnsense', 'scripts', 'xgs', 'watchdog.sh')
        os.makedirs(os.path.dirname(self.script))

    def stand_in(self, body):
        """watchdog.sh as a stand-in that notes how it was called, and whether it was given descriptor 9."""
        with open(self.script, 'w', newline='\n') as handle:
            handle.write('#!/bin/sh\necho "watchdog.sh $*" >> "%s"\n'
                         'if (true >&9) 2>/dev/null; then echo "9 open" >> "%s"; else echo "9 closed" >> "%s"; fi\n'
                         '%s\n' % (self.calls, self.calls, self.calls, body))

    def install(self):
        """The install's lines, under the install's own set -e, with descriptor 9 open as an update has
        it, and a line after them that says the install went on."""
        text = 'set -e\nexec 9> "%s"\n%secho "the install goes on"\n' % (self.path('lock'), installer_lines())
        done = subprocess.run(['/bin/sh', '-c', text], env=dict(os.environ, PREFIX=self.prefix),
                              capture_output=True, text=True, errors='replace', timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        said = done.stdout.splitlines()
        self.assertEqual((said[0], said[-1]), ('== hardware watchdog ==', 'the install goes on'), said)
        return said[1:-1]

    def test_watchdog_sh_start_once_with_nine_closed(self):
        self.stand_in('echo "armed: %s, 136 s, watchdogd 4242"' % TIMER)
        self.assertEqual(self.install(), ['   armed: %s, 136 s, watchdogd 4242' % TIMER])
        self.assertEqual(self.called(), ['watchdog.sh start', '9 closed'])

    def test_every_line_it_says_is_said(self):
        self.stand_in('echo "the hardware watchdog is switched off in the settings"\necho "not armed"')
        self.assertEqual(self.install(), ['   the hardware watchdog is switched off in the settings',
                                          '   not armed'])

    def test_an_error_is_said_and_the_install_goes_on(self):
        self.stand_in('echo "watchdog.sh: something went wrong" >&2\nexit 3')
        self.assertEqual(self.install(), ['   watchdog.sh: something went wrong',
                                          '   watchdog.sh start ended with status 3; the install goes on'])

    def test_no_answer_is_said(self):
        self.stand_in('exit 0')
        self.assertEqual(self.install(), ['   watchdog.sh start said nothing'])

    def test_no_script_at_all(self):
        said = self.install()
        self.assertEqual(len(said), 2, said)
        self.assertTrue(said[0].startswith('   ') and 'watchdog.sh' in said[0], said)
        self.assertRegex(said[1], r'^   watchdog\.sh start ended with status [1-9][0-9]*; the install goes on$')

    def test_an_install_then_an_update_arm_it_once(self):
        self.patched(self.script)
        said = self.install()
        pid = self.ours()
        self.assertEqual(said, ['   armed: %s, 136 s, watchdogd %d' % (TIMER, pid)])
        self.assertEqual(self.install(), ['   armed already, watchdogd %d' % pid])
        self.assertEqual(self.called('watchdogd'), ['watchdogd -t 136 -s 1 -I %s' % self.pidfile])
        self.assertTrue(self.alive(pid))
        self.assertNotIn('watchdogd holds 9', self.called())


class Order(unittest.TestCase):
    """Where install.sh arms it: once its pieces are in place, and on every way the run ends after them."""

    def setUp(self):
        with open(INSTALL, encoding='utf-8') as handle:
            self.lines = [line for line in handle.read().splitlines() if not line.lstrip().startswith('#')]

    def at(self, text):
        found = [i for i, line in enumerate(self.lines) if text in line]
        self.assertEqual(len(found), 1, text)
        return found[0]

    def test_once_its_pieces_are_in_place(self):
        arms = self.at('watchdog.sh" start')
        self.assertLess(self.at('for f in apply.php '), arms)
        for script in ('watchdog.sh', 'stop_record.py'):
            self.assertIn(script, re.split(r'[\s;]+', self.lines[self.at('for f in apply.php ')]))
        self.assertLess(self.at('rc.syshook.d/start/08-xgs-watchdog" "${DESTDIR}${PREFIX}'), arms)
        self.assertLess(self.at('rc.syshook.d/stop/23-xgs-watchdog" "${DESTDIR}${PREFIX}'), arms)
        self.assertEqual(self.lines[arms - 2].strip(), HEADING)

    def test_before_every_exit_after_them(self):
        arms = self.at('watchdog.sh" start')
        hooks = self.at('rc.syshook.d/stop/23-xgs-watchdog" "${DESTDIR}${PREFIX}')
        exits = [i for i, line in enumerate(self.lines) if re.match(r'\s*exit\b', line) and i > hooks]
        self.assertTrue(exits)
        self.assertEqual([i for i in exits if i < arms], [])

    def test_right_after_its_hooks(self):
        """Armed before anything else this run does after the hooks - the driver's build, the copies - so
        that no command failing under set -e after them leaves the host unwatched."""
        arms = self.at('watchdog.sh" start')
        hooks = self.at('rc.syshook.d/stop/23-xgs-watchdog" "${DESTDIR}${PREFIX}')
        between = [line.strip() for line in self.lines[hooks + 1:arms] if line.strip()]
        # the gate: on this machine, and left for the appliance in a staged install (DESTDIR)
        self.assertEqual(between, ['rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/05-xgs-watchdog"', GATE,
                                   'echo "== hardware watchdog =="', 'DOGRC=0'])
        self.assertLess(arms, self.at('copy_driver()'))

    def test_the_uninstaller_takes_the_record_away_while_watchdogd_runs(self):
        with open(UNINSTALL, encoding='utf-8') as handle:
            self.lines = [line for line in handle.read().splitlines() if not line.lstrip().startswith('#')]
        record, dog = self.at('stop_record.py" disarm'), self.at('watchdog.sh" stop')
        self.assertLess(record, dog)
        self.assertLess(dog, self.at('rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/watchdog.sh"'))
        # under set -e, and a script that is not there or fails ends nothing
        self.assertTrue(self.lines[record].endswith('|| true'))


if __name__ == '__main__':
    unittest.main(verbosity=1)
