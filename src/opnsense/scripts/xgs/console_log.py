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
Everything the coprocessor prints on its console, kept in a file on the host - so a coprocessor that
resets or fails leaves its last words where they can be read (discovery 27, #454).
    console_log.py start     start the logger, detached
    console_log.py stop      stop it
    console_log.py status    one line: logging, or why not
    console_log.py run       the logger itself, what start runs under daemon(8)
    console_log.py keep <file> <who>
                             what a caller read on the console while it held it, put in LOG
                             with a line saying so
WHY. The vendor's board package has xgs-npu-serial-logger.sh for this, "to catch NPU crashes". The
console says nothing while nothing happens - a minute of it read 0 bytes on the XGS 3300 and the XGS
136 - and when the XGS 3300's coprocessor was reset by its own watchdog it began printing its boot
stub, and the host froze tens of milliseconds later (#768): only what was on the disk by then was left
(docs/measurements/console-logger-2026-10-25.md). So every read is written at once, with O_SYNC: a
shell pipeline into dd did not do that - dd waits for a whole block - and kept nothing of a reset.
HOW. It only reads the console's device, the host's UART at I/O port 0x3e8 as console-dev.sh finds it
(console_dev). A byte written there is a keystroke for the coprocessor's boot firmware, whose
menus and countdown take one (npu-run.sh, #559), so nothing here writes to it. It holds the port under
npu-run.sh's console lock (LOCK, flock - lockf(1)'s kind), and gives both up within half a second of
a caller that needs the console - npu-run.sh when the management link does not answer, switch-jumbo.sh
at boot - leaving PAUSE; it takes them again once PAUSE is gone, or older than PAUSE_MAX seconds
(a caller that died). LOG is moved to LOG.1 when it grows past MAX bytes.
WHAT A CALLER READ is kept too (keep): the coprocessor goes on printing while a caller holds its
console, and a caller that threw its read away with its temporary file threw that away with it - on
2026-10-31 the first XGS 3300's coprocessor printed one line of a kernel oops and nothing after it,
while the watchdog feeder's npu-run.sh took the console every twenty seconds (#819). Of a session, that
is what the coprocessor printed by itself: not the sign-in, what was typed and what answered it (own).
Never fails the caller: a host with no console port reports so and exits 0 - but keep exits 1 when
what it was given could not be written, for feeder.py to read its crash records again.
"""
import errno
import fcntl
import os
import re
import select
import signal
import subprocess
import sys
import termios
import time
import tty

CONSOLE_DEV = '/usr/local/opnsense/scripts/xgs/console-dev.sh'
FALLBACK = '/dev/cuau2'
LOCK = '/var/run/xgs-npu-console.lock'
PAUSE = '/var/run/xgs-console-log.pause'
PIDFILE = '/var/run/xgs-console-log.pid'
LOG = '/var/log/xgs/npu-console.log'
PAUSE_MAX = 300
MAX = 1048576
SESSIONS = ('npu-run.sh', 'switch-jumbo.sh')  # what these read is a shell's session (own)

# What tells a terminal something and prints nothing - colours, the cursor, the shell's bracketed paste - and
# the NUL bytes of a port that is opened: the page showed them as text, "[?2004h" before every prompt.
ESCAPE = re.compile(rb'\x1b(?:\[[0-?]*[ -/]*[@-~]|[()][0-9A-Za-z]|[=>78DEHM])|\x00')
TORN = re.compile(rb'\x1b(?:\[[0-?]*[ -/]*|[()])?$')  # one that the next read goes on with
TORN_MAX = 16  # longer than any: text after all

# A session of SESSIONS, as it is read: the sign-in, the command's echo, its answer between two markers.
BEGIN, END = re.compile(rb'^---(?:NPU|SW)BEGIN---'), re.compile(rb'^---(?:NPU|SW)END---')
TYPED = re.compile(rb'---(?:NPU|SW)""BEGIN---')
PROMPT = re.compile(rb'^[\w.@:~/-]{0,64}[#$](?: |$)')
TALK = re.compile(rb'^(?:\S{0,64} )?login:(?: |$)|^Password: ?$|^Login (?:incorrect|timed out)|^Last login: |'
                  rb'^Welcome to |^logout$|^> |^---(?:NPU|SW)(?:BEGIN|END)---|' + PROMPT.pattern)
# What the coprocessor's kernel and its fast path print begins with their clock.
CLOCK = re.compile(rb'\[ *\d+\.\d{3,}\]')


def console_dev():
    """The coprocessor's console as console-dev.sh finds it among the kernel's devices, by its address -
    the host's UART at I/O port 0x3e8: /dev/cuau2 on the XGS 136 r1 and the XGS 3300, another unit where
    the chipset's own UARTs are numbered first and /dev/cuau2, which this read before, is one of them (an
    XGS 107, the XGS 136 r2 of #601). FALLBACK when it cannot say. None where it exits 2 - no UART at
    0x3e8, and /dev/cuau2 only for want of one - which is then not read, as npu-run.sh refuses it.
    Asked at each hold of the port, as npu-run.sh asks at each session: nothing is kept."""
    try:
        done = subprocess.run(['/bin/sh', CONSOLE_DEV], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, errors='replace', timeout=10)
        out, rc = done.stdout.split(), done.returncode
    except (OSError, subprocess.SubprocessError):
        out, rc = [], 1
    if rc == 2:
        return None
    return out[0] if out and out[0].startswith('/') else FALLBACK


def paused():
    """PAUSE left by a caller using the console, and not left behind by one that died."""
    try:
        return time.time() - os.stat(PAUSE).st_mtime < PAUSE_MAX
    except OSError:
        return False


# Each line as a BSD syslog line - "Oct 28 16:30:01 coprocessor: what it printed" - so OPNsense's log
# viewer, which shows this file as XGS: Coprocessor Console, fills its Date and Process columns: a
# bare line filled only Line, and the page read three quarters empty (2026-10-28). The time is the
# host's, local as syslog-ng writes the plugin's other logs, when the line's first byte came. No
# severity: the console carries none, and a line without one passes every severity filter, where
# the page opens on Warning. Carriage returns are dropped and empty lines skipped.
def stamp(process):
    now = time.localtime()
    return ('%s %2d %s %s: ' % (time.strftime('%b', now), now.tm_mday, time.strftime('%H:%M:%S', now),
                                process)).encode()


def plain(data):
    return ESCAPE.sub(b'', data).replace(b'\r', b'')


def own(data):
    """What the coprocessor printed by itself while one of SESSIONS held its console. Left out: the sign-in,
    the command as the console echoes it, and everything from there to the marker that ends its answer, but
    for what begins with CLOCK - which may come in the middle of a line that is left out. Where that marker
    did not come, its shell's next prompt ends the answer; where neither did, the coprocessor may have stopped
    with the command, and only the sign-in and the echo go."""
    lines = plain(data).split(b'\n')
    first = begun = ended = None
    for i, line in enumerate(lines):
        if first is None and (TYPED.search(line) or BEGIN.match(line)):
            first = i
        if BEGIN.match(line):
            begun = i
        elif first is not None and END.match(line):
            ended = i
    if ended is None and begun is not None:
        ended = next((i for i in range(len(lines) - 1, begun, -1) if PROMPT.match(lines[i])), None)
    kept = []
    for i, line in enumerate(lines):
        if (ended is not None and first <= i <= ended) or TALK.match(line):
            said = CLOCK.search(line)
            line = line[said.start():] if said else b''
        if line.strip():
            kept.append(line + b'\n')
    return b''.join(kept)


class Lines:
    """The console's bytes cut into stamped lines as they come - a line not yet finished is written
    with what it has, as every read is (#768), and the next read goes on with it."""

    def __init__(self):
        self.start = True
        self.torn = b''

    def feed(self, data):
        out = bytearray()
        data = self.torn + data
        torn = TORN.search(data)
        cut = torn.start() if torn and len(data) - torn.start() < TORN_MAX else len(data)
        self.torn, data = data[cut:], data[:cut]
        parts = plain(data).split(b'\n')
        for i, part in enumerate(parts):
            if part:
                if self.start:
                    out += stamp('coprocessor')
                    self.start = False
                out += part
            if i < len(parts) - 1 and not self.start:
                out += b'\n'
                self.start = True
        return bytes(out)


def unfinished():
    """A line the last writer left without its end, which the next line would otherwise join."""
    try:
        with open(LOG, 'rb') as f:
            f.seek(-1, os.SEEK_END)
            return f.read(1) != b'\n'
    except OSError:
        return False


def note(text):
    with open(LOG, 'ab') as f:
        f.write((b'\n' if unfinished() else b'') + stamp('console_log') + text.encode() + b'\n')


def open_log():
    try:
        if os.stat(LOG).st_size > MAX:
            os.replace(LOG, LOG + '.1')
    except OSError:
        pass
    log = os.open(LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_SYNC, 0o644)
    if unfinished():
        os.write(log, b'\n')
    return log


def keep(path, who):
    """What <who> read on the console while it held it, written as the logger writes - each line with
    the time it was kept, under a line that says whose read it was. Nothing where nothing is left of it."""
    try:
        with open(path, 'rb') as f:
            data = f.read()
    except OSError:
        return
    data = own(data) if who in SESSIONS else plain(data)
    if not data.strip():
        return
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    note('what %s read while it held the console:' % who)
    log = open_log()
    try:
        lines = Lines()
        os.write(log, lines.feed(data))
        if not lines.start:
            os.write(log, b'\n')
    finally:
        os.close(log)


def session():
    """Hold the console until PAUSE appears, writing what it prints; False if it was not to be had."""
    lock = os.open(LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(lock)
        return False
    port = log = None
    try:
        dev = console_dev()
        if dev is None:
            # said by run()'s handler, once a minute at most, and the lock let go meanwhile
            raise OSError('no UART at I/O port 0x3e8: the coprocessor\'s console is not read')
        # 115200, raw, no echo - as npu-run.sh sets it, on the port's lock-in device too
        subprocess.run(['/bin/stty', '-f', dev + '.init', 'speed', '115200', 'raw', '-echo'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port = os.open(dev, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
        # at once: setraw's default waits for what is queued to go out, and a UART that has lost its
        # interrupt sends nothing - the first XGS 3300's logger waited so on 2026-10-26 with the lock
        # held, and every caller of the console was refused (#768)
        tty.setraw(port, termios.TCSANOW)
        attrs = termios.tcgetattr(port)
        attrs[4] = attrs[5] = termios.B115200
        termios.tcsetattr(port, termios.TCSANOW, attrs)
        log = open_log()
        lines = Lines()
        while not paused():
            ready, _, _ = select.select([port], [], [], 0.5)
            if not ready:
                continue
            try:
                data = os.read(port, 4096)
            except OSError as e:
                if e.errno in (errno.EAGAIN, errno.EINTR):
                    continue
                raise
            if data:
                os.write(log, lines.feed(data))
                # at a line's end, so no line is cut between the two files - or at twice the size,
                # for a console that sends no line end at all
                size = os.fstat(log).st_size
                if size > MAX and (lines.start or size > 2 * MAX):
                    os.close(log)
                    log = open_log()
    finally:
        if port is not None:
            os.close(port)
        if log is not None:
            os.close(log)
        os.close(lock)
    return True


def noted(text):
    """note(text) for the logger itself, which goes on whether or not the note could be written: written
    from inside run()'s handler, a log that cannot be written - a full /var/log - raised there until
    2026-11-06 and ended the logger for the rest of the boot with the error it was noting. daemon(8) runs
    it without -r, and nothing starts it again (the review's F9)."""
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        note(text)
    except (OSError, ValueError):
        pass


ORIGIN = 'console_log.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)'


def run():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    noted('started')
    noted(ORIGIN)
    while True:
        try:
            held = not paused() and session()
        except Exception as e:
            # a port that will not open, a log that cannot be written: said once a minute at most
            noted(str(e))
            time.sleep(60)
            continue
        if not held:
            time.sleep(1)


def running():
    try:
        with open(PIDFILE) as f:
            os.kill(int(f.read().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


def main(what, args=()):
    if what == 'run':
        run()
    elif what == 'keep':
        if len(args) != 2:
            print('usage: console_log.py keep <file> <who>', file=sys.stderr)
            print(ORIGIN, file=sys.stderr)
            return 64
        keep(args[0], args[1])
    elif what == 'start':
        dev = console_dev()
        if dev is None:
            print('no UART at I/O port 0x3e8 for the coprocessor\'s console: nothing to log')
        elif not os.path.exists(dev):
            print('no console port %s: nothing to log' % dev)
        elif running():
            print('logging already')
        else:
            subprocess.run(['/usr/sbin/daemon', '-f', '-p', PIDFILE, sys.executable,
                            os.path.abspath(__file__), 'run'])
            print('logging the coprocessor\'s console to %s' % LOG)
            subprocess.run(['/usr/bin/logger', '-t', 'xgs-console',
                            'logging the coprocessor\'s console to %s' % LOG])
    elif what == 'stop':
        if running():
            with open(PIDFILE) as f:
                os.kill(int(f.read().strip()), signal.SIGTERM)
    elif what == 'status':
        if running():
            try:
                size = os.stat(LOG).st_size
            except OSError:
                size = 0
            print('logging the coprocessor\'s console to %s, %d bytes%s'
                  % (LOG, size, ', paused for a caller using the console' if paused() else ''))
        else:
            print('not logging the coprocessor\'s console')
    else:
        print('usage: console_log.py start|stop|status|run|keep', file=sys.stderr)
        print(ORIGIN, file=sys.stderr)
        return 64
    return 0


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'status'
    try:
        sys.exit(main(what, sys.argv[2:]))
    except Exception as e:
        print('console_log.py: %s' % e, file=sys.stderr)
        # keep's caller is told that what it read was not written: feeder.py marks a crash record read
        # only once it is. Until 2026-11-06 this was 0 for keep too, and a record the log did not take
        # was marked read all the same, never to be read again (the review's F8).
        sys.exit(1 if what == 'keep' else 0)
