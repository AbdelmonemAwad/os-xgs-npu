#!/usr/local/bin/python3
#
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
"""What a recovery in place waits in, written to the log while it still waits (#984).

    waits.py watch <tag> <pid> <file>         beside recover.sh, which starts it, for as long as process
                                              <pid>, its parent, runs: <file> holds the step that runs now,
                                              "<seconds> [<seconds> ...] <what>", and one still running
                                              after its seconds is written down
    waits.py now <tag> <pid> <file> <why>     at once: fastpath.py's, before it ends a recovery

WHY. On 2026-11-02 the second XGS 3300's recovery waited in OPNsense's reload of its interfaces, that in a
restart of Unbound, and each Linkup configd ran after it in the same place, until fastpath.py ended the
recovery at 900 s and restarted the appliance. Which process held up the others, and what that one was
waiting in itself, went with them. A process that has been ended says neither, so this is written before
anything is.

WHAT IS WRITTEN, to the project's log under <tag>: the processes of the recovery's session, configd and
what it runs, Unbound and its scripts, and whatever has Unbound's start lock open, or the lock file one of
these waits for with flock(1) or lockf(1), each with everything started under it. A line for each: its
number and its parent's, how long it has run, the wait channel, and the kernel stack of each of its threads
(procstat -kk), the last call first. PROCESSES of them at most, STACKS different stacks of each, WIDTH
characters a line, and how many were left out.

NO ARGUMENTS. A command line can hold a password or an address, and an owner sends this log away with a
support bundle. Of a process only its program's name is written, and of its words only a script, a program
or a lock file in the system's own directories (SHOWN).

Nothing is stopped, changed or waited for here, and each command it asks has SECONDS to answer.
"""
import os
import re
import subprocess
import sys
import time
from collections import namedtuple

PROCESSES = 40
STACKS = 3
WIDTH = 900			# logger(1) takes 1,023 characters a line
SECONDS = 5
CONFIGD = '/usr/local/opnsense/service/configd.py'
UNBOUND = '/usr/local/opnsense/scripts/unbound/'
OWN = '/usr/local/opnsense/scripts/xgs/waits.py'
# held by flock(1) while OPNsense's start.sh of Unbound runs, and waited for by every stop of it (unbound.inc)
UNBOUND_LOCK = '/tmp/unbound_start.lock'
RECOVER_LOCK = '/var/run/xgs-recover.lock'  # recover.sh's own, held by its lockf: nothing to say of it
LOCKERS = ('flock', 'lockf')
LOCK = re.compile(r'^/(?:tmp|var/run)/[\w.-]+\.lock$')
SHOWN = re.compile(r'^(?:(?:/usr/local)?/etc/rc(?:\.[\w./-]+)?|/usr/local/opnsense/(?:scripts|service)/[\w./-]+|'
                   r'(?:/usr(?:/local)?)?/s?bin/[\w.-]+)$')
FRAME = re.compile(r'^(?:[\w.$]+\+0x[0-9a-f]+|<\w+>)$')

Process = namedtuple('Process', 'pid ppid sid state seconds wchan command')


def said(argv, seconds=SECONDS):
    """What a command prints, or what it had printed when its time was up. It is killed then and not waited
    for: one in a kernel call that does not return dies only when that does."""
    try:
        child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return ''
    try:
        text = child.communicate(timeout=seconds)[0]
    except subprocess.TimeoutExpired as late:
        child.kill()
        text = late.stdout
    return (text or b'').decode('utf-8', 'replace')


def processes():
    """Every process, by its number."""
    found = {}
    for line in said(['/bin/ps', '-axww', '-o', 'pid=', '-o', 'ppid=', '-o', 'sid=', '-o', 'state=', '-o', 'etimes=',
                      '-o', 'wchan=', '-o', 'command=']).splitlines():
        words = line.split(None, 6)
        if len(words) < 6 or not all(word.isdigit() for word in words[:3]):
            continue
        pid, ppid, sid = (int(word) for word in words[:3])
        found[pid] = Process(pid, ppid, sid, words[3], words[4], words[5], (words[6:] or [''])[0].split())
    return found


def program(process):
    return os.path.basename(process.command[0]) if process.command else '?'


def named(process):
    """A process as the log may have it: its program, and of its words only the system's own scripts, programs
    and lock files."""
    return ' '.join([program(process)] + [word for word in process.command[1:]
                                          if SHOWN.match(word) or LOCK.match(word)][:3])


def waited_for(process):
    """The lock file a process waits for with flock(1) or lockf(1)."""
    if program(process) not in LOCKERS or process.wchan != 'lockf':
        return None
    return next((word for word in process.command[1:] if LOCK.match(word)), None)


def open_in(name):
    """The processes that have a file open, as fstat(1) lists them: USER CMD PID FD ..."""
    pids = []
    for line in said(['/usr/bin/fstat', name]).splitlines()[1:]:
        match = re.match(r'\S+\s+.*?\s(\d+)\s+(?:\d+|[a-z]+)\s', line)
        if match and int(match.group(1)) not in pids:
            pids.append(int(match.group(1)))
    return pids


def under(found, roots):
    """The roots and everything started under them, each parent before its children."""
    children = {}
    for process in found.values():
        children.setdefault(process.ppid, []).append(process.pid)
    order, todo = [], [pid for pid in roots if pid in found]
    while todo:
        pid = todo.pop(0)
        if pid in order:
            continue
        order.append(pid)
        todo = sorted(children.get(pid, [])) + todo
    return order


def looked_at(found, pid):
    """The processes a recovery can wait for, in the order they are written, and each lock file they wait for with
    the processes that have it open. pid is one of the recovery's: recover.sh, or its lockf."""
    # not this one, nor the one that runs beside recover.sh when fastpath.py asks for a record
    mine = set(under(found, [os.getpid()] + [p for p in found if OWN in found[p].command]))
    session = found[pid].sid if pid in found else None
    order = [p for p in under(found, sorted(p for p in found if found[p].sid == session)) if found[p].sid == session]
    order += under(found, sorted(p for p in found if CONFIGD in found[p].command))
    order += under(found, sorted(p for p in found if program(found[p]).startswith('unbound')
                                 or any(word.startswith(UNBOUND) for word in found[p].command)))
    names = [UNBOUND_LOCK] + [waited_for(found[p]) for p in order]
    locks = {name: [p for p in open_in(name) if p in found and p not in mine]
             for name in dict.fromkeys(names) if name and name != RECOVER_LOCK}
    holders = [p for name in locks for p in locks[name] if found[p].wchan != 'lockf']
    # what holds a lock first: it is what the others wait for
    return [p for p in dict.fromkeys(under(found, holders) + order) if p not in mine], locks


def stacks(pids):
    """The kernel stack of each thread, as procstat(1) -kk has it: PID TID COMM TDNAME KSTACK, where either name
    may hold spaces. {pid: [stack, ...]}. procstat takes the processes in turn and ends at the first that has
    gone since ps listed it, as one of configd's can: it is asked again for those behind that one, all of it
    within SECONDS."""
    found, left, end = {}, list(pids), time.monotonic() + SECONDS
    while left and time.monotonic() < end:
        answered = -1
        for line in said(['/usr/bin/procstat', '-kk'] + [str(pid) for pid in left], end - time.monotonic()).splitlines():
            words = line.split()
            if len(words) < 3 or not words[0].isdigit() or not words[1].isdigit() or int(words[0]) not in left:
                continue
            answered = max(answered, left.index(int(words[0])))
            first = next((i for i, word in enumerate(words) if i > 1 and FRAME.match(word)), None)
            if first is not None:
                found.setdefault(int(words[0]), []).append(' '.join(words[first:]))
        left = left[answered + 2:]
    return found


def record(pid, why):
    """The record's lines."""
    found = processes()
    if not found:
        return ['%s; what waits is not known: ps(1) said nothing' % why]
    order, locks = looked_at(found, pid)
    kept = order[:PROCESSES]
    kernel = stacks(kept)
    lines = ['%s; what the recovery, configd and Unbound wait in, and what holds a lock they wait for: %d process%s%s, '
             'each with its wait channel and its kernel stack'
             % (why, len(order), '' if len(order) == 1 else 'es',
                '' if len(order) == len(kept) else ' (the first %d of them)' % len(kept))]
    for name, pids in locks.items():
        if pids:
            lines.append('%s is open in %s' % (name, ', '.join(
                '%d %s%s' % (p, program(found[p]), ' (waits for it)' if found[p].wchan == 'lockf' else '')
                for p in pids[:PROCESSES])))
    for p in kept:
        process = found[p]
        counted = {}
        for stack in kernel.get(p, []):
            counted[stack] = counted.get(stack, 0) + 1
        shown = ['%s%s' % ('%d threads: ' % n if n > 1 else '', stack) for stack, n in list(counted.items())[:STACKS]]
        if len(counted) > STACKS:
            shown.append('and %d other stacks' % (len(counted) - STACKS))
        lines.append('%d (under %d, for %s s) %s [%s %s] %s'
                     % (p, process.ppid, process.seconds, named(process), process.state, process.wchan,
                        ' | '.join(shown) or 'no stack read'))
    return lines


def write(tag, lines):
    """The lines to the log, all with one logger(1). A notice: a line of a higher severity would be reported as a
    problem of its own (reporter.py), and what a recovery came to is fastpath.py's to say."""
    text = ''.join('waits: %s\n' % (line if len(line) <= WIDTH else line[:WIDTH - 4] + ' ...') for line in lines)
    try:
        subprocess.run(['/usr/bin/logger', '-t', tag, '-p', 'daemon.notice'], input=text.encode('utf-8', 'replace'),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=SECONDS)
    except (OSError, subprocess.SubprocessError):
        pass


def step(name):
    """The step that runs now: what tells it from the one before, its seconds and what it is; none in an empty file.

    Its time does not tell it alone. recover.sh's shell empties the file and then writes the step, and a look in
    between reads nothing: where both have one time - the clock of a file goes on every few milliseconds on some
    file systems - the step was never noticed, and nothing was written of it however late it was."""
    try:
        with open(name, encoding='utf-8', errors='replace') as handle:
            there = handle.read(400)
            begun = os.fstat(handle.fileno()).st_mtime_ns, there
    except OSError:
        return None, [], ''
    words = there.split()
    seconds = []
    while words and words[0].isdigit():
        seconds.append(int(words.pop(0)))
    return begun, seconds, ' '.join(words)


def watch(tag, parent, name):
    """A look a second at the step that runs. It ends with its parent: recover.sh leaves by many ways, and one of
    them is to be ended by fastpath.py."""
    begun, due, what, since = None, [], '', 0
    while os.getppid() == parent:
        now, seconds, words = step(name)
        if now != begun:
            begun, due, what, since = now, sorted(seconds), words, time.monotonic()
        if due and time.monotonic() - since >= due[0]:
            write(tag, record(parent, '%s has run for %d s' % (what, due.pop(0))))
            continue
        time.sleep(1)


def main(argv):
    if len(argv) == 5 and argv[1] == 'watch' and argv[3].isdigit():
        watch(argv[2], int(argv[3]), argv[4])
        return 0
    if len(argv) == 6 and argv[1] == 'now' and argv[3].isdigit():
        what = step(argv[4])[2]
        write(argv[2], record(int(argv[3]), argv[5] + (', in this step: ' + what if what else '')))
        return 0
    print('usage: waits.py watch <tag> <pid> <file> | now <tag> <pid> <file> <why>', file=sys.stderr)
    print('waits.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', file=sys.stderr)
    return 64


if __name__ == '__main__':
    sys.exit(main(sys.argv))
