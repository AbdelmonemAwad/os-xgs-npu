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
"""The boot screen, src/opnsense/scripts/xgs/bootscreen.py (docs/boot-screen.md), off the appliance:
a boot's stages read from its lines as the XGS 3300 and the XGS 136 write them, the appliance and
its family as models.py names them, rc's lines put in and taken out, the settings held to their
bounds, the desktops without a front panel, a record downloaded cleaned, and the design's origin:
its credit at the foot of every boot drawn and in every record and download.

The lines below are the ones the plugin's own scripts and drivers write (bringup.sh, 06-npuctl,
07-npuep, 08-octep, npuep.c), with their own times, not invented ones, so a change of one of them that the screen would no
longer follow fails here.

    python3 tools/test-bootscreen.py
"""
import base64
import importlib.util
import inspect
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'bootscreen.py')
TMP = tempfile.mkdtemp(prefix='xgs-bootscreen-')
os.environ['XGS_BOOT_RECORDS'] = os.path.join(TMP, 'records')
os.environ['XGS_BOOT_CONF'] = os.path.join(TMP, 'xgs-bootscreen.conf')
os.environ['XGS_REPORT_ROOT'] = os.path.join(TMP, 'machine')       # the reporter's files, for cleaned()
os.environ.setdefault('XGS_PLANAR_SERIAL', 'none')                  # no assembly: the system version decides

spec = importlib.util.spec_from_file_location('bootscreen', SCRIPT)
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)

# what an XGS 3300 writes: rc's lines, with the early hooks' names, and bringup.sh's log
OCTEONTX = [
    ('console', "Mounting filesystems..."),
    ('console', ">>> Invoking early script 'xgs-report'"),
    ('console', ">>> Invoking early script 'octep'"),
    ('log', 'loaded /boot/modules/octep.ko'),
    ('log', 'handshake completed'),
    ('log', 'the coprocessor was taken as gone, its readiness register without its magic for 20s (#768); '
            'it is taken up again here, as recover.sh does'),
    ('log', 'loaded /boot/modules/octep.ko'),
    ('log', 'handshake completed'),
    ('log', 'rpc facility configured after 52 s'),
    ('log', 'netagent answering after 61 s'),
    ('log', 'panel: oxp1-oxp12 bound'),
    ('console', 'octep: front ports ready after 74s - OPNsense can configure them'),
    ('console', ">>> Invoking early script 'xgs-assign'"),
    ('console', 'Launching the init system...done.'),
    ('console', 'Configuring firewall.......done.'),
    ('console', 'Configuring loopback interface...done.'),
    ('console', 'Starting web GUI...done.'),
    ('console', ">>> Invoking start script 'xgs-report'"),
    ('console', 'Root file system: /dev/gpt/rootfs'),
]

# what an XGS 136 writes: 06-npuctl's and 07-npuep's lines on rc's console, the driver's in the kernel's
ARMADA = [
    ('console', ">>> Invoking early script 'npuctl'"),
    ('console', 'npuctl: NPU reset pulsed on gpioc0: ok'),
    ('console', ">>> Invoking early script 'npuep'"),
    ('kernel', '[31] npuep0: the facility table was complete after 2 reads'),
    ('kernel', '[31] npuep0: the facility table was complete after 2 reads'),     # read whole again
    ('kernel', '[33] npuep0: handshake 0x5a5a0001 after HOST_ALIVE'),
    ('kernel', '[34] npuep0: giu: MGMT_ECHO answered - the command channel is up'),
    ('console', 'npuep: front ports present after 38 s'),
    ('console', 'npuep: offload gate after 40 s'),
    ('console', ">>> Invoking early script 'xgs-assign'"),
    ('console', 'Launching the init system...done.'),
    ('console', 'Root file system: /dev/gpt/rootfs'),
]


def run(boot, lines):
    t = 1.0
    for where, text in lines:
        if where == 'console':
            boot.line(text, t)
        else:
            boot.own_line(where, text, t)
        t += 1.0
    boot.finish(t, True)
    return {s['key']: s for s in boot.doc()}


class Families(unittest.TestCase):
    def test_two_families_only(self):
        self.assertEqual(sorted(bs.FAMILIES), ['armada', 'octeontx'])

    def test_octeontx_steps_and_taken_again(self):
        boot = bs.Boot(True, family='octeontx')
        doc = run(boot, OCTEONTX)
        c = doc['coprocessor']
        self.assertEqual(c['family'], 'OCTEON TX')
        self.assertEqual((c['reached'], c['of'], c['again']), (6, 6, 1))
        self.assertEqual([m[1] for m in c['milestones']],
                         ['driver loaded', 'handshake done', 'again', 'driver loaded', 'handshake done',
                          'fast path up', 'NetAgent answers', 'ports bound', 'front ports'])
        self.assertTrue(c['result'].startswith('octep: front ports ready after'))
        self.assertEqual(c['state'], 'pass')
        self.assertEqual(boot.number(bs.READY), '8/8')

    def test_armada_steps_kernel_lines_once(self):
        boot = bs.Boot(True, family='armada')
        doc = run(boot, ARMADA)
        c = doc['coprocessor']
        self.assertEqual((c['family'], c['reached'], c['of'], c['again']), ('ARMADA', 6, 6, 0))
        self.assertEqual(sum(1 for o in boot.own if 'facility table' in o[2]), 1)

    def test_no_driven_family_seven_stages(self):
        boot = bs.Boot(False, family='octeontx')
        doc = run(boot, OCTEONTX)
        self.assertEqual(doc['coprocessor']['state'], 'none')
        self.assertNotIn('family', doc['coprocessor'])
        self.assertEqual(boot.number(bs.READY), '7/7')

    def test_a_failure_in_stage_two(self):
        boot = bs.Boot(True, family='octeontx')
        lines = OCTEONTX[:5] + [('console', 'octep: bring-up did not finish after 247s; carrying on so the firewall '
                                            'still boots - see the octep messages in dmesg and in this log for why')]
        doc = run(boot, lines)
        self.assertEqual(doc['coprocessor']['state'], 'fail')
        self.assertIn('did not finish', doc['coprocessor']['reason'][0])

    def test_label(self):
        self.assertEqual(bs.family_label({'family': 'armada'}), 'ARMADA')
        self.assertEqual(bs.family_label({'family': 'octeontx', 'family_name': 'OCTEON TX'}), 'OCTEON TX')
        self.assertEqual(bs.family_label({'family': ''}), '')


class Appliance(unittest.TestCase):
    def named(self, version, product='XGS'):
        os.environ['XGS_SYSTEM_VERSION'], os.environ['XGS_SYSTEM_PRODUCT'] = version, product
        try:
            return bs.appliance()
        finally:
            del os.environ['XGS_SYSTEM_VERSION'], os.environ['XGS_SYSTEM_PRODUCT']

    def test_models_name_them(self):
        self.assertEqual(self.named('3300r1'), ('XGS 3300', 'octeontx', 'OCTEON TX'))
        self.assertEqual(self.named('136r2'), ('XGS 136', 'armada', 'ARMADA'))

    def test_a_family_not_driven_has_no_stage_two(self):
        name, fam, _ = self.named('4500r3')
        self.assertEqual(name, 'XGS 4500')
        self.assertNotIn(fam, bs.FAMILIES)

    def test_another_machine(self):
        self.assertEqual(self.named('3300r1', product='Other'), ('', '', ''))


class Rc(unittest.TestCase):
    RC = '\n'.join(['#!/bin/sh', '/usr/local/etc/rc.subr.d/var', 'echo "done."', 'stuff',
                    '/usr/local/sbin/opnsense-shell banner', 'exit 0', ''])

    def test_lines_in_and_out(self):
        text = bs.rc_with_lines(self.RC)
        self.assertIsNotNone(text)
        marked = [x for x in text.split('\n') if x.endswith('# ' + bs.MARK)]
        self.assertEqual(len(marked), len(bs.RC_START) + len(bs.RC_END))
        lines = text.split('\n')
        self.assertLess(lines.index('/usr/local/etc/rc.subr.d/var'), lines.index(bs.RC_START[0]))
        self.assertLess(lines.index(bs.RC_END[-1]), lines.index('/usr/local/sbin/opnsense-shell banner'))
        self.assertEqual(bs.rc_with_lines(text), text)          # put in twice is put in once

    def test_rc_boot_d(self):
        # OPNsense 26.7.11p3 moved rc's boot steps from rc.subr.d to rc.boot.d (#1367): the start still
        # goes right after /var is set up, not after ldconfig
        rc = '\n'.join(['#!/bin/sh', '/usr/local/etc/rc.boot.d/var', '/usr/local/etc/rc.boot.d/tmp',
                        '/etc/rc.d/ldconfig start 2> /dev/null', 'echo "done."', 'stuff',
                        '/usr/local/sbin/opnsense-shell banner', 'exit 0', ''])
        lines = bs.rc_with_lines(rc).split('\n')
        self.assertEqual(lines.index(bs.RC_START[0]), lines.index('/usr/local/etc/rc.boot.d/var') + 1)
        self.assertLess(lines.index(bs.RC_START[-1]), lines.index('/usr/local/etc/rc.boot.d/tmp'))

    def test_unknown_layout_left_alone(self):
        self.assertIsNone(bs.rc_with_lines('#!/bin/sh\nexit 0\n'))

    def test_ensure_and_remove_in_a_tree(self):
        root = os.path.join(TMP, 'root')
        os.makedirs(root + os.path.dirname(bs.RC))
        with open(root + bs.RC, 'w', encoding='utf-8') as f:
            f.write(self.RC)
        for cmd, check in (('ensure', True), ('remove', False)):
            r = subprocess.run([sys.executable, '-I', SCRIPT, cmd, root], capture_output=True, text=True,
                               env=dict(os.environ))
            self.assertEqual(json.loads(r.stdout)['status'], 'ok', r.stderr)
            with open(root + bs.RC, encoding='utf-8') as f:
                self.assertEqual(bs.MARK in f.read(), check)
            self.assertEqual(os.path.exists(root + bs.LOADER_CONF), check)
            self.assertEqual(os.path.exists(root + bs.LOCAL_LUA), check)


class Settings(unittest.TestCase):
    def test_bounds(self):
        with open(bs.CONF, 'w', encoding='utf-8') as f:
            json.dump({'mode': 'nonsense', 'keep_boots': 1000, 'keep_days': 0, 'keep_mb': 'x', 'other': 1}, f)
        try:
            conf = bs.settings()
        finally:
            os.unlink(bs.CONF)
        self.assertEqual(conf, {'mode': 'stages', 'keep_boots': 100, 'keep_days': 1, 'keep_mb': 5, 'colour': True})

    def test_no_send(self):
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'send', '20261218T131300Z'], capture_output=True,
                           text=True, env=dict(os.environ))
        self.assertIn('usage', r.stdout + r.stderr)
        self.assertNotIn('send', bs.main.__code__.co_consts)


class Narrow(unittest.TestCase):
    def test_live_rows_cut_at_the_edge(self):
        # a live row wider than the terminal must not wrap onto a second row: the cursor is taken up one
        # row per live row, so a wrapped row would leave the stage's row behind on every redraw
        screen = bs.Screen(False)
        buf = io.StringIO()
        with mock.patch('sys.stdout', buf):
            screen.show(['  3/8  System  ' + '#' * 60, '  > ' + 'x' * 70])
            screen.show(['  3/8  System  ' + '#' * 61, '  > y'])
        out = buf.getvalue()
        self.assertIn('\033[?7l', out, 'live rows are drawn with autowrap off')
        self.assertIn('\033[?7h', out, 'autowrap is on again after the live rows')


class Panel(unittest.TestCase):
    def test_desktops(self):
        for version, desktop in (('136r2', True), ('87Wr1', True), ('3300r1', False), ('5500r1', False)):
            self.assertEqual(bool(bs.DESKTOP.match(version)), desktop, version)


class Export(unittest.TestCase):
    def test_cleaned_as_the_reports_are(self):
        rid = '20261218T131300Z'
        d = os.path.join(bs.RECORDS, rid)
        os.makedirs(d)
        doc = {'id': rid, 'mode': 'stages', 'model': 'XGS 3300', 'family': 'octeontx', 'result': 'pass',
               'version': '26.7', 'stages': bs.Boot(True, family='octeontx').doc()}
        for name in ('meta.json', 'summary.json'):
            with open(os.path.join(d, name), 'w', encoding='utf-8') as f:
                json.dump(doc, f)
        with open(os.path.join(d, 'console.txt'), 'w', encoding='utf-8') as f:
            f.write('igc0: Ethernet address de:ad:be:ef:00:01\nDHCP 192.0.2.40 bound\n')
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'export', rid, 'text'], capture_output=True,
                           text=True, env=dict(os.environ))
        out = json.loads(r.stdout)
        self.assertEqual(out['status'], 'ok', r.stdout + r.stderr)
        text = base64.b64decode(out['data']).decode('utf-8')
        self.assertNotIn('de:ad:be:ef:00:01', text)
        self.assertNotIn('192.0.2.40', text)
        self.assertIn('XGS 3300', text)
        self.assertIn(bs.CREDIT, text)
        self.assertIn('first drawn 2026-12-18', text)
        for kind in ('html', 'json'):
            r = subprocess.run([sys.executable, '-I', SCRIPT, 'export', rid, kind], capture_output=True,
                               text=True, env=dict(os.environ))
            body = base64.b64decode(json.loads(r.stdout)['data']).decode('utf-8')
            self.assertIn('www.npuforge.org', body, kind)
            self.assertIn('Abdelmonem Awad', body, kind)


class Origin(unittest.TestCase):
    def test_credit_and_origin(self):
        self.assertEqual(bs.CREDIT, 'Boot screen of os-xgs-npu - (c) 2026 Abdelmonem Awad - www.npuforge.org')
        self.assertLessEqual(len(bs.CREDIT) + 2, bs.WIDTH)
        self.assertEqual((bs.ORIGIN['author'], bs.ORIGIN['first'], bs.ORIGIN['licence']),
                         ('Abdelmonem Awad', '2026-12-18', 'BSD-2-Clause'))
        self.assertIn("'  ' + CREDIT", inspect.getsource(bs.render))      # the foot of every boot drawn
        with open(SCRIPT, encoding='utf-8') as f:
            head = f.read(1200)
        self.assertIn('Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', head)

    def test_the_mark_holds_the_design(self):
        self.assertTrue(bs.design_kept())
        with open(SCRIPT, encoding='utf-8') as f:
            text = f.read()
        for old, new in ((bs.CREDIT, 'Boot screen - www.example.org'),
                         ("'first': '2026-12-18'", "'first': '2027-01-01'"),
                         ("('ready', 'Ready')", "('ready', 'Done')"),
                         ("PANEL_SITE = ('NPUforge', 'www.npuforge.org')", "PANEL_SITE = ('Other', 'www.example.org')")):
            self.assertEqual(text.count(old), 1, old)
            copy = os.path.join(TMP, 'copy', 'bootscreen.py')
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            with open(copy, 'w', encoding='utf-8') as f:
                f.write(text.replace(old, new))
            records = os.path.join(TMP, 'copy', 'records')
            r = subprocess.run([sys.executable, '-I', copy, 'begin', '1'], capture_output=True, text=True,
                               env=dict(os.environ, XGS_BOOT_RECORDS=records))
            self.assertEqual(r.stdout, '', new)                  # no screen: rc writes to the console
            rid = sorted(os.listdir(records))[-1]
            with open(os.path.join(records, rid, 'meta.json'), encoding='utf-8') as f:
                meta = json.load(f)
            self.assertEqual(meta['mode'], 'lines', new)
            self.assertEqual(meta['origin']['author'], 'Abdelmonem Awad', new)     # every record's origin
            self.assertTrue(meta['design'].startswith('altered'), new)
            shutil.rmtree(os.path.join(TMP, 'copy'))

    def test_heading_says_where_the_system_came_from(self):
        image = bs.header_rows({'image': True, 'version': '26.7.11', 'model': 'XGS 3300', 'family': 'octeontx'})
        plain = bs.header_rows({'image': False, 'version': '26.7.11', 'model': 'XGS 136', 'family': 'armada'})
        self.assertTrue(image[0].strip().startswith('XGS image - based on OPNsense 26.7'))
        self.assertTrue(image[0].rstrip().endswith('XGS 3300 - OCTEON TX'))
        self.assertTrue(plain[0].strip().startswith('OPNsense 26.7 - os-xgs-npu'))
        self.assertTrue(plain[0].rstrip().endswith('XGS 136 - ARMADA'))


if __name__ == '__main__':
    try:
        unittest.main(verbosity=2)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
