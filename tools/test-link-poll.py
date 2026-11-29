#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
"""The XGS 3300's link poll, octep_dp_link_poll in contrib/octep/octep_dp.c, away from any appliance:
which front ports a tick reads, and when a link lost and back is seen.

The poll reads one port a tick on its rotation - sixteen seconds a sweep on the second XGS 3300 - and
every lagg member every tick. A port outside a lagg that lost its link for less than a sweep was never
seen down, so the connections in hardware leaving by it were not taken out: measured 2026-11-15, the
second XGS 3300's Port6 taken down at its switch for 10 s and not seen
(docs/measurements/lag-member-loss-3300-2026-11-15.md). Since then a port a connection in hardware
leaves by is read every tick as well, and a port that lost its link while one did stays read every
tick until its return is seen, for OCTEP_DP_LINK_WATCH seconds at most.

The poll and the three functions it calls for that are cut out of octep_dp.c, compiled with stand-ins
for the kernel and the rest of the driver around them, every warning fatal, and run tick by tick with
a link lost on one port: a 5 s and a 10 s loss of a port a next hop in use names, away from its turn;
the same port carrying nothing, which is read at its turn alone; a lagg member; a loss the rotation
sees first; a loss longer than the watch; and what each tick costs - one link read for the rotation's
port and one for each port that needs it. The stand-in for octep_dp_link_change frees the next hops
naming a port whose loss it is told, as octep_dp_port_down's take-out leaves them, and the stand-ins
for the NetAgent requests refuse to be called with the softc lock held.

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
FUNCS = ('octep_dp_link_carriers', 'octep_dp_link_watched', 'octep_dp_link_seen', 'octep_dp_link_poll')
CONSTANTS = ('OCTEP_DP_IF_MAX', 'OCTEP_DP_IF_PORT_AUTO', 'OCTEP_NHOP_MAX', 'OCTEP_FLOW_CAND_SLOTS',
             'OCTEP_DP_LINK_WATCH')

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
	uint32_t	 speed;
};

struct octep_softc {
	struct mtx		 mtx;
	int			 dp_link_running;
	uint32_t		 dp_nif;
	uint32_t		 dp_link_next;
	struct octep_dp_if	 dp_if[OCTEP_DP_IF_MAX];
	struct octep_nhop_ent	 dp_nhop[OCTEP_NHOP_MAX];
	uint32_t		 dp_nhop_hi;
	volatile unsigned	 dp_fast_make_left;
	volatile uint64_t	 dp_fast_make_held[OCTEP_FLOW_CAND_SLOTS / 64];
	unsigned		 dp_fast_make_per_sec;
	uint32_t		 dp_auto;
	struct timeout_task	 dp_link_task;
};

static time_t time_uptime;
static int hz = 1000;
static void *vnet0, *taskqueue_thread;
static int tick, loss_port = -1, loss_from, loss_len;

static void
fail(const char *what)
{
	printf("\nFAIL %%s at tick %%d\n", what, tick);
	exit(1);
}

/* __unused: a poll that takes no lock of its own (main's before the watch) does not call them */
static __unused void mtx_lock(struct mtx *m) { if (m->held) fail("the softc lock taken twice"); m->held = 1; }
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

/* NetAgent: a read of a port's link, which sleeps, so never with the softc lock held. */
static int
octep_nwa_port_link(struct octep_softc *sc, uint32_t port, int *up)
{
	unlocked(sc, "a link read with the softc lock held");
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

static void octep_rpc_platform_learn(struct octep_softc *sc) { unlocked(sc, "the platform read locked"); }
static void octep_dp_vlan_lifs(struct octep_softc *sc) { (void)sc; }
static void octep_flow_keepalive(struct octep_softc *sc) { (void)sc; }
static void octep_flow_sweep(struct octep_softc *sc) { (void)sc; }
static void octep_dp_flows_ipsec_audit(struct octep_softc *sc) { (void)sc; }
static void octep_dp_handback_run(struct octep_softc *sc) { (void)sc; }
static int octep_dp_flow_drain(struct octep_softc *sc, int all) { (void)sc; (void)all; return (0); }
static void octep_ipsec_stats_poll(struct octep_softc *sc) { (void)sc; }
static void octep_dp_capture_auto(struct octep_softc *sc) { unlocked(sc, "the capture check locked"); }

%(functions)s

static struct octep_softc softc;
static struct ifnet ifs[OCTEP_DP_IF_MAX];
static int a_lagg;

/* nif ticks lagg-mask carry-mask loss-port loss-from loss-len */
int
main(int argc, char **argv)
{
	struct octep_softc *sc = &softc;
	uint32_t nif, lagg, carry, p, k;
	int ticks;

	if (argc != 8)
		return (2);
	nif = (uint32_t)strtoul(argv[1], NULL, 0);
	ticks = atoi(argv[2]);
	lagg = (uint32_t)strtoul(argv[3], NULL, 0);
	carry = (uint32_t)strtoul(argv[4], NULL, 0);
	loss_port = atoi(argv[5]);
	loss_from = atoi(argv[6]);
	loss_len = atoi(argv[7]);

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
		printf("%%d:", tick);
		octep_dp_link_poll(sc, 0);
		printf("\n");
		if (sc->mtx.held)
			fail("the softc lock left held");
	}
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
    """One run of the poll: for each tick, the ports whose link it read and the changes it told."""

    def __init__(self, exe, nif=16, ticks=40, lagg=(), carry=(), port=-1, start=0, length=0):
        mask = lambda ports: str(sum(1 << p for p in ports))
        ran = subprocess.run([exe, str(nif), str(ticks), mask(lagg), mask(carry), str(port), str(start),
                              str(length)], capture_output=True, text=True, timeout=60)
        self.out = ran.stdout
        self.code = ran.returncode
        self.reads, self.events = [], []
        for line in ran.stdout.splitlines():
            m = re.fullmatch(r'(\d+):(.*)', line)
            if not m:
                continue
            words = m.group(2).split()
            self.reads.append([int(w[1:]) for w in words if w.startswith('r')])
            self.events += [(int(m.group(1)), w[0], int(w[1:])) for w in words if w[0] in '+-']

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
        self.assertIsNotNone(constant('OCTEP_DP_LINK_WATCH'), 'OCTEP_DP_LINK_WATCH is not in octep.h')
        self.assertIn('link_watch_until', HEADER)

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


if __name__ == '__main__':
    unittest.main(verbosity=2)
