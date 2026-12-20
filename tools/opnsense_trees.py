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
"""OPNsense's source trees as an installed firewall sees them, for tools/contract-scan.py and
tools/contract-check.py.

A clone of github.com/opnsense/core installs its src/ under /usr/local, and every plugin of
github.com/opnsense/plugins its <category>/<name>/src/ the same way: the trees at a release tag are
what a firewall of that release carries under /usr/local, less what its packages add (PHP, Phalcon,
Suricata, the base system). Read here, from those trees and nothing else:

    files        every path the trees install, and the directories they make
    targets      every path a configd template writes (+TARGETS)
    text         every file's text, for a path or a name a script composes at run time
    classes      the PHP classes, interfaces and traits under opnsense/mvc/app, with what they extend,
                 implement and declare
    functions    the global PHP functions, declared at the left margin of a .inc or .php file
    actions      the configd actions (service/conf/actions.d), walked as configd walks them
    hooks        the plugin hooks plugins.inc calls (<plugin>_services, <plugin>_firewall ...)
    events       the names plugins_configure() and pluginctl -c run, and plugins_run()'s
    templates    the configd template directories (OPNsense/IDS)
    javascript   the functions, jQuery plugins and classes of opnsense*.js
    captive      the captive portal database's tables and their columns

Nothing here runs PHP: what a file declares is read with regular expressions, which is enough to say
whether a name is still there and not whether it still means the same.
"""
import os
import re

LOCAL = '/usr/local'
# files not worth reading for a name or a path
BINARY = ('.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg', '.woff', '.woff2', '.ttf', '.eot', '.otf', '.mo',
          '.gz', '.tgz', '.xz', '.zip', '.pdf', '.der', '.p12', '.bin', '.mp3', '.wav', '.db', '.sqlite')
MVC = ('/usr/local/opnsense/mvc/app/models/', '/usr/local/opnsense/mvc/app/controllers/',
       '/usr/local/opnsense/mvc/app/library/')
NAMESPACE = re.compile(r'^\s*namespace\s+([\w\\]+)\s*;', re.M)
USE = re.compile(r'^\s*use\s+\\?([\w\\]+)(?:\s+as\s+(\w+))?\s*;', re.M)
DECLARE = re.compile(r'^\s*(?:(?:abstract|final|readonly)\s+)*(class|interface|trait|enum)\s+(\w+)'
                     r'(?:\s*:\s*\w+)?(?:\s+extends\s+([\w\\]+(?:\s*,\s*[\w\\]+)*))?'
                     r'(?:\s+implements\s+([\w\\]+(?:\s*,\s*[\w\\]+)*))?', re.M)
METHOD = re.compile(r'\bfunction\s+&?\s*(\w+)\s*\(')
FUNCTION = re.compile(r'^function\s+&?\s*(\w+)\s*\(', re.M)
SECTION = re.compile(r'^\[([^\]]+)\]', re.M)
HOOK = re.compile(r"sprintf\(\s*'%s_(\w+)'")
CONFIGURE = re.compile(r"plugins_configure\(\s*['\"](\w+)['\"]|pluginctl\s+(?:-\w+\s+)*-c\s+['\"]?(\w+)")
RUN = re.compile(r"plugins_run\(\s*['\"](\w+)['\"]")
JS = re.compile(r'^(?:async\s+)?function\s+(\w+)\s*\(|\$\.fn\.(\w+)\s*=|^class\s+(\w+)', re.M)
TABLE = re.compile(r'create\s+table\s+(?:if\s+not\s+exists\s+)?(\w+)\s*\((.*?)\)\s*;', re.S | re.I)
ADD_COLUMN = re.compile(r'alter\s+table\s+(\w+)\s+add\s+column\s+(\w+)', re.I)
NOT_COLUMN = ('primary', 'foreign', 'unique', 'constraint', 'check', 'references', 'on')


def php_names(text):
    """(namespace, {alias: fully qualified name}) of a PHP file"""
    m = NAMESPACE.search(text)
    namespace = m.group(1) if m else ''
    aliases = {}
    for m in USE.finditer(text):
        name = m.group(1)
        # a use inside a class body is a trait, not an import; imports come before the first declaration
        aliases[m.group(2) or name.rsplit('\\', 1)[-1]] = name
    return namespace, aliases


def qualify(name, namespace, aliases):
    """the fully qualified name a class name in a PHP file stands for"""
    if name.startswith('\\'):
        return name[1:]
    head, _, rest = name.partition('\\')
    if head in aliases:
        return aliases[head] + ('\\' + rest if rest else '')
    if name.lower() in ('self', 'static', 'parent'):
        return name
    return (namespace + '\\' + name) if namespace else name


def declarations(text):
    """[(kind, fully qualified name, [parents], [interfaces], {lowercased method names})] of a PHP file.

    A method belongs to the declaration above it, which is right for a file of one class - and the
    files under opnsense/mvc/app hold one each."""
    namespace, aliases = php_names(text)
    found = list(DECLARE.finditer(text))
    out = []
    for i, m in enumerate(found):
        body = text[m.end():found[i + 1].start() if i + 1 < len(found) else len(text)]
        kind, name = m.group(1), m.group(2)
        parents = [qualify(p.strip(), namespace, aliases) for p in (m.group(3) or '').split(',') if p.strip()]
        interfaces = [qualify(p.strip(), namespace, aliases) for p in (m.group(4) or '').split(',') if p.strip()]
        if kind == 'interface':
            parents, interfaces = [], parents
        out.append((kind, (namespace + '\\' + name) if namespace else name, parents, interfaces,
                    {x.lower() for x in METHOD.findall(body)}))
    return out


def read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return ''


class Trees:
    """opnsense/core and opnsense/plugins at one release, as installed paths and what they declare."""

    def __init__(self, core=None, plugins=None, release=''):
        self.release = release
        self.roots = []                 # (where it comes from, a directory installed as /usr/local)
        if core:
            self.roots.append(('core', os.path.join(core, 'src')))
        if plugins:
            for category in sorted(os.listdir(plugins)):
                folder = os.path.join(plugins, category)
                if not os.path.isdir(folder) or category.startswith('.'):
                    continue
                for name in sorted(os.listdir(folder)):
                    src = os.path.join(folder, name, 'src')
                    if os.path.isdir(src):
                        self.roots.append(('plugins/%s/%s' % (category, name), src))
        self.files = {}                 # installed path: (where it comes from, the file in the tree)
        self.dirs = set()
        for origin, src in self.roots:
            for top, subdirs, names in os.walk(src):
                subdirs[:] = [d for d in subdirs if not d.startswith('.') and d != '__pycache__']
                rel = os.path.relpath(top, src).replace(os.sep, '/')
                at = LOCAL if rel == '.' else LOCAL + '/' + rel
                self.dirs.add(at)
                for name in names:
                    path = at + '/' + name
                    self.files.setdefault(path, (origin, os.path.join(top, name)))
                    # core's Makefile installs foo.in as foo, with its %%VARIABLES%% filled in
                    if name.endswith('.in'):
                        self.files.setdefault(path[:-3], (origin, os.path.join(top, name)))
        parts = set()
        for d in self.dirs:
            while d and d != '/':
                parts.add(d)
                d = d.rsplit('/', 1)[0]
        self.dirs |= parts
        self._text = None
        self._targets = None
        self._classes = None
        self._functions = None
        self._actions = None
        self._hooks = None
        self._events = None
        self._runs = None
        self._javascript = None
        self._captive = None
        self._models = None

    def __bool__(self):
        return bool(self.roots)

    def name(self):
        return 'OPNsense %s' % self.release if self.release else "OPNsense's trees"

    def source(self, path):
        """the file in the trees an installed path comes from, or None"""
        hit = self.files.get(path.rstrip('/'))
        return hit[1] if hit else None

    def has(self, path):
        path = path.rstrip('/') or '/'
        return path in self.files or path in self.dirs

    def installed(self, prefix='', suffix=''):
        return [p for p in self.files if p.startswith(prefix) and p.endswith(suffix)]

    @property
    def text(self):
        """every text file of the trees, one string, for a literal looked up in it"""
        if self._text is None:
            chunks = []
            for path, (_, src) in self.files.items():
                if not path.lower().endswith(BINARY) and not path.endswith('.in'):
                    chunks.append(read(src))
            self._text = '\n'.join(chunks)
        return self._text

    def mentions(self, literal):
        return literal in self.text

    @property
    def targets(self):
        """{installed path a template writes: the template directory}"""
        if self._targets is None:
            self._targets = {}
            for path in self.installed('/usr/local/opnsense/service/templates/', '/+TARGETS'):
                template = '/'.join(path.split('/')[6:8])
                for line in read(self.source(path)).splitlines():
                    _, sep, dest = line.partition(':')
                    if sep and dest.strip().startswith('/'):
                        self._targets[dest.strip()] = template
        return self._targets

    def written(self, path):
        """the template that writes path, or one that writes into it when it is a directory"""
        path = path.rstrip('/')
        if path in self.targets:
            return self.targets[path]
        for dest, template in self.targets.items():
            if dest.startswith(path + '/'):
                return template
        return None

    @property
    def classes(self):
        """{lowercased fully qualified name: (kind, name, [parents], [interfaces], {methods}, installed path)}"""
        if self._classes is None:
            self._classes = {}
            for path in self.files:
                if path.startswith(MVC) and path.endswith('.php'):
                    for kind, name, parents, interfaces, methods in declarations(read(self.source(path))):
                        self._classes.setdefault(name.lower(), (kind, name, parents, interfaces, methods, path))
        return self._classes

    def find_class(self, name):
        return self.classes.get(name.lstrip('\\').lower())

    def has_method(self, name, method, seen=None):
        """whether the class, a class it extends, or an interface it implements declares the method"""
        seen = seen if seen is not None else set()
        info = self.find_class(name)
        if info is None or name.lower() in seen:
            return False
        seen.add(name.lower())
        if method.lower() in info[4]:
            return True
        return any(self.has_method(p, method, seen) for p in info[2] + info[3])

    def ancestry(self, name):
        """the classes a class extends, nearest first, as far as the trees have them"""
        out, info = [], self.find_class(name)
        while info and info[2] and len(out) < 20:
            out.append(info[2][0])
            info = self.find_class(info[2][0])
        return out

    @property
    def functions(self):
        """{global PHP function name, lowercased: installed path}"""
        if self._functions is None:
            self._functions = {}
            for path in self.files:
                if path.endswith(('.inc', '.php')) and not path.startswith(MVC):
                    for name in FUNCTION.findall(read(self.source(path))):
                        self._functions.setdefault(name.lower(), path)
        return self._functions

    @property
    def actions(self):
        """configd's actions as configd walks them: {type: {word: {word: ... True}}}"""
        if self._actions is None:
            self._actions = {}
            for path in self.installed('/usr/local/opnsense/service/conf/actions.d/', '.conf'):
                base = path.rsplit('/', 1)[1]
                if not base.startswith('actions_'):
                    continue
                kind = base[len('actions_'):-len('.conf')]
                tree = self._actions.setdefault(kind, {})
                for section in SECTION.findall(read(self.source(path))):
                    node = tree
                    words = section.strip().split('.')
                    for word in words[:-1]:
                        nxt = node.get(word)
                        if not isinstance(nxt, dict):
                            nxt = node[word] = {} if nxt is None else {'': True}
                        node = nxt
                    if isinstance(node.get(words[-1]), dict):
                        node[words[-1]][''] = True
                    else:
                        node[words[-1]] = True
        return self._actions

    def action(self, command):
        """whether configd runs the command: its type, then its words as far as an action is found, the
        rest being the action's parameters - (True, the action) or (False, why)"""
        words = command.split()
        if not words:
            return False, 'an empty command'
        node = self.actions.get(words[0])
        if node is None:
            return False, 'no configd actions of the type %s' % words[0]
        walked = [words[0]]
        for word in words[1:]:
            if not isinstance(node, dict) or word not in node:
                break
            node = node[word]
            walked.append(word)
        if node is True or (isinstance(node, dict) and node.get('') is True):
            return True, ' '.join(walked)
        return False, 'no configd action %s' % ' '.join(walked + words[len(walked):len(walked) + 1])

    @property
    def hooks(self):
        if self._hooks is None:
            self._hooks = set()
            for path in self.installed('/usr/local/etc/inc/', 'plugins.inc'):
                self._hooks.update(HOOK.findall(read(self.source(path))))
        return self._hooks

    def _calls(self):
        self._events, self._runs = set(), set()
        text = self.text
        for a, b in CONFIGURE.findall(text):
            self._events.add(a or b)
        self._runs.update(RUN.findall(text))

    @property
    def events(self):
        if self._events is None:
            self._calls()
        return self._events

    @property
    def runs(self):
        if self._runs is None:
            self._calls()
        return self._runs

    @property
    def templates(self):
        return {'/'.join(d.split('/')[6:8]) for d in self.dirs
                if d.startswith('/usr/local/opnsense/service/templates/') and d.count('/') == 7}

    @property
    def javascript(self):
        if self._javascript is None:
            self._javascript = set()
            for path in self.installed('/usr/local/opnsense/www/js/opnsense', '.js'):
                for groups in JS.findall(read(self.source(path))):
                    self._javascript.update(g for g in groups if g)
        return self._javascript

    @property
    def captive(self):
        """{table: {column}} of the captive portal's database: its schema, and the columns its code adds"""
        if self._captive is None:
            self._captive = {}
            base = '/usr/local/opnsense/scripts/captiveportal/'
            for path in self.installed(base, '.sql'):
                sql = re.sub(r'--[^\n]*', '', read(self.source(path)))
                for table, body in TABLE.findall(sql):
                    columns = self._captive.setdefault(table.lower(), set())
                    # a key's or a default's parentheses hold names that are not columns of their own
                    while re.search(r'\([^()]*\)', body):
                        body = re.sub(r'\([^()]*\)', '', body)
                    for item in body.split(','):
                        words = item.strip().split()
                        if words and words[0].lower() not in NOT_COLUMN:
                            columns.add(words[0].lower())
            for path in self.installed(base, '.py'):
                for table, column in ADD_COLUMN.findall(read(self.source(path))):
                    self._captive.setdefault(table.lower(), set()).add(column.lower())
        return self._captive

    def api(self, module, controller, action=None):
        """whether /api/<module>/<controller>/<action> has its controller and its action - (True, '') or
        (False, why). OPNsense's router finds both without regard to case, and reads an underscore in the
        address as the next letter in capitals (kill_session, killSessionAction)."""
        def flat(name):
            return name.replace('_', '').lower()

        wanted = 'opnsense\\%s\\api\\%scontroller' % (flat(module), flat(controller))
        info = next((v for k, v in self.classes.items() if k.replace('_', '') == wanted), None)
        if info is None:
            return False, 'no controller %s in the module %s' % (controller, module)
        if action:
            seen, todo = set(), [info[1]]
            while todo:
                cls = self.find_class(todo.pop())
                if cls is None or cls[1].lower() in seen:
                    continue
                seen.add(cls[1].lower())
                if flat(action) + 'action' in {flat(m) for m in cls[4]}:
                    return True, ''
                todo.extend(cls[2])
            return False, 'the controller %s has no action %s' % (info[1], action)
        return True, ''

    def model(self, mount):
        """the <items> element of the model mounted at mount (OPNsense/captiveportal), or None"""
        if self._models is None:
            import xml.etree.ElementTree as ET
            self._models = {}
            for path in self.installed('/usr/local/opnsense/mvc/app/models/', '.xml'):
                try:
                    root = ET.parse(self.source(path)).getroot()
                except (ET.ParseError, OSError):
                    continue
                m, items = root.find('mount'), root.find('items')
                if m is not None and m.text and items is not None:
                    self._models.setdefault(m.text.strip().strip('/').lower(), items)
        return self._models.get(mount.strip('/').lower())

    def config(self, path):
        """whether a path into config.xml (OPNsense/captiveportal/zones/zone) is one a model of the trees
        declares: its mount, then each element under the model's items - (True, '') or (False, why)"""
        parts = path.strip('/').split('/')
        for n in range(len(parts), 0, -1):
            items = self.model('/'.join(parts[:n]))
            if items is not None:
                break
        else:
            return False, 'no model is mounted at %s' % '/'.join(parts[:2])
        node = items
        for part in parts[n:]:
            node = node.find(part)
            if node is None:
                return False, 'the model mounted at %s has no %s' % ('/'.join(parts[:n]), part)
        return True, ''
