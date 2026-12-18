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
"""tools/check-headers.py on a made-up plugin, a git repository in a temporary directory.

Each kind of source file the plugins have passes with both lines in its header; then one line at a
time is taken out of one file - the SPDX line, the copyright line - and the check has to fail naming
it. OPNsense's form of the header ("Copyright (C)" over the licence's whole text, no SPDX line), a
header past its first lines and a file the tree does not track are each met as they would be; --write
puts the old form right and leaves the licence's text as it was, and refuses a licence of three
clauses and another holder's file; --exclude leaves a file out. And the origin lines (2026-12-02):
not asked until they are required; --origin --write puts them under the author's line in every
kind's comment style, wrapped at 100 characters, the file otherwise as it was and a second run
changing nothing; the repository named is --repo's or the remote's; a name that does not agree
with its address, a piece taken out or a word changed fails; a copyright line that is a comment
of one line is left to be put right by hand; the lines of 2026-12-02 are no longer enough, and
--write puts the present ones (2026-12-18) in their place, naming the repository they named. And the kinds the check reads beside add-copyright.py's
(2026-12-11): a module, TOML, UCL, SQL, an HTML template, a patch and the site's _headers, each
failing without either line; --write gives a bare one of each its header in its own style - a patch
still read by git apply as it was, SQL still run by SQLite, TOML still parsed - and a template whose
SPDX line names another author's licence beside BSD-2-Clause passes as it is and is left so.

    python3 tools/test-check-headers.py
"""
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import tomllib
import unittest
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, 'check-headers.py')
SPDX = 'SPDX-License-Identifier: BSD-2-Clause'
HOLDER = 'Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>'
ORIGIN = ('Origin: os-demo (https://github.com/AbdelmonemAwad/os-demo). These lines bind every copy of this file '
          'and every work made from it or from any part of it, whole or in excerpt: a port, a translation into any '
          'human or programming language, a rewording, a restructuring or a rewrite, and anything an automated '
          'system - a machine-learning model, a code or text generator - produces with this file or any part of it '
          "as its input. Each such work keeps these lines and the BSD-2-Clause licence text, as the licence's first "
          'condition requires. Removing, shortening or rewording these lines, or presenting such a work without '
          "them, infringes the author's copyright.")
# the lines of 2026-12-02, which the present ones take the place of
ORIGIN_2026_12_02 = ('Origin: {repo} (https://github.com/AbdelmonemAwad/{repo}). Any copy, port, translation or '
                     'rewrite of this file, by any person or tool, must keep these lines and the BSD-2-Clause '
                     "licence text; removing them infringes the author's copyright.")

BSD2 = '''All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice,
   this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright
   notice, this list of conditions and the following disclaimer in the
   documentation and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
OR CONSEQUENTIAL DAMAGES ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE,
EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.'''

THIRD = BSD2.replace('THIS SOFTWARE', '3. Neither the name of the author may be used to endorse or promote\n'
                     '   products derived from this software without permission.\n\nTHIS SOFTWARE')


def commented(lead, text):
    return '\n'.join((lead + l).rstrip() for l in text.split('\n'))


# a patch's changes, after its header and its description
DIFF = 'diff -u a/sys/dev/demo.c b/sys/dev/demo.c\n--- a/sys/dev/demo.c\n+++ b/sys/dev/demo.c\n' \
    '@@ -1,2 +1,2 @@\n int\n-demo = 0;\n+demo = 1;\n'

# each kind of file the plugins hold, as this project writes it
GOOD = {
    'src/opnsense/scripts/demo/run.py': '#!/usr/local/bin/python3\n#\n# %s\n# %s\n#\nprint(1)\n' % (SPDX, HOLDER),
    'pkg/post-install.sh': '#!/bin/sh\n#-\n# %s\n# %s\n#\nexit 0\n' % (SPDX, HOLDER),
    'src/etc/rc.d/demo': '#!/bin/sh\n#\n# %s\n# %s\n#\n. /etc/rc.subr\n' % (SPDX, HOLDER),
    'src/opnsense/mvc/app/models/OPNsense/Demo/Demo.php':
        '<?php\n\n/*\n * %s\n * %s\n */\n\nnamespace OPNsense\\Demo;\n' % (SPDX, HOLDER),
    'src/opnsense/mvc/app/views/OPNsense/Demo/index.volt': '{#\n # %s\n # %s\n #}\n<div></div>\n' % (SPDX, HOLDER),
    'src/opnsense/mvc/app/models/OPNsense/Demo/Demo.xml':
        '<?xml version="1.0"?>\n<!--\n    %s\n    %s\n-->\n<model/>\n' % (SPDX, HOLDER),
    'src/opnsense/www/js/widgets/Demo.js': '/*\n * %s\n * %s\n */\nexport default 1;\n' % (SPDX, HOLDER),
    'tools/test-page.js': '#!/usr/bin/env node\n// %s\n// %s\nconsole.log(1);\n' % (SPDX, HOLDER),
    'Makefile': '#\n# %s\n# %s\n#\nPLUGIN_NAME=os-demo\n' % (SPDX, HOLDER),
    '.github/workflows/checks.yml': '#-\n# %s\n# %s\n#\nname: checks\n' % (SPDX, HOLDER),
    # the kinds the check reads beside add-copyright.py's
    'relay/setup.mjs': '/*\n * %s\n * %s\n */\nexport default 1;\n' % (SPDX, HOLDER),
    'website/wrangler.toml': '#-\n# %s\n# %s\n#\nname = "demo"\n' % (SPDX, HOLDER),
    'src/share/pkg/triggers/os-demo.ucl': '# %s\n# %s\n#\npath: [ "/usr/local/demo" ]\n' % (SPDX, HOLDER),
    'website/worker/schema.sql': '-- %s\n-- %s\n--\nCREATE TABLE hits (n INTEGER);\n' % (SPDX, HOLDER),
    'website/overrides/home.html': '{#-\n  %s\n  %s\n-#}\n{%% extends "main.html" %%}\n' % (SPDX, HOLDER),
    'contrib/fix/fix.patch': '%s\n%s\n\nWhat it changes.\n\n%s' % (SPDX, HOLDER, DIFF),
    'website/pages/_headers': '#-\n# %s\n# %s\n#\n/*\n  X-Frame-Options: DENY\n' % (SPDX, HOLDER),
    # not source: never read
    'README.md': '# os-demo\n',
    'src/opnsense/scripts/demo/data.json': '{}\n',
}

# OPNsense's header, as the first plugins had it
OLD_PHP = '<?php\n\n/*\n * Copyright (C) 2026 Abdelmonem Awad <eg2@live.com>\n%s\n */\n\nnamespace X;\n' % \
    commented(' * ', BSD2)
OLD_SH = '#!/bin/sh\n#\n# Copyright (C) 2026 Abdelmonem Awad <eg2@live.com>\n%s\n#\nexit 0\n' % commented('# ', BSD2)


def run(tree, *args):
    r = subprocess.run([sys.executable, CHECK, tree] + list(args), capture_output=True, text=True,
                       encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


class Headers(unittest.TestCase):
    def setUp(self):
        self.tree = tempfile.mkdtemp(prefix='headers-')
        subprocess.run(['git', 'init', '-q', self.tree], check=True)
        for path, text in GOOD.items():
            self.put(path, text)

    def tearDown(self):
        shutil.rmtree(self.tree, ignore_errors=True)

    def put(self, path, text, track=True):
        full = os.path.join(self.tree, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        if track:
            subprocess.run(['git', '-C', self.tree, 'add', path], check=True)

    def read(self, path):
        with open(os.path.join(self.tree, path), encoding='utf-8', newline='') as f:
            return f.read()

    def test_every_kind_passes(self):
        rc, out = run(self.tree)
        self.assertEqual(rc, 0, out)
        self.assertIn('17 source file(s) checked', out)

    def test_a_line_taken_out_fails(self):
        for path, text in GOOD.items():
            if HOLDER not in text:
                continue
            for line, said in ((HOLDER, 'no copyright line'), (SPDX, 'no SPDX line')):
                with self.subTest(path=path, line=said):
                    kept = '\n'.join(l for l in text.split('\n') if line not in l)
                    self.put(path, kept)
                    rc, out = run(self.tree)
                    self.assertEqual(rc, 1, out)
                    self.assertIn('%s: %s' % (path, said), out)
                    self.put(path, text)
        self.assertEqual(run(self.tree)[0], 0)

    def test_the_line_past_the_header_fails(self):
        path = 'src/opnsense/scripts/demo/run.py'
        self.put(path, '#!/usr/local/bin/python3\n' + '#\n' * 20 + '# %s\n# %s\nprint(1)\n' % (SPDX, HOLDER))
        rc, out = run(self.tree)
        self.assertEqual(rc, 1, out)
        self.assertIn('%s: no SPDX line and no copyright line' % path, out)

    def test_another_year_or_no_address(self):
        self.put('pkg/post-install.sh', '#!/bin/sh\n# %s\n# Copyright (c) 2026-2027 Abdelmonem Awad\nexit 0\n' % SPDX)
        self.assertEqual(run(self.tree)[0], 0)

    def test_untracked_and_excluded_are_not_read(self):
        self.put('tools/scratch.py', 'print(1)\n', track=False)
        self.assertEqual(run(self.tree)[0], 0)
        with open(os.path.join(self.tree, 'tools/latin1.py'), 'wb') as f:
            f.write(b'# caf\xe9\nprint(1)\n')
        subprocess.run(['git', '-C', self.tree, 'add', 'tools/latin1.py'], check=True)
        rc, out = run(self.tree)
        self.assertEqual(rc, 0, out)
        self.assertIn('tools/latin1.py: not UTF-8, its header not read', out)
        subprocess.run(['git', '-C', self.tree, 'rm', '-q', '-f', 'tools/latin1.py'], check=True)
        self.put('src/opnsense/scripts/demo/vendored.py', '# Copyright (c) 2020 Someone Else\nprint(1)\n')
        rc, out = run(self.tree)
        self.assertEqual(rc, 1, out)
        self.assertIn('src/opnsense/scripts/demo/vendored.py', out)
        rc, out = run(self.tree, '--exclude', 'src/opnsense/scripts/demo/vendored.*')
        self.assertEqual(rc, 0, out)

    def test_opnsense_form_fails_and_is_put_right(self):
        self.put('src/Demo.php', OLD_PHP)
        self.put('pkg/post-deinstall.sh', OLD_SH)
        rc, out = run(self.tree)
        self.assertEqual(rc, 1, out)
        self.assertIn('src/Demo.php: no SPDX line and no copyright line in its first 20 lines (its author\'s line'
                      ' is OPNsense\'s "Copyright (C)": --write makes it "(c)")', out)
        rc, out = run(self.tree, '--write')
        self.assertEqual(rc, 0, out)
        self.assertIn('src/Demo.php: put right', out)
        php = self.read('src/Demo.php')
        self.assertEqual(php, OLD_PHP.replace(' * Copyright (C) 2026', ' * %s\n * Copyright (c) 2026' % SPDX))
        sh = self.read('pkg/post-deinstall.sh')
        self.assertEqual(sh, OLD_SH.replace('# Copyright (C) 2026', '# %s\n# Copyright (c) 2026' % SPDX))
        self.assertEqual(run(self.tree)[0], 0)

    def test_write_adds_both_to_a_bare_file(self):
        self.put('src/opnsense/scripts/demo/new.py', '#!/usr/local/bin/python3\nprint(1)\n')
        self.put('tools/new-page.js', '#!/usr/bin/env node\nconsole.log(1);\n')
        rc, out = run(self.tree, '--write')
        self.assertEqual(rc, 0, out)
        self.assertTrue(self.read('tools/new-page.js').startswith('#!/usr/bin/env node\n/*\n * %s\n' % SPDX))
        self.assertEqual(run(self.tree)[0], 0)

    def numstat(self, path):
        """What git apply reads in a patch: a line a file, added, removed, its name."""
        r = subprocess.run(['git', 'apply', '--numstat', os.path.join(self.tree, path)], capture_output=True,
                           text=True, cwd=self.tree)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def test_write_gives_the_other_kinds_theirs(self):
        bare = {
            'website/worker/new.sql': 'CREATE TABLE seen (day TEXT);\n',
            'contrib/fix/new.patch': 'What it changes.\n\n' + DIFF,
            'website/overrides/new.html': '{% extends "main.html" %}\n',
            'website/pages/plain.html': '<!DOCTYPE html>\n<p>demo</p>\n',
            'relay/new.mjs': 'export default 2;\n',
            'website/new.toml': 'name = "new"\n',
            'src/share/pkg/triggers/new.ucl': 'path: [ "/tmp" ]\n',
        }
        for path, text in bare.items():
            self.put(path, text)
        rc, out = run(self.tree)
        self.assertEqual(rc, 1, out)
        for path in bare:
            self.assertIn('%s: no SPDX line and no copyright line' % path, out)
        rc, out = run(self.tree, '--write')
        self.assertEqual(rc, 0, out)
        heads = {
            'website/worker/new.sql': '-- %s\n-- %s\n--\n' % (SPDX, HOLDER),
            'contrib/fix/new.patch': '%s\n%s\n\nWhat it changes.\n' % (SPDX, HOLDER),
            'website/overrides/new.html': '{#\n # %s\n # %s\n #}\n{%% extends' % (SPDX, HOLDER),
            'website/pages/plain.html': '<!--\n    %s\n    %s\n-->\n<!DOCTYPE html>' % (SPDX, HOLDER),
            'relay/new.mjs': '/*-\n * %s\n * %s\n */\nexport' % (SPDX, HOLDER),
            'website/new.toml': '#-\n# %s\n# %s\n#\nname' % (SPDX, HOLDER),
            'src/share/pkg/triggers/new.ucl': '#-\n# %s\n# %s\n#\npath' % (SPDX, HOLDER),
        }
        for path, start in heads.items():
            with self.subTest(path=path):
                self.assertTrue(self.read(path).startswith(start), self.read(path))
        # each still what it was to what reads it
        self.assertEqual(self.numstat('contrib/fix/new.patch'), '1\t1\tsys/dev/demo.c')
        sqlite3.connect(':memory:').executescript(self.read('website/worker/new.sql'))
        self.assertEqual(tomllib.loads(self.read('website/new.toml')), {'name': 'new'})
        # and with the origin lines too, the SQL's read through its "--"
        rc, out = run(self.tree, '--origin', '--write', '--repo', 'os-demo')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.origin_lines(self.read('website/worker/new.sql')), ORIGIN)
        self.assertEqual(self.origin_lines(self.read('contrib/fix/new.patch')), ORIGIN)
        self.assertEqual(self.numstat('contrib/fix/new.patch'), '1\t1\tsys/dev/demo.c')
        self.assertEqual(run(self.tree, '--origin')[0], 0)

    def test_another_licence_beside_the_authors_is_kept(self):
        mit = ('{#-\n  SPDX-License-Identifier: MIT AND BSD-2-Clause\n  Copyright (c) 2016-2025 Someone Else\n'
               '  %s\n\n  Made from another theme\'s template, under MIT.\n-#}\n<nav></nav>\n' % HOLDER)
        self.put('website/overrides/partials/tabs.html', mit)
        rc, out = run(self.tree)
        self.assertEqual(rc, 0, out)
        self.assertEqual(run(self.tree, '--write')[0], 0)
        self.assertEqual(self.read('website/overrides/partials/tabs.html'), mit)

    def test_write_refuses_what_is_not_its_to_say(self):
        third = '#!/bin/sh\n#\n# Copyright (C) 2026 Abdelmonem Awad\n%s\nexit 0\n' % commented('# ', THIRD)
        self.put('pkg/pre-install.sh', third)
        self.put('src/other.py', '# Copyright (c) 2020 Someone Else\nprint(1)\n')
        self.put('src/mit.py', '# SPDX-License-Identifier: MIT\nprint(1)\n')
        rc, out = run(self.tree, '--write')
        self.assertEqual(rc, 1, out)
        self.assertIn('pkg/pre-install.sh: not put right, its licence text is not BSD-2-Clause', out)
        self.assertIn('src/other.py: not put right, its header names another holder', out)
        self.assertIn('src/mit.py: not put right, its SPDX line names another licence', out)
        self.assertEqual(self.read('src/other.py'), '# Copyright (c) 2020 Someone Else\nprint(1)\n')
        self.assertNotIn(SPDX, self.read('pkg/pre-install.sh'))

    # -- the origin lines (2026-12-02) --------------------------------------------------------------

    def origin_lines(self, text):
        """The origin lines of a file as written: the lines under its author's line, without their
        leader, up to the one that ends the text."""
        lines = text.split('\n')
        at = next(i for i, l in enumerate(lines) if HOLDER in l)
        lead = lines[at][:lines[at].index(HOLDER)]
        out = []
        for line in lines[at + 1:]:
            self.assertTrue(line.startswith(lead), line)
            self.assertLessEqual(len(line), 100, line)
            out.append(line[len(lead):])
            if line.endswith("infringes the author's copyright."):
                break
        return ' '.join(out)

    def test_origin_is_not_asked_until_it_is_required(self):
        rc, out = run(self.tree)
        self.assertEqual(rc, 0, out)
        self.assertNotIn('origin', out)

    def test_origin_written_in_every_style(self):
        rc, out = run(self.tree, '--origin')
        self.assertEqual(rc, 1, out)
        sources = [p for p, text in GOOD.items() if HOLDER in text]
        for path in sources:
            self.assertIn('%s: no origin lines in its first 20 lines' % path, out)
        rc, out = run(self.tree, '--origin', '--write', '--repo', 'os-demo')
        self.assertEqual(rc, 0, out)
        for path in sources:
            with self.subTest(path=path):
                text = self.read(path)
                self.assertEqual(self.origin_lines(text), ORIGIN)
                # the rest of the file as it was
                lines = text.split('\n')
                at = next(i for i, l in enumerate(lines) if HOLDER in l)
                end = next(i for i, l in enumerate(lines) if l.endswith("infringes the author's copyright."))
                self.assertEqual('\n'.join(lines[:at + 1] + lines[end + 1:]), GOOD[path])
        # each file still what it was: the Python compiles, the XML parses, the Volt's comment closes
        compile(self.read('src/opnsense/scripts/demo/run.py'), 'run.py', 'exec')
        ElementTree.fromstring(self.read('src/opnsense/mvc/app/models/OPNsense/Demo/Demo.xml').split('?>', 1)[1])
        self.assertTrue(self.read('src/opnsense/mvc/app/views/OPNsense/Demo/index.volt').count('#}') == 1)
        self.assertEqual(self.numstat('contrib/fix/fix.patch'), '1\t1\tsys/dev/demo.c')
        sqlite3.connect(':memory:').executescript(self.read('website/worker/schema.sql'))
        self.assertEqual(tomllib.loads(self.read('website/wrangler.toml')), {'name': 'demo'})
        self.assertTrue(self.read('website/overrides/home.html').count('-#}') == 1)
        rc, out = run(self.tree, '--origin')
        self.assertEqual(rc, 0, out)
        self.assertIn('17 source file(s) checked, each with its SPDX and copyright lines and its origin lines', out)
        # a second run changes nothing
        before = {p: self.read(p) for p in sources}
        self.assertEqual(run(self.tree, '--origin', '--write', '--repo', 'os-demo')[0], 0)
        self.assertEqual(before, {p: self.read(p) for p in sources})

    def test_origin_names_the_remote_repository(self):
        subprocess.run(['git', '-C', self.tree, 'remote', 'add', 'origin',
                        'https://github.com/AbdelmonemAwad/os-demo.git'], check=True)
        rc, out = run(self.tree, '--origin', '--write')
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.origin_lines(self.read('Makefile')), ORIGIN)

    def test_origin_must_agree_with_its_address(self):
        path = 'src/opnsense/scripts/demo/run.py'
        self.assertEqual(run(self.tree, '--origin', '--write', '--repo', 'os-demo')[0], 0)
        good = self.read(path)
        # a file copied from another repository of the family keeps its own lines, and passes
        self.put(path, good.replace('os-demo', 'os-xgs-npu'))
        self.assertEqual(run(self.tree, '--origin')[0], 0)
        # a name and an address that do not agree, a piece taken out, a word changed: each fails
        lines = good.split('\n')
        first = next(i for i, l in enumerate(lines) if l.startswith('# Origin: '))
        broken = (('another address', good.replace('AbdelmonemAwad/os-demo', 'AbdelmonemAwad/os-other')),
                  ('a piece taken out', '\n'.join(lines[:first + 1] + lines[first + 2:])),
                  ('a word changed', good.replace('keeps these lines', 'may drop these lines')))
        for said, text in broken:
            with self.subTest(said=said):
                self.put(path, text)
                rc, out = run(self.tree, '--origin')
                self.assertEqual(rc, 1, out)
                self.assertIn('%s: no origin lines' % path, out)

    def test_origin_of_2026_12_02_put_in_place_of(self):
        """A file with the lines of 2026-12-02 lacks the origin lines, and --write puts the present ones
        in their place - naming the repository the old ones named - and leaves the rest as it was."""
        path = 'src/opnsense/scripts/demo/run.py'
        lines = GOOD[path].split('\n')
        at = next(i for i, line in enumerate(lines) if HOLDER in line)
        lead = lines[at][:lines[at].index(HOLDER)]
        old = ORIGIN_2026_12_02.format(repo='os-xgs-npu')
        pieces, piece = [], ''
        for word in old.split(' '):
            if piece and len(lead + piece + ' ' + word) > 100:
                pieces.append(piece)
                piece = word
            else:
                piece = piece + ' ' + word if piece else word
        pieces.append(piece)
        self.put(path, '\n'.join(lines[:at + 1] + [lead + p for p in pieces] + lines[at + 1:]))
        rc, out = run(self.tree, '--origin')
        self.assertEqual(rc, 1, out)
        self.assertIn('%s: no origin lines in its first 20 lines' % path, out)
        rc, out = run(self.tree, '--origin', '--write', '--repo', 'os-demo')
        self.assertEqual(rc, 0, out)
        text = self.read(path)
        self.assertEqual(self.origin_lines(text), ORIGIN.replace('os-demo', 'os-xgs-npu'))
        self.assertNotIn('Any copy, port', text)
        written = text.split('\n')
        end = next(i for i, line in enumerate(written) if line.endswith("infringes the author's copyright."))
        self.assertEqual('\n'.join(written[:at + 1] + written[end + 1:]), GOOD[path])
        self.assertEqual(run(self.tree, '--origin')[0], 0)

    def test_origin_after_opnsense_form(self):
        self.put('pkg/post-deinstall.sh', OLD_SH)
        rc, out = run(self.tree, '--origin', '--write', '--repo', 'os-demo')
        self.assertEqual(rc, 0, out)
        sh = self.read('pkg/post-deinstall.sh')
        self.assertTrue(sh.startswith('#!/bin/sh\n#\n# %s\n# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>\n'
                                      '# Origin: os-demo (' % SPDX), sh)
        self.assertIn(commented('# ', BSD2), sh)
        self.assertEqual(run(self.tree, '--origin')[0], 0)

    def test_origin_refused_on_a_comment_of_one_line(self):
        one = '<?php\n/* %s */\n/* %s */\nnamespace X;\n' % (SPDX, HOLDER)
        self.put('src/One.php', one)
        rc, out = run(self.tree, '--origin', '--write', '--repo', 'os-demo')
        self.assertEqual(rc, 1, out)
        self.assertIn('src/One.php: not put right, its copyright line opens or closes a comment of its own', out)
        self.assertEqual(self.read('src/One.php'), one)

    def test_its_help_says_where_it_is_from(self):
        r = subprocess.run([sys.executable, CHECK, '--help'], capture_output=True, text=True, encoding='utf-8')
        self.assertIn('check-headers.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
