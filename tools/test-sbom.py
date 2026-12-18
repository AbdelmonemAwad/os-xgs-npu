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
"""tools/sbom.py: the software bill of materials of a release and of a module library, and its check.

On this tree: the bill of `git archive HEAD` lists every file of it and no other, with its digests, and
passes the check; it names the plugin with the files of src/, each module with the driver sources its
digest is of, the switch tool with the source it is compiled from, and OPNsense and the kernel sources as
compat.json gives them; one input with SOURCE_DATE_EPOCH gives one bill, byte for byte. In a made-up
repository: a release's bill names its archive and where it is downloaded, leaves out what .gitattributes
leaves out of the archive, and reads back against the archive made as the signing repository makes it, and
not against another; a module library's list signed with a key made here adds the archives built from the
same driver sources and no other, and none when its signature, its tag or its key is wrong; a library's
own bill reads back against its archives, and not once one of them changed. And the check refuses a bill
with any one thing wrong: a file's digests, a file in no package, a verification code, a relationship to
nothing, two elements alike, files in a package whose files were not analysed, a date of another form, a
licence expression, a licence of its own undeclared, a file named twice. Last, release.yml makes the bill
before it tags, checks it, and puts it up with the draft, and checks.yml makes and checks one on every
change.

    python3 tools/test-sbom.py"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

for variable in ('GIT_DIR', 'GIT_WORK_TREE'):
    os.environ.pop(variable, None)
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('sbom', os.path.join(here, 'sbom.py'))
sbom = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sbom)
fetch_prebuilt = sbom.fetch_prebuilt
if not os.path.isfile(fetch_prebuilt.OPENSSL):
    fetch_prebuilt.OPENSSL = os.environ.get('OPENSSL') or shutil.which('openssl') or fetch_prebuilt.OPENSSL
OPENSSL = fetch_prebuilt.OPENSSL
os.environ['SOURCE_DATE_EPOCH'] = '1765411200'

failures = 0


def check(name, got, want):
    global failures
    ok = got == want
    failures += 0 if ok else 1
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ' - got %r, want %r' % (got, want)))


def run(*argv):
    """sbom.py's exit status and what it printed."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        try:
            code = sbom.main([str(a) for a in argv])
        except SystemExit as stop:
            code = stop.code if isinstance(stop.code, int) else 1
            print(stop.code)
    return code, said.getvalue()


def load(path):
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def save(doc, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(doc, handle, indent=1)


def git(cwd, *args):
    return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'commit.gpgsign=false',
                           '-c', 'core.autocrlf=false'] + list(args), cwd=cwd, check=True, capture_output=True).stdout


def write(root, path, data):
    full = os.path.join(root, *path.split('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'wb') as handle:
        handle.write(data if isinstance(data, bytes) else data.encode('utf-8'))


def digest(tree, directory):
    """The driver sources' digest, as fetch-prebuilt.py documents it, written again here from the bytes."""
    names = sorted(p.rsplit('/', 1)[1] for p in tree if p.rsplit('/', 1)[0] == directory
                   and p.endswith(('.c', '.h')))
    total = hashlib.sha256()
    for name in ['Makefile'] + names:
        content = tree[directory + '/' + name]
        total.update(b'%s\0%d\0' % (name.encode('utf-8'), len(content)))
        total.update(content)
    return total.hexdigest()


def related(doc, a=None, kind=None, b=None):
    return [r for r in doc['relationships'] if (a is None or r['spdxElementId'] == a)
            and (kind is None or r['relationshipType'] == kind) and (b is None or r['relatedSpdxElement'] == b)]


work = tempfile.mkdtemp(prefix='test-sbom-')
try:
    # This tree, as release.yml and checks.yml bill it.
    head = os.path.join(work, 'head.spdx.json')
    code, said = run('release', '--ref', 'HEAD', '--out', head)
    check('this tree: a bill made, every rule of it holding', (code, 'problem' in said), (0, False))
    doc = load(head)
    tree = sbom.tree_of(sbom.ROOT, 'HEAD')
    files = {f['fileName'][2:]: f for f in doc['files']}
    ids = {f['SPDXID']: f['fileName'][2:] for f in doc['files']}
    packages = {p['SPDXID']: p for p in doc['packages']}
    check('every file of git archive HEAD listed, and no other', sorted(files), sorted(tree))
    check('each with the SHA-1 and SHA-256 of its bytes',
          [p for p in tree if [c['checksumValue'] for c in files[p]['checksums']]
           != [hashlib.sha1(tree[p]).hexdigest(), hashlib.sha256(tree[p]).hexdigest()]], [])
    check('the check reads it back against the tree', run('check', head, '--ref', 'HEAD')[0], 0)
    source = packages['SPDXRef-Package-os-xgs-npu']
    check('the document describes the source, which holds every file',
          (related(doc, 'SPDXRef-DOCUMENT', 'DESCRIBES') == [sbom.relationship('SPDXRef-DOCUMENT', 'DESCRIBES',
                                                                               source['SPDXID'])],
           sorted(ids[i] for i in source['hasFiles']) == sorted(tree)), (True, True))
    check('the source is BSD-2-Clause, as LICENSE declares it', source['licenseDeclared'], 'BSD-2-Clause')
    check('the plugin: the files of src/, no other',
          sorted(ids[i] for i in packages['SPDXRef-Package-plugin']['hasFiles']),
          sorted(p for p in tree if p.startswith('src/')))
    for name, directory in sorted(sbom.kernel_modules.DRIVERS.items()):
        module = packages.get('SPDXRef-Package-module-' + name[:-3])
        sources = sorted(p for p in tree if p.rsplit('/', 1)[0] == directory
                         and (p.endswith(('.c', '.h')) or p.endswith('/Makefile')))
        check('%s: built from %s, its digest the library\'s' % (name, directory),
              (module is not None and digest(tree, directory) in module['sourceInfo'],
               sorted(ids[r['relatedSpdxElement']] for r in related(doc, module and module['SPDXID'], 'GENERATED_FROM')),
               module is not None and module['filesAnalyzed']),
              (True, sources, False))
    mvsw = packages.get('SPDXRef-Package-compiled-contrib-mvsw-mvsw', {})
    binary_id = files['contrib/mvsw/mvsw']['SPDXID']
    check('the switch tool: compiled, for AArch64, from mvsw.c beside it',
          (mvsw.get('description'), mvsw.get('hasFiles'),
           [c['checksumValue'] for c in mvsw.get('checksums', []) if c['algorithm'] == 'SHA256'],
           len(related(doc, binary_id, 'GENERATED_FROM', files['contrib/mvsw/mvsw.c']['SPDXID']))),
          ('ELF 64-bit executable, AArch64', [binary_id], [hashlib.sha256(tree['contrib/mvsw/mvsw']).hexdigest()], 1))
    compat = json.loads(sbom.show(sbom.ROOT, 'HEAD', 'compat.json'))
    check('OPNsense as compat.json gives it, the plugin depending on it',
          (packages['SPDXRef-Package-opnsense']['versionInfo'],
           len(related(doc, 'SPDXRef-Package-plugin', 'DEPENDS_ON', 'SPDXRef-Package-opnsense'))),
          (compat['upstream_release'], 1))
    check("the kernel's sources, at the commit of compat.json's kernel, a build dependency of each module",
          (packages['SPDXRef-Package-kernel-sources']['downloadLocation'].endswith(
              '@' + sbom.kernel_modules.commit_of(compat['kern_version'])),
           len(related(doc, 'SPDXRef-Package-kernel-sources', 'BUILD_DEPENDENCY_OF'))),
          (True, len(sbom.kernel_modules.DRIVERS)))
    again = os.path.join(work, 'again.spdx.json')
    run('release', '--ref', 'HEAD', '--out', again)
    with open(head, 'rb') as one, open(again, 'rb') as two:
        check('one input and SOURCE_DATE_EPOCH: one bill, byte for byte', one.read() == two.read(), True)

    # Each thing a bill can have wrong, refused by the check.
    def refused(name, change, said):
        broken = copy.deepcopy(doc)
        change(broken)
        problems = sbom.validate(broken)
        check('refused: %s' % name, any(said in p for p in problems), True)

    def checksum(f, algorithm, value):
        for c in f['checksums']:
            if c['algorithm'] == algorithm:
                c['checksumValue'] = value

    check('nothing to refuse in the bill as made', sbom.validate(doc), [])
    refused("a file's SHA-1", lambda d: checksum(d['files'][0], 'SHA1', '0' * 40), 'packageVerificationCode is not')
    refused('a file without its SHA-1', lambda d: d['files'][0].update(checksums=d['files'][0]['checksums'][1:]),
            'has no SHA1')
    refused('a digest of the wrong length', lambda d: checksum(d['files'][1], 'SHA256', 'ab'), 'is not 64 hex digits')
    refused('a file left out of the bill and still named', lambda d: d['files'].pop(0), 'which is no file of the bill')
    refused('a file in no package', lambda d: [p['hasFiles'].remove(d['files'][0]['SPDXID']) for p in d['packages']
                                              if d['files'][0]['SPDXID'] in p.get('hasFiles', [])], 'is in no package')
    refused('a verification code', lambda d: d['packages'][0]['packageVerificationCode'].update(
        packageVerificationCodeValue='1' * 40), 'packageVerificationCode is not')
    refused('a relationship to nothing', lambda d: d['relationships'].append(
        sbom.relationship(source['SPDXID'], 'CONTAINS', 'SPDXRef-Package-nothing')), 'which is no element')
    refused('a relationship of no SPDX type', lambda d: d['relationships'].append(
        sbom.relationship(source['SPDXID'], 'HOLDS', 'SPDXRef-Package-plugin')), "is not one of SPDX 2.3's")
    refused('two elements alike', lambda d: d['packages'].append(copy.deepcopy(d['packages'][-1])), 'two elements are')
    refused('a file in a package whose files were not analysed', lambda d: [p.update(hasFiles=[d['files'][0]['SPDXID']])
                                                                           for p in d['packages'] if p['SPDXID'] ==
                                                                           'SPDXRef-Package-module-octep'],
            'its files were not analysed, and it holds files')
    refused('a date of another form', lambda d: d['creationInfo'].update(created='2026-12-11 00:00:00'),
            'is not YYYY-MM-DDThh:mm:ssZ')
    refused('another SPDX version', lambda d: d.update(spdxVersion='SPDX-2.2'), 'spdxVersion is not SPDX-2.3')
    refused('a licence that is no expression', lambda d: d['packages'][0].update(licenseDeclared='BSD 2 Clause'),
            'is not a licence expression')
    refused('a document that describes nothing', lambda d: d.update(relationships=[
        r for r in d['relationships'] if r['relationshipType'] != 'DESCRIBES']), 'DESCRIBES nothing')
    refused('a licence of its own the document does not declare', lambda d: d['files'][0].update(
        licenseInfoInFiles=['LicenseRef-nowhere']), 'which hasExtractedLicensingInfos does not declare')

    # A second element of a file the bill lists, its digests wrong, put in the plugin and its verification
    # code made again, so that the code agrees: refused all the same.
    def named_twice(d, path):
        first = next(f for f in d['files'] if f['fileName'] == './' + path)
        twice = copy.deepcopy(first)
        twice['SPDXID'] = 'SPDXRef-File-twice'
        for c in twice['checksums']:
            c['checksumValue'] = '0' * len(c['checksumValue'])
        d['files'].append(twice)
        plugin = next(p for p in d['packages'] if p['SPDXID'] == 'SPDXRef-Package-plugin')
        plugin['hasFiles'].append(twice['SPDXID'])
        plugin['packageVerificationCode']['packageVerificationCodeValue'] = sbom.verification_code(
            sbom.sha1_of(f) for f in d['files'] if f['SPDXID'] in plugin['hasFiles'])
    in_plugin = next(p for p in sorted(tree) if p.startswith('src/'))
    elsewhere = next(p for p in sorted(tree) if not p.startswith('src/'))
    refused('a file named twice in one package', lambda d: named_twice(d, in_plugin), 'times: ')
    twice = copy.deepcopy(doc)
    named_twice(twice, elsewhere)
    check('no rule of the document broken by a second element of a file outside the plugin', sbom.validate(twice), [])
    save(twice, os.path.join(work, 'twice.spdx.json'))
    code, said = run('check', os.path.join(work, 'twice.spdx.json'), '--ref', 'HEAD')
    check('refused against the tree all the same: its digests, and a file outside the package described',
          (code, '%s in git archive' % elsewhere in said, 'lists %s outside the package it describes' % elsewhere in said),
          (1, True, True))
    changed = copy.deepcopy(doc)
    checksum(changed['files'][0], 'SHA256', '0' * 64)
    save(changed, os.path.join(work, 'changed.spdx.json'))
    code, said = run('check', os.path.join(work, 'changed.spdx.json'), '--ref', 'HEAD')
    check("refused against the tree: a file's SHA-256", (code, 'is not the file the bill lists' in said), (1, True))
    fewer = copy.deepcopy(doc)
    gone = fewer['files'].pop()
    for p in fewer['packages']:
        if gone['SPDXID'] in p.get('hasFiles', []):
            p['hasFiles'].remove(gone['SPDXID'])
    save(fewer, os.path.join(work, 'fewer.spdx.json'))
    code, said = run('check', os.path.join(work, 'fewer.spdx.json'), '--ref', 'HEAD')
    check('refused against the tree: a file the bill does not list',
          (code, '%s, which the bill does not list' % gone['fileName'][2:] in said), (1, True))

    # A made-up repository, its release and its module library.
    repo = os.path.join(work, 'repo')
    os.makedirs(repo)
    git(repo, 'init', '-q')
    with open(os.path.join(sbom.ROOT, 'LICENSE'), 'rb') as handle:
        write(repo, 'LICENSE', handle.read())
    write(repo, '.gitattributes', '* text=auto eol=lf\ndocs/ export-ignore\ncompat.json export-ignore\n')
    write(repo, 'docs/page.md', '# A page\n')
    header = '/*-\n * SPDX-License-Identifier: %s\n *\n%s */\n'
    write(repo, 'src/opnsense/x.php', '<?php\n' + header % ('BSD-2-Clause', ' * Copyright (c) 2026 A Person <a@example.org>\n'))
    for name in ('octep', 'npuep', 'fchemmc'):
        write(repo, 'contrib/%s/Makefile' % name, '# Copyright (c) 2026 A Person <a@example.org>\nKMOD= %s\n' % name)
        write(repo, 'contrib/%s/%s.c' % (name, name), header % ('BSD-2-Clause', ' * Copyright (c) 2026 A Person <a@example.org>\n'))
    write(repo, 'contrib/octep/octep_from_elsewhere.c',
          header % ('MIT AND BSD-2-Clause', ' * Copyright (c) 2001 Somebody Else <b@example.org>\n'
                                             ' * Copyright (c) 2026 A Person <a@example.org>\n'))
    write(repo, 'contrib/octep/build.sh', '#!/bin/sh\necho not a source of the module\n')
    write(repo, 'contrib/tool/tool.c', header % ('BSD-2-Clause', ' * Copyright (c) 2026 A Person <a@example.org>\n'))
    # an ELF header: 64-bit, little-endian, an executable (2) for AArch64 (183)
    write(repo, 'contrib/tool/tool', b'\x7fELF\x02\x01\x01' + b'\0' * 9 + b'\x02\x00\xb7\x00' + b'\0' * 44)
    kernel = 'FreeBSD 15.1-RELEASE-p8 stable/26.7-n284369-650e2eeef125 SMP'
    write(repo, 'compat.json', json.dumps({'upstream_release': '26.7.11', 'kern_version': kernel}))
    git(repo, 'add', '-A')
    git(repo, 'commit', '-q', '-m', 'one')
    made = sbom.tree_of(repo, 'HEAD')
    bill = os.path.join(work, 'release.spdx.json')
    code, said = run('release', '--repo', repo, '--ref', 'HEAD', '--tag', 'v9.9.9', '--out', bill)
    doc = load(bill)
    packages = {p['SPDXID']: p for p in doc['packages']}
    source = packages['SPDXRef-Package-os-xgs-npu']
    check("a release's bill: its archive, its download, its version and its purl",
          (code, source['packageFileName'], source['downloadLocation'], source['versionInfo'],
           source['externalRefs'][0]['referenceLocator']),
          (0, 'os-xgs-npu-v9.9.9.tar.gz',
           'https://github.com/AbdelmonemAwad/os-xgs-npu/releases/download/v9.9.9/os-xgs-npu-v9.9.9.tar.gz',
           '9.9.9', 'pkg:github/AbdelmonemAwad/os-xgs-npu@v9.9.9'))
    check('what the archive leaves out, the bill leaves out', sorted(f['fileName'][2:] for f in doc['files']),
          sorted(made))
    check('docs/ and compat.json are not in the archive', ('docs/page.md' in made, 'compat.json' in made),
          (False, False))
    octep = packages['SPDXRef-Package-module-octep']
    check('a module adapted from elsewhere: both licences, both copyright lines, not its build script',
          (octep['licenseConcluded'], octep['copyrightText'].split('\n'),
           any(r['relatedSpdxElement'] == sbom.file_id('contrib/octep/build.sh') for r in doc['relationships'])),
          ('BSD-2-Clause AND MIT', ['Copyright (c) 2026 A Person <a@example.org>',
                                    'Copyright (c) 2001 Somebody Else <b@example.org>'], False))
    tool = packages.get('SPDXRef-Package-compiled-contrib-tool-tool', {})
    check('a compiled file, from the source of the same name', (tool.get('description'), tool.get('sourceInfo')),
          ('ELF 64-bit executable, AArch64', 'compiled from contrib/tool/tool.c, beside it in this archive'))
    check('a tag of another form refused', run('release', '--repo', repo, '--ref', 'HEAD', '--tag', 'v1;x',
                                               '--out', os.path.join(work, 'x.json'))[0] != 0, True)
    archive = os.path.join(work, 'os-xgs-npu-v9.9.9.tar.gz')
    git(repo, 'archive', '--format=tar.gz', '--prefix=os-xgs-npu-v9.9.9/', '-o', archive, 'HEAD')
    check('read back against the archive made as the signing repository makes it',
          run('check', bill, '--archive', archive)[0], 0)
    write(repo, 'src/opnsense/x.php', '<?php\n')
    git(repo, 'commit', '-q', '-am', 'two')
    other = os.path.join(work, 'other.tar.gz')
    git(repo, 'archive', '--format=tar.gz', '--prefix=os-xgs-npu-v9.9.9/', '-o', other, 'HEAD')
    code, said = run('check', bill, '--archive', other)
    check('and not against an archive of another tree', (code, 'src/opnsense/x.php in other.tar.gz is not' in said),
          (1, True))
    git(repo, 'reset', '-q', '--hard', 'HEAD~1')

    # A module library's list, signed with a key made here and trusted for the test alone.
    keys = os.path.join(work, 'keys')
    os.makedirs(keys)
    key = os.path.join(work, 'key.pem')
    subprocess.run([OPENSSL, 'genpkey', '-algorithm', 'ed25519', '-out', key], check=True, capture_output=True)
    subprocess.run([OPENSSL, 'pkey', '-in', key, '-pubout', '-out', os.path.join(keys, 'test.pub')], check=True,
                   capture_output=True)
    fetch_prebuilt.RELEASE_KEYS = keys
    sources = {name: digest(made, directory) for name, directory in sbom.kernel_modules.DRIVERS.items()}
    tag = 'modules-20261211T000000Z'
    same = {'archive': 'modules-26.7-650e2eeef125.tar.gz', 'kernel': kernel, 'sha256': 'a' * 64, 'size': 1,
            'sources': sources}
    elsewhere = dict(same, archive='modules-26.7-0123456789ab.tar.gz', sources=dict(sources, **{'octep.ko': '0' * 64}))
    library = os.path.join(work, 'modules.json')

    def library_bill(kernels, list_tag=tag, given_tag=tag, spoil=False):
        with open(library, 'w', encoding='utf-8') as handle:
            json.dump({'repository': sbom.REPO, 'tag': list_tag, 'release': 'v9.9.8', 'kernels': kernels}, handle)
        subprocess.run([OPENSSL, 'pkeyutl', '-sign', '-inkey', key, '-rawin', '-in', library, '-out', library + '.sig'],
                       check=True, capture_output=True)
        if spoil:
            with open(library + '.sig', 'r+b') as handle:
                first = handle.read(1)
                handle.seek(0)
                handle.write(bytes([first[0] ^ 1]))
        out = os.path.join(work, 'with-library.spdx.json')
        code, said = run('release', '--repo', repo, '--ref', 'HEAD', '--tag', 'v9.9.9', '--library', library,
                         '--library-sig', library + '.sig', '--library-tag', given_tag, '--out', out)
        doc = load(out)
        return code, [p for p in doc['packages'] if p['SPDXID'].startswith('SPDXRef-Package-library-')], doc

    code, built, doc = library_bill([same, elsewhere])
    check('a signed library: the archive of these driver sources, with its SHA-256, and not the other',
          (code, [p['name'] for p in built], [p['checksums'] for p in built], [p['versionInfo'] for p in built]),
          (0, [same['archive']], [[{'algorithm': 'SHA256', 'checksumValue': 'a' * 64}]], [kernel]))
    check('it holds the three modules', sorted(r['relatedSpdxElement'] for r in related(doc, built[0]['SPDXID'], 'CONTAINS')),
          sorted('SPDXRef-Package-module-' + n[:-3] for n in sbom.kernel_modules.DRIVERS))
    check('a library of other driver sources alone: no archive, and the bill says why',
          (len(library_bill([elsewhere])[1]), 'holds no archive of these driver sources' in library_bill([elsewhere])[2]
           ['creationInfo']['comment']), (0, True))
    code, built, doc = library_bill([same], spoil=True)
    check('its signature one bit off: no archive', (len(built), 'not signed with a key in release-keys'
                                                    in doc['creationInfo']['comment']), (0, True))
    check('a list signed for another library: no archive', len(library_bill([same], list_tag='modules-20261210T000000Z')[1]), 0)
    fetch_prebuilt.RELEASE_KEYS = os.path.join(work, 'no-keys')
    check('a key the tree does not trust: no archive', len(library_bill([same])[1]), 0)

    # A module library's own bill, from its archives.
    built_dir = os.path.join(work, 'built')
    os.makedirs(built_dir)
    kernels = []
    for commit, line in (('650e2eeef125', kernel), ('9d35d0d196e4', 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n284337-9d35d0d196e4 SMP')):
        name = 'modules-26.7-%s.tar.gz' % commit
        with tarfile.open(os.path.join(built_dir, name), 'w:gz') as handle:
            for module in sorted(sbom.kernel_modules.DRIVERS):
                for member, data in ((module, b'\x7fELF\x02\x01\x01' + b'\0' * 9 + b'\x01\x00\x3e\x00' + commit.encode()),
                                     (module + '.kernel', (line + '\n').encode())):
                    info = tarfile.TarInfo('./' + member)
                    info.size = len(data)
                    handle.addfile(info, io.BytesIO(data))
        with open(os.path.join(built_dir, name), 'rb') as handle:
            data = handle.read()
        kernels.append({'archive': name, 'kernel': line, 'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data),
                        'sources': sources})
    with open(library, 'w', encoding='utf-8') as handle:
        json.dump({'repository': sbom.REPO, 'tag': tag, 'release': 'v9.9.8', 'kernels': kernels}, handle)
    mine = os.path.join(work, 'library.spdx.json')
    code, said = run('modules', '--library', library, '--built', built_dir, '--out', mine)
    doc = load(mine)
    archives = [p for p in doc['packages'] if p.get('primaryPackagePurpose') == 'ARCHIVE']
    check("a library's bill: each archive, its files and the kernel it is for",
          (code, [p['name'] for p in archives], [len(p['hasFiles']) for p in archives], [p['versionInfo'] for p in archives]),
          (0, [k['archive'] for k in kernels], [6, 6], [k['kernel'] for k in kernels]))
    check('each module from the sources of the release the list names, each archive against its kernel\'s sources',
          (len(related(doc, kind='GENERATED_FROM')), len(related(doc, kind='BUILD_DEPENDENCY_OF')),
           sorted(p['downloadLocation'] for p in doc['packages'] if p['SPDXID'].startswith('SPDXRef-Package-sources-'))),
          (6, 2, ['git+https://github.com/AbdelmonemAwad/os-xgs-npu.git@v9.9.8'] * 3))
    check('read back against its archives', run('check', mine, '--built', built_dir)[0], 0)
    with open(os.path.join(built_dir, kernels[0]['archive']), 'ab') as handle:
        handle.write(b'\0')
    code, said = run('check', mine, '--built', built_dir)
    check('and not once one of them changed', (code, 'is not the archive the bill names' in said), (1, True))
    code, said = run('modules', '--library', library, '--built', built_dir, '--out', os.path.join(work, 'y.json'))
    check('nor made from an archive that is not the one its list names', (code, 'is not the archive the list names'
                                                                           in said), (1, True))

    # The workflows: release.yml makes the bill before it tags, checks it, and puts it up with the draft;
    # checks.yml makes and checks one on every change.
    workflows = os.path.join(sbom.ROOT, '.github', 'workflows')
    with open(os.path.join(workflows, 'release.yml'), encoding='utf-8') as handle:
        flow = handle.read()
    with open(os.path.join(workflows, 'checks.yml'), encoding='utf-8') as handle:
        checks = handle.read()
    made_at = flow.find('python3 tools/sbom.py release --ref "${target}" --tag "v${VERSION}" "$@" --out "${bill}"')
    checked_at = flow.find('python3 tools/sbom.py check "${bill}" --ref "${target}"')
    tagged_at = flow.find('git tag "v${VERSION}" "${target}"')
    check('release.yml: the bill made and checked before the tag',
          (made_at > 0, checked_at > made_at, tagged_at > checked_at), (True, True, True))
    check('release.yml: the library read only as its list and signature, and the bill up with the draft',
          ('gh release download "${lib}" -p modules.json -p modules.json.sig -D library' in flow,
           re.search(r'gh release create "v\$\{VERSION\}" --verify-tag --draft [^\n]*\\\n\s+"os-xgs-npu-v\$\{VERSION\}'
                     r'\.spdx\.json"', flow) is not None), (True, True))
    check('checks.yml: a bill made from the change and checked against it',
          ('python3 tools/sbom.py release --ref HEAD --out' in checks,
           re.search(r'python3 tools/sbom\.py check "\$\{RUNNER_TEMP\}/os-xgs-npu\.spdx\.json" --ref HEAD', checks)
           is not None, 'python3 tools/test-sbom.py' in checks), (True, True, True))
finally:
    shutil.rmtree(work, ignore_errors=True)

print('%d failure(s)' % failures)
sys.exit(1 if failures else 0)
