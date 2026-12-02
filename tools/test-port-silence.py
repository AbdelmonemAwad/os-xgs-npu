#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
"""The problem reporter's record of the front ports (#1238), away from the appliance: reporter.py's
from_ports() against a made-up XGS 136 whose ifconfig, netstat, sysctl and kenv answer as a test sets
them, and a clock the test moves five minutes a look.

Checked: each look keeps every front port's link, whether it has an address of its own, its counters,
and the driver's receive counters per front port, for the last hour of the boot with its first look;
a port with its link and an address that has counted nothing in for ten minutes while it sent is
reported once a boot, with its counters at each look and the driver's; one that receives, has no link,
has only a link-local address, sends nothing, or has not been looked at for ten minutes is not; the
next boot keeps the first and last look of the one before and its report carries them; and no address
is kept or shown.

    python3 tools/test-port-silence.py
"""
import importlib.util
import json
import os
import shutil
import tempfile
import time
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'reporter.py')
BOOT = 1796000000
LOCAL = '192.0.2.1'


def load_reporter(root, state):
    os.environ['XGS_REPORT_ROOT'] = root
    os.environ['XGS_REPORT_STATE'] = state
    try:
        spec = importlib.util.spec_from_file_location('reporter_ports', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        del os.environ['XGS_REPORT_ROOT']
        del os.environ['XGS_REPORT_STATE']
    return module


class Box:
    """An XGS 136's front ports, as ifconfig, netstat and sysctl give them, and kenv by boot."""

    def __init__(self):
        self.boot = BOOT
        self.now = BOOT + 60
        self.envs = {}
        self.calls = []
        # name: link, addresses, in, out
        self.ports = {
            'npup13': {'link': 'active', 'inet': [LOCAL], 'inet6': ['fe80::1'], 'in': 0, 'out': 10},
            'npup1': {'link': 'active', 'inet': ['198.51.100.1'], 'inet6': [], 'in': 100, 'out': 100},
            'npup2': {'link': 'no carrier', 'inet': ['203.0.113.1'], 'inet6': [], 'in': 0, 'out': 5},
            'npup3': {'link': 'active', 'inet': [], 'inet6': ['fe80::3'], 'in': 0, 'out': 50},
            'npup4': {'link': 'active', 'inet': [], 'inet6': ['2001:db8::4'], 'in': 0, 'out': 7},
        }
        self.rx = {'Port1': 100, 'PortF1': 0}

    def tick(self, out=1, received=10):
        """Five minutes on: npup13 sends and receives nothing; npup1 both; npup4 neither."""
        self.now += 300
        self.ports['npup13']['out'] += out
        self.ports['npup1']['in'] += received
        self.ports['npup1']['out'] += received
        self.ports['npup2']['out'] += 1
        self.ports['npup3']['out'] += 1
        self.rx['Port1'] += received

    def reboot(self):
        self.boot = self.now + 30
        self.now = self.boot + 60
        for port in self.ports.values():
            port['in'] = port['out'] = 0
        self.rx = {key: 0 for key in self.rx}

    def ifconfig(self):
        text = 'em0: flags=1008843<UP,BROADCAST,RUNNING> metric 0 mtu 1500\n\tinet 10.0.0.1 netmask 0xff000000\n' \
               '\tstatus: active\n'
        for name, port in sorted(self.ports.items()):
            text += '%s: flags=1008843<UP,BROADCAST,RUNNING,SIMPLEX,MULTICAST> metric 0 mtu 1500\n' % name
            text += '\toptions=0\n\tether 02:00:00:00:00:01\n'
            for address in port['inet']:
                text += '\tinet %s netmask 0xffffff00 broadcast %s\n' % (address, address)
            for address in port['inet6']:
                text += '\tinet6 %s%%%s prefixlen 64 scopeid 0x1\n' % (address, name)
            text += '\tmedia: Ethernet autoselect (1000baseT <full-duplex>)\n\tstatus: %s\n' % port['link']
        return text

    def netstat(self):
        rows = [{'name': 'em0', 'network': '<Link#1>', 'received-packets': 5, 'sent-packets': 5}]
        for name, port in sorted(self.ports.items()):
            rows.append({'name': name, 'flags': '0x8843', 'mtu': 1500, 'network': '<Link#%s>' % name[4:],
                         'address': '02:00:00:00:00:01', 'received-packets': port['in'], 'received-errors': 0,
                         'dropped-packets': 0, 'received-bytes': port['in'] * 60, 'sent-packets': port['out'],
                         'send-errors': 0, 'sent-bytes': port['out'] * 60, 'collisions': 0})
            for address in port['inet']:
                rows.append({'name': name, 'network': address + '/24', 'address': address,
                             'received-packets': 99, 'sent-packets': 99})
        return json.dumps({'statistics': {'interface': rows}})

    def run(self, argv, timeout=10):
        self.calls.append(list(argv))
        name = argv[0]
        if name == '/sbin/ifconfig':
            return self.ifconfig()
        if name == '/usr/bin/netstat':
            return self.netstat()
        if name == '/sbin/sysctl' and argv[-1] == 'kern.boottime':
            return '{ sec = %d, usec = 0 } Sun Dec  1 00:00:00 2026' % self.boot
        if name == '/sbin/sysctl' and argv[-1] == 'dev.npuep.0.giu.rx_port':
            return ''.join('dev.npuep.0.giu.rx_port.%s: %d\n' % item for item in sorted(self.rx.items()))
        if name == '/sbin/sysctl' and argv[-1] == 'dev.npuep.0.giu.rx_untagged':
            return 'dev.npuep.0.giu.rx_untagged: 3\n'
        if name == '/sbin/sysctl':
            return ''			# the OCTEON TX's nodes, not on this box
        if name == '/bin/kenv' and '=' in argv[-1]:
            key, value = argv[-1].split('=', 1)
            self.envs.setdefault(self.boot, {})[key] = value
            return ''
        if name == '/bin/kenv':
            return self.envs.get(self.boot, {}).get(argv[-1], '')
        return ''


class PortSilence(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='ports-')
        self.state = os.path.join(self.tmp, 'state')
        self.box = Box()
        self.reporter = load_reporter(os.path.join(self.tmp, 'root'), self.state)
        self.reporter.run = self.box.run
        self.reporter.time = types.SimpleNamespace(time=lambda: self.box.now, strftime=time.strftime,
                                                   gmtime=time.gmtime)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def looks(self, n, **tick):
        """n looks, five minutes apart; what the last one found."""
        found = None
        for i in range(n):
            if i:
                self.box.tick(**tick)
            found = self.reporter.from_ports()
        return found

    def record(self):
        with open(os.path.join(self.state, 'ports.json'), encoding='utf-8') as f:
            return json.load(f)

    def test_each_look_kept(self):
        self.looks(1)
        record = self.record()
        look = record['first']
        self.assertEqual(sorted(look['ports']), ['npup1', 'npup13', 'npup2', 'npup3', 'npup4'])
        self.assertEqual(look['ports']['npup13'], {'link': 'active', 'address': True, 'in': 0, 'in_errors': 0,
                                                   'in_dropped': 0, 'out': 10, 'out_errors': 0})
        self.assertFalse(look['ports']['npup3']['address'])		# link-local only
        self.assertTrue(look['ports']['npup4']['address'])
        self.assertEqual(look['driver'], {'dev.npuep.0.giu.rx_port.Port1': 100,
                                          'dev.npuep.0.giu.rx_port.PortF1': 0,
                                          'dev.npuep.0.giu.rx_untagged': 3})
        netstat = [c for c in self.box.calls if c[0] == '/usr/bin/netstat']
        self.assertTrue(netstat and all('-d' not in c for c in netstat), netstat)
        # the last hour, with the first look of the boot
        self.looks(20)
        record = self.record()
        self.assertEqual(len(record['recent']), 12)
        self.assertEqual(record['first']['at'], BOOT + 60)
        self.assertEqual(record['recent'][-1]['at'], self.box.now)
        # no address kept, nor a MAC
        text = json.dumps(record)
        for address in (LOCAL, '198.51.100.1', '2001:db8::4', 'fe80', '02:00:00:00'):
            self.assertNotIn(address, text)

    def test_a_silent_port_is_reported_once_ten_minutes_on(self):
        self.assertEqual(self.looks(2), [])				# five minutes: not yet
        self.box.tick()
        found = self.reporter.from_ports()
        self.assertEqual([p['signature'] for p in found], ['port silent npup13'])
        problem = found[0]
        self.assertEqual(problem['kind'], 'port-silent')
        self.assertEqual(problem['part'], 'os-xgs-npu')
        self.assertEqual(problem['title'],
                         'npup13 has had its link and an address and has received nothing for 10 minutes')
        self.assertIn('sent 2 frame(s) in the last 10 minutes, and counted none in (#1238)', problem['summary'])
        self.assertEqual(len([l for l in problem['evidence'] if ': npup13 link active' in l]), 3)
        self.assertIn('(60 s after the boot): npup13 link active, an address, in 0 (errors 0, dropped 0), '
                      'out 10 (errors 0)', problem['evidence'][0])
        self.assertTrue(any(l.startswith('the driver, now (') and 'PortF1 0' in l and 'rx_untagged 3' in l
                            for l in problem['evidence']), problem['evidence'])
        self.assertEqual(problem['evidence_lines'], len(problem['evidence']))
        condition = problem['condition']
        # still silent at the next look: the same occurrence of this boot
        self.box.tick()
        again = self.reporter.from_ports()
        self.assertEqual([p['condition'] for p in again], [condition])
        self.assertIn('for 15 minutes', again[0]['title'])
        for line in [problem['title'], problem['summary']] + problem['evidence']:
            for address in (LOCAL, '198.51.100.1', '2001:db8::4', 'fe80'):
                self.assertNotIn(address, line)

    def test_what_is_not_reported(self):
        # npup1 receives, npup2 has no link, npup3 only a link-local address, npup4 sends nothing
        found = self.looks(6)
        self.assertEqual([p['signature'] for p in found], ['port silent npup13'])

    def test_a_port_that_sends_nothing_is_not_reported(self):
        self.assertEqual(self.looks(4, out=0), [])

    def test_a_port_that_stops_receiving(self):
        self.box.ports['npup13']['in'] = 40
        self.looks(1)
        for _ in range(3):
            self.box.ports['npup13']['in'] += 5
            self.box.tick()
            self.assertEqual(self.reporter.from_ports(), [])
        # from here nothing more comes in: five minutes of it, then ten
        self.assertEqual(self.looks(2), [])
        found = self.looks(2)
        self.assertEqual([p['signature'] for p in found], ['port silent npup13'])
        self.assertIn('in 55', found[0]['evidence'][-3])

    def test_the_boot_before_is_kept_and_reported(self):
        self.looks(4)
        before = self.record()
        self.box.reboot()
        self.assertEqual(self.looks(1), [])
        record = self.record()
        self.assertEqual(record['before']['first'], before['first'])
        self.assertEqual(record['before']['last'], before['recent'][-1])
        self.assertEqual(record['first']['at'], self.box.boot + 60)
        self.assertEqual(len(record['recent']), 1)
        found = self.looks(3)
        self.assertEqual([p['signature'] for p in found], ['port silent npup13'])
        evidence = found[0]['evidence']
        start = evidence.index('the boot before, from %s:' % self.reporter.iso(BOOT))
        self.assertIn('(60 s after the boot): npup13 link active', evidence[start + 1])
        self.assertIn('out 13', evidence[start + 2])
        self.assertTrue(evidence[start + 3].startswith('the driver, at its last look ('))
        self.assertNotEqual(found[0]['condition'], 'boot %s' % before['mark'])

    def test_a_clock_step_is_not_a_new_boot(self):
        self.looks(2)
        self.box.envs[self.box.boot + 1] = self.box.envs[self.box.boot]
        self.box.boot += 1
        self.box.tick()
        self.reporter.from_ports()
        self.assertIsNone(self.record()['before'])
        self.assertEqual(len(self.record()['recent']), 3)

    def test_no_front_port_no_record(self):
        self.box.ports = {}
        self.assertEqual(self.reporter.from_ports(), [])
        self.assertFalse(os.path.exists(os.path.join(self.state, 'ports.json')))

    def test_collect_looks(self):
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        self.assertIn('        problems += from_ports()\n', text)
        self.assertLess(text.index("if config['mode'] == 'off':"), text.index('problems += from_ports()'))


if __name__ == '__main__':
    unittest.main()
