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
"""Whether OPNsense at a release still holds what each plugin relies on: its contract.json, entry by entry.

    contract-check.py --core <opnsense/core> --plugins <opnsense/plugins> [--release 26.7.10]
                      [--lint] [--allow-absent] [--markdown out.md] <contract.json or plugin tree>...

The trees are github.com/opnsense/core and github.com/opnsense/plugins at the release's tag. Each failure
is printed as `FAIL <plugin> <section> <entry>: <why>`, and the exit status is 1 when there is one, 0
when every entry holds, and 2 when the check itself could not run: no tree read, or --lint asked for
where no php is installed. --lint also has PHP read the plugin's files: php -l on every .php and .inc,
and each class of its opnsense/mvc/app loaded with the trees' classes - an override whose signature no
longer matches the method it overrides, a method the class it extends made abstract, or one an interface
it implements added, stops PHP there. The plugin's files are the contract's directory: contract.json is
at the root of the plugin's repository. --markdown writes a line a plugin for the issue upstream.yml
raises, with the first five failures of each; --allow-absent counts a plugin tree with no contract.json
as a line of its own there, not a failure.

THE FORMAT, contract.json at a plugin repository's root - every section a list or an object, any of them
left out or empty (tools/contract-scan.py writes a first one from the plugin's source):

    contract       1
    plugin         the plugin's name, os-quota
    scanned        the release it was written against; not checked
    files          paths OPNsense's trees install under /usr/local: a script, a page's partial
                   (/usr/local/opnsense/mvc/app/views/layout_partials/base_form.volt), a PHP include
    runtime        paths OPNsense writes at run time - a template's target, or a path its code names:
                   Suricata's (/usr/local/etc/suricata/rules), ipfw's, the logs, the portal's database
    classes        {class: [method, ...]}: the classes it uses, extends or implements, with the methods
                   it calls on them or declares over theirs; a method may be the class's own or that of
                   a class it extends or an interface it implements
    functions      global PHP functions of OPNsense's (legacy_interfaces_get, mwexecf ...)
    hooks          the plugin hooks plugins.inc calls, which its plugins.inc.d file declares (services,
                   firewall, configure ...)
    events         the names its configure hook registers, which OPNsense runs (bootup, newwanip ...)
    runs           the names its run hook gives, which OPNsense asks for (static_mapping ...)
    configd        the configd commands it runs, parameters and all: filter reload skip_alias holds when
                   configd has the action filter reload, as configd itself would read it
    templates      configd templates of OPNsense's it reloads (OPNsense/IDS, OPNsense/IPFW)
    javascript     functions, jQuery plugins and classes of OPNsense's opnsense*.js its pages call
    api            module/controller[/action] of OPNsense's API it calls (firewall/alias/reconfigure)
    captiveportal  {table: [column, ...]} of the captive portal's database (cp_clients ...)
    config         paths into config.xml a model of OPNsense's declares (OPNsense/captiveportal/zones/zone)
    texts          {path: [text, ...]}: a file the trees install, and what it must still say word for word -
                   for what no other section reads: a Python class the plugin extends, how its handlers
                   are found (class BaseBlocklistHandler, def get_policies(self))
    unchecked      {entry: why}: what it relies on that no OPNsense tree holds - a package's file, another
                   project's, a path made by name at run time; listed for the reader, never checked
    notes          free text

WHAT A PASS SAYS. The names are still there, at the same paths, as text: a class with its methods, an
action, a column. Not that they still do what the plugin expects - that is for the plugin's own tests
and an appliance. What it cannot see, it cannot miss: an entry the scan did not find and nobody added.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opnsense_trees as ot                                               # noqa: E402

FORMAT = 1
LISTS = ('files', 'runtime', 'functions', 'hooks', 'events', 'runs', 'configd', 'templates', 'javascript', 'api',
         'config')
MAPS = ('classes', 'captiveportal', 'texts', 'unchecked')
OTHER = ('contract', 'plugin', 'scanned', 'notes', '_comment')
MVC = ('src/opnsense/mvc/app/models', 'src/opnsense/mvc/app/controllers', 'src/opnsense/mvc/app/library')

# Loads one class with the trees' classes behind it: the file given, then each class it needs from the
# directories given, in that order, as OPNsense's own autoloader finds them. What none of them has - a
# Phalcon class, a class of a project not given - is declared empty and named, so that only PHP's own
# verdict on the plugin's class stops it: a declaration incompatible with what it extends or implements.
LOADER = r'''<?php
$file = $argv[1];
$name = $argv[2];
$dirs = array_slice($argv, 3);
$stubbed = [];
spl_autoload_register(function ($class) use ($dirs, &$stubbed) {
    $rel = str_replace('\\', '/', $class) . '.php';
    foreach ($dirs as $dir) {
        if (is_file($dir . '/' . $rel)) {
            require_once $dir . '/' . $rel;
            return;
        }
    }
    $at = strrpos($class, '\\');
    $space = $at === false ? '' : substr($class, 0, $at);
    $short = $at === false ? $class : substr($class, $at + 1);
    $kind = str_ends_with($short, 'Interface') ? 'interface' : (str_ends_with($short, 'Trait') ? 'trait' : 'class');
    $stubbed[] = $class;
    eval(($space !== '' ? 'namespace ' . $space . '; ' : '') . $kind . ' ' . $short . ' {}');
});
require_once $file;
if (!class_exists($name, false) && !interface_exists($name, false) && !trait_exists($name, false)) {
    fwrite(STDERR, "the file does not declare " . $name . "\n");
    exit(2);
}
echo json_encode(['stubbed' => $stubbed]), "\n";
'''


class Failure:
    def __init__(self, plugin, section, entry, why):
        self.plugin, self.section, self.entry, self.why = plugin, section, entry, why

    def __str__(self):
        return 'FAIL %s %s %s: %s' % (self.plugin, self.section, self.entry, self.why)


def moved(trees, path):
    """where the trees have a file of the same name now, if anywhere"""
    base = path.rstrip('/').rsplit('/', 1)[-1]
    found = sorted(p for p in trees.files if p.rsplit('/', 1)[-1] == base)
    return ' (a file of that name is at %s)' % ', '.join(found[:3]) if found else ''


def check(contract, trees):
    """[Failure] of one contract against the trees, and the number of entries checked"""
    name = contract.get('plugin') or '?'
    out, count = [], 0

    def fail(section, entry, why):
        out.append(Failure(name, section, entry, why))

    where = trees.name()
    if contract.get('contract') != FORMAT:
        fail('contract', contract.get('contract'), 'a format this does not read (it reads %d)' % FORMAT)
        return out, count
    for key, value in contract.items():
        if key in LISTS and not (isinstance(value, list) and all(isinstance(x, str) for x in value)):
            fail(key, '', 'not a list of strings')
        elif key in MAPS and not isinstance(value, dict):
            fail(key, '', 'not an object')
        elif key not in LISTS + MAPS + OTHER:
            fail(key, '', 'not a section of the contract format')
    if out:
        return out, count

    for path in contract.get('files', []):
        count += 1
        if not trees.has(path):
            fail('files', path, 'not in %s%s' % (where, moved(trees, path)))
    for path in contract.get('runtime', []):
        count += 1
        if not (trees.has(path) or trees.written(path) or trees.mentions(path)):
            fail('runtime', path, 'no template of %s writes it and none of its code names it' % where)
    for cls, methods in contract.get('classes', {}).items():
        count += 1
        if trees.find_class(cls) is None:
            fail('classes', cls, 'no such class in %s' % where)
            continue
        for method in methods or []:
            count += 1
            if not trees.has_method(cls, method):
                fail('classes', '%s::%s' % (cls, method), 'no such method in the class, the classes it extends or '
                                                           'the interfaces it implements, in %s' % where)
    for function in contract.get('functions', []):
        count += 1
        if function.lower() not in trees.functions:
            fail('functions', function, 'no such function in %s' % where)
    for hook in contract.get('hooks', []):
        count += 1
        if hook not in trees.hooks:
            fail('hooks', hook, "plugins.inc of %s calls no plugin's %s hook" % (where, hook))
    for event in contract.get('events', []):
        count += 1
        if event not in trees.events:
            fail('events', event, 'nothing in %s runs the configure hooks for %s' % (where, event))
    for run in contract.get('runs', []):
        count += 1
        if run not in trees.runs:
            fail('runs', run, 'nothing in %s asks the run hooks for %s' % (where, run))
    for command in contract.get('configd', []):
        count += 1
        ok, why = trees.action(command)
        if not ok:
            fail('configd', command, '%s in %s' % (why, where))
    for template in contract.get('templates', []):
        count += 1
        if template not in trees.templates:
            fail('templates', template, 'no such template in %s' % where)
    for function in contract.get('javascript', []):
        count += 1
        if function not in trees.javascript:
            fail('javascript', function, 'no such function in the opnsense*.js of %s' % where)
    for call in contract.get('api', []):
        count += 1
        parts = call.strip('/').split('/')
        if len(parts) < 2:
            fail('api', call, 'not module/controller[/action]')
            continue
        ok, why = trees.api(parts[0], parts[1], parts[2] if len(parts) > 2 else None)
        if not ok:
            fail('api', call, '%s in %s' % (why, where))
    for table, columns in contract.get('captiveportal', {}).items():
        count += 1
        have = trees.captive.get(table.lower())
        if have is None:
            fail('captiveportal', table, "no such table in the captive portal's database in %s" % where)
            continue
        for column in columns or []:
            count += 1
            if column.lower() not in have:
                fail('captiveportal', '%s.%s' % (table, column), 'no such column in %s' % where)
    for path in contract.get('config', []):
        count += 1
        ok, why = trees.config(path)
        if not ok:
            fail('config', path, '%s in %s' % (why, where))
    for path, texts in contract.get('texts', {}).items():
        count += 1
        src = trees.source(path)
        if not src or not os.path.isfile(src):
            fail('texts', path, 'not a file in %s%s' % (where, moved(trees, path)))
            continue
        body = ot.read(src)
        for text in texts or []:
            count += 1
            if text not in body:
                fail('texts', '%s: %s' % (path, text), 'no longer said there in %s' % where)
    return out, count


def php_files(tree):
    for top in ('src', 'install', 'pkg'):
        for here, subdirs, names in os.walk(os.path.join(tree, top)):
            subdirs.sort()
            for n in sorted(names):
                if n.endswith(('.php', '.inc')):
                    yield os.path.join(here, n)


def mvc_dirs(tree):
    return [os.path.join(tree, d) for d in MVC if os.path.isdir(os.path.join(tree, d))]


def lint(name, tree, trees, family, php):
    """[Failure] of php -l over the plugin's PHP, and of its classes loaded against the trees"""
    out = []
    for path in php_files(tree):
        r = subprocess.run([php, '-l', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode:
            lines = [x.strip() for x in (r.stderr + r.stdout).splitlines() if x.strip()]
            why = next((x for x in lines if 'error:' in x.lower()), lines[0] if lines else
                       'exit status %d' % r.returncode)
            out.append(Failure(name, 'php -l', os.path.relpath(path, tree).replace(os.sep, '/'),
                               why.replace(os.path.dirname(os.path.abspath(tree)), '')))
    dirs = mvc_dirs(tree)
    for other in family:
        if os.path.abspath(other) != os.path.abspath(tree):
            dirs += mvc_dirs(other)
    for origin, src in trees.roots:
        dirs += [os.path.join(src, d[len('src/'):]) for d in MVC if os.path.isdir(os.path.join(src, d[len('src/'):]))]
    with tempfile.TemporaryDirectory() as work:
        loader = os.path.join(work, 'load.php')
        with open(loader, 'w', encoding='utf-8', newline='\n') as f:
            f.write(LOADER)
        for base in mvc_dirs(tree):
            for here, subdirs, names in os.walk(base):
                subdirs.sort()
                for n in sorted(names):
                    if not n.endswith('.php'):
                        continue
                    path = os.path.join(here, n)
                    text = ot.read(path)
                    declared = [d[1] for d in ot.declarations(text)]
                    if not declared:
                        continue
                    r = subprocess.run([php, '-d', 'display_errors=stderr', '-d', 'log_errors=0',
                                        '-d', 'error_reporting=E_ALL & ~E_DEPRECATED & ~E_NOTICE & ~E_WARNING',
                                        loader, path, declared[0]] + dirs,
                                       capture_output=True, text=True, encoding='utf-8', errors='replace')
                    if r.returncode:
                        lines = [x for x in (r.stderr + r.stdout).splitlines() if x.strip()]
                        why = next((x for x in lines if 'error' in x.lower()), lines[0] if lines else
                                   'exit status %d' % r.returncode)
                        out.append(Failure(name, 'php load', declared[0],
                                           why.replace(os.path.dirname(os.path.abspath(tree)), '')))
    return out


def load(argument, allow_absent):
    """(contract, the plugin's tree) of a contract.json or of a tree holding one; (None, tree) when absent"""
    if os.path.isdir(argument):
        tree, path = argument, os.path.join(argument, 'contract.json')
    else:
        tree, path = os.path.dirname(os.path.abspath(argument)), argument
    if not os.path.exists(path) and allow_absent:
        return None, tree
    # one that is not there, or not JSON, is that plugin's failure, and the others are still read
    name = os.path.basename(os.path.abspath(tree))
    try:
        with open(path, encoding='utf-8') as f:
            contract = json.load(f)
    except OSError:
        return {'contract': FORMAT, 'plugin': name, '_unread': 'not there'}, tree
    except ValueError as e:
        return {'contract': FORMAT, 'plugin': name, '_unread': 'not JSON: %s' % e}, tree
    if not isinstance(contract, dict):
        return {'contract': FORMAT, 'plugin': name, '_unread': 'not a JSON object'}, tree
    return contract, tree


# the failures of each plugin the issue lists; a release that breaks a base class breaks every plugin
# at once, and the issue's body has to stay under GitHub's 65,536 characters
SHOWN = 5


def markdown(rows, where):
    """a line a plugin: (name, failures, count, absent)"""
    out = []
    for name, failures, count, absent in rows:
        if absent:
            out.append('- **%s**: no `contract.json` on its main yet, so nothing was checked.' % name)
        elif not failures:
            out.append('- **%s**: holds - %d entries.' % (name, count))
        else:
            out.append('- **%s**: %d of %d entries no longer hold:' % (name, len(failures), count))
            for f in failures[:SHOWN]:
                out.append('  - %s `%s`: %s' % (f.section, f.entry, f.why))
            if len(failures) > SHOWN:
                out.append('  - and %d more, in the run\'s log' % (len(failures) - SHOWN))
    held = sum(1 for _, failures, _, absent in rows if not failures and not absent)
    head = ('%d of %d plugins hold against %s.' % (held, len(rows), where)) if rows else 'No plugin was checked.'
    return head + '\n\n' + '\n'.join(out) + '\n'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 epilog='contract-check.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('contracts', nargs='+', help="contract.json files, or plugins' trees holding one")
    ap.add_argument('--core', required=True, help='github.com/opnsense/core at the release')
    ap.add_argument('--plugins', required=True, help='github.com/opnsense/plugins at the release')
    ap.add_argument('--release', default='', help="the release's name, for what is printed")
    ap.add_argument('--lint', action='store_true', help="also have PHP read the plugin's files against the trees")
    ap.add_argument('--family', nargs='*', default=None,
                    help="other plugins' trees whose classes the plugin's may use; the contracts' own otherwise")
    ap.add_argument('--allow-absent', action='store_true', help='a tree without contract.json is not a failure')
    ap.add_argument('--markdown', help='write the result, a line a plugin, to this file')
    args = ap.parse_args(argv)

    trees = ot.Trees(args.core, args.plugins, args.release)
    if not trees.files:
        print('no OPNsense tree read from %s and %s' % (args.core, args.plugins), file=sys.stderr)
        return 2
    php = shutil.which('php') if args.lint else None
    if args.lint and not php:
        # never a pass with half the check left out: a runner image without PHP is the check's failure
        print('php is not installed here, and --lint asks for it', file=sys.stderr)
        return 2
    loaded = [(a,) + load(a, args.allow_absent) for a in args.contracts]
    family = args.family if args.family is not None else [tree for _, _, tree in loaded]
    rows, total = [], 0
    for argument, contract, tree in loaded:
        if contract is None:
            name = os.path.basename(os.path.abspath(tree))
            print('%s: no contract.json' % name)
            rows.append((name, [], 0, True))
            continue
        name = contract.get('plugin') or os.path.basename(os.path.abspath(tree))
        if '_unread' in contract:
            failures, count = [Failure(name, 'contract.json', '', contract['_unread'])], 0
        else:
            failures, count = check(contract, trees)
        if php and '_unread' not in contract:
            failures += lint(name, tree, trees, family, php)
        for f in failures:
            print(f)
        print('%s: %d entries, %d failure(s)' % (name, count, len(failures)))
        rows.append((name, failures, count, False))
        total += len(failures)
    if args.markdown:
        with open(args.markdown, 'w', encoding='utf-8', newline='\n') as f:
            f.write(markdown(rows, trees.name()))
    print('%d plugin(s) against %s: %d failure(s)' % (len(rows), trees.name(), total))
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
