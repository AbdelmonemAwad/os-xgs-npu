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
"""The ARMADA driver's attach and detach, away from any appliance: what contrib/npuep/npuep.c and
contrib/npuep/npugiu.c do with the coprocessor's PCIe ordering, its queues and its memory.

Regression tests for: #773, #946, #965

#773 (#748): the coprocessor's firmware leaves Relaxed Ordering and No Snoop enabled in its PCI
Express Device Control. An XGS 107 then saw a descriptor's "filled" before its contents - 202,606
malformed frames of 2,971,077 - and none once the two bits were cleared by hand. npuep_pcie_order
clears them at every attach, before bus mastering, unless hw.npuep.pcie_relaxed=1 asks to leave them.
It is cut out of npuep.c and run against a 256-byte configuration space with the PCI Express
capability at 0x40; the register and bits are FreeBSD's (dev/pci/pcireg.h: PCIER_DEVICE_CTL 0x08,
PCIEM_CTL_RELAXED_ORD_ENABLE 0x0010, PCIEM_CTL_NOSNOOP_ENABLE 0x0800).

#946 (#890): the driver registered four queues each way on every model; the vendor's host takes no
more than there are CPUs, and on an XGS 107w, two cores, one received frame in twenty came in empty.
npugiu_attach's count - as many as there are CPUs, at most NPUGIU_NUM_QS, or hw.npuep.giu.queues when
it is 1 to 4 - is taken out of the source as it stands and evaluated, and a returned buffer is read
to be bounded by that count.

#965 (#962): every facility freed its rings while the coprocessor could still write them, and bus
mastering went off last. Now npuep_detach holds each DMA allocation and tag a facility gives back
(npuep_late_hold) until bus mastering is off, then gives them back in their order (npuep_late_run).
Those functions are cut out and run with glibc's sys/queue.h for the kernel's, and stand-ins that
log each unload, free and destroy; the order inside npuep_detach, and that no facility frees DMA
memory itself, are read from the sources.

Every cut-out is compiled with every warning fatal. NPUEP_C and NPUGIU_C name another npuep.c or
npugiu.c to cut from - one with a fix taken out, to see a case fail.

    python3 tools/test-npuep-attach.py
"""
import glob
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUEP = os.environ.get('NPUEP_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npuep.c')
NPUGIU = os.environ.get('NPUGIU_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npugiu.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def define(text, name):
    m = re.search(r'^#define\s+%s\s+(.+?)\s*(?:/\*.*)?$' % re.escape(name), text, re.M)
    return '#define %s %s' % (name, m.group(1)) if m else None


def enclosing(text, at):
    names = [m for m in re.finditer(r'^(\w+)\(', text[:at], re.M)]
    return names[-1].group(1) if names else None


def late_part(text):
    """struct npuep_late, its queue and npuep_late_on, as npuep.c declares them."""
    m = re.search(r'^struct npuep_late \{.*?^static int npuep_late_on;[^\n]*\n', text, re.S | re.M)
    return m.group(0) if m else None


def nqs_statement(text):
    """The statement in npugiu_attach that sets the count of queues."""
    body = function(text, 'npugiu_attach') or ''
    m = re.search(r'^\tsc->nqs = .*?;\n', body, re.S | re.M)
    return m.group(0) if m else None


def build(tmp, name, source):
    c = os.path.join(tmp, name + '.c')
    exe = os.path.join(tmp, name)
    with open(c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-o', exe, c],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError('%s did not compile with every warning fatal:\n%s' % (name, done.stderr))
    return exe


def ask(exe, *args):
    ran = subprocess.run([exe] + [str(a) for a in args], capture_output=True, text=True, timeout=30)
    if ran.returncode != 0:
        raise AssertionError('%s %s: exit %d\n%s' % (exe, args, ran.returncode, ran.stdout + ran.stderr))
    return ran.stdout


PCIE = r'''
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* dev/pci/pcireg.h */
#define PCIY_EXPRESS 0x10
#define PCIER_DEVICE_CTL 0x08
#define PCIEM_CTL_RELAXED_ORD_ENABLE 0x0010
#define PCIEM_CTL_NOSNOOP_ENABLE 0x0800
typedef void *device_t;
struct npuep_softc { device_t dev; int pcie_cap; uint16_t pcie_ctl_found; };

static uint8_t config[256];
static int has_cap = 1, reads, writes;
static int npuep_pcie_relaxed;
@LOOSE@

static int
pci_find_cap(device_t dev, int cap, int *where)
{
	(void)dev;
	if (cap != PCIY_EXPRESS || !has_cap)
		return (2);
	*where = 0x40;
	return (0);
}

static uint32_t
pci_read_config(device_t dev, int reg, int width)
{
	(void)dev;
	reads++;
	if (width != 2 || reg < 0 || reg > 254)
		exit(3);
	return ((uint32_t)config[reg] | ((uint32_t)config[reg + 1] << 8));
}

static void
pci_write_config(device_t dev, int reg, uint32_t val, int width)
{
	(void)dev;
	writes++;
	if (width != 2 || reg < 0 || reg > 254)
		exit(3);
	config[reg] = val & 0xff;
	config[reg + 1] = (val >> 8) & 0xff;
}

static int device_printf(device_t dev, const char *fmt, ...) { (void)dev; (void)fmt; return (0); }

@FUNCTION@

int
main(int argc, char **argv)
{
	struct npuep_softc sc = { NULL, 0, 0 };
	unsigned ctl;

	if (argc != 4)
		return (2);
	ctl = (unsigned)strtoul(argv[1], NULL, 0);
	config[0x48] = ctl & 0xff;
	config[0x49] = (ctl >> 8) & 0xff;
	npuep_pcie_relaxed = atoi(argv[2]);
	has_cap = atoi(argv[3]);
	npuep_pcie_order(&sc);
	printf("ctl 0x%04x found 0x%04x cap 0x%02x reads %d writes %d\n",
	    config[0x48] | (config[0x49] << 8), sc.pcie_ctl_found, sc.pcie_cap, reads, writes);
	return (0);
}
'''

QUEUES = r'''
#include <stdio.h>
#include <stdlib.h>

static int imin(int a, int b) { return (a < b ? a : b); }
static int imax(int a, int b) { return (a > b ? a : b); }
static int mp_ncpus, npugiu_queues;
@DEFINE@

static int
count(void)
{
	struct { int nqs; } s, *sc = &s;

@STATEMENT@
	return (sc->nqs);
}

int
main(int argc, char **argv)
{
	if (argc != 3)
		return (2);
	mp_ncpus = atoi(argv[1]);
	npugiu_queues = atoi(argv[2]);
	printf("%d\n", count());
	return (0);
}
'''

LATE = r'''
#include <sys/types.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/queue.h>

typedef struct { const char *name; } *bus_dma_tag_t;
typedef struct { const char *name; } *bus_dmamap_t;
#define M_DEVBUF 0
#define M_NOWAIT 1
#define M_ZERO 0x100
static int refuse_malloc, allocated;
static void *kernel_malloc(size_t size, int flags)
{ (void)flags; if (refuse_malloc) return (NULL); allocated++; return (calloc(1, size)); }
static void kernel_free(void *p) { allocated--; (free)(p); }
#define malloc(size, type, flags) kernel_malloc(size, flags)
#define free(p, type) kernel_free(p)

static void bus_dmamap_unload(bus_dma_tag_t tag, bus_dmamap_t map) { printf("unload %s %s\n", tag->name, map->name); }
static void bus_dmamem_free(bus_dma_tag_t tag, void *vaddr, bus_dmamap_t map)
{ printf("free %s %s %s\n", tag->name, (const char *)vaddr, map->name); }
static void bus_dma_tag_destroy(bus_dma_tag_t tag) { printf("destroy %s\n", tag->name); }

@LATE@
@FUNCTIONS@

int
main(int argc, char **argv)
{
	static struct { const char *name; } ring = { "ring" }, bufs = { "bufs" };
	static struct { const char *name; } m1 = { "m1" }, m2 = { "m2" }, m3 = { "m3" };
	static char d1[] = "d1", d2[] = "d2", d3[] = "d3";
	u_int n;

	if (argc != 3)
		return (2);
	npuep_late_on = atoi(argv[1]);
	refuse_malloc = atoi(argv[2]);
	npuep_dma_free((bus_dma_tag_t)&ring, (bus_dmamap_t)&m1, d1);
	npuep_dma_free((bus_dma_tag_t)&bufs, (bus_dmamap_t)&m2, d2);
	npuep_dma_free((bus_dma_tag_t)&bufs, (bus_dmamap_t)&m3, d3);
	npuep_dma_tag_destroy((bus_dma_tag_t)&bufs);
	printf("--- bus mastering off\n");
	n = npuep_late_run();
	printf("held %u late_on %d left %d\n", n, npuep_late_on, allocated);
	return (0);
}
'''


class PcieOrder(unittest.TestCase):
    """#773: relaxed ordering and no-snoop cleared at attach."""

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-npuep-attach-')
        text = read(NPUEP)
        cls.exe = build(cls.tmp, 'pcie', PCIE.replace('@LOOSE@', define(text, 'NPUEP_PCIE_LOOSE') or '')
                        .replace('@FUNCTION@', function(text, 'npuep_pcie_order') or ''))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def order(self, ctl, relaxed=0, cap=1):
        words = ask(self.exe, hex(ctl), relaxed, cap).split()
        return dict(zip(words[0::2], words[1::2]))

    def test_the_parts_are_in_the_source(self):
        self.assertIsNotNone(function(read(NPUEP), 'npuep_pcie_order'))
        self.assertIsNotNone(define(read(NPUEP), 'NPUEP_PCIE_LOOSE'))

    def test_both_bits_on_are_cleared_and_the_rest_kept(self):
        r = self.order(0x2810)
        self.assertEqual((r['ctl'], r['found'], r['cap']), ('0x2000', '0x2810', '0x40'), r)
        self.assertEqual(r['writes'], '1')

    def test_either_bit_alone_is_cleared(self):
        self.assertEqual(self.order(0x2010)['ctl'], '0x2000')
        self.assertEqual(self.order(0x2800)['ctl'], '0x2000')

    def test_both_off_is_not_written(self):
        r = self.order(0x2000)
        self.assertEqual((r['ctl'], r['found'], r['writes']), ('0x2000', '0x2000', '0'), r)

    def test_the_tunable_leaves_them_as_they_were(self):
        r = self.order(0x2810, relaxed=1)
        self.assertEqual((r['ctl'], r['found'], r['writes']), ('0x2810', '0x2810', '0'), r)

    def test_no_pci_express_capability_nothing_read_or_written(self):
        r = self.order(0x2810, cap=0)
        self.assertEqual((r['ctl'], r['reads'], r['writes'], r['cap']), ('0x2810', '0', '0', '0x00'), r)

    def test_attach_calls_it(self):
        self.assertRegex(function(read(NPUEP), 'npuep_attach') or '', r'\n\tnpuep_pcie_order\(sc\);')


class Queues(unittest.TestCase):
    """#946: as many queues as there are CPUs, at most four."""

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-npuep-attach-')
        text = read(NPUGIU)
        cls.exe = build(cls.tmp, 'queues', QUEUES.replace('@DEFINE@', define(text, 'NPUGIU_NUM_QS') or '')
                        .replace('@STATEMENT@', nqs_statement(text) or ''))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def queues(self, cpus, tunable=0):
        return int(ask(self.exe, cpus, tunable))

    def test_the_parts_are_in_the_source(self):
        self.assertIsNotNone(nqs_statement(read(NPUGIU)), 'npugiu_attach sets no sc->nqs')
        self.assertEqual(define(read(NPUGIU), 'NPUGIU_NUM_QS'), '#define NPUGIU_NUM_QS 4')

    def test_one_queue_a_cpu_at_most_four(self):
        # the XGS 87 and 107 have two cores; the larger models four or more
        for cpus, want in ((1, 1), (2, 2), (4, 4), (8, 4)):
            with self.subTest(cpus=cpus):
                self.assertEqual(self.queues(cpus), want)

    def test_the_tunable_forces_a_count_from_one_to_four(self):
        self.assertEqual(self.queues(8, 3), 3)
        self.assertEqual(self.queues(2, 4), 4)
        self.assertEqual(self.queues(8, 0), 4)      # 0 is the rule
        self.assertEqual(self.queues(2, 5), 2)      # out of range: the rule

    def test_a_buffer_returned_is_bounded_by_the_count(self):
        body = function(read(NPUGIU), 'npugiu_bpool_return') or ''
        self.assertRegex(body, r'if \(q >= \(uint32_t\)sc->nqs\)\s*return;')


class LateFree(unittest.TestCase):
    """#965: nothing the coprocessor was handed goes back until bus mastering is off."""

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-npuep-attach-')
        text = read(NPUEP)
        funcs = [function(text, n) for n in ('npuep_late_hold', 'npuep_dma_free', 'npuep_dma_tag_destroy',
                                             'npuep_late_run')]
        cls.exe = build(cls.tmp, 'late', LATE.replace('@LATE@', late_part(text) or '')
                        .replace('@FUNCTIONS@', '\n'.join(f for f in funcs if f)))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def detach(self, late_on, refuse_malloc=0):
        out = ask(self.exe, late_on, refuse_malloc).splitlines()
        cut = out.index('--- bus mastering off')
        return out[:cut], out[cut + 1:-1], out[-1]

    GIVEN_BACK = ['unload ring m1', 'free ring d1 m1', 'unload bufs m2', 'free bufs d2 m2',
                  'unload bufs m3', 'free bufs d3 m3', 'destroy bufs']

    def test_the_parts_are_in_the_source(self):
        text = read(NPUEP)
        self.assertIsNotNone(late_part(text))
        for name in ('npuep_late_hold', 'npuep_dma_free', 'npuep_dma_tag_destroy', 'npuep_late_run',
                     'npuep_detach'):
            self.assertIsNotNone(function(text, name), name + ' is not in npuep.c')

    def test_outside_a_detach_memory_goes_back_at_once(self):
        before, after, end = self.detach(0)
        self.assertEqual(before, self.GIVEN_BACK)
        self.assertEqual((after, end), ([], 'held 0 late_on 0 left 0'))

    def test_during_a_detach_it_waits_for_bus_mastering_to_go(self):
        before, after, end = self.detach(1)
        self.assertEqual(before, [], 'memory went back while the coprocessor could still write it')
        # in the order given back, each map's memory before its tag
        self.assertEqual(after, self.GIVEN_BACK)
        self.assertEqual(end, 'held 4 late_on 0 left 0')

    def test_with_no_memory_for_the_note_it_goes_back_at_once(self):
        before, after, end = self.detach(1, refuse_malloc=1)
        self.assertEqual((before, after, end), (self.GIVEN_BACK, [], 'held 0 late_on 0 left 0'))

    def test_detach_holds_before_the_facilities_and_gives_back_after_bus_mastering(self):
        body = function(read(NPUEP), 'npuep_detach')
        on = body.index('npuep_late_on = 1;')
        for facility in ('npuflow_detach();', 'npurpc_detach();', 'npunwa_detach();', 'npugiu_detach();',
                         'npumgmt_detach();'):
            with self.subTest(facility=facility):
                self.assertLess(on, body.index(facility), 'a facility detaches before the frees are held')
        self.assertLess(body.index('pci_disable_busmaster(dev);'), body.index('npuep_late_run()'),
                        'memory given back before bus mastering is off')

    def test_no_facility_gives_dma_memory_back_itself(self):
        found = []
        for path in sorted(glob.glob(os.path.join(ROOT, 'contrib', 'npuep', '*.c'))):
            text = read(path)
            for m in re.finditer(r'\b(bus_dmamem_free|bus_dma_tag_destroy)\(', text):
                name = enclosing(text, m.start())
                if name not in ('npuep_dma_free', 'npuep_dma_tag_destroy', 'npuep_late_run'):
                    found.append('%s: %s in %s' % (os.path.basename(path), m.group(1), name))
        self.assertEqual(found, [], 'DMA memory given back outside npuep_dma_free (#962)')


if __name__ == '__main__':
    unittest.main(verbosity=2)
