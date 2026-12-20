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
"""The ARMADA driver's wait for the GIU's DEV_READY, away from any appliance: npugiu_wait_status and the
limit npugiu_attach gives it, in contrib/npuep/npugiu.c.

Regression tests for: #1290

On an owner's XGS 136 the attach logged "giu: timed out waiting for DEV_READY" (#1181): the wait was a
thousand looks ten milliseconds apart, and the status printed after it already had the bit. Since #1290
the wait is timed by the clock, thirty seconds for DEV_READY (hw.npuep.giu.ready_wait, held to 10 to
120), the look after the limit decides - a bit found there is taken - and a timeout says the status it
found without the bit. A wait longer than ten seconds says how long it took. The lab's XGS 136 was
ready after 9.039 s at a cold boot and 8.459 to 9.312 s after reloads.

npugiu_wait_status is cut out and compiled with stand-ins, every warning fatal: a clock that moves only
when the wait pauses - pause() for ten milliseconds as hz/100 asks, at hz 1000 - and a status register
that shows DEV_READY from the millisecond each case sets. npugiu_attach's limit is its own statement,
cut out and evaluated with the tunable each case sets; that the attach hands the wait that limit, in
milliseconds, is read from the source.

NPUGIU_C names another npugiu.c to cut from - one with the fix taken out, to see a case fail.

    python3 tools/test-giu-ready.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUGIU = os.environ.get('NPUGIU_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npugiu.c')
NPUGIU_H = os.path.join(ROOT, 'contrib', 'npuep', 'npugiu.h')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
DEFINES = ('NPUGIU_READY_WAIT_S', 'NPUGIU_READY_WAIT_MIN', 'NPUGIU_READY_WAIT_MAX', 'NPUGIU_READY_SLOW_MS')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def define(text, name):
    m = re.search(r'^#define\s+%s\s+(\S+)' % re.escape(name), text, re.M)
    return '#define %s %s' % (name, m.group(1)) if m else None


def limit_statement(text):
    """npugiu_attach's statement that sets the limit from the tunable."""
    body = function(text, 'npugiu_attach') or ''
    m = re.search(r'^\tsc->ready_wait = .*?;\n', body, re.S | re.M)
    return m.group(0) if m else None


HARNESS = r'''
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ENXIO 6
#define ETIMEDOUT 60
@DEFINES@
typedef int64_t sbintime_t;		/* here in microseconds */
typedef void *device_t;
struct npuep_facility { device_t dev; };
struct npugiu_softc { struct npuep_facility fac; int is_vf, vf_id, ready_wait; };

static int hz = 1000;
static int npugiu_ready_wait = NPUGIU_READY_WAIT_S;
static int64_t now_us, ready_at_ms = -1, looks;
static int all_ones;

static int imin(int a, int b) { return (a < b ? a : b); }
static int imax(int a, int b) { return (a > b ? a : b); }
static sbintime_t sbinuptime(void) { return (now_us); }
static int64_t sbttoms(sbintime_t t) { return (t / 1000); }
static void pause(const char *wmesg, int ticks) { (void)wmesg; now_us += (int64_t)ticks * 1000000 / hz; }

static uint32_t
cfg_rd(struct npugiu_softc *sc, uint32_t reg)
{
	(void)sc; (void)reg;
	looks++;
	if (all_ones)
		return (0xFFFFFFFFU);
	return ((ready_at_ms >= 0 && now_us / 1000 >= ready_at_ms) ? (DEV_READY | 0x100) : 0x100);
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

@FUNCTION@

static void
limit(struct npugiu_softc *sc)
{
@LIMIT@
}

int
main(int argc, char **argv)
{
	struct npugiu_softc sc;
	int rc, took = -1;

	if (argc != 4)
		return (2);
	memset(&sc, 0, sizeof(sc));
	ready_at_ms = atoll(argv[1]);
	if (strcmp(argv[2], "default") != 0)
		npugiu_ready_wait = atoi(argv[2]);
	all_ones = atoi(argv[3]);
	limit(&sc);
	rc = npugiu_wait_status(&sc, DEV_READY, sc.ready_wait * 1000, "DEV_READY", &took);
	printf("END rc %d took %d limit %d now %lld\n", rc, took, sc.ready_wait, (long long)(now_us / 1000));
	return (0);
}
'''


class GiuReady(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-giu-ready-')
        text = read(NPUGIU)
        header = read(NPUGIU_H)
        bit = define(header, 'AGNIC_CFG_STATUS_DEV_READY').split()[-1]
        source = (HARNESS.replace('@DEFINES@', '\n'.join([define(text, n) or '' for n in DEFINES] +
                                                        [define(header, 'AGNIC_CFG_STATUS') or '',
                                                         '#define DEV_READY ' + bit]))
                  .replace('@FUNCTION@', function(text, 'npugiu_wait_status') or '')
                  .replace('@LIMIT@', limit_statement(text) or ''))
        c = os.path.join(cls.tmp, 't.c')
        with open(c, 'w', encoding='utf-8', newline='\n') as f:
            f.write(source)
        cls.exe = os.path.join(cls.tmp, 't')
        done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                               '-o', cls.exe, c], capture_output=True, text=True)
        if done.returncode != 0:
            raise AssertionError('the wait did not compile with every warning fatal:\n' + done.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def wait(self, ready_at, tunable='default', all_ones=0):
        ran = subprocess.run([self.exe, str(ready_at), str(tunable), str(all_ones)], capture_output=True,
                             text=True, timeout=60)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        lines = ran.stdout.splitlines()
        words = lines[-1].split()[1:]
        end = {k: int(v) for k, v in zip(words[0::2], words[1::2])}
        return end, [line[4:] for line in lines[:-1]]

    def test_the_parts_are_in_the_source(self):
        text = read(NPUGIU)
        self.assertIsNotNone(function(text, 'npugiu_wait_status'))
        self.assertIsNotNone(limit_statement(text), 'npugiu_attach sets no sc->ready_wait')
        for name in DEFINES:
            self.assertIsNotNone(define(text, name), name)
        for name in ('AGNIC_CFG_STATUS', 'AGNIC_CFG_STATUS_DEV_READY'):
            self.assertIsNotNone(define(read(NPUGIU_H), name), name)

    def test_thirty_seconds_unless_the_loader_says_otherwise(self):
        self.assertEqual(self.wait(0)[0]['limit'], 30)
        self.assertEqual(self.wait(0, 60)[0]['limit'], 60)
        self.assertEqual(self.wait(0, 5)[0]['limit'], 10)
        self.assertEqual(self.wait(0, 500)[0]['limit'], 120)

    def test_ready_as_the_lab_s_xgs_136_is_says_nothing(self):
        end, logs = self.wait(9039)
        self.assertEqual((end['rc'], end['took']), (0, 9040))
        self.assertEqual(logs, [])

    def test_ready_after_ten_seconds_is_taken_and_said(self):
        # #1181's owner: past what the old wait gave it
        end, logs = self.wait(12345)
        self.assertEqual((end['rc'], end['took']), (0, 12350), logs)
        self.assertEqual(logs, ['giu: DEV_READY came after 12.350 s of the 30 allowed - more than ten'])

    def test_the_bit_at_the_look_after_the_limit_is_taken(self):
        end, logs = self.wait(30000)
        self.assertEqual((end['rc'], end['took']), (0, 30000), logs)

    def test_never_ready_times_out_with_the_status_that_had_no_bit(self):
        end, logs = self.wait(-1)
        self.assertEqual(end['rc'], 60)
        self.assertEqual(logs, ['giu: timed out waiting for DEV_READY after 30.000 s (status 0x00000100)'])
        self.assertEqual(end['now'], 30000, 'the wait went on past its limit')

    def test_ready_just_after_the_limit_is_a_timeout(self):
        end, logs = self.wait(30001)
        self.assertEqual(end['rc'], 60)
        self.assertIn('(status 0x00000100)', logs[0])

    def test_an_endpoint_not_decoding_is_said_at_once(self):
        end, logs = self.wait(0, all_ones=1)
        self.assertEqual((end['rc'], end['now']), (6, 0))
        self.assertEqual(logs, ['giu: endpoint not decoding'])

    def test_the_attach_waits_for_dev_ready_by_that_limit(self):
        body = function(read(NPUGIU), 'npugiu_attach') or ''
        self.assertRegex(body, r'npugiu_wait_status\(sc, AGNIC_CFG_STATUS_DEV_READY, sc->ready_wait \* 1000,')
        self.assertLess(body.index('sc->ready_wait = '), body.index('AGNIC_CFG_STATUS_DEV_READY, sc->ready_wait'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
