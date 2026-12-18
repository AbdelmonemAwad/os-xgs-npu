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
"""install/install.sh and install/uninstall.sh staged (DESTDIR), run whole in a made-up root, for each
family: every file written under DESTDIR and nowhere else, nothing run on the machine - no service, no
configctl, no php, no python3 of the plugin's, no module built or loaded - the lists of what was
installed naming each file as it lies on the appliance, and the steps left named at the end; the C
tools built with CC, CPPFLAGS, CFLAGS and LDFLAGS and not run, and with `cc -O` where none is given;
the uninstall of a staged install taking it away again. And an install on the machine itself still
asks for root.

The scripts are copied with every path they name under /boot, /conf, /tmp, /usr/local and /var moved
under a "machine" directory, which is filled first and read again after: it must not change. The
commands that act on a running system are stand-ins that note each call; install(1), sed -i '' and
sha256 are stand-ins with FreeBSD's options; and rm, rmdir, mv, mkdir, cp, chmod and install refuse a
path outside the temporary directory, so a path this does not move stops the run instead of touching
the machine it runs on.

    python3 tools/test-destdir.py
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
PARTS = ('src', 'install', 'contrib', 'kernel-sources', 'tools/sensors', 'tools/statusled', 'tools/tacacs',
         'CHANGELOG.md')
SERIAL = {'octeontx': 'XYZAMDA0202-000412345678', 'armada': 'XYZAMDA0201-000312345678'}
# commands by their full path that act on the running system: noted, and answered with a failure
COMMANDS = ('/usr/sbin/service', '/usr/sbin/daemon', '/usr/sbin/pciconf', '/sbin/ifconfig', '/sbin/nextboot',
            '/usr/local/sbin/configctl', '/usr/local/bin/php', '/usr/local/bin/python3', '/bin/kenv')
MOVED = re.compile(r'(?<![\w.}$/:-])(?:(?P<cmd>%s)(?![\w.-])|(?P<data>/boot/|/conf/|/tmp/|/var/|/usr/local/))'
                   % '|'.join(re.escape(c) for c in COMMANDS))
ON_PATH = ('kldstat', 'kldload', 'sysctl', 'host', 'timeout', 'uname')
# every path a script names under ${PREFIX}, /boot, /conf, /tmp, /usr/local and /var, read from its own
# lines with ${DESTDIR} taken off: the machine is given each one, so a line that misses ${DESTDIR}
# changes the machine and is found
NAMED = re.compile(r'"\$\{PREFIX\}(/[\w./+-]*)|(?<![\w.}$/:-])((?:/usr/local|/boot|/conf|/tmp|/var)/[\w./+-]*)')


def left_steps(family):
    """Every step a staged install leaves for the appliance, in its order. Each is the gate
    (on_this_machine) around something run on the machine, and the whole list is compared: a gate taken
    away is found even where what it guards is one of the plugin's own scripts under ${PREFIX}, which
    the machine this runs on does not have, so that running it fails unseen."""
    armada = family == 'armada'
    return (["an image's eMMC pieces settled",
             'the status light lit green' if armada else 'the sensors read once',
             "the host's hardware watchdog armed (watchdog.sh start)",
             "the Captive Portal's accounting overlay synced (cp_overlay.py sync)",
             "the model's migrations run (run_migrations.php OPNsense/XGS)",
             "the family's plugins told the XGS section is here (place-menu.sh)",
             'devd restarted', 'configd restarted',
             "syslog-ng's configuration written and syslog restarted",
             "the Intrusion Detection's templates written",
             "the boot screen's lines in rc, its loader setting and its boot menu entry (bootscreen.py ensure)",
             "the coprocessor's console logger started again (console_log.py)",
             "the coprocessor's watchdog feeder started again (feeder.py)",
             "the coprocessor's clock set (npu-clock.sh)",
             "the firewall's rules loaded again and the coprocessor's log forwarder told (npu-log.sh)",
             "OPNsense's crontab written again, with the plugin's jobs",
             "the appliance's settings in OPNsense's own pages (defaults.php)"]
            + (['the management link mvmgmt0 assigned (mgmt-link.sh assign; the early hook does it at the '
                'first boot that has it)'] if armada else [])
            + ["the eMMC controller's driver laid down or taken away, by what the appliance's PCI bus has"]
            + (["the bridged front ports' path costs set (bridge-pathcost.sh)"] if armada else [])
            + ["the driver built against the appliance's kernel and put in /boot/modules (the kernel follower)"]
            + (['hidraw loaded', 'superio loaded'] if armada else [])
            + ['the record of what is installed written (share/os-xgs-npu/installed.json), once the driver is'])

GUARD = r'''#!/bin/sh
# %(name)s, refusing a path outside %(allowed)s
for a in "$@"; do
    case "$a" in
    -*|[0-9][0-9][0-9][0-9]|[0-9][0-9][0-9]|'') ;;
    /*) case "$a" in "%(allowed)s"/*|"%(src)s"/*) ;; *) echo "refused: %(name)s $*" >&2; exit 1 ;; esac ;;
    esac
done
exec %(real)s "$@"
'''

# install(1) as FreeBSD has it, as far as install.sh uses it: -d, -m <mode>, -S, -p, -C; the last
# operand is where to, a directory or a name; everything written is under the temporary directory
INSTALL = r'''#!%(python)s
import os, shutil, sys
args, mode, d, ops = sys.argv[1:], None, False, []
i = 0
while i < len(args):
    a = args[i]
    if a == '-m':
        mode = int(args[i + 1], 8); i += 2; continue
    if a == '-d':
        d = True
    elif a in ('-S', '-p', '-C', '-c'):
        pass
    elif a.startswith('-'):
        sys.exit('install: option %%s not stood in for' %% a)
    else:
        ops.append(a)
    i += 1
targets = ops if d else ops[-1:]
for t in targets:
    if not os.path.abspath(t).startswith('%(allowed)s/'):
        sys.exit('refused: install %%s' %% ' '.join(args))
if d:
    for t in ops:
        os.makedirs(t, exist_ok=True)
        if mode is not None:
            os.chmod(t, mode)
    sys.exit(0)
*srcs, to = ops
for s in srcs:
    if not os.path.isfile(s):
        sys.exit('install: %%s: No such file or directory' %% s)
    dest = os.path.join(to, os.path.basename(s)) if os.path.isdir(to) else to
    shutil.copyfile(s, dest + '.tmp')
    os.replace(dest + '.tmp', dest)
    if mode is not None:
        os.chmod(dest, mode)
'''

# sed -i '' as FreeBSD's: in place, no backup, and only under the temporary directory
SED = r'''#!/bin/sh
if [ "$1" = -i ] && [ "$2" = '' ]; then
    script=$3
    shift 3
    for a in "$@"; do
        case "$a" in "%(allowed)s"/*) ;; *) echo "refused: sed -i $script $*" >&2; exit 1 ;; esac
    done
    exec %(real)s -i "$script" "$@"
fi
exec %(real)s "$@"
'''

SHA256 = r'''#!%(python)s
import hashlib, sys
args = sys.argv[1:]
quiet = '-q' in args
for name in [a for a in args if a not in ('-q', '-r')]:
    with open(name, 'rb') as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    print(digest if quiet else digest + ' ' + name)
'''

# a compiler that notes what it was given and writes, as its output, a tool that notes being run
CC = r'''#!/bin/sh
printf '%%s\n' "$*" >> "%(log)s"
out=
while [ $# -gt 0 ]; do
    if [ "$1" = -o ]; then out=$2; shift; fi
    shift
done
printf '#!/bin/sh\necho "ran $0 $*" >> "%(ran)s"\n' > "$out"
'''

NOTE = '#!/bin/sh\nprintf "%%s\\n" "%(name)s $*" >> "%(log)s"\nexit 1\n'


class Staged(unittest.TestCase):

    def setUp(self):
        # the tree and the stand-ins once; the machine, the stage and the notes for each test
        for p in (self.machine, self.dest):
            if os.path.exists(p):
                shutil.rmtree(p)
        for name in ('calls', 'compiled', 'ran'):
            open(self.path(name), 'w').close()
        # the machine as it stands, before: it must be the same after
        for rel in ('boot/loader.conf.local', 'boot/modules/octep.ko', 'var/db/os-xgs-npu/kernel-follow.said',
                    'usr/local/opnsense/scripts/xgs/status.py', 'var/lib/php/tmp/opnsense_menu_cache.xml',
                    'tmp/opnsense_menu_cache.xml', 'conf/os-xgs-npu-assign', 'var/run/octep-follow.armed',
                    'usr/local/etc/suricata/conf.d/xgs-inspector.yaml'):
            self.write(os.path.join(self.machine, rel), 'the machine\'s own %s\n' % rel)
        self.before = self.snapshot(self.machine)

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = os.path.realpath(cls.tmp.name)
        cls.tree = cls.path('tree')
        cls.machine = cls.path('machine')
        cls.dest = cls.path('stage')
        cls.bin = cls.path('bin')
        cls.calls = cls.path('calls')
        cls.compiled = cls.path('compiled')
        cls.ran = cls.path('ran')
        os.makedirs(cls.bin)
        for part in PARTS:
            src = os.path.join(TOP, part)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(cls.tree, part), ignore=shutil.ignore_patterns('__pycache__'))
            else:
                os.makedirs(os.path.dirname(os.path.join(cls.tree, part)), exist_ok=True)
                shutil.copyfile(src, os.path.join(cls.tree, part))
        stand_in = {c: os.path.join(cls.bin, 'abs' + c.replace('/', '_')) for c in COMMANDS}
        for c, p in stand_in.items():
            cls.write(p, NOTE % {'name': c, 'log': cls.calls}, 0o755)
        for rel in ('install/install.sh', 'install/uninstall.sh', 'install/manifest.sh'):
            p = os.path.join(cls.tree, rel)
            with open(p, encoding='utf-8') as f:
                text = f.read()
            text = MOVED.sub(lambda m: stand_in[m.group('cmd')] if m.group('cmd') else cls.machine + m.group('data'),
                             text)
            cls.write(p, text)
        cls.source = cls.snapshot(cls.tree)
        for name in ('rm', 'rmdir', 'mv', 'mkdir', 'cp', 'chmod', 'ln', 'touch'):
            cls.write(os.path.join(cls.bin, name),
                      GUARD % {'name': name, 'allowed': cls.dir, 'src': cls.tree, 'real': shutil.which(name)}, 0o755)
        cls.write(os.path.join(cls.bin, 'install'), INSTALL % {'python': sys.executable, 'allowed': cls.dir}, 0o755)
        cls.write(os.path.join(cls.bin, 'sed'), SED % {'allowed': cls.dir, 'real': shutil.which('sed')}, 0o755)
        cls.write(os.path.join(cls.bin, 'sha256'), SHA256 % {'python': sys.executable}, 0o755)
        cls.write(os.path.join(cls.bin, 'xcc'), CC % {'log': cls.compiled, 'ran': cls.ran}, 0o755)
        cls.write(os.path.join(cls.bin, 'cc'), CC % {'log': cls.compiled, 'ran': cls.ran}, 0o755)
        cls.write(os.path.join(cls.bin, 'id'), '#!/bin/sh\necho 1000\n', 0o755)
        for name in ON_PATH:
            cls.write(os.path.join(cls.bin, name), NOTE % {'name': name, 'log': cls.calls}, 0o755)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def path(cls, *rel):
        return os.path.join(cls.dir, *rel)

    @staticmethod
    def write(p, text, mode=None):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        if mode:
            os.chmod(p, mode)

    @staticmethod
    def snapshot(top):
        found = {}
        for d, dirs, files in os.walk(top):
            for name in dirs:
                found[os.path.relpath(os.path.join(d, name), top) + '/'] = 'a directory'
            for name in files:
                p = os.path.join(d, name)
                with open(p, 'rb') as f:
                    found[os.path.relpath(p, top)] = hashlib.sha256(f.read()).hexdigest()
        return found

    def installed_machine(self, *scripts):
        """The machine as an appliance with the plugin installed: every path the scripts name is there,
        a directory where another path lies under it and a file otherwise. Read again as the before."""
        named = set()
        for script in scripts:
            with open(os.path.join(TOP, 'install', script), encoding='utf-8') as f:
                text = f.read().replace('${DESTDIR}', '')
            for line in text.split('\n'):
                if line.lstrip().startswith('#'):
                    continue
                for m in NAMED.finditer(line):
                    p = ('/usr/local' + m.group(1) if m.group(1) is not None else m.group(2)).rstrip('./')
                    if p and p not in COMMANDS:
                        named.add(p)
        for p in sorted(named):
            here = self.machine + p
            if any(q.startswith(p + '/') for q in named):
                os.makedirs(here, exist_ok=True)
            elif not os.path.exists(here):
                self.write(here, 'the machine\'s own %s\n' % p)
        self.before = self.snapshot(self.machine)
        return named

    def run_script(self, script, family='octeontx', status=0, **extra):
        env = {k: v for k, v in os.environ.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE', 'DESTDIR', 'CC',
                                                                 'CFLAGS', 'CPPFLAGS', 'LDFLAGS', 'PREFIX')}
        env.update(PATH=self.bin + os.pathsep + env.get('PATH', ''), TMPDIR=self.path(), HOME=self.path(),
                   DESTDIR=self.dest, XGS_PLANAR_SERIAL=SERIAL[family], NOFETCH='1')
        env.update(extra)
        env = {k: v for k, v in env.items() if v is not None}
        done = subprocess.run(['/bin/sh', os.path.join(self.tree, 'install', script)], env=env,
                              capture_output=True, text=True, timeout=300)
        self.assertEqual(done.returncode, status, done.stdout + done.stderr)
        self.assertNotIn('refused:', done.stderr)
        return done.stdout

    def staged(self):
        return sorted(os.path.relpath(os.path.join(d, n), self.dest)
                      for d, _, files in os.walk(self.dest) for n in files)

    def untouched(self):
        self.assertEqual(self.snapshot(self.machine), self.before, 'the machine changed')
        self.assertEqual(self.snapshot(self.tree), self.source, 'the tree installed from changed')
        with open(self.calls, encoding='utf-8') as f:
            self.assertEqual(f.read(), '', 'run on the machine')
        with open(self.ran, encoding='utf-8') as f:
            self.assertEqual(f.read(), '', 'a tool it built was run')

    def test_every_file_under_destdir_and_nothing_run(self):
        for family in ('octeontx', 'armada'):
            with self.subTest(family=family):
                if os.path.exists(self.dest):
                    shutil.rmtree(self.dest)
                self.installed_machine('install.sh', 'uninstall.sh', 'manifest.sh')
                said = self.run_script('install.sh', family)
                self.untouched()
                staged = self.staged()
                self.assertTrue(staged)
                outside = [p for p in staged if not p.startswith('usr/local/') and p != 'boot/loader.conf.local']
                self.assertEqual(outside, [])
                self.assertTrue(os.path.isdir(os.path.join(self.dest, 'var/db/os-xgs-npu/reports')))
                at = lambda rel: os.path.exists(os.path.join(self.dest, 'usr/local', rel))
                for rel in ('etc/rc.syshook.d/early/08-octep', 'opnsense/scripts/xgs/update.py',
                            'opnsense/mvc/app/models/OPNsense/XGS/Menu/Menu.xml',
                            'opnsense/service/conf/actions.d/actions_xgs.conf', 'share/os-xgs-npu/octep/Makefile',
                            'share/os-xgs-npu/npuep/Makefile', 'opnsense/scripts/octep/kernel-follow.sh'):
                    self.assertTrue(at(rel), rel)
                armada = ('etc/rc.syshook.d/early/06-npuctl', 'etc/rc.syshook.d/early/07-npuep',
                          'opnsense/scripts/npuctl/mcp2210.py', 'etc/cron.d/npuctl')
                self.assertEqual([at(rel) for rel in armada], [family == 'armada'] * len(armada))
                # no record that the release is installed: its driver is not
                self.assertFalse(at('share/os-xgs-npu/installed.json'))
                self.assertFalse(at('share/os-xgs-npu/fchemmc'))
                loader = os.path.join(self.dest, 'boot/loader.conf.local')
                if family == 'armada':
                    with open(loader, encoding='utf-8') as f:
                        self.assertEqual(f.read(), 'hidraw_load="YES"\nsuperio_load="YES"\n')
                else:
                    self.assertFalse(os.path.exists(loader))
                self.assertIn('== staged in %s: every file, and nothing run here ==' % self.dest, said)
                end = said[said.index('== staged in'):].replace(self.machine, '')
                self.assertEqual([line[len('   - '):] for line in end.splitlines() if line.startswith('   - ')],
                                 left_steps(family))

    def test_the_lists_name_each_file_as_it_lies_on_the_appliance(self):
        self.run_script('install.sh')
        top = os.path.join(self.dest, 'usr/local/share/os-xgs-npu')
        with open(os.path.join(top, 'manifest.sources'), encoding='utf-8') as f:
            sources = dict(line.split('\t') for line in f.read().splitlines())
        with open(os.path.join(top, 'manifest.sha256'), encoding='utf-8') as f:
            digests = dict(reversed(line.split(' ', 1)) for line in f.read().splitlines())
        self.assertGreater(len(sources), 100)
        self.assertEqual(set(sources), set(digests))
        for name, digest in digests.items():
            self.assertTrue(name.startswith('/usr/local/'), name)
            with open(self.dest + name, 'rb') as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), digest, name)
        # and no file staged names the directory it was staged in
        for rel in self.staged():
            with open(os.path.join(self.dest, rel), 'rb') as f:
                self.assertNotIn(self.dest.encode(), f.read(), rel)

    def test_a_second_staging_sets_aside_in_destdir_alone(self):
        self.run_script('install.sh')
        top = os.path.join(self.dest, 'usr/local/share/os-xgs-npu')
        with open(os.path.join(top, 'manifest.sources'), 'a', encoding='utf-8') as f:
            f.write('/usr/local/opnsense/scripts/xgs/gone.py\tsrc/opnsense/scripts/xgs/gone.py\n')
        self.write(os.path.join(self.dest, 'usr/local/opnsense/scripts/xgs/gone.py'), 'a newer tree\'s\n')
        said = self.run_script('install.sh')
        self.untouched()
        aside = os.path.join(self.dest, 'var/db/os-xgs-npu/set-aside')
        (stamp,) = os.listdir(aside)
        self.assertTrue(os.path.isfile(os.path.join(aside, stamp, 'usr/local/opnsense/scripts/xgs/gone.py')))
        self.assertIn('   %s/usr/local/opnsense/scripts/xgs/gone.py (from src/opnsense/scripts/xgs/gone.py)'
                      % self.dest, said)

    def test_the_c_tools_built_with_the_given_variables_and_not_run(self):
        said = self.run_script('install.sh', CC='%s --sysroot=/nowhere' % os.path.join(self.bin, 'xcc'),
                        CPPFLAGS='-DXGS_TEST=1', CFLAGS='-g -O0', LDFLAGS='-Wl,-z,relro')
        self.untouched()
        with open(self.compiled, encoding='utf-8') as f:
            lines = f.read().splitlines()
        sbin = os.path.join(self.dest, 'usr/local/sbin')
        self.assertEqual(lines, [
            '--sysroot=/nowhere -DXGS_TEST=1 -g -O0 -Wl,-z,relro -o %s/xgs3300-sensors %s/tools/sensors/xgs3300-sensors.c'
            % (sbin, self.tree),
            '--sysroot=/nowhere -DXGS_TEST=1 -g -O0 -Wl,-z,relro -o %s/xgs-tacauth %s/tools/tacacs/xgs-tacauth.c '
            '-ltacplus -lmd' % (sbin, self.tree)])
        # said as built, not read: the reading is the appliance's
        self.assertIn('   sensors: %s/xgs3300-sensors built' % sbin, said.splitlines())

    def test_cc_O_where_nothing_is_given(self):
        said = self.run_script('install.sh', 'armada')
        with open(self.compiled, encoding='utf-8') as f:
            lines = f.read().splitlines()
        sbin = os.path.join(self.dest, 'usr/local/sbin')
        self.assertEqual(lines, ['-O -o %s/xgs-statusled %s/tools/statusled/xgs-statusled.c' % (sbin, self.tree),
                                 '-O -o %s/xgs-tacauth %s/tools/tacacs/xgs-tacauth.c -ltacplus -lmd' % (sbin, self.tree)])
        self.assertIn('the status light lit green', said)
        self.assertIn('   status light: %s/xgs-statusled built' % sbin, said.splitlines())

    def test_nothing_of_the_plugin_run_from_the_machine(self):
        """${PREFIX} on the made-up machine, where every file the scripts name under it is a stand-in that
        notes being run: a staged install and the uninstall of it run none of them. The uninstall leaves
        no list of steps to compare, so its gates are read by running it."""
        prefix = self.machine + '/usr/local'
        named = self.installed_machine('install.sh', 'uninstall.sh', 'manifest.sh')
        for p in sorted(named) + ['/usr/local/opnsense/scripts/xgs-other/place-menu.sh']:
            if p.startswith('/usr/local/') and not any(q.startswith(p + '/') for q in named):
                self.write(self.machine + p, NOTE % {'name': p, 'log': self.calls}, 0o755)
        self.before = self.snapshot(self.machine)
        for family in ('octeontx', 'armada'):
            with self.subTest(family=family):
                self.run_script('install.sh', family, PREFIX=prefix)
                self.assertTrue(os.path.isfile(self.dest + prefix + '/opnsense/scripts/xgs/update.py'))
                self.run_script('uninstall.sh', family, PREFIX=prefix)
                self.assertFalse(os.path.exists(self.dest + prefix + '/opnsense/scripts/xgs/update.py'))
                self.untouched()

    def test_the_uninstall_of_a_staged_install(self):
        self.run_script('install.sh', 'armada')
        self.installed_machine('install.sh', 'uninstall.sh', 'manifest.sh')
        said = self.run_script('uninstall.sh', 'armada')
        self.untouched()
        left = self.staged()
        # what uninstall.sh leaves by design: the loader's lines, and the XGS 3300's sensor tool
        self.assertEqual([p for p in left if p not in ('boot/loader.conf.local',)], [])
        self.assertIn('removed', said)

    def test_an_install_here_still_asks_for_root(self):
        for value in (None, '', '/', '//'):
            with self.subTest(DESTDIR=value):
                said = self.run_script('install.sh', status=1, DESTDIR=value)
                self.assertEqual(said.strip(), 'run this as root')
        said = self.run_script('install.sh', status=1, DESTDIR='stage')
        self.assertIn("DESTDIR is a directory's absolute path", said)
        self.assertFalse(os.path.exists(self.dest))
        self.untouched()


if __name__ == '__main__':
    unittest.main(verbosity=2)
