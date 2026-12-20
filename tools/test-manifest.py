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
"""install/manifest.sh, the record install.sh keeps of what it copied (#1245), run in a made-up root: the
manifest lists the files the install copied from its tree and nothing else that lies in the plugin's
folders; manifest.sources says where each came from; the next install, from a tree that does not ship
one of them - a release put back over a newer tree - moves it aside before it copies anything, and says
so, and leaves a file it never wrote; an installation from before manifest.sources is named and not
touched, with the cron jobs and configd actions by the plugin's names that its list did not have; the
five newest sets are kept; a tree older than the installation it replaces is said. And the problem
reporter names a file in the plugin's folders, or a cron job, hook or configd action by its names, that
the installer did not write, once the manifest is the installer's own list; install.sh and uninstall.sh
carry the calls.

Nothing outside a temporary directory is read or written. install(1) is the runner's, and sha256(1),
FreeBSD's, a stand-in that prints what `sha256 -r` prints.

    python3 tools/test-manifest.py
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
MANIFEST_SH = os.path.join(TOP, 'install', 'manifest.sh')
INSTALL = os.path.join(TOP, 'install', 'install.sh')
UNINSTALL = os.path.join(TOP, 'install', 'uninstall.sh')
REPORTER = os.path.join(TOP, 'src', 'opnsense', 'scripts', 'xgs', 'reporter.py')

SHA256 = '''#!PYTHON
import hashlib, sys
for name in sys.argv[2:] if sys.argv[1:2] == ['-r'] else sys.argv[1:]:
    with open(name, 'rb') as handle:
        print(hashlib.sha256(handle.read()).hexdigest() + ' ' + name)
'''.replace('PYTHON', sys.executable)

# Two trees of the plugin, made up: the newer one ships a cron job, a script and a model migration the
# older one does not, as the voucher work's tree did on 2026-12-01.
OLDER = {
    'src/opnsense/scripts/xgs/status.py': 'status 1\n',
    'src/opnsense/scripts/xgs/apply.php': 'apply 1\n',
    'src/opnsense/scripts/xgs/release-keys/key-a.pub': 'key a\n',
    'src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php': 'm130\n',
    'src/etc/cron.d/xgs-lists': '* * * * * lists\n',
    'install/kernel-follow.sh': 'follow\n',
    'CHANGELOG.md': 'changes\n',
}
NEWER = dict(OLDER, **{
    'src/opnsense/scripts/xgs/status.py': 'status 2\n',
    'src/opnsense/scripts/xgs/voucher.py': 'voucher\n',
    'src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_4_0.php': 'm140\n',
    'src/etc/cron.d/xgs-voucher': '* * * * * voucher\n',
})
EXTRAS = ('opnsense/scripts/xgs/voucher.py', 'opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_4_0.php',
          'etc/cron.d/xgs-voucher')

# The steps of an install as install.sh takes them, on the made-up tree: the set-aside first, the copies
# (into a directory and to a name, a key set written beside its place and renamed over it, a file from
# install/, data under share/os-xgs-npu, a file from outside the tree, one copied and taken away again),
# the older-tree check, the manifest last.
STEPS = r'''
set -e
. "${MANIFEST_SH}"
manifest_begin
manifest_set_aside
X="${PREFIX}/opnsense/scripts/xgs"
install -d -m 0755 "${X}" "${PREFIX}/etc/cron.d" "${PREFIX}/opnsense/scripts/octep" \
    "${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Migrations" "${PREFIX}/share/os-xgs-npu"
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/status.py" "${SRC}/src/opnsense/scripts/xgs/apply.php" "${X}/"
if [ -f "${SRC}/src/opnsense/scripts/xgs/voucher.py" ]; then
    install -p -m 0755 "${SRC}/src/opnsense/scripts/xgs/voucher.py" "${X}/voucher.py"
fi
for f in "${SRC}"/src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/*.php; do
    install -m 0644 "${f}" "${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Migrations/"
done
for f in "${SRC}"/src/etc/cron.d/*; do
    install -m 0644 "${f}" "${PREFIX}/etc/cron.d/${f##*/}"
done
KEYS="${X}/release-keys"
rm -rf "${KEYS}.new"
install -d -m 0755 "${KEYS}.new"
install -m 0644 "${SRC}"/src/opnsense/scripts/xgs/release-keys/*.pub "${KEYS}.new/"
if [ -d "${KEYS}" ]; then rm -rf "${KEYS}"; fi
mv "${KEYS}.new" "${KEYS}"
manifest_moved "${KEYS}.new" "${KEYS}"
install -m 0755 "${SRC}/install/kernel-follow.sh" "${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"
install -m 0644 "${SRC}/CHANGELOG.md" "${PREFIX}/share/os-xgs-npu/CHANGELOG.md"
install -m 0755 "${OUTSIDE}" "${X}/built-here"
install -m 0644 "${SRC}/CHANGELOG.md" "${X}/gone"
rm -f "${X}/gone"
manifest_older "${RDATE}"
manifest_finish
echo "install ended"
'''


class Manifest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.realpath(self.tmp.name)
        self.root = os.path.join(self.dir, 'root')
        self.prefix = os.path.join(self.root, 'usr', 'local')
        self.aside = os.path.join(self.root, 'var', 'db', 'os-xgs-npu', 'set-aside')
        self.bin = os.path.join(self.dir, 'bin')
        os.makedirs(self.bin)
        with open(os.path.join(self.bin, 'sha256'), 'w', encoding='utf-8') as f:
            f.write(SHA256)
        os.chmod(os.path.join(self.bin, 'sha256'), 0o755)
        self.outside = os.path.join(self.dir, 'built-here')
        with open(self.outside, 'w', encoding='utf-8') as f:
            f.write('built\n')

    def tearDown(self):
        self.tmp.cleanup()

    def tree(self, name, files):
        top = os.path.join(self.dir, name)
        for rel, text in files.items():
            p = os.path.join(top, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        return top

    def install(self, src, date='2026-12-01T10:00:00+00:00', steps=STEPS):
        env = dict(os.environ, PATH=self.bin + os.pathsep + os.environ['PATH'], SRC=src, PREFIX=self.prefix,
                   ASIDE_ROOT=self.aside, PYTHON=sys.executable, MANIFEST_SH=MANIFEST_SH, OUTSIDE=self.outside,
                   RDATE=date, TMPDIR=self.dir)
        run = subprocess.run(['sh', '-c', steps], capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('install ended', run.stdout)
        return run.stdout

    def at(self, rel):
        return os.path.join(self.prefix, rel)

    def manifest(self):
        with open(self.at('share/os-xgs-npu/manifest.sha256'), encoding='utf-8') as f:
            lines = [line.split(' ', 1) for line in f.read().splitlines() if line.strip()]
        return {name: digest for digest, name in lines}

    def sources(self):
        with open(self.at('share/os-xgs-npu/manifest.sources'), encoding='utf-8') as f:
            return dict(line.split('\t') for line in f.read().splitlines())

    def written(self):
        return {
            self.at('opnsense/scripts/xgs/status.py'): 'src/opnsense/scripts/xgs/status.py',
            self.at('opnsense/scripts/xgs/apply.php'): 'src/opnsense/scripts/xgs/apply.php',
            self.at('opnsense/scripts/xgs/release-keys/key-a.pub'): 'src/opnsense/scripts/xgs/release-keys/key-a.pub',
            self.at('opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php'):
                'src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php',
            self.at('etc/cron.d/xgs-lists'): 'src/etc/cron.d/xgs-lists',
            self.at('opnsense/scripts/octep/kernel-follow.sh'): 'install/kernel-follow.sh',
        }

    def test_first_install_lists_what_it_copied(self):
        out = self.install(self.tree('older', OLDER))
        self.assertNotIn('== set aside', out)
        self.assertNotIn('kept no record', out)
        self.assertEqual(self.sources(), self.written())
        manifest = self.manifest()
        self.assertEqual(set(manifest), set(self.written()))
        for name, digest in manifest.items():
            with open(name, 'rb') as f:
                self.assertEqual(digest, hashlib.sha256(f.read()).hexdigest(), name)
        # not listed: the plugin's data under share/os-xgs-npu, a file from outside the tree, one taken
        # away again, the key set's name while it was being written
        self.assertTrue(os.path.exists(self.at('opnsense/scripts/xgs/built-here')))
        self.assertTrue(os.path.exists(self.at('share/os-xgs-npu/CHANGELOG.md')))
        self.assertFalse(any('.new/' in name for name in manifest))

    def test_older_tree_sets_the_newer_ones_files_aside(self):
        self.install(self.tree('newer', NEWER), date='2026-12-01T20:00:00+00:00')
        for rel in EXTRAS:
            self.assertTrue(os.path.exists(self.at(rel)), rel)
            self.assertIn(self.at(rel), self.manifest())
        # a copy made by hand in a folder of the plugin, which no installer wrote
        backup = self.at('opnsense/scripts/xgs/status.py.bak')
        with open(backup, 'w', encoding='utf-8') as f:
            f.write('kept by hand\n')
        self.write_installed('2026-12-01T20:00:00+00:00')

        out = self.install(self.tree('older', OLDER), date='2026-12-01T10:00:00+00:00')

        self.assertIn('== set aside, in %s/' % self.aside, out)
        sets = os.listdir(self.aside)
        self.assertEqual(len(sets), 1)
        self.assertRegex(sets[0], r'^\d{8}T\d{6}Z$')
        for rel in EXTRAS:
            self.assertFalse(os.path.exists(self.at(rel)), rel)
            kept = os.path.join(self.aside, sets[0]) + self.at(rel)
            self.assertTrue(os.path.isfile(kept), kept)
            self.assertIn('   %s (from src/%s)' % (self.at(rel), rel), out)
        with open(os.path.join(self.aside, sets[0]) + self.at('etc/cron.d/xgs-voucher'), encoding='utf-8') as f:
            self.assertEqual(f.read(), NEWER['src/etc/cron.d/xgs-voucher'])
        # what the older tree ships is its own again, and the copy made by hand is where it was
        with open(self.at('opnsense/scripts/xgs/status.py'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'status 1\n')
        self.assertTrue(os.path.exists(backup))
        self.assertEqual(set(self.manifest()), set(self.written()))
        self.assertRegex(out, r'NOTE: this tree, of 2026-12-01T10:00:00\+00:00, is older than the installation it '
                              r'replaces, v9\.9\.9 of 2026-12-01T20:00:00\+00:00')
        # and the next install from the same tree has nothing to set aside
        again = self.install(self.tree('older', OLDER), date='2026-12-01T10:00:00+00:00')
        self.assertNotIn('== set aside', again)

    def write_installed(self, date):
        os.makedirs(self.at('share/os-xgs-npu'), exist_ok=True)
        with open(self.at('share/os-xgs-npu/installed.json'), 'w', encoding='utf-8') as f:
            json.dump({'commit': 'a' * 40, 'date': date, 'source': 'git', 'release': 'v9.9.9'}, f)

    def test_newer_or_same_tree_says_nothing_of_age(self):
        src = self.tree('older', OLDER)
        self.write_installed('2026-12-01T10:00:00+04:00')
        self.assertNotIn('is older than', self.install(src, date='2026-12-01T06:00:00+00:00'))
        self.assertNotIn('is older than', self.install(src, date='2026-12-02T00:00:00Z'))
        with open(self.at('share/os-xgs-npu/installed.json'), 'w', encoding='utf-8') as f:
            f.write('not json')
        self.assertNotIn('is older than', self.install(src, date='2026-12-01T06:00:00+00:00'))
        self.write_installed('2026-12-01T10:00:00+04:00')
        self.assertIn('is older than', self.install(src, date='2026-12-01T05:59:59+00:00'))

    def test_an_installation_without_sources_is_named_not_moved(self):
        src = self.tree('older', OLDER)
        legacy = {
            'opnsense/scripts/xgs/status.py': 'status 0\n',             # this tree's
            'opnsense/scripts/xgs/voucher.py': 'voucher\n',             # not this tree's
            'opnsense/scripts/xgs/status.py.bak': 'by hand\n',          # not this tree's
            'opnsense/scripts/xgs/__pycache__/status.cpython-313.pyc': 'x',
            'opnsense/scripts/xgs/release-keys/key-old.pub': 'old key\n',
            'opnsense/scripts/octep/kernel-follow.sh': 'follow 0\n',    # from install/
            'etc/rc.syshook.d/start/00-xgs-image-firstboot': 'image\n',  # an image's, in the old list
        }
        # not in the old list, which had no cron job and of the configd actions only actions_xgs.conf: a
        # newer tree's cron job and action, and this tree's own cron job and action
        unlisted = {
            'etc/cron.d/xgs-voucher': '* * * * * voucher\n',                         # not this tree's
            'opnsense/service/conf/actions.d/actions_xgs_voucher.conf': '[v]\n',     # not this tree's
            'etc/cron.d/xgs-lists': '* * * * * lists 0\n',                           # this tree's
            'etc/cron.d/fanctl': '* * * * * fan\n',                                  # another plugin's
        }
        for rel, text in list(legacy.items()) + list(unlisted.items()):
            p = self.at(rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
        os.makedirs(self.at('share/os-xgs-npu'), exist_ok=True)
        with open(self.at('share/os-xgs-npu/manifest.sha256'), 'w', encoding='utf-8') as f:
            for rel in sorted(legacy):
                f.write('%s %s\n' % ('0' * 64, self.at(rel)))
            f.write('%s %s\n' % ('0' * 64, self.at('opnsense/scripts/xgs/gone-already.py')))
        out = self.install(src)
        self.assertIn('kept no record of where its files came from: these 5 files of the plugin are not this '
                      'tree\'s, and are left as they are', out)
        left = ('opnsense/scripts/xgs/voucher.py', 'opnsense/scripts/xgs/status.py.bak',
                'etc/rc.syshook.d/start/00-xgs-image-firstboot', 'etc/cron.d/xgs-voucher',
                'opnsense/service/conf/actions.d/actions_xgs_voucher.conf')
        named = [line.strip() for line in out.splitlines() if line.startswith('   %s' % self.prefix)]
        self.assertEqual(sorted(named), sorted(self.at(rel) for rel in left))
        self.assertFalse(os.path.exists(self.aside))
        for rel in left + ('etc/cron.d/fanctl',):
            self.assertTrue(os.path.exists(self.at(rel)), rel)
        self.assertEqual(set(self.manifest()), set(self.written()))

    def test_five_sets_kept(self):
        for n in range(6):
            os.makedirs(os.path.join(self.aside, '2026010%dT000000Z' % (n + 1), 'x'))
        self.install(self.tree('newer', NEWER))
        self.install(self.tree('older', OLDER))
        sets = sorted(os.listdir(self.aside))
        self.assertEqual(len(sets), 5)
        self.assertNotIn('20260101T000000Z', sets)
        self.assertNotIn('20260102T000000Z', sets)
        self.assertTrue(sets[-1].startswith('20'))
        self.assertGreater(sets[-1], '20260106T000000Z')

    def test_a_failed_copy_fails_and_notes_nothing(self):
        steps = r'''
set -e
. "${MANIFEST_SH}"
manifest_begin
install -d -m 0755 "${PREFIX}/opnsense/scripts/xgs"
if install -m 0644 "${SRC}/no-such-file" "${PREFIX}/opnsense/scripts/xgs/x"; then echo "copied"; fi
install -m 0644 "${SRC}/CHANGELOG.md" "${PREFIX}/opnsense/scripts/xgs/y"
manifest_finish
echo "install ended"
'''
        out = self.install(self.tree('older', OLDER), steps=steps)
        self.assertNotIn('copied', out)
        self.assertEqual(self.sources(), {self.at('opnsense/scripts/xgs/y'): 'CHANGELOG.md'})

    def test_the_reporter_names_files_the_installer_did_not_write(self):
        self.install(self.tree('older', OLDER))
        # the manifest as it reads on an appliance: the paths without the made-up root
        p = self.at('share/os-xgs-npu/manifest.sha256')
        with open(p, encoding='utf-8') as f:
            text = f.read().replace(self.root, '')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
        with open(self.at('opnsense/scripts/xgs/status.py.bak'), 'w', encoding='utf-8') as f:
            f.write('by hand\n')
        os.makedirs(self.at('opnsense/scripts/xgs/__pycache__'))
        with open(self.at('opnsense/scripts/xgs/__pycache__/status.cpython-313.pyc'), 'w') as f:
            f.write('x')
        with open(self.at('opnsense/scripts/xgs/apply.php'), 'a', encoding='utf-8') as f:
            f.write('changed\n')
        os.remove(self.at('etc/cron.d/xgs-lists'))
        reporter = self.reporter()
        got = reporter.modified_files()
        self.assertIn('/usr/local/opnsense/scripts/xgs/apply.php', got)
        self.assertIn('/usr/local/etc/cron.d/xgs-lists (missing)', got)
        self.assertIn('/usr/local/opnsense/scripts/xgs/status.py.bak (not from the installer)', got)
        self.assertIn('/usr/local/opnsense/scripts/xgs/built-here (not from the installer)', got)
        self.assertFalse([name for name in got if 'pycache' in name or 'status.py ' in name], got)
        # the leftovers that run, among the system's own files, by the plugin's names: a cron job, a hook,
        # a configd action; not another plugin's, nor the XGS image's first-boot hook
        for rel in ('etc/cron.d/xgs-voucher', 'etc/cron.d/fanctl', 'etc/rc.syshook.d/start/75-xgs-voucher',
                    'etc/rc.syshook.d/early/09-npuep-lab', 'etc/rc.syshook.d/start/00-xgs-image-firstboot',
                    'etc/rc.syshook.d/start/50-fanctl', 'opnsense/service/conf/actions.d/actions_xgs_voucher.conf',
                    'opnsense/service/conf/actions.d/actions_fanctl.conf'):
            os.makedirs(os.path.dirname(self.at(rel)), exist_ok=True)
            with open(self.at(rel), 'w', encoding='utf-8') as f:
                f.write('x\n')
        got = reporter.modified_files()
        others = [name for name in got if name.endswith(' (not from the installer)')]
        for rel in ('etc/cron.d/xgs-voucher', 'etc/rc.syshook.d/start/75-xgs-voucher',
                    'etc/rc.syshook.d/early/09-npuep-lab', 'opnsense/service/conf/actions.d/actions_xgs_voucher.conf'):
            self.assertIn('/usr/local/%s (not from the installer)' % rel, others)
        for rel in ('etc/cron.d/xgs-lists', 'etc/cron.d/fanctl', 'etc/rc.syshook.d/start/00-xgs-image-firstboot',
                    'etc/rc.syshook.d/start/50-fanctl', 'opnsense/service/conf/actions.d/actions_fanctl.conf'):
            self.assertFalse([name for name in others if name.startswith('/usr/local/%s ' % rel)], others)
        self.assertEqual(len(others), len(set(others)))
        for rel in ('etc/cron.d/xgs-voucher', 'etc/rc.syshook.d/start/75-xgs-voucher',
                    'etc/rc.syshook.d/early/09-npuep-lab', 'opnsense/service/conf/actions.d/actions_xgs_voucher.conf'):
            os.remove(self.at(rel))
        # twenty named, and the rest counted
        for n in range(25):
            with open(self.at('opnsense/scripts/xgs/extra-%02d' % n), 'w') as f:
                f.write('x')
        got = reporter.modified_files()
        self.assertEqual(len([name for name in got if name.endswith('(not from the installer)')]), 20)
        self.assertIn('and 7 more not from the installer', got)
        # a manifest from before manifest.sources was every file in the folders: none named as not written
        os.remove(self.at('share/os-xgs-npu/manifest.sources'))
        self.assertFalse([name for name in reporter.modified_files() if 'not from the installer' in name])

    def reporter(self):
        os.environ['XGS_REPORT_ROOT'] = self.root
        try:
            spec = importlib.util.spec_from_file_location('reporter_manifest', REPORTER)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        finally:
            del os.environ['XGS_REPORT_ROOT']
        return module


class Wiring(unittest.TestCase):

    def test_install_sh(self):
        with open(INSTALL, encoding='utf-8') as f:
            text = f.read()
        source = text.index('. "${SRC}/install/manifest.sh"')
        begin = text.index('\nmanifest_begin\n')
        aside = text.index('\nmanifest_set_aside\n')
        first_copy = re.search(r'^\s*install -m ', text, re.M).start()
        self.assertTrue(source < begin < aside < first_copy, (source, begin, aside, first_copy))
        # before the board is known nothing is set aside: the board's checks end the run first
        self.assertLess(text.index('BOARD=$(/bin/sh'), source)
        keys = text.index('mv "${KEYS}.new" "${KEYS}"\n')
        self.assertEqual(text.index('manifest_moved "${KEYS}.new" "${KEYS}"'), keys + len('mv "${KEYS}.new" "${KEYS}"\n'))
        self.assertLess(text.index('echo "   this install:'), text.index('manifest_older "${RDATE}"'))
        finish = text.index('\nmanifest_finish\n')
        self.assertLess(finish, text.index('installed.json.new'))
        self.assertLess(text.rindex('run_migrations.php'), finish)
        self.assertGreater(text.index('run_migrations.php'), aside)
        self.assertNotRegex(text, r'xargs sha256 -r > "\$\{PREFIX\}/share/os-xgs-npu/manifest\.sha256"')

    def test_uninstall_sh(self):
        with open(UNINSTALL, encoding='utf-8') as f:
            text = f.read()
        # under ${DESTDIR}, empty but for a staged install
        self.assertIn('"${DESTDIR}${PREFIX}/share/os-xgs-npu/manifest.sources"', text)
        self.assertIn('rm -rf "${DESTDIR}/var/db/os-xgs-npu/set-aside"', text)


if __name__ == '__main__':
    unittest.main()
