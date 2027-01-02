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
netmap's queue in front of the Intrusion Detection in IPS mode, made as long as there is room for each time
Suricata starts.

    ids_queue.py          set it, with one line in the log where it changed
    ids_queue.py --plan   what it would set and why, printed; nothing is written
    ids_queue.py --own    FreeBSD's own values back, for a Suricata that starts without this (uninstall.sh)

WHY. In IPS mode Suricata reads a port through netmap. A port without a netmap adapter of its own gets the
emulated one: oxips0, where the coprocessor hands over what "Inspect, then hardware" inspects, always, and
every front port but the XGS 136's with hw.npuep.netmap=1. That adapter puts each frame into a queue, and drops
what comes while dev.netmap.generic_ringsize frames wait in it (sys/dev/netmap/netmap_generic.c; counted in
the interface's Idrop, netstat -id, and nowhere else). FreeBSD's 1,024 frames are 14 to 22 ms of what the XGS
136's fast path hands over under load, 47,000 to 72,000 a second, so whatever holds Suricata for longer costs
frames of connections that are being inspected. Measured on the XGS 136 on 2027-01-02, one load after the other: 8,790 of
9,402,043 lost with 1,024, 915 of 8,094,536 with 2,048, none of 8,349,116 with 4,096, and 10,928 of 8,113,397
with 1,024 again.

THE ROOM. Suricata opens each ring of a port both ways, and as many of its host side, so a port takes four
times dev.netmap.generic_rings rings, each with a buffer a frame, out of dev.netmap.buf_num (163,840 by
default) for everything that uses netmap. Where its last port finds none left Suricata ends, ten seconds after
its start ("Cannot allocate memory": nine ports and oxips0 with 4,096 frames, XGS 136). So no more than half of
them is ever asked for: 4,096 frames for up to five ports with a ring each, 2,048 for up to ten, or with more
rings for fewer; and FreeBSD's own 1,024 beyond that, as before. A ring is one object of dev.netmap.ring_size
bytes as well, and FreeBSD's 36,864 hold 2,048 frames; 4,096 take twice that. netmap takes a new size only
while nobody has it open, so where something besides Suricata does, FreeBSD's own values stay.

WHEN. Before every start and restart, from rc.subr (/usr/local/etc/rc.conf.d/suricata), not at the boot or
with this plugin's settings alone: how many ports Suricata reads is chosen on the Intrusion Detection's own
page, and a queue that fitted three may not fit eight.

AN OWNER'S OWN. Where System: Settings: Tunables has a row for dev.netmap.generic_ringsize or
dev.netmap.ring_size, both stay as they are.

It never fails a start: whatever it cannot read or set leaves what was there, and its exit status is 0.
"""
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import xgs_config  # noqa: E402

TAG = 'xgs-ids-queue'
SURICATA = '/usr/local/etc/suricata'
QUEUE = 'dev.netmap.generic_ringsize'
OBJECT = 'dev.netmap.ring_size'
OWN = (1024, 36864)                         # FreeBSD's: frames in a queue, and bytes of a ring's object
CHOICES = ((4096, 73728), (2048, 36864))    # the longest first, each with the object its ring needs
OTHER = 65536       # the buffers a network card of another driver is taken to need: 8 rings of 2,048, four times


def run(argv):
    """What a command prints, or None where it did not run or did not end well."""
    try:
        out = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


def sysctl_int(name):
    """A sysctl's number, or None where there is none of that name."""
    try:
        return int((run(['/sbin/sysctl', '-n', name]) or '').split()[0])
    except (ValueError, IndexError):
        return None


def sysctl_set(name, value):
    """Whether the kernel took the value: it reads so afterwards."""
    return run(['/sbin/sysctl', '%s=%d' % (name, value)]) is not None and sysctl_int(name) == value


def interfaces(text):
    """The interfaces one of Suricata's files has it read through netmap, each once and without the ^ of its
    host side: the netmap list of suricata.yaml, and the dotted keys of an included file."""
    names = []
    inside = False
    for line in text.splitlines():
        if re.match(r'[^\s#-]', line):
            inside = line.startswith('netmap:')
        m = re.match(r'netmap\.\d+\.interface:\s*(\S+)', line) or \
            (re.match(r'\s*-\s+interface:\s*(\S+)', line) if inside else None)
        name = m.group(1).strip('\'"').rstrip('^') if m else ''
        if name and name != 'default' and name not in names:
            names.append(name)
    return names


def configured(folder=SURICATA):
    """Those of suricata.yaml and of everything in conf.d beside it, which it includes."""
    names = []
    for path in [os.path.join(folder, 'suricata.yaml')] + sorted(glob.glob(os.path.join(folder, 'conf.d', '*.yaml'))):
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                names += [n for n in interfaces(f.read()) if n not in names]
        except OSError:
            continue
    return names


def own_adapter(name, read=sysctl_int):
    """The buffers a port with a netmap adapter of its own takes, whose rings no setting of this changes, or
    None for an emulated one: the XGS 136's with hw.npuep.netmap=1 as its driver publishes them, and a
    network card of FreeBSD's iflib, whose rings are not asked for, as the most it may take."""
    m = re.match(r'([a-z]+)(\d+)$', name)
    if not m:
        return None
    if m.group(1) == 'npup':
        rings = read('dev.npuep.0.giu.netmap_port.Port%s.rings' % m.group(2))
        return None if rings is None else 4 * rings * (read('dev.npuep.0.giu.netmap_slots') or 1024)
    return OTHER if read('dev.%s.%s.iflib.tx_abdicate' % m.groups()) is not None else None


def choose(emulated, taken, rings, buffers):
    """The queue's frames and its ring's object in bytes, for so many emulated ports with so many rings each,
    beside what the ports with an adapter of their own take."""
    for frames, size in CHOICES:
        if emulated and taken + emulated * 4 * rings * frames <= buffers // 2:
            return frames, size
    return OWN


def owners(root):
    """Whether System: Settings: Tunables holds a value for either of the two."""
    for item in root.findall('sysctl/item') if root is not None else []:
        if (item.findtext('tunable') or '').strip() in (QUEUE, OBJECT) and \
                (item.findtext('value') or '').strip() not in ('', 'default'):
            return True
    return False


def others():
    """Whether something besides Suricata has netmap open, or that cannot be told."""
    pids = run(['/usr/bin/fuser', '/dev/netmap'])
    if pids is None:
        return True
    for pid in re.findall(r'\d+', pids):
        name = (run(['/bin/ps', '-o', 'comm=', '-p', pid]) or '').strip()
        if name and not name.lower().startswith('suricata'):
            return True
    return False


def plan(root, names, read=sysctl_int, shared=others):
    """(frames, bytes, why), or (None, None, why) where nothing is to be set."""
    if not names:
        return None, None, 'Suricata is given no interface to read through netmap'
    if owners(root):
        return None, None, 'set by System: Settings: Tunables'
    rings, buffers = read('dev.netmap.generic_rings'), read('dev.netmap.buf_num')
    if read(QUEUE) is None or read(OBJECT) is None or not rings or not buffers:
        return None, None, 'this kernel has no such setting'
    own = [own_adapter(n, read) for n in names]
    emulated = own.count(None)
    if emulated == 0:
        return None, None, 'every port has a netmap adapter of its own'
    if shared():
        return OWN + ('something else uses netmap as well',)
    frames, size = choose(emulated, sum(n for n in own if n), rings, buffers)
    return frames, size, '%d port%s with %d ring%s each' % (emulated, '' if emulated == 1 else 's', rings, '' if rings == 1 else 's')


def put(frames, size, read=sysctl_int, write=sysctl_set):
    """Set the two, the object first, as a queue longer than its ring's object has room for keeps Suricata
    from starting. Returns the frames in the end; where the object was refused, FreeBSD's own."""
    if read(OBJECT) != size and not write(OBJECT, size) and (read(OBJECT) or 0) < size:
        frames = OWN[0]
    if read(QUEUE) != frames and not write(QUEUE, frames):
        return read(QUEUE)
    return frames


def main(argv):
    before, root = sysctl_int(QUEUE), xgs_config.root()
    if '--own' in argv:
        if before is not None and not owners(root):
            put(*OWN)
        return 0
    frames, size, why = plan(root, configured())
    if '--plan' in argv:
        print('%s: %s' % ('left as it is, %s frames' % before if frames is None else '%d frames' % frames, why))
        return 0
    if frames is None:
        return 0
    now = put(frames, size)
    if now != before:
        run(['/usr/bin/logger', '-t', TAG, '-p', 'daemon.notice',
             'netmap\'s queue in front of the Intrusion Detection: %s frames a ring, %s before (%s)' % (now, before, why)])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
