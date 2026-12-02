#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
"""tools/check-soak-record.py on made-up pull requests: which changed files need a soak, and which
"Soak record:" lines of a body hold.

    python3 tools/test-soak-record.py

A file of the connection path missed is a change merged unsoaked; a line read wrongly is a soak that
failed, or never ran, taken for one that passed.
"""
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('check_soak_record', os.path.join(HERE, 'check-soak-record.py'))
csr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(csr)

failures = 0


def check(what, got, want):
    global failures
    if got != want:
        failures += 1
        print('FAIL %s: got %r, want %r' % (what, got, want))
    else:
        print('ok   %s' % what)


MODELS = csr.families()
LINE136 = ('Soak record: PASS - XGS 136 (npuep 1a2b3c4d), 30 min, 1,234,567 connections, 4 streams; closings refused '
           '0 of 1,200,000 judged; frozen ports 0; table peak 4.9 %; coprocessor memory free 49 % -> 48 %; '
           'soak-136-20261202T1000Z.json sha256 1a2b3c4d5e6f7a8b')
LINE3300 = LINE136.replace('XGS 136 (npuep', 'XGS 3300 (octep').replace('soak-136-', 'soak-3300-')


def passed(files, body):
    return csr.judge(files, body, MODELS)[0]


# the files: the connection path and nothing else
check('models.py read: the XGS 136 is ARMADA', csr.family_of('XGS 136', MODELS), 'armada')
check('models.py read: the XGS 3300 is OCTEON TX', csr.family_of('xgs  3300', MODELS), 'octeontx')
check('npuflow.c needs a soak', sorted(csr.touched(['contrib/npuep/npuflow.c'])), ['armada'])
check('npuflow.h needs a soak', sorted(csr.touched(['contrib/npuep/npuflow.h'])), ['armada'])
check('npugiu.c needs a soak', sorted(csr.touched(['contrib/npuep/npugiu.c'])), ['armada'])
check('octep_dp.c needs a soak', sorted(csr.touched(['contrib/octep/octep_dp.c'])), ['octeontx'])
check('an octep_flow file needs a soak', sorted(csr.touched(['contrib/octep/octep_flow.c'])), ['octeontx'])
check('both families', sorted(csr.touched(['contrib/octep/octep_dp.c', 'contrib/npuep/npuflow.c'])),
      ['armada', 'octeontx'])
check('npuep.c, octep.c, a page, a tool: none', csr.touched(
    ['contrib/npuep/npuep.c', 'contrib/octep/octep.c', 'docs/npuep/flows.md', 'tools/test-flows.py',
     'src/opnsense/scripts/xgs/flows.py', 'contrib/npuep/npunwa.c']), {})
check('a file beside, not under: none', csr.touched(['other/contrib/npuep/npuflow.c']), {})
check('nothing of the path: passes without a line', passed(['README.md', 'contrib/npuep/npuep.c'], ''), True)

# the lines
check('no line: fails', passed(['contrib/npuep/npuflow.c'], 'Fixes the closing check.'), False)
check('the ARMADA line: passes', passed(['contrib/npuep/npuflow.c'], 'Fixes it.\n\n' + LINE136 + '\n'), True)
check('in a list, CRLF: passes', passed(['contrib/npuep/npuflow.c'], 'x\r\n- ' + LINE136 + '\r\ny'), True)
check('in a quote: passes', passed(['contrib/npuep/npuflow.c'], '> ' + LINE136), True)
check('a model of the family that is not the lab\'s: passes',
      passed(['contrib/npuep/npuflow.c'], LINE136.replace('XGS 136', 'XGS 126')), True)
check('the other family\'s line only: fails', passed(['contrib/npuep/npuflow.c'], LINE3300), False)
check('both families changed, one line: fails',
      passed(['contrib/npuep/npuflow.c', 'contrib/octep/octep_dp.c'], LINE136), False)
check('both families changed, both lines: passes',
      passed(['contrib/npuep/npuflow.c', 'contrib/octep/octep_dp.c'], LINE136 + '\n' + LINE3300), True)
check('FAIL: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace('PASS', 'FAIL')), False)
check('a FAIL and a PASS of the family: the PASS holds',
      passed(['contrib/npuep/npuflow.c'], LINE136.replace('PASS', 'FAIL') + '\n' + LINE136), True)
check('20 minutes: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace('30 min', '20 min')), False)
check('45 minutes: passes', passed(['contrib/npuep/npuflow.c'], LINE136.replace('30 min', '45 min')), True)
check('no length: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace('30 min, ', '')), False)
check('no connections: fails',
      passed(['contrib/npuep/npuflow.c'], LINE136.replace('1,234,567 connections', 'a lot')), False)
check('no sha256: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace(' sha256 1a2b3c4d5e6f7a8b', '')), False)
check('a short sha256: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace('1a2b3c4d5e6f7a8b', '1a2b')), False)
check('no record: fails', passed(['contrib/npuep/npuflow.c'],
                                 LINE136.replace('soak-136-20261202T1000Z.json', 'the record')), False)
check('a model nobody knows: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace('XGS 136', 'XGS 999')), False)
check('words before PASS: fails', passed(['contrib/npuep/npuflow.c'], LINE136.replace('PASS', 'it was a PASS')), False)
check('the words mentioned, not a line: fails',
      passed(['contrib/npuep/npuflow.c'], 'The Soak record: line follows later.'), False)
r = csr.records(LINE136, MODELS)[0]
check('the line read', (r['verdict'], r['model'], r['family'], r['minutes'], r['connections'], r['record']),
      ('PASS', 'XGS 136', 'armada', 30, 1234567, 'soak-136-20261202T1000Z.json'))
check('the example the failure prints holds', passed(['contrib/npuep/npuflow.c'], csr.EXAMPLE), True)
ok, lines = csr.judge(['contrib/octep/octep_dp.c'], LINE136.replace('PASS', 'FAIL'), MODELS)
check('a failure names the file and the family', any('octep_dp.c' in x for x in lines) and
      any('OCTEON TX' in x for x in lines), True)
check('a failure prints the line to add', any(csr.EXAMPLE in x for x in lines), True)

# main(): not a pull request; a pull request read from its event, the API not asked
saved = dict(os.environ)
try:
    os.environ.pop('GITHUB_EVENT_NAME', None)
    check('no event: passes', csr.main(), 0)
    os.environ['GITHUB_EVENT_NAME'] = 'push'
    check('a push: passes', csr.main(), 0)
    for body, want in ((LINE136, 0), ('nothing', 1)):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'event.json')
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({'pull_request': {'number': 7, 'body': body},
                           'repository': {'full_name': 'example/repo'}}, f)
            os.environ.update(GITHUB_EVENT_NAME='pull_request', GITHUB_EVENT_PATH=path,
                              GITHUB_REPOSITORY='example/repo')
            os.environ.pop('GH_TOKEN', None)
            os.environ.pop('GITHUB_TOKEN', None)
            real = csr.changed_files
            csr.changed_files = lambda repo, number: (['contrib/npuep/npuflow.c'], 'made up')
            try:
                check('a pull request, its body from the event (%s)' % ('a line' if want == 0 else 'none'),
                      csr.main(), want)
            finally:
                csr.changed_files = real
finally:
    os.environ.clear()
    os.environ.update(saved)

print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
