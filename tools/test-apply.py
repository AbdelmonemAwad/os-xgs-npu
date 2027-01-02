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
"""scripts/xgs/apply.php's "Keep IPsec's software sessions off ccp" (ipsec_soft_crypto, XGS 136), with PHP
and no OPNsense: what net.inet.ipsec.crypto_support is written to now, from what it reads and from a row
of System: Settings: Tunables that names it. On holds the sessions to software (33554432). Off gives back
what a boot leaves - the row's number, or the kernel's own hardware or software (50331648) - where the
setting holds them, and nothing else; until 2026-11-06 off wrote nothing, and the page said applied.
And the rows of System: Settings: Tunables an apply removes: a sized tunable set to 0, and the flow
maker's own two, which OPNsense set at each boot over the page's setting until 2026-11-06 (the review's
G5). And the inspector's depth a save sets while "Inspect, then hardware" is on: a quarter over
Suricata's stream.reassembly.depth, so Suricata reaches its own depth and bypasses a connection before
the driver puts it in hardware (issue 1148). And "Inspection threads per port" (ids_threads): the netmap
rings it gives each port - Suricata takes a thread a ring - and the drivers' flow id, on with more than one
ring, from 1 to 8, nothing for one or empty. And "Cut in hardware": the action connections are made with,
and, where a save changed it, the connections in hardware let go of (#1509): one that stayed as it was made
was not stopped by a cut, and one that had been cut ran again. And what the driver's inspector is told of
what Suricata reads (#1601): that depth and "Let rejected TCP segments through", by an apply and by the
boot's hooks alike. Reading the file through PHP also says the whole of apply.php parses. And no name in it
is read that nothing sets.

    python3 tools/test-apply.py

Regression tests for: #1511, #1589, #1602"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'apply.php')
HARNESS = r'''
putenv('XGS_APPLY_FUNCTIONS_ONLY=1');
include $argv[1];
$c = json_decode($argv[2], true);
if (array_key_exists('overlay', $c)) {
    $set = [];
    [$ok, $steps] = xgs_inspector_values($c['oid'], $c['inspect'], $c['reads'], $c['pass_invalid'], $c['overlay'],
        function ($o) use ($c) { return $c['now'][$o] ?? null; },
        function ($o, $v) use ($c, &$set) { $set[$o] = $v; return !in_array($o, $c['refuses'], true); },
        function () use ($c) { return $c['sdepth']; });
    echo json_encode(['ok' => $ok, 'set' => (object)$set, 'said' => $steps]);
} elseif (array_key_exists('cut_was', $c)) {
    echo json_encode(xgs_cut_writes($c['family'], $c['cut_was'], $c['on']));
} elseif (array_key_exists('ids_threads', $c)) {
    echo json_encode(xgs_ids_rings($c['ids_threads']));
} elseif (array_key_exists('depth', $c)) {
    echo json_encode(xgs_ips_depth($c['now'], $c['depth']));
} elseif (isset($c['rows'])) {
    echo json_encode((object)xgs_rows_removed($c['rows'], $c['unset']));
} else {
    echo json_encode(xgs_soft_crypto($c['on'], $c['now'], $c['row']));
}
'''
SOFTWARE, BOTH, HARDWARE = '33554432', '50331648', '16777216'

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def php(case):
    out = subprocess.run(['php', '-r', HARNESS, '--', APPLY, json.dumps(case)], capture_output=True, text=True,
                         errors='replace')
    if out.returncode != 0:
        return 'php failed: ' + (out.stderr or out.stdout).strip()[:200]
    return json.loads(out.stdout)


def written(on, now, row=None):
    return php({'on': on, 'now': now, 'row': row})


def raised(now, depth):
    return php({'depth': depth, 'now': now})


def rings(field):
    return php({'ids_threads': field})


def cut(family, was, on):
    return php({'family': family, 'cut_was': was, 'on': on})


OVERLAY = 'stream.midstream: true\nstream.bypass: yes\n'
PASSES = OVERLAY + 'stream.drop-invalid: no\n'


def told(overlay, pass_invalid=True, inspect=True, reads=True, family='armada', now=None, refuses=()):
    """What a boot, or an apply, writes to a driver that has just attached: 1 MiB, and the cut held back."""
    p = 'dev.npuep.0.flow.' if family == 'armada' else 'dev.octep.0.dp.'
    at_start = {p + 'ips_depth': '1048576', p + 'netmap_gate_cut': '0'} if now is None else \
        {p + k: v for k, v in now.items()}
    r = php({'oid': p + 'ips_new', 'overlay': overlay, 'pass_invalid': pass_invalid, 'inspect': inspect, 'reads': reads,
             'now': at_start, 'refuses': [p + k for k in refuses], 'sdepth': '1mb'})
    return r if isinstance(r, str) else ({k.replace(p, ''): v for k, v in r['set'].items()}, r['ok'], len(r['said']))


def removed(rows, unset=()):
    return php({'rows': rows, 'unset': list(unset)})


if shutil.which('php') is None:
    print('FAIL php is not installed, so apply.php cannot be checked')
    sys.exit(1)

check('on, from the kernel\'s own: held to software', written(True, BOTH), SOFTWARE)
check('on, held already: nothing written', written(True, SOFTWARE), None)
check('on, no IPsec module yet: nothing now, 07-npuep at boot', written(True, None), None)
check('off, held by the setting: the kernel\'s own again', written(False, SOFTWARE), BOTH)
check('off, a row of Tunables names a number: the row\'s', written(False, SOFTWARE, HARDWARE), HARDWARE)
check('off, the row holds it to software itself: nothing written', written(False, SOFTWARE, SOFTWARE), None)
check('off, a row whose value is no number: the kernel\'s own', written(False, SOFTWARE, 'default'), BOTH)
check('off, a value the setting did not write: left as it is', written(False, HARDWARE), None)
check('off, no IPsec module: nothing', written(False, None), None)

# The rows an apply removes, by uuid: made-up uuids, the rows a box set by hand and the page's own.
ROWS = {
    'a1b2c3d4-0000-4000-8000-000000000001': 'dev.npuep.0.flow.auto',
    'a1b2c3d4-0000-4000-8000-000000000002': 'hw.npuep.giu.poll_ms',
    'a1b2c3d4-0000-4000-8000-000000000003': 'hw.npuep.flow_max',
    'a1b2c3d4-0000-4000-8000-000000000004': 'dev.octep.0.dp.auto',
    'a1b2c3d4-0000-4000-8000-000000000005': 'net.inet.ipsec.crypto_support',
}
FLOW_MAKER = ' removed from the tunables: this page sets the flow maker, now and at every boot'
check('the flow maker\'s rows go, either family\'s, with a sized one set to 0',
      removed(ROWS, ['hw.npuep.flow_max', 'hw.npuep.giu.txq']),
      {'a1b2c3d4-0000-4000-8000-000000000001': 'dev.npuep.0.flow.auto' + FLOW_MAKER,
       'a1b2c3d4-0000-4000-8000-000000000003': 'hw.npuep.flow_max removed: the driver chooses',
       'a1b2c3d4-0000-4000-8000-000000000004': 'dev.octep.0.dp.auto' + FLOW_MAKER})
check('the flow maker\'s rows go when nothing is set to 0',
      sorted(removed(ROWS)), ['a1b2c3d4-0000-4000-8000-000000000001', 'a1b2c3d4-0000-4000-8000-000000000004'])
check('no row of its own: nothing removed',
      removed({'a1b2c3d4-0000-4000-8000-000000000002': 'hw.npuep.giu.poll_ms'}, ['hw.npuep.flow_max']), {})
check('a row merely like the flow maker\'s stays',
      removed({'a1b2c3d4-0000-4000-8000-000000000006': 'dev.npuep.0.flow.auto_made'}), {})

check("the rings' row goes when the setting is empty, as one netmap ring a port",
      removed({'a1b2c3d4-0000-4000-8000-000000000007': 'dev.netmap.generic_rings'}, ['dev.netmap.generic_rings']),
      {'a1b2c3d4-0000-4000-8000-000000000007': "dev.netmap.generic_rings removed: one netmap ring a port, FreeBSD's own"})
check("the rings' row stays while the setting names more than one",
      removed({'a1b2c3d4-0000-4000-8000-000000000007': 'dev.netmap.generic_rings'}, ['hw.octep.flow_max']), {})

# Inspection threads per port: the rings and the drivers' flow id.
ONE = {'rings': None, 'flowid': '0'}
check('empty: no row, one ring, no flow id', rings(''), ONE)
check('1: the same as empty', rings('1'), ONE)
check('0, which the page refuses: the same as empty', rings('0'), ONE)
check('2: two rings, the flow id on', rings('2'), {'rings': '2', 'flowid': '1'})
check('4 with spaces around it', rings(' 4 '), {'rings': '4', 'flowid': '1'})
check('8, the most', rings('8'), {'rings': '8', 'flowid': '1'})
check('12, more than the page allows: 8', rings('12'), {'rings': '8', 'flowid': '1'})
check('not a number: the same as empty', rings('four'), ONE)
check('a negative number: the same as empty', rings('-3'), ONE)

# "Cut in hardware": the action, then the revision, and in that order: raised first, the connections would
# be made again with the action of before.
for family, action, bump in (('octeontx', 'dev.octep.0.dp.mflow_action', 'dev.octep.0.rpc.fw_rev_bump'),
                             ('armada', 'dev.npuep.0.flow.mflow_action', 'dev.npuep.0.flow.fw_rev_bump')):
    check(family + ', turned off: the action, then every connection let go of', cut(family, '2', False),
          [[action, '1'], [bump, '1']])
    check(family + ', turned on: the same', cut(family, '1', True), [[action, '2'], [bump, '1']])
    check(family + ', a save that changes nothing: they stay', [cut(family, '2', True), cut(family, '1', False)],
          [[[action, '2']], [[action, '1']]])
    check(family + ', a driver without the setting: nothing', cut(family, None, True), [])

# The inspector's depth against Suricata's, as --dump-config prints it.
# What the driver's inspector is told of what Suricata reads (#1601), by an apply and by the boot.
BOTH_TOLD = ({'ips_depth': '1310720', 'netmap_gate_cut': '1'}, True, 2)
for family in ('armada', 'octeontx'):
    check(family + ', the setting on: the depth, and the cut let through', told(PASSES, family=family), BOTH_TOLD)
    check(family + ', the setting off: the depth alone, and the cut held back', told(OVERLAY, False, family=family),
          ({'ips_depth': '1310720', 'netmap_gate_cut': '0'}, True, 2))
check('on, and Suricata not given the line yet: held back, or its connections would hang at their end',
      told(OVERLAY)[0]['netmap_gate_cut'], '0')
check('on, and no overlay at all: nothing but the cut held back', told(False), ({'netmap_gate_cut': '0'}, True, 1))
check('the Intrusion Detection not in IPS mode: no depth', told('', reads=False), ({'netmap_gate_cut': '0'}, True, 1))
check('"Inspect, then hardware" off: the cut held back, and nothing said of it', told(PASSES, inspect=False),
      ({'netmap_gate_cut': '0'}, True, 0))
check('a depth set already: left, and nothing said of it',
      told(PASSES, now={'ips_depth': '1310720', 'netmap_gate_cut': '0'}), ({'netmap_gate_cut': '1'}, True, 1))
check('a driver without the cut: said, where the setting is on', told(PASSES, now={'ips_depth': '1048576'}),
      ({'ips_depth': '1310720'}, True, 2))
check('the driver refuses the cut: not taken, and said', told(PASSES, refuses=('netmap_gate_cut',))[1:], (False, 2))
check('the driver refuses the depth: not taken, and said', told(PASSES, refuses=('ips_depth',))[1:], (False, 2))

# and the hooks that bring a driver up ask for both, right after they have its connections inspected
for hook, new in (('src/etc/rc.syshook.d/early/07-npuep', 'dev.npuep.0.flow.ips_new=1'),
                  ('src/opnsense/scripts/octep/bringup.sh', 'dev.octep.0.dp.ips_new=1')):
    with open(os.path.join(ROOT, *hook.split('/')), encoding='utf-8') as f:
        text = f.read()
    asked = text.find('scripts/xgs/apply.php inspector 2>/dev/null)', text.index(new))
    check(hook + ' asks for them after ' + new, 0 < asked < text.index('\n        fi\n'.replace('        ', '\t\t')
          if 'bringup' in hook else '\n        fi\n', text.index(new)), True)

check("OPNsense's 1mb, the driver's 1 MiB: raised a quarter", raised('1048576', '1mb'), '1310720')
check('already a quarter over: left', raised('1310720', '1mb'), None)
check("the owner's larger depth: left", raised('2097152', '1mb'), None)
check('0, inspected for good: left', raised('0', '1mb'), None)
check('Suricata without a depth: left, it never bypasses', raised('1048576', '0'), None)
check('a depth in kb', raised('100000', '512kb'), '655360')
check('a depth in bytes, rounded up', raised('1', '1000001'), '1250002')
check('a depth in capitals with a space', raised('1048576', '2 MB'), '2621440')
check('a depth this cannot read: left', raised('1048576', 'lots'), None)
check('no depth read (no suricata): left', raised('1048576', None), None)
check('no driver: left', raised(None, '1mb'), None)

# A name that stands once in the file is read and never set, or set and never read. "Inspect, then hardware"
# read "Cut in hardware" by the name it had before #1511, so every apply said it needs a setting that was on.
with open(APPLY, encoding='utf-8') as f:
    names = collections.Counter(re.findall(r'\$([A-Za-z_]\w*)', f.read()))
check("no name is read that nothing sets: those that stand once are PHP's own, and ifconfig's answer, which nobody needs",
      sorted(name for name, times in names.items() if times == 1), ['argv', 'ifout'])

print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
