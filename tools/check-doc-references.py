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
"""Check that what the documents point at still exists.

The documents here argue from the tree: they name a file, a sysctl, a constant, and the reader is
expected to go and look. That is the method, and it is also the thing that rots first. A file is
renamed, a sysctl is spelled differently, a constant is folded into another - and the prose keeps
its old name and stays perfectly readable while pointing at nothing. A reader believes it, because
there is nothing in the sentence to suggest otherwise.

Four things are refused:

  1. a repository path named in a document that does not exist
  2. a `path:NNN` citation into this repository whose line number is past the end of that file, or
     whose name has drifted away from the line being cited - the name written just before it, a
     piece of code it quotes, or a passage it quotes in double quotes (subjects() says which)
  3. a `dev.<driver>.<n>.<path>` sysctl, or an `OCTEP_*`/`NPUEP_*`-style constant, that the named
     driver's sources do not contain
  4. with `--vendor <tree>`, a bare `giu_nic.c:1714`-style citation into somebody else's source
     that is past the end of that file, or whose symbol has moved away from it

The sysctl names are the part that earns it day to day. They are this repository's user interface -
what a reader actually types - and a leaf renamed in the driver leaves every document citing it
quietly wrong.

A citation with nothing beside it to check it by - a comment cited without its words, a table, a
path written bare in a sentence, a name too common in its file to tell one line from another -
passes, and is listed as not checked, for a reader to look at by eye.

The fourth cannot run in CI, which has no vendor tree, and is for whoever holds one. Run it after
unpacking a different SDK drop: a new release renumbers every line of every file while every
citation here goes on reading perfectly plausibly.

    python3 tools/check-doc-references.py . --vendor path/to/the/unpacked/sources

What this cannot do is check a claim about behaviour. A page saying a module is never loaded, beside
a hook that loads it, is a defect no name check finds; that one is caught by opening the code the
sentence is about. See issue #96.
"""

import os
import re
import sys

OURS = ('contrib/', 'src/', 'docs/', 'tools/', 'install/', '.github/')

# The extension whole: without the word boundary `xgs-bridge.conf` was read as a C file, `.c`.
# A range, `path:A-B`, is cited as one: its name may be anywhere from A to B.
REF = re.compile(r'(?<![\w/.-])((?:[\w.-]+/)+[\w.-]+\.(?:c|h|py|sh|md|json|xml|yml|yaml|conf|txt)\b)'
                 r'(?::(\d+)(?:-(\d+))?)?')
# A citation into a file that is not in this repository, written the way those are written here:
# a bare basename and a line.
VENDOR_REF = re.compile(r'(?<![\w/.-])([A-Za-z0-9_-]+\.(?:c|h)):(\d+)(?!\d)')
SYSCTL = re.compile(r'\bdev\.([a-z]+)\.\d+\.([a-z_]+(?:\.[a-z_]+)*)')
CONST = re.compile(r'\b((?:OCTEP|NPUEP|NPUGIU|NPUNWA)_[A-Z0-9_]{3,})\b')
FENCE = re.compile(r'^\s*```')
CODE_LINE = re.compile(r'^(?: {4}|\t)')
# What a citation is checked by. A span of the document in backticks is one of: another citation or
# path; a file's own name, `bringup.sh`, which says nothing about a line; a name - an identifier, a
# function, a sysctl path; or an expression or a setting quoted from the code - `lif_mask=255`,
# `if (v == 0xFFFFFFFFU)`.
SPAN = re.compile(r'`([^`]+)`')
SHORT_CITE = re.compile(r':\d+(?:-\d+)?')
FILE_NAME = re.compile(r'[\w.-]+\.(?:c|h|py|sh|md|json|xml|yml|yaml|conf|txt|ko|elf|so|php|volt|inc|js|mjs)')
NAME = re.compile(r'[A-Za-z_][\w.]*(?:\(\))?')
IDENT = re.compile(r'\b[A-Za-z_]\w*')
QUOTED_WORD = re.compile(r'[a-z0-9]+')
KEYWORDS = frozenset('if else for while do return break continue switch case default goto sizeof '
                     'struct union enum typedef static const volatile extern inline void int char '
                     'short long unsigned signed bool true false NULL and not def class import from '
                     'then done esac elif define include'.split())
# Between two citations that are one group, `a.c:12`, `a.c:40` and `b.c:7`: punctuation, and these.
JOINING = re.compile(r'[\s,;:.()\[\]*_-]+|\b(?:and|or|to|through)\b')
# A name on so many of a file's lines that one is within three lines of a fifth of them tells one
# line from another little better than chance does: `octep` is within three lines of 44% of
# octep_dp.c's, and a citation checked by it passed wherever it pointed (#1415). In a short file a
# fifth is too few lines to mean that: a name on one line is within three lines of seven, a fifth of
# a 35-line file, so every name of a shorter one would be common and every citation into it would go
# unchecked. A name is common only when it is near more than twenty lines as well: on three lines at
# least, set apart.
COMMON = 0.2
COMMON_LINES = 20

SKIP_DIRS = {'.git', 'node_modules', '__pycache__'}

NEWLINE = chr(10)


def docs(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith('.md') or name == 'pkg-descr':
                yield os.path.join(dirpath, name)


def driver_text(root, name):
    """Every C source and header of one driver, concatenated, or None if there is no such driver."""
    d = os.path.join(root, 'contrib', name)
    if not os.path.isdir(d):
        return None
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(('.c', '.h')):
            with open(os.path.join(d, f), encoding='utf-8', errors='replace') as fh:
                out.append(fh.read())
    return NEWLINE.join(out)


def vendor_index(root):
    """Every .c and .h under a vendor tree, by basename. One basename can have several files."""
    index = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(('.c', '.h')):
                index.setdefault(name, []).append(os.path.join(dirpath, name))
    return index


def backticked(line):
    """Identifiers quoted on the same line - what a vendor citation is checked by."""
    out = []
    for tok in re.findall(r'`([^`]{2,60})`', line):
        tok = tok.strip()
        if re.fullmatch(r'[A-Za-z_][\w.]*(?:\(\))?', tok) and '/' not in tok:
            out.append(tok.rstrip('()'))
    return out


def near(src, want, syms):
    """Is any of these symbols within three lines of the cited one? A sysctl cited by its path,
    `rpc.allow_write`, is defined by its quoted leaf - `OID_AUTO, "allow_write"` - so that
    spelling counts too."""
    window = NEWLINE.join(src[max(0, want - 4):want + 3])
    for s in syms:
        if s in window:
            return True
        if '.' in s and re.search(r'OID_AUTO,\s*"' + re.escape(s.rsplit('.', 1)[-1]) + '"', window):
            return True
    return False


def units(lines):
    """The document's lines outside its fences, in the runs a sentence can cross: [(n, line), ...].
    A blank line, a fence and a heading end a run, and a table row is a run of its own - the row
    above it is another row, not the start of its sentence."""
    out, cur, in_fence = [], [], False
    for n, line in enumerate(lines, 1):
        bare = line.strip().lstrip('>').strip()
        if FENCE.match(line) or in_fence or not bare or bare.startswith('#') or bare.startswith('|'):
            if cur:
                out.append(cur)
                cur = []
            if FENCE.match(line):
                in_fence = not in_fence
            elif not in_fence and bare.startswith('|'):
                out.append([(n, line)])
            continue
        cur.append((n, line))
    if cur:
        out.append(cur)
    return out


def kind_of(text):
    """What a span in backticks is: 'ref', a path or a citation; 'name'; 'expr', an expression or a
    setting; or 'other' - a file's own name, a number, a word too short to tell anything by."""
    t = ' '.join(text.split())
    if ('/' in t and ' ' not in t) or SHORT_CITE.fullmatch(t):
        return 'ref'
    if FILE_NAME.fullmatch(t):
        return 'other'
    if NAME.fullmatch(t) and 2 <= len(t) <= 60:
        return 'name'
    if [i for i in IDENT.findall(t) if len(i) >= 3 and i not in KEYWORDS] or len(t) >= 8:
        return 'expr'
    return 'other'


def subjects(lines):
    """What each citation of a document is checked by: {(line, column): [(kind, text), ...] or None}.

    A citation is held to the name written just before it, not to any name of its line. In order:
    a name inside the citation's own parentheses - before it, or after it, as in "(`a.c:996-1019`,
    from `SA_REPLAY_UPDATE` on)"; the name before it on its line, back to the citation before it;
    and, when nothing but punctuation and a word or two is in front of it on its line, the last name
    of the line before - a sentence wraps, "with `OCTEP_LIF_M_ALL` as 0xff" / "(`octep.h:3200`)".
    A passage quoted in double quotes counts as a name, and so does a list of names written together,
    "`SA_ADD` through `SA_HOST_STAT_SYNC`": the citation is right if it lands on any of them.
    Citations written one after another, `a.c:12`, `a.c:40`, share that name; as many of them as
    there are names before them, "command 3 is `LIF_ADD_UPDATE` and command 5 is `PPORT_UPDATE`
    (`h:2771`, `h:2998`)", take them in turn. A citation outside backticks is checked by the code
    in front of it on an indented line of code, four spaces or a tab in, or by the line of code
    above it when it stands alone or after a `- ` under that code. Outside such code, what is in
    front of a bare citation is a sentence, and it has nothing to check it by. None is a citation
    with nothing to check it by."""
    out = {}
    names = ('name', 'expr', 'quote')
    refs_kinds = ('cite', 'ref')
    for unit in units(lines):
        starts, pos = [], 0
        for _, line in unit:
            starts.append(pos)
            pos += len(line) + 1
        joined = NEWLINE.join(line for _, line in unit)
        masked = list(joined)
        # An indented block of code: the lines of the run, from its first, that are each four spaces
        # or a tab in. It cannot start inside a paragraph, so the indented next line of a sentence
        # is not code.
        code_run = 0
        while code_run < len(unit) and CODE_LINE.match(unit[code_run][1]):
            code_run += 1
        # (start, end, kind, text, where the citation's path starts) - a citation in backticks
        # spans its backticks, so that two of them with a comma between are seen to be one group
        toks = []
        refs = list(REF.finditer(joined))
        in_span = set()
        for m in SPAN.finditer(joined):
            masked[m.start():m.end()] = chr(0) * (m.end() - m.start())
            inner = [r for r in refs if m.start() <= r.start() and r.end() <= m.end()]
            for r in inner:
                in_span.add(r.start())
                st, en = (m.start(), m.end()) if len(inner) == 1 else (r.start(), r.end())
                toks.append((st, en, 'cite' if r.group(2) else 'ref', r.group(0), r.start()))
            if not inner:
                toks.append((m.start(), m.end(), kind_of(m.group(1)), ' '.join(m.group(1).split()),
                             None))
        for r in refs:
            if r.start() not in in_span:
                toks.append((r.start(), r.end(), 'cite' if r.group(2) else 'ref', r.group(0),
                             r.start()))
        masked = ''.join(masked)
        # A passage in double quotes, four words or more: what is inside it is the passage's, not a
        # name of its own.
        for q in re.finditer(r'"([^"]+)"', masked):
            said = joined[q.start(1):q.end(1)]
            if len(QUOTED_WORD.findall(said.lower())) >= 4:
                toks = [t for t in toks if t[2] in refs_kinds or not (q.start() <= t[0] < q.end())]
                toks.append((q.start(), q.end(), 'quote', ' '.join(said.split()), None))
        toks.sort(key=lambda t: t[0])

        def line_of(p):
            i = 0
            while i + 1 < len(starts) and starts[i + 1] <= p:
                i += 1
            return i

        def joined_up(i, j):
            return not JOINING.sub('', masked[toks[i][1]:toks[j][0]])

        # names written together are one list: [first token index, ...] by each token's index
        lists = {}
        for i, t in enumerate(toks):
            if t[2] not in names:
                continue
            prev = i - 1
            while prev >= 0 and toks[prev][2] not in names + refs_kinds:
                prev -= 1
            if prev >= 0 and toks[prev][2] in names and t[2] != 'quote' and \
               toks[prev][2] != 'quote' and joined_up(prev, i):
                lists[i] = lists[prev]
                lists[i].append(i)
            else:
                lists[i] = [i]

        def subject(i, before=None):
            """The names of the list token i is in, up to `before`."""
            return [(toks[j][2], toks[j][3]) for j in lists[i] if before is None or j < before]

        def prev_ref(i):
            return next((j for j in range(i - 1, -1, -1) if toks[j][2] in refs_kinds), None)

        for ci, (cs, ce, kind, _, rs) in enumerate(toks):
            if kind != 'cite':
                continue
            li = line_of(rs)
            n, line = unit[li]
            key = (n, rs - starts[li])
            if rs not in in_span:
                # An indented line of code, `uint32_t nwa_req_op;  contrib/octep/octep.h:4592`, is
                # checked by the code in front of the citation; a citation alone on its line, or on
                # a `- ` line under the code, by the line of code above it. Anywhere else, in a
                # sentence, what is in front of a bare citation is prose - "See a.c:1157 for the
                # wait" - and there is nothing to check it by.
                lead = line[:rs - starts[li]]
                before = lead.strip().lstrip('-*>').strip()
                above = unit[li - 1][1] if li > 0 else ''
                code = None
                if '`' not in line:
                    if li < code_run and before:
                        code = before
                    elif not before and 0 < li <= code_run and '`' not in above and \
                            (li < code_run or lead.strip() == '-'):
                        code = above.strip()
                found = None
                if code and kind_of(code) in names:
                    found = [(kind_of(code), ' '.join(code.split()))]
                out[key] = found
                continue

            # 1. inside its own parentheses
            limit = starts[li - 1] if li > 0 else 0
            a, depth = None, 0
            for i in range(cs - 1, limit - 1, -1):
                if masked[i] == ')':
                    depth += 1
                elif masked[i] == '(':
                    if depth == 0:
                        a = i
                        break
                    depth -= 1
            if a is not None:
                b, depth = len(masked), 0
                for i in range(ce, len(masked)):
                    if masked[i] == '(':
                        depth += 1
                    elif masked[i] == ')':
                        if depth == 0:
                            b = i
                            break
                        depth -= 1
                inside = [j for j in range(ci) if toks[j][0] > a and toks[j][2] in names]
                if inside:
                    out[key] = subject(inside[-1], ci)
                    continue
                after = None
                for j in range(ci + 1, len(toks)):
                    if toks[j][1] > b or toks[j][2] in refs_kinds:
                        break
                    if toks[j][2] in names:
                        after = j
                        break
                if after is not None:
                    out[key] = [(toks[after][2], toks[after][3])]
                    continue

            # 2. the group of citations it is written in, and the names before the group
            head = ci
            while True:
                prev = prev_ref(head)
                if prev is None or not joined_up(prev, head):
                    break
                head = prev
            group, j = [head], head
            while True:
                nxt = next((k for k in range(j + 1, len(toks)) if toks[k][2] in refs_kinds), None)
                if nxt is None or not joined_up(j, nxt):
                    break
                group.append(nxt)
                j = nxt
            hl = line_of(toks[head][0])
            prev = prev_ref(head)
            prev_end = toks[prev][1] if prev is not None else 0
            lo = max(starts[hl], prev_end)
            found = [j for j in range(head) if toks[j][2] in names and toks[j][1] > lo]
            front = masked[starts[hl]:toks[head][0]]
            if not found and prev_end <= starts[hl] and hl > 0 and chr(0) not in front \
               and '"' not in front and len(re.findall(r'[A-Za-z]{2,}', front)) <= 2:
                lo = max(starts[hl - 1], prev_end)
                found = [j for j in range(head) if toks[j][2] in names and toks[j][1] > lo]
            if not found:
                out[key] = None
                continue
            heads = []
            for j in found:
                if lists[j][0] not in heads:
                    heads.append(lists[j][0])
            if len(group) > 1 and len(heads) == len(group):
                out[key] = subject(heads[group.index(ci)])
            else:
                out[key] = [x for x in subject(found[-1]) if x in
                            [(toks[j][2], toks[j][3]) for j in found]]
    return out


class Source:
    """One cited file's lines, and where a name, a piece of code or a quoted passage is in them."""

    def __init__(self, lines):
        self.lines = lines
        self.flat = [' '.join(x.split()) for x in lines]
        self.joined = ' '.join(self.flat)
        self.offsets = []
        pos = 0
        for x in self.flat:
            self.offsets.append(pos)
            pos += len(x) + 1
        self.words = []         # (word, line) for every word of the file, in order
        for n, x in enumerate(lines, 1):
            self.words.extend((w, n) for w in QUOTED_WORD.findall(x.lower()))
        self.cache = {}

    def name_lines(self, name, whole=False):
        """The lines a name is on; a sysctl path, `rpc.allow_write`, is also on the line that
        publishes its leaf - `OID_AUTO, "allow_write"`."""
        key = ('name', name, whole)
        if key not in self.cache:
            pat = re.compile(r'\b%s\b' % re.escape(name)) if whole else None
            leaf = None
            if '.' in name:
                leaf = re.compile(r'OID_AUTO,\s*"' + re.escape(name.rsplit('.', 1)[-1]) + '"')
            self.cache[key] = [n for n, x in enumerate(self.lines, 1)
                               if (pat.search(x) if pat else name in x)
                               or (leaf is not None and leaf.search(x))]
        return self.cache[key]

    def code_lines(self, code):
        """The lines a piece of code starts on, its spaces and line breaks taken as one space."""
        key = ('code', code)
        if key not in self.cache:
            hits, i = [], self.joined.find(code)
            while i >= 0:
                n = 0
                while n + 1 < len(self.offsets) and self.offsets[n + 1] <= i:
                    n += 1
                hits.append(n + 1)
                i = self.joined.find(code, i + 1)
            self.cache[key] = sorted(set(hits))
        return self.cache[key]

    def passage_lines(self, passage):
        """The lines on which a run of five of a quoted passage's words starts - five, or all of
        them when it has fewer: a quotation leaves words out, and its punctuation and line breaks
        are not the file's."""
        words = QUOTED_WORD.findall(passage.lower())
        k = min(5, len(words))
        key = ('runs', k)
        if key not in self.cache:
            runs = {}
            for i in range(len(self.words) - k + 1):
                run = tuple(w for w, _ in self.words[i:i + k])
                runs.setdefault(run, []).append(self.words[i][1])
            self.cache[key] = runs
        runs = self.cache[key]
        hits = set()
        for i in range(len(words) - k + 1):
            hits.update(runs.get(tuple(words[i:i + k]), ()))
        return sorted(hits)

    def common(self, hits):
        """Are these lines so many that a line within three of one of them says nothing?"""
        near_one = set()
        for h in hits:
            near_one.update(range(max(1, h - 3), min(len(self.lines), h + 3) + 1))
        return len(near_one) > max(COMMON * len(self.lines), COMMON_LINES)


def confirm_one(src, lo, hi, kind, text):
    """Is what a citation names at the lines it cites, lo to hi, give or take three?
    'ok', 'drift' (it is in the file, elsewhere), 'absent' (it is not in the file) or 'common' (it is
    on too many of the file's lines to tell one from another)."""
    def at(hits):
        return any(lo - 3 <= h <= hi + 3 for h in hits)

    if kind == 'name':
        hits = src.name_lines(text.rstrip('()'))
    elif kind == 'quote':
        hits = src.passage_lines(text)
    else:
        # code quoted as it is written is held to where it is written
        hits = src.code_lines(text)
        if not hits or src.common(hits):
            # code quoted in part, or in other words: by its own names, the longest first - when
            # that one is not in the file, the code is not either
            idents = sorted(dict.fromkeys(i for i in IDENT.findall(text)
                                          if len(i) >= 3 and i not in KEYWORDS),
                            key=lambda i: -len(i))
            if not idents or not src.name_lines(idents[0], whole=True):
                return 'common' if hits else 'absent'
            usable = [h for h in (src.name_lines(i, whole=True) for i in idents)
                      if h and not src.common(h)]
            if not usable:
                return 'common'
            return 'ok' if any(at(h) for h in usable) else 'drift'
    if not hits:
        return 'absent'
    if src.common(hits):
        return 'common'
    return 'ok' if at(hits) else 'drift'


def shown(kind, text):
    """How a subject is named in a complaint: a name or code in backticks, a passage by its start."""
    if kind != 'quote':
        return '`%s`' % text
    words = text.split()
    return 'the passage "%s%s"' % (' '.join(words[:8]), ' ...' if len(words) > 8 else '')


def confirm(src, lo, hi, subject):
    """The best of what each name of the subject says, and the name that said it, as shown()."""
    said = [(confirm_one(src, lo, hi, kind, text), shown(kind, text)) for kind, text in subject]
    for verdict in ('ok', 'drift', 'common', 'absent'):
        for v, what in reversed(said):
            if v == verdict:
                return v, what
    return 'absent', said[-1][1]


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    verbose = '-v' in argv
    vendor_root = None
    if '--vendor' in argv:
        i = argv.index('--vendor')
        if i + 1 >= len(argv):
            print('--vendor needs the path of a vendor source tree')
            return 2
        vendor_root = os.path.abspath(argv[i + 1])
        del argv[i:i + 2]
    root = os.path.abspath(next((a for a in argv if not a.startswith('-')), '.'))

    bad = []
    paths_checked = lines_checked = symbols_checked = 0
    vendor_checked = vendor_absent = vendor_confirmed = 0
    sysctls, consts, outside = set(), set(), set()
    body_cache, driver_cache, sources = {}, {}, {}
    unchecked = []
    vendor = vendor_index(vendor_root) if vendor_root else None

    def body(path):
        if path not in body_cache:
            try:
                with open(path, encoding='utf-8', errors='replace') as fh:
                    body_cache[path] = fh.read().split(NEWLINE)
            except OSError:
                body_cache[path] = None
        return body_cache[path]

    def driver(name):
        if name not in driver_cache:
            driver_cache[name] = driver_text(root, name)
        return driver_cache[name]

    for doc in sorted(docs(root)):
        rel = os.path.relpath(doc, root).replace('\\', '/')
        with open(doc, encoding='utf-8') as fh:
            text = fh.read().split(NEWLINE)
        subj = subjects(text)
        in_fence = False
        for n, line in enumerate(text, 1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue

            for m in REF.finditer(line):
                ref, lineno = m.group(1), m.group(2)
                if not ref.startswith(OURS):
                    outside.add(ref)
                    continue
                paths_checked += 1
                src = body(os.path.join(root, ref))
                if src is None:
                    bad.append('%s:%d names %s, which does not exist' % (rel, n, ref))
                    continue
                if lineno is None:
                    continue
                want = int(lineno)
                last = int(m.group(3)) if m.group(3) else want
                lines_checked += 1
                if want < 1 or want > len(src) or last > len(src):
                    bad.append('%s:%d cites %s:%d, but that file has %d lines'
                               % (rel, n, ref, max(want, last), len(src)))
                    continue
                if in_fence:
                    continue
                # A sentence that wraps puts the name on one line and the citation on the next -
                # "because `octep_nwa_do_request()` sleeps" / "(`contrib/...:605`)" - and one stayed
                # stale through a pull request that moved the function (#283). Any name of the line
                # was once enough to pass a citation, and a citation whose line also quoted an
                # expression, `lif_mask=255`, or a file, `bringup.sh`, was not read against the line
                # before at all: two that pointed at the wrong lines passed (#1415). subjects() says
                # what each one is held to.
                subject = subj.get((n, m.start()))
                if subject is None:
                    unchecked.append('%s:%d cites %s:%d with no name beside it to check it by'
                                     % (rel, n, ref, want))
                    continue
                if ref not in sources:
                    sources[ref] = Source(src)
                verdict, what = confirm(sources[ref], want, last, subject)
                if verdict == 'ok':
                    symbols_checked += 1
                elif verdict == 'drift':
                    bad.append('%s:%d cites %s:%d for %s, which is in that file but not '
                               'within three lines of %d - the citation has drifted'
                               % (rel, n, ref, want, what, want))
                elif verdict == 'absent':
                    unchecked.append('%s:%d cites %s:%d for %s, which that file does not have'
                                     % (rel, n, ref, want, what))
                else:
                    unchecked.append('%s:%d cites %s:%d for %s, which is near too many of that '
                                     "file's lines to tell one from another"
                                     % (rel, n, ref, want, what))

            if vendor is not None:
                for m in VENDOR_REF.finditer(line):
                    name, want = m.group(1), int(m.group(2))
                    cands = vendor.get(name)
                    if not cands:
                        vendor_absent += 1
                        if verbose:
                            print('vendor: %s:%d cites %s, which is not in the tree given'
                                  % (rel, n, name))
                        continue
                    vendor_checked += 1
                    fits = [(c, body(c)) for c in cands
                            if body(c) is not None and 1 <= want <= len(body(c))]
                    if not fits:
                        longest = max((len(body(c)) for c in cands if body(c)), default=0)
                        bad.append('%s:%d cites %s:%d, and no file of that name in the vendor tree '
                                   'has that many lines - the longest has %d'
                                   % (rel, n, name, want, longest))
                        continue
                    syms = backticked(line)
                    if not syms or in_fence:
                        continue
                    if any(near(src, want, syms) for _, src in fits):
                        vendor_confirmed += 1
                    else:
                        present = [s for s in syms
                                   if any(s in NEWLINE.join(src) for _, src in fits)]
                        if present:
                            bad.append('%s:%d cites %s:%d for `%s`, which is in that file but not '
                                       'within three lines of %d - the citation has drifted'
                                       % (rel, n, name, want, present[0], want))

            for m in SYSCTL.finditer(line):
                drv, path = m.group(1), m.group(2)
                sysctls.add((drv, path))
                text_of = driver(drv)
                if text_of is None:
                    bad.append('%s:%d names dev.%s.0.%s, but contrib/%s does not exist'
                               % (rel, n, drv, path, drv))
                    continue
                for part in path.split('.'):
                    # A node or leaf is accepted if the driver spells it as a string anywhere: most
                    # are literals at the SYSCTL_ADD_* call, but the facility nodes come from a name
                    # table, so requiring the call site would report those as missing.
                    if not re.search('"%s"' % re.escape(part), text_of):
                        bad.append('%s:%d names dev.%s.0.%s, and "%s" appears nowhere in contrib/%s'
                                   % (rel, n, drv, path, part, drv))
                        break

            for m in CONST.finditer(line):
                name = m.group(1)
                consts.add(name)
                drv = {'OCTEP': 'octep'}.get(name.split('_')[0], 'npuep')
                text_of = driver(drv)
                if text_of and not re.search(r'\b%s\b' % re.escape(name), text_of):
                    bad.append('%s:%d names %s, which is not defined in contrib/%s'
                               % (rel, n, name, drv))

    if verbose and outside:
        print('outside this repository, not checked as paths:')
        for s in sorted(outside):
            print('   ', s)

    # Said, and not failed: a citation of a comment, a table or a passage has no name to hold it
    # to, and is no less right for that. The list is what a reader checks by eye.
    for u in sorted(set(unchecked)):
        print('not checked:', u)
    for b in sorted(set(bad)):
        print('doc reference:', b)

    print('%d repository path(s) checked, %d with a line number: %d of those confirmed by the name '
          'beside them, %d with none to check them by; %d sysctl name(s) and %d constant(s) '
          'resolved; %d path(s) outside the repository skipped.'
          % (paths_checked, lines_checked, symbols_checked, len(set(unchecked)), len(sysctls),
             len(consts), len(outside)))
    if vendor is not None:
        print('%d vendor citation(s) found in %s, %d of them confirmed by the symbol beside them; '
              '%d named a file that tree does not have.'
              % (vendor_checked, vendor_root, vendor_confirmed, vendor_absent))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
