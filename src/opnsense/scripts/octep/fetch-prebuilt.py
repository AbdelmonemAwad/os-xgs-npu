#!/usr/local/bin/python3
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
"""The signed prebuilt modules for one kernel, from the project's module library.

The kernel follower (install/kernel-follow.sh) builds the driver on the appliance from the kernel's
own sources, 350 MB fetched over the WAN. An appliance whose WAN is behind the module it is building
for cannot do that (issue 881). The library is built on GitHub for every OPNsense kernel in the support
window: one archive per kernel, holding npuep.ko, octep.ko and fchemmc.ko, each with the stamp
(<module>.kernel) of the kernel it was built against, listed in modules.json and signed with the
release key (modules.json.sig, Ed25519, the same key as release.json).

    fetch-prebuilt.py <kernel version line> <directory> <module>=<its source tree> ...
    fetch-prebuilt.py --digest <source tree>
    fetch-prebuilt.py --has <kernel version line> <module>=<its source tree> ...

The first form writes into <directory> each module named whose prebuilt build is from the same driver
sources as the tree given beside it - the digest of its Makefile, *.c and *.h (the second form prints
it, and the library's build uses this same function) - so a module from one release's sources never goes
in under another's. It prints PREBUILT=<directory> and exits 0 only when everything checked: the list's
signature with a key in scripts/xgs/release-keys, the archive's size and SHA-256 as the signed list
gives them, nothing in it outside its three modules and their stamps, and every stamp the kernel asked
for, word for word. Any other outcome prints one line saying why and exits 1, and the follower builds
from the sources as before; nothing here installs anything. NONET=1 reads a library carried onto the
appliance (LIBRARY_DIR) and never the network; without it a carried library is read first, and the
library on GitHub when the carried one has nothing for this kernel.

The third form downloads no module: it reads the signed list alone, the carried one and then GitHub's
as the first form does, and says whether it has a module named built for that kernel from those
sources. Exit 0, a line saying where, when one has; exit 1 when the list read and verified has none,
with LIBRARY=<its tag> after the reason; exit 3 when nothing can tell - no list could be read, or none
verified. update.py asks it before an update installs a release, whose library is built after the
release is published (issue 1417).

The project's releases are immutable - a published one takes no file more - so the library is not one
release kept up to date but a new one each time it changes: a pre-release tagged modules-<UTC time>,
signed as the project's releases are and published once signed. This reads the newest one published
(the release list, through the update mirror as update.py reads it, then GitHub itself), and takes its
list only when the list names that same tag: a list signed for one library is never read as another's.
"""
import glob
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request

REPO = 'AbdelmonemAwad/os-xgs-npu'
# A library's base URL given outright (tests, or a copy elsewhere); the newest published one otherwise.
LIBRARY = os.environ.get('XGS_MODULE_LIBRARY', '')
GITHUB_API = 'https://api.github.com'
MIRROR = os.environ.get('XGS_UPDATE_MIRROR', 'https://npuforge.org/api/github')
LIBRARY_TAG = re.compile(r'modules-[0-9]{8}T[0-9]{6}Z\Z')
LIBRARY_DIR = os.environ.get('XGS_MODULE_LIBRARY_DIR', '/usr/local/share/os-xgs-npu/kernel-modules')
HERE = os.path.dirname(os.path.abspath(__file__))
RELEASE_KEYS = os.environ.get('XGS_RELEASE_KEYS', os.path.join(HERE, '..', 'xgs', 'release-keys'))
OPENSSL = os.environ.get('OPENSSL', '/usr/bin/openssl')
LIST = 'modules.json'
LIST_MAX = 1 << 20
ARCHIVE_MAX = 16 << 20
NAMES = ('npuep.ko', 'octep.ko', 'fchemmc.ko')
ARCHIVE_NAME = re.compile(r'modules-[A-Za-z0-9._+-]{1,96}\.tar\.gz\Z')
SHA256 = re.compile(r'[0-9a-f]{64}\Z')


class Refused(Exception):
    pass


class Absent(Refused):
    """A list read and verified that has no module for the kernel and the sources asked for; tag, the
    library the list was signed for."""

    def __init__(self, reason, tag):
        super().__init__(reason)
        self.tag = tag


def digest(tree):
    """The driver sources' identity: SHA-256 over the Makefile, *.c and *.h of tree, by name, each as
    its name, its length and its bytes. '' when tree holds no Makefile."""
    if not os.path.isfile(os.path.join(tree, 'Makefile')):
        return ''
    # what install.sh's copy_driver lays down: the generated headers a stale checkout may hold are not
    # sources, and an installed tree never has them
    names = sorted(n for n in (os.path.basename(p) for p in
                               glob.glob(os.path.join(tree, '*.c')) + glob.glob(os.path.join(tree, '*.h')))
                   if n not in ('bus_if.h', 'device_if.h', 'pci_if.h') and not n.startswith('opt_'))
    total = hashlib.sha256()
    for name in ['Makefile'] + names:
        with open(os.path.join(tree, name), 'rb') as handle:
            content = handle.read()
        total.update(b'%s\0%d\0' % (name.encode('utf-8'), len(content)))
        total.update(content)
    return total.hexdigest()


CARRIED = [os.environ.get('NONET') == '1']
# The library read from the network: its base URL and its tag, found once a run.
FOUND = {}


def fetch(url, limit):
    request = urllib.request.Request(url, headers={'User-Agent': 'os-xgs-npu'})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise Refused('%s is larger than a file of its kind can be' % url)
    return data


def library():
    """The base URL of the newest published library and its tag ('' when given outright)."""
    if not FOUND:
        if LIBRARY:
            FOUND.update(url=LIBRARY, tag='')
        else:
            path = '/repos/' + REPO + '/releases?per_page=50'
            said = 'no answer'
            for base in ([MIRROR] if MIRROR else []) + [GITHUB_API]:
                try:
                    found = json.loads(fetch(base + path, 4 << 20).decode('utf-8'))
                except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError,
                        RecursionError) as error:
                    said = getattr(error, 'reason', error)
                    continue
                tags = sorted(r['tag_name'] for r in (found if isinstance(found, list) else [])
                              if isinstance(r, dict) and not r.get('draft') and
                              isinstance(r.get('tag_name'), str) and LIBRARY_TAG.match(r['tag_name']))
                if not tags:
                    raise Refused('no module library is published yet')
                FOUND.update(url='https://github.com/%s/releases/download/%s/' % (REPO, tags[-1]),
                             tag=tags[-1])
                break
            else:
                raise Refused('the release list could not be read: %s' % said)
    return FOUND['url'], FOUND['tag']


def read(name, limit):
    """name from the library, at most limit bytes: the carried copy, or the release."""
    if CARRIED[0]:
        path = os.path.join(LIBRARY_DIR, name)
        if not os.path.isfile(path):
            raise Refused('no carried library here (%s)' % path)
        with open(path, 'rb') as handle:
            data = handle.read(limit + 1)
    else:
        try:
            data = fetch(library()[0] + name, limit)
        except urllib.error.HTTPError as error:
            raise Refused('the library has no %s (HTTP %d)' % (name, error.code))
        except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
            raise Refused('the library could not be reached: %s' % getattr(error, 'reason', error))
    if len(data) > limit:
        raise Refused('%s is larger than a file of its kind can be' % name)
    return data


def verified(data, signature):
    """True when signature is an Ed25519 signature over data by a key in RELEASE_KEYS (OpenSSL's check,
    as update.py makes it for release.json)."""
    keys = sorted(glob.glob(os.path.join(RELEASE_KEYS, '*.pub')))
    if not keys or len(signature) != 64:
        return False
    with tempfile.TemporaryDirectory(prefix='xgs-prebuilt-') as work:
        paths = (os.path.join(work, 'list'), os.path.join(work, 'sig'))
        for path, content in zip(paths, (data, signature)):
            with open(path, 'wb') as handle:
                handle.write(content)
        for key in keys:
            done = subprocess.run([OPENSSL, 'pkeyutl', '-verify', '-pubin', '-inkey', key, '-rawin',
                                   '-in', paths[0], '-sigfile', paths[1]],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            if done.returncode == 0:
                return True
    return False


def entry_for(kernel, wanted):
    data = read(LIST, LIST_MAX)
    if not verified(data, read(LIST + '.sig', 64)):
        raise Refused('the signature of %s does not verify with a release key of this appliance' % LIST)
    try:
        found = json.loads(data.decode('utf-8'))
    except (ValueError, RecursionError):
        raise Refused('%s is not a list this script can read' % LIST)
    kernels = found.get('kernels') if isinstance(found, dict) else None
    if not isinstance(kernels, list) or found.get('repository') != REPO:
        raise Refused('%s is not the module library of %s' % (LIST, REPO))
    tag = found.get('tag')
    if not isinstance(tag, str) or not LIBRARY_TAG.match(tag) or (
            not CARRIED[0] and library()[1] and tag != library()[1]):
        raise Refused('%s does not name the library it was signed for' % LIST)
    # A kernel can have more than one entry - modules of one release's driver sources each; the one
    # built from the sources installed here, and of those the one with the most modules.
    best, seen = None, False
    for entry in kernels:
        if isinstance(entry, dict) and entry.get('kernel') == kernel:
            seen = True
            if not (isinstance(entry.get('archive'), str) and ARCHIVE_NAME.match(entry['archive']) and
                    isinstance(entry.get('sha256'), str) and SHA256.match(entry['sha256']) and
                    isinstance(entry.get('size'), int) and 0 < entry['size'] <= ARCHIVE_MAX and
                    isinstance(entry.get('sources'), dict)):
                raise Refused('the library\'s entry for this kernel is malformed')
            count = sum(1 for n in NAMES if wanted.get(n) and entry['sources'].get(n) == wanted[n])
            if count and (best is None or count > best[0]):
                best = (count, entry)
    if best:
        return best[1]
    if seen:
        raise Absent("the library's modules for this kernel are built from other driver sources "
                     'than the ones installed here', tag)
    raise Absent('the library has no modules for this kernel yet', tag)


def unpack(entry, kernel, wanted):
    data = read(entry['archive'], ARCHIVE_MAX)
    if len(data) != entry['size'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
        raise Refused('%s is not the archive the signed list names' % entry['archive'])
    allowed = set(NAMES) | set(n + '.kernel' for n in NAMES)
    got = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for member in archive.getmembers():
            name = member.name[2:] if member.name.startswith('./') else member.name
            if member.isdir() and name in ('', '.'):
                continue
            if not member.isfile() or name not in allowed:
                raise Refused('%s holds %s, which a module set does not' % (entry['archive'], member.name))
            got[name] = archive.extractfile(member).read()
    modules = [n for n in NAMES if n in got and n in wanted and wanted[n] and
               entry['sources'].get(n) == wanted[n]]
    if not modules:
        raise Refused("the library's modules for this kernel are built from other driver sources "
                      'than the ones installed here')
    for name in modules:
        stamp = got.get(name + '.kernel', b'').decode('utf-8', 'replace').rstrip('\n')
        if stamp != kernel:
            raise Refused('%s in %s is stamped for another kernel' % (name, entry['archive']))
    return modules, got


def write(where, modules, got):
    if os.path.isdir(where):
        shutil.rmtree(where)
    os.makedirs(where)
    for name in modules:
        for file in (name, name + '.kernel'):
            with open(os.path.join(where, file), 'wb') as handle:
                handle.write(got[file])


def wanted_from(pairs):
    wanted = {}
    for pair in pairs:
        name, tree = pair.split('=', 1)
        wanted[name] = digest(tree)
    return wanted


def tries():
    """The copy an image carries first, then - unless NONET=1 - the release, for a kernel newer than it
    or for a module the carried copy lacks."""
    return [True] if os.environ.get('NONET') == '1' else (
        [True, False] if os.path.isfile(os.path.join(LIBRARY_DIR, LIST)) else [False])


def has(kernel, wanted):
    """The third form: whether a signed list has a module named built for kernel from the sources
    given, read as the first form reads it and nothing downloaded beside it. 0 it has, 1 the list
    published on GitHub, read and verified, has none (LIBRARY=<its tag> said), 3 nothing can tell."""
    said, absent = 'no list was read', None
    for carried in tries():
        CARRIED[0] = carried
        try:
            entry = entry_for(kernel, wanted)
        except Absent as why:
            said = why
            if not carried:
                absent = why.tag
            continue
        except Refused as why:
            said = why
            continue
        except (OSError, subprocess.SubprocessError, http.client.HTTPException) as error:
            said = error
            continue
        print('the %s library has it: %s' % ('carried' if carried else 'published', entry['archive']))
        return 0
    print('no prebuilt modules: %s' % said)
    if absent is None:
        return 3
    print('LIBRARY=%s' % absent)
    return 1


def main(argv):
    if len(argv) == 3 and argv[1] == '--digest':
        print(digest(argv[2]))
        return 0
    if len(argv) >= 4 and argv[1] == '--has' and argv[2] and all('=' in a for a in argv[3:]):
        return has(argv[2], wanted_from(argv[3:]))
    if len(argv) < 4 or not argv[1] or not argv[2].startswith('/') or \
            not all('=' in a for a in argv[3:]):
        print('usage: fetch-prebuilt.py <kernel version line> </absolute/directory> '
              '<module>=<source tree> ...\n'
              '       fetch-prebuilt.py --has <kernel version line> <module>=<source tree> ...\n'
              '       fetch-prebuilt.py --digest <source tree>', file=sys.stderr)
        return 2
    kernel, where = argv[1], argv[2]
    wanted = wanted_from(argv[3:])
    every = set(n for n in NAMES if wanted.get(n))
    best = None
    for carried in tries():
        CARRIED[0] = carried
        try:
            found = unpack(entry_for(kernel, wanted), kernel, wanted)
        except Refused as why:
            said = why
            continue
        except (OSError, tarfile.TarError, subprocess.SubprocessError, http.client.HTTPException) as error:
            said = error
            continue
        if best is None or len(found[0]) > len(best[0]):
            best = found
        if set(best[0]) >= every:
            break
    if best is None:
        print('no prebuilt modules: %s' % said)
        return 1
    modules = best[0]
    write(where, *best)
    print('verified: %s' % ' '.join(modules))
    print('PREBUILT=%s' % where)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
