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
"""The ARMADA driver makes a new connection between sweeps (flow.fast_make, issue #885), as the
XGS 3300's makes one between polls (dp.fast_make). Its sweep made every new connection, once a second,
and until then every frame of it crossed the host: with a new connection for each HTTP response through
the XGS 136, about a million frames in ten seconds and the CPUs a quarter busy (2026-10-29). A sweep ten
times as often failed responses on connections kept open, so the sweep stays a second and the receive
path asks instead. This reads contrib/npuep/npuflow.c and holds it to:

- the receive path asking only for a tuple the table holds no connection for, at the 16th frame and each
  doubling, TCP and UDP, not for a frame that ends a connection, a connection waiting out its hold, a
  slot held or with this second's makes spent - and kicking the fast task for a queued slot;
- the fast task running the let-go pass only when a let-go connection's frame asked for it, and the
  makes always, each with npuflow_make, a run's and a second's budget spent, a refusal holding the slot;
- the makes resting a hundredth of a second after every run: a run begun sooner makes nothing and
  leaves the queue, so that a slow coprocessor does not have runs that make follow each other unbroken;
- the sweep clearing the held slots, still making on its own, and staying one second;
- the knobs and counters registered with the defaults the XGS 3300's driver has, and that driver's own
  dp.fast_make text naming its two limits and their defaults as octep.h has them;

Then the asking and the run themselves - npuflow_fast_ask, npuflow_fast_make and their helpers, cut out
of npuflow.c - are compiled with stand-ins for the rest of the driver, every warning fatal, and run: when
a tuple is asked for, what a run makes and spends, what a refusal holds, a full table, a switched-off
setting, the flow lock let go around each make, the rest after a run, and the runs' pace simulated with
makes that take no time and with makes that let ticks go by. And scripts/xgs/status.py is held to the
most connections the driver makes now, from a made-up sysctl tree.

What is not had here: a build against FreeBSD's headers (done on an appliance with the kernel's sources)
and any run on an XGS 136 - contrib/npuep/test-fast-make.sh is that.

    python3 tools/test-fast-make.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src', 'opnsense', 'scripts', 'xgs'))
import status  # noqa: E402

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


def strip_comments(src):
    src = re.sub(r'/\*.*?\*/', ' ', src, flags=re.S)
    return re.sub(r'//[^\n]*', ' ', src)


def body(src, name):
    """The body of the C function `name`, from its opening brace to the matching close."""
    m = re.search(r'^' + re.escape(name) + r'\s*\([^)]*\)\s*\{', src, flags=re.M)
    if not m:
        return None
    i, depth = m.end(), 1
    while i < len(src) and depth:
        depth += {'{': 1, '}': -1}.get(src[i], 0)
        i += 1
    return src[m.end():i - 1]


def squash(text):
    return re.sub(r'\s+', ' ', text or '')


src = strip_comments(read('contrib/npuep/npuflow.c'))
hdr = strip_comments(read('contrib/npuep/npuflow.h'))

# The candidate carries whether it is queued, so that it is queued once.
cand = re.search(r'struct npuep_flow_cand \{(.*?)\};', hdr, flags=re.S)
check('npuflow.h: a candidate knows it is asked for (fm_due) and counts its run (fm_run)',
      cand is not None and re.search(r'\bfm_due\s*;', cand.group(1)) is not None and
      re.search(r'\buint32_t\s+fm_run\s*;', cand.group(1)) is not None)

# The figures: the XGS 3300's (octep.h OCTEP_FAST_MAKE_*), so the two families start alike.
for name, want in (('NPUFLOW_FAST_MAKE_LOG2', '4'), ('NPUFLOW_FAST_MAKE_PER_RUN', '16'),
                   ('NPUFLOW_FAST_MAKE_PER_SEC', '8000')):
    m = re.search(r'#define\s+' + name + r'\s+(\S+)', src)
    check(f'{name} is {want}', m is not None and m.group(1) == want, m.group(1) if m else 'not defined')
# And the XGS 3300's dev.octep.0.dp.fast_make says the limits it has: dp.fast_make_per_run and
# dp.fast_make_per_sec, with the defaults octep.h gives them. Its text said four a run and sixty-four a
# second, the figures it was written with, long after the two knobs had replaced them.
octep_h = strip_comments(read('contrib/octep/octep.h'))
m = re.search(r'"fast_make",\s*CTLFLAG_RW,\s*&sc->dp_fast_make,\s*0,((?:\s*"(?:[^"\\]|\\.)*")+)\s*\);',
              read('contrib/octep/octep_dp.c'))
fast_make_text = ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))) if m else ''
check('octep_dp.c: dp.fast_make has a text', bool(fast_make_text))
octep_limits = [re.search(r'#define\s+OCTEP_FAST_MAKE_%s\s+(\d+)\b' % n, octep_h) for n in ('PER_RUN', 'PER_SEC')]
check('octep.h: OCTEP_FAST_MAKE_PER_RUN and OCTEP_FAST_MAKE_PER_SEC are numbers', all(octep_limits))
if all(octep_limits):
    want = ('at most dp.fast_make_per_run a run and dp.fast_make_per_sec a second, whose defaults are %s and %s.'
            % (octep_limits[0].group(1), octep_limits[1].group(1)))
    check('octep_dp.c: dp.fast_make\'s text names its two limits and the defaults octep.h gives them',
          want in fast_make_text, fast_make_text)
# The rest after a run: a hundredth of a second, a tick at least.
m = re.search(r'#define\s+NPUFLOW_FAST_GAP\s+(.+)$', src, flags=re.M)
check('NPUFLOW_FAST_GAP is a hundredth of a second, a tick at least',
      m is not None and m.group(1).strip() == '(hz / 100 > 0 ? hz / 100 : 1)', m.group(1) if m else 'not defined')

ask = squash(body(src, 'npuflow_fast_ask'))
check('npuflow_fast_ask is defined', bool(ask))
for what, needle in (
        ('asks nothing with flow.fast_make 0', 'sc->fast_make == 0'),
        ('nor while the sweep is stopped (flow.period 0)', 'sc->period <= 0'),
        ('nor before the table is allocated', 'sc->conn == NULL'),
        ('nor twice for one candidate', 'c->fm_due'),
        ('nor for a frame that ends a connection', 'c->closing'),
        ('only for TCP and UDP', 'c->tuple.proto != IPPROTO_TCP && c->tuple.proto != IPPROTO_UDP'),
        ('at 1 << flow.fast_make_log2 frames', '1u << (sc->fast_make_log2 < 16 ? sc->fast_make_log2 : 16)'),
        ('and at each doubling only', '(c->fm_run & (c->fm_run - 1)) != 0'),
        ('not while a give-back\'s hold runs', '(int)(ticks - c->hold_until) < 0'),
        ('not for a connection netmap_gate keeps', 'c->nm_port != 0'),
        ('not for a slot held since a refusal', 'npuflow_fm_held(sc, s)'),
        ('not once this second\'s makes are spent', 'sc->fm_left == 0'),
        ('not past the queue', 'sc->fm_n >= NPUFLOW_FAST_MAKE_QLEN'),
        ('queues the slot', 'sc->fm_q[sc->fm_n++] = (uint16_t)s;')):
    check(f'npuflow_fast_ask {what}', needle in ask)

push = squash(body(src, 'npuflow_cand_push'))
check('npuflow_cand_push counts the run, to its ceiling', 'if (c->fm_run != UINT32_MAX) c->fm_run++;' in push)
check('npuflow_cand_push asks only when the table holds no connection for the tuple, and starts the run '
      'again when it does',
      re.search(r'if \(ci >= 0\) \{ c->fm_run = 0; letgo = [^;]+; \} else \(void\)npuflow_fast_ask\(sc, c, s\);',
                push) is not None)
check('npuflow_cand_push kicks for a queued slot as for a let-go connection',
      'kick = (letgo || sc->fm_n != 0) &&' in push)
check('npuflow_cand_push says when the let-go pass is wanted',
      'atomic_store_rel_int(&sc->fast_letgo, 1);' in push)
# The pace scripts/xgs/status.py's ceiling is computed from: a kick a hundredth of a second after the
# last run ended; one let go as a run starts may follow it straight after, but makes nothing (below).
check('npuflow_cand_push kicks a hundredth of a second after the last run at the soonest',
      '(u_int)(ticks - sc->fast_last) >= (u_int)NPUFLOW_FAST_GAP;' in push)

fast = squash(body(src, 'npuflow_fast'))
check('npuflow_fast runs the let-go pass only when it was asked for',
      'if (atomic_readandclear_int(&sc->fast_letgo) != 0) npuflow_letgo(sc);' in fast)
check('npuflow_fast runs the makes between sweeps, with the time the run began',
      'npuflow_fast_make(sc, start);' in fast)
at = [fast.find(n) for n in ('atomic_store_rel_int(&sc->fast_kicked, 0);', 'start = ticks;', 'npuflow_letgo(sc);',
                             'npuflow_fast_make(sc, start);', 'sc->fast_last = ticks;')]
check('npuflow_fast lets the kick go, then takes the run\'s start before the let-go pass, makes, and marks '
      'the run\'s end after it - the pace status.py counts on', -1 not in at and at == sorted(at), at)

run = squash(body(src, 'npuflow_fast_make'))
check('npuflow_fast_make is defined', bool(run))
for what, needle in (
        ('lets the queue go with flow.fast_make 0 or the sweep stopped',
         'if (sc->fast_make == 0 || sc->period <= 0 || sc->conn == NULL) { npuflow_fast_drop(sc, 0);'),
        ('makes nothing, and leaves the queue, in a run begun within a hundredth of the last one\'s end',
         'if ((u_int)(start - sc->fast_last) < (u_int)NPUFLOW_FAST_GAP) { FLOW_UNLOCK(sc); return; }'),
        ('takes no more than a run may', 'n < run'),
        ('nor more than this second has left', 'sc->fm_left != 0'),
        ('spends the second\'s makes', 'sc->fm_left--;'),
        ('passes over a slot whose connection the table has', 'npuflow_conn_find(sc, &c->tuple) >= 0'),
        ('makes it as the sweep does', 'npuflow_make(sc, sc->fm_id[i], sc->fm_slot[i], NULL)'),
        ('counts what it made', 'sc->fast_made++;'),
        ('and in the automatic makes, as the XGS 3300 does', 'sc->auto_made++;'),
        ('keeps the time of the make for the give-back hold', 'npuflow_cand_made(sc, sc->conn[ci].tuple);'),
        ('holds a refused slot for the sweep', 'npuflow_fm_hold(sc, sc->fm_slot[i]);'),
        ('stops for the second at a full table', 'if (err == ENOSPC) { sc->fm_left = 0;')):
    check(f'npuflow_fast_make {what}', needle in run)
at = [run.find(n) for n in ('npuflow_fast_drop(sc, 0);', '(u_int)(start - sc->fast_last) <',
                            'npuflow_fast_refill(sc);', 'npuflow_make(')]
check('npuflow_fast_make lets a switched-off queue go first, and rests before it spends or makes anything',
      -1 not in at and at == sorted(at), at)
m = re.search(r'run = (.*?);', run)
check('a run takes 1 to the queue\'s length',
      m is not None and 'NPUFLOW_FAST_MAKE_QLEN' in m.group(1) and '== 0 ? 1' in m.group(1))

sweep = squash(body(src, 'npuflow_sweep'))
check('the sweep clears the held slots', 'memset(sc->fm_held, 0, sizeof(sc->fm_held));' in sweep)
check('the sweep still makes on its own', 'npuflow_automake(sc);' in sweep)

attach = squash(body(src, 'npuflow_attach'))
check('the sweep stays one second (flow.period hz)', 'sc->period = hz;' in attach)
check('flow.fast_make is 1 by default', 'sc->fast_make = 1;' in attach)
for field, define in (('fast_make_log2', 'NPUFLOW_FAST_MAKE_LOG2'), ('fast_make_per_run', 'NPUFLOW_FAST_MAKE_PER_RUN'),
                      ('fast_make_per_sec', 'NPUFLOW_FAST_MAKE_PER_SEC'), ('fm_left', 'NPUFLOW_FAST_MAKE_PER_SEC')):
    check(f'{field} starts at {define}', f'sc->{field} = {define};' in attach)
for name, flag in (('fast_make', 'CTLFLAG_RW'), ('fast_make_log2', 'CTLFLAG_RW'), ('fast_make_per_run', 'CTLFLAG_RW'),
                   ('fast_make_per_sec', 'CTLFLAG_RW'), ('fast_make_left', 'CTLFLAG_RD'), ('fast_made', 'CTLFLAG_RD'),
                   ('fast_make_asked', 'CTLFLAG_RD'), ('fast_make_tries', 'CTLFLAG_RD'),
                   ('fast_make_refused', 'CTLFLAG_RD'), ('fast_make_spent', 'CTLFLAG_RD'),
                   ('fast_make_qfull', 'CTLFLAG_RD')):
    check(f'dev.npuep.0.flow.{name} is registered ({flag})', f'OID_AUTO, "{name}", {flag},' in attach)


# ---- the asking and the run, compiled and run ------------------------------------------------------

RAW = read('contrib/npuep/npuflow.c')


def function(name):
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), RAW, re.S | re.M)
    return m.group(0) if m else ''


def define(name):
    m = re.search(r'^#define\s+%s\b.*$' % re.escape(name), RAW, re.M)
    return m.group(0) if m else ''


STANDINS = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef unsigned int u_int;
#define CTASSERT(x) _Static_assert(x, #x)
#define __unused __attribute__((__unused__))
#define bzero(p, n) memset((p), 0, (n))
#define CURVNET_SET(v) ((void)0)
#define CURVNET_RESTORE() ((void)0)
#define IPPROTO_TCP 6
#define IPPROTO_UDP 17
#define ENOSPC 28
#define ENXIO 6
#define ETIMEDOUT 60
#define EAGAIN 35
#define NPUFLOW_CAND_MAX 16384
static int ticks = 5000, hz = 1000, locked, failures;
#define CHECK(c, what) do { if (!(c)) { printf("FAIL %s (line %d)\n", what, __LINE__); failures++; } } while (0)
#define FLOW_LOCK(sc) do { CHECK(!locked, "the flow lock taken twice"); locked = 1; } while (0)
#define FLOW_UNLOCK(sc) do { CHECK(locked, "the flow lock let go unheld"); locked = 0; } while (0)
struct npuep_pf_tuple { uint32_t sip, dip; uint16_t sport, dport; uint8_t af, proto; };
struct npuep_tcp_seg { int valid; };
struct npuep_flow_far {
	uint32_t id, rev, n;
	uint16_t tag, vlan;
	int port, when;
	uint8_t mac[12];
	struct npuep_tcp_seg first, last;
};
struct npuep_flow_cand {
	struct npuep_pf_tuple tuple;
	uint32_t id, rev, frames, fm_run;
	uint16_t tag, vlan;
	uint8_t closing, nm_port, over, fm_due, ours, mac[12];
	int port, when, hold_until;
	struct npuep_tcp_seg seg;
	struct npuep_flow_far far;
};
struct npuflow_conn { struct npuep_pf_tuple tuple[2]; int making, when, tcp_on, over; };
struct taskqueue;
struct task { int unused; };
struct sx { int held; };
@DEFINES@
struct npuflow_softc {
	struct npuflow_conn *conn;
	struct npuep_flow_cand cand[NPUFLOW_CAND_MAX];
	int autom, detaching, period, fast_last, tcp_revive, far_due;
	uint64_t seen_again, replaced, pushed, fast_runs, other_port;
	struct sx sx;
	struct taskqueue *tq;
	struct task fast_task;
	volatile u_int fast_kicked, fast_letgo;
	int fast_make;
	u_int fast_make_log2, fast_make_per_run, fast_make_per_sec, fm_left;
	int fm_sec, fm_n;
	uint16_t fm_q[NPUFLOW_FAST_MAKE_QLEN];
	uint64_t fm_held[NPUFLOW_CAND_MAX / 64];
	uint16_t fm_slot[NPUFLOW_FAST_MAKE_QLEN];
	uint32_t fm_id[NPUFLOW_FAST_MAKE_QLEN];
	uint64_t fast_made, fast_make_asked, fast_make_tries, fast_make_refused, fast_make_spent;
	uint64_t fast_make_qfull, auto_made;
};
static struct npuflow_softc *npuflow_sc;
/*
 * The rest of the driver and the kernel, as far as these reach: the table, the make and its time,
 * the let-go pass, the candidate's slot, the task queue, the atomics and sx. And the rest of the box
 * while a make waits for its answer (sim): every so many makes a tick goes by, and in it new
 * connections' frames come in on the other CPUs.
 */
static struct npuflow_conn TABLE[1];
static int in_table = -1, make_err, makes, made_marks, letgo_runs, queued_task, enqueues;
static int sim, sim_makes_per_tick, sim_mk;
static uint32_t made_ids[64];
static void sim_tick(void);
static int
npuflow_conn_find(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{
	(void)sc;
	CHECK(locked, "the table searched without the flow lock");
	return (in_table >= 0 && t->sport == (uint16_t)in_table ? 0 : -1);
}
static void
npuflow_tcp_note(struct npuflow_conn *c, const struct npuep_pf_tuple *t, const struct npuep_tcp_seg *s)
{
	(void)c;
	(void)t;
	(void)s;
	CHECK(0, "what crosses the host noted for a connection with no numbers");	/* tcp_on is 0 here */
}
/* Every frame here comes by its direction's own port: tools/test-closing-check.py has the others. */
static int
npuflow_lif_is(const struct npuflow_conn *c, int d, int port, uint16_t vlan)
{
	(void)c;
	(void)d;
	(void)port;
	(void)vlan;
	return (1);
}
static int
npuflow_lif_own(const struct npuflow_softc *sc, const struct npuflow_conn *c, int d, int port, uint16_t vlan)
{
	(void)sc;
	return (npuflow_lif_is(c, d, port, vlan));
}
static int
npuflow_cand_far(struct npuflow_softc *sc, struct npuep_flow_cand *c, const struct npuflow_conn *cn,
    const struct npuep_pf_tuple *t, const struct npuep_flow_far *f)
{
	(void)sc;
	(void)c;
	(void)cn;
	(void)t;
	(void)f;
	CHECK(0, "a frame by its direction's own port taken for another's");
	return (0);
}
static int
npuflow_make(struct npuflow_softc *sc, uint32_t id, int slot, void *sb)
{
	CHECK(!locked, "a make called with the flow lock held - it sleeps in a command");
	CHECK(sc->sx.held, "a make outside sx");
	CHECK(sc->cand[slot].id == id, "the make named the candidate it was given");
	CHECK(sb == NULL, "a make between sweeps writes no answer");
	if (makes < 64)
		made_ids[makes] = id;
	makes++;
	if (make_err == 0) {
		in_table = sc->cand[slot].tuple.sport;
		TABLE[0].tuple[0] = sc->cand[slot].tuple;
		TABLE[0].making = 0;
		TABLE[0].when = ticks;
	}
	if (sim && sim_makes_per_tick > 0 && ++sim_mk % sim_makes_per_tick == 0)
		sim_tick();
	return (make_err);
}
static void
npuflow_cand_made(struct npuflow_softc *sc, const struct npuep_pf_tuple tup[2])
{
	(void)sc;
	(void)tup;
	CHECK(locked, "the make's time kept without the flow lock");
	made_marks++;
}
static void
npuflow_letgo(struct npuflow_softc *sc)
{
	CHECK(sc->sx.held && !locked, "the let-go pass under sx, the flow lock its own");
	letgo_runs++;
}
static void
npuflow_stations(struct npuflow_softc *sc)
{
	CHECK(sc->sx.held && !locked, "the machines that moved looked at under sx, the flow lock its own");
}
static uint32_t
npuflow_cand_slot(const struct npuep_pf_tuple *t)
{
	return (t->sport % NPUFLOW_CAND_MAX);
}
static int
npuflow_tuple_same(const struct npuep_pf_tuple *a, const struct npuep_pf_tuple *b)
{
	return (a->sip == b->sip && a->dip == b->dip && a->sport == b->sport && a->dport == b->dport &&
	    a->af == b->af && a->proto == b->proto);
}
static int
taskqueue_enqueue(struct taskqueue *tq, struct task *t)
{
	(void)tq;
	(void)t;
	CHECK(!locked, "the task queued with the flow lock held");
	enqueues++;
	queued_task = 1;
	return (0);
}
static inline void
atomic_store_rel_int(volatile u_int *p, u_int v)
{
	*p = v;
}
static inline u_int
atomic_readandclear_int(volatile u_int *p)
{
	u_int v = *p;

	*p = 0;
	return (v);
}
static inline int
atomic_cmpset_int(volatile u_int *p, u_int old, u_int new)
{
	if (*p != old)
		return (0);
	*p = new;
	return (1);
}
static void
sx_xlock(struct sx *x)
{
	CHECK(!x->held, "sx taken twice");
	x->held = 1;
}
static void
sx_xunlock(struct sx *x)
{
	CHECK(x->held, "sx let go unheld");
	x->held = 0;
}
"""

HARNESS = r"""
static struct npuflow_softc SC;

static void
reset(void)
{
	memset(&SC, 0, sizeof(SC));
	memset(TABLE, 0, sizeof(TABLE));
	npuflow_sc = &SC;
	SC.conn = TABLE;
	SC.autom = 1;
	SC.period = hz;
	SC.fast_last = ticks - hz;
	SC.fast_make = 1;
	SC.fast_make_log2 = NPUFLOW_FAST_MAKE_LOG2;
	SC.fast_make_per_run = NPUFLOW_FAST_MAKE_PER_RUN;
	SC.fast_make_per_sec = NPUFLOW_FAST_MAKE_PER_SEC;
	SC.fm_left = NPUFLOW_FAST_MAKE_PER_SEC;
	SC.fm_sec = ticks;
	in_table = -1;
	make_err = 0;
	makes = 0;
	made_marks = 0;
	letgo_runs = 0;
	queued_task = 0;
	enqueues = 0;
	sim = 0;
}

/* A punted frame of the connection from `port`, through the receive path's own npuflow_cand_push. */
static void
push(uint16_t port, uint8_t proto, int closing)
{
	struct npuep_pf_tuple t;
	struct npuep_tcp_seg seg = { 0 };
	uint8_t mac[12] = { 0 };

	memset(&t, 0, sizeof(t));
	t.sport = port;
	t.proto = proto;
	npuflow_cand_push(1, 0, 1000u + port, 1, &t, closing, &seg, mac, 0, 0);
}

/* The fast task, as its queue's thread runs it once it was queued. */
static void
task(void)
{
	CHECK(queued_task, "the fast task run without being queued");
	queued_task = 0;
	npuflow_fast(&SC, 0);
	CHECK(!locked && !SC.sx.held, "the fast task ends with both locks let go");
}

/* A candidate in slot s for a connection from port `port`, with `frames` punted. */
static struct npuep_flow_cand *
cand(uint32_t s, uint16_t port, uint8_t proto, uint32_t frames)
{
	struct npuep_flow_cand *c = &SC.cand[s];

	memset(c, 0, sizeof(*c));
	c->tuple.sport = port;
	c->tuple.proto = proto;
	c->id = 1000 + s;
	c->frames = frames;
	c->fm_run = frames;
	return (c);
}

/* The receive path's frame: one more, and the asking under the lock, as npuflow_cand_push has it. */
static int
frame(uint32_t s)
{
	int r;

	SC.cand[s].frames++;
	SC.cand[s].fm_run++;
	FLOW_LOCK(&SC);
	r = npuflow_fast_ask(&SC, &SC.cand[s], s);
	FLOW_UNLOCK(&SC);
	return (r);
}

static void
test_when_it_asks(void)
{
	int f, asked[20], n = 0;

	reset();
	cand(7, 1, IPPROTO_TCP, 0);
	for (f = 1; f <= 100000; f++)
		if (frame(7)) {
			if (n < 20)
				asked[n] = f;
			n++;
			SC.cand[7].fm_due = 0;	/* taken by a run that made nothing, and not held */
			SC.fm_n = 0;
		}
	CHECK(n == 13, "a tuple never made is asked about 13 times in its first 100,000 frames");
	CHECK(n == 13 && asked[0] == 16 && asked[1] == 32 && asked[2] == 64 && asked[12] == 65536,
	    "at its 16th frame and at each doubling");
	reset();
	cand(7, 1, IPPROTO_TCP, 15);
	CHECK(frame(7) == 1 && SC.fm_n == 1 && SC.fm_q[0] == 7 && SC.cand[7].fm_due == 1 &&
	    SC.fast_make_asked == 1, "the 16th frame queues its slot");
	SC.cand[7].frames = SC.cand[7].fm_run = 31;
	CHECK(frame(7) == 0 && SC.fm_n == 1, "not queued twice while it waits for a run");
	reset();
	SC.fast_make_log2 = 0;
	cand(7, 1, IPPROTO_TCP, 0);
	CHECK(frame(7) == 1, "flow.fast_make_log2 0 asks at the first frame");
	reset();
	SC.fast_make_log2 = 40;
	cand(7, 1, IPPROTO_TCP, 65535);
	CHECK(frame(7) == 1, "flow.fast_make_log2 beyond 16 is 16");
}

static void
test_what_it_does_not_ask_for(void)
{
	struct npuep_flow_cand *c;

	reset();
	cand(1, 1, IPPROTO_UDP, 15);
	CHECK(frame(1) == 1, "UDP is asked for");
	reset();
	cand(1, 1, 1, 15);
	CHECK(frame(1) == 0, "ICMP is not");
	c = cand(1, 1, IPPROTO_TCP, 15);
	c->closing = 1;
	CHECK(frame(1) == 0, "nor a frame that ends a connection");
	c = cand(1, 1, IPPROTO_TCP, 15);
	c->hold_until = ticks + 100;
	CHECK(frame(1) == 0, "nor a connection waiting out a give-back's hold");
	c = cand(1, 1, IPPROTO_TCP, 15);
	c->hold_until = ticks - 1;
	CHECK(frame(1) == 1, "but once the hold is over, yes");
	reset();
	c = cand(1, 1, IPPROTO_TCP, 15);
	c->nm_port = 2;
	CHECK(frame(1) == 0, "nor one flow.netmap_gate keeps with the host");
	reset();
	SC.fast_make = 0;
	cand(1, 1, IPPROTO_TCP, 15);
	CHECK(frame(1) == 0 && SC.fm_n == 0, "nothing with flow.fast_make 0");
	reset();
	SC.conn = NULL;
	cand(1, 1, IPPROTO_TCP, 15);
	CHECK(frame(1) == 0, "nothing before the table is allocated");
}

/* A run of the makes alone, begun now. */
static void
run(void)
{
	sx_xlock(&SC.sx);
	npuflow_fast_make(&SC, ticks);
	sx_xunlock(&SC.sx);
	CHECK(!locked, "a run ends with the flow lock let go");
}

static void
test_a_run_makes(void)
{
	reset();
	cand(3, 9, IPPROTO_TCP, 15);
	frame(3);
	run();
	CHECK(makes == 1 && made_ids[0] == 1003, "a run makes the candidate asked for, by its id and slot");
	CHECK(SC.fast_made == 1 && SC.auto_made == 1 && SC.fast_make_tries == 1,
	    "counted, in the automatic makes too");
	CHECK(made_marks == 1, "and the time of the make kept, for the give-back hold");
	CHECK(SC.fm_left == NPUFLOW_FAST_MAKE_PER_SEC - 1, "one of this second's makes spent");
	CHECK(SC.fm_n == 0 && SC.cand[3].fm_due == 0, "the queue empty, the candidate no longer asked for");
	reset();
	cand(3, 9, IPPROTO_TCP, 15);
	frame(3);
	in_table = 9;
	run();
	CHECK(makes == 0 && SC.fm_left == NPUFLOW_FAST_MAKE_PER_SEC,
	    "a connection the table has by the run's time is passed over and costs nothing");
	reset();
	cand(3, 9, IPPROTO_TCP, 15);
	frame(3);
	SC.cand[3].closing = 1;
	run();
	CHECK(makes == 0, "nor one whose last frame ended it");
	reset();
	cand(3, 9, IPPROTO_TCP, 15);
	frame(3);
	SC.cand[3].frames = SC.cand[3].fm_run = 0;
	run();
	CHECK(makes == 0, "nor a slot aged out since");
}

static void
test_a_refusal_is_the_sweeps(void)
{
	reset();
	make_err = EAGAIN;
	cand(5, 2, IPPROTO_TCP, 15);
	frame(5);
	run();
	CHECK(makes == 1 && SC.fast_make_refused == 1 && SC.fast_made == 0, "a refused make is counted");
	CHECK(npuflow_fm_held(&SC, 5) && !npuflow_fm_held(&SC, 4) && !npuflow_fm_held(&SC, 6),
	    "and holds its slot, that one alone");
	SC.cand[5].frames = SC.cand[5].fm_run = 31;
	CHECK(frame(5) == 0, "a held slot is not asked for at the next doubling");
	memset(SC.fm_held, 0, sizeof(SC.fm_held));	/* the sweep has been round */
	SC.cand[5].frames = SC.cand[5].fm_run = 63;
	CHECK(frame(5) == 1, "after the sweep, the doubling after that asks again");
}

static void
test_the_budgets(void)
{
	int i;

	reset();
	SC.fast_make_per_run = 2;
	for (i = 0; i < 5; i++) {
		cand(100 + i, 100 + i, IPPROTO_TCP, 15);
		frame(100 + i);
	}
	CHECK(SC.fm_n == 5, "five slots queued");
	make_err = EAGAIN;	/* none made, so the table never has them */
	run();
	CHECK(makes == 2 && SC.fm_n == 3 && SC.fm_q[0] == 102,
	    "a run takes flow.fast_make_per_run, the rest wait in order");
	run();
	run();
	CHECK(makes == 5 && SC.fm_n == 0, "and the next runs take the rest");
	reset();
	SC.fast_make_per_run = 0;
	cand(1, 1, IPPROTO_TCP, 15);
	frame(1);
	cand(2, 2, IPPROTO_TCP, 15);
	frame(2);
	make_err = EAGAIN;
	run();
	CHECK(makes == 1, "flow.fast_make_per_run 0 is one");
	reset();
	SC.fast_make_per_run = 100000;
	for (i = 0; i < 300; i++) {
		cand(200 + i, 200 + i, IPPROTO_TCP, 15);
		frame(200 + i);
	}
	CHECK(SC.fm_n == NPUFLOW_FAST_MAKE_QLEN && SC.fast_make_qfull == 300 - NPUFLOW_FAST_MAKE_QLEN,
	    "no more queued than the queue holds, the rest counted");
	make_err = EAGAIN;
	run();
	CHECK(makes == NPUFLOW_FAST_MAKE_QLEN, "a run takes the queue's length at most");
	reset();
	SC.fast_make_per_sec = 3;
	SC.fm_left = 3;
	for (i = 0; i < 5; i++) {
		cand(600 + i, 600 + i, IPPROTO_TCP, 15);
		frame(600 + i);
	}
	make_err = EAGAIN;
	run();
	CHECK(makes == 3 && SC.fm_left == 0, "a second's makes are flow.fast_make_per_sec");
	CHECK(SC.fm_n == 0 && SC.cand[603].fm_due == 0 && SC.cand[604].fm_due == 0 && SC.fast_make_spent == 2,
	    "once spent, the queue is the sweep's, counted as spent");
	cand(610, 610, IPPROTO_TCP, 15);
	CHECK(frame(610) == 0 && SC.fast_make_spent == 3, "and nothing is asked for until the second is over");
	ticks += hz;
	cand(611, 611, IPPROTO_TCP, 15);
	CHECK(frame(611) == 1 && SC.fm_left == 3, "the next second gives them again");
	ticks -= hz;
}

static void
test_a_full_table_and_a_silent_channel(void)
{
	int i;

	reset();
	for (i = 0; i < 6; i++) {
		cand(700 + i, 700 + i, IPPROTO_TCP, 15);
		frame(700 + i);
	}
	SC.fast_make_per_run = 3;
	make_err = ENOSPC;
	run();
	CHECK(makes == 1, "a full table ends the run at its first refusal");
	CHECK(SC.fm_left == 0 && SC.fm_n == 0 && SC.fast_make_spent == 3,
	    "and spends the second, the queue the sweep's");
	CHECK(npuflow_fm_held(&SC, 700) && npuflow_fm_held(&SC, 701) && npuflow_fm_held(&SC, 702),
	    "the slots the run had taken held for the sweep");
	reset();
	for (i = 0; i < 3; i++) {
		cand(800 + i, 800 + i, IPPROTO_TCP, 15);
		frame(800 + i);
	}
	make_err = ETIMEDOUT;
	run();
	CHECK(makes == 1 && SC.fm_left == NPUFLOW_FAST_MAKE_PER_SEC - 3, "a channel that did not answer ends the run");
	CHECK(npuflow_fm_held(&SC, 801) && npuflow_fm_held(&SC, 802), "its other slots held for the sweep");
}

static void
test_switched_off(void)
{
	reset();
	cand(9, 9, IPPROTO_TCP, 15);
	frame(9);
	SC.fast_make = 0;
	run();
	CHECK(makes == 0 && SC.fm_n == 0 && SC.cand[9].fm_due == 0 && SC.fast_make_spent == 0,
	    "flow.fast_make 0 lets the queue go, nothing made and nothing counted spent");
}

/*
 * The rest: a run begun within a hundredth of the last one's end makes nothing and leaves the queue -
 * the run a kick queued while a long one was under way, which starts the moment that one ends.
 */
static void
test_the_rest(void)
{
	int f, gap = NPUFLOW_FAST_GAP;

	reset();
	cand(3, 9, IPPROTO_TCP, 15);
	frame(3);
	SC.fast_last = ticks - gap + 1;
	run();
	CHECK(makes == 0 && SC.fm_n == 1 && SC.cand[3].fm_due == 1 && SC.fast_make_tries == 0 &&
	    SC.fm_left == NPUFLOW_FAST_MAKE_PER_SEC && SC.fast_make_spent == 0,
	    "a run begun a tick short of a hundredth after the last one's end makes nothing, spends nothing "
	    "and leaves the queue as it was");
	SC.fast_last = ticks - gap;
	run();
	CHECK(makes == 1 && SC.fm_n == 0 && SC.cand[3].fm_due == 0, "a run begun a hundredth after it makes");
	reset();
	for (f = 0; f < 16; f++)
		push(50, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 1 && queued_task, "a slot asked for and the task queued");
	SC.fast_last = ticks;	/* while a run was under way, which has just ended */
	SC.fast_letgo = 1;	/* and a let-go connection's frame asked for the pass */
	task();
	CHECK(letgo_runs == 1 && makes == 0 && SC.fm_n == 1 && SC.cand[50].fm_due == 1,
	    "the run straight after it runs the let-go pass and leaves the makes queued");
	CHECK(SC.fast_last == ticks && SC.fast_runs == 1, "and marks its own end, from which the rest counts");
	ticks += gap - 1;
	push(51, IPPROTO_TCP, 0);
	CHECK(!queued_task, "a frame within the hundredth kicks nothing");
	ticks += 1;
	push(51, IPPROTO_TCP, 0);
	CHECK(queued_task, "a frame a hundredth on kicks");
	task();
	CHECK(makes == 1 && made_ids[0] == 1050 && SC.fm_n == 0, "and that run makes the slot that waited");
	reset();
	cand(4, 4, IPPROTO_TCP, 15);
	frame(4);
	SC.fast_make = 0;
	SC.fast_last = ticks;
	run();
	CHECK(SC.fm_n == 0 && SC.cand[4].fm_due == 0, "a switched-off setting lets the queue go even within the rest");
}

static void
test_the_sweep_stopped(void)
{
	int f;

	reset();
	SC.period = 0;
	for (f = 0; f < 64; f++)
		push(43, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 0 && SC.fast_make_asked == 0 && enqueues == 0,
	    "flow.period 0: nothing asked for and no kick, at the 16th frame or after");
	reset();
	for (f = 0; f < 16; f++)
		push(44, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 1 && queued_task, "asked for while the sweep ran");
	SC.period = 0;
	task();
	CHECK(makes == 0 && SC.fm_n == 0 && SC.cand[44].fm_due == 0 && SC.fast_make_spent == 0,
	    "and stopping the sweep lets it go unmade, nothing counted spent");
}

static void
test_through_the_receive_path(void)
{
	int f;

	reset();
	for (f = 1; f <= 15; f++)
		push(40, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 0 && enqueues == 0, "fifteen frames of a new connection ask for nothing");
	push(40, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 1 && SC.fm_q[0] == 40 && enqueues == 1 && SC.fast_kicked == 1,
	    "the sixteenth queues its slot and kicks the fast task");
	for (f = 0; f < 16; f++)
		push(40, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 1 && enqueues == 1, "the next frames neither queue it again nor kick again");
	task();
	CHECK(makes == 1 && made_ids[0] == 1040 && SC.fast_kicked == 0 && SC.fast_last == ticks &&
	    SC.fast_runs == 1, "the run makes it, lets the kick go and marks its end");
	CHECK(letgo_runs == 0, "a kick for a make alone runs no let-go pass over the table");
	push(40, IPPROTO_TCP, 0);
	CHECK(SC.cand[40].fm_run == 0 && SC.fast_letgo == 0 && !queued_task,
	    "a frame of a connection the table holds starts its count again; one just made is not let go");
	ticks += hz / 4;
	push(40, IPPROTO_TCP, 0);
	CHECK(SC.fast_letgo == 1 && queued_task, "a quarter of a second on, its frame asks for the let-go pass");
	task();
	CHECK(letgo_runs == 1 && SC.fast_letgo == 0 && makes == 1, "which the run makes, and nothing more");
	reset();
	SC.fast_last = ticks;	/* a run has just ended */
	for (f = 0; f < 16; f++)
		push(41, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 1 && enqueues == 0, "a slot asked for within a hundredth of the last run waits");
	ticks += hz / 100;
	push(42, IPPROTO_TCP, 0);
	CHECK(enqueues == 1, "and a later frame of any flow kicks for it once the hundredth is over");
	task();
	CHECK(makes == 1 && made_ids[0] == 1041, "the slot that waited is made");
	reset();
	SC.detaching = 1;
	for (f = 0; f < 16; f++)
		push(45, IPPROTO_TCP, 0);
	CHECK(SC.fm_n == 0 && enqueues == 0, "nothing while the driver is going away");
	reset();
	for (f = 0; f < 15; f++)
		push(46, IPPROTO_TCP, 0);
	push(46, IPPROTO_TCP, 1);
	CHECK(SC.fm_n == 0, "a sixteenth frame that ends the connection asks for nothing");
}

/* The rest of the box: a tick goes by, and frames of new connections come in. */
static int sim_per_tick;
static uint16_t sim_port;

static void
sim_tick(void)
{
	int k;

	ticks++;
	for (k = 0; k < sim_per_tick; k++)
		push(sim_port++, IPPROTO_TCP, 0);
}

/* What one window of the simulation saw. */
struct pace {
	uint64_t runs, made;
	int make_runs;		/* runs that tried to make anything */
	int busy;		/* ticks inside them: the channel at work for the makes */
	int longest;		/* the longest of them */
	int rest_least;		/* the least rest before one, from the last run's end */
	int too_soon;		/* those begun within a hundredth of the last run's end */
};

/*
 * span ticks of new connections, per_tick a tick, each asking at its first frame so that the queue
 * never runs dry, with a make that lets a tick go by every makes_per_tick (0: makes take no time).
 * Every punted frame is a chance to kick, and the fast task runs as soon as it is queued - straight
 * after the run during which it was kicked, as the task queue's thread runs it.
 */
static void
sim_window(int span, int per_tick, int makes_per_tick, struct pace *p)
{
	int end, t0, last_end, gap = NPUFLOW_FAST_GAP;
	uint64_t tries0;

	reset();
	memset(p, 0, sizeof(*p));
	p->rest_least = -1;
	SC.fast_make_log2 = 0;
	sim = 1;
	sim_per_tick = per_tick;
	sim_makes_per_tick = makes_per_tick;
	sim_mk = 0;
	sim_port = 1000;
	end = ticks + span;
	last_end = SC.fast_last;
	while (ticks < end) {
		if (queued_task) {
			t0 = ticks;
			tries0 = SC.fast_make_tries;
			task();
			if (SC.fast_make_tries != tries0) {
				p->make_runs++;
				p->busy += ticks - t0;
				if (ticks - t0 > p->longest)
					p->longest = ticks - t0;
				if (p->rest_least < 0 || t0 - last_end < p->rest_least)
					p->rest_least = t0 - last_end;
				if (t0 - last_end < gap)
					p->too_soon++;
			}
			last_end = ticks;
		} else
			sim_tick();
	}
	sim = 0;
	p->runs = SC.fast_runs;
	p->made = SC.fast_made;
}

static void
test_the_pace(void)
{
	static const int cost[] = { 0, 1, 2, 4, 8, 16 };
	struct pace p;
	uint64_t most_runs, most_make_runs, most_made;
	unsigned i;
	int span = 2000, gap = NPUFLOW_FAST_GAP;
	char what[300];

	/*
	 * status.py's ceiling: a run that makes a hundredth after the last run's end at the soonest,
	 * sixteen a run, the second's 8,000 never reached. A run kicked during one that makes may start
	 * straight after it, so the runs of every kind are two a hundredth at most.
	 */
	most_make_runs = (uint64_t)span / gap + 1;
	most_made = most_make_runs * NPUFLOW_FAST_MAKE_PER_RUN;
	most_runs = 2 * most_make_runs;
	for (i = 0; i < sizeof(cost) / sizeof(cost[0]); i++) {
		sim_window(span, 3, cost[i], &p);
		snprintf(what, sizeof(what), "makes a tick every %d: %ju runs, %d of them making, %ju made in %d "
		    "ticks (at most %ju runs that make and %ju made); the makes' runs took %d ticks, the longest "
		    "%d, the least rest before one %d", cost[i], (uintmax_t)p.runs, p.make_runs, (uintmax_t)p.made,
		    span, (uintmax_t)most_make_runs, (uintmax_t)most_made, p.busy, p.longest, p.rest_least);
		CHECK(p.make_runs > 2 && (uint64_t)p.make_runs <= most_make_runs && p.runs <= most_runs &&
		    p.made <= most_made, what);
		CHECK(p.too_soon == 0 && p.rest_least >= gap,
		    "no run that makes begins within a hundredth of the last run's end");
		/* each run that makes rests a hundredth first: rests and runs together fit in the window */
		CHECK((uint64_t)p.make_runs * gap + p.busy <= (uint64_t)span + p.longest + gap,
		    "the control channel rests a hundredth for every run that makes, however long the runs take");
		/* the first runs find the queue still filling; every one after takes its sixteen */
		CHECK(p.made <= (uint64_t)p.make_runs * NPUFLOW_FAST_MAKE_PER_RUN &&
		    p.made >= (uint64_t)(p.make_runs - 2) * NPUFLOW_FAST_MAKE_PER_RUN,
		    "a run takes flow.fast_make_per_run while the queue holds that many");
		CHECK(SC.fast_make_spent == 0, "the pace binds before flow.fast_make_per_sec's 8,000");
		if (cost[i] == 0)
			CHECK(p.runs + 1 >= (uint64_t)span / gap && p.runs <= (uint64_t)span / gap + 1 &&
			    p.runs == (uint64_t)p.make_runs, "runs that take no time: one a hundredth, each making");
		if (cost[i] > 0) {
			CHECK(p.runs > (uint64_t)p.make_runs,
			    "runs that take time: a frame during one queues the next straight after it, which "
			    "makes nothing");
			CHECK(p.longest >= NPUFLOW_FAST_MAKE_PER_RUN / cost[i] &&
			    (uint64_t)p.make_runs <= (uint64_t)span / (gap + NPUFLOW_FAST_MAKE_PER_RUN / cost[i]) + 2,
			    "and the longer a run takes, the fewer runs make: one each run's length and a "
			    "hundredth, the first two finding the queue still filling");
		}
		CHECK(letgo_runs == 0, "and no let-go pass for any of them");
		printf("pace: %s\n", what);
	}
}

int
main(void)
{
	test_when_it_asks();
	test_what_it_does_not_ask_for();
	test_a_run_makes();
	test_a_refusal_is_the_sweeps();
	test_the_budgets();
	test_a_full_table_and_a_silent_channel();
	test_switched_off();
	test_the_rest();
	test_the_sweep_stopped();
	test_through_the_receive_path();
	test_the_pace();
	printf("%d failures\n", failures);
	return (failures != 0);
}
"""

CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
cut = [function(n) for n in ('npuflow_fm_held', 'npuflow_fm_hold', 'npuflow_fast_refill', 'npuflow_fast_drop',
                             'npuflow_fast_ask', 'npuflow_cand_push', 'npuflow_fast_make', 'npuflow_fast')]
check('the asking, the receive path\'s push, the run and the fast task are cut out of npuflow.c', all(cut))
if CC is None:
    print('skip the asking and the run compiled: no C compiler here')
elif all(cut):
    defines = '\n'.join(define(n) for n in ('NPUFLOW_FAST_MAKE_LOG2', 'NPUFLOW_FAST_MAKE_PER_RUN',
                                             'NPUFLOW_FAST_MAKE_PER_SEC', 'NPUFLOW_FAST_MAKE_QLEN',
                                             'NPUFLOW_FAST_GAP'))
    asserts = '\n'.join(re.findall(r'^CTASSERT\(NPUFLOW_CAND_MAX.*$', RAW, re.M))
    harness = (STANDINS.replace('@DEFINES@', defines) + asserts + '\n#line 1 "npuflow.c, cut"\n' +
               '\n'.join(cut) + HARNESS)
    with tempfile.TemporaryDirectory() as tmp:
        c_file = os.path.join(tmp, 't.c')
        exe = os.path.join(tmp, 't')
        with open(c_file, 'w', encoding='utf-8', newline='\n') as f:
            f.write(harness)
        built = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Wno-unused-parameter',
                                '-Wno-unused-function', '-Werror', '-o', exe, c_file],
                               capture_output=True, text=True)
        check('the cut-out code compiles with every warning fatal', built.returncode == 0,
              built.stderr.strip())
        if built.returncode == 0:
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
            for line in ran.stdout.splitlines():
                if line.startswith('FAIL'):
                    print(line)
                elif line.startswith('pace: '):
                    print('     ' + line)
            check('the cut-out code does what it says', ran.returncode == 0 and '0 failures' in ran.stdout,
                  ran.stdout.strip().splitlines()[-1] if ran.stdout.strip() else ran.stderr.strip())


def tree(values):
    status.sysctl = lambda name: values.get(name)
    status.sysctl_int = lambda name: int(values[name]) if name in values else None


DEFAULTS = {'kern.hz': '1000', 'dev.npuep.0.flow.make_per_sweep': '256', 'dev.npuep.0.flow.period': '1000',
            'dev.npuep.0.flow.fast_make': '1', 'dev.npuep.0.flow.fast_make_per_run': '16',
            'dev.npuep.0.flow.fast_make_per_sec': '8000'}


def made_at_most(**changed):
    """status.npuep_made_at_most() on the driver's defaults, with the leaves named changed (None removes
    one): flow_fast_make_per_run=... is dev.npuep.0.flow.fast_make_per_run, kern_hz=... is kern.hz."""
    values = dict(DEFAULTS)
    for key, value in changed.items():
        name = 'kern.hz' if key == 'kern_hz' else 'dev.npuep.0.' + key.replace('flow_', 'flow.', 1)
        if value is None:
            values.pop(name, None)
        else:
            values[name] = str(value)
    tree(values)
    return status.npuep_made_at_most()


# The ceiling the code has: sixteen a run, a hundred runs that make a second - 1,600 - and the sweep's 256;
# not the 8,000 of flow.fast_make_per_sec, which the runs reach only above eighty a run.
for what, changed, want in (
        ('the defaults: the sweep\'s 256 and the runs\' 1,600, a second', {}, (1856, 'second')),
        ('forty a run: 4,000', {'flow_fast_make_per_run': 40}, (4256, 'second')),
        ('eighty a run is the most the pace allows under the second\'s 8,000',
         {'flow_fast_make_per_run': 80}, (8256, 'second')),
        ('above eighty a run, flow.fast_make_per_sec binds', {'flow_fast_make_per_run': 100}, (8256, 'second')),
        ('a run of 0 is one, as the run takes it', {'flow_fast_make_per_run': 0}, (356, 'second')),
        ('a run is 256 at most, as the run takes it',
         {'flow_fast_make_per_run': 1000, 'flow_fast_make_per_sec': 100000}, (25856, 'second')),
        ('a lower second\'s figure binds below the pace', {'flow_fast_make_per_sec': 1000}, (1256, 'second')),
        ('a sweep every half second makes twice the sweep\'s', {'flow_period': 500}, (2112, 'second')),
        ('kern.hz 100: a hundredth is one tick, the same 100 runs', {'kern_hz': 100, 'flow_period': 100},
         (1856, 'second')),
        ('flow.fast_make 0: the sweep\'s alone', {'flow_fast_make': 0}, (256, 'sweep')),
        ('flow.period 0: nothing made between sweeps', {'flow_period': 0}, (256, 'sweep')),
        ('a driver without flow.fast_make: the sweep\'s alone',
         {'flow_fast_make': None, 'flow_fast_make_per_run': None, 'flow_fast_make_per_sec': None},
         (256, 'sweep')),
        ('no driver: nothing', {'flow_make_per_sweep': None, 'flow_fast_make': None, 'flow_period': None,
                                'flow_fast_make_per_run': None, 'flow_fast_make_per_sec': None},
         (None, 'sweep'))):
    got = made_at_most(**changed)
    check(f'status: {what}', got == want, f'{got}, not {want}')

sys.exit(1 if failures else 0)
