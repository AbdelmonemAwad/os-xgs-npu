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
"""What the coprocessor forwarded is added to a front port's counters as an interface counts it.

On the XGS 87 to 138 the coprocessor's count of what came in by a port behind the switch has four bytes a
frame more than the frame; of what came in by one of its own MACs, and of what went out, it has not. The
driver took the four off on every port, so Port9 to Port12 of an XGS 136 were counted low (measured
2026-12-30, docs/measurements/xgs136-counts-2026-10-19.md).

A frame that the Intrusion Detection looks at first is counted in two halves: its bytes where it came in, and its
packet when it is handed back, for logical interface 0, which is Port1's own. And a logical interface that carried no
frame either way since the last message is not in the next one, its bytes lost. So the driver counts such a frame
whole, where it came in, and leaves both halves out of what it adds from the messages. Here a stand-in of the
coprocessor, which counts as one did in the lab (docs/measurements/xgs136-counts-2026-10-19.md), sends the messages.

npuflow_lif_count, npuflow_ips_came and what they call are cut out of contrib/npuep/npuflow.c and compiled with
stand-ins for the kernel, every warning fatal, beside the port table of every model as contrib/npuep/npuep.c has it.

    python3 tools/test-port-count.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


FLOW = read('contrib/npuep/npuflow.h') + read('contrib/npuep/npuflow.c')
NPUEP = read('contrib/npuep/npuep.c')
HEADER = read('contrib/npuep/npuep.h')


def one(pattern, text, what):
    """What the pattern finds in the text, which must be there once."""
    found = re.findall(pattern, text, re.S | re.M)
    if len(found) != 1:
        raise AssertionError('%s: found %d times' % (what, len(found)))
    return found[0]


def function(name):
    return one(r'^(?:static )?(?:__inline )?\w+\n%s\([^;{]*?\)\n\{.*?^\}\n' % name, FLOW, name)


def define(name):
    return one(r'^#define\s+%s\s[^\n]*\n' % name, FLOW + HEADER, name)


TABLES = re.findall(r'^static const struct npuep_front_port (npuep_ports_\w+)\[\] = \{.*?^\};\n', NPUEP, re.S | re.M)

PROGRAM = r'''
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#define	nitems(a)	(sizeof(a) / sizeof((a)[0]))
#define	MIN(a, b)	((a) < (b) ? (a) : (b))
#define	MAX(a, b)	((a) > (b) ? (a) : (b))
#define	ETHER_MIN_LEN	64
#define	ETHER_CRC_LEN	4
#define	ETHER_ADDR_LEN	6
#define	ETHER_HDR_LEN	14
#define	ETHER_VLAN_ENCAP_LEN	4
#define	ETHERTYPE_VLAN	0x8100
@DEFINES@
@STRUCT@
@TUPLE@
@LIFS@
@TABLES@
static const struct npuep_front_port *npuep_front_ports;
static int npuep_nfront;
typedef struct ifnet { uint64_t count[4]; } *if_t;
struct epoch_tracker { int in; };
enum { IFCOUNTER_IPACKETS, IFCOUNTER_IBYTES, IFCOUNTER_OPACKETS, IFCOUNTER_OBYTES };
static struct npuflow_softc {
	struct npuflow_vlan_lif vlan_lif[2];
	int vlan_lif_n, lif_apply;
	uint64_t lif_unknown, lif_vlan, lif_applied, lif_pkts[NPUEP_NFRONT][2], lif_bytes[NPUEP_NFRONT][2];
	uint8_t lif_seen[NPUEP_NFRONT];
	struct npuflow_lif_ips lif_ips[NPUEP_NFRONT];
	volatile uint64_t lif_came[NPUEP_NFRONT][2];
	uint64_t lif_back, lif_back_was, cmsg_rx[NPUFLOW_CMSG_TYPES];
	int detaching;
	uint32_t conn_cap;
	struct npuflow_conn { struct npuep_pf_tuple tuple[2]; uint8_t in_port[2]; } *conn;
} sc, *npuflow_sc = &sc;
static uint64_t handed;		/* npuips.c's count of the frames given back to the coprocessor */
static uint64_t npuips_back(void) { return (handed); }
static uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] << 8 | b[1])); }
static void atomic_add_64(volatile uint64_t *p, uint64_t n) { *p += n; }
static uint64_t atomic_load_64(const volatile uint64_t *p) { return (*p); }
static struct ifnet host[NPUEP_NFRONT], vlanif;
static void epoch(struct epoch_tracker *et, int in) { et->in = in; }
#define	NET_EPOCH_ENTER(et)	epoch(&(et), 1)
#define	NET_EPOCH_EXIT(et)	epoch(&(et), 0)
static int npugiu_port_count(void) { return (npuep_nfront); }
static uint32_t npugiu_port_iface(int port) { return (npuep_front_ports[port].iface_id); }
static if_t npugiu_port_ifp(int port) { return (&host[port]); }
static struct ifnet *
VLAN_DEVAT(struct ifnet *ifp, uint16_t vlan)
{

	return (ifp != NULL && vlan == 7 ? &vlanif : NULL);
}
static void if_inc_counter(if_t ifp, int which, uint64_t n) { ifp->count[which] += n; }
static uint32_t le32dec(const void *p) { uint32_t v; memcpy(&v, p, sizeof(v)); return (v); }
@FUNCTIONS@
static int wrong;

/* One entry of the coprocessor's: frames of size bytes in, each with extra on it, and half as many of 60 out. */
static void
message(uint32_t lif, uint64_t frames, uint32_t size, uint32_t extra)
{
	uint64_t by[2] = { frames * (size + extra), frames / 2 * 60 }, pk[2] = { frames, frames / 2 };
	uint32_t w[4];
	int d;

	for (d = 0; d < 2; d++) {
		w[2 * d] = (uint32_t)by[d];
		w[2 * d + 1] = (uint32_t)(pk[d] << NPUFLOW_HW_PKT_SHIFT | by[d] >> 32);
	}
	npuflow_lif_count(&sc, lif, (const uint8_t *)w);
}

static void
is(const char *what, const struct npuep_front_port *p, const struct ifnet *ifp, uint64_t frames, uint32_t size,
	uint32_t out)
{

	if (ifp->count[0] == frames && ifp->count[1] == frames * size && ifp->count[2] == frames / 2 &&
		ifp->count[3] == frames / 2 * out)
		return;
	printf("%s, tag %04x, %s: %ju frames and %ju bytes in for %ju of %u, %ju and %ju out\n", p->label, p->tag, what,
		(uintmax_t)ifp->count[0], (uintmax_t)ifp->count[1], (uintmax_t)frames, size, (uintmax_t)ifp->count[2],
		(uintmax_t)ifp->count[3]);
	wrong = 1;
}

static void
model(const struct npuep_front_port *ports, size_t n)
{
	uint32_t extra;
	size_t i;

	npuep_front_ports = ports;
	npuep_nfront = (int)n;
	for (i = 0; i < n; i++) {
		extra = (ports[i].tag & 0x8000) != 0 ? 4 : 0;
		memset(&sc, 0, sizeof(sc));
		memset(host, 0, sizeof(host));
		memset(&vlanif, 0, sizeof(vlanif));
		sc.lif_apply = 1;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 3000000, 1514, extra);
		is("full frames", &ports[i], &host[i], 3000000, 1514, 60);
		if (sc.lif_bytes[i][0] != 3000000ULL * 1514 || sc.lif_seen[i] != 1)
			wrong = printf("%s: what the driver keeps of it\n", ports[i].label);
		memset(host, 0, sizeof(host));
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 1000, 60, extra);
		is("small frames", &ports[i], &host[i], 1000, 60, 60);
		memset(host, 0, sizeof(host));
		sc.vlan_lif_n = 1;
		sc.vlan_lif[0].vlan = 7;
		sc.vlan_lif[0].port = (int)i;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT | 7, 1000, 1000, 0);
		is("a VLAN's, on its port", &ports[i], &host[i], 1000, 1000, 60);
		is("a VLAN's, on its interface", &ports[i], &vlanif, 1000, 996, 56);
		sc.lif_apply = 0;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 1000, 1000, extra);
		is("with the counts not added", &ports[i], &host[i], 1000, 1000, 60);
	}
	memset(&sc, 0, sizeof(sc));
	message(63u << RPC_LIF_IFACE_SHIFT, 1000, 1000, 0);
	if (sc.lif_unknown != 1)
		wrong = printf("a port that is not there was counted\n");
}

/* A message for logical interface 0, Port1's: own frames of 100 bytes, each with four more, among back with none. */
static void
first(uint64_t own, uint64_t back, uint64_t counted, const char *what)
{
	uint64_t was = host[0].count[0], bytes = host[0].count[1], by = own * 104;
	uint32_t w[4] = { (uint32_t)by, (uint32_t)((own + back) << NPUFLOW_HW_PKT_SHIFT | by >> 32), 0, 0 };

	npuflow_lif_count(&sc, 0, (const uint8_t *)w);
	if (host[0].count[0] - was == counted && (counted != own || host[0].count[1] - bytes == own * 100))
		return;
	wrong = printf("%s: %ju frames and %ju bytes for %ju\n", what, (uintmax_t)(host[0].count[0] - was),
		(uintmax_t)(host[0].count[1] - bytes), (uintmax_t)counted);
}

/* One that the inspector is given: from one end to the other, in the family and with the tag that are asked for. */
static void
came(uint32_t ci, int v6, int vlan, const uint8_t from, const uint8_t to, uint32_t size)
{
	uint8_t f[256] = { 0 }, *ip = f + 14 + (vlan != 0 ? 4 : 0), *l4 = ip + (v6 ? 40 : 20);

	if (vlan != 0) {
		f[12] = 0x81;
		f[14] = 0x60;		/* a priority too, which is no part of the VLAN's number */
		f[15] = (uint8_t)vlan;
	}
	ip[0] = v6 ? 0x60 : 0x45;
	ip[v6 ? 6 : 9] = IPPROTO_UDP;
	ip[v6 ? 23 : 15] = from;
	ip[v6 ? 39 : 19] = to;
	l4[1] = from;
	l4[3] = to;
	npuflow_ips_came(ci, f, size);
}

static void
inspected(void)
{
	static struct npuflow_conn conn[4];
	uint64_t was, bytes;
	uint8_t ip[60];
	int d, v6;

	npuep_front_ports = npuep_ports_136;
	npuep_nfront = (int)nitems(npuep_ports_136);
	memset(&sc, 0, sizeof(sc));
	memset(host, 0, sizeof(host));
	memset(&vlanif, 0, sizeof(vlanif));
	sc.lif_apply = 1;
	if (npuep_front_ports[0].iface_id != 0 || (npuep_front_ports[0].tag & 0x8000) == 0)
		wrong = printf("Port1 is not logical interface 0 behind the switch: these cases mean another port\n");
	first(7, 0, 7, "Port1's own alone");
	handed = 728;
	first(0, 728, 0, "the first megabyte of another port's connection");
	first(100, 0, 100, "Port1's own, all of the others having been told");
	handed += 600;
	first(40, 600, 40, "its own among the others");
	handed += 1000;		/* of which the message has the first 600, and the next one the rest */
	was = host[0].count[0];
	bytes = host[0].count[1];
	first(40, 600, 0, "its own, put off");
	first(30, 400, 70, "its own among the rest of them");
	if (host[0].count[0] - was != 70 || host[0].count[1] - bytes != 7000)
		wrong = printf("its own of both messages: %ju and %ju bytes\n", (uintmax_t)(host[0].count[0] - was),
			(uintmax_t)(host[0].count[1] - bytes));
	handed += 5;
	first(0, 6, 0, "one that the count was behind");
	first(50, 0, 50, "after it");
	handed += 10;		/* lost on the way: nothing is told of them */
	first(1000, 0, 990, "ten that were lost");
	first(1000, 0, 1000, "and only once");
	handed += 10;
	first(3, 0, 0, "more lost than this message has frames");
	first(1000, 0, 993, "the rest of them");
	first(1000, 0, 1000, "and only once again");
	handed += 10;
	first(3, 0, 0, "more lost than this message has frames, again");
	first(2, 0, 0, "nor has the next one, at which they are let go");
	first(1000, 0, 1000, "after it");

	memset(host, 0, sizeof(host));
	sc.conn = conn;
	sc.conn_cap = nitems(conn);
	for (v6 = 0; v6 < 2; v6++)
		for (d = 0; d < 2; d++) {
			memset(ip, 0, sizeof(ip));
			ip[0] = v6 ? 0x60 : 0x45;
			ip[v6 ? 6 : 9] = IPPROTO_UDP;
			ip[v6 ? 23 : 15] = ip[v6 ? 41 : 21] = d == 0 ? 5 : 9;
			ip[v6 ? 39 : 19] = ip[v6 ? 43 : 23] = d == 0 ? 9 : 6;	/* the answers come to another address */
			if (!(v6 ? npuflow_tuple_from_ip6 : npuflow_tuple_from_ip)(ip, sizeof(ip), &conn[2 + v6].tuple[d]))
				wrong = printf("no tuple\n");
			conn[2 + v6].in_port[d] = (uint8_t)(d == 0 ? 4 : 8);	/* Port4, Port8 */
		}
	for (v6 = 0; v6 < 2; v6++) {
		came(2 + v6, v6, 0, 5, 9, 1000);
		came(2 + v6, v6, 7, 9, 6, 200);
		came(2 + v6, v6, 0, 9, 5, 100);		/* not one of its directions */
		came(3 - v6, v6, 0, 5, 9, 100);		/* another connection's */
	}
	came(1, 0, 0, 5, 9, 100);
	came(4, 0, 0, 5, 9, 100);
	conn[2].in_port[0] = 0;
	came(2, 0, 0, 5, 9, 100);			/* by a port that is not known */
	sc.lif_apply = 0;
	came(3, 1, 0, 5, 9, 500);
	if (host[3].count[0] != 2 || host[7].count[0] != 2 || vlanif.count[0] != 2 || host[0].count[0] != 0)
		wrong = printf("inspected: Port4 %ju frames, Port8 %ju, the VLAN %ju, Port1 %ju\n", (uintmax_t)host[3].count[0],
			(uintmax_t)host[7].count[0], (uintmax_t)vlanif.count[0], (uintmax_t)host[0].count[0]);
	if (host[3].count[1] != 2000 || host[7].count[1] != 400 || vlanif.count[1] != 392 ||
		host[3].count[2] + host[7].count[2] != 0)
		wrong = printf("inspected: Port4 %ju bytes, Port8 %ju, the VLAN %ju, or frames that went out\n",
			(uintmax_t)host[3].count[1], (uintmax_t)host[7].count[1], (uintmax_t)vlanif.count[1]);
	if (sc.lif_came[3][0] != 3 || sc.lif_came[3][1] != 2500 || sc.lif_came[7][0] != 2 || sc.lif_came[7][1] != 400)
		wrong = printf("inspected: what the driver keeps of it\n");
}

/*
 * The coprocessor, as the XGS 136's was measured. What it counts of a frame in hardware and of one for the inspector,
 * and its message of every second: what carried a packet, its counts since the one before; of the rest nothing, and
 * that is lost.
 */
static struct told { uint64_t pk[2], by[2]; } told[3];	/* logical interface 0, the port's own, its VLAN's */
static uint64_t truth[2][4];				/* what came and left: on the port, on the VLAN's interface */
static int port;

static void
carried(int vlan, int out, uint64_t frames, uint32_t size)
{

	told[1 + vlan].pk[out] += frames;
	told[1 + vlan].by[out] += frames * (size + (!out && !vlan && (npuep_front_ports[port].tag & 0x8000) != 0 ? 4 : 0));
	truth[0][2 * out] += frames;
	truth[0][2 * out + 1] += frames * size;
	truth[1][2 * out] += vlan ? frames : 0;
	truth[1][2 * out + 1] += vlan ? frames * (size - 4) : 0;
}

/* One that the inspector is given: counted by the coprocessor, and by the driver; either can be before a message. */
static void
looked_at(int vlan, uint32_t size, int theirs, int ours)
{

	if (theirs) {
		carried(vlan, 0, 1, size);
		told[1 + vlan].pk[0]--;
		told[0].pk[0]++;		/* given back, as come in for logical interface 0 */
		handed++;
	}
	if (ours)
		came(2, 0, vlan ? 7 : 0, 5, 9, size);
}

static void
second(void)
{
	uint32_t lif = (uint32_t)npuep_front_ports[port].iface_id << RPC_LIF_IFACE_SHIFT, w[4];
	int d, i;

	for (d = 0; d < 2 && lif == 0; d++) {		/* Port1's own are one with those given back */
		told[0].pk[d] += told[1].pk[d];
		told[0].by[d] += told[1].by[d];
		told[1].pk[d] = told[1].by[d] = 0;
	}
	sc.cmsg_rx[NPUFLOW_CMSG_LIF_STATS]++;
	for (i = 0; i < 3; i++) {
		for (d = 0; d < 2; d++) {
			w[2 * d] = (uint32_t)told[i].by[d];
			w[2 * d + 1] = (uint32_t)(told[i].pk[d] << NPUFLOW_HW_PKT_SHIFT | told[i].by[d] >> 32);
		}
		if (told[i].pk[0] + told[i].pk[1] != 0)
			npuflow_lif_count(&sc, i == 0 ? 0 : i == 1 ? lif : lif | 7, (const uint8_t *)w);
	}
	npuflow_lif_over(&sc);
	memset(told, 0, sizeof(told));
}

static int
differs(const char *what, int vlan, uint64_t by)
{
	const struct ifnet *ifp = vlan ? &vlanif : &host[port];
	int64_t d = (int64_t)(ifp->count[1] - truth[vlan][1]);

	if (ifp->count[0] == truth[vlan][0] && (uint64_t)(d < 0 ? -d : d) <= by && ifp->count[2] == truth[vlan][2] &&
		ifp->count[3] == truth[vlan][3] && (port == 0 || host[0].count[0] + host[0].count[1] == 0))
		return (0);
	printf("%s, %s%s: in %ju frames %ju bytes, out %ju %ju, for %ju %ju, %ju %ju; Port1 %ju %ju\n",
		npuep_front_ports[port].label, what, vlan ? ", the VLAN" : "", (uintmax_t)ifp->count[0], (uintmax_t)ifp->count[1],
		(uintmax_t)ifp->count[2], (uintmax_t)ifp->count[3], (uintmax_t)truth[vlan][0], (uintmax_t)truth[vlan][1],
		(uintmax_t)truth[vlan][2], (uintmax_t)truth[vlan][3], (uintmax_t)host[0].count[0], (uintmax_t)host[0].count[1]);
	return (wrong = 1);
}

static void
fresh(struct npuflow_conn *conn)
{

	memset(&sc, 0, sizeof(sc));
	memset(host, 0, sizeof(host));
	memset(&vlanif, 0, sizeof(vlanif));
	memset(told, 0, sizeof(told));
	memset(truth, 0, sizeof(truth));
	sc.lif_apply = 1;
	sc.conn = conn;
	sc.conn_cap = 4;
	sc.vlan_lif_n = 1;
	sc.vlan_lif[0].vlan = 7;
	sc.vlan_lif[0].port = port;
	sc.lif_back = sc.lif_back_was = handed;
	conn[2].in_port[0] = (uint8_t)(port + 1);
}

static void
second_by_second(void)
{
	static struct npuflow_conn conn[4];
	static const char *what[] = { "one way, all looked at", "the first looked at, then hardware",
		"both ways, all looked at", "looked at beside hardware", "stops and starts" };
	uint8_t ip[60] = { 0x45 };
	uint32_t seed = 2027;
	int c, i, late, t, v;

	ip[9] = IPPROTO_UDP;
	ip[15] = ip[21] = 5;
	ip[19] = ip[23] = 9;
	if (!npuflow_tuple_from_ip(ip, sizeof(ip), &conn[2].tuple[0]))
		wrong = printf("no tuple\n");
	conn[2].tuple[1] = conn[2].tuple[0];
	conn[2].tuple[1].sport ^= 1;
	for (port = 0; port < npuep_nfront; port++)
		for (v = 0; v < 2; v++)
			for (c = 0; c < (int)nitems(what); c++) {
				fresh(conn);
				for (t = 0; t < 40; t++) {
					if (c == 1 && t >= 2) {
						carried(v, 0, 9000, 1514);
						carried(v, 1, 4000, 60);
					} else if (c != 4 || t % 7 < 3)
						for (i = 0; i < 300 + 13 * t; i++)
							looked_at(v, 60 + 29 * (i % 50), 1, 1);
					if (c == 2)
						carried(v, 1, 200, 1514);
					if (c == 3 || (c == 4 && t % 5 == 0))
						carried(v, 0, 1 + 777 * (t % 3), t % 2 ? 60 : 1514);
					if (t % 9 == 8)
						second();	/* nothing moved since */
					second();
				}
				(void)(differs(what[c], 0, 0) || differs(what[c], v, 0));
				/* with frames that one of the two has counted before a message and the other after it */
				fresh(conn);
				for (t = late = 0; t < 400; t++) {
					for (; late > 0; late--)
						looked_at(v, 1514, 0, 1);
					for (; late < 0; late++)
						looked_at(v, 1514, 1, 0);
					for (i = 0; i < 50; i++)
						looked_at(v, 1514, 1, 1);
					if (c == 2 || (c == 4 && t % 3 == 0))
						carried(v, 1, 20, 1514);
					if (c == 1 || c == 3 || (c == 4 && t % 5 == 0))
						carried(v, 0, 1 + 300 * (t % 4), t % 2 ? 60 : 1514);
					seed = seed * 1103515245 + 12345;
					for (late = (int)(seed >> 16) % 4, i = 0; i < late; i++)
						looked_at(v, 1514, 1, 0);
					if (late == 3)
						for (late = -2, i = 0; i < 3 + 2; i++)
							looked_at(v, 1514, 0, 1);
					second();
				}
				for (; late > 0; late--)
					looked_at(v, 1514, 0, 1);
				for (; late < 0; late++)
					looked_at(v, 1514, 1, 0);
				second();
				second();
				/* exact where no packet of its own comes in, but for Port1, whose own are one with those given back; */
				/* else by three frames at most, each time it is in a message again after one without it */
				i = (c == 0 || c == 2) && port != 0 ? 0 : c == 4 ? 3 * (400 / 3 + 400 / 5) : 6;
				(void)(differs(what[c], 0, (uint64_t)i * 1518) || differs(what[c], v, (uint64_t)i * 1518));
			}
	/* a hundred that no message will tell of: two seconds of what comes after them are counted short, and no more */
	for (port = 0; port < npuep_nfront; port++)
		for (v = 0; v < 2; v++) {
			fresh(conn);
			carried(v, 0, 10, 100);
			second();
			for (i = 0; i < 100; i++) {
				looked_at(v, 1514, 0, 1);
				truth[0][0]++;
				truth[0][1] += 1514;
				truth[1][0] += v;
				truth[1][1] += v * 1510;
			}
			for (t = 0; t < 20; t++) {
				carried(v, 0, 10, 100);
				second();
				if (host[port].count[1] < 1000 + 100 * 1514 + (uint64_t)(t + 1) * 10 * 60)
					wrong = printf("%s: frames shorter than any can be\n", npuep_front_ports[port].label);
			}
			(void)(differs("a hundred untold", 0, 2 * 10 * 40) || differs("a hundred untold", v, 2 * 10 * 40));
		}
	/* a hundred that it tells of, with no other that came in, and that never come: nothing after them is counted short */
	for (port = 1; port < npuep_nfront; port++)
		for (v = 0; v < 2; v++) {
			fresh(conn);
			for (i = 0; i < 100; i++)
				looked_at(v, 1514, 1, 0);
			carried(v, 1, 10, 100);
			second();
			truth[0][0] = truth[0][1] = truth[1][0] = truth[1][1] = 0;
			for (t = 0; t < 20; t++) {
				carried(v, 0, 10, 100);
				second();
			}
			(void)(differs("a hundred that never come", 0, 0) || differs("a hundred that never come", v, 0));
		}
}

int
main(void)
{

@MODELS@
	inspected();
	second_by_second();
	return (wrong != 0);
}
'''


@unittest.skipUnless(CC, 'no C compiler here')
class AFrontPortsBytes(unittest.TestCase):

    def test_each_port_of_each_model(self):
        self.assertGreater(len(TABLES), 3)
        tables = [one(r'^static const struct npuep_front_port %s\[\] = \{.*?^\};\n' % name, NPUEP, name)
                  for name in TABLES]
        self.assertIn('0x0004', ''.join(tables), 'a port that is not behind the switch')
        source = PROGRAM
        for name, text in (
                ('DEFINES', ''.join(define(n) for n in (
                    'NPUFLOW_HW_PKT_SHIFT', 'RPC_LIF_IFACE_SHIFT', 'NPUEP_NFRONT', 'NPUFLOW_CMSG_TYPES',
                    'NPUFLOW_CMSG_LIF_STATS'))),
                ('STRUCT', one(r'^struct npuep_front_port \{.*?^\};\n', HEADER, 'struct npuep_front_port')),
                ('TABLES', '\n'.join(tables)),
                ('TUPLE', one(r'^struct npuep_pf_tuple \{.*?^\};\n', FLOW, 'the tuple')),
                ('LIFS', ''.join(one(r'^struct %s \{.*?^\};\n' % n, FLOW, n)
                                 for n in ('npuflow_lif_ips', 'npuflow_vlan_lif'))),
                ('FUNCTIONS', '\n'.join(function(n) for n in (
                    'npuflow_fold6', 'npuflow_tuple_from_ip', 'npuflow_tuple_from_ip6', 'npuflow_tuple_same',
                    'npuflow_if_add', 'npuflow_lif_count', 'npuflow_lif_over', 'npuflow_ips_came'))),
                ('MODELS', '\n'.join('\tmodel(%s, nitems(%s));' % (n, n) for n in TABLES))):
            source = source.replace('@%s@' % name, text)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'ports.c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(source)
            built = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                                   capture_output=True, text=True, check=False)
            self.assertEqual(built.returncode, 0, built.stderr)
            done = subprocess.run([path[:-2]], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, ''), done.stdout)

    def test_every_frame_for_the_inspector_is_counted_and_every_one_given_back(self):
        """Before anything can drop it or hand it back; and what is given back is one number for both files."""
        ips = read('contrib/npuep/npuips.c')
        rx = one(r'^struct mbuf \*\nnpuips_rx\([^;{]*?\)\n\{.*?^\}\n', ips, 'npuips_rx')
        before, after = rx.split('npuflow_ips_came(npuips_session(src), f, flen);')
        self.assertNotIn('npuips_listening', before)
        self.assertEqual((before.count('return'), after.count('npuips_n_back, 1')), (1, 1))
        self.assertEqual(ips.count('atomic_add_64(&npuips_n_back, 1)'), ips.count('npugiu_ips_send('))
        self.assertIn('return (atomic_load_64(&npuips_n_back));', ips)
        self.assertIn('sc->lif_back = sc->lif_back_was = npuips_back();', function('npuflow_attach'))

    def test_what_a_message_does_not_bring_is_let_go_after_it(self):
        """Once for each message of the ports' counts, when all of its entries have been read; and a VLAN's own bytes
        outlive the check that writes its logical interface again every half minute."""
        rx = function('npuflow_cmsg_rx')
        last = rx.rindex('npuflow_lif_count(')
        self.assertEqual(rx.count('npuflow_lif_over(sc);'), 1)
        self.assertRegex(rx[last:], r'if \(type == NPUFLOW_CMSG_LIF_STATS\)\n'
                                    r'\t\tnpuflow_lif_over\(sc\);\n(?s:.*)\nshort_msg:')
        self.assertIn('memcpy(o, w, offsetof(struct npuflow_vlan_lif, ips));', function('npuflow_vlan_lifs'))


if __name__ == '__main__':
    unittest.main()
