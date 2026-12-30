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
The table of models, held against every other place a front port is named.

scripts/xgs/models.py has each model's ports; npuep.c has the ARMADA family's again, in C, because
the driver makes its interfaces before any script runs; and bringup.sh, portmap.py and assign.php
keep the XGS 3300's and the XGS 136's panels as what a model the table does not have is given. They
were written apart and have to say the same thing, so this reads each of them and compares.

And the scripts that name a port by what it is on (the review of 2026-11-06, D5): portstats.py's
counters, coprocessor.py's chips and temperatures.sh's port chips take the model's ports from the
table - on an XGS 2100 or 2300 the switch's 9 and 10 are F1 and F2, and the coprocessor has no cages
of its own. Until then all three gave those two models the XGS 3300's panel.

And the site's model pages (the review's D15): what tools/device_facts.py says a port is on, as
tools/devices-table.py writes it for every assembly and as website/data/devices.json has it - a MAC
of the coprocessor and a PHY only for a port the table puts on the coprocessor's own MACs, the ARMADA
boards' MACs as the table numbers and names them - and every port the facts name, for a speed, PoE,
the bypass pair or a place on a panel, one the model has. Until 2026-11-06 the XGS 2100's and 2300's
pages put their F1 and F2, the switch's ports 9 and 10, on the XGS 3300's QLM5 and QLM6 behind its
88X5113 as well.

And an expansion module's ports by the place ports.py gives each (the review's O3): a module port that
did not come up leaves its unit empty, and portmap.py names an interface and portstats.py reads a
port's LMAC by its place - until 2026-11-06 portstats.py counted the list, and read every port after
one missing from the LMAC of the one before it.

And the port each model gives the internet to at the first boot: its family's, or its own where its
chassis prints WAN beside another socket - the XGS 87's and 87w's Port2, which until 2026-11-22 was
their family's Port1, the socket printed LAN - in models.py --json and on the site's pages.

And portstats.py on the XGS 136 reads nothing of the switch (#640): every read there made the
coprocessor's network agent report linked ports down.

And the tables tools/devices-table.py writes: since 2026-12-20 the README's is the two families with a
driver alone, with how many other models there are and where they are, and the families page
(docs/guide/families-and-hardware.md) carries the others, each file as the tool writes it.

Regression tests for: #640

    python3 tools/test-models.py
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
XGS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


models = load('models', os.path.join(XGS, 'models.py'))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as f:
        return f.read()


def npuep_tables():
    """name -> [(label, tag, iface, unit)] and assembly -> (model, table name), out of npuep.c."""
    src = read('contrib', 'npuep', 'npuep.c')
    tables = {}
    for m in re.finditer(r'static const struct npuep_front_port (npuep_ports_\w+)\[\] = \{(.*?)\n\};', src, re.S):
        rows = re.findall(r'\{\s*"(\w+)",\s*(0x[0-9a-fA-F]+),\s*(\d+),\s*(\d+)\s*\}', m.group(2))
        tables[m.group(1)] = [(l, int(t, 16), int(i), int(u)) for l, t, i, u in rows]
    chosen = {a: (name, t) for a, name, t in
              re.findall(r'NPUEP_MODEL\("(AMDA\d{4}-\d{4})",\s*"([^"]+)",\s*(npuep_ports_\w+)\)', src)}
    return tables, chosen


class Models(unittest.TestCase):

    def test_every_port_once(self):
        for a, (model, family, _, _) in models.MODELS.items():
            ports = models.ports(a)
            for key in ('label', 'tag', 'iface', 'unit', 'device'):
                values = [p[key] for p in ports]
                self.assertEqual(len(values), len(set(values)), '%s %s: a %s twice' % (a, model, key))

    def test_the_two_run_here(self):
        # What every box of each family had before the table: unchanged.
        p3300 = [(p['unit'], p['tag'], p['iface'], p['label']) for p in models.ports('AMDA0202-0004')]
        self.assertEqual(p3300, [(0, 1, 10, 'F1'), (1, 2, 11, 'F2')] +
                         [(n + 1, 0x8000 | (n << 8), n - 1, 'Port%d' % n) for n in range(1, 9)] +
                         [(10, 0x8900, 8, 'F3'), (11, 0x8a00, 9, 'F4')])
        self.assertTrue(models.MODELS['AMDA0202-0004'][3])
        self.assertTrue(models.MODELS['AMDA0201-0003'][3])

    def test_assembly_from_a_serial(self):
        self.assertEqual(models.assembly_of('XYZ0AMDA0202-0004QQ12345678'), 'AMDA0202-0004')
        self.assertEqual(models.assembly_of('NEAAMDA0201-000322210169'), 'AMDA0201-0003')
        self.assertIsNone(models.assembly_of('no number here'))

    def test_npuep_has_the_armada_family(self):
        tables, chosen = npuep_tables()
        armada = {a for a, m in models.MODELS.items() if m[1] == 'armada'}
        self.assertEqual(set(chosen), armada)
        for a in sorted(armada):
            name, t = chosen[a]
            self.assertEqual(name, models.MODELS[a][0], a)
            want = [(('Port' + p['label']) if p['label'].startswith('F') else p['label'],
                     p['tag'], p['iface'], p['unit']) for p in models.ports(a)]
            self.assertEqual(tables[t], want, '%s: npuep.c %s against models.py' % (a, t))

    def test_bringup_fallback_is_the_3300(self):
        src = read('src', 'opnsense', 'scripts', 'octep', 'bringup.sh')
        fallback = src[src.index('the XGS 3300\'s panel"'):]
        self.assertIn('sc ${S}.dp.if_iface=10\n\tsc ${S}.dp.if_add=1', fallback)
        self.assertIn('sc ${S}.dp.if_iface=11\n\tsc ${S}.dp.if_add=2', fallback)
        self.assertIn('for p in 1 2 3 4 5 6 7 8 9 10; do', fallback)

    def test_portmap_fallback_is_the_3300(self):
        src = read('src', 'opnsense', 'scripts', 'xgs', 'portmap.py')
        order = re.search(r'OCTEP_ORDER = (\[.*?\])', src).group(1)
        self.assertEqual(eval(order), [p['label'] for p in models.ports('AMDA0202-0004')])

    def test_portmap_names_a_module_port_by_its_place(self):
        mod = load('portmap_under_test', os.path.join(XGS, 'portmap.py'))
        panel = {p['unit']: p['label'] for p in models.ports('AMDA0202-0004')}

        def named(device, extra):
            return mod.label({'device': device, 'description': ''}, 'octeontx', {}, {'extra': extra}, panel)

        # A3 not bound: oxp13 is left empty, and oxp14 and oxp15 are A2 and A1
        gap = [{'tag': 3, 'name': 'A4', 'place': 0}, {'tag': 5, 'name': 'A2', 'place': 2},
               {'tag': 6, 'name': 'A1', 'place': 3}]
        self.assertEqual([named('oxp%d' % u, gap) for u in range(11, 16)], ['F4', 'A4', None, 'A2', 'A1'])
        # a ports.json from before places were kept, read by its index as it always was
        old = [{'tag': 3 + n, 'name': 'A%d' % (4 - n)} for n in range(4)]
        self.assertEqual([named('oxp%d' % u, old) for u in range(12, 17)], ['A4', 'A3', 'A2', 'A1', None])

    def test_board_sh_names_every_model(self):
        # board.sh: every model of the table, the family as its second word, and "rnd" - research and
        # development, not run here - on every model but the XGS 136 and the XGS 3300.
        import subprocess
        sh = os.path.join(XGS, 'board.sh')
        for a, (model, family, _, tested) in models.MODELS.items():
            out = subprocess.run(['sh', sh], capture_output=True, text=True,
                                 env=dict(os.environ, XGS_PLANAR_SERIAL='XYZ' + a + '12345678'))
            words = out.stdout.split()
            self.assertEqual(out.returncode, 0, a)
            self.assertEqual(words[1], family, a)
            self.assertEqual(len(words) == 3 and words[2] == 'rnd', not tested, '%s %s' % (a, model))
        out = subprocess.run(['sh', sh], capture_output=True, text=True,
                             env=dict(os.environ, XGS_PLANAR_SERIAL='XYZAMDA0203-000112345678'))
        self.assertEqual(out.returncode, 1)

    def test_known_is_the_whole_range(self):
        # forty models, as the vendor's installer lists them; every model of the two families with a
        # driver among them under its own assembly and family, and every other family without one
        self.assertEqual(len(models.KNOWN), 40)
        self.assertEqual(sorted({k[1] for k in models.KNOWN.values()}), sorted(models.FAMILIES))
        by_assembly = {a: m for a, m in models.MODELS.items()}
        for stem, (model, family, board, cls) in models.KNOWN.items():
            self.assertEqual(model.split(' ')[1].upper(), stem, stem)
            if family in ('armada', 'octeontx'):
                self.assertIn(board, by_assembly, stem)
                self.assertEqual(by_assembly[board][:2], (model, family), stem)
            else:
                self.assertIsNone(models.FAMILIES[family][1], stem)
                self.assertNotIn(board, by_assembly, stem)
        self.assertEqual(sorted(m[0] for m in models.MODELS.values()),
                         sorted(m for m, f, _, _ in models.KNOWN.values() if f in ('armada', 'octeontx')))
        # no model is named twice, and two models share an assembly only by their class letters
        self.assertEqual(len({m for m, _, _, _ in models.KNOWN.values()}), 40)
        shared = {}
        for model, _, board, cls in models.KNOWN.values():
            if board:
                shared.setdefault(board, []).append(cls)
        for board, classes in shared.items():
            if len(classes) > 1:
                self.assertEqual(len(set(classes)), len(classes), board)
                self.assertNotIn(None, classes, board)

    def test_board_sh_knows_the_same_models_without_a_driver(self):
        src = read('src', 'opnsense', 'scripts', 'xgs', 'board.sh')
        listed = {}
        for stems, family in re.findall(r'^\t\t([0-9W|]+)\)\s+FAMILY=([\w-]+) ;;$', src, re.M):
            for stem in stems.split('|'):
                listed[stem] = family
        want = {s: k[1] for s, k in models.KNOWN.items() if models.FAMILIES[k[1]][1] is None}
        self.assertEqual(listed, want)

    def test_board_sh_names_a_model_without_a_driver_and_exits_2(self):
        sh = os.path.join(XGS, 'board.sh')

        def board(serial, version, product='XGS'):
            out = subprocess.run(['sh', sh], capture_output=True, text=True,
                                 env=dict(os.environ, XGS_PLANAR_SERIAL=serial, XGS_SYSTEM_VERSION=version,
                                          XGS_SYSTEM_PRODUCT=product))
            return out.returncode, out.stdout.split()

        for stem, (model, family, _, _) in models.KNOWN.items():
            version = stem.replace('W', '') + ('Wr1' if stem.endswith('W') else 'r1')
            # a planar serial with an assembly number of no board of the two families
            rc, words = board('XYZAMDA0299-000112345678', version)
            if models.FAMILIES[family][1] is None:
                self.assertEqual((rc, words), (2, [version, family, 'nodriver']), model)
            else:
                # a model of the two families is driven by its assembly alone: its system version
                # without it is no model
                self.assertEqual((rc, words), (1, ['299', 'untested']), model)
        self.assertEqual(board('XYZAMDA0299-000112345678', '4500r3'), (2, ['4500r3', 'octeontx2', 'nodriver']))
        self.assertEqual(board('', ' 118Wr1 '), (2, ['118Wr1', 'topaz', 'nodriver']))
        # not the range's product, or no version of the range's shape: no model
        self.assertEqual(board('', '4500r3', 'VCR'), (1, ['none', 'untested']))
        for version in ('4500', '4500r', 'r1', '4310r1', '4500r3 x', ''):
            self.assertEqual(board('', version)[0], 1, version)
        # an assembly of the two families wins over a system version that names another model
        self.assertEqual(board('XYZAMDA0201-000312345678', '4500r3'), (0, ['201', 'armada']))

    def test_models_py_exit_codes_and_json(self):
        def run(serial, version, *args):
            out = subprocess.run([sys.executable, os.path.join(XGS, 'models.py')] + list(args), capture_output=True,
                                 text=True, env=dict(os.environ, XGS_PLANAR_SERIAL=serial, XGS_SYSTEM_VERSION=version,
                                                     XGS_SYSTEM_PRODUCT='XGS'))
            return out.returncode, out.stdout, out.stderr

        rc, out, _ = run(serial('AMDA0202-0004'), '3300r1')
        self.assertEqual((rc, out.split()), (0, ['AMDA0202-0004', 'octeontx', 'XGS_3300', '12']))
        rc, out, err = run('XYZAMDA0299-000112345678', '4500r3', '--json')
        self.assertEqual(rc, 2)
        d = json.loads(out)
        self.assertEqual((d['model'], d['family'], d['driver'], d['coprocessor'], d['ports']),
                         ('XGS 4500', 'octeontx2', None, 'CN9265', []))
        self.assertNotIn('wan', d)
        self.assertIn('nothing is loaded', err)
        rc, out, _ = run('', '118Wr1', '--json')
        d = json.loads(out)
        self.assertEqual((rc, d['model'], d['family'], d['has_coprocessor'], d['coprocessor']),
                         (2, 'XGS 118w', 'topaz', False, None))
        # --ports of a model without a driver: none, and not 0
        rc, out, _ = run('', '2380r1', '--ports')
        self.assertEqual((rc, out), (2, ''))
        rc, out, _ = run('', '2380r1')
        self.assertEqual((rc, out.split()), (2, ['2380r1', 'gr', 'XGS_2380', 'nodriver']))
        # a model of the two families by its system version alone is not driven
        rc, out, err = run('', '3300r1')
        self.assertEqual((rc, out), (1, ''))
        self.assertIn('XGS 3300 by its system version', err)
        self.assertEqual(run('', 'xx')[0], 1)
        # the check a reader can make: the system version's model beside the assembly's, said when
        # they differ and not acted on
        rc, out, err = run(serial('AMDA0201-0003'), '3300r1', '--json')
        d = json.loads(out)
        self.assertEqual((rc, d['model'], d['system_version_model']), (0, 'XGS 136', 'XGS 3300'))
        self.assertIn('the assembly is taken', err)

    def test_status_names_a_model_without_a_driver_and_gives_no_family(self):
        sys.path.insert(0, XGS)
        try:
            status = load('status_under_test', os.path.join(XGS, 'status.py'))
        finally:
            sys.path.remove(XGS)
        real = status.subprocess.run

        def fake(argv, **kw):
            if argv[-1].endswith('board.sh'):
                return types.SimpleNamespace(returncode=2, stdout='4500r3 octeontx2 nodriver\n', stderr='')
            return real(argv, **kw)

        status.subprocess.run = fake
        sys.modules['models'] = models
        try:
            b = status.board()
        finally:
            status.subprocess.run = real
        self.assertEqual((b['assembly'], b['family']), (None, None))
        self.assertEqual((b['nodriver']['model'], b['nodriver']['family']), ('XGS 4500', 'octeontx2'))

    def test_assign_defaults_are_the_two(self):
        src = read('src', 'opnsense', 'scripts', 'xgs', 'assign.php')
        octep = re.search(r"\$fallback = \[('F1'.*?)\];", src, re.S).group(1)
        self.assertEqual(re.findall(r"'(\w+)'", octep), [p['label'] for p in models.ports('AMDA0202-0004')])
        self.assertIn("$wan_label = 'Port2'", src)
        self.assertIn("$wan_label = 'Port1'", src)
        self.assertEqual(models.WAN, {'octeontx': 'Port2', 'armada': 'Port1'})

    def test_wan_of_each_model(self):
        # The XGS 87 and 87w take Port2, the socket their chassis prints WAN beside (until 2026-11-22
        # their family's Port1, the one printed LAN); every other model keeps its family's, the XGS 136
        # and the XGS 3300 as before. And it is one of the model's own ports.
        own = {'AMDA0200-0001': 'Port2', 'AMDA0200-0002': 'Port2'}
        for a, (model, family, _, _) in models.MODELS.items():
            want = own.get(a, models.WAN[family])
            self.assertEqual(models.wan(a), want, '%s %s' % (a, model))
            self.assertEqual(models.describe(a)['wan'], want, '%s %s' % (a, model))
            self.assertIn(want, [p['label'] for p in models.ports(a)], '%s %s' % (a, model))
        self.assertEqual((models.wan('AMDA0201-0003'), models.wan('AMDA0202-0004')), ('Port1', 'Port2'))

    def test_wan_from_models_py_json(self):
        # What assign.php reads: models.py --json on an appliance of the model.
        for a, want in (('AMDA0200-0001', 'Port2'), ('AMDA0200-0002', 'Port2'), ('AMDA0200-0003', 'Port1'),
                        ('AMDA0201-0003', 'Port1'), ('AMDA0202-0004', 'Port2')):
            out = subprocess.run([sys.executable, os.path.join(XGS, 'models.py'), '--json'], capture_output=True,
                                 text=True, env=dict(os.environ, XGS_PLANAR_SERIAL=serial(a)))
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)['wan'], want, a)


XGS2100, XGS3300, UNKNOWN = 'AMDA0202-0001', 'AMDA0202-0004', 'AMDA0202-0009'


def serial(assembly):
    return 'XYZ' + assembly + '12345678'


class NamedByTheTable(unittest.TestCase):
    """portstats.py, coprocessor.py and temperatures.sh against the table, each run as on an
    appliance of the model the planar serial names (XGS_PLANAR_SERIAL), the coprocessor stood in for."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='models-test-')
        self.saved = os.environ.get('XGS_PLANAR_SERIAL')

    def tearDown(self):
        shutil.rmtree(self.tmp, True)
        if self.saved is None:
            os.environ.pop('XGS_PLANAR_SERIAL', None)
        else:
            os.environ['XGS_PLANAR_SERIAL'] = self.saved

    # portstats.py ---------------------------------------------------------------------------------

    def portstats(self, assembly):
        """portstats.py collect on this model: the switch's port N answers N good octets, and each BGX
        LMAC asked for 2 frames; the ports kept, and the command the coprocessor was given."""
        os.environ['XGS_PLANAR_SERIAL'] = serial(assembly)
        mod = load('portstats_under_test', os.path.join(XGS, 'portstats.py'))
        mod.STATE = os.path.join(self.tmp, 'portstats.json')
        mod.PORTS_JSON = os.path.join(self.tmp, 'ports.json')
        mod.family = lambda: 'octeontx'
        asked = []

        def run(argv, **kwargs):
            asked.append(argv[-1])
            lines = ['port=%d in_good_octets=%d' % (n, n) for n in range(1, 11)]
            m = re.search(r'for p in ([^;]*); do b=', argv[-1])
            for item in (m.group(1).split() if m else []):
                lines.append('bgx=%s in_frames=2' % item.split(':')[0])
            return types.SimpleNamespace(returncode=0, stdout='\n'.join(lines) + '\n', stderr='')

        mod.subprocess = types.SimpleNamespace(run=run, DEVNULL=subprocess.DEVNULL,
                                               SubprocessError=subprocess.SubprocessError)
        answer = mod.collect()
        return answer.get('ports') or {}, asked[0]

    def test_portstats_armada_reads_nothing_of_the_switch(self):
        """#640: on the XGS 136 every read of the switch is a command on the bus its coprocessor's
        network agent uses, and the agent then reported linked ports down (#639). Nothing is asked of
        it; the answer says why, and is kept with the time it was made."""
        os.environ['XGS_PLANAR_SERIAL'] = serial(XGS3300)
        mod = load('portstats_under_test', os.path.join(XGS, 'portstats.py'))
        mod.STATE = os.path.join(self.tmp, 'portstats.json')
        mod.PORTS_JSON = os.path.join(self.tmp, 'ports.json')
        mod.family = lambda: 'armada'
        asked = []

        def run(argv, **kwargs):
            asked.append(argv)
            return types.SimpleNamespace(returncode=0, stdout='', stderr='')

        mod.subprocess = types.SimpleNamespace(run=run, DEVNULL=subprocess.DEVNULL,
                                               SubprocessError=subprocess.SubprocessError)
        answer = mod.collect()
        self.assertEqual(asked, [], 'the XGS 136\'s switch was read')
        self.assertIn('#639', answer.get('error', ''))
        self.assertNotIn('ports', answer)
        with open(mod.STATE, encoding='utf-8') as f:
            self.assertIn('read_at', json.load(f))

    def test_portstats_2100_cages_are_the_switch_f1_f2(self):
        ports, command = self.portstats(XGS2100)
        self.assertEqual(sorted(ports), sorted(['Port%d' % n for n in range(1, 9)] + ['F1', 'F2']))
        self.assertEqual((ports['F1'], ports['F2']), ({'in_good_octets': 9}, {'in_good_octets': 10}))
        self.assertNotIn('devmem', command, 'an XGS 2100 has no cages on the coprocessor to read')

    def test_portstats_3300_as_before(self):
        ports, command = self.portstats(XGS3300)
        self.assertEqual((ports['F3'], ports['F4']), ({'in_good_octets': 9}, {'in_good_octets': 10}))
        self.assertEqual((ports['F1'], ports['F2']), ({'in_frames': 2}, {'in_frames': 2}))
        self.assertIn('F1:%d F2:%d' % (0x87E0E0000000 + 2 * 0x1000000, 0x87E0E0000000 + 2 * 0x1000000 + 0x100000),
                      command)

    def test_portstats_unknown_model_gets_the_3300_panel(self):
        ports, _ = self.portstats(UNKNOWN)
        self.assertEqual(sorted(ports), sorted(['Port%d' % n for n in range(1, 9)] + ['F1', 'F2', 'F3', 'F4']))

    def test_portstats_every_switch_port_named_as_the_table(self):
        for a, (model, family, _, _) in models.MODELS.items():
            if family != 'octeontx':
                continue
            ports, _ = self.portstats(a)
            want = {p['label'] for p in models.ports(a) if p['attach'].startswith('switch port')}
            self.assertEqual({k for k, v in ports.items() if 'in_good_octets' in v}, want, '%s %s' % (a, model))

    def module(self, extra):
        with open(os.path.join(self.tmp, 'ports.json'), 'w') as f:
            json.dump({'reported': 18, 'extra': extra, 'slots': {}}, f)

    @staticmethod
    def lmac(name, n):
        return '%s:%d' % (name, 0x87E0E0000000 + (n // 4) * 0x1000000 + (n % 4) * 0x100000)

    def test_portstats_module_lmacs_in_tag_order_as_before(self):
        # A ports.json from before places were kept, and one with them: the same LMACs.
        for places in (False, True):
            self.module([dict({'tag': 3 + n, 'name': 'A%d' % (4 - n)}, **({'place': n} if places else {}))
                         for n in range(4)])
            _, command = self.portstats(XGS3300)
            self.assertIn(' '.join(self.lmac('A%d' % (4 - n), n) for n in range(4)), command)

    def test_portstats_a_module_port_missing_moves_no_lmac(self):
        # A3, at place 1, not bound: A2 and A1 are still LMACs 2 and 3.
        self.module([{'tag': 3, 'name': 'A4', 'place': 0}, {'tag': 5, 'name': 'A2', 'place': 2},
                     {'tag': 6, 'name': 'A1', 'place': 3}])
        _, command = self.portstats(XGS3300)
        self.assertIn(' '.join([self.lmac('A4', 0), self.lmac('A2', 2), self.lmac('A1', 3)]), command)

    # coprocessor.py -------------------------------------------------------------------------------

    def chips(self, assembly):
        mod = load('coprocessor_under_test', os.path.join(XGS, 'coprocessor.py'))
        mod.sysctl = lambda name: ''
        return {r['part']: (r['name'], r['where'], r['source']) for r in mod.chips(assembly, {})[2:]}

    def test_coprocessor_2100_chips_serve_its_ports(self):
        for a in (XGS2100, 'AMDA0202-0002'):
            rows = self.chips(a)
            self.assertEqual(rows['switch'], ('88E6193X', 'Port1-8, F1, F2', 'family'), a)
            # whether the board carries an 88X5113 has not been read; it serves no port of this model
            self.assertEqual(rows['phy'], ('88X5113', '', 'family'), a)

    def test_coprocessor_run_here_as_before(self):
        self.assertEqual(self.chips(XGS3300), {'switch': ('88E6193X', 'Port1-8, F3, F4', 'photographed'),
                                               'phy': ('88X5113', 'F1, F2', 'photographed'),
                                               'cpld': ('LCMXO3LF-2100C', '', 'photographed')})
        self.assertEqual(self.chips('AMDA0201-0003'), {'switch': ('88E6193X', 'Port1-8, F1, F2', 'photographed'),
                                                       'phy': ('AQR412C', 'Port9-12', 'photographed')})
        self.assertEqual(self.chips(UNKNOWN)['switch'], ('88E6193X', 'Port1-8, F3, F4', 'family'))

    # temperatures.sh ------------------------------------------------------------------------------

    def temperatures(self, assembly):
        """temperatures.sh -v on this model, in a copy whose paths point at stand-ins: sysctl(8) keeps
        what it is told, and the link answers each label the coprocessor's temperature tool is asked
        for. What the link was asked, and the temperatures written."""
        run = tempfile.mkdtemp(dir=self.tmp).replace('\\', '/')
        calls = run + '/calls'

        def stub(name, body):
            path = run + '/' + name
            with open(path, 'w', newline='\n') as f:
                f.write('#!/bin/sh\n%s\n' % body)
            os.chmod(path, 0o755)
            return path

        sysctl = stub('sysctl', 'echo "sysctl $*" >> "%s"\ncase "$1" in\n'
                                '-N) case "$2" in dev.octep.0.temperature.memory) exit 1 ;; dev.octep.0.*) exit 0 ;; esac; exit 1 ;;\n'
                                '-n) echo "{ sec = 1700000000, usec = 0 }"; exit 0 ;;\nesac\nexit 0' % calls)
        link = stub('mgmt-link', 'echo "link $*" >> "%s"\n'
                                 'for l in $(echo "$2" | sed -n "s/^for l in \\([^;]*\\);.*/\\1/p"); do\n'
                                 '\techo "$l phy temperatures 50000 51000"\ndone' % calls)
        sensors = stub('xgs3300-sensors', 'echo \'{"npu_c": 60.5, "inlet_c": 30.5}\'')
        logger = stub('logger', 'exit 0')
        with open(os.path.join(XGS, 'temperatures.sh'), encoding='utf-8') as f:
            text = f.read()
        for real, fake in (('/usr/local/opnsense/scripts/npuctl/mgmt-link.sh', link),
                           ('/usr/local/opnsense/scripts/xgs/board.sh', os.path.join(XGS, 'board.sh').replace('\\', '/')),
                           ('/usr/local/opnsense/scripts/xgs/models.py', os.path.join(XGS, 'models.py').replace('\\', '/')),
                           ('/usr/local/bin/python3', sys.executable.replace('\\', '/')),
                           ('/usr/local/sbin/xgs3300-sensors', sensors), ('/usr/bin/logger', logger),
                           ('/sbin/sysctl', sysctl), ('/var/db/os-xgs-npu', run)):
            text = text.replace(real, fake)
        script = run + '/temperatures.sh'
        with open(script, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        done = subprocess.run(['sh', script, '-v'], capture_output=True, text=True, errors='replace', timeout=60,
                              env=dict(os.environ, XGS_PLANAR_SERIAL=serial(assembly)))
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(calls, encoding='utf-8') as f:
            lines = f.read().splitlines()
        asked = [re.search(r'for l in ([^;]*);', line).group(1).split() for line in lines
                 if line.startswith('link ssh for l in')]
        written = sorted(re.match(r'sysctl -q dev\.octep\.0\.temperature\.(\w+)=', line).group(1) for line in lines
                         if line.startswith('sysctl -q dev.octep.0.temperature.'))
        return asked, written

    def test_temperatures_2100_reads_no_sfp_phy(self):
        asked, written = self.temperatures(XGS2100)
        self.assertEqual(asked, [['1', 'A1']], 'an XGS 2100\'s F1 is the switch\'s, not an SFP+ PHY\'s')
        self.assertEqual(written, ['inlet', 'module_phy', 'npu', 'switch'])

    def test_temperatures_3300_as_before(self):
        for a in (XGS3300, UNKNOWN):
            asked, written = self.temperatures(a)
            self.assertEqual(asked, [['1', 'F1', 'A1']], a)
            self.assertEqual(written, ['inlet', 'module_phy', 'npu', 'sfp_phy', 'switch'], a)


facts = load('device_facts', os.path.join(HERE, 'device_facts.py'))
table = load('devices_table', os.path.join(HERE, 'devices-table.py'))
site = load('site_devices', os.path.join(ROOT, 'website', 'devices.py'))
PANEL_PARTS = ('|', '//', 'lcd', 'com', 'usb', 'mgmt', 'bay')


def panel_shown(layout):
    """The ports a panel's layout shows, and the cages whose lights it shows."""
    shown, lights = [], []
    for tok in layout.split():
        if tok.startswith('led:'):
            lights += tok[4:].split('/')
        elif tok not in PANEL_PARTS and not tok.startswith(('bay:', 'empty:')):
            shown += [label for label in tok.split('/') if label != '-']
    return shown, lights


class TheSitesPages(unittest.TestCase):
    """tools/device_facts.py, as tools/devices-table.py writes it into website/data/devices.json for
    the site's model pages, against the table, every assembly of every board (the review of
    2026-11-06, D15): a port is behind the switch or on one of the coprocessor's own MACs as
    models.py puts it, and is given a MAC and a PHY only when it is on the coprocessor. Until then
    the XGS 2100's and 2300's F1 and F2, the switch's ports 9 and 10, were given the XGS 3300's QLM5
    and QLM6 and its 88X5113 too."""

    def made(self, make, *args):
        """What tools/devices-table.py makes, or why it would not."""
        try:
            return make(*args)
        except SystemExit as e:
            self.fail('devices-table.py stopped: %s' % e)

    def written(self, assembly):
        """The assembly's ports as tools/devices-table.py writes them."""
        return self.made(table.page_ports, assembly)

    def same(self, where, ports, assembly):
        """ports, as the site's table has them, against models.py's for the assembly."""
        want = models.ports(assembly)
        self.assertEqual([p['label'] for p in ports], [p['label'] for p in want], where)
        for got, p in zip(ports, want):
            what = '%s %s' % (where, p['label'])
            self.assertEqual((got['socket'], got['device'], got['tag']), (p['socket'], p['device'], '0x%04x' % p['tag']), what)
            m = re.match(r'switch port (\d+)$', p['attach'])
            if m:
                self.assertEqual((got['switch_port'], got['mac'], got['phy']), (int(m.group(1)), None, None),
                                 what + ': behind the switch, no MAC or PHY of the coprocessor')
            else:
                self.assertIsNone(got['switch_port'], what)
                self.assertTrue(got['mac'], what + ': on the coprocessor, its MAC named')

    def test_every_assembly_written_as_the_table(self):
        for a, (model, _, _, _) in models.MODELS.items():
            self.same('%s %s' % (a, model), self.written(a), a)

    def test_the_sites_file_as_the_table(self):
        with open(os.path.join(ROOT, 'website', 'data', 'devices.json'), encoding='utf-8') as f:
            pages = json.load(f)['pages']
        driven = [p for p in pages if p['driver']]
        self.assertEqual(sorted(v['assembly'] for p in driven for v in p['variants']), sorted(models.MODELS))
        for page in driven:
            self.same('devices.json, %s' % page['model'], page['ports'], page['variants'][0]['assembly'])

    def test_the_sites_wan_is_the_models(self):
        # A page is a model and its Wi-Fi twin: the internet on the port the table gives each of them.
        with open(os.path.join(ROOT, 'website', 'data', 'devices.json'), encoding='utf-8') as f:
            pages = json.load(f)['pages']
        for page in [p for p in pages + self.made(table.pages) if p['driver']]:
            for v in page['variants']:
                self.assertEqual(page['wan'], models.wan(v['assembly']), '%s, %s' % (page['model'], v['model']))
        self.assertEqual({p['model']: p['wan'] for p in pages}['XGS 87'], 'Port2')

    def test_site_2100_f1_f2_are_the_switch(self):
        for a in (XGS2100, 'AMDA0202-0002'):
            ports = {p['label']: p for p in self.written(a)}
            self.assertEqual([(ports[n]['switch_port'], ports[n]['mac'], ports[n]['phy']) for n in ('F1', 'F2')],
                             [(9, None, None), (10, None, None)], a)

    def test_site_3300_as_before(self):
        for a in ('AMDA0202-0003', XGS3300):
            ports = {p['label']: p for p in self.written(a)}
            self.assertEqual([(ports[n]['switch_port'], ports[n]['mac'], ports[n]['phy']) for n in ('F1', 'F2', 'F3', 'F4')],
                             [(None, 'QLM5', '88X5113'), (None, 'QLM6', '88X5113'), (9, None, None), (10, None, None)], a)

    def test_armada_macs_as_the_table_names_them(self):
        # The board file's "0:N", as models.py reads it: CP0's eth0 to eth2 are 0 to 2, CP1's 3 to 5.
        # Its paths name the MAC first and then what is between - "through" a PHY, or a cage direct.
        for page in self.made(table.pages):
            if page['family_key'] != 'armada':
                continue
            paths = models.PATHS[page['board']]
            self.assertTrue(paths['uplink'].startswith('%s, %s ' % tuple(page['uplink'])), page['model'])
            self.assertEqual(page['uplink'][0], 'CP%d eth%d' % divmod(models.UPLINK.get(page['board'], 0), 3), page['model'])
            named = re.search(r'to the (\S+) switch', paths['uplink'])
            if named:
                self.assertEqual(page['switch'], named.group(1), page['model'])
            for v in page['variants']:
                macs = {p['label']: int(p['attach'].split()[-1]) for p in models.ports(v['assembly'])
                        if p['attach'].startswith('coprocessor MAC')}
                for p in self.written(v['assembly']):
                    if p['label'] not in macs:
                        continue
                    what, path = '%s %s' % (v['model'], p['label']), paths[p['label']]
                    self.assertEqual(p['mac'], 'CP%d eth%d' % divmod(macs[p['label']], 3), what)
                    self.assertTrue(path.startswith(p['mac'] + ','), '%s: %s' % (what, path))
                    named = re.search(r'through the (\S+)', path)
                    if named:
                        self.assertEqual(p['phy'], named.group(1), what)
                    self.assertEqual(p['phy'] is not None, 'through' in path, '%s: %s' % (what, path))

    def test_every_port_the_facts_name_is_the_models(self):
        # A speed, PoE and the bypass pair are given by board or by assembly, and a panel by model:
        # each port they name is one of that model's, and its panel shows each of its ports once.
        for a, (model, _, _, _) in models.MODELS.items():
            board = a.split('-')[0]
            labels = [p['label'] for p in models.ports(a)]
            named = (set(facts.SPEED.get(board, {})) | set(facts.SPEED.get(a, {})) | set(facts.POE.get(board, ())) |
                     set(facts.BYPASS.get(board, ())))
            self.assertLessEqual(named, set(labels), '%s %s' % (a, model))
            shown, lights = panel_shown(facts.PANELS[model[:-1] if model.endswith('w') else model][1])
            self.assertEqual(sorted(shown), sorted(labels), '%s %s: its panel' % (a, model))
            self.assertLessEqual(set(lights), set(labels), '%s %s: its panel\'s lights' % (a, model))

    def test_the_panels_drawn_again_from_the_grid(self):
        # the XGS 2100's and 2300's cages where the XGS 3300 has F3 and F4, the first pair's place
        # empty; the XGS 138's side by side in the lower row (the vendor's port grid, 2026-12-02); and
        # the XGS 5500's three bays
        for model in ('XGS 2100', 'XGS 2300'):
            self.assertIn('mgmt | empty:2 led:F2/F1 F1 F2 |', facts.PANELS[model][1])
        self.assertIn('| -/F1 | -/F2 |', facts.PANELS['XGS 138'][1])
        self.assertEqual(facts.BAYS_FIT['XGS 5500'][0], 'A-C')


class TheModelsWithoutADriver(unittest.TestCase):
    """The pages of the families without a driver (since 2026-12-02): named as models.py's KNOWN names
    them, with no interface, tag or WAN of a driver's, and every model of the range on a page or among
    the rows a page waits for, once."""

    def setUp(self):
        with open(os.path.join(ROOT, 'website', 'data', 'devices.json'), encoding='utf-8') as f:
            self.data = json.load(f)
        self.pages = [p for p in self.data['pages'] if not p['driver']]

    def test_every_model_of_the_range_once(self):
        named = [v['model'] for p in self.data['pages'] for v in p['variants']] + [o['model'] for o in self.data['others']]
        self.assertEqual(sorted(named), sorted(k[0] for k in models.KNOWN.values()))

    def test_named_as_known(self):
        by_model = {k[0]: k for k in models.KNOWN.values()}
        for page in self.pages:
            for v in page['variants']:
                model, family, assembly, cls = by_model[v['model']]
                self.assertEqual((page['family_key'], v['assembly'], v.get('class')), (family, assembly, cls), v['model'])
                self.assertIsNone(models.FAMILIES[family][1], v['model'])
        for o in self.data['others']:
            self.assertIsNone(models.FAMILIES[by_model[o['model']][1]][1], o['model'])
            self.assertNotIn(o['model'], facts.NODRIVER, o['model'])

    def test_no_port_of_a_driver(self):
        for page in self.pages:
            self.assertNotIn(page['variants'][0]['assembly'], models.MODELS, page['model'])
            for p in page['ports']:
                self.assertEqual((p['device'], p['tag']), (None, None), '%s %s' % (page['model'], p['label']))
                self.assertIn(p['attach'], ('host-nic', 'soc-switch', 'switch', 'coprocessor'))
                self.assertEqual(p['switch_port'] is not None, p['attach'] == 'switch', '%s %s' % (page['model'], p['label']))
            # a coprocessor where the family has one, a switch on the boards that carry one
            self.assertEqual(bool(page['chip']), models.FAMILIES[page['family_key']][2], page['model'])
            self.assertEqual(bool(page['switch']), any(p['attach'] == 'switch' for p in page['ports']), page['model'])

    def test_each_panel_shows_each_port_once(self):
        for page in self.pages:
            shown, lights = panel_shown(page['panel']['layout'])
            labels = [p['label'] for p in page['ports']]
            self.assertEqual(sorted(shown), sorted(labels), page['model'])
            self.assertLessEqual(set(lights), set(labels), page['model'])
            self.assertLessEqual(page['panel']['layout'].count(' // '), 1, page['model'])


class TheTwoTables(unittest.TestCase):
    """The README and the families page, as tools/devices-table.py writes them (2026-12-20): the models
    with a driver in the README, every other model on the families page, and the README saying how
    many those are and linking the section that has them."""

    def setUp(self):
        self.pages = table.pages()
        self.driven = [p for p in self.pages if p['driver']]
        self.undriven = [p for p in self.pages if not p['driver']]

    def rows(self, block):
        return [line for line in block.split('\n') if line.startswith('| [')]

    def test_the_readme_has_the_models_with_a_driver_alone(self):
        block = table.readme_block()
        self.assertEqual(self.rows(block), [table.readme_row(p) for p in self.driven])
        self.assertNotIn('no driver', block)
        self.assertIn('Every other model of the range - %s with a page, %s waiting for one: '
                      '[families-and-hardware.md](docs/guide/families-and-hardware.md#every-other-model)' % (
                          table.in_words(len(self.undriven)), table.in_words(len(table.others()))), block)

    def test_the_families_page_has_every_other_model(self):
        block = table.others_block()
        self.assertEqual(self.rows(block), [table.readme_row(p) for p in self.undriven])
        self.assertTrue(all(r.endswith('| no driver |') for r in self.rows(block)))
        for r in table.others():
            self.assertIn('| %s | %s |' % (r['family'], r['model']), block)
        # the heading the README's link lands on, and its links pointed from docs/guide
        self.assertIn('\n## Every other model\n', block)
        self.assertIn('](../../src/opnsense/scripts/xgs/models.py)', block)
        self.assertNotIn('](src/', block)

    def test_a_model_an_owner_runs_links_the_owners_words(self):
        """The README calls a model untested only where nobody has said that it runs (2026-12-30; #1549, an
        XGS 116w): an owner's word is linked where it stands, and it stands for that model alone - not for
        its twin with a radio, and never for a model this project has run itself."""
        here = {name: run for name, _, _, run in models.MODELS.values()}
        for model, (where, number, date) in facts.OWNERS.items():
            self.assertIs(here.get(model), False, '%s: not a model with a driver that was never run here' % model)
            self.assertIn(where, ('issues', 'discussions'), model)
            self.assertRegex(date, r'^20\d\d-\d\d-\d\d$', model)
        gh = 'https://github.com/AbdelmonemAwad/os-xgs-npu'
        state = {p['model']: table.readme_row(p).split(' | ')[-1] for p in self.driven}
        self.assertEqual(state['XGS 116'], 'run by owners ([#1037](%s/issues/1037), 116w [#1549](%s/discussions/1549)) |' % (gh, gh))
        self.assertEqual(state['XGS 87'], 'run by an owner ([#1204](%s/issues/1204)); 87w: added, untested |' % gh)
        self.assertEqual(state['XGS 136'], '**run here** (136w: added, untested) |')
        self.assertEqual(state['XGS 138'], 'added, untested |')

    def test_the_ports_page_links_the_same_owners(self):
        """docs/families/front-ports-by-model.md says in its last column whether a model was run here, and links
        the owner's words for one that an owner runs: the same models and links as device_facts.OWNERS."""
        with open(os.path.join(ROOT, 'docs', 'families', 'front-ports-by-model.md'), encoding='utf-8') as f:
            rows = dict(re.findall(r'^\| (XGS \w+) \| `AMDA.* \| ([^|]+) \|$', f.read(), re.M))
        self.assertEqual(sorted(rows), sorted(v[0] for v in models.MODELS.values()))
        for name, _, _, run in models.MODELS.values():
            said = table.owner(name)
            self.assertEqual(rows[name], '**yes**' if run else ('no; by [an owner](%s)' % said['url'] if said else 'no'), name)

    def test_the_site_calls_the_same_models_run_by_an_owner(self):
        """The model's page takes an appliance report first, and an owner's word that stands elsewhere where no
        report does; a report that ticks nothing makes no model run by its owner."""
        page = next(p for p in self.driven if p['model'] == 'XGS 116')
        self.assertEqual(site.owner_report(page, {})['number'], 1037)
        report = {'number': 9, 'url': 'u', 'date': '2026-12-31', 'works': ['every front port']}
        self.assertEqual(site.owner_report(page, {'xgs-116': {'compat': [dict(report, works=[]), report]}}), report)
        self.assertEqual(site.owner_report(page, {'xgs-116': {'compat': [dict(report, works=[])]}})['number'], 1037)
        self.assertIsNone(site.owner_report(next(p for p in self.driven if p['model'] == 'XGS 138'), {}))
        # the page itself: the owner's words are linked, the twin's too, and only a report with ticks has "the
        # reports below" to point at
        with open(os.path.join(ROOT, 'website', 'i18n', 'en.json'), encoding='utf-8') as f:
            words = json.load(f)
        data = site.load()
        page = next(p for p in data['pages'] if p['model'] == 'XGS 116')
        md = site.page_md(page, data, words, 'en', '', {})
        self.assertIn('runs the XGS 116 with this project and says so in [#1037](', md)
        self.assertRegex(md, r'\| <bdi>XGS 116w</bdi> \| `AMDA0208-0002` \| <span [^>]*>run by an owner</span> \[#1549\]\(')
        md = site.page_md(page, data, words, 'en', '', {'xgs-116': {'compat': [dict(report, version='v1', installed='')]}})
        self.assertIn('has reported what works - [#9](u)', md)

    def test_both_files_are_as_the_tool_writes_them(self):
        self.assertEqual(table.write_or_check(True), [])

    def test_a_page_without_its_markers_takes_the_block_before_its_hardware(self):
        text = 'intro\n\n## \U0001f5a5\ufe0f Hardware\n\nrest\n'
        self.assertEqual(table.between(text, table.OTHERS_START, table.OTHERS_END, 'BLOCK', table.OTHERS_BEFORE, 'page'),
                         'intro\n\nBLOCK\n\n## \U0001f5a5\ufe0f Hardware\n\nrest\n')
        with self.assertRaises(SystemExit):
            table.between('neither\n', table.OTHERS_START, table.OTHERS_END, 'BLOCK', table.OTHERS_BEFORE, 'page')

    def test_counts_in_words(self):
        self.assertEqual([table.in_words(n) for n in (0, 5, 16, 20, 21, 99, 100)],
                         ['zero', 'five', 'sixteen', 'twenty', 'twenty-one', 'ninety-nine', '100'])


if __name__ == '__main__':
    unittest.main(verbosity=1)
