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
"""The self-check kit (tools/selfcheck, docs/selfcheck.md) on a made-up plugin.

generate.py writes the kit's files into a plugin tree made here - selfcheck.json, contract.json, a firewall
hook, the installers, a README and a checks.yml, as every plugin of the family has them - and then:
  - a second run changes nothing, and --check passes;
  - a generated file changed by hand, or a block of one, fails --check, and a run puts it back;
  - the blocks land where they belong: the installer's before its self-update record, the removal before
    its first rm, the hook's function after its header, the README's before the licence, the jobs at the
    end of checks.yml;
  - the data has the contract's entries with their parts, what is skipped left out, runtime paths only
    where mapped; a selfcheck.json that names a part that is not one, or no part at all, is refused;
  - the generated test (test_selfcheck_core.py) passes in that plugin: the common part held to it;
  - a plugin whose part only warns has no reader of the safe mode, not in its files nor in its hook, and its texts
    say that nothing is switched off; one that had them loses them at the next run; one with both kinds has both;
  - the record's reader (safemode.py): off() for what switch() runs, held() for a page, which also says so while
    the switch back on is due, late() while either switch is; a record missing, damaged or of another shape switches
    nothing off.

    python3 tools/test-selfcheck-kit.py

Regression tests for: #1384, #1414
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, 'tools', 'selfcheck', 'generate.py')
FAILED = []


def ok(cond, what):
    print('%s %s' % ('ok  ' if cond else 'FAIL', what))
    if not cond:
        FAILED.append(what)


def write(tree, path, text):
    full = os.path.join(tree, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def read(tree, path):
    with open(os.path.join(tree, path), encoding='utf-8') as handle:
        return handle.read()


def gen(*args):
    return subprocess.run([sys.executable, GEN] + list(args), capture_output=True, text=True)


TESTS = []


def start_test(tree):
    """The generated test of a plugin tree, started on a copy of it: the three run side by side."""
    copy = tree + '-test'
    shutil.copytree(tree, copy)
    said = open(os.path.join(copy, 'said.txt'), 'w+', encoding='utf-8', errors='replace')
    TESTS.append((os.path.basename(tree), said, subprocess.Popen([sys.executable, 'tools/test-selfcheck-core.py'],
                                                                 cwd=copy, stdout=said, stderr=subprocess.STDOUT)))


def end_tests():
    for name, said, run in TESTS:
        code = run.wait()
        said.seek(0)
        text = said.read()
        said.close()
        failed = '\n'.join(line for line in text.splitlines() if line.startswith('FAIL'))
        ok(code == 0, 'the generated test passes in %s%s' % (name, '' if code == 0 else ':\n%s\n%s' % (failed, text[-2000:])))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SETTINGS = {
    'selfcheck': 1, 'plugin': 'os-sample', 'scripts': 'sample', 'tag': 'sample', 'title': 'Sample',
    'location': '/ui/sample', 'status': 'SampleSelfCheck', 'priority': 50,
    'parts': {'rules': {'name': 'the sample rules', 'label': 'Sample rules', 'off': 'its rules are not registered',
                        'looks': 'its rules as OPNsense writes them'}},
    'contract': {'classes:OPNsense\\Firewall\\Plugin': 'rules', 'configd:filter reload': 'rules',
                 'runtime:/var/run/sample.pid': None},
    'skip': ['files:/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt'],
    'firewall': {'part': 'rules', 'marker': 'Sample: ', 'function': 'sample_firewall'},
}
CONTRACT = {
    'contract': 1, 'plugin': 'os-sample',
    'files': ['/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt', '/usr/local/etc/rc.syshook'],
    'runtime': ['/var/run/sample.pid', '/var/log/sample'],
    'classes': {'OPNsense\\Firewall\\Plugin': ['registerFilterRule'], 'OPNsense\\Core\\Config': []},
    'configd': ['filter reload'],
    'unchecked': {'/usr/local/opnsense/scripts/xgs': "os-xgs-npu's"},
}
HOOK = '''<?php

/*
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 *
 * The sample's rules.
 */

function sample_firewall($fw)
{
    if (sample_selfcheck_off('rules')) {
        return $fw;
    }
    try {
        $fw->registerFilterRule(1, ['type' => 'block', 'from' => '<sample>', 'descr' => 'Sample: a rule']);
    } catch (\\Throwable $e) {
        $GLOBALS['sample_selfcheck_error'] = $e->getMessage();
    }
    return $fw;
}
'''
SELFCHECK = '''#!/usr/local/bin/python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
"""The sample's own checks."""
import sys

import selfcheck_core as core


@core.check('sample-own', 'rules')
def own():
    return ''


def switch(part, now_off):
    pass


if __name__ == '__main__':
    sys.exit(core.main(sys.argv[1:], sys.modules[__name__]))
'''
INSTALL = '''#!/bin/sh
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
cp -R "${HERE}/src/" /usr/local/
configctl filter reload > /dev/null 2>&1 || true

# What this install is, for the self-update: the commit.
echo installed
'''
UNINSTALL = '''#!/bin/sh
set -e
echo removing
rm -f /usr/local/etc/inc/plugins.inc.d/sample.inc
rm -rf /usr/local/opnsense/scripts/sample
rm -f /usr/local/opnsense/service/conf/actions.d/actions_sample.conf
rm -rf /var/db/os-sample
echo "Sample removed"
'''
DEINSTALL = '''#!/bin/sh
# Run by pkg(8) after the files have been removed.
/bin/pkill -f '/usr/local/opnsense/scripts/[s]ample/selfcheck' 2> /dev/null || true
rm -rf /usr/local/opnsense/scripts/sample/__pycache__ \\
    /var/db/os-sample
'''
POST = '''#!/bin/sh
echo post
'''
README = '''# Sample

It samples.

## Licence

BSD-2-Clause.
'''
CHECKS = '''name: checks
on:
  pull_request:
jobs:
  plugin:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
'''
ACTIONS = '''[apply]
command:/usr/local/opnsense/scripts/sample/apply.py
parameters:
type:script
message:applying the sample
'''


def plugin(tree):
    write(tree, 'selfcheck.json', json.dumps(SETTINGS, indent=1))
    write(tree, 'contract.json', json.dumps(CONTRACT, indent=1))
    write(tree, 'src/etc/inc/plugins.inc.d/sample.inc', HOOK)
    write(tree, 'src/opnsense/scripts/sample/selfcheck.py', SELFCHECK)
    write(tree, 'src/opnsense/scripts/sample/self-update.py', '#!/usr/local/bin/python3\n')
    write(tree, 'src/opnsense/service/conf/actions.d/actions_sample.conf', ACTIONS)
    write(tree, 'install/install.sh', INSTALL)
    write(tree, 'install/uninstall.sh', UNINSTALL)
    write(tree, 'pkg/post-install.sh', POST)
    write(tree, 'pkg/post-deinstall.sh', DEINSTALL)
    write(tree, 'README.md', README)
    write(tree, '.github/workflows/checks.yml', CHECKS)


WORK = tempfile.mkdtemp(prefix='selfcheck-kit-')
try:
    tree = os.path.join(WORK, 'os-sample')
    plugin(tree)
    r = gen(tree)
    ok(r.returncode == 0 and 'wrote src/opnsense/scripts/sample/selfcheck_core.py' in r.stdout, 'generate.py writes the kit\'s files')
    ok('"Sample rules"' in r.stdout and 'relies on in OPNsense changed' in r.stdout, 'and says the strings the catalogue needs')
    before = {p: read(tree, p) for p in ('install/install.sh', 'README.md', '.github/workflows/checks.yml')}
    r = gen(tree)
    ok(r.returncode == 0 and ': wrote ' not in r.stdout and ': changed ' not in r.stdout, 'a second run changes nothing')
    ok(gen('--check', tree).returncode == 0, '--check passes on what it wrote')

    # a removal takes the self-check's record: its folder, or the record by its name; a comment takes nothing
    whole = {path: read(tree, path) for path in ('install/uninstall.sh', 'pkg/post-deinstall.sh')}
    for path, text in whole.items():
        for change, left, what in (
                (lambda t: t.replace('/var/db/os-sample', '/var/db/os-other'), True, 'another folder removed'),
                (lambda t: t.replace('/var/db/os-sample', '/var/db/os-sample-old'), True, 'one whose name only begins with it'),
                (lambda t: t.replace('/var/db/os-sample', '') + '# rm -rf /var/db/os-sample\n', True, 'a comment'),
                (lambda t: t.replace('/var/db/os-sample', '') + 'ls /var/db/os-sample\n', True, 'the folder only named'),
                (lambda t: t.replace('/var/db/os-sample', '') + 'rm -f /var/db/os-sample/selfcheck.json /tmp/x\n', False, 'the record by its name'),
                (lambda t: t.replace('/var/db/os-sample', '/var/db/os-sample/'), False, 'the folder with a slash')):
            write(tree, path, change(text))
            r = gen('--check', tree)
            said = "%s: leaves the self-check's record behind: remove /var/db/os-sample/selfcheck.json there" % path in r.stdout
            ok((r.returncode, said) == ((1, True) if left else (0, False)), '%s, %s: %s' % (
                path, what, 'refused, and the record named' if left else 'taken'))
        write(tree, path, text)
    ok(gen('--check', tree).returncode == 0, 'both removals taking it again: passes')

    # the package's removal stops a self-check that waits, as uninstall.sh's block does: one way in either script
    path = 'pkg/post-deinstall.sh'
    stops = "/bin/pkill -f '/usr/local/opnsense/scripts/[s]ample/selfcheck' 2> /dev/null || true\n"
    said = '%s: does not stop a self-check that waits for pkg to end' % path
    for line, left, what in (
            ('', True, 'none stopped'),
            ('# ' + stops, True, 'a comment'),
            (stops.replace('[s]ample', '[o]ther'), True, "another plugin's"),
            (stops.replace('/selfcheck', '/collector'), True, 'another program of the plugin'),
            (stops.replace('pkill -f', 'pgrep -f'), True, 'one that only looks for it'),
            (stops.replace('/selfcheck', '/'), False, "all of the plugin's scripts"),
            (stops.replace("-f '", "-f \\\n    '"), False, 'over two lines')):
        write(tree, path, whole[path].replace(stops, line))
        r = gen('--check', tree)
        ok((r.returncode, said in r.stdout) == ((1, True) if left else (0, False)), "the package's removal, %s: %s" % (
            what, 'refused' if left else 'taken'))
    write(tree, 'pkg/pre-deinstall.sh', '#!/bin/sh\n' + stops)
    write(tree, path, whole[path].replace(stops, ''))
    ok(gen('--check', tree).returncode == 0, "stopped before the package's files go: taken")
    write(tree, path, whole[path])
    os.remove(os.path.join(tree, 'pkg/pre-deinstall.sh'))
    block = read(tree, 'install/uninstall.sh')
    ok("pkill -f '/usr/local/opnsense/scripts/[s]ample/selfcheck'" in block[block.index('selfcheck: begin'):block.index('selfcheck: end')],
       "uninstall.sh's generated block stops it")

    # what pkg keeps as <name>.pkgsave of the plugin's own files in cron.d and rc.syshook.d, where it would be run
    own = ['etc/cron.d/sample', 'etc/rc.syshook.d/early/05-sample']
    made = ['etc/cron.d/sample-selfcheck', 'etc/rc.syshook.d/start/50-sample-selfcheck', 'etc/rc.syshook.d/update/50-sample-selfcheck']
    scripts = ('install/install.sh', 'install/uninstall.sh', 'pkg/post-install.sh')

    def taken(path):
        text = read(tree, path)
        lines = text[text.index('selfcheck: begin'):text.index('selfcheck: end')].replace('\\\n', ' ').split('\n')
        return sorted(n[len('/usr/local/'):-len('.pkgsave')] for line in lines if line.startswith('rm -f ') for n in line.split() if n.endswith('.pkgsave'))
    ok([taken(p) for p in scripts] == [made] * 3, "the three scripts take away pkg's copies of the self-check's own cron and hook files")
    for name in own:
        write(tree, 'src/' + name, '#!/bin/sh\n')
    ok(gen('--check', tree).returncode == 1, 'a cron line and a hook of the plugin added: --check asks for the scripts again')
    gen(tree)
    ok([taken(p) for p in scripts] == [sorted(own + made)] * 3, 'and once written they take the copies of those too')
    fire = os.path.join(WORK, 'firewall')
    there = [n + end for n in own + made for end in ('', '.pkgsave')] + ['etc/cron.d/other.pkgsave', 'etc/rc.syshook.d/early/05-other.pkgsave']
    for name in there:
        write(fire, name, 'x')
    text = read(tree, 'pkg/post-install.sh').replace('/usr/local/', fire.replace(os.sep, '/') + '/')
    r = subprocess.run(['sh', '-c', text], capture_output=True, encoding='utf-8')
    left = sorted(os.path.relpath(os.path.join(d, f), fire).replace(os.sep, '/') for d, _dirs, names in os.walk(fire) for f in names)
    ok(r.returncode == 0 and left == sorted(own + made + ['etc/cron.d/other.pkgsave', 'etc/rc.syshook.d/early/05-other.pkgsave']),
       "run as pkg runs it: the plugin's files stay, its copies go, another's stay")
    for name in own:
        os.remove(os.path.join(tree, 'src', name))
    gen(tree)
    ok([taken(p) for p in scripts] == [made] * 3, 'and back')
    settings = read(tree, 'selfcheck.json')
    write(tree, 'selfcheck.json', json.dumps(dict(SETTINGS, state_dir='/var/db/sample'), indent=1))
    r = gen(tree)
    ok(r.returncode == 1 and r.stdout.count('remove /var/db/sample/selfcheck.json there') == 2,
       'a state_dir of its own: both removals held to that one, and the files written all the same')
    write(tree, 'selfcheck.json', settings)
    ok(gen(tree).returncode == 0, 'and back')

    headers = load('check_headers', os.path.join(ROOT, 'tools', 'check-headers.py'))
    kit = load('generate', GEN)
    ok(kit.ORIGIN == headers.ORIGIN_TEXT, "generate.py's origin lines are check-headers.py's, word for word")
    p = kit.paths(SETTINGS)
    for name in ('safemode', 'start', 'update', 'cron', 'status'):
        text = read(tree, p[name])
        ok(not headers.missing(text, origin=True) and 'Origin: os-sample (' in text,
           '%s: written from a template, it carries the origin lines, naming the plugin' % p[name])
    for name in ('core', 'probe', 'test'):
        ok(not headers.missing(read(tree, p[name]), origin=True), "%s: os-xgs-npu's file, with its origin lines" % p[name])

    install = read(tree, 'install/install.sh')
    ok(install.index('selfcheck: begin') < install.index('# What this install is') and
       install.index('cp -R') < install.index('selfcheck: begin'), 'install.sh: the block after the copy, before the self-update record')
    uninstall = read(tree, 'install/uninstall.sh')
    ok(uninstall.index('selfcheck: begin') < uninstall.index('rm -f /usr/local/etc/inc'), 'uninstall.sh: the block before its first rm')
    hook = read(tree, 'src/etc/inc/plugins.inc.d/sample.inc')
    ok(hook.index(' * The sample\'s rules.') < hook.index('function sample_selfcheck_off') < hook.index('function sample_firewall'),
       'the hook: its reader after the header, before its own functions')
    readme = read(tree, 'README.md')
    ok(readme.index('## Self-check') < readme.index('## Licence') and '| Sample rules |' in readme, 'the README: its section before the licence')
    ok('real traffic.' in readme and 'behaviour tests' not in readme, 'the README names no behaviour tests where the plugin has none')
    waits = re.search(r'^SHARED_WAIT = (\d+)', read(tree, p['core']), re.M)
    ok('waited half an hour' in readme and waits.group(1) == '1800', 'and says how long one look waits for that of another plugin')
    os.makedirs(os.path.join(tree, 'tests', 'behaviour'))
    gen(tree)
    ok('behaviour tests look at on a lab appliance before a release' in read(tree, 'README.md'), 'and names them where it has them')
    os.rmdir(os.path.join(tree, 'tests', 'behaviour'))
    gen(tree)
    ok(read(tree, 'README.md') == readme, 'and no longer once they are gone')
    checks = read(tree, '.github/workflows/checks.yml')
    ok(checks.rstrip().endswith('# selfcheck: end') and 'plugin-selfcheck.yml@main' in checks, 'checks.yml: the jobs at its end')
    actions = read(tree, 'src/opnsense/service/conf/actions.d/actions_sample.conf')
    ok(actions.startswith('[apply]') and '[selfcheck]' in actions, 'configd: the plugin\'s actions kept, [selfcheck] added')

    data = json.loads(read(tree, 'src/opnsense/scripts/sample/selfcheck_data.json'))
    got = {(e['section'], e['entry']): e['part'] for e in data['opnsense']}
    ok(got.get(('classes', 'OPNsense\\Firewall\\Plugin')) == 'rules' and
       got.get(('classes', 'OPNsense\\Firewall\\Plugin::registerFilterRule')) == 'rules', 'a class and its methods take the class\'s part')
    ok(got.get(('configd', 'filter reload')) == 'rules' and got.get(('classes', 'OPNsense\\Core\\Config'), 'x') is None,
       'an entry mapped takes its part, one not mapped none')
    ok(('files', '/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt') not in got, 'what is skipped is left out')
    skipped = kit.opnsense_entries(dict(SETTINGS, skip=['classes:OPNsense\\Firewall\\Plugin']), CONTRACT)
    ok(not any(e['section'] == 'classes' and e['entry'].startswith('OPNsense\\Firewall\\Plugin') for e in skipped),
       'a skipped class: its methods are left out too')
    ok(('runtime', '/var/run/sample.pid') in got and ('runtime', '/var/log/sample') not in got, 'runtime paths only where mapped')
    ok(not any(e['entry'].startswith('/usr/local/opnsense/scripts/xgs') for e in data['opnsense']), 'what the contract leaves unchecked is left out')
    ok(data['firewall']['constant'] == 'SAMPLE_SELFCHECK_RECORD' and data['firewall']['error'] == 'sample_selfcheck_error',
       'the dry run\'s names are the hook\'s')

    write(tree, 'src/opnsense/scripts/sample/selfcheck_core.py', read(tree, 'src/opnsense/scripts/sample/selfcheck_core.py') + '# by hand\n')
    r = gen('--check', tree)
    ok(r.returncode == 1 and 'selfcheck_core.py is not what' in r.stdout, 'a generated file changed by hand fails --check')
    write(tree, 'install/install.sh', install.replace('--after install --wait', '--after install'))
    r = gen('--check', tree)
    ok(r.returncode == 1 and 'install/install.sh' in r.stdout, 'a generated block changed by hand fails --check')
    gen(tree)
    ok(gen('--check', tree).returncode == 0 and read(tree, 'install/install.sh') == before['install/install.sh'],
       'a run puts them back, and the block once only')

    start_test(tree)

    reader = load('safemode', os.path.join(tree, p['safemode']))
    where = os.path.join(WORK, 'record.json')
    for text, off, held, late in (('{"off": {"rules": {"since": 1}}, "due": {}}', True, True, False),
                                  ('{"off": {"rules": {"since": 1}}, "due": {"rules": 1}}', True, True, True),
                                  ('{"off": {}, "due": {"rules": 1}}', False, True, True),
                                  ('{"off": {"other": {"since": 1}}, "due": {"other": 1}}', False, False, False),
                                  ('{"off": [], "due": []}', False, False, False),
                                  ('{"off": {"rules": 1}}', False, False, False),
                                  ('[]', False, False, False), ('{', False, False, False), (None, False, False, False)):
        if text is None:
            os.remove(where)
        else:
            write(WORK, 'record.json', text)
        ok((reader.off('rules', where) is not None, reader.held('rules', where), reader.late('rules', where)) == (off, held, late),
           'safemode.py with the record %s: off %s, held %s, its switch still to be done %s' % (text, off, held, late))

    # a part that only warns: the same plugin, its part marked so
    def part(**more):
        return dict(SETTINGS['parts']['rules'], **more)

    warns = os.path.join(WORK, 'os-warns')
    plugin(warns)
    gen(warns)
    had = read(warns, 'src/etc/inc/plugins.inc.d/sample.inc')
    write(warns, 'selfcheck.json', json.dumps(dict(SETTINGS, parts={'rules': part(warn=True, off='Nothing.')}), indent=1))
    write(warns, 'src/etc/inc/plugins.inc.d/sample.inc', had.replace(
        "    if (sample_selfcheck_off('rules')) {\n        return $fw;\n    }\n", ''))
    r = gen('--check', warns)
    ok(r.returncode == 1 and 'safemode.py is not what' in r.stdout and 'sample.inc is not what' in r.stdout,
       'a part marked "warn": --check finds the reader of the safe mode that is there no more')
    r = gen(warns)
    ok(r.returncode == 0 and 'removed src/opnsense/scripts/sample/safemode.py' in r.stdout and
       'Nothing was switched off' in r.stdout and 'Switched off until' not in r.stdout,
       'a run takes it out, and says the strings of a warning alone')
    ok(read(warns, 'src/etc/inc/plugins.inc.d/sample.inc') == HOOK.replace(
        "    if (sample_selfcheck_off('rules')) {\n        return $fw;\n    }\n", ''), 'the hook is as it was before the kit')
    data = json.loads(read(warns, 'src/opnsense/scripts/sample/selfcheck_data.json'))
    ok(data['warn'] == ['rules'] and not any('safemode' in path for path in data['own']) and 'firewall' in data,
       'the data says which part only warns, and still has the dry run of its rules')
    texts = {name: read(warns, p[name]) for name in ('start', 'cron', 'status', 'actions')}
    texts.update({name: read(warns, name) for name in ('README.md', 'install/install.sh', '.github/workflows/checks.yml')})
    ok(not any(re.search(r'safe mode|switched off - or back|a part (is )?switched off|holds again', text) for text in texts.values()),
       'none of its texts speaks of a part switched off or of a safe mode: %s' % ', '.join(
           name for name in texts if re.search(r'safe mode|switched off - or back|a part (is )?switched off|holds again', texts[name])))
    ok('nothing is switched off' in texts['README.md'] and '| Part | Where a check of it fails |' in texts['README.md'],
       'its README says that nothing is')
    for name in ('start', 'cron', 'status'):
        ok(not headers.missing(texts[name], origin=True), '%s: with its origin lines' % p[name])
    ok(gen('--check', warns).returncode == 0, '--check passes on it')
    both = os.path.join(WORK, 'os-both')
    plugin(both)
    # and an installer that lays its files down by a script beside it, as the family's do
    write(both, 'install/install.sh', INSTALL.replace(
        'cp -R "${HERE}/src/" /usr/local/', 'sh "${HERE}/install/copy-files.sh" "${HERE}/src" /usr/local/ os-sample'))
    write(both, 'selfcheck.json', json.dumps(dict(SETTINGS, parts={
        'rules': part(), 'watch': part(warn=True, name='the watch', label='Watch', off='Nothing is switched off.')}), indent=1))
    r = gen(both)
    ok(r.returncode == 0 and 'Nothing was switched off' in r.stdout and 'Switched off until' in r.stdout and
       'sample_selfcheck_off' in read(both, 'src/etc/inc/plugins.inc.d/sample.inc') and
       'only warns' in read(both, 'README.md'), 'a plugin with both kinds has the texts and the reader of both')
    for tree in (warns, both):
        start_test(tree)

    for bad, why in (({'contract': {'configd:filter reload': 'nopart'}}, 'not a part'),
                     ({'parts': {'rules': part(warn='yes')}}, 'warn is true or false'),
                     ({'parts': {}}, 'no parts'),
                     ({'firewall': {'part': 'nopart', 'marker': 'x', 'function': 'f'}}, 'is not a part')):
        broken = os.path.join(WORK, 'broken')
        shutil.rmtree(broken, ignore_errors=True)
        plugin(broken)
        settings = dict(SETTINGS, **bad)
        write(broken, 'selfcheck.json', json.dumps(settings))
        r = gen(broken)
        ok(r.returncode == 1 and why in r.stdout, 'refused: %s' % why)
    end_tests()
finally:
    for _name, _said, run in TESTS:
        run.kill()
        run.wait()
    shutil.rmtree(WORK, ignore_errors=True)

print('%d failed' % len(FAILED) if FAILED else 'all passed')
sys.exit(1 if FAILED else 0)
