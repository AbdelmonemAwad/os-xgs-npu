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
"""tools/contract-scan.py and tools/contract-check.py against made-up OPNsense trees and a made-up plugin,
in a temporary directory: the scan finds what the plugin relies on and leaves out what is its own; the
check passes against the trees it was written against, and against trees with one thing taken away it
fails, naming the plugin, the section and the entry - a class, a method, a configd action, a hook, a
column, a model's element, a template's target. With PHP installed, the lint stops at a syntax error and
at an override whose signature no longer matches the method it overrides.

    python3 tools/test-contract-check.py"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(here, path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


scan = module('contract_scan', 'contract-scan.py')
cc = module('contract_check', 'contract-check.py')
import opnsense_trees as ot                                               # noqa: E402

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def write(root, path, text):
    full = os.path.join(root, *path.split('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


CORE = {
    'src/opnsense/mvc/app/controllers/OPNsense/Base/ApiControllerBase.php':
        '<?php\nnamespace OPNsense\\Base;\nclass ApiControllerBase\n{\n'
        '    public function sessionClose()\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/controllers/OPNsense/Base/ApiMutableModelControllerBase.php':
        '<?php\nnamespace OPNsense\\Base;\nabstract class ApiMutableModelControllerBase extends ApiControllerBase\n{\n'
        '    public function getBase($key_name, $path, $uuid = null)\n    {\n    }\n'
        '    public function setBase($post_field, $path, $uuid, $overlay = null)\n    {\n    }\n'
        '    protected function setActionHook()\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/models/OPNsense/Base/BaseModel.php':
        '<?php\nnamespace OPNsense\\Base;\nabstract class BaseModel\n{\n'
        '    public function serializeToConfig()\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/models/OPNsense/Base/FieldTypes/OptionField.php':
        '<?php\nnamespace OPNsense\\Base\\FieldTypes;\nclass OptionField\n{\n}\n',
    'src/opnsense/mvc/app/library/OPNsense/Core/Config.php':
        '<?php\nnamespace OPNsense\\Core;\nclass Config\n{\n'
        '    public static function getInstance()\n    {\n    }\n    public function save()\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/library/OPNsense/Core/Backend.php':
        '<?php\nnamespace OPNsense\\Core;\nclass Backend\n{\n'
        '    public function configdRun($event)\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/library/OPNsense/Firewall/Plugin.php':
        '<?php\nnamespace OPNsense\\Firewall;\nclass Plugin\n{\n'
        '    public function registerFilterRule($prio, $conf)\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/controllers/OPNsense/CaptivePortal/Api/SessionController.php':
        '<?php\nnamespace OPNsense\\CaptivePortal\\Api;\nuse OPNsense\\Base\\ApiControllerBase;\n'
        'class SessionController extends ApiControllerBase\n{\n'
        '    public function listAction()\n    {\n    }\n    public function killSessionAction()\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/models/OPNsense/CaptivePortal/CaptivePortal.xml':
        '<model>\n  <mount>//OPNsense/captiveportal</mount>\n  <items>\n    <zones>\n      <zone type="ArrayField">\n'
        '        <enabled type="BooleanField"/>\n      </zone>\n    </zones>\n  </items>\n</model>\n',
    'src/opnsense/mvc/app/views/layout_partials/base_form.volt': '<form></form>\n',
    'src/etc/inc/plugins.inc':
        "<?php\nfunction plugins_firewall($fw)\n{\n    $func = sprintf('%s_firewall', $name);\n}\n"
        "function plugins_configure($hook)\n{\n    $func = sprintf('%s_configure', $name);\n}\n"
        "plugins_configure('bootup');\n",
    'src/etc/inc/util.inc': '<?php\nfunction mwexecf($format, $args = [])\n{\n}\n',
    'src/opnsense/service/conf/actions.d/actions_filter.conf':
        '[reload]\ncommand:/usr/local/etc/rc.filter_configure\nparameters: %s\ntype:script\n\n'
        '[list.osfp]\ncommand:/usr/local/opnsense/scripts/filter/list_osfp.py\ntype:script_output\n',
    'src/opnsense/service/conf/actions.d/actions_template.conf':
        '[reload]\ncommand:/usr/local/opnsense/service/configd_ctl.py template reload\nparameters:%s\ntype:script\n',
    'src/opnsense/service/templates/OPNsense/IDS/+TARGETS': 'suricata.yaml:/usr/local/etc/suricata/suricata.yaml\n',
    'src/opnsense/service/templates/OPNsense/IDS/suricata.yaml': 'default-log-dir: /var/log/suricata/\n',
    'src/opnsense/www/js/opnsense.js': 'function ajaxCall(url, data, callback)\n{\n}\n$.fn.UIBootgrid = function () {};\n',
    'src/opnsense/scripts/captiveportal/sql/init.sql':
        '-- clients\ncreate table if not exists cp_clients (\n      zoneid int\n,     sessionid varchar\n'
        ',     username varchar\n,     deleted integer default (0)\n,     primary key (zoneid, sessionid)\n);\n',
    'src/opnsense/scripts/captiveportal/lib/db.py': 'cur.execute("ALTER TABLE cp_clients ADD COLUMN ip_address VARCHAR")\n',
    'src/opnsense/scripts/suricata/queryAlertLog.py': "EVE = '/var/log/suricata/eve.json'\n",
}
PLUGINS = {
    'net/demo/src/opnsense/service/conf/actions.d/actions_demo.conf': '[status]\ncommand:/bin/true\ntype:script\n',
}
PLUGIN = {
    'Makefile': 'PLUGIN_NAME=\t\tquota\nPLUGIN_VERSION=\t\t1.0.0\n',
    'src/opnsense/mvc/app/controllers/OPNsense/Quota/Api/SettingsController.php':
        '<?php\nnamespace OPNsense\\Quota\\Api;\n\nuse OPNsense\\Base\\ApiMutableModelControllerBase;\n'
        'use OPNsense\\Core\\Config;\nuse OPNsense\\Core\\Backend;\n\n'
        'class SettingsController extends ApiMutableModelControllerBase\n{\n'
        '    protected function setActionHook()\n    {\n    }\n'
        '    public function setAction()\n    {\n        $out = $this->setBase(\'quota\', \'general\', null);\n'
        '        $this->own();\n        Config::getInstance()->save();\n'
        '        (new Backend())->configdRun(\'filter reload skip_alias\');\n'
        '        (new Backend())->configdRun(\'quota status\');\n'
        '        // configdRun(\'commented out\');\n        return $out;\n    }\n'
        '    private function own()\n    {\n    }\n}\n',
    'src/opnsense/mvc/app/models/OPNsense/Quota/Quota.xml':
        '<model>\n  <mount>//OPNsense/quota</mount>\n  <items>\n    <mode type="OptionField"/>\n'
        '    <who type=".\\WhoField"/>\n  </items>\n</model>\n',
    'src/opnsense/mvc/app/models/OPNsense/Quota/Quota.php':
        '<?php\nnamespace OPNsense\\Quota;\nuse OPNsense\\Base\\BaseModel;\nclass Quota extends BaseModel\n{\n}\n',
    'src/opnsense/service/conf/actions.d/actions_quota.conf':
        '[status]\ncommand:/usr/local/opnsense/scripts/quota/portal.py\ntype:script\n',
    'src/etc/inc/plugins.inc.d/quota.inc':
        "<?php\nfunction quota_firewall($fw)\n{\n    $fw->registerFilterRule(1, []);\n"
        "    mwexecf('/sbin/pfctl -k %s', ['x']);\n    quota_rows([]);\n"
        "    $zones = $config['OPNsense']['captiveportal']['zones']['zone'] ?? [];\n}\n"
        "function quota_configure()\n{\n    return ['bootup' => ['quota_start']];\n}\n"
        "function quota_rows($x)\n{\n    return $x;\n}\n",
    'src/opnsense/scripts/quota/portal.py':
        "DB = '/var/captiveportal/captiveportal.sqlite'\nRULES = '/usr/local/etc/suricata/suricata.yaml'\n"
        "STATE = '/var/db/os-quota/state.json'\nOTHER = '/usr/local/share/elsewhere/thing'\n"
        "rows = c.execute('select zoneid, sessionid, username '\n"
        "                 'from cp_clients where deleted = 0')\n"
        "subprocess.run([CONFIGCTL, 'template', 'reload', 'OPNsense/IDS'])\n",
    'src/opnsense/mvc/app/views/OPNsense/Quota/index.volt':
        '{{ partial("layout_partials/base_form", [\'fields\': f]) }}\n<script>\nfunction mine() {}\n'
        "ajaxCall('/api/captiveportal/session/kill_session', {}, mine);\nmine();\n"
        "ajaxCall('/api/quota/settings/get', {});\n</script>\n",
    'install/install.sh':
        '#!/bin/sh\n# configctl never_this\n[ -x /usr/local/sbin/configctl ] && configctl filter reload > /dev/null\n'
        'configctl quota status\n',
}


def build(root, files):
    for path, text in files.items():
        write(root, path, text)
    return root


def quiet(fn, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        status = fn(*args)
    return status, out.getvalue()


with tempfile.TemporaryDirectory() as d:
    core, plugins, plugin = (build(os.path.join(d, n), f) for n, f in
                             (('core', CORE), ('plugins', PLUGINS), ('os-quota', PLUGIN)))
    trees = ot.Trees(core, plugins, '0.1')

    # the trees, read
    check('an installed path, a directory, and what no tree has',
          (trees.has('/usr/local/etc/inc/util.inc'), trees.has('/usr/local/etc/inc'), trees.has('/usr/local/nothing')),
          (True, True, False))
    check('configd reads its type, then its words as far as an action, the rest parameters',
          (trees.action('filter reload skip_alias'), trees.action('filter list osfp'), trees.action('filter list')[0],
           trees.action('demo status'), trees.action('nosuch x')[0]),
          ((True, 'filter reload'), (True, 'filter list osfp'), False, (True, 'demo status'), False))
    check('a method of the class or of what it extends', (
        trees.has_method('OPNsense\\Base\\ApiMutableModelControllerBase', 'sessionclose'),
        trees.has_method('OPNsense\\Base\\ApiMutableModelControllerBase', 'nothing')), (True, False))
    check('the API: case and underscores as the router reads them',
          (trees.api('captiveportal', 'session', 'kill_session'), trees.api('captiveportal', 'session', 'gone')[0],
           trees.api('firewall', 'alias')[0]),
          ((True, ''), False, False))
    check('a model path: its mount, then its elements',
          (trees.config('OPNsense/captiveportal/zones/zone/enabled'), trees.config('OPNsense/captiveportal/zones/x')[0],
           trees.config('OPNsense/nothing/x')[0]), ((True, ''), False, False))
    check("the portal's columns: the schema's and the ones its code adds", sorted(trees.captive['cp_clients']),
          ['deleted', 'ip_address', 'sessionid', 'username', 'zoneid'])
    check('hooks, events, templates, a template target, the JavaScript',
          (sorted(trees.hooks), sorted(trees.events), sorted(trees.templates), trees.written('/usr/local/etc/suricata'),
           sorted(trees.javascript)),
          (['configure', 'firewall'], ['bootup'], ['OPNsense/IDS'], 'OPNsense/IDS', ['UIBootgrid', 'ajaxCall']))

    # the scan
    contract = scan.Contract(scan.Plugin(plugin), trees).run().json()
    check('the plugin is named from its Makefile', contract['plugin'], 'os-quota')
    check("classes: what it uses, a method sent to the class it extends, an override, a model's field type",
          contract['classes'],
          {'OPNsense\\Base\\ApiMutableModelControllerBase': ['setActionHook', 'setBase'],
           'OPNsense\\Base\\BaseModel': [], 'OPNsense\\Base\\FieldTypes\\OptionField': [],
           'OPNsense\\Core\\Backend': ['configdRun'], 'OPNsense\\Core\\Config': ['getInstance', 'save'],
           'OPNsense\\Firewall\\Plugin': ['registerFilterRule']})
    check("functions: OPNsense's, not its own, not PHP's", contract['functions'], ['mwexecf'])
    check('configd: its calls, never its own type nor a comment', contract['configd'],
          ['filter reload', 'filter reload skip_alias', 'template reload OPNsense/IDS'])
    check('templates, hooks, events', (contract['templates'], contract['hooks'], contract['events']),
          (['OPNsense/IDS'], ['configure', 'firewall'], ['bootup']))
    check("the page's partial, and the paths the trees install or write",
          (contract['files'], contract['runtime']),
          (['/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt', '/usr/local/sbin/configctl'
            ][:1], ['/usr/local/etc/suricata/suricata.yaml']))
    check("the JavaScript and the API of another module, not its own",
          (contract['javascript'], contract['api']), (['ajaxCall'], ['captiveportal/session/kill_session']))
    check("the portal's database, from a statement in two literals", contract['captiveportal'],
          {'cp_clients': ['deleted', 'sessionid', 'username', 'zoneid']})
    check("config.xml through a model of OPNsense's, not its own", contract['config'],
          ['OPNsense/captiveportal/zones/zone'])
    check("unchecked: a path no tree has; its own state left out",
          (sorted(contract['unchecked']), '/var/db/os-quota/state.json' in json.dumps(contract)),
          (['/usr/local/sbin/configctl', '/usr/local/share/elsewhere/thing', '/var/captiveportal/captiveportal.sqlite'],
           False))
    unscanned = scan.Contract(scan.Plugin(plugin), ot.Trees()).run().json()
    check("without the trees: paths unchecked but a page's partial, no functions guessed, classes kept",
          (unscanned['files'], unscanned['functions'], 'OPNsense\\Core\\Config' in unscanned['classes'],
           unscanned['unchecked'].get('/usr/local/etc/suricata/suricata.yaml')),
          (['/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt'], [], True,
           'not sorted: scanned without the trees'))

    # the check
    write(plugin, 'contract.json', json.dumps(contract, indent=2))
    got, count = cc.check(contract, trees)
    check('the trees it was written against hold every entry', ([str(f) for f in got], count > 20), ([], True))

    def without(changes, what=None):
        """the check's failures against a copy of the core tree with files changed or taken away"""
        other = os.path.join(d, 'core-changed')
        shutil.rmtree(other, ignore_errors=True)
        shutil.copytree(core, other)
        for path, text in changes.items():
            if text is None:
                os.remove(os.path.join(other, *path.split('/')))
            else:
                write(other, path, text)
        return [str(f) for f in cc.check(what or contract, ot.Trees(other, plugins, '0.2'))[0]]

    check('a class taken away: the plugin, the section and the class named',
          without({'src/opnsense/mvc/app/library/OPNsense/Core/Config.php': None}),
          ['FAIL os-quota classes OPNsense\\Core\\Config: no such class in OPNsense 0.2'])
    check('a method taken away',
          without({'src/opnsense/mvc/app/library/OPNsense/Core/Config.php':
                   '<?php\nnamespace OPNsense\\Core;\nclass Config\n{\n    public static function getInstance()\n'
                   '    {\n    }\n}\n'}),
          ['FAIL os-quota classes OPNsense\\Core\\Config::save: no such method in the class, the classes it extends '
           'or the interfaces it implements, in OPNsense 0.2'])
    check("an action, a hook, an event gone",
          without({'src/opnsense/service/conf/actions.d/actions_filter.conf': '[sync]\ncommand:/bin/true\n',
                   'src/etc/inc/plugins.inc': "<?php\n$func = sprintf('%s_configure', $name);\n"}),
          ['FAIL os-quota hooks firewall: plugins.inc of OPNsense 0.2 calls no plugin\'s firewall hook',
           'FAIL os-quota events bootup: nothing in OPNsense 0.2 runs the configure hooks for bootup',
           'FAIL os-quota configd filter reload: no configd action filter reload in OPNsense 0.2',
           'FAIL os-quota configd filter reload skip_alias: no configd action filter reload in OPNsense 0.2'])
    check("a column, a model's element, a template's target, a partial, a function, an API action",
          without({'src/opnsense/scripts/captiveportal/lib/db.py': '',
                   'src/opnsense/scripts/captiveportal/sql/init.sql': 'create table cp_clients (zoneid int, sessionid '
                                                                       'varchar, username varchar);\n',
                   'src/opnsense/mvc/app/models/OPNsense/CaptivePortal/CaptivePortal.xml':
                       '<model><mount>//OPNsense/captiveportal</mount><items><zone/></items></model>\n',
                   'src/opnsense/service/templates/OPNsense/IDS/+TARGETS': 'other.yaml:/usr/local/etc/other.yaml\n',
                   'src/opnsense/mvc/app/views/layout_partials/base_form.volt': None,
                   'src/etc/inc/util.inc': '<?php\n',
                   'src/opnsense/mvc/app/controllers/OPNsense/CaptivePortal/Api/SessionController.php':
                       '<?php\nnamespace OPNsense\\CaptivePortal\\Api;\nclass SessionController\n{\n}\n'}),
          ['FAIL os-quota files /usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt: not in OPNsense 0.2',
           'FAIL os-quota runtime /usr/local/etc/suricata/suricata.yaml: no template of OPNsense 0.2 writes it and '
           'none of its code names it',
           'FAIL os-quota functions mwexecf: no such function in OPNsense 0.2',
           'FAIL os-quota api captiveportal/session/kill_session: the controller '
           'OPNsense\\CaptivePortal\\Api\\SessionController has no action kill_session in OPNsense 0.2',
           'FAIL os-quota captiveportal cp_clients.deleted: no such column in OPNsense 0.2',
           'FAIL os-quota config OPNsense/captiveportal/zones/zone: the model mounted at OPNsense/captiveportal has '
           'no zones in OPNsense 0.2'])
    check('a file moved: where one of its name is now',
          without({'src/opnsense/mvc/app/views/layout_partials/base_form.volt': None,
                   'src/opnsense/mvc/app/views/partials/base_form.volt': '<form></form>\n'},
                  {'contract': 1, 'plugin': 'os-quota',
                   'files': ['/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt']}),
          ['FAIL os-quota files /usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt: not in OPNsense 0.2 '
           '(a file of that name is at /usr/local/opnsense/mvc/app/views/partials/base_form.volt)'])
    check('texts: what a file of the trees still says, word for word',
          ([str(f) for f in cc.check({'contract': 1, 'plugin': 'os-x', 'texts': {
              '/usr/local/opnsense/scripts/suricata/queryAlertLog.py': ["EVE = '/var/log/suricata/eve.json'"]}}, trees)[0]],
           without({'src/opnsense/scripts/suricata/queryAlertLog.py': "EVE = '/var/log/eve.json'\n"},
                   {'contract': 1, 'plugin': 'os-x', 'texts': {
                       '/usr/local/opnsense/scripts/suricata/queryAlertLog.py': ["EVE = '/var/log/suricata/eve.json'"],
                       '/usr/local/opnsense/scripts/suricata/gone.py': ['x']}})),
          ([], ["FAIL os-x texts /usr/local/opnsense/scripts/suricata/queryAlertLog.py: EVE = "
                "'/var/log/suricata/eve.json': no longer said there in OPNsense 0.2",
                'FAIL os-x texts /usr/local/opnsense/scripts/suricata/gone.py: not a file in OPNsense 0.2']))
    many = [cc.Failure('os-x', 'classes', 'C%d' % i, 'no such class') for i in range(8)]
    text = cc.markdown([('os-x', many, 9, False)], 'OPNsense 0.2')
    check("markdown: a plugin's first five failures, and how many more",
          (text.count('  - classes'), "  - and 3 more, in the run's log" in text), (5, True))
    check('a section the format does not have, a list that is not one, another format',
          ([str(f) for f in cc.check({'contract': 1, 'plugin': 'os-x', 'classez': {}, 'files': 'x'}, trees)[0]],
           [str(f) for f in cc.check({'contract': 2, 'plugin': 'os-x'}, trees)[0]]),
          (['FAIL os-x classez : not a section of the contract format', 'FAIL os-x files : not a list of strings'],
           ['FAIL os-x contract 2: a format this does not read (it reads 1)']))

    # main(): the exit status, the issue's lines, a plugin with no contract yet
    empty = os.path.join(d, 'os-empty')
    os.makedirs(empty)
    md = os.path.join(d, 'out.md')
    status, out = quiet(cc.main, ['--core', core, '--plugins', plugins, '--release', '0.1', '--allow-absent',
                                  '--markdown', md, os.path.join(plugin, 'contract.json'), empty])
    with open(md, encoding='utf-8') as f:
        text = f.read()
    check('main: all held is 0, a tree without contract.json allowed and said',
          (status, text.splitlines()[0], '- **os-empty**: no `contract.json` on its main yet' in text,
           out.strip().splitlines()[-1]),
          (0, '1 of 2 plugins hold against OPNsense 0.1.', True, '2 plugin(s) against OPNsense 0.1: 0 failure(s)'))
    os.remove(os.path.join(core, 'src', 'opnsense', 'mvc', 'app', 'library', 'OPNsense', 'Core', 'Backend.php'))
    status, out = quiet(cc.main, ['--core', core, '--plugins', plugins, '--release', '0.3', '--markdown', md, plugin])
    with open(md, encoding='utf-8') as f:
        text = f.read()
    check('main: a failure is 1, printed and in the issue\'s lines',
          (status, 'FAIL os-quota classes OPNsense\\Core\\Backend: no such class in OPNsense 0.3' in out,
           '  - classes `OPNsense\\Core\\Backend`: no such class in OPNsense 0.3' in text),
          (1, True, True))
    broken = os.path.join(d, 'os-broken')
    write(broken, 'contract.json', '{"contract": 1,')
    status, out = quiet(cc.main, ['--core', core, '--plugins', plugins, empty, broken])
    check('main: without --allow-absent a missing contract.json fails, as one that is not JSON, each by name',
          (status, [line.split(': Expecting')[0] for line in out.splitlines() if line.startswith('FAIL')]),
          (1, ['FAIL os-empty contract.json : not there', 'FAIL os-broken contract.json : not JSON']))
    write(core, 'src/opnsense/mvc/app/library/OPNsense/Core/Backend.php',
          CORE['src/opnsense/mvc/app/library/OPNsense/Core/Backend.php'])

    # upstream.yml's step, run as the workflow runs it, with git's clones stood in for by the trees above:
    # a plugin that holds, one with no contract yet, one whose repository could not be read; then a
    # release that took a class away - a line in the issue, and still no failed step
    def upstream_step(core_tree, family=False):
        with open(os.path.join(here, '..', '.github', 'workflows', 'upstream.yml'), encoding='utf-8') as f:
            lines = f.read().split('\n')
        at = lines.index('      - name: Read every plugin against the new release')
        at = next(i for i in range(at, len(lines)) if lines[i].strip() == 'run: |')
        step = []
        for line in lines[at + 1:]:
            if line.strip() and not line.startswith(' ' * 10):
                break
            step.append(line[10:])
        work = os.path.join(d, 'upstream-step')
        shutil.rmtree(work, ignore_errors=True)
        for sub in ('tools', 'bin', 'temp', 'src/opnsense/scripts/xgs'):
            os.makedirs(os.path.join(work, sub))
        for tool in ('upstream-issue.py', 'contract-check.py', 'opnsense_trees.py'):
            shutil.copyfile(os.path.join(here, tool), os.path.join(work, 'tools', tool))
        write(work, 'src/opnsense/scripts/xgs/plugins.py', "PLUGINS = [\n    ('os-quota', '/a', 'b'),\n"
                                                         "    ('os-empty', '/c', 'd'),\n    ('os-gone', '/e', 'f'),\n]\n")
        # this repository's own contract, read with the plugins'
        write(work, 'contract.json', json.dumps({'contract': 1, 'plugin': 'os-xgs-npu', 'files': [
            '/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt']}))
        if family:
            write(work, 'family.json', json.dumps({'repositories': [{'name': 'os-quota', 'kind': 'plugin'}]}))
        sources = {'opnsense/core.git': core_tree, 'opnsense/plugins.git': plugins,
                   'AbdelmonemAwad/os-quota.git': plugin, 'AbdelmonemAwad/os-empty.git': empty}
        stand_in = ''.join('  *%s) cp -R "%s" "$dest" ;;\n' % (k, v.replace('\\', '/')) for k, v in sources.items())
        with open(os.path.join(work, 'bin', 'git'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('#!/bin/sh\nfor a; do url="$dest"; dest="$a"; done\ncase "$url" in\n%s'
                    '  *) echo "fatal: repository not found" >&2; exit 128 ;;\nesac\n' % stand_in)
        with open(os.path.join(work, 'bin', 'python3'), 'w', encoding='utf-8', newline='\n') as f:
            # a Python on Windows ends its lines with a carriage return, which no runner's does
            f.write('#!/bin/bash\n"%s" "$@" | tr -d \'\\r\'\nexit ${PIPESTATUS[0]}\n'
                    % sys.executable.replace('\\', '/'))
        for n in ('git', 'python3'):
            os.chmod(os.path.join(work, 'bin', n), 0o755)
        with open(os.path.join(work, 'step.sh'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(step) + '\n')
        env = dict(os.environ, LATEST='0.4', RUNNER_TEMP=os.path.join(work, 'temp'), GITHUB_REPOSITORY_OWNER='AbdelmonemAwad')
        env['PATH'] = os.path.join(work, 'bin') + os.pathsep + env['PATH']
        r = subprocess.run(['bash', '--noprofile', '--norc', '-eo', 'pipefail', 'step.sh'], cwd=work, env=env,
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        with open(os.path.join(work, 'contracts.md'), encoding='utf-8') as f:
            return r.returncode, f.read(), r.stdout + r.stderr

    # the step asks for the lint, and PHP is what it reads with: without PHP it is the check's own failure
    which = shutil.which
    shutil.which = lambda name, *a, **k: None if name == 'php' else which(name, *a, **k)
    try:
        status, out = quiet(cc.main, ['--core', core, '--plugins', plugins, '--lint', plugin])
    finally:
        shutil.which = which
    check('main: --lint where no php is installed is the check\'s failure, not a pass', status, 2)

    if shutil.which('bash') and shutil.which('php'):
        status, text, log = upstream_step(core)
        check("upstream.yml's step: each plugin a line, this repository's too, the unread one said, the step passed",
              (status, text.splitlines()[0], '- **os-quota**: holds' in text, '- **os-empty**: no `contract.json`' in text,
               '- **os-xgs-npu**: holds - 1 entries.' in text, text.strip().splitlines()[-1]),
              (0, '2 of 3 plugins hold against OPNsense 0.4.', True, True, True,
               '- **os-gone**: its repository could not be read this time.'))
        gone = os.path.join(d, 'core-gone')
        shutil.copytree(core, gone)
        os.remove(os.path.join(gone, 'src', 'opnsense', 'mvc', 'app', 'library', 'OPNsense', 'Core', 'Config.php'))
        status, text, log = upstream_step(gone)
        check("... a class gone: named in the issue's line, and the step still passed",
              (status, '  - classes `OPNsense\\Core\\Config`: no such class in OPNsense 0.4' in text), (0, True))
        status, text, log = upstream_step(core, family=True)
        check("... the plugins family.json lists, where there is one, and plugins.py's where not",
              (status, text.splitlines()[0], 'os-empty' in text, 'os-gone' in text), (0, '2 of 2 plugins hold against '
                                                                                         'OPNsense 0.4.', False, False))
    else:
        print('skip the upstream step: bash or php is not installed here')

    # the lint, where PHP is installed (the runners have it)
    php = shutil.which('php')
    if php:
        check('lint: the plugin as it is loads against the trees', [str(f) for f in cc.lint('os-quota', plugin, trees,
                                                                                          [], php)], [])
        write(plugin, 'src/opnsense/scripts/quota/broken.php', '<?php\nfunction (\n')
        write(plugin, 'src/opnsense/mvc/app/controllers/OPNsense/Quota/Api/BadController.php',
              '<?php\nnamespace OPNsense\\Quota\\Api;\nuse OPNsense\\Base\\ApiMutableModelControllerBase;\n'
              'class BadController extends ApiMutableModelControllerBase\n{\n'
              '    public function setBase($a, $b, $c, $d, $e, $f)\n    {\n    }\n}\n')
        got = cc.lint('os-quota', plugin, ot.Trees(core, plugins, '0.1'), [], php)
        check('lint: a syntax error, and an override no longer compatible, each named',
              [(f.section, f.entry, 'must be compatible' in f.why or 'parse error' in f.why.lower()) for f in got],
              [('php -l', 'src/opnsense/scripts/quota/broken.php', True),
               ('php load', 'OPNsense\\Quota\\Api\\BadController', True)])
    else:
        print('skip the lint: php is not installed here')

print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
