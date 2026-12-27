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
"""The XGS 87 to 138's driver when its poll is held up, and the receive thread that held it.

The poll (npugiu_tick) runs in the kernel's clock thread, one step under the receive thread's priority.
Under the load of a soak the receive thread kept its CPU for 23 to 54 s and the poll with it: the
inspector's frames stood still, and the heartbeat took the fast path as stopped, and once the coprocessor
as gone, for a silence nobody had broken. So the thread stands aside once a tick (npugiu_rx_yield), and a
silence is counted from what was asked (npugiu_hb_judge). It stands aside for the clock thread wherever
the scheduler has put that one back to: one step back it still waited, 12 to 20 s.

npugiu_hb_judge, npugiu_hb_answer, npugiu_hb_tick and npugiu_rx_yield are cut out of
contrib/npuep/npugiu.c, compiled with stand-ins for the kernel, every warning fatal, and run against a
clock of the test's own: a poll each millisecond, a fast path that takes a beat or does not, a queue with
room or without. A fast path that really stops is still said late, stopped and gone at the moments it
always was.

NPUGIU_C names another npugiu.c to cut from - one with a fix taken out, to see it fail.

    python3 tools/test-poll-held.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUGIU = os.environ.get('NPUGIU_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npugiu.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

HARNESS = r'''
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef int64_t sbintime_t;
#define SBT_1MS 1000000LL
#define sbttoms(t) ((t) / SBT_1MS)
#define sbttous(t) ((t) / 1000)
#define mtx_assert(m, w) ((void)(m))
#define MA_OWNED 0
#define PI_NET 1
#define PI_SOFTCLOCK 2
#define PRI_MAX_ITHD 7
#define RQ_PPQ 1
struct mtx { int m; };
struct fac { void *dev; };
@STATES@
@PERIOD@
struct npugiu_softc {
	struct mtx mtx;
	struct fac fac;
	int datapath, rx_yield_at;
	@FIELDS@
};

static sbintime_t clk;
static int stopped, full, gone;
static int ticks, curthread;
static int clock_pri = PI_SOFTCLOCK, clock_ran;	/* the kernel's clock thread, waiting for this CPU */
static char trace[4096];

static void
say(const char *fmt, ...)
{
	va_list ap;
	size_t n = strlen(trace);

	va_start(ap, fmt);
	vsnprintf(trace + n, sizeof(trace) - n, fmt, ap);
	va_end(ap);
}

#define device_printf(d, ...) do { (void)(d); say("%lld ", (long long)(clk / 1000 / SBT_1MS)); say(__VA_ARGS__); } while (0)
static sbintime_t sbinuptime(void) { return (clk); }
static void npuep_set_gone(const char *why) { if (!gone) say("%lld gone: %s\n", (long long)(clk / 1000 / SBT_1MS), why); gone = 1; }
static int npugiu_hb_taken(struct npugiu_softc *sc) { (void)sc; return (!stopped); }
static int npugiu_hb_send(struct npugiu_softc *sc) { (void)sc; return (full ? 55 : 0); }
static void kern_yield(int prio) { say("yield %d at %d\n", prio, ticks); clock_ran = clock_pri <= prio; }
static void thread_lock(int td) { (void)td; say("lock\n"); }
static void thread_unlock(int td) { (void)td; say("unlock\n"); }
static void sched_prio(int td, int prio) { (void)td; say("prio %d\n", prio); }

@FUNCTIONS@

static struct npugiu_softc sc;

static void
begin(const char *name)
{
	memset(&sc, 0, sizeof(sc));
	sc.datapath = sc.hb_on = 1;
	sc.hb_period_ms = 5000;
	sc.hb_late_ms = 15000;
	sc.hb_dead_ms = 30000;
	sc.hb_gone_ms = 50000;
	clk = 100000 * SBT_1MS;
	stopped = full = gone = 0;
	trace[0] = '\0';
	printf("== %s\n", name);
}

/* the poll, each millisecond, for so many seconds */
static void
polls(int seconds)
{
	int i;

	for (i = 0; i < seconds * 1000; i++) {
		clk += SBT_1MS;
		npugiu_hb_tick(&sc);
	}
}

/* the poll held up for so many seconds: the clock goes on, nothing is looked at */
static void
held(int seconds)
{
	clk += seconds * 1000 * SBT_1MS;
}

/* the clock thread has used a whole slice: sched_clock()'s way with an interrupt's thread */
static void
slice(void)
{
	if (clock_pri + RQ_PPQ < PRI_MAX_ITHD)
		clock_pri += RQ_PPQ;
}

static void
end(void)
{
	printf("%ssent %llu answered %llu lates %llu deaths %llu revivals %llu gone %d\n", trace,
		(unsigned long long)sc.hb_sent, (unsigned long long)sc.hb_answered, (unsigned long long)sc.hb_lates,
		(unsigned long long)sc.hb_deaths, (unsigned long long)sc.hb_revivals, gone);
}

int
main(void)
{
	int i;

	begin("works");
	polls(60);
	end();
	for (i = 20; i <= 200; i += 45) {
		begin("held after an answer");
		polls(8);
		held(i);
		polls(20);
		end();
	}
	begin("held with a beat out, taken meanwhile");
	polls(6);
	stopped = 1;
	polls(5);
	held(120);
	stopped = 0;
	polls(20);
	end();
	begin("held, then stopped");
	polls(8);
	held(100);
	stopped = 1;
	polls(70);
	end();
	begin("held, then no room for a beat");
	polls(8);
	held(100);
	full = 1;
	polls(5);
	full = 0;
	polls(20);
	end();
	begin("stops");
	polls(8);
	stopped = 1;
	polls(70);
	end();
	begin("stops with its queue full");
	polls(8);
	stopped = full = 1;
	polls(70);
	end();
	begin("stops and comes back");
	polls(8);
	stopped = 1;
	polls(40);
	stopped = 0;
	polls(20);
	end();
	begin("never answers");
	stopped = 1;
	polls(70);
	end();
	begin("queue full for a beat");
	polls(8);
	full = 1;
	polls(5);
	full = 0;
	polls(20);
	end();

	begin("yields");
	for (ticks = 7; ticks < 10; ticks++) {
		npugiu_rx_yield(&sc);
		npugiu_rx_yield(&sc);
	}
	printf("%s", trace);
	begin("the clock thread's turn");
	for (i = 0; i < 8; i++, ticks++, slice()) {
		clock_ran = 0;
		npugiu_rx_yield(&sc);
		printf("at %d: %s\n", clock_pri, clock_ran ? "runs" : "waits");
	}
	return (0);
}
'''

LATE = '%d heartbeat: no answer from the fast path for %d s'
DEAD = '%d heartbeat: the fast path has not answered for %d s - taken as stopped'
GONE = '%d gone: its fast path stopped answering the heartbeat'
FIRST = '100 heartbeat: the fast path answers, in 1000 us'


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    m = re.search(r'^static [\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else ''


def one(pattern, text, flags=re.M):
    m = re.search(pattern, text, flags)
    return m.group(0) if m else ''


@unittest.skipIf(CC is None, 'no C compiler')
class ThePoll(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = read(NPUGIU)
        names = ('npugiu_hb_judge', 'npugiu_hb_answer', 'npugiu_hb_tick', 'npugiu_rx_yield')
        functions = [function(text, n) for n in names]
        missing = [n for n, f in zip(names, functions) if not f]
        if missing:
            raise AssertionError('npugiu.c has not %s' % ', '.join(missing))
        states = ''.join(re.findall(r'^#define\s+NPUGIU_HB_(?:OFF|WAITING|ALIVE|LATE|DEAD)\b.*\n', text, re.M))
        source = HARNESS.replace('@STATES@', states or one(r'^enum \{[^}]*NPUGIU_HB_OFF.*?\};\n', text, re.S | re.M))
        source = source.replace('@PERIOD@', one(r'^#define\s+NPUGIU_HB_PERIOD_MIN_MS.*\n', text))
        source = source.replace('@FIELDS@', ''.join(re.findall(r'^\t(?:int|uint32_t|uint64_t|sbintime_t)\t+ hb_.*?;', text, re.M)))
        source = source.replace('@FUNCTIONS@', '\n'.join(functions))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'held.c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(source)
            built = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                                   capture_output=True, text=True, check=False)
            if built.returncode:
                raise AssertionError(built.stderr)
            said = subprocess.run([path[:-2]], capture_output=True, text=True, check=True).stdout
        cls.said = {}
        for part in said.split('== ')[1:]:
            name, _, rest = part.partition('\n')
            cls.said.setdefault(name, []).append(rest.splitlines())

    def test_a_fast_path_that_works_is_never_doubted(self):
        self.assertEqual(self.said['works'], [[FIRST, 'sent 12 answered 12 lates 0 deaths 0 revivals 0 gone 0']])

    def test_a_poll_held_up_is_not_the_fast_paths_silence(self):
        runs = self.said['held after an answer']
        self.assertEqual(len(runs), 5)			# held for 20, 65, 110, 155 and 200 s
        for said in runs:
            self.assertEqual(said, [FIRST, 'sent 6 answered 6 lates 0 deaths 0 revivals 0 gone 0'])

    def test_a_beat_taken_while_the_poll_was_held_is_its_answer(self):
        self.assertEqual(self.said['held with a beat out, taken meanwhile'],
                         [[FIRST, 'sent 7 answered 7 lates 0 deaths 0 revivals 0 gone 0']])

    def test_a_fast_path_that_stopped_meanwhile_is_still_found(self):
        self.assertEqual(self.said['held, then stopped'], [[
            FIRST, LATE % (218, 15), DEAD % (233, 30), GONE % 253,
            'sent 3 answered 2 lates 1 deaths 1 revivals 0 gone 1']])

    def test_a_fast_path_that_stops_is_said_when_it_always_was(self):
        self.assertEqual(self.said['stops'], [[
            FIRST, LATE % (125, 19), DEAD % (140, 34), GONE % 160,
            'sent 3 answered 2 lates 1 deaths 1 revivals 0 gone 1']])

    def test_a_beat_that_finds_no_room_was_asked_too(self):
        self.assertEqual(self.said['stops with its queue full'], [[
            FIRST, LATE % (125, 19), DEAD % (140, 34), GONE % 160,
            'sent 2 answered 2 lates 1 deaths 1 revivals 0 gone 1']])
        self.assertEqual(self.said['queue full for a beat'],
                         [[FIRST, 'sent 6 answered 6 lates 0 deaths 0 revivals 0 gone 0']])

    def test_no_room_after_a_poll_held_up_is_no_silence_either(self):
        self.assertEqual(self.said['held, then no room for a beat'],
                         [[FIRST, 'sent 6 answered 6 lates 0 deaths 0 revivals 0 gone 0']])

    def test_a_fast_path_that_comes_back_is_said(self):
        self.assertEqual(self.said['stops and comes back'], [[
            FIRST, LATE % (125, 19), DEAD % (140, 34),
            '148 heartbeat: the fast path answers again, after 42 s without an answer',
            'sent 7 answered 7 lates 1 deaths 1 revivals 1 gone 0']])

    def test_one_that_never_answers_is_said_from_the_beginning(self):
        self.assertEqual(self.said['never answers'], [[
            LATE % (115, 15), DEAD % (130, 30), GONE % 150,
            'sent 1 answered 0 lates 1 deaths 1 revivals 0 gone 1']])

    def test_the_receive_thread_stands_aside_once_a_tick(self):
        aside = ['yield 7 at %d', 'lock', 'prio 1', 'unlock']
        self.assertEqual(self.said['yields'], [[line % t if '%' in line else line for t in (7, 8, 9) for line in aside]])

    def test_the_clock_thread_runs_however_far_the_scheduler_put_it_back(self):
        self.assertEqual(self.said["the clock thread's turn"], [['at %d: runs' % p for p in (2, 3, 4, 5, 6, 6, 6, 6)]])


class TheReceiveThread(unittest.TestCase):
    def test_it_stands_aside_after_every_pass_with_nothing_held(self):
        body = function(read(NPUGIU), 'npugiu_rx_task')
        self.assertTrue(body.rstrip().endswith('npugiu_rx_yield(sc);\n}'), 'not the last thing of a pass')
        self.assertEqual(body.count('GIU_LOCK(sc)'), body.count('GIU_UNLOCK(sc)'))
        self.assertLess(body.index('GIU_UNLOCK(sc)'), body.index('npugiu_rx_yield(sc)'))
        self.assertNotIn('return', body)


if __name__ == '__main__':
    unittest.main()
