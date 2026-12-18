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
"""What changed in the kernel's sources between the kernel compat.json records and a new OPNsense
release, read against the headers the drivers include - for the issue .github/workflows/upstream.yml
raises when a release comes out.

    kernel-diff.py --src <a clone of opnsense/src> --old <commit> --new <commit> [--drivers <dir>...]

The clone needs the two commits and their trees, not their history or their blobs: upstream.yml fetches
each at depth 1 with --filter=blob:none, and the headers read and the lines counted are fetched as they
are needed, a level of includes at a time. It prints Markdown, and exits 0 whatever it found: a change
is something to read, not a failure.

WHY. The drivers are C against one kernel's headers, and a release is followed on every appliance by
rebuilding them against the new kernel's own sources (install/kernel-follow.sh), which is right only
while nothing they use changed its layout. Issue 1243, the first time it was read by hand: 38 files
under sys/ changed between 26.7.9 and 26.7.10, four of them headers, none of them one the drivers
include or reach through their includes. This says the same from the trees alone, for every release,
before anyone updates.

WHAT IT NAMES, and never cuts short. A header a driver includes, with the files that include it. A
header the drivers reach through those: every #include of every header reached, followed through the
new tree and the old one, both sides of every #if, so it reads more than a build would - netipsec/xform.h
brings in opencrypto/ and crypto/, net/pfvar.h netpfil/pf/. A header in a directory one of those is in,
which nothing they reach includes (sys/netinet/tcp_var.h in 26.7.10). And every other file that changed in
such a directory, the .c files above all: the code there is what the drivers call, or stand in front
of - both take the kernel's ESP output from sys/netipsec/xform_esp.c and call it - and it changes with
no header changing at all, as xform_esp.c did in 26.7.10: counted by directory, in a list cut at twelve
directories, it was hidden. Other kernel headers are listed to twenty, and the rest of sys/ is counted
by directory.

WHAT IT CANNOT SEE. It reads which files changed, not what changed in them; and a header reached only
through a name the build makes (opt_*.h) or a path the build adds is not followed. So what it names is
read before the appliances are updated, and the drivers are rebuilt for every new kernel whatever it
says.
"""
import argparse
import os
import posixpath
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# The kernel modules the follower rebuilds for every kernel: the two coprocessor drivers and the
# eMMC controller's (contrib/fchemmc, the system disk of an XGS 87).
DRIVERS = [os.path.join(HERE, '..', 'contrib', d) for d in ('npuep', 'octep', 'fchemmc')]
INCLUDE = re.compile(r'^\s*#\s*include\s*<([^>]+)>', re.M)
# every include of a kernel header: <...> and "...", the second first beside the header itself
INCLUDE_ANY = re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]', re.M)
# The header that carries the kernel's ABI version: a change of __FreeBSD_version there moves the
# range a module declares, which kldload checks.
PARAM = 'sys/sys/param.h'
LISTED = 20
DIRECTORIES = 12
# the directories a kernel build adds to the include path beside sys/ itself, for a name with no
# directory in it (<ck_queue.h>)
FLAT = ('sys/contrib/ck/include/',)


def includes(dirs):
    """{kernel header as included: [driver file, ...]} - every <...> include of every .c and .h in the
    drivers' directories"""
    found = {}
    for d in dirs:
        for name in sorted(os.listdir(d)):
            if not name.endswith(('.c', '.h')):
                continue
            with open(os.path.join(d, name), encoding='utf-8', errors='replace') as f:
                for header in INCLUDE.findall(f.read()):
                    found.setdefault(header, []).append('%s/%s' % (os.path.basename(os.path.normpath(d)), name))
    return found


def in_tree(header):
    """Where an included header is in the kernel's sources: <machine/x.h> is the architecture's own
    (amd64, and x86 which it takes much of from), <x86/x.h> is x86's, every other one is under sys/ as
    it is named. opt_*.h and the like are made by the build, and are nowhere in the tree."""
    if header.startswith('machine/'):
        rest = header[len('machine/'):]
        return ['sys/amd64/include/' + rest, 'sys/x86/include/' + rest]
    if header.startswith('x86/'):
        return ['sys/x86/include/' + header[len('x86/'):]]
    if '/' not in header:
        return []
    return ['sys/' + header]


def resolve(name, frm, quoted, tree):
    """The files of the tree an #include of name in frm can mean: beside frm first where it is
    quoted, then as <name>. Every one that exists, as a build that takes either #if side would."""
    found = []
    if quoted:
        found.append(posixpath.normpath(posixpath.join(posixpath.dirname(frm), name)))
    found += in_tree(name)
    if '/' not in name:
        found += [d + name for d in FLAT]
    return [p for p in found if p in tree]


def git(src, *args):
    return subprocess.run(['git', '-C', src] + list(args), capture_output=True, text=True,
                          check=True).stdout


def changed(src, old, new):
    """[(status, path)] of every path under sys/ that differs between the two commits"""
    out = git(src, 'diff', '--no-renames', '--name-status', old, new, '--', 'sys/')
    rows = []
    for line in out.splitlines():
        parts = line.split('\t')
        if len(parts) >= 2:
            rows.append((parts[0][:1], parts[-1]))
    return rows


def numstat(src, old, new, paths):
    """{path: (added, removed)} for the paths given"""
    if not paths:
        return {}
    counts = {}
    for i in range(0, len(paths), 200):
        out = git(src, 'diff', '--no-renames', '--numstat', old, new, '--', *paths[i:i + 200])
        for line in out.splitlines():
            parts = line.split('\t')
            if len(parts) == 3:
                counts[parts[2]] = (parts[0], parts[1])
    return counts


def freebsd_version(src, rev):
    """__FreeBSD_version in sys/sys/param.h at a commit, or None"""
    try:
        text = git(src, 'show', '%s:%s' % (rev, PARAM))
    except subprocess.CalledProcessError:
        return None
    m = re.search(r'^#define\s+__FreeBSD_version\s+(\d+)', text, re.M)
    return m.group(1) if m else None


# ---------------------------------------------------------------- the headers the drivers reach

def files(src, rev):
    """{path: blob} of every file under sys/ at a commit - from its trees, which a clone without
    blobs holds"""
    tree = {}
    for line in git(src, 'ls-tree', '-r', rev, '--', 'sys/').splitlines():
        meta, _, path = line.partition('\t')
        parts = meta.split()
        if len(parts) == 3 and parts[1] == 'blob':
            tree[path] = parts[2]
    return tree


def prefetch(src, blobs):
    """In a clone without blobs, the ones not here yet fetched in one request, as git fetches what it
    lacks itself - where reading them one at a time would make a request each. Best effort: what is
    still missing is fetched as it is read, or said to be unread."""
    try:
        if git(src, 'config', '--get', 'remote.origin.promisor').strip() != 'true':
            return
    except subprocess.CalledProcessError:
        return
    # bytes, not text: on Windows text written to a pipe ends its lines in \r\n, which fetch --stdin
    # takes as part of the name
    check = subprocess.run(['git', '-C', src, 'cat-file', '--batch-check'], input=('\n'.join(blobs) + '\n').encode(),
                           capture_output=True, env=dict(os.environ, GIT_NO_LAZY_FETCH='1'))
    missing = [line.split()[0] for line in check.stdout.decode('ascii', 'replace').splitlines()
               if line.endswith(' missing')]
    if missing:
        subprocess.run(['git', '-C', src, '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '-q', '--no-tags',
                        '--no-write-fetch-head', '--recurse-submodules=no', '--filter=blob:none', '--stdin',
                        'origin'], input=('\n'.join(missing) + '\n').encode(), capture_output=True)


def read(src, blobs):
    """{blob: text} of the blobs given, read in one go; one that cannot be read is left out"""
    blobs = sorted(set(blobs))
    if not blobs:
        return {}
    prefetch(src, blobs)
    p = subprocess.run(['git', '-C', src, 'cat-file', '--batch'], input=('\n'.join(blobs) + '\n').encode(),
                       capture_output=True)
    out, texts, at = p.stdout, {}, 0
    while at < len(out):
        end = out.find(b'\n', at)
        if end < 0:
            break
        head = out[at:end].decode('ascii', 'replace').split()
        at = end + 1
        if len(head) != 3:
            continue
        size = int(head[2])
        texts[head[0]] = out[at:at + size].decode('utf-8', 'replace')
        at += size + 1
    return texts


def reached(src, rev, direct):
    """({path: the path that includes it} of every file at rev the direct headers lead to, each
    direct one with None; [paths that could not be read]) - every #include followed, a level at a
    time"""
    tree = files(src, rev)
    parent = {p: None for p in direct if p in tree}
    level, unread = sorted(parent), []
    while level:
        texts = read(src, [tree[p] for p in level])
        found = []
        for path in level:
            text = texts.get(tree[path])
            if text is None:
                unread.append(path)
                continue
            for quote, name in INCLUDE_ANY.findall(text):
                for p in resolve(name.strip(), path, quote == '"', tree):
                    if p not in parent:
                        parent[p] = path
                        found.append(p)
        level = sorted(found)
    return parent, unread


def chain(parent, path):
    """the files from the one a driver includes down to the one that includes path"""
    out = []
    p = parent.get(path)
    while p is not None:
        out.append(p)
        p = parent.get(p)
    return list(reversed(out))


# ---------------------------------------------------------------- the report

def classify(rows, used, reach=None):
    """(the headers a driver includes, the headers reached through them, the headers in a directory
    those are in, the other files in such a directory, every other header, every other file) - each a
    list of (status, path), the first with the driver files and the second with the files between"""
    direct = {}
    for header, files_ in used.items():
        for path in in_tree(header):
            direct[path] = (header, files_)
    reach = reach if reach is not None else {p: None for p in direct}
    dirs = {posixpath.dirname(p) for p in list(direct) + list(reach)}
    named, through, near, sources, headers, other = [], [], [], [], [], []
    for status, path in rows:
        if path in direct:
            named.append((status, path, direct[path]))
        elif path in reach:
            through.append((status, path, chain(reach, path)))
        elif posixpath.dirname(path) in dirs:
            (near if path.endswith('.h') else sources).append((status, path))
        elif path.endswith('.h'):
            headers.append((status, path))
        else:
            other.append((status, path))
    return named, through, near, sources, headers, other


def short(rev):
    return rev[:12]


def plural(n, word, words=None):
    return '%d %s' % (n, word if n == 1 else (words or word + 's'))


def report(src, old, new, dirs, old_name=None, new_name=None):
    rows = changed(src, old, new)
    used = includes(dirs)
    direct = sorted({p for header in used for p in in_tree(header)})
    # Through the new tree first, and the old one for a header only it held: a header taken away is
    # named as one the drivers reached.
    reach, unread = reached(src, new, direct)
    before, unread_before = reached(src, old, direct)
    for path, by in before.items():
        reach.setdefault(path, by)
    unread = sorted(set(unread) | set(unread_before))
    named, through, near, sources, headers, other = classify(rows, used, reach)
    counts = numstat(src, old, new, [p for _, p, _ in named] + [p for _, p, _ in through] +
                     [p for _, p in near] + [p for _, p in sources] + [p for _, p in headers])
    out = []
    say = out.append
    nheaders = sum(1 for _, p in rows if p.endswith('.h'))
    say('Between `%s` (%s) and `%s` (%s) in github.com/opnsense/src, %s under `sys/` changed: %s and %s. '
        'The drivers include %s, and reach %d more files of the tree through those.' % (
            short(old), old_name or 'the kernel compat.json records', short(new), new_name or 'the new release',
            plural(len(rows), 'file'), plural(nheaders, 'header'), plural(len(rows) - nheaders, 'other file'),
            plural(len(used), 'kernel header'), len(set(reach) - set(direct))))
    say('')
    v_old, v_new = freebsd_version(src, old), freebsd_version(src, new)
    if v_old and v_new and v_old != v_new:
        say('- `__FreeBSD_version` moves from %s to %s.' % (v_old, v_new))
    elif v_old and v_new:
        say('- `__FreeBSD_version` stays %s.' % v_new)

    def line(status, path, why=''):
        a, r = counts.get(path, ('?', '?'))
        kind = {'A': 'added', 'D': 'removed', 'M': 'changed'}.get(status, 'changed')
        return '  - `%s` %s (+%s -%s)%s' % (path, kind, a, r, why)

    if named:
        say('- **%s a driver includes changed** - read %s before an appliance is updated:' % (
            plural(len(named), 'header'), 'it' if len(named) == 1 else 'each'))
        for status, path, (header, files_) in named:
            say(line(status, path, ', as `<%s>` in %s' % (header, ', '.join(sorted(set(files_))[:4]))))
    if through:
        say('- **%s the drivers reach through their includes changed** - read %s before an appliance is '
            'updated:' % (plural(len(through), 'header'), 'it' if len(through) == 1 else 'each'))
        for status, path, between in through:
            say(line(status, path, ', through %s' % ' > '.join('`%s`' % p for p in between)))
    if not named and not through:
        say('- **No header the drivers include, or reach through their includes, changed.**')
    if sources:
        say('- **%s changed in a directory the drivers include from** - what the drivers call there, or '
            'stand in front of, may have changed with no header changing; read %s before an appliance is '
            'updated:' % (plural(len(sources), 'other file'), 'it' if len(sources) == 1 else 'each'))
        for status, path in sources:
            say(line(status, path))
    if near:
        say('- %s in a directory the drivers include from, which nothing they include reaches:' % (
            plural(len(near), 'header')))
        for status, path in near:
            say(line(status, path))
    if unread:
        say('- %s the drivers reach could not be read, so what %s include%s was not followed: %s.' % (
            plural(len(unread), 'header'), 'it' if len(unread) == 1 else 'they', 's' if len(unread) == 1 else '',
            ', '.join('`%s`' % p for p in unread)))
    if headers:
        say('- %s:' % plural(len(headers), 'other kernel header'))
        for status, path in headers[:LISTED]:
            say(line(status, path))
        if len(headers) > LISTED:
            say('  - and %d more' % (len(headers) - LISTED))
    if other:
        tops = {}
        for _, path in other:
            parts = path.split('/')
            top = '/'.join(parts[:3]) if len(parts) > 3 else '/'.join(parts[:2])
            tops[top] = tops.get(top, 0) + 1
        most = sorted(tops.items(), key=lambda kv: (-kv[1], kv[0]))
        say('- %s, by directory, none of them one the drivers include from: %s.' % (
            plural(len(other), 'other file'), ', '.join('`%s` %d' % (t, n) for t, n in most[:DIRECTORIES]) +
            (', and %d more' % (len(tops) - DIRECTORIES) if len(tops) > DIRECTORIES else '')))
    say('')
    say('This reads which files changed, not what changed in them, and follows every `#include` of the '
        'headers the drivers include through both trees; a header reached only through a name the build '
        'makes is not seen. The drivers are rebuilt for the new kernel on every appliance whatever this '
        'says.')
    return '\n'.join(out) + '\n'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 epilog='kernel-diff.py, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)',
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src', required=True, help='a clone of opnsense/src holding both commits')
    ap.add_argument('--old', required=True, help='the commit of the kernel compat.json records')
    ap.add_argument('--new', required=True, help="the commit of the new release's kernel")
    ap.add_argument('--old-name', help='what to call the old commit, e.g. 26.7.9')
    ap.add_argument('--new-name', help='what to call the new one, e.g. 26.7.10')
    ap.add_argument('--drivers', nargs='*', default=DRIVERS, help='the drivers\' source directories')
    args = ap.parse_args(argv)
    sys.stdout.write(report(args.src, args.old, args.new, args.drivers, args.old_name, args.new_name))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
