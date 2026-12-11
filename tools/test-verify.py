#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). Any copy, port, translation or
# rewrite of this file, by any person or tool, must keep these lines and the BSD-2-Clause licence
# text; removing them infringes the author's copyright.
"""install/verify.sh on a made-up XGS 3300, its commands stood in for and its paths moved under a
temporary directory: the summary blames the front ports only when the chain to them fails, and a
failure of anything else - the CPU temperature - is called what it is (issue 957, where a 3100 with
twelve working ports was told it had none). And what it says of this project's installation - the
release installed, the last update, the installer's files against their digests - which until
2026-11-06 it did not say at all (issue 911; the review's U13). And whether the coprocessor's fast path
answers its heartbeat, or the driver has taken the coprocessor as gone - a failure of the chain, which
until 2026-11-08 it did not look at. And the coprocessor family the machine does not have, said for
information and not counted as worth a look, which until 2026-12-07 it was on every appliance - but
still worth a look where neither family's endpoint is on the bus. And plain FreeBSD, with no OPNsense:
the boot hooks only OPNsense's boot runs are said not to apply and count for nothing in the chain, and a
module loaded from outside /boot/modules is judged by what runs, so an XGS 136 whose live checks all
pass is not told it has no working front ports, as it was until the fix of issue 1229; a stopped fast
path is not sent to OPNsense's remedy there. On OPNsense a hook or a module missing is the failure of
the chain it always was. And the CPU temperature on plain FreeBSD: what loads amdtemp at boot is looked
for in /boot/loader.conf, /boot/loader.conf.d, /boot/loader.conf.local and rc.conf's kld_list, and the
owner is given kldload and sysrc, where OPNsense's configuration was read and its page named; on
OPNsense its setting and loader.conf.local alone are looked at, as before. And the management port's
section on a model with no management port, the ARMADA family's: with no port of the host's own beside
the coprocessor's, no MGMT spoken of - where until 2026-12-11 the section still spoke of one (issue
1229) -, why said once for information, and the management link in a bridge still said; a port the host
was given, a USB adapter made MGMT, still checked as MGMT is; every other model as before.

    python3 tools/test-verify.py

Regression tests for: #959, #1328, #1329, #1331
"""
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFY = os.path.join(ROOT, 'install', 'verify.sh')
KERNEL = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP'

# The stand-ins read what the case wants from the environment.
STUBS = {
    'uname': 'case "$1" in -v) echo "${FAKE_UNAME_V}" ;; *) echo "FreeBSD 15.1-RELEASE-p6" ;; esac',
    # on PATH, as the first section runs it; whether this is OPNsense is decided by the file being there
    'opnsense-version': '[ "${FAKE_NOT_OPNSENSE}" = 1 ] && exit 127; echo "OPNsense 26.7.8_1 (amd64)"',
    'kenv': 'exit 0',
    'dmesg': '[ -n "${FAKE_DMESG}" ] && printf \'%s\\n\' "${FAKE_DMESG}"; exit 0',
    'pciconf': ('[ "${FAKE_NO_ENDPOINT}" = 1 ] && exit 0; '
                '[ "${FAKE_ARMADA}" = 1 ] && { echo "none0@pci0:2:0:0: class=0x058000 rev=0x00 hdr=0x00 '
                'vendor=0x11ab device=0x7080"; exit 0; }; '
                'echo "none0@pci0:3:0:0: class=0x0b4000 rev=0x00 hdr=0x00 vendor=0x177d device=0xa300"'),
    # as the kernel answers: the driver's module is pci/octep (DRIVER_MODULE), asked for with -m
    'kldstat': ('[ "$2" = -m ] && [ "$3" = pci/octep ] && [ "${FAKE_OCTEP_LOADED}" = 1 ] && exit 0; '
                '[ "$2" = -m ] && [ "$3" = pci/npuep ] && [ "${FAKE_NPUEP_LOADED}" = 1 ] && exit 0; exit 1'),
    # FAKE_NPUP=14 adds the ARMADA driver's npup1..npup14
    'ifconfig': ('[ "$1" = -l ] || exit 1; ports=""; [ "${FAKE_PORTS}" = 1 ] && '
                 'ports="oxp0 oxp1 oxp2 oxp3 oxp4 oxp5 oxp6 oxp7 oxp8 oxp9 oxp10 oxp11"; '
                 'i=1; while [ "${i}" -le "${FAKE_NPUP:-0}" ]; do ports="${ports} npup${i}"; i=$((i + 1)); done; '
                 'echo "${ports} igb0 lo0"'),
    'sysctl': ('[ "$1" = -n ] && [ "$2" = kern.boottime ] && [ -n "${FAKE_BOOTED}" ] '
               '&& { echo "{ sec = ${FAKE_BOOTED}, usec = 0 } Fri Nov  6 08:00:00 2026"; exit 0; }; '
               '[ "$1" = -n ] && [ "$2" = dev.cpu.0.temperature ] && [ "${FAKE_TEMP}" = 1 ] '
               '&& { echo 46.0C; exit 0; }; '
               # the ARMADA driver attached with FAKE_NPUP front ports: a receive counter for each, the
               # endpoint answering, the interface table confirmed
               '[ "$1" = -N ] && [ "$2" = dev.npuep.0.giu.rx_port ] && { i=0; while [ "${i}" -lt "${FAKE_NPUP:-0}" ]; '
               'do echo "dev.npuep.0.giu.rx_port.${i}"; i=$((i + 1)); done; exit 0; }; '
               '[ "$1" = -n ] && [ "${FAKE_NPUP:-0}" -gt 0 ] && case "$2" in '
               'dev.npuep.0.%desc) echo "the NPU endpoint"; exit 0 ;; '
               'dev.npuep.0.doorbells) printf \'%s\\n\' doorbells "0 1 2 3" "00000000 00000001"; exit 0 ;; '
               'dev.npuep.0.iftable) echo confirmed; exit 0 ;; esac; '
               # the heartbeat and the gone flag, either driver's, as the case sets them; unset is a node
               # the driver does not have
               '[ "$1" = -n ] || exit 1; v=""; case "$2" in dev.octep.0.*|dev.npuep.0.*) case "${2#dev.*.0.}" in '
               'heartbeat.state) v="${FAKE_HB_STATE}" ;; heartbeat.deaths) v="${FAKE_HB_DEATHS}" ;; '
               'heartbeat.dead_ms) v="${FAKE_HB_DEAD_MS}" ;; heartbeat.since_answer_ms) v="${FAKE_HB_SINCE}" ;; '
               'gone) v="${FAKE_GONE}" ;; gone_at) v="${FAKE_GONE_AT}" ;; esac ;; esac; '
               '[ -n "$v" ] && { echo "$v"; exit 0; }; exit 1'),
    # OPNsense's configuration as config.inc gives it (amdtemp unless the case says otherwise), and
    # defaults.php's line; each run is written down, as plain FreeBSD has neither
    'php': ('echo "php $*" >> "${FAKE_CALLS:-/dev/null}"; case "$*" in '
            '*config.inc*) echo "${FAKE_THERMAL-amdtemp}" ;; '
            '*defaults.php*) [ -n "${FAKE_DEFAULTS_SAID}" ] && echo "${FAKE_DEFAULTS_SAID}" ;; esac; exit 0'),
    # FreeBSD's sysrc, asked for kld_list alone: /etc/rc.conf and then /etc/rc.conf.local under the
    # test's root, sourced as sysrc sources rc_conf_files, and an unset kld_list its "unknown variable"
    'sysrc': ('echo "sysrc $*" >> "${FAKE_CALLS:-/dev/null}"; [ "$*" = "-n kld_list" ] || exit 2; '
              'for f in "${FAKE_ROOT}/etc/rc.conf" "${FAKE_ROOT}/etc/rc.conf.local"; do [ -f "$f" ] && . "$f"; done; '
              '[ -n "${kld_list+set}" ] || { echo "sysrc: unknown variable \'kld_list\'" >&2; exit 1; }; '
              'echo "${kld_list}"'),
    # the kernel in /boot read as kernel-follow.sh reads it; the test's stand-in kernel is a text file
    'strings': 'cat "$2" 2>/dev/null',
    # models.py answers for the model - FAKE_MODEL's line where the case gives one, an empty one for a model
    # it does not name; anything else - subnets.py, the installation's records - is run
    'python3': ('case "$*" in *models.py*) echo "${FAKE_MODEL-AMDA0215-0003 rev XGS_3300}"; exit 0 ;; esac; '
                'exec "${REAL_PYTHON}" "$@"'),
}

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def run(tmp, **env):
    stubs, root = os.path.join(tmp, 'bin'), os.path.join(tmp, 'root')
    with open(VERIFY, encoding='utf-8') as f:
        text = f.read()
    for path, to in (('/usr/sbin/pciconf', stubs + '/pciconf'), ('/usr/local/bin/php', stubs + '/php'),
                     ('/usr/local/bin/python3', stubs + '/python3'), ('/boot/', root + '/boot/'),
                     ('/usr/local/sbin/', root + '/usr/local/sbin/'),
                     ('/usr/local/opnsense/', root + '/usr/local/opnsense/'),
                     ('/usr/local/etc/', root + '/usr/local/etc/'), ('/var/log/', root + '/var/log/'),
                     ('/usr/local/share/', root + '/usr/local/share/'), ('/var/db/', root + '/var/db/')):
        text = text.replace(path, to)
    script = os.path.join(tmp, 'verify.sh')
    with open(script, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    with open(os.path.join(root, 'boot', 'modules', 'octep.ko.kernel'), 'w', encoding='utf-8') as f:
        f.write(env.pop('stamp', KERNEL) + '\n')
    # OPNsense unless the case says not: its opnsense-version, the file the script decides by
    version = os.path.join(root, 'usr', 'local', 'sbin', 'opnsense-version')
    if env.pop('opnsense', True):
        os.makedirs(os.path.dirname(version), exist_ok=True)
        open(version, 'w').close()
    else:
        if os.path.exists(version):
            os.remove(version)
        env['FAKE_NOT_OPNSENSE'] = '1'
    # what the stand-ins for php and sysrc were asked, this run's alone
    open(os.path.join(tmp, 'calls'), 'w').close()
    e = dict(os.environ, PATH=stubs + os.pathsep + os.environ.get('PATH', ''), FAKE_UNAME_V=KERNEL,
             FAKE_OCTEP_LOADED='1', FAKE_PORTS='1', FAKE_TEMP='1', REAL_PYTHON=sys.executable,
             FAKE_ROOT=root, FAKE_CALLS=os.path.join(tmp, 'calls'))
    e.update(env)
    out = subprocess.run(['sh', script], capture_output=True, text=True, env=e)
    return out.returncode, out.stdout


with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, 'bin'))
    for name, body in STUBS.items():
        p = os.path.join(tmp, 'bin', name)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n' + body + '\n')
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    os.makedirs(os.path.join(tmp, 'root', 'boot', 'modules'))
    os.makedirs(os.path.join(tmp, 'root', 'var', 'log'))
    os.makedirs(os.path.join(tmp, 'root', 'usr', 'local', 'opnsense', 'scripts', 'xgs'))
    open(os.path.join(tmp, 'root', 'boot', 'modules', 'octep.ko'), 'w').close()
    sub = os.path.join(tmp, 'root', 'usr', 'local', 'opnsense', 'scripts', 'xgs', 'subnets.py')
    open(sub, 'w').close()
    os.chmod(sub, 0o755)

    PORTS_FAIL = 'This appliance does not currently have working front ports.'
    ELSEWHERE = 'The chain to the front ports is intact; what failed is above, and is not the ports.'

    rc, out = run(tmp)
    check('a healthy 3300: exit 0', rc, 0)
    check('a healthy 3300: the chain is intact', out.rstrip().endswith('The chain is intact.'), True)
    check('a healthy 3300: twelve front ports seen', 'ok    12 front-port interfaces' in out, True)

    # The family the machine does not have is said, and not counted as worth a look: until 2026-12-07
    # every appliance's summary had one "worth a look" for it, with nothing there to look at.
    def summary(out):
        line = [l for l in out.splitlines() if l.endswith(' worth a look')][-1].split()
        return int(line[0]), int(line[2]), int(line[4])

    def counted(out):
        lines = out.splitlines()
        return (sum(l.startswith('  ok    ') for l in lines), sum(l.startswith('  FAIL  ') for l in lines),
                sum(l.startswith('  note  ') for l in lines))

    HB_ALIVE = dict(FAKE_HB_STATE='alive', FAKE_HB_DEAD_MS='30000', FAKE_HB_DEATHS='0', FAKE_HB_SINCE='1200',
                    FAKE_GONE='0', FAKE_GONE_AT='0')
    rc, out = run(tmp, **HB_ALIVE)
    check('an OCTEON TX machine: its ARMADA side said for information',
          ('  info  no ARMADA endpoint on this machine, so npuep does not apply here' in out,
           'note  no ARMADA endpoint' in out), (True, False))
    check('... and not counted: the summary counts the ok, FAIL and note lines, not the info line',
          (summary(out), out.count('\n  info  '), rc), (counted(out), 1, 0))

    rc, out = run(tmp, FAKE_ARMADA='1', **HB_ALIVE)
    check('an ARMADA machine: its OCTEON TX side said for information',
          ('  info  no OCTEON TX endpoint on this machine, so octep does not apply here' in out,
           'note  no OCTEON TX endpoint' in out), (True, False))
    check('... and not counted', (summary(out), out.count('\n  info  ')), (counted(out), 1))

    # Neither endpoint on the bus - a coprocessor that did not come up on PCIe - is not the normal case:
    # both lines stay worth a look, as they were, and are counted.
    rc, out = run(tmp, FAKE_NO_ENDPOINT='1', **HB_ALIVE)
    check('neither endpoint on the bus: both lines still worth a look, and counted',
          ('  note  no ARMADA endpoint on this machine, so npuep does not apply here' in out,
           '  note  no OCTEON TX endpoint on this machine, so octep does not apply here' in out,
           '  info  ' in out, summary(out), summary(out)[2] >= 2), (True, True, False, counted(out), True))

    rc, out = run(tmp)
    check('a note still counted: the driver from before the heartbeat',
          ('note  no dev.octep.0.heartbeat.state' in out, summary(out), summary(out)[2] >= 1),
          (True, counted(out), True))

    rc, out = run(tmp, FAKE_TEMP='0')
    check('no CPU temperature: exit 1', rc, 1)
    check('no CPU temperature: the failure is named', 'FAIL  no CPU temperature' in out, True)
    check('no CPU temperature: the ports are not blamed', PORTS_FAIL in out, False)
    check('no CPU temperature: the summary says where it failed', ELSEWHERE in out, True)

    rc, out = run(tmp, stamp='FreeBSD 15.1-RELEASE-p4 an older kernel')
    check('octep built for another kernel: exit 1', rc, 1)
    check('octep built for another kernel: the ports are blamed', PORTS_FAIL in out, True)

    rc, out = run(tmp, FAKE_PORTS='0')
    check('octep loaded with no front ports: the ports are blamed', (rc, PORTS_FAIL in out), (1, True))

    rc, out = run(tmp, FAKE_TEMP='0', stamp='FreeBSD 15.1-RELEASE-p4 an older kernel')
    check('both failing: the ports come first', (PORTS_FAIL in out, ELSEWHERE in out), (True, False))

    # The heartbeat with the fast path, and the driver's gone (2026-11-08: an XGS 3300 whose fast path had
    # stopped, its twelve ports there and carrying nothing, was told "9 passed, 0 failed").
    HB = dict(FAKE_HB_DEAD_MS='30000', FAKE_HB_DEATHS='0', FAKE_HB_SINCE='1200', FAKE_GONE='0', FAKE_GONE_AT='0')
    rc, out = run(tmp, FAKE_HB_STATE='alive', **HB)
    check('the fast path answering: said, and the chain intact',
          ("ok    the coprocessor's fast path answers its heartbeat" in out, rc,
           out.rstrip().endswith('The chain is intact.')), (True, 0, True))

    dead = dict(HB, FAKE_HB_STATE='dead', FAKE_HB_DEATHS='1', FAKE_HB_SINCE='412000')
    rc, out = run(tmp, **dead)
    check('the fast path dead: a failure of the chain', (rc, PORTS_FAIL in out), (1, True))
    check('... named, with since when',
          ("FAIL  the coprocessor's fast path stopped answering its heartbeat (dev.octep.0.heartbeat.state: dead)"
           in out, '        the heartbeat: no answer for 412 s, taken as stopped at 30 s; 1 stop(s) since the '
           'driver loaded' in out), (True, True))
    check('... and what to do, the remedy the project gives',
          ('XGS: Settings, "When the fast path stops"' in out, 'scripts/xgs/recover.sh' in out), (True, True))

    rc, out = run(tmp, **dict(dead, FAKE_GONE='1', FAKE_GONE_AT='5321'))
    check('the coprocessor taken as gone: a failure of the chain', (rc, PORTS_FAIL in out), (1, True))
    check('... named once, with when, the heartbeat beside it',
          ("FAIL  the driver has taken the coprocessor as gone 5321 s after the host's boot (dev.octep.0.gone)"
           in out, out.count('  FAIL  '), '        the heartbeat: no answer for 412 s' in out), (True, 1, True))
    check('... and what to do', 'scripts/xgs/recover.sh' in out, True)

    rc, out = run(tmp, **dict(HB, FAKE_HB_STATE='alive', FAKE_GONE='1'))
    check('gone with the heartbeat not dead: still a failure', (rc, 'FAIL  the driver has taken the coprocessor '
          'as gone (dev.octep.0.gone)' in out), (1, True))

    rc, out = run(tmp, **dict(HB, FAKE_HB_STATE='late', FAKE_HB_SINCE='17000'))
    check('the fast path late: worth a look, not a failure',
          ("note  the coprocessor's fast path is late answering its heartbeat - no answer for 17 s" in out, rc),
          (True, 0))

    rc, out = run(tmp)
    check('no heartbeat node (an older driver): worth a look, not a failure',
          ('note  no dev.octep.0.heartbeat.state - a driver from before the heartbeat' in out, rc,
           out.rstrip().endswith('The chain is intact.')), (True, 0, True))

    rc, out = run(tmp, FAKE_ARMADA='1', **dead)
    check('the ARMADA family: the same check, its own nodes',
          "FAIL  the coprocessor's fast path stopped answering its heartbeat (dev.npuep.0.heartbeat.state: dead)"
          in out, True)
    rc, out = run(tmp, FAKE_ARMADA='1', **dict(HB, FAKE_HB_STATE='alive'))
    check('the ARMADA family answering: said', "ok    the coprocessor's fast path answers its heartbeat" in out, True)

    # After an update the kernel follower built octep.ko for the kernel now in /boot: nothing is broken,
    # the reboot loads it (until 2026-11-06 this said there were no working front ports).
    NEXT = 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n284200-0123456789ab SMP'
    os.makedirs(os.path.join(tmp, 'root', 'boot', 'kernel'), exist_ok=True)
    with open(os.path.join(tmp, 'root', 'boot', 'kernel', 'kernel'), 'w', encoding='utf-8') as f:
        f.write('@(#)something else\n' + NEXT + '\nmore\n')
    rc, out = run(tmp, stamp=NEXT)
    check('octep built for the next boot\'s kernel: exit 0', rc, 0)
    check('octep built for the next boot\'s kernel: said so',
          'ok    octep.ko is built for the kernel the next boot will use' in out, True)
    check('octep built for the next boot\'s kernel: the ports are not blamed', PORTS_FAIL in out, False)
    rc, out = run(tmp, stamp='FreeBSD 15.1-RELEASE-p4 an older kernel')
    check('octep built for neither kernel: still a failure of the chain', (rc, PORTS_FAIL in out), (1, True))
    with open(os.path.join(tmp, 'root', 'boot', 'kernel', 'kernel'), 'w', encoding='utf-8') as f:
        f.write(KERNEL + '\n')
    rc, out = run(tmp)
    check('the next boot\'s kernel the running one: a healthy 3300 as before',
          (rc, 'ok    octep matches this kernel' in out), (0, True))

    # The management port's section (issue 1229). subnets.py stood in for: it prints what the case gives
    # for the mode it is asked, --mgmt (every line of the check), --host (the host's own ports alone) or
    # --link (the management link's alone).
    with open(sub, 'w', encoding='utf-8', newline='\n') as f:
        f.write('import os, sys\n'
                'for flag, var in (("--mgmt", "FAKE_SUB_MGMT"), ("--host", "FAKE_SUB_HOST"), '
                '("--link", "FAKE_SUB_LINK")):\n'
                '    if flag in sys.argv[1:] and os.environ.get(var):\n'
                '        print(os.environ[var])\n')
    X136 = 'AMDA0201-0003 armada XGS_136 14'
    X3300 = 'AMDA0202-0004 octeontx XGS_3300 12'
    UE0 = 'MGMT (ue0) shares a subnet with ports of the coprocessor: LAN (bridge0)'
    LINK = ('NPUMGMT (mvmgmt0) is the management link to the coprocessor, and is in a bridge, which it never '
            'is: WAN (bridge1)')
    MIXED = "note  MGMT is mixed with the coprocessor's ports"
    PORT_HEAD = "== the management port apart from the coprocessor's ports =="
    LINK_HEAD = '== the management link to the coprocessor, out of every bridge =='
    NO_PORT = ("  info  the XGS 136 has no management port: every front port is the coprocessor's, and no other "
               "port of the host (a USB network adapter, say) is in their bridge or in a subnet they use, so "
               "there is nothing to keep apart")
    LINK_OK = 'ok    the management link to the coprocessor is in no bridge'
    LINK_NOTE = ('note  the management link to the coprocessor is in a bridge, which it never is - take it out of '
                 'the bridge:')
    APART = "ok    the host's own ports are apart from the coprocessor's"

    # An XGS 136 with no port of the host's own beside the coprocessor's: no MGMT spoken of, and why said once.
    rc, out = run(tmp, FAKE_ARMADA='1', FAKE_MODEL=X136, **HB_ALIVE)
    check('an XGS 136, nothing of the host\'s mixed: no MGMT, nor the management port\'s heading',
          (MIXED in out, PORT_HEAD in out, APART in out), (False, False, False))
    check('... the model said to have no management port, once, under the link\'s heading',
          (out.count(NO_PORT), LINK_HEAD in out), (1, True))
    check('... the management link in no bridge: ok, the one line counted', (LINK_OK in out, LINK_NOTE in out),
          (True, False))
    check('... the line that says why is not counted', (summary(out), out.count('\n  info  ')), (counted(out), 2))

    # The same XGS 136 with its management link in a bridge: still said, with the line subnets.py gives.
    rc, out = run(tmp, FAKE_ARMADA='1', FAKE_MODEL=X136, FAKE_SUB_MGMT=LINK, FAKE_SUB_LINK=LINK, **HB_ALIVE)
    check('an XGS 136 with the management link in a bridge: said, the link\'s line under it',
          (LINK_NOTE in out, '          ' + LINK in out, LINK_OK in out), (True, True, False))
    check('... and still no MGMT mixed', (MIXED in out, PORT_HEAD in out), (False, False))

    # An XGS 136 installed through a USB network adapter: the first boot made it MGMT (assign.php,
    # xgs_mgmt_device(); tools/test-assign-mgmt.py), and in LAN's subnet it is issue 911's fault as much as
    # igb0 is on an XGS 3300. The whole check, as on every other model, and no line saying there is no port.
    rc, out = run(tmp, FAKE_ARMADA='1', FAKE_MODEL=X136, FAKE_SUB_HOST=UE0, FAKE_SUB_MGMT=UE0 + '\n' + LINK,
                  FAKE_SUB_LINK=LINK, **HB_ALIVE)
    check('an XGS 136 with MGMT on a USB adapter in LAN\'s subnet: said, as on an XGS 3300',
          (PORT_HEAD in out, MIXED in out, '          ' + UE0 in out, '          ' + LINK in out),
          (True, True, True, True))
    check('... and not that the host has no port to keep apart',
          (LINK_HEAD in out, 'has no management port' in out, LINK_NOTE in out), (False, False, False))

    # An XGS 136 where subnets.py cannot be run: the section as before, its heading alone, and nothing said
    # that was not looked at.
    os.chmod(sub, 0o644)
    rc, out = run(tmp, FAKE_ARMADA='1', FAKE_MODEL=X136, **HB_ALIVE)
    os.chmod(sub, 0o755)
    check('an XGS 136 without subnets.py: the heading as before, nothing under it',
          (PORT_HEAD in out, LINK_HEAD in out, 'has no management port' in out, APART in out),
          (True, False, False, False))

    # Every other model keeps the whole check, and so does a model models.py does not name.
    rc, out = run(tmp, FAKE_MODEL=X3300, FAKE_SUB_MGMT='MGMT (igb0) shares a subnet with ports of the '
                  'coprocessor: LAN (bridge0)')
    check('an XGS 3300 with MGMT in LAN\'s subnet: said as before',
          (PORT_HEAD in out, MIXED in out, '          MGMT (igb0) shares a subnet' in out, 'info  the XGS' in out),
          (True, True, True, False))
    rc, out = run(tmp, FAKE_MODEL=X3300)
    check('an XGS 3300 with MGMT apart: ok as before', APART in out, True)
    rc, out = run(tmp, FAKE_ARMADA='1', FAKE_MODEL='', FAKE_SUB_MGMT=UE0, **HB_ALIVE)
    check('a model models.py does not name: the whole check, as before',
          (PORT_HEAD in out, MIXED in out, LINK_HEAD in out, 'has no management port' in out),
          (True, True, False, False))
    open(sub, 'w').close()

    # This project's installation (the review's U13): nothing recorded at all, then a record of each -
    # the release installed, the last update, the digests of what the installer wrote.
    rc, out = run(tmp)
    check('no records: each said to be missing',
          ('note  no record of the release installed' in out,
           '  last update from XGS: Updates: none recorded' in out,
           'note  no list of the files the installer wrote' in out), (True, True, True))
    check('no records: worth a look, not a failure', (rc, out.rstrip().endswith('The chain is intact.')),
          (0, True))

    share = os.path.join(tmp, 'root', 'usr', 'local', 'share', 'os-xgs-npu')
    update = os.path.join(tmp, 'root', 'var', 'db', 'os-xgs-npu', 'update')
    os.makedirs(share)
    os.makedirs(update)
    COMMIT = '1eca2ab3c4d5e6f708192a3b4c5d6e7f80912a3b'
    BOOTED = int(time.time()) - 3600

    def record(name, obj):
        with open(os.path.join(update if name == 'apply.json' else share, name), 'w', encoding='utf-8') as f:
            json.dump(obj, f)

    def manifest(*paths):
        with open(os.path.join(share, 'manifest.sha256'), 'w', encoding='utf-8') as f:
            for p in paths:
                try:
                    with open(p, 'rb') as g:
                        digest = hashlib.sha256(g.read()).hexdigest()
                except OSError:
                    digest = '0' * 64
                f.write('%s %s\n' % (digest, p))

    def at(t):
        return time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(t))

    record('installed.json', {'commit': COMMIT, 'date': '2026-11-06T09:00:00Z', 'source': 'update',
                              'release': 'v0.1.0-alpha.14', 'installed_at': BOOTED - 600})
    record('apply.json', {'status': 'done', 'sha': COMMIT, 'started_at': BOOTED - 900,
                          'finished_at': BOOTED - 600, 'driver_changed': True, 'hooks_changed': [], 'reboot': True})
    octep = os.path.join(tmp, 'root', 'boot', 'modules', 'octep.ko')
    manifest(sub, octep)
    rc, out = run(tmp, FAKE_BOOTED=str(BOOTED))
    check('the release installed: its tag, its commit, how and when',
          ('  installed: v0.1.0-alpha.14 - commit 1eca2ab3c4d5, dated 2026-11-06T09:00:00Z, installed by '
           'XGS: Updates on %s' % at(BOOTED - 600)) in out, True)
    check('the last update: its commit and when', '  last update: 1eca2ab3c4d5, installed on %s'
          % at(BOOTED - 600) in out, True)
    check('... loaded by the boot since: nothing said to wait', 'waits for a reboot' in out, False)
    check('the installer\'s files as it wrote them', 'ok    the 2 files the installer wrote are as it wrote them'
          in out, True)
    check('... and the chain intact', (rc, out.rstrip().endswith('The chain is intact.')), (0, True))

    record('apply.json', {'status': 'done', 'sha': COMMIT, 'started_at': BOOTED + 60,
                          'finished_at': BOOTED + 300, 'driver_changed': True, 'hooks_changed': [], 'reboot': True})
    rc, out = run(tmp, FAKE_BOOTED=str(BOOTED))
    check('an update finished since the boot, asking for one: waits for a reboot',
          'note  the last update waits for a reboot: what it changed takes effect at the next boot' in out, True)

    record('apply.json', {'status': 'failed', 'sha': COMMIT, 'started_at': BOOTED + 60, 'finished_at': BOOTED + 300,
                          'message': 'the download failed: <urlopen error [Errno 51] Network is unreachable> '
                                     '(tried 3 times), by way of 192.0.2.7'})
    rc, out = run(tmp, FAKE_BOOTED=str(BOOTED))
    check('a failed update: said, with its reason',
          'note  the last update, to 1eca2ab3c4d5, failed on %s: the download failed: <urlopen error [Errno 51] '
          'Network is unreachable> (tried 3 times)' % at(BOOTED + 300) in out, True)
    check('... an address in it masked', ('192.0.2.7' in out, 'by way of x.x.x.x' in out), (False, True))
    check('... worth a look, and the ports not blamed', (rc, out.rstrip().endswith('The chain is intact.')),
          (0, True))

    record('apply.json', {'status': 'running', 'pid': 99999999, 'sha': COMMIT, 'started_at': BOOTED - 60})
    rc, out = run(tmp, FAKE_BOOTED=str(BOOTED))
    check('an update running when the appliance restarted: said not to have finished',
          'note  the last update, to 1eca2ab3c4d5, was running when the appliance restarted, and did not finish'
          in out, True)
    record('apply.json', {'status': 'running', 'pid': 99999999, 'sha': COMMIT, 'started_at': BOOTED + 60})
    rc, out = run(tmp, FAKE_BOOTED=str(BOOTED))
    check('an update of this boot: what its record says, and when it started',
          'note  the record of the last update, to 1eca2ab3c4d5, says it is running: started on %s'
          % at(BOOTED + 60) in out, True)

    gone = os.path.join(tmp, 'root', 'usr', 'local', 'opnsense', 'scripts', 'xgs', 'gone.py')
    manifest(sub, octep, gone)
    with open(sub, 'w') as f:
        f.write('# changed by hand\n')
    rc, out = run(tmp, FAKE_BOOTED=str(BOOTED))
    check('files changed since the installer wrote them: how many',
          'note  2 of the 3 files the installer wrote are not as it wrote them' in out, True)
    check('... each named, the missing one so', ('          ' + sub in out, '          ' + gone + ' (missing)' in out),
          (True, True))
    check('... and the one as it was not named', '          ' + octep + '\n' in out, False)
    check('... worth a look, not a failure', (rc, out.rstrip().endswith('The chain is intact.')), (0, True))

    # Plain FreeBSD, with no OPNsense (issue 1229, the output in #1227): an XGS 136 with npuep built and
    # loaded by hand, its endpoint, its fourteen front ports, its interface table and the network agent's
    # count all as they should be. 06-npuctl and 07-npuep are OPNsense's boot hooks, which FreeBSD's own
    # boot does not run: they were two failures of the chain, and the summary said the ports did not work.
    ROOTDIR = os.path.join(tmp, 'root')
    hooks = os.path.join(ROOTDIR, 'usr', 'local', 'etc', 'rc.syshook.d', 'early')
    npuep = os.path.join(ROOTDIR, 'boot', 'modules', 'npuep.ko')
    open(npuep, 'w').close()
    XGS136 = dict(HB_ALIVE, FAKE_ARMADA='1', FAKE_NPUEP_LOADED='1', FAKE_NPUP='14', FAKE_MODEL='AMDA0201-0003 rev XGS_136',
                  FAKE_DMESG='npuep0: nwa: 14 of 14 ports up, 14 told their own address')
    NOT_CHECKED = ("  note  not OPNsense, so 06-npuctl and 07-npuep, OPNsense's boot hooks, are not checked: "
                   "FreeBSD's own boot does not run them\n"
                   "        what loads npuep here is this system's own startup, or kldload by hand - not loader.conf, "
                   "which cannot load it on this hardware (contrib/npuep/Makefile)\n")
    LIVE = ('ok    npuep is loaded', 'ok    the endpoint attached', 'ok    the endpoint is answering',
            "ok    the coprocessor's fast path answers its heartbeat",
            'ok    14 interfaces npup1..npup14, every front port this model has',
            "ok    the coprocessor's interface table was programmed and read back", 'ok    all 14 ports were commanded up')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, every live check passing: as #1227 saw it, no OPNsense',
          ('  opnsense-version unavailable' in out, '  model: XGS 136, assembly AMDA0201-0003' in out,
           all(line in out for line in LIVE)), (True, True, True))
    check('... no failure from the hooks, and the front ports not blamed: the chain intact',
          ('FAIL' in out, 'rc.syshook.d' in out, PORTS_FAIL in out, rc, out.rstrip().endswith('The chain is intact.')),
          (False, False, False, 0, True))
    check('... the hooks said not to apply, with what loads the module there instead', NOT_CHECKED in out, True)
    check('... a note, counted as worth a look', summary(out), counted(out))

    # #1227's run had no CPU temperature too: a failure, and not of the front ports.
    rc, out = run(tmp, opnsense=False, **dict(XGS136, FAKE_TEMP='0'))
    check('plain FreeBSD with no CPU temperature: the one failure named, the front ports not blamed',
          (out.count('  FAIL  '), 'FAIL  no CPU temperature' in out, PORTS_FAIL in out, ELSEWHERE in out, rc),
          (1, True, False, True, 1))

    # On OPNsense nothing changes: both hooks there, each checked; one missing, the failure of the chain it
    # always was.
    os.makedirs(hooks)
    for name in ('06-npuctl', '07-npuep'):
        with open(os.path.join(hooks, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\n')
        os.chmod(os.path.join(hooks, name), 0o755)
    rc, out = run(tmp, **XGS136)
    check('OPNsense, both hooks there: each checked, and the chain intact',
          ('ok    06-npuctl present and executable' in out, 'ok    07-npuep present and executable' in out,
           'not OPNsense' in out, all(line in out for line in LIVE), rc, out.rstrip().endswith('The chain is intact.')),
          (True, True, False, True, 0, True))
    # An install.sh run on plain FreeBSD puts the hooks in place; nothing there runs them, so they stay unchecked.
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD with the hooks there: still not checked',
          (NOT_CHECKED in out, 'present and executable' in out, rc), (True, False, 0))
    os.remove(os.path.join(hooks, '06-npuctl'))
    rc, out = run(tmp, **XGS136)
    check('OPNsense, a hook missing: its failure, and the front ports blamed, as before',
          ('  FAIL  %s/usr/local/etc/rc.syshook.d/early/06-npuctl missing or not executable\n' % ROOTDIR in out,
           'ok    07-npuep present and executable' in out, out.count('  FAIL  '), PORTS_FAIL in out, rc),
          (True, True, 1, True, 1))

    # /boot/modules is where OPNsense's hooks load the modules from. On plain FreeBSD a module can be loaded
    # from anywhere - contrib/npuep/build.sh builds npuep in place and installs nothing - so one missing
    # there is worth a look, and the verdict rests on whether the driver is loaded and what it does. It
    # was a failure of the chain there, beside "npuep is loaded"; on OCTEON TX no live check ran at all.
    os.remove(npuep)
    NO_NPUEP = '  note  %s/boot/modules/npuep.ko missing - there is none there for the next boot to load\n' % ROOTDIR
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, npuep loaded from a build directory, none in /boot/modules: worth a look, the chain intact',
          (NO_NPUEP in out, all(line in out for line in LIVE), 'FAIL' in out, 'the boot hook will skip' in out, rc,
           out.rstrip().endswith('The chain is intact.')), (True, True, False, False, 0, True))
    rc, out = run(tmp, opnsense=False, **dict(XGS136, FAKE_NPUEP_LOADED='0'))
    check('plain FreeBSD, npuep neither loaded nor in /boot/modules: the live check fails the chain',
          (NO_NPUEP in out, '  FAIL  npuep is NOT loaded and there is no module in %s/boot/modules to load\n' % ROOTDIR
           in out, out.count('  FAIL  '), PORTS_FAIL in out, rc), (True, True, 1, True, 1))
    rc, out = run(tmp, **XGS136)
    check('OPNsense, no npuep.ko in /boot/modules: as before',
          ('  FAIL  %s/boot/modules/npuep.ko missing - the boot hook will skip and there will be no front ports\n'
           % ROOTDIR in out, PORTS_FAIL in out, rc), (True, True, 1))
    open(npuep, 'w').close()

    os.remove(octep)
    NO_OCTEP = '  note  %s/boot/modules/octep.ko missing - there is none there for the next boot to load\n' % ROOTDIR
    rc, out = run(tmp, opnsense=False, **HB_ALIVE)
    check('plain FreeBSD, octep loaded from elsewhere, none in /boot/modules: its live checks run, the chain intact',
          (NO_OCTEP in out, 'ok    octep is loaded' in out, 'ok    12 front-port interfaces' in out,
           "ok    the coprocessor's fast path answers its heartbeat" in out, 'FAIL' in out, '08-octep' in out, rc,
           out.rstrip().endswith('The chain is intact.')), (True, True, True, True, False, False, 0, True))
    rc, out = run(tmp, opnsense=False, **dict(HB_ALIVE, FAKE_PORTS='0'))
    check('... its ports checked: none there, a failure of the chain',
          ('  FAIL  no oxp interfaces - see the octep messages in the log\n' in out, PORTS_FAIL in out, rc), (True, True, 1))
    rc, out = run(tmp, opnsense=False, FAKE_OCTEP_LOADED='0')
    check('plain FreeBSD, octep neither loaded nor in /boot/modules: the live check fails the chain',
          (NO_OCTEP in out, '  FAIL  octep is NOT loaded and there is no module in %s/boot/modules to load\n' % ROOTDIR
           in out, out.count('  FAIL  '), PORTS_FAIL in out, rc), (True, True, 1, True, 1))
    rc, out = run(tmp, **HB_ALIVE)
    check('OPNsense, no octep.ko in /boot/modules: as before, and nothing more checked',
          ('  FAIL  %s/boot/modules/octep.ko missing - 08-octep will skip and there will be no front ports\n'
           % ROOTDIR in out, 'octep is loaded' in out, 'heartbeat' in out, PORTS_FAIL in out, rc),
          (True, False, False, True, 1))
    open(octep, 'w').close()

    # The fast path stopped, on plain FreeBSD: the same failure of the chain, and not OPNsense's remedy.
    # fastpath.py is run by OPNsense's cron, and recover.sh needs OPNsense's reload of its interfaces.
    PLAIN_FIX = ("        nothing passes the front ports. Nothing here takes it up again: fastpath.py, which does on "
                 "OPNsense, is run by OPNsense's cron, and recover.sh needs OPNsense's reload of its interfaces "
                 "(rc.reload_all), which plain FreeBSD does not have\n")
    rc, out = run(tmp, opnsense=False, **dead)
    check('plain FreeBSD, the fast path dead: a failure of the chain, as on OPNsense',
          ("FAIL  the coprocessor's fast path stopped answering its heartbeat (dev.octep.0.heartbeat.state: dead)"
           in out, PORTS_FAIL in out, rc), (True, True, 1))
    check('... told that nothing here takes it up again, and not sent to XGS: Settings or recover.sh',
          (PLAIN_FIX in out, 'XGS: Settings' in out, 'scripts/xgs/recover.sh' in out), (True, False, False))
    rc, out = run(tmp, opnsense=False, **dict(XGS136, FAKE_HB_STATE='dead', FAKE_GONE='1', FAKE_GONE_AT='5321'))
    check('plain FreeBSD, an XGS 136 whose coprocessor is taken as gone: the failure, and the same words',
          ("FAIL  the driver has taken the coprocessor as gone 5321 s after the host's boot (dev.npuep.0.gone)" in out,
           PLAIN_FIX in out, 'XGS: Settings' in out, PORTS_FAIL in out, rc), (True, True, False, True, 1))

    # The CPU temperature on plain FreeBSD (issue 1229): there is no Thermal Sensors setting there and no
    # config.inc, which were read all the same, and the owner was sent to OPNsense's page. What loads
    # amdtemp at its boot is the loader, from amdtemp_load="YES" in /boot/loader.conf, a
    # /boot/loader.conf.d/*.conf or /boot/loader.conf.local, the last one read deciding - or rc.conf's
    # kld_list, as sysrc reads it. The hook taken out above is put back, so OPNsense's runs fail nothing.
    with open(os.path.join(hooks, '06-npuctl'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('#!/bin/sh\n')
    os.chmod(os.path.join(hooks, '06-npuctl'), 0o755)
    boot, etc = os.path.join(ROOTDIR, 'boot'), os.path.join(ROOTDIR, 'etc')
    os.makedirs(os.path.join(boot, 'loader.conf.d'))
    os.makedirs(etc)
    PLACES = (os.path.join(boot, 'loader.conf'), os.path.join(boot, 'loader.conf.d', 'amdtemp.conf'),
              os.path.join(boot, 'loader.conf.local'), os.path.join(etc, 'rc.conf'), os.path.join(etc, 'rc.conf.local'))

    def put(path, text):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def clean():
        for p in PLACES:
            if os.path.exists(p):
                os.remove(p)

    def asked(name):
        with open(os.path.join(tmp, 'calls'), encoding='utf-8') as f:
            return [line for line in f.read().splitlines() if line.split(' ', 1)[0] == name]

    NOWHERE = ("  note  nothing loads amdtemp at boot - not {0}/boot/loader.conf, {0}/boot/loader.conf.d, "
               "{0}/boot/loader.conf.local, nor rc.conf's kld_list").format(ROOTDIR)
    GONE = ' - the reading will be gone after a reboot\n'
    LASTING = ('        to load it at every boot: sysrc kld_list+=amdtemp - or amdtemp_load="YES" in '
               '%s/boot/loader.conf\n' % ROOTDIR)
    SURVIVES = '  ok    amdtemp survives a reboot: %s loads it\n'
    KLD_LIST = "  ok    amdtemp survives a reboot: rc.conf's kld_list loads it\n"
    NO_TEMP = '  FAIL  no CPU temperature - load amdtemp (this is an AMD board; coretemp is the wrong driver)\n'

    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, nothing loading amdtemp at boot: worth a look, each place it was looked for named',
          (NOWHERE + GONE in out, LASTING in out, rc, out.rstrip().endswith('The chain is intact.')),
          (True, True, 0, True))
    check('... and not OPNsense\'s page or defaults.php: php never run, sysrc asked for kld_list alone',
          ('Thermal Sensors' in out, 'defaults.php' in out, asked('php'), asked('sysrc')),
          (False, False, [], ['sysrc -n kld_list']))

    put(PLACES[0], '# made by hand\namdtemp_load="YES"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, amdtemp_load="YES" in /boot/loader.conf: it survives a reboot',
          (SURVIVES % (ROOTDIR + '/boot/loader.conf') in out, 'nothing loads amdtemp' in out, LASTING in out, rc),
          (True, False, False, 0))
    put(PLACES[2], 'amdtemp_load="NO"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('... a "NO" in /boot/loader.conf.local, read after it: the last one read decides, nothing loads it',
          (NOWHERE + GONE in out, 'survives a reboot' in out), (True, False))
    # The loader keeps an empty quoted value, and a word, as they are, and loads only at "yes"; it passes
    # over a line with more than a comment after its value (config.parse() in stand/lua/config.lua)
    put(PLACES[2], 'amdtemp_load=""\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('... an empty amdtemp_load="" there instead: not "yes" either, nothing loads it',
          (NOWHERE + GONE in out, 'survives a reboot' in out), (True, False))
    put(PLACES[2], 'amdtemp_load="NO" by hand\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('... a line the loader passes over, more than a comment after its value: /boot/loader.conf loads it',
          SURVIVES % (ROOTDIR + '/boot/loader.conf') in out, True)
    os.remove(PLACES[2])
    put(PLACES[1], 'amdtemp_load=1  # a word, not "yes"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('... amdtemp_load=1 in a /boot/loader.conf.d/*.conf, read after it: nothing loads it',
          (NOWHERE + GONE in out, 'survives a reboot' in out), (True, False))
    clean()

    put(PLACES[2], 'amdtemp_load="YES"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, amdtemp_load="YES" in /boot/loader.conf.local: it survives a reboot',
          (SURVIVES % (ROOTDIR + '/boot/loader.conf.local') in out, 'nothing loads amdtemp' in out), (True, False))
    clean()

    put(PLACES[1], '  amdtemp_load = yes   # the loader reads a word as well as a quoted value, in either case\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, amdtemp_load=yes in a /boot/loader.conf.d/*.conf: it survives a reboot',
          SURVIVES % (ROOTDIR + '/boot/loader.conf.d/amdtemp.conf') in out, True)
    clean()

    put(PLACES[3], 'ifconfig_igb0="DHCP"\nkld_list="if_bridge amdtemp"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('plain FreeBSD, amdtemp in rc.conf\'s kld_list: it survives a reboot',
          (KLD_LIST in out, 'nothing loads amdtemp' in out, rc), (True, False, 0))
    put(PLACES[3], 'kld_list="amdsmn"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('... a kld_list without it: nothing loads it', (NOWHERE + GONE in out, KLD_LIST in out), (True, False))
    put(PLACES[4], 'kld_list="${kld_list} /boot/kernel/amdtemp.ko"\n')
    rc, out = run(tmp, opnsense=False, **XGS136)
    check('... added to it in /etc/rc.conf.local, by its path: it survives a reboot', KLD_LIST in out, True)
    clean()

    rc, out = run(tmp, opnsense=False, **dict(XGS136, FAKE_TEMP='0'))
    check('plain FreeBSD with no CPU temperature: under its failure, the command that loads it now',
          (NO_TEMP + '        to load it now: kldload amdtemp\n' in out, out.count('  FAIL  '), PORTS_FAIL in out, rc),
          (True, 1, False, 1))
    check('... and nothing loading it at boot, with no reading said to be lost',
          (NOWHERE + '\n' in out, LASTING in out), (True, True))

    # On OPNsense all of it is as it was: its setting and loader.conf.local alone are looked at.
    # /boot/loader.conf, which OPNsense writes again, and kld_list, which its boot does not read, count for
    # nothing, and sysrc is not asked. /boot/loader.conf.d is not looked at on OPNsense either, as before.
    rc, out = run(tmp, **XGS136)
    check('OPNsense, its Thermal Sensors setting: as before',
          ("  ok    amdtemp survives a reboot: OPNsense's Thermal Sensors setting loads it\n" in out,
           asked('sysrc'), rc, out.rstrip().endswith('The chain is intact.')), (True, [], 0, True))
    put(PLACES[2], 'amdtemp_load="YES"\n')
    rc, out = run(tmp, FAKE_THERMAL='', **XGS136)
    check('OPNsense, no setting, amdtemp_load in loader.conf.local: as before',
          ('  ok    amdtemp survives a reboot: loader.conf.local loads it\n' in out, asked('sysrc')), (True, []))
    clean()
    put(PLACES[0], 'amdtemp_load="YES"\n')
    put(PLACES[3], 'kld_list="amdtemp"\n')
    SAID = ('thermal_hardware: set once already, and set to None on System: Settings: Miscellaneous - left as the '
            'owner has it')
    rc, out = run(tmp, FAKE_THERMAL='', FAKE_DEFAULTS_SAID=SAID, **XGS136)
    check('OPNsense, no setting and nothing in loader.conf.local: worth a look, its page, defaults.php, as before',
          ("  note  amdtemp is loaded by neither OPNsense's Thermal Sensors setting nor loader.conf.local - the reading "
           "will be gone after a reboot\n        set it on System: Settings: Miscellaneous, Thermal Sensors, Hardware: "
           "AMD K8, K10 and K11 CPU on-die thermal sensor, then Save\n        %s\n" % SAID) in out, True)
    check('... /boot/loader.conf and kld_list not counted, sysrc not asked',
          ('survives a reboot' in out, 'nothing loads amdtemp' in out, 'sysrc' in out, asked('sysrc')),
          (False, False, False, []))
    rc, out = run(tmp, FAKE_TEMP='0', **XGS136)
    check('OPNsense with no CPU temperature: its failure as before, with no kldload line',
          (NO_TEMP in out, 'kldload amdtemp' in out, PORTS_FAIL in out, rc), (True, False, False, 1))
    clean()

print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
