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
"""The inspector's ring is looked at by a look of its own, and not a tick late, on both families.

The ring the fast path sends inspected frames by belongs to a virtual function, and so does its interrupt: the
host never gets one. On the OCTEON TX family the watchdog's look served it, which lets a packet lie for a second
look a tick later, so every inspected frame waited one to two milliseconds in each direction; on the Armada
family that function's own poll did, a tick apart. octep_ips_look and npugiu_tick read the ring's head every
dp.ips_look_us, or ips.look_us, while its frames come.

octep_dp_oq_waits, the look and its helpers, the watchdog's look at a ring and the quiesce's part are cut out of
the one driver, the poll and what arms it out of the other, and compiled with stand-ins for the kernel's clock and
callout, every warning fatal.

Regression tests for: #1645

    python3 tools/test-ips-look.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCTEP_DP = os.path.join(ROOT, 'contrib', 'octep', 'octep_dp.c')
OCTEP_H = os.path.join(ROOT, 'contrib', 'octep', 'octep.h')
NPUGIU = os.path.join(ROOT, 'contrib', 'npuep', 'npugiu.c')
NPUGIU_H = os.path.join(ROOT, 'contrib', 'npuep', 'npugiu.h')
NPUFLOW = os.path.join(ROOT, 'contrib', 'npuep', 'npuflow.c')
NPUFLOW_H = os.path.join(ROOT, 'contrib', 'npuep', 'npuflow.h')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
FUNCTIONS = ('octep_dp_oq_waits', 'octep_ips_look_arm', 'octep_ips_look_kick', 'octep_ips_look_visit',
             'octep_ips_look', 'octep_dp_rxpeek_ring')
NPUEP_FUNCTIONS = ('npugiu_poll_ticks', 'npugiu_ips_soon', 'npugiu_head_there', 'npugiu_again', 'npugiu_tick')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\([^;{]*?\)\n\{.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def defines(text, prefix):
    return ''.join(re.findall(r'^#define\t%s\w+\t[^\n]*\n' % prefix, text, re.M))


# One clock in microseconds, a tick a thousand of them, and one callout: what is due is run as the clock
# goes by. Ring 0 is the inspector's, ring 3 a front port's; a frame put into a ring is a length word.
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned int u_int;
typedef int64_t sbintime_t;
#define SBT_1US 1
#undef be64toh
#define be64toh(x) (x)
#define OCTEP_DP_SIBLINGS_MAX 15
#define OCTEP_DP_BUF_STRIDE 64
#define OCTEP_RX_LEN_OFF 0
#define OCTEP_RX_PREFIX_LEN 82
#define OCTEP_DP_BUF_POISON_WORD 0xa5a5a5a5a5a5a5a5ULL
#define atomic_load_acq_int(p) (*(p))
#define atomic_store_rel_int(p, v) (*(p) = (v))
#define atomic_cmpset_int(p, o, n) (*(p) == (o) ? (*(p) = (n), 1) : 0)
@DEFINES@

struct callout { int armed; int64_t due; void (*fn)(void *); void *arg; int cpu; };
struct octep_dma { void *vaddr; };
struct octep_softc {
	struct callout dp_ips_look;
	volatile int dp_ips_look_on, dp_ips_look_last, dp_rx_quiesce, dp_oq_busy[OCTEP_DP_SIBLINGS_MAX + 1];
	int dp_ips_look_at, dp_ips_on, dp_up, gone;
	uint32_t dp_ips_look_us, dp_ips_ring, dp_oq_rsize, dp_oq_rd[OCTEP_DP_SIBLINGS_MAX + 1];
	uint32_t dp_rxpeek_head[OCTEP_DP_SIBLINGS_MAX + 1];
	uint64_t dp_ips_looks, dp_ips_look_found, dp_ips_look_taken, dp_rx_done, dp_rxpeek_found;
};

static int64_t now_us;
static int hz = 1000, mp_maxid = 7;
#define ticks ((int)(now_us / 1000))
static uint64_t ring0[8 * 8], ring3[8 * 8];
static struct octep_dma bufs0 = { ring0 }, bufs3 = { ring3 };
static int64_t visited_at;
static int visits, by_watchdog;

static int
callout_reset_sbt_on(struct callout *c, sbintime_t sbt, sbintime_t pr, void (*fn)(void *), void *arg,
    int cpu, int flags)
{
	(void)flags;
	if (pr < 0 || pr > sbt)
		exit(3);
	c->armed = 1;
	c->due = now_us + sbt;
	c->fn = fn;
	c->arg = arg;
	c->cpu = cpu;
	return (0);
}

static int
callout_stop(struct callout *c)
{
	c->armed = 0;
	return (1);
}

static struct octep_dma *
octep_dp_ring_bufs(struct octep_softc *sc, uint32_t ring)
{
	(void)sc;
	return (ring == 0 ? &bufs0 : &bufs3);
}

/* A visit: the head taken, if a frame is there, and when it was. */
static uint32_t
octep_dp_oq_service(struct octep_softc *sc, struct octep_dma *bufs, uint32_t ring, uint32_t budget,
    uint32_t *first, int stamp)
{
	uint64_t *b = (uint64_t *)bufs->vaddr + (size_t)sc->dp_oq_rd[ring] * 8;
	uint32_t n = 0;

	(void)first;
	(void)stamp;
	visits++;
	while (*b != OCTEP_DP_BUF_POISON_WORD && n < budget) {
		*b = OCTEP_DP_BUF_POISON_WORD;
		sc->dp_oq_rd[ring] = (sc->dp_oq_rd[ring] + 1) % sc->dp_oq_rsize;
		b = (uint64_t *)bufs->vaddr + (size_t)sc->dp_oq_rd[ring] * 8;
		n++;
		visited_at = now_us;
	}
	return (n);
}

static uint32_t
octep_dp_oq_sweep(struct octep_softc *sc, struct octep_dma *bufs, uint32_t ring, int watchdog)
{
	by_watchdog++;
	return (octep_dp_oq_service(sc, bufs, ring, sc->dp_oq_rsize, NULL, watchdog == 0));
}

static void octep_ips_look(void *arg);
@FUNCTIONS@

static struct octep_softc sc;
static int peek = 1;

/* The clock goes on by us: each tick the watchdog's look, and the callout whenever it is due. */
static void
go(int64_t us)
{
	int64_t end = now_us + us;

	while (now_us < end) {
		now_us++;
		if (peek && now_us % 1000 == 0 && sc.dp_rx_quiesce == 0) {
			(void)octep_dp_rxpeek_ring(&sc, &bufs0, 0);
			(void)octep_dp_rxpeek_ring(&sc, &bufs3, 3);
		}
		if (sc.dp_ips_look.armed && sc.dp_ips_look.due <= now_us) {
			sc.dp_ips_look.armed = 0;
			sc.dp_ips_look.fn(sc.dp_ips_look.arg);
		}
	}
}

/* A frame lands in a ring; how long until it is taken, as the clock goes on. */
static int64_t
lands(uint32_t ring)
{
	uint64_t *b = (ring == 0 ? ring0 : ring3) + (size_t)sc.dp_oq_rd[ring] * 8;
	int64_t at = now_us;

	*b = 200;
	visited_at = -1;
	while (visited_at < 0 && now_us < at + 5000)
		go(1);
	return (visited_at < 0 ? -1 : visited_at - at);
}

static void
fresh(void)
{
	memset(&sc, 0, sizeof(sc));
	memset(ring0, 0xa5, sizeof(ring0));
	memset(ring3, 0xa5, sizeof(ring3));
	now_us = 1000000;
	visits = by_watchdog = 0;
	peek = 1;
	sc.dp_up = sc.dp_ips_on = 1;
	sc.dp_ips_look_us = OCTEP_IPS_LOOK_US;
	sc.dp_ips_look_at = ticks - hz;
	sc.dp_oq_rsize = 8;
}

#define SAY(name, value) printf("%s %lld\n", name, (long long)(value))

int
main(void)
{
	int64_t worst = 0, n;
	uint64_t looks;
	int i;

	/* frames that follow one another, each at another moment of the tick */
	fresh();
	octep_ips_look_kick(&sc);
	for (i = 0; i < 200; i++) {
		go(137);
		n = lands(0);
		worst = n < 0 || n > worst ? (n < 0 ? 999999 : n) : worst;
	}
	SAY("busy_worst", worst);
	SAY("busy_by_watchdog", by_watchdog);
	SAY("busy_cpu", sc.dp_ips_look.cpu);
	SAY("busy_taken", sc.dp_ips_look_taken);

	/* none for 50 ms: the looks are further apart, and still far less than a tick */
	go(50000);
	looks = sc.dp_ips_looks;
	go(10000);
	SAY("quiet_looks_10ms", sc.dp_ips_looks - looks);
	SAY("quiet_wait", lands(0));

	/* none for a second: no look at all, the callout not armed */
	go(1100000);
	looks = sc.dp_ips_looks;
	go(100000);
	SAY("idle_looks", sc.dp_ips_looks - looks);
	SAY("idle_armed", sc.dp_ips_look.armed);
	SAY("idle_on", sc.dp_ips_look_on);
	/* a frame then: the watchdog's look finds it at the next tick, and the look goes on from there */
	go(1300 - now_us % 1000);
	SAY("idle_wait", lands(0));
	go(321);
	SAY("idle_next_wait", lands(0));

	/* a connection made inspected begins it before its first frame */
	go(1100000);
	octep_ips_look_kick(&sc);
	go(3000);
	SAY("made_wait", lands(0));

	/* a front port's ring keeps its second look: an interrupt may be on its way */
	go(400);
	SAY("front_wait", lands(3));
	SAY("front_by_watchdog", by_watchdog);

	/* ips_look_us 0: the watchdog's look alone, as it was, its second look included */
	fresh();
	sc.dp_ips_look_us = 0;
	octep_ips_look_kick(&sc);
	SAY("off_armed", sc.dp_ips_look.armed);
	go(400);
	SAY("off_wait", lands(0));
	SAY("off_by_watchdog", by_watchdog);
	/* set to 0 while it runs: it stops by itself */
	fresh();
	octep_ips_look_kick(&sc);
	go(2000);
	sc.dp_ips_look_us = 0;
	go(2000);
	SAY("turned_off_armed", sc.dp_ips_look.armed);
	/* and 1 us is not obeyed: ten is the least */
	fresh();
	sc.dp_ips_look_us = 1;
	octep_ips_look_kick(&sc);
	go(1000);
	SAY("least_looks_1ms", sc.dp_ips_looks);

	/* a quiesce: nothing armed behind its back, nothing visited, and begun again after it */
	fresh();
	octep_ips_look_kick(&sc);
	go(2000);
	sc.dp_rx_quiesce = 1;
	@QUIESCE@
	octep_ips_look_kick(&sc);
	SAY("quiesce_armed", sc.dp_ips_look.armed);
	ring0[(size_t)sc.dp_oq_rd[0] * 8] = 200;
	visits = 0;
	go(5000);
	SAY("quiesce_visits", visits);
	sc.dp_rx_quiesce = 0;
	visited_at = -1;
	n = now_us;
	go(1100);
	SAY("quiesce_after", visited_at < 0 ? -1 : visited_at - n);
	/* the same with the look under way when the quiesce is set: it does not arm itself again */
	sc.dp_rx_quiesce = 1;
	octep_ips_look(&sc);
	sc.dp_ips_look.armed = 0;
	octep_ips_look(&sc);
	SAY("quiesce_rearmed", sc.dp_ips_look.armed);

	/* the callout lost while the look is thought to be on: the watchdog serves the ring and arms it anew */
	fresh();
	octep_ips_look_kick(&sc);
	go(2000);
	sc.dp_ips_look.armed = 0;
	go(5500);
	SAY("lost_wait", lands(0));
	go(60);
	SAY("lost_armed", sc.dp_ips_look.armed);

	/* somebody is inside the ring: the watchdog's look leaves it to them */
	fresh();
	sc.dp_oq_busy[0] = 1;
	ring0[0] = 200;
	visits = 0;
	(void)octep_dp_rxpeek_ring(&sc, &bufs0, 0);
	SAY("held_visits", visits);

	/* off the bus, or the datapath down: no look */
	fresh();
	octep_ips_look_kick(&sc);
	sc.gone = 1;
	go(1000);
	SAY("gone_armed", sc.dp_ips_look.armed);
	fresh();
	octep_ips_look_kick(&sc);
	sc.dp_up = 0;
	go(1000);
	SAY("down_armed", sc.dp_ips_look.armed);
	/* no inspector's function, as with the vendor's layout without one: nothing is armed */
	fresh();
	sc.dp_ips_on = 0;
	octep_ips_look_kick(&sc);
	SAY("none_armed", sc.dp_ips_look.armed);
	return (0);
}
'''


# The Armada family's: two functions' polls by one clock, the front ports' and the inspector's. A frame is a cookie
# at the head of a ring; what npugiu_rx takes is with the stack when npugiu_deliver has had it.
NPUEP_HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned int u_int;
typedef int64_t sbintime_t;
#define SBT_1US 1
#undef le64toh
#define le64toh(x) (x)
#define MA_OWNED 0
#define mtx_assert(m, w) ((void)(m))
#define GIU_LOCK(sc) ((sc)->mtx++)
#define GIU_UNLOCK(sc) ((sc)->mtx--)
#define IFF_DRV_OACTIVE 1
#define NPUGIU_NUM_QS 4
#define RING 8
#define atomic_load_acq_int(p) (*(p))
#define atomic_store_rel_int(p, v) (*(p) = (v))
@DEFINES@

struct mbuf { int got; };
struct callout { int armed; int64_t due; void (*fn)(void *); void *arg; };
struct npugiu_ring { uint8_t *desc; int len, descsz; uint32_t shadow; };
struct npugiu_port { void *ifp; };
struct npugiu_softc {
	struct callout poll;
	int mtx, running, datapath, is_vf, poll_ms, poll_at, rx_budget;
	struct npugiu_ring rx[1];
	struct npugiu_port port[2];
	uint8_t d[RING * AGNIC_RXD_SIZE];
	int polls, drains, beats, passes, taken, went;
	int64_t handed_at;
};

static int64_t now_us;
static int hz = 1000, npuep_nfront = 2;
#define ticks ((int)(now_us / 1000))
static u_int begun[NPUFLOW_RX_PASSES];
static struct mbuf up;
static struct npugiu_softc pf, vf, *passing;

#define callout_reset(c, t, f, a) ((c)->armed = 1, (c)->due = (now_us / 1000 + (t)) * 1000, (c)->fn = (f), (c)->arg = (a))
#define callout_reset_sbt(c, s, p, f, a, g) \
	((void)((p) > (s) ? exit(3) : (void)0), (void)(g), (c)->armed = 1, (c)->due = now_us + (s), (c)->fn = (f), (c)->arg = (a))

static uint8_t *desc_at(struct npugiu_ring *r, uint32_t i) { return (r->desc + (size_t)i * (size_t)r->descsz); }
static void npuflow_rx_pass(int which) { begun[which]++; }
static void npugiu_drain(struct npugiu_softc *sc) { sc->drains++; }
static void npugiu_hb_tick(struct npugiu_softc *sc) { sc->beats++; }
/* what waits for room on its way back to the fast path: tools/test-inspector.py */
static void npugiu_ips_go(struct npugiu_softc *sc) { sc->went++; }
static int npugiu_nm_take(struct npugiu_softc *sc, uint32_t *kick) { (void)sc; (void)kick; return (0); }
static void npugiu_nm_kick(struct npugiu_softc *sc, const uint32_t *kick) { (void)sc; (void)kick; }
static void if_setdrvflagbits(void *ifp, int set, int clear) { (void)ifp; (void)set; (void)clear; }
static void npugiu_start_locked(struct npugiu_port *pt) { (void)pt; }

static uint64_t *
head(struct npugiu_softc *sc)
{
	return ((uint64_t *)(void *)(desc_at(&sc->rx[0], sc->rx[0].shadow) + AGNIC_RXD_COOKIE));
}

static int
npugiu_rx(struct npugiu_softc *sc, int budget, struct mbuf **h, struct mbuf **t, struct mbuf **ih, struct mbuf **it)
{
	int n = 0;

	(void)t; (void)ih; (void)it;
	sc->passes++;
	while (n < budget && *head(sc) != AGNIC_COOKIE_DRIVER_WATERMARK) {
		*head(sc) = AGNIC_COOKIE_DRIVER_WATERMARK;
		sc->rx[0].shadow = (sc->rx[0].shadow + 1) % RING;
		n++;
	}
	if (n != 0) {
		*h = &up;
		passing = sc;
		sc->taken += n;
	}
	return (n);
}

/* With the lock dropped, the pass said to be under way, and the next one armed already. */
static int bad_handing;
static void
npugiu_deliver(struct mbuf *h, struct mbuf *ih)
{
	(void)h; (void)ih;
	if (passing->mtx != 0 || !passing->poll.armed ||
			begun[passing->is_vf ? NPUFLOW_RX_INSPECTOR : NPUFLOW_RX_TICK] % 2 == 0)
		bad_handing++;
	passing->handed_at = now_us;
}

@STATE@
static void npugiu_tick(void *arg);
@FUNCTIONS@

static void
one(struct npugiu_softc *sc)
{
	if (!sc->poll.armed || sc->poll.due > now_us)
		return;
	sc->poll.armed = 0;
	sc->polls++;
	sc->mtx = 1;
	sc->poll.fn(sc->poll.arg);
	sc->mtx = 0;
}

static void
go(int64_t us)
{
	int64_t end = now_us + us;

	while (now_us < end) {
		now_us++;
		one(&pf);
		one(&vf);
	}
}

static int64_t
lands(struct npugiu_softc *sc)
{
	int64_t at = now_us;

	*head(sc) = 7;
	sc->handed_at = -1;
	while (sc->handed_at < 0 && now_us < at + 5000)
		go(1);
	return (sc->handed_at < 0 ? -1 : sc->handed_at - at);
}

static void
start(struct npugiu_softc *sc, int is_vf)
{
	int i;

	memset(sc, 0, sizeof(*sc));
	sc->is_vf = is_vf;
	sc->running = sc->datapath = sc->poll_ms = 1;
	sc->rx_budget = 1024;
	sc->rx[0].desc = sc->d;
	sc->rx[0].len = RING;
	sc->rx[0].descsz = AGNIC_RXD_SIZE;
	for (i = 0; i < RING; i++)
		*(uint64_t *)(void *)(desc_at(&sc->rx[0], (uint32_t)i) + AGNIC_RXD_COOKIE) = AGNIC_COOKIE_DRIVER_WATERMARK;
	callout_reset(&sc->poll, npugiu_poll_ticks(sc), npugiu_tick, sc);
}

static void
fresh(void)
{
	now_us = 1000000;
	memset(begun, 0, sizeof(begun));
	npugiu_ips_look_us = NPUGIU_IPS_LOOK_US;
	npugiu_ips_looks = npugiu_ips_look_found = npugiu_ips_look_taken = 0;
	npugiu_ips_look_last = ticks - hz;
	start(&pf, 0);
	start(&vf, 1);
}

#define SAY(name, value) printf("%s %lld\n", name, (long long)(value))

int
main(void)
{
	int64_t worst = 0, n, from;
	int i;

	/* before any: both polls a tick apart, and every one a whole pass */
	fresh();
	go(100500);
	SAY("before_pf_polls", pf.polls);
	SAY("before_vf_polls", vf.polls);
	SAY("before_vf_drains", vf.drains);
	SAY("before_looks", npugiu_ips_looks);

	/* frames that follow one another, each at another moment of the tick */
	npugiu_ips_soon();
	go(2000);
	from = now_us;
	pf.polls = vf.drains = vf.passes = vf.taken = 0;
	npugiu_ips_look_taken = 0;
	for (i = 0; i < 200; i++) {
		go(137);
		n = lands(&vf);
		worst = n < 0 || n > worst ? (n < 0 ? 999999 : n) : worst;
	}
	n = now_us / 1000 - from / 1000;
	SAY("busy_worst", worst);
	SAY("busy_taken", vf.taken);
	/* the front ports' poll is as it was, and the inspector's whole passes are still one a tick */
	SAY("busy_pf_polls_off", pf.polls - n);
	SAY("busy_vf_drains_off", vf.drains - n);
	/* and a pass is made between two ticks only for a frame that is there */
	SAY("busy_passes_off", (int64_t)vf.passes - vf.drains - (int64_t)npugiu_ips_look_found);
	SAY("busy_by_looks", npugiu_ips_look_taken > 150);
	/* what waits on its way back is asked for by every one of them, with a frame at the ring's head or none */
	SAY("waiting_asked_off", vf.went - vf.polls);
	SAY("waiting_asked_of_the_ports", pf.went);

	/* none for 50 ms: further apart, and still far less than a tick */
	go(50000);
	n = vf.polls;
	go(10000);
	SAY("quiet_polls_10ms", vf.polls - n);
	SAY("quiet_wait", lands(&vf));

	/* none for a second: the poll is a tick's again */
	go(1100000);
	n = vf.polls;
	go(100000);
	SAY("idle_polls_100ms", vf.polls - n);
	go(1300 - now_us % 1000);
	SAY("idle_wait", lands(&vf));
	go(321);
	SAY("idle_next_wait", lands(&vf));

	/* a connection made inspected begins them with the next tick, before its first frame */
	go(1100000);
	npugiu_ips_soon();
	go(3000);
	SAY("made_wait", lands(&vf));
	/* the front ports' function is never looked at between two ticks, whatever it has */
	go(400 - now_us % 1000 + 1000);
	SAY("front_wait", lands(&pf));

	/* look_us 0: the tick alone, as it was; set while the looks go on, too */
	fresh();
	npugiu_ips_look_us = 0;
	npugiu_ips_soon();
	go(5400);
	SAY("off_wait", lands(&vf));
	SAY("off_looks", npugiu_ips_looks);
	fresh();
	npugiu_ips_soon();
	go(3000);
	npugiu_ips_look_us = 0;
	go(3000);
	n = vf.polls;
	go(10000);
	SAY("turned_off_polls_10ms", vf.polls - n);
	/* and 1 us is not obeyed: ten is the least */
	fresh();
	npugiu_ips_look_us = 1;
	npugiu_ips_soon();
	go(2000);
	n = vf.polls;
	go(1000);
	SAY("least_polls_1ms", vf.polls - n);
	/* a tick, and more than one, are the tick: no setting makes the poll slower than it was */
	for (i = 1000; i <= 1000000; i *= 1000) {
		fresh();
		npugiu_ips_look_us = (uint32_t)i;
		npugiu_ips_soon();
		go(2000);
		n = vf.polls;
		go(10000);
		SAY(i == 1000 ? "a_tick_polls_10ms" : "a_second_polls_10ms", vf.polls - n);
	}

	/* stopped: not armed again, by a look or by a tick */
	fresh();
	npugiu_ips_soon();
	go(3100);
	vf.running = 0;
	go(3000);
	SAY("stopped_armed", vf.poll.armed);
	/* its rings gone, as after the goodbye: no look at them, and the tick goes on */
	fresh();
	npugiu_ips_soon();
	go(3000);
	vf.datapath = 0;
	vf.rx[0].desc = NULL;
	go(3000);
	SAY("no_rings_armed", vf.poll.armed);

	SAY("bad_handing", bad_handing);
	SAY("passes_odd", (begun[NPUFLOW_RX_TICK] | begun[NPUFLOW_RX_INSPECTOR]) & 1);
	return (0);
}
'''


def compiled(source):
    """What the C source prints, as a dict, compiled with every warning fatal."""
    tmp = tempfile.mkdtemp(prefix='test-ips-look-')
    try:
        c, exe = os.path.join(tmp, 'look.c'), os.path.join(tmp, 'look')
        with open(c, 'w', encoding='utf-8', newline='\n') as f:
            f.write(source)
        done = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror',
                               '-Wno-unused-function', '-o', exe, c], capture_output=True, text=True)
        if done.returncode != 0:
            raise AssertionError('did not compile with every warning fatal:\n' + done.stderr)
        ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        if ran.returncode != 0:
            raise AssertionError('rc %d: %s%s' % (ran.returncode, ran.stdout, ran.stderr))
        return {k: int(v) for k, v in (line.split() for line in ran.stdout.splitlines())}
    finally:
        shutil.rmtree(tmp, True)


def cut_out(text, names, source):
    cut = [function(text, name) for name in names]
    missing = [n for n, c in zip(names, cut) if c is None]
    if missing:
        raise AssertionError('not in %s: %s' % (source, ', '.join(missing)))
    return '\n'.join(cut)


def run_npuep():
    """The Armada family's answers as a dict."""
    text = read(NPUGIU)
    state = re.search(r'^uint32_t npugiu_ips_look_us = .*?^static volatile int npugiu_ips_look_last;', text, re.S | re.M)
    if state is None:
        raise AssertionError('not in npugiu.c: what the looks count')
    known = defines(text, 'NPUGIU_IPS_LOOK_') + defines(read(NPUFLOW_H), 'NPUFLOW_RX_')
    known += ''.join(re.findall(r'^#define\t(?:AGNIC_RXD_COOKIE|AGNIC_RXD_SIZE|AGNIC_COOKIE_DRIVER_WATERMARK)\t[^\n]*\n',
                                read(NPUGIU_H), re.M))
    return compiled(NPUEP_HARNESS.replace('@DEFINES@', known).replace('@STATE@', state.group(0))
                    .replace('@FUNCTIONS@', cut_out(text, NPUEP_FUNCTIONS, 'npugiu.c')))


def run():
    """The OCTEON TX family's answers as a dict."""
    text = read(OCTEP_DP)
    cut = cut_out(text, FUNCTIONS, 'octep_dp.c')
    quiesce = function(text, 'octep_dp_rx_quiesce')
    part = re.search(r'^\tif \(sc->dp_ips_on != 0\) \{\n(.*?)^\t\}\n', quiesce, re.S | re.M)
    if part is None:
        raise AssertionError('octep_dp_rx_quiesce does not stop the look')
    source = HARNESS.replace('@DEFINES@', defines(read(OCTEP_H), 'OCTEP_IPS_LOOK_')).replace('@FUNCTIONS@', cut)
    return compiled(source.replace('@QUIESCE@', part.group(1).replace('callout_drain(', '(void)callout_stop(')
                                   .replace('sc->', '(&sc)->')))


@unittest.skipIf(CC is None, 'no C compiler here')
class Look(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.is_ = run()

    def test_an_inspected_frame_waits_one_look_and_not_a_tick(self):
        self.assertLessEqual(self.is_['busy_worst'], 51)
        self.assertEqual(self.is_['busy_taken'], 200)
        self.assertEqual(self.is_['busy_by_watchdog'], 0)

    def test_it_runs_on_the_last_cpu_and_not_on_the_watchdogs(self):
        self.assertEqual(self.is_['busy_cpu'], 7)

    def test_without_frames_the_looks_are_further_apart_and_then_none(self):
        self.assertEqual(self.is_['quiet_looks_10ms'], 40)
        self.assertLessEqual(self.is_['quiet_wait'], 251)
        for k in ('idle_looks', 'idle_armed', 'idle_on'):
            self.assertEqual(self.is_[k], 0, k)

    def test_the_first_frame_after_that_waits_for_one_tick_and_not_two(self):
        self.assertEqual(self.is_['idle_wait'], 700)
        self.assertLessEqual(self.is_['idle_next_wait'], 51)

    def test_a_connection_made_inspected_begins_it_before_its_frames_come(self):
        self.assertLessEqual(self.is_['made_wait'], 51)

    def test_a_front_ports_ring_keeps_its_second_look(self):
        self.assertGreater(self.is_['front_wait'], 1000)
        self.assertEqual(self.is_['front_by_watchdog'], 1)

    def test_0_leaves_the_ring_to_the_watchdogs_look_as_it_was(self):
        self.assertEqual(self.is_['off_armed'], 0)
        self.assertGreater(self.is_['off_wait'], 1000)
        self.assertEqual(self.is_['off_by_watchdog'], 1)
        self.assertEqual(self.is_['turned_off_armed'], 0)

    def test_ten_microseconds_is_the_least(self):
        self.assertEqual(self.is_['least_looks_1ms'], 100)

    def test_a_quiesce_leaves_nothing_armed_and_the_look_comes_back_after_it(self):
        self.assertEqual(self.is_['quiesce_armed'], 0)
        self.assertEqual(self.is_['quiesce_visits'], 0)
        self.assertEqual(self.is_['quiesce_rearmed'], 0)
        self.assertGreaterEqual(self.is_['quiesce_after'], 0)
        self.assertLessEqual(self.is_['quiesce_after'], 1000)

    def test_a_look_that_is_lost_is_made_up_for_by_the_watchdog(self):
        self.assertGreaterEqual(self.is_['lost_wait'], 0)
        self.assertLessEqual(self.is_['lost_wait'], 1000)
        self.assertEqual(self.is_['lost_armed'], 1)

    def test_the_watchdog_leaves_a_ring_somebody_is_inside(self):
        self.assertEqual(self.is_['held_visits'], 0)

    def test_nothing_is_armed_without_the_device_the_datapath_or_the_ring(self):
        for k in ('gone_armed', 'down_armed', 'none_armed'):
            self.assertEqual(self.is_[k], 0, k)


@unittest.skipIf(CC is None, 'no C compiler here')
class LookOfTheArmadaFamily(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.is_ = run_npuep()

    def test_every_look_and_every_tick_asks_for_what_waits_on_its_way_back(self):
        self.assertEqual(self.is_['waiting_asked_off'], 0)
        self.assertEqual(self.is_['waiting_asked_of_the_ports'], 0)

    def test_an_inspected_frame_waits_one_look_and_not_a_tick(self):
        self.assertLessEqual(self.is_['busy_worst'], 51)
        self.assertEqual(self.is_['busy_taken'], 200)
        self.assertEqual(self.is_['busy_by_looks'], 1)

    def test_before_any_is_inspected_the_poll_is_a_ticks_as_it_was(self):
        for k in ('before_pf_polls', 'before_vf_polls', 'before_vf_drains'):
            self.assertEqual(self.is_[k], 100, k)
        self.assertEqual(self.is_['before_looks'], 0)

    def test_between_two_ticks_nothing_is_read_across_the_bus_without_a_frame(self):
        self.assertEqual(self.is_['busy_vf_drains_off'], 0)
        self.assertEqual(self.is_['busy_passes_off'], 0)

    def test_the_front_ports_poll_is_left_as_it_was(self):
        self.assertEqual(self.is_['busy_pf_polls_off'], 0)
        self.assertEqual(self.is_['front_wait'], 600)

    def test_without_frames_the_looks_are_further_apart_and_then_the_tick_alone(self):
        self.assertEqual(self.is_['quiet_polls_10ms'], 40)
        self.assertLessEqual(self.is_['quiet_wait'], 251)
        self.assertEqual(self.is_['idle_polls_100ms'], 100)

    def test_the_first_frame_after_that_waits_for_the_tick(self):
        self.assertEqual(self.is_['idle_wait'], 700)
        self.assertLessEqual(self.is_['idle_next_wait'], 51)

    def test_a_connection_made_inspected_begins_them_before_its_frames_come(self):
        self.assertLessEqual(self.is_['made_wait'], 51)

    def test_0_leaves_the_ring_to_the_tick_as_it_was(self):
        self.assertEqual(self.is_['off_wait'], 600)
        self.assertEqual(self.is_['off_looks'], 0)
        self.assertEqual(self.is_['turned_off_polls_10ms'], 10)

    def test_ten_microseconds_is_the_least(self):
        self.assertEqual(self.is_['least_polls_1ms'], 100)

    def test_a_distance_of_a_tick_or_more_is_the_tick(self):
        self.assertEqual(self.is_['a_tick_polls_10ms'], 10)
        self.assertEqual(self.is_['a_second_polls_10ms'], 10)

    def test_a_function_that_stops_is_not_polled_again_and_rings_that_are_gone_are_not_read(self):
        self.assertEqual(self.is_['stopped_armed'], 0)
        self.assertEqual(self.is_['no_rings_armed'], 1)

    def test_frames_go_up_without_the_lock_inside_a_pass_of_its_own_and_with_the_next_poll_armed(self):
        self.assertEqual(self.is_['bad_handing'], 0)
        self.assertEqual(self.is_['passes_odd'], 0)


class Text(unittest.TestCase):
    """What the harnesses cannot see: where the drivers begin the look and where the one ends it."""

    def setUp(self):
        self.text = read(OCTEP_DP)

    def test_a_connection_made_inspected_kicks_it(self):
        self.assertIn('octep_ips_look_kick(sc);', function(self.text, 'octep_ips_mark'))
        mark = function(read(NPUFLOW), 'npuflow_ips_mark')
        self.assertLess(mark.index('c->ips = 1;'), mark.index('npugiu_ips_soon();'))
        self.assertLess(mark.index('npugiu_ips_soon();'), mark.index('} else {'))

    def test_a_stop_drains_it_before_the_rings_go(self):
        stop = function(self.text, 'octep_dp_stop')
        drain = stop.index('callout_drain(&sc->dp_ips_look);')
        self.assertLess(stop.index('sc->dp_ips_on = 0;'), drain)
        self.assertLess(drain, stop.index('octep_dp_siblings_stop(sc);'))

    def test_the_callout_is_made_before_the_ring_is_said_to_be_there(self):
        start = function(self.text, 'octep_dp_start')
        self.assertLess(start.index('callout_init(&sc->dp_ips_look, 1);'), start.index('sc->dp_ips_on = 1;'))


if __name__ == '__main__':
    unittest.main()
