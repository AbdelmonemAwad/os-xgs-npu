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
"""tools/check-style.py on a made-up tree, a git repository of its own, one file per language.

For each language: a fault of a rule the whole tree is held to is found without --changed; a fault of a
TRANSITIONAL rule passes on an old line and is found on a line a later commit adds; the same line marked
as an exception passes; and what PERMANENT allows - a long message in C, `: ${X:=y}` in sh, the "#-"
header line, a migration's class name - passes. Each tool is the one checks.yml installs, found as
check-style.py finds it (CHECKSTYLE9, PHPCS, ESLINT_DIR).

    python3 tools/test-check-style.py
"""

import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cs', os.path.join(HERE, 'check-style.py'))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

# a git run - this test's and check-style.py's own - that a GIT_DIR or GIT_WORK_TREE in the environment
# cannot send into another repository
for _k in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'):
    os.environ.pop(_k, None)
ENV = dict(os.environ)
ENV.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')

# (path, the old text: clean but for one TRANSITIONAL fault, line added later with that fault again,
#  the same line marked, a fault of a whole-tree rule)
CASES = {
    'c': ('contrib/x/x.c',
          '#include <sys/param.h>\n\nstatic int\nx_get(int v)\n{\n\tif (v) return (1);\n'
          '\tprintf("a message that is grepped for, which style(9) never breaks up to fit, however long the line it is on runs: %d\\n", v);\n'
          '\treturn (0);\n}\n',
          '\tif (v > 1) return (2);\n',
          '\tif (v > 2) return (3);\t/* style-exception: a row of the table above */\n',
          '\tif(v > 3)\n\t\treturn (4);\n'),
    'python': ('src/x.py',
               '#!/usr/bin/env python3\n#-\n# header\nl = 1\nprint(l)\n',
               'l = 2\n',
               'l = 3  # noqa: E741\n',
               'import os, sys\n'),
    'sh': ('install/x.sh',
           '#!/bin/sh\n: ${WAIT:=90}\necho $WAIT\n',
           'echo $1\n',
           '# shellcheck disable=SC2086\necho $2\n',
           'if [ "$1" == x ]; then echo; fi\n'),
    'php': ('src/opnsense/mvc/app/models/OPNsense/X/Migrations/M1_0_0.php',
            '<?php\n\nnamespace OPNsense\\X\\Migrations;\n\nclass M1_0_0\n{\n    public function run()\n    {\n'
            '        if (\n            true) {\n            return 1;\n        }\n        return 0;\n    }\n}\n',
            '    public function other()\n    {\n        if (\n            true) {\n            return 1;\n'
            '        }\n        return 0;\n    }\n',
            '    // phpcs:disable PSR12.ControlStructures.ControlStructureSpacing -- a test of the marker\n'
            '    public function marked()\n    {\n        if (\n            true) {\n            return 1;\n'
            '        }\n        return 0;\n    }\n    // phpcs:enable\n',
            '    public function bad()\n    {\n        if(true){ return 1; }\n        return 0;\n    }\n'),
    'yaml': ('.github/x.yml',
             '#-\n# header\non:\n  push:\n    branches: [ main ]\nx: 1 # one space\n',
             'y: 2 # one space\n',
             'z: 3 # yamllint disable-line rule:comments\n',
             'w:   4\n'),
    'js': ('relay/x.js',
           "function f(s) {\n    try {\n        JSON.parse(s);\n    } catch (e) {}\n}\nf('1');\n",
           "function g(s) {\n    try {\n        JSON.parse(s);\n    } catch (e) {}\n}\ng('2');\n",
           "function h(s) {\n    try {\n        JSON.parse(s);\n    } catch (e) {} // eslint-disable-line no-empty\n}\n"
           "h('3');\n",
           'f("double");\n'),
    'volt': ('src/opnsense/mvc/app/views/OPNsense/X/x.volt',
             '<div>\n    {{ lang._("x") }}\n</div>\n<script>\n    let a = {{ first }};\n</script>\n',
             '<script>\n    let b = {{ second }};\n</script>\n',
             '<script>\n    // style-exception: a test of the marker\n    let c = {{ third }};\n</script>\n',
             '<p>\n\t{{ y }}\n</p>\n'),
}


class Style(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, 'tools'))
        shutil.copy(os.path.join(HERE, 'check-style.py'), os.path.join(self.tmp, 'tools'))
        self.git('init', '-q')
        cs.ROOT = self.tmp
        cs.LINES.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def git(self, *args):
        subprocess.run(['git'] + list(args), cwd=self.tmp, env=ENV, check=True, capture_output=True)

    def put(self, path, text, commit):
        full = os.path.join(self.tmp, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
        self.git('add', path)
        self.git('commit', '-qm', commit)
        cs.LINES.clear()

    def check(self, lang, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cs.main(['--only', lang] + list(args))
        return rc, out.getvalue()

    def add_before_end(self, lang, path, old, line):
        """old text with line put in where the language allows one more statement"""
        if lang == 'c':
            return old.replace('\treturn (0);\n}\n', line + '\treturn (0);\n}\n')
        if lang == 'php':
            return old[:old.rindex('}')] + line + '}\n'
        return old + line

    def each(self, lang):
        path, old, later, marked, bad = CASES[lang]
        with self.subTest(lang=lang, case='old text, its transitional fault and what PERMANENT allows'):
            self.put(path, old, 'old')
            rc, out = self.check(lang)
            self.assertEqual(rc, 0, out)
        if later:
            with self.subTest(lang=lang, case='the transitional fault again, on a line a change adds'):
                self.put(path, self.add_before_end(lang, path, old, later), 'later')
                rc, out = self.check(lang, '--changed', 'HEAD~1')
                self.assertEqual(rc, 1, out)
                self.assertIn('on the changed lines', out)
                rc, out = self.check(lang)
                self.assertEqual(rc, 0, 'a changed-line rule held on the whole tree:\n' + out)
            with self.subTest(lang=lang, case='the same, marked as an exception where it is'):
                self.put(path, self.add_before_end(lang, path, old, marked), 'marked')
                rc, out = self.check(lang, '--changed', 'HEAD~1')
                self.assertEqual(rc, 0, out)
        with self.subTest(lang=lang, case='a fault of a rule the whole tree is held to'):
            self.put(path, self.add_before_end(lang, path, old, bad), 'bad')
            rc, out = self.check(lang)
            self.assertEqual(rc, 1, 'not found - an instrument that reads nothing:\n' + out)

    def test_c(self):
        if not os.path.isfile(cs.CHECKSTYLE9):
            self.fail('CHECKSTYLE9 names no file: checks.yml fetches checkstyle9.pl before this runs')
        self.each('c')

    def test_python(self):
        self.each('python')

    def test_sh(self):
        self.each('sh')

    def test_php(self):
        self.each('php')

    def test_yaml(self):
        self.each('yaml')

    def test_js(self):
        self.each('js')

    def test_volt(self):
        self.each('volt')

    def test_a_name_no_page_has(self):
        """A page's script that asks a name nobody declares stops there in the browser (#1494)"""
        path = 'src/opnsense/mvc/app/views/OPNsense/X/y.volt'
        page = ('<script>\n    const words = {on: "{{ lang._(\'On\') }}", rows: {{ rows|json_encode }}};\n'
                '    {# a word of Volt\'s own: nowhere #}\n    {% if advanced %}\n    $(function () { draw(words); });\n'
                '    {% endif %}\n</script>\n<script src="/ui/js/x.js">nowhere();</script>\n<p>nowhere</p>\n'
                '<script>\n    function draw(w) {\n        ajaxGet("/api/x", {}, () => $("#x").text(w.on));\nMORE    }\n</script>\n')
        self.put(path, page.replace('MORE', ''), 'a page and its two scripts')
        rc, out = self.check('volt')
        self.assertEqual(rc, 0, 'a name one script has from another, or Volt\'s own part, taken for a fault:\n' + out)
        self.put(path, page.replace('MORE', '        if (!done) { return; }\n'), 'a name that is nowhere')
        rc, out = self.check('volt')
        self.assertEqual(rc, 1, out)
        self.assertIn("%s:13: [volt no-undef] 'done' is not defined." % path, out)
        self.assertEqual(out.count('[volt no-undef]'), 1, out)     # on GitHub an annotation names it once more

    def test_exceptions_listed(self):
        path, old, _, marked, _ = CASES['python']
        self.put(path, old + marked, 'marked')
        rc, out = self.check('python', '--exceptions')
        self.assertIn('src/x.py:6: [python] l = 3  # noqa: E741', out)
        self.assertIn('1 exceptions marked in the code', out)

    def test_own_text_is_no_exception(self):
        self.put('tools/check-style.py', '"""`# noqa: E741` names a marker"""\n', 'own')
        rc, out = self.check('python', '--exceptions')
        self.assertIn('0 exceptions marked in the code', out)

    def test_changed_lines_whatever_the_diff_config(self):
        path, old, later, _, _ = CASES['python']
        self.put(path, old, 'old')
        self.put(path, old + later, 'later')
        saved = {k: os.environ.get(k) for k in ('GIT_CONFIG_COUNT', 'GIT_CONFIG_KEY_0', 'GIT_CONFIG_VALUE_0')}
        os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='diff.noprefix', GIT_CONFIG_VALUE_0='true')
        try:
            rc, out = self.check('python', '--changed', 'HEAD~1')
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.assertEqual(rc, 1, 'a diff.noprefix of the one running it left the changed lines unread:\n' + out)

    def test_unreadable_file_left_to_sh_n(self):
        self.put('install/image-fchemmc.sh', '#!/bin/sh\necho "${x:-it\'s}"\n', 'unreadable')
        rc, out = self.check('sh')
        self.assertEqual(rc, 0, out)
        self.assertIn('0 files', out)


if __name__ == '__main__':
    unittest.main()
