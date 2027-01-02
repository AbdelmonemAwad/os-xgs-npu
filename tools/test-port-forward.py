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
"""A connection through a port forward goes into hardware, with its translation the right way round.

The drivers name a connection's two ends from pf's state: each as the opener's frames arrive with it, and
as they leave. From these come the tuples the two microflows are known by, the translation block the
coprocessor applies to every frame, and the next hops. For a connection opened from outside and forwarded
to a machine inside both drivers read pf's second key turned round, so its frames matched neither tuple and
every one crossed the host; and the block's two destinations were written the wrong way about (#1489).

What is read here is each driver's own code: the functions that read pf's states, the one that names the
tuples, those that write the block, and the parts of the maker that decide and that ask for the next hops,
cut out of the source and compiled with stand-ins for the kernel, every warning fatal. They are given states
as pf keeps them - state() below, from sys/netpfil/pf/pf.c's pf_state_key_setup and pf_create_state - for a
connection of each kind, met by its opener's frame and by its reply's: not translated, its source, its
destination, both by two states and by one, one-to-one from each side, IPv6, and IPv6 to IPv4. Then the
block is applied to both directions' frames as the coprocessor applies it (docs/findings/
translation-is-in-the-connection.md), and what leaves has to be what pf would have sent.

What is not had here: a coprocessor.

    python3 tools/test-port-forward.py

Regression tests for: #1516, #1631, #1634, #1645
"""
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

COMMON = r'''
#include <sys/types.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <endian.h>
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define	bzero(p, n)	memset((p), 0, (n))
static inline void le16enc(void *p, uint16_t v) { v = htole16(v); memcpy(p, &v, 2); }
static inline void le32enc(void *p, uint32_t v) { v = htole32(v); memcpy(p, &v, 4); }
struct mtx { int held; };
static int locked;
static inline void lock(int on) { if (locked == on) abort(); locked = on; }
#define	mtx_lock(m)	lock(1)
#define	mtx_unlock(m)	lock(0)

/* the driver's words to its reader */
struct sbuf { char text[1024]; };
static void
sbuf_cat(struct sbuf *sb, const char *s)
{

	strncat(sb->text, s, sizeof(sb->text) - strlen(sb->text) - 1);
}
static void __attribute__((format(printf, 2, 3)))
sbuf_printf(struct sbuf *sb, const char *f, ...)
{
	size_t n = strlen(sb->text);
	va_list ap;

	va_start(ap, f);
	vsnprintf(sb->text + n, sizeof(sb->text) - n, f, ap);
	va_end(ap);
}

/* pf's states, as net/pfvar.h has them, with what the drivers read */
enum { PF_INOUT, PF_IN, PF_OUT };
enum { PF_NOPFROUTE, PF_ROUTETO, PF_DUPTO, PF_REPLYTO };
enum { PF_SK_WIRE, PF_SK_STACK };
#define	PFSS_TIMESTAMP	0x0001
struct pf_addr { union { struct in_addr v4; struct in6_addr v6; }; };
struct pf_state_key_cmp { struct pf_addr addr[2]; uint16_t port[2]; uint8_t af, proto, pad[2]; };
#define	pf_state_key	pf_state_key_cmp
struct pf_state_scrub { uint16_t pfss_flags; };
struct pf_state_peer {
	struct pf_state_scrub *scrub;
	uint32_t seqlo, seqhi, seqdiff;
	uint16_t max_win;
	uint8_t state, wscale;
};
struct pfi_kkif { char pfik_name[16]; void *pfik_ifp; };
struct pf_krule { struct { struct pf_addr addr; uint16_t port; } divert; };
struct pf_kstate {
	struct pf_state_key *key[2];
	struct pf_state_peer src, dst;
	struct { struct pf_addr rt_addr; struct pfi_kkif *rt_kif; uint8_t rt, rt_af; } act;
	struct pfi_kkif *kif;
	struct pf_krule *rule;
	uint16_t state_flags, tag;
	uint8_t direction, timeout;
};
typedef void *if_t;
static u_int if_getindex(if_t ifp) { return (*(u_int *)ifp); }
#define	strlcpy(d, s, n)	snprintf((d), (n), "%s", (s))

#define	STATES	8
static struct pf_kstate states[STATES];
static struct pf_state_key keys[STATES][2];
static struct pf_krule rules[STATES];
static struct pfi_kkif kifs[STATES];
static u_int ifindexes[STATES];
static int nstates, state_held;
#define	PF_STATE_UNLOCK(s)	((void)(s), state_held = 0)
'''

# the functions that read pf, the same in both drivers but for their names
PF = r'''
#define	@P@_present()	1
/* the first state of the list that has this key, as pf's own lookup gives it: locked, one at a time */
static struct pf_kstate *
@P@_get(const struct pf_state_key_cmp *key, u_int dir, int *dying)
{
	int i;

	(void)dying;
	if (state_held)
		abort();
	for (i = 0; i < nstates; i++)
		if (memcmp(states[i].key[dir == PF_IN ? PF_SK_WIRE : PF_SK_STACK], key, sizeof(*key)) == 0) {
			state_held = 1;
			return (&states[i]);
		}
	return (NULL);
}
@PFFUNCTIONS@
'''

# What both programs end with: the states and the frame from standard input, the answer to standard output.
MAIN = r'''
static void
address(const char *hex, void *to)
{
	unsigned int b;
	size_t i;

	for (i = 0; hex[2 * i] != '\0'; i++) {
		if (sscanf(hex + 2 * i, "%2x", &b) != 1)
			exit(2);
		((uint8_t *)to)[i] = (uint8_t)b;
	}
}

static void
show(const char *name, const void *p, size_t n)
{
	size_t i;

	printf(", \"%s\": \"", name);
	for (i = 0; i < n; i++)
		printf("%02x", ((const uint8_t *)p)[i]);
	printf("\"");
}

static void
show_tuple(const char *name, const TUPLE *t)
{
	uint8_t b[36];
	size_t n = t->af == AF_INET6 ? 16 : 4;

	memcpy(b, t->af == AF_INET6 ? (const void *)t->sip6 : &t->sip, n);
	memcpy(b + n, t->af == AF_INET6 ? (const void *)t->dip6 : &t->dip, n);
	memcpy(b + 2 * n, &t->sport, 2);
	memcpy(b + 2 * n + 2, &t->dport, 2);
	show(name, b, 2 * n + 4);
}

int
main(void)
{
	static SOFTC sc;
	static struct made m;
	struct sbuf sb = { "" };
	char what[8], a[2][2][40], g[40];
	unsigned int dir, af, naf, proto, port[2][2], tag, rt, rtif, id, plen;
	int err, i, k;
	TUPLE t;

	while (scanf("%7s", what) == 1) {
		if (strcmp(what, "state") == 0) {
			/* direction, protocol; the wire key's family and two ends, the stack key's; tag, gateway, */
			/* and the port of its rule's divert-to, 0 none, 99999 a state whose rule has gone */
			if (nstates == STATES || scanf("%u %u %u %39s %u %39s %u %u %39s %u %39s %u %u %u %u %39s %u",
				&dir, &proto, &af, a[0][0], &port[0][0], a[0][1], &port[0][1], &naf, a[1][0],
				&port[1][0], a[1][1], &port[1][1], &tag, &rt, &rtif, g, &id) != 17)
				return (2);
			rules[nstates].divert.port = htons((uint16_t)id);
			states[nstates].rule = id == 99999 ? NULL : &rules[nstates];
			for (k = 0; k < 2; k++) {
				keys[nstates][k].af = (uint8_t)((k == 0 ? af : naf) == 6 ? AF_INET6 : AF_INET);
				keys[nstates][k].proto = (uint8_t)proto;
				for (i = 0; i < 2; i++) {
					address(a[k][i], &keys[nstates][k].addr[i]);
					keys[nstates][k].port[i] = htons((uint16_t)port[k][i]);
				}
				states[nstates].key[k] = &keys[nstates][k];
			}
			states[nstates].direction = (uint8_t)dir;
			states[nstates].tag = (uint16_t)tag;
			states[nstates].kif = &kifs[nstates];
			ifindexes[nstates] = rtif;
			kifs[nstates].pfik_ifp = &ifindexes[nstates];
			states[nstates].act.rt = (uint8_t)rt;
			states[nstates].act.rt_af = AF_INET;
			states[nstates].act.rt_kif = &kifs[nstates];
			address(g, &states[nstates].act.rt_addr);
			nstates++;
		} else if (strcmp(what, "never") == 0) {
			/* the owner's list: an IPv4 network, or a port with a length of 99 */
			if (scanf("%39s %u %u", g, &plen, &id) != 3)
				return (2);
			EXCLUDE(&sc)->kind = plen == 99 ? 'p' : 4;
			address(g, &i);
			EXCLUDE(&sc)->a4 = ntohl((uint32_t)i);
			EXCLUDE(&sc)->plen = (uint8_t)plen;
			EXCLUDE(&sc)->port = (uint16_t)id;
			NEXCLUDE(&sc) = 1;
		} else if (strcmp(what, "user") == 0) {
			if (scanf("%39s %u", g, &id) != 2)
				return (2);
			USER(&sc)->kind = 4;
			address(g, &i);
			USER(&sc)->a4 = ntohl((uint32_t)i);
			USER(&sc)->luid = (uint16_t)id;
			NUSER(&sc) = 1;
		} else if (strcmp(what, "tag") == 0) {
			if (scanf("%u", &id) != 1)
				return (2);
			TAG(&sc) = (uint16_t)id;
		} else if (strcmp(what, "frame") == 0) {
			if (scanf("%u %u %39s %u %39s %u", &proto, &af, a[0][0], &port[0][0], a[0][1],
				&port[0][1]) != 6)
				return (2);
			break;
		} else
			return (2);
	}
	memset(&t, 0, sizeof(t));
	t.proto = (uint8_t)proto;
	t.af = (uint8_t)(af == 6 ? AF_INET6 : AF_INET);
	address(a[0][0], af == 6 ? (void *)t.sip6 : &t.sip);
	address(a[0][1], af == 6 ? (void *)t.dip6 : &t.dip);
	if (af == 6) {
		t.sip = FOLD(t.sip6);
		t.dip = FOLD(t.dip6);
	}
	t.sport = htons((uint16_t)port[0][0]);
	t.dport = htons((uint16_t)port[0][1]);
	err = make(&sc, &t, &sb, &m);
	if (locked || state_held)
		return (3);
	sb.text[strcspn(sb.text, "\n")] = '\0';
	printf("{\"made\": %s, \"said\": \"%s\", \"both\": %ju, \"family\": %ju, \"mismatch\": %ju, "
		"\"tagged\": %ju, \"excluded\": %ju, \"diverted\": %ju", err == 0 ? "true" : "false", sb.text,
		(uintmax_t)COUNT_BOTH(&sc), (uintmax_t)COUNT_FAMILY(&sc), (uintmax_t)COUNT_MISMATCH(&sc),
		(uintmax_t)COUNT_TAGGED(&sc), (uintmax_t)COUNT_EXCLUDED(&sc), (uintmax_t)COUNT_DIVERTED(&sc));
	if (err == 0) {
		printf(", \"direction\": %d, \"snat\": %d, \"dnat\": %d, \"user\": %u, \"user_side\": %u, "
			"\"hints\": [%d, %d], \"swept\": [%d, %d], \"gateways\": [%u, %u]", m.d, m.snat, m.dnat,
			m.luid, m.side, m.hint[0], m.hint[1], m.swept[0], m.swept[1], m.gateway[0], m.gateway[1]);
		show("block", m.block, sizeof(m.block));
		show_tuple("opener", &m.tup[0]);
		show_tuple("reply", &m.tup[1]);
		show("next_opener", m.next[0], af == 6 ? 16 : 4);
		show("next_reply", m.next[1], af == 6 ? 16 : 4);
	}
	printf("}\n");
	return (0);
}
'''

MADE = r'''
/* what one make sends: the frame's direction, the block, the two tuples, the next hops asked for */
struct made {
	int d, snat, dnat, hint[2], swept[2];
	u_int luid, gateway[2];
	uint8_t side, block[24];
	TUPLE tup[2];
	uint32_t next[2][4];
};
'''

OCTEP = COMMON + r'''
@STRUCTS@
#define	TUPLE	struct octep_pf_tuple
#define	FOLD	octep_fold6
''' + MADE + PF + r'''
@DEFINES@
struct octep_conn { struct octep_conn_nat nat; };
struct octep_ipsec_flow { int enc_dir; uint32_t out_dst; };
struct octep_softc {
	struct mtx mtx;
	void *dev;
	int dp_nexcl, dp_nlu, dp_accel_dir, ipsec_flows, dp_mismatch_last, dp_mismatch_curpps;
	uint16_t dp_flow_tag;
	char dp_flow_tag_name[64];
	uint64_t dp_flow_nostate, dp_flow_v6_refused, dp_flow_tagged, dp_flow_tuple_mismatch;
	uint64_t dp_flow_excluded, dp_flow_nat_both, dp_flow_divert_kept, ipsec_flow_shape;
	struct octep_flow_excl dp_excl[OCTEP_FLOW_EXCL_MAX];
	struct octep_flow_held dp_held[OCTEP_FLOW_HELD_MAX];
	struct octep_live_user dp_lu[1];
	uint32_t rpc_conn_nat_off, rpc_conn_snat, rpc_conn_dnat;
	uint32_t rpc_conn_orig_src, rpc_conn_orig_dst, rpc_conn_orig_sport, rpc_conn_orig_dport;
	uint32_t rpc_conn_nat_src, rpc_conn_nat_dst, rpc_conn_nat_sport, rpc_conn_nat_dport;
};
#define	SOFTC		struct octep_softc
#define	EXCLUDE(sc)	(&(sc)->dp_excl[0])
#define	NEXCLUDE(sc)	(sc)->dp_nexcl
#define	USER(sc)	(&(sc)->dp_lu[0])
#define	NUSER(sc)	(sc)->dp_nlu
#define	TAG(sc)		(sc)->dp_flow_tag
#define	COUNT_BOTH(sc)	(sc)->dp_flow_nat_both
#define	COUNT_FAMILY(sc) (sc)->dp_flow_v6_refused
#define	COUNT_MISMATCH(sc) (sc)->dp_flow_tuple_mismatch
#define	COUNT_TAGGED(sc) (sc)->dp_flow_tagged
#define	COUNT_EXCLUDED(sc) (sc)->dp_flow_excluded
#define	COUNT_DIVERTED(sc) (sc)->dp_flow_divert_kept
/* a mismatch is counted here and printed nowhere; no IPsec policy covers anything */
#define	ratecheck(last, every)	((void)(last), (void)(every), 0)
#define	device_get_nameunit(dev)	((void)(dev), "octep0")
#define	LOG_NOTICE	5
#define	log(pri, ...)	((void)(pri), printf(__VA_ARGS__))
static const struct timeval octep_dp_say_every __attribute__((unused)) = { .tv_sec = 60 };
#define	octep_ipsec_flow_resolve(sc, tup, fi, live, any) ((void)(tup), (void)(fi), (void)(any), 0)
@FUNCTIONS@
static void
nat_kept(struct octep_conn *c, const struct octep_pf_state *st)
{
@KEPT@
}
static void
nat_staged(struct octep_softc *sc, const struct octep_conn *c)
{
@STAGED@
}
static void
nat_written(const struct octep_softc *sc, uint8_t *p)
{
@WRITTEN@
}
static int
make(struct octep_softc *sc, const struct octep_pf_tuple *tin, struct sbuf *sb, struct made *m)
{
	struct octep_pf_tuple t = *tin, tup[2];
	struct octep_pf_state st;
	struct octep_ipsec_flow fi = { 0, 0 };
	struct octep_conn c;
	uint8_t req[OCTEP_FLOW_REQ_LEN];
	uint32_t nha[2];
	int d, ipsec, tunmiss;

@DECIDED@
	(void)tunmiss;
@NEXT@
	m->d = d;
	memcpy(m->tup, tup, sizeof(m->tup));
	for (d = 0; d < 2; d++) {
		m->next[d][0] = nha[d];
		m->hint[d] = -1;
		m->gateway[d] = st.rt[d].kind;
	}
	m->luid = octep_lu_of_conn(sc, tup, &m->side);
	memset(req, 0, sizeof(req));
	nat_kept(&c, &st);
	nat_staged(sc, &c);
	sc->rpc_conn_nat_off = OCTEP_CONN_OFF_NAT;
	nat_written(sc, req);
	m->snat = (int)sc->rpc_conn_snat;
	m->dnat = (int)sc->rpc_conn_dnat;
	memcpy(m->block, req + OCTEP_CONN_OFF_NAT, sizeof(m->block));
	return (0);
}
''' + MAIN

NPUEP = COMMON + r'''
@STRUCTS@
#define	TUPLE	struct npuep_pf_tuple
#define	FOLD	npuflow_fold6
''' + MADE + PF + r'''
@DEFINES@
#define	ETHERTYPE_IP	0x0800
#define	ETHERTYPE_IPV6	0x86dd
#define	RPORT		2	/* the port the frame in hand comes in by is 1, the other direction's is 2 */
struct npuep_flow_cand { struct npuep_pf_tuple tuple; int port; u_int frames; uint16_t vlan; };
struct npuflow_softc {
	struct npuep_flow_cand cand[1];	/* the other direction's, where the sweep looks for it */
	int nexcl, nlu;
	uint16_t flow_tag;
	char flow_tag_name[64];
	uint64_t v6_refused, tagged, excluded, nat_both, tuple_mismatch, make_nonhop, flow_vlan_kept;
	uint64_t flow_divert_kept;
	struct npuflow_excl excl[NPUFLOW_EXCL_MAX];
	struct npuflow_held held[NPUFLOW_HELD_MAX];
	struct npuflow_live_user lu[1];
};
#define	FLOW_LOCK(sc)	((void)(sc), lock(1))
#define	FLOW_UNLOCK(sc)	((void)(sc), lock(0))
#define	SOFTC		struct npuflow_softc
#define	EXCLUDE(sc)	(&(sc)->excl[0])
#define	NEXCLUDE(sc)	(sc)->nexcl
#define	USER(sc)	(&(sc)->lu[0])
#define	NUSER(sc)	(sc)->nlu
#define	TAG(sc)		(sc)->flow_tag
#define	COUNT_BOTH(sc)	(sc)->nat_both
#define	COUNT_FAMILY(sc) (sc)->v6_refused
#define	COUNT_MISMATCH(sc) (sc)->tuple_mismatch
#define	COUNT_TAGGED(sc) (sc)->tagged
#define	COUNT_EXCLUDED(sc) (sc)->excluded
#define	COUNT_DIVERTED(sc) (sc)->flow_divert_kept
struct npuep_nhop { uint32_t to[4]; int hint; };
#define	npuep_pf_settled(t)	((void)(t), 1)
#define	npuflow_nhop_why(err)	((void)(err), "")
/* the next hop asked for, by address, and by a rule's gateway */
static int
npuflow_nhop_for(const struct npuep_pf_tuple *t, const uint32_t *dst6, uint32_t dst, int hint,
    struct npuep_nhop *nh)
{

	memset(nh, 0, sizeof(*nh));
	if (t->af == AF_INET6)
		memcpy(nh->to, dst6, 16);
	else
		nh->to[0] = dst;
	nh->hint = hint;
	return (0);
}
static int
npuep_nhop_resolve_via(uint8_t af, uint32_t ifindex, const uint32_t *gw, int hint, struct npuep_nhop *nh)
{

	(void)af;
	(void)ifindex;
	memset(nh, 0, sizeof(*nh));
	nh->to[0] = gw[0];
	nh->hint = hint;
	return (0);
}
@FUNCTIONS@
static int
npuflow_find_tuple(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{

	if (!locked)
		abort();
	return (sc->cand[0].frames != 0 && npuflow_tuple_same(&sc->cand[0].tuple, t) ? 0 : -1);
}

/* the sweep's question about a frame: the port it hands in for its destination's route */
static int
swept(struct npuflow_softc *sc, const struct npuep_pf_tuple *tin)
{
	struct npuep_flow_cand c = { *tin, 1, 1, 0 };
	struct npuep_pf_state st;
	struct npuep_pf_tuple tup[2];
	struct npuep_nhop nh;
	int settled, have, hint, other, err;

@SWEPT@
	(void)settled;
	(void)err;
	return (nh.hint);
}

static int
make(struct npuflow_softc *sc, const struct npuep_pf_tuple *tin, struct sbuf *sb, struct made *m)
{
	struct npuep_flow_cand c = { *tin, 1, 1, 0 }, r = { *tin, RPORT, 1, 0 };
	struct npuep_pf_state st;
	struct npuep_pf_tuple tup[2];
	struct npuep_nhop nho, nhr;
	uint8_t req[NPURPC_FLOW_REQ_LEN];
	uint32_t flags;
	uint16_t etype;
	int d, err, hint, lan_port;

@DECIDED@
	(void)etype;
	lan_port = (d == 0) ? c.port : r.port;
@NEXT@
	m->d = d;
	memcpy(m->tup, tup, sizeof(m->tup));
	memcpy(m->next[0], nho.to, sizeof(nho.to));
	memcpy(m->next[1], nhr.to, sizeof(nhr.to));
	m->hint[0] = nho.hint;
	m->hint[1] = nhr.hint;
	r.tuple = tup[d ^ 1];
	m->swept[0] = swept(sc, tin);	/* the other direction not seen yet */
	sc->cand[0] = r;
	m->swept[1] = swept(sc, tin);
	m->gateway[0] = st.rt[0].kind;
	m->gateway[1] = st.rt[1].kind;
	m->luid = npuflow_lu_of_conn(sc, tup, &m->side);
	memset(req, 0, sizeof(req));
	npuflow_req_conn(req, 2, 1, &st, NULL, 1, (uint16_t)m->luid);
	memcpy(&flags, req + 4, 4);
	m->snat = (le32toh(flags) & NPURPC_CONN_FLAG_SNAT) != 0;
	m->dnat = (le32toh(flags) & NPURPC_CONN_FLAG_DNAT) != 0;
	memcpy(m->block, req + NPURPC_FLOW_OFF_CONN_NAT, sizeof(m->block));
	return (0);
}
''' + MAIN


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
    return one(r'^struct %s \{\n.*?^};\n' % re.escape(name), text, 'struct ' + name)


def defines(text, *names):
    return ''.join(one(r'^#define[ \t]+%s[ \t][^\n]*\n' % name, text, name) for name in names)


def part(text, first, end, what):
    """From the line first begins to where end begins, first with it and end without."""
    return one(r'^%s.*?(?=^%s)' % (re.escape(first), re.escape(end)), text, what)


PF_FUNCTIONS = ('key', 'combs', 'orient', 'rewrites', 'copy', 'nat_differs', 'rt_merge', 'state_read',
                'state_more')


def octep():
    h, dp, pf, rpc = (read('contrib', 'octep', f) for f in ('octep.h', 'octep_dp.c', 'octep_pf.c', 'octep_rpc.c'))
    maker = function(dp, 'octep_dp_flow_make')
    parts = {
        'STRUCTS': struct_of(h, 'octep_pf_tuple') + function(h, 'octep_tuple_eq') + function(h, 'octep_fold6') +
        struct_of(h, 'octep_pf_state') + struct_of(h, 'octep_conn_nat') + struct_of(h, 'octep_flow_held') +
        struct_of(h, 'octep_flow_excl') + struct_of(h, 'octep_live_user'),
        'DEFINES': defines(h, 'OCTEP_FLOW_EXCL_MAX', 'OCTEP_FLOW_HELD_MAX', 'OCTEP_FLOW_REQ_LEN',
                           '  OCTEP_CONN_OFF_NAT', '  OCTEP_CONN_DIR_ORIGINAL', '  OCTEP_CONN_DIR_REPLY'),
        'PFFUNCTIONS': ''.join(function(pf, 'octep_pf_' + f) for f in PF_FUNCTIONS),
        'FUNCTIONS': ''.join(function(dp, f) for f in (
            'octep_conn_tuples', 'octep_lu_of', 'octep_lu_of_conn', 'octep_flow_v6_in', 'octep_flow_excl_names',
            'octep_flow_held_names', 'octep_flow_kept')),
        # the entry's copy of the translation, the request's from the entry, and the request's bytes
        'KEPT': ''.join(re.findall(r'^\t\tc->nat\.\w+ = st->\w+;\n', function(dp, 'octep_conn_alloc'), re.M)),
        'STAGED': ''.join(re.findall(r'^\tsc->rpc_conn_\w+ = c->nat\.\w+;\n', function(rpc, 'octep_rpc_flow_create'),
                                     re.M)),
        'WRITTEN': one(r'^\t\tif \(\(sc->rpc_conn_snat != 0 \|\| sc->rpc_conn_dnat != 0\) &&\n.*?^\t\t}\n', rpc,
                       'the NAT block of the request'),
        'DECIDED': part(maker, '\tif (!octep_pf_state_read(&t, &st)) {\n', '\t/*\n\t * pf\'s DSCP mark',
                        'what the maker decides'),
        'NEXT': part(maker, '\tnha[0] = ', '\t/*\n\t * A gateway a rule names', 'the next hops the maker asks for'),
    }
    return build(OCTEP.replace('@P@', 'octep_pf'), parts)


def npuep():
    h, flow, pf, reg = (read('contrib', 'npuep', f) for f in ('npuflow.h', 'npuflow.c', 'npupf.c', 'npuep.h'))
    maker = function(flow, 'npuflow_make')
    parts = {
        'STRUCTS': struct_of(h, 'npuep_pf_tuple') + function(h, 'npuflow_fold6') + struct_of(h, 'npuep_pf_state') +
        struct_of(flow, 'npuflow_held') + struct_of(flow, 'npuflow_excl') + struct_of(flow, 'npuflow_live_user'),
        'DEFINES': defines(flow, 'NPUFLOW_EXCL_MAX', 'NPUFLOW_HELD_MAX') +
        defines(h, 'NPUFLOW_CONN_OFF_TCP', 'NPUFLOW_CONN_TCP_LEN') +
        defines(reg, 'NPURPC_FLOW_REQ_LEN', 'NPURPC_FLOW_OFF_CONN_NAT', 'NPURPC_CONN_FLAG_SNAT',
                'NPURPC_CONN_FLAG_DNAT', 'NPURPC_CONN_STATE_VALID'),
        'PFFUNCTIONS': ''.join(function(pf, 'npuep_pf_' + f) for f in PF_FUNCTIONS),
        'FUNCTIONS': ''.join(function(flow, f) for f in (
            'npuflow_tuple_same', 'npuflow_tuples', 'npuflow_lu_of', 'npuflow_lu_of_conn', 'npuflow_v6_in',
            'npuflow_excl_names', 'npuflow_kept_locked', 'npuflow_kept', 'npuflow_req_conn', 'npuflow_make_nonhop')),
        'DECIDED': part(maker, '\tif (!npuep_pf_state_read(&c.tuple, &st) || ', '\t/*\n\t * A TCP connection\'s window',
                        'what the maker decides'),
        'NEXT': part(maker, '\t\thint = ', '\t\t/* leaving by a VLAN, with flow.vlan_flows 0',
                     'the next hops the maker asks for'),
        'SWEPT': part(function(flow, 'npuflow_sweep'), '\t\thave = npuep_pf_state_read(',
                      '\t\tFLOW_LOCK(sc);\n\t\tif (sc->cand[i].frames', 'the next hop the sweep asks for'),
    }
    return build(NPUEP.replace('@P@', 'npuep_pf'), parts)


def build(text, parts):
    for name, part_text in parts.items():
        text = text.replace('@%s@' % name, part_text)
    folder = tempfile.mkdtemp(prefix='port-forward-')
    source, program = os.path.join(folder, 'driver.c'), os.path.join(folder, 'driver')
    with open(source, 'w', encoding='utf-8') as f:
        f.write(text)
    done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-o', program, source],
                          capture_output=True, text=True)
    if done.returncode != 0:
        shutil.rmtree(folder)
        raise AssertionError('not compiled:\n' + done.stderr[:4000])
    return program


IN, OUT = 1, 2
TCP, UDP, ICMP = 6, 17, 1
ECHO = 8


def packed(address):
    return socket.inet_pton(socket.AF_INET6 if ':' in address else socket.AF_INET, address)


def family(address):
    return 6 if ':' in address else 4


def state(way, source, destination, *, by=None, to=None, proto=TCP, tag=0, gateway=None, divert=0):
    """One of pf's states, as it makes it of a connection's first packet on its way in or out: from source to
    destination, each an address and a port, and sent on from by, or to to, where it translates that end.

    pf_state_key_setup puts the packet's source at index 0 on the way in and at index 1 on the way out. The second
    key is a copy of that one with the translated end written over it: the packet's source stays where it was. Only a
    packet sent on in another address family has a second key of its own, and on the way in that one is the other
    way about. pf_create_state then takes the packet's own key as the wire key on the way in, and as the stack
    key on the way out."""
    at = 0 if way == IN else 1
    own, new = [None, None], [None, None]
    own[at], own[1 - at] = source, destination
    new[at], new[1 - at] = by or source, to or destination
    if family(new[0][0]) != family(own[0][0]) and way == IN:
        new.reverse()
    wire, stack = (own, new) if way == IN else (new, own)
    kind, interface, address = gateway or (0, 0, '0.0.0.0')
    words = ['state', way, proto]
    for key in (wire, stack):
        words += [family(key[0][0])] + [w for a, p in key for w in (packed(a).hex(), p)]
    return ' '.join(str(w) for w in words + [tag, kind, interface, packed(address).hex(), divert])


def frame(source, destination, proto=TCP):
    """A frame on the wire as the drivers read it. An echo has its id where a source port would be, whichever
    way it goes, and ICMP_ECHO where the other would."""
    (sa, sp), (da, dp) = source, destination
    if proto == ICMP:
        sp, dp = dp if sp == ECHO else sp, ECHO
    return ' '.join(str(w) for w in ('frame', proto, family(sa), packed(sa).hex(), sp, packed(da).hex(), dp))


def unpacked(text):
    """A tuple the program printed: source, its port, destination, its port."""
    b = bytes.fromhex(text)
    n = (len(b) - 4) // 2
    f = socket.AF_INET6 if n == 16 else socket.AF_INET
    sp, dp = struct.unpack('>HH', b[2 * n:])
    return (socket.inet_ntop(f, b[:n]), sp), (socket.inet_ntop(f, b[n:2 * n]), dp)


def sent_on(made, arrived):
    """What leaves of a frame that arrived: the microflow its tuple names, then the connection's block. do_snat
    and do_dnat are the connection's: the opener's frames get the translated end in place of the original one, and the
    replies the original in place of the translated one. None when no microflow has this tuple."""
    b = bytes.fromhex(made['block'])
    a = [socket.inet_ntoa(b[i:i + 4]) for i in range(0, 16, 4)]
    orig_dport, orig_sport, nat_dport, nat_sport = struct.unpack('>4H', b[16:24])
    orig_src, orig_dst = (a[0], orig_sport), (a[1], orig_dport)
    nat_src, nat_dst = (a[2], nat_sport), (a[3], nat_dport)
    source, destination = arrived
    if arrived == unpacked(made['opener']):
        return nat_src if made['snat'] else source, nat_dst if made['dnat'] else destination
    if arrived == unpacked(made['reply']):
        return orig_dst if made['dnat'] else source, orig_src if made['snat'] else destination
    return None


CLIENT = ('192.0.2.50', 40000)		# outside, opens a connection to
PUBLIC = ('203.0.113.5', 443)		# the firewall's address, forwarded to
SERVER = ('10.0.0.9', 8443)		# the machine inside
INSIDE = ('10.0.0.4', 40001)		# a machine inside, opens a connection to
FAR = ('198.51.100.7', 443)		# a server outside, which sees it come from
HIDDEN = ('203.0.113.5', 61000)
GATE = ('10.0.0.1', 50001)		# the firewall's inside address
GATEWAY = '203.0.113.1'
REPLY_TO = 3

# A forwarded connection's two states, one of each side: the kind, the two states, the opener's frame and its reply as
# they arrive, what each leaves as, and which of the two flags it needs.
KINDS = (
    ('not translated', (state(IN, INSIDE, FAR), state(OUT, INSIDE, FAR)),
     (INSIDE, FAR), (FAR, INSIDE), (INSIDE, FAR), (FAR, INSIDE), (0, 0)),
    ('its source translated', (state(IN, INSIDE, FAR), state(OUT, INSIDE, FAR, by=HIDDEN)),
     (INSIDE, FAR), (FAR, HIDDEN), (HIDDEN, FAR), (FAR, INSIDE), (1, 0)),
    ('its destination translated', (state(IN, CLIENT, PUBLIC, to=SERVER), state(OUT, CLIENT, SERVER)),
     (CLIENT, PUBLIC), (SERVER, CLIENT), (CLIENT, SERVER), (PUBLIC, CLIENT), (0, 1)),
    ('its destination translated, the port kept',
     (state(IN, CLIENT, PUBLIC, to=('10.0.0.9', 443)), state(OUT, CLIENT, ('10.0.0.9', 443))),
     (CLIENT, PUBLIC), (('10.0.0.9', 443), CLIENT), (CLIENT, ('10.0.0.9', 443)), (PUBLIC, CLIENT), (0, 1)),
    ('one-to-one, opened from inside',
     (state(IN, INSIDE, FAR), state(OUT, INSIDE, FAR, by=('203.0.113.8', INSIDE[1]))),
     (INSIDE, FAR), (FAR, ('203.0.113.8', INSIDE[1])), (('203.0.113.8', INSIDE[1]), FAR), (FAR, INSIDE), (1, 0)),
    ('one-to-one, opened from outside',
     (state(IN, CLIENT, ('203.0.113.8', 22), to=('10.0.0.4', 22)), state(OUT, CLIENT, ('10.0.0.4', 22))),
     (CLIENT, ('203.0.113.8', 22)), (('10.0.0.4', 22), CLIENT), (CLIENT, ('10.0.0.4', 22)),
     (('203.0.113.8', 22), CLIENT), (0, 1)),
)


@unittest.skipIf(CC is None, 'no C compiler')
class Driver:
    """Every case of both drivers; the two classes below say which is compiled."""

    @classmethod
    def setUpClass(cls):
        cls.program = cls.compiled()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(os.path.dirname(cls.program))

    def make(self, states, arrived, *more, proto=TCP):
        """What the driver answers when a frame that arrived so is the one it makes the connection of."""
        given = '\n'.join(tuple(states) + more + (frame(*arrived, proto=proto),)) + '\n'
        done = subprocess.run([self.program], input=given, capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0, 'the program ended with %d on:\n%s' % (done.returncode, given))
        return json.loads(done.stdout)

    def refused(self, states, arrived, count, words, *more, proto=TCP):
        got = self.make(states, arrived, *more, proto=proto)
        self.assertFalse(got['made'], got)
        self.assertEqual(got[count], 1, got)
        self.assertIn(words, got['said'])

    def test_each_kind_is_made_of_either_directions_frame(self):
        for kind, states, opener, reply, opener_out, reply_out, flags in KINDS:
            for way, arrived in enumerate((opener, reply)):
                with self.subTest(kind, met_by=('its opener', 'its reply')[way]):
                    got = self.make(states, arrived)
                    self.assertTrue(got['made'], got)
                    self.assertEqual(got['direction'], way)
                    self.assertEqual(got['mismatch'], 0, 'the frame is not the tuple the driver made of pf\'s state')
                    self.assertEqual((unpacked(got['opener']), unpacked(got['reply'])), (opener, reply))
                    self.assertEqual((got['snat'], got['dnat']), flags)
                    self.assertEqual(sent_on(got, opener), opener_out)
                    self.assertEqual(sent_on(got, reply), reply_out)

    def test_udp_as_tcp(self):
        states = (state(IN, CLIENT, PUBLIC, to=SERVER, proto=UDP), state(OUT, CLIENT, SERVER, proto=UDP))
        for arrived in ((CLIENT, PUBLIC), (SERVER, CLIENT)):
            got = self.make(states, arrived, proto=UDP)
            self.assertEqual((got['made'], got['snat'], got['dnat'], got['mismatch']), (True, 0, 1, 0))
            self.assertEqual(sent_on(got, (CLIENT, PUBLIC)), (CLIENT, SERVER))
            self.assertEqual(sent_on(got, (SERVER, CLIENT)), (PUBLIC, CLIENT))

    def test_the_block_of_a_port_forward(self):
        """The fields one by one: the original destination is the address the opener's frame arrives with."""
        states = (state(IN, CLIENT, PUBLIC, to=SERVER), state(OUT, CLIENT, SERVER))
        want = b''.join((packed(CLIENT[0]), packed(PUBLIC[0]), packed(CLIENT[0]), packed(SERVER[0]),
                         struct.pack('>4H', PUBLIC[1], CLIENT[1], SERVER[1], CLIENT[1])))
        for arrived in ((CLIENT, PUBLIC), (SERVER, CLIENT)):
            self.assertEqual(self.make(states, arrived)['block'], want.hex())

    def test_what_leaves_turned_round_is_the_other_directions_tuple(self):
        """By which a frame handed back with its translation on it is known (tools/test-nat-undone.py)."""
        for kind, states, opener, reply, *_ in KINDS:
            with self.subTest(kind):
                got = self.make(states, opener)
                self.assertEqual(sent_on(got, opener)[::-1], reply)
                self.assertEqual(sent_on(got, reply)[::-1], opener)

    def test_a_frame_that_arrives_as_the_connections_leave(self):
        """Sent to the inside address itself: by either key the driver finds the state, and makes nothing of it."""
        for kind, states, opener, reply, opener_out, reply_out, _ in KINDS[1:]:
            for arrived in (opener_out, reply_out):
                with self.subTest(kind, arrived=arrived):
                    self.refused(states, arrived, 'mismatch', "the addresses the connection's own leave with")

    def test_the_next_hops_are_the_two_machines(self):
        """The opener's frames go to the machine they are sent on to, not to the address they came for."""
        for kind, states, opener, reply, opener_out, reply_out, _ in KINDS:
            for arrived in (opener, reply):
                with self.subTest(kind):
                    got = self.make(states, arrived)
                    self.assertEqual((got['next_opener'], got['next_reply']),
                                     (packed(opener_out[1][0]).hex(), packed(reply_out[1][0]).hex()))

    def test_an_echo(self):
        ident, other = 4660, 22136
        for states, opener, reply, flags in (
                ((state(IN, (INSIDE[0], ident), (FAR[0], ECHO), proto=ICMP),
                  state(OUT, (INSIDE[0], ident), (FAR[0], ECHO), proto=ICMP)),
                 ((INSIDE[0], ident), (FAR[0], ECHO)), ((FAR[0], ident), (INSIDE[0], ECHO)), (0, 0)),
                ((state(IN, (INSIDE[0], ident), (FAR[0], ECHO), proto=ICMP),
                  state(OUT, (INSIDE[0], ident), (FAR[0], ECHO), by=(HIDDEN[0], other), proto=ICMP)),
                 ((INSIDE[0], ident), (FAR[0], ECHO)), ((FAR[0], other), (HIDDEN[0], ECHO)), (1, 0)),
                ((state(IN, (CLIENT[0], ident), ('203.0.113.8', ECHO), to=('10.0.0.4', ECHO), proto=ICMP),
                  state(OUT, (CLIENT[0], ident), ('10.0.0.4', ECHO), proto=ICMP)),
                 ((CLIENT[0], ident), ('203.0.113.8', ECHO)), (('10.0.0.4', ident), (CLIENT[0], ECHO)), (0, 1))):
            for arrived in (opener, reply):
                got = self.make(states, arrived, proto=ICMP)
                self.assertEqual((got['made'], got['snat'], got['dnat'], got['mismatch']), (True,) + flags + (0,))
                self.assertEqual((unpacked(got['opener']), unpacked(got['reply'])), (opener, reply))

    def test_both_ends_translated_stay_with_the_host(self):
        """By a state each, as NAT reflection does, and by one, a port forward whose opener's port was taken."""
        for states, opener, reply in (
                ((state(IN, CLIENT, PUBLIC, to=SERVER), state(OUT, CLIENT, SERVER, by=GATE)),
                 (CLIENT, PUBLIC), (SERVER, GATE)),
                ((state(IN, CLIENT, PUBLIC, to=SERVER, by=(CLIENT[0], 50003)),
                  state(OUT, (CLIENT[0], 50003), SERVER)),
                 (CLIENT, PUBLIC), (SERVER, (CLIENT[0], 50003)))):
            for arrived in (opener, reply):
                self.refused(states, arrived, 'both', 'both ends')

    def test_ipv6(self):
        a, b, p = ('2001:db8:1::5', 40000), ('2001:db8:2::9', 443), ('2001:db8:3::1', 443)
        for arrived in ((a, b), (b, a)):
            got = self.make((state(IN, a, b), state(OUT, a, b)), arrived)
            self.assertEqual((got['made'], got['snat'], got['dnat'], got['mismatch']), (True, 0, 0, 0))
            self.assertEqual((unpacked(got['opener']), unpacked(got['reply'])), ((a, b), (b, a)))
        for states, opener, reply in (
                ((state(IN, a, p, to=b), state(OUT, a, b)), (a, p), (b, a)),
                ((state(IN, a, b), state(OUT, a, b, by=p)), (a, b), (b, p))):
            for arrived in (opener, reply):
                self.refused(states, arrived, 'family', 'IPv6')

    def test_ipv6_to_ipv4_stays_with_the_host(self):
        """An IPv6 opener's connection to an IPv4 server: neither the IPv6 frame nor the IPv4 one is made of."""
        six, name = ('2001:db8:1::5', 40000), ('64:ff9b::c633:6407', 443)
        four = ('203.0.113.5', 61001)
        for way in ((state(IN, six, name, by=four, to=FAR), state(OUT, four, FAR)),
                    (state(IN, six, name), state(OUT, six, name, by=four, to=FAR))):
            self.refused(way, (six, name), 'family', 'IPv6 and IPv4')
            self.refused(way, (FAR, four), 'family', 'IPv6 and IPv4')

    def test_the_owners_networks_and_ports(self):
        """Never offloaded names the opener, the public address or the machine inside, or a port of any of them."""
        kind, states, opener, reply, *_ = KINDS[2]
        self.assertEqual(kind, 'its destination translated')
        for arrived in (opener, reply):
            for address, port in (CLIENT, PUBLIC, SERVER):
                with self.subTest(address, arrived=arrived):
                    self.refused(states, arrived, 'excluded', 'the owner keeps', 'never %s 32 0' % packed(address).hex())
                    self.refused(states, arrived, 'excluded', 'the owner keeps', 'never 00000000 99 %d' % port)
            self.assertTrue(self.make(states, arrived, 'never %s 24 0' % packed('192.168.1.0').hex())['made'])

    def test_a_tag_on_either_sides_state(self):
        for tagged in range(2):
            tags = [7 if i == tagged else 0 for i in range(2)]
            for states, opener, reply in (
                    ((state(IN, CLIENT, PUBLIC, to=SERVER, tag=tags[0]), state(OUT, CLIENT, SERVER, tag=tags[1])),
                     (CLIENT, PUBLIC), (SERVER, CLIENT)),
                    ((state(IN, INSIDE, FAR, tag=tags[0]), state(OUT, INSIDE, FAR, by=HIDDEN, tag=tags[1])),
                     (INSIDE, FAR), (FAR, HIDDEN))):
                for arrived in (opener, reply):
                    with self.subTest(tagged=('the first state', 'the second')[tagged], arrived=arrived):
                        self.refused(states, arrived, 'tagged', 'a rule tagged it', 'tag 7')
                        self.assertTrue(self.make(states, arrived, 'tag 8')['made'])

    def test_a_rule_that_hands_its_packets_to_a_program_here(self):
        """divert-to, on either side's rule and whichever frame it is made of: the host keeps the connection."""
        for diverted in range(2):
            ports = [8000 if i == diverted else 0 for i in range(2)]
            for states, opener, reply in (
                    ((state(IN, INSIDE, FAR, divert=ports[0]), state(OUT, INSIDE, FAR, divert=ports[1])),
                     (INSIDE, FAR), (FAR, INSIDE)),
                    ((state(IN, CLIENT, PUBLIC, to=SERVER, divert=ports[0]),
                      state(OUT, CLIENT, SERVER, divert=ports[1])), (CLIENT, PUBLIC), (SERVER, CLIENT)),
                    ((state(IN, INSIDE, FAR, divert=ports[0]), state(OUT, INSIDE, FAR, by=HIDDEN, divert=ports[1])),
                     (INSIDE, FAR), (FAR, HIDDEN))):
                for arrived in (opener, reply):
                    with self.subTest(diverted=('the first state', 'the second')[diverted], arrived=arrived):
                        self.refused(states, arrived, 'diverted', 'divert-to')
        a, b = ('2001:db8:1::5', 40000), ('2001:db8:2::9', 443)
        for arrived in ((a, b), (b, a)):
            self.refused((state(IN, a, b, divert=8000), state(OUT, a, b)), arrived, 'diverted', 'divert-to')

    def test_a_state_whose_rule_has_gone(self):
        for arrived in ((INSIDE, FAR), (FAR, INSIDE)):
            got = self.make((state(IN, INSIDE, FAR, divert=99999), state(OUT, INSIDE, FAR)), arrived)
            self.assertEqual((got['made'], got['diverted']), (True, 0))

    def test_a_gateway_on_either_sides_rule(self):
        """reply-to, which is on the outside port's rule: the replies' alone, whichever frame it is made of."""
        by = (REPLY_TO, 3, GATEWAY)
        for states, opener, reply in (
                ((state(IN, CLIENT, PUBLIC, to=SERVER, gateway=by), state(OUT, CLIENT, SERVER)),
                 (CLIENT, PUBLIC), (SERVER, CLIENT)),
                ((state(IN, INSIDE, FAR, gateway=by), state(OUT, INSIDE, FAR, by=HIDDEN)),
                 (INSIDE, FAR), (FAR, HIDDEN))):
            for arrived in (opener, reply):
                got = self.make(states, arrived)
                self.assertEqual((got['made'], got['gateways']), (True, [0, REPLY_TO]))

    def test_the_live_user(self):
        """A Captive Portal client behind a port forward is in the replies alone, and is the end it was opened to."""
        forward, source = KINDS[2], KINDS[1]
        for kind, who, side in ((forward, SERVER, 1), (forward, CLIENT, 0), (source, INSIDE, 0), (source, FAR, 1)):
            for arrived in kind[2:4]:
                got = self.make(kind[1], arrived, 'user %s 12' % packed(who[0]).hex())
                self.assertEqual((got['user'], got['user_side']), (12, side), (kind[0], who))
        got = self.make(forward[1], (SERVER, CLIENT), 'user %s 12' % packed('10.0.0.200').hex())
        self.assertEqual(got['user'], 0)


class Octep(Driver, unittest.TestCase):
    compiled = staticmethod(octep)

    def test_the_maker_asks_for_the_next_hops_it_named(self):
        maker = function(read('contrib', 'octep', 'octep_dp.c'), 'octep_dp_flow_make')
        for direction in ('d', 'rd'):
            self.assertRegex(maker, r'octep_nhop_resolve\(sc, nha\[%s\],' % direction)

    def test_the_count_is_shown(self):
        self.assertIn('OID_AUTO, "flow_nat_both"', read('contrib', 'octep', 'octep_dp.c'))
        self.assertIn('OID_AUTO, "flow_divert_kept"', read('contrib', 'octep', 'octep_dp.c'))


class Npuep(Driver, unittest.TestCase):
    compiled = staticmethod(npuep)

    def test_each_direction_leaves_by_the_port_the_other_comes_in_on(self):
        """A machine behind a bridge or a lagg is behind the port its own frames arrive on: the one a connection is
        opened to, translated or not, and the one that opened it."""
        for kind, states, opener, reply, *_ in KINDS:
            for arrived, its, other in ((opener, 1, 2), (reply, 2, 1)):
                with self.subTest(kind, arrived=arrived):
                    self.assertEqual(self.make(states, arrived)['hints'], [other, its])

    def test_the_sweep_asks_by_that_port_too(self):
        """What it is told of a frame's way out decides whether it has the connection made: 2 is the other direction's
        port, and before that direction has been seen it hands in none."""
        for kind, states, opener, reply, *_ in KINDS:
            for arrived in (opener, reply):
                with self.subTest(kind, arrived=arrived):
                    self.assertEqual(self.make(states, arrived)['swept'], [-1, 2])

    def test_a_revival_asks_for_the_other_sides_tag(self):
        revive = function(read('contrib', 'npuep', 'npuflow.c'), 'npuflow_revive')
        self.assertRegex(revive, r'(?s)npuep_pf_state_read\(&t0, &st\).*npuep_pf_state_more\(&tup\[1\], &st\);'
                                 r'.*sc->flow_tag != 0 && \(st\.tags')

    def test_the_count_is_shown(self):
        self.assertIn('OID_AUTO, "nat_both"', read('contrib', 'npuep', 'npuflow.c'))
        self.assertIn('OID_AUTO, "divert_kept"', read('contrib', 'npuep', 'npuflow.c'))

    def test_nor_is_one_revived_for_a_state_such_a_rule_made_since(self):
        revive = function(read('contrib', 'npuep', 'npuflow.c'), 'npuflow_revive')
        self.assertRegex(revive, r'(?s)npuep_pf_state_more\(&tup\[1\], &st\);.*if \(st\.divert\) \{\n\t\t'
                                 r'sc->flow_divert_kept\+\+;\n\t\treturn \(EACCES\);')


if __name__ == '__main__':
    unittest.main()
