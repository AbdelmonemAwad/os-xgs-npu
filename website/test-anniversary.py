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
"""The anniversary's week (website/anniversary.py): shown on its days and on no other, in every
language of the site, and at the top of every repository's README only then.

    python3 website/test-anniversary.py
"""
import html.parser
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'website'))
import anniversary  # noqa: E402 - website/anniversary.py, beside this file

FIRST, GONE = anniversary.WEEK
MAIN, NONE = anniversary.MAIN, anniversary.NONE
READMES = [MAIN, NONE] + sorted(anniversary.LINES)
NAMES = sorted('%s-%s.svg' % (r, which) for r in READMES for which in ('dark', 'light', 'narrow-dark', 'narrow-light'))


def readme_art():
    spec = importlib.util.spec_from_file_location('readme_art', ROOT / 'tools' / 'readme-art.py')
    art = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(art)
    return art


def pictures(day):
    with tempfile.TemporaryDirectory(prefix='test-anniversary-') as d:
        anniversary.write(d, day)
        return {p.name: p.read_text(encoding='utf-8') for p in (pathlib.Path(d) / 'top').iterdir()}


class Tags(html.parser.HTMLParser):
    """Every tag of a piece of HTML with its attributes."""

    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def whose(name):
    """The repository a picture is of, by its file's name."""
    return re.sub(r'(-narrow)?-(dark|light)\.svg$', '', name)


class Week(unittest.TestCase):

    def test_from_its_first_day_until_the_day_it_is_gone(self):
        self.assertTrue(anniversary.shown(FIRST))
        self.assertTrue(anniversary.shown('2027-01-01'))
        self.assertFalse(anniversary.shown(GONE))
        self.assertFalse(anniversary.shown('2026-12-27'))
        self.assertFalse(anniversary.shown('2027-12-29'), 'the next year is a week of its own')

    def test_the_new_year_is_in_it(self):
        self.assertTrue(anniversary.shown('%d-01-01' % anniversary.NEW_YEAR))
        self.assertIn(anniversary.YEARS, anniversary.FIGURES)


class Readme(unittest.TestCase):

    def test_the_banner_of_the_week(self):
        made = pictures(FIRST)
        self.assertEqual(sorted(made), NAMES)
        for name, svg in made.items():
            root = ET.fromstring(svg)
            self.assertEqual(root.get('aria-label'), anniversary.says(whose(name)), name)
            self.assertEqual(root.get('width'), '640' if 'narrow' in name else '1200', name)
            self.assertIn('prefers-reduced-motion', svg, name)
            # a picture in a README loads nothing of its own
            self.assertEqual(re.findall(r'(?:href|src)="|url\((?!#)|@import', svg), [], name)

    def test_the_usual_banner_on_every_other_day(self):
        art = readme_art()
        for day in ('2026-12-27', GONE, '2027-06-01'):
            made = pictures(day)
            self.assertEqual(sorted(made), NAMES)
            for name, svg in made.items():
                theme, of = 'dark' if 'dark' in name else 'light', whose(name)
                if of == MAIN:
                    self.assertEqual(svg, (ROOT / 'docs/images/readme' / ('banner-%s.svg' % theme)).read_text(encoding='utf-8'), name)
                    self.assertEqual(svg, art.banner(theme), name)
                elif of == NONE:
                    self.assertEqual((ET.fromstring(svg).get('height'), len(ET.fromstring(svg))), ('1', 0), 'nothing, and no gap')
                else:
                    self.assertEqual(ET.fromstring(svg).get('aria-label'), '%s - %s' % (of, anniversary.LINES[of]), name)
                    self.assertNotIn('2027', svg, name)

    def test_its_words(self):
        made = pictures(FIRST)
        for words in (anniversary.TITLE, anniversary.WISH, anniversary.BEGAN, 'HAPPY NEW YEAR'):
            self.assertIn(words, made[MAIN + '-dark.svg'])
        for name, line in anniversary.LINES.items():
            for words in ('>%s<' % name, '>%s<' % line, anniversary.TITLE.upper(), anniversary.WISH):
                self.assertIn(words, made[name + '-dark.svg'], name)

    def test_every_repository_of_the_project_has_one(self):
        family = json.loads((ROOT / 'family.json').read_text(encoding='utf-8'))['repositories']
        self.assertEqual(sorted(r['name'] for r in family), sorted([MAIN] + list(anniversary.LINES)))

    def test_the_lines_at_the_top_of_a_readme(self):
        """GitHub keeps the reader's own choice of a theme by the first <source> that names it, and
        then drops the width it was for: a narrow picture before the wide one would be shown to
        them on a wide screen."""
        for name in READMES:
            tags = Tags(anniversary.readme(name)).tags
            self.assertEqual([t for t, _ in tags], ['picture'] + ['source'] * 4 + ['img'])
            sources = [(a['media'], a['srcset']) for t, a in tags if t == 'source']
            img = tags[-1][1]
            for theme in ('dark', 'light'):
                first = [src for media, src in sources if 'prefers-color-scheme: %s' % theme in media][0]
                self.assertTrue(first.endswith('/top/%s-%s.svg' % (name, theme)), first)
            self.assertTrue(all('prefers-color-scheme' in media for media, _ in sources))
            for src in [src for _, src in sources] + [img['src']]:
                self.assertIn(src.rsplit('/', 1)[1], NAMES)
            self.assertEqual(img['alt'], anniversary.says(name))


class Home(unittest.TestCase):

    def test_every_language_has_its_words(self):
        found = {}
        for p in sorted((ROOT / 'website' / 'i18n').glob('*.json')):
            found[p.stem] = json.loads(p.read_text(encoding='utf-8')).get('anniversary') or {}
        self.assertGreaterEqual(len(found), 8)
        for lang, words in found.items():
            self.assertEqual(sorted(words), sorted(found['en']), lang)
            self.assertTrue(all(words.values()), lang)
            self.assertIn(str(anniversary.NEW_YEAR), words['wish'], lang)

    def test_the_drawing(self):
        words = json.loads((ROOT / 'website' / 'i18n' / 'en.json').read_text(encoding='utf-8'))['devices']
        made = anniversary.home(words)
        for part in ('sky', 'front'):
            ET.fromstring(made[part])
            self.assertIn('aria-hidden="true"', made[part], 'the words beside it say what it shows')
            self.assertNotIn('<a ', made[part])
        # the XGS 3300's twelve ports, each a lamp of its own
        self.assertEqual(made['front'].count('class="nf-lamp '), 12)


if __name__ == '__main__':
    unittest.main(verbosity=2)
