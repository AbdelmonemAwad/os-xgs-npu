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
"""scripts/xgs/status.py's fastpath_share: the fast path's share of the frames that arrived on the
front ports, from each driver's lif_counted ("in" only) against the frames it handed the host, and the
reason counters each family's driver has - read from a made-up sysctl tree, nothing else. And XGS:
Overview's words for them (status.volt, REASONS): a row for each reason, and the two netmap rows naming
both readers of a port in netmap mode, which the one count holds (discussion 1276). And when the pages
say that the Intrusion Detection does not see what the coprocessor carries (intrusion_detection).

    python3 tools/test-fastpath-share.py"""
import os
import re
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs'))
import status  # noqa: E402

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def tree(values):
    status.sysctl = lambda name: values.get(name)
    status.sysctl_int = lambda name: int(values[name]) if name in values else None


tree({
    'dev.octep.0.dp.lif_counted': 'oxp0  in 300 packets 450000 bytes  out 0 packets 0 bytes\n'
                                  'oxp1  in 0 packets 0 bytes  out 300 packets 450000 bytes\n',
    'dev.octep.0.dp.rx_done': '100',
    'dev.octep.0.dp.netmap_refused': '4',
    'dev.octep.0.dp.flow_excluded': '9',
})
fp = status.fastpath_share('octeontx')
check('XGS 3300: forwarded frames, in only', fp['forwarded_frames'], 300)
check('XGS 3300: the share against the host\'s', fp['share'], 0.75)
check('XGS 3300: only the counters the driver has',
      [(r['key'], r['count'], r['unit']) for r in fp['reasons']],
      [('excluded', 9, 'attempts'), ('netmap', 4, 'connections')])

tree({
    'dev.npuep.0.flow.lif_counted': 'npup1 (Port1)  in 0 packets 0 bytes  out 0 packets 0 bytes\n',
    'dev.npuep.0.giu.rx_packets': '0',
    'dev.npuep.0.flow.ipsec_refused': '2',
})
fp = status.fastpath_share('armada')
check('XGS 136: nothing counted, no share', fp['share'], None)
check('XGS 136: its own counter names', [r['counter'] for r in fp['reasons']], ['flow.ipsec_refused'])

# The two netmap rows: the drivers count a connection on a port in netmap mode whatever reads it there -
# the Intrusion Detection in IPS mode, or Zenarmor's emulated netmap - as they see the port's netmap
# capability and not its reader. Each family has both counters.
tree({'dev.octep.0.dp.netmap_refused': '3', 'dev.octep.0.dp.netmap_cut_refused': '1'})
check('XGS 3300: both netmap counters',
      [(r['key'], r['count'], r['counter']) for r in status.fastpath_share('octeontx')['reasons']],
      [('netmap', 3, 'dp.netmap_refused'), ('netmap_cut', 1, 'dp.netmap_cut_refused')])
tree({'dev.npuep.0.flow.netmap_refused': '5', 'dev.npuep.0.flow.netmap_cut_refused': '2'})
check('XGS 136: both netmap counters',
      [(r['key'], r['count'], r['counter']) for r in status.fastpath_share('armada')['reasons']],
      [('netmap', 5, 'flow.netmap_refused'), ('netmap_cut', 2, 'flow.netmap_cut_refused')])

with open(os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'views', 'OPNsense', 'XGS', 'status.volt'),
          encoding='utf-8') as handle:
    VOLT = handle.read()
BLOCK = re.search(r'const REASONS = \{(.*?)\n        \};', VOLT, re.S)
LABELS = dict(re.findall(r"^\s*(\w+): \"\{\{ lang\._\('(.*?)'\) \}\}\"", BLOCK.group(1), re.M)) if BLOCK else {}
check('the Overview: a row for each reason status.py gives',
      sorted(set(row[0] for row in status.FASTPATH_REASONS) - set(LABELS)), [])
check('... and none it never gives', sorted(set(LABELS) - set(row[0] for row in status.FASTPATH_REASONS)), [])
for key in ('netmap', 'netmap_cut'):
    label = LABELS.get(key, '')
    check('... the %s row names the port in netmap mode and both its readers' % key,
          ('netmap mode' in label, 'Intrusion Detection in IPS mode' in label, 'Zenarmor' in label),
          (True, True, True))

# What the Intrusion Detection is given, by its mode: in Divert mode what a firewall rule hands it, all of which a
# driver with that counter keeps with the host. One without it, still running after an update, does not.
OLD, NEW = {'dev.npuep.0.flow.ips_new': '1'}, {'dev.npuep.0.flow.ips_new': '1', 'dev.npuep.0.flow.divert_kept': '0'}
with tempfile.TemporaryDirectory() as folder:
    for mode, driver, on, want in (
            ('pcap', NEW, 1, True), ('netmap', NEW, 1, False), ('netmap', {}, 1, True), ('divert', OLD, 1, True),
            ('divert', NEW, 1, False), ('divert', {'dev.octep.0.dp.flow_divert_kept': '7'}, 1, False),
            ('divert', OLD, 0, False)):
        tree(driver)
        path = os.path.join(folder, 'config.xml')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('<opnsense><OPNsense><IDS><general><enabled>%d</enabled><mode>%s</mode></general></IDS>'
                         '</OPNsense></opnsense>' % (on, mode))
        check('the Intrusion Detection %s in %s mode, %s' % (
            'on' if on else 'off', mode, 'the driver keeps what a rule hands it' if len(driver) > 1 or
            'dev.octep.0.dp.flow_divert_kept' in driver else 'an older driver'),
            status.intrusion_detection(path)['uninspected'], want)

# In IPS mode what was lost in front of Suricata on everything it reads, netstat's Idrop, and what the driver put on
# the inspected path. netstat names an interface once more for each of its addresses, without that count.
NETSTAT = ('{"statistics": {"interface": ['
           '{"name":"npup2","flags":"0x8b43","mtu":1500,"network":"<Link#3>","received-packets":90,"received-errors":0,'
           '"dropped-packets":3,"sent-packets":80,"send-errors":0,"collisions":0}, '
           '{"name":"npup2","flags":"0x8b43","network":"192.0.2.0/24","address":"192.0.2.1","received-packets":9,"sent-packets":8}, '
           '{"name":"npup9","mtu":1500,"network":"<Link#4>","dropped-packets":77}, '
           '{"name":"oxips0","mtu":1500,"network":"<Link#5>","dropped-packets":1401}]}}')
CONFIG = ('<opnsense><interfaces><lan><if>npup2</if></lan><opt1><if>npup3</if><descr>DMZ</descr></opt1></interfaces><OPNsense>'
          '<IDS><general><enabled>%d</enabled><mode>%s</mode><interfaces>lan,opt1</interfaces></general></IDS>'
          '<XGS><general><inspect_then_hardware>%d</inspect_then_hardware></general></XGS></OPNsense></opnsense>')
LAN, INSPECTED = ({'interface': 'LAN', 'device': 'npup2', 'frames': 3}, {'interface': None, 'device': 'oxips0', 'frames': 1401})
said, asked = [NETSTAT], []
status.subprocess = types.SimpleNamespace(SubprocessError=OSError, run=lambda argv, **kw: asked.append(argv) or types.SimpleNamespace(
    stdout=said[0], stderr='', returncode=0))
with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, 'config.xml')
    for what, mode, on, then, driver, want in (
            ('IPS mode, Inspect, then hardware on', 'netmap', 1, 1, {'dev.npuep.0.flow.ips_new': '1', 'dev.npuep.0.ips.up': '9402043'},
             (9402043, [INSPECTED, LAN])),
            ('the same on an XGS 3300', 'netmap', 1, 1, {'dev.octep.0.dp.ips_new': '1', 'dev.octep.0.dp.ips_up': '7'}, (7, [INSPECTED, LAN])),
            ('IPS mode without it', 'netmap', 1, 0, {'dev.npuep.0.flow.ips_new': '0', 'dev.npuep.0.ips.up': '5'}, (None, [LAN])),
            ('IDS mode', 'pcap', 1, 1, {'dev.npuep.0.flow.ips_new': '1'}, (None, [])),
            ('off', 'netmap', 0, 1, {'dev.npuep.0.flow.ips_new': '1'}, (None, []))):
        tree(driver)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(CONFIG % (on, mode, then))
        ids = status.intrusion_detection(path)
        check('lost in front of it, %s' % what, (ids['handed'], ids['lost']), want)
    tree({'dev.npuep.0.flow.ips_new': '1'})
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(CONFIG % (1, 'netmap', 1))
    for what, text in (('nothing', ''), ('something else', '{"statistics": []}')):
        said[0] = text
        check('netstat answering %s: no number given' % what, status.intrusion_detection(path)['lost'], [])
check('netstat asked without -d, which has a second count by that name', sorted(set(map(tuple, asked))),
      [('/usr/bin/netstat', '-i', '-n', '--libxo', 'json')])

tree({})
fp = status.fastpath_share('armada')
check('no driver: nothing at all', (fp['forwarded_frames'], fp['host_frames'], fp['share'], fp['reasons']),
      (None, None, None, []))

sys.exit(1 if failures else 0)
