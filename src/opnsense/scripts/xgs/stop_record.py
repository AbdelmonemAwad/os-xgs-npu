#!/usr/local/bin/python3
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
What the kernel writes down of a host that stops, before the hardware watchdog restarts it.

    stop_record.py arm <seconds>   once watchdogd runs with -t <seconds>: the record armed, and one
                                   line saying so - or why it is not, or nothing where it was already
    stop_record.py disarm          taken away again: the setting switched off, or the plugin removed
    stop_record.py status          one line: what is recorded of a stop, or why nothing is
    stop_record.py show            the same as JSON, for the problem reporter

WHY. The XGS 136's host stopped three times (#988, #1005, #1297), its watchdog restarted it, and
nothing was left to say why. A panic ends the same way there: OPNsense's debugger script prints every
thread on the serial port and on the VGA console, which took the XGS 136 about ten and a half minutes,
and the timer restarts the host 131 s after its last pat, before the script reaches its dump. With
those two consoles, as these appliances have them, a panic left no dump while the timer was armed
(docs/measurements/panic-record-2026-11-05.md).

HOW. Four scripts of the kernel's own debugger, ddb(4), and the kernel's own pre-timeout, watchdog(4).
Nothing of it runs on a host that runs.

  - A PANIC runs kdb.enter.panic, which ddb looks for before OPNsense's kdb.enter.default. It prints
    the thread that panicked on the consoles, holds them back (cn_mute: what ddb prints is still taken into
    its capture buffer, but no longer waits for the VGA console), and writes a textdump twice at the same
    place: a short one at once - that thread, what each processor ran, the processors - and over it the whole,
    which is the same again and all that OPNsense's script lists. Whatever keeps the debugger from writing
    the long one, the short one is on the disk, and the timer restarts the host; and with a disk that does not
    answer, the serial port has the thread.
  - A STOP OF THE PROGRAMS, the kernel's clock still running, is told by the pats: watchdogd, at the
    highest real-time priority and with its memory locked, pats the timer once a second, and one pat is
    enough to start the count again. Without any for as long as the timer waits, 131 s, the kernel enters
    the debugger by kdb.enter.watchdog, the same script.
  - A STOP OF THE KERNEL'S CLOCK leaves nothing: neither can run. The timer restarts the host, and the
    next report says that a record was armed and none was written (scripts/xgs/reporter.py).

NO SOONER THAN THE TIMER. A debugger's script cannot let the host go on: once it runs, the host is restarted.
The kernel is therefore asked at the very second the timer would have restarted the host by itself, and a
host whose programs run again before that lives, as it did. The record needs ROOM seconds more of the
timer: its count register is given them, which the timer's driver writes when watchdogd's time changes and
at no pat between (amdsbwd). Each restart by the timer comes that much later.

AND BY THE TIMER. With the record written the script prints on the consoles, as OPNsense's does, until the timer
ends the host. The chipset then has the restart down as its watchdog's (reset_reason.py), as it had before
there was a record: the Overview says so, and os-watchdog and os-netreport tell the owner. A restart by the
debugger's `reset` reads as any reboot does. It is left at the end for a timer that does not come first, and
for a panic on the serial port alone, which is printed before the timer's end, as it was with OPNsense's.

THE SCRIPTS LEAVE THE TIMER ALONE. What its registers hold may outlive the restart it causes, until its
driver stops it some two minutes later. With a few seconds in them it could restart the machine in
its firmware, again and again: so at no moment do they hold less than they did before there was a record.

The pre-timeout is set through the ioctl here and not by watchdogd's --pretimeout: on FreeBSD 15.1 that
passes whole seconds where the kernel reads an sbintime_t, and never fires. It is the kernel's until the
timer is disarmed, so watchdog.sh calls this each time watchdogd is started.

WHERE NOTHING IS ARMED. Without a dump device there is nowhere to write: OPNsense's script and the timer
stay as they are. So they do where ten dumps lie in /var/crash: OPNsense keeps each one there until the owner
dismisses it, and a host that panics in every boot would fill its disk. A kdb.enter.watchdog that somebody
else loaded stays, and theirs is the record then. A kdb.enter.panic of somebody else's stays too, and so does
what OPNsense loads for a debug kernel, which writes a full dump and no textdump: a panic is left to those,
and only the stop is armed. With a timer whose count cannot be set from here, or that did not take what it
was given, only the panic is.

Never fails its caller.
"""

import fcntl
import json
import os
import re
import struct
import subprocess
import sys
import time

DEVICE = '/dev/fido'        # watchdog(4)
DDB = '/sbin/ddb'
SYSCTL = '/sbin/sysctl'
DEVINFO = '/usr/sbin/devinfo'
MEM = '/dev/mem'

# ddb's own limits: eight scripts, OPNsense's three among them; under 128 characters each; and at most
# three deep - kdb.enter.*, stop.full, lockinfo - as a fourth is written past the end of its table.
# `reset 60` waits sixty seconds first, longer than the timer has left by then: a host that stopped is
# restarted by the debugger only where the timer does not come.
ENTER = 'bt; write cn_mute 1; run stop.brief; run stop.full; write cn_mute 0; ps; alltrace; reset'
SCRIPTS = (
    ('stop.brief', 'capture on; bt; acttrace; show allpcpu; textdump dump'),
    ('stop.full', 'capture on; bt; acttrace; show allpcpu; run lockinfo; ps; alltrace; textdump dump'),
    ('kdb.enter.watchdog', ENTER + ' 60'),
    ('kdb.enter.panic', ENTER),
)
OURS = 'run stop.brief'     # in a kdb.enter script this loaded, of this release or of another

# ddb keeps the first 48 KiB of what it prints and drops the rest: 22 of the first XGS 3300's threads.
# With 2 MiB all 366 of the XGS 136's were there.
CAPTURE = 2 << 20

# How much longer than before the timer has to run, for the record of a stop. At the pace the XGS 136
# printed on both its consoles, 4,247 lines in ten and a half minutes, the thirty or so before they are held
# back take five seconds; for a processor that does not stop when told to, the kernel waits 100,000,000 turns
# of a loop, some two seconds more; its call may come a second late, where the processor it is for was idle
# and wakes once a second; and the count's last second may be a short one. Twenty are left for the dumps.
ROOM = 30

# The timer's two registers, by its driver (sys/dev/amdsbwd/amdsbwd.c). A pat has the timer count down from
# what was last written to COUNT, in seconds; a read of COUNT is what is left.
CONTROL, COUNT = 0, 4
RUNS = 1                    # in CONTROL

NO_DEVICE = 'no device for crash dumps is set'
CRASH = '/var/crash'        # where savecore saves a dump at the next boot, an info.N beside each
DUMPS = 10                  # of them at most, as many as FreeBSD's own rc keeps
SBT_1S = 1 << 32            # a second as the kernel's sbintime_t
IOC_OUT, IOC_IN = 0x40000000, 0x80000000


def ioc(direction, number, size):
    """_IOR or _IOW of the group 'W', as sys/ioccom.h makes them."""
    return direction | (size & 0x1fff) << 16 | ord('W') << 8 | number


GET_TIMEOUT = ioc(IOC_OUT, 54, 8)
GET_PRETIMEOUT = ioc(IOC_OUT, 56, 8)
SET_PRETIMEOUT = ioc(IOC_IN, 57, 8)
SET_ACTION = ioc(IOC_IN, 48, 4)
ACTION_DEBUGGER, ACTION_LOG = 2, 4      # the second is what the kernel starts with


def run(command):
    """The command's output, or None where it failed or could not be run."""
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode('utf-8', 'replace') if done.returncode == 0 else None


def sysctl(name):
    return (run([SYSCTL, '-n', name]) or '').strip()


def dump_device():
    """The device a crash dump goes to, the first where there are more, or '' where none is set."""
    device = sysctl('kern.shutdown.dumpdevname').split(',')[0].strip()
    return '' if os.path.basename(device) == 'null' else device


def dumps():
    """How many saved dumps nobody has dismissed yet."""
    try:
        return sum(1 for name in os.listdir(CRASH) if re.fullmatch(r'info\.\d+', name))
    except OSError:
        return 0


def none_wanted():
    """Why nothing at all is to be armed on this host as it is, or ''."""
    if not dump_device():
        return NO_DEVICE
    saved = dumps()
    return '' if saved < DUMPS else (
        '%d crash dumps lie in %s, and none is added to them from here until they are dismissed (System: Firmware: '
        'Reporter)' % (saved, CRASH))


def loaded():
    """The debugger's scripts as they are now: {name: text}."""
    out = {}
    for line in (run([SYSCTL, '-n', 'debug.ddb.scripting.scripts']) or '').splitlines():
        name, found, text = line.partition('=')
        if found:
            out[name] = text
    return out


def ours(name, scripts):
    """Whether the script of that name is this one's: stop.* by its name, kdb.enter.* by what it runs."""
    return name in scripts and (name.startswith('stop.') or OURS in scripts[name])


def ends(seconds):
    """How long after a pat the timer ends by its driver, where watchdogd asks for `seconds`. The driver is
    given the next power of two of nanoseconds, takes 2^20 of them for a millisecond and counts whole
    seconds (amdsbwd): 131 for 128, and for 136."""
    return (1 << (seconds * 10 ** 9).bit_length() - 20) // 1000


def registers():
    """Where the timer's registers are, as its driver holds them, or None."""
    held = re.findall(r'^ *amdsbwd0\n +.*memory addresses:\n +(0x[0-9a-f]+)-', run([DEVINFO, '-r']) or '', re.M)
    return int(held[0], 16) if held else None


def peek(address):
    fd = os.open(MEM, os.O_RDONLY)
    try:
        return int.from_bytes(os.pread(fd, 4, address), 'little')
    finally:
        os.close(fd)


def poke(address, value):
    fd = os.open(MEM, os.O_RDWR)
    try:
        os.pwrite(fd, value.to_bytes(4, 'little'), address)
    finally:
        os.close(fd)


def lengthen(seconds):
    """The timer given ROOM seconds more than its driver gives it, for watchdogd's `seconds`: None where it
    has them, or why not. It is looked at after the next pat, a second away, which starts the count again:
    more is left then than the driver's own time. Before that pat it says nothing: in the second after the
    time was given back (shorten) more is still left, so the time is written every time. A timer that does
    not show it gets its own back."""
    own, longer = ends(seconds), ends(seconds) + ROOM
    at = registers()
    if at is None:
        return 'the time it needs cannot be given to this timer'
    try:
        if not peek(at + CONTROL) & RUNS or not 0 < peek(at + COUNT) <= longer:
            return 'the timer\'s registers do not read as a running timer\'s'
        poke(at + COUNT, longer)
        for wait in (1.2, 0.5, 0.5, 0.5):
            time.sleep(wait)
            if own < peek(at + COUNT) <= longer:
                return None
        poke(at + COUNT, own)
    except OSError as error:
        return 'the timer\'s registers cannot be used (%s)' % error.strerror
    return 'the timer did not take the time it was given'


def shorten(seconds):
    """The timer's own time given back, where it has more than its driver gives it."""
    at = registers() if seconds else None
    try:
        if at is not None and ends(seconds) < peek(at + COUNT) <= ends(seconds) + ROOM:
            poke(at + COUNT, ends(seconds))
    except OSError:
        pass


class Timer:
    """watchdog(4), as much of it as is asked for here. Its times are sbintime_t."""

    def __enter__(self):
        self.fd = os.open(DEVICE, os.O_RDWR)
        return self

    def __exit__(self, *_):
        os.close(self.fd)

    def get(self, request):
        return struct.unpack('q', fcntl.ioctl(self.fd, request, bytes(8)))[0]

    def ask(self, before, action):
        """What the kernel does `before` the timer's end, counted again from every pat; 0, nothing."""
        fcntl.ioctl(self.fd, SET_ACTION, struct.pack('i', action))
        fcntl.ioctl(self.fd, SET_PRETIMEOUT, struct.pack('q', before))


def set_pretimeout(seconds):
    """The kernel told to enter the debugger ends(seconds) after the last pat: True where that is new,
    False where it was so already, or why it is not. The timer has to be the one watchdogd armed, with a
    time the kernel takes that moment in, and to run on after it; and what the kernel holds is read back:
    one that is not what was asked is taken away again."""
    want = (seconds - ends(seconds)) * SBT_1S
    if want <= 0:
        return 'the timer ends %d s after a pat, and %d s of watchdogd\'s are too few for it' % (ends(seconds), seconds)
    try:
        with Timer() as timer:
            timeout = timer.get(GET_TIMEOUT)
            if not timeout:
                return 'the timer is not armed'
            if timeout != seconds * SBT_1S:
                return 'watchdogd was started with %d s and not with %d, which its next start changes' % (
                    timeout // SBT_1S, seconds)
            why = lengthen(seconds)
            if not why:
                before = timer.get(GET_PRETIMEOUT)
                timer.ask(want, ACTION_DEBUGGER)
                if timer.get(GET_PRETIMEOUT) == want:
                    return before != want
                timer.ask(0, ACTION_LOG)
                why = 'the kernel did not keep the time it was given'
    except (OSError, struct.error) as error:
        why = 'the kernel takes no time from here (%s)' % (getattr(error, 'strerror', None) or error)
    unset_pretimeout()
    return why


def unset_pretimeout():
    """The kernel no longer asked, and the timer its own time again. A timer disarmed has forgotten the first
    and refuses 0."""
    try:
        with Timer() as timer:
            if timer.get(GET_PRETIMEOUT):
                timer.ask(0, ACTION_LOG)
            shorten(timer.get(GET_TIMEOUT) // SBT_1S)
    except (OSError, struct.error):
        pass


def unload():
    """This one's scripts taken out, what enters the debugger first: none is left that runs a missing one."""
    scripts = loaded()
    for name, _ in reversed(SCRIPTS):
        if ours(name, scripts):
            run([DDB, 'unscript', name])


def load(panics):
    """The scripts put in the debugger, the two that others run first; kdb.enter.panic only where
    `panics`. True where one was new, False where all were there, or why they are not."""
    before = loaded()
    wanted = {name: text for name, text in SCRIPTS if panics or name != 'kdb.enter.panic'}
    if not panics and ours('kdb.enter.panic', before):
        run([DDB, 'unscript', 'kdb.enter.panic'])
    for name, text in wanted.items():
        if before.get(name) != text:
            run([DDB, 'script', '%s=%s' % (name, text)])
    now = loaded()
    if any(now.get(name) != text for name, text in wanted.items()):
        unload()
        return 'the kernel\'s debugger did not take the scripts'
    return any(before.get(name) != text for name, text in wanted.items())


def leave_panics(scripts):
    """Whether a panic is another script's: a kdb.enter.panic this did not load, or an OPNsense one that
    writes no textdump, as with a debug kernel."""
    if 'kdb.enter.panic' in scripts and not ours('kdb.enter.panic', scripts):
        return True
    default = scripts.get('kdb.enter.default')
    return default is not None and 'textdump' not in default


def arm(seconds):
    """The record armed: (whether anything is new, what to say)."""
    scripts = loaded()
    if none_wanted():
        disarm()
        return True, describe()
    if 'kdb.enter.watchdog' in scripts and not ours('kdb.enter.watchdog', scripts):
        return True, describe(why='the debugger has a script of its own for it, loaded by somebody else')
    new = load(not leave_panics(scripts))
    if isinstance(new, str):
        unset_pretimeout()
        return True, describe(why=new)
    size = sysctl('debug.ddb.capture.bufsize')
    if size.isdigit() and int(size) < CAPTURE:
        run([SYSCTL, 'debug.ddb.capture.bufsize=%d' % CAPTURE])
    fresh = set_pretimeout(seconds)
    if isinstance(fresh, str):
        return True, describe(why=fresh)
    return new or fresh, describe()


def disarm():
    # with a kdb.enter.watchdog of somebody else's, the time is theirs too
    if ours('kdb.enter.watchdog', loaded()):
        unset_pretimeout()
    unload()


def state():
    """What is armed now, as the kernel has it: `stops`, after how many seconds without a pat, or None;
    `panics`, whether a panic is written the short way too; `device`, where to."""
    scripts = loaded()
    device = dump_device()
    stops = None
    if device and ours('kdb.enter.watchdog', scripts):
        try:
            with Timer() as timer:
                before = timer.get(GET_PRETIMEOUT)
                if before:
                    stops = (timer.get(GET_TIMEOUT) - before) // SBT_1S
        except (OSError, struct.error):
            pass
    return {'stops': stops, 'panics': bool(device) and ours('kdb.enter.panic', scripts), 'device': device}


def describe(why=None):
    now = state()
    if now['stops'] is None:
        return 'a stop of the host leaves no record: %s%s' % (
            why or none_wanted() or 'none is armed',
            '; a panic of its kernel does, on %s' % now['device'] if now['panics'] else '')
    return 'a stop of the host is recorded: %d s after its programs last ran%s, what each processor was doing ' \
           'goes to %s and the host is restarted%s' % (
               now['stops'], ', or at a panic of its kernel' if now['panics'] else '', now['device'],
               '' if now['panics'] else '; a panic is left to the debugger\'s other script')


def main(argv):
    command = argv[1] if len(argv) > 1 else ''
    if command == 'arm' and len(argv) == 3 and re.fullmatch(r'[1-9]\d{0,3}', argv[2]):
        new, said = arm(int(argv[2]))
        if new:
            print(said)
    elif command == 'disarm':
        disarm()
    elif command == 'status':
        print(describe())
    elif command == 'show':
        print(json.dumps(state()))
    else:
        print('usage: stop_record.py arm <seconds>|disarm|status|show', file=sys.stderr)
        print('stop_record.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
