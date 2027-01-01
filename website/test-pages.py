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
a date or an issue's number in an Arabic line in the order it is written, a guide's page in another
language no older than its original, and the user guide's pictures with the tables of their numbers.

    python3 website/test-pages.py        (with website/requirements.txt installed)
"""
import json
import pathlib
import re
import sys
import tempfile

from mkdocs.plugins import EVENTS

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'website'))
import build  # noqa: E402 - website/build.py, beside this file
import hooks  # noqa: E402 - website/hooks.py, beside it too
import plugins  # noqa: E402 - website/plugins.py, and it too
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
        ('a file\'s name and a longer number are no dates', 'fix-2026-11-07 2026-11-071 a#1', 'fix-2026-11-07 2026-11-071 a#1'),
        ('a month, and a date with a letter before it', '\u0645\u0646\u0630 2026-09\u060c \u06482026-11-07',
         '\u0645\u0646\u0630 ' + one % '2026-09' + '\u060c \u0648' + one % '2026-11-07'),
        ('a number and its unit', '\u0646\u062d\u0648 74 MiB \u06484.5 ms \u0648941 Mbit/s.',
         '\u0646\u062d\u0648 ' + one % '74 MiB' + ' \u0648' + one % '4.5 ms' + ' \u0648' + one % '941 Mbit/s' + '.'),
        ('a number with its sign, and a range without one', '\u0648-10 \u0636\u0639\u064a\u0641\u060c 5-10', '\u0648' + one % '-10' + ' \u0636\u0639\u064a\u0641\u060c 5-10'),
        ('a path, from its first stroke to its last', '\u0641\u064a /boot/kernel. \u0648kernel-sources/ \u0648/30',
         '\u0641\u064a ' + one % '/boot/kernel' + '. \u0648' + one % 'kernel-sources/' + ' \u0648' + one % '/30'),
        ('a stroke between two words is none', 'TCP/UDP, IPv4/\u0623\u0648, https://npuforge.org/ar/', 'TCP/UDP, IPv4/\u0623\u0648, https://npuforge.org/ar/'),
        ('a name that ends in a sign', 'SFP+ OPNsense\u00ae', one % 'SFP+' + ' ' + one % 'OPNsense\u00ae'),
        ('a percent stays as it is', '100 % 0.00%', '100 % 0.00%'),
        ('Latin words in the Arabic quotation marks', 'OPNsense \u00abfec\u00bb \u00ab\u0627\u0644\u0639\u062a\u0627\u062f\u00bb \u00abEvery line\u00bb',
         'OPNsense \u00ab' + one % 'fec' + '\u00bb \u00ab\u0627\u0644\u0639\u062a\u0627\u062f\u00bb \u00ab' + one % 'Every line' + '\u00bb'),
        ('a time and its UTC', '\u0627\u0644\u0633\u0627\u0639\u0629 18:36:09 UTC', '\u0627\u0644\u0633\u0627\u0639\u0629 ' + one % '18:36:09 UTC'),
        ('an answer in quotes that ends in a sign', '\u0628\u0639\u0628\u0627\u0631\u0629 "Verification succeeded!"', '\u0628\u0639\u0628\u0627\u0631\u0629 "' + one % 'Verification succeeded!' + '"'),
        ('a link whose words end in a sign, its address as it was', '<a href="/official/">Is your copy official?</a> <a href="/a/">XGS 136</a>',
         '<a href="/official/" dir="ltr">Is your copy official?</a> <a href="/a/">XGS 136</a>'),
        ('words of a page that begin or end with a sign, or begin with a number',
         '<em>!192.168.1.0/24</em> <em>time=</em> <em>uid_</em> <strong>Flash!</strong> <em>100% packet loss</em>',
         '<em dir="ltr">!192.168.1.0/24</em> <em dir="ltr">time=</em> <em dir="ltr">uid_</em> <strong dir="ltr">Flash!</strong> <em dir="ltr">100% packet loss</em>'),
        ('other words in bold or italics are as they were', '<strong>XGS</strong> 136 <em>\u0644\u0627 \u0634\u064a\u0621!</em> <strong>Caddy.</strong>',
         '<strong>XGS</strong> 136 <em>\u0644\u0627 \u0634\u064a\u0621!</em> <strong>Caddy.</strong>')):
    check('Arabic: ' + name, hooks.in_one_piece(given), want)
check('Arabic: no line ends inside a date, an option, or between a value and its unit',
      hooks.kept_whole(one % '2026-11-07' + ' <bdi>334 Mbit/s</bdi> <code>-O</code>'),
      '<bdi dir="ltr" class="nf-day">2026-11-07</bdi> <bdi class="nf-whole">334 Mbit/s</bdi> <code class="nf-whole">-O</code>')
LEFT = one % '#1397' + ' <bdi>931,000</bdi> <bdi>Hardware offloading</bdi> <code>/boot/loader.conf.local</code> <pre><code>mount -u /\n</code></pre>'
check('Arabic: what has no gap, a longer name, a path and a block of code are as they were', hooks.kept_whole(LEFT), LEFT)
# What is put out of sight to the left adds its distance to the width of a page that is read from the right: the
# Arabic contact page was 10,000 pixels too wide, and opened on a phone at a quarter of its size.
CSS = (ROOT / 'website' / 'pages' / 'assets' / 'site.css').read_text(encoding='utf-8')
check('site.css: nothing is put out of sight to one side by its name (inset-inline-start instead)',
      re.findall(r'(?<![\w-])(?:left|right): *-\d{3,}px', CSS), [])
# A drawing that keeps its size on a phone without a box that scrolls makes the whole page as wide as itself: the
# front page was 376 pixels wide on a phone of 360.
check('site.css: a drawing keeps its size on a phone only inside a box that scrolls',
      [rule.strip() for rule in re.findall(r'([^{}]*\.nf-hw-svg[^{}]*)\{[^}]*max-width: none', CSS) if '.nf-hw-scroll' not in rule], [])

# MkDocs takes each name of hooks.py that begins with on_ for one of its events, and stops at one it does not know.
check('hooks.py: each of its on_ functions is an event of MkDocs',
      [name for name in dir(hooks) if name.startswith('on_') and name[3:] not in EVENTS], [])

# A guide's page that is behind its English original carries a warning to its reader (build.py). Nobody else
# was told: seven of them were two months behind.
behind = []
for path in sorted((ROOT / 'website' / 'i18n').glob('*/*/*.md')):
    made = dict(re.findall(r'^(source\w*): *(.*)$', path.read_text(encoding='utf-8').split('\n---\n', 1)[0], re.M))
    if path.parts[-2] in ('guide', 'manual'):
        now = re.match(r'<!-- reviewed: (\d{4}-\d{2}-\d{2}) -->', (ROOT / made['source']).read_text(encoding='utf-8')).group(1)
        if now > made['source_reviewed']:
            behind.append('%s: of %s, and %s is of %s' % ('/'.join(path.parts[-3:]), made['source_reviewed'], made['source'], now))
check('the guides in other languages: no page is behind its English original', behind, [])

# The user guide. A table of numbers belongs to the picture right above it: with a line between the two its
# numbers were plain text that pointed at nothing, on five pages.
GUIDES = {'en': ROOT / 'docs' / 'manual', 'ar': ROOT / 'website' / 'i18n' / 'ar' / 'manual'}
NUMBERS = re.compile(r'^(.*)\n\n\| \| \| \|\n\|[ -]+\|[ -]+\|[ -]+\|\n\| 1 \|', re.M)
shown = {}
for lang, folder in GUIDES.items():
    loose = []
    for path in sorted(folder.glob('*.md')):
        text = path.read_text(encoding='utf-8')
        loose += [path.name for above in NUMBERS.findall(text) if 'images/manual/' not in above]
        shown.setdefault(path.name.replace('README', 'index'), {})[lang] = re.findall(r'images/manual/([\w-]+)/(?:ar/)?([\w-]+\.\w+)\)', text)
    check('the user guide, %s: each table of numbers stands right under its picture' % lang, loose, [])
check('the user guide: both languages have the same pages, with the same pictures in the same order',
      sorted(name for name, of in shown.items() if len(of) < 2 or of['en'] != of['ar']), [])

# Each plugin's page of the site leads to its page of the guide, in its own language where there is one.
for lang, where in (('en', '/docs/manual/'), ('ar', '/ar/manual/'), ('de', '/docs/manual/')):
    words = json.loads((ROOT / 'website' / 'i18n' / (lang + '.json')).read_text(encoding='utf-8'))
    check('plugins, %s: each with a page in the web interface leads to its page of the guide' % lang,
          [p['repo'] for p in plugins.load() if p['menu'] and '](%s' % where not in plugins.page_md(p, words, lang)], [])

HEAD = '<table>\n<thead>\n<tr>\n<th></th>\n<th></th>\n<th></th>\n</tr>\n</thead>\n'
ROW = '<tr>\n<td>%d</td>\n<td><strong>%s</strong></td>\n<td>what it is</td>\n</tr>\n'
GIVEN = ('<p><img alt="A page" src="../../images/manual/a-page/cards.webp" /></p>\n' + HEAD + '<tbody>\n'
         + ROW % (1, 'Link') + ROW % (2, 'NAT') + '</tbody>\n</table>\n')
with tempfile.TemporaryDirectory() as made_up:
    kept, hooks.MANUAL = hooks.MANUAL, pathlib.Path(made_up)
    (hooks.MANUAL / 'a-page').mkdir()
    (hooks.MANUAL / 'a-page' / 'marks.json').write_text(json.dumps({'cards': {
        'en-wide': [[1, 10, 20, 9, 19, 30, 5], [2, 50, 20, 49, 19, 30, 5]], 'en-phone': [[1, 10, 8, 9, 7, 80, 4]]}}))
    for kind, width, height in (('', 1300, 900), ('-dark', 1300, 900), ('-phone', 430, 1700), ('-phone-dark', 430, 1700)):
        (hooks.MANUAL / 'a-page' / ('cards%s.webp' % kind)).write_bytes(
            b'RIFF\0\0\0\0WEBPVP8X' + bytes(8) + (width - 1).to_bytes(3, 'little') + (height - 1).to_bytes(3, 'little'))
    got = hooks.guide(GIVEN)
    check('a guide\'s picture: one for each look, each with one for a phone, and their sizes',
          re.findall(r'(?:srcset|src)="\.\./\.\./images/manual/a-page/([\w-]+)\.webp" width="(\d+)" height="(\d+)"', got),
          [('cards-phone-dark', '430', '1700'), ('cards-dark', '1300', '900'), ('cards-phone', '430', '1700'), ('cards', '1300', '900')])
    check('its numbers stand on it, those of the wide picture and those of the phone\'s',
          [(form, re.findall(r'class="nf-mark" data-n="(\d)"', marks)) for form, marks in
           re.findall(r'nf-guide__marks--(\w+)">(.*?)</span>', got)], [('wide', ['1', '2']), ('phone', ['1'])])
    check('its table is tied to it, without the empty head', re.findall(r'<table[^>]*>|<thead>|data-nf-guide="\d"', got),
          ['data-nf-guide="1"', '<table class="nf-keys" data-nf-keys="1">'])
    check('the row that a phone\'s picture has no number for says so, and no other',
          re.findall(r'<tr data-n="(\d)"( class="nf-away")?>', got), [('1', ''), ('2', ' class="nf-away"')])
    check('a table that is no picture\'s is one of facts', 'class="nf-facts"' in hooks.guide(GIVEN.replace('<table>', '<p>Between</p>\n<table>')), True)
    none = HEAD + '<tbody>\n' + ROW % (1, 'Link') + '</tbody>\n</table>\n'
    check('a page of the guide without a picture has its tables of facts too, and another page keeps its own',
          [re.findall(r'<table[^>]*>|<thead>', hooks.guide(none, ours)) for ours in (True, False)],
          [['<table class="nf-facts">'], ['<table>', '<thead>']])
    hooks.MANUAL = kept

print('%d checks, %d failed' % (checks, failures))
sys.exit(1 if failures else 0)
