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
"""scripts/xgs/subnets.py against the ifconfig and netstat outputs of the cases issue 911 met: two
interfaces in one subnet with the route on either, a narrower subnet inside a wider one, three in one
group, and the addresses that must not count - loopback, a /32 and a point-to-point link. And MGMT
beside the coprocessor's ports through a VLAN or a LAGG over them, in a subnet or in a bridge. And the
virtual interfaces that are no port of the host (issue 1229), --link, the management link alone, and
--host, the host's own ports alone.
    python3 tools/test-subnets.py"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'opnsense',
                                'scripts', 'xgs'))
import subnets  # noqa: E402

NAMES = {'bridge0': {'key': 'lan', 'descr': 'LAN'}, 'igb0': {'key': 'opt16', 'descr': 'MGMT'},
         'oxp3': {'key': 'wan', 'descr': 'WAN'}, 'oxp0': {'key': 'opt1', 'descr': 'F1'}}
IFCONFIG = """lo0: flags=1008049<UP,LOOPBACK,RUNNING,MULTICAST,LOWER_UP> metric 0 mtu 16384
\tinet 127.0.0.1 netmask 0xff000000
igb0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.168.100.1 netmask 0xffffff00 broadcast 192.168.100.255
oxp3: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 203.0.113.51 netmask 0xffffff00 broadcast 203.0.113.255
bridge0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.168.100.60 netmask 0xffffff00 broadcast 192.168.100.255
\tinet 198.51.100.1 netmask 0xffffffff broadcast 198.51.100.1
tun0: flags=8051<UP,POINTOPOINT,RUNNING,MULTICAST> metric 0 mtu 1500
\tinet 192.168.100.200 netmask 0xffffff00
"""
NETSTAT_MGMT = """Destination        Gateway            Flags         Netif Expire
default            203.0.113.1        UGS            oxp3
203.0.113.0/24     link#5             U              oxp3
192.168.100.0/24   link#1             U              igb0
192.168.100.1      link#2             UHS             lo0
"""
failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s' % ('ok  ' if ok else 'FAIL', name) + ('' if ok else ': got %r, want %r' % (got, want)))


found = subnets.addresses(IFCONFIG)
check('loopback, /32 and point-to-point left out', [d for d, _ in found], ['igb0', 'oxp3', 'bridge0'])

groups = subnets.overlaps(found, subnets.routes(NETSTAT_MGMT), NAMES)
check('one group', len(groups), 1)
members = {m['device']: m for m in groups[0]['members']}
check('the two in it', sorted(members), ['bridge0', 'igb0'])
check('the route on MGMT', members['igb0']['route'], 'igb0')
check('MGMT loses nothing', members['igb0']['lost'], [])
check('LAN loses its subnet to igb0', members['bridge0']['lost'], [{'network': '192.168.100.0/24', 'route': 'igb0'}])

# The same addresses after MGMT was applied again: the route moved to the bridge (issue 911).
moved = NETSTAT_MGMT.replace('192.168.100.0/24   link#1             U              igb0',
                             '192.168.100.0/24   link#24            U           bridge0')
groups = subnets.overlaps(found, subnets.routes(moved), NAMES)
members = {m['device']: m for m in groups[0]['members']}
check('after MGMT applied again, MGMT loses its subnet to bridge0', members['igb0']['lost'],
      [{'network': '192.168.100.0/24', 'route': 'bridge0'}])
lines = subnets.text_lines(groups)
check('the text names who answers nothing',
      any('MGMT (igb0) answers nothing from 192.168.100.0/24: its replies leave by bridge0' in l for l in lines), True)

# A /24 inside a /22 (the home network of issue 911): the narrower route wins for its addresses.
wide = [('igb0', subnets.ipaddress.ip_interface('10.0.0.4/22')),
        ('bridge0', subnets.ipaddress.ip_interface('10.0.0.1/24'))]
table = {'10.0.0.0/22': 'igb0', '10.0.0.0/24': 'bridge0'}
groups = subnets.overlaps(wide, table, NAMES)
members = {m['device']: m for m in groups[0]['members']}
check('/22 MGMT loses the /24 inside it to the bridge', members['igb0']['lost'],
      [{'network': '10.0.0.0/24', 'route': 'bridge0'}])
check('/24 LAN keeps its own', members['bridge0']['lost'], [])

# Three in one group, linked through the widest.
three = [('igb0', subnets.ipaddress.ip_interface('10.0.0.1/16')),
         ('bridge0', subnets.ipaddress.ip_interface('10.0.0.65/26')),
         ('oxp0', subnets.ipaddress.ip_interface('10.0.0.129/25'))]
groups = subnets.overlaps(three, {}, NAMES)
check('three overlapping subnets are one group', [len(g['members']) for g in groups], [3])

# Nothing to say.
check('no overlap, no group', subnets.overlaps(found[:2], subnets.routes(NETSTAT_MGMT), NAMES), [])
check('no overlap, no text', subnets.text_lines([]), [])

# The management port mixed with the coprocessor's ports: in their bridge, or in a subnet they use.
BRIDGES_TEXT = """bridge0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tdescription: LAN (lan)
\tmember: oxp1 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
\tmember: oxp0 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
igb0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
"""
apart = subnets.bridges(BRIDGES_TEXT)
check('the bridge and its members read', apart, {'bridge0': ['oxp1', 'oxp0']})
groups = subnets.overlaps(found, subnets.routes(NETSTAT_MGMT), NAMES)
mixed = subnets.mgmt_mixed(groups, apart, NAMES)
check('MGMT in LAN\'s subnet: mixed, by subnet', [(m['device'], m['how'], [o['device'] for o in m['others']]) for m in mixed],
      [('igb0', 'subnet', ['bridge0'])])
check('the line for verify.sh', subnets.mgmt_lines(mixed),
      ['MGMT (igb0) shares a subnet with ports of the coprocessor: LAN (bridge0)'])
bridged = subnets.bridges(BRIDGES_TEXT.replace('\tmember: oxp0', '\tmember: igb0 flags=143<LEARNING>\n\tmember: oxp0'))
check('MGMT in the bridge: mixed, by bridge',
      [(m['device'], m['how']) for m in subnets.mgmt_mixed([], bridged, NAMES)], [('igb0', 'bridge')])
own = [('igb0', subnets.ipaddress.ip_interface('192.168.100.1/24')),
       ('bridge0', subnets.ipaddress.ip_interface('192.168.1.1/24'))]
check('MGMT on a subnet of its own: apart', subnets.mgmt_mixed(subnets.overlaps(own, {}, NAMES), apart, NAMES), [])
armada = {'bridge0': ['npup2', 'npup3'], 'bridge1': ['npup4']}
check('no port of the host itself, an XGS 136: apart', subnets.mgmt_mixed([], armada, NAMES), [])
link = [('mvmgmt0', subnets.ipaddress.ip_interface('192.168.1.2/24')),
        ('bridge0', subnets.ipaddress.ip_interface('192.168.1.1/24'))]
check('the coprocessor\'s own management link is not MGMT',
      subnets.mgmt_mixed(subnets.overlaps(link, {}, NAMES), apart, NAMES), [])
# The management link in a bridge is said, whatever else the bridge holds: an XGS 87's support bundle had
# mvmgmt0 in a bridge with its WAN port (2026-11-21), and until 2026-11-22 nothing here said it.
LINK_NAMES = dict(NAMES, mvmgmt0={'key': 'opt2', 'descr': 'NPUMGMT'}, bridge1={'key': 'opt5', 'descr': 'BR'})
bridged_link = subnets.bridges(BRIDGES_TEXT.replace('\tmember: oxp0', '\tmember: mvmgmt0 flags=143<LEARNING>\n'
                                                    '\tmember: oxp0')
                               + 'bridge1: flags=8843<UP> metric 0 mtu 1500\n\tmember: oxmgmt0 flags=143<LEARNING>\n'
                               '\tmember: igb1 flags=143<LEARNING>\n')
mixed = subnets.mgmt_mixed([], bridged_link, LINK_NAMES)
check('the management link in a bridge: said, by link',
      [(m['device'], m['how'], [o['device'] for o in m['others']]) for m in mixed],
      [('mvmgmt0', 'link', ['bridge0']), ('oxmgmt0', 'link', ['bridge1'])])
check('its line for verify.sh', subnets.mgmt_lines(mixed)[:1],
      ['NPUMGMT (mvmgmt0) is the management link to the coprocessor, and is in a bridge, which it never is: '
       'LAN (bridge0)'])

# A VLAN or a LAGG over the coprocessor's ports is on its side as much as the ports are: until
# 2026-11-06 either was taken for a device of its own, and MGMT sharing its subnet was not said.
STACKED = """igb0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.168.100.1 netmask 0xffffff00 broadcast 192.168.100.255
vlan0.10: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.168.100.20 netmask 0xffffff00 broadcast 192.168.100.255
\tgroups: vlan
\tvlan: 10 vlanproto: 802.1q vlanpcp: 0 parent interface: oxp2
lagg0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 198.51.100.1 netmask 0xffffff00 broadcast 198.51.100.255
\tlaggproto lacp lagghash l2,l3,l4
\tlaggport: oxp4 flags=1c<ACTIVE,COLLECTING,DISTRIBUTING>
\tlaggport: oxp5 flags=1c<ACTIVE,COLLECTING,DISTRIBUTING>
vlan1.5: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255
\tvlan: 5 vlanproto: 802.1q vlanpcp: 0 parent interface: igb0
bridge1: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tmember: vlan2.30 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
\tmember: igb1 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
vlan2.30: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tvlan: 30 vlanproto: 802.1q vlanpcp: 0 parent interface: lagg0
"""
lower = subnets.under(STACKED)
check('what each device is made over',
      lower, {'vlan0.10': ['oxp2'], 'lagg0': ['oxp4', 'oxp5'], 'vlan1.5': ['igb0'], 'bridge1': ['vlan2.30', 'igb1'],
              'vlan2.30': ['lagg0']})
vlan = [('igb0', subnets.ipaddress.ip_interface('192.168.100.1/24')),
        ('vlan0.10', subnets.ipaddress.ip_interface('192.168.100.20/24'))]
mixed = subnets.mgmt_mixed(subnets.overlaps(vlan, {}, NAMES), {}, NAMES, lower)
check('MGMT in the subnet of a VLAN over a front port: mixed, by subnet',
      [(m['device'], m['how'], [o['device'] for o in m['others']]) for m in mixed],
      [('igb0', 'subnet', ['vlan0.10'])])
lagg = [('igb0', subnets.ipaddress.ip_interface('198.51.100.9/24')),
        ('lagg0', subnets.ipaddress.ip_interface('198.51.100.1/24'))]
check('MGMT in the subnet of a LAGG of front ports: mixed, by subnet',
      [(m['device'], m['how']) for m in subnets.mgmt_mixed(subnets.overlaps(lagg, {}, NAMES), {}, NAMES, lower)],
      [('igb0', 'subnet')])
check('a host port in a bridge with a VLAN over a LAGG of front ports: mixed, by bridge',
      [(m['device'], m['how']) for m in subnets.mgmt_mixed([], subnets.bridges(STACKED), NAMES, lower)],
      [('igb1', 'bridge')])
host_vlan = [('vlan1.5', subnets.ipaddress.ip_interface('192.0.2.1/24')),
             ('igb0', subnets.ipaddress.ip_interface('192.0.2.2/24'))]
check('a VLAN over the host\'s own port is not the coprocessor\'s',
      subnets.mgmt_mixed(subnets.overlaps(host_vlan, {}, NAMES), {}, NAMES, lower), [])
# And as verify.sh and the Ports page ask it, with ifconfig and netstat read: one `ifconfig -a`.
answers = {('/sbin/ifconfig', '-a', 'inet'): STACKED, ('/sbin/ifconfig', '-a'): STACKED, ('/usr/bin/netstat', '-rn', '-4'): ''}
real_run, subnets.run = subnets.run, lambda argv: answers.get(tuple(argv), '')
real_portmap, subnets.portmap = subnets.portmap, None
try:
    lines = subnets.mgmt_lines(subnets.mgmt_mixed(subnets.overlaps()))
finally:
    subnets.run, subnets.portmap = real_run, real_portmap
check('subnets.py --mgmt says it', lines,
      ['igb1 is in a bridge with ports of the coprocessor: bridge1',
       'igb0 shares a subnet with ports of the coprocessor: vlan0.10'])

# A jail's epair in a bridge with the coprocessor's ports is no host port (issue 1229): it is not MGMT.
jail = subnets.bridges(BRIDGES_TEXT.replace('\tmember: oxp0', '\tmember: epair0a flags=143<LEARNING>\n'
                                            '\tmember: oxp0'))
check('a jail\'s epair in a bridge with the coprocessor\'s ports is not MGMT',
      [(m['device'], m['how']) for m in subnets.mgmt_mixed([], jail, NAMES)], [])
# The same epair with an address in a subnet a coprocessor port uses: the subnet check reads NOT_HOST too,
# so it is no host port there either. The host's own igb0 in that subnet is still said (the case above).
jail_net = [('oxp0', subnets.ipaddress.ip_interface('198.51.100.1/24')),
            ('epair0a', subnets.ipaddress.ip_interface('198.51.100.2/24'))]
check('a jail\'s epair in a subnet of the coprocessor\'s port is not MGMT',
      subnets.mgmt_mixed(subnets.overlaps(jail_net, {}, NAMES), {}, NAMES, {}), [])
# The virtual interfaces FreeBSD 15.1 names, none a port of the host (issue 1229), and ZeroTier's tap as
# FreeBSD's ZeroTier One renames it, zt and the network's ID in base32: until 2026-12-11 a VXLAN tunnel, a
# discard interface, a netgraph node or a ZeroTier network in a bridge with the coprocessor's ports, or in a
# subnet one of them uses, was called MGMT. What is a port of the host itself - a radio, a USB adapter or
# modem, a virtual machine's own port, and a NIC whose name starts as a netgraph node's does (nge) - still is.
ZT = 'ztrta7pq5nbcdef'
VIRTUAL = ['vxlan0', 'edsc0', 'disc0', 'me0', 'ngeth0', 'ng0', 'ppp0', 'pppoe0', 'pptp1', 'l2tp2', ZT]
HOST = ['igb0', 'wlan0', 'ue0', 'umb0', 'vtnet0', 'nge0']
check('the virtual interfaces are no port of the host', [d for d in VIRTUAL if not subnets.NOT_HOST.match(d)], [])
check('the host\'s own ports still are', [d for d in HOST if subnets.NOT_HOST.match(d)], [])
MEMBERS = ''.join('\tmember: %s flags=143<LEARNING>\n' % d for d in ('vxlan0', 'edsc0', 'ngeth0', ZT, 'ue0', 'wlan0'))
IN_BRIDGE = BRIDGES_TEXT.replace('\tmember: oxp0', MEMBERS + '\tmember: oxp0')
check('in a bridge with the coprocessor\'s ports: a VXLAN, a discard interface, a netgraph node, a ZeroTier '
      'network are not MGMT, a USB adapter and a radio are',
      [(m['device'], m['how']) for m in subnets.mgmt_mixed([], subnets.bridges(IN_BRIDGE), NAMES)],
      [('ue0', 'bridge'), ('wlan0', 'bridge')])
# In a subnet a coprocessor port uses, read from `ifconfig -a inet` as the check reads it: a netgraph
# node set to broadcast (ng_iface's NGM_IFACE_BROADCAST) is no point-to-point link, and its address counts.
IN_SUBNET = """oxp0: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255
vxlan0: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1450
\tinet 192.0.2.2 netmask 0xffffff00 broadcast 192.0.2.255
disc0: flags=8049<UP,LOOPBACK,RUNNING,MULTICAST> metric 0 mtu 1500
\tinet 192.0.2.3 netmask 0xffffff00
ng0: flags=88c3<UP,BROADCAST,RUNNING,NOARP,SIMPLEX,MULTICAST> metric 0 mtu 1500
\tinet 192.0.2.4 netmask 0xffffff00 broadcast 192.0.2.255
ue0: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500
\tinet 192.0.2.5 netmask 0xffffff00 broadcast 192.0.2.255
%s: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 2800
\tinet 192.0.2.6 netmask 0xffffff00 broadcast 192.0.2.255
""" % ZT
check('in a subnet of a coprocessor\'s port: a VXLAN, a discard interface, a netgraph node, a ZeroTier network '
      'are not MGMT, a USB adapter is',
      [(m['device'], m['how']) for m in subnets.mgmt_mixed(subnets.overlaps(subnets.addresses(IN_SUBNET), {}, NAMES),
                                                           {}, NAMES, {})],
      [('ue0', 'subnet')])

# --host and --link (issue 1229), for verify.sh on a model with no management port: --host says the host's own
# ports mixed with the coprocessor's and not the management link, --link the link in a bridge and nothing else.
# --mgmt, on the same interfaces, says both.
ARMADA_BRIDGES = """bridge0: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500
\tmember: npup2 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
\tmember: ue0 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
bridge1: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500
\tmember: npup1 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
\tmember: mvmgmt0 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>
mvmgmt0: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500
"""


def said(argv, text):
    answers = {('/sbin/ifconfig', '-a', 'inet'): text, ('/sbin/ifconfig', '-a'): text,
               ('/usr/bin/netstat', '-rn', '-4'): ''}
    real = (subnets.run, subnets.portmap, sys.stdout)
    subnets.run, subnets.portmap = (lambda a: answers.get(tuple(a), '')), None
    sys.stdout = out = io.StringIO()
    try:
        rc = subnets.main(['subnets.py'] + argv)
    finally:
        subnets.run, subnets.portmap, sys.stdout = real
    return rc, out.getvalue().splitlines()


LINK_LINE = 'mvmgmt0 is the management link to the coprocessor, and is in a bridge, which it never is: bridge1'
check('subnets.py --link: the link in a bridge alone', said(['--link'], ARMADA_BRIDGES), (0, [LINK_LINE]))
check('... where --mgmt says the host\'s port too', said(['--mgmt'], ARMADA_BRIDGES),
      (0, ['ue0 is in a bridge with ports of the coprocessor: bridge0', LINK_LINE]))
check('subnets.py --link: nothing when the link is in no bridge',
      said(['--link'], ARMADA_BRIDGES.replace('\tmember: mvmgmt0 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>\n',
                                              '')), (0, []))
check('subnets.py --host: the host\'s port in a bridge alone, not the link', said(['--host'], ARMADA_BRIDGES),
      (0, ['ue0 is in a bridge with ports of the coprocessor: bridge0']))
check('subnets.py --host: nothing when no port of the host\'s is beside the coprocessor\'s, the link or not',
      said(['--host'], ARMADA_BRIDGES.replace('\tmember: ue0 flags=143<LEARNING,DISCOVER,AUTOEDGE,AUTOPTP>\n', '')),
      (0, []))
# A USB adapter the first boot made MGMT on an XGS 136, in a subnet a front port uses.
ARMADA_SUBNET = """npup2: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST,LOWER_UP> metric 0 mtu 1500
\tinet 192.0.2.1 netmask 0xffffff00 broadcast 192.0.2.255
ue0: flags=8843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500
\tinet 192.0.2.5 netmask 0xffffff00 broadcast 192.0.2.255
"""
check('subnets.py --host: the host\'s port in a subnet of a front port\'s', said(['--host'], ARMADA_SUBNET),
      (0, ['ue0 shares a subnet with ports of the coprocessor: npup2']))

print('all passed' if failures == 0 else '%d failed' % failures)
sys.exit(1 if failures else 0)
