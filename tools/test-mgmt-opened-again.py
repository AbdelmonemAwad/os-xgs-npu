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
"""The ARMADA family's management link when the coprocessor's end is taken down and set up again (#1022):
npumgmt_tick, npumgmt_publish, npumgmt_init_locked and npumgmt_ioctl in contrib/npuep/npumgmt.c, away from
any appliance.

On an XGS 136 that end was taken down on the coprocessor and set up again, and stayed without carrier. A
restart of the appliance brought it back; a down and up of mvmgmt0 on the host did on 2026-12-28, and not on
2026-11-04. The coprocessor's driver asks once, as its end opens, and waits for this host to publish its rings
again; this host took the word for its own.

The four functions are cut out and compiled with stand-ins, every warning fatal, and run by the millisecond
against a model of the coprocessor's end: it writes NETIF_OPEN as it opens and looks at the word twice a
second, takes HOST_UP and answers LINK_ESTABLISHED; as it is taken down it writes NETIF_STOP and waits four
seconds at most for LINK_IS_DOWN. Its receive started twice is a fault in its kernel, and stopped twice it
hangs: the model says both.

NPUMGMT_C names another npumgmt.c to cut from - one with the change taken out, to see a case fail.

    python3 tools/test-mgmt-opened-again.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUMGMT = os.environ.get('NPUMGMT_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npumgmt.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

DEFINES = ('PCINET_NET_MTU_SIZE', 'PCINET_LINK_IS_DOWN', 'PCINET_NETIF_OPEN', 'PCINET_NETIF_STOP',
           'PCINET_LINK_HOST_UP', 'PCINET_LINK_ESTABLISHED', 'CFG_RX_Q_PHYS', 'CFG_TX_Q_PHYS',
           'CFG_LINK_STATUS', 'CFG_LINK_CHANGE', 'CFG_STATUS', 'PCINET_CFG_SIZE', 'Q_PUSH_IDX', 'Q_POP_IDX',
           'Q_STRUCT_SIZE')
FUNCTIONS = ('cfg_rd4', 'cfg_wr4', 'cfg_wr8', 'ring_st', 'npumgmt_tick', 'npumgmt_publish',
             'npumgmt_init_locked', 'npumgmt_ioctl')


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


HARNESS = r"""
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define EINVAL 22
#define IFF_UP 0x1
#define IFF_DRV_RUNNING 0x40
#define IFF_DRV_OACTIVE 0x400
#define LINK_STATE_DOWN 1
#define LINK_STATE_UP 2
#define SIOCSIFFLAGS 16
#define SIOCSIFMTU 52
#define SIOCADDMULTI 49
#define SIOCDELMULTI 50
#define MA_OWNED 1
#define BUS_SPACE_BARRIER_WRITE 1
typedef uint64_t bus_addr_t;
typedef uint64_t bus_size_t;
typedef void *device_t;
typedef char *caddr_t;
struct ifnet { int flags, drv, link, downs, up_at; void *softc; };
typedef struct ifnet *if_t;
struct mbuf { struct mbuf *m_nextpkt; };
struct ifreq { int ifr_mtu; };

@DEFINES@

struct npuep_facility { device_t dev; void *res; bus_size_t off; };
struct npumgmt_ring { void *ctl; bus_addr_t ctl_phys; uint32_t head; int fault; };
struct npumgmt_softc {
	struct npuep_facility fac;
	if_t ifp;
	int mtx, poll;
	struct npumgmt_ring rx, tx;
	int running, published, link;
};

/* the shared page, as the coprocessor's memory holds it */
static union { uint8_t b[PCINET_CFG_SIZE]; uint32_t w[PCINET_CFG_SIZE / 4]; } page;
#define WORD page.w[CFG_LINK_STATUS / 4]
static volatile unsigned int npuep_gone;
static int hz = 1000, now, locked, armed, dead, verbose;
static int lines, publishes, writes, over_up;

#define mtx_assert(m, what) do { (void)(m); if (!locked) exit(4); } while (0)
#define MGMT_LOCK(sc) do { (void)(sc); if (locked++) exit(5); } while (0)
#define MGMT_UNLOCK(sc) do { (void)(sc); if (--locked) exit(6); } while (0)
#define callout_reset(c, t, fn, arg) do { (void)(c); (void)(arg); armed = now + (t); } while (0)
#define atomic_store_32(p, v) (*(p) = (v))

static void
device_printf(device_t dev, const char *fmt, ...)
{
	va_list ap;

	(void)dev;
	lines++;
	if (strstr(fmt, "published") != NULL)
		publishes++;
	if (verbose) {
		fprintf(stderr, "%6d ", now);
		va_start(ap, fmt);
		vfprintf(stderr, fmt, ap);
		va_end(ap);
	}
}

static uint32_t
bus_read_4(void *res, bus_size_t o)
{
	(void)res;
	return (dead ? 0xFFFFFFFFU : page.w[o / 4]);
}

static void
bus_write_4(void *res, bus_size_t o, uint32_t v)
{
	(void)res;
	writes++;
	if (WORD == PCINET_LINK_ESTABLISHED)
		over_up++;
	if (!dead)
		page.w[o / 4] = v;
}

static void
bus_write_8(void *res, bus_size_t o, uint64_t v)
{
	(void)res;
	writes++;
	if (!dead)
		memcpy(page.b + o, &v, sizeof(v));
}

static void bus_barrier(void *res, bus_size_t o, bus_size_t n, int f) { (void)res; (void)o; (void)n; (void)f; }
static void npuep_set_gone(const char *why) { (void)why; npuep_gone = 1; }
static void *if_getsoftc(if_t ifp) { return (ifp->softc); }
static int if_getflags(if_t ifp) { return (ifp->flags); }
static void if_setdrvflagbits(if_t ifp, int set, int clear) { ifp->drv = (ifp->drv | set) & ~clear; }
static void if_input(if_t ifp, struct mbuf *m) { (void)ifp; (void)m; }
static int ether_ioctl(if_t ifp, u_long cmd, caddr_t data) { (void)ifp; (void)cmd; (void)data; return (0); }

static void
if_link_state_change(if_t ifp, int state)
{
	if (ifp->link == state)
		return;
	if (ifp->link == LINK_STATE_UP)
		ifp->downs++;
	ifp->link = state;
	if (state == LINK_STATE_UP)
		ifp->up_at = now;
}

static int npumgmt_rx(struct npumgmt_softc *sc, int n, struct mbuf **h, struct mbuf **t)
{ (void)sc; (void)n; (void)h; (void)t; return (0); }
static int ring_full(struct npumgmt_ring *r) { (void)r; return (0); }
static void npumgmt_start_locked(struct npumgmt_softc *sc) { (void)sc; }
static void npumgmt_publish(struct npumgmt_softc *sc);

@FUNCTIONS@

/* The coprocessor's end. */
static struct {
	int open, stopped, receiving, carrier;
	int look_at;			/* its next look at the word; 0: none */
	int down_at, left, down_from;	/* being taken down: the next step, the steps left, since when */
	int took;			/* how long it last took to be taken down; -1: it never was */
	int fault, hung;
	uint64_t rx, tx;		/* the rings it was given, taken once */
} far_end = { .took = -1 };

static void
far_receive_off(void)
{
	if (!far_end.receiving)
		far_end.hung = 1;
	far_end.receiving = far_end.carrier = 0;
}

static void
far_up(void)
{
	if (far_end.hung || far_end.open)
		return;
	far_end.open = 1;
	far_end.stopped = far_end.carrier = 0;
	WORD = PCINET_NETIF_OPEN;
	page.b[CFG_LINK_CHANGE] = 1;
	far_end.look_at = now + 500;
}

static void
far_down(void)
{
	if (far_end.hung || !far_end.open)
		return;
	far_end.down_from = now;
	far_end.left = -1;
	far_end.down_at = now + 30;
}

static void
far_step(void)
{
	if (far_end.hung)
		return;
	if (far_end.down_at == now) {
		if (far_end.left == -1 && WORD == PCINET_LINK_HOST_UP) {
			far_end.left = -2;		/* a bring-up under way is waited for */
			far_end.down_at = now + 2000;
		} else if (far_end.left < 0) {
			far_end.look_at = 0;
			if (!far_end.stopped) {
				far_end.stopped = 1;
				far_receive_off();
				if (far_end.hung)
					return;
			}
			far_end.left = WORD == PCINET_LINK_IS_DOWN ? 0 : 132;
			if (far_end.left != 0) {
				WORD = PCINET_NETIF_STOP;
				page.b[CFG_LINK_CHANGE] = 1;
			}
			far_end.down_at = now + 30;
		} else if (far_end.left == 0 || WORD == PCINET_LINK_IS_DOWN) {
			far_end.open = 0;
			far_end.down_at = 0;
			far_end.took = now - far_end.down_from;
		} else {
			far_end.left--;
			far_end.down_at = now + 30;
		}
	}
	if (far_end.look_at == now && now != 0) {
		far_end.look_at = now + 500;
		if (page.b[CFG_LINK_CHANGE] != 0 && WORD == PCINET_NETIF_STOP) {
			far_receive_off();
			WORD = PCINET_LINK_IS_DOWN;
			page.b[CFG_LINK_CHANGE] = 0;
		} else if (page.b[CFG_LINK_CHANGE] != 0 && WORD == PCINET_LINK_HOST_UP) {
			if (far_end.rx == 0) {
				memcpy(&far_end.rx, page.b + CFG_RX_Q_PHYS, 8);
				memcpy(&far_end.tx, page.b + CFG_TX_Q_PHYS, 8);
			}
			if (far_end.receiving)
				far_end.fault = 1;
			far_end.receiving = far_end.carrier = 1;
			WORD = PCINET_LINK_ESTABLISHED;
		}
	}
}

static struct ifnet ifn = { .link = LINK_STATE_DOWN };
static struct npumgmt_softc soft;

static void
host_flags(int up)
{
	ifn.flags = up ? ifn.flags | IFF_UP : ifn.flags & ~IFF_UP;
	npumgmt_ioctl(&ifn, SIOCSIFFLAGS, NULL);
}

/* argv: how long to run, and what happens when - "2000:far-down". */
int
main(int argc, char **argv)
{
	static uint32_t rx[Q_STRUCT_SIZE / 4], tx[Q_STRUCT_SIZE / 4];
	int end, i, tick = 10;

	if (argc < 2)
		return (2);
	verbose = getenv("VERBOSE") != NULL;
	end = atoi(argv[1]);
	soft.ifp = &ifn;
	soft.rx.ctl = rx;
	soft.tx.ctl = tx;
	soft.rx.ctl_phys = 0x1cdf4a540;
	soft.tx.ctl_phys = 0x1cdf4a600;
	soft.link = -1;
	ifn.softc = &soft;
	armed = -1;
	for (now = 0; now <= end; now++) {
		for (i = 2; i < argc; i++) {
			const char *what = strchr(argv[i], ':');

			if (what == NULL)
				return (2);
			if (atoi(argv[i]) != now)
				continue;
			what++;
			if (strcmp(what, "attach") == 0) {	/* npumgmt_attach's last lines */
				soft.running = 1;
				WORD = PCINET_LINK_IS_DOWN;
				armed = now + tick;
			} else if (strcmp(what, "host-up") == 0)
				host_flags(1);
			else if (strcmp(what, "host-down") == 0)
				host_flags(0);
			else if (strcmp(what, "far-up") == 0)
				far_up();
			else if (strcmp(what, "far-down") == 0)
				far_down();
			else if (strcmp(what, "dead") == 0)
				dead = 1;
			else if (strcmp(what, "bad-index") == 0)
				soft.rx.fault = 1;
			else if (strcmp(what, "unseen") == 0) {	/* its NETIF_OPEN read, and never answered */
				WORD = PCINET_NETIF_OPEN;
				soft.link = PCINET_NETIF_OPEN;
				soft.published = 1;
			} else
				return (2);
		}
		far_step();
		if (armed == now) {
			armed = -1;
			locked = 1;
			npumgmt_tick(&soft);
			locked = 0;
		}
	}
	printf("word %u up %d running %d published %d publishes %d lines %d writes %d over_up %d downs %d "
		"up_at %d carrier %d fault %d hung %d took %d rings %d polled %d\n", WORD, ifn.link == LINK_STATE_UP,
		(ifn.drv & IFF_DRV_RUNNING) != 0, soft.published, publishes, lines, writes, over_up, ifn.downs,
		ifn.up_at, far_end.carrier, far_end.fault, far_end.hung, far_end.took,
		far_end.rx == soft.rx.ctl_phys && far_end.tx == soft.tx.ctl_phys, armed > end);
	return (0);
}
"""

# the coprocessor's end opens before this host's driver attaches, as at every boot; the link is up by 1000 ms
BOOT = ('100:far-up', '200:attach', '300:host-up')


class OpenedAgain(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-mgmt-opened-again-')
        text = read(NPUMGMT)
        source = HARNESS.replace('@DEFINES@', '\n'.join(define(text, name) or '' for name in DEFINES))
        source = source.replace('@FUNCTIONS@', '\n'.join(function(text, name) or '' for name in FUNCTIONS))
        c = os.path.join(cls.tmp, 'mgmt.c')
        cls.exe = os.path.join(cls.tmp, 'mgmt')
        with open(c, 'w', encoding='utf-8', newline='\n') as f:
            f.write(source)
        done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-o',
                               cls.exe, c], capture_output=True, text=True)
        if done.returncode != 0:
            raise AssertionError('the functions did not compile with every warning fatal:\n%s' % done.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def play(self, end, *events, polled=1):
        ran = subprocess.run([self.exe, str(end)] + list(events), capture_output=True, text=True, timeout=60,
                             env=dict(os.environ, VERBOSE='1'))
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        words = ran.stdout.split()
        r = dict((k, int(v)) for k, v in zip(words[0::2], words[1::2]))
        self.assertEqual((r['fault'], r['hung']), (0, 0), 'the coprocessor\'s kernel:\n' + ran.stderr)
        self.assertEqual(r['polled'], polled, 'whether the tick is still armed')
        return r, ran.stderr

    def is_up(self, r, said):
        self.assertEqual((r['word'], r['up'], r['running'], r['carrier'], r['rings']), (0x83, 1, 1, 1, 1), said)

    def test_the_parts_are_in_the_source(self):
        text = read(NPUMGMT)
        for name in FUNCTIONS:
            self.assertIsNotNone(function(text, name), name)
        for name in DEFINES:
            self.assertIsNotNone(define(text, name), name)

    def test_a_boot_brings_the_link_up_with_one_publication(self):
        r, said = self.play(2000, *BOOT)
        self.is_up(r, said)
        self.assertEqual((r['publishes'], r['downs']), (1, 0), said)
        # this host's own HOST_UP does not take its publication back
        self.assertIn('0x00 -> 0x82', said)
        self.assertIn('0x82 -> 0x83', said)

    def test_an_end_taken_down_and_set_up_again_comes_back_by_itself(self):
        r, said = self.play(6000, *BOOT, '2000:far-down', '4000:far-up')
        self.is_up(r, said)
        self.assertEqual((r['publishes'], r['downs']), (2, 1), said)
        self.assertLessEqual(r['up_at'], 4000 + 520, said)

    def test_the_run_on_the_xgs_136(self):
        """Its order: the end taken down, mvmgmt0 set up on the host by mgmt-link.sh, and the address told
        with the end set up again. The host's publication stood in the word by then."""
        r, said = self.play(9000, *BOOT, '2000:far-down', '6500:host-up', '7000:far-up')
        self.is_up(r, said)
        self.assertLessEqual(r['up_at'], 7000 + 520, said)

    def test_being_taken_down_is_answered_at_once(self):
        """The coprocessor holds its network's lock while it waits, some four seconds when nobody answers."""
        r, said = self.play(8000, *BOOT, '2000:far-down')
        self.assertTrue(0 < r['took'] <= 120, 'it took %d ms\n%s' % (r['took'], said))
        self.assertEqual((r['word'], r['up'], r['published'], r['running']), (0, 0, 0, 0), said)

    def test_an_end_left_down_is_answered_once_and_said_once(self):
        r, said = self.play(60000, *BOOT, '2000:far-down')
        boot, _ = self.play(1900, *BOOT)
        self.assertEqual(r['writes'] - boot['writes'], 1, said)
        self.assertEqual((r['lines'] - boot['lines'], r['publishes']), (2, 1), said)

    def test_an_end_opened_while_the_interface_is_down_waits_for_it(self):
        events = BOOT + ('2000:far-down', '3000:host-down', '4000:far-up')
        r, said = self.play(6000, *events)
        self.assertEqual((r['up'], r['publishes'], r['published']), (0, 1, 0), said)
        r, said = self.play(8000, *events, '6000:host-up')
        self.is_up(r, said)
        self.assertEqual(r['publishes'], 2, said)
        # and with a publication standing that nobody took: the end that opened takes it back
        events = BOOT + ('2000:far-down', '3000:host-up', '3500:host-down', '4000:far-up')
        r, said = self.play(6000, *events)
        self.assertEqual((r['up'], r['publishes'], r['published'], r['running']), (0, 2, 0, 0), said)
        r, said = self.play(8000, *events, '6000:host-up')
        self.is_up(r, said)

    def test_down_and_up_on_the_host_leaves_a_link_that_is_up_alone(self):
        """OPNsense, an owner or mgmt-link.sh set the interface down and up: nothing is written, and the
        coprocessor's receive is not started a second time."""
        events = ['%d:%s' % (2000 + 100 * i, ('host-down', 'host-up')[i % 2]) for i in range(20)]
        r, said = self.play(6000, *BOOT, *events)
        self.is_up(r, said)
        self.assertEqual((r['publishes'], r['downs'], r['over_up']), (1, 0, 0), said)

    def test_up_while_the_coprocessor_has_not_taken_it_yet_publishes_nothing_more(self):
        """HOST_UP can turn LINK_ESTABLISHED at any moment: published over it, a second HOST_UP could land on
        a link just established."""
        r, said = self.play(3000, *BOOT, *['%d:host-up' % t for t in range(310, 800, 7)])
        self.is_up(r, said)
        self.assertEqual(r['publishes'], 1, said)

    def test_a_down_and_up_on_the_host_answers_an_end_still_waiting(self):
        """Its NETIF_OPEN read and not answered, whatever the reason: the interface's next up answers it."""
        events = BOOT + ('2000:far-down', '4000:far-up', '4000:unseen')
        r, said = self.play(6000, *events)
        self.assertEqual((r['word'], r['up'], r['carrier']), (0x80, 0, 0), said)
        r, said = self.play(8000, *events, '6000:host-down', '6010:host-up')
        self.is_up(r, said)

    def test_again_and_again(self):
        events = []
        for i in range(20):
            events += ['%d:far-down' % (2000 + 3000 * i), '%d:far-up' % (3500 + 3000 * i)]
        r, said = self.play(64000, *BOOT, *events)
        self.is_up(r, said)
        self.assertEqual((r['publishes'], r['downs']), (21, 20), said)

    def test_one_taken_down_at_once_after_it_opened(self):
        """The coprocessor hangs when an end it opened is taken down before anybody answered it; answered
        within a tick, it is not."""
        r, said = self.play(12000, *BOOT, '2000:far-down', '4000:far-up', '4005:far-down', '9000:far-up')
        self.is_up(r, said)

    def test_a_coprocessor_that_is_gone_is_written_nothing(self):
        r, said = self.play(9000, *BOOT, '2000:dead', '4000:host-down')
        boot, _ = self.play(1900, *BOOT)
        self.assertEqual(r['writes'], boot['writes'], said)
        self.assertEqual((r['up'], r['downs'], r['running']), (0, 1, 0), said)

    def test_a_ring_index_out_of_range_still_stops_the_link_for_good(self):
        """The driver asks for that stop itself, and its tick ends with it: the coprocessor answers it, and
        neither an end opened again nor the interface's down and up hands it these rings a second time."""
        r, said = self.play(9000, *BOOT, '2000:bad-index', '4000:far-up', '5000:host-down', '5010:host-up',
                            polled=0)
        self.assertEqual((r['word'], r['up'], r['running'], r['carrier'], r['publishes']), (0, 0, 0, 0, 1), said)

    def test_the_stop_this_host_writes_is_never_read_by_the_tick(self):
        """npumgmt_detach asks for the stop only once the tick has ended, and npumgmt_attach begins from a
        word it wrote: a NETIF_STOP or a NETIF_OPEN the tick reads is the coprocessor's."""
        text = read(NPUMGMT)
        body = function(text, 'npumgmt_detach')
        self.assertLess(body.index('callout_drain(&sc->poll);'), body.index('npumgmt_withdraw(sc)'))
        self.assertRegex(function(text, 'npumgmt_attach'),
                         r'cfg_wr4\(sc, CFG_LINK_STATUS, PCINET_LINK_IS_DOWN\);\n\tcallout_reset')
        body = function(text, 'npumgmt_publish')
        self.assertLess(body.index('PCINET_NETIF_OPEN);'), body.index('PCINET_LINK_HOST_UP);'))
        self.assertNotIn('MGMT_UNLOCK', body)


if __name__ == '__main__':
    unittest.main(verbosity=2)
