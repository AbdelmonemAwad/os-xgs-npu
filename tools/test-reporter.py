#!/usr/bin/env python3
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
The problem reporter, away from the appliance: src/opnsense/scripts/xgs/reporter.py run against a
made-up machine in a temporary directory - its logs, its config.xml, its commands - and a relay that
is a function. Every line of log and every name here is invented; nothing comes from an appliance.

    python3 tools/test-reporter.py

Regression tests for: #470, #510, #605, #632, #772, #788, #832, #982
Regression tests for: #1020, #1039, #1130, #1199, #1221, #1285, #1294, #1388, #1396, #1405, #1418, #1425, #1517, #1627
"""

import base64
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'reporter.py')

SERIAL = 'XYZ0AMDA0202-0004QQ12345678'
UUID = '0a1b2c3d-1111-2222-3333-444455556666'
BOOT = int(time.time()) - 7200
KERNEL = 'FreeBSD 15.1-RELEASE-p4 stable/26.7-n284159-abbbe67a45e7 SMP'

CONFIG = """<?xml version="1.0"?>
<opnsense>
  <system><hostname>gatekeeper</hostname><domain>example.org</domain></system>
  <OPNsense><XGS><reporting><mode>%s</mode><email>owner@example.org</email></reporting></XGS></OPNsense>
</opnsense>
"""


def load_reporter(root, state):
    os.environ['XGS_REPORT_ROOT'] = root
    os.environ['XGS_REPORT_STATE'] = state
    os.environ['XGS_REPORT_CONFIG'] = '/conf/config.xml'
    spec = importlib.util.spec_from_file_location('reporter', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Machine:
    """The commands reporter.py runs, answered the way the XGS 3300 answers them."""

    def __init__(self):
        self.ready = '1'
        self.hs_state = ''		# dev.octep.0.sdp.hs_state, when a test gives it one
        self.gone = '0'			# dev.octep.0.gone: 1 once the driver holds the coprocessor as gone
        self.gone_at = '0'		# dev.octep.0.gone_at: seconds after the boot that it was set
        self.attached = True
        self.stamp = KERNEL
        self.boot = BOOT
        self.heartbeat = {}		# dev.octep.0.heartbeat.<name>: value, when a test gives it one
        self.dmesg = '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
        self.console = None		# dmesg -a, when it holds more than the kernel's records
        self.next_kernel = KERNEL	# the version /boot/kernel/kernel carries: the running one, until an update
        self.on_disk = '15.1-RELEASE-p4'	# freebsd-version -k: the kernel on disk, the running one until an update
        self.product = 'opnsense'		# opnsense-version -n
        self.version = '26.7.7'			# opnsense-version -v
        self.last = 'shutdown time                              Thu Jan  1 2026 06:57\n'
        self.envs = {}			# the kernel's environment as kenv set it, by boot: the loader gives each its own

    def env(self):
        """This boot's kernel environment, as the reporter and the hooks set it."""
        return self.envs.setdefault(self.boot, {})

    def step(self, seconds):
        """The clock stepped within this boot: kern.boottime moves with it, the environment stays."""
        env = self.env()
        self.boot += seconds
        self.envs[self.boot] = env

    def run(self, argv, timeout=10):
        name = argv[0]
        if name == '/sbin/sysctl':
            return {
                'kern.boottime': '{ sec = %d, usec = 0 } Sat Oct 17 08:52:00 2026' % self.boot,
                'kern.version': KERNEL + '\n    root@build:/usr/obj/kernel\n',
                'dev.octep.0.%desc': 'Cavium OCTEON TX CN83XX PCIe endpoint (Sophos XGS NPU)' if self.attached else '',
                'dev.octep.0.ready': self.ready,
                'dev.octep.0.sdp.hs_state': self.hs_state,
                'dev.octep.0.gone': self.gone,
                'dev.octep.0.gone_at': self.gone_at,
                'dev.octep.0.barmap_version': '2',
                'kern.shutdown.dumpdevname': 'ada0p3',
            }.get(argv[-1], self.heartbeat.get(argv[-1].replace('dev.octep.0.heartbeat.', ''), '')
                  if argv[-1].startswith('dev.octep.0.heartbeat.') else '')
        if name == '/bin/kenv' and '=' in argv[-1]:
            self.env().__setitem__(*argv[-1].split('=', 1))
            return ''
        if name == '/bin/kenv' and argv[-1] in self.env():
            return self.env()[argv[-1]]
        if name == '/bin/kenv':
            return {
                'smbios.system.serial': SERIAL, 'smbios.planar.serial': SERIAL,
                'smbios.system.uuid': UUID, 'smbios.system.maker': 'Sophos',
                'smbios.system.product': 'XGS', 'smbios.system.version': '3300r1',
                'smbios.planar.version': '09', 'smbios.processor.version': 'AMD Ryzen Embedded V1780B   ',
                'smbios.memory.enabled': '16777216', 'smbios.bios.version': 'V110',
                'smbios.bios.reldate': '02/22/2021', 'smbios.chassis.serial': 'Default string',
            }.get(argv[-1], '')
        if name == '/bin/sh' and argv[-1].endswith('board.sh'):
            return '202 octeontx\n'
        if name == '/bin/sh' and argv[-1].endswith('/boot/kernel/kernel'):
            return self.next_kernel + '\n' if self.next_kernel else ''
        if argv[-1].endswith('portmap.py'):
            return json.dumps({'module': {'slots': {'A': {'assembly.partno': 'AMDA0207-0001',
                                                            'assembly.revision': '02'}}}})
        if name.endswith('opnsense-version'):
            return (self.product if argv[-1] == '-n' else self.version) + '\n'
        if name.endswith('freebsd-version'):
            return self.on_disk + '\n'
        if name == '/usr/bin/last':
            return self.last
        if name == '/usr/sbin/pciconf':
            return ('igb0@pci0:2:0:0:\tclass=0x020000 rev=0x03 hdr=0x00 vendor=0x8086 device=0x1539 subvendor=0x8086 subdevice=0x0000\n'
                    "    vendor     = 'Intel Corporation'\n"
                    "    device     = 'I211 Gigabit Network Connection'\n"
                    'octep0@pci0:1:0:0:\tclass=0x0b8000 rev=0x01 hdr=0x00 vendor=0x177d device=0xa300 subvendor=0x177d subdevice=0xa300\n'
                    "    vendor     = 'Cavium, Inc.'\n"
                    "    device     = 'OCTEON TX CN83XX'\n"
                    'xhci0@pci0:3:0:3:\tclass=0x0c0330 rev=0x00 hdr=0x00 vendor=0x1022 device=0x15e0 subvendor=0x1022 subdevice=0x7914\n'
                    "    device     = 'USB controller'\n")
        if name == '/sbin/dmesg':
            # -a: the kernel's records with what was written to the console and syslog's among them,
            # when a test gives those (console); without it, the kernel's alone
            return (self.console or self.dmesg) if '-a' in argv else self.dmesg
        return ''


class Relay:
    """The relay, as a function: issues by fingerprint, comments on a repeat, and its refusal of a
    repository it does not file in, as relay/worker.js's validate() answers it."""

    def __init__(self):
        self.received = []
        self.attempts = []		# every report that reached it, refused or not
        self.issues = {}
        self.down = False
        self.refuse = set()		# the repositories it does not take
        self.address = None		# the issue's address it answers, when a test gives it one
        self.private = False		# it files in the private repository, and answers so

    def post(self, document):
        if self.down:
            return {'status': 'failed', 'message': 'the relay could not be reached: test'}
        self.attempts.append(document)
        if document['repo'] in self.refuse:
            return {'status': 'failed', 'code': 400,
                    'message': "the relay answered 400 not one of the project's repositories"}
        self.received.append(document)
        key = (document['repo'], document['fingerprint'])
        if key not in self.issues:
            self.issues[key] = len(self.issues) + 1
        number = self.issues[key]
        if self.private:
            return {'status': 'ok', 'issue': number, 'url': None, 'private': True, 'created': True}
        return {'status': 'ok', 'issue': number,
                'url': self.address or 'https://github.com/%s/%s/issues/%d' % (document['owner'], document['repo'], number)}


class ReporterTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='reporter-')
        self.root = os.path.join(self.tmp, 'root')
        self.state = os.path.join(self.tmp, 'state')
        for d in ('conf', 'var/log/system', 'var/log/xgs', 'var/log/configd', 'var/lib/php/tmp',
                  'var/crash', 'var/db/os-xgs-npu/update', 'var/db/fanctl', 'boot/modules',
                  'usr/local/opnsense/scripts/xgs', 'usr/local/opnsense/scripts/fanctl',
                  'usr/local/share/os-xgs-npu', 'usr/local/share/os-fanctl'):
            os.makedirs(os.path.join(self.root, d), exist_ok=True)
        self.write('/conf/config.xml', CONFIG % 'automatic')
        self.write('/boot/modules/octep.ko.kernel', KERNEL + '\n')
        self.write('/usr/local/share/os-xgs-npu/installed.json',
                   json.dumps({'commit': '016abe9a1b2c3d4e', 'date': '2026-10-17', 'source': 'update'}))
        self.write('/usr/local/share/os-fanctl/installed.json', json.dumps({'commit': '1a7bd4c99887766'}))
        self.write('/var/db/os-xgs-npu/npu-platform.txt',
                   'npu0.assembly.partno=AMDA0202-0004\nnpu0.assembly.revision=09\n'
                   'npu0.assembly.serial=NPU99887766\nnpu0.eth.mac=de:ad:be:ef:00:01\n'
                   'npu0.assembly.vendor=LAA\nnpu0.slotA.assembly.vendor=AIA\n'
                   'npu0.device0=CN8365\nnpu0.device1=88E6193X\n')
        self.log = '/var/log/system/system_20261017.log'
        self.write(self.log, self.line(13, 'dhcp6c', 'Sending Solicit on oxp3'))
        self.reporter = load_reporter(self.root, self.state)
        self.machine = Machine()
        self.relay = Relay()
        self.reporter.run = self.machine.run
        self.reporter.post = self.relay.post

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, text, mode='w'):
        with open(os.path.join(self.root, name.lstrip('/')), mode, encoding='utf-8') as handle:
            handle.write(text)

    @staticmethod
    def line(pri, program, message, when='2026-10-17T08:40:00+00:00'):
        return '<%d>1 %s gatekeeper.example.org %s 123 - [meta sequenceId="1"] %s\n' % (
            pri, when, program, message)

    def collect(self):
        return self.reporter.collect()

    def command(self, *argv):
        """One of the script's commands as the page runs it, its answer thrown away."""
        sys.stdout = open(os.devnull, 'w')
        try:
            return self.reporter.main(['reporter.py'] + list(argv))
        finally:
            sys.stdout.close()
            sys.stdout = sys.__stdout__

    # ----------------------------------------------------------------------------- crash dumps

    def dump(self, number, panic, frames, msgbuf=None, when=None):
        """A crash dump as savecore leaves it: info.N, and textdump.tar.N with ddb.txt and msgbuf.txt."""
        import io
        import tarfile
        self.write('/var/crash/info.%d' % number,
                   'Dump header from device: /dev/ada0p3\n' +
                   ('  Dumptime: %s\n' % time.strftime('%Y-%m-%d %H:%M:%S +0000', time.gmtime(when)) if when else '') +
                   '  Panic String: %s\n' % panic)
        trace = ''.join('%s() at %s+0x1%d/frame 0xfffffe00d3990b%02d\n' % (f, f, i, i)
                        for i, f in enumerate(frames))
        with tarfile.open(os.path.join(self.root, 'var/crash/textdump.tar.%d' % number), 'w') as tar:
            for name, body in (('ddb.txt', 'db:0:kdb.enter.default>  bt\n' + trace),
                               ('msgbuf.txt', msgbuf or 'panic: %s\n' % panic)):
                data = body.encode('utf-8')
                member = tarfile.TarInfo(name)
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))

    def test_crash_dumps_are_told_apart_by_where_they_happened(self):
        common = ['kdb_enter', 'panic', 'trap_pfault', 'calltrap']
        self.dump(0, 'page fault', common + ['key_allocsa', 'octep_ipsec_rx', 'octep_dp_oq_service'])
        self.dump(1, 'page fault', common + ['pf_find_state_all', 'npuep_pf_state_read', 'npuflow_sweep'])
        self.dump(2, 'sleeping thread holds npurpc',
                  ['kdb_enter', 'panic', 'propagate_priority', 'turnstile_wait', '__mtx_lock_sleep',
                   'npurpc_sysctl_command', 'sysctl_root_handler_locked'])
        os.symlink('info.2', os.path.join(self.root, 'var/crash/info.last'))
        problems = self.reporter.from_crash([])
        # three dumps, three problems: info.last is a link to the newest, not a fourth dump
        self.assertEqual(len(problems), 3)
        prints = {self.reporter.fingerprint(p['part'], p['kind'], p['signature']) for p in problems}
        # two page faults in different places are two problems, not one
        self.assertEqual(len(prints), 3)
        self.assertIn('key_allocsa', problems[0]['signature'])
        self.assertNotIn('trap_pfault', problems[0]['signature'])
        # an npuep module frame named npurpc_ is the driver's own
        self.assertIn("names the coprocessor's driver", problems[2]['summary'])
        # a backtrace with no driver frame says so
        self.dump(3, 'general protection fault', common + ['strlen', 'zfs_freebsd_fplookup_symlink', 'namei'])
        later = self.reporter.from_crash(['info.%d@%d' % (n, int(os.path.getmtime(
            os.path.join(self.root, 'var/crash/info.%d' % n)))) for n in range(3)])
        self.assertEqual(len(later), 1)
        self.assertIn('does not name', later[0]['summary'])

    def test_a_crash_report_carries_the_trap_and_what_came_before_it(self):
        # #755: a page fault reported with the backtrace's end alone said neither what faulted nor
        # what the kernel had logged just before it
        before = ['[%d] npuep0: giu: an ordinary line %d' % (2900 + i, i) for i in range(30)]
        before.append('[2984] npuep0: giu: the last line before the trap')
        trap = ['[2985] Fatal trap 12: page fault while in kernel mode',
                '[2985] cpuid = 2; apic id = 02',
                '[2985] fault virtual address\t= 0x10',
                '[2985] fault code\t\t= supervisor read data, page not present',
                '[2985] instruction pointer\t= 0x20:0xffffffff80e3dba5',
                '[2985] current process\t\t= 2 (clock (0))',
                '[2985] trap number\t\t= 12',
                '[2985] panic: page fault']
        tail = ['[2985] cpuid = 2', '[2985] KDB: stack backtrace:'] + [
            '[2985] frame%d() at frame%d+0x1/frame 0xfffffe00%04d' % (i, i, i) for i in range(20)]
        common = ['kdb_enter', 'panic', 'trap_pfault', 'calltrap']
        self.dump(0, 'page fault', common + ['in6_selecthlim', 'tcp_default_output', 'tcp_timer_rexmt'],
                  msgbuf='\n'.join(before + trap + tail) + '\n')
        problem = self.reporter.from_crash([])[0]
        lines = problem['evidence']
        self.assertEqual(lines[0], 'panic: page fault')
        for wanted in ('fault virtual address', 'current process', 'the last line before the trap',
                       'ddb: in6_selecthlim() at'):
            self.assertTrue(any(wanted in l for l in lines), wanted)
        # the message buffer's end is the same backtrace again: left out when ddb.txt has one
        self.assertFalse(any('frame19()' in l for l in lines))
        # and it survives the report's own limit on lines
        found = {}
        self.reporter.remember(found, self.reporter.Scrubber(), problem)
        kept = list(found.values())[0]['evidence']
        self.assertTrue(any('fault virtual address' in l for l in kept))
        self.assertTrue(any('the last line before the trap' in l for l in kept))
        self.assertTrue(any('tcp_timer_rexmt' in l for l in kept))
        # with no trap in the buffer, its last lines as before
        self.assertEqual(self.reporter.msgbuf_evidence(['a', 'b', 'c'], tail=2), ['b', 'c'])
        self.assertEqual(self.reporter.msgbuf_evidence(['a', 'b'], tail=0), [])

    def test_a_panic_after_an_earlier_boots_trap_is_what_the_report_keeps(self):
        # A textdump's buffer holds more than one boot. The trap of the earlier boot is not the one
        # that made the dump when the panic of the boot that dumped has no trap of its own.
        earlier = ['[100] Fatal trap 12: page fault while in kernel mode',
                   '[100] fault virtual address\t= 0x10',
                   '[100] panic: page fault',
                   '[100] KDB: stack backtrace:'] + [
            '[100] old_frame%d() at old_frame%d+0x1/frame 0xfffffe00%04d' % (i, i, i) for i in range(3)]
        later = ['[%d] npuep0: giu: a line of the later boot %d' % (4000 + i, i) for i in range(12)]
        later += ['[4100] cpuid = 1', '[4100] time = 4100', '[4100] panic: assertion failed',
                  '[4100] cpuid = 1', '[4100] KDB: stack backtrace:'] + [
            '[4100] frame%d() at frame%d+0x1/frame 0xfffffe00%04d' % (i, i, i) for i in range(20)]
        for tail in (15, 0):
            lines = self.reporter.msgbuf_evidence(earlier + later, tail=tail)
            self.assertTrue(any('panic: assertion failed' in line for line in lines),
                            "the dump's panic is not in the evidence (tail=%d): %r" % (tail, lines))
            self.assertFalse(any('fault virtual address' in line or 'old_frame' in line for line in lines),
                             "an earlier boot's trap is in the evidence (tail=%d): %r" % (tail, lines))
            if tail:
                self.assertTrue(any('frame19()' in line for line in lines))

    def test_a_same_boot_trap_whose_panic_line_is_far_below_keeps_its_trap(self):
        # The trap's own panic line lies past block_max, and no panic comes after it: the trap is
        # what the report keeps, not the panic line that is further down the same boot.
        lines = ['[10] a line before the trap %d' % i for i in range(3)]
        lines += ['[10] Fatal trap 12: page fault while in kernel mode',
                  '[10] fault virtual address\t= 0x10']
        lines += ['[10] filler line %d' % i for i in range(45)]
        lines += ['[10] panic: page fault', '[10] KDB: stack backtrace:'] + [
            '[10] frame%d() at frame%d+0x1/frame 0xfffffe00%04d' % (i, i, i) for i in range(3)]
        for tail in (15, 0):
            kept = self.reporter.msgbuf_evidence(lines, tail=tail)
            self.assertTrue(any('Fatal trap 12' in line for line in kept),
                            "the same-boot trap is not in the evidence (tail=%d): %r" % (tail, kept))
            self.assertFalse(any('panic: page fault' in line for line in kept),
                             "the trap's own panic line is in the evidence (tail=%d): %r" % (tail, kept))

    # ---------------------------------------------------------------------------------- cleaning

    def test_scrubber_takes_out_what_names_the_machine(self):
        scrub = self.reporter.Scrubber()
        text = scrub('serial %s uuid %s on gatekeeper.example.org from 192.0.2.51/24 '
                     'mac de:ad:be:ef:00:02 v6 2001:db8::5e00:53ff:fe00:1/64 mail owner@example.org '
                     'npu NPU99887766 at 08:45:56 OPNsense 26.7.7 kept 127.0.0.1 169.254.254.2 '
                     'fe80::1%%oxp3 gateway fe80::ff:fe00:1%%pppoe0/64 '
                     'SSH: SHA256 Q2xhdWRlIG1hZGUgdGhpcyBmaW5nZXJwcmludCB1cA '
                     'HTTPS: SHA256 01 23 45 67 89 AB CD EF 01 23 45 67 89 AB CD EF\n'
                     'FE DC BA 98 76 54 32 10 FE DC BA 98 76 54 32 10' % (SERIAL, UUID))
        for secret in (SERIAL, UUID, 'gatekeeper', 'example.org', '192.0.2.51', 'de:ad:be:ef:00:02',
                       '2001:db8::5e00', 'owner@', 'NPU99887766', 'Q2xhdWRl', '01 23 45', 'FE DC BA'):
            self.assertNotIn(secret, text)
        for kept in ('08:45:56', '26.7.7', '127.0.0.1', '169.254.254.2', 'fe80::1', 'OPNsense'):
            self.assertIn(kept, text)
        # A link-local address made from a MAC carries the MAC: it goes, said to be link-local (#844).
        self.assertNotIn('fe80::ff:fe00:1', text)
        self.assertIn('gateway <ipv6 link-local>%pppoe0/64', text)

    def test_scrubber_takes_out_an_address_that_ends_a_sentence_and_a_disk_serial(self):
        scrub = self.reporter.Scrubber()
        text = scrub('My LAN gateway is 192.168.1.1. It stopped at 192.0.2.51.\n'
                     'then ...198.51.100.7 and peer:2001:db8::5 went quiet.\n'
                     'ada0: Serial Number S3Z9NB0K123456\nS/N: KX1234ZZ on the label')
        for secret in ('192.168.1.1', '192.0.2.51', '198.51.100.7', '2001:db8::5', 'S3Z9NB0K123456',
                       'KX1234ZZ'):
            self.assertNotIn(secret, text)
        self.assertIn('is <ipv4>. It', text)
        self.assertIn('ada0: Serial Number <withheld>', text)
        # and the number FreeBSD makes of the board's UUID, as the boot and sysctl print it
        text = scrub('[3] Setting hostid: 0x1a2b3c4d.\nkern.hostid: 439041101\nhostid=0X1A2B3C4D, the hostid service')
        self.assertEqual(text, '[3] Setting hostid: <withheld>.\nkern.hostid: <withheld>\nhostid=<withheld>, the hostid service')
        # a disk named by its serial, and a partition by a number that ends in a network card's address
        text = scrub('GEOM: diskid/DISK-S3Z9NB0K123456: the secondary GPT header is not in the last LBA.\n'
                     'GEOM_PART: integrity check failed (diskid/DISK-KX%201234ZZ, GPT)\n'
                     'mounted /dev/diskid/DISK-S3Z9NB0K123456p2 and diskid/DISK-S3Z9NB0K123456p12.\n'
                     'Trying to mount root from ufs:/dev/gptid/6b1a3f2c-4b5e-11ee-9f3a-020000005301 [rw]...')
        for secret in ('S3Z9NB0K123456', '1234ZZ', '020000005301', '6b1a3f2c'):
            self.assertNotIn(secret, text)
        for words in ('GEOM: diskid/DISK-<withheld>: the secondary GPT header', '(diskid/DISK-<withheld>, GPT)',
                      '/dev/diskid/DISK-<withheld>p2 and diskid/DISK-<withheld>p12.\n', 'ufs:/dev/gptid/<withheld> [rw]'):
            self.assertIn(words, text)
        # configd's own number of a request is made by chance, and names nothing
        kept = 'configd.py[1]: [5f0c1f0e-9a53-4b7e-8c1d-3e5f7a9b1c2d] request xgs status, and a diskid of none'
        self.assertEqual(scrub(kept), kept)
        # what only looks like an address stays: a version of five parts, the vendor's build in the
        # appliance table, a serial console
        kept = scrub('version 1.2.3.4.5 and 10.0.0.1.2, Coprocessor software | vendor build 21.0.0.169, '
                     'fast path 43e1f0dc, on the serial console at 38400')
        for word in ('1.2.3.4.5', '10.0.0.1.2', 'vendor build 21.0.0.169', 'serial console'):
            self.assertIn(word, kept)

    def test_scrubber_takes_out_an_address_a_colon_follows(self):
        # the kernel's duplicate-address line, which went out with its address whole until 2026-12-02 (#1246)
        scrub = self.reporter.Scrubber()
        text = scrub('npup1: DAD detected duplicate IPv6 address 2001:db8:1::1: NS in/out/loopback=0/1/0, '
                     'NA in=1\nnpup2: DAD detected duplicate IPv6 address fe80::ff:fe00:5%npup2: '
                     'NS in/out/loopback=0/1/0, NA in=1\nlast 2001:db8::7:')
        self.assertNotIn('2001:db8', text)
        self.assertNotIn('ff:fe00:5', text)
        self.assertIn('duplicate IPv6 address <ipv6>: NS in/out/loopback=0/1/0, NA in=1', text)
        self.assertIn('address <ipv6 link-local>%npup2: NS', text)
        self.assertTrue(text.endswith('last <ipv6>:'), text)
        # a link-local address that carries no MAC stays, and a time a colon follows is not one
        kept = scrub('fe80::1%npup1: up at 08:26:18: done')
        self.assertEqual(kept, 'fe80::1%npup1: up at 08:26:18: done')

    def test_scrubber_takes_out_a_mac_a_colon_follows(self):
        # as the IPv6 address above: until 2026-12-02 a MAC the sentence's colon followed went out whole
        scrub = self.reporter.Scrubber()
        text = scrub('arp: 02:00:00:00:53:01: moved from 02-00-00-00-53-02: to npup1\nlast 02:00:00:00:53:03:')
        self.assertNotIn('02:00:00:00:53', text)
        self.assertNotIn('02-00-00-00-53', text)
        self.assertEqual(text, 'arp: <mac>: moved from <mac>: to npup1\nlast <mac>:')
        # a longer run of pairs is not a MAC, as before: a colon followed by more of the token keeps it
        self.assertNotIn('<mac>', scrub('id 02:00:00:00:53:01:7f and 02:00:00:00:53:01::'))

    def test_scrubber_takes_out_a_mac_after_a_word_and_a_colon_and_a_dotted_one(self):
        # until 2026-12-07 these went out whole and only the relay took them out (#1264); its patterns
        scrub = self.reporter.Scrubber()
        text = scrub('mac:02:00:00:00:53:01 port:02-00-00-00-53-02, lladdr=02:00:00:00:53:03:\n'
                     'switch 0200.0000.5304 and 0200.0000.5305. learned on Gi0/1 from 0200.0000.5306,\n'
                     'id:02:00:00:00:53:07; hwaddr DE:AD:BE:EF:00:08 MAC:DE:AD:BE:EF:00:09')
        for secret in ('02:00:00:00:53', '02-00-00-00-53', '0200.0000', 'DE:AD:BE:EF'):
            self.assertNotIn(secret, text)
        self.assertEqual(text, 'mac:<mac> port:<mac>, lladdr=<mac>:\n'
                               'switch <mac> and <mac>. learned on Gi0/1 from <mac>,\n'
                               'id:<mac>; hwaddr <mac> MAC:<mac>')

    def test_scrubber_takes_an_ipv6_address_whole_though_its_end_reads_as_a_mac(self):
        # its last six groups read as a MAC: the address goes as one, its start not left behind
        scrub = self.reporter.Scrubber()
        text = scrub('route 2001:db8:de:ad:be:ef:00:01/64 up, peer:2001:db8:de:ad:be:ef:00:02: gone')
        self.assertNotIn('2001:db8', text)
        self.assertEqual(text, 'route <ipv6> up, peer:<ipv6>: gone')

    def test_scrubber_keeps_what_only_looks_like_a_mac(self):
        # times, versions, dates, a run of pairs longer than six, a PCI selector, a dotted number of
        # other widths, IPv6 that names nobody, and the scrubber's own markers stay as they are
        scrub = self.reporter.Scrubber()
        for text in ('12:34:56', 'up at 08:26:18: done', '2026-12-02T12:34:56Z',
                     '2026-12-01 12:34:56 UTC and 2026-12-02 01:02:03 UTC',
                     'OPNsense 26.7.10p1', 'FreeBSD 15.1-RELEASE-p7', 'os-xgs-npu 0.2.0-alpha.1.3',
                     'U-Boot in the flash 2019.10-10.21.01, not from the running copy\'s SDK 10.22.03',
                     'id 02:00:00:00:53:01:7f', 'id:02:00:00:00:53:01:7f',
                     'dotted 0200.0000.5301.7f00 and 200.0000.5301 and 00200.0000.5301',
                     'vgapci0@pci0:0:2:0: class=0x030000', 'OPNsense\\Core\\Backend::configdRun()',
                     '::1 and :: and [::1]:8080 and ::/0', 'fe80::1%npup1: NS in',
                     '<ipv4> <ipv6> <ipv6 link-local>%pppoe0/64 <mac> <e-mail> <withheld>'):
            self.assertEqual(scrub(text), text)

    def test_scrubber_keeps_the_vendor_build_under_the_bundle_s_keys(self):
        # An XGS 87's support bundle had <ipv4> for its vendor build in system.json and coprocessor.json
        # (2026-11-21): the keys say what it is, as the table's words do.
        scrub = self.reporter.Scrubber()
        kept = scrub('{"vendor_build": "21.0.0.169", "sfversion":"22.0.2.546", "gateway": "192.0.2.1"}\n'
                     'slot 2 sfversion 23.0.0.120\n')
        for word in ('"vendor_build": "21.0.0.169"', '"sfversion":"22.0.2.546"', 'sfversion 23.0.0.120',
                     '"gateway": "<ipv4>"'):
            self.assertIn(word, kept)

    def test_scrubber_takes_out_a_one_line_ssh_key_and_its_bare_base64(self):
        # The same bundle carried the coprocessor's console as a command typed the key there: the key on
        # its line, and its base64 alone in the grep that looks for it first (2026-11-21). Made up here.
        body = 'AAAAC3NzaC1lZDI1NTE5AAAAI' + 'Q' * 43
        scrub = self.reporter.Scrubber()
        text = scrub("grep -qF '%s' /root/.ssh/authorized_keys || echo 'ssh-ed25519 %s xgs-npu' >> keys\n"
                     'ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTY%s= root\n'
                     'ssh-rsa ' 'AAAAB3NzaC1yc2E%s== someone@example.org\n' % (body, body, 'R' * 60, 'S' * 80))
        for secret in (body, 'AAAAE2Vj', 'AAAAB3Nz', 'someone@example.org'):
            self.assertNotIn(secret, text)
        self.assertIn("grep -qF '<key withheld>' /root/.ssh/authorized_keys", text)
        self.assertIn("echo 'ssh-ed25519 <key withheld> xgs-npu'", text)
        self.assertIn('ecdsa-sha2-nistp256 <key withheld> root', text)
        self.assertIn('ssh-rsa <key withheld> <e-mail>', text)
        # a word that only starts like one stays: no run of forty after it
        self.assertIn('AAAA battery', scrub('AAAA battery'))
        # after its type, a key whose AAAA the console cut to AAA is taken out all the same
        garbled = scrub('ssh-ed25519 AAAC3NzaC1lZDI1NTE5AAAAI%s xgs-npu\n' % ('Q' * 43))
        self.assertEqual(garbled, 'ssh-ed25519 <key withheld> xgs-npu\n')

    # the key of a business edition's subscription, made up here
    SUBSCRIPTION = '1a2b3c4d-abcd-4321-wxyz-1234567890ab'

    def subscribed(self, value):
        """This appliance's configuration with `value` as OPNsense's page saved it, and its cleaner."""
        self.write('/conf/config.xml', (CONFIG % 'automatic').replace(
            '<system>', '<system><firmware><mirror>https://opnsense-update.deciso.com</mirror>'
                        '<type>business</type><subscription>%s</subscription></firmware>' % value, 1))
        return self.reporter.Scrubber()

    def test_scrubber_takes_out_the_key_of_a_subscription(self):
        # pkg and fetch quote the mirror's whole address when they fail, and the key is a folder of it
        key = self.SUBSCRIPTION
        scrub = self.subscribed(key)
        text = scrub('pkg: https://opnsense-update.deciso.com/%s/FreeBSD:15:amd64/26.10/latest/meta.txz: Forbidden\n'
                     'fetch: https://opnsense-update.deciso.com/%s: Not Found\n'
                     'subscription %s, %s.' % (key, key.upper(), key, key.upper()))
        self.assertNotIn(key, text.lower())
        self.assertIn('https://opnsense-update.deciso.com/<key withheld>/FreeBSD:15:amd64/26.10/latest/meta.txz', text)
        self.assertIn('fetch: https://opnsense-update.deciso.com/<key withheld>: Not Found', text)
        self.assertIn('subscription <key withheld>, <key withheld>.', text)
        # the appliance's own goes without any such sign, too
        self.assertEqual(scrub('%s, %s' % (key, key.upper())), '<withheld>, <withheld>')

    def test_a_subscription_s_key_in_an_address_goes_though_the_configuration_cannot_be_read(self):
        # a configuration being saved is empty for a moment, and the key may be another appliance's
        self.write('/conf/config.xml', '')
        text = self.reporter.Scrubber()('https://mirror.example.net/pkg/%s/FreeBSD:15:amd64/ Forbidden'
                                        % self.SUBSCRIPTION)
        self.assertEqual(text, 'https://mirror.example.net/pkg/<key withheld>/FreeBSD:15:amd64/ Forbidden')

    def test_a_key_the_configuration_does_not_hold_goes_at_an_address_s_end_and_behind_its_word(self):
        # taken out of the configuration or replaced there, while a log still has the one before it
        key, held = self.SUBSCRIPTION, 'https://opnsense-update.deciso.com/<key withheld>'
        for scrub in (self.subscribed(''), self.subscribed('9z8y7x6w-abcd-4321-wxyz-1234567890ab')):
            for tail in (': Not Found', ' not found', '', '", then', "', then", ', then', '?x=1', '\nthe next line'):
                self.assertEqual(scrub('fetch: https://opnsense-update.deciso.com/%s%s' % (key, tail)),
                                 'fetch: %s%s' % (held, tail))
            self.assertEqual(scrub('HTTP://10.0.0.40:8080/%s' % key.upper()), 'HTTP://<ipv4>:8080/<key withheld>')
            for before in ('subscription ', 'Subscription: ', '<subscription>', '"subscription": "', 'SUBSCRIPTION=',
                           'the subscription is not valid any more: '):
                self.assertEqual(scrub(before + key), before + '<key withheld>')
                self.assertEqual(scrub(before + key.upper()), before + '<key withheld>')
            self.assertEqual(scrub('subscription %s replaced by %s\n[%s] done' % (key, key.upper(), key)),
                             'subscription <key withheld> replaced by <key withheld>\n[%s] done' % key)

    def test_scrubber_keeps_what_only_has_the_form_of_a_subscription_s_key(self):
        # configd's request ids, a picture attached to a report, a partition by its id; and the words that
        # OPNsense takes in place of a key: "local", and its page's placeholder
        request = '53dc0d0a-b726-4241-915a-0e80ff17dd99'
        said = ('[%s] Script action failed; https://github.com/user-attachments/assets/%s /dev/gptid/%s; '
                'the local mirror, FILL-IN-YOUR-LICENSE-HERE' % (request, request, request))
        # a request's id stands before what the request says
        asked = ('configd.py 512 - [meta sequenceId="7"] [%s] request the state of the subscription\n%s'
                 % (request, said))
        for value in (self.SUBSCRIPTION, 'local', 'FILL-IN-YOUR-LICENSE-HERE', ''):
            self.assertEqual(self.subscribed(value)(said), said, value)
            self.assertEqual(self.subscribed(value)(asked), asked, value)

    def test_scrubber_takes_the_machine_s_names_whole(self):
        # The host here is gatekeeper.example.org. Its name inside another word stays (a host named
        # "home" ate "homepage" until 2026-11-06); the name itself, with a label before it or a
        # domain after it, still goes.
        scrub = self.reporter.Scrubber()
        text = scrub('gatekeepers and gatekeeper-ish words, example.organic; gatekeeper said it; '
                     'gatekeeper.lan and vpn.example.org and GATEKEEPER.EXAMPLE.ORG went quiet')
        for kept in ('gatekeepers', 'gatekeeper-ish', 'example.organic'):
            self.assertIn(kept, text)
        self.assertIn('<withheld> said it', text)
        self.assertIn('<withheld>.lan', text)
        self.assertIn('vpn.<withheld>', text)
        self.assertNotIn('EXAMPLE', text)

    # ---------------------------------------------------------------------------------- the logs

    def test_a_port_losing_its_link_is_not_a_driver_problem(self):
        # 2026-11-15 to 11-18, the XGS 136: seventeen of these were queued as a driver problem, every
        # one a cable or the other end going down in the lab - the driver doing what it is for
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, ''.join([
            self.line(13, 'kernel', '[225] npuep0: Port7 lost its link: 16 connection(s) leaving by it taken back to the host'),
            self.line(13, 'kernel', '[226] npuep0: Port8 lost its link: 1 connection(s) leaving by it taken back to the host'),
            self.line(13, 'kernel', '[227] oxp8: link down: 3 connection(s) leaving by it taken back to the host'),
        ]), 'a')
        self.assertEqual(self.collect()['found'], 0)
        # and a line of the driver's that is a failure is still one
        self.write(self.log, self.line(13, 'kernel', '[228] npuep0: giu: PF_DISABLE failed (60)'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_a_duplicate_address_on_the_owner_s_network_is_not_a_driver_problem(self):
        # 2026-12-01 to 12-07, an XGS 107W: FreeBSD's neighbour discovery logs a duplicate under the
        # port's name at error level, and these three lines went out as the driver's (#1246). Another
        # device on that network holds the address; the lab's XGS 136 gave the same lines only when one did.
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, ''.join([
            self.line(13, 'kernel', '<3>[2401] npup1: DAD detected duplicate IPv6 address 2001:db8:1::1: '
                                    'NS in/out/loopback=0/1/0, NA in=1'),
            self.line(13, 'kernel', '<3>[2401] npup1: DAD complete for 2001:db8:1::1 - duplicate found'),
            self.line(13, 'kernel', '<3>[2401] npup1: manual intervention required'),
            self.line(13, 'kernel', '<3>[2402] oxp3: DAD detected duplicate IPv6 address fd00:0:0:1::1: '
                                    'NS in/out/loopback=1/1/0, NA in=0'),
            self.line(13, 'kernel', '<3>[2402] oxp3: DAD complete for fd00:0:0:1::1 - duplicate found'),
            self.line(13, 'kernel', '<3>[2402] oxp3: manual intervention required'),
        ]), 'a')
        self.assertEqual(self.collect()['found'], 0)
        # a link-local one is still reported: two ports or two boxes share a hardware address
        self.write(self.log, ''.join([
            self.line(13, 'kernel', '<3>[2500] npup2: DAD detected duplicate IPv6 address fe80:3::1: '
                                    'NS in/out/loopback=0/1/0, NA in=1'),
            self.line(13, 'kernel', '<3>[2500] npup2: DAD complete for fe80:3::1 - duplicate found'),
            self.line(13, 'kernel', '<3>[2500] npup2: manual intervention required'),
            self.line(13, 'kernel', '<3>[2500] npup2: possible hardware address duplication detected, disable IPv6'),
        ]), 'a')
        self.assertEqual(self.collect()['found'], 1)
        # and "manual intervention required" with no duplicate of the owner's network before it is a
        # port line at error level, as before
        self.write(self.log, self.line(13, 'kernel', '<3>[2600] npup5: manual intervention required',
                                       when='2026-10-17T08:41:00+00:00'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_a_coprocessor_taken_up_again_at_boot_is_not_a_driver_problem(self):
        # 2026-12-18, the second XGS 3300: two boots whose coprocessor reset under the bring-up, which
        # took it up again and ended "front ports ready after 216s"; the driver's line for the reset,
        # written by syslog-ng from the message buffer 13 s later, went into a report each time (#1346)
        gone = ('[31] octep0: the coprocessor is taken as gone: its readiness register in BAR0 lost its '
                'magic: it is being reset, and BAR2 is not touched in that (#768). Nothing more is read from '
                'it or sent to it, so that its reset cannot stop the host, until the driver is brought up '
                'again (fastpath.py) or the appliance restarted')

        def stamp(when):
            return datetime.datetime.fromisoformat(when).timestamp()

        def bringup(when, *lines):
            # what 08-octep and bringup.sh write, in local time as date(1) does there
            base = stamp(when)
            self.write('/var/log/octep-bringup.log', ''.join(
                '%s %s\n' % (time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(base + at)), text)
                for at, text in lines), 'a')

        def boot(when, line=gone, after=0):
            at = datetime.datetime.fromtimestamp(stamp(when) + after, datetime.timezone.utc).isoformat()
            self.write(self.log, self.line(13, 'kernel', '---<<BOOT>>---', when=when)
                       + self.line(13, 'kernel', line, when=at), 'a')

        retaken = ((-216, 'loaded /boot/modules/octep.ko'),
                   (-170, 'the coprocessor was taken as gone, its readiness register without its magic for 20s '
                          '(#768); it is taken up again here, as recover.sh does'),
                   (-81, 'octep.ko unloaded; the bring-up starts over'),
                   (-13, 'up: 16 front-port interfaces'),
                   (-13, 'front ports ready after 216s - OPNsense can configure them'))
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        bringup('2026-10-17T09:00:00+00:00', *retaken)
        boot('2026-10-17T09:00:00+00:00')
        self.assertEqual(self.collect()['found'], 0)
        # a bring-up that did not finish: the line is a failure, as before
        bringup('2026-10-17T10:00:00+00:00', (-216, 'loaded /boot/modules/octep.ko'), retaken[1],
                (-13, 'bring-up did not finish after 216s; carrying on so the firewall still boots'))
        boot('2026-10-17T10:00:00+00:00')
        self.assertEqual(self.collect()['found'], 1)
        # front ports ready with no retake in the bring-up's time: a reset it did not take up
        bringup('2026-10-17T11:00:00+00:00', (-100, 'loaded /boot/modules/octep.ko'),
                (-13, 'front ports ready after 87s - OPNsense can configure them'))
        boot('2026-10-17T11:00:00+00:00')
        self.assertEqual(self.collect()['found'], 1)
        # a boot that took it up again, and the same line once the boot is done: a failure
        bringup('2026-10-17T12:00:00+00:00', *retaken)
        boot('2026-10-17T12:00:00+00:00', after=600)
        self.assertEqual(self.collect()['found'], 1)
        # nor npuep's, which no bring-up takes up again
        bringup('2026-10-17T13:00:00+00:00', *retaken)
        boot('2026-10-17T13:00:00+00:00', line='[31] npuep0: the coprocessor is taken as gone: its fast '
             'path stopped answering the heartbeat. Nothing more is read from it, so that its reset and boot '
             'cannot stop the host, until the driver is brought up again (fastpath.py) or the appliance restarted')
        self.assertEqual(self.collect()['found'], 1)
        # nor one whose message buffer this pass did not see begin
        self.write(self.log, self.line(13, 'kernel', gone, when='2026-10-17T14:00:00+00:00'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_a_slow_dev_ready_is_said_not_reported(self):
        # npuep waits up to thirty seconds for the GIU's DEV_READY and says how long it took when that
        # was more than ten (#1181): a coprocessor slowing down, not yet a failure. Running past the
        # limit is one.
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, ''.join([
            self.line(13, 'kernel', '[31] npuep0: giu: DEV_READY came after 12.345 s of the 30 allowed - more than ten'),
            self.line(13, 'kernel', '[31] npuep0: giu: device ready after 12.345 s, mac 00:01:02:03:04:05, '
                                    'indices at BAR+0x3000, msix table at BAR+0x1000'),
        ]), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, self.line(13, 'kernel', '[61] npuep0: giu: timed out waiting for DEV_READY after '
                                                     '30.004 s (status 0x00000000)'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_a_late_coprocessor_waited_for_is_said_not_reported(self):
        # #1432: within the bring-up window npuep waits past its limits while the coprocessor is still
        # coming up, and says so; the end of the window, or a coprocessor that is not coming up, is the
        # timeout it always was.
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, ''.join(self.line(13, 'kernel', '[%d] npuep0: %s' % (n, said)) for n, said in (
            (7, "handshake 0x00000001: the coprocessor has set its side up again since this host's handshake - "
                'HOST_INIT given again, as at attach (#1432)'),
            (7, "the control facility's cookie reads 0x00000000 (handshake 0x00000001) - nothing is written to "
                'it until it is back'),
            (36, 'giu: no DEV_READY in 30 s, but the coprocessor is still coming up (handshake 0x0000000b) - '
                 'waiting up to 360 s in all (hw.npuep.boot_wait)'),
            (36, 'giu: the window reads all ones after 30.000 s, but the coprocessor is still coming up '
                 '(handshake 0x0000000b) - looking again, up to 360 s in all (hw.npuep.boot_wait)'),
            (293, 'giu: DEV_READY came after 287.000 s, past its own 30, while the coprocessor was still coming '
                  'up (#1432)'),
            (293, 'nwa: no network agent in 60 seconds, but the coprocessor is still coming up (handshake '
                  '0x0000000b) - looking for it up to 140 seconds in all (hw.npuep.boot_wait)'),
            (293, "rpc: nothing has claimed this window yet (state 0x00000000) - waiting up to 120 seconds for "
                  "the coprocessor's software"),
            (413, 'rpc: the channel is not open after 120 seconds, but the coprocessor is still coming up '
                  '(handshake 0x0000000b) - waiting up to 125 seconds in all (hw.npuep.boot_wait)'))), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, self.line(13, 'kernel', '[366] npuep0: giu: timed out waiting for DEV_READY after '
                                                     '360.000 s (status 0x00000000)'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_first_pass_reads_no_history_then_new_lines_are_found(self):
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, ''.join([
            self.line(11, 'fanctl', 'restore failed: the chip did not answer at 192.0.2.51'),
            self.line(13, 'kernel', '[222] octep0: giu: timed out waiting for ring 3 (status 0x0000dead)'),
            self.line(13, 'kernel', '<6>[125] oxp12: promiscuous on'),
            self.line(13, 'kernel', '[224] octep0: rpc: 44332 commands, 0 refused, 0 timed out'),
            self.line(13, 'kernel', '<6>[126] em0: link state changed to DOWN'),
            self.line(27, 'octep-follow', 'the build failed; /boot/modules/octep.ko is untouched'),
            self.line(11, 'configd.py', "Script action failed with Command '/usr/local/opnsense/scripts/fanctl/x.py' "
                                        'returned non-zero exit status 1'),
            self.line(11, 'sshd', 'error: something that is not ours'),
            self.line(14, 'fanctl', 'an ordinary informational line'),
        ]), 'a')
        result = self.collect()
        self.assertEqual(result['found'], 4)
        rows = self.reporter.listing()['rows']
        parts = sorted((r['part'], r['kind']) for r in rows)
        self.assertEqual(parts, [('os-fanctl', 'log-error'), ('os-fanctl', 'log-error'),
                                 ('os-xgs-npu', 'driver'), ('os-xgs-npu', 'log-error')])
        self.assertEqual(len(self.relay.received), 4)
        for document in self.relay.received:
            blob = json.dumps(document)
            self.assertNotIn('192.0.2.51', blob)
            self.assertNotIn(SERIAL, blob)
            self.assertNotIn('gatekeeper', blob)
            self.assertNotIn('owner@example.org', document['body'])
            self.assertEqual(document['contact'], 'owner@example.org')	# to the relay only
            self.assertIn('Sophos XGS 3300r1', document['body'])
            self.assertIn('| Board | AMDA0202-0004, vendor LAA, octeontx |', document['body'])
            self.assertIn('| Board revision | 09 |', document['body'])
            self.assertIn('igb0: I211 Gigabit Network Connection (8086:1539 rev 03)', document['body'])
            self.assertIn('octep0: OCTEON TX CN83XX (177d:a300 rev 01)', document['body'])
            self.assertNotIn('xhci0', document['body'])
            self.assertNotIn('NPU99887766', document['body'])
            self.assertIn('bay A: AMDA0207-0001 rev 02, vendor AIA', document['body'])
            self.assertIn('CN8365', document['body'])
            self.assertIn('built for the running kernel: yes', document['body'])
            self.assertEqual(len(document['appliance']), 12)

    def test_one_event_over_several_lines_is_one_report(self):
        # The kernel follower explains a failed build over four lines in one second (#509): one
        # report with all four, and a line of the same program a minute later is a report of its own.
        self.write(self.log, self.line(14, 'octep-follow', 'nothing to report'), 'a')
        self.collect()
        self.write(self.log, ''.join([
            self.line(11, 'octep-follow', 'the build failed; /boot/modules/octep.ko is untouched',
                      when='2026-10-18T16:16:37+00:00'),
            self.line(11, 'octep-follow', 'module     : FreeBSD 15.1-RELEASE-p4 stable/26.7-n284159-abbbe67a45e7 SMP',
                      when='2026-10-18T16:16:37+00:00'),
            self.line(11, 'octep-follow', 'kernel.old : FreeBSD 15.1-RELEASE-p1 stable/26.7-n283674-12334a596709 SMP',
                      when='2026-10-18T16:16:38+00:00'),
            self.line(11, 'octep-follow', 'the whole log is /var/db/os-xgs-npu/build.log',
                      when='2026-10-18T16:16:38+00:00'),
            self.line(11, 'octep-follow', 'the build failed again',
                      when='2026-10-18T16:17:40+00:00'),
        ]), 'a')
        self.assertEqual(self.collect()['found'], 2)
        self.assertEqual(len(self.relay.received), 2)
        first = next(d for d in self.relay.received if 'is untouched' in d['body'])
        self.assertIn('kernel.old', first['body'])
        self.assertIn('the whole log is', first['body'])
        self.assertNotIn('the build failed again', first['body'])

    def test_the_front_panel_s_lines_are_read_under_its_name_and_the_one_before(self):
        # os-frontpanel's screen client and its menu log as "front-panel" since its 1.0.10 (its pull
        # request 64), as its rc script has from its first release: OPNsense's NTP filter,
        # program("ntp"), matches anywhere in a program's name, and "frontpanel" contains it. The
        # reporter read the old name alone: an error logged under the new one would never have been a
        # report. The old name stays in the list, though an older plugin's lines under it are in the
        # NTP log, which the reporter does not read.
        os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts/frontpanel'), exist_ok=True)
        self.collect()
        self.write(self.log, ''.join([
            self.line(27, 'front-panel', 'LCDd exited: /dev/cuau1 did not open', when='2026-10-18T16:16:37+00:00'),
            self.line(27, 'frontpanel', 'the screen client stopped: LCDd did not answer',
                      when='2026-10-18T16:20:00+00:00'),
            self.line(30, 'front-panel', 'an ordinary informational line', when='2026-10-18T16:21:00+00:00'),
        ]), 'a')
        self.assertEqual(self.collect()['found'], 2)
        rows = self.reporter.listing()['rows']
        self.assertEqual(sorted((r['part'], r['kind']) for r in rows), [('os-frontpanel', 'log-error')] * 2)
        self.assertEqual(sorted(d['repo'] for d in self.relay.received), ['os-frontpanel'] * 2)
        titles = sorted(d['title'] for d in self.relay.received)
        self.assertEqual(titles, ['[log-error] front-panel: LCDd exited: /dev/cuau1 did not open',
                                  '[log-error] frontpanel: the screen client stopped: LCDd did not answer'])

    def test_a_repeat_is_counted_and_mentioned_once_a_day(self):
        self.collect()
        message = 'restore failed: the chip did not answer after %d ms'
        self.write(self.log, self.line(11, 'fanctl', message % 10), 'a')
        self.collect()
        self.write(self.log, self.line(11, 'fanctl', message % 20), 'a')
        self.collect()
        rows = self.reporter.listing()['rows']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['count'], 2)
        self.assertTrue(rows[0]['repeat'])
        self.assertEqual(len(self.relay.received), 1)		# the repeat waits a day
        entry = self.reporter.entries()[rows[0]['id']]
        entry['sent_at'] -= 90000
        self.reporter.store(entry)
        self.collect()
        self.assertEqual(len(self.relay.received), 2)
        self.assertEqual(self.relay.received[1]['count'], 2)

    def test_manual_mode_waits_for_send_and_off_looks_at_nothing(self):
        self.write('/conf/config.xml', CONFIG % 'manual')
        self.collect()
        self.write(self.log, self.line(11, 'fanctl', 'restore failed'), 'a')
        self.collect()
        self.assertEqual(len(self.relay.received), 0)
        row = self.reporter.listing()['rows'][0]
        self.assertEqual(row['status'], 'new')
        sys.stdout = open(os.devnull, 'w')
        try:
            self.reporter.main(['reporter.py', 'send', row['id']])
        finally:
            sys.stdout.close()
            sys.stdout = sys.__stdout__
        self.assertEqual(len(self.relay.received), 1)
        self.assertEqual(self.relay.received[0]['mode'], 'manual')
        self.write('/conf/config.xml', CONFIG % 'off')
        self.write(self.log, self.line(11, 'fanctl', 'another failure'), 'a')
        self.assertEqual(self.collect()['found'], 0)

    def test_an_appliance_whose_owner_never_chose_sends_nothing(self):
        # Since 2026-10-23 nothing leaves an appliance unless its owner chooses: with no reporting
        # settings saved at all, a problem is found and kept, and waits for Send.
        self.write('/conf/config.xml', CONFIG.replace(
            '<OPNsense><XGS><reporting><mode>%s</mode><email>owner@example.org</email></reporting></XGS></OPNsense>', ''))
        self.assertEqual(self.reporter.settings()['mode'], 'manual')
        self.collect()
        self.write(self.log, self.line(11, 'fanctl', 'restore failed'), 'a')
        self.collect()
        self.assertEqual(len(self.relay.received), 0)
        self.assertEqual(self.reporter.listing()['rows'][0]['status'], 'new')

    def test_a_relay_that_is_down_is_tried_again(self):
        self.collect()
        self.relay.down = True
        self.write(self.log, self.line(11, 'fanctl', 'restore failed'), 'a')
        self.collect()
        row = self.reporter.listing()['rows'][0]
        self.assertEqual(row['status'], 'failed')
        self.relay.down = False
        self.collect()
        self.assertEqual(self.reporter.listing()['rows'][0]['status'], 'sent')

    def test_the_day_allowance_holds(self):
        self.collect()
        # A minute apart: eight failures, not one failure told over eight lines.
        self.write(self.log, ''.join(self.line(11, 'fanctl', 'failure kind %s' % c,
                                               when='2026-10-17T08:%02d:00+00:00' % (40 + i))
                                     for i, c in enumerate('abcdefgh')), 'a')
        self.collect()
        self.assertEqual(len(self.relay.received), self.reporter.NEW_PER_DAY)

    def test_a_report_the_relay_refuses_spends_nothing_and_is_not_sent_again_by_itself(self):
        # Until 2026-11-06 a refusal spent one of the day's new reports and went again at every look:
        # os-watchdog's, which the relay did not file for (#794), held back every other new report.
        os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts/watchdog'))
        self.relay.refuse = {'os-watchdog'}
        self.collect()
        self.write(self.log, self.line(11, 'os-watchdog', 'the watchdog could not be armed'), 'a')
        for _ in range(6):
            self.collect()
        self.assertEqual([d['repo'] for d in self.relay.attempts], ['os-watchdog'])
        row = self.reporter.listing()['rows'][0]
        self.assertEqual((row['status'], row['refused']), ('failed', True))
        self.assertEqual(row['error'], "the relay answered 400 not one of the project's repositories: "
                                       'it is kept here, and sent again only when Send is pressed')
        self.assertEqual(self.reporter.load('sends.json', {})['new'], self.reporter.NEW_PER_DAY)
        # not among the reports the header says are tried again
        self.assertEqual(self.reporter.load('summary.json', {})['waiting'], 0)
        # a report of a part the relay takes goes the same day
        self.write(self.log, self.line(11, 'fanctl', 'restore failed'), 'a')
        self.collect()
        self.assertEqual([d['repo'] for d in self.relay.received], ['os-fanctl'])
        # the owner's Send tries it again, and a second refusal spends nothing either
        self.command('send', row['id'])
        self.assertEqual(len(self.relay.attempts), 3)
        self.assertEqual(self.reporter.load('sends.json', {})['new'], self.reporter.NEW_PER_DAY - 1)
        self.assertTrue(self.reporter.entries()[row['id']]['refused'])
        # and once the relay takes it, Send sends it
        self.relay.refuse = set()
        self.command('send', row['id'])
        entry = self.reporter.entries()[row['id']]
        self.assertEqual((entry['status'], entry.get('refused')), ('sent', None))

    def test_the_relay_s_refusal_is_read_with_its_status(self):
        import io
        import urllib.error
        from unittest import mock
        fresh = load_reporter(self.root, self.state)
        body = io.BytesIO(json.dumps({'status': 'failed', 'message': "not one of the project's repositories"}).encode())
        refusal = urllib.error.HTTPError(fresh.RELAY, 400, 'Bad Request', {}, body)
        with mock.patch.object(fresh.urllib.request, 'urlopen', side_effect=refusal):
            answer = fresh.post({'schema': 1})
        self.assertEqual(answer, {'status': 'failed', 'code': 400,
                                  'message': "the relay answered 400 not one of the project's repositories"})

    def test_the_issue_s_address_is_kept_only_when_it_is_https(self):
        # XGS: Problem Reports makes the kept address a link. Until 2026-11-06 whatever the relay
        # answered was kept, javascript: as well (the review's G6); the issue's number stays either way.
        self.collect()
        self.relay.address = 'javascript:alert(document.domain)'
        self.write(self.log, self.line(11, 'fanctl', 'restore failed'), 'a')
        self.collect()
        self.relay.address = 'https://github.com/AbdelmonemAwad/os-fanctl/issues/2'
        self.write(self.log, self.line(11, 'fanctl', 'the chip did not answer', when='2026-10-17T08:45:00+00:00'), 'a')
        self.collect()
        rows = sorted(self.reporter.listing()['rows'], key=lambda r: r['issue'])
        self.assertEqual([(r['status'], r['issue'], r['url']) for r in rows],
                         [('sent', 1, ''), ('sent', 2, 'https://github.com/AbdelmonemAwad/os-fanctl/issues/2')])

    def test_a_report_says_the_edition_and_a_private_issue_is_kept_as_one(self):
        # What the Business Edition reports is filed in a private repository (relay/worker.js, place()).
        # The relay reads the edition from the report; the table names it to whoever reads the issue.
        for product, version, edition, row in (
                ('opnsense', '26.7.11p3', 'community', '| OPNsense | 26.7.11p3 |'),
                ('opnsense-devel', '27.1.b_283', 'community', '| OPNsense | 27.1.b_283 |'),
                ('opnsense-business', '26.10.1p1', 'business', '| OPNsense | 26.10.1p1, Business Edition |')):
            self.machine.product, self.machine.version = product, version
            system = self.reporter.system_block()
            self.assertEqual((system['edition'], self.reporter.listing()['edition']), (edition, edition))
            self.assertIn(row, self.reporter.system_table(system).splitlines())
        self.collect()
        self.relay.private = True
        self.write(self.log, self.line(11, 'fanctl', 'restore failed'), 'a')
        self.collect()
        self.assertEqual(self.relay.received[-1]['edition'], 'business')
        row = self.reporter.listing()['rows'][0]
        self.assertEqual((row['status'], row['issue'], row['url'], row['private']), ('sent', 1, '', True))
        # the same appliance on the community edition again: a public issue, with its address
        self.machine.product, self.machine.version = 'opnsense', '26.7.11p3'
        self.relay.private = False
        self.write(self.log, self.line(11, 'fanctl', 'the chip did not answer', when='2026-10-17T08:45:00+00:00'), 'a')
        self.collect()
        self.assertEqual(self.relay.received[-1]['edition'], 'community')
        row = next(r for r in self.reporter.listing()['rows'] if r['issue'] == 2)
        self.assertTrue(row['url'].startswith('https://github.com/'))
        self.assertFalse(row['private'])

    def test_the_relay_files_for_every_part_the_reporter_knows(self):
        # #794 gave the reporter five more parts, and the relay none of them: every report of theirs was
        # refused for good. The relay's list, the one its setup installs the App on, and the page's,
        # held to the reporter's.
        parts = sorted(p['name'] for p in self.reporter.PARTS)

        def listed(name, pattern):
            with open(os.path.join(HERE, '..', name), encoding='utf-8') as handle:
                block = re.search(pattern, handle.read(), re.DOTALL).group(1)
            return sorted(re.findall(r"'([\w-]+)'", block))
        self.assertEqual(listed('relay/worker.js', r'const REPOS = new Set\(\[(.*?)\]\)'), parts)
        self.assertEqual(listed('relay/setup.mjs', r'const REPOS = \[(.*?)\];'), parts)
        self.assertEqual(listed('src/opnsense/mvc/app/views/OPNsense/XGS/reports.volt',
                                r'const parts = \[(.*?)\];'), parts)

    # ---------------------------------------------------------------------------------- the rest

    def test_one_failing_configd_action_is_one_problem(self):
        # configd puts a new request id in every line it logs (#623, #627, #629, #630)
        lines = ["configd.py: [%s] Script action failed with Command '/usr/local/opnsense/scripts/xgs/"
                 "portstats.py show ' returned non-zero exit status 127." % rid
                 for rid in ('46c9f3b0-477e-42d8-b1e2-7ba02ecc31cb', 'dde52a52-8398-4abe-a591-be5e4217bc49')]
        self.assertEqual(len({self.reporter.fingerprint('os-xgs-npu', 'log-error', l) for l in lines}), 1)

    @staticmethod
    def configd_failure(rid, command, status):
        """A failing configd action as configd logs it: the command in quotes, twice, its traceback between."""
        return ("configd.py: [%s] Script action failed with Command '%s' returned non-zero exit status %d. "
                'at Traceback (most recent call last):   File "/usr/local/opnsense/service/modules/actions/'
                'script_output.py", line 93, in execute     subprocess.run(script_command, shell=True) '
                "subprocess.CalledProcessError: Command '%s' returned non-zero exit status %d."
                % (rid, command, status, command, status))

    def test_failing_configd_actions_are_told_apart_by_their_script(self):
        # Three scripts' actions failed on 2026-10-18 and 20 and were three issues only because the
        # request id was still in their lines (#481, #581, #623); with it gone, until 2026-11-06 the
        # quoted command went too, and every failing action of a part was one problem.
        fp = lambda line: self.reporter.fingerprint('os-xgs-npu', 'log-error', line)
        show = fp(self.configd_failure('0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d',
                                       '/usr/local/opnsense/scripts/xgs/portstats.py show ', 127))
        other = fp(self.configd_failure('1b2c3d4e-5f6a-4b7c-8d9e-0f1a2b3c4d5e',
                                        '/usr/local/opnsense/scripts/xgs/ipsec.py ', 126))
        self.assertNotEqual(show, other)
        # the same script again - another request, other arguments, another status - is the same one
        self.assertEqual(show, fp(self.configd_failure('2c3d4e5f-6a7b-4c8d-9e0f-1a2b3c4d5e6f',
                                                       '/usr/local/opnsense/scripts/xgs/portstats.py show oxp3', 1)))

    # ------------------------------------------------------------- Python replaced under the parts

    EXPAT = 'ImportError: No module named expat; use SimpleXMLTreeBuilder instead'

    @staticmethod
    def utc(clock, day='2026-12-23'):
        return int(datetime.datetime.fromisoformat('%sT%s+00:00' % (day, clock)).timestamp())

    @staticmethod
    def stamp(when):
        return time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(when))

    @staticmethod
    def date_text(when, zone='UTC'):
        """when as date(1) writes it with no format, the day of the month padded with a space (%e)."""
        tm = time.gmtime(when)
        return '%s %2d %s %s %s' % (time.strftime('%a %b', tm), tm.tm_mday, time.strftime('%H:%M:%S', tm),
                                    zone, time.strftime('%Y', tm))

    def python3(self, missing=(), scripts=('update.py', 'plugins.py')):
        """python3 where the appliance has it, this system's own but for the modules named missing, and the
        scripts of XGS: Updates it runs."""
        for name, text in [('/usr/local/bin/python3', '#!/bin/sh\nfor name in %s; do\n    [ "$5" = "$name" ] && exit 1\n'
                            'done\nexec "%s" "$@"\n' % (' '.join(missing) or '-', sys.executable))] + \
                [('/usr/local/opnsense/scripts/xgs/' + name, '#!/usr/local/bin/python3\n') for name in scripts]:
            os.makedirs(os.path.dirname(os.path.join(self.root, name.lstrip('/'))), exist_ok=True)
            self.write(name, text)
            os.chmod(os.path.join(self.root, name.lstrip('/')), 0o755)

    def packages(self, when):
        """When pkg last changed a package: the time of its database."""
        os.makedirs(os.path.join(self.root, 'var/db/pkg'), exist_ok=True)
        self.write('/var/db/pkg/local.sqlite', '')
        os.utime(os.path.join(self.root, 'var/db/pkg/local.sqlite'), (when, when))

    def failed(self, command, status, when):
        """configd's line of an action that failed, its traceback cut as syslog cuts it."""
        return self.line(11, 'configd.py', "[8c15ec03-7c26-47b6-a86d-934db1431d3f] Script action failed with Command "
                         "'/usr/local/opnsense/scripts/xgs/%s ' returned non-zero exit status %d. at Traceback (most "
                         'recent call last):   File "/usr/local/opnsense/service/modules/actions/script_output.py", '
                         'line 93, in execute     subprocess.run(script_command, shell=True' % (command, status),
                         self.stamp(when))

    def firmware_output(self, name, started, written, request='UPDATE', last='***REBOOT***'):
        """A firmware run's output as OPNsense's scripts/firmware/config.sh writes it: output_request()'s
        two lines, pkg's, and the line the run ends on; invented, as every line here."""
        target = os.path.join(self.root, name.lstrip('/'))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        self.write(name, '***GOT REQUEST TO %s***\nCurrently running OPNsense 26.7 (amd64) at %s\n'
                         'Updating OPNsense repository catalogue...\n'
                         '[12/240] Upgrading python311 from 3.11.13 to 3.11.14...\n%s\n'
                   % (request, started if isinstance(started, str) else self.date_text(started), last))
        os.utime(target, (written, written))
        return target

    def hour(self):
        """An hour of #1457 and the reports sent with it: XGS: Updates' actions with no python3, then Python
        without its XML parser under os-useridentity's minute, two self-checks and the pages' actions."""
        lines = [self.failed('update.py log', 1, self.utc('18:27:10')),
                 self.failed('plugins.py list', 127, self.utc('18:27:12')),
                 self.failed('portmap.py', 1, self.utc('18:30:40')),
                 self.failed('reporter.py list', 1, self.utc('19:25:12'))]
        for program, message, clock in (
                ('cfgcheck', 'self-check: the audit switched off: model-paths failed: the check stopped: ', '18:28:15'),
                ('whoisonline', 'self-check: the disconnect button switched off: portal-read failed: the check '
                                'stopped: ', '18:28:46')):
            lines.append(self.line(11, program, message + self.EXPAT, self.stamp(self.utc(clock))))
        return lines + [self.line(11, 'useridentity', "the minute's run stopped: " + self.EXPAT,
                                  self.stamp(self.utc('18:28:02') + 60 * minute)) for minute in range(59)]

    def test_what_was_missing_while_python_was_replaced_is_not_filed(self):
        # #1457 and the reports sent with it: the reporter's first look was after the restart, everything was
        # there again, and one hour without Python's XML parser had become six issues. No firmware run need
        # be known: pkg ends more than once inside an update, and a second run's output replaces the first's.
        for name in ('useridentity', 'configaudit', 'whoisonline'):
            os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts', name), exist_ok=True)
        self.collect()		# the first look reads no history
        self.machine.boot = self.utc('19:28:50')
        self.python3()
        self.write(self.log, ''.join(self.hour()), 'a')
        self.assertEqual((self.collect()['found'], self.reporter.listing()['rows']), (0, []))
        # beside it, what has a cause of its own is filed: an action long after, a script that is not there,
        # and a line that says another reason
        self.write(self.log, ''.join(self.hour() + [
            self.failed('portstats.py show', 1, self.utc('20:05:00')),
            self.failed('nowhere.py', 127, self.utc('18:27:12')),
            self.line(11, 'useridentity', "the minute's run stopped: OSError: [Errno 28] No space left on device",
                      self.stamp(self.utc('19:10:01')))]), 'a')
        self.assertEqual(self.collect()['found'], 3)
        titles = sorted(r['title'] for r in self.reporter.listing()['rows'])
        self.assertIn('nowhere.py', titles[0])
        self.assertIn('portstats.py show', titles[1])
        self.assertTrue(titles[2].startswith("useridentity: the minute's run stopped: OSError"), titles)
        # and where the parser is still missing, nothing of the hour is set aside but python3's own absence
        self.python3(missing=['pyexpat'])
        self.write(self.log, ''.join(self.hour()), 'a')
        self.assertGreater(self.collect()['found'], 60)

    def test_what_is_still_missing_is_filed_from_inside_a_run_too(self):
        # a self-check says once, about forty seconds after the run, that it switched a part off, and then
        # only notices: set aside with the run's own, a part off for good would not have been reported
        os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts/whoisonline'), exist_ok=True)
        self.collect()
        now = int(time.time())
        self.python3()
        self.packages(now - 950)
        self.firmware_output('/tmp/pkg_upgrade.progress', now - 1000, now - 940, last='***DONE***')
        gone = "names-read failed: the check stopped: ModuleNotFoundError: No module named 'gone_with_the_update'"
        self.write(self.log, self.line(11, 'whoisonline', 'self-check: the list switched off: ' + gone,
                                       self.stamp(now - 900)) +
                   self.line(13, 'whoisonline', 'self-check: the list still off: ' + gone, self.stamp(now - 5)), 'a')
        self.assertEqual(self.collect()['found'], 1)
        self.assertIn('the list switched off', self.reporter.listing()['rows'][0]['title'])

    def self_check_record(self, name, run, off=(), failing=(), **reasons):
        """A plugin's self-check's record as tools/selfcheck/selfcheck_core.py writes it: the parts off, those it
        only warns of, and each check - portal_read="..." - of the part "list" with its reason, '' passed, None
        without an answer."""
        os.makedirs(os.path.join(self.root, 'var/db', name), exist_ok=True)
        self.write('/var/db/%s/selfcheck.json' % name, json.dumps({
            'run': run, 'after': 'recheck', 'off': {part: {'since': run} for part in off},
            'failing': {part: {'since': run} for part in failing},
            'checks': [{'id': check.replace('_', '-'), 'part': 'list', 'ok': None if why is None else not why, 'reason': why or ''}
                       for check, why in reasons.items()]}))

    def test_a_part_a_self_check_switched_off_is_filed_where_a_later_look_finds_a_fault_of_its_own(self):
        # the module is there again, and the part is off for what the update changed: the self-check logs that
        # as a notice, so that the line set aside was all the report there would have been
        os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts/whoisonline'), exist_ok=True)
        self.collect()
        now = int(time.time())
        self.python3()
        self.packages(now - 1200)
        gone = 'the check stopped: ' + self.EXPAT
        column = "OPNsense's captive portal table cp_clients has no column acc_session_id"

        def logged(when=now - 1500):
            self.write(self.log, self.line(11, 'whoisonline', 'self-check: the list switched off: portal-read failed: ' + gone,
                                           self.stamp(when)), 'a')

        def look():
            return self.collect()['found'], len(self.reporter.load('cursor.json', {}).get('waiting', []))
        # no look of the self-check since the line, or since the packages were changed last: kept, nothing filed
        for run in (now - 1500, now - 1300):
            self.self_check_record('os-whoisonline', run, ['list'], portal_read=gone)
            if run == now - 1500:
                logged()
            self.assertEqual([look(), look()], [(0, 1), (0, 1)])
        # its next look finds the part in order: set aside for good
        self.self_check_record('os-whoisonline', now - 600, portal_read='')
        self.assertEqual([look(), look()], [(0, 0), (0, 0)])
        # a look that got no answer decides nothing
        self.self_check_record('os-whoisonline', now - 600, ['list'], portal_read=None)
        logged()
        self.assertEqual(look(), (0, 1))
        # it finds another fault: one report, by the reason of now, with the line and the record as its evidence
        self.self_check_record('os-whoisonline', now - 500, ['list'], portal_read=column, names_read='')
        self.assertEqual([look(), look()], [(1, 0), (0, 0)])
        report = self.reporter.entries()[self.reporter.listing()['rows'][0]['id']]
        self.assertEqual(report['title'], 'whoisonline: self-check: the list switched off: portal-read failed: ' + column)
        self.assertEqual(len(report['evidence']), 2, report['evidence'])
        self.assertIn('No module named expat', report['evidence'][0])
        self.assertTrue(report['evidence'][1].startswith("the self-check's record, ") and column in report['evidence'][1])
        self.assertEqual(report['last_seen'], now - 500)
        # the check the line names is no more, and the part is off by another; or it is there, of a part that is on
        self.self_check_record('os-whoisonline', now - 400, ['list'], names_read='the names are not read')
        logged()
        self.assertEqual(look(), (1, 0))
        self.self_check_record('os-whoisonline', now - 300, ['other'], portal_read='')
        logged()
        self.assertEqual(look(), (0, 0))
        # nothing to read, or nothing that is a record: as a line of any other program
        for text in ('', '[]', '{"run": 5, "off": [], "checks": {}}', '{"off": {"list": {}}, "checks": 5}'):
            self.write('/var/db/os-whoisonline/selfcheck.json', text)
            logged()
            self.assertEqual(look(), (0, 0), text)
        # a day without a look of the self-check: filed as it is
        self.packages(now - 80000)
        self.self_check_record('os-whoisonline', now - 90000, ['list'], portal_read=gone)
        logged(now - 90000)
        self.assertEqual(look(), (1, 0))
        self.assertIn('No module named expat', str([row['title'] for row in self.reporter.listing()['rows']]))

    def test_a_part_a_self_check_only_warns_of_is_filed_while_a_check_of_it_fails(self):
        # it is never off: the record has it under "failing"
        os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts/quota'), exist_ok=True)
        self.collect()
        now = int(time.time())
        self.python3()
        self.packages(now - 1200)
        gone = 'the check stopped: ' + self.EXPAT
        fault = "OPNsense's table is not what the plugin reads"
        words = 'self-check: the quota blocks, nothing switched off: list-read failed: '
        # the self-check has not looked since; it passes; it fails for a fault of its own
        for run, reason, found, kept in ((now - 1500, gone, 0, 1), (now - 600, '', 0, 0), (now - 500, fault, 1, 0)):
            self.self_check_record('os-quota', run, failing=['list'] if reason else (), list_read=reason)
            self.write(self.log, self.line(11, 'quota', words + gone, self.stamp(now - 1500)), 'a')
            self.assertEqual((self.collect()['found'], len(self.reporter.load('cursor.json', {}).get('waiting', []))),
                             (found, kept), reason)
        self.assertEqual(self.reporter.listing()['rows'][0]['title'], 'quota: ' + words + fault)

    def test_a_line_is_set_aside_only_when_packages_or_the_boot_came_after_it(self):
        # a program that has run since before the change can fail on where a new one would not
        os.makedirs(os.path.join(self.root, 'usr/local/opnsense/scripts/useridentity'), exist_ok=True)
        now = int(time.time())
        self.python3()
        self.packages(now - 300)
        tags = {'useridentity': None}

        def over(message, when, program='useridentity', runs=()):
            text = self.line(11, program, message, self.stamp(when))
            return len(self.reporter.causes_over([text], tags, runs))
        stopped = "the minute's run stopped: " + self.EXPAT
        self.assertEqual([over(stopped, now - 400), over(stopped, now - 200)], [1, 0])
        self.assertEqual(over(stopped, now - 200, runs=[(now - 250, now - 100)]), 1)		# pkg goes on
        self.machine.boot = now - 100
        self.assertEqual([over(stopped, now - 200), over(stopped, now - 50)], [1, 0])
        self.assertEqual(over(stopped, now - 200, program='myscript'), 0)		# a program of the owner's
        # a compiled module is loaded, not only found: a library it needs may be what is missing
        library = 'ImportError: Shared object "libfoo.so.3" not found, required by "%s.cpython-313.so"'
        self.assertEqual([over(library % name, now - 200) for name in ('_struct', '_gone')], [1, 0])
        self.assertEqual([over("ModuleNotFoundError: No module named '%s'" % name, now - 200)
                          for name in ('json.decoder', 'json.gone', 'gone')], [1, 0, 0])
        # a script of another interpreter, one that may not be run, and python3 itself gone
        action = "Script action failed with Command '/usr/local/opnsense/scripts/xgs/%s ' returned non-zero exit status 127."
        self.write('/usr/local/opnsense/scripts/xgs/board.sh', '#!/bin/sh\n')
        os.chmod(os.path.join(self.root, 'usr/local/opnsense/scripts/xgs/board.sh'), 0o755)
        self.write('/usr/local/opnsense/scripts/xgs/plain.py', '#!/usr/local/bin/python3\n')
        self.assertEqual([over(action % name, now - 200, 'configd.py')
                          for name in ('update.py', 'board.sh', 'plain.py', 'nowhere.py')], [1, 0, 0, 0])
        os.remove(os.path.join(self.root, 'usr/local/bin/python3'))
        self.assertEqual([over(action % 'update.py', now - 200, 'configd.py'), over(stopped, now - 200)], [0, 0])

    @unittest.skipUnless(importlib.util.find_spec('fcntl'), 'the lock is taken with flock(2), which this system has not')
    def test_a_firmware_run_under_way_is_told_by_its_lock(self):
        import fcntl
        self.collect()
        now = int(time.time())
        lock = self.firmware_output('/tmp/pkg_upgrade.progress', now - 600, now - 300,
                                    last='[40/240] Upgrading expat from 2.7.1 to 2.7.3...')
        handle = open(lock, 'a')
        fcntl.flock(handle, fcntl.LOCK_EX)		# the run holds its lock: it goes on, whenever its output was written
        try:
            self.write(self.log, self.failed('portmap.py', 1, now - 5), 'a')
            self.assertEqual(self.collect()['found'], 0)
        finally:
            handle.close()
        # the lock let go: the run ended at its output's last write, and a line well after it is filed
        self.write(self.log, self.failed('portmap.py', 1, now), 'a')
        self.assertEqual(self.collect()['found'], 1)
        # a run whose output has its last line is over, though the lock is held: OPNsense's running.sh
        # takes it for an instant each time System: Firmware is opened
        lock = self.firmware_output('/tmp/pkg_upgrade.progress', now - 500, now - 400, last='***DONE***')
        handle = open(lock, 'r')
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            self.assertEqual(self.reporter.firmware_runs(), [(now - 500, now - 400 + self.reporter.FIRMWARE_AFTER)])
        finally:
            handle.close()

    def test_a_firmware_run_does_not_last_until_its_page_is_next_opened(self):
        # OPNsense's running.sh touches the lock file each time System: Firmware is opened: read by the
        # file's time at every look, an install of four days ago lasted until then, and a fault of a part's
        # own from that minute was taken for the install's. When it ended is kept from the first look after it.
        now = int(time.time())
        start = now - 4 * 86400
        after = start + 40 + self.reporter.FIRMWARE_AFTER
        kept = os.path.join(self.state, 'firmware.json')
        for mode in ('automatic', 'off'):		# the look after it with reporting on, and off
            self.write('/conf/config.xml', CONFIG % mode)
            if os.path.exists(kept):
                os.remove(kept)
            lock = self.firmware_output('/tmp/pkg_upgrade.progress', start, start + 40, request='INSTALL',
                                        last='***DONE***')
            self.collect()
            self.assertEqual(self.reporter.load('firmware.json', None), {str(start): start + 40})
            os.utime(lock, (now - 10, now - 10))		# the page opened
            self.assertEqual(self.reporter.firmware_runs(), [(start, after)])
        self.write('/conf/config.xml', CONFIG % 'automatic')
        self.write(self.log, self.failed('portmap.py', 1, now - 30), 'a')
        self.assertEqual(self.collect()['found'], 1)
        # one run told by both files, the lock file touched since: it ended when it wrote the log
        self.firmware_output('/var/cache/opnsense-update/.update.log', start, start + 30, last='***DONE***')
        self.assertEqual(self.reporter.firmware_runs(), [(start, after - 10)] * 2)
        # a file saved as something else is not read, and a later request takes the place of the one before
        self.reporter.save('firmware.json', [start])
        os.remove(os.path.join(self.root, 'var/cache/opnsense-update/.update.log'))
        self.firmware_output('/tmp/pkg_upgrade.progress', now - 300, now - 200, request='REMOVE', last='***DONE***')
        self.assertEqual(self.reporter.firmware_runs(), [(now - 300, now - 200 + self.reporter.FIRMWARE_AFTER)])
        self.assertEqual(self.reporter.load('firmware.json', None), {str(now - 300): now - 200})

    def test_a_firmware_run_is_one_that_changes_packages_and_says_when_it_began(self):
        log = '/var/cache/opnsense-update/.update.log'
        self.assertEqual((self.reporter.FIRMWARE_LOG, self.reporter.FIRMWARE_LOCK),
                         (log, '/tmp/pkg_upgrade.progress'))		# OPNsense's scripts/firmware/config.sh
        start, written = self.utc('18:26:58'), self.utc('19:27:30')
        after = written + self.reporter.FIRMWARE_AFTER
        self.firmware_output(log, start, written)
        self.machine.boot = written + 4000		# a boot long after: not the run's reboot
        self.assertEqual(self.reporter.firmware_runs(), [(start, after)])
        # a run that ended in its reboot is the run's until that boot
        self.machine.boot = written + 600
        self.assertEqual(self.reporter.firmware_runs(), [(start, written + 600)])
        # one that ended without a reboot is not
        self.firmware_output(log, start, written, last='***DONE***')
        self.assertEqual(self.reporter.firmware_runs(), [(start, after)])
        # a check for updates or an audit changes no package; a start that cannot be read sets nothing aside
        for request in ('CHECK FOR UPDATES', 'AUDIT HEALTH'):
            self.firmware_output(log, start, written, request=request)
            self.assertEqual(self.reporter.firmware_runs(), [])
        for started in ('', 'yesterday', 'Wed Dec 32 18:26:58 UTC 2026'):
            self.firmware_output(log, started, written)
            self.assertEqual(self.reporter.firmware_runs(), [])
        # a day of the month that date(1) pads with a space, and a zone other than UTC, read as local time
        self.assertEqual(self.reporter.firmware_started(
            '***GOT REQUEST TO INSTALL***\nCurrently running OPNsense 26.7 (amd64) at Thu Dec  3 06:05:04 UTC 2026\n'),
            self.utc('06:05:04', day='2026-12-03'))
        self.assertEqual(self.reporter.firmware_started(
            '***GOT REQUEST TO UPGRADE***\nCurrently running OPNsense 26.7 (amd64) at Wed Dec 23 22:26:58 +04 2026\n'),
            int(time.mktime(time.strptime('Dec 23 2026 22:26:58', '%b %d %Y %H:%M:%S'))))
        # nothing there, nothing set aside
        os.remove(os.path.join(self.root, log.lstrip('/')))
        self.assertEqual(self.reporter.firmware_runs(), [])

    def test_fingerprints_without_a_quoted_command_are_as_they_were(self):
        # The relay files a report on the issue its fingerprint opened: a fingerprint that moves is a
        # second issue for the same problem. These are the values the code before 2026-11-06 gave.
        fp = self.reporter.fingerprint
        for part, kind, line, before in (
                ('os-fanctl', 'log-error', 'fanctl restore failed: the chip did not answer after 10 ms', '821c0a5ea08d3b71'),
                ('os-xgs-npu', 'driver', 'octep0: giu: timed out waiting for ring 3 (status 0x0000dead)', '4dfe87ac29cfec82'),
                ('os-xgs-npu', 'log-error', 'xgs-assign could not reach 192.0.2.51 at 08:45:56, pid 4242', '8247a3e1a9ff187a'),
                ('os-xgs-npu', 'log-error', "octep-follow ring.c:88:9: error: variable 'n' set but not used", '2b8489ad366590a3'),
                ('os-fanctl', 'log-error', "fanctl cannot open '/dev/cuau1' at 38400", 'd8aa5ffbef0b1876')):
            self.assertEqual(fp(part, kind, line), before, line)

    def test_php_error_in_a_page_is_the_page_s_part(self):
        self.collect()
        self.write('/var/lib/php/tmp/PHP_errors.log',
                   '[17-Oct-2026 08:42:00 UTC] PHP Fatal error:  Uncaught Error: x in '
                   '/usr/local/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PortsController.php:60\n'
                   '[17-Oct-2026 08:42:01 UTC] PHP Warning:  y in /usr/local/www/index.php:3\n')
        self.collect()
        rows = self.reporter.listing()['rows']
        self.assertEqual([(r['part'], r['kind']) for r in rows], [('os-xgs-npu', 'php')])

    def test_a_look_that_could_not_read_the_coprocessor_keeps_the_vendor_build(self):
        # coprocessor.py writes "unread" when its last look could not read the coprocessor, and keeps
        # the reading before it beside it: a report carries that one's vendor build (2026-11-06).
        self.write('/var/db/os-xgs-npu/coprocessor.json', json.dumps({'at': 2, 'error': 'unread'}))
        self.write('/var/db/os-xgs-npu/coprocessor.last-good.json',
                   json.dumps({'at': 1, 'software': {'sfversion': '21.0.0.169'}}))
        self.assertEqual(self.reporter.coprocessor_software()['vendor_build'], '21.0.0.169')

    def test_module_built_for_another_kernel(self):
        self.write('/boot/modules/octep.ko.kernel', 'FreeBSD 15.1-RELEASE-p3 stable/26.7-n284000-0123456789ab SMP\n')
        self.collect()
        kinds = [r['kind'] for r in self.reporter.listing()['rows']]
        self.assertIn('module-mismatch', kinds)

    def test_a_driver_that_gave_its_place_to_the_one_that_last_worked(self):
        back = '/var/db/os-xgs-npu/driver-back'
        said = {'module': '/boot/modules/octep.ko', 'out': 'a1' * 32, 'outsources': 'c3' * 32, 'kernel': KERNEL,
                'kept': 'b2' * 32, 'at': '1763370000', 'why': 'no front port has worked with the driver'}

        def write(**more):
            self.write(back, ''.join('%s=%s\n' % kv for kv in dict(said, **more).items()))

        self.assertEqual(self.reporter.from_driver_back(), [])
        write()
        problem, = self.reporter.from_driver_back()
        self.assertEqual((problem['kind'], problem['part']), ('driver-back', 'os-xgs-npu'))
        self.assertEqual(problem['title'], 'octep.ko of the release installed did not work here')
        self.assertIn('why: no front port has worked with the driver', problem['evidence'])
        self.assertIn('at: 2025-11-17 09:00:00 UTC', problem['evidence'])
        self.assertIn('the release\'s driver: a1a1a1a1a1a1a1a1, its sources c3c3c3c3c3c3c3c3', problem['evidence'])
        self.assertEqual(problem['evidence'][-1], 'the kernel\'s lines about it: none were left')
        self.write(back + '.said', ''.join('[%d] octep0: line %d\n' % (n, n) for n in range(40)))
        with_them, = self.reporter.from_driver_back()
        self.assertEqual(with_them['evidence'][-25:], ['the kernel\'s last lines about it:'] +
                         ['[%d] octep0: line %d' % (n, n) for n in range(16, 40)])
        self.assertLessEqual(len(with_them['evidence']), self.reporter.EVIDENCE_LINES)
        self.assertEqual((with_them['signature'], with_them['condition']), (problem['signature'], problem['condition']))
        self.collect()
        self.collect()
        self.assertEqual([(e['kind'], e['count']) for e in self.reporter.entries().values()
                          if e['kind'] == 'driver-back'], [('driver-back', 1)])      # not once at each look
        write(again='1763370600')
        again, = self.reporter.from_driver_back()
        self.assertNotEqual((again['signature'], again['condition']), (problem['signature'], problem['condition']))
        self.assertIn('the driver may not be the reason', again['summary'])
        write(outsources='', at='', kept='', why='x')
        self.assertIn('the release\'s driver: a1a1a1a1a1a1a1a1, its sources not known', self.reporter.from_driver_back()[0]['evidence'])
        for text in ('', 'nonsense', 'module=/etc/passwd\nout=1\n', 'module=/boot/modules/octep.ko\nout=\n'):
            self.write(back, text)
            self.assertEqual(self.reporter.from_driver_back(), [], text)

    def test_a_module_rebuilt_for_the_next_boot_s_kernel_waits_for_its_reboot(self):
        # As install/kernel-follow.sh leaves it after an update, before the reboot (#881): the module
        # stamped for the kernel in /boot, the one it replaced kept as .prev, stamped for the running
        # kernel - which the bring-up loads should the driver be loaded again before that boot.
        later = 'FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP'
        other = 'FreeBSD 15.1-RELEASE-p5 stable/26.7-n284170-0123456789ab SMP'
        modules = os.path.join(self.root, 'boot/modules')
        for module in ('octep', 'npuep'):
            for name in os.listdir(modules):
                os.unlink(os.path.join(modules, name))
            ko = '/boot/modules/%s.ko' % module
            self.write(ko, 'ELF, built for the kernel in /boot')
            self.write(ko + '.kernel', later + '\n')
            self.write(ko + '.prev', 'ELF, the one running')
            self.write(ko + '.prev.kernel', KERNEL + '\n')
            self.machine.next_kernel = later
            self.assertEqual(self.reporter.from_module(), [], module)
            # not when the kernel in /boot is not the one it was built for
            self.machine.next_kernel = other
            self.assertEqual([p['kind'] for p in self.reporter.from_module()], ['module-mismatch'], module)
            # nor when the module kept is not the running kernel's: nothing could be loaded at all
            self.machine.next_kernel = later
            self.write(ko + '.prev.kernel', other + '\n')
            self.assertEqual([p['kind'] for p in self.reporter.from_module()], ['module-mismatch'], module)
            # nor when no module was kept, its stamp alone left
            self.write(ko + '.prev.kernel', KERNEL + '\n')
            os.unlink(os.path.join(modules, module + '.ko.prev'))
            self.assertEqual([p['kind'] for p in self.reporter.from_module()], ['module-mismatch'], module)
        # and as the owner meets it: nothing in the queue while the rebuilt module waits
        self.write('/boot/modules/npuep.ko.prev', 'ELF, the one running')
        self.collect()
        self.assertNotIn('module-mismatch', self.kinds())

    def test_driver_not_ready_after_ten_minutes(self):
        self.machine.ready = '0'
        self.collect()
        kinds = [r['kind'] for r in self.reporter.listing()['rows']]
        self.assertIn('driver-not-ready', kinds)

    def test_a_driver_away_while_its_coprocessor_is_taken_up_again_is_not_missed(self):
        """recover.sh unloads the driver and loads it again, under its lock for as long as it runs."""
        import fcntl
        lock = os.path.join(self.root, 'var/run/xgs-recover.lock')
        os.makedirs(os.path.dirname(lock), exist_ok=True)
        for what, value, kind in (('attached', False, 'driver-absent'), ('ready', '0', 'driver-not-ready')):
            was = getattr(self.machine, what)
            setattr(self.machine, what, value)
            with open(lock, 'w', encoding='ascii') as held:
                fcntl.flock(held, fcntl.LOCK_EX)
                self.collect()
                self.assertNotIn(kind, self.kinds())
            # a recovery that is over leaves the file, and a driver that is missing still is told then
            self.collect()
            self.assertIn(kind, self.kinds())
            setattr(self.machine, what, was)

    def test_a_coprocessor_lost_after_its_handshake_is_not_told_as_a_handshake_that_did_not_complete(self):
        """#1403: on 2026-12-21 an XGS 3300's driver took the coprocessor as gone after its handshake had
        completed, and this report said "The handshake with the coprocessor did not complete." over
        evidence reading "hs_state: completed", grouped under #560 with handshakes that never completed."""
        self.machine.ready = '0'
        self.machine.hs_state = 'completed; target reports ports started: 0xffffffffffffffff (PF up)'
        self.machine.dmesg = ('[4100] octep0: a line of the boot before\n---<<BOOT>>---\n'
                              '[12] octep0: attached\n[13] KLD octep.ko: loaded\n'
                              '[420] octep0: the coprocessor is taken as gone: its readiness register in BAR0 '
                              'lost its magic: it is being reset\n')
        self.collect()
        lost = [e for e in self.reporter.entries().values() if e['kind'] == 'driver-not-ready']
        self.assertEqual(len(lost), 1)
        self.assertNotIn('did not complete', lost[0]['summary'])
        self.assertIn('completed, and the coprocessor was lost after it', lost[0]['summary'])
        self.assertIn('its handshake completed', lost[0]['title'])
        evidence = '\n'.join(lost[0]['evidence'])
        self.assertIn('hs_state: completed', evidence)
        self.assertIn('taken as gone', evidence)
        self.assertNotIn('the boot before', evidence)
        self.assertNotIn('KLD', evidence)
        # a problem of its own, not the one of a handshake that never completed
        never = self.reporter.fingerprint('os-xgs-npu', 'driver-not-ready', 'driver not ready octeontx')
        self.assertNotEqual(lost[0]['id'], never)
        # and a handshake that did not complete is still said to be one, under its own signature
        self.machine.hs_state = 'waiting for the target'
        found = self.reporter.from_driver()
        self.assertEqual([(p['summary'], p['signature']) for p in found],
                         [('The handshake with the coprocessor did not complete.', 'driver not ready octeontx')])

    def test_a_handshake_never_made_says_when_the_driver_holds_the_coprocessor_as_gone(self):
        """#560: on 2026-12-22 an XGS 3300's report had "timed out - nobody was listening (scratch
        0xffffffffffffffff)" and not a word of its driver having taken the coprocessor as gone before
        (#1397). All ones is the value the driver gives for the handshake's register from then on."""
        never = self.reporter.fingerprint('os-xgs-npu', 'driver-not-ready', 'driver not ready octeontx')
        self.machine.ready = '0'
        self.machine.hs_state = 'timed out - nobody was listening (scratch 0x0000000000000000)'
        offered = ''.join('[%d] octep0: sdp: no answer in 5 s - the target is not polling this register\n'
                          % (40 + 6 * n) for n in range(60))
        self.machine.dmesg = ('[4100] octep0: a line of the boot before\n---<<BOOT>>---\n'
                              '[12] octep0: attached\n[13] KLD octep.ko: loaded\n' + offered)
        self.collect()

        def told():
            return [e for e in self.reporter.entries().values() if e['kind'] == 'driver-not-ready']

        # offered for its whole time and never answered, the driver not holding the coprocessor as gone
        self.assertEqual([(e['id'], e['summary'], len(e['evidence'])) for e in told()],
                         [(never, 'The handshake with the coprocessor did not complete.', 3)])
        # taken as gone after that, by a read of the driver's own nodes: one problem still, counted once,
        # and its report says so from the next look on
        self.machine.gone, self.machine.gone_at = '1', '683'
        self.machine.hs_state = 'timed out - nobody was listening (scratch 0xffffffffffffffff)'
        self.machine.dmesg += ('[683] octep0: the coprocessor is taken as gone: its readiness register in BAR0 '
                               'lost its magic: it is being reset\n')
        self.collect()
        self.assertEqual([(e['id'], e['count']) for e in told()], [(never, 1)])
        self.assertIn('The handshake with the coprocessor did not complete. The driver has since taken the '
                      'coprocessor as gone', told()[0]['summary'])
        self.assertIn("the driver's own value, not one the coprocessor wrote", told()[0]['summary'])
        evidence = told()[0]['evidence']
        self.assertLessEqual(len(evidence), self.reporter.EVIDENCE_LINES)
        self.assertEqual(evidence[0], 'hs_state: ' + self.machine.hs_state)
        self.assertIn('gone: 1', evidence)
        self.assertIn('gone_at: 683 s after the boot', evidence)
        self.assertIn('no answer in 5 s', evidence[-2])
        self.assertIn('[683] octep0: the coprocessor is taken as gone', evidence[-1])
        self.assertNotIn('the boot before', '\n'.join(evidence))
        # a handshake that completed is told as before, gone or not
        self.machine.hs_state = 'completed; target reports ports started: 0xffffffffffffffff (PF up)'
        self.assertEqual([p['signature'] for p in self.reporter.from_driver()],
                         ['driver not ready after its handshake octeontx'])

    def test_fast_path_stopped_is_reported_with_this_boots_lines(self):
        # As the second XGS 3300 had it on 2026-10-22, its fast path stopped for 45 seconds.
        self.machine.heartbeat = {'state': 'alive', 'deaths': '1', 'revivals': '1', 'dead_ms': '30000',
                                  'sent': '1092', 'answered': '1084', 'unmatched': '8'}
        self.machine.dmesg = ('[4100] octep0: heartbeat: no answer from the fast path for 15 s - a boot before\n'
                              '---<<BOOT>>---\n[99] octep0: heartbeat: the fast path answers, in 139 us\n'
                              '[5425] octep0: heartbeat: no answer from the fast path for 19 s\n'
                              '[5435] octep0: heartbeat: the fast path has not answered for 30 s - taken as stopped\n'
                              '[5454] octep0: heartbeat: the fast path answers again, after 48 s without an answer\n')
        self.collect()
        stopped = [e for e in self.reporter.entries().values() if e['kind'] == 'fast-path-stopped']
        self.assertEqual(len(stopped), 1)
        evidence = '\n'.join(stopped[0]['evidence'])
        self.assertIn('taken as stopped', evidence)
        self.assertIn('deaths: 1', evidence)
        self.assertNotIn('a boot before', evidence)
        self.assertIn('answering again', stopped[0]['summary'])

    def test_fast_path_stopped_is_reported_in_the_first_minutes_too(self):
        # The readiness checks wait ten minutes after boot; the heartbeat does not - the first
        # restart test on 2026-10-22 stopped the fast path four minutes into a boot.
        self.machine.boot = int(time.time()) - 240
        self.machine.heartbeat = {'state': 'dead', 'deaths': '1', 'dead_ms': '30000', 'since_answer_ms': '159000'}
        self.collect()
        self.assertIn('fast-path-stopped', [e['kind'] for e in self.reporter.entries().values()])

    def test_a_heartbeat_that_never_stopped_is_not_reported(self):
        self.machine.heartbeat = {'state': 'alive', 'deaths': '0', 'sent': '900', 'answered': '900'}
        self.collect()
        self.assertNotIn('fast-path-stopped', [e['kind'] for e in self.reporter.entries().values()])

    # ------------------------------------------------------------------ conditions: one occurrence

    STOPPED = 'c39b28ee9afc201c'	# the fast path's fingerprint on this family: the one its issues have

    def stopped_once(self):
        """The fast path taken as stopped once in this boot, as the second XGS 3300 had it on 2026-10-22."""
        self.machine.heartbeat = {'state': 'alive', 'deaths': '1', 'revivals': '1', 'dead_ms': '30000'}

    def test_a_condition_that_holds_is_one_occurrence_and_sends_no_repeat(self):
        # Until 2026-11-06 every look counted it again, 288 times a day, and the repeat that went once a
        # day carried a sighting from after any fix: the relay reopened its issue "seen again after a fix".
        self.stopped_once()
        self.collect()
        entry = self.reporter.entries()[self.STOPPED]
        # found an hour ago, and its report sent a day ago
        entry.update(first_seen=entry['first_seen'] - 3600, last_seen=entry['last_seen'] - 3600,
                     sent_at=entry['sent_at'] - 90000)
        self.reporter.store(entry)
        for _ in range(3):
            self.collect()
        entry = self.reporter.entries()[self.STOPPED]
        self.assertEqual(entry['count'], 1)
        self.assertEqual(entry['last_seen'], entry['first_seen'])	# still the time it began
        self.assertEqual([d['kind'] for d in self.relay.received], ['fast-path-stopped'])

    def test_a_dismissal_holds_while_the_condition_holds(self):
        # Until 2026-11-06 the next look, five minutes on, brought a dismissed condition back.
        self.write('/conf/config.xml', CONFIG % 'manual')
        self.stopped_once()
        self.collect()
        self.command('dismiss', self.STOPPED)
        self.collect()
        self.collect()
        self.assertEqual(self.reporter.entries()[self.STOPPED]['status'], 'dismissed')
        # a second stop in the boot changes it: the dismissal was for the first
        self.machine.heartbeat.update(deaths='2', revivals='2')
        self.collect()
        entry = self.reporter.entries()[self.STOPPED]
        self.assertEqual((entry['status'], entry['count']), ('new', 2))
        self.assertIn('2 time(s) since boot', entry['summary'])

    def test_a_condition_seen_to_clear_and_come_back_is_seen_again(self):
        # recover.sh takes the coprocessor up again in place, and the driver's counters start again
        # with its reload: a look that finds no stop, then a stop, is the fast path stopping again.
        self.stopped_once()
        self.collect()
        self.collect()
        entry = self.reporter.entries()[self.STOPPED]
        self.assertEqual(entry['count'], 1)
        entry.update(first_seen=entry['first_seen'] - 3600, last_seen=entry['last_seen'] - 3600)
        self.reporter.store(entry)
        self.machine.heartbeat = {'state': 'alive', 'deaths': '0', 'sent': '40', 'answered': '40'}
        self.collect()
        self.machine.heartbeat = {'state': 'dead', 'deaths': '1', 'dead_ms': '30000'}
        self.collect()
        entry = self.reporter.entries()[self.STOPPED]
        self.assertEqual(entry['count'], 2)
        self.assertGreater(entry['last_seen'], entry['first_seen'])
        # its repeat goes after a day, as any problem's, and says when it came back
        entry['sent_at'] -= 90000
        self.reporter.store(entry)
        self.collect()
        self.assertEqual([d['count'] for d in self.relay.received], [1, 2])
        self.assertIn('and %s.' % self.reporter.iso(entry['last_seen']), self.relay.received[1]['body'])
        # and a stop in another boot is another again
        self.machine.boot += 1800
        self.collect()
        self.assertEqual(self.reporter.entries()[self.STOPPED]['count'], 3)

    def test_a_missing_driver_is_one_occurrence_a_boot_and_a_module_one_until_it_matches(self):
        other = 'FreeBSD 15.1-RELEASE-p3 stable/26.7-n284000-0123456789ab SMP\n'
        absent, mismatch = 'a38314a99b1177c1', '6b3373e33214aba5'	# the fingerprints their issues have
        self.machine.attached = False
        self.write('/boot/modules/octep.ko.kernel', other)
        for _ in range(3):
            self.collect()

        def counts():
            return {e['id']: e['count'] for e in self.reporter.entries().values()}
        self.assertEqual(counts(), {absent: 1, mismatch: 1})
        # the next boot: the driver missing again is another occurrence; the module is the one it was
        self.machine.boot += 1800
        self.collect()
        self.assertEqual(counts(), {absent: 2, mismatch: 1})
        # the module rebuilt for the running kernel, and later one built for another again
        self.write('/boot/modules/octep.ko.kernel', KERNEL + '\n')
        self.collect()
        self.write('/boot/modules/octep.ko.kernel', other)
        self.collect()
        self.assertEqual(counts(), {absent: 2, mismatch: 2})

    def test_a_fan_incident_is_read_as_os_fanctl_writes_it(self):
        # os-fanctl's restore writes {"at", "failed": [{"channel", "detail"}], "restored"} and keeps it
        # until a restore succeeds (fanctl.py). Until 2026-11-06 it was read for "what", "reason" and
        # "message", which it never had, and counted again at every look.
        at = BOOT + 600
        incident = {'at': at + 0.25, 'restored': ['fan1'], 'failed': [
            {'channel': 'fan2', 'detail': 'fan2 could not be handed back: another fanctl-io holds the window'}]}
        self.write('/var/db/fanctl/incident.json', json.dumps(incident))
        for _ in range(3):
            self.collect()
        fans = [e for e in self.reporter.entries().values() if e['kind'] == 'fan-incident']
        self.assertEqual(len(fans), 1)
        fan = fans[0]
        self.assertEqual(fan['id'], '06839efd912f799f')		# every fan incident's issue has this one
        self.assertEqual(fan['title'], 'fan incident: fan2 could not be handed back: another fanctl-io holds the window')
        self.assertEqual((fan['count'], fan['first_seen']), (1, at))
        # a restore that fails again writes another incident
        incident['at'] = at + 3600.5
        self.write('/var/db/fanctl/incident.json', json.dumps(incident))
        self.collect()
        fan = self.reporter.entries()[fan['id']]
        self.assertEqual((fan['count'], fan['last_seen']), (2, at + 3600))

    def test_a_queue_from_before_takes_what_it_finds_as_what_held(self):
        # An appliance updated from a release before 2026-11-06: no record of what held at the last
        # look, and a condition its looks counted again and again, its repeat due.
        self.stopped_once()
        self.collect()
        kept = os.path.join(self.state, 'conditions.json')
        if os.path.exists(kept):
            os.unlink(kept)
        entry = self.reporter.entries()[self.STOPPED]
        entry.update(count=300, sent_count=12, sent_at=entry['sent_at'] - 90000)
        self.reporter.store(entry)
        self.collect()
        self.collect()
        entry = self.reporter.entries()[self.STOPPED]
        self.assertEqual((entry['count'], entry['sent_count']), (300, 300))
        self.assertEqual(len(self.relay.received), 1)

    def driver_absent(self):
        self.machine.attached = False
        self.collect()
        absent = [e for e in self.reporter.entries().values() if e['kind'] == 'driver-absent']
        self.assertEqual(len(absent), 1)
        return absent[0]['evidence']

    def test_driver_absent_says_the_module_was_never_built_and_why(self):
        # As the XGS 126 of #625 and #657 had it: no module, and the build log saying why.
        self.write('/var/db/os-xgs-npu/install-build.log', ''.join(
            'octep-follow: %s\n' % line for line in [
                'kernel         : FreeBSD 15.1-RELEASE-p4 stable/26.7-n284159-abbbe67a45e7 SMP'] + [
                'step %d' % i for i in range(20)] + [
                'no sources for abbbe67a45e7 here, and NONET=1 forbids fetching them.',
                'the module cannot be built for FreeBSD 15.1-RELEASE-p4 stable/26.7-n284159-abbbe67a45e7 SMP here']))
        evidence = self.driver_absent()
        self.assertIn('module: /boot/modules/octep.ko is not installed', evidence)
        self.assertTrue(any('NONET=1 forbids fetching' in line for line in evidence))
        # only the last lines of the log: the first of its twenty-three is not among them
        self.assertFalse(any('kernel         :' in line for line in evidence))
        self.assertLessEqual(len(evidence), 30)

    def test_driver_absent_says_what_the_installed_module_was_built_for(self):
        self.write('/boot/modules/octep.ko', 'ELF')
        evidence = self.driver_absent()
        self.assertIn('module: /boot/modules/octep.ko, built for %s' % KERNEL, evidence)
        self.assertIn('loaded: no', evidence)
        self.assertIn('/var/db/os-xgs-npu/install-build.log: not there', evidence)

    def install_this_boot(self, stamp=KERNEL):
        """As the XGS 2300 of #818 had it at 00:55 UTC on 2026-11-02: install.sh built and stamped the
        module twenty minutes into the boot, and nothing had loaded it."""
        self.write('/boot/modules/octep.ko', 'ELF')
        self.write('/boot/modules/octep.ko.kernel', stamp + '\n')
        self.write('/var/db/os-xgs-npu/install-build.log',
                   'module stamp   : <none>\n'
                   'installed /boot/modules/octep.ko, stamped for the kernel the next boot will use\n')
        later = BOOT + 1200
        for name in ('boot/modules/octep.ko', 'var/db/os-xgs-npu/install-build.log'):
            os.utime(os.path.join(self.root, name), (later, later))
        self.machine.attached = False

    def kinds(self):
        return [e['kind'] for e in self.reporter.entries().values()]

    def queued_before(self, *before, **changes):
        """#1627: as the XGS 136 of #625 had it on 2026-12-31: the start that installed the driver for the first
        time, found and queued by a release from before #818, and the appliance started again since."""
        evidence = ['module: /boot/modules/octep.ko, built for %s' % KERNEL, 'running: %s' % KERNEL, 'loaded: no',
                    '/var/db/os-xgs-npu/install-build.log, its last 12 lines:',
                    '  module         : /boot/modules/octep.ko',
                    '  module stamp   : <none>',
                    '  installed /boot/modules/octep.ko, stamped for the kernel the next boot will use',
                    '  any fall-back to kernel.old is cleared; the next boot takes /boot/kernel']
        entry = {'id': 'f' * 12, 'part': 'os-xgs-npu', 'kind': 'driver-absent', 'title': 'the octep driver is not attached',
                 'summary': '', 'evidence': list(before) + evidence, 'first_seen': BOOT - 7200, 'last_seen': BOOT - 6900,
                 'count': 2, 'status': 'new', 'issue': None, 'sent_at': 0, 'sent_count': 0, 'error': ''}
        entry.update(changes)
        os.makedirs(os.path.join(self.state, 'queue'), exist_ok=True)
        self.reporter.store(entry)
        self.collect()
        return 'driver-absent' in self.kinds(), len(self.relay.received)

    def test_1627_a_first_install_that_waited_in_the_queue_is_not_sent(self):
        self.assertEqual(self.queued_before(), (False, 0))

    def test_1627_what_failed_before_that_start_is_sent(self):
        # the kernel's own word, or the early hook's, that the driver did not come up
        self.assertEqual(self.queued_before('[12] KLD octep.ko: depends on kernel - not available'), (True, 1))

    def test_1627_a_first_install_waits_while_the_driver_is_not_there(self):
        self.machine.attached = False
        self.assertTrue(self.queued_before()[0])

    def test_1627_one_of_this_start_is_not_taken_for_an_old_one(self):
        self.assertEqual(self.queued_before(last_seen=BOOT + 700), (True, 1))

    def test_a_module_installed_in_this_boot_waits_for_its_restart(self):
        self.install_this_boot()
        self.collect()
        self.assertNotIn('driver-absent', self.kinds())

    def test_a_module_that_was_there_at_boot_and_is_not_attached_is_reported(self):
        self.install_this_boot()
        earlier = BOOT - 600
        os.utime(os.path.join(self.root, 'boot/modules/octep.ko'), (earlier, earlier))
        self.collect()
        self.assertIn('driver-absent', self.kinds())

    def test_a_driver_that_attached_in_this_boot_and_is_gone_is_reported(self):
        self.install_this_boot()
        self.machine.dmesg += '[72] octep0: dp: oxp11 carries port tag 35328\n'
        self.collect()
        self.assertIn('driver-absent', self.kinds())

    def test_driver_absent_evidence_is_this_boot_s(self):
        # The message buffer outlives a reboot: the boot before, whose driver attached, is not
        # evidence for this one, whose driver did not.
        self.machine.dmesg = ('[90] octep0: attached; the boot before\n'
                              '---<<BOOT>>---\n[12] KLD octep.ko: depends on kernel - not available\n')
        evidence = self.driver_absent()
        self.assertTrue(any('KLD octep.ko' in line for line in evidence))
        self.assertFalse(any('the boot before' in line for line in evidence))

    def test_driver_absent_evidence_carries_the_early_hooks_console_lines(self):
        # The early boot hooks decide before syslog-ng runs, so what they said is on the console alone:
        # dmesg -a has it, plain dmesg does not (#1045).
        self.machine.dmesg = '---<<BOOT>>---\n[12] KLD octep.ko: depends on kernel - not available\n'
        # Stamped as OPNsense stamps the message buffer; rc.syshook's own lines and the other family's
        # hook are not evidence.
        self.machine.console = ('---<<BOOT>>---\n[12] KLD octep.ko: depends on kernel - not available\n'
                                ">>> Invoking early script 'npuctl'\n"
                                "[3] npuctl: OCTEON TX appliance - its MCP2210 reaches the coprocessor's boot flash, "
                                'not an NPU reset line; nothing to do\n'
                                '[4] npuep: no npuep.ko, nothing to load\n'
                                '[5] octep: no module at /boot/modules/octep.ko\n')
        evidence = self.driver_absent()
        self.assertTrue(any(line.startswith('[3] npuctl: OCTEON TX appliance') for line in evidence))
        self.assertTrue(any(line.startswith('[5] octep: no module') for line in evidence))
        self.assertTrue(any('KLD octep.ko' in line for line in evidence))
        self.assertFalse(any('Invoking' in line or 'npuep:' in line for line in evidence))

    def test_a_module_installed_in_this_boot_for_another_kernel_is_reported(self):
        self.install_this_boot('FreeBSD 15.1-RELEASE-p6 stable/26.7-n284176-c962f76493b6 SMP')
        self.collect()
        self.assertIn('driver-absent', self.kinds())

    def test_an_untested_model_is_not_held_against_a_driver_that_is_not_there(self):
        # #657, 2026-11-02 00:55 UTC: the XGS 2300 of #818 sent "the coprocessor could not be read"
        # from the boot its driver was installed in.
        real = self.machine.run
        self.reporter.run = lambda argv, timeout=10: (
            '202 octeontx rnd\n' if argv[-1].endswith('board.sh') else real(argv, timeout))
        looked = []
        fake = types.ModuleType('portcheck')
        fake.check = lambda: looked.append(1) or {
            'verdict': 'agrees', 'model': 'XGS 2300', 'assembly': 'AMDA0202-0002', 'lines': ['10 of 10']}
        sys.modules['portcheck'] = fake
        try:
            self.machine.attached = False
            self.assertEqual(self.reporter.from_untested_model(), [])
            self.assertEqual((looked, self.reporter.load('untested.json', {})), ([], {}))
            self.machine.attached = True
            found = self.reporter.from_untested_model()
            self.assertEqual(len(found), 1)
            self.assertIn('they agree', found[0]['summary'])
        finally:
            sys.modules.pop('portcheck', None)

    def test_a_model_without_a_driver_has_no_driver_to_miss(self):
        # board.sh's exit 2 (since 2026-12-02): a model of the range this project has no driver for - the
        # OCTEON TX2 and 98XX families, and TOPAZ and GR, which have no coprocessor at all - is not one
        # whose driver is absent, and a board it does not know ("untested") is not one either. Its report
        # names it by its system version, not as an assembly number.
        real = self.machine.run
        self.machine.attached = False
        for words, family in (('4500r3 octeontx2 nodriver', 'octeontx2'),
                              ('8500r1 octeontx2-98xx nodriver', 'octeontx2-98xx'),
                              ('118Wr1 topaz nodriver', 'topaz'), ('2380r1 gr nodriver', 'gr'),
                              ('209 untested', 'untested'), ('none untested', 'untested')):
            self.reporter.run = lambda argv, timeout=10, words=words: (
                words + '\n' if argv[-1].endswith('board.sh') else real(argv, timeout))
            self.assertEqual(self.reporter.from_driver(), [], words)
            self.collect()
            self.assertNotIn('driver-absent', self.kinds(), words)
            board = self.reporter.system_block()['board']
            self.assertEqual(board['family'], family)
            if 'nodriver' in words:
                self.assertEqual((board['assembly'], board['system_version']), ('', words.split()[0]))
                self.assertRegex(self.reporter.system_table(self.reporter.system_block()),
                                 r'\n\| Board \| vendor [A-Z]{3}, %s, system version %s, a model this project has no '
                                 r'driver for \|\n' % (re.escape(family), words.split()[0]))
            else:
                self.assertEqual(board['system_version'], '')
        # and the boards it drives are held to their driver as before
        self.reporter.run = real
        self.collect()
        self.assertIn('driver-absent', self.kinds())

    @staticmethod
    def look(verdict='agrees', bound='oxp1', link='active', extra=()):
        """A port check's answer, as portcheck.check() gives it, for one front port; `extra`, the agent's
        front tags the table does not have."""
        rows = [{'tag': 0x101, 'label': 'Port1', 'interface': bound, 'agent': verdict == 'agrees', 'link': link}]
        return {'verdict': verdict, 'model': 'XGS 2300', 'assembly': 'AMDA0202-0002',
                'lines': ['XGS 2300 (AMDA0202-0002), OCTEON TX', 'one port'], 'ports': rows, 'why': 'no_answer',
                'agent_front_tags_not_in_table': list(extra)}

    def untested(self, *looks):
        """The board taken as an untested model, and portcheck.check() giving these answers in turn."""
        real = self.machine.run
        self.reporter.run = lambda argv, timeout=10: (
            '202 octeontx rnd\n' if argv[-1].endswith('board.sh') else real(argv, timeout))
        answers = list(looks)
        fake = types.ModuleType('portcheck')
        fake.check = lambda: dict(answers.pop(0) if len(answers) > 1 else answers[0])
        sys.modules['portcheck'] = fake
        self.addCleanup(sys.modules.pop, 'portcheck', None)

    def port_checks(self, *looks):
        """from_untested_model in one boot after another, a port check's answer each, its state kept as
        collect() keeps it once the queue is saved; what each made."""
        made = []
        for look in looks:
            self.machine.boot += 60
            self.untested(look)
            made.append(len(self.reporter.from_untested_model()))
            self.reporter.queue_saved()
            # and a second look in the same boot makes nothing, as before
            self.assertEqual(self.reporter.from_untested_model(), [])
        return made

    def test_a_table_that_agrees_is_said_once_from_an_appliance(self):
        # #812: two owners' XGS 126s sent "they agree" from every boot, forty times between them.
        self.assertEqual(self.port_checks(
            self.look(),                            # the first agreement: the table confirmed
            self.look(link='no carrier'),           # the same table, a cable out: nothing new
            self.look(verdict='unread'),            # could not be read: a problem, said
            self.look(),                            # and what agreed before is still what agrees
            self.look(bound='oxp2'),                # another table agrees - after an update, say
            self.look(verdict='disagrees'),         # it disagrees: said
            self.look(bound='oxp2'),                # the same table agreeing again is not news
            self.look(bound='oxp2', extra=[0x105]), # the agent has a front tag the table has not: news
        ), [1, 0, 1, 0, 1, 1, 0, 1])

    def test_a_coprocessor_not_asked_is_asked_again_at_the_next_look(self):
        # #1337: an XGS 126w's first boot found the console another caller's, and its one look of the
        # boot was sent as "the coprocessor did not answer". Not asked: nothing sent, nothing kept, and
        # the next look of the same boot asks again and says what it finds. The board is the class's
        # OCTEON TX one: only the ARMADA check gives not_asked today, but the reporter takes it alike.
        self.machine.boot += 60
        busy = dict(self.look(verdict='not_asked'), why='console_busy')
        self.untested(busy, self.look())
        self.assertEqual(self.reporter.from_untested_model(), [])
        self.reporter.queue_saved()
        self.assertEqual(self.reporter.load('untested.json', {}), {})
        found = self.reporter.from_untested_model()
        self.assertEqual(len(found), 1)
        self.assertIn('they agree', found[0]['summary'])

    def test_a_disk_copied_into_another_appliance_says_its_agreement_there(self):
        # The state is the disk's: a second unit of the model booted from a copy has confirmed nothing.
        self.assertEqual(self.port_checks(self.look()), [1])
        copied = self.reporter.load('untested.json', {})
        self.assertTrue(copied.get('agreed'))
        own = self.reporter.appliance_id
        self.reporter.appliance_id = lambda: 'another-appliance'
        try:
            self.assertEqual(self.port_checks(self.look()), [1])
        finally:
            self.reporter.appliance_id = own
        self.assertEqual(self.port_checks(self.look()), [1])

    def test_an_agreement_is_not_lost_to_a_look_that_failed_after_it(self):
        self.untested(self.look())
        real = self.reporter.from_module
        failed = []

        def once():
            if not failed:
                failed.append(1)
                raise OSError('a later step of the look failed')
            return real()
        self.reporter.from_module = once
        with self.assertRaises(OSError):
            self.collect()
        self.assertNotIn('untested-model', self.kinds())
        self.assertEqual(self.reporter.load('untested.json', {}), {})
        self.collect()
        self.assertIn('untested-model', self.kinds())
        self.assertTrue(self.reporter.load('untested.json', {}).get('agreed'))
        entry = next(e for e in self.reporter.entries().values() if e['kind'] == 'untested-model')
        self.assertIn('they agree', entry['summary'])

    @staticmethod
    def behind_the_switch(why=None):
        """portcheck.check()'s answer on an XGS 107w (#880), whose front ports are all behind the switch:
        its coprocessor answered with its link to the switch alone - or, given `why`, could not be read."""
        head = "XGS 107w (AMDA0200-0004), ARMADA: added from the vendor's files, untested"
        if why:
            return {'verdict': 'unread', 'why': why, 'model': 'XGS 107w', 'assembly': 'AMDA0200-0004',
                    'family': 'armada', 'ports': [],
                    'lines': [head, "the coprocessor did not answer: the coprocessor's console shows no Linux "
                                    'prompt; nothing was sent']}
        return {'verdict': 'switch_only', 'model': 'XGS 107w', 'assembly': 'AMDA0200-0004', 'family': 'armada',
                'ports': [{'tag': 0, 'eth': 'eth0', 'mac': 'CP0 eth0', 'address': '0:0', 'switch_link': True}],
                'lines': [head, 'coprocessor port 0 (eth0, CP0 eth0 = 0:0): the link to the switch',
                          "the coprocessor answered, and its network agent lists only its link to the switch "
                          "(num_of_ports 1): every front port of this model is behind the switch, and this check "
                          "compares only the coprocessor's own"]}

    def test_a_model_whose_ports_are_all_behind_the_switch_says_so_once_and_not_as_unread(self):
        # #880, #1177: an XGS 107w's and an XGS 107's coprocessor answered with its link to the switch
        # alone, all it has, and every boot filed that as "unread" - a coprocessor that did not answer.
        self.machine.boot += 60
        self.untested(self.behind_the_switch())
        found = self.reporter.from_untested_model()
        self.assertEqual(len(found), 1)
        said = found[0]
        self.assertEqual(said['signature'], 'untested model AMDA0200-0004 switch_only')
        self.assertIn('port by port: the coprocessor answered, and lists only its link to the switch - every '
                      'front port of this model is behind the switch, which this check does not compare.',
                      said['summary'])
        self.assertIn('all behind the switch', said['title'])
        for words in ('did not answer', 'could not be read', 'they agree', 'unread'):
            self.assertNotIn(words, said['summary'] + said['title'])
        # its own issue, not the one a coprocessor that did not answer went to
        fp = self.reporter.fingerprint
        self.assertNotEqual(fp('os-xgs-npu', 'untested-model', said['signature'], said['key']),
                            fp('os-xgs-npu', 'untested-model', 'untested model AMDA0200-0004 unread', 'AMDA0200-0004'))
        self.reporter.queue_saved()
        # once from an appliance: every boot after finds the same and says nothing of it, a boot whose
        # coprocessor did not answer between them is said as before, and the same answer after it is not news
        self.assertEqual(self.port_checks(self.behind_the_switch(), self.behind_the_switch(),
                                          self.behind_the_switch('no_answer'), self.behind_the_switch()),
                         [0, 0, 1, 0])
        self.assertEqual(self.reporter.load('untested.json', {}).get('agreed'), None)
        # another appliance the disk was copied into says it there too
        own = self.reporter.appliance_id
        self.reporter.appliance_id = lambda: 'another-appliance'
        try:
            self.assertEqual(self.port_checks(self.behind_the_switch()), [1])
        finally:
            self.reporter.appliance_id = own

    def test_a_model_behind_the_switch_sends_one_report_and_no_daily_repeat(self):
        # One report in all, across boots and days; the same model's coprocessor not answering is
        # reported at each boot and mentioned again once a day, as before; and so is the switch link alone
        # from a model with front ports on the coprocessor's own MACs, a list without them.
        xgs126 = {'verdict': 'unread', 'why': 'no_front_ports', 'model': 'XGS 126', 'assembly': 'AMDA0201-0001',
                  'family': 'armada', 'ports': [],
                  'lines': ["XGS 126 (AMDA0201-0001), ARMADA: added from the vendor's files, untested",
                            "the coprocessor answered, and its network agent's list of its ports has only its link "
                            "to the switch, no front port (num_of_ports 1)"]}
        for answer, reports, sent in ((self.behind_the_switch(), 1, 1), (self.behind_the_switch('no_answer'), 3, 3),
                                      (xgs126, 3, 3)):
            self.relay.received.clear()
            self.reporter.save('untested.json', {})
            for entry in self.reporter.entries().values():
                os.unlink(os.path.join(self.reporter.QUEUE, entry['id'] + '.json'))
            self.untested(answer)
            for n in range(3):
                self.machine.boot = BOOT + 60 * n
                self.collect()
                for entry in self.reporter.entries().values():
                    entry['sent_at'] -= self.reporter.RESEND_AFTER		# a day later, each time
                    self.reporter.store(entry)
            rows = [r for r in self.reporter.listing()['rows'] if r['kind'] == 'untested-model']
            self.assertEqual([r['count'] for r in rows], [reports], answer['verdict'])
            self.assertEqual(len([d for d in self.relay.received if d['kind'] == 'untested-model']), sent,
                             answer['verdict'])

    def test_the_driver_s_reading_of_the_coprocessor_s_software(self):
        read = self.reporter.driver_reading
        none = 'read by the driver as no vendor version it knows'
        unplaced = 'the driver has not placed its command numbering'
        self.assertEqual(read(None, None), '')
        self.assertEqual(read('', '0'), '')
        self.assertEqual(read('21', '0'), 'read by the driver as vendor version 21')
        self.assertEqual(read('23', '1'), 'read by the driver as vendor version 23')
        self.assertEqual(read('0', '1'), none + '; commands 36 to 45 sent 1 higher, none from 46 on')
        self.assertEqual(read('0', '0'), none + '; commands 36 to 45 sent as numbered, none from 46 on')
        # generation 0 and shift -1 is also every driver's state before it has read the platform block
        self.assertEqual(read('0', '-1'), unplaced + '; no command from 36 on is sent')
        self.assertEqual(read('0', None), unplaced)

    def test_a_report_says_how_the_driver_reads_the_coprocessor_s_software(self):
        # #812, 2026-11-07: an owner's XGS 126 reported vendor build 20.0.0.222, a version the driver
        # has no row for; the report did not say how the driver had taken it.
        self.write('/var/db/os-xgs-npu/coprocessor.json', json.dumps({'at': 1, 'software': {
            'sfversion': '20.0.0.222', 'fastpath': {'build': '43e1f0dc', 'kind': 'PROD'},
            'generation': '21', 'cmd_shift': '0'}}))
        table = self.reporter.system_table({'coprocessor': {'software': self.reporter.coprocessor_software()}})
        row = next(line for line in table.splitlines() if 'Coprocessor software' in line)
        self.assertIn('vendor build 20.0.0.222, fast path 43e1f0dc (PROD), read by the driver as vendor version 21',
                      row)

    def test_a_report_carries_the_coprocessor_s_memory_errors_and_its_u_boot_check(self):
        # svc-5-09, 2026-11-14: the EDAC counters health.py keeps, and a U-Boot that does not match.
        self.write('/var/db/os-xgs-npu/coprocessor.json', json.dumps({'at': 1, 'software': {
            'sfversion': '22.0.2.546', 'uboot_check': {'state': 'other_sdk', 'flash': '2019.10-10.21.01',
                                                        'expected_sdk': '10.22.03'}}}))
        self.write('/var/db/os-xgs-npu/health.json', json.dumps({'at': 1, 'uptime_s': 7300,
                                                                  'edac': {'counters': 19, 'corrected': 3, 'uncorrected': 0}}))
        table = self.reporter.system_table({'coprocessor': {'software': self.reporter.coprocessor_software(),
                                                            'memory_errors': self.reporter.coprocessor_memory()}})
        row = next(line for line in table.splitlines() if 'Coprocessor software' in line)
        self.assertIn("U-Boot in the flash 2019.10-10.21.01, not from the running copy's SDK 10.22.03", row)
        row = next(line for line in table.splitlines() if 'Coprocessor memory errors' in line)
        self.assertIn('3 corrected, 0 uncorrected (19 counters, the coprocessor up 2 h)', row)
        self.write('/var/db/os-xgs-npu/health.json', json.dumps({'at': 1, 'edac': {'counters': 0, 'corrected': 0,
                                                                                    'uncorrected': 0}}))
        self.assertEqual(self.reporter.coprocessor_memory(), 'not read on this model')

    def test_failed_update(self):
        self.write('/var/db/os-xgs-npu/update/apply.json',
                   json.dumps({'status': 'failed', 'message': 'the build <b>failed</b>', 'target': 'abcdef1234567890'}))
        self.write('/var/db/os-xgs-npu/update/apply.log', 'cc: error: x\nmake: stopped\n')
        self.collect()
        rows = self.reporter.listing()['rows']
        self.assertIn(('os-xgs-npu', 'update-failed'), [(r['part'], r['kind']) for r in rows])

    def test_a_failed_download_is_one_sighting_and_keeps_its_reason(self):
        """#971: one failed attempt was "seen 7 time(s)" - once a collect - and its title had lost why."""
        apply = {'status': 'failed', 'sha': '40492ce5e6420000', 'started_at': 1793595300,
                 'finished_at': 1793595310,
                 'message': 'the download failed: <urlopen error [Errno 51] Network is unreachable>'}
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(apply))
        self.write('/var/db/os-xgs-npu/update/apply.log', 'the download failed\n')
        for _ in range(3):
            self.collect()
        rows = [r for r in self.reporter.listing()['rows'] if r['kind'] == 'update-failed']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['count'], 1)
        self.assertIn('Network is unreachable', rows[0]['title'])
        apply.update(started_at=1793597100, finished_at=1793597110)		# a second attempt, failed too
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(apply))
        self.collect()
        rows = [r for r in self.reporter.listing()['rows'] if r['kind'] == 'update-failed']
        self.assertEqual(rows[0]['count'], 2)

    def test_failed_updates_are_one_problem_a_cause(self):
        """#1403: the signature of a failed update was "update failed <commit>", and normalise() drops the
        commit, so every failed update was one problem whatever its cause: on 2026-12-21 a driver that was
        not rebuilt was noted on #971, a download that had failed, closed."""
        def failed(sha, at, message):
            self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(
                {'status': 'failed', 'sha': sha, 'started_at': at, 'finished_at': at + 60, 'message': message}))
            self.collect()
            return sorted((r['id'], r['count']) for r in self.reporter.listing()['rows'] if r['kind'] == 'update-failed')
        self.write('/var/db/os-xgs-npu/update/apply.log', 'the end of the update\n')
        download = failed('40492ce5e6420000', 1793595300,
                          'the download failed: <urlopen error [Errno 51] Network is unreachable>')
        self.assertEqual(len(download), 1)
        driver = ('install/install.sh installed everything but the driver: its build failed '
                  '(/var/db/os-xgs-npu/install-build.log says why), so the driver that runs is the one from before')
        two = failed('da6aa0bf9ae10000', 1793681700, driver)
        self.assertEqual(len(two), 2)
        # the same cause in an update to another release is a repeat of it
        three = failed('f0aca784d3800000', 1793768100, driver)
        self.assertEqual(len(three), 2)
        self.assertEqual(sorted(count for _, count in three), [1, 2])
        # what names a cause: the words before its details, a release's tag out, an error's type kept
        cause = self.reporter.update_cause
        self.assertEqual(cause('the download failed: timed out (tried 3 times)'), 'the download failed')
        self.assertEqual(cause('the manifest of v0.2.0-alpha.4.3 could not be read (HTTP Error 404); nothing'),
                         cause('the manifest of v0.2.0-alpha.5 could not be read (timed out); nothing'))
        self.assertNotEqual(cause('the update stopped on an error: KeyError: sha'),
                            cause('the update stopped on an error: OSError: [Errno 28] No space left'))
        self.assertEqual(cause(self.reporter.STOPPED_MESSAGE),
                         cause('the update stopped before it finished - the appliance restarted under it, or '
                               'it was stopped - and nothing after that step was done; check for updates'))

    def test_a_driver_not_rebuilt_carries_the_build_logs_end(self):
        # #1417: the update's log carried the build log's last four lines, but its own last 30 did not
        # reach them, ten plugins' lines coming after; the report said only that the build log says why
        self.write('/var/db/os-xgs-npu/update/apply.log', '\n'.join(
            ['   THE BUILD FAILED - the module in /boot/modules is untouched and still the last good one.'] +
            ['   os-plugin%d: updated v1.0.2' % i for i in range(40)]) + '\n')
        self.write('/var/db/os-xgs-npu/install-build.log',
                   'kernel-follow: building npuep.ko here from the kernel\'s sources\n\n'
                   'no sources for 650e2eeef125 here, and NONET=1 forbids fetching them.\n')
        driver = ('install/install.sh installed everything but the driver: its build failed '
                  '(/var/db/os-xgs-npu/install-build.log says why), so the driver that runs is the one from before')
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(
            {'status': 'failed', 'sha': 'f236a0b3e9440000', 'started_at': 1793595300, 'finished_at': 1793595900,
             'message': driver}))
        self.collect()
        row = next(r for r in self.reporter.listing()['rows'] if r['kind'] == 'update-failed')
        evidence = self.reporter.entries()[row['id']]['evidence']
        self.assertIn('/var/db/os-xgs-npu/install-build.log, its last 2 lines:', evidence)
        self.assertIn('  no sources for 650e2eeef125 here, and NONET=1 forbids fetching them.', evidence)
        # the update's own last lines are all still there, before the build log's
        self.assertIn('   os-plugin39: updated v1.0.2', evidence)
        self.assertIn('   os-plugin10: updated v1.0.2', evidence)
        self.assertLess(evidence.index('   os-plugin39: updated v1.0.2'),
                        evidence.index('/var/db/os-xgs-npu/install-build.log, its last 2 lines:'))
        # a failed download says nothing of the build log
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(
            {'status': 'failed', 'sha': 'f236a0b3e9440000', 'started_at': 1793682000, 'finished_at': 1793682060,
             'message': 'the download failed: timed out'}))
        self.collect()
        row = next(r for r in self.reporter.listing()['rows']
                   if r['kind'] == 'update-failed' and 'download' in r['title'])
        evidence = self.reporter.entries()[row['id']]['evidence']
        self.assertFalse([line for line in evidence if 'install-build.log' in line])

    def test_a_hand_made_cron_job_is_named_whatever_number_of_stray_files_come_before_it(self):
        # #1379: a hand copy and a hand-made cron job put beside 54 hand backups of earlier work in the
        # plugin's folders. The backups took the twenty names, and the cron job, a leftover that runs,
        # was only counted among the rest.
        import hashlib
        written = '/usr/local/opnsense/scripts/xgs/status.py'
        self.write(written, 'print("status")\n')
        self.write('/usr/local/share/os-xgs-npu/manifest.sha256', '%s %s\n' % (
            hashlib.sha256(b'print("status")\n').hexdigest(), written))
        self.write('/usr/local/share/os-xgs-npu/manifest.sources',
                   '%s\tsrc/opnsense/scripts/xgs/status.py\n' % written)
        for n in range(54):
            self.write('/usr/local/opnsense/scripts/xgs/a-%02d.py.before-lab' % n, 'by hand\n')
        self.write('/usr/local/opnsense/scripts/xgs/lab-hand.py', 'by hand\n')
        os.makedirs(os.path.join(self.root, 'usr/local/etc/cron.d'))
        self.write('/usr/local/etc/cron.d/xgs-lab-extra', '*/5 * * * * root /bin/true\n')
        got = self.reporter.modified_files()
        named = [name for name in got if name.endswith(' (not from the installer)')]
        self.assertEqual(len(named), 20)
        self.assertEqual(named[0], '/usr/local/etc/cron.d/xgs-lab-extra (not from the installer)')
        self.assertEqual(got[-1], 'and 36 more not from the installer')
        # and in the system block a report carries
        self.assertIn('/usr/local/etc/cron.d/xgs-lab-extra (not from the installer)',
                      self.reporter.system_table(self.reporter.system_block()))
        # the folders' files fill what the leftovers that run leave of the twenty, in the order they had
        self.assertEqual(named[1:], ['/usr/local/opnsense/scripts/xgs/a-%02d.py.before-lab (not from the installer)'
                                     % n for n in range(19)])
        # with no stray file in the folders, the cron job and the hand copy are both named, nothing counted
        for n in range(54):
            os.remove(os.path.join(self.root, 'usr/local/opnsense/scripts/xgs/a-%02d.py.before-lab' % n))
        self.assertEqual(self.reporter.modified_files(),
                         ['/usr/local/etc/cron.d/xgs-lab-extra (not from the installer)',
                          '/usr/local/opnsense/scripts/xgs/lab-hand.py (not from the installer)'])

    def test_an_update_the_appliance_restarted_under_is_told_as_one(self):
        # #1237: an update left "running" by a restart under it was called failed only once XGS: Updates
        # was opened, and a report sent before that named the files it had copied as modified, under
        # the release from before, with nothing about the update
        sha = '0123456789abcdef0123456789abcdef01234567'
        apply = {'status': 'running', 'pid': 4242, 'sha': sha, 'started_at': BOOT - 600}
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(apply))
        self.write('/var/db/os-xgs-npu/update/check.json',
                   json.dumps({'target': {'sha': sha, 'tag': 'v0.2.0-alpha.3.1'}}))
        self.write('/var/db/os-xgs-npu/update/apply.log', 'installing the files\n')

        def row():
            return next(line for line in self.reporter.system_table(self.reporter.system_block()).splitlines()
                        if line.startswith('| os-xgs-npu |'))
        self.assertEqual(self.reporter.update_unfinished(),
                         {'sha': sha[:12], 'tag': 'v0.2.0-alpha.3.1', 'started_at': BOOT - 600})
        self.assertIn('| os-xgs-npu | 016abe9a1b2c 2026-10-17 (update); an update to v0.2.0-alpha.3.1 (%s) started %s '
                      'and did not finish |' % (sha[:12], self.reporter.iso(BOOT - 600)), row())
        # reported once as the failed update it is, however many looks find it
        for _ in range(2):
            self.collect()
        rows = [r for r in self.reporter.listing()['rows'] if r['kind'] == 'update-failed']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['count'], 1)
        # the title says it whole, within the 100 characters a title keeps of its message
        self.assertEqual(rows[0]['title'], 'update to %s failed: the update stopped before it finished - '
                                           'the appliance restarted under it' % sha[:12])
        self.assertIn('nothing after the step it was at was done', self.reporter.entries()[rows[0]['id']]['summary'])
        # its page then calls it failed, as update.py's settled() does: the same attempt, not a second
        apply.update(status='failed', finished_at=BOOT + 60,
                     message='the update stopped before it finished - the appliance restarted under it, '
                             'or it was stopped - and nothing after that step was done')
        del apply['pid']
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(apply))
        self.collect()
        rows = [r for r in self.reporter.listing()['rows'] if r['kind'] == 'update-failed']
        self.assertEqual([r['count'] for r in rows], [1])
        self.assertIsNone(self.reporter.update_unfinished())
        self.assertNotIn('did not finish', row())
        # a record of this boot is an update that may still be running: neither said nor reported
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(
            {'status': 'running', 'pid': 4243, 'sha': sha, 'started_at': BOOT + 120}))
        self.assertIsNone(self.reporter.update_unfinished())
        self.assertEqual(self.reporter.from_update({}), [])
        # a check that named another commit gives no release: the commit alone
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(dict(apply, status='running')))
        self.write('/var/db/os-xgs-npu/update/check.json',
                   json.dumps({'target': {'sha': 'f' * 40, 'tag': 'v0.2.0-alpha.4'}}))
        self.assertEqual(self.reporter.update_unfinished()['tag'], '')
        self.assertIn('; an update to %s started' % sha[:12], row())
        # the records are read before a report says anything of them: a release name that is not one
        # gives none, and a commit that is not one or a start that is not a time gives no stopped update
        self.write('/var/db/os-xgs-npu/update/check.json',
                   json.dumps({'target': {'sha': sha, 'tag': 'v0.2.0 <b>alpha</b>'}}))
        self.assertEqual(self.reporter.update_unfinished()['tag'], '')
        self.write('/var/db/os-xgs-npu/update/apply.json',
                   json.dumps(dict(apply, status='running', sha='not a commit')))
        self.assertIsNone(self.reporter.update_unfinished())
        self.assertEqual(self.reporter.from_update({}), [])
        self.write('/var/db/os-xgs-npu/update/apply.json',
                   json.dumps(dict(apply, status='running', started_at='yesterday')))
        self.assertIsNone(self.reporter.update_unfinished())

    def test_a_clock_stepped_forward_does_not_make_a_running_update_stopped(self):
        # #1391: a clock stepped forward within this boot moved kern.boottime past the start of an update
        # that still runs, and the reporter read it as one that stopped before this boot. update.py's
        # settled() leaves a record alone while the apply lock is held; the reporter must do the same.
        import fcntl
        sha = '0123456789abcdef0123456789abcdef01234567'
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(
            {'status': 'running', 'pid': 4242, 'sha': sha, 'started_at': BOOT - 600}))
        self.machine.step(1200)				# the boot is now after the update's start
        handle = open(os.path.join(self.root, 'var/db/os-xgs-npu/update/apply.lock'), 'a')
        fcntl.flock(handle, fcntl.LOCK_EX)		# the update holds its lock: it runs
        try:
            self.assertIsNone(self.reporter.update_unfinished())
            self.assertEqual(self.reporter.from_update({}), [])
        finally:
            handle.close()
        # the lock let go, the record is an update that stopped before this boot, as before
        self.assertEqual(self.reporter.update_unfinished()['sha'], sha[:12])
        # runs_this_boot() as update.py's: a record of this boot whose process is there runs; one started
        # before the boot time, as this one, does not by it (the lock is what holds it then)
        self.assertTrue(self.reporter.runs_this_boot({'pid': os.getpid()}))
        self.assertFalse(self.reporter.runs_this_boot({'pid': os.getpid(), 'started_at': BOOT - 600}))
        self.assertFalse(self.reporter.runs_this_boot({'pid': 0}))
        # a status check creates no lock file where there is none
        lock = os.path.join(self.root, 'var/db/os-xgs-npu/update/apply.lock')
        if os.path.exists(lock):
            os.remove(lock)
        self.write('/var/db/os-xgs-npu/update/apply.json', json.dumps(
            {'status': 'running', 'pid': 4242, 'sha': sha, 'started_at': BOOT - 600}))
        self.assertEqual(self.reporter.update_unfinished()['sha'], sha[:12])
        self.assertFalse(os.path.exists(lock))

    def test_unexpected_reset_is_found_at_boot_and_a_clean_one_is_not(self):
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.write(self.log, self.line(13, 'dhcp6c', 'Sending Solicit on oxp3',
                                       time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(BOOT - 120))), 'a')
        self.reporter.collect(at_boot=True)
        rows = self.reporter.listing()['rows']
        reset = [r for r in rows if r['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        entry = self.reporter.entries()[reset[0]['id']]
        self.assertIn('lost power', entry['summary'])
        self.assertTrue(any('Solicit' in line for line in entry['evidence']))
        # the next boot, after an orderly shutdown
        os.makedirs(self.state, exist_ok=True)
        with open(os.path.join(self.state, 'clean-shutdown'), 'w') as handle:
            handle.write('%d\n' % (BOOT - 50))
        before = len(self.reporter.listing()['rows'])
        self.reporter.save('boots.json', {'last_boot': BOOT - 100})
        self.reporter.collect(at_boot=True)
        self.assertEqual(len(self.reporter.listing()['rows']), before)

    @staticmethod
    def shutdown_record(when):
        """A shutdown as last -y prints it: in local time, the year before the time, to the minute."""
        tm = time.localtime(when)
        return 'shutdown time                              %s %s %2d %d %02d:%02d\n' % (
            ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')[tm.tm_wday],
            ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')[tm.tm_mon - 1],
            tm.tm_mday, tm.tm_year, tm.tm_hour, tm.tm_min)

    def test_the_shutdown_before_a_boot_is_not_its_end(self):
        # A boot that ended in a crash has no shutdown record; the newest one is the shutdown that ended
        # the boot before it, from moments before its start, and last(1) prints it to the minute. Until
        # 2026-11-06 a record up to a minute before the boot's start still counted as its orderly end,
        # and the crash went unreported.
        minute = (BOOT - 3600) // 60 * 60
        for started, record in ((minute + 40, minute + 15),	# in the minute the crashed boot started
                                (minute, minute - 30)):		# the minute before one that started on it
            self.machine.last = self.shutdown_record(record)
            self.reporter.save('boots.json', {'last_boot': started})
            self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'],
                             self.machine.last)
        # the boot's own shutdown, in a minute after the one it started in, is its orderly end as before
        for started, record in ((minute + 40, minute + 40 + 3000), (minute, minute + 60)):
            self.machine.last = self.shutdown_record(record)
            self.reporter.save('boots.json', {'last_boot': started})
            self.assertEqual(self.reporter.from_reset(), [], self.machine.last)

    def test_unexpected_reset_evidence_leaves_out_other_programs_lines(self):
        # 2026-11-06: the names an owner chose - a gateway's, a user's - came in with other programs'
        # lines (#601); only the kernel's, the logger's, devices', address clients' and ours are kept.
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        before = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(BOOT - 120))
        self.write(self.log, ''.join([
            self.line(13, 'dhcp6c', 'Sending Solicit on oxp3', before),
            self.line(13, 'sshd', 'Accepted publickey for alice from 192.0.2.9 port 51234', before),
            self.line(13, 'dpinger', 'MY_HOME_WAN_GW 192.0.2.1: Alarm latency 0us stddev 0us loss 100%', before),
            self.line(13, 'kernel', '<6>[4021] oxp3: link state changed to DOWN', before),
            self.line(13, 'xgs-watchdog', 'feeding the watchdog', before),
        ]), 'a')
        self.reporter.collect(at_boot=True)
        reset = [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        evidence = '\n'.join(reset[0]['evidence'])
        for kept in ('Solicit', 'link state changed', 'feeding the watchdog'):
            self.assertIn(kept, evidence)
        for gone in ('alice', 'MY_HOME_WAN_GW', 'sshd', 'dpinger'):
            self.assertNotIn(gone, evidence)

    def test_unexpected_reset_names_what_the_chipset_recorded(self):
        # As 06-xgs-reset-reason keeps it: the watchdog's bit, a reboot's, and one with no meaning.
        kept = {'boot': BOOT, 'value': '0x02080800', 'bits': [
            {'bit': 11, 'reason': 'no published meaning'},
            {'bit': 19, 'reason': 'software wrote 0x6 to port 0xCF9, as a reboot does'},
            {'bit': 25, 'reason': 'the hardware watchdog expired'}]}
        self.write('/var/db/os-xgs-npu/reset-reason.json', json.dumps(kept))
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        reset = [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        self.assertIn('the hardware watchdog expired', reset[0]['summary'])
        self.assertIn('0x02080800', reset[0]['evidence'][0])
        # the named bits are in the fingerprint: a watchdog reset and a sync flood are two problems
        self.assertEqual(reset[0]['id'], self.reporter.fingerprint(
            'os-xgs-npu', 'unexpected-reset', 'unexpected reset cold bits 19,25'))
        # a record kept at another boot says nothing about this one
        self.assertIsNone(self.reporter.reset_reason(BOOT + 600))
        # with the watchdog's bit beside the reboot's, the reset was the hardware's, as before
        self.assertIn('lost power or was reset by its hardware', reset[0]['summary'])

    def test_a_restart_by_software_with_the_buffer_lost_is_not_called_a_loss_of_power(self):
        # #601, an XGS 136r2: bits 11 and 19 alone at each of thirteen restarts, the message buffer
        # never kept, and each report said the machine had lost power or been reset by its hardware.
        kept = {'boot': BOOT, 'value': '0x00080800', 'bits': [
            {'bit': 11, 'reason': 'no published meaning'},
            {'bit': 19, 'reason': 'software wrote 0x6 to port 0xCF9, as a reboot does'}]}
        self.write('/var/db/os-xgs-npu/reset-reason.json', json.dumps(kept))
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        reset = self.reporter.from_reset()
        self.assertEqual(len(reset), 1)
        self.assertIn('recorded a restart by software, not a loss of power', reset[0]['summary'])
        self.assertIn('no shutdown recorded before it, and no dump reached ada0p3', reset[0]['summary'])
        self.assertNotIn('lost power or was reset by its hardware', reset[0]['summary'])
        # the same problem as before: the fingerprint is the one its reports were filed under
        self.assertEqual(reset[0]['signature'], 'unexpected reset cold bits 19')

    def looked_at(self, when):
        """The problem reporter's last look, as summary.json's time keeps it."""
        self.reporter.save('summary.json', {'mode': 'automatic'})
        os.utime(os.path.join(self.state, 'summary.json'), (when, when))

    def test_a_reset_says_when_the_boot_that_ended_last_wrote(self):
        # #601, an XGS 136r2: some restarts came within two minutes of the system log's last line, some
        # after a day or two in which it wrote nothing at all, and the reports did not tell them apart.
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.write(self.log, ''.join([
            self.line(13, 'dhcp6c', 'Sending Solicit on oxp3', self.stamp(BOOT - 900)),
            self.line(13, 'sshd', 'Accepted publickey for alice from 192.0.2.9 port 51234', self.stamp(BOOT - 100))]), 'a')
        self.looked_at(BOOT - 280)
        reset = self.reporter.from_reset()
        self.assertEqual(len(reset), 1)
        summary = reset[0]['summary']
        # the last line of any program, by its time alone: not its words, nor the program's name
        self.assertIn('the system log at %s, 1 min before the next boot began' % self.reporter.iso(BOOT - 100), summary)
        self.assertIn('five-minute look at %s, 4 min before it' % self.reporter.iso(BOOT - 280), summary)
        for gone in ('alice', 'sshd', '192.0.2.9'):
            self.assertNotIn(gone, summary)
        # the fingerprint is the one it was: the time is said, not filed as another problem
        self.assertEqual(reset[0]['signature'], 'unexpected reset cold')

    def test_a_reset_after_a_silence_of_days_says_so(self):
        # The boot began three days ago and wrote its last line two days ago, in the day file before
        # the one in use; no file for the day between, as on #601 (2026-11-21).
        started, last = BOOT - 3 * 86400, BOOT - 2 * 86400 - 3000
        self.reporter.save('boots.json', {'last_boot': started})
        self.write('/var/log/system/system_20261016.log', ''.join([
            self.line(13, 'kernel', 'oxp3: link state changed to UP', self.stamp(started + 60)),
            self.line(13, 'dhcp6c', 'Sending Renew on oxp3', self.stamp(last))]))
        self.looked_at(last + 120)
        summary = self.reporter.from_reset()[0]['summary']
        self.assertIn('the system log at %s, 48 h 50 min before the next boot began' % self.reporter.iso(last), summary)
        self.assertIn('five-minute look at %s, 48 h 48 min before it' % self.reporter.iso(last + 120), summary)

    def test_what_the_boot_that_ended_did_not_write_is_said_and_this_boots_look_is_left_out(self):
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        # no line of the system log in that boot, and summary.json from a boot before it
        self.looked_at(BOOT - 7200)
        summary = self.reporter.from_reset()[0]['summary']
        self.assertIn('the system log holds no line of that boot', summary)
        self.assertIn('no five-minute look of the problem reporter in that boot', summary)
        # a look in this boot before the one at boot saved summary.json again: it says nothing of that boot
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.looked_at(BOOT + 30)
        summary = self.reporter.from_reset()[0]['summary']
        self.assertNotIn('five-minute look', summary)
        self.assertIn('the system log holds no line of that boot', summary)

    def test_each_unread_boot_says_when_it_last_wrote(self):
        self.reporter.save('boots.json', {'last_boot': BOOT - 7200})
        self.started(BOOT - 3600)
        self.write(self.log, ''.join([
            self.line(13, 'kernel', 'the boot looked at last ends', self.stamp(BOOT - 5400)),
            self.line(13, 'kernel', 'the boot gone before its look ends', self.stamp(BOOT - 3000))]), 'a')
        self.looked_at(BOOT - 5500)
        unread, last = self.reporter.from_reset()
        self.assertEqual(unread['signature'], 'unexpected reset unread')
        self.assertIn('the system log at %s, 30 min before the next boot began' % self.reporter.iso(BOOT - 5400),
                      unread['summary'])
        self.assertIn('five-minute look at %s, 31 min before it' % self.reporter.iso(BOOT - 5500), unread['summary'])
        self.assertIn('the system log at %s, 50 min before the next boot began' % self.reporter.iso(BOOT - 3000),
                      last['summary'])
        self.assertIn('no five-minute look of the problem reporter in that boot', last['summary'])

    def test_a_next_boot_whose_clock_lost_its_time_gives_no_time_between(self):
        # #1454: an XGS 107r1's clock read 2020-07-01 as it booted. A boot that follows one by a set clock
        # begins years before it by that clock, and the report said that the log held no line of that boot.
        lost = int(datetime.datetime(2020, 7, 1, 0, 0, 10, tzinfo=datetime.timezone.utc).timestamp())
        said = 'by a clock not set yet'

        def summary(previous, boot):
            self.reporter.save('boots.json', {'last_boot': previous})
            self.machine.boot = boot
            reset = self.reporter.from_reset()
            self.assertEqual(len(reset), 1)
            return reset[0]['summary'], reset[0]['evidence']
        self.write('/var/log/system/system_20200701.log', self.line(6, 'kernel', 'this boot', self.stamp(lost + 5)))
        self.write(self.log, self.line(6, 'kernel', 'that boot goes', self.stamp(BOOT - 130)), 'a')
        self.looked_at(BOOT - 200)
        text, evidence = summary(BOOT - 3600, lost)
        self.assertIn('clock: the system log at %s; the problem reporter\'s five-minute look at %s. The next boot '
                      'began %s, so how long' % (self.reporter.iso(BOOT - 130), self.reporter.iso(BOOT - 200), said), text)
        self.assertNotIn('before the next boot began', text)
        self.assertIn('that boot goes', '\n'.join(evidence))
        self.assertNotIn('this boot', '\n'.join(evidence))
        # this boot's own look saved summary.json by its own clock: it says nothing of that boot
        self.looked_at(lost + 30)
        text, _ = summary(BOOT - 3600, lost)
        self.assertIn('the system log at %s. The next boot began %s' % (self.reporter.iso(BOOT - 130), said), text)
        self.assertNotIn('five-minute look', text)
        # that boot began by such a clock itself: a line's time does not say which boot it is of. No
        # shutdown is on record: one of any day since 2020 is taken for that boot's end (clean_since())
        self.machine.last = ''
        for boot in (BOOT, lost + 60, lost - 60):
            text, _ = summary(lost, boot)
            self.assertIn('When that boot wrote last cannot be told: it began ' + said, text)
            self.assertNotIn('What that boot wrote last', text)
        # and a clock put back between the two starts, both set
        text, _ = summary(BOOT, BOOT - 600)
        self.assertIn('cannot be told: the next boot began by an earlier clock than it did', text)

    def test_the_boot_before_a_long_loop_is_judged_up_to_the_loop_s_first(self):
        # The last boot looked at ends, and seventy after it go before their look, an hour apart: until
        # this change that boot was judged up to the twentieth from the last, by the lines of others.
        loop = [BOOT - 3 * 86400 + i * 3600 for i in range(70)]
        self.reporter.save('boots.json', {'last_boot': loop[0] - 5 * 3600})
        self.started(*loop)
        for when, text in [(loop[0] - 40, 'the boot looked at last ends')] + [(b + 60, 'a boot of the loop') for b in loop]:
            self.write(time.strftime('/var/log/system/system_%Y%m%d.log', time.localtime(when)),
                       self.line(6, 'kernel', text, self.stamp(when)), 'a')
        problems = self.reporter.from_reset()
        self.assertEqual(len(problems), self.reporter.UNREPORTED_KEEP + 1)
        first = problems[0]
        self.assertIn('The boot that started at %s ended' % self.reporter.iso(loop[0] - 5 * 3600), first['summary'])
        self.assertIn('which started at %s, went too' % self.reporter.iso(loop[0]), first['summary'])
        self.assertIn('the system log at %s, 40 s before the next boot began' % self.reporter.iso(loop[0] - 40),
                      first['summary'])
        self.assertEqual([line.split(': ', 1)[1] for line in first['evidence']], ['the boot looked at last ends'])
        # and the last of the loop, each up to the one after it, as before
        for problem, started in zip(problems[1:], loop[-self.reporter.UNREPORTED_KEEP:]):
            self.assertIn('The boot that started at %s ended' % self.reporter.iso(started), problem['summary'])
            self.assertIn('the system log at %s' % self.reporter.iso(started + 60), problem['summary'])
            self.assertEqual([line.split(': ', 1)[1] for line in problem['evidence']][-1:], ['a boot of the loop'])

    def test_a_panic_without_a_dump_is_read_from_the_message_buffer(self):
        # 2026-10-26: an XGS 126 reset a minute into a boot, bit 19 alone and no dump; what the
        # kernel said last is only in the buffer the warm reset kept.
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              'npuep0: the coprocessor answers\n'
                              'Fatal trap 12: page fault while in kernel mode\n'
                              'fault virtual address\t= 0x10\n'
                              'current process\t\t= 0 (if_io_tqg_1)\n'
                              'panic: page fault\n'
                              'cpuid = 1\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        reset = [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        self.assertIn('the kernel panicked and restarted the machine itself', reset[0]['summary'])
        self.assertIn('kernel: panic: page fault', reset[0]['evidence'])
        self.assertIn('kernel: Fatal trap 12: page fault while in kernel mode', reset[0]['evidence'])
        # a panic is another problem than a reset with nothing said
        self.assertEqual(reset[0]['id'], self.reporter.fingerprint(
            'os-xgs-npu', 'unexpected-reset', 'unexpected reset panic'))

    def test_a_panic_without_a_dump_keeps_its_backtrace_from_the_top(self):
        # #1334: an XGS 107w's restart was reported with the buffer's last ten lines, which began two
        # frames below the function that faulted, and cut to 30 lines from the front, which took the
        # trap's first lines and what the kernel said before it
        before = ['npuep0: giu: an ordinary line %d' % i for i in range(14)]
        before.append('npuep0: giu: the last line before the trap')
        trap = ['Fatal trap 12: page fault while in kernel mode',
                'cpuid = 1; apic id = 11',
                'fault virtual address\t= 0x74',
                'fault code\t\t= supervisor read data, page not present',
                'instruction pointer\t= 0x20:0xffffffff80000c06',
                'stack pointer\t        = 0x28:0xfffffe0000000a00',
                'frame pointer\t        = 0x28:0xfffffe0000000a00',
                'current process\t\t= 0 (netlink_socket)',
                'rdi: 0000000000000000 rsi: 0000000000000040 rdx: 00000000fffffbff',
                'npuep0: nwa: PortF1 multicast opened',
                'trap number\t\t= 12',
                'panic: page fault']
        trace = ['cpuid = 1', 'time = 1765793940', 'KDB: stack backtrace:'] + [
            '%s() at %s+0x%x/frame 0xfffffe0000000%03x' % (f, f, 6 + i, 0xa00 + i) for i, f in enumerate((
                'db_trace_self_wrapper', 'vpanic', 'panic', 'trap_fatal', 'trap_pfault', 'calltrap'))] + [
            '--- trap 0xc, rip = 0xffffffff80000c06, rsp = 0xfffffe0000000a00, rbp = 0xfffffe0000000a00 ---'] + [
            '%s() at %s+0x%x/frame 0xfffffe0000000%03x' % (f, f, 0x10 + i, 0xb00 + i) for i, f in enumerate((
                'if_setdrvflagbits', 'ether_ioctl', 'in_control_ioctl', 'rtnl_handle_addr',
                'rtnl_handle_message', 'nl_taskqueue_handler', 'taskqueue_run_locked',
                'taskqueue_thread_loop', 'fork_exit', 'fork_trampoline'))] + [
            '--- trap 0xc, rip = 0x800000c8a, rsp = 0x800000f48, rbp = 0x800000f60 ---',
            'KDB: enter: panic']
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              + '\n'.join(before + trap + trace) + '\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        reset = [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        lines = reset[0]['evidence']
        self.assertGreater(len(lines), self.reporter.EVIDENCE_LINES)
        for wanted in ('npuep0: giu: the last line before the trap',
                       'Fatal trap 12: page fault while in kernel mode', 'fault virtual address\t= 0x74',
                       'panic: page fault', 'KDB: stack backtrace:',
                       'if_setdrvflagbits() at if_setdrvflagbits+0x10/frame 0xfffffe0000000b00',
                       'ether_ioctl() at ether_ioctl+0x11/frame 0xfffffe0000000b01',
                       'in_control_ioctl() at in_control_ioctl+0x12/frame 0xfffffe0000000b02'):
            self.assertIn('kernel: ' + wanted, lines)
        # the backtrace once, not again as the buffer's last lines
        self.assertEqual(sum('fork_exit()' in line for line in lines), 1)
        # twenty frames at most after the heading, counted as frames: the lines between them are kept
        # and not counted, and the buffer's uptime before each line is no other line
        longer = self.reporter.msgbuf_evidence(trap + ['[11178] KDB: stack backtrace:'] + [
            '[11178] frame%d() at frame%d+0x1' % (i, i) if i % 5 else '[11178] --- trap 0xc, rip = 0x%x ---' % i
            for i in range(50)], tail=10)
        kept = longer[len(trap):]
        self.assertEqual(kept[0], '[11178] KDB: stack backtrace:')
        self.assertEqual(sum('() at ' in line for line in kept), 20)
        self.assertEqual(kept[-1], '[11178] frame24() at frame24+0x1')
        self.assertIn('[11178] --- trap 0xc, rip = 0x5 ---', kept)
        # and the backtrace ends where its lines end: "KDB: enter: panic" and what follows are not in it
        self.assertEqual(self.reporter.msgbuf_evidence(trap + trace + ['Uptime: 3h6m17s'], tail=10)[-1],
                         '--- trap 0xc, rip = 0x800000c8a, rsp = 0x800000f48, rbp = 0x800000f60 ---')
        # and with no backtrace in the buffer, its last lines as before
        self.assertEqual(self.reporter.msgbuf_evidence(trap + ['cpuid = 1', 'a', 'b'], tail=2)[-2:],
                         ['a', 'b'])
        # nor with tail=0, a dump whose ddb.txt has the backtrace
        self.assertEqual(self.reporter.msgbuf_evidence(trap + trace, tail=0)[-1], 'panic: page fault')

    def test_a_kernel_panic_without_a_trap_keeps_its_backtrace(self):
        lines = ['panic: lock "foo" already initialized', 'cpuid = 0',
                 'KDB: stack backtrace:', 'caller() at caller+0x1', 'panic() at panic+0x2',
                 'last tail line']
        evidence = self.reporter.msgbuf_evidence(lines, tail=2)
        self.assertEqual(evidence, ['panic: lock "foo" already initialized', 'KDB: stack backtrace:',
                                    'caller() at caller+0x1', 'panic() at panic+0x2'])
        # an earlier boot's panic still in the buffer: the last one is taken, as the last trap is, with
        # the line the driver logged before it
        lines = ['panic: old panic of an earlier boot', 'cpuid = 1', 'time = 1', 'KDB: stack backtrace:',
                 'oldcaller() at oldcaller+0x1', '<6>boot two', 'npuep0: something before',
                 'panic: lock "foo" already initialized', 'cpuid = 0', 'time = 2', 'KDB: stack backtrace:',
                 'newcaller() at newcaller+0x1', 'panic() at panic+0x2', 'tail line']
        evidence = self.reporter.msgbuf_evidence(lines, tail=10)
        self.assertEqual(evidence, ['panic: old panic of an earlier boot', 'cpuid = 1', 'time = 1',
                                    'KDB: stack backtrace:', 'oldcaller() at oldcaller+0x1', '<6>boot two',
                                    'npuep0: something before', 'panic: lock "foo" already initialized',
                                    'KDB: stack backtrace:', 'newcaller() at newcaller+0x1',
                                    'panic() at panic+0x2'])
        self.assertNotIn('tail line', evidence)

    def test_a_panic_with_no_trap_keeps_its_panic_line_and_backtrace(self):
        # #1348: a panic the kernel called itself - a failed assertion, a lock taken twice - writes no
        # "Fatal trap" line, and its restart was reported with the buffer's last ten lines alone: the
        # backtrace's end, without the panic line or the frames that name what called it
        before = ['[4410] npuep0: giu: an ordinary line %d' % i for i in range(14)]
        before.append('[4411] npuep0: giu: the last line before the panic')
        panic = ['[4411] panic: _mtx_lock_sleep: recursed on non-recursive mutex npugiu @ npugiu.c:412',
                 '[4411] cpuid = 3', '[4411] time = 1765793940', '[4411] KDB: stack backtrace:']
        trace = ['[4411] %s() at %s+0x%x/frame 0xfffffe0000000%03x' % (f, f, 0x10 + i, 0xb00 + i)
                 for i, f in enumerate((
                     'db_trace_self_wrapper', 'vpanic', 'panic', '__mtx_lock_sleep', '__mtx_lock_flags',
                     'npugiu_rx_refill', 'npugiu_rx_task', 'taskqueue_run_locked', 'taskqueue_thread_loop',
                     'fork_exit', 'fork_trampoline'))] + [
            '[4411] --- trap 0, rip = 0, rsp = 0, rbp = 0 ---', '[4411] KDB: enter: panic']
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              + '\n'.join(before + panic + trace) + '\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        reset = [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        self.assertIn('the kernel panicked and restarted the machine itself', reset[0]['summary'])
        lines = reset[0]['evidence']
        for wanted in ('[4410] npuep0: giu: an ordinary line 5',
                       '[4411] npuep0: giu: the last line before the panic',
                       panic[0], '[4411] KDB: stack backtrace:',
                       '[4411] npugiu_rx_refill() at npugiu_rx_refill+0x15/frame 0xfffffe0000000b05',
                       '[4411] npugiu_rx_task() at npugiu_rx_task+0x16/frame 0xfffffe0000000b06'):
            self.assertIn('kernel: ' + wanted, lines)
        # the ten lines before the panic line, as before a trap, and in the buffer's order
        self.assertNotIn('kernel: [4410] npuep0: giu: an ordinary line 4', lines)
        self.assertLess(lines.index('kernel: ' + panic[0]), lines.index('kernel: [4411] KDB: stack backtrace:'))
        # the backtrace once, and it ends where its lines end
        self.assertEqual(sum('fork_exit()' in line for line in lines), 1)
        self.assertNotIn('kernel: [4411] KDB: enter: panic', lines)

        # a program's own "panic: " line on the console has no backtrace under it: not the kernel's,
        # and the buffer's last lines are kept as before
        program = '<13>Dec 20 06:00:01 fw someprogram[4242]: panic: the program gave up'
        self.assertIsNone(self.reporter.kernel_panic_line(['a', program, 'b', 'c', 'd']))
        self.assertEqual(self.reporter.msgbuf_evidence(['a', program, 'b', 'c', 'd'], tail=2), ['c', 'd'])
        # nor is it the kernel's when a backtrace comes further down than vpanic() writes one
        far = ['a', program] + ['line %d' % i for i in range(self.reporter.PANIC_TO_BACKTRACE)] + [
            'KDB: stack backtrace:', 'f() at f+0x1']
        self.assertIsNone(self.reporter.kernel_panic_line(far))
        self.assertEqual(self.reporter.msgbuf_evidence(far, tail=2), ['KDB: stack backtrace:', 'f() at f+0x1'])
        # and right before the kernel's panic line, the kernel's is the one taken
        both = ['a', program, 'panic: the kernel gave up', 'cpuid = 0', 'time = 1', 'KDB: stack backtrace:',
                'f() at f+0x1', 'KDB: enter: panic']
        self.assertEqual(self.reporter.kernel_panic_line(both), 2)
        self.assertEqual(self.reporter.msgbuf_evidence(both, tail=2),
                         ['a', program, 'panic: the kernel gave up', 'KDB: stack backtrace:', 'f() at f+0x1'])
        # with tail=0, a dump whose ddb.txt has the backtrace: the lines before the panic and the panic
        self.assertEqual(self.reporter.msgbuf_evidence(both, tail=0), ['a', program, 'panic: the kernel gave up'])

    def test_a_dump_of_a_panic_with_no_trap_carries_what_came_before_it(self):
        # #1348, a dump's side: its msgbuf.txt gave nothing when it had no trap, ddb.txt having the
        # backtrace - now the panic line and the ten lines before it, as a trap's
        before = ['[4410] npuep0: giu: an ordinary line %d' % i for i in range(14)]
        before.append('[4411] npuep0: giu: the last line before the panic')
        panic = ['[4411] panic: npugiu_rx_refill: the ring is not ready', '[4411] cpuid = 3',
                 '[4411] time = 1765793940', '[4411] KDB: stack backtrace:',
                 '[4411] db_trace_self_wrapper() at db_trace_self_wrapper+0x2b/frame 0xfffffe0000000b00',
                 '[4411] vpanic() at vpanic+0x136/frame 0xfffffe0000000b01']
        self.dump(0, 'npugiu_rx_refill: the ring is not ready',
                  ['kdb_enter', 'vpanic', 'panic', 'npugiu_rx_refill', 'npugiu_rx_task'],
                  msgbuf='\n'.join(before + panic) + '\n')
        lines = self.reporter.from_crash([])[0]['evidence']
        self.assertEqual(lines[0], 'panic: npugiu_rx_refill: the ring is not ready')
        for wanted in ('npuep0: giu: the last line before the panic',
                       'panic: npugiu_rx_refill: the ring is not ready'):
            self.assertIn('msgbuf: [4411] ' + wanted, lines)
        # the backtrace is ddb.txt's, not the message buffer's again
        self.assertFalse(any(line.startswith('msgbuf: ') and '() at ' in line for line in lines))
        self.assertTrue(any('ddb: npugiu_rx_refill() at' in line for line in lines))

    def test_a_panic_whose_dump_was_saved_is_one_problem(self):
        # 2026-11-03 and 11-05, the XGS 136: rc's savecore saved each panic's dump before the reporter
        # looked, so savecore -C found none, and the restart was filed as well - "No crash dump was
        # written" beside the dump's own "saved a crash dump"
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              'panic: watchdog pre-timeout, WD_SOFT_PANIC set\ncpuid = 0\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.dump(9, 'watchdog pre-timeout, WD_SOFT_PANIC set', ['kdb_enter', 'panic', 'wd_timeout_cb'],
                  when=BOOT - 600)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        kinds = sorted(e['kind'] for e in self.reporter.entries().values())
        self.assertEqual(kinds, ['kernel-panic'])
        self.assertEqual(self.reporter.load('boots.json', {}).get('last_boot'), BOOT)

    # -------------------------------------------------------------------------- the record of a stop

    # What the debugger writes of a host that stopped, by its own formats (sys/ddb/db_command.c, db_ps.c,
    # sys/amd64/amd64/db_trace.c, sys/kern/subr_pcpu.c) and in stop_record.py's order: made here, its
    # functions as both appliances wrote them on 2026-12-29, the clock's trace without the one that called
    # the debugger. Processor 2 runs the clock, 3 is in the coprocessor's driver, 4 is in a program, 5 did
    # not answer, the others are idle.
    NMI = ['cpustop_handler+0x27', 'ipi_nmi_handler+0x38', 'nmi_handle_intr+0xf', 'nmi_calltrap+0x8', 'trap 0x13']
    CLOCK = ['kdb_enter+0x33', 'softclock_call_cc+0x16d', 'softclock_thread+0xe5', 'fork_exit+0x7b',
             'fork_trampoline+0xe', 'trap 0xdf6ce9e0']
    IDLE = NMI + ['acpi_cpu_c1+0x6', 'acpi_cpu_idle+0x2cd', 'cpu_idle_acpi+0x46', 'cpu_idle+0x9d',
                  'sched_ule_idletd+0x546', 'fork_exit+0x7b', 'fork_trampoline+0xe', 'trap 0']
    WAITS = ['sched_ule_sswitch+0x835', 'mi_switch+0xbe', 'sleepq_switch+0x10d', '_cv_wait+0x18e', 'zio_wait+0x2a5',
             'dbuf_read+0x51f', 'zfs_lookup+0x4b', 'amd64_syscall+0x126', 'fast_syscall_common+0xf8']
    POLL = ['npugiu_rx_refill+0x1a3', 'npugiu_poll+0x20c', 'taskqueue_run_locked+0x182', 'fork_exit+0x82',
            'fork_trampoline+0xe', 'trap 0']
    ON = {0: ('idle', 11, 100003, 'idle: cpu0', IDLE), 1: ('idle', 11, 100004, 'idle: cpu1', IDLE),
          2: ('clock', 2, 100012, 'clock (0)', CLOCK), 3: ('kernel', 0, 100181, 'npugiu taskq_1', NMI + POLL),
          4: ('php-cgi', 40311, 100702, 'php-cgi', NMI), 5: ('kernel', 0, 100233, 'zio_write_issue_0', WAITS[:4])}

    @staticmethod
    def traced(head, frames):
        """One thread's trace under its heading, an address that differs for each frame."""
        out = ['Tracing ' + head]
        for i, frame in enumerate(frames):
            out.append('--- %s, rip = 0xffffffff80%06x, rsp = 0xfffffe00d3990c%02x, rbp = 0xfffffe00d3990d%02x ---' % (
                frame, i, i, i) if frame.startswith('trap ') else
                '%s() at %s/frame 0xfffffe00d3990b%02x' % (frame.split('+')[0], frame, i))
        return out

    def ddb(self, on=None, whole=True, watchdogd='D  ', wmesg='zio->io 0xfffff80012345678', waits=None,
            entered=2, script='stop.full'):
        """ddb.txt as stop_record.py's script leaves it: the whole of it, or its short part."""
        on = on or self.ON
        script = script if whole else 'stop.brief'
        command = 'db:1:%s>  ' % script
        running = [self.traced('command %s pid %d tid %d td 0xfffff80003abc740 (CPU %d)' % (
            name, pid, tid, cpu), frames) + [''] for cpu, (name, pid, tid, _, frames) in sorted(on.items())]
        out = [command + 'bt'] + self.traced('pid %d tid %d td 0xfffff80003abc740' % on[entered][1:3], on[entered][4])
        out += [command + 'acttrace', ''] + [line for block in running for line in block]
        out += [command + 'show allpcpu', 'Current CPU: %d' % entered, '']
        for cpu, (_, pid, tid, name, _) in sorted(on.items()):
            out += ['cpuid        = %d' % cpu, 'dynamic pcpu = 0xfffffe009a4b5a00',
                    'curthread    = 0xfffff80003abc740: pid %d tid %d critnest 1 "%s"' % (pid, tid, name),
                    'idlethread   = 0xfffff80003abc000: tid %d "idle: cpu%d"' % (100003 + cpu, cpu), '']
        if whole:
            out += [command + 'run lockinfo', 'db:2:lockinfo> show locks', 'No such command; use "help" to list',
                    command + 'ps', '  pid  ppid  pgrp   uid  state   wmesg   wchan               cmd',
                    '40311 40100 40311    80  R       CPU 4                       php-cgi']
            out += [' 4567     1  4567     0  %s     %s  watchdogd' % (watchdogd, wmesg)] if watchdogd else []
            out += ['    0     0     0     0  DLs     (threaded)                  [kernel]',
                    '100181                   Run     CPU 3                       [npugiu taskq_1]',
                    command + 'alltrace', '']
            out += [line for block in running for line in block]
            out += self.traced('command watchdogd pid 4567 tid 100655 td 0xfffff80045abc740', waits or self.WAITS)
        return '\n'.join(out) + '\n'

    MSGBUF = ('---<<BOOT>>---\nan earlier boot\nKDB: stack backtrace:\n---<<BOOT>>---\nCopyright (c) The FreeBSD Project.\n'
              + ''.join('[%d] npuep0: giu: line %d of this boot\n' % (900 + i, i) for i in range(20))
              + '<6>[920] npup7: link state changed to UP\n'
              # the console's page of addresses, which OPNsense writes as a boot ends, and a program's syslog line
              + '<118>[76]  WAN Port1 (npup1) -> v4/DHCP4: 192.0.2.34/24\n<118>[76] \n<118>[76]  HTTPS: SHA256 1C 71\n'
                '<13>Dec 29 23:20:01 fw someprogram[4242]: a line of its own\n'
              + '[1043] KDB: stack backtrace:\n[1043] db_trace_self_wrapper() at db_trace_self_wrapper+0x2b/frame 0xf\n'
                '[1043] wd_timeout_cb() at wd_timeout_cb+0x3a/frame 0xf\n[1043] KDB: enter: watchdog pre-timeout\n')

    def stopped(self, number, ddb=None, msgbuf=None, when=None, panic=''):
        """The record of a stop as savecore leaves it: no panic, so nothing after "Panic String:"."""
        self.dump(number, 'x', [], when=when)
        self.write('/var/crash/info.%d' % number,
                   'Dump header from device: /dev/ada0p3\n  Architecture: amd64\n' +
                   ('  Dumptime: %s\n' % time.strftime('%Y-%m-%d %H:%M:%S +0000', time.gmtime(when)) if when else '') +
                   '  Magic: FreeBSD Text Dump\n  Panic String: %s\n  Dump Parity: 1234567890\n  Dump Status: good\n' % panic)
        import io
        import tarfile
        with tarfile.open(os.path.join(self.root, 'var/crash/textdump.tar.%d' % number), 'w') as tar:
            for name, body in (('ddb.txt', ddb or self.ddb()), ('msgbuf.txt', msgbuf or self.MSGBUF)):
                data = body.encode('utf-8')
                member = tarfile.TarInfo(name)
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))

    def test_the_record_of_a_stop_says_what_each_processor_was_doing(self):
        self.stopped(0)
        problems = self.reporter.from_crash([])
        self.assertEqual(len(problems), 1)
        problem = problems[0]
        self.assertEqual((problem['kind'], problem['title']),
                         ('unexpected-reset', 'the host stopped, and its kernel wrote down what each processor was doing'))
        self.assertEqual(problem['evidence'][:6], [
            'cpu 5: DID NOT STOP when the debugger told it to; zio_write_issue_0 (kernel, pid 0), when last switched '
            'out: sched_ule_sswitch+0x835 < mi_switch+0xbe < sleepq_switch+0x10d < _cv_wait+0x18e',
            'cpu 3: npugiu taskq_1 (kernel, pid 0): npugiu_rx_refill+0x1a3 < npugiu_poll+0x20c < '
            'taskqueue_run_locked+0x182 < fork_exit+0x82 < fork_trampoline+0xe',
            'cpu 4: php-cgi (pid 40311): in its own program, not in the kernel',
            "cpu 2: the kernel's clock, which wrote this",
            'cpu 0, 1: idle',
            'watchdogd (pid 4567): state D, "zio->io": _cv_wait+0x18e < zio_wait+0x2a5 < dbuf_read+0x51f < '
            'zfs_lookup+0x4b < amd64_syscall+0x126 < fast_syscall_common+0xf8'])
        # then what the kernel said before it, of that boot: not the clock's own backtrace, nor the boot before,
        # nor what programs wrote on the console
        said = ['msgbuf: [%d] npuep0: giu: line %d of this boot' % (900 + i, i) for i in range(6, 20)]
        self.assertEqual(problem['evidence'][6:], said + ['msgbuf: <6>[920] npup7: link state changed to UP'])
        for words in ('watchdogd, which tells the hardware watchdog every second',
                      'it wrote down what each processor was doing, below, before the watchdog restarted the host. Processor',
                      'Processor 5 did not stop when the debugger told it to. watchdogd was waiting ("zio->io"). '
                      "Processor 3 was in the coprocessor's driver (npugiu_rx_refill).",
                      'textdump.tar.0 in /var/crash'):
            self.assertIn(words, problem['summary'])
        # nothing of it is cut on its way into the queue
        found = {}
        self.reporter.remember(found, self.reporter.Scrubber(), problem)
        self.assertEqual(list(found.values())[0]['evidence'], problem['evidence'])

    def test_the_kernel_s_last_lines_are_of_the_boot_that_stopped(self):
        # a host that stopped with few lines of its own, the boot before it still in the message buffer
        self.stopped(0, msgbuf='---<<BOOT>>---\n' + '[88] octep0: a line of the boot before\n' * 20
                     + '---<<BOOT>>---\n[61] npuep0: giu: the last line\n[192] KDB: stack backtrace:\n'
                       '[192] KDB: enter: watchdog pre-timeout\n')
        self.assertEqual([line for line in self.reporter.from_crash([])[0]['evidence'] if line.startswith('msgbuf: ')],
                         ['msgbuf: [61] npuep0: giu: the last line'])

    def test_a_stop_and_its_restart_are_one_problem_with_the_moment_it_stopped(self):
        self.write(self.log, self.line(6, 'kernel', 'the last line', self.stamp(BOOT - 400)), 'a')
        self.looked_at(BOOT - 500)
        self.stopped(0, when=BOOT - 60)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [], 'dump_left': False})
        self.reporter.collect(at_boot=True)
        entries = list(self.reporter.entries().values())
        self.assertEqual([e['kind'] for e in entries], ['unexpected-reset'])
        self.assertIn('the system log at %s, 6 min before the next boot began' % self.reporter.iso(BOOT - 400),
                      entries[0]['summary'])
        self.assertIn('five-minute look at %s, 8 min before it' % self.reporter.iso(BOOT - 500), entries[0]['summary'])

    def test_a_stop_of_a_boot_further_back_gives_no_moment(self):
        # the record's own time is not in the boot that ended last: what that boot wrote is another's
        self.stopped(0, when=BOOT - 7200)
        self.reporter.save('boots.json', {'last_boot': BOOT, 'previous': BOOT - 3600})
        self.assertNotIn('wrote last', self.reporter.from_crash([])[0]['summary'])

    def test_the_short_part_alone_says_what_is_missing(self):
        self.stopped(0, self.ddb(whole=False))
        problem = self.reporter.from_crash([])[0]
        self.assertIn('cpu 0, 1: idle', problem['evidence'])
        self.assertIn('the processes and the other threads were not written: the host was restarted first', problem['evidence'])
        self.assertFalse(any('watchdogd' in line for line in problem['evidence']))

    def test_what_kept_watchdogd_from_running_is_told(self):
        busy = {cpu: ('kernel', 0, 100181 + cpu, 'npugiu taskq_%d' % cpu, self.NMI + self.POLL) for cpu in (0, 1, 3)}
        busy[2] = self.ON[2]
        for number, (ddb, said, signature) in enumerate((
                # every processor at work, and watchdogd ready to run
                (self.ddb(busy, watchdogd='R  ', wmesg='                          '),
                 "watchdogd was ready to run, and was not run. Processor 0 was in the coprocessor's driver",
                 'host stopped in npugiu_rx_refill'),
                # gone: something ended it
                (self.ddb(busy, watchdogd=''), 'watchdogd was not running.', 'host stopped no watchdogd'),
                # waiting, with every processor idle but the clock's
                (self.ddb({0: self.ON[0], 2: self.ON[2]}),
                 'watchdogd was waiting ("zio->io"). No processor was in the coprocessor\'s drivers.',
                 'host stopped waiting _cv_wait zio_wait dbuf_read'),
                # a processor that did not answer comes before all of these
                (self.ddb(), 'Processor 5 did not stop', 'host stopped silent zio_write_issue_0'))):
            self.stopped(number, ddb)
            problem = self.reporter.from_crash(['info.%d@%d' % (n, int(os.path.getmtime(os.path.join(
                self.root, 'var/crash/info.%d' % n)))) for n in range(number)])[-1]
            self.assertIn(said, problem['summary'])
            self.assertEqual(problem['signature'], signature)

    def test_a_watchdogd_stopped_by_a_signal_is_told(self):
        # as a trial stops it, and as both appliances wrote it on 2026-12-29: state "Ts", nothing it waits for
        self.stopped(0, self.ddb({0: self.ON[0], 2: self.ON[2]}, watchdogd='Ts ', wmesg='                          ',
                                 waits=['sched_ule_sswitch+0x835', 'mi_switch+0xbe', 'msleep_spin_sbt+0x2a',
                                        'kern_clock_nanosleep+0x24f', 'sys_nanosleep+0x3b']))
        problem = self.reporter.from_crash([])[0]
        self.assertIn("watchdogd had been stopped, as a signal stops a program. No processor was in the coprocessor's "
                      'drivers.', problem['summary'])
        self.assertIn('watchdogd (pid 4567): state Ts: kern_clock_nanosleep+0x24f < sys_nanosleep+0x3b', problem['evidence'])
        self.assertEqual(problem['signature'], 'host stopped watchdogd stopped')

    def test_the_same_stop_on_other_processors_is_the_same_problem(self):
        moved = {cpu + 1: (name, pid + 7, tid + 9, text, frames) for cpu, (name, pid, tid, text, frames) in self.ON.items()}
        self.stopped(0)
        self.stopped(1, self.ddb(moved, entered=3))
        first, second = self.reporter.from_crash([])
        self.assertEqual(self.reporter.fingerprint(first['part'], first['kind'], first['signature']),
                         self.reporter.fingerprint(second['part'], second['kind'], second['signature']))

    def test_many_processors_at_work_are_cut_short(self):
        many = {cpu: ('php-cgi', 4000 + cpu, 100700 + cpu, 'php-cgi', self.NMI) for cpu in range(40)}
        many[40] = self.ON[2]
        self.stopped(0, self.ddb(many, entered=40))
        lines = self.reporter.from_crash([])[0]['evidence']
        self.assertEqual(len([line for line in lines if line.startswith('cpu ')]), 25)
        self.assertIn('and 16 more processors at work', lines)
        self.assertLessEqual(len(lines), self.reporter.CRASH_EVIDENCE_LINES)

    def test_a_panic_recorded_by_the_same_scripts_is_a_panic_as_before(self):
        trace = ['kdb_enter+0x33', 'vpanic+0x136', 'panic+0x43', 'trap_pfault+0x3a', 'calltrap+0x8', 'key_allocsa+0x5d',
                 'octep_ipsec_rx+0x20', 'octep_dp_oq_service+0x9', 'octep_dp_poll+0x5c']
        on = dict(self.ON)
        on[2] = ('kernel', 0, 100181, 'octep taskq', trace)
        self.stopped(0, self.ddb(on), msgbuf='[5] Fatal trap 12: page fault\n[5] panic: page fault\n', panic='page fault')
        self.dump(1, 'page fault', [frame.split('+')[0] for frame in trace])
        ours, theirs = self.reporter.from_crash([])
        self.assertEqual((ours['kind'], ours['title']), ('kernel-panic', 'kernel panic: page fault'))
        self.assertEqual(ours['signature'], theirs['signature'])
        self.assertIn('ddb: key_allocsa() at key_allocsa+0x5d/frame 0xfffffe00d3990b05', ours['evidence'])
        # and so is the kernel's own panic for the timer, where its action is set to one
        self.stopped(2, panic='watchdog pre-timeout, WD_SOFT_PANIC set')
        self.assertEqual(self.reporter.from_crash([])[-1]['kind'], 'kernel-panic')

    def test_a_dump_without_a_panic_is_not_named_by_the_line_after(self):
        # "Panic String:" with nothing after it, and "Dump Parity: 1234567890" on the next line, which was
        # taken for the panic: another title, and another issue, for each such dump
        self.stopped(0, 'db:0:kdb.enter.break>  bt\nTracing pid 1 tid 100001 td 0xf\nkdb_enter() at kdb_enter+0x33/frame 0xf\n',
                     msgbuf='[80] KDB: enter: watchdog pre-timeout\n---<<BOOT>>---\n[61] KDB: enter: Break to debugger\n')
        problem = self.reporter.from_crash([])[0]
        self.assertEqual((problem['kind'], problem['title']), ('kernel-panic', 'kernel panic: unknown'))

    def watchdog_reset(self, armed, bits=(25,), previous=BOOT - 3600):
        """The report of a boot that ended with those bits of the chipset's, `armed` what its look kept."""
        self.write('/var/db/os-xgs-npu/reset-reason.json', json.dumps({
            'boot': BOOT, 'value': '0x%08x' % sum(1 << b for b in bits),
            'bits': [{'bit': b, 'reason': 'the hardware watchdog expired' if b == 25 else 'software wrote 0x6 to port 0xCF9'}
                     for b in bits]}))
        self.reporter.save('boots.json', dict({'last_boot': previous}, **({} if armed is None else {'stop_record': armed})))
        reset = self.reporter.from_reset()
        self.assertEqual(len(reset), 1)
        return reset[0]

    def test_a_watchdog_reset_says_whether_a_record_was_armed_and_that_none_was_written(self):
        armed = {'stops': 131, 'panics': True, 'device': 'ada0p3'}
        reset = self.watchdog_reset(armed)
        self.assertIn("A record of a stop was armed as that boot began: 131 s after the host's programs last ran, or at a "
                      'panic, its kernel was to write to ada0p3 what each processor was doing. None was written: the '
                      "kernel's own clock had stopped as well, or that disk took nothing.", reset['summary'])
        # said, not filed as another problem: its fingerprint is the one it was
        self.assertEqual(reset['signature'], 'unexpected reset cold bits 25')
        self.assertNotIn(', or at a panic', self.watchdog_reset(dict(armed, panics=False))['summary'])
        self.assertIn('No record of a stop was armed as that boot began.',
                      self.watchdog_reset({'stops': None, 'panics': False, 'device': ''})['summary'])
        # and what a panic would have left is said as it is: a dump where its record was armed, and else not
        # after a restart by the watchdog, which comes before OPNsense's script has written one
        for record, bits, dumps in ((armed, (25,), True), (dict(armed, panics=False), (25,), False), (None, (19, 25), False),
                                    (None, (16,), True)):
            summary = self.watchdog_reset(record, bits)['summary']
            self.assertEqual('A kernel panic would have written a dump to ada0p3.' in summary, dumps, (record, bits))
            self.assertEqual('A kernel panic can end the same way' in summary, not dumps, (record, bits))
        # a look from before this was kept, and a restart the watchdog had no part in, say nothing of it
        for reset in (self.watchdog_reset(None), self.watchdog_reset(armed, bits=(19,))):
            self.assertNotIn('record of a stop', reset['summary'])

    def test_what_was_armed_is_said_of_its_own_boot_alone(self):
        self.started(BOOT - 1800)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'stop_record': {'stops': 131, 'panics': True,
                                                                                    'device': 'ada0p3'}})
        self.write('/var/db/os-xgs-npu/reset-reason.json', json.dumps({
            'boot': BOOT, 'value': '0x02000000', 'bits': [{'bit': 25, 'reason': 'the hardware watchdog expired'}]}))
        for problem in self.reporter.from_reset():
            self.assertNotIn('record of a stop', problem['summary'])

    def test_a_record_begun_and_not_saved_is_told_by_the_message_buffer(self):
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright\n---<<BOOT>>---\nCopyright (c) The FreeBSD Project.\n'
                              'KDB: stack backtrace:\nwd_timeout_cb() at wd_timeout_cb+0x3a/frame 0xf\n'
                              'KDB: enter: watchdog pre-timeout\n---<<BOOT>>---\nCopyright (c) The FreeBSD Project.\n')
        reset = self.watchdog_reset({'stops': 131, 'panics': True, 'device': 'ada0p3'}, bits=(19,))
        self.assertIn("The host's programs had not run for 131 s when its kernel began to write to ada0p3 what each "
                      'processor was doing, as its message buffer shows; the record did not get there.', reset['summary'])
        self.assertTrue(any('KDB: enter: watchdog' in line for line in reset['evidence']))

    def test_the_look_at_boot_keeps_what_a_stop_would_leave(self):
        real, armed = self.machine.run, '{"stops": 131, "panics": true, "device": "ada0p3"}'
        for answer, kept in ((armed + '\n', json.loads(armed)), ('', None), ('Traceback', None), ('[1]', None)):
            self.reporter.run = lambda argv, timeout=10, answer=answer: (
                answer if argv == ['/usr/local/opnsense/scripts/xgs/stop_record.py', 'show'] else real(argv, timeout))
            self.reporter.from_reset()
            self.assertEqual(self.reporter.load('boots.json', {})['stop_record'], kept)

    def test_a_dump_from_a_boot_before_does_not_hide_this_reset(self):
        # saved by this boot (the file is new) but written a day before - a boot further back panicked,
        # and the boot that just ended was reset for another reason (the review of 2026-11-18)
        self.dump(3, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'], when=BOOT - 86400)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        kinds = sorted(e['kind'] for e in self.reporter.entries().values())
        self.assertIn('unexpected-reset', kinds)

    def dump_key(self, number):
        """A saved dump as the look keeps it in boots.json: info.N and its file's time."""
        return 'info.%d@%d' % (number, int(os.path.getmtime(os.path.join(self.root, 'var/crash/info.%d' % number))))

    def saved_at(self, number, when):
        """A saved dump's file given the time savecore wrote it at."""
        for name in ('info.%d' % number, 'textdump.tar.%d' % number):
            os.utime(os.path.join(self.root, 'var/crash', name), (when, when))

    def test_a_dump_whose_time_cannot_be_read_is_told_by_when_it_was_saved(self):
        # Until 2026-11-25 a dump whose time could not be read hid nothing, and its panic was filed twice.
        # Saved at this boot, it was written in the boot that ended, whatever its time says.
        self.dump(4, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'])
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        self.assertEqual(sorted(self.kinds()), ['kernel-panic'])
        # one the look at the boot that ended had seen already hides nothing
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [self.dump_key(4)], 'dump_left': False})
        self.reporter.collect(at_boot=True)
        self.assertIn('unexpected-reset', self.kinds())

    def test_a_panic_saved_by_the_next_boot_is_one_problem_whatever_its_clock_said(self):
        # #1217, #601: an XGS 126's panic of 2026-11-24, saved by the next boot's savecore, was filed as a
        # restart as well - "No crash dump was written" - its dump's own time by a clock more than an hour
        # off. Here it is an hour after this boot's start, and the file from before it by this boot's
        # clock: the look at the boot that ended had seen no dump, and none was left on the device.
        self.dump(6, 'page fault', ['kdb_enter', 'panic', 'trap_pfault', 'rgephy_status'], when=BOOT + 3600)
        self.saved_at(6, BOOT - 600)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [], 'dump_left': False})
        self.assertFalse(self.reporter.dumped_between(BOOT - 3600, BOOT))
        self.reporter.collect(at_boot=True)
        self.assertEqual(sorted(self.kinds()), ['kernel-panic'])
        # and what this look found is kept for the next one: the dump, and nothing left on the device
        kept = self.reporter.load('boots.json', {})
        self.assertEqual((kept['last_boot'], kept['dumps'], kept['dump_left']), (BOOT, [self.dump_key(6)], False))

    def test_a_dump_saved_at_this_boot_with_no_record_before_it_is_told_by_its_file(self):
        # The first boot after an update, before any look kept what it found: a file from this boot's
        # start or after is one this boot's savecore saved, its own time an hour off or not.
        self.dump(7, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'], when=BOOT + 3600)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        self.assertEqual(sorted(self.kinds()), ['kernel-panic'])

    def test_a_reset_with_no_new_dump_is_still_reported(self):
        # The one dump there was there at the last look: the boot that ended wrote none, though the dump's
        # own time is an hour before that boot and its file's after this one's start, by clocks that moved
        self.dump(8, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'], when=BOOT - 7200)
        self.saved_at(8, BOOT + 60)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [self.dump_key(8)], 'dump_left': False})
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])
        # and no dump at all, as before
        for name in ('info.8', 'textdump.tar.8'):
            os.unlink(os.path.join(self.root, 'var/crash', name))
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [], 'dump_left': False})
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])

    def test_a_dump_the_last_look_had_seen_hides_no_reset_whatever_its_own_time(self):
        # The boot that ended saved, at its start, a dump of the boot before it, whose kernel's clock ran
        # seventy minutes ahead (#1217's unit): the dump's own time falls inside the boot that ended. The
        # look in that boot kept it; then that boot lost its power, and wrote no dump of its own.
        self.dump(9, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'], when=BOOT - 3000)
        self.saved_at(9, BOOT - 7170)
        record = {'last_boot': BOOT - 7200, 'dumps': [self.dump_key(9)], 'dump_left': False}
        self.reporter.save('boots.json', record)
        # its own time alone takes it for the boot that ended; the dumps that look had seen are left out
        self.assertTrue(self.reporter.dumped_between(BOOT - 7200, BOOT))
        self.assertFalse(self.reporter.dumped_between(BOOT - 7200, BOOT, record['dumps']))
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])
        # and one that look had not seen, with the same time, is still the boot's that ended
        self.reporter.save('boots.json', dict(record, dumps=[]))
        self.assertEqual(self.reporter.from_reset(), [])

    def test_a_dump_left_on_the_device_is_told_by_its_own_time(self):
        # A savecore that could not save a dump left it on the device (savecore -C found one at that look):
        # the next boot's savecore saves it, and its own time says which boot wrote it
        self.dump(3, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'], when=BOOT - 86400)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [], 'dump_left': True})
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])
        # where none was left, one saved at this boot is the boot's that ended, whatever its time
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600, 'dumps': [], 'dump_left': False})
        self.assertEqual(self.reporter.from_reset(), [])
        # and what was left at this look is kept: savecore -C answering that a dump is still there
        real = self.reporter.succeeds
        self.reporter.succeeds = lambda argv, timeout=30: argv[:2] == ['/sbin/savecore', '-C']
        try:
            self.reporter.from_reset()
        finally:
            self.reporter.succeeds = real
        self.assertIs(self.reporter.load('boots.json', {})['dump_left'], True)

    def test_a_dump_saved_by_a_boot_between_does_not_stand_for_the_last(self):
        # A boot after the last look that went before its own (05-xgs-report wrote it down, after its
        # savecore): a dump saved before this boot started was saved by that boot, of the one before it
        self.started(BOOT - 3600)
        self.shut_down(BOOT - 3700)
        self.dump(2, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'])
        self.saved_at(2, BOOT - 3500)
        self.reporter.save('boots.json', {'last_boot': BOOT - 7200, 'dumps': [], 'dump_left': False})
        summaries = [p['summary'] for p in self.reporter.from_reset() if p['kind'] == 'unexpected-reset']
        self.assertEqual(len(summaries), 1)
        self.assertIn('The boot that started at %s ended without an orderly shutdown' % self.reporter.iso(BOOT - 3600),
                      summaries[0])
        # one saved at this boot is the last one's
        self.started(BOOT - 3600)
        self.shut_down(BOOT - 3700)
        self.saved_at(2, BOOT + 30)
        self.reporter.save('boots.json', {'last_boot': BOOT - 7200, 'dumps': [], 'dump_left': False})
        self.assertEqual(self.reporter.from_reset(), [])

    def test_a_panic_in_the_shutdown_with_a_dump_is_one_problem(self):
        os.makedirs(self.state, exist_ok=True)
        with open(os.path.join(self.state, 'clean-shutdown'), 'w') as handle:
            handle.write('%d\n' % (BOOT - 300))
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              'Fatal trap 12: page fault while in kernel mode\npanic: page fault\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.dump(5, 'page fault', ['kdb_enter', 'panic', 'trap_pfault'], when=BOOT - 200)
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.reporter.collect(at_boot=True)
        kinds = sorted(e['kind'] for e in self.reporter.entries().values())
        self.assertEqual(kinds, ['kernel-panic'])

    def test_the_far_side_stopping_is_a_driver_problem(self):
        # octep's line when the far side of a link stopped answering - none of the words until now
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, self.line(
            13, 'kernel', '[300] oxp8: link down: the far side stopped answering after 4 connection(s) leaving by it were taken back'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_a_network_agent_that_never_came_is_a_driver_problem(self):
        # #1503: npuep's line when no front port has a link for want of it - none of the words until now
        self.write(self.log, self.line(11, 'fanctl', 'restore failed before install'), 'a')
        self.assertEqual(self.collect()['found'], 0)
        self.write(self.log, self.line(
            13, 'kernel', '[90] npuep0: nwa: the network agent never appeared - cookie still 0x00000000 after '
                          '360 seconds. The front ports stay down.'), 'a')
        self.assertEqual(self.collect()['found'], 1)

    def test_a_second_reset_is_reported_as_its_own_boot_with_its_own_lines(self):
        # #701: the repeat said the first boot had ended, with both boots' lines mixed.
        stamp = lambda t: time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(t))
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.write(self.log, self.line(13, 'kernel', 'the first boot ends', stamp(BOOT - 120)), 'a')
        self.reporter.collect(at_boot=True)
        self.machine.boot = BOOT + 3000
        self.write(self.log, self.line(13, 'kernel', 'the second boot ends', stamp(BOOT + 2900)), 'a')
        self.reporter.collect(at_boot=True)
        reset = [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']
        self.assertEqual(len(reset), 1)
        self.assertEqual(reset[0]['count'], 2)
        self.assertIn(self.reporter.iso(BOOT), reset[0]['summary'])
        self.assertNotIn(self.reporter.iso(BOOT - 3600), reset[0]['summary'])
        self.assertTrue(any('the second boot ends' in line for line in reset[0]['evidence']))
        self.assertFalse(any('the first boot ends' in line for line in reset[0]['evidence']))

    # ------------------------------------------- a boot that went before its look, and a shutdown's end

    def started(self, *boots):
        """Boots the early hook 05-xgs-report wrote down that no look took away: they went before the
        start hook ran the reporter."""
        os.makedirs(self.state, exist_ok=True)
        with open(os.path.join(self.state, 'boots-unreported'), 'w') as handle:
            handle.write(''.join('%d\n' % b for b in boots))

    def shut_down(self, when, boot=None):
        """The stop hook's record of a shutdown begun in order: its time, and the boot it ended as that
        boot's look wrote it down, where the look ran."""
        os.makedirs(self.state, exist_ok=True)
        with open(os.path.join(self.state, 'clean-shutdown'), 'w') as handle:
            handle.write('%d\n' % when if boot is None else '%d %d\n' % (when, boot))

    def resets(self):
        return [e for e in self.reporter.entries().values() if e['kind'] == 'unexpected-reset']

    def test_a_boot_that_went_before_its_look_is_the_one_reported(self):
        # #1072, P18 (2026-11-06): no boot was written down before the start hook ran the reporter, so a
        # boot that went in its driver's load was none - the boot before it was judged instead, found to
        # have shut down in order, and the crash went unreported.
        self.reporter.save('boots.json', {'last_boot': BOOT - 7200})
        self.shut_down(BOOT - 3700)		# the boot looked at last, shut down in order
        self.started(BOOT - 3600)		# the one after it, gone before its look
        self.reporter.collect(at_boot=True)
        reset = self.resets()
        self.assertEqual(len(reset), 1)
        self.assertIn('The boot that started at %s ended without an orderly shutdown'
                      % self.reporter.iso(BOOT - 3600), reset[0]['summary'])
        self.assertNotIn(self.reporter.iso(BOOT - 7200), reset[0]['summary'])
        # every record taken away, so the next boot judges none of them again
        for name in ('boots-unreported', 'boot-started', 'clean-shutdown'):
            self.assertFalse(os.path.exists(os.path.join(self.state, name)), name)
        self.assertEqual(self.reporter.load('boots.json', {})['last_boot'], BOOT)

    def test_each_boot_since_the_last_look_is_judged_up_to_the_next_ones_start(self):
        stamp = lambda t: time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(t))
        self.reporter.save('boots.json', {'last_boot': BOOT - 7200})
        self.started(BOOT - 3600, BOOT - 1800)
        self.write(self.log, ''.join([
            self.line(13, 'kernel', 'the boot looked at last ends', stamp(BOOT - 3700)),
            self.line(13, 'kernel', 'the first boot gone before its look ends', stamp(BOOT - 1900)),
            self.line(13, 'kernel', 'the second ends', stamp(BOOT - 100))]), 'a')
        problems = self.reporter.from_reset()
        self.assertEqual([p['signature'] for p in problems],
                         ['unexpected reset unread', 'unexpected reset unread', 'unexpected reset cold'])
        for problem, started, said in zip(problems, (BOOT - 7200, BOOT - 3600, BOOT - 1800),
                                          ('the boot looked at last ends', 'the first boot gone before its look ends',
                                           'the second ends')):
            self.assertIn('The boot that started at %s ended' % self.reporter.iso(started), problem['summary'])
            self.assertEqual([line.split(': ', 1)[1] for line in problem['evidence'] if line.split(' ')[1] == 'kernel:'],
                             [said], problem['evidence'])

    def test_a_boot_gone_before_its_look_by_an_orderly_shutdown_is_not_reported(self):
        # its owner shut it down while it booted; and the boot before it was ended by reboot(8), whose
        # record the stop hook's, written again since, no longer is
        self.reporter.save('boots.json', {'last_boot': BOOT - 7200})
        self.machine.last = self.shutdown_record(BOOT - 3650)
        self.shut_down(BOOT - 100)
        self.started(BOOT - 3600)
        self.assertEqual(self.reporter.from_reset(), [])

    def test_a_shutdown_that_panicked_after_its_hooks_is_reported(self):
        # #1072, P13 (2026-11-06): the stop hook writes its record as a shutdown begins, and the kernel's
        # own part - its sync, the drivers' shutdown methods - comes after it; a panic there read as an
        # orderly end, though the message buffer the restart kept held it.
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.shut_down(BOOT - 60)
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              'Syncing disks, vnodes remaining... 0 done\n'
                              'All buffers synced.\n'
                              'Fatal trap 12: page fault while in kernel mode\n'
                              'current process\t\t= 1 (init)\n'
                              'panic: page fault\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.reporter.collect(at_boot=True)
        reset = self.resets()
        self.assertEqual(len(reset), 1)
        self.assertEqual(reset[0]['title'], 'the appliance panicked while it shut down')
        self.assertIn('began an orderly shutdown and did not finish it', reset[0]['summary'])
        self.assertIn('kernel: panic: page fault', reset[0]['evidence'])
        self.assertEqual(reset[0]['id'], self.reporter.fingerprint(
            'os-xgs-npu', 'unexpected-reset', 'unexpected reset panic in shutdown'))

    def test_a_programs_panic_line_on_the_console_is_not_the_kernels(self):
        # the release check's review of 2026-11-07 (K5): dmesg -a holds the console's output and syslog's
        # records too; a program's own "panic: " line there filed a kernel panic for a shutdown that ended
        # in order
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.shut_down(BOOT - 60)
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              '[2049] Syncing disks, vnodes remaining... 0 done\n'
                              '[2050] All buffers synced.\n'
                              '[2051] Uptime: 34m11s\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.machine.console = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                                '<13>Nov  7 06:00:01 fw someprogram[4242]: panic: the program gave up\n'
                                '[2049] Syncing disks, vnodes remaining... 0 done\n'
                                '[2050] All buffers synced.\n'
                                '[2051] Uptime: 34m11s\n'
                                '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.assertEqual(self.reporter.from_reset(), [])

    def test_a_boot_marker_glued_to_a_console_line_takes_no_panic_from_a_boot_before(self):
        # the release check's review of 0.1.0-alpha.15.1: a boot that hung with a console line still open
        # gets the next boot's marker glued onto it; dmesg drops that line, marker and all, so its
        # second-to-last part was the boot before - here one that panicked - and this boot was filed as a
        # panic. The boot's own lines are dmesg -a's, those of them the kernel wrote.
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        before = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                  'Fatal trap 12: page fault while in kernel mode\npanic: page fault\n'
                  '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                  '[30] octep0: attached\n')
        self.machine.console = before + 'Configuring interfaces...---<<BOOT>>---\n' \
            'Copyright (c) 1992-2025 The FreeBSD Project.\n'
        self.machine.dmesg = before + 'Copyright (c) 1992-2025 The FreeBSD Project.\n'
        self.reporter.collect(at_boot=True)
        reset = self.resets()
        self.assertEqual(len(reset), 1)
        self.assertEqual(reset[0]['title'], 'the appliance restarted without a shutdown')
        self.assertEqual(reset[0]['id'], self.reporter.fingerprint(
            'os-xgs-npu', 'unexpected-reset', 'unexpected reset warm'))

    def test_a_kernel_panic_is_still_found_with_the_console_beside_it(self):
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.shut_down(BOOT - 60)
        kernel = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                  'Syncing disks, vnodes remaining... 0 done\n'
                  'Fatal trap 12: page fault while in kernel mode\n'
                  'panic: page fault\n'
                  '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.machine.dmesg = kernel
        self.machine.console = kernel.replace('Syncing disks', '<13>Nov  7 06:00:01 fw init: stopping\nSyncing disks')
        self.reporter.collect(at_boot=True)
        reset = self.resets()
        self.assertEqual(len(reset), 1)
        self.assertEqual(reset[0]['title'], 'the appliance panicked while it shut down')

    def test_a_shutdown_that_finished_is_not_reported_from_its_message_buffer(self):
        # the boot before as a support bundle's dmesg.txt keeps one that ended in order: its sync and its
        # uptime, then the next boot
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.shut_down(BOOT - 60)
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              '[2049] Syncing disks, vnodes remaining... 0 done\n'
                              '[2050] All buffers synced.\n'
                              '[2051] Uptime: 34m11s\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.assertEqual(self.reporter.from_reset(), [])

    SYNCED = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
              '[2049] Waiting (max 60 seconds) for system process `vnlru\' to stop... done\n'
              '[2049] Syncing disks, vnodes remaining... 0 0 done\n'
              '[2050] All buffers synced.\n'
              '[2051] Uptime: 34m11s\n'
              '[2051] Rebooting...\n'
              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')

    def stepped_back(self, bits):
        """#701's shape: the boot that ended started by a clock an hour ahead, the clock was put back
        within it, and its stop hook's record falls before the start it was told by; the buffer the
        restart kept holds the kernel's sync; `bits`, the chipset's record of this restart."""
        self.reporter.save('boots.json', {'last_boot': BOOT - 1800})
        self.shut_down(BOOT - 3600 - 60)
        self.machine.dmesg = self.SYNCED
        names = {11: 'no published meaning', 16: 'the system reset pin',
                 19: 'software wrote 0x6 to port 0xCF9, as a reboot does',
                 25: 'the hardware watchdog expired'}
        self.write('/var/db/os-xgs-npu/reset-reason.json', json.dumps({
            'boot': BOOT, 'value': '0x%08x' % sum(1 << b for b in bits),
            'bits': [{'bit': b, 'reason': names[b]} for b in bits]}))

    def test_a_kernel_reboot_after_the_clock_went_back_is_not_a_reset(self):
        # 2026-11-14, an XGS 126: "Syncing disks ... All buffers synced" and bit 19, filed as a reset
        self.stepped_back([11, 19])
        self.assertEqual(self.reporter.from_reset(), [])
        self.assertEqual(self.reporter.load('boots.json', {}).get('last_boot'), BOOT)

    def test_the_reset_pin_or_the_watchdog_after_the_sync_is_still_a_reset(self):
        for bit in (16, 25):
            self.stepped_back([19, bit])
            reset = self.reporter.from_reset()
            self.assertEqual([p['kind'] for p in reset], ['unexpected-reset'], bit)
            self.assertTrue(reset[0]['signature'].endswith('bits 19,%d' % bit), reset[0]['signature'])

    def test_a_sync_without_a_reboot_bit_is_still_a_reset(self):
        # no record of this boot (no such register, or a hook that did not run), or a cause but not a reboot
        self.stepped_back([19])
        os.unlink(os.path.join(self.root, 'var/db/os-xgs-npu/reset-reason.json'))
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])
        self.stepped_back([11])
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])

    def test_a_sync_only_another_program_wrote_is_still_a_reset(self):
        # dmesg -a holds the console's and syslog's lines too: a sync the kernel did not write is none
        self.stepped_back([19])
        self.machine.console = self.SYNCED
        self.machine.dmesg = ('---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'
                              '[2051] Uptime: 34m11s\n'
                              '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n')
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])

    def test_a_panic_after_the_sync_with_a_reboot_bit_is_reported(self):
        # kern.sync_on_panic set: the sync comes before the panic's own restart, which leaves bit 19 too
        self.stepped_back([19])
        self.machine.dmesg = self.SYNCED.replace('[2051] Uptime', '[2050] panic: page fault\n[2051] Uptime')
        reset = self.reporter.from_reset()
        self.assertEqual([p['kind'] for p in reset], ['unexpected-reset'])
        self.assertIn('panic', reset[0]['signature'])

    NO_BUFFER = '---<<BOOT>>---\nCopyright (c) 1992-2025 The FreeBSD Project.\n'

    def test_a_line_that_names_its_boot_ended_it_whatever_the_clock_did(self):
        # #701 where the restart did not keep the message buffer, as one of the second XGS 3300's orderly
        # reboots of 2026-11-29 did not: the kernel's sync cannot be read, and the stop hook's line,
        # written after the clock went back, falls before the start its boot's look wrote down
        self.stepped_back([11, 19])
        self.machine.dmesg = self.NO_BUFFER
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])	# by the time
        # the line names that start: the boot ended in order, with a chipset record or on a host with none
        for record in (True, False):
            self.stepped_back([11, 19])
            self.machine.dmesg = self.NO_BUFFER
            self.shut_down(BOOT - 3600 - 60, BOOT - 1800)
            if not record:
                os.unlink(os.path.join(self.root, 'var/db/os-xgs-npu/reset-reason.json'))
            self.assertEqual(self.reporter.from_reset(), [], record)
        # and a panic in that shutdown is still one
        self.stepped_back([19])
        self.shut_down(BOOT - 3600 - 60, BOOT - 1800)
        self.machine.dmesg = self.SYNCED.replace('[2051] Uptime', '[2050] panic: page fault\n[2051] Uptime')
        self.assertEqual([p['title'] for p in self.reporter.from_reset()],
                         ['the appliance panicked while it shut down'])

    def test_a_line_that_names_another_boot_is_not_the_end_of_this_one(self):
        # the clock put forward within the boot looked at last: its line's time falls after the start of
        # the boot after it, which went before its own look. Told by the time, the line was the later
        # boot's end, and the boot looked at last one that ended without a shutdown.
        for named, signatures in ((False, ['unexpected reset unread']), (True, ['unexpected reset cold'])):
            self.reporter.save('boots.json', {'last_boot': BOOT - 7200})
            self.started(BOOT - 3600)
            self.shut_down(BOOT - 1800, BOOT - 7200 if named else None)
            problems = self.reporter.from_reset()
            self.assertEqual([p['signature'] for p in problems], signatures, named)
        self.assertIn('The boot that started at %s ended without an orderly shutdown'
                      % self.reporter.iso(BOOT - 3600), problems[0]['summary'])

    def test_the_look_names_its_boot_and_a_look_again_in_it_finds_none_ended(self):
        self.reporter.save('boots.json', {'last_boot': BOOT - 3600})
        self.shut_down(BOOT - 60)
        self.assertEqual(self.reporter.from_reset(), [])
        self.assertEqual(self.machine.env().get(self.reporter.LOOKED), str(BOOT))
        # the clock stepped back within this boot, and the look run again by hand: the same boot
        self.machine.step(-3600)
        self.assertEqual(self.reporter.from_reset(), [])
        self.assertEqual(self.reporter.load('boots.json', {})['last_boot'], BOOT - 3600)
        self.assertEqual(self.machine.env().get(self.reporter.LOOKED), str(BOOT - 3600))
        # where kenv did not keep the name, that look took the step for a boot that ended, as before
        self.machine.env().clear()
        self.machine.step(3600)
        self.assertEqual([p['kind'] for p in self.reporter.from_reset()], ['unexpected-reset'])

    def at(self, when):
        """The clock the hooks' stand-ins read, for kern.boottime and date(1) alike."""
        with open(os.path.join(self.tmp, 'clock'), 'w') as f:
            f.write('%d\n' % when)

    def hook(self, level, name):
        """One of the hooks, in a copy that writes into this test's state, with sysctl, date and kenv
        answered from the test: the clock (at()) and this boot's kernel environment (Machine.env())."""
        hooks = os.path.join(HERE, '..', 'src', 'etc', 'rc.syshook.d')
        clock, env = os.path.join(self.tmp, 'clock'), os.path.join(self.tmp, 'kenv-value')
        with open(env, 'w') as f:
            f.write(self.machine.env().get('xgs.report.boot', ''))
        with open(os.path.join(hooks, level, name), encoding='utf-8') as f:
            text = f.read().replace('/var/db/os-xgs-npu/reports', self.state)
        for real, stand_in in (('/sbin/sysctl', 'echo "{ sec = $(cat %s), usec = 0 } Sat Oct 17 08:52:00 2026"' % clock),
                               ('/bin/date', 'cat %s' % clock), ('/bin/kenv', 'cat %s' % env)):
            path = os.path.join(self.tmp, os.path.basename(real))
            with open(path, 'w', newline='\n') as f:
                f.write('#!/bin/sh\n' + stand_in + '\n')
            os.chmod(path, 0o755)
            text = text.replace(real, path)
        path = os.path.join(self.tmp, name)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        self.assertEqual(subprocess.run(['/bin/sh', path], timeout=30).returncode, 0)

    @unittest.skipUnless(os.path.exists('/bin/sh') and sys.platform != 'win32', 'the hooks run under /bin/sh')
    def test_the_hooks_and_the_look_across_a_boot_that_went(self):
        """The early hook and the stop hook themselves, and the look at boot: a boot that went in its
        driver's load is the one reported at the next."""
        for boot, gone in ((BOOT - 7200, False), (BOOT - 3600, True), (BOOT, False)):
            self.at(boot)
            self.machine.boot = boot
            self.hook('early', '05-xgs-report')
            if gone:
                continue			# it went in its driver's load, before its look
            self.reporter.collect(at_boot=True)
            self.at(boot + 3000)
            if boot != BOOT:
                self.hook('stop', '90-xgs-report')
        reset = self.resets()
        self.assertEqual(len(reset), 1)
        self.assertIn('The boot that started at %s ended without an orderly shutdown'
                      % self.reporter.iso(BOOT - 3600), reset[0]['summary'])

    @unittest.skipUnless(os.path.exists('/bin/sh') and sys.platform != 'win32', 'the hooks run under /bin/sh')
    def test_the_stop_hook_names_the_boot_its_look_wrote_down(self):
        """#701 through the hooks themselves, with a message buffer the restart did not keep: a boot that
        started by a clock an hour ahead, looked at, the clock put back, then a reboot in order."""
        self.machine.dmesg = self.NO_BUFFER
        for kept in (True, False):
            self.machine.envs.clear()
            if os.path.exists(os.path.join(self.state, 'boots.json')):
                os.unlink(os.path.join(self.state, 'boots.json'))	# no look before this boot's
            self.machine.boot = BOOT - 3600		# the true start BOOT - 7200, read an hour ahead
            self.at(self.machine.boot)
            self.hook('early', '05-xgs-report')
            self.reporter.collect(at_boot=True)
            self.machine.step(-3600)			# ntpd's step
            if not kept:
                self.machine.env().clear()		# kenv refused the name: the line is the time alone
            self.at(BOOT - 7200 + 600)
            self.hook('stop', '90-xgs-report')
            with open(os.path.join(self.state, 'clean-shutdown'), encoding='utf-8') as f:
                self.assertEqual(f.read().split(), ['%d' % (BOOT - 6600)] + (['%d' % (BOOT - 3600)] if kept else []))
            self.machine.boot = BOOT
            self.at(BOOT)
            self.hook('early', '05-xgs-report')
            self.assertEqual([p['kind'] for p in self.reporter.from_reset()], [] if kept else ['unexpected-reset'])

    def test_untested_model_reports_are_told_apart_by_model(self):
        # #786: normalise() made AMDA0201 and AMDA0202 one string, and two models one issue.
        fp = self.reporter.fingerprint
        one = fp('os-xgs-npu', 'untested-model', 'untested model AMDA0201-0001 agrees', 'AMDA0201-0001')
        two = fp('os-xgs-npu', 'untested-model', 'untested model AMDA0202-0001 agrees', 'AMDA0202-0001')
        self.assertNotEqual(one, two)
        # the same model's report again, from another appliance or another boot, is the same one
        self.assertEqual(one, fp('os-xgs-npu', 'untested-model', 'untested model AMDA0201-0001 agrees',
                                 'AMDA0201-0001'))
        # and a problem with no key keeps the fingerprint it always had
        self.assertEqual(fp('os-xgs-npu', 'log-error', 'restore failed after 10 ms'),
                         fp('os-xgs-npu', 'log-error', 'restore failed after 20 ms', None))

    def manual(self, title, description, part='os-xgs-npu'):
        """A report written by hand, as the page sends it."""
        document = base64.b64encode(json.dumps({'title': title, 'description': description,
                                                'part': part}).encode()).decode()
        sys.stdout = open(os.devnull, 'w')
        try:
            self.reporter.main(['reporter.py', 'manual', document])
        finally:
            sys.stdout.close()
            sys.stdout = sys.__stdout__

    def test_manual_report_and_show(self):
        self.manual('The LCD shows garbage', 'Since the update, at 192.168.1.1', 'os-fanctl')
        row = self.reporter.listing()['rows'][0]
        self.assertEqual((row['part'], row['kind']), ('os-fanctl', 'manual'))
        shown = self.reporter.payload(self.reporter.entries()[row['id']], 'manual',
                                      self.reporter.system_block(), self.reporter.Scrubber())
        self.assertNotIn('192.168.1.1', shown['body'])
        self.assertIn('The LCD shows garbage', shown['title'])

    def test_1627_a_long_title_is_cut_between_two_words(self):
        """#1627: a title was cut at its 150th character, an update's message at its 100th, wherever that fell:
        #1417's ended with "its build failed (/var/db/os-xgs-npu/install", #1458's with "returned non-"."""
        brief = self.reporter.brief
        self.assertEqual(brief('as short as it is', 17), 'as short as it is')
        self.assertEqual(brief('install/install.sh installed everything but the driver: its build failed '
                               '(/var/db/os-xgs-npu/install.log says why)', 100),
                         'install/install.sh installed everything but the driver: its build failed...')
        self.assertEqual(brief('one, two, three', 13), 'one, two...')
        # one word alone: nothing to cut it at
        self.assertEqual(brief('x' * 40, 20), 'x' * 17 + '...')
        for width in range(20, 90):
            self.assertLessEqual(len(brief('a line of some words, of 12 characters and more: (as many as this)', width)), width)
        words = 'The front ports stay dark after the third restart of the evening. ' * 4
        self.manual(words, 'What was seen')
        row = self.reporter.listing()['rows'][0]
        self.assertTrue(row['title'].endswith('...'), row['title'])
        self.assertTrue(words.startswith(row['title'][:-3]))
        self.assertIn(words[len(row['title']) - 3], ' .')
        # and the issue's, whose kind comes before it, within what the relay takes
        shown = self.reporter.payload(self.reporter.entries()[row['id']], 'manual',
                                      self.reporter.system_block(), self.reporter.Scrubber())
        self.assertEqual(shown['title'], '[manual] ' + row['title'])
        self.assertLessEqual(len(shown['title']), 200)

    def test_a_report_seen_in_a_boot_before_this_one_says_its_table_is_this_boot_s(self):
        """#1403: the table is read as a report is sent; on 2026-12-21 a coprocessor seen not ready went out
        after a restart with "ready 1" and an uptime of one minute beside its evidence."""
        self.manual('The ports went down', 'Twice today', 'os-xgs-npu')
        entry = self.reporter.entries()[self.reporter.listing()['rows'][0]['id']]
        said = 'The table is read as this report is sent, in a boot that started after the problem was last seen'
        system = self.reporter.system_block()
        self.assertNotIn(said, self.reporter.payload(entry, 'manual', system, self.reporter.Scrubber())['body'])
        entry = dict(entry, last_seen=BOOT - 300)
        self.assertIn(said, self.reporter.payload(entry, 'manual', system, self.reporter.Scrubber())['body'])
        # one dated by the start of this boot, as a reset's report is, is of this boot
        entry = dict(entry, last_seen=BOOT)
        self.assertNotIn(said, self.reporter.payload(entry, 'manual', system, self.reporter.Scrubber())['body'])

    def test_a_time_by_a_clock_not_set_yet_is_said_so_and_not_taken_for_another_boot(self):
        """#1454: an XGS 107r1 sent a report seen "between 2020-07-01 00:20:12 UTC and 2020-07-01 00:20:12
        UTC", by its clock before it was set, from the boot it was seen in. Told by that time the sighting
        was years before the boot's start, and the sentence of #1403 would call the table another boot's."""
        self.manual('The ports went down', 'Once', 'os-xgs-npu')
        entry = self.reporter.entries()[self.reporter.listing()['rows'][0]['id']]
        system = self.reporter.system_block()

        def body(**seen):
            return self.reporter.payload(dict(entry, **seen), 'automatic', system, self.reporter.Scrubber())['body']

        later = 'The table is read as this report is sent, in a boot that started after the problem was last seen'
        unset = "by the appliance's clock before it was set, and not when the problem was seen"
        at = int(datetime.datetime(2020, 7, 1, 0, 20, 12, tzinfo=datetime.timezone.utc).timestamp())
        sent = body(first_seen=at, last_seen=at)
        self.assertNotIn(later, sent)
        self.assertIn('The times below are ' + unset + ': they are earlier than 2026-09-25', sent)
        # sent by its owner after a restart, the table is another boot's, and no time says so: that is said
        untold = 'They do not tell whether the table, read as this report is sent, is of the boot the evidence comes from'
        self.assertIn(untold, sent)
        self.assertNotIn(untold, body(first_seen=at, last_seen=BOOT - 300))
        # the line the relay reads the last sighting from keeps its form
        self.assertIn('Seen 1 time(s) between 2020-07-01 00:20:12 UTC and 2020-07-01 00:20:12 UTC. Sent '
                      'automatically', sent)
        # the first sighting by the clock before it was set and the last by the clock set: the first time
        # alone is said, and the last is judged as before - here, a boot before this one
        sent = body(first_seen=at, last_seen=BOOT - 300)
        self.assertIn('The first time below is ' + unset + ': it is earlier than 2026-09-25', sent)
        self.assertNotIn('The times below are', sent)
        self.assertIn(later, sent)
        # times by a clock that was set say nothing of it; the project's first day is a time that can be right
        for seen in ({}, {'first_seen': self.reporter.CLOCK_SET_BY, 'last_seen': self.reporter.CLOCK_SET_BY}):
            self.assertNotIn(unset, body(**seen))

    def test_a_crash_dump_older_than_the_project_keeps_its_own_time(self):
        """A firewall that ran OPNsense before os-xgs-npu was installed can hold a dump from then: its time is
        its file's, and right, and the table is a later boot's."""
        crash = os.path.join(self.root, 'var/crash')
        os.makedirs(crash, exist_ok=True)
        with open(os.path.join(crash, 'info.0'), 'w') as f:
            f.write('Dump header from device: /dev/ada0p3\n  Panic String: page fault\n')
        at = int(datetime.datetime(2026, 5, 10, 8, 0, tzinfo=datetime.timezone.utc).timestamp())
        os.utime(os.path.join(crash, 'info.0'), (at, at))
        self.collect()
        panics = [e for e in self.reporter.entries().values() if e['kind'] == 'kernel-panic']
        self.assertEqual([e['last_seen'] for e in panics], [at])
        sent = self.reporter.payload(panics[0], 'automatic', self.reporter.system_block(),
                                     self.reporter.Scrubber())['body']
        self.assertNotIn("the appliance's clock before it was set", sent)
        self.assertIn('in a boot that started after the problem was last seen', sent)
        self.assertIn('between 2026-05-10 08:00:00 UTC and 2026-05-10 08:00:00 UTC', sent)

    def test_the_kernel_row_is_the_running_kernel_with_the_one_on_disk_beside_it(self):
        """#1072, P10 (2026-11-06): the release came from freebsd-version -k - the kernel on disk - and
        the commit from the running one, so between an update and its reboot the row named a kernel that
        does not exist."""
        self.assertEqual(self.reporter.system_block()['kernel'], '15.1-RELEASE-p4 abbbe67a45e7')
        self.machine.on_disk = '15.1-RELEASE-p6'
        self.assertEqual(self.reporter.system_block()['kernel'],
                         '15.1-RELEASE-p4 abbbe67a45e7 (the next boot takes 15.1-RELEASE-p6, installed)')

    def test_manual_reports_are_their_owners_own(self):
        """Issue 975: one title was one report, the second's text dropped here or filed elsewhere."""
        def written():
            return sorted((e['title'], e['summary'], e['count'])
                          for e in self.reporter.entries().values() if e['kind'] == 'manual')

        # One title, two texts: two reports, each with its own text.
        self.manual('question', 'the offload counter stays at 0')
        self.manual('question', 'Port2 is slower with hardware offload')
        # Titles that differ in their numbers alone are two reports as well.
        self.manual('XGS 2300 Port 2 drops', 'after the update')
        self.manual('XGS 3300 Port 3 drops', 'after the update')
        self.assertEqual(written(), [('XGS 2300 Port 2 drops', 'after the update', 1),
                                     ('XGS 3300 Port 3 drops', 'after the update', 1),
                                     ('question', 'Port2 is slower with hardware offload', 1),
                                     ('question', 'the offload counter stays at 0', 1)])

        # The same report sent again from this appliance is counted on the first.
        self.manual('question', 'the offload counter stays at 0')
        self.assertIn(('question', 'the offload counter stays at 0', 2), written())
        self.assertEqual(len(written()), 4)

        # The same title and text from another appliance is that appliance's own report: the relay
        # files reports by their fingerprint, so this one never lands on another owner's issue.
        own = self.reporter.appliance_id
        try:
            self.reporter.appliance_id = lambda: 'another-appliance'
            self.manual('question', 'the offload counter stays at 0')
        finally:
            self.reporter.appliance_id = own
        self.assertEqual(len(written()), 5)
        self.assertEqual(sorted(c for t, s, c in written() if s == 'the offload counter stays at 0'), [1, 2])

        # And none carries the fingerprint a title alone gives, which every appliance's "question" shared.
        keyless = self.reporter.fingerprint('os-xgs-npu', 'manual', 'manual question')
        self.assertNotIn(keyless, self.reporter.entries())


class ResetReasonTest(unittest.TestCase):
    """scripts/xgs/reset_reason.py against a file standing in for /dev/mem and a made-up dmesg.boot."""

    AMD = 'CPU: AMD Ryzen Embedded V1780B (3352.67-MHz K8-class CPU)\n  Origin="AuthenticAMD"  Id=0x810f11  Family=0x17  Model=0x11  Stepping=1\n'

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='reset-reason-')
        self.mem = os.path.join(self.tmp, 'mem')
        self.dmesg = os.path.join(self.tmp, 'dmesg.boot')
        self.kept = os.path.join(self.tmp, 'db', 'reset-reason.json')
        with open(self.mem, 'wb') as handle:
            handle.write(bytes(16) + (0x02080800).to_bytes(4, 'little') + bytes(12))
        os.environ.update({'XGS_RESET_MEM': self.mem, 'XGS_RESET_OFFSET': '16',
                           'XGS_RESET_DMESG': self.dmesg, 'XGS_RESET_STATE': self.kept})
        spec = importlib.util.spec_from_file_location(
            'reset_reason', os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'reset_reason.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.module.log = lambda message: None
        self.module.boot_time = lambda: BOOT
        # and no kenv: on FreeBSD the real one would set the mark of a read in the test machine's own
        # kernel environment, which every later run there took for this boot's read (issue 1427)
        self.module.KENV = os.path.join(self.tmp, 'no-kenv')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def boot(self, dmesg):
        with open(self.dmesg, 'w', encoding='utf-8') as handle:
            handle.write(dmesg)
        sys.stdout = open(os.devnull, 'w')
        try:
            self.module.main(['reset_reason.py', 'boot'])
        finally:
            sys.stdout.close()
            sys.stdout = sys.__stdout__

    def test_the_record_is_read_kept_and_written_back(self):
        self.boot(self.AMD)
        with open(self.kept, encoding='utf-8') as handle:
            kept = json.load(handle)
        self.assertEqual((kept['boot'], kept['value'], kept['cleared']), (BOOT, '0x02080800', True))
        self.assertEqual([b['bit'] for b in kept['bits']], [11, 19, 25])
        self.assertEqual(kept['bits'][2]['reason'], 'the hardware watchdog expired')
        self.assertIn('no published meaning', kept['bits'][0]['reason'])
        # written back as it was read: on the chipset that clears the bits; a file keeps them
        self.assertEqual(kept['after'], '0x02080800')
        # once a boot: a second read at the same boot keeps the first
        with open(self.mem, 'r+b') as handle:
            handle.seek(16)
            handle.write(bytes(4))
        self.boot(self.AMD)
        with open(self.kept, encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['value'], '0x02080800')

    def test_nothing_is_read_where_the_register_does_not_exist(self):
        for dmesg in ('  Origin="GenuineIntel"  Id=0x906ea  Family=0x6  Model=0x9e\n',
                      '  Origin="AuthenticAMD"  Id=0x730f01  Family=0x16  Model=0x30\n'):
            self.boot(dmesg)
            self.assertFalse(os.path.exists(self.kept))

    def test_describe(self):
        self.assertEqual(self.module.describe(0), '0x00000000 - no cause recorded')
        self.assertEqual(self.module.describe(1 << 27),
                         '0x08000000 - bit 27: a sync flood after an uncorrected error')


class CountTest(unittest.TestCase):
    """scripts/xgs/count.py: off unless the owner turned "Count this appliance" on (2026-10-23)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='count-')
        spec = importlib.util.spec_from_file_location(
            'count', os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'count.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.module.CONFIG = os.path.join(self.tmp, 'config.xml')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def config(self, reporting):
        with open(self.module.CONFIG, 'w', encoding='utf-8') as handle:
            handle.write('<?xml version="1.0"?>\n<opnsense><OPNsense><XGS>%s</XGS></OPNsense></opnsense>\n' % reporting)

    def test_off_unless_turned_on(self):
        self.assertFalse(self.module.enabled())		# no config.xml at all
        self.config('')
        self.assertFalse(self.module.enabled())		# the plugin never saved
        self.config('<reporting><mode>manual</mode></reporting>')
        self.assertFalse(self.module.enabled())
        self.config('<reporting><count>0</count></reporting>')
        self.assertFalse(self.module.enabled())
        self.config('<reporting><count>1</count></reporting>')
        self.assertTrue(self.module.enabled())


if __name__ == '__main__':
    unittest.main(verbosity=2)
