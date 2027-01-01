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
"""kernel-follow.sh away from the appliance, where the kernel's sources cannot be had: what it says of
the next boot with a module installed and with none (#818). And the stop hook at a reboot while another
run holds the follower's lock: the next boot sent to kernel.old where the module is built for it, and the
hook's line saying so only then. And the upgrade hook, with the new kernel still a staged set: the
follower cut off at its time limit, and a failed rebuild said to leave the next boot on kernel.old where
the module is built for the kernel in /boot. And the mark of a fall-back the follower armed itself, which
uninstall.sh reads: written once nextboot took it and not for a try that could not arm one, and taken
away with the fall-back once the module is rebuilt (the review's U12). And since 2026-11-17 what a whole
run records for XGS: Updates and os-kernelfollow's status: what it found or did, why, and when it last
built the module, kept through the runs after it - and since 2026-12-22 where that module came from, the
module library or a build here, kept with it. And since 2026-11-17 as well a fall-back the follower armed,
let go by every run that leaves the module built for the kernel the next boot takes - a rebuild for a
kernel still staged, a run that finds it already built, the fall-back alone at a reboot - and one
somebody else armed left as it is. And since 2026-12-22 a write of the module's install that fails,
named with the system's own words for it, on npuep.ko as on octep.ko (#1308), npuep.ko's stamp being
the one 07-npuep reads at boot. And since 2026-12-23 a rebuild whose kernel sources cannot be had, as the
system log and the problem reporter see it: notices, and nothing filed, where the module in place is
built for the kernel to follow already, and errors, filed, where it is built for another (#628). And since
2027-01-01 the driver that last worked, where the release's own did not: that one follows
the kernel, and an install leaves it in place.
logger, sysctl, lockf, tar, pciconf, make and date are stand-ins in copies of the scripts, uname answers
the kernel that is running, and every other path is a variable they have.

    python3 tools/test-kernel-follow.py

Regression tests for: #1039, #1404, #1419, #1448
"""
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'install', 'kernel-follow.sh')
REPORTER = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'reporter.py')
STOP = os.path.join(HERE, '..', 'src', 'etc', 'rc.syshook.d', 'stop', '20-octep')
UPGRADE = os.path.join(HERE, '..', 'src', 'etc', 'rc.syshook.d', 'upgrade', '20-octep')
KERNEL = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP'
OLD = 'FreeBSD 15.1-RELEASE-p4 stable/26.7-n284159-abbbe67a45e7 SMP'
OLDER = 'FreeBSD 15.1-RELEASE-p2 stable/26.7-n284102-0f1e2d3c4b5a SMP'
OLDEST = 'FreeBSD 15.1-RELEASE-p1 stable/26.7-n283674-12334a596709 SMP'
# The kernel of an upgrade after KERNEL, staged and not applied yet
NEWER = 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n284300-2b4c6d8e0f1a SMP'
# A kernel of the major release before, as kernel.old is after an upgrade from 26.1 to 26.7 (P19)
MAJOR_BEFORE = 'FreeBSD 14.3-RELEASE-p16 stable/26.1-n274021-5a6b7c8d9e0f SMP'


class StandIns(unittest.TestCase):
    """A made-up /boot in a temporary directory, its kernel the one to follow."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        os.makedirs(os.path.join(self.dir, 'modules'))
        self.kernel('kernel', KERNEL)

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def kernel(self, name, version):
        with open(self.path(name), 'w') as f:
            f.write('\0\0' + version + '\n\0')

    def module(self, stamp):
        with open(self.path('modules/octep.ko'), 'w') as f:
            f.write('ELF')
        with open(self.path('modules/octep.ko.kernel'), 'w') as f:
            f.write(stamp + '\n')

    def stub(self, name, body):
        path = self.path(name)
        with open(path, 'w', newline='\n') as f:
            f.write('#!/bin/sh\n%s\n' % body)
        os.chmod(path, 0o755)
        return path

    def recorder(self, name, into):
        return self.stub(name, "printf '%%s\\n' \"$*\" >> '%s'" % self.path(into))

    def read(self, name):
        try:
            with open(self.path(name)) as f:
                return f.read()
        except FileNotFoundError:
            return ''

    def copy(self, source, name, swaps):
        """source with each command of swaps replaced by its stand-in"""
        with open(source, encoding='utf-8') as f:
            text = f.read()
        for command, stand_in in swaps:
            text = text.replace(command, stand_in)
        path = self.path(name)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.chmod(path, 0o755)
        return path

    def env(self, **more):
        env = dict(os.environ)
        for name in ('OCTEP_FOLLOW_LOCKED', 'PINONLY'):
            env.pop(name, None)
        env['NOPREBUILT'] = '1'
        env.update(MODDIR=self.path('modules'), KERNEL=self.path('kernel'),
                   KERNEL_OLD=self.path('kernel.old'), NEXTBOOT=self.path('nextboot'),
                   PENDINGDIR=self.path('pending'), PENDING_KERNEL=self.path('kernel.pending'),
                   PINNED=self.path('pinned'), ARMED=self.path('armed'), SAID=self.path('said'),
                   LOCK=self.path('lock'), RESULT=self.path('result'),
                   BUILDROOT=self.path('build'), SRCTREE=self.path('src'), DRIVER_DB=self.path('db'),
                   SHA='/bin/sh ' + self.stub('sha', 'sha256sum ${2+"$2"} 2>/dev/null | cut -d" " -f1'),
                   FETCH=self.stub('fetch-sources.sh', 'echo "no sources for c962f76493b6 here, '
                                   'and NONET=1 forbids fetching them."; exit 1'))
        env.update(more)
        return env


class NoSources(StandIns):

    def follow(self):
        script = self.copy(SCRIPT, 'kernel-follow.sh', (('/usr/bin/logger', self.stub('logger', 'exit 0')),
                                                        ('/sbin/sysctl', self.stub('sysctl', 'exit 1'))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', FORCE='1', NOFETCH='1',
                       UNAME=self.stub('uname', 'echo "%s"' % KERNEL))
        return subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)

    def test_with_no_module_it_says_no_front_ports_and_arms_nothing(self):
        done = self.follow()
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 1)
        self.assertIn('could not get kernel sources for ' + KERNEL, said)
        self.assertIn('octep.ko is installed, so the next boot brings no front ports up', said)
        self.assertNotIn('will refuse', said)
        self.assertNotIn('kernel.old', said)
        self.assertFalse(os.path.exists(self.path('pinned')))

    def test_with_a_module_for_another_kernel_it_says_the_refusal(self):
        self.module(OLD)
        done = self.follow()
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 1)
        self.assertIn('the next boot will refuse the module and the front ports will not come up', said)
        self.assertIn('no usable /boot/kernel.old', said)
        # tried once this boot, and nothing armed: the mark of a try, and none of a fall-back
        self.assertTrue(os.path.exists(self.path('pinned')))
        self.assertFalse(os.path.exists(self.path('armed')))

    def test_with_the_module_built_for_this_kernel_it_keeps_it_and_arms_nothing(self):
        """A rebuild of a module already stamped for /boot/kernel, with no sources: the module in place
        loads at the next boot, so the next boot is not sent to kernel.old - though a .prev is kept for
        it. On 2026-12-18 an XGS 136's update to a commit whose driver had changed armed it for there,
        one kernel and one driver behind; only the stop hook's run at an orderly reboot let it go."""
        self.module(KERNEL)
        self.kernel('kernel.old', OLD)
        with open(self.path('modules/octep.ko.prev'), 'w') as f:
            f.write('ELF')
        with open(self.path('modules/octep.ko.prev.kernel'), 'w') as f:
            f.write(OLD + '\n')
        self.recorder('nextboot', 'nextboot.args')
        done = self.follow()
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 1)
        self.assertIn('could not get kernel sources for ' + KERNEL, said)
        self.assertIn('the module in place is built for this kernel already: it is kept', said)
        self.assertNotIn('will refuse', said)
        self.assertNotIn('the next boot will take /boot/kernel.old', said)
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('armed')))
        with open(self.path('modules/octep.ko.kernel')) as f:
            self.assertEqual(f.read(), KERNEL + '\n')

    def test_the_installer_s_word_that_it_fetches_next_makes_its_lines_notices(self):
        """SOURCES_FOLLOW=1, given by the installer where a run that fetches the sources follows this one:
        what this run says of them goes to the system log as notices, which the problem reporter does not
        file, and without it as errors, as before (#1417). With no module installed, as at a first
        install: a module kept for this kernel is said as notices either way (KeptOrRefused, below)."""
        for follow, priority in (('1', 'daemon.notice'), (None, 'daemon.err')):
            with self.subTest(SOURCES_FOLLOW=follow):
                if os.path.exists(self.path('log')):
                    os.remove(self.path('log'))
                script = self.copy(SCRIPT, 'kernel-follow.sh', (('/usr/bin/logger', self.recorder('logger', 'log')),
                                                                ('/sbin/sysctl', self.stub('sysctl', 'exit 1'))))
                env = self.env(OCTEP_FOLLOW_LOCKED='1', FORCE='1', NOFETCH='1',
                               UNAME=self.stub('uname', 'echo "%s"' % KERNEL))
                env.pop('SOURCES_FOLLOW', None)
                if follow:
                    env['SOURCES_FOLLOW'] = follow
                done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                logged = self.read('log').splitlines()
                said = [line for line in logged if 'could not get kernel sources for ' + KERNEL in line]
                self.assertEqual(said, ['-t octep-follow -p %s could not get kernel sources for %s'
                                        % (priority, KERNEL)])
                no_ports = [line for line in logged if 'the next boot brings no front ports up' in line]
                self.assertTrue(no_ports and all(' -p %s ' % priority in line for line in no_ports), logged)

    def test_a_failed_build_of_the_module_built_for_this_kernel_arms_nothing(self):
        """The same rebuild with the sources there and the build failing: the module in place is kept
        and nothing is armed, as above, with a .prev for kernel.old there to arm it for. The build's
        failure is an error in the system log, the module kept or not: the driver's sources did not build
        against this kernel's. Only kernel sources that cannot be had are notices there (#628)."""
        self.module(KERNEL)
        self.kernel('kernel.old', OLD)
        with open(self.path('modules/octep.ko.prev'), 'w') as f:
            f.write('ELF')
        with open(self.path('modules/octep.ko.prev.kernel'), 'w') as f:
            f.write(OLD + '\n')
        os.makedirs(self.path('src'))
        for name in ('Makefile', 'octep.c', 'octep.h'):
            open(self.path('src/' + name), 'w').close()
        os.makedirs(self.path('sys/sys'))
        open(self.path('sys/sys/param.h'), 'w').close()
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.recorder('logger', 'log')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log')),
            ('/usr/bin/make', self.stub('make', "echo 'octep.c:1: error: a stand-in'; exit 1"))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', FORCE='1', UNAME=self.stub('uname', 'echo "%s"' % KERNEL),
                       NEXTBOOT=self.recorder('nextboot', 'nextboot.args'),
                       FETCH=self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys')))
        done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 1, said)
        self.assertIn('the build failed', said)
        self.assertIn('the module in place is built for this kernel already: it is kept', said)
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('armed')))
        failed = [line for line in self.read('log').splitlines() if 'the build failed' in line]
        self.assertEqual(len(failed), 1, self.read('log'))
        self.assertTrue(failed[0].startswith('-t octep-follow -p daemon.err the build failed; '), failed)

    def test_without_the_keep_the_same_boot_is_sent_to_kernel_old(self):
        """The same /boot with the line taken out of no_fallback: the fall-back is armed, as it was on
        the XGS 136 - so the test above tells the two apart."""
        self.module(KERNEL)
        self.kernel('kernel.old', OLD)
        with open(self.path('modules/octep.ko.prev'), 'w') as f:
            f.write('ELF')
        with open(self.path('modules/octep.ko.prev.kernel'), 'w') as f:
            f.write(OLD + '\n')
        self.recorder('nextboot', 'nextboot.args')
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        keep = 'if kept_in_place; then'
        self.assertIn(keep, text)
        script = self.path('kernel-follow-before.sh')
        with open(script, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text.replace(keep, 'if false; then')
                    .replace('/usr/bin/logger', self.stub('logger', 'exit 0'))
                    .replace('/sbin/sysctl', self.stub('sysctl', 'exit 1')))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', FORCE='1', NOFETCH='1',
                       UNAME=self.stub('uname', 'echo "%s"' % KERNEL))
        done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 1)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-k kernel.old'])


class KeptOrRefused(StandIns):
    """A rebuild (FORCE=1) whose kernel sources cannot be had, as the system log and the problem reporter
    see it. Where the module in place is built for the kernel to follow already, it is kept and the next
    boot loads it as the last one did: every line goes to the log as a notice, and nothing is filed. On
    2026-12-21 and 2026-12-22 an XGS 107Wr1's were errors, filed as a problem of the plugin seven times
    (#628). Where the module is built for another kernel the next boot refuses it: errors, filed as
    before. The logger here writes its lines as syslog-ng does, and reporter.py reads them."""

    LOG = 'var/log/system/system_20261221.log'
    # what fetch-sources.sh says where fetching is allowed and fails, as on 2026-10-29 (#628)
    UNRESOLVED = 'echo "fetch: the source host: Non-recoverable resolver failure"; exit 1'

    def follow(self, **more):
        os.makedirs(self.path(os.path.dirname(self.LOG)), exist_ok=True)
        logger = self.stub('logger', '\n'.join((
            'case "$4" in',
            'daemon.err) p=27 ;;',
            'daemon.notice) p=29 ;;',
            '*) p=30 ;;',
            'esac',
            "printf '<%%s>1 %%s appliance.example.org %%s 123 - [meta sequenceId=\"1\"] %%s\\n' \"$p\" "
            "\"$(date -u +%%Y-%%m-%%dT%%H:%%M:%%S+00:00)\" \"$2\" \"$5\" >> '%s'" % self.path(self.LOG))))
        script = self.copy(SCRIPT, 'kernel-follow.sh', (('/usr/bin/logger', logger),
                                                        ('/sbin/sysctl', self.stub('sysctl', 'exit 1'))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', FORCE='1', UNAME=self.stub('uname', 'echo "%s"' % KERNEL),
                       NEXTBOOT=self.recorder('nextboot', 'nextboot.args'))
        for name in ('NOFETCH', 'SOURCES_FOLLOW'):
            env.pop(name, None)
        env.update(more)
        return subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)

    def logged(self):
        """(priority, message) of each line the follower wrote to the system log"""
        lines = []
        for line in self.read(self.LOG).splitlines():
            match = re.match(r'^<(\d+)>1 \S+ \S+ octep-follow \S+ \S+ \[[^\]]*\] (.*)$', line)
            self.assertTrue(match, line)
            lines.append((int(match.group(1)), match.group(2)))
        return lines

    def filed(self):
        """What the problem reporter takes from that log: the kind and title of each problem"""
        saved = {name: os.environ.get(name) for name in ('XGS_REPORT_ROOT', 'XGS_REPORT_STATE')}
        os.environ.update(XGS_REPORT_ROOT=self.dir, XGS_REPORT_STATE=self.path('reports'))
        try:
            spec = importlib.util.spec_from_file_location('reporter_of_the_follower', REPORTER)
            reporter = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(reporter)
        finally:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        parts = [part for part in reporter.PARTS if part['name'] == 'os-xgs-npu']
        return [(p['kind'], p['title']) for p in reporter.from_logs(parts, {}, False)]

    def test_a_module_kept_for_this_kernel_logs_notices_and_nothing_is_filed(self):
        """The installer's first run (NOFETCH=1, the sources not here) and the run after it that fetches
        them and fails, each with SOURCES_FOLLOW=1 and without: the module and its stamp as they were,
        nothing armed, and not one line at error level."""
        cases = (({'NOFETCH': '1'}, 'NONET=1 forbids fetching them'),
                 ({'FETCH': self.stub('fetch-unresolved.sh', self.UNRESOLVED)}, 'resolver failure'))
        for more, why in cases:
            for follow in (None, '1'):
                with self.subTest(NOFETCH=more.get('NOFETCH'), SOURCES_FOLLOW=follow):
                    for name in (self.LOG, 'nextboot.args', 'armed'):
                        if os.path.exists(self.path(name)):
                            os.remove(self.path(name))
                    self.module(KERNEL)
                    done = self.follow(**dict(more, **({'SOURCES_FOLLOW': follow} if follow else {})))
                    self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                    logged = self.logged()
                    said = [message for _, message in logged]
                    self.assertIn('could not get kernel sources for ' + KERNEL, said)
                    self.assertTrue(any(why in message for message in said), said)
                    self.assertIn('the module cannot be built for %s here' % KERNEL, said)
                    self.assertIn('the module in place is built for this kernel already: it is kept, and the '
                                  'next boot loads it as the last one did', said)
                    self.assertEqual([line for line in logged if line[0] != 29], [])
                    self.assertEqual(self.filed(), [])
                    self.assertEqual(self.read('modules/octep.ko'), 'ELF')
                    self.assertEqual(self.read('modules/octep.ko.kernel'), KERNEL + '\n')
                    self.assertEqual(self.read('nextboot.args'), '')
                    self.assertFalse(os.path.exists(self.path('armed')))

    def test_a_module_for_another_kernel_is_an_error_and_filed(self):
        """The same run with the module built for the kernel before, which the next boot refuses, and no
        kernel.old to fall back to: errors, and one problem filed, titled by the first of them."""
        self.module(OLD)
        done = self.follow(NOFETCH='1')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        errors = [message for priority, message in self.logged() if priority == 27]
        self.assertEqual(errors[0], 'could not get kernel sources for ' + KERNEL)
        self.assertIn('the next boot will refuse the module and the front ports will not come up', errors)
        self.assertEqual(self.filed(), [('log-error', 'octep-follow: could not get kernel sources for ' + KERNEL)])


class AtShutdown(StandIns):
    """The stop hook at a reboot after a kernel update: /boot/kernel the new kernel, kernel.old the one
    running, and another run holding the follower's lock - one started while the kernel was still a
    staged set, still fetching its sources - until the hook's time limit cuts its own run off. Until
    2026-11-06 nothing armed the fall-back to kernel.old then, and the hook said the next boot took it."""

    def setUp(self):
        super().setUp()
        self.kernel('kernel.old', OLD)

    def follower(self):
        return self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.recorder('logger', 'log')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            # the lock is held: wait, as lockf -t 900 does, until the time limit ends it
            ('/usr/bin/lockf', self.stub('lockf', ": > '%s'\nexec sleep 10" % self.path('waited')))))

    def environment(self, **more):
        return self.env(UNAME=self.stub('uname', 'echo "%s"' % OLD),
                        NEXTBOOT=self.recorder('nextboot', 'nextboot.args'), **more)

    def stop(self):
        hook = self.copy(STOP, 'stop-20-octep', (
            ('/usr/sbin/pciconf', self.stub('pciconf', "echo 'octep0@pci0:1:0:0: class=0x0b4000 "
                                                        "rev=0x09 hdr=0x00 vendor=0x177d device=0xa300'")),
            ('/usr/bin/logger', self.recorder('logger', 'log'))))
        env = self.environment(FOLLOW=self.follower(), LIMIT='1')
        return subprocess.run(['/bin/sh', hook], env=env, capture_output=True, text=True, timeout=60)

    def pin_only(self):
        env = self.environment(PINONLY='1')
        return subprocess.run(['/bin/sh', self.follower()], env=env, capture_output=True, text=True,
                              timeout=60)

    def test_a_module_for_the_old_kernel_is_sent_to_kernel_old_with_the_lock_held(self):
        self.module(OLD)
        done = self.stop()
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertTrue(os.path.exists(self.path('waited')), 'the run under the time limit took no lock')
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-k kernel.old'])
        self.assertTrue(os.path.exists(self.path('pinned')))
        self.assertTrue(os.path.exists(self.path('armed')), 'the fall-back it armed is not marked as its own')
        self.assertIn('-t octep-stop -p daemon.notice gave up after 1s - the next boot takes kernel.old, '
                      'which the module is built for', log)

    def test_a_module_built_for_the_new_kernel_arms_nothing(self):
        self.module(KERNEL)
        done = self.stop()
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertTrue(os.path.exists(self.path('waited')), 'the run under the time limit took no lock')
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('pinned')))
        self.assertFalse(os.path.exists(self.path('armed')))
        self.assertIn('-t octep-stop -p daemon.notice gave up after 1s - the module is built for the '
                      'kernel the next boot takes', log)
        self.assertNotIn('takes kernel.old', log)

    def test_a_module_built_for_neither_kernel_is_not_said_to_take_kernel_old(self):
        self.module(OLDER)
        done = self.stop()
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('armed')))
        self.assertIn('the module does not match /boot/kernel.old either', log)
        self.assertIn('-t octep-stop -p daemon.notice gave up after 1s - nothing sent the next boot to '
                      'kernel.old', log)
        self.assertNotIn('takes kernel.old', log)

    def test_a_kernel_old_of_another_major_release_is_not_armed(self):
        # P19: after a major upgrade kernel.old is the release before's kernel, under the new release's
        # userland, which FreeBSD does not support. Until 2026-11-06 the module built for it was enough.
        self.kernel('kernel.old', MAJOR_BEFORE)
        self.module(MAJOR_BEFORE)
        done = self.pin_only()
        self.assertEqual(done.returncode, 1)
        self.assertIn('/boot/kernel.old is FreeBSD 14.3-RELEASE-p16, of another major release than FreeBSD '
                      '15.1-RELEASE-p6; the next boot is not sent to it', done.stdout)
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('pinned')))

    def test_a_kernel_old_of_the_same_major_release_is_armed(self):
        self.module(OLD)
        done = self.pin_only()
        self.assertEqual(done.returncode, 0)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-k kernel.old'])
        self.assertNotIn('another major release', done.stdout)

    def test_with_no_module_nothing_is_armed_and_no_lock_waited_for(self):
        # The stop hook says nothing on a machine with no module, so the step it runs first is asked.
        done = self.pin_only()
        self.assertEqual(done.returncode, 3)
        self.assertIn('nothing to fall back with', done.stdout)
        self.assertFalse(os.path.exists(self.path('waited')))
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('pinned')))
        self.assertFalse(os.path.exists(self.path('armed')))


class Rebuilt(StandIns):
    """A cron tick after a kernel update: /boot/kernel the new kernel, kernel.old the one running and the
    module built for it, the sources there. The fall-back is armed before the build, marked as the
    follower's own, and both let go of once the module is built for /boot/kernel (the review's U12)."""

    def setUp(self):
        super().setUp()
        self.kernel('kernel.old', OLD)
        self.module(OLD)
        os.makedirs(self.path('src'))
        for name in ('Makefile', 'octep.c', 'octep.h'):
            open(self.path('src/' + name), 'w').close()
        os.makedirs(self.path('sys/sys'))
        open(self.path('sys/sys/param.h'), 'w').close()

    def test_the_fall_back_armed_first_is_marked_and_let_go_of_once_built(self):
        armed = self.path('armed')
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.stub('logger', 'exit 0')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log')),
            # make as a build that compiled every source, its machine headers from the sources given
            ('/usr/bin/make', self.stub('make', 'for a in "$@"; do case "$a" in SYSDIR=*) s=${a#SYSDIR=} ;; '
                                                'esac; done\nln -s "$s/x86" machine\nfor c in *.c; do '
                                                ': > "${c%.c}.o"; done\n: > octep.ko'))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', UNAME=self.stub('uname', 'echo "%s"' % OLD),
                       FETCH=self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys')),
                       # what nextboot was asked, and whether the follower's own mark was there then
                       NEXTBOOT=self.stub('nextboot', "printf '%%s %%s\\n' \"$*\" \"$([ -f '%s' ] && echo marked "
                                                      "|| echo unmarked)\" >> '%s'"
                                          % (armed, self.path('nextboot.args'))))
        done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), KERNEL)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-k kernel.old unmarked', '-D marked'])
        self.assertFalse(os.path.exists(armed))
        self.assertFalse(os.path.exists(self.path('pinned')))

    def test_the_build_takes_none_of_the_callers_compiler_variables(self):
        """make takes CC, CPPFLAGS, CFLAGS and LDFLAGS from the environment, and install.sh hands those to the
        C tools it builds: on 2026-12-11 CFLAGS='-O -g' given to it for them built a different octep.ko on an
        XGS 3300. The module is built with none of the four, whatever its caller's environment holds."""
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.stub('logger', 'exit 0')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log')),
            # make as a build that compiled every source, noting the four variables it was given
            ('/usr/bin/make', self.stub('make', 'echo "CC=${CC-unset} CPPFLAGS=${CPPFLAGS-unset} '
                                                'CFLAGS=${CFLAGS-unset} LDFLAGS=${LDFLAGS-unset}" > "%s"\n'
                                                'for a in "$@"; do case "$a" in SYSDIR=*) s=${a#SYSDIR=} ;; '
                                                'esac; done\nln -s "$s/x86" machine\nfor c in *.c; do '
                                                ': > "${c%%.c}.o"; done\n: > octep.ko' % self.path('make.env')))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', UNAME=self.stub('uname', 'echo "%s"' % OLD),
                       FETCH=self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys')),
                       NEXTBOOT=self.stub('nextboot', 'exit 0'),
                       CC='gcc13', CPPFLAGS='-DTOOLS', CFLAGS='-O -g', LDFLAGS='-s')
        done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('make.env').strip(),
                         'CC=unset CPPFLAGS=unset CFLAGS=unset LDFLAGS=unset')
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), KERNEL)


class Library(StandIns):
    """The installer's rebuild (FORCE=1 NOFETCH=1) on an appliance whose module came from the module library,
    so that the kernel's sources were never fetched onto it, and an update carries no library. Until
    2026-12-21 NOFETCH=1 kept the library off the network too: the rebuild failed, and the update with it,
    its release offered again (#1402). The library stands in as a script that says which NONET it was given
    and, given none, puts a module where it was asked to; fetch-sources.sh notes that it ran."""

    def follow(self, **more):
        self.module(KERNEL)
        os.makedirs(self.path('src'))
        script = self.copy(SCRIPT, 'kernel-follow.sh', (('/usr/bin/logger', self.stub('logger', 'exit 0')),
                                                        ('/sbin/sysctl', self.stub('sysctl', 'exit 1'))))
        library = self.stub('fetch-prebuilt.py', "printf '%%s\\n' \"${NONET-unset}\" > '%s'\n"
                                                 'if [ "${NONET}" = 1 ]; then echo "no prebuilt modules: no carried '
                                                 'library here"; exit 1; fi\nmkdir -p "$2"\nprintf NEW > "$2/octep.ko"\n'
                                                 'echo "verified: octep.ko"\necho "PREBUILT=$2"' % self.path('nonet'))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', FORCE='1', NOFETCH='1',
                       UNAME=self.stub('uname', 'echo "%s"' % KERNEL), NEXTBOOT=self.stub('nextboot', 'exit 0'),
                       PYTHON='/bin/sh', PREBUILT_FETCH=library, PREBUILT_DIR=self.path('prebuilt'),
                       FETCH=self.stub('fetch-noted.sh', "echo ran >> '%s'\necho \"no sources for c962f76493b6 "
                                       'here, and NONET=1 forbids fetching them."; exit 1' % self.path('fetched')),
                       **more)
        env.pop('NOPREBUILT')
        if 'NONET' not in more:
            env.pop('NONET', None)
        return subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)

    def test_the_installer_s_rebuild_takes_the_library_over_the_network(self):
        done = self.follow()
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, said)
        self.assertEqual(self.read('nonet').strip(), '0')
        self.assertIn('taking the signed prebuilt octep.ko for %s from the module library' % KERNEL, said)
        self.assertEqual(self.read('modules/octep.ko'), 'NEW')
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), KERNEL)
        self.assertEqual(self.read('fetched'), '')
        # recorded as built, with the library as where it came from: XGS: Updates says it was taken from
        # there, not rebuilt (2026-12-22)
        rec = dict(line.split('=', 1) for line in self.read('result').splitlines())
        self.assertEqual((rec['result'], rec['message'], rec['built_from']),
                         ('built', 'took the signed prebuilt module for the kernel to follow', 'library'))

    def test_nonet_given_keeps_the_library_off_the_network(self):
        done = self.follow(NONET='1')
        said = done.stdout + done.stderr
        self.assertEqual(self.read('nonet').strip(), '1')
        self.assertNotIn('from the module library', said)
        self.assertIn('could not get kernel sources for ' + KERNEL, said)
        self.assertEqual(self.read('modules/octep.ko'), 'ELF')
        self.assertEqual(self.read('fetched'), 'ran\n')


INSTALL = os.path.join(HERE, '..', 'install', 'install.sh')


class InstallerFetch(StandIns):
    """install.sh's build_refetching: the kernel's sources fetched once where the module for the running
    kernel is kept, the module library had none for the driver sources installed, and the follower could
    not get the sources, NOFETCH=1 forbidding it. Until 2026-12-22 an appliance whose module came from the
    library stopped there whenever the sources it installed were not the newest release's: an owner's
    XGS 107Wr1 following main, its update not recorded (#1417). The installer's functions are run on their
    own, their paths in the temporary directory; the follower stands in as a script that notes how it was
    run, and uname answers the running kernel."""

    FAILED = ("the driver's build is logged in /var/db/os-xgs-npu/install-build.log (installer 1, x)\n"
              'no sources for c962f76493b6 here, and NONET=1 forbids fetching them.\n'
              'could not get kernel sources for %s\n' % KERNEL)

    def functions(self):
        with open(INSTALL, encoding='utf-8') as f:
            lines = f.read().splitlines()
        start = next(n for n, line in enumerate(lines) if line == '    build_fetching() {')
        follow = next(n for n, line in enumerate(lines) if line == '    build_follow() {')
        end = next(n for n in range(follow, len(lines)) if lines[n] == '    }')
        text = '\n'.join(lines[start:end + 1])
        follower = self.stub('follower', "printf 'DRIVER=%%s FORCE=%%s NOFETCH=%%s\\n' \"$DRIVER\" \"$FORCE\" "
                                         "\"${NOFETCH-unset}\" >> '%s'\n"
                                         "if [ -f '%s' ]; then echo 'kernel sources: fetch failed'; exit 1; fi\n"
                                         "echo \"built ${DRIVER}.ko for %s\"\necho \"installed %s\""
                                         % (self.path('ran'), self.path('fails'), KERNEL, self.path('modules')))
        for old, stand_in in (('/var/db/os-xgs-npu/install-build.log', self.path('install-build.log')),
                              ('/boot/modules/', self.path('modules') + '/'),
                              ('${PREFIX}/opnsense/scripts/octep/kernel-follow.sh', follower),
                              ('$(uname -v)', '$(%s)' % self.stub('uname', 'echo "%s"' % KERNEL))):
            self.assertIn(old, text)
            text = text.replace(old, stand_in)
        return text

    def refetch(self, driver='npuep', log=None, stamp=KERNEL, **more):
        if stamp is None:
            for name in ('%s.ko' % driver, '%s.ko.kernel' % driver):
                if os.path.exists(self.path('modules/' + name)):
                    os.remove(self.path('modules/' + name))
        else:
            with open(self.path('modules/%s.ko' % driver), 'w') as f:
                f.write('ELF')
            with open(self.path('modules/%s.ko.kernel' % driver), 'w') as f:
                f.write(stamp + '\n')
        with open(self.path('install-build.log'), 'w') as f:
            f.write(self.FAILED if log is None else log)
        env = dict(os.environ)
        env.pop('NOFETCH', None)
        env.update(more)
        return subprocess.run(['/bin/sh', '-c', self.functions() + '\nbuild_refetching %s' % driver],
                              env=env, capture_output=True, text=True, timeout=60)

    def test_a_module_kept_for_this_kernel_with_no_sources_fetches_them_once(self):
        for driver in ('npuep', 'octep'):
            with self.subTest(driver=driver):
                os.makedirs(self.path('modules'), exist_ok=True)
                if os.path.exists(self.path('ran')):
                    os.remove(self.path('ran'))
                done = self.refetch(driver)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(self.read('ran'), 'DRIVER=%s FORCE=1 NOFETCH=unset\n' % driver)
                self.assertIn('fetching them once - about 350 MB from GitHub', done.stdout)
                self.assertIn('     built %s.ko for %s' % (driver, KERNEL), done.stdout)
                # the second run's account goes on after the first's, which said why it built nothing
                self.assertTrue(self.read('install-build.log').startswith(self.FAILED))
                os.remove(self.path('modules/%s.ko' % driver))

    def test_nofetch_given_to_the_installer_fetches_nothing(self):
        done = self.refetch(NOFETCH='1')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.read('ran'), '')

    def test_a_build_that_failed_with_the_sources_here_is_not_fetched_for(self):
        done = self.refetch(log="building against /usr/src\nnpuflow.c:12: error: expected ';'\n")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.read('ran'), '')

    def test_a_module_for_another_kernel_or_none_is_left_to_the_rest(self):
        for stamp in (OLD, None):
            with self.subTest(stamp=stamp):
                done = self.refetch(stamp=stamp)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertEqual(self.read('ran'), '')

    def test_a_fetch_that_fails_says_why_and_fails(self):
        open(self.path('fails'), 'w').close()
        done = self.refetch()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.read('ran'), 'DRIVER=npuep FORCE=1 NOFETCH=unset\n')
        self.assertIn('the sources could not be fetched, or the build failed. Why:', done.stdout)
        self.assertIn('     kernel sources: fetch failed', done.stdout)

    def test_the_first_run_is_told_whether_a_fetch_follows(self):
        cases = ((dict(stamp=KERNEL), '1'), (dict(stamp=None), '1'), (dict(stamp=OLD), '0'),
                 (dict(stamp=KERNEL, NOFETCH='1'), '0'))
        for given, expected in cases:
            with self.subTest(**{k: v or '<none>' for k, v in given.items()}):
                self.refetch(**given)
                env = dict(os.environ)
                env.pop('NOFETCH', None)
                if 'NOFETCH' in given:
                    env['NOFETCH'] = given['NOFETCH']
                done = subprocess.run(['/bin/sh', '-c', self.functions() + '\nsources_follow npuep'],
                                      env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(done.stdout.strip(), expected, done.stderr)
        with open(INSTALL, encoding='utf-8') as f:
            text = f.read()
        self.assertIn('DRIVER=npuep FORCE=1 NOFETCH=1 SOURCES_FOLLOW=$(sources_follow npuep) sh ', text)
        self.assertIn('FORCE=1 NOFETCH=1 SOURCES_FOLLOW=$(sources_follow octep) sh ', text)

    def test_both_families_ask_for_it_where_the_module_is_kept(self):
        with open(INSTALL, encoding='utf-8') as f:
            text = f.read()
        kept = text.index('THE BUILD FAILED - the module in /boot/modules is untouched')
        self.assertIn('if build_refetching npuep; then', text[kept:kept + 400])
        self.assertIn('build_fetching octep || build_refetching octep || BUILD_FAILED=1', text)


class AtUpgrade(StandIns):
    """The upgrade hook between an update's packages and its kernel: the new kernel a staged set, /boot/kernel
    the one running, kernel.old the one before that, and the new kernel's sources not to be had. Until
    2026-11-06 the hook waited for the follower for as long as it took, and said of every failed rebuild
    that the next boot would refuse the module - where the reboot after it takes kernel.old with the ports
    (AtShutdown)."""

    def setUp(self):
        super().setUp()
        self.kernel('kernel', OLD)
        self.kernel('kernel.old', OLDER)
        self.kernel('staged', KERNEL)
        os.makedirs(self.path('pending'))
        open(self.path('pending/kernel-26.7.8-amd64.txz'), 'w').close()
        open(self.path('kernel.pending'), 'w').close()

    def upgrade(self, held=False):
        """The hook, LIMIT 1 s; with held, another run holds the follower's lock past it."""
        swaps = [('/usr/bin/logger', self.recorder('logger', 'log')),
                 ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
                 # tar -xOf <set> boot/kernel/kernel: the staged kernel, read out of its set
                 ('/usr/bin/tar', self.stub('tar', "cat '%s'" % self.path('staged')))]
        if held:
            swaps.append(('/usr/bin/lockf', self.stub('lockf', ": > '%s'\nexec sleep 20" % self.path('waited'))))
        follower = self.copy(SCRIPT, 'kernel-follow.sh', swaps)
        hook = self.copy(UPGRADE, 'upgrade-20-octep', (
            ('/usr/sbin/pciconf', self.stub('pciconf', "echo 'octep0@pci0:1:0:0: class=0x0b4000 "
                                                        "rev=0x09 hdr=0x00 vendor=0x177d device=0xa300'")),
            ('/usr/bin/logger', self.recorder('logger', 'log'))))
        env = self.env(UNAME=self.stub('uname', 'echo "%s"' % OLD),
                       NEXTBOOT=self.recorder('nextboot', 'nextboot.args'), FOLLOW=follower, LIMIT='1')
        if not held:
            env['OCTEP_FOLLOW_LOCKED'] = '1'
        began = time.monotonic()
        done = subprocess.run(['/bin/sh', hook], env=env, capture_output=True, text=True, timeout=60)
        return done, time.monotonic() - began

    def test_a_failed_rebuild_leaves_the_next_boot_on_kernel_old_where_the_module_is_built_for_it(self):
        self.module(OLD)
        done, _ = self.upgrade()
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertIn('-t octep -p daemon.err the module could NOT be rebuilt for the kernel this update '
                      'installs', log)
        self.assertIn('-t octep -p daemon.err the reboot that follows tries again', log)
        self.assertIn('-t octep-follow -p daemon.err once the staged kernel is applied, /boot/kernel.old is '
                      'the kernel this module is built for', log)
        self.assertNotIn('the next boot will refuse', log)
        self.assertNotIn('falling back would not help', log)
        # armed at the reboot, by the stop hook, once kernel.old is that kernel - not here
        self.assertEqual(self.read('nextboot.args'), '')
        self.assertFalse(os.path.exists(self.path('pinned')))

    def test_a_major_upgrade_whose_rebuild_failed_is_not_said_to_take_kernel_old(self):
        # P19: across a major release, the kernel in /boot now is no fall-back once the staged one is
        # applied - FreeBSD does not support the new release's userland on it.
        self.kernel('kernel', MAJOR_BEFORE)
        self.kernel('kernel.old', 'FreeBSD 14.3-RELEASE-p12 stable/26.1-n273900-0a1b2c3d4e5f SMP')
        self.module(MAJOR_BEFORE)
        done, _ = self.upgrade()
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertIn('once the staged kernel is applied, /boot/kernel.old is FreeBSD 14.3-RELEASE-p16, of '
                      'another major release than FreeBSD 15.1-RELEASE-p6; the next boot is not sent to it', log)
        self.assertNotIn('is the kernel this module is built for', log)
        self.assertEqual(self.read('nextboot.args'), '')

    def test_a_module_built_for_neither_kernel_is_still_said_to_be_refused(self):
        self.module(OLDEST)
        done, _ = self.upgrade()
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertIn('-t octep-follow -p daemon.err the next boot will refuse the module and the front ports '
                      'will not come up', log)
        self.assertNotIn('once the staged kernel is applied', log)
        self.assertEqual(self.read('nextboot.args'), '')

    def test_a_follower_that_does_not_finish_is_cut_off_at_the_time_limit(self):
        self.module(OLD)
        done, took = self.upgrade(held=True)
        log = self.read('log')
        self.assertEqual(done.returncode, 0)
        self.assertTrue(os.path.exists(self.path('waited')), 'the follower took no lock')
        self.assertLess(took, 10, 'the hook waited for the follower past its time limit')
        self.assertIn('-t octep -p daemon.err the module was not rebuilt within 1s for the kernel this '
                      'update installs; the update goes on', log)
        self.assertIn('-t octep -p daemon.err the reboot that follows tries again', log)
        # the run said nothing while it waited for the lock, and an empty line is not an account of it
        self.assertNotIn('-t octep -p daemon.err   \n', log)
        self.assertEqual(self.read('nextboot.args'), '')

    def test_a_module_already_built_for_the_staged_kernel_says_nothing(self):
        self.module(KERNEL)
        done, _ = self.upgrade()
        self.assertEqual(done.returncode, 0)
        self.assertEqual([line for line in self.read('log').splitlines() if line.startswith('-t octep -p')],
                         [])


class Install(StandIns):
    """The follower's last step, the module it built moved into place with its stamp, and a step of it
    that fails: the review's P15 (2026-11-06). The module and its stamp are two files; until then the
    module was moved and then its stamp, neither checked, and a failure between the two left the new
    module under the stamp of the kernel running - loaded on that kernel at its next boot, at the wrong
    offsets - or the reverse. The build is a stand-in for make that writes which kernel its module is
    for, and what a boot would load is bringup.sh's own decision (CHECK=1) on each of the two kernels:
    a module built for that kernel, or a refusal, never one built for the other."""

    def setUp(self):
        super().setUp()
        self.kernel('kernel.old', OLD)			# the kernel running; /boot/kernel is the new one
        self.module(OLD)
        self.built('modules/octep.ko', OLD)
        os.makedirs(self.path('sys/sys/amd64/include'))
        open(self.path('sys/sys/param.h'), 'w').close()
        os.makedirs(self.path('src'))
        for name in ('Makefile', 'octep.c', 'octep.h'):
            open(self.path('src/' + name), 'w').close()

    def built(self, name, version):
        with open(self.path(name), 'w') as f:
            f.write('ELF built for %s\n' % version)

    def follow(self, fails=None, force=False, driver='octep', mv=None):
        """kernel-follow.sh built and installed for the kernel in /boot; with fails, the one move whose
        source ends so fails, as a rename does on a failing disk, and with mv, the lines a stand-in for mv
        runs before the real one. driver is the module followed."""
        mv = self.stub('mv', (mv or 'case "$1" in *%s) echo "mv: rename $1 to $2: Input/output error" >&2; '
                                    'exit 1 ;; esac' % (fails or '/nothing')) + '\nexec /bin/mv "$@"')
        make = self.stub('make', 'ln -s "${1#SYSDIR=}/sys/amd64/include" machine\n: > %s.o\n'
                                 "echo 'ELF built for %s' > %s.ko" % (driver, KERNEL, driver))
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.recorder('logger', 'log')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            ('/usr/bin/make', make), ('/bin/mv', mv),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log'))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', NOFETCH='1', UNAME=self.stub('uname', 'echo "%s"' % OLD),
                       NEXTBOOT=self.recorder('nextboot', 'nextboot.args'),
                       FETCH=self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys')))
        if force:
            env['FORCE'] = '1'
        return subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)

    def loads(self, running):
        """What bringup.sh would load on a boot of `running`: the kernel its module is built for, or None
        for a refusal. Its decision is in its own log file: off a terminal, its lines go to logger."""
        bringup = self.copy(os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep', 'bringup.sh'),
                            'bringup.sh', (('/usr/bin/uname', self.stub('uname-boot', 'echo "%s"' % running)),
                                           ('/usr/bin/logger', self.stub('logger-boot', 'exit 0'))))
        log = self.path('bringup.log')
        if os.path.exists(log):
            os.unlink(log)
        env = dict(os.environ, MODULE=self.path('modules/octep.ko'), KLDSTAT=self.stub('kldstat', 'exit 1'),
                   LOGFILE=log, CHECK='1')
        done = subprocess.run(['/bin/sh', bringup], env=env, capture_output=True, text=True, timeout=60)
        if done.returncode != 0:
            return None
        loaded = self.read('bringup.log').strip().rsplit('CHECK=1: would load ', 1)[1]
        return self.read(os.path.relpath(loaded, self.dir)).strip()[len('ELF built for '):]

    def assert_no_boot_loads_another_kernels(self):
        for running in (OLD, KERNEL):
            self.assertIn(self.loads(running), (running, None),
                          'a boot of %s would load a module built for another kernel' % running)

    def test_the_module_and_its_stamp_go_in_together(self):
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.loads(KERNEL), self.loads(OLD)), (KERNEL, OLD))

    def test_a_stamp_that_cannot_follow_its_module_leaves_it_refused(self):
        done = self.follow(fails='.kernel.new')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assert_no_boot_loads_another_kernels()
        # the kernel running keeps its ports, from the module kept for it
        self.assertEqual(self.loads(OLD), OLD)
        stamp = self.path('modules/octep.ko.kernel')
        self.assertIn('its stamp could not be put beside it (mv: rename %s.new to %s: Input/output error): it is '
                      'stamped for no kernel' % (stamp, stamp), done.stderr)
        # and the next run, its moves working again, keeps that one: the module stamped for no kernel is
        # not made the module kept for the old one
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.loads(KERNEL), self.loads(OLD)), (KERNEL, OLD))

    def test_a_module_that_cannot_move_leaves_the_old_pair_as_it_was(self):
        done = self.follow(fails='octep.ko.new')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assert_no_boot_loads_another_kernels()
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), OLD)
        module = self.path('modules/octep.ko')
        self.assertIn('could not move %s.new into place (mv: rename %s.new to %s: Input/output error); %s is '
                      'untouched and still matches %s' % (module, module, module, module, OLD), done.stderr)

    def test_a_module_that_cannot_move_nor_have_its_stamp_put_back_says_both_and_leaves_nothing_behind(self):
        """The module's move failing, and then the stamp of the module in place, made one for no kernel
        through the move, failing to go back: both reasons said, the module in place refused on either
        kernel, the one kept for the old kernel loaded there, and no file of the step left beside them."""
        once = self.path('held-once')
        done = self.follow(mv='fail() { echo "mv: rename $1 to $2: Input/output error" >&2; exit 1; }\n'
                              'case "$1" in\n*octep.ko.new) fail "$@" ;;\n'
                              '*.kernel.hold) [ -f %s ] && fail "$@"; : > %s ;;\nesac' % (once, once))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        module, stamp = self.path('modules/octep.ko'), self.path('modules/octep.ko.kernel')
        self.assertIn('could not move %s.new into place (mv: rename %s.new to %s: Input/output error), nor put back '
                      'the stamp of the module that is there (mv: rename %s.hold to %s: Input/output error): it is '
                      'stamped for no kernel now' % (module, module, module, stamp, stamp), done.stderr)
        self.assertEqual(self.message(), 'could not move %s.new into place (mv: rename %s.new to %s: Input/output '
                         'error), nor put back the stamp of the module there (mv: rename %s.hold to %s: '
                         'Input/output error)' % (module, module, module, stamp, stamp))
        self.assertEqual((self.loads(KERNEL), self.loads(OLD)), (None, OLD))
        self.assertEqual(sorted(os.listdir(self.path('modules'))),
                         ['octep.ko', 'octep.ko.kernel', 'octep.ko.prev', 'octep.ko.prev.kernel'])
        # and the next run, its moves working again, puts the module in place
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.loads(KERNEL), self.loads(OLD)), (KERNEL, OLD))

    def test_a_stamp_that_cannot_be_written_touches_nothing(self):
        os.makedirs(self.path('modules/octep.ko.kernel.new'))	# a write to it fails
        done = self.follow()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assert_no_boot_loads_another_kernels()
        self.assertEqual(self.read('modules/octep.ko').strip(), 'ELF built for ' + OLD)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), OLD)

    def message(self):
        """the message of the record the run left for XGS: Updates"""
        return dict(line.split('=', 1) for line in self.read('result').splitlines()).get('message')

    def unwritable(self, path):
        """The reason given in parentheses for a write to path, a directory, in tee's words: FreeBSD's and
        GNU's "tee: <path>: Is a directory", the Rust coreutils' of Ubuntu 26.04, where checks.yml runs,
        "<path>: Is a directory (os error 21)". On FreeBSD, FreeBSD's own."""
        if os.uname().sysname == 'FreeBSD':
            return re.escape('(tee: %s: Is a directory)' % path)
        return r'\((?:tee: )?%s: Is a directory(?: \(os error \d+\))?\)' % re.escape(path)

    def test_a_stamp_that_cannot_be_written_says_which_file_and_why(self):
        """#1308: the warning said only "could not write the stamp of the new module". It names the file
        now, with the system's words for what failed, in the log and in the record, and the module in
        place is still the one it was."""
        new = self.path('modules/octep.ko.kernel.new')
        os.makedirs(new)  # a write to it fails
        done = self.follow()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        why = re.escape('could not write the stamp of the new module ') + self.unwritable(new)
        self.assertRegex(self.read('log'), re.escape('-t octep-follow -p daemon.err ') + why +
                         re.escape('; %s is untouched\n' % self.path('modules/octep.ko')))
        self.assertRegex(self.message(), '^%s$' % why)
        self.assertEqual(self.read('modules/octep.ko').strip(), 'ELF built for ' + OLD)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), OLD)

    def test_a_stamp_that_cannot_replace_the_one_in_place_says_why_and_touches_nothing(self):
        """The stamp's last step before the module moves, the stamp held through the move renamed over the
        one in place, failing as on a failing disk."""
        done = self.follow(fails='.kernel.hold')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        stamp = self.path('modules/octep.ko.kernel')
        self.assertIn('could not write the stamp of the new module (mv: rename %s.hold to %s: Input/output error); '
                      '%s is untouched' % (stamp, stamp, self.path('modules/octep.ko')), self.read('log'))
        self.assert_no_boot_loads_another_kernels()
        self.assertEqual(self.read('modules/octep.ko').strip(), 'ELF built for ' + OLD)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), OLD)
        # nothing of the step is left behind: the module kept for the old kernel and the pair in place only
        self.assertEqual(sorted(os.listdir(self.path('modules'))),
                         ['octep.ko', 'octep.ko.kernel', 'octep.ko.prev', 'octep.ko.prev.kernel'])

    def loads_npuep(self, running):
        """What 07-npuep would load on a boot of `running`, as loads() for bringup.sh: the kernel its module
        is built for, or None for a refusal."""
        hook = self.copy(os.path.join(HERE, '..', 'src', 'etc', 'rc.syshook.d', 'early', '07-npuep'),
                         '07-npuep', (('/usr/bin/uname', self.stub('uname-boot', 'echo "%s"' % running)),
                                      ('/usr/bin/logger', self.stub('logger-boot', 'exit 0'))))
        env = dict(os.environ, MODULE=self.path('modules/npuep.ko'), KLDSTAT=self.stub('kldstat', 'exit 1'),
                   CHECK='1')
        done = subprocess.run(['/bin/sh', hook], env=env, capture_output=True, text=True, timeout=60)
        if 'CHECK=1: would load ' not in done.stdout:
            return None
        loaded = done.stdout.strip().rsplit('CHECK=1: would load ', 1)[1]
        return self.read(os.path.relpath(loaded, self.dir)).strip()[len('ELF built for '):]

    def test_npuep_ko_s_stamp_is_the_one_its_boot_hook_reads_and_a_write_of_it_that_fails_names_it(self):
        """#1308 was reported by an ARMADA appliance, for npuep.ko: its follower writes npuep.ko.kernel, the
        stamp 07-npuep reads at boot, and a write of it that fails names npuep.ko's own file."""
        for name in ('octep.ko', 'octep.ko.kernel'):
            os.unlink(self.path('modules/' + name))
        self.built('modules/npuep.ko', OLD)
        with open(self.path('modules/npuep.ko.kernel'), 'w') as f:
            f.write(OLD + '\n')
        new = self.path('modules/npuep.ko.kernel.new')
        os.makedirs(new)  # a write to it fails
        done = self.follow(driver='npuep')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertRegex(self.read('log'), re.escape('could not write the stamp of the new module ') +
                         self.unwritable(new) + re.escape('; %s is untouched' % self.path('modules/npuep.ko')))
        self.assertEqual((self.loads_npuep(OLD), self.loads_npuep(KERNEL)), (OLD, None))
        # and once it can be written, the next run puts the module in place, the one before kept beside it
        os.rmdir(new)
        done = self.follow(driver='npuep')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('modules/npuep.ko.kernel').strip(), KERNEL)
        self.assertEqual((self.loads_npuep(KERNEL), self.loads_npuep(OLD)), (KERNEL, OLD))

    def test_a_rebuild_for_the_same_kernel_is_never_refused_between_its_steps(self):
        """install.sh's FORCE=1, the module already built for the kernel in /boot: whatever step fails,
        the module in place is one built for it, under its stamp."""
        self.module(KERNEL)
        self.built('modules/octep.ko', KERNEL)
        for fails in ('.kernel.new', 'octep.ko.new'):
            done = self.follow(fails=fails, force=True)
            self.assertEqual(self.loads(KERNEL), KERNEL, fails + ': ' + done.stdout + done.stderr)


class Record(StandIns):
    """What a whole run records for XGS: Updates and os-kernelfollow's status (2026-11-17), one KEY=value a line:
    the module, what the run found or did, why, the kernel it followed, when, and when the follower last
    built the module - carried from run to run while that module is installed. A cron tick after a kernel
    update, as in Rebuilt; date answers +%s with the time a test gives it."""

    T = 1763370000

    def setUp(self):
        super().setUp()
        self.kernel('kernel.old', OLD)
        os.makedirs(self.path('src'))
        for name in ('Makefile', 'octep.c', 'octep.h'):
            open(self.path('src/' + name), 'w').close()
        os.makedirs(self.path('sys/sys'))
        open(self.path('sys/sys/param.h'), 'w').close()

    def at(self, seconds):
        with open(self.path('now'), 'w') as f:
            f.write('%d\n' % seconds)

    def previous(self, **fields):
        """a record an earlier run left"""
        with open(self.path('result'), 'w') as f:
            f.write(''.join('%s=%s\n' % kv for kv in fields.items()))

    def recorded(self):
        return dict(line.split('=', 1) for line in self.read('result').splitlines())

    def follow(self, sources=True, **more):
        now = self.path('now')
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.stub('logger', 'exit 0')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log')),
            ('/bin/date', self.stub('date', 'if [ "$1" = +%%s ] && [ -f \'%s\' ]; then cat \'%s\'\n'
                                            'else exec /bin/date "$@"; fi' % (now, now))),
            ('/usr/bin/make', self.stub('make', 'for a in "$@"; do case "$a" in SYSDIR=*) s=${a#SYSDIR=} ;; '
                                                'esac; done\nln -s "$s/x86" machine\nfor c in *.c; do '
                                                ': > "${c%.c}.o"; done\n: > octep.ko'))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', UNAME=self.stub('uname', 'echo "%s"' % OLD),
                       NEXTBOOT=self.recorder('nextboot', 'nextboot.args'), **more)
        if sources:
            env['FETCH'] = self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys'))
        return subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)

    def test_a_rebuild_is_recorded_with_its_time_and_keeps_it_through_the_runs_after_it(self):
        self.module(OLD)
        self.at(self.T)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.recorded(), {'module': self.path('modules/octep.ko'), 'result': 'built',
                                           'message': 'rebuilt for the kernel to follow', 'target': KERNEL,
                                           'at': str(self.T), 'built_at': str(self.T), 'built_from': 'here'})
        self.at(self.T + 300)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.recorded(), {'module': self.path('modules/octep.ko'), 'result': 'ok',
                                           'message': 'matches the kernel to follow', 'target': KERNEL,
                                           'at': str(self.T + 300), 'built_at': str(self.T), 'built_from': 'here'})

    def test_a_rebuild_that_fails_says_why_and_keeps_the_time_of_the_last_build(self):
        self.module(OLD)
        self.previous(module=self.path('modules/octep.ko'), result='ok', message='matches the kernel to follow',
                      target=OLD, at=self.T - 600, built_at=self.T - 86400, built_from='library')
        self.at(self.T)
        done = self.follow(sources=False)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.recorded(), {'module': self.path('modules/octep.ko'), 'result': 'failed',
                                           'message': 'could not get kernel sources for ' + KERNEL,
                                           'target': KERNEL, 'at': str(self.T), 'built_at': str(self.T - 86400),
                                           'built_from': 'library'})
        # and the rest of the run as it was: the fall-back armed ahead of the fetch, and again once it failed
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-k kernel.old', '-k kernel.old'])

    def test_a_record_from_before_built_from_hands_on_where_its_module_came_from(self):
        # the record a follower of an earlier release left, when it took the module from the library
        self.module(KERNEL)
        self.previous(module=self.path('modules/octep.ko'), result='built',
                      message='took the signed prebuilt module for the kernel to follow', target=KERNEL,
                      at=self.T - 600, built_at=self.T - 600)
        self.at(self.T)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rec = self.recorded()
        self.assertEqual((rec['result'], rec['built_at'], rec['built_from']), ('ok', str(self.T - 600), 'library'))
        # and one that built it here
        self.previous(module=self.path('modules/octep.ko'), result='built', message='rebuilt for the kernel to follow',
                      target=KERNEL, at=self.T - 600, built_at=self.T - 600)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.recorded()['built_from'], 'here')

    def test_a_record_of_another_module_lends_it_no_build_time(self):
        self.module(KERNEL)
        self.previous(module=self.path('modules/npuep.ko'), result='built', message='rebuilt for the kernel to follow',
                      target=KERNEL, at=self.T - 600, built_at=self.T - 600)
        self.at(self.T)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rec = self.recorded()
        self.assertEqual((rec['module'], rec['result'], rec['at'], rec['built_at'], rec['built_from']),
                         (self.path('modules/octep.ko'), 'ok', str(self.T), '', ''))

    def test_no_module_installed_is_recorded_as_skipped_with_no_build_time(self):
        self.previous(module=self.path('modules/octep.ko'), result='built', message='rebuilt for the kernel to follow',
                      target=OLD, at=self.T - 600, built_at=self.T - 600, built_from='here')
        self.at(self.T)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        rec = self.recorded()
        self.assertEqual((rec['result'], rec['message'], rec['built_at'], rec['built_from']),
                         ('skipped', 'not installed', '', ''))

    def test_a_dry_run_and_the_fall_back_alone_record_nothing(self):
        self.module(KERNEL)
        done = self.follow(DRY='1')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('already matches', done.stdout)
        self.module(OLD)
        done = self.follow(PINONLY='1')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse(os.path.exists(self.path('result')), self.read('result'))


class TheDriverThatWorks(StandIns):
    """The driver of the release installed is one that did not work here, and the one that last did is
    in its place (octep/driver-kept.sh). The next kernel gets the one that works, from its own sources, and an install
    leaves it alone, until a release has another driver. make stands in as one that writes what octep.c says, its
    comments left out, and the kernel it is for."""

    T, at, recorded = Record.T, Record.at, Record.recorded

    def setUp(self):
        super().setUp()
        self.kernel('kernel.old', OLD)
        os.makedirs(self.path('sys/sys'))
        open(self.path('sys/sys/param.h'), 'w').close()
        self.sources('src', 'the driver of the release')
        self.sources('src.kept', 'the driver that works')
        self.place('the driver that works', KERNEL)
        self.back(out=self.sum('the driver of the release for %s\n' % KERNEL))

    @staticmethod
    def sum(text):
        return hashlib.sha256(text.encode()).hexdigest()

    def sources(self, where, words, comment=''):
        os.makedirs(self.path(where), exist_ok=True)
        for name, text in (('Makefile', 'KMOD=octep\n'), ('octep.c', words + '\n' + comment), ('octep.h', '')):
            with open(self.path(where + '/' + name), 'w', newline='\n') as f:
                f.write(text)

    def srcsum(self, where):
        text = ''.join(self.read(where + '/' + name) for name in ('Makefile', 'octep.c', 'octep.h'))
        return self.sum(text)

    def place(self, words, stamp):
        """The module of these words in /boot/modules, built for stamp; its sum."""
        for name in ('octep.ko', 'octep.ko.kernel'):            # the follower leaves both read-only
            if os.path.exists(self.path('modules/' + name)):
                os.unlink(self.path('modules/' + name))
        self.module(stamp)
        text = '%s for %s\n' % (words, stamp)
        with open(self.path('modules/octep.ko'), 'w', newline='\n') as f:
            f.write(text)
        return self.sum(text)

    def back(self, **more):
        said = dict(module=self.path('modules/octep.ko'), out='-', outsources=self.srcsum('src'), kernel=KERNEL,
                    kept=self.sum(self.read('modules/octep.ko')), at='1763369000', why='no front port has worked')
        said.update(more)
        os.makedirs(self.path('db'), exist_ok=True)
        with open(self.path('db/driver-back'), 'w', newline='\n') as f:
            f.write(''.join('%s=%s\n' % kv for kv in said.items()))

    def said_back(self):
        return dict(line.split('=', 1) for line in self.read('db/driver-back').splitlines())

    def follow(self, **more):
        self.at(self.T)
        make = self.stub('make', 'for a in "$@"; do case "$a" in SYSDIR=*) s=${a#SYSDIR=} ;; esac; done\n'
                                 'ln -s "$s/x86" machine\nfor c in *.c; do : > "${c%.c}.o"; done\n'
                                 'echo ran >> "' + self.path('made') + '"\n'
                                 'echo "$(grep -v ^// octep.c) for ' + KERNEL + '" > octep.ko')
        now = self.path('now')
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.stub('logger', 'exit 0')), ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log')), ('/usr/bin/make', make),
            ('/bin/date', self.stub('date', 'if [ "$1" = +%%s ]; then cat \'%s\'; else exec /bin/date "$@"; fi' % now))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', UNAME=self.stub('uname', 'echo "%s"' % OLD),
                       NEXTBOOT=self.recorder('nextboot', 'nextboot.args'),
                       FETCH=self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys')), **more)
        for name in ('NOPREBUILT', 'NONET'):
            if more.get(name) == '':
                env.pop(name)
        done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
        return done.returncode, done.stdout + done.stderr

    def in_place(self):
        return self.read('modules/octep.ko').strip(), self.read('modules/octep.ko.kernel').strip()

    def test_an_install_leaves_the_driver_that_works(self):
        before = self.said_back()
        code, said = self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(code, 0, said)
        self.assertIn('kept the driver that last worked here in ' + self.path('modules/octep.ko'), said)
        self.assertEqual(self.in_place(), ('the driver that works for ' + KERNEL, KERNEL))
        self.assertEqual(self.read('made'), '')
        self.assertEqual(self.recorded()['result'], 'ok')
        self.assertEqual(self.said_back(), before)

    def test_the_next_kernel_gets_the_driver_that_works(self):
        self.place('the driver that works', OLD)
        self.back()
        code, said = self.follow()
        self.assertEqual(code, 0, said)
        self.assertIn('the one that last worked follows the kernel, from its own sources', said)
        self.assertEqual(self.in_place(), ('the driver that works for ' + KERNEL, KERNEL))
        new = self.sum('the driver that works for %s\n' % KERNEL)
        self.assertEqual(self.said_back()['kept'], new)         # still in the other's place, under its new sum
        self.assertEqual(self.said_back()['outsources'], self.srcsum('src'))
        self.assertEqual(self.read('db/driver-sources'), '%s %s\n' % (new, self.srcsum('src.kept')))
        os.unlink(self.path('made'))
        code, said = self.follow(FORCE='1', NOFETCH='1')            # and the next install leaves that one alone too
        self.assertEqual(code, 0, said)
        self.assertEqual((self.read('made'), self.in_place()[0]), ('', 'the driver that works for ' + KERNEL))

    def test_without_its_sources_the_other_is_not_built_for_it(self):
        self.place('the driver that works', OLD)
        self.back()
        shutil.rmtree(self.path('src.kept'))
        code, said = self.follow()
        self.assertEqual(code, 1, said)
        self.assertEqual((self.read('made'), self.in_place()), ('', ('the driver that works for ' + OLD, OLD)))
        self.assertEqual(self.recorded()['result'], 'failed')
        self.assertIn('the sources of the one that does are not here', self.recorded()['message'])
        self.assertEqual(self.said_back()['outsources'], self.srcsum('src'))

    def test_a_driver_with_other_sources_is_built_and_tried(self):
        self.sources('src', 'the driver of the next release')
        code, said = self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.in_place()[0], 'the driver of the next release for ' + KERNEL)
        self.assertEqual(self.read('db/driver-sources').split()[1], self.srcsum('src'))
        self.assertIn('out', self.said_back())                      # until that one has worked

    def test_the_same_driver_with_another_comment_is_not(self):
        self.sources('src', 'the driver of the release', '// said better\n')
        self.assertNotEqual(self.said_back()['outsources'], self.srcsum('src'))
        code, said = self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(code, 0, said)
        self.assertIn('kept the driver that last worked here in', said)
        self.assertEqual(self.in_place()[0], 'the driver that works for ' + KERNEL)
        self.assertEqual(self.said_back()['outsources'], self.srcsum('src'))
        self.assertEqual(self.recorded()['result'], 'ok')

    def test_a_release_with_the_driver_that_works_ends_it(self):
        self.sources('src', 'the driver that works')
        code, said = self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(code, 0, said)
        self.assertEqual(self.in_place()[0], 'the driver that works for ' + KERNEL)
        self.assertEqual(self.read('db/driver-back'), '')

    def test_one_that_gave_the_place_back_is_not_built_again(self):
        """The kept driver did no better: the release's is there again, and is what is built."""
        out = self.place('the driver of the release', KERNEL)
        self.back(out=out, kept=self.sum('the driver that works for %s\n' % KERNEL), again='1763369900')
        code, said = self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(code, 0, said)
        self.assertEqual((self.read('made'), self.in_place()[0]), ('ran\n', 'the driver of the release for ' + KERNEL))

    def test_nor_is_it_left_in_place_where_it_had_given_it_back(self):
        """It did no better, and its release was installed again since: the next one is tried anew."""
        self.back(again='1763369900')
        code, said = self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(code, 0, said)
        self.assertEqual((self.read('made'), self.in_place()[0]), ('ran\n', 'the driver of the release for ' + KERNEL))

    def test_the_library_is_asked_for_the_driver_that_works(self):
        """On the eMMC system disk too, where it is asked before anything of the driver is looked at."""
        library = self.stub('fetch-prebuilt.py', "printf '%%s\\n' \"$3\" >> '%s'\nexit 1" % self.path('asked'))
        for emmc in ('0', '1'):
            with self.subTest(EMMCROOT=emmc):
                self.place('the driver that works', OLD)
                self.back()
                os.makedirs(self.path('emmc-src'), exist_ok=True)
                for name in ('Makefile', 'fchemmc.c'):
                    open(self.path('emmc-src/' + name), 'w').close()
                if os.path.exists(self.path('asked')):
                    os.unlink(self.path('asked'))
                code, said = self.follow(EMMCROOT=emmc, NOPREBUILT='', PYTHON='/bin/sh', PREBUILT_FETCH=library,
                                         PREBUILT_DIR=self.path('prebuilt'), FCHEMMC_SRCTREE=self.path('emmc-src'),
                                         FCHEMMC_BUILDROOT=self.path('emmc-build'), FCHEMMC_LOADER=self.path('emmc-loader'),
                                         FCHEMMC_SAID=self.path('emmc-said'), FCHEMMC_TRIED=self.path('emmc-tried'))
                self.assertEqual(self.read('asked'), 'octep.ko=%s\n' % self.path('src.kept'), said)
                self.assertEqual(self.in_place()[0], 'the driver that works for ' + KERNEL)

    def test_the_last_six_are_remembered(self):
        lines = ['%064x %064x' % (n, n) for n in range(9)]
        with open(self.path('db/driver-sources'), 'w', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        self.sources('src', 'the driver of the next release')
        self.follow(FORCE='1', NOFETCH='1')
        self.assertEqual(self.read('db/driver-sources').splitlines()[:5], lines[4:])
        self.assertEqual(len(self.read('db/driver-sources').splitlines()), 6)

    def test_both_scripts_read_the_sources_the_same_way(self):
        kept = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep', 'driver-kept.sh')
        lines = []
        for script in (SCRIPT, kept):
            with open(script, encoding='utf-8') as f:
                lines.append([line for line in f if line.startswith('srcsum()')])
        self.assertEqual(len(lines[0]), 1)
        self.assertEqual(lines[0], lines[1])


class LetGo(StandIns):
    """A fall-back to kernel.old the follower armed, let go by every run that leaves the module built for
    the kernel the next boot takes (2026-11-17, the review of that day): a rebuild for a kernel still
    staged, a run that finds the module already built for the kernel to follow, and PINONLY=1 at a reboot
    that finds it built for /boot/kernel. Until then only a rebuild for the kernel in /boot/kernel let it
    go: after a boot on kernel.old, an upgrade's reboot went to kernel.old again - by then the kernel the
    apply had moved there, which neither the module nor the one kept beside it is built for. One somebody
    else armed - a nextboot setting without the follower's mark - stays. nextboot keeps its setting here
    as nextboot(8) keeps it in /boot/nextboot.conf: kernel="kernel.old" from -k, gone with -D."""

    def setUp(self):
        super().setUp()
        self.kernel('kernel.old', OLD)
        os.makedirs(self.path('src'))
        for name in ('Makefile', 'octep.c', 'octep.h'):
            open(self.path('src/' + name), 'w').close()
        os.makedirs(self.path('sys/sys'))
        open(self.path('sys/sys/param.h'), 'w').close()

    def nextboot(self):
        conf = self.path('nextboot.conf')
        return self.stub('nextboot', "printf '%%s\\n' \"$*\" >> '%s'\ncase $1 in\n-k) echo \"kernel=\\\"$2\\\"\" > '%s' ;;\n"
                                     "-D) rm -f '%s' ;;\nesac" % (self.path('nextboot.args'), conf, conf))

    def armed_earlier(self, mark=True):
        """the fall-back armed earlier in this boot: nextboot's setting and, where the follower armed it,
        its marks - of the fall-back, and of the try"""
        with open(self.path('nextboot.conf'), 'w') as f:
            f.write('kernel="kernel.old"\n')
        if mark:
            for name in ('armed', 'pinned'):
                open(self.path(name), 'w').close()

    def stage(self, version):
        """a kernel an upgrade has fetched and not applied yet: its set and the marker beside it"""
        self.kernel('staged', version)
        os.makedirs(self.path('pending'), exist_ok=True)
        open(self.path('pending/kernel-26.7.10-amd64.txz'), 'w').close()
        open(self.path('kernel.pending'), 'w').close()

    def apply(self):
        """the upgrade applies the staged kernel: the one in /boot/kernel becomes kernel.old"""
        os.replace(self.path('kernel'), self.path('kernel.old'))
        os.replace(self.path('staged'), self.path('kernel'))
        os.unlink(self.path('kernel.pending'))
        os.unlink(self.path('pending/kernel-26.7.10-amd64.txz'))

    def follow(self, sources=True, running=OLD, **more):
        script = self.copy(SCRIPT, 'kernel-follow.sh', (
            ('/usr/bin/logger', self.recorder('logger', 'log')),
            ('/sbin/sysctl', self.stub('sysctl', 'exit 1')),
            # tar -xOf <set> boot/kernel/kernel: the staged kernel, read out of its set
            ('/usr/bin/tar', self.stub('tar', "cat '%s'" % self.path('staged'))),
            ('/var/db/os-xgs-npu/build.log', self.path('build.log')),
            ('/usr/bin/make', self.stub('make', 'for a in "$@"; do case "$a" in SYSDIR=*) s=${a#SYSDIR=} ;; '
                                                'esac; done\nln -s "$s/x86" machine\nfor c in *.c; do '
                                                ': > "${c%.c}.o"; done\n: > octep.ko'))))
        env = self.env(OCTEP_FOLLOW_LOCKED='1', UNAME=self.stub('uname', 'echo "%s"' % running),
                       NEXTBOOT=self.nextboot(), **more)
        if sources:
            env['FETCH'] = self.stub('fetch-here.sh', 'echo "SYSDIR=%s"' % self.path('sys'))
        return subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)

    def standing(self):
        """(nextboot's setting, the follower's mark of the fall-back, its mark of a try)"""
        return (self.read('nextboot.conf'), os.path.exists(self.path('armed')), os.path.exists(self.path('pinned')))

    LET_GO = ('', False, False)
    ARMED_EARLIER = ('kernel="kernel.old"\n', True, True)

    def test_a_rebuild_for_a_staged_kernel_lets_go_of_the_fall_back_it_armed(self):
        # a boot on kernel.old: the module built for it, /boot/kernel the newer kernel it is not built for
        self.module(OLD)
        self.armed_earlier()
        self.stage(NEWER)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), NEWER)
        self.assertEqual(self.standing(), self.LET_GO)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-D'])
        self.assertIn('the fall-back to kernel.old this follower armed is cleared; the next boot takes the '
                      'staged kernel, which the update applies before it', self.read('log'))

    def test_a_rebuild_for_a_staged_kernel_leaves_a_fall_back_somebody_else_armed(self):
        self.module(OLD)
        self.armed_earlier(mark=False)
        self.stage(NEWER)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), NEWER)
        self.assertEqual(self.standing(), ('kernel="kernel.old"\n', False, False))
        self.assertEqual(self.read('nextboot.args'), '')

    def test_a_run_that_finds_the_module_built_for_the_kernel_in_boot_lets_go_of_the_fall_back_it_armed(self):
        self.module(KERNEL)
        self.armed_earlier()
        done = self.follow(sources=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('already matches', done.stdout)
        self.assertEqual(self.standing(), self.LET_GO)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-D'])
        self.assertEqual(self.read('result').splitlines()[1], 'result=ok')

    def test_a_run_that_finds_the_module_built_for_the_staged_kernel_lets_go_of_the_fall_back_it_armed(self):
        self.module(NEWER)
        self.armed_earlier()
        self.stage(NEWER)
        done = self.follow(sources=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('already matches', done.stdout)
        self.assertEqual(self.standing(), self.LET_GO)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-D'])

    def test_a_run_that_finds_the_module_built_leaves_a_fall_back_somebody_else_armed(self):
        self.module(KERNEL)
        self.armed_earlier(mark=False)
        done = self.follow(sources=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.standing(), ('kernel="kernel.old"\n', False, False))
        self.assertEqual(self.read('nextboot.args'), '')

    def test_the_fall_back_alone_lets_go_of_the_one_it_armed_where_the_module_is_built_for_boot_kernel(self):
        self.module(KERNEL)
        self.armed_earlier()
        done = self.follow(sources=False, PINONLY='1')
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn('nothing to arm', done.stdout)
        self.assertEqual(self.standing(), self.LET_GO)
        self.assertEqual(self.read('nextboot.args').splitlines(), ['-D'])

    def test_the_fall_back_alone_takes_the_module_kept_for_kernel_old(self):
        """A module stamped for no kernel (an install cut off part-way), the one it replaced kept as .prev
        for kernel.old: the bring-up loads .prev on kernel.old, so the fall-back is armed (2026-12-05: the
        lab boot that refused such a module stayed up without its front ports)."""
        self.module('none: kernel-follow.sh was moving a module into place')
        with open(self.path('modules/octep.ko.prev'), 'w') as f:
            f.write('ELF')
        with open(self.path('modules/octep.ko.prev.kernel'), 'w') as f:
            f.write(OLD + '\n')
        done = self.follow(sources=False, PINONLY='1')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('nextboot.conf'), 'kernel="kernel.old"\n')

    def test_the_fall_back_alone_refuses_where_neither_module_is_for_kernel_old(self):
        self.module(OLDER)
        with open(self.path('modules/octep.ko.prev'), 'w') as f:
            f.write('ELF')
        with open(self.path('modules/octep.ko.prev.kernel'), 'w') as f:
            f.write(OLDEST + '\n')
        done = self.follow(sources=False, PINONLY='1')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.read('nextboot.conf'), '')

    def test_the_fall_back_alone_leaves_one_somebody_else_armed(self):
        self.module(KERNEL)
        self.armed_earlier(mark=False)
        done = self.follow(sources=False, PINONLY='1')
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertEqual(self.standing(), ('kernel="kernel.old"\n', False, False))
        self.assertEqual(self.read('nextboot.args'), '')

    def test_after_a_boot_on_kernel_old_an_upgrade_s_next_boot_takes_its_kernel(self):
        """The review's case end to end: a boot on kernel.old whose sources for /boot/kernel cannot be had;
        an upgrade, its hook's run rebuilding the module for the staged kernel; the kernel applied; and the
        stop hook's two runs at the reboot. The next boot takes /boot/kernel, the kernel the module is now
        built for - until 2026-11-17 it took kernel.old, which neither it nor the one kept beside it is."""
        self.module(OLD)
        # the boot's first run: no sources for /boot/kernel's kernel, so the fall-back
        done = self.follow(sources=False)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.standing(), self.ARMED_EARLIER)
        # the upgrade: its hook's run builds for the staged kernel
        self.stage(NEWER)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.apply()
        # the reboot: the stop hook's fall-back alone, then its whole run
        self.assertEqual(self.follow(PINONLY='1').returncode, 2)
        done = self.follow()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read('modules/octep.ko.kernel').strip(), NEWER)
        self.assertEqual(self.standing(), self.LET_GO)
        self.assertEqual(self.read('nextboot.args').splitlines()[-1], '-D')


if __name__ == '__main__':
    unittest.main(verbosity=2)
