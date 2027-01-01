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
"""MkDocs hooks for npuforge.org.

The pages are written for GitHub, and GitHub's Markdown differs from Python-Markdown's in a few
places the pages use. Here those are made to read the same: a list straight after a line of text
starts a list, and GitHub's alerts (> [!NOTE]) become admonitions. The rest gives the templates
what they need: the home page's words from website/i18n/, the language switch, the release, and
the edit link of a page gathered from somewhere other than website/pages/. A link to the page of a
plugin that has none yet goes to its repository (plugins.fallback).
"""
import datetime
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from urllib.parse import urljoin


HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anniversary  # noqa: E402 - website/anniversary.py, beside this file
import devices  # noqa: E402 - website/devices.py, beside it too
import plugins  # noqa: E402 - website/plugins.py, and it too
GH = 'https://github.com/AbdelmonemAwad/os-xgs-npu'
ITEM = re.compile(r'\s*(?:[-*+]|\d+[.)])\s')
ALERT = re.compile(r'^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$')
ALERT_KIND = {'NOTE': 'note', 'TIP': 'tip', 'IMPORTANT': 'info', 'WARNING': 'warning', 'CAUTION': 'danger'}
NOT_A_HEADING = re.compile(r' {0,3}#{1,6}[^\s#]')

catalogues = {}
# The plugins that have a page (a file in website/data/plugins/), read once.
plugin_pages = set()
# English, then the languages build.py builds a site of its own for (its LANGS), in the order the
# language switch lists them; a language is shown when its catalogue is in website/i18n/.
LANGS = ['en', 'ar', 'de', 'es', 'fr', 'tr', 'ru', 'ja']


def home_of(lang):
    return '/' if lang == 'en' else '/%s/' % lang


def on_config(config):
    for p in sorted((HERE / 'i18n').glob('*.json')):
        catalogues[p.stem] = json.loads(p.read_text(encoding='utf-8'))
    # The home page's cards of the plugins lead to their pages; one with no page yet, to its repository.
    plugin_pages.update(plugins.repos())
    for cat in catalogues.values():
        for item in cat.get('family', {}).get('items', []):
            item['link'] = plugins.fallback_link(item.get('link'), plugin_pages)
    config.extra['alternate'] = [
        {'name': catalogues[lang]['meta']['language'], 'link': home_of(lang), 'lang': lang,
         'locale': catalogues[lang]['meta'].get('locale', lang)}
        for lang in LANGS if lang in catalogues
    ]
    config.extra['release'] = os.environ.get('NPUFORGE_RELEASE', '')
    try:
        config.extra['facts'] = json.loads(os.environ.get('NPUFORGE_FACTS') or '{}')
    except ValueError:
        config.extra['facts'] = {}
    # When those facts were read, in the milliseconds the browser counts in: a page puts them in the
    # reader's session in place of any written before this build (main.html, 2026-10-29).
    config.extra['facts_at'] = int(time.time() * 1000)
    # The home page's repositories and their counts, as build.py read them from GitHub.
    try:
        config.extra['repos'] = json.loads(os.environ.get('NPUFORGE_REPOS') or '{}')
    except ValueError:
        config.extra['repos'] = {}
    config.extra['t'] = catalogues.get('en', {})
    # What every image carries, for the image builder's page (overrides/build.html): the plugins of
    # family.json's image list - xgs-image-builder's components.list, held to it by
    # tools/check-family.py - in the order their own page lists them. One with a page and no place in
    # the image is installed on its own, and is not on it.
    image = plugins.in_image()
    config.extra['image_contents'] = [
        {'repo': p['repo'], 'title': p['title'], 'icon': p['icon'], 'group': p['group']}
        for p in sorted(plugins.load(), key=lambda p: p['order']) if p['repo'] in image]
    # Every model, as tools/devices-table.py writes it from scripts/xgs/models.py and tools/device_facts.py -
    # the home page's table; devices.py writes the pages from the same file.
    try:
        config.extra['devices'] = json.loads((HERE / 'data' / 'devices.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        config.extra['devices'] = {}
    # The half hour of the release check, minute by minute, for the home page's drawing of it.
    try:
        config.extra['check'] = json.loads((HERE / 'data' / 'release-check.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        config.extra['check'] = {}
    # Which models an owner runs - a report that ticks something working - as build.py found them.
    try:
        owners = json.loads((HERE / '.build' / 'owners.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        owners = {}
    for p in config.extra['devices'].get('pages', []):
        p['owner'] = owners.get(p['slug'])
    # The anniversary's drawing over the home page, for its week alone.
    config.extra['anniversary'] = {
        lang: anniversary.home(catalogues[lang]['devices'])
        for lang in LANGS if 'devices' in catalogues.get(lang, {})} if anniversary.shown() else {}
    # The home page's picture, the two appliances run here drawn, in each language's words.
    config.extra['hero'], config.extra['life'] = {}, {}
    if config.extra['devices'].get('pages'):
        for lang in LANGS:
            base = home_of(lang).rstrip('/')
            if lang in catalogues and 'devices' in catalogues[lang]:
                config.extra['hero'][lang] = devices.hero_svg(config.extra['devices'], catalogues[lang]['devices'], base)
                config.extra['life'][lang] = devices.life_svg(config.extra['devices'], catalogues[lang]['devices'])
                lcd = ((catalogues[lang].get('appliances') or {}).get('lab') or {}).get('lcd')
                config.extra.setdefault('units', {})[lang] = {
                    p['slug']: devices.unit_svg(p, catalogues[lang]['devices'], base,
                                                lcd='OPNsense' if p['slug'] == 'xgs-3300' else lcd,
                                                lit=devices.UNIT_LIT.get(p['model']), layout=UNIT_LAYOUT.get(p['slug']))
                    for p in config.extra['devices']['pages'] if p['model'] in devices.UNIT_LIT}
    return config


# The lab's fronts, one under the other on the home page: drawn to one width, so that they come out at one scale.
FRONT_1U = ('lcd | com usb mgmt | F2/F1 F4/F3 | Port2/Port1 Port4/Port3 gap:8 Port6/Port5 Port8/Port7 | '
            'slot:A*71 slot:B*71')
FRONT_2U = ('lcd | com usb mgmt | slot:C*230 // F2/F1 F4/F3 gap:8 F6/F5 F8/F7 gap:106 | '
            'Port2/Port1 Port4/Port3 gap:8 Port6/Port5 Port8/Port7 | slot:A*90 slot:B*90')
UNIT_LAYOUT = {'xgs-5500': FRONT_2U, 'xgs-4300': FRONT_1U, 'xgs-4500': FRONT_1U}


def github_markdown(markdown):
    out, fence, prev = [], None, ''
    lines = markdown.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        mark = re.match(r'(`{3,}|~{3,})', stripped)
        if fence:
            if mark and stripped.startswith(fence):
                fence = None
            out.append(line)
            i += 1
            continue
        if mark:
            fence = mark.group(1)
        alert = ALERT.match(line)
        if alert:
            body = []
            i += 1
            while i < len(lines) and lines[i].startswith('>'):
                body.append(lines[i][1:][1:] if lines[i].startswith('> ') else lines[i][1:])
                i += 1
            if out and out[-1].strip():
                out.append('')
            out.append('!!! %s' % ALERT_KIND[alert.group(1)])
            out.append('')
            out += [('    ' + b) if b.strip() else '' for b in body]
            out.append('')
            prev = ''
            continue
        # GitHub makes a heading of a line of #s only when a space follows them; Python-Markdown
        # makes one of "#165 open for a week" too - a wrapped line that starts with an issue's number.
        if NOT_A_HEADING.match(line):
            line = re.sub(r'^( {0,3})#', r'\1\\#', line)
        # GitHub lets a list interrupt a paragraph; Python-Markdown wants a blank line first.
        if (ITEM.match(line) and prev.strip() and not ITEM.match(prev) and not prev.startswith((' ', '\t'))
                and not prev.lstrip().startswith(('|', '#', '>', '<', '!!!'))):
            out.append('')
        out.append(line)
        prev = line
        i += 1
    return '\n'.join(out)


# ------------------------------------------------------------------- official source and credit
#
# The short notice (2026-12-02) in a red frame, the theme's triangle with an exclamation mark at its
# start, at the top of its own page (pages/notice.md and its translations), where a line
# "<!-- rights -->" stands for it. Its words are each catalogue's "rights"; the header and the footer
# of every page link the page with the same catalogue's label (overrides/partials/header.html,
# footer.html), and the page "Before you install" names it.

RIGHTS_MARK = re.compile(r'^<!-- rights -->$', re.M)
_icons = {}


def theme_icon(name):
    """One of the theme's own icons, as its SVG (material/templates/.icons/<name>.svg)."""
    if name not in _icons:
        import material
        path = pathlib.Path(material.__file__).resolve().parent / 'templates' / '.icons' / (name + '.svg')
        _icons[name] = path.read_text(encoding='utf-8').strip()
    return _icons[name]


def rights_block(lang):
    """The short notice in the language's words, as HTML, or '' where its catalogue has none."""
    cat = catalogues.get(lang) or catalogues.get('en', {})
    r = cat.get('rights')
    if not r:
        return ''
    esc = html.escape
    return ('<aside class="nf-rights" role="note" dir="%s" lang="%s">'
            '<span class="nf-rights__icon" aria-hidden="true">%s</span>'
            '<div class="nf-rights__text"><p><strong>%s</strong> %s</p></div></aside>'
            % (esc(cat.get('meta', {}).get('dir', 'ltr')), esc(lang), theme_icon('material/alert'),
               esc(r['title']), esc(r['text'])))


def on_page_markdown(markdown, page, config, files):
    if RIGHTS_MARK.search(markdown):
        block = rights_block(page.meta.get('lang', 'en'))
        markdown = RIGHTS_MARK.sub(lambda m: block, markdown)
    return github_markdown(plugins.fallback(markdown, plugin_pages))


def on_page_context(context, page, config, nav):
    if page.meta.get('edit_url'):
        page.edit_url = page.meta['edit_url']
    else:
        page.edit_url = GH + '/edit/main/website/pages/' + page.file.src_uri
    # A page that is another's opening (a measurement's news post) names that page as the one to index.
    if page.meta.get('canonical'):
        page.canonical_url = page.meta['canonical']
    lang = page.meta.get('lang', 'en')
    context['t'] = catalogues.get(lang, catalogues.get('en', {}))
    context['lang'] = lang
    context['seo'] = seo(page, config, lang)
    return context


# ------------------------------------------------------------------------------ for search engines
#
# What a search engine reads about a page beyond its words: a description of its own, the day it
# last changed, the picture it leads with, the same page in the other languages, and the structured
# data (schema.org, as JSON-LD) that says what it is. main.html writes them into the page's head;
# build.py makes each language's sitemap from what is recorded here.

SITE = 'https://npuforge.org'
ROOT = HERE.parent
TAG = re.compile(r'<[^>]+>')
FIRST_P = re.compile(r'<p>(.*?)</p>', re.S)
FIRST_IMG = re.compile(r'<img [^>]*src="([^"]+)"')
dates = {}          # repository path -> its last commit, ISO 8601 with the zone; 'wiki:' + page for the wiki's
english_of = {}     # a translated page's path -> the English page's path
versions = {}       # an English page's path -> {language: that page's path in it}, English included
recorded = {}       # canonical URL -> {lastmod, lang, alternates}, for build.py's sitemap


def git_dates():
    """Every file's last commit time, in one pass over the history (the workflow checks it out whole)."""
    if dates:
        return
    try:
        out = subprocess.run(['git', 'log', '--format=@%cI', '--name-only', '--no-renames'], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return
    day = ''
    for line in out.splitlines():
        if line.startswith('@'):
            day = line[1:]
        elif line and line not in dates:
            dates[line] = day
    # The story's pages are the wiki's; build.py says where its checkout is.
    wiki = os.environ.get('NPUFORGE_WIKI')
    if wiki and os.path.isdir(wiki):
        try:
            out = subprocess.run(['git', 'log', '--format=@%cI', '--name-only', '--no-renames'], cwd=wiki,
                                 capture_output=True, text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            return
        for line in out.splitlines():
            if line.startswith('@'):
                day = line[1:]
            elif line.endswith('.md') and 'wiki:' + line[:-3] not in dates:
                dates['wiki:' + line[:-3]] = day


def translations():
    """The pages that exist in more than one language: the models', the modules', the plugins', the
    status and the releases pages, which build.py writes in every language, and each translated page,
    which names the English one it translates."""
    if english_of:
        return
    try:
        data = json.loads((HERE / 'data' / 'devices.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        data = {}
    written = (['devices/'] + ['devices/%s/' % p['slug'] for p in data.get('pages', [])] +
               ['modules/'] + ['modules/%s/' % m['slug'] for m in data.get('modules', [])] +
               (['plugins/'] + ['plugins/%s/' % r for r in sorted(plugin_pages)] if plugin_pages else []) +
               ['status/', 'releases/'])
    for lang in LANGS[1:]:
        if lang not in catalogues:
            continue
        english_of[home_of(lang)] = '/'
        for path in written:
            english_of[home_of(lang) + path] = '/' + path
        pages = HERE / 'i18n' / lang
        for f in sorted(pages.rglob('*.md')) if pages.exists() else []:
            m = re.search(r'^source: *(\S+)', f.read_text(encoding='utf-8'), re.M)
            if not m:
                continue
            src = m.group(1)
            en = '/' + (src[len('website/pages/'):] if src.startswith('website/pages/') else src)
            en = re.sub(r'(?:index|README)?\.md$', '', en)
            en = en if en.endswith('/') else en + '/'
            english_of[home_of(lang) + re.sub(r'(?:^|(?<=/))index/$', '', re.sub(r'\.md$', '/', f.relative_to(pages).as_posix()))] = en
    for path, en in english_of.items():
        versions.setdefault(en, {'en': en})[path.split('/')[1]] = path


def source_of(page):
    """The repository file a page was made from, by its edit link, or None (the wiki's, generated)."""
    m = re.match(re.escape(GH) + r'/edit/main/(.+)$', page.meta.get('edit_url') or '')
    if m:
        return m.group(1)
    m = re.match(re.escape(GH) + r'/wiki/([^/]+)/_edit$', page.meta.get('edit_url') or '')
    if m:
        return 'wiki:' + m.group(1)
    if page.meta.get('edit_url'):
        return None
    return 'website/pages/' + page.file.src_uri


def later(a, b):
    """The later of two times as search engines take them - ISO 8601 with a zone - either of which may
    be None. Compared as times: '2026-11-07T00:00:00+00:00' and '2026-11-07T15:24:17+04:00' do not
    sort as text the way they fall in time."""
    if not a or not b:
        return a or b
    try:
        return a if datetime.datetime.fromisoformat(a) >= datetime.datetime.fromisoformat(b) else b
    except (TypeError, ValueError):
        return max(a, b)


def post_modified(post):
    """A news post's last change as seo() takes it for the post's own page: its date - updated, else
    created - at the start of its day in UTC, or the last commit of the file it is made from
    (dated_by, build.py) when that is later."""
    date = getattr(getattr(post, 'config', None), 'date', None) or {}
    d = date.get('updated') or date.get('created') if hasattr(date, 'get') else None
    day = str(d)[:10] + 'T00:00:00+00:00' if d else None
    return later(day, dates.get((getattr(post, 'meta', None) or {}).get('dated_by')))


release_dates = {}


def release_date(tag):
    """The day the release the home page shows was made: its tag's commit time, as git has it."""
    if not tag:
        return None
    if tag not in release_dates:
        try:
            release_dates[tag] = subprocess.run(['git', 'log', '-1', '--format=%cI', tag], cwd=ROOT, capture_output=True,
                                                text=True, check=True).stdout.strip() or None
        except (OSError, subprocess.CalledProcessError):
            release_dates[tag] = None
    return release_dates[tag]


# Paragraphs that say what a page is rather than what is in it: a move, a review, a translation.
NOT_A_SUMMARY = ('Moved here', 'Last changed', '\u062a\u0631\u062c\u0645\u0629\u0020\u0635\u0641\u062d\u0629')


def describe(html, limit=158):
    """The page's own first paragraphs, cut at a word, as its description: one that is short or
    leads into a list or a table (it ends in a colon) is joined by the next."""
    text = ''
    for m in FIRST_P.finditer(html):
        para = ' '.join(TAG.sub('', m.group(1)).split())
        para = para.replace('&amp;', '&').replace('&quot;', '"').replace('&#39;', "'").replace('&lt;', '<').replace('&gt;', '>')
        if len(para) < 20 or para.startswith(NOT_A_SUMMARY):
            continue
        text = (text + ' ' + para).strip()
        if len(text) >= 90 and not text.endswith(':'):
            break
    return cut(text, limit)


def cut(text, limit):
    """A description no longer than a search engine shows of one, cut at a word."""
    if len(text) > limit:
        text = text[:limit].rsplit(' ', 1)[0].rstrip(',;:-') + '…'
    return text


def image_size(path):
    """(width, height) of a PNG or a JPEG from its own header, of an SVG from its first element, or None."""
    try:
        with open(path, 'rb') as f:
            if str(path).endswith('.svg'):
                m = re.search(rb'<svg\b[^>]*? width="(\d+)" height="(\d+)"', f.read(600))
                return (int(m.group(1)), int(m.group(2))) if m else None
            head = f.read(30)
            if head[:8] == b'\x89PNG\r\n\x1a\n':
                return int.from_bytes(head[16:20], 'big'), int.from_bytes(head[20:24], 'big')
            if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
                return webp_size(head)
            if head[:2] != b'\xff\xd8':
                return None
            f.seek(2)
            while True:
                marker = f.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    return None
                if marker[1] in (0xD8, 0x01) or 0xD0 <= marker[1] <= 0xD7:
                    continue
                size = int.from_bytes(f.read(2), 'big')
                if marker[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    f.read(1)
                    h, w = int.from_bytes(f.read(2), 'big'), int.from_bytes(f.read(2), 'big')
                    return w, h
                f.seek(size - 2, 1)
    except OSError:
        return None


def webp_size(head):
    """(width, height) of a WebP from its first thirty bytes: of a picture kept without loss, of one with
    loss, or of either in the extended form, the one that carries a notice."""
    kind = head[12:16]
    if kind == b'VP8L':
        bits = int.from_bytes(head[21:25], 'little')
        return (bits & 0x3fff) + 1, (bits >> 14 & 0x3fff) + 1
    if kind == b'VP8X':
        return int.from_bytes(head[24:27], 'little') + 1, int.from_bytes(head[27:30], 'little') + 1
    if kind == b'VP8 ':
        return int.from_bytes(head[26:28], 'little') & 0x3fff, int.from_bytes(head[28:30], 'little') & 0x3fff
    return None


IMG = re.compile(r'<img ([^>]*?)\s*/?>')


def sized(html, page, config):
    """Every picture in a page's text told its size, so the page does not jump as it loads, and all
    but the first left until it is scrolled to. A picture's address is relative to where the page is
    served, which is its URL's folder under the pages."""
    base = os.path.join(config['docs_dir'], page.url)
    first = [True]

    def one(m):
        attrs = m.group(1)
        src = re.search(r'src="([^"]+)"', attrs)
        extra = ''
        if src and 'width=' not in attrs and not re.match(r'^[a-z]+:|^/', src.group(1)):
            wh = image_size(os.path.normpath(os.path.join(base, src.group(1).split('#')[0])))
            if wh:
                extra += ' width="%d" height="%d"' % wh
        if 'loading=' not in attrs:
            extra += ' decoding="async"' + ('' if first[0] else ' loading="lazy"')
        first[0] = False
        return '<img %s%s />' % (attrs, extra)
    return IMG.sub(one, html)


PICTURE = re.compile(r'<picture>\s*((?:<source [^>]*>\s*)+)<img ([^>]*?)\s*/?>\s*</picture>')
SOURCE = re.compile(r'<source media="([^"]*)" srcset="([^"]+)"')


def looks(html, page, config):
    """A drawing a page gives in a dark and a light version follows the reader's system on GitHub. Here
    it follows the site's own switch, as the site's drawings do: one picture for each look, the other
    one not shown. The version drawn for a phone stays the one a phone gets."""
    base = os.path.join(config['docs_dir'], page.url)

    def size(src):
        wh = None if re.match(r'^[a-z]+:|^/', src) else image_size(os.path.normpath(os.path.join(base, src)))
        return ' width="%d" height="%d"' % wh if wh else ''

    def one(m):
        found = {}
        for media, src in SOURCE.findall(m.group(1)):
            look = re.search(r'prefers-color-scheme: (dark|light)', media)
            if not look:
                return m.group(0)
            found[look.group(1), 'min-width' in media] = src
        img = m.group(2)
        plain = re.search(r'src="([^"]+)"', img).group(1)
        rest = re.sub(r'\s*\b(?:src|width|height)="[^"]*"', '', img).strip()
        out = []
        for look in ('dark', 'light'):
            wide = found.get((look, True)) or found.get((look, False)) or plain
            phone = found.get((look, False)) if (look, True) in found else None
            out.append('<picture class="nf-look nf-look--%s">%s<img src="%s" %s%s decoding="async" loading="lazy"></picture>' % (
                look, '<source media="(max-width: 640px)" srcset="%s"%s>' % (phone, size(phone)) if phone else '',
                wide, rest, size(wide)))
        return ''.join(out)
    return PICTURE.sub(one, html)


# The user guide (docs/manual/) shows the web interface with numbers on it, and the table under a picture
# says what each number is. A page names one picture, the one GitHub shows. Beside it, in
# docs/images/manual/, lie its others - dark, and as a phone shows the same page - and marks.json says where
# each number stands on each. Here the picture follows the site's look and the reader's screen, and carries
# its numbers as buttons over it, which site.js's guide() ties to the table's rows. The table's head, which
# GitHub's Markdown asks for, holds no words and is left out.
#
# OPNsense's grids leave columns out where the screen is narrow, and a phone's picture is without their numbers.
# The rows that name them say so, at that width alone: a phone on its side shows them.
MANUAL = HERE.parent / 'docs' / 'images' / 'manual'
NO_HEAD = r'<table>\s*<thead>\s*<tr>(?:\s*<th[^>]*></th>)+\s*</tr>\s*</thead>'
GUIDE = re.compile(r'<p><img ([^>]*?)src="([^"]*images/manual/)([\w-]+)/((?:[a-z]{2}/)?)([\w-]+)\.webp"[^>]*></p>'
                   r'(\s*' + NO_HEAD + r'(\s*<tbody>\s*<tr>\s*<td[^>]*>\d+</td>.*?</table>))?', re.S)
NUMBER = re.compile(r'<tr>(\s*)<td([^>]*)>(\d+)</td>(.*?)(</td>\s*</tr>)', re.S)


def guide(html, ours=False):
    # ours: a page of the guide. One without a picture has its tables of facts all the same.
    if not ours and 'images/manual/' not in html:
        return html
    count = [0]

    def one(m):
        alt, root, topic, lang, name, table, rows = m.groups()
        folder = MANUAL / topic / lang
        kept = MANUAL / topic / 'marks.json'
        marks = json.loads(kept.read_text(encoding='utf-8')).get(name, {}) if kept.exists() else {}
        count[0] += 1

        def of(kind):
            # the picture of this kind, or, where it was not taken, the one the page names
            kind = kind if (folder / (name + kind + '.webp')).exists() else ''
            wh = image_size(folder / (name + kind + '.webp'))
            return root + topic + '/' + lang + name + kind + '.webp', ' width="%d" height="%d"' % wh if wh else ''

        out = []
        for look, dark in (('dark', '-dark'), ('light', '')):
            out.append('<picture class="nf-look nf-look--%s"><source media="(max-width: 640px)" srcset="%s"%s>'
                       '<img %ssrc="%s"%s decoding="async" loading="lazy"></picture>' % ((look,) + of('-phone' + dark) + (alt,) + of(dark)))
        over = ''
        for form in ('wide', 'phone'):
            spots = marks.get((lang[:-1] or 'en') + '-' + form)
            if spots and table:
                over += '<span class="nf-guide__marks nf-guide__marks--%s">%s</span>' % (form, ''.join(
                    '<i class="nf-mark__area" data-n="%d" style="left:%s%%;top:%s%%;width:%s%%;height:%s%%"></i>'
                    '<button type="button" class="nf-mark" data-n="%d" style="left:%s%%;top:%s%%" aria-label="%d"></button>'
                    % (n, left, top, width, height, n, x, y, n) for n, x, y, left, top, width, height in spots))
        out = '<figure class="nf-guide" data-nf-guide="%d"><a class="nf-guide__open" href="%s">%s</a>%s</figure>' % (
            count[0], of('')[0], ''.join(out), over)
        if table:
            there = [{spot[0] for spot in marks.get((lang[:-1] or 'en') + '-' + form, ())} for form in ('wide', 'phone')]
            away = there[0] - there[1] if (folder / (name + '-phone.webp')).exists() else ()
            words = (catalogues.get(lang[:-1] or 'en') or json.loads(
                (HERE / 'i18n' / ((lang[:-1] or 'en') + '.json')).read_text(encoding='utf-8')))['guide'] if away else {}

            def row(r):
                gap, cell, n, rest, end = r.groups()
                side = int(n) in away
                return '<tr data-n="%s"%s>%s<td%s><span class="nf-n">%s</span></td>%s%s%s' % (
                    n, ' class="nf-away"' if side else '', gap, cell, n, rest,
                    '<span class="nf-side">%s</span>' % words['on_its_side'] if side else '', end)
            out += '\n<table class="nf-keys" data-nf-keys="%d">' % count[0] + NUMBER.sub(row, rows)
        return out
    return re.sub(NO_HEAD, '<table class="nf-facts">', GUIDE.sub(one, html))


# After an Arabic letter a browser sets a number's parts from the right: 2026-11-07 was read there as
# 07-11-2026, #1397 as 1397#, and 0.2.0-alpha.1.3 as alpha.1.3-0.2.0. A sign at the end of what is not
# Arabic goes to its other end: -3 was read as 3-, 4 ms as ms 4, /boot/kernel as boot/kernel/, SFP+ as
# +SFP; and in OPNsense «fec» the first mark stood before OPNsense. Each is kept in one piece, in the
# order it is written; code (site.css), links' addresses and what a page isolates itself are left alone.
# A number in percent stays as it is: Arabic has the sign there.
ONE_PIECE = re.compile(
    r'(?<![A-Za-z0-9_.:/#&-])('
    r'\d{4}-\d{2}(?:-\d{2})?|\d{1,2}:\d{2}(?::\d{2})? UTC|#\d+'
    r'|(?<=")[A-Z][A-Za-z ]*[!?](?=")|(?<=«)[^«»<\u0600-\u06ff]*[A-Za-z0-9][^«»<\u0600-\u06ff]*(?=»)'
    r'|\d+(?:\.\d+)+-(?:alpha|beta|rc)(?:\.\d+)*|\d+(?:\.\d+)+_\d+|\d+\.x|\d+-bit|\d+×\d+[A-Z]?'
    r'|[+-]?\d[\d.,]*[ \u00a0](?:°C|[KMGT]i?B|ppm|px|ms|UTC|dBm|rpm|[MG]Hz|[kMG]bit/s)|[+-]\d+(?:[.,]\d+)*'
    r'|SFP\+|[A-Za-z]+®|/[A-Za-z0-9_-][A-Za-z0-9_./-]*(?<![./])/?|[A-Za-z0-9_-][A-Za-z0-9_./-]*/(?=[\s<\u060c\u061b:.)]|$)'
    r')(?![A-Za-z0-9_-])')
NOT_TEXT = re.compile(r'(<(code|pre|script|style|svg|bdi)\b.*?</\2>|<[^>]+>)', re.S)
# Words of a page or a program put in bold, in italics or in a link, that begin or end with a sign of their
# own or begin with a number: !192.168.1.0/24, time=, uid_, Flash!, Is your copy official?, 100% packet loss.
SIGNED = re.compile(r'<(em|strong|a)((?: (?!dir=)[a-z-]+="[^"]*")*)>((?:[!+/_=-][^<\u0600-\u06ff]*[A-Za-z0-9]|[^<\u0600-\u06ff]*[A-Za-z0-9][!?=_+/]'
                    r'|\d[\d.,]*%? [A-Za-z][^<\u0600-\u06ff]*[A-Za-z0-9]))</\1>')


def in_one_piece(html):
    html = SIGNED.sub(r'<\1\2 dir="ltr">\3</\1>', html)
    out, at = [], 0
    for m in NOT_TEXT.finditer(html):
        out += [ONE_PIECE.sub(r'<bdi dir="ltr">\1</bdi>', html[at:m.start()]), m.group(0)]
        at = m.end()
    return ''.join(out) + ONE_PIECE.sub(r'<bdi dir="ltr">\1</bdi>', html[at:])


# A line could still end inside such a piece: 2026-11-16 was read as 2026-11- with 16 under it, 334 Mbit/s
# with its unit on the next line, and the option -O as a hyphen and an O. A short one stays on one line
# (site.css), in a table a date alone: with the others whole, tables that a phone had room for were wider
# than it. A longer one, a setting's name or a path, has to go on in the next line. A block of code ends in
# a line's end and is left alone.
SHORT = re.compile(r'<(bdi|code)((?: dir="ltr")?)>(?=[^<]*[\s/-])([^<]{0,17}[^<\n])</\1>')


def kept_whole(html):
    return SHORT.sub(lambda m: '<%s%s class="%s">%s</%s>' % (
        m[1], m[2], 'nf-day' if re.fullmatch(r'\d{4}-\d{2}(?:-\d{2})?', m[3]) else 'nf-whole', m[3], m[1]), html)


def on_page_content(html, page, config, files):
    html = sized(looks(guide(html, page.url.startswith('manual/')), page, config), page, config)
    if page.meta.get('lang') == 'ar':
        html = kept_whole(in_one_piece(html))
    if not page.meta.get('description'):
        d = describe(html)
        if d:
            page.meta['description'] = d
    m = FIRST_IMG.search(html)
    if m and not page.meta.get('image'):
        src = m.group(1)
        if not re.match(r'^[a-z]+:', src):
            base = config['site_url'] + page.url
            src = urljoin(base, src)
        if src.startswith(SITE) and re.search(r'\.(png|jpe?g|webp)$', src, re.I):
            page.meta['image'] = src
    # Every photograph and screenshot the page shows - the repository's images, all under /docs/images/
    # - for its entry in the sitemap (build.py): the measurements' photographs and the appliances' are
    # found by image search through it. The site's copies of badges (/assets/badges/, badges()) and
    # the README's status board are not pictures of anything, and were listed from 2026-11-07 (#1140)
    # until this; at most a thousand a page, as the sitemap allows.
    shown = []
    for src in FIRST_IMG.findall(html):
        if not re.match(r'^[a-z]+:', src):
            src = urljoin(config['site_url'] + page.url, src)
        if (src.startswith(SITE + '/docs/images/') and re.search(r'\.(png|jpe?g|webp|gif|svg)$', src, re.I)
                and src not in shown):
            shown.append(src)
    page.meta['images_shown'] = shown[:1000]
    return html


def seo(page, config, lang):
    git_dates()
    translations()
    url = page.canonical_url or (config['site_url'] + page.url)
    path = url[len(SITE):] if url.startswith(SITE) else '/' + page.url
    src = source_of(page)
    # A news post names build.py, which makes it, as its edit link; it is dated by the file it is made
    # from (dated_by), and a release's post by its own day alone. Until 2026-11-07 every post took
    # build.py's last commit: 47 of them said 2026-11-05, the day build.py had last changed.
    if type(page).__name__ == 'Post':
        src = page.meta.get('dated_by')
    # A news post's own date (Material gives it as a date, or as {created: ...}), else the source's.
    d = page.meta.get('date')
    if isinstance(d, dict):
        d = d.get('updated') or d.get('created')
    # as search engines take a date: with its time and zone - a post's day at its start, in UTC; a
    # file's last commit as git has it
    published = str(d)[:10] + 'T00:00:00+00:00' if d else None
    modified = later(published, dates.get(src)) if src else published
    # A list of the news is as new as the newest post it lists - no file of its own changes when a post
    # is added, and every page of a list moves by one - and the home page as new as the release it
    # shows (overrides/home.html). Until 2026-11-07 both kept the day their own file last changed,
    # 2026-10-20, in the sitemap - and the news' list in its structured data too - while the news and
    # the releases went on; a list's further pages, with no file of their own, had no date at all.
    for post in getattr(page, 'posts', None) or []:
        modified = later(modified, post_modified(post))
    if page.is_homepage:
        modified = later(modified, release_date(config.extra.get('release')))
    english = path if lang == 'en' else english_of.get(path)
    others = versions.get(english, {})
    alternates = [(lang, SITE + path)] + [(other, SITE + others[other]) for other in LANGS if other != lang and other in others]
    if english:
        alternates.append(('x-default', SITE + english))
    # a hidden page stays out of the sitemap too, and so does one that names another as the one to index
    if not page.meta.get('hidden') and not page.meta.get('canonical'):
        recorded[url] = {'lastmod': modified, 'lang': lang, 'alternates': alternates,
                         'images': page.meta.get('images_shown') or []}
    # The page's own description, the home page's from the catalogue, else the language's own; as long
    # as a result shows - Japanese, a character twice as wide, about half as many.
    words = catalogues.get(lang, {}).get('meta', {})
    view = type(page).__name__
    title = None
    if view in ('View', 'Archive', 'Category'):
        # The news' lists - the newest posts, a month's, a category's - and their further pages: a
        # title and a description of their own, where the theme gives every page of a list the same.
        more = re.search(r'/page/(\d+)/$', page.url)
        title = (page.title if view != 'Category' else 'News: %s' % page.title) + (', page %s' % more.group(1) if more else '')
        description = {
            'View': "Every release, every dated measurement and the project's own posts, newest first",
            'Archive': "The news of %s: the releases, the dated measurements and the project's own posts" % page.title,
            'Category': 'The news under %s, newest first' % page.title,
        }[view] + (', page %s.' % more.group(1) if more else '.')
    elif page.is_homepage and words.get('description'):
        description = words['description']
    else:
        # a page with no paragraph to describe it (one of badges, say) is described by its title
        description = (page.meta.get('description') or (None if page.is_homepage else page.title)
                       or words.get('description') or config['site_description'])
    description = cut(' '.join(TAG.sub('', str(description)).split()), 100 if lang == 'ja' else 160)
    kind = 'home' if page.is_homepage else ('post' if type(page).__name__ == 'Post' else 'article')
    return {'lang': lang, 'title': title, 'modified': modified, 'published': published, 'alternates': alternates, 'path': path, 'kind': kind,
            # a page's own first picture, or the site's card: the two appliances as the home page
            # draws them (cards.site), no longer the bench photograph - since 2026-10-24
            'image': page.meta.get('image') or SITE + '/assets/og/site.png',
            'description': description}


def on_post_build(config):
    """The pages recorded for the sitemap, beside the site (build.py reads it and removes it)."""
    out = pathlib.Path(config['site_dir']) / '.seo.json'
    out.write_text(json.dumps(recorded, ensure_ascii=False, indent=0), encoding='utf-8')
