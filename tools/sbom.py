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
"""The software bill of materials of a release and of a module library (SPDX 2.3, JSON), and its check.

    sbom.py release --ref <commit> [--tag v<version>] [--library modules.json --library-sig modules.json.sig
                    --library-tag modules-<time>] --out <file>
    sbom.py modules --library modules.json --built <dir> --out <file>
    sbom.py check <file> [--ref <commit>] [--archive os-xgs-npu-v<version>.tar.gz] [--built <dir>]

release describes what a release holds, read from `git archive <commit>` - the tree the signing repository
archives for the release, with .gitattributes' export-ignore and export-subst applied - and not from the
checkout. It lists every file of that archive, with its SHA-1 and SHA-256 and the licence identifier and
copyright line its header carries; the plugin, the files install/install.sh copies from src/ to
/usr/local; each kernel module, with the driver sources it is built from and their digest - the digest
the module library records for every archive and fetch-prebuilt.py checks on the appliance; every compiled
file the archive carries (the switch tool, contrib/mvsw/mvsw), with the source of the same name beside it;
and what the release relies on and was last verified against, as compat.json records it: OPNsense, and
the sources of the kernel the modules were built against. Given a module library's list and its
signature, it adds each prebuilt archive of that library built from these same driver sources, with the
SHA-256 the signed list gives it. A list whose signature does not verify with a key in release-keys, that
names another library, or whose archives are of other driver sources adds none.

modules describes a module library before it is signed: each archive its list names, with its SHA-256,
every file in it, the kernel it was built for and that kernel's sources, and the release whose driver
sources it was built from.

check reads a bill back against the SPDX 2.3 rules it follows: the document's own fields; an SPDX
identifier on every element, and no two alike; every relationship between elements that exist; every file
in a package, under a name no other file of it has, and none in a package whose files were not analysed;
SHA-1 and SHA-256 on every file; every LicenseRef- declared; and each package's verification code computed
again from its files' SHA-1 (SPDX 2.3, clause 7.9). Given a commit (--ref), the release's archive
(--archive) or a library's archives (--built), it also reads every file and archive the bill names against
the bytes, both ways, and every file as one of the package the bill describes. Exit 0 when everything
holds, 1 with each problem otherwise.

The bill is made with nothing but Python's standard library, so the release workflow installs nothing to
make it.
"""
import argparse
import datetime
import hashlib
import importlib.util
import io
import json
import os
import posixpath
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# The module library's own bookkeeping, and through it fetch-prebuilt.py: the driver list, the source digest
# and the signature check are theirs, so the bill cannot disagree with the library or with the appliance.
_spec = importlib.util.spec_from_file_location('kernel_modules', os.path.join(HERE, 'kernel-modules.py'))
kernel_modules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kernel_modules)
fetch_prebuilt = kernel_modules.fetch_prebuilt

REPO = kernel_modules.REPO
NAME = REPO.split('/')[1]
HOME = 'https://github.com/' + REPO
CREATORS = ['Tool: %s-sbom-1' % NAME, 'Organization: %s' % NAME]
# install.sh's copy_driver and fetch-prebuilt.py's digest leave these out: generated, never sources
GENERATED = ('bus_if.h', 'device_if.h', 'pci_if.h')

# SPDX 2.3's vocabularies, as far as the bills use and check them
ID = re.compile(r'SPDXRef-[A-Za-z0-9.-]+\Z')
CREATED = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z')
CREATOR = re.compile(r'(?:Tool|Organization|Person): \S.*\Z')
ACTOR = re.compile(r'(?:(?:Person|Organization): \S.*|NOASSERTION)\Z')
LOCATION = re.compile(r'(?:NONE|NOASSERTION|(?:git\+)?https://\S+)\Z')
LICENCE_ATOM = re.compile(r'(?:LicenseRef-[A-Za-z0-9.-]+|[A-Za-z0-9][A-Za-z0-9.+-]*|NONE|NOASSERTION)\Z')
LENGTHS = {'SHA1': 40, 'SHA224': 56, 'SHA256': 64, 'SHA384': 96, 'SHA512': 128, 'MD5': 32}
PURPOSES = {'APPLICATION', 'FRAMEWORK', 'LIBRARY', 'CONTAINER', 'OPERATING-SYSTEM', 'DEVICE', 'FIRMWARE',
            'SOURCE', 'ARCHIVE', 'FILE', 'INSTALL', 'OTHER'}
FILE_TYPES = {'SOURCE', 'BINARY', 'ARCHIVE', 'APPLICATION', 'AUDIO', 'IMAGE', 'TEXT', 'VIDEO',
              'DOCUMENTATION', 'SPDX', 'OTHER'}
REF_CATEGORIES = {'SECURITY', 'PACKAGE-MANAGER', 'PACKAGE_MANAGER', 'PERSISTENT-ID', 'PERSISTENT_ID', 'OTHER'}
RELATIONSHIPS = {
    'DESCRIBES', 'DESCRIBED_BY', 'CONTAINS', 'CONTAINED_BY', 'DEPENDS_ON', 'DEPENDENCY_OF',
    'DEPENDENCY_MANIFEST_OF', 'BUILD_DEPENDENCY_OF', 'DEV_DEPENDENCY_OF', 'OPTIONAL_DEPENDENCY_OF',
    'PROVIDED_DEPENDENCY_OF', 'TEST_DEPENDENCY_OF', 'RUNTIME_DEPENDENCY_OF', 'EXAMPLE_OF', 'GENERATES',
    'GENERATED_FROM', 'ANCESTOR_OF', 'DESCENDANT_OF', 'VARIANT_OF', 'DISTRIBUTION_ARTIFACT', 'PATCH_FOR',
    'PATCH_APPLIED', 'COPY_OF', 'FILE_ADDED', 'FILE_DELETED', 'FILE_MODIFIED', 'EXPANDED_FROM_ARCHIVE',
    'DYNAMIC_LINK', 'STATIC_LINK', 'DATA_FILE_OF', 'TEST_CASE_OF', 'BUILD_TOOL_OF', 'DEV_TOOL_OF', 'TEST_OF',
    'TEST_TOOL_OF', 'DOCUMENTATION_OF', 'OPTIONAL_COMPONENT_OF', 'METAFILE_OF', 'PACKAGE_OF', 'AMENDS',
    'PREREQUISITE_FOR', 'HAS_PREREQUISITE', 'REQUIREMENT_DESCRIPTION_FOR', 'SPECIFICATION_FOR', 'OTHER'}

SPDX_LINE = re.compile(rb'SPDX-License-Identifier:[ \t]*([^\r\n]*)')
COPYRIGHT_LINE = re.compile(rb'Copyright \([cC]\)[ \t]*([^\r\n]*)')
CLOSERS = re.compile(r'\s*(?:\*/|--!?>|#\}|\?>).*\Z')
SOURCE_SUFFIX = ('.c', '.h', '.py', '.sh', '.php', '.inc', '.js', '.volt', '.patch')
IMAGE_SUFFIX = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico')
ARCHIVE_SUFFIX = ('.tar.gz', '.tgz', '.txz', '.tar.xz', '.zip', '.gz')
ELF_MACHINES = {3: 'x86', 40: 'ARM', 62: 'x86-64', 183: 'AArch64', 243: 'RISC-V'}
ELF_TYPES = {1: 'relocatable', 2: 'executable', 3: 'shared object'}


def environment():
    """The environment without a GIT_DIR or GIT_WORK_TREE of the caller's, which git -C does not override."""
    return {k: v for k, v in os.environ.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE')}


def git(repo, *args):
    return subprocess.run(['git', '-C', repo] + list(args), capture_output=True, check=True,
                          env=environment()).stdout


def members(handle, mode='r:', strip=0):
    """{path: bytes} of every file of a tar archive, its first strip components taken away."""
    found = {}
    with tarfile.open(fileobj=handle, mode=mode) as archive:
        for member in archive:
            name = member.name
            while name.startswith('./'):
                name = name[2:]
            if strip:
                parts = name.split('/', strip)
                name = parts[strip] if len(parts) > strip else ''
            if member.isdir() or not name:
                continue
            if not member.isfile():
                raise SystemExit('%s is not a regular file (tar type %r): a bill of files cannot record it'
                                 % (member.name, member.type))
            found[name] = archive.extractfile(member).read()
    return found


def tree_of(repo, commit):
    """What `git archive <commit>` holds: the release's archive, without its directory prefix."""
    return members(io.BytesIO(git(repo, 'archive', '--format=tar', commit)))


def show(repo, commit, path):
    """A file of the commit that the archive may leave out (compat.json is export-ignore), or None."""
    try:
        return git(repo, 'show', '%s:%s' % (commit, path))
    except subprocess.CalledProcessError:
        return None


def safe(text):
    return re.sub(r'[^A-Za-z0-9.-]+', '-', text).strip('-') or 'x'


def file_id(key):
    return 'SPDXRef-File-' + hashlib.sha1(key.encode('utf-8')).hexdigest()[:20]


def binary(data):
    return b'\0' in data[:8192]


def licences_in(data):
    """The licences the file's SPDX line names, one identifier each."""
    if binary(data):
        return []
    found = SPDX_LINE.search(data[:4096])
    if not found:
        return []
    words = CLOSERS.sub('', found.group(1).decode('utf-8', 'replace')).replace('(', ' ').replace(')', ' ').split()
    atoms, skip = [], False
    for word in words:
        if skip:
            skip = False
        elif word == 'WITH':
            skip = True
        elif word not in ('AND', 'OR') and LICENCE_ATOM.match(word) and word not in atoms:
            atoms.append(word)
    return atoms


def copyright_in(data):
    """Every copyright line of the file's header, one a line: a file adapted from another project carries
    that project's line beside this one's (contrib/fchemmc/fchemmc.c, from FreeBSD's sdhci_pci.c)."""
    if binary(data):
        return ''
    lines = []
    for found in COPYRIGHT_LINE.finditer(data[:4096]):
        # a line a script writes out stands in its quotes (tools/selfcheck/generate.py): the quotes go
        line = ('Copyright (c) ' + CLOSERS.sub('', found.group(1).decode('utf-8', 'replace'))).strip()
        line = line.rstrip('\'",;').rstrip()
        if line not in lines:
            lines.append(line)
    return '\n'.join(lines)


def copyrights(elements):
    """The copyright lines of all the files, each once, in the order the files first give them."""
    lines = []
    for element in elements:
        for line in element['copyrightText'].split('\n'):
            if line != 'NOASSERTION' and line not in lines:
                lines.append(line)
    return '\n'.join(lines) or 'NOASSERTION'


def file_type(path, data):
    low = path.lower()
    if data[:4] == b'\x7fELF' or binary(data):
        return 'BINARY'
    if low.endswith(IMAGE_SUFFIX):
        return 'IMAGE'
    if low.endswith(ARCHIVE_SUFFIX):
        return 'ARCHIVE'
    if low.endswith('.md'):
        return 'DOCUMENTATION'
    if low.endswith(SOURCE_SUFFIX) or posixpath.basename(path) == 'Makefile' or data.startswith(b'#!'):
        return 'SOURCE'
    return 'TEXT'


def elf(data):
    """What an ELF file is, as file(1) would begin to say it: its class, its type and its machine."""
    order = 'little' if data[5:6] == b'\x01' else 'big'
    kind = int.from_bytes(data[16:18], order)
    machine = int.from_bytes(data[18:20], order)
    return 'ELF %s %s, %s' % ({1: '32-bit', 2: '64-bit'}.get(data[4], 'of unknown class'),
                              ELF_TYPES.get(kind, 'type %d' % kind),
                              ELF_MACHINES.get(machine, 'machine %d' % machine)), kind


def file_element(path, data, key=None):
    return {
        'SPDXID': file_id(key or path),
        'fileName': './' + path,
        'checksums': [{'algorithm': 'SHA1', 'checksumValue': hashlib.sha1(data).hexdigest()},
                      {'algorithm': 'SHA256', 'checksumValue': hashlib.sha256(data).hexdigest()}],
        'fileTypes': [file_type(path, data)],
        'licenseConcluded': 'NOASSERTION',
        'licenseInfoInFiles': licences_in(data) or ['NOASSERTION'],
        'copyrightText': copyright_in(data) or 'NOASSERTION',
    }


def verification_code(sha1s):
    """SPDX 2.3, clause 7.9: the SHA-1 of the files' SHA-1 values, sorted and joined."""
    return hashlib.sha1(''.join(sorted(sha1s)).encode('ascii')).hexdigest()


def sha1_of(element):
    return next((c['checksumValue'] for c in element.get('checksums', []) if c.get('algorithm') == 'SHA1'), '')


def with_files(package, elements):
    """A package whose files were analysed: its files, its verification code, the licences they name."""
    atoms = sorted(set(a for e in elements for a in e['licenseInfoInFiles']) - {'NOASSERTION', 'NONE'})
    package.setdefault('copyrightText', copyrights(elements))
    package.update({
        'filesAnalyzed': True,
        'packageVerificationCode': {'packageVerificationCodeValue': verification_code(sha1_of(e) for e in elements)},
        'hasFiles': [e['SPDXID'] for e in elements],
        'licenseInfoFromFiles': atoms or ['NOASSERTION'],
        'licenseConcluded': ' AND '.join(atoms) if atoms else 'NOASSERTION',
    })
    return package


def relationship(a, kind, b):
    return {'spdxElementId': a, 'relationshipType': kind, 'relatedSpdxElement': b}


def created():
    """Now, or SOURCE_DATE_EPOCH's time when it is set, so that one input gives one bill."""
    epoch = os.environ.get('SOURCE_DATE_EPOCH')
    when = datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc) if epoch else \
        datetime.datetime.now(datetime.timezone.utc)
    return when.strftime('%Y-%m-%dT%H:%M:%SZ')


def document(name, namespace, comment, packages, files, relationships):
    return {
        'spdxVersion': 'SPDX-2.3',
        'dataLicense': 'CC0-1.0',
        'SPDXID': 'SPDXRef-DOCUMENT',
        'name': name,
        'documentNamespace': namespace,
        'creationInfo': {'created': created(), 'creators': CREATORS, 'comment': comment},
        'packages': packages,
        'files': files,
        'relationships': relationships,
    }


def holder(licence_text):
    """The supplier, from the licence's copyright line: 'Person: <name> (<email>)'."""
    found = re.search(r'Copyright \([cC]\) [0-9, -]+ (.+?)(?: <([^>]+)>)?\s*$', licence_text, re.M)
    if not found:
        return 'NOASSERTION'
    return 'Person: %s%s' % (found.group(1).strip(), ' (%s)' % found.group(2) if found.group(2) else '')


def declared(licence_text):
    """BSD-2-Clause when LICENSE is its text - the permission and exactly two conditions - and no assertion
    otherwise."""
    if 'Redistribution and use in source and binary forms' in licence_text \
            and re.search(r'^\W*2\.', licence_text, re.M) and not re.search(r'^\W*3\.', licence_text, re.M):
        return 'BSD-2-Clause'
    return 'NOASSERTION'


def driver_sources(files, tree):
    """The files of a driver tree its module is built from, as install.sh lays them down and
    fetch-prebuilt.py digests them: its Makefile, *.c and *.h, nothing generated."""
    names = []
    for path in files:
        if posixpath.dirname(path) != tree:
            continue
        base = posixpath.basename(path)
        if base == 'Makefile' or (base.endswith(('.c', '.h')) and base not in GENERATED
                                  and not base.startswith('opt_')):
            names.append(path)
    return sorted(names) if tree + '/Makefile' in names else []


def read_library(data, signature, tag, problems):
    """The library's list, as fetch-prebuilt.py takes it: signed with a key in release-keys, and naming the
    library it was read from. None, with the reason in problems, otherwise."""
    if not fetch_prebuilt.verified(data, signature):
        problems.append('its list is not signed with a key in release-keys')
        return None
    try:
        listed = json.loads(data.decode('utf-8'))
    except ValueError:
        problems.append('its list is not JSON')
        return None
    if not isinstance(listed, dict) or listed.get('repository') != REPO or listed.get('tag') != tag:
        problems.append('its list names another repository or another library than %s' % tag)
        return None
    return listed


def release_bill(args):
    repo = args.repo
    commit = git(repo, 'rev-parse', '--verify', args.ref + '^{commit}').decode().strip()
    tag = args.tag or ''
    if tag and not re.fullmatch(r'v[0-9][0-9A-Za-z.+-]{0,62}', tag):
        raise SystemExit('%s is not a release tag' % tag)
    files = tree_of(repo, commit)
    paths = sorted(files)
    licence = files.get('LICENSE', b'').decode('utf-8', 'replace')
    supplier = holder(licence)
    version = tag[1:] if tag else commit
    location = '%s/releases/download/%s/%s-%s.tar.gz' % (HOME, tag, NAME, tag) if tag \
        else 'git+%s.git@%s' % (HOME, commit)
    elements = {p: file_element(p, files[p]) for p in paths}
    packages, relationships, notes = [], [], []

    source = {
        'SPDXID': 'SPDXRef-Package-%s' % NAME,
        'name': NAME,
        'versionInfo': version,
        'supplier': supplier,
        'originator': supplier,
        'downloadLocation': location,
        'homepage': HOME,
        'sourceInfo': 'git archive of commit %s%s, .gitattributes applied' % (commit, ' (tag %s)' % tag if tag else ''),
        'primaryPackagePurpose': 'SOURCE',
        'licenseDeclared': declared(licence),
        'externalRefs': [{'referenceCategory': 'PACKAGE-MANAGER', 'referenceType': 'purl',
                          'referenceLocator': 'pkg:github/%s@%s' % (REPO, tag or commit)}],
        'comment': 'Every file of the archive, with its digests. The archive itself is made by the signing '
                   'repository from the tag (git archive --format=tar.gz --prefix=%s-<tag>/ <tag>), and its '
                   'SHA-256 and size are in release.json, which is signed with the release key.' % NAME,
    }
    if tag:
        source['packageFileName'] = '%s-%s.tar.gz' % (NAME, tag)
    packages.append(with_files(source, [elements[p] for p in paths]))
    relationships.append(relationship('SPDXRef-DOCUMENT', 'DESCRIBES', source['SPDXID']))

    # The plugin: install.sh copies src/<path> to /usr/local/<path>, every file of src/ (check-install-lists.py).
    plugin_files = [elements[p] for p in paths if p.startswith('src/')]
    plugin = None
    if plugin_files:
        plugin = with_files({
            'SPDXID': 'SPDXRef-Package-plugin',
            'name': '%s plugin' % NAME,
            'versionInfo': version,
            'supplier': supplier,
            'downloadLocation': location,
            'primaryPackagePurpose': 'APPLICATION',
            'licenseDeclared': declared(licence),
            'comment': 'The OPNsense plugin: the files install/install.sh copies from src/<path> to '
                       '/usr/local/<path>.',
        }, plugin_files)
        packages.append(plugin)
        relationships.append(relationship(source['SPDXID'], 'CONTAINS', plugin['SPDXID']))

    # Each kernel module, from the driver sources the library's digest is of. The digest is computed by
    # kernel-modules.py from the archive's own trees, written out for it.
    modules = {}
    with tempfile.TemporaryDirectory(prefix='sbom-') as work:
        for path in paths:
            if path.startswith('contrib/'):
                target = os.path.join(work, *path.split('/'))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, 'wb') as handle:
                    handle.write(files[path])
        digests = kernel_modules.digests(work)
    for name, tree in sorted(kernel_modules.DRIVERS.items()):
        sources = driver_sources(paths, tree)
        if not sources or not digests.get(name):
            continue
        atoms = sorted(set(a for p in sources for a in elements[p]['licenseInfoInFiles']) - {'NOASSERTION'})
        module = {
            'SPDXID': 'SPDXRef-Package-module-%s' % safe(name[:-len('.ko')]),
            'name': name,
            'versionInfo': version,
            'supplier': supplier,
            'downloadLocation': 'NOASSERTION',
            'primaryPackagePurpose': 'OTHER',
            'description': 'FreeBSD kernel module, built for one kernel and stamped with its version line',
            'filesAnalyzed': False,
            'licenseConcluded': ' AND '.join(atoms) if atoms else 'NOASSERTION',
            'licenseDeclared': declared(licence),
            'copyrightText': copyrights([elements[p] for p in sources]),
            'sourceInfo': 'built from %s/ of this archive - its Makefile, *.c and *.h, digest %s - against the '
                          'sources of the kernel it is for: on the appliance by install/kernel-follow.sh, or for '
                          'the module library by kernel-modules.yml, which records that digest for each archive; '
                          'fetch-prebuilt.py takes a module from the library only when it matches the sources '
                          'installed' % (tree, digests[name]),
        }
        modules[name] = module
        packages.append(module)
        relationships.extend(relationship(module['SPDXID'], 'GENERATED_FROM', elements[p]['SPDXID']) for p in sources)

    # Every compiled file the archive carries, with the source of the same name beside it.
    for path in paths:
        data = files[path]
        if data[:4] != b'\x7fELF':
            continue
        what, kind = elf(data)
        stem = posixpath.splitext(path)[0]
        origin = next((stem + s for s in ('.c', '.cc', '.cpp', '.S', '.s') if stem + s in files), '')
        compiled = with_files({
            'SPDXID': 'SPDXRef-Package-compiled-%s' % safe(path),
            'name': posixpath.basename(path),
            'versionInfo': version,
            'packageFileName': path,
            'supplier': supplier,
            'downloadLocation': location,
            'primaryPackagePurpose': 'APPLICATION' if kind in (2, 3) else 'OTHER',
            'description': what,
            'checksums': elements[path]['checksums'],
            'licenseDeclared': declared(licence),
            'copyrightText': copyrights([elements[origin]]) if origin else 'NOASSERTION',
            'sourceInfo': ('compiled from %s, beside it in this archive' % origin) if origin
            else 'no source of the same name beside it in this archive',
        }, [elements[path]])
        if origin:
            compiled['licenseConcluded'] = ' AND '.join(
                a for a in elements[origin]['licenseInfoInFiles'] if a != 'NOASSERTION') or 'NOASSERTION'
            relationships.append(relationship(elements[path]['SPDXID'], 'GENERATED_FROM', elements[origin]['SPDXID']))
        packages.append(compiled)
        relationships.append(relationship(source['SPDXID'], 'CONTAINS', compiled['SPDXID']))

    # What the release relies on and was last verified against: compat.json, which the archive leaves out.
    compat = {}
    raw = show(repo, commit, 'compat.json')
    if raw:
        try:
            compat = json.loads(raw.decode('utf-8'))
        except ValueError:
            notes.append('compat.json is not JSON: OPNsense and the kernel sources are not named')
    release = compat.get('upstream_release') or compat.get('opnsense')
    if isinstance(release, str) and re.fullmatch(r'[0-9][0-9A-Za-z._-]{0,40}', release):
        opnsense = {
            'SPDXID': 'SPDXRef-Package-opnsense',
            'name': 'OPNsense',
            'versionInfo': release,
            'downloadLocation': 'git+https://github.com/opnsense/core.git@%s' % release,
            'homepage': 'https://opnsense.org',
            'primaryPackagePurpose': 'OPERATING-SYSTEM',
            'filesAnalyzed': False,
            'licenseConcluded': 'NOASSERTION',
            'licenseDeclared': 'NOASSERTION',
            'copyrightText': 'NOASSERTION',
            'externalRefs': [{'referenceCategory': 'PACKAGE-MANAGER', 'referenceType': 'purl',
                              'referenceLocator': 'pkg:github/opnsense/core@%s' % release}],
            'comment': 'The OPNsense release the plugin and the drivers were last verified against '
                       '(compat.json). What the plugin relies on in it - files, classes, configd actions, '
                       'hooks - is listed in contract.json.',
        }
        packages.append(opnsense)
        if plugin:
            relationships.append(relationship(plugin['SPDXID'], 'DEPENDS_ON', opnsense['SPDXID']))
    line = compat.get('kern_version')
    commit_of = kernel_modules.commit_of(line) if isinstance(line, str) else ''
    if commit_of and re.fullmatch(r'[0-9a-f]{7,40}', commit_of) and modules:
        kernel = {
            'SPDXID': 'SPDXRef-Package-kernel-sources',
            'name': 'OPNsense kernel sources (opnsense/src)',
            'versionInfo': line,
            'downloadLocation': 'git+https://github.com/opnsense/src.git@%s' % commit_of,
            'homepage': 'https://github.com/opnsense/src',
            'primaryPackagePurpose': 'SOURCE',
            'filesAnalyzed': False,
            'licenseConcluded': 'NOASSERTION',
            'licenseDeclared': 'NOASSERTION',
            'copyrightText': 'NOASSERTION',
            'comment': "The sources of the kernel the release was last verified on (compat.json): each module "
                       "is built against its own kernel's sys/, and a module for another kernel of the support "
                       "window against that kernel's.",
        }
        packages.append(kernel)
        relationships.extend(relationship(kernel['SPDXID'], 'BUILD_DEPENDENCY_OF', m['SPDXID'])
                             for m in modules.values())

    # The prebuilt modules of these same driver sources, in the module library given.
    if args.library:
        why = []
        with open(args.library, 'rb') as handle:
            data = handle.read()
        signature = b''
        if args.library_sig and os.path.isfile(args.library_sig):
            with open(args.library_sig, 'rb') as handle:
                signature = handle.read()
        listed = read_library(data, signature, args.library_tag or '', why)
        taken = 0
        for entry in (listed or {}).get('kernels', []):
            if not isinstance(entry, dict) or entry.get('sources') != digests:
                continue
            archive, sha, line = entry.get('archive'), entry.get('sha256'), entry.get('kernel')
            if not (isinstance(archive, str) and fetch_prebuilt.ARCHIVE_NAME.match(archive)
                    and isinstance(sha, str) and fetch_prebuilt.SHA256.match(sha) and isinstance(line, str)
                    and re.fullmatch(r'[\t\x20-\x7e]{1,200}', line)):
                continue
            built = {
                'SPDXID': 'SPDXRef-Package-library-%s' % safe(archive[:-len('.tar.gz')]),
                'name': archive,
                'versionInfo': line,
                'packageFileName': archive,
                'supplier': supplier,
                'downloadLocation': '%s/releases/download/%s/%s' % (HOME, args.library_tag, archive),
                'primaryPackagePurpose': 'ARCHIVE',
                'filesAnalyzed': False,
                'checksums': [{'algorithm': 'SHA256', 'checksumValue': sha}],
                'licenseConcluded': 'NOASSERTION',
                'licenseDeclared': declared(licence),
                'copyrightText': copyrights([elements[p] for n in sorted(entry['sources']) if n in modules
                                             for p in driver_sources(paths, kernel_modules.DRIVERS[n])]),
                'comment': 'The prebuilt modules for this kernel in the module library %s, each with its stamp; '
                           "its SHA-256 as the library's signed list (modules.json) gives it, and that list "
                           "records these driver sources' digests for it." % args.library_tag,
            }
            packages.append(built)
            relationships.extend(relationship(built['SPDXID'], 'CONTAINS', modules[n]['SPDXID'])
                                 for n in sorted(entry['sources']) if n in modules)
            taken += 1
        if listed is None:
            notes.append('The module library %s was not read: %s.' % (args.library_tag, '; '.join(why)))
        elif taken:
            notes.append('The module library %s holds %d prebuilt archive(s) of these driver sources.'
                         % (args.library_tag, taken))
        else:
            notes.append('The module library %s holds no archive of these driver sources: they are built once '
                         'the release is published, into the next library.' % args.library_tag)
    else:
        notes.append('No module library was read: the modules are named with their sources, and no prebuilt '
                     'archive.')

    ident = tag or commit[:12]
    return document('%s-%s' % (NAME, ident), '%s/spdx/%s-%s-%s' % (HOME, NAME, ident, commit),
                    ' '.join(notes), packages, [elements[p] for p in paths], relationships)


def library_bill(args):
    with open(args.library, encoding='utf-8') as handle:
        listed = json.load(handle)
    tag, release = listed.get('tag', ''), listed.get('release', '')
    if not fetch_prebuilt.LIBRARY_TAG.match(tag) or not re.fullmatch(r'v[0-9][0-9A-Za-z.+-]{0,62}', release):
        raise SystemExit('the list names no library tag and no release: %r, %r' % (tag, release))
    packages, files, relationships = [], [], []
    drivers, kernels = {}, {}
    for entry in sorted(listed.get('kernels', []), key=lambda e: e.get('archive', '')):
        archive = entry.get('archive', '')
        if not fetch_prebuilt.ARCHIVE_NAME.match(archive):
            raise SystemExit('the list names an archive of no form this reads: %r' % archive)
        with open(os.path.join(args.built, archive), 'rb') as handle:
            data = handle.read()
        if hashlib.sha256(data).hexdigest() != entry.get('sha256') or len(data) != entry.get('size'):
            raise SystemExit('%s is not the archive the list names' % archive)
        inside = members(io.BytesIO(data), 'r:gz')
        elements = [file_element(p, inside[p], '%s/%s' % (archive, p)) for p in sorted(inside)]
        built = with_files({
            'SPDXID': 'SPDXRef-Package-library-%s' % safe(archive[:-len('.tar.gz')]),
            'name': archive,
            'versionInfo': entry.get('kernel', ''),
            'packageFileName': archive,
            'downloadLocation': '%s/releases/download/%s/%s' % (HOME, tag, archive),
            'primaryPackagePurpose': 'ARCHIVE',
            'checksums': [{'algorithm': 'SHA256', 'checksumValue': entry['sha256']}],
            'licenseDeclared': 'NOASSERTION',
            'copyrightText': 'NOASSERTION',
            'comment': 'The modules built for this kernel from the driver sources of %s, each with its stamp '
                       '(<module>.kernel).' % release,
        }, elements)
        built['licenseConcluded'] = 'NOASSERTION'
        packages.append(built)
        files.extend(elements)
        relationships.append(relationship('SPDXRef-DOCUMENT', 'DESCRIBES', built['SPDXID']))
        for element in elements:
            name = element['fileName'][2:]
            digest = (entry.get('sources') or {}).get(name)
            if not digest:
                continue
            if name not in drivers:
                drivers[name] = {
                    'SPDXID': 'SPDXRef-Package-sources-%s' % safe(name[:-len('.ko')]),
                    'name': '%s sources' % name[:-len('.ko')],
                    'versionInfo': release[1:],
                    'downloadLocation': 'git+%s.git@%s' % (HOME, release),
                    'primaryPackagePurpose': 'SOURCE',
                    'filesAnalyzed': False,
                    'licenseConcluded': 'NOASSERTION',
                    'licenseDeclared': 'NOASSERTION',
                    'copyrightText': 'NOASSERTION',
                    'sourceInfo': '%s/ of %s: its Makefile, *.c and *.h, digest %s' % (
                        kernel_modules.DRIVERS.get(name, 'contrib'), release, digest),
                }
            relationships.append(relationship(element['SPDXID'], 'GENERATED_FROM', drivers[name]['SPDXID']))
        commit = kernel_modules.commit_of(entry.get('kernel', ''))
        if re.fullmatch(r'[0-9a-f]{7,40}', commit):
            if commit not in kernels:
                kernels[commit] = {
                    'SPDXID': 'SPDXRef-Package-kernel-sources-%s' % commit,
                    'name': 'OPNsense kernel sources (opnsense/src)',
                    'versionInfo': entry.get('kernel', ''),
                    'downloadLocation': 'git+https://github.com/opnsense/src.git@%s' % commit,
                    'primaryPackagePurpose': 'SOURCE',
                    'filesAnalyzed': False,
                    'licenseConcluded': 'NOASSERTION',
                    'licenseDeclared': 'NOASSERTION',
                    'copyrightText': 'NOASSERTION',
                }
            relationships.append(relationship(kernels[commit]['SPDXID'], 'BUILD_DEPENDENCY_OF', built['SPDXID']))
    packages.extend(drivers[n] for n in sorted(drivers))
    packages.extend(kernels[c] for c in sorted(kernels))
    return document('%s-%s' % (NAME, tag), '%s/spdx/%s' % (HOME, tag),
                    'The module library %s, built from the driver sources of %s.' % (tag, release),
                    packages, files, relationships)


def validate(doc):
    """Every rule of SPDX 2.3 the bills rely on, each broken one said once."""
    problems = []

    def need(ok, text):
        if not ok:
            problems.append(text)

    if not isinstance(doc, dict):
        return ['the bill is not a JSON object']
    need(doc.get('spdxVersion') == 'SPDX-2.3', 'spdxVersion is not SPDX-2.3')
    need(doc.get('dataLicense') == 'CC0-1.0', 'dataLicense is not CC0-1.0')
    need(doc.get('SPDXID') == 'SPDXRef-DOCUMENT', 'the document is not SPDXRef-DOCUMENT')
    need(isinstance(doc.get('name'), str) and doc['name'], 'the document has no name')
    namespace = doc.get('documentNamespace')
    need(isinstance(namespace, str) and re.fullmatch(r'https?://[^\s#]+', namespace or ''),
         'documentNamespace is not a URI without a #')
    info = doc.get('creationInfo') if isinstance(doc.get('creationInfo'), dict) else {}
    need(isinstance(info.get('created'), str) and CREATED.match(info.get('created', '')),
         'creationInfo.created is not YYYY-MM-DDThh:mm:ssZ')
    creators = info.get('creators')
    need(isinstance(creators, list) and creators and all(isinstance(c, str) and CREATOR.match(c) for c in creators),
         'creationInfo.creators is not a list of Tool:, Organization: or Person: lines')

    packages = doc.get('packages') if isinstance(doc.get('packages'), list) else []
    files = doc.get('files') if isinstance(doc.get('files'), list) else []
    relationships = doc.get('relationships') if isinstance(doc.get('relationships'), list) else []
    need(packages, 'the bill has no package')
    ids = {'SPDXRef-DOCUMENT': doc}
    for element in packages + files:
        spdxid = element.get('SPDXID') if isinstance(element, dict) else None
        if not isinstance(spdxid, str) or not ID.match(spdxid):
            problems.append('an element has no SPDXID of the form SPDXRef-[A-Za-z0-9.-]+: %r' % (spdxid,))
            continue
        need(spdxid not in ids, 'two elements are %s' % spdxid)
        ids[spdxid] = element
    by_id = {f.get('SPDXID'): f for f in files if isinstance(f, dict)}

    def checksums(where, values, needed):
        algorithms = set()
        for c in values if isinstance(values, list) else []:
            algorithm, value = c.get('algorithm'), c.get('checksumValue')
            length = LENGTHS.get(algorithm)
            need(length and isinstance(value, str) and re.fullmatch('[0-9a-f]{%d}' % length, value or ''),
                 '%s: checksum %s is not %s hex digits' % (where, algorithm, length))
            algorithms.add(algorithm)
        for algorithm in needed:
            need(algorithm in algorithms, '%s has no %s' % (where, algorithm))

    def licence(where, field, value, many=False):
        values = value if many else [value]
        if many and not isinstance(value, list):
            values = [None]
        for v in values:
            atoms = [a for a in re.split(r'\s+(?:AND|OR|WITH)\s+', (v or '').replace('(', ' ').replace(')', ' ').strip())]
            need(isinstance(v, str) and v and all(LICENCE_ATOM.match(a) for a in atoms),
                 '%s: %s is not a licence expression: %r' % (where, field, v))

    contained = {}
    for r in relationships:
        if isinstance(r, dict) and r.get('relationshipType') == 'CONTAINS':
            contained.setdefault(r.get('spdxElementId'), set()).add(r.get('relatedSpdxElement'))
    held = set()
    for p in packages:
        if not isinstance(p, dict):
            continue
        where = 'package %s' % p.get('SPDXID')
        need(isinstance(p.get('name'), str) and p['name'], '%s has no name' % where)
        need(isinstance(p.get('downloadLocation'), str) and LOCATION.match(p.get('downloadLocation', '')),
             '%s: downloadLocation is not NONE, NOASSERTION or a URL' % where)
        need('versionInfo' not in p or (isinstance(p['versionInfo'], str) and p['versionInfo']),
             '%s: versionInfo is empty' % where)
        for field in ('supplier', 'originator'):
            need(field not in p or (isinstance(p[field], str) and ACTOR.match(p[field])),
                 '%s: %s is not Person:, Organization: or NOASSERTION' % (where, field))
        need('primaryPackagePurpose' not in p or p['primaryPackagePurpose'] in PURPOSES,
             '%s: primaryPackagePurpose %r is not one of SPDX 2.3\'s' % (where, p.get('primaryPackagePurpose')))
        for field in ('licenseConcluded', 'licenseDeclared'):
            if field in p:
                licence(where, field, p[field])
        if 'licenseInfoFromFiles' in p:
            licence(where, 'licenseInfoFromFiles', p['licenseInfoFromFiles'], many=True)
        need('copyrightText' not in p or isinstance(p['copyrightText'], str), '%s: copyrightText is not text' % where)
        if 'checksums' in p:
            checksums(where, p['checksums'], ())
        for ref in p.get('externalRefs', []) if isinstance(p.get('externalRefs', []), list) else [None]:
            need(isinstance(ref, dict) and ref.get('referenceCategory') in REF_CATEGORIES
                 and isinstance(ref.get('referenceType'), str) and isinstance(ref.get('referenceLocator'), str)
                 and (ref.get('referenceType') != 'purl'
                      or re.fullmatch(r'pkg:[a-z][a-z0-9.+-]*/\S+', ref.get('referenceLocator', ''))),
                 '%s: an external reference is not one SPDX 2.3 knows: %r' % (where, ref))
        analysed = p.get('filesAnalyzed', True)
        need(isinstance(analysed, bool), '%s: filesAnalyzed is not true or false' % where)
        mine = list(p.get('hasFiles', [])) + sorted(x for x in contained.get(p.get('SPDXID'), ()) if x in by_id)
        if analysed:
            code = (p.get('packageVerificationCode') or {}).get('packageVerificationCodeValue')
            need(isinstance(code, str) and re.fullmatch('[0-9a-f]{40}', code or ''),
                 '%s: its files were analysed and it has no packageVerificationCode' % where)
            need(mine, '%s: its files were analysed and it holds none' % where)
            excluded = set((p.get('packageVerificationCode') or {}).get('packageVerificationCodeExcludedFiles', []))
            sha1s = [sha1_of(by_id[i]) for i in dict.fromkeys(mine) if i in by_id
                     and by_id[i].get('fileName') not in excluded]
            if mine and isinstance(code, str):
                need(code == verification_code(sha1s),
                     '%s: packageVerificationCode is not the one its files give, %s' % (where, verification_code(sha1s)))
        else:
            need(not mine, '%s: its files were not analysed, and it holds files' % where)
        for i in p.get('hasFiles', []):
            need(i in by_id, '%s: hasFiles names %s, which is no file of the bill' % (where, i))
        held.update(mine)

    for f in files:
        if not isinstance(f, dict):
            continue
        where = 'file %s' % f.get('fileName')
        need(isinstance(f.get('fileName'), str) and f['fileName'].startswith('./'),
             '%s: fileName does not start with ./' % where)
        checksums(where, f.get('checksums'), ('SHA1', 'SHA256'))
        for t in f.get('fileTypes', []):
            need(t in FILE_TYPES, '%s: file type %r is not one of SPDX 2.3\'s' % (where, t))
        if 'licenseConcluded' in f:
            licence(where, 'licenseConcluded', f['licenseConcluded'])
        if 'licenseInfoInFiles' in f:
            licence(where, 'licenseInfoInFiles', f['licenseInfoInFiles'], many=True)
        need(f.get('SPDXID') in held, '%s is in no package' % where)
    # one name, one file, in each package (a module library's archives each hold an octep.ko of their own)
    for p in packages:
        if not isinstance(p, dict):
            continue
        names = {}
        for i in dict.fromkeys(list(p.get('hasFiles', [])) + sorted(x for x in contained.get(p.get('SPDXID'), ())
                                                                     if x in by_id)):
            if i in by_id:
                names.setdefault(by_id[i].get('fileName'), []).append(i)
        for name, given in sorted(names.items(), key=lambda item: str(item[0])):
            need(len(given) == 1, 'package %s holds %s %d times: %s'
                 % (p.get('SPDXID'), name, len(given), ', '.join(map(str, given))))

    # A LicenseRef- is no licence of SPDX's list: the document declares it, or no reader knows it.
    known = set(e.get('licenseId') for e in doc.get('hasExtractedLicensingInfos', []) if isinstance(e, dict))
    for element in packages + files:
        if not isinstance(element, dict):
            continue
        for field in ('licenseConcluded', 'licenseDeclared', 'licenseInfoFromFiles', 'licenseInfoInFiles'):
            value = element.get(field)
            for text in value if isinstance(value, list) else [value]:
                for ref in re.findall(r'LicenseRef-[A-Za-z0-9.-]+', text if isinstance(text, str) else ''):
                    need(ref in known, '%s: %s names %s, which hasExtractedLicensingInfos does not declare'
                         % (element.get('SPDXID'), field, ref))

    describes = 0
    for r in relationships:
        if not isinstance(r, dict):
            problems.append('a relationship is not an object')
            continue
        a, kind, b = r.get('spdxElementId'), r.get('relationshipType'), r.get('relatedSpdxElement')
        need(kind in RELATIONSHIPS, 'relationship type %r is not one of SPDX 2.3\'s' % kind)
        need(a in ids, 'a relationship begins at %s, which is no element of the bill' % a)
        need(b in ids or b in ('NONE', 'NOASSERTION'), 'a relationship ends at %s, which is no element of the bill' % b)
        describes += a == 'SPDXRef-DOCUMENT' and kind == 'DESCRIBES' and b in ids
    need(describes, 'the document DESCRIBES nothing')
    return problems


def against(doc, files, what):
    """Every file the bill names, each against the bytes of that path in files, both ways; and each one a
    file of the package the bill describes."""
    problems = []
    roots = [r.get('relatedSpdxElement') for r in doc.get('relationships', [])
             if isinstance(r, dict) and r.get('spdxElementId') == 'SPDXRef-DOCUMENT'
             and r.get('relationshipType') == 'DESCRIBES']
    root = next((p for p in doc.get('packages', []) if isinstance(p, dict) and p.get('SPDXID') in roots
                 and p.get('hasFiles')), None)
    if root is None:
        return ['the bill describes no package with files to read against %s' % what]
    held = set(root['hasFiles'])
    listed = {}
    for f in doc.get('files', []):
        if isinstance(f, dict) and isinstance(f.get('fileName'), str):
            listed.setdefault(f['fileName'][2:], []).append(f)
    for path in sorted(set(files) - set(listed)):
        problems.append('%s holds %s, which the bill does not list' % (what, path))
    for path in sorted(set(listed) - set(files)):
        problems.append('the bill lists %s, which %s does not hold' % (path, what))
    for path in sorted(set(listed) & set(files)):
        data = files[path]
        for f in listed[path]:
            sums = {c.get('algorithm'): c.get('checksumValue') for c in f.get('checksums', [])}
            if sums.get('SHA1') != hashlib.sha1(data).hexdigest() or sums.get('SHA256') != hashlib.sha256(data).hexdigest():
                problems.append('%s in %s is not the file the bill lists' % (path, what))
            if f.get('SPDXID') not in held:
                problems.append('the bill lists %s outside the package it describes' % path)
    return problems


def against_built(doc, built):
    """Each archive the bill names, against the archive of that name in built: its SHA-256 and its files."""
    problems = []
    by_id = {f.get('SPDXID'): f for f in doc.get('files', []) if isinstance(f, dict)}
    archives = [p for p in doc.get('packages', []) if isinstance(p, dict)
                and p.get('primaryPackagePurpose') == 'ARCHIVE' and p.get('packageFileName')]
    if not archives:
        return ['the bill names no archive to read against %s' % built]
    for p in archives:
        name = p['packageFileName']
        path = os.path.join(built, os.path.basename(name))
        if not os.path.isfile(path):
            problems.append('%s is not in %s' % (name, built))
            continue
        with open(path, 'rb') as handle:
            data = handle.read()
        sha = next((c.get('checksumValue') for c in p.get('checksums', []) if c.get('algorithm') == 'SHA256'), '')
        if sha != hashlib.sha256(data).hexdigest():
            problems.append('%s is not the archive the bill names' % name)
            continue
        if p.get('hasFiles'):
            one = {'files': [by_id[i] for i in p['hasFiles'] if i in by_id],
                   'packages': [p], 'relationships': [relationship('SPDXRef-DOCUMENT', 'DESCRIBES', p['SPDXID'])]}
            problems.extend(against(one, members(io.BytesIO(data), 'r:gz'), name))
    return problems


def check(args):
    with open(args.file, encoding='utf-8') as handle:
        doc = json.load(handle)
    problems = validate(doc)
    if args.ref:
        commit = git(args.repo, 'rev-parse', '--verify', args.ref + '^{commit}').decode().strip()
        problems.extend(against(doc, tree_of(args.repo, commit), 'git archive %s' % commit[:12]))
    if args.archive:
        with open(args.archive, 'rb') as handle:
            problems.extend(against(doc, members(handle, 'r:gz', strip=1), os.path.basename(args.archive)))
    if args.built:
        problems.extend(against_built(doc, args.built))
    for problem in problems:
        print(problem)
    counts = (len(doc.get('packages', [])), len(doc.get('files', [])), len(doc.get('relationships', [])))
    print('%s: %s - %d package(s), %d file(s), %d relationship(s)'
          % (args.file, '%d problem(s)' % len(problems) if problems else 'SPDX 2.3, every check holds', *counts))
    return 1 if problems else 0


def write(doc, out):
    with open(out, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    problems = validate(doc)
    for problem in problems:
        print(problem)
    print('%s: %d package(s), %d file(s), %d relationship(s)%s'
          % (out, len(doc['packages']), len(doc['files']), len(doc['relationships']),
             '' if not problems else ' - %d problem(s)' % len(problems)))
    print(doc['creationInfo']['comment'])
    return 1 if problems else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='what', required=True)
    r = sub.add_parser('release')
    r.add_argument('--ref', required=True)
    r.add_argument('--tag', default='')
    r.add_argument('--library', default='')
    r.add_argument('--library-sig', default='')
    r.add_argument('--library-tag', default='')
    r.add_argument('--repo', default=ROOT)
    r.add_argument('--out', required=True)
    m = sub.add_parser('modules')
    m.add_argument('--library', required=True)
    m.add_argument('--built', required=True)
    m.add_argument('--out', required=True)
    c = sub.add_parser('check')
    c.add_argument('file')
    c.add_argument('--ref', default='')
    c.add_argument('--archive', default='')
    c.add_argument('--built', default='')
    c.add_argument('--repo', default=ROOT)
    args = parser.parse_args(argv)
    if args.what == 'release':
        return write(release_bill(args), args.out)
    if args.what == 'modules':
        return write(library_bill(args), args.out)
    return check(args)


if __name__ == '__main__':
    sys.exit(main())
