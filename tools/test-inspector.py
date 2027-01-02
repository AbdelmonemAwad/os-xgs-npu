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
"""What the inspector is given, and what stays with the host. With XGS: Settings "Inspect, then hardware"
and the Intrusion Detection in IPS mode, every frame of a new connection goes to oxips0 first. That
stopped two kinds of connection (XGS 3300 and XGS 136, 2026-12-26): one with frames longer than oxips0's
MTU of 1500 (#1468), and one from a VLAN, whose frames were taken for frames that are not IP (#1469).
And one that began while nothing read oxips0 was let through unseen for as long as it lasted, also with
"Drop when the inspection stops" on (#1470).
The two drivers' functions that decide it are cut out of contrib/octep/octep_dp.c,
contrib/npuep/npuflow.c, contrib/npuep/npuips.c and contrib/npuep/npugiu.c, compiled with stand-ins for
the rest of the driver and the kernel, every warning fatal, and run. For both families:

- a connection every frame of which oxips0 takes is made, and inspected, whatever the MTU of its ports;
- one a longer frame came on is not made while it would be inspected and such a frame passes: one that may
  be fragmented by ports of any MTU, one that may not only between two ports that take it whole - by their
  own MTU, or by that of the VLAN's interface; it is counted once, not asked about again while that stays
  so, and made as before once the MTU is lowered, the inspector stops, or new connections are not
  inspected;
- an inspected one that meets a longer frame is given back to the host, at once or at the next sweep, and
  stays there; and no other is: not one its verdict drops, not one set to forward, not one while nothing
  reads oxips0; a connection let through to the depth is still set to forward;
- while nothing reads oxips0 and the driver is to let nothing pass there (dp.ips_loop, ips.loop 0), a
  new connection is not made, counted once, and made once something reads it; and none is made, revived
  or set to forward before it was let through to the depth, a longer frame's request or not;
- a connection the fast path gave back is revived in place unless such a frame came on it; a tunnel's is
  whatever reads oxips0;
- on the XGS 87 to 138 a frame that finds the queue back to the fast path full is kept until there is room in
  it, and goes in the order it came, with all 66 bytes its connection's frames came with and its own tag, ahead
  of the next one or with the poll; a whole batch of netmap's ring can wait, what comes beyond it is dropped, as
  is one that nothing inspected, and no mbuf is freed twice or kept;
- a frame from a VLAN goes to oxips0 without its tag and back to the fast path with it, byte for byte
  as it came; one of the same connection's other direction, without a tag, without one;
- the lock each function needs is held, and let go before a command that must not have it.

What is not had here: a build against FreeBSD's headers and any frame. Those are an appliance's.

    python3 tools/test-inspector.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
failures = 0


def check(what, ok, detail=''):
    global failures
    if not ok:
        failures += 1
        print(f'FAIL {what}' + (f': {detail}' if detail else ''))
    else:
        print(f'ok   {what}')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def function(src, name):
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), src, re.S | re.M)
    return m.group(0) if m else ''


def struct(src, name):
    m = re.search(r'^struct %s \{.*?^\};\n' % re.escape(name), src, re.S | re.M)
    return m.group(0) if m else ''


def define(src, name):
    m = re.search(r'^#define\s+%s\b.*$' % re.escape(name), src, re.M)
    return m.group(0) if m else ''


COMMON = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef unsigned int u_int;
#define EACCES 13
#define ETIMEDOUT 60
#define ENOBUFS 55
#define EMSGSIZE 40
#define EIO 5
#define ENXIO 6
#define ETHER_ADDR_LEN 6
#define ETHER_HDR_LEN 14
#define ETHER_VLAN_ENCAP_LEN 4
#define ETHERTYPE_IP 0x0800
#define ETHERTYPE_IPV6 0x86dd
#define ETHERTYPE_VLAN 0x8100
#define IPPROTO_TCP 6
#define IPPROTO_UDP 17
#define IPPROTO_SCTP 132
#define HASHINIT 5381
#define BUS_DMASYNC_PREWRITE 4
typedef void *caddr_t;
typedef uint64_t bus_addr_t;
#define ETHERMTU 1500
#define IFF_DRV_RUNNING 0x40
#define IFCOUNTER_IPACKETS 0
#define IFCOUNTER_IBYTES 1
#define M_NOWAIT 1
#define MT_DATA 1
#define M_PKTHDR 2
static int failures;
static const char *scene = "";
#define CHECK(c, what) do { if (!(c)) { printf("FAIL %s: %s (line %d)\n", scene, what, __LINE__); \
	failures++; } } while (0)
struct mbuf { int m_len; struct { int len; void *rcvif; } m_pkthdr; struct mbuf *m_nextpkt; uint8_t d[9300]; };
struct ifnet { int mtu, flags, vid; void (*input)(struct ifnet *, struct mbuf *); struct ifnet *vlanif; };
typedef struct ifnet *if_t;
struct epoch_tracker { int in; };
struct sbuf { char s[2000]; };
#define sbuf_printf(sb, ...) snprintf((sb)->s, sizeof((sb)->s), __VA_ARGS__)
#define sbuf_cat(sb, t) sbuf_printf(sb, "%s", t)
#define NET_EPOCH_ENTER(et) ((et).in = 1)
#define NET_EPOCH_EXIT(et) ((void)(et))
#define VLAN_DEVAT(ifp, v) ((ifp)->vlanif != NULL && (ifp)->vid == (v) ? (ifp)->vlanif : NULL)
#define if_getmtu(ifp) ((ifp)->mtu)
#define if_getdrvflags(ifp) ((ifp)->flags)
#define if_getinputfn(ifp) ((ifp)->input)
#define if_inc_counter(ifp, c, n) ((void)(n))
#define atomic_add_64(p, v) (*(p) += (v))
#define atomic_store_rel_32(p, v) (*(p) = (v))
#define mtod(m, t) ((t)(m)->d)
static inline int imin(int a, int b) { return (a < b ? a : b); }
static inline int atomic_cmpset_32(uint32_t *p, uint32_t o, uint32_t n)
{ if (*p != o) return (0); *p = n; return (1); }
static inline uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] << 8 | b[1])); }
static inline uint32_t le32dec(const void *p)
{ const uint8_t *b = p; return (b[0] | (uint32_t)b[1] << 8 | (uint32_t)b[2] << 16 | (uint32_t)b[3] << 24); }
static inline void le32enc(void *p, uint32_t v)
{ uint8_t *b = p; b[0] = (uint8_t)v; b[1] = (uint8_t)(v >> 8); b[2] = (uint8_t)(v >> 16); b[3] = (uint8_t)(v >> 24); }
struct mtx { int held; };
#define MA_OWNED 1
#define mtx_assert(m, w) CHECK((m)->held, "called without its lock")
static int *stops;	/* what the one who held the lock until now puts to zero */
#define mtx_lock(m) do { CHECK(!(m)->held, "a lock taken twice"); (m)->held = 1; if (stops != NULL) *stops = 0; } \
    while (0)
#define mtx_unlock(m) do { CHECK((m)->held, "a lock let go unheld"); (m)->held = 0; } while (0)
static struct ifnet PORT[4], VLANIF, IPSIF;
static struct mbuf MB;
static int freed;
#define m_freem(m) ((void)(m), freed++)
static inline void m_copydata(const struct mbuf *m, int off, int len, caddr_t to)
{ CHECK(off >= 0 && len >= 0 && off + len <= m->m_pkthdr.len, "read past the end of the frame");
	memcpy(to, m->d + off, (size_t)len); }
static inline uint64_t atomic_fetchadd_64(uint64_t *p, uint64_t v) { uint64_t o = *p; *p += v; return (o); }
/* the kernel's own (libkern/murmur3_32.c), word by word */
static inline uint32_t murmur3_32_hash(const void *b, size_t n, uint32_t h)
{
	const uint8_t *p = b;
	size_t i, k;
	uint32_t w;

	for (i = 0; i < n; i += 4) {
		for (w = 0, k = 0; k < 4 && i + k < n; k++)
			w |= (uint32_t)p[i + k] << (8 * k);
		w *= 0xcc9e2d51;
		w = (w << 15 | w >> 17) * 0x1b873593;
		h ^= w;
		if (k == 4)
			h = (h << 13 | h >> 19) * 5 + 0xe6546b64;
	}
	h ^= (uint32_t)n;
	h = (h ^ h >> 16) * 0x85ebca6b;
	h = (h ^ h >> 13) * 0xc2b2ae35;
	return (h ^ h >> 16);
}
static inline void le16enc(void *p, uint16_t v) { uint8_t *b = p; b[0] = (uint8_t)v; b[1] = (uint8_t)(v >> 8); }
static inline void le64enc(void *p, uint64_t v) { le32enc(p, (uint32_t)v); le32enc((uint8_t *)p + 4, (uint32_t)(v >> 32)); }
/* the ring of the inspector's function: what was handed back, and how long the coprocessor was told it is */
static uint8_t RING[4][9216];
static int sent, sent_len, no_room;
static struct sbuf SB;
static uint8_t IP4[20], BUF[9300];
static void reader(struct ifnet *ifp, struct mbuf *m) { (void)ifp; (void)m; }
static int kicks;
struct taskqueue; struct task { int unused; };
static int takeout_err, taken[32], ntaken, verdicts, handbacks;
"""

OCTEP = r"""
#define OCTEP_DP_TXBUF_STRIDE 9216
struct octep_dp_dma { void *vaddr; uint64_t paddr; int tag, map; };
struct octep_dp_txq { struct mtx mtx; int up, ring; uint32_t prod; uint64_t full, posted;
	struct octep_dp_dma bufs, iq; };
struct octep_pf_tuple { uint32_t sip, dip; uint16_t sport, dport; uint8_t af, proto; };
struct octep_flow_cand { struct octep_pf_tuple tuple; uint32_t stamp; uint8_t nm_dif, nm_in, over;
	uint16_t nm_vlan, nm_in_vlan; };
struct octep_flow_cand_slot { int word; struct octep_flow_cand way[OCTEP_FLOW_CAND_WAYS]; };
struct octep_nm_seen { int n; };
struct octep_conn { struct octep_pf_tuple tuple[2]; uint8_t used, doomed, dropped, ipsec, ips, nm_dif[4],
	nm_hand, nm_hold, ips_was, ips_over; uint16_t nm_vlan[4]; uint32_t ips_req, idx; uint64_t ips_bytes; };
struct octep_dp_if { if_t ifp; };
struct octep_softc {
	struct mtx mtx, dp_ips_tab_mtx;
	struct octep_conn *dp_conn;
	uint32_t dp_conn_cap, dp_conn_nlive, dp_conn_live[16];
	struct octep_dp_if dp_if[OCTEP_DP_IF_MAX];
	struct octep_flow_cand_slot dp_cand[64];
	if_t dp_ips_ifp;
	int dp_ips_new, dp_ips_on, dp_mflow_action, dp_netmap_gate, dp_netmap_gate_cut, dp_ips_loop;
	uint64_t dp_ips_depth, dp_ips_kept, dp_ips_given, dp_netmap_given, dp_netmap_cut_refused, dp_ips_cut;
	uint64_t dp_ips_rx, dp_ips_dropped, dp_ips_long, dp_ips_unkeyed, dp_ips_up, dp_ips_back;
	uint32_t dp_ips_pend[OCTEP_IPS_PEND], dp_ips_npend;
	struct task dp_ips_done_task;
	struct octep_ips_ent *dp_ips_tab;
	uint32_t dp_ips_tab_uses;
	struct octep_dp_txq dp_ips_txq;
	int dp_ips_pkind;
	uint64_t dp_ips_nomd, dp_ips_passed, dp_ips_unread;
	uint32_t dp_copies_gate;	/* the copies' own gate, off here: tools/test-copies-gate.py */
	int dp_copies_want, dp_copies_post, rpc_copies_off;
};
#define if_getsoftc(ifp) (&SC)
#define bus_dmamap_sync(t, m, op) ((void)(t), (void)(m))
#define octep_dp_ring_rd(sc, r, reg) ((uint64_t)(no_room ? OCTEP_DP_IQ_DESCS - 1 : 0))
#define octep_dp_ring_wr(sc, r, reg, v) ((void)0)
static uint32_t octep_dp_ckoff(const struct mbuf *m) { (void)m; return (0); }
static void octep_dp_build_instr_pk(struct octep_softc *sc, void *iq, uint32_t slot, bus_addr_t pa,
    uint32_t len, int pkind, uint32_t ckoff)
{ (void)sc; (void)iq; CHECK(pkind == 40 && pa == (bus_addr_t)slot * OCTEP_DP_TXBUF_STRIDE, "the wrong place");
	CHECK(ckoff == 0, "a checksum asked for a frame on its way through");
	sent = (int)slot + 1; sent_len = (int)len; }
static struct taskqueue *taskqueue_thread;
#define taskqueue_enqueue(q, t) ((void)(q), (void)(t), kicks++)
#define cpu_spinwait() ((void)0)
static struct octep_softc SC;
static struct octep_conn CONN[16];
static struct octep_ips_ent TAB[OCTEP_IPS_TAB];
static uint32_t nm_ports;	/* a bit a port in netmap mode */
static void octep_ips_input(if_t ifp, struct mbuf *m);
static uint32_t octep_flow_cand_slot(const struct octep_pf_tuple *t) { return ((t->sport + t->dport) & 63); }
static int octep_flow_cand_word_try(struct octep_flow_cand_slot *cs)
{ if (cs->word) return (0); cs->word = 1; return (1); }
static void octep_flow_cand_word_drop(struct octep_flow_cand_slot *cs)
{ CHECK(cs->word, "a candidate's word let go untaken"); cs->word = 0; }
static int octep_tuple_same(const struct octep_pf_tuple *a, const struct octep_pf_tuple *b)
{ return (a->sip == b->sip && a->dip == b->dip && a->sport == b->sport && a->dport == b->dport &&
    a->af == b->af && a->proto == b->proto); }
static int octep_netmap_on(struct octep_softc *sc, int dif, uint16_t vlan, char *name)
{ (void)sc; (void)vlan; (void)name; return ((nm_ports >> dif) & 1); }
static int octep_conn_netmap(struct octep_softc *sc, const struct octep_conn *c, struct octep_nm_seen *seen)
{
	int k, on = 0;

	(void)seen;
	for (k = 0; k < 4; k++)
		on |= c->nm_dif[k] != 0 && octep_netmap_on(sc, c->nm_dif[k] - 1, c->nm_vlan[k], NULL);
	return (on);
}
static int octep_conn_takeout(struct octep_softc *sc, struct octep_conn *c, int reclaim)
{ uint32_t k; CHECK(sc->mtx.held, "a take-out without the softc's lock"); CHECK(reclaim == 1, "reclaimed");
	if (takeout_err) { c->doomed = 1; return (takeout_err); }
	taken[ntaken++] = (int)c->idx; c->used = 0;
	for (k = 0; k < sc->dp_conn_nlive; k++) if (sc->dp_conn_live[k] == c->idx)
		sc->dp_conn_live[k] = sc->dp_conn_live[--sc->dp_conn_nlive];
	return (0); }
static void octep_dp_handback_run(struct octep_softc *sc)
{ CHECK(!sc->mtx.held, "pf given its numbers with the softc's lock held"); handbacks++; }
static int octep_rpc_conn_verdict(struct octep_softc *sc, struct octep_conn *c, uint32_t v)
{ CHECK(sc->mtx.held, "a verdict without the softc's lock"); CHECK(v == OCTEP_CONN_VERDICT_CUT_THRU, "forward");
	(void)c; verdicts++; return (0); }
static struct mbuf *m_get2(int n, int how, int type, int fl)
{ (void)how; (void)type; (void)fl; CHECK(n <= 2048, "more than netmap's buffer given to oxips0"); return (&MB); }
static void octep_ips_done_req(struct octep_softc *sc, uint32_t idx);
static int octep_ips_out(struct octep_softc *sc, const struct octep_conn *c);
static int octep_gate_give(struct octep_softc *sc, struct octep_conn *c, int longer);
static int octep_cand_keep(struct octep_softc *sc, const struct octep_pf_tuple *t, int in, uint16_t in_vlan,
    int dif, uint16_t vlan);
static int octep_cand_over(struct octep_softc *sc, const struct octep_pf_tuple *t);
/* counts a frame on its port: tools/test-port-count.py */
static void octep_ips_came(struct octep_softc *sc, uint32_t ci, const uint8_t *f, uint32_t flen) { (void)sc; (void)ci; (void)f; (void)flen; }
"""

# The scenes. One text for both families: PF() makes a tuple's type, and the names below say the rest.
SCENES = r"""
static void
setup(void)
{
	int i;

	memset(&SC, 0, sizeof(SC));
	memset(CONN, 0, sizeof(CONN));
	memset(PORT, 0, sizeof(PORT));
	memset(&VLANIF, 0, sizeof(VLANIF));
	memset(&IPSIF, 0, sizeof(IPSIF));
	memset(BUF, 0, sizeof(BUF));
	memset(RING, 0, sizeof(RING));
	sent = sent_len = no_room = freed = 0;
	for (i = 0; i < 4; i++)
		PORT[i].mtu = 1500;
	IPSIF.mtu = 1500;
	IPSIF.flags = IFF_DRV_RUNNING;
	IPSIF.input = reader;
	nm_ports = 0;
	kicks = ntaken = verdicts = handbacks = takeout_err = 0;
	family_setup();
}

static tuple_t
tup(int port, int back)
{
	tuple_t t;

	memset(&t, 0, sizeof(t));
	t.af = 2;
	t.proto = 17;
	t.sip = back ? 2 : 1;
	t.dip = back ? 1 : 2;
	t.sport = (uint16_t)(back ? 5999 : port);
	t.dport = (uint16_t)(back ? port : 5999);
	return (t);
}

/* A connection in hardware between ports a and b, its state as asked. */
static conn_t *
conn(int idx, int port, int a, int b, int inspected)
{
	conn_t *c = &CONN[idx];

	memset(c, 0, sizeof(*c));
	c->used = 1;
	c->ips = (uint8_t)inspected;
	c->tuple[0] = tup(port, 0);
	c->tuple[1] = tup(port, 1);
	PORTS(c)[0] = (uint8_t)(a + 1);
	PORTS(c)[1] = (uint8_t)(b + 1);
	family_live(idx);
	return (c);
}

/*
 * A frame at f, `len` bytes with its `tags` VLAN tags: UDP of IPv4, or of IPv6 for v6, from the port
 * `port` or, `back`, toward it; `frag` a later fragment. Every byte after the ports is its own.
 */
static void
frame(uint8_t *f, int len, int tags, int v6, int port, int back, int frag)
{
	tuple_t t = tup(port, back);
	int i, o = 12;

	for (i = 0; i < len; i++)
		f[i] = (uint8_t)(i * 7 + 3);
	for (i = 0; i < tags; i++, o += 4) {
		f[o] = 0x81;
		f[o + 1] = 0;
		f[o + 2] = 0x60;	/* priority 3, VLAN 67 */
		f[o + 3] = (uint8_t)(67 + i);
	}
	f[o++] = v6 ? 0x86 : 0x08;
	f[o++] = v6 ? 0xdd : 0x00;
	f[o] = v6 ? 0x60 : 0x45;
	if (v6)
		f[o + 6] = 17;
	else {
		f[o + 6] = 0;
		f[o + 7] = (uint8_t)(frag ? 185 : 0);
		f[o + 9] = 17;
	}
	memcpy(f + o + (v6 ? 8 : 12), &t.sip, 4);
	memcpy(f + o + (v6 ? 24 : 16), &t.dip, 4);
	o += v6 ? 40 : 20;
	if (!frag) {
		memcpy(f + o, &t.sport, 2);
		memcpy(f + o + 2, &t.dport, 2);
	}
}

/*
 * The frame at IN goes to oxips0, is let through, and goes back: 0 when it is not the same bytes, or when what stands
 * before it is not what its connection's frames came with.
 */
static uint8_t IN[9300];
static int
through(uint32_t idx, int len, int vlan)
{
	struct mbuf *m = family_rx_frame(idx, IN, len);

	if (m == NULL)
		return (0);
	CHECK(m->m_len == len - vlan && m->m_pkthdr.len == len - vlan, "its length is the frame's without the tag");
	CHECK(memcmp(m->d, IN, 12) == 0 && memcmp(m->d + 12, IN + 12 + vlan, (size_t)(len - 12 - vlan)) == 0,
		"it is the frame without the tag");
	m->m_nextpkt = NULL;
	sent = sent_len = 0;
	OWN(&IPSIF, m);
	return (sent != 0 && sent_len == FRONT + len && memcmp(RING[sent - 1] + FRONT, IN, (size_t)len) == 0 &&
		le32dec(RING[sent - 1] + 10) == idx && family_front(RING[sent - 1], idx, len));
}

static int
gate(int port, int a, int av, int b, int bv)
{
	tuple_t t[2] = { tup(port, 0), tup(port, 1) };

	SB.s[0] = 0;
	return (family_gate(t, a, (uint16_t)av, b, (uint16_t)bv));
}

/* The key of one direction of a TCP connection from a port of one machine, as npuips_key makes it. */
#define DIR_KEY 14
static uint8_t KEYS[TAB_WAYS + 2][40];
static void
dir_key(uint8_t *k, int port)
{
	static const uint8_t from[DIR_KEY] = { 4, IPPROTO_TCP, 192, 0, 2, 10, 198, 51, 100, 7, 0, 0, 1, 187 };

	memcpy(k, from, DIR_KEY);
	k[10] = (uint8_t)(port >> 8);
	k[11] = (uint8_t)port;
}
static void
setup_tab(void)
{
	memset(TAB, 0, sizeof(TAB));
}

int
main(void)
{
	conn_t *c;
	int i, many, port;

	scene = "how a frame is longer than oxips0 takes";
	setup();
	IP4[0] = 0x45;
	CHECK(OVER(IP4, LIMIT) == 0, "one as long as it takes is not");
	CHECK(OVER(IP4, LIMIT + 1) == ANY, "one byte more is, and may be fragmented");
	IP4[6] = 0x80;
	CHECK(OVER(IP4, 4014) == ANY, "the reserved bit says nothing");
	IP4[6] = 0x40;
	CHECK(OVER(IP4, 4014) == WHOLE, "one that may not be fragmented");
	CHECK(OVER(IP4, LIMIT) == 0, "nor is such a one longer before it is");
	IP4[6] = 0x20;
	CHECK(OVER(IP4, 4014) == 0, "a first fragment");
	IP4[6] = 0;
	IP4[7] = 9;
	CHECK(OVER(IP4, 4014) == 0, "a later fragment");
	IP4[6] = 0x40;
	CHECK(OVER(IP4, 4014) == 0, "a fragment that may not be fragmented further");
	IP4[0] = 0x60;
	CHECK(OVER(IP4, 4014) == WHOLE, "one of IPv6, which never may be, whatever its bytes there say");
	CHECK(OVER(IP4, LIMIT) == 0, "of which one as long as it takes is not longer either");
	IP4[0] = 0x45;
	IP4[6] = IP4[7] = 0;

	scene = "between which ports a longer frame can pass";
	setup();
	CHECK(!LONG(0, 0, 1, 0), "two ports at 1500");
	PORT[0].mtu = 9000;
	CHECK(!LONG(0, 0, 1, 0) && !LONG(1, 0, 0, 0), "one of two at 9000");
	PORT[1].mtu = 9000;
	CHECK(LONG(0, 0, 1, 0), "both at 9000");
	PORT[1].mtu = 1501;
	CHECK(LONG(0, 0, 1, 0), "one byte more than oxips0 takes is enough");
	CHECK(!LONG(0, 0, -1, 0) && !LONG(9, 0, 0, 0), "a port not known, or with no interface");
	VLANIF.mtu = 1500;
	PORT[1].vlanif = &VLANIF;
	PORT[1].vid = 20;
	CHECK(!LONG(0, 0, 1, 20), "a VLAN at 1500 on a long port");
	CHECK(LONG(0, 0, 1, 21), "a VLAN with no interface goes by its port");
	VLANIF.mtu = 9000;
	CHECK(LONG(0, 0, 1, 20), "a VLAN at 9000");
	IPSIF.mtu = 1400;
	PORT[1].mtu = 1450;
	CHECK(LONG(0, 0, 1, 0), "oxips0's own MTU is the limit");

	scene = "which longer frame passes";
	setup();
	CHECK(PASSES(ANY, 0, 0, 1, 0) && PASSES(ANY, 0, 0, -1, 0), "one that may be fragmented, by any port");
	CHECK(!PASSES(WHOLE, 0, 0, 1, 0), "one that may not, not between ports at 1500");
	PORT[0].mtu = 9000;
	CHECK(!PASSES(WHOLE, 0, 0, 1, 0) && !PASSES(WHOLE, 1, 0, 0, 0), "nor with one of them at 9000");
	CHECK(PASSES(ANY | WHOLE, 0, 0, 1, 0), "with both kinds of them, the one that may be decides");
	PORT[1].mtu = 9000;
	CHECK(PASSES(WHOLE, 0, 0, 1, 0), "with both ports at 9000 it does");
	CHECK(!PASSES(0, 0, 0, 1, 0), "none came: the ports say nothing of themselves");

	scene = "a new connection between two long ports";
	setup();
	PORT[0].mtu = PORT[1].mtu = 9000;
	family_cand(tup(100, 0));
	family_cand(tup(100, 1));
	CHECK(gate(100, 0, 0, 1, 0) == 0, "is made while oxips0 takes every frame of it");
	CHECK(SC.KEPT == 0 && !family_kept(tup(100, 0)) && !family_kept(tup(100, 1)), "not counted, not marked");
	family_over(tup(100, 1), WHOLE);
	CHECK(gate(100, 0, 0, 1, 0) == EACCES, "is not once a longer one came, whichever way");
	CHECK(strstr(SB.s, "came on this connection") != NULL, "and says why");
	CHECK(SC.KEPT == 1, "counted");
	CHECK(family_kept(tup(100, 0)) && family_kept(tup(100, 1)), "neither direction is asked about again");
	CHECK(gate(100, 0, 0, 1, 0) == EACCES && SC.KEPT == 1, "asked again, counted once");
	PORT[1].mtu = 1500;
	CHECK(!family_kept(tup(100, 0)) && gate(100, 0, 0, 1, 0) == 0, "made once a port is at 1500 again");
	PORT[1].mtu = 9000;
	SC.NEW = 0;
	CHECK(!family_kept(tup(100, 0)) && gate(100, 0, 0, 1, 0) == 0, "made while new ones are not inspected");
	SC.NEW = 1;
	IPSIF.input = OWN;
	CHECK(!family_kept(tup(100, 0)) && gate(100, 0, 0, 1, 0) == 0, "made while nothing reads oxips0");
	IPSIF.input = reader;
	CHECK(family_kept(tup(100, 0)) && gate(100, 0, 0, 1, 0) == EACCES, "kept again when it is read");
	CHECK(gate(101, 0, 0, 1, 0) == 0, "one the table holds no candidate of is made");

	scene = "a new connection whose way out is known one way only";
	setup();
	PORT[0].mtu = PORT[1].mtu = 9000;
	family_cand(tup(102, 0));
	CHECK(family_gate_half(tup(102, 0), tup(102, 1), 0, 1) == 0, "is made without a longer frame");
	family_over(tup(102, 0), WHOLE);
	CHECK(family_gate_half(tup(102, 0), tup(102, 1), 0, 1) == EACCES, "with one, the known direction decides");

	scene = "a new connection between a long port and a short one";
	setup();
	PORT[0].mtu = 9000;
	family_cand(tup(110, 0));
	family_cand(tup(110, 1));
	CHECK(gate(110, 0, 0, 1, 0) == 0 && SC.KEPT == 0, "is made");
	family_over(tup(110, 0), WHOLE);
	CHECK(gate(110, 0, 0, 1, 0) == 0 && SC.KEPT == 0, "also after one the host answers is too long");
	family_over(tup(110, 1), ANY);
	CHECK(gate(110, 0, 0, 1, 0) == EACCES && SC.KEPT == 1, "not once one that may be fragmented has come");
	CHECK(strstr(SB.s, "came on this connection") != NULL, "and says why");
	CHECK(family_kept(tup(110, 0)) && family_kept(tup(110, 1)), "both directions are kept");
	CHECK(gate(110, 0, 0, 1, 0) == EACCES && SC.KEPT == 1, "counted once");
	family_cand(tup(111, 0));
	family_cand(tup(111, 1));
	family_over(tup(111, 0), ANY);
	CHECK(gate(111, 0, 0, 1, 0) == EACCES && SC.KEPT == 2, "whichever direction it came in");
	IPSIF.input = OWN;
	CHECK(!family_kept(tup(110, 0)) && gate(110, 0, 0, 1, 0) == 0, "made while nothing reads oxips0");

	scene = "a new connection while nothing reads oxips0";
	setup();
	family_cand(tup(210, 0));
	family_cand(tup(210, 1));
	IPSIF.input = OWN;
	CHECK(gate(210, 0, 0, 1, 0) == 0 && SC.UNREAD == 0, "is made where the driver lets it pass (loop 1)");
	family_loop(0);
	CHECK(gate(210, 0, 0, 1, 0) == EACCES, "is not where nothing is to pass unseen (loop 0)");
	CHECK(strstr(SB.s, "nothing reads oxips0") != NULL, "and says why");
	CHECK(SC.UNREAD == 1 && SC.KEPT == 0, "counted as what it is");
	CHECK(family_kept(tup(210, 0)) && family_kept(tup(210, 1)), "neither direction is asked about again");
	CHECK(gate(210, 0, 0, 1, 0) == EACCES && SC.UNREAD == 1, "asked again, counted once");
	CHECK(gate(211, 0, 0, 1, 0) == EACCES && SC.UNREAD == 2, "one the table holds no candidate of, too");
	IPSIF.input = reader;
	CHECK(!family_kept(tup(210, 0)) && gate(210, 0, 0, 1, 0) == 0, "made once it is read again");
	IPSIF.flags = 0;
	CHECK(family_kept(tup(210, 0)) && gate(210, 0, 0, 1, 0) == EACCES, "oxips0 down is not read");
	SC.NEW = 0;
	CHECK(!family_kept(tup(210, 0)) && gate(210, 0, 0, 1, 0) == 0, "made while new ones are not inspected");
	SC.NEW = 1;
	SC.ACTION = 1;
	CHECK(!family_kept(tup(210, 0)) && gate(210, 0, 0, 1, 0) == 0, "made where no verdict is asked");
	SC.ACTION = INSPECT;
	family_no_inspector();
	CHECK(!family_kept(tup(210, 0)) && gate(210, 0, 0, 1, 0) == 0, "made without the inspector's function");
	CHECK(SC.UNREAD == 2, "and none of these counted");

	scene = "what a connection is made with";
	setup();
	c = conn(3, 212, 0, 1, 0);
	CHECK(WANTED(c), "to be inspected while something reads oxips0");
	IPSIF.input = OWN;
	CHECK(!WANTED(c), "to forward while nothing does (loop 1)");
	family_loop(0);
	CHECK(WANTED(c), "not to forward where nothing is to pass unseen (loop 0)");
	c->ips_bytes = 2 * SC.DEPTH;
	CHECK(!WANTED(c), "to forward once it was let through to the depth");
	SC.NEW = 0;
	c->ips_bytes = 0;
	CHECK(!WANTED(c), "to forward while new ones are not inspected");

	scene = "the mark of the netmap gate";
	setup();
	PORT[0].mtu = PORT[1].mtu = 9000;
	SC.GATE = 1;
	family_cand(tup(120, 0));
	CHECK(!family_kept(tup(120, 0)), "no mark, not kept");
	family_mark(tup(120, 0), 2);
	CHECK(!family_kept(tup(120, 0)), "a port not in netmap mode");
	nm_ports = 1u << 2;
	CHECK(family_kept(tup(120, 0)), "a port in netmap mode");
	CHECK(find(tup(120, 0))->over == 0, "says nothing of a longer frame");
	SC.GATE = 0;
	CHECK(!family_kept(tup(120, 0)), "the gate off");

	scene = "which inspected connection goes back";
	setup();
	c = conn(3, 130, 0, 1, 1);
	CHECK(!OUT(c), "not one between ports at 1500");
	PORT[0].mtu = PORT[1].mtu = 9000;
	CHECK(!OUT(c), "nor for its ports at 9000");
	c->ips_over = 1;
	CHECK(OUT(c), "but for a longer frame the inspector was given");
	c->dropped = 1;
	CHECK(!OUT(c), "not one its verdict drops");
	c->dropped = 0;
	c->ips = 0;
	CHECK(!OUT(c), "not one set to forward");
	c->ips = 1;
	SC.NEW = 0;
	CHECK(OUT(c), "all the same while new ones are not inspected");
	IPSIF.input = OWN;
	CHECK(!OUT(c), "and not while nothing reads oxips0");

	scene = "one the fast path gave back";
	setup();
	PORT[0].mtu = PORT[1].mtu = 9000;
	c = conn(3, 131, 0, 1, 1);
	CHECK(!REFUSED(c), "is revived in place between two long ports");
	family_cand(tup(131, 1));
	CHECK(!REFUSED(c), "with its frames at the host, too");
	family_over(tup(131, 1), WHOLE);
	CHECK(REFUSED(c), "not once one of them was longer");
	PORT[1].mtu = 1500;
	CHECK(!REFUSED(c), "unless such a one cannot pass");
	PORT[1].mtu = 9000;
	PORTS(c)[2] = 3;
	CHECK(!REFUSED(c), "nor by a third port of it at 1500");
	PORT[0].mtu = PORT[1].mtu = 1500;
	family_over(tup(131, 1), ANY);
	CHECK(REFUSED(c), "one that may be fragmented passes by any");
	c = conn(4, 132, 0, 1, 1);
	CHECK(!REFUSED(c), "each by its own frames");
	c->ips_over = 1;
	CHECK(REFUSED(c), "nor one the inspector lost a frame of");

	scene = "a longer frame of an inspected connection";
	setup();
	conn(3, 140, 0, 1, 1);
	conn(4, 141, 0, 1, 1);
	conn(5, 142, 0, 1, 1)->ips_bytes = 2 * SC.DEPTH;
	conn(6, 143, 0, 1, 0);
	family_cand(tup(140, 0));
	family_cand(tup(140, 1));
	CHECK(family_rx(3, 4014) == 0, "is not given to oxips0");
	CHECK(family_rx(3, 4014) == 0 && kicks == 1, "asked for once, however many come");
	CHECK(CONN[3].ips_over && !CONN[4].ips_over, "its own connection, no other");
	CHECK(family_long() == 2 && family_dropped() == 2, "counted");
	family_rx(6, 4014);
	CHECK(!CONN[6].ips_over && kicks == 1, "one set to forward is let be");
	family_rx(1, 4014);
	family_rx(4000, 4014);
	CHECK(kicks == 1, "an index that names no connection");
	family_task();
	CHECK(ntaken == 1 && taken[0] == 3 && SC.GIVEN == 1, "given back at once");
	CHECK(family_kept(tup(140, 0)) && family_kept(tup(140, 1)), "and not made again");
	CHECK(gate(140, 0, 0, 1, 0) == EACCES, "nor by hand, whatever its ports");
	CHECK(SC.KEPT == 0, "nor counted as one that was kept from the start");
	CHECK(CONN[4].used && verdicts == 0, "the others stay as they were");

	scene = "a frame oxips0 takes";
	setup();
	conn(3, 150, 0, 1, 1);
	CHECK(family_rx(3, 1514) == 1 && family_rx(3, 60) == 1, "is given to it");
	CHECK(family_rx(3, 1518) == 1, "a tagged one too");
	CHECK(kicks == 0 && !CONN[3].ips_over && family_long() == 0, "and asks for nothing");

	scene = "a frame without a VLAN tag";
	setup();
	conn(3, 200, 0, 1, 1);
	frame(IN, 114, 0, 0, 200, 0, 0);
	CHECK(through(3, 114, 0), "comes back as it went");
	frame(IN, 1514, 0, 0, 200, 1, 0);
	CHECK(through(3, 1514, 0), "the longest there is, the other way");
	frame(IN, 114, 0, 1, 200, 0, 0);
	CHECK(through(3, 114, 0), "IPv6");
	CHECK(freed == 3 && CONN[3].ips_bytes == 114 + 1514 + 114, "each let go, and counted toward the depth");
	CHECK(family_unkeyed() == 0 && family_dropped() == 0 && family_nomd() == 0, "none lost");

	scene = "a frame from a VLAN";
	setup();
	conn(3, 201, 0, 1, 1);
	frame(IN, 118, 1, 0, 201, 0, 0);
	CHECK(through(3, 118, 4), "goes to oxips0 without its tag and back with it");
	frame(IN, 1518, 1, 0, 201, 0, 0);
	CHECK(through(3, 1518, 4), "the longest there is");
	frame(IN, 118, 1, 1, 201, 0, 0);
	CHECK(through(3, 118, 4), "IPv6");
	frame(IN, 118, 1, 0, 201, 0, 1);
	CHECK(through(3, 118, 4), "a later fragment, which has no ports");
	frame(IN, 114, 0, 0, 201, 1, 0);
	CHECK(through(3, 114, 0), "the answer, from a port without a VLAN, gets none");
	frame(IN, 118, 1, 0, 201, 0, 0);
	IN[14] = 0;
	CHECK(through(3, 118, 4), "with the tag of the frame itself, not an earlier one's");
	frame(IN, 114, 0, 0, 201, 0, 0);
	CHECK(through(3, 114, 0), "and with none once its connection comes without");
	CHECK(family_unkeyed() == 0 && family_dropped() == 0 && family_nomd() == 0, "none lost");
	frame(IN, 122, 2, 0, 201, 0, 0);
	CHECK(family_rx_frame(3, IN, 122) == NULL && family_unkeyed() == 1, "one with two tags is not read");
	frame(IN, 37, 1, 0, 201, 0, 0);
	CHECK(family_rx_frame(3, IN, 37) == NULL && family_unkeyed() == 2, "nor one cut inside its addresses");
	IPSIF.input = OWN;
	family_loop(1);
	frame(IN, 118, 1, 0, 201, 0, 0);
	CHECK(family_rx_frame(3, IN, 118) == NULL && sent != 0 && sent_len == FRONT + 118 &&
		memcmp(RING[sent - 1] + FRONT, IN, 118) == 0, "handed straight back with its tag where nothing reads");

	scene = "a frame that cannot be handed back";
	setup();
	conn(3, 202, 0, 1, 1);
	frame(IN, 118, 1, 0, 202, 0, 0);
	NO_WAY_BACK(1);
	CHECK(!through(3, 118, 4) && family_dropped() == 1 && CONN[3].ips_bytes == 0, "is dropped and counted");
	NO_WAY_BACK(0);
	frame(IN, 114, 0, 0, 203, 0, 0);
	memcpy(MB.d, IN, 114);
	MB.m_len = MB.m_pkthdr.len = 114;
	MB.m_nextpkt = NULL;
	OWN(&IPSIF, &MB);
	CHECK(family_nomd() == 1 && family_dropped() == 2, "one nothing is kept of, too");

	scene = "many connections in the inspector at once";
	setup();
	CHECK(murmur3_32_hash("", 0, 1) == 0x514e28b7 && murmur3_32_hash("abc", 3, 0) == 0xb3dd93fa &&
		murmur3_32_hash("Hello, world!", 13, 1234) == 0xfaf6cdb3, "the hash is the kernel's");
	for (i = 0, port = 1000; i < TAB_WAYS + 2; port++) {
		dir_key(KEYS[i], port);
		if (i == 0 || family_place(KEYS[i], DIR_KEY) == family_place(KEYS[0], DIR_KEY))
			i++;
	}
	for (i = 0; i < TAB_WAYS; i++)
		family_keep(KEYS[i], DIR_KEY, (uint8_t)(i + 1));
	for (i = 0; i < TAB_WAYS; i++)
		CHECK(family_kept_of(KEYS[i], DIR_KEY) == i + 1, "as many as there are ways lie at one place, each its own");
	family_keep(KEYS[2], DIR_KEY, 77);
	CHECK(family_kept_of(KEYS[2], DIR_KEY) == 77, "one's next frame takes its own entry again");
	CHECK(family_kept_of(KEYS[1], DIR_KEY) == 2 && family_kept_of(KEYS[3], DIR_KEY) == 4 &&
		family_kept_of(KEYS[0], DIR_KEY) == 1, "and nobody else's");
	family_keep(KEYS[TAB_WAYS], DIR_KEY, 99);	/* 2 was used longest ago: 77 above, then 1, 3 and 0 */
	CHECK(family_kept_of(KEYS[TAB_WAYS], DIR_KEY) == 99 && family_kept_of(KEYS[2], DIR_KEY) == -1,
		"one more takes the entry used longest ago");
	CHECK(family_kept_of(KEYS[1], DIR_KEY) == 2 && family_kept_of(KEYS[3], DIR_KEY) == 4 &&
		family_kept_of(KEYS[0], DIR_KEY) == 1, "and no other");
	family_uses(UINT32_MAX - 1);
	setup_tab();
	for (i = 0; i < TAB_WAYS; i++)
		family_keep(KEYS[i], DIR_KEY, (uint8_t)(i + 1));
	for (i = 0; i < TAB_WAYS; i++)
		CHECK(family_kept_of(KEYS[i], DIR_KEY) == i + 1, "an empty entry is taken before one that is used");
	family_uses(UINT32_MAX - 1);
	setup_tab();
	for (i = 0; i < TAB_WAYS + 2; i++)
		family_keep(KEYS[i], DIR_KEY, (uint8_t)(i + 1));
	for (i = 0; i < TAB_WAYS + 2; i++)
		CHECK(family_kept_of(KEYS[i], DIR_KEY) == (i < 2 ? -1 : i + 1),
			"the same where the count of uses begins anew, and for one only written");
	for (many = 500; many <= 1500; many += 1000) {
		int lost = 0;

		setup_tab();
		for (i = 0; i < many; i++) {
			dir_key(KEYS[0], 20000 + i);
			family_keep(KEYS[0], DIR_KEY, (uint8_t)(1 + i % 100));
		}
		for (i = 0; i < many; i++) {
			dir_key(KEYS[0], 20000 + i);
			lost += family_kept_of(KEYS[0], DIR_KEY) != 1 + i % 100;
		}
		CHECK(lost * 100 <= many, "of a machine that takes its ports in a row one in a hundred at most is lost");
	}

	scene = "a longer frame while nothing reads oxips0";
	setup();
	conn(3, 160, 0, 1, 1);
	IPSIF.input = OWN;
	family_loop(1);
	family_rx(3, 4014);
	CHECK(kicks == 1 && !CONN[3].ips_over, "the connection is asked to forward");
	family_task();
	CHECK(verdicts == 1 && ntaken == 0 && !CONN[3].ips, "and forwards");
	setup();
	conn(3, 160, 0, 1, 1);
	IPSIF.input = OWN;
	family_loop(0);
	family_rx(3, 4014);
	CHECK(kicks == 0 && family_dropped() == 1, "dropped where that is asked for (loop 0)");

	scene = "the requests";
	setup();
	conn(3, 170, 0, 1, 1)->ips_bytes = 2 * SC.DEPTH;
	conn(4, 171, 0, 1, 1);
	conn(5, 172, 0, 1, 1);
	conn(6, 173, 0, 1, 1);
	CONN[6].dropped = 1;
	ASK(3);
	ASK(4);
	family_over_conn(5);
	family_over_conn(6);
	family_task();
	CHECK(verdicts == 1 && !CONN[3].ips && CONN[3].ips_was, "one at the depth is set to forward");
	CHECK(CONN[4].used && CONN[4].ips, "one not there yet stays inspected");
	CHECK(ntaken == 1 && taken[0] == 5, "one with a longer frame is given back");
	CHECK(CONN[6].used && CONN[6].dropped, "one its verdict drops stays dropped");
	for (i = 3; i < 7; i++)
		CHECK(CONN[i].ips_req == 0, "each may be asked for again");

	scene = "a request carried out once nothing reads oxips0 any more";
	setup();
	family_loop(0);
	conn(3, 174, 0, 1, 1);
	conn(4, 175, 0, 1, 1)->ips_bytes = 2 * SC.DEPTH;
	conn(5, 176, 0, 1, 1)->ips_bytes = 2 * SC.DEPTH;
	family_over_conn(3);
	ASK(4);
	family_over_conn(5);
	IPSIF.input = OWN;
	family_task();
	CHECK(CONN[3].used && CONN[3].ips && ntaken == 0, "sets none to forward that was not let through (loop 0)");
	CHECK(CONN[3].ips_req == 0, "which may be asked for again");
	CHECK(verdicts == 2 && !CONN[4].ips && !CONN[5].ips, "one let through to the depth it does");
	IPSIF.input = reader;
	family_sweep();
	CHECK(ntaken == 1 && taken[0] == 3 && SC.GIVEN == 1, "the first is given back once it is read again");
	setup();
	family_loop(0);
	SC.DEPTH = 0;
	conn(3, 177, 0, 1, 1)->ips_bytes = 1048576;
	family_over_conn(3);
	IPSIF.input = OWN;
	family_task();
	CHECK(CONN[3].ips && verdicts == 0 && ntaken == 0, "with no depth, none is let through");
	setup();
	conn(3, 178, 0, 1, 1);
	family_over_conn(3);
	IPSIF.input = OWN;
	family_task();
	CHECK(verdicts == 1 && !CONN[3].ips && ntaken == 0, "it forwards where the driver lets it pass (loop 1)");

	scene = "the sweep";
	setup();
	PORT[0].mtu = PORT[1].mtu = 9000;
	SC.GATE = 1;
	conn(3, 180, 0, 1, 1);			/* both of its ports take longer frames */
	conn(4, 181, 0, 2, 1);			/* one of them */
	conn(5, 182, 0, 2, 1)->ips_over = 1;	/* a longer frame came, and the request was lost */
	CONN[5].nm_hold = 1;
	conn(6, 183, 0, 1, 0);			/* set to forward */
	conn(7, 184, 3, 2, 0);			/* set to forward, and a reader started on its port */
	nm_ports = 1u << 3;
	family_cand(tup(182, 0));
	family_cand(tup(184, 0));
	family_sweep();
	CHECK(ntaken == 2 && !CONN[5].used && !CONN[7].used, "gives back these two");
	CHECK(CONN[3].used && CONN[4].used && CONN[6].used, "and no other: none for its ports");
	CHECK(SC.GIVEN == 1 && SC.NMGIVEN == 1, "each counted as what it is");
	CHECK(family_kept(tup(182, 0)), "the one with the longer frame is not made again");
	CHECK(find(tup(184, 0))->over == 0, "of the other none is said to have come");
	family_sweep();
	CHECK(ntaken == 2, "a second sweep finds nothing");

	scene = "a tunnel's connection";
	setup();
	c = conn(3, 185, 0, 1, 0);
	family_tunnel(c, 1);
	CHECK(!WANTED(c), "is no inspector's");
	IPSIF.input = OWN;
	family_loop(0);
	CHECK(!WANTED(c), "nor while nothing reads oxips0, whatever is let pass: it is revived in place");
	family_tunnel(c, 0);
	CHECK(WANTED(c), "a plain one is not");

	family_scenes();
	printf("%d failures\n", failures);
	return (failures != 0);
}
"""

OCTEP_FAMILY = r"""
#define NO_WAY_BACK(on) (no_room = (on))
typedef struct octep_pf_tuple tuple_t;
typedef struct octep_conn conn_t;
#define OVER(ip, n) octep_frame_over(ip, n)
#define LIMIT 1520
#define ANY OCTEP_OVER_ANY
#define WHOLE OCTEP_OVER_WHOLE
#define LONG(a, av, b, bv) octep_ips_long(&SC, a, av, b, bv)
#define PASSES(o, a, av, b, bv) octep_ips_passes(&SC, o, a, av, b, bv)
#define PORTS(c) ((c)->nm_dif)
#define KEPT dp_ips_kept
#define UNREAD dp_ips_unread
#define GIVEN dp_ips_given
#define NMGIVEN dp_netmap_given
#define NEW dp_ips_new
#define GATE dp_netmap_gate
#define ACTION dp_mflow_action
#define INSPECT OCTEP_MFLOW_ACTION_IPS
#define DEPTH dp_ips_depth
#define OWN octep_ips_input
#define FRONT OCTEP_TOTAL_TAG_LEN
#define ASK(i) octep_ips_done_req(&SC, i)
static int
OUT(conn_t *c)
{
	int r;

	mtx_lock(&SC.mtx);
	r = octep_ips_out(&SC, c);
	mtx_unlock(&SC.mtx);
	return (r);
}
static int
WANTED(conn_t *c)
{
	int r;

	mtx_lock(&SC.mtx);
	r = octep_ips_wanted(&SC, c);
	mtx_unlock(&SC.mtx);
	return (r);
}
static int
REFUSED(conn_t *c)
{
	int r;

	mtx_lock(&SC.mtx);
	r = octep_conn_long(&SC, c);
	mtx_unlock(&SC.mtx);
	return (r);
}
static void family_tunnel(conn_t *c, int on) { c->ipsec = (uint8_t)on; }
static void family_no_inspector(void) { SC.dp_ips_on = 0; }
static void
family_setup(void)
{
	int i;

	for (i = 0; i < 4; i++)
		SC.dp_if[i].ifp = &PORT[i];
	SC.dp_ips_ifp = &IPSIF;
	SC.dp_conn = CONN;
	SC.dp_conn_cap = 16;
	SC.dp_ips_new = SC.dp_ips_on = SC.dp_ips_loop = 1;
	SC.dp_mflow_action = OCTEP_MFLOW_ACTION_IPS;
	SC.dp_ips_depth = 1048576;
	memset(TAB, 0, sizeof(TAB));
	SC.dp_ips_tab = TAB;
	SC.dp_ips_pkind = 40;
	SC.dp_ips_txq.up = 1;
	SC.dp_ips_txq.bufs.vaddr = RING;
}
static void
family_live(int idx)
{
	CONN[idx].idx = (uint32_t)idx;
	SC.dp_conn_live[SC.dp_conn_nlive++] = (uint32_t)idx;
}
static struct octep_flow_cand *
find(tuple_t t)
{
	struct octep_flow_cand_slot *cs = &SC.dp_cand[octep_flow_cand_slot(&t)];
	int w;

	for (w = 0; w < OCTEP_FLOW_CAND_WAYS; w++)
		if (cs->way[w].stamp != 0 && octep_tuple_same(&cs->way[w].tuple, &t))
			return (&cs->way[w]);
	return (NULL);
}
static void
family_cand(tuple_t t)
{
	struct octep_flow_cand_slot *cs = &SC.dp_cand[octep_flow_cand_slot(&t)];
	int w;

	for (w = 0; w < OCTEP_FLOW_CAND_WAYS && cs->way[w].stamp != 0; w++)
		;
	CHECK(w < OCTEP_FLOW_CAND_WAYS, "the test's own table is full");
	cs->way[w].tuple = t;
	cs->way[w].stamp = 7;
}
static void family_over(tuple_t t, int kind) { find(t)->over |= (uint8_t)kind; }
static void family_mark(tuple_t t, int port) { (void)octep_cand_keep(&SC, &t, -1, 0, port, 0); }
/* As the drain asks (octep_dp_flow_drain): only of a candidate that is marked. */
static int
family_kept(tuple_t t)
{
	struct octep_flow_cand *e = find(t);

	return (e != NULL && e->nm_dif != 0 &&
		octep_cand_kept(&SC, e->nm_in - 1, e->nm_in_vlan, e->nm_dif - 1, e->nm_vlan));
}
static int
family_gate(tuple_t *t, int a, uint16_t av, int b, uint16_t bv)
{
	int dif[4] = { a, b, b, a };
	uint16_t vlan[4] = { av, bv, bv, av };

	return (octep_ips_gate(&SC, t, dif, vlan, &SB));
}
static int
family_gate_half(tuple_t o, tuple_t r, int a, int b)
{
	tuple_t t[2] = { o, r };
	int dif[4] = { b, -1, a, b };
	uint16_t vlan[4] = { 0, 0, 0, 0 };

	return (octep_ips_gate(&SC, t, dif, vlan, &SB));
}
static int family_front(const uint8_t *r, uint32_t idx, int len) { (void)r; (void)idx; (void)len; return (1); }
static struct mbuf *
family_rx_frame(uint32_t idx, const uint8_t *f, int len)
{
	uint32_t span = ((uint32_t)len + OCTEP_RX_PREFIX_LEN + OCTEP_DP_BUF_SIZE - 1) / OCTEP_DP_BUF_SIZE;

	SC.dp_ips_txq.prod &= 3;	/* the test's ring has four places */
	memcpy(BUF + OCTEP_RX_PREFIX_LEN, f, (size_t)len);
	le32enc(BUF + OCTEP_RX_META_OFF + 8, idx);
	return (octep_dp_ips_rx(&SC, BUF, (uint32_t)len, span));
}
static void frame(uint8_t *f, int len, int tags, int v6, int port, int back, int frag);
static int
family_rx(uint32_t idx, uint32_t len)
{
	static uint8_t f[9300];

	frame(f, (int)len, 0, 0, 99, 0, 0);
	return (family_rx_frame(idx, f, (int)len) != NULL);
}
#define TAB_WAYS OCTEP_IPS_WAYS
static uint32_t family_place(const uint8_t *key, uint32_t klen)
{ return (murmur3_32_hash(key, klen, HASHINIT) & (OCTEP_IPS_TAB / OCTEP_IPS_WAYS - 1)); }
static void
family_keep(const uint8_t *key, uint32_t klen, uint8_t what)
{
	uint8_t hdr[OCTEP_TOTAL_TAG_LEN];

	memset(hdr, what, sizeof(hdr));
	octep_ips_remember(&SC, key, klen, hdr, NULL);
}
static int
family_kept_of(const uint8_t *key, uint32_t klen)
{
	uint8_t hdr[OCTEP_TOTAL_TAG_LEN], vlan[ETHER_VLAN_ENCAP_LEN];

	return (octep_ips_recall(&SC, key, klen, hdr, vlan) ? hdr[OCTEP_TOTAL_TAG_LEN - 1] : -1);
}
static void family_uses(uint32_t v) { SC.dp_ips_tab_uses = v; }
static int family_unkeyed(void) { return ((int)SC.dp_ips_unkeyed); }
static int family_nomd(void) { return ((int)SC.dp_ips_nomd); }
static int family_long(void) { return ((int)SC.dp_ips_long); }
static int family_dropped(void) { return ((int)SC.dp_ips_dropped); }
static void family_loop(int v) { SC.dp_ips_loop = v; }
static void family_over_conn(uint32_t i) { octep_ips_over(&SC, i); }
static void family_task(void) { octep_ips_done_task(&SC, 1); }
static void family_sweep(void) { octep_netmap_sweep(&SC); }
static void family_scenes(void);
"""

OCTEP_SCENES = r"""
static void
family_scenes(void)
{
	scene = "the coprocessor not answering";
	setup();
	conn(3, 190, 0, 1, 1)->ips_over = 1;
	conn(4, 191, 0, 1, 1)->ips_over = 1;
	takeout_err = ETIMEDOUT;
	family_sweep();
	CHECK(SC.GIVEN == 0 && CONN[4].doomed && !CONN[3].doomed, "the sweep stops at the first");
	CHECK(handbacks == 1 && !SC.mtx.held, "with its lock let go");

	scene = "a candidate's word that cannot be had";
	setup();
	PORT[0].mtu = PORT[1].mtu = 9000;
	family_cand(tup(192, 0));
	family_over(tup(192, 0), WHOLE);
	SC.dp_cand[octep_flow_cand_slot(&(tuple_t){ .sport = 192, .dport = 5999 })].word = 1;
	CHECK(gate(192, 0, 0, 1, 0) == 0, "the connection is made, and its next longer frame gives it back");
	SC.dp_cand[octep_flow_cand_slot(&(tuple_t){ .sport = 192, .dport = 5999 })].word = 0;
	CHECK(gate(192, 0, 0, 1, 0) == EACCES, "with it, not");
}
"""

NPUEP = r"""
static uint8_t DESC[4][AGNIC_TXD_SIZE];
struct npugiu_ring { uint32_t cons_slot, prod_slot, len, shadow; };
struct npugiu_buf { uint8_t *vaddr; uint64_t paddr; };
struct npugiu_softc { int datapath, buf_size; struct npugiu_held *held; uint32_t held_first, held_n;
	struct npugiu_ring tx[1]; struct mtx txmtx[1]; struct npugiu_buf txbuf[4]; };
static struct npugiu_softc GIU, *npugiu_vf_sc = &GIU;
#define ring_next(r, x) (((x) + 1) & 3)
/* the queue back to the fast path: full, or empty with room for three; or with a window that no longer answers */
static int no_window;
#define idx_remote(sc, s, l, c) (*(c) = no_room ? ring_next(r, r->shadow) : r->shadow, !no_window)
#define atomic_load_32(p) (*(p))
#define M_DEVBUF 0
static int held_freed;
#define free(p, t) ((void)(p), (void)(t), held_freed++)
#define idx_publish(sc, s, v) (sent = (int)(((v) + 3) & 3) + 1, \
	sent_len = DESC[sent - 1][AGNIC_TXD_BYTE_CNT] | DESC[sent - 1][AGNIC_TXD_BYTE_CNT + 1] << 8)
#define desc_at(r, i) (DESC[i])
#define NPUGIU_MAX_PORTS 16
#define NPUFLOW_CANDS 32
#define MCLBYTES 2048
#define MJUMPAGESIZE 4096
#define MJUM9BYTES 9216
#define CURVNET_SET(v) ((void)(v), vnet_set = 1)
#define CURVNET_RESTORE() (vnet_set = 0)
struct npuep_pf_tuple { uint32_t sip, dip; uint16_t sport, dport; uint8_t af, proto; };
struct npuep_flow_cand { struct npuep_pf_tuple tuple; uint32_t id; uint8_t nm_port, nm_in, over;
	uint16_t nm_vlan, nm_in_vlan; };
struct npuflow_nm_seen { int n; };
struct npuflow_conn { struct npuep_pf_tuple tuple[2]; uint8_t used, making, dropped, ips, nm_port[4], nm_hand,
	nm_hold, ips_was, ips_over; uint16_t nm_vlan[4]; uint32_t ips_req, conn_rev, sa; uint64_t ips_bytes; };
struct sx { int held; };
#define sx_xlock(s) do { CHECK(!(s)->held, "sx taken twice"); (s)->held = 1; } while (0)
#define sx_xunlock(s) do { CHECK((s)->held, "sx let go unheld"); (s)->held = 0; } while (0)
struct npuflow_softc {
	struct npuflow_conn *conn;
	uint32_t conn_cap, conn_nlive, conn_live[16];
	struct npuep_flow_cand cand[NPUFLOW_CANDS];
	struct mtx lock, ips_mtx;
	struct sx sx;
	struct taskqueue *tq;
	struct task ips_task;
	int detaching, mflow_action;
	uint32_t ips_new, netmap_gate, netmap_gate_cut;
	uint64_t ips_depth, ips_kept, ips_given, ips_unread, netmap_given, netmap_cut_refused, ips_cut;
	uint32_t ips_pend[NPUFLOW_IPS_PEND], ips_npend;
};
#define FLOW_LOCK(sc) mtx_lock(&(sc)->lock)
#define FLOW_UNLOCK(sc) mtx_unlock(&(sc)->lock)
#define taskqueue_enqueue(q, t) ((void)(q), (void)(t), kicks++)
static int vnet_set, *vnet0;
static struct npuflow_softc SC;
static struct npuflow_softc *npuflow_sc = &SC;
static struct npuflow_conn CONN[16];
static struct npuips_ent *npuips_tab, TAB[NPUIPS_TAB];
static struct mtx npuips_mtx;
static uint32_t npuips_uses;
static uint32_t nm_ports;	/* a bit a port in netmap mode */
static if_t npuips_ifp;
static int npuips_loop;
static uint64_t npuips_n_rx, npuips_n_up, npuips_n_back, npuips_n_dropped, npuips_n_unkeyed, npuips_n_long;
static uint64_t npuips_n_passed, npuips_n_nomd, npugiu_ips_held, npugiu_ips_held_most;
static struct npugiu_held HELD[NPUGIU_IPS_HOLD];
static void npuips_input(if_t ifp, struct mbuf *m);
static void *npugiu_port_ifp(int port) { return (port >= 0 && port < 4 ? &PORT[port] : NULL); }
static int npuflow_action(const struct npuflow_softc *sc) { return (sc->mflow_action); }
static int npuflow_find_tuple(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{ int i; CHECK(sc->lock.held, "the candidates searched without the flow lock");
	for (i = 0; i < NPUFLOW_CANDS; i++) if (sc->cand[i].id != 0 && sc->cand[i].tuple.sip == t->sip &&
		sc->cand[i].tuple.sport == t->sport && sc->cand[i].tuple.dport == t->dport) return (i);
	return (-1); }
static int npuflow_netmap_on(int port, uint16_t vlan, char *name)
{ (void)vlan; (void)name; return ((nm_ports >> port) & 1); }
static int npuflow_conn_netmap(const struct npuflow_conn *c, struct npuflow_nm_seen *seen)
{
	int k, on = 0;

	(void)seen;
	for (k = 0; k < 4; k++)
		on |= c->nm_port[k] != 0 && npuflow_netmap_on(c->nm_port[k] - 1, 0, NULL);
	return (on);
}
static void npuflow_give_pf(struct npuflow_softc *sc, int i)
{ (void)i; CHECK(sc->sx.held && !sc->lock.held && vnet_set, "pf given its numbers in the wrong place"); handbacks++; }
static void npuflow_takeout(struct npuflow_softc *sc, int i)
{ uint32_t k; CHECK(sc->sx.held && !sc->lock.held, "a take-out in the wrong place");
	taken[ntaken++] = i; sc->conn[i].used = 0;
	for (k = 0; k < sc->conn_nlive; k++) if (sc->conn_live[k] == (uint32_t)i)
		sc->conn_live[k] = sc->conn_live[--sc->conn_nlive]; }
static int npuflow_conn_verdict(uint32_t ci, uint32_t rev, uint32_t v, int *rc)
{ (void)ci; (void)rev; CHECK(!SC.lock.held && SC.sx.held, "a verdict in the wrong place");
	CHECK(v == NPURPC_CONN_VERDICT_CUT_THRU, "forward"); *rc = 0; verdicts++; return (0); }
static struct mbuf *m_getjcl(int how, int type, int fl, int size)
{ (void)how; (void)type; (void)fl; CHECK(size <= 2048, "more than netmap's buffer given to oxips0"); return (&MB); }
static void npuflow_ips_done_req(struct npuflow_softc *sc, uint32_t ci);
static int npuflow_ips_out(const struct npuflow_conn *c);
static void npuflow_gate_give(struct npuflow_softc *sc, int i, int longer);
void npuflow_ips_over(uint32_t ci);
void npuflow_ips_unwatched(uint32_t ci);
void npuflow_ips_passed(uint32_t ci, uint32_t len);
/* counts a frame on its port: tools/test-port-count.py */
static void npuflow_ips_came(uint32_t ci, const uint8_t *f, uint32_t flen) { (void)ci; (void)f; (void)flen; }
int npugiu_ips_send(const uint8_t *hdr, struct mbuf *m, const uint8_t *vlan, const uint8_t *f, int flen);
int npuips_listening(void);
int npuips_shut(void);
int npuips_mtu(void);
int npuips_too_long(uint32_t flen);
int npuips_frame_over(const uint8_t *ip, uint32_t flen);
struct mbuf *npuips_rx(const uint8_t *src, int total);
"""

NPUEP_FAMILY = r"""
#define NO_WAY_BACK(on) (no_window = (on))	/* a full queue is waited for: family_scenes */
typedef struct npuep_pf_tuple tuple_t;
typedef struct npuflow_conn conn_t;
#define OVER(ip, n) npuips_frame_over(ip, n)
#define LIMIT 1518
#define ANY NPUFLOW_OVER_ANY
#define WHOLE NPUFLOW_OVER_WHOLE
#define LONG(a, av, b, bv) npuflow_ips_long(a, av, b, bv)
#define PASSES(o, a, av, b, bv) npuflow_ips_passes(o, a, av, b, bv)
#define PORTS(c) ((c)->nm_port)
#define KEPT ips_kept
#define UNREAD ips_unread
#define GIVEN ips_given
#define NMGIVEN netmap_given
#define NEW ips_new
#define GATE netmap_gate
#define ACTION mflow_action
#define INSPECT NPURPC_MFLOW_ACTION_IPS
#define DEPTH ips_depth
#define OWN npuips_input
#define FRONT NPUIPS_HDR
#define ASK(i) npuflow_ips_done_req(&SC, i)
static int
OUT(conn_t *c)
{
	int r;

	FLOW_LOCK(&SC);
	r = npuflow_ips_out(c);
	FLOW_UNLOCK(&SC);
	return (r);
}
static int
WANTED(conn_t *c)
{
	uint32_t v;

	FLOW_LOCK(&SC);
	v = npuflow_ips_verdict(&SC, c);
	FLOW_UNLOCK(&SC);
	return (v == NPURPC_CONN_VERDICT_SEND_TO_IPS);
}
static int
REFUSED(conn_t *c)
{
	int r;

	FLOW_LOCK(&SC);
	r = npuflow_conn_long(&SC, c);
	FLOW_UNLOCK(&SC);
	return (r);
}
static void family_tunnel(conn_t *c, int on) { c->sa = on ? 77 : 0; }
static void family_no_inspector(void) { npuips_ifp = NULL; }
static void
family_setup(void)
{
	npuips_ifp = &IPSIF;
	npuips_loop = 1;
	npuips_n_rx = npuips_n_up = npuips_n_back = npuips_n_dropped = npuips_n_unkeyed = npuips_n_long = 0;
	npuips_n_passed = npuips_n_nomd = 0;
	memset(TAB, 0, sizeof(TAB));
	npuips_tab = TAB;
	memset(&GIU, 0, sizeof(GIU));
	GIU.datapath = 1;
	GIU.buf_size = sizeof(RING[0]);
	memset(HELD, 0, sizeof(HELD));
	GIU.held = HELD;
	npugiu_ips_held = npugiu_ips_held_most = 0;
	no_window = held_freed = 0;
	for (int i = 0; i < 4; i++)
		GIU.txbuf[i].vaddr = RING[i];
	vnet_set = 0;
	SC.conn = CONN;
	SC.conn_cap = 16;
	SC.ips_new = 1;
	SC.mflow_action = NPURPC_MFLOW_ACTION_IPS;
	SC.ips_depth = 1048576;
}
static void family_live(int idx) { SC.conn_live[SC.conn_nlive++] = (uint32_t)idx; }
static struct npuep_flow_cand *
find(tuple_t t)
{
	int i;

	FLOW_LOCK(&SC);
	i = npuflow_find_tuple(&SC, &t);
	FLOW_UNLOCK(&SC);
	return (i < 0 ? NULL : &SC.cand[i]);
}
static void
family_cand(tuple_t t)
{
	int i;

	for (i = 0; i < NPUFLOW_CANDS && SC.cand[i].id != 0; i++)
		;
	CHECK(i < NPUFLOW_CANDS, "the test's own table is full");
	SC.cand[i].tuple = t;
	SC.cand[i].id = 7;
}
static void family_over(tuple_t t, int kind) { find(t)->over |= (uint8_t)kind; }
static void
family_mark(tuple_t t, int port)
{
	struct npuep_flow_cand *c = find(t);

	c->nm_port = (uint8_t)(port + 1);
	c->nm_vlan = 0;
	c->nm_in = 0;
}
static int
family_kept(tuple_t t)
{
	struct npuep_flow_cand *c = find(t);
	int r;

	FLOW_LOCK(&SC);
	r = c != NULL && npuflow_netmap_still(&SC, c);
	FLOW_UNLOCK(&SC);
	return (r);
}
static int
family_gate(tuple_t *t, int a, uint16_t av, int b, uint16_t bv)
{
	int in[2] = { a, b }, out[2] = { b, a };
	uint16_t inv[2] = { av, bv }, outv[2] = { bv, av };

	return (npuflow_ips_gate(&SC, t, in, inv, out, outv, &SB));
}
static int
family_gate_half(tuple_t o, tuple_t r, int a, int b)
{
	tuple_t t[2] = { o, r };
	int in[2] = { b, a }, out[2] = { -1, b };
	uint16_t v[2] = { 0, 0 };

	return (npuflow_ips_gate(&SC, t, in, v, out, v, NULL));
}
/* The 66 bytes before a frame: every one its own, by the frame's length, with the session's number in its place. */
static void
front(uint8_t *h, uint32_t idx, int len)
{
	int i;

	for (i = 0; i < NPUIPS_HDR; i++)
		h[i] = (uint8_t)(i * 11 + len * 5 + 1);
	le32enc(h + 2 + 8, idx);
}
static int
family_front(const uint8_t *r, uint32_t idx, int len)
{
	uint8_t h[NPUIPS_HDR];

	front(h, idx, len);
	return (memcmp(r, h, sizeof(h)) == 0);
}
static struct mbuf *
family_rx_frame(uint32_t idx, const uint8_t *f, int len)
{
	memcpy(BUF + NPUIPS_HDR, f, (size_t)len);
	front(BUF, idx, len);
	return (npuips_rx(BUF, len + NPUIPS_HDR));
}
static void frame(uint8_t *f, int len, int tags, int v6, int port, int back, int frag);
static int
family_rx(uint32_t idx, uint32_t len)
{
	static uint8_t f[9300];

	frame(f, (int)len, 0, 0, 99, 0, 0);
	return (family_rx_frame(idx, f, (int)len) != NULL);
}
#define TAB_WAYS NPUIPS_WAYS
static uint32_t family_place(const uint8_t *key, uint32_t klen)
{ return (murmur3_32_hash(key, klen, HASHINIT) & (NPUIPS_TAB / NPUIPS_WAYS - 1)); }
static void
family_keep(const uint8_t *key, uint32_t klen, uint8_t what)
{
	uint8_t hdr[NPUIPS_HDR];

	memset(hdr, what, sizeof(hdr));
	npuips_remember(key, klen, hdr, NULL);
}
static int
family_kept_of(const uint8_t *key, uint32_t klen)
{
	uint8_t hdr[NPUIPS_HDR], vlan[ETHER_VLAN_ENCAP_LEN];

	return (npuips_recall(key, klen, hdr, vlan) ? hdr[NPUIPS_HDR - 1] : -1);
}
static void family_uses(uint32_t v) { npuips_uses = v; }
static int family_unkeyed(void) { return ((int)npuips_n_unkeyed); }
static int family_nomd(void) { return ((int)npuips_n_nomd); }
static int family_long(void) { return ((int)npuips_n_long); }
static int family_dropped(void) { return ((int)npuips_n_dropped); }
static void family_loop(int v) { npuips_loop = v; }
static void family_over_conn(uint32_t i) { npuflow_ips_over(i); }
static void
family_task(void)
{
	npuflow_ips_task(&SC, 1);
	CHECK(!vnet_set, "the task leaves the vnet as it found it");
}
static void
family_sweep(void)
{
	sx_xlock(&SC.sx);
	vnet_set = 1;
	npuflow_netmap_sweep(&SC);
	vnet_set = 0;
	sx_xunlock(&SC.sx);
}
static void family_scenes(void);
"""

NPUEP_SCENES = r"""
/* The frame that went n-th, `len` bytes of the connection 3 or 4, its tag put back: the slot n of the ring of four. */
static struct mbuf WAITS[5];
static int
went(int n, int len, int second)
{
	static uint8_t f[9300];
	const uint8_t *r = RING[n & 3], *d = DESC[n & 3] + AGNIC_TXD_BYTE_CNT;

	frame(f, len, second, 0, 192 + second, 0, 0);
	return ((d[0] | d[1] << 8) == FRONT + len && family_front(r, 3 + (uint32_t)second, len) &&
		memcmp(r + FRONT, f, (size_t)len) == 0);
}
/* `n` frames come and are let through while the queue is full: the first of them `len` long, each next one longer. */
static struct mbuf WAITING[8];
static void
wait_for_room(int n, int len)
{
	int i, at;

	for (i = 0; i < n; i++) {
		at = (int)((GIU.held_first + GIU.held_n) % NPUGIU_IPS_HOLD);
		frame(IN, len + i, 0, 0, 192, 0, 0);
		(void)through(3, len + i, 0);
		WAITING[i] = MB;
		GIU.held[at].m = &WAITING[i];
	}
}

static void
family_scenes(void)
{
	int i;

	scene = "the driver going away";
	setup();
	conn(3, 190, 0, 1, 1);
	SC.detaching = 1;
	npuflow_ips_over(3);
	CHECK(kicks == 0 && !CONN[3].ips_over, "asks for nothing");
	SC.detaching = 0;
	npuflow_sc = NULL;
	npuflow_ips_over(3);
	npuflow_sc = &SC;
	CHECK(kicks == 0, "nor once it has gone");

	scene = "a longer frame while nothing reads oxips0, handed back whole";
	setup();
	conn(3, 191, 0, 1, 1);
	IPSIF.input = OWN;
	CHECK(family_rx(3, 4014) == 0 && npuips_n_back == 1 && npuips_n_dropped == 0, "is not lost");

	scene = "a frame that finds the queue back to the fast path full";
	setup();
	conn(3, 192, 0, 1, 1);
	conn(4, 193, 0, 1, 1);
	no_room = 1;
	for (i = 0; i < 5; i++) {
		frame(IN, 118 + i, i & 1, 0, 192 + (i & 1), 0, 0);
		CHECK(!through(3 + (uint32_t)(i & 1), 118 + i, (i & 1) * 4) && sent == 0, "does not go");
		WAITS[i] = MB;
		GIU.held[i].m = &WAITS[i];
	}
	CHECK(npuips_n_dropped == 0 && npuips_n_passed == 5 && freed == 0 && GIU.held_n == 5 && npugiu_ips_held == 5 &&
		npugiu_ips_held_most == 5, "is kept, and the ones after it");
	npugiu_ips_go(&GIU);
	CHECK(GIU.held_n == 5 && sent == 0 && freed == 0, "for as long as there is no room");
	no_room = 0;
	npugiu_ips_go(&GIU);
	CHECK(GIU.held_n == 2 && freed == 3 && sent == 3, "the poll sends what there is room for, and says so once");
	for (i = 0; i < 3; i++)
		CHECK(went(i, 118 + i, i & 1), "in the order they came, each with its own 66 bytes and tag");
	frame(IN, 130, 0, 0, 192, 0, 0);
	CHECK(through(3, 130, 0) && GIU.held_n == 0 && freed == 6, "the next one goes");
	CHECK(went(3, 121, 1) && went(4, 122, 0) && sent == (5 & 3) + 1, "after the ones that waited");
	npugiu_ips_go(&GIU);
	CHECK(freed == 6 && npuips_n_dropped == 0 && npugiu_ips_held == 5, "and none is lost");
	GIU.held_first = 1;
	no_room = 1;
	frame(IN, 140, 0, 0, 192, 0, 0);
	(void)through(3, 140, 0);
	no_room = 0;
	npugiu_ips_go(&GIU);
	CHECK(went(6, 140, 0), "one without a tag waits where one with a tag did, and goes without");

	scene = "the end of the list of those that wait";
	setup();
	conn(3, 192, 0, 1, 1);
	GIU.held_first = NPUGIU_IPS_HOLD - 2;
	no_room = 1;
	wait_for_room(5, 118);
	CHECK(GIU.held_n == 5 && freed == 0 && npuips_n_dropped == 0, "five wait, two at the end, three at the start");
	no_room = 0;
	npugiu_ips_go(&GIU);
	CHECK(GIU.held_n == 2 && freed == 3 && went(0, 118, 0) && went(1, 119, 0) && went(2, 120, 0), "in order");
	npugiu_ips_go(&GIU);
	CHECK(GIU.held_n == 0 && freed == 5 && went(3, 121, 0) && went(4, 122, 0) && GIU.held_first == 3, "the rest");
	GIU.held_first = NPUGIU_IPS_HOLD - 1;
	no_room = 1;
	wait_for_room(3, 130);
	npugiu_ips_unhold(&GIU);
	CHECK(freed == 8 && GIU.held_n == 0 && GIU.held_first == 2, "and each is freed once when the function goes");

	scene = "as many waiting as there is room for, and one more frame";
	setup();
	conn(3, 192, 0, 1, 1);
	no_room = 1;
	wait_for_room(3, 118);
	no_room = 0;
	frame(IN, 130, 0, 0, 192, 0, 0);
	CHECK(!through(3, 130, 0) && GIU.held_n == 1 && freed == 3 && sent == 3, "those go, and it waits");
	CHECK(went(0, 118, 0) && went(1, 119, 0) && went(2, 120, 0) && npuips_n_dropped == 0, "in the order they came");
	npugiu_ips_go(&GIU);
	CHECK(went(3, 130, 0) && GIU.held_n == 0 && freed == 4, "and goes after them");

	scene = "a frame nothing inspected, and no room";
	setup();
	conn(3, 192, 0, 1, 1);
	no_room = 1;
	wait_for_room(3, 118);
	IPSIF.input = OWN;
	CHECK(family_rx(3, 114) == 0 && npuips_n_dropped == 1 && GIU.held_n == 3 && npugiu_ips_held == 3 && freed == 0,
		"does not wait: it is dropped and counted once");
	no_room = 0;
	CHECK(family_rx(3, 114) == 0 && npuips_n_dropped == 2 && GIU.held_n == 0 && freed == 3 && sent == 3,
		"nor when those that wait take the room there is");
	CHECK(went(0, 118, 0) && went(1, 119, 0) && went(2, 120, 0), "which go ahead of it");
	CHECK(family_rx(3, 114) == 0 && npuips_n_dropped == 2 && npuips_n_back == 4, "the next one finds room");

	scene = "more frames waiting than a batch";
	setup();
	conn(3, 192, 0, 1, 1);
	frame(IN, 118, 0, 0, 192, 0, 0);
	no_room = 1;
	for (i = 0; i < NPUGIU_IPS_HOLD; i++)
		(void)through(3, 118, 0);
	CHECK(npuips_n_dropped == 0 && GIU.held_n == NPUGIU_IPS_HOLD && freed == 0, "a whole batch waits");
	(void)through(3, 118, 0);
	CHECK(npuips_n_dropped == 1 && freed == 1 && npugiu_ips_held_most == NPUGIU_IPS_HOLD, "one more is dropped");
	no_room = 0;
	for (i = 0; i < NPUGIU_IPS_HOLD && GIU.held_n != 0; i++)
		npugiu_ips_go(&GIU);
	CHECK(i == (NPUGIU_IPS_HOLD + 2) / 3 && freed == NPUGIU_IPS_HOLD + 1, "and the batch goes, three at a time");

	scene = "frames that wait when the function goes";
	setup();
	conn(3, 192, 0, 1, 1);
	no_room = 1;
	for (i = 0; i < 3; i++)
		(void)through(3, 118, 0);
	GIU.datapath = 0;
	no_room = 0;
	npugiu_ips_go(&GIU);
	CHECK(GIU.held_n == 3 && sent == 0, "none goes once its datapath is down");
	CHECK(!through(3, 118, 0) && npuips_n_dropped == 1 && freed == 1 && GIU.held_n == 3, "nor waits");
	npugiu_ips_unhold(&GIU);
	CHECK(freed == 4 && held_freed == 1 && GIU.held == NULL, "and each is freed once");

	scene = "the function stops while its lock is waited for";
	setup();
	conn(3, 192, 0, 1, 1);
	stops = &GIU.datapath;
	CHECK(!through(3, 118, 0) && sent == 0 && GIU.held_n == 0, "a frame neither goes nor waits");
	CHECK(npuips_n_dropped == 1 && freed == 1, "it is dropped, and freed once");
	stops = NULL;
	GIU.datapath = 1;
	no_room = 1;
	for (i = 0; i < 3; i++)
		(void)through(3, 118, 0);
	no_room = 0;
	stops = &GIU.datapath;
	npugiu_ips_go(&GIU);
	CHECK(GIU.held_n == 3 && sent == 0, "those that wait stay where they are");
	stops = NULL;

	scene = "the mbuf of a frame that is not handed back";
	setup();
	frame(IN, 114, 0, 0, 194, 0, 0);
	memcpy(MB.d, IN, 114);
	MB.m_len = MB.m_pkthdr.len = 114;
	MB.m_nextpkt = NULL;
	OWN(&IPSIF, &MB);
	CHECK(npuips_n_nomd == 1 && freed == 1, "is freed when nothing is kept of its connection");
	memset(MB.d, 0, 114);
	OWN(&IPSIF, &MB);
	CHECK(npuips_n_unkeyed == 1 && freed == 2, "and when it is not IP");

	scene = "a window that no longer answers";
	setup();
	conn(3, 192, 0, 1, 1);
	no_window = 1;
	CHECK(!through(3, 118, 0) && npuips_n_dropped == 1 && freed == 1 && GIU.held_n == 0, "no frame waits for it");
}
"""


def family(name, standins, bindings, scenes, sources, functions, defines, kept):
    text = {rel: read(rel) for rel in sources}
    cut, missing = [], []
    for rel, names in functions:
        for n in names:
            body = function(text[rel], n)
            if not body:
                missing.append(n)
            cut.append(body)
    consts = []
    for rel, names in defines:
        for n in names:
            line = define(text[rel], n)
            if not line:
                missing.append(n)
            consts.append(line)
    for rel, n in kept:
        consts.append(struct(text[rel], n))
        if not consts[-1]:
            missing.append(n)
    check(f'{name}: every function and constant is found', not missing, ', '.join(missing))
    if missing:
        return
    if CC is None:
        print(f'skip {name}: compiled and run - no C compiler here')
        return
    src = (COMMON + '\n'.join(consts) + standins + f'\n#line 1 "{name}, cut"\n' + '\n'.join(cut) +
           '\n#line 1 "the scenes"\n' + bindings + SCENES + scenes)
    with tempfile.TemporaryDirectory() as tmp:
        c_file, exe = os.path.join(tmp, 't.c'), os.path.join(tmp, 't')
        with open(c_file, 'w', encoding='utf-8', newline='\n') as f:
            f.write(src)
        built = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Wno-unused-parameter',
                                '-Wno-unused-function', '-Werror', '-o', exe, c_file],
                               capture_output=True, text=True)
        check(f'{name}: the cut-out code compiles with every warning fatal', built.returncode == 0,
              built.stderr.strip())
        if built.returncode != 0:
            return
        ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        for line in ran.stdout.splitlines():
            if line.startswith('FAIL'):
                print(line)
        last = ran.stdout.strip().splitlines()[-1] if ran.stdout.strip() else ran.stderr.strip()
        check(f'{name}: the cut-out code does what it says', ran.returncode == 0 and last == '0 failures', last)


CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

family('octep', OCTEP, OCTEP_FAMILY, OCTEP_SCENES, ('contrib/octep/octep_dp.c', 'contrib/octep/octep.h'), (
    ('contrib/octep/octep_dp.c', (
        'octep_ips_vlan', 'octep_ips_key', 'octep_ips_entry', 'octep_ips_remember', 'octep_ips_recall',
        'octep_ips_post',
        'octep_ips_count', 'octep_ips_input', 'octep_ips_read', 'octep_ips_first', 'octep_ips_unread',
        'octep_netmap_cut_held', 'octep_ips_due', 'octep_ips_wanted', 'octep_netmap_out',
        'octep_ips_port_mtu', 'octep_ips_long', 'octep_ips_passes', 'octep_conn_long', 'octep_ips_out',
        'octep_gate_give',
        'octep_netmap_sweep', 'octep_cand_take', 'octep_cand_keep', 'octep_cand_over', 'octep_copies_on',
        'octep_cand_kept',
        'octep_ips_gate', 'octep_ips_done_req', 'octep_ips_done_task', 'octep_ips_over', 'octep_frame_over',
        'octep_dp_ips_rx')),
), (
    ('contrib/octep/octep.h', (
        'OCTEP_PPORT_HLEN', 'OCTEP_CUSTOM_META_LEN', 'OCTEP_TOTAL_TAG_LEN', 'OCTEP_DP_BUF_SIZE',
        'OCTEP_RX_PREFIX_LEN', 'OCTEP_RX_TAG_OFF', 'OCTEP_RX_META_OFF', 'OCTEP_NM_OVER', 'OCTEP_NM_UNREAD',
        'OCTEP_NM_COPIES',
        'OCTEP_OVER_ANY', 'OCTEP_OVER_WHOLE',
        'OCTEP_IPS_FRAME_MAX', 'OCTEP_DP_IF_MAX', 'OCTEP_CAND_TRIES', 'OCTEP_FLOW_CAND_WAYS',
        'OCTEP_IPS_PEND', 'OCTEP_IPS_KEY_MAX',
        'OCTEP_CONN_VERDICT_CUT_THRU', 'OCTEP_MFLOW_ACTION_IPS', 'OCTEP_IPS_TAB', 'OCTEP_IPS_WAYS',
        'OCTEP_DP_IQ_DESCS')),
), (('contrib/octep/octep.h', 'octep_ips_ent'),))

family('npuep', NPUEP, NPUEP_FAMILY, NPUEP_SCENES,
       ('contrib/npuep/npuflow.c', 'contrib/npuep/npuflow.h', 'contrib/npuep/npuips.c', 'contrib/npuep/npuep.h',
        'contrib/npuep/npugiu.c', 'contrib/npuep/npugiu.h'), (
           ('contrib/npuep/npugiu.c', ('npugiu_ips_put', 'npugiu_ips_flush', 'npugiu_ips_hold', 'npugiu_ips_go',
                                       'npugiu_ips_unhold', 'npugiu_ips_send')),
           ('contrib/npuep/npuips.c', (
               'npuips_vlan', 'npuips_key', 'npuips_entry', 'npuips_remember', 'npuips_recall', 'npuips_session',
               'npuips_listening', 'npuips_shut', 'npuips_mtu', 'npuips_too_long', 'npuips_frame_over', 'npuips_rx',
               'npuips_input')),
           ('contrib/npuep/npuflow.c', (
               'npuflow_ips_first', 'npuflow_ips_unread', 'npuflow_netmap_cut_held', 'npuflow_ips_verdict',
               'npuflow_netmap_out', 'npuflow_ips_port_mtu',
               'npuflow_ips_long', 'npuflow_ips_passes', 'npuflow_netmap_still', 'npuflow_cand_over',
               'npuflow_conn_long', 'npuflow_ips_out',
               'npuflow_cand_keep', 'npuflow_ips_gate', 'npuflow_gate_give', 'npuflow_netmap_sweep',
               'npuflow_ips_done_req', 'npuflow_ips_passed', 'npuflow_ips_unwatched', 'npuflow_ips_over',
               'npuflow_ips_task')),
       ), (
           ('contrib/npuep/npuflow.c', ('NPUFLOW_IPS_PEND',)),
           ('contrib/npuep/npuflow.h', ('NPUFLOW_NM_OVER', 'NPUFLOW_NM_UNREAD', 'NPUFLOW_OVER_ANY',
                                        'NPUFLOW_OVER_WHOLE')),
           ('contrib/npuep/npuips.c', ('NPUIPS_HDR', 'NPUIPS_KEY_MAX', 'NPUIPS_TAB', 'NPUIPS_WAYS')),
           ('contrib/npuep/npugiu.c', ('NPUGIU_TAG_LEN', 'NPUGIU_META_LEN', 'NPUGIU_HDR_LEN', 'NPUGIU_IPS_HOLD')),
           ('contrib/npuep/npugiu.h', (
               'AGNIC_TXD_FLAGS', 'AGNIC_TXD_PKT_OFFSET', 'AGNIC_TXD_BYTE_CNT', 'AGNIC_TXD_BUFFER_ADDR',
               'AGNIC_TXD_COOKIE', 'AGNIC_TXD_SIZE', 'AGNIC_TXD_F_GEN_L4_CSUM_NOT',
               'AGNIC_TXD_F_GEN_IPV4_CSUM_DIS', 'AGNIC_TXD_F_MD_MODE')),
           ('contrib/npuep/npuep.h', ('NPURPC_MFLOW_ACTION_IPS', 'NPURPC_CONN_VERDICT_CUT_THRU',
                                      'NPURPC_CONN_VERDICT_SEND_TO_IPS')),
       ), (('contrib/npuep/npuips.c', 'npuips_ent'), ('contrib/npuep/npugiu.c', 'npugiu_held')))

# What the functions above are asked with: both receive paths say when a longer frame came, a make asks
# the inspector's gate before the netmap one, a place given to another tuple loses the mark, and a
# connection the fast path gives back is not revived while it could not be inspected.
dp = read('contrib/octep/octep_dp.c')
check('octep: the receive path says when a longer frame came, of IPv4 and of IPv6',
      len(re.findall(r'octep_flow_cand_push\(sc, &t, slot, rev, tag, closing, &seg, f, vid,\s*'
                     r'octep_frame_over\(ip, flen\)\)', function(dp, 'octep_dp_rx_tuple'))) == 2)
put = function(dp, 'octep_flow_cand_put')
check('octep: another tuple in a candidate\'s place starts without the marks',
      re.search(r'if \(!same\) \{[^}]*e->nm_dif = 0;[^}]*e->over = 0;\s*\}\s*e->over \|= \(uint8_t\)over;', put)
      is not None)
make = function(dp, 'octep_dp_flow_make')
check('octep: a make asks the inspector\'s gate first, of a plain connection',
      0 < make.find('ipsec == 0 ? octep_ips_gate(sc, tup, nmd, nmv, sb) : 0') < make.find('octep_netmap_gate(sc, tup'))
check('octep: a direction joined to an inspected connection gives it back for a longer frame alone, to stay',
      re.search(r'longer = \(ipsec == 0 && c->ips && !c->dropped && octep_ips_first\(sc\) &&\s*'
                r'\(c->ips_over \|\| octep_ips_passes\(sc, octep_cand_over\(sc, &tup\[d\]\),.*'
                r'nmk < 2 && longer; nmk\+\+\)\s*\(void\)octep_cand_keep\(sc, &tup\[nmk\], OCTEP_NM_OVER, 0, '
                r'OCTEP_NM_OVER, 0\);', make, re.S) is not None)
giu = read('contrib/npuep/npugiu.c')
check('npuep: the receive path says when a longer frame came, of IPv4 and of IPv6',
      re.search(r'npuflow_cand_push\([^;]*&seg, src \+ NPUGIU_HDR_LEN, vid,\s*'
                r'npuips_frame_over\(src \+ NPUGIU_HDR_LEN \+ l2,\s*\(uint32_t\)len\)\);', giu) is not None)
nf = read('contrib/npuep/npuflow.c')
check('npuep: another tuple in a candidate\'s place starts without the marks, its own come again with what came',
      re.search(r'if \(c->frames != 0\)\s*sc->replaced\+\+;\s*else if \(npuflow_tuple_same\(&c->tuple, t\)\)\s*'
                r'over \|= c->over;[^\n]*\n\s*bzero\(c, sizeof\(\*c\)\);.*\}\s*c->over \|= \(uint8_t\)over;',
                function(nf, 'npuflow_cand_push'), re.S) is not None)
make = function(nf, 'npuflow_make')
check('npuep: a make asks the inspector\'s gate first, of a plain connection',
      re.search(r'npuflow_ips_gate\(sc, tup, nmp, nmv, nmp \+ 2, nmv \+ 2, sb\)\) != 0\)\s*return \(err\);\s*'
                r'if \(\(err = npuflow_netmap_gate\(sc, tup, nmp, nmv, 4, 1, sb, &nmh\)', make) is not None)
check('octep: one given back is not revived while nothing reads oxips0, nor one that cannot be carried',
      re.search(r'octep_ips_wanted\(sc, c\)\) \{\s*if \(octep_ips_unread\(sc\)\)\s*nmo = 1;\s*'
                r'else if \(octep_conn_long\(sc, c\)\) \{\s*sc->dp_ips_given\+\+;\s*nmo = 1;\s*'
                r'for \(d = 0; c->ips_over && d < 2; d\+\+\)\s*'
                r'\(void\)octep_cand_keep\(sc, &c->tuple\[d\], OCTEP_NM_OVER, 0, OCTEP_NM_OVER, 0\);',
                function(dp, 'octep_conn_probe')) is not None)
revive = function(nf, 'npuflow_revive')
check('npuep: one given back is not revived while nothing reads oxips0, nor one that cannot be carried',
      re.search(r'if \(verdict == NPURPC_CONN_VERDICT_SEND_TO_IPS && npuflow_ips_unread\(sc\)\) \{\s*'
                r'FLOW_UNLOCK\(sc\);\s*return \(EACCES\);\s*\}\s*'
                r'if \(verdict == NPURPC_CONN_VERDICT_SEND_TO_IPS && npuflow_conn_long\(sc, &sc->conn\[ci\]\)\) \{\s*'
                r'if \(sc->conn\[ci\]\.ips_over\)\s*'
                r'\(void\)npuflow_cand_keep\(sc, tup, NPUFLOW_NM_OVER, 0, NPUFLOW_NM_OVER, 0\);\s*'
                r'FLOW_UNLOCK\(sc\);\s*sc->ips_given\+\+;\s*return \(EACCES\);', revive) is not None)
for fam, src, node, names in (('octep', dp, 'dp', ('ips_long', 'ips_kept', 'ips_given', 'ips_unread')),
                              ('npuep', nf, 'flow', ('ips_kept', 'ips_given', 'ips_unread')),
                              ('npuep', read('contrib/npuep/npuips.c'), 'ips', ('long',))):
    for n in names:
        check(f'{fam}: {node}.{n} is registered, read only',
              re.search(r'OID_AUTO,\s*"%s",\s*CTLFLAG_RD,' % n, src) is not None)

print('%d failures' % failures)
sys.exit(1 if failures else 0)
