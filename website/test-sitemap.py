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
"""The site's sitemaps (website/build.py, sitemap): one for each language, each listing that
language's pages alone, with the other languages of each page beside it.

Regression tests for: #566

#566: MkDocs wrote one sitemap for the whole site, and the theme takes its own site's sitemap for the
pages it may open without a full load: an Arabic page listed in the English one was opened inside the
English layout, left to right. Now the English sitemap lists the English pages and the Arabic one the
Arabic pages, each with its xhtml:link alternates, robots.txt names every language's, and the
.seo.json files the build's hook wrote are read and removed.

    python3 website/test-sitemap.py        (with website/requirements.txt installed)
"""
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'website'))
spec = importlib.util.spec_from_file_location('site_build', ROOT / 'website' / 'build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

EN, AR = 'https://npuforge.org/guide/x/', 'https://npuforge.org/ar/guide/x/'
ALTERNATES = [['en', EN], ['ar', AR], ['x-default', EN]]


class Sitemaps(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='test-sitemap-')
        base = pathlib.Path(self.tmp.name)
        build.BUILD = base / 'build'
        build.BUILD.mkdir()
        self.site = base / 'site'
        for lang in build.languages():      # every language the site has gets a sitemap, empty or not
            (self.site / lang).mkdir(parents=True)
        page = {'lastmod': '2026-10-20', 'alternates': ALTERNATES}
        (self.site / '.seo.json').write_text(json.dumps({EN: page}), encoding='utf-8')
        (self.site / 'ar' / '.seo.json').write_text(json.dumps({AR: page}), encoding='utf-8')
        (self.site / 'robots.txt').write_text('User-agent: *\nSitemap: https://npuforge.org/sitemap.xml\n',
                                              encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def test_arabic_is_a_language_of_the_site(self):
        self.assertIn('ar', build.languages())

    def test_each_language_its_own_sitemap(self):
        build.sitemap(self.site)
        english = (self.site / 'sitemap.xml').read_text(encoding='utf-8')
        arabic = (self.site / 'ar' / 'sitemap.xml').read_text(encoding='utf-8')
        self.assertIn('<loc>%s</loc>' % EN, english)
        self.assertNotIn('<loc>%s</loc>' % AR, english, 'an Arabic page in the English sitemap')
        self.assertIn('<loc>%s</loc>' % AR, arabic)
        self.assertNotIn('<loc>%s</loc>' % EN, arabic, 'an English page in the Arabic sitemap')
        for xml in (english, arabic):
            for lang, href in ALTERNATES:
                self.assertIn('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (lang, href), xml)

    def test_robots_names_both_and_the_hook_s_files_are_gone(self):
        build.sitemap(self.site)
        robots = (self.site / 'robots.txt').read_text(encoding='utf-8')
        self.assertIn('Sitemap: https://npuforge.org/sitemap.xml\n', robots)
        self.assertIn('Sitemap: https://npuforge.org/ar/sitemap.xml\n', robots)
        self.assertEqual(robots.count('Sitemap: https://npuforge.org/sitemap.xml'), 1)
        for lang in build.languages():
            with self.subTest(lang=lang):
                self.assertNotIn('<loc>%s</loc>' % EN,
                                 (self.site / lang / 'sitemap.xml').read_text(encoding='utf-8'))
        self.assertFalse((self.site / '.seo.json').exists())
        self.assertFalse((self.site / 'ar' / '.seo.json').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
