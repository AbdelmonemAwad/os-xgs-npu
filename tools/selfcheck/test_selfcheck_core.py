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
"""The self-check's common part, held to this plugin (os-xgs-npu's tools/selfcheck/test_selfcheck_core.py,
written here by its generate.py: change it there).

What is checked, with stand-ins and no OPNsense:
  - selfcheck_data.json is this plugin's selfcheck.json: its parts, and every check of the plugin's own of
    one of them or of none;
  - the hooks start the check detached at boot and after an update, the hourly look is in cron, configd
    runs it, the installers start it and the removal takes its files;
  - the safe mode: a part goes off on a failed check of its own - after a second look - and only that part,
    comes back on when its checks pass, is switched again where something of it is left, says an error
    while in use and a warning where it is not, a notice at the hourly look, and never fails its caller;
  - a switch that was not done, off or on again, stays due in the record, and the hourly look does it; what a
    switch() asks configd or runs is run again where it was not done, as configctl and a program say it;
  - a part that only warns is never switched off: a failed check of it is in the record and the log, the hourly
    look goes on until it passes, and switch() is called for it then alone;
  - the contract read on a made-up firewall: each section, an entry missing failing its own part;
  - the firewall dry run's judgement on lines as OPNsense 26.7's Rule::ruleToText() writes them (rendered by
    opnsense/core 26.7's own classes): a table, an address, an interface, the action, the direction or
    quick lost is a failure, a rule commented out is not - but every block rule of a direction commented
    out is, unless only because its interface is not there;
  - with PHP, where there is one: the warning in OPNsense's status, the hook's reading of the record, and
    the probe's dry run through a stand-in of the firewall's plugin system.

    python3 tools/test-selfcheck-core.py
"""
import ast
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONF = json.load(open(os.path.join(ROOT, 'selfcheck.json'), encoding='utf-8'))
SCRIPTS = os.path.join(ROOT, 'src', 'opnsense', 'scripts', CONF['scripts'])
sys.path.insert(0, SCRIPTS)
import selfcheck_core as core                                            # noqa: E402

FAILED = []


def ok(cond, what):
    print('%s %s' % ('ok  ' if cond else 'FAIL', what))
    if not cond:
        FAILED.append(what)


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as handle:
        return handle.read()


def src(path):
    """/usr/local/X as src/X."""
    return os.path.join(ROOT, 'src', path[len('/usr/local/'):])


DATA = json.loads(read('src', 'opnsense', 'scripts', CONF['scripts'], 'selfcheck_data.json'))
S = '/usr/local/opnsense/scripts/%s/selfcheck.py' % CONF['scripts']

# ---------------------------------------------------------------------------- the plugin's settings
ok(DATA['plugin'] == CONF['plugin'] and DATA['tag'] == CONF['tag'], 'the data names this plugin and its program')
ok(sorted(DATA['parts']) == sorted(CONF['parts']), 'the data has selfcheck.json\'s parts')
WARNS = sorted(p for p, about in CONF['parts'].items() if about.get('warn'))
GOES_OFF = sorted(p for p in CONF['parts'] if p not in WARNS)
ok((DATA.get('warn') or []) == WARNS, 'and which of them only warn: %s' % (', '.join(WARNS) or 'none'))
ok(all(e['part'] is None or e['part'] in CONF['parts'] for e in DATA['opnsense']),
   'every contract entry is of a part, or of none')
plugin = importlib.import_module('selfcheck')
ok(plugin.core is core if hasattr(plugin, 'core') else True, 'selfcheck.py uses this core')
own = [(cid, part) for cid, part, _f, _e in core.CHECKS]
ok(all(part is None or part in CONF['parts'] for _cid, part in own), 'every check of the plugin\'s is of a part, or of none')
ok(len({cid for cid, _part in own}) == len(own), 'no two checks of the plugin\'s share an id')
ok(not {cid for cid, _part in own} & {'rules-render', 'model', 'own-files', 'services', 'opnsense'} and
   not any(cid.startswith('opnsense-') for cid, _part in own), 'no check of the plugin\'s takes a common one\'s id')
for name in ('switch', 'residue', 'in_use', 'judge_rules'):
    ok(getattr(plugin, name, None) is None or callable(getattr(plugin, name)), 'selfcheck.py\'s %s, where it has one, is a function' % name)
for path in DATA['own']:
    ok(os.path.exists(src(path)), 'the data\'s own file %s is in src/' % path)
beside = {name[:-3] for name in os.listdir(SCRIPTS) if name.endswith('.py')} - {'selfcheck_core'}
at_top = {name for node in ast.parse(read('src', 'opnsense', 'scripts', CONF['scripts'], 'selfcheck.py')).body
          for name in ([a.name for a in node.names] if isinstance(node, ast.Import) else
                       [node.module] if isinstance(node, ast.ImportFrom) else [])}
ok(not beside & at_top, 'no module of the plugin\'s own is imported at selfcheck.py\'s top, where one that does not load '
   'would end the look unsaid - core.own() gives it: %s' % (', '.join(sorted(beside & at_top)) or 'none'))

# ------------------------------------------------------------------------ where it is started from
starts = sorted(f for f in os.listdir(os.path.join(ROOT, 'src', 'etc', 'rc.syshook.d', 'start')) if f.endswith('-selfcheck'))
updates = sorted(f for f in os.listdir(os.path.join(ROOT, 'src', 'etc', 'rc.syshook.d', 'update')) if f.endswith('-selfcheck'))
ok(len(starts) == 1 and '/usr/sbin/daemon -f "${S}" --after boot --wait' in read('src', 'etc', 'rc.syshook.d', 'start', starts[0])
   and 'S=%s' % S in read('src', 'etc', 'rc.syshook.d', 'start', starts[0]), 'the boot hook starts it detached, waiting')
ok(len(updates) == 1 and '/usr/sbin/daemon -f "${S}" --after update --wait' in read('src', 'etc', 'rc.syshook.d', 'update', updates[0]),
   'the update hook starts it detached, waiting')
cron = read('src', 'etc', 'cron.d', '%s-selfcheck' % CONF['scripts'])
ok(re.search(r'^\d+ \* \* \* \* root %s --after recheck ' % re.escape(S), cron, re.M) is not None, 'cron looks again every hour')
actions = read('src', 'opnsense', 'service', 'conf', 'actions.d', 'actions_%s.conf' % CONF['scripts'])
ok(re.search(r'^\[selfcheck\]\ncommand:%s\n' % re.escape(S), actions, re.M) is not None, 'configctl %s selfcheck runs it' % CONF['scripts'])
install = read('install', 'install.sh')
ok('/usr/sbin/daemon -f %s --after install --wait > /dev/null 2>&1 || true' % S in install, 'install.sh starts it, and cannot fail on it')
ok(install.index('/usr/sbin/daemon -f %s' % S) > install.find('cp -R'), 'install.sh starts it after the files are copied')
post = read('pkg', 'post-install.sh')
ok('/usr/sbin/daemon -f %s --after install --wait > /dev/null 2>&1 || true' % S in post, 'the package\'s post-install starts it')
uninstall = read('install', 'uninstall.sh')
for path in ('/usr/local/etc/rc.syshook.d/start/' + starts[0], '/usr/local/etc/rc.syshook.d/update/' + updates[0],
             '/usr/local/etc/cron.d/%s-selfcheck' % CONF['scripts'],
             '/usr/local/opnsense/mvc/app/library/OPNsense/System/Status/%sStatus.php' % CONF['status']):
    ok(path in uninstall, 'uninstall.sh removes %s' % path)

# ------------------------------------------------------------------------------- the safe mode
WORK = tempfile.mkdtemp(prefix='selfcheck-core-')
sys.path.append(WORK)
with open(os.path.join(WORK, 'sc_whole.py'), 'w') as h:
    h.write('ANSWER = 42\n')
with open(os.path.join(WORK, 'sc_needs.py'), 'w') as h:
    h.write('import sc_left_out_of_python\n')
ok(core.own('sc_whole').ANSWER == 42, 'own(): a module of the plugin\'s own that loads is that module')
r = core.results_of('x', 'a', lambda: core.own('sc_needs').anything())
ok(not r['ok'] and 'sc_needs.py not loaded' in r['reason'] and 'sc_left_out_of_python' in r['reason'],
   'own(): one that does not load fails the check that uses it, and says why: %s' % r['reason'])
sys.path.remove(WORK)
LOGGED = []
SWITCHED = []


class Fake:
    """A plugin of two parts that are switched off and one, c, that only warns, its checks answering as told."""
    answers = {}
    left = set()
    uses = {}

    @staticmethod
    def switch(part, now_off):
        SWITCHED.append((part, now_off))

    @staticmethod
    def residue(part):
        return part in Fake.left

    @staticmethod
    def in_use():
        return Fake.uses


def fake_core():
    core._data = {'plugin': 'os-fake', 'tag': 'fake', 'state_dir': WORK, 'record': os.path.join(WORK, 'selfcheck.json'),
                  'parts': {'a': 'part a', 'b': 'part b', 'c': 'part c'}, 'warn': ['c'], 'opnsense': [], 'own': [],
                  'services': False}
    core.PLUGIN = Fake
    core.CHECKS[:] = []
    for cid, part in (('a1', 'a'), ('a2', 'a'), ('b1', 'b'), ('c1', 'c'), ('w1', None)):
        core.check(cid, part)(lambda cid=cid: Fake.answers.get(cid, ''))
    core.check('e1', None, error=True)(lambda: Fake.answers.get('e1', ''))
    core.log = lambda priority, message: LOGGED.append((priority, message))
    core.RECHECK_DELAY = 0
    core.SHARED_LOCK = os.path.join(WORK, 'shared.lock')
    core.probe = lambda: {}


fake_core()
import syslog                                                            # noqa: E402
ERR, WARN, NOTE = syslog.LOG_ERR, syslog.LOG_WARNING, syslog.LOG_NOTICE

r = core.selfcheck('boot', now=1000)
ok(r['off'] == {} and SWITCHED == [] and os.path.exists(os.path.join(WORK, 'selfcheck.json')),
   'all checks passing: nothing off, nothing switched, the record written')

Fake.answers = {'a2': 'gone'}
LOGGED.clear()
r = core.selfcheck('update', now=2000)
ok(list(r['off']) == ['a'] and r['off']['a']['checks'] == ['a2'] and r['off']['a']['since'] == 2000, 'a failed check of a part switches that part off')
ok(SWITCHED == [('a', True)] and r['entered'] == ['a'], 'only that part is switched, now')
ok(any(p == ERR and 'part a switched off: a2 failed: gone' in m for p, m in LOGGED), 'an error line names the part, the check and why')
ok(core.off('a') is not None and core.off('b') is None, 'the record says a is off and b is not')

calls = []
original = core.checks


def flaky(only=None):
    """The checks, a second look at any of them passing."""
    calls.append(only)
    if only:
        return [dict(x, ok=True, reason='') for x in original(only)]
    return original(only)


core.checks = flaky
Fake.answers = {'a1': 'still'}
SWITCHED.clear()
r = core.selfcheck('boot', now=3000)
ok(calls == [None] and 'a' in r['off'] and r['off']['a']['since'] == 2000 and SWITCHED == [],
   'a failure of a part already off is not looked at twice, and keeps its since')
Fake.answers = {'b1': 'once'}
calls.clear()
r = core.selfcheck('boot', now=3100)
core.checks = original
ok(calls == [None, {'b1'}] and 'b' not in r['off'], 'a failure of a part that is on is looked at again, and a pass then stands')
ok(('a', False) in SWITCHED and r['left'] == ['a'], 'a part whose checks all pass comes back on')

Fake.answers = {'b1': 'broken'}
Fake.uses = {'b': False}
LOGGED.clear()
SWITCHED.clear()
r = core.selfcheck('boot', now=4000)
ok('b' in r['off'] and r['off']['b']['in_use'] is False, 'a part not in use goes off all the same, marked so')
ok(any(p == WARN and 'not in use' in m for p, m in LOGGED) and not any(p == ERR for p, m in LOGGED),
   'a part not in use is a warning, not an error')
LOGGED.clear()
r = core.selfcheck('recheck', now=4500)
ok([p for p, m in LOGGED if m.startswith('part b')] == [NOTE] and r['in_use']['b'] is False,
   'the hourly look at a part still off and not in use is a notice, the warning not said again')
Fake.uses = {}
LOGGED.clear()
r = core.selfcheck('recheck', now=5000)
ok(r['off']['b']['since'] == 4000 and [p for p, m in LOGGED if m.startswith('part b')] == [ERR],
   'the hourly look at a part still off keeps its since, and says once the error of a part now in use')
LOGGED.clear()
r = core.selfcheck('recheck', now=5100)
ok([p for p, m in LOGGED if m.startswith('part b')] == [NOTE], 'the next hourly look at it is a notice')

Fake.left = {'b'}
SWITCHED.clear()
core.selfcheck('boot', now=6000)
ok(SWITCHED == [('b', True)], 'a part still off with something of it left is switched off again')
Fake.left = set()

# a switch that was not done: due in the record, and done by a later look
DUE = []


def refuses(part, now_off):
    """A switch() whose step was not done, and what the record names as due while it runs."""
    DUE.append((part, now_off, core.record().get('due')))
    raise RuntimeError('configd socket missing')


switches = Fake.switch
Fake.switch = staticmethod(refuses)
Fake.answers = {}
LOGGED.clear()
r = core.selfcheck('recheck', now=6100)
ok(r['off'] == {} and r['due'] == {'b': 6100} and core.record()['due'] == {'b': 6100},
   'a part back on whose switch was not done is due in the record')
ok(DUE == [('b', False, {'b': 6100})], 'and was due there before its switch ran, for a run cut short')
ok([m for p, m in LOGGED if p == ERR] == ['part b not switched on now, the next hour tries again: configd socket missing']
   and not any('switched on again' in m for p, m in LOGGED), 'an error line says so, and nothing says that it is on again')
ok(any(m.endswith('; its switch not done yet: part b') for p, m in LOGGED), 'the last line of the look names it')
printed = []
core.print = lambda *a, **k: printed.append(json.loads(a[0]))
core.quiet = lambda after=None: True
core.main(['--after', 'recheck'], Fake)
ok(DUE[1:] == [('b', False, {'b': 6100})] and printed[-1].get('due') == {'b': 6100},
   'the hourly look goes on with nothing off, tries it again and keeps when it was first due')
Fake.switch = switches
SWITCHED.clear()
LOGGED.clear()
core.main(['--after', 'recheck'], Fake)
ok(SWITCHED == [('b', False)] and core.record()['due'] == {}, 'once it can be done the hourly look does it, and nothing is due')
ok(any(p == NOTE and m == 'part b: switched on again now, which an earlier look could not do' for p, m in LOGGED), 'and says so')
core.main(['--after', 'recheck'], Fake)
ok(printed[-1] == {'message': 'nothing switched off'}, 'after which the hourly look reads its record and ends')
Fake.answers = {'b1': 'broken'}
Fake.switch = staticmethod(refuses)
core.selfcheck('boot', now=6200)
Fake.answers = {}
core.selfcheck('recheck', now=6220)
Fake.answers = {'b1': 'broken'}
Fake.switch = switches
LOGGED.clear()
r = core.selfcheck('recheck', now=6240)
ok('b' in r['off'] and r['due'] == {} and not any('earlier look' in m for p, m in LOGGED),
   'one that goes off again while switching it on was due: said as switched off, not as what an earlier look could not do')
Fake.answers = {}
core.selfcheck('recheck', now=6260)


class Cut(BaseException):
    pass


def cut_short(part, now_off):
    raise Cut


Fake.answers = {'b1': 'broken'}
Fake.switch = staticmethod(cut_short)
LOGGED.clear()
try:
    core.selfcheck('boot', now=6280)
except Cut:
    pass
ok([m for p, m in LOGGED if p == ERR] == ['part b switched off: b1 failed: broken'] and core.record()['due'] == {'b': 6280},
   'what failed is said before the switches: a look that ends in one has said it, and left it due')
del Fake.switch
Fake.answers = {}
r = core.selfcheck('recheck', now=6290)
ok(r['off'] == {} and r['due'] == {}, 'a plugin with no switch(): nothing to do, and nothing due')
Fake.answers = {'b1': 'broken'}
Fake.switch = staticmethod(refuses)
core.selfcheck('boot', now=6295)
LOGGED.clear()
core.selfcheck('recheck', now=6297)
ok((NOTE, 'part b to be switched off, not done yet: b1 failed: broken') in LOGGED,
   'the hourly look does not call a part off whose switch is not done')
Fake.switch = switches
SWITCHED.clear()
r = core.selfcheck('recheck', now=6300)
ok(SWITCHED == [('b', True)] and r['due'] == {} and 'b' in r['off'],
   'a part gone off whose switch was not done is switched off by the next look, with nothing of it seen left')
Fake.left = {'b'}
Fake.switch = staticmethod(refuses)
r = core.selfcheck('recheck', now=6400)
ok(r['due'] == {'b': 6400} and core.record()['due'] == {'b': 6400}, 'and so is one that something is left of')
Fake.left = set()
Fake.switch = switches
Fake.answers = {}
SWITCHED.clear()
r = core.selfcheck('boot', now=6500)
ok(SWITCHED == [('b', False)] and r['off'] == {} and r['due'] == {}, 'one still due that comes back on is switched on, once')
del core.print
importlib.reload(core)
fake_core()


# a part that only warns
def said_of_c():
    return [(p, m) for p, m in LOGGED if m.startswith('part c')]


Fake.answers = {'c1': 'gone', 'a1': 'gone too'}
Fake.uses = {}
SWITCHED.clear()
LOGGED.clear()
r = core.selfcheck('update', now=6600)
ok(list(r['off']) == ['a'] and SWITCHED == [('a', True)] and list(r['due']) == [] and r['failing'] == {
    'c': {'since': 6600, 'checks': ['c1'], 'opnsense': r['opnsense'], 'in_use': True}},
   'a failed check of a part that only warns switches nothing off; the record has it under "failing"')
ok(said_of_c() == [(ERR, 'part c, nothing switched off: c1 failed: gone')] and
   LOGGED[-1][1].endswith('switched off: part a; only warned of: part c'), 'an error line says it, and the last line of the look')
ok(core.off('c') is None and 'c' not in (core.record().get('off') or {}), 'its code finds it on')
Fake.answers = {'c1': 'gone'}
core.selfcheck('boot', now=6610)
calls.clear()
core.checks = flaky
SWITCHED.clear()
LOGGED.clear()
r = core.selfcheck('recheck', now=6620)
ok(calls == [None] and r['failing']['c']['since'] == 6600 and SWITCHED == [] and
   said_of_c() == [(NOTE, 'part c, a check still failing: c1 failed: gone')],
   'the hourly look at it: not looked at twice, since when kept, a notice alone')
Fake.answers = {}
SWITCHED.clear()
LOGGED.clear()
r = core.selfcheck('boot', now=6630)
ok(r['failing'] == {} and r['due'] == {} and SWITCHED == [('c', False)] and said_of_c() == [(NOTE, 'part c: its checks pass again')],
   'its checks passing again: said, and switch() called once, as for a part back on')
Fake.answers = {'c1': 'once'}
calls.clear()
LOGGED.clear()
r = core.selfcheck('boot', now=6640)
core.checks = original
ok(calls == [None, {'c1'}] and r['failing'] == {} and said_of_c() == [], 'a failure that a second look does not see warns of nothing')
Fake.answers = {'c1': 'gone'}
Fake.uses = {'c': False}
LOGGED.clear()
r = core.selfcheck('boot', now=6650)
ok(r['failing']['c']['in_use'] is False and said_of_c() == [(WARN, 'part c, not in use, nothing switched off: c1 failed: gone')],
   'one not in use: a warning, marked so in the record')
Fake.uses = {}
printed = []
core.print = lambda *a, **k: printed.append(json.loads(a[0]))
core.quiet = lambda after=None: True
LOGGED.clear()
core.main(['--after', 'recheck'], Fake)
ok('c' in printed[-1].get('failing', {}) and [p for p, m in said_of_c()] == [ERR],
   'the hourly look goes on while it fails, and says the error of a part now in use')
Fake.answers = {}
Fake.switch = staticmethod(refuses)
LOGGED.clear()
core.main(['--after', 'recheck'], Fake)
ok(printed[-1]['failing'] == {} and list(printed[-1]['due']) == ['c'] and said_of_c() == [
    (ERR, 'part c: not done now, the next hour tries again: configd socket missing'), (NOTE, 'part c: its checks pass again')],
   'what its passing starts not done: an error line, and due')
Fake.answers = {'c1': 'gone'}
DUE.clear()
LOGGED.clear()
core.main(['--after', 'recheck'], Fake)
ok(DUE == [] and printed[-1]['due'] == {} and 'c' in printed[-1]['failing'] and [p for p, m in said_of_c()] == [ERR],
   'failing again meanwhile: nothing is due, and nothing is run')
Fake.answers = {}
core.main(['--after', 'recheck'], Fake)
Fake.switch = switches
SWITCHED.clear()
LOGGED.clear()
core.main(['--after', 'recheck'], Fake)
ok(SWITCHED == [('c', False)] and printed[-1]['due'] == {} and
   said_of_c() == [(NOTE, 'part c: done now, which an earlier look could not do')], 'done by a later look, which says so')
core.main(['--after', 'recheck'], Fake)
ok(printed[-1] == {'message': 'nothing switched off'}, 'after which the hourly look reads its record and ends')
core.save(core.record_path(), {'off': {'c': {'since': 6000, 'checks': ['c1'], 'in_use': True}}, 'due': {}})
Fake.answers = {'c1': 'gone'}
SWITCHED.clear()
LOGGED.clear()
r = core.selfcheck('install', now=6700)
ok(r['off'] == {} and list(r['failing']) == ['c'] and SWITCHED == [('c', False)] and
   (NOTE, 'part c switched on again: a failed check of it only warns') in LOGGED,
   'one that was switched off before it only warned is switched on again, its check failing or not')
core.save(core.record_path(), {'off': {'c': {'since': 6000, 'checks': ['c1'], 'in_use': True}}, 'due': {}})
Fake.switch = staticmethod(refuses)
r = core.selfcheck('install', now=6701)
r = [r['due'], core.selfcheck('recheck', now=6702)['due']]
Fake.switch = switches
SWITCHED.clear()
LOGGED.clear()
ok(r == [{'c': 6701}, {'c': 6701}] and core.selfcheck('recheck', now=6703)['due'] == {} and SWITCHED == [('c', False)] and
   (NOTE, 'part c: switched on again now, which an earlier look could not do') in LOGGED,
   'where that was not done it stays due while the check goes on failing, until a look does it')
Fake.answers = {}
core.selfcheck('recheck', now=6710)
core.save(core.record_path(), {'off': {}, 'failing': {'a': {'since': 6000, 'checks': ['a1'], 'in_use': True}}, 'due': {}})
Fake.answers = {'a1': 'once'}
calls.clear()
core.checks = flaky
r = core.selfcheck('install', now=6720)
core.checks = original
ok(calls == [None, {'a1'}] and r['off'] == {}, 'one that only warned before is looked at twice, as any part that is on, before it goes off')
Fake.answers = {}
del core.print
importlib.reload(core)
fake_core()

Fake.answers = {'w1': 'warned', 'e1': 'erred'}
LOGGED.clear()
r = core.selfcheck('boot', now=7000)
ok(r['off'] == {} and any(p == WARN and 'w1 failed' in m for p, m in LOGGED) and any(p == ERR and 'e1 failed' in m for p, m in LOGGED),
   'a check of no part warns, one marked error is an error line; neither switches anything off')

core.check('boom', 'a')(lambda: 1 / 0)
Fake.answers = {}
r = core.selfcheck('boot', now=8000)
ok('a' in r['off'] and 'ZeroDivisionError' in [x for x in r['checks'] if x['id'] == 'boom'][0]['reason'],
   'a check that stops is failed, the error its reason')
core.CHECKS[:] = [c for c in core.CHECKS if c[0] != 'boom']

printed = []
real_print = print
core.print = lambda *a, **k: printed.append(a[0])
core.selfcheck = lambda after, now=None: 1 / 0
core.main(['--after', 'boot'], Fake)
ok(printed and 'stopped' in printed[-1], 'main() never fails its caller: it prints why it stopped')
del core.print
importlib.reload(core)
fake_core()
printed.clear()
core.print = lambda *a, **k: printed.append(a[0])
os.remove(os.path.join(WORK, 'selfcheck.json'))
core.main(['--after', 'recheck'], Fake)
ok(printed and 'nothing switched off' in printed[-1], 'the hourly look with nothing off reads its record and ends')
del core.print

importlib.reload(core)
real_stderr, sys.stderr = sys.stderr, io.StringIO()
try:
    rc = core.main(['--help'])
    helped = sys.stderr.getvalue()
finally:
    sys.stderr = real_stderr
ok(rc == 0 and '--after recheck' in helped and 'WHAT.' not in helped
   and helped.rstrip().endswith('selfcheck.py, from %s (https://github.com/AbdelmonemAwad/%s)' % (DATA['plugin'], DATA['plugin'])),
   'its help gives the ways to run it and says where it comes from: this plugin')


# ------------------------------------------------------------------- the services, through a restart
class Box:
    """pfctl and pgrep as a firewall answers them, configd and cron each gone for a number of looks."""

    def __init__(self, configd=0, cron=0, pf=True):
        self.gone = {'configd': configd, 'cron': cron}
        self.pf = pf
        self.looks = 0

    def run(self, argv, timeout=60, **kwargs):
        name = 'configd' if argv[-1] == 'configd.py' else argv[-1]
        if argv[0] == core.PFCTL:
            return subprocess.CompletedProcess(argv, 0, 'Status: %s\n' % ('Enabled' if self.pf else 'Disabled'), '')
        if name == 'configd':
            self.looks += 1
        if self.gone.get(name, 0) > 0:
            self.gone[name] -= 1
            return subprocess.CompletedProcess(argv, 1, '', '')
        return subprocess.CompletedProcess(argv, 0, '1\n', '')


class Clock:
    """The time services() reads, in place of the time module: monotonic() moves on only by sleep(), and
    each sleep is kept. A wait that goes on past 1000 readings or sleeps stops here, so it fails, not hangs."""

    def __init__(self):
        self.now = 0
        self.slept = []
        self.read = 0

    def monotonic(self):
        self.read += 1
        if self.read > 1000:
            raise RuntimeError('still waiting after 1000 readings of the clock')
        return self.now

    def sleep(self, seconds):
        if len(self.slept) >= 1000:
            raise RuntimeError('still waiting after 1000 sleeps')
        self.slept.append(seconds)
        self.now += seconds


def services(run):
    """services() with run() and a Clock in place: its reason, and the clock."""
    clock = Clock()
    core.run, core.time = run, clock
    return core.services(), clock


real_run, real_time = core.run, core.time
WAITS = -(-core.SERVICE_WAIT // core.POLL)          # the looks after the first, POLL seconds apart
try:
    box = Box()
    reason, clock = services(box.run)
    ok(reason == '' and box.looks == 1 and clock.slept == [], 'the services all there: one look, no wait, no reason')
    box = Box(configd=2, cron=1)
    reason, clock = services(box.run)
    ok(reason == '' and box.looks == 3 and clock.slept == [core.POLL] * 2,
       'configd gone for two looks and cron for one, as in a restart: looked for again POLL seconds apart, '
       'no reason (%d looks)' % box.looks)
    box = Box(pf=False)
    reason, clock = services(box.run)
    ok(reason == 'pf is not enabled' and box.looks == 1 and clock.slept == [],
       'pf off: said at once, nothing looked for again')
    box = Box(configd=99, cron=99)
    reason, clock = services(box.run)
    ok(reason == 'configd is not running; cron is not running' and box.looks == 1 + WAITS
       and clock.slept == [core.POLL] * WAITS,
       'gone past SERVICE_WAIT: both said, after %d looks POLL seconds apart' % box.looks)

    def no_pgrep(argv, timeout=60, **kwargs):
        if argv[0] == core.PGREP:
            raise OSError('no pgrep')
        return Box().run(argv)
    reason, clock = services(no_pgrep)
    ok(reason == 'pgrep could not be run; cron is not running', 'no pgrep: said')

    asked = []

    def stopped_with_a_job(argv, timeout=60, **kwargs):
        """cron stopped while a job it started still runs: a process of cron's name is there, so pgrep -x cron
        answers 0, and the daemon its pid file names is not, the file no longer locked, so pgrep -L -F answers 3
        (as FreeBSD 15.1 answered on 2026-12-22)."""
        if argv[0] == core.PGREP and argv[-1] == 'cron':
            asked.append(list(argv))
            return subprocess.CompletedProcess(argv, 3 if '-F' in argv else 0, '', '')
        return Box().run(argv)
    reason, clock = services(stopped_with_a_job)
    ok(reason == 'cron is not running' and clock.slept == [core.POLL] * WAITS,
       'cron stopped with a job of its still running: the job not taken for the daemon, said after SERVICE_WAIT (#1408)')
    ok(asked and all(x[:2] == [core.PGREP, '-a'] and '-L' in x and x[x.index('-F') + 1] == core.CRON_PID
                     for x in asked if '-F' in x) and all('-F' in x for x in asked),
       'cron looked for by its pid file, locked, and with -a, as the hourly look runs under it')
finally:
    core.run, core.time = real_run, real_time
    importlib.reload(core)


# --------------------------------------------------------------------------- what a switch() asks for
class Ends:
    """A program whose runs end as told, the last way for every run after: (status, stdout, stderr, seconds), or an
    exception and the seconds before it."""

    def __init__(self, *ways):
        self.ways = list(ways)
        self.asked = []
        self.clock = Clock()

    def run(self, argv, timeout=60, **kwargs):
        way = self.ways.pop(0) if len(self.ways) > 1 else self.ways[0]
        self.asked.append(list(argv))
        self.clock.now += way[-1]
        if isinstance(way[0], Exception):
            raise way[0]
        return subprocess.CompletedProcess(argv, *way[:3])


def asks(function, *ways):
    """What a function of the core's says where its programs end so: '' done, else its error; and the program."""
    ends = Ends(*ways)
    core.run, core.time = ends.run, ends.clock
    try:
        function()
        return '', ends
    except RuntimeError as e:
        return str(e), ends


wrote = []


def reload_filter(*words):
    """A filter reload, or the action given, while OPNsense writes the rules, and pf's refusal, at the times in wrote."""
    asked = core.run

    def run(argv, *more, **kw):
        for name, at in zip((core.RULES, core.RULES_ERROR), wrote):
            if at:
                with open(name, 'w') as h:
                    h.write('There were error(s) loading the rules: 192.0.2.1\n')
                os.utime(name, (at, at))
        return asked(argv, *more, **kw)
    core.run = run
    try:
        core.configctl(*(words or ('filter', 'reload', 'skip_alias')))
    finally:
        core.run = asked


RELOAD = [core.CONFIGCTL, '-w', str(core.CONFIGD_WAIT), 'filter', 'reload', 'skip_alias']
GONE = (255, '', 'configd socket missing (@/var/run/configd.socket)\n', core.CONFIGD_WAIT)
try:
    said, ends = asks(reload_filter, (0, 'OK\n', '', 2))
    ok(said == '' and ends.asked == [RELOAD] and ends.clock.slept == [], 'configd says OK: done, asked once')
    said, ends = asks(reload_filter, GONE, (0, 'OK\n', '', 2))
    ok(said == '' and len(ends.asked) == 2 and ends.clock.slept == [core.TRY_AGAIN],
       'no socket of configd\'s, as in a restart: asked again, and done')
    said, ends = asks(reload_filter, GONE)
    ok('configd socket missing' in said and len(ends.asked) == core.TRIES, 'configd gone for good: an error after %d' % core.TRIES)
    said, ends = asks(reload_filter, (0, 'Error (1)\n', '', 2))
    ok(said.endswith('filter reload skip_alias: Error (1)') and len(ends.asked) == core.TRIES,
       'configctl exits with 0 and says Error (1): not done')
    said, ends = asks(reload_filter, (0, 'Action not allowed or missing\n', '', 0))
    ok(said.endswith(': Action not allowed or missing'), 'an action configd has not: not done')
    said, ends = asks(reload_filter, (0, '', '', 3))
    ok(said.endswith(': no answer') and len(ends.asked) == core.TRIES, 'configd ended before it answered: not done')
    said, ends = asks(reload_filter, (0, '', 'error in configd communication, see syslog for details\n', 120))
    ok(said == '' and len(ends.asked) == 1, 'no answer within configctl\'s own 120 seconds: configd goes on with it, asked once')
    said, ends = asks(reload_filter, (0, '', '', core.CONFIGD_LIMIT + 2), (0, 'OK\n', '', 2))
    ok(said == '' and len(ends.asked) == 2, 'configd ended before it answered, long after its socket was waited for: not taken for its limit')
    core.RULES, core.RULES_ERROR = os.path.join(WORK, 'rules.debug'), os.path.join(WORK, 'rules.error')
    wrote[:] = (1000, 1001)
    said, ends = asks(reload_filter, (0, 'OK\n', '', 2))
    ok('pf refused the rules' in said and '192.0.2.1' not in said and len(ends.asked) == 1,
       'configd says OK and pf refused the rules: not done, not asked again at once, the owner\'s rule not said')
    wrote[:] = (1002, 1003)
    said, ends = asks(lambda: reload_filter('syslog', 'restart'), (0, 'OK\n', '', 2))
    ok(said == '' and core.rules_refused(), 'another action says nothing of the rules, refused while it ran')
    wrote[:] = ()
    said, ends = asks(reload_filter, (0, 'OK\n', '', 2))
    ok(said == '' and core.rules_refused(), 'a reload that wrote no rules, the filter disabled, and an older refusal: done')
    wrote[:] = (1004, None)
    said, ends = asks(reload_filter, (0, 'OK\n', '', 2))
    ok(said == '', 'an older refusal, the rules written again since: done')
    os.remove(core.RULES_ERROR)
    wrote[:] = (1005, None)
    said, ends = asks(reload_filter, (0, 'OK\n', '', 2))
    ok(said == '', 'no refusal: done')
    wrote[:] = ()
    said, ends = asks(lambda: core.step(['/x', 'run']), (1, '', '', 1), (0, '', '', 1))
    ok(said == '' and ends.asked == [['/x', 'run']] * 2 and ends.clock.slept == [core.TRY_AGAIN], 'a program that failed is run again')
    said, ends = asks(lambda: core.step(['/x', 'run']), (3, '', 'no\n httpd\n', 1))
    ok(said == '/x run: ended with status 3: no httpd', 'one that goes on failing: an error with its status and its words')
    said, ends = asks(lambda: core.step(['/x', 'run'], timeout=9), (subprocess.TimeoutExpired('/x', 9), 9))
    ok(said == '/x run: not ended within 9 seconds' and len(ends.asked) == 1, 'one that takes too long is not run again here')
    said, ends = asks(lambda: core.step(['/x', 'run']), (OSError('not there'), 0))
    ok(said == '/x run: not there' and len(ends.asked) == core.TRIES, 'one that cannot be started: an error')
    said, ends = asks(lambda: core.step(['/x', 'run'], undone=lambda ran: ran.stdout), (0, 'one failed', '', 1), (0, '', '', 1))
    ok(said == '' and len(ends.asked) == 2, 'one that says in its answer what failed is judged by it')
    says = {}
    for name, answer in (('done', '{"status": "ok", "errors": []}'), ('off', '{"status": "off"}'), ('plain', '{"changed": true}'),
                         ('failed', '{"status": "failed", "message": "no table"}'), ('steps', '{"status": "failed", "steps": ["a"]}'),
                         ('errors', '{"status": "ok", "errors": ["one", "two"]}'), ('nothing', ''), ('a list', '[]'),
                         ('busy', '{"status": "busy"}'), ('busy too', '{"message": "the last run\'s", "busy": true}'),
                         ('not busy', '{"status": "ok", "busy": false}'),
                         ('warned', '\nWarning: Undefined variable in /x on line 3\n{"status": "failed", "message": "no"}\n')):
        says[name] = asks(lambda: core.step(['/x'], undone=core.answered), (0, answer, '', 1))[0]
    ok(not (says['done'] or says['off'] or says['plain']), 'answered(): an answer that names no failure is done')
    ok(says['failed'] == '/x: no table' and says['errors'] == '/x: one; two' and '"steps": ["a"]' in says['steps'],
       'answered(): its message, its errors or the answer itself where it failed')
    ok(says['nothing'] == says['a list'] == '/x: no answer that can be read', 'answered(): no JSON object, not done')
    ok(says['busy'] == says['busy too'] == '/x: another run of it was under way' and not says['not busy'],
       'answered(): another run under way, which may have read the record before it changed: not done')
    ok(says['warned'] == '/x: no', 'answered(): read from the last line, a warning of PHP\'s before it')
    said, ends = asks(lambda: core.step(['/x'], undone=core.answered), (1, '{"status": "ok"}', 'stopped', 1))
    ok(said == '/x: ended with status 1: stopped {"status": "ok"}', 'answered(): an answer that names no failure and a status that does: not done')
    ran = []
    said, ends = asks(lambda: core.steps(reload_filter, lambda: ran.append('second'), lambda: 1 / 0), (0, 'Error (1)', '', 1))
    ok(ran == ['second'] and 'Error (1); ' in said and 'zero' in said, 'steps(): each run whatever became of the one before, every error said')
finally:
    core.run, core.time = real_run, real_time
    importlib.reload(core)
ok(core.run([sys.executable, '-c', r'import os; os.write(1, b"caf\xe9")']).stdout == 'caf\ufffd',
   'a program that prints a byte that is no UTF-8 is read all the same')

# ------------------------------------------------------------------- the contract on a made-up firewall
importlib.reload(core)
FW = os.path.join(WORK, 'fw')
os.makedirs(os.path.join(FW, 'actions.d'))
os.makedirs(os.path.join(FW, 'templates', 'OPNsense', 'IPFW'))
os.makedirs(os.path.join(FW, 'inc'))
open(os.path.join(FW, 'templates', 'OPNsense', 'IPFW', '+TARGETS'), 'w').close()
with open(os.path.join(FW, 'actions.d', 'actions_filter.conf'), 'w') as h:
    h.write('[reload]\ncommand:x\n[refresh_aliases]\ncommand:y\n')
with open(os.path.join(FW, 'inc', 'filter.inc'), 'w') as h:
    h.write('<?php\nfunction filter_configure_sync($verbose = false)\n{\n}\n')
with open(os.path.join(FW, 'text.py'), 'w') as h:
    h.write('class BaseBlocklistHandler:\n')
present = os.path.join(FW, 'text.py')
core.ACTIONS = os.path.join(FW, 'actions.d')
core.TEMPLATES = os.path.join(FW, 'templates')
core.PHP_TREES = (os.path.join(FW, 'inc'),)
core.CAPTIVE_DB = os.path.join(FW, 'none.sqlite')
entries = [
    {'section': 'files', 'entry': present, 'part': 'a'},
    {'section': 'files', 'entry': os.path.join(FW, 'gone'), 'part': 'b'},
    {'section': 'configd', 'entry': 'filter reload skip_alias', 'part': 'a'},
    {'section': 'configd', 'entry': 'filter flush', 'part': None},
    {'section': 'templates', 'entry': 'OPNsense/IPFW', 'part': 'a'},
    {'section': 'templates', 'entry': 'OPNsense/Shaper', 'part': None},
    {'section': 'functions', 'entry': 'filter_configure_sync', 'part': 'a'},
    {'section': 'functions', 'entry': 'interfaces_gone', 'part': None},
    {'section': 'texts', 'entry': present + ': class BaseBlocklistHandler', 'path': present, 'text': 'class BaseBlocklistHandler', 'part': 'a'},
    {'section': 'texts', 'entry': present + ': def get_policies', 'path': present, 'text': 'def get_policies', 'part': None},
    {'section': 'captiveportal', 'entry': 'cp_clients.zoneid', 'part': 'a'},
    {'section': 'classes', 'entry': 'OPNsense\\Firewall\\Plugin::registerFilterRule', 'part': 'a'},
    {'section': 'classes', 'entry': 'OPNsense\\Gone', 'part': None},
]
core._data = {'plugin': 'os-fake', 'parts': {'a': 'part a', 'b': 'part b'}, 'opnsense': entries}
core.probe = lambda: {'classes': [{'entry': 'OPNsense\\Firewall\\Plugin::registerFilterRule', 'ok': True},
                                  {'entry': 'OPNsense\\Gone', 'ok': False, 'reason': 'no such class'}]}
got = {x['id']: x for x in core.opnsense_checks()}
ok(got['opnsense-a']['ok'], 'every entry of part a there: its check passes (a file, configd with a parameter, a '
   'template, a function, a text, a class and its method; the captive portal with no database not looked at)')
ok(not got['opnsense-b']['ok'] and 'gone' in got['opnsense-b']['reason'], 'a file gone fails its own part')
ok(not got['opnsense']['ok'] and all(w in got['opnsense']['reason'] for w in ('filter flush', 'OPNsense/Shaper', 'interfaces_gone',
                                                                             'def get_policies', 'OPNsense\\Gone')),
   'what is gone of no part is named in the warning: an action, a template, a function, a text, a class')
try:
    import sqlite3
    db = os.path.join(FW, 'cp.sqlite')
    sqlite3.connect(db).execute('CREATE TABLE cp_clients (zoneid INTEGER, sessionid TEXT)')
    core.CAPTIVE_DB = db
    core._data['opnsense'] = [{'section': 'captiveportal', 'entry': 'cp_clients.zoneid', 'part': 'a'},
                              {'section': 'captiveportal', 'entry': 'cp_clients.gone', 'part': 'b'}]
    got = {x['id']: x for x in core.opnsense_checks()}
    ok(got['opnsense-a']['ok'] and not got['opnsense-b']['ok'], 'the captive portal\'s columns, read from its database')
    core.CAPTIVE_DB = os.path.join(FW, 'opened.sqlite')
    with open(core.CAPTIVE_DB, 'w'):
        pass
    ok(all(x['ok'] for x in core.opnsense_checks()),
       'a database without a table, as OPNsense\'s Sessions page makes it where no zone was ever used, is no database')
except ImportError:
    ok(True, 'no sqlite3 here: the captive portal\'s columns not looked at')

# ----------------------------------------------------------------- the dry run's judgement of rules
# As opnsense/core 26.7's FilterRule writes them (its Rule::ruleToText(), rendered by its own classes).
GOOD = {'conf': {'type': 'block', 'direction': 'in', 'quick': True, 'ipprotocol': 'inet', 'from': '<t_over>',
                 'to': '(self)', 'to_not': True, 'descr': 'X: a host'},
        'text': '#debug:Gateway not allowed for block rules\nblock in quick inet from {<t_over>} to {!(self)} '
                'label "06dfcbe76b33f4b79bce300437b3324c" # X: a host\n'}
PORTS = {'conf': {'type': 'block', 'direction': 'in', 'quick': True, 'protocol': 'tcp', 'from': '<t_over>', 'to': '(self)',
                  'to_port': '1:52', 'descr': 'X: ports'},
         'text': 'block in quick inet proto tcp from {<t_over>} to {(self)} port {1:52} label "c8" # X: ports\n'}
ON = {'conf': {'type': 'pass', 'direction': 'in', 'quick': True, 'interface': 'lan', 'protocol': '2', 'descr': 'X: igmp'},
      'text': 'pass in quick on igb1 inet proto 2 from {any} to {any} keep state label "a1" # X: igmp\n'}
ok(core.judge(GOOD) == [] and core.judge(PORTS) == [] and core.judge(ON) == [], 'rules written as given pass')
lost = dict(GOOD, text=GOOD['text'].replace('{<t_over>}', '{any}'))
ok(any('without <t_over>' in p for p in core.judge(lost)), 'a table OPNsense dropped - a block of everything - fails')
ok(any('"not"' in p for p in core.judge(dict(GOOD, text=GOOD['text'].replace('{!(self)}', '{(self)}')))), 'a "not" dropped fails')
ok(any('no interface' in p for p in core.judge(dict(ON, text=ON['text'].replace('on igb1 ', '')))), 'an interface dropped fails')
ok(any('not block' in p for p in core.judge(dict(GOOD, text=GOOD['text'].replace('block in', 'pass in')))), 'a block written as a pass fails')
ok(any('direction' in p for p in core.judge(dict(GOOD, text=GOOD['text'].replace('block in', 'block out')))), 'a direction turned fails')
ok(any('quick' in p for p in core.judge(dict(GOOD, text=GOOD['text'].replace(' quick', '')))), 'quick dropped fails')
ok(any('protocol' in p for p in core.judge(dict(PORTS, text=PORTS['text'].replace('proto tcp ', '')))), 'a protocol dropped fails')
BOTH = dict(PORTS, conf=dict(PORTS['conf'], protocol='TCP/UDP'), text=PORTS['text'].replace('proto tcp ', 'proto {tcp udp} '))
ok(core.judge(BOTH) == [], 'TCP/UDP, one choice of OPNsense\'s, is written as the list of both, and passes')
ok(any('protocol' in p for p in core.judge(dict(BOTH, text=PORTS['text']))), 'one of the two dropped fails')
ok(any('every port' in p for p in core.judge(dict(PORTS, text=PORTS['text'].replace(' port {1:52}', '')))),
   'a port dropped - a block of every port - fails')
ok(any('port to 1:5, not 1:52' in p for p in core.judge(dict(PORTS, text=PORTS['text'].replace('1:52', '1:5')))),
   'another port written fails')
ok(any('every port' in p for p in core.judge(dict(PORTS, text=PORTS['text'].replace(' port {1:52}', '').replace(
    'from {<t_over>}', 'from {<t_over>} port {1:52}')))), 'a port written on the other side fails')
for given, written in ((22, '{22}'), ('5060-5070', '{5060:5070}'), ('sip_ports', '$sip_ports'), ('https', '{https}'), ('any', '')):
    ok(core.judge(dict(PORTS, conf=dict(PORTS['conf'], to_port=given),
                       text=PORTS['text'].replace(' port {1:52}', written and ' port ' + written))) == [],
       'a port given as %s and written %s passes' % (given, written or 'as none'))
ok(core.judge(dict(PORTS, conf=dict(PORTS['conf'], from_port='1024:65535'), text=PORTS['text'].replace(
    'from {<t_over>}', 'from {<t_over>} port {1024:65535}'))) == [], 'ports on both sides pass')
ok(core.judge(dict(GOOD, text='# ' + GOOD['text'].splitlines()[1])) == [], 'a rule OPNsense commented out is not looked at')
# Block rules OPNsense could not place, as opnsense/core 26.7.10 writes them where Rule.php no longer takes a
# table as it is given (the lab's break of its literal table, 2026-12-02): commented out, after the reason.
SHUT_IN = {'conf': {'type': 'block', 'direction': 'in', 'quick': True, 'ipprotocol': 'inet', 'from': '<t_over>',
                    'descr': 'X: in'},
           'text': '#debug:Unable to convert address, see from for details\n'
                   '# block in quick inet from {"<t_over>"} to {any} label "27" # X: in\n'}
SHUT_OUT = {'conf': {'type': 'block', 'direction': 'out', 'log': True, 'quick': True, 'ipprotocol': 'inet6',
                     'to': '<t_over>', 'descr': 'X: out'},
            'text': '#debug:Unable to convert address, see to for details\n'
                    '# block out log quick inet6 from {any} to {"<t_over>"} label "04" # X: out\n'}
OUT = {'conf': dict(SHUT_OUT['conf'], descr='X: out, written'),
       'text': 'block out log quick inet6 from {any} to {<t_over>} label "05" # X: out, written\n'}
NO_IF = {'conf': dict(GOOD['conf'], interface='opt9', descr='X: on opt9'),
         'text': '#debug:Interface opt9 not found\n# block in quick on ##opt9## inet from {<t_over>} to {!(self)} '
                 'label "a9" # X: on opt9\n'}
got = core.unplaced([SHUT_IN, SHUT_OUT])
ok(core.judge(SHUT_IN) == [] and len(got) == 2 and '"block in"' in got[0] and '"block out"' in got[1]
   and 'Unable to convert address, see from for details' in got[0] and 'X: out' in got[1],
   'every block rule of a direction written commented out fails, with the reason OPNsense gave')
got = core.unplaced([SHUT_IN, OUT, dict(SHUT_OUT, conf=dict(SHUT_OUT['conf'], direction='any'))])
ok(len(got) == 2 and '"block in"' in got[0] and '"block"' in got[1] and 'X: out' in got[1],
   'directions apart: "any" is its own, an out rule written does not cover it')
ok(core.unplaced([GOOD, SHUT_IN, OUT, SHUT_OUT]) == [],
   'a block rule commented out among others of its direction written - the owner\'s - fails nothing')
ok(core.unplaced([dict(SHUT_IN, conf=dict(SHUT_IN['conf'], direction=''))])[0].startswith('every "block in"'),
   'no direction given is "in", as OPNsense writes it')
ok(core.unplaced([dict(SHUT_IN, conf=dict(SHUT_IN['conf'], disabled=True))]) == []
   and core.unplaced([dict(SHUT_IN, conf=dict(SHUT_IN['conf'], disabled='0'))]) != [],
   'a rule the plugin gave disabled is not counted, one given disabled "0" - not disabled to PHP - is')
ok(core.unplaced([NO_IF]) == [] and core.unplaced([dict(NO_IF, conf=dict(NO_IF['conf'], interface='lan,opt9'),
                                                  text=NO_IF['text'] + SHUT_IN['text'])]) != [],
   'a line commented out only because its interface is not there is not counted; another line of the rule is')
ok(core.unplaced([dict(NO_IF, text=NO_IF['text'].replace('#debug:Interface opt9 not found',
                                                         '#debug:Unable to convert address, see from for details|'
                                                         'Interface opt9 not found'))]) == [],
   'nor where OPNsense gives the interface beside another reason: the interface is the owner\'s')
ok(core.unplaced([dict(SHUT_IN, text='# block in quick inet from {<t_over>} to {any} # X: in\n')])
   == ['every "block in" rule written commented out, blocking nothing (no reason given): X: in'],
   'a line commented out without a reason counts, and the reason says so')
ok(core.unplaced([ON, dict(ON, text='# ' + ON['text'])]) == [], 'pass rules are not counted')
core._data = {'firewall': {'part': 'a', 'marker': 'X: '}, 'parts': {'a': 'part a'}}
core.PLUGIN = None
core.probe = lambda: {'firewall': {'rules': [GOOD, lost], 'error': 'refused', 'stopped': None}}
r = core.rules_check()
ok(r['part'] == 'a' and not r['ok'] and 'the hook stopped: refused' in r['reason'] and '<t_over>' in r['reason'],
   'rules-render fails on what the hook caught and on a rule written wrong')
core.probe = lambda: {'firewall': {'rules': [SHUT_IN, SHUT_OUT], 'error': None, 'stopped': None}}
r = core.rules_check()
ok(r['part'] == 'a' and not r['ok'] and '"block in"' in r['reason'] and '"block out"' in r['reason'],
   'rules-render fails where every block rule was written commented out: the part blocks nothing')
core.probe = lambda: {'stopped': 'config.inc could not be loaded'}
ok(not core.rules_check()['ok'], 'rules-render fails where OPNsense\'s files could not be loaded')

# ------------------------------------------------------------------------------ PHP: the status, the hook
PHP = shutil.which('php')
if PHP is None:
    ok(True, 'no php here: the status, the hook\'s reading and the probe are not run')
else:
    status = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'library', 'OPNsense', 'System', 'Status',
                          '%sStatus.php' % CONF['status'])
    rec = os.path.join(WORK, 'status.json')
    harness = r'''<?php
namespace OPNsense\System { abstract class AbstractStatus { public $internalPriority; public $internalPersistent;
  public $internalTitle; public $internalLocation; public $internalStatus = 'OK'; public $internalTimestamp;
  public $internalMessage = ''; } class SystemStatusCode { const WARNING = 'WARNING'; } }
namespace { if (!function_exists('gettext')) { function gettext($s) { return $s; } } define('%s_SELFCHECK_STATUS', $argv[2]); require $argv[1];
  $c = new OPNsense\System\Status\%sStatus(); $c->collectStatus();
  echo json_encode([$c->internalStatus, $c->internalMessage, $c->internalLocation, $c->internalPersistent]); }
''' % (CONF.get('prefix', CONF['scripts']).upper(), CONF['status'])
    hfile = os.path.join(WORK, 'status-harness.php')
    with open(hfile, 'w') as h:
        h.write(harness)

    def status_of(record):
        with open(rec, 'w') as h:
            json.dump(record, h)
        out = subprocess.run([PHP, hfile, status, rec], capture_output=True, text=True)
        return json.loads(out.stdout) if out.returncode == 0 else ['error', out.stderr]

    says = {'off': 'Switched off until a later check passes', 'late': 'is not done yet and is tried every hour',
            'failing': 'Nothing was switched off'}
    for key, some in (('off', GOES_OFF), ('failing', WARNS)):
        if not some:
            continue
        part, label = some[0], CONF['parts'][some[0]]['label']
        s = status_of({key: {part: {'since': 1, 'checks': ['x'], 'in_use': True}}})
        ok(s[0] == 'WARNING' and label in s[1] and [k for k in says if says[k] in s[1]] == [key] and s[2] == CONF['location'] and
           s[3] is True, 'OPNsense\'s status warns, names the part, links to the page and stays: %s' % s[:2])
        ok(status_of({key: {part: {'since': 1, 'in_use': False}}})[0] == 'OK', 'a part not in use is left out of the status')
        ok(status_of({key: {}})[0] == 'OK', 'nothing %s, nothing said' % key)
        s = status_of({key: {}, 'due': {part: 1}, 'in_use': {part: True}})
        ok(s[0] == 'WARNING' and label in s[1] and [k for k in says if says[k] in s[1]] == ['late' if key == 'off' else key],
           'a part whose switching on is still due is named too, and not said to be off: %s' % s[1])
        ok(status_of({key: {}, 'due': {part: 1}, 'in_use': {part: False}})[0] == 'OK', 'and left out where it is not in use')
        if key == 'off':
            s = status_of({'off': {part: {'since': 1, 'in_use': True}}, 'due': {part: 1}})
            ok(label in s[1] and [k for k in says if says[k] in s[1]] == ['late'],
               'one whose switching off was not done is not said to be off: %s' % s[1])
            ok(status_of({'off': {part: {'since': 1, 'in_use': False}}, 'due': {part: 1}})[0] == 'OK', 'nor one not in use')
    if GOES_OFF and WARNS:
        s = status_of({'off': {GOES_OFF[0]: {'since': 2}}, 'failing': {WARNS[0]: {'since': 1}}})
        ok(all(CONF['parts'][p]['label'] in s[1] for p in (GOES_OFF[0], WARNS[0])) and
           [k for k in says if says[k] in s[1]] == ['off', 'failing'],
           'one off and one failing: each said in its own way')

    if GOES_OFF and (CONF.get('firewall') or CONF.get('hook')):
        part = GOES_OFF[0]
        hook = os.path.join(ROOT, 'src', 'etc', 'inc', 'plugins.inc.d', '%s.inc' % (CONF.get('hook') or CONF['scripts']))
        p = CONF.get('prefix') or CONF['scripts']
        hh = os.path.join(WORK, 'hook-harness.php')
        with open(hh, 'w') as h:
            h.write('<?php\ndefine("%s_SELFCHECK_RECORD", $argv[2]);\nrequire $argv[1];\n'
                    'echo json_encode([%s_selfcheck_off("%s"), %s_selfcheck_off("nopart")]);\n' % (p.upper(), p, part, p))
        with open(rec, 'w') as h:
            json.dump({'off': {part: {'since': 1}}}, h)
        out = subprocess.run([PHP, hh, hook, rec], capture_output=True, text=True)
        ok(out.stdout.strip() == '[true,false]', 'the hook reads the record: %s off, nothing else (%s)' % (part, out.stdout.strip() or out.stderr.strip()[-200:]))
        out = subprocess.run([PHP, hh, hook, ''], capture_output=True, text=True)
        ok(out.stdout.strip() == '[false,false]', 'with the record not read, nothing is off (the dry run)')

    # the probe, through a stand-in of OPNsense's legacy files and of the firewall's plugin system
    inc = os.path.join(WORK, 'inc')
    os.makedirs(inc, exist_ok=True)
    for name in ('config.inc', 'util.inc', 'interfaces.inc'):
        open(os.path.join(inc, name), 'w').write('<?php\n')
    open(os.path.join(inc, 'filter.inc'), 'w').write(r'''<?php
namespace OPNsense\Firewall { class Plugin { private $r = [];
  public function registerFilterRule($prio, $conf) { if (!empty($conf['refuse'])) { throw new \Exception('refused'); } $this->r[] = [$prio, $conf]; }
  public function iterateFilterRules() { foreach ($this->r as [$p, $c]) { yield $p => new Rule($c); } }
  public function outputNatRules() { return "rdr on igb0 X: nat\nrdr other\n"; } }
  class Rule { private $c; public function __construct($c) { $this->c = $c; } public function getRawRule() { return $this->c; }
  public function __toString() { return $this->c['type'] . " in quick from {" . ($this->c['from'] ?? 'any') . "} to {any} # " . $this->c['descr'] . "\n"; } } }
namespace { function filter_core_get_initialized_plugin_system() { return new OPNsense\Firewall\Plugin(); } }
''')
    open(os.path.join(inc, 'hook.inc'), 'w').write(r'''<?php
function fake_firewall($fw) {
  if (FAKE_SELFCHECK_RECORD !== '') { return; }
  $fw->registerFilterRule(1, ['type' => 'block', 'from' => '<fake>', 'descr' => 'X: mine']);
  $fw->registerFilterRule(1, ['type' => 'pass', 'descr' => 'core: not mine']);
  try { $fw->registerFilterRule(1, ['refuse' => 1]); } catch (\Throwable $e) { $GLOBALS['fake_selfcheck_error'] = $e->getMessage(); }
}
''')
    data = {'opnsense': [{'section': 'classes', 'entry': 'OPNsense\\Firewall\\Plugin::registerFilterRule'},
                         {'section': 'classes', 'entry': 'OPNsense\\Firewall\\Plugin::gone'},
                         {'section': 'classes', 'entry': 'OPNsense\\Gone'}],
            'firewall': {'hook': os.path.join(inc, 'hook.inc'), 'function': 'fake_firewall', 'marker': 'X: ',
                         'error': 'fake_selfcheck_error', 'constant': 'FAKE_SELFCHECK_RECORD', 'nat': True,
                         'samples': [{'prio': 2, 'conf': {'type': 'block', 'from': '<sample>', 'descr': 'X: sample'}}]},
            'models': ['OPNsense\\Firewall\\Plugin', 'OPNsense\\Gone']}
    df = os.path.join(WORK, 'data.json')
    json.dump(data, open(df, 'w'))
    probe = os.path.join(SCRIPTS, 'selfcheck_probe.php')
    out = subprocess.run([PHP, '-d', 'include_path=' + inc, probe, df], capture_output=True, text=True)
    try:
        a = json.loads(out.stdout)
    except ValueError:
        a = {'stopped': out.stdout + out.stderr}
    cl = {c['entry']: c['ok'] for c in a.get('classes', [])}
    ok(cl == {'OPNsense\\Firewall\\Plugin::registerFilterRule': True, 'OPNsense\\Firewall\\Plugin::gone': False, 'OPNsense\\Gone': False},
       'the probe loads the classes and their methods: %s' % (cl or a))
    fw = a.get('firewall') or {}
    ok([r['conf']['descr'] for r in fw.get('rules', [])] == ['X: mine', 'X: sample'] and fw.get('error') == 'refused' and
       fw.get('nat') == ['rdr on igb0 X: nat'], 'the probe\'s dry run: the plugin\'s rules and samples, the hook\'s error, its NAT lines (%s)' % fw)
    ok([m['ok'] for m in a.get('models', [])] == [True, False], 'the probe constructs the models')
    out = subprocess.run([PHP, '-d', 'include_path=' + os.path.join(WORK, 'none'), probe, df], capture_output=True, text=True)
    ok('could not be loaded' in json.loads(out.stdout).get('stopped', ''), 'OPNsense\'s files missing: the probe says so, and answers')

shutil.rmtree(WORK, ignore_errors=True)
print('%d failed' % len(FAILED) if FAILED else 'all passed')
sys.exit(1 if FAILED else 0)
