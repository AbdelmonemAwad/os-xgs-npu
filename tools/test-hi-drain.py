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
"""octep_rpc_hi_drain and octep_rpc_hi_wait on the OCTEON TX family (#1506).

octep_rpc_hi_drain in contrib/octep/octep_rpc.c is cut out and compiled with stand-ins, every warning
fatal. The far side's done counter is what the case sets. A drain whose ring empties returns 0 and is
not counted as a timeout; one whose ring does not empty within fifteen milliseconds returns EAGAIN and
is counted once.

octep_rpc_hi_wait is cut out the same way. A removal that cannot wait is retried, then refused with
EAGAIN after OCTEP_RPC_HI_RETRIES more tries; a write that is not a removal waits once and goes on.

OCTEP_RPC_C names another octep_rpc.c to cut from.

    python3 tools/test-hi-drain.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCTEP_RPC = os.environ.get('OCTEP_RPC_C') or os.path.join(ROOT, 'contrib', 'octep', 'octep_rpc.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
EAGAIN = 35


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define EAGAIN 35
#define MA_OWNED 0
#define mtx_assert(m, w) ((void)(m), (void)(w))
#define OCTEP_RPC_STATE_RINGS 0
#define OCTEP_RPC_RING_DONE 8

struct octep_softc {
	int mtx;
	uint64_t rpc_hi_posted;
	uint64_t rpc_hi_done;
	uint64_t rpc_hi_drains;
	uint64_t rpc_hi_timeouts;
};

/* what the far side has taken from the high ring, as its done counter reads */
static uint64_t far_done;

static uint64_t
octep_rpc_rd8(struct octep_softc *sc, unsigned off)
{
	(void)sc;
	(void)off;
	return (far_done);
}

static void
DELAY(int us)
{
	(void)us;
}

@FUNCTIONS@

int
main(int argc, char **argv)
{
	struct octep_softc sc = { 0 };
	int rc = 0, removal;

	if (argc != 4)
		return (2);
	sc.rpc_hi_posted = strtoull(argv[1], NULL, 0);
	far_done = strtoull(argv[2], NULL, 0);
	removal = atoi(argv[3]);
	(void)removal;
	@CALL@
	printf("rc %d timeouts %llu drains %llu\n", rc, (unsigned long long)sc.rpc_hi_timeouts,
	    (unsigned long long)sc.rpc_hi_drains);
	return (0);
}
'''


def build(functions, call, label):
    """Compile the harness with these C functions; call is the statement that sets rc. Returns the
    path of the executable, in a directory the caller removes."""
    tmp = tempfile.mkdtemp(prefix='test-hi-drain-')
    source = HARNESS.replace('@FUNCTIONS@', functions).replace('@CALL@', call)
    c = os.path.join(tmp, label + '.c')
    exe = os.path.join(tmp, label)
    with open(c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                           '-o', exe, c], capture_output=True, text=True)
    if done.returncode != 0:
        shutil.rmtree(tmp, True)
        raise AssertionError('%s did not compile with every warning fatal:\n%s'
                             % (label, done.stderr))
    return tmp, exe


def run(exe, posted, done, removal=0):
    ran = subprocess.run([exe, str(posted), str(done), str(removal)], capture_output=True,
                         text=True, timeout=30)
    if ran.returncode != 0:
        raise AssertionError(ran.stdout + ran.stderr)
    words = ran.stdout.split()
    return {k: int(v) for k, v in zip(words[0::2], words[1::2])}


class HiDrain(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        text = read(OCTEP_RPC)
        func = function(text, 'octep_rpc_hi_drain')
        if func is None:
            raise AssertionError('octep_rpc_hi_drain is not in %s' % OCTEP_RPC)
        if func.startswith('static int'):
            call = 'rc = octep_rpc_hi_drain(&sc);'
        else:
            call = 'octep_rpc_hi_drain(&sc);\n\trc = -1;'	# void: no return value to read
        cls.tmp, cls.exe = build(func, call, 'drain')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def test_an_empty_ring_returns_zero(self):
        r = run(self.exe, 5, 5)
        self.assertEqual(r['rc'], 0)

    def test_an_empty_ring_is_not_a_timeout(self):
        r = run(self.exe, 5, 5)
        self.assertEqual(r['timeouts'], 0)
        self.assertEqual(r['drains'], 1)

    def test_a_ring_that_does_not_empty_returns_eagain(self):
        r = run(self.exe, 5, 3)
        self.assertEqual(r['rc'], EAGAIN)

    def test_a_ring_that_does_not_empty_is_counted_once(self):
        r = run(self.exe, 5, 3)
        self.assertEqual(r['timeouts'], 1)
        self.assertEqual(r['drains'], 1)


class HiWait(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        text = read(OCTEP_RPC)
        drain = function(text, 'octep_rpc_hi_drain')
        wait = function(text, 'octep_rpc_hi_wait')
        if drain is None or wait is None:
            raise AssertionError('octep_rpc_hi_drain or octep_rpc_hi_wait is not in %s' % OCTEP_RPC)
        define = re.search(r'^#define OCTEP_RPC_HI_RETRIES.*\n', text, re.M)
        if define is None:
            raise AssertionError('OCTEP_RPC_HI_RETRIES is not in %s' % OCTEP_RPC)
        cls.tmp, cls.exe = build(define.group(0) + drain + '\n' + wait,
                                 'rc = octep_rpc_hi_wait(&sc, removal);', 'wait')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def test_a_removal_on_an_empty_ring_goes_on(self):
        r = run(self.exe, 5, 5, 1)
        self.assertEqual(r['rc'], 0)
        self.assertEqual(r['timeouts'], 0)

    def test_a_removal_that_cannot_wait_is_refused_after_retries(self):
        r = run(self.exe, 5, 3, 1)
        self.assertEqual(r['rc'], EAGAIN)
        self.assertEqual(r['drains'], 4)		# the first try and three retries
        self.assertEqual(r['timeouts'], 4)

    def test_a_write_that_cannot_wait_goes_on_once(self):
        r = run(self.exe, 5, 3, 0)
        self.assertEqual(r['rc'], 0)
        self.assertEqual(r['drains'], 1)
        self.assertEqual(r['timeouts'], 1)


if __name__ == '__main__':
    unittest.main()
