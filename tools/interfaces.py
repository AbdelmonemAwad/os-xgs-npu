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
"""Every external interface of the project, written from the sources: docs/interfaces.md.

    tools/interfaces.py            write docs/interfaces.md
    tools/interfaces.py --check    fail if docs/interfaces.md is not what this would write, or if an
                                   interface the sources declare has no description there

What another program, a script or a person can call, read or set on an appliance running this
plugin, and where each is declared:

  * the web API under /api/xgs/ - every public *Action of the controllers in
    src/opnsense/mvc/app/controllers/OPNsense/XGS/Api, with the comment above it, whether it answers
    only a POST, what it takes, the configd action it runs and the privileges (ACL.xml) that grant it;
  * the configd actions - every section of actions_xgs.conf, with its description: line;
  * the drivers' sysctls - every SYSCTL_ADD_* call under contrib/, its node followed through the
    variables and the function parameters it is passed in, with its description string - and the
    loader tunables they read (TUNABLE_INT and TUNABLE_*_FETCH);
  * the network interfaces the drivers make (if_initname);
  * the settings model's fields, where config.xml keeps them, each with its label on the settings
    page (forms/*.xml) or the comment before it in the model;
  * the command-line tools - the scripts under install/, contrib/ and src/opnsense/scripts - each with
    the usage lines its own header gives, the environment it reads and what runs it;
  * the files the package puts where other software reads them, by the folder they are installed in,
    and the few files kept at run time that another program is known to read.

The page is written from the tree alone, never from git or the clock, so it changes only when an
interface does, and --check holds it to the tree in CI as tools/docs-index.py holds docs/INDEX.md.
The one line kept from the page as it stands is its first, the reviewed date tools/docs-index.py
--stamp sets; a page written for the first time gets the day it was written.

An action of the web API with no comment above it is refused, and so are a configd action with no
description line, a sysctl with no description, a setting with no label and no comment, and a
script whose header does not say what it is: an interface nobody described is an interface nobody
can use safely, and a description is the cheapest thing a change can carry.
"""

import datetime
import fnmatch
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / 'docs' / 'interfaces.md'
MARK = re.compile(r'^<!-- reviewed: (\d{4}-\d{2}-\d{2}) -->$')

API_DIR = 'src/opnsense/mvc/app/controllers/OPNsense/XGS/Api'
ACL = 'src/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml'
MODEL = 'src/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml'
FORMS = 'src/opnsense/mvc/app/controllers/OPNsense/XGS/forms'
ACTIONS = 'src/opnsense/service/conf/actions.d/actions_xgs.conf'
PLUGIN_INC = 'src/etc/inc/plugins.inc.d/xgs.inc'
APPLY_PHP = 'src/opnsense/scripts/xgs/apply.php'
DRIVERS = [('octep', 'the OCTEON TX driver'), ('npuep', 'the ARMADA driver'),
           ('fchemmc', "the AMD FCH eMMC controller's driver")]

# The actions OPNsense's own base classes give a controller that extends them, and what each does.
INHERITED = {
    'ApiMutableModelControllerBase': [
        ('get', 'GET', '', "The model's settings, as the page's form reads them."),
        ('set', 'POST', '`xgs[...]`, the form', "Validate and save the model's settings."),
    ],
}

# What the drivers' sysctl flags mean to whoever reads or sets one.
ACCESS = [('CTLFLAG_RWTUN', 'read-write, and a loader tunable'), ('CTLFLAG_RDTUN', 'read, set as a loader tunable'),
          ('CTLFLAG_RW', 'read-write'), ('CTLFLAG_WR', 'write'), ('CTLFLAG_RD', 'read')]
CTLTYPE = {'CTLTYPE_INT': 'int', 'CTLTYPE_UINT': 'uint', 'CTLTYPE_LONG': 'long', 'CTLTYPE_ULONG': 'ulong',
           'CTLTYPE_S64': 's64', 'CTLTYPE_U64': 'u64', 'CTLTYPE_U8': 'u8', 'CTLTYPE_U16': 'u16',
           'CTLTYPE_U32': 'u32', 'CTLTYPE_STRING': 'string', 'CTLTYPE_OPAQUE': 'opaque', 'CTLTYPE_NODE': 'node'}

# Where each kind of installed file goes, and the program that reads it. A file under one of the
# folders FOR_OTHERS names and matched by no rule is refused: a new kind of file other software
# reads is described here before it is shipped.
FILE_RULES = [
    ('src/etc/inc/plugins.inc.d/*', '/usr/local/etc/inc/plugins.inc.d/', "OPNsense's plugin system, which calls the hooks it declares (below)"),
    ('src/etc/rc.syshook.d/early/*', '/usr/local/etc/rc.syshook.d/early/', 'OPNsense, early in every boot'),
    ('src/etc/rc.syshook.d/start/*', '/usr/local/etc/rc.syshook.d/start/', 'OPNsense, at the end of every boot'),
    ('src/etc/rc.syshook.d/stop/*', '/usr/local/etc/rc.syshook.d/stop/', 'OPNsense, at every shutdown and reboot'),
    ('src/etc/rc.syshook.d/carp/*', '/usr/local/etc/rc.syshook.d/carp/', 'OPNsense, at every CARP state change'),
    ('src/etc/rc.syshook.d/upgrade/*', '/usr/local/etc/rc.syshook.d/upgrade/', "OPNsense's major upgrade, before the new kernel boots"),
    ('src/etc/rc.conf.d/suricata', '/usr/local/etc/rc.conf.d/', "rc.subr, with Suricata's own settings, at each start, stop and restart of it"),
    ('src/etc/rc.xgs-bootscreen', '/usr/local/etc/', "/usr/local/etc/rc, through the lines bootscreen.py ensure puts in it, at every boot"),
    ('src/etc/cron.d/*', '/usr/local/etc/cron.d/', 'cron(8)'),
    ('src/etc/devd/*', '/usr/local/etc/devd/', 'devd(8)'),
    ('src/etc/newsyslog.conf.d/*', '/usr/local/etc/newsyslog.conf.d/', 'newsyslog(8)'),
    ('src/etc/syslog-ng.conf.d/*', '/usr/local/etc/syslog-ng.conf.d/', 'syslog-ng'),
    ('src/share/pkg/triggers/*', '/usr/local/share/pkg/triggers/', 'pkg(8), as a trigger'),
    ('src/opnsense/service/conf/actions.d/*', '/usr/local/opnsense/service/conf/actions.d/', 'configd (the actions above)'),
    ('src/opnsense/service/templates/*/*/+TARGETS', None, "configd's templates (the targets below)"),
    ('src/opnsense/service/templates/*/*/+TARGETS.D/*', None, "configd's templates (the targets below)"),
    ('src/opnsense/service/templates/OPNsense/Syslog/local/*', '/usr/local/opnsense/service/templates/OPNsense/Syslog/local/', "syslog-ng, through OPNsense's own Syslog template"),
    ('src/opnsense/service/templates/*', '/usr/local/opnsense/service/templates/', "configd's templates, which write it to its target (below)"),
    ('src/opnsense/scripts/health/definitions/*', '/usr/local/opnsense/scripts/health/definitions/', "OPNsense's health graphs (Reporting: Health)"),
    ('src/opnsense/scripts/health/library/*', '/usr/local/opnsense/scripts/health/library/', "OPNsense's health graphs (Reporting: Health)"),
    ('src/opnsense/www/js/widgets/*', '/usr/local/opnsense/www/js/widgets/', "OPNsense's dashboard"),
    ('src/opnsense/mvc/app/models/*/Menu/Menu.xml', '/usr/local/opnsense/mvc/app/models/', "OPNsense's menu"),
    ('src/opnsense/mvc/app/models/*/ACL/ACL.xml', '/usr/local/opnsense/mvc/app/models/', "OPNsense's privileges (System: Access)"),
    ('src/opnsense/mvc/app/models/*/Migrations/*', '/usr/local/opnsense/mvc/app/models/', "OPNsense's model migrations, at an upgrade"),
    ('src/opnsense/mvc/app/models/*', '/usr/local/opnsense/mvc/app/models/', "OPNsense's models: config.xml's section (below)"),
    ('src/opnsense/mvc/app/library/OPNsense/Auth/*', '/usr/local/opnsense/mvc/app/library/', "OPNsense's authentication (System: Access: Servers)"),
    ('src/opnsense/mvc/app/library/OPNsense/System/Status/*', '/usr/local/opnsense/mvc/app/library/', "OPNsense's system status, the notices in the header"),
]
FOR_OTHERS = ['src/etc/', 'src/share/', 'src/opnsense/service/', 'src/opnsense/scripts/health/',
              'src/opnsense/www/', 'src/opnsense/mvc/app/models/', 'src/opnsense/mvc/app/library/']
# Who reads a template's target, by the folder it is written to.
TARGET_READERS = [('/usr/local/etc/swanctl/', 'strongSwan'), ('/usr/local/etc/suricata/', 'Suricata'),
                  ('/usr/local/etc/syslog-ng.conf.d/', 'syslog-ng')]

# Files kept at run time that another program reads, with the program, and the script of this
# repository that writes each. Not found in this tree, so kept here by hand: the writer is checked to
# still name the path, and a reader that stops reading one is taken off with it.
RUNTIME_READERS = [
    ('/var/db/os-xgs-npu/ports.json', 'src/opnsense/scripts/octep/ports.py',
     "os-linkhealth's collector (scripts/linkhealth/collector.py), for the front ports' names"),
    ('/var/db/os-xgs-npu/reset-reason.json', 'src/opnsense/scripts/xgs/reset_reason.py',
     "os-watchdog (scripts/watchdog/reset_reason.py), for why the host last restarted"),
]

HOOK_NAMES = ['configure', 'cron', 'devices', 'firewall', 'interfaces', 'run', 'services', 'syslog',
              'xmlrpc_sync']
HOOK_WHAT = {
    'configure': 'run at the events below',
    'cron': "cron jobs, in OPNsense's own crontab (below)",
    'devices': "the network devices' classes, for the interface assignment",
    'firewall': "rules of the plugin's own, put into pf's ruleset",
    'syslog': 'the log tags shown on the log page of its menu section',
}


# ---------------------------------------------------------------- text

def posix(path):
    """A path's sort key: the same order on every system, case and all."""
    return path.as_posix()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def link(path, text=None):
    """A link from docs/interfaces.md to a file of the repository."""
    return '[%s](../%s)' % (text or ('`%s`' % path), path)


def cell(s):
    """Text safe in a table cell: no pipe, no raw angle brackets or asterisks for Markdown to take."""
    s = re.sub(r'\s+', ' ', s).strip()
    return s.replace('\\', '\\\\').replace('|', '\\|').replace('<', '&lt;').replace('>', '&gt;').replace('*', '\\*')


def code(s):
    return '`%s`' % s.replace('|', '\\|') if '`' not in s else '``%s``' % s.replace('|', '\\|')


def first_sentence(text):
    text = re.sub(r'\s+', ' ', text).strip()
    m = re.search(r'(?<=[a-z0-9)\]\'"`])[.;](?=\s+[A-Z(`"\']|$)', text)
    if m and m.end() < len(text):
        return text[:m.start() + 1] if text[m.start()] == '.' else text[:m.start()] + '.'
    return text


def anchor(title):
    """GitHub's anchor for a heading: lower case, punctuation gone, spaces to hyphens."""
    s = re.sub(r'[^\w\- ]', '', title.lower())
    return s.replace(' ', '-')


# ---------------------------------------------------------------- PHP: the web API

def php_skip(text, i):
    """Past a PHP string or comment starting at i, or i itself if none starts there."""
    c = text[i]
    if c in '\'"':
        j = i + 1
        while j < len(text) and text[j] != c:
            j += 2 if text[j] == '\\' else 1
        return j + 1
    if text.startswith('//', i) or c == '#':
        j = text.find('\n', i)
        return len(text) if j < 0 else j
    if text.startswith('/*', i):
        j = text.find('*/', i + 2)
        return len(text) if j < 0 else j + 2
    return i


def php_body(text, brace):
    """The text between the brace at `brace` and the one that closes it."""
    depth, i = 0, brace
    while i < len(text):
        j = php_skip(text, i)
        if j != i:
            i = j
            continue
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return text[brace + 1:i]
        i += 1
    raise ValueError('unbalanced braces')


def docblock(text):
    lines = []
    for line in text.strip()[3:-2].split('\n'):
        line = re.sub(r'^\s*\*?\s?', '', line)
        lines.append(line)
    return '\n'.join(lines).strip()


def snake(name):
    return re.sub(r'(?<!^)(?=[A-Z])', '_', name).lower()


def post_only(body):
    """POST when the action refuses anything else; 'GET or POST' when a POST does more; else GET.
    A body that turns away what is not a POST is POST only when what it turns it away with is a
    failure: one that answers a GET with a reading of its own (updates/channel) takes both."""
    m = re.search(r'if\s*\(\s*!\s*\$this->request->isPost\(\)[^{]*\{', body)
    if m:
        block = php_body(body, m.end() - 1)
        # a failure returned as it is, or through a helper of the controller's own that returns one
        if (re.search(r"return\s*\[[^\]]*(?:'failed'|'error'|=>\s*false)", block)
                or re.search(r'return\s+\$this->refused\(', block)
                or (re.search(r'return \$result;', block)
                    and re.match(r"\s*\$result\s*=\s*\[\s*'result'\s*=>\s*'failed'", body))):
            return 'POST'
        return 'GET or POST'
    if re.search(r"\$this->request->isPost\(\)\s*\?[^;]*:\s*\[\s*'(?:status|result)'\s*=>\s*'failed'", body):
        return 'POST'
    if (re.match(r"\s*\$result\s*=\s*\[\s*'result'\s*=>\s*'failed'\s*\];", body)
            and re.search(r'if\s*\(\s*\$this->request->isPost\(\)\s*\)', body)
            and re.search(r'return \$result;\s*$', body)):
        return 'POST'
    if 'isPost()' in body:
        return 'GET or POST'
    return 'GET'


CONFIGD = re.compile(r"configdp?Run\(\s*'([^']*)'(?:\s*\.\s*\$(\w+))?")


def values_of(var, body):
    """The literals a variable of the body is given, when every assignment to it gives literals."""
    found = []
    for m in re.finditer(r'\$%s\s*=\s*([^;]+);' % re.escape(var), body):
        # a literal handed to a call - getPost('channel') - is a name, not a value
        found += re.findall(r"'(\w+)'", re.sub(r"\w+\(\s*'[^']*'", '', m.group(1)))
    return list(dict.fromkeys(found))


def configd_calls(body, helpers, actions_cd):
    """The configd actions a body runs: straight, through a private helper given a literal, or
    through another action of the same controller. A literal followed by a variable is each value
    the body gives that variable, or the literal and `…` when the request supplies it."""
    found = []

    def add(prefix, var):
        prefix = prefix.strip()
        vals = values_of(var, body) if var else []
        if var and vals:
            found.extend('%s %s' % (prefix, v) for v in vals)
        else:
            found.append(prefix + (' …' if var else ''))

    for m in CONFIGD.finditer(body):
        add(m.group(1), m.group(2))
    for m in re.finditer(r"\$this->(\w+)\(\s*'([^']*)'(?:\s*\.\s*\$(\w+))?", body):
        if m.group(1) in helpers:
            add(helpers[m.group(1)] + ' ' + m.group(2), m.group(3))
    for m in re.finditer(r'\$this->(\w+)Action\(', body):
        found += actions_cd.get(m.group(1), [])
    return list(dict.fromkeys(found))


def controllers():
    """Every controller of the web API, with its actions, in the order of its file."""
    out = []
    for path in sorted((ROOT / API_DIR).glob('*Controller.php'), key=posix):
        text = path.read_text(encoding='utf-8')
        cm = re.search(r'(/\*\*(?:(?!\*/).)*\*/)\s*class (\w+)Controller extends (\w+)', text, re.S)
        if not cm:
            cm = re.search(r'()class (\w+)Controller extends (\w+)', text)
        ctl = {'file': rel(path), 'name': snake(cm.group(2)), 'base': cm.group(3),
               'what': first_sentence(docblock(cm.group(1))) if cm.group(1) else '', 'actions': []}
        # private helpers that run configd with a literal prefix and the argument after it
        helpers = {}
        for m in re.finditer(r'(?:private|protected) function (\w+)\([^)]*\)\s*\{', text):
            body = php_body(text, m.end() - 1)
            hm = re.search(r"configdp?Run\(\s*'([^']*)'\s*\.\s*\$", body)
            if hm:
                helpers[m.group(1)] = hm.group(1).strip()
        actions_cd = {}
        for m in re.finditer(r'(?:(/\*\*(?:(?!\*/).)*\*/)\s*)?public function (\w+)Action\(([^)]*)\)\s*\{',
                             text, re.S):
            doc, name, params = m.group(1), m.group(2), m.group(3)
            body = php_body(text, m.end() - 1)
            takes = []
            for pm in re.finditer(r"\$(\w+)\s*=\s*(?:null|'')", params):
                takes.append('`/{%s}`' % pm.group(1))
            posted = []
            model = re.search(r"\$internalModelName\s*=\s*'(\w+)'", text)
            # getPost('x'), or a helper of the controller's own that reads one (BootController's word('x', ...))
            for pm in re.finditer(r"(?:getPost|\$this->word)\(\s*(?:'(\w+)'|static::\$internalModelName)", body):
                p = pm.group(1) or (model.group(1) if model else 'model')
                if p not in posted:
                    posted.append(p)
            for p in posted:
                takes.append('`%s[...]`' % p if model and p == model.group(1) else '`%s`' % p)
            for qm in re.finditer(r"request->get(?:Query)?\(\s*'(\w+)'", body):
                if '`?%s=`' % qm.group(1) not in takes:
                    takes.append('`?%s=`' % qm.group(1))
            if 'searchRecordsetBase(' in body:
                takes.append("the grid's `current`, `rowCount`, `sort`, `searchPhrase`")
            cd = configd_calls(body, helpers, actions_cd)
            actions_cd[name] = cd
            ctl['actions'].append({'name': name, 'method': post_only(body), 'takes': takes, 'configd': cd,
                                   'what': first_sentence(docblock(doc)) if doc else '', 'line': text[:m.start()].count('\n') + 1})
        for name, method, takes, what in INHERITED.get(ctl['base'], []):
            if not any(a['name'] == name for a in ctl['actions']):
                ctl['actions'].insert(0, {'name': name, 'method': method, 'takes': [takes] if takes else [],
                                          'configd': [], 'what': what + ' (inherited from %s)' % ctl['base'], 'line': 0})
        out.append(ctl)
    return out


def privileges():
    """ACL.xml: each privilege's name and the address patterns it grants."""
    tree = ET.parse(ROOT / ACL)
    out = []
    for el in tree.getroot():
        name = el.findtext('name') or el.tag
        pats = [p.text.strip() for p in el.iter('pattern') if p.text]
        out.append((name, pats))
    return out


def granted(path, pats):
    return any(fnmatch.fnmatchcase(path, p) for p in pats)


# ---------------------------------------------------------------- configd

def configd_actions():
    out, cur = [], None
    for line in read(ACTIONS).split('\n'):
        line = line.rstrip()
        m = re.match(r'^\[([^\]]+)\]$', line)
        if m:
            cur = {'section': m.group(1), 'command': '', 'parameters': '', 'type': '', 'message': '',
                   'description': ''}
            out.append(cur)
        elif cur is not None and ':' in line and not line.startswith('#'):
            k, v = line.split(':', 1)
            if k in cur:
                cur[k] = v.strip()
    return out


def installed_to_repo(path):
    """The repository file an installed path comes from, when there is one."""
    if path.startswith('/usr/local/opnsense/'):
        cand = 'src/opnsense/' + path[len('/usr/local/opnsense/'):]
        if (ROOT / cand).is_file():
            return cand
    if path.startswith('/usr/local/etc/'):
        cand = 'src/etc/' + path[len('/usr/local/etc/'):]
        if (ROOT / cand).is_file():
            return cand
    return None


# ---------------------------------------------------------------- C: the drivers' sysctls

def c_strip(text):
    """The C text with its comments blanked, newlines and strings kept."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in '"\'':
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == '\\' else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r'[^\n]', ' ', text[i:j]))
            i = j
        elif text.startswith('//', i):
            j = text.find('\n', i)
            j = n if j < 0 else j
            out.append(' ' * (j - i))
            i = j
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def c_args(text, open_paren):
    """The arguments of the call whose '(' is at open_paren, and the index past its ')'."""
    args, depth, start, i = [], 0, open_paren + 1, open_paren
    while i < len(text):
        c = text[i]
        if c in '"\'':
            j = i + 1
            while j < len(text) and text[j] != c:
                j += 2 if text[j] == '\\' else 1
            i = j + 1
            continue
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                args.append(text[start:i].strip())
                return args, i + 1
        elif c == ',' and depth == 1:
            args.append(text[start:i].strip())
            start = i + 1
        i += 1
    return args, len(text)


def c_string(expr):
    """The value of a run of adjacent string literals, or None if the expression is not one."""
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', expr)
    if not parts or re.sub(r'"(?:[^"\\]|\\.)*"', '', expr).strip():
        return None
    s = ''.join(parts)
    return re.sub(r'\\(.)', lambda m: {'n': ' ', 't': ' '}.get(m.group(1), m.group(1)), s)


def c_statements(body):
    """A function body cut at every ';', '{' and '}' outside parentheses and strings."""
    out, depth, start, i = [], 0, 0, 0
    while i < len(body):
        c = body[i]
        if c in '"\'':
            j = i + 1
            while j < len(body) and body[j] != c:
                j += 2 if body[j] == '\\' else 1
            i = j + 1
            continue
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        elif depth == 0 and c in ';{}':
            out.append(body[start:i])
            start = i + 1
        i += 1
    out.append(body[start:])
    return [s.strip() for s in out if s.strip()]


FUNC = re.compile(r'^([A-Za-z_]\w*)\(([^;{}]*?)\)\s*\{', re.M)
PARAM = re.compile(r'struct\s+sysctl_oid(_list)?\s*\*\s*(\w+)')
ADD = re.compile(r'\bSYSCTL_ADD_(\w+)\s*\(')


def c_functions(text):
    """Each function definition: its name, its parameters' text and its body."""
    for m in FUNC.finditer(text):
        brace = m.end() - 1
        depth, i = 0, brace
        while i < len(text):
            c = text[i]
            if c in '"\'':
                j = i + 1
                while j < len(text) and text[j] != c:
                    j += 2 if text[j] == '\\' else 1
                i = j + 1
                continue
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        yield m.group(1), m.group(2), text[brace + 1:i], text[:m.start()].count('\n') + 1


def driver_defines(drv):
    defines = {}
    for f in sorted((ROOT / 'contrib' / drv).glob('*.[ch]'), key=posix):
        for m in re.finditer(r'^#define\s+(\w+)\s+\(?\s*(-?(?:0x[0-9a-fA-F]+|\d+))[uUlL]*\s*\)?\s*$',
                             c_strip(f.read_text(encoding='utf-8')), re.M):
            defines.setdefault(m.group(1), m.group(2))
    return defines


def xstrings(text, drv):
    """__XSTRING(NAME) in a description made the literal it stands for, from the driver's #defines."""
    defines = driver_defines(drv)
    return re.sub(r'__XSTRING\(\s*(\w+)\s*\)', lambda m: '"%s"' % defines.get(m.group(1), m.group(1)), text)


# What a name made at run time is called on the page, by the table it is taken from.
DYN_NAMES = {'octep_facility_name': 'facility', 'npuep_facility_name': 'facility', 'npuep_front_ports': 'front port'}


def sysctl_name(expr, formats=None):
    """A node's or leaf's name: its literal; a printf format's, with <N> for each number; or, for a
    name taken from a table at run time, {table[index]} - shown as <what> unless a test of the
    index pins it (pin())."""
    s = c_string(expr)
    if s is not None:
        return s
    e = re.sub(r'\s+', '', expr)
    if formats and e in formats:
        fmt, args = formats[e]
        args = [a.strip() for a in c_args('(' + args + ')', 0)[0]] if args.strip() else []
        out, k = '', 0
        for part in re.split(r'(%[-0-9]*[lz]*[duixs])', fmt):
            if re.match(r'%[-0-9]*[lz]*[duixs]$', part):
                arg = args[k] if k < len(args) else ''
                k += 1
                out += display('{%s}' % re.sub(r'\s+', '', arg)) if part.endswith('s') else '<N>'
            else:
                out += part
        return out
    return '{%s}' % e


def formats_of(body):
    """Each char array a function fills with snprintf: its format, and the arguments after it."""
    out = {}
    for m in re.finditer(r'\bsnprintf\s*\(', body):
        a, _end = c_args(body, m.end() - 1)
        if len(a) >= 3 and re.match(r'\w+$', a[0]) and c_string(a[2]) is not None:
            out[a[0]] = (c_string(a[2]), ', '.join(a[3:]))
    return out


def display(component):
    m = re.match(r'\{(\w+)\[\w+\](?:\.(\w+))?\}$', component)
    if m:
        return '<%s>' % DYN_NAMES.get(m.group(1), m.group(2) or m.group(1))
    m = re.match(r'\{(\w+)\[.*\](?:\.(\w+))?\}$', component)
    if m:
        return '<%s>' % DYN_NAMES.get(m.group(1), m.group(2) or m.group(1))
    if component.startswith('{'):
        return '<%s>' % component[1:-1]
    return component


def pin(path, var, const, arrays, defines):
    """The path with {table[var]} made the table's entry where a test has var == const."""
    def one(c):
        m = re.match(r'\{(\w+)\[%s\]\}$' % re.escape(var), c)
        if m and m.group(1) in arrays:
            idx = defines.get(const, const)
            try:
                return arrays[m.group(1)][int(idx, 0)]
            except (ValueError, IndexError):
                return c
        return c
    return tuple(one(c) for c in path)


def driver_sysctls(drv):
    """Every sysctl a driver adds, as (path, kind, access, description, file, line); its path is a
    tuple of names under dev.<drv>.0, None where the node could not be followed."""
    files = sorted((ROOT / 'contrib' / drv).glob('*.c'), key=posix)
    texts = {f: xstrings(c_strip(f.read_text(encoding='utf-8')), drv) for f in files}
    defines = driver_defines(drv)
    arrays = {}
    for text in texts.values():
        for m in re.finditer(r'const\s+char\s*\*\s*(?:const\s+)?(\w+)\s*\[[^\]]*\]\s*=\s*\{([^}]*)\}', text):
            arrays[m.group(1)] = re.findall(r'"([^"]*)"', m.group(2))
    # which functions take a sysctl node, and at which argument
    takes = {}
    for f, text in texts.items():
        for name, params, body, line in c_functions(text):
            plist = [p.strip() for p in params.split(',')]
            for k, p in enumerate(plist):
                pm = PARAM.search(p)
                if pm:
                    takes.setdefault(name, {})[k] = (pm.group(2), 'list' if pm.group(1) else 'oid')
    bindings = {}
    rows = []
    for _ in range(6):
        rows, calls = [], {}

        def ev(expr, env):
            e = expr.strip()
            while e.startswith('(') and c_args(e, 0)[1] == len(e):
                e = e[1:-1].strip()
            m = re.match(r'\(([^()]|\([^()]*\))*\)\s*\?\s*(.+?)\s*:\s*NULL$', e)
            if m:
                return ev(m.group(2), env)
            m = re.match(r'SYSCTL_CHILDREN\s*\(', e)
            if m:
                a, _end = c_args(e, m.end() - 1)
                kind, path = ev(a[0], env)
                return ('list', path)
            if re.match(r'device_get_sysctl_tree\s*\(', e):
                return ('oid', ())
            m = re.match(r'SYSCTL_ADD_NODE\s*\(', e)
            if m:
                a, _end = c_args(e, m.end() - 1)
                kind, path = ev(a[1], env)
                return ('oid', None if path is None else path + (sysctl_name(a[3], env.get('#formats')),))
            if re.match(r'\w+$', e) and e in env:
                return env[e]
            return (None, None)

        for f, text in texts.items():
            for fname, params, body, fline in c_functions(text):
                # the format a char array was last filled with, statement by statement
                formats = {}
                env = {'#formats': formats}
                for k, (pname, pkind) in takes.get(fname, {}).items():
                    env[pname] = (pkind, bindings.get((fname, k)))
                offset = text.find(body)
                for st in c_statements(body):
                    formats.update(formats_of(st))
                    guard = re.match(r'if\s*\(\s*(\w+)\s*==\s*(\w+)\s*\)', st)
                    # a call that hands a node on
                    for callee, idx in takes.items():
                        for cm in re.finditer(r'\b%s\s*\(' % re.escape(callee), st):
                            if re.match(r'\s*\w[\w\s\*]*\b%s\s*\(' % re.escape(callee), st) and st.lstrip().startswith(('void', 'int', 'static')):
                                continue
                            a, _end = c_args(st, cm.end() - 1)
                            for k in idx:
                                if k < len(a):
                                    kind, path = ev(a[k], env)
                                    if path is not None:
                                        if guard:
                                            path = pin(path, guard.group(1), guard.group(2), arrays, defines)
                                        calls.setdefault((callee, k), path)
                    am = re.match(r'(?:(?:struct\s+)?sysctl_oid(?:_list)?\s*\*\s*)?(\w+)\s*=\s*(.+)$', st, re.S)
                    if am and re.search(r'SYSCTL_CHILDREN|device_get_sysctl_tree|SYSCTL_ADD_NODE|^\w+$|\?', am.group(2).strip()):
                        val = ev(am.group(2), env)
                        if val[0] is not None or am.group(1) in env:
                            env[am.group(1)] = val
                    for mm in ADD.finditer(st):
                        kind = mm.group(1)
                        a, _end = c_args(st, mm.end() - 1)
                        if len(a) < 5:
                            continue
                        pk, ppath = ev(a[1], env)
                        name = sysctl_name(a[3], formats)
                        path = None if ppath is None else ppath + (name,)
                        access = next((v for k, v in ACCESS if k in a[4]), '')
                        if kind == 'PROC':
                            t = next((v for k, v in CTLTYPE.items() if re.search(r'\b%s\b' % k, a[4])), 'proc')
                            if len(a) > 8 and c_string(a[8]) == 'IK':
                                t = 'temperature (IK)'
                        elif kind == 'NODE':
                            t, access = 'node', ''
                        else:
                            t = kind.lower()
                        desc = c_string(a[-1]) or ''
                        pos = text.find(st, offset)
                        line = text[:pos].count('\n') + 1 if pos >= 0 else fline
                        rows.append({'path': path, 'name': name, 'type': t, 'access': access,
                                     'desc': desc, 'file': rel(f), 'line': line})
        if calls == bindings:
            break
        bindings = calls
    return rows


def static_sysctls(drv):
    """SYSCTL_NODE/SYSCTL_INT ... declared at file scope, under a fixed parent such as hw."""
    rows = []
    for f in sorted((ROOT / 'contrib' / drv).glob('*.c'), key=posix):
        text = c_strip(f.read_text(encoding='utf-8'))
        nodes = {}
        for m in re.finditer(r'^(?:static\s+)?SYSCTL_(\w+)\s*\(', text, re.M):
            a, _end = c_args(text, m.end() - 1)
            if len(a) < 4:
                continue
            parent = a[0].lstrip('_')
            ppath = nodes.get(parent, tuple(parent.split('_')) if parent in ('hw', 'kern', 'net', 'dev') else None)
            path = None if ppath is None else ppath + (a[2],)
            if m.group(1) == 'NODE':
                nodes[parent + '_' + a[2]] = path
                t, access = 'node', ''
            else:
                t = m.group(1).lower()
                access = next((v for k, v in ACCESS if k in a[3]), '')
            rows.append({'path': path, 'name': a[2], 'type': t, 'access': access, 'desc': c_string(a[-1]) or '',
                         'file': rel(f), 'line': text[:m.start()].count('\n') + 1})
    return rows


def tunables(drv):
    out = []
    defines = driver_defines(drv)
    for f in sorted((ROOT / 'contrib' / drv).glob('*.c'), key=posix):
        text = c_strip(f.read_text(encoding='utf-8'))
        for m in re.finditer(r'\bTUNABLE_(\w+?)(_FETCH)?\s*\(\s*"([^"]+)"\s*,\s*&?([\w.>\-\[\]]+)', text):
            name, var = m.group(3), m.group(4)
            dm = re.search(r'\b%s\s*=\s*([-\w]+)\s*;' % re.escape(var), text[:m.start()]) if re.match(r'\w+$', var) else None
            where = None
            for fname, params, body, line in c_functions(text):
                if m.group(0) in body:
                    where = fname + '()'
                    break
            default = dm.group(1) if dm and not m.group(2) else ''
            out.append({'name': name, 'type': m.group(1).lower(), 'default': defines.get(default, default),
                        'where': '`%s`' % where if where else 'into `%s`' % var, 'file': rel(f)})
    return out


def interfaces():
    out = []
    for drv, _what in DRIVERS:
        for f in sorted((ROOT / 'contrib' / drv).glob('*.c'), key=posix):
            for m in re.finditer(r'\bif_initname\s*\(\s*[^,]+,\s*"(\w+)"', c_strip(f.read_text(encoding='utf-8'))):
                out.append((m.group(1), drv, rel(f)))
    return out


# ---------------------------------------------------------------- the settings model

def form_labels():
    """The settings pages' forms: each model field's id (xgs.general.offload) and its label."""
    out = {}
    for f in sorted((ROOT / FORMS).glob('*.xml'), key=posix):
        for fld in ET.parse(f).getroot().iter('field'):
            fid, label = fld.findtext('id'), fld.findtext('label')
            if fid and label:
                out[fid.strip()] = label.strip()
    return out


def model_fields():
    """Every field of the settings model, with what it is: its label on the settings page, or, for a
    field that page does not show, the first sentence of the comment just before it in the model."""
    root = ET.parse(ROOT / MODEL, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))).getroot()
    mount = root.findtext('mount').strip()
    labels = form_labels()
    out = []

    def walk(el, path):
        comment = ''
        for child in el:
            if child.tag is ET.Comment:
                comment = child.text or ''
                continue
            if not isinstance(child.tag, str):
                continue
            t = child.get('type')
            if t:
                opts = child.find('OptionValues')
                fpath = path + '/' + child.tag
                label = labels.get('xgs.' + fpath[len(mount) + 1:].replace('/', '.'))
                out.append({'path': fpath, 'type': t, 'default': (child.findtext('Default') or '').strip(),
                            'required': (child.findtext('Required') or 'N').strip() == 'Y',
                            'values': [o.get('value', o.tag) for o in opts] if opts is not None else [],
                            'what': label or first_sentence(comment), 'on_page': bool(label)})
            else:
                walk(child, path + '/' + child.tag)
            comment = ''

    walk(root.find('items'), mount)
    return mount, out


# ---------------------------------------------------------------- the command-line tools

def tool_files():
    files = sorted((ROOT / 'install').glob('*.sh'), key=posix)
    files += sorted((ROOT / 'contrib').glob('*/*.sh'), key=posix)
    files += sorted((p for p in (ROOT / 'src/opnsense/scripts').rglob('*')
                     if p.is_file() and p.suffix in ('.py', '.sh', '.php') and '/health/' not in p.as_posix()
                     and '/release-keys/' not in p.as_posix()), key=posix)
    mvsw = ROOT / 'contrib/mvsw/mvsw.c'
    if mvsw.exists():
        files.append(mvsw)
    return files


HEADER_SKIP = re.compile(r'^(?:#!|-$|SPDX-License-Identifier|Copyright|Origin:|rewrite of this file|text; removing|or rewrite|licence text)')


def header_lines(text):
    """The comment or docstring at the top of a script, as plain lines, licence lines left out."""
    lines = text.split('\n')
    out = []
    if lines and lines[0].startswith('#!'):
        lines = lines[1:]
    i = 0
    # a shell or Python comment block, then a Python docstring
    while i < len(lines) and (lines[i].startswith('#') or not lines[i].strip()):
        line = lines[i][1:] if lines[i].startswith('#') else ''
        out.append(line[1:] if line.startswith(' ') else line)
        i += 1
    if i < len(lines) and lines[i].lstrip().startswith(('"""', "r'''", "'''", 'r"""')):
        q = '"""' if '"""' in lines[i] else "'''"
        first = lines[i].split(q, 1)[1]
        if q in first:
            out.append(first.split(q, 1)[0])
        else:
            out.append(first)
            i += 1
            while i < len(lines) and q not in lines[i]:
                out.append(lines[i])
                i += 1
            if i < len(lines):
                out.append(lines[i].split(q, 1)[0])
    elif i < len(lines) and lines[i].startswith('<?php'):
        # a PHP script: its first block comment
        m = re.search(r'/\*(.*?)\*/', text, re.S)
        if m:
            out += [re.sub(r'^\s*\*\s?', '', l) for l in m.group(1).split('\n')]
    elif text.lstrip().startswith('/*'):
        m = re.search(r'/\*(.*?)\*/', text, re.S)
        if m:
            out += [re.sub(r'^\s*\*\s?', '', l) for l in m.group(1).split('\n')]
    # the licence lines go, and the origin sentence that runs over three
    kept, skipping = [], False
    for l in out:
        s = l.strip()
        if skipping:
            skipping = not s.endswith('copyright.')
            continue
        if s.startswith('Origin:'):
            skipping = not s.endswith('copyright.')
            continue
        if HEADER_SKIP.match(s):
            continue
        kept.append(l.expandtabs(8))
    return kept


def what_it_is(lines):
    para = []
    for l in lines:
        if not l.strip():
            if para:
                break
            continue
        if re.match(r'^\s{2,}', l):
            if para:
                break       # a usage block under the first line
            continue
        para.append(l.strip())
    return first_sentence(' '.join(para)) if para else ''


def usage(lines, base):
    """The usage lines a header gives: a line that runs the script, and what it says beside it."""
    pat = re.compile(r'^(\s*)((?:[A-Z_]+=\S*\s+)*(?:(?:/bin/)?sh\s+|python3?\s+|php\s+)?(?:\S*/)?%s\b(?:\s(?:(?!\s{2,}).)*)?)(?:\s{2,}(\S.*))?$'
                     % re.escape(base))
    out = []
    i = 0
    while i < len(lines):
        m = pat.match(lines[i])
        if m and (m.group(3) or (len(m.group(1)) >= 2 and not re.search(r'(?<!\.\.)[.,:;]$', m.group(2).strip()))):
            cmd, say = m.group(2).strip(), (m.group(3) or '').strip()
            col = len(lines[i]) - len(m.group(3) or '') if m.group(3) else None
            j = i + 1
            indent = len(lines[i]) - len(lines[i].lstrip())
            if not say and j < len(lines) and lines[j].strip() and not pat.match(lines[j]) \
                    and len(lines[j]) - len(lines[j].lstrip()) > indent + 4:
                # what it does, on the lines under a long command
                col = len(lines[j]) - len(lines[j].lstrip()) + 1
                say = lines[j].strip()
                j += 1
            while say and col and j < len(lines) and lines[j].strip() and len(lines[j]) - len(lines[j].lstrip()) >= col - 1 \
                    and not pat.match(lines[j]):
                say += ' ' + lines[j].strip()
                j += 1
            if not any(c == cmd for c, _s in out):
                out.append((cmd, first_sentence(say) if say else ''))
            i = j
            continue
        i += 1
    return out


SHELL_OWN = {'PATH', 'HOME', 'PWD', 'OLDPWD', 'IFS', 'OPTARG', 'OPTIND', 'PPID', 'RANDOM', 'LINENO',
             'SECONDS', 'UID', 'EUID', 'USER', 'HOSTNAME', 'SHELL', 'TERM'}


def shell_expanded(text):
    """A shell script's text with what the shell never expands taken out: comments and what is
    between single quotes (an awk program's $NF, for one)."""
    out, i, quote = [], 0, None
    while i < len(text):
        ch = text[i]
        if quote == "'":
            if ch == "'":
                quote = None
            elif ch == '\n':
                out.append(ch)
        elif ch == '\\' and i + 1 < len(text):
            out.append(text[i:i + 2])
            i += 1
        elif quote == '"':
            out.append(ch)
            if ch == '"':
                quote = None
        elif ch == "'":
            quote = "'"
        elif ch == '"':
            quote = '"'
            out.append(ch)
        elif ch == '#' and (i == 0 or text[i - 1] in ' \t\n;'):
            j = text.find('\n', i)
            i = len(text) if j < 0 else j
            continue
        else:
            out.append(ch)
        i += 1
    return ''.join(out)


def environment(text, path):
    """The environment variables a script reads: in Python os.environ's; in shell one it never sets
    itself, or sets only to its own value with a default (VAR=${VAR:-default}) or to what it makes of
    that value (VAR=$(printf '%s' "${VAR:-}" | sed ...), as install.sh takes DESTDIR)."""
    found = []
    if path.suffix == '.py':
        found = re.findall(r"os\.environ(?:\.get\(\s*|\[\s*)['\"]([A-Z][A-Z0-9_]+)['\"]", text)
    elif path.suffix == '.sh':
        code_only = shell_expanded(text)
        own = re.compile(r'(?:^|[\s;&|(])(?:export\s+|local\s+|readonly\s+)?([A-Z][A-Z0-9_]*)=(\S*)', re.M)
        set_here = set()
        for m in own.finditer(code_only):
            line = code_only[m.start(2):].split('\n', 1)[0]
            if not re.match(r'"?\$\{%s:?[-=]' % m.group(1), m.group(2)) and \
                    not re.match(r'\$\(.*\$\{%s(?::?[-=][^}]*)?\}' % m.group(1), line):
                set_here.add(m.group(1))
        for m in re.finditer(r'\bread\s+(?:-\w+\s+)*((?:[A-Z][A-Z0-9_]*\s*)+)', code_only):
            set_here |= set(m.group(1).split())
        set_here |= set(re.findall(r'\bfor\s+([A-Z][A-Z0-9_]*)\s+in\b', code_only))
        for name in re.findall(r'\$\{([A-Z][A-Z0-9_]+)(?::?[-=+?][^}]*)?\}|\$([A-Z][A-Z0-9_]+)\b', code_only):
            n = name[0] or name[1]
            if n not in set_here and n not in SHELL_OWN:
                found.append(n)
    return list(dict.fromkeys(found))


def callers():
    """Who runs what: configd's actions, cron, the boot hooks, devd and pkg, with their text."""
    out = []
    for a in configd_actions():
        out.append(('configd `xgs %s`' % a['section'].replace('.', ' '), a['command']))
    for f in sorted((ROOT / 'src/etc').rglob('*'), key=posix):
        if not f.is_file() or f.suffix in ('.inc',):
            continue
        r = rel(f)
        text = '\n'.join(l for l in f.read_text(encoding='utf-8').split('\n') if not l.lstrip().startswith('#'))
        if '/cron.d/' in r:
            who = 'cron.d/' + f.name
        elif '/rc.syshook.d/' in r:
            who = 'boot hook ' + '/'.join(r.split('/')[-2:])
        elif '/devd/' in r:
            who = 'devd'
        else:
            continue
        out.append((who, text))
    inc = read(PLUGIN_INC)
    for m in re.finditer(r"\['autocron'\]\s*=\s*\[\s*'([^']+)'", inc):
        out.append(("the plugin's cron", m.group(1)))
    for f in sorted((ROOT / 'pkg').glob('*.sh'), key=posix):
        text = '\n'.join(l for l in f.read_text(encoding='utf-8').split('\n') if not l.lstrip().startswith('#'))
        out.append(('pkg ' + f.stem, text))
    for f in sorted((ROOT / 'src/share/pkg/triggers').glob('*'), key=posix):
        out.append(('pkg trigger', f.read_text(encoding='utf-8')))
    return out


def tools():
    who = callers()
    out = []
    for p in tool_files():
        r = rel(p)
        text = p.read_text(encoding='utf-8')
        lines = header_lines(text)
        base = p.stem if p.suffix == '.c' else p.name
        key = r[len('src/opnsense/'):] if r.startswith('src/opnsense/') else base
        run_by = []
        for w, t in who:
            if re.search(r'(?<![\w.-])%s(?![\w.-])' % re.escape(key), t) and w not in run_by:
                run_by.append(w)
        out.append({'file': r, 'base': base, 'what': what_it_is(lines), 'usage': usage(lines, base),
                    'env': environment(text, p), 'run_by': run_by})
    return out


# ---------------------------------------------------------------- the files

def files_for_others():
    rows, missing = [], []
    for p in sorted((ROOT / 'src').rglob('*'), key=posix):
        if not p.is_file():
            continue
        r = rel(p)
        if not any(r.startswith(d) for d in FOR_OTHERS):
            continue
        rule = next((x for x in FILE_RULES if fnmatch.fnmatchcase(r, x[0])), None)
        if rule is None:
            missing.append(r)
            continue
        pattern, dest, reader = rule
        if dest is None:
            continue
        if r.startswith('src/opnsense/'):
            installed = '/usr/local/opnsense/' + r[len('src/opnsense/'):]
        else:
            installed = '/usr/local/' + r[len('src/'):]
        rows.append((installed, r, reader))
    return rows, missing


def template_targets():
    out = []
    base = ROOT / 'src/opnsense/service/templates'
    for t in sorted(base.rglob('+TARGETS*'), key=posix):
        targets = [t] if t.is_file() else sorted(t.glob('*'), key=posix)
        for f in targets:
            folder = f.parent if f.parent.name != '+TARGETS.D' else f.parent.parent
            for line in f.read_text(encoding='utf-8').split('\n'):
                line = line.strip()
                if not line or line.startswith('#') or ':' not in line:
                    continue
                src, dest = line.split(':', 1)
                reader = next((who for d, who in TARGET_READERS if dest.startswith(d)), '')
                out.append((dest, rel(folder / src), reader))
    return out


CRON_FIELDS = ['minute', 'hour', 'day of the month', 'month', 'day of the week']


def cron_jobs(inc):
    """The cron jobs xgs_cron() gives OPNsense: each command and when it runs - its fields as given,
    or, where a field is worked out when the list is made (a time from the settings), saying so."""
    out = []
    for m in re.finditer(r"\['autocron'\]\s*=\s*(\[)\s*'([^']+)'\s*,", inc):
        args, _end = c_args(inc, m.start(1))
        fields = args[1:6]
        given = [re.match(r"'([^']*)'$", f) for f in fields]
        if all(given):
            when = code(' '.join(g.group(1) for g in given))
        else:
            when = 'worked out when the list is made: its %s' % ' and '.join(
                CRON_FIELDS[k] for k, g in enumerate(given) if not g)
        out.append((m.group(2), when))
    return out


def plugin_hooks():
    inc = read(PLUGIN_INC)
    hooks = []
    for m in re.finditer(r'^function xgs_(\w+)\(', inc, re.M):
        if m.group(1) in HOOK_NAMES:
            hooks.append(m.group(1))
    events = []
    cm = re.search(r'function xgs_configure\(\)\s*\{(.*?)\n\}', inc, re.S)
    if cm:
        events = re.findall(r"'(\w+)'\s*=>\s*\[\s*'(\w+)'", cm.group(1))
    crons = cron_jobs(inc)
    syslog = []
    sm = re.search(r"function xgs_syslog\(\)\s*\{(.*?)\n\}", inc, re.S)
    if sm:
        fm = re.search(r"'facility'\s*=>\s*\[(.*?)\]", sm.group(1), re.S)
        if fm:
            syslog = re.findall(r"'([\w-]+)'", fm.group(1))
    return hooks, events, crons, syslog


def runtime_readers():
    rows, bad = [], []
    for path, writer, reader in RUNTIME_READERS:
        if not (ROOT / writer).is_file() or path.rsplit('/', 1)[1] not in read(writer):
            bad.append('%s is not named by %s any more - move or remove its row in RUNTIME_READERS' % (path, writer))
        rows.append((path, writer, reader))
    return rows, bad


# ---------------------------------------------------------------- the page

def page(reviewed):
    problems = []
    ctls = controllers()
    privs = privileges()
    acts = configd_actions()
    out = ['<!-- reviewed: %s -->' % reviewed,
           '# Every interface, as the code has it',
           '',
           '> Written by `tools/interfaces.py` from the sources - do not edit it by hand, run the tool. The',
           '> checks run it with `--check` and fail when this page and the code differ, so an endpoint, an',
           '> action, a sysctl or a script added without this page following it shows up on the pull request.',
           '',
           'What another program, a script or a person can call, read or set on an appliance running os-xgs-npu,',
           'each with the description its own source gives, and the source it is read from. The pages a person',
           'clicks through are [guide/the-pages.md](guide/the-pages.md); what this plugin relies on in OPNsense',
           'itself is [contract.json](../contract.json), checked against every OPNsense release; what the',
           'security of these interfaces rests on is [assurance-case.md](assurance-case.md).',
           '']
    sections = ['The web API', 'configd actions', 'Sysctls', 'Loader tunables', 'Network interfaces',
                'Settings in config.xml', 'Command-line tools', 'Files other software reads']
    out.append('**Contents:** ' + ' &middot; '.join('[%s](#%s)' % (s, anchor(s)) for s in sections))
    out.append('')

    # -------- the web API
    n_actions = sum(len(c['actions']) for c in ctls)
    out += ['## The web API', '',
            '%d endpoints in %d controllers, each at `/api/xgs/<controller>/<endpoint>` on the firewall\'s web GUI,'
            % (n_actions, len(ctls)),
            'called as every OPNsense API call is - with an API key and secret, or from a page of a logged-in',
            "user - and allowed only to a user who holds a privilege that grants it (the controller's line, from",
            '%s). Every answer is JSON.' % link(ACL, 'ACL.xml'),
            '',
            '*Method*: **POST** - anything else is answered with a failure and changes nothing; **GET** - reads',
            'only, and answers any method the same; **GET or POST** - a POST does more than a GET, as its text says.',
            '*Takes*: the fields of a POST, or `/{id}` for a value after the endpoint in the address.',
            '*Runs*: the configd action behind it ([below](#configd-actions)); `…` is a value the request supplies.',
            '']
    for c in ctls:
        paths = ['api/xgs/%s/%s' % (c['name'], a['name']) for a in c['actions']]
        grants = []
        for pname, pats in privs:
            got = [p for p in paths if granted(p, pats)]
            if not got:
                continue
            if len(got) == len(paths):
                grants.append('"%s"' % cell(pname))
            else:
                grants.append('"%s" (%s only)' % (cell(pname), ', '.join('`%s`' % g.rsplit('/', 1)[1] for g in got)))
        out.append('### `/api/xgs/%s/`' % c['name'])
        out.append('')
        if c['what']:
            out.append(cell(c['what'][:1].upper() + c['what'][1:]) + ' ' + link(c['file'], '%sController.php' % ''.join(w.capitalize() for w in c['name'].split('_'))) + '.')
        else:
            out.append(link(c['file']) + '.')
        out.append('')
        if grants:
            out.append('Granted by the privilege%s %s.' % ('s' if len(grants) > 1 else '',
                                                        ' and '.join(grants)))
        else:
            out.append('Granted by **no privilege**: only an administrator may call it.')
        out.append('')
        out.append('| endpoint | method | takes | runs | what it does |')
        out.append('|:---|:---|:---|:---|:---|')
        for a in c['actions']:
            if not a['what']:
                problems.append('%s: %sAction (line %d) has no comment above it saying what it does'
                                % (c['file'], a['name'], a['line']))
            out.append('| `%s` | %s | %s | %s | %s |' % (
                a['name'], a['method'], ', '.join(a['takes']) or '',
                '<br>'.join('`%s`' % x for x in a['configd']), cell(a['what'])))
        out.append('')

    # -------- configd
    used_by = {}
    for c in ctls:
        for a in c['actions']:
            for x in a['configd']:
                used_by.setdefault(x, []).append('%s/%s' % (c['name'], a['name']))
    out += ['## configd actions', '',
            '%d actions, from %s. configd runs them as root for the web API, the boot hooks and the cron'
            % (len(acts), link(ACTIONS, 'actions_xgs.conf')),
            'jobs, and a root shell can run any of them: `configctl xgs status`. configd reads a dot in a',
            'section\'s name as a level, so `[update.status]` is `configctl xgs update status`. *Parameters*',
            "`%s` take the words after the action, in order; *used by* names the endpoints that run it.",
            '',
            '| action | parameters | what it does | runs | used by |',
            '|:---|:---|:---|:---|:---|']
    for a in acts:
        name = 'xgs ' + a['section'].replace('.', ' ')
        if not a['description']:
            problems.append('%s: [%s] has no description: line' % (ACTIONS, a['section']))
        cmd = a['command']
        shown = code(cmd)
        for pm in re.finditer(r'/usr/local/[\w./-]+', cmd):
            repo = installed_to_repo(pm.group(0))
            if repo:
                before, after = cmd[:pm.start()].strip(), cmd[pm.end():].strip()
                shown = ' '.join(x for x in (code(before) if before else '',
                                             '[%s](../%s)' % (code(pm.group(0).rsplit('/', 1)[1]), repo),
                                             code(after) if after else '') if x)
                break
        users = sorted({u for k, v in used_by.items() for u in v
                        if k == name or (k.endswith(' …') and name.startswith(k[:-2] + ' '))})
        out.append('| `%s` | %s | %s | %s | %s |' % (name, code(a['parameters']) if a['parameters'] else '',
                                                    cell(a['description']), shown,
                                                    ', '.join('`%s`' % u for u in users)))
    out.append('')

    # -------- sysctls
    out += ['## Sysctls', '',
            "What the drivers make under each device's node, read with `sysctl` and, where *access* says so,",
            'set with it. Each row is a `SYSCTL_ADD_*` call in the driver, its node followed through the code',
            'that hands it on; a `<name>` is one node for each of a set - each facility, each front port, each',
            "ring - named at run time. *Type* is sysctl's; *temperature (IK)* is tenths of a kelvin, as `sysctl`",
            'prints it in degrees Celsius. Read the descriptions as the drivers\' own: several name the issue or',
            'the page their value comes from.',
            '']
    dynamic = {}
    for drv, what in DRIVERS:
        rows = driver_sysctls(drv)
        dynamic[drv] = rows
        if not rows:
            continue
        unresolved = [r for r in rows if r['path'] is None]
        for r in unresolved:
            problems.append('%s:%d: the node of sysctl "%s" could not be followed' % (r['file'], r['line'], r['name']))
        rows = [r for r in rows if r['path'] is not None]
        for r in rows:
            r['shown'] = '.'.join(display(c) for c in r['path'])
        rows.sort(key=lambda r: (r['shown'], r['file'], r['line']))
        out.append('### `dev.%s.0`, %s' % (drv, what))
        out.append('')
        out.append('%d sysctls from %s; the names below follow `dev.%s.0.`.' % (
            len(rows), ', '.join(link(f, '`%s`' % f.rsplit('/', 1)[1]) for f in sorted({r['file'] for r in rows})), drv))
        out.append('')
        out.append('| `dev.%s.0.` ... | type | access | what it is |' % drv)
        out.append('|:---|:---|:---|:---|')
        for r in rows:
            if not r['desc'] and r['type'] != 'node':
                problems.append('%s:%d: sysctl "%s" has no description' % (r['file'], r['line'], '.'.join(r['path'])))
            out.append('| %s | %s | %s | %s |' % (code(r['shown']), r['type'], r['access'], cell(r['desc'])))
        out.append('')
        static = static_sysctls(drv)
        if static:
            out.append('And at the top of the tree, from %s:' % ', '.join(link(f) for f in sorted({r['file'] for r in static})))
            out.append('')
            out.append('| sysctl | type | access | what it is |')
            out.append('|:---|:---|:---|:---|')
            for r in static:
                out.append('| %s | %s | %s | %s |' % (code('.'.join(r['path'] or ('?', r['name']))), r['type'], r['access'], cell(r['desc'])))
            out.append('')

    # -------- tunables
    apply_php = c_strip(read(APPLY_PHP))     # its code, not what its comments mention
    out += ['## Loader tunables', '',
            'Read by the drivers when they attach, from `/boot/loader.conf`, `/boot/loader.conf.local` or a row',
            'of System: Settings: Tunables. *Set from* names XGS: Settings where that page writes the tunable,',
            "as a row of OPNsense's own Tunables (%s). *Default* is the value the driver starts" % link(APPLY_PHP, 'apply.php'),
            'from where its source gives it as a constant; where the driver works one out, the function that',
            'reads the tunable says how.',
            '',
            '| tunable | default | read by | set from | in |',
            '|:---|:---|:---|:---|:---|']
    def set_from(name):
        return 'XGS: Settings' if re.search(r'(?<![\w.])%s(?![\w.])' % re.escape(name), apply_php) else ''

    for drv, _what in DRIVERS:
        for t in tunables(drv):
            out.append('| `%s` | %s | %s | %s | %s |' % (
                t['name'], code(t['default']) if t['default'] else '', t['where'], set_from(t['name']),
                link(t['file'], '`%s`' % t['file'].rsplit('/', 1)[1])))
        # a sysctl made with CTLFLAG_RWTUN or CTLFLAG_RDTUN is a loader tunable of its own name
        both = [('.'.join(r['path'] or ('?', r['name'])), r) for r in static_sysctls(drv)]
        both += [('dev.%s.0.%s' % (drv, r['shown']), r) for r in dynamic.get(drv, []) if r['path'] is not None]
        for name, r in both:
            if 'tunable' in r['access']:
                out.append('| `%s` | | the sysctl of the same name ([above](#sysctls)) | %s | %s |' % (
                    name, set_from(name), link(r['file'], '`%s`' % r['file'].rsplit('/', 1)[1])))
    out.append('')

    # -------- network interfaces
    hooks, events, crons, syslog = plugin_hooks()
    out += ['## Network interfaces', '',
            "The interfaces the drivers make, by the name the kernel gives them; each name is followed by its",
            'unit number. The plugin declares them to OPNsense in `xgs_devices()` of %s.' % link(PLUGIN_INC, 'xgs.inc'),
            '',
            '| name | driver | made in |',
            '|:---|:---|:---|']
    for name, drv, f in interfaces():
        out.append('| `%sN` | %s | %s |' % (name, drv, link(f, '`%s`' % f.rsplit('/', 1)[1])))
    out.append('')

    # -------- config.xml
    mount, fields = model_fields()
    out += ['## Settings in config.xml', '',
            "Every setting the plugin keeps, at the path config.xml keeps it under (the model's mount,",
            '`%s`), with its field type and the default a new install gets. *What it is* is its label on' % mount,
            'the settings page, whose help says more ([guide/the-pages.md](guide/the-pages.md) shows the page);',
            'for a setting the settings page does not show, *(not on the settings page)*, it is the comment',
            'before it in %s.' % link(MODEL, 'XGS.xml'),
            '',
            '| setting | what it is | type | default | values |',
            '|:---|:---|:---|:---|:---|']
    for f in fields:
        if not f['what']:
            problems.append('%s: %s is not on the settings page and has no comment before it saying what it is'
                            % (MODEL, f['path']))
        out.append('| `%s` | %s | %s | %s | %s |' % (
            f['path'], cell(f['what']) + ('' if f['on_page'] else ' *(not on the settings page)*'), f['type'],
            code(f['default']) if f['default'] else '', ', '.join('`%s`' % v for v in f['values'])))
    out.append('')

    # -------- tools
    tl = tools()
    out += ['## Command-line tools', '',
            'Every script of the repository a person or another program runs: those under `install/` and',
            '`contrib/` from a copy of the repository, and those under `src/opnsense/scripts/`, installed',
            'under `/usr/local/opnsense/scripts/`. *Usage* is what the script\'s own header says, line for line;',
            'a script whose header gives none is run with no arguments by what *runs it*. *Environment* lists',
            'the variables it reads, where it reads any.',
            '']
    groups = [('From a copy of the repository', lambda t: t['file'].startswith(('install/', 'contrib/'))),
              ('Installed on the appliance', lambda t: t['file'].startswith('src/'))]
    for title, keep in groups:
        out.append('### ' + title)
        out.append('')
        out.append('| tool | what it is | usage | environment | runs it |')
        out.append('|:---|:---|:---|:---|:---|')
        for t in tl:
            if not keep(t):
                continue
            if not t['what']:
                problems.append('%s: its header does not say what it is' % t['file'])
            name = t['file'][len('src/opnsense/'):] if t['file'].startswith('src/opnsense/') else t['file']
            use = '<br>'.join(code(c) + (' - ' + cell(s) if s else '') for c, s in t['usage'])
            out.append('| %s | %s | %s | %s | %s |' % (link(t['file'], code(name)), cell(t['what']), use,
                                                      ', '.join('`%s`' % e for e in t['env']),
                                                      ', '.join(t['run_by'])))
        out.append('')

    # -------- files
    rows, missing = files_for_others()
    for m in missing:
        problems.append('%s is installed where other software reads it, and no rule in FILE_RULES says '
                        'what reads it' % m)
    out += ['## Files other software reads', '',
            'What the package installs where another program reads it, and the program. The plugin\'s own',
            'pages, controllers and scripts are left out: nothing but the plugin reads them.',
            '',
            '| installed as | from | read by |',
            '|:---|:---|:---|']
    for installed, r, reader in rows:
        out.append('| `%s` | %s | %s |' % (installed, link(r, '`%s`' % r.rsplit('/', 1)[1]), reader))
    out.append('')
    out += ["What configd's templates write, each time OPNsense or the plugin reloads the template:",
            '',
            '| written to | from | read by |',
            '|:---|:---|:---|']
    for dest, src, reader in template_targets():
        out.append('| `%s` | %s | %s |' % (dest, link(src, '`%s`' % src.rsplit('/', 1)[1]) if (ROOT / src).exists() else '`%s`' % src, reader))
    out.append('')
    out += ['The hooks %s declares, which OPNsense calls: %s.' % (
        link(PLUGIN_INC, 'xgs.inc'), ', '.join('`xgs_%s()` - %s' % (h, HOOK_WHAT.get(h, h)) for h in hooks)), '']
    if events:
        out.append('Its `configure` events: %s.' % ', '.join('`%s` runs `%s()`' % e for e in events))
        out.append('')
    if crons:
        out += ["Its cron jobs, in OPNsense's crontab; *when* is the crontab's fields from the minute on, as",
                'many as the job gives, and each field it does not give is `*`:', '', '| when | command |', '|:---|:---|']
        for cmd, when in crons:
            out.append('| %s | %s |' % (when, code(cmd)))
        out.append('')
    if syslog:
        out.append('Its log tags, which the log page of the XGS section shows: %s.'
                   % ', '.join('`%s`' % s for s in syslog))
        out.append('')
    rr, bad = runtime_readers()
    problems += bad
    out += ['Kept at run time and read by another plugin of the family - so its form is an interface too:', '',
            '| file | written by | read by |', '|:---|:---|:---|']
    for path, writer, reader in rr:
        out.append('| `%s` | %s | %s |' % (path, link(writer, '`%s`' % writer.rsplit('/', 1)[1]), cell(reader)))
    out.append('')
    return '\n'.join(out), problems


def current_mark():
    if PAGE.exists():
        first = PAGE.read_text(encoding='utf-8').split('\n', 1)[0]
        m = MARK.match(first)
        if m:
            return m.group(1)
    return None


def main(argv):
    mark = current_mark()
    if '--check' in argv:
        if mark is None:
            print('docs/interfaces.md does not open with its reviewed date - run tools/interfaces.py')
            return 1
        want, problems = page(mark)
        for p in problems:
            print('interfaces:', p)
        have = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
        if have != want:
            print('docs/interfaces.md is not what tools/interfaces.py writes - run it and commit the result')
            return 1
        if problems:
            return 1
        print('docs/interfaces.md describes every interface as the code has it')
        return 0
    text, problems = page(mark or datetime.datetime.now(datetime.timezone.utc).date().isoformat())
    with open(PAGE, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    for p in problems:
        print('interfaces:', p)
    print('wrote docs/interfaces.md')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
