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
"""The ARMADA driver with a network agent that answers nothing, away from any appliance: the front ports'
bring-up and the link poll of contrib/npuep/npunwa.c against a mailbox another program answers, or does not.

#1503: an agent that has published its window and gives no answer was asked three times for each port's
address and once to bring it up, thirty seconds each, and called ready at the end with no port up, and
none was asked again before the next restart. Now:

  - the first request without an answer ends the round: said once, nwa.silent 1 and nwa.ready 0, and the
    ports are asked again for as long as it takes; they come up when the agent answers, with the addresses
    made at attach. An agent that stops between two ports leaves the ones it brought up working, and the
    others come up at their turn in the link poll;
  - an agent that answers and refuses every port is not ready either: said once, asked again every ten
    seconds. One port that refuses beside others that are up is asked three times;
  - an agent that stops later is said once and its return once, the ports' links seen again from there;
  - a request that got no answer is taken back, so that an agent that comes back between two requests does
    not hold the window for good; one that finds the window held lets go of the reply in it; and the first
    answer after a silence, which may be the one to the request given up, is not taken for the next one's;
  - an ioctl gets EAGAIN at once from a silent agent, and the link poll makes good for it; an unload does
    not wait for one; and what a port wants meanwhile - multicast, a frame size, an address, a medium - is
    given to it after, and not counted as refused;
  - an agent that has not come by the end of the wait for it is looked for on, every ten seconds.

And who else is in the module than its task: a request written by hand and an ioctl's take their turn at the
window, where the probe's was written over the link poll's; the sysctls are made without the lock, which a
thread that has to wait for memory must not hold; and an unload frees nothing while an ioctl is in its wait.

The functions are cut out of npunwa.c with the structures as it declares them, and compiled with stand-ins
every warning fatal: a window in memory, a clock that msleep moves on, and an agent that takes a request,
works on it for some milliseconds, answers and waits for the acknowledgement, as the published host source
of the vendor has it. What is not had here: FreeBSD's headers, the rest of the driver, and an XGS 136.

NPUNWA_C names another npunwa.c to cut from - one with a part of the change taken out, to see a case fail.

    python3 tools/test-agent-silent.py

Regression tests for: #1537
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NWA = os.environ.get('NPUNWA_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npunwa.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

FUNCS = ('nwa_rd', 'nwa_wr', 'nwa_barrier', 'nwa_wait', 'npunwa_unanswered', 'npunwa_answered', 'npunwa_xfer',
         'npunwa_transact', 'npunwa_window_take', 'npunwa_window_give', 'npunwa_command_n', 'npunwa_command', 'npunwa_port_set_state', 'npunwa_port_get',
         'npunwa_port_tell_mac', 'npunwa_port_set_mac', 'npunwa_promisc_apply', 'npunwa_allmulti_apply',
         'npunwa_set_promisc', 'npunwa_read_macs', 'npunwa_take_macs', 'npunwa_port_up', 'npunwa_ports_up',
         'npunwa_bring_up', 'npunwa_media_apply', 'npunwa_heal_open', 'npunwa_heal_look', 'npunwa_link_step',
         'npunwa_sysctl_probe', 'npunwa_wait_more', 'npunwa_window_step', 'npunwa_ready_step', 'npunwa_task',
         'npunwa_quiet', 'npunwa_detach')
STRUCTS = ('npunwa_port', 'npunwa_xfer_info', 'npunwa_softc')

with open(NWA, encoding='utf-8') as f:
    SOURCE = f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?(?:__inline )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def struct(text, name):
    m = re.search(r'^struct %s \{.*?^\};\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


HARNESS = r'''
#define __USE_MINGW_ANSI_STDIO 1
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <ucontext.h>

#include "npunwa.h"

#undef EBADMSG
#define EBADMSG 89
#define __unused __attribute__((__unused__))
#define MA_OWNED 1
#define M_DEVBUF 0
#define IFM_AUTO 0
#define IFM_10_T 3
#define IFM_100_TX 6
#define IFM_1000_T 16
#define IFM_FDX 0x00100000
#define IFM_SUBTYPE(x) ((x) & 0x1f)
#define BUS_SPACE_BARRIER_READ 1
#define BUS_SPACE_BARRIER_WRITE 2
#define NPUEP_NFRONT 14
#define M_WAITOK 0
typedef uint64_t bus_size_t;
typedef void *device_t;
struct resource { int unused; };
struct npuep_facility { device_t dev; struct resource *res; bus_size_t off, size; };
struct npuep_front_port { const char *label; uint16_t tag; };
struct mtx { int held; };
struct sx { int shared; };
struct sysctl_oid;
struct sysctl_req { const char *newptr; };
#define SYSCTL_HANDLER_ARGS struct sysctl_oid *oidp, void *arg1, intmax_t arg2, struct sysctl_req *req
struct taskqueue { int unused; };
struct timeout_task { int unused; };
#define mtx_assert(m, what) do { (void)(what); if (!(m)->held) BAD("the lock is not held"); } while (0)
#define mtx_lock(m) do { if (freed) BAD("used after it was freed"); if ((m)->held) BAD("locked twice"); (m)->held = 1; } while (0)
#define mtx_unlock(m) do { if (freed) BAD("used after it was freed"); if (!(m)->held) BAD("unlocked twice"); (m)->held = 0; } while (0)
#define mtx_destroy(m) ((void)(m))
#define wakeup(c) ((void)(c))
#define BAD(why) do { printf("BAD %s\n", why); exit(3); } while (0)
#define sx_slock(l) ((l)->shared++)
#define sx_sunlock(l) ((l)->shared--)
#define sx_xunlock(l) ((void)(l))
static int freed;			/* the module's memory has been given back */

@APPEND@

@DEFINES@

@STRUCTS@

static const int hz = 1000;
static __unused int bootverbose;
static volatile unsigned int npuep_gone;
static time_t time_uptime;
static long long now = 40000;		/* milliseconds since the host started: the driver loads at forty seconds */
static struct npunwa_softc *npunwa_sc;
static struct sx npunwa_sc_lk;
static struct npuep_front_port ports[NPUEP_NFRONT] = {
	{ "Port1", 0x8100 }, { "Port2", 0x8200 }, { "Port3", 0x8300 }, { "Port4", 0x8400 },
	{ "Port5", 0x8500 }, { "Port6", 0x8600 }, { "Port7", 0x8700 }, { "Port8", 0x8800 },
	{ "Port9", 0x0001 }, { "Port10", 0x0003 }, { "Port11", 0x0004 }, { "Port12", 0x0002 },
	{ "PortF1", 0x8900 }, { "PortF2", 0x8a00 },
};
static const struct npuep_front_port *npuep_front_ports = ports;
static int npuep_nfront = NPUEP_NFRONT;

#ifdef __MINGW32__
#define	HARNESS_PRINTF	__gnu_printf__
#else
#define	HARNESS_PRINTF	__printf__
#endif
static int device_printf(device_t dev, const char *fmt, ...) __attribute__((__format__(HARNESS_PRINTF, 2, 3)));
static int
device_printf(device_t dev, const char *fmt, ...)
{
	va_list ap;

	(void)dev;
	printf("LOG %.1f ", (now - 40000) / 1000.0);
	va_start(ap, fmt);
	vprintf(fmt, ap);
	va_end(ap);
	return (0);
}

/* The window, and the agent behind it: it takes a request, works on it, answers, and waits for the ACK. */
static uint32_t win[256];
static int reads, sent;
static int runs = 1;			/* the agent runs; 0: stopped */
static int works = 100;			/* milliseconds it takes for a request */
static long long stop_at = -1, go_at = -1;	/* when it stops, and goes on */
static long long gone_at = -1;		/* when the whole coprocessor goes */
static long long look_at[8];		/* when the driver's state is said, a run going on */
static int looks;
static int stop_at_request = -1;	/* or as it takes this request */
static int stop_in = 0;			/* 1: after it has taken the request, before its answer */
static int go_after_timeouts = -1;	/* it goes on 50 ms after this many requests were given up */
static enum { WAITS, WORKS, ANSWERED } phase = WAITS;
static long long left;			/* what is left of the work */
static uint32_t body[8];
static uint8_t ownmac[NPUEP_NFRONT][6], ifmac[NPUEP_NFRONT][6], told[NPUEP_NFRONT][6];
static int admin[NPUEP_NFRONT], wire[NPUEP_NFRONT], opened[NPUEP_NFRONT], refuses[NPUEP_NFRONT];
static int promisc_wanted[NPUEP_NFRONT], linked[NPUEP_NFRONT], asked[NPUEP_NFRONT];
static int multi_wanted[NPUEP_NFRONT], mtu_wanted[NPUEP_NFRONT], media_wanted[NPUEP_NFRONT];
static int multi[NPUEP_NFRONT], mtu[NPUEP_NFRONT], medium[NPUEP_NFRONT];	/* and what the agent was given */
static long long window_at = -1;	/* when its window comes */
static long long unload_at = -1;	/* when an unload begins, whatever the task is doing */

static int
port_of(uint32_t tag)
{
	int n;

	for (n = 0; n < npuep_nfront; n++)
		if (ports[n].tag == tag)
			return (n);
	return (-1);
}

/* What the agent does with a request, and its answer in the window. */
static void
answer(void)
{
	uint32_t op = body[0], sub = body[1], status = NWA_RP_STATUS_OK, pl[2] = { 0, 0 };
	int n = port_of(body[2]), len = 4, rb = (NWA_BODY_EXPECTED + NWA_REQ_SIZE) / 4;

	if (n < 0) {
		status = 1;
	} else if (op == NWA_OP_SET && sub == NWA_SUB_STATE) {
		if (body[4] != 0)
			asked[n]++;
		if (refuses[n] > 0 && body[4] != 0) {
			refuses[n]--;
			status = 1;
		} else
			admin[n] = body[4] != 0;
	} else if (op == NWA_OP_SET && sub == NWA_SUB_MAC) {
		memcpy(told[n], &body[4], 4);
		memcpy(told[n] + 4, &body[5], 2);
	} else if (op == NWA_OP_SET && sub == NWA_SUB_PROMISC) {
		opened[n] = body[4] != 0;
	} else if (op == NWA_OP_SET && sub == NWA_SUB_ALLMULTI) {
		multi[n] = body[4] != 0;
	} else if (op == NWA_OP_SET && sub == NWA_SUB_MTU) {
		mtu[n] = (int)body[4];
	} else if (op == NWA_OP_SET && sub == NWA_SUB_KSETTINGS) {
		medium[n]++;
	} else if (op == NWA_OP_GET && sub == NWA_SUB_MAC) {
		memcpy(pl, ownmac[n], 6);
		len = 6;
	} else if (op == NWA_OP_GET && sub == NWA_SUB_STATE) {
		pl[0] = admin[n] && wire[n];
		len = 1;
	} else if (op == NWA_OP_GET && sub == NWA_SUB_SPEED) {
		pl[0] = 1000;
	} else if (op == NWA_OP_GET && sub == NWA_SUB_DUPLEX) {
		pl[0] = 1;
	}
	win[rb + 0] = NWA_RP_MARKER_VALUE;
	win[rb + 1] = status;
	win[rb + 2] = pl[0];
	win[rb + 3] = pl[1];
	win[NWA_REPLY_LEN / 4] = NWA_RP_PAYLOAD + len;
	win[NWA_STATUS / 4] = NWA_STATUS_REPLY;
}

static void say(const char *, struct npunwa_softc *);

/* A millisecond of the world. */
static void
tick(void)
{
	int i;
	static uint64_t was;
	struct npunwa_softc *sc = npunwa_sc;

	now++;
	time_uptime = now / 1000;
	for (i = 0; i < looks; i++)
		if (now == look_at[i])
			say("AT", sc);
	if (gone_at >= 0 && now >= gone_at)
		npuep_gone = 1;
	if (window_at >= 0 && now >= window_at) {
		window_at = -1;
		win[NWA_BODY_OFF / 4] = NWA_BODY_EXPECTED;
		win[NWA_MAX_REQ / 4] = 512;
		win[NWA_COOKIE / 4] = NWA_COOKIE_VALUE;
	}
	if (sc != NULL && unload_at >= 0 && now == unload_at)
		sc->stop = 1;			/* as npunwa_detach begins: the task in its wait sees it */
	if (stop_at >= 0 && now >= stop_at) {
		stop_at = -1;
		runs = 0;
	}
	if (sc != NULL && sc->timeouts != was) {
		was = sc->timeouts;
		if (go_after_timeouts > 0 && --go_after_timeouts == 0)
			go_at = now + 50;
	}
	if (go_at >= 0 && now >= go_at) {
		go_at = -1;
		runs = 1;
		printf("GO %.1f\n", (now - 40000) / 1000.0);
	}
	if (!runs)
		return;
	switch (phase) {
	case WAITS:
		if (win[NWA_TURN / 4] != NWA_TURN_REQUEST)
			break;
		if (sent == stop_at_request && !stop_in) {
			stop_at_request = -1;
			runs = 0;
			break;
		}
		memcpy(body, &win[NWA_BODY_EXPECTED / 4], sizeof(body));
		phase = WORKS;
		left = works;
		if (sent == stop_at_request) {
			stop_at_request = -1;
			runs = 0;
		}
		break;
	case WORKS:
		if (--left > 0)
			break;
		answer();
		phase = ANSWERED;
		break;
	case ANSWERED:
		if (win[NWA_TURN / 4] == NWA_TURN_ACK) {
			win[NWA_STATUS / 4] = NWA_STATUS_IDLE;
			phase = WAITS;
		}
		break;
	}
}

static uint32_t
bus_read_4(struct resource *r, bus_size_t off)
{
	(void)r;
	reads++;
	return (win[off / 4]);
}

static void
bus_write_4(struct resource *r, bus_size_t off, uint32_t v)
{
	(void)r;
	if (off == NWA_STATUS)
		BAD("the agent's own register written");
	if (off == NWA_TURN && v == NWA_TURN_REQUEST) {
		if (win[NWA_TURN / 4] == NWA_TURN_REQUEST)
			BAD("a request written over another's");
		sent++;
	}
	win[off / 4] = v;
}
#define bus_barrier(res, off, len, flags) ((void)(res))

/*
 * The other thread: an ioctl or a probe that comes at its second, whatever the driver's task is doing. One of
 * the two runs at a time and gives way in its sleep; the first moves the clock on.
 */
static ucontext_t first, second;
static char stack[256 * 1024];
static long long ioctl_at = -1, probe_at = -1;
static int second_runs, in_second, wants_port;
static void second_thread(void);
static void
other_turn(void)
{
	if (in_second)
		return;
	if (!second_runs && ((ioctl_at >= 0 && now >= ioctl_at) || (probe_at >= 0 && now >= probe_at))) {
		getcontext(&second);
		second.uc_stack.ss_sp = stack;
		second.uc_stack.ss_size = sizeof(stack);
		second.uc_link = &first;
		makecontext(&second, second_thread, 0);
		second_runs = 1;
	}
	if (second_runs) {
		in_second = 1;
		swapcontext(&first, &second);
		in_second = 0;
	}
}

static int
msleep(void *chan, struct mtx *m, int pri, const char *what, int ticks)
{
	long long until = now + ticks;

	(void)chan; (void)pri; (void)what;
	if (!m->held)
		BAD("msleep without the lock");
	m->held = 0;
	while (now < until) {
		if (in_second)
			swapcontext(&second, &first);
		else {
			tick();
			other_turn();
		}
	}
	if (freed)
		BAD("used after it was freed");
	if (m->held)
		BAD("the lock is another's");
	m->held = 1;
	return (0);
}

static void
sx_xlock(struct sx *l)
{
	while (l->shared != 0) {
		tick();
		other_turn();
	}
}

/* What is written to the probe, and what is read from it. */
static int
sysctl_handle_string(struct sysctl_oid *oidp, char *buf, size_t len, struct sysctl_req *req)
{
	(void)oidp;
	if (req->newptr != NULL)
		snprintf(buf, len, "%s", req->newptr);
	return (0);
}

/* The rest of the driver, and the interfaces. */
static int moved;
static int npuep_coming_up(device_t dev, char *why, size_t len)
{ (void)dev; snprintf(why, len, "nothing"); return (0); }
static void npuep_set_gone(const char *why) { npuep_gone = 1; printf("GONE %s\n", why); }
static void npurpc_front_macs_changed(void) { moved++; }
static int npugiu_front_mac(int n, uint8_t *out) { memcpy(out, ifmac[n], 6); return (0); }
static int npugiu_front_mac_set(int n, const uint8_t *mac) { memcpy(ifmac[n], mac, 6); return (0); }
static int npugiu_promisc_wanted(int n) { return (promisc_wanted[n]); }
static int npugiu_allmulti_wanted(int n) { return (multi_wanted[n]); }
static int npugiu_mtu_wanted(int n) { return (mtu_wanted[n]); }
static int npugiu_media_wanted(int n) { return (media_wanted[n]); }
static void npugiu_set_half(int n, int half) { (void)n; (void)half; }
static void npugiu_link_change(int n, int up, int speed) { (void)speed; linked[n] = up; }
static int npugiu_port_traffic(int n, uint64_t *a, uint64_t *b, uint64_t *c)
{ (void)n; *a = *b = *c = 0; return (0); }
static int stop_at_nodes;		/* an unload begins while the sysctls are made */
static void npunwa_add_sysctls(struct npunwa_softc *sc)
{
	static int once;

	if (sc->mtx.held)
		BAD("memory asked for with the lock held");
	if (once++)
		BAD("the sysctls added twice");
	printf("NODES %.1f\n", (now - 40000) / 1000.0);
	if (stop_at_nodes)
		sc->stop = 1;
}

static long long due = -1;
static int stuck, quieted;
static void taskqueue_enqueue_timeout(struct taskqueue *q, struct timeout_task *t, int ticks)
{ (void)q; (void)t; due = now + ticks; }
static int taskqueue_cancel_timeout(struct taskqueue *q, struct timeout_task *t, void *p)
{ (void)q; (void)t; (void)p; due = -1; return (0); }
static void taskqueue_drain_timeout(struct taskqueue *q, struct timeout_task *t)
{ (void)q; (void)t; }
static void taskqueue_free(struct taskqueue *q) { (void)q; }
#define malloc(size, type, how) (calloc)(1, size)
#define free(p, type) do { if ((void *)(p) == (void *)npunwa_softc_is) freed = 1; } while (0)
static struct npunwa_softc *npunwa_softc_is;

@FUNCTIONS@

static void
second_thread(void)
{
	long long t0 = now;
	int err, i, off;

	if (ioctl_at >= 0) {
		ioctl_at = -1;
		promisc_wanted[wants_port] = 1;		/* the interface's flag, set before it is told */
		err = npunwa_set_promisc(wants_port, 1);
		printf("IOCTL %d after %lld ms\n", err == EAGAIN ? 35 : err, now - t0);
	} else {
		struct sysctl_req req;
		char text[160];

		probe_at = -1;
		off = 0;
		NPU_APPEND(text, sizeof(text), off, "%x %x %x", NWA_OP_GET, NWA_SUB_MAC, ports[wants_port].tag);
		for (i = 3; i < NWA_REQ_SIZE / 4; i++)
			NPU_APPEND(text, sizeof(text), off, " 0");
		req.newptr = text;
		err = npunwa_sysctl_probe(NULL, npunwa_sc, 0, &req);
		printf("PROBE %d, refused %d, own %d after %lld ms\n", err, npunwa_softc_is->probe_err,
			memcmp(npunwa_softc_is->probe_reply, ownmac[wants_port], 6) == 0, now - t0);
	}
	second_runs = 0;
}

static void
say(const char *what, struct npunwa_softc *sc)
{
	int n, up = 0, on = 0, right = 0, own = 0, link = 0;

	for (n = 0; n < npuep_nfront; n++) {
		up += sc->port[n].up;
		on += admin[n];
		right += memcmp(told[n], ifmac[n], 6) == 0;
		own += memcmp(ifmac[n], ownmac[n], 6) == 0;
		link += linked[n];
	}
	printf("%s ready %d silent %d silences %d up %d on %d told %d own %d links %d sent %d timeouts %d macs %d "
		"reads %d\n", what, sc->ready, sc->silent, (int)sc->silences, up, on, right, own, link, sent,
		(int)sc->timeouts, sc->macs_taken, reads);
}

/*
 * A run: words as name=value, in order. The driver's settings and the agent's first, then "until=<seconds>"
 * runs the driver's task to there and says how it stands, and the rest is done at that second.
 */
int
main(int argc, char **argv)
{
	static struct npunwa_softc softc;
	static struct taskqueue queue;
	static struct resource res;
	struct npunwa_softc *sc = &softc;
	long long t0;
	int i, n, v;

	setvbuf(stdout, NULL, _IONBF, 0);
	sc->fac.res = &res;
	sc->fac.size = sizeof(win);
	sc->mtu_follow = 1;
	sc->mac_from_agent = 1;
	sc->macs_taken = -1;
	sc->mac_heal = 1;
	sc->mac_heal_quiet = NPUNWA_HEAL_QUIET;
	sc->heal_test = -1;
	sc->ready_tries = NPUNWA_READY_TRIES;
	npunwa_sc = npunwa_softc_is = sc;
	sc->tq = &queue;
	sc->running = 1;
	for (n = 0; n < npuep_nfront; n++) {
		uint8_t made[6] = { 0x02, 0x01, 0x02, 0x03, 0x04, (uint8_t)(n + 6) };
		uint8_t own[6] = { 0x02, 0x00, 0x00, 0xaa, 0xbb, (uint8_t)(n + 1) };

		memcpy(ifmac[n], made, 6);
		memcpy(ownmac[n], own, 6);
		wire[n] = 1;
	}
	win[NWA_COOKIE / 4] = NWA_COOKIE_VALUE;
	win[NWA_BODY_OFF / 4] = NWA_BODY_EXPECTED;
	win[NWA_MAX_REQ / 4] = 512;
	due = now + NPUNWA_READY_RETRY;

	for (i = 1; i < argc; i++) {
		char *eq = strchr(argv[i], '=');
		const char *name = argv[i];

		if (eq == NULL)
			BAD("a word without a value");
		*eq = 0;
		v = atoi(eq + 1);
		if (strcmp(name, "runs") == 0)
			runs = v;
		else if (strcmp(name, "works") == 0)
			works = v;
		else if (strcmp(name, "stop") == 0)
			stop_at = 40000 + v * 1000LL;
		else if (strcmp(name, "go") == 0)
			go_at = 40000 + v * 1000LL;
		else if (strcmp(name, "stop_at_request") == 0)
			stop_at_request = v;
		else if (strcmp(name, "stop_in") == 0)
			stop_in = v;
		else if (strcmp(name, "go_after_timeouts") == 0)
			go_after_timeouts = v;
		else if (strcmp(name, "from_agent") == 0)
			sc->mac_from_agent = v;
		else if (strcmp(name, "held") == 0) {
			phase = ANSWERED;		/* an answer in the window nobody took */
			win[NWA_TURN / 4] = NWA_TURN_REQUEST;
			win[NWA_STATUS / 4] = NWA_STATUS_REPLY;
		} else if (strcmp(name, "refuse") == 0)	/* a hundred times the port, and how often */
			refuses[v / 100] = v % 100;
		else if (strcmp(name, "refuse_all") == 0)
			for (n = 0; n < npuep_nfront; n++)
				refuses[n] = v;
		else if (strcmp(name, "wire") == 0)	/* ten times the port, and its carrier */
			wire[v / 10] = v % 10;
		else if (strcmp(name, "want") == 0)
			promisc_wanted[v] = 1;
		else if (strcmp(name, "wants") == 0) {	/* the rest of what a port can want, on four of them */
			multi_wanted[v] = 1;
			mtu_wanted[v + 1] = 9000;
			ifmac[v + 2][5] = 0x77;
			media_wanted[v + 3] = IFM_100_TX | IFM_FDX;
		} else if (strcmp(name, "given") == 0)
			printf("GIVEN multicast %d frame size %d address %d medium %d\n", multi[v], mtu[v + 1],
				told[v + 2][5] == 0x77, medium[v + 3]);
		else if (strcmp(name, "window") == 0) {
			win[NWA_COOKIE / 4] = win[NWA_BODY_OFF / 4] = win[NWA_MAX_REQ / 4] = 0;
			window_at = v < 0 ? -1 : 40000 + v * 1000LL;
		} else if (strcmp(name, "stop_at_nodes") == 0)
			stop_at_nodes = v;
		else if (strcmp(name, "unload_at") == 0)
			unload_at = 40000 + v * 1000LL;
		else if (strcmp(name, "gone") == 0)
			gone_at = 40000 + v * 1000LL;
		else if (strcmp(name, "look") == 0)
			look_at[looks++] = 40000 + v * 1000LL;
		else if (strcmp(name, "ioctl") == 0) {
			t0 = now;
			n = npunwa_set_promisc(v, 1);
			printf("IOCTL %d after %lld ms\n", n == EAGAIN ? 35 : n, now - t0);
		} else if (strcmp(name, "for") == 0)	/* the port the other thread asks for */
			wants_port = v;
		else if (strcmp(name, "ioctl_at") == 0)	/* the other thread's, in tenths of a second */
			ioctl_at = 40000 + v * 100LL;
		else if (strcmp(name, "ioctl_in") == 0)	/* and so many milliseconds from now */
			ioctl_at = now + v;
		else if (strcmp(name, "pass") == 0) {	/* milliseconds in which the task does not come */
			if (due >= 0 && due <= now + v)
				due = now + v + 1;
			for (t0 = now; now < t0 + v; ) {
				tick();
				other_turn();
			}
			say("STATE", sc);
		}
		else if (strcmp(name, "probe_at") == 0)
			probe_at = 40000 + v * 100LL;
		else if (strcmp(name, "quiet") == 0) {
			npunwa_quiet();
			quieted = 1;
		} else if (strcmp(name, "asked") == 0)
			printf("ASKED %d\n", asked[v]);
		else if (strcmp(name, "opened") == 0)
			printf("OPENED %d\n", opened[v]);
		else if (strcmp(name, "unload") == 0) {
			t0 = now;
			npunwa_detach();
			printf("UNLOADED after %lld ms\n", now - t0);
			if (!freed || npunwa_sc != NULL || npunwa_sc_lk.shared != 0)
				BAD("not given back");
			if (due >= 0)
				BAD("the task is still to run");
			for (n = 0; n < 60000 && second_runs; n++) {	/* what is still in the module goes on */
				tick();
				other_turn();
			}
			npunwa_sc = sc;
			freed = 0;
			sc->mtx.held = 0;
			say("LEFT", sc);
		} else if (strcmp(name, "until") == 0) {
			while (now < 40000 + v * 1000LL) {
				if (due >= 0 && now >= due) {
					if (quieted)
						BAD("the task runs after it was stopped");
					due = -1;
					npunwa_task(sc, 0);
					if (due < 0)
						stuck = 1;
					if (stuck && unload_at >= 0) {
						printf("LETGO after %lld ms\n", now - unload_at);
						unload_at = -1;
					}
				} else {
					tick();
					other_turn();
				}
			}
			say(stuck ? "ENDED" : "STATE", sc);
		} else
			BAD("a word that is not known");
	}
	return (0);
}
'''


class Built:
    exe = None


def setUpModule():
    if CC is None:
        raise unittest.SkipTest('no C compiler')
    Built.dir = tempfile.TemporaryDirectory()
    missing = [n for n in FUNCS if function(SOURCE, n) is None] + [n for n in STRUCTS if struct(SOURCE, n) is None]
    if missing:
        raise AssertionError('not in %s: %s' % (NWA, ', '.join(missing)))
    defines = '\n'.join(re.findall(r'^#define\tNPUNWA_\w+\t.*?(?=/\*|$)', SOURCE, re.M))
    with open(os.path.join(ROOT, 'contrib', 'npuep', 'npuep.h'), encoding='utf-8') as f:
        append = re.search(r'^#define\tNPU_APPEND\(.*?[^\\]\n', f.read(), re.S | re.M).group(0)
    source = (HARNESS.replace('@DEFINES@', defines).replace('@APPEND@', append).replace('@STRUCTS@', '\n'.join(struct(SOURCE, n) for n in STRUCTS))
              .replace('@FUNCTIONS@', '\n'.join(function(SOURCE, n) for n in FUNCS)))
    path = os.path.join(Built.dir.name, 'agent.c')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    Built.exe = os.path.join(Built.dir.name, 'agent')
    done = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', '-I',
                           os.path.join(ROOT, 'contrib', 'npuep'), '-o', Built.exe, path],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError('it did not compile with every warning fatal:\n' + done.stderr[:6000])


def tearDownModule():
    if getattr(Built, 'dir', None):
        Built.dir.cleanup()


def run(*words):
    """The lines of a run: the log as (second, text), and the others as their words."""
    ran = subprocess.run([Built.exe] + [str(w) for w in words], capture_output=True, text=True, timeout=120)
    if ran.returncode != 0:
        raise AssertionError('%s: exit %d\n%s' % (' '.join(map(str, words)), ran.returncode, ran.stdout[-3000:] + ran.stderr))
    log, said = [], []
    for line in ran.stdout.splitlines():
        if line.startswith('LOG '):
            _, at, text = line.split(' ', 2)
            log.append((float(at), text))
        else:
            said.append(line)
    return log, said


def state(line):
    words = line.split()
    out = {k: int(v) for k, v in zip(words[1::2], words[2::2])}
    out['is'] = words[0]
    return out


def states(said):
    return [state(x) for x in said if x.split(' ')[0] in ('STATE', 'ENDED', 'LEFT', 'AT')]


THERE = ('nwa: the network agent is there, but a request to it timed out after 30 s - the front ports not up yet '
         'stay down until it answers')
STOPPED = ("nwa: the network agent stopped answering (nothing in 30 s) - a front port's link that comes or goes is "
           'not seen until it answers')
UP = 'nwa: 14 of 14 ports up, 14 told their own address'


class AnAgentThatAnswers(unittest.TestCase):
    def test_all_ports_come_up_and_nothing_is_said_of_silence(self):
        log, said = run('until=30')
        s = states(said)[-1]
        self.assertEqual((s['is'], s['ready'], s['silent'], s['silences'], s['up'], s['on'], s['links']),
                         ('STATE', 1, 0, 0, 14, 14, 14))
        # with the addresses the agent gives, told to the switch
        self.assertEqual((s['own'], s['told'], s['macs'], s['timeouts']), (14, 14, 14, 0))
        self.assertEqual([t for _, t in log if t == UP], [UP])
        self.assertFalse([t for _, t in log if 'answer' in t or 'refused' in t])

    def test_its_first_requests_are_the_ones_they_were(self):
        """An address each, then four for each port: nothing is asked of a healthy agent that was not before."""
        log, said = run('until=30')
        at = [a for a, t in log if t == UP]
        self.assertEqual(len(at), 1)
        # 14 + 14 * 4 requests of 100 ms, with the window's look and what is left of a 10 ms sleep at each
        self.assertLess(at[0], 9)
        self.assertGreater(at[0], 7)

    def test_a_slow_one_is_waited_for(self):
        log, said = run('works=25000', 'until=3600')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['up'], s['silences'], s['timeouts']), (1, 14, 0, 0))
        self.assertFalse([t for _, t in log if 'answer' in t])


class AnAgentSilentFromTheStart(unittest.TestCase):
    def test_it_is_said_once_and_not_called_ready(self):
        log, said = run('runs=0', 'look=10', 'look=35', 'until=7200')
        first, later, last = states(said)
        self.assertEqual((first['ready'], first['silent'], first['sent']), (0, 0, 1))
        for s in (later, last):
            self.assertEqual((s['ready'], s['silent'], s['silences'], s['up']), (0, 1, 1, 0))
        self.assertEqual(last['is'], 'STATE')
        # one request each thirty seconds and a pause, and not a word more in two hours
        self.assertEqual([t for _, t in log if 'agent' in t],
                         [THERE, 'nwa: the agent gave no port an address of its own - the ports keep the ones made at attach'])
        self.assertAlmostEqual(log[1][0], 30.5, delta=0.5)
        self.assertGreater(last['sent'], 220)
        self.assertLess(last['sent'], 245)
        # the boot hook waits for this, and no longer than for the first request
        self.assertEqual(later['macs'], 0)

    def test_the_ports_come_up_when_it_answers(self):
        for back in (31, 45, 100, 1800):
            with self.subTest(back=back):
                log, said = run('runs=0', 'go=%d' % back, 'until=%d' % (back + 40))
                s = states(said)[-1]
                self.assertEqual((s['ready'], s['silent'], s['up'], s['on'], s['links']), (1, 0, 14, 14, 14))
                at = [a for a, t in log if t == UP]
                self.assertEqual(len(at), 1)
                self.assertLess(at[0] - back, 12)
                again = [t for _, t in log if 'answers again' in t]
                self.assertEqual(len(again), 1)
                self.assertRegex(again[0], r'^nwa: the network agent answers again, after \d+ s$')
                self.assertAlmostEqual(int(again[0].split()[-2]), back, delta=2)
                # OPNsense has gone on with the addresses made at attach: kept, and the switch told them
                self.assertEqual((s['own'], s['told'], s['macs']), (0, 14, 0))

    def test_an_agent_back_within_its_first_thirty_seconds_was_only_slow(self):
        log, said = run('runs=0', 'go=20', 'until=60')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['silences'], s['up'], s['own'], s['timeouts']), (1, 0, 14, 14, 0))

    def test_with_the_addresses_not_asked_for_the_same(self):
        log, said = run('from_agent=0', 'runs=0', 'go=100', 'until=40', 'until=140')
        self.assertEqual([(s['ready'], s['silent'], s['up']) for s in states(said)], [(0, 1, 0), (1, 0, 14)])


class AnAgentThatStopsBetweenTwoPorts(unittest.TestCase):
    # fourteen addresses, then four requests a port: the sixth port's first is the thirty-fifth
    def test_the_ports_it_brought_up_work_and_the_others_follow(self):
        log, said = run('stop_at_request=35', 'go=100', 'look=45', 'until=140')
        partly, after = states(said)
        self.assertEqual((partly['ready'], partly['silent'], partly['up']), (1, 1, 5))
        self.assertEqual((after['ready'], after['silent'], after['up'], after['links']), (1, 0, 14, 14))
        counts = [t for _, t in log if ' ports up' in t]
        self.assertEqual(counts[0], 'nwa: 5 of 14 ports up, 5 told their own address')
        self.assertEqual(counts[-1], UP)
        self.assertEqual([t for _, t in log if t == THERE], [THERE])
        self.assertFalse([t for _, t in log if 'refused' in t])


class AnAgentThatComesAfterTheWait(unittest.TestCase):
    NEVER = 'nwa: the network agent never appeared - cookie still 0x00000000 after 60 seconds. The front ports stay down.'

    def test_it_is_looked_for_on_and_the_ports_come_up(self):
        for comes in (61, 75, 300, 7200):
            with self.subTest(comes=comes):
                log, said = run('window=%d' % comes, 'until=%d' % (comes + 25))
                s = states(said)[-1]
                self.assertEqual((s['is'], s['ready'], s['silences'], s['up'], s['links']), ('STATE', 1, 0, 14, 14))
                self.assertEqual([t for _, t in log if t == self.NEVER], [self.NEVER])
                ready = [t for _, t in log if t.startswith('nwa: mailbox ready')]
                self.assertEqual(len(ready), 1)
                self.assertRegex(ready[0], r'^nwa: mailbox ready after all, \d+ s after the wait for it ended, body at '
                                 r'\+0x34, requests up to 512 bytes$')
                self.assertAlmostEqual(int(ready[0].split(', ')[1].split()[0]), comes - 60, delta=11)
                # OPNsense has gone on with the addresses made at attach by then
                self.assertEqual((s['own'], s['told'], s['macs']), (0, 14, 0))

    def test_one_that_never_comes_costs_a_read_each_ten_seconds(self):
        log, said = run('window=-1', 'look=70', 'until=7200')
        first, last = states(said)
        self.assertEqual((last['is'], last['ready'], last['up'], last['sent']), ('STATE', 0, 0, 0))
        self.assertAlmostEqual(last['reads'] - first['reads'], 713, delta=3)
        self.assertEqual([t for _, t in log if 'waiting for' not in t], [self.NEVER])

    def test_a_coprocessor_that_is_gone_is_not_read(self):
        log, said = run('window=-1', 'gone=100', 'look=101', 'until=7200')
        first, last = states(said)
        self.assertEqual((last['is'], last['reads'] - first['reads']), ('STATE', 0))

    def test_within_the_wait_as_before(self):
        log, said = run('window=20', 'until=60')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['up'], s['own'], s['macs']), (1, 14, 14, 14))
        self.assertIn('nwa: mailbox ready after 19500 ms, body at +0x34, requests up to 512 bytes', [t for _, t in log])


class AnAgentThatRefuses(unittest.TestCase):
    def test_one_port_beside_others_is_asked_three_times(self):
        log, said = run('refuse=250', 'until=60', 'asked=2')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['up'], s['silent']), (1, 13, 0))
        self.assertIn('ASKED 3', said)
        self.assertEqual([t for _, t in log if 'refused' in t],
                         ['nwa: Port3 refused to come up',
                          'nwa: Port3 refused to come up three times - not asking again'])

    def test_one_that_refuses_once_comes_up_at_its_turn(self):
        log, said = run('refuse=201', 'until=60', 'asked=2')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['up'], s['links']), (1, 14, 14))
        self.assertIn('ASKED 2', said)
        self.assertEqual([t for _, t in log if ' ports up' in t],
                         ['nwa: 13 of 14 ports up, 13 told their own address', UP])

    def test_one_refused_longer_than_the_others_is_still_asked(self):
        """What it refused while no port was up was the agent refusing them all."""
        log, said = run('refuse_all=4', 'refuse=206', 'until=120', 'asked=2')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['up'], s['links']), (1, 14, 14))
        self.assertIn('ASKED 7', said)
        self.assertFalse([t for _, t in log if 'not asking again' in t])
        self.assertEqual([t for _, t in log if ' ports up' in t][-2:],
                         ['nwa: 13 of 14 ports up, 13 told their own address', UP])

    def test_all_refused_is_not_ready_and_asked_again(self):
        log, said = run('refuse_all=20', 'until=60', 'until=600')
        none, all_up = states(said)
        self.assertEqual((none['is'], none['ready'], none['up'], none['silent']), ('STATE', 0, 0, 0))
        self.assertEqual((all_up['ready'], all_up['up'], all_up['links']), (1, 14, 14))
        refused = [t for _, t in log if 'refused' in t]
        self.assertEqual(len(refused), 15)			# each port once, and all of them once
        self.assertEqual(refused[-1], 'nwa: 0 of 14 ports up: the network agent refused each - asked again every 10 s')


class AnAgentThatStopsLater(unittest.TestCase):
    def test_it_is_said_and_its_return_and_the_links_are_seen_again(self):
        log, said = run('until=60', 'stop=60', 'wire=0', 'go=150', 'look=85', 'look=149', 'until=170')
        up, just, silent, back = states(said)
        self.assertEqual((up['ready'], up['silent'], up['links']), (1, 0, 14))
        self.assertEqual((just['ready'], just['silent']), (1, 0))
        # the port's cable is out, and nobody can say so yet
        self.assertEqual((silent['ready'], silent['silent'], silent['links']), (1, 1, 14))
        self.assertEqual((back['ready'], back['silent'], back['silences'], back['links']), (1, 0, 1, 13))
        self.assertEqual([t for _, t in log if 'the network agent' in t],
                         [STOPPED, 'nwa: the network agent answers again, after 90 s'])

    def test_a_port_that_wants_something_meanwhile_gets_it_after(self):
        log, said = run('until=60', 'stop=60', 'until=100', 'want=4', 'go=150', 'until=170', 'opened=4')
        self.assertIn('OPENED 1', said)
        self.assertFalse([t for _, t in log if 'refused' in t])

    def test_and_nothing_it_wants_is_counted_as_refused(self):
        """Three refusals end the asking for good, for each of these: half an hour of silence is none."""
        log, said = run('until=60', 'wants=4', 'given=4', 'stop=60', 'go=1860', 'until=1859', 'given=4', 'until=1900',
                        'given=4')
        none = 'GIVEN multicast 0 frame size 0 address 0 medium 0'
        self.assertEqual([x for x in said if x.startswith('GIVEN')],
                         [none, none, 'GIVEN multicast 1 frame size 9000 address 1 medium 1'])
        self.assertFalse([t for _, t in log if 'refused' in t or 'not asking' in t])


class TheWindow(unittest.TestCase):
    def test_a_request_without_an_answer_is_taken_back(self):
        """An agent back between two requests finds none, and does not wait for an acknowledgement."""
        for stop_in in (0, 1):
            for at in (1, 3, 20, 200):
                for given_up in (1, 2, 5):
                    with self.subTest(stop_in=stop_in, at=at, given_up=given_up):
                        log, said = run('stop_in=%d' % stop_in, 'stop_at_request=%d' % at,
                                        'go_after_timeouts=%d' % given_up, 'until=400')
                        self.assertEqual(len([x for x in said if x.startswith('GO ')]), 1)
                        s = states(said)[-1]
                        self.assertEqual((s['ready'], s['silent'], s['up'], s['links']), (1, 0, 14, 14))
                        # and it costs the next request nothing
                        self.assertEqual(s['timeouts'], given_up)

    def test_an_answer_that_comes_late_is_not_the_next_requests(self):
        """Stopped within the first address's request, back as the first port is asked to come up: its answer
        is the address's. Taken for the port's, the port would count as up and stay dark."""
        log, said = run('stop_in=1', 'stop_at_request=1', 'go_after_timeouts=1', 'until=100')
        s = states(said)[-1]
        self.assertEqual((s['up'], s['on'], s['told'], s['links']), (14, 14, 14, 14))
        # and one of the addresses' requests, whose late answer would be another port's address
        log, said = run('stop_in=1', 'stop_at_request=20', 'go_after_timeouts=1', 'until=100')
        s = states(said)[-1]
        self.assertEqual((s['up'], s['on'], s['told'], s['links']), (14, 14, 14, 14))

    def test_an_answer_nobody_took_is_let_go_of(self):
        log, said = run('held=1', 'until=60')
        s = states(said)[-1]
        self.assertEqual((s['ready'], s['up'], s['timeouts'], s['silences']), (1, 14, 1, 0))

    def test_a_window_held_for_good_is_silence_after_thirty_seconds(self):
        log, said = run('held=1', 'runs=0', 'look=25', 'until=60')
        before, after = states(said)
        self.assertEqual((before['ready'], before['silent'], before['sent']), (0, 0, 0))
        self.assertEqual((after['ready'], after['silent'], after['sent']), (0, 1, 0))
        self.assertEqual(len([t for _, t in log if t.startswith(THERE[:60])]), 1)

    def test_a_coprocessor_that_is_gone_is_not_a_silent_agent(self):
        log, said = run('gone=60', 'until=200')
        s = states(said)[-1]
        self.assertEqual((s['silent'], s['silences'], s['up']), (0, 0, 14))
        # as the ports are brought up, with the agent stopped by then, and as their addresses are asked for
        for at in (1, 2):
            log, said = run('runs=0', 'gone=%d' % at, 'until=200')
            s = states(said)[-1]
            self.assertEqual((s['is'], s['ready'], s['silent'], s['silences'], s['up']), ('STATE', 0, 0, 0, 0))
            self.assertFalse([t for _, t in log if 'refused' in t or 'answer' in t])


class WhoeverElseAsks(unittest.TestCase):
    def test_an_ioctl_does_not_wait_for_a_silent_agent(self):
        log, said = run('runs=0', 'until=40', 'ioctl=1', 'want=1', 'go=100', 'until=140', 'opened=1')
        self.assertIn('IOCTL 35 after 0 ms', said)
        self.assertIn('OPENED 1', said)			# and the link poll makes good for it
        # one that stopped later
        log, said = run('until=60', 'stop=60', 'until=100', 'ioctl=1', 'want=1', 'go=120', 'until=150', 'opened=1')
        self.assertIn('IOCTL 35 after 0 ms', said)
        self.assertIn('OPENED 1', said)

    def test_an_ioctl_before_the_ports_are_up_asks_nothing(self):
        log, said = run('ioctl=1', 'want=1', 'until=60', 'opened=1')
        self.assertIn('IOCTL 35 after 0 ms', said)
        self.assertIn('OPENED 1', said)
        # not a line for each port that is told so: OPNsense's bridge asks it of eleven of them, twice
        self.assertEqual([t for _, t in log if 'catch-all' in t], ['nwa: Port2 catch-all opened on retry'])

    def test_an_ioctl_asks_an_agent_that_answers(self):
        log, said = run('until=60', 'ioctl=1', 'opened=1')
        self.assertTrue([x for x in said if x.startswith('IOCTL 0 after ')], said)
        self.assertIn('OPENED 1', said)

    def test_an_unload_puts_the_ports_down(self):
        log, said = run('until=60', 'unload=1')
        s = states(said)[-1]
        self.assertEqual((s['is'], s['on']), ('LEFT', 0))

    def test_an_unload_does_not_wait_for_a_silent_one(self):
        log, said = run('until=60', 'stop=60', 'until=100', 'unload=1')
        after = [int(x.split()[2]) for x in said if x.startswith('UNLOADED ')]
        self.assertEqual(len(after), 1)
        self.assertLess(after[0], 100)
        # and leaves no request behind for it, which would put a port down once it is back
        before, left = states(said)[-2:]
        self.assertEqual((before['silent'], left['sent']), (1, before['sent']))
        self.assertEqual([t for _, t in log if 'timed out' in t][-1].split(', ')[1], '0 refused')
        # the task in the middle of a wait lets go of it
        log, said = run('until=60', 'stop=60', 'unload_at=100', 'until=101')
        self.assertTrue([x for x in said if x.startswith('LETGO after ') and int(x.split()[2]) <= 20], said)


class AnotherThread(unittest.TestCase):
    """The task is not alone in the module."""
    def test_a_probe_takes_its_turn_at_the_window(self):
        """Written by hand while the link poll waits for an answer: neither is written over the other, and the
        probe reads its own. At ten moments of a round of requests, each two seconds of the agent's work."""
        for tenth in range(10):
            with self.subTest(tenth=tenth):
                log, said = run('until=30', 'works=2000', 'for=5', 'probe_at=%d' % (400 + 7 * tenth), 'until=90')
                probe = [x for x in said if x.startswith('PROBE ')]
                self.assertEqual(len(probe), 1, said)
                self.assertTrue(probe[0].startswith('PROBE 0, refused 0, own 1 after '), probe[0])
                s = states(said)[-1]
                self.assertEqual((s['timeouts'], s['silences'], s['up']), (0, 0, 14))

    def test_an_ioctl_takes_its_turn_too(self):
        for tenth in range(10):
            with self.subTest(tenth=tenth):
                log, said = run('until=30', 'works=2000', 'for=5', 'ioctl_at=%d' % (400 + 7 * tenth), 'until=90', 'opened=5')
                self.assertEqual([x.split(' after')[0] for x in said if x.startswith('IOCTL ')], ['IOCTL 0'], said)
                self.assertIn('OPENED 1', said)

    def test_an_unload_waits_for_an_ioctl_in_its_wait(self):
        """The agent has just been found silent, and an ioctl that waited for the window has its own request in
        it, which would stand for thirty seconds more. The unload does not wait those, and gives the module back
        when the ioctl is out of it."""
        log, said = run('until=30', 'stop=40', 'for=5', 'ioctl_at=402', 'until=41', 'unload=1')
        self.assertEqual([x.split(' after')[0] for x in said if x.startswith('IOCTL ')], ['IOCTL 6'], said)
        after = [int(x.split()[2]) for x in said if x.startswith('UNLOADED ')]
        self.assertLess(after[0], 100)

    def test_an_unload_gives_an_answer_its_time(self):
        """The ioctl's request is in the window as the unload begins, and nothing says that the agent is silent."""
        # it stopped a moment ago: that one request is waited for, and none is made after it
        log, said = run('until=30', 'pass=50', 'stop=30', 'for=5', 'ioctl_in=50', 'pass=200', 'unload=1')
        before, left = states(said)[-2:]
        self.assertEqual((before['silent'], left['silent'], left['sent']), (0, 1, before['sent']))
        after = [int(x.split()[2]) for x in said if x.startswith('UNLOADED ')]
        self.assertTrue(29000 < after[0] < 31000, after)
        # it stopped with its last answer still in the window: a second for each request that finds it held
        log, said = run('until=30', 'stop=30', 'for=5', 'ioctl_in=50', 'pass=200', 'unload=1')
        before, left = states(said)[-2:]
        self.assertEqual((left['silent'], left['sent'], left['timeouts']), (0, before['sent'], 15))
        # it answers: the ioctl has what it asked for, and the ports go down
        log, said = run('until=30', 'works=2000', 'for=5', 'ioctl_in=50', 'pass=200', 'unload=1', 'opened=5')
        self.assertEqual([x.split(' after')[0] for x in said if x.startswith('IOCTL ')], ['IOCTL 0'], said)
        self.assertEqual((states(said)[-1]['on'], 'OPENED 1' in said), (0, True))

    def test_the_task_makes_no_sysctl_after_it_was_stopped(self):
        """The first step of an unload, the agent's window coming right after it."""
        log, said = run('window=20', 'until=10', 'quiet=1', 'until=60')
        self.assertFalse([x for x in said if x.startswith('NODES ')], said)
        log, said = run('window=20', 'until=60')
        self.assertEqual(len([x for x in said if x.startswith('NODES ')]), 1)
        # and one that comes while they are made: the ports are not begun with, and nothing is asked again
        log, said = run('window=20', 'stop_at_nodes=1', 'until=60')
        self.assertEqual(len([x for x in said if x.startswith('NODES ')]), 1)
        s = states(said)[-1]
        self.assertEqual((s['is'], s['sent'], s['up']), ('ENDED', 0, 0))

    def test_it_is_stopped_before_the_drivers_sysctls_are_freed(self):
        with open(os.path.join(ROOT, 'contrib', 'npuep', 'npuep.c'), encoding='utf-8') as f:
            detach = function(f.read(), 'npuep_detach')
        self.assertEqual((detach.count('npunwa_quiet();'), detach.count('sysctl_ctx_free(')), (1, 1))
        self.assertLess(detach.index('npunwa_quiet();'), detach.index('sysctl_ctx_free('))


class Sources(unittest.TestCase):
    """What the scripts and the page make of the two values."""
    def read(self, *path):
        with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
            return f.read()

    def test_the_two_values_are_published(self):
        nodes = function(SOURCE, 'npunwa_add_sysctls')
        for name, field in (('ready', 'ready'), ('silent', 'silent')):
            self.assertRegex(nodes, r'SYSCTL_ADD_INT\(ctx, child, OID_AUTO, "%s", CTLFLAG_RD, &sc->%s, 0,' % (name, field))
        self.assertRegex(nodes, r'SYSCTL_ADD_U64\(ctx, child, OID_AUTO, "silences", CTLFLAG_RD, &sc->silences, 0,')

    def test_what_the_reporter_and_the_boot_screen_look_for(self):
        """The line of a silent agent makes a problem report, and the coprocessor's stage of a boot fails."""
        trouble = re.search(r"^DRIVER_TROUBLE = re\.compile\(\n(.*?), re\.IGNORECASE\)", self.read(
            'src', 'opnsense', 'scripts', 'xgs', 'reporter.py'), re.S | re.M).group(1)
        words = re.compile(''.join(re.findall(r"r'([^']*)'", trouble)), re.I)
        for line in (THERE, STOPPED, 'nwa: 0 of 14 ports up: the network agent refused each - asked again every 10 s'):
            self.assertRegex(line, words)
        self.assertNotRegex('nwa: the network agent answers again, after 90 s', words)
        self.assertIn('stay down', self.read('src', 'opnsense', 'scripts', 'xgs', 'bootscreen.py'))
        self.assertIn('stay down', THERE)

    @unittest.skipUnless(os.path.exists('/bin/sh'), 'npu-run.sh runs under /bin/sh')
    def test_the_console_is_used_with_a_silent_agent_and_not_before_it_is_known(self):
        """npu-run.sh's gate: the coprocessor's Linux runs once the agent has a port up, has refused one, or has
        been silent for thirty seconds; with its window just found, or none, the console is left alone."""
        text = self.read('src', 'opnsense', 'scripts', 'xgs', 'npu-run.sh')
        gate = [m for m in re.findall(r'^case \$\{FAMILY\} in\n.*?^esac\n', text, re.S | re.M) if 'nwa ready' in m]
        self.assertEqual(len(gate), 1)
        with tempfile.TemporaryDirectory() as d:
            for ready, silent, failures, used in (
                    ('', '', '', False), ('0', '', '0', False), ('0', '', '3', False), ('0', '0', '0', False),
                    ('1', '', '0', True), ('1', '0', '0', True), ('1', '1', '0', True), ('0', '1', '0', True),
                    ('0', '0', '14', True)):
                with self.subTest(ready=ready, silent=silent, failures=failures):
                    path = os.path.join(d, 'gate.sh')
                    with open(path, 'w', encoding='utf-8', newline='\n') as f:
                        f.write('node() { case $2 in *.ready) v="%s" ;; *.silent) v="%s" ;; *.failures) v="%s" ;; esac; '
                                '[ -z "$v" ] || echo "$v"; }\nFAMILY=armada\n%secho used\n'
                                % (ready, silent, failures, gate[0].replace('/sbin/sysctl', 'node')))
                    ran = subprocess.run(['/bin/sh', path], capture_output=True, text=True, timeout=30)
                    self.assertEqual((ran.returncode, ran.stdout), (0, 'used\n') if used else (1, ''), ran.stderr)
                    self.assertEqual('left alone' in ran.stderr, not used)

    def test_the_overview_says_no_for_a_silent_agent(self):
        self.assertIn('"silent": sysctl_int("%s.nwa.silent" % NPUEP)',
                      self.read('src', 'opnsense', 'scripts', 'xgs', 'status.py'))
        self.assertIn('badge(nwa.ready === 1 && nwa.silent !== 1,', self.read(
            'src', 'opnsense', 'mvc', 'app', 'views', 'OPNsense', 'XGS', 'status.volt'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
