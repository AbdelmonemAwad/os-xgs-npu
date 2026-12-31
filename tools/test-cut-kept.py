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
"""A connection is kept as cut only where the coprocessor stops it, and its end is not said on the console.

With XGS: Settings "Cut in hardware" a connection a block list names is given the verdict DROP on the
coprocessor, and the driver keeps it there after pf has let it go, so that its frames go on dying there.
Two kinds of connection never ask for the verdict: a tunnel's, and one made while the setting was off. Kept
the same way, they went on being forwarded for as long as their sender sent (measured 2026-12-28). So does
one that was stopped, once the setting is turned off; and a connection the fast path gave back because its
sender sends the same segment again and again was put back in place with the verdict that forwards.

And octep_conn_probe said the end of a connection by device_printf, once a second, with the lock held that
every receive ring waits for: 37 ms for each line on a serial console of 38,400 baud (#1380).

The functions are cut out of both drivers and compiled with stand-ins for the kernel, every warning fatal.

Regression tests for: #1522

    python3 tools/test-cut-kept.py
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
RPC = read('contrib/octep/octep_rpc.c')
NPUEP_H = read('contrib/npuep/npuep.h')
FLOW_H = read('contrib/npuep/npuflow.h')
FLOW = read('contrib/npuep/npuflow.c')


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


def struct_of(text, name, code):
    """The structure with only those of its fields the code names, each declared as it is there."""
    body = struct(text, name)
    lines = [one(r'^\t[A-Za-z][^;/*\n]*?[\s*]%s(?:\[[^\n;]*\])?[;,]' % re.escape(f), body, name + '.' + f)
             for f in sorted(set(re.findall(r'\bsc->(\w+)', code)))]
    return 'struct %s {\n%s\n};\n' % (name, '\n'.join(re.sub(r',$', ';', line) for line in lines))


def defines(text, prefix):
    """Every constant of the file that begins so: what stands unused in one is not looked at."""
    lines = []
    for m in re.finditer(r'^#[ \t]*define[ \t]+%s\w+(?:\([^)]*\))?[ \t].*?(?<!\\)$' % prefix, text, re.S | re.M):
        lines.append(re.sub(r'/\*.*', '', m.group(0), flags=re.S) if '/*' in m.group(0) else m.group(0))
    return '\n'.join(lines) + '\n'


KERNEL = r'''
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <sys/types.h>
#undef	__unused
#define	__unused	__attribute__((unused))
struct mtx { int held; };
struct sx { int held; };
struct sysctl_oid;
struct sysctl_req { int *newptr; const char *text; };
typedef void *device_t;
#define	SYSCTL_HANDLER_ARGS	struct sysctl_oid *oidp __unused, void *arg1, intmax_t arg2 __unused, \
		struct sysctl_req *req
#define	EJUSTRETURN	(-2)
#define	MA_OWNED	1
#define	CHECK(c, what)	do { if (!(c)) { printf("line %d: %s\n", __LINE__, what); wrong = 1; } } while (0)
static int wrong;
static int ticks __unused = 100000;
static const int hz __unused = 1000;
static time_t time_uptime = 100;
#define	mtx_assert(m, how)	CHECK((m)->held == (how), "the lock is not held")
#define	mtx_lock(m)		((m)->held = 1)
#define	mtx_unlock(m)		((m)->held = 0)
static inline int imin(int a, int b) { return (a < b ? a : b); }
static inline int imax(int a, int b) { return (a > b ? a : b); }
static int
sysctl_handle_string(struct sysctl_oid *oidp __unused, char *val, size_t len, struct sysctl_req *req)
{

	if (req->newptr != NULL)
		snprintf(val, len, "%s", req->text);
	return (0);
}
#define	LOG_NOTICE	5
#define	device_get_nameunit(dev)	((void)(dev), "octep0")
static char said[400];
static int lines;
static void __attribute__((format(printf, 2, 3)))
log(int pri, const char *fmt, ...)
{
	va_list ap;

	CHECK(pri == LOG_NOTICE, "its level");
	va_start(ap, fmt);
	vsnprintf(said, sizeof(said), fmt, ap);
	va_end(ap);
	lines++;
}
static struct timeval clock_now = { .tv_sec = 1000 };
static int
ratecheck(struct timeval *last, const struct timeval *every)
{

	if (last->tv_sec != 0 && clock_now.tv_sec - last->tv_sec < every->tv_sec)
		return (0);
	*last = clock_now;
	return (1);
}
'''

OCTEP = r'''
static struct octep_softc SC;
static struct octep_conn table[4];
static int posted, verdict, taken_out, wants;
static uint32_t far_state, far_rev, far_retrans;
static int octep_rpc_post_write(struct octep_softc *sc __unused) { posted++; return (0); }
static int octep_rpc_conn_verdict(struct octep_softc *sc __unused, const struct octep_conn *c __unused, uint32_t v)
{ verdict = (int)v; return (0); }
static int octep_ips_wanted(const struct octep_softc *sc __unused, const struct octep_conn *c __unused)
{ return (wants); }
static int octep_rpc_conn_read(struct octep_softc *sc __unused, uint32_t idx __unused, uint32_t *state, uint32_t *rev,
    uint32_t *retrans)
{ *state = far_state; *rev = far_rev; *retrans = far_retrans; return (0); }
static int octep_netmap_out(struct octep_softc *sc __unused, struct octep_conn *c __unused, void *why __unused)
{ return (0); }
static int octep_ips_unread(struct octep_softc *sc __unused) { return (0); }
static int octep_conn_long(struct octep_softc *sc __unused, struct octep_conn *c __unused) { return (0); }
static int octep_cand_keep(struct octep_softc *sc __unused, const struct octep_pf_tuple *t __unused, int a __unused,
    int b __unused, int c __unused, int d __unused) { return (0); }
static int octep_lu_listed(struct octep_softc *sc __unused, uint16_t uid __unused) { return (1); }
static int octep_tcp_segs(struct octep_softc *sc __unused, const struct octep_pf_tuple *t __unused,
    const uint8_t *scale __unused, uint8_t *tcp __unused, char *why __unused, size_t len __unused, int from __unused,
    int both __unused) { return (0); }
static int octep_rpc_conn_reclaim(struct octep_softc *sc __unused, const struct octep_conn *c __unused,
    uint8_t *seq __unused) { return (0); }
static void octep_tcp_rearm(uint8_t *tcp __unused, const uint8_t *seq __unused) { }
#define	le32dec(p)	((void)(p), 0u)
#define	le32enc(p, v)	((void)(p), (void)(v))
struct octep_tcp_seg;
static int octep_rpc_conn_tcp_state(struct octep_softc *sc __unused, uint32_t idx __unused, uint16_t rev __unused,
    uint8_t *seq __unused) { return (0); }
static int octep_tcp_numbers(struct octep_softc *sc __unused, struct octep_conn *c __unused,
    const struct octep_pf_tuple *t __unused, const struct octep_tcp_seg *s __unused, uint8_t *seq __unused)
{ return (-1); }
static void octep_ips_mark(struct octep_softc *sc __unused, struct octep_conn *c __unused) { }
static void octep_ipsec_backoff_put(struct octep_softc *sc __unused, const struct octep_pf_tuple *t __unused) { }
static int octep_conn_takeout(struct octep_softc *sc __unused, struct octep_conn *c, int how __unused)
{ c->used = 0; taken_out++; return (0); }
static void octep_hold_put(struct octep_softc *sc __unused, const struct octep_pf_tuple *t __unused) { }
'''

OCTEP_STEPS = r'''
/* What the sweep does with connection i: 1 it keeps it although pf has let it go, 0 it takes it out. */
static int
kept(struct octep_softc *sc, int i)
{
	int gone = 1, dropped;
	time_t drop_alive;

@TAKEN@
	do {
@KEPT@
		return (0);
	} while (0);
	return (1);
}

static const char *
write_verdict(const char *text)
{
	struct sysctl_req req = { &wrong, text };

	verdict = -1;
	octep_sysctl_dp_flow_verdict(NULL, &SC, 0, &req);
	CHECK(SC.mtx.held == 0, "the lock is let go");
	return (SC.dp_verdict_result);
}

/* A connection as octep_dp_flow_make leaves it: the directions of the mask programmed. */
static struct octep_conn *
made(int ipsec, uint32_t mask)
{
	struct octep_conn *c = &table[2];
	int d;

	memset(c, 0, sizeof(*c));
	c->used = 1;
	c->idx = 2;
	c->conn_rev = 7;
	c->ipsec = (uint8_t)ipsec;
	SC.mtx.held = 1;
	(void)octep_rpc_flow_create(&SC, c, mask);
	SC.mtx.held = 0;
	for (d = 0; d < 2; d++)
		if (mask & (1u << d))
			c->mf[d].state = OCTEP_MF_PROGRAMMED;
	return (c);
}

static void
attach(struct octep_conn *c, int d)
{

	SC.mtx.held = 1;
	(void)octep_rpc_mflow_set(&SC, c, d, OCTEP_MFLOW_STATE_ACTIVE);
	SC.mtx.held = 0;
	c->mf[d].state = OCTEP_MF_PROGRAMMED;
}

static int
probe(struct octep_conn *c, uint32_t state, uint32_t retrans)
{
	int r;

	far_state = state;
	far_rev = c->conn_rev;
	far_retrans = retrans;
	taken_out = posted = lines = 0;
	SC.mtx.held = 1;
	r = octep_conn_probe(&SC, c);
	SC.mtx.held = 0;
	return (r);
}

int
main(void)
{
	struct octep_conn *c;
	const char *t;

	SC.dp_conn = table;
	SC.dp_conn_cap = 4;
	SC.dp_revive = 1;

	/* an ordinary connection, the setting on: stopped there, and kept while its frames come */
	SC.dp_mflow_action = 2;
	c = made(0, 3);
	t = write_verdict("2 1 7");
	CHECK(verdict == 1 && strstr(t, "on the coprocessor") != NULL, "an ordinary connection takes the verdict");
	CHECK(c->dropped, "and is marked as stopped");
	CHECK(kept(&SC, 2), "and kept while its frames come");
	time_uptime += OCTEP_DROP_HOLD;
	CHECK(!kept(&SC, 2), "and goes once they have stopped");
	/* stopped, and the setting turned off: the fast path asks nobody any more */
	c->drop_alive = time_uptime;
	CHECK(kept(&SC, 2), "kept again");
	SC.dp_mflow_action = 1;
	CHECK(!kept(&SC, 2), "with the setting off a stopped one is not kept");
	CHECK(strstr(write_verdict("2 1 7"), "nothing changed") != NULL && verdict == -1, "nor given a verdict");
	/* made while it was off, and cut after it was turned on */
	c = made(0, 3);
	SC.dp_mflow_action = 2;
	t = write_verdict("2 1 7");
	CHECK(verdict == -1 && !c->dropped, "one made while the setting was off takes none");
	CHECK(strstr(t, "on the coprocessor") == NULL, "and is not counted as stopped (hwdrop.py)");
	c->dropped = 1;
	c->drop_alive = time_uptime;
	CHECK(!kept(&SC, 2), "and is never kept");
	/* one direction made while it was off, the other after */
	SC.dp_mflow_action = 1;
	c = made(0, 1);
	SC.dp_mflow_action = 2;
	CHECK(strstr(write_verdict("2 1 7"), "nothing changed") != NULL, "one direction that does not ask");
	attach(c, 1);
	CHECK(c->mf[1].asks && !c->mf[0].asks, "each direction says for itself");
	CHECK(strstr(write_verdict("2 1 7"), "nothing changed") != NULL, "is one too many");
	attach(c, 0);
	(void)write_verdict("2 1 7");
	CHECK(verdict == 1, "and both ask once both were programmed again");
	/* only one direction there, and it asks: the other is with the host */
	c = made(0, 2);
	(void)write_verdict("2 1 7");
	CHECK(verdict == 1 && kept(&SC, 2), "half a connection that asks is stopped");
	/* a tunnel's */
	c = made(1, 1);
	t = write_verdict("2 1 7");
	CHECK(verdict == -1 && !c->dropped && strstr(t, "nothing changed") != NULL, "a tunnel's takes none");
	c->dropped = 1;
	c->drop_alive = time_uptime;
	CHECK(!kept(&SC, 2), "and is never kept");
	/* the write is still refused as before where it names another connection */
	c = made(0, 3);
	CHECK(strstr(write_verdict("2 1 6"), "is rev 7 now") != NULL && verdict == -1, "another revision");

	/* given back for the same segment again and again: put back in place */
	c = made(0, 3);
	CHECK(probe(c, OCTEP_CONN_RECLAIM_PENDING, OCTEP_CONN_MAX_RETRANS) == 0 && posted == 1 && !taken_out,
		"a connection given back so is put back");
	CHECK(c->mf[0].asks && c->mf[1].asks, "and its microflows are as they were");
	SC.dp_mflow_action = 1;
	(void)probe(c, OCTEP_CONN_RECLAIM_PENDING, OCTEP_CONN_MAX_RETRANS);
	CHECK(c->mf[0].asks && c->mf[1].asks, "whatever the setting is then: it programs none");
	SC.dp_mflow_action = 2;
	/* but not a cut one */
	(void)write_verdict("2 1 7");
	CHECK(c->dropped, "cut");
	CHECK(probe(c, OCTEP_CONN_RECLAIM_PENDING, OCTEP_CONN_MAX_RETRANS + 2) == EJUSTRETURN && posted == 0 &&
		taken_out == 1, "a cut one is taken out, and never sent with the verdict that forwards");

	/* what is said: never the ordinary end, any other once a minute, in the log */
	SC.dp_probe_last.tv_sec = 0;
	c = made(0, 3);
	c->closing = 1;
	(void)probe(c, OCTEP_CONN_RECLAIM_PENDING, 0);
	CHECK(taken_out == 1 && lines == 0 && SC.dp_flow_closing == 1, "an ended connection is counted and not said");
	c = made(0, 3);
	(void)probe(c, OCTEP_CONN_RECLAIMED, 0);
	CHECK(taken_out == 1 && lines == 1 && strncmp(said, "octep0: dp: connection 2 rev 7 ", 31) == 0,
		"one in another state is said, and by whom");
	clock_now.tv_sec += 59;
	c = made(0, 3);
	(void)probe(c, OCTEP_CONN_RECLAIMED, 0);
	CHECK(taken_out == 1 && lines == 0, "the next within a minute is not");
	clock_now.tv_sec += 1;
	c = made(0, 3);
	(void)probe(c, OCTEP_CONN_RECLAIMED, 0);
	CHECK(lines == 1, "and after it is");
	return (wrong);
}
'''

NPUEP = r'''
static struct npuflow_softc SC;
static struct npuflow_conn table[4];
static int verdict;
#define	FLOW_LOCK(sc)		mtx_lock(&(sc)->mtx)
#define	FLOW_UNLOCK(sc)		mtx_unlock(&(sc)->mtx)
#define	sx_xlock(s)		((s)->held = 1)
#define	sx_xunlock(s)		((s)->held = 0)
static int npuflow_conn_verdict(uint32_t ci __unused, uint32_t rev __unused, uint32_t v, int *rc)
{ verdict = (int)v; *rc = 0; return (0); }
'''

NPUEP_STEPS = r'''
static int
kept(struct npuflow_softc *sc, int i)
{
	time_t last = sc->conn[i].drop_alive;
	int held;

@HELD@
	return (held);
}

static const char *
write_verdict(const char *text)
{
	struct sysctl_req req = { &wrong, text };

	verdict = -1;
	npuflow_sysctl_verdict(NULL, &SC, 0, &req);
	CHECK(SC.mtx.held == 0 && SC.sx.held == 0, "both locks are let go");
	return (SC.verdict_result);
}

int
main(void)
{
	struct npuflow_conn *c = &table[2];

	SC.conn = table;
	SC.conn_cap = 4;
	c->used = 1;
	c->conn_rev = 7;
	c->asks = 1;
	SC.mflow_action = 2;
	CHECK(strstr(write_verdict("2 1 7"), "on the coprocessor") != NULL && verdict == 1 && c->dropped,
		"an ordinary connection takes the verdict");
	CHECK(kept(&SC, 2), "and is kept while its frames come");
	SC.mflow_action = 1;
	CHECK(!kept(&SC, 2), "with the setting off it is not");
	CHECK(strstr(write_verdict("2 1 7"), "nothing changed") != NULL && verdict == -1, "nor given a verdict");
	SC.mflow_action = 2;
	time_uptime += NPUFLOW_DROP_HOLD;
	CHECK(!kept(&SC, 2), "and goes once its frames have stopped");
	/* a tunnel's, or one made while the setting was off */
	c->asks = c->dropped = 0;
	CHECK(strstr(write_verdict("2 1 7"), "nothing changed") != NULL && verdict == -1 && !c->dropped,
		"one that does not ask takes none");
	c->dropped = 1;
	c->drop_alive = time_uptime;
	CHECK(!kept(&SC, 2), "and is never kept");
	CHECK(strstr(write_verdict("2 1 6"), "is rev 7 now") != NULL, "another revision, as before");
	return (wrong);
}
'''


def octep():
    names_dp = ('octep_conn_asks', 'octep_sysctl_dp_flow_verdict', 'octep_conn_probe')
    names_rpc = ('octep_rpc_stage_mflow', 'octep_rpc_flow_create', 'octep_rpc_mflow_set')
    ours = ''.join(function(RPC, n) for n in names_rpc) + ''.join(function(DP, n) for n in names_dp)
    sweep = function(DP, 'octep_flow_sweep')
    taken = one(r'\t\tdropped = [^;]*;\n\t\tdrop_alive = [^;]*;\n', sweep, 'what the sweep takes note of')
    kept = one(r'\t\tif \(gone && dropped && .*?\n\t\t\}\n', sweep, 'what it keeps')
    steps = OCTEP_STEPS.replace('@TAKEN@\n', taken).replace('@KEPT@\n', kept)
    code = ours + steps + 'sc->mtx sc->dp_conn_cap sc->dp_probe_last sc->dp_flow_closing sc->dp_verdict_result'
    say = one(r'^static const struct timeval octep_dp_say_every = [^;]*;\n', DP, 'how often a line is said')
    return ''.join([KERNEL, defines(HEADER, 'OCTEP_'), defines(DP, 'OCTEP_TAKEOUT_'), defines(DP, 'OCTEP_TCP_SEG_WAI'),
                    struct(HEADER, 'octep_pf_tuple'), struct(HEADER, 'octep_conn_nat'),
                    '#include "sfosnum.h"\n',
                    struct(HEADER, 'octep_conn_mf'), struct(HEADER, 'octep_conn'), struct(HEADER, 'octep_nhop_ent'),
                    struct_of(HEADER, 'octep_softc', code), say, OCTEP, ours, steps])


def npuep():
    names = ('npuflow_action', 'npuflow_conn_asks', 'npuflow_sysctl_verdict')
    ours = ''.join(function(FLOW, n) for n in names)
    held = one(r'\t\theld = [^;]*;\n', function(FLOW, 'npuflow_keepalive'), 'what the keepalive keeps')
    steps = NPUEP_STEPS.replace('@HELD@\n', held)
    code = ours + steps + 'sc->sx sc->mtx'
    return ''.join([KERNEL, defines(NPUEP_H, 'NPURPC_'), defines(FLOW_H, 'NPUFLOW_'), defines(FLOW, 'NPUFLOW_'),
                    struct(FLOW_H, 'npuep_pf_tuple'),
                    struct(FLOW, 'npuflow_conn'), struct_of(FLOW, 'npuflow_softc', code), NPUEP, ours, steps])


@unittest.skipUnless(CC, 'no C compiler here')
class CutKept(unittest.TestCase):

    def runs(self, program):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'cut.c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(program)
            built = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                                    '-fno-builtin-log', '-I', os.path.join(ROOT, 'contrib', 'octep'),
                                    '-o', path[:-2], path],
                                   capture_output=True, text=True, check=False)
            self.assertEqual(built.returncode, 0, built.stderr)
            done = subprocess.run([path[:-2]], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, ''), done.stdout)

    def test_the_octeon_tx(self):
        self.runs(octep())

    def test_the_armada(self):
        self.runs(npuep())


class WhereItStands(unittest.TestCase):

    def test_the_armada_notes_what_it_programmed(self):
        """One action for both microflows, and that one is what the connection remembers; a tunnel's is none."""
        make = function(FLOW, 'npuflow_make')
        self.assertEqual(len(re.findall(r'npuflow_put_mflow\([^;]*NPUFLOW_MFLOW_TO, 0, 0, action, dscp\[', make)), 2)
        self.assertEqual(make.count('npuflow_action(sc)'), 1)
        self.assertIn('sc->conn[ci].asks = (action == NPURPC_MFLOW_ACTION_IPS);', make)
        self.assertNotIn('asks', function(FLOW, 'npuflow_make_tunnel'))
        self.assertIn('c->asks = 0;', function(FLOW, 'npuflow_conn_alloc'))

    def test_the_armada_puts_no_cut_connection_back(self):
        revive = function(FLOW, 'npuflow_revive')
        self.assertLess(revive.index('|| sc->conn[ci].dropped) {'), revive.index('npurpc_send_posted('))

    def test_no_repeated_line_goes_to_the_console(self):
        """A line said again and again while traffic runs is said by log(), in both drivers."""
        for folder in ('contrib/octep', 'contrib/npuep'):
            for name in sorted(os.listdir(os.path.join(ROOT, folder))):
                if not name.endswith('.c'):
                    continue
                text = read(folder + '/' + name)
                self.assertNotIn('ppsratecheck(', text, name)
                for m in re.finditer(r'\bratecheck\(', text):
                    after = text[m.end():m.end() + 160]
                    self.assertRegex(after, r'\A[^;]*\)\)\n\s+log\(LOG_\w+, ', name)


if __name__ == '__main__':
    unittest.main()
