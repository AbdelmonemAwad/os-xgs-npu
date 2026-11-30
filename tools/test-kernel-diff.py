#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
#
"""tools/kernel-diff.py on a made-up kernel tree of two commits and a made-up driver: a header the
driver includes is named with the file that includes it, a header in a directory it includes from is
named apart, <machine/...> is the architecture's own, and the rest is counted. And on the drivers as
they are: every <...> include they have is one the tree can hold.

    python3 tools/test-kernel-diff.py
"""
import importlib.util
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('kernel_diff', os.path.join(HERE, 'kernel-diff.py'))
kd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kd)

BEFORE = {
    'sys/sys/param.h': '#define __FreeBSD_version 1501000\n',
    'sys/net/if_var.h': 'struct ifnet;\n',
    'sys/netinet/in.h': 'struct in_addr;\n',
    'sys/netinet/tcp_var.h': 'void tcp_pulloutofband(void);\n',
    'sys/amd64/include/atomic.h': '/* atomic */\n',
    'sys/contrib/openzfs/include/sys/dbuf.h': '/* dbuf */\n',
    'sys/kern/kern_event.c': '/* kqueue */\n',
    'sys/conf/newvers.sh': 'BRANCH="RELEASE-p6"\n',
    'usr.bin/true/true.c': '/* not the kernel */\n',
}
DRIVER = '#include <sys/param.h>\n#include <net/if_var.h>\n#include <netinet/in.h>\n' \
         '#include <machine/atomic.h>\n#include "local.h"\n#include "opt_inet.h"\n'


def git(cwd, *args):
    subprocess.run(['git', '-C', cwd] + list(args), check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.org',
                            GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.org',
                            GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull))


class KernelDiff(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='kernel-diff-test-')
        self.addCleanup(tmp.cleanup)
        self.src = os.path.join(tmp.name, 'src')
        self.drv = os.path.join(tmp.name, 'drv')
        os.makedirs(self.src)
        os.makedirs(self.drv)
        with open(os.path.join(self.drv, 'drv.c'), 'w', encoding='utf-8') as f:
            f.write(DRIVER)
        with open(os.path.join(self.drv, 'drv.h'), 'w', encoding='utf-8') as f:
            f.write('#include <sys/param.h>\n')
        git(self.src, 'init', '-q')
        self.old = self.commit(BEFORE)

    def commit(self, files, gone=()):
        for path, text in files.items():
            full = os.path.join(self.src, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
        for path in gone:
            os.remove(os.path.join(self.src, path))
        git(self.src, 'add', '-A')
        git(self.src, 'commit', '-q', '--no-gpg-sign', '-m', 'x')
        return subprocess.run(['git', '-C', self.src, 'rev-parse', 'HEAD'], capture_output=True, text=True,
                              check=True).stdout.strip()

    def report(self, new):
        return kd.report(self.src, self.old, new, [self.drv], '26.7.9', '26.7.10')

    def test_a_release_that_touches_nothing_the_driver_includes(self):
        # 26.7.9 to 26.7.10 in small: a prototype out of tcp_var.h, a ZFS header, kqueue, the version
        new = self.commit({'sys/netinet/tcp_var.h': '', 'sys/contrib/openzfs/include/sys/dbuf.h': '/* x */\n',
                           'sys/kern/kern_event.c': '/* kqueue, fixed */\n', 'sys/conf/newvers.sh': 'BRANCH="RELEASE-p7"\n',
                           'usr.bin/true/true.c': '/* changed, and not under sys/ */\n'})
        out = self.report(new)
        self.assertIn('4 files under `sys/` changed: 2 headers and 2 other files. The drivers include 4 kernel '
                      'headers.', out)
        self.assertIn('- **No header a driver includes changed.**', out)
        self.assertIn('- 1 header in a directory the drivers include from', out)
        self.assertIn('  - `sys/netinet/tcp_var.h` changed (+0 -1)', out)
        self.assertIn('- 1 other kernel header:\n  - `sys/contrib/openzfs/include/sys/dbuf.h` changed (+1 -1)', out)
        self.assertIn('- 2 other files, by directory: `sys/conf` 1, `sys/kern` 1.', out)
        self.assertIn('- `__FreeBSD_version` stays 1501000.', out)
        self.assertNotIn('true.c', out)

    def test_a_header_the_driver_includes_is_named_with_who_includes_it(self):
        new = self.commit({'sys/net/if_var.h': 'struct ifnet { int moved; };\n'})
        out = self.report(new)
        self.assertIn('- **1 header a driver includes changed** - read it before an appliance is updated:', out)
        self.assertIn('  - `sys/net/if_var.h` changed (+1 -1), as `<net/if_var.h>` in drv/drv.c', out)
        self.assertNotIn('No header a driver includes changed', out)

    def test_machine_is_the_architecture_s_own(self):
        new = self.commit({'sys/amd64/include/atomic.h': '/* changed */\n',
                           'sys/x86/include/atomic.h': '/* added */\n'})
        out = self.report(new)
        self.assertIn('- **2 headers a driver includes changed** - read each before an appliance is updated:', out)
        self.assertIn('`sys/amd64/include/atomic.h` changed (+1 -1), as `<machine/atomic.h>` in drv/drv.c', out)
        self.assertIn('`sys/x86/include/atomic.h` added (+1 -0), as `<machine/atomic.h>` in drv/drv.c', out)

    def test_a_version_that_moves_is_said(self):
        new = self.commit({'sys/sys/param.h': '#define __FreeBSD_version 1501500\n'})
        out = self.report(new)
        self.assertIn('- `__FreeBSD_version` moves from 1501000 to 1501500.', out)
        # param.h is included by both of the driver's files, named once each
        self.assertIn('`sys/sys/param.h` changed (+1 -1), as `<sys/param.h>` in drv/drv.c, drv/drv.h', out)

    def test_a_header_taken_away_is_said_to_be(self):
        new = self.commit({}, gone=['sys/netinet/in.h'])
        out = self.report(new)
        self.assertIn('`sys/netinet/in.h` removed (+0 -1), as `<netinet/in.h>` in drv/drv.c', out)

    def test_the_same_commit_twice_changes_nothing(self):
        out = self.report(self.old)
        self.assertIn('0 files under `sys/` changed', out)
        self.assertIn('- **No header a driver includes changed.**', out)

    def test_only_angle_brackets_and_only_what_the_tree_can_hold(self):
        used = kd.includes([self.drv])
        self.assertEqual(sorted(used), ['machine/atomic.h', 'net/if_var.h', 'netinet/in.h', 'sys/param.h'])
        self.assertEqual(kd.in_tree('opt_inet.h'), [])

    def test_the_drivers_as_they_are(self):
        used = kd.includes(kd.DRIVERS)
        self.assertIn('sys/param.h', used)
        self.assertIn('netipsec/xform.h', used)
        for header in used:
            self.assertTrue(kd.in_tree(header), header)


if __name__ == '__main__':
    unittest.main(verbosity=2)
