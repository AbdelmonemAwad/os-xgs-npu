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
bounds, the desktops without a front panel, a record downloaded cleaned, a first start from the
factory configuration (#1491), a start at whose end no front port is up (#1603), and the design's
origin: its credit at the foot of every boot drawn and in every record and download.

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
import re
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

    def test_the_page_names_every_step(self):
        # XGS: Boot Records says a step in the page's language: by these names
        with open(os.path.join(ROOT, 'src/opnsense/mvc/app/views/OPNsense/XGS/boot.volt'), encoding='utf-8') as handle:
            names = handle.read().split('const STEP_NAMES = {', 1)[1].split('};', 1)[0]
        said = re.findall(r'''^ +'([^']+)': "\{\{ lang\._\('([^']+)'\) \}\}",?$''', names, re.M)
        self.assertEqual([a for a, b in said if a != b], [])
        self.assertEqual(sorted(a for a, b in said),
                         sorted({name for f in bs.FAMILIES.values() for _, _, name in f['steps']} | {'again'}))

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

    def test_no_front_port_is_a_failure_in_stage_two(self):
        """07-npuep's own words for a network agent that has not answered: the record said "pass" (#1503)."""
        with open(os.path.join(ROOT, 'src', 'etc', 'rc.syshook.d', 'early', '07-npuep'), encoding='utf-8') as f:
            said = re.search(r'log "(no front port is up[^"]*)"', f.read()).group(1).replace('${k}', '30')
        doc = run(bs.Boot(True, family='armada'), ARMADA[:9] + [('console', 'npuep: ' + said)] + ARMADA[9:])
        self.assertEqual(doc['coprocessor']['state'], 'fail')
        self.assertEqual(doc['coprocessor']['reason'],         # as much of it as a line of the screen holds
                         ['npuep: no front port is up: the network agent has not answered ...'])
        self.assertEqual(doc['system']['state'], 'pass')

    def test_label(self):
        self.assertEqual(bs.family_label({'family': 'armada'}), 'ARMADA')
        self.assertEqual(bs.family_label({'family': 'octeontx', 'family_name': 'OCTEON TX'}), 'OCTEON TX')
        self.assertEqual(bs.family_label({'family': ''}), '')


class Terminal:
    """A terminal of so many columns, as far as the boot screen uses one: the text, the cursor taken back
    and up, the end of a row or of the screen erased, a long row wrapped or cut."""

    def __init__(self, columns):
        self.columns, self.rows, self.row, self.col, self.full, self.wraps = columns, [''], 0, 0, False, True

    def text(self, ch):
        if self.full and self.wraps:
            self.down()
            self.col = 0
        self.full = False
        line = self.rows[self.row].ljust(self.col)
        self.rows[self.row] = line[:self.col] + ch + line[self.col + 1:]
        if self.col + 1 < self.columns:
            self.col += 1
        else:
            self.full = True

    def down(self):
        self.row += 1
        if self.row == len(self.rows):
            self.rows.append('')

    def write(self, data):
        for code, n, end, ch in re.findall(r'(\033\[(\??[0-9;]*)([A-Za-z]))|([^\033])', data):
            if code:
                if end == 'A':
                    self.row, self.full = max(0, self.row - int(n or 1)), False
                elif end in 'KJ':
                    self.rows[self.row] = self.rows[self.row][:self.col]
                    if end == 'J':
                        del self.rows[self.row + 1:]
                elif n == '?7':
                    self.wraps = end == 'h'
            elif ch == '\r':
                self.col, self.full = 0, False
            elif ch == '\n':
                self.down()
            else:
                self.text(ch)


class Drawn(unittest.TestCase):
    def boot(self, columns, lines, coprocessor, family):
        """A boot drawn as the script draws one, in a terminal of so many columns."""
        terminal = Terminal(columns)
        screen = bs.Screen(True)
        screen.put = terminal.write
        boot = bs.Boot(coprocessor, family=family)
        done = [0]

        def settle(now, upto):
            rows = []
            for i in range(done[0], upto):
                rows += bs.stage_rows(screen, boot, i, now, 0) if i in boot.drawn() else []
            done[0] = max(done[0], upto)
            if rows:
                screen.fix(rows)

        screen.fix(bs.header_rows({'version': '26.7.11', 'boottime': 1, 'model': 'XGS 3300'}))
        now = 1.0
        for where, text in lines:
            if where == 'console':
                boot.line(text, now)
            else:
                boot.own_line(where, text, now)
            for tick in range(3):
                now += 0.5
                settle(now, boot.cur)
                screen.show(bs.stage_rows(screen, boot, boot.cur, now, tick, reasons=False) +
                            [bs.step_row(boot, 'x' * 90 if tick == 1 else '', now)])
        boot.finish(now, True)
        settle(now, len(bs.STAGES))
        screen.fix([bs.RULE])
        return terminal

    def test_each_stage_once_in_a_console_of_any_width(self):
        for what in ((OCTEONTX, True, 'octeontx'), (ARMADA, True, 'armada'), (ARMADA, False, '')):
            whole = [r.rstrip() for r in self.boot(80, *what).rows]
            count = 8 if what[1] else 7
            for columns in (36, 59, 75, 76, 80, 132):
                terminal = self.boot(columns, *what)
                rows = [r.rstrip() for r in terminal.rows]
                stages = [r.split()[0] for r in rows if re.match(r' +[1-8]/[78] ', r)]
                self.assertEqual(stages, ['%d/%d' % (i + 1, count) for i in range(count)], columns)
                self.assertFalse([r for r in rows if ' > ' in r or 'xxx' in r], 'a row of a stage that ran stays')
                # wrapped, not cut: every row written for good is there to its end
                self.assertEqual(''.join(rows).replace(' ', ''), ''.join(whole).replace(' ', ''), columns)
                self.assertTrue(terminal.wraps, 'the terminal wraps again')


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


# what OPNsense prints at a first start from its factory configuration: its early hooks 10 and 15, then the
# rest of a boot that ends well
FIRST = [
    ('console', ">>> Invoking early script 'configd'"),
    ('console', ">>> Invoking early script 'templates'"),
    ('console', 'Generating configuration: templates...failed'),
    ('console', ">>> Invoking early script 'xgs-assign'"),
    ('console', 'Launching the init system...done.'),
    ('console', 'Initializing...........done.'),
    ('console', 'Configuring firewall.......done.'),
    ('console', 'Configuring WAN interface...done.'),
    ('console', 'Starting web GUI...done.'),
    ('console', ">>> Invoking start script 'xgs-report'"),
    ('console', 'Root file system: /dev/gpt/rootfs'),
]


class FirstStart(unittest.TestCase):
    """A start from OPNsense's factory configuration: its one line that fails at each of them is not counted, and
    the record says why; that line at another start and any other failure at this one are FAIL as before."""

    def states(self, factory, lines=FIRST):
        boot = bs.Boot(False, factory=factory)
        doc = run(boot, lines)
        return boot, doc, {k: s['state'] for k, s in doc.items() if s['state'] not in ('pass', 'none')}

    def test_its_line_is_not_counted_and_the_record_says_why(self):
        boot, doc, others = self.states(True)
        self.assertEqual((others, boot.first_fail), ({}, None))
        self.assertEqual((doc['system']['reason'], doc['system']['fails'], doc['system']['note']), ([], 0, bs.FACTORY_NOTE))
        self.assertEqual([k for k, s in doc.items() if 'note' in s], ['system'])
        self.assertIn('Generating configuration: templates...failed', [x for _t, x in boot.lines[bs.SYSTEM]])

    def test_the_same_line_at_any_other_start(self):
        boot, doc, others = self.states(False)
        self.assertEqual((others, boot.first_fail), ({'system': 'fail'}, bs.SYSTEM))
        self.assertEqual(doc['system']['reason'], ['Generating configuration: templates...failed'])
        self.assertNotIn('note', doc['system'])

    def test_any_other_failure_at_a_first_start(self):
        for at, line, stage in ((3, 'Generating configuration: OPNsense/IDS...failed', 'system'),
                                (3, 'templates...failed', 'system'),
                                (3, "PHP Fatal error:  Uncaught Error in /usr/local/etc/inc/config.inc:1", 'system'),
                                (6, 'Configuring firewall.......failed', 'firewall'),
                                (9, 'Starting web GUI...failed', 'services'),
                                (10, ">>> Error in start script '50-netflow'", 'plugins')):
            boot, doc, others = self.states(True, FIRST[:at] + [('console', line)] + FIRST[at:])
            self.assertEqual((others, doc[stage]['fails'], len(doc[stage]['reason'])), ({stage: 'fail'}, 1, 1), line)
            self.assertEqual(doc['system']['note'], bs.FACTORY_NOTE)

    def test_a_first_start_is_known_by_the_factorys_own_file(self):
        folder = os.path.join(TMP, 'conf')
        os.makedirs(folder)
        used, factory = os.path.join(folder, 'used.xml'), os.path.join(folder, 'factory.xml')

        def write(path, text):
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
        with mock.patch.object(bs, 'CONFIGS', (used, factory)):
            self.assertIs(bs.factory_config(), False, 'neither file is there')
            write(factory, '<opnsense>\n</opnsense>\n')
            self.assertIs(bs.factory_config(), False, 'no configuration in use')
            write(used, '')
            self.assertIs(bs.factory_config(), False, 'an empty one')
            write(used, '<opnsense>\n</opnsense>\n')
            self.assertIs(bs.factory_config(), True)
            write(used, '<opnsense>\n  <revision/>\n</opnsense>\n')
            self.assertIs(bs.factory_config(), False, 'saved once: the migrations of the first start have been through')
            os.unlink(factory)
            write(used, '')
            self.assertIs(bs.factory_config(), False, 'nothing is not the same as nothing')
        self.assertEqual(bs.CONFIGS, ('/conf/config.xml', '/usr/local/etc/config.xml'))

    def begun(self, factory):
        """This boot's record, begun as rc begins it; the boot shown with every line, so that no screen is
        started."""
        shutil.rmtree(bs.RECORDS, ignore_errors=True)
        with mock.patch.object(bs, 'factory_config', lambda: factory), \
                mock.patch.object(bs, 'this_boot_mode', lambda: 'lines'), \
                mock.patch.object(bs, 'boottime', lambda: 1798372800):
            bs.cmd_begin(os.getpid())
            path = bs.current_record()
        with open(os.path.join(path, 'meta.json'), encoding='utf-8') as f:
            self.assertIs(json.load(f)['factory'], factory)
        return path

    def ended(self, path):
        """The record completed: with no screen the stages are read from the kernel's buffer."""
        kernel = ''.join('[%d] %s\n' % (n + 5, text) for n, (_where, text) in enumerate(FIRST))
        with mock.patch.object(bs, 'command', lambda args, timeout=10: kernel if 'dmesg' in args[0] else ''), \
                mock.patch.object(bs, 'boottime', lambda: 1798372800):
            bs.cmd_end()
        return bs.summary_of(path)

    def test_a_boot_shown_with_every_line(self):
        for factory, result in ((True, 'pass'), (False, 'fail')):
            doc = self.ended(self.begun(factory))
            self.assertEqual((doc['result'], doc['keep'], doc['factory']), (result, not factory, factory))
            self.assertEqual([s.get('note') for s in doc['stages'] if s['key'] == 'system'],
                             [bs.FACTORY_NOTE if factory else None])

    def test_a_first_start_that_never_ended(self):
        """Its record is read again at the next start, by what it began with."""
        for factory, fails in ((True, 0), (False, 1)):
            path = self.begun(factory)
            with open(os.path.join(path, 'timed.log'), 'w', encoding='utf-8') as f:
                f.write(''.join('%d.000 %s\n' % (n + 5, text) for n, (_where, text) in enumerate(FIRST[:7])))
            bs.unfinished(os.path.basename(path), path)
            doc = bs.summary_of(path)
            system = [s for s in doc['stages'] if s['key'] == 'system'][0]
            self.assertEqual((doc['result'], system['fails'], system.get('note')),
                             ('unfinished', fails, bs.FACTORY_NOTE if factory else None))

    def test_as_the_screen_draws_it(self):
        for factory, state, words in ((True, 'pass', '7 PASS.'), (False, 'fail', '6 PASS, 1 FAIL.')):
            path = self.begun(factory)
            with open(os.path.join(path, 'console.log'), 'w', encoding='utf-8') as f:
                f.write(''.join(text + '\n' for _where, text in FIRST))
            bs.write(os.path.join(path, 'end'), '')
            r = subprocess.run([sys.executable, '-I', SCRIPT, 'render', path, str(os.getpid())], capture_output=True,
                               text=True, timeout=60, env=dict(os.environ))
            drawn = re.sub(r'\033\[\??[0-9;]*[A-Za-z]', '', r.stdout)
            with open(os.path.join(path, 'stages.json'), encoding='utf-8') as f:
                system = [s for s in json.load(f)['stages'] if s['key'] == 'system'][0]
            self.assertEqual((system['state'], system.get('note')), (state, bs.FACTORY_NOTE if factory else None))
            self.assertIn(words + ' Kept: XGS: Boot Records', drawn, r.stderr)
            self.assertEqual('templates...failed' in drawn, not factory)

    def test_a_download_says_why(self):
        path = self.begun(True)
        self.ended(path)
        self.assertIn('\n          ' + bs.FACTORY_NOTE + '\n', bs.record_parts(os.path.basename(path))[3])

    def older(self):
        """A record begun by a version without the note: nothing of it in meta.json."""
        path = self.begun(False)
        meta = json.loads(bs.read(os.path.join(path, 'meta.json')))
        del meta['factory']
        bs.write(os.path.join(path, 'meta.json'), json.dumps(meta))
        return path

    def test_a_record_of_an_older_version(self):
        """The line counted as it was then, and the page and the download as before."""
        path = self.older()
        doc = self.ended(path)
        self.assertEqual((doc['result'], 'factory' in doc), ('fail', False))
        self.assertIn('Generating configuration: templates...failed', bs.record_parts(os.path.basename(path))[3])
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'show', os.path.basename(path)], capture_output=True, text=True,
                           env=dict(os.environ))
        shown = json.loads(r.stdout)
        self.assertEqual((shown['status'], shown['result']), ('ok', 'fail'), r.stderr)

    def test_a_boot_of_an_older_version_that_never_ended(self):
        """Read again at the next start, by this version."""
        path = self.older()
        with open(os.path.join(path, 'timed.log'), 'w', encoding='utf-8') as f:
            f.write(''.join('%d.000 %s\n' % (n + 5, text) for n, (_where, text) in enumerate(FIRST[:7])))
        bs.unfinished(os.path.basename(path), path)
        doc = bs.summary_of(path)
        self.assertEqual((doc['result'], 'factory' in doc), ('unfinished', False))
        self.assertEqual([s['fails'] for s in doc['stages'] if s['key'] == 'system'], [1])

    def test_the_page_has_the_notes_words(self):
        with open(os.path.join(ROOT, 'src/opnsense/mvc/app/views/OPNsense/XGS/boot.volt'), encoding='utf-8') as f:
            page = f.read()
        self.assertIn("'%s':\n" % bs.FACTORY_NOTE, page)
        self.assertIn("{{ lang._('%s') }}" % bs.FACTORY_NOTE, page)
        self.assertIn('NOTES[s.note] || s.note', page)


# what OPNsense prints when its ntopng plugin starts ntopng a second time (#1432)
AGAIN = [
    ('console', ">>> Invoking start script 'netreport-selfcheck'"),
    ('console', ">>> Invoking start script 'ntopng'"),
    ('console', 'ntopng already running?  (pid=91867).'),
    ('console', ">>> Error in start script '50-ntopng'"),
    ('console', ">>> Invoking start script 'openwisp-selfcheck'"),
]


class NoPort(unittest.TestCase):
    """A start at whose end no front port is up though no line of it said so (#1603): on the ARMADA the ports are
    asked for when stage 2 is over, and the network agent can refuse each of them."""

    REFUSED = {'ready': '0', 'silent': '0', 'failures': '14'}
    WORDS = 'no front port is up: the network agent refuses each'

    @staticmethod
    def sysctls(nwa, kernel=''):
        def command(args, timeout=10):
            if 'dmesg' in args[0]:
                return kernel
            return nwa.get(args[-1][len('dev.npuep.0.nwa.'):], '') if args[-1].startswith('dev.npuep.0.nwa.') else ''
        return command

    def test_the_drivers_word_for_it(self):
        for family, nwa, words in (
                ('armada', self.REFUSED, self.WORDS),
                ('armada', {'ready': '0', 'silent': '1', 'failures': '1'},
                 'no front port is up: the network agent answers nothing'),
                ('armada', {'ready': '0', 'silent': '0', 'failures': '0'}, 'no front port is up at the end of the start'),
                ('armada', {'ready': '1', 'silent': '0', 'failures': '3'}, ''),         # some refused, and others are up
                ('armada', {}, ''),                                                     # no driver, or one that has no such count
                ('octeontx', self.REFUSED, ''), ('', self.REFUSED, '')):
            with mock.patch.object(bs, 'command', self.sysctls(nwa)):
                self.assertEqual(bs.no_port_up(family), words, (family, nwa))
            self.assertLessEqual(len(words), 66)                # as much as a line of the screen holds

    def test_the_stage_has_failed_then(self):
        boot = bs.Boot(True, family='armada')
        run(boot, ARMADA)
        self.assertIs(boot.no_port(''), False)
        self.assertEqual((boot.stages[bs.COPROC]['state'], boot.first_fail), ('pass', None))
        self.assertIs(boot.no_port(self.WORDS), True)
        doc = {s['key']: s for s in boot.doc()}
        self.assertEqual((doc['coprocessor']['state'], doc['coprocessor']['fails'], doc['coprocessor']['reason']),
                         ('fail', 1, [self.WORDS]))
        self.assertEqual(boot.first_fail, bs.COPROC)
        self.assertEqual({s['state'] for k, s in doc.items() if k != 'coprocessor'}, {'pass', 'skip'})
        self.assertIs(boot.no_port(self.WORDS), False, 'said once')
        self.assertEqual(boot.stages[bs.COPROC]['fails'], 1)

    def test_what_a_line_has_said_is_not_said_again(self):
        line = 'npuep: no front port is up: the network agent answers nothing - they stay down until it does'
        boot = bs.Boot(True, family='armada')
        run(boot, ARMADA[:9] + [('console', line)] + ARMADA[9:])
        self.assertIs(boot.no_port('no front port is up: the network agent answers nothing'), False)
        self.assertEqual((boot.stages[bs.COPROC]['fails'], len(boot.stages[bs.COPROC]['reason'])), (1, 1))

    def test_beside_another_failure_of_the_stage(self):
        boot = bs.Boot(True, family='armada')
        run(boot, ARMADA[:9] + [('console', 'npuep: the setting could not be put back')] + ARMADA[9:])
        self.assertIs(boot.no_port(self.WORDS), False, 'its row is a FAIL already')
        self.assertEqual(boot.stages[bs.COPROC]['reason'], ['npuep: the setting could not be put back', self.WORDS])

    def test_an_appliance_without_a_stage_two(self):
        boot = bs.Boot(False)
        run(boot, FIRST)
        self.assertIs(boot.no_port(self.WORDS), False)
        self.assertEqual(boot.stages[bs.COPROC]['state'], 'none')

    def begun(self):
        shutil.rmtree(bs.RECORDS, ignore_errors=True)
        with mock.patch.object(bs, 'appliance', lambda: ('XGS 136', 'armada', 'ARMADA')), \
                mock.patch.object(bs, 'this_boot_mode', lambda: 'lines'), \
                mock.patch.object(bs, 'boottime', lambda: 1798372800):
            bs.cmd_begin(os.getpid())
            return bs.current_record()

    def test_a_boot_shown_with_every_line(self):
        kernel = ''.join('[%d] %s\n' % (n + 5, re.sub(r'^\[[0-9]+\] ', '', text))
                         for n, (_where, text) in enumerate(ARMADA))
        for nwa, result, reason in ((self.REFUSED, 'fail', [self.WORDS]), ({'ready': '1'}, 'pass', [])):
            path = self.begun()
            with mock.patch.object(bs, 'command', self.sysctls(nwa, kernel)), \
                    mock.patch.object(bs, 'boottime', lambda: 1798372800):
                bs.cmd_end()
            doc = bs.summary_of(path)
            stage = [s for s in doc['stages'] if s['key'] == 'coprocessor'][0]
            self.assertEqual((doc['result'], doc['keep'], stage['reason']), (result, result == 'fail', reason))

    DRAW = '''
import importlib.util, os, sys, threading
spec = importlib.util.spec_from_file_location('bootscreen', sys.argv[1])
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)
path, mode, nwa = sys.argv[2], sys.argv[3], dict(x.split('=') for x in sys.argv[4:])
bs.command = lambda args, timeout=10: nwa.get(args[-1].rpartition('.')[2], '') if '.nwa.' in args[-1] else ''
bs.subprocess.run = lambda *a, **k: None                # the console's mute is not touched here
meta = bs.json.loads(bs.read(os.path.join(path, 'meta.json')))
bs.write(os.path.join(path, 'meta.json'), bs.json.dumps(dict(meta, mode=mode)))
# the boot goes on for a moment after its lines: stage 2's row is on the console by then
threading.Timer(1.5, lambda: bs.write(os.path.join(path, 'end'), '')).start()
bs.render(path, os.getpid())
'''

    def drawn(self, mode, nwa):
        path = self.begun()
        with open(os.path.join(path, 'console.log'), 'w', encoding='utf-8') as f:
            f.write(''.join(text + '\n' for where, text in ARMADA if where == 'console'))
        r = subprocess.run([sys.executable, '-c', self.DRAW, SCRIPT, path, mode] + ['%s=%s' % kv for kv in nwa.items()],
                           capture_output=True, text=True, timeout=60, env=dict(os.environ))
        with open(os.path.join(path, 'stages.json'), encoding='utf-8') as f:
            stage = [s for s in json.load(f)['stages'] if s['key'] == 'coprocessor'][0]
        return re.sub(r'\033\[\??[0-9;]*[A-Za-z]', '', r.stdout).replace('\r', ''), stage, r.stderr

    def test_as_the_screen_draws_it(self):
        row = re.compile(r'^  2/8  Coprocessor +\[ #+ \]  (PASS|FAIL) .*$', re.M)
        text, stage, err = self.drawn('stages', self.REFUSED)
        self.assertEqual([m.group(1) for m in row.finditer(text)], ['PASS', 'FAIL'], err + text)
        end = text[text.index(bs.RULE, text.index('8/8')):].split('\n')
        self.assertRegex(end[1], r'^  2/8  Coprocessor .*FAIL')
        self.assertEqual([x.strip() for x in end[2:4]], [self.WORDS, 'ARMADA: 6 of its 6 steps, the last offload on'])
        self.assertRegex('\n'.join(end), r'(?m)^  Boot done in .*: [0-9] PASS, 1 FAIL\. Kept: XGS: Boot Records$')
        self.assertEqual((stage['state'], stage['reason']), ('fail', [self.WORDS]))

        text, stage, err = self.drawn('stages', {'ready': '1', 'silent': '0', 'failures': '0'})
        self.assertEqual([m.group(1) for m in row.finditer(text)], ['PASS'], err + text)
        self.assertNotIn('FAIL', text)
        self.assertRegex(text, r'(?m)^ +ARMADA: front ports present after ')
        self.assertEqual((stage['state'], stage['reason']), ('pass', []))

    def test_where_the_lines_are_shown_on_failure(self):
        text, stage, err = self.drawn('failure', self.REFUSED)
        self.assertIn(bs.FAILED_LINES, text, err)
        after = text[text.index(bs.FAILED_LINES):]
        self.assertIn('npuep: offload gate after 40 s', after)          # stage 2's own lines
        self.assertIn('Launching the init system...done.', after)       # and every one after them
        table = after[after.index(bs.RULE):]                            # the whole table once more, under them
        self.assertEqual(len(re.findall(r'(?m)^  2/8  Coprocessor .*FAIL', table)), 1)
        self.assertNotRegex(table, r'2/8  Coprocessor .*PASS')
        self.assertEqual(stage['state'], 'fail')


class StartedAgain(unittest.TestCase):
    """A start script whose own service runs already ends with an error at every start: no failure. Any other
    error of a script is one as before."""

    def plugins(self, *lines):
        boot = bs.Boot(False)
        doc = run(boot, FIRST[:2] + FIRST[3:9] + list(lines) + FIRST[9:])
        return boot, doc['plugins'], [k for k, s in doc.items() if s['state'] == 'fail']

    def test_its_own_service_runs_already(self):
        boot, plugins, failed = self.plugins(*AGAIN)
        self.assertEqual((failed, boot.first_fail, plugins['state'], plugins['fails'], plugins['reason']),
                         ([], None, 'pass', 0, []))
        self.assertIn(AGAIN[3][1], [x for _t, x in boot.lines[bs.PLUGINS]], 'the line stays in the record')

    def test_a_line_of_another_program_between_them(self):
        other = ('console', '30/Dec/2026 19:22:17 [Ntop.cpp:3880] Parent process is exiting (this is normal)')
        self.assertEqual(self.plugins(*(AGAIN[:3] + [other] + AGAIN[3:]))[2], [])

    def test_more_than_one_process_of_it(self):
        self.assertEqual(self.plugins(*(AGAIN[:2] + [('console', 'ntopng already running?  (pid=12 345).')] +
                                        AGAIN[3:]))[2], [])

    def test_any_other_error_of_a_script(self):
        for lines in (AGAIN[:2] + AGAIN[3:],                                                  # it says nothing
                      AGAIN[:2] + [('console', 'redis already running?  (pid=9).')] + AGAIN[3:],  # another service
                      AGAIN[:3] + AGAIN[4:] + [AGAIN[3]],                                     # said to a script before
                      AGAIN[:3] + [('console', ">>> Error in start script '50-netflow'")]):
            boot, plugins, failed = self.plugins(*lines)
            self.assertEqual((failed, boot.first_fail, plugins['fails'], len(plugins['reason'])),
                             (['plugins'], bs.PLUGINS, 1, 1), lines)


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


class Listed(unittest.TestCase):
    def test_a_failed_stage_by_its_name_and_its_key(self):
        """The page says it in its own language by the key; the name is for a reader of the list."""
        rid = '20261218T131348Z'
        d = os.path.join(bs.RECORDS, rid)
        os.makedirs(d)
        boot = bs.Boot(True, family='octeontx')
        boot.stages[1]['state'] = 'fail'
        with open(os.path.join(d, 'summary.json'), 'w', encoding='utf-8') as f:
            json.dump({'id': rid, 'result': 'fail', 'stages': boot.doc()}, f)
        got = bs.brief(rid)
        self.assertEqual((got['failed'], got['failed_keys']), (['Coprocessor'], ['coprocessor']))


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
