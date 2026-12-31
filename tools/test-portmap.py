#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
"""scripts/xgs/portmap.py - the VLANs on each front port for the Ports page (2026-11-14): a VLAN
subinterface found by its parent in ifconfig, its tag, and the bridge it is in, if any. The text is
made up as FreeBSD's ifconfig prints it; nothing here comes from an appliance. And what the page says of
the switch chip on the XGS 87 to 138 where the network agent came after the boot had stopped waiting for it.

    python3 tools/test-portmap.py
"""
import importlib.util
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs'))
spec = importlib.util.spec_from_file_location(
    'portmap', os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'portmap.py'))
pm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pm)

failures = 0


def check(what, got, want):
    global failures
    if got != want:
        failures += 1
        print(f'FAIL {what}: got {got!r}, want {want!r}')
    else:
        print(f'ok   {what}')


IFCONFIG = """oxp0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tdescription: LAN
\tether 02:00:00:00:00:01
\tmedia: Ethernet autoselect (1000baseT <full-duplex>)
\tstatus: active
oxp1: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tether 02:00:00:00:00:02
\tstatus: no carrier
vlan20: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tether 02:00:00:00:00:01
\tgroups: vlan
\tvlan: 20 vlanproto: 802.1q vlanpcp: 0 parent interface: oxp0
vlan5: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tvlan: 5 vlanproto: 802.1q vlanpcp: 0 parent interface: oxp0
vlan30: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tvlan: 30 vlanproto: 802.1q vlanpcp: 0 parent interface: igb0
bridge0: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500
\tmember: vlan5 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
\tmember: oxp1 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
"""

pm.run = lambda argv: IFCONFIG
ports = {p['device']: p for p in pm.interfaces('oxp')}
check('the front ports, and nothing else', sorted(ports), ['oxp0', 'oxp1'])
check('a port\'s VLANs by tag, each with its bridge', ports['oxp0']['vlans'],
      [{'device': 'vlan5', 'tag': 5, 'bridge': 'bridge0'}, {'device': 'vlan20', 'tag': 20, 'bridge': None}])
check('a port with none', ports['oxp1']['vlans'], [])
check('a port\'s own bridge', ports['oxp1']['bridge'], 'bridge0')
check('the limit the drivers keep', pm.VLAN_LIF_MAX, 64)


# the switch chip: the boot's words, and the driver's where the network agent came after them
GAVE_UP = "2026-12-29 04:01 UTC not set: the coprocessor's port control did not answer on this boot"
FOLLOWS = "2026-12-29 04:01 UTC set by the network agent from each port's MTU"
JUMBO = '2026-12-29 04:01 UTC 10,240 bytes on 12 ports'
asked = []


def sysctl(answer):
    def run(argv):
        asked.append(argv)
        return answer
    return run


with tempfile.TemporaryDirectory() as d:
    pm.SWITCH_STATE = os.path.join(d, 'switch-jumbo.state')
    pm.run = sysctl('1\n1\n')
    now = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d UTC looked at: the network agent sets each port's limit from its MTU$")
    check('an agent there and no word of the boot yet', bool(now.match(pm.switch_state('armada') or '')), True)
    check('no word of the boot on the other family', pm.switch_state('octeontx'), None)
    with open(pm.SWITCH_STATE, 'w', encoding='utf-8') as f:
        f.write(GAVE_UP + '\n')
    said = pm.switch_state('armada')
    check('an agent that came after the wait', bool(now.match(said)), True)
    check('and with the time it is seen, not the boot\'s', said[:16] != GAVE_UP[:16], True)
    for answer in ('0\n1\n', '1\n0\n', ''):
        pm.run = sysctl(answer)
        check(f'not there, or given no MTU ({answer!r})', pm.switch_state('armada'), GAVE_UP)
    pm.run = sysctl('1\n1\n')
    for words in (FOLLOWS, JUMBO):
        with open(pm.SWITCH_STATE, 'w', encoding='utf-8') as f:
            f.write(words + '\n')
        asked.clear()
        check(f'as it is written: {words[21:45]}', pm.switch_state('octeontx'), words)
        check('and the driver is not asked', asked, [])
    with open(pm.SWITCH_STATE, 'w', encoding='utf-8') as f:
        f.write(FOLLOWS + '\n')
    check('what the boot said of an agent in time stays, with its time', pm.switch_state('armada'), FOLLOWS)

print('all passed' if not failures else f'{failures} failed')
sys.exit(1 if failures else 0)
