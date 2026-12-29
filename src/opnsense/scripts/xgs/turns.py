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
"""A turn on the switch's bus that a program of the coprocessor's left taken is given back (#1534).

    turns.py mend npuep|octep      the network agent answers nothing: what was left taken is given back
    turns.py look npuep|octep      the same where the host sees nothing wrong

Both are started by fastpath.py's check, once a minute (look), and say in the project's log what came of it.

WHAT HAPPENS WITHOUT IT. The coprocessor's own programs take turns on the bus of the switch behind the front
ports, and of the PHYs. Nobody there gives back the turn of a program that was ended while it had one: the
others wait for it without end. Where it is the turn for an access, the network agent answers the host no
more: traffic goes on, but no port's link, address or frame limit is followed until the coprocessor starts
again. Where it is the PHYs' alone the agent answers, and every program that reads a PHY's temperature stays
there for good, one more a minute with Fan Control on an XGS 136. Both were seen on 2026-12-29, on an XGS
136 and on an XGS 3300, after the coprocessor's reader of those temperatures was ended by a signal.

HOW. The switch tool gives back a turn that stays taken for ten seconds without a break (contrib/mvsw/mvsw.c,
"turns mend"; the longest that was seen in use is 50 ms).

WHEN. When the network agent has answered nothing for a while and the fast path does answer: silent(); every
ten minutes at most, and three times for one silence: what is not a turn is not mended here. And every ten
minutes when it answers. Over the management link alone, for it answers when nothing worse than a turn is
wrong with the coprocessor; its console may be its boot firmware's.
"""
import json
import os
import subprocess
import sys
import time

try:
    import fcntl
except ImportError:		# not on the appliance: tools/test-turns.py runs anywhere
    fcntl = None

LIB = '/usr/local/opnsense/scripts'
SYSCTL = '/sbin/sysctl'
LOGGER = '/usr/bin/logger'
LINK = os.path.join(LIB, 'npuctl', 'mgmt-link.sh')
PUT_TOOL = os.path.join(LIB, 'xgs', 'switch-jumbo.sh')
TOOL = '/persistent/os-xgs-npu/mvsw 0 2 turns mend'
STATE = '/var/run/xgs-turns.json'  # emptied with /var/run at boot, as the driver's counters begin again
LOCK = '/var/run/xgs-turns.lock'
AGAIN = 600			# seconds between two looks of either kind, by the host's clock since its boot
TRIES = 3
ANSWERS = 40			# how long the network agent is given to answer again, and how often it is looked at
EVERY = 5


def number(name):
    try:
        done = subprocess.run([SYSCTL, '-n', name], capture_output=True, text=True, errors='replace', timeout=10)
        return int(done.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def counted():
    """The OCTEON TX driver's requests to the network agent that were not answered, or could not be sent because
    one before them was not, and those that were sent."""
    return [number('dev.octep.0.nwa.timeouts'), number('dev.octep.0.nwa.commands')]


def none_answered(was, now):
    """Between two of these: some failed, and no more were sent than failed. The driver asks for the ports' links
    without a pause, so an agent that answers is sent more of them in a second than fail in a bad minute."""
    failed, sent = now[0] - was[0], now[1] - was[1]
    return failed > 0 and 0 <= sent <= failed


def silent(driver, kept):
    """Whether the network agent has answered nothing for a while. The ARMADA driver says so by itself, thirty
    seconds into a silence. The OCTEON TX one counts, and is looked at once a minute: kept holds what it had
    counted when a request last failed, so that nothing is written while none does."""
    if driver == 'npuep':
        return number('dev.npuep.0.nwa.silent') == 1
    now, was = counted(), kept.get('counted')
    if None in now or was is not None and now[0] == was[0]:
        return False
    kept['counted'] = now
    return was is not None and none_answered(was, now)


def load():
    try:
        with open(STATE, encoding='ascii') as handle:
            kept = json.load(handle)
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def save(kept):
    try:
        with open(STATE + '.new', 'w', encoding='ascii') as handle:
            json.dump(kept, handle)
        os.replace(STATE + '.new', STATE)
    except OSError:
        pass


def look(driver):
    """fastpath.py's, once a minute, while the fast path answers. The work itself runs beside it: that check has
    a coprocessor to take up again in a minute's time, should it stop."""
    kept = load()
    before = json.dumps(kept)
    now = int(time.monotonic())
    kept.setdefault('looked', now)
    begin = None
    if silent(driver, kept):
        if kept.get('tries', 0) < TRIES and now - kept.get('at', now - AGAIN) >= AGAIN:
            kept['tries'], kept['at'], begin = kept.get('tries', 0) + 1, now, 'mend'
    else:
        kept.pop('tries', None)
        if now - kept['looked'] >= AGAIN:
            kept['looked'], begin = now, 'look'
    if json.dumps(kept) != before:
        save(kept)
    if begin:
        try:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), begin, driver], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            pass


def ask(command, seconds):
    """One command, and no longer than seconds: its exit, None when it did not end or start, and what it said."""
    try:
        done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True, errors='replace', timeout=seconds)
        return done.returncode, done.stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return None, []


def log(message):
    """A notice: a warning's place is the driver's own line on the silence."""
    ask([LOGGER, '-t', 'xgs-switch', '-p', 'daemon.notice', message], 10)


def answers(driver):
    """Whether the network agent answers again, for ANSWERS seconds at most."""
    end = time.monotonic() + ANSWERS
    was = counted()
    while time.monotonic() < end:
        time.sleep(EVERY)
        if driver == 'npuep':
            if number('dev.npuep.0.nwa.silent') == 0:
                return True
            continue
        now = counted()
        if None not in now + was and now[1] - was[1] > now[0] - was[0]:
            return True
        was = now
    return False


def tool():
    """What the switch tool said to one look of its own; [] when it did not get to say anything. Put on the
    coprocessor first where it is missing, or is one from before that answers with how it is used."""
    for there in (False, True):
        done, said = ask(['/bin/sh', LINK, 'ssh', TOOL], 60)
        said = [line for line in said if line.strip()]
        if done not in (126, 127) and not (said and said[0].startswith('usage')):
            return [] if done is None else said
        if there or ask(['/bin/sh', PUT_TOOL, '--tool'], 120)[0] != 0:
            return []


def too_many():
    """Asked once more after a turn was given back: had the one with it been alive after all, it has given it
    back as well, and the tool takes the one too many away."""
    return [line for line in tool() if 'too many' in line]


def work(kind, driver):
    """What was left taken given back, once."""
    if fcntl is not None:
        lock = os.open(LOCK, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 1
    said = tool()
    if not said:
        return 1
    if kind == 'mend':
        after = ['it answers again'] + too_many() if answers(driver) else ['it still answers nothing']
        log("the coprocessor's network agent answers nothing: %s; %s" % ('; '.join(said), '; '.join(after)))
    elif any(', given back: ' in line or ', taken away: ' in line for line in said):
        time.sleep(ANSWERS)
        log("the switch's bus on the coprocessor: " + '; '.join(said + too_many()))
    return 0


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] in ('mend', 'look') and sys.argv[2] in ('npuep', 'octep'):
        sys.exit(work(sys.argv[1], sys.argv[2]))
    print('usage: turns.py mend|look npuep|octep', file=sys.stderr)
    print('turns.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', file=sys.stderr)
    sys.exit(64)
