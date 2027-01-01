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
"""XGS: About's Releases tab, AboutController::releases() in
src/opnsense/mvc/app/controllers/OPNsense/XGS/AboutController.php, with PHP and no OPNsense: the
CHANGELOG.md install.sh puts beside the plugin, read as releases, and each of them as paragraphs, headings and
lists.

Regression tests for: #807

#807: a release's photographs - a paragraph '![XGS: Overview, the new card](docs/images/x.png)' - were
shown in its text as "!XGS: Overview, the new card". They are left out now: the page shows text, and a
paragraph that was only a photograph leaves nothing.

The notes of 1.0.0-beta.1 begin with a list that has no heading over it and no empty line before it. Until
2027-01-01 a list was one only under a heading, so the whole of it was one paragraph with the text before it, its
items' names no longer bold and its "(#1503)" no link.

A copy of the controller is run whose CHANGELOG.md is a file made here, its base class a stand-in;
releases() is called through ReflectionMethod and its answer printed as JSON. Then the same over the
repository's own CHANGELOG.md: no Markdown is left in what the page shows, and no word of a release is missing.

    python3 tools/test-about.py
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTROLLER = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'controllers', 'OPNsense', 'XGS',
                          'AboutController.php')
INSTALLED = '/usr/local/share/os-xgs-npu/CHANGELOG.md'
GITHUB = 'https://github.com/AbdelmonemAwad/os-xgs-npu/'

MADE_UP = '''# Changelog

What is in this file.

## Unreleased

- Not released yet

## 1.0.0-beta.1 - 2026-12-31

What the release is for, in a paragraph
of text. It is told in [the guide](docs/guide/limitations.md).
- **Front ports that stay dark:** taken up again
  by the appliance (#1503).
- A list needs no heading
  - and has one below it

![XGS: Overview, the new card](docs/images/x.png)

### Fixes

- XGS: About - a release's photographs left out of its text ([#807](%spull/807))
- `a < b`, ~~held before~~ and [a site](https://npuforge.org/news/), [no site](javascript:history.back), <b>&#8226;</b>

## 0.1.0-alpha.9 - 2026-10-26

![A picture](docs/images/y.png) with words beside it.

### Thanks
To its owners.''' % GITHUB

RUN = r'''<?php
namespace OPNsense\Base;
class IndexController {}
namespace Main;
require $argv[1];
$m = new \ReflectionMethod('OPNsense\XGS\AboutController', 'releases');
$m->setAccessible(true);
echo json_encode($m->invoke(new \OPNsense\XGS\AboutController()));
'''


class Releases(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if shutil.which('php') is None:
            raise unittest.SkipTest('php is not installed')
        cls.tmp = tempfile.mkdtemp(prefix='test-about-')
        with open(os.path.join(cls.tmp, 'run.php'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(RUN)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def releases(self, changelog):
        with open(CONTROLLER, encoding='utf-8') as f:
            source = f.read()
        self.assertEqual(source.count(INSTALLED), 1, 'the controller reads its CHANGELOG.md elsewhere')
        copy = os.path.join(self.tmp, 'AboutController.php')
        with open(copy, 'w', encoding='utf-8', newline='\n') as f:
            f.write(source.replace(INSTALLED, changelog.replace('\\', '/')))
        ran = subprocess.run(['php', '-d', 'display_errors=stderr', os.path.join(self.tmp, 'run.php'), copy],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return json.loads(ran.stdout)

    def made_up(self):
        path = os.path.join(self.tmp, 'CHANGELOG.md')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(MADE_UP)
        return self.releases(path)

    def test_a_release_is_its_paragraphs_headings_and_lists(self):
        out = self.made_up()
        self.assertEqual([(r['version'], r['date']) for r in out],
                         [('1.0.0-beta.1', '2026-12-31'), ('0.1.0-alpha.9', '2026-10-26')])
        self.assertEqual([(g['tag'], [(row['below'], said(row)) for row in g['rows']]) for g in out[0]['groups']], [
            ('text', [(False, 'What the release is for, in a paragraph of text. It is told in the guide.')]),
            ('list', [(False, 'Front ports that stay dark: taken up again by the appliance (#1503).'),
                      (False, 'A list needs no heading'), (True, 'and has one below it')]),
            ('heading', [(False, 'Fixes')]),
            ('list', [(False, "XGS: About - a release's photographs left out of its text (#807)"),
                      (False, 'a < b, held before and a site, no site, <b>&#8226;</b>')])])
        self.assertEqual([(g['tag'], [said(row) for row in g['rows']]) for g in out[1]['groups']], [
            ('text', ['with words beside it.']), ('heading', ['Thanks']), ('text', ['To its owners.'])])

    def test_what_is_bold_code_struck_or_a_link_is_said_beside_the_text(self):
        parts = [x for g in self.made_up()[0]['groups'] for row in g['rows'] for x in row['parts']]
        self.assertEqual([x['text'] for x in parts if x['bold']], ['Front ports that stay dark:'])
        self.assertEqual([x['text'] for x in parts if x['code']], ['a < b'])
        self.assertEqual([x['text'] for x in parts if x['struck']], ['held before'])
        self.assertEqual({x['text']: x['url'] for x in parts if x['url']}, {
            'the guide': GITHUB + 'blob/v1.0.0-beta.1/docs/guide/limitations.md', '#1503': GITHUB + 'issues/1503',
            '#807': GITHUB + 'pull/807', 'a site': 'https://npuforge.org/news/'})

    def test_every_release_of_the_repository_is_shown_whole(self):
        out = self.releases(os.path.join(ROOT, 'CHANGELOG.md'))
        with open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8') as f:
            sections = re.split(r'(?m)^## (\S+) - \d{4}-\d{2}-\d{2}\s*$', f.read())[1:]
        self.assertGreater(len(out), 10)
        self.assertEqual([r['version'] for r in out], sections[::2])
        for r, text in zip(out, sections[1::2]):
            with self.subTest(r['version']):
                shown = ' '.join(said(row) for g in r['groups'] for row in g['rows'])
                self.assertEqual(re.findall(r'!\[|\]\(|\*\*|~~|`', shown), [])
                text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
                text = re.sub(r'(?m)^(#{3,}|\s*-) +|\*\*|~~|`', '', re.sub(r'\]\([^)\s]+\)', '', text).replace('[', ''))
                self.assertEqual(shown.replace('[', '').split(), text.split())
                lists = [g for g in r['groups'] if g['tag'] == 'list']
                self.assertEqual(sum(len(g['rows']) for g in lists), len(re.findall(r'(?m)^\s*- ', sections[
                    sections.index(r['version']) + 1])))


def said(row):
    return ''.join(x['text'] for x in row['parts'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
