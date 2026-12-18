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
"""The module library's bookkeeping, for .github/workflows/kernel-modules.yml.

    kernel-modules.py plan --library modules.json --out plan.json [--rebuild]
    kernel-modules.py assemble --plan plan.json --built <dir> --tag <modules-...> --out modules.json

plan reads the OPNsense kernel sets in the support window - every set of the current series (SERIES,
at MIRROR) and the newest of the series before it (PREVIOUS, at PREVIOUS_MIRROR) - reads the version
line of each set the library does not know yet from its kernel (the line kernel-follow.sh reads from
/boot/kernel/kernel), and lists for building each kernel whose set is missing from the library or was
built from other driver sources than the ones in this checkout. assemble writes the new library's list,
naming its tag: the entries of the library before it still in the window and still from these sources,
whose archives the workflow carries over, and the sets just built. A library is a release of its own,
never changed once published (the project's releases are immutable), so every archive the list names is
put up with it.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep'))
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location('fetch_prebuilt', os.path.join(sys.path[0], 'fetch-prebuilt.py'))
fetch_prebuilt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fetch_prebuilt)

REPO = 'AbdelmonemAwad/os-xgs-npu'
DRIVERS = {'octep.ko': 'contrib/octep', 'npuep.ko': 'contrib/npuep', 'fchemmc.ko': 'contrib/fchemmc'}
SET = re.compile(r'kernel-(\d+\.\d+(?:\.\d+)?(?:_\d+)?)-amd64\.txz')
VERSION = re.compile(rb'FreeBSD [0-9][\t\x20-\x7e]*stable/[^ \t\x00-\x1f\x7f-\xff]+[\t\x20-\x7e]*')
PRINTABLE = re.compile(rb'[\t\x20-\x7e]{4,}')


def get(url, limit=256 << 20):
    request = urllib.request.Request(url, headers={'User-Agent': 'os-xgs-npu kernel-modules'})
    with urllib.request.urlopen(request, timeout=300) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise SystemExit('%s is larger than expected' % url)
    return data


def sets_at(base, series):
    """The kernel sets of series listed at base/<series>/sets/, oldest first by version."""
    url = '%s/%s/sets/' % (base.rstrip('/'), series)
    found = set(m.group(0) for m in SET.finditer(get(url, 4 << 20).decode('utf-8', 'replace')))
    # a series' directory holds the set of the next one's first release as well, for the upgrade
    names = sorted((n for n in found if re.fullmatch(re.escape(series) + r'(?:[._].*)?', SET.match(n).group(1))),
                   key=lambda n: [int(x) for x in re.split(r'[._]', SET.match(n).group(1))])
    return [{'set': n, 'url': url + n, 'series': series} for n in names]


def version_line(kernel):
    """What `strings -a kernel | grep -m1 -E '^FreeBSD [0-9].*stable/[^ ]+'` prints."""
    for run in PRINTABLE.finditer(kernel):
        if VERSION.match(run.group(0)):
            return run.group(0).decode('ascii')
    return ''


def kernel_of(url):
    with tarfile.open(fileobj=io.BytesIO(get(url)), mode='r:xz') as archive:
        for member in archive.getmembers():
            if member.name.lstrip('./') == 'boot/kernel/kernel':
                return version_line(archive.extractfile(member).read())
    return ''


def commit_of(line):
    for word in line.split():
        if word.startswith('stable/'):
            return word.rsplit('-', 1)[-1]
    return ''


def digests(root):
    return {name: fetch_prebuilt.digest(os.path.join(root, tree)) for name, tree in DRIVERS.items()}


def read_library(path):
    try:
        with open(path) as handle:
            found = json.load(handle)
        return found.get('kernels', []) if isinstance(found, dict) else []
    except (OSError, ValueError):
        return []


def plan(args):
    window = sets_at(os.environ['MIRROR'], os.environ['SERIES'])
    if os.environ.get('PREVIOUS'):
        previous = sets_at(os.environ.get('PREVIOUS_MIRROR') or os.environ['MIRROR'], os.environ['PREVIOUS'])
        window = previous[-1:] + window
    library = {e.get('set'): e for e in read_library(args.library) if isinstance(e, dict)}
    sources = digests(args.sources)
    build, keep = [], []
    for item in window:
        known = library.get(item['set'])
        item['kernel'] = known['kernel'] if known and known.get('kernel') else kernel_of(item['url'])
        item['commit'] = commit_of(item['kernel'])
        if not item['kernel'] or not re.fullmatch(r'[0-9a-f]{7,40}', item['commit']):
            print('::warning::no OPNsense kernel version line in %s; skipped' % item['set'])
            continue
        item['archive'] = 'modules-%s-%s.tar.gz' % (item['series'], item['commit'][:12])
        # Two sets of one kernel commit (a point release that left the kernel as it was): one archive,
        # one build - an appliance looks its kernel up by the version line, not by the set.
        if item['archive'] in set(e.get('archive') for e in keep + build):
            continue
        # The FreeBSD the series is built on: its make files and compiler, not the newer one's.
        item['freebsd'] = os.environ.get('PREVIOUS_FREEBSD', '14.3') if item['series'] != os.environ['SERIES'] \
            else os.environ.get('FREEBSD', '15.1')
        if known and not args.rebuild and known.get('sources') == sources:
            keep.append(known)
        else:
            build.append(item)
    names = set(i['set'] for i in window)
    gone = sorted(set(e['archive'] for s, e in library.items() if s not in names and e.get('archive')))
    current = [i['set'] for i in window if i['series'] == os.environ['SERIES'] and i.get('archive')]
    result = {'release': args.release, 'sources': sources, 'build': build, 'keep': keep, 'gone': gone,
              'newest': current[-1] if current else ''}
    with open(args.out, 'w') as handle:
        json.dump(result, handle, indent=1)
    print('%d kernel(s) to build, %d kept, %d archive(s) out of the window' % (len(build), len(keep), len(gone)))
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a') as handle:
            handle.write('matrix=%s\n' % json.dumps({'include': build}))
            handle.write('any=%s\n' % ('yes' if build else 'no'))


def assemble(args):
    with open(args.plan) as handle:
        planned = json.load(handle)
    kernels = []
    for entry in planned['keep']:
        if not os.path.isfile(os.path.join(args.built, entry['archive'])):
            raise SystemExit('%s, kept from the library before, is not here to carry over' % entry['archive'])
        kernels.append(entry)
    for item in planned['build']:
        path = os.path.join(args.built, item['archive'])
        if not os.path.isfile(path):
            print('::warning::%s was not built; %s stays out of the library' % (item['archive'], item['set']))
            continue
        with open(path, 'rb') as handle:
            data = handle.read()
        # the ref of the run that built it, whose build provenance the signer checks (sign.sh); an entry
        # kept into a later library keeps it
        kernels.append({'set': item['set'], 'series': item['series'], 'kernel': item['kernel'],
                        'archive': item['archive'], 'size': len(data),
                        'sha256': hashlib.sha256(data).hexdigest(), 'sources': planned['sources'],
                        'ref': os.environ.get('GITHUB_REF', '')})
    with open(args.out, 'w') as handle:
        json.dump({'repository': REPO, 'tag': args.tag, 'release': planned.get('release', ''), 'kernels': kernels},
                  handle, indent=1, sort_keys=True)
        handle.write('\n')
    print('%d kernel(s) in the library' % len(kernels))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='what', required=True)
    p = sub.add_parser('plan')
    p.add_argument('--library', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--rebuild', action='store_true')
    # the tree of the release the appliances install (kernel-modules.yml checks it out), not this one
    p.add_argument('--sources', default=os.path.join(HERE, '..'))
    # that release's tag, named in the library: the signer reads its sources to check the digests
    p.add_argument('--release', default='')
    a = sub.add_parser('assemble')
    a.add_argument('--plan', required=True)
    a.add_argument('--tag', required=True)
    a.add_argument('--built', required=True)
    a.add_argument('--out', required=True)
    args = parser.parse_args()
    (plan if args.what == 'plan' else assemble)(args)


if __name__ == '__main__':
    main()
