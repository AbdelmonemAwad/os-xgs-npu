#!/usr/bin/env python3
#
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
"""Every list of the project's repositories, and every list of appliance models, held to its source.

    python3 tools/check-family.py                    this repository's lists; exit 1 with what differs
    python3 tools/check-family.py --list NAME        print one list of family.json, a name a line
    python3 tools/check-family.py --components PATH  xgs-image-builder's components.list, against the
                                                     image list
    python3 tools/check-family.py --plugin DIR [--member NAME] [--models PATH[:COVER]] ...
                                  [--known-gap NAMES] [--checks] [--source ROOT]
                                                     the models a plugin's files name, against ROOT's;
                                                     and NAME, its repository, one of ROOT's family.json

THE REPOSITORIES are family.json's. Its comment says who is on which list: the problem reporter's parts
(reporter.py, the Problem Reports page, the relay and its setup, docs/problem-reports.md), the Plugins
tab of XGS: Updates (plugins.py and the translations of its labels in updates.volt), XGS: About, the
README's forms table, the site's counts and mirrors (website/worker/index.js) and the site's pages
(its forms page, its plugin pages and cards). Until 2026-12-01 each was written by hand, and they
drifted: os-quota and the three that came with it on 2026-11-20 joined eleven of them, and the eight
plugins merged on 2026-11-30 none; the site's forms page had stayed at the thirteen of 2026-10-25.

THE IMAGE is family.json's image list: what xgs-image-builder's components.list fetches into every
image besides the drivers, and what the image builder's page on the site says every image carries
(website/hooks.py). --components holds the one to the other; a repository is on it only when it has
a page on the site, which the builder's page links to. Until 2026-12-02 that page listed every plugin
with a page, and the thirteen given one that day are in no image.

THE MODELS are website/data/devices.json's: every model of the two families with a driver, from
scripts/xgs/models.py, and every other model of the range (models.py's KNOWN) from
tools/devices-table.py, which writes the file and whose --check says when it is stale - a page for each
whose board the vendor's files describe whole, a row for the rest. The issue forms' Appliance lists,
the site's compatibility choices (website/build.py), the family cards of the site's home page in each
language and the README's families table are held to it:
a model named that the table does not have is an extra, and a model a list must offer and does not
is missing. Which a list must offer is its COVER:

    run             the models the project has run (models.py marks them): the problem forms
    armada          every model of the ARMADA family
    octeontx        every model of the OCTEON TX family
    octeontx2       every model of the OCTEON TX2 family (XGS 4300 to 6580)
    octeontx2-98xx  every model of the OCTEON TX2 98XX family (XGS 7500, 7580, 8500)
    topaz           every model of the TOPAZ family (XGS 88 to 128, no coprocessor)
    gr              every model of the GR family (XGS 2180 to 3380, no coprocessor)
    others          every model with no driver of the project's: the last four together
    lcd             every model with a display on its front, by the vendor's sheet or installer
    all             every model of the table
    none            nothing; what it names must still be in the table

A model is named by its name ("XGS 136", "XGS 2100, 2300 and 3100") or by its assembly number
(AMDA0201-0003), and a whole board by its number alone (AMDA0202, or AMDA0202- in a pattern). A
family's model is offered when its name, one of its variants (XGS 87w) or their assemblies are, or
their board is named whole.

A PLUGIN's lists are its issue forms by default (.github/ISSUE_TEMPLATE/*.yml, each one's Appliance
list, COVER run), and any file it names with --models, read whole: a table it matches appliances by,
say. With --member, the plugin's own repository has to be in family.json: a plugin merged before it is
there is on none of os-xgs-npu's lists, as the eight of 2026-11-30 were. A file that only mentions a
model in passing - "measured on an XGS 3300" - is no list of models, and is not given to --models.
.github/workflows/plugin-family-check.yml runs this for a plugin's checks.yml, against os-xgs-npu's main.

A KNOWN GAP (--known-gap, names joined by commas) is a model a plugin's list is known to miss, or to
name before the table has it: it is printed, and does not fail. It is for a gap found when the list
was first checked, until the table or the plugin is put right; a gap it does not name still fails, and
one that is no longer a gap is printed, so that it can be taken out.

--checks reads the models and the known gaps from the plugin's own .github/workflows/checks.yml, from
its job that calls plugin-family-check.yml, so that os-xgs-npu's checks.yml runs each plugin's check
as the plugin runs it, against a change to the table or to this file before that change reaches main.
"""

import argparse
import ast
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTS = ('parts', 'updates', 'about', 'forms', 'cloned', 'site', 'signing', 'image')
KINDS = ('drivers', 'plugin', 'translation', 'layout', 'theme', 'builder')
COVERS = ('run', 'armada', 'octeontx', 'octeontx2', 'octeontx2-98xx', 'topaz', 'gr', 'others', 'lcd', 'all', 'none')
# The families with a driver, the README's families table names each family by its name.
FAMILY_NAMES = {'armada': 'ARMADA', 'octeontx': 'OCTEON TX', 'octeontx2': 'OCTEON TX2',
                'octeontx2-98xx': 'OCTEON TX2 98XX', 'topaz': 'TOPAZ', 'gr': 'GR'}
GITHUB = 'https://github.com/AbdelmonemAwad/'

# "XGS 136", "XGS 87w", "XGS 2100, 2300, 3100 and 3300", "XGS 2380 / XGS 3180"
# not "XGS 3300, 2026-10-13": a number a dash follows is a date
MODEL = re.compile(r'\bXGS ?(\d{2,4}w?)\b(?!-)((?:(?:,|,? and|,? or| ?/| ?&) ?(?:XGS ?)?\d{2,4}w?\b(?!-))*)')
MORE = re.compile(r'\d{2,4}w?')
# AMDA0202-0004; a board alone, AMDA0202 or AMDA0202- in a pattern, or AMDA0*208- as one matches either
ASSEMBLY = re.compile(r'\bAMDA(?:0\*)?0*(\d{3,4})(?:-(\d{4}))?')


class Problems:
    def __init__(self, known=()):
        self.lines = []
        self.notes = []
        self.known = set(known)
        self.seen = set()

    def gaps(self, names):
        """The names that are no known gap; a known one is kept aside, to be noted, not failed."""
        out = []
        for n in names:
            if n in self.known:
                self.seen.add(n)
            else:
                out.append(n)
        return out

    def differ(self, where, what, have, want, ordered=False):
        """One line for a list that is not its source's: the names it misses and the ones it has extra."""
        have_set, want_set = set(have), set(want)
        missing = [n for n in want if n not in have_set]
        extra = [n for n in have if n not in want_set]
        dupes = sorted({n for n in have if list(have).count(n) > 1})
        parts = []
        if missing:
            parts.append('missing ' + ', '.join(missing))
        if extra:
            parts.append('extra ' + ', '.join(extra))
        if dupes:
            parts.append('twice ' + ', '.join(dupes))
        if not parts and ordered and list(have) != list(want):
            parts.append('in another order than ' + ', '.join(want))
        if parts:
            self.add(where, what, '; '.join(parts))

    def add(self, where, what, text):
        self.lines.append('%s: %s: %s' % (where, what, text))


# ------------------------------------------------------------------------------------- the source

def load_family(root):
    with open(os.path.join(root, 'family.json'), encoding='utf-8') as f:
        return json.load(f)['repositories']


def validate_family(family, problems):
    seen = set()
    for m in family:
        name = m.get('name', '')
        if not re.match(r'^[a-z0-9][a-z0-9-]*$', name):
            problems.add('family.json', 'a name', repr(name))
        if name in seen:
            problems.add('family.json', name, 'listed twice')
        seen.add(name)
        if m.get('kind') not in KINDS:
            problems.add('family.json', name, 'kind %r is not one of %s' % (m.get('kind'), ', '.join(KINDS)))
        if not m.get('title'):
            problems.add('family.json', name, 'no title')
        if m.get('kind') == 'plugin' and m.get('built', True):
            for key in ('scripts', 'what'):
                if not m.get(key):
                    problems.add('family.json', name, 'a built plugin without %s' % key)
        if m.get('kind') in ('translation', 'layout'):
            for key in ('update', 'what'):
                if not m.get(key):
                    problems.add('family.json', name, 'no %s' % key)
        if 'image' in m and not isinstance(m['image'], bool):
            problems.add('family.json', name, 'image %r is not true or false' % (m['image'],))
        elif m.get('image') and (m.get('kind') in ('drivers', 'builder') or not on(m, 'site')):
            problems.add('family.json', name, 'in the image, with no page on the site for the image builder to link to')
    if sum(1 for m in family if m.get('kind') == 'drivers') != 1:
        problems.add('family.json', 'drivers', 'exactly one repository is the drivers')


def on(m, name):
    """Is the repository on the list NAME (family.json's comment)."""
    kind, built = m['kind'], m.get('built', True)
    if name == 'parts':
        return kind == 'drivers' or (kind == 'plugin' and built)
    if name == 'updates':
        return (kind == 'plugin' and built) or kind in ('translation', 'layout')
    if name == 'about':
        return built and kind != 'builder'
    if name == 'forms':
        return built and kind != 'drivers'
    if name == 'cloned':
        return built
    if name == 'site':
        return m.get('site', built and kind != 'drivers')
    if name == 'signing':
        return kind in ('drivers', 'plugin', 'translation', 'layout')
    if name == 'image':
        return m.get('image') is True
    raise KeyError(name)


def members(family, name):
    return [m['name'] for m in family if on(m, name)]


def self_update(m):
    return m.get('update') or '/usr/local/opnsense/scripts/%s/self-update.py' % m['scripts']


def load_models(root):
    """The table: names, assemblies and boards by what they are, from website/data/devices.json."""
    with open(os.path.join(root, 'website', 'data', 'devices.json'), encoding='utf-8') as f:
        data = json.load(f)
    t = {'names': set(), 'assemblies': set(), 'boards': set(), 'run': [], 'pages': {}, 'family_boards': {},
         'others': [], 'driven': set(), 'lcd': []}
    for p in data['pages']:
        page = {'model': p['model'], 'variants': []}
        t['pages'].setdefault(p['family_key'], []).append(page)
        if p.get('driver'):
            t['driven'].add(p['family_key'])
        if p.get('display'):
            t['lcd'].append(page)
        t['family_boards'].setdefault(p['family_key'], set()).add(p['board'])
        for v in p['variants']:
            t['names'].add(v['model'])
            t['assemblies'].add(v['assembly'])
            t['boards'].add(v['assembly'][:8])
            page['variants'].append(v)
            if v.get('run'):
                t['run'].append(v)
    # the expansion modules' assemblies are the table's too, as modules
    t['assemblies'].update(m['assembly'] for m in data.get('modules', []))
    for o in data['others']:
        names = models_in(o['model'])
        for n in names:
            t['names'].add(n)
        # a row whose board is not known has none ('-'): it is offered by its name alone
        a = o['assembly'] if o['assembly'].startswith('AMDA') else ''
        if a:
            t['boards'].add(a[:8])
        if len(a) > 8:
            t['assemblies'].add(a)
        # "XGS 88, 88w" is a model and its variant: either name, the assembly or the board offers it
        row = {'model': names[0] if names else o['model'], 'names': names, 'assembly': a,
               'family_key': o.get('family_key')}
        t['others'].append(row)
        if o.get('display'):
            t['lcd'].append(row)
    return t


# ------------------------------------------------------------------------------------- reading

def models_in(text):
    """The model names a text gives: "XGS 2100, 2300 and 3100" is three."""
    out = []
    for m in MODEL.finditer(text):
        for n in [m.group(1)] + MORE.findall(m.group(2) or ''):
            name = 'XGS ' + n
            if name not in out:
                out.append(name)
    return out


def assemblies_in(text):
    """The assembly numbers a text gives, and the boards it names whole, each as AMDA0201[-0003]."""
    out = []
    for m in ASSEMBLY.finditer(text):
        a = 'AMDA%04d' % int(m.group(1)) + ('-' + m.group(2) if m.group(2) else '')
        if a not in out:
            out.append(a)
    return out


def dropdown(path, ident='appliance'):
    """The options of an issue form's dropdown, None when the form has none by that id. Read by its
    indentation, as GitHub's forms are written, so nothing outside the standard library is needed."""
    with open(path, encoding='utf-8') as f:
        lines = f.read().splitlines()
    for i, line in enumerate(lines):
        if re.match(r'^\s*id:\s*%s\s*$' % re.escape(ident), line):
            break
    else:
        return None
    options, depth = [], None
    for line in lines[i + 1:]:
        if depth is None:
            m = re.match(r'^(\s*)options:\s*$', line)
            if m:
                depth = len(m.group(1))
            elif re.match(r'^\s*-\s+type:', line):
                return None
            continue
        if not line.strip():
            continue
        m = re.match(r'^(\s*)-\s+(.*?)\s*$', line)
        if m and len(m.group(1)) >= depth:
            options.append(m.group(2).strip('"\''))
            continue
        break
    return options


def read(root, rel):
    with open(os.path.join(root, rel), encoding='utf-8', errors='replace') as f:
        return f.read()


def quoted(block):
    return re.findall(r'''['"]([A-Za-z0-9][\w.-]*)['"]''', block)


def block(text, pattern, where, what, problems):
    m = re.search(pattern, text, re.S)
    if not m:
        problems.add(where, what, 'not found')
        return None
    return m.group(1)


def assigned(path, name):
    """A module-level assignment's value as the parser has it, read without running the file."""
    with open(path, encoding='utf-8') as f:
        tree = ast.parse(f.read(), path)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return node.value
    raise KeyError('%s: no %s' % (path, name))


def literal(path, name):
    return ast.literal_eval(assigned(path, name))


def records(path, name, keys):
    """A list of dicts' plain values for KEYS, where the dicts hold more than plain values (reporter.py's
    PARTS carries compiled patterns)."""
    out = []
    for node in assigned(path, name).elts:
        record = {}
        for k, v in zip(node.keys, node.values):
            if isinstance(k, ast.Constant) and k.value in keys:
                record[k.value] = ast.literal_eval(v)
        out.append(record)
    return out


# ------------------------------------------------------------------------------------- models

def covered(page_or_variant, named_models, named_assemblies):
    """Is a variant (or a page, by any of its variants) named by its model, its assembly or its board."""
    if 'names' in page_or_variant:
        # one of the table's others: by one of its names, its assembly or its board
        a = page_or_variant['assembly']
        return any(n in named_models for n in page_or_variant['names']) or bool(a) and (
            a in named_assemblies or a[:8] in named_assemblies)
    variants = page_or_variant.get('variants') or [page_or_variant]
    for v in variants:
        if v['model'] in named_models or v['assembly'] in named_assemblies or v['assembly'][:8] in named_assemblies:
            return True
    return page_or_variant.get('model') in named_models


def known_assembly(a, table):
    return a in table['assemblies'] or (len(a) == 8 and a in table['boards']) or \
        (len(a) > 8 and a[:8] in table['boards'] and not any(x.startswith(a[:8] + '-') for x in table['assemblies']))


def check_models(where, named_models, named_assemblies, covers, table, problems):
    """What a list names against the table: names it has that the table does not, and the models its
    covers ask for that it does not name."""
    extra = [n for n in named_models if n not in table['names']] + \
            [a for a in named_assemblies if not known_assembly(a, table)]
    missing = []
    for cover in covers:
        if cover == 'run':
            missing += [v['model'] for v in table['run'] if not covered(v, named_models, named_assemblies)]
        if cover == 'lcd':
            missing += [x['model'] for x in table['lcd'] if not covered(x, named_models, named_assemblies)]
        if cover == 'all':
            families = sorted(table['pages'])
        elif cover == 'others':
            families = sorted(f for f in table['pages'] if f not in table['driven'])
        else:
            families = [cover]
        for fam in families:
            if fam in table['pages']:
                missing += [p['model'] for p in table['pages'][fam] if not covered(p, named_models, named_assemblies)]
        missing += [o['model'] for o in table['others']
                    if (cover in ('others', 'all') or o['family_key'] == cover) and
                    not covered(o, named_models, named_assemblies)]
    missing = list(dict.fromkeys(missing))
    known = [n for n in missing + extra if n in problems.known]
    missing, extra = problems.gaps(missing), problems.gaps(extra)
    parts = []
    if missing:
        parts.append('missing ' + ', '.join(missing))
    if extra:
        parts.append('not in website/data/devices.json ' + ', '.join(extra))
    if parts:
        problems.add(where, 'models (%s)' % '+'.join(covers), '; '.join(parts))
    if known:
        problems.notes.append('%s: models (%s): known gaps, not failed: %s' % (where, '+'.join(covers), ', '.join(known)))


def check_model_file(root, rel, covers, table, problems):
    """A file's models: an issue form's Appliance list, or a whole file's names and assemblies."""
    path = os.path.join(root, rel)
    if rel.endswith(('.yml', '.yaml')) and '/ISSUE_TEMPLATE/' in '/' + rel.replace(os.sep, '/'):
        options = dropdown(path)
        if options is None:
            return False
        text = '\n'.join(options)
    else:
        text = read(root, rel)
    check_models(rel, models_in(text), assemblies_in(text), covers, table, problems)
    return True


# ------------------------------------------------------------------------------------- this repository

def check_repository(root, problems):
    family = load_family(root)
    validate_family(family, problems)
    by = {m['name']: m for m in family}
    want = {name: members(family, name) for name in LISTS}

    # XGS: Updates' Plugins tab: plugins.py's PLUGINS, and each label's translation in updates.volt
    rel = 'src/opnsense/scripts/xgs/plugins.py'
    plugins = literal(os.path.join(root, rel), 'PLUGINS')
    problems.differ(rel, 'PLUGINS', [p[0] for p in plugins], want['updates'])
    for name, script, what in plugins:
        m = by.get(name)
        if m and on(m, 'updates'):
            if script != self_update(m):
                problems.add(rel, name, 'self-update.py at %s, family.json says %s' % (script, self_update(m)))
            if what != m['what']:
                problems.add(rel, name, 'named %r, family.json says %r' % (what, m['what']))
    rel = 'src/opnsense/mvc/app/views/OPNsense/XGS/updates.volt'
    text = block(read(root, rel), r'const WHAT = \{(.*?)\};', rel, 'WHAT', problems)
    if text is not None:
        pairs = re.findall(r"'([\w-]+)':\s*\"\{\{ lang\._\('((?:[^'\\]|\\.)*)'\) \}\}\"", text)
        problems.differ(rel, 'WHAT', [n for n, _ in pairs], want['updates'])
        for name, what in pairs:
            if name in by and by[name].get('what') != what.replace("\\'", "'"):
                problems.add(rel, name, 'translates %r, family.json says %r' % (what, by[name].get('what')))

    # the problem reporter's parts, and every list of where reports go
    rel = 'src/opnsense/scripts/xgs/reporter.py'
    parts = records(os.path.join(root, rel), 'PARTS', ('name', 'present', 'paths'))
    problems.differ(rel, 'PARTS', [p['name'] for p in parts], want['parts'])
    for p in parts:
        m = by.get(p['name'])
        if m and m['kind'] == 'plugin' and m.get('scripts'):
            here = '/usr/local/opnsense/scripts/' + m['scripts']
            if p.get('present') != here:
                problems.add(rel, p['name'], 'present at %s, family.json says %s' % (p.get('present'), here))
            if '/scripts/%s/' % m['scripts'] not in p.get('paths', ()):
                problems.add(rel, p['name'], 'its paths leave out /scripts/%s/' % m['scripts'])
    for rel, pattern in (('src/opnsense/mvc/app/views/OPNsense/XGS/reports.volt', r'const parts = \[(.*?)\];'),
                         ('relay/worker.js', r'const REPOS = new Set\(\[(.*?)\]\)'),
                         ('relay/setup.mjs', r'export const REPOS = \[(.*?)\];')):
        what = pattern.split(' = ')[0].replace('export ', '')
        text = block(read(root, rel), pattern, rel, what, problems)
        if text is not None:
            problems.differ(rel, what, quoted(text), want['parts'])
    rel = 'docs/problem-reports.md'
    text = block(read(root, rel), r'\| part \| its programs in the logs \| its paths \|\n\|[-|]+\|\n(.*?)\n\n', rel,
                 'the parts table', problems)
    if text is not None:
        problems.differ(rel, 'the parts table', re.findall(r'^\| ([\w-]+) \|', text, re.M), want['parts'])

    # XGS: About
    rel = 'src/opnsense/mvc/app/views/OPNsense/XGS/about.volt'
    problems.differ(rel, 'the repositories', re.findall(re.escape(GITHUB) + r'([\w-]+)"', read(root, rel)),
                    want['about'])

    # the README's forms table, by name and title
    rel = 'README.md'
    text = block(read(root, rel), r'\| plugin \| forms \| \|\n\|[-|]+\|\n(.*?)\n\n', rel, 'the forms table', problems)
    if text is not None:
        rows = re.findall(r'^\| \[([\w-]+)\]\(%s\1\) - ([^|]+?) \|' % re.escape(GITHUB), text, re.M)
        problems.differ(rel, 'the forms table', [n for n, _ in rows], want['forms'])
        for name, title in rows:
            if name in by and by[name]['title'] != title:
                problems.add(rel, name, 'titled %r, family.json says %r' % (title, by[name]['title']))

    # the site: its Worker's lists, and its pages
    rel = 'website/worker/index.js'
    text = read(root, rel)
    for what, pattern in (('CLONED', r'const CLONED = \[(.*?)\];'), ('MIRRORED', r'const MIRRORED = new Set\(\[(.*?)\]\);')):
        found = block(text, pattern, rel, what, problems)
        if found is not None:
            problems.differ(rel, what, quoted(re.sub(r'//[^\n]*', '', found)), want['cloned'])
    site = [n for n in want['site'] if by[n]['kind'] not in ('drivers', 'builder')]
    for rel in ('website/pages/forms.md', 'website/i18n/ar/forms.md'):
        rows = re.findall(r'^\| \[([\w-]+)\]\(%s\1\) - ' % re.escape(GITHUB), read(root, rel), re.M)
        problems.differ(rel, 'the forms table', rows, [n for n in want['site'] if by[n]['kind'] != 'drivers'])
    pages = sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(root, 'website', 'data', 'plugins', '*.json')))
    problems.differ('website/data/plugins', 'the plugin pages', pages, sorted(site))
    for f in sorted(glob.glob(os.path.join(root, 'website', 'i18n', '*.json'))):
        rel = os.path.relpath(f, root).replace(os.sep, '/')
        with open(f, encoding='utf-8') as handle:
            items = (json.load(handle).get('family') or {}).get('items') or []
        problems.differ(rel, 'family.items', [i.get('name') for i in items], site)
    for rel in ['website/pages/project/index.md'] + \
            sorted(os.path.relpath(f, root).replace(os.sep, '/')
                   for f in glob.glob(os.path.join(root, 'website', 'i18n', '*', 'project', 'index.md'))):
        cards = re.findall(r'\*\*\[([\w-]+)\]\(/(?:[a-z]{2}/)?plugins/\1/\)\*\*', read(root, rel))
        problems.differ(rel, 'the plugin cards', cards, site)

    # the models
    table = load_models(root)
    check_model_file(root, '.github/ISSUE_TEMPLATE/appliance.yml', ['all'], table, problems)
    for rel in ('.github/ISSUE_TEMPLATE/problem.yml', '.github/ISSUE_TEMPLATE/measurement.yml'):
        if not check_model_file(root, rel, ['run'], table, problems):
            problems.add(rel, 'Appliance', 'no dropdown with id appliance')
    rel = 'website/build.py'
    try:
        choices = literal(os.path.join(root, rel), 'APPLIANCES')
    except KeyError:
        problems.add(rel, 'APPLIANCES', 'not found')
    else:
        problems.differ(rel, 'APPLIANCES, against appliance.yml\'s Appliance',
                        choices, dropdown(os.path.join(root, '.github/ISSUE_TEMPLATE/appliance.yml')), ordered=True)
    driver = {'npuep': 'armada', 'octep': 'octeontx'}
    for f in sorted(glob.glob(os.path.join(root, 'website', 'i18n', '*.json'))):
        rel = os.path.relpath(f, root).replace(os.sep, '/')
        with open(f, encoding='utf-8') as handle:
            items = (json.load(handle).get('appliances') or {}).get('items') or []
        for item in items:
            fam = driver.get(item.get('driver'))
            if not fam:
                continue
            boards, _, names = (item.get('boards') or '').partition('XGS')
            problems.differ(rel, 'appliances, %s\'s models' % item.get('driver'),
                            ['XGS ' + n for n in MORE.findall(names)], [p['model'] for p in table['pages'][fam]])
            problems.differ(rel, 'appliances, %s\'s boards' % item.get('driver'),
                            ['AMDA' + n for n in re.findall(r'\d{4}', boards)], sorted(table['family_boards'][fam]))
    # the README's families table: each family, its boards and their models - the pages', and the
    # rows' whose board is known
    text = read(root, 'README.md')
    for fam, name in FAMILY_NAMES.items():
        m = re.search(r'^\| \[%s\]\([^)]*\) \| [^|]* \| ([^|]*) \|' % re.escape(name), text, re.M)
        if not m:
            problems.add('README.md', 'the families table', 'no row for %s' % name)
            continue
        rows = [o for o in table['others'] if o['family_key'] == fam]
        problems.differ('README.md', 'the families table, %s\'s models' % name, models_in(m.group(1)),
                        [p['model'] for p in table['pages'].get(fam, [])] + [o['model'] for o in rows])
        problems.differ('README.md', 'the families table, %s\'s boards' % name,
                        sorted(set(a[:8] for a in assemblies_in(m.group(1)))),
                        sorted(table['family_boards'].get(fam, set()) | {o['assembly'][:8] for o in rows if o['assembly']}))


# ------------------------------------------------------------------------------------- a plugin

FAMILY_WORKFLOW = 'plugin-family-check.yml'


def from_checks(plugin):
    """The models and known gaps a plugin's checks.yml gives the job that calls plugin-family-check.yml:
    ([PATH:COVER, ...], 'NAMES'), or ([], '') when it has no such job or gives it nothing. Read by
    indentation, as dropdown() reads a form, so nothing outside the standard library is needed."""
    path = os.path.join(plugin, '.github', 'workflows', 'checks.yml')
    if not os.path.isfile(path):
        return [], ''
    with open(path, encoding='utf-8') as f:
        lines = f.read().splitlines()
    for i, line in enumerate(lines):
        m = re.match(r'^(\s*)uses:\s*\S*/\.github/workflows/%s@\S+\s*$' % re.escape(FAMILY_WORKFLOW), line)
        if m:
            break
    else:
        return [], ''
    job = len(m.group(1))
    values, key, block_at = {}, None, None
    for line in lines[i + 1:]:
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        depth = len(line) - len(line.lstrip())
        if depth < job:
            break
        if block_at is not None and depth >= block_at:
            values[key].append(line.strip())
            continue
        block_at = None
        m = re.match(r'^\s*([\w-]+):\s*(.*?)\s*$', line)
        if not m:
            continue
        if m.group(1) in ('models', 'known_gaps'):
            key = m.group(1)
            if m.group(2) in ('|', '|-', '>', '>-'):
                values[key], block_at = [], depth + 1
            else:
                values[key] = [m.group(2).strip('"\'')]
    models = [v for v in values.get('models', []) if v]
    return models, ', '.join(v for v in values.get('known_gaps', []) if v)


def check_plugin(plugin, source, specs, problems, member=None):
    if member:
        names = [m['name'] for m in load_family(source)]
        if member not in names:
            problems.add('family.json', member, "not one of the family: os-xgs-npu's lists leave it out until "
                         'it is added there, and tools/check-family.py then names each list it joins')
    table = load_models(source)
    if not specs:
        specs = ['.github/ISSUE_TEMPLATE/*.yml:run']
    for spec in specs:
        pattern, _, cover = spec.partition(':')
        covers = [c for c in re.split(r'[,+ ]+', cover or 'none') if c]
        for c in covers:
            if c not in COVERS:
                problems.add(spec, 'cover', '%r is not one of %s' % (c, ', '.join(COVERS)))
                return
        files = sorted(f for f in glob.glob(os.path.join(plugin, pattern), recursive=True) if os.path.isfile(f))
        if not files:
            problems.add(pattern, 'models', 'no such file')
        for f in files:
            check_model_file(plugin, os.path.relpath(f, plugin).replace(os.sep, '/'), covers, table, problems)


def components(path):
    """The names xgs-image-builder's components.list fetches: each line's first word, comments out."""
    with open(path, encoding='utf-8') as f:
        return [line.split()[0] for line in (raw.split('#', 1)[0] for raw in f) if line.strip()]


def check_components(path, source, problems):
    family = load_family(source)
    validate_family(family, problems)
    problems.differ("xgs-image-builder's components.list", 'what every image carries',
                    components(path), members(family, 'image'))


def known_gaps(text):
    return [n.strip() for n in re.split(r'[,\n]+', text or '') if n.strip()]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0],
                                 epilog='check-family.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--list', choices=LISTS, help="print one of family.json's lists")
    ap.add_argument('--plugin', help="a plugin's checkout: check the models its files name")
    ap.add_argument('--models', action='append', default=[], metavar='PATH[:COVER]',
                    help='a file (a glob, under --plugin) whose models to check, and what it must cover')
    ap.add_argument('--known-gap', action='append', default=[], metavar='NAMES',
                    help='with --plugin: models a list may miss, or name before the table has them, '
                         'joined by commas: printed, not failed')
    ap.add_argument('--checks', action='store_true',
                    help="with --plugin: the models and known gaps from the plugin's checks.yml")
    ap.add_argument('--member', metavar='NAME', help='with --plugin: the repository family.json must name')
    ap.add_argument('--components', metavar='PATH',
                    help="xgs-image-builder's components.list: the names it fetches, against the image list")
    ap.add_argument('--source', default=ROOT, help="os-xgs-npu's checkout, the source (default: this one)")
    args = ap.parse_args(argv)
    if args.list:
        print('\n'.join(members(load_family(args.source), args.list)))
        return 0
    models, known = list(args.models), [n for text in args.known_gap for n in known_gaps(text)]
    if args.plugin and args.checks:
        found, gaps = from_checks(args.plugin)
        models += found
        known += known_gaps(gaps)
    problems = Problems(known)
    if args.components:
        check_components(args.components, args.source, problems)
    elif args.plugin:
        check_plugin(args.plugin, args.source, models, problems, args.member)
        for n in known:
            if n not in problems.seen:
                problems.notes.append('known gap %s: no longer a gap, and can be taken out' % n)
    else:
        check_repository(args.source, problems)
    for line in problems.notes:
        print('note: ' + line)
    for line in problems.lines:
        print(line)
    if problems.lines:
        print('%d list(s) differ from their source: family.json for the repositories, '
              'website/data/devices.json for the models' % len(problems.lines))
        return 1
    print("components.list fetches what family.json's image list names" if args.components else
          'the models agree with website/data/devices.json' if args.plugin else
          'every list agrees with family.json and website/data/devices.json')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
