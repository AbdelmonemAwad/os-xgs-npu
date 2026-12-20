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
"""A support bundle: what somebody helping with this appliance needs, cleaned, in one file.

    bundle.py      write the bundle and print {"file", "size", "items", "data"} - data is the
                   .tar.gz in base64, which the Problem Reports page hands to the browser to save

WHAT IS IN IT. The coprocessor's state as the pages read it (status, its software with the U-Boot
match check, its own Linux with its memory's error counters, ports, transceivers, IPsec, the updater), the driver's sysctls and loader tunables and the kernel's modules, the boot messages and what the early boot hooks decided this boot, the plugin's own
lines from the system log, what the coprocessor printed on its console, the network interfaces and their counters, the switch's frame limit,
OPNsense's version and the reports already held - each a text file, every one put through the
Problem Reports cleaner first (reporter.Scrubber): addresses, MACs, serial numbers, the host and
domain names, e-mail addresses, keys and fingerprints are replaced before anything is written. The
modules' own serial numbers are taken out of the transceivers file before that, because they are
not shaped like anything the cleaner looks for.

WHAT IS NOT. The configuration, its backups, certificates and keys, any password: nothing is read
from /conf except the host and domain names the cleaner needs in order to remove them. The bundle
is made on request only, kept nowhere on the appliance, and sent nowhere - the owner saves it and
decides whom to give it to.
"""

import base64
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import reporter  # noqa: E402

XGS = '/usr/local/opnsense/scripts/xgs'
SENSORS = '/usr/local/sbin/xgs3300-sensors'
LOG = '/var/log/system/latest.log'
# The XGS section's own log: syslog-ng writes a line its filter takes there and NOT to the system
# log (templates/OPNsense/Syslog/local/xgs.conf), so octep, npuep, npuctl and every xgs- tag the
# filter names were missing from this bundle once that filter came (2026-10-17), and eight more
# tags once it named them all (2026-10-28).
XGS_LOG = '/var/log/xgs/latest.log'
CONSOLE_LOG = '/var/log/xgs/npu-console.log'
# The coprocessor's own log as it reaches this host over the management link, a file a day
# (etc/syslog-ng.conf.d/xgs-coprocessor.conf, 2026-10-28).
COPROCESSOR_LOGS = '/var/log/xgs/coprocessor'
# A tag is taken anywhere in a line. os-frontpanel logs as "front-panel": its rc script from its
# first release, its screen client and its menu since its 1.0.10. "frontpanel" takes the lines that
# name the plugin, its self-update's among them. An older plugin's client and menu logged under it,
# and OPNsense's NTP filter, program("ntp"), files those lines in the NTP log, which is not read here.
TAGS = ('octep', 'npuep', 'npuctl', 'xgs-', 'linkhealth', 'fanctl', 'front-panel', 'frontpanel', 'netreport')


def command(argv, timeout=60):
    try:
        done = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=timeout)
        return done.stdout + (('\n[stderr]\n' + done.stderr) if done.stderr.strip() else '')
    except (OSError, subprocess.SubprocessError) as failure:
        return '[could not run %s: %s]\n' % (' '.join(argv), failure)


def pretty(text):
    try:
        return json.dumps(json.loads(text), indent=2) + '\n'
    except ValueError:
        return text


def transceivers():
    """The cages as last read, without the modules' serial numbers."""
    try:
        with open('/var/db/os-xgs-npu/transceivers.json', 'r') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return '[not read yet]\n'
    for module in data.get('modules') or []:
        module.pop('serial', None)
    return json.dumps(data, indent=2) + '\n'


def our_log_lines(limit=3000):
    """The plugins' lines from the system log and the XGS log, in time order: each line's second
    field is its RFC 5424 time, which sorts as text."""
    lines, missing = [], []
    for name in (LOG, XGS_LOG):
        try:
            with open(name, 'r', errors='replace') as handle:
                for line in handle:
                    if any(tag in line for tag in TAGS):
                        lines.append(line)
        except OSError:
            missing.append(name)
    if len(missing) == 2:
        return '[no system log at %s, and no XGS log at %s]\n' % (LOG, XGS_LOG)
    lines.sort(key=lambda line: line.split(' ', 2)[1] if line.count(' ') >= 2 else '')
    return ''.join(lines[-limit:])


EARLY_TAGS = ('npuctl:', 'npuep:', 'octep:', 'xgs-assign:', 'mgmt-link:')
# OPNsense stamps each line of the message buffer with the seconds since boot, "[8] npuctl: ..."
# (kern.msgbuf_show_timestamp); a tag is read after it
STAMP = re.compile(r'^\[[0-9.]+\] ')
EARLY_FILES = ('/var/log/octep-bringup.log', '/var/log/xgs-assign.log')


def early_boot(limit=400):
    """What the early boot hooks decided this boot. They run before syslog-ng, so their logger lines
    reach no log; what they print on the console stays in the kernel's message buffer, which dmesg -a
    reads and plain dmesg does not (#1045, since 2026-11-21). With them, the files 08-octep and
    30-xgs-assign write, their last lines."""
    out = ["== the early hooks' lines of this boot, from the console (dmesg -a)\n"]
    boot = command(['/sbin/dmesg', '-a']).split('---<<BOOT>>---')[-1]
    lines = [line + '\n' for line in boot.splitlines() if STAMP.sub('', line).startswith(EARLY_TAGS)]
    if lines:
        out += lines[-limit:]
    elif 'Copyright (c) 1992-' not in boot:
        # a box up long enough has its message buffer past this boot's start, hooks and all
        out.append('[the message buffer no longer holds the start of this boot]\n')
    else:
        out.append('[none in this boot]\n')
    for name in EARLY_FILES:
        out.append('\n== %s, its last %d lines\n' % (name, limit // 4))
        try:
            with open(name, 'r', errors='replace') as handle:
                out += handle.readlines()[-(limit // 4):] or ['[empty]\n']
        except OSError:
            out.append('[not there]\n')
    return ''.join(out)


def console_log_tail(limit=262144):
    """The last LIMIT bytes of the coprocessor's console log, the older file first if it is short."""
    text = b''
    for path in (CONSOLE_LOG + '.1', CONSOLE_LOG):
        try:
            with open(path, 'rb') as handle:
                text += handle.read()
        except OSError:
            pass
    if not text:
        return '[no console log at %s]\n' % CONSOLE_LOG
    return text[-limit:].decode('utf-8', errors='replace').replace('\r', '').replace('\x1b', '')


def coprocessor_log_tail(limit=262144):
    """The last LIMIT bytes of the coprocessor's own log: today's file, and the day before's while
    today's is short."""
    try:
        days = sorted(name for name in os.listdir(COPROCESSOR_LOGS)
                      if name.startswith('coprocessor_') and name.endswith('.log'))
    except OSError:
        days = []
    text = b''
    for name in reversed(days[-2:]):
        if len(text) >= limit:
            break
        try:
            with open(os.path.join(COPROCESSOR_LOGS, name), 'rb') as handle:
                text = handle.read() + text
        except OSError:
            pass
    if not text:
        return '[no coprocessor log in %s]\n' % COPROCESSOR_LOGS
    return text[-limit:].decode('utf-8', errors='replace')


def driver_tree():
    """The running family's driver: its sysctl tree, and its loader tunables as the kernel's environment
    has them. The tunables (hw.npuep.*, hw.octep.*) are TUNABLE_INT, read at the driver's load and no
    sysctl node: until 2026-11-22 this asked sysctl for them and for the other family's tree, and an XGS
    87's bundle had three "unknown oid" lines and no tunable. Both families where board.sh says neither."""
    words = command(['/bin/sh', XGS + '/board.sh'], timeout=10).split()
    drivers = {'octeontx': ['octep'], 'armada': ['npuep']}.get(words[1] if len(words) > 1 else '',
                                                               ['octep', 'npuep'])
    text = command(['/sbin/sysctl', '-e'] + ['dev.' + d for d in drivers])
    prefixes = tuple('hw.%s.' % d for d in drivers)
    tunables = [l for l in command(['/bin/kenv'], timeout=10).splitlines() if l.startswith(prefixes)]
    return text + '\n[loader tunables, from kenv]\n' + ('\n'.join(tunables) if tunables else '[none set]') + '\n'


ECC_ALERT = '/var/db/os-xgs-npu/ecc-alert.json'


def ecc_alert():
    """The last memory alert health.py wrote; until 2026-11-22 a cat's "No such file" where none was ever
    written, as if reading it had failed."""
    if not os.path.exists(ECC_ALERT):
        return '[no memory alert recorded]\n'
    return pretty(command(['/bin/cat', ECC_ALERT]))


def items():
    """(name, text) for every file in the bundle, in the order they are listed."""
    return [
        ('versions.txt', command(['/usr/local/sbin/opnsense-version']) + command(['/usr/bin/uname', '-a']) +
         command(['/bin/cat', '/usr/local/share/os-xgs-npu/installed.json'])),
        ('system.json', json.dumps(reporter.system_block(), indent=2) + '\n'),
        ('status.json', pretty(command([XGS + '/status.py']))),
        # The coprocessor as XGS: Overview last read it - its software, its boot firmware and when
        # that was built, its chips and its flash - without asking it again (scripts/xgs/coprocessor.py).
        ('coprocessor.json', pretty(command([XGS + '/coprocessor.py', 'show']))),
        # Its own Linux as the Overview last read it every five minutes - up for how long, its load,
        # its memory and its memory's error counters (EDAC) - and the last memory alert
        # (scripts/xgs/health.py), without asking it again.
        ('coprocessor-health.json', pretty(command([XGS + '/health.py', 'show']))),
        ('coprocessor-ecc-alert.json', ecc_alert()),
        ('ports.json', pretty(command([XGS + '/portmap.py']))),
        ('transceivers.json', transceivers()),
        ('ipsec.json', pretty(command([XGS + '/ipsec.py']))),
        ('updates.json', pretty(command([XGS + '/update.py', 'status']))),
        ('reports.json', pretty(command([XGS + '/reporter.py', 'list']))),
        ('watchdog.txt', command(['/bin/sh', XGS + '/watchdog.sh', 'status'])),
        ('reset-reason.json', pretty(command([XGS + '/reset_reason.py', 'show']))),
        # The feeder watcher's record: the coprocessor's uptime and its feeder's state as last asked,
        # and each correction made (scripts/xgs/feeder.py, which says this bundle has it).
        ('feeder.json', pretty(command(['/bin/cat', '/var/db/os-xgs-npu/feeder.json']))),
        ('sysctl-driver.txt', driver_tree()),
        ('kldstat.txt', command(['/sbin/kldstat', '-v'])),
        ('dmesg.txt', command(['/sbin/dmesg'])),
        ('early-boot.txt', early_boot()),
        ('ifconfig.txt', command(['/sbin/ifconfig', '-a'])),
        # Interfaces whose subnets overlap, and which one the system keeps each subnet's route on:
        # the one applied last answers nothing from it (issue 911, scripts/xgs/subnets.py).
        ('subnets.json', pretty(command([XGS + '/subnets.py']))),
        # Each interface's packets, bytes, errors and drops, in and out: where frames go missing,
        # which ifconfig does not show (an XGS 107 losing most of its traffic, 2026-10-24).
        ('netstat-interfaces.txt', command(['/usr/bin/netstat', '-i', '-b', '-d', '-n', '-W'])),
        # What the switch's frame limit was set to at this boot (scripts/xgs/switch-jumbo.sh).
        ('switch-jumbo.txt', command(['/bin/cat', '/var/db/os-xgs-npu/switch-jumbo.state'])),
        # The XGS 3300's sensor bank: temperatures, fans, the power supplies and the reset flags
        # (tools/sensors/xgs3300-sensors.c). The other boards have no such tool.
        ('sensors.txt', command([SENSORS]) if os.access(SENSORS, os.X_OK) else '[no sensor bank on this board]\n'),
        ('log-plugin-lines.txt', our_log_lines()),
        # What the coprocessor printed on its console (scripts/xgs/console_log.py): its last words
        # when it failed or restarted on its own (#454, #768).
        ('coprocessor-console.txt', console_log_tail()),
        # Its own log, every line its syslogd wrote since this host told its forwarder where to send
        # (scripts/xgs/npu-log.sh): the same last words, with their times and their writers.
        ('coprocessor-log.txt', coprocessor_log_tail()),
    ]


def main():
    clean = reporter.Scrubber()
    stamp = time.strftime('%Y%m%d-%H%M%S')
    name = 'xgs-support-%s.tar.gz' % stamp
    folder = 'xgs-support-%s' % stamp
    buffer = io.BytesIO()
    listed = []
    with tarfile.open(fileobj=buffer, mode='w:gz') as tar:
        for filename, text in items():
            data = clean(text).encode('utf-8', 'replace')
            info = tarfile.TarInfo('%s/%s' % (folder, filename))
            info.size = len(data)
            info.mtime = int(time.time())
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))
            listed.append({'name': filename, 'bytes': len(data)})
        readme = ('A support bundle from an appliance running os-xgs-npu, made %s.\n'
                  'Addresses, MACs, serial numbers, host and domain names, e-mail addresses, keys and\n'
                  'fingerprints were replaced before anything was written. No configuration, password,\n'
                  'certificate or key is in it.\n' % time.strftime('%Y-%m-%d %H:%M:%S %Z')).encode('utf-8')
        info = tarfile.TarInfo('%s/README.txt' % folder)
        info.size = len(readme)
        info.mtime = int(time.time())
        info.mode = 0o644
        tar.addfile(info, io.BytesIO(readme))
    blob = buffer.getvalue()
    print(json.dumps({'file': name, 'size': len(blob), 'items': listed,
                      'data': base64.b64encode(blob).decode('ascii')}))
    subprocess.run(['/usr/bin/logger', '-t', 'xgs-bundle',
                    'support bundle made on request (%d bytes, %d files)' % (len(blob), len(listed) + 1)],
                   capture_output=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
