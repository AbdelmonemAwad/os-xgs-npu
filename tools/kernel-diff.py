#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""What changed in the kernel's sources between the kernel compat.json records and a new OPNsense
release, read against the headers the drivers include - for the issue .github/workflows/upstream.yml
raises when a release comes out.

    kernel-diff.py --src <a clone of opnsense/src> --old <commit> --new <commit> [--drivers <dir>...]

The clone needs the two commits and their trees, not their history or their blobs: upstream.yml fetches
each at depth 1 with --filter=blob:none, and git fetches what a line count needs as it goes. It prints
Markdown, and exits 0 whatever it found: a change is something to read, not a failure.

WHY. The drivers are C against one kernel's headers, and a release is followed on every appliance by
rebuilding them against the new kernel's own sources (install/kernel-follow.sh), which is right only
while nothing they use changed its layout. Issue 1243, the first time it was read by hand: 38 files
under sys/ changed between 26.7.9 and 26.7.10, four of them headers, none of them one the drivers
include. This says the same from the trees alone, for every release, before anyone updates.

WHAT IT CAN AND CANNOT SEE. It compares file names. A header a driver includes directly is named; a
header in a directory a driver includes from is named apart, because the drivers can reach it through
another one (sys/netinet/tcp_var.h through netinet/ headers, say); anything else under sys/ is counted.
A structure reached through a chain of includes from a directory the drivers never name is not seen
here - which is why a change it lists is read before the appliances are updated, and why the drivers
are rebuilt for every new kernel whatever it says.
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVERS = [os.path.join(HERE, '..', 'contrib', d) for d in ('npuep', 'octep')]
INCLUDE = re.compile(r'^\s*#\s*include\s*<([^>]+)>', re.M)
# The header that carries the kernel's ABI version: a change of __FreeBSD_version there moves the
# range a module declares, which kldload checks.
PARAM = 'sys/sys/param.h'
LISTED = 20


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
    (amd64, and x86 which it takes much of from), every other one is under sys/ as it is named.
    opt_*.h and the like are made by the build, and are nowhere in the tree."""
    if header.startswith('machine/'):
        rest = header[len('machine/'):]
        return ['sys/amd64/include/' + rest, 'sys/x86/include/' + rest]
    if '/' not in header:
        return []
    return ['sys/' + header]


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
    out = git(src, 'diff', '--no-renames', '--numstat', old, new, '--', *paths)
    counts = {}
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


def classify(rows, used):
    """(the headers a driver includes, the headers in a directory a driver includes from, every other
    header, every other file) - each a list of (status, path), the first with the driver files"""
    direct = {}
    for header, files in used.items():
        for path in in_tree(header):
            direct[path] = (header, files)
    dirs = {os.path.dirname(p) for p in direct}
    named, near, headers, other = [], [], [], []
    for status, path in rows:
        if path in direct:
            named.append((status, path, direct[path]))
        elif path.endswith('.h') and os.path.dirname(path) in dirs:
            near.append((status, path))
        elif path.endswith('.h'):
            headers.append((status, path))
        else:
            other.append((status, path))
    return named, near, headers, other


def short(rev):
    return rev[:12]


def report(src, old, new, dirs, old_name=None, new_name=None):
    rows = changed(src, old, new)
    used = includes(dirs)
    named, near, headers, other = classify(rows, used)
    counts = numstat(src, old, new, [p for _, p, _ in named] + [p for _, p in near] + [p for _, p in headers])
    out = []
    say = out.append
    say('Between `%s` (%s) and `%s` (%s) in github.com/opnsense/src, %d file%s under `sys/` changed: '
        '%d header%s and %d other file%s. The drivers include %d kernel header%s.' % (
            short(old), old_name or 'the kernel compat.json records', short(new), new_name or 'the new release',
            len(rows), '' if len(rows) == 1 else 's', len(named) + len(near) + len(headers),
            '' if len(named) + len(near) + len(headers) == 1 else 's', len(other), '' if len(other) == 1 else 's',
            len(used), '' if len(used) == 1 else 's'))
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
        say('- **%d header%s a driver includes changed** - read %s before an appliance is updated:' % (
            len(named), '' if len(named) == 1 else 's', 'it' if len(named) == 1 else 'each'))
        for status, path, (header, files) in named:
            say(line(status, path, ', as `<%s>` in %s' % (header, ', '.join(sorted(set(files))[:4]))))
    else:
        say('- **No header a driver includes changed.**')
    if near:
        say('- %d header%s in a directory the drivers include from - not included by name, and reachable '
            'through one that is:' % (len(near), '' if len(near) == 1 else 's'))
        for status, path in near[:LISTED]:
            say(line(status, path))
        if len(near) > LISTED:
            say('  - and %d more' % (len(near) - LISTED))
    if headers:
        say('- %d other kernel header%s:' % (len(headers), '' if len(headers) == 1 else 's'))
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
        say('- %d other file%s, by directory: %s.' % (
            len(other), '' if len(other) == 1 else 's',
            ', '.join('`%s` %d' % (t, n) for t, n in sorted(tops.items(), key=lambda kv: (-kv[1], kv[0]))[:12]) +
            (', and more' if len(tops) > 12 else '')))
    say('')
    say('This compares file names, not what is in them: a structure reached through a chain of includes '
        'from a directory the drivers never name is not seen here. The drivers are rebuilt for the new '
        'kernel on every appliance whatever this says.')
    return '\n'.join(out) + '\n'


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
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
