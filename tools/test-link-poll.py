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
"""The XGS 3300's link poll, octep_dp_link_poll in contrib/octep/octep_dp.c, away from any appliance:
which front ports a tick reads, and when a link lost and back is seen.

The poll reads one port a tick on its rotation - sixteen seconds a sweep on the second XGS 3300 - and
every lagg member every tick. A port outside a lagg that lost its link for less than a sweep was never
seen down, so the connections in hardware leaving by it were not taken out: measured 2026-11-15, the
second XGS 3300's Port6 taken down at its switch for 10 s and not seen
(docs/measurements/lag-member-loss-3300-2026-11-15.md). Since then up to OCTEP_DP_LINK_EXTRA more
ports are read each tick, in turn: a port that lost its link while a connection in hardware left by it,
until its return is seen or for OCTEP_DP_LINK_WATCH seconds, first, then the ports a connection in
hardware leaves by. None of them once the rotation's read has failed, and none after the first that
fails. How many is dp.link_extra, OCTEP_DP_LINK_EXTRA by default, read each tick; 0 gives the poll of
0.2.0-alpha.1.3 back: the rotation's port and the lagg members alone, each lagg member read whatever
the reads before it did.

The poll and the functions it calls for that are cut out of octep_dp.c, compiled with stand-ins for
the kernel and the rest of the driver around them, every warning fatal, and run tick by tick with a
link lost on one port: a 5 s and a 10 s loss of a port a next hop in use names, away from its turn;
the same port carrying nothing, which is read at its turn alone; a lagg member; a loss the rotation
sees first; a loss longer than the watch; every port carrying, the bound and the turn; NetAgent not
answering, for every read or for one port's; and dp.link_extra at 0, above the ports, and changed
between two ticks. The stand-in for octep_dp_link_change frees the next hops naming a port whose loss
it is told, as octep_dp_port_down's take-out leaves them, and the stand-ins for the NetAgent requests
refuse to be called with the softc lock held.

IN TICKS. A tick here is one second of time_uptime exactly. On an appliance it is longer: the poll
arms its next run hz after its own work, so what is seen here of a loss some ticks long is said in
ticks, and with more ports carrying than the bound a loss shorter than the gap between two reads of
its port, in time, is not seen (octep.h, OCTEP_DP_LINK_EXTRA).

What is not had here: a build against FreeBSD's headers and the rest of the driver (that is done on an
appliance with the kernel's sources), and any run on an XGS 3300.

    python3 tools/test-link-poll.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DP = os.path.join(ROOT, 'contrib', 'octep', 'octep_dp.c')
HDR = os.path.join(ROOT, 'contrib', 'octep', 'octep.h')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

# What the poll is made of, in the order octep_dp.c defines them.
FUNCS = ('octep_dp_link_carriers', 'octep_dp_link_watched', 'octep_dp_link_seen', 'octep_dp_link_read',
         'octep_dp_link_extra_next', 'octep_dp_link_poll')
CONSTANTS = ('OCTEP_DP_IF_MAX', 'OCTEP_DP_IF_PORT_AUTO', 'OCTEP_NHOP_MAX', 'OCTEP_FLOW_CAND_SLOTS',
             'OCTEP_DP_LINK_WATCH', 'OCTEP_DP_LINK_EXTRA')

with open(DP, encoding='utf-8') as f:
    SOURCE = f.read()
with open(HDR, encoding='utf-8') as f:
    HEADER = f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def constant(name):
    m = re.search(r'^#define\s+%s\s+(\S+)' % re.escape(name), HEADER, re.M)
    return m.group(1) if m else None


HARNESS = r'''
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define __unused __attribute__((__unused__))
%(defines)s
#ifndef OCTEP_DP_LINK_WATCH
#define OCTEP_DP_LINK_WATCH 60
#endif
#ifndef OCTEP_DP_LINK_EXTRA
#define OCTEP_DP_LINK_EXTRA 3
#endif
#define LINK_STATE_DOWN 1
#define LINK_STATE_UP 2
#define CURVNET_SET(v) do { (void)(v); } while (0)
#define CURVNET_RESTORE() do { } while (0)

struct ifnet { void *if_lagg; };
typedef struct ifnet *if_t;
struct mtx { int held; };
struct timeout_task { int armed; };

struct octep_nhop_ent {
	int		 used;
	uint32_t	 refcnt;
	uint32_t	 iface;
};

struct octep_dp_if {
	if_t		 ifp;
	uint32_t	 lif_iface;
	uint32_t	 nwaport;
	int		 link;
	time_t		 link_watch_until;
	uint32_t	 link_read_tick;
	uint32_t	 speed;
};

struct octep_softc {
	struct mtx		 mtx;
	int			 dp_link_running;
	uint32_t		 dp_nif;
	uint32_t		 dp_link_next;
	uint32_t		 dp_link_tick;
	uint32_t		 dp_link_extra;
	struct octep_dp_if	 dp_if[OCTEP_DP_IF_MAX];
	struct octep_nhop_ent	 dp_nhop[OCTEP_NHOP_MAX];
	uint32_t		 dp_nhop_hi;
	volatile unsigned	 dp_fast_make_left;
	volatile uint64_t	 dp_fast_make_held[OCTEP_FLOW_CAND_SLOTS / 64];
	unsigned		 dp_fast_make_per_sec;
	uint32_t		 dp_auto;
	uint32_t		 dp_closing_gate, dp_closing_check;
	uint32_t		 dp_conn_nlive;
	struct timeout_task	 dp_link_task;
};

static time_t time_uptime;
static int hz = 1000;
static void *vnet0, *taskqueue_thread;
static int tick, loss_port = -1, loss_from, loss_len, locks;
/* NetAgent not answering: for every port's read (fail_port -1) or one port's, -2 for none */
static int fail_port = -2, fail_from, fail_len;

static void
fail(const char *what)
{
	printf("\nFAIL %%s at tick %%d\n", what, tick);
	exit(1);
}

/* __unused: a poll that takes no lock of its own (main's before the watch) does not call them */
static __unused void mtx_lock(struct mtx *m) { if (m->held) fail("the softc lock taken twice"); m->held = 1; locks++; }
static __unused void mtx_unlock(struct mtx *m) { if (!m->held) fail("the softc lock let go unheld"); m->held = 0; }
static void atomic_store_64(volatile uint64_t *p, uint64_t v) { *p = v; }
static int taskqueue_enqueue_timeout(void *q, struct timeout_task *t, int ticks)
{ (void)q; (void)ticks; t->armed = 1; return (0); }
static int if_printf(if_t ifp, const char *fmt, ...) __attribute__((__format__(__printf__, 2, 3)));
static int if_printf(if_t ifp, const char *fmt, ...) { (void)ifp; (void)fmt; return (0); }
static void if_setbaudrate(if_t ifp, uint64_t baud) { (void)ifp; (void)baud; }

static void
unlocked(struct octep_softc *sc, const char *what)
{
	if (sc->mtx.held)
		fail(what);
}

/*
 * NetAgent: a read of a port's link, which sleeps, so never with the softc lock held. One that does
 * not come back is printed x and leaves *up as it was, which is what the real one does.
 */
static int
octep_nwa_port_link(struct octep_softc *sc, uint32_t port, int *up)
{
	unlocked(sc, "a link read with the softc lock held");
	if ((fail_port == -1 || (int)port == fail_port) && tick >= fail_from &&
	    tick < fail_from + fail_len) {
		printf(" x%%u", port);
		return (60);	/* ETIMEDOUT */
	}
	printf(" r%%u", port);
	*up = !((int)port == loss_port && tick >= loss_from && tick < loss_from + loss_len);
	return (0);
}

static int
octep_nwa_port_speed(struct octep_softc *sc, uint32_t port, uint32_t *mbit)
{
	(void)port;
	unlocked(sc, "a speed read with the softc lock held");
	*mbit = 1000;
	return (0);
}

static void octep_dp_link_duplex(struct octep_softc *sc, struct octep_dp_if *dif) { (void)sc; (void)dif; }
static void octep_dp_if_filters(struct octep_softc *sc, struct octep_dp_if *dif) { (void)sc; (void)dif; }

/* What the stack is told; a loss takes out what leaves by the port, which frees its next hops. */
static void
octep_dp_link_change(struct octep_softc *sc, struct octep_dp_if *dif, int up)
{
	uint32_t k;

	unlocked(sc, "a link change with the softc lock held");
	printf(" %%c%%u", up ? '+' : '-', dif->nwaport);
	dif->link = up;
	if (!up)
		for (k = 2; k < sc->dp_nhop_hi; k++)
			if (sc->dp_nhop[k].used && sc->dp_nhop[k].iface == dif->lif_iface)
				sc->dp_nhop[k].used = 0;
}

/* The ports a lagg does not send by, a bit each from tick idle_from on, and what is taken out of hardware for one. */
static uint32_t idle_ports;
static int idle_from;
static uint32_t octep_lagg_look(struct octep_softc *sc)
{ unlocked(sc, "a lagg asked with the softc lock held"); return (tick >= idle_from ? idle_ports : 0); }

static void
octep_dp_port_down(struct octep_softc *sc, struct octep_dp_if *dif, const char *why)
{
	uint32_t k;

	(void)why;
	unlocked(sc, "a take-out begun with the softc lock held");
	printf(" o%%u", dif->nwaport);
	for (k = 2; k < sc->dp_nhop_hi; k++)
		if (sc->dp_nhop[k].used && sc->dp_nhop[k].iface == dif->lif_iface)
			sc->dp_nhop[k].used = 0;
}

static void octep_gate_place(struct octep_softc *sc, int on) { (void)on; unlocked(sc, "a hook put before pf locked"); }
static void octep_rpc_platform_learn(struct octep_softc *sc) { unlocked(sc, "the platform read locked"); }
static void octep_dp_vlan_lifs(struct octep_softc *sc) { (void)sc; }
static void octep_flow_keepalive(struct octep_softc *sc) { (void)sc; }
static void octep_flow_sweep(struct octep_softc *sc) { (void)sc; }
static void octep_stations(struct octep_softc *sc) { unlocked(sc, "the machines that moved looked at locked"); }
static void octep_dp_flows_ipsec_audit(struct octep_softc *sc) { (void)sc; }
static void octep_conn_rest_run(struct octep_softc *sc) { unlocked(sc, "the slots at rest looked at locked"); }
static void octep_dp_handback_run(struct octep_softc *sc) { (void)sc; }
static int octep_dp_flow_drain(struct octep_softc *sc, int all) { (void)sc; (void)all; return (0); }
static void octep_ipsec_stats_poll(struct octep_softc *sc) { (void)sc; }
static void octep_dp_capture_auto(struct octep_softc *sc) { unlocked(sc, "the capture check locked"); }

%(functions)s

static struct octep_softc softc;
static struct ifnet ifs[OCTEP_DP_IF_MAX];
static int a_lagg;

/*
 * nif ticks lagg-mask carry-mask loss-port loss-from loss-len fail-port fail-from fail-len
 * link-extra link-extra-at link-extra-then: dp.link_extra, and what it is set to at a tick (-1 never)
 */
int
main(int argc, char **argv)
{
	struct octep_softc *sc = &softc;
	uint32_t nif, lagg, carry, p, k, extra_then;
	int ticks, extra_at;

	if (argc != 14)
		return (2);
	idle_ports = getenv("IDLE") != NULL ? (uint32_t)strtoul(getenv("IDLE"), NULL, 0) : 0;
	idle_from = 2;
	nif = (uint32_t)strtoul(argv[1], NULL, 0);
	ticks = atoi(argv[2]);
	lagg = (uint32_t)strtoul(argv[3], NULL, 0);
	carry = (uint32_t)strtoul(argv[4], NULL, 0);
	loss_port = atoi(argv[5]);
	loss_from = atoi(argv[6]);
	loss_len = atoi(argv[7]);
	fail_port = atoi(argv[8]);
	fail_from = atoi(argv[9]);
	fail_len = atoi(argv[10]);
	sc->dp_link_extra = (uint32_t)strtoul(argv[11], NULL, 0);
	extra_at = atoi(argv[12]);
	extra_then = (uint32_t)strtoul(argv[13], NULL, 0);

	for (p = 0; p < nif; p++) {
		ifs[p].if_lagg = (lagg >> p) & 1 ? &a_lagg : NULL;
		sc->dp_if[p].ifp = &ifs[p];
		sc->dp_if[p].lif_iface = 0x10 + p;
		sc->dp_if[p].nwaport = p;
		sc->dp_if[p].link = 1;
		sc->dp_if[p].speed = 1000;
	}
	/* a free index first, then one next hop for each carrying port and one naming no port */
	k = 2;
	sc->dp_nhop[k++].iface = 0x10;
	for (p = 0; p < nif; p++)
		if ((carry >> p) & 1) {
			sc->dp_nhop[k].used = 1;
			sc->dp_nhop[k].refcnt = 1;
			sc->dp_nhop[k++].iface = 0x10 + p;
		}
	sc->dp_nhop[k].used = 1;
	sc->dp_nhop[k].refcnt = 1;
	sc->dp_nhop[k++].iface = 0x99;
	sc->dp_nhop_hi = k;
	sc->dp_nif = nif;
	sc->dp_link_running = 1;

	for (tick = 0; tick < ticks; tick++) {
		time_uptime = 1000 + tick;
		if (tick == extra_at)
			sc->dp_link_extra = extra_then;
		printf("%%d:", tick);
		octep_dp_link_poll(sc, 0);
		printf("\n");
		if (sc->mtx.held)
			fail("the softc lock left held");
	}
	printf("locks %%d\n", locks);
	return (0);
}
'''


def build(tmp):
    """The harness with the poll cut out of octep_dp.c, compiled in tmp; the path of the program."""
    defines = []
    for name in CONSTANTS:
        value = constant(name)
        if value is not None:
            defines.append('#define %s %s' % (name, value))
    functions = [function(SOURCE, name) for name in FUNCS]
    source = HARNESS % {'defines': '\n'.join(defines), 'functions': '\n'.join(f for f in functions if f)}
    c = os.path.join(tmp, 't.c')
    exe = os.path.join(tmp, 't')
    with open(c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    done = subprocess.run([CC, '-std=gnu99', '-Wall', '-Wextra', '-Werror', '-o', exe, c],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError('the poll did not compile with every warning fatal:\n' + done.stderr)
    return exe


class Run:
    """One run of the poll: for each tick, the ports whose link it read, the reads that did not come
    back, every request in the order made, and the changes it told; and how many times the softc lock
    was taken. extra is dp.link_extra (OCTEP_DP_LINK_EXTRA when None), set to extra_then at tick
    extra_at. idle, the ports their lagg does not send by, from tick 2 on."""

    def __init__(self, exe, nif=16, ticks=40, lagg=(), carry=(), port=-1, start=0, length=0,
                 fail=-2, fail_start=0, fail_length=0, extra=None, extra_at=-1, extra_then=0, idle=()):
        mask = lambda ports: str(sum(1 << p for p in ports))
        if extra is None:
            extra = int(constant('OCTEP_DP_LINK_EXTRA') or 3)
        ran = subprocess.run([exe, str(nif), str(ticks), mask(lagg), mask(carry), str(port), str(start),
                              str(length), str(fail), str(fail_start), str(fail_length), str(extra),
                              str(extra_at), str(extra_then)],
                             capture_output=True, text=True, timeout=60, env=dict(os.environ, IDLE=mask(idle)))
        self.out = ran.stdout
        self.code = ran.returncode
        self.reads, self.failed, self.asked, self.events = [], [], [], []
        m = re.search(r'^locks (\d+)$', ran.stdout, re.M)
        self.locks = int(m.group(1)) if m else None
        for line in ran.stdout.splitlines():
            m = re.fullmatch(r'(\d+):(.*)', line)
            if not m:
                continue
            words = m.group(2).split()
            self.reads.append([int(w[1:]) for w in words if w.startswith('r')])
            self.failed.append([int(w[1:]) for w in words if w.startswith('x')])
            self.asked.append([w for w in words if w[0] in 'rx'])
            self.events += [(int(m.group(1)), w[0], int(w[1:])) for w in words if w[0] in '+-o']

    def read_at(self, port):
        return [t for t, r in enumerate(self.reads) if port in r]


class LinkPoll(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.exe = build(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_poll(self, **kw):
        r = Run(self.exe, **kw)
        self.assertEqual(r.code, 0, r.out[-400:])
        return r

    def test_the_parts_are_in_the_source(self):
        for name in FUNCS:
            self.assertIsNotNone(function(SOURCE, name), name + ' is not in octep_dp.c')
        for name in ('OCTEP_DP_LINK_WATCH', 'OCTEP_DP_LINK_EXTRA'):
            self.assertIsNotNone(constant(name), name + ' is not in octep.h')
        for field in ('link_watch_until', 'link_read_tick', 'dp_link_tick'):
            self.assertIn(field, HEADER)

    def test_a_5_s_loss_of_a_port_carrying_connections_is_seen_at_once(self):
        # Port6 has its turn at ticks 6 and 22; the loss is 8 to 12, between them.
        r = self.run_poll(carry=[6], port=6, start=8, length=5)
        self.assertEqual(r.events, [(8, '-', 6), (13, '+', 6)])

    def test_a_10_s_loss_of_a_port_carrying_connections_is_seen_at_once(self):
        r = self.run_poll(carry=[6], port=6, start=8, length=10)
        self.assertEqual(r.events, [(8, '-', 6), (18, '+', 6)])

    def test_the_return_is_seen_although_the_take_out_left_nothing_naming_the_port(self):
        # Read every tick while it carries, then while it is watched, then at its turn alone: the
        # stand-in makes nothing again by it once it is back.
        r = self.run_poll(carry=[6], port=6, start=8, length=10)
        self.assertEqual(r.read_at(6), list(range(19)) + [22, 38])

    def test_a_port_carrying_nothing_is_read_at_its_turn_alone(self):
        r = self.run_poll(carry=[2], port=6, start=8, length=5)
        self.assertEqual(r.read_at(6), [6, 22, 38])
        self.assertEqual(r.events, [])

    def test_a_lagg_member_is_read_every_tick_as_before(self):
        r = self.run_poll(lagg=[3, 4], port=3, start=8, length=5)
        self.assertEqual(r.read_at(3), list(range(40)))
        self.assertEqual(r.events, [(8, '-', 3), (13, '+', 3)])

    def test_a_lagg_member_that_is_not_sent_by_gives_back_what_leaves_by_it_and_only_that(self):
        for extra in (0, 3):
            r = self.run_poll(lagg=[3, 4, 5], carry=[3, 4], idle=[4, 5], extra=extra)
            self.assertEqual(r.events, [(2, 'o', 4)])

    def test_a_loss_the_rotation_sees_first_is_watched_the_same(self):
        r = self.run_poll(carry=[6], port=6, start=6, length=5)
        self.assertEqual(r.events, [(6, '-', 6), (11, '+', 6)])

    def test_a_loss_longer_than_the_watch_goes_back_to_the_rotation(self):
        watch = int(constant('OCTEP_DP_LINK_WATCH') or 0)
        self.assertGreater(watch, 10)
        r = self.run_poll(ticks=8 + watch + 60, carry=[6], port=6, start=8, length=watch + 30)
        back = 8 + watch + 30
        turn = next(t for t in range(back, back + 16) if t % 16 == 6)
        self.assertEqual(r.events, [(8, '-', 6), (turn, '+', 6)])
        after = [t for t in r.read_at(6) if t >= 8 + watch]
        self.assertEqual([t for t in after if t <= turn], [t for t in range(8 + watch, turn + 1) if t % 16 == 6])

    def test_each_tick_reads_the_rotation_s_port_and_the_ports_that_need_it(self):
        r = self.run_poll(ticks=32, lagg=[9], carry=[2, 6])
        for t, reads in enumerate(r.reads):
            self.assertEqual(sorted(reads), sorted({t % 16, 2, 6, 9}), 'tick %d' % t)
            self.assertEqual(len(reads), len(set(reads)), 'a port read twice in tick %d' % t)
        self.assertEqual(r.events, [])

    # The bound: the ports that carry can be most of them (a LAN bridge of eleven front ports on the
    # XGS 3300), and twelve to sixteen reads a tick is what the rotation was made to avoid.

    def extra(self):
        extra = int(constant('OCTEP_DP_LINK_EXTRA') or 0)
        self.assertGreater(extra, 0)
        return extra

    def test_however_many_ports_carry_a_tick_reads_the_bound_beside_the_rotation(self):
        extra = self.extra()
        for carrying in (3, 11, 16):
            r = self.run_poll(ticks=64, lagg=[], carry=range(carrying))
            for t, reads in enumerate(r.reads):
                self.assertIn(t % 16, reads, 'tick %d' % t)
                self.assertLessEqual(len(reads), 1 + extra, '%d carrying, tick %d: %s' % (carrying, t, reads))
                self.assertEqual(len(reads), len(set(reads)), 'a port read twice in tick %d' % t)

    def test_the_bound_leaves_the_lagg_members_read_every_tick(self):
        r = self.run_poll(ticks=48, lagg=[14, 15], carry=range(14))
        for t, reads in enumerate(r.reads):
            self.assertTrue({14, 15} <= set(reads), 'tick %d: %s' % (t, reads))
            self.assertLessEqual(len(set(reads) - {14, 15, t % 16}), self.extra(), 'tick %d' % t)

    def test_with_every_port_carrying_each_is_read_in_turn_within_five_ticks(self):
        r = self.run_poll(ticks=160, carry=range(16))
        for p in range(16):
            at = r.read_at(p)
            gaps = [b - a for a, b in zip(at, at[1:]) if a >= 16]
            self.assertLessEqual(max(gaps), 5, 'port %d read at %s' % (p, at))

    def test_with_every_port_carrying_a_loss_of_five_ticks_is_seen_wherever_it_falls(self):
        for start in range(20, 36):
            r = self.run_poll(ticks=60, carry=range(16), port=6, start=start, length=5)
            down = [t for t, e, p in r.events if e == '-']
            self.assertEqual(len(down), 1, 'start %d: %s' % (start, r.events))
            self.assertTrue(start <= down[0] < start + 5, 'start %d: %s' % (start, r.events))

    # In ticks, not seconds: a tick on an appliance is a second and the poll's own work after it, and
    # with more ports carrying than the bound a port's reads are ticks apart. The numbers are the ones
    # octep.h gives at OCTEP_DP_LINK_EXTRA, for its default.

    def gaps(self, carrying):
        """How many ticks apart the reads of each carrying port are, once the rotation has been round."""
        r = self.run_poll(ticks=200, carry=range(carrying))
        out = []
        for p in range(carrying):
            at = r.read_at(p)
            out += [b - a for a, b in zip(at, at[1:]) if a >= 32]
        return out

    def test_how_many_ticks_apart_a_carrying_port_is_read(self):
        self.assertEqual(self.extra(), 3, 'the numbers below and in octep.h are for a bound of 3')
        for carrying, apart in ((1, 1), (3, 1), (4, 2), (12, 4), (16, 5)):
            self.assertEqual(max(self.gaps(carrying)), apart, '%d carrying' % carrying)

    def test_a_loss_shorter_than_the_gap_between_two_reads_can_fall_between_them(self):
        # Sixteen carrying: a loss of four ticks of Port6, whose reads can be five apart, goes unseen
        # at some of the ticks it can start at, and is seen at the others.
        unseen = [start for start in range(20, 52)
                  if not [e for e in self.run_poll(ticks=70, carry=range(16), port=6, start=start,
                                                   length=4).events if e[1] == '-']]
        self.assertTrue(unseen)
        self.assertLess(len(unseen), 32)
        # Three carrying: each is read every tick, so a loss of one tick is seen wherever it falls.
        for start in range(20, 36):
            r = self.run_poll(ticks=50, carry=[2, 6, 9], port=6, start=start, length=1)
            self.assertEqual(r.events, [(start, '-', 6), (start + 1, '+', 6)], 'start %d' % start)

    def test_a_port_that_lost_its_link_comes_before_the_ports_that_carry(self):
        # Every port carrying: once its loss is seen it is read every tick, so its return is seen
        # in the tick it comes back, where the others wait their turn.
        r = self.run_poll(ticks=60, carry=range(16), port=6, start=20, length=10)
        down = next(t for t, e, p in r.events if e == '-')
        self.assertEqual([e for e in r.events if e[1] == '+'], [(30, '+', 6)])
        self.assertEqual([t for t in r.read_at(6) if down <= t <= 30], list(range(down, 31)))
        for t in range(down, 31):
            self.assertLessEqual(len(r.reads[t]), 1 + self.extra(), 'tick %d' % t)

    # NetAgent not answering: each read that does not come back costs up to four seconds on the
    # thread taskqueue, so a failed rotation read ends the tick's link reads, and so does the first
    # read beside it that fails; and an error is not a link-down.

    def test_nothing_is_read_beside_the_rotation_once_its_read_failed(self):
        r = self.run_poll(lagg=[9], carry=[2, 6], port=6, start=8, length=5, fail=-1, fail_start=8,
                          fail_length=5)
        for t in range(8, 13):
            self.assertEqual(r.asked[t], ['x%d' % (t % 16)], 'tick %d' % t)
        self.assertEqual(r.events, [])
        for t in (7, 13):
            self.assertEqual(sorted(r.reads[t]), sorted({t % 16, 2, 6, 9}), 'tick %d' % t)

    def test_the_reads_beside_the_rotation_stop_at_the_first_that_fails(self):
        # Port2 carrying and not answering for ticks 8 to 12 while its link is gone from 8 to 20:
        # nothing is read after it in those ticks, its loss is told only once a read of it comes
        # back, and the other ports are still read.
        r = self.run_poll(carry=[2, 6, 7], port=2, start=8, length=13, fail=2, fail_start=8, fail_length=5)
        for t in range(8, 13):
            self.assertIn('x2', r.asked[t], 'tick %d' % t)
            self.assertEqual(r.asked[t][-1], 'x2', 'a read after the failed one in tick %d' % t)
        self.assertEqual(r.events, [(13, '-', 2), (21, '+', 2)])
        for p in (6, 7):
            self.assertLessEqual(max(b - a for a, b in zip(r.read_at(p), r.read_at(p)[1:])), 2, p)

    def test_a_lagg_member_that_fails_ends_the_tick_s_link_reads(self):
        r = self.run_poll(lagg=[3, 4], carry=[6], fail=3, fail_start=8, fail_length=3)
        for t in range(8, 11):
            self.assertEqual(r.asked[t][-1], 'x3', 'tick %d: %s' % (t, r.asked[t]))
            self.assertNotIn('r6', r.asked[t][r.asked[t].index('x3'):], 'tick %d' % t)
        self.assertEqual(r.events, [])

    # dp.link_extra: the bound, read each tick, and a loader tunable. 0 is the poll of 0.2.0-alpha.1.3,
    # for a comparison and as the way back without a downgrade if the reads beside the rotation
    # trouble a box's NetAgent.

    def test_link_extra_0_reads_the_rotation_s_port_and_the_lagg_members_alone(self):
        # As the release did: Port6's loss away from its turn is not seen, and the next hops are not
        # walked, so the softc lock is never taken.
        r = self.run_poll(ticks=48, extra=0, lagg=[9], carry=[2, 6], port=6, start=8, length=5)
        for t, asked in enumerate(r.asked):
            self.assertEqual(asked, ['r%d' % (t % 16)] + ([] if t % 16 == 9 else ['r9']), 'tick %d' % t)
        self.assertEqual(r.events, [])
        self.assertEqual(r.locks, 0)

    def test_link_extra_0_reads_every_lagg_member_after_a_failed_read_as_the_release_did(self):
        r = self.run_poll(extra=0, lagg=[9, 10], carry=[6], fail=-1, fail_start=8, fail_length=3)
        for t in range(8, 11):
            rot = t % 16
            self.assertEqual(r.asked[t], ['x%d' % p for p in [rot] + [p for p in (9, 10) if p != rot]],
                             'tick %d' % t)
        self.assertEqual(r.events, [])

    def test_link_extra_set_between_two_ticks_holds_from_the_next(self):
        # 3 to 0 at tick 12, with Port6 inside its watch: neither it nor Port2 is read beside the
        # rotation any more, and Port6's return is seen at its turn.
        r = self.run_poll(ticks=40, carry=[2, 6], port=6, start=8, length=20, extra_at=12, extra_then=0)
        self.assertEqual(r.read_at(6), list(range(12)) + [22, 38])
        self.assertEqual(r.read_at(2), list(range(12)) + [18, 34])
        self.assertEqual(r.events, [(8, '-', 6), (38, '+', 6)])
        # 0 to the default at tick 20: the ports that carry are read every tick from it, and a loss
        # after it is seen at once (and its return, after which the stand-in makes nothing by it).
        r = self.run_poll(ticks=40, extra=0, carry=[2, 6], port=6, start=24, length=5, extra_at=20,
                          extra_then=self.extra())
        self.assertEqual(r.read_at(6), [6] + list(range(20, 30)) + [38])
        self.assertEqual(r.read_at(2), [2, 18] + list(range(20, 40)))
        self.assertEqual(r.events, [(24, '-', 6), (29, '+', 6)])
        self.assertEqual(r.locks, 20)

    def test_link_extra_above_the_ports_reads_each_carrying_port_once_a_tick(self):
        for extra in (16, 0xffffffff):
            r = self.run_poll(ticks=48, extra=extra, lagg=[14], carry=range(11))
            for t, reads in enumerate(r.reads):
                self.assertEqual(sorted(reads), sorted(set(range(11)) | {14, t % 16}), 'tick %d' % t)
                self.assertEqual(len(reads), len(set(reads)), 'a port read twice in tick %d' % t)


if __name__ == '__main__':
    unittest.main(verbosity=2)
