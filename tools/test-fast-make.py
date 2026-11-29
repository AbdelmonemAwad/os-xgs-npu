#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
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
- the sweep clearing the held slots, still making on its own, and staying one second;
- the knobs and counters registered with the defaults the XGS 3300's driver has;

Then the asking and the run themselves - npuflow_fast_ask, npuflow_fast_make and their helpers, cut out
of npuflow.c - are compiled with stand-ins for the rest of the driver, every warning fatal, and run: when
a tuple is asked for, what a run makes and spends, what a refusal holds, a full table, a switched-off
setting, and the flow lock let go around each make. And scripts/xgs/status.py is held to the most
connections the driver makes now, from a made-up sysctl tree.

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

ask = squash(body(src, 'npuflow_fast_ask'))
check('npuflow_fast_ask is defined', bool(ask))
for what, needle in (
        ('asks nothing with flow.fast_make 0', 'sc->fast_make == 0'),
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

fast = squash(body(src, 'npuflow_fast'))
check('npuflow_fast runs the let-go pass only when it was asked for',
      'if (atomic_readandclear_int(&sc->fast_letgo) != 0) npuflow_letgo(sc);' in fast)
check('npuflow_fast runs the makes between sweeps', 'npuflow_fast_make(sc);' in fast)

run = squash(body(src, 'npuflow_fast_make'))
check('npuflow_fast_make is defined', bool(run))
for what, needle in (
        ('lets the queue go with flow.fast_make 0', 'if (sc->fast_make == 0 || sc->conn == NULL) { npuflow_fast_drop(sc, 0);'),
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
struct npuep_flow_cand {
	struct npuep_pf_tuple tuple;
	uint32_t id, frames, fm_run;
	uint8_t closing, nm_port, fm_due;
	int hold_until;
};
struct npuflow_conn { struct npuep_pf_tuple tuple[2]; };
@DEFINES@
struct npuflow_softc {
	struct npuflow_conn *conn;
	struct npuep_flow_cand cand[NPUFLOW_CAND_MAX];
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
/* The rest of the driver, as far as these reach: the table, the make and its time. */
static struct npuflow_conn TABLE[1];
static int in_table = -1, make_err, makes, made_marks;
static uint32_t made_ids[64];
static int
npuflow_conn_find(struct npuflow_softc *sc, const struct npuep_pf_tuple *t)
{
	(void)sc;
	CHECK(locked, "the table searched without the flow lock");
	return (in_table >= 0 && t->sport == (uint16_t)in_table ? 0 : -1);
}
static int
npuflow_make(struct npuflow_softc *sc, uint32_t id, int slot, void *sb)
{
	CHECK(!locked, "a make called with the flow lock held - it sleeps in a command");
	CHECK(sc->cand[slot].id == id, "the make named the candidate it was given");
	CHECK(sb == NULL, "a make between sweeps writes no answer");
	if (makes < 64)
		made_ids[makes] = id;
	makes++;
	if (make_err == 0) {
		in_table = sc->cand[slot].tuple.sport;
		TABLE[0].tuple[0] = sc->cand[slot].tuple;
	}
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
"""

HARNESS = r"""
static struct npuflow_softc SC;

static void
reset(void)
{
	memset(&SC, 0, sizeof(SC));
	SC.conn = TABLE;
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

static void
run(void)
{
	npuflow_fast_make(&SC);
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
	printf("%d failures\n", failures);
	return (failures != 0);
}
"""

CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
cut = [function(n) for n in ('npuflow_fm_held', 'npuflow_fm_hold', 'npuflow_fast_refill', 'npuflow_fast_drop',
                             'npuflow_fast_ask', 'npuflow_fast_make')]
check('the asking and the run are cut out of npuflow.c', all(cut))
if CC is None:
    print('skip the asking and the run compiled: no C compiler here')
elif all(cut):
    defines = '\n'.join(define(n) for n in ('NPUFLOW_FAST_MAKE_LOG2', 'NPUFLOW_FAST_MAKE_PER_RUN',
                                             'NPUFLOW_FAST_MAKE_PER_SEC', 'NPUFLOW_FAST_MAKE_QLEN'))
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
        check('the asking and the run compile with every warning fatal', built.returncode == 0,
              built.stderr.strip())
        if built.returncode == 0:
            ran = subprocess.run([exe], capture_output=True, text=True, timeout=60)
            for line in ran.stdout.splitlines():
                if line.startswith('FAIL'):
                    print(line)
            check('the asking and the run do what they say', ran.returncode == 0 and '0 failures' in ran.stdout,
                  ran.stdout.strip().splitlines()[-1] if ran.stdout.strip() else ran.stderr.strip())


def tree(values):
    status.sysctl = lambda name: values.get(name)
    status.sysctl_int = lambda name: int(values[name]) if name in values else None


tree({'dev.npuep.0.flow.make_per_sweep': '256', 'dev.npuep.0.flow.fast_make': '1',
      'dev.npuep.0.flow.fast_make_per_sec': '8000'})
check('status: the sweep\'s and the second\'s makes, a second', status.npuep_made_at_most(), (8256, 'second'))
tree({'dev.npuep.0.flow.make_per_sweep': '256', 'dev.npuep.0.flow.fast_make': '0',
      'dev.npuep.0.flow.fast_make_per_sec': '8000'})
check('status: flow.fast_make 0, the sweep\'s alone', status.npuep_made_at_most(), (256, 'sweep'))
tree({'dev.npuep.0.flow.make_per_sweep': '256'})
check('status: a driver without it, the sweep\'s alone', status.npuep_made_at_most(), (256, 'sweep'))
tree({})
check('status: no driver, nothing', status.npuep_made_at_most(), (None, 'sweep'))

sys.exit(1 if failures else 0)
