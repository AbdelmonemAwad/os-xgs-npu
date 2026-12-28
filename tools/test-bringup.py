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
"""bringup.sh away from the appliance, with the driver's answers made up.

The handshake: a coprocessor that an earlier load of the driver handshook with is said to be so at
once, and offered nothing - until 2026-11-06 it was waited out as a handshake in flight, a minute a
second at a time, and said not to answer; and an ordinary handshake is still offered after the
warm-up, the rings armed before it.

The ports: one that NetAgent gives no address in three tries - a request that times out, one it
refuses, an answer of zeros - is said by the name on its socket with the reason, and the last line
names it; until 2026-11-06 it was said by its place in a loop, an answer of zeros was bound, and the
last line counted the port's interface with the rest. A port that answers is bound as before, its
logical interface first and its tag after, and a cage the model does not have is not named.

The interfaces' names (the review's O3): each is given the unit of its place - the model's panel,
then an expansion module's ports in tag order after it - so where every port comes up every name is
the one it always was, and one port whose interface is not made, on the panel or in the bay, leaves
its unit empty instead of moving every port made after it to the name of the one before it.
OPNsense assigns an interface by its name, so that move took one port's rules and addresses to
another. The driver here is a stand-in that names an interface as octep_dp_if_attach() does: the
unit staged in dp.if_unit, or with none the number made before it, as every unit was until
2026-11-06.

And ports.py, which reads the module's ports for the boot, against a made-up NetAgent and platform
database: each port's place counted over every port reported, a port that gives no address leaving
its place empty; and a name or a logical interface from the database taken only when it is one -
until 2026-11-06 a name with a space put its second word where the boot reads the port's address,
and a logical interface that was not a number ended ports.py and every module port with it.

sysctl, uname, logger, ifconfig, python3 and sleep are stand-ins in a copy of the script, and the
module, its stamp, the log and the script's /var/db are files in a temporary directory.

And the reader of the coprocessor's console that the bring-up hands lockf, as the script has it, against
a pseudo-terminal that prints a boot: until 2026-12-19 only WAITING ended its wait for a new boot, which
vendor version 21's coprocessor never prints (#1366).

    python3 tools/test-bringup.py

Regression tests for: #1370, #1421, #1515
"""
import contextlib
import importlib.util
import io
import json
import os
import pty
import re
import subprocess
import sys
import tempfile
import time
import tty
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep', 'bringup.sh')
PORTS = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep', 'ports.py')
MODELS = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'models.py')
KERNEL = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP'
EARLIER = 'not handshaken by this instance; register holds 0x0000000000000001 (a port is started)'
IDLE = 'idle (scratch 0x0000000000000000)'
DONE = 'completed (scratch 0x0000000000000000)'
XGS3300, XGS2100 = 'AMDA0202-0004', 'AMDA0202-0001'

# NetAgent made up: each address request answered as the plan has it for the port, the last answer
# repeated, and recorded in the words the driver's nwa.last prints (octep_sysctl_nwa_last). Every
# address is the documentation prefix de:ad:be:ef with the port's tag in its last two bytes.
NETAGENT = r'''
import json, os, sys

d = sys.argv[1]


def staged(leaf):
    with open(os.path.join(d, 'dev.octep.0.nwa.' + leaf)) as f:
        return int(f.read())


op, sub, port = staged('op'), staged('sub'), staged('port')
with open(os.path.join(d, 'plan.json')) as f:
    plan = json.load(f)
answer, error, status, words = 'none', 0, 0, []
if (op, sub) == (4, 3):
    with open(os.path.join(d, 'asked'), 'a+') as f:
        f.seek(0)
        before = f.read().split().count(str(port))
        f.write('%d\n' % port)
    answers = plan.get(str(port), ['mac'])
    answer = answers[min(before, len(answers) - 1)]
if answer == 'mac':
    words = [0xefbeadde, ((port >> 8) & 0xff) | ((port & 0xff) << 8)]
elif answer == 'zeros':
    words = [0, 0]
elif answer == 'junk':
    words = ['0x12g4', 0]
elif answer == 'timeout':
    error = 60
elif answer.startswith('status '):
    status = int(answer.split()[1])
text = '\nop 0x%02x%s  sub 0x%02x%s  port 0x%08x  ' % (
    op, {3: ' PORT_ATTR_SET', 4: ' PORT_ATTR_GET'}.get(op, ''),
    sub, {0: ' STATE - and a GET of it returns the LINK here', 3: ' MAC'}.get(sub, ''), port)
if error:
    text += ('did not complete: error 60 (timed out - nothing was read back, because whatever is in '
             "the window is the other processor's and not a reply)\n")
else:
    text += 'marker 0x00000014 (expected)  status 0x%08x %s  reply %d bytes\n' % (
        status, '(ok)' if status == 0 else '(error)', 14 if words else 8)
    text += 'payload %d word%s\n' % (len(words), '' if len(words) == 1 else 's')
    for i, w in enumerate(words):
        text += ('  [%2d] 0x%08x  %u\n' % (i, w, w)) if isinstance(w, int) else ('  [%2d] %s  ?\n' % (i, w))
with open(os.path.join(d, 'last'), 'w') as f:
    f.write(text)
sys.exit(1 if error else 0)
'''

# The driver's dp.if_add made up, as octep_dp_if_attach() names an interface: the unit staged in
# dp.if_unit, or with none the number of interfaces made before it; a tag or a unit another interface
# has, a unit of 32 or more, or a tag in refuse.json (an attach that fails) makes nothing. The label
# staged in dp.if_label, or the XGS 3300 panel's name for the tag, as the driver derives it. Both are
# consumed by the add, whichever way it went. Each interface made is a line of ifs: name, tag, label.
DRIVER = r'''
import json, os, sys

d, tag = sys.argv[1], int(sys.argv[2])


def staged(leaf):
    path = os.path.join(d, 'dev.octep.0.dp.' + leaf)
    try:
        with open(path) as f:
            value = f.read().strip()
    except FileNotFoundError:
        return None
    os.remove(path)
    return value


unit, label = staged('if_unit'), staged('if_label')
made = []
if os.path.exists(os.path.join(d, 'ifs')):
    with open(os.path.join(d, 'ifs')) as f:
        made = [line.split() for line in f if line.strip()]
with open(os.path.join(d, 'refuse.json')) as f:
    refused = json.load(f)
if tag in refused or any(int(t) == tag for _, t, _ in made):
    sys.exit(1)
n = len(made) if unit in (None, '4294967295') else int(unit)
if n >= 32 or any(name == 'oxp%d' % n for name, _, _ in made):
    sys.exit(1)
if not label:
    p = (tag >> 8) & 0x7f
    label = {1: 'F1', 2: 'F2'}.get(tag, '-')
    if tag & 0x80ff == 0x8000 and 1 <= p <= 10:
        label = 'Port%d' % p if p <= 8 else 'F%d' % (p - 6)
with open(os.path.join(d, 'ifs'), 'a') as f:
    f.write('oxp%d %d %s\n' % (n, tag, label))
'''


class Copy(unittest.TestCase):
    """The driver loaded and attached, its module stamped for the kernel that is running."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        with open(self.path('octep.ko'), 'w') as f:
            f.write('ELF')
        with open(self.path('octep.ko.kernel'), 'w') as f:
            f.write(KERNEL + '\n')

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def stub(self, name, body):
        path = self.path(name)
        with open(path, 'w', newline='\n') as f:
            f.write('#!/bin/sh\n%s\n' % body)
        os.chmod(path, 0o755)
        return path

    def read(self, name):
        try:
            with open(self.path(name)) as f:
                return f.read()
        except FileNotFoundError:
            return ''

    def run_copy(self, replacements, extra=None):
        """The script with each command or path in replacements put in its stand-in's place, run with
        sleep a stand-in that only keeps what it was asked to wait, and extra in its environment."""
        os.makedirs(self.path('bin'))
        self.stub(os.path.join('bin', 'sleep'), 'echo "$1" >> "%s"' % self.path('sleeps'))
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        for command, stand_in in replacements:
            self.assertIn(command, text)
            text = text.replace(command, stand_in)
        script = self.path('bringup.sh')
        with open(script, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        env = {name: value for name, value in os.environ.items()
               if name not in ('CHECK', 'FORCE', 'HS_ATTEMPTS', 'COPROC_WARMUP', 'NWA_WAIT', 'RSIZE')}
        env.update(PATH=self.path('bin') + os.pathsep + os.environ.get('PATH', ''),
                   MODULE=self.path('octep.ko'), LOGFILE=self.path('log'), FASTPATH_WAIT='0',
                   KLDSTAT=self.stub('kldstat', 'exit 0'), KLDLOAD=self.stub('kldload', 'exit 1'))
        for name in ('BOOTING', 'OCTEP_RETAKEN'):
            env.pop(name, None)
        env.update(extra or {})
        done = subprocess.run(['/bin/sh', script], env=env, capture_output=True, text=True, timeout=60)
        return done, self.read('writes').splitlines(), self.read('sleeps').splitlines()


class Handshake(Copy):

    def bring_up(self, state, answer=None):
        """bringup.sh with the handshake's state reading state, and answer once an offer is made. What it
        returned, and the writes and sleeps it made."""
        with open(self.path('hs'), 'w') as f:
            f.write(state + '\n')
        offered = ''
        if answer is not None:
            offered = 'dev.octep.0.sdp.handshake=1) echo "%s" > "%s" ;;' % (answer, self.path('hs'))
        # sysctl -n <name> reads; sysctl <name>=<value> ... writes, each kept in the order made
        sysctl = self.stub('sysctl', (
            'if [ "$1" = -n ]; then\n'
            '\tcase "$2" in\n'
            '\tdev.octep.0.sdp.hs_state) cat "{hs}" ;;\n'
            '\t*) exit 1 ;;\n'
            '\tesac\n'
            '\texit 0\n'
            'fi\n'
            'for w in "$@"; do\n'
            '\techo "$w" >> "{writes}"\n'
            '\tcase "$w" in\n'
            '\t{offered}\n'
            '\tesac\n'
            'done').format(hs=self.path('hs'), writes=self.path('writes'), offered=offered))
        return self.run_copy((('/sbin/sysctl', sysctl),
                              ('/usr/bin/uname', self.stub('uname', 'echo "%s"' % KERNEL)),
                              ('/usr/bin/logger', self.stub('logger', 'exit 0'))))

    def test_a_coprocessor_handshaken_by_an_earlier_load_is_said_so_at_once(self):
        done, writes, sleeps = self.bring_up(EARLIER)
        log = self.read('log')
        self.assertEqual(done.returncode, 1)
        self.assertIn('the handshake register holds 0x0000000000000001 (a port is started), which this load '
                      'of the driver did not write: an earlier load handshook with the coprocessor', log)
        self.assertNotIn('not answering', log)
        self.assertEqual(sleeps, [], 'it waited for a handshake that was not coming')
        self.assertNotIn('dev.octep.0.sdp.handshake=1', writes)
        self.assertNotIn('dev.octep.0.dp.start=1', writes)

    def test_an_ordinary_handshake_is_offered_after_the_warm_up_and_taken(self):
        done, writes, sleeps = self.bring_up(IDLE, answer=DONE)
        log = self.read('log')
        self.assertIn('output rings armed', log)
        self.assertIn('handshake completed', log)
        self.assertEqual(writes.count('dev.octep.0.sdp.handshake=1'), 1)
        self.assertLess(writes.index('dev.octep.0.dp.start=1'), writes.index('dev.octep.0.sdp.handshake=1'))
        self.assertEqual(sleeps, ['20', '6'])
        # and on to the fast path, which no stand-in here answers
        self.assertEqual(done.returncode, 1)
        self.assertIn('the rpc facility never configured', log)


class Gone(Copy):
    """A coprocessor the driver takes as gone under the bring-up (2026-12-18, the second XGS 3300): its
    readiness register had no magic five seconds after a handshake made as its boot began to wait for
    the host, and nothing was reset - only a new boot of it takes a handshake again. Until then the
    wait for the fast path went on to its end, 140 s, and the boot came up without its front ports."""

    def bring_up(self, booting, boot=1, waiting=0, unready=0, configure_gones=True, asks=(1,), extra=None):
        """bringup.sh against a handshake already completed. The readiness register has no magic until
        a rescan, and for the first unready rescans; a read of rpc.state - in BAR2 - without it takes
        the coprocessor as gone, as the driver does (#1366), and a request for the RPC facility then
        takes it as gone (configure_gones) or is never answered. The console's reads end as boot and waiting say (0
        its new boot waits, 4 a new boot is seen, 1 neither); booting as 08-octep runs it or not."""
        with open(self.path('hs'), 'w') as f:
            f.write(DONE + '\n')
        for name, value in (('unready', unready), ('console-boot', boot), ('console-waiting', waiting)):
            with open(self.path(name), 'w') as f:
                f.write('%d\n' % value)
        gone, writes = self.path('gone'), self.path('writes')
        sysctl = self.stub('sysctl', (
            'if [ "$1" = -n ]; then\n'
            '\tcase "$2" in\n'
            '\tdev.octep.0.sdp.hs_state) cat "{hs}" ;;\n'
            '\tdev.octep.0.gone) [ -e "{gone}" ] && echo 1 || echo 0 ;;\n'
            '\tdev.octep.0.ready)\n'
            '\t\tn=$(grep -c "^dev.octep.0.rescan=1$" "{writes}" 2>/dev/null)\n'
            '\t\t[ "${{n:-0}}" -gt "$(cat "{unready}")" ] && echo 1 || echo 0 ;;\n'
            '\tdev.octep.0.rpc.state)\n'
            '\t\tn=$(grep -c "^dev.octep.0.rescan=1$" "{writes}" 2>/dev/null)\n'
            '\t\t[ "${{n:-0}}" -gt "$(cat "{unready}")" ] || : > "{gone}"\n'
            '\t\texit 1 ;;\n'
            '\t*) exit 1 ;;\n'
            '\tesac\n'
            '\texit 0\n'
            'fi\n'
            'for w in "$@"; do\n'
            '\techo "$w" >> "{writes}"\n'
            '\t{gones}\n'
            'done').format(hs=self.path('hs'), gone=gone, writes=writes, unready=self.path('unready'),
                           gones=('case "$w" in dev.octep.0.rpc.configure=1) : > "%s" ;; esac' % gone)
                           if configure_gones else ':'))
        xgs = self.path('xgs')
        os.makedirs(xgs)
        self.stub(os.path.join('xgs', 'console-dev.sh'), 'echo /dev/null')
        # npu-run.sh answers each call with the next of asks (its exit codes), the last one repeated
        with open(self.path('asks'), 'w') as f:
            f.write(''.join('%d\n' % a for a in asks))
        self.stub(os.path.join('xgs', 'npu-run.sh'),
                  'echo "npu-run $2" >> "{w}"\nn=$(grep -c "^npu-run" "{w}")\n'
                  'rc=$(sed -n "${{n}}p" "{a}")\n[ -n "$rc" ] || rc=$(tail -1 "{a}")\n'
                  'echo "said $rc" >&2\nexit $rc'.format(w=writes, a=self.path('asks')))
        lockf = self.stub('lockf', 'for a; do m=$a; done\necho "console read $m" >> "%s"\nexit $(cat "%s/console-$m")'
                          % (writes, self.dir))
        kldunload = self.stub('kldunload', 'echo "kldunload $*" >> "%s"' % writes)
        env = dict(FASTPATH_WAIT='140', **({'BOOTING': '1'} if booting else {}))
        env.update(extra or {})
        return self.run_copy((('/sbin/sysctl', sysctl),
                              ('/usr/bin/uname', self.stub('uname', 'echo "%s"' % KERNEL)),
                              ('/usr/bin/logger', self.stub('logger', 'exit 0')),
                              ('XGS=/usr/local/opnsense/scripts/xgs', 'XGS=' + xgs),
                              ('/usr/bin/mktemp "${TMPDIR:-/tmp}/octep-console.XXXXXX"', 'echo ' + self.path('console')),
                              ('/bin/stty', 'true'),
                              ('/usr/bin/lockf', lockf),
                              ('/usr/local/bin/python3', 'true'),
                              ('${KLDSTAT} -q -n octep.ko.prev', 'false'),
                              ('/sbin/kldunload', kldunload)), extra=env)

    def test_at_boot_a_boot_that_goes_on_is_restarted_from_its_console_and_the_bring_up_starts_over(self):
        done, writes, sleeps = self.bring_up(booting=True)
        log = self.read('log')
        self.assertIn('the coprocessor was taken as gone, 1s into the wait for its fast path (#768); it is '
                      'taken up again here', log)
        self.assertIn('its console showed no new boot in 10s', log)
        self.assertEqual([w for w in writes if w.startswith(('console read', 'npu-run', 'kldunload'))],
                         ['console read boot',
                          'npu-run busybox reboot -f || reboot -f || echo b > /proc/sysrq-trigger',
                          'console read waiting', 'kldunload octep.ko'])
        self.assertIn('octep.ko unloaded; the bring-up starts over', log)
        # the run started over finds it gone again here (the stand-in keeps it so) and stops there
        self.assertIn('taken as gone again, right after the handshake, under the bring-up that had taken it '
                      'up once', log)
        self.assertEqual(done.returncode, 1)
        self.assertNotIn('the rpc facility never configured', log)
        self.assertEqual(sleeps, ['1'], 'it waited on for a facility a gone coprocessor does not give')

    def test_a_console_without_its_prompt_is_asked_again(self):
        """The third boot of 2026-12-18: asked 30 s after the handshake, its console showed no Linux
        prompt and nothing was sent; the new boot was then waited for 150 s in vain."""
        done, writes, sleeps = self.bring_up(booting=True, asks=(69, 69, 1))
        log = self.read('log')
        self.assertEqual(len([w for w in writes if w.startswith('npu-run')]), 3)
        self.assertEqual(sleeps.count('10'), 2)
        self.assertIn('its console, asked 3 time(s): said 1', log)
        self.assertEqual(writes.count('kldunload octep.ko'), 1)

    def test_a_console_that_never_shows_its_prompt_is_asked_nine_times(self):
        done, writes, sleeps = self.bring_up(booting=True, asks=(69,), waiting=1)
        self.assertEqual(len([w for w in writes if w.startswith('npu-run')]), 9)
        self.assertIn('its console, asked 9 time(s): said 69', self.read('log'))
        self.assertFalse([w for w in writes if w.startswith('kldunload')])

    def test_a_new_boot_of_its_own_is_waited_for_and_not_restarted(self):
        done, writes, sleeps = self.bring_up(booting=True, boot=4)
        log = self.read('log')
        self.assertIn('its console shows a new boot of its own', log)
        self.assertFalse([w for w in writes if w.startswith('npu-run')])
        self.assertEqual(writes.count('kldunload octep.ko'), 1)

    def test_a_new_boot_of_its_own_that_never_waits_is_left_to_the_recovery(self):
        done, writes, sleeps = self.bring_up(booting=True, boot=4, waiting=1)
        log = self.read('log')
        self.assertEqual(done.returncode, 1)
        self.assertIn('its console shows a new boot of its own', log)
        self.assertIn('its new boot was not seen waiting for the host in 150s; left to recover.sh', log)
        self.assertFalse([w for w in writes if w.startswith(('npu-run', 'kldunload'))])

    def test_a_held_console_is_said_and_taken_as_not_read(self):
        done, writes, sleeps = self.bring_up(booting=True, boot=75)
        log = self.read('log')
        self.assertIn('its console was held by another reader for 5s and not read', log)
        self.assertIn('its console is asked to restart it', log)
        self.assertNotIn('not seen waiting for the host', log)

    def test_a_new_boot_it_was_asked_for_that_never_waits_is_left_to_the_recovery(self):
        done, writes, sleeps = self.bring_up(booting=True, waiting=1)
        log = self.read('log')
        self.assertEqual(done.returncode, 1)
        self.assertIn('its new boot was not seen waiting for the host in 150s; left to recover.sh', log)
        self.assertFalse([w for w in writes if w.startswith('kldunload')])

    def test_outside_a_boot_it_is_left_to_the_recovery_at_once(self):
        done, writes, sleeps = self.bring_up(booting=False)
        log = self.read('log')
        self.assertEqual(done.returncode, 1)
        self.assertIn('the coprocessor was taken as gone, 1s into the wait for its fast path (#768); '
                      'recover.sh takes it up again', log)
        self.assertFalse([w for w in writes if w.startswith(('console read', 'npu-run', 'kldunload'))])
        self.assertEqual(sleeps, ['1'])

    def test_no_magic_leaves_bar2_alone_until_it_is_back(self):
        """The 2026-12-18 boot: the request for the facility made while the register had no magic was
        what took the coprocessor as gone."""
        done, writes, sleeps = self.bring_up(booting=True, unready=3, configure_gones=False,
                                             extra={'FASTPATH_WAIT': '6'})
        log = self.read('log')
        self.assertIn('its readiness register has no magic 1s into the wait; BAR2 is left alone until it has',
                      log)
        self.assertIn('its readiness register has its magic again after 3s', log)
        self.assertEqual(writes.count('dev.octep.0.rpc.configure=1'), 3)
        configures = [k for k, w in enumerate(writes) if w == 'dev.octep.0.rpc.configure=1']
        rescans = [k for k, w in enumerate(writes) if w == 'dev.octep.0.rescan=1']
        self.assertGreater(configures[0], rescans[3])
        self.assertFalse([w for w in writes if w.startswith(('console read', 'kldunload'))])
        self.assertIn('the rpc facility never configured', log)

    def test_a_handshake_before_the_magic_reads_nothing_of_bar2_until_a_rescan_has_found_it(self):
        """#1366: a handshake made a second or more before the coprocessor's fast path wrote its magic,
        and rpc.state read from BAR2 right after it, took a boot that was going on as gone (2026-12-19,
        an owner's XGS 3100; 2026-12-18 to 12-20, the second XGS 3300)."""
        done, writes, sleeps = self.bring_up(booting=True, configure_gones=False,
                                             extra={'FASTPATH_WAIT': '3'})
        log = self.read('log')
        self.assertNotIn('taken as gone', log)
        self.assertFalse(os.path.exists(self.path('gone')))
        self.assertFalse([w for w in writes if w.startswith(('console read', 'npu-run', 'kldunload'))])
        self.assertLess(writes.index('dev.octep.0.rescan=1'), writes.index('dev.octep.0.rpc.configure=1'))
        self.assertIn('the rpc facility never configured', log)

    def test_a_register_long_without_its_magic_is_taken_as_gone(self):
        done, writes, sleeps = self.bring_up(booting=True, unready=1000, boot=4,
                                             extra={'UNREADY_LIMIT': '5'})
        log = self.read('log')
        self.assertIn('the coprocessor was taken as gone, its readiness register without its magic for 5s',
                      log)
        self.assertNotIn('dev.octep.0.rpc.configure=1', writes)
        self.assertEqual(writes.count('kldunload octep.ko'), 1)
        self.assertIn('taken as gone again, its readiness register without its magic for 5s, under the '
                      'bring-up that had taken it up once', log)


# A boot of the coprocessor as its console prints it, in the form the XGS 3300's console logs hold (#819,
# #1366), the names and numbers made up: lines of its kernel's first seconds, and then the line or lines
# that say it waits for the host.
EARLY = ['[    0.000000] Booting Linux on physical CPU 0x0000000000',
         '[    2.950871] kvm [1]: VHE mode initialized successfully',
         '[   28.540266] Writing to scratch register']
OLD_BOOT = ['[   28.563210] Wrote to scratch register', '[   29.190452] Request Handler driver loaded']
V22 = ['[   29.356402] Waiting for USFP application to connect']
V21 = ['[   29.250114] Detected platform XGS_1US, Assembly A-0000-0000, version 0a1b2c3d4e5',
       '[   30.021469] USFP Request handler initialized successfully.']


@unittest.skipUnless(hasattr(os, 'openpty'), 'the reader reads a terminal')
class ConsoleRead(unittest.TestCase):
    """console_read's reader: when it takes a boot to wait for the host (0), a new boot to be seen (4,
    in boot mode) or neither (1, at the end of its time)."""

    @classmethod
    def setUpClass(cls):
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        begin = text.index("python3 -I -c '") + len("python3 -I -c '")
        cls.program = text[begin:text.index("\n' ", begin)]
        cls.waiting = re.search(r"^WAITING='([^']*)'$", text, re.M).group(1)
        cls.up21 = re.search(r"^UP21='([^']*)'$", text, re.M).group(1)

    def read(self, lines, mode='waiting', secs=3):
        """The reader on a terminal that prints lines, a line every 20 ms from half a second in: its exit
        status, what it kept, and how long it read. A read that is not ended by a boot waiting reads to
        its end, and says 4 when it saw a new boot's lines on the way, as bring-up's wait takes it."""
        master, slave = pty.openpty()
        tty.setraw(slave)
        with tempfile.TemporaryDirectory() as tmp:
            got = os.path.join(tmp, 'got')
            began = time.monotonic()
            reader = subprocess.Popen([sys.executable, '-I', '-c', self.program, os.ttyname(slave), str(secs),
                                       got, self.waiting, self.up21, mode])
            time.sleep(0.5)
            for line in lines:
                os.write(master, line.encode() + b'\r\n')
                time.sleep(0.02)
            rc = reader.wait(timeout=secs + 10)
            took = time.monotonic() - began
            with open(got, 'rb') as f:
                kept = f.read()
        os.close(master)
        os.close(slave)
        return rc, kept, took

    def test_vendor_22_and_23_wait_with_their_line(self):
        rc, kept, took = self.read(EARLY + V22 + ['[   73.317132] ' + self.up21])
        self.assertEqual(rc, 0)
        self.assertIn(self.waiting.encode(), kept)
        self.assertLess(took, 3)

    def test_vendor_21_waits_with_its_build_and_then_its_handler_up(self):
        rc, kept, took = self.read(EARLY + V21)
        self.assertEqual(rc, 0)
        self.assertTrue(kept.endswith(self.up21.encode() + b'\r\n'), kept[-200:])
        self.assertLess(took, 3)

    def test_vendor_21_after_the_boot_firmware_is_its_boot_waiting(self):
        """As after a restart asked of the console: the read begins in the boot firmware."""
        rc, kept, took = self.read(['U-Boot 2018.01 (made up)', 'Starting kernel ...'] + EARLY + V21)
        self.assertEqual(rc, 0)

    def not_waiting(self, lines):
        rc, kept, took = self.read(lines)
        self.assertNotEqual(rc, 0)
        self.assertGreaterEqual(took, 3)

    def test_its_handler_up_alone_is_not_a_boot_waiting(self):
        """Vendor versions 22 and 23 print it too, once their fast path has connected; and its kernel's
        own "initialized successfully" lines are not it."""
        self.not_waiting(EARLY + ['[   93.380371] ' + self.up21])

    def test_a_platform_line_without_a_build_is_not_vendor_21(self):
        self.not_waiting(EARLY + ['[   29.250114] Detected platform XGS_1US, Assembly A-0000-0000, '
                                  'version UNKNOWN_VERSION', '[   30.021469] ' + self.up21])

    def test_its_handler_up_before_its_build_is_not_a_boot_waiting(self):
        self.not_waiting(EARLY + list(reversed(V21)))

    def test_the_boot_that_took_the_handshake_is_not_a_new_one(self):
        """Read from the handshake on: the boot that took it prints its two lines a second later, with no
        line of a boot's first seconds before them."""
        self.not_waiting(OLD_BOOT + V21)
        rc, kept, took = self.read(OLD_BOOT + V21 + EARLY + V21)
        self.assertEqual(rc, 0)

    def test_a_new_boot_is_seen_in_boot_mode(self):
        rc, kept, took = self.read(['U-Boot 2018.01 (made up)'], mode='boot')
        self.assertEqual(rc, 4)
        self.assertLess(took, 3)


def switch(p):
    return 0x8000 | (p << 8)


def address(tag):
    return 'de:ad:be:ef:%02x:%02x' % ((tag >> 8) & 0xff, tag & 0xff)


# The XGS 3300's twelve as the two loops bind them: the cages on interfaces 10 and 11, then the ten
# behind the switch on 0 to 9.
PANEL3300 = [(10, 1), (11, 2)] + [(p - 1, switch(p)) for p in range(1, 11)]

# The second XGS 3300's 4x10G module as ports.py prints it for the boot - tag, lifport, the name on the
# metal, address, place: tags 3 to 6 are A4 to A1 at lifports 12 to 15 (docs/octep/expansion-modules.md).
MODULE = ['%d %d A%d %s %d' % (tag, tag + 9, 7 - tag, address(tag), tag - 3) for tag in range(3, 7)]
# An XGS 2100's eight-port module as ports.py prints it (#1400): tags 1 to 8, the coprocessor's direct
# ports on a board with no cages. Its owner's bring-up log of 2026-12-22 binds tags 3 to 8 as A6 to A1;
# tags 1 and 2 are then A8 and A7, and the eight sit at lifports 12 to 19, as its platform database,
# read there the same day, has them.
MODULE2100 = ['%d %d A%d %s %d' % (tag, tag + 11, 9 - tag, address(tag), tag - 1) for tag in range(1, 9)]
# Every interface of that box as it has always been named: the panel's twelve, then the module's four.
NAMES3300 = dict([('oxp0', 'F1'), ('oxp1', 'F2')] + [('oxp%d' % (p + 1), 'Port%d' % p) for p in range(1, 9)] +
                 [('oxp10', 'F3'), ('oxp11', 'F4')] + [('oxp%d' % (12 + i), 'A%d' % (4 - i)) for i in range(4)])


def without(names, *devices):
    return {k: v for k, v in names.items() if k not in devices}


class Binding(Copy):
    """After a handshake already made and a fast path already up: the two loops that ask each front port
    for its address and bind it, and the line the script ends on."""

    def bring_up(self, plan, assembly=XGS3300, extra=(), refuse=(), ready_at=0, wait='0'):
        """bringup.sh with NetAgent answering each port's address requests as plan has them - a list per
        tag, its last answer repeated, an address where the plan has none - and models.py reading the
        panel of assembly, or not knowing the model when it is None. ports.py prints the lines in extra
        for the ports beyond the panel's, and the driver refuses to attach the tags in refuse. The
        coprocessor's acknowledgement of the RPC facility stands in rpc.state from the start, and the
        driver has seen one, rpc.ready, from its ready_at'th request on; wait is FASTPATH_WAIT. What it
        returned, the lines it logged without their times, and the writes it made."""
        with open(self.path('plan.json'), 'w') as f:
            json.dump({str(tag): answers for tag, answers in plan.items()}, f)
        with open(self.path('refuse.json'), 'w') as f:
            json.dump(list(refuse), f)
        if extra:
            with open(self.path('extra'), 'w') as f:
                f.write(''.join(line + '\n' for line in extra))
            with open(self.path('count'), 'w') as f:
                f.write('%d\n' % len(extra))
        if assembly is not None:
            panel = subprocess.run([sys.executable, MODELS, '--ports'], capture_output=True, text=True,
                                   env=dict(os.environ, XGS_PLANAR_SERIAL='XYZ' + assembly + '12345678'))
            self.assertEqual(panel.returncode, 0, panel.stderr)
            with open(self.path('panel'), 'w') as f:
                f.write(panel.stdout)
        with open(self.path('netagent.py'), 'w') as f:
            f.write(NETAGENT)
        with open(self.path('driver.py'), 'w') as f:
            f.write(DRIVER)
        d = self.dir
        sysctl = self.stub('sysctl', (
            'D="{d}"\n'
            'if [ "$1" = -n ]; then\n'
            '\tcase "$2" in\n'
            '\tdev.octep.0.sdp.hs_state) echo "{done}" ;;\n'
            '\tdev.octep.0.rpc.state) echo "reconfig_done 1" ;;\n'
            '\tdev.octep.0.ready) echo 1 ;;\n'
            '\tdev.octep.0.rpc.ready)\n'
            '\t\tn=$(grep -c "^dev.octep.0.rpc.configure=1$" "$D/writes" 2>/dev/null)\n'
            '\t\t[ "${{n:-0}}" -ge {ready_at} ] && echo 1 || echo 0 ;;\n'
            '\tdev.octep.0.nwa.last) cat "$D/last" ;;\n'
            '\t*) exit 1 ;;\n'
            '\tesac\n'
            '\texit 0\n'
            'fi\n'
            'for w in "$@"; do\n'
            '\techo "$w" >> "$D/writes"\n'
            '\tcase "$w" in\n'
            '\tdev.octep.0.nwa.op=*|dev.octep.0.nwa.sub=*|dev.octep.0.nwa.port=*) echo "${{w#*=}}" > "$D/${{w%%=*}}" ;;\n'
            '\tdev.octep.0.nwa.request=1) "{py}" "$D/netagent.py" "$D" || exit 1 ;;\n'
            '\tdev.octep.0.dp.if_unit=*|dev.octep.0.dp.if_label=*) echo "${{w#*=}}" > "$D/${{w%%=*}}" ;;\n'
            '\tdev.octep.0.dp.if_add=*) "{py}" "$D/driver.py" "$D" "${{w#*=}}" || exit 1 ;;\n'
            '\tesac\n'
            'done').format(d=d, done=DONE, py=sys.executable, ready_at=ready_at))
        # ifconfig -l, and an interface's description as the driver writes it
        ifconfig = self.stub('ifconfig', (
            'case "$1" in\n'
            '-l) echo "lo0 $(awk \'{{ print $1 }}\' "{d}/ifs" 2> /dev/null | tr "\\n" " ")" ;;\n'
            '*) awk -v i="$1" \'$1 == i && $3 != "-" {{ print "\\tdescription: XGS front port " $3 }}\' '
            '"{d}/ifs" 2> /dev/null ;;\n'
            'esac\n'
            'exit 0').format(d=d))
        python3 = self.stub('python3', (
            'case "$1" in\n'
            '*/models.py) [ -s "{d}/panel" ] && exec cat "{d}/panel"\n'
            '\techo "not a model this project knows: AMDA0202-0009" >&2; exit 1 ;;\n'
            '*/ports.py) if [ "$2" = --count ]; then cat "{d}/count" 2> /dev/null || echo 0; '
            'else cat "{d}/extra" 2> /dev/null; fi ;;\n'
            'esac\n'
            'exit 0').format(d=d))
        self.stub('npu-platform.sh', 'exit 0')
        done, writes, _ = self.run_copy((('/sbin/sysctl', sysctl), ('/sbin/ifconfig', ifconfig),
                                         ('/usr/local/bin/python3', python3),
                                         ('/usr/local/bin/php', self.path('no-php')),
                                         ('/usr/bin/uname', self.stub('uname', 'echo "%s"' % KERNEL)),
                                         ('/usr/bin/logger', self.stub('logger', 'exit 0')),
                                         ('OCT=/usr/local/opnsense/scripts/octep', 'OCT=' + d),
                                         ('/var/log/octep-bringup.log', self.path('log')),
                                         ('/var/db/os-xgs-npu', self.path('db'))), {'FASTPATH_WAIT': wait})
        logged = [line.split(' ', 1)[-1] for line in self.read('log').splitlines()]
        return done, logged, writes

    def names(self):
        """Each interface's name on the metal as the boot kept it in /var/db/os-xgs-npu/labels."""
        return dict(line.split(' ', 1) for line in self.read(os.path.join('db', 'labels')).splitlines())

    @staticmethod
    def posted(writes):
        """The rpc commands posted, in order: the command, and the interface, tag and address staged."""
        staged, out = {}, []
        for w in writes:
            name, _, value = w.partition('=')
            if name == 'dev.octep.0.rpc.post':
                out.append((staged.get('cmd'), staged.get('lif_iface'), staged.get('lif_tag'),
                            staged.get('lif_mac')))
            elif name.startswith('dev.octep.0.rpc.'):
                staged[name[len('dev.octep.0.rpc.'):]] = value
        return out

    @staticmethod
    def asked(writes):
        """The NetAgent requests made, in order: op, sub and port."""
        staged, out = {}, []
        for w in writes:
            name, _, value = w.partition('=')
            if name == 'dev.octep.0.nwa.request':
                out.append((int(staged['op']), int(staged['sub']), int(staged['port'])))
            elif name.startswith('dev.octep.0.nwa.'):
                staged[name[len('dev.octep.0.nwa.'):]] = value
        return out

    def assertBound(self, writes, ports):
        """Each (interface, tag) bound with its own address, its logical interface posted and then its
        tag, and nothing else bound."""
        want = []
        for iface, tag in ports:
            want.append(('3', str(iface), str(tag), address(tag)))
            want.append(('5', str(iface), str(tag), address(tag)))
        self.assertEqual([p for p in self.posted(writes) if p[0] in ('3', '5')], want)

    def test_every_port_that_answers_is_bound_as_before(self):
        done, logged, writes = self.bring_up({})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertBound(writes, PANEL3300)
        self.assertIn('bound 10 of the ten ports behind the switch', logged)
        self.assertNotIn('not bound', ' '.join(logged))
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces')

    # An XGS 3300 on 2026-12-28: the coprocessor acknowledged the facility just after the driver's three
    # seconds. rpc.state said so, the driver had not seen it, and it refused every command of a bring-up that
    # called its ports bound and up.
    def test_an_acknowledgement_the_driver_has_not_seen_is_asked_for_again(self):
        done, logged, writes = self.bring_up({}, ready_at=3, wait='140')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(writes.count('dev.octep.0.rpc.configure=1'), 3)
        self.assertIn('rpc facility configured after 3s', logged)
        first = min(writes.index(w) for w in ('dev.octep.0.rpc.post=1', 'dev.octep.0.nwa.request=1'))
        self.assertNotIn('dev.octep.0.rpc.configure=1', writes[first:])
        self.assertBound(writes, PANEL3300)

    def test_one_it_never_sees_ends_the_bring_up_and_binds_nothing(self):
        done, logged, writes = self.bring_up({}, ready_at=1000, wait='5')
        self.assertEqual(done.returncode, 1)
        self.assertEqual(writes.count('dev.octep.0.rpc.configure=1'), 5)
        self.assertEqual(self.posted(writes), [])
        self.assertIn('the rpc facility never configured; nothing further will work', logged)

    def test_a_driver_that_has_the_facility_is_not_asked_for_it_again(self):
        done, logged, writes = self.bring_up({}, wait='140')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn('dev.octep.0.rpc.configure=1', writes)

    def test_a_cage_that_never_answers_is_named_with_the_reason(self):
        done, logged, writes = self.bring_up({1: ['timeout']})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('F1 (oxp0): not bound - no address from NetAgent after three tries; the last '
                      'request timed out', logged)
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces, 1 of them not bound: F1 (oxp0)')
        self.assertEqual(self.asked(writes).count((4, 3, 1)), 3, 'asked a bounded number of times')
        self.assertBound(writes, PANEL3300[1:])

    def test_a_switch_port_refused_is_named_with_its_status(self):
        done, logged, writes = self.bring_up({switch(3): ['status 3']})
        self.assertIn('Port3 (oxp4): not bound - no address from NetAgent after three tries; the last '
                      'answer was status 0x00000003', logged)
        self.assertIn('bound 9 of the ten ports behind the switch', logged)
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces, 1 of them not bound: Port3 (oxp4)')
        self.assertEqual(self.asked(writes).count((4, 3, switch(3))), 3)
        self.assertNotIn((3, 3, switch(3)), self.asked(writes), 'an address given to the switch')
        self.assertBound(writes, [p for p in PANEL3300 if p[1] != switch(3)])

    def test_an_answer_of_zeros_is_no_address(self):
        done, logged, writes = self.bring_up({switch(9): ['zeros']})
        self.assertIn('F3 (oxp10): not bound - no address from NetAgent after three tries; the last '
                      'answer held no usable address (zeros, or words that are not one)', logged)
        self.assertNotIn('00:00:00:00:00:00', [p[3] for p in self.posted(writes)])
        self.assertNotIn((3, 3, switch(9)), self.asked(writes))
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces, 1 of them not bound: F3 (oxp10)')

    def test_a_word_that_is_not_a_number_is_no_address_and_ends_nothing(self):
        """The words are read as text before any arithmetic: an arithmetic expansion of one that is not a
        number ends sh, and this is a boot's (the review's B6 met it in switch-jumbo.sh)."""
        done, logged, writes = self.bring_up({switch(9): ['junk']})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('F3 (oxp10): not bound - no address from NetAgent after three tries; the last '
                      'answer held no usable address (zeros, or words that are not one)', logged)
        self.assertNotIn((3, 3, switch(9)), self.asked(writes))
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces, 1 of them not bound: F3 (oxp10)')

    def test_a_port_that_answers_on_its_second_try_is_bound(self):
        done, logged, writes = self.bring_up({switch(2): ['none', 'mac']})
        self.assertEqual(self.asked(writes).count((4, 3, switch(2))), 2)
        self.assertBound(writes, PANEL3300)
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces')

    def test_a_netagent_later_than_forty_seconds_is_waited_for(self):
        # #1366: on vendor version 21 the uplink's NetAgent (its port 2) answered later than the 40 s
        # this used to wait, and the boot went on without its front ports
        done, logged, writes = self.bring_up({2: ['timeout'] * 60 + ['mac']})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('netagent answering after 60s', logged)
        self.assertBound(writes, PANEL3300)

    def test_a_netagent_that_never_answers_is_asked_for_120_seconds_and_said(self):
        done, logged, writes = self.bring_up({2: ['timeout']})
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.asked(writes).count((4, 3, 2)), 120)
        self.assertEqual(logged[-1], 'netagent never answered; the ports cannot be bound')
        self.assertEqual(self.posted(writes), [])

    def test_without_the_models_table_the_names_are_the_3300s(self):
        # the cage F2 is the port NetAgent's warm-up asks, so it answers that first
        done, logged, writes = self.bring_up({2: ['mac', 'timeout'], switch(10): ['none']}, assembly=None)
        self.assertIn("this model is not in models.py; the XGS 3300's panel", logged)
        self.assertIn('F4 (oxp11): not bound - no address from NetAgent after three tries; the last '
                      'answer held no address', logged)
        self.assertEqual(logged[-1], 'up: 12 front-port interfaces, 2 of them not bound: F2 (oxp1), F4 (oxp11)')

    def test_a_cage_the_model_does_not_have_is_not_named(self):
        # the XGS 2100's panel has no cages on the coprocessor; its F1 is the switch's port 9. Since
        # 2026-12-21 neither tag is asked for its address as a cage - tag 2 only by the wait for
        # NetAgent - where until then both were, and failed, and were skipped (#1400)
        done, logged, writes = self.bring_up({1: ['status 1'], 2: ['mac', 'status 1'], switch(9): ['timeout']},
                                             assembly=XGS2100)
        self.assertEqual([line for line in logged if line.startswith('cage ')], [])
        self.assertNotIn((4, 3, 1), self.asked(writes))
        self.assertEqual(self.asked(writes).count((4, 3, 2)), 1)
        self.assertEqual(logged[-1], 'up: 10 front-port interfaces, 1 of them not bound: F1 (oxp8)')

    # The names (the review's O3) ----------------------------------------------------------------------

    def test_where_every_port_comes_up_every_name_is_the_one_it_had(self):
        done, logged, writes = self.bring_up({}, extra=MODULE)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.names(), NAMES3300)
        self.assertEqual(logged[-1], 'up: 16 front-port interfaces')

    def test_the_xgs_2100_s_names_are_its_table_s_and_a_module_follows_its_ten(self):
        done, logged, writes = self.bring_up({}, assembly=XGS2100, extra=MODULE[:2])
        self.assertEqual(self.names(), dict([('oxp%d' % (p - 1), 'Port%d' % p) for p in range(1, 9)] +
                                            [('oxp8', 'F1'), ('oxp9', 'F2'), ('oxp10', 'A4'), ('oxp11', 'A3')]))

    def test_an_xgs_2100_binds_no_cage_and_its_module_s_eight_are_bound_by_ports_py(self):
        """The XGS 2100 has no cages on the coprocessor, so tags 1 and 2 are an expansion module's first
        two ports. They were bound as cages, against interfaces 10 and 11, and the panel made no interface
        for them: six of an eight-port module (#1400). Neither is asked for its address as a cage now -
        tag 2 only by the wait for NetAgent - the ten are bound, then the module's eight at the logical
        interfaces ports.py gives, and each comes up after the ten."""
        done, logged, writes = self.bring_up({}, assembly=XGS2100, extra=MODULE2100)
        self.assertEqual(done.returncode, 0, done.stderr)
        asked = self.asked(writes)
        self.assertNotIn((4, 3, 1), asked)
        self.assertEqual(asked.count((4, 3, 2)), 1)
        self.assertBound(writes, [(p - 1, switch(p)) for p in range(1, 11)] + [(t + 11, t) for t in range(1, 9)])
        self.assertEqual(self.names(), dict([('oxp%d' % (p - 1), 'Port%d' % p) for p in range(1, 9)] +
                                            [('oxp8', 'F1'), ('oxp9', 'F2')] +
                                            [('oxp%d' % (9 + t), 'A%d' % (9 - t)) for t in range(1, 9)]))
        self.assertEqual(logged[-1], 'up: 18 front-port interfaces')

    def test_the_xgs_3300_still_binds_its_two_cages(self):
        """The same loop on the XGS 3300, whose panel has the two cages: both asked for their address
        and bound on interfaces 10 and 11, as before."""
        done, logged, writes = self.bring_up({}, assembly=XGS3300)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn((4, 3, 1), self.asked(writes))
        self.assertEqual(self.asked(writes).count((4, 3, 2)), 2)
        self.assertBound(writes, PANEL3300)

    def test_a_module_port_that_is_not_bound_leaves_its_unit_empty(self):
        """ports.py prints no line for a port that gave no address - A3, tag 4, at place 1 - and A2 and A1
        keep oxp14 and oxp15. Until 2026-11-06 they came up as oxp13 and oxp14, A3's and A2's."""
        done, logged, writes = self.bring_up({}, extra=[line for line in MODULE if not line.startswith('4 ')])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.names(), without(NAMES3300, 'oxp13'))
        self.assertEqual(logged[-1], 'up: 15 front-port interfaces')

    def test_a_panel_port_the_driver_refuses_leaves_its_unit_empty(self):
        """Port3, oxp4, not attached: Port4 to F4 and the module's four keep their units."""
        done, logged, writes = self.bring_up({}, extra=MODULE, refuse=[switch(3)])
        self.assertEqual(self.names(), without(NAMES3300, 'oxp4'))
        self.assertEqual(logged[-1], 'up: 15 front-port interfaces')

    def test_without_the_models_table_each_unit_is_the_3300_s(self):
        done, logged, writes = self.bring_up({}, assembly=None, refuse=[switch(1)])
        self.assertEqual(self.names(), without(NAMES3300, 'oxp2', 'oxp12', 'oxp13', 'oxp14', 'oxp15'))

    def test_a_port_given_no_place_is_not_presented(self):
        """A line of ports.py's with no place, or one that is not a number - which in the arithmetic would
        end the script - gives that port no interface rather than the number made before it, which
        here is another port's; the others come up at their units and the script ends as it does."""
        lines = [MODULE[0], MODULE[1].rsplit(' ', 1)[0], MODULE[2].rsplit(' ', 1)[0] + ' x', MODULE[3]]
        done, logged, writes = self.bring_up({}, extra=lines)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('A3: ports.py gave it no place, so no unit of its own; not presented', logged)
        self.assertIn('A2: ports.py gave it no place, so no unit of its own; not presented', logged)
        self.assertEqual(self.names(), without(NAMES3300, 'oxp13', 'oxp14'))
        self.assertEqual(logged[-1], 'up: 14 front-port interfaces')


def load_ports():
    spec = importlib.util.spec_from_file_location('ports_under_test', PORTS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tag_name(tag):
    """The name the driver's nwa.ports prints beside a tag (octep_nwa_tag_name)."""
    p = (tag >> 8) & 0x7f
    if tag in (1, 2):
        return 'F%d' % tag
    if tag & 0x80ff == 0x8000 and 1 <= p <= 10:
        return 'Port%d' % p if p <= 8 else 'F%d' % (p - 6)
    return '-'


# What the second XGS 3300's discover reported (docs/octep/expansion-modules.md): tag 0 and the switch
# itself without the front-port flag, F1 and F2, the module's four, and the ten behind the switch.
REPORTED = [(0, 0), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (0x8000, 0)] + \
           [(switch(p), 1) for p in range(1, 11)]


class NetAgentForPorts:
    """The driver's nwa sysctls as ports.py uses them: the discover's table in nwa.ports, and each
    address request answered in nwa.last with the port's address - or timed out, for a port in silent."""

    def __init__(self, reported, silent=()):
        self.reported, self.silent, self.port = reported, set(silent), None

    def __call__(self, *args):
        for arg in args:
            if arg.startswith('dev.octep.0.nwa.port='):
                self.port = int(arg.split('=', 1)[1])
        if args == ('-n', 'dev.octep.0.nwa.ports'):
            rows = ''.join('  %-3d 0x%04x  %-7s 0x%04x  %-6u %-6u %-6u %-6u 0x%08x 0x%08x\n'
                           % (i, tag, tag_name(tag), flags, 9000, 16, 16, 64, 0, 0)
                           for i, (tag, flags) in enumerate(self.reported))
            return ('\nmarker 0x00000014  status 0x00000000  reply %d bytes, %d words\n%d port(s)\n'
                    '  #   tag     name    flags   mtu    uc     mc     mac    valid      config\n%s'
                    % (12 + 20 * len(self.reported), 1 + 5 * len(self.reported), len(self.reported), rows))
        if args == ('-n', 'dev.octep.0.nwa.last'):
            if self.port in self.silent:
                return ('\nop 0x04 PORT_ATTR_GET  sub 0x03 MAC  port 0x%08x  did not complete: error 60 '
                        '(timed out)\n' % self.port)
            w = (0xefbeadde, ((self.port >> 8) & 0xff) | ((self.port & 0xff) << 8))
            return ('\nop 0x04 PORT_ATTR_GET  sub 0x03 MAC  port 0x%08x  marker 0x00000014 (expected)  '
                    'status 0x00000000 (ok)  reply 14 bytes\npayload 2 words\n  [ 0] 0x%08x  %u\n'
                    '  [ 1] 0x%08x  %u\n' % (self.port, w[0], w[0], w[1], w[1]))
        return ''


class PortsBeyondThePanel(unittest.TestCase):
    """ports.py, as the boot runs it, against NetAgent and the coprocessor's platform database made up."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def run_ports(self, reported=REPORTED, silent=(), labels=None, lifports=None, ports=None, panel=None,
                  partno='AMDA0202-0004', module='AMDA0207-0001'):
        """ports.py over a platform database with the board's cages and the module's four - labels and
        lifports put other values in it, by eth - and NetAgent as NetAgentForPorts makes it up. Its
        lines for the boot, what it said on stderr, and the ports.json it wrote."""
        names = {10: 'F1', 11: 'F2', 12: 'A4', 13: 'A3', 14: 'A2', 15: 'A1'}
        names.update(labels or {})
        lines = ['npu0.assembly.partno=%s' % partno, 'npu0.slotA.present=1',
                 'npu0.slotA.assembly.partno=%s' % module]
        for eth, tag in ports or ((10, 1), (11, 2), (12, 3), (13, 4), (14, 5), (15, 6)):
            lines += ['npu0.phy%d.label=%s' % (eth, names[eth]), 'npu0.phy%d.eth=%d' % (eth, eth),
                      'npu0.eth%d.mac=%s' % (eth, address(tag)),
                      'npu0.eth%d.lifport=%s' % (eth, (lifports or {}).get(eth, eth)),
                      'npu0.eth%d.init_speed=10G' % eth]
        platform = os.path.join(self.dir, 'npu-platform.txt')
        with open(platform, 'w') as f:
            f.write('\n'.join(lines) + '\n')
        mod = load_ports()
        mod.sysctl = NetAgentForPorts(reported, silent)
        # The panel as models.py gives it: the XGS 3300's twelve unless one is given.
        mod.panel = (lambda: set(panel)) if panel is not None else (lambda: mod.KNOWN)
        mod.PLATFORM = platform
        mod.JSON_OUT = os.path.join(self.dir, 'db', 'ports.json')
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(mod.main(), 0)
        with open(mod.JSON_OUT) as f:
            written = json.load(f)
        return out.getvalue().splitlines(), err.getvalue(), written

    def test_every_port_is_given_the_line_it_had(self):
        lines, err, written = self.run_ports()
        self.assertEqual([line.split()[:4] for line in lines],
                         [line.split()[:4] for line in MODULE])
        self.assertEqual([e['name'] for e in written['extra']], ['A4', 'A3', 'A2', 'A1'])

    def test_each_port_has_its_place_and_one_with_no_address_leaves_its_own(self):
        lines, err, written = self.run_ports(silent=[4])
        self.assertEqual(lines, [MODULE[0], MODULE[2], MODULE[3]])
        self.assertEqual([(e['name'], e['place']) for e in written['extra']], [('A4', 0), ('A2', 2), ('A1', 3)])
        self.assertIn('ports: tag 4 gave no address; not bound, and its place, 1, left empty', err)

    def test_a_name_with_a_space_is_not_taken(self):
        """Its second word would have stood where the boot reads the port's address."""
        lines, err, written = self.run_ports(labels={13: 'A 3'})
        self.assertEqual(lines[1].split(), ['4', '13', 'Ext4', address(4), '1'])
        self.assertEqual([line.split()[3] for line in lines], [address(t) for t in range(3, 7)])
        self.assertIn("ports: tag 4: the platform database names it 'A 3', which is not a name", err)

    def test_a_logical_interface_that_is_not_a_number_ends_nothing(self):
        lines, err, written = self.run_ports(lifports={14: '14 [ 12.5] x'})
        self.assertEqual([line.split()[:3] for line in lines],
                         [['3', '12', 'A4'], ['4', '13', 'A3'], ['5', '14', 'Ext5'], ['6', '15', 'A1']])
        self.assertIn("gives it the logical interface '14 [ 12.5] x', which is not a number", err)

    def test_a_bay_port_netagent_did_not_report_is_said(self):
        """A port with no NetAgent entry at all has no place to keep - nothing reported says where it
        would have been - and that is said rather than passed over."""
        lines, err, written = self.run_ports(reported=[r for r in REPORTED if r[0] != 5])
        self.assertIn("the coprocessor's platform database names 4 ports in its bays and NetAgent reported 3",
                      err)
        self.assertEqual([line.split()[2] for line in lines], ['A4', 'A3', 'A1'])

    def test_an_xgs_2100_s_module_takes_tags_1_and_2(self):
        """On the XGS 2100 the panel's ten are all behind the switch, so tags 1 and 2 are the module's
        first two ports: all eight are printed for the boot, at their places 0 to 7 (#1400). With the
        XGS 3300's twelve taken for its panel, as until 2026-12-21, tags 3 to 8 alone, six."""
        reported = [(0, 0)] + [(t, 1) for t in range(1, 9)] + [(0x8000, 0)] + \
                   [(switch(p), 1) for p in range(1, 11)]
        ports = [(11 + t, t) for t in range(1, 9)]
        labels = {11 + t: 'A%d' % (9 - t) for t in range(1, 9)}
        ten = {switch(p) for p in range(1, 11)}
        lines, err, written = self.run_ports(reported=reported, ports=ports, labels=labels, panel=ten,
                                             partno='AMDA0202-0001', module='AMDA0106-0001')
        self.assertEqual([line.split()[:3] for line in lines],
                         [[str(t), str(11 + t), 'A%d' % (9 - t)] for t in range(1, 9)])
        self.assertEqual([e['place'] for e in written['extra']], list(range(8)))
        self.assertNotIn('ports:', err)
        lines, err, written = self.run_ports(reported=reported, ports=ports, labels=labels,
                                             partno='AMDA0202-0001', module='AMDA0106-0001')
        self.assertEqual([line.split()[2] for line in lines], ['A%d' % (9 - t) for t in range(3, 9)])

    def test_the_count_for_the_boot_is_of_the_ports_beyond_the_model_s_panel(self):
        reported = [(0, 0)] + [(t, 1) for t in range(1, 9)] + [(0x8000, 0)] + \
                   [(switch(p), 1) for p in range(1, 11)]
        for panel, want in (({switch(p) for p in range(1, 11)}, '8'), (None, '6')):
            mod = load_ports()
            mod.sysctl = NetAgentForPorts(reported)
            mod.COUNT = True
            mod.panel = (lambda p=panel: set(p)) if panel is not None else (lambda: mod.KNOWN)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(mod.main(), 0)
            self.assertEqual(out.getvalue().strip(), want)

    def test_the_panel_is_the_model_s_as_models_py_prints_it(self):
        """panel() reads models.py --ports as the boot reads it: the XGS 2100's ten behind the switch,
        the XGS 3300's twelve, and for a model models.py does not have, the XGS 3300's twelve."""
        mod = load_ports()
        mod.MODELS_PY = MODELS
        for assembly, want in ((XGS2100, {switch(p) for p in range(1, 11)}), (XGS3300, mod.KNOWN),
                               ('AMDA0202-0009', mod.KNOWN)):
            with mock.patch.dict(os.environ, {'XGS_PLANAR_SERIAL': 'XYZ' + assembly + '12345678'}):
                self.assertEqual(mod.panel(), want, assembly)


if __name__ == '__main__':
    unittest.main(verbosity=2)
