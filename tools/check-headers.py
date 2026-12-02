#!/usr/bin/env python3
#
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""Every source file of a plugin opens with its licence and its author.

    python3 tools/check-headers.py [TREE] [--exclude GLOB]...    each file that lacks one; exit 1
    python3 tools/check-headers.py [TREE] [--exclude GLOB]... --write    put each right, and say which

A source file's header, within its first HEAD_LINES lines, holds two lines: its SPDX line,
"SPDX-License-Identifier: BSD-2-Clause", and its author's, "Copyright (c) 2026 Abdelmonem Awad", in
the file's own comment style. A copy of a file says where it came from only as long as both travel
with it, and a file that never had them says nothing.

Which files are source is add-copyright.py's to say (its kind()): Python, shell, PHP, Volt, XML, C,
YAML, the Makefile, configuration, and a file with a shebang or under cron.d, newsyslog.conf.d or
rc.syshook.d - and, here too, JavaScript and CSS. Pages, images, data and translations are not, and
nor is a file the tree does not track. --exclude leaves out the files a glob matches (fnmatch, against
the path from the tree's root): another author's file, kept under its own notice. A file that is not
UTF-8 is said and not read.

The plugins began with OPNsense's header, "Copyright (C) 2026 Abdelmonem Awad" over the licence's
whole text, and no SPDX line. --write gives such a file the SPDX line right above its author's line,
in the same comment style, and the author's line this project's "(c)"; the licence's text stays.
It adds both lines, as add-copyright.py does, to a file with neither. A file whose licence text is not
the two clauses of BSD-2-Clause is not given that SPDX line, and is said to be put right by hand.

plugin-headers.yml runs this on every plugin's change, from os-xgs-npu's main.
"""
import argparse
import fnmatch
import importlib.util
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD_LINES = 20
SPDX = 'SPDX-License-Identifier: BSD-2-Clause'
SPDX_LINE = re.compile(r'SPDX-License-Identifier:\s*\S')
AUTHOR = re.compile(r'Copyright \(c\) \d{4}(?:\s*[-,]\s*\d{4})* Abdelmonem Awad')
AUTHOR_OLD = re.compile(r'Copyright \(C\)( \d{4}(?:\s*[-,]\s*\d{4})* Abdelmonem Awad)')
WHOLE_TEXT = 'Redistribution and use in source and binary forms'
THIRD_CLAUSE = re.compile(r'^\W*3\.', re.M)
C_LIKE_TOO = ('.js', '.css')
ORIGIN = 'check-headers.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)'


def load_add_copyright():
    spec = importlib.util.spec_from_file_location('add_copyright', os.path.join(HERE, 'add-copyright.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AC = load_add_copyright()


def kind(path):
    if path.endswith(C_LIKE_TOO):
        return 'c'
    return AC.kind(path)


def head(text):
    return '\n'.join(text.split('\n')[:HEAD_LINES])


def missing(text):
    """What the file's header lacks: a list of 'SPDX line' and 'copyright line'."""
    top = head(text)
    lacks = []
    if not SPDX_LINE.search(top):
        lacks.append('SPDX line')
    if not AUTHOR.search(top):
        lacks.append('copyright line')
    return lacks


def put_right(text, k):
    """(the text with both lines in its header, None), or (None, why it cannot be put right here)."""
    lines = text.split('\n')
    top = min(HEAD_LINES, len(lines))
    # the author's line in OPNsense's form, made this project's
    for i in range(top):
        if AUTHOR_OLD.search(lines[i]):
            lines[i] = AUTHOR_OLD.sub(r'Copyright (c)\1', lines[i], count=1)
            break
    text = '\n'.join(lines)
    lacks = missing(text)
    if not lacks:
        return text, None
    if lacks == ['SPDX line']:
        if not two_clauses(text):
            return None, 'its licence text is not BSD-2-Clause'
        for i in range(top):
            match = AUTHOR.search(lines[i])
            if match:
                lines.insert(i, lines[i][:match.start()] + SPDX)
                return '\n'.join(lines), None
        return None, 'no line to put it beside'
    if re.search(r'copyright', head(text), re.I):
        return None, 'its header names another holder: --exclude it, or put it right'
    if 'SPDX line' not in lacks and SPDX not in head(text):
        return None, 'its SPDX line names another licence: --exclude it, or put it right'
    # no author's line: add-copyright.py's way, after the SPDX line or as a fresh header; and a
    # script of C's comment style with a shebang, which add-copyright.py does not meet, after it
    if k == 'c' and lacks == ['SPDX line', 'copyright line'] and lines and lines[0].startswith('#!'):
        new = '\n'.join(lines[:1] + ['/*', ' * ' + SPDX, ' * ' + AC.HOLDER, ' */'] + lines[1:])
    else:
        new = AC.transform('', text, k)
    if new is None or missing(new):
        return None, 'add-copyright.py has no header for it'
    return new, None


def two_clauses(text):
    """Whether the licence text the file carries, if it carries one, is BSD-2-Clause's: no third
    condition between its first words and its last ("SUCH DAMAGE")."""
    start = text.find(WHOLE_TEXT)
    if start < 0:
        return True
    end = text.find('SUCH DAMAGE', start)
    block = text[start:end if end > 0 else start + 3000]
    return not THIRD_CLAUSE.search(block)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0], epilog=ORIGIN,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tree', nargs='?', default='.', help="the repository's root (default: here)")
    ap.add_argument('--exclude', action='append', default=[], metavar='GLOB',
                    help='a file left out: a glob against its path from the root; again for more')
    ap.add_argument('--write', action='store_true', help='put each header right')
    a = ap.parse_args(argv)
    excludes = [g.strip() for g in a.exclude if g.strip()]

    # add-copyright.py reads the tree from where it runs: git ls-files, and a file's first line
    os.chdir(a.tree)
    checked = 0
    wrong = []
    for path in AC.tracked():
        if any(fnmatch.fnmatch(path, g) for g in excludes):
            continue
        k = kind(path)
        if k is None:
            continue
        try:
            with io.open(path, encoding='utf-8', newline='') as f:
                text = f.read()
        except UnicodeDecodeError:
            print('%s: not UTF-8, its header not read' % path)
            continue
        except OSError:
            continue
        checked += 1
        lacks = missing(text)
        if not lacks:
            continue
        if not a.write:
            wrong.append(path)
            old = ' (its author\'s line is OPNsense\'s "Copyright (C)": --write makes it "(c)")' \
                if 'copyright line' in lacks and AUTHOR_OLD.search(head(text)) else ''
            print('%s: no %s in its first %d lines%s' % (path, ' and no '.join(lacks), HEAD_LINES, old))
            continue
        new, why = put_right(text, k)
        if new is None:
            wrong.append(path)
            print('%s: not put right, %s: by hand' % (path, why))
            continue
        with io.open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(new)
        print('%s: put right' % path)

    if wrong:
        print('%d of %d source file(s) lack the header: "%s" and "%s", in the comment style of each;'
              ' tools/check-headers.py --write in os-xgs-npu puts most right'
              % (len(wrong), checked, SPDX, AC.HOLDER))
        return 1
    print('%d source file(s) checked, each with its SPDX and copyright lines' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
