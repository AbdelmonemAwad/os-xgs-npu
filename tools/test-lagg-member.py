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
"""A front port that has its link and that the lagg it is in does not send by, away from any appliance:
npuep_lagg_look and npuep_nhop_port_sends in contrib/npuep/npunhop.c, npuflow_ports_down_sweep in
contrib/npuep/npuflow.c; octep_lagg_look and octep_nhop_port_sends in contrib/octep/octep_nhop.c,
octep_dp_port_down in contrib/octep/octep_dp.c.

A direction in hardware leaves by the port it was made with. A port that loses its link gives its connections
back to the host; a port that keeps it and is not sent by any more gave back nothing: one that the other end
took out of its LACP group, and in failover the second port once the first is back. Here if_lagg.c is a model
that answers SIOCGLAGGPORT for a member as the kernel's does (net/if_lagg.c lagg_port2req, net/ieee8023ad_lacp.c):
with LACP a member is active in the group in use, and distributing when it sends; in failover the one in use is
active; in the other protocols each with a link. Only LACP gives a member a port number.

The functions are cut out of the sources and compiled with stand-ins, every warning fatal. NPUNHOP_C, NPUFLOW_C,
OCTEP_NHOP_C and OCTEP_DP_C name another file to cut from - one with a part of it taken out, to see a case fail.

Regression tests for: #1645

    python3 tools/test-lagg-member.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUNHOP = os.environ.get('NPUNHOP_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npunhop.c')
NPUFLOW = os.environ.get('NPUFLOW_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npuflow.c')
OCTEPNHOP = os.environ.get('OCTEP_NHOP_C') or os.path.join(ROOT, 'contrib', 'octep', 'octep_nhop.c')
OCTEPDP = os.environ.get('OCTEP_DP_C') or os.path.join(ROOT, 'contrib', 'octep', 'octep_dp.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    if m is None:
        raise AssertionError('no %s in the source' % name)
    return m.group(0)


def line(text, pattern):
    m = re.search(pattern, text, re.M)
    if m is None:
        raise AssertionError('no %s in the source' % pattern)
    return m.group(0) + '\n'


# The kernel's part: an interface with the lagg it is in, and what the member's own ioctl answers.
COMMON = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

typedef unsigned int u_int;
typedef unsigned long u_long;
#define IFNAMSIZ 16
/* net/if_lagg.h */
#define LAGG_PORT_ACTIVE 0x4
#define LAGG_PORT_COLLECTING 0x8
#define LAGG_PORT_DISTRIBUTING 0x10
#define SIOCGLAGGPORT 140
struct lacp_opreq { uint16_t actor_portno; uint8_t actor_state; };
struct lagg_reqport {
	char rp_ifname[IFNAMSIZ], rp_portname[IFNAMSIZ];
	uint32_t rp_prio, rp_flags;
	union { struct lacp_opreq rpsc_lacp; } rp_psc;
#define rp_lacpreq rp_psc.rpsc_lacp
};

enum { NONE, LACP, FAILOVER, BALANCE };
struct ifnet { void *if_lagg; char name[IFNAMSIZ]; int proto; uint32_t flags; int link, error, asked; };
typedef struct ifnet *if_t;
#define PORTS 4
static struct ifnet ifs[PORTS];
static int held;	/* a lock of the driver's is held: if_lagg.c's may sleep */

static void fail(const char *what) { printf("FAIL %s\n", what); exit(1); }
static const char *if_name(if_t ifp) { return (ifp->name); }
static unsigned long strl_cpy(char *d, const char *s, unsigned long n) { snprintf(d, n, "%s", s); return (strlen(s)); }
#define strlcpy strl_cpy

static int
if_ioctl(if_t ifp, u_long cmd, void *data)
{
	struct lagg_reqport *rp = data;

	if (held != 0)
		fail("a lagg is asked with a lock held");
	if (cmd != SIOCGLAGGPORT || ifp->proto == NONE || strcmp(rp->rp_portname, ifp->name) != 0)
		fail("not a member, or the wrong question");
	ifp->asked++;
	if (ifp->error != 0)
		return (ifp->error);
	rp->rp_flags = ifp->flags;
	if (ifp->proto == LACP) {
		rp->rp_lacpreq.actor_portno = (uint16_t)(ifp - ifs + 1);
		rp->rp_lacpreq.actor_state = 0x3d;
	}
	return (0);
}
'''

# A table to connect by, and the words the cases are made of: each driver's part names its own fields.
MAIN = r'''
/* a connection with a direction out of port a and one out of port b, -1 none */
static void
connect_by(int a, int b)
{
	struct CONN *c = &conns[softc.NLIVE];
	int d, p[2] = { a, b }, k;

	c->used = 1;
	for (d = 0; d < 2; d++) {
		if (p[d] < 0)
			continue;
		for (k = 2; k < (int)softc.NHOP_HI && nhops[k].iface != IFACE(p[d]); k++)
			;
		if (k == (int)softc.NHOP_HI)
			softc.NHOP_HI++;
		nhops[k].used = 1;
		nhops[k].iface = IFACE(p[d]);
		nhops[k].refcnt++;
		SET_NHOP(c, d, k);
	}
	live[softc.NLIVE] = softc.NLIVE;
	softc.NLIVE++;
}

/* <port>:<proto>:<flags>:<link>:<error> ... then c<a>,<b> for connections, d<port> for a link that went, s for a sweep */
int
main(int argc, char **argv)
{
	int i, p, a, b;
	u_int idle;

	SETUP();
	for (p = 0; p < PORTS; p++) {
		snprintf(ifs[p].name, IFNAMSIZ, "port%d", p + 1);
		ifs[p].link = 1;
	}
	for (i = 1; i < argc; i++) {
		if (argv[i][0] == 'c') {
			if (sscanf(argv[i], "c%d,%d", &a, &b) != 2)
				return (2);
			connect_by(a, b);
		} else if (argv[i][0] == 'd') {
			p = atoi(argv[i] + 1);
			ifs[p].link = 0;
			LOST(p);
		} else if (argv[i][0] == 's') {
			idle = LOOK();
			locks = 0;
			SWEEP(idle);
			printf("idle %#x, live %u, counted %ju, sends", idle, softc.NLIVE, (uintmax_t)softc.COUNTED);
			for (p = 0; p < PORTS; p++)
				printf(" %d", SENDS(p));
			printf(", asked");
			for (p = 0; p < PORTS; p++)
				printf(" %d", ifs[p].asked);
			printf(", looked %d\n", locks);
		} else {
			if (sscanf(argv[i], "%d:", &p) != 1 || sscanf(strchr(argv[i], ':'), ":%d:%i:%d:%d", &ifs[p].proto,
				(int *)&ifs[p].flags, &ifs[p].link, &ifs[p].error) != 4)
				return (2);
			ifs[p].if_lagg = ifs[p].proto != NONE ? &ifs[p] : NULL;
		}
	}
	return (held);
}
'''

NPUEP = COMMON + r'''
struct port { const char *label; };
static struct port npuep_front_ports[PORTS] = { { "Port1" }, { "Port2" }, { "Port3" }, { "Port4" } };
static int npuep_nfront = PORTS;
static int npugiu_port_count(void) { return (PORTS); }
static void *npugiu_port_ifp(int p) { return (&ifs[p]); }
static int npugiu_port_link(int p) { return (ifs[p].link); }
static uint8_t npugiu_port_iface(int p) { return ((uint8_t)(p + 3)); }

/* the flow table as far as the sweep looks at it */
struct conn { int used, making; uint32_t nhop[2]; };
struct nhop { int used; uint8_t iface; uint32_t refcnt; };
struct npuflow_softc {
	void *dev; struct conn *conn; uint32_t *conn_live; uint32_t conn_nlive; struct nhop *nhop;
	uint32_t nhop_cap, nhop_hi; uint64_t port_down_out; volatile u_int ports_down;
};
static int locks;	/* how often the flow table was looked at in a sweep */
#define FLOW_LOCK(sc) do { (void)(sc); locks++; if (held++ != 0) fail("the flow lock taken twice"); } while (0)
#define FLOW_UNLOCK(sc) do { (void)(sc); held--; } while (0)
static void atomic_store_int(volatile u_int *p, u_int v) { *p = v; }
static u_int atomic_load_int(volatile u_int *p) { return (*p); }
static u_int atomic_readandclear_int(volatile u_int *p) { u_int v = *p; *p = 0; return (v); }
#define device_printf(dev, ...) do { (void)(dev); printf(__VA_ARGS__); } while (0)

/* the last live connection goes into the place this one frees, as the driver's does */
static void
npuflow_takeout(struct npuflow_softc *sc, int i)
{
	uint32_t k, d;

	if (held != 0)
		fail("a take-out with the flow lock held");
	for (k = 0; k < sc->conn_nlive && sc->conn_live[k] != (uint32_t)i; k++)
		;
	if (k == sc->conn_nlive)
		fail("a take-out of what is not live");
	sc->conn_live[k] = sc->conn_live[--sc->conn_nlive];
	sc->conn[i].used = 0;
	for (d = 0; d < 2; d++)
		if (sc->conn[i].nhop[d] != 0 && --sc->nhop[sc->conn[i].nhop[d]].refcnt == 0)
			sc->nhop[sc->conn[i].nhop[d]].used = 0;
	printf("out %d\n", i);
}

%(functions)s

static struct conn conns[8];
static uint32_t live[8];
static struct nhop nhops[8];
static struct npuflow_softc softc = { .conn = conns, .conn_live = live, .nhop = nhops, .nhop_cap = 8, .nhop_hi = 2 };
#define CONN conn
#define NLIVE conn_nlive
#define NHOP_HI nhop_hi
#define COUNTED port_down_out
#define IFACE(p) npugiu_port_iface(p)
#define SET_NHOP(c, d, k) ((c)->nhop[d] = (uint32_t)(k))
#define SETUP() do { } while (0)
#define LOST(p) (softc.ports_down |= 1u << (p))
#define LOOK() npuep_lagg_look()
#define SWEEP(idle) npuflow_ports_down_sweep(&softc, idle)
#define SENDS(p) npuep_nhop_port_sends(p)
''' + MAIN

OCTEP = COMMON + r'''
#include <errno.h>
#define OCTEP_DP_IF_MAX 32
#define OCTEP_DP_IF_PORT_AUTO 0xffffffffu
#define OCTEP_NHOP_MAX 8
#define OCTEP_MF_PROGRAMMED 1
struct mtx { int unused; };
struct octep_mf { uint32_t nhop; int state; };
struct octep_conn { int used, doomed; struct octep_mf mf[2]; };
struct octep_nhop_ent { int used; uint32_t iface, refcnt; };
struct octep_dp_if { void *ifp; uint32_t lif_iface; int link; };
struct octep_softc {
	struct mtx mtx; uint32_t dp_nif; struct octep_dp_if dp_if[OCTEP_DP_IF_MAX];
	struct octep_conn *dp_conn; uint32_t *dp_conn_live; uint32_t dp_conn_nlive;
	struct octep_nhop_ent dp_nhop[OCTEP_NHOP_MAX]; uint32_t dp_nhop_hi;
	volatile uint32_t dp_lagg_idle; uint64_t dp_flow_port_down;
};
static int locks;
#define mtx_lock(m) do { (void)(m); locks++; if (held++ != 0) fail("the softc lock taken twice"); } while (0)
#define mtx_unlock(m) do { (void)(m); held--; } while (0)
static void atomic_store_32(volatile uint32_t *p, uint32_t v) { *p = v; }
static uint32_t atomic_load_32(volatile uint32_t *p) { return (*p); }
static const char *label(if_t ifp) { static char t[16]; snprintf(t, sizeof(t), "Port%d", (int)(ifp - ifs + 1)); return (t); }
#define if_printf(ifp, ...) do { printf("%s ", label((if_t)(ifp))); printf(__VA_ARGS__); } while (0)
static void octep_dp_handback_run(struct octep_softc *sc) { (void)sc; if (held != 0) fail("a hand-back with the lock held"); }

/* the last live connection goes into the place this one frees, as the driver's does */
static int
octep_conn_takeout(struct octep_softc *sc, struct octep_conn *c, int count)
{
	uint32_t i = (uint32_t)(c - sc->dp_conn), k, d;

	(void)count;
	if (held != 1)
		fail("a take-out without the softc lock");
	for (k = 0; k < sc->dp_conn_nlive && sc->dp_conn_live[k] != i; k++)
		;
	if (k == sc->dp_conn_nlive)
		fail("a take-out of what is not live");
	sc->dp_conn_live[k] = sc->dp_conn_live[--sc->dp_conn_nlive];
	c->used = 0;
	for (d = 0; d < 2; d++)
		if (c->mf[d].nhop != 0 && --sc->dp_nhop[c->mf[d].nhop].refcnt == 0)
			sc->dp_nhop[c->mf[d].nhop].used = 0;
	printf("out %u\n", i);
	return (0);
}

%(functions)s

static struct octep_conn conns[8];
static uint32_t live[8];
static struct octep_softc softc = { .dp_conn = conns, .dp_conn_live = live, .dp_nif = PORTS, .dp_nhop_hi = 2 };
#define nhops softc.dp_nhop

/* what octep_dp_link_poll does of this once a tick, and octep_dp_link_change for a link that went */
static void
sweep(uint32_t idle, const char *why)
{
	uint32_t j;

	if (idle != 0)
		idle &= octep_dp_link_carriers(&softc);
	for (j = 0; idle != 0 && j < softc.dp_nif; j++)
		if (((idle >> j) & 1) != 0)
			octep_dp_port_down(&softc, &softc.dp_if[j], why);
}

static uint32_t lost;
static void
setup(void)
{
	int p;

	for (p = 0; p < PORTS; p++) {
		softc.dp_if[p].ifp = &ifs[p];
		softc.dp_if[p].lif_iface = (uint32_t)p + 3;
	}
}

static u_int
look(void)
{
	int p;

	for (p = 0; p < PORTS; p++)
		softc.dp_if[p].link = ifs[p].link;
	return (octep_lagg_look(&softc));
}
#define CONN octep_conn
#define NLIVE dp_conn_nlive
#define NHOP_HI dp_nhop_hi
#define COUNTED dp_flow_port_down
#define IFACE(p) ((uint32_t)(p) + 3)
#define SET_NHOP(c, d, k) ((c)->mf[d].nhop = (uint32_t)(k), (c)->mf[d].state = OCTEP_MF_PROGRAMMED)
#define SETUP() setup()
#define LOST(p) (lost |= 1u << (p))
#define LOOK() look()
#define SWEEP(idle) do { sweep(lost, "lost its link"); lost = 0; sweep(idle, "is not sent by in its lagg"); } while (0)
#define SENDS(p) octep_nhop_port_sends(&softc, p)
''' + MAIN

LACP, FAILOVER, BALANCE = 1, 2, 3
ACTIVE, COLLECTING, DISTRIBUTING = 0x4, 0x8, 0x10
IN_USE = ACTIVE | COLLECTING | DISTRIBUTING


def member(port, proto, flags, link=1, error=0):
    return '%d:%d:%d:%d:%d' % (port, proto, flags, link, error)


class AFrontPortInALagg:
    """The cases, for each driver."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='laggmember')
        src, cls.exe = os.path.join(cls.tmp, 't.c'), os.path.join(cls.tmp, 't')
        with open(src, 'w', encoding='utf-8', newline='\n') as f:
            f.write(cls.source())
        done = subprocess.run([CC, '-std=gnu99', '-Wall', '-Wextra', '-Werror', '-o', cls.exe, src],
                              capture_output=True, text=True)
        if done.returncode != 0:
            raise AssertionError('did not compile with every warning fatal:\n' + done.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_it(self, *words):
        done = subprocess.run([self.exe, *words], capture_output=True, text=True, timeout=10)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def test_with_both_ports_in_use_nothing_comes_out(self):
        out = self.run_it(member(0, LACP, IN_USE), member(1, LACP, IN_USE), 'c0,2', 'c1,2', 's')
        self.assertEqual(out, 'idle 0, live 2, counted 0, sends 1 1 1 1, asked 1 1 0 0, looked 0\n')

    def test_a_port_the_other_end_took_out_of_its_group_gives_its_connections_back(self):
        out = self.run_it(member(0, LACP, IN_USE), member(1, LACP, ACTIVE | COLLECTING), 'c0,2', 'c1,2', 'c2,1', 'c2,0', 's')
        self.assertIn('out 1\n', out)
        self.assertIn('out 2\n', out)
        self.assertIn('Port2 is not sent by in its lagg: 2 connection(s)', out)
        self.assertIn('idle 0x2, live 2, counted 2, sends 1 0 1 1', out)

    def test_so_does_a_port_of_a_group_that_is_not_the_one_in_use(self):
        out = self.run_it(member(0, LACP, IN_USE), member(1, LACP, COLLECTING | DISTRIBUTING), 'c1,2', 's')
        self.assertIn('idle 0x2, live 0, counted 1', out)

    def test_in_failover_the_second_port_gives_them_back_once_the_first_is_back(self):
        out = self.run_it(member(0, FAILOVER, 0, link=0), member(1, FAILOVER, ACTIVE), 'c1,2', 's',
                          member(0, FAILOVER, ACTIVE), member(1, FAILOVER, 0), 's')
        self.assertIn('idle 0, live 1, counted 0, sends 0 1 1 1', out)
        self.assertIn('idle 0x2, live 0, counted 1, sends 1 0 1 1', out)

    def test_the_second_port_of_a_failover_at_rest_costs_one_look_a_sweep(self):
        out = self.run_it(member(0, FAILOVER, ACTIVE), member(1, FAILOVER, 0), 'c0,2', 'c2,0', 'c0,3', 's')
        self.assertIn('idle 0x2, live 3, counted 0, sends 1 0 1 1, asked 1 1 0 0, looked 1\n', out)

    def test_in_the_other_protocols_every_port_with_a_link_is_sent_by(self):
        out = self.run_it(member(0, BALANCE, ACTIVE), member(1, BALANCE, ACTIVE), 'c0,1', 's')
        self.assertIn('idle 0, live 1, counted 0, sends 1 1 1 1', out)

    def test_a_port_that_sends_again_is_taken_again(self):
        out = self.run_it(member(1, LACP, ACTIVE), 's', member(1, LACP, IN_USE), 's')
        self.assertIn('sends 1 0 1 1', out)
        self.assertIn('idle 0, live 0, counted 0, sends 1 1 1 1', out)

    def test_a_port_in_no_lagg_is_not_asked_and_one_without_a_link_is_the_link_s_matter(self):
        out = self.run_it(member(1, LACP, 0, link=0), 'c0,2', 's')
        self.assertEqual(out, 'idle 0, live 1, counted 0, sends 1 0 1 1, asked 0 0 0 0, looked 0\n')

    def test_a_question_that_is_refused_takes_nothing_out(self):
        out = self.run_it(member(1, LACP, 0, error=22), 'c1,2', 's')
        self.assertIn('idle 0, live 1, counted 0, sends 1 1 1 1, asked 0 1 0 0', out)

    def test_a_dead_link_takes_out_as_before(self):
        out = self.run_it('c1,2', 'c0,2', 'd1', 's')
        self.assertIn('out 0\nPort2 lost its link: 1 connection(s)', out)
        self.assertIn('idle 0, live 1, counted 1', out)


@unittest.skipIf(CC is None, 'no C compiler')
class OnAnXGS87To138(AFrontPortInALagg, unittest.TestCase):

    @staticmethod
    def source():
        nhop, flow = read(NPUNHOP), read(NPUFLOW)
        return NPUEP.replace('%(functions)s', '\n'.join((
            line(nhop, r'^static volatile u_int npuep_lagg_idle;$'), function(nhop, 'npuep_lagg_look'),
            function(nhop, 'npuep_nhop_port_sends'), function(flow, 'npuflow_nhop_leaves'),
            function(flow, 'npuflow_ports_down_sweep'))))


@unittest.skipIf(CC is None, 'no C compiler')
class OnAnXGS2100To3300(AFrontPortInALagg, unittest.TestCase):

    @staticmethod
    def source():
        nhop, dp = read(OCTEPNHOP), read(OCTEPDP)
        return OCTEP.replace('%(functions)s', '\n'.join((
            function(nhop, 'octep_lagg_look'), function(nhop, 'octep_nhop_port_sends'),
            function(dp, 'octep_dp_link_carriers'), function(dp, 'octep_dp_port_down'))))


if __name__ == '__main__':
    unittest.main()
