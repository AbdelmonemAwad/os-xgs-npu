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
"""tools/release-picture.py: a release's picture is drawn from its figures and stands on top of its notes.

In a temporary folder, with made-up figures: what the check says of a version of CHANGELOG.md without a picture, of
figures changed after the drawing, of a form that is missing, of light.png taken of other figures, of the figures of
another release and of a number of them that is neither six nor three; the lines of the notes, each naming a file that
is there; that XGS: Updates on an appliance lists the same changes with the picture on top as without it; and the lines
of release.yml, run as they stand there, with a release that has a picture and with one that has none. With Pillow,
where there is one: each line over the minutes begins at the first and ends at the last, and stands at its values; a bar
is as long as its value; no words run out of the picture; everything that moves is on one turn and stands still for who
asks for less motion; nothing is loaded from elsewhere; and words that take a third line, or a letter that the pictures
do not carry, end the run.

    python3 tools/test-release-picture.py
"""
import contextlib
import copy
import html
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rp = load('release_picture', HERE / 'release-picture.py')
up = load('update', HERE.parent / 'src' / 'opnsense' / 'scripts' / 'xgs' / 'update.py')
PILLOW = importlib.util.find_spec('PIL') is not None

MADE_UP = {
    'version': '9.9.9', 'measured': 'measured on 30 February 2031', 'line': 'On an XGS 136 and an XGS 3300.',
    'where': 'How each was taken is on its page.', 'figures': [
        {'kind': 'minutes', 'figure': '1,234', 'says': 'made up, a second:', 'alt': '1,234 <made up>', 'top': 3000,
         'XGS 136': [0] * 15 + [3000] * 15, 'XGS 3300': [1500] * 30},
        {'kind': 'bars', 'figure': '400', 'says': 'made up:', 'alt': '400 instead of 100', 'rows': [
            ['XGS 136', [['before', 100, '100'], ['XGS 136', 400, '400']]], ['XGS 3300', [['XGS 3300', 200, '200']]]]},
        {'kind': 'seconds', 'figure': '9 of 10', 'says': 'made up:', 'alt': '9 of 10', 'of': 10,
         'rows': [['9.9.8', 'before', 2], ['XGS 136', 'XGS 136', 9]]},
        {'kind': 'sheets', 'figure': '20', 'says': 'made up', 'alt': '20 sheets', 'count': 20},
        {'kind': 'bars', 'figure': '5', 'says': 'made up:', 'alt': '5', 'rows': [['a', [['XGS 136', 5, '5 s']]]]},
        {'kind': 'sheets', 'figure': '3', 'says': 'made up', 'alt': '3 sheets', 'count': 3}]}
CHANGELOG = ('## Unreleased\n\nNothing yet.\n\n## 9.9.9 - 2031-03-01\n\nx\n\n'
             '## %s - 2027-01-02\n\ny\n\n## 0.0.1 - 2026-01-01\n')


class Folder(unittest.TestCase):
    """A tree of its own, with a release 9.9.9 whose picture stands for a drawn one."""
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix='test-release-picture-'))
        self.addCleanup(shutil.rmtree, self.root)
        self.addCleanup(setattr, rp, 'ROOT', rp.ROOT)
        self.addCleanup(setattr, rp, 'RELEASES', rp.RELEASES)
        rp.ROOT, rp.RELEASES = self.root, self.root / 'docs' / 'images' / 'releases'
        (self.root / 'CHANGELOG.md').write_text(CHANGELOG % rp.SINCE, encoding='utf-8')
        for version in ('9.9.9', rp.SINCE):
            self.stands(dict(MADE_UP, version=version))

    def stands(self, figures):
        at = rp.RELEASES / figures['version']
        at.mkdir(parents=True, exist_ok=True)
        (at / 'figures.json').write_text(json.dumps(figures), encoding='utf-8')
        for form in rp.FORMS:
            (at / (form + '.svg')).write_text('<svg data-figures="%s" aria-label="%s">' % (
                rp.digest(figures), html.escape(rp.said(figures))), encoding='utf-8')
        (at / 'light.png').write_bytes(rp.stamped(b'\x89PNG\r\n\x1a\n....IHDR....IDAT....', figures))

    def checked(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            return rp.check(), said.getvalue()


class Check(Folder):
    def test_all_there(self):
        self.assertEqual(self.checked(), (0, ''))

    def test_which_versions(self):
        self.assertEqual(rp.released(CHANGELOG % rp.SINCE), ['9.9.9', rp.SINCE])
        self.assertRaises(ValueError, rp.released, '## 9.9.9 - 2031-03-01\n')

    def test_a_release_without_one(self):
        shutil.rmtree(rp.RELEASES / '9.9.9')
        rc, said = self.checked()
        self.assertEqual(rc, 1)
        self.assertIn('the picture of 9.9.9: it has no figures.json', said)
        self.assertNotIn(rp.SINCE, said)

    def test_figures_changed_after_the_drawing(self):
        figures = copy.deepcopy(MADE_UP)
        figures['figures'][1]['rows'][0][1][1][1] = 401
        (rp.RELEASES / '9.9.9' / 'figures.json').write_text(json.dumps(figures), encoding='utf-8')
        self.assertEqual(rp.wrong('9.9.9'), [f + '.svg is not drawn from these figures' for f in rp.FORMS]
                         + ['light.png is not taken of these figures'])

    def test_a_form_missing(self):
        os.remove(rp.RELEASES / '9.9.9' / 'narrow-dark.svg')
        os.remove(rp.RELEASES / '9.9.9' / 'light.png')
        self.assertEqual(rp.wrong('9.9.9'), ['narrow-dark.svg is not there', 'light.png is not there'])

    def test_the_figures_of_another_release(self):
        shutil.copy(rp.RELEASES / rp.SINCE / 'figures.json', rp.RELEASES / '9.9.9' / 'figures.json')
        self.assertIn('its figures are those of ' + rp.SINCE, rp.wrong('9.9.9'))

    def test_neither_six_nor_three(self):
        self.stands(dict(MADE_UP, figures=MADE_UP['figures'][:3]))
        self.assertEqual(rp.wrong('9.9.9'), [])
        (rp.RELEASES / '9.9.9' / 'figures.json').write_text(
            json.dumps(dict(MADE_UP, figures=MADE_UP['figures'][:4])), encoding='utf-8')
        self.assertEqual(rp.wrong('9.9.9'), ['it has 4 figures: six, or three'])


class Notes(Folder):
    def test_the_lines(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            self.assertEqual(rp.main(['--notes', '9.9.9']), 0)
        block = said.getvalue()
        self.assertTrue(block.startswith('<picture>\n') and block.endswith('\n</picture>\n\n'), block)
        named = re.findall(r'(?:srcset|src)="%s/9\.9\.9/([\w.-]+)"' % re.escape(rp.RAW), block)
        self.assertEqual(named, ['dark.svg', 'light.svg', 'narrow-dark.svg', 'narrow-light.svg', 'light.png'])
        for name in named:
            self.assertTrue((rp.RELEASES / '9.9.9' / name).exists(), name)
        dark, light = '(prefers-color-scheme: dark)', '(prefers-color-scheme: light)'
        self.assertEqual(re.findall(r'media="([^"]+)"', block), [
            '(min-width: 641px) and ' + dark, '(min-width: 641px) and ' + light, dark, light])
        self.assertIn('alt="9.9.9 in six figures, measured on an XGS 136 and an XGS 3300: 1,234 &lt;made up&gt;; 400',
                      block)

    def test_none_without_a_picture(self):
        os.remove(rp.RELEASES / '9.9.9' / 'dark.svg')
        said = io.StringIO()
        with contextlib.redirect_stdout(said), self.assertRaises(SystemExit) as end:
            rp.main(['--notes', '9.9.9'])
        self.assertEqual((said.getvalue(), str(end.exception)), ('', 'the picture of 9.9.9: dark.svg is not there'))

    def test_an_appliance_lists_the_same_changes(self):
        notes = 'What it is.\n\n- tried for an hour\n\n### Fixes\n\n- One ([#1](https://x/1))\n- Two,\n  in two lines\n'
        for changes in (notes, 'No headings.\n\n- One\n- Two\n'):
            self.assertEqual(up.release_lines({'body': rp.notes('9.9.9') + '\n\n' + changes}),
                             up.release_lines({'body': changes}))


class Workflow(unittest.TestCase):
    @unittest.skipIf(os.name == 'nt' or not shutil.which('python3'), 'the lines of release.yml are a Linux shell\'s')
    def test_the_lines_of_release_yml(self):
        flow = (HERE.parent / '.github' / 'workflows' / 'release.yml').read_text(encoding='utf-8')
        step = re.search(r'^( +)python3 tools/release-picture\.py --notes .*?'
                         r'^\1python3 tools/changelog\.py --notes [^\n]*$', flow, re.M | re.S)
        self.assertIsNotNone(step, 'release.yml puts the picture first and the section behind it')
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('CHANGELOG.md', 'tools/release-picture.py', 'tools/changelog.py'):
                pathlib.Path(tmp, name).parent.mkdir(exist_ok=True)
                shutil.copy(HERE.parent / name, pathlib.Path(tmp, name))
            shutil.copytree(rp.RELEASES, pathlib.Path(tmp, 'docs', 'images', 'releases'))
            for version, pictures in ((rp.SINCE, 1), ('1.0.0-beta.1', 0)):
                ran = subprocess.run(['sh', '-c', 'set -eu\n' + step.group(0)], cwd=tmp,
                                     env=dict(os.environ, VERSION=version), capture_output=True, text=True)
                self.assertEqual(ran.returncode, 0, ran.stderr)
                notes = pathlib.Path(tmp, 'notes.md').read_text(encoding='utf-8')
                self.assertEqual(notes.count('<picture>'), pictures)
                self.assertEqual(notes.startswith('<picture>\n'), bool(pictures))
                self.assertIn('\n### ', notes)
                self.assertEqual('::warning::' in ran.stdout, not pictures)


@unittest.skipUnless(PILLOW, 'needs Pillow')
class Drawing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panels = rp.fronts()
        cls.made = {form: rp.picture(MADE_UP, form, cls.panels) for form in rp.FORMS}

    def test_the_figures_are_in_it(self):
        for form, made in self.made.items():
            for f in MADE_UP['figures']:
                self.assertIn('>%s</text>' % f['figure'], made, form)
            self.assertIn('data-figures="%s"' % rp.digest(MADE_UP), made)
            self.assertIn('\u00a9 2031 ', made)
        self.assertNotIn('\u00a9', rp.picture(MADE_UP, 'light', self.panels, still=True))

    def test_minutes_stand_where_they_were(self):
        for form, made in self.made.items():
            first = float(re.search(r'<text x="([\d.]+)"[^>]*>minute 1<', made)[1])
            last = float(re.search(r'<text x="([\d.]+)"[^>]*>30<', made)[1])
            line = r'<path d="(M[^"]+)" fill="none" stroke="%s" stroke-width="3"' % rp.THEMES[form.split('-')[-1]]['a']
            points = [float(v) for v in re.findall(r'[\d.]+', re.search(line, made)[1])]
            top = float(re.search(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>3K<', made)[1]) - 4.5
            low = float(re.search(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>0<', made)[1]) - 4.5
            # the line of 0 for half the time and of the most for the other half
            self.assertEqual(points[:2], [first, low], form)
            self.assertEqual(points[-2:], [last, top], form)
            self.assertEqual(len(points), 2 + 29 * 6)

    def test_a_bar_is_as_long_as_its_value(self):
        for form, made in self.made.items():
            long = {}
            for w, r, colour in re.findall(r'<path d="M[\d.]+ [\d.]+h([\d.]+)a([\d.]+) [^"]*" fill="(#\w+)"/>', made):
                long.setdefault(colour, []).append(float(w) + float(r))
            t = rp.THEMES[form.split('-')[-1]]
            self.assertAlmostEqual(long[t['a']][0] / long[t['old']][0], 4, delta=.02)
            self.assertAlmostEqual(long[t['a']][0] / long[t['b']][0], 2, delta=.02)

    def test_no_words_run_out_of_it(self):
        for figures, forms in ((MADE_UP, self.made), (rp.read(rp.SINCE), None)):
            for form in rp.FORMS:
                made = forms[form] if forms else rp.picture(figures, form, self.panels)
                width = int(re.search(r'viewBox="0 0 (\d+) ', made)[1])
                for x, size, weight, anchor, words in re.findall(
                        r'<text[^>]* x="([\d.]+)" y="[\d.]+" font-family="IBM Plex Sans[^"]*" font-size="([\d.]+)" '
                        r'font-weight="(\d+)" fill="[^"]*"(?: text-anchor="(\w+)")?[^>]*>([^<]*)</text>', made):
                    long = rp.wide(html.unescape(words), float(size), int(weight))
                    left = float(x) - {'': 0, 'middle': long / 2, 'end': long}[anchor]
                    self.assertTrue(16 <= left and left + long <= width - 16, '%s: %s' % (form, words))

    def test_one_turn_and_still_for_who_asks(self):
        for form, made in self.made.items():
            self.assertEqual(set(re.findall(r'\{animation:k\d+ ([^}]*)\}', made)), {'15s infinite both'}, form)
            self.assertIn('@media (prefers-reduced-motion:reduce){*{animation:none!important}}', made)
            for name in re.findall(r'class="(k\d+)"', made):
                self.assertIn('.%s{animation:%s ' % (name, name), made)
            for steps in re.findall(r'@keyframes k\d+\{(.*?\})\}', made):
                self.assertTrue(steps.startswith('0%{') and '}100%{' in steps, steps)

    def test_nothing_from_elsewhere(self):
        for made in self.made.values():
            self.assertEqual(set(re.findall(r'(?:href|src)="|url\((?!data:|#)', made)), set())
            self.assertNotIn('<script', made)

    def test_what_does_not_fit_ends_the_run(self):
        for change, said in (({'says': 'made up ' * 30}, 'there is room for two'),
                             ({'says': 'made up \u4e00'}, 'has no')):
            figures = copy.deepcopy(MADE_UP)
            figures['figures'][0].update(change)
            with self.assertRaises(SystemExit) as end:
                rp.picture(figures, 'light', self.panels)
            self.assertIn(said, str(end.exception))


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    unittest.main(verbosity=2)
