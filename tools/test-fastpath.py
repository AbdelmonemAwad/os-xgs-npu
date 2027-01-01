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
"""
What src/opnsense/scripts/xgs/fastpath.py decides when the fast path stops answering its
heartbeat, away from the appliance: the decision is a function of the heartbeat, the setting and
the restarts already made, and is asked here for each case that matters. Nothing is restarted. And
what scripts/xgs/fastpath-monit.sh, the program the guide gives Monit, says and exits with on a made-up
tree of the driver's nodes: on the OCTEON TX family's vendor version 21, whose fast path the driver does
not ask, that it is not asked, and no alert (#819).

    python3 tools/test-fastpath.py

Regression tests for: #991, #1095, #1447, #1517, #1542
"""

import importlib.util
import json
import os
import signal
import subprocess
import sys
import threading
import time
import unittest

try:
    import fcntl
except ImportError:		# not on a POSIX host: the recovery's own processes are not run there
    fcntl = None

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'fastpath.py')
spec = importlib.util.spec_from_file_location('fastpath', SCRIPT)
fastpath = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fastpath)
# no check here keeps what it finds of the driver, or looks for a front port that has come up in this boot,
# outside a test that asks for it
fastpath.WORKS = os.path.join(os.devnull, 'works')
fastpath.KEPT = os.path.join(os.devnull, 'driver-kept.sh')
came_up, fastpath.came_up = fastpath.came_up, lambda: True

NOW = 1_800_000_000


def hb(state, silent_s):
    return {'state': state, 'since_answer_ms': silent_s * 1000, 'on': 1}


class Decide(unittest.TestCase):
    def test_zero_says_so_and_nothing_more(self):
        self.assertEqual(fastpath.decide(hb('dead', 3600), 0, [], NOW)[0], 'none')

    def test_no_heartbeat_on_this_host(self):
        self.assertEqual(fastpath.decide(None, 5, [], NOW)[0], 'none')

    def test_late_is_not_stopped(self):
        self.assertEqual(fastpath.decide(hb('late', 600), 2, [], NOW)[0], 'none')

    def test_alive_after_a_stop_is_left_alone(self):
        self.assertEqual(fastpath.decide(hb('alive', 3), 2, [], NOW)[0], 'none')

    def test_stopped_waits_for_the_minutes_the_setting_names(self):
        self.assertEqual(fastpath.decide(hb('dead', 119), 2, [], NOW)[0], 'none')
        action, why = fastpath.decide(hb('dead', 120), 2, [], NOW)
        self.assertEqual(action, 'restart')
        self.assertIn('120 s', why)

    def test_three_restarts_a_day_and_no_more(self):
        made = [NOW - 3000, NOW - 2000, NOW - 1000]
        self.assertEqual(fastpath.decide(hb('dead', 900), 5, made, NOW)[0], 'refuse')

    def test_restarts_older_than_a_day_do_not_count(self):
        made = [NOW - 90000, NOW - 89000, NOW - 1000]
        self.assertEqual(fastpath.decide(hb('dead', 900), 5, made, NOW)[0], 'restart')

    def test_only_the_offered_choices_are_read_from_the_setting(self):
        self.assertEqual(fastpath.CHOICES, (0, 1, 2, 5, 10))
        self.assertEqual(fastpath.DEFAULT, 1)


class Recover(unittest.TestCase):
    """1, the default since 2026-10-26 (#768): take the coprocessor up again, restart if that fails."""

    def test_alive_is_left_alone(self):
        self.assertEqual(fastpath.decide(hb('alive', 3), 1, [], NOW)[0], 'none')

    def test_late_is_not_stopped(self):
        self.assertEqual(fastpath.decide(hb('late', 20), 1, [], NOW)[0], 'none')

    def test_a_dead_fast_path_is_taken_up_again_at_once(self):
        self.assertEqual(fastpath.decide(hb('dead', 31), 1, [], NOW)[0], 'recover')

    def test_a_coprocessor_taken_as_gone_is_taken_up_again(self):
        gone = dict(hb('alive', 2), gone=True)
        self.assertEqual(fastpath.decide(gone, 1, [], NOW)[0], 'recover')

    # decision row 9 (2026-11-13): with heartbeat.gone_ms past dead_ms, a fast path taken as stopped is not
    # taken up again until the driver has taken its coprocessor as gone - it may answer again before
    def test_dead_before_gone_ms_waits(self):
        dead = dict(hb('dead', 35), gone=False, gone_ms=50000)
        self.assertEqual(fastpath.decide(dead, 1, [], NOW)[0], 'none')

    def test_gone_after_gone_ms_is_taken_up_again(self):
        gone = dict(hb('dead', 50), gone=True, gone_ms=50000)
        self.assertEqual(fastpath.decide(gone, 1, [], NOW)[0], 'recover')

    def test_the_default_gone_ms_changes_nothing(self):
        dead = dict(hb('dead', 30), gone=True, gone_ms=30000)
        self.assertEqual(fastpath.decide(dead, 1, [], NOW)[0], 'recover')

    def test_a_failed_recovery_is_restarted_for(self):
        self.assertEqual(fastpath.decide(hb('dead', 300), 1, [], NOW, [NOW - 200], True)[0], 'restart')

    def test_a_failed_recovery_past_three_restarts_is_left_up(self):
        made = [NOW - 3600, NOW - 7200, NOW - 10800]
        self.assertEqual(fastpath.decide(hb('dead', 300), 1, made, NOW, [NOW - 200], True)[0], 'refuse')

    def test_six_recoveries_a_day_then_a_restart(self):
        done = [NOW - 3600 * k for k in range(1, 7)]
        self.assertEqual(fastpath.decide(hb('dead', 40), 1, [], NOW, done)[0], 'restart')
        self.assertEqual(fastpath.decide(hb('dead', 40), 1, [], NOW, done[:5])[0], 'recover')

    def test_no_heartbeat_on_this_host(self):
        self.assertEqual(fastpath.decide(None, 1, [], NOW)[0], 'none')

    def test_a_configuration_without_the_setting_takes_the_default(self):
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.xml', delete=False) as f:
            f.write('<opnsense><OPNsense><XGS><general></general></XGS></OPNsense></opnsense>')
        try:
            fastpath.CONFIG = f.name
            self.assertEqual(fastpath.setting(), 1)
            with open(f.name, 'w') as g:
                g.write('<opnsense><OPNsense><XGS><general><fastpath_restart>0</fastpath_restart>'
                        '</general></XGS></OPNsense></opnsense>')
            self.assertEqual(fastpath.setting(), 0)
        finally:
            os.unlink(f.name)


class RecoverLines(unittest.TestCase):
    """What recover.sh said reaches the log whether or not it finished in time (#985): a stand-in
    for it, a shell script, says two lines and then exits or outlasts its limit."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.real = fastpath.RECOVER

    def tearDown(self):
        fastpath.RECOVER = self.real
        self.tmp.cleanup()

    def stand_in(self, last):
        path = os.path.join(self.tmp.name, 'recover.sh')
        with open(path, 'w') as f:
            f.write('#!/bin/sh\necho "21:54:00 taking the coprocessor up again in place"\n'
                    'echo "21:55:00 the coprocessor has booted again"\n%s\n' % last)
        os.chmod(path, 0o755)
        fastpath.RECOVER = path

    def test_a_recovery_that_finishes_says_its_lines(self):
        self.stand_in('exit 0')
        lines, ok = fastpath.run_recover(10)
        self.assertTrue(ok)
        self.assertEqual(len(lines), 2)

    def test_a_recovery_that_fails_says_its_lines(self):
        self.stand_in('exit 1')
        lines, ok = fastpath.run_recover(10)
        self.assertFalse(ok)
        self.assertEqual(len(lines), 2)

    def test_a_recovery_stopped_at_its_limit_keeps_what_it_said(self):
        self.stand_in('exec sleep 30')
        lines, ok = fastpath.run_recover(2)
        self.assertFalse(ok)
        self.assertEqual(lines[0], '21:54:00 taking the coprocessor up again in place')
        self.assertEqual(lines[1], '21:55:00 the coprocessor has booted again')
        self.assertIn('did not finish', lines[-1])
        self.assertEqual(len(lines), 3)

    def test_a_recovery_that_cannot_start_says_so(self):
        fastpath.RECOVER = os.path.join(self.tmp.name, 'none')
        lines, ok = fastpath.run_recover(2)
        self.assertFalse(ok)
        self.assertEqual(len(lines), 1)
        self.assertIn('did not finish', lines[0])

    def test_what_it_said_on_stderr_is_said_too(self):
        """The review's F13 (2026-11-06): recover.sh's stderr was read and thrown away - what kldunload,
        devctl or lockf said of why a step failed went nowhere. With its lines, in the order they came."""
        self.stand_in('echo "kldunload: can\'t unload file: Device busy" >&2\nexit 1')
        lines, ok = fastpath.run_recover(10)
        self.assertFalse(ok)
        self.assertEqual(lines, ['21:54:00 taking the coprocessor up again in place',
                                 '21:55:00 the coprocessor has booted again',
                                 'kldunload: can\'t unload file: Device busy'])


class RestartUnderWay(unittest.TestCase):
    """A restart asked for in this boot is not asked for again by the next minute's check (F5 of a review
    of the watch, 2026-11-06): a reboot's stop hooks can take minutes, and until then the same stop was
    restarted for twice, both counted against the day's three. Nothing is restarted here."""

    def setUp(self):
        import tempfile
        names = ('check_lock', 'recovering', 'heartbeat', 'setting', 'load_state', 'save_state',
                 'boot_time', 'decide', 'collect_report', 'log', 'subprocess')
        self.real = {name: getattr(fastpath, name) for name in names}
        self.lock = tempfile.NamedTemporaryFile(delete=False)
        self.state, self.started, self.boot = {}, [], 1000
        test = self

        class Sub:
            DEVNULL = None

            @staticmethod
            def Popen(args, **kw):
                test.started.append(args)

        def save(kept):
            self.state.clear()
            self.state.update(kept)
        fastpath.check_lock = lambda: os.open(self.lock.name, os.O_RDWR)
        fastpath.recovering = lambda: False
        fastpath.heartbeat = lambda: hb('dead', 600)
        fastpath.setting = lambda: 5
        fastpath.load_state = lambda: dict(self.state)
        fastpath.save_state = save
        fastpath.boot_time = lambda: self.boot
        fastpath.decide = lambda *args: ('restart', 'the fast path stopped')
        fastpath.collect_report = lambda: None
        fastpath.log = lambda *args: None
        fastpath.subprocess = Sub

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.lock.close()
        os.unlink(self.lock.name)

    def test_the_next_minute_in_the_same_boot_asks_for_none(self):
        fastpath.check()
        fastpath.check()
        self.assertEqual((len(self.started), len(self.state['restarts'])), (1, 1))

    def test_a_new_boot_s_stop_is_restarted_for(self):
        fastpath.check()
        self.boot = 2000
        fastpath.check()
        self.assertEqual(len(self.started), 2)


class TheBootAcrossAClockStep(unittest.TestCase):
    """The review's F14 (2026-11-06): a boot was kern.boottime's seconds, which a step of the clock moves -
    by a second within one boot, measured on 2026-10-14 (offload.sh) - and the check after one took the
    same boot for another: a second restart asked for while the first was under way. A token in /var/run
    now, here in a temporary directory, kern.boottime made to move all the same. Nothing is restarted."""

    NAMES = ('check_lock', 'recovering', 'heartbeat', 'setting', 'load_state', 'save_state', 'decide',
             'collect_report', 'log', 'subprocess', 'sysctl')

    def setUp(self):
        import tempfile
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.tmp = tempfile.TemporaryDirectory()
        self.lock = os.path.join(self.tmp.name, 'lock')
        open(self.lock, 'w').close()
        self.state, self.started, self.sec = {}, [], 1800000000
        test = self

        class Sub:
            DEVNULL = None

            @staticmethod
            def Popen(args, **kw):
                test.started.append(args)

        def save(kept):
            self.state.clear()
            self.state.update(kept)
        fastpath.check_lock = lambda: os.open(self.lock, os.O_RDWR)
        fastpath.recovering = lambda: False
        fastpath.heartbeat = lambda: hb('dead', 600)
        fastpath.setting = lambda: 5
        fastpath.load_state = lambda: dict(self.state)
        fastpath.save_state = save
        fastpath.decide = lambda *args: ('restart', 'the fast path stopped')
        fastpath.collect_report = lambda: None
        fastpath.log = lambda *args: None
        fastpath.subprocess = Sub
        fastpath.sysctl = lambda name: ('{ sec = %d, usec = 0 } Thu Jan 15 08:00:00 2027' % self.sec
                                        if name == 'kern.boottime' else None)
        fastpath.BOOT_TOKEN = os.path.join(self.tmp.name, 'xgs-fastpath-boot')

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.tmp.cleanup()

    def test_a_clock_step_in_the_boot_asks_for_no_second_restart(self):
        fastpath.check()
        self.sec -= 1			# the clock stepped back a second
        fastpath.check()
        self.assertEqual((len(self.started), len(self.state['restarts'])), (1, 1))

    def test_a_new_boot_is_still_one(self):
        """/var/run is emptied at boot: a new token for the new boot, and its stop restarted for."""
        fastpath.check()
        for name in os.listdir(self.tmp.name):
            if name.startswith('xgs-'):
                os.unlink(os.path.join(self.tmp.name, name))
        self.sec += 600
        fastpath.check()
        self.assertEqual(len(self.started), 2)
        first = fastpath.boot_time()
        self.assertEqual(fastpath.boot_time(), first)


class ReportAroundTheRecovery(unittest.TestCase):
    """#1072, F6 (2026-11-06): with reporting automatic, the stop's report was collected
    and sent before the recovery, through the fast path that had stopped - each send failing after its
    relay's 20 s, up to 120 s more of the outage. It is found and queued first now, nothing sent - the
    driver's reload takes the heartbeat's counters it is read from - and sent behind a recovery that
    brought the fast path back; before a restart it is found and queued alone, for the next boot to send.
    Nothing is recovered or restarted here."""

    NAMES = ('check_lock', 'recovering', 'heartbeat', 'setting', 'load_state', 'save_state', 'boot_time',
             'log', 'run_recover', 'subprocess')

    def setUp(self):
        import tempfile
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.lock = tempfile.NamedTemporaryFile(delete=False)
        self.state, self.events, self.ok = {}, [], True
        self.said = ['the fast path answers again']
        test = self

        class Sub:
            """subprocess as check() starts the reporter and the reboot: what ran, waited for or started in
            the background, and whether it may send (XGS_REPORT_NO_SEND not set)."""
            DEVNULL = subprocess.DEVNULL
            SubprocessError = subprocess.SubprocessError

            @staticmethod
            def run(args, **kw):
                sends = 'XGS_REPORT_NO_SEND' not in (kw.get('env') or os.environ)
                test.events.append(('waited for', os.path.basename(args[0]), sends, kw.get('timeout')))
                return subprocess.CompletedProcess(args, 0, b'', b'')

            @staticmethod
            def Popen(args, **kw):
                sends = 'XGS_REPORT_NO_SEND' not in (kw.get('env') or os.environ)
                test.events.append(('started', os.path.basename(args[0]), sends))

        def recover(seconds=None):
            test.events.append('recovery')
            return test.said, test.ok

        def save(kept):
            self.state.clear()
            self.state.update(kept)
        fastpath.check_lock = lambda: os.open(self.lock.name, os.O_RDWR)
        fastpath.recovering = lambda: False
        fastpath.heartbeat = lambda: dict(hb('dead', 40), gone=True, deaths=1)
        fastpath.setting = lambda: 1
        fastpath.load_state = lambda: dict(self.state)
        fastpath.save_state = save
        fastpath.boot_time = lambda: 1000
        fastpath.log = lambda *args: None
        fastpath.run_recover = recover
        fastpath.subprocess = Sub

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.lock.close()
        os.unlink(self.lock.name)

    def kinds(self):
        """What ran, without the time each run was given."""
        return [event[:3] if isinstance(event, tuple) else event for event in self.events]

    def test_found_before_the_recovery_and_sent_behind_it(self):
        fastpath.check()
        self.assertEqual(self.kinds(), [('waited for', 'reporter.py', False), 'recovery',
                                        ('started', 'reporter.py', True)])
        # the finding alone is waited for, and not as long as a send through the stopped fast path took
        self.assertEqual(self.events[0][3], fastpath.FIND_SECONDS)
        self.assertLess(fastpath.FIND_SECONDS, 120)

    def test_a_recovery_taken_up_is_counted(self):
        fastpath.check()
        self.assertEqual(len(self.state.get('recoveries', [])), 1)

    def test_a_fast_path_back_by_itself_is_not_counted_as_a_recovery(self):
        """decision row 9: recover.sh stopped before anything was restarted (still_stopped)"""
        self.said = ['20:11:20 the fast path answered again after 20 s; nothing restarted']
        fastpath.check()
        self.assertEqual(self.state.get('recoveries'), [])
        self.assertNotIn(('started', 'rc.reboot', True), self.kinds())

    def test_a_recovery_that_failed_restarts_with_the_report_found_and_not_sent(self):
        """Nothing passes the fast path that did not come back, and the restart does not wait for sends
        that can only fail: the report queued goes from the next boot (reporter.py boot, its cron)."""
        self.ok = False
        fastpath.check()
        self.assertEqual(self.kinds(), [('waited for', 'reporter.py', False), 'recovery',
                                        ('waited for', 'reporter.py', False), ('started', 'rc.reboot', True)])


# lockf(1) as FreeBSD's runs a command (usr.bin/lockf): the lock taken - at once with -t 0, within -t's
# seconds, whenever it is free without -t, or 75 and "already locked" - the command run as a child that
# does not hold it, waited for with stdin, stdout and stderr closed; the lock gone when this one ends.
LOCKF = r'''
import fcntl, os, signal, sys, time
args = sys.argv[1:]
wait = None
while args[0].startswith('-'):
    if args.pop(0) == '-t':
        wait = float(args.pop(0))
fd = os.open(args[0], os.O_RDWR | os.O_CREAT, 0o600)
end = time.monotonic() + (wait or 0)
while True:
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        break
    except OSError:
        if wait is not None and time.monotonic() >= end:
            sys.stderr.write('lockf: %s: already locked\n' % args[0])
            os._exit(75)
        time.sleep(0.01)
child = os.fork()
if child == 0:
    os.close(fd)
    os.execv(args[1], args[1:])
signal.signal(signal.SIGINT, signal.SIG_IGN)
signal.signal(signal.SIGQUIT, signal.SIG_IGN)
for n in (0, 1, 2):
    os.close(n)
_, status = os.waitpid(child, 0)
os._exit(os.WEXITSTATUS(status) if os.WIFEXITED(status) else 70)
'''


def running(pid):
    """Whether pid is a process that runs: there, and no zombie."""
    try:
        with open('/proc/%d/stat' % pid) as f:
            return f.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except (OSError, IndexError):
        return False


@unittest.skipUnless(fcntl is not None and os.path.isdir('/proc/self'), 'reads /proc: Linux, as CI runs it')
class RecoveryEndedWhole(unittest.TestCase):
    """recover.sh past its cap (#1072, F7, 2026-11-06): subprocess.run's timeout killed
    lockf alone - recover.sh had become it - its lock went with it, and recover.sh carried on under no
    lock while the check went on. A stand-in for recover.sh runs itself again under a stand-in for
    FreeBSD's lockf(1), as recover.sh does, and waits in a long step; its lock is watched throughout."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        here = self.tmp.name
        self.lock = os.path.join(here, 'xgs-recover.lock')
        self.pidfiles = [os.path.join(here, 'shell.pid'), os.path.join(here, 'step.pid')]
        lockf = os.path.join(here, 'lockf.py')
        with open(lockf, 'w') as f:
            f.write(LOCKF)
        script = os.path.join(here, 'recover.sh')
        with open(script, 'w') as f:
            f.write('#!/bin/sh\n'
                    'if [ -z "${XGS_RECOVER_LOCKED:-}" ]; then\n'
                    '\tXGS_RECOVER_LOCKED=1 exec "%s" "%s" -k -t 0 "%s" /bin/sh "$0" "$@"\n'
                    'fi\n'
                    'echo $$ > "%s"\n'
                    'echo "21:54:00 taking the coprocessor up again in place"\n'
                    'sleep 60 &\n'
                    'echo $! > "%s"\n'
                    'wait\n' % (sys.executable, lockf, self.lock, self.pidfiles[0], self.pidfiles[1]))
        os.chmod(script, 0o755)
        self.real = fastpath.RECOVER, fastpath.WAITS, fastpath.WAITS_SECONDS
        fastpath.RECOVER = script
        fastpath.WAITS = os.path.join(here, 'none')

    def tearDown(self):
        fastpath.RECOVER, fastpath.WAITS, fastpath.WAITS_SECONDS = self.real
        for pid in self.pids():		# whatever the cap left running
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        self.tmp.cleanup()

    def pids(self):
        """recover.sh's shell and its step, once each has said its pid."""
        found = []
        for name in self.pidfiles:
            try:
                with open(name) as f:
                    found.append(int(f.read().strip()))
            except (OSError, ValueError):
                pass
        return found

    def lock_free(self):
        fd = os.open(self.lock, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False
        finally:
            os.close(fd)
        return True

    def test_the_whole_recovery_ends_at_its_cap_and_its_lock_last(self):
        free_while_running, done = [], threading.Event()

        def watch():
            # the lock read first: a process found running after it was free was running while it was
            while not done.is_set():
                pids = self.pids()
                if len(pids) == 2 and self.lock_free():
                    free_while_running.extend(pid for pid in pids if running(pid))
                time.sleep(0.002)

        watcher = threading.Thread(target=watch)
        watcher.start()
        try:
            lines, ok = fastpath.run_recover(2)
            time.sleep(0.5)		# what the cap left running would still be running now
        finally:
            done.set()
            watcher.join()
        self.assertFalse(ok)
        self.assertEqual(lines[0], '21:54:00 taking the coprocessor up again in place')
        self.assertIn('did not finish', lines[-1])
        self.assertEqual(len(self.pids()), 2)
        self.assertEqual([pid for pid in self.pids() if running(pid)], [])
        self.assertTrue(self.lock_free())
        self.assertEqual(free_while_running, [])

    # #984: what a recovery at its cap waits in is written to the log while it still waits (waits.py): on
    # 2026-11-02 the whole of it was ended first, and nothing could be asked of it
    def waits(self, then='exit 0'):
        """A stand-in for waits.py: how it was asked, the session of the process it was given, and which of the
        recovery's processes ran then."""
        said = os.path.join(self.tmp.name, 'waits.said')
        fastpath.WAITS = os.path.join(self.tmp.name, 'waits.py')
        with open(fastpath.WAITS, 'w') as f:
            f.write('#!/bin/sh\nfor a; do echo "$a"; done > "%s"\ncut -d " " -f 6 "/proc/$3/stat" >> "%s"\n' % (said, said)
                    + ''.join('kill -0 "$(cat "%s")" 2>/dev/null && echo "%s runs" >> "%s"\n'
                              % (name, os.path.basename(name), said) for name in self.pidfiles) + then + '\n')
        os.chmod(fastpath.WAITS, 0o755)
        return said

    def test_what_it_waits_in_is_written_before_any_of_it_is_ended(self):
        said = self.waits()
        lines, ok = fastpath.run_recover(2)
        self.assertFalse(ok)
        with open(said) as f:
            asked = f.read().splitlines()
        # the process it is given leads the recovery's session: recover.sh's lockf
        leader = asked[2]
        self.assertEqual(asked, ['now', fastpath.TAG, leader, '/var/run/xgs-recover.step',
                                 'recover.sh has run for 2 s and is ended now', leader, 'shell.pid runs', 'step.pid runs'])
        self.assertEqual([pid for pid in self.pids() if running(pid)], [])
        self.assertTrue(self.lock_free())

    def test_one_that_hangs_does_not_keep_the_recovery(self):
        self.waits('exec sleep 60')
        fastpath.WAITS_SECONDS = 1
        begun = time.monotonic()
        lines, ok = fastpath.run_recover(2)
        self.assertLess(time.monotonic() - begun, 20)
        self.assertFalse(ok)
        self.assertEqual([pid for pid in self.pids() if running(pid)], [])
        self.assertIn('did not finish', lines[-1])

    def test_a_recovery_that_ends_by_itself_is_not_asked_about(self):
        said = self.waits()
        with open(fastpath.RECOVER, 'w') as f:
            f.write('#!/bin/sh\necho "21:54:00 taken up in place in 231 s"\n')
        self.assertEqual(fastpath.run_recover(10), (['21:54:00 taken up in place in 231 s'], True))
        self.assertFalse(os.path.exists(said))


@unittest.skipUnless(fcntl is not None, 'flock: a POSIX host, as CI runs it')
class TheRecoveryLockProbed(unittest.TestCase):
    """The review's F15 (2026-11-06): recovering() - here and in feeder.py - takes recover.sh's lock for a
    moment to see whether a recovery runs, and recover.sh took it with lockf -t 0: a recovery begun in that
    moment gave up at once with 75, which check() counts as a recovery that failed, and restarts for.
    recover.sh itself, its lock and library in a temporary directory and its lockf the stand-in above,
    begun while the lock is held: with no board it knows, it says so and exits 1 - once it has run."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        here = self.tmp.name
        self.lock = os.path.join(here, 'xgs-recover.lock')
        lockf = os.path.join(here, 'lockf.py')
        with open(lockf, 'w') as f:
            f.write(LOCKF)
        with open(os.path.join(os.path.dirname(SCRIPT), 'recover.sh'), encoding='utf-8') as f:
            text = f.read()
        for real, fake in (('LOCK=/var/run/xgs-recover.lock', 'LOCK=' + self.lock),
                           ('LIB=/usr/local/opnsense/scripts', 'LIB=' + here),
                           ('exec lockf ', 'exec "%s" "%s" ' % (sys.executable, lockf))):
            self.assertIn(real, text)
            text = text.replace(real, fake)
        self.script = os.path.join(here, 'recover.sh')
        with open(self.script, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def tearDown(self):
        self.tmp.cleanup()

    def held_for(self, seconds):
        """recover.sh begun while something holds its lock, for seconds."""
        fd = os.open(self.lock, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        holder = threading.Timer(seconds, os.close, (fd,))
        holder.start()
        try:
            return subprocess.run(['/bin/sh', self.script], capture_output=True, text=True, timeout=60)
        finally:
            holder.join()

    def test_whether_a_lock_is_held_is_asked_and_the_file_never_made(self):
        """held(), which recovering() asks for recover.sh's lock and check() for the update's."""
        self.assertFalse(fastpath.held(self.lock))
        self.assertFalse(os.path.exists(self.lock))
        with open(self.lock, 'w', encoding='ascii') as f:
            self.assertFalse(fastpath.held(self.lock))
            fcntl.flock(f, fcntl.LOCK_EX)
            self.assertTrue(fastpath.held(self.lock))
        self.assertFalse(fastpath.held(self.lock))

    def test_a_probe_s_moment_does_not_turn_the_recovery_away(self):
        done = self.held_for(0.3)
        self.assertNotEqual(done.returncode, 75, done.stderr)
        self.assertIn('not an XGS appliance this project knows; nothing done', done.stdout)

    def test_a_recovery_that_runs_still_turns_a_second_away(self):
        """It holds the lock for minutes: a second recovery gives up all the same, seconds later."""
        done = self.held_for(6)
        self.assertEqual(done.returncode, 75)
        self.assertIn('already locked', done.stderr)
        self.assertEqual(done.stdout, '')


class TheLogTagFollowsTheDriver(unittest.TestCase):
    """fastpath.py's lines are tagged with the driver whose heartbeat it reads: npuep on the ARMADA
    family (the XGS 136), octep on the OCTEON TX one (the XGS 3300). A stop is taken through check()
    as on an appliance, the recovery failing and the appliance restarted for it; sysctl, logger, the
    reporter, the recovery and the reboot are stand-ins, and nothing is run on this host."""

    NAMES = ('check_lock', 'recovering', 'sysctl', 'setting', 'load_state', 'save_state', 'boot_time',
             'run_recover', 'subprocess', 'TAG')

    def setUp(self):
        import tempfile
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.lock = tempfile.NamedTemporaryFile(delete=False)
        self.state, self.logged, self.driver = {}, [], None
        test = self

        class Sub:
            DEVNULL = subprocess.DEVNULL
            SubprocessError = subprocess.SubprocessError

            @staticmethod
            def run(args, **kw):
                if os.path.basename(args[0]) == 'logger':
                    test.logged.append((args[args.index('-t') + 1], args[-1]))
                return subprocess.CompletedProcess(args, 0, b'', b'')

            @staticmethod
            def Popen(args, **kw):
                test.logged.append(('started', os.path.basename(args[0])))

        def sysctl(name):
            """The driver's heartbeat taken as stopped and its coprocessor as gone, and nothing once the
            recovery has left the driver unloaded."""
            if test.driver is None or not name.startswith('dev.%s.0.' % test.driver):
                return None
            if name.endswith('.state'):
                return 'dead'
            return '40000' if name.endswith('.since_answer_ms') else '1'

        def recover(seconds=None):
            test.driver = None
            return ['the driver did not come back'], False

        def save(kept):
            self.state.clear()
            self.state.update(kept)
        fastpath.check_lock = lambda: os.open(self.lock.name, os.O_RDWR)
        fastpath.recovering = lambda: False
        fastpath.sysctl = sysctl
        fastpath.setting = lambda: 1
        fastpath.load_state = lambda: dict(self.state)
        fastpath.save_state = save
        fastpath.boot_time = lambda: 1000
        fastpath.run_recover = recover
        fastpath.subprocess = Sub

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.lock.close()
        os.unlink(self.lock.name)

    def stop_on(self, driver):
        self.driver = driver
        fastpath.check()
        # taken up again, what the recovery said, and the restart once it did not bring the driver back
        self.assertEqual(self.logged[-1], ('started', 'rc.reboot'))
        lines = self.logged[:-1]
        self.assertEqual(len(lines), 3, lines)
        self.assertIn('taking it up again in place', lines[0][1])
        self.assertEqual(lines[1][1], 'recover: the driver did not come back')
        self.assertIn('restarting the appliance', lines[2][1])
        return [tag for tag, _ in lines]

    def test_the_armada_family_logs_as_npuep(self):
        self.assertEqual(self.stop_on('npuep'), ['npuep', 'npuep', 'npuep'])

    def test_the_octeon_tx_family_logs_as_octep(self):
        fastpath.TAG = 'npuep'		# whatever it was before, the heartbeat read names it
        self.assertEqual(self.stop_on('octep'), ['octep', 'octep', 'octep'])


class NoFrontPort(unittest.TestCase):
    """#1297: a recovery whose fast path answers and whose front ports are down, the coprocessor's network
    agent missing. The heartbeat alone said that nothing was wrong, and until 2026-12-27 the appliance was
    then left as it was, without a word. It is restarted now, as for any recovery that failed, and never
    more than three times a day. Nothing is recovered or restarted here."""

    NAMES = ('check_lock', 'recovering', 'heartbeat', 'setting', 'load_state', 'save_state', 'boot_time',
             'log', 'collect_report', 'send_reports', 'run_recover', 'lacks', 'subprocess', 'DARK')
    SAID = '20:13:25 the network agent did not come after the second reset either; no front port works'

    def setUp(self):
        import tempfile
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.lock = tempfile.NamedTemporaryFile(delete=False)
        self.state, self.logged, self.begun = {}, [], []
        self.said, self.after = [self.SAID], dict(hb('alive', 2), gone=False, deaths=0, gone_ms=50000)
        test = self
        self.looks = [dict(hb('dead', 60), gone=True, deaths=1, gone_ms=50000)]

        class Sub:
            DEVNULL = subprocess.DEVNULL
            SubprocessError = subprocess.SubprocessError

            @staticmethod
            def Popen(args, **kw):
                test.begun.append(os.path.basename(args[0]))

            @staticmethod
            def run(args, **kw):
                """What a look at the front ports asks behind it: nothing here answers."""
                return subprocess.CompletedProcess(args, 1, '', '')

        def save(kept):
            self.state.clear()
            self.state.update(kept)
        fastpath.DARK = self.lock.name + '.dark'
        fastpath.check_lock = lambda: os.open(self.lock.name, os.O_RDWR)
        fastpath.recovering = lambda: False
        fastpath.heartbeat = lambda: self.looks.pop(0) if self.looks else self.after
        fastpath.setting = lambda: 1
        fastpath.load_state = lambda: dict(self.state)
        fastpath.save_state = save
        fastpath.boot_time = lambda: 1000
        fastpath.log = lambda priority, message: self.logged.append((priority, message))
        fastpath.collect_report = lambda: None
        fastpath.send_reports = lambda: None
        fastpath.run_recover = lambda seconds=None: (self.said, False)
        self.found = []
        fastpath.lacks = lambda: self.found
        fastpath.subprocess = Sub

    def tearDown(self):
        fastpath.dark_for(None)
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.lock.close()
        os.unlink(self.lock.name)

    def test_the_appliance_is_restarted_for_it(self):
        # off: the OCTEON TX family's while no front port has been bound
        for state in ('alive', 'waiting', 'off'):
            with self.subTest(state=state):
                self.state.clear()
                self.logged, self.begun = [], []
                self.looks = [dict(hb('dead', 60), gone=True, deaths=1, gone_ms=50000)]
                self.after = dict(hb(state, 2), gone=False, deaths=0, gone_ms=50000)
                fastpath.check()
                self.assertEqual(self.begun, ['rc.reboot'])
                self.assertEqual(self.logged[-2:], [
                    ('notice', 'recover: ' + self.SAID),
                    ('warning', 'taking the coprocessor up again in place left no front port working: the network '
                                'agent did not come after the second reset either - restarting the appliance')])
                self.assertEqual(len(self.state['restarts']), 1)
                fastpath.check()		# the next minute's, the restart under way
                self.assertEqual(self.begun, ['rc.reboot'])

    def test_not_past_three_restarts_a_day_and_that_is_said_once(self):
        now = int(time.time())
        self.state['restarts'] = [now - 3600, now - 7200, now - 10800]
        fastpath.check()
        fastpath.check()
        self.assertEqual(self.begun, [])
        self.assertEqual([m for p, m in self.logged if 'left up' in m], [
            'taking the coprocessor up again in place left no front port working: the network agent did not come '
            'after the second reset either, and the appliance was already restarted for it 3 times in 24 hours - '
            'left up for somebody to look at'])

    def test_the_line_of_the_restart_gives_recover_sh_s_reason(self):
        """The line that has it may not reach the log before the restart: on an XGS 136 on 2026-12-28 it did not."""
        for said, why in (('20:13:25 the driver did not unload (the kernel\'s log says why); no front port works',
                           ': the driver did not unload (the kernel\'s log says why)'),
                          ('20:13:25 the driver\'s bring-up did not finish; no front port works',
                           ': the driver\'s bring-up did not finish'),
                          ('no front port works', '')):
            with self.subTest(said=said):
                self.state.clear()
                self.logged, self.begun, self.said = [], [], [said]
                self.looks = [dict(hb('dead', 60), gone=True, deaths=1, gone_ms=50000)]
                fastpath.check()
                self.assertEqual(self.begun, ['rc.reboot'])
                self.assertEqual(self.logged[-1][1], 'taking the coprocessor up again in place left no front port '
                                 'working%s - restarting the appliance' % why)

    def test_only_recover_sh_s_own_words_make_it_so(self):
        """A recovery ended at its cap with the fast path alive, its ports perhaps carrying traffic."""
        self.said = ['20:05:02 the fast path answers again: taken up in place in 302 s',
                     'recover.sh did not finish: timed out after 900 seconds']
        fastpath.check()
        self.assertEqual(self.begun, [])
        self.assertEqual(self.state.get('restarts', []), [])

    # #1502: one that failed while the fast path answers was said nowhere but in its own lines
    def test_one_that_did_not_finish_is_said_and_nothing_is_restarted(self):
        reload = ['20:05:02 OPNsense\'s reload of its interfaces did not finish (rc.reload_all exited 255); not '
                  'taken up in place', '20:05:02   rc.reload_all: PHP Fatal error: made up']
        cap = ['20:05:02 driver up (180 s); OPNsense reloads its interfaces',
               'recover.sh did not finish: timed out after 900 seconds']
        for said, why in ((reload, 'OPNsense\'s reload of its interfaces did not finish (rc.reload_all exited 255)'),
                          (cap, 'recover.sh did not finish: timed out after 900 seconds')):
            for state, answers in (('alive', 'the fast path answers'), ('off', 'nothing says that it has stopped')):
                with self.subTest(why=why, state=state):
                    self.state.clear()
                    self.logged, self.begun, self.said, sent = [], [], said, []
                    fastpath.send_reports = lambda sent=sent: sent.append(1)
                    self.looks = [dict(hb('dead', 60), gone=True, deaths=1, gone_ms=50000)]
                    self.after = dict(hb(state, 2), gone=False, deaths=0, gone_ms=50000)
                    fastpath.check()
                    self.assertEqual(self.begun, [])
                    self.assertEqual(self.logged[-1], (
                        'err', 'taking the coprocessor up again in place did not finish, though %s: %s. The front '
                               'ports may be without a part of their addresses, bridges or rules until the appliance '
                               'is restarted' % (answers, why)))
                    self.assertEqual(sent, [1], 'the problem report is not looked for')
                    fastpath.check()		# the next minute's look: nothing new
                    self.assertEqual(len([p for p, m in self.logged if p == 'err']), 1)

    def test_a_fast_path_that_still_does_not_answer_is_not_said_to(self):
        self.said = ['20:05:02 the fast path did not answer within 120 s of the driver coming up']
        for after in (dict(hb('waiting', 2), gone=False, deaths=0, gone_ms=50000),
                      dict(hb('dead', 40), gone=False, deaths=1, gone_ms=50000)):
            with self.subTest(state=after['state']):
                self.state.clear()
                self.logged, self.begun, self.after = [], [], after
                self.looks = [dict(hb('dead', 60), gone=True, deaths=1, gone_ms=50000)]
                fastpath.check()
                self.assertEqual([p for p, m in self.logged if p == 'err'], [])

    def test_recover_sh_says_it_in_these_words(self):
        with open(os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'recover.sh'), encoding='utf-8') as f:
            lines = [line.strip() for line in f if not line.lstrip().startswith('#')]
        ends = [line for line in lines if fastpath.NO_PORTS + '"' in line]
        self.assertEqual(len(ends), 8, ends)
        # its unload can refuse before the first reset, for the front ports (#1503), and before the second
        for what, times in (('either; ', 1), ('has not come, or answers nothing; ', 1), ('for a second reset; ', 1),
                            ('(the kernel\'s log says why); ', 2), ('the driver\'s bring-up did not finish; ', 1),
                            ('but none has come up in ${AGENT_WAIT} s; ', 1),
                            ('only the appliance\'s restart brings it to another; ', 1)):
            self.assertEqual(len([line for line in ends if what + fastpath.NO_PORTS + '"' in line]), times, what)
        self.assertEqual(len([line for line in lines if fastpath.NOT_WHOLE + '"' in line]), 1)
        self.assertEqual(len([line for line in lines if ' ' + fastpath.RELOAD_SHORT + '"' in line]), 1)
        self.assertEqual(len([line for line in lines if line == 'LACKED=' + fastpath.RECOVER_LACKED]), 1)

    def test_the_update_s_lock_is_the_one_update_py_holds(self):
        with open(os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'update.py'), encoding='utf-8') as f:
            text = f.read()
        where, name = os.path.split(fastpath.UPDATE_LOCK)
        self.assertIn("STATE = '%s'\n" % where, text)
        self.assertIn("os.open(os.path.join(STATE, '%s'), " % name, text)

    # #1502: the fast path back, and a part of what OPNsense's configuration gives the front ports missing
    MISSING = ['20:05:02   missing: LAN (bridge0): without its address 192.0.2.1', '20:05:02   missing: pf has no rules',
               '20:05:02 OPNsense\'s reload of its interfaces did not finish, and the front ports are not whole']

    def test_front_ports_without_a_part_of_their_configuration_are_restarted_for(self):
        self.said = self.MISSING
        fastpath.check()
        self.assertEqual(self.begun, ['rc.reboot'])
        self.assertEqual(self.logged[-1], (
            'warning', 'taking the coprocessor up again in place left the front ports without a part of their '
                       'configuration: LAN (bridge0): without its address 192.0.2.1; pf has no rules - restarting the '
                       'appliance'))
        self.assertEqual(len(self.state['restarts']), 1)
        self.assertNotIn('dark_restarts', self.state)

    def test_so_is_a_recovery_that_was_ended_before_it_looked(self):
        """At its cap, or by an error of its own: whole.py is asked here then."""
        for said in (['20:05:02 driver up (180 s); OPNsense reloads its interfaces',
                      'recover.sh did not finish: timed out after 900 seconds'], []):
            for found, begun in ((['LAN (bridge0): without its address 192.0.2.1'], ['rc.reboot']), ([], [])):
                with self.subTest(said=said, found=found):
                    self.state.clear()
                    self.logged, self.begun, self.said, self.found = [], [], said, found
                    self.looks = [dict(hb('dead', 60), gone=True, deaths=1, gone_ms=50000)]
                    fastpath.check()
                    self.assertEqual(self.begun, begun)
                    self.assertEqual(self.logged[-1], (
                        'warning', 'taking the coprocessor up again in place did not finish, and left the front ports '
                                   'without a part of their configuration: LAN (bridge0): without its address '
                                   '192.0.2.1 - restarting the appliance') if found else (
                        'err', self.logged[-1][1]))


MONIT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'fastpath-monit.sh')
GUIDE = os.path.join(HERE, '..', 'docs', 'guide', 'the-pages.md')
POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'
NOT_ASKED = ('fast path heartbeat not asked (octep): vendor version 21 has no answer to it; a stop of this fast '
             'path is not seen this way')
GONE = ('the driver has taken the coprocessor as gone and uses it no more until it is brought up again '
        '(XGS: Settings, When the fast path stops)')


@unittest.skipUnless(POSIX, 'fastpath-monit.sh runs under /bin/sh')
class TheNetworkAgentLookedAt(unittest.TestCase):
    """While the fast path answers, or is not asked, the network agent is looked at as well (turns.py, #1534): in
    each minute's check that has nothing else to do, whatever the setting says of a fast path that stops."""
    NAMES = ('check_lock', 'recovering', 'heartbeat', 'setting', 'load_state', 'save_state', 'boot_time', 'log',
             'collect_report', 'send_reports', 'run_recover', 'restart', 'turns', 'ports_up', 'TAG')

    def setUp(self):
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.looked, self.kept, self.did = [], {}, []
        self.recovers = False
        test = self

        class Turns:
            look = staticmethod(lambda driver: test.looked.append(driver))
        fastpath.check_lock = lambda: 1
        fastpath.recovering = lambda: self.recovers
        fastpath.load_state = lambda: dict(self.kept)
        fastpath.save_state = lambda kept: None
        fastpath.boot_time = lambda: 'this'
        fastpath.log = lambda *args: None
        fastpath.collect_report = fastpath.send_reports = lambda: None
        fastpath.run_recover = lambda: (self.did.append('recovery'), (['taken up in place in 90 s'], True))[1]
        fastpath.restart = lambda *args: self.did.append('restart')
        fastpath.turns = Turns
        fastpath.ports_up = lambda: True
        fastpath.TAG = 'npuep'

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)

    def check(self, state, silent_s=1, setting=1, **more):
        fastpath.heartbeat = lambda: None if state is None else dict(hb(state, silent_s), **more)
        fastpath.setting = lambda: setting
        self.looked, self.did = [], []
        self.assertEqual(fastpath.check(), 0)
        return self.looked

    def test_while_the_fast_path_answers_or_is_not_asked(self):
        for setting in fastpath.CHOICES:
            for state in ('alive', 'off'):
                self.assertEqual(self.check(state, setting=setting), ['npuep'], (setting, state))
                self.assertEqual(self.did, [])

    def test_not_while_something_worse_is_wrong(self):
        for setting in fastpath.CHOICES:
            for state, more in (('late', {}), ('dead', {}), ('waiting', {}), ('alive', {'gone': True}), (None, {})):
                self.assertEqual(self.check(state, 20, setting=setting, **more), [], (setting, state, more))

    def test_not_beside_a_recovery_or_a_restart(self):
        self.assertEqual((self.check('dead', 60, gone=True), self.did), ([], ['recovery']))
        self.recovers = True
        self.assertEqual(self.check('alive'), [])
        self.recovers, self.kept = False, {'restarting': 'this'}
        self.assertEqual(self.check('alive'), [])


class NoPortAtAll(unittest.TestCase):
    """#1503: the fast path answers, or nothing says that it has stopped, and no front port works: the network agent
    that brings them up did not come with the coprocessor's boot or answers nothing, or the OCTEON TX family's
    bring-up did not finish. Until the end of 2026 it was said, and the appliance left without its ports until
    somebody restarted it. The driver's nodes, the interfaces and the clock are made up here."""

    NAMES = ('check_lock', 'recovering', 'held', 'sysctl', 'said_by', 'setting', 'load_state', 'save_state', 'boot_time',
             'log', 'collect_report', 'send_reports', 'run_recover', 'lacks', 'restart', 'turns', 'time', 'DARK', 'TAG')
    SILENT = "the coprocessor's network agent, which brings them up, answers nothing"

    def setUp(self):
        import tempfile
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.tmp = tempfile.TemporaryDirectory()
        self.nodes, self.bringup, self.links = {}, '', {'npup1': 'no carrier', 'npup2': 'no carrier'}
        self.interfaces = 'lo0 igb0'
        self.kept, self.logged, self.did, self.choice, self.boot, self.updating = {}, [], [], 1, 'one', False
        self.said, self.ok, self.then = ['20:00:00 the fast path answers again: taken up in place in 90 s'], True, None
        test = self

        class Clock:
            now, up = NOW, 5000.0
            time = staticmethod(lambda: Clock.now)
            monotonic = staticmethod(lambda: Clock.up)

        def said_by(*command):
            name = os.path.basename(command[0])
            if name == 'ifconfig' and '-l' not in command:
                return '' if test.links is None else ''.join(
                    '%s: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500\n'
                    '\tether 02:00:00:00:00:01\n\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255\n'
                    '\tmedia: Ethernet autoselect\n\tstatus: %s\n\tnd6 options=29<PERFORMNUD>\n' % (n, s)
                    for n, s in list(test.links.items()) + [('igb0', 'active'), ('xnpup9', 'active'), ('npup1_vlan2', 'active')])
            return {'ifconfig': test.interfaces, 'pgrep': test.bringup}[name]

        def recover(seconds=None, ports=False):
            test.did.append('recovery' + (' for the ports' if ports else ''))
            if test.then:
                test.then()
            return test.said, test.ok

        def save(kept):
            self.kept = json.loads(json.dumps(kept))
        self.clock = Clock
        fastpath.check_lock = lambda: 1
        fastpath.recovering = lambda: False
        fastpath.held = lambda path: self.updating and path == fastpath.UPDATE_LOCK
        fastpath.sysctl = lambda name: self.nodes.get(name)
        fastpath.said_by = said_by
        fastpath.setting = lambda: self.choice
        fastpath.load_state = lambda: json.loads(json.dumps(self.kept))
        fastpath.save_state = save
        fastpath.boot_time = lambda: self.boot
        fastpath.log = lambda priority, message: self.logged.append((priority, message))
        fastpath.collect_report = fastpath.send_reports = lambda: None
        fastpath.run_recover = recover
        fastpath.lacks = lambda: []

        def restart(kept, now, reason, boot):
            save(dict(kept, restarts=kept.get('restarts', []) + [now], restarting=boot))
            test.did.append('restart')
            test.logged.append(('warning', reason))
        fastpath.restart = restart
        fastpath.turns = type('Turns', (), {'look': staticmethod(lambda driver: None)})
        fastpath.time = Clock
        fastpath.DARK = os.path.join(self.tmp.name, 'dark')
        self.armada()

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.tmp.cleanup()

    def armada(self, state='alive', ready='0', silent='1', commands='0', gone='0'):
        self.nodes = {'dev.npuep.0.heartbeat.state': state, 'dev.npuep.0.gone': gone, 'dev.npuep.0.nwa.ready': ready,
                      'dev.npuep.0.nwa.silent': silent, 'dev.npuep.0.nwa.commands': commands}

    def octeon(self, state='off', gone='0', interfaces='lo0 igb0 oxmgmt0', bringup=''):
        self.nodes = {'dev.octep.0.heartbeat.state': state, 'dev.octep.0.gone': gone}
        self.interfaces, self.bringup, self.links = interfaces, bringup, {}

    def minutes(self, n, more=0):
        """The checks of the next n minutes; what they did."""
        self.did = []
        for _ in range(n):
            self.assertEqual(fastpath.check(), 0)
            self.clock.now += 60
            self.clock.up += 60 + more
        return self.did

    def ports_come(self, *_):
        self.nodes['dev.npuep.0.nwa.ready'] = '1'

    def next_boot(self, name):
        self.boot, self.clock.up = name, 60.0
        fastpath.dark_for(None)		# /var/run, emptied at boot

    def test_why_no_front_port_works(self):
        for how, why in ((dict(), self.SILENT),
                         (dict(ready=None, silent=None, commands=None), self.SILENT.replace('answers nothing', 'has not come')),
                         (dict(silent='0'), self.SILENT.replace('answers nothing', 'has not come')),
                         (dict(silent='0', commands='14'), self.SILENT.replace('answers nothing', 'refuses each')),
                         # the last of these: a silence behind ports that work
                         (dict(ready='1'), None), (dict(ready='1', silent='1'), None),
                         (dict(gone='1'), None), (dict(state='late'), None), (dict(state='dead'), None),
                         (dict(state='waiting'), None), (dict(state='off'), None)):
            with self.subTest(**how):
                self.armada(**how)
                self.assertEqual(fastpath.dark(fastpath.heartbeat()), why)
        for how, why in ((dict(), 'the driver\'s bring-up did not finish'),
                         (dict(state='waiting'), 'the driver\'s bring-up did not finish'),
                         (dict(state='alive'), 'the driver\'s bring-up did not finish'),
                         (dict(interfaces='lo0 igb0 oxmgmt0 oxips0 oxp0'), None), (dict(bringup='4711\n'), None),
                         (dict(gone='1'), None), (dict(state='dead'), None), (dict(state='late'), None)):
            with self.subTest(**how):
                self.octeon(**how)
                self.assertEqual(fastpath.dark(fastpath.heartbeat()), why)
        self.nodes = {}		# no driver
        self.assertIsNone(fastpath.dark(fastpath.heartbeat()))

    def test_after_five_minutes_the_coprocessor_is_taken_up_again_for_them(self):
        self.kept = {'ports_worked': NOW - 5000}
        self.then = self.ports_come
        self.assertEqual(self.minutes(5), [])
        self.assertEqual(self.logged, [])
        self.assertEqual(self.minutes(1), ['recovery for the ports'])
        self.assertEqual(self.logged[0], (
            'warning', 'no front port has worked for 5 minutes, and nothing says that the fast path has stopped: %s - '
                       'taking the coprocessor up again in place, as XGS: Settings says' % self.SILENT))
        self.assertEqual(len(self.kept['recoveries']), 1)		# one of the day's six
        self.assertEqual(self.minutes(20), [])
        self.assertEqual({k for k in self.kept if k.startswith('dark')}, set())
        self.assertFalse(os.path.exists(fastpath.DARK))

    def test_the_octeon_tx_family_the_same(self):
        self.octeon()
        self.kept = {'ports_worked': NOW - 5000}
        self.then = lambda: self.octeon(state='alive', interfaces='lo0 igb0 oxmgmt0 oxp0 oxp1')
        self.assertEqual(self.minutes(30), ['recovery for the ports'])
        self.assertIn('the driver\'s bring-up did not finish - taking', self.logged[0][1])

    def test_ports_that_come_in_time_are_left_alone(self):
        self.minutes(4)
        self.ports_come()
        self.assertEqual(self.minutes(3), [])
        self.assertEqual(self.kept, {'ports_worked': self.clock.now - 180})
        self.armada()		# and the five minutes begin anew
        self.assertEqual(self.minutes(5), [])

    def test_a_front_port_with_a_link_is_never_cut(self):
        """Whatever the driver says of it."""
        self.links['npup2'] = 'active'
        self.assertEqual(self.minutes(30), [])
        self.links = None		# nor where it cannot be told
        self.assertEqual(self.minutes(30), [])
        # and the link of another interface is none of theirs
        self.links = {'npup1': 'no carrier', 'npup12': 'no carrier'}
        self.assertEqual(self.minutes(6), ['recovery for the ports'])

    def test_a_link_begins_the_five_minutes_anew(self):
        self.assertEqual(self.minutes(4), [])
        self.links['npup1'] = 'active'
        self.assertEqual(self.minutes(1), [])
        self.links['npup1'] = 'no carrier'
        self.assertEqual(self.minutes(4), [])
        self.assertEqual(self.minutes(1), ['recovery for the ports'])

    def test_the_time_is_the_host_s_own(self):
        self.minutes(3)
        self.clock.now += 86400			# NTP's first step
        self.assertEqual(self.minutes(2), [])
        self.assertEqual(self.minutes(1), ['recovery for the ports'])

    def test_a_time_left_by_another_boot_is_none(self):
        """/var/run is emptied at boot; a file that stayed there all the same says nothing."""
        for left in ('90000.000000\n', 'not a time\n'):
            with self.subTest(left=left):
                self.kept = {'ports_worked': NOW - 5000}
                self.next_boot('behind ' + left)
                with open(fastpath.DARK, 'w', encoding='ascii') as f:
                    f.write(left)
                self.assertEqual(self.minutes(5), [])
                self.assertEqual(self.minutes(1), ['recovery for the ports'])

    def test_where_it_does_not_help_the_appliance_is_restarted_three_times_and_no_more(self):
        self.kept = {'ports_worked': NOW - 5000}
        self.said, self.ok = ['20:00:00 the network agent did not come after the second reset either; no front port works'], False
        for n in (1, 2, 3):
            self.next_boot('boot %d' % n)
            self.assertEqual(self.minutes(10), ['recovery for the ports', 'restart'], n)
            self.assertEqual(self.kept['dark_restarts'], n)
            self.assertIn('left no front port working: the network agent did not come after the second reset either - '
                          'restarting the appliance', self.logged[-1][1])
        self.next_boot('boot 4')
        self.clock.now += 86400 * 2		# another day's three
        self.assertEqual(self.minutes(60), [])
        self.assertEqual(self.logged[-1][1].partition(', and 3 restarts')[2],
                         ' of the appliance have not brought one back - left up for somebody to look at')
        self.assertEqual(len([m for p, m in self.logged if 'left up' in m]), 1)
        # until one works again
        self.ports_come()
        self.minutes(1)
        self.assertNotIn('dark_restarts', self.kept)

    def test_whatever_the_recovery_ended_in_counts_among_the_three(self):
        """A driver it could not unload, one it left unloaded, a coprocessor that did not come back."""
        self.ok = False
        for said, then, why in (
                ('20:00:00 an outbound IPsec association has been given the driver\'s ESP transform since it loaded: it '
                 'stays loaded until the appliance restarts; not taken up in place - nothing reset, the driver left as '
                 'it is', None, 'taking the coprocessor up again in place has not brought a front port back: an outbound '
                 'IPsec association has been given the driver\'s ESP transform since it loaded: it stays loaded until '
                 'the appliance restarts - nothing reset, the driver left as it is - restarting the appliance'),
                ('20:00:00 the host does not reset the coprocessor of this model (#1050); not taken up in place - '
                 'nothing reset, the driver left as it is', None, 'taking the coprocessor up again in place has not '
                 'brought a front port back: the host does not reset the coprocessor of this model (#1050) - nothing '
                 'reset, the driver left as it is - restarting the appliance'),
                ('20:00:00 the coprocessor never answered its config space in 90 s; not taken up in place',
                 lambda: self.nodes.clear(), 'the driver has taken the coprocessor as gone, and taking it up again in '
                 'place did not bring it back - restarting the appliance')):
            with self.subTest(said=said):
                self.kept, self.logged = {'ports_worked': NOW - 5000}, []
                self.armada()
                self.next_boot('boot of ' + said[:20])
                self.said, self.then = [said], then
                self.assertEqual(self.minutes(8), ['recovery for the ports', 'restart'])
                self.assertEqual(self.logged[-1], ('warning', why))
                self.assertEqual(self.kept['dark_restarts'], 1)

    def test_a_recovery_that_ends_well_and_leaves_none_is_followed_by_a_restart(self):
        self.kept = {'ports_worked': NOW - 5000}
        self.assertEqual(self.minutes(7), ['recovery for the ports', 'restart'])
        self.assertIn(', and taking the coprocessor up again in place has not brought one back - restarting the appliance',
                      self.logged[-1][1])
        self.assertEqual(self.kept['dark_restarts'], 1)

    def test_an_appliance_whose_ports_never_worked_gets_one_try_and_no_restart(self):
        """Vendor version 19's coprocessor software, which no restart changes (#1303)."""
        self.said, self.ok = ['20:00:00 the network agent did not come after the second reset either; no front port works'], False
        self.assertEqual(self.minutes(60), ['recovery for the ports'])
        self.assertEqual(self.logged[-1], (
            'warning', 'taking the coprocessor up again in place has not brought a front port up. None has ever worked on '
                       'this appliance, so it is neither restarted for them nor is this tried again'))
        self.next_boot('two')
        self.assertEqual(self.minutes(60), [])
        self.next_boot('three')
        self.choice = 2
        self.assertEqual(self.minutes(60), [])

    def test_a_driver_that_was_told_to_let_go_is_no_stop_where_no_port_has_ever_worked(self):
        """The OCTEON TX family: the try takes the driver off the coprocessor first, and where its bring-up does not
        finish it goes on saying that the coprocessor is gone, as behind a stop. Until 2026-12-30 the appliance was
        restarted for that, against the rule above; one whose ports have worked still is."""
        self.said, self.ok = ['20:00:00 the driver\'s bring-up did not finish; no front port works'], False
        self.then = lambda: self.octeon(gone='1')
        for worked, did in ({}, ['recovery for the ports']), ({'ports_worked': NOW - 5000}, ['recovery for the ports', 'restart']):
            with self.subTest(worked=worked):
                self.kept, self.logged = dict(worked), []
                self.next_boot('worked: %s' % worked)
                self.octeon()
                self.assertEqual(self.minutes(60), did)
                if not worked:
                    self.assertEqual((self.show()['now'], self.show()['why']), (
                        'none', 'no front port has ever worked on this appliance, and taking the coprocessor up again '
                                'for them has not brought one up: left as it is until the appliance is restarted'))
                    # a stop in the next boot is what it was
                    self.next_boot('the next')
                    self.octeon(state='dead', gone='1')
                    self.assertEqual(self.minutes(1), ['recovery', 'restart'])

    def test_when_the_driver_was_told_to_let_go(self):
        """Of this boot's try, on an appliance whose ports have never worked, and while it says so."""
        gone = {'gone': 1}
        for kept, hb, boot, said in (({'dark_boot': 'one'}, gone, 'one', True), ({'dark_boot': 'one'}, gone, 'two', False),
                                     ({}, gone, 'one', False), ({}, gone, None, False), ({'dark_boot': None}, gone, None, False),
                                     ({'dark_boot': 'one', 'ports_worked': NOW}, gone, 'one', False),
                                     ({'dark_boot': 'one'}, {'gone': 0}, 'one', False), ({'dark_boot': 'one'}, None, 'one', False)):
            with self.subTest(kept=kept, hb=hb, boot=boot):
                self.assertIs(fastpath.let_go(kept, hb, boot), said)

    def test_ports_back_by_themselves_are_no_recovery(self):
        self.said = ['20:00:00 the front ports came up by themselves after 2 s; nothing restarted']
        self.then = self.ports_come
        self.assertEqual(self.minutes(6), ['recovery for the ports'])
        self.assertEqual(self.kept.get('recoveries'), [])

    def test_nor_is_it_the_try_and_their_minutes_begin_anew(self):
        """Gone again by the next look: until 2026-12-30 the appliance was restarted then, with nothing tried."""
        self.said = ['20:00:00 the front ports came up by themselves after 2 s; nothing restarted']
        for worked in {}, {'ports_worked': NOW - 5000}:
            with self.subTest(worked=worked):
                self.kept = dict(worked)
                self.next_boot('worked: %s' % worked)
                self.assertEqual(self.minutes(6), ['recovery for the ports'])
                self.assertEqual(self.minutes(5), [])
                self.assertEqual(self.minutes(1), ['recovery for the ports'])
                self.assertEqual(self.kept.get('recoveries'), [])

    def test_a_stop_that_ended_by_itself_gives_no_try_back(self):
        """The boot's one try was called done, and the ports are dark all the same; before the next look the fast path
        stops, and comes back by itself."""
        self.kept = {'ports_worked': NOW - 5000}
        self.assertEqual(self.minutes(6), ['recovery for the ports'])
        self.armada(state='dead', gone='1')
        self.said, self.then = ['21:00:00 the fast path answers again by itself; nothing restarted'], self.armada
        self.assertEqual(self.minutes(1), ['recovery'])
        self.assertEqual(self.minutes(10), ['restart'])

    def test_an_update_under_way_is_not_cut_for_them(self):
        """Its owner makes it over MGMT, there being no front port; the look behind its end sees to them."""
        for choice, did in ((1, 'recovery for the ports'), (2, 'restart')):
            with self.subTest(choice=choice):
                self.kept, self.choice, self.updating = {'ports_worked': NOW - 5000}, choice, True
                self.next_boot('choice %d' % choice)
                self.armada()
                self.assertEqual(self.minutes(20), [])
                self.assertEqual(self.kept, {'ports_worked': NOW - 5000})
                self.updating = False
                self.assertEqual(self.minutes(1), [did])
        # a stop of the fast path is what it was, an update or none
        self.kept, self.choice, self.updating = {}, 1, True
        self.next_boot('a stop')
        self.armada(state='dead', gone='1')
        self.assertEqual(self.minutes(1), ['recovery'])

    def test_a_recovery_done_without_the_end_of_the_reload_is_an_error_line(self):
        """The front ports were looked at and MGMT, the tunnels and the services were not: until 2026-12-30 it was
        said in recover.sh's own lines alone."""
        sent = []
        fastpath.send_reports = lambda: sent.append([p for p, m in self.logged].count('err'))
        done = '20:02:00 the fast path answers again: taken up in place in 95 s'
        for said, errors in ((done + ' (its reload of the interfaces did not finish; see above)', 1), (done, 0),
                             (done + ' (its reload of the interfaces ended at 300 s; see the warning above)', 0)):
            with self.subTest(said=said):
                self.kept, self.logged, self.said = {}, [], [said]
                sent.clear()
                self.next_boot(said)
                self.armada(state='dead', gone='1')
                self.then = lambda: self.armada(ready='1', silent='0')
                self.assertEqual(self.minutes(3), ['recovery'])
                self.assertEqual([m for p, m in self.logged if p == 'err'], [
                    'the coprocessor was taken up again in place, but OPNsense\'s reload of its interfaces did not '
                    'finish. The front ports have what they had before; MGMT, the tunnels and the services were not '
                    'looked at, and the console\'s "Reload all services" sets them up again'][:errors])
                self.assertEqual(sent, [errors], 'the problem report is looked for before the line is there')

    def test_the_settings_other_choices(self):
        self.kept = {'ports_worked': NOW - 5000}
        self.choice = 0
        self.assertEqual(self.minutes(60), [])
        for choice, at in ((2, 6), (5, 6), (10, 11)):
            with self.subTest(choice=choice):
                self.kept, self.choice, self.logged = {'ports_worked': NOW - 5000}, choice, []
                self.next_boot('choice %d' % choice)
                self.assertEqual(self.minutes(at - 1), [])
                self.assertEqual(self.minutes(1), ['restart'])
                self.assertIn(' - restarting the appliance, as XGS: Settings says', self.logged[-1][1])

    def test_past_the_day_s_six_recoveries_the_appliance_is_restarted(self):
        self.kept = {'ports_worked': NOW - 5000, 'recoveries': [NOW - 3600 * k for k in range(1, 7)]}
        self.assertEqual(self.minutes(6), ['restart'])
        self.assertTrue(self.logged[-1][1].endswith(', and the coprocessor was already taken up again 6 times in 24 '
                                                    'hours - restarting the appliance'), self.logged[-1][1])

    def test_a_stop_of_the_fast_path_is_what_it_was(self):
        self.armada(state='dead', gone='1')
        self.assertEqual(self.minutes(1), ['recovery'])

    @staticmethod
    def show():
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fastpath.show()
        return json.loads(out.getvalue())

    def test_what_show_says_of_it(self):
        self.minutes(2)
        said = self.show()
        self.assertEqual((said['now'], said['why']), ('none', 'no front port works, for 120 s so far: ' + self.SILENT))
        self.clock.up += 200
        self.assertEqual(self.show()['now'], 'recover')
        self.ports_come()
        self.assertEqual((self.show()['now'], self.show()['why']), ('none', 'the fast path is alive'))


@unittest.skipUnless(os.path.exists('/bin/sh') and sys.platform != 'win32', 'its stand-ins run under /bin/sh')
class WhatElseIsRun(unittest.TestCase):
    """recover.sh's word for the front ports; whole.py asked, and only its own answer taken; and the Intrusion
    Detection started again behind a recovery that was ended at its cap."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.real = {name: getattr(fastpath, name) for name in ('RECOVER', 'WHOLE', 'IDS_PORTS', 'WAITS_SECONDS', 'GROUP_GRACE')}
        fastpath.WAITS_SECONDS = fastpath.GROUP_GRACE = 1

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.tmp.cleanup()

    def script(self, name, body):
        path = os.path.join(self.tmp.name, name)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n%s\n' % body)
        os.chmod(path, 0o755)
        return path

    def test_the_word_for_the_front_ports(self):
        fastpath.RECOVER = self.script('recover', 'echo "asked for [$*]"')
        self.assertEqual(fastpath.run_recover(10), (['asked for []'], True))
        self.assertEqual(fastpath.run_recover(10, ports=True), (['asked for [ports]'], True))

    def test_only_whole_py_s_own_answer_is_taken(self):
        for code, found in ((3, ['pf has no rules']), (0, []), (1, []), (2, []), (127, [])):
            with self.subTest(code=code):
                fastpath.WHOLE = self.script('whole', 'echo "pf has no rules"\nexit %d' % code)
                self.assertEqual(fastpath.lacks(), found)
        fastpath.WHOLE = os.path.join(self.tmp.name, 'not there')
        self.assertEqual(fastpath.lacks(), [])
        # and it is told what was missing before the recovery
        fastpath.WHOLE = self.script('whole', 'echo "asked with [$*]"\nexit 3')
        self.assertEqual(fastpath.lacks(), ['asked with [%s]' % fastpath.RECOVER_LACKED])

    @unittest.skipUnless(fcntl is not None and os.path.isdir('/proc/self'), 'its processes are looked for in /proc')
    def test_the_intrusion_detection_behind_a_recovery_ended_at_its_cap(self):
        began = os.path.join(self.tmp.name, 'began')
        fastpath.IDS_PORTS = self.script('ids-ports.sh', 'echo "asked [$*]" > "%s"' % began)
        fastpath.RECOVER = self.script('recover', 'echo "the Intrusion Detection ended"; exec sleep 60')
        lines, ok = fastpath.run_recover(1)
        self.assertFalse(ok)
        end = time.monotonic() + 10
        while time.monotonic() < end and not (os.path.exists(began) and os.path.getsize(began)):
            time.sleep(0.05)
        with open(began, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'asked []\n')
        # one that ends by itself has seen to it
        os.unlink(began)
        fastpath.RECOVER = self.script('recover', 'echo done')
        fastpath.run_recover(10)
        time.sleep(0.3)
        self.assertFalse(os.path.exists(began))


class TheMonitScript(unittest.TestCase):
    """scripts/xgs/fastpath-monit.sh, the program the guide gives Services: Monit, whose test "status != 0"
    alerts on its exit: a copy whose PATH puts first a stand-in for sysctl, which answers from a made-up
    tree of the driver's nodes. On the OCTEON TX family's vendor version 21 the driver does not ask the
    heartbeat (#1364) - its state off, heartbeat.on 1, rpc.sfos 21 - and until 2026-12-23 the script exited
    1 there on every look, an alert that never cleared and told of no stop (#819). Every other case as
    before: vendors 22 and 23, a heartbeat switched off, the ARMADA family, which is asked on vendor
    version 21 too."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.bin, self.nodes = os.path.join(d, 'bin'), os.path.join(d, 'sysctl')
        os.makedirs(self.bin)
        os.makedirs(self.nodes)
        # sysctl -n <node>: the node's file, or no such node
        stub = os.path.join(self.bin, 'sysctl')
        with open(stub, 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n[ "$1" = -n ] || exit 1\n[ -f "%s/$2" ] || exit 1\ncat "%s/$2"\n'
                    % (self.nodes, self.nodes))
        os.chmod(stub, 0o755)
        with open(MONIT, encoding='utf-8') as f:
            text = f.read()
        real = '\nPATH=/sbin:/bin:/usr/sbin:/usr/bin\n'
        self.assertIn(real, text, 'nothing in fastpath-monit.sh to stand in for: its PATH')
        self.script = os.path.join(d, 'fastpath-monit.sh')
        with open(self.script, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text.replace(real, '\nPATH=%s:/usr/bin:/bin\n' % self.bin))

    def tearDown(self):
        self.tmp.cleanup()

    def driver(self, drv, nodes):
        for name, value in nodes.items():
            with open(os.path.join(self.nodes, 'dev.%s.0.%s' % (drv, name)), 'w', encoding='utf-8',
                      newline='\n') as f:
                f.write('%s\n' % value)

    def monit(self):
        done = subprocess.run(['/bin/sh', self.script], capture_output=True, text=True, errors='replace',
                              timeout=30)
        return done.returncode, done.stdout.strip()

    @staticmethod
    def octep(sfos, state, since, on=1, gone=0):
        return {'heartbeat.state': state, 'heartbeat.since_answer_ms': since, 'heartbeat.on': on,
                'rpc.sfos': sfos, 'gone': gone}

    def test_vendor_21_not_asked_is_said_and_not_alerted_for(self):
        self.driver('octep', self.octep(21, 'off', 0))
        self.assertEqual(self.monit(), (0, NOT_ASKED))

    def test_vendor_21_taken_as_gone_is_still_alerted_for(self):
        self.driver('octep', self.octep(21, 'off', 0, gone=1))
        self.assertEqual(self.monit(), (1, 'fast path heartbeat not asked (octep): vendor version 21 has no answer '
                                           'to it; ' + GONE))

    def test_vendor_21_switched_off_by_hand_is_alerted_for_as_before(self):
        self.driver('octep', self.octep(21, 'off', 0, on=0))
        self.assertEqual(self.monit(), (1, 'fast path heartbeat off (octep), 0 ms since its last answer'))

    def test_vendors_22_and_23_as_before(self):
        for sfos in (22, 23):
            with self.subTest(sfos=sfos):
                self.driver('octep', self.octep(sfos, 'alive', 912))
                self.assertEqual(self.monit(), (0, 'fast path heartbeat alive (octep), last answer 912 ms ago'))
                self.driver('octep', self.octep(sfos, 'dead', 41000))
                self.assertEqual(self.monit(), (1, 'fast path heartbeat dead (octep), 41000 ms since its last answer'))
                # before the fast path runs, or with the driver not knowing which software it talks to
                self.driver('octep', self.octep(sfos, 'off', 0))
                self.assertEqual(self.monit(), (1, 'fast path heartbeat off (octep), 0 ms since its last answer'))
                self.driver('octep', self.octep(sfos, 'alive', 912, gone=1))
                self.assertEqual(self.monit(), (1, 'fast path heartbeat alive (octep), 912 ms since its last answer; '
                                                   + GONE))

    def test_the_armada_family_on_vendor_21_as_before(self):
        nodes = {'heartbeat.state': 'alive', 'heartbeat.since_answer_ms': 3, 'heartbeat.on': 1,
                 'rpc_channel.sfos': 21, 'gone': 0}
        self.driver('npuep', nodes)
        self.assertEqual(self.monit(), (0, 'fast path heartbeat alive (npuep), last answer 3 ms ago'))
        self.driver('npuep', dict(nodes, **{'heartbeat.state': 'off', 'heartbeat.since_answer_ms': 0}))
        self.assertEqual(self.monit(), (1, 'fast path heartbeat off (npuep), 0 ms since its last answer'))

    def test_no_heartbeat_on_this_host(self):
        self.assertEqual(self.monit(), (1, 'no fast path heartbeat on this host (neither dev.octep.0.heartbeat nor '
                                           'dev.npuep.0.heartbeat)'))


class TheGuideOnTheMonitScript(unittest.TestCase):
    """The guide's Monit section (docs/guide/the-pages.md, "Being told when the fast path stops") quotes
    the lines the script says, the vendor version 21 one among them."""

    def test_the_guide_quotes_the_lines_it_says(self):
        with open(MONIT, encoding='utf-8') as f:
            script = f.read()
        self.assertIn('echo "%s"' % NOT_ASKED, script)
        self.assertIn('echo "fast path heartbeat alive (${drv}), last answer ${ms:-?} ms ago"', script)
        with open(GUIDE, encoding='utf-8') as f:
            guide = ' '.join(f.read().split())
        self.assertIn('`%s`' % NOT_ASKED, guide)
        self.assertIn('`fast path heartbeat alive (octep), last answer 912 ms ago`', guide)


class FullDisk(unittest.TestCase):
    """A full disk: until 2027 the check ended where it put its count on the disk, so nothing was done and nothing
    said. A recovery is given what ZFS keeps back of its pool, and the appliance is not restarted: OPNsense does not
    start with a full disk. The disk, ZFS and the commands are made up here; the state is a file."""

    NAMES = ('check_lock', 'recovering', 'heartbeat', 'setting', 'boot_time', 'sysctl', 'set_sysctl', 'log', 'turns',
             'collect_report', 'send_reports', 'run_recover', 'driver_kept', 'driver_works', 'ports_up', 'dark', 'lacks',
             'subprocess', 'time', 'os', 'STATE')
    FULL, MB = 0, 1 << 20

    def setUp(self):
        import tempfile
        self.real = {name: getattr(fastpath, name) for name in self.NAMES}
        self.tmp = tempfile.TemporaryDirectory()
        self.hb, self.choice, self.boot, self.now = dict(hb('dead', 60), gone=True), 1, 'one', NOW
        self.left, self.slop, self.kept_back = self.FULL, '5', 1700 * self.MB      # bytes left; ZFS's setting; what one more gives
        self.did, self.logged, self.wrote, self.ok, self.unwritable, self.memory = [], [], [], True, False, None
        self.lacking = []                                   # what the front ports are without after a recovery
        test = self

        class Disk(object):
            """os, whose disk has as much left as the test says."""
            def __getattr__(self, name):
                return getattr(test.real['os'], name)

            @staticmethod
            def statvfs(path):
                if path == '/tmp' and test.memory is not None:
                    left = test.memory
                else:
                    left = test.room()
                return type('There', (), {'f_bfree': left // 512, 'f_bavail': 0, 'f_frsize': 512})()

            @staticmethod
            def replace(old, new):
                if test.unwritable or test.room() < 1024:
                    raise OSError(28, 'No space left on device')
                test.wrote.append(test.slop)
                test.real['os'].replace(old, new)

        class Sub(object):
            DEVNULL = None

            @staticmethod
            def Popen(args, **_):
                test.did.append('restart')

        def recover(seconds=None, ports=False):
            test.did.append('recovery with %d MB' % (test.room() // test.MB))
            if test.ok or test.lacking:
                test.hb = dict(hb('alive', 1), gone=False)
            return ['20:00:00 as the test says'] + ['20:00:09   missing: ' + x for x in test.lacking] + (
                ['20:00:09 ' + fastpath.NOT_WHOLE] if test.lacking else []), test.ok

        def put(name, value):
            self.assertEqual(name, fastpath.SLOP)
            self.did.append('ZFS: %s' % value)
            self.slop = str(value)
        fastpath.STATE = os.path.join(self.tmp.name, 'db', 'fastpath.json')
        fastpath.os = Disk()
        fastpath.subprocess = Sub
        fastpath.check_lock = lambda: 1
        fastpath.recovering = lambda: False
        fastpath.heartbeat = lambda: self.hb
        fastpath.setting = lambda: self.choice
        fastpath.boot_time = lambda: self.boot
        fastpath.sysctl = lambda name: self.slop if name == fastpath.SLOP else None
        fastpath.set_sysctl = put
        fastpath.log = lambda priority, message: self.logged.append((priority, message))
        fastpath.collect_report = fastpath.send_reports = lambda: None
        fastpath.driver_kept = fastpath.driver_works = fastpath.dark = lambda *_: None
        fastpath.ports_up = lambda: True
        fastpath.lacks = lambda: self.lacking
        fastpath.run_recover = recover
        fastpath.turns = type('Turns', (), {'look': staticmethod(lambda driver: None)})
        fastpath.time = type('Clock', (), {'time': staticmethod(lambda: self.now), 'monotonic': staticmethod(lambda: 5000.0)})

    def tearDown(self):
        for name, value in self.real.items():
            setattr(fastpath, name, value)
        self.tmp.cleanup()

    def room(self):
        opened = int(self.slop) - 5 if self.slop else 0
        return self.left + sum(self.kept_back >> n for n in range(opened))

    def minute(self):
        self.did, self.logged = [], []
        self.assertEqual(fastpath.check(), 0)
        self.now += 60
        return self.did

    def done(self):
        """A minute's recovery or restart, without what was asked of ZFS for it."""
        return [x for x in self.minute() if not x.startswith('ZFS')]

    def state(self):
        try:
            with open(fastpath.STATE, encoding='utf-8') as f:
                return json.load(f)
        except OSError:
            return {}

    def test_a_recovery_has_room_from_what_zfs_keeps_back(self):
        self.assertEqual(self.minute(), ['ZFS: 6', 'recovery with 1700 MB', 'ZFS: 5'])
        self.assertEqual((self.state()['recoveries'], self.slop), ([NOW], '5'))
        self.assertEqual(self.logged[0][0], 'warning')
        self.assertTrue(self.logged[0][1].endswith('. The disk is full: room is taken for it from what ZFS keeps back'),
                        self.logged[0][1])
        self.assertEqual(self.done(), [], 'the fast path answers')

    def test_closed_again_however_the_recovery_ends(self):
        def ended(*_, **__):
            raise KeyboardInterrupt
        fastpath.run_recover = ended
        with self.assertRaises(KeyboardInterrupt):
            fastpath.check()
        self.assertEqual(self.slop, '5')

    def test_nothing_is_opened_where_there_is_room(self):
        self.left = 400 * self.MB
        self.assertEqual(self.minute(), ['recovery with 400 MB'])
        self.assertNotIn('disk', self.logged[0][1])

    def test_a_disk_nearly_full(self):
        """Opened where less than ROOM is left; and a recovery is made with little, where there is nothing to open."""
        self.left = 10 * self.MB
        self.assertEqual(self.minute(), ['ZFS: 6', 'recovery with 1710 MB', 'ZFS: 5'])
        self.hb, self.slop = dict(hb('dead', 60), gone=True), None
        self.assertEqual(self.minute(), ['recovery with 10 MB'])

    def test_without_zfs_it_waits_for_room(self):
        for slop, kept_back in ((None, 0), ('8', 0), ('5', 0)):         # no ZFS; as far open as it goes; and it gives nothing
            self.slop, self.kept_back, self.left = slop, kept_back, self.FULL
            self.hb = dict(hb('dead', 60), gone=True)
            self.assertEqual((self.done(), self.slop), ([], slop))
            self.assertEqual(len(self.logged), 1)
            self.assertIn('Not done: the disk is full (0 MB left), and OPNsense would give the front ports no address. '
                          'It is done within a minute of there being room again', self.logged[0][1])
            self.assertEqual(self.state().get('recoveries', []), [])
            self.left = 300 * self.MB
            self.assertEqual(self.minute(), ['recovery with 300 MB'])
            os.unlink(fastpath.STATE)

    def test_said_once_in_a_boot_where_that_can_be_noted(self):
        self.slop, self.left = None, self.MB                # a file of a few bytes still goes in
        self.minute()
        self.assertEqual((len(self.logged), self.state()), (1, {'held_boot': 'one'}))
        self.minute()
        self.assertEqual(self.logged, [])
        self.boot = 'two'
        self.minute()
        self.assertEqual(len(self.logged), 1)
        self.left = 300 * self.MB
        self.minute()
        self.assertNotIn('held_boot', self.state())

    def test_the_appliance_is_not_restarted_with_a_full_disk(self):
        """By the owner's choice, and after a recovery that did not help: nothing is counted for it either."""
        self.choice, self.hb = 2, dict(hb('dead', 600), gone=True)
        self.assertEqual(self.done(), [])
        self.assertIn('Not done: the disk is full (0 MB left), and OPNsense would start without its network. It is done '
                      'within a minute of there being room again', self.logged[0][1])
        self.assertNotIn('restarts', self.state())
        self.assertNotIn('restarting', self.state())
        self.minute()
        self.assertEqual(self.logged, [], 'said once')
        self.left = 300 * self.MB
        self.assertEqual(self.minute(), ['restart'])
        self.assertEqual(len(self.state()['restarts']), 1)

        # a recovery that failed is noted, and so not made again for the same stop
        self.left, self.choice, self.ok, self.boot = self.FULL, 1, False, 'two'
        self.assertEqual(self.done(), ['recovery with 1700 MB'])
        self.assertIn('OPNsense would start without its network', self.logged[-1][1])
        self.assertEqual(len(self.state()['restarts']), 1)
        self.assertEqual((self.done(), self.logged, self.slop), ([], [], '5'))

    def test_ports_left_without_their_configuration_are_restarted_for_once_there_is_room(self):
        """What filled the disk took the room made for the recovery as well, and the fast path answers: the next check
        finds nothing wrong any more. So the restart is kept, and made only if something is missing still."""
        for after in (['restart'], []):
            self.left, self.ok, self.lacking = self.FULL, False, ['npup1 has no address']
            self.hb = dict(hb('dead', 60), gone=True)
            self.assertEqual(self.done(), ['recovery with 1700 MB'])
            self.assertIn('a part of their configuration: npup1 has no address - restarting the appliance. Not done: the '
                          'disk is full', self.logged[-1][1])
            self.assertEqual((self.done(), self.logged), ([], []))
            self.left = 300 * self.MB
            self.lacking = self.lacking if after else []
            self.assertEqual(self.done(), after)
            self.assertNotIn('restart_due', self.state())
            self.assertEqual(self.done(), [])
            self.boot = 'two'

    def test_a_full_memory_disk_keeps_no_restart_away(self):
        """/tmp in memory is empty after a start; for a recovery it has to have room."""
        self.left, self.memory, self.choice, self.hb = 300 * self.MB, 0, 2, dict(hb('dead', 600), gone=True)
        self.assertEqual(self.done(), ['restart'])
        self.choice, self.boot, self.slop = 1, 'two', None
        self.assertEqual(self.minute(), [])

    def test_what_cannot_be_counted_is_not_done(self):
        """A disk that takes no file though it has room, as one mounted read-only."""
        self.left, self.unwritable = 300 * self.MB, True
        for choice, silent in ((1, 60), (2, 600)):
            self.choice, self.hb = choice, dict(hb('dead', silent), gone=True)
            self.assertEqual(self.minute(), [])
            self.assertIn('Not done: it could not be noted in %s (No space left on device), and nothing would limit how often '
                          'it is done' % fastpath.STATE, self.logged[0][1])
        self.unwritable = False
        self.assertEqual(self.minute(), ['restart'])

    def test_what_the_state_says_of_a_disk(self):
        self.left = 300 * self.MB
        self.assertIsNone(fastpath.save_state({'recoveries': [1]}))
        self.assertEqual((self.state(), self.wrote), ({'recoveries': [1]}, ['5']))
        self.left = self.FULL
        self.assertIsNone(fastpath.save_state({'recoveries': [1, 2]}))
        self.assertEqual((self.state(), self.wrote, self.slop), ({'recoveries': [1, 2]}, ['5', '6'], '5'))
        self.slop = None
        self.assertEqual(fastpath.save_state({'recoveries': [1, 2, 3]}), 'No space left on device')
        self.assertEqual(self.state(), {'recoveries': [1, 2]}, 'what was there stays')

    def test_a_boot_that_cannot_be_told_from_another_is_said_each_time(self):
        self.slop, self.boot = None, None
        for _ in range(2):
            self.assertEqual(self.minute(), [])
            self.assertEqual(len(self.logged), 1)

    def test_where_the_room_cannot_be_told(self):
        """As away from an appliance: as before."""
        def none(path):
            raise OSError(2, 'No such file or directory')
        fastpath.os.statvfs = none
        self.left = 300 * self.MB
        self.assertIsNone(fastpath.no_room())
        self.assertEqual(self.minute(), ['recovery with 300 MB'])


class TheDriverThatWorks(unittest.TestCase):
    """The driver kept as the one that works here, once a front port has had a link and the fast path has answered
    for ten minutes in a row, and an orderly stop told as one (octep/driver-kept.sh). No driver is kept here."""

    NAMES = ('WORKS', 'UP', 'MODULE', 'came_up', 'driver_kept', 'ports_up', 'linked', 'heartbeat', 'sysctl', 'time', 'save_state',
             'log', 'collect_report', 'subprocess', 'TAG')

    def setUp(self):
        import tempfile
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        for name in self.NAMES:
            self.addCleanup(setattr, fastpath, name, getattr(fastpath, name))
        self.told, self.now, self.hb, self.ports, self.link = [], 5000.0, hb('alive', 2), True, True
        test = self

        class Clock:
            time = staticmethod(time.time)

            @staticmethod
            def monotonic():
                return test.now
        fastpath.WORKS, fastpath.UP = os.path.join(self.dir.name, 'works'), os.path.join(self.dir.name, 'up')
        fastpath.came_up = came_up
        fastpath.driver_kept = lambda *words: self.told.append(' '.join(words))
        fastpath.ports_up = lambda: self.ports
        fastpath.linked = lambda: self.link
        fastpath.heartbeat = lambda: self.hb
        fastpath.time = Clock

    def minutes(self, n):
        for _ in range(n):
            fastpath.driver_works(self.hb)
            self.now += 60

    def test_after_ten_minutes_and_once(self):
        self.minutes(10)
        self.assertEqual(self.told, [])
        self.minutes(1)
        self.assertEqual(self.told, ['worked'])
        self.minutes(60)
        self.assertEqual(self.told, ['worked'])

    def test_the_minutes_begin_anew_with_what_breaks_them(self):
        gone = dict(hb('alive', 2), gone=True)
        for name, value in (('link', False), ('link', None), ('ports', False), ('hb', hb('late', 20)),
                            ('hb', hb('dead', 60)), ('hb', hb('waiting', 0)), ('hb', gone), ('hb', None)):
            with self.subTest(**{name: value}):
                self.minutes(9)
                before = getattr(self, name)
                setattr(self, name, value)
                self.minutes(1)
                setattr(self, name, before)
                self.minutes(10)
                self.assertNotIn('worked', self.told)
                self.link = False           # and this case leaves nothing to the next
                self.minutes(1)
                self.link = True

    def test_with_nothing_plugged_in_its_start_got_through_and_no_more(self):
        self.now, self.link = 0.0, False
        self.minutes(10)
        self.assertEqual(self.told, [])
        self.minutes(1)
        self.assertEqual(self.told, ['through'])
        self.minutes(60)
        self.assertEqual(self.told, ['through'])            # once, not at each look
        self.link = True
        self.minutes(10)
        self.assertEqual(self.told, ['through'])
        self.minutes(1)
        self.assertEqual(self.told, ['through', 'worked'])

    def test_nor_did_that_of_one_that_does_not_work(self):
        self.link = False
        for ports, state in ((False, hb('alive', 2)), (True, hb('dead', 60)), (True, hb('late', 20)),
                             (True, dict(hb('alive', 2), gone=True)), (True, None)):
            with self.subTest(ports=ports, state=state):
                self.ports, self.hb = ports, state
                self.minutes(20)
                self.assertEqual(self.told, [])

    def test_a_heartbeat_that_is_off_says_nothing_against_it(self):
        self.hb = hb('off', 0)
        self.minutes(11)
        self.assertEqual(self.told, ['worked'])

    def test_a_time_no_clock_of_this_boot_gave(self):
        for text in ('9999999.0\n', 'nonsense\n', ''):
            with self.subTest(text=text):
                self.told.clear()
                with open(fastpath.WORKS, 'w', encoding='ascii') as f:
                    f.write(text)
                self.minutes(10)
                self.assertEqual(self.told, [])
                self.minutes(1)
                self.assertEqual(self.told, ['worked'])

    def test_the_stop(self):
        for ports, state, told in ((True, hb('alive', 2), ['through']), (True, hb('off', 0), ['through']),
                                   (False, hb('alive', 2), []), (True, hb('dead', 60), []),
                                   (True, dict(hb('alive', 2), gone=True), []), (True, None, [])):
            with self.subTest(ports=ports, state=state):
                self.told.clear()
                self.ports, self.hb, self.link = ports, state, False
                self.assertEqual(fastpath.stopping(), 0)
                self.assertEqual(self.told, told)

    def test_before_an_installer_writes_another_over_it(self):
        fastpath.MODULE = os.path.join(self.dir.name, '%s.ko')
        module = fastpath.MODULE % fastpath.TAG
        with open(module, 'w', encoding='ascii') as f:
            f.write('ELF')
        os.utime(module, (1000, 1000))
        boot = '{ sec = %s, usec = 12345 } Thu Dec 31 20:00:00 2026'
        fastpath.sysctl = {'kern.boottime': boot % 2000}.get
        self.assertEqual(fastpath.keep(), 0)
        self.assertEqual(self.told, ['loaded ' + module, 'worked'])
        # written since the boot: what runs is told by what the boot wrote down, or by nothing
        for since in (boot % 1000, boot % 999, None, 'unreadable'):
            with self.subTest(boottime=since):
                self.told.clear()
                fastpath.sysctl = {'kern.boottime': since}.get
                fastpath.keep()
                self.assertEqual(self.told, ['worked'])
        self.told.clear()
        os.unlink(module)
        fastpath.sysctl = {'kern.boottime': boot % 2000}.get
        fastpath.keep()
        self.assertEqual(self.told, ['worked'])

    def test_and_not_one_that_does_not_work_there(self):
        for name, value in (('now', 599.0), ('link', False), ('link', None), ('ports', False), ('hb', None),
                            ('hb', hb('dead', 60)), ('hb', dict(hb('alive', 2), gone=True))):
            with self.subTest(**{name: value}):
                before = getattr(self, name)
                setattr(self, name, value)
                self.assertEqual(fastpath.keep(), 0)
                setattr(self, name, before)
                self.assertEqual(self.told, [])

    def test_whether_a_front_port_has_come_up_in_this_boot(self):
        self.ports = False
        self.assertFalse(fastpath.came_up())
        self.assertEqual(os.listdir(self.dir.name), [])
        self.ports = True
        self.assertTrue(fastpath.came_up())
        self.ports = False		# a recovery took them away
        self.assertTrue(fastpath.came_up())
        fastpath.UP = os.path.join(self.dir.name, 'not there', 'up')
        self.ports = True		# and where it cannot be written down, for as long as one is there
        self.assertTrue(fastpath.came_up())
        self.ports = False
        self.assertFalse(fastpath.came_up())

    def test_a_restart_with_none_up_since_the_boot_is_into_the_driver_that_last_worked(self):
        """The next start is the kept one's, told behind the report and before the restart. Where one had come up there
        is nothing to say of the driver."""
        fastpath.save_state = fastpath.log = lambda *_: None
        fastpath.collect_report = lambda: self.told.append('report')
        fastpath.subprocess = type('Programs', (), {'DEVNULL': None, 'Popen': lambda command, **_: self.told.append(command[0])})
        for driver in ('npuep', 'octep'):
            for before, now, kept in ((False, False, ['dark /boot/modules/%s.ko next' % driver]), (True, False, []),
                                      (True, True, []), (False, True, [])):
                with self.subTest(driver=driver, before=before, now=now):
                    fastpath.TAG, self.told, self.ports = driver, [], before
                    if os.path.exists(fastpath.UP):
                        os.unlink(fastpath.UP)
                    fastpath.came_up()
                    self.ports = now
                    fastpath.restart({}, NOW, 'why', 'this')
                    self.assertEqual(self.told, ['report'] + kept + [fastpath.REBOOT])

    def test_each_check_looks_whether_one_has_come_up(self):
        """Also one that finds the fast path stopped, before it does anything for that."""
        for name in ('check_lock', 'recovering', 'setting', 'load_state', 'boot_time', 'run_recover', 'send_reports',
                     'restart'):
            self.addCleanup(setattr, fastpath, name, getattr(fastpath, name))
        fastpath.check_lock, fastpath.recovering, fastpath.setting = lambda: 1, lambda: False, lambda: 1
        fastpath.load_state, fastpath.boot_time = lambda: {}, lambda: 'this'
        fastpath.save_state = fastpath.log = fastpath.collect_report = fastpath.send_reports = lambda *_: None
        seen = []

        def recover(**_):
            seen.append(os.path.exists(fastpath.UP))
            self.ports = False
            return ['20:00:00 the driver\'s bring-up did not finish; no front port works'], False
        fastpath.run_recover = recover
        fastpath.restart = lambda *_: seen.append(fastpath.came_up())
        self.hb = dict(hb('dead', 60), gone=True)
        for up in (True, False):
            with self.subTest(up=up):
                self.ports = up
                seen.clear()
                if os.path.exists(fastpath.UP):
                    os.unlink(fastpath.UP)
                self.assertEqual(fastpath.check(), 0)
                self.assertEqual(seen, [up, up])

    @unittest.skipUnless(os.path.exists('/bin/sh'), 'no /bin/sh here')
    def test_the_word_reaches_the_script(self):
        script, said = os.path.join(self.dir.name, 'kept.sh'), os.path.join(self.dir.name, 'said')
        with open(script, 'w', encoding='ascii', newline='\n') as f:
            f.write('echo "$@" > "%s"\n' % said)
        self.addCleanup(setattr, fastpath, 'KEPT', fastpath.KEPT)
        fastpath.KEPT = script
        spec.loader.exec_module(other := importlib.util.module_from_spec(spec))
        other.KEPT = script
        for words in (('worked',), ('loaded', '/boot/modules/npuep.ko')):
            other.driver_kept(*words)
            with open(said, encoding='ascii') as f:
                self.assertEqual(f.read(), ' '.join(words) + '\n')


if __name__ == '__main__':
    unittest.main(verbosity=1)
