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
"""A FIN or a reset ends a connection in hardware only if pf takes it by the connection's own numbers (#679).

While a connection is in hardware pf does not see its segments and follows it loosely: it takes any FIN and
any reset at its word. So both drivers hold such a frame until pf has the numbers the fast path has come to,
and pf judges it by them. One the fast path had given back and the driver had revived had no numbers there,
and a reset from anywhere ended it. It is revived with its numbers and its check off now (tcp_revive 3), and
what crosses the host while it is given back is noted and completes them.

The functions that do it are cut out of both drivers, octep for the XGS 2100 to 3300 and npuep for the XGS 87
to 138, compiled with stand-ins for the kernel and for the rest of the driver, every warning fatal, and run
between two TCP ends, a stranger, a model of pf and a model of the fast path. The model of pf is FreeBSD's
tracking restated; a second one that sees every frame says what pf would have made of it by itself. The model
of the fast path does what the repository's pages say of it. In every scene an end's own frame is refused by
nobody and held no longer than twenty milliseconds where the fast path answers at once, and pf has each
connection over once its ends have ended it. A stranger's reset or FIN from outside the window ends none,
whatever they sent before it, over the host or in hardware. An end that has started again and takes the same
port may have its first reset refused, and is let in with its second SYN at the latest. The next connection on a
port is never judged by the last one's numbers, wherever the driver's threads stand by then: that one is not put
back once pf has had its end, and a SYN does not go by a reset that waits (#1519). Two scenes draw all of the
rest from a seed.

Regression tests for: #1522

    python3 tools/test-closing-check.py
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


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


# What a source file or a header is made of, by name: functions, and what stands outside them.
FUNCTION = re.compile(r'^((?:[a-z_]\w* )*\w+(?: \*+)?)\n(\w+)\(([^;{}]*?)\)\n\{\n.*?^\}\n', re.S | re.M)
PIECES = (re.compile(r'^#[ \t]*define[ \t]+(\w+).*?(?<!\\)\n', re.S | re.M),
          re.compile(r'^struct (\w+) \{\n.*?^\}[^;\n]*;\n', re.S | re.M),
          re.compile(r'^static const [\w ]+?\*?(\w+)\[[^\]]*\] = \{.*?^\};\n', re.S | re.M),
          re.compile(r'^static (?:volatile |struct )*\w+ \*?(\w+)(?: = [^;\n]+)?;\n', re.M))


def bare(text):
    """The text without its comments and strings."""
    return re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', re.sub(r'/\*.*?\*/', ' ', text, flags=re.S))


def words(text):
    return set(re.findall(r'\b[A-Za-z_]\w*\b', bare(text)))


def trimmed(struct, used):
    """A structure with those of its fields alone that one of these words names."""
    text = re.sub(r'^#.*\n', '', bare(struct), flags=re.M)
    at = begin = text.index('{') + 1
    out, depth = [], 0
    for i in range(begin, len(text)):
        depth += {'{': 1, '}': -1}.get(text[i], 0)
        if depth < 0:
            return text[:begin] + ''.join(out) + '\n' + text[i:]
        if text[i] == ';' and depth == 0:
            field, at = text[at:i + 1], i + 1
            names = re.findall(r'(\w+)(?:\s*\[[^\]]*\])*(?:\s*:\s*\d+)?\s*[,;]', field[field.rfind('}') + 1:])
            if used & set(names):
                out.append(field)
    raise AssertionError('a structure without an end')


class Driver:
    """The functions of one driver a scene goes through, what they need of it, and stand-ins for the rest."""

    def __init__(self, name, headers, sources, softc, attach, stands, glue, windows):
        texts = [read('contrib', name, f) for f in headers + sources]
        text = texts[len(headers)]
        for mark, (begin, end) in windows.items():  # in a function too large to be taken whole
            if text.count(begin) != 1 or text.count(end) != 1 or glue.count(mark) != 1:
                raise AssertionError('%s: %r to %r' % (sources[0], begin, end))
            glue = glue.replace(mark, text[text.index(begin):text.index(end)])
        self.glue = glue
        functions = {m.group(2): m.group(0) for t in reversed(texts) for m in FUNCTION.finditer(t)}
        headings = {m.group(2): '%s\n%s(%s)' % m.group(1, 2, 3)
                    for f in os.listdir(os.path.join(ROOT, 'contrib', name)) if f.endswith(('.c', '.h'))
                    for m in FUNCTION.finditer(read('contrib', name, f))}
        own = [m.group(2) for m in FUNCTION.finditer(glue)]
        own += re.findall(r'^(?:\w[^\n;{]*?\b)?(\w+)\([^;{\n]*\) \{', glue, re.M)
        own = [n for n in own if n in headings]
        taken, todo = [], sorted(w for w in words(glue) if w in functions)
        while todo:
            n = todo.pop(0)
            if n not in taken and n not in stands and n not in own:
                taken.append(n)
                todo += sorted(w for w in words(functions[n]) if w in functions)
        code = '\n'.join(functions[n] for n in taken)
        have = [(m.start(), i, m.group(1), m.group(0))
                for i, t in enumerate(texts) for p in PIECES for m in p.finditer(t)]
        body = {n: t for _, _, n, t in reversed(have)}

        def reached(names):
            """The pieces these words name, and the ones those name."""
            todo, seen = [n for n in body if n in names], set()
            while todo:
                n = todo.pop()
                if n not in seen:
                    seen.add(n)
                    todo += [w for w in words(body[n]) if w in body]
            return seen

        used = words(code + glue + ' '.join(headings[n] for n in [*taken, *stands, *own]))
        whole, body[softc] = body[softc], ''
        used |= words(' '.join(body[n] for n in reached(used)))
        body[softc] = trimmed(whole, used)
        constant = {n for n in body if body[n][0] == '#'}
        settings = ''.join('\tsc->%s = %s;\n' % (f, v) for f, v in re.findall(
            r'^\t+sc->(\w+) = (\w+);$', functions[attach], re.M) if f in used and (v.isdigit() or v in constant))
        seen = reached(used | words(settings))
        kept = [(t[0] != '#', i, at, n) for at, i, n, t in have if n in seen and (n == softc or body[n] == t)]
        self.functions = len(taken)
        self.text = '\n'.join(
            [body[n] for _, _, _, n in sorted(kept)] + ['typedef struct %s_pf_tuple tuple_t;' % name] +
            [headings[n] + ';' for n in taken + sorted(stands) + own] +
            ['%s\n{\n%s}' % (headings[n], '' if v is None else '\n\treturn (%s);\n' % v)
             for n, v in sorted(stands.items())] +
            [code, 'static void\ndefaults(struct %s *sc)\n{\n\n%s}\n' % (softc, settings)])

    def program(self):
        return KERNEL + self.text + MODEL + WORLD + self.glue + SCENES


KERNEL = r'''
#include <errno.h>
#include <limits.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <time.h>
#include <ucontext.h>

#undef	AF_INET
#undef	AF_INET6
#define	AF_INET		2
#define	AF_INET6	28
#define	IPPROTO_ICMP	1
#define	IPPROTO_TCP	6
#define	IPPROTO_UDP	17
#define	ETHER_HDR_LEN	14
#define	ETHER_VLAN_ENCAP_LEN	4
#define	ETHERTYPE_IP	0x0800
#define	ETHERTYPE_IPV6	0x86dd
#define	ETHERTYPE_VLAN	0x8100
#define	EJUSTRETURN	254
#define	IFNAMSIZ	16
#define	CACHE_LINE_SIZE	64
#define	nitems(a)	(sizeof(a) / sizeof((a)[0]))
#undef	__unused
#define	__unused	__attribute__((unused))
#undef	__aligned
#define	__aligned(n)	__attribute__((aligned(n)))
#undef	bool
#define	bool		_Bool
typedef int64_t sbintime_t;
#define	SBT_1S		((sbintime_t)1 << 32)
typedef void *device_t, *if_t;
struct task { int due; };
struct timeout_task { int due; };
struct taskqueue { int n; };
struct sbuf { int n; };
struct epoch_tracker { int n; };
struct ifmedia { int n; };

/* The clock; and a lock taken twice by one thread, or let go by one that does not hold it, ends the test. */
static const int hz = 1000;
static int ticks;
static int64_t now_ms;		/* in milliseconds */
#define	tick_sbt	(SBT_1S / 1000)
#define	time_uptime	((time_t)(now_ms / 1000))
#define	getsbinuptime()	((now_ms / 1000) * SBT_1S + now_ms % 1000 * tick_sbt)
#define	pf_get_uptime()	((uint64_t)now_ms)
struct mtx { int held; };
struct sx { int held; };
static void die(const char *why) { printf("the test cannot go on: %s\n", why); exit(3); }
static void (*before_us)(void);	/* another thread has the next lock first, and does this with it */
static void
lock_took(int *held)
{
	void (*f)(void) = before_us;

	before_us = NULL;
	if (f != NULL)
		f();
	if ((*held)++ != 0)
		die("a lock taken twice");
}
static void lock_left(int *held) { if (--*held != 0) die("a lock let go that nobody held"); }
#define	mtx_lock(m)	lock_took(&(m)->held)
#define	mtx_unlock(m)	lock_left(&(m)->held)
#define	sx_xlock(x)	lock_took(&(x)->held)
#define	sx_xunlock(x)	lock_left(&(x)->held)
#define	MA_OWNED	1
#define	MA_NOTOWNED	0
#define	mtx_assert(m, what)	do { if ((m)->held != (what)) die("a lock is not as " #what); } while (0)

#define	critical_enter()	((void)0)
#define	critical_exit()		((void)0)
#define	cpu_spinwait()		((void)0)
#define	atomic_store_rel_int(p, v)	(*(p) = (v))
#define	atomic_store_rel_32(p, v)	(*(p) = (v))
#define	atomic_load_acq_int(p)	(*(p))
#define	atomic_add_int(p, v)	(*(p) += (v))
#define	atomic_set_64(p, v)	(*(p) |= (v))
#define	atomic_readandclear_int(p)	({ u_int was_ = *(p); *(p) = 0; was_; })
#define	atomic_cmpset_int(p, o, n)	(*(p) == (o) ? (*(p) = (n), 1) : 0)
#define	atomic_cmpset_acq_32	atomic_cmpset_int
#define	atomic_fcmpset_int(p, o, n)	(*(p) == *(o) ? (*(p) = (n), 1) : (*(o) = *(p), 0))
#define	bzero(p, n)	memset((p), 0, (n))
#undef	MIN
#undef	MAX
#define	MIN(a, b)	((a) < (b) ? (a) : (b))
#define	MAX(a, b)	((a) > (b) ? (a) : (b))
#define	min(a, b)	MIN(a, b)
static int imin(int a, int b) { return (a < b ? a : b); }
static int imax(int a, int b) { return (a > b ? a : b); }
static uint16_t le16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] | b[1] << 8)); }
static uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] << 8 | b[1])); }
static uint32_t le32dec(const void *p)
{ return (le16dec(p) | (uint32_t)le16dec((const uint8_t *)p + 2) << 16); }
static uint32_t be32dec(const void *p)
{ return ((uint32_t)be16dec(p) << 16 | be16dec((const uint8_t *)p + 2)); }
static void le16enc(void *p, uint16_t v) { uint8_t *b = p; b[0] = (uint8_t)v; b[1] = (uint8_t)(v >> 8); }
static void be16enc(void *p, uint16_t v) { uint8_t *b = p; b[0] = (uint8_t)(v >> 8); b[1] = (uint8_t)v; }
static void le32enc(void *p, uint32_t v)
{ le16enc(p, (uint16_t)v); le16enc((uint8_t *)p + 2, (uint16_t)(v >> 16)); }
static void be32enc(void *p, uint32_t v)
{ be16enc(p, (uint16_t)(v >> 16)); be16enc((uint8_t *)p + 2, (uint16_t)v); }
#define	htons(v)	((uint16_t)((uint16_t)(v) << 8 | (uint16_t)(v) >> 8))
#define	ntohs		htons
#define	htonl(v)	((uint32_t)htons((v) & 0xffff) << 16 | htons((v) >> 16))
#define	ntohl		htonl
#undef	strlcpy
#define	strlcpy(d, s, n)	((size_t)snprintf((d), (n), "%s", (s)))
#define	malloc(n, type, how)	calloc(1, (n))
#define	free(p, type)	(free)(p)
#define	sbuf_new_auto()	((struct sbuf *)calloc(1, sizeof(struct sbuf)))
#define	sbuf_delete(s)	(free)(s)
#define	sbuf_cat(sb, s)	((void)(sb))
#define	sbuf_printf(sb, ...)	((void)(sb))
#define	ppsratecheck(last, cur, max)	((void)(last), (void)(cur), 0)
#define	ratecheck(last, every)	((void)(last), 0)
#define	log(how, ...)	((void)0)
#define	device_printf(dev, ...)	((void)(dev))
static struct taskqueue *taskqueue_thread __unused;
#define	taskqueue_enqueue(q, t)	((void)(q), (t)->due = 1)
static int pause(const char *why, int n);
static void *vnet0;
static void in_a_vnet(void);
#define	CURVNET_SET(v)	do { (void)(v); in_a_vnet(); } while (0)
#define	CURVNET_SET_QUIET	CURVNET_SET
#define	CURVNET_RESTORE()	((void)0)
#define	NET_EPOCH_ENTER(e)	((void)(e).n)
#define	NET_EPOCH_EXIT(e)	((void)(e).n)

struct mbuf {
	struct mbuf *m_nextpkt;
	int m_len;
	struct { void *rcvif; union { uint32_t thirtytwo[2]; } PH_loc; } m_pkthdr;
	void *m_data;
};
#define	mtod(m, t)	((t)((m)->m_data))
static void if_input(void *ifp, struct mbuf *m);
struct mbufq { struct mbuf *head, **tail; int len, max; };
static void mbufq_init(struct mbufq *q, int max) { q->head = NULL; q->tail = &q->head; q->len = 0; q->max = max; }
#define	mbufq_len(q)	((q)->len)
#define	mbufq_full(q)	((q)->len >= (q)->max)
static int
mbufq_enqueue(struct mbufq *q, struct mbuf *m)
{

	if (mbufq_full(q))
		return (ENOBUFS);
	m->m_nextpkt = NULL;
	*q->tail = m;
	q->tail = &m->m_nextpkt;
	q->len++;
	return (0);
}
static struct mbuf *
mbufq_dequeue(struct mbufq *q)
{
	struct mbuf *m = q->head;

	if (m != NULL && (q->head = m->m_nextpkt) == NULL)
		q->tail = &q->head;
	if (m != NULL)
		q->len--;
	return (m);
}
static void
mbufq_concat(struct mbufq *to, struct mbufq *from)
{
	struct mbuf *m;

	while ((m = mbufq_dequeue(from)) != NULL)
		(void)mbufq_enqueue(to, m);
}

/* pf's state: the fields the drivers read and write. */
#define	PF_IN		1
#define	PF_OUT		2
#define	PF_SK_WIRE	0
#define	PF_SK_STACK	1
#define	PF_ROUTETO	3
#define	PF_DUPTO	4
#define	PF_REPLYTO	5
#define	PFSTATE_SLOPPY	0x20
#define	PFRULE_STATESLOPPY	0x20000
#define	PFSS_TIMESTAMP	1
enum { PFTM_TCP_FIRST_PACKET, PFTM_TCP_OPENING, PFTM_TCP_ESTABLISHED, PFTM_TCP_CLOSING, PFTM_TCP_FIN_WAIT,
    PFTM_TCP_CLOSED };
enum { PFUDPS_NO_TRAFFIC, PFUDPS_SINGLE, PFUDPS_MULTIPLE };
enum { TCPS_CLOSED, TCPS_LISTEN, TCPS_SYN_SENT, TCPS_SYN_RECEIVED, TCPS_ESTABLISHED, TCPS_CLOSE_WAIT,
    TCPS_FIN_WAIT_1, TCPS_CLOSING, TCPS_LAST_ACK, TCPS_FIN_WAIT_2, TCPS_TIME_WAIT };
struct pf_addr { union { struct { uint32_t s_addr; } v4; uint32_t v6[4]; }; };
struct pf_state_key_cmp { struct pf_addr addr[2]; uint16_t port[2]; uint8_t af, proto, pad[2]; };
struct pf_state_key { struct pf_addr addr[2]; uint16_t port[2]; uint8_t af, proto, pad[2]; };
struct pf_state_scrub { int pfss_flags; };
struct pf_state_peer {
	struct pf_state_scrub *scrub;
	uint32_t seqlo, seqhi, seqdiff;
	uint16_t max_win;
	uint8_t state, wscale;
};
struct pf_krule { uint32_t rule_flag; };
struct pfi_kkif { char pfik_name[16]; void *pfik_ifp; };
struct pf_kstate {
	uint64_t id, creation, expire;
	uint8_t direction, timeout;
	uint16_t state_flags, tag;
	struct pf_state_peer src, dst;
	struct pf_state_key *key[2];
	struct pf_krule *rule;
	struct pfi_kkif *kif;
	struct { uint8_t rt, rt_af; struct pfi_kkif *rt_kif; struct pf_addr rt_addr; } act;
};
#define	PF_STATE_UNLOCK(s)	((void)(s))
#define	if_getindex(i)	((void)(i), 0u)
'''

MODEL = r'''
/* ---------------------------------------------------------------- what a scene says of itself */

static int failures;
static const char *scene;
static void
bad(const char *fmt, ...)
{
	va_list ap;

	if (failures++ >= 6)
		return;
	printf("%s: ", scene);
	va_start(ap, fmt);
	vprintf(fmt, ap);
	va_end(ap);
	printf("\n");
}
#define	check(ok, ...)	do { if (!(ok)) bad(__VA_ARGS__); } while (0)

#define	FIN	0x01
#define	SYN	0x02
#define	RST	0x04
#define	ACK	0x10
#define	GT(a, b)	((int32_t)((a) - (b)) > 0)
#define	GEQ(a, b)	((int32_t)((a) - (b)) >= 0)
struct seg { uint32_t seq, ack, len; uint16_t win; uint8_t flags; };

/*
 * One end of a connection: what it sends next, what it has of the other's, what the other has of its; and a
 * connection, [0] its opener's in all of these. tup: its frames' tuple and the other end's, as they arrive.
 */
struct end { uint32_t nxt, has, una; uint16_t win; uint8_t scale; };
struct conn {
	tuple_t tup[2];
	int tag;		/* its frames carry a VLAN's tag */
	struct end e[2];
	int pf[2], ref[2];	/* its states: in the pf the driver knows, and in one that sees every frame */
	int nth;		/* which connection on these four numbers */
};

/* ---------------------------------------------------------------- pf */

/* Two states a connection, made by its SYN: in on the opener's side, out on the other. */
#define	PFN	256
static struct pf_kstate pfs[PFN];
static struct pf_state_key pfk[PFN][2];
static uint8_t pfon[PFN], pfref[PFN];		/* in use; the second pf's, which no driver finds */
static long pf_due[PFN][2];	/* what the fast path has forwarded of a state's connection, and pf was not told of */
static int counted;		/* pf has been told of all of it by the time another connection takes the place */

static struct pf_kstate *
pf_find(const struct pf_state_key_cmp *k, u_int dir)
{
	int i;

	for (i = 0; i < PFN; i++)
		if (pfon[i] && !pfref[i] &&
			memcmp(&pfk[i][dir == PF_IN ? PF_SK_WIRE : PF_SK_STACK], k, sizeof(*k)) == 0)
			return (&pfs[i]);
	return (NULL);
}

static void
pf_side(struct pf_state_key *k, int i, const tuple_t *t)
{

	k->af = t->af;
	k->proto = t->proto;
	k->port[i] = t->sport;
	if (t->af == AF_INET6)
		memcpy(k->addr[i].v6, t->sip6, 16);
	else
		k->addr[i].v4.s_addr = t->sip;
}

/* Whom a frame of this tuple is sent to, as if they had sent one. */
static tuple_t
to_whom(const tuple_t *t)
{
	tuple_t o = *t;

	o.sip = t->dip;
	o.sport = t->dport;
	memcpy(o.sip6, t->dip6, 16);
	return (o);
}

/* The two keys of a state: as its frames are on the wire, and between the two states of a connection. */
static void
pf_keys(const struct conn *c, int out, struct pf_state_key k[2])
{
	tuple_t to = to_whom(&c->tup[out]);

	memset(k, 0, 2 * sizeof(*k));
	pf_side(&k[0], 0, &c->tup[out]);
	pf_side(&k[0], 1, &to);
	pf_side(&k[1], out, &c->tup[0]);
	pf_side(&k[1], !out, &c->tup[1]);
}

static int
pf_state(const struct conn *c, int out, int ref)
{
	static struct pf_krule rule;
	static uint64_t id;
	struct pf_kstate *s;
	int i;

	for (i = 0; i < PFN && pfon[i]; i++)
		;
	if (i == PFN)
		die("no room in pf");
	s = &pfs[i];
	memset(s, 0, sizeof(*s));
	pf_keys(c, out, pfk[i]);
	pfon[i] = 1;
	pfref[i] = (uint8_t)ref;
	pf_due[i][0] = pf_due[i][1] = 0;
	s->id = ++id;
	s->creation = s->expire = pf_get_uptime();
	s->direction = out ? PF_OUT : PF_IN;
	s->rule = &rule;
	s->key[0] = &pfk[i][0];
	s->key[1] = &pfk[i][1];
	s->src = (struct pf_state_peer){ .seqlo = c->e[0].nxt, .seqhi = c->e[0].nxt + 1, .max_win = c->e[0].win,
		.state = TCPS_SYN_SENT, .wscale = c->e[0].scale };
	s->dst = (struct pf_state_peer){ .seqhi = 1, .max_win = 1, .wscale = c->e[1].scale };	/* not heard of yet */
	return (i);
}

/* A state's timeout after a frame, and what a frame's flags did to the two ends. */
static void
pf_moved(struct pf_kstate *s)
{
	int a = s->src.state, b = s->dst.state;

	s->expire = pf_get_uptime();
	s->timeout = a >= TCPS_FIN_WAIT_2 && b >= TCPS_FIN_WAIT_2 ? PFTM_TCP_CLOSED :
		a >= TCPS_CLOSING && b >= TCPS_CLOSING ? PFTM_TCP_FIN_WAIT :
		a < TCPS_ESTABLISHED || b < TCPS_ESTABLISHED ? PFTM_TCP_OPENING :
		a >= TCPS_CLOSING || b >= TCPS_CLOSING ? PFTM_TCP_CLOSING : PFTM_TCP_ESTABLISHED;
}

static void
pf_flags(struct pf_state_peer *src, struct pf_state_peer *dst, int flags)
{

	if ((flags & FIN) != 0 && src->state < TCPS_CLOSING)
		src->state = TCPS_CLOSING;
	if ((flags & RST) != 0)
		src->state = dst->state = TCPS_TIME_WAIT;
}

static void
pf_numbers(struct pf_state_peer *src, struct pf_state_peer *dst, uint32_t end, uint32_t ack, uint32_t win, int sws)
{

	if (src->max_win < win)
		src->max_win = (uint16_t)win;
	if (GT(end, src->seqlo))
		src->seqlo = end;
	if (GEQ(ack + (win << sws), dst->seqhi))
		dst->seqhi = ack + (win == 0 ? 1 : win << sws);
}

/*
 * What pf does with a TCP frame of a connection it has a state for: FreeBSD's sys/netpfil/pf/pf.c,
 * releng/15.1, pf_test_state, pf_tcp_track_full and pf_tcp_track_sloppy, restated. 1 passed, 0 dropped.
 */
#define	PF_SKEW	(0xffff + 1500)
static int
pf_track(struct pf_kstate *s, int opener, const struct seg *g)
{
	struct pf_state_peer *src = opener ? &s->src : &s->dst, *dst = opener ? &s->dst : &s->src;
	uint32_t seq = g->seq, ack = g->ack, end, data, win = g->win;
	int32_t skew;
	int sws = 0, dws = 0, near, fl = g->flags;

	if ((fl & (SYN | ACK)) == SYN && src->state == TCPS_SYN_SENT && dst->state < TCPS_SYN_SENT)
		return (1);			/* it is the one that made the state */
	if ((fl & (SYN | ACK)) == SYN && src->state >= TCPS_ESTABLISHED && dst->state >= TCPS_ESTABLISHED) {
		if (src->state >= TCPS_FIN_WAIT_2 && dst->state >= TCPS_FIN_WAIT_2)
			pfon[s - pfs] = 0;	/* the port is used again: the next SYN makes a new state */
		return (0);
	}
	if (s->state_flags & PFSTATE_SLOPPY) {
		pf_flags(src, dst, fl & FIN);
		if ((fl & ACK) != 0 && dst->state == TCPS_CLOSING)
			dst->state = TCPS_FIN_WAIT_2;
		pf_flags(src, dst, fl & RST);
		pf_moved(s);
		return (1);
	}
	if (src->wscale && dst->wscale && (fl & SYN) == 0) {
		sws = src->wscale;
		dws = dst->wscale;
	}
	data = seq + g->len + ((fl & SYN) != 0);
	end = data + ((fl & FIN) != 0);
	if (src->seqlo == 0) {		/* the first of this end */
		src->seqlo = seq;
		if (src->state < TCPS_SYN_SENT)
			src->state = TCPS_SYN_SENT;
		if (src->seqhi == 1 || GEQ(end + dst->max_win, src->seqhi))
			src->seqhi = end + dst->max_win;
		if (win > src->max_win)
			src->max_win = (uint16_t)win;
	}
	if ((fl & ACK) == 0 || dst->state < TCPS_SYN_SENT)
		ack = dst->seqlo;
	if (seq == end)
		seq = data = end = src->seqlo;
	skew = (int32_t)(dst->seqlo - ack);
	near = dst->state < TCPS_SYN_SENT || dst->state >= TCPS_FIN_WAIT_2 || src->state >= TCPS_FIN_WAIT_2;
	if (GEQ(src->seqhi, data) && GEQ(seq, src->seqlo - ((uint32_t)dst->max_win << dws)) &&
		skew >= -PF_SKEW && skew <= (PF_SKEW << sws) && ((fl & RST) == 0 || g->seq == src->seqlo ||
		g->seq == src->seqlo + 1 || g->seq + 1 == src->seqlo)) {
		pf_numbers(src, dst, end, ack, win, sws);
		pf_flags(src, dst, fl & FIN);
		if ((fl & ACK) != 0 && dst->state == TCPS_SYN_SENT)
			dst->state = TCPS_ESTABLISHED;
		else if ((fl & ACK) != 0 && dst->state == TCPS_CLOSING)
			dst->state = TCPS_FIN_WAIT_2;
		pf_flags(src, dst, fl & RST);
		pf_moved(s);
		return (1);
	}
	if (near && GEQ(src->seqhi + PF_SKEW, data) && GEQ(seq, src->seqlo - PF_SKEW)) {
		pf_numbers(src, dst, end, ack, win, sws);
		pf_flags(src, dst, fl);
		return (1);
	}
	return (0);
}

/* A second of pf's own clock: a state past its timeout goes. */
static void
pf_purge(void)
{
	static const int stays[] = { 120, 30, 86400, 900, 45, 90 };	/* PFTM_TCP_FIRST_PACKET on */
	int i;

	for (i = 0; i < PFN; i++)
		if (pfon[i] && pf_get_uptime() - pfs[i].expire > (uint64_t)stays[pfs[i].timeout] * 1000)
			pfon[i] = 0;
}

/* Its port may be used again: pf answers a SYN with a challenge until both ends' FINs are acknowledged. */
static int
pf_over(const int st[2])
{
	int k;

	for (k = 0; k < 2; k++)
		if (pfon[st[k]] && (pfs[st[k]].src.state < TCPS_FIN_WAIT_2 || pfs[st[k]].dst.state < TCPS_FIN_WAIT_2))
			return (0);
	return (1);
}

/* A SYN on its four numbers takes out the states of a connection that is over, and makes its own. 0: one stands. */
static int
pf_opens(struct conn *c, int ref)
{
	struct pf_state_key k[2];
	int i, st[2];

	for (i = 0; i < 2 * PFN; i++) {
		pf_keys(c, i & 1, k);
		st[0] = st[1] = i / 2;
		if (!pfon[i / 2] || pfref[i / 2] != ref || memcmp(&pfk[i / 2][0], &k[0], sizeof(k[0])) != 0)
			continue;
		if (!pf_over(st))
			return (0);
		check(!counted || ref || (pf_due[i / 2][0] == 0 && pf_due[i / 2][1] == 0),
			"a connection is over, and pf never heard of %ld and %ld frames of it", pf_due[i / 2][0],
			pf_due[i / 2][1]);
		pfon[i / 2] = 0;
	}
	for (i = 0; i < 2; i++)
		(ref ? c->ref : c->pf)[i] = pf_state(c, i, ref);
	return (1);
}

/*
 * What a driver gives pf to count goes to whatever connection stands on the four numbers by then: never more
 * than went through hardware of that one. Two that are over cannot be told apart, and nothing is asked then; nor
 * once the table has been forgotten, when what a place counted last is found there by the next to have it.
 */
static int forgot;
static int
pf_counts(const tuple_t t[2], const uint64_t pk[2])
{
	struct pf_state_key k;
	tuple_t to = to_whom(&t[0]);
	int i, d;

	memset(&k, 0, sizeof(k));
	pf_side(&k, 0, &t[0]);
	pf_side(&k, 1, &to);
	for (i = 0; i < PFN; i++)
		if (pfon[i] && !pfref[i] && memcmp(&pfk[i][0], &k, sizeof(k)) == 0)
			break;
	for (d = 0; d < 2 && i < PFN; d++) {
		pf_due[i][d] -= (long)pk[d];
		if (forgot || (pfs[i].src.state >= TCPS_CLOSING && pfs[i].dst.state >= TCPS_CLOSING))
			pf_due[i][d] = MAX(pf_due[i][d], 0);
		check(pf_due[i][d] >= 0, "pf was given %ld frames of the %s to count, %ld too many", (long)pk[d],
			d == 0 ? "opener" : "other end", -pf_due[i][d]);
	}
	return (i < PFN ? 2 : 0);
}

/* A frame through both of a connection's states, in the order it meets them. */
static int
pf_frame(const int st[2], int d, const struct seg *g)
{
	int k, i;

	for (k = 0; k < 2; k++) {
		i = st[k ^ d];
		if (!pfon[i] || !pf_track(&pfs[i], d == 0, g))
			return (0);
	}
	return (1);
}

/* How a connection stands with pf: 2 made, 1 one end is closing, 0 over. */
static int
pf_stands(const int st[2])
{
	const struct pf_kstate *s = &pfs[st[0]];

	/* the last acknowledgement may have gone by in hardware */
	if (!pfon[st[0]] || (s->src.state >= TCPS_CLOSING && s->dst.state >= TCPS_CLOSING))
		return (0);
	return (s->src.state == TCPS_ESTABLISHED && s->dst.state == TCPS_ESTABLISHED ? 2 : 1);
}

#define	pf_loose(c)	(((pfs[(c)->pf[0]].state_flags | pfs[(c)->pf[1]].state_flags) & PFSTATE_SLOPPY) != 0)

/* ---------------------------------------------------------------- the fast path */

/*
 * One entry a connection and one microflow a direction, as the repository's pages have them:
 * docs/octep/flow-lifecycle.md, docs/measurements/tcp-window-2026-10-22.md and
 * docs/measurements/xgs136-giveback-2026-10-19.md.
 */
#define	FP_CONNS	64
#define	FP_MFLOWS	1024
#define	FP_ALIKE	10	/* two more than so many alike in a row give a connection back */
enum { FP_NONE, FP_VALID, FP_GIVEN, FP_TAKEN };
static struct fp_conn {
	uint8_t state, moved, last_d;
	uint16_t rev, last_win;
	uint8_t tcp[60];	/* its window: an end, an edge, a largest window, an ack each way; flags */
	uint64_t pk[2], by[2];
} fpc[FP_CONNS];
static struct fp_mflow {
	uint8_t used, active, d;
	uint16_t crev;
	uint32_t rev, conn;
	tuple_t t;
	int64_t last, dies;	/* its last frame; when it goes whatever comes, 0 never */
} fpm[FP_MFLOWS];
static int fp_follows = 1;	/* it moves the numbers of a connection whose window it does not check */
static int fp_full;		/* its microflows are all in use: a new frame's names none */
static int fp_lowest;		/* the lowest free one is given again at once, or the numbers go round */
static long fp_dropped, fp_forwarded;

static int
same_tuple(const tuple_t *a, const tuple_t *b)
{

	return (a->af == b->af && a->sport == b->sport && a->dport == b->dport &&
		a->sip == b->sip && a->dip == b->dip &&
		memcmp(a->sip6, b->sip6, 16) == 0 && memcmp(a->dip6, b->dip6, 16) == 0);
}

static void
fp_give(uint32_t i)
{
	int k;

	fpc[i].state = FP_GIVEN;
	for (k = 1; k < FP_MFLOWS; k++)
		if (fpm[k].used && fpm[k].active && fpm[k].conn == i && fpm[k].crev == fpc[i].rev && !fpm[k].dies)
			fpm[k].dies = now_ms + 5000;
}

/*
 * The window: 1 forward, 0 drop. Its flags: bit 0 checked, 1 and 2 the two directions still let off. What a
 * segment does to the numbers is the usual tracking of two ends, a segment past the edge its receiver has
 * offered taken for one whose window is that much larger: with the check off a stranger's within a gigabyte
 * moves its own end, the other side's window and what it acknowledges.
 */
static int
fp_near(uint32_t v, uint32_t of, uint32_t by)
{

	return ((int32_t)(v - of) >= 0 ? v - of <= by : of - v <= by);
}

static int
fp_window(struct fp_conn *c, int d, const struct seg *g)
{
	uint8_t *me = c->tcp + 16 * d, *it = c->tcp + 16 * (d ^ 1);
	uint32_t f = le32dec(c->tcp + 56), seq = g->seq, end = g->seq + g->len, ack, w, far;
	uint32_t e = le32dec(me), top = le32dec(me + 4), ie = le32dec(it), iw = le32dec(it + 8);

	if ((f & 1) == 0 && !fp_follows)
		return (1);
	w = (uint32_t)g->win << ((f >> (d == 0 ? 24 : 16)) & 15);
	far = MAX(le32dec(me + 8), 66000);
	ack = (g->flags & ACK) != 0 ? g->ack : ie;
	if (g->len == 0 && !GT(end, e))
		seq = end = e;
	if (GEQ(top, seq) && GEQ(end, e - iw) && fp_near(ack, ie, far)) {
		if ((f & 1) != 0)
			f &= ~(2u << d);
	} else if ((f & 7) == 1)
		return (0);
	else if (!GEQ(top + (1u << 30), seq) || !GEQ(end, e - (1u << 30)) || !fp_near(ack, ie, 1u << 30))
		return ((f & 1) == 0);
	else
		f |= 6;
	le32enc(c->tcp + 56, f);
	if ((g->flags & ACK) != 0)
		le32enc(me + 12, ack);
	if (w > le32dec(me + 8))
		le32enc(me + 8, w);
	if (GT(end, e))
		le32enc(me, end);
	if (iw != 0 && GT(end, top))
		le32enc(it + 8, iw + (end - top));
	if (GEQ(ack + w, le32dec(it + 4)))
		le32enc(it + 4, g->win == 0 ? ack + 1 : ack + w);
	return (1);
}

/* A tuple's microflow, a new one for a tuple that has none; 0 none. */
static uint32_t
fp_microflow(const tuple_t *t)
{
	static uint32_t last;
	uint32_t k, n;

	for (k = 1; k < FP_MFLOWS; k++)
		if (fpm[k].used && same_tuple(&fpm[k].t, t))
			return (k);
	for (n = 1, k = fp_lowest ? 1 : last % (FP_MFLOWS - 1) + 1; n < FP_MFLOWS && fpm[k].used; n++)
		k = k % (FP_MFLOWS - 1) + 1;
	if (n == FP_MFLOWS || fp_full)
		return (0);
	last = k;
	fpm[k] = (struct fp_mflow){ .used = 1, .rev = (fpm[k].rev + 1) & 0x3f, .t = *t };
	return (k);
}

/* 1 forwarded, 2 dropped, 0 to the host under the identity it leaves in id and rev; id 0 names none. */
static int
fp_frame(const tuple_t *t, const struct seg *g, uint32_t *id, uint32_t *rev)
{
	struct fp_mflow *m;
	struct fp_conn *c;
	uint8_t *r;
	uint32_t end = g->seq + g->len;
	int d, same;

	*id = fp_microflow(t);
	m = &fpm[*id];
	*rev = m->rev;
	if (*id == 0)
		return (0);
	m->last = now_ms;
	c = &fpc[m->conn];
	d = m->d;
	if (!m->active || c->state != FP_VALID || c->rev != m->crev)
		return (0);
	if ((g->flags & (FIN | SYN | RST)) != 0) {
		fp_give(m->conn);
		return (0);
	}
	if (!fp_window(c, d, g)) {
		fp_dropped++;
		return (2);
	}
	r = c->tcp + 32;
	same = c->last_d == d + 1 && c->last_win == g->win && le32dec(r) == g->seq && le32dec(r + 4) == g->ack &&
		le32dec(r + 8) == end;
	c->last_d = (uint8_t)(d + 1);
	c->last_win = g->win;
	le32enc(r, g->seq);
	le32enc(r + 4, g->ack);
	le32enc(r + 8, end);
	r[12] = same ? (uint8_t)(r[12] + 1) : 0;
	if (r[12] > FP_ALIKE) {
		r[12] = FP_ALIKE;
		fp_give(m->conn);
		return (0);
	}
	c->pk[d]++;
	c->by[d] += g->len + 54;
	c->moved = 1;
	fp_forwarded++;
	return (1);
}

/* The rules loaded again: every microflow gone, the entries as they were. */
static void
fp_void(void)
{
	int k;

	for (k = 1; k < FP_MFLOWS; k++)
		fpm[k].used = 0;
}

/* The slot's running totals, as a message and a reclaim's answer both give them. */
static void
fp_totals(const struct fp_conn *c, uint8_t *p)
{
	int d;

	for (d = 0; d < 2; d++) {
		le32enc(p + 8 * d, (uint32_t)c->by[d]);
		le32enc(p + 8 * d + 4, (uint32_t)(c->pk[d] << 3 | ((c->by[d] >> 32) & 7)));
	}
}

/* An entry's numbers read where it stands, or with take the entry taken out: 48 bytes, or 64; 0 not there. */
static void numbers_read(void);
static int
fp_numbers(uint32_t i, uint32_t rev, int take, uint8_t *a)
{
	struct fp_conn *c = &fpc[i];

	if (i >= FP_CONNS || (c->state != FP_VALID && c->state != FP_GIVEN) || c->rev != (uint16_t)rev)
		return (0);
	memcpy(a, c->tcp, 48);
	if (take) {
		c->state = FP_TAKEN;
		fp_totals(c, a + 48);
	} else
		numbers_read();
	return (take ? 64 : 48);
}

/* What the table's own read answers: the state above the revision. */
#define	fp_flags(i)	((uint32_t)fpc[i].state << 30 | fpc[i].rev)

/* An entry written, its place's totals left; with no microflow named, a revival. */
static void
fp_create(uint32_t i, uint32_t rev, const uint8_t *tcp)
{
	struct fp_conn *c = &fpc[i];

	if (i < 2 || i >= FP_CONNS)
		die("an entry out of the table");
	c->state = FP_VALID;
	c->rev = (uint16_t)rev;
	c->last_d = 0;
	if (tcp != NULL)
		memcpy(c->tcp, tcp, 60);
	else
		memset(c->tcp, 0, 60);
}

static void
fp_mflow(uint32_t id, uint32_t rev, uint32_t i, uint32_t crev, int d, int on)
{

	if (id == 0 || id >= FP_MFLOWS || !fpm[id].used || fpm[id].rev != (rev & 0x3f))
		return;
	fpm[id].active = (uint8_t)on;
	fpm[id].conn = i;
	fpm[id].crev = (uint16_t)crev;
	fpm[id].d = (uint8_t)d;
	fpm[id].dies = 0;
}

static void drv_counts(const uint8_t *f, uint32_t len);

/* A millisecond of it: microflows that run out, and once a second what moved, told to the host. */
static void
fp_tick(void)
{
	uint8_t f[14 + 8 + 4 + 18];
	uint32_t k;

	for (k = 1; k < FP_MFLOWS; k++)
		if (fpm[k].used && ((fpm[k].dies != 0 && now_ms >= fpm[k].dies) ||
			now_ms - fpm[k].last > (fpm[k].active ? 60000 : 10000)))
			fpm[k].used = 0;
	if (now_ms % 1000 != 500)
		return;
	pf_purge();
	for (k = 2; k < FP_CONNS; k++) {
		if (!fpc[k].moved)
			continue;
		fpc[k].moved = 0;
		memset(f, 0, sizeof(f));
		be16enc(f + 12, 0xefef);
		f[14 + 2] = 1;		/* connections' counts, and the messages' version */
		f[14 + 3] = 1;
		le16enc(f + 14 + 4, 1);
		f[14 + 6] = 1;
		le32enc(f + 14 + 8, k);
		fp_totals(&fpc[k], f + 14 + 12);
		le16enc(f + 14 + 12 + 16, fpc[k].rev);
		drv_counts(f, sizeof(f));
	}
}
'''

WORLD = r'''
/* ---------------------------------------------------------------- frames, time and the two ends */

enum { WAITS, BY_HARDWARE, BY_PF, REFUSED, DROPPED };
static const char *const said[] = { "is still held", "was forwarded in hardware", "was passed by pf",
    "was refused by pf", "was dropped by the fast path" };
#define	FRAMES	4096
static struct frame {
	struct mbuf m;		/* first: if_input finds the frame by it */
	struct conn *c;
	struct seg s;
	int d, own, how, ref;	/* own: an end's, no stranger's; ref: what the second pf made of it */
	int nth;		/* of its connection, when it was sent */
	int64_t sent;
	int len;
	uint8_t b[18 + 40 + 20];
} frames[FRAMES];
static int nframes, late;	/* late: the longest an end's own frame was held, in milliseconds */

/* What a scene has happen at the wrong moment. */
static int stalled;		/* the driver's tasks wait: frames come in meanwhile */
static int closed_up;		/* its closing task alone waits */
static int closed_for;		/* or waits so many milliseconds for the fast path's answer */
static int first;		/* the closing task comes before the passes, not after them */
static int on_its_way;		/* what is sent had left for the host before the connection went into hardware */
static int early;		/* the pass a frame asks for is over before pf has the frame; 2, the driver's look */
static struct conn *opens;	/* its SYN is on its way: pf makes its states as it gets that */
static struct conn *cut_c;	/* taken out by another thread while a frame of it is with pf */
static int cut_early;		/* or once its numbers have been read for one, and not used yet */
static struct conn *gap_c;	/* while this one is out and pf has not its numbers yet, gap_send's frames come in */
static struct frame *(*gap_send)(struct conn *), *gap_f[4];
static int gap_n, gap_left;
static int gap_early;		/* before anyone has begun to give pf the numbers: octep queues them */
static int gap_task;		/* and the closing task begins right there */
static int others;		/* another receive thread's frame, while the closing task hands one up */
static void another(struct frame *f);
static void gap_now(void);

#define	COUNT(n)	((long)drv->P(n))	/* a counter of the driver's, by its sysctl's name */
static int drv_hold(struct frame *f, uint32_t id, uint32_t rev);
static int drv_find(const tuple_t *t);
static uint32_t drv_fold(const void *a);
static void drv_pass(void);
static void drv_look(void);
static void drv_tasks(void);
static void drv_closing(void);
static void drv_takeout(int i, int how);

/* An end's own frame that has come through is what the other end has; one of a stranger's changes nothing. */
static void
judged(struct frame *f, int how)
{
	struct end *to = &f->c->e[f->d ^ 1];
	uint32_t end = f->s.seq + f->s.len + ((f->s.flags & (FIN | SYN)) != 0);

	check(f->how == WAITS, "a frame went up twice");
	f->how = how;
	if (!f->own)
		return;
	check(how == BY_PF || how == BY_HARDWARE, "an end's own frame (flags %02x, %u bytes, of the %s) %s", f->s.flags,
		f->s.len, f->d == 0 ? "opener" : "other end", said[how]);
	if (f->nth != f->c->nth)	/* the last connection's: this one's ends know nothing of it */
		return;
	if (GT(end, to->has) && !GT(f->s.seq, to->has))
		to->has = end;
	if ((f->s.flags & ACK) != 0 && GT(f->s.ack, to->una))
		to->una = f->s.ack;
	late = imax(late, (int)(now_ms - f->sent));
}

static void
cut_now(void)
{
	int i = drv_find(&cut_c->tup[0]);

	cut_c = NULL;
	if (i >= 0)
		drv_takeout(i, 1);
}

static void
numbers_read(void)
{

	if (cut_c != NULL && cut_early)
		before_us = cut_now;
}

/* Handed up: pf has it. A new connection's SYN makes its states there, unless the last one still stands. */
static void
to_pf(struct frame *f)
{
	int ok = 1;

	if (f->c == opens && f->s.flags == SYN && f->own) {
		opens = NULL;
		ok = pf_opens(f->c, 0);
	}
	judged(f, ok && pf_frame(f->c->pf, f->d, &f->s) ? BY_PF : REFUSED);
}

static void
if_input(void *ifp, struct mbuf *m)
{
	struct frame *f = (struct frame *)m;

	(void)ifp;
	to_pf(f);
	if (cut_c == f->c && !cut_early)
		cut_now();
	if (others)
		another(f);
}

static struct frame *
wire(struct conn *c, int d, struct seg s, int own)
{
	const tuple_t *t = &c->tup[d];
	struct frame *f = &frames[nframes++ % FRAMES];
	uint32_t id, rev;
	uint8_t *ip, *th;
	int v6 = t->af == AF_INET6, hl = v6 ? 40 : 20, l2 = ETHER_HDR_LEN + (c->tag ? ETHER_VLAN_ENCAP_LEN : 0), v;
	int held;

	*f = (struct frame){ .c = c, .s = s, .d = d, .own = own, .nth = c->nth, .sent = now_ms, .len = l2 + hl + 20 };
	if (c->tag) {
		be16enc(f->b + 12, ETHERTYPE_VLAN);
		be16enc(f->b + 14, 100);
	}
	be16enc(f->b + l2 - 2, v6 ? ETHERTYPE_IPV6 : ETHERTYPE_IP);
	ip = f->b + l2;
	th = ip + hl;
	ip[0] = v6 ? 0x60 : 0x45;
	be16enc(ip + (v6 ? 4 : 2), (uint16_t)(20 + s.len + (v6 ? 0 : 20)));
	ip[v6 ? 6 : 9] = IPPROTO_TCP;
	memcpy(ip + (v6 ? 8 : 12), v6 ? (const void *)t->sip6 : &t->sip, v6 ? 16 : 4);
	memcpy(ip + (v6 ? 24 : 16), v6 ? (const void *)t->dip6 : &t->dip, v6 ? 16 : 4);
	memcpy(th, &t->sport, 2);
	memcpy(th + 2, &t->dport, 2);
	be32enc(th + 4, s.seq);
	be32enc(th + 8, s.ack);
	th[12] = 5 << 4;
	th[13] = s.flags;
	be16enc(th + 14, s.win);
	f->m.m_pkthdr.rcvif = f;
	f->m.m_data = f->b;
	f->m.m_len = f->len;
	if (on_its_way) {
		id = fp_microflow(t);
		rev = fpm[id].rev;
		v = 0;
	} else
		v = fp_frame(t, &s, &id, &rev);
	held = v == 0 && drv_hold(f, id, rev);
	if (v == 0 && early == 1 && !stalled)
		drv_pass();
	else if (v == 0 && early == 2)
		drv_look();
	f->ref = pf_frame(c->ref, d, &s);
	if (own && !f->ref)
		die("the test's own fault: pf by itself refuses an end's own frame");
	pf_due[c->pf[0]][d] += v == 1;
	if (v != 0)
		judged(f, v == 1 ? BY_HARDWARE : DROPPED);
	else if (!held)
		to_pf(f);
	return (f);
}

/* What an end sends of its own: from where it stands, and it goes on. */
static struct frame *
say(struct conn *c, int d, int flags, uint32_t len)
{
	struct end *e = &c->e[d];
	struct seg s = { e->nxt, (flags & ACK) != 0 ? e->has : 0, len, e->win, (uint8_t)flags };

	e->nxt += len + ((flags & (FIN | SYN)) != 0);
	return (wire(c, d, s, 1));
}

/* A stranger's, as end d: so far from the numbers that end stands at. */
static struct frame *
forge(struct conn *c, int d, int flags, uint32_t off, uint32_t ackoff, uint32_t len)
{
	struct end *e = &c->e[d];
	struct seg s = { e->nxt + off, (flags & ACK) != 0 ? e->has + ackoff : 0, len, e->win, (uint8_t)flags };

	return (wire(c, d, s, 0));
}
#define	stray(c, d, flags, off)	forge(c, d, flags, off, off, 0)

/* What an end may still send: the other's window less what it has not heard of. */
static uint32_t
may(const struct conn *c, int d)
{
	uint32_t w = (uint32_t)c->e[d ^ 1].win << c->e[d ^ 1].scale, out = c->e[d].nxt - c->e[d].una;

	return (out >= w ? 0 : w - out);
}

/* Less than n, drawn from a seed. */
static uint32_t luck;
static uint32_t
any(uint32_t n)
{

	luck = luck * 1103515245 + 12345;
	return ((luck >> 8) % n);
}

static void
run(int ms)
{

	while (ms-- > 0) {
		now_ms++;
		ticks++;
		closed_for -= closed_for > 0;
		fp_tick();
		if (!stalled)
			drv_tasks();
	}
}

/* One stream's worth: n segments one way, an acknowledgement of each second one, k ms apart. */
static void
talk(struct conn *c, int d, int n, uint32_t len, int k)
{
	int i;

	for (i = 0; i < n; i++) {
		say(c, d, ACK, len);
		if (i & 1)
			say(c, d ^ 1, ACK, 0);
		run(k);
	}
	say(c, d ^ 1, ACK, 0);
}

/* The closing task on a thread of its own: where it waits it sleeps, and what it waits for goes on. */
static ucontext_t this_thread, that_thread;
static int beside, asleep, slept;
static void
closing_thread(void)
{

	drv_closing();
	beside = asleep = 0;
}

static void
closing_beside(void)
{
	static char stack[1 << 18];

	if (!asleep) {
		(void)getcontext(&that_thread);
		that_thread.uc_stack.ss_sp = stack;
		that_thread.uc_stack.ss_size = sizeof(stack);
		that_thread.uc_link = &this_thread;
		makecontext(&that_thread, closing_thread, 0);
	}
	beside = 1;
	(void)swapcontext(&this_thread, &that_thread);
}

static int
pause(const char *why, int n)
{

	(void)why;
	(void)n;
	if (!beside)
		die("a task waits for something no thread is doing");
	beside = 0;
	asleep = 1;
	slept++;
	(void)swapcontext(&that_thread, &this_thread);
	return (0);
}

/* The driver turns to pf with no lock held: the moment for what another thread does. */
static void
in_a_vnet(void)
{

	if (gap_c != NULL && !gap_early && gap_left > 0 && drv_find(&gap_c->tup[0]) < 0)
		gap_now();
}

static void
gap_now(void)
{
	struct conn *c = gap_c;

	gap_c = NULL;
	while (c != NULL && gap_left-- > 0)
		gap_f[gap_n++] = gap_send(c);
	if (c != NULL && gap_task)
		closing_beside();
}

/* The three frames that make a new connection: the second once the first has come through. */
static void
begin(struct conn *c)
{
	struct seg s = { c->e[0].nxt, 0, 0, c->e[0].win, SYN };
	struct frame *f;
	int i;

	if (!pf_opens(c, 1))
		die("a port used again under a connection that is not over");
	opens = c;
	f = wire(c, 0, s, 1);
	for (i = 0; i < 30 && f->how == WAITS; i++)
		run(1);
	c->e[1].has = ++c->e[0].nxt;
	s = (struct seg){ c->e[1].nxt, c->e[1].has, 0, c->e[1].win, SYN | ACK };
	wire(c, 1, s, 1);
	c->e[0].has = ++c->e[1].nxt;
	say(c, 0, ACK, 0);
	if (pf_stands(c->pf) != 2 || pf_stands(c->ref) != 2)
		die("the handshake is not through");
}

/* From the command line: the first sequence number, IPv6, what is translated, the window's scale. */
static int isn, v6, nat, scl;
static void
ends_of(struct conn *c, int port)
{
	static const uint8_t a6[16] = { 0x20, 0x01, 0x0d, 0xb8, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x10 };
	static const uint8_t b6[16] = { 0x20, 0x01, 0x0d, 0xb8, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x20 };
	tuple_t *t = c->tup;

	memset(c, 0, sizeof(*c));
	c->tag = (nat & 4) != 0;
	t[0].af = v6 ? AF_INET6 : AF_INET;
	t[0].proto = IPPROTO_TCP;
	t[0].sip = htonl(0xc000020a);		/* 192.0.2.10 */
	t[0].dip = htonl(0xc6336414);		/* 198.51.100.20 */
	t[0].sport = htons(40000 + port);
	t[0].dport = htons(443);
	if (v6) {
		memcpy(t[0].sip6, a6, 16);
		memcpy(t[0].dip6, b6, 16);
		t[0].sip = drv_fold(t[0].sip6);
		t[0].dip = drv_fold(t[0].dip6);
	}
	t[1] = to_whom(&t[0]);
	t[1].dip = t[0].sip;
	t[1].dport = t[0].sport;
	memcpy(t[1].dip6, t[0].sip6, 16);
	if (!v6 && (nat & 1)) {			/* the opener's address translated */
		t[1].dip = htonl(0xcb007105);	/* 203.0.113.5 */
		t[1].dport = htons(20000 + port);
	}
	if (!v6 && (nat & 2)) {			/* a port forward */
		t[0].dip = htonl(0xcb007107);	/* 203.0.113.7 */
		t[0].dport = htons(8443);
	}
	c->e[0] = (struct end){ .nxt = (uint32_t)isn, .win = scl ? 1024 : 65000, .scale = (uint8_t)scl };
	c->e[1] = (struct end){ .nxt = (uint32_t)isn * 7 + 13, .win = scl ? 4096 : 64000, .scale = (uint8_t)scl };
	c->e[0].una = c->e[0].nxt;
	c->e[1].una = c->e[1].nxt;
}

/* The same four numbers, used again: new sequence numbers, and new states in pf. */
static void
again(struct conn *c, uint32_t from)
{
	int d;

	for (d = 0; d < 2; d++)
		c->e[d].nxt = c->e[d].una = c->e[d].has = (uint32_t)isn * 31 + from;
	c->nth++;
	begin(c);
}
'''

OCTEP = r'''
/* ---------------------------------------------------------------- octep */

#define	P(n)	dp_##n		/* its counters and settings, by the names both drivers' sysctls have */
#define	AUTO	dp_auto
#define	QUEUED	1		/* a take-out queues what it has for pf: between the two the table has neither */
static struct octep_softc *drv;

static int pfsync_up;		/* a peer's copy is kept up to date by the keep-alive */
bool octep_pf_pfsync_up(void) { return (pfsync_up != 0); }
static struct pf_kstate *
octep_pf_walk(const struct pf_state_key_cmp *key, u_int dir, int lock, int *dying) { return (pf_find(key, dir)); }
static struct pf_kstate *
octep_pf_get(const struct pf_state_key_cmp *key, u_int dir, int *dying) { return (pf_find(key, dir)); }
int octep_pf_count(const tuple_t *tup, const uint64_t *pk, const uint64_t *by) { return (pf_counts(tup, pk)); }

/* The commands that name a connection, answered by the model of the fast path. */
static int
octep_rpc_post(struct octep_softc *sc)
{
	uint8_t *a = sc->rpc_last_reply;
	uint32_t i = sc->rpc_conn_idx;
	int n, take = sc->rpc_cmd_num == OCTEP_RPC_CMD_CONN_RECLAIM_FP;

	memset(a, 0, 128);
	sc->rpc_wait_n++;
	sc->rpc_last_len = 0;
	switch (sc->rpc_cmd_num) {
	case OCTEP_RPC_CMD_CONN_GET_FP_TCP_STATE:
	case OCTEP_RPC_CMD_CONN_RECLAIM_FP:
		n = fp_numbers(i, sc->rpc_conn_rev, take, a);
		sc->rpc_last_len = (uint16_t)(n == 0 ? 4 : n);
		return (n == 0 ? EIO : 0);
	case OCTEP_RPC_CMD_LO_CONN_READ:
		i = sc->rpc_s_index;
		le32enc(a, i);
		le32enc(a + 8, fp_flags(i));
		a[8 + 64] = fpc[i].tcp[44];
		sc->rpc_last_len = 104;
		return (0);
	case OCTEP_RPC_CMD_FLOW_CREATE_FP:
		fp_create(i, sc->rpc_conn_rev, sc->rpc_conn_tcp_on ? sc->rpc_conn_tcp : NULL);
		if (sc->rpc_flow_valid & 1)
			fp_mflow(sc->rpc_mflow_id, sc->rpc_mflow_rev, i, sc->rpc_conn_rev, 0, 1);
		if (sc->rpc_flow_valid & 2)
			fp_mflow(sc->rpc_mflow2_id, sc->rpc_mflow2_rev, i, sc->rpc_conn_rev, 1, 1);
		return (0);
	case OCTEP_RPC_CMD_MFLOW_PROGRAM:
		fp_mflow(sc->rpc_mflow_id, sc->rpc_mflow_rev, sc->rpc_mflow_conn, sc->rpc_mflow_conn_rev,
			(int)sc->rpc_mflow_dir, sc->rpc_mflow_state == OCTEP_MFLOW_STATE_ACTIVE);
		return (0);
	}
	die("a command the model does not know");
	return (EIO);
}
static int octep_rpc_post_write(struct octep_softc *sc) { return (octep_rpc_post(sc)); }

int
octep_rpc_mflow_peek(struct octep_softc *sc, uint32_t slot, uint32_t *valid, uint32_t *rev, uint32_t *stamp)
{

	*valid = fpm[slot].used;
	*rev = fpm[slot].rev;
	*stamp = (uint32_t)fpm[slot].last;
	return (0);
}

/*
 * octep_dp_flow_make's part in this, and its own words where it asks whose the entry is and where it decides
 * on the window. A direction under a new name is attached to the connection the table holds; a new connection
 * is made of both directions' candidates once pf's states are settled; and pf's states are marked loose after
 * either.
 */
static int
octep_dp_flow_make(struct octep_softc *sc, const tuple_t *tin, uint32_t slot, uint32_t rev, int in_dif,
    uint16_t tag, uint16_t fsa, uint16_t fsa_rev, const uint8_t *mac, uint16_t vlan, struct sbuf *sb, int *stop)
{
	tuple_t t = *tin, tup[2];
	struct octep_pf_state st;
	struct octep_pf_tcp pt;
	struct octep_conn *c;
	uint8_t tcpblk[OCTEP_CONN_TCP_LEN], closing = 0;
	uint32_t id[2], idrev[2];
	uint16_t dtag[2], sa, sa_rev;
	int d, k, n, both, dif[2], tcp_on, tcp_able, attach, made, over, err, ipsec = 0;

	if (slot == 0 || !octep_pf_state_read(&t, &st))
		return (ENOENT);
	octep_conn_tuples(&st, &t, tup);
	d = st.original ? 0 : 1;
	mtx_lock(&sc->mtx);
	c = octep_conn_find(sc, &t, &d);
	attach = c != NULL;
	made = attach ? c->made : 0;
	over = attach && c->over;
	err = !attach ? 0 : c->doomed ? EAGAIN : c->mf[d].state == OCTEP_MF_PROGRAMMED && c->mf[d].slot == slot &&
		c->mf[d].rev == rev ? EEXIST : 0;
	mtx_unlock(&sc->mtx);
	if (err != 0)
		return (err);
@OUTLIVED@
	if (err != 0)
		return (err);
	if (!attach && (!octep_pf_settled(&tup[0]) || !octep_pf_settled(&tup[1])))
		return (EAGAIN);
@WINDOW@
	id[d] = slot;
	idrev[d] = rev;
	dif[d] = in_dif;
	dtag[d] = tag;
	k = d ^ 1;
	both = octep_flow_cand_ident(sc, &tup[k], attach ? 0 : sc->dp_cand_age, &id[k], &idrev[k], &dif[k], &dtag[k],
		&sa, &sa_rev, attach ? NULL : &closing, NULL, NULL);
	if (!attach && (!both || closing))
		return (EAGAIN);
	mtx_lock(&sc->mtx);
	c = attach ? octep_conn_find(sc, &t, NULL) :
		octep_conn_alloc(sc, &st, tup, d, slot, rev, in_dif, tag, tcp_on ? tcpblk : NULL, tcp_able);
	if (c == NULL) {
		mtx_unlock(&sc->mtx);
		if (stop != NULL)
			*stop = 1;
		return (ENOSPC);
	}
	for (n = 0, k = d; n < 1 + both; n++, k ^= 1) {
		c->mf[k].slot = id[k];
		c->mf[k].rev = idrev[k];
		c->mf[k].in_dif = dif[k];
		c->mf[k].in_tag = dtag[k];
		c->mf[k].punts = c->mf[k].ka_seen = 0;
		c->mf[k].state = OCTEP_MF_PROGRAMMED;
		if (attach && octep_rpc_mflow_set(sc, c, k, OCTEP_MFLOW_STATE_ACTIVE) != 0)
			die("a direction was not attached");
	}
	if (!attach && octep_rpc_flow_create(sc, c, 3) != 0)
		die("a connection was not made");
	mtx_unlock(&sc->mtx);
	if (sc->dp_pf_sloppy != 0) {
		(void)octep_pf_mark_sloppy(&tup[0]);
		(void)octep_pf_mark_sloppy(&tup[1]);
	}
	return (0);
}

static void
drv_start(uint32_t cap)
{
	static struct taskqueue tq;
	struct octep_softc *sc = drv = calloc(1, sizeof(*sc));
	uint32_t i;

	defaults(sc);
	sc->dp_auto = sc->dp_link_running = 1;
	sc->dp_hw_to_pf = 1;	/* bringup.sh writes it */
	sc->dp_fast_tq = &tq;
	sc->dp_fast_hold = ticks;
	sc->dp_nif = 2;
	sc->dp_if[0].tag = 1;
	sc->dp_if[1].tag = 2;
	sc->rpc_sfos = 22;	/* whose reclaim answers carry the slot's totals */
	sc->dp_conn_cap = sc->dp_conn_max = cap;
	sc->dp_conn_hbits = 8;
	sc->dp_conn = calloc(cap, sizeof(*sc->dp_conn));
	sc->dp_conn_head = calloc(256, sizeof(*sc->dp_conn_head));
	sc->dp_conn_free = calloc(cap, sizeof(*sc->dp_conn_free));
	sc->dp_conn_live = calloc(cap, sizeof(*sc->dp_conn_live));
	for (i = 0; i + 2 < cap; i++)
		sc->dp_conn_free[i] = cap - 1 - i;
	sc->dp_conn_nfree = cap - 2;
	sc->dp_hold = calloc(OCTEP_HOLD_MAX, sizeof(*sc->dp_hold));
	mbufq_init(&sc->dp_closing_q, OCTEP_CLOSING_QLEN);
}

static int
drv_find(const tuple_t *t)
{
	struct octep_conn *c = octep_conn_find(drv, t, NULL);

	return (c != NULL ? (int)c->idx : -1);
}
#define	drv_conn(i)	(drv->dp_conn[i])
static uint32_t drv_fold(const void *a) { return (octep_fold6(a)); }
static void drv_counts(const uint8_t *f, uint32_t len) { octep_dp_cmsg_rx(drv, f, len); }

/* The receive pass's part in it: every frame is read. */
static int
drv_hold(struct frame *f, uint32_t id, uint32_t rev)
{
	tuple_t t;
	int kind;

	drv->dp_rx_prefix_seq++;
	kind = octep_dp_rx_tuple(drv, (uint16_t)(f->d + 1), id, rev, f->b, (uint32_t)f->len, &t);
	return (kind != 0 && octep_dp_closing_hold(drv, &f->m, &t, kind, id != 0));
}

/* The driver's own queue has the kicked drain, the system's the link poll, a second apart, and the closing task. */
static void
drv_closing(void)
{

	if (!drv->dp_closing_task.due || closed_up || closed_for > 0)
		return;
	drv->dp_closing_task.due = 0;
	octep_dp_closing_task(drv, 0);
}

static void
drv_pass(void)
{

	if (!drv->dp_fast_task.due || ticks - drv->dp_fast_hold < 0)
		return;
	drv->dp_fast_task.due = 0;
	octep_dp_fast_task(drv, 0);
}

static void
drv_look(void)
{
	struct octep_softc *sc = drv;

	sc->dp_fast_make_left = 100;
	octep_flow_keepalive(sc);
	octep_flow_sweep(sc);
	octep_dp_handback_run(sc);
	if (sc->dp_auto != 0)
		(void)octep_dp_flow_drain(sc, 0);
}

static void
drv_tasks(void)
{

	if (first)
		drv_closing();
	drv_pass();
	if (now_ms % 1000 == 250)
		drv_look();
	drv_closing();
}

/* Taken out by the driver itself: how 1 as it is, 0 while the host has its frames. */
static void
drv_takeout(int i, int how)
{

	mtx_lock(&drv->mtx);
	(void)octep_conn_takeout(drv, &drv->dp_conn[i], how ? how : OCTEP_TAKEOUT_GIVEN);
	mtx_unlock(&drv->mtx);
	if (gap_early)
		gap_now();
	octep_dp_handback_run(drv);
}

/* The rules loaded again: the driver forgets its table, the fast path its microflows. */
static void
drv_forget(void)
{

	mtx_lock(&drv->mtx);
	fp_void();
	octep_dp_flows_forget(drv);
	mtx_unlock(&drv->mtx);
	octep_dp_forgot_give(drv);
}

/* Other connections take the places a direction's frames are kept in: as many as there are, a tick later. */
static void
drv_crowd_out(const struct conn *c, int d)
{
	struct octep_tcp_seg s = { .seq = c->e[d].nxt + 0x1000000, .ack = c->e[d].has + 0x1000000, .flags = ACK,
		.valid = 1 };
	const tuple_t *t = &c->tup[d];
	tuple_t o = *t;
	int n = 0, i;

	run(1);
	for (i = 1; n < OCTEP_FLOW_CAND_WAYS; i++) {
		o.sport = htons(i);
		if (octep_flow_cand_slot(&o) != octep_flow_cand_slot(t) || o.sport == t->sport)
			continue;
		octep_flow_cand_put(drv, &o, 900, 1, 0, 1, 0, 0, 0, &s, NULL, 0, 0);
		n++;
	}
}

/* Another thread takes out the connection of these tuples, and pf does not have its numbers yet; NULL: it has. */
static void
drv_elsewhere(const tuple_t *t)
{
	static struct octep_handback h;

	if (t != NULL)
		memcpy(h.tuple, t, sizeof(h.tuple));
	drv->dp_hb_now = t != NULL ? &h : NULL;
}
'''

NPUEP = r'''
/* ---------------------------------------------------------------- npuep */

#define	P(n)	n
#define	AUTO	autom
#define	QUEUED	0
static struct npuflow_softc *drv;

static int pfsync_up;		/* a peer's copy is kept up to date by the keep-alive */
bool npuep_pf_pfsync_up(void) { return (pfsync_up != 0); }
static struct pf_kstate *
npuep_pf_walk(const struct pf_state_key_cmp *key, u_int dir, int lock, int *dying) { return (pf_find(key, dir)); }
static struct pf_kstate *
npuep_pf_get(const struct pf_state_key_cmp *key, u_int dir, int *dying) { return (pf_find(key, dir)); }
int npuep_pf_count(const tuple_t *tup, const uint64_t *pk, const uint64_t *by) { return (pf_counts(tup, pk)); }

/* The commands that name a connection, answered by the model of the fast path. */
int
npurpc_send(uint8_t cmd, const void *pl, int plen, void *resp, int rlen, int *rc)
{
	const uint8_t *p = pl;
	uint8_t *a = resp;
	int n;

	*rc = 0;
	memset(a, 0, (size_t)rlen);
	if (cmd == RPC_CMD_LO_CONN_READ) {
		le32enc(a, le32dec(p + RPC_TBL_S_INDEX));
		le32enc(a + 8, fp_flags(le32dec(a)));
		return (rlen);
	}
	if (cmd != RPC_CMD_CONN_GET_FP_TCP_STATE && cmd != RPC_CMD_CONN_RECLAIM_FP)
		die("a command the model does not know");
	n = fp_numbers(le32dec(p), le16dec(p + 4), cmd == RPC_CMD_CONN_RECLAIM_FP, a);
	*rc = n == 0 ? ENOENT : 0;
	return (n == 0 ? 4 : n);
}

int
npurpc_send_posted(uint8_t cmd, const void *req, int plen)
{
	const uint8_t *q = req;

	if (cmd != RPC_CMD_FLOW_CREATE_FP || le32dec(q + NPURPC_FLOW_OFF_VALID) != 0)
		die("a posted command that is no revival");
	fp_create(le32dec(q), le32dec(q + 4) & 0xffff, q + NPUFLOW_CONN_OFF_TCP);
	return (0);
}

/*
 * npuflow_make's part in this, and its own words where it decides on the window and where it fills that in:
 * both directions' candidates and pf's settled states wanted, the entry and both its microflows written, and
 * pf's states marked loose.
 */
static int
npuflow_make(struct npuflow_softc *sc, uint32_t id, int slot, struct sbuf *sb)
{
	struct npuep_pf_state st;
	struct npuep_pf_tcp pt;
	struct npuep_flow_cand c, r;
	struct npuflow_conn *n;
	tuple_t tup[2];
	uint8_t tcpblk[NPUFLOW_CONN_TCP_LEN];
	int ci, d, i, k, tcp_on, tcp_able;

	c = sc->cand[slot];
	if (c.frames == 0 || c.id != id)
		return (ENOENT);
	if (!npuep_pf_state_read(&c.tuple, &st) || !npuep_pf_settled(&c.tuple))
		return (EAGAIN);
	npuflow_tuples(&st, &c.tuple, tup);
	d = st.original ? 0 : 1;
@WINDOW@
	if ((i = npuflow_find_tuple(sc, &tup[d ^ 1])) < 0)
		return (EAGAIN);
	r = sc->cand[i];
	if (npuflow_conn_find(sc, &tup[0]) >= 0)
		return (EEXIST);
	FLOW_LOCK(sc);
	if ((ci = npuflow_conn_alloc(sc, tup, d, &st)) < 0) {
		FLOW_UNLOCK(sc);
		return (ENOSPC);
	}
	n = &sc->conn[ci];
	n->tcp_on = (uint8_t)tcp_on;
@FILLED@
	fp_create((uint32_t)ci, n->conn_rev, tcp_on ? tcpblk : NULL);
	for (k = 0; k < 2; k++) {
		n->mf_id[k] = k == d ? c.id : r.id;
		n->mf_rev[k] = k == d ? c.rev : r.rev;
		fp_mflow(n->mf_id[k], n->mf_rev[k], (uint32_t)ci, n->conn_rev, k, 1);
	}
	n->when = ticks;
	n->making = 0;
	FLOW_UNLOCK(sc);
	if (sc->pf_sloppy)
		(void)(npuep_pf_mark_sloppy(&tup[0]) + npuep_pf_mark_sloppy(&tup[1]));
	return (0);
}

static void
drv_start(uint32_t cap)
{
	struct npuflow_softc *sc = drv = npuflow_sc = calloc(1, sizeof(*sc));
	uint32_t i;

	defaults(sc);
	sc->autom = 1;
	sc->conn_cap = sc->conn_max = cap;
	sc->conn_hbits = 8;
	sc->conn = calloc(cap, sizeof(*sc->conn));
	sc->conn_head = calloc(256, sizeof(*sc->conn_head));
	sc->conn_free = calloc(cap, sizeof(*sc->conn_free));
	sc->conn_live = calloc(cap, sizeof(*sc->conn_live));
	for (i = 0; i + 2 < cap; i++)
		sc->conn_free[i] = cap - 1 - i;
	sc->conn_nfree = cap - 2;
	mbufq_init(&sc->closing_q, NPUFLOW_CLOSING_QLEN);
}

static int drv_find(const tuple_t *t) { return (npuflow_conn_find(drv, t)); }
#define	drv_conn(i)	(drv->conn[i])
static uint32_t drv_fold(const void *a) { return (npuflow_fold6(a)); }
static void drv_counts(const uint8_t *f, uint32_t len) { npuflow_cmsg_rx(f, len); }

/* The receive pass's part in it: a frame that names no microflow is not read. */
static int
drv_hold(struct frame *f, uint32_t id, uint32_t rev)
{
	uint32_t l2 = ETHER_HDR_LEN + (f->c->tag ? ETHER_VLAN_ENCAP_LEN : 0), len = (uint32_t)f->len - l2;
	const uint8_t *ip = f->b + l2;
	struct npuep_tcp_seg seg;
	tuple_t t;
	int six = f->c->tup[f->d].af == AF_INET6, closing;

	if (id == 0 || !(six ? npuflow_tuple_from_ip6(ip, len, &t) : npuflow_tuple_from_ip(ip, len, &t)))
		return (0);
	npuflow_tcp_seg(ip, len, &seg);
	closing = npuflow_tcp_closing(ip, len, six);
	if (!closing)
		closing = npuflow_closing_behind(&t, &seg);
	npuflow_cand_push(f->d, (uint16_t)(f->d + 1), id, rev, &t, closing, &seg, f->b, 0, 0);
	return (closing && npuflow_closing_hold(&f->m, &t, closing));
}

/* What npuflow_sweep does about these connections, a second apart. */
static void
drv_look(void)
{
	struct npuflow_softc *sc = drv;
	struct npuep_flow_cand *c;

	for (c = sc->cand; c < &sc->cand[NPUFLOW_CAND_MAX]; c++) {
		if (c->frames != 0 && ticks - c->when > NPUFLOW_CAND_AGE * hz)
			c->frames = 0;
		if (c->frames == 0)
			continue;
		c->pf_seen = (uint8_t)npuep_pf_state_read(&c->tuple, &c->st);
		c->pf_settled = (uint8_t)(c->pf_seen && npuep_pf_settled(&c->tuple));
		c->nh_ok = 1;
	}
	sx_xlock(&sc->sx);
	npuflow_keepalive(sc);
	if (sc->autom) {
		npuflow_letgo(sc);
		npuflow_automake(sc);
	}
	sx_xunlock(&sc->sx);
}

/* Its one task queue: the let-go pass where a frame asked for it, the sweep, the closing task. */
static void
drv_closing(void)
{

	if (!drv->closing_task.due || closed_up || closed_for > 0)
		return;
	drv->closing_task.due = 0;
	npuflow_closing_task(drv, 0);
}

static void
drv_pass(void)
{

	if (!drv->fast_task.due)
		return;
	drv->fast_task.due = 0;
	npuflow_fast(drv, 0);
}

static void
drv_tasks(void)
{

	if (first)
		drv_closing();
	drv_pass();
	if (now_ms % 1000 == 250)
		drv_look();
	drv_closing();
}

/* Taken out by the driver itself: how 1 as it is, 0 while the host has its frames. */
static void drv_takeout(int i, int how) { npuflow_takeout_how(drv, i, how); }

/* The rules loaded again: the driver forgets its table, the fast path its microflows. */
static void
drv_forget(void)
{

	sx_xlock(&drv->sx);
	fp_void();
	npuflow_forget_all(drv);
	sx_xunlock(&drv->sx);
}

/* Other connections take the places a direction's frames are kept in: nothing of this is kept there. */
static void drv_crowd_out(const struct conn *c, int d) { }

/* Another thread takes out the connection of these tuples, and pf does not have its numbers yet; NULL: it has. */
static void drv_elsewhere(const tuple_t *t) { drv->closing_wait = t; }
'''

SCENES = r'''
/* ---------------------------------------------------------------- the scenes: what they are made of */

static struct conn A, B, C;
static int evil;		/* the stranger sends data too, as one of the ends */

/* A connection made, in hardware, its window checked, and some of its data through it. */
static void
up(struct conn *c, int port)
{
	int i;

	ends_of(c, port);
	begin(c);
	talk(c, 0, 4, 100, 1);
	talk(c, 1, 4, 1000, 1);
	run(1300);
	if ((i = drv_find(&c->tup[0])) < 0)
		die("the connection was not made");
	check(drv_conn(i).tcp_on == 1, "it was not made with its window checked");
	talk(c, 1, 20, 1400, 1);
	talk(c, 0, 10, 1400, 1);
	check(fp_forwarded > 0, "nothing went through hardware");
}

/* The fast path gives it back by its own rule: one end's acknowledgement, twelve times and no more. */
static void
giveback(struct conn *c, int d)
{
	int i, n = drv_find(&c->tup[0]);

	for (i = 0; i < 13; i++)
		say(c, d, ACK, 0);
	if (n < 0 || fpc[n].state != FP_GIVEN)
		die("it was not given back");
}

/* Data of the ends in w over the host until the driver puts it back. */
static void
back(struct conn *c, int w)
{
	int n = drv_find(&c->tup[0]), t;

	for (t = 0; t < 3000 && fpc[n].state != FP_VALID; t += 10) {
		if (w & 1)
			say(c, 0, ACK, 1400);
		if (w & 2)
			say(c, 1, ACK, 1400);
		run(10);
	}
	check(fpc[n].state == FP_VALID, "it was not revived in %d ms", t);
}

/* And there it stands where its ends stand: what each has sent, and has acknowledged of the other's. */
static void
back_right(struct conn *c, int w)
{
	uint8_t *p;
	int d;

	back(c, w);
	check(drv_conn(drv_find(&c->tup[0])).tcp_on == 2, "it was not revived with its numbers");
	for (d = 0; d < 2; d++) {
		p = fpc[drv_find(&c->tup[0])].tcp + 16 * d;
		check(le32dec(p) == c->e[d].nxt && le32dec(p + 12) == c->e[d ^ 1].una,
			"revived with the %s's data %d short, and %d less acknowledged by it",
			d == 0 ? "opener" : "other end", (int32_t)(c->e[d].nxt - le32dec(p)),
			(int32_t)(c->e[d ^ 1].una - le32dec(p + 12)));
	}
}

/* Revived with its numbers and the check off, and more data each way through it in hardware since. */
static void
revived(struct conn *c)
{

	giveback(c, 0);
	back_right(c, 3);
	run(1000);
	talk(c, 1, 30, 1400, 1);
	talk(c, 0, 20, 1400, 1);
	check(fpc[drv_find(&c->tup[0])].state == FP_VALID, "it did not stay in hardware");
}

/* One end closes, the other after it: both FINs taken by pf, and the connection over there. */
static void
closes(struct conn *c, int d, int crossing)
{

	say(c, d, FIN | ACK, 0);
	if (!crossing)
		run(2);
	say(c, d ^ 1, ACK, 0);
	say(c, d ^ 1, FIN | ACK, 0);
	run(2);
	say(c, d, ACK, 0);
	run(2);
	check(pf_stands(c->pf) == 0, "pf has the connection standing after both FINs");
	check(pf_stands(c->ref) == 0, "the test's own fault: the connection is not over");
}

static void
resets(struct conn *c, int d)
{

	say(c, d, RST | ACK, 0);
	run(3);
	check(pf_stands(c->pf) == 0, "pf has the connection standing after its reset");
}

/* A stranger's frame is refused, and the connection stands. */
static void
refused(struct conn *c, int d, int flags, uint32_t off)
{
	struct frame *f = stray(c, d, flags, off);

	run(3);
	check(f->how == REFUSED || f->how == DROPPED, "a stranger's frame (flags %02x, %d from the %s) %s", flags,
		(int32_t)off, d == 0 ? "opener" : "other end", said[f->how]);
	check(pf_stands(c->pf) == 2, "a stranger's frame ended the connection");
}

/* Outside what an end is let send whatever the scale: where a stranger's frames are, and before them their data. */
#define	FAR	(scl > 9 ? 0x10000000u : 0x4000000u)
#define	AHEAD	(scl > 9 ? 0xc000000u : 0x3000000u)
#define	NEAR	(scl > 9 ? 0x8000000u : scl > 7 ? 0x800000u : 0x200000u)
#define	BIG	(scl ? 65000u : 30000u)			/* a segment as the host's receive coalesces them */

/* It goes on: data each way, over whichever path takes it, every frame of it through. */
static void
goes_on(struct conn *c)
{

	talk(c, 0, 6, 1400, 1);
	talk(c, 1, 6, 1400, 1);
	run(500);
	talk(c, 1, 6, 1400, 1);
	check(pf_stands(c->pf) == 2, "the connection does not stand");
}

/* Taken out by the driver, how as there; pf goes on by itself, by its numbers. */
static void
taken_out(struct conn *c, int how)
{

	drv_takeout(drv_find(&c->tup[0]), how);
	check(!pf_loose(c), "taken out, and pf left to take anything");
}

/* A segment of its own that was on its way to the host before the connection went into hardware. */
static void
late_say(struct conn *c, int d, uint32_t len)
{

	on_its_way = 1;
	say(c, d, ACK, len);
	on_its_way = 0;
}

/* The numbers of a revived one count from the first whose numbers have moved: another connection's, here. */
static void
seen_to_follow(void)
{

	up(&C, 99);
	revived(&C);
	closes(&C, 0, 0);
	check(COUNT(tcp_follows) == 1, "the driver was not shown that the fast path follows");
}

/* ---------------------------------------------------------------- how it ends by itself */

static void
s_close(void)
{
	int d, k;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 2; k++) {
			up(&A, d * 2 + k);
			revived(&A);
			closes(&A, d, k);
			up(&A, 4 + d * 2 + k);
			revived(&A);
			resets(&A, d);
		}
	check(COUNT(closing_checked) >= 12, "pf judged %ld of 12 frames by the fast path's numbers",
		COUNT(closing_checked));
	check(COUNT(closing_followed) >= 12, "%ld of them by a revived connection's", COUNT(closing_followed));
	check(COUNT(closing_refused) == 0, "the driver says pf refused %ld of them", COUNT(closing_refused));
}

/* Every way of it: d closes first. */
static void
ends(struct conn *c, int d, int data, int both, int half, int again_, int rst)
{
	struct seg s;

	say(c, d, FIN | ACK, (uint32_t)data);
	s = (struct seg){ c->e[d].nxt - 1 - (uint32_t)data, c->e[d].has, (uint32_t)data, c->e[d].win, FIN | ACK };
	if (both)
		say(c, d ^ 1, FIN | ACK, (uint32_t)data / 2);	/* before it has the other's */
	run(3);
	if (half && !both) {
		talk(c, d ^ 1, half, 1400, 1);		/* the other end has more to say */
		run(1000);
		talk(c, d ^ 1, half, 1400, 1);
	}
	if (again_) {
		wire(c, d, s, 1);			/* its FIN was lost further on */
		run(3);
	}
	if (rst == 1)
		say(c, d, RST, 0);			/* it hears data after it has closed */
	else {
		say(c, d ^ 1, ACK, 0);
		if (!both)
			say(c, d ^ 1, FIN | ACK, 0);
		run(3);
		say(c, d, ACK, 0);
		if (rst == 2)
			say(c, d ^ 1, RST | ACK, 0);
	}
	run(3);
	check(pf_stands(c->pf) == 0, "pf has it standing after its end (%d %d %d %d %d %d)", d, data, both, half,
		again_, rst);
	check(pf_stands(c->ref) == 0, "the test's own fault: the connection is not over");
}

static void
s_ends(void)
{
	static const int w[][5] = { { 700, 0, 0, 0, 0 }, { 0, 1, 0, 0, 0 }, { 700, 1, 0, 0, 0 }, { 0, 0, 20, 0, 0 },
		{ 300, 0, 20, 1, 0 }, { 0, 0, 0, 0, 1 }, { 700, 0, 0, 0, 1 }, { 700, 0, 12, 1, 1 }, { 1400, 0, 0, 1, 2 },
		{ 0, 0, 4, 0, 2 } };
	int i, k;

	for (i = 0; i < 4 * (int)nitems(w); i++) {
		up(&A, i);
		if (i & 1)
			revived(&A);
		k = i / 4;
		ends(&A, (i >> 1) & 1, w[k][0], w[k][1], w[k][2], w[k][3], w[k][4]);
	}
}

/* Data over the host before each of five revivals, the last of them its last. */
static void
s_over_host(void)
{
	int d, i;

	for (d = 0; d < 4; d++) {
		up(&A, d);
		for (i = 0; i < 5; i++) {	/* each waits longer than the one before it */
			talk(&A, 0, 3, 1400, 1);
			giveback(&A, d & 1);
			back_right(&A, 1 + (d >> 1));
		}
		closes(&A, d & 1, 0);
	}
}

/* Taken out while it is ending: pf is left with it as it was, and it ends. */
static void
s_ending(void)
{
	int d, k, i;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 2; k++) {
			up(&A, d * 2 + k);
			if (k)
				revived(&A);
			say(&A, d, FIN | ACK, 300);
			run(3);
			if ((i = drv_find(&A.tup[0])) >= 0)
				drv_takeout(i, 0);
			check(pf_loose(&A), "pf was given numbers for a connection that is ending");
			talk(&A, d ^ 1, 20, 1400, 1);
			say(&A, d ^ 1, FIN | ACK, 0);
			run(3);
			say(&A, d, ACK, 0);
			check(pf_stands(A.pf) == 0, "it stands after both FINs");
		}
}

/* Many at once: more than the task keeps numbers for in a pass, a stranger's reset to each and then its end. */
static void
s_many(void)
{
	static struct conn m[24];
	struct frame *f[24];
	int i;

	for (i = 0; i < 24; i++) {
		up(&m[i], i);
		if (i % 3 != 0)
			revived(&m[i]);
	}
	for (i = 0; i < 24; i++)
		f[i] = stray(&m[i], i & 1, i % 4 == 0 ? FIN | ACK : RST, FAR + (uint32_t)i * 0x9000000u);
	run(3);
	for (i = 0; i < 24; i++)
		check(f[i]->how == REFUSED && pf_stands(m[i].pf) == 2, "a stranger's frame to number %d %s", i,
			said[f[i]->how]);
	for (i = 0; i < 24; i++)
		say(&m[i], i & 1, i % 5 == 0 ? RST | ACK : FIN | ACK, i % 5 == 0 ? 0 : 200);
	run(3);
	for (i = 0; i < 24; i++)
		if (i % 5 != 0)
			say(&m[i], (i & 1) ^ 1, FIN | ACK, 0);
	run(3);
	for (i = 0; i < 24; i++) {
		if (i % 5 != 0)
			say(&m[i], i & 1, ACK, 0);
		check(pf_stands(m[i].pf) == 0, "number %d stands", i);
	}
}

/* ---------------------------------------------------------------- a stranger's reset or FIN */

static void
s_blind_far(void)
{
	static const int fl[] = { RST, RST | ACK, FIN | ACK, FIN };
	const uint32_t off[] = { FAR, -FAR, 0x80000000u, 0x7fffff00, NEAR, -NEAR };
	int d, i, k;
	long n;

	up(&A, 0);
	revived(&A);
	for (k = 0; k < (int)nitems(fl); k++)
		for (d = 0; d < 2; d++)
			for (i = 0; i < (int)nitems(off) && failures == 0; i++) {
				if ((fl[k] & RST) == 0 && off[i] == NEAR)
					continue;	/* inside the room pf is given with the numbers */
				refused(&A, d, fl[k], off[i]);
				refused(&A, i & 1, RST, FAR);	/* given back by the first, and another */
				run(700);
				goes_on(&A);
			}
	n = COUNT(closing_refused);
	check(n > 0 && n == COUNT(closing_checked), "the driver counts %ld refused of %ld", n, COUNT(closing_checked));
	closes(&A, 0, 0);
	check(COUNT(closing_refused) == n, "and %ld with an ordinary close behind them", COUNT(closing_refused));
}

/* Just inside: a reset not at the very number is refused, and a FIN taken as pf by itself takes one. */
static void
s_blind_near(void)
{
	struct frame *f;

	up(&A, 0);
	revived(&A);
	refused(&A, 0, RST, 1000);
	refused(&A, 1, RST, -1000u);
	refused(&A, 0, RST | ACK, 40);
	goes_on(&A);
	up(&A, 1);
	revived(&A);
	f = forge(&A, 0, FIN | ACK, 1000, FAR, 0);	/* what it acknowledges was never sent */
	run(3);
	check(f->how == REFUSED && !f->ref, "a FIN just inside, its acknowledgement not, %s", said[f->how]);
	f = stray(&A, 0, FIN | ACK, 1000);
	run(3);
	check(f->how == BY_PF && f->ref, "a FIN just inside %s, and pf by itself %s it", said[f->how],
		f->ref ? "takes" : "refuses");
}

/* A stranger's SYN right behind data that went over the host, not acknowledged yet; then resets, theirs and its. */
static void
s_blind_syn(void)
{
	int d, k;

	seen_to_follow();
	for (d = 0; d < 2; d++)
		for (k = 0; k < 3 && failures == 0; k++) {
			up(&A, d * 3 + k);
			revived(&A);
			giveback(&A, d ^ 1);
			say(&A, d, ACK, 1400);
			say(&A, d, ACK, 1400);
			refused(&A, d, SYN, FAR);
			if (k == 1)
				taken_out(&A, 0);
			if (k == 2)
				say(&A, d, ACK, 0);
			refused(&A, d, RST, FAR);
			resets(&A, d);
		}
}

/* Idle past its microflows' life, a stranger's reset, idle past what pf keeps a reset one for, and its own data. */
static void
s_idle(void)
{
	int k;

	seen_to_follow();
	for (k = 0; k < 2; k++) {
		up(&A, k);
		if (k == 1)
			revived(&A);
		run(100000);
		refused(&A, 0, RST, FAR);
		run(100000);
		goes_on(&A);
		refused(&A, 1, RST | ACK, -FAR);
		run(12000);
		goes_on(&A);
		refused(&A, 1, RST, FAR);
		closes(&A, 1, 0);
	}
}

/* Ten a millisecond for five seconds: none taken, none waited for, and the connection goes on. */
static void
s_flood(void)
{
	static const int fl[] = { RST, FIN | ACK, RST | ACK, SYN };
	struct frame *f[10];
	int64_t t0;
	int i, k, ms;

	seen_to_follow();
	for (k = 0; k < 2; k++) {
		up(&A, k);
		if (k)
			revived(&A);
		for (ms = 0; ms < 5000 && failures == 0; ms++) {
			for (i = 0; i < 10; i++)
				f[i] = stray(&A, i & 1, fl[(ms + i) & 3], FAR + (uint32_t)(ms * 10 + i) * 40000u);
			if (ms % 5 == 0)
				say(&A, (ms / 5) & 1, ACK, 1400);
			run(1);
			for (i = 0; i < 10; i++)
				check(f[i]->how == REFUSED, "a stranger's frame %d of millisecond %d %s", i, ms,
					said[f[i]->how]);
			check(pf_stands(A.pf) == 2, "the connection ended in millisecond %d", ms);
		}
		for (t0 = now_ms; now_ms - t0 < 5000 && (drv_find(&A.tup[0]) < 0 ||
			fpc[drv_find(&A.tup[0])].state != FP_VALID); )
			goes_on(&A);
		check(now_ms - t0 < 5000, "it was not in hardware again five seconds later");
		closes(&A, k, 0);
	}
}

/* ---------------------------------------------------------------- a stranger's data before it */

/* A segment of theirs taken in hardware, and the connection's own end after it, at once or after a while. */
static void
s_forged(void)
{
	int d, k, i, n;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 7 && failures == 0; k++) {
			up(&A, d * 7 + k);
			revived(&A);
			forge(&A, d, ACK, AHEAD, 0, 1400);
			if (k & 1)
				goes_on(&A);
			if (k & 2) {		/* with some of its data not acknowledged yet */
				say(&A, d, ACK, 1400);
				say(&A, d, ACK, 1400);
			}
			for (i = 0; k > 3 && i < 12; i++) {	/* taken out and made again on the way */
				for (n = 0; k == 5 && n < 13; n++)
					say(&A, i & 1, ACK, 0);
				goes_on(&A);
				run(1000);
			}
			if (k < 4)
				resets(&A, d);
			else
				closes(&A, d, 0);
		}
}

/* That segment, and their own frame after it: at its end and anywhere, before the connection's data and after it. */
static void
s_forged_blind(void)
{
	const uint32_t at[] = { AHEAD + 1400, AHEAD + FAR, 0x90000000u, 2 * FAR };
	int d, k;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 9 && failures == 0; k++) {
			if (k == 8 && scl > 8)	/* the room pf is given would reach their frame */
				continue;
			up(&A, d * 9 + k);
			revived(&A);
			if (k == 3)
				forge(&A, d, ACK, -0x1000u, FAR, 0);	/* only what it acknowledges is wrong */
			else
				forge(&A, d, ACK, AHEAD, 0, 1400);
			if (k == 8)		/* its data has overtaken theirs: the window they opened stays */
				talk(&A, d, 0x4000000 / (int)BIG, BIG, 0);
			if (k < 4)
				refused(&A, d, RST, at[k]);
			else
				refused(&A, d ^ ((k >> 1) & 1), FIN, k & 1 ? -FAR : FAR);
			goes_on(&A);
			closes(&A, d, 0);
		}
}

/* Their segment crosses the host, the connection given back: then its revival, its take-out, its end. */
static void
s_forged_host(void)
{
	const uint32_t far[] = { scl > 9 ? 0x9000000 : 0x1000000, AHEAD, 2 * AHEAD, 0x30000000, 0x70000000, -AHEAD };
	struct frame *f;
	int d, i, k;

	for (i = 0; i < (int)nitems(far); i++)
		for (d = 0; d < 2; d++)
			for (k = 0; k < 6 && failures == 0; k++) {
				up(&A, (i * 2 + d) * 6 + k);
				revived(&A);
				giveback(&A, k & 1);
				say(&A, d, ACK, 1400);
				say(&A, d ^ 1, ACK, 1400);
				f = forge(&A, d, ACK, far[i], 0, 1400);
				check(f->how == BY_PF, "the forged segment %s", said[f->how]);
				if (k == 2) {		/* revived a little later: nothing of it is left then */
					stalled = 1;
					run(8);
					stalled = 0;
					back(&A, 0);
					refused(&A, d, RST, 1000);
				} else if (k == 3)
					back(&A, 3);
				if (k & 4)
					drv_takeout(drv_find(&A.tup[0]), 0);
				goes_on(&A);
				closes(&A, d ^ (k & 1), 0);
			}
}

/*
 * Their reset, which gives the connection back, their data, which crosses the host then, and their reset at its
 * end: with nothing of the connection's own over the host since, with a little, with more than pf's room.
 */
static void
s_forged_between(void)
{
	static const uint32_t far[] = { 0x1000000, 0x3000000, 0x18000000, 0x30000000, 0x70000000, 0x90000000,
		0xe8000000, 0xff000000 };
	struct frame *f;
	int d, i, k, n, w;

	seen_to_follow();
	for (n = 0; n < 5 * 8 * 4 && failures == 0; n++) {
		k = n & 1;
		d = (n >> 1) & 1;
		i = (n >> 2) & 7;
		w = n >> 5;
		if (scl > 9 && (far[i] < 0x18000000 || far[i] >= 0xe8000000))
			continue;
		up(&A, n);
		revived(&A);
		refused(&A, d, RST, FAR);
		if (w == 1 || w == 3)
			talk(&A, d, 6, 1400, 0);
		if (w == 2)
			talk(&A, d ^ 1, 6, 1400, 0);
		if (w == 4)
			talk(&A, d, 5000, 1400, 0);
		if (w == 3)
			taken_out(&A, 0);
		f = forge(&A, d, ACK, far[i], scl > 9 ? 0x40000000 : far[(i * 3 + 5) % nitems(far)], 1400);
		check(f->how == (w == 3 ? REFUSED : BY_PF), "the forged segment %s", said[f->how]);
		refused(&A, d, RST, far[i] + 1400);
		forge(&A, d, ACK, far[i], 0, 1400);
		refused(&A, d, FIN | ACK, far[i] + 1400);
		refused(&A, d, RST, 2 * FAR);
		if (k) {
			goes_on(&A);
			run(1500);
			goes_on(&A);
			refused(&A, d, RST, 2 * FAR);
		}
		closes(&A, d, 0);
	}
}

/* Its window has grown in hardware when their segment comes: taken out, it may still fill it. */
static void
s_grown(void)
{

	if (scl > 9)			/* theirs would be inside it */
		return;
	up(&A, 0);
	revived(&A);
	A.e[1].win = 65535;
	talk(&A, 1, 4, 1400, 1);
	forge(&A, 0, ACK, AHEAD, 0, 1400);
	taken_out(&A, 1);
	while (may(&A, 0) >= BIG)
		say(&A, 0, ACK, BIG);
	goes_on(&A);
	closes(&A, 0, 0);
}

/* It has grown over the host, where nobody notes that: what it lets through in hardware then is its own data. */
static void
s_wider(void)
{
	int d;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		giveback(&A, 0);
		A.e[d ^ 1].win += scl ? (3 << 20) >> scl : 1000;
		stalled = 1;
		talk(&A, d ^ 1, 4, 1400, 1);
		stalled = 0;
		back(&A, 1 << d);
		while (may(&A, d) >= 1400)
			say(&A, d, ACK, MIN(may(&A, d), BIG));
		run(1500);
		resets(&A, d);
	}
}

/* ---------------------------------------------------------------- what crossed the host, and when */

/* The making of connections turned off: given back it lives with the host, and ends there as any other. */
static void
s_auto_off(void)
{
	int d, k;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 4 && failures == 0; k++) {
			up(&A, d * 4 + k);
			if (k & 1)
				revived(&A);
			drv->AUTO = 0;
			giveback(&A, 0);
			talk(&A, d, 5000, 1400, 0);
			talk(&A, d ^ 1, k & 2 ? 10 : 5000, 1400, 0);
			if (k & 2)
				run(5000);
			refused(&A, d, RST, FAR);
			talk(&A, d, 5000, 1400, 0);
			if (k & 2)
				run(5000);
			closes(&A, d, 0);
			drv->AUTO = 1;
			run(1000);
		}
}

/* A window's worth of it over the host with nothing acknowledged: a reset within it is not at its end. */
static void
s_burst(void)
{

	up(&A, 0);
	revived(&A);
	run(5000);			/* long after anything of the other end's crossed there */
	goes_on(&A);
	run(1500);
	giveback(&A, 0);
	while (may(&A, 0) > (A.e[1].win << scl) / 2 && may(&A, 0) >= 1400)
		say(&A, 0, ACK, MIN(may(&A, 0), BIG));
	refused(&A, 0, RST, 1000);
	say(&A, 1, ACK, 0);
	goes_on(&A);
	closes(&A, 0, 0);
}

/* One direction's microflow is gone: its acknowledgements cross the host, the other's data does not. */
static void
s_one_way(void)
{
	int d, k;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 2 && failures == 0; k++) {
			up(&A, d * 2 + k);
			revived(&A);
			stalled = 1;		/* and it has no other yet */
			fpm[fp_microflow(&A.tup[d ^ 1])].used = 0;
			talk(&A, d, 0x4000000 / (int)BIG, BIG, 0);
			say(&A, d, ACK, 1400);
			stalled = 0;
			first = 1;
			if (k)
				taken_out(&A, 1);
			else
				refused(&A, d, RST, 1000);
			first = 0;
			talk(&A, d, 20, 1400, 0);
			goes_on(&A);
			closes(&A, d, 0);
		}
}

/* More than pf's room of it over the host, and then other connections' frames in the place its were kept in. */
static void
s_crowded(void)
{
	int d, i;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		for (i = 0; i < 6; i++) {	/* each revival waits longer than the last */
			talk(&A, 0, 3, 1400, 1);
			giveback(&A, 0);
			if (i < 5)
				back(&A, 3);
		}
		talk(&A, d, 5000, 1400, 0);
		run(300);
		drv_crowd_out(&A, 0);
		drv_crowd_out(&A, 1);
		check(fpc[drv_find(&A.tup[0])].state == FP_GIVEN, "it was revived too soon for the test");
		refused(&A, d, RST, FAR);
		say(&A, d, ACK, 1400);		/* in the place of one whose numbers are a little ahead of its */
		refused(&A, d, RST, FAR);
		closes(&A, d, 0);
	}
}

/*
 * Its last frame over the host, then nearly four gigabytes in hardware: in three seconds; and in forty, to just
 * short of where that frame stood.
 */
static void
s_long(void)
{
	int d, k, i;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 2 && failures == 0; k++) {
			up(&A, d * 2 + k);
			revived(&A);
			if (k) {		/* past the five seconds its microflows live after a give-back */
				run(4500);
				goes_on(&A);
			}
			late_say(&A, d, 1400);
			late_say(&A, d ^ 1, 0);
			late_say(&A, d, 0);
			for (i = 0; i < 40; i++) {
				talk(&A, d, (int)((0u - (k ? 1500000u : 100000000u)) / BIG / 40), BIG, 0);
				run(k ? 1000 : 75);
			}
			if (k) {
				refused(&A, 0, RST, FAR);
				back(&A, 3);
				goes_on(&A);
				giveback(&A, 0);
				say(&A, d, ACK, 1400);
				refused(&A, d, RST, FAR);
			}
			closes(&A, d, 0);
		}
}

/* Its last data over the host right behind a revival, not acknowledged yet; the other end's in hardware since. */
static void
s_quiet(void)
{
	struct seg s;
	int d;

	seen_to_follow();
	for (d = 0; d < 2; d++) {
		up(&A, d);
		giveback(&A, 0);
		back(&A, 3);
		late_say(&A, d, 1400);
		s = (struct seg){ A.e[d ^ 1].nxt, A.e[d ^ 1].has - 1400, 0, A.e[d ^ 1].win, ACK };
		run(1500);
		wire(&A, d ^ 1, s, 1);
		run(1000);
		taken_out(&A, 1);
		refused(&A, d, RST, 1000);
		goes_on(&A);
	}
}

/* The last of each end's frames at the host, and half a gigabyte of the first one's in hardware in that second. */
static void
s_behind(void)
{
	int d;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		late_say(&A, d, 1400);
		run(5);
		late_say(&A, d ^ 1, 0);
		talk(&A, d, 600000000 / (int)BIG, BIG, 0);
		taken_out(&A, 1);
		goes_on(&A);
	}
}

/* Its last data over the host right behind a revival, and then only the other end's window, as it reads that. */
static void
s_reader(void)
{
	int d, i, k;

	seen_to_follow();
	for (d = 0; d < 2; d++)
		for (k = 0; k < 4 && failures == 0; k++) {
			up(&A, d * 4 + k);
			giveback(&A, 0);
			back(&A, 3);
			for (i = 0; i < 40 && may(&A, d) >= 1400; i++)
				late_say(&A, d, MIN(may(&A, d), BIG));
			for (i = 0; i < 48; i++) {
				A.e[d ^ 1].win++;
				say(&A, d ^ 1, ACK, 0);
				run(100);
			}
			if (k < 2) {
				closes(&A, d ^ k, 0);
				continue;
			}
			if (k == 2)
				taken_out(&A, 1);
			else
				giveback(&A, d ^ 1);
			talk(&A, d ^ 1, 6, 1400, 1);
			goes_on(&A);
			closes(&A, d, 0);
		}
}

/* The coprocessor's table of microflows full: no frame names one. The close passes, judged by nothing old. */
static void
s_unnamed(void)
{
	int d;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		giveback(&A, 0);
		fp_full = 1;
		run(6000);
		talk(&A, d, 4000, 1400, 0);		/* and more than pf's room of it over the host */
		talk(&A, d ^ 1, 100, 1400, 0);
		closes(&A, d, 0);
		fp_full = 0;
		run(1000);
	}
}

/* More than half a gigabyte so, then a frame of it named: which number is ahead is not known. */
static void
s_far_note(void)
{
	int d, i, k;

	for (k = 0; k < 4; k++)
		for (d = 0; d < 2; d++) {
			up(&A, k * 2 + d);
			revived(&A);
			giveback(&A, 0);
			fp_full = 1;
			run(6000);
			talk(&A, d, (int)(600000000 / BIG) << (k & 1), BIG, 0);
			fp_full = 0;
			say(&A, d, ACK, 1400);
			say(&A, d ^ 1, ACK, 1400);
			if (k == 0) {		/* before it is taken out with that doubt, and pf judges nothing */
				first = 1;
				refused(&A, d, RST, 2 * FAR);
				first = 0;
			} else if (k == 3) {	/* and its own end then */
				first = 1;
				closes(&A, d, 1);
				first = 0;
				continue;
			} else if (k == 2)
				drv_takeout(drv_find(&A.tup[0]), 0);
			else {		/* more than the fast path goes along with: with those it is not revived */
				run(1300);
				goes_on(&A);
				giveback(&A, 0);
				back(&A, 3);
				for (i = 0; i < 12; i++) {
					goes_on(&A);
					run(1000);
				}
			}
			closes(&A, d, !k);
		}
}

/* ---------------------------------------------------------------- taken out, made again, a port used again */

/* Time after time: how far ahead pf lets a frame be does not grow with it. */
static void
s_rounds(void)
{
	int d, i;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		for (i = 0; i < 20 && failures == 0; i++) {
			taken_out(&A, 1);
			talk(&A, 0, 2, 100, 1);
			talk(&A, 1, 2, 100, 1);
			run(1300);
			check(drv_find(&A.tup[0]) >= 0, "it was not made again in round %d", i);
		}
		refused(&A, d, FIN, FAR);
		goes_on(&A);
		closes(&A, d, 0);
	}
}

static struct frame *gap_rst(struct conn *c) { return (stray(c, 0, RST, FAR)); }
static struct frame *gap_data(struct conn *c) { return (say(c, 1, ACK, 1400)); }

/*
 * The moment the entry has gone and pf has not its numbers yet: neither a stranger nor its own data slips. In the
 * second half the closing task comes to their frame right then.
 */
static void
s_gap(void)
{
	int i, k;

	for (k = 0; k < 8; k++) {
		up(&A, k);
		if (k != 4 && k != 5)
			revived(&A);
		gap_c = &A;
		gap_n = slept = 0;
		gap_left = 2;
		gap_send = k < 4 && (k & 1) ? gap_data : gap_rst;
		gap_early = k < 4 && k >> 1 && QUEUED;
		gap_task = k >= 4;
		drv_takeout(drv_find(&A.tup[0]), k < 4 || (k & 1));
		check(gap_n == 2 && slept == (k >= 4), "the closing task %s for the numbers", slept ? "waited" :
			"did not wait");
		while (asleep)
			closing_beside();
		gap_early = gap_task = 0;
		run(3);
		for (i = 0; i < gap_n; i++)
			check(gap_send == gap_data || gap_f[i]->how == REFUSED, "a stranger's reset in the gap %s",
				said[gap_f[i]->how]);
		check(pf_stands(A.pf) == 2, "a frame in the gap ended the connection");
		goes_on(&A);
		closes(&A, k & 1, 0);
	}
}

/* Another thread takes it out while pf has a frame of it, or once its numbers have been read for one. */
static void
s_cut(void)
{
	int k;

	for (k = 0; k < 2; k++) {
		up(&A, k);
		if (k)
			revived(&A);
		cut_c = &A;
		refused(&A, 0, RST, FAR);
		check(cut_c == NULL && drv_find(&A.tup[0]) < 0, "it was not taken out");
		refused(&A, 1, RST, FAR);
		refused(&A, 0, FIN | ACK, FAR);
		goes_on(&A);
		closes(&A, k, 0);
	}
	cut_early = 1;		/* and a stranger's segment had moved those numbers */
	for (k = 0; k < 2; k++) {
		up(&A, 2 + k);
		revived(&A);
		forge(&A, k, ACK, AHEAD, 0, 1400);
		cut_c = &A;
		closes(&A, k, 0);
		check(cut_c == NULL, "it was not taken out");
	}
	cut_early = 0;
}

/* Another connection's numbers on their way to pf: no other's end waits for that. */
static void
s_others(void)
{
	int d;

	up(&C, 9);
	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		closes(&A, 0, 0);
		again(&A, 977 + (uint32_t)d * 5000);
		talk(&A, 0, 2, 100, 0);
		drv_elsewhere(C.tup);
		closes(&A, d, 0);
		drv_elsewhere(NULL);
	}
	fp_follows = 0;		/* a revived one whose numbers are not used */
	up(&A, 5);
	revived(&A);
	drv_elsewhere(C.tup);
	closes(&A, 0, 0);
	drv_elsewhere(NULL);
}

/* A frame waits while its connection is taken out and made again: by the new entry's numbers. */
static void
s_remade(void)
{
	struct frame *f;
	int d, i;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		closed_up = 1;
		f = stray(&A, d, RST, FAR);
		check(f->how == WAITS, "the stranger's reset was not held");
		drv_takeout(drv_find(&A.tup[0]), 1);
		for (i = 0; i < 40 && drv_find(&A.tup[0]) < 0; i++) {
			talk(&A, i & 1, 4, 1400, 1);
			run(100);
		}
		check(drv_find(&A.tup[0]) >= 0 && pf_loose(&A), "it was not made again");
		say(&A, d, FIN | ACK, 0);
		closed_up = 0;
		run(3);
		check(f->how == REFUSED, "the stranger's reset %s", said[f->how]);
		say(&A, d ^ 1, FIN | ACK, 0);
		run(2);
		say(&A, d, ACK, 0);
		check(pf_stands(A.pf) == 0, "it stands after both FINs");
	}
}

/*
 * A port used again while a frame of the connection before it still waits, and with it so many of others' that
 * no SYN is let wait: the frame comes to pf after it, and is not the new connection's.
 */
static void
s_wait_reuse(void)
{
	struct frame *f;
	int d, i;

	up(&C, 9);
	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		closes(&A, d, 0);
		stalled = 1;
		for (i = 0; i < 130; i++)
			stray(&C, i & 1, RST, FAR + (uint32_t)i);
		f = say(&A, d, RST | ACK, 0);
		check(f->how == WAITS, "the last connection's reset was not held");
		f->own = 0;		/* whatever becomes of it now */
		again(&A, 977 + (uint32_t)d * 5000);
		talk(&A, 0, 2, 100, 0);
		say(&A, 1, FIN | ACK, 300);
		stalled = 0;
		run(3);
		check(f->how == REFUSED, "the last connection's reset %s", said[f->how]);
		say(&A, 0, FIN | ACK, 0);
		run(3);
		say(&A, 1, ACK, 0);
		check(pf_stands(A.pf) == 0, "the next connection did not end");
	}
}

/*
 * A client resets a connection and opens the next from the same port in one breath, and the reset waits for the
 * fast path's numbers: pf has it before the SYN all the same. The connection in hardware, put back with its
 * numbers, given back, and idle for so long that its microflows have gone.
 */
static void
s_reset_reuse(void)
{
	static const uint32_t from[] = { 977, 0x8000000, 0x18000000, 0x50000000, 0x90000000, 0xe0000000, 0xf8000000 };
	struct frame *f;
	long n;
	int i, k;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (k = 0; k < 8 && failures == 0; k++) {
			up(&A, i * 8 + k);
			if (k % 4 == 1 || k % 4 == 2)
				revived(&A);
			if (k % 4 == 2)
				giveback(&A, 0);
			else if (k % 4 == 3)
				run(70000);
			first = i & 1;
			early = k > 3;
			n = COUNT(closing_syn);
			f = say(&A, 0, k & 1 ? RST : RST | ACK, 0);
			check(f->how == WAITS, "the reset was not held");
			again(&A, from[i]);
			check(f->how == BY_PF, "the reset %s", said[f->how]);
			check(COUNT(closing_syn) == n + 1, "%ld SYNs waited behind it", COUNT(closing_syn) - n);
			talk(&A, 0, 2, 100, 0);
			talk(&A, 1, 2, 1400, i & 1);
			run(k & 2 ? 2000 : 5);
			goes_on(&A);
			closes(&A, k & 1, 0);
			first = early = 0;
		}
}

/*
 * And the fast path takes its time with the numbers: the driver's pass has read the reset, and the SYN that comes
 * some milliseconds behind it, while both of them wait.
 */
static void
s_held_on(void)
{
	static const uint32_t from[] = { 977, 0x18000000, 0x90000000, 0xf8000000 };
	struct frame *f;
	int i, k;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (k = 0; k < 16 && failures == 0; k++) {
			up(&A, i * 16 + k);
			if (k & 1)
				revived(&A);
			if (k & 2)
				run(70000);
			closed_for = 25;
			f = say(&A, 0, RST | ACK, 0);
			run(k & 4 ? 12 : 2);
			check(f->how == WAITS, "the reset was not held on");
			again(&A, from[i]);
			check(f->how == BY_PF, "the reset %s", said[f->how]);
			late = 0;	/* these two were to wait */
			talk(&A, 0, 2, 100, 0);
			talk(&A, 1, 2, 1400, i & 1);
			run(k & 8 ? 1500 : 5);
			goes_on(&A);
			closes(&A, k & 1, 0);
		}
}

/*
 * A reset meets the other end's data on its way, and pf has the reset before the driver's pass has read either:
 * the pass may come to the data first. The connection is over, and is not put back for it; not where the fast path
 * had given it back by its own rule just before that, either.
 */
static void
s_crossed(void)
{
	int i, k;

	seen_to_follow();
	for (k = 0; k < 48 && failures == 0; k++) {
		up(&A, k);
		if (k & 1)
			revived(&A);
		first = 1;
		if (k & 8)
			giveback(&A, k >> 1 & 1);
		say(&A, k >> 1 & 1, RST | ACK, 0);
		say(&A, ~k >> 1 & 1, ACK, 1400);
		run(1);
		check(pf_stands(A.pf) == 0, "it stands after its reset");
		run(k & 4 ? 8 : 0);
		i = drv_find(&A.tup[0]);
		check(i < 0 || fpc[i].state != FP_VALID, "it was put back though it is over");
		again(&A, 977 + (uint32_t)k * 0x5000000);
		talk(&A, 0, 2, 100, 0);
		talk(&A, 1, 2, 1400, k >> 2 & 1);
		run(k & 16 ? 1500 : 5);
		goes_on(&A);
		closes(&A, k & 1, 0);
		first = 0;
	}
}

/* And while the table still holds the connection before it: at once, and once its microflows have gone. */
static void
s_reuse(void)
{
	int d;

	for (d = 0; d < 2; d++) {
		up(&A, d);
		revived(&A);
		closes(&A, 0, 0);
		again(&A, 977 + (uint32_t)d * 5000);
		talk(&A, 0, 2, 100, 0);
		if (d == 0)
			closes(&A, 0, 0);
		else
			resets(&A, 1);
		run(9000);
		again(&A, 0x50000000 + (uint32_t)d * 5000);
		goes_on(&A);
		run(2000);
		goes_on(&A);
		ends(&A, d, 200, 0, 8, 0, 0);
		run(5000);
	}
}

/*
 * And the driver's pass comes to the SYN before pf does: what pf holds on the four numbers is the last connection,
 * both its ends closed. Nothing of that one is put back for the new one, wherever its numbers start.
 */
static void
s_reuse_early(void)
{
	static const uint32_t from[] = { 977, 0x8000000, 0x18000000, 0x50000000, 0x90000000, 0xe0000000, 0xf8000000 };
	int d, i, k;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (d = 0; d < 2; d++)
			for (k = 0; k < 6 && failures == 0; k++) {
				up(&A, (i * 2 + d) * 6 + k);
				if (k & 1)
					revived(&A);
				if (k < 4)
					closes(&A, d, 0);
				else
					resets(&A, d);
				run(k & 2 ? 3000 : 20);
				early = counted = 1;
				again(&A, from[i]);
				counted = 0;
				talk(&A, 0, 2, 100, 0);
				talk(&A, 1, 2, 1400, k & 2);
				if (i & 1)
					goes_on(&A);
				closes(&A, d ^ (k & 1), 0);
				early = 0;
			}
}

/* Until the clock stands so many milliseconds past a second: the driver's looks come at 250, the counts at 500. */
static void
until(int ms)
{

	do
		run(1);
	while (now_ms % 1000 != ms);
}

/* Up to the very millisecond the driver has it in hardware: made, or with again_ revived. */
static void
just(struct conn *c, int port, int again_)
{
	int n, t;

	if (again_) {
		up(c, port);
		until(510);		/* what it has counted is told to the driver, and to pf not yet */
		giveback(c, 0);
	} else {
		ends_of(c, port);
		begin(c);
		talk(c, 0, 4, 100, 1);
		talk(c, 1, 4, 1000, 1);
	}
	for (t = 0; t < 3000 && ((n = drv_find(&c->tup[0])) < 0 || fpc[n].state != FP_VALID); t++) {
		say(c, 0, ACK, 1400);
		say(c, 1, ACK, 1400);
		run(1);
	}
	check(n >= 0 && fpc[n].state == FP_VALID, "it was not put into hardware in %d ms", t);
}

/*
 * The clocks leave some milliseconds open in which pf's state cannot be told to be younger than the entry. A
 * connection reset right as it was put into hardware, and the next on its port in that time: what pf has of it is
 * its own, whoever takes the last one's entry out, and no end of it is judged by that.
 */
static void
s_soon(void)
{
	static const uint32_t from[] = { 977, 0x18000000, 0x90000000, 0xf8000000 };
	int i, k, how, n;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (k = 0; k < 28 && failures == 0; k++) {
			how = k / 4;
			just(&A, i * 28 + k, k & 1);
			talk(&A, 1, 2, 1400, 0);
			first = k >> 1 & 1;
			drv->AUTO = how != 3;
			say(&A, k >> 1 & 1, RST | ACK, 0);
			run(1);
			check(pf_stands(A.pf) == 0, "it stands after its reset");
			early = how == 1;
			again(&A, from[i]);
			early = 0;
			if (how > 3 && how < 6 && (n = drv_find(&A.tup[0])) >= 0)
				drv_takeout(n, how == 4);
			if (how == 6) {
				resets(&A, i & 1);
				first = 0;
				continue;
			}
			talk(&A, 0, 2, 100, 0);
			talk(&A, 1, 2, 1400, i & 1);
			run(how == 2 ? 1 : 1500);
			if (how == 3) {
				check(drv_find(&A.tup[0]) < 0, "the last connection's entry is kept by the next");
				drv->AUTO = 1;
				run(1000);
			}
			goes_on(&A);
			if (k & 2)
				resets(&A, k & 1);
			else
				closes(&A, k & 1, 0);
			first = 0;
		}
}

/* With the closing check off none but pf sees the end of one: the next one's state is told by its age alone. */
static void
s_unjudged(void)
{
	static const uint32_t from[] = { 977, 0x18000000, 0x90000000, 0xf8000000 };
	int i, k, n;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (k = 0; k < 16 && failures == 0; k++) {
			up(&A, i * 16 + k);
			if (k & 1)
				revived(&A);
			until(k & 2 ? 510 : 900);
			talk(&A, 1, 4, 1400, 0);
			drv->P(closing_check) = 0;
			if (k & 4)
				resets(&A, i & 1);
			else
				closes(&A, i & 1, 0);
			run(10);
			again(&A, from[i]);
			forgot = k > 7;		/* who takes it out does not ask whose the counts are then */
			if (k > 7 && (n = drv_find(&A.tup[0])) >= 0)
				drv_takeout(n, 1);
			talk(&A, 0, 2, 100, 0);
			talk(&A, 1, 2, 1400, i & 1);
			run(1500);
			goes_on(&A);
			forgot = 0;
			drv->P(closing_check) = 1;
			resets(&A, k & 1);
		}
}

/*
 * Nor by a mark where the check came on again since: the pass that takes the last one's entry out right after the
 * next one's SYN gives that one no numbers, and where the entry stays, the next one's own end is not judged by it.
 */
static void
s_by_age(void)
{
	static const uint32_t from[] = { 977, 0x18000000, 0x90000000, 0xf8000000 };
	int i, k;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (k = 0; k < 16 && failures == 0; k++) {
			up(&A, i * 16 + k);
			if (k & 1)
				revived(&A);
			until(300);
			talk(&A, 1, 4, 1400, 0);
			forgot = 1;		/* whose the counts are is not asked by the age */
			drv->P(closing_check) = 0;
			drv->AUTO = k >> 1 & 1;
			say(&A, i & 1, RST | ACK, 0);
			run(k & 4 ? 4 : 0);
			again(&A, from[i]);
			drv->P(closing_check) = 1;
			talk(&A, 0, 2, 100, 0);
			talk(&A, 1, 2, 1400, i & 1);
			if (k & 8)
				resets(&A, k & 1);
			else
				closes(&A, k & 1, 0);
			drv->AUTO = 1;
			run(1500);
			forgot = 0;
		}
}

/*
 * One that has been idle for so long that its microflows have gone closes over the host, and its entry stays valid.
 * Neither what closes it nor the next one's frames are attached to that, the driver before pf at the SYN or not.
 */
static void
s_idle_reuse(void)
{
	static const uint32_t from[] = { 977, 0x18000000, 0x90000000, 0xf8000000 };
	int i, k;

	seen_to_follow();
	for (i = 0; i < (int)nitems(from); i++)
		for (k = 0; k < 32 && failures == 0; k++) {
			up(&A, i * 32 + k);
			if (k & 1)
				revived(&A);
			run(70000);
			drv->P(closing_check) = k < 16;
			if (k & 2)
				closes(&A, i & 1, k >> 2 & 1);
			else
				resets(&A, i & 1);
			run(k & 4 ? 3000 : 20);
			early = k >> 3 & 1;
			again(&A, from[i]);
			talk(&A, 0, 2, 100, 0);
			talk(&A, 1, 2, 1400, i & 1);
			run(k & 1 ? 1500 : 5);
			goes_on(&A);
			drv->P(closing_check) = 1;
			closes(&A, k & 1, 0);
			early = 0;
		}
}

/*
 * One taken out soon after it was made waits for its next make. The next connection on its port does not: the
 * driver's next look has it in hardware.
 */
static void
s_no_wait(void)
{
	int k, n = 0;

	seen_to_follow();
	for (k = 0; k < 16 && failures == 0; k++) {
		up(&A, k);
		if (k & 1)
			revived(&A);
		if (k & 2)
			resets(&A, k >> 2 & 1);
		else
			closes(&A, k >> 2 & 1, 0);
		early = k >> 3 & 1;
		run(early ? 20 : 1);
		again(&A, 977 + (uint32_t)k * 5000);
		early = 0;
		do {
			say(&A, n++ & 1, ACK, 100);
			run(1);
		} while (now_ms % 1000 != 260);
		n = drv_find(&A.tup[0]);
		check(n >= 0 && fpc[n].state == FP_VALID, "the next connection on the port waits");
		goes_on(&A);
		closes(&A, 0, 0);
	}
}

/* A frame is with the driver as it makes the connection, and comes to pf after that: its end is counted in. */
static void
s_as_made(void)
{
	int d, k;

	for (d = 0; d < 2; d++)
		for (k = 0; k < 4 && failures == 0; k++) {
			until(300);
			ends_of(&A, d * 4 + k);
			begin(&A);
			talk(&A, 0, 4, 100, 1);
			talk(&A, 1, 4, 1000, 1);
			early = 2;
			say(&A, d, ACK, 1400);
			early = 0;
			if (drv_find(&A.tup[0]) < 0)
				die("it was not made at that frame");
			if (k & 1)
				run(1);
			if (k & 2)
				say(&A, d ^ 1, ACK, 0);
			resets(&A, d);
		}
}

/*
 * An end that has started again takes the same four numbers for a new connection. pf drops its SYN and answers
 * for the other end, with the number it has for the old connection, and what comes back is a reset of that number.
 * It may be the one from before the connection went into hardware, and is refused then. The one after the next SYN
 * has to be right: pf keeps a connection for a day, and no SYN passes until then.
 */
static void
s_restarted(void)
{
	const struct pf_kstate *s;
	uint32_t named;
	int d, k, n;

	seen_to_follow();
	for (d = 0; d < 2; d++)
		for (k = 0; k < 12 && failures == 0; k++) {
			up(&A, d * 12 + k);
			if (k % 6 > 0)
				revived(&A);
			if (k % 6 == 2)
				giveback(&A, d);
			else if (k % 6 == 3)
				run(100000);
			else if (k % 6 == 4)
				taken_out(&A, 1);
			first = k % 6 == 5;
			for (n = 0; pf_stands(A.pf) == 2 && n < 2; n++) {
				stray(&A, d, SYN, FAR);
				s = &pfs[A.pf[d]];
				named = d == 0 ? s->src.seqlo : s->dst.seqlo;
				if (k >= 6)
					run(5);
				forge(&A, d, RST, named - A.e[d].nxt, 0, 0);
				run(1000);
			}
			first = 0;
			check(pf_stands(A.pf) == 0 && pf_stands(A.ref) == 0, "an end that started again is kept out (%d)", k);
			again(&A, 977 + (uint32_t)k * 5000);
			goes_on(&A);
			closes(&A, d, 0);
		}
}

/* The table full: what is not in it lives with the host, pf judging it, and is made as a place comes free. */
static void
s_full(void)
{

	up(&A, 0);
	up(&B, 1);
	ends_of(&C, 2);
	begin(&C);
	talk(&C, 0, 4, 1400, 1);
	run(1500);
	check(drv_find(&C.tup[0]) < 0, "the third was made in a full table");
	revived(&A);
	refused(&C, 0, RST, FAR);
	refused(&A, 0, RST, FAR);
	goes_on(&A);
	closes(&B, 0, 0);
	run(100000);		/* a finished connection keeps its place until its states in pf run out */
	goes_on(&C);
	run(1500);
	check(drv_find(&C.tup[0]) >= 0, "the third was not made when a place came free");
	talk(&C, 0, 4, 1400, 1);
	goes_on(&A);
	revived(&C);
	refused(&C, 1, RST, FAR);
	closes(&C, 1, 0);
	closes(&A, 0, 0);
}

/* The queue of waiting frames full: an ordinary close goes up as it did before there was one. */
static void
s_queue(void)
{
	int i;

	up(&A, 0);
	up(&B, 1);
	revived(&B);
	stalled = 1;
	for (i = 0; i < 300; i++)
		(void)stray(&A, 0, RST, FAR);
	say(&B, 0, FIN | ACK, 0);
	say(&B, 1, FIN | ACK, 0);
	stalled = 0;
	run(3);
	say(&B, 0, ACK, 0);
	check(pf_stands(B.pf) == 0, "the second connection did not end");
}

/* The rules loaded again, with an end of the connection waiting and without: it goes on, and ends as ever. */
static void
s_reload(void)
{
	struct frame *f;
	int d, k;

	forgot = 1;
	for (d = 0; d < 2; d++)
		for (k = 0; k < 4; k++) {
			up(&A, d * 4 + k);
			if (k & 1)
				revived(&A);
			if (k & 2) {
				stalled = 1;
				f = say(&A, d, FIN | ACK, 0);
				check(f->how == WAITS, "the FIN was not held");
				drv_forget();
				stalled = 0;
				run(2);
				say(&A, d ^ 1, FIN | ACK, 0);
				run(2);
				say(&A, d, ACK, 0);
				check(pf_stands(A.pf) == 0, "it stands after both FINs");
				continue;
			}
			drv_forget();
			goes_on(&A);
			run(3000);
			goes_on(&A);
			check(drv_find(&A.tup[0]) >= 0, "it was not made again");
			closes(&A, d, 0);
		}
}

/* ---------------------------------------------------------------- the switch, numbers that stand still, a peer */

/* tcp_revive 0 is as it was: revived with no numbers, and a stranger's reset taken. */
static void
s_off(void)
{
	struct frame *f;

	up(&A, 1);
	revived(&A);
	giveback(&A, 0);
	drv->P(tcp_revive) = 0;
	talk(&A, 0, 20, 1400, 0);	/* one revived with them before has none now either */
	first = 1;
	resets(&A, 0);
	up(&A, 0);
	giveback(&A, 0);
	back(&A, 3);
	check(drv_conn(drv_find(&A.tup[0])).tcp_on == 0, "revived with a window though told not to");
	talk(&A, 1, 20, 1400, 1);
	f = stray(&A, 0, RST, FAR);
	run(3);
	check(f->how == BY_PF, "the stranger's reset %s: the fault this switch brings back is not there", said[f->how]);
}

/* The numbers of a revived one are not used before they are seen to move; its next revival has them all the same. */
static void
s_follows(void)
{
	struct frame *f;

	fp_follows = 0;
	up(&A, 0);
	revived(&A);
	check(COUNT(tcp_follows) == 0, "the driver says it was seen to follow");
	f = stray(&A, 0, RST, FAR);
	run(3);
	check(f->how == BY_PF, "a stranger's reset %s, by numbers that never moved", said[f->how]);
	up(&B, 1);
	revived(&B);
	closes(&B, 0, 0);
	fp_follows = 1;
	up(&A, 2);
	giveback(&A, 0);
	back(&A, 3);
	giveback(&A, 1);		/* before anything of it has moved there */
	back_right(&A, 3);
	talk(&A, 0, 20, 1400, 1);
	refused(&A, 0, RST, FAR);
}

/* With a pfsync peer pf's numbers follow the connection in hardware, made or revived, and it stays loose. */
static void
s_peer(void)
{
	const struct pf_kstate *s;
	uint32_t was;
	int d, k;

	pfsync_up = 1;
	fp_follows = 0;		/* numbers that never move are not given to pf as if they had */
	up(&A, 2);
	giveback(&A, 0);
	back(&A, 3);
	s = &pfs[A.pf[0]];
	was = s->src.seqlo;
	for (d = 0; d < 20; d++) {
		talk(&A, d & 1, 40, 1400, 1);
		run(4000);
	}
	check(s->src.seqlo == was, "pf was given numbers that had not moved: %u for %u", s->src.seqlo, was);
	closes(&A, 0, 0);
	run(100000);
	fp_follows = 1;
	for (k = 0; k < 2; k++) {
		up(&A, k);
		if (k)
			revived(&A);
		s = &pfs[A.pf[0]];
		for (d = 0; d < 20; d++) {
			talk(&A, d & 1, 40, 1400, 1);
			run(6000);
		}
		check(s->src.seqlo == A.e[0].nxt && s->dst.seqlo == A.e[1].nxt, "pf's numbers stand %u and %u behind",
			A.e[0].nxt - s->src.seqlo, A.e[1].nxt - s->dst.seqlo);
		check(pf_loose(&A), "pf follows it by itself");
		refused(&A, 0, RST, FAR);
		goes_on(&A);
		closes(&A, k, 0);
	}
}

/* ---------------------------------------------------------------- and what no scene thought of */

/* From another of the receive's threads while pf holds the numbers of the frame just handed up. */
static struct conn *shut_c[2];
static void
another(struct frame *f)
{
	int d = (int)any(2);

	others = 0;
	if (pf_stands(f->c->pf) == 2 && f->c != shut_c[0] && f->c != shut_c[1] && may(f->c, d) >= 1400)
		say(f->c, d, ACK, any(3) == 0 ? 0 : 1400);
	others = 1;
}

#define	CROWD	14
static struct conn crowd[CROWD];
static struct { int up, shut[2], evil; int64_t again; uint32_t at; } cr[CROWD];
static long tried;

static void
begins(int i)
{
	struct conn *c = &crowd[i];

	ends_of(c, i);
	c->e[0].nxt = c->e[0].una = any(0x7fffffff) * 2;
	c->e[1].nxt = c->e[1].una = any(0x7fffffff) * 2;
	begin(c);
	say(c, 1, ACK, 0);	/* its window, scaled: the handshake's was not */
	memset(&cr[i], 0, sizeof(cr[i]));
	cr[i].up = 1;
	cr[i].evil = (int)any(2);
}

/*
 * Made or made again checked and no segment of both ends through it yet: the fast path takes any segment
 * then, a stranger's too, and what that does to it is not the driver's doing.
 */
static int
fp_let_off(const struct conn *c)
{
	int n = drv_find(&c->tup[0]);

	return (n >= 0 && (le32dec(fpc[n].tcp + 56) & 1) != 0 && (le32dec(fpc[n].tcp + 56) & 6) != 0);
}

/* A stranger's frames, one or a few in a row: never near where the ends are, some at the end of what they sent. */
static void
strangers(int i, int steps)
{
	static const int fin[] = { FIN | ACK, RST, RST | ACK, SYN };
	struct conn *c = &crowd[i];
	uint32_t k = evil ? (scl > 9 ? 0x20000000 : 0x4000000) : scl > 9 ? 0x10000000 : 0x1000000, far, at;
	struct frame *f[4];
	struct seg s;
	int d = evil ? cr[i].evil : (int)any(2), n, m = evil ? 1 + (int)any(4) : 1;

	for (n = 0; n < m; n++) {
		do
			far = k + any(0x7f000000) * 2;
		while (far > 0u - k || far < k);
		if (evil && any(4) == 0)	/* not so far: what the fast path goes along with */
			far = any(2) ? k + far % (0x3e000000 - k) : 0u - k - far % (0x3e000000 - k);
		s = (struct seg){ c->e[d].nxt + far, c->e[d].has, 0, c->e[d].win, ACK };
		if (any(4) != 0)
			s.ack += k + any(0x7f000000) * 2 % (0u - 2 * k);
		if (evil && any(2) == 0 && !fp_let_off(c)) {
			s.len = any(3) == 0 ? 1 : 1400;
			cr[i].at = s.seq + s.len;
		} else {
			at = cr[i].at - c->e[d].nxt;
			if (cr[i].at != 0 && at >= k && at <= 0u - k && any(3) != 0)
				s.seq = cr[i].at;
			s.flags = (uint8_t)fin[any(evil ? 3 : 4)];
			if ((s.flags & ACK) == 0)
				s.ack = 0;
		}
		f[n] = wire(c, d, s, 0);
		if (any(3) == 0)
			run(1);
	}
	run(1 + (int)any(3));
	for (n = 0; n < m; n++) {
		if ((f[n]->s.flags & (FIN | SYN | RST)) == 0)
			continue;
		tried++;
		if (f[n]->how == BY_PF)
			bad("a stranger's frame (flags %02x, %d) was passed at step %d", f[n]->s.flags,
				(int32_t)(f[n]->s.seq - c->e[d].nxt), steps);
	}
}

/* What one end does next, drawn: data, the same acknowledgement again, a segment again, a close, a reset, nothing. */
static void
does(int i, int d)
{
	struct conn *c = &crowd[i];
	struct seg s;
	uint32_t len;
	int n;

	switch (any(40)) {
	default:
		for (n = 1 + (int)any(12); n > 0 && !cr[i].shut[d]; n--) {
			len = any(4) == 0 ? any(1400) : 1400;
			if (may(c, d) < len)
				break;
			say(c, d, ACK, len);
			if (any(2) == 0)
				say(c, d ^ 1, ACK, 0);
		}
		if (any(3) != 0)
			say(c, d ^ 1, ACK, 0);
		break;
	case 0:
	case 1:
	case 2:
		for (n = 0; n < 13; n++)
			say(c, d, ACK, 0);
		break;
	case 3:
		len = 1 + any(1400);
		s = (struct seg){ c->e[d].nxt - len, c->e[d].has, len, c->e[d].win, ACK };
		if (!cr[i].shut[d] && GEQ(s.seq, c->e[d].una - 1400))
			wire(c, d, s, 1);
		break;
	case 7:
		if (cr[i].shut[d] || any(3) != 0)
			break;
		shut_c[1] = c;
		say(c, d, FIN | ACK, may(c, d) >= 1400 && any(2) == 0 ? 1 + any(1400) : 0);
		cr[i].shut[d] = 1;
		if (any(2) == 0)
			run(1);
		if (any(2) == 0 && !cr[i].shut[d ^ 1]) {
			say(c, d ^ 1, FIN | ACK, 0);
			cr[i].shut[d ^ 1] = 1;
			run((int)any(3));
		}
		break;
	case 8:
		if (any(4) != 0 || (evil && may(c, d) == 0))
			break;
		shut_c[1] = c;
		if (evil)	/* a stranger's note may stand where that of its last data did */
			say(c, d, ACK, 1);
		say(c, d, any(2) == 0 ? RST : RST | ACK, 0);
		cr[i].shut[0] = cr[i].shut[1] = 1;
		if (d == 0 && any(2) == 0) {	/* and the next one from the same port, in the same breath */
			again(c, any(0x7fffffff) * 2);
			say(c, 1, ACK, 0);
			cr[i].shut[0] = cr[i].shut[1] = 0;
			cr[i].at = 0;
			shut_c[1] = NULL;
		} else
			run(3);
		break;
	case 9:
		run(any(8) == 0 ? 7000 : any(40) == 0 ? 70000 : 300 + (int)any(1500));
		break;
	}
}

static void
s_random(void)
{
	static const int rest[] = { 0, 0, 0, 1, 1, 2, 5, 20, 100 };
	struct conn *c;
	int i, k, steps;

	seen_to_follow();
	luck = (uint32_t)isn ^ 0x5a5a5a5a;
	for (i = 0; i < CROWD; i++)
		begins(i);
	run(1300);
	for (steps = 0; steps < 20000 && failures == 0; steps++) {
		i = (int)any(CROWD);
		c = &crowd[i];
		first = (int)any(2);
		fp_lowest = (int)any(2);
		others = any(4) == 0;
		early = (int)any(2);
		shut_c[0] = shut_c[1] = NULL;
		if (!cr[i].up) {
			if (now_ms >= cr[i].again && pf_over(c->pf) && pf_over(c->ref))
				begins(i);
			continue;
		}
		if (cr[i].shut[0] || cr[i].shut[1])
			shut_c[0] = c;		/* its ends no longer send as they like */
		else if (any(10) == 0)
			strangers(i, steps);
		does(i, (int)any(2));
		if (cr[i].shut[0] && cr[i].shut[1]) {
			run((int)any(3) + (first ? 3 : 6));
			if (pf_stands(c->pf) != 0) {
				say(c, 0, ACK, 0);
				say(c, 1, ACK, 0);
				run(3);
			}
			check(pf_stands(c->pf) == 0 && pf_stands(c->ref) == 0, "number %d stands after its end at step %d",
				i, steps);
			cr[i].up = 0;
			cr[i].again = now_ms + (any(3) == 0 ? 0 : any(4000));
		}
		k = rest[any(nitems(rest))];
		stalled = any(12) == 0;
		run(stalled ? MIN(k, 3) : k);
		stalled = 0;
	}
	others = early = 0;
	run(20);
	check(tried > 500 && COUNT(tcp_given) > 100, "%ld strange frames, %ld take-outs: too few", tried,
		COUNT(tcp_given));
}

static void
s_attack(void)
{

	evil = 1;
	s_random();
}

#define	SCENE(n)	{ #n, s_##n, 64 }
static const struct { const char *name; void (*play)(void); int places; } scenes[] = {
	SCENE(close), SCENE(ends), SCENE(over_host), SCENE(ending), SCENE(many), SCENE(blind_far),
	SCENE(blind_near), SCENE(blind_syn), SCENE(idle), SCENE(flood), SCENE(forged), SCENE(forged_blind),
	SCENE(forged_host), SCENE(forged_between), SCENE(grown), SCENE(wider), SCENE(auto_off), SCENE(burst),
	SCENE(one_way), SCENE(crowded), SCENE(long), SCENE(quiet), SCENE(behind), SCENE(reader), SCENE(unnamed),
	SCENE(far_note), SCENE(rounds), SCENE(gap), SCENE(cut), SCENE(others), SCENE(remade), SCENE(wait_reuse),
	SCENE(reset_reuse), SCENE(held_on), SCENE(crossed), SCENE(reuse), SCENE(reuse_early), SCENE(soon),
	SCENE(unjudged), SCENE(by_age), SCENE(idle_reuse), SCENE(no_wait), SCENE(as_made), SCENE(restarted),
	{ "full", s_full, 4 }, SCENE(queue), SCENE(reload), SCENE(off), SCENE(follows), SCENE(peer), SCENE(random),
	SCENE(attack),
};

int
main(int argc, char **argv)
{
	int i;

	for (i = 0; argc == 1 && i < (int)nitems(scenes); i++)
		printf("%s\n", scenes[i].name);
	if (argc != 7)
		return (argc != 1);
	isn = (int)strtoul(argv[2], NULL, 0);
	v6 = atoi(argv[3]);
	nat = atoi(argv[4]);
	scl = atoi(argv[5]);
	now_ms = strtoll(argv[6], NULL, 0);
	ticks = (int)now_ms;
	for (i = 0; i < (int)nitems(scenes) && strcmp(argv[1], scenes[i].name) != 0; i++)
		;
	if (i == (int)nitems(scenes))
		die("no such scene");
	scene = scenes[i].name;
	drv_start((uint32_t)scenes[i].places);
	scenes[i].play();
	stalled = closed_up = 0;
	run(5);
	for (i = 0; i < (int)nitems(drv->P(closing_at)); i++)
		check(drv->P(closing_at)[i] == 0, "%d frames held still, by the count", drv->P(closing_at)[i]);
	check(fp_dropped == 0 || evil, "the fast path dropped %ld frames", fp_dropped);
	check(late <= 20, "an end's own frame was held %d ms", late);
	return (failures != 0);
}
'''


# What the scenes need no more of than an answer: nothing in a tunnel, of a user the host was told of, inspected
# or on a port something else has in hand.
OCTEP_STANDS = dict.fromkeys((
    'octep_pf_peer_room', 'octep_netmap_out', 'octep_ips_unread', 'octep_conn_long',
    'octep_cand_kept', 'octep_cand_keep', 'octep_ips_wanted', 'octep_lu_of', 'octep_ipsec_backoff_hit',
    'octep_tcp_segs', 'octep_frame_over', 'octep_ipsec_flow_resolve'), 0)
OCTEP_STANDS.update(dict.fromkeys((
    'octep_nhop_put', 'octep_ips_mark', 'octep_lu_count', 'octep_ipsec_flow_count', 'octep_ipsec_backoff_put',
    'octep_dp_lif_count', 'octep_dp_mirror', 'octep_hb_answer', 'octep_flow_held_sweep', 'octep_netmap_sweep')))
OCTEP_STANDS.update(dict.fromkeys((
    'octep_pf_present', 'octep_pf_touch', 'octep_lu_listed', 'octep_ipsec_spgen', 'octep_ipsec_flow_same_tunnel'), 1))
NPUEP_STANDS = dict.fromkeys((
    'npuep_pf_peer_room', 'npuflow_fast_ask', 'npuflow_ips_verdict', 'npuflow_lu_of',
    'npuflow_netmap_out', 'npuflow_ips_unread', 'npuflow_conn_long', 'npuflow_cand_keep', 'npuflow_kept_locked',
    'npuflow_netmap_still', 'npuflow_tcp_from_cands'), 0)
NPUEP_STANDS.update(dict.fromkeys((
    'npuep_pf_retry', 'npuflow_nhop_put', 'npuflow_ips_mark', 'npuflow_lu_add', 'npuflow_lu_count',
    'npuflow_fast_make', 'npuflow_lif_count')))
NPUEP_STANDS.update(dict.fromkeys(('npuep_pf_present', 'npuep_pf_touch', 'npuflow_lu_listed'), 1))

DRIVERS = {
    'octep': {'headers': ['octep.h'], 'sources': ['octep_dp.c', 'octep_pf.c', 'octep_rpc.c'], 'softc': 'octep_softc',
              'attach': 'octep_dp_add_sysctls', 'stands': OCTEP_STANDS, 'glue': OCTEP,
              'windows': {'@WINDOW@': ('\ttcp_on = tcp_able = 0;\n',
                                       '\n\t/*\n\t * And the frame in hand must be what its direction\'s frames are'),
                          '@OUTLIVED@': ('\terr = attach ? octep_conn_outlived(',
                                         '\tif (err != 0) {\n\t\tif (err == ETIMEDOUT && stop != NULL)\n\t\t\t'
                                         '*stop = 1;\n\t\tsbuf_cat(sb, err == ETIMEDOUT')}},
    'npuep': {'headers': ['npuep.h', 'npuflow.h'], 'sources': ['npuflow.c', 'npupf.c'], 'softc': 'npuflow_softc',
              'attach': 'npuflow_attach', 'stands': NPUEP_STANDS, 'glue': NPUEP,
              'windows': {'@WINDOW@': ('\ttcp_on = tcp_able = 0;\n', '\t/*\n\t * pf\'s DSCP mark'),
                          '@FILLED@': ('\tsc->conn[ci].tcp_able = (uint8_t)(tcp_on || tcp_able);\n',
                                       '\tnio = npuflow_nhop_get(sc, &nho,')}}}


# The first sequence number, IPv6, what is translated, the window's scale and where the clock starts: a port
# forward's and a source translation's numbers in turn over IPv4, and IPv6 behind a VLAN's tag with windows of
# tens of megabytes, its clock about to come round and its sequence numbers in the long scenes.
PLAYED = ('1000 0 1 7 5000', '3000000000 1 4 14 4294900000')


@unittest.skipUnless(CC and sys.platform != 'win32', 'no C compiler here')
class TheEndOfAConnection(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # pylint: disable-next=consider-using-with
        cls.folder = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def plays(self, name):
        """Every scene by one driver's functions, each in a process of its own."""
        path = os.path.join(self.folder.name, name)
        with open(path + '.c', 'w', encoding='utf-8') as f:
            f.write(Driver(name, **DRIVERS[name]).program())
        built = subprocess.run([CC, '-std=gnu11', '-O1', '-fwrapv', '-Wall', '-Wextra', '-Werror',
                                '-Wno-sign-compare', '-Wno-unused-function', '-Wno-unused-parameter',
                                '-o', path, path + '.c'], capture_output=True, text=True, check=False)
        self.assertEqual((built.returncode, built.stderr), (0, ''))
        scenes = subprocess.run([path], capture_output=True, text=True, check=True).stdout.split()
        self.assertGreater(len(scenes), 30)
        for args in PLAYED:
            for scene in scenes:
                with self.subTest(scene=scene, played=args):
                    done = subprocess.run([path, scene, *args.split()], capture_output=True, text=True, timeout=100,
                                          check=False)
                    self.assertEqual((done.returncode, done.stdout), (0, ''), done.stderr)

    def test_octep(self):
        self.plays('octep')

    def test_npuep(self):
        self.plays('npuep')


if __name__ == '__main__':
    unittest.main()
