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
"""Tests of scripts/octep/fetch-prebuilt.py against a carried library (NONET=1), signed with a key made
for the test: it takes a set only when the list's signature, the archive's digest, the sources' digest
and every stamp check, and refuses each of them wrong. And --has, which update.py asks before it installs a
release (issue 1417), read from the carried library and from a published one through file://. Needs openssl
with Ed25519 (FreeBSD, Linux, WSL)."""
import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'octep', 'fetch-prebuilt.py')
KERNEL = 'FreeBSD 15.1-RELEASE-p7 stable/26.7-n281234-0123456789ab SMP'
OPENSSL = os.environ.get('OPENSSL', 'openssl')

failures = []


def check(name, ok, detail=''):
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, (' - ' + detail) if detail and not ok else ''))
    if not ok:
        failures.append(name)


def archive(members):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w:gz') as tar:
        for name, content in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return data.getvalue()


def run(work, args, env=None):
    full = dict(os.environ, NONET='1', XGS_MODULE_LIBRARY_DIR=os.path.join(work, 'lib'),
                XGS_RELEASE_KEYS=os.path.join(work, 'keys'), OPENSSL=OPENSSL)
    full.update(env or {})
    done = subprocess.run([sys.executable, SCRIPT] + args, env=full, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def main():
    with tempfile.TemporaryDirectory() as work:
        keys, lib, src = (os.path.join(work, d) for d in ('keys', 'lib', 'src'))
        for d in (keys, lib, src):
            os.makedirs(d)
        private = os.path.join(work, 'private.pem')
        subprocess.run([OPENSSL, 'genpkey', '-algorithm', 'ed25519', '-out', private], check=True,
                       capture_output=True)
        subprocess.run([OPENSSL, 'pkey', '-in', private, '-pubout', '-out',
                        os.path.join(keys, 'test.pub')], check=True, capture_output=True)
        for name, text in (('Makefile', 'KMOD=octep\n'), ('octep.c', 'int x;\n'), ('octep.h', '#define Y 1\n')):
            with open(os.path.join(src, name), 'w') as handle:
                handle.write(text)
        code, digest = run(work, ['--digest', src])
        digest = digest.strip()
        check('--digest prints a SHA-256', code == 0 and len(digest) == 64, digest)

        def publish(members, sources=None, size=None, sha=None, sign=True, kernel=KERNEL,
                    tag='modules-20261205T080000Z', before=()):
            blob = archive(members)
            with open(os.path.join(lib, 'modules-test.tar.gz'), 'wb') as handle:
                handle.write(blob)
            listing = json.dumps({'repository': 'AbdelmonemAwad/os-xgs-npu', 'tag': tag, 'kernels': list(before) + [{
                'kernel': kernel, 'archive': 'modules-test.tar.gz',
                'size': size if size is not None else len(blob),
                'sha256': sha or hashlib.sha256(blob).hexdigest(),
                'sources': sources if sources is not None else {'octep.ko': digest}}]}).encode()
            path = os.path.join(lib, 'modules.json')
            with open(path, 'wb') as handle:
                handle.write(listing)
            signer = private if sign else os.path.join(work, 'other.pem')
            if not sign and not os.path.exists(signer):
                subprocess.run([OPENSSL, 'genpkey', '-algorithm', 'ed25519', '-out', signer], check=True,
                               capture_output=True)
            subprocess.run([OPENSSL, 'pkeyutl', '-sign', '-inkey', signer, '-rawin', '-in', path,
                            '-out', path + '.sig'], check=True, capture_output=True)

        good = {'octep.ko': b'\x7fELF module', 'octep.ko.kernel': (KERNEL + '\n').encode()}
        out = os.path.join(work, 'out')
        args = [KERNEL, out, 'octep.ko=' + src]

        publish(good)
        code, text = run(work, args)
        check('a good set is taken', code == 0 and 'PREBUILT=' + out in text and
              open(os.path.join(out, 'octep.ko'), 'rb').read() == good['octep.ko'], text)

        publish(good, sign=False)
        code, text = run(work, args)
        check('a list signed by another key is refused', code == 1 and 'signature' in text, text)

        publish(good, sha='0' * 64)
        code, text = run(work, args)
        check('an archive that is not the one listed is refused', code == 1 and 'not the archive' in text, text)

        publish(dict(good, **{'octep.ko.kernel': b'FreeBSD 15.1-RELEASE-p6 other\n'}))
        code, text = run(work, args)
        check('a module stamped for another kernel is refused', code == 1 and 'stamped' in text, text)

        publish(good, sources={'octep.ko': 'f' * 64})
        code, text = run(work, args)
        check('a module from other driver sources is refused', code == 1 and 'other driver sources' in text, text)

        older = {'kernel': KERNEL, 'archive': 'modules-older.tar.gz', 'size': 10, 'sha256': '0' * 64,
                 'sources': {'octep.ko': 'f' * 64}}
        publish(good, before=[older])
        code, text = run(work, args)
        check('of two entries for the kernel, the one of the sources installed here is taken',
              code == 0 and 'PREBUILT=' + out in text, text)

        publish(dict(good, **{'../evil': b'x'}))
        code, text = run(work, args)
        check('an archive holding anything else is refused', code == 1 and 'holds' in text, text)

        publish(good, kernel='FreeBSD 15.1-RELEASE-p8 another')
        code, text = run(work, args)
        check('a kernel the library does not have is said', code == 1 and 'no modules for this kernel' in text, text)

        publish(good, tag='kernel-modules')
        code, text = run(work, args)
        check('a list naming no library tag is refused', code == 1 and 'does not name' in text, text)

        code, text = run(work, args, {'XGS_MODULE_LIBRARY_DIR': os.path.join(work, 'none')})
        check('no carried library is said', code == 1 and 'no carried library' in text, text)

        # --has (issue 1417): the signed list alone, nothing downloaded beside it. The published library
        # is the one in lib read through file://, with no carried one; LIBRARY= the tag its list names.
        has = ['--has', KERNEL, 'octep.ko=' + src]
        published = {'NONET': '0', 'XGS_MODULE_LIBRARY': pathlib.Path(lib).as_uri() + '/',
                     'XGS_MODULE_LIBRARY_DIR': os.path.join(work, 'none')}
        publish(good, sha='0' * 64)
        code, text = run(work, has)
        check('--has: the carried list has it: 0, and the archive not read (its digest wrong here)',
              code == 0 and 'carried library has it' in text, text)
        code, text = run(work, has, published)
        check('--has: the published list has it: 0', code == 0 and 'published library has it' in text, text)
        publish(good, sources={'octep.ko': 'f' * 64}, tag='modules-20261222T101500Z')
        code, text = run(work, has, published)
        check('--has: the published list has the kernel from other sources only: 1, and its tag',
              code == 1 and 'other driver sources' in text and
              text.splitlines()[-1] == 'LIBRARY=modules-20261222T101500Z', text)
        publish(good, kernel='FreeBSD 15.1-RELEASE-p8 another')
        code, text = run(work, has, published)
        check('--has: the published list has no such kernel: 1, and its tag',
              code == 1 and 'no modules for this kernel' in text and 'LIBRARY=modules-20261205T080000Z' in text, text)
        code, text = run(work, has)
        check('--has: the carried list alone has none: 3, since the published one may have it',
              code == 3 and 'LIBRARY=' not in text, text)
        publish(good, sources={'octep.ko': 'f' * 64}, sign=False)
        code, text = run(work, has, published)
        check('--has: a list that does not verify: 3, nothing taken from it',
              code == 3 and 'signature' in text and 'LIBRARY=' not in text, text)
        code, text = run(work, has, dict(published, XGS_MODULE_LIBRARY=pathlib.Path(work, 'none').as_uri() + '/'))
        check('--has: no list to read: 3', code == 3 and 'LIBRARY=' not in text, text)

    print('%d failure(s)' % len(failures))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
