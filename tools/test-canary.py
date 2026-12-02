#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""The canary (tools/behaviour/canary.py) with stand-ins for the appliance, git and GitHub; it never runs here.

  - not switched on: it does nothing, whatever is offered;
  - the gate: upstream.yml's issue read by its title, a release taken only where every plugin holds, never one
    this appliance runs already, nothing while an update it started is not checked;
  - run: the record before, then System: Firmware's update, the state kept; --dry-run changes nothing;
  - after-boot: waits for the release, then every installed plugin's behaviour tests and record-update.py
    --dry-run; the result kept; nothing posted without a token; with one, a comment, and the issue closed
    only where everything passed.

    python3 tools/test-canary.py
"""
import json
import os
import shutil
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = tempfile.mkdtemp(prefix='canary-')
os.environ.update(CANARY_CONF=os.path.join(WORK, 'canary.conf'), CANARY_STATE=os.path.join(WORK, 'state.json'),
                  CANARY_RESULT=os.path.join(WORK, 'result.md'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'behaviour'))
import canary                                                            # noqa: E402

FAILED = []


def ok(cond, what):
    print('%s %s' % ('ok  ' if cond else 'FAIL', what))
    if not cond:
        FAILED.append(what)


BODY_OK = 'The plugins, read against 26.7.11\n\n22 of 22 plugins hold against opnsense/core 26.7.11.\n\n- **os-quota**: holds - 12 entries.\n'
BODY_BAD = '21 of 22 plugins hold against opnsense/core 26.7.11.\n\n- **os-quota**: 1 of 12 entries no longer hold:\n'
ISSUES = [{'number': 1300, 'title': 'OPNsense 26.7.11 is out; this is verified against 26.7.10', 'body': BODY_OK}]
posted = []


def fetch(url, token=None, data=None, method=None):
    if data is not None:
        posted.append((url, method, json.loads(data.decode()), token))
        return {}
    return ISSUES


calls = []
version = {'now': '26.7.10_2'}
outputs = {}


def run(argv, **kw):
    calls.append(argv)
    name = os.path.basename(argv[0])
    if name == 'opnsense-version':
        return types.SimpleNamespace(stdout=version['now'] + '\n', returncode=0)
    if argv[0] == 'git':
        return types.SimpleNamespace(stdout='', stderr='', returncode=0)
    if name == 'sh':
        if kw.get('stdout'):
            kw['stdout'].write('a record\n')
        return types.SimpleNamespace(returncode=0)
    if len(argv) > 1 and argv[1].endswith('run.py'):
        return types.SimpleNamespace(stdout=outputs.get('tests', 'PASS os-quota pf-count-direction: the client\'s bytes first\n'),
                                     stderr='', returncode=outputs.get('tests_rc', 0))
    if len(argv) > 1 and argv[1].endswith('record-update.py'):
        return types.SimpleNamespace(stdout='would write compat.json', stderr='', returncode=outputs.get('record_rc', 0))
    return types.SimpleNamespace(stdout='', stderr='', returncode=0)


conf = {'ENABLED': 'no', 'NAME': 'the second XGS 3300', 'BASE': os.path.join(WORK, 'base'), 'TOKEN': ''}
open(canary.CONF, 'w').write('ENABLED=no\nNAME="the second XGS 3300"\n# TOKEN=/root/.canary-token\n')
ok(canary.settings()['NAME'] == 'the second XGS 3300' and canary.settings()['ENABLED'] == 'no', 'the settings file read')

ok(canary.run_update(conf, False, run, fetch)['what'] == 'nothing' and not any('configctl' in c[0] for c in calls),
   'not switched on: nothing, whatever is offered')
conf['ENABLED'] = 'yes'
ok(canary.release_issue(fetch) == ('26.7.11', 1300, True), 'the release read from upstream.yml\'s issue, every plugin holding')
ISSUES[0]['body'] = BODY_BAD
ok(canary.run_update(conf, False, run, fetch)['what'] == 'nothing', 'a plugin that does not hold: not taken')
ISSUES[0]['body'] = BODY_OK
version['now'] = '26.7.11'
ok('already' in canary.run_update(conf, False, run, fetch)['why'], 'the release this appliance runs already: not taken')
version['now'] = '26.7.10_2'
ISSUES[0]['title'] = 'Something else'
ok(canary.run_update(conf, False, run, fetch)['why'] == 'no open issue of a new OPNsense release', 'no release issue: nothing')
ISSUES[0]['title'] = 'OPNsense 26.7.11 is out; this is verified against 26.7.10'
calls.clear()
answer = canary.run_update(conf, True, run, fetch)
ok(answer['what'] == 'update' and not any(c[0].endswith('configctl') for c in calls) and not os.path.exists(canary.STATE),
   'a dry run says it would update, and changes nothing')
answer = canary.run_update(conf, False, run, fetch)
state = canary.load_state()
ok(answer.get('started') and calls[-1] == ['/usr/local/sbin/configctl', 'firmware', 'update'] and state['phase'] == 'updating'
   and state['target'] == '26.7.11' and open(state['before']).read() == 'a record\n',
   'run: the record before, then System: Firmware\'s update, the state kept')
ok(canary.run_update(conf, False, run, fetch)['what'] == 'wait', 'nothing more while the update it started is not checked')

ok(canary.after_boot(conf, False, run, fetch)['what'] == 'wait', 'after-boot before the release is in: waits')
version['now'] = '26.7.11'
scripts = os.path.join(WORK, 'none')
real_isdir = os.path.isdir


def isdir(path):
    if path.startswith('/usr/local/opnsense/scripts/'):
        return path.endswith('/quota') or path.endswith('/portguard')
    if path.endswith(os.path.join('tests', 'behaviour')):
        return True
    return real_isdir(path)


canary.os.path.isdir = isdir
answer = canary.after_boot(conf, False, run, fetch)
ran = [c for c in calls if len(c) > 1 and c[1].endswith('run.py')]
ok([c[2].split(os.sep)[-1] for c in ran] == ['os-portguard', 'os-quota'] and all('--local' in c for c in ran),
   'the behaviour tests of the plugins installed, on this appliance itself')
ok(answer['passed'] and not answer['posted'] and posted == [] and 'PASS os-quota' in open(canary.RESULT).read(),
   'everything passed: the result kept, nothing posted without a token')
token = os.path.join(WORK, 'token')
open(token, 'w').write('t0ken\n')
conf['TOKEN'] = token
canary.save_state(dict(state, phase='updating'))
answer = canary.after_boot(conf, False, run, fetch)
ok([(p[1], p[3]) for p in posted] == [('POST', 't0ken'), ('PATCH', 't0ken')] and posted[1][2] == {'state': 'closed'},
   'with a token: the result commented on the issue, and the issue closed')
posted.clear()
outputs.update(tests='FAIL os-portguard pf-block: differs\n', tests_rc=1)
canary.save_state(dict(state, phase='updating'))
answer = canary.after_boot(conf, False, run, fetch)
ok(not answer['passed'] and [p[1] for p in posted] == ['POST'], 'a test that failed: commented, the issue left open')
canary.os.path.isdir = real_isdir

shutil.rmtree(WORK, ignore_errors=True)
print('%d failed' % len(FAILED) if FAILED else 'all passed')
sys.exit(1 if FAILED else 0)
