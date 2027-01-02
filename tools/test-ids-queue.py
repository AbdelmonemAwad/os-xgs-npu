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
"""netmap's queue in front of the Intrusion Detection: how long scripts/xgs/ids_queue.py makes it, and when.

    python3 tools/test-ids-queue.py

Too short, and frames are lost in front of Suricata, which no page says. Too long, and netmap has no buffers left
for the last port: Suricata does not start, and an appliance that was inspected is not. So the longest queue is
asked for only where it fits twice, by the ports Suricata is about to open, each time it starts.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SCRIPT = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'ids_queue.py')
HOOK = os.path.join(ROOT, 'src', 'etc', 'rc.conf.d', 'suricata')
OVERLAY = os.path.join(ROOT, 'src', 'opnsense', 'service', 'templates', 'OPNsense', 'IDS', 'xgs-inspector.yaml')
POSIX = os.path.exists('/bin/sh') and sys.platform != 'win32'

spec = importlib.util.spec_from_file_location('ids_queue', SCRIPT)
iq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(iq)

# OPNsense's suricata.yaml, cut to the lists that name interfaces
YAML = """%YAML 1.1
---
pcap:
  - interface: default
af-packet:
  - interface: eth0
netmap:
 - interface: default
   threads: auto
   copy-mode: ips
   disable-promisc: yes

 - interface: npup14
   copy-iface: npup14^

 - interface: npup14^
   copy-iface: npup14

 - interface: oxp4_vlan10
   copy-iface: oxp4_vlan10^
 - interface: oxp4_vlan10^
   copy-iface: oxp4_vlan10
default-rule-path: /usr/local/etc/suricata/opnsense.rules
vlan:
  - interface: not-this-one
"""
DOTTED = """%YAML 1.1
---
stream.midstream: true
netmap.900: interface
netmap.900.interface: oxips0
netmap.900.copy-iface: oxips0^
netmap.901: interface
netmap.901.interface: oxips0^
netmap.901.copy-iface: oxips0
"""
KERNEL = {'dev.netmap.generic_rings': 1, 'dev.netmap.buf_num': 163840, 'dev.netmap.generic_ringsize': 1024,
          'dev.netmap.ring_size': 36864}


def config(*rows):
    return ET.fromstring('<opnsense><sysctl>%s</sysctl></opnsense>' % ''.join(
        '<item uuid="u%d"><tunable>%s</tunable><value>%s</value></item>' % (i, t, v) for i, (t, v) in enumerate(rows)))


def kernel(**more):
    table = dict(KERNEL)
    table.update({k.replace('__', '.'): v for k, v in more.items()})
    return table


class Ports(unittest.TestCase):

    def test_the_netmap_list_alone_each_port_once(self):
        self.assertEqual(iq.interfaces(YAML), ['npup14', 'oxp4_vlan10'])

    def test_the_dotted_keys_of_an_included_file(self):
        self.assertEqual(iq.interfaces(DOTTED), ['oxips0'])
        # and they are the ones this plugin's own overlay has
        with open(OVERLAY, encoding='utf-8') as f:
            self.assertEqual(iq.interfaces(f.read()), ['oxips0'])

    def test_both_files_of_a_folder(self):
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, 'conf.d'))
            self.assertEqual(iq.configured(d), [])
            for name, text in (('suricata.yaml', YAML), ('conf.d/xgs-inspector.yaml', DOTTED),
                               ('conf.d/twice.yaml', DOTTED), ('conf.d/README', DOTTED.replace('oxips0', 'readme0'))):
                with open(os.path.join(d, *name.split('/')), 'w', encoding='utf-8') as f:
                    f.write(text)
            self.assertEqual(iq.configured(d), ['npup14', 'oxp4_vlan10', 'oxips0'])


class Room(unittest.TestCase):

    def frames(self, ports, rings=1, taken=0, buffers=163840):
        return iq.choose(ports, taken, rings, buffers)[0]

    def test_the_longest_that_fits_twice(self):
        self.assertEqual([self.frames(n) for n in (1, 5, 6, 10, 11, 40)], [4096, 4096, 2048, 2048, 1024, 1024])
        self.assertEqual([self.frames(n, rings=2) for n in (1, 2, 3, 5, 6)], [4096, 4096, 2048, 2048, 1024])
        self.assertEqual([self.frames(n, rings=4) for n in (1, 2, 3)], [4096, 2048, 1024])
        self.assertEqual([self.frames(n, rings=8) for n in (1, 2)], [2048, 1024])

    def test_never_more_than_half_of_what_netmap_has(self):
        for buffers in (163840, 327680, 65536, 20000, 1):
            for rings in range(1, 9):
                for ports in range(0, 30):
                    for taken in (0, 16384, 65536, 200000):
                        frames, size = iq.choose(ports, taken, rings, buffers)
                        self.assertIn((frames, size), iq.CHOICES + (iq.OWN,))
                        if (frames, size) != iq.OWN:
                            self.assertLessEqual(taken + ports * 4 * rings * frames, buffers / 2)

    def test_a_ring_fits_in_its_object(self):
        # sys/net/netmap.h: a header of 256 bytes, and 16 for each slot
        for frames, size in iq.CHOICES + (iq.OWN,):
            self.assertLessEqual(256 + 16 * frames, size)

    def test_a_port_with_an_adapter_of_its_own_is_counted_as_what_it_takes(self):
        have = {'dev.npuep.0.giu.netmap_port.Port8.rings': 4, 'dev.npuep.0.giu.netmap_slots': 2048,
                'dev.igb.0.iflib.tx_abdicate': 0}
        self.assertEqual(iq.own_adapter('npup8', have.get), 4 * 4 * 2048)
        self.assertIsNone(iq.own_adapter('npup7', have.get))        # netmap_attach failed for it: emulated
        self.assertEqual(iq.own_adapter('igb0', have.get), iq.OTHER)
        for name in ('oxips0', 'oxp4', 'oxp4_vlan10', 'vlan01', 'lagg0', 'bridge0'):
            self.assertIsNone(iq.own_adapter(name, have.get), name)


class Plan(unittest.TestCase):

    def plan(self, names=('npup14', 'oxips0'), root=None, shared=False, **more):
        return iq.plan(root, list(names), kernel(**more).get, lambda: shared)

    def test_the_inspected_path_and_a_port(self):
        self.assertEqual(self.plan(), (4096, 73728, '2 ports with 1 ring each'))

    def test_a_card_beside_them_leaves_less(self):
        card = {'dev__igb__0__iflib__tx_abdicate': 0}
        self.assertEqual(self.plan(('igb0', 'oxips0'), **card)[:2], (4096, 73728))
        self.assertEqual(self.plan(('igb0', 'npup1', 'oxips0'), **card)[:2], (2048, 36864))
        self.assertEqual(self.plan(('igb0', 'npup1', 'npup2', 'oxips0'), **card)[:2], iq.OWN)
        self.assertEqual(self.plan(('igb0',), **card)[0], None)     # no queue of this kind at all

    def test_an_owners_own_value_stands(self):
        for row in (('dev.netmap.generic_ringsize', '2048'), (' dev.netmap.ring_size ', '147456')):
            self.assertEqual(self.plan(root=config(('kern.x', '1'), row))[0], None, row)
        for row in (('dev.netmap.generic_ringsize', 'default'), ('dev.netmap.ring_size', ''), ('dev.netmap.generic_rings', '4')):
            self.assertEqual(self.plan(root=config(row))[0], 4096, row)

    def test_beside_another_netmap_program_freebsds_own(self):
        self.assertEqual(self.plan(shared=True)[:2], iq.OWN)

    def test_nothing_where_there_is_nothing_to_set(self):
        self.assertEqual(self.plan(())[0], None)
        for gone in KERNEL:
            self.assertEqual(iq.plan(None, ['oxips0'], {k: v for k, v in KERNEL.items() if k != gone}.get, lambda: False)[0], None, gone)


class Put(unittest.TestCase):

    def put(self, frames, size, now=iq.OWN, refuses=()):
        have = {iq.QUEUE: now[0], iq.OBJECT: now[1]}
        calls = []

        def write(name, value):
            calls.append((name, value))
            if name in refuses:
                return False
            have[name] = value
            return True
        return iq.put(frames, size, have.get, write), have[iq.QUEUE], have[iq.OBJECT], calls

    def test_the_object_first(self):
        self.assertEqual(self.put(4096, 73728), (4096, 4096, 73728, [(iq.OBJECT, 73728), (iq.QUEUE, 4096)]))

    def test_nothing_written_where_it_stands_already(self):
        self.assertEqual(self.put(4096, 73728, (4096, 73728))[3], [])

    def test_back_to_freebsds_own(self):
        self.assertEqual(self.put(1024, 36864, (4096, 73728))[:3], (1024, 1024, 36864))

    def test_a_refused_object_never_leaves_a_ring_that_does_not_fit(self):
        self.assertEqual(self.put(4096, 73728, refuses=(iq.OBJECT,))[:3], (1024, 1024, 36864))
        self.assertEqual(self.put(4096, 73728, (4096, 36864), refuses=(iq.OBJECT,))[:3], (1024, 1024, 36864))
        # one that stays larger than it need be does no harm
        self.assertEqual(self.put(2048, 36864, (4096, 73728), refuses=(iq.OBJECT,))[:3], (2048, 2048, 73728))

    def test_a_refused_queue_is_said_as_it_is(self):
        self.assertEqual(self.put(4096, 73728, refuses=(iq.QUEUE,))[0], 1024)


class Others(unittest.TestCase):

    def others(self, pids, names):
        def run(argv):
            return pids if argv[0].endswith('fuser') else names.get(argv[-1])
        was, iq.run = iq.run, run
        try:
            return iq.others()
        finally:
            iq.run = was

    def test_who_has_netmap_open(self):
        self.assertFalse(self.others('', {}))
        self.assertFalse(self.others(' 42891', {'42891': 'suricata\n'}))       # a restart: it is still there
        self.assertFalse(self.others(' 42891', {}))                            # gone between the two looks
        self.assertTrue(self.others(' 42891 77', {'42891': 'suricata\n', '77': 'eastpect\n'}))
        self.assertTrue(self.others(None, {}))                                 # it cannot be told


@unittest.skipUnless(POSIX, 'rc.conf.d is read by /bin/sh')
class Hook(unittest.TestCase):

    def setup_of(self, opnsense, there=True):
        """suricata_setup as rc.subr has it once OPNsense's file and then this one are read, run as rc.subr
        runs it, with stand-ins for the two scripts; what ran, and the answer."""
        with tempfile.TemporaryDirectory() as d:
            ours, theirs, calls = (os.path.join(d, n) for n in ('ids_queue.py', 'setup.sh', 'calls'))
            for path, answer in ((ours, 7), (theirs, 3)):
                if path == ours and not there:
                    continue
                with open(path, 'w', encoding='utf-8') as f:
                    f.write('#!/bin/sh\necho %s >> %s\nexit %d\n' % (os.path.basename(path), calls, answer))
                os.chmod(path, 0o755)
            with open(HOOK, encoding='utf-8') as f:
                text = f.read()
            self.assertEqual(text.count('/usr/local/opnsense/scripts/xgs/ids_queue.py'), 2)
            hook = os.path.join(d, 'hook')
            with open(hook, 'w', encoding='utf-8') as f:
                f.write(text.replace('/usr/local/opnsense/scripts/xgs/ids_queue.py', ours))
            out = subprocess.run(['/bin/sh', '-c', '%s\n. %s\n[ -n "$suricata_setup" ] && eval "$suricata_setup"; echo "answer $?"' % (
                opnsense.replace('SETUP', theirs), hook)], capture_output=True, text=True, timeout=30)
            self.assertEqual(out.stderr, '')
            ran = open(calls, encoding='utf-8').read().split() if os.path.exists(calls) else []
            return ran, out.stdout.split()[-1]

    def test_before_opnsenses_own_setup_whose_answer_counts(self):
        self.assertEqual(self.setup_of('suricata_setup="SETUP"\nsuricata_netmap="YES"'), (['ids_queue.py', 'setup.sh'], '3'))
        self.assertEqual(self.setup_of('suricata_netmap="YES"'), (['ids_queue.py'], '0'))

    def test_not_outside_ips_mode_over_netmap(self):
        for mode in ('suricata_divertport="8000"', 'suricata_interface="igb0"', 'suricata_netmap="NO"'):
            self.assertEqual(self.setup_of('suricata_setup="SETUP"\n' + mode), (['setup.sh'], '3'), mode)

    def test_without_its_script_opnsenses_own_alone(self):
        self.assertEqual(self.setup_of('suricata_setup="SETUP"\nsuricata_netmap="YES"', there=False), (['setup.sh'], '3'))


class Installed(unittest.TestCase):

    def test_put_there_and_taken_away(self):
        with open(os.path.join(ROOT, 'install', 'install.sh'), encoding='utf-8') as f:
            put = f.read()
        with open(os.path.join(ROOT, 'install', 'uninstall.sh'), encoding='utf-8') as f:
            away = f.read()
        self.assertIn(' ids_queue.py', put)
        self.assertIn('src/etc/rc.conf.d/suricata"', put)
        # FreeBSD's own values for a Suricata that starts without this, before the script goes
        gone = '    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ids_queue.py" \\\n'
        self.assertEqual((away.count('ids_queue.py" --own'), away.count(gone)), (1, 1))
        self.assertLess(away.index('ids_queue.py" --own'), away.index(gone))

    @unittest.skipUnless(POSIX, 'the lines run under /bin/sh')
    def test_a_file_of_that_name_that_is_another_s_stays(self):
        """The installer's lines and the remover's, over nothing, over this plugin's own and over an owner's."""
        def lines(script, first, last):
            with open(os.path.join(ROOT, 'install', script), encoding='utf-8') as f:
                text = f.read()
            start = text.index(first)
            return text[start:text.index(last, start) + len(last)]
        put = lines('install.sh', 'install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.conf.d"\n', '\nfi\n')
        away = lines('uninstall.sh', "grep -q 'Origin: os-xgs-npu' \"${DESTDIR}${PREFIX}/etc/rc.conf.d/suricata\"", '\n')
        with open(HOOK, encoding='utf-8') as f:
            ours = f.read()
        for before, between, after in ((None, ours, None), ('# Origin: os-xgs-npu, an older one\n', ours, None),
                                       ('suricata_priority="5"\n', 'suricata_priority="5"\n', 'suricata_priority="5"\n')):
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, 'usr', 'etc', 'rc.conf.d', 'suricata')
                if before is not None:
                    os.makedirs(os.path.dirname(path))
                    with open(path, 'w', encoding='utf-8') as f:
                        f.write(before)
                env = dict(os.environ, DESTDIR=d, PREFIX='/usr', SRC=ROOT)
                found = []
                for script in (put, away):
                    out = subprocess.run(['/bin/sh', '-c', script], env=env, capture_output=True, text=True, timeout=30)
                    self.assertEqual(out.stderr, '')
                    found.append(open(path, encoding='utf-8').read() if os.path.exists(path) else None)
                self.assertEqual(found, [between, after])


if __name__ == '__main__':
    unittest.main()
