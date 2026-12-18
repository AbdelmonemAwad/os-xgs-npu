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
"""The OCTEON TX driver's guard on BAR2, away from any appliance: octep_bar2_open and the four accessors
octep_bar2_read8, read4, write8 and write4 in contrib/octep/octep.c.

Regression tests for: #1030

BAR2 is the window into the coprocessor's own memory. Measured on 2026-11-04 on an XGS 3300 (#768):
when the coprocessor's watchdog reset it, BAR0 went on answering - its readiness register 0 - and the
very next read of BAR2 never came back; the host stopped until its own hardware watchdog restarted it.
Since #1030 BAR2 is read and written only while BAR0's readiness register holds its magic, read just
before with interrupts off; no magic means the coprocessor is being reset, it is taken as gone at once,
and BAR2 is not touched.

The five functions are cut out of octep.c and compiled with stand-ins, every warning fatal: the BAR0
read of OCTEP_SDP_SCRATCH answers what each case sets, every BAR2 access is logged, intr_disable and
intr_restore count their depth, and octep_gone sets gone and keeps its reason. The cases: the magic
there; the register 0, as in that reset; a coprocessor already taken as gone. And the source is read:
no bus_read or bus_write on sc->bar2 anywhere in contrib/octep/*.c outside the accessors and
octep_read_barmap, which reads the magic itself first and is the one other reader allowed.

OCTEP_C names another octep.c to cut from - one with the fix taken out, to see a case fail.

    python3 tools/test-bar2-guard.py
"""
import glob
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCTEP = os.environ.get('OCTEP_C') or os.path.join(ROOT, 'contrib', 'octep', 'octep.c')
OCTEP_H = os.path.join(ROOT, 'contrib', 'octep', 'octep.h')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

FUNCS = ('octep_bar2_open', 'octep_bar2_read8', 'octep_bar2_read4', 'octep_bar2_write8', 'octep_bar2_write4')
# The one other function that reads BAR2 itself: attach's and a recovery's reading of the barmap,
# which reads BAR0's magic first and goes no further without it.
ALLOWED = set(FUNCS) | {'octep_read_barmap'}


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def define(text, name):
    m = re.search(r'^#define\s+%s\s+(\S+)' % re.escape(name), text, re.M)
    return '#define %s %s' % (name, m.group(1)) if m else None


HARNESS = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef long register_t;
typedef uint64_t bus_size_t;
struct resource { int which; };
struct octep_softc {
	volatile unsigned	 gone;
	struct resource		*bar0, *bar2;
};
@DEFINES@

static struct resource bar0 = { 0 }, bar2 = { 2 };
static uint64_t scratch;
static int depth, bar0_reads, bar2_reads, bar2_writes, gone_calls;
static char gone_why[512];

static register_t intr_disable(void) { return (++depth); }
static void intr_restore(register_t s) { (void)s; depth--; }

static uint64_t
bus_read_8(struct resource *r, bus_size_t off)
{
	if (r == &bar0) {
		bar0_reads++;
		return (off == OCTEP_SDP_SCRATCH ? scratch : 0);
	}
	bar2_reads++;
	return (0x1122334455667788ULL);
}

static uint32_t
bus_read_4(struct resource *r, bus_size_t off)
{
	(void)r; (void)off;
	bar2_reads++;
	return (0x55667788U);
}

static void bus_write_8(struct resource *r, bus_size_t off, uint64_t v) { (void)r; (void)off; (void)v; bar2_writes++; }
static void bus_write_4(struct resource *r, bus_size_t off, uint32_t v) { (void)r; (void)off; (void)v; bar2_writes++; }

/* the driver's: once, from whichever path finds it first */
static void
octep_gone(struct octep_softc *sc, const char *what)
{
	gone_calls++;
	if (sc->gone)
		return;
	sc->gone = 1;
	snprintf(gone_why, sizeof(gone_why), "%s", what);
}

@FUNCTIONS@

int
main(int argc, char **argv)
{
	struct octep_softc sc = { 0, &bar0, &bar2 };
	uint64_t v8;
	uint32_t v4;

	if (argc != 3)
		return (2);
	scratch = strtoull(argv[1], NULL, 0);
	sc.gone = (unsigned)atoi(argv[2]);
	v8 = octep_bar2_read8(&sc, 0x100);
	v4 = octep_bar2_read4(&sc, 0x108);
	octep_bar2_write8(&sc, 0x110, 1);
	octep_bar2_write4(&sc, 0x118, 1);
	printf("read8 0x%016llx\nread4 0x%08x\nbar0_reads %d\nbar2_reads %d\nbar2_writes %d\n"
	    "depth %d\ngone %u\ngone_calls %d\nwhy %s\n", (unsigned long long)v8, v4, bar0_reads,
	    bar2_reads, bar2_writes, depth, sc.gone, gone_calls, gone_why[0] ? gone_why : "-");
	return (0);
}
'''


def enclosing(text, at):
    """The name of the function whose body holds offset at: the last line before it that begins with
    a name and its opening parenthesis at column 0, as this tree's style writes a definition."""
    names = [m for m in re.finditer(r'^(\w+)\(', text[:at], re.M)]
    return names[-1].group(1) if names else None


class Bar2Guard(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-bar2-guard-')
        text, header = read(OCTEP), read(OCTEP_H)
        source = (HARNESS.replace('@DEFINES@', '\n'.join([define(header, 'OCTEP_SDP_SCRATCH'),
                                                         define(header, 'OCTEP_READY_MAGIC')]))
                  .replace('@FUNCTIONS@', '\n'.join(function(text, n) for n in FUNCS)))
        c = os.path.join(cls.tmp, 't.c')
        with open(c, 'w', encoding='utf-8', newline='\n') as f:
            f.write(source)
        cls.exe = os.path.join(cls.tmp, 't')
        done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-o', cls.exe, c],
                              capture_output=True, text=True)
        if done.returncode != 0:
            raise AssertionError('the guard did not compile with every warning fatal:\n' + done.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def run_with(self, scratch, gone=0):
        ran = subprocess.run([self.exe, hex(scratch), str(gone)], capture_output=True, text=True, timeout=30)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return dict(line.split(' ', 1) for line in ran.stdout.splitlines())

    def test_the_parts_are_in_the_source(self):
        text = read(OCTEP)
        for name in FUNCS:
            self.assertIsNotNone(function(text, name), name + ' is not in octep.c')
        for name in ('OCTEP_SDP_SCRATCH', 'OCTEP_READY_MAGIC'):
            self.assertIsNotNone(define(read(OCTEP_H), name))

    def test_with_the_magic_bar2_is_read_and_written(self):
        r = self.run_with((0x00400000 << 32) | 0xabcdabcd)
        self.assertEqual((r['read8'], r['read4']), ('0x1122334455667788', '0x55667788'))
        # one look at BAR0 before each access, one access each, interrupts given back every time
        self.assertEqual((r['bar0_reads'], r['bar2_reads'], r['bar2_writes']), ('4', '2', '2'))
        self.assertEqual((r['depth'], r['gone'], r['gone_calls']), ('0', '0', '0'))

    def test_without_it_bar2_is_never_touched_and_the_coprocessor_is_gone(self):
        # the shape of 2026-11-04: BAR0 answering, its readiness register 0
        r = self.run_with(0)
        self.assertEqual((r['read8'], r['read4']), ('0xffffffffffffffff', '0xffffffff'))
        self.assertEqual((r['bar2_reads'], r['bar2_writes']), ('0', '0'), 'BAR2 was touched with no magic')
        self.assertEqual((r['gone'], r['gone_calls'], r['bar0_reads']), ('1', '1', '1'))
        self.assertIn('#768', r['why'])
        self.assertEqual(r['depth'], '0', 'interrupts were left off')

    def test_all_ones_is_no_magic_either(self):
        r = self.run_with(0xffffffffffffffff)
        self.assertEqual((r['bar2_reads'], r['bar2_writes'], r['gone']), ('0', '0', '1'))

    def test_a_coprocessor_already_gone_is_not_even_looked_at(self):
        r = self.run_with((0x00400000 << 32) | 0xabcdabcd, gone=1)
        self.assertEqual((r['bar0_reads'], r['bar2_reads'], r['bar2_writes'], r['gone_calls']),
                         ('0', '0', '0', '0'))
        self.assertEqual((r['read8'], r['read4'], r['depth']), ('0xffffffffffffffff', '0xffffffff', '0'))

    def test_no_other_function_reads_or_writes_bar2_itself(self):
        found = []
        for path in sorted(glob.glob(os.path.join(ROOT, 'contrib', 'octep', '*.c'))):
            text = read(path)
            for m in re.finditer(r'\bbus_(?:read|write)_(?:1|2|4|8|region_\w+|multi_\w+)\s*\(\s*sc->bar2\b', text):
                name = enclosing(text, m.start())
                if name not in ALLOWED:
                    found.append('%s: %s' % (os.path.basename(path), name))
        self.assertEqual(found, [], 'BAR2 read or written outside octep_bar2_* (#1030)')


if __name__ == '__main__':
    unittest.main(verbosity=2)
