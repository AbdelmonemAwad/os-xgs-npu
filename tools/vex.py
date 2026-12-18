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
"""Write docs/advisories.openvex.json, an OpenVEX document, from docs/advisories.md.

    python3 tools/vex.py            write it
    python3 tools/vex.py --check    exit 1 if the file is not what this would write

docs/advisories.md checks each published vulnerability in other people's code against the appliances:
which part runs the affected code, whether anything can reach it, what was tried. The same decisions
are published for tools to read as OpenVEX (https://openvex.dev, v0.2.0), and the page is where they are
made: the file is written from it, never by hand, and the docs check runs --check, so the two cannot
say different things.

What is read from the page:

  * its first table, | advisory | in short | checked | result |: one row an advisory, the advisory a
    link to its section ([CVE-2026-98432](#cve-2026-98432)). The advisory's name, what it is in short
    (the vulnerability's description) and the day it was checked (the statement's timestamp).
  * in each advisory's section (## CVE-...), under a heading that ends in "VEX statement", a table
    | field | value | with these rows:

        status          not_affected, affected, fixed or under_investigation
        justification   for not_affected, one of OpenVEX's five (JUSTIFICATIONS)
        component       the part that carries the vulnerable code: a purl or a CPE in backticks, several
                        separated by commas - the statement's subcomponents of PRODUCT
        impact          why it does not affect the appliances - required for not_affected
        action          what an owner should do - required for affected

A row this does not know, an advisory in the first table with no statement, a section (## ...) with no
row in the first table - every section of the page is an advisory, so none is left out of the document -
a status or a justification OpenVEX does not have: each is said, and nothing is written. Markdown in a
cell (`code`, *emphasis*, [a link](...)) is written as its plain text.

The document's version and dates are kept as the file has them while what it says stays the same, so
--check does not depend on the day it runs. Written saying something else - a statement, or a field of
the document - its version goes up by one and last_updated is the time of writing (--now gives it, for
the tests); the first one written is version 1, its timestamp the time of writing.

The checks workflow runs --check on every pull request, and tools/test-vex.py on made-up pages.
"""
import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'docs/advisories.md'
OUT = 'docs/advisories.openvex.json'
REPO = 'https://github.com/AbdelmonemAwad/os-xgs-npu'
DOC_ID = 'https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/main/' + OUT
CONTEXT = 'https://openvex.dev/ns/v0.2.0'
AUTHOR = 'Abdelmonem Awad <security@npuforge.org>'
ROLE = 'developer of os-xgs-npu'
TOOLING = 'tools/vex.py, from %s' % PAGE
# What every statement is about: this project, as it runs on the appliances the page names. A purl of
# the github type is written in lower case: its owner and its name are not case sensitive.
PRODUCT = 'pkg:github/abdelmonemawad/os-xgs-npu'
ORIGIN = 'vex.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)'

STATUSES = ('not_affected', 'affected', 'fixed', 'under_investigation')
JUSTIFICATIONS = ('component_not_present', 'vulnerable_code_not_present', 'vulnerable_code_not_in_execute_path',
                  'vulnerable_code_cannot_be_controlled_by_adversary', 'inline_mitigations_already_exist')
FIELDS = ('status', 'justification', 'component', 'impact', 'action')
SUMMARY_HEAD = ('advisory', 'in short', 'checked', 'result')
CVE = re.compile(r'^CVE-\d{4}-\d{4,}$')
DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')
LINK = re.compile(r'(?<!!)\[([^\]]*)\]\(([^)\s]*)\)')
CODE = re.compile(r'`([^`]*)`')
EMPHASIS = re.compile(r'(\*\*|\*|__)(\S(?:.*?\S)?)\1')
COMPONENT = re.compile(r'^(?:pkg:[a-z][a-z0-9.+-]*/\S+|cpe:2\.3:\S+|cpe:/\S+)$')
TIME = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$')


class PageError(Exception):
    pass


def plain(cell):
    """A table cell's Markdown as plain text: links by their text, code and emphasis by their content.
    What is inside a code span is kept as it is - a CPE's asterisks are not emphasis."""
    parts = CODE.split(cell)
    for k in range(0, len(parts), 2):
        parts[k] = EMPHASIS.sub(lambda m: m.group(2), LINK.sub(lambda m: m.group(1), parts[k]))
    return re.sub(r'\s+', ' ', ''.join(parts)).strip()


def cells(line):
    line = line.strip()
    if not (line.startswith('|') and line.endswith('|')):
        return None
    return [c.strip() for c in line[1:-1].split('|')]


def tables(lines):
    """Every table in lines: (the line number of its head, its head's cells, its rows' cells)."""
    out = []
    i = 0
    while i < len(lines):
        head = cells(lines[i])
        rule = cells(lines[i + 1]) if i + 1 < len(lines) else None
        if head and rule and all(re.match(r'^:?-+:?$', c) for c in rule):
            rows = []
            j = i + 2
            while j < len(lines) and cells(lines[j]) is not None:
                rows.append(cells(lines[j]))
                j += 1
            out.append((i + 1, head, rows))
            i = j
        else:
            i += 1
    return out


def sections(lines):
    """{advisory: (first line, its lines)} for each '## ' section."""
    out = {}
    starts = [n for n, line in enumerate(lines) if line.startswith('## ')]
    for k, n in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        out[lines[n][3:].strip()] = (n + 1, lines[n:end])
    return out


def summary(lines):
    """[(name, in short, checked)] from the page's first table, in its order."""
    for _, head, rows in tables(lines):
        if tuple(c.lower() for c in head) == SUMMARY_HEAD:
            break
    else:
        raise PageError('%s: no table headed | %s |' % (PAGE, ' | '.join(SUMMARY_HEAD)))
    out = []
    for row in rows:
        if len(row) != len(SUMMARY_HEAD):
            raise PageError('%s: a row of the first table has %d cells, not %d: %s'
                            % (PAGE, len(row), len(SUMMARY_HEAD), ' | '.join(row)))
        name = plain(row[0])
        if not name:
            raise PageError('%s: a row of the first table names no advisory' % PAGE)
        checked = plain(row[2])
        if not DAY.match(checked):
            raise PageError('%s: %s was checked on "%s", not a day (YYYY-MM-DD)' % (PAGE, name, checked))
        try:
            datetime.date.fromisoformat(checked)
        except ValueError:
            raise PageError('%s: %s was checked on %s, a day that does not exist' % (PAGE, name, checked))
        out.append((name, plain(row[1]), checked))
    names = [n for n, _, _ in out]
    for name in names:
        if names.count(name) > 1:
            raise PageError('%s: %s is in the first table more than once' % (PAGE, name))
    return out


def statement_table(name, first, lines):
    """The fields of the advisory's VEX statement table, as written."""
    at = None
    for n, line in enumerate(lines):
        if line.startswith('### ') and line.rstrip().lower().endswith('vex statement'):
            at = n
            break
    if at is None:
        raise PageError('%s: the section %s has no "### ... VEX statement" heading' % (PAGE, name))
    end = next((n for n in range(at + 1, len(lines)) if lines[n].startswith('#')), len(lines))
    found = tables(lines[at + 1:end])
    if not found or [c.lower() for c in found[0][1]] != ['field', 'value']:
        raise PageError('%s:%d: the VEX statement of %s has no | field | value | table'
                        % (PAGE, first + at, name))
    fields = {}
    for row in found[0][2]:
        if len(row) != 2:
            raise PageError('%s: a row of the VEX statement of %s has %d cells: %s'
                            % (PAGE, name, len(row), ' | '.join(row)))
        key = plain(row[0]).lower()
        if key not in FIELDS:
            raise PageError('%s: the VEX statement of %s has a row "%s"; the rows are %s'
                            % (PAGE, name, key, ', '.join(FIELDS)))
        if key in fields:
            raise PageError('%s: the VEX statement of %s has the row "%s" twice' % (PAGE, name, key))
        fields[key] = row[1]
    return fields


def statement(name, short, checked, fields):
    """One OpenVEX statement, checked against what OpenVEX asks of its status."""
    status = plain(fields.get('status', ''))
    if status not in STATUSES:
        raise PageError('%s: the status of %s is "%s"; OpenVEX has %s' % (PAGE, name, status, ', '.join(STATUSES)))
    justification = plain(fields.get('justification', ''))
    impact = plain(fields.get('impact', ''))
    action = plain(fields.get('action', ''))
    if justification and justification not in JUSTIFICATIONS:
        raise PageError('%s: the justification of %s is "%s"; OpenVEX has %s'
                        % (PAGE, name, justification, ', '.join(JUSTIFICATIONS)))
    if justification and status != 'not_affected':
        raise PageError('%s: %s gives a justification, which only not_affected takes' % (PAGE, name))
    if status == 'not_affected' and not impact:
        raise PageError('%s: %s is not_affected and says no impact: why it does not affect the appliances'
                        % (PAGE, name))
    if status == 'affected' and not action:
        raise PageError('%s: %s is affected and says no action: what an owner should do' % (PAGE, name))
    components = [plain(c) for c in fields.get('component', '').split(',') if plain(c)]
    if not components:
        raise PageError('%s: the VEX statement of %s names no component' % (PAGE, name))
    for c in components:
        if not COMPONENT.match(c):
            raise PageError('%s: the component "%s" of %s is neither a purl (pkg:...) nor a CPE (cpe:...)'
                            % (PAGE, c, name))
    vulnerability = {}
    if CVE.match(name):
        vulnerability['@id'] = 'https://www.cve.org/CVERecord?id=%s' % name
    vulnerability['name'] = name
    if short:
        vulnerability['description'] = short
    out = {
        'vulnerability': vulnerability,
        'timestamp': '%sT00:00:00Z' % checked,
        'products': [{'@id': PRODUCT, 'subcomponents': [{'@id': c} for c in components]}],
        'status': status,
    }
    if justification:
        out['justification'] = justification
    if impact:
        out['impact_statement'] = impact
    if action:
        out['action_statement'] = action
    out['status_notes'] = 'Checked on %s against the appliances; what runs the code, whether it can be reached ' \
                          'and what was tried: %s/blob/main/%s#%s' % (checked, REPO, PAGE, anchor(name))
    return out


def anchor(heading):
    """GitHub's anchor for a heading."""
    text = re.sub(r'[^\w\- ]', '', plain(heading).lower())
    return text.replace(' ', '-')


def statements(text):
    """Every statement the page makes, in the order of its first table."""
    lines = text.split('\n')
    rows = summary(lines)
    secs = sections(lines)
    out = []
    for name, short, checked in rows:
        if name not in secs:
            raise PageError('%s: %s is in the first table and has no section "## %s"' % (PAGE, name, name))
        first, body = secs[name]
        out.append(statement(name, short, checked, statement_table(name, first, body)))
    listed = set(n for n, _, _ in rows)
    for title, (first, body) in secs.items():
        if title in listed:
            continue
        has = any(line.startswith('### ') and line.rstrip().lower().endswith('vex statement') for line in body)
        if has:
            raise PageError('%s:%d: the section %s has a VEX statement and no row in the first table'
                            % (PAGE, first, title))
        raise PageError('%s:%d: the section %s has no row in the first table: every section of the page is '
                        'an advisory, with its row and its VEX statement' % (PAGE, first, title))
    return out


def document(stmts, meta):
    """The whole document, meta the version and dates."""
    doc = {'@context': CONTEXT, '@id': DOC_ID, 'author': AUTHOR, 'role': ROLE, 'timestamp': meta['timestamp']}
    if meta.get('last_updated'):
        doc['last_updated'] = meta['last_updated']
    doc['version'] = meta['version']
    doc['tooling'] = TOOLING
    doc['statements'] = stmts
    return doc


def dump(doc):
    return json.dumps(doc, indent=2, ensure_ascii=False) + '\n'


def kept_meta(old):
    """The version and dates of the file as it is, or None if it has none that can be kept."""
    if not isinstance(old, dict):
        return None
    version, timestamp, last = old.get('version'), old.get('timestamp'), old.get('last_updated')
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        return None
    if not isinstance(timestamp, str) or not TIME.match(timestamp):
        return None
    if last is not None and (not isinstance(last, str) or not TIME.match(last)):
        return None
    meta = {'version': version, 'timestamp': timestamp}
    if last:
        meta['last_updated'] = last
    return meta


def read_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return None


def build(page_text, old_text, now):
    """(the text to write, what changed: 'new', 'changed' or None)."""
    stmts = statements(page_text)
    old = None
    if old_text is not None:
        try:
            old = json.loads(old_text)
        except ValueError:
            old = None
    meta = kept_meta(old)
    if meta is None:
        return dump(document(stmts, {'version': 1, 'timestamp': now})), 'new'
    text = dump(document(stmts, meta))
    if text == old_text:
        return text, None
    if content(json.loads(text)) == content(old):
        # the same document, only its text not this tool's: written again, its version and dates kept
        return text, 'changed'
    meta = {'version': meta['version'] + 1, 'timestamp': meta['timestamp'], 'last_updated': now}
    return dump(document(stmts, meta)), 'changed'


def content(doc):
    """The document without its version and dates: what a new version is for."""
    return {k: v for k, v in doc.items() if k not in ('version', 'timestamp', 'last_updated')}


def check(page_text, old_text):
    """What is wrong with the file against the page: a list of lines, empty when nothing is."""
    stmts = statements(page_text)
    if old_text is None:
        return ['%s is missing: run python3 tools/vex.py' % OUT]
    try:
        old = json.loads(old_text)
    except ValueError as error:
        return ['%s is not JSON (%s): run python3 tools/vex.py' % (OUT, error)]
    meta = kept_meta(old)
    if meta is None:
        return ['%s has no version and timestamp this can keep: run python3 tools/vex.py' % OUT]
    if old.get('statements') != stmts:
        return ['%s does not say what %s says: run python3 tools/vex.py and commit both' % (OUT, PAGE)]
    if dump(document(stmts, meta)) != old_text:
        return ['%s is not as python3 tools/vex.py writes it: run it' % OUT]
    return []


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], epilog=ORIGIN,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='exit 1 if the file is not what this would write')
    ap.add_argument('--root', default=ROOT, help='the tree (default: this repository)')
    ap.add_argument('--now', help='the time of writing, YYYY-MM-DDTHH:MM:SSZ (default: now, UTC)')
    a = ap.parse_args(argv)
    if a.now and not TIME.match(a.now):
        ap.error('--now takes YYYY-MM-DDTHH:MM:SSZ')
    page, out = os.path.join(a.root, PAGE), os.path.join(a.root, OUT)
    with open(page, encoding='utf-8') as f:
        page_text = f.read()
    old_text = read_json(out)
    try:
        if a.check:
            problems = check(page_text, old_text)
            for p in problems:
                print(p)
            if not problems:
                print('%s says what %s says' % (OUT, PAGE))
            return 1 if problems else 0
        text, what = build(page_text, old_text, a.now or utc_now())
    except PageError as error:
        print(error)
        return 1
    if what is None:
        print('%s is current' % OUT)
        return 0
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('%s written (%s)' % (OUT, what))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
