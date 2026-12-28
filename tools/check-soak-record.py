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
"""A pull request that changes the connection path carries its soak record.

    python3 tools/check-soak-record.py     checks.yml, on a pull request; on any other event it says so and passes

THE CONNECTION PATH. The files the connection table, its closing check and the ARMADA front ports' rings
are written in, and where each driver asks pf whether a connection may go to hardware (PATHS below).
The OCTEON TX driver's header, octep.h, holds its connection entry, the entry's budget and the closing
check's fields beside everything else of the driver - its registers, its IPsec, its temperatures: a
change to it is soaked when a line it adds or takes away names the connection table or the closing
check (conn, closing, flow, cand, tcp_seg), or when its lines cannot be read. A fault there does not
show in a short test: a change that passed every check and every lab point of its own refused ordinary
FINs and RSTs once a connection table under load held tens of thousands of connections - 312,782
refused against 17,411 passed in two hours, connections left half closed, new ones stalled - and was
seen only in a long run with many connections.

WHAT IT ASKS. A change to one of those files is soaked before it is merged: 30 minutes or more of
connections opened and closed without a pause, hundreds of thousands of them, beside connections that
live a few seconds - long enough to be made in hardware and closed there - and long-lived streams,
through an appliance of each family whose files the change touches, read every minute - the closings
the driver refused, whether each front port still receives, how full the connection table is, the
coprocessor's memory and the appliance's health. The soak ends with one line for the pull request's
body, which this reads:

    Soak record: PASS - XGS 136 (npuep 1a2b3c4d), 30 min, 1,234,567 connections, 4 streams; ...;
    soak-136-20261202T1000Z.json sha256 1a2b3c4d5e6f7a8b

(one line in the body; two here for the width)

It must say PASS, name a model of the family (scripts/xgs/models.py), last 30 minutes or more, count
its connections and name its record with the record's sha256. A line that says FAIL fails the check:
a change that fails its soak is not merged. A line may stand in a list or a quote ("- Soak record: ...").
One line for each family whose files changed: npuflow.c is soaked on an ARMADA appliance, octep_dp.c
on an OCTEON TX one.

AN OCTEON TX SOAK'S RECEIVE-RING STALLS. Its line also gives the frames the datapath received in the
soak and the receive-ring stalls the driver's watchdog counted in them - dev.octep.0.dp.rx_done and
dev.octep.0.dp.rxwd_stalls, the last reading less the first - with the stalls per million frames and
the frames per stall, as stall_field() writes them; the soak of 2026-12-02 06:05 UTC on the second
XGS 3300 would have written

    209,406,932 frames received, 508 receive-ring stalls (2.43 per million frames, one in 412,218 frames)

and "receive-ring stalls not read" stands where a count was not read, or went back in the soak
(rx_done counts from the ring's coming up). Under the cycled load that XGS 3300 counted one stall in
about 400,000 frames, 45 times the rate once measured, most of them made by a line on the console until
2026-12-28 (issue 1380); what causes the few that are left is not known:
the rate is seen, not judged, so that a release can be read against the soaks before it, until one is
chosen to fail above. Where the part is there it must be in that form and its figures must agree with
each other, or the line does not hold; an OCTEON TX line without it passes, and the check says the part
is not there - a line written before it was added has none.

A CHANGE TO COMMENTS ALONE. A file of the path whose change is confined to its comments - lines
inside /* */ or // comments added, removed or changed, every code token as it was - needs no soak. What
such a change does to a module was measured on 2026-12-02, with three lines added to the header of every
C file of npuep and octep and both built with -Werror: every section stayed byte-identical, at the same
size, except .text, where only the line numbers (__LINE__) passed to the lock and debug calls moved -
in a module the mtx_lock family takes its caller's file and line - and with them the build-id; no
opcode, register, address or other constant changed. Both sides of the file are read whole, their
comments taken out, and their tokens compared: string and character literals whole, a line break where
code ends a line (blank lines and lines that held a comment alone count as none). A code token changed
anywhere in the file, a comment or literal that does not close, or a side that cannot be read (a file
added or removed, the API's list), and the change counts as any other. This is read on the merge commit
only.

WHERE THE BODY IS READ. From the pull request as it stands, through the API (pull-requests: read), and
not from the event alone: a run started again keeps the event it began with, so a line added after the
push would never be read. The event's body where the API cannot be asked (no token, no network).

WHICH FILES. What the checked-out merge commit changes against its first parent (checkout's
fetch-depth: 2), which is what the pull request changes on its base; where the commit has one parent,
the API's list of the pull request's files, with each file's patch for octep.h's lines.
"""

import fnmatch
import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_PY = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs', 'models.py')

# pattern, family, what it holds, and for a file that holds more than the path: the changed lines that
# make it the path's (None: any change is)
TABLE_LINES = re.compile(r'conn|closing|flow|cand|tcp_seg', re.I)
PATHS = (
    ('contrib/npuep/npuflow*', 'armada', "the ARMADA driver's connection table and its closing check", None),
    ('contrib/npuep/npugiu.c', 'armada',
     "the ARMADA front ports' rings, where a FIN or a RST is held for the closing check", None),
    ('contrib/npuep/npupf.c', 'armada', "where the ARMADA driver asks pf whether a connection may go to hardware",
     None),
    ('contrib/octep/octep_dp*', 'octeontx', "the OCTEON TX datapath: its connection table and its closing check",
     None),
    ('contrib/octep/octep_flow*', 'octeontx', "the OCTEON TX connection table", None),
    ('contrib/octep/octep_pf.c', 'octeontx',
     "where the OCTEON TX driver asks pf whether a connection may go to hardware", None),
    ('contrib/octep/octep.h', 'octeontx',
     "the OCTEON TX driver's header, lines that name its connection table or closing check", TABLE_LINES),
)
FAMILY = {'armada': 'the ARMADA family (npuep)', 'octeontx': 'the OCTEON TX family (octep)'}
MINUTES = 30
LINE = re.compile(r'^\s*(?:[-*>]\s*)*Soak record:\s*(.*?)\s*$', re.M)
VERDICT = re.compile(r'^(PASS|FAIL)\b')
MODEL = re.compile(r'\b(XGS\s+\d+[a-z]*)\b')
LENGTH = re.compile(r'\b(\d+)\s*min\b')
CONNECTIONS = re.compile(r'\b(\d[\d,]*)\s+connections\b')
RECORD = re.compile(r'\b(soak-[\w.-]+\.json)\s+sha256\s+([0-9a-f]{8,64})\b')
EXAMPLE = ('Soak record: PASS - XGS 136 (npuep 1a2b3c4d), 30 min, 1,234,567 connections, 4 streams; closings '
           'refused 0 of 1,234,000 judged; frozen ports 0; table peak 4.9 %; coprocessor memory free 49 % -> 48 %; '
           'soak-136-20261202T1000Z.json sha256 1a2b3c4d5e6f7a8b')
# an OCTEON TX soak's frames received and receive-ring stalls (issue 1380): stall_field() writes them
STALLS = re.compile(r'\b(\d[\d,]*) frames received, (\d[\d,]*) receive-ring stalls? '
                    r'\((\d+(?:\.(\d+))?) per million frames(?:, one in (\d[\d,]*) frames)?\)')
STALLS_UNREAD = 'receive-ring stalls not read'
STALLS_NAMED = re.compile(r'receive-ring stall', re.I)
STALL_COUNTERS = ('dev.octep.0.dp.rx_done', 'dev.octep.0.dp.rxwd_stalls')


def per_stall(frames, stalls):
    """The frames received for each stall, to the nearest frame (a half up)."""
    return (2 * frames + stalls) // (2 * stalls)


def stall_field(frames, stalls):
    """The part of an OCTEON TX soak's line that gives the frames received and the receive-ring stalls
    counted in them, each the soak's last reading of its counter (STALL_COUNTERS) less its first:
    "209,406,932 frames received, 508 receive-ring stalls (2.43 per million frames, one in 412,218
    frames)". STALLS_UNREAD where either was not read, either went back, or no frame was received."""
    if frames is None or stalls is None or frames <= 0 or stalls < 0:
        return STALLS_UNREAD
    rate = '%.2f per million frames' % (stalls * 1e6 / frames)
    if stalls:
        rate += ', one in %s frames' % format(per_stall(frames, stalls), ',')
    return '%s frames received, %s receive-ring %s (%s)' % (
        format(frames, ','), format(stalls, ','), 'stall' if stalls == 1 else 'stalls', rate)


def stall_problem(m):
    """What does not agree in a line's frames received and receive-ring stalls (a STALLS match), or None.
    A figure written may be rounded or cut to the places it gives: it is held to one unit of its last."""
    frames, stalls = int(m.group(1).replace(',', '')), int(m.group(2).replace(',', ''))
    per_million, places, one_in = float(m.group(3)), len(m.group(4) or ''), m.group(5)
    if frames <= 0:
        return 'it counts receive-ring stalls in no frame received'
    rate = stalls * 1e6 / frames
    said = 'from its %s stalls in %s frames' % (format(stalls, ','), format(frames, ','))
    if abs(per_million - rate) > 10 ** -places + 1e-9:
        return '%s per million frames written, %.2f %s' % (m.group(3), rate, said)
    if stalls and one_in is None:
        return 'it gives no "one in ... frames" for its %s stalls' % format(stalls, ',')
    if not stalls and one_in is not None:
        return 'it gives "one in %s frames" for no stall' % one_in
    if one_in is not None and abs(int(one_in.replace(',', '')) - frames / stalls) > 1:
        return 'one in %s frames written, one in %s %s' % (one_in, format(per_stall(frames, stalls), ','), said)
    return None


EXAMPLE_OCTEONTX = (EXAMPLE.replace('XGS 136 (npuep', 'XGS 3300 (octep')
                    .replace('; soak-136-', '; %s; soak-3300-' % stall_field(123456789, 300)))


def families():
    """Each model's family, from scripts/xgs/models.py: {'XGS 136': 'armada', ...}."""
    spec = importlib.util.spec_from_file_location('models', MODELS_PY)
    models = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(models)
    return {row[0]: row[1] for row in models.MODELS.values()}


def family_of(model, models):
    """The family of a model as a line writes it ("XGS 136", "xgs  3300"), or None."""
    name = re.sub(r'\s+', ' ', model).lower()
    return next((f for m, f in models.items() if m.lower() == name), None)


def members(family, models):
    """The models of a family, by number: "XGS 87, XGS 87w, XGS 107, ..."."""
    return ', '.join(sorted((m for m, f in models.items() if f == family),
                            key=lambda m: (int(re.sub(r'\D', '', m)), m)))


def diff_lines(patch):
    """The lines a unified diff adds or takes away, without their sign or the files' header lines."""
    return [line[1:] for line in (patch or '').splitlines()
            if line[:1] in ('+', '-') and not line.startswith(('+++ ', '--- '))]


def code_tokens(text):
    """A C source's tokens with its comments taken out: string and character literals whole, other code
    split on white space, a line break where code ends a line (runs of them as one). None where a comment
    or a literal does not close."""
    out, word, i, n = [], [], 0, len(text)

    def flush():
        if word:
            out.append(''.join(word))
            del word[:]

    while i < n:
        c = text[i]
        if text.startswith('/*', i):
            j = text.find('*/', i + 2)
            if j < 0:
                return None
            flush()
            i = j + 2
        elif text.startswith('//', i):
            j = i
            while True:
                j = text.find('\n', j)
                if j < 0 or text[j - 1] != '\\':
                    break
                j += 1
            flush()
            i = n if j < 0 else j
        elif c in '"\'':
            j = i + 1
            while j < n and text[j] != c:
                if text[j] == '\n':
                    return None
                j += 2 if text[j] == '\\' else 1
            if j >= n:
                return None
            flush()
            out.append(text[i:j + 1])
            i = j + 1
        elif c == '\n':
            flush()
            if out and out[-1] != '\n':
                out.append('\n')
            i += 1
        elif c.isspace():
            flush()
            i += 1
        else:
            word.append(c)
            i += 1
    flush()
    while out and out[-1] == '\n':
        out.pop()
    return out


def same_code(before, after):
    """True where two sides of a C source differ in their comments alone, not in one code token."""
    a, b = code_tokens(before), code_tokens(after)
    return a is not None and b is not None and a == b


def touched(files, lines_of=None, comments_only=None, quiet=None):
    """{family: [(file, what it holds)]} for the files of the connection path among those changed.
    lines_of(name) gives a file's changed lines, or None where they cannot be read: such a file counts.
    comments_only(name) is True where the change is confined to the file's comments: such a file does
    not count, and is added to quiet (a list) where one is given."""
    found = {}
    for name in files:
        for pattern, family, what, lines in PATHS:
            if fnmatch.fnmatchcase(name, pattern):
                if comments_only and comments_only(name):
                    if quiet is not None:
                        quiet.append(name)
                    break
                changed = lines_of(name) if (lines is not None and lines_of) else None
                if lines is None or changed is None or any(lines.search(x) for x in changed):
                    found.setdefault(family, []).append((name, what))
                break
    return found


def records(body, models):
    """Every "Soak record:" line of the body, read: a dict each, with 'problem' where it does not hold."""
    out = []
    for m in LINE.finditer(body or ''):
        text = m.group(1)
        r = {'line': text, 'problem': None}
        verdict = VERDICT.match(text)
        model = MODEL.search(text)
        length = LENGTH.search(text)
        count = CONNECTIONS.search(text)
        record = RECORD.search(text)
        stalls = STALLS.search(text)
        r['frames'] = int(stalls.group(1).replace(',', '')) if stalls else None
        r['stalls'] = int(stalls.group(2).replace(',', '')) if stalls else None
        r['stalls_said'] = stalls.group(0) if stalls else STALLS_UNREAD if STALLS_UNREAD in text else None
        r['verdict'] = verdict.group(1) if verdict else None
        r['model'] = model.group(1) if model else None
        r['family'] = family_of(model.group(1), models) if model else None
        r['minutes'] = int(length.group(1)) if length else None
        r['connections'] = int(count.group(1).replace(',', '')) if count else None
        r['record'] = record.group(1) if record else None
        if not verdict:
            r['problem'] = 'it does not begin with PASS or FAIL'
        elif not model or not r['family']:
            r['problem'] = 'it names no model scripts/xgs/models.py knows (an "XGS 136", an "XGS 3300")'
        elif r['minutes'] is None:
            r['problem'] = 'it gives no length ("30 min")'
        elif r['minutes'] < MINUTES:
            r['problem'] = 'it lasted %d minutes, under %d' % (r['minutes'], MINUTES)
        elif not count:
            r['problem'] = 'it counts no connections ("1,234,567 connections")'
        elif not record:
            r['problem'] = 'it names no record with its sha256 ("soak-....json sha256 1a2b3c4d")'
        elif r['verdict'] == 'FAIL':
            r['problem'] = 'the soak failed: a change that fails its soak is not merged'
        elif stalls and stall_problem(stalls):
            r['problem'] = 'its frames received and receive-ring stalls do not agree: %s' % stall_problem(stalls)
        elif not r['stalls_said'] and STALLS_NAMED.search(text):
            r['problem'] = ('it names receive-ring stalls, and not as "%s" or "%s"'
                            % (stall_field(123456789, 300), STALLS_UNREAD))
        out.append(r)
    return out


def stalls_said(r):
    """What the check says of a record's receive-ring stalls: seen, not judged (issue 1380). None for a
    line of another family that does not give them."""
    if r['frames'] is not None:
        return 'receive-ring stalls, seen and not judged (issue 1380): %s' % r['stalls_said']
    if r['stalls_said']:
        return 'receive-ring stalls, seen and not judged (issue 1380): not read in this soak'
    if r['family'] == 'octeontx':
        return ('receive-ring stalls: not in the record - an OCTEON TX soak gives its frames received and its '
                'receive-ring stalls, as "%s" (issue 1380)' % stall_field(123456789, 300))
    return None


def judge(files, body, models, lines_of=None, comments_only=None):
    """(passed, lines to print) for a pull request's changed files and body."""
    quiet = []
    need = touched(files, lines_of, comments_only, quiet)
    lines = ['  %s - changed in its comments alone, every code token as it was: no soak' % name for name in quiet]
    if not need:
        return True, lines + ['no code of the connection path changed: no soak record needed']
    found = records(body, models)
    failed = []
    for family in sorted(need):
        lines.append('changed, %s - soaked on one of: %s' % (FAMILY[family], members(family, models)))
        lines.extend('  %s - %s' % (name, what) for name, what in need[family])
        mine = [r for r in found if r['family'] == family]
        good = [r for r in mine if r['problem'] is None]
        if good:
            r = good[0]
            lines.append('  soaked: %s, %d min, %s connections, %s' % (
                r['model'], r['minutes'], format(r['connections'], ','), r['record']))
            if stalls_said(r):
                lines.append('  ' + stalls_said(r))
            continue
        failed.append(family)
        if mine:
            for r in mine:
                lines.append('  FAILED: the soak record of %s does not hold: %s' % (r['model'], r['problem']))
        else:
            lines.append('  FAILED: no "Soak record:" line of an appliance of %s in the pull request\'s body'
                         % FAMILY[family])
    for r in found:
        if r['family'] is None or r['family'] not in need:
            lines.append('  (a "Soak record:" line read and not needed here: %s)' % (r['problem'] or r['model']))
    if failed:
        lines.append('A change to these files is soaked before it is merged (RELEASING.md, "What keeps a fault '
                     'from coming back"): add the soak\'s line to the body, as')
        lines.append('  ' + EXAMPLE)
        if 'octeontx' in failed:
            lines.append('and on an OCTEON TX appliance with its frames received and receive-ring stalls, as')
            lines.append('  ' + EXAMPLE_OCTEONTX)
        lines.append('then run this check again - it reads the body as it stands.')
    return not failed, lines


def api(path):
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        raise OSError('no token')
    req = urllib.request.Request('https://api.github.com' + path, headers={
        'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'os-xgs-npu check-soak-record'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def changed_files(repo, number):
    """The files the pull request changes, how they were read, a reader of a file's changed lines, and
    whether a file's change is confined to its comments (None: not known): the merge commit's against
    its first parent, or the API's list with each file's patch."""
    try:
        parents = subprocess.run(['git', 'rev-list', '--parents', '-n', '1', 'HEAD'], capture_output=True,
                                 text=True, timeout=60).stdout.split()
        if len(parents) == 3:
            diff = subprocess.run(['git', 'diff', '--name-only', parents[1], parents[0]], capture_output=True,
                                  text=True, timeout=60)
            if diff.returncode == 0:
                def lines_of(name):
                    try:
                        d = subprocess.run(['git', 'diff', '-U0', parents[1], parents[0], '--', name],
                                           capture_output=True, text=True, timeout=60)
                    except (OSError, subprocess.SubprocessError):
                        return None
                    return diff_lines(d.stdout) if d.returncode == 0 else None

                def comments_only(name):
                    sides = []
                    for rev in (parents[1], parents[0]):
                        try:
                            r = subprocess.run(['git', 'show', '%s:%s' % (rev, name)], capture_output=True,
                                               timeout=60)
                        except (OSError, subprocess.SubprocessError):
                            return False
                        if r.returncode:
                            return False
                        sides.append(r.stdout.decode('utf-8', 'surrogateescape'))
                    return same_code(*sides)
                return ([f for f in diff.stdout.splitlines() if f], 'the merge commit against its base', lines_of,
                        comments_only)
    except (OSError, subprocess.SubprocessError):
        pass
    files, patches, page = [], {}, 1
    while True:
        batch = api('/repos/%s/pulls/%d/files?per_page=100&page=%d' % (repo, number, page))
        for f in batch:
            files.append(f['filename'])
            patches[f['filename']] = diff_lines(f['patch']) if f.get('patch') else None
        if len(batch) < 100 or page >= 30:
            return files, 'the pull request\'s files (API)', patches.get, None
        page += 1


def current_body(repo, number, event_body):
    try:
        return api('/repos/%s/pulls/%d' % (repo, number)).get('body') or '', 'as it stands (API)'
    except (OSError, urllib.error.URLError, ValueError) as e:
        return event_body or '', 'from the event (the API could not be asked: %s)' % e


def main():
    event = os.environ.get('GITHUB_EVENT_NAME', '')
    if event not in ('pull_request', 'pull_request_target'):
        print('not a pull request (%s): no soak record to read' % (event or 'no event'))
        return 0
    with open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8') as f:
        payload = json.load(f)
    pr = payload['pull_request']
    repo = os.environ.get('GITHUB_REPOSITORY') or payload['repository']['full_name']
    files, how, lines_of, comments_only = changed_files(repo, int(pr['number']))
    print('%d files changed (%s)' % (len(files), how))
    body, where = current_body(repo, int(pr['number']), pr.get('body'))
    print('the body read %s' % where)
    passed, lines = judge(files, body, families(), lines_of, comments_only)
    print('\n'.join(lines))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
