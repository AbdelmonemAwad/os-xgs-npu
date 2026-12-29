#!/usr/bin/env python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""The ARMADA driver with a coprocessor that comes up late, away from any appliance: the bring-up window
of contrib/npuep/npuep.c (NPUEP_BOOT_WAIT), its heartbeat from the handshake on, and the network agent's
and the command channel's waits past their own limits (npunwa.c, npurpc.c).

Regression tests for: #1450

#1432 (#1434): an owner's XGS 136 on vendor version 22 brought no front port up at any boot. The handshake
read 0x0b one second after the reset pulse, the GIU's thirty seconds for DEV_READY ran out, the network
agent's sixty and the command channel's 120 after them, and the coprocessor's software started only when
the driver was loaded again by hand - at that load's handshake. Now:

  - the heartbeat starts with the handshake, before any facility attaches; and inside the bring-up window
    - hw.npuep.boot_wait, six minutes from the attach, held to one to ten - it writes nothing while the
    control facility's cookie is not there, and gives HOST_INIT again, said once and counted, when it
    finds TRGT_INIT set and HOST_INIT not, until the GIU's datapath is up (npuep_bringup_done). Outside
    the window it writes HOST_ALIVE alone, as it always did;
  - npuep_coming_up is what a wait past its limit asks: 1 with config space answering and the control
    facility's cookie and TRGT_INIT there, 0 without, -1 - with no read of the coprocessor's memory -
    when config space does not answer;
  - the network agent is looked for past its sixty seconds, and the command channel's claim and open
    waited for past their 120, up to what was left of the window at their attach, while that says 1.

npuep_heartbeat, npuep_coming_up, npuep_boot_left and npuep_bringup_done are cut out of npuep.c with the
softc as npuep.c declares it, and compiled with stand-ins every warning fatal: a register file for the
control facility, config space's vendor word, a clock, a callout that only counts. npunwa_wait_more and
npurpc_wait_more are cut out the same way. The order inside npuep_attach and where the waits ask the two
helpers are read from the sources. The GIU's own wait is tools/test-giu-ready.py's.

NPUEP_C, NPUNWA_C and NPURPC_C name another npuep.c, npunwa.c or npurpc.c to cut from - one with the
change taken out, to see a case fail.

    python3 tools/test-coprocessor-late.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUEP = os.environ.get('NPUEP_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npuep.c')
NPUNWA = os.environ.get('NPUNWA_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npunwa.c')
NPURPC = os.environ.get('NPURPC_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npurpc.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
COOKIE = 0xAFACAFAC


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def define(text, name):
    m = re.search(r'^#define\s+%s\s+(.+?)\s*(?:/\*.*)?$' % re.escape(name), text, re.M)
    return '#define %s %s' % (name, m.group(1)) if m else None


def struct(text, name):
    m = re.search(r'^struct %s \{.*?^\};\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def statement(body, start):
    """The statement in body that begins with start, at one tab's indent."""
    m = re.search(r'^\t%s.*?;\n' % re.escape(start), body or '', re.S | re.M)
    return m.group(0) if m else None


def build(tmp, name, source):
    c = os.path.join(tmp, name + '.c')
    exe = os.path.join(tmp, name)
    with open(c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-o', exe, c],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError('%s did not compile with every warning fatal:\n%s' % (name, done.stderr))
    return exe


def ask(exe, *args):
    ran = subprocess.run([exe] + [str(a) for a in args], capture_output=True, text=True, timeout=30)
    if ran.returncode != 0:
        raise AssertionError('%s %s: exit %d\n%s' % (exe, args, ran.returncode, ran.stdout + ran.stderr))
    lines = ran.stdout.splitlines()
    words = lines[-1].split()[1:]
    end = {k: int(v, 0) for k, v in zip(words[0::2], words[1::2])}
    return end, [line[4:] for line in lines[:-1] if line.startswith('LOG ')], \
        [line[6:] for line in lines[:-1] if line.startswith('WRITE ')]


NPUEP_HARNESS = r'''
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>

typedef uint64_t bus_size_t;
typedef void *device_t;
struct resource;
struct sysctl_ctx_list;
struct callout { int armed; };
struct mtx { int held; };
#define MA_OWNED 1
#define mtx_assert(m, what) ((void)(m), (void)(what))
#define PCIR_VENDOR 0x00
#define NPUEP_LOCK(sc) ((void)(sc))
#define NPUEP_UNLOCK(sc) ((void)(sc))
@DEFINES@

@DBELL@
@SOFTC@

static struct npuep_softc the_sc;
static volatile unsigned int npuep_gone;
static int hz = 1000, gone_set, rescheduled, fenced;
static time_t time_uptime;
static uint32_t reg_cookie, reg_hs, vendor = 0x11ab;
static int reads;

static void *device_get_softc(device_t dev) { (void)dev; return (&the_sc); }
static void atomic_thread_fence_rel(void) { fenced++; }
static uint32_t
pci_read_config(device_t dev, int reg, int width)
{
	(void)dev; (void)reg; (void)width;
	return (vendor);
}

static uint32_t
bus_read_4(struct resource *r, bus_size_t off)
{
	(void)r;
	reads++;
	if (off == the_sc.ctrl)
		return (reg_cookie);
	if (off == the_sc.ctrl + 4)
		return (reg_hs);
	exit(3);
}

static void
bus_write_4(struct resource *r, bus_size_t off, uint32_t val)
{
	(void)r;
	if (off != the_sc.ctrl + 4)
		exit(4);
	printf("WRITE 0x%08x\n", val);
	reg_hs = val;
}

static void npuep_set_gone(const char *why) { (void)why; npuep_gone = 1; gone_set++; }

static void
callout_reset(struct callout *c, int ticks, void (*fn)(void *), void *arg)
{
	(void)c; (void)ticks; (void)fn; (void)arg;
	rescheduled++;
}

static int
device_printf(device_t dev, const char *fmt, ...)
{
	va_list ap;

	(void)dev;
	printf("LOG ");
	va_start(ap, fmt);
	vprintf(fmt, ap);
	va_end(ap);
	return (0);
}

@BAR2@
@FUNCTIONS@

static int npuep_boot_wait = NPUEP_BOOT_WAIT;

static void
bounds(struct npuep_softc *sc)
{
@BOUNDS@
}

int
main(int argc, char **argv)
{
	struct npuep_softc *sc = &the_sc;
	char why[96];
	int i, n, rc;

	if (argc < 2)
		return (2);
	sc->ctrl = 0x100;
	if (strcmp(argv[1], "beat") == 0 && argc == 9) {
		/* beat COOKIE HS NOW UNTIL BRINGUP_DONE BEATS HS_AGAIN: HS set again before each */
		/* beat from the second on when HS_AGAIN is 1, a coprocessor setting its side up again */
		reg_cookie = (uint32_t)strtoul(argv[2], NULL, 0);
		reg_hs = (uint32_t)strtoul(argv[3], NULL, 0);
		time_uptime = atoll(argv[4]);
		sc->boot_until = atoll(argv[5]);
		sc->bringup_done = atoi(argv[6]);
		n = atoi(argv[7]);
		sc->running = 1;
		for (i = 0; i < n; i++) {
			if (i > 0 && atoi(argv[8]))
				reg_hs = (uint32_t)strtoul(argv[3], NULL, 0);
			npuep_heartbeat(sc);
		}
		printf("END beats %ju again %ju running %d", (uintmax_t)sc->beats,
			(uintmax_t)sc->host_init_again, sc->running);
		printf(" gone %d rescheduled %d last 0x%08jx fenced %d\n", gone_set, rescheduled,
			(uintmax_t)sc->last_handshake, fenced);
		return (0);
	}
	if (strcmp(argv[1], "up") == 0 && argc == 6) {
		/* up VENDOR COOKIE HS GONE */
		vendor = (uint32_t)strtoul(argv[2], NULL, 0);
		reg_cookie = (uint32_t)strtoul(argv[3], NULL, 0);
		reg_hs = (uint32_t)strtoul(argv[4], NULL, 0);
		npuep_gone = (unsigned int)atoi(argv[5]);
		rc = npuep_coming_up(NULL, why, sizeof(why));
		printf("LOG %s\nEND rc %d reads %d\n", why, rc, reads);
		return (0);
	}
	if (strcmp(argv[1], "left") == 0 && argc == 4) {
		/* left UNTIL NOW */
		sc->boot_until = atoll(argv[2]);
		time_uptime = atoll(argv[3]);
		printf("END left %d\n", npuep_boot_left(NULL));
		return (0);
	}
	if (strcmp(argv[1], "done") == 0 && argc == 2) {
		npuep_bringup_done(NULL);
		printf("END done %d\n", sc->bringup_done);
		return (0);
	}
	if (strcmp(argv[1], "bounds") == 0 && argc == 3) {
		if (strcmp(argv[2], "default") != 0)
			npuep_boot_wait = atoi(argv[2]);
		time_uptime = 1000;
		bounds(sc);
		printf("END wait %d until %jd\n", sc->boot_wait, (intmax_t)sc->boot_until);
		return (0);
	}
	return (2);
}
'''

WAIT_MORE = r'''
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef void *device_t;
struct npuep_facility { device_t dev; };
struct npunwa_softc { struct npuep_facility fac; int tries, ready_tries, said_more; };
struct npurpc_softc { struct npuep_facility fac; int claim_wait, said_more; };
@DEFINES@

static const char *up = "yes";
static int asked;

static int
npuep_coming_up(device_t dev, char *why, size_t len)
{
	(void)dev;
	asked++;
	if (strcmp(up, "yes") == 0) {
		snprintf(why, len, "handshake 0x0000000b");
		return (1);
	}
	snprintf(why, len, "its side of the handshake is not set (0x00000000)");
	return (strcmp(up, "gone") == 0 ? -1 : 0);
}

static int
device_printf(device_t dev, const char *fmt, ...)
{
	va_list ap;

	(void)dev;
	printf("LOG ");
	va_start(ap, fmt);
	vprintf(fmt, ap);
	va_end(ap);
	return (0);
}

@FUNCTIONS@

int
main(int argc, char **argv)
{
	int i, from, to, more = 0;

	/* WHICH LIMIT FROM TO UP: each step from FROM to TO, the last answer */
	if (argc != 6)
		return (2);
	from = atoi(argv[3]);
	to = atoi(argv[4]);
	up = argv[5];
	if (strcmp(argv[1], "nwa") == 0) {
		struct npunwa_softc sc;

		memset(&sc, 0, sizeof(sc));
		sc.ready_tries = atoi(argv[2]);
		for (i = from; i <= to; i++) {
			sc.tries = i;
			more = npunwa_wait_more(&sc);
		}
	} else {
		struct npurpc_softc sc;

		memset(&sc, 0, sizeof(sc));
		sc.claim_wait = atoi(argv[2]);
		for (i = from; i <= to; i++)
			more = npurpc_wait_more(&sc, i);
	}
	printf("END more %d asked %d\n", more, asked);
	return (0);
}
'''


class Window(unittest.TestCase):
    """npuep.c: the heartbeat in and out of the bring-up window, npuep_coming_up, the window's bounds."""

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-coprocessor-late-')
        text = read(NPUEP)
        defines = [define(text, n) or '' for n in (
            'ARMADA_FACILITY_COOKIE', 'CTRL_FCLT_TRGT_INIT', 'CTRL_FCLT_HOST_INIT', 'CTRL_FCLT_TRGT_H2T_DBELL',
            'CTRL_FCLT_HOST_ALIVE', 'NPUEP_HEARTBEAT_HZ', 'NPUEP_TOTAL_DBELLS', 'NPUEP_BOOT_WAIT',
            'NPUEP_BOOT_WAIT_MIN', 'NPUEP_BOOT_WAIT_MAX')]
        defines += ['static int imin(int a, int b) { return (a < b ? a : b); }',
                    'static int imax(int a, int b) { return (a > b ? a : b); }']
        attach = function(text, 'npuep_attach')
        source = (NPUEP_HARNESS.replace('@DEFINES@', '\n'.join(defines))
                  .replace('@DBELL@', struct(text, 'npuep_dbell') or '')
                  .replace('@SOFTC@', struct(text, 'npuep_softc') or '')
                  .replace('@BAR2@', (function(text, 'bar2_read') or '') + (function(text, 'bar2_write') or ''))
                  .replace('@FUNCTIONS@', ''.join(function(text, n) or '' for n in (
                      'npuep_boot_left', 'npuep_bringup_done', 'npuep_coming_up', 'npuep_heartbeat')))
                  .replace('@BOUNDS@', (statement(attach, 'sc->boot_wait = ') or '') +
                           (statement(attach, 'sc->boot_until = ') or '')))
        cls.exe = build(cls.tmp, 'window', source)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def beat(self, hs, now=10, until=370, done=0, beats=1, again=0, cookie=COOKIE):
        return ask(self.exe, 'beat', hex(cookie), hex(hs), now, until, done, beats, again)

    def test_the_parts_are_in_the_source(self):
        text = read(NPUEP)
        for name in ('npuep_heartbeat', 'npuep_coming_up', 'npuep_boot_left', 'npuep_bringup_done', 'bar2_read'):
            self.assertIsNotNone(function(text, name), name)
        self.assertIsNotNone(struct(text, 'npuep_softc'))
        attach = function(text, 'npuep_attach')
        self.assertIsNotNone(statement(attach, 'sc->boot_wait = '), 'npuep_attach sets no sc->boot_wait')
        self.assertIsNotNone(statement(attach, 'sc->boot_until = '), 'npuep_attach sets no sc->boot_until')

    # The heartbeat outside the window: HOST_ALIVE alone, as it always was.
    def test_outside_the_window_only_host_alive(self):
        end, logs, writes = self.beat(0x1, now=400, until=370)
        self.assertEqual(writes, ['0x00000009'])
        self.assertEqual((end['again'], end['beats'], end['rescheduled']), (0, 1, 1))
        self.assertEqual(logs, [])

    def test_once_the_datapath_is_up_only_host_alive(self):
        end, logs, writes = self.beat(0x1, done=1)
        self.assertEqual(writes, ['0x00000009'])
        self.assertEqual(end['again'], 0)

    def test_a_handshake_in_place_is_kept_as_it_is(self):
        end, logs, writes = self.beat(0x3)
        self.assertEqual(writes, ['0x0000000b'])
        self.assertEqual((end['again'], end['fenced']), (0, 0))
        self.assertEqual(logs, [])

    def test_a_target_not_set_up_yet_gets_no_host_init(self):
        end, logs, writes = self.beat(0x0)
        self.assertEqual(writes, ['0x00000008'])
        self.assertEqual(end['again'], 0)

    # In the window: HOST_INIT given again, said once, counted every time.
    def test_a_side_set_up_again_gets_host_init_again(self):
        end, logs, writes = self.beat(0x1, beats=3, again=1)
        self.assertEqual(writes, ['0x0000000b'] * 3)
        self.assertEqual((end['again'], end['beats'], end['rescheduled'], end['fenced']), (3, 3, 3, 3))
        self.assertEqual(logs, ['handshake 0x00000001: the coprocessor has set its side up again since this '
                                "host's handshake - HOST_INIT given again, as at attach (#1432)"])

    def test_with_its_doorbells_up_too(self):
        end, logs, writes = self.beat(0x5)
        self.assertEqual(writes, ['0x0000000f'])
        self.assertEqual(end['again'], 1)

    def test_no_cookie_nothing_written(self):
        end, logs, writes = self.beat(0x1, beats=2, cookie=0)
        self.assertEqual(writes, [])
        self.assertEqual((end['beats'], end['rescheduled'], end['running'], end['again']), (0, 2, 1, 0))
        self.assertEqual(logs, ["the control facility's cookie reads 0x00000000 (handshake 0x00000001) - "
                                'nothing is written to it until it is back'])

    def test_all_ones_is_gone_in_the_window_too(self):
        end, logs, writes = self.beat(0xFFFFFFFF)
        self.assertEqual(writes, [])
        self.assertEqual((end['gone'], end['running'], end['rescheduled']), (1, 0, 0))

    # What a wait past its limit asks.
    def up(self, vendor=0x11ab, cookie=COOKIE, hs=0xb, gone=0):
        end, logs, _ = ask(self.exe, 'up', hex(vendor), hex(cookie), hex(hs), gone)
        return end['rc'], logs[0], end['reads']

    def test_coming_up(self):
        self.assertEqual(self.up(), (1, 'handshake 0x0000000b', 2))
        self.assertEqual(self.up(hs=0x1)[0], 1)

    def test_config_space_not_answering_reads_no_memory(self):
        self.assertEqual(self.up(vendor=0xffff), (-1, 'its endpoint does not answer config space', 0))

    def test_no_cookie_no_trgt_init_all_ones_gone_are_not_coming_up(self):
        self.assertEqual(self.up(cookie=0)[:2], (0, "its control facility's cookie reads 0x00000000"))
        self.assertEqual(self.up(hs=0x2)[:2], (0, 'its side of the handshake is not set (0x00000002)'))
        self.assertEqual(self.up(cookie=0xffffffff, hs=0xffffffff)[0], 0)
        self.assertEqual(self.up(gone=1), (0, 'it has been taken as gone', 0))

    def test_the_window_left(self):
        self.assertEqual(ask(self.exe, 'left', 1360, 1000)[0]['left'], 360)
        self.assertEqual(ask(self.exe, 'left', 1360, 1360)[0]['left'], 0)
        self.assertEqual(ask(self.exe, 'left', 1360, 2000)[0]['left'], 0)

    def test_the_datapath_up_closes_it_for_the_heartbeat(self):
        self.assertEqual(ask(self.exe, 'done')[0]['done'], 1)

    def test_six_minutes_unless_the_loader_says_otherwise_one_to_ten(self):
        self.assertEqual(ask(self.exe, 'bounds', 'default')[0], {'wait': 360, 'until': 1360})
        self.assertEqual(ask(self.exe, 'bounds', 30)[0]['wait'], 60)
        self.assertEqual(ask(self.exe, 'bounds', 5000)[0]['wait'], 600)
        self.assertEqual(ask(self.exe, 'bounds', 200)[0]['wait'], 200)


class Attach(unittest.TestCase):
    """npuep_attach's order: the window opened before the facility table's wait, the heartbeat started
    right after the handshake and before any facility attaches, and nowhere else."""

    def setUp(self):
        self.body = function(read(NPUEP), 'npuep_attach') or ''

    def test_the_window_opens_before_the_facility_table_is_waited_for(self):
        self.assertLess(self.body.index('sc->boot_until = '), self.body.index('npuep_wait_barmap(sc)'))

    def test_the_heartbeat_starts_after_the_handshake_before_the_facilities(self):
        starts = [m.start() for m in re.finditer(r'callout_reset\(&sc->heartbeat,', self.body)]
        self.assertEqual(len(starts), 1, 'the heartbeat is started once in npuep_attach')
        self.assertLess(self.body.index('npuep_handshake(sc)'), starts[0])
        for facility in ('npumgmt_attach(', 'npugiu_attach(', 'npunwa_attach(', 'npurpc_attach('):
            self.assertLess(starts[0], self.body.index(facility), facility)
        self.assertLess(self.body.rindex('sc->running = 1;', 0, starts[0]), starts[0])

    def test_nothing_after_it_fails_the_attach_with_the_heartbeat_running(self):
        start = self.body.index('callout_reset(&sc->heartbeat,')
        self.assertNotIn('goto fail', self.body[start:self.body.index('\nfail:')])

    def test_detach_stops_it_before_the_handshake_is_withdrawn(self):
        body = function(read(NPUEP), 'npuep_detach') or ''
        self.assertLess(body.index('callout_drain(&sc->heartbeat)'), body.index('withdrew HOST_INIT and HOST_ALIVE'))


class WaitMore(unittest.TestCase):
    """npunwa.c's look for the network agent and npurpc.c's wait for the command channel, past their own
    limits within the window while the coprocessor is coming up."""

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-coprocessor-late-')
        nwa, rpc = read(NPUNWA), read(NPURPC)
        source = (WAIT_MORE.replace('@DEFINES@', '\n'.join([define(nwa, 'NPUNWA_READY_TRIES') or '',
                                                            define(rpc, 'NPURPC_CLAIM_WAIT') or '']))
                  .replace('@FUNCTIONS@', (function(nwa, 'npunwa_wait_more') or '') +
                           (function(rpc, 'npurpc_wait_more') or '')))
        cls.exe = build(cls.tmp, 'wait-more', source)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def more(self, which, limit, start, stop, up='yes'):
        end, logs, _ = ask(self.exe, which, limit, start, stop, up)
        return end['more'], end['asked'], logs

    def test_the_parts_are_in_the_source(self):
        self.assertIsNotNone(function(read(NPUNWA), 'npunwa_wait_more'))
        self.assertIsNotNone(function(read(NPURPC), 'npurpc_wait_more'))

    # The network agent: looks of half a second, sixty seconds its own.
    def test_nwa_within_its_sixty_seconds_nothing_is_asked(self):
        self.assertEqual(self.more('nwa', 720, 1, 119), (1, 0, []))

    def test_nwa_without_a_window_ends_at_sixty_seconds(self):
        self.assertEqual(self.more('nwa', 120, 120, 120), (0, 0, []))

    def test_nwa_in_the_window_goes_on_while_coming_up_said_once(self):
        more, asked, logs = self.more('nwa', 600, 120, 599)
        self.assertEqual((more, asked), (1, 480))
        self.assertEqual(logs, ['nwa: no network agent in 60 seconds, but the coprocessor is still coming up '
                                '(handshake 0x0000000b) - looking for it up to 300 seconds in all '
                                '(hw.npuep.boot_wait)'])
        self.assertEqual(self.more('nwa', 600, 600, 600)[0], 0)

    def test_nwa_not_coming_up_ends_it(self):
        more, asked, logs = self.more('nwa', 600, 120, 120, up='no')
        self.assertEqual((more, asked), (0, 1))
        self.assertEqual(logs, ['nwa: the coprocessor is not coming up: its side of the handshake is not set '
                                '(0x00000000)'])
        self.assertEqual(self.more('nwa', 600, 120, 120, up='gone')[0], 0)

    # The command channel: seconds since its attach, 120 its own.
    def test_rpc_within_its_two_minutes_nothing_is_asked(self):
        self.assertEqual(self.more('rpc', 300, 0, 119), (1, 0, []))

    def test_rpc_without_a_window_ends_at_two_minutes(self):
        self.assertEqual(self.more('rpc', 120, 120, 120), (0, 0, []))

    def test_rpc_in_the_window_goes_on_while_coming_up_said_once(self):
        more, asked, logs = self.more('rpc', 300, 120, 299)
        self.assertEqual((more, asked), (1, 180))
        self.assertEqual(logs, ['rpc: the channel is not open after 120 seconds, but the coprocessor is still '
                                'coming up (handshake 0x0000000b) - waiting up to 300 seconds in all '
                                '(hw.npuep.boot_wait)'])
        self.assertEqual(self.more('rpc', 300, 300, 300)[0], 0)

    def test_rpc_not_coming_up_ends_it(self):
        self.assertEqual(self.more('rpc', 300, 150, 150, up='no')[:2], (0, 1))

    # Where they are asked.
    def test_the_agent_s_look_asks_it_and_says_the_seconds_it_waited(self):
        text = read(NPUNWA)
        step = function(text, 'npunwa_window_step') or ''
        self.assertRegex(step, r'\+\+sc->tries;\n\t\tif \(!npunwa_wait_more\(sc\)\) \{')
        # and looked for on after that, every ten seconds (#1503): tools/test-agent-silent.py
        self.assertRegex(step, r'after "\n\t\t\t    "%d seconds\. The front ports stay down\.\\n",\n\t\t\t    cookie, '
                               r'sc->tries / 2\);')
        attach = function(text, 'npunwa_attach') or ''
        self.assertIn('sc->ready_tries = imax(NPUNWA_READY_TRIES, npuep_boot_left(fac->dev) * 2);', attach)
        self.assertLess(attach.index('sc->ready_tries = '), attach.index('taskqueue_enqueue_timeout('))

    def test_the_claim_and_the_open_ask_it(self):
        text = read(NPURPC)
        task = function(text, 'npurpc_task') or ''
        self.assertIn('if (!npurpc_wait_more(sc, sc->claim_tries)) {', task)
        self.assertIn('if (!npurpc_wait_more(sc, (int)(time_uptime - sc->attached_at))) {', task)
        self.assertNotRegex(task, r'>= NPURPC_CLAIM_WAIT')
        attach = function(text, 'npurpc_attach') or ''
        self.assertIn('sc->claim_wait = imax(NPURPC_CLAIM_WAIT, npuep_boot_left(fac->dev));', attach)
        self.assertLess(attach.index('sc->claim_wait = '), attach.index('taskqueue_start_threads('))


if __name__ == '__main__':
    unittest.main(verbosity=2)
