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
"""What is sent in hardware to a machine behind a bridge follows it when it goes to another of its ports.

A connection in hardware leaves by the port it was made with. A telephone that goes from one access point to
another is behind another port of the LAN's bridge from then on; the host's bridge learns that from any frame it
sends, and what the coprocessor sent it went on to the port it had left. On the XGS 136 a download stood still for up to
7.4 seconds after such a move, and for 1.4 with the host alone; a stream of datagrams came back only with the
machine itself.

The two drivers look at the sender of every frame the host is handed, and take back what goes to a machine
that has come by another port of its bridge. Their own code is read here: the functions of that, and those
that say which ports are behind one bridge, cut out of contrib/npuep and contrib/octep and compiled with stand-ins for
the kernel, every warning fatal. Ports 0 to 2 are in a bridge, as is the lagg of ports 3 and 4; port 5 is in another
bridge, port 6 in none, and port 7 in a lagg that is in none.

What is not had here: a coprocessor, and the host's bridge.

    python3 tools/test-station-moves.py

Regression tests for: #1631, #1644
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

HARNESS = r'''
#include <sys/types.h>
#include <endian.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned int u_int;
#define	__aligned(n)	__attribute__((aligned(n)))
#define	CACHE_LINE_SIZE	64
#define	MIN(a, b)	((a) < (b) ? (a) : (b))
static int ticks = 100000, hz = 1000;

static uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] << 8 | b[1])); }
static uint32_t
be32dec(const void *p)
{
	const uint8_t *b = p;

	return ((uint32_t)b[0] << 24 | (uint32_t)b[1] << 16 | (uint32_t)b[2] << 8 | b[3]);
}

/* the atomics of one CPU; the word another changes meanwhile is the test's to say: meddle */
static int meddle;
static uint64_t atomic_load_64(const volatile uint64_t *p) { return (*p); }
static void atomic_store_64(volatile uint64_t *p, uint64_t v) { *p = v; }
static void atomic_store_rel_int(volatile u_int *p, u_int v) { *p = v; }
static u_int atomic_readandclear_int(volatile u_int *p) { u_int v = *p; *p = 0; return (v); }
static int atomic_cmpset_int(volatile u_int *p, u_int a, u_int b) { if (*p != a) return (0); *p = b; return (1); }
static int
atomic_cmpset_64(volatile uint64_t *p, uint64_t a, uint64_t b)
{

	if (meddle != 0) {
		meddle = 0;
		return (0);
	}
	if (*p != a)
		return (0);
	*p = b;
	return (1);
}

struct task { int runs; };
struct taskqueue { int n; };
static void taskqueue_enqueue(struct taskqueue *q, struct task *t) { q->n++; t->runs++; }

/* the interfaces: what says where a port is */
struct ifnet { void *if_bridge, *if_lagg, *if_softc; };
struct epoch_tracker { int x; };
#define	NET_EPOCH_ENTER(et)	((et).x = 1)
#define	NET_EPOCH_EXIT(et)	do { if ((et).x != 1) abort(); } while (0)
#define	PORTS	8
static struct ifnet port_if[PORTS], lagg_if[2];
static struct { struct ifnet *ifp; } lagg_sc[2];
static int bridge_sc[2];
static struct { void *next[2]; struct ifnet *ifp; void *sc; } in_bridge[PORTS + 2];
static struct { struct ifnet *ifp; void *sc; } in_lagg[PORTS];
#define	CONNS	64

@DRIVER@

static int
mac_of(const char *s, uint8_t *m)
{
	unsigned int b[6];
	int i;

	if (sscanf(s, "%x:%x:%x:%x:%x:%x", &b[0], &b[1], &b[2], &b[3], &b[4], &b[5]) != 6)
		return (0);
	for (i = 0; i < 6; i++)
		m[i] = (uint8_t)b[i];
	return (1);
}

static void
member(int i, struct ifnet *ifp, void *bridge)
{

	in_bridge[i].ifp = ifp;
	in_bridge[i].sc = bridge;
	ifp->if_bridge = &in_bridge[i];
}

static uint32_t
nhop_to(const char *s, int port, int vlan)
{
	nhop_t nh;
	uint32_t n;

	memset(&nh, 0, sizeof(nh));
	if (!mac_of(s, nh.dmac))
		exit(2);
	nh.PORT = port;
	nh.mtu = 1500;
	nh.vlan = (uint16_t)vlan;
	if ((n = nhop_get(SC, &nh)) == 0)
		exit(3);
	return (n);
}

int
main(void)
{
	softc_t *sc = SC;
	nhop_t nh;
	char what[16], a[32], b[32];
	uint32_t k;
	uint8_t m[6];
	int i, n, p, q, v;

	for (i = 0; i < 2; i++) {
		lagg_sc[i].ifp = &lagg_if[i];
		lagg_if[i].if_softc = &lagg_sc[i];
	}
	for (i = 3; i < PORTS; i++)
		if (i < 5 || i == 7) {
			in_lagg[i].ifp = &port_if[i];
			in_lagg[i].sc = &lagg_sc[i == 7];
			port_if[i].if_lagg = &in_lagg[i];
		}
	for (i = 0; i < 3; i++)
		member(i, &port_if[i], &bridge_sc[0]);
	member(PORTS, &lagg_if[0], &bridge_sc[0]);
	member(5, &port_if[5], &bridge_sc[1]);
	ready(sc);
	while (scanf("%15s", what) == 1) {
		if (strcmp(what, "conn") == 0) {
			/* a connection: its original goes to the first machine, its reply to the second */
			if (scanf("%31s %d %d %31s %d", a, &p, &v, b, &q) != 5 || sc->NLIVE == CONNS)
				return (2);
			for (i = 0; sc->CONN[i].used; i++)
				;
			NHOP(&sc->CONN[i], 0) = nhop_to(a, p, v);
			NHOP(&sc->CONN[i], 1) = nhop_to(b, q, 0);
			sc->CONN[i].used = 1;
			sc->LIVE[sc->NLIVE++] = (uint32_t)i;
		} else if (strcmp(what, "heard") == 0) {
			if (scanf("%d %31s", &p, a) != 2 || !mac_of(a, m))
				return (2);
			HEARD(p, m);
		} else if (strcmp(what, "pass") == 0) {
			PASS();
		} else if (strcmp(what, "ticks") == 0) {
			if (scanf("%d", &n) != 1)
				return (2);
			ticks += n;
		} else if (strcmp(what, "meddle") == 0)
			meddle = 1;
		else if (strcmp(what, "set") == 0) {
			/* a word of one driver's own */
			if (scanf("%31s %d", a, &n) != 2 || !own(sc, a, n))
				return (2);
		} else if (strcmp(what, "gone") == 0) {
			memset(&nh, 0, sizeof(nh));
			if (scanf("%31s %d %d", a, &nh.PORT, &v) != 3 || !mac_of(a, nh.dmac))
				return (2);
			nh.vlan = (uint16_t)v;
			printf("{\"gone\": %d}\n", GONE(&nh));
		} else if (strcmp(what, "show") == 0) {
			printf("{\"due\": %u, \"kicks\": %d, \"moves\": %ju, \"out\": %ju, \"full\": %ju, \"live\": [",
				sc->OWN(stations_due), queue.n, (uintmax_t)sc->OWN(station_moves),
				(uintmax_t)sc->OWN(station_out), (uintmax_t)sc->OWN(station_full));
			for (k = 0; k < sc->NLIVE; k++)
				printf("%s%u", k ? ", " : "", sc->LIVE[k]);
			printf("], \"at\": {");
			for (i = n = 0; i < STATION(S); i++)
				if (sc->OWN(station)[i] != 0)
					printf("%s\"%012jx\": [%d, %d]", n++ ? ", " : "",
						(uintmax_t)STATION(_MAC)(sc->OWN(station)[i]),
						STATION(_PORT)(sc->OWN(station)[i]), STATION(_SINCE)(sc->OWN(station)[i]));
			printf("}}\n");
		} else
			return (2);
	}
	return (locked ? 3 : 0);
}
'''

ARMADA = r'''static int npugiu_port_count(void) { return (PORTS); }
static void *npugiu_port_ifp(int i) { return (&port_if[i]); }

@NHOP_STRUCTS@
@NHOP_FUNCTIONS@

struct npuep_nhop { int port; uint8_t iface; uint16_t mtu, vlan; uint8_t dmac[6], smac[6]; };
@DEFINES@
@ENTRY@
struct npuflow_conn { int used, making; uint32_t nhop[2]; };
struct npuflow_softc {
	struct npuflow_conn conn_[CONNS], *conn;
	uint32_t conn_live[CONNS], conn_nlive;
	struct npuflow_nhop_ent *nhop, nhop_[2048];
	uint32_t nhop_cap, nhop_hi, nhop_used, nhop_mtu;
	uint64_t nhop_full, station_moves, station_out, station_full;
	volatile uint64_t station[NPUFLOW_STATIONS];
	int station_when[NPUFLOW_STATIONS];
	volatile u_int stations_due, fast_kicked;
	int fast_last, detaching;
	struct taskqueue *tq;
	struct task fast_task;
};
static struct npuflow_softc soft, *npuflow_sc = &soft;
static struct taskqueue queue;
static int locked;
#define	FLOW_LOCK(sc)	do { (void)(sc); if (locked++) abort(); } while (0)
#define	FLOW_UNLOCK(sc)	do { (void)(sc); if (--locked) abort(); } while (0)
static void npuflow_station_add(struct npuflow_softc *, const struct npuep_nhop *);
static void npuflow_nhop_put(struct npuflow_softc *, int);

/* a takeout gives the next hops back and moves the last live connection into the place it frees */
static void
npuflow_takeout(struct npuflow_softc *sc, int c)
{
	uint32_t k;

	if (locked)
		abort();
	FLOW_LOCK(sc);
	npuflow_nhop_put(sc, (int)sc->conn[c].nhop[0]);
	npuflow_nhop_put(sc, (int)sc->conn[c].nhop[1]);
	sc->conn[c].used = 0;
	for (k = 0; sc->conn_live[k] != (uint32_t)c; k++)
		;
	sc->conn_live[k] = sc->conn_live[--sc->conn_nlive];
	FLOW_UNLOCK(sc);
}

@FUNCTIONS@


#define	HEARD(p, m)	npuflow_station_heard(p, m)
#define	PASS()		do { sc->fast_kicked = 0; npuflow_stations(sc); sc->fast_last = ticks; } while (0)
#define	GONE(nh)	npuflow_station_gone(sc, nh)
#define	PORT		port
#define	CONN		conn
#define	NHOP(c, d)	(c)->nhop[d]
#define	LIVE		conn_live
#define	NLIVE		conn_nlive
#define	OWN(f)		f
#define	STATION(x)	NPUFLOW_STATION ## x
typedef struct npuflow_softc softc_t;
typedef struct npuep_nhop nhop_t;
#define	SC		npuflow_sc

static void
ready(softc_t *sc)
{

	sc->conn = sc->conn_;
	sc->nhop = sc->nhop_;
	sc->nhop_cap = 2048;
	sc->nhop_hi = 2;
	sc->nhop_mtu = UINT16_MAX;
	sc->tq = &queue;
	sc->fast_last = ticks - hz;
}

static uint32_t
nhop_get(softc_t *sc, nhop_t *nh)
{
	uint8_t rev;
	int fresh, n;

	nh->iface = (uint8_t)(nh->port + 3);
	FLOW_LOCK(sc);
	n = npuflow_nhop_get(sc, nh, 0x0800, &rev, &fresh);
	FLOW_UNLOCK(sc);
	return (n < 2 ? 0 : (uint32_t)n);
}

static int
own(softc_t *sc, const char *what, int n)
{

	if (strcmp(what, "detaching") != 0)
		return (0);
	sc->detaching = n;
	return (1);
}
'''

OCTEON = r'''#define	OCTEP_DP_IF_MAX	PORTS
#define	OCTEP_NHOP_MAX	2048
#define	ETHERTYPE_VLAN	0x8100
#define	ETHERTYPE_QINQ	0x88a8
#define	ETHER_ADDR_LEN	6
#include <errno.h>
#define	MA_OWNED	1
@DEFINES@
@NHOP@
@ENTRY@
enum { OCTEP_MF_NONE, OCTEP_MF_PROGRAMMED };
struct octep_conn { int used, doomed; struct { int state; uint32_t nhop; } mf[2]; };
struct octep_softc {
	struct { struct ifnet *ifp; } dp_if[OCTEP_DP_IF_MAX];
	struct octep_conn conn_[CONNS], *dp_conn;
	uint32_t dp_conn_live[CONNS], dp_conn_nlive;
	struct octep_nhop_ent dp_nhop[OCTEP_NHOP_MAX];
	uint32_t dp_nhop_max, dp_nhop_hi, dp_nhop_used, dp_nhop_mtu;
	uint64_t dp_nhop_shared, dp_nhop_full, dp_station_moves, dp_station_out, dp_station_full, dp_fast_kicks;
	volatile uint64_t dp_station[OCTEP_STATIONS];
	int dp_station_when[OCTEP_STATIONS];
	volatile u_int dp_stations_due, dp_fast_kick;
	int dp_fast, dp_auto, mtx;
	struct taskqueue *dp_fast_tq;
	struct task dp_fast_task;
};
static struct octep_softc soft;
static struct taskqueue queue;
static int silent, handbacks, locked;
#define	mtx_lock(m)	do { (void)(m); if (locked++) abort(); } while (0)
#define	mtx_unlock(m)	do { (void)(m); if (--locked) abort(); } while (0)
#define	mtx_assert(m, w)	do { if (locked != 1) abort(); } while (0)
static int octep_rpc_nhop_program(struct octep_softc *sc, uint32_t i, uint8_t rev, const struct octep_nhop *nh)
{ return ((void)sc, (void)i, (void)rev, (void)nh, 0); }
static void octep_station_add(struct octep_softc *, const struct octep_nhop *);
static void octep_nhop_put(struct octep_softc *, uint32_t);
static void octep_dp_handback_run(struct octep_softc *sc) { (void)sc; if (locked) abort(); handbacks++; }

@NHOP_STRUCTS@
@NHOP_FUNCTIONS@

/* a takeout gives the next hops back and moves the last live connection into the place it frees; with silent the
   coprocessor does not answer, and the connection stays, marked for the audit */
static int
octep_conn_takeout(struct octep_softc *sc, struct octep_conn *c, int reclaim)
{
	uint32_t k;

	if (locked != 1 || reclaim != 1)
		abort();
	if (silent != 0) {
		c->doomed = 1;
		return (ETIMEDOUT);
	}
	octep_nhop_put(sc, c->mf[0].nhop);
	octep_nhop_put(sc, c->mf[1].nhop);
	c->used = 0;
	for (k = 0; sc->dp_conn_live[k] != (uint32_t)(c - sc->dp_conn); k++)
		;
	sc->dp_conn_live[k] = sc->dp_conn_live[--sc->dp_conn_nlive];
	return (0);
}

@FUNCTIONS@

static uint16_t tagged;		/* the ethertype of the next frame, 0 for IPv4 */
static void
heard(struct octep_softc *sc, int port, const uint8_t *m)
{
	uint8_t f[14] = { 0xff, 0xff, 0xff, 0xff, 0xff, 0xff };

	memcpy(f + 6, m, 6);
	f[12] = (uint8_t)((tagged ? tagged : 0x0800) >> 8);
	f[13] = (uint8_t)tagged;
	tagged = 0;
	octep_station_heard(sc, port, f);
}
#define	HEARD(p, m)	heard(sc, p, m)
#define	PASS()		do { sc->dp_fast_kick = 0; octep_stations(sc); } while (0)
#define	GONE(nh)	octep_station_gone(sc, nh)
#define	PORT		ifname_unit
#define	CONN		dp_conn
#define	NHOP(c, d)	(c)->mf[d].nhop
#define	LIVE		dp_conn_live
#define	NLIVE		dp_conn_nlive
#define	OWN(f)		dp_ ## f
#define	STATION(x)	OCTEP_STATION ## x
typedef struct octep_softc softc_t;
typedef struct octep_nhop nhop_t;
#define	SC		(&soft)

static void
ready(softc_t *sc)
{
	int i;

	for (i = 0; i < PORTS; i++)
		sc->dp_if[i].ifp = &port_if[i];
	for (i = 0; i < CONNS; i++)
		sc->conn_[i].mf[0].state = sc->conn_[i].mf[1].state = OCTEP_MF_PROGRAMMED;
	sc->dp_conn = sc->conn_;
	sc->dp_nhop_max = OCTEP_NHOP_MAX;
	sc->dp_nhop_mtu = UINT16_MAX;
	sc->dp_fast = sc->dp_auto = 1;
	sc->dp_fast_tq = &queue;
}

static uint32_t
nhop_get(softc_t *sc, nhop_t *nh)
{
	uint32_t n = 0;
	int err;

	nh->iface = (uint32_t)nh->ifname_unit + 0x10;
	mtx_lock(&sc->mtx);
	err = octep_nhop_get(sc, nh, &n);
	mtx_unlock(&sc->mtx);
	return (err != 0 ? 0 : n);
}

static int
own(softc_t *sc, const char *what, int n)
{

	if (strcmp(what, "tagged") == 0)
		tagged = (uint16_t)n;
	else if (strcmp(what, "silent") == 0)
		silent = n;
	else if (strcmp(what, "auto") == 0)
		sc->dp_auto = n;
	else if (strcmp(what, "onedirection") == 0)
		sc->dp_conn[n].mf[1].state = OCTEP_MF_NONE;
	else
		return (0);
	return (1);
}
'''


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


def one(pattern, text, what):
    """The one place of text that pattern describes."""
    found = re.findall(pattern, text, re.S | re.M)
    if len(found) != 1:
        raise AssertionError('%s: %d places in the source, not one' % (what, len(found)))
    return found[0]


def function(text, name):
    return one(r'^(?:static )?[\w ]+\*?\n%s\([^;{]*?\n\{\n.*?^}\n' % re.escape(name), text, name)


def struct_of(text, name):
    return one(r'^struct %s \{[^\n]*\n.*?^};\n' % re.escape(name), text, 'struct ' + name)


PHONE, LAPTOP, FAR = '02:00:00:00:00:11', '02:00:00:00:00:12', '02:00:00:00:00:99'


def word(mac):
    return mac.replace(':', '')


NHOP_STRUCTS = ('bridge_member', 'lagg_member', 'lagg_head')
NHOP_FUNCTIONS = ('port_bridge', 'port_lagg', 'port_into', 'ports_one', 'ports_one_lagg', 'port_bridged', 'ports_apart')
STATION = ('station_mac', 'station_set', 'station_find', 'station_heard', 'station_astray', 'stations', 'station_add',
           'station_gone')


def armada():
    """The parts of the XGS 87 to 138's driver."""
    hop, flow = read('contrib', 'npuep', 'npunhop.c'), read('contrib', 'npuep', 'npuflow.c')
    return ARMADA, {
        'NHOP_STRUCTS': ''.join(struct_of(hop, 'npuep_' + s) for s in NHOP_STRUCTS),
        'NHOP_FUNCTIONS': ''.join(function(hop, 'npuep_' + f) for f in NHOP_FUNCTIONS),
        'DEFINES': one(r'^#define\tNPUFLOW_STATION_BITS.*?^#define\tNPUFLOW_STATION_REST[^\n]*\n', flow,
                       'the table of the machines') +
        one(r'^#define\tNPUFLOW_FAST_GAP[^\n]*\n', flow, 'the rest between two kicks'),
        'ENTRY': struct_of(flow, 'npuflow_nhop_ent'),
        'FUNCTIONS': ''.join(function(flow, 'npuflow_' + f) for f in ('nhop_get', 'nhop_put') + STATION),
    }


def octeon():
    """And those of the XGS 2100 to 3300's. What another file of it calls is static here, where it is one file."""
    hop, flow, header = (read('contrib', 'octep', n) for n in ('octep_nhop.c', 'octep_dp.c', 'octep.h'))
    return OCTEON, {
        'NHOP_STRUCTS': ''.join(struct_of(hop, 'octep_' + s) for s in NHOP_STRUCTS),
        'NHOP_FUNCTIONS': ''.join(function(hop, 'octep_' + f) for f in NHOP_FUNCTIONS),
        'DEFINES': one(r'^#define\tOCTEP_STATION_BITS.*?^#define\tOCTEP_STATION_REST[^\n]*\n', header,
                       'the table of the machines'),
        'NHOP': struct_of(header, 'octep_nhop'),
        'ENTRY': struct_of(header, 'octep_nhop_ent'),
        'FUNCTIONS': ''.join('static ' + function(hop, 'octep_' + f) for f in ('nhop_get', 'nhop_put')) +
        ''.join(re.sub(r'^(?!static )', 'static ', function(flow, 'octep_' + f)) for f in STATION),
    }


class Moves:
    """What holds of both drivers: parts() says which is read."""

    @classmethod
    def setUpClass(cls):
        driver, parts = cls.parts()
        text = HARNESS.replace('@DRIVER@', driver)
        for name, part in parts.items():
            text = text.replace('@%s@' % name, part)
        cls.folder = tempfile.mkdtemp(prefix='station-moves-')
        source, cls.program = os.path.join(cls.folder, 'driver.c'), os.path.join(cls.folder, 'driver')
        with open(source, 'w', encoding='utf-8') as f:
            f.write(text)
        done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-o', cls.program, source],
                              capture_output=True, text=True)
        if done.returncode != 0:
            shutil.rmtree(cls.folder)
            raise AssertionError('not compiled:\n' + done.stderr[:4000])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def run_it(self, *lines):
        """What the program says to each "show" and "gone" of these lines."""
        given = '\n'.join(lines) + '\n'
        done = subprocess.run([self.program], input=given, capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0, 'the program ended with %d on:\n%s' % (done.returncode, given))
        return [json.loads(line) for line in done.stdout.splitlines()]

    def test_a_machine_that_stays_is_left_alone(self):
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'heard 0 {PHONE}', 'pass', 'show')
        self.assertEqual((got['due'], got['kicks'], got['moves'], got['live']), (0, 0, 0, [0]))

    def test_the_download_of_one_that_went_to_another_port_is_taken_back(self):
        heard, done = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'heard 1 {PHONE}', 'show', 'pass', 'show')
        self.assertEqual((heard['due'], heard['kicks'], heard['at'][word(PHONE)]), (1, 1, [0, 1]))
        self.assertEqual((done['due'], done['moves'], done['out'], done['live']), (0, 1, 1, []))
        self.assertEqual(done['at'][word(PHONE)], [1, -1], 'the next move is from where it is now')

    def test_in_either_direction_and_nobody_elses(self):
        """Its own by the old port alone: the laptop's stay, and the one it has opened from where it is now."""
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'conn {FAR} 6 0 {LAPTOP} 0', f'conn {PHONE} 0 0 {LAPTOP} 2',
                           f'conn {FAR} 6 0 {PHONE} 1', f'conn {LAPTOP} 2 0 {FAR} 6', f'heard 1 {PHONE}', 'pass', 'show')
        self.assertEqual((sorted(got['live']), got['moves'], got['out']), ([1, 3, 4], 1, 2))

    def test_both_directions_of_one_to_it_are_one_taken_out(self):
        got, = self.run_it(f'conn {PHONE} 0 0 {PHONE} 0', f'conn {FAR} 6 0 {PHONE} 0', f'heard 2 {PHONE}', 'pass', 'show')
        self.assertEqual((got['live'], got['out']), ([], 2))

    def test_ports_that_are_no_move(self):
        """Another bridge, no bridge, and the other port of one lagg, which its switch sends by as it likes."""
        for behind, by in ((0, 5), (0, 6), (0, 7), (3, 4), (4, 3)):
            with self.subTest(behind=behind, by=by):
                got, = self.run_it(f'conn {FAR} 6 0 {PHONE} {behind}', f'heard {by} {PHONE}', 'pass', 'show')
                self.assertEqual((got['kicks'], got['moves'], got['live']), (0, 0, [0]))

    def test_from_a_lagg_in_the_bridge_and_to_it(self):
        for behind, by in ((3, 0), (0, 4)):
            with self.subTest(behind=behind, by=by):
                got, = self.run_it(f'conn {FAR} 6 0 {PHONE} {behind}', f'heard {by} {PHONE}', 'pass', 'show')
                self.assertEqual((got['moves'], got['live']), (1, []))

    def test_who_is_listened_for(self):
        """The machines behind a bridge: no router behind a port of its own, and nobody a VLAN leads to."""
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 1', f'conn {LAPTOP} 0 7 {FAR} 7', 'show')
        self.assertEqual(got['at'], {word(PHONE): [1, -1]})
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 1', f'heard 2 {LAPTOP}', 'heard 2 00:00:00:00:00:00', 'pass', 'show')
        self.assertEqual((got['kicks'], got['moves'], got['live']), (0, 0, [0]))

    def test_back_before_anybody_looked(self):
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'heard 1 {PHONE}', f'heard 0 {PHONE}', 'pass', 'show')
        self.assertEqual((got['moves'], got['live'], got['at'][word(PHONE)]), (0, [0], [0, -1]))

    def test_heard_by_a_third_port_while_the_pass_reads_it(self):
        first, then = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'heard 1 {PHONE}', 'meddle', 'pass', 'show', 'pass', 'show')
        self.assertEqual((first['due'], first['moves'], first['live']), (1, 0, [0]))
        self.assertEqual((then['due'], then['moves'], then['live']), (0, 1, []))

    def test_what_is_made_meanwhile(self):
        """A connection is not made to where the machine was, nor for a second to where it is."""
        answers = self.run_it(
            f'conn {FAR} 6 0 {PHONE} 0', f'gone {PHONE} 0 0', f'gone {LAPTOP} 0 0',		# at once, before any move
            f'heard 1 {PHONE}', f'gone {PHONE} 0 0', f'gone {PHONE} 1 0',			# heard, not looked at yet
            'pass', f'gone {PHONE} 0 0', f'gone {PHONE} 1 0',
            'ticks 999', f'gone {PHONE} 1 0', 'ticks 1', f'gone {PHONE} 1 0', f'gone {PHONE} 0 0',
            f'gone {PHONE} 5 0', f'gone {PHONE} 0 7')						# its MAC on another network
        self.assertEqual([a['gone'] for a in answers], [0, 0, 1, 1, 1, 1, 1, 0, 1, 0, 0])

    def test_one_that_goes_to_and_fro_stays_with_the_host(self):
        lines = [f'conn {FAR} 6 0 {PHONE} 0']
        for i in range(20):
            lines += [f'heard {(i + 1) % 2} {PHONE}', 'pass', 'ticks 400', f'gone {PHONE} {(i + 1) % 2} 0']
        self.assertEqual({a['gone'] for a in self.run_it(*lines)}, {1})

    def test_a_full_table(self):
        """The place of a machine nothing goes to any more is the next one's; with none such it is counted."""
        sets = {}		# by the place they have: npuflow_station_set
        for mac in range(0x020000000001, 0x02000000ffff):
            names = sets.setdefault(mac * 0x9e3779b97f4a7c15 % 2**64 >> 54, [])
            names.append(':'.join(('%012x' % mac)[i:i + 2] for i in range(0, 12, 2)))
            if len(names) == 6:
                break
        full, moved, then = self.run_it(*[f'conn {FAR} 6 0 {m} 0' for m in names[:5]], 'show',
                                        f'heard 1 {names[0]}', 'pass', 'show', f'conn {FAR} 6 0 {names[5]} 2', 'show')
        self.assertEqual((len(full['at']), full['full']), (4, 1))
        self.assertEqual((moved['moves'], len(moved['live'])), (1, 4))
        self.assertEqual((len(then['at']), then['full'], then['at'][word(names[5])]), (4, 1, [2, -1]))
        self.assertNotIn(word(names[0]), then['at'])


@unittest.skipIf(CC is None, 'no C compiler')
class Armada(Moves, unittest.TestCase):
    """The XGS 87 to 138's driver."""
    parts = staticmethod(armada)

    def test_a_kick_waits_for_the_rest_and_is_not_lost(self):
        """A hundredth of a second between two runs; what came in between has the next frame ask, or the sweep."""
        first, then = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', 'pass', f'heard 1 {PHONE}', 'show', 'ticks 10',
                                  f'heard 1 {PHONE}', f'heard 1 {PHONE}', 'show')
        self.assertEqual((first['due'], first['kicks']), (1, 0))
        self.assertEqual((then['due'], then['kicks']), (1, 1))
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', 'set detaching 1', f'heard 1 {PHONE}', 'show')
        self.assertEqual(got['kicks'], 0, 'nothing is queued while the driver goes')


@unittest.skipIf(CC is None, 'no C compiler')
class Octeon(Moves, unittest.TestCase):
    """The XGS 2100 to 3300's."""
    parts = staticmethod(octeon)

    def test_one_kick_at_a_time_and_none_with_the_maker_off(self):
        """The task keeps its runs apart itself; what a frame asks for meanwhile is asked once."""
        first, then = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', *[f'heard 1 {PHONE}'] * 3, 'show', 'pass',
                                  f'heard 2 {PHONE}', 'show')
        self.assertEqual((first['due'], first['kicks']), (1, 1))
        self.assertEqual((then['due'], then['kicks']), (1, 2))
        got, done = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', 'set auto 0', f'heard 1 {PHONE}', 'show', 'pass', 'show')
        self.assertEqual((got['due'], got['kicks']), (1, 0), 'left to the poll')
        self.assertEqual(done['live'], [])

    def test_a_frame_with_a_tag_says_nothing(self):
        for tag in (0x8100, 0x88a8):
            with self.subTest(tag=hex(tag)):
                got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'set tagged {tag}', f'heard 1 {PHONE}', 'pass', 'show')
                self.assertEqual((got['kicks'], got['moves'], got['live']), (0, 0, [0]))

    def test_a_coprocessor_that_does_not_answer(self):
        """The walk ends at the first, and the move is there for the next run."""
        first, then = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', f'conn {PHONE} 0 0 {FAR} 6', f'heard 1 {PHONE}',
                                  'set silent 1', 'pass', 'show', 'set silent 0', 'pass', 'show')
        self.assertEqual((first['due'], first['out'], first['live'], first['at'][word(PHONE)]), (1, 0, [0, 1], [0, 1]))
        self.assertEqual((then['due'], then['out'], then['live']), (0, 1, [1]), 'the audit ends the one it was at')

    def test_a_direction_that_is_not_in_hardware_sends_nothing(self):
        got, = self.run_it(f'conn {FAR} 6 0 {PHONE} 0', 'set onedirection 0', f'heard 1 {PHONE}', 'pass', 'show')
        self.assertEqual((got['moves'], got['out'], got['live']), (1, 0, [0]))


class Source(unittest.TestCase):
    """Where the drivers ask."""

    def test_the_receive_path_asks_of_every_untagged_frame_and_first(self):
        text = read('contrib', 'npuep', 'npugiu.c')
        call = one(r'^\t\t\tif \(et != ETHERTYPE_VLAN && et != ETHERTYPE_QINQ\)\n\t\t\t\tnpuflow_station_heard\('
                   r'npugiu_port_of_tag\(sc, port\),\n\t\t\t\t    src \+ NPUGIU_HDR_LEN \+ ETHER_ADDR_LEN\);\n',
                   text, 'the call in the receive path')
        self.assertLess(text.index(call), text.index('npuflow_cand_push('))

    def test_the_sweep_and_the_fast_task_look_and_the_maker_asks(self):
        flow = read('contrib', 'npuep', 'npuflow.c')
        self.assertIn('\n\tnpuflow_stations(sc);\n', function(flow, 'npuflow_sweep'))
        self.assertIn('\tif (!sc->detaching)\n\t\tnpuflow_stations(sc);\n', function(flow, 'npuflow_fast'))
        make = function(flow, 'npuflow_make')
        asks = make.index('if (npuflow_station_gone(sc, &nho) || npuflow_station_gone(sc, &nhr)) {')
        self.assertLess(asks, make.index('npuflow_conn_alloc('))

    def test_the_octeon_driver_asks_in_the_same_places(self):
        flow = read('contrib', 'octep', 'octep_dp.c')
        call = one(r'^\t\toctep_station_heard\(sc, \(int\)\(dif - sc->dp_if\), mtod\(m, const uint8_t \*\)\);\n', flow,
                   'the call in the receive path')
        # before a frame is held or given to the stack, which may be rid of it at once
        self.assertLess(flow.index(call), flow.index('if (closing && octep_dp_closing_hold(sc, m, &ct, closing, 0,'))
        self.assertIn('\toctep_stations(sc);\n\tsilent = octep_dp_flow_drain(sc, 1);\n', function(flow, 'octep_dp_fast_task'))
        self.assertIn('\toctep_stations(sc);\n\tif (sc->dp_auto != 0)\n\t\t(void)octep_dp_flow_drain(sc, 0);\n', flow)
        make = function(flow, 'octep_dp_flow_make')
        asks = make.index('if (octep_station_gone(sc, &nh[d]) || (have_rev && octep_station_gone(sc, &nh[rd]))) {')
        self.assertGreater(asks, make.index('err = octep_nhop_bridged(sc, in_dif, re.mac, &nh[rd]);'))
        self.assertLess(asks, make.index('octep_nhop_get(sc, &nh[d], '))


if __name__ == '__main__':
    unittest.main()
