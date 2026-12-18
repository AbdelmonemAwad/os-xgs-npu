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
"""The two drivers that interpose the kernel's ESP transform keep their module loaded once they have:
an IPsec association's transform then points into the module, and not every such association can be
found again to be put back. octep has refused kldunload since #830; npuep did not, and a reload on the
lab XGS 136 on 2026-11-28 left an association calling an unloaded copy - a general protection fault
in ipsec4_perform_request (#1230). This reads the sources and holds each driver to:

- a module event handler in its DRIVER_MODULE line, refusing MOD_QUIESCE and MOD_UNLOAD with EBUSY
  while its "interposed" answer is true;
- that answer being "the kernel's transform has been kept", which nothing sets back to NULL;
- and, for npuep, reload.sh asking dev.npuep.0.ipsec.interposed before it unloads anything.

    python3 tools/test-unload-guard.py

Regression tests for: #1231
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

failures = 0


def check(what, ok, detail=''):
    global failures
    if not ok:
        failures += 1
        print(f'FAIL {what}' + (f': {detail}' if detail else ''))
    else:
        print(f'ok   {what}')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def strip_comments(src):
    src = re.sub(r'/\*.*?\*/', ' ', src, flags=re.S)
    return re.sub(r'//[^\n]*', ' ', src)


def body(src, name):
    """The body of the C function `name`, from its opening brace to the matching close."""
    m = re.search(r'^' + re.escape(name) + r'\s*\([^)]*\)\s*\{', src, flags=re.M)
    if not m:
        return None
    i, depth = m.end(), 1
    while i < len(src) and depth:
        depth += {'{': 1, '}': -1}.get(src[i], 0)
        i += 1
    return src[m.end():i - 1]


DRIVERS = [
    # driver, the file with DRIVER_MODULE, the file with the answer, the answer, the kept transform
    ('npuep', 'contrib/npuep/npuep.c', 'contrib/npuep/npuipsec.c', 'npuipsec_unload_check',
     'npuipsec_esp_orig'),
    ('octep', 'contrib/octep/octep.c', 'contrib/octep/octep_ipsec.c', 'octep_ipsec_interposed',
     'octep_esp_orig'),
]

for drv, modfile, ipsecfile, answer, kept in DRIVERS:
    mod = strip_comments(read(modfile))
    ips = strip_comments(read(ipsecfile))
    m = re.search(r'DRIVER_MODULE\(\s*' + drv + r'\s*,\s*pci\s*,\s*\w+\s*,\s*(\w+)\s*,', mod)
    check(f'{drv}: DRIVER_MODULE names a module event handler', m is not None and m.group(1) != 'NULL',
          m.group(1) if m else 'no DRIVER_MODULE line')
    if m is None or m.group(1) == 'NULL':
        continue
    evh = body(mod, m.group(1))
    check(f'{drv}: {m.group(1)} is defined', evh is not None)
    if evh is None:
        continue
    for word in ('MOD_QUIESCE', 'MOD_UNLOAD', answer + '()', 'EBUSY'):
        check(f'{drv}: {m.group(1)} refuses with {word}', word in evh)
    ans = body(ips, answer)
    check(f'{drv}: {answer} answers whether {kept} is set',
          ans is not None and re.search(re.escape(kept) + r'\s*!=\s*NULL', ans) is not None)
    check(f'{drv}: nothing sets {kept} back to NULL',
          re.search(re.escape(kept) + r'\s*=\s*NULL', ips) is None)

reload_sh = read('contrib/npuep/reload.sh')
code = '\n'.join(l for l in reload_sh.splitlines() if not l.lstrip().startswith('#'))
asked = code.find('dev.npuep.0.ipsec.interposed')
unload = code.find('kldunload')
check('reload.sh asks dev.npuep.0.ipsec.interposed', asked >= 0)
check('reload.sh asks it before it unloads anything', 0 <= asked < unload,
      f'asked at {asked}, first kldunload at {unload}')

print(f'{failures} failure(s)' if failures else 'all passed')
sys.exit(1 if failures else 0)
