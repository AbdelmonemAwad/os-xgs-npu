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
"""No connection is given what another carried in the same slot of octep's table (#1234).

The coprocessor of an XGS 2100 to 3300 counts what it forwards as totals of the table's slot, never started
again for the next connection there, and sends them about once a second. What came after the last message is in
the answer to a reclaim - and there is none for a connection the fast path had let go by itself, a reclaim it
refused, a table forgotten when the rules change, or a vendor version whose answer nobody has read. Such a
slot is not used again until its last message has come (dp.conn_rest).

The functions are cut out of octep_dp.c, compiled with stand-ins for the kernel, every warning fatal, and run
against a model of the coprocessor's table: its totals, the rounds it sends them in, each with the revision of
the last packet counted, whatever has become of the connection, and the reclaims it answers, refuses or leaves
unanswered. Every connection has a packet size of its own, so that whatever pf's states or a live user are
given shows whose it was. Connections are made and taken out in every way there is, the table is forgotten,
messages arrive late and memory runs out, in an order drawn from a seed, also in between where the functions
let the lock go; at the end each connection must have been given what it carried, to the byte. With dp.conn_rest
0 the same orders show the fault. The rest is asked step by step.

pf finds the states of a connection by its two ends alone, and those may be another's by the time the counts
are given: pf had let the connection go, and the next one on the same four numbers has a state of its own. In
the orders that comes at any time, and the newer state must be given nothing of the older connection's.

Regression tests for: #1516

    python3 tools/test-slot-tail.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
SEEDS = 3000		# orders; each about 200 things that happen


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


HEADER = read('contrib/octep/octep.h')
DP = read('contrib/octep/octep_dp.c')


def one(pattern, text, what):
    """What the pattern finds in the text, which must be there once."""
    found = re.findall(pattern, text, re.S | re.M)
    if len(found) != 1:
        raise AssertionError('%s: found %d times' % (what, len(found)))
    return found[0]


def function(text, name):
    return one(r'^(?:static )?(?:__inline )?[\w ]+\*?\n%s\([^;{]*?\)\n\{.*?^\}\n' % re.escape(name), text, name)


def struct(text, name):
    return one(r'^struct %s \{.*?^\}[^;\n]*;\n' % re.escape(name), text, 'struct ' + name)


def struct_of(name, fields):
    """The structure of the header with only the declarations that have one of these fields."""
    body = struct(HEADER, name)
    lines = {one(r'^\t[A-Za-z][^;/*\n]*?[\s*,]%s(?:\[[^\n;]*?\])?(?:,[^;\n]*)?;' % re.escape(f), body,
                 name + '.' + f) for f in fields}
    return 'struct %s {\n%s\n};\n' % (name, '\n'.join(sorted(lines)))


FROM_DP = ('octep_hw_diff', 'octep_hw_behind', 'octep_dp_cmsg_rx', 'octep_conn_bucket', 'octep_conn_link',
           'octep_conn_unlink', 'octep_conn_free_fill', 'octep_conn_rest_put', 'octep_conn_rested',
           'octep_conn_rest_end', 'octep_conn_rest_early', 'octep_tcp_scales', 'octep_second', 'octep_conn_alloc',
           'octep_dp_flows_forget', 'octep_conn_free', 'octep_conn_tail', 'octep_conn_takeout', 'octep_conn_age_ms',
           'octep_conn_pf_newer', 'octep_dp_handback_run', 'octep_dp_forgot_give', 'octep_conn_rest_run', 'octep_dp_table_free')

KERNEL = r'''
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <time.h>

#undef	__unused
#define	__unused	__attribute__((unused))
#undef	__aligned
#define	__aligned(n)	__attribute__((aligned(n)))
#define	CACHE_LINE_SIZE	64
#define	ETHER_HDR_LEN	14
#define	CURVNET_SET_QUIET(v)	((void)0)
#define	CURVNET_RESTORE()	((void)0)
#define	cpu_spinwait()		((void)0)
#define	atomic_thread_fence_rel()	((void)0)
struct mtx { int held; };
struct octep_live_user;

/* what went wrong first, and in which order */
static unsigned seed;
static void
wrong(int line, const char *what)
{

	printf("WRONG %s (line %d, order %u)\n", what, line, seed);
	exit(1);
}
#define	CHECK(c, what)	do { if (!(c)) wrong(__LINE__, what); } while (0)

static inline uint16_t le16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] | b[1] << 8)); }
static inline uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[1] | b[0] << 8)); }
static inline uint32_t le32dec(const void *p)
{ return (le16dec(p) | (uint32_t)le16dec((const uint8_t *)p + 2) << 16); }
static inline void le16enc(void *p, uint16_t v) { uint8_t *b = p; b[0] = (uint8_t)v; b[1] = (uint8_t)(v >> 8); }
static inline void le32enc(void *p, uint32_t v)
{ le16enc(p, (uint16_t)v); le16enc((uint8_t *)p + 2, (uint16_t)(v >> 16)); }

/* The clock, in milliseconds. */
static uint64_t now;
static const int hz = 1000;
#define	time_uptime	((time_t)(100 + now / 1000))
#define	ticks		((int)now)

/* No memory to be had for the counts of a table forgotten. */
static int no_memory, taken;
static void *
some(size_t size)
{

	if (no_memory)
		return (NULL);
	taken++;
	return (calloc(1, size));
}
static void
gone(void *p)
{

	taken -= p != NULL;
	(free)(p);
}
#define	malloc(size, type, flags)	some(size)
#define	free(p, type)			gone(p)

static unsigned
any(unsigned n)
{
	static unsigned long long x;
	static unsigned from;

	if (from != seed + 1) {
		from = seed + 1;
		x = from * 0x9e3779b97f4a7c15ULL;
	}
	x ^= x << 13;
	x ^= x >> 7;
	x ^= x << 17;
	return ((unsigned)(x >> 20) % n);
}
'''

MODEL = r'''
static struct octep_softc SC;

/* The lock: what happens while it is let go, and how many slots end their rest for one hold of it. */
static void (*meanwhile)(void);
static int within;
static uint32_t rested_before, most_ended;
#define	MA_OWNED	1
#define	MA_NOTOWNED	0
#define	mtx_assert(m, how)	CHECK((m)->held == (how), "a lock not as it must be")
static void
mtx_lock(struct mtx *m)
{

	CHECK(!m->held, "a lock taken twice");
	m->held = 1;
	rested_before = SC.dp_conn_resting;
}
static void
mtx_unlock(struct mtx *m)
{

	mtx_assert(m, MA_OWNED);
	if (SC.dp_conn_resting < rested_before && rested_before - SC.dp_conn_resting > most_ended)
		most_ended = rested_before - SC.dp_conn_resting;
	m->held = 0;
	if (meanwhile != NULL && !within) {
		within = 1;
		meanwhile();
		within = 0;
	}
}

/* ------------------------------------------------------------------ pf's connections, and what each is given */

#define	CONNS		200
#define	BYTES(i, d)	((uint64_t)(100 + 3 * (i) + 800 * (d)))		/* of each of its packets */
struct count { uint64_t pk[2], by[2]; };
static struct {
	int state;			/* pf has a state for it */
	uint64_t since[2];		/* when pf made that state: what each way's numbers find */
	int gave_up;			/* it was given less than it carried, and that was to be expected */
	struct count carried, pf;	/* since pf made that state */
	struct count all, user, sa;	/* since the beginning */
} conn[CONNS];
static int strangers;			/* what was given and was not its own, counted where that is expected */
static int may_be_wrong;

static void
tuples(int i, struct octep_pf_tuple t[2])
{

	memset(t, 0, 2 * sizeof(*t));
	t[0].sip = t[1].dip = 0x0a000000u + (uint32_t)i;
	t[0].dip = t[1].sip = 0x0b000000u + (uint32_t)i;
	t[0].sport = t[1].dport = (uint16_t)(1000 + i);
	t[0].dport = t[1].sport = 443;
	t[0].proto = t[1].proto = 6;
}
static int whose(const struct octep_pf_tuple *t) { return ((int)(t->sip & 0x00ffffffu)); }	/* either way */

static void
add(struct count *to, const uint64_t *pk, const uint64_t *by)
{
	int d;

	for (d = 0; d < 2; d++) {
		to->pk[d] += pk[d];
		to->by[d] += by[d];
	}
}

/* What a connection is given is its own: packets of its size, and no more than it has carried. */
static void
mine(int i, const uint64_t *pk, const uint64_t *by, const struct count *had, const struct count *of,
    const char *what)
{
	int d;

	for (d = 0; d < 2; d++) {
		if (by[d] == pk[d] * BYTES(i, d) && had->pk[d] + pk[d] <= of->pk[d])
			continue;
		if (!may_be_wrong)
			wrong(__LINE__, what);
		strangers++;
	}
}

static int
octep_pf_count(const struct octep_pf_tuple *t, const uint64_t *pk, const uint64_t *by)
{
	int i = whose(t);

	mtx_assert(&SC.mtx, MA_NOTOWNED);
	if (!conn[i].state)
		return (0);
	mine(i, pk, by, &conn[i].pf, &conn[i].carried, "pf's states of a connection are given another's traffic");
	add(&conn[i].pf, pk, by);
	return (1);
}

static int octep_pf_handback(const struct octep_pf_tuple *t __unused, const uint8_t *seq __unused,
    const uint8_t *scale __unused) { return (1); }

static void
octep_lu_count(struct octep_softc *sc __unused, const struct octep_conn *c, const uint64_t *pk, const uint64_t *by)
{
	int i = whose(c->tuple);

	CHECK(c->luid == i + 1, "a live user's connection is not its own");
	mine(i, pk, by, &conn[i].user, &conn[i].all, "a live user is given another's traffic");
	add(&conn[i].user, pk, by);
}

static void
octep_ipsec_flow_count(struct octep_softc *sc __unused, const struct octep_conn *c, const uint64_t *pk,
    const uint64_t *by)
{

	CHECK(c->mf[0].sa == whose(c->tuple) + 2, "an association that is not the connection's");
	add(&conn[whose(c->tuple)].sa, pk, by);
}

/* ------------------------------------------------------------------ the coprocessor's table */

#define	PLACES		420
struct place {
	struct count total;
	uint32_t state;
	int who, on[2], marked;
	uint16_t conn_rev, rev;		/* of the entry, and of the last packet counted in the slot */
};
static struct place far[PLACES];
static int far_silent, far_refuse, far_short;
#define	MESSAGES	64
static struct { uint8_t b[18 + PLACES * 22]; uint32_t len; uint64_t at; } message[MESSAGES];
static int first_message, messages;

static void
totals(uint8_t *p, const struct place *f)
{
	uint64_t by, pk;
	int d;

	for (d = 0; d < 2; d++) {
		by = f->total.by[d] & ((1ull << OCTEP_HW_BYTE_BITS) - 1);
		pk = f->total.pk[d] & OCTEP_HW_PKT_MASK;
		le32enc(p + 8 * d, (uint32_t)by);
		le32enc(p + 8 * d + 4, (uint32_t)(by >> 32) | (uint32_t)pk << OCTEP_HW_PKT_SHIFT);
	}
}

/* n packets of a connection counted in a slot, under the revision its entry has there. */
static void
far_count(struct place *f, int d, unsigned n)
{
	uint64_t pk[2] = { 0, 0 }, by[2] = { 0, 0 };

	pk[d] = n;
	by[d] = n * BYTES(f->who, d);
	add(&f->total, pk, by);
	add(&conn[f->who].carried, pk, by);
	add(&conn[f->who].all, pk, by);
	f->marked = 1;
	f->rev = f->conn_rev;
}

/* One of its rounds: the totals of every slot something was counted in, a burst for each, on their way. */
static void
far_round(uint64_t delay)
{
	uint8_t *b, *p;
	uint32_t i, n = 0;

	CHECK(messages < MESSAGES, "the model's queue is full");
	b = message[(first_message + messages) % MESSAGES].b;
	memset(b, 0, ETHER_HDR_LEN + 8);
	b[12] = OCTEP_CMSG_ETHERTYPE >> 8;
	b[13] = OCTEP_CMSG_ETHERTYPE & 0xff;
	b[ETHER_HDR_LEN + 2] = OCTEP_CMSG_TYPE_CONN_STATS;
	b[ETHER_HDR_LEN + 3] = OCTEP_CMSG_VERSION;
	p = b + ETHER_HDR_LEN + 8;
	for (i = 0; i < PLACES; i++) {
		if (!far[i].marked)
			continue;
		far[i].marked = 0;
		le32enc(p, i);
		totals(p + 4, &far[i]);
		le16enc(p + 20, far[i].rev);
		p += 22;
		n++;
	}
	if (n == 0)
		return;
	CHECK(n < 256, "more bursts than a message has");
	le16enc(b + ETHER_HDR_LEN + 4, (uint16_t)n);
	b[ETHER_HDR_LEN + 6] = (uint8_t)n;
	message[(first_message + messages) % MESSAGES].len = (uint32_t)(p - b);
	message[(first_message + messages) % MESSAGES].at = now + delay;
	messages++;
}

static void
arrive(void)
{
	uint8_t b[sizeof(message[0].b)];
	uint32_t len;

	while (messages > 0 && message[first_message].at <= now) {
		len = message[first_message].len;
		memcpy(b, message[first_message].b, len);
		first_message = (first_message + 1) % MESSAGES;
		messages--;
		octep_dp_cmsg_rx(&SC, b, len);
	}
}

int
octep_rpc_mflow_set(struct octep_softc *sc __unused, struct octep_conn *c, int d, int state)
{

	if (far_silent)
		return (ETIMEDOUT);
	far[c->idx].on[d] = state == OCTEP_MFLOW_STATE_ACTIVE;
	return (0);
}

int
octep_rpc_conn_read(struct octep_softc *sc __unused, uint32_t idx, uint32_t *state, uint32_t *rev,
    uint32_t *retrans __unused)
{

	if (far_silent)
		return (ETIMEDOUT);
	*state = far[idx].state;
	*rev = far[idx].conn_rev;
	return (0);
}

int
octep_rpc_conn_reclaim(struct octep_softc *sc, const struct octep_conn *c, uint8_t *seq)
{
	struct place *f = &far[c->idx];
	struct place other = *f;

	if (far_silent)
		return (ETIMEDOUT);
	if (far_refuse || f->conn_rev != c->conn_rev ||
		(f->state != OCTEP_CONN_VALID && f->state != OCTEP_CONN_RECLAIM_PENDING))
		return (EIO);
	f->state = OCTEP_CONN_RECLAIMED;
	memset(sc->rpc_last_reply, 0, sizeof(sc->rpc_last_reply));
	if (sc->rpc_sfos != 22)			/* what another version says there is not known: not this */
		other.total.pk[0] += 1000;
	totals(sc->rpc_last_reply + OCTEP_RECLAIM_OFF_TOTALS, &other);
	sc->rpc_last_len = far_short == 2 ? 8 : far_short ? OCTEP_TCP_SEQ_LEN : OCTEP_RECLAIM_ANSWER_LEN;
	if (seq != NULL) {
		if (sc->rpc_last_len < OCTEP_TCP_SEQ_LEN)
			return (EMSGSIZE);
		memcpy(seq, sc->rpc_last_reply, OCTEP_TCP_SEQ_LEN);
	}
	return (0);
}

/* ------------------------------------------------------------------ the rest of the driver */

static void octep_dp_mirror(struct octep_softc *sc __unused, const uint8_t *p __unused, const uint8_t *end __unused)
{ wrong(__LINE__, "a copy of a frame"); }
static void octep_hb_answer(struct octep_softc *sc __unused, uint32_t seq __unused) { wrong(__LINE__, "a heartbeat"); }
static void octep_dp_lif_count(struct octep_softc *sc __unused, uint32_t lif __unused, const uint8_t *p __unused)
{ wrong(__LINE__, "a port's count"); }
static void octep_dp_lif_over(struct octep_softc *sc __unused) { wrong(__LINE__, "the ports' counts"); }
static uint16_t
octep_lu_of(const struct octep_softc *sc __unused, const struct octep_pf_tuple *t, uint8_t *side)
{ *side = 0; return ((uint16_t)(whose(t) + 1)); }
static void octep_nhop_put(struct octep_softc *sc __unused, uint32_t i __unused) { }
static int
octep_pf_state_newer(const struct octep_pf_tuple *t, uint64_t age)
{
	int i = whose(t);

	mtx_assert(&SC.mtx, MA_NOTOWNED);
	return (conn[i].state && now - conn[i].since[t->sip >> 24 == 0x0b] < age);
}
/* The window's numbers as the reclaim answers them; and pf has the connection established. */
static int
octep_tcp_numbers(struct octep_softc *sc __unused, struct octep_conn *c __unused,
    const struct octep_pf_tuple *t __unused, const struct octep_tcp_seg *s __unused, uint8_t *seq __unused)
{ return (1); }
static int octep_pf_settled(const struct octep_pf_tuple *t __unused) { return (1); }
/* Whose the state on a connection's numbers is, once pf has had its end: the next one's, where a step says so. */
static int others_now;
static int octep_conn_pf_own(const struct octep_pf_tuple *t __unused, int over) { return (!over || !others_now); }
static uint32_t octep_flow_cand_slot(const struct octep_pf_tuple *t __unused) { return (0); }
static void octep_cand_hold(struct octep_softc *sc __unused, uint32_t s __unused) { }
static int octep_flow_cand_word_try(struct octep_flow_cand_slot *cs __unused) { return (1); }
static void octep_flow_cand_word_drop(struct octep_flow_cand_slot *cs __unused) { }
'''

STEPS = r'''
/* Every slot is in one place: in use, at rest or free. */
static void
whole(void)
{
	static uint8_t seen[PLACES];
	uint32_t i, k, n = 0;

	memset(seen, 0, sizeof(seen));
	for (i = 0; i < SC.dp_conn_nfree; i++, n++) {
		CHECK(SC.dp_conn_free[i] >= 2 && !seen[SC.dp_conn_free[i]], "a slot is free twice");
		seen[SC.dp_conn_free[i]] = 1;
	}
	for (i = SC.dp_conn_rest_first, k = 0; k < SC.dp_conn_resting; k++, n++) {
		CHECK(i >= 2 && !seen[i], "a slot rests and is free, or rests twice");
		CHECK(SC.dp_conn[i].hw_rest != 0 && !SC.dp_conn[i].used, "a slot in the line does not rest");
		CHECK(k + 1 < SC.dp_conn_resting || i == SC.dp_conn_rest_last, "the line does not end with its last");
		seen[i] = 1;
		i = SC.dp_conn[i].live_pos;
	}
	for (i = 0; i < SC.dp_conn_nlive; i++, n++) {
		k = SC.dp_conn_live[i];
		CHECK(k >= 2 && !seen[k] && SC.dp_conn[k].used, "a slot in use is somewhere else as well");
		CHECK(SC.dp_conn[k].hw_rest == 0 && SC.dp_conn[k].live_pos == i, "a slot in use rests");
		seen[k] = 1;
	}
	CHECK(n == SC.dp_conn_cap - 2 || SC.dp_conn_max < SC.dp_conn_cap, "a slot is lost");
	CHECK(SC.dp_conn_used == SC.dp_conn_nlive, "how many are in use");
}

/* The appliance from its start: a table of so many slots, some with a history. */
static void
start(int version, uint32_t places)
{
	uint32_t i;
	int d;

	meanwhile = NULL;
	within = 0;
	octep_dp_table_free(&SC);
	CHECK(taken == 0, "memory not given back");
	memset(&SC, 0, sizeof(SC));
	memset(far, 0, sizeof(far));
	memset(conn, 0, sizeof(conn));
	far_silent = far_refuse = far_short = no_memory = 0;
	first_message = messages = 0;
	strangers = may_be_wrong = 0;
	most_ended = 0;
	now = 0;
	CHECK(places <= PLACES, "more slots than the model has");
	SC.rpc_sfos = version;
	SC.dp_conn_cap = SC.dp_conn_max = places;
	SC.dp_conn_hbits = 9;
	SC.dp_conn = some(places * sizeof(*SC.dp_conn));
	SC.dp_conn_free = some(places * sizeof(*SC.dp_conn_free));
	SC.dp_conn_live = some(places * sizeof(*SC.dp_conn_live));
	SC.dp_conn_head = some(sizeof(*SC.dp_conn_head) << SC.dp_conn_hbits);
	SC.dp_hw_to_pf = 1;
	SC.dp_conn_rest = OCTEP_CONN_REST;
	SC.dp_hw_tail_answer = 1;
	octep_conn_free_fill(&SC);
	/* totals about to begin again from 0, in some */
	for (i = 0; i < places; i += 3) {
		for (d = 0; d < 2; d++) {
			far[i].total.by[d] = (1ull << OCTEP_HW_BYTE_BITS) - 900;
			far[i].total.pk[d] = OCTEP_HW_PKT_MASK - 5;
		}
		uint8_t b[16];
		totals(b, &far[i]);
		for (d = 0; d < 2; d++) {
			SC.dp_conn[i].hw_raw[d][0] = le32dec(b + 8 * d);
			SC.dp_conn[i].hw_raw[d][1] = le32dec(b + 8 * d + 4);
		}
	}
	for (i = 0; i < CONNS; i++)
		conn[i].state = 1;
}

static struct octep_conn *
of(int i)
{
	uint32_t k;

	for (k = 0; k < SC.dp_conn_nlive; k++)
		if (whose(SC.dp_conn[SC.dp_conn_live[k]].tuple) == i)
			return (&SC.dp_conn[SC.dp_conn_live[k]]);
	return (NULL);
}

/* A connection put in hardware: its slot, 0 when the table is full. */
static uint32_t
make(int i)
{
	static const struct octep_pf_state st;
	struct octep_pf_tuple t[2];
	struct octep_conn *c;
	struct place *f;
	int d;

	tuples(i, t);
	mtx_lock(&SC.mtx);
	if (of(i) != NULL) {
		mtx_unlock(&SC.mtx);
		return (1);
	}
	c = octep_conn_alloc(&SC, &st, t, 0, 7, 1, 0, 0, NULL, 0);
	if (c == NULL) {
		mtx_unlock(&SC.mtx);
		return (0);
	}
	CHECK(c->hw_pkts[0] + c->hw_pkts[1] + c->hw_pf_pkts[0] + c->hw_pf_pkts[1] == 0, "a new connection's counts");
	c->ipsec = i & 1;
	c->tcp_on = (i & 2) != 0;
	f = &far[c->idx];
	f->state = OCTEP_CONN_VALID;
	f->conn_rev = c->conn_rev;
	f->who = i;
	for (d = 0; d < 2; d++) {
		c->mf[d].state = OCTEP_MF_PROGRAMMED;
		c->mf[d].sa = (uint16_t)(i + 2);
		f->on[d] = 1;
	}
	whole();
	mtx_unlock(&SC.mtx);
	return (c->idx);
}

static void
carry(int i, int d, unsigned n)
{
	struct octep_conn *c = of(i);

	if (c != NULL && far[c->idx].on[d] && far[c->idx].state == OCTEP_CONN_VALID)
		far_count(&far[c->idx], d, n);
}

/* Taken out, and what its frames under way in the fast path still add to the slot, where nothing asked last. */
static int
out(int i, int how, unsigned late)
{
	struct octep_conn *c;
	struct place *f;
	int err;

	mtx_lock(&SC.mtx);
	c = of(i);
	if (c == NULL) {
		mtx_unlock(&SC.mtx);
		return (0);
	}
	f = &far[c->idx];
	err = octep_conn_takeout(&SC, c, how);
	if (err == 0 && late != 0 && SC.dp_conn_resting != 0 && &SC.dp_conn[SC.dp_conn_rest_last] == c)
		far_count(f, 0, late);
	whole();
	mtx_unlock(&SC.mtx);
	octep_dp_handback_run(&SC);
	return (err);
}

/* The rules are loaded again: every microflow is gone, and the entries stay as they are. */
static void
bump(unsigned late)
{
	uint32_t i;
	int d;

	mtx_lock(&SC.mtx);
	octep_dp_flows_forget(&SC);
	for (i = 0; i < PLACES; i++) {
		if (late != 0 && far[i].on[0])
			far_count(&far[i], 0, late);
		for (d = 0; d < 2; d++)
			far[i].on[d] = 0;
	}
	CHECK(SC.dp_conn_nlive == 0, "a connection is not forgotten");
	whole();
	mtx_unlock(&SC.mtx);
	octep_dp_forgot_give(&SC);
}

static void
poll(void)
{

	octep_conn_rest_run(&SC);
	octep_dp_handback_run(&SC);
}

static void
second(void)
{

	far_round(0);
	arrive();
	now += 1000;
	poll();
}

/* What pf's states of a connection have, of the packets it carried. */
static void
has(int i, unsigned first, unsigned second_way, const char *what)
{

	CHECK(conn[i].pf.pk[0] == first && conn[i].pf.pk[1] == second_way &&
		conn[i].pf.by[0] == first * BYTES(i, 0) && conn[i].pf.by[1] == second_way * BYTES(i, 1), what);
}

/* ------------------------------------------------------------------ in any order */

#define	FEW	8		/* the connections of an order */
static uint64_t next_round, next_poll;
static uint64_t seen_late, seen_cut, seen_nobody, seen_forgot, seen_refused, seen_unasked, seen_unread, seen_tail,
    seen_timeouts, seen_whole, seen_newer, seen_strangers, seen_wrong;

/* pf passes the first packet of a connection, and has a new state for it: whatever it had before is not in it. */
static void
new_state(int i)
{

	now++;
	conn[i].state = 1;
	conn[i].since[0] = conn[i].since[1] = now;
	memset(&conn[i].carried, 0, sizeof(conn[i].carried));
	memset(&conn[i].pf, 0, sizeof(conn[i].pf));
	conn[i].gave_up = 0;
}

/* Is anything of a connection still to be given to pf? */
static int
owed(int i)
{
	uint32_t k, s;

	for (s = SC.dp_conn_rest_first, k = 0; k < SC.dp_conn_resting; k++, s = SC.dp_conn[s].live_pos)
		if (whose(SC.dp_conn[s].tuple) == i && SC.dp_conn[s].hw_rest == OCTEP_REST_GIVE)
			return (1);
	for (k = 0; k < SC.dp_hb_n; k++)
		if (whose(SC.dp_hb[k].tuple) == i)
			return (1);
	return (0);
}

static void
event(void)
{
	struct octep_conn *c;
	int d, i = (int)any(FEW);
	static const int ways[] = { 1, 1, 1, 0, OCTEP_TAKEOUT_GIVEN, OCTEP_TAKEOUT_GONE };

	far_silent = any(12) == 0;
	far_refuse = any(5) == 0;
	far_short = any(8) == 0 ? 1 + (int)any(2) : 0;
	no_memory = any(3) == 0;
	c = of(i);
	switch (any(14)) {
	case 0: case 1: case 2: case 3: case 4:
		carry(i, (int)any(2), 1 + any(9));
		break;
	case 5: case 6: case 7:
		if (!conn[i].state && c != NULL)
			break;
		if (!conn[i].state) {
			seen_newer += owed(i);	/* with something of the one before still to be given */
			new_state(i);
		}
		(void)make(i);
		break;
	case 8: case 9: case 10:
		if (c == NULL)
			break;
		d = ways[any(6)];
		if (d == OCTEP_TAKEOUT_GONE) {
			conn[i].state = 0;
			conn[i].gave_up = 1;
		} else if (d == 0)		/* the fast path has let it go by itself, or another is in its place */
			far[c->idx].state = OCTEP_CONN_RECLAIMED;
		else if (d == OCTEP_TAKEOUT_GIVEN)
			far[c->idx].state = OCTEP_CONN_RECLAIM_PENDING;
		if (out(i, d, any(3)) == ETIMEDOUT)
			seen_timeouts++;
		break;
	case 11:
		if (any(4) == 0)
			bump(any(3));
		break;
	default:				/* the keep-alive's visit: what it was not given so far */
		if (c == NULL)
			break;
		mtx_lock(&SC.mtx);
		uint64_t pk[2], by[2];
		struct octep_pf_tuple t[2] = { c->tuple[0], c->tuple[1] };
		for (d = 0; d < 2; d++) {
			pk[d] = c->hw_pkts[d] - c->hw_pf_pkts[d];
			by[d] = c->hw_bytes[d] - c->hw_pf_bytes[d];
			c->hw_pf_pkts[d] = c->hw_pkts[d];
			c->hw_pf_bytes[d] = c->hw_bytes[d];
		}
		mtx_unlock(&SC.mtx);
		(void)octep_pf_count(t, pk, by);
	}
	far_silent = far_refuse = far_short = no_memory = 0;
}

static void
passes(unsigned ms)
{

	for (; ms > 0; ms--, now++) {
		if (now >= next_round) {
			next_round += 1000;
			far_round(any(150));
		}
		arrive();
		if (now >= next_poll) {
			next_poll += 1000;
			poll();
		}
	}
}

static void
between(void)
{

	if (any(3) == 0)
		event();
}

static void
in_any_order(uint32_t rest)
{
	static const int versions[] = { 22, 22, 21, 23 };
	int d, i, n;

	/* most with room for every connection to rest, some with a table that is soon full */
	start(versions[any(4)], any(4) == 0 ? 2 + 4 + any(8) : 2 + 150);
	SC.dp_conn_rest = rest;
	SC.dp_hw_tail_answer = any(4) != 0;
	SC.dp_tcp_window = any(2);
	may_be_wrong = rest == 0;
	next_round = any(1000);
	next_poll = any(1000);
	meanwhile = between;
	for (n = 0; n < 200; n++) {
		event();
		passes(any(60));
		whole();
	}
	meanwhile = NULL;
	for (i = 0; i < FEW; i++)
		(void)out(i, 1, 0);
	passes(8000);
	CHECK(SC.dp_conn_resting == 0 && SC.dp_conn_nlive == 0 && SC.dp_hb_n == 0, "something is left");
	whole();
	if (SC.dp_conn_rest_cut == 0 && !may_be_wrong)
		for (i = 0; i < FEW; i++)
			for (d = 0; d < 2; d++) {
				CHECK(conn[i].gave_up || conn[i].pf.pk[d] == conn[i].carried.pk[d],
					"pf's states of a connection miss what it carried");
				CHECK(conn[i].user.pk[d] == conn[i].all.pk[d], "a live user misses what it carried");
				CHECK((i & 1) == 0 || conn[i].sa.pk[d] == conn[i].all.pk[d],
					"an association's count is not what it carried");
				seen_whole += conn[i].carried.pk[d];
			}
	CHECK(SC.dp_hw_pf_lost == 0 || rest == 0, "counts were lost");
	CHECK(SC.dp_hw_bad == 0, "a message not read to its end");
	seen_late += SC.dp_hw_tail_late;
	seen_cut += SC.dp_conn_rest_cut;
	seen_nobody += SC.dp_hw_tail_nobody;
	seen_forgot += SC.dp_flow_forgot;
	seen_refused += SC.dp_reclaim_refused;
	seen_unasked += SC.dp_hw_tail_unasked;
	seen_unread += SC.dp_hw_tail_unread;
	seen_tail += SC.dp_hw_tail;
	seen_strangers += (uint64_t)strangers;
	seen_wrong += strangers != 0;
}

/* ------------------------------------------------------------------ step by step */

/* One connection let go of in a way that says nothing of its last packets, and another made at once. */
static void
let_go(const char *what, int how, uint64_t *count)
{
	uint32_t slot, other;

	slot = make(0);
	CHECK(slot == 2, "the lowest slot first");
	of(0)->tcp_on = SC.dp_tcp_window != 0;
	carry(0, 0, 10);
	carry(0, 1, 4);
	far_round(0);
	arrive();
	carry(0, 0, 7);				/* and no message of these yet */
	carry(0, 1, 2);
	if (how == 0)
		far[slot].state = OCTEP_CONN_RECLAIMED;
	CHECK(out(0, how, 0) == 0 && *count == 1, what);
	has(0, 10, 4, "what the messages had said is given with the take-out");
	CHECK(SC.dp_conn_resting == 1 && SC.dp_conn_used == 0, "the slot rests");
	other = make(2);
	CHECK(other == 3, "the next connection has another slot");
	carry(2, 0, 5);
	far_round(0);
	arrive();
	CHECK(SC.dp_hw_tail_late == 1 && SC.dp_hw_stale == 0, "the last message is the connection's");
	CHECK(of(2)->hw_pkts[0] == 5 && of(2)->hw_bytes[0] == 5 * BYTES(2, 0), "and the next one's is its own");
	has(0, 10, 4, "pf is given it at the end of the rest");
	now += 1000;
	poll();
	now += 1000;
	poll();
	CHECK(SC.dp_conn_resting == 1 && SC.dp_conn_nfree == SC.dp_conn_cap - 2 - 2, "two seconds are not enough");
	now += 1000;
	poll();
	CHECK(SC.dp_conn_resting == 0 && SC.dp_conn[slot].hw_rest == 0, "three are");
	has(0, 17, 6, "and pf has all of it");
	CHECK(conn[0].user.pk[0] == 17 && conn[0].user.pk[1] == 6, "and its live user");
	CHECK(make(3) == slot, "the slot is used again");
	carry(3, 0, 6);
	far_round(0);
	arrive();
	CHECK(of(3)->hw_pkts[0] == 6 && of(3)->hw_bytes[0] == 6 * BYTES(3, 0), "from where its totals stood");
	CHECK(SC.dp_hw_tail_nobody == 0 && SC.dp_conn_rest_cut == 0 && SC.dp_hw_pf_lost == 0, "nothing is lost");
	whole();
}

static void
no_last_totals(void)
{
	static const int others[] = { 21, 23, 0 };
	unsigned k;

	start(22, 50);
	far_refuse = 1;
	let_go("a reclaim refused", 1, &SC.dp_reclaim_refused);
	start(22, 50);
	let_go("nothing asked", 0, &SC.dp_hw_tail_unasked);
	for (k = 0; k < 3; k++) {
		start(others[k], 50);
		let_go("the answer of a version not read", 1, &SC.dp_hw_tail_unread);
	}
	start(22, 50);
	SC.dp_hw_tail_answer = 0;
	let_go("no answer wanted", 1, &SC.dp_hw_tail_unread);
	start(22, 50);
	far_short = 1;
	let_go("an answer without the totals", 1, &SC.dp_hw_tail_unread);
	start(22, 50);
	far_short = 2;
	SC.dp_tcp_window = 1;
	let_go("an answer without the window that was wanted of it", 1, &SC.dp_hw_tail_unread);
}

/* An answer that says less than the last message did is not believed. */
static void
an_answer_behind(void)
{
	uint32_t slot;

	start(22, 50);
	slot = make(0);
	carry(0, 0, 50);
	far_round(0);
	arrive();
	far[slot].total.pk[0] -= 30;
	CHECK(out(0, 1, 0) == 0 && SC.dp_hw_tail_odd == 1 && SC.dp_hw_tail == 0, "an answer behind");
	far[slot].total.pk[0] += 30;
	CHECK(SC.dp_conn_resting == 1, "the slot rests");
	far_count(&far[slot], 0, 5);
	second();
	second();
	second();
	has(0, 55, 0, "and what came is given");
}

/* Where the answer says it, nothing changes: the slot is the next connection's, and its totals are right. */
static void
answered(void)
{
	int i;

	start(22, 50);
	for (i = 0; i < 20; i++) {
		CHECK(make(i) == 2, "the slot let go last is used first");
		carry(i, 0, 10);
		if (i % 3 == 0) {
			far_round(0);
			arrive();
		}
		carry(i, 0, 3);
		carry(i, 1, 1);
		CHECK(out(i, i % 2 ? 1 : OCTEP_TAKEOUT_GIVEN, 0) == 0, "taken out");
		has(i, 13, 1, "all of it at the take-out");
		CHECK(SC.dp_conn_resting == 0, "nothing rests");
	}
	CHECK(SC.dp_hw_tail == 20 && SC.dp_hw_tail_unread + SC.dp_hw_tail_unasked + SC.dp_hw_tail_late == 0, "counted");
}

/* The rules are loaded again: all are forgotten, and made again at once. */
static void
rules_again(int memory)
{
	uint32_t was[3];
	int i;

	start(22, 50);
	for (i = 0; i < 3; i++) {
		was[i] = make(i);
		carry(i, 0, 10);
	}
	far_round(0);
	arrive();
	for (i = 0; i < 3; i++)
		carry(i, 0, 100);
	no_memory = !memory;
	bump(0);
	for (i = 0; i < 3; i++)
		has(i, memory ? 10 : 0, 0, "what the messages had said, at once where there is memory for it");
	CHECK(SC.dp_conn_resting == 3 && SC.dp_flow_forgot == 3 && SC.dp_hw_pf_lost == 0, "their slots rest");
	for (i = 2; i >= 0; i--) {		/* and in another order */
		CHECK(make(i) > was[2], "none of those slots is used");
		carry(i, 0, 5);
	}
	for (i = 0; i < 4; i++)
		second();
	for (i = 0; i < 3; i++) {
		CHECK(of(i)->hw_pkts[0] == 5, "what it carried since is the new entry's");
		CHECK(out(i, 1, 0) == 0, "taken out");
		has(i, 115, 0, "and none of the rest is missing, or another's");
	}
	CHECK(SC.dp_hw_tail_late == 3 && SC.dp_hw_pf_lost == 0, "counted");
	/* without a rest they are lost where there is no memory, as before */
	start(22, 50);
	SC.dp_conn_rest = 0;
	make(0);
	carry(0, 0, 10);
	far_round(0);
	arrive();
	no_memory = !memory;
	bump(0);
	CHECK(SC.dp_conn_resting == 0 && SC.dp_hw_pf_lost == !memory && SC.dp_conn_nfree == 48, "no rest");
	CHECK(SC.dp_conn_free[47] == 2 && SC.dp_conn_free[0] == 49, "and the lowest slot on top");
}

/* A table with no free slot: the one that has rested longest is used early, and nobody is given what is in it. */
static void
none_free(void)
{
	int k;

	start(23, 2 + 2);
	/* a message on its way since before the last packets, and those in one with the next connection's */
	CHECK(make(0) == 2 && make(1) == 3, "both slots in use");
	carry(0, 0, 20);
	far_round(0);
	carry(0, 0, 9);
	CHECK(out(0, 1, 0) == 0 && make(2) == 2, "used again at once");
	CHECK(SC.dp_conn_rest_cut == 1 && SC.dp_conn_resting == 0, "and counted");
	arrive();
	CHECK(SC.dp_hw_stale == 1 && SC.dp_hw_tail_nobody == 0, "the first message is the one before's alone");
	carry(2, 0, 4);
	far_round(0);
	arrive();
	CHECK(of(2)->hw_pkts[0] == 0 && of(2)->hw_bytes[0] == 0 && SC.dp_hw_tail_nobody == 1, "and this one nobody's");
	carry(2, 0, 7);
	far_round(0);
	arrive();
	CHECK(of(2)->hw_pkts[0] == 7 && SC.dp_hw_tail_nobody == 1, "and the rest its own");
	/* both in one message: nothing says which is whose */
	SC.dp_hw_tail_nobody = 0;
	carry(1, 0, 9);
	CHECK(out(1, 1, 0) == 0 && make(3) == 3, "the other slot");
	carry(3, 0, 4);
	far_round(0);
	arrive();
	CHECK(of(3)->hw_pkts[0] == 0 && of(3)->hw_bytes[0] == 0 && SC.dp_hw_tail_nobody == 1, "given to nobody");
	CHECK(conn[3].user.pk[0] == 0 && conn[1].user.pk[0] == 0, "nor to a user");
	CHECK(conn[3].sa.pk[0] == 13, "but to the association, whose numbers may not be behind");
	carry(3, 0, 6);
	far_round(0);
	arrive();
	CHECK(of(3)->hw_pkts[0] == 6 && SC.dp_hw_tail_nobody == 1, "and what comes after it is its own");
	has(1, 0, 0, "the first one is given none of it");
	/* and the same where a reclaim's answer comes before any message */
	start(22, 2 + 1);
	far_refuse = 1;
	CHECK(make(0) == 2, "the one slot");
	carry(0, 0, 9);
	CHECK(out(0, 1, 0) == 0 && make(3) == 2, "used again at once");
	far_refuse = 0;
	carry(3, 0, 4);
	CHECK(out(3, 1, 0) == 0 && SC.dp_hw_tail_nobody == 1 && SC.dp_hw_tail == 0, "the answer has both");
	has(3, 0, 0, "given to nobody");
	CHECK(conn[3].sa.pk[0] == 13 && SC.dp_conn_resting == 0, "but to the association; and the slot is right now");
	CHECK(make(4) == 2, "the next");
	carry(4, 0, 3);
	CHECK(out(4, 1, 0) == 0, "taken out");
	has(4, 3, 0, "has its own");
	/* one that had rested long enough when the table was full is as good as any, though no poll has come */
	far_refuse = 1;
	CHECK(make(5) == 2, "and the next");
	carry(5, 0, 8);
	CHECK(out(5, 1, 0) == 0, "with no answer");
	far_refuse = 0;
	far_round(0);
	arrive();
	now += 3000;
	CHECK(make(6) == 2 && SC.dp_conn_rest_cut == 1 && of(6)->hw_raw_ans == 0, "not counted as early");
	carry(6, 0, 2);
	CHECK(out(6, 1, 0) == 0, "taken out");
	has(5, 8, 0, "the one before");
	has(6, 2, 0, "and this one, have all of theirs");
	/* used early, and let go of in the same way with nothing counted: after a whole rest its totals are right */
	start(23, 2 + 1);
	CHECK(make(0) == 2, "the one slot");
	carry(0, 0, 9);
	CHECK(out(0, 1, 0) == 0 && make(1) == 2 && out(1, 1, 0) == 0, "used early, and let go");
	for (k = 0; k < 4; k++)
		second();
	CHECK(SC.dp_conn_resting == 0 && SC.dp_hw_stale == 1, "a whole rest");
	CHECK(make(2) == 2, "the next");
	carry(2, 0, 3);
	far_round(0);
	arrive();
	CHECK(of(2)->hw_pkts[0] == 3 && SC.dp_hw_tail_nobody == 0, "has its first counts");
	/* a slot past what the board takes is no help */
	start(23, 2 + 2);
	CHECK(make(0) == 2 && make(1) == 3, "both slots in use");
	SC.dp_conn_max = 3;
	CHECK(out(1, 1, 0) == 0 && make(2) == 0 && SC.dp_auto_full == 1, "no slot, and said");
	CHECK(out(0, 1, 0) == 0 && make(2) == 2, "the other one is");
	CHECK(make(3) == 0 && SC.dp_auto_full == 2, "none in use is given away");
}

/* What the queue to pf has no room for at the take-out is given at the end; without a rest it is lost. */
static void
no_room(void)
{
	int k, rest;

	for (rest = 3; rest >= 0; rest -= 3) {
		start(23, 50);
		SC.dp_conn_rest = (uint32_t)rest;
		make(0);
		carry(0, 0, 10);
		far_round(0);
		arrive();
		carry(0, 0, 2);
		mtx_lock(&SC.mtx);
		SC.dp_hb_n = OCTEP_HB_MAX;
		for (k = 0; k < OCTEP_HB_MAX; k++)
			memset(&SC.dp_hb[k], 0, sizeof(SC.dp_hb[k]));
		CHECK(octep_conn_takeout(&SC, of(0), 1) == 0, "taken out");
		mtx_unlock(&SC.mtx);
		CHECK(SC.dp_hw_pf_lost == (rest == 0), "lost only without a rest");
		octep_dp_handback_run(&SC);
		has(0, 0, 0, "nothing yet");
		for (k = 0; k < 4; k++)
			second();
		has(0, rest != 0 ? 12 : 0, 0, "and then all of it");
	}
	/* no room at its end either, where the slot has to be used: lost, and counted */
	start(23, 2 + 1);
	make(0);
	carry(0, 0, 10);
	CHECK(out(0, 1, 0) == 0, "taken out");
	far_round(0);
	arrive();
	SC.dp_hb_n = OCTEP_HB_MAX;
	CHECK(make(1) == 2 && SC.dp_hw_pf_lost == 1 && SC.dp_hb_n == OCTEP_HB_MAX, "lost and counted");
	SC.dp_hb_n = 0;
}

/* pf had let it go: what comes is nobody's in pf, though pf has a new state for the same two ends by then. */
static void
nobody_left(void)
{
	int k;

	start(22, 50);
	far_refuse = 1;
	make(0);
	carry(0, 0, 10);
	far_round(0);
	arrive();
	carry(0, 0, 7);
	conn[0].state = 0;
	CHECK(out(0, OCTEP_TAKEOUT_GONE, 0) == 0 && SC.dp_conn_resting == 1, "the slot rests all the same");
	new_state(0);
	for (k = 0; k < 4; k++)
		second();
	has(0, 0, 0, "the new state is given nothing");
	CHECK(conn[0].user.pk[0] == 17, "its live user had carried it");
	/* and where pf's states are not to be given anything, none is */
	start(23, 50);
	SC.dp_hw_to_pf = 0;
	make(0);
	carry(0, 0, 10);
	CHECK(out(0, 1, 0) == 0, "taken out");
	for (k = 0; k < 4; k++)
		second();
	has(0, 0, 0, "nothing given where nothing is asked for");
	CHECK(SC.dp_conn_resting == 0 && SC.dp_hw_tail_late == 1, "the slot is back");
}

/* pf has had its end (over in the entry), and the state on its numbers is its own still, or the next one's by then. */
static void
the_next_has_them(void)
{
	int k, own;

	for (own = 0; own < 2; own++) {
		start(22, 50);
		far_refuse = 1;
		make(0);
		of(0)->over = 1;
		others_now = !own;
		carry(0, 0, 10);
		far_round(0);
		arrive();
		carry(0, 0, 7);
		CHECK(out(0, OCTEP_TAKEOUT_GIVEN, 0) == 0 && SC.dp_conn_resting == 1, "the slot rests");
		has(0, own ? 10 : 0, 0, "what the messages had said, to its own state alone");
		for (k = 0; k < 4; k++)
			second();
		has(0, own ? 17 : 0, 0, "and the rest of it at the end of the rest");
		/* the same place in the queue to pf, for one that goes on */
		make(2);
		carry(2, 0, 5);
		CHECK(out(2, 1, 0) == 0 && SC.dp_conn_resting == 1, "another rests");
		for (k = 0; k < 4; k++)
			second();
		has(2, 5, 0, "its own counts are given");
		/* and where the rules are loaded again */
		make(4);
		of(4)->over = 1;
		carry(4, 0, 6);
		far_round(0);
		arrive();
		bump(0);
		has(4, own ? 6 : 0, 0, "what it had counted when it was forgotten, to its own state alone");
		others_now = 0;
	}
}

/* pf has let the first connection go, and the next one on its four numbers has a state: once, where the lock is let go. */
static int older;		/* the way whose numbers find a state as old as the first connection: its own, or neither (2) */
static void
the_next_one(void)
{

	meanwhile = NULL;
	new_state(0);
	if (older < 2)
		conn[0].since[older] = 0;
}

/* A newer connection has the four numbers by the time the counts are given: none of them are its own. */
static void
a_newer_one(void)
{
	int k, when;

	for (when = 0; when < 3 * 3; when++) {
		start(22, 50);
		older = when / 3;
		far_refuse = when % 3 == 1;
		make(0);
		carry(0, 0, 10);
		far_round(0);
		arrive();
		carry(0, 0, 7);
		now += 20;
		meanwhile = when % 3 == 1 ? NULL : the_next_one;
		if (when % 3 == 2)
			bump(0);			/* what it had counted when it was forgotten */
		else
			CHECK(out(0, 1, 0) == 0, "taken out");	/* what the take-out queued */
		CHECK(meanwhile == NULL, "the next one has come");
		has(0, when % 3 == 1 ? 10 : 0, 0, "nothing for the next one");
		if (when % 3 == 1)
			the_next_one();			/* what came while the slot rested */
		for (k = 0; k < 4; k++)
			second();
		has(0, 0, 0, "and nothing later");
		CHECK(SC.dp_conn_resting == 0 && conn[0].user.pk[0] == 17, "its live user has all of it");
		make(0);
		carry(0, 0, 3);
		CHECK(out(0, 0, 0) == 0, "taken out");
		for (k = 0; k < 4; k++)
			second();
		has(0, 3, 0, "and the next one has what it carried itself");
	}
}

/* The knob set to 0 while some rest: they are back at the next poll, and a table forgotten meanwhile is whole. */
static void
the_knob(void)
{
	int i, k;

	start(23, 50);
	for (i = 0; i < 6; i++)
		make(i);
	CHECK(out(0, 1, 0) == 0 && out(1, 1, 0) == 0 && SC.dp_conn_resting == 2, "two rest");
	SC.dp_conn_rest = 0;
	CHECK(out(2, 1, 0) == 0 && SC.dp_conn_resting == 2, "the next does not");
	bump(0);
	CHECK(SC.dp_conn_resting == 5, "with some at rest the others rest too");
	poll();
	CHECK(SC.dp_conn_resting == 0 && SC.dp_conn_nfree == 48, "and all are back");
	whole();
	/* a connection still in its slot when the driver goes is no matter: nothing is left behind */
	start(23, 50);
	make(0);
	CHECK(out(0, 1, 0) == 0 && SC.dp_conn_resting == 1, "one rests");
	octep_dp_table_free(&SC);
	CHECK(SC.dp_conn_resting == 0 && SC.dp_conn == NULL && taken == 0, "the table is given back");
	/* many at once: a few for each hold of the lock */
	start(22, PLACES);
	for (i = 0; i < CONNS; i++) {
		make(i);
		carry(i, 0, 3);
	}
	bump(0);
	CHECK(SC.dp_conn_resting == CONNS, "all rest");
	most_ended = 0;
	for (k = 0; k < 2; k++)
		second();
	CHECK(SC.dp_conn_resting == CONNS, "still");
	now += 1000;
	poll();
	CHECK(SC.dp_conn_resting == CONNS - OCTEP_CONN_REST_PASS, "a poll lets no more back than it may");
	CHECK(most_ended == OCTEP_CONN_REST_BATCH, "nor all of those under one hold of the lock");
	poll();
	CHECK(SC.dp_conn_resting == 0, "the next one the others");
	for (i = 0; i < CONNS; i++)
		has(i, 3, 0, "each with its own");
}

/* The line is as they were let go: one let go later is not back sooner, nor does it keep the first waiting. */
static void
the_line(void)
{
	int i;

	start(23, 50);
	for (i = 0; i < 3; i++)
		make(i);
	for (i = 0; i < 3; i++) {
		CHECK(out(i, 1, 0) == 0, "taken out");
		now += 1000;
		poll();
	}
	CHECK(SC.dp_conn_resting == 2 && SC.dp_conn[2].hw_rest == 0 && SC.dp_conn[3].hw_rest != 0, "the first is back");
	now += 1000;
	poll();
	CHECK(SC.dp_conn_resting == 1 && SC.dp_conn[3].hw_rest == 0 && SC.dp_conn[4].hw_rest != 0, "then the second");
	now += 1000;
	poll();
	CHECK(SC.dp_conn_resting == 0, "then the third");
	CHECK(make(5) == 4 && make(6) == 3 && make(7) == 2, "the one that came last is used first");
}

/* What it is for: without the rest the next connection in the slot is given the one before's. */
static void
the_fault(void)
{

	start(22, 50);
	SC.dp_conn_rest = 0;
	may_be_wrong = 1;
	far_refuse = 1;
	make(0);
	carry(0, 0, 9);
	CHECK(out(0, 1, 0) == 0 && make(1) == 2, "the slot at once");
	far_refuse = 0;
	carry(1, 0, 4);
	CHECK(out(1, 1, 0) == 0 && strangers != 0 && conn[1].pf.pk[0] == 13, "the fault is not seen");
}

int
main(int argc, char **argv)
{
	unsigned n;

	if (argc == 3) {
		for (n = 0; n < (unsigned)atoi(argv[1]); n++) {
			seed = n;
			in_any_order((uint32_t)atoi(argv[2]));
		}
		printf("late %ju cut %ju nobody %ju forgot %ju refused %ju unasked %ju unread %ju tail %ju timeouts %ju "
			"whole %ju newer %ju strangers %ju wrong %ju\n", (uintmax_t)seen_late, (uintmax_t)seen_cut,
			(uintmax_t)seen_nobody, (uintmax_t)seen_forgot, (uintmax_t)seen_refused, (uintmax_t)seen_unasked,
			(uintmax_t)seen_unread, (uintmax_t)seen_tail, (uintmax_t)seen_timeouts, (uintmax_t)seen_whole,
			(uintmax_t)seen_newer, (uintmax_t)seen_strangers, (uintmax_t)seen_wrong);
		return (0);
	}
	no_last_totals();
	an_answer_behind();
	answered();
	rules_again(1);
	rules_again(0);
	none_free();
	no_room();
	nobody_left();
	the_next_has_them();
	a_newer_one();
	the_knob();
	the_line();
	the_fault();
	return (0);
}
'''


def defines():
    """Every constant of the header, and the two of the take-out; the tables this is not about made small."""
    lines = []
    for m in re.finditer(r'^#[ \t]*define[ \t]+OCTEP_\w+(?:\([^)]*\))?[ \t].*?(?<!\\)$', HEADER, re.S | re.M):
        lines.append(re.sub(r'/\*.*', '', m.group(0), flags=re.S) if '/*' in m.group(0) else m.group(0))
    lines += re.findall(r'^#define\tOCTEP_(?:TAKEOUT|PF_WSCALE)_\w+[^/\n]*', DP, re.M)
    for name, size in (('OCTEP_FLOW_CAND_SLOTS', 2), ('OCTEP_NHOP_MAX', 4), ('OCTEP_CONN_REST_PASS', 128),
                       ('OCTEP_HB_MAX', 100)):
        lines.append('#undef %s\n#define %s %d' % (name, name, size))
    return '\n'.join(lines) + '\n'


def program():
    ours = ''.join(function(DP, n) for n in FROM_DP)
    # the model's stand-in for a connection's live user goes by the name octep_conn_alloc calls
    user = one(r'\bc->luid = (\w+)\(sc, ', function(DP, 'octep_conn_alloc'), 'whose the connection is')
    model = MODEL.replace('octep_lu_of(', user + '(')
    text = ours + model + STEPS
    fields = set(re.findall(r'\b(?:sc->|SC\.)(\w+)', text)) - {'mtx'}
    parts = [KERNEL, defines(), struct(HEADER, 'octep_pf_tuple'), struct(HEADER, 'octep_pf_state'),
             struct(HEADER, 'octep_tcp_seg'), struct(HEADER, 'octep_flow_cand'),
             struct(HEADER, 'octep_flow_cand_slot'), struct(HEADER, 'octep_conn_nat'),
             struct(HEADER, 'octep_conn_mf'), struct(HEADER, 'octep_conn'), struct(HEADER, 'octep_nhop_ent'),
             struct(HEADER, 'octep_handback'), struct(HEADER, 'octep_forgot'), 'struct octep_flow_held;\n',
             struct_of('octep_softc', fields).replace('{\n', '{\n\tstruct mtx mtx;\n', 1),
             function(HEADER, 'octep_conn_hash32'), function(HEADER, 'octep_conn_hot_slot'), MODEL_HEAD, model,
             ours, STEPS]
    return ''.join(parts)


MODEL_HEAD = 'static void octep_dp_cmsg_rx(struct octep_softc *sc, const uint8_t *f, uint32_t flen);\n'


@unittest.skipUnless(CC and sys.platform != 'win32', 'no C compiler here')
class SlotTail(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # pylint: disable-next=consider-using-with
        cls.folder = tempfile.TemporaryDirectory()
        path = os.path.join(cls.folder.name, 'tail.c')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(program())
        built = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                               capture_output=True, text=True, check=False)
        if built.returncode:
            raise AssertionError(built.stderr)
        cls.run_it = path[:-2]

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def ran(self, *args):
        done = subprocess.run([self.run_it, *args], capture_output=True, text=True, timeout=100, check=False)
        self.assertEqual((done.returncode, done.stdout.strip() if done.returncode else ''), (0, ''), done.stderr)
        return dict(re.findall(r'(\w+) (\d+)', done.stdout))

    def test_step_by_step(self):
        self.ran()

    def test_in_any_order(self):
        """Whatever the order, each connection is given what it carried, and none another's."""
        counts = self.ran(str(SEEDS), '3')
        for what in ('late', 'cut', 'nobody', 'forgot', 'refused', 'unasked', 'unread', 'tail', 'timeouts', 'whole',
                     'newer'):
            self.assertGreater(int(counts[what]), SEEDS // 10, what)		# or the orders asked about nothing
        self.assertEqual(counts['strangers'], '0')

    def test_the_same_orders_without_the_rest(self):
        """dp.conn_rest 0 shows what the rest is for: in most of the orders one is given another's."""
        counts = self.ran(str(SEEDS // 10), '0')
        self.assertGreater(int(counts['wrong']), SEEDS // 20)
        self.assertEqual((counts['late'], counts['cut']), ('0', '0'))


class WhereItStands(unittest.TestCase):

    def test_once_a_second(self):
        """The slots are let back by the link poll, before it makes connections, with no lock held."""
        poll = one(r'\n\tCURVNET_SET\(vnet0\);\n.*?\n\tCURVNET_RESTORE\(\);\n',
                   function(DP, 'octep_dp_link_poll'), 'the link poll')
        order = ['octep_dp_flows_ipsec_audit(sc);', 'octep_conn_rest_run(sc);', 'octep_dp_handback_run(sc);',
                 'octep_dp_flow_drain(sc, 0);']
        self.assertEqual(sorted(order, key=poll.index), order)
        self.assertNotIn('mtx_lock', poll)

    def test_the_knobs(self):
        self.assertRegex(DP, r'sc->dp_conn_rest = OCTEP_CONN_REST;\n\tSYSCTL_ADD_UINT\(ctx, '
                             r'SYSCTL_CHILDREN\(node\), OID_AUTO, "conn_rest",\n\t    CTLFLAG_RW, &sc->dp_conn_rest')
        self.assertRegex(HEADER, r'#define\tOCTEP_CONN_REST\t+3\n')
        self.assertRegex(DP, r'sc->dp_hw_tail_answer = 1;\n\tSYSCTL_ADD_UINT\(ctx, SYSCTL_CHILDREN\(node\), '
                             r'OID_AUTO, "hw_tail_answer",\n\t    CTLFLAG_RW, &sc->dp_hw_tail_answer')
        for name in ('hw_tail_unasked', 'hw_tail_unread', 'hw_tail_late', 'hw_tail_nobody', 'conn_resting',
                     'conn_rest_cut'):
            self.assertRegex(DP, r'"%s",\n\t    CTLFLAG_RD, &sc->dp_%s' % (name, name))


if __name__ == '__main__':
    unittest.main()
