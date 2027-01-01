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
"""scripts/xgs/recover.sh, the coprocessor taken up again in place, on both families: what it counts as
done. Two things it did not count until 2026-11-06 (a review of the code):

  - OPNsense's reload of its interfaces, rc.reload_all: its result went to /dev/null, and a reload
    that stopped part-way was a recovery done on the heartbeat alone (the review's O8). It is a
    recovery not done now, which fastpath.py restarts the appliance for, and what the reload said last
    is in its lines;
  - on the XGS 3300, the device's detach that the driver refuses for a moment and says "try again"
    (octep_detach): the first refusal was final, and the appliance was restarted (O9). It is asked
    again now, every five seconds, six times in all.

And since #984 a reload that does not end is ended at a limit of its own, and the recovery goes on with a
warning that names the step it waited in, what it left waiting and what holds the lock it waits for. And
each step that can wait is named to waits.py while it runs, with the seconds after which it is late, so
that what a late one waits in is in the log before anything is ended (waits.py itself: tools/test-waits.py).

recover.sh runs as a copy whose paths point at stand-ins - the driver's sysctls, kldstat, kldunload,
devctl, pciconf, the coprocessor's console log, the reset bridge, rc.reload_all, the system log, ps and
fstat - under /bin/sh, so on Linux. sleep is a stand-in that does not sleep, and on the XGS 3300 each sleep is a moment in which the
coprocessor's console says that its new boot waits for the host. Nothing here comes from an appliance.

And, since #1366, vendor version 21's way of saying it: its build, then its request handler up, where
22's and 23's print WAITING. Until 2026-12-19 only WAITING counted, and on vendor version 21 the
recovery never saw a new boot.

And, since #1297, the XGS 136's network agent, which gives its front ports their links: waited for after
the driver's load, and without it the coprocessor reset once more, once. Until 2026-12-27 it was not asked
for, and a coprocessor that came back without it was a recovery done, every port down.

And two that came with 2026-12-28: the Intrusion Detection ended right before the driver goes, and started
again however the recovery ends (#1512), where until then it filled its log while the ports were away; and a
fast path that is asked no heartbeat, vendor version 21's on the XGS 2100 to 3300, whose recovery ended as
failed whatever it had done (#1502).

And, since the end of 2026: a reload that stopped by itself is asked once more, and where neither went through, or
one was ended at its limit, what the front ports have of the configuration decides (whole.py, a stand-in here;
tools/test-whole.py has the real one) - all of it, and the recovery goes on; a part missing, and it says so in the
words fastpath.py restarts the appliance for. And "recover.sh ports", for front ports none of which works though
nothing says that the fast path has stopped (#1503): the driver, which still reads the coprocessor, goes first on
the ARMADA and is told to let go of it on the OCTEON TX. Where the host does not reset the coprocessor, it stays:
whether it does is asked before the driver goes.

    python3 tools/test-recover.py

Regression tests for: #966, #1231, #1370, #1517, #1537
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RECOVER = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'recover.sh')
WAITS = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'waits.py')
POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'
WAITING = 'Waiting for USFP application to connect'
# vendor version 21's two lines for it, the names and numbers made up (bringup.sh, UP21)
V21 = ['[   29.250114] Detected platform XGS_1US, Assembly A-0000-0000, version 0a1b2c3d4e5',
       '[   30.021469] USFP Request handler initialized successfully.']
# the running kernel as uname -v says it, and two others a module may be stamped for
KERNEL_NOW = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n275000-c962f76493b6 SMP'
KERNEL_BEFORE = 'FreeBSD 15.1-RELEASE-p5 stable/26.7-n274800-0a1b2c3d4e5f SMP'
KERNEL_NEXT = 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n275200-5f4e3d2c1b0a SMP'
FATAL = ("PHP Fatal error:  Uncaught Error: Call to undefined function made_up() in "
         "/usr/local/etc/inc/plugins.inc.d/made-up.inc:12")


@unittest.skipUnless(POSIX, 'recover.sh runs under /bin/sh')
class Appliance(unittest.TestCase):
    """A made-up appliance of FAMILY, its coprocessor taken as gone by the driver and its fast path
    answering the heartbeat again once the driver is up."""

    FAMILY = None

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.dir = self.tmp.name
        self.bin = os.path.join(d, 'bin')
        for sub in ('bin', 'sysctl', 'scripts/xgs', 'scripts/octep', 'scripts/npuctl', 'tmp'):
            os.makedirs(os.path.join(d, sub))
        self.write('calls', None)
        self.write('npu-console.log', 'an earlier boot of the coprocessor')
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        self.node('dev.%s.0.gone' % drv, '1')
        self.node('dev.%s.0.gone_at' % drv, '100')
        self.node('dev.%s.0.heartbeat.state' % drv, 'alive')
        self.write('detach-refusals', '0')
        self.write('reload-exit', '0')
        self.write('reload-said', 'Configuring interfaces...done.')

        # sysctl -n <node>: the node's file, or no such node
        self.script(os.path.join(self.bin, 'sysctl'),
                    '[ "$1" = -n ] || exit 0\n[ -f "%s/sysctl/$2" ] || exit 1\ncat "%s/sysctl/$2"'
                    % (d, d))
        # FreeBSD's stat -f %z: the size
        self.script(os.path.join(self.bin, 'stat'), 'for f; do :; done\nwc -c < "$f" | tr -d " "')
        # no sleeping; on the XGS 3300 the coprocessor's new boot waits for the host meanwhile
        self.script(os.path.join(self.bin, 'sleep'),
                    'echo "sleep $*" >> "%s/calls"\necho "%s" >> "%s/npu-console.log"'
                    % (d, WAITING if self.FAMILY == 'octeontx' else 'nothing', d))
        self.script(os.path.join(d, 'scripts', 'xgs', 'board.sh'),
                    'echo "%s %s"' % ('202' if self.FAMILY == 'octeontx' else '201', self.FAMILY))
        if self.FAMILY == 'octeontx':
            self.script(os.path.join(self.bin, 'pciconf'),
                        "[ \"$1\" = -l ] && printf 'octep0@pci0:1:0:0:\\tclass=0x0b4000 rev=0x09 hdr=0x00 "
                        "vendor=0x177d device=0xa300\\n'")
            self.stub('kldstat', 'case "$*" in *octep.ko.prev*) exit 1 ;; esac')
            self.stub('kldunload', 'exit 1')		# refused: IPsec associations point into the module
            # its detach refused as many times as detach-refusals says, then done
            self.stub('devctl', 'if [ "$1" = detach ]; then n=$(cat "%s/detach-refusals")\n'
                                '\t[ "$n" -gt 0 ] || exit 0\n\techo $((n - 1)) > "%s/detach-refusals"\n'
                                '\techo "devctl: Failed to detach octep0: Device busy" >&2\n\texit 1\nfi'
                      % (d, d))
            self.stub(os.path.join('..', 'scripts', 'octep', 'bringup.sh'))
        else:
            self.script(os.path.join(self.bin, 'pciconf'),
                        "case $1 in\n-l) printf 'npuep0@pci0:1:0:0:\\tclass=0x020000 card=0x00000000 "
                        "chip=0x708011ab rev=0x00 hdr=0x00\\n' ;;\n-r) echo 708011ab ;;\nesac")
            self.stub('kldstat', 'case "$*" in *npuep.ko.prev*) exit 1 ;; esac')
            self.stub('kldunload')
            self.stub('python3')		# the reset bridge's pulse, mcp2210.py
            self.script(os.path.join(self.bin, 'ifconfig'), '[ "$1" = npup1 ]')
            self.stub(os.path.join('..', '07-npuep'))
            self.node('dev.npuep.0.nwa.ready', '1')		# the coprocessor's network agent, there (#1297)
        for name in ('kldload', 'configctl', 'daemon'):
            self.stub(name)
        # what a reload ended at its limit is looked at with (#984): no process and no open file, unless a
        # test says otherwise - FreeBSD's ps -o sid,wchan and fstat, which Linux's do not stand in for
        self.stub('ps')
        self.stub('fstat')
        # the Intrusion Detection's stop and restart (ids-ports.sh): what they say is in ids-stop-said, ids-said
        self.write('ids-said', None)
        self.write('ids-stop-said', None)
        self.stub(os.path.join('..', 'scripts', 'xgs', 'ids-ports.sh'),
                  'if [ "$1" = stop ]; then cat "%s/ids-stop-said"; else cat "%s/ids-said"; fi' % (d, d))
        # the running kernel, as uname -v says it, and /boot/modules with the module and no stamp beside it
        os.makedirs(os.path.join(d, 'modules'))
        self.write(os.path.join('modules', '%s.ko' % drv), 'a module')
        self.script(os.path.join(self.bin, 'uname'), 'echo "%s"' % KERNEL_NOW)
        self.stub(os.path.join('..', 'rc.reload_all'),
                  'cat "%s/reload-said"\nexit $(cat "%s/reload-exit")' % (d, d))
        self.reload_seconds, self.look_seconds = 300, 30
        self.late = '120 $((RELOAD_SECONDS - 20))'
        self.lacked = os.path.join(d, 'recover.lacked')
        self.env = dict(os.environ, PATH=self.bin + os.pathsep + '/usr/bin:/bin', XGS_RECOVER_LOCKED='1',
                        TMPDIR=os.path.join(d, 'tmp'))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.dir, name), 'w', encoding='utf-8', newline='\n') as f:
            if text is not None:
                f.write(text + '\n')

    def node(self, name, value):
        self.write(os.path.join('sysctl', name), value)

    def script(self, path, body):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n%s\n' % body)
        os.chmod(path, 0o755)
        return path

    def stub(self, name, body='exit 0'):
        """A command in bin/ - or beside it, named from there - that writes down each call."""
        return self.script(os.path.normpath(os.path.join(self.bin, name)),
                           'echo "%s $*" >> "%s/calls"\n%s' % (os.path.basename(name), self.dir, body))

    def calls(self, name):
        with open(os.path.join(self.dir, 'calls'), encoding='utf-8') as f:
            return [line.rstrip('\n') for line in f if line.split(' ', 1)[0] == name]

    def said(self):
        """Everything in calls, in its order."""
        with open(os.path.join(self.dir, 'calls'), encoding='utf-8') as f:
            return [line.rstrip('\n') for line in f]

    def whole(self, code, *lines):
        """What whole.py finds: its exit, and its lines."""
        self.write(os.path.join('scripts', 'xgs', 'whole.py'), 'import sys\nprint("\\n".join(%r))\nsys.exit(%d)'
                   % (list(lines), code))
        if self.FAMILY == 'armada':		# where python3 is the reset bridge's stand-in
            self.stub('python3', 'case $1 in */whole.py) exec "%s" "$@" ;; esac' % sys.executable)

    def recover(self, *words):
        """A copy of recover.sh, its paths pointing at the stand-ins, run to its end."""
        d = self.dir
        with open(RECOVER, encoding='utf-8') as f:
            text = f.read()
        for real, fake in (
                ('PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin',
                 'PATH=%s:/usr/bin:/bin' % self.bin),
                ('LIB=/usr/local/opnsense/scripts', 'LIB=%s' % os.path.join(d, 'scripts')),
                ('CON=/var/log/xgs/npu-console.log', 'CON=%s' % os.path.join(d, 'npu-console.log')),
                ('LOCK=/var/run/xgs-recover.lock', 'LOCK=%s' % os.path.join(d, 'recover.lock')),
                ('STEP=/var/run/xgs-recover.step', 'STEP=%s' % os.path.join(d, 'recover.step')),
                ('step 120 $((RELOAD_SECONDS - 20)) ', 'step %s ' % self.late),
                ('LACKED=/var/run/xgs-recover.lacked', 'LACKED=%s' % self.lacked),
                ('timeout -k 5 30 python3 ', 'timeout -k 1 %d python3 ' % self.look_seconds),
                ('POE=/usr/local/etc/rc.syshook.d/start/66-xgs-poe', 'POE=%s' % os.path.join(d, '66-xgs-poe')),
                ('/var/db/os-xgs-npu/switch-jumbo.state', os.path.join(d, 'switch-jumbo.state')),
                ('/var/db/os-xgs-npu/switch-qos.json', os.path.join(d, 'switch-qos.json')),
                ('/var/db/os-xgs-npu/switch-qos.state', os.path.join(d, 'switch-qos.state')),
                ('/var/run/xgs-npuep-boot', os.path.join(d, 'xgs-npuep-boot')),
                ('/usr/local/etc/rc.syshook.d/early/07-npuep', os.path.join(d, '07-npuep')),
                ('/usr/local/etc/rc.reload_all', os.path.join(d, 'rc.reload_all')),
                ('/var/log/system/latest.log', os.path.join(d, 'latest.log')),
                ('RELOAD_SECONDS=300', 'RELOAD_SECONDS=%d' % self.reload_seconds),
                ('/usr/bin/uname', os.path.join(self.bin, 'uname')),
                ('/boot/modules/', os.path.join(d, 'modules') + '/')):
            self.assertIn(real, text, 'nothing in recover.sh to stand in for: %s' % real)
            text = text.replace(real, fake)
        path = self.script(os.path.join(d, 'recover.sh'), text.split('\n', 1)[1])
        return subprocess.run(['/bin/sh', path, *words], capture_output=True, text=True, errors='replace',
                              timeout=120, env=self.env)

    def keeps(self, code, said='', stays=''):
        """driver-kept.sh: another driver put in the module's place (0) or nothing to (1), and what it says of it;
        and a driver that is out of the kernel once it was unloaded, unless it stays."""
        self.stub(os.path.join('..', 'scripts', 'octep', 'driver-kept.sh'), 'echo "%s"\nexit %d' % (said, code))
        if self.FAMILY == 'octeontx':
            self.write('loaded', 'octep.ko')
            self.stub('kldunload', 'exit 1' if stays else 'rm -f "%s/loaded"' % self.dir)
            self.stub('kldstat', 'case "$*" in *octep.ko.prev*) exit 1 ;; esac\n[ -f "%s/loaded" ]' % self.dir)

    def order(self, *names):
        """The calls of these commands, in the order they came, by name."""
        with open(os.path.join(self.dir, 'calls'), encoding='utf-8') as f:
            return [name for name in (line.split(' ', 1)[0] for line in f) if name in names]

    def ids(self):
        """What was asked of the Intrusion Detection: here, and in the background as the recovery left."""
        return ([c.strip() for c in self.calls('ids-ports.sh')],
                len([c for c in self.calls('daemon') if c.endswith('/xgs/ids-ports.sh')]))


class Reload(object):
    """OPNsense's reload, counted on both families (O8)."""

    def test_a_reload_that_does_not_finish_is_a_recovery_not_done(self):
        self.write('reload-said', 'Configuring interfaces...\n' + FATAL)
        self.write('reload-exit', '255')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("OPNsense's reload of its interfaces did not finish (rc.reload_all exited 255); "
                      "not taken up in place", done.stdout)
        self.assertIn('rc.reload_all: ' + FATAL, done.stdout)
        self.assertNotIn('taken up in place in', done.stdout)
        # nothing begun behind a recovery that was not done: the management link, the switch's ports
        self.assertEqual((self.ids(), len(self.calls('daemon'))), ((['ids-ports.sh stop'], 1), 1))

    # #1502: one that stopped by itself is asked once more, and what is there decides where neither went through
    def reloads(self, *codes):
        """rc.reload_all's stand-in: its exits, one after the other."""
        self.write('reload-codes', '\n'.join(str(c) for c in codes))
        self.stub(os.path.join('..', 'rc.reload_all'),
                  'cat "%(d)s/recover.step" >> "%(d)s/steps"\nn=$(grep -c "^rc.reload_all" "%(d)s/calls")\n'
                  'exit $(sed -n "${n}p" "%(d)s/reload-codes")' % {'d': self.dir})

    def test_a_reload_that_stopped_is_asked_once_more(self):
        self.whole(3, 'made up: not asked')
        self.reloads(255, 0)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(len(self.calls('rc.reload_all')), 2)
        self.assertIn("OPNsense's reload of its interfaces did not finish (rc.reload_all exited 255)", done.stdout)
        self.assertIn('it is asked once more, for 300 s at most', done.stdout)
        self.assertIn('it went through the second time', done.stdout)
        self.assertRegex(done.stdout, r'taken up in place in \d+ s \(its reload of the interfaces went through the second time\)')
        self.assertNotIn('made up', done.stdout)
        with open(os.path.join(self.dir, 'steps'), encoding='utf-8') as f:
            self.assertEqual(f.read().splitlines(), [
                "120 280 OPNsense's reload of its interfaces (rc.reload_all)",
                "120 280 OPNsense's reload of its interfaces, the second time (rc.reload_all)"])

    def test_two_that_stopped_and_nothing_missing_is_a_recovery_done(self):
        self.whole(0, "the front ports' interfaces have all that the configuration gives them")
        self.reloads(255, 1, 0)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(len(self.calls('rc.reload_all')), 2)
        for line in ('did not finish (rc.reload_all exited 255)', 'nor did it the second time (rc.reload_all exited 1)',
                     "the front ports' interfaces have all that the configuration gives them: the recovery goes on",
                     '(its reload of the interfaces did not finish; see above)'):
            self.assertIn(line, done.stdout)
        # and what follows a recovery is begun
        self.assertEqual(self.ids(), (['ids-ports.sh stop', 'ids-ports.sh'], 0))

    def test_a_part_missing_is_a_recovery_not_done_however_the_reload_ended(self):
        self.whole(3, 'LAN (bridge0): without its address 192.0.2.1', 'pf has no rules')
        for how in ('stopped', 'ended'):
            with self.subTest(how=how):
                open(os.path.join(self.dir, 'calls'), 'w').close()
                if how == 'stopped':
                    self.reloads(255, 255)
                else:
                    self.reload_seconds = 2
                    self.stub(os.path.join('..', 'rc.reload_all'), 'exec /bin/sleep 60')
                done = self.recover()
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertEqual(len(self.calls('rc.reload_all')), 2 if how == 'stopped' else 1)
                said = [line.split(' ', 1)[1] for line in done.stdout.splitlines()]
                self.assertEqual(said[-3:], ['  missing: LAN (bridge0): without its address 192.0.2.1',
                                             '  missing: pf has no rules',
                                             "OPNsense's reload of its interfaces did not finish, and the front ports "
                                             'are not whole'])
                self.assertNotIn('taken up in place in', done.stdout)
                self.assertEqual((self.ids(), len(self.calls('daemon'))), ((['ids-ports.sh stop'], 1), 1))

    # what was missing before anything was taken away is none of the recovery's doing, and no reason for a restart,
    # which would not bring it either (2026-12-30)
    def lacks(self, before, after, there=None):
        """whole.py's stand-in: what is missing before the interfaces are reloaded and what afterwards, a line for
        each; the lines of the file it is given are left out, as the real one leaves them. there is ifconfig -l."""
        there = there or 'lo0 igb0 ' + ('mvmgmt0 npup1 npup2' if self.FAMILY == 'armada' else 'oxmgmt0 oxp0 oxp1')
        for name, lines in (('lacks-before', before), ('lacks-after', after)):
            self.write(name, '\n'.join(lines) or None)
        self.write(os.path.join('scripts', 'xgs', 'whole.py'), 'import os, sys, time\nd = %r\n'
                   'have = lambda p: [line for line in open(p).read().splitlines() if line] if os.path.exists(p) else []\n'
                   'open(os.path.join(d, "calls"), "a").write("whole.py %%s\\n" %% " ".join('
                   'os.path.basename(a) for a in sys.argv[1:]))\n'
                   'after = os.path.exists(os.path.join(d, "reloaded"))\n'
                   'time.sleep(60 if "never" in have(os.path.join(d, "lacks-before")) and not after else 0)\n'
                   'known = have(sys.argv[1]) if len(sys.argv) > 1 else []\n'
                   'new = [n for n in have(os.path.join(d, "lacks-after" if after else "lacks-before")) if n not in known]\n'
                   'print("\\n".join(new) or "they have all")\nsys.exit(3 if new else 0)' % self.dir)
        if self.FAMILY == 'armada':
            self.stub('python3', 'case $1 in */whole.py) exec "%s" "$@" ;; esac' % sys.executable)
        self.script(os.path.join(self.bin, 'ifconfig'),
                    'if [ "$1" = -l ]; then echo "%s"; else [ "$1" = npup1 ]; fi' % there)
        self.stub(os.path.join('..', 'rc.reload_all'), ': > "%s/reloaded"\nexit 255' % self.dir)

    AWAY = 'opt9 (oxp15): no such interface'

    def test_what_was_missing_before_it_is_no_reason_for_a_restart(self):
        self.lacks([self.AWAY], [self.AWAY])
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual([c.strip() for c in self.calls('whole.py')], ['whole.py', 'whole.py recover.lacked'])
        self.assertIn('they have all: the recovery goes on', done.stdout)
        self.assertIn('taken up in place in', done.stdout)
        self.assertNotIn(self.AWAY, done.stdout)
        # asked before the driver goes
        self.assertEqual(self.order('whole.py', 'ids-ports.sh', 'kldunload', 'rc.reload_all')[:3],
                         ['whole.py', 'ids-ports.sh', 'kldunload'])

    def test_what_is_missing_since_is_said_alone(self):
        self.lacks([self.AWAY], [self.AWAY, 'lan (bridge0): without its address 192.0.2.1'])
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual([line.split(' ', 1)[1] for line in done.stdout.splitlines() if 'missing: ' in line],
                         ['  missing: lan (bridge0): without its address 192.0.2.1'])
        self.assertIn('the front ports are not whole', done.stdout.splitlines()[-1])

    def test_without_a_front_port_nothing_is_asked_before(self):
        """All that is configured on them is missing then. And an earlier recovery's answer is none for this one."""
        self.lacks([self.AWAY], [self.AWAY], there='lo0 igb0 oxmgmt0 xoxp1 bridge0')
        self.write('recover.lacked', self.AWAY)
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual([c.strip() for c in self.calls('whole.py')], ['whole.py recover.lacked'])
        self.assertIn('  missing: ' + self.AWAY, done.stdout)

    def test_a_look_before_that_cannot_be_kept_does_not_end_the_recovery(self):
        """A /var that takes no file: all that is missing afterwards is said to be."""
        self.lacked = os.path.join(self.dir, 'full', 'recover.lacked')
        self.lacks([self.AWAY], [self.AWAY])
        done = self.recover()
        self.assertEqual((done.returncode, len(self.calls('rc.reload_all'))), (1, 2), done.stdout + done.stderr)
        self.assertIn('  missing: ' + self.AWAY, done.stdout)
        self.assertNotIn('recover.lacked', done.stderr)

    def test_a_look_before_that_does_not_end_holds_nothing_up(self):
        self.look_seconds = 1
        self.lacks(['never'], [self.AWAY])
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.calls('whole.py')), 2)
        self.assertIn('  missing: ' + self.AWAY, done.stdout)

    # the coprocessor's reset puts every PoE port back on (2026-12-30): the start hook that switches off again
    # what the owner switched off is run behind a recovery, as at boot
    def test_the_poe_ports_are_set_again_behind_a_recovery_that_was_done(self):
        hook = os.path.join('..', '66-xgs-poe')
        self.stub(hook, 'exit 1')		# whatever it ends with
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual([c.strip() for c in self.calls('66-xgs-poe')], ['66-xgs-poe'])
        self.assertEqual(self.order('rc.reload_all', '66-xgs-poe', 'daemon')[-1], '66-xgs-poe')
        for how in ('not done', 'not there'):
            with self.subTest(how=how):
                open(os.path.join(self.dir, 'calls'), 'w').close()
                if how == 'not done':
                    self.write('reload-exit', '255')
                else:
                    self.write('reload-exit', '0')
                    os.unlink(os.path.normpath(os.path.join(self.bin, hook)))
                self.assertEqual(self.recover().returncode, 1 if how == 'not done' else 0)
                self.assertEqual(self.calls('66-xgs-poe'), [])

    def test_what_cannot_be_told_is_taken_as_before(self):
        """whole.py's own 2, Python's 1 for a script that broke, and one that said nothing: a reload that stopped
        is a recovery not done, one that was ended at its limit a recovery with a warning."""
        for code, lines in ((2, ['cannot be told: the interfaces not read']), (1, []), (0, []), (3, [])):
            with self.subTest(code=code, lines=lines):
                self.whole(code, *lines)
                self.reload_seconds = 300
                self.reloads(255, 255)
                done = self.recover()
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertTrue(done.stdout.splitlines()[-1].endswith(
                    " OPNsense's reload of its interfaces did not finish (rc.reload_all exited 255); not taken up in "
                    'place'), done.stdout)
                self.reload_seconds = 2
                self.stub(os.path.join('..', 'rc.reload_all'), 'exec /bin/sleep 60')
                done = self.recover()
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn('(its reload of the interfaces ended at 2 s; see the warning above)', done.stdout)
                open(os.path.join(self.dir, 'calls'), 'w').close()

    def test_a_full_disk_takes_nothing_away(self):
        """OPNsense's reload makes a temporary file in its first step and ends there where it cannot: the front
        ports would come back without an address."""
        none = os.path.join(self.dir, 'full')           # no file can be made in it
        self.env['TMPDIR'] = none
        done = self.recover()
        words = 'the disk is full, and OPNsense would give the front ports no address; nothing done'
        self.assertEqual((done.returncode, self.said()), (1, []), done.stdout + done.stderr)
        self.assertRegex(done.stdout, r'^[0-9:]{8} %s\n$' % words)
        # and one on which a file can be made, and nothing written into it
        os.symlink('/dev/full', none)
        self.stub('mktemp', 'echo "%s"' % none)
        done = self.recover()
        self.assertEqual((done.returncode, self.calls('mktemp') == self.said()), (1, True), done.stdout + done.stderr)
        self.assertRegex(done.stdout, r'^[0-9:]{8} %s\n$' % words)
        self.assertFalse(os.path.lexists(none))

    def test_the_look_at_the_disk_leaves_no_file(self):
        self.assertEqual(self.recover().returncode, 0)
        left = []
        for name in os.listdir(self.env['TMPDIR']):
            with open(os.path.join(self.env['TMPDIR'], name), encoding='utf-8') as f:
                left.append(f.read())
        self.assertNotIn('room\n', left)

    def test_a_word_it_does_not_know_does_nothing(self):
        done = self.recover('port')
        self.assertEqual(done.returncode, 64, done.stdout + done.stderr)
        self.assertIn('no such word: port; nothing done', done.stdout)
        self.assertEqual(self.said(), [])

    # #984: a reload that waits without end (Unbound's reconfiguration on 2026-11-02) is ended at
    # RELOAD_SECONDS and the recovery goes on with a warning (decision row 7: exit 0 and a warning) - where
    # until then only fastpath.py's 900 s ended it, and the appliance was restarted. The stand-in writes
    # its steps to the system log as OPNsense does when it begins each, prints the ones it finished, and
    # waits in the real sleep, which the TERM ends.
    def syslog_line(self, pid, text):
        return ('<13>1 2026-11-29T22:04:07+00:00 OPNsense.internal opnsense %s - [meta sequenceId="7"] %s'
                % (pid, text))

    def reload_that_waits(self, steps, then=''):
        """rc.reload_all's stand-in: each of steps written to the day's system log with its process id,
        then then (shell), what it finished printed, and a wait that does not end."""
        day = os.path.join(self.dir, 'system_20261129.log')
        body = ''.join('printf "%%s\\n" "%s" >> "%s"\n' % (self.syslog_line('$$', s).replace('"', '\\"'), day)
                       for s in steps)
        self.stub(os.path.join('..', 'rc.reload_all'),
                  body + then + '\ncat "%s/reload-said"\nexec /bin/sleep 60' % self.dir)

    def day_log(self, name, lines):
        """The day's system log, and latest.log pointing to it as OPNsense's does."""
        self.write(name, '\n'.join(lines) if lines else None)
        os.symlink(name, os.path.join(self.dir, 'latest.log'))

    def test_a_reload_that_does_not_end_is_ended_and_the_recovery_goes_on(self):
        self.reload_seconds = 2
        # the day's log, with an earlier reload's last step in it, which is not this one's
        self.day_log('system_20261129.log', [self.syslog_line(
            111, '/usr/local/etc/rc.reload_all: plugins_configure vpn (execute task : wireguard_configure_do(1))')])
        self.write('reload-said', 'Starting NTP service...done.\nConfiguring OpenSSH...done.')
        self.reload_that_waits([
            '/usr/local/etc/rc.reload_all: plugins_configure local (1)',
            '/usr/local/etc/rc.reload_all: plugins_configure local (execute task : openssh_configure_do(1))',
            '/usr/local/etc/rc.reload_all: plugins_configure local (execute task : unbound_configure_do(1))',
            # another script's step, at the same time: not the reload's
            '/usr/local/etc/rc.linkup: plugins_configure dns (execute task : unbound_configure_do(,opt1))'])
        # Unbound's stop left waiting for Unbound's start lock, which a process of another session holds;
        # the recovery itself, its lockf and ps, which are not what the reload left
        rows = ['    1     0     1 -      /sbin/init',
                '$PPID   500   500 wait   /bin/sh recover.sh',
                '  500   400   500 wait   lockf -k -t 5 /var/run/xgs-recover.lock /bin/sh recover.sh',
                ' 9999 $PPID   500 -      ps -axww -o pid= -o ppid= -o sid= -o wchan= -o command=',
                '70836     1   500 lockf  /usr/local/bin/flock -E 0 -o /tmp/unbound_start.lock true',
                '74803     1   900 wait   /usr/local/bin/flock -o /tmp/unbound_start.lock /bin/sleep 900',
                '12622  9931   900 wait   /usr/local/bin/flock -n -E 0 -o /tmp/filter_update_tables.lock '
                '/usr/local/opnsense/scripts/filter/update_tables.py --quick']
        self.stub('ps', 'printf "%%s\\n" %s' % ' '.join('"%s"' % r for r in rows))
        holders = ['USER     CMD          PID   FD MOUNT      INUM MODE         SZ|DV R/W NAME',
                   'root     flock      74803    3 /tmp        277 -rw-r--r--       0  r  /tmp/unbound_start.lock',
                   'root     flock      70836    5 /tmp        277 -rw-r--r--       0  r  /tmp/unbound_start.lock']
        self.stub('fstat', 'case $1 in */unbound_start.lock) printf "%%s\\n" %s ;; esac'
                  % ' '.join('"%s"' % r for r in holders))
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        out = done.stdout
        warning = ("warning: OPNsense's reload of its interfaces had not ended after 2 s and was ended; "
                   "the recovery goes on without the reload's steps after the one it waited in (#984)")
        step = ('the last step it began, as the system log has it: '
                'plugins_configure local (execute task : unbound_configure_do(1))')
        left = 'left running by it: 70836 (lockf) /usr/local/bin/flock -E 0 -o /tmp/unbound_start.lock true'
        held = ('/tmp/unbound_start.lock is held by 74803 (wait) /usr/local/bin/flock -o /tmp/unbound_start.lock '
                '/bin/sleep 900: what waits for that lock waits until that ends - a restart of Unbound as well '
                '(configctl unbound restart)')
        for line in (warning, step, left, held, 'rc.reload_all: Configuring OpenSSH...done.',
                     'not done after that step: in OPNsense 26.7 the reload ends with its local services',
                     "(rc.freebsd); the console's 'Reload all services' does them",
                     'taken up in place in', '(its reload of the interfaces ended at 2 s; see the warning above)'):
            self.assertIn(line, out)
        at = [out.index(line) for line in (warning, step, left, held, 'taken up in place in')]
        self.assertEqual(at, sorted(at), out)
        # an earlier reload's step, another script's, and processes not the reload's are not said
        for line in ('wireguard', 'opt1', '12622', '9999', 'lockf -k', 'may need a restart by hand',
                     'did not finish'):
            self.assertNotIn(line, out)
        self.assertEqual(out.count('left running by it'), 1, out)
        self.assertEqual(len(self.calls('rc.reload_all')), 1)
        # what follows a recovery done is begun: the management link, the switch's frame limit
        self.assertTrue(self.calls('daemon'))
        self.assertEqual(os.listdir(os.path.join(self.dir, 'tmp')), [], 'what the reload said is left behind')

    # the day's log changed at midnight while the reload waited: its step is read from the new day's too
    def test_a_reload_ended_after_midnight_names_its_step_from_the_new_day(self):
        self.reload_seconds = 2
        self.day_log('system_20261129.log', [])
        late = self.syslog_line(
            '$$', '/usr/local/etc/rc.reload_all: plugins_configure local (execute task : unbound_configure_do(1))')
        self.reload_that_waits(
            ['/usr/local/etc/rc.reload_all: plugins_configure local (1)'],
            'ln -sfn system_20261130.log "%s/latest.log"\nprintf "%%s\\n" "%s" >> "%s/system_20261130.log"'
            % (self.dir, late.replace('"', '\\"'), self.dir))
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('the last step it began, as the system log has it: '
                      'plugins_configure local (execute task : unbound_configure_do(1))', done.stdout)

    # nothing in the system log, and nothing it left: the warning and what is not done, nothing made up
    def test_a_reload_ended_with_nothing_to_name_says_the_warning_alone(self):
        self.reload_seconds = 2
        self.reload_that_waits([])
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('had not ended after 2 s and was ended; the recovery goes on', done.stdout)
        self.assertIn('not done after that step:', done.stdout)
        for line in ('the last step it began', 'left running by it', 'is held by'):
            self.assertNotIn(line, done.stdout)
        self.assertEqual(os.listdir(os.path.join(self.dir, 'tmp')), [], 'what the reload said is left behind')

    # each lock its processes wait for, with what holds it: a lock nothing is seen holding said so, no holder
    # made up; another lock than Unbound's named with its holder, and no word of Unbound's restart
    def test_each_lock_waited_for_is_said_with_its_holder_or_none(self):
        self.reload_seconds = 2
        self.reload_that_waits([])
        self.stub('ps', 'printf "%s\\n" "$PPID   500   500 wait   /bin/sh recover.sh" '
                        '"70836     1   500 lockf  /usr/local/bin/flock -E 0 -o /tmp/unbound_start.lock true" '
                        '"70840     1   500 lockf  lockf -k /var/run/made-up.lock /bin/true" '
                        '"70900     1   900 wait   lockf -k /var/run/made-up.lock /bin/sleep 60"')
        self.stub('fstat', 'echo "USER     CMD          PID   FD MOUNT      INUM MODE         SZ|DV R/W NAME"\n'
                           'case $1 in */made-up.lock) '
                           'echo "root     lockf      70900    3 /var        12 -rw-r--r--       0  r  $1" ;; esac')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('left running by it: 70836 (lockf) /usr/local/bin/flock', done.stdout)
        self.assertIn('/tmp/unbound_start.lock: nothing seen holding it (fstat)', done.stdout)
        self.assertIn('left running by it: 70840 (lockf) lockf -k /var/run/made-up.lock /bin/true', done.stdout)
        self.assertIn('/var/run/made-up.lock is held by 70900 (wait) lockf -k /var/run/made-up.lock /bin/sleep 60: '
                      'what waits for that lock waits until that ends\n', done.stdout)
        self.assertEqual(done.stdout.count('is held by'), 1, done.stdout)
        self.assertNotIn('Unbound', done.stdout)

    # What it waited in, written down while it still waits: twice, the second time shortly before the limit
    # ends it. waits.py is the real one, its ps, procstat, fstat and logger stand-ins; the reload's stand-in
    # says when it is ended. waits.py looks once a second, so what is due at 3 s can be written at 5: ended at
    # 4 s, until 2026-12-29, the second was missing wherever its looks fell late.
    def test_a_late_reload_is_written_down_before_it_is_ended(self):
        self.reload_seconds, self.late = 8, '1 $((RELOAD_SECONDS - 5))'
        with open(WAITS, encoding='utf-8') as f:
            text = f.read()
        for real in ('/bin/ps', '/usr/bin/procstat', '/usr/bin/fstat', '/usr/bin/logger'):
            self.assertIn("'%s'" % real, text)
            text = text.replace("'%s'" % real, repr(os.path.join(self.bin, 'waits-' + os.path.basename(real))))
        self.write(os.path.join('scripts', 'xgs', 'waits.py'), text)
        self.script(os.path.join(self.bin, 'waits-ps'),
                    'echo "  700     1   690 S 119 wait /usr/local/bin/flock -n -o /tmp/unbound_start.lock '
                    '/usr/local/opnsense/scripts/unbound/start.sh"')
        self.script(os.path.join(self.bin, 'waits-procstat'),
                    'echo "  700 100700 flock               -                   mi_switch+0xc2 sys_wait4+0x7d"')
        self.script(os.path.join(self.bin, 'waits-fstat'), 'exit 0')
        self.script(os.path.join(self.bin, 'waits-logger'),
                    'while IFS= read -r l; do echo "logged $2 $l"; done >> "%s/calls"' % self.dir)
        if self.FAMILY == 'armada':		# where python3 is the reset bridge's stand-in
            self.stub('python3', 'case $1 in */waits.py) exec "%s" "$@" ;; esac' % sys.executable)
        self.stub(os.path.join('..', 'rc.reload_all'),
                  "trap 'echo ended >> \"%s/calls\"; kill $!; exit 143' TERM\n/bin/sleep 60 &\nwait" % self.dir)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('had not ended after 8 s and was ended', done.stdout)
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        said = [line for line in self.said() if line.startswith('logged ') or line == 'ended']
        reload_is = 'waits: OPNsense\'s reload of its interfaces (rc.reload_all) has run for %d s; what '
        self.assertEqual([line.split('; what ')[0] + '; what ' for line in said if 'has run' in line],
                         ['logged %s ' % drv + reload_is % 1, 'logged %s ' % drv + reload_is % 3], said)
        stack = ('logged %s waits: 700 (under 1, for 119 s) flock /tmp/unbound_start.lock '
                 '/usr/local/opnsense/scripts/unbound/start.sh [S wait] mi_switch+0xc2 sys_wait4+0x7d' % drv)
        self.assertEqual(said.count(stack), 2, said)
        self.assertEqual(said[-1], 'ended', said)
        # and nothing of it in the recovery's own lines
        self.assertNotIn('waits:', done.stdout)

    # what waits.py asks while it writes is no process the reload left
    def test_what_waits_py_runs_is_not_left_by_the_reload(self):
        self.reload_seconds = 2
        self.write(os.path.join('scripts', 'xgs', 'waits.py'),
                   'import os, sys, time\nopen("%s/watch.pid", "w").write(str(os.getpid()))\n'
                   'while os.getppid() == int(sys.argv[3]):\n    time.sleep(0.1)' % self.dir)
        if self.FAMILY == 'armada':
            self.stub('python3', 'case $1 in */waits.py) exec "%s" "$@" ;; esac' % sys.executable)
        self.reload_that_waits([])
        self.stub('ps', 'printf "%%s\\n" "$PPID   500   500 wait   /bin/sh recover.sh" '
                        '"77777 $(cat "%s/watch.pid")   500 -      /usr/bin/fstat /tmp/made-up.lock" '
                        '"70836     1   500 nanslp /bin/sleep 60"' % self.dir)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('left running by it: 70836 (nanslp) /bin/sleep 60', done.stdout)
        self.assertNotIn('77777', done.stdout)

    # Each step that waits on the kernel, on configd or on OPNsense's scripts is named while it runs, with
    # the seconds after which it is late - and with none of them running, nothing is.
    def test_each_step_that_can_wait_is_named_while_it_runs(self):
        note = 'echo "%%s: $(cat "%s/recover.step")" >> "%s/steps"' % (self.dir, self.dir)
        for name in self.CAN_WAIT:
            path = os.path.normpath(os.path.join(self.bin, name))
            with open(path, encoding='utf-8') as f:
                was = f.read().split('\n', 1)[1]
            self.script(path, note % os.path.basename(name) + '\n' + was)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(os.path.join(self.dir, 'steps'), encoding='utf-8') as f:
            steps = [line.strip().split(': ', 1) for line in f]
        for name, late in self.CAN_WAIT.items():
            seen = {step for called, step in steps if called == os.path.basename(name)}
            self.assertEqual(seen, {late} if isinstance(late, str) else set(late), name)
        with open(os.path.join(self.dir, 'recover.step'), encoding='utf-8') as f:
            self.assertEqual(f.read().strip(), '', 'a step named after the last one has ended')

    # the wait for the fast path's answer counts its own time, and the reload before it is late no more
    def test_a_step_that_has_ended_is_named_no_more(self):
        beat = os.path.join(self.dir, 'sysctl', 'dev.%s.0.heartbeat.state' % (
            'octep' if self.FAMILY == 'octeontx' else 'npuep'))
        self.stub(os.path.join('..', 'rc.reload_all'), 'echo dead > "%s"' % beat)
        with open(os.path.join(self.bin, 'sleep'), encoding='utf-8') as f:
            was = f.read().split('\n', 1)[1]
        self.script(os.path.join(self.bin, 'sleep'),
                    was + '[ "$(cat "%s")" = dead ] || exit 0\ncat "%s/recover.step" >> "%s/steps"\necho alive > "%s"'
                    % (beat, self.dir, self.dir, beat))
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        with open(os.path.join(self.dir, 'steps'), encoding='utf-8') as f:
            self.assertEqual(f.read(), '\n')

    def test_a_reload_that_finishes_in_time_says_no_warning(self):
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn('warning', done.stdout)
        self.assertNotIn('see the warning above', done.stdout)

    # decision row 9 (2026-11-13): the fast path back by itself before the driver took the coprocessor as
    # gone (heartbeat.gone_ms past dead_ms) - nothing restarted, and a success
    def test_a_fast_path_back_before_gone_restarts_nothing(self):
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        self.node('dev.%s.0.gone' % drv, '0')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout, r'the fast path answered again after \d+ s; nothing restarted')
        for name in ('python3', 'kldunload', 'kldload', 'devctl', 'rc.reload_all', 'daemon'):
            self.assertEqual(self.calls(name), [], name)

    def test_a_fast_path_back_after_gone_is_said_and_recovered_for(self):
        """gone set: the driver sends it nothing until it is brought up again, so the recovery goes on"""
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count('had already taken the coprocessor as gone'), 1)
        self.assertNotIn('nothing restarted', done.stdout)
        self.assertEqual(len(self.calls('rc.reload_all')), 1)

    def test_a_dead_fast_path_waits_for_gone_and_is_refused_without_it(self):
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        self.node('dev.%s.0.gone' % drv, '0')
        self.node('dev.%s.0.heartbeat.state' % drv, 'dead')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('is not 1), and a reset now could stop the host', done.stdout)
        self.assertEqual(self.calls('rc.reload_all'), [])

    def test_a_reload_that_finishes_is_taken_up_in_place(self):
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('the fast path answers again: taken up in place in', done.stdout)
        self.assertEqual(len(self.calls('rc.reload_all')), 1)
        self.assertEqual(os.listdir(os.path.join(self.dir, 'tmp')), [], 'what the reload said is left behind')

    # #1153 (item M1, 2026-11-11): the Intrusion Detection in Netmap mode stayed on the rings of the ports
    # a reload destroyed. ids-ports.sh is asked for its restart once, after the interfaces are reloaded and
    # the fast path answers, and what it says is a line of the recovery's. And since #1512 it is asked to end
    # it, right before the driver goes: in the 108 seconds between, it had written 2,226,795 lines.
    def test_the_intrusion_detection_is_ended_before_and_restarted_at_the_end(self):
        self.write('ids-stop-said', 'the Intrusion Detection stopped while the front ports are away: in Netmap '
                                    'mode on npup8')
        self.write('ids-said', 'the Intrusion Detection started again: in Netmap mode on npup8, whose interfaces '
                               'were made again')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.ids(), (['ids-ports.sh stop', 'ids-ports.sh'], 0))
        lines = done.stdout.splitlines()
        at = [[i for i, line in enumerate(lines) if what in line] for what in (
            'the Intrusion Detection stopped', 'driver up (', 'taken up in place in',
            'the Intrusion Detection started again')]
        self.assertEqual([len(found) for found in at], [1] * 4, done.stdout)
        self.assertEqual(sorted(at), at, done.stdout)
        order = self.order('python3', 'ids-ports.sh', 'kldunload', 'devctl', 'rc.reload_all')
        self.assertEqual(order, (['ids-ports.sh', 'kldunload', 'devctl', 'devctl', 'rc.reload_all', 'ids-ports.sh']
                                 if self.FAMILY == 'octeontx' else
                                 ['python3', 'ids-ports.sh', 'kldunload', 'rc.reload_all', 'ids-ports.sh']))

    # The switch's queues a plugin asked for (switch_qos.py): the coprocessor's boot erased them with the
    # rest of the switch's registers, so they are set again in the background after the frame limit, and
    # only when a plugin left its settings file.
    def test_the_switch_queues_set_again_after_the_frame_limit(self):
        self.script(os.path.join(self.dir, 'scripts', 'xgs', 'switch_qos.py'), 'exit 0')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse([c for c in self.calls('daemon') if 'switch_qos.py' in c], 'set again with no settings file')
        self.write('switch-qos.json', '{"classes": []}')
        os.remove(os.path.join(self.dir, 'calls'))
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        daemons = self.calls('daemon')
        self.assertIn('switch-jumbo.sh', daemons[-2])
        self.assertTrue(daemons[-1].endswith('switch_qos.py reapply --boot'), daemons)
        self.assertIn("the switch's queues are set again in the background", done.stdout)
        # no settings file, a state left by a put-back that did not finish: begun too, to put it back
        os.remove(os.path.join(self.dir, 'switch-qos.json'))
        self.write('switch-qos.state', '{"items": {}}')
        os.remove(os.path.join(self.dir, 'calls'))
        done = self.recover()
        self.assertTrue(self.calls('daemon')[-1].endswith('switch_qos.py reapply --boot'), self.calls('daemon'))

    def test_nothing_from_the_intrusion_detection_says_nothing(self):
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.ids(), (['ids-ports.sh stop', 'ids-ports.sh'], 0))
        self.assertNotIn('Intrusion Detection', done.stdout)

    def test_a_recovery_not_done_starts_the_intrusion_detection_again_as_it_leaves(self):
        self.write('reload-exit', '255')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.ids(), (['ids-ports.sh stop'], 1))

    def test_a_fast_path_back_by_itself_leaves_the_intrusion_detection_alone(self):
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        self.node('dev.%s.0.gone' % drv, '0')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.ids(), ([], 0))

    # #1502: a fast path that is asked no heartbeat - vendor version 21's on the XGS 2100 to 3300, or with
    # heartbeat.on at 0 - never says "alive". The recovery goes by the driver's bring-up, and does the rest.
    def test_a_fast_path_that_is_asked_no_heartbeat_is_taken_up(self):
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        self.node('dev.%s.0.heartbeat.state' % drv, 'off')
        if drv == 'octep':
            self.node('dev.octep.0.heartbeat.on', '1')
            self.node('dev.octep.0.rpc.sfos', '21')
        else:
            self.node('dev.npuep.0.heartbeat.on', '0')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout, "this fast path is asked no heartbeat, and the driver's bring-up finished: "
                                      "taken up in place in [0-9]+ s\n")
        self.assertNotIn('the fast path answers again', done.stdout)
        self.assertEqual(self.ids(), (['ids-ports.sh stop', 'ids-ports.sh'], 0))
        self.assertEqual([os.path.basename(c.split()[-1]) for c in self.calls('daemon')],
                         ['coprocessor', 'switch-jumbo.sh'])
        self.assertEqual(self.waited(), 0)

    def waited(self):
        """How many of the five-second looks at the heartbeat came after OPNsense's reload."""
        with open(os.path.join(self.dir, 'calls'), encoding='utf-8') as f:
            calls = f.read().splitlines()
        return calls[calls.index('rc.reload_all '):].count('sleep 5')

    # An XGS 3300 on 2026-12-28, vendor version 22: the driver did not have its command channel, so no beat was
    # ever sent and the state stayed "off". The ports passed nothing.
    def test_a_heartbeat_that_is_asked_and_never_begins_is_no_recovery(self):
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        self.node('dev.%s.0.heartbeat.state' % drv, 'off')
        self.node('dev.%s.0.heartbeat.on' % drv, '1')
        for sfos in ('22', '0', None) if drv == 'octep' else (None,):		# npuep has no such number
            with self.subTest(sfos=sfos):
                if sfos is not None:
                    self.node('dev.octep.0.rpc.sfos', sfos)
                elif os.path.exists(os.path.join(self.dir, 'sysctl', 'dev.octep.0.rpc.sfos')):
                    os.remove(os.path.join(self.dir, 'sysctl', 'dev.octep.0.rpc.sfos'))
                open(os.path.join(self.dir, 'calls'), 'w').close()
                done = self.recover()
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn('the fast path did not answer within 120 s of the driver coming up', done.stdout)
                self.assertNotIn('taken up in place in', done.stdout)
                self.assertEqual(self.waited(), 24)
                self.assertEqual(self.ids(), (['ids-ports.sh stop'], 1))

    def test_a_heartbeat_that_begins_late_is_waited_for(self):
        """off, for as long as no port is bound; then asked, and answered"""
        drv = 'octep' if self.FAMILY == 'octeontx' else 'npuep'
        node = os.path.join(self.dir, 'sysctl', 'dev.%s.0.heartbeat.state' % drv)
        self.node('dev.%s.0.heartbeat.state' % drv, 'dead')
        self.stub(os.path.join('..', 'rc.reload_all'), 'echo off > "%s"\nexit 0' % node)
        with open(os.path.join(self.bin, 'sleep'), encoding='utf-8') as f:
            sleep = f.read().split('\n', 1)[1]
        self.script(os.path.join(self.bin, 'sleep'), sleep +
                    'n=$(sed "1,/^rc.reload_all/d" "%s/calls" | grep -c "^sleep 5")\n'
                    'case $n in 5) echo waiting > "%s" ;; 7) echo alive > "%s" ;; esac' % (self.dir, node, node))
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('the fast path answers again: taken up in place in', done.stdout)


class Octeon(Reload, Appliance):
    """The XGS 3300's recovery: the driver's module stays loaded - IPsec associations point into it - so
    its device is detached and attached again."""

    FAMILY = 'octeontx'
    CAN_WAIT = {
        'kldunload': "60 the driver's unload, or its device's detach and attach",
        'devctl': "60 the driver's unload, or its device's detach and attach",
        '../scripts/octep/bringup.sh': "300 the driver's bring-up (bringup.sh)",
        '../rc.reload_all': "120 280 OPNsense's reload of its interfaces (rc.reload_all)",
        '../scripts/xgs/ids-ports.sh': ("90 the Intrusion Detection's stop (ids-ports.sh stop)",
                                        "90 the Intrusion Detection's restart (ids-ports.sh)"),
    }

    def detached(self):
        return [c for c in self.calls('devctl') if c.startswith('devctl detach')]

    def test_a_detach_refused_for_a_moment_is_asked_again(self):
        self.write('detach-refusals', '2')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.detached(), ['devctl detach octep0'] * 3)
        self.assertEqual(self.calls('devctl')[-1], 'devctl attach pci0:1:0:0')
        self.assertIn('its device detached, asked 3 time(s), and attached again', done.stdout)
        self.assertIn('taken up in place in', done.stdout)

    def test_a_detach_that_stays_refused_is_given_up_after_six_asks(self):
        self.write('detach-refusals', '100')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.detached()), 6)
        self.assertNotIn('devctl attach pci0:1:0:0', self.calls('devctl'))
        self.assertIn('the driver did not unload, nor its device detach, asked 6 times; not taken up '
                      'in place', done.stdout)
        self.assertEqual(self.calls('rc.reload_all'), [])
        self.assertEqual(self.ids(), (['ids-ports.sh stop'], 1))  # its ports are still there

    # #1297: bringup.sh waits for this family's network agent itself and binds the front ports after it. One
    # that does not finish leaves none of them, and the line says so in the words fastpath.py looks for.
    def test_a_bring_up_that_does_not_finish_says_no_front_port_works(self):
        self.stub(os.path.join('..', 'scripts', 'octep', 'bringup.sh'), 'exit 1')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            " the driver's bring-up did not finish; no front port works"), done.stdout)
        self.assertEqual(self.calls('rc.reload_all'), [])
        self.assertEqual((self.ids(), len(self.calls('daemon'))), ((['ids-ports.sh stop'], 1), 1))

    def test_a_module_that_unloads_needs_no_detach(self):
        self.stub('kldunload')
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('devctl'), [])
        self.assertEqual(self.calls('kldunload'), ['kldunload octep.ko'])

    def console_prints(self, *lines):
        """Each sleep a moment in which the coprocessor's console prints lines, in place of WAITING."""
        self.write('boot-lines', '\n'.join(lines))
        self.script(os.path.join(self.bin, 'sleep'), 'echo "sleep $*" >> "%s/calls"\n'
                    'cat "%s/boot-lines" >> "%s/npu-console.log"' % (self.dir, self.dir, self.dir))

    # one that has not restarted by itself is asked to by its console, a step that can wait as well
    def test_a_coprocessor_that_has_not_restarted_is_asked_to(self):
        self.console_prints('nothing of a boot')
        self.stub(os.path.join('..', 'scripts', 'xgs', 'npu-run.sh'),
                  'cat "%s/recover.step" >> "%s/steps"\necho "%s" >> "%s/npu-console.log"\n'
                  'echo "npu-run: did not answer" >&2\nexit 1' % (self.dir, self.dir, WAITING, self.dir))
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('its console, asked 1 time(s): npu-run: did not answer', done.stdout)
        with open(os.path.join(self.dir, 'steps'), encoding='utf-8') as f:
            self.assertEqual(f.read(), "120 the coprocessor's console asked to restart it (npu-run.sh)\n")

    def test_a_vendor_21_boot_waits_with_its_build_and_its_handler_up(self):
        self.console_prints(*V21)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('the coprocessor has booted again and waits for the host', done.stdout)
        self.assertNotIn('asking its console to', done.stdout)
        self.assertIn('taken up in place in', done.stdout)

    def test_its_handler_up_without_its_build_is_not_a_boot_waiting(self):
        """Vendor versions 22 and 23 print it once their own fast path has connected; a platform line
        that names no build is not vendor version 21's, nor is the kernel's own "initialized
        successfully"."""
        self.console_prints('[    2.950871] kvm [1]: VHE mode initialized successfully',
                            '[   29.250114] Detected platform XGS_1US, Assembly A-0000-0000, version UNKNOWN_VERSION',
                            '[   93.380371] USFP Request handler initialized successfully.')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('asking its console to', done.stdout)
        self.assertIn("the coprocessor's new boot was not seen waiting for the host; not taken up in place",
                      done.stdout)

    def test_a_vendor_21_boot_before_the_recovery_began_is_not_its_new_one(self):
        self.write('npu-console.log', '\n'.join(V21))
        self.console_prints('[  301.250114] nothing of a boot')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("the coprocessor's new boot was not seen waiting for the host; not taken up in place",
                      done.stdout)


class OcteonPorts(Appliance):
    """#1503 on the XGS 3300: the driver attached, its bring-up not finished, so no front port was made. The
    driver, which nothing has taken from the coprocessor, is told to let go of it, its console is asked for its
    restart at once, and the rest is a recovery as any other."""

    FAMILY = 'octeontx'

    def setUp(self):
        super().setUp()
        self.node('dev.octep.0.gone', '0')
        self.node('dev.octep.0.gone_at', '0')
        self.node('dev.octep.0.heartbeat.state', 'off')
        self.node('dev.octep.0.sdp.hs_state', 'completed in 12 ms')
        self.knows(2)
        self.write('interfaces', 'lo0 igb0 oxmgmt0')
        self.script(os.path.join(self.bin, 'ifconfig'), '[ "$1" = -l ] && cat "%s/interfaces"' % self.dir)
        self.stub('kldunload')
        # only its console brings the coprocessor's new boot, and only the bring-up the ports
        self.script(os.path.join(self.bin, 'sleep'), 'echo "sleep $*" >> "%s/calls"' % self.dir)
        self.stub(os.path.join('..', 'scripts', 'xgs', 'npu-run.sh'), 'echo "%s" >> "%s/npu-console.log"\n'
                  'echo "npu-run: did not answer" >&2\nexit 1' % (WAITING, self.dir))
        self.stub(os.path.join('..', 'scripts', 'octep', 'bringup.sh'),
                  'echo "lo0 igb0 oxmgmt0 oxp0 oxp1" > "%(d)s/interfaces"\n'
                  'echo alive > "%(d)s/sysctl/dev.octep.0.heartbeat.state"\necho 0 > "%(d)s/sysctl/dev.octep.0.gone"'
                  % {'d': self.dir})

    def knows(self, most):
        """octep's quiesce takes 1, and since the end of 2026 its 2: gone at once, with that reason in the log."""
        self.script(os.path.join(self.bin, 'sysctl'),
                    'd="%s"\ncase $1 in\n-n)\t[ -f "$d/sysctl/$2" ] && cat "$d/sysctl/$2"; exit ;;\n'
                    'dev.octep.0.quiesce=*)\techo "$1 written" >> "$d/calls"\n\t[ "${1##*=}" -le %d ] || exit 1\n'
                    '\techo 1 > "$d/sysctl/dev.octep.0.gone"; echo 900 > "$d/sysctl/dev.octep.0.gone_at" ;;\nesac'
                    % (self.dir, most))

    ORDER = ('dev.octep.0.quiesce=2', 'dev.octep.0.quiesce=1', 'npu-run.sh', 'kldunload', 'devctl', 'bringup.sh',
             'rc.reload_all')

    def test_the_driver_lets_go_before_the_coprocessor_is_restarted(self):
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.order(*self.ORDER), ['dev.octep.0.quiesce=2', 'npu-run.sh', 'kldunload', 'bringup.sh',
                                                   'rc.reload_all'])
        for line in ('(octeontx, octep.ko), for its front ports',
                     'the driver has let go of the coprocessor; asking its console to restart it',
                     'the fast path answers again: taken up in place in'):
            self.assertIn(line, done.stdout)
        self.assertNotIn('has not restarted on its own', done.stdout)
        self.assertEqual(self.said().index('dev.octep.0.quiesce=2 written') + 1, next(
            n for n, call in enumerate(self.said()) if call.startswith('npu-run.sh')), 'waited for a restart of its own')
        self.assertEqual(self.ids(), (['ids-ports.sh stop', 'ids-ports.sh'], 0))

    KEPT = ('kldunload', 'devctl', 'driver-kept.sh', 'bringup.sh')
    PUT = 'no front port has worked with the driver: the driver that last worked here is in its place (aaaa for bbbb)'

    def test_the_driver_that_last_worked_is_the_one_brought_up(self):
        """Asked for once the driver is out of the kernel, and before the bring-up loads the module that is there."""
        self.keeps(0, 'octep-driver: ' + self.PUT)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.order(*self.KEPT), ['kldunload', 'driver-kept.sh', 'bringup.sh'])
        self.assertEqual(self.calls('driver-kept.sh'), ['driver-kept.sh dark %s/modules/octep.ko' % self.dir])
        self.assertIn(' ' + self.PUT, done.stdout)
        self.assertNotIn('octep-driver:', done.stdout)

    def test_with_none_kept_the_same_driver_is_brought_up(self):
        self.keeps(1)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.order(*self.KEPT), ['kldunload', 'driver-kept.sh', 'bringup.sh'])
        self.assertNotIn('in its place', done.stdout)

    def test_a_driver_that_stays_in_the_kernel_is_not_exchanged(self):
        self.keeps(0, 'octep-driver: ' + self.PUT, stays='1')
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.order(*self.KEPT), ['kldunload', 'devctl', 'devctl', 'bringup.sh'])

    def test_a_driver_that_does_not_know_the_word_yet(self):
        """The scripts of an update go in before the driver, which is loaded at the next boot."""
        self.knows(1)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.order(*self.ORDER)[:3], ['dev.octep.0.quiesce=2', 'dev.octep.0.quiesce=1', 'npu-run.sh'])

    def test_one_that_cannot_be_unloaded_is_detached_as_ever(self):
        self.stub('kldunload', 'exit 1')		# IPsec associations point into it
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('devctl'), ['devctl detach octep0', 'devctl attach pci0:1:0:0'])
        self.assertIn('its device detached, asked 1 time(s), and attached again', done.stdout)

    def test_ports_that_came_meanwhile_are_left_alone(self):
        self.write('interfaces', 'lo0 igb0 oxmgmt0 oxp0')
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout.splitlines()[-1], r'the front ports came up by themselves after \d+ s; nothing restarted$')
        self.assertEqual(self.order('ids-ports.sh', 'daemon', *self.ORDER), [])

    def test_a_coprocessor_that_never_came_up_is_left_alone(self):
        """Its console may be its boot firmware's, and nothing is typed there."""
        for state in ('timed out, scratch 0x0000000000000000', 'idle', None):
            with self.subTest(state=state):
                self.write(os.path.join('sysctl', 'dev.octep.0.sdp.hs_state'), state)
                done = self.recover('ports')
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertTrue(done.stdout.splitlines()[-1].endswith(
                    " only the appliance's restart brings it to another; no front port works"), done.stdout)
                self.assertEqual(self.order('ids-ports.sh', *self.ORDER), [])

    def test_a_coprocessor_that_does_not_come_back(self):
        self.stub(os.path.join('..', 'scripts', 'xgs', 'npu-run.sh'), 'exit 69')
        done = self.recover('ports')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("the coprocessor's new boot was not seen waiting for the host; not taken up in place", done.stdout)
        self.assertEqual(self.order(*self.ORDER), ['dev.octep.0.quiesce=2', 'npu-run.sh'])

    def test_a_bring_up_that_leaves_none_is_not_done(self):
        """One that ends well and without a front port: no such bring-up is known, and it would be no recovery."""
        self.stub(os.path.join('..', 'scripts', 'octep', 'bringup.sh'),
                  'echo alive > "%s/sysctl/dev.octep.0.heartbeat.state"' % self.dir)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' the fast path answers again, but none has come up in 60 s; no front port works'), done.stdout)

    def test_a_fast_path_that_stopped_meanwhile_is_a_stop_as_any_other(self):
        """Its own watchdog may be restarting the coprocessor: its console's log is looked at first, as ever. It says
        nothing of a driver that had brought a front port up; of one that had not it does, as for the ports."""
        for gone, state, up in (('1', 'off', ''), ('0', 'dead', ''), ('0', 'late', ''),
                                ('1', 'off', ' oxp0'), ('0', 'dead', ' oxp0')):
            with self.subTest(gone=gone, state=state, up=up):
                open(os.path.join(self.dir, 'calls'), 'w').close()
                self.write('interfaces', 'lo0 igb0 oxmgmt0' + up)
                self.keeps(0, 'octep-driver: another')
                self.node('dev.octep.0.gone', gone)
                self.node('dev.octep.0.heartbeat.state', state)
                # the driver takes it as gone while the recovery waits for that, and its own new boot comes
                self.script(os.path.join(self.bin, 'sleep'),
                            'echo "sleep $*" >> "%(d)s/calls"\necho 1 > "%(d)s/sysctl/dev.octep.0.gone"\n'
                            'echo 900 > "%(d)s/sysctl/dev.octep.0.gone_at"\necho "%(w)s" >> "%(d)s/npu-console.log"'
                            % {'d': self.dir, 'w': WAITING})
                self.node('dev.octep.0.gone_at', '900' if gone == '1' else '0')
                done = self.recover('ports')
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertNotIn('for its front ports', done.stdout)
                self.assertEqual(self.order(*self.ORDER), ['kldunload', 'bringup.sh', 'rc.reload_all'])
                self.assertEqual(self.order(*self.KEPT), ['kldunload', 'bringup.sh'] if up else
                                 ['kldunload', 'driver-kept.sh', 'bringup.sh'])
                self.assertEqual(done.stdout.count(' another\n'), 0 if up else 1)


class Armada(Reload, Appliance):
    """The XGS 136's recovery: the coprocessor reset from the host, the driver unloaded and loaded again.
    Its detach never refuses (npuep_detach), so nothing here is asked twice; its unload is refused while an
    IPsec association points into it (#1230), and then nothing is done at all."""

    FAMILY = 'armada'
    CAN_WAIT = {
        'python3': "60 the coprocessor's reset from the host (mcp2210.py)",
        'kldunload': "60 the driver's unload (kldunload)",
        'kldload': "420 the driver's load (kldload)",
        '../07-npuep': "180 the driver's settings (07-npuep settings)",
        'configctl': "60 configd's bridges (configctl interface bridge configure)",
        '../rc.reload_all': "120 280 OPNsense's reload of its interfaces (rc.reload_all)",
        '../scripts/xgs/ids-ports.sh': ("90 the Intrusion Detection's stop (ids-ports.sh stop)",
                                        "90 the Intrusion Detection's restart (ids-ports.sh)"),
    }

    def module(self, name, kernel):
        """A module in /boot/modules, with the stamp of the kernel it was built for (None: no stamp)."""
        self.write(os.path.join('modules', name), 'a module')
        if kernel is not None:
            self.write(os.path.join('modules', name + '.kernel'), kernel)

    def loaded(self):
        return [c.replace(os.path.join(self.dir, 'modules') + '/', '/boot/modules/') for c in self.calls('kldload')]

    def test_the_driver_is_loaded_again_once(self):
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('kldunload'), ['kldunload npuep.ko'])
        self.assertEqual(self.loaded(), ['kldload /boot/modules/npuep.ko'])

    # The module loaded again is the one built for the running kernel, chosen as 07-npuep chooses it,
    # and chosen before the coprocessor is reset (the release check's review of 2026-11-07).
    def test_npuep_ko_built_for_this_kernel_is_loaded(self):
        self.module('npuep.ko', KERNEL_NOW)
        self.module('npuep.ko.prev', KERNEL_BEFORE)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.loaded(), ['kldload /boot/modules/npuep.ko'])

    def test_npuep_ko_for_the_next_kernel_takes_prev_built_for_this_one(self):
        self.module('npuep.ko', KERNEL_NEXT)
        self.module('npuep.ko.prev', KERNEL_NOW)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('kldunload'), ['kldunload npuep.ko'])
        self.assertEqual(self.loaded(), ['kldload /boot/modules/npuep.ko.prev'])

    def test_a_driver_from_prev_is_unloaded_by_that_name(self):
        self.stub('kldstat', 'exit 0')		# the driver came from npuep.ko.prev
        self.module('npuep.ko', KERNEL_NEXT)
        self.module('npuep.ko.prev', KERNEL_NOW)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('kldunload'), ['kldunload npuep.ko.prev'])
        self.assertEqual(self.loaded(), ['kldload /boot/modules/npuep.ko.prev'])

    # the release check's review of 0.1.0-alpha.15.1: what the reset would leave nothing to recover with is
    # refused before it - no file to load again, and a driver loaded from neither file
    def test_no_module_file_to_load_again_resets_nothing(self):
        os.remove(os.path.join(self.dir, 'modules', 'npuep.ko'))
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('to load again; not taken up in place - nothing reset', done.stdout)
        self.assertEqual(self.calls('python3'), [])
        self.assertEqual(self.calls('kldunload'), [])
        self.assertEqual(self.calls('kldload'), [])

    def test_a_driver_from_neither_file_resets_nothing(self):
        self.stub('kldstat', 'case "$*" in *-m*) exit 0 ;; *) exit 1 ;; esac')	# loaded, from another file
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('the driver came from neither npuep.ko nor npuep.ko.prev', done.stdout)
        self.assertEqual(self.calls('python3'), [])
        self.assertEqual(self.calls('kldunload'), [])

    def test_no_module_for_this_kernel_resets_nothing(self):
        self.module('npuep.ko', KERNEL_NEXT)
        self.module('npuep.ko.prev', KERNEL_BEFORE)
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('npuep.ko is built for another kernel and no npuep.ko.prev is for this one; not '
                      'taken up in place - nothing reset', done.stdout)
        # nothing done: the coprocessor not reset (mcp2210.py's pulse), the driver not unloaded or loaded
        self.assertEqual(self.calls('python3'), [])
        self.assertEqual(self.calls('kldunload'), [])
        self.assertEqual(self.calls('kldload'), [])
        self.assertNotIn('resetting the coprocessor', done.stdout)
        self.assertEqual(self.ids(), ([], 0))		# and the Intrusion Detection as it was

    def test_a_driver_that_does_not_unload_keeps_its_intrusion_detection(self):
        self.stub('kldunload', 'exit 1')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('the driver did not unload', done.stdout)
        self.assertEqual(self.calls('kldload'), [])
        self.assertEqual(self.ids(), (['ids-ports.sh stop'], 1))

    def test_a_coprocessor_that_does_not_come_back_leaves_it_alone(self):
        self.script(os.path.join(self.bin, 'pciconf'), '[ "$1" = -r ] && echo ffffffff')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('never answered its config space in 90 s', done.stdout)
        self.assertEqual(self.ids(), ([], 0))

    # #1230: a driver an IPsec association points into stays loaded until the appliance restarts, so it is
    # not taken up in place - nothing reset - and fastpath.py restarts the appliance on the exit 1. Asked
    # by its ipsec.interposed, or by ipsec.accepted_encrypt from a driver that predates that node.
    def refused_whole(self, done):
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("an outbound IPsec association has been given the driver's ESP transform since it loaded: "
                      "it stays loaded until the appliance restarts; not taken up in place - nothing reset", done.stdout)
        self.assertEqual(self.calls('python3'), [])
        self.assertEqual(self.calls('kldunload'), [])
        self.assertEqual(self.calls('kldload'), [])

    def test_a_driver_an_association_points_into_resets_nothing(self):
        self.node('dev.npuep.0.ipsec.interposed', '1')
        self.refused_whole(self.recover())

    def test_a_driver_from_before_the_node_that_took_an_association_resets_nothing(self):
        self.node('dev.npuep.0.ipsec.accepted_encrypt', '3')
        self.refused_whole(self.recover())

    def test_a_driver_nothing_points_into_is_taken_up_in_place(self):
        self.node('dev.npuep.0.ipsec.interposed', '0')
        self.node('dev.npuep.0.ipsec.accepted_encrypt', '3')	# not asked: the node answers
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('kldunload'), ['kldunload npuep.ko'])
        self.assertEqual(self.loaded(), ['kldload /boot/modules/npuep.ko'])


class NetworkAgent(Appliance):
    """#1297: the XGS 136's coprocessor back with its fast path and without its network agent, which gives
    every front port its link. The driver here has its sysctls from kldload to kldunload, and each load's
    as rounds says: whether the agent's window is found and after how many seconds, when the ports are up
    after it (nwa.ready 0, then 1), when it is known to answer nothing (nwa.silent, #1503) and when it
    answers after all, and what the heartbeat is meanwhile. The clock is the stand-ins': a second for each
    second slept, and those a load takes."""

    FAMILY = 'armada'
    LAST = 'no front port works'

    def setUp(self):
        super().setUp()
        d = self.dir
        os.makedirs(os.path.join(d, 'rounds'))
        self.write('clock', '1000')
        self.write('loads', '0')
        self.write('loaded', 'npuep.ko')		# the file the driver was loaded from; empty: not loaded
        # the nodes a load brings, and what comes some seconds after it: <the clock's second> <node> <value>
        self.write('due', None)
        self.script(os.path.join(self.bin, 'date'),
                    'case "$*" in +%%s) cat "%s/clock" ;; *) exec /bin/date "$@" ;; esac' % d)
        later = ('while read -r at node value; do [ "$at" -gt "$(cat "%s/clock")" ] || echo "$value" > "%s/sysctl/$node"; '
                 'done < "%s/due"' % (d, d, d))
        self.stub('sleep', 'echo $(($(cat "%s/clock") + $1)) > "%s/clock"\n%s' % (d, d, later))
        self.stub('kldload', '''n=$(($(cat "%(d)s/loads") + 1)); echo $n > "%(d)s/loads"
. "%(d)s/rounds/$n"
now=$(($(cat "%(d)s/clock") + takes)); echo $now > "%(d)s/clock"
echo "${1##*/}" > "%(d)s/loaded"
echo 0 > "%(d)s/sysctl/dev.npuep.0.gone"
echo 40000 > "%(d)s/sysctl/dev.npuep.0.giu.ready_ms"
echo "$heartbeat" > "%(d)s/sysctl/dev.npuep.0.heartbeat.state"
[ "$heartbeat" = off ] && on=0 || on=1; echo $on > "%(d)s/sysctl/dev.npuep.0.heartbeat.on"
: > "%(d)s/due"
[ -z "$agent" ] || echo "$((now + agent)) dev.npuep.0.nwa.ready 0" >> "%(d)s/due"
[ -z "$agent" ] || echo "$((now + agent)) dev.npuep.0.nwa.silent 0" >> "%(d)s/due"
[ -z "$agent" ] || [ -z "$up" ] || echo "$((now + agent + up)) dev.npuep.0.nwa.ready 1" >> "%(d)s/due"
[ -z "$agent" ] || [ -z "$silent" ] || echo "$((now + agent + silent)) dev.npuep.0.nwa.silent 1" >> "%(d)s/due"
[ -z "$agent" ] || [ -z "$back" ] || echo "$((now + agent + back)) dev.npuep.0.nwa.silent 0" >> "%(d)s/due"
[ -z "$agent" ] || [ -z "$back" ] || echo "$((now + agent + back)) dev.npuep.0.nwa.ready 1" >> "%(d)s/due"
[ -z "$alive" ] || echo "$((now + alive)) dev.npuep.0.heartbeat.state alive" >> "%(d)s/due"''' % {'d': d})
        self.stub('kldunload', '''. "%(d)s/rounds/$(cat "%(d)s/loads")"
[ -z "$stays" ] || { echo "kldunload: can't unload file: Device busy" >&2; exit 1; }
[ "$1" = "$(cat "%(d)s/loaded")" ] || { echo "kldunload: can't find file $1" >&2; exit 1; }
: > "%(d)s/loaded"; rm -f "%(d)s"/sysctl/dev.npuep.0.*''' % {'d': d})
        self.stub('kldstat', '''on=$(cat "%s/loaded")
case "$*" in
*"-m pci/npuep"*) [ -n "$on" ] ;;
*"-n "*) for f; do :; done; [ "$f" = "$on" ] ;;
esac''' % d)
        # the reset bridge: whether it would be pulsed here (can-pulse: 0, or the exit in that file), and what
        # was loaded as the pulse was asked for
        self.stub('python3', 'case "$*" in\n*can-pulse*) echo "its own words"; exit "$(cat "%s/can-pulse")" ;;\n'
                             '*pulse*) echo "with [$(cat "%s/loaded")] gone $(sysctl -n dev.npuep.0.gone)" >> "%s/resets" ;;\n'
                             'esac' % (d, d, d))
        self.write('can-pulse', '0')
        self.write('resets', None)
        # the boot hook's settings: whether the agent was there when they were applied
        self.stub(os.path.join('..', '07-npuep'), 'echo "$1 agent $(sysctl -n dev.npuep.0.nwa.ready)" >> "%s/hook"' % d)
        self.write('hook', None)
        self.round(0)
        for name in ('dev.npuep.0.nwa.ready', 'dev.npuep.0.heartbeat.state'):
            os.remove(os.path.join(d, 'sysctl', name))		# the driver the recovery began with: gone, and dead
        self.node('dev.npuep.0.heartbeat.state', 'dead')

    def round(self, n, agent='', heartbeat='alive', alive='', takes=40, up=5, stays='', silent='', back=''):
        """What the driver's nth load finds: the agent's window after so many seconds ('' - never) and the
        ports up so many after it, or known to answer nothing (silent) and answering after all (back), the
        heartbeat and after how many seconds it is alive, how long the load takes; and whether that driver
        refuses its unload (stays)."""
        self.write(os.path.join('rounds', str(n)), '\n'.join('%s="%s"' % pair for pair in (
            ('agent', agent), ('heartbeat', heartbeat), ('alive', alive), ('takes', takes), ('up', up),
            ('stays', stays), ('silent', silent), ('back', back))))

    def again(self):
        """Everything as setUp left it, for another recovery in the same test."""
        for name in ('calls', 'resets', 'hook', 'due'):
            self.write(name, None)
        self.write('loads', '0')
        self.write('clock', '1000')
        self.write('loaded', 'npuep.ko')
        for name in os.listdir(os.path.join(self.dir, 'sysctl')):
            if name.startswith('dev.npuep.0.nwa.'):
                os.remove(os.path.join(self.dir, 'sysctl', name))
        self.node('dev.npuep.0.gone', '1')
        self.node('dev.npuep.0.heartbeat.state', 'dead')

    def lines(self, name):
        with open(os.path.join(self.dir, name), encoding='utf-8') as f:
            return f.read().splitlines()

    def test_an_agent_that_comes_is_waited_for_and_nothing_else_is_done(self):
        self.round(1, agent=4)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.lines('resets'), ['with [npuep.ko] gone 1'])
        self.assertEqual(self.order('python3', 'kldunload', 'kldload', '07-npuep', 'rc.reload_all'),
                         ['python3', 'kldunload', 'kldload', '07-npuep', 'rc.reload_all'])
        # there before the settings, which ask it for the ports' addresses, and nothing said of it
        self.assertEqual(self.lines('hook'), ['settings agent 0'])
        self.assertNotIn('network agent', done.stdout)
        self.assertIn('the ports are back after 40 s', done.stdout)
        self.assertIn('taken up in place in 44 s', done.stdout)

    def test_an_agent_slow_with_its_ports_is_there(self):
        """Its window is what is waited for: one that is still bringing the ports up is not reset under."""
        for up in (200, ''):
            with self.subTest(up=up):
                self.again()
                self.round(1, agent=4, up=up)
                done = self.recover()
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(len(self.lines('resets')), 1)
                self.assertIn('taken up in place in 44 s', done.stdout)

    def test_an_agent_that_answers_nothing_is_none(self):
        """#1503: its window is there, so the recovery goes on; no port is up at its end, and it says so."""
        self.stub(os.path.join('..', 'rc.reload_all'), 'sleep 40')
        self.round(1, agent=4, up='', silent=30)
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' the fast path answers again, but the network agent has not come, or answers nothing; ' + self.LAST),
            done.stdout)
        # one that answers within the seconds it is given: 40 for the reload, 60 after it
        self.again()
        self.round(1, agent=4, up='', silent=30, back=95)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('taken up in place in', done.stdout)
        # and one that stopped with its ports up: they work, and only their links are not followed
        self.again()
        self.round(1, agent=4, silent=30)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('taken up in place in', done.stdout)

    def test_one_known_to_be_silent_at_the_first_look_is_reset(self):
        self.round(1, agent=4, up='', silent=0)
        self.round(2, agent=4)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.lines('resets'), ['with [npuep.ko] gone 1', 'with [] gone '])
        self.assertIn('the network agent is there after the second reset', done.stdout)

    def test_without_it_the_coprocessor_is_reset_once_more(self):
        self.round(1)
        self.round(2, agent=4)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        # the second time the driver is out of the kernel before the reset: it reads its coprocessor by then,
        # and a reset under it would stop the host (#964)
        self.assertEqual(self.lines('resets'), ['with [npuep.ko] gone 1', 'with [] gone '])
        self.assertEqual(self.order('python3', 'kldunload', 'kldload', '07-npuep', 'rc.reload_all'),
                         ['python3', 'kldunload', 'kldload', 'kldunload', 'python3', 'kldload', '07-npuep',
                          'rc.reload_all'])
        self.assertEqual(self.lines('hook'), ['settings agent 0'])
        said = [line.split(' ', 1)[1] for line in done.stdout.splitlines()]
        self.assertIn('the fast path answers, but the network agent has not come in 60 s and no front port has a '
                      'link without it: the driver unloaded and the coprocessor reset once more', said)
        self.assertIn('the network agent is there after the second reset (144 s)', said)
        self.assertIn('the fast path answers again: taken up in place in 144 s', said)

    def test_it_is_reset_once_more_and_no_more(self):
        self.round(1)
        self.round(2)
        self.round(3, agent=4)
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 2)
        self.assertEqual(len(self.calls('kldload')), 2)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' the network agent did not come after the second reset either; ' + self.LAST), done.stdout)
        self.assertNotIn('taken up in place in', done.stdout)
        # over there: OPNsense's reload and what follows a recovery are not begun for an appliance to restart
        self.assertEqual(self.lines('hook') + self.calls('rc.reload_all'), [])
        self.assertEqual((self.ids(), len(self.calls('daemon'))), ((['ids-ports.sh stop'], 1), 1))

    def test_a_fast_path_that_does_not_answer_is_not_unloaded_under(self):
        """Its Linux may have stopped, and its watchdog reset it part-way through the driver's unload."""
        self.round(1, heartbeat='waiting', alive=70, agent=75)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertEqual(len(self.calls('kldunload')), 1)
        self.assertIn('the network agent has not come in 60 s, and the fast path does not answer yet either; going on',
                      done.stdout)
        self.assertIn('taken up in place in', done.stdout)

    def test_a_fast_path_that_answers_later_and_no_agent_is_not_done(self):
        self.round(1, heartbeat='waiting', alive=70)
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' the fast path answers again, but the network agent has not come, or answers nothing; ' + self.LAST),
            done.stdout)
        self.assertNotIn('taken up in place in', done.stdout)
        self.assertEqual((self.ids(), len(self.calls('daemon'))), ((['ids-ports.sh stop'], 1), 1))
        # and with no heartbeat asked, the same
        self.again()
        self.round(1, heartbeat='off')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            " this fast path is asked no heartbeat, and the driver's bring-up finished, but the network agent has "
            'not come, or answers nothing; ' + self.LAST), done.stdout)

    def test_neither_is_what_it_was(self):
        """The heartbeat dead: fastpath.py restarts the appliance for that, as before."""
        self.round(1, heartbeat='dead')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' the fast path did not answer within 120 s of the driver coming up'), done.stdout)

    # #1503: "ports", for an appliance none of whose front ports works while its fast path answers: the driver
    # still reads the coprocessor, so it is out of the kernel before the reset
    def dark(self, silent='1', **first):
        self.again()
        self.node('dev.npuep.0.gone', '0')
        self.node('dev.npuep.0.heartbeat.state', 'alive')
        self.node('dev.npuep.0.nwa.ready', '0')
        self.node('dev.npuep.0.nwa.silent', silent)
        self.round(1, **first)

    def test_for_the_front_ports_the_driver_goes_before_the_reset(self):
        for silent in ('1', '0'):
            with self.subTest(silent=silent):
                self.dark(silent, agent=4)
                done = self.recover('ports')
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(self.lines('resets'), ['with [] gone '])
                # python3: whether the reset would be done, and then the reset
                self.assertEqual(self.order('ids-ports.sh', 'python3', 'kldunload', 'kldload', '07-npuep', 'rc.reload_all'),
                                 ['python3', 'ids-ports.sh', 'kldunload', 'python3', 'kldload', '07-npuep',
                                  'rc.reload_all', 'ids-ports.sh'])
                self.assertIn('(armada, npuep.ko), for its front ports', done.stdout)
                self.assertIn('the driver is unloaded; the coprocessor is reset now', done.stdout)
                self.assertIn('the fast path answers again: taken up in place in 49 s', done.stdout)

    def test_front_ports_that_came_meanwhile_are_left_alone(self):
        for can in ('0', '2'):		# and where the host does not reset the coprocessor either
            with self.subTest(can=can):
                self.dark(agent=4)
                self.write('can-pulse', can)
                self.node('dev.npuep.0.nwa.ready', '1')
                done = self.recover('ports')
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertTrue(done.stdout.splitlines()[-1].endswith(
                    ' the front ports came up by themselves after 0 s; nothing restarted'), done.stdout)
                self.assertEqual((self.lines('resets'), self.order('ids-ports.sh', 'kldunload', 'kldload', 'daemon')),
                                 ([], []))

    def test_where_the_host_does_not_reset_it_the_driver_stays(self):
        """Boards 200 and 224, the XGS 87, 107 and 138 (#1050), and an appliance whose bridge is not found: the
        driver would be away, and nothing would bring it back before the appliance restarts."""
        for can, why in (('2', 'the host does not reset the coprocessor of this model (#1050)'), ('1', 'its own words')):
            with self.subTest(can=can):
                self.dark(agent=4)
                self.write('can-pulse', can)
                done = self.recover('ports')
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertTrue(done.stdout.splitlines()[-1].endswith(
                    ' %s; not taken up in place - nothing reset, the driver left as it is' % why), done.stdout)
                self.assertEqual((self.lines('resets'), self.ids()), ([], ([], 0)))
                self.assertEqual(self.order('kldunload', 'kldload', '07-npuep', 'rc.reload_all'), [])
                with open(os.path.join(self.dir, 'loaded'), encoding='utf-8') as f:
                    self.assertEqual(f.read(), 'npuep.ko\n')

    def test_none_that_works_after_it_is_a_recovery_not_done(self):
        """An agent that is there and brings none up: it refuses each of them."""
        self.dark(agent=4, up='')
        done = self.recover('ports')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' the fast path answers again, but none has come up in 60 s; ' + self.LAST), done.stdout)
        self.assertEqual((self.ids(), len(self.calls('daemon'))), ((['ids-ports.sh stop'], 1), 1))

    def test_a_fast_path_that_stops_meanwhile(self):
        """Before the start it is a stop as any other: the driver lets go by itself, and the reset comes first. And
        between the start and the driver's unload nothing is unloaded: a coprocessor that its own watchdog resets
        part-way through that freezes the host."""
        self.dark(agent=4)
        self.node('dev.npuep.0.gone', '1')
        self.node('dev.npuep.0.heartbeat.state', 'dead')
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn('for its front ports', done.stdout)
        self.assertEqual(self.order('python3', 'kldunload', 'kldload'), ['python3', 'kldunload', 'kldload'])
        self.dark(agent=4)
        self.stub(os.path.join('..', 'scripts', 'xgs', 'ids-ports.sh'),
                  'echo late > "%s/sysctl/dev.npuep.0.heartbeat.state"' % self.dir)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('the fast path does not answer any more', done.stdout.splitlines()[-1])
        self.assertEqual((self.lines('resets'), self.calls('kldunload')), ([], []))

    def test_an_agent_that_does_not_come_with_the_reset_either_gets_its_second(self):
        self.dark(agent='')
        self.round(2, agent=4)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.lines('resets'), ['with [] gone ', 'with [] gone '])
        self.assertIn('the network agent is there after the second reset', done.stdout)

    def test_a_driver_that_does_not_go_is_not_reset_under(self):
        self.round(0, stays='1')
        self.dark(agent=4)
        done = self.recover('ports')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            " the driver did not unload (the kernel's log says why); " + self.LAST), done.stdout)
        self.assertEqual((self.lines('resets'), self.calls('kldload')), ([], []))
        # and one an IPsec association points into is not asked to; nor is another put in its place
        self.dark(agent=4)
        self.keeps(0, 'octep-driver: another')
        self.node('dev.npuep.0.ipsec.interposed', '1')
        done = self.recover('ports')
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('not taken up in place', done.stdout.splitlines()[-1])
        self.assertEqual((self.lines('resets'), self.order('ids-ports.sh', 'kldunload', 'driver-kept.sh', 'kldload')),
                         ([], []))

    def test_the_driver_that_last_worked_is_the_one_loaded(self):
        """Asked for once, when the driver is out of the kernel, and before the load behind it: for front ports that do
        not work, and for a stop before one has come up. Not for a stop behind that, which says nothing of the driver,
        nor for a module of another kernel."""
        put = 'no front port has worked with the driver: the driver that last worked here is in its place (aa for bb)'
        for code in (0, 1):
            with self.subTest(code=code):
                self.dark(agent=4)
                self.keeps(code, 'octep-driver: ' + put if code == 0 else '')
                done = self.recover('ports')
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual(self.order('kldunload', 'driver-kept.sh', 'kldload', '07-npuep'),
                                 ['kldunload', 'driver-kept.sh', 'kldload', '07-npuep'])
                self.assertEqual(self.calls('driver-kept.sh'), ['driver-kept.sh dark %s/modules/npuep.ko' % self.dir])
                self.assertEqual(done.stdout.count(' ' + put), 1 - code)
        kept = 'driver-kept.sh dark %s/modules/npuep.ko' % self.dir
        for ready, asked in (('0', [kept]), (None, [kept]), ('1', [])):
            for words in ((), ('ports',)):
                with self.subTest(ready=ready, words=words):
                    self.dark(agent=4)
                    self.keeps(0, 'octep-driver: ' + put)
                    self.write(os.path.join('sysctl', 'dev.npuep.0.nwa.ready'), ready)
                    self.node('dev.npuep.0.gone', '1')
                    self.node('dev.npuep.0.heartbeat.state', 'dead')
                    self.assertEqual(self.recover(*words).returncode, 0)
                    self.assertEqual(self.calls('driver-kept.sh'), asked)
                    self.assertEqual(self.order('python3', 'kldunload', 'driver-kept.sh', 'kldload'),
                                     ['python3', 'kldunload'] + ['driver-kept.sh'] * len(asked) + ['kldload'])
        self.dark(agent=4)
        for name, kernel in (('npuep.ko', KERNEL_NEXT), ('npuep.ko.prev', KERNEL_NOW)):
            self.write(os.path.join('modules', name), 'a module')
            self.write(os.path.join('modules', name + '.kernel'), kernel)
        self.write('loaded', 'npuep.ko.prev')
        self.assertEqual(self.recover('ports').returncode, 0)
        self.assertEqual((self.calls('driver-kept.sh'), len(self.calls('kldload'))), ([], 1))

    def test_no_second_reload_late_in_a_recovery(self):
        """The waits after it are to end before fastpath.py's cap."""
        self.stub(os.path.join('..', 'rc.reload_all'), 'exit 255')
        for takes, times in ((536, 2), (537, 1)):
            with self.subTest(takes=takes):
                self.again()
                self.round(1, agent=4, takes=takes)
                done = self.recover()
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertEqual(len(self.calls('rc.reload_all')), times)
                (self.assertIn if times == 2 else self.assertNotIn)('it is asked once more, for 60 s at most', done.stdout)

    def test_no_second_reset_late_in_a_recovery(self):
        """A coprocessor whose first round took five minutes: a second would run into fastpath.py's cap."""
        self.round(1, takes=301)
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertEqual(len(self.calls('kldunload')), 1)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            ' after 361 s it is too late in this recovery for a second reset; ' + self.LAST), done.stdout)
        # and the last second in time
        self.again()
        self.round(1, takes=300)
        self.round(2, agent=4)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 2)

    def test_a_driver_that_stays_loaded_is_not_reset_under(self):
        """It has taken an IPsec association since the first round (#1230): its unload is refused."""
        self.round(1, stays='1')
        done = self.recover()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(len(self.lines('resets')), 1)
        self.assertEqual(len(self.calls('kldload')), 1)
        self.assertTrue(done.stdout.splitlines()[-1].endswith(
            " the driver did not unload (the kernel's log says why); " + self.LAST), done.stdout)

    def test_the_second_round_takes_the_file_the_first_one_loaded(self):
        self.write(os.path.join('modules', 'npuep.ko.kernel'), KERNEL_NEXT)
        self.write(os.path.join('modules', 'npuep.ko.prev'), 'a module')
        self.write(os.path.join('modules', 'npuep.ko.prev.kernel'), KERNEL_NOW)
        self.round(1)
        self.round(2, agent=4)
        done = self.recover()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.calls('kldunload'), ['kldunload npuep.ko', 'kldunload npuep.ko.prev'])
        self.assertEqual([os.path.basename(c) for c in self.calls('kldload')], ['npuep.ko.prev'] * 2)


IDS_PORTS = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'ids-ports.sh')
SOURCE = os.path.join(HERE, '..')


@unittest.skipUnless(POSIX, 'ids-ports.sh runs under /bin/sh')
class IntrusionDetection(unittest.TestCase):
    """scripts/xgs/ids-ports.sh (#1153): OPNsense's Intrusion Detection restarted after the front ports
    were made again, when it runs in Netmap mode on one of them - and only then; and ended before they go,
    when it inspects nothing else, to be started again by that restart (#1512). Run as a copy whose
    paths point at stand-ins: Suricata's process (pgrep), the Intrusion Detection's model and the
    interfaces (php), configd (configctl), the interfaces there (ifconfig), the locks (lockf)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.dir = self.tmp.name
        self.bin = os.path.join(d, 'bin')
        os.makedirs(self.bin)
        open(os.path.join(d, 'calls'), 'w').close()
        self.running(True)
        self.settings('1 netmap', 'npup8')
        self.write('interfaces', 'npup1\nnpup8\nigc0\nvlan01\nlagg0\nbridge0')
        self.write('ifconfig-vlan01', 'vlan01: flags=8943<UP>\n\tvlan: 5 vlanproto: 802.1q vlanpcp: 0 '
                                      'parent interface: npup8')
        self.write('ifconfig-lagg0', 'lagg0: flags=8943<UP>\n\tlaggproto lacp\n\tlaggport: npup2 '
                                     'flags=1c<ACTIVE>\n\tlaggport: npup3 flags=1c<ACTIVE>')
        self.write('ifconfig-bridge0', 'bridge0: flags=8843<UP>\n\tmember: npup8 flags=143<LEARNING>')
        self.stub('pgrep', '[ -f "%s/suricata-running" ]' % d)
        self.stub('php', 'cat "%s/settings"' % d)
        self.configd('exit 0')
        self.stub('sleep', 'exit 0')
        # ifconfig <dev>: what ifconfig-<dev> holds, for a device in interfaces
        self.script('ifconfig', 'grep -qx "$1" "%s/interfaces" || exit 1\ncat "%s/ifconfig-$1" 2>/dev/null; exit 0'
                    % (d, d))
        # lockf [-s] [-k] [-t n] file command...: the recovery's lock held while recover-held is there
        self.stub('lockf', 'while :; do case $1 in -s|-k) shift ;; -t) shift 2 ;; *) break ;; esac; done\n'
                           'case $1 in *recover.lock) [ -f "%s/recover-held" ] && exit 75 ;; esac\n'
                           'shift\nexec "$@"' % d)
        self.env = dict(os.environ, PATH=self.bin + os.pathsep + '/usr/bin:/bin')
        self.env.pop('XGS_RECOVER_LOCKED', None)
        self.env.pop('XGS_IDS_LOCKED', None)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.dir, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text + '\n')

    def script(self, name, body):
        path = os.path.join(self.bin, name)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n%s\n' % body)
        os.chmod(path, 0o755)
        return path

    def stub(self, name, body='exit 0'):
        return self.script(name, 'echo "%s $*" >> "%s/calls"\n%s' % (name, self.dir, body))

    def calls(self, name):
        with open(os.path.join(self.dir, 'calls'), encoding='utf-8') as f:
            return [line.rstrip('\n') for line in f if line.split(' ', 1)[0] == name]

    def configd(self, answer):
        """configctl: Suricata ended by its stop, there after its restart, and answer; a refusal does neither."""
        self.stub('configctl', '[ "%s" = "exit 0" ] || { %s; }\ncase "$*" in\n"ids stop") rm -f "%s/suricata-running" ;;\n'
                               '"ids restart") : > "%s/suricata-running" ;;\nesac' % (answer, answer, self.dir, self.dir))

    def marked(self):
        return os.path.exists(os.path.join(self.dir, 'stopped'))

    def running(self, yes):
        path = os.path.join(self.dir, 'suricata-running')
        if yes:
            open(path, 'w').close()
        elif os.path.exists(path):
            os.remove(path)

    def settings(self, first, *devices):
        """The Intrusion Detection's "<enabled> <mode>", then each device it is given."""
        self.write('settings', '\n'.join((first,) + devices))

    def run_it(self, *what, **env):
        d = self.dir
        with open(IDS_PORTS, encoding='utf-8') as f:
            text = f.read()
        for real, fake in (
                ('PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin',
                 'PATH=%s:/usr/bin:/bin' % self.bin),
                ('LOCK=/var/run/xgs-ids-ports.lock', 'LOCK=%s' % os.path.join(d, 'ids.lock')),
                ('RECOVER_LOCK=/var/run/xgs-recover.lock', 'RECOVER_LOCK=%s' % os.path.join(d, 'recover.lock')),
                ('OVERLAY=/usr/local/etc/suricata/conf.d/xgs-inspector.yaml',
                 'OVERLAY=%s' % os.path.join(d, 'xgs-inspector.yaml')),
                ('STOPPED=/var/run/xgs-ids-stopped', 'STOPPED=%s' % os.path.join(d, 'stopped')),
                ('/usr/local/bin/php', os.path.join(self.bin, 'php')),
                ('/usr/bin/true', 'true')):
            self.assertIn(real, text, 'nothing in ids-ports.sh to stand in for: %s' % real)
            text = text.replace(real, fake)
        path = os.path.join(d, 'ids-ports.sh')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        return subprocess.run(['/bin/sh', path] + list(what), capture_output=True, text=True, errors='replace',
                              timeout=60, env=dict(self.env, **env))

    def restarts(self):
        return [c for c in self.calls('configctl') if c == 'configctl ids restart']

    # #1512: 2,226,795 lines in 108 seconds from a Suricata whose ports a recovery had taken away
    def test_it_is_ended_before_its_ports_go_and_started_again_on_the_new_ones(self):
        self.settings('1 netmap', 'npup8', 'vlan01')
        self.write('xgs-inspector.yaml', 'netmap.900: interface\nnetmap.900.interface: oxips0')
        self.write('interfaces', 'npup1\nnpup8\nvlan01\noxips0')
        done = self.run_it('stop')
        self.assertEqual((done.returncode, done.stdout), (0, 'the Intrusion Detection stopped while the front '
                                                             'ports are away: in Netmap mode on npup8 vlan01 oxips0\n'))
        self.assertEqual(self.calls('configctl'), ['configctl ids stop'])
        self.assertTrue(self.marked())
        done = self.run_it()
        self.assertEqual(done.stdout, 'the Intrusion Detection started again: in Netmap mode on npup8 vlan01 oxips0, '
                                      'whose interfaces were made again\n')
        self.assertEqual(self.restarts(), ['configctl ids restart'])
        self.assertFalse(self.marked())
        # and with Suricata ended by hand after that, it stays so
        self.running(False)
        self.assertEqual(self.run_it().stdout, '')
        self.assertEqual(self.restarts(), ['configctl ids restart'])

    def test_one_that_inspects_another_port_as_well_goes_on(self):
        for devices, named in ((('npup8', 'igc0'), 'igc0'), (('igc0', 'lagg0'), 'igc0'), (('npup8', 'bridge1'), 'bridge1'),
                               (('npup8', 'bridge2'), 'bridge2')):
            with self.subTest(devices=devices):
                self.settings('1 netmap', *devices)
                self.write('interfaces', 'npup8\nigc0\nlagg0\nbridge1\nbridge2')
                self.write('ifconfig-bridge1', 'bridge1: flags=8843<UP>\n\tmember: npup7 flags=143<LEARNING>\n'
                                               '\tmember: igc0 flags=143<LEARNING>')
                self.write('ifconfig-bridge2', 'bridge2: flags=8843<UP>')		# nothing says what it carries
                done = self.run_it('stop')
                self.assertEqual(done.stdout, 'the Intrusion Detection goes on while the front ports are away: it '
                                              'inspects %s as well\n' % named)
                self.assertEqual(self.calls('configctl'), [])
                self.assertFalse(self.marked())

    def test_a_bridge_over_the_front_ports_alone_keeps_nothing_going(self):
        """the LAN as OPNsense has it on these appliances: a bridge of front ports, inspected with the WAN"""
        self.write('ifconfig-bridge0', 'bridge0: flags=8843<UP>\n\tmember: npup8 flags=143<LEARNING>\n'
                                       '\tmember: vlan01 flags=143<LEARNING>')
        self.settings('1 netmap', 'bridge0', 'npup1')
        done = self.run_it('stop')
        self.assertIn('stopped while the front ports are away: in Netmap mode on npup1\n', done.stdout)
        self.assertTrue(self.marked())
        self.assertIn('started again: in Netmap mode on npup1,', self.run_it().stdout)

    def test_what_is_not_restarted_is_not_ended(self):
        for first, devices in (('0 netmap', ('npup8',)), ('1 pcap', ('npup8',)), ('1 divert', ('npup8',)),
                               ('1 netmap', ('igc0',)), ('1 netmap', ('bridge0',)), ('1 netmap', ()), ('', ())):
            with self.subTest(settings=first, devices=devices):
                self.settings(first, *devices)
                done = self.run_it('stop')
                self.assertEqual((done.returncode, done.stdout, self.calls('configctl')), (0, '', []))
                self.assertFalse(self.marked())
        self.settings('1 netmap', 'npup8')
        self.running(False)
        done = self.run_it('stop')
        self.assertEqual((done.stdout, self.calls('configctl'), self.marked()), ('', [], False))

    def test_one_that_does_not_end_is_said_and_restarted_as_ever(self):
        self.configd('exit 1')
        done = self.run_it('stop')
        self.assertEqual(done.stdout, 'the Intrusion Detection was asked to stop while the front ports are away, '
                                      'and still runs\n')
        self.assertFalse(self.marked())
        self.assertEqual(len(self.calls('sleep')), 5)
        self.configd('exit 0')
        self.assertIn('the Intrusion Detection restarted: in Netmap mode on npup8,', self.run_it().stdout)

    def test_its_last_moment_is_not_taken_for_one_that_runs_on(self):
        """An XGS 3300, 2026-12-29: configd had answered, and Suricata was still on its way out."""
        looks = os.path.join(self.dir, 'looks')
        self.stub('pgrep', '[ -f "%s/suricata-running" ] && exit 0\n[ -s "%s" ] || exit 1\nsed -i 1d "%s"'
                  % (self.dir, looks, looks))
        self.write('looks', 'on its way out\non its way out')
        self.assertIn('the Intrusion Detection stopped while', self.run_it('stop').stdout)
        self.assertEqual((self.marked(), len(self.calls('sleep'))), (True, 2))
        self.assertIn('the Intrusion Detection started again:', self.run_it().stdout)

    def test_ended_here_and_changed_meanwhile(self):
        # switched off: it stays off, and nothing remembers it
        self.run_it('stop')
        self.settings('0 netmap', 'npup8')
        self.assertEqual((self.run_it().stdout, self.restarts(), self.marked()), ('', [], False))
        # given another port, or another mode: it was running, so it is started again
        for first, device in (('1 netmap', 'igc0'), ('1 pcap', 'npup8')):
            with self.subTest(settings=first, device=device):
                self.running(True)
                self.settings('1 netmap', 'npup8')
                self.run_it('stop')
                open(os.path.join(self.dir, 'calls'), 'w').close()
                self.settings(first, device)
                self.assertEqual(self.run_it().stdout, 'the Intrusion Detection started again\n')
                self.assertEqual((self.restarts(), self.marked()), (['configctl ids restart'], False))

    def test_a_restart_configd_refuses_is_tried_again_by_the_next(self):
        self.run_it('stop')
        self.configd('exit 1')
        self.assertIn('asked to restart, and configd said it failed', self.run_it().stdout)
        self.assertTrue(self.marked())
        self.configd('exit 0')
        self.assertIn('the Intrusion Detection started again:', self.run_it().stdout)
        self.assertFalse(self.marked())

    def test_nobody_else_ends_it_in_a_recovery(self):
        open(os.path.join(self.dir, 'recover-held'), 'w').close()
        done = self.run_it('stop')
        self.assertEqual((done.stdout, self.calls('configctl'), self.marked()), ('', [], False))
        self.assertIn('stopped while', self.run_it('stop', XGS_RECOVER_LOCKED='1').stdout)

    def test_netmap_on_a_front_port_is_restarted_once(self):
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.restarts(), ['configctl ids restart'])
        self.assertEqual(done.stdout.strip(), 'the Intrusion Detection restarted: in Netmap mode on npup8, '
                                              'whose interfaces were made again')

    def test_suricata_not_running_is_left_alone(self):
        """at boot it starts after the ports are made, and one stopped by hand stays stopped"""
        self.running(False)
        done = self.run_it()
        self.assertEqual((done.returncode, done.stdout), (0, ''))
        self.assertEqual(self.calls('configctl'), [])
        self.assertEqual(self.calls('php'), [])

    def test_off_pcap_divert_and_other_ports_are_left_alone(self):
        for first, devices in (('0 netmap', ('npup8',)), ('1 pcap', ('npup8',)), ('1 divert', ('npup8',)),
                               ('1 netmap', ('igc0',)), ('1 netmap', ('bridge0',)), ('1 netmap', ()),
                               ('', ())):
            with self.subTest(settings=first, devices=devices):
                self.settings(first, *devices)
                done = self.run_it()
                self.assertEqual((done.returncode, done.stdout), (0, ''))
                self.assertEqual(self.restarts(), [])

    def test_a_vlan_or_lagg_over_a_front_port_is_restarted(self):
        for dev in ('vlan01', 'lagg0'):
            with self.subTest(dev=dev):
                open(os.path.join(self.dir, 'calls'), 'w').close()
                self.settings('1 netmap', 'igc0', dev)
                done = self.run_it()
                self.assertEqual(self.restarts(), ['configctl ids restart'])
                self.assertIn('in Netmap mode on %s,' % dev, done.stdout)

    def test_the_inspector_interface_from_the_overlay_counts(self):
        self.settings('1 netmap', 'igc0')
        self.write('xgs-inspector.yaml', 'netmap.900: interface\nnetmap.900.interface: oxips0')
        self.write('interfaces', 'igc0\noxips0')
        done = self.run_it()
        self.assertEqual(self.restarts(), ['configctl ids restart'])
        self.assertIn('on oxips0,', done.stdout)

    def test_not_in_the_middle_of_a_recovery(self):
        """a recovery restarts it itself at its end; while one runs nobody else does"""
        open(os.path.join(self.dir, 'recover-held'), 'w').close()
        done = self.run_it()
        self.assertEqual(self.restarts(), [])
        self.assertIn('a recovery in place runs, and restarts it at its end', done.stdout)
        done = self.run_it(XGS_RECOVER_LOCKED='1')		# the recovery itself asking
        self.assertEqual(self.restarts(), ['configctl ids restart'])

    def test_a_second_caller_at_once_gives_no_second_restart(self):
        self.stub('lockf', 'case "$*" in *ids.lock*) exit 75 ;; esac\nexit 0')	# another run holds it
        done = self.run_it()
        self.assertEqual(done.stdout, '')
        self.assertEqual(self.restarts(), [])

    def test_a_port_still_missing_is_waited_for_and_said(self):
        self.write('interfaces', 'igc0')
        done = self.run_it()
        self.assertEqual(len(self.calls('sleep')), 60)
        self.assertEqual(self.restarts(), ['configctl ids restart'])
        self.assertIn('(still missing after 60 s: npup8)', done.stdout)

    def test_a_restart_configd_refused_is_said(self):
        self.configd('exit 1')
        done = self.run_it()
        self.assertIn('the Intrusion Detection asked to restart, and configd said it failed', done.stdout)

    def test_the_other_reloads_ask_it_too(self):
        """reload.sh before the driver goes and after the interfaces and rules, or as it leaves before that;
        bringup.sh when it made the ports and is not a recovery's"""
        with open(os.path.join(SOURCE, 'contrib', 'npuep', 'reload.sh'), encoding='utf-8') as f:
            reload = f.read()
        self.assertIn('IDS=/usr/local/opnsense/scripts/xgs/ids-ports.sh\n', reload)
        at = [reload.index(what) for what in (
            'AN OUTBOUND IPSEC ASSOCIATION', '\n    ids_again stop\n    trap ids_again EXIT\n', 'kldunload npuep.ko.prev',
            'configctl filter reload', '\ntrap - EXIT\nids_again\n', 'mgmt-link.sh coprocessor 2')]
        self.assertEqual(at, sorted(at))
        with open(os.path.join(SOURCE, 'src', 'opnsense', 'scripts', 'octep', 'bringup.sh'),
                  encoding='utf-8') as f:
            bringup = f.read()
        call = bringup[bringup.rindex('if [ "${HAD:-0}" -eq 0 ]'):]
        self.assertIn('[ -z "${XGS_RECOVER_LOCKED:-}" ]', call)
        self.assertIn('ids-ports.sh', call)


if __name__ == '__main__':
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
