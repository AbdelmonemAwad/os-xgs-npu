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
"""scripts/xgs/stop_record.py away from the appliance: what is armed so that a host that stops leaves a
record, and what that record comes to in time.

  - armed: the debugger's four scripts beside OPNsense's three, which stay as they are; the capture
    buffer; the timer's thirty seconds more, seen at a pat and given back where they are not; the kernel's
    pre-timeout in the unit the kernel reads; once only; and undone where a part of it is refused.
    Nothing where there is no dump device, where ten dumps wait to be dismissed, where the debugger's
    script for it is somebody else's, or where the timer is not the one watchdogd was started for, is
    another driver's, or does not read as a running one. A panic left to somebody else's script, and to the
    full dump of a debug kernel.
  - run: the scripts as ddb runs them, against the clock. With both consoles OPNsense's own is cut off by
    the timer before its dump, as measured on 2026-11-05; with these a panic leaves the whole record within
    seconds, one whose console cannot be held back leaves the short record, a host whose programs stopped
    leaves the record before the timer's end, and one whose clock stopped leaves none. What restarts a host is
    what did before, the timer or, after a panic on the serial port alone, the debugger, and at most thirty
    seconds later: that is what the chipset keeps, and what os-watchdog and os-netreport tell the owner of.
    The timer holds no less at any restart than it did without them, since it may count on in the firmware. A
    host that pats again before the timer alone would have restarted it is never restarted.

The kernel is a stand-in that keeps to FreeBSD 15.1's source: ddb's limits (sys/ddb/db_script.c - eight
scripts, their lengths, three deep), its capture buffer, which a dump empties (db_capture.c), textdumps,
each written where the last one was (db_textdump.c), the timer's times and its two registers
(sys/dev/watchdog/watchdog.c and sys/dev/amdsbwd/amdsbwd.c), watchdog(4)'s ioctls by their numbers and
devinfo(8)'s list of what a device holds (usr.sbin/devinfo/devinfo.c).

    python3 tools/test-stop-record.py
"""
import contextlib
import errno
import importlib.util
import io
import os
import re
import struct
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
XGS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs')

SBT_1S = 1 << 32
# OPNsense 26.7's own, as docs/measurements/panic-record-2026-11-05.md has them
OPNSENSE = {
    'lockinfo': 'show locks; show alllocks; show lockedvnods',
    'kdb.enter.default': 'textdump set; capture on; run lockinfo; show pcpu; bt; ps; alltrace; capture off; '
                         'textdump dump; reset',
    'kdb.enter.witness': 'run lockinfo',
}
DEBUG_KERNEL = 'bt;dump;reset'
# The XGS 136 on the same day: 366 threads, 4,247 lines, about ten and a half minutes on both consoles.
LINE = 10.5 * 60 / 4247
PRINTS = {'bt': 14, 'acttrace': 4 * 16, 'show allpcpu': 4 * 13, 'show pcpu': 12, 'ps': 230, 'alltrace': 3900,
          'show locks': 1, 'show alllocks': 1, 'show lockedvnods': 2}
STOPPING = 2.2              # generic_stop_cpus() for a processor that does not answer
REGISTERS = 0xfed80b00      # where the timer's are on both appliances (docs/octep/appliance-defaults.md)
# devinfo -r: a device's name, what it holds four places further in, each range four more.
DEVICES = '''nexus0
  acpi0
      Interrupt request lines:
          0x9
    pcib0
      pci0
        isab0
          isa0
            %s0
                ACPI I/O memory addresses:
                    0x%x-0x%x
                    0x%x-0x%x
            sc0
                I/O memory addresses:
                    0xa0000-0xbffff
'''


def module():
    spec = importlib.util.spec_from_file_location('stop_record', os.path.join(XGS, 'stop_record.py'))
    out = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(out)
    return out


def ticks(sbt):
    """What the timer's driver has it count down from for a pat with `sbt` (wdog_kern_pat_sbt, amdsbwd_event)."""
    return (1 << ((sbt * 10 ** 9) >> 32).bit_length() - 20) // 1000 if sbt else 0


class Kernel:
    """FreeBSD 15.1, as far as stop_record.py and the scripts it loads ask it."""

    def __init__(self, scripts=None, device='ada0p3', timeout=136, driver='amdsbwd'):
        self.scripts = dict(OPNSENSE if scripts is None else scripts)
        self.sysctls = {'kern.shutdown.dumpdevname': device, 'debug.ddb.capture.bufsize': '49152'}
        self.timeout, self.pretimeout, self.action = timeout * SBT_1S, 0, 4
        self.devices = DEVICES % (driver, REGISTERS, REGISTERS + 3, REGISTERS + 4, REGISTERS + 7)
        self.own = self.count = self.left = ticks(self.timeout)      # the driver's last, COUNT's, what is left
        self.since, self.takes = 0.0, True                           # since the last pat; COUNT can be written
        self.commands = []
        self.symbols = {'cn_mute': 0}
        self.consoles, self.deaf, self.disk = LINE, 0, 0.5           # seconds a line, a processor, a dump
        self.keeps, self.ends = True, True                           # the time it is asked; the timer, a host

    # what userland asks

    def run(self, command):
        self.commands.append(command)
        if command[:2] == ['/sbin/sysctl', '-n']:
            if command[2] == 'debug.ddb.scripting.scripts':
                return ''.join('%s=%s\n' % pair for pair in self.scripts.items())
            value = self.sysctls.get(command[2])
            return None if value is None else value + '\n'
        if command == ['/usr/sbin/devinfo', '-r']:
            return self.devices
        if command[0] == '/sbin/sysctl':
            name, value = command[1].split('=')
            self.sysctls[name] = value
            return '%s: %s\n' % (name, value)
        if command[:2] == ['/sbin/ddb', 'script']:
            name, text = command[2].split('=', 1)
            if (not name or len(name) >= 32 or len(text) >= 128 or any(len(c) >= 120 for c in text.split(';'))
                    or name not in self.scripts and len(self.scripts) >= 8):
                return None
            self.scripts[name] = text
            return ''
        if command[:2] == ['/sbin/ddb', 'unscript']:
            return '' if self.scripts.pop(command[2], None) is not None else None
        raise AssertionError('not asked of an appliance before: %r' % (command,))

    def ioctl(self, _, request, data):
        if request in (0x40085736, 0x40085738):             # WDIOC_GETTIMEOUT, WDIOC_GETPRETIMEOUT
            assert len(data) == 8
            return struct.pack('q', self.timeout if request == 0x40085736 else self.pretimeout)
        if request == 0x80045730:                           # WDIOC_SETPRETIMEOUTACT
            self.action, = struct.unpack('i', data)
            return data
        if request == 0x80085739:                           # WDIOC_SETPRETIMEOUT
            value, = struct.unpack('q', data)
            if value >= self.timeout:
                raise OSError(errno.EINVAL, 'Invalid argument')
            self.pretimeout = value if self.keeps else 0
            return data
        raise OSError(errno.ENOTTY, 'Inappropriate ioctl for device')

    def pat(self, sbt):
        self.loads(ticks(sbt))

    def loads(self, count):
        """The driver writes COUNT where the time is another than its last one, and loads the timer."""
        if count != self.own:
            self.own = self.count = count
        self.left, self.since = self.count, 0.0

    def sleep(self, seconds):
        """Time passes, and watchdogd pats every second of it."""
        self.since += seconds
        if self.since >= 1 and self.timeout:
            self.pat(self.timeout)

    def peek(self, address):
        if address == REGISTERS:
            return 0x01 if self.timeout else 0x00
        assert address == REGISTERS + 4, 'not one of the timer\'s: %#x' % address
        return self.left - int(self.since)

    def poke(self, address, value):
        assert address == REGISTERS + 4, 'nothing but the count is written: %#x' % address
        self.commands.append(['COUNT', value])
        if self.takes:
            self.count = value

    # what happens to the host

    def restarted(self, entry, now, pat):
        """The debugger entered at `now` for `entry`, the last pat at `pat`: (what restarted the host,
        when, the dump it left or None). The count's last second taken as a short one."""
        self.now, self.end, self.captured, self.capturing, self.dump = now, pat + self.count - 1, [], False, None
        self.shown = []                                     # on the consoles, whole lines of it
        self.written = []                                   # when each dump was on the disk
        try:
            for _ in range(16):
                self.prints()
            self.passes(self.deaf)
            for name in ('kdb.enter.' + entry, 'kdb.enter.default'):
                if name in self.scripts:
                    self.script(name, 0)
                    break
            self.passes(10 ** 6)                            # db_command_loop(): somebody's keyboard
        except Restarted as how:
            self.holds = self.count, self.end - self.now    # what the timer loads next, and what it has left
            return str(how), self.now, self.dump

    def passes(self, seconds):
        self.now += seconds
        if self.ends and self.now >= self.end:
            self.now = self.end
            raise Restarted('the timer')

    def prints(self, what=None):
        if not self.symbols.get('cn_mute'):
            self.passes(self.consoles)
            self.shown.append(what)
        if what and self.capturing:
            self.captured.append(what)

    def script(self, name, deep):
        assert deep < 3, 'ddb writes a script this deep past the end of its table'
        for command in self.scripts[name].split(';'):
            command = command.strip()
            self.prints()
            word, _, rest = command.partition(' ')
            if word == 'run' and rest in self.scripts:
                self.script(rest, deep + 1)
            elif word == 'watchdog':
                # to the driver as it is (db_watchdog); a pat's number is made of its time (ticks())
                self.loads((1 << int(rest) - 20) // 1000)
                self.end = self.now + self.count - 1
            elif word == 'write' and rest.split()[0] in self.symbols:
                self.symbols[rest.split()[0]] = int(rest.split()[1])
            elif command in ('capture on', 'capture off'):
                self.capturing = command == 'capture on'
            elif command == 'textdump dump':
                if self.sysctls['kern.shutdown.dumpdevname']:
                    self.passes(self.disk)
                    self.dump, self.captured = self.captured, []
                    self.written.append(self.now)
            elif word == 'reset':
                self.passes(int(rest or 0))                 # db_reset(): its number is read as a decimal one
                raise Restarted('the debugger')
            elif command in PRINTS:
                for _ in range(PRINTS[command]):
                    self.prints(command)
            elif command != 'textdump set':
                self.prints(command)

    def panics(self, after=0.5):
        return self.restarted('panic', after, 0)

    def programs_stop(self, seconds=10 ** 6):
        """No pat for `seconds`, the last one at 0, while the kernel's clock runs."""
        after = (self.timeout - self.pretimeout) / SBT_1S
        if self.pretimeout and self.action == 2 and after <= seconds and after < self.count:
            return self.restarted('watchdog', after, 0)
        return ('the timer', self.count, None) if seconds >= self.count else (None, None, None)

    def clock_stops(self):
        return 'the timer', self.count, None


class Restarted(Exception):
    pass


class Case(unittest.TestCase):

    def setUp(self):
        self.record = module()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.record.DEVICE = os.path.join(self.dir.name, 'fido')
        with open(self.record.DEVICE, 'w', encoding='utf-8'):
            pass
        self.record.CRASH = os.path.join(self.dir.name, 'crash')
        self.on(Kernel())

    def on(self, kernel):
        self.kernel = kernel
        self.record.run = kernel.run
        self.record.fcntl = kernel          # its ioctl()
        self.record.time = kernel           # its sleep()
        self.record.peek, self.record.poke = kernel.peek, kernel.poke
        return kernel

    def asked(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(self.record.main(['stop_record.py'] + list(args)), 0)
        self.err = err.getvalue()
        return out.getvalue().strip()


class Armed(Case):

    def test_everything_is_armed_beside_what_opnsense_loads(self):
        said = self.asked('arm', '136')
        self.assertEqual(said, 'a stop of the host is recorded: 131 s after its programs last ran, or at a panic of '
                               'its kernel, what each processor was doing goes to ada0p3 and the host is restarted')
        self.assertEqual({name: self.kernel.scripts[name] for name in OPNSENSE}, OPNSENSE)
        self.assertEqual(sorted(set(self.kernel.scripts) - set(OPNSENSE)),
                         ['kdb.enter.panic', 'kdb.enter.watchdog', 'stop.brief', 'stop.full'])
        self.assertEqual((self.kernel.pretimeout, self.kernel.action), (5 * SBT_1S, 2))
        self.assertEqual((self.kernel.own, self.kernel.count), (131, 161))
        self.assertEqual(self.kernel.sysctls['debug.ddb.capture.bufsize'], '2097152')
        self.assertEqual(self.asked('status'), said)
        self.assertEqual(self.asked('show'), '{"stops": 131, "panics": true, "device": "ada0p3"}')

    def test_a_second_time_changes_and_says_nothing(self):
        self.asked('arm', '136')
        before = dict(self.kernel.scripts)
        self.kernel.commands.clear()
        self.assertEqual(self.asked('arm', '136'), '')
        self.assertEqual(self.kernel.scripts, before)
        self.assertEqual([c for c in self.kernel.commands if '-n' not in c], [['/usr/sbin/devinfo', '-r'],
                                                                              ['COUNT', 161]])
        # watchdogd started again: the kernel has forgotten the time, not the scripts, and the timer keeps its count
        self.kernel.pretimeout = 0
        self.assertIn('131 s', self.asked('arm', '136'))
        self.assertEqual((self.kernel.pretimeout, self.kernel.count), (5 * SBT_1S, 161))

    def test_armed_again_in_the_second_after_it_was_disarmed(self):
        # until the next pat what is left is counted from the longer time that was just taken back: on the XGS 136 and
        # the XGS 3300, 2026-12-29, that was taken for the time itself, and the timer went on with its own
        self.asked('arm', '136')
        self.asked('disarm')
        self.assertEqual((self.kernel.count, self.kernel.left), (131, 161))
        self.assertIn('131 s', self.asked('arm', '136'))
        self.assertEqual((self.kernel.count, self.kernel.left), (161, 161))
        self.assertEqual(self.asked('show'), '{"stops": 131, "panics": true, "device": "ada0p3"}')

    def test_an_older_release_s_scripts_are_replaced(self):
        self.kernel.scripts.update({'stop.brief': 'bt', 'kdb.enter.panic': 'run stop.brief; reset',
                                    'kdb.enter.watchdog': 'run stop.brief; reset'})
        self.asked('arm', '136')
        self.assertEqual({name: self.kernel.scripts[name] for name, _ in self.record.SCRIPTS}, dict(self.record.SCRIPTS))

    def test_a_larger_capture_buffer_stays(self):
        self.kernel.sysctls['debug.ddb.capture.bufsize'] = '4194304'
        self.asked('arm', '136')
        self.assertEqual(self.kernel.sysctls['debug.ddb.capture.bufsize'], '4194304')

    def nothing(self, kernel, why):
        """Asked to arm `kernel`: it stays as it was, and `why` is said."""
        self.on(kernel)
        before = dict(kernel.scripts), kernel.pretimeout, kernel.sysctls['debug.ddb.capture.bufsize'], kernel.count
        said = self.asked('arm', '136')
        self.assertEqual(said, 'a stop of the host leaves no record: ' + why)
        self.assertEqual((kernel.scripts, kernel.pretimeout, kernel.sysctls['debug.ddb.capture.bufsize'], kernel.count),
                         before)
        self.assertIn('leaves no record', self.asked('status'))
        self.assertIsNone(self.record.state()['stops'])

    def test_nothing_without_a_dump_device(self):
        for device in ('', '/dev/null'):
            self.nothing(Kernel(device=device), 'no device for crash dumps is set')

    def test_nothing_more_where_ten_dumps_wait_to_be_dismissed(self):
        # savecore keeps every dump, as OPNsense calls it: a host that panics in each boot would fill its disk
        crash = self.record.CRASH
        os.mkdir(crash)
        for number in range(10):
            for name in ('info', 'textdump.tar'):
                with open(os.path.join(crash, '%s.%d' % (name, number)), 'w', encoding='utf-8'):
                    pass
            if number == 0:
                os.symlink('info.0', os.path.join(crash, 'info.last'))      # its link to the newest is no dump
            if number == 8:
                self.assertIn('is recorded', self.asked('arm', '136'))
        said = self.asked('arm', '136')
        self.assertEqual(said, 'a stop of the host leaves no record: 10 crash dumps lie in %s, and none is added to '
                               'them from here until they are dismissed (System: Firmware: Reporter)' % crash)
        self.assertEqual((self.kernel.scripts, self.kernel.pretimeout, self.kernel.count), (OPNSENSE, 0, 131))
        self.assertEqual(self.asked('status'), said)
        self.assertEqual(self.asked('show'), '{"stops": null, "panics": false, "device": "ada0p3"}')
        for name in os.listdir(crash):                                      # as OPNsense's page dismisses them
            os.unlink(os.path.join(crash, name))
        self.assertIn('is recorded', self.asked('arm', '136'))
        self.assertEqual(self.kernel.count, 161)

    def test_nothing_over_somebody_else_s_script_for_a_stop(self):
        self.nothing(Kernel(dict(OPNSENSE, **{'kdb.enter.watchdog': 'bt; reset'})),
                     'the debugger has a script of its own for it, loaded by somebody else')

    def test_nothing_where_the_debugger_has_no_room(self):
        full = dict(OPNSENSE, a='bt', b='bt')                # five of eight, and four more are asked for
        self.nothing(Kernel(full), "the kernel's debugger did not take the scripts")

    def test_a_dump_device_taken_away_takes_the_record_away(self):
        self.asked('arm', '136')
        self.kernel.sysctls['kern.shutdown.dumpdevname'] = ''
        self.assertIn('no device for crash dumps', self.asked('arm', '136'))
        self.assertEqual((self.kernel.scripts, self.kernel.pretimeout, self.kernel.count), (OPNSENSE, 0, 131))

    def panics_alone(self, kernel, why, seconds=136):
        """Asked to arm `kernel`: a panic is, a stop is not, and `why` is said."""
        self.on(kernel)
        self.assertEqual(self.asked('arm', str(seconds)), 'a stop of the host leaves no record: %s; a panic of its '
                                                          'kernel does, on ada0p3' % why)
        self.assertEqual((kernel.pretimeout, kernel.count), (0, ticks(kernel.timeout)))
        self.assertEqual(self.asked('show'), '{"stops": null, "panics": true, "device": "ada0p3"}')

    def test_a_timer_that_is_not_the_one_expected_is_not_asked(self):
        self.panics_alone(Kernel(timeout=0), 'the timer is not armed')
        # an update's install finds the watchdogd of the release before
        for seconds in (128, 600):
            self.panics_alone(Kernel(timeout=seconds), 'watchdogd was started with %d s and not with 136, which its next '
                                                       'start changes' % seconds)
        # and no moment before the timer's own end is ever asked for
        self.panics_alone(Kernel(timeout=128), "the timer ends 131 s after a pat, and 128 s of watchdogd's are too few "
                                               "for it", 128)

    def test_a_timer_that_cannot_be_given_the_time_is_left_as_it_is(self):
        other = Kernel(driver='ichwd')
        self.panics_alone(other, 'the time it needs cannot be given to this timer')
        self.assertNotIn('COUNT', [c[0] for c in other.commands])
        absent = Kernel()
        absent.peek = lambda address: 0xffffffff
        self.panics_alone(absent, "the timer's registers do not read as a running timer's")
        self.assertNotIn('COUNT', [c[0] for c in absent.commands])
        fixed = Kernel()
        fixed.takes = False
        self.panics_alone(fixed, 'the timer did not take the time it was given')
        self.assertEqual([c for c in fixed.commands if c[0] == 'COUNT'], [['COUNT', 161], ['COUNT', 131]])
        # one that counts from it at once, and from its own time again at the next pat
        once = Kernel()
        once.poke = lambda address, value: setattr(once, 'left', value)
        self.panics_alone(once, 'the timer did not take the time it was given')
        shut = Kernel()

        def refused(address, value):
            raise OSError(errno.EPERM, 'Operation not permitted')
        shut.poke = refused
        self.panics_alone(shut, "the timer's registers cannot be used (Operation not permitted)")

    def test_a_timer_that_no_longer_takes_the_time_is_not_asked_any_more(self):
        self.asked('arm', '136')
        self.kernel.loads(ticks(128 * SBT_1S) - 1)                      # another time of its driver's between
        self.kernel.loads(ticks(136 * SBT_1S))
        self.kernel.takes = False
        self.assertIn('the timer did not take the time it was given', self.asked('arm', '136'))
        self.assertEqual((self.kernel.pretimeout, self.kernel.action, self.kernel.count), (0, 4, 131))
        self.assertEqual(self.asked('show'), '{"stops": null, "panics": true, "device": "ada0p3"}')

    def test_a_time_the_kernel_does_not_keep_is_taken_away(self):
        self.kernel.keeps = False
        self.assertIn('the kernel did not keep the time it was given', self.asked('arm', '136'))
        self.assertEqual((self.kernel.pretimeout, self.kernel.action, self.kernel.count), (0, 4, 131))

    def test_the_registers_are_read_and_written_as_one_word_each(self):
        fresh = module()
        fresh.MEM = os.path.join(self.dir.name, 'mem')
        with open(fresh.MEM, 'wb') as handle:
            handle.write(bytes(range(16)))
        self.assertEqual(fresh.peek(4), 0x07060504)
        fresh.poke(8, 140)
        with open(fresh.MEM, 'rb') as handle:
            self.assertEqual(handle.read(), bytes(range(8)) + b'\x8c\0\0\0' + bytes(range(12, 16)))

    def test_no_watchdog_device(self):
        os.unlink(self.record.DEVICE)
        self.assertIn('the kernel takes no time from here (No such file or directory)', self.asked('arm', '136'))

    def test_a_panic_is_left_to_somebody_else_s_script(self):
        theirs = 'textdump set; capture on; bt; textdump dump; reset'
        self.on(Kernel(dict(OPNSENSE, **{'kdb.enter.panic': theirs})))
        said = self.asked('arm', '136')
        self.assertTrue(said.endswith("; a panic is left to the debugger's other script"), said)
        self.assertEqual(self.kernel.scripts['kdb.enter.panic'], theirs)
        self.assertEqual(self.asked('show'), '{"stops": 131, "panics": false, "device": "ada0p3"}')
        self.asked('disarm')
        self.assertEqual(self.kernel.scripts['kdb.enter.panic'], theirs)

    def test_a_debug_kernel_keeps_its_full_dump(self):
        self.on(Kernel(dict(OPNSENSE, **{'kdb.enter.default': DEBUG_KERNEL})))
        self.kernel.scripts['kdb.enter.panic'] = self.record.ENTER      # from before it was installed
        self.asked('arm', '136')
        self.assertNotIn('kdb.enter.panic', self.kernel.scripts)
        self.assertIn('kdb.enter.watchdog', self.kernel.scripts)

    def test_disarmed_leaves_the_debugger_as_it_was(self):
        self.asked('arm', '136')
        self.asked('disarm')
        self.assertEqual((self.kernel.scripts, self.kernel.pretimeout, self.kernel.action), (OPNSENSE, 0, 4))
        self.assertEqual(self.kernel.count, 131)                        # the timer's own time again
        self.assertEqual(self.asked('status'), 'a stop of the host leaves no record: none is armed')
        self.kernel.commands.clear()
        self.asked('disarm')                                            # and once more
        self.assertEqual(self.kernel.scripts, OPNSENSE)
        self.assertNotIn('COUNT', [c[0] for c in self.kernel.commands])

    def test_disarmed_leaves_somebody_else_s_time(self):
        self.on(Kernel(dict(OPNSENSE, **{'kdb.enter.watchdog': 'bt; reset'})))
        self.kernel.pretimeout, self.kernel.action = 60 * SBT_1S, 1
        self.asked('disarm')
        self.assertEqual((self.kernel.pretimeout, self.kernel.action), (60 * SBT_1S, 1))

    def test_a_wrong_call_changes_nothing(self):
        for args in ((), ('arm',), ('arm', '0'), ('arm', '-5'), ('arm', '12 8'), ('arm', '136', 'x'), ('go',)):
            self.assertEqual(self.asked(*args), '')
            self.assertIn('usage: stop_record.py', self.err)
        self.assertEqual((self.kernel.scripts, self.kernel.pretimeout), (OPNSENSE, 0))


class Time(Case):

    def setUp(self):
        super().setUp()
        with open(os.path.join(XGS, 'watchdog.sh'), encoding='utf-8') as handle:
            self.timeout = int(re.search(r'^TIMEOUT=(\d+)$', handle.read(), re.M).group(1))
        self.on(Kernel(timeout=self.timeout))

    def arm(self):
        self.asked('arm', str(self.timeout))

    def test_a_panic_as_opnsense_has_it_is_cut_off_before_its_dump(self):
        # as measured on 2026-11-05: no dump with both consoles, one with a timer of 600 s or the serial alone
        self.assertEqual(self.kernel.panics(), ('the timer', 130, None))
        long = self.on(Kernel(timeout=600)).panics()
        self.assertEqual((long[0], 'alltrace' in long[2]), ('the debugger', True))
        self.assertGreater(long[1], 600)
        self.on(Kernel(timeout=128)).consoles = LINE / 100
        self.assertEqual(self.kernel.panics()[0], 'the debugger')

    def test_a_panic_leaves_the_whole_record_within_seconds(self):
        self.arm()
        dump = self.kernel.panics()[2]
        self.assertLess(self.kernel.written[-1], 8)
        # the thread that panicked first: the report's signature is read from the top (reporter.py)
        self.assertEqual(dump[0], 'bt')
        for command in ('acttrace', 'show allpcpu', 'show lockedvnods', 'ps', 'alltrace'):
            self.assertEqual(dump.count(command), PRINTS[command], command)
        # and then on the consoles, as OPNsense's own prints it there
        self.assertEqual((self.kernel.symbols['cn_mute'], self.kernel.shown.count('ps')), (0, PRINTS['ps']))
        self.assertIn('alltrace', self.kernel.shown)

    def test_what_restarts_a_host_is_what_restarted_it_and_half_a_minute_later_at_most(self):
        # what the chipset keeps of a restart: with `reset` it is a reboot's, and no alert of os-netreport's comes
        for lines in (LINE, LINE / 34, LINE / 100):         # both consoles, the serial port alone, a faster one
            for end in ('panics', 'programs_stop'):
                with self.subTest(lines=lines, end=end):
                    before = self.on(Kernel(timeout=128))
                    before.consoles = lines
                    was, then, _ = getattr(before, end)()
                    self.on(Kernel(timeout=self.timeout)).consoles = lines
                    self.arm()
                    how, when, dump = getattr(self.kernel, end)()
                    self.assertEqual((how, dump.count('alltrace')), (was, PRINTS['alltrace']))
                    self.assertLessEqual(when, then + 30)

    def test_the_timer_never_holds_less_at_a_restart_than_before(self):
        # it may count on after the restart it causes, in the firmware and until its driver stops it
        for lines in (LINE, LINE / 34, LINE / 100):
            for disk in (0.5, 5, 10 ** 6):
                for end in ('panics', 'programs_stop'):
                    with self.subTest(lines=lines, disk=disk, end=end):
                        before = Kernel(timeout=128)
                        self.on(Kernel(timeout=self.timeout))
                        self.arm()
                        for kernel in (before, self.kernel):
                            kernel.consoles, kernel.disk = lines, disk
                        how = getattr(self.kernel, end)()[0]
                        self.assertGreaterEqual(self.kernel.holds[0], before.count)
                        if how == 'the debugger':           # the count it has not come to the end of
                            self.assertEqual(before.panics()[0], how)
                            self.assertGreaterEqual(self.kernel.holds[1], before.holds[1])

    def test_the_thread_that_panicked_is_on_the_consoles_though_the_disk_does_not_answer(self):
        self.arm()
        self.kernel.disk = 1000
        how, _, dump = self.kernel.panics()
        self.assertEqual((how, dump, self.kernel.shown.count('bt')), ('the timer', None, PRINTS['bt']))

    def test_a_timer_that_does_not_end_the_host_leaves_it_to_the_debugger(self):
        for end in ('panics', 'programs_stop'):
            with self.subTest(end=end):
                self.on(Kernel(timeout=self.timeout))
                self.arm()
                self.kernel.ends = False
                how, _, dump = getattr(self.kernel, end)()
                self.assertEqual((how, dump.count('alltrace')), ('the debugger', PRINTS['alltrace']))

    def test_a_console_that_cannot_be_held_back_costs_the_long_part_only(self):
        for end in ('panics', 'programs_stop'):
            with self.subTest(end=end):
                self.on(Kernel(timeout=self.timeout))
                self.arm()
                self.kernel.symbols.clear()
                self.kernel.deaf = STOPPING
                how, _, dump = getattr(self.kernel, end)()
                self.assertEqual((how, sorted(set(dump))), ('the timer', ['acttrace', 'bt', 'show allpcpu']))

    def test_a_panic_in_a_host_long_silent_has_its_time_too(self):
        self.arm()
        self.kernel.deaf = STOPPING
        how, _, dump = self.kernel.panics(after=130)
        self.assertEqual((how, dump.count('alltrace')), ('the timer', PRINTS['alltrace']))

    def test_a_disk_that_does_not_answer_keeps_the_host_down_half_a_minute_longer_at_most(self):
        for end in ('panics', 'programs_stop'):
            with self.subTest(end=end):
                self.on(Kernel(timeout=self.timeout))
                self.arm()
                self.kernel.disk, self.kernel.deaf = 10 ** 6, STOPPING
                how, when, dump = getattr(self.kernel, end)()
                self.assertEqual((how, dump), ('the timer', None))
                self.assertLessEqual(when, 131 + 30)

    def test_a_stop_of_the_programs_is_recorded_before_the_timer_ends(self):
        self.arm()
        self.kernel.deaf = STOPPING
        how, _, dump = self.kernel.programs_stop()
        self.assertEqual(how, 'the timer')
        self.assertLess(self.kernel.written[-1], 131 + 10)
        self.assertEqual((dump[0], 'acttrace' in dump, 'ps' in dump), ('bt', True, True))

    def test_the_dumps_have_twenty_seconds_before_the_timer_s_end_at_worst(self):
        # the count's last second may be a short one, and the kernel's call a second late on an idle processor;
        # and the slowest start: both consoles, and a processor that does not answer
        self.assertGreaterEqual(self.record.ROOM - 2 - ((16 + 3 + PRINTS['bt']) * LINE + STOPPING), 20)

    def test_no_host_is_restarted_that_the_timer_alone_lets_be(self):
        # by the timer alone, as it was with 128 s and is with watchdogd's of today
        alone = {}
        for silence in (2, 30, 60, 120, 123, 126, 129, 130, 130.9, 131, 200):
            alone[silence] = self.kernel.programs_stop(silence)[0]
            self.assertEqual(Kernel(timeout=128).programs_stop(silence)[0], alone[silence], silence)
        self.assertEqual([silence for silence, how in alone.items() if how], [131, 200])
        for silence, how in alone.items():
            with self.subTest(silence=silence):
                self.on(Kernel(timeout=self.timeout))
                self.arm()
                now, _, dump = self.kernel.programs_stop(silence)
                self.assertEqual((now, dump is not None), (how, how is not None))

    def test_the_setting_s_two_minutes_hold(self):
        with open(os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'controllers', 'OPNsense', 'XGS', 'forms',
                               'general.xml'), encoding='utf-8') as handle:
            self.assertIn('If the host stops working for more than two minutes', handle.read())
        self.assertGreater(self.record.ends(self.timeout), 120)

    def test_a_stop_of_the_kernel_s_clock_is_the_timer_s_thirty_seconds_later(self):
        self.assertEqual(self.kernel.clock_stops(), ('the timer', 131, None))
        self.arm()
        self.assertEqual(self.kernel.clock_stops(), ('the timer', 161, None))


if __name__ == '__main__':
    unittest.main(verbosity=1)
