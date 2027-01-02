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
And the same of contrib/octep, for the XGS 2100 to 3300, beside ports of each of its kinds.

Regression tests for: #1640, #1645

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
OCTEP = read('contrib/octep/octep.h') + read('contrib/octep/octep_dp.c')
NPUEP = read('contrib/npuep/npuep.c')
HEADER = read('contrib/npuep/npuep.h')


def one(pattern, text, what):
    """What the pattern finds in the text, which must be there once."""
    found = re.findall(pattern, text, re.S | re.M)
    if len(found) != 1:
        raise AssertionError('%s: found %d times' % (what, len(found)))
    return found[0]


def function(name, text=FLOW):
    return one(r'^(?:static )?(?:__inline )?\w+\n%s\([^;{]*?\)\n\{.*?^\}\n' % name, text, name)


def define(name, text=FLOW + HEADER):
    return one(r'^#define\s+%s\s[^\n]*\n' % name, text, name)


def struct(name, text=FLOW):
    return one(r'^struct %s \{.*?^\};\n' % name, text, name)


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
@TYPES@
@TABLES@
static const struct npuep_front_port *npuep_front_ports;
static int npuep_nfront;
typedef struct ifnet { uint64_t count[4]; } *if_t;
struct epoch_tracker { int in; };
enum { IFCOUNTER_IPACKETS, IFCOUNTER_IBYTES, IFCOUNTER_OPACKETS, IFCOUNTER_OBYTES };
static uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] << 8 | b[1])); }
static void atomic_add_64(volatile uint64_t *p, uint64_t n) { *p += n; }
static uint64_t atomic_load_64(const volatile uint64_t *p) { return (*p); }
static struct ifnet host[32], vlanif;
static void epoch(struct epoch_tracker *et, int in) { et->in = in; }
#define	NET_EPOCH_ENTER(et)	epoch(&(et), 1)
#define	NET_EPOCH_EXIT(et)	epoch(&(et), 0)
static struct ifnet *
VLAN_DEVAT(struct ifnet *ifp, uint16_t vlan)
{

	return (ifp != NULL && vlan == 7 ? &vlanif : NULL);
}
static void if_inc_counter(if_t ifp, int which, uint64_t n) { ifp->count[which] += n; }
static uint32_t le32dec(const void *p) { uint32_t v; memcpy(&v, p, sizeof(v)); return (v); }
@SOFTC@
@FUNCTIONS@
@NAMES@
static int wrong;

/* The driver's own state, as it is once its ports are there. */
static void
anew(void)
{

	memset(&sc, 0, sizeof(sc));
	memset(host, 0, sizeof(host));
	memset(&vlanif, 0, sizeof(vlanif));
	PORTS_READY();
	sc.LIF_APPLY = 1;
}

/* One entry of the coprocessor's: frames of size bytes in, each with extra on it, and half as many of 60 out. */
static void
message(uint32_t lif, uint64_t frames, uint32_t size, uint32_t extra)
{
	uint64_t by[2] = { frames * (size + extra), frames / 2 * 60 }, pk[2] = { frames, frames / 2 };
	uint32_t w[4];
	int d;

	for (d = 0; d < 2; d++) {
		w[2 * d] = (uint32_t)by[d];
		w[2 * d + 1] = (uint32_t)(pk[d] << PKT_SHIFT | by[d] >> 32);
	}
	LIF_COUNT(lif, (const uint8_t *)w);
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
		anew();
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 3000000, 1514, extra);
		is("full frames", &ports[i], &host[i], 3000000, 1514, 60);
		if (BYTES_IN(i) != 3000000ULL * 1514 || SEEN(i) != 1)
			wrong = printf("%s: what the driver keeps of it\n", ports[i].label);
		memset(host, 0, sizeof(host));
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 1000, 60, extra);
		is("small frames", &ports[i], &host[i], 1000, 60, 60);
		memset(host, 0, sizeof(host));
		sc.VLANS = 1;
		sc.VLAN(0).vlan = 7;
		sc.VLAN(0).VLAN_PORT = (int)i;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT | 7, 1000, 1000, 0);
		is("a VLAN's, on its port", &ports[i], &host[i], 1000, 1000, 60);
		is("a VLAN's, on its interface", &ports[i], &vlanif, 1000, 996, 56);
		sc.LIF_APPLY = 0;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 1000, 1000, extra);
		is("with the counts not added", &ports[i], &host[i], 1000, 1000, 60);
	}
	anew();
	message(63u << RPC_LIF_IFACE_SHIFT, 1000, 1000, 0);
	if (sc.LIF_UNKNOWN != 1)
		wrong = printf("a port that is not there was counted\n");
}

/* A message for logical interface 0, Port1's: own frames of 100 bytes, each with four more, among back with none. */
static void
first(uint64_t own, uint64_t back, uint64_t counted, const char *what)
{
	uint64_t was = host[0].count[0], bytes = host[0].count[1], by = own * 104;
	uint32_t w[4] = { (uint32_t)by, (uint32_t)((own + back) << PKT_SHIFT | by >> 32), 0, 0 };

	LIF_COUNT(0, (const uint8_t *)w);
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
	IPS_CAME(ci, f, size);
}

static void
inspected(void)
{
	static struct CONN conn[4];
	uint64_t was, bytes;
	uint8_t ip[60];
	int d, v6;

	anew();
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
	sc.CONNS = conn;
	sc.CONN_CAP = nitems(conn);
	for (v6 = 0; v6 < 2; v6++)
		for (d = 0; d < 2; d++) {
			memset(ip, 0, sizeof(ip));
			ip[0] = v6 ? 0x60 : 0x45;
			ip[v6 ? 6 : 9] = IPPROTO_UDP;
			ip[v6 ? 23 : 15] = ip[v6 ? 41 : 21] = d == 0 ? 5 : 9;
			ip[v6 ? 39 : 19] = ip[v6 ? 43 : 23] = d == 0 ? 9 : 6;	/* the answers come to another address */
			if (!TUPLE(v6, ip, sizeof(ip), &conn[2 + v6].tuple[d]))
				wrong = printf("no tuple\n");
			IN_BY(conn[2 + v6], d, d == 0 ? 3 : 7);		/* Port4, Port8 */
		}
	for (v6 = 0; v6 < 2; v6++) {
		came(2 + v6, v6, 0, 5, 9, 1000);
		came(2 + v6, v6, 7, 9, 6, 200);
		came(2 + v6, v6, 0, 9, 5, 100);		/* not one of its directions */
		came(3 - v6, v6, 0, 5, 9, 100);		/* another connection's */
	}
	came(1, 0, 0, 5, 9, 100);
	came(4, 0, 0, 5, 9, 100);
	IN_BY(conn[2], 0, -1);
	came(2, 0, 0, 5, 9, 100);			/* by a port that is not known */
	sc.LIF_APPLY = 0;
	came(3, 1, 0, 5, 9, 500);
	if (host[3].count[0] != 2 || host[7].count[0] != 2 || vlanif.count[0] != 2 || host[0].count[0] != 0)
		wrong = printf("inspected: Port4 %ju frames, Port8 %ju, the VLAN %ju, Port1 %ju\n", (uintmax_t)host[3].count[0],
			(uintmax_t)host[7].count[0], (uintmax_t)vlanif.count[0], (uintmax_t)host[0].count[0]);
	if (host[3].count[1] != 2000 || host[7].count[1] != 400 || vlanif.count[1] != 392 ||
		host[3].count[2] + host[7].count[2] != 0)
		wrong = printf("inspected: Port4 %ju bytes, Port8 %ju, the VLAN %ju, or frames that went out\n",
			(uintmax_t)host[3].count[1], (uintmax_t)host[7].count[1], (uintmax_t)vlanif.count[1]);
	if (CAME(3, 0) != 3 || CAME(3, 1) != 2500 || CAME(7, 0) != 2 || CAME(7, 1) != 400)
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
	MESSAGES++;
	for (i = 0; i < 3; i++) {
		for (d = 0; d < 2; d++) {
			w[2 * d] = (uint32_t)told[i].by[d];
			w[2 * d + 1] = (uint32_t)(told[i].pk[d] << PKT_SHIFT | told[i].by[d] >> 32);
		}
		if (told[i].pk[0] + told[i].pk[1] != 0)
			LIF_COUNT(i == 0 ? 0 : i == 1 ? lif : lif | 7, (const uint8_t *)w);
	}
	LIF_OVER();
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
fresh(struct CONN *conn)
{

	anew();
	memset(told, 0, sizeof(told));
	memset(truth, 0, sizeof(truth));
	sc.CONNS = conn;
	sc.CONN_CAP = 4;
	sc.VLANS = 1;
	sc.VLAN(0).vlan = 7;
	sc.VLAN(0).VLAN_PORT = port;
	sc.LIF_BACK = sc.LIF_BACK_WAS = handed;
	IN_BY(conn[2], 0, port);
}

static void
second_by_second(void)
{
	static struct CONN conn[4];
	static const char *what[] = { "one way, all looked at", "the first looked at, then hardware",
		"both ways, all looked at", "looked at beside hardware", "stops and starts" };
	uint8_t ip[60] = { 0x45 };
	uint32_t seed = 2027;
	int c, i, late, t, v;

	ip[9] = IPPROTO_UDP;
	ip[15] = ip[21] = 5;
	ip[19] = ip[23] = 9;
	if (!TUPLE(0, ip, sizeof(ip), &conn[2].tuple[0]))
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


# npuep's state and names, and octep's
NPUEP_SOFTC = r'''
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
static int npugiu_port_count(void) { return (npuep_nfront); }
static uint32_t npugiu_port_iface(int port) { return (npuep_front_ports[port].iface_id); }
static if_t npugiu_port_ifp(int port) { return (&host[port]); }
'''
NPUEP_NAMES = r'''#define	CONN			npuflow_conn
#define	PORTS_READY()		(void)0
#define	LIF_APPLY		lif_apply
#define	LIF_UNKNOWN		lif_unknown
#define	LIF_COUNT(lif, p)	npuflow_lif_count(&sc, lif, p)
#define	LIF_OVER()		npuflow_lif_over(&sc)
#define	LIF_BACK		lif_back
#define	LIF_BACK_WAS		lif_back_was
#define	BYTES_IN(n)		sc.lif_bytes[n][0]
#define	SEEN(n)			sc.lif_seen[n]
#define	CAME(n, k)		sc.lif_came[n][k]
#define	VLANS			vlan_lif_n
#define	VLAN(i)			vlan_lif[i]
#define	VLAN_PORT		port
#define	CONNS			conn
#define	CONN_CAP		conn_cap
#define	IN_BY(c, d, n)		(c).in_port[d] = (uint8_t)((n) + 1)
#define	TUPLE(v6, ip, len, t)	((v6) ? npuflow_tuple_from_ip6 : npuflow_tuple_from_ip)(ip, len, t)
#define	IPS_CAME(ci, f, len)	npuflow_ips_came(ci, f, len)
#define	PKT_SHIFT		NPUFLOW_HW_PKT_SHIFT
#define	MESSAGES		sc.cmsg_rx[NPUFLOW_CMSG_LIF_STATS]
'''
OCTEP_SOFTC = r'''
struct mtx { int held; };
#define	MA_OWNED		0
#define	mtx_assert(m, what)	(void)(m)
struct octep_dp_if {
	if_t ifp;
	uint64_t lif_pkts[2], lif_bytes[2];
	struct octep_lif_ips lif_ips;
	volatile uint64_t lif_came[2];
	uint8_t lif_seen;
	uint16_t tag;
	uint32_t lif_iface;
};
struct octep_conn { struct octep_pf_tuple tuple[2]; struct { int in_dif; } mf[2]; };
static struct octep_softc {
	struct mtx mtx;
	struct octep_dp_if none, dp_if[OCTEP_DP_IF_MAX];	/* none: what a port that is not known, -1, would take */
	struct octep_vlan_lif dp_vlan_lif[2];
	int dp_vlan_lif_n;
	uint32_t dp_lif_apply, dp_conn_cap;
	uint64_t dp_lif_unknown, dp_lif_vlan, dp_lif_applied, dp_lif_back, dp_lif_back_was, dp_cmsg_rx[OCTEP_CMSG_TYPES];
	volatile uint64_t dp_ips_back;		/* the frames given back to the coprocessor */
	struct octep_conn *dp_conn;
} sc;
static void
ports_ready(void)
{
	int i;

	sc.none.ifp = &host[0];
	for (i = 0; i < npuep_nfront; i++) {
		sc.dp_if[i].ifp = &host[i];
		sc.dp_if[i].lif_iface = npuep_front_ports[i].iface_id;
		sc.dp_if[i].tag = npuep_front_ports[i].tag;
	}
}
'''
OCTEP_NAMES = r'''#define	CONN			octep_conn
#define	PORTS_READY()		ports_ready()
#define	LIF_APPLY		dp_lif_apply
#define	LIF_UNKNOWN		dp_lif_unknown
#define	LIF_COUNT(lif, p)	octep_dp_lif_count(&sc, lif, p)
#define	LIF_OVER()		octep_dp_lif_over(&sc)
#define	LIF_BACK		dp_lif_back
#define	LIF_BACK_WAS		dp_lif_back_was
#define	BYTES_IN(n)		sc.dp_if[n].lif_bytes[0]
#define	SEEN(n)			sc.dp_if[n].lif_seen
#define	CAME(n, k)		sc.dp_if[n].lif_came[k]
#define	VLANS			dp_vlan_lif_n
#define	VLAN(i)			dp_vlan_lif[i]
#define	VLAN_PORT		dif
#define	CONNS			dp_conn
#define	CONN_CAP		dp_conn_cap
#define	IN_BY(c, d, n)		(c).mf[d].in_dif = (n)
#define	TUPLE(v6, ip, len, t)	(octep_closing_tuple(ip, len, t), (t)->af == ((v6) ? AF_INET6 : AF_INET))
#define	IPS_CAME(ci, f, len)	octep_ips_came(&sc, ci, f, len)
#define	PKT_SHIFT		OCTEP_HW_PKT_SHIFT
#define	MESSAGES		sc.dp_cmsg_rx[OCTEP_CMSG_TYPE_LIF_STATS]
#define	handed			sc.dp_ips_back
'''
# A port of each kind: behind the switch, as Port1 to Port8 are, Port1 logical interface 0; and the coprocessor's own.
OCTEP_PORTS = r'''
struct npuep_front_port { const char *label; uint8_t iface_id; uint16_t tag; };
static const struct npuep_front_port octep_ports[] = {
	{ "Port1", 0, 0x8001 }, { "Port2", 1, 0x8002 }, { "Port3", 2, 0x8003 }, { "Port4", 3, 0x8004 },
	{ "Port5", 4, 0x8005 }, { "Port6", 5, 0x8006 }, { "Port7", 6, 0x8007 }, { "Port8", 7, 0x8008 },
	{ "PortF1", 12, 0x0010 }, { "PortF2", 13, 0x0011 } };
'''


@unittest.skipUnless(CC, 'no C compiler here')
class AFrontPortsBytes(unittest.TestCase):

    def runs(self, **parts):
        """The program with the driver's parts in it: built without a warning, and silent."""
        source = PROGRAM
        for name, text in parts.items():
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

    def test_each_port_of_each_model(self):
        self.assertGreater(len(TABLES), 3)
        tables = [one(r'^static const struct npuep_front_port %s\[\] = \{.*?^\};\n' % name, NPUEP, name)
                  for name in TABLES]
        self.assertIn('0x0004', ''.join(tables), 'a port that is not behind the switch')
        self.runs(
            TYPES=''.join(define(n) for n in ('NPUFLOW_HW_PKT_SHIFT', 'RPC_LIF_IFACE_SHIFT', 'NPUEP_NFRONT',
                                              'NPUFLOW_CMSG_TYPES', 'NPUFLOW_CMSG_LIF_STATS')) +
            struct('npuep_front_port', HEADER) + struct('npuep_pf_tuple') + struct('npuflow_lif_ips') +
            struct('npuflow_vlan_lif'),
            TABLES='\n'.join(tables), SOFTC=NPUEP_SOFTC, NAMES=NPUEP_NAMES,
            FUNCTIONS='\n'.join(function(n) for n in (
                'npuflow_fold6', 'npuflow_tuple_from_ip', 'npuflow_tuple_from_ip6', 'npuflow_tuple_same',
                'npuflow_if_add', 'npuflow_lif_count', 'npuflow_lif_over', 'npuflow_ips_came')),
            MODELS='\n'.join('\tmodel(%s, nitems(%s));' % (n, n) for n in TABLES if not n.endswith('_136')) +
            '\n\tmodel(npuep_ports_136, nitems(npuep_ports_136));')

    def test_the_xgs_2100_to_3300(self):
        """The same of contrib/octep."""
        self.runs(
            TYPES=''.join(define(n, OCTEP) for n in ('OCTEP_HW_PKT_SHIFT', 'OCTEP_DP_IF_MAX', 'OCTEP_CMSG_TYPES',
                                                     'OCTEP_CMSG_TYPE_LIF_STATS')) +
            '#define	RPC_LIF_IFACE_SHIFT	12\n' + struct('octep_pf_tuple', OCTEP) + struct('octep_lif_ips', OCTEP) +
            struct('octep_vlan_lif', OCTEP),
            TABLES=OCTEP_PORTS, SOFTC=OCTEP_SOFTC, NAMES=OCTEP_NAMES,
            FUNCTIONS='\n'.join(function(n, OCTEP) for n in (
                'octep_tuple_eq', 'octep_fold6', 'octep_tuple_same', 'octep_dp_tuple_from_ip', 'octep_closing_tuple',
                'octep_dp_if_add', 'octep_dp_lif_count', 'octep_dp_lif_over', 'octep_ips_came')),
            MODELS='\tmodel(octep_ports, nitems(octep_ports));')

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

    def test_and_in_contrib_octep(self):
        rx = one(r'^static struct mbuf \*\noctep_dp_ips_rx\([^;{]*?\)\n\{.*?^\}\n', OCTEP, 'octep_dp_ips_rx')
        before = rx.split('octep_ips_came(sc, le32dec(b + OCTEP_RX_META_OFF + 8), f, flen);')[0]
        self.assertNotIn('return', before)
        self.assertEqual(OCTEP.count('atomic_add_64(&sc->dp_ips_back, 1)'),
                         len(re.findall(r'\boctep_ips_post\(sc, ', OCTEP)))
        rx = function('octep_dp_cmsg_rx', OCTEP)
        last = rx.rindex('octep_dp_lif_count(')
        self.assertEqual(rx.count('octep_dp_lif_over(sc);'), 1)
        self.assertRegex(rx[last:], r'if \(type == OCTEP_CMSG_TYPE_LIF_STATS\)\n'
                                    r'\t\toctep_dp_lif_over\(sc\);\n(?s:.*)\nshort_msg:')
        self.assertIn('memcpy(o, w, offsetof(struct octep_vlan_lif, ips));', function('octep_dp_vlan_lifs', OCTEP))


if __name__ == '__main__':
    unittest.main()
