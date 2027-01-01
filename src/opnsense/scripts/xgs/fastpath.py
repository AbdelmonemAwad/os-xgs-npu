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
"""What is done when the coprocessor's fast path stops answering its heartbeat - the owner's choice.

    fastpath.py check     once a minute (xgs_cron): take the coprocessor up again, or restart the
                          appliance, as the setting says
    fastpath.py show      the heartbeat and what this would do now, as JSON
    fastpath.py stopping  an orderly stop of the appliance (stop/05-xgs-driver): with a front port working, the
                          start of its driver got through
    fastpath.py keep      before an installer writes another driver over the one that runs (install.sh)

THE HEARTBEAT is the driver's (dev.octep.0.heartbeat, dev.npuep.0.heartbeat;
docs/measurements/heartbeat-2026-10-22.md): the host asks the fast path every five seconds, and with
no answer it is late at 15 seconds and taken as stopped at 30, each said in the system log by the
driver itself the moment it happens. On the XGS 136, whose fast path drops the heartbeat message
unanswered, the answer is the beat being taken off the host's queue by the fast path's process -
the same states and lines. And dev.<driver>.0.gone: the driver has taken its coprocessor as gone -
its endpoint stopped decoding (the ARMADA family, whose link goes down as the coprocessor resets),
or its fast path stopped answering (the OCTEON TX family, whose link stays up while it boots again,
so the driver stops reading it then: #768).

WHAT IS DONE is xgs.general.fastpath_restart.
  1, the default since 2026-10-26: the coprocessor taken up again in place, the host running
     (recover.sh: the family's own way, measured on both before it was written) - and if that
     fails, the appliance restarted. Until then the OCTEON TX host froze as its coprocessor reset
     and its hardware watchdog restarted it four minutes later; the ARMADA one stayed up with no
     port working. The stop's report is found before the recovery and sent behind it. A recovery
     that brought the fast path back and no front port with it has failed too (NO_PORTS, #1297), and
     so has one that left them without a part of what the configuration gives them (NOT_WHOLE, #1502).
     One that did not finish though the fast path answers, with nothing missing, restarts nothing: it
     is said, in the system log and in a problem report (unfinished).
  0: it is said and nothing more - the driver's lines in the system log, and a problem report
     (reporter.py, kind fast-path-stopped).
  2, 5 or 10: once the fast path has been taken as stopped and gone that many minutes without an
     answer, the appliance is restarted - the report collected first, so it is not lost with the
     boot.
Nothing else brings a stopped fast path back: every frame through the front ports goes through it,
so the host has no connection it could take back and carry on its own. The vendor's host panics the
box after 120 seconds, with that switched off by default.

NO FRONT PORT AT ALL, though the fast path answers (#1503): the network agent that brings them up on the ARMADA
family did not come with the coprocessor's boot or answers nothing, or the OCTEON TX family's bring-up did not
finish. After DARK_SECONDS of it the coprocessor is taken up again in place for them (recover.sh ports), once in a
boot, and where that does not help the appliance is restarted - the owner's setting and the day's limits as below, and
three restarts in all until a front port works again. Nothing is cut by it: it is not done while a front port has a
link, for the host sends through that one. An appliance whose front ports have never worked gets one such try in all,
and no restart: there the reason can be one that no restart changes, as a vendor version not known yet.

THE DRIVER THAT WORKS IS KEPT (octep/driver-kept.sh), once a boot, when a front port has had a link and the fast
path has answered for WORKS_SECONDS: the one a driver that comes after it, and does not work, gives its place to.
With nothing in the front ports it is not known to work, but its start has got through after as long, and a power
cut then counts nothing against it. One with which no front port has come up in this boot is not started once more
where another is kept: recover.sh brings that one up, or the restart asked for here does (restart).

While the fast path does answer, a turn on the switch's bus that a program of the coprocessor's has left taken
is looked for, whatever the setting says: at once when the network agent there answers nothing, for that may
be what it waits for, and every ten minutes otherwise (turns.py, #1534).

NEVER A LOOP: at most RECOVERIES_PER_DAY recoveries and RESTARTS_PER_DAY automatic restarts in any
24 hours, kept in STATE; a recovery that failed is not tried again for the same stop, which is
restarted for instead. Past the restarts it says so, once a boot, and leaves the appliance up for
somebody to look at. What cannot be counted there is not done.

A FULL DISK. OPNsense's reload of its interfaces makes a temporary file in its first step and ends there
where the disk takes none: a recovery would bring the front ports back without an address. And OPNsense does
not start with a full disk: no interface is set up, and the appliance has no network at all (both measured on an
XGS 136, 2027-01-01). So neither is done on a full disk. For a recovery there is room on ZFS all the same: of what
ZFS keeps back of its pool, half is opened for the time it takes and closed behind it (reserve). Otherwise it is
said, once a boot, and done by the first check that finds room.
"""

try:
    import fcntl
except ImportError:		# not on the appliance: tools/test-fastpath.py runs anywhere
    fcntl = None
import contextlib
import json
import os
import re
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turns  # noqa: E402
import xgs_config  # noqa: E402

CONFIG = os.environ.get('XGS_FASTPATH_CONFIG', '/conf/config.xml')
STATE = os.environ.get('XGS_FASTPATH_STATE', '/var/db/os-xgs-npu/fastpath.json')
BOOT_TOKEN = '/var/run/xgs-fastpath-boot'	# this boot (boot_time)
NODES = ('dev.octep.0.heartbeat', 'dev.npuep.0.heartbeat')
CHOICES = (0, 1, 2, 5, 10)
DEFAULT = 1			# the model's default, for a configuration that has never saved the page
RESTARTS_PER_DAY = 3
RECOVERIES_PER_DAY = 6
# The day's restarts and recoveries are counted on the wall clock: they span the host's boots, which its
# monotonic clock does not. A time the clock has since been stepped back past - its age below zero -
# counts as recent, on purpose: a host whose clock starts behind until NTP sets it finds the restarts of
# the boots before in its future, and a bound on such ages, or such times set to now, would let each
# boot forget them and restart again (the review's F14; a boot itself is told apart by boot_time).
DAY = 86400
# The room a start of the appliance is given, and a recovery without opening anything for it; and the least a recovery
# is made with, for OPNsense's reload of its interfaces writes less than a megabyte beside the logs. On ZFS a full
# disk has nothing left at all. WRITTEN: where both write; its first may be in memory, and empty after a start.
ROOM = 32 << 20
LEAST = 2 << 20
WRITTEN = ('/tmp', '/var/run', '/usr/local/etc', os.path.dirname(STATE))
# ZFS keeps one part in 2^5 of a pool back from everybody, 128 MB at least, so that a full one can still be worked on
# (its "slop space"). One more halves it: 1.7 GB on the 110 GB of an XGS 136, and 200 MB on a disk of 16 GB.
SLOP = 'vfs.zfs.spa.slop_shift'
SLOP_MOST = 8
# The driver's own tag, so the log shows it beside the driver's lines: the driver whose heartbeat is
# read, octep on the OCTEON TX family and npuep on the ARMADA one, as heartbeat() finds it; octep
# until a heartbeat is found. A warning, not an error: the report is reporter.py's own kind, and an
# error line would make a second, generic one (measured 2026-10-22, the first restart test queued a
# log-error report of this line).
TAG = 'octep'
REPORTER = '/usr/local/opnsense/scripts/xgs/reporter.py'
REBOOT = '/usr/local/etc/rc.reboot'
RECOVER = os.environ.get('XGS_FASTPATH_RECOVER', '/usr/local/opnsense/scripts/xgs/recover.sh')
RECOVER_LOCK = '/var/run/xgs-recover.lock'	# recover.sh's own, held while it runs
RECOVER_STEP = '/var/run/xgs-recover.step'  # and the step it is in (its step())
RECOVER_LACKED = '/var/run/xgs-recover.lacked'  # and what the front ports lacked before it (whole.py)
UPDATE_LOCK = '/var/db/os-xgs-npu/update/apply.lock'  # update.py's own, held while it installs
WAITS = os.environ.get('XGS_FASTPATH_WAITS', '/usr/local/opnsense/scripts/xgs/waits.py')
# The last words of a line of recover.sh's that says the front ports are down though the fast path may
# answer: the coprocessor's network agent, which gives them their links, did not come (#1297). The
# heartbeat, all that decide() has, says then that nothing is wrong, and until 2026-12-27 such an
# appliance was neither restarted nor said to have been left without its ports.
NO_PORTS = 'no front port works'
# The last words of one that says that the front ports are there and OPNsense's reload of its interfaces left them
# without a part of what the configuration gives them (#1502); and what else asks that, where recover.sh had no
# time to.
NOT_WHOLE = 'the front ports are not whole'
WHOLE = os.environ.get('XGS_FASTPATH_WHOLE', '/usr/local/opnsense/scripts/xgs/whole.py')
# And of one that was done although that reload did not come to its end: nothing it looked at was missing.
RELOAD_SHORT = '(its reload of the interfaces did not finish; see above)'
IDS_PORTS = os.environ.get('XGS_FASTPATH_IDS', '/usr/local/opnsense/scripts/xgs/ids-ports.sh')
STAMPED = re.compile(r'\d\d:\d\d:\d\d ')		# how recover.sh's say begins a line; run_recover's own have no time
# This script's own, held for a whole check: the recovery and the restart that may follow it are
# one decision. Until it was (2026-10-26, the first trial on the XGS 136), a check that found the
# recovery over - failed, its lock let go - started a second one while the first was restarting.
CHECK_LOCK = '/var/run/xgs-fastpath.lock'
RECOVER_SECONDS = 900
# How long no front port may work before something is done for it, in seconds of the host's own clock from the first
# look that found none (dark_for, kept in DARK): longer than a driver loaded again by hand takes to have them back,
# and than a turn left on the switch's bus is there (turns.py), which an agent that answers nothing can be waiting
# for.
DARK_SECONDS = 300
DARK = os.environ.get('XGS_FASTPATH_DARK', '/var/run/xgs-fastpath-dark')
BRINGUP = 'opnsense/scripts/octep/bringup.sh'
# For how long in a row a front port has a link and the fast path answers before the driver is one that works here
# (driver_works), in seconds of the host's own clock, and where that is kept: since when, or THROUGH where only its
# start has got through, or KEPT_NOW.
WORKS_SECONDS = 600
WORKS = os.environ.get('XGS_FASTPATH_WORKS', '/var/run/xgs-fastpath-works')
KEPT_NOW, THROUGH = 'kept', 'through'
# That a front port has come up in this boot: made by the first look that finds one (came_up).
UP = os.environ.get('XGS_FASTPATH_UP', '/var/run/xgs-fastpath-up')
KEPT = os.environ.get('XGS_FASTPATH_KEPT', '/usr/local/opnsense/scripts/octep/driver-kept.sh')
MODULE = '/boot/modules/%s.ko'
# How long the check waits for reporter.py to find and queue, sending nothing, before a recovery or a
# restart (collect_report): the finding alone takes seconds, and more is a collect from the reporter's
# cron holding its lock - sending through the fast path that has stopped - which the recovery does not
# wait out. A recovery has to begin within some 100 s of the coprocessor's own reset, or recover.sh
# misses the line its new boot prints (recover.sh's START).
FIND_SECONDS = 30
# How long the processes of a recovery ended at its cap have to go (end_recovery): a SIGKILL ends a
# process at once, or one in a kernel call - kldunload, devctl - when that call returns.
GROUP_GRACE = 30
# How long a recovery at its cap is left as it is while what it waits in is written down (write_waits):
# a second or two, and the outage goes on meanwhile.
WAITS_SECONDS = 30


def sysctl(name):
    try:
        done = subprocess.run(['/sbin/sysctl', '-n', name], capture_output=True, text=True, errors='replace', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def set_sysctl(name, value):
    try:
        subprocess.run(['/sbin/sysctl', '%s=%s' % (name, value)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def heartbeat():
    """The heartbeat's state as the driver keeps it, or None on a host without one; with 'gone',
    whether the driver has taken its coprocessor as gone. The driver found is the log's TAG from then
    on: a look that finds none, as after a recovery that did not bring the driver back, keeps the one
    found before."""
    global TAG
    for node in NODES:
        state = sysctl(node + '.state')
        if state is None:
            continue
        TAG = node.split('.')[1]
        hb = {'node': node, 'state': state}
        for key in ('on', 'since_answer_ms', 'sent', 'answered', 'deaths', 'revivals', 'rtt_us', 'gone_ms'):
            v = sysctl('%s.%s' % (node, key))
            hb[key] = int(v) if v is not None and v.isdigit() else None
        gone = sysctl(node.rsplit('.', 1)[0] + '.gone')
        hb['gone'] = gone == '1'
        return hb
    return None


def setting():
    """xgs.general.fastpath_restart: DEFAULT for a configuration without it and for one that cannot be
    read, 0 for anything that is not one of the choices."""
    root = xgs_config.root(CONFIG)
    if root is None:
        return DEFAULT
    raw = root.findtext('OPNsense/XGS/general/fastpath_restart')
    if raw is None or raw.strip() == '':
        return DEFAULT
    try:
        minutes = int(raw)
    except ValueError:
        return 0
    return minutes if minutes in CHOICES else 0


def boot_time():
    """This boot, as the checks tell one from another (restarting, refused_boot, recover_failed): a token
    the first caller in a boot leaves in BOOT_TOKEN - /var/run, which is emptied at boot, as
    temperatures.sh keeps its own. Until 2026-11-06 it was kern.boottime's seconds, which a step of the
    clock moves: the check after one took the same boot for another, and asked for a second restart
    while one was under way, or took the coprocessor up again for a stop whose recovery had failed (the
    review's F14). None when it can be neither read nor left."""
    try:
        with open(BOOT_TOKEN, encoding='ascii') as f:
            token = f.read().strip()
    except (OSError, ValueError):
        token = ''
    if token:
        return token
    mine = '%s.%d' % (BOOT_TOKEN, os.getpid())
    try:
        with open(mine, 'w', encoding='ascii') as f:
            f.write(os.urandom(8).hex() + '\n')
        try:
            os.link(mine, BOOT_TOKEN)	# the first one left stands: a check and show() can begin at once
        except FileExistsError:
            pass
        with open(BOOT_TOKEN, encoding='ascii') as f:
            token = f.read().strip()
    except (OSError, ValueError):
        token = ''
    finally:
        try:
            os.unlink(mine)
        except OSError:
            pass
    return token or None


def load_state():
    try:
        with open(STATE) as f:
            kept = json.load(f)
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(kept):
    """kept put on the disk; None, or why it could not be. Until 2027 that ended the check where it stood, so that
    nothing was done on a full disk, and nothing said."""
    tmp = STATE + '.new'
    try:
        with reserve():
            os.makedirs(os.path.dirname(STATE), exist_ok=True)
            with open(tmp, 'w') as f:
                json.dump(kept, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, STATE)
    except OSError as failure:
        return failure.strerror or str(failure)
    return None


def no_room(least=ROOM, paths=WRITTEN):
    """That the disk is full, in words, where one of paths has less than least bytes left for root; None where
    each has more, or where it cannot be told."""
    left = []
    for path in paths:
        try:
            there = os.statvfs(path)
        except (AttributeError, OSError):
            continue
        left.append(there.f_bfree * there.f_frsize)
    return 'the disk is full (%d MB left)' % (min(left) >> 20) if left and min(left) < least else None


@contextlib.contextmanager
def reserve():
    """Half of what ZFS keeps back of its pool opened where the disk is full, and closed again behind it: whether it
    was. What is written meanwhile stays. Nothing is opened where there is room, or no ZFS."""
    before = sysctl(SLOP) if no_room() else None
    opened = before is not None and before.isdigit() and int(before) < SLOP_MOST
    if opened:
        set_sysctl(SLOP, int(before) + 1)
    try:
        yield opened
    finally:
        if opened:
            set_sysctl(SLOP, before)


def held_back(boot, reason, why, due=None):
    """A recovery or a restart that was due (reason) and is not made: said once a boot, as far as that can be
    noted, with room for the note and for the log's line. What the check had counted for it goes with it. due: the
    reason kept as well, where no later check would find it again."""
    with reserve():
        kept = load_state()
        if boot and kept.get('held_boot') == boot:
            return
        kept['held_boot'] = boot
        if due:
            kept['restart_due'] = due
        save_state(kept)
        log('warning', '%s. Not done: %s' % (reason, why))


def restart_or_refuse(silent, restarts, now, why, state=None):
    recent = [t for t in restarts if now - t < DAY]
    if len(recent) >= RESTARTS_PER_DAY:
        return 'refuse', ('%s, and the appliance was already restarted for it %d times in 24 hours - left '
                          'up for somebody to look at'
                          % (state or 'the fast path has not answered for %d s' % (silent // 1000), len(recent)))
    return 'restart', why


def said_by(*command):
    """What a command said, or '' where it failed or could not be asked."""
    try:
        done = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=20,
                              stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ''
    return done.stdout if done.returncode == 0 else ''


def ports_up():
    """Whether a front port works, as the driver whose heartbeat was read has it (TAG): on the ARMADA nwa.ready,
    1 once the network agent has brought one up; on the OCTEON TX the interfaces themselves, which are made
    last (bringup.sh)."""
    if TAG == 'npuep':
        return sysctl('dev.npuep.0.nwa.ready') == '1'
    return any(re.match(r'oxp\d', name) for name in said_by('/sbin/ifconfig', '-l').split())


def came_up():
    """Whether a front port has come up in this boot, this look the last. With one, what stopped since says nothing of
    the driver. The first look that finds one writes it down, for a recovery that failed has taken them all away."""
    if os.path.exists(UP):
        return True
    if not ports_up():
        return False
    try:
        with open(UP, 'w', encoding='ascii'):
            pass
    except OSError:
        pass
    return True


def dark(hb):
    """Why no front port works although nothing says that the fast path has stopped (#1503), in words for the
    log; None where one works, and where it is not for this to say: the fast path has stopped or is taken as
    gone, which decide() sees to, or the OCTEON TX's bring-up still runs."""
    if hb is None or hb.get('gone') or hb.get('state') in ('late', 'dead') or ports_up():
        return None
    if TAG == 'npuep':
        # only with the fast path answering: the coprocessor's Linux runs then and feeds its watchdog, and one
        # that its watchdog resets part-way through the driver's unload freezes the host (recover.sh)
        if hb.get('state') != 'alive':
            return None
        agent = 'the coprocessor\'s network agent, which brings them up, '
        if sysctl('dev.npuep.0.nwa.silent') == '1':
            return agent + 'answers nothing'
        # a request it completed, refused or not: it is there
        return agent + ('refuses each' if (sysctl('dev.npuep.0.nwa.commands') or '0') != '0' else 'has not come')
    if said_by('/bin/pgrep', '-f', BRINGUP).strip():
        return None
    return 'the driver\'s bring-up did not finish'


def linked():
    """Whether a front port has a link, as the host has it; None where it cannot be told."""
    said = said_by('/sbin/ifconfig')
    if not said:
        return None
    return any(re.match(r'(oxp|npup)\d+: ', interface) and re.search(r'^\tstatus: active$', interface, re.M)
               for interface in re.split(r'\n(?=\S)', said))


def dark_for(why):
    """For how many seconds no front port has worked, this look the last; None while one does. By the host's
    monotonic clock, kept in /var/run: it begins anew with each boot, and no step of the clock moves it. And anew
    while a front port has a link, or where that cannot be told: whatever the driver says of it, the host sends
    through that one, and nothing here may cut it. How many frames a port has received says nothing of that:
    FreeBSD counts the multicasts the appliance itself sends among them (if_simloop), and a WAN's DHCPv6 client
    goes on sending them for as long as nobody answers."""
    if why is None:
        try:
            os.unlink(DARK)
        except OSError:
            pass
        return None
    now = time.monotonic()
    try:
        with open(DARK, encoding='ascii') as f:
            since = float(f.read())
        if since <= now and linked() is False:
            return now - since
    except (OSError, ValueError):
        pass
    try:
        with open(DARK, 'w', encoding='ascii') as f:
            f.write('%f\n' % now)
    except OSError:
        pass
    return 0


def answers(hb):
    """Whether the fast path answers, or its heartbeat is off and nothing says that it has stopped."""
    return bool(hb) and not hb.get('gone') and hb.get('state') in ('alive', 'off')


def driver_kept(*words):
    """driver-kept.sh told what became of the driver this boot loaded; what it says goes to the log."""
    try:
        subprocess.run(['/bin/sh', KEPT, *words], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass


def driver_works(hb):
    """The driver kept as the one that works here, once in a boot. A port with a link, for one without may be up
    and pass nothing; and WORKS_SECONDS of it in a row, for a driver that stops the kernel under traffic, or loses
    its fast path, does so in the first minutes. An appliance with nothing in its front ports keeps none, for there
    is nothing to say that its driver works; but the start has got through by then, and is told as one that has."""
    try:
        with open(WORKS, encoding='ascii') as f:
            since = f.read().strip()
    except (OSError, ValueError):
        since = ''
    if since == KEPT_NOW:
        return
    now = time.monotonic()
    up = answers(hb) and ports_up()
    if up and linked():
        try:
            began = float(since)
        except ValueError:
            began = None
        done = began is not None and began <= now
        if done and now - began < WORKS_SECONDS:
            return
        if done:
            driver_kept('worked')
        new = KEPT_NOW if done else '%f' % now
    elif up and now >= WORKS_SECONDS:
        if since == THROUGH:
            return
        driver_kept('through')
        new = THROUGH
    else:
        try:
            os.unlink(WORKS)
        except OSError:
            pass
        return
    try:
        with open(WORKS, 'w', encoding='ascii') as f:
            f.write(new + '\n')
    except OSError:
        pass


def restarted_enough(kept, state):
    """Three restarts of the appliance in all for front ports none of which works, until one works again (check): a
    coprocessor that three have not helped would be restarted for every day. Why no more, or None."""
    if kept.get('dark_restarts', 0) < RESTARTS_PER_DAY:
        return None
    return ('%s, and %d restarts of the appliance have not brought one back - left up for somebody to look at'
            % (state, kept['dark_restarts']))


def let_go(kept, hb, boot):
    """Whether the driver has let go of the coprocessor because it was told to, in this boot's one try at front ports
    that have never worked (recover.sh ports, on the OCTEON TX), which did not end well: no stop of the fast path, and
    no reason for the restart that decide() would ask for it."""
    return bool(boot and hb and hb.get('gone') and kept.get('dark_boot') == boot and not kept.get('ports_worked'))


def decide_dark(why, seconds, minutes, kept, now, boot):
    """What to do for front ports none of which works, as decide() answers. Pure, for the tests."""
    if why is None or minutes == 0 or seconds < max(DARK_SECONDS, 60 * minutes if minutes > 1 else 0):
        return 'none', ''
    state = ('no front port has worked for %d minutes, and nothing says that the fast path has stopped: %s'
             % (seconds // 60, why))
    enough = restarted_enough(kept, state)
    if enough:
        return 'refuse', enough
    worked = bool(kept.get('ports_worked'))
    tried = kept.get('dark_boot') == boot or (bool(kept.get('dark_tried')) and not worked)
    recent = [t for t in kept.get('recoveries', []) if now - t < DAY]
    if minutes == 1 and not tried and len(recent) < RECOVERIES_PER_DAY:
        return 'recover', state + ' - taking the coprocessor up again in place, as XGS: Settings says'
    if not worked:
        return 'none', state
    return restart_or_refuse(0, kept.get('restarts', []), now, state + (
        ' - restarting the appliance, as XGS: Settings says' if minutes > 1 else ', and taking the coprocessor up '
        'again in place has not brought one back - restarting the appliance' if tried else ', and the coprocessor was '
        'already taken up again %d times in 24 hours - restarting the appliance' % len(recent)), state)


def decide(hb, minutes, restarts, now, recoveries=(), failed=False):
    """What to do now, and why: ('none'|'recover'|'restart'|'refuse', reason). Pure, for the tests.
    recoveries: when the coprocessor was last taken up again; failed: the last try, for this stop,
    did not bring the fast path back."""
    if hb is None:
        return 'none', 'no heartbeat on this host'
    if minutes == 0:
        return 'none', 'the setting says to say so and nothing more'
    silent = hb.get('since_answer_ms') or 0
    if minutes == 1:
        if not hb.get('gone') and hb.get('state') != 'dead':
            return 'none', 'the fast path is %s' % hb.get('state')
        # Taken as stopped, and not yet as gone: the driver still sends it beats and frames until
        # heartbeat.gone_ms, and a fast path that answers before then needs nothing (decision row 9,
        # 2026-11-13; recover.sh's still_stopped). gone_ms is 50 s by default, 20 s past dead_ms; set
        # to dead_ms, the two come together and this is never so. A driver without the knob (None) is recovered for as before.
        gone_ms = hb.get('gone_ms')
        if not hb.get('gone') and gone_ms is not None and silent < gone_ms:
            return 'none', ('taken as stopped %d s ago; the driver takes the coprocessor as gone at %d s '
                            '(heartbeat.gone_ms), and it is taken up again only then' % (silent // 1000, gone_ms // 1000))
        what = ('the driver has taken the coprocessor as gone' if hb.get('gone') else
                'the coprocessor\'s fast path has not answered its heartbeat for %d s' % (silent // 1000))
        if failed:
            return restart_or_refuse(silent, restarts, now, '%s, and taking it up again in place did '
                                     'not bring it back - restarting the appliance' % what)
        recent = [t for t in recoveries if now - t < DAY]
        if len(recent) >= RECOVERIES_PER_DAY:
            return restart_or_refuse(silent, restarts, now, '%s, and it was already taken up again %d '
                                     'times in 24 hours - restarting the appliance' % (what, len(recent)))
        return 'recover', '%s - taking it up again in place, as XGS: Settings says' % what
    if hb.get('state') != 'dead':
        return 'none', 'the fast path is %s' % hb.get('state')
    if silent < minutes * 60000:
        return 'none', 'taken as stopped %d s ago, the setting waits %d min' % (silent // 1000, minutes)
    return restart_or_refuse(silent, restarts, now,
                             'the coprocessor\'s fast path has not answered its heartbeat for %d s - '
                             'restarting the appliance, as XGS: Settings says after %d minutes'
                             % (silent // 1000, minutes))


def log(priority, message):
    try:
        subprocess.run(['/usr/bin/logger', '-t', TAG, '-p', 'daemon.' + priority, message], timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def held(path):
    """Whether somebody holds this lock file. It is taken and let go here at once, and never made."""
    if fcntl is None:
        return False
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    finally:
        os.close(fd)
    return False


def recovering():
    """Whether recover.sh is running now: it holds its lock for as long as it runs."""
    return held(RECOVER_LOCK)


def collect_report():
    """reporter.py collect before a recovery or a restart: what went wrong found and queued, and nothing
    sent (XGS_REPORT_NO_SEND). Found first: the heartbeat's counters go with the driver's reload in
    recover.sh, or with the boot, and the report of the stop with them - reporter.py reads it from
    heartbeat.deaths, which a driver brought up again starts at 0. Nothing sent: every frame goes
    through the fast path that has stopped, so a report sent now can only fail, each after its relay's
    20 s - and until 2026-11-06, with reporting automatic, the recovery and the restart waited for that,
    up to 120 s more of the outage (#1072, F6). What is queued is sent behind a
    recovery (send_reports), and after a restart by the next boot's reporter.py boot and its cron."""
    try:
        subprocess.run([REPORTER, 'collect'], capture_output=True, timeout=FIND_SECONDS,
                       env=dict(os.environ, XGS_REPORT_NO_SEND='1'))
    except (OSError, subprocess.SubprocessError):
        pass


def send_reports():
    """reporter.py collect once a recovery has brought the fast path back, in the background so that it
    holds no later check: what collect_report queued sent as reporting is set - automatic sends it,
    manual keeps it for the page's Send - and what the recovery itself logged found."""
    try:
        subprocess.Popen([REPORTER, 'collect'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def restart(kept, now, reason, boot):
    due = kept.pop('restart_due', None)
    full = no_room(ROOM, WRITTEN[1:])
    if full:
        held_back(boot, reason, full + ', and OPNsense would start without its network. It is done within a minute of '
                  'there being room again', due)
        return
    kept['restarts'] = [t for t in kept.get('restarts', []) if now - t < DAY] + [now]
    # this boot's restart asked for: the next minute's check, while the stop hooks still run, leaves it
    kept['restarting'] = boot
    failure = save_state(kept)
    if failure:
        held_back(boot, reason, UNCOUNTED % (STATE, failure))
        return
    log('warning', reason)
    # the report found and queued before the boot takes the counters, and sent from the next one
    collect_report()
    if not came_up():
        driver_kept('dark', MODULE % TAG, 'next')
    subprocess.Popen([REBOOT], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


UNCOUNTED = 'it could not be noted in %s (%s), and nothing would limit how often it is done'


def members(group):
    """The pids of process group group's processes that still run - a zombie its stopped parent has not
    reaped runs no more - as ps(1) lists them; None when it could not be read."""
    try:
        done = subprocess.run(['/bin/ps', '-A', '-o', 'pid=', '-o', 'pgid=', '-o', 'stat='],
                              capture_output=True, text=True, errors='replace', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    pids = []
    for line in done.stdout.splitlines():
        words = line.split()
        if len(words) == 3 and words[0].isdigit() and words[1] == str(group) and \
                not words[2].startswith('Z'):
            pids.append(int(words[0]))
    return pids


def end_recovery(group, grace=GROUP_GRACE):
    """recover.sh ended at its cap, all of it. It runs in a session of its own, so group - the process
    this check started - leads its process group, and is lockf: recover.sh runs itself again under
    lockf at its top, and lockf holds the lock its child, recover.sh, does not. lockf is
    stopped where it is, so that it can neither let the lock go nor reap; every other process of the
    group is killed, again and again, until none is left; and lockf last. So the lock is free only once
    nothing of the recovery runs, and no second recovery - this check's next minute, one by hand - and
    no watch of feeder.py's (recovering()) takes the recovery for over while a step of it still runs.
    Lines for the log: none, or the processes still there after grace - in a kernel call that has not
    returned - whose lock goes with lockf all the same: held on, it would keep every later recovery, and
    the watch, away for the rest of the boot. With ps not read, the group is killed at once."""
    try:
        os.kill(group, signal.SIGSTOP)
    except OSError:
        pass
    end = time.monotonic() + grace
    while True:
        found = members(group)
        left = [pid for pid in found or [] if pid != group]
        if not left or time.monotonic() >= end:
            break
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        time.sleep(0.2)
    try:
        os.killpg(group, signal.SIGKILL)
    except OSError:
        pass
    if not left:
        return []
    return ['recover.sh\'s process(es) %s still there %d s after they were killed, in a kernel call: its '
            'lock let go with lockf all the same' % (' '.join(str(pid) for pid in left), grace)]


def write_waits(group, why):
    """What a recovery waits in written to the log while it still waits (waits.py, #984): its processes,
    configd's and Unbound's, with their kernel stacks. Before end_recovery, which leaves none of them to
    ask. recover.sh has the same written for a step of its that is late; this is for whatever kept the
    whole of it past its cap. One that takes longer than WAITS_SECONDS is ended, and the recovery is
    ended all the same."""
    try:
        subprocess.run([WAITS, 'now', TAG, str(group), RECOVER_STEP, why], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=WAITS_SECONDS)
    except (OSError, subprocess.SubprocessError):
        pass


def lacks():
    """What the front ports' interfaces are without of their configuration (whole.py, 3), its lines; none
    where nothing is missing that was there before the recovery, and where it cannot be told."""
    try:
        done = subprocess.run([WHOLE, RECOVER_LACKED], capture_output=True, text=True, errors='replace', timeout=60,
                              stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return []
    return done.stdout.splitlines() if done.returncode == 3 else []


def ids_again():
    """The Intrusion Detection started again behind a recovery that was ended whole at its cap: recover.sh stops
    it before the driver goes, and starts it at its end or as it leaves, which a kill does not let it do. In the
    background, and nothing is done where it was not stopped (ids-ports.sh)."""
    try:
        subprocess.Popen(['/bin/sh', IDS_PORTS], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def run_recover(seconds=None, ports=False):
    """recover.sh run to its end, or for RECOVER_SECONDS: (the lines it said, whether it took the
    coprocessor up again). What it said before it was stopped is kept too (#985): on 2026-11-02 a run
    stopped at 900 s left only "did not finish", and not which of its steps it had been waiting in.
    communicate() keeps those lines when its time runs out, and gives them all when it is asked again -
    with what came after, up to the end of the recovery.

    In a session and a process group of its own, and ended whole at the cap (end_recovery). Until
    2026-11-06 subprocess.run's timeout killed its direct child alone - lockf, which recover.sh had
    become - and recover.sh carried on under no lock, in the middle of a driver's reload or of
    OPNsense's, while this check restarted the appliance or a later one could start a second recovery
    (#1072, F7).

    Its stderr with its stdout, in the order they came: what kldunload, devctl or lockf said of why a
    step failed is said nowhere else. Until 2026-11-06 it was read and thrown away (the review's F13)."""
    try:
        child = subprocess.Popen([RECOVER, 'ports'] if ports else [RECOVER], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, errors='replace', start_new_session=True)
    except (OSError, subprocess.SubprocessError) as failure:
        return ['recover.sh did not finish: %s' % failure], False
    with child:
        try:
            said, _ = child.communicate(timeout=seconds or RECOVER_SECONDS)
        except subprocess.TimeoutExpired as failure:
            write_waits(child.pid, 'recover.sh has run for %d s and is ended now' % (seconds or RECOVER_SECONDS))
            left = end_recovery(child.pid)
            ids_again()
            try:
                said, _ = child.communicate(timeout=5)
            except subprocess.TimeoutExpired as late:
                # its output still held open by something outside the group: what came is kept
                said = late.stdout or b''
            if isinstance(said, bytes):
                said = said.decode('utf-8', 'replace')
            ended = '' if left else '; every process of it ended, its lock last'
            return said.splitlines() + ['recover.sh did not finish: %s%s' % (failure, ended)] + left, False
    return said.splitlines(), child.returncode == 0


def last_word(lines):
    """Why a recovery ended, by recover.sh's last line of its own - its lines of what another program said begin
    with two spaces - or ''."""
    said = [line.partition(' ')[2] if STAMPED.match(line) else line for line in lines]
    return next((text for text in reversed(said) if text and not text.startswith(' ')),
                '').replace('; not taken up in place', '')


def unfinished(lines, hb):
    """What is said of a recovery that failed while the fast path answers, or None where it does not: the
    heartbeat, all that decide() has, says then that nothing is wrong, and until 2026-12-28 such a recovery
    stood in its own lines alone (#1502). An error line, where the others here are warnings: it is what
    makes the problem report."""
    if hb is None or hb.get('gone') or hb.get('state') not in ('alive', 'off'):
        return None
    why = last_word(lines)
    return ('taking the coprocessor up again in place did not finish, though %s%s. The front ports may be '
            'without a part of their addresses, bridges or rules until the appliance is restarted'
            % ('the fast path answers' if hb['state'] == 'alive' else 'nothing says that it has stopped',
               ': ' + why if why else ''))


def failed_now(kept, hb, boot):
    """Whether the last recovery failed for the stop going on now: the same boot, and no answer
    from the fast path since (its deaths counter as it was then)."""
    f = kept.get('recover_failed') or {}
    return bool(f) and f.get('boot') == boot and f.get('deaths') == (hb or {}).get('deaths')


def check_lock():
    """This check's lock, kept open until the process ends; None while another check holds it."""
    if fcntl is None:
        return -1
    fd = os.open(CHECK_LOCK, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


def check():
    if check_lock() is None or recovering():
        return 0
    hb = heartbeat()
    came_up()
    minutes = setting()
    kept = load_state()
    now = int(time.time())
    boot = boot_time()
    # A restart asked for in this boot is under way: a reboot's stop hooks can take minutes (the kernel
    # follower's alone up to ten), and until 2026-11-06 the next minute's check found the same stop and
    # asked for another - two restarts counted against the day's three.
    if boot and kept.get('restarting') == boot:
        return 0
    # A restart held back on a full disk, for front ports that a recovery left without a part of their configuration:
    # the fast path answers, and nothing below would find it again. Made once there is room, if it is still so.
    if boot and kept.get('held_boot') == boot and 'restart_due' in kept and not no_room(ROOM, WRITTEN[1:]):
        if lacks():
            restart(kept, now, kept['restart_due'], boot)
            return 0
        kept.pop('restart_due')
        save_state(kept)
    if let_go(kept, hb, boot):
        return 0
    action, reason = decide(hb, minutes, kept.get('restarts', []), now,
                            kept.get('recoveries', []), failed_now(kept, hb, boot))
    ports = False
    if action == 'none':
        if answers(hb):
            turns.look(TAG)
        driver_works(hb)
        if hb and (not kept.get('ports_worked') or 'dark_tried' in kept or 'dark_restarts' in kept) and ports_up():
            kept['ports_worked'] = now
            for gone in ('dark_boot', 'dark_tried', 'dark_restarts'):
                kept.pop(gone, None)
            save_state(kept)
        why = dark(hb)
        action, reason = decide_dark(why, dark_for(why), minutes, kept, now, boot)
        # An owner who updates an appliance without front ports does it over MGMT: neither cuts that. The next
        # minute's check asks again.
        if action in ('recover', 'restart') and held(UPDATE_LOCK):
            return 0
        ports = action == 'recover'
        if action == 'restart':
            kept['dark_restarts'] = kept.get('dark_restarts', 0) + 1
    if action == 'refuse':
        if kept.get('refused_boot') != boot:
            log('warning', reason)
            kept['refused_boot'] = boot
            save_state(kept)
        return 0
    if action == 'restart':
        restart(kept, now, reason, boot)
        return 0
    if action != 'recover':
        return 0
    if ports:
        kept['dark_boot'] = boot
        kept['dark_tried'] = now
    kept['recoveries'] = [t for t in kept.get('recoveries', []) if now - t < DAY] + [now]
    for gone in ('recover_failed', 'held_boot', 'restart_due'):
        kept.pop(gone, None)
    with reserve() as opened:
        full = no_room(LEAST)
        if full:
            held_back(boot, reason, full + ', and OPNsense would give the front ports no address. It is done within a '
                      'minute of there being room again')
            return 0
        failure = save_state(kept)
        if failure:
            held_back(boot, reason, UNCOUNTED % (STATE, failure))
            return 0
        log('warning', reason + ('. The disk is full: room is taken for it from what ZFS keeps back' if opened else ''))
        # the stop's report found before the recovery, which reloads the driver and its counters, and sent
        # behind it, through the fast path it brought back
        collect_report()
        lines, ok = run_recover(ports=True) if ports else run_recover()
        for line in lines[-20:]:
            log('notice', 'recover: ' + line)
    if ok:
        # The fast path came back by itself before anything was restarted (recover.sh's still_stopped):
        # not a recovery, so not one of the day's RECOVERIES_PER_DAY. Nor this boot's one try for front ports none
        # of which works, whose minutes begin anew.
        if any(line.endswith('nothing restarted') for line in lines):
            kept = load_state()
            kept['recoveries'] = [t for t in kept.get('recoveries', []) if t != now]
            if ports:
                kept.pop('dark_boot', None)
                kept.pop('dark_tried', None)
                dark_for(None)
            save_state(kept)
        # An error line, as in unfinished(): it makes a problem report of it.
        if any(line.endswith(RELOAD_SHORT) for line in lines):
            log('err', 'the coprocessor was taken up again in place, but OPNsense\'s reload of its interfaces did not '
                'finish. The front ports have what they had before; MGMT, the tunnels and the services were not '
                'looked at, and the console\'s "Reload all services" sets them up again')
        send_reports()
        return 0
    # Not back: this stop is restarted for, now - the next check would only find it the same.
    hb = heartbeat()
    kept = load_state()
    kept['recover_failed'] = {'boot': boot, 'deaths': (hb or {}).get('deaths'), 'at': now}
    save_state(kept)
    if ports and not kept.get('ports_worked'):
        log('warning', 'taking the coprocessor up again in place has not brought a front port up. None has ever worked '
            'on this appliance, so it is neither restarted for them nor is this tried again')
        return 0
    action, reason = decide(hb or {'state': 'dead', 'gone': True}, minutes, kept.get('restarts', []),
                            int(time.time()), kept.get('recoveries', []), True)
    said = [line for line in lines if line.endswith((NO_PORTS, NOT_WHOLE))]
    left = unfinished(lines, hb)
    what = 'taking the coprocessor up again in place '
    state = None
    if action == 'none' and said:
        # recover.sh's reason with it: the appliance is restarted behind this line, and on an XGS 136 the
        # one with the reason did not reach the log before that (2026-12-28).
        whole = said[-1].endswith(NOT_WHOLE)
        why = said[-1][:-len(NOT_WHOLE if whole else NO_PORTS)].partition(' ')[2].rstrip('; ')
        why = '; '.join(line.partition('missing: ')[2] for line in lines if '  missing: ' in line) if whole else why
        state = what + ('left the front ports without a part of their configuration' if whole else
                        'left no front port working') + (': ' + why if why else '')
    elif action == 'none' and left:
        # recover.sh had no word on it: it was ended at its cap, or stopped before it looked
        found = lacks()
        if found:
            state = what + ('did not finish, and left the front ports without a part of their configuration: '
                            + '; '.join(found[:12]))
        elif ports:
            state = what + 'has not brought a front port back: ' + (last_word(lines) or 'nothing said why')
    if state:
        action, reason = restart_or_refuse(0, kept.get('restarts', []), int(time.time()),
                                           state + ' - restarting the appliance', state)
    elif action == 'none' and left:
        log('err', left)
        send_reports()
    if action == 'restart':
        if ports:
            kept['dark_restarts'] = kept.get('dark_restarts', 0) + 1
        if state:
            kept['restart_due'] = reason        # for held_back: the next check would not find it
        restart(kept, int(time.time()), reason, boot)
    elif action == 'refuse' and kept.get('refused_boot') != boot:
        log('warning', reason)
        kept['refused_boot'] = boot
        save_state(kept)
    return 0


def stopping():
    """An orderly stop. With a front port working the start of the driver got through; with none, or with a fast
    path that does not answer, it is one of those after which the driver that last worked is taken again."""
    if answers(heartbeat()) and ports_up():
        driver_kept('through')
    return 0


def keep():
    """The driver that works, kept with its sources before an installer writes another one over both. Where no
    boot hook wrote down which one it loaded, as those of a release before driver-kept.sh do not, it is the file
    of the driver's own name, if nothing has written that since the boot."""
    if time.monotonic() < WORKS_SECONDS or not (answers(heartbeat()) and ports_up() and linked()):
        return 0
    booted = re.search(r'\bsec = (\d+)', sysctl('kern.boottime') or '')
    try:
        if booted and os.stat(MODULE % TAG).st_mtime < int(booted.group(1)):
            driver_kept('loaded', MODULE % TAG)
    except OSError:
        pass
    driver_kept('worked')
    return 0


def show():
    hb = heartbeat()
    minutes = setting()
    kept = load_state()
    now = int(time.time())
    if let_go(kept, hb, boot_time()):
        action, reason = 'none', ('no front port has ever worked on this appliance, and taking the coprocessor up again '
                                  'for them has not brought one up: left as it is until the appliance is restarted')
    else:
        action, reason = decide(hb, minutes, kept.get('restarts', []), now, kept.get('recoveries', []),
                                failed_now(kept, hb, boot_time()))
    why = dark(hb) if action == 'none' else None
    if why:
        try:
            with open(DARK, encoding='ascii') as f:
                seconds = max(0, time.monotonic() - float(f.read().split()[0]))
        except (IndexError, OSError, ValueError):
            seconds = 0
        action, reason = decide_dark(why, seconds, minutes, kept, now, boot_time())
        reason = reason or 'no front port works, for %d s so far: %s' % (seconds, why)
    print(json.dumps({'heartbeat': hb, 'setting': minutes, 'restart_after_min': minutes if minutes > 1 else 0,
                      'now': 'recovering' if recovering() else action, 'why': reason,
                      'restarts_24h': len([t for t in kept.get('restarts', []) if now - t < DAY]),
                      'recoveries_24h': len([t for t in kept.get('recoveries', []) if now - t < DAY])}))
    return 0


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    if what == 'check':
        sys.exit(check())
    if what == 'show':
        sys.exit(show())
    if what == 'stopping':
        sys.exit(stopping())
    if what == 'keep':
        sys.exit(keep())
    print(__doc__.split('\n\n')[1], file=sys.stderr)
    print('fastpath.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', file=sys.stderr)
    sys.exit(64)
