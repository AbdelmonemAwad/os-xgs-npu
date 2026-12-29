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
"""What the built pages say, where a hand could get it wrong: every section of the menu with an icon of
its own, an appliance's completion in each language's way of writing it and equal to the English page's,
and a date or an issue's number in an Arabic line in the order it is written.

    python3 website/test-pages.py        (with website/requirements.txt installed)
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'website'))
import build  # noqa: E402 - website/build.py, beside this file
import hooks  # noqa: E402 - website/hooks.py, beside it too
import project_pages  # noqa: E402 - website/project_pages.py, and it too

failures = 0
checks = 0


def check(name, got, want):
    global failures, checks
    checks += 1
    if got != want:
        failures += 1
        print('FAIL %s\n  got:  %r\n  want: %r' % (name, got, want))
    else:
        print('ok   %s' % name)


def stops(call, *args):
    try:
        call(*args)
    except SystemExit as e:
        return str(e)
    return None


CONFIG = (ROOT / 'website' / 'mkdocs.yml').read_text(encoding='utf-8')
ICONS = re.search(r'\n  tab_icons:\n((?:    - .*\n)+)', CONFIG).group(1).count('\n')
SECTIONS = ['nav:'] + ['  - Section %d: page.md' % n for n in range(ICONS)]
check('as many icons as sections: the build goes on', stops(build.icon_for_each_tab, CONFIG, SECTIONS), None)
check('a page inside a section needs no icon',
      stops(build.icon_for_each_tab, CONFIG, SECTIONS + ['      - Page: page.md']), None)
check('a section more than icons: the build stops, and says both numbers',
      stops(build.icon_for_each_tab, CONFIG, SECTIONS + ['  - Another: page.md']),
      'mkdocs.yml has %d tab_icons and the menu %d sections' % (ICONS, ICONS + 1))

PAGE = 'before-you-install.md'
ENGLISH = (ROOT / 'docs' / 'guide' / PAGE).read_text(encoding='utf-8')
for name in ('XGS 3300', 'XGS 136'):
    said = re.search(r'\*\*%s: ([\d.]+)%%\*\*' % name, ENGLISH).group(1)
    check('%s: the English page has its table\'s figure' % name, project_pages.completion(name, '0.0%'), said + '%')
    for path in sorted((ROOT / 'website' / 'i18n').glob('*/guide/' + PAGE)):
        lang = path.parts[-3]
        form = json.loads((ROOT / 'website' / 'i18n' / (lang + '.json')).read_text(encoding='utf-8'))['before']['completion']
        got = build.WEIGHED_MARK.sub(lambda m: project_pages.completion(m.group(1), form), path.read_text(encoding='utf-8'))
        check('%s: the page in %s takes the same figure' % (name, lang),
              said in got.replace(',', '.') and '<!-- weighed: %s -->' % name not in got, True)

one = '<bdi dir="ltr">%s</bdi>'
for name, given, want in (
        ('a date after a word', '\u0645\u0646\u0630 2026-11-07.', '\u0645\u0646\u0630 ' + one % '2026-11-07' + '.'),
        ('a date in brackets, and one after Latin letters', '(2026-11-07) PHP2Shell (2026-10-21)',
         '(' + one % '2026-11-07' + ') PHP2Shell (' + one % '2026-10-21' + ')'),
        ("an issue's number, and not its address", '<a href="/issues/1397#c-2026-11-07">#1397</a>',
         '<a href="/issues/1397#c-2026-11-07">' + one % '#1397' + '</a>'),
        ('a release\'s number, at the end of a sentence too', '\u0623\u062d\u062f\u062b \u0645\u0646 0.2.0-alpha.1.3. 0.2.0-beta, 0.2.0-rc.1',
         '\u0623\u062d\u062f\u062b \u0645\u0646 ' + one % '0.2.0-alpha.1.3' + '. ' + one % '0.2.0-beta' + ', ' + one % '0.2.0-rc.1'),
        ('a release\'s tag and a number alone are as they were', 'v0.2.0-alpha.1 26.7.11 1.0.15', 'v0.2.0-alpha.1 26.7.11 1.0.15'),
        ('code is as it was', '<code>2026-11-07 #12</code><pre><span>#13</span></pre>',
         '<code>2026-11-07 #12</code><pre><span>#13</span></pre>'),
        ('what a page isolates itself is as it was', '<bdi dir="ltr">2026-11-07</bdi>', '<bdi dir="ltr">2026-11-07</bdi>'),
        ('a file\'s name and a longer number are no dates', 'fix-2026-11-07 2026-11-071 a#1', 'fix-2026-11-07 2026-11-071 a#1')):
    check('Arabic: ' + name, hooks.in_one_piece(given), want)

print('%d checks, %d failed' % (checks, failures))
sys.exit(1 if failures else 0)
