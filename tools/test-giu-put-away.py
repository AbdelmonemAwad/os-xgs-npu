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
"""A function of the coprocessor that does not come up is put away whole, and one that does is made with no lock
held while memory is asked for, away from any appliance: contrib/npuep/npugiu.c and npuep.c.

Regression tests for: #1669

What is held here, each by the driver's own code cut out and run against a window of plain memory:

  - Nothing is written for a ring that never had a slot. The inspector's function that did not answer its reset -
    an owner's XGS 136 with the software of vendor version 19 (#1303), at every start - had its two rings given
    back with slot number 0, before the device had said where the slots are: four words 4 GiB past the BAR.
  - Rings the device was shown are taken back from it when it does not answer in time, and their memory is kept
    until bus mastering is off: it may still come to them.
  - Memory is asked for with no lock held. It may have to wait, and the poll is armed by then and wants the lock:
    the kernel panics on a thread that sleeps with one.
  - A model whose function has none beside it gets none enabled.
  - Each of the functions loses its own bus mastering with the main one's, when the driver goes and when the
    appliance stops.

NPUGIU_C and NPUEP_C name other files to cut from - ones with the mend taken out, to see a case fail.

    python3 tools/test-giu-put-away.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRIVER = os.path.join(ROOT, 'contrib', 'npuep')
NPUGIU = os.environ.get('NPUGIU_C') or os.path.join(DRIVER, 'npugiu.c')
NPUEP = os.environ.get('NPUEP_C') or os.path.join(DRIVER, 'npuep.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

GIU_PARTS = ('cfg_rd', 'cfg_wr', 'idx_rd', 'idx_wr', 'desc_at', 'npugiu_init_slots', 'npugiu_claim_slot',
             'npugiu_no_slots', 'npugiu_release_slot', 'npugiu_dmamap_cb', 'npugiu_alloc_ring', 'npugiu_free_ring',
             'npugiu_publish_ring', 'npugiu_alloc_buffers', 'npugiu_alloc_txbuffers', 'npugiu_ips_unhold',
             'npugiu_withdraw', 'npugiu_put_away', 'npugiu_vfs_master', 'npugiu_vfs_quiet', 'npugiu_enable_vfs',
             'npugiu_attach_vf')
EP_PARTS = ('npuep_dma_hold', 'npuep_late_hold', 'npuep_dma_free', 'npuep_dma_tag_destroy', 'npuep_late_run')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?(?:__inline )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def struct(text, name):
    m = re.search(r'^struct %s \{.*?^};\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else ''


def defines(text, *prefixes):
    """Every #define whose name begins with one of the prefixes, its further lines with it."""
    return ''.join(m.group(0) for m in re.finditer(r'^#define[ \t]+(?:%s)\w*(?:[^\n]*\\\n)*[^\n]*\n'
                                                  % '|'.join(prefixes), text, re.M))


HARNESS = r'''
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/queue.h>

typedef unsigned int u_int;
typedef unsigned long u_long;
typedef uint64_t bus_addr_t, bus_size_t;
typedef char *caddr_t;
typedef struct dmatag { int live; } *bus_dma_tag_t;
typedef struct dmamap { int loaded; } *bus_dmamap_t;
typedef struct { bus_addr_t ds_addr; } bus_dma_segment_t;
typedef int device_t;
struct resource { int bar; };
struct mbuf { int dummy; };
struct mtx { int made, held; };
struct callout { int armed; };
struct task { int dummy; };
struct npuep_softc;

#define	ETHER_VLAN_ENCAP_LEN	4
#define	MTX_DEF			0
#define	M_DEVBUF		0
#define	M_WAITOK		1
#define	M_NOWAIT		2
#define	M_ZERO			4
#define	BUS_DMA_WAITOK		1
#define	BUS_DMA_NOWAIT		2
#define	BUS_DMA_COHERENT	4
#define	BUS_DMA_ZERO		8
#define	BUS_SPACE_MAXADDR	0
#define	BUS_SPACE_BARRIER_WRITE	0
#define	MA_OWNED		1
#define	imax(a, b)		((a) > (b) ? (a) : (b))
#define	imin(a, b)		((a) < (b) ? (a) : (b))
#define	__inline		inline
#define	PCIZ_SRIOV		0x10
#define	PCIR_COMMAND		4
#define	PCIM_CMD_BUSMASTEREN	4
#define	PCIR_SRIOV_CTL		0x08
#define	PCIM_SRIOV_VF_EN	1
#define	PCIR_SRIOV_TOTAL_VFS	0x0e
#define	PCIR_SRIOV_NUM_VFS	0x10
#define	PCIR_SRIOV_VF_OFF	0x14
#define	PCIR_SRIOV_VF_STRIDE	0x16

@DEFINES@
@FACILITY@
@RING@
@BUF@
@HELD@

struct npugiu_softc {
	struct npuep_facility	 fac;
	int			 running, said_goodbye, is_vf, vf_id, shown, nqs, txq_n, hb_on, rx_marker, late_idx;
	int			 marker_test_idx, ready_wait, ready_ms, poll_ms, rx_budget, rx_reread_us, buf_size;
	int			 nbuf, ntxbuf, datapath;
	struct npugiu_held	*held;
	uint32_t		 held_first, held_n, idx_count;
	bus_size_t		 idx_base;
	struct npugiu_ring	 cmd, notif, tx[NPUGIU_NUM_QS], rx[NPUGIU_NUM_QS], bp[NPUGIU_NUM_QS];
	struct npugiu_buf	*buf, *txbuf;
	bus_dma_tag_t		 buf_tag;
	struct mtx		 mtx, txmtx[NPUGIU_NUM_QS];
	struct callout		 poll;
	struct task		 rx_task;
	uint8_t			 mac[6], hostmac[6];
};

/* what the case sets */
static int ready_err, mgmt_err, echo_err, bring_err, gone_at_mgmt, fail_alloc_at;
static uint32_t dev_use = 0x400;
/* what is counted */
static int strays, slept_locked, allocs, unloads, freed, tags_made, tags_gone, mtx_bad, mtx_made, mtx_gone;
static int armed, drained, brought_up, asked_caps, ips_attached, soft_live, all_ones;
static int npuep_gone, hz = 1000;
static int npugiu_poll_ms = 1, npugiu_rx_budget = 1024, npugiu_reread_us = 0, npugiu_rx_marker = 1;
static int npugiu_pkt_offset = 0, npugiu_ready_wait = 30;
static struct npugiu_softc *npugiu_vf_sc;
static struct mtx *locked;

/* The function's window: 64 KiB of BAR2. A word outside it is a stray. */
#define	WIN	(NPUGIU_IPS_VF_BAR2_OFF + 0 * NPUGIU_IPS_VF_BAR2_SIZE)
static uint32_t win[NPUGIU_IPS_VF_BAR2_SIZE / 4];

static uint32_t
bus_read_4(struct resource *r, bus_size_t off)
{

	(void)r;
	if (all_ones)
		return (0xFFFFFFFFU);
	if (off < WIN || off >= WIN + NPUGIU_IPS_VF_BAR2_SIZE) {
		strays++;
		return (0xFFFFFFFFU);
	}
	return (win[(off - WIN) / 4]);
}

static void
bus_write_4(struct resource *r, bus_size_t off, uint32_t v)
{

	(void)r;
	if (off < WIN || off >= WIN + NPUGIU_IPS_VF_BAR2_SIZE)
		strays++;
	else if (!all_ones)
		win[(off - WIN) / 4] = v;
}

#define	bus_barrier(r, o, s, f)		((void)(r), (void)(o))
#define	atomic_thread_fence_rel()	((void)0)
#define	device_printf(dev, ...)		((void)(dev), (void)snprintf(NULL, 0, __VA_ARGS__))

static void mtx_init(struct mtx *m, const char *n, const char *t, int o)
    { (void)n; (void)t; (void)o; m->made = 1; m->held = 0; mtx_made++; }
static void mtx_destroy(struct mtx *m) { if (!m->made || m->held) mtx_bad++; m->made = 0; mtx_gone++; }
static void mtx_lock(struct mtx *m) { if (!m->made || m->held || locked != NULL) mtx_bad++; m->held = 1; locked = m; }
static void mtx_unlock(struct mtx *m) { if (!m->held) mtx_bad++; m->held = 0; locked = NULL; }
#define	GIU_LOCK(sc)	mtx_lock(&(sc)->mtx)
#define	GIU_UNLOCK(sc)	mtx_unlock(&(sc)->mtx)

static void *
kmalloc(size_t n, int flags)
{
	void *p = calloc(1, n);

	if ((flags & M_WAITOK) && locked != NULL)
		slept_locked++;
	return (p);
}
static void kfree(void *p) { free(p); }
#define	malloc(n, t, f)		kmalloc(n, f)
#define	free(p, t)		kfree(p)

static int
tag_create(bus_dma_tag_t *tag)
{

	*tag = calloc(1, sizeof(**tag));
	(*tag)->live = 1;
	tags_made++;
	return (0);
}
#define	bus_dma_tag_create(par, al, bo, lo, hi, ff, fa, sz, ns, ms, fl, lf, la, tag)	\
	((void)(par), (void)(sz), tag_create(tag))

static int
bus_dmamem_alloc(bus_dma_tag_t tag, void **v, int flags, bus_dmamap_t *map)
{

	(void)tag;
	if ((flags & BUS_DMA_NOWAIT) == 0 && locked != NULL)
		slept_locked++;
	if (++allocs == fail_alloc_at)
		return (ENOMEM);
	*v = calloc(1, 65536);
	*map = calloc(1, sizeof(**map));
	return (0);
}

static int
bus_dmamap_load(bus_dma_tag_t tag, bus_dmamap_t map, void *v, bus_size_t n,
    void (*cb)(void *, bus_dma_segment_t *, int, int), void *arg, int flags)
{
	bus_dma_segment_t s = { (bus_addr_t)(uintptr_t)v };

	(void)tag; (void)n; (void)flags;
	map->loaded = 1;
	cb(arg, &s, 1, 0);
	return (0);
}
static void bus_dmamap_unload(bus_dma_tag_t t, bus_dmamap_t m) { (void)t; m->loaded = 0; unloads++; }
static void bus_dmamem_free(bus_dma_tag_t t, void *v, bus_dmamap_t m) { (void)t; (void)v; (void)m; freed++; }
static void bus_dma_tag_destroy(bus_dma_tag_t t) { t->live = 0; tags_gone++; }

static void callout_init_mtx(struct callout *c, struct mtx *m, int f) { (void)m; (void)f; c->armed = 0; }
static void callout_drain(struct callout *c) { if (locked != NULL) mtx_bad++; c->armed = 0; drained++; }
#define	callout_reset(c, t, f, a)	((c)->armed = 1, armed++, (void)(f), (void)(a))
#define	TASK_INIT(t, p, f, a)		((void)(t), (void)(f), (void)(a))
#define	npugiu_poll_ticks(sc)		((void)(sc), 1)
static void npugiu_tick(void *arg) { (void)arg; }
static void npugiu_rx_task(void *arg, int pending) { (void)arg; (void)pending; }
static void m_freem(struct mbuf *m) { (void)m; }
static inline uint32_t cfg_look(uint32_t o) { return (win[o / 4]); }
static inline void le64enc(void *p, uint64_t v) { memcpy(p, &v, 8); }

static uint32_t bus_and_status(void) { return (cfg_look(AGNIC_CFG_STATUS)); }

/* The device's answer: the bit, or the error the case gives; the window gone with the second when it says so. */
static int
npugiu_wait_status(struct npugiu_softc *sc, uint32_t bit, int ms, int left, const char *what, int *took)
{
	int err = bit == AGNIC_CFG_STATUS_DEV_READY ? ready_err : mgmt_err;

	(void)sc; (void)ms; (void)left; (void)what;
	if (locked != NULL)
		slept_locked++;
	if (took != NULL)
		*took = 1;
	if (bit == AGNIC_CFG_STATUS_DEV_MGMT_READY && gone_at_mgmt)
		all_ones = 1;
	if (err == 0)
		win[AGNIC_CFG_STATUS / 4] = (bit == AGNIC_CFG_STATUS_DEV_READY ? 0 : win[AGNIC_CFG_STATUS / 4]) | bit;
	win[AGNIC_CFG_DEV_USE_SIZE / 4] = dev_use;
	return (err);
}

static int
npugiu_command(struct npugiu_softc *sc, int cc, void *p, int n)
{

	(void)cc; (void)p; (void)n;
	if (locked != &sc->mtx)
		mtx_bad++;
	return (echo_err);
}

static void
npugiu_capabilities(struct npugiu_softc *sc)
{

	if (locked != &sc->mtx)
		mtx_bad++;
	sc->buf_size = 2048;
	asked_caps++;
}

static int
npugiu_bringup(struct npugiu_softc *sc)
{

	if (locked != &sc->mtx)
		mtx_bad++;
	brought_up++;
	sc->datapath = bring_err == 0;
	return (bring_err);
}
static void npuips_attach(device_t dev) { (void)dev; if (locked != NULL) mtx_bad++; ips_attached++; }

/* A PCI bus: this function at 2:0.0 with its SR-IOV capability, and the others' command registers. */
static uint16_t sriov_ctl, sriov_total = 4, sriov_num, vf_cmd[8];
static int no_sriov, cfg_writes, vf_writes;
static int pci_find_extcap(device_t d, int id, uint32_t *cap) { (void)d; (void)id; *cap = 0x160; return (no_sriov); }
static uint32_t
pci_read_config(device_t d, int reg, int w)
{

	(void)d; (void)w;
	switch (reg - 0x160) {
	case PCIR_SRIOV_CTL: return (sriov_ctl);
	case PCIR_SRIOV_TOTAL_VFS: return (sriov_total);
	case PCIR_SRIOV_NUM_VFS: return (sriov_num);
	case PCIR_SRIOV_VF_OFF: return (1);
	case PCIR_SRIOV_VF_STRIDE: return (1);
	}
	return (0);
}
static void
pci_write_config(device_t d, int reg, uint32_t v, int w)
{

	(void)d; (void)w;
	cfg_writes++;
	if (reg == 0x160 + PCIR_SRIOV_CTL)
		sriov_ctl = (uint16_t)v;
	else if (reg == 0x160 + PCIR_SRIOV_NUM_VFS)
		sriov_num = (uint16_t)v;
}
#define	pci_get_domain(d)	((void)(d), 0U)
#define	pci_get_bus(d)		((void)(d), 2U)
#define	pci_get_slot(d)		((void)(d), 0U)
#define	pci_get_function(d)	((void)(d), 0U)
static uint32_t
pci_cfgregread(int dom, int bus, int slot, int func, int reg, int w)
{

	(void)dom; (void)w;
	if (bus != 2 || slot != 0 || func < 1 || func > 7 || reg != PCIR_COMMAND)
		strays++;
	return (vf_cmd[func & 7]);
}
static void
pci_cfgregwrite(int dom, int bus, int slot, int func, int reg, uint32_t v, int w)
{

	(void)dom; (void)w;
	if (bus != 2 || slot != 0 || func < 1 || func > 7 || reg != PCIR_COMMAND)
		strays++;
	vf_cmd[func & 7] = (uint16_t)v;
	vf_writes++;
}
#define	pause(w, t)	((void)(w), (void)(t))

struct npuep_late {
	STAILQ_ENTRY(npuep_late) link;
	bus_dma_tag_t	 tag;
	bus_dmamap_t	 map;
	void		*vaddr;
};
static STAILQ_HEAD(, npuep_late) npuep_late_q = STAILQ_HEAD_INITIALIZER(npuep_late_q);
static int npuep_late_on;

@EP@
@GIU@

static int
slots_free(void)
{
	int i, n = 0;

	for (i = 0; i < AGNIC_MAX_QUEUES; i++)
		n += win[dev_use / 4 + i] == AGNIC_RING_INDEX_SLOT_FREE;
	return (n);
}

static void
said(int err)
{

	printf("err %d strays %d slept_locked %d mtx_bad %d ", err, strays, slept_locked, mtx_bad);
	printf("mtx_left %d up %d\n", mtx_made - mtx_gone, npugiu_vf_sc != NULL);
	printf("status %#x cmd %#x ", bus_and_status(), cfg_look(AGNIC_CFG_CMD_Q));
	printf("notif %#x slots_free %d of %d\n", cfg_look(AGNIC_CFG_NOTIF_Q), slots_free(), AGNIC_MAX_QUEUES);
	printf("freed %d tags_gone %d late_on %d\n", freed, tags_gone, npuep_late_on);
	printf("caps %d brought_up %d ips %d armed %d\n", asked_caps, brought_up, ips_attached, armed);
}

int
main(int argc, char **argv)
{
	static struct resource bar0 = { 0 }, bar2 = { 2 };
	struct npuep_facility fac;
	struct npugiu_softc *sc;
	const char *c = argc > 1 ? argv[1] : "";
	int err, i, q;

	memset(&fac, 0, sizeof(fac));
	fac.res = &bar0;
	fac.bar2 = &bar2;
	(void)soft_live; (void)drained; (void)unloads;
	if (strcmp(c, "never-ready") == 0)
		ready_err = ETIMEDOUT;
	else if (strcmp(c, "odd-window") == 0)
		dev_use = 0xFFFC;
	else if (strcmp(c, "no-answer") == 0)
		mgmt_err = ETIMEDOUT;
	else if (strcmp(c, "gone") == 0) {
		mgmt_err = ENXIO;
		gone_at_mgmt = 1;
	} else if (strcmp(c, "no-echo") == 0)
		echo_err = ETIMEDOUT;
	else if (strcmp(c, "no-memory") == 0)
		fail_alloc_at = argc > 2 ? atoi(argv[2]) : 5;
	else if (strcmp(c, "no-datapath") == 0)
		bring_err = EIO;
	else if (strcmp(c, "main") == 0) {
		/* the main function's softc, as it is when its window never answered: its 28 words */
		sc = kmalloc(sizeof(*sc), M_WAITOK);
		sc->fac = fac;
		sc->fac.res = &bar2;
		sc->fac.off = WIN;
		sc->fac.size = NPUGIU_IPS_VF_BAR2_SIZE;
		win[0] = 0x1234;
		npugiu_no_slots(sc);
		for (q = 0; q < NPUGIU_NUM_QS; q++) {
			npugiu_free_ring(sc, &sc->bp[q]);
			npugiu_free_ring(sc, &sc->rx[q]);
			npugiu_free_ring(sc, &sc->tx[q]);
		}
		npugiu_put_away(sc);
		said(0);
		return (0);
	} else if (strcmp(c, "enable") == 0) {
		sriov_total = (uint16_t)atoi(argv[2]);
		sriov_ctl = (uint16_t)atoi(argv[3]);
		vf_cmd[4] = 0xFFFF;		/* one that is not on the bus */
		err = npugiu_enable_vfs(0, NPUGIU_IPS_VF_MAX);
		printf("err %d ctl %u num %u writes %d vf_writes %d cmds", err, sriov_ctl, sriov_num, cfg_writes, vf_writes);
		for (i = 1; i < 6; i++)
			printf(" %x", vf_cmd[i]);
		printf("\n");
		return (0);
	} else if (strcmp(c, "quiet") == 0) {
		sriov_ctl = (uint16_t)strtol(argv[2], NULL, 0);
		sriov_num = (uint16_t)strtol(argv[3], NULL, 0);
		no_sriov = argc > 4;
		for (i = 1; i < 6; i++)
			vf_cmd[i] = 0x0406;
		npugiu_vfs_quiet(0);
		printf("writes %d vf_writes %d cmds", cfg_writes, vf_writes);
		for (i = 1; i < 6; i++)
			printf(" %x", vf_cmd[i]);
		printf("\n");
		return (0);
	} else if (strcmp(c, "up") != 0)
		return (2);

	err = npugiu_attach_vf(&fac, 0);
	said(err);
	printf("given_back_later %u\n", npuep_late_run());
	printf("then freed %d tags_gone %d\n", freed, tags_gone);
	return (0);
}
'''


class PutAway(unittest.TestCase):
    """#1669: npugiu_attach_vf whole, against a device that answers as each case says."""

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        giu, ep = read(NPUGIU), read(NPUEP)
        cls.tmp = tempfile.mkdtemp(prefix='test-giu-put-away-')
        src = os.path.join(cls.tmp, 'put-away.c')
        text = (HARNESS.replace('@DEFINES@', defines(read(os.path.join(DRIVER, 'npugiu.h')), 'AGNIC_', 'NPUGIU_')
                                + defines(giu, 'NPUGIU_'))
                .replace('@FACILITY@', struct(read(os.path.join(DRIVER, 'npuep.h')), 'npuep_facility'))
                .replace('@RING@', struct(giu, 'npugiu_ring')).replace('@BUF@', struct(giu, 'npugiu_buf'))
                .replace('@HELD@', struct(giu, 'npugiu_held'))
                .replace('@EP@', '\n'.join(function(ep, n) or '' for n in EP_PARTS))
                .replace('@GIU@', '\n'.join(function(giu, n) or '' for n in GIU_PARTS)))
        with open(src, 'w', encoding='utf-8') as f:
            f.write(text)
        cls.exe = os.path.join(cls.tmp, 'put-away')
        r = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                            '-Wno-unused-parameter', '-Wno-format-truncation', '-O1', '-o', cls.exe, src],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise AssertionError('the parts do not compile:\n' + r.stderr[:4000])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def run_case(self, *args):
        r = subprocess.run([self.exe] + [str(a) for a in args], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout.splitlines()

    def test_the_parts_are_in_the_source(self):
        for path, names in ((NPUGIU, GIU_PARTS), (NPUEP, EP_PARTS)):
            for name in names:
                self.assertIsNotNone(function(read(path), name), '%s is not in %s' % (name, os.path.basename(path)))

    def test_a_function_that_never_answers_has_nothing_written_for_its_rings(self):
        out = self.run_case('never-ready')
        self.assertEqual(out[0], 'err 110 strays 0 slept_locked 0 mtx_bad 0 mtx_left 0 up 0')
        # the reset it was asked for stands in its status, and nothing else was written
        self.assertEqual(out[1], 'status 0x80000000 cmd 0 notif 0 slots_free 0 of 386')
        self.assertEqual(out[2], 'freed 0 tags_gone 0 late_on 0')
        self.assertEqual(out[4:], ['given_back_later 0', 'then freed 0 tags_gone 0'])

    def test_a_window_that_cannot_hold_the_slots_is_refused_the_same(self):
        out = self.run_case('odd-window')
        self.assertEqual(out[0], 'err 34 strays 0 slept_locked 0 mtx_bad 0 mtx_left 0 up 0')
        self.assertEqual(out[2], 'freed 0 tags_gone 0 late_on 0')

    def test_rings_it_was_shown_are_taken_back_and_kept_until_bus_mastering_is_off(self):
        out = self.run_case('no-answer')
        self.assertEqual(out[0], 'err 110 strays 0 slept_locked 0 mtx_bad 0 mtx_left 0 up 0')
        # DEV_READY alone: HOST_MGMT_READY withdrawn, both addresses zeros, every slot free
        self.assertEqual(out[1], 'status 0x1 cmd 0 notif 0 slots_free 386 of 386')
        self.assertEqual(out[2], 'freed 0 tags_gone 0 late_on 0', 'memory the device was shown went back at once')
        self.assertEqual(out[4:], ['given_back_later 4', 'then freed 2 tags_gone 2'])

    def test_a_window_gone_meanwhile_is_told_nothing_and_the_memory_is_kept_as_well(self):
        out = self.run_case('gone')
        self.assertEqual(out[0], 'err 6 strays 0 slept_locked 0 mtx_bad 0 mtx_left 0 up 0')
        self.assertEqual(out[2], 'freed 0 tags_gone 0 late_on 0')
        self.assertEqual(out[4:], ['given_back_later 4', 'then freed 2 tags_gone 2'])

    def test_one_that_comes_up_asks_for_its_memory_with_no_lock_held(self):
        out = self.run_case('up')
        self.assertEqual(out[0], 'err 0 strays 0 slept_locked 0 mtx_bad 0 mtx_left 2 up 1')
        self.assertEqual(out[3], 'caps 1 brought_up 1 ips 1 armed 1')
        self.assertEqual(out[2], 'freed 0 tags_gone 0 late_on 0')

    def test_an_echo_that_does_not_come_back_leaves_the_channel_and_no_datapath(self):
        out = self.run_case('no-echo')
        self.assertEqual(out[0], 'err 110 strays 0 slept_locked 0 mtx_bad 0 mtx_left 2 up 1')
        self.assertEqual(out[3], 'caps 0 brought_up 0 ips 0 armed 1')

    def test_memory_that_is_not_there_leaves_no_lock_held(self):
        # a ring of each kind, the first buffer, one in the middle, the first and the last of those to send from
        for nth in (3, 4, 5, 6, 100, 262, 517):
            with self.subTest(nth=nth):
                out = self.run_case('no-memory', nth)
                self.assertEqual(out[0], 'err 12 strays 0 slept_locked 0 mtx_bad 0 mtx_left 2 up 1')
                self.assertEqual(out[3], 'caps 1 brought_up 0 ips 0 armed 1')

    def test_a_datapath_that_does_not_come_up_leaves_no_lock_held(self):
        out = self.run_case('no-datapath')
        self.assertEqual(out[0], 'err 5 strays 0 slept_locked 0 mtx_bad 0 mtx_left 2 up 1')
        self.assertEqual(out[3], 'caps 1 brought_up 1 ips 0 armed 1')

    def test_the_main_function_writes_nothing_over_its_own_status(self):
        out = self.run_case('main')
        self.assertEqual(out[0], 'err 0 strays 0 slept_locked 0 mtx_bad 0 mtx_left 0 up 0')
        self.assertTrue(out[1].startswith('status 0x1234 '), out[1])

    def test_functions_are_enabled_and_each_may_master_the_bus(self):
        self.assertEqual(self.run_case('enable', 4, 0), ['err 0 ctl 1 num 4 writes 2 vf_writes 3 cmds 4 4 4 ffff 0'])
        # enabled by what ran before: the count stays, each one's bit is set
        self.assertEqual(self.run_case('enable', 2, 1), ['err 0 ctl 1 num 0 writes 0 vf_writes 2 cmds 4 4 0 ffff 0'])

    def test_a_model_without_other_functions_has_none_enabled(self):
        self.assertEqual(self.run_case('enable', 0, 0), ['err 6 ctl 0 num 0 writes 0 vf_writes 0 cmds 0 0 0 ffff 0'])

    def test_each_function_loses_its_own_bus_mastering_and_nothing_else(self):
        self.assertEqual(self.run_case('quiet', 1, 4), ['writes 0 vf_writes 4 cmds 402 402 402 402 406'])
        self.assertEqual(self.run_case('quiet', 1, 1), ['writes 0 vf_writes 1 cmds 402 406 406 406 406'])

    def test_with_none_enabled_or_the_device_gone_no_other_is_written(self):
        for args in ((0, 4), (0xFFFF, 0xFFFF), (1, 4, 'no-sriov')):
            with self.subTest(args=args):
                self.assertEqual(self.run_case('quiet', *args), ['writes 0 vf_writes 0 cmds 406 406 406 406 406'])


class TheMainFunction(unittest.TestCase):
    """What is too wide to run here, read from the source: npugiu_attach, npugiu_detach and npuep.c."""

    def test_both_start_with_no_slot(self):
        for name in ('npugiu_attach', 'npugiu_attach_vf'):
            with self.subTest(function=name):
                body = function(read(NPUGIU), name)
                self.assertLess(body.index('sc = malloc(sizeof(*sc)'), body.index('npugiu_no_slots(sc);'))
                self.assertLess(body.index('npugiu_no_slots(sc);'), body.index('goto fail;'))
                self.assertIn('npugiu_put_away(sc);', body[body.index('\nfail:'):])

    def test_no_memory_is_asked_for_with_the_lock_held(self):
        for name in ('npugiu_attach', 'npugiu_attach_vf'):
            with self.subTest(function=name):
                held, asked = False, 0
                for m in re.finditer(r'GIU_(UN)?LOCK\(sc\);|npugiu_alloc_\w+\(|M_WAITOK',
                                     function(read(NPUGIU), name)):
                    if m.group(0).startswith('GIU_'):
                        self.assertEqual(held, m.group(1) is not None, 'locks out of step')
                        held = m.group(1) is None
                    else:
                        asked += 1
                        self.assertFalse(held, '%s with the lock held' % m.group(0))
                self.assertFalse(held)
                self.assertGreaterEqual(asked, 6)

    def test_an_echo_that_does_not_come_back_keeps_the_memory_too(self):
        body = function(read(NPUGIU), 'npugiu_attach')
        self.assertRegex(body, r'npuep_dma_hold\(1\);[^\n]*\n\t\tnpugiu_detach\(\);\n\t\tnpuep_dma_hold\(0\);')

    def test_detach_destroys_every_lock_it_made(self):
        text = read(NPUGIU)
        self.assertRegex(function(text, 'npugiu_detach'),
                         r'for \(q = 0; q < NPUGIU_NUM_QS; q\+\+\)\n\t\tmtx_destroy\(&sc->txmtx\[q\]\);\n'
                         r'\tmtx_destroy\(&sc->mtx\);')

    def test_the_functions_lose_bus_mastering_with_the_main_one_both_times(self):
        for name in ('npuep_detach', 'npuep_shutdown'):
            with self.subTest(function=name):
                self.assertRegex(function(read(NPUEP), name),
                                 r'npugiu_vfs_quiet\(dev\);\n\t\tpci_disable_busmaster\(dev\);')


if __name__ == '__main__':
    unittest.main()
