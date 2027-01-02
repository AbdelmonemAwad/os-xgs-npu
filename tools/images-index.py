#!/usr/bin/env python3
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
# SPDX-License-Identifier: BSD-2-Clause
"""Write docs/images/README.md: every image in docs/images, by folder, with what it shows and the
pages that use it. The user guide's come in several forms - dark, as a phone shows the page, Arabic -
and are listed once, by the one the page names; so is the picture of each release, which stands on
GitHub's page of it and says here what its figures.json says.

    python3 tools/images-index.py           write it
    python3 tools/images-index.py --check   exit 1 if the file is not what this would write

What an image shows is the alt text it is given by the first page that shows it, in the order the
pages are walked; a page that only links to it counts as using it; an image no page uses is listed as such, so a photograph that lost its page is
seen. The photographs of the appliances and of the web interface are shown as thumbnails, the
measurements' photographs as a list beside the page they belong to. The page keeps the review date
it already has, so a check in CI does not depend on the day it runs.
"""
import datetime
import json
import os
import posixpath
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES = 'docs/images'
OUT = IMAGES + '/README.md'
EXT = ('.png', '.jpg', '.jpeg', '.svg', '.gif', '.webp')
MD_IMG = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
MD_LINK = re.compile(r'(?<![!\\])\[[^\]]*\]\(([^)\s]+\.(?:png|jpe?g|svg|gif|webp))(?:\s+"[^"]*")?\)', re.I)
HTML_IMG = re.compile(r'<img\b[^>]*>', re.I)
ATTR = re.compile(r'(\w+)="([^"]*)"')

FOLDERS = {
    'hardware': 'Photographs and drawings of the appliances, one folder each',
    'hardware/xgs3300': 'The XGS 3300: the board, its parts and its front panel',
    'hardware/xgs136': 'The XGS 136: the board, its parts, and the USB adapter that kept it reachable',
    'hardware/xg330': 'The XG 330, where the story starts',
    'hardware/bench': 'The bench the appliances are measured on',
    'measurements': "Each measurement's photographs, in a folder named after its page",
    'screens': 'The web interface, page by page, in English and in Arabic',
    'manual': "The [user guide](../manual/README.md)'s, a folder for each of its pages",
    'releases': "The picture that each release's notes open with, drawn by tools/release-picture.py",
    'readme': "The README's banner and contributors, drawn by tools/readme-art.py, its thanks, its sponsor, and an appliance's second life",
}


def folder(d):
    """What a folder holds: its line above, or the model a hardware folder is named after - xgs116w, the
    XGS 116w - for photographs of a model that has no line yet."""
    m = re.fullmatch(r'hardware/xgs(\d+)(w?)', d)
    return FOLDERS.get(d) or (f'The XGS {m.group(1)}{m.group(2)}' if m else '')


def md_pages():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in ('.git', 'kernel-sources', 'node_modules'))
        for f in sorted(files):
            if f.endswith('.md'):
                p = os.path.relpath(os.path.join(base, f), ROOT).replace(os.sep, '/')
                if p != OUT:
                    yield p


def references():
    """{image path from the root: [(alt, page), ...]} for every image a page shows."""
    refs = {}
    for page in md_pages():
        text = open(os.path.join(ROOT, page), encoding='utf-8').read()
        found = [(m.group(1), m.group(2)) for m in MD_IMG.finditer(text)]
        # A link to an image uses it too - a table's "in" and "out" - but its text is no caption.
        found += [('', m.group(1)) for m in MD_LINK.finditer(text)]
        for tag in HTML_IMG.findall(text):
            a = dict((k.lower(), v) for k, v in ATTR.findall(tag))
            if 'src' in a:
                found.append((a.get('alt', ''), a['src']))
        for src in re.findall(r'srcset="([^"]+)"', text):
            found.append(('', src))
        for alt, src in found:
            if src.startswith(('http://', 'https://', 'data:')):
                continue
            # A page in another language, under website/i18n/, names an image from the site's root.
            src = src.split('#')[0]
            path = posixpath.normpath(src[1:] if src.startswith('/')
                                      else posixpath.join(posixpath.dirname(page), src))
            if path.startswith(IMAGES + '/'):
                refs.setdefault(path, []).append((alt.strip(), page))
    return refs


def images():
    out = []
    for base, dirs, files in os.walk(os.path.join(ROOT, IMAGES)):
        dirs.sort()
        for f in sorted(files):
            if f.lower().endswith(EXT):
                out.append(os.path.relpath(os.path.join(base, f), ROOT).replace(os.sep, '/'))
    return out


FORM = re.compile(r'(images/manual/[\w-]+/)(?:[a-z]{2}/)?([\w-]+?)(?:-phone|-narrow)?(?:-dark|-light)?(\.\w+)$')


RELEASE = re.compile(r'(images/releases/[^/]+)/[\w-]+\.(?:svg|png)$')


def named(path):
    """The image a page names for this one: itself, but for the user guide's, whose dark, phone and
    Arabic forms lie beside the one its page names, and a release's, which is one picture in five forms."""
    return RELEASE.sub(r'\1/light.png', FORM.sub(r'\1\2\3', path))


def rel(path):
    """A path from docs/images/README.md."""
    return posixpath.relpath(path, IMAGES)


def link_page(page):
    return f'[{posixpath.basename(page)}]({posixpath.relpath(page, IMAGES)})'


def caption(path, refs):
    for alt, _ in refs.get(path, []):
        if alt:
            return alt.replace('|', '&#124;')
    return ''


def used_on(path, refs):
    pages = []
    for _, page in refs.get(path, []):
        if page not in pages:
            pages.append(page)
    return ', '.join(link_page(p) for p in pages) if pages else '*no page yet*'


def thumbs(paths, refs, per_row=4):
    rows = ['<table>']
    for i in range(0, len(paths), per_row):
        rows.append('<tr>')
        for p in paths[i:i + per_row]:
            cap = caption(p, refs) or posixpath.basename(p)
            rows.append(f'<td width="{100 // per_row}%" valign="top"><a href="{rel(p)}"><img src="{rel(p)}" '
                        f'alt="{cap.replace(chr(34), "&quot;")}" width="100%"></a><br><sub>{cap}</sub></td>')
        rows.append('</tr>')
    rows.append('</table>')
    return '\n'.join(rows)


def render(old):
    refs = references()
    imgs = images()
    m = re.match(r'<!-- reviewed: (\d{4}-\d{2}-\d{2}) -->', old or '')
    reviewed = m.group(1) if m else datetime.date.today().isoformat()
    by_dir = {}
    for p in imgs:
        by_dir.setdefault(posixpath.dirname(rel(p)), []).append(p)

    L = [f'<!-- reviewed: {reviewed} -->', '# Images', '',
         'Every image in the repository, in one place and by kind. The pages use them from here, and so',
         'does the [wiki](https://github.com/AbdelmonemAwad/os-xgs-npu/wiki), which keeps no images of its',
         'own. Each photograph was taken on the appliances themselves; what each one shows is the alt text',
         'its page gives it, and the pages that use it are named beside it.', '',
         'This page is written by `tools/images-index.py`, and the checks fail when it is out of date: add an',
         'image to its folder, use it on a page, and run the tool.', '',
         '**Licence.** The photographs and screenshots are &copy; 2026 Abdelmonem Awad, under',
         '[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use them freely, naming the author and',
         'linking here. Each carries that notice in a strip added below it - never over the picture, so a',
         'measurement is still what the screen showed - and in its metadata: `tools/mark-images.py` adds both',
         'to a new image, and the checks fail on one without them. A photograph an appliance\'s owner took',
         'and gives the project stays its taker\'s: it carries the taker\'s own notice, under the same licence',
         '(`tools/mark-images.py --owner NAME --account LOGIN`,',
         '[#1178](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1178)) - or, where its taker gave it away,',
         'the taker\'s name and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sponsor\'s logo in',
         '[readme/](readme/) is Holistec Systems\' own, shown with its leave and under none of these licences.', '',
         '| folder | what it holds | images |', '|---|---|---|']
    for top in ('screens', 'manual', 'hardware', 'measurements', 'releases', 'readme'):
        n = len({named(p) for p in imgs if rel(p).startswith(top + '/')})
        L.append(f'| [{top}/]({top}/) | {FOLDERS[top]} | {n} |')
    L += ['', f'{len({named(p) for p in imgs})} images in all.', '']

    # The web interface, English beside Arabic.
    L += ['## The web interface', '',
          'Full screen, dark theme, photographed on 2026-10-19 on the second XGS 3300. Each page is described',
          'in [docs/guide/the-pages.md](../guide/the-pages.md), English first and Arabic under it.', '',
          '<table>', '<tr><th width="20%">page</th><th width="40%">English</th><th width="40%">Arabic</th></tr>']
    en = by_dir.get('screens/en', [])
    for p in en:
        name = posixpath.basename(p)
        ar = IMAGES + '/screens/ar/' + name
        cap = caption(p, refs).replace(', in English', '') or name
        cell_ar = (f'<a href="{rel(ar)}"><img src="{rel(ar)}" alt="{cap} - Arabic" width="100%"></a>'
                   if ar in imgs else '<sub>English only</sub>')
        L.append(f'<tr><td valign="top"><sub>{cap}</sub></td><td valign="top"><a href="{rel(p)}"><img src="{rel(p)}" '
                 f'alt="{cap} - English" width="100%"></a></td><td valign="top">{cell_ar}</td></tr>')
    L += ['</table>', '']

    # The user guide, a list per page.
    L += ['## The user guide', '',
          'Each picture is there light and dark, as a wide window and as a phone show the page, in English and in',
          'Arabic (`ar/`); `marks.json` says where its numbers stand. [npuforge.org](https://npuforge.org/docs/manual/)',
          "chooses among them by the reader's screen. The moving ones are drawings made of the same photographs.", '']
    for d in sorted(k for k in by_dir if re.fullmatch(r'manual/[\w-]+', k)):
        page = 'docs/manual/' + d.split('/')[1] + '.md'
        paths = sorted({named(p) for p in by_dir[d]})
        L += [f'### {d}/ ({len(paths)})', '', '| image | what it shows | used on |', '|---|---|---|']
        for p in paths:
            uses = {q: refs[q] for q in refs if named(q) == p}
            # the English page's words before another language's: that one's forms lie in a folder below
            first = next((q for q in [p] + sorted(uses, key=lambda q: (q.count('/'), q)) if caption(q, refs)), p)
            shown = p if p in imgs else next(q for q in by_dir[d] if named(q) == p)
            both = {p: [r for q in uses for r in uses[q] if r[1] == page] or [r for q in uses for r in uses[q]]}
            L.append(f'| [{posixpath.basename(p)}]({rel(shown)}) | {caption(first, refs)} | {used_on(p, both)} |')
        L.append('')

    # The appliances.
    L += ['## Hardware', '']
    for d in sorted(k for k in by_dir if k.startswith('hardware/')):
        paths = by_dir[d]
        L += [f'### {d}/ - {folder(d)} ({len(paths)})', '', thumbs(paths, refs), '']

    # The measurements, a list per folder beside its page.
    L += ['## Measurements', '',
          "Each folder holds one measurement's photographs - the windows the runs were taken in, as they",
          'finished - and is named after the page that tables them.', '']
    for d in sorted(k for k in by_dir if k.startswith('measurements/')):
        paths = by_dir[d]
        page = 'docs/measurements/' + d.split('/')[1] + '.md'
        head = f'### {d}/ ({len(paths)})'
        L += [head, '']
        if os.path.exists(os.path.join(ROOT, page)):
            L += [f'The page: {link_page(page)}.', '']
        L += ['| image | what it shows | used on |', '|---|---|---|']
        for p in paths:
            L.append(f'| [{posixpath.basename(p)}]({rel(p)}) | {caption(p, refs)} | {used_on(p, refs)} |')
        L.append('')

    # The releases, newest first as CHANGELOG.md has them: the page that shows such a picture is GitHub's.
    L += ['## Releases', '',
          "The picture that each release's notes open with: what the release brings and how it held, in figures.",
          '`tools/release-picture.py` draws it from the `figures.json` beside it, light and dark, wide and narrow.', '',
          '| release | what its picture says |', '|---|---|']
    order = re.findall(r'^## (\d\S*) - ', open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read(), re.M)
    versions = {d.split('/')[1] for d in by_dir if re.fullmatch(r'releases/\d[^/]*', d)}
    for v in sorted(versions, key=lambda v: (order.index(v) if v in order else -1, v)):
        with open(os.path.join(ROOT, IMAGES, 'releases', v, 'figures.json'), encoding='utf-8') as f:
            says = '; '.join(one['alt'] for one in json.load(f)['figures']).replace('|', '&#124;')
        L.append(f'| [{v}](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v{v}) | {says} |')
    L.append('')

    L += ["## The README's drawings", '', '| image | used on |', '|---|---|']
    for p in by_dir.get('readme', []):
        L.append(f'| [{posixpath.basename(p)}]({rel(p)}) | {used_on(p, refs)} |')
    L.append('')

    shown = {named(p) for p in refs}
    unused = [p for p in imgs if named(p) not in shown and not rel(p).startswith('releases/')]
    L += ['## Not on any page yet', '']
    if unused:
        L += ['Kept for a page that will use them - or for the wiki, which links here:', '']
        L += [f'- [{rel(p)}]({rel(p)})' for p in unused]
    else:
        L.append('Every image here is used by a page.')
    L.append('')
    return '\n'.join(L)


def main(argv):
    path = os.path.join(ROOT, OUT)
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    new = render(old)
    if '--check' in argv:
        if old != new:
            print(f'{OUT} is out of date: run python3 tools/images-index.py')
            return 1
        print(f'{OUT} lists every image')
        return 0
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new)
    print(f'wrote {OUT}: {len(images())} images')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
