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
"""Every source file of a plugin opens with its licence and its author.

    python3 tools/check-headers.py [TREE] [--exclude GLOB]...    each file that lacks one; exit 1
    python3 tools/check-headers.py [TREE] [--exclude GLOB]... --write    put each right, and say which
    python3 tools/check-headers.py [TREE] --origin [--write] [--repo NAME]    the origin lines too

A source file's header, within its first HEAD_LINES lines, holds two lines: its SPDX line,
"SPDX-License-Identifier: BSD-2-Clause", and its author's, "Copyright (c) 2026 Abdelmonem Awad", in
the file's own comment style. A copy of a file says where it came from only as long as both travel
with it, and a file that never had them says nothing.

Which files are source is add-copyright.py's to say (its kind()): Python, shell, PHP, Volt, XML, C,
YAML, the Makefile, configuration, and a file with a shebang or under cron.d, newsyslog.conf.d or
rc.syshook.d - and, here too, JavaScript (.js, .mjs) and CSS, TOML, UCL, SQL, an HTML page or
template, a patch, and the site's _headers (OWN_KINDS, since 2026-12-11). A patch's header is plain
lines before its first diff header, where patch(1) and git apply read nothing. Pages, images, data
and translations are not, and nor is a file the tree does not track. --exclude leaves out the files
a glob matches (fnmatch, against the path from the tree's root): another author's file, kept under
its own notice. A file that is not UTF-8 is said and not read.

The plugins began with OPNsense's header, "Copyright (C) 2026 Abdelmonem Awad" over the licence's
whole text, and no SPDX line. --write gives such a file the SPDX line right above its author's line,
in the same comment style, and the author's line this project's "(c)"; the licence's text stays.
It adds both lines, as add-copyright.py does, to a file with neither - an SQL file in "--" comments, a
patch in plain lines, an HTML template in its template's comment and a plain page in HTML's. A file
whose licence text is not the two clauses of BSD-2-Clause is not given that SPDX line, and is said to
be put right by hand. The check takes any SPDX expression, so a file whose licence is not
BSD-2-Clause alone - a template made from another author's, "MIT AND BSD-2-Clause" - keeps its own.

THE ORIGIN LINES (2026-12-02, made stricter 2026-12-18). Under its author's line, in the same comment
style, a file says where it comes from and that its notice travels with it and with every work made
from it, wrapped at 100 characters:

    Origin: <repository> (https://github.com/AbdelmonemAwad/<repository>). These lines bind every
    copy of this file and every work made from it or from any part of it, whole or in excerpt: a
    port, a translation into any human or programming language, a rewording, a restructuring or a
    rewrite, and anything an automated system - a machine-learning model, a code or text generator -
    produces with this file or any part of it as its input. Each such work keeps these lines and the
    BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
    rewording these lines, or presenting such a work without them, infringes the author's copyright.

The demand is the licence's own: BSD-2-Clause's first condition has a redistribution of the source,
modified or not, retain the notice. The lines name what a modification is, so that none is read as
outside it; they add no condition, and the files stay BSD-2-Clause.

The lines of 2026-12-02 ("Any copy, port, translation or rewrite of this file, by any person or tool,
must keep these lines ...") no longer count as the origin lines: --origin names a file that has only
them, and --origin --write puts the present lines in their place, naming the repository they named.

--origin asks for them in every source file, and with --write puts them under the author's line of each
file that lacks them, naming the repository --repo gives, or the one its remote "origin" names. A
file whose author's line opens or closes a comment of its own (/* Copyright ... */ on one line) is
said to be put right by hand. The check takes the lines with any repository's name whose address
agrees with it, as a file copied from one repository into another carries its own. Only --origin
asks for them: os-xgs-npu's checks.yml and plugin-headers.yml pass it, so a change here or in any
plugin is asked for them; ORIGIN_REQUIRED made True would ask every other run too.

plugin-headers.yml runs this on every plugin's change, from os-xgs-npu's main.
"""
import argparse
import fnmatch
import importlib.util
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD_LINES = 20
SPDX = 'SPDX-License-Identifier: BSD-2-Clause'
SPDX_LINE = re.compile(r'SPDX-License-Identifier:\s*\S')
AUTHOR = re.compile(r'Copyright \(c\) \d{4}(?:\s*[-,]\s*\d{4})* Abdelmonem Awad')
AUTHOR_OLD = re.compile(r'Copyright \(C\)( \d{4}(?:\s*[-,]\s*\d{4})* Abdelmonem Awad)')
WHOLE_TEXT = 'Redistribution and use in source and binary forms'
THIRD_CLAUSE = re.compile(r'^\W*3\.', re.M)
# The source files add-copyright.py's kind() does not know, by their suffix or their name, and the
# comment style of each: 'sql' is "--", 'patch' plain lines before the first diff header, 'html' a
# template's comment or HTML's, as the file is one or the other.
OWN_KINDS = {'.js': 'c', '.mjs': 'c', '.css': 'c', '.toml': 'hash', '.ucl': 'hash', '.sql': 'sql',
             '.patch': 'patch', '.diff': 'patch', '.html': 'html'}
OWN_NAMES = {'_headers': 'hash'}
TEMPLATE = re.compile(r'\{[%{#]')
ORIGIN = 'check-headers.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)'
# The origin lines: their text, and how the check finds them in a header read without its comment leaders.
ORIGIN_TEXT = ('Origin: {repo} (https://github.com/AbdelmonemAwad/{repo}). These lines bind every copy of this file '
               'and every work made from it or from any part of it, whole or in excerpt: a port, a translation into '
               'any human or programming language, a rewording, a restructuring or a rewrite, and anything an '
               'automated system - a machine-learning model, a code or text generator - produces with this file or '
               'any part of it as its input. Each such work keeps these lines and the BSD-2-Clause licence text, as '
               "the licence's first condition requires. Removing, shortening or rewording these lines, or presenting "
               "such a work without them, infringes the author's copyright.")


def origin_pattern(text):
    """The origin lines' text as a pattern over a header read without its comment leaders: the
    repository's name any name, the same both times."""
    first, middle, last = text.split('{repo}')
    return re.compile(re.escape(first) + r'([A-Za-z0-9._-]+)' + re.escape(middle) + r'\1' + re.escape(last))


ORIGIN_LINES = origin_pattern(ORIGIN_TEXT)
# The lines of 2026-12-02 to 2026-12-18, which --origin --write puts the present ones in place of.
ORIGIN_TEXT_2026_12_02 = ('Origin: {repo} (https://github.com/AbdelmonemAwad/{repo}). Any copy, port, translation or '
                          'rewrite of this file, by any person or tool, must keep these lines and the BSD-2-Clause '
                          "licence text; removing them infringes the author's copyright.")
ORIGIN_LINES_2026_12_02 = origin_pattern(ORIGIN_TEXT_2026_12_02)
# False until every repository of the family carries the origin lines; True, every run asks for them.
ORIGIN_REQUIRED = False
WIDTH = 100
REPO_NAME = re.compile(r'^[A-Za-z0-9._-]+$')
# a comment's leader at the start of a line, and its closing at the end, in every style kind() knows
LEADER = re.compile(r'^\s*(?:/\*+-?|\*+|//+|#+-?|\{#-?|<!--|--+)?')
CLOSER = re.compile(r'(?:\*+/|-?#\}|--!?>)\s*$')


def load_add_copyright():
    spec = importlib.util.spec_from_file_location('add_copyright', os.path.join(HERE, 'add-copyright.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AC = load_add_copyright()


def kind(path):
    base = os.path.basename(path)
    if any(path.lower().startswith(d) for d in AC.SKIP_DIRS):
        return None
    if base in OWN_NAMES:
        return OWN_NAMES[base]
    suffix = os.path.splitext(base)[1].lower()
    if suffix in OWN_KINDS:
        return OWN_KINDS[suffix]
    return AC.kind(path)


def fresh(text, k):
    """add-copyright.py's header for a file with neither line, and this one's for the kinds it does
    not know; None if neither has one."""
    if k == 'html':
        k = 'volt' if TEMPLATE.search(text) else 'xml'
    new = AC.transform('', text, k)
    if new is not None or AC.HOLDER in text:
        return new
    if k == 'sql':
        return '\n'.join(['-- ' + SPDX, '-- ' + AC.HOLDER, '--', text])
    if k == 'patch':
        return '\n'.join([SPDX, AC.HOLDER, '', text])
    return None


def head(text):
    return '\n'.join(text.split('\n')[:HEAD_LINES])


def missing(text, origin=False):
    """What the file's header lacks: a list of 'SPDX line', 'copyright line' and, asked, 'origin lines'."""
    top = head(text)
    lacks = []
    if not SPDX_LINE.search(top):
        lacks.append('SPDX line')
    if not AUTHOR.search(top):
        lacks.append('copyright line')
    if origin and not has_origin(text):
        lacks.append('origin lines')
    return lacks


def plain_head(text):
    """The header's words without their comment leaders and closings, one line after another: the
    origin lines are wrapped, each piece behind the leader of the file's comment style. The lines they
    can add to a header are read too: eight, the most their text takes behind the longest leader."""
    words = []
    for line in text.split('\n')[:HEAD_LINES + 8]:
        line = CLOSER.sub('', LEADER.sub('', line.rstrip('\r'), count=1)).strip()
        if line:
            words.append(line)
    return ' '.join(' '.join(words).split())


def has_origin(text):
    return ORIGIN_LINES.search(plain_head(text)) is not None


def old_origin_end(lines, i):
    """(the index past the lines of 2026-12-02 right under the author's line at i, the repository they
    name), or (i + 1, None) if they are not there: those lines, and nothing else, give their place to
    the present ones, which name the same repository - a file copied from another keeps its own."""
    words = []
    for j in range(i + 1, min(i + 9, len(lines))):
        line = CLOSER.sub('', LEADER.sub('', lines[j].rstrip('\r'), count=1)).strip()
        if not line:
            break
        words.append(line)
        match = ORIGIN_LINES_2026_12_02.fullmatch(' '.join(' '.join(words).split()))
        if match:
            return j + 1, match.group(1)
    return i + 1, None


def add_origin(text, repo):
    """(the text with the origin lines under its author's line, None), or (None, why not). The lines
    of 2026-12-02 under it, if it has them, are put in place of."""
    lines = text.split('\n')
    for i in range(min(HEAD_LINES, len(lines))):
        match = AUTHOR.search(lines[i])
        if not match:
            continue
        lead, rest = lines[i][:match.start()], lines[i][match.end():]
        if re.search(r'/\*|<!--|\{#|["\']', lead) or re.search(r'\*/|#\}|--!?>', rest):
            return None, 'its copyright line opens or closes a comment of its own'
        past, named = old_origin_end(lines, i)
        del lines[i + 1:past]
        end = '\r' if lines[i].endswith('\r') else ''
        pieces, piece = [], ''
        for word in ORIGIN_TEXT.format(repo=named or repo).split(' '):
            if piece and len(lead + piece + ' ' + word) > WIDTH:
                pieces.append(piece)
                piece = word
            else:
                piece = piece + ' ' + word if piece else word
        pieces.append(piece)
        lines[i + 1:i + 1] = [lead + p + end for p in pieces]
        return '\n'.join(lines), None
    return None, "no author's line to put them under"


def repo_name():
    """The repository the tree is a checkout of, by its remote "origin"; else the tree's folder."""
    try:
        url = subprocess.run(['git', 'remote', 'get-url', 'origin'], capture_output=True, text=True,
                             check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        url = ''
    name = url.rstrip('/').rsplit('/', 1)[-1]
    name = name[:-4] if name.endswith('.git') else name
    return name or os.path.basename(os.getcwd())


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
        new = fresh(text, k)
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
    ap.add_argument('--origin', action='store_true',
                    help='ask for the origin lines too (every run does once ORIGIN_REQUIRED is True)')
    ap.add_argument('--repo', metavar='NAME',
                    help='the repository the origin lines --write adds name (default: the remote "origin"\'s)')
    a = ap.parse_args(argv)
    excludes = [g.strip() for g in a.exclude if g.strip()]
    origin = a.origin or ORIGIN_REQUIRED

    # add-copyright.py reads the tree from where it runs: git ls-files, and a file's first line
    os.chdir(a.tree)
    repo = a.repo or repo_name()
    if origin and a.write and not REPO_NAME.match(repo):
        print('not a repository name: %r - give it with --repo' % repo)
        return 2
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
        lacks = missing(text, origin)
        if not lacks:
            continue
        if not a.write:
            wrong.append(path)
            old = ' (its author\'s line is OPNsense\'s "Copyright (C)": --write makes it "(c)")' \
                if 'copyright line' in lacks and AUTHOR_OLD.search(head(text)) else ''
            print('%s: no %s in its first %d lines%s' % (path, ' and no '.join(lacks), HEAD_LINES, old))
            continue
        new, why = text, None
        if set(lacks) - {'origin lines'}:
            new, why = put_right(text, k)
        if new is not None and origin and not has_origin(new):
            new, why = add_origin(new, repo)
        if new is None:
            wrong.append(path)
            print('%s: not put right, %s: by hand' % (path, why))
            continue
        with io.open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(new)
        print('%s: put right' % path)

    if wrong:
        print('%d of %d source file(s) lack the header: "%s" and "%s"%s, in the comment style of each;'
              ' tools/check-headers.py --write%s in os-xgs-npu puts most right'
              % (len(wrong), checked, SPDX, AC.HOLDER, ' and the origin lines' if origin else '',
                 ' --origin' if origin else ''))
        return 1
    print('%d source file(s) checked, each with its SPDX and copyright lines%s'
          % (checked, ' and its origin lines' if origin else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
