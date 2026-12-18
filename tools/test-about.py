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
CHANGELOG.md install.sh puts beside the plugin, read as releases, summaries and items.

Regression tests for: #807

#807: a release's photographs - a paragraph '![XGS: Overview, the new card](docs/images/x.png)' - were
shown in its text as "!XGS: Overview, the new card". They are left out now: the page shows text, and a
paragraph that was only a photograph leaves nothing.

A copy of the controller is run whose CHANGELOG.md is a file made here, its base class a stand-in;
releases() is called through ReflectionMethod and its answer printed as JSON. Then the same over the
repository's own CHANGELOG.md: no summary and no item starts with '!' or holds '!['.

    python3 tools/test-about.py
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTROLLER = os.path.join(ROOT, 'src', 'opnsense', 'mvc', 'app', 'controllers', 'OPNsense', 'XGS',
                          'AboutController.php')
INSTALLED = '/usr/local/share/os-xgs-npu/CHANGELOG.md'
PR = 'https://github.com/AbdelmonemAwad/os-xgs-npu/pull/807'

MADE_UP = '''# Changelog

## 0.1.0-alpha.9 - 2026-10-26

What the release is for, in a paragraph of text.

![XGS: Overview, the new card](docs/images/x.png)

### Fixes

- XGS: About - a release's photographs left out of its text ([#807](%s))
''' % PR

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

    def test_a_photograph_is_left_out_of_the_summary(self):
        path = os.path.join(self.tmp, 'CHANGELOG.md')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(MADE_UP)
        out = self.releases(path)
        self.assertEqual([(r['version'], r['date']) for r in out], [('0.1.0-alpha.9', '2026-10-26')])
        self.assertEqual(out[0]['summary'], ['What the release is for, in a paragraph of text.'])
        self.assertEqual(out[0]['sections'], [{'name': 'Fixes', 'items': [
            {'text': "XGS: About - a release's photographs left out of its text", 'pr': '807', 'url': PR}]}])

    def test_the_repository_s_changelog_shows_no_photograph(self):
        out = self.releases(os.path.join(ROOT, 'CHANGELOG.md'))
        self.assertGreater(len(out), 10)
        texts = [line for r in out for line in r['summary']]
        texts += [item['text'] for r in out for s in r['sections'] for item in s['items']]
        self.assertEqual([t for t in texts if '![' in t or t.lstrip().startswith('!')], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
