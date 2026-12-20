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
"""A first contract.json for a plugin, read from its source: what it relies on in OPNsense.

    contract-scan.py <plugin tree> [--core <opnsense/core>] [--plugins <opnsense/plugins>]
                     [--release 26.7.10] [--name os-quota] [-o contract.json]

The trees, opnsense/core and opnsense/plugins at the release the plugin was tested with, sort what it
finds: a path is a file those trees install, a path OPNsense writes at run time, or a path of the plugin's
own, of a package's or of another project's, which no OPNsense tree can say anything about; a function
called is OPNsense's or PHP's own; a method of the plugin's own class is the plugin's or the class it
extends. Without them every path and class it finds is listed as unchecked, and no function, hook or
method it would have to tell from PHP's own.

What it reads, in the plugin's src/, install/ and pkg/ (the format is tools/contract-check.py's):

    classes      use, extends, implements, new, Name::, instanceof and type hints; the methods called
                 on a class, on a variable made with new or typed in a signature, on $this, parent::
                 and self:: where the plugin's class does not declare them, and the methods its classes
                 declare over the ones they extend; the field types its models name
    functions    the global functions its PHP calls that OPNsense declares
    files        the files its PHP requires, the partials its pages include, and the absolute paths
                 its code names that the trees install
    runtime      the absolute paths its code names that a template writes or OPNsense's code names
    configd      configctl, configdRun, configdpRun and configd_run with a literal command, but those
                 of its own actions
    templates    a template reload of a template that is not its own
    hooks        the hooks its plugins.inc.d file declares (<name>_services ...)
    events       the names its <name>_configure() hooks and its <name>_run() gives
    javascript   the functions of OPNsense's opnsense*.js its pages call
    api          the API of another module its pages or its PHP call (/api/firewall/alias/...)
    captiveportal the tables and columns of the captive portal's database its SQL reads
    config       the paths into config.xml of OPNsense's models its code reads

IT IS A FIRST DRAFT. A literal is found where a regular expression finds it: a path named in a comment
is taken, a command composed at run time is not. The file it writes is read and put right by hand - an
entry that is not a dependency taken out, one it could not see added - before it is committed, and
tools/contract-check.py says then whether the trees still hold every entry.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opnsense_trees as ot                                               # noqa: E402

FORMAT = 1
SOURCES = ('src', 'install', 'pkg')
TEXT = ('.php', '.inc', '.py', '.sh', '.volt', '.xml', '.conf', '.json', '.js', '.yaml', '.yml', '.txt', '.ucl',
        '.sql', '')
# the hooks plugins.inc calls, for a scan without the trees
HOOKS = ('configure', 'cron', 'devices', 'firewall', 'interfaces', 'run', 'services', 'syslog', 'xmlrpc_sync')
# PHP's include_path on OPNsense (templates/OPNsense/WebGui/php.ini)
INCLUDE_PATH = ('/usr/local/etc/inc', '/usr/local/www', '/usr/local/opnsense/mvc', '/usr/local/opnsense/contrib')
KEYWORDS = {'if', 'elseif', 'else', 'for', 'foreach', 'while', 'switch', 'match', 'catch', 'function', 'fn', 'return',
            'array', 'list', 'isset', 'empty', 'unset', 'echo', 'print', 'exit', 'die', 'include', 'require',
            'include_once', 'require_once', 'new', 'and', 'or', 'not', 'declare', 'eval', 'clone', 'use',
            'static', 'self', 'parent', 'instanceof', 'throw', 'yield', 'global'}
# directories under which a path names nothing of OPNsense's and nothing a tree could hold
PACKAGES = ('/usr/local/bin/', '/usr/local/sbin/', '/usr/local/lib/', '/usr/local/libexec/', '/usr/local/include/')
XGS = ('/usr/local/opnsense/scripts/xgs', '/usr/local/opnsense/scripts/npuctl', '/usr/local/opnsense/mvc/app/models/OPNsense/XGS',
       '/usr/local/opnsense/mvc/app/controllers/OPNsense/XGS', '/usr/local/opnsense/mvc/app/views/OPNsense/XGS',
       '/usr/local/share/os-xgs-npu', '/var/db/os-xgs-npu')

PATH = re.compile(r'(?<![\w.$/~-])(/(?:usr/local|var|etc|conf|boot)(?:/[A-Za-z0-9_.+@-]+)+/?)')
CONFIGD_PHP = re.compile(r'\b(?:configdRun|configdpRun|configd_run|configdStream)\s*\(\s*(?:sprintf\(\s*)?'
                         r'([\'"])((?:(?!\1).)*)\1\s*(\.)?')
CONFIGCTL_SH = re.compile(r'(?:^|[\s;&|(`"\'/])configctl((?:\s+-[a-z]+)*)((?:\s+[^\s|;&><`"\')$]+)+)')
CONFIGCTL_PY = re.compile(r'(?:\bCONFIGCTL\b|\bconfigctl\b|[\'"](?:/usr/local/sbin/)?configctl[\'"])\s*[,(]\s*\[?\s*'
                          r'((?:[\'"][\w./%-]+[\'"]\s*,?\s*)+)')
REQUIRE = re.compile(r'\b(?:require|include)(?:_once)?\s*\(?\s*[\'"]([^\'"]+)[\'"]')
CLASSNAME = r'\\?[A-Z][\w]*(?:\\[A-Za-z_]\w*)*'
STATIC = re.compile(r'(?<![\w\\$>])(' + CLASSNAME + r')::(\w+)\s*\(')
CLASSREF = re.compile(r'(?<![\w\\$>])(' + CLASSNAME + r')::class\b')
NEW = re.compile(r'\bnew\s+(' + CLASSNAME + r')')
NEWCALL = re.compile(r'\(\s*new\s+(' + CLASSNAME + r')\s*(?:\([^()]*\))?\s*\)\s*->\s*(\w+)\s*\(')
INSTANCEOF = re.compile(r'\binstanceof\s+(' + CLASSNAME + r')')
ASSIGN_NEW = re.compile(r'\$(\w+)\s*=\s*new\s+(' + CLASSNAME + r')')
TYPED = re.compile(r'[(,]\s*\??(' + CLASSNAME + r')\s+&?(?:\.\.\.)?\$(\w+)')
VARCALL = re.compile(r'\$(\w+)\s*->\s*(\w+)\s*\(')
THISCALL = re.compile(r'\$this\s*->\s*(\w+)\s*\(')
INHERITED = re.compile(r'\b(?:parent|self|static)::(\w+)\s*\(')
SINGLETON = re.compile(r'(?<![\w\\$>])(' + CLASSNAME + r')::getInstance\(\)\s*->\s*(\w+)\s*\(')
CALL = re.compile(r'(?<![\w$>:\\])([A-Za-z_]\w*)\s*\(')
FIELDTYPE = re.compile(r'\btype="([^"]+)"')
PARTIAL = re.compile(r'partial\(\s*[\'"]([^\'"]+)[\'"]')
API = re.compile(r'[\'"`]/api/([a-z0-9_]+)/([a-z0-9_]+)(?:/([A-Za-z0-9_]+))?')
JSCALL = re.compile(r'(?<![\w$])\.?([A-Za-z_]\w*)\s*\(')
JSDEF = re.compile(r'\bfunction\s+(\w+)\s*\(|\b(?:const|let|var)\s+(\w+)\s*=')
CONFIG_PHP = re.compile(r'\$config((?:\s*\[\s*[\'"][\w.-]+[\'"]\s*\])+)')
CONFIG_OBJ = re.compile(r'->object\(\)((?:\s*->\s*\w+)+)')
CONFIG_PY = re.compile(r'\.(?:find|findall|findtext|iterfind)\(\s*[\'"]\.?/*(OPNsense/[\w/.-]+)[\'"]')
SQL = re.compile(r'\bselect\s+(.+?)\s+from\s+(\w+)((?:\s+(?:where|join|on|and|or|order\s+by|group\s+by)\s+[^\'";]*)?)',
                 re.I | re.S)
WHERE_COLUMN = re.compile(r'(?:where|and|or|on|by)\s+(?:\w+\.)?(\w+)\s*(?:=|<|>|!=|\bin\b|\bis\b|\blike\b|,|$)', re.I)


def lines_of_code(text):
    """the text with its comment lines and block comments blanked, the lines kept where they were"""
    text = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), text, flags=re.S)
    return '\n'.join('' if line.lstrip().startswith(('#', '//', '*')) else line for line in text.split('\n'))


class Plugin:
    """what a plugin's tree declares for itself"""

    def __init__(self, root, name=None):
        self.root = root
        self.files = {}                 # relative path in the tree: text
        for top in SOURCES:
            base = os.path.join(root, top)
            for here, subdirs, names in os.walk(base):
                subdirs[:] = [d for d in subdirs if not d.startswith('.') and d != '__pycache__']
                for n in names:
                    full = os.path.join(here, n)
                    rel = os.path.relpath(full, root).replace(os.sep, '/')
                    if os.path.splitext(n)[1].lower() in TEXT or '/rc.d/' in rel or '/cron.d/' in rel:
                        self.files[rel] = ot.read(full)
        self.name = name or self.package_name() or os.path.basename(os.path.abspath(root))
        self.short = self.name[3:] if self.name.startswith('os-') else self.name
        self.installed = {'/usr/local/' + rel[4:] for rel in self.files if rel.startswith('src/')}
        for here, _, names in os.walk(os.path.join(root, 'src')):
            for n in names:
                rel = os.path.relpath(os.path.join(here, n), os.path.join(root, 'src')).replace(os.sep, '/')
                self.installed.add('/usr/local/' + rel)
        self.own_dirs = set()
        for path in self.installed:
            d = path.rsplit('/', 1)[0]
            while d.count('/') > 3:
                self.own_dirs.add(d)
                d = d.rsplit('/', 1)[0]
        self.classes = {}               # lowercased fully qualified name: (name, [parents], {methods})
        self.functions = set()
        for rel, text in self.php():
            for kind, fq, parents, interfaces, methods in ot.declarations(text):
                self.classes[fq.lower()] = (fq, parents, methods)
            self.functions.update(n.lower() for n in ot.FUNCTION.findall(text))
        self.types = {rel.rsplit('/', 1)[1][len('actions_'):-len('.conf')] for rel in self.files
                      if re.search(r'service/conf/actions\.d/actions_[^/]+\.conf$', rel)}
        self.templates = {'/'.join(rel.split('/')[4:6]) for rel in self.files
                          if rel.startswith('src/opnsense/service/templates/') and rel.count('/') >= 6}
        self.modules = {rel.split('/')[6].lower() for rel in self.files
                        if re.match(r'src/opnsense/mvc/app/controllers/OPNsense/[^/]+/Api/', rel)}
        self.mounts = set()
        for rel, text in self.files.items():
            if rel.startswith('src/opnsense/mvc/app/models/') and rel.endswith('.xml'):
                m = re.search(r'<mount>\s*/*([^<\s]+)\s*</mount>', text)
                if m:
                    self.mounts.add(m.group(1).strip('/').lower())

    def package_name(self):
        try:
            with open(os.path.join(self.root, 'Makefile'), encoding='utf-8') as f:
                m = re.search(r'^PLUGIN_NAME=\s*(\S+)', f.read(), re.M)
            return 'os-' + m.group(1) if m else None
        except OSError:
            return None

    def php(self):
        return [(rel, text) for rel, text in sorted(self.files.items()) if rel.endswith(('.php', '.inc'))]

    def owns_class(self, name):
        return name.lstrip('\\').lower() in self.classes

    def owns_path(self, path):
        path = path.rstrip('/')
        if path in self.installed or path in self.own_dirs:
            return True
        short, name = self.short.lower(), self.name.lower()
        return any(part in (short, name) or part.startswith((short + '.', short + '-', name + '.', name + '-',
                                                             '.' + short))
                   for part in path.lower().split('/'))


class Contract:
    def __init__(self, plugin, trees):
        self.plugin, self.trees = plugin, trees
        self.classes = {}               # fully qualified name: {method}
        self.functions, self.files, self.runtime, self.configd = set(), set(), set(), set()
        self.templates, self.hooks, self.events, self.runs = set(), set(), set(), set()
        self.javascript, self.api, self.config = set(), set(), set()
        self.captive = {}
        self.unchecked = {}

    # -- PHP
    def use_class(self, name, method=None, seen=None):
        """a class used - one of the plugin's own sends its methods to the class it extends"""
        name = name.lstrip('\\')
        if not name or name.lower() in ('self', 'static', 'parent'):
            return
        seen = seen or set()
        own = self.plugin.classes.get(name.lower())
        if own is not None:
            if method is None or method.lower() in own[2] or name.lower() in seen:
                return
            seen.add(name.lower())
            for parent in own[1][:1]:
                self.use_class(parent, method, seen)
            return
        if name.split('\\')[0] == 'Phalcon':
            self.unchecked.setdefault(name, "Phalcon's: a PHP extension, in no OPNsense tree")
            return
        if '\\' not in name:
            return              # PHP's own: Exception, SimpleXMLElement ...
        methods = self.classes.setdefault(name, set())
        if method:
            methods.add(method)

    def scan_php(self, rel, raw):
        text = lines_of_code(raw)
        namespace, aliases = ot.php_names(text)

        def q(name):
            return ot.qualify(name, namespace, aliases)

        mine = ot.declarations(text)
        for kind, fq, parents, interfaces, methods in mine:
            for p in parents + interfaces:
                self.use_class(p)
            if parents and self.trees:
                outside = parents[0]
                while self.plugin.owns_class(outside):
                    parent = self.plugin.classes[outside.lower()][1]
                    if not parent:
                        break
                    outside = parent[0]
                if not self.plugin.owns_class(outside):
                    for m in methods:
                        if not m.startswith('__') and self.trees.has_method(outside, m):
                            self.use_class(outside, self.trees_name(outside, m))
        for name in USE_NAMES(text):
            self.use_class(name)
        for regex in (NEW, INSTANCEOF, CLASSREF):
            for m in regex.finditer(text):
                self.use_class(q(m.group(1)))
        for m in STATIC.finditer(text):
            if m.group(1).lower() not in ('self', 'static', 'parent'):
                self.use_class(q(m.group(1)), m.group(2))
        for m in SINGLETON.finditer(text):
            self.use_class(q(m.group(1)), m.group(2))
        for m in NEWCALL.finditer(text):
            self.use_class(q(m.group(1)), m.group(2))
        variables = {}
        for m in TYPED.finditer(text):
            if m.group(1).lower() not in ('array', 'string', 'int', 'float', 'bool', 'callable', 'iterable', 'object',
                                          'mixed', 'null', 'false', 'true', 'self', 'static'):
                variables[m.group(2)] = q(m.group(1))
                self.use_class(q(m.group(1)))
        for m in ASSIGN_NEW.finditer(text):
            variables[m.group(1)] = q(m.group(2))
        # the firewall hook's argument, untyped in the plugins as in OPNsense's own: its Plugin object
        for var in re.findall(r'^function\s+\w+_firewall\s*\(\s*\$(\w+)', text, re.M):
            variables[var] = 'OPNsense\Firewall\Plugin'
            self.use_class(variables[var])
        for m in VARCALL.finditer(text):
            if m.group(1) in variables:
                self.use_class(variables[m.group(1)], m.group(2))
        here = [d for d in mine if d[0] == 'class']
        if here:
            parents, methods = here[0][2], here[0][4]
            for regex in (THISCALL, INHERITED):
                for m in regex.finditer(text):
                    if m.group(1).lower() not in methods and parents:
                        self.use_class(parents[0], m.group(1))
        if self.trees:
            for name in CALL.findall(text):
                low = name.lower()
                if low not in KEYWORDS and low in self.trees.functions and low not in self.plugin.functions:
                    self.functions.add(name)
        for m in REQUIRE.finditer(text):
            self.require(m.group(1))
        for m in CONFIGD_PHP.finditer(text):
            self.command(m.group(2), dynamic=bool(m.group(3)), where=rel)
        for m in CONFIG_PHP.finditer(text):
            self.config_path([p for p in re.findall(r'[\'"]([\w.-]+)[\'"]', m.group(1))])
        for m in CONFIG_OBJ.finditer(text):
            self.config_path(re.findall(r'->\s*(\w+)', m.group(1)))
        self.scan_api(text)
        if rel.startswith('src/etc/inc/plugins.inc.d/') and rel.endswith('.inc'):
            self.scan_hooks(rel.rsplit('/', 1)[1][:-4], text)
        if 'captiveportal.sqlite' in raw:
            self.scan_sql(raw)

    def trees_name(self, cls, method):
        """the method's name as the trees spell it"""
        info = self.trees.find_class(cls)
        while info:
            for line in ot.METHOD.findall(ot.read(self.trees.source(info[5]))):
                if line.lower() == method.lower():
                    return line
            info = self.trees.find_class(info[2][0]) if info[2] else None
        return method

    def require(self, name):
        if name.startswith('/'):
            self.path(name)
            return
        candidates = [d + '/' + name for d in INCLUDE_PATH]
        if self.trees:
            for c in candidates:
                if self.trees.has(c):
                    self.files.add(c)
                    return
        self.path(candidates[0] if name.endswith('.inc') else candidates[2])

    def scan_hooks(self, base, text):
        known = self.trees.hooks if self.trees else set(HOOKS)
        for suffix in re.findall(r'^function\s+%s_(\w+)\s*\(' % re.escape(base), text, re.M):
            if suffix in known:
                self.hooks.add(suffix)
        for hook, into in (('configure', self.events), ('run', self.runs)):
            m = re.search(r'^function\s+%s_%s\s*\([^)]*\)\s*\{(.*?)^\}' % (re.escape(base), hook), text, re.M | re.S)
            if m:
                into.update(re.findall(r'[\'"](\w+)[\'"]\s*=>', m.group(1)))

    # -- every file
    def command(self, command, dynamic=False, where=''):
        words = []
        for word in command.split():
            if '%' in word or word.startswith('$') or word.startswith('{'):
                dynamic = True
                break
            words.append(word)
        if not words or not re.fullmatch(r'[a-z][\w-]*', words[0]) or words[0] in self.plugin.types:
            return
        if len(words) < 2 and dynamic:
            self.unchecked.setdefault('configctl %s ...' % words[0], 'composed at run time (%s)' % where)
            return
        if words[0] == 'template' and len(words) > 2 and words[1] == 'reload':
            if words[2] in self.plugin.templates:
                return
            self.templates.add(words[2])
        if self.trees and not self.trees.action(' '.join(words))[0]:
            self.unchecked.setdefault('configctl ' + ' '.join(words),
                                      "not an action of OPNsense's: os-xgs-npu's or another plugin's")
            return
        self.configd.add(' '.join(words))

    def path(self, path):
        path = path.rstrip('.').split('%')[0]
        if not path.startswith('/') or path.count('/') < (4 if path.startswith('/usr/local/') else 3):
            return
        if path.endswith('/') and path.count('/') < 5:
            return
        path = path.rstrip('/') if len(path) > 1 else path
        if self.plugin.owns_path(path):
            parent = path.rsplit('/', 1)[0]
            if self.trees and not self.plugin.owns_path(parent) and parent.count('/') >= 4:
                if self.trees.written(parent) or self.trees.mentions(parent):
                    self.runtime.add(parent)
            return
        if not self.trees:
            self.unchecked.setdefault(path, 'not sorted: scanned without the trees')
            return
        if self.trees.has(path):
            self.files.add(path)
        elif self.trees.written(path) or self.trees.mentions(path):
            self.runtime.add(path)
        elif path.startswith(XGS):
            self.unchecked.setdefault(path, "os-xgs-npu's")
        elif path.startswith(PACKAGES):
            self.unchecked.setdefault(path, "a package's or the base system's")
        else:
            self.unchecked.setdefault(path, "not in OPNsense's trees: another plugin's, a package's, or made "
                                            "at run time by name")

    def config_path(self, parts):
        if not self.trees or len(parts) < 2 or parts[0] != 'OPNsense':
            return
        mount = '/'.join(parts[:2]).lower()
        if mount in self.plugin.mounts:
            return
        if self.trees.config('/'.join(parts))[0]:
            self.config.add('/'.join(parts))

    def scan_api(self, text):
        for m in API.finditer(text):
            module, controller, action = m.group(1), m.group(2), m.group(3)
            if module.lower() in self.plugin.modules:
                continue
            self.api.add('/'.join(x for x in (module, controller, action) if x))

    def scan_sql(self, raw):
        # a statement written as string literals side by side, or joined with PHP's dot, read as one
        raw = re.sub(r'([\'"])\s*\.?\s*\n\s*\.?\s*\1', '', raw)
        for m in SQL.finditer(raw):
            table = m.group(2).lower()
            columns = self.captive.setdefault(table, set())
            for item in m.group(1).split(','):
                word = item.strip().split()[0] if item.strip() else ''
                word = word.split('.')[-1]
                if re.fullmatch(r'[A-Za-z_]\w*', word) and word.lower() not in ('distinct', 'count', 'max', 'min'):
                    columns.add(word.lower())
            for col in WHERE_COLUMN.findall(m.group(3) or ''):
                if col.lower() not in ('select', 'not', 'null'):
                    columns.add(col.lower())

    def scan_text(self, rel, raw):
        text = raw if rel.endswith(('.volt', '.json', '.xml')) else lines_of_code(raw)
        for m in PATH.finditer(text):
            self.path(m.group(1))
        if rel.endswith('.py'):
            for m in CONFIGCTL_PY.finditer(text):
                self.command(' '.join(re.findall(r'[\'"]([\w./%-]+)[\'"]', m.group(1))), where=rel)
            for m in CONFIG_PY.finditer(text):
                self.config_path(m.group(1).split('/'))
            if 'captiveportal.sqlite' in raw:
                self.scan_sql(raw)
        elif not rel.endswith(('.xml', '.json', '.volt', '.js')):
            for line in text.split('\n'):
                for m in CONFIGCTL_SH.finditer(line):
                    self.command(m.group(2), where=rel)
        if rel.endswith(('.volt', '.js')):
            for m in PARTIAL.finditer(raw):
                if not m.group(1).startswith('OPNsense/'):
                    self.files.add('/usr/local/opnsense/mvc/app/views/%s.volt' % m.group(1))
            self.scan_api(raw)
            if self.trees:
                own = {a or b for a, b in JSDEF.findall(raw)}
                for name in JSCALL.findall(raw):
                    if name in self.trees.javascript and name not in own:
                        self.javascript.add(name)
        if rel.startswith('src/opnsense/mvc/app/models/') and rel.endswith('.xml') \
                and '/ACL/' not in rel and '/Menu/' not in rel:
            for t in FIELDTYPE.findall(raw):
                if t.startswith('.'):
                    continue
                self.use_class(t if '\\' in t else 'OPNsense\\Base\\FieldTypes\\' + t)

    def run(self):
        for rel, text in sorted(self.plugin.files.items()):
            if rel.endswith(('.php', '.inc')):
                self.scan_php(rel, text)
            self.scan_text(rel, text)
        if self.trees:
            for name in list(self.classes):
                if self.trees.find_class(name) is None:
                    self.unchecked.setdefault(name, "not in OPNsense's trees: another plugin's, or not OPNsense's")
                    del self.classes[name]
        return self

    def json(self):
        out = {'contract': FORMAT, 'plugin': self.plugin.name}
        if self.trees and self.trees.release:
            out['scanned'] = self.trees.release
        out['files'] = sorted(self.files)
        out['runtime'] = sorted(self.runtime - self.files)
        out['classes'] = {k: sorted(v) for k, v in sorted(self.classes.items())}
        out['functions'] = sorted(self.functions)
        out['hooks'] = sorted(self.hooks)
        out['events'] = sorted(self.events)
        out['runs'] = sorted(self.runs)
        out['configd'] = sorted(self.configd)
        out['templates'] = sorted(self.templates)
        out['javascript'] = sorted(self.javascript)
        out['api'] = sorted(self.api)
        out['captiveportal'] = {k: sorted(v) for k, v in sorted(self.captive.items())}
        out['config'] = sorted(self.config)
        out['unchecked'] = dict(sorted(self.unchecked.items()))
        return out


def USE_NAMES(text):
    """the classes a file imports - not the traits a class uses, which come after its declaration"""
    first = ot.DECLARE.search(text)
    head = text[:first.start()] if first else text
    return [m.group(1) for m in ot.USE.finditer(head)]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 epilog='contract-scan.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tree', help="the plugin's tree: its src/, install/ and pkg/")
    ap.add_argument('--core', help='opnsense/core at the release the plugin was tested with')
    ap.add_argument('--plugins', help='opnsense/plugins at the same release')
    ap.add_argument('--release', default='', help='the name of that release, written into the contract')
    ap.add_argument('--name', help="the plugin's name; the Makefile's PLUGIN_NAME as os-<name> otherwise")
    ap.add_argument('-o', '--output', help='the file to write; standard output otherwise')
    args = ap.parse_args(argv)
    trees = ot.Trees(args.core, args.plugins, args.release)
    contract = Contract(Plugin(args.tree, args.name), trees).run().json()
    text = json.dumps(contract, indent=2, ensure_ascii=False) + '\n'
    if args.output:
        with open(args.output, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
