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
"""Every string the coprocessor's pages show has its Arabic in opnsense-arabic's catalogue.

    tools/check-gui-strings.py [repository]

The strings are the ones OPNsense passes through gettext: lang._() in the views, the labels and
help of the settings form, the menu's and the privileges' names, and gettext() in PHP. A string
added to a page without its Arabic shows up in English on an otherwise Arabic page and nothing
says so - this does, and fails.

The Arabic is in opnsense-arabic's ar_SA.po since 2026-10-22 (its issue 5), the one Arabic
catalogue of the whole GUI, read by tools/arabic_catalogue.py: from a checkout of it when ARABIC_PO
names its ar_SA.po, else from its main branch on GitHub. A string added here needs its Arabic there
first - except from a contributor who does not write Arabic (CONTRIBUTING.md): on a pull request from
a fork and on main, checks.yml sets ARABIC_LATER=1, and a string without Arabic is then a warning on
the pull request and not a failure, listed by opnsense-arabic's "Strings waiting for Arabic" until
its Arabic is there. A pull request from a branch of this repository still fails on one.
"""

import os
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
LATER = os.environ.get('ARABIC_LATER') == '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_catalogue                                                  # noqa: E402


def later(keys):
    """Each string without Arabic as a warning GitHub shows on the pull request, and in its summary."""
    if not LATER:
        return
    for key in keys:
        print('::warning title=Arabic to follow::' +
              key.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A'))
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if keys and summary:
        with open(summary, 'a', encoding='utf-8') as handle:
            handle.write('### Strings waiting for Arabic\n\n' + ''.join('- %s\n' % key for key in keys))


def strings():
    found = {}
    for f in sorted((ROOT / 'src').rglob('*')):
        if not f.is_file():
            continue
        rel = str(f.relative_to(ROOT))
        if f.suffix == '.volt':
            t = f.read_text(encoding='utf-8')
            for s in (re.findall(r"lang\._\('((?:[^'\\]|\\.)*)'\)", t) +
                      re.findall(r'lang\._\("((?:[^"\\]|\\.)*)"\)', t)):
                found.setdefault(s.replace("\\'", "'"), rel)
        elif f.suffix == '.xml' and ('forms' in f.parts or f.name in ('Menu.xml', 'ACL.xml')):
            t = f.read_text(encoding='utf-8')
            for s in re.findall(r'<(?:label|help|name|description)>(.*?)</(?:label|help|name|description)>', t, re.S):
                found.setdefault(' '.join(s.split()), rel)
            for s in re.findall(r'VisibleName="([^"]+)"', t):
                found.setdefault(s, rel)
        elif f.suffix == '.xml' and 'widgets' in f.parts:
            # A dashboard widget's strings: the dashboard controller passes every child of
            # <translations> through gettext. Comments first out: the file's own comment names
            # the element, and would otherwise open a match.
            t = re.sub(r'<!--.*?-->', '', f.read_text(encoding='utf-8'), flags=re.S)
            for block in re.findall(r'<translations>(.*?)</translations>', t, re.S):
                for s in re.findall(r'<(\w+)>([^<]+)</\1>', block):
                    found.setdefault(' '.join(s[1].split()), rel)
        elif f.suffix == '.xml' and 'models' in f.parts:
            # A model's choices: OptionField passes the text of each one through gettext, so the
            # problem reports' modes are shown in the language of the page like any label.
            t = f.read_text(encoding='utf-8')
            for block in re.findall(r'<OptionValues>(.*?)</OptionValues>', t, re.S):
                for s in re.findall(r'<(\w+)>([^<]+)</\1>', block):
                    found.setdefault(' '.join(s[1].split()), rel)
        elif f.suffix in ('.inc', '.php'):
            t = f.read_text(encoding='utf-8', errors='ignore')
            for s in re.findall(r"gettext\('((?:[^'\\]|\\.)*)'\)", t):
                found.setdefault(s.replace("\\'", "'"), rel)
            # A count's words, ngettext('%s association', '%s associations', $n): the catalogue
            # keeps them under the first, with a form for each plural of the language.
            for s in re.findall(r"ngettext\('((?:[^'\\]|\\.)*)',", t):
                found.setdefault(s.replace("\\'", "'"), rel)
    return found


def main():
    used = strings()
    try:
        table = arabic_catalogue.catalogue()
    except (OSError, ValueError) as exc:
        print("opnsense-arabic's catalogue cannot be read: %s" % exc)
        return 1
    missing = [(s, f) for s, f in used.items() if not table.get(s)]
    for s, f in missing:
        print('NEEDS ARABIC (%s): %s' % (f, s[:100]))
    later([s for s, _ in missing])
    if missing and LATER:
        print('%d string(s) without Arabic yet: each shows in English until opnsense-arabic has it.'
              % len(missing))
        return 0
    if missing:
        print("%d string(s) without Arabic. Add each to opnsense-arabic's ar_SA.po first." % len(missing))
        return 1
    print('%d string(s) on the pages, every one with its Arabic.' % len(used))
    return 0


if __name__ == '__main__':
    sys.exit(main())
