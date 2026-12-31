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
"""
Every XGS model: the models with a driver in a short table in the README, under its families table;
every other model in docs/guide/families-and-hardware.md, where the README points; and the data the
site's pages are written from - its home page's table, the page that lists every model, and a page for
each model (website/devices.py).

The two families with a driver are read from scripts/xgs/models.py, the table the drivers, the bring-up
and the first boot's assignment use; what a page says beyond the ports is tools/device_facts.py's,
each fact with where it was read; the families without a driver are restated below from the vendor's
board file for each assembly (xgs-bsp/data), which is where models.py's rows come from too. Nothing is
written twice: this writes the README between its markers, the families page between its own and
website/data/devices.json, and --check fails when any of them is not what it would write. Until
2026-12-20 the README carried all three tables; the two of the models with no driver moved to the
families page then, word for word, and the README says how many there are and links them.

    python3 tools/devices-table.py           write all three
    python3 tools/devices-table.py --check   say what is stale, exit 1 if anything is
"""

import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
README = os.path.join(ROOT, 'README.md')
FAMILIES_PAGE = os.path.join(ROOT, 'docs', 'guide', 'families-and-hardware.md')
DATA = os.path.join(ROOT, 'website', 'data', 'devices.json')
SITE = 'https://npuforge.org'
GH = 'https://github.com/AbdelmonemAwad/os-xgs-npu'
START, END = '<!-- devices: written by tools/devices-table.py -->', '<!-- /devices -->'
WORK_START, WORK_END = '<!-- models back at work: written by tools/devices-table.py -->', '<!-- /models back at work -->'
OTHERS_START, OTHERS_END = '<!-- every other model: written by tools/devices-table.py -->', '<!-- /every other model -->'
# Where the families page takes the block when it has no markers yet: before its hardware section.
OTHERS_BEFORE = '\n## \U0001f5a5\ufe0f Hardware'

spec = importlib.util.spec_from_file_location('models', os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs', 'models.py'))
models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(models)
spec = importlib.util.spec_from_file_location('device_facts', os.path.join(HERE, 'device_facts.py'))
facts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(facts)

FAMILY = {k: v[0] for k, v in models.FAMILIES.items()}
DRIVER = {k: v[1] for k, v in models.FAMILIES.items()}
# The families in the order the pages, the README and the site list them: the two with a driver, then
# the coprocessor families without one, then the boards without a coprocessor.
ORDER = ['armada', 'octeontx', 'octeontx2', 'octeontx2-98xx', 'topaz', 'gr']
# The module bays of the boards with a driver, as their board files list them.
BAYS = {'AMDA0202': 'A'}


def sockets(ports):
    """'8 RJ45, 2 SFP, 2 SFP+' - the front ports by socket, in the order RJ45 first."""
    count = {}
    for p in ports:
        count[p['socket']] = count.get(p['socket'], 0) + 1
    order = ['RJ45', 'SFP', 'SFP+', 'SFP28', 'QSFP', 'QSFP28']
    for p in ports:
        if p['socket'] not in order:
            sys.exit('%s: a socket the tables do not know: %s' % (p['label'], p['socket']))
    return ', '.join('%d %s' % (count[s], s) for s in order if s in count)


def slug(model):
    return model.lower().replace(' ', '-')


def wiring(assembly):
    """The board's switch, the coprocessor's link to it and the ports on the coprocessor's own MACs
    (device_facts.BOARDS): the board's entry, and over it the assembly's where it has one."""
    return dict(facts.BOARDS[assembly.split('-')[0]], **facts.BOARDS.get(assembly, {}))


def page_ports(assembly):
    """The model's ports as models.py has them, each told its speed, what it is on and between."""
    board = assembly.split('-')[0]
    mine = wiring(assembly)['own']
    speeds = dict(facts.SPEED.get(board, {}), **facts.SPEED.get(assembly, {}))
    ports = models.ports(assembly)
    # A MAC and a PHY only for the ports models.py puts on the coprocessor's own MACs, and the facts
    # have to name those same ports, or nothing is written. Until 2026-11-06 they were taken by label
    # whatever models.py said, and the XGS 2100's and 2300's F1 and F2 were written on the switch's
    # ports 9 and 10 and on the XGS 3300's QLM5 and QLM6, behind its 88X5113, at once (the review's
    # D15).
    on_macs = sorted(p['label'] for p in ports if p['attach'].startswith('coprocessor MAC'))
    if sorted(mine) != on_macs:
        sys.exit("%s (%s): tools/device_facts.py puts %s on the coprocessor's own MACs, models.py %s" % (
            models.MODELS[assembly][0], assembly, ', '.join(sorted(mine)) or 'nothing', ', '.join(on_macs) or 'nothing'))
    out = []
    for p in ports:
        own = mine.get(p['label'])
        m = re.match(r'switch port (\d+)', p['attach'])
        out.append({
            'label': p['label'], 'socket': p['socket'], 'speed': speeds.get(p['label'], '1G'),
            'device': p['device'], 'tag': '0x%04x' % p['tag'],
            'switch_port': int(m.group(1)) if m else None,
            'mac': own[0] if own else None, 'phy': own[1] if own else None,
            'poe': p['label'] in facts.POE.get(board, ()), 'bypass': p['label'] in facts.BYPASS.get(board, ()),
        })
    return out


def owner(model):
    """Where an owner of the model has written that it runs with this project (device_facts.OWNERS), or None."""
    if model not in facts.OWNERS:
        return None
    where, number, date = facts.OWNERS[model]
    return {'number': number, 'url': '%s/%s/%d' % (GH, where, number), 'date': date}


def pages():
    """A page a model: the wired model with its Wi-Fi twin, each of them with its own state - the two
    families with a driver from models.py's table, and then every model of the others that the
    vendor's board files describe whole (nodriver_pages)."""
    groups = {}
    order = sorted(models.MODELS, key=lambda a: (models.MODELS[a][1] != 'armada',
                                                 int(re.sub(r'\D', '', models.MODELS[a][0].split(' ')[1])), a))
    for a in order:
        model = models.MODELS[a][0]
        groups.setdefault(model[:-1] if model.endswith('w') else model, []).append(a)
    out = []
    for base, assemblies in groups.items():
        first = next(a for a in assemblies if models.MODELS[a][0] == base)
        _, family, _, run = models.MODELS[first]
        board = first.split('-')[0]
        wired = wiring(first)
        ports = page_ports(first)
        side, layout, modelled_on = facts.PANELS[base]
        physical = facts.PHYSICAL.get(base)
        out.append({
            'slug': slug(base), 'model': base, 'run': run,
            'variants': [{'model': models.MODELS[a][0], 'assembly': a, 'run': models.MODELS[a][3],
                          'owner': owner(models.MODELS[a][0])} for a in assemblies],
            'family': FAMILY[family], 'family_key': family, 'driver': DRIVER[family], 'wan': models.wan(first),
            'board': board, 'platform': facts.PLATFORM[board],
            'chip': models.chip(first), 'chip_parts': facts.CHIP_PARTS.get(models.chip(first)),
            'switch': wired['switch'], 'uplink': list(wired['uplink']), 'slot': wired.get('slot'),
            'count': len(ports), 'sockets': sockets(ports), 'ports': ports,
            'panel': {'side': side, 'layout': layout, 'modelled_on': modelled_on, 'modelled_on_slug': slug(modelled_on) if modelled_on else None},
            'host': facts.HOSTS.get(base), 'link': facts.LINK[family],
            'physical': physical, 'display': bool(physical and physical.get('display')),
            'vendor': [{'source': s, 'figures': f} for s, f in facts.VENDOR.get(base, [])],
            'photo': facts.PHOTOS.get(base),
            'module_bay': {'bays': facts.BAYS_FIT[base][0], 'modules': [slug(a) for a in facts.BAYS_FIT[base][1]]}
                          if base in facts.BAYS_FIT else None,
            'host_bay': {'source': facts.HOST_BAY[base][0], 'items': facts.HOST_BAY[base][1]} if base in facts.HOST_BAY else None,
        })
    return out + nodriver_pages()


def nodriver_ports(spec):
    """A model's ports without a driver, as its board file has them: no interface and no tag, only what
    each is on - the host's own controller, the host processor's switch, the board's switch or the
    coprocessor's own port - and the PHY between."""
    out = []
    for p in spec:
        out.append({'label': p['label'], 'socket': p['socket'], 'speed': p['speed'], 'device': None, 'tag': None,
                    'switch_port': p['n'] if p['attach'] == 'switch' else None,
                    'attach': p['attach'], 'index': p['n'] if p['attach'] != 'switch' else None,
                    'mac': None, 'phy': p['phy'], 'poe': False, 'bypass': p['bypass']})
    return out


PANEL_PARTS = ('|', '//', 'lcd', 'com', 'usb', 'mgmt', 'bay')


def panel_labels(layout):
    """The ports a panel's layout shows, each once it should be."""
    out = []
    for tok in layout.split():
        if tok in PANEL_PARTS or tok.startswith(('led:', 'bay:', 'empty:')):
            continue
        out += [label for label in tok.split('/') if label != '-']
    return out


def nodriver_pages():
    """The families without a driver: a page for each model whose board the vendor's files describe
    whole (device_facts.NODRIVER), named and keyed as models.py's KNOWN has it, its Wi-Fi twin with it."""
    out = []
    bases = sorted(facts.NODRIVER, key=lambda m: (ORDER.index(facts.NODRIVER[m]['family']), int(m.split(' ')[1])))
    for base in bases:
        f = facts.NODRIVER[base]
        family = f['family']
        stems = sorted((s for s, k in models.KNOWN.items() if k[0] in (base, base + 'w')), key=lambda s: s.endswith('W'))
        variants = []
        for s in stems:
            model, fam, assembly, cls = models.KNOWN[s]
            if fam != family:
                sys.exit('%s: tools/device_facts.py says %s, models.py %s' % (model, family, fam))
            variants.append({'model': model, 'assembly': assembly, 'class': cls, 'system_version': s + 'r', 'run': False})
        board = variants[0]['assembly'].split('-')[0]
        ports = nodriver_ports(f['ports'])
        side, layout = facts.NODRIVER_PANELS[base]
        if sorted(panel_labels(layout)) != sorted(p['label'] for p in ports):
            sys.exit('%s: its panel shows %s, its board file has %s' % (
                base, ', '.join(sorted(panel_labels(layout))), ', '.join(sorted(p['label'] for p in ports))))
        chip = models.chip(variants[0]['assembly']) if models.FAMILIES[family][2] else None
        switch = f.get('switch')
        physical = facts.PHYSICAL.get(base)
        out.append({
            'slug': slug(base), 'model': base, 'run': False, 'variants': variants,
            'family': FAMILY[family], 'family_key': family, 'driver': None, 'coprocessor': models.FAMILIES[family][2],
            'wan': f.get('wan'), 'board': board, 'platform': f.get('platform'),
            'chip': chip, 'chip_parts': None,
            'switch': switch[0] if switch else None, 'switches': switch[1] if switch else 0, 'uplink': None,
            'slot': f.get('bays'),
            'count': len(ports), 'sockets': sockets(ports), 'ports': ports,
            'panel': {'side': side, 'layout': layout, 'modelled_on': None, 'modelled_on_slug': None, 'drawn_from': 'grid'},
            'host': facts.HOSTS.get(base), 'link': facts.LINK.get(family),
            'physical': physical, 'display': f['display'],
            'vendor': [{'source': s, 'figures': fig} for s, fig in facts.VENDOR.get(base, [])],
            'photo': None,
            'module_bay': ({'bays': facts.BAYS_FIT[base][0], 'modules': [slug(a) for a in facts.BAYS_FIT[base][1]]}
                           if base in facts.BAYS_FIT else ({'bays': f['bays'], 'modules': None} if f.get('bays') else None)),
            'host_bay': {'source': facts.HOST_BAY[base][0], 'items': facts.HOST_BAY[base][1]} if base in facts.HOST_BAY else None,
        })
    return out


def modules():
    """Every module the vendor's board files describe: its ports as they are numbered in bay A, the
    appliances whose datasheet lists it, and how far this project has gone with it - fitted and run
    here, added untested (it fits a model the drivers know, whose coprocessor names a module's ports
    itself), or no driver yet (it fits only the larger families)."""
    driven = {m[0] for m in models.MODELS.values()}
    paged = {p['model'] for p in pages()}
    out = []
    for assembly, (name, vendor_name, kind, ports) in facts.MODULES.items():
        fits = [{'model': m, 'bays': bays, 'slug': slug(m) if m in paged else None, 'driven': m in driven}
                for m, (bays, listed) in facts.BAYS_FIT.items() if assembly in listed]
        run_on = facts.MODULES_RUN.get(assembly)
        state = 'run' if run_on else ('rnd' if any(f['driven'] for f in fits) else 'none')
        shown = [{'label': 'A%d' % p['n'], 'socket': p['socket'], 'speed': p['speed'], 'phy': p['phy'],
                  'poe': p['poe'], 'bypass': p['bypass']} for p in sorted(ports, key=lambda p: p['n'])]
        out.append({'slug': slug(assembly), 'assembly': assembly, 'name': name, 'vendor_name': vendor_name, 'kind': kind,
                    'ports': shown, 'count': len(shown), 'sockets': sockets(shown),
                    'phys': sorted({p['phy'] for p in shown if p['phy']}), 'fits': fits, 'run_on': run_on, 'state': state})
    return out


def others():
    """The models without a page yet, of the families without a driver, each with what is not known that
    keeps it here (device_facts.SUMMARY)."""
    known = {k[0]: k for k in models.KNOWN.values()}
    for fam, m, a, c, p, b, d, u in facts.SUMMARY:
        if known.get(m, (None, None, None))[1:3] != (fam, a):
            sys.exit('%s: tools/device_facts.py says %s, %s; models.py %s' % (m, fam, a, known.get(m)))
    return [{'family': FAMILY[fam], 'family_key': fam, 'model': m, 'assembly': a or '-', 'class': known[m][3],
             'chip': c or '?', 'ports': p or '?', 'bays': b or '?', 'display': d, 'unknown': u}
            for fam, m, a, c, p, b, d, u in facts.SUMMARY]


UNKNOWN = {'assembly': 'its board', 'chip': 'its coprocessor', 'path': 'what each port is on',
           'ports': 'which ports', 'family': 'its family'}


def state_cell(page):
    """The state of a page's models: run here, run by an owner with a link to the owner's words, or added and
    untested - the models of one page told apart by their numbers where their states differ."""
    if not page['driver']:
        return 'no driver'
    run = [v for v in page['variants'] if v['run']]
    owned = [v for v in page['variants'] if not v['run'] and v['owner']]
    rest = [v['model'].split(' ')[1] for v in page['variants'] if not v['run'] and not v['owner']]
    if not run and not owned:
        return 'added, untested'
    cell = ['**run here**'] if run else []
    if owned:
        links = ', '.join('%s[#%d](%s)' % ('' if v is page['variants'][0] else v['model'].split(' ')[1] + ' ',
                                           v['owner']['number'], v['owner']['url']) for v in owned)
        cell.append('run by %s (%s)' % ('an owner' if len(owned) == 1 else 'owners', links))
    if rest:
        cell.append('%s: added, untested' % ', '.join(rest))
    return '; '.join(cell) if owned else '%s%s' % (cell[0], ' (%s)' % cell[1] if rest else '')


def readme_row(p):
    names = ', '.join([('**%s**' % v['model']) if v['run'] else v['model'] for v in p['variants'][:1]] +
                      [('**%s**' % v['model'].split(' ')[1]) if v['run'] else v['model'].split(' ')[1] for v in p['variants'][1:]])
    boards = ', '.join([p['variants'][0]['assembly'] + (p['variants'][0].get('class') or '')] +
                       [v['assembly'].split('-')[1] for v in p['variants'][1:]])
    return '| [%s](%s/devices/%s/) | %s | `%s` | %s | %d: %s | %s |' % (
        names, SITE, p['slug'], p['family'], boards, p['chip'] or 'none',
        p['count'], p['sockets'], state_cell(p))


NUMBERS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen '
           'sixteen seventeen eighteen nineteen').split()
TENS = {2: 'twenty', 3: 'thirty', 4: 'forty', 5: 'fifty', 6: 'sixty', 7: 'seventy', 8: 'eighty', 9: 'ninety'}


def in_words(n):
    """A count as the README writes one: 'sixteen', 'twenty-one'; a hundred and more as digits."""
    if n < 20:
        return NUMBERS[n]
    if n < 100:
        return TENS[n // 10] + ('-' + NUMBERS[n % 10] if n % 10 else '')
    return str(n)


def readme_block():
    out = [START, '',
           '### Every model', '',
           'The two families with a driver, model by model - the table the drivers and the first boot read '
           '([`models.py`](src/opnsense/scripts/xgs/models.py), [front-ports-by-model.md](docs/families/front-ports-by-model.md)). '
           '**Run here** is an appliance this project has been run on. **Run by an owner** is a model whose '
           'owner runs one with this project and has said so, where the link leads. Every other model is '
           '**added, untested**: from the vendor\'s board files and device trees, with nobody\'s word yet that '
           'it runs. Neither of the two is in this project\'s lab: each installs, its status page says so, and '
           'its first boot checks its ports against what its coprocessor reports '
           '([portcheck.py](src/opnsense/scripts/xgs/portcheck.py)). **Each model has a page on the site** - '
           'its ports drawn where they sit, the board drawn, every port\'s path, the vendor\'s figures - '
           '[every model on npuforge.org](%s/devices/).' % SITE, '',
           '| model | family | board | coprocessor | front ports | state |',
           '|---|---|---|---|---|---|']
    every = pages()
    out += [readme_row(p) for p in every if p['driver']]
    out += ['', 'Every other model of the range - %s with a page, %s waiting for one: '
            '[families-and-hardware.md](docs/guide/families-and-hardware.md#every-other-model) · '
            '[npuforge.org/devices](%s/devices/).' % (
                in_words(len([p for p in every if not p['driver']])), in_words(len(others())), SITE),
            '', END]
    return '\n'.join(out)



def at_work():
    """How many models with a driver have run with this project, here or at an owner who said so."""
    return sum(1 for p in pages() if p['driver'] for v in p['variants'] if v['run'] or v['owner'])


def work_block():
    """The badge with that count, under the README's picture of an appliance that goes back to work."""
    n = at_work()
    return '\n'.join([WORK_START, '  <a href="#every-model"><img alt="models back at work: %d" src="https://img.shields.io/badge/'
                      'models%%20back%%20at%%20work-%d-2ea44f.svg?style=flat-square"></a>' % (n, n), WORK_END])


def others_block():
    """The models with no driver, on the families page: the two tables the README carried until
    2026-12-20, word for word, their links pointed from docs/guide."""
    models_py = '../../src/opnsense/scripts/xgs/models.py'
    out = [OTHERS_START, '',
           '## Every other model', '',
           '*Moved here from the [README](../../README.md#every-model) on 2026-12-20, word for word; the README '
           'keeps the models with a driver. [tools/devices-table.py](../../tools/devices-table.py) writes both, '
           'from [`models.py`](%s) and [tools/device_facts.py](../../tools/device_facts.py).*' % models_py, '',
           'Every other model of the range, by its family. This project names one by its system version when '
           'it is installed on it, and installs nothing there ([`models.py`](%s), '
           '`KNOWN`). Each whose board the vendor\'s files describe whole has a page too, from those files alone - '
           'the board with its class letter where two models share one:' % models_py, '',
           '| model | family | board | coprocessor | front ports | state |',
           '|---|---|---|---|---|---|']
    out += [readme_row(p) for p in pages() if not p['driver']]
    out += ['', 'And the ones a page waits for, for what is not known of them:', '',
            '| family | model | board | coprocessor | front ports | module bays | not known |',
            '|---|---|---|---|---|:-:|---|']
    for r in others():
        out.append('| %s | %s | %s | %s | %s | %s | %s |' % (
            r['family'], r['model'], ('`%s`' % r['assembly']) if r['assembly'] != '-' else '-', r['chip'], r['ports'],
            r['bays'], ', '.join(UNKNOWN[u] for u in r['unknown'])))
    out += ['', OTHERS_END]
    return '\n'.join(out)


def data():
    return {'pages': pages(), 'at_work': at_work(), 'others': others(), 'modules': modules(), 'sources': facts.SOURCES, 'metrics': facts.METRICS}


def between(text, start, end, block, anchor, where):
    """TEXT with BLOCK between its markers, or put before ANCHOR when it has none yet."""
    if start in text and end in text:
        return text[:text.index(start)] + block + text[text.index(end) + len(end):]
    if anchor not in text:
        sys.exit('%s: neither the markers nor the line they go before' % where)
    return text.replace(anchor, '\n' + block + '\n' + anchor, 1)


def write_or_check(check):
    stale = []
    for path, rel, start, end, block, anchor in (
            (README, 'README.md', START, END, readme_block(), '\nWhat has run on which board, and why there are two drivers'),
            (README, 'README.md', WORK_START, WORK_END, work_block(), '\n## At a glance'),
            (FAMILIES_PAGE, 'docs/guide/families-and-hardware.md', OTHERS_START, OTHERS_END, others_block(), OTHERS_BEFORE)):
        text = open(path, encoding='utf-8').read()
        new = between(text, start, end, block, anchor, rel)
        if new != text:
            stale.append(rel)
            if not check:
                open(path, 'w', encoding='utf-8', newline='\n').write(new)
    body = json.dumps(data(), indent=1, ensure_ascii=False) + '\n'
    old = open(DATA, encoding='utf-8').read() if os.path.exists(DATA) else ''
    if body != old:
        stale.append('website/data/devices.json')
        if not check:
            os.makedirs(os.path.dirname(DATA), exist_ok=True)
            open(DATA, 'w', encoding='utf-8', newline='\n').write(body)
    return stale


def main(argv):
    check = '--check' in argv
    stale = write_or_check(check)
    if check and stale:
        print('not what tools/devices-table.py writes: ' + ', '.join(stale))
        return 1
    print(('written: ' + ', '.join(stale)) if stale and not check else 'the device tables are current')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
