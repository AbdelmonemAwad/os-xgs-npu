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
"""tools/reproduce.py and tools/build-module-set.sh, without the network and without FreeBSD.

A made-up release - a git repository with a tag, its archive made by plain `git archive`, its
release.json written as RELEASING.md says and signed with a test Ed25519 key - is reproduced, also with
a clone's configuration set to change archives; an archive, a manifest or a signature changed by one
byte is each refused. The fixed form of a module archive is accepted as tools/build-module-set.sh packs
it and refused for each way out of it. An archive made again is compared with a library's entry: the
same, a metadata-only difference (refused for an entry in the fixed form, accepted member for member
for one before it), a member's content changed, a member missing. A signed library is planned and an
unsigned one refused, and the library's three steps run with a stand-in for the build script. Then
what the build relies on: no driver uses __DATE__, __TIME__ or __TIMESTAMP__; build-module-set.sh
parses and packs the members reproduce.py expects in the fixed form; and reproduce.yml builds in the
same FreeBSD VM, release and toolchain pin as kernel-modules.yml, from the same mirror's sets.
And get(), without the network: a download whose failure passes - a handshake that times out, an answer
cut short, HTTP 502 or 503 - is tried again, and a 404 or a body over the limit is refused at once.

    python3 tools/test-reproduce.py
"""
import contextlib
import datetime
import gzip
import hashlib
import http.client
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('reproduce', os.path.join(HERE, 'reproduce.py'))
reproduce = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reproduce)

TAG = 'v1.2.3-alpha.4'
DATE = '2026-12-07T20:11:15+04:00'
EPOCH = int(datetime.datetime.fromisoformat(DATE).timestamp())     # its committer time
LIBRARY = 'modules-20261207T161205Z'
KERNEL = 'FreeBSD 15.1-RELEASE-p2 stable/26.7-n283717-af063949dfa0 SMP'
ARCHIVE = 'modules-26.7-af063949dfa0.tar.gz'


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(extra)
    return env


def git(cwd, *args, binary=False):
    done = subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'commit.gpgsign=false',
                           '-c', 'tag.gpgsign=false', '-c', 'core.autocrlf=false'] + list(args), cwd=cwd, check=True,
                          capture_output=True, env=clean_env(GIT_AUTHOR_DATE=DATE, GIT_COMMITTER_DATE=DATE))
    return done.stdout if binary else done.stdout.decode().strip()


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as handle:
        handle.write(data if isinstance(data, bytes) else data.encode())


def openssl(*args):
    subprocess.run(['openssl'] + list(args), check=True, capture_output=True)


def sign(key, path):
    openssl('pkeyutl', '-sign', '-inkey', key, '-rawin', '-in', path, '-out', path + '.sig')


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = reproduce.main(list(argv))
    return code, out.getvalue()


def module_set(epoch=EPOCH, order=None, change=None, name_flag=False, gzip_time=0, extra=False,
               member_epoch=None, uid=0, uname='root', mode=0o644, drop=None):
    """A module archive in the fixed form, or out of it in one way."""
    content = {m: ('%s for %s\n' % (m, KERNEL)).encode() for m in reproduce.MEMBERS}
    if change:
        content[change] += b'!'
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w', format=tarfile.USTAR_FORMAT) as tar:
        info = tarfile.TarInfo('./')
        info.type, info.mode, info.mtime, info.uname, info.gname = tarfile.DIRTYPE, 0o755, epoch, 'root', 'wheel'
        tar.addfile(info)
        names = list(order or reproduce.MEMBERS) + (['extra.ko'] if extra else [])
        content.setdefault('extra.ko', b'x')
        for i, name in enumerate(n for n in names if n != drop):
            info = tarfile.TarInfo('./' + name)
            info.size, info.mode, info.mtime = len(content[name]), (mode if i == 0 else 0o644), \
                (member_epoch if member_epoch is not None and i == 0 else epoch)
            info.uid, info.uname, info.gname = (uid if i == 0 else 0), (uname if i == 0 else 'root'), 'wheel'
            tar.addfile(info, io.BytesIO(content[name]))
    out = io.BytesIO()
    with gzip.GzipFile(filename='set.tar' if name_flag else '', mode='wb', fileobj=out, mtime=gzip_time) as gz:
        gz.write(data.getvalue())
    return out.getvalue()


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.repo = os.path.join(cls.tmp, 'repo')
        os.makedirs(cls.repo)
        git(cls.repo, 'init', '-q')
        write(os.path.join(cls.repo, '.gitattributes'), '* text=auto eol=lf\n/.archive-commit export-subst\n')
        write(os.path.join(cls.repo, '.archive-commit'), '$Format:%H %cI$\n')
        write(os.path.join(cls.repo, 'install.sh'), '#!/bin/sh\necho installed\n')
        for d in ('octep', 'npuep', 'fchemmc'):
            write(os.path.join(cls.repo, 'contrib', d, 'Makefile'), 'KMOD=%s\n' % d)
            write(os.path.join(cls.repo, 'contrib', d, d + '.c'), 'int %s;\n' % d)
        git(cls.repo, 'add', '-A')
        git(cls.repo, 'commit', '-q', '-m', 'a release')
        git(cls.repo, 'tag', '-a', '-m', 'Release', TAG)
        cls.archive = git(cls.repo, 'archive', '--format=tar.gz', '--prefix=os-xgs-npu-%s/' % TAG, TAG, binary=True)
        cls.commit = git(cls.repo, 'rev-parse', TAG + '^{commit}')
        cls.keys = os.path.join(cls.tmp, 'keys')
        cls.key = os.path.join(cls.tmp, 'test.pem')
        openssl('genpkey', '-algorithm', 'ed25519', '-out', cls.key)
        os.makedirs(cls.keys)
        openssl('pkey', '-in', cls.key, '-pubout', '-out', os.path.join(cls.keys, 'test-key.pub'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def published(self, name, archive=None, manifest=None, signature=None):
        where = os.path.join(self.tmp, name)
        archive = archive if archive is not None else self.archive
        fields = {'format': 1, 'repository': reproduce.REPO, 'tag': TAG, 'commit': self.commit, 'date': DATE,
                  'archive': 'os-xgs-npu-%s.tar.gz' % TAG, 'sha256': hashlib.sha256(archive).hexdigest(),
                  'size': len(archive)}
        write(os.path.join(where, 'release.json'), json.dumps(fields, sort_keys=True, indent=1) + '\n')
        sign(self.key, os.path.join(where, 'release.json'))
        if manifest:
            with open(os.path.join(where, 'release.json'), 'rb') as handle:
                raw = handle.read()
            write(os.path.join(where, 'release.json'), manifest(raw))
        if signature:
            with open(os.path.join(where, 'release.json.sig'), 'rb') as handle:
                raw = handle.read()
            write(os.path.join(where, 'release.json.sig'), signature(raw))
        return where

    def check(self, where, *argv):
        return run('release', TAG, '--repo', self.repo, '--published', where, '--keys', self.keys, *argv)

    def test_reproduced(self):
        code, out = self.check(self.published('good'), '--keep', os.path.join(self.tmp, 'kept.tar.gz'))
        self.assertEqual(code, 0, out)
        self.assertIn('reproduced byte for byte', out)
        self.assertIn('release.json written again: the same, byte for byte', out)
        self.assertIn('verifies with test-key.pub', out)
        with open(os.path.join(self.tmp, 'kept.tar.gz'), 'rb') as handle:
            self.assertEqual(handle.read(), self.archive)

    def test_a_clones_configuration_does_not_change_the_archive(self):
        git(self.repo, 'config', 'tar.umask', '0077')
        git(self.repo, 'config', 'tar.tar.gz.command', 'gzip -c -9')
        try:
            code, out = self.check(self.published('configured'))
        finally:
            git(self.repo, 'config', '--unset', 'tar.umask')
            git(self.repo, 'config', '--unset', 'tar.tar.gz.command')
        self.assertEqual(code, 0, out)

    def test_an_archive_changed_by_one_byte(self):
        changed = bytearray(self.archive)
        changed[len(changed) // 2] ^= 1
        code, out = self.check(self.published('archive', archive=bytes(changed)))
        self.assertEqual(code, 1, out)
        self.assertIn('DIFFERS - the archive, release.json', out)
        self.assertIn('release.json sha256:', out)

    def test_a_manifest_changed_by_one_byte(self):
        code, out = self.check(self.published('manifest', manifest=lambda raw: raw.replace(b'20:11:15', b'20:11:16')))
        self.assertEqual(code, 1, out)
        self.assertIn('DIFFERS - release.json, the signature', out)
        self.assertIn('DOES NOT VERIFY', out)

    def test_a_signature_changed_by_one_byte(self):
        code, out = self.check(self.published('signature', signature=lambda raw: bytes([raw[0] ^ 1]) + raw[1:]))
        self.assertEqual(code, 1, out)
        self.assertIn('DIFFERS - the signature', out)

    def test_not_a_release_tag(self):
        code, out = run('release', 'main; rm -rf /', '--repo', self.repo, '--keys', self.keys)
        self.assertEqual(code, 2, out)
        self.assertIn('not a release tag', out)

    def test_an_old_git_is_refused(self):
        real = reproduce.subprocess.run

        def old(cmd, *a, **k):
            if cmd == ['git', 'version']:
                return subprocess.CompletedProcess(cmd, 0, 'git version 2.37.1\n', '')
            return real(cmd, *a, **k)
        reproduce.subprocess.run = old
        try:
            code, out = self.check(self.published('old-git'))
        finally:
            reproduce.subprocess.run = real
        self.assertEqual(code, 2, out)
        self.assertIn('git 2.38 or newer', out)

    # --- the module library -------------------------------------------------------------------------

    def library(self, name, entries, release=TAG, signed=True):
        where = os.path.join(self.tmp, name)
        write(os.path.join(where, 'modules.json'), json.dumps(
            {'kernels': entries, 'release': release, 'repository': reproduce.REPO, 'tag': LIBRARY},
            indent=1, sort_keys=True))
        sign(self.key, os.path.join(where, 'modules.json'))
        if not signed:
            write(os.path.join(where, 'modules.json'), json.dumps({'kernels': entries, 'release': release}))
        return where

    def entry(self, archive_bytes, **more):
        found = {'archive': ARCHIVE, 'kernel': KERNEL, 'ref': 'refs/tags/' + TAG, 'series': '26.7',
                 'set': 'kernel-26.7.2-amd64.txz', 'sha256': hashlib.sha256(archive_bytes).hexdigest(),
                 'size': len(archive_bytes), 'sources': {}}
        found.update(more)
        return found

    def test_a_library_planned(self):
        old = self.entry(module_set(epoch=1))
        new = dict(self.entry(module_set()), archive='modules-26.7-c962f76493b6.tar.gz',
                   kernel=KERNEL.replace('af063949dfa0', 'c962f76493b6'), epoch=EPOCH, recipe='a' * 40,
                   toolchain='b' * 64)
        where = self.library('plan', [old, new])
        plan = os.path.join(self.tmp, 'plan.json')
        code, out = run('library', LIBRARY, '--plan', plan, '--published', where, '--keys', self.keys)
        self.assertEqual(code, 0, out)
        with open(plan) as handle:
            got = json.load(handle)
        self.assertEqual(got['release'], TAG)
        self.assertEqual([i['members_only'] for i in got['include']], [True, False])
        self.assertEqual(got['include'][0]['url'],
                         'https://pkg.opnsense.org/FreeBSD:15:amd64/26.7/sets/kernel-26.7.2-amd64.txz')
        self.assertEqual(got['include'][0]['commit'], 'af063949dfa0')
        self.assertEqual((got['include'][1]['epoch'], got['include'][1]['freebsd']), (EPOCH, '15.1'))
        code, out = run('library', LIBRARY, '--plan', plan, '--published', where, '--keys', self.keys,
                        '--newest-kernel')
        with open(plan) as handle:
            self.assertEqual([i['archive'] for i in json.load(handle)['include']], ['modules-26.7-c962f76493b6.tar.gz'])

    def test_an_unsigned_library_is_refused(self):
        where = self.library('unsigned', [self.entry(module_set())], signed=False)
        code, out = run('library', LIBRARY, '--plan', os.path.join(self.tmp, 'p.json'), '--published', where,
                        '--keys', self.keys)
        self.assertEqual(code, 2, out)
        self.assertIn('does not verify', out)

    def test_an_entry_that_could_run_as_a_command_is_refused(self):
        where = self.library('odd', [self.entry(module_set(), kernel="FreeBSD 15.1 stable/26.7-n1-abcdef1 '$(id)'")])
        code, out = run('library', LIBRARY, '--plan', os.path.join(self.tmp, 'p.json'), '--published', where,
                        '--keys', self.keys)
        self.assertEqual(code, 2, out)

    def test_the_three_steps_with_a_stand_in_build(self):
        made = module_set()
        published = module_set(epoch=1, gzip_time=1796660190)
        where = self.library('steps', [self.entry(published)])
        write(os.path.join(where, ARCHIVE), published)
        write(os.path.join(self.tmp, 'made.tar.gz'), made)
        recipe = os.path.join(self.tmp, 'recipe.sh')
        write(recipe, '#!/bin/sh\nset -eu\nwhile getopts k:u:c:e:o:t: o; do\n  case $o in\n'
                      '  c) c=$OPTARG ;;\n  e) e=$OPTARG ;;\n  o) out=$OPTARG ;;\n  *) ;;\n  esac\ndone\n'
                      '[ -f "$c/octep/Makefile" ] && [ -f "$c/fchemmc/fchemmc.c" ] || exit 3\n'
                      '[ "$e" = %d ] || exit 4\ncp "%s" "$out"\n' % (EPOCH, os.path.join(self.tmp, 'made.tar.gz').replace('\\', '/')))
        out_path = os.path.join(self.tmp, 'out', ARCHIVE)
        os.makedirs(os.path.dirname(out_path))
        code, out = run('modules', LIBRARY, '--repo', self.repo, '--recipe', recipe, '--published', where,
                        '--keys', self.keys, '--out', out_path)
        self.assertEqual(code, 0, out)
        self.assertIn('published before the fixed form: compared member for member', out)
        self.assertIn('fixed form  yes, epoch %d' % EPOCH, out)


class FixedForm(unittest.TestCase):
    def test_the_fixed_form_is_accepted(self):
        self.assertEqual(reproduce.canonical(module_set(), EPOCH), [])

    def test_each_way_out_of_it_is_refused(self):
        order = list(reproduce.MEMBERS)
        order[0], order[2] = order[2], order[0]
        for what, raw, said in (
                ('a gzip time', module_set(gzip_time=1796660190), 'carries a time'),
                ('a gzip name', module_set(name_flag=True), 'a name or a comment'),
                ('another order', module_set(order=order), 'in that order'),
                ('one member\'s time', module_set(member_epoch=EPOCH + 1), 'time %d' % (EPOCH + 1)),
                ('a uid', module_set(uid=1001), 'owner 1001:0'),
                ('a user name', module_set(uname='builder'), 'builder:wheel'),
                ('a mode', module_set(mode=0o755), 'file mode 755'),
                ('a member more', module_set(extra=True), 'extra.ko'),
                ('another epoch', module_set(epoch=EPOCH - 1), 'time %d' % (EPOCH - 1)),
                ('not gzip', b'BZh91AY', 'not a gzip file')):
            with self.subTest(what):
                found = reproduce.canonical(raw, EPOCH)
                self.assertTrue(found, what)
                self.assertIn(said, '\n'.join(found))


class Compare(unittest.TestCase):
    def setUp(self):
        self.published = module_set()

    def entry(self, fixed=True, toolchain='t' * 64, files=False):
        found = {'archive': ARCHIVE, 'sha256': hashlib.sha256(self.published).hexdigest(),
                 'size': len(self.published)}
        if fixed:
            found.update(epoch=EPOCH, recipe='a' * 40, toolchain=toolchain)
        if files:
            with tarfile.open(fileobj=io.BytesIO(self.published), mode='r:gz') as tar:
                found['files'] = {m.name[2:]: hashlib.sha256(tar.extractfile(m).read()).hexdigest()
                                  for m in tar.getmembers() if m.isfile()}
        return found

    def compare(self, entry, rebuilt, reference='published', epoch=None, toolchain='t' * 64):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = reproduce.compare_archive(entry, rebuilt, self.published if reference == 'published' else reference,
                                             epoch, toolchain)
        return code, out.getvalue()

    def test_identical(self):
        code, out = self.compare(self.entry(), self.published, epoch=EPOCH)
        self.assertEqual(code, 0, out)
        self.assertIn('the archive: the same, byte for byte', out)

    def test_metadata_alone_differs_in_the_fixed_form(self):
        code, out = self.compare(self.entry(), module_set(member_epoch=EPOCH + 5))
        self.assertEqual(code, 1, out)
        self.assertIn('./octep.ko           same bytes, metadata differs', out)
        self.assertIn('octep.ko metadata', out)

    def test_metadata_alone_differs_before_the_fixed_form(self):
        code, out = self.compare(self.entry(fixed=False), module_set(epoch=EPOCH + 9), epoch=EPOCH + 9)
        self.assertEqual(code, 0, out)
        self.assertIn('published before the fixed form: compared member for member', out)
        self.assertIn('same bytes, metadata differs', out)

    def test_another_toolchain_is_compared_member_for_member(self):
        code, out = self.compare(self.entry(), module_set(epoch=EPOCH + 9), toolchain='u' * 64)
        self.assertEqual(code, 0, out)
        self.assertIn('is not the pinned', out)

    def test_content_differs(self):
        code, out = self.compare(self.entry(fixed=False), module_set(change='npuep.ko'))
        self.assertEqual(code, 1, out)
        self.assertIn('./npuep.ko           CONTENT differs', out)
        self.assertIn('DIFFERS - npuep.ko', out)

    def test_a_member_missing(self):
        code, out = self.compare(self.entry(fixed=False), module_set(drop='fchemmc.ko.kernel'))
        self.assertEqual(code, 1, out)
        self.assertIn('./fchemmc.ko.kernel  missing from the archive made again', out)

    def test_the_entrys_own_digests(self):
        code, out = self.compare(self.entry(fixed=False, files=True), module_set(change='octep.ko'), reference=None)
        self.assertEqual(code, 1, out)
        self.assertIn('./octep.ko           CONTENT differs', out)
        code, out = self.compare(self.entry(fixed=False, files=True), module_set(epoch=3), reference=None)
        self.assertEqual(code, 0, out)

    def test_compare_from_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, 'modules.json'), json.dumps({'kernels': [self.entry(fixed=False)]}))
            write(os.path.join(tmp, 'published', ARCHIVE), self.published)
            write(os.path.join(tmp, 'made', ARCHIVE), module_set(epoch=EPOCH + 1))
            code, out = run('compare', '--list', os.path.join(tmp, 'modules.json'), '--published',
                            os.path.join(tmp, 'published', ARCHIVE), '--archive', os.path.join(tmp, 'made', ARCHIVE),
                            '--epoch', str(EPOCH + 1))
            self.assertEqual(code, 0, out)
            write(os.path.join(tmp, 'published', ARCHIVE), module_set(change='octep.ko'))
            code, out = run('compare', '--list', os.path.join(tmp, 'modules.json'), '--published',
                            os.path.join(tmp, 'published', ARCHIVE), '--archive', os.path.join(tmp, 'made', ARCHIVE))
            self.assertEqual(code, 2, out)
            self.assertIn('is not the one modules.json names', out)


class TheBuild(unittest.TestCase):
    def test_no_driver_carries_the_build_time(self):
        for d in ('octep', 'npuep', 'fchemmc'):
            for name in sorted(os.listdir(os.path.join(ROOT, 'contrib', d))):
                if name.endswith(('.c', '.h')):
                    with open(os.path.join(ROOT, 'contrib', d, name), encoding='utf-8', errors='replace') as handle:
                        text = handle.read()
                    with self.subTest(name):
                        self.assertIsNone(re.search(r'__(DATE|TIME|TIMESTAMP)__', text), '%s/%s' % (d, name))

    def test_the_script_packs_the_fixed_form(self):
        path = os.path.join(HERE, 'build-module-set.sh')
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
        self.assertEqual(re.search(r"^MEMBERS='([^']*)'", text, re.M).group(1).split(), reproduce.MEMBERS)
        for part in ('--format ustar', '--uid 0 --gid 0 --uname root --gname wheel', '--mtime "@${EPOCH}"',
                     'gzip -n -c', 'exec env -i', 'export SOURCE_DATE_EPOCH', '__MAKE_CONF=/dev/null'):
            self.assertIn(part, text)
        if shutil.which('sh'):
            done = subprocess.run(['sh', '-n', path], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_the_rebuild_runs_where_the_library_is_built(self):
        def read(name):
            with open(os.path.join(ROOT, '.github', 'workflows', name), encoding='utf-8') as handle:
                return handle.read()
        built, again = read('kernel-modules.yml'), read('reproduce.yml')
        vm = re.compile(r'uses: (vmactions/freebsd-vm@[0-9a-f]{40})')
        self.assertEqual(set(vm.findall(again)), set(vm.findall(built)))
        self.assertEqual(len(set(vm.findall(built))), 1)
        freebsd = re.compile(r"^  FREEBSD: '([0-9.]+)'$", re.M)
        self.assertEqual(freebsd.findall(again), freebsd.findall(built))
        self.assertEqual(len(freebsd.findall(built)), 1)
        # the plan builds each entry in that release, and fetches its set from that mirror
        self.assertIn('--freebsd "${FREEBSD}"', again)
        self.assertEqual(re.findall(r'^  MIRROR: (\S+)$', built, re.M), [reproduce.MIRROR])
        pin = re.compile(r"^  TOOLCHAIN: '([0-9a-f]*)'$", re.M)
        self.assertEqual(len(pin.findall(again)), 1)
        if pin.findall(built):
            self.assertEqual(pin.findall(again), pin.findall(built))


class GetTriesAgain(unittest.TestCase):
    """get(): a failure that passes is tried again, any other refused at once - without the network."""

    URL = 'https://github.com/AbdelmonemAwad/os-xgs-npu/releases/download/modules-20261218T215109Z/modules.json.sig'

    class Answer(io.BytesIO):
        """What urlopen gives: the body, and the bytes the server announced but did not send."""

        def __init__(self, body, short=None):
            super().__init__(body)
            self.body, self.length = body, short

    def setUp(self):
        self.calls, self.sleeps = [], []
        self.urlopen, self.sleep = reproduce.urllib.request.urlopen, reproduce.time.sleep
        reproduce.time.sleep = self.sleeps.append

    def tearDown(self):
        reproduce.urllib.request.urlopen, reproduce.time.sleep = self.urlopen, self.sleep

    def answers(self, *results):
        """urlopen gives each result in turn, the last one from then on: an exception is raised, bytes are the
        body read, an Answer is given as it is."""
        results = list(results)

        def urlopen(request, timeout=None):
            self.calls.append(request.full_url)
            result = results.pop(0) if len(results) > 1 else results[0]
            if isinstance(result, Exception):
                raise result
            if isinstance(result, self.Answer):
                return self.Answer(result.body, result.length)      # a new one each time: the last was closed
            return self.Answer(result)
        reproduce.urllib.request.urlopen = urlopen

    def http(self, code):
        return urllib.error.HTTPError(self.URL, code, 'status %d' % code, {}, None)

    def refused(self, limit=1024):
        with self.assertRaises(reproduce.Refused) as refused:
            reproduce.get(self.URL, limit)
        return str(refused.exception)

    def test_a_handshake_that_times_out_twice(self):
        self.answers(urllib.error.URLError(socket.timeout('_ssl.c:1063: The handshake operation timed out')),
                     socket.timeout('timed out'), b'signature')
        self.assertEqual(reproduce.get(self.URL, 1024), b'signature')
        self.assertEqual((len(self.calls), self.sleeps), (3, [5, 15]))

    def test_a_502_then_the_body(self):
        self.answers(self.http(502), b'signature')
        self.assertEqual(reproduce.get(self.URL, 1024), b'signature')
        self.assertEqual((len(self.calls), self.sleeps), (2, [5]))

    def test_an_answer_cut_short(self):
        # in its chunks, urllib raises; with a length given, it returns what came
        self.answers(http.client.IncompleteRead(b'sig'), self.Answer(b'sig', short=6), b'signature')
        self.assertEqual(reproduce.get(self.URL, 1024), b'signature')
        self.assertEqual((len(self.calls), self.sleeps), (3, [5, 15]))

    def test_an_answer_cut_short_three_times(self):
        self.answers(self.Answer(b'sig', short=6))
        self.assertIn('the answer ended 6 bytes short (tried 3 times)', self.refused())
        self.assertEqual(len(self.calls), 3)

    def test_a_404_is_refused_at_once(self):
        self.answers(self.http(404))
        self.assertNotIn('tried', self.refused())
        self.assertEqual((len(self.calls), self.sleeps), (1, []))

    def test_a_503_three_times(self):
        self.answers(self.http(503))
        message = self.refused()
        self.assertIn(self.URL, message)
        self.assertIn('tried 3 times', message)
        self.assertEqual((len(self.calls), self.sleeps), (3, [5, 15]))

    def test_a_body_over_the_limit_is_not_tried_again(self):
        # as a real answer of 100 bytes holds after read(11): the size is checked before the length left
        self.answers(self.Answer(b'x' * 11, short=89))
        self.assertIn('larger than expected', self.refused(limit=10))
        self.assertEqual(len(self.calls), 1)


if __name__ == '__main__':
    if not shutil.which('openssl') or not shutil.which('git'):
        sys.exit('openssl and git are needed')
    unittest.main(verbosity=2)
