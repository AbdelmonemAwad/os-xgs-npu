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
"""pf's DSCP mark through an IPsec tunnel: on the packets inside it, and on the tunnel's own header.

A mark is a rule's set-tos: OPNsense's normalization rule, or a class of os-trafficpriority. Both drivers kept
every marked connection of a tunnel with the host, and a class with a queue in the switch gives every IPv4
connection a mark, so with one none of a tunnel's connections went into hardware (#1507). On the ARMADA the
tunnel's microflow was besides written without any mark, so that lifting the refusal alone would have lost it.
And what the host handed to its coprocessor to encrypt left with a DSCP of 0 in the tunnel's own header, which
is all a switch or a provider sees of it: the drivers wrote it so.

What is held here: which connections a mark keeps with the host - in hardware a tunnel's own header has a DSCP of
0, so one marked 0 goes and one with another mark stays; that a mark of 0 is a mark, and is written - a sender's
own DSCP is what a class's rule clears; that the microflow of a tunnel's direction carries the mark of that
direction, beside the association; and that the header the host writes around a packet has the packet's DSCP, no
ECN bits and an id of its own, over IPv4 and IPv6. The lines are cut out of both drivers and compiled with
stand-ins, every warning fatal. And that neither driver asks for a setting of the kernel's IPsec module without
declaring that module: one that does is not loaded, and the appliance has no front port.

Regression tests for: #1552

    python3 tools/test-dscp-tunnel.py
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


HEADER = read('contrib/octep/octep.h')
DP = read('contrib/octep/octep_dp.c')
OCTEP_IPSEC = read('contrib/octep/octep_ipsec.c')
RPC = read('contrib/octep/octep_rpc.c')
NPUEP_H = read('contrib/npuep/npuep.h')
FLOW_H = read('contrib/npuep/npuflow.h')
IPSEC_H = read('contrib/npuep/npuipsec.h')
FLOW = read('contrib/npuep/npuflow.c')
IPSEC = read('contrib/npuep/npuipsec.c')


def one(pattern, text, what):
    """What the pattern finds in the text, which must be there once."""
    found = re.findall(pattern, text, re.S | re.M)
    if len(found) != 1:
        raise AssertionError('%s: found %d times' % (what, len(found)))
    return found[0]


def function(text, name):
    return one(r'^(?:static )?(?:__inline )?[\w ]+\*?\n%s\([^;{]*?\)\n\{.*?^\}\n' % re.escape(name), text, name)


def struct(text, name):
    return one(r'^struct %s \{.*?^\};\n' % re.escape(name), text, 'struct ' + name)


def struct_of(text, name, code, also=''):
    """The structure with only those of its fields the code names, each declared as it is there."""
    body = struct(text, name)
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.S)
    lines = [one(r'^\t[A-Za-z][^;/*\n]*?[\s*]%s(?:\[[^\n;]*\])?[;,]' % re.escape(f), body, name + '.' + f)
             for f in sorted(set(re.findall(r'\bsc->(\w+)', code)))]
    return 'struct %s {\n%s\n%s};\n' % (name, '\n'.join(re.sub(r',$', ';', line) for line in lines), also)


def constant(text, name):
    return one(r'^#[ \t]*define[ \t]+%s[ \t][^\n]*' % re.escape(name), text, name).split('/*')[0] + '\n'


def decision(text, maker, within):
    """The maker's own lines: from where it asks pf for the mark to the end of its refusal, and what it says of
    the mark of a connection that leaves encrypted, where it stands within a tunnel's own branch or not."""
    body = function(text, maker)
    plain = one(r'^\tdscp\[0\] = dscp\[1\] = 0;\n.*?^\t\}\n', body, maker + ', the mark')
    tunnel = one(r'^(\t+)if \(([^;{]*?\(dscp\[[^\n]*?\] & 0x3f\) != 0[^;{]*?)\) \{\n(.*?)^\1\}\n', body,
                 maker + ', the mark of a tunnel')
    return plain + '\tif (%s(%s)) {\n%s\t}\n' % (within, tunnel[1], tunnel[2])


TOP = r'''
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#undef	__unused
#define	__unused	__attribute__((unused))
#define	CHECK(c, what)	do { if (!(c)) { printf("line %d: %s\n", __LINE__, what); wrong = 1; } } while (0)
static int wrong;
struct sbuf { char text[400]; };
static struct sbuf SB __unused;
#define	sbuf_cat(s, t)		(void)snprintf((s)->text, sizeof((s)->text), "%s", t)
#define	sbuf_printf(s, ...)	(void)snprintf((s)->text, sizeof((s)->text), __VA_ARGS__)
'''

DECIDE = r'''
static int found;
static uint16_t marks[2];
struct tuple;
static int @SCAN@(const struct tuple *t __unused, uint16_t d[2]) { d[0] = marks[0]; d[1] = marks[1]; return (found); }
static struct @SOFTC@ SC;
static int through;			/* a tunnel carries the connection; -1: a policy covers it, and no tunnel is held */
static int leaves;			/* the direction that leaves encrypted */
static uint16_t given[2];

static int
decide(struct @SOFTC@ *sc, uint8_t af)
{
	struct { uint8_t af; } st __unused = { af };
	struct { struct { uint8_t af; } tuple; } c __unused = { { af } };
	const struct tuple *tup = NULL;
	struct { int enc_dir; } fi __unused = { leaves };
	struct sbuf *sb = &SB;
	int tos_marked, ipsec __unused = through, d __unused = leaves;
	uint16_t dscp[2];

	SB.text[0] = '\0';
@LINES@
	given[0] = dscp[0];
	given[1] = dscp[1];
	return (0);
}

static void
go(const char *what, uint8_t af, int tunnel, int pf, uint16_t a, uint16_t b, int kept)
{
	uint64_t before = SC.@KEPT@;
	int r;

	through = tunnel;
	found = pf;
	marks[0] = a;
	marks[1] = b;
	given[0] = given[1] = 0xffff;
	r = decide(&SC, af);
	CHECK(r == (kept ? EACCES : 0), what);
	CHECK(SC.@KEPT@ == before + (uint64_t)kept, what);
	CHECK((SB.text[0] != '\0') == kept, what);
	if (!kept)
		CHECK(SC.@ON@ == 0 ? given[0] == 0 && given[1] == 0 : given[0] == a && given[1] == b, what);
}

int
main(void)
{
	int t;

	for (t = -1; t < 2; t++) {
		SC.@ON@ = 1;
		go("no mark: made", AF_INET, t, 0, 0, 0, 0);
		go("no mark on IPv6: made", AF_INET6, t, 0, 0, 0, 0);
		go("0 both ways is a mark, and is written", AF_INET, t, 1, 0x100, 0x100, 0);
		go("a mark on IPv6: the host's", AF_INET6, t, 1, 0x12e, 0x12e, 1);
		go("a mark that sets the ECN bits: the host's", AF_INET, t, -1, 0, 0, 1);
		if (t <= 0)
			go("EF one way, 0 the other: made, each with its own", AF_INET, t, 1, 0x12e, 0x100, 0);
	}
	for (leaves = 0; leaves < 2; leaves++) {
		SC.@ON@ = 1;
		go("EF where it leaves encrypted: the host's", AF_INET, 1, 1, leaves == 0 ? 0x12e : 0x100,
			leaves == 0 ? 0x100 : 0x12e, 1);
		go("the lowest DSCP there is, too", AF_INET, 1, 1, 0x101, 0x101, 1);
		go("EF the other way alone: made, each with its own", AF_INET, 1, 1, leaves == 0 ? 0x100 : 0x12e,
			leaves == 0 ? 0x12e : 0x100, 0);
		SC.@ON@ = 2;
		go("asked for with 2: made with EF all the same", AF_INET, 1, 1, 0x12e, 0x12e, 0);
		go("and with a mark of 0", AF_INET, 1, 1, 0x100, 0x100, 0);
	}
@MORE@
	SC.@ON@ = 0;
	for (t = -1; t < 2; t++) {
		go("the setting off: nobody asks pf", AF_INET6, t, 1, 0x12e, 0x12e, 0);
		go("nor for IPv4", AF_INET, t, -1, 0x12e, 0x12e, 0);
	}
	return (wrong);
}
'''


def decides(text, maker, header, softc, scan, kept, on, within, more=''):
    """The program that asks the maker's lines about every kind of connection."""
    lines = decision(text, maker, within)
    out = TOP + struct_of(header, softc, lines) + DECIDE
    for name, value in (('SCAN', scan), ('SOFTC', softc), ('KEPT', kept), ('ON', on), ('MORE', more), ('LINES', lines)):
        out = out.replace('@%s@' % name, value)
    return out


ENVELOPE = r'''
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/ip.h>
#include <netinet/ip6.h>
#include <stdlib.h>
typedef unsigned int u_int;
typedef char *caddr_t;
#define	ETHER_ADDR_LEN	6
#define	ETHER_HDR_LEN	14
#define	ETHERTYPE_IP	0x0800
#define	ETHERTYPE_IPV6	0x86dd
#define	IPV6_VERSION	0x60
#define	IPV6_DEFHLIM	64
#ifndef	IPTOS_ECN_MASK
#define	IPTOS_ECN_MASK	0x03
#endif
typedef int bool;
#define	false	0
/* The kernel's own way to an id, and what the driver is to ask it for: net.inet.ipsec.random_id, or 0. */
static int asked;
static uint16_t next_id = 0xfff0;
static void ip_fillid(struct ip *ip, bool at_random)
{ CHECK(at_random == asked, "the setting's word on it"); ip->ip_id = htons(next_id++); }
static inline void be16enc(void *p, uint16_t v) { uint8_t *b = p; b[0] = (uint8_t)(v >> 8); b[1] = (uint8_t)v; }
static void arc4rand(void *p, unsigned n, int reseed __unused) { memset(p, 0x5a, n); }
static uint16_t
in_cksum_hdr(const struct ip *h)
{
	uint16_t w[10];
	uint32_t sum = 0;
	int i;

	memcpy(w, h, sizeof(w));
	for (i = 0; i < 10; i++)
		sum += w[i];
	while (sum >> 16)
		sum = (sum & 0xffff) + (sum >> 16);
	return ((uint16_t)~sum);
}
struct mbuf { uint8_t *m_data; int m_len; struct { int len; } m_pkthdr; };
#define	mtod(m, t)	((t)(m)->m_data)
static void m_copydata(const struct mbuf *m, int off, int len, caddr_t to)
{ CHECK(off + len <= m->m_len, "read past the packet"); memcpy(to, m->m_data + off, (size_t)len); }
'''

ENVELOPES = r'''
/* One packet of the family and TOS byte given, laid out for the tunnel: what its outer header says. */
static void
lay(int v6out, int v6in, int natt, int cbc, uint8_t tos)
{
	static uint32_t id, frames;
	uint8_t pkt[200], f[600], *o = f + ETHER_HDR_LEN;
	struct mbuf m = { pkt, sizeof(pkt), { sizeof(pkt) } };
	struct ip oip;
	uint32_t n, want = tos & 0xfcu;

	memset(pkt, 0x11, sizeof(pkt));
	if (v6in) {
		pkt[0] = (uint8_t)(0x60 | (tos >> 4));
		pkt[1] = (uint8_t)((tos << 4) | 0x0a);		/* the flow label's own bits beside it */
	} else {
		pkt[0] = 0x45;
		pkt[1] = tos;
	}
	memset(f, 0xee, sizeof(f));
	asked = FOLLOWS ? natt : 0;
	n = envelope(f, &m, v6out, v6in, natt, cbc);
	CHECK(n > sizeof(pkt) + 40 && n <= sizeof(f), "a whole envelope");
	if (v6out) {
		CHECK((((uint32_t)o[0] << 8 | o[1]) >> 4) == (0x600 | want), "version 6 and the packet's DSCP, no ECN");
		CHECK((o[1] & 0x0f) == 0 && o[2] == 0 && o[3] == 0, "no flow label");
		CHECK(o[6] == (natt ? IPPROTO_UDP : IPPROTO_ESP) && o[7] == 64, "what follows, and the hop limit");
		CHECK((uint32_t)(o[4] << 8 | o[5]) == n - ETHER_HDR_LEN - 40, "its length");
		return;
	}
	memcpy(&oip, o, sizeof(oip));
	CHECK(o[0] == 0x45 && o[1] == want, "the packet's DSCP, no ECN");
	CHECK(in_cksum_hdr(&oip) == 0, "the checksum covers it");
	CHECK(oip.ip_off == 0 && oip.ip_ttl == 64 && oip.ip_p == (natt ? IPPROTO_UDP : IPPROTO_ESP), "the rest of it");
	CHECK(ntohs(oip.ip_len) == n - ETHER_HDR_LEN, "its length");
	CHECK(frames++ == 0 || ntohs(oip.ip_id) == (uint16_t)(id + 1), "the id the kernel gave this frame");
	id = ntohs(oip.ip_id);
}

int
main(void)
{
	int k, tos;

	for (k = 0; k < 16; k++)
		for (tos = 0; tos < 256; tos++)
			lay(k & 1, k >> 1 & 1, k >> 2 & 1, k >> 3 & 1, (uint8_t)tos);
	return (wrong);
}
'''

OCTEON_LAYS = r'''
static uint32_t
envelope(uint8_t *f, struct mbuf *m, int v6out, int v6in, int natt, int cbc)
{
	struct octep_esp_tx t;
	uint32_t inner = (uint32_t)m->m_pkthdr.len, pad;

	memset(&t, 0, sizeof(t));
	t.v6 = (uint8_t)v6out;
	t.nexthdr = v6in ? IPPROTO_IPV6 : IPPROTO_IPIP;
	t.natt = (uint8_t)natt;
	t.cbc = (uint8_t)cbc;
	t.ivlen = cbc ? 16 : 8;
	t.icvlen = 16;
	t.blk = cbc ? 16 : 4;
	pad = (t.blk - ((inner + 2) % t.blk)) % t.blk;
	octep_ipsec_envelope(f, &t, m, inner, pad);
	return (ETHER_HDR_LEN + (v6out ? 40 : 20) + (natt ? 8 : 0) + OCTEP_ESP_HDRLEN + t.ivlen + inner + pad + 2 + t.icvlen);
}
'''

ARMADA_LAYS = r'''
#define	M_NOWAIT	1
#define	MT_DATA		1
#define	M_PKTHDR	2
#define	MCLBYTES	2048
#define	MJUMPAGESIZE	4096
#define	MJUM9BYTES	9216
#define	MJUM16BYTES	16384
struct m_tag { struct m_tag *next; };
struct npuipsec_tx_tag { struct m_tag tag; uint32_t handle; uint16_t mtu; };
struct npuep_nhop { uint8_t dmac[6], smac[6]; uint32_t mtu; };
static uint8_t frame[MJUM16BYTES];
static struct mbuf got;
static struct npuipsec_tx_tag its;
static struct mbuf *m_getjcl(int how __unused, int type __unused, int flags __unused, int size)
{ CHECK(size == MCLBYTES, "the cluster"); got.m_data = frame; return (&got); }
static struct m_tag *m_tag_alloc(uint32_t cookie __unused, int type __unused, int len __unused, int how __unused)
{ return (&its.tag); }
static void m_tag_prepend(struct mbuf *m __unused, struct m_tag *t __unused) { }
static void m_freem(struct mbuf *m __unused) { }
static uint64_t npuipsec_tx_toobig, npuipsec_tx_nobuf, npuipsec_tx_natt;
'''

ARMADA_LAYS_IT = r'''
static uint32_t
envelope(uint8_t *f, struct mbuf *m, int v6out, int v6in, int natt, int cbc)
{
	static const struct npuep_nhop nh = { { 2, 0, 0, 0, 0, 1 }, { 2, 0, 0, 0, 0, 2 }, 1500 };
	struct npuipsec_tx t;
	struct mbuf *n;
	int err = 0;

	memset(&t, 0, sizeof(t));
	t.handle = 5;
	t.v6 = (uint8_t)v6out;
	t.nexthdr = v6in ? IPPROTO_IPV6 : IPPROTO_IPIP;
	t.natt = (uint8_t)natt;
	t.cbc = (uint8_t)cbc;
	t.ivlen = cbc ? 16 : 8;
	t.icvlen = 16;
	t.blk = cbc ? 16 : 4;
	n = npuipsec_wrap(&t, &nh, m, &err);
	CHECK(n != NULL && err == 0 && its.handle == 5, "wrapped, for its association");
	if (n == NULL)
		return (0);
	memcpy(f, n->m_data, (size_t)n->m_len);
	return ((uint32_t)n->m_len);
}
'''


def octeon_envelope():
    return (TOP + '#define FOLLOWS 1\n#define V_ip4_ipsec_random_id asked\n' + ENVELOPE + constant(OCTEP_IPSEC, 'OCTEP_ESP_HDRLEN') + constant(OCTEP_IPSEC, 'OCTEP_NATT_UDPLEN') +
            struct(HEADER, 'octep_esp_tx') + function(OCTEP_IPSEC, 'octep_ipsec_outer_tos') +
            function(OCTEP_IPSEC, 'octep_ipsec_envelope') + OCTEON_LAYS + ENVELOPES)


def armada_envelope():
    return (TOP + '#define FOLLOWS 0\n' + ENVELOPE + ARMADA_LAYS + ''.join(constant(IPSEC, 'NPUIPSEC_' + n) for n in ('ESP_HDRLEN', 'NATT_UDPLEN')) +
            constant(IPSEC_H, 'NPUIPSEC_MTAG_COOKIE') + constant(IPSEC_H, 'NPUIPSEC_MTAG_TX') + struct(IPSEC, 'npuipsec_tx') +
            function(IPSEC, 'npuipsec_inner_max') + function(IPSEC, 'npuipsec_outer_tos') + function(IPSEC, 'npuipsec_wrap') +
            ARMADA_LAYS_IT + ENVELOPES)


ARMADA = r'''
#define	ETHERTYPE_IP	0x0800
struct mtx { int held; };
#define	mtx_lock(m)	do { CHECK(!(m)->held, "taken twice"); (m)->held = 1; } while (0)
#define	mtx_unlock(m)	do { CHECK((m)->held, "let go twice"); (m)->held = 0; } while (0)
#define	FLOW_LOCK(sc)	mtx_lock(&(sc)->mtx)
#define	FLOW_UNLOCK(sc)	mtx_unlock(&(sc)->mtx)
static int ticks = 5000;
static inline void le32enc(void *p, uint32_t v)
{ uint8_t *b = p; b[0] = (uint8_t)v; b[1] = (uint8_t)(v >> 8); b[2] = (uint8_t)(v >> 16); b[3] = (uint8_t)(v >> 24); }
static inline uint32_t le32dec(const void *p)
{ const uint8_t *b = p; return (b[0] | (uint32_t)b[1] << 8 | (uint32_t)b[2] << 16 | (uint32_t)b[3] << 24); }
'''

ARMADA_STANDINS = r'''
static struct npuflow_conn table[4];
static struct npuflow_softc SC;
static uint8_t sent[NPURPC_FLOW_REQ_LEN];
static int sends;
static int npuep_nhop_resolve(uint32_t dst __unused, int port, struct npuep_nhop *nh)
{ memset(nh, 0, sizeof(*nh)); nh->port = port; return (0); }
static int npuflow_conn_find(struct npuflow_softc *sc __unused, const struct npuep_pf_tuple *t __unused) { return (-1); }
static int npuflow_conn_alloc(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2] __unused, int d __unused,
    const struct npuep_pf_state *st __unused)
{ memset(&sc->conn[1], 0, sizeof(sc->conn[1])); sc->conn[1].used = 1; sc->conn[1].conn_rev = 7; return (1); }
static void npuflow_conn_free(struct npuflow_softc *sc, int i) { sc->conn[i].used = 0; }
static int npuflow_nhop_get(struct npuflow_softc *sc __unused, const struct npuep_nhop *nh __unused,
    uint16_t etype __unused, uint8_t *rev, int *fresh) { *rev = 5; *fresh = 1; return (3); }
static void npuflow_nhop_put(struct npuflow_softc *sc __unused, int i __unused) { }
static int npuflow_nhop_program(uint32_t i __unused, uint8_t rev __unused, const struct npuep_nhop *nh __unused,
    uint16_t etype __unused) { return (0); }
static int npuipsec_flow_live(const struct npuipsec_flow *fi __unused) { return (1); }
static void npuflow_req_conn(uint8_t *req __unused, uint32_t ci __unused, uint32_t rev __unused,
    const struct npuep_pf_state *st __unused, const uint8_t *tcp __unused, uint32_t verdict __unused,
    uint16_t luid __unused) { }
static int npurpc_send(uint8_t cmd, const void *p, int n, void *r __unused, int rn __unused, int *rc)
{ CHECK(cmd == RPC_CMD_FLOW_CREATE_FP && n == (int)sizeof(sent), "what is sent"); memcpy(sent, p, sizeof(sent));
  sends++; *rc = 0; return (0); }
static int npuep_pf_mark_sloppy(const struct npuep_pf_tuple *t __unused) { return (1); }
'''

ARMADA_MAIN = r'''
int
main(void)
{
	static const uint16_t mark[] = { 0, 0x100, 0x12e, 0x13f };
	static const uint8_t none[32];
	struct npuep_flow_cand c;
	struct npuep_pf_state st;
	struct npuep_pf_tuple tup[2];
	struct npuipsec_flow fi;
	const uint8_t *m[2] = { sent + NPURPC_FLOW_OFF_MFLOW_O, sent + NPURPC_FLOW_OFF_MFLOW_R };
	unsigned i;
	int d;

	memset(&c, 0, sizeof(c));
	memset(&st, 0, sizeof(st));
	memset(tup, 0, sizeof(tup));
	memset(&fi, 0, sizeof(fi));
	c.id = 0x1234;
	c.rev = 9;
	fi.handle = 5;
	fi.rev = 2;
	fi.port = 6;
	SC.conn = table;
	for (d = 0; d < 2; d++)
		for (i = 0; i < sizeof(mark) / sizeof(mark[0]); i++) {
			fi.enc_dir = d;
			memset(sent, 0xee, sizeof(sent));
			sends = 0;
			CHECK(npuflow_make_tunnel(&SC, &c, &st, tup, &fi, mark[i], &SB) == 0, "made");
			CHECK(sends == 1 && SC.mtx.held == 0, "sent once, and no lock is left");
			CHECK((le32dec(m[d]) & 0x01ffffffu) == 0x1234, "the direction that leaves encrypted");
			CHECK((le32dec(m[d] + 4) & 0xffff) == 5, "with its association");
			CHECK((le32dec(m[d] + 8) >> 16 & 0xff) == (mark[i] & 0xffu), "the value the fast path writes");
			CHECK((le32dec(m[d] + 8) >> 24 & 1) == (uint32_t)(mark[i] >> 8), "and that it writes it: 0 is a mark");
			CHECK(memcmp(m[d ^ 1], none, 32) == 0, "nothing for the other direction");
		}
	return (wrong);
}
'''


def armada():
    maker = function(FLOW, 'npuflow_make_tunnel')
    used = sorted(set(re.findall(r'\bc->(\w+)|\bconn\[ci\]\.(\w+)', maker)))
    names = {b for _, b in used if b}
    conn = struct(FLOW, 'npuflow_conn')
    fields = [one(r'^\t[A-Za-z][^;/*\n]*?[\s*]%s(?:\[[^\n;]*\])?[;,]' % re.escape(f), conn, 'npuflow_conn.' + f)
              for f in sorted(names | {'used'})]
    constants = ''.join(constant(NPUEP_H, n) for n in sorted(set(re.findall(
        r'\b(?:NPURPC|RPC)_\w+', maker + function(FLOW, 'npuflow_put_mflow')))) if n != 'NPURPC_FLOW_REQ_LEN')
    return (TOP + ARMADA + constant(NPUEP_H, 'NPURPC_FLOW_REQ_LEN') + constants + constant(FLOW, 'NPUFLOW_MFLOW_TO') +
            struct(FLOW_H, 'npuep_pf_tuple') + struct(FLOW_H, 'npuep_pf_state') + struct(FLOW_H, 'npuep_nhop') +
            struct(FLOW_H, 'npuep_tcp_seg') + struct(FLOW_H, 'npuep_flow_far') + struct(FLOW_H, 'npuep_flow_cand') +
            struct(IPSEC_H, 'npuipsec_flow') +
            'struct npuflow_conn {\n%s\n};\n' % '\n'.join(re.sub(r',$', ';', f) for f in fields) +
            struct_of(FLOW, 'npuflow_softc', maker, '\tstruct mtx mtx;\n') + ARMADA_STANDINS +
            function(FLOW, 'npuflow_put_mflow') + maker + ARMADA_MAIN)


@unittest.skipUnless(CC, 'no C compiler here')
class TheMark(unittest.TestCase):

    def runs(self, program):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'dscp.c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(program)
            built = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                                    '-o', path[:-2], path], capture_output=True, text=True, check=False)
            self.assertEqual(built.returncode, 0, built.stderr)
            done = subprocess.run([path[:-2]], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, ''), done.stdout)

    def test_which_connections_it_keeps_with_the_host_on_the_octeon_tx(self):
        self.runs(decides(DP, 'octep_dp_flow_make', HEADER, 'octep_softc', 'octep_pf_tos_scan', 'dp_flow_dscp_kept',
                          'dp_dscp_pf', ''))

    def test_which_connections_it_keeps_with_the_host_on_the_armada(self):
        self.runs(decides(FLOW, 'npuflow_make', FLOW, 'npuflow_softc', 'npuep_pf_tos_scan', 'flow_dscp_kept',
                          'dscp_pf', 'through > 0 && ', '\tSC.dscp_pf = 2;\n\tgo("2: IPv6 made with its mark too", '
                          'AF_INET6, 0, 1, 0x12e, 0x100, 0);'))

    def test_a_tunnels_microflow_carries_it_on_the_armada(self):
        self.runs(armada())

    def test_the_header_the_host_writes_has_the_packets_dscp_on_the_octeon_tx(self):
        self.runs(octeon_envelope())

    def test_the_header_the_host_writes_has_the_packets_dscp_on_the_armada(self):
        self.runs(armada_envelope())


class WhereItGoes(unittest.TestCase):

    def test_the_armada_hands_on_the_mark_of_the_direction_that_leaves_encrypted(self):
        make = function(FLOW, 'npuflow_make')
        self.assertEqual(re.findall(r'npuflow_make_tunnel\(([^;]*)\);', make), ['sc, &c, &st, tup, &fi, dscp[d], sb'])
        self.assertRegex(make, r'if \(r == 1 && fi\.enc_dir == d && [^{]*\{\n\t+if \(\(dscp\[d\] & 0x3f\) != 0')

    def test_the_octeon_tx_writes_it_whatever_carries_the_connection(self):
        """Its two directions are written by one function, a tunnel's as any other's."""
        stage = function(RPC, 'octep_rpc_stage_mflow')
        self.assertRegex(stage, r'sc->rpc_mflow_dscp = sc->dp_mflow_dscp_on \? [^;]*:\s*m->dscp;')
        self.assertEqual(len(re.findall(r'\bipsec\b', stage)), 1)
        self.assertIn('((sc->rpc_mflow_dscp & 0xffu) << 16) | (((sc->rpc_mflow_dscp >> 8) & 1u) << 24)', RPC)
        make = function(DP, 'octep_dp_flow_make')
        for d in ('ORIGINAL', 'REPLY'):
            self.assertIn('c->mf[OCTEP_CONN_DIR_%s].dscp = dscp[OCTEP_CONN_DIR_%s];' % (d, d), make)


# The settings and counters that ipsec.ko defines and the kernel does not (nm of the two, OPNsense 26.7.11's).
OF_IPSEC_KO = '''ah_cleartos ah_enable ahstat async_crypto check_policy_history crypto_support def_policy
    esp_ctr_compatibility esp_enable espstat ip4_ah_net_deflev ip4_ah_trans_deflev ip4_esp_net_deflev
    ip4_esp_trans_deflev ip4_filtertunnel ip4_ipsec_dfbit ip4_ipsec_ecn ip4_ipsec_min_pmtu ip4_ipsec_random_id
    ip6_ah_net_deflev ip6_ah_trans_deflev ip6_esp_net_deflev ip6_esp_trans_deflev ip6_filtertunnel ip6_ipsec_ecn
    ipcomp_enable ipcompstat ipsec4_srchtbl ipsec4stat ipsec6_srchtbl ipsec6stat ipsec_cloner ipsec_idhtbl
    natt_cksum_policy'''.split()


class WhatItAsksFor(unittest.TestCase):
    """The kernel's linker looks for a module's symbols in the kernel and in the modules it declares (MODULE_DEPEND),
    not in one that is merely loaded, and a module with one it has not found is refused."""

    def names(self, driver):
        """The settings of ipsec.ko the driver's code names, and whether it declares that module."""
        folder = os.path.join(ROOT, 'contrib', driver)
        named, declares = set(), False
        for name in sorted(os.listdir(folder)):
            if name.endswith(('.c', '.h')):
                code = re.sub(r'/\*.*?\*/', ' ', read('contrib/%s/%s' % (driver, name)), flags=re.S)
                named |= set(re.findall(r'\bV_(%s)\b' % '|'.join(OF_IPSEC_KO), code))
                declares = declares or bool(re.search(r'^MODULE_DEPEND\(%s, ipsec, ' % driver, code, re.M))
        return named, declares

    def test_a_setting_of_the_ipsec_module_only_where_the_driver_declares_it(self):
        self.assertEqual(self.names('octep'), ({'ip4_ipsec_random_id'}, True))
        self.assertEqual(self.names('npuep'), (set(), False))


if __name__ == '__main__':
    unittest.main()
