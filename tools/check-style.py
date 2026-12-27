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
"""Each language's style guide, held by a free tool: on the whole tree, and in full on the lines a change makes.

    python3 tools/check-style.py                  the whole tree, to the rules it meets; exit 1 on a finding
    python3 tools/check-style.py --changed REV    and each guide in full, on the lines changed since REV
    python3 tools/check-style.py --exceptions     every exception marked in the code
    python3 tools/check-style.py --only python    one language (repeatable)

The guides, as CONTRIBUTING.md ("Style guides, and the tools that hold the code to them") names them:

    C (drivers, tools)   FreeBSD style(9), by FreeBSD's tools/build/checkstyle9.pl - the checker style(9)
                         itself names - fetched from freebsd-src at a pinned commit (it is GPL-2.0, so it
                         is run here and not copied in): CHECKSTYLE9 names the file
    Python               PEP 8, by ruff's pycodestyle rules (E, W); pyflakes runs in the syntax job
    POSIX sh             the Shell Command Language as FreeBSD's sh runs it, by ShellCheck (-s sh)
    PHP                  PSR-12 as OPNsense's core holds its own (its ruleset.xml), by PHP_CodeSniffer
                         (PHPCS names the command)
    JavaScript           ESLint's recommended rules, in the layout each part already has (ESLINT_DIR
                         names the npm prefix ESLint is installed under)
    YAML                 yamllint's default rules
    Volt                 no free tool reads Volt: its layout - four spaces, no tab, no trailing space -
                         and the scripts in it by ESLint's recommended rules, Volt's own part left blank

TWO LEVELS, and why. The tree was written before any of these ran on it, and the house rule is that old
code is not rewritten to a style (CONTRIBUTING.md, "House style"): a driver rewritten for its layout is
a driver to build and run on an appliance again, with its citations in docs/ moved. So the whole tree
is held to every rule of each guide it already meets - most of them - and a rule it does not yet meet
everywhere is held on the lines a change adds or alters (--changed), so that what is new is written to
the guide in full and the old text comes to it as it is touched. TRANSITIONAL names those rules, each
with what the tree held of it on 2026-12-11 (main at 1156f342); a rule whose count reaches 0 leaves
TRANSITIONAL and is held on the whole tree from then on. PERMANENT names where this project differs
from a guide for good, each with its reason.

AN EXCEPTION is marked where it is, so that review reads it and a grep finds it: each tool's own marker
(`# noqa: E741`, `// phpcs:ignore Sniff.Name -- why`, `# shellcheck disable=SC2046`,
`# yamllint disable-line rule:line-length`, `// eslint-disable-next-line rule`), and in C and Volt,
which have none, `style-exception: <why>` in a comment on the line or the line above. --exceptions lists
every one.

A null reading is not a result: checkstyle9.pl must account for every file it was given and the others
must answer in the form they promise, or this stops. tools/test-check-style.py plants a fault of each
kind in a made-up tree and sees it found, and sees what is allowed pass.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- the rules -------------------------------------------------------------------------------------

# Where this project differs from a guide for good.
PERMANENT = {
    # style(9) prefers 80 columns and allows "a slightly longer line" where it is clearer; the drivers
    # are written to 120, as OPNsense's PHP is by its ruleset. A message is never broken up to fit
    # (style(9): "anything that is frequently grepped for"): c_holds_a_message(). style(9) lets a brace
    # that is not needed be left out, which checkstyle9.pl's "encouraged" warning does not.
    'c': {'line over 80 characters', 'braces {} are encouraged even for single statement blocks'},
    # OPNsense's own style-python runs pycodestyle with --ignore=E501 (core's Mk/style.mk). The header's
    # opening "#-" is not taken for a block comment (python_findings()).
    'python': {'E501'},
    # SC2223: `: ${VAR:=default}` is the idiom of FreeBSD's rc scripts and of every hook here.
    # SC2016: `php -r '...$config...'` and awk programs are single-quoted on purpose.
    'sh': {'SC2223', 'SC2016'},
    # OPNsense's framework names these and core's own carry the same: a migration class M1_2_0, an
    # authenticator's _authenticate(); a script under scripts/ declares its functions and runs, as
    # core's do. sniff:part-of-the-path.
    'php': {'Squiz.Classes.ValidClassName.NotPascalCase:/Migrations/',
            'PSR2.Methods.MethodDeclaration.Underscore:/library/OPNsense/Auth/',
            'PSR1.Files.SideEffects.FoundWithSymbols:/scripts/',
            'PSR1.Files.SideEffects.FoundWithSymbols:tools/selfcheck/'},
    # In ESLINT_CONFIG: an unused `catch (e)` binding is how the code says "any failure" (caughtErrors:
    # none, ESLint's default until 9); the plugin and the relay indent by four and quote with ', the
    # site by two and with ", each as it was written.
    'js': set(),
    # In YAML_CONFIG: `[ main ]`, as GitHub's own starter workflows write it; `on:` is GitHub's key, not
    # a truthy value; a workflow opens without "---".
    'yaml': set(),
    'volt': set(),
}

# Rules the whole tree does not yet meet everywhere: held on changed lines only. Counts of 2026-12-11.
TRANSITIONAL = {
    'c': {
        'line over 120 characters': 53,        # 51 comment lines; npuflow.c's sysctl handler, octep.h's OCTEP_SDP_INFO
        'trailing statements should be on next line': 22,   # `if (x) y;`, table rows: npuflow.c 15, npuipsec.c 4
        'parentheses required on return': 3,   # fchemmc.c
        'Block comments use a leading /* on a separate line': 10,
        'Block comments use a trailing */ on a separate line': 6,
        'Block comments use * on subsequent lines': 3,
        'Block comments should align the * on each line': 1,
    },
    'python': {'E741': 72, 'E101': 66, 'E261': 51, 'E226': 41, 'E402': 9, 'E731': 6, 'E302': 4, 'W191': 3,
               'E116': 3, 'E305': 3, 'E225': 3, 'E306': 2, 'E702': 2, 'W605': 2},
    'sh': {'SC2086': 60, 'SC2046': 22, 'SC2034': 10, 'SC2162': 5, 'SC2015': 5, 'SC2094': 4, 'SC2035': 4,
           'SC1003': 2, 'SC2209': 2, 'SC2116': 2, 'SC2020': 2, 'SC2012': 2, 'SC2329': 1, 'SC2294': 1,
           'SC2181': 1, 'SC2174': 1, 'SC2154': 1, 'SC2140': 1, 'SC2059': 1, 'SC2004': 1, 'SC1010': 1,
           'SC1007': 1},
    'php': {'Generic.Files.LineLength.TooLong': 44,
            'PSR12.ControlStructures.ControlStructureSpacing.FirstExpressionLine': 6,
            'PSR12.ControlStructures.ControlStructureSpacing.CloseParenthesisLine': 6,
            'PSR2.Methods.FunctionCallSignature.MultipleArguments': 4,
            'PSR2.Methods.FunctionCallSignature.CloseBracketLine': 3,
            'PSR2.Methods.FunctionCallSignature.ContentAfterOpenBracket': 3,
            'PSR2.Methods.FunctionCallSignature.Indent': 3,
            'PSR12.Files.FileHeader.SpacingAfterTagBlock': 1},
    'js': {'@stylistic/max-len': 14, '@stylistic/indent': 6, 'no-useless-assignment': 4, 'no-empty': 3,
           'no-unused-vars': 1, 'preserve-caught-error': 1, 'no-irregular-whitespace': 1, 'no-useless-escape': 1},
    'yaml': {'line-length': 52, 'comments': 5, 'comments-indentation': 1},
    'volt': {'no-unused-vars': 4, 'no-useless-escape': 2},     # of 2026-12-27, when the pages' scripts were first read
}

# A file a tool cannot read at all, with why. The syntax job's `sh -n` still reads it.
UNREADABLE = {
    # ShellCheck stops at line 94, "${kmajor:-of the image's release}": an apostrophe inside a
    # double-quoted ${x:-...}, which bash and ShellCheck take for an opening quote and FreeBSD's sh for a
    # letter. Rewording that message makes the file readable; it is the XGS 87 image's script.
    'install/image-fchemmc.sh': 'sh',
}

CHECKSTYLE9 = os.environ.get('CHECKSTYLE9', '')
PHPCS = os.environ.get('PHPCS', 'phpcs')
ESLINT_DIR = os.environ.get('ESLINT_DIR', '')

MARKERS = re.compile(r'style-exception:|# noqa|phpcs:(?:ignore|disable)|shellcheck disable=|yamllint disable|'
                     r'eslint-disable')

# --- the files -------------------------------------------------------------------------------------


def tracked():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode('utf-8').split('\0') if p and os.path.isfile(os.path.join(ROOT, p))]


def first_line(path):
    try:
        with open(os.path.join(ROOT, path), 'rb') as fh:
            return fh.readline(200).decode('utf-8', 'replace')
    except OSError:
        return ''


def language(path):
    """the language a tracked file is checked as, or None"""
    name = path.rsplit('/', 1)[-1]
    ext = name.rsplit('.', 1)[-1] if '.' in name else ''
    if ext in ('c', 'h'):
        return 'c'
    if ext == 'py':
        return 'python'
    if ext in ('php', 'inc'):
        return 'php'
    if ext == 'volt':
        return 'volt'
    if ext in ('js', 'mjs'):
        return 'js'
    if ext in ('yml', 'yaml'):
        # a configd template is Jinja that renders YAML, not YAML
        return None if path.startswith('src/opnsense/service/templates/') else 'yaml'
    head = first_line(path)
    if ext == 'sh' or head.startswith('#!/bin/sh'):
        return 'sh'
    if not ext and head.startswith('#!') and 'python' in head:
        return 'python'
    return None


LINES = {}


def line_of(path, n):
    if path not in LINES:
        with open(os.path.join(ROOT, path), encoding='utf-8', errors='replace') as fh:
            LINES[path] = fh.read().split('\n')
    lines = LINES[path]
    return lines[n - 1] if 0 < n <= len(lines) else ''


def marked(path, n):
    """an exception marked on the line or the line above (C and Volt, which have no marker of their own)"""
    return 'style-exception:' in line_of(path, n) or 'style-exception:' in line_of(path, n - 1)


def c_holds_a_message(path, n):
    """style(9): a message that is grepped for is not broken up to fit, so its line may run long"""
    return '"' in re.sub(r'/\*.*?(\*/|$)|//.*$', '', line_of(path, n))

# --- the tools: each gives [(path, line, rule, message)] for the files it is given -----------------


def run(cmd, ok=(0, 1), cwd=None):
    p = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True)
    if p.returncode not in ok:
        sys.exit('%s stopped with %d: %s' % (cmd[0], p.returncode, (p.stderr or p.stdout).strip()[:500]))
    return p


def c_findings(files, full):
    if not CHECKSTYLE9 or not os.path.isfile(CHECKSTYLE9):
        sys.exit('checkstyle9.pl not found: set CHECKSTYLE9 (checks.yml fetches it at a pinned commit)')
    found = []
    pat = re.compile(r'^(.+?):(\d+): (ERROR|WARNING): (.*)$')
    for f in files:
        p = run(['perl', CHECKSTYLE9, '--no-tree', '--no-color', '--terse', '-f', f])
        if 'lines checked' not in p.stdout:
            sys.exit('checkstyle9.pl did not read %s: %s' % (f, (p.stderr or p.stdout).strip()[:300]))
        for line in p.stdout.splitlines():
            m = pat.match(line)
            # the whole tree is held to the checker's errors; a changed line to its warnings as well
            if m and (m.group(3) == 'ERROR' or full):
                found.append((f, int(m.group(2)), m.group(4).strip(), 'style(9) ' + m.group(3).lower()))
    return found


def python_findings(files, full):
    p = run(['ruff', 'check', '--isolated', '--no-cache', '--preview', '--select', 'E,W',
             '--output-format', 'json', '--exit-zero'] + files, ok=(0,))
    found = []
    for item in json.loads(p.stdout):
        path = os.path.relpath(item['filename'], ROOT).replace(os.sep, '/')
        n = item['location']['row']
        if item['code'] == 'E265' and line_of(path, n).strip() == '#-':
            continue
        found.append((path, n, item['code'], item['message']))
    return found


def sh_findings(files, full):
    p = run(['shellcheck', '-s', 'sh', '-S', 'style', '-f', 'json1'] + files)
    return [(c['file'], c['line'], 'SC%d' % c['code'], c['message']) for c in json.loads(p.stdout)['comments']]


PHP_RULESET = '''<?xml version="1.0"?>
<ruleset name="os-xgs-npu">
  <description>OPNsense core's ruleset.xml at 26.7: PSR-12 and three sniffs more</description>
  <rule ref="Squiz.WhiteSpace.SemicolonSpacing"/>
  <rule ref="Generic.CodeAnalysis.EmptyStatement"/>
  <rule ref="Generic.CodeAnalysis.EmptyPHPStatement"/>
  <rule ref="PSR12"/>
</ruleset>
'''


def php_findings(files, full):
    with tempfile.TemporaryDirectory() as tmp:
        ruleset = os.path.join(tmp, 'ruleset.xml')
        with open(ruleset, 'w', encoding='utf-8') as fh:
            fh.write(PHP_RULESET)
        # phpcs 4 answers 0 clean, 1 or 2 with findings (fixable or not), 3 both
        p = run(PHPCS.split() + ['--standard=' + ruleset, '--extensions=php,inc', '--report=json', '-q'] + files,
                ok=(0, 1, 2, 3))
    report = json.loads(p.stdout)['files']
    if len(report) != len(files):
        sys.exit('phpcs read %d of the %d files it was given' % (len(report), len(files)))
    found = []
    for path, rep in report.items():
        path = os.path.relpath(path, ROOT).replace(os.sep, '/')
        found += [(path, m['line'], m['source'], m['message']) for m in rep['messages']]
    return found


ESLINT_CONFIG = '''
import js from "@eslint/js";
import globals from "globals";
import stylistic from "@stylistic/eslint-plugin";
const layout = (indent, quote) => ({
  "@stylistic/indent": ["error", indent, {SwitchCase: 1}],
  "@stylistic/quotes": ["error", quote, {avoidEscape: true, allowTemplateLiterals: "always"}],
  "@stylistic/semi": ["error", "always"],
  "@stylistic/max-len": ["error", {code: 120, ignoreStrings: true, ignoreTemplateLiterals: true, ignoreUrls: true}],
});
export default [
  {files: ["**/*.js", "**/*.mjs"], plugins: {"@stylistic": stylistic},
   languageOptions: {ecmaVersion: "latest", sourceType: "module",
     globals: {...globals.browser, ...globals.node, ...globals.serviceworker,
               $: "readonly", jQuery: "readonly", BaseWidget: "readonly", BaseTableWidget: "readonly",
               BaseGaugeWidget: "readonly", ajaxGet: "readonly", ajaxCall: "readonly"}},
   rules: {...js.configs.recommended.rules, "no-unused-vars": ["error", {caughtErrors: "none"}],
           ...layout(4, "single")}},
  {files: ["website/pages/assets/site.js"], languageOptions: {sourceType: "script"}},
  {files: ["website/**"], rules: layout(2, "double")},
];
'''


def eslint(name, config, files, base):
    """ESLint's findings on the files, under a configuration written beside its modules"""
    if not ESLINT_DIR or not os.path.isdir(os.path.join(ESLINT_DIR, 'node_modules', 'eslint')):
        sys.exit('ESLint not found: set ESLINT_DIR to the npm prefix checks.yml installs it under')
    path = os.path.join(ESLINT_DIR, name)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(config)
    p = run([os.path.join(ESLINT_DIR, 'node_modules', '.bin', 'eslint'), '--no-config-lookup', '-c', path,
             '-f', 'json'] + files, cwd=base)
    report = json.loads(p.stdout)
    if len(report) != len(files):
        sys.exit('ESLint read %d of the %d files it was given' % (len(report), len(files)))
    found = []
    for rep in report:
        path = os.path.relpath(rep['filePath'], base).replace(os.sep, '/')
        found += [(path, m.get('line', 0), m.get('ruleId') or 'parse', m['message']) for m in rep['messages']]
    return found


def js_findings(files, full):
    return eslint('eslint.config.mjs', ESLINT_CONFIG, files, ROOT)


YAML_CONFIG = ('{extends: default, rules: {document-start: disable, truthy: {check-keys: false}, '
               'brackets: {max-spaces-inside: 1}, line-length: {max: 120}}}')


def yaml_findings(files, full):
    p = run(['yamllint', '-f', 'parsable', '-d', YAML_CONFIG] + files)
    found = []
    pat = re.compile(r'^(.+?):(\d+):\d+: \[(error|warning)\] (.*?) \(([\w-]+)\)$')
    for line in p.stdout.splitlines():
        m = pat.match(line)
        if not m:
            continue
        path, n, msg, rule = m.group(1), int(m.group(2)), m.group(4), m.group(5)
        # the header's opening "#-" is a header, not a comment that forgot its space
        if rule == 'comments' and 'starting space' in msg and line_of(path, n).strip() == '#-':
            continue
        found.append((path, n, rule, msg))
    return found


# A page's own script begins with these names there: jQuery, what OPNsense's opnsense.js, opnsense_ui.js and
# opnsense_status.js define, and the libraries its layout loads. A page that uses one more of them adds it
# here; any other name a script does not declare is a fault, which in a browser stops the script where it is
# reached: XGS: Boot Records listed no boot for one, in five releases (#1494).
PAGE_CONFIG = '''
import js from "@eslint/js";
import globals from "globals";
const page = ["$", "jQuery", "ajaxGet", "ajaxCall", "mapDataToFormUI", "saveFormToEndpoint", "stdDialogConfirm",
              "stdDialogInform", "updateSystemStatus", "BootstrapDialog", "Chart"];
export default [
  {files: ["**/*.js"],
   languageOptions: {ecmaVersion: "latest", sourceType: "script",
     globals: {...globals.browser, ...Object.fromEntries(page.map((name) => [name, "readonly"]))}},
   rules: {...js.configs.recommended.rules, "no-unused-vars": ["error", {caughtErrors: "none"}]}},
];
'''
SCRIPT = re.compile(r'<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script\b[^>]*>', re.S | re.I)
VOLT_TAG = re.compile(r'\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}', re.S)


def page_script(text):
    """A page's own scripts as one, for they share their names, each line where it is in the page. What is
    not script is blank, and so is Volt's part of it; an expression leaves a 0, a value in the script as
    in a string."""
    def blank(s):
        return re.sub(r'[^\n]', ' ', s)

    out, at = [], 0
    for m in SCRIPT.finditer(text):
        out.append(blank(text[at:m.start(1)]))
        out.append(VOLT_TAG.sub(lambda t: ('0' if t.group().startswith('{{') else ' ') + blank(t.group()[1:]), m.group(1)))
        at = m.end(1)
    return ''.join(out)


def page_findings(files):
    with tempfile.TemporaryDirectory() as tmp:
        tmp, scripts = os.path.realpath(tmp), []
        for f in files:
            with open(os.path.join(ROOT, f), encoding='utf-8', errors='replace') as fh:
                script = page_script(fh.read())
            if script.strip():
                path = os.path.join(tmp, f + '.js')
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(script)
                scripts.append(f + '.js')
        return [(path[:-3], n, rule, msg) for path, n, rule, msg in
                eslint('pages.config.mjs', PAGE_CONFIG, scripts, tmp)] if scripts else []


def volt_findings(files, full):
    found = page_findings(files)
    for f in files:
        with open(os.path.join(ROOT, f), encoding='utf-8', errors='replace') as fh:
            text = fh.read()
        for n, line in enumerate(text.split('\n'), 1):
            if line.startswith('\t'):
                found.append((f, n, 'indent', 'indented with a tab; the views indent by four spaces'))
            if line != line.rstrip():
                found.append((f, n, 'trailing-space', 'white space at the end of the line'))
        if text and not text.endswith('\n'):
            found.append((f, len(text.split('\n')), 'final-newline', 'no newline at the end of the file'))
    return found


TOOLS = {'c': c_findings, 'python': python_findings, 'sh': sh_findings, 'php': php_findings,
         'js': js_findings, 'yaml': yaml_findings, 'volt': volt_findings}


def held(lang, path, n, rule, full):
    """whether a finding counts: at the whole-tree level (full False) or on a changed line (full True)"""
    for p in PERMANENT[lang]:
        sniff, _, where = p.partition(':')
        if rule == sniff and where in path:
            return False
    if lang == 'c' and rule == 'line over 120 characters' and c_holds_a_message(path, n):
        return False
    if lang in ('c', 'volt') and marked(path, n):
        return False
    return full or rule not in TRANSITIONAL.get(lang, {})

# --- the changed lines ----------------------------------------------------------------------------


def changed_lines(rev):
    """{path: set of line numbers} that HEAD adds or alters since its merge base with rev"""
    base = run(['git', 'merge-base', rev, 'HEAD'], ok=(0,)).stdout.strip()
    # the prefixes and the path's spelling named here, so that a diff.noprefix or core.quotePath of the
    # one running it cannot leave every path unread and the check passing on nothing
    diff = run(['git', '-c', 'core.quotePath=false', 'diff', '-U0', '--no-color', '--no-ext-diff',
                '--src-prefix=a/', '--dst-prefix=b/', '--diff-filter=AMR', base, 'HEAD'], ok=(0,)).stdout
    lines, path = {}, None
    for text in diff.splitlines():
        if text.startswith('+++ '):
            # git ends the name with a tab when it holds a space
            path = text[6:].rstrip('\t') if text.startswith('+++ b/') else None
        elif text.startswith('@@') and path:
            m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', text)
            start, count = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            lines.setdefault(path, set()).update(range(start, start + count))
    return lines


def report(findings, title):
    for lang, path, n, rule, msg in findings:
        print('%s:%d: [%s %s] %s' % (path, n, lang, rule, msg))
        if os.environ.get('GITHUB_ACTIONS'):
            print('::error file=%s,line=%d,title=%s::%s: %s' % (path, n, title, rule, msg.replace('\n', ' ')))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--changed', metavar='REV', help='and each guide in full on the lines changed since REV')
    ap.add_argument('--exceptions', action='store_true', help='list every exception marked in the code')
    ap.add_argument('--only', metavar='LANG', action='append', choices=sorted(TOOLS), help='one language')
    args = ap.parse_args(argv)

    by_lang = {}
    for path in tracked():
        lang = language(path)
        if lang and not (args.only and lang not in args.only):
            by_lang.setdefault(lang, []).append(path)

    if args.exceptions:
        n = 0
        for lang, files in sorted(by_lang.items()):
            # the check's own text names every marker, and is no exception
            for f in [f for f in files if f not in ('tools/check-style.py', 'tools/test-check-style.py')]:
                line_of(f, 1)
                for i, text in enumerate(LINES[f], 1):
                    if MARKERS.search(text):
                        n += 1
                        print('%s:%d: [%s] %s' % (f, i, lang, text.strip()[:120]))
        print('%d exceptions marked in the code' % n)
        return 0

    failed = []
    for lang, files in sorted(by_lang.items()):
        whole = [f for f in files if UNREADABLE.get(f) != lang]
        found = TOOLS[lang](whole, False) if whole else []
        mine = [(lang, p, n, r, m) for p, n, r, m in found if held(lang, p, n, r, False)]
        print('%-7s %4d files, %d findings on the whole tree' % (lang, len(whole), len(mine)))
        failed += mine
    report(failed, 'style')

    if args.changed:
        lines = changed_lines(args.changed)
        late = []
        for lang, files in sorted(by_lang.items()):
            touched = [f for f in files if f in lines and UNREADABLE.get(f) != lang]
            if not touched:
                continue
            mine = [(lang, p, n, r, m) for p, n, r, m in TOOLS[lang](touched, True)
                    if n in lines.get(p, ()) and held(lang, p, n, r, True)]
            print('%-7s %4d changed files, %d findings on the changed lines' % (lang, len(touched), len(mine)))
            late += mine
        report(late, 'style of a changed line')
        failed += late

    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
