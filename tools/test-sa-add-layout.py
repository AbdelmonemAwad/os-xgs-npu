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
"""The vendor versions' one table, contrib/npuep/sfosnum.h (the same file in contrib/octep), compiled and
asked, away from any appliance; and the two drivers' SA_ADD read for its use of it.

Regression tests for: #760

Vendor version 23 put a word at 8 of SA_ADD's request and moved everything from the key on 8 bytes:
200 bytes where vendor versions 21 and 22 send 192. Until #760 the drivers sent 192 on every
version, and vendor version 23's coprocessor answered every association with INVALID_PARAMETER -
none was offloaded. sfosnum_sa_add_shift says how far the fields move for a version, and -1 for a
version not known, which is never sent an association: a request laid out for another version is
refused, or read with every field in the wrong place.

What runs: sfosnum.h in a C harness, every warning fatal - sfosnum_sa_add_shift and the length it
gives, sfosnum_version from the three things a driver reads, and sfosnum_wire, the number a command
goes on the wire as. What is read, not run: npuipsec_sa_add (contrib/npuep/npuipsec.c) refuses with
-EOPNOTSUPP when the shift is below 0 and sends NPUIPSEC_SA_REQ_LEN plus the shift; the OCTEON TX
driver's post refuses SA_ADD with EOPNOTSUPP under a version not known and builds 192 plus the
shift. Neither function can be built off an appliance: they take the kernel's IPsec structures.

SFOSNUM_H names another sfosnum.h to compile - one with a fix taken out, to see a case fail.

    python3 tools/test-sa-add-layout.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFOSNUM = os.environ.get('SFOSNUM_H') or os.path.join(ROOT, 'contrib', 'npuep', 'sfosnum.h')
NPUIPSEC = os.path.join(ROOT, 'contrib', 'npuep', 'npuipsec.c')
OCTEP_RPC = os.path.join(ROOT, 'contrib', 'octep', 'octep_rpc.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


HARNESS = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sfosnum.h"

int
main(int argc, char **argv)
{
	if (argc < 2)
		return (2);
	if (strcmp(argv[1], "shift") == 0 && argc == 3) {
		int s = sfosnum_sa_add_shift(atoi(argv[2]));
		printf("%d %d\n", s, s < 0 ? -1 : SFOSNUM_SA_ADD_LEN + s);
	} else if (strcmp(argv[1], "version") == 0 && argc == 5)
		printf("%d\n", sfosnum_version(atoi(argv[2]), atoi(argv[3]), atoi(argv[4])));
	else if (strcmp(argv[1], "wire") == 0 && argc == 5)
		printf("%d\n", sfosnum_wire(atoi(argv[2]), atoi(argv[3]), atoi(argv[4])));
	else if (strcmp(argv[1], "named") == 0 && argc == 3)
		printf("%d\n", sfosnum_version_named(argv[2]));
	else
		return (2);
	return (0);
}
'''


class SfosNum(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-sa-add-layout-')
        shutil.copy(SFOSNUM, os.path.join(cls.tmp, 'sfosnum.h'))
        c = os.path.join(cls.tmp, 't.c')
        with open(c, 'w', encoding='utf-8', newline='\n') as f:
            f.write(HARNESS)
        cls.exe = os.path.join(cls.tmp, 't')
        done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-o', cls.exe, c],
                              capture_output=True, text=True)
        if done.returncode != 0:
            raise AssertionError('sfosnum.h did not compile with every warning fatal:\n' + done.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def ask(self, *args):
        ran = subprocess.run([self.exe] + [str(a) for a in args], capture_output=True, text=True, timeout=30)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return [int(w) for w in ran.stdout.split()]

    def test_sa_add_moves_by_eight_on_vendor_version_23_only(self):
        self.assertEqual(self.ask('shift', 21), [0, 192])
        self.assertEqual(self.ask('shift', 22), [0, 192])
        self.assertEqual(self.ask('shift', 23), [8, 200])

    def test_sa_add_has_no_layout_for_a_version_not_known(self):
        for version in (0, 20, 24):
            with self.subTest(version=version):
                self.assertEqual(self.ask('shift', version), [-1, -1])

    def test_the_version_from_what_a_driver_reads(self):
        # where the platform block answered (the shift), its length, whether its version names a build
        self.assertEqual(self.ask('version', 0, 228, 1), [21])
        self.assertEqual(self.ask('version', 0, 232, 0), [22])
        self.assertEqual(self.ask('version', 1, 232, 0), [23])
        self.assertEqual(self.ask('version', 1, 228, 1), [0])
        self.assertEqual(self.ask('named', '9a31cacb7d1'), [1])
        self.assertEqual(self.ask('named', 'UNKNOWN_VERSION'), [0])

    def test_a_command_s_number_on_the_wire(self):
        self.assertEqual(self.ask('wire', 35, -1, 0), [35])         # below 36, the same on all three
        self.assertEqual(self.ask('wire', 36, 1, 23), [37])         # moved one on vendor version 23
        self.assertEqual(self.ask('wire', 36, -1, 0), [-1])         # the shift not known yet
        self.assertEqual(self.ask('wire', 46, 0, 21), [-1])         # DF_CNT_READ: not on version 21
        self.assertEqual(self.ask('wire', 47, 0, 21), [46])         # one lower on version 21 from 46
        self.assertEqual(self.ask('wire', 47, 0, 22), [47])
        self.assertEqual(self.ask('wire', 47, 0, 0), [-1])          # from 46, the version must be known
        self.assertEqual(self.ask('wire', 254, 4, 23), [-1])        # past 255

    def test_the_armada_driver_sends_the_version_s_length(self):
        body = function(read(NPUIPSEC), 'npuipsec_sa_add')
        self.assertIsNotNone(body, 'npuipsec_sa_add is not in npuipsec.c')
        m = re.search(r'(\w+) = sfosnum_sa_add_shift\(npurpc_sfos\(\)\);\s*if \(\1 < 0\)\s*return \(-EOPNOTSUPP\);',
                      body)
        self.assertIsNotNone(m, 'npuipsec_sa_add does not refuse a version whose layout is not known')
        shift = m.group(1)
        self.assertRegex(body, r'npurpc_send\(RPC_CMD_SA_ADD, \w+, NPUIPSEC_SA_REQ_LEN \+ %s,' % shift)
        self.assertRegex(body, r'= \w+ \+ %s;' % shift, 'the fields from the key on are not moved')
        self.assertRegex(read(NPUIPSEC), r'#define\s+NPUIPSEC_SA_REQ_LEN\s+192\b')

    def test_the_octeon_tx_driver_sends_the_version_s_length(self):
        text = read(OCTEP_RPC)
        post = function(text, 'octep_rpc_post')
        self.assertIsNotNone(post, 'octep_rpc_post is not in octep_rpc.c')
        self.assertRegex(post, r'(?s)OCTEP_RPC_CMD_SA_ADD && sfosnum_sa_add_shift\(sc->rpc_sfos\) < 0\)'
                               r'.*?return \(EOPNOTSUPP\);', 'SA_ADD is posted under a version not known')
        case = text[text.index('case OCTEP_RPC_CMD_SA_ADD: {'):]
        case = case[:case.index('break;')]
        self.assertRegex(case, r'(\w+) = sfosnum_sa_add_shift\(sc->rpc_sfos\);')
        self.assertIn('reqlen = SFOSNUM_SA_ADD_LEN + d;', case)
        self.assertIn('q = p + d;', case)

    def test_both_drivers_carry_the_same_table(self):
        self.assertEqual(read(os.path.join(ROOT, 'contrib', 'npuep', 'sfosnum.h')),
                         read(os.path.join(ROOT, 'contrib', 'octep', 'sfosnum.h')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
