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
"""The problem reporter's record of the front ports (#1238), away from the appliance: reporter.py's
from_ports() against a made-up XGS 136 whose ifconfig, netstat, sysctl and kenv answer as a test sets
them, and a clock the test moves five minutes a look.

Checked: each look keeps every front port's link, whether it has an address of its own, its counters,
and the driver's receive counters, for the last hour of the boot with its first look; the next boot
keeps the first and last look of the one before. Reported is only the shape of #1238 and #676: a port
that has counted nothing in since the boot's first look, made soon after the boot, for ten minutes with
its link and an address while it sent, and that received in the boot before - once a boot, through a
link that goes and comes back, with its counters at each look, the driver's and the boot before's. Not
reported: a port that received this boot and then went quiet (a LAN where only the router
advertisements go out), one that received nothing in the boot before either (a pfsync link whose peer
is the backup), one with no boot before to tell, one whose boot's first look came late, one that
receives, has no link, has only a link-local address or sends nothing. The driver's counters not by
port come first, so a line cut at its width loses a port's count and not those; on the OCTEON TX, which
counts no frame by port, the report says they cannot tell. No address is kept or shown.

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
TITLE = 'npup13 has received nothing since the boot, with its link and an address, for %d minutes'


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
        self.family = 'armada'
        # name: link, addresses, in, out
        self.ports = {
            'npup13': {'link': 'active', 'inet': [LOCAL], 'inet6': ['fe80::1'], 'in': 0, 'out': 10},
            'npup1': {'link': 'active', 'inet': ['198.51.100.1'], 'inet6': [], 'in': 100, 'out': 100},
            'npup2': {'link': 'no carrier', 'inet': ['203.0.113.1'], 'inet6': [], 'in': 0, 'out': 5},
            'npup3': {'link': 'active', 'inet': [], 'inet6': ['fe80::3'], 'in': 0, 'out': 50},
            'npup4': {'link': 'active', 'inet': [], 'inet6': ['2001:db8::4'], 'in': 0, 'out': 7},
        }
        self.rx = {'Port1': 100, 'PortF1': 0}
        self.untagged = 3

    def tick(self, out=1, received=10, heard=0):
        """Five minutes on: npup13 sends and receives `heard` frames; npup1 both; npup4 neither, unless
        it is `heard` too, as every port is then."""
        self.now += 300
        self.ports['npup13']['out'] += out
        self.ports['npup1']['in'] += received
        self.ports['npup1']['out'] += received
        self.ports['npup2']['out'] += 1
        self.ports['npup3']['out'] += 1
        for name in ('npup13', 'npup2', 'npup3', 'npup4'):
            self.ports[name]['in'] += heard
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

    def sysctl(self, node):
        if self.family == 'armada':
            if node == 'dev.npuep.0.giu.rx_port':
                return ''.join('dev.npuep.0.giu.rx_port.%s: %d\n' % item for item in sorted(self.rx.items()))
            if node == 'dev.npuep.0.giu.rx_untagged':
                return 'dev.npuep.0.giu.rx_untagged: %d\n' % self.untagged
            if node in ('dev.npuep.0.giu.rx_dropped', 'dev.npuep.0.giu.rx_nobuf'):
                return '%s: %d\n' % (node, self.untagged * 1000)
        if self.family == 'octeon':
            values = {'dev.octep.0.dp.rx_done': 5000, 'dev.octep.0.dp.rx_untagged': 77,
                      'dev.octep.0.dp.rx_untagged_other': 2}
            if node in values:
                return '%s: %d\n' % (node, values[node])
        return ''		# the other family's nodes, not on this box

    def run(self, argv, timeout=10):
        self.calls.append(list(argv))
        name = argv[0]
        if name == '/sbin/ifconfig':
            return self.ifconfig()
        if name == '/usr/bin/netstat':
            return self.netstat()
        if name == '/sbin/sysctl' and argv[-1] == 'kern.boottime':
            return '{ sec = %d, usec = 0 } Sun Dec  1 00:00:00 2026' % self.boot
        if name == '/sbin/sysctl':
            return self.sysctl(argv[-1])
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

    def boot_before(self, heard=5):
        """A boot of five looks in which every port but npup1 receives `heard` frames a look, then a
        reboot: the boot after is the one a test looks at."""
        self.assertEqual(self.looks(5, heard=heard), [])
        self.box.reboot()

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
                                          'dev.npuep.0.giu.rx_untagged': 3,
                                          'dev.npuep.0.giu.rx_dropped': 3000,
                                          'dev.npuep.0.giu.rx_nobuf': 3000})
        netstat = [c for c in self.box.calls if c[0] == '/usr/bin/netstat']
        self.assertTrue(netstat and all('-d' not in c for c in netstat), netstat)
        # the last hour, with the first look of the boot
        self.looks(20)
        record = self.record()
        self.assertEqual(len(record['recent']), 12)
        self.assertEqual(record['first']['at'], BOOT + 60)
        self.assertEqual(record['recent'][-1]['at'], self.box.now)
        self.assertEqual(record['reported'], [])
        # no address kept, nor a MAC
        text = json.dumps(record)
        for address in (LOCAL, '198.51.100.1', '2001:db8::4', 'fe80', '02:00:00:00'):
            self.assertNotIn(address, text)

    def test_a_port_silent_from_the_boot_is_reported_ten_minutes_on(self):
        self.boot_before()
        self.assertEqual(self.looks(2), [])				# five minutes: not yet
        self.box.tick()
        found = self.reporter.from_ports()
        self.assertEqual([p['signature'] for p in found], ['port silent npup13'])
        problem = found[0]
        self.assertEqual(problem['kind'], 'port-silent')
        self.assertEqual(problem['part'], 'os-xgs-npu')
        self.assertEqual(problem['title'], TITLE % 10)
        self.assertIn('npup13 has counted no frame in since this boot\'s first look, 10 minutes ago, and sent 2, '
                      'with its link up and an address of its own; in the boot before it did receive (#1238)',
                      problem['summary'])
        self.assertIn('A frame the driver counted for this port that the port did not count was lost in the '
                      'host; one the driver never counted did not reach it.', problem['summary'])
        self.assertEqual(len([l for l in problem['evidence'] if ': npup13 link active' in l]), 3 + 2)
        self.assertIn('(60 s after the boot): npup13 link active, an address, in 0 (errors 0, dropped 0), '
                      'out 0 (errors 0)', problem['evidence'][0])
        # the driver's counters not by port first, then per port
        now = [l for l in problem['evidence'] if l.startswith('the driver, now')]
        self.assertEqual(now, ['the driver, now, not by port: rx_dropped 3000, rx_nobuf 3000, rx_untagged 3',
                               'the driver, now, per front port: Port1 20, PortF1 0'])
        self.assertEqual(problem['evidence_lines'], len(problem['evidence']))
        self.assertEqual(self.record()['reported'], ['npup13'])
        condition = problem['condition']
        # still silent at the next look: the same occurrence of this boot
        self.box.tick()
        again = self.reporter.from_ports()
        self.assertEqual([p['condition'] for p in again], [condition])
        self.assertIn('15 minutes ago, and sent 3', again[0]['summary'])
        for line in [problem['title'], problem['summary']] + problem['evidence']:
            for address in (LOCAL, '198.51.100.1', '2001:db8::4', 'fe80'):
                self.assertNotIn(address, line)

    def test_what_is_not_reported(self):
        # npup1 receives, npup2 has no link, npup3 only a link-local address, npup4 sends nothing - and
        # each of them received in the boot before
        self.boot_before()
        found = self.looks(6)
        self.assertEqual([p['signature'] for p in found], ['port silent npup13'])

    def test_a_port_that_sends_nothing_is_not_reported(self):
        self.boot_before()
        self.assertEqual(self.looks(4, out=0), [])

    def test_a_quiet_segment_after_frames_this_boot_is_not_reported(self):
        # a LAN where only the router advertisements go out once its hosts have gone quiet, or a pfsync
        # link that received the bulk update at the boot and nothing since: silent for half an hour, with
        # its link and an address, sending - not the shape of #1238
        self.boot_before()
        self.looks(1)
        self.box.tick(heard=4)
        self.assertEqual(self.reporter.from_ports(), [])
        self.assertEqual(self.looks(7), [])
        self.assertEqual(self.record()['reported'], [])

    def test_a_port_that_received_nothing_in_the_boot_before_is_not_reported(self):
        # a dedicated pfsync link whose peer is the backup and sends nothing, this boot and the one before
        self.boot_before(heard=0)
        self.assertEqual(self.looks(8), [])

    def test_no_boot_before_no_report(self):
        # the first boot with this record: nothing says the segment has anything on it that talks
        self.assertEqual(self.looks(8), [])
        self.assertIsNone(self.record()['before'])

    def test_a_first_look_late_in_the_boot_is_not_from_the_boot(self):
        # the reporter turned on, or this code installed, a while into the boot: its first look is not
        # the boot's
        self.boot_before()
        self.box.now = self.box.boot + self.reporter.FIRST_LOOK_WITHIN + 1
        self.assertEqual(self.looks(8), [])
        # one just inside it is (npup13 received at the end of that boot)
        self.box.tick(heard=1)
        self.assertEqual(self.reporter.from_ports(), [])
        self.box.reboot()
        self.box.now = self.box.boot + self.reporter.FIRST_LOOK_WITHIN
        self.assertEqual([p['signature'] for p in self.looks(3)], ['port silent npup13'])

    def test_once_a_boot_through_a_link_flap(self):
        self.boot_before()
        found = self.looks(3)
        condition = found[0]['condition']
        # the link goes and comes back, nothing counted in: the one occurrence all along
        self.box.ports['npup13']['link'] = 'no carrier'
        self.box.tick(out=0)
        self.assertEqual([p['condition'] for p in self.reporter.from_ports()], [condition])
        self.box.ports['npup13']['link'] = 'active'
        for _ in range(3):
            self.box.tick()
            self.assertEqual([p['condition'] for p in self.reporter.from_ports()], [condition])
        # a frame in: it is over, and cannot be found again this boot however long the port stays quiet
        self.box.tick(heard=1)
        self.assertEqual(self.reporter.from_ports(), [])
        self.assertEqual(self.looks(8), [])
        self.assertEqual(self.record()['reported'], ['npup13'])
        # the next boot is a boot of its own
        self.box.reboot()
        self.assertEqual(self.record()['reported'], ['npup13'])
        self.reporter.from_ports()
        self.assertEqual(self.record()['reported'], [])

    def test_the_boot_before_is_kept_and_reported(self):
        self.looks(4, heard=2)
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
        self.assertIn('in 6 (errors 0, dropped 0), out 13', evidence[start + 2])
        self.assertTrue(evidence[start + 3].startswith('the driver, at its last look, not by port: rx_'))
        self.assertTrue(evidence[start + 4].startswith('the driver, at its last look, per front port: Port1'))
        self.assertEqual(len(evidence), start + 5)
        self.assertNotEqual(found[0]['condition'], 'boot %s' % before['mark'])

    def test_the_octeon_tx_counts_no_frame_by_port(self):
        self.box.family = 'octeon'
        self.box.ports = {'oxp1': dict(self.box.ports['npup13']), 'oxp2': dict(self.box.ports['npup1'])}
        self.box.tick = lambda **kw: (setattr(self.box, 'now', self.box.now + 300),
                                      self.box.ports['oxp1'].update(out=self.box.ports['oxp1']['out'] + 1,
                                                                    **{'in': self.box.ports['oxp1']['in']
                                                                       + kw.get('heard', 0)}))
        self.looks(2, heard=3)
        self.box.reboot()
        found = self.looks(3)
        self.assertEqual([p['signature'] for p in found], ['port silent oxp1'])
        self.assertIn('count no frame by front port: they cannot tell whether this port\'s frames reached the host',
                      found[0]['summary'])
        driver = [l for l in found[0]['evidence'] if l.startswith('the driver, now')]
        self.assertEqual(driver, ['the driver, now, not by port: rx_done 5000, rx_untagged 77, rx_untagged_other 2'])

    def test_no_counter_of_the_driver(self):
        self.box.family = 'none'
        self.boot_before()
        found = self.looks(3)
        self.assertIn('No receive counter of the driver was read.', found[0]['summary'])
        self.assertIn('the driver, now: no receive counters read', found[0]['evidence'])

    def test_an_xgs_136_s_counters_fit_the_evidence_width(self):
        # twelve ports and F1, F2, at ten digits each: the line per port fits, and the frames the driver
        # could give no port come first, in a line of their own
        self.box.rx = {'Port%d' % n: 1234567890 for n in range(1, 13)}
        self.box.rx.update(PortF1=1234567890, PortF2=1234567890)
        self.box.untagged = 1234567
        self.boot_before()
        found = self.looks(3)
        lines = [l for l in found[0]['evidence'] if l.startswith('the driver, at the first look of this boot')]
        self.assertEqual(len(lines), 2)
        self.assertIn('rx_untagged 1234567', lines[0])
        self.assertTrue(all(len(l) <= self.reporter.EVIDENCE_WIDTH for l in found[0]['evidence']),
                        max(len(l) for l in found[0]['evidence']))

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
