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
"""
Interfaces whose IPv4 subnets overlap - for the Ports page, verify.sh and the support bundle (issue 911).

    subnets.py           JSON: {"overlaps": [...]}, each a group of addresses whose subnets overlap,
                         with the route the system keeps for each subnet
    subnets.py --text    the same as lines for verify.sh; nothing when there is no overlap
    subnets.py --mgmt    the host's own ports (MGMT) mixed with the coprocessor's - in their bridge or in a
                         subnet they use - as lines for verify.sh; nothing when MGMT is apart. And the
                         coprocessor's management link (NPUMGMT) in a bridge, which it never is
    subnets.py --host    the host's own ports mixed with the coprocessor's alone, as lines for verify.sh:
                         --mgmt without the management link. On an ARMADA model, which has no MGMT, a
                         port the host was given - a USB network adapter - is still one
    subnets.py --link    the management link in a bridge alone, as lines for verify.sh: on an ARMADA model
                         where --host says nothing, there is no port of the host's own to keep apart

WHY IT IS WORTH A WARNING. Two interfaces in one subnet share one route, and FreeBSD keeps it on one of
them: the one whose address was there first. The other's address is up and answers nothing from that
subnet - its replies leave by the interface that holds the route, cable or no cable. Which one holds it
changes whenever either is applied again: saving its page, or its link coming up (OPNsense applies an
interface again when its cable is plugged in). Measured on the XGS 3300 (issue 911): the LAN bridge,
with no port plugged in, given an address in MGMT's subnet; saving MGMT's page moved the route to the
bridge, and MGMT stopped answering ping and the web GUI. A DHCP address counts as much as a static one,
which is why the addresses are read from the system rather than from config.xml: OPNsense itself does
not check an overlap when one side is DHCP.

Read-only: ifconfig, netstat and config.xml.
"""
import ipaddress
import json
import re
import subprocess
import sys

try:
    import portmap
except ImportError:
    portmap = None

# The coprocessor's ports, by the drivers' names: OCTEON TX's oxp and ARMADA's npup.
COPROCESSOR = re.compile(r'^(oxp|npup)[0-9]+$')
# What is not a port of the host itself: the coprocessor's ports, its management links and the
# inspector's interface, and the virtual ones. MGMT on an XGS 3300 (igb0) is what is left.
# The virtual ones added for issue 1229, by the names FreeBSD 15.1 gives them, none ever a port of the host:
# vxlan, a VXLAN tunnel, an Ethernet interface a bridge takes (sys/net/if_vxlan.c, vxlan_name); edsc, the
# Ethernet discard interface, which edsc(4) offers for a bridge (OPNsense 26.7.11's bridge refused one when
# tried, 2026-12-11); disc, the discard interface, which takes an address (if_disc.c); me, a
# minimal-encapsulation tunnel (if_me.c); netgraph's ngeth, an Ethernet node (ng_eiface), and ng, its
# interface node (ng_iface), point-to-point unless set to broadcast - with a digit after it, as nge0 is a
# NIC's (nge(4)); and ppp, pppoe, pptp and l2tp, the names OPNsense gives mpd5's links
# (interfaces_ppps_edit.php, $ppp['if']). me and mpd5's links are point-to-point: addresses() leaves them out
# and no bridge takes them (if_bridge.c, bridge_ioctl_add()), so naming them changes nothing said; they are
# named so that the list says what is no port, as gif and gre are.
# And zt, ZeroTier One's tap (os-zerotier's), which it renames zt and the network's ID in base32 on FreeBSD
# (osdep/BSDEthernetTap.cpp): an Ethernet interface that takes an address and a bridge, a tunnel as ovpn
# and wg are.
# Left out, each a port of the host itself: wlan, the host's own radio; ue, a USB network adapter; umb, a USB
# modem; vtnet, a virtual machine's own port. And geneve, which FreeBSD 15.1 does not have.
NOT_HOST = re.compile(r'^(oxp|npup|oxips|mvmgmt|oxmgmt|bridge|vlan|lagg|lo|enc|pflog|pfsync|tun|tap|ovpn|'
                      r'wg|gif|gre|ipsec|stf|carp|epair|vxlan|edsc|disc|me[0-9]|ngeth|ng[0-9]|ppp|pptp|l2tp|zt)')
# The coprocessor's management link, this host's end: never bridged (docs/npuep/mvmgmt-in-opnsense.md).
MGMT_LINK = re.compile(r'^(mvmgmt|oxmgmt)[0-9]+$')


def run(argv):
    try:
        out = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ''
    return out.stdout if out.returncode == 0 else ''


def addresses(text=None):
    """[(device, ip_interface)] from `ifconfig -a inet`: every IPv4 address with a subnet - not loopback,
    not a /32 (a VIP or a host route), not a point-to-point link, whose far end is not a subnet."""
    text = run(['/sbin/ifconfig', '-a', 'inet']) if text is None else text
    found, dev, p2p = [], None, False
    for line in text.splitlines():
        head = re.match(r'^([a-z][a-z0-9_.]*): flags=[0-9a-f]+<([^>]*)>', line)
        if head:
            dev, p2p = head.group(1), 'POINTOPOINT' in head.group(2).split(',')
            continue
        m = re.match(r'^\s+inet (\d+\.\d+\.\d+\.\d+) netmask (0x[0-9a-f]+)', line)
        if not m or dev is None or dev.startswith('lo') or p2p:
            continue
        prefix = bin(int(m.group(2), 16)).count('1')
        if prefix >= 32:
            continue
        found.append((dev, ipaddress.ip_interface('%s/%d' % (m.group(1), prefix))))
    return found


def routes(text=None):
    """{network string: device} for the connected IPv4 routes, from `netstat -rn -4`."""
    text = run(['/usr/bin/netstat', '-rn', '-4']) if text is None else text
    out = {}
    for line in text.splitlines():
        cols = line.split()
        if len(cols) >= 4 and '/' in cols[0] and cols[1].startswith('link#') and 'U' in cols[2]:
            out[cols[0]] = cols[3]
    return out


def overlaps(found=None, table=None, names=None):
    """Groups of two or more addresses on different devices whose subnets overlap."""
    found = addresses() if found is None else found
    table = routes() if table is None else table
    if names is None:
        names = portmap.assignments() if portmap is not None else {}
    # Connected groups: an address that overlaps one already in a group joins it, and groups an
    # address links are merged, so three overlapping subnets come out as one group, not two.
    groups = []
    for i, (dev, addr) in enumerate(found):
        for other_dev, other in found[i + 1:]:
            if other_dev == dev or not addr.network.overlaps(other.network):
                continue
            pair = {(dev, addr), (other_dev, other)}
            touching = [g for g in groups if g & pair]
            for g in touching:
                groups.remove(g)
                pair |= g
            groups.append(pair)
    out = []
    for group in groups:
        members = []
        for dev, addr in sorted(group, key=lambda m: (m[1].network.prefixlen, m[0])):
            name = names.get(dev, {})
            members.append({
                'device': dev,
                'key': name.get('key', ''),
                'descr': name.get('descr', ''),
                'address': str(addr),
                'network': str(addr.network),
                # the device the system sends this subnet to: this one, another, or none
                'route': table.get(str(addr.network), ''),
            })
        # What each one cannot answer from: its own subnet when another holds the route, and any
        # narrower subnet inside it routed elsewhere - the narrower route wins for those addresses.
        for m in members:
            lost = []
            if m['route'] != m['device']:
                lost.append({'network': m['network'], 'route': m['route']})
            mine = ipaddress.ip_network(m['network'])
            for o in members:
                theirs = ipaddress.ip_network(o['network'])
                if (theirs.prefixlen > mine.prefixlen and theirs.subnet_of(mine)
                        and o['route'] and o['route'] != m['device']):
                    lost.append({'network': o['network'], 'route': o['route']})
            m['lost'] = lost
        out.append({'members': members})
    return out


def bridges(text=None):
    """{bridge: [member devices]} from `ifconfig -a`."""
    text = run(['/sbin/ifconfig', '-a']) if text is None else text
    out, dev = {}, None
    for line in text.splitlines():
        head = re.match(r'^([a-z][a-z0-9_.]*): flags=', line)
        if head:
            dev = head.group(1)
            continue
        m = re.match(r'^\s+member: (\S+)', line)
        if m and dev and dev.startswith('bridge'):
            out.setdefault(dev, []).append(m.group(1))
    return out


def under(text=None):
    """{device: [the devices it is made over]} from `ifconfig -a`: a bridge's members, a LAGG's ports
    and a VLAN's parent."""
    text = run(['/sbin/ifconfig', '-a']) if text is None else text
    out, dev = {}, None
    for line in text.splitlines():
        head = re.match(r'^([a-z][a-z0-9_.]*): flags=', line)
        if head:
            dev = head.group(1)
            continue
        m = (re.match(r'^\s+(?:member|laggport): (\S+)', line) or
             re.match(r'^\s+vlan: \d+.*\sparent interface: (\S+)', line))
        if m and dev:
            out.setdefault(dev, []).append(m.group(1))
    return out


def mgmt_mixed(groups=None, members=None, names=None, lower=None):
    """The host's own ports - MGMT on an XGS 3300 - in a bridge with the coprocessor's ports, or in a subnet
    one of them uses (the coprocessor's port itself, or a bridge, a VLAN or a LAGG over one). MGMT reaches
    the host's CPU on its own; the coprocessor's ports reach it only through the coprocessor. Mixed, the
    host has two ways into one network and keeps one route for it, so one of them answers nothing (issue
    911). `lower` is under()'s answer, read from the same `ifconfig -a` as the bridges when this reads
    them; a caller that gives the bridges alone gets the bridges alone. Until 2026-11-06 a VLAN or a LAGG
    over the coprocessor's ports was taken for a device of its own, and MGMT in a subnet with one, or in
    a bridge with one, was not said.

    And the coprocessor's management link in any bridge (how "link"): the link is a wire to the
    coprocessor's own Linux, with its fixed link-local pair, and a bridge carries it to a network that
    is not its own. An XGS 87's support bundle had its WAN bridged with mvmgmt0 (2026-11-21), and
    nothing here said it until 2026-11-22: the link is no port of the host itself."""
    if members is None:
        text = run(['/sbin/ifconfig', '-a'])
        members = bridges(text)
        lower = under(text) if lower is None else lower
    lower = members if lower is None else lower
    groups = overlaps() if groups is None else groups
    if names is None:
        names = portmap.assignments() if portmap is not None else {}

    def name(dev):
        n = names.get(dev, {})
        return {'device': dev, 'key': n.get('key', ''), 'descr': n.get('descr', '')}

    def coprocessor_side(dev, seen=()):
        # the coprocessor's port, or a device made over one, as far down as they go: a bridge of a VLAN
        # over a LAGG of front ports is on the coprocessor's side as much as the ports are
        return bool(COPROCESSOR.match(dev)) or (dev not in seen and any(
            coprocessor_side(m, seen + (dev,)) for m in lower.get(dev, [])))

    out = []
    for bridge in sorted(members):
        ports = members[bridge]
        for dev in ports:
            if MGMT_LINK.match(dev):
                out.append(dict(name(dev), how='link', others=[name(bridge)]))
        if any(coprocessor_side(m) for m in ports):
            for dev in ports:
                if not NOT_HOST.match(dev):
                    out.append(dict(name(dev), how='bridge', others=[name(bridge)]))
    for group in groups:
        devs = [m['device'] for m in group['members']]
        sides = [d for d in devs if coprocessor_side(d)]
        for dev in devs:
            if sides and not NOT_HOST.match(dev) and dev not in sides:
                out.append(dict(name(dev), how='subnet', others=[name(d) for d in sides]))
    return out


def mgmt_lines(mixed):
    lines = []
    for m in mixed:
        if m['how'] == 'link':
            lines.append('%s is the management link to the coprocessor, and is in a bridge, which it never is: %s'
                         % (describe(m), ', '.join(describe(o) for o in m['others'])))
            continue
        what = 'is in a bridge with ports of the coprocessor' if m['how'] == 'bridge' else \
            'shares a subnet with ports of the coprocessor'
        lines.append('%s %s: %s' % (describe(m), what, ', '.join(describe(o) for o in m['others'])))
    return lines


def describe(member):
    return '%s (%s)' % (member['descr'], member['device']) if member['descr'] else member['device']


def text_lines(groups):
    lines = []
    for group in groups:
        members = group['members']
        lines.append('%s share a subnet: %s' % (
            ' and '.join(describe(m) for m in members),
            ', '.join('%s %s' % (m['device'], m['address']) for m in members)))
        for network in sorted({m['network'] for m in members}):
            owner = next((m['route'] for m in members if m['network'] == network and m['route']), '')
            lines.append('  %s is routed by %s' % (network, owner or 'none of them'))
        for m in members:
            for lost in m['lost']:
                lines.append('  %s answers nothing from %s: its replies leave by %s' % (
                    describe(m), lost['network'], lost['route'] or 'no interface'))
    return lines


def main(argv):
    if '--link' in argv[1:]:
        # the bridges alone: the link in one is said whatever the subnets are
        for line in mgmt_lines([m for m in mgmt_mixed([]) if m['how'] == 'link']):
            print(line)
        return 0
    groups = overlaps()
    if '--text' in argv[1:]:
        for line in text_lines(groups):
            print(line)
        return 0
    if '--mgmt' in argv[1:]:
        for line in mgmt_lines(mgmt_mixed(groups)):
            print(line)
        return 0
    if '--host' in argv[1:]:
        for line in mgmt_lines([m for m in mgmt_mixed(groups) if m['how'] != 'link']):
            print(line)
        return 0
    print(json.dumps({'status': 'ok', 'overlaps': groups, 'mgmt_mixed': mgmt_mixed(groups)}))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
