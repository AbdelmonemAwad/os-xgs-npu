#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""tools/check-headers.py on a made-up plugin, a git repository in a temporary directory.

Each kind of source file the plugins have passes with both lines in its header; then one line at a
time is taken out of one file - the SPDX line, the copyright line - and the check has to fail naming
it. OPNsense's form of the header ("Copyright (C)" over the licence's whole text, no SPDX line), a
header past its first lines and a file the tree does not track are each met as they would be; --write
puts the old form right and leaves the licence's text as it was, and refuses a licence of three
clauses and another holder's file; --exclude leaves a file out.

    python3 tools/test-check-headers.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, 'check-headers.py')
SPDX = 'SPDX-License-Identifier: BSD-2-Clause'
HOLDER = 'Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>'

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
        self.assertIn('10 source file(s) checked', out)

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

    def test_its_help_says_where_it_is_from(self):
        r = subprocess.run([sys.executable, CHECK, '--help'], capture_output=True, text=True, encoding='utf-8')
        self.assertIn('check-headers.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)', r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
