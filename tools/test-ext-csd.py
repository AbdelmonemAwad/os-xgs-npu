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
"""An eMMC's own wear estimate decoded from its EXT_CSD (scripts/xgs/ext_csd.py), without an eMMC.

The data is killahop's: the EXT_CSD they read on their own XGS 87 under Linux before OPNsense ran on
it (#1218), read here from their file, docs/measurements/xgs87-killahop/ext-csd.md, as it is there -
the line of exactly 1024 hex characters under "Read by Linux". It decodes as killahop and the
developer read it in #1218: EXT_CSD_REV 0x08 (eMMC 5.1), SEC_COUNT 0x01d5a000, PRE_EOL_INFO 0x01
(normal), DEVICE_LIFE_TIME_EST_TYP_A 0x02 (10 to 20 % used) and TYP_B 0x00 (not defined). The line
killahop posted from FreeBSD is 1030 characters, three zero bytes too many (#1218, 2026-12-13), and is
refused, as anything that is not 512 bytes is.

Then the same bytes with the three changed to made-up values at each edge: every step of the estimate,
0x0B beyond the estimated life, the reserved values, each state of the reserved blocks, the level the
page marks it with, and a card before eMMC 5.0, whose three bytes are not read. And the command line,
as an owner would run it on a reading of their own.

    python3 tools/test-ext-csd.py"""
import importlib.util
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'ext_csd.py')
READINGS = os.path.join(ROOT, 'docs', 'measurements', 'xgs87-killahop', 'ext-csd.md')
spec = importlib.util.spec_from_file_location('ext_csd', SCRIPT)
ext_csd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ext_csd)

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def reading(section):
    """The hex line of killahop's post under the heading that starts with `section`."""
    with open(READINGS, encoding='utf-8') as f:
        text = f.read()
    part = text.split('\n## ' + section, 1)[1].split('\n## ', 1)[0]
    lines = re.findall(r'^[0-9a-f]{512,}$', part, re.M)
    if len(lines) != 1:
        raise SystemExit('FAIL %s: %d hex lines under "%s", not 1' % (READINGS, len(lines), section))
    return lines[0]


def refused(name, call):
    global failures
    try:
        call()
    except ValueError as e:
        print('ok   %s (%s)' % (name, e))
        return
    failures += 1
    print('FAIL %s - not refused' % name)


linux = reading('Read by Linux')
freebsd = reading('Read by FreeBSD')
check("killahop's Linux line is 1024 hex characters", len(linux), 1024)
ext = ext_csd.from_hex(linux)
got = ext_csd.decode(ext)
check('EXT_CSD_REV 0x08, eMMC 5.1', [got['rev'], got['version']], [8, '5.1'])
check('SEC_COUNT 0x01d5a000, 14.7 GiB', [got['sectors'], got['bytes'], round(got['bytes'] / 2 ** 30, 1)],
      [0x01d5a000, 0x01d5a000 * 512, 14.7])
check('an eMMC 5.0 or later: the estimate is read', got['estimate'], True)
check('PRE_EOL_INFO 0x01: the reserved blocks normal', got['pre_eol'], {'value': 1, 'state': 'normal'})
check('TYP_A 0x02: 10 to 20 % of its estimated life used', got['life_a'],
      {'value': 2, 'state': 'used', 'low': 10, 'high': 20})
check('TYP_B 0x00: not defined by this card', got['life_b'], {'value': 0, 'state': 'undefined'})
check('marked as nothing to look at', got['level'], 'ok')
check('the hex as Linux prints it, with a newline after it', ext_csd.from_hex(linux + '\n'), ext)

check("killahop's FreeBSD line as posted is 1030 hex characters", len(freebsd), 1030)
refused('1030 hex characters refused', lambda: ext_csd.from_hex(freebsd))
refused('511 bytes refused', lambda: ext_csd.decode(ext[:511]))
refused('a character that is not hex refused', lambda: ext_csd.from_hex('g' + linux[1:]))


def changed(**at):
    b = bytearray(ext)
    for offset, value in at.items():
        b[int(offset[1:])] = value
    return ext_csd.decode(bytes(b))


steps = [(changed(b268=v)['life_a'].get('low'), changed(b268=v)['life_a'].get('high')) for v in range(1, 11)]
check('0x01 to 0x0A: 0-10 % up to 90-100 %, ten points a step', steps,
      [(n * 10, n * 10 + 10) for n in range(10)])
check('0x0B: beyond its estimated life', changed(b268=0x0B)['life_a'], {'value': 0x0B, 'state': 'exceeded'})
check('0x0C and 0xFF: reserved', [changed(b268=v)['life_a']['state'] for v in (0x0C, 0xFF)], ['reserved'] * 2)
check('type B read as type A is', changed(b269=0x03)['life_b'], {'value': 3, 'state': 'used', 'low': 20, 'high': 30})
check('PRE_EOL_INFO 0x00, 0x02, 0x03 and 0x04',
      [changed(b267=v)['pre_eol']['state'] for v in (0, 2, 3, 4)], ['undefined', 'warning', 'urgent', 'reserved'])

check('70 to 80 % used: ok', changed(b268=0x08)['level'], 'ok')
check('80 to 90 % used: warn', changed(b268=0x09)['level'], 'warn')
check('90 to 100 % used, on type B: warn', changed(b269=0x0A)['level'], 'warn')
check('the reserved blocks at their warning: warn', changed(b267=0x02)['level'], 'warn')
check('the reserved blocks urgent: danger', changed(b267=0x03)['level'], 'danger')
check('beyond its estimated life: danger', changed(b268=0x0B)['level'], 'danger')
check('a reserved value is no warning', changed(b268=0x0C)['level'], 'ok')

old = changed(b192=6)
check('EXT_CSD_REV 6, eMMC 4.5: no estimate, and nothing read from the three bytes',
      [old['version'], old['estimate'], sorted(old)], ['4.5', False, ['bytes', 'estimate', 'rev', 'sectors', 'version']])
check('EXT_CSD_REV 4 stands for no version', changed(b192=4)['version'], None)
check('EXT_CSD_REV 7, eMMC 5.0: the first with the estimate', [changed(b192=7)['version'], changed(b192=7)['estimate']],
      ['5.0', True])
check('a card under 2 GB gives no SEC_COUNT: no size',
      ext_csd.decode(bytes(ext[:212]) + b'\0\0\0\0' + bytes(ext[216:]))['bytes'], None)

# The command line, on killahop's reading: once as an argument, once from standard input.
for how, args, stdin in (('an argument', [linux], None), ('standard input', ['-'], linux)):
    done = subprocess.run([sys.executable, SCRIPT] + args, input=stdin, capture_output=True, text=True,
                          errors='replace', timeout=60)
    out = json.loads(done.stdout) if done.returncode == 0 else {}
    check('the command line, the hex as %s' % how, [done.returncode, out.get('life_a'), out.get('pre_eol')],
          [0, got['life_a'], got['pre_eol']])
done = subprocess.run([sys.executable, SCRIPT, freebsd], capture_output=True, text=True, errors='replace', timeout=60)
check('the command line on 1030 characters: exit 1 and the reason', [done.returncode, 'error' in json.loads(done.stdout)],
      [1, True])
done = subprocess.run([sys.executable, SCRIPT], capture_output=True, text=True, errors='replace', timeout=60)
check('the command line with nothing: its usage, exit 2', [done.returncode, 'ext_csd.py <hex>' in done.stderr], [2, True])

print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
