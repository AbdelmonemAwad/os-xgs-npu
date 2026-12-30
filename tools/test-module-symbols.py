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
"""tools/module-symbols.sh: whether a kernel will load a driver, and where that is asked.

A driver that uses a symbol of a module it does not declare builds without a warning, and FreeBSD's linker
refuses it as the appliance starts, whether that module is loaded or not. What is held here, with small object
files made by the C compiler in place of a kernel, its modules and a driver: a symbol is found in the kernel, in a
module the driver declares and in no other; one found nowhere is named and fails; a module declared that is
neither in the kernel nor beside it is named and fails; a weak reference and a symbol that is not exported are
taken as the linker takes them; and what cannot be read is no pass. And that both places that build the drivers
ask: the library's build, before it packs a module, and every pull request that changes a driver, both in the same
FreeBSD.

    python3 tools/test-module-symbols.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, 'tools', 'module-symbols.sh')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

KERNEL = 'int kern_alloc(void) { return 1; }\nint kern_free;\nint _mod_metadata_pci_version;\nint pci_read(void) { return 2; }\n'
IPSEC = 'int vnet_entry_random_id = 1;\nstatic int quiet = 3;\nint *ipsec_quiet(void) { return &quiet; }\n'
USES_KERNEL = 'int kern_alloc(void);\nextern int kern_free;\nint attach(void) { return kern_alloc() + kern_free; }\n'
USES_IPSEC = USES_KERNEL + 'extern int vnet_entry_random_id;\nint outer(void) { return vnet_entry_random_id; }\n'


def declares(*modules):
    """What MODULE_DEPEND and DRIVER_MODULE leave in a module, as far as its symbols go."""
    return 'int _mod_metadata_md_drv_pci_on_kernel;\n' + ''.join(
        'int _mod_metadata_md_drv_on_%s;\n' % m for m in modules)


@unittest.skipUnless(CC and shutil.which('nm') and os.path.exists('/bin/sh'), 'no C compiler, nm or sh here')
class WhatTheLinkerWillFind(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='module-symbols-')
        self.addCleanup(shutil.rmtree, self.tmp)
        self.boot = os.path.join(self.tmp, 'kernel')
        os.mkdir(self.boot)
        self.make('kernel/kernel', KERNEL)
        self.make('kernel/ipsec.ko', IPSEC)

    def make(self, name, code):
        source, out = os.path.join(self.tmp, 'x.c'), os.path.join(self.tmp, name)
        with open(source, 'w', encoding='utf-8') as f:
            f.write(code)
        subprocess.run([CC, '-c', '-fno-common', '-fno-pic', '-o', out, source], check=True)
        return out

    def ask(self, *drivers):
        done = subprocess.run(['/bin/sh', TOOL, self.boot] + list(drivers), capture_output=True, text=True,
                              env=dict(os.environ, TMPDIR=self.tmp))
        left = [n for n in os.listdir(self.tmp) if n.startswith('module-symbols.')]
        self.assertEqual(left, [], 'its folder is taken away')
        return done.returncode, done.stdout + done.stderr

    def test_each_symbol_in_the_kernel(self):
        code, said = self.ask(self.make('drv.ko', declares() + USES_KERNEL))
        self.assertEqual((code, said), (0, 'drv.ko: 2 symbols, each in the kernel or in what it declares ()\n'))

    def test_a_symbol_of_a_module_it_does_not_declare(self):
        # the module is there, beside the kernel: the linker still does not look in it
        code, said = self.ask(self.make('drv.ko', declares('pci') + USES_IPSEC))
        self.assertEqual(code, 1, said)
        self.assertEqual(said, 'drv.ko: the kernel will not load it - not in the kernel nor in what it declares '
                               '(pci): vnet_entry_random_id\n')

    def test_a_symbol_of_a_module_it_declares(self):
        code, said = self.ask(self.make('drv.ko', declares('ipsec') + USES_IPSEC))
        self.assertEqual((code, said), (0, 'drv.ko: 3 symbols, each in the kernel or in what it declares (ipsec)\n'))

    def test_a_module_declared_that_is_not_there(self):
        code, said = self.ask(self.make('drv.ko', declares('gone', 'pci') + USES_KERNEL))
        self.assertEqual(code, 1, said)
        self.assertIn('drv.ko: declares the module gone, which is neither in this kernel nor beside it\n', said)
        self.assertNotIn('the module pci', said)            # built into the kernel: no file beside it

    def test_one_driver_of_two(self):
        good = self.make('good.ko', declares() + USES_KERNEL)
        bad = self.make('bad.ko', declares() + USES_IPSEC)
        for drivers in ((bad, good), (good, bad)):
            code, said = self.ask(*drivers)
            self.assertEqual(code, 1, said)
            self.assertIn('good.ko: 2 symbols', said)
            self.assertIn('bad.ko: the kernel will not load it', said)

    def test_what_one_declares_is_not_the_others(self):
        code, said = self.ask(self.make('has.ko', declares('ipsec') + USES_IPSEC),
                              self.make('hasnot.ko', declares() + USES_IPSEC))
        self.assertEqual(code, 1, said)
        self.assertIn('hasnot.ko: the kernel will not load it', said)

    def test_a_weak_reference_is_none(self):
        code, said = self.ask(self.make('drv.ko', declares() + USES_KERNEL
                                        + '__attribute__((weak)) int maybe(void);\nint w(void) { return maybe != 0; }\n'))
        self.assertEqual(code, 0, said)
        self.assertIn('drv.ko: 2 symbols', said)

    def test_a_symbol_that_is_not_exported(self):
        code, said = self.ask(self.make('drv.ko', declares('ipsec') + 'extern int quiet;\nint q(void) { return quiet; }\n'))
        self.assertEqual(code, 0, said)

    def test_what_cannot_be_read_is_no_pass(self):
        text = os.path.join(self.tmp, 'text.ko')
        with open(text, 'w', encoding='utf-8') as f:
            f.write('not a module\n')
        self.assertEqual(self.ask(text)[0], 2)
        self.assertEqual(self.ask(os.path.join(self.tmp, 'none.ko'))[0], 2)
        self.assertEqual(self.ask(self.make('data.ko', 'int alone = 1;\n'))[0], 2)
        self.assertEqual(self.ask()[0], 2)
        os.remove(os.path.join(self.boot, 'kernel'))
        self.assertEqual(self.ask(self.make('drv.ko', declares() + USES_KERNEL))[0], 2)


class WhereItIsAsked(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(ROOT, '.github', 'workflows', name), encoding='utf-8') as f:
            return f.read()

    def test_the_library_asks_before_it_packs(self):
        text = self.read('kernel-modules.yml')
        self.assertIn('tar -xf /tmp/kernel.txz -C /tmp ./boot/kernel\n', text)      # its modules as well
        asked = text.index('sh tools/module-symbols.sh /tmp/boot/kernel '
                           '/tmp/set/octep.ko /tmp/set/npuep.ko /tmp/set/fchemmc.ko\n')
        self.assertLess(text.index('cp "${b}/${d}.ko" /tmp/set/'), asked)
        self.assertLess(asked, text.index('tar -czf "${top}/${ARCHIVE}"'))

    def test_every_pull_request_that_changes_a_driver_asks(self):
        text = self.read('driver-build.yml')
        paths = re.search(r'^  pull_request:\n    paths:\n((?:      - .*\n)+)', text, re.M).group(1)
        for path in ('contrib/octep/**', 'contrib/npuep/**', 'contrib/fchemmc/**', 'tools/build-module-set.sh',
                     'tools/module-symbols.sh', '.github/workflows/driver-build.yml'):
            self.assertIn('      - %s\n' % path, paths)
        built = text.index('sh tools/build-module-set.sh -k "${KERNEL}" -u "${SET_URL}" -c contrib ')
        self.assertLess(built, text.index('sh tools/module-symbols.sh /tmp/kernel-set/boot/kernel \\\n'
                                          '              /tmp/set/octep.ko /tmp/set/npuep.ko /tmp/set/fchemmc.ko\n'))

    def test_both_in_the_same_freebsd(self):
        library, asked = self.read('kernel-modules.yml'), self.read('driver-build.yml')
        for pattern in (r'uses: (vmactions/freebsd-vm@[0-9a-f]{40})', r"^  FREEBSD: '([0-9.]+)'$"):
            found = re.findall(pattern, library, re.M)
            self.assertEqual(len(set(found)), 1)
            self.assertEqual(set(re.findall(pattern, asked, re.M)), set(found))


if __name__ == '__main__':
    unittest.main()
