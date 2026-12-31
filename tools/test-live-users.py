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
"""The Captive Portal's clients in the driver's table are the ones the coprocessor has.

A connection made with a user the fast path has not got is given back at its next frame. After a
recovery in place the table was written before commands could be sent: the user was not added, its entry
stood, and nobody added it later, so every connection of that client was made and given back once a
second until the client logged in again (measured 2026-12-28). A user that is not taken is not listed now,
so scripts/xgs/cp_users.py finds it missing and writes the table again. The same for one that goes: until
its delete is answered it stays listed, for the coprocessor may still have it, and is asked for again.

The handlers of both drivers are cut out and compiled with stand-ins for the kernel and the coprocessor,
every warning fatal; and cp_users.py runs against a driver that takes some and not others.

Regression tests for: #1522

    python3 tools/test-live-users.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
sys.path.insert(0, os.path.join(ROOT, 'src/opnsense/scripts/xgs'))
import cp_users  # noqa: E402


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


HEADER = read('contrib/octep/octep.h')
DP = read('contrib/octep/octep_dp.c')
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
    return one(r'^(?:static )?(?:struct )?\w+(?: \*| )?\*?\n%s\([^;{]*?\)\n\{.*?^\}\n' % re.escape(name), text, name)


def struct(text, name):
    return one(r'^struct %s \{.*?^\};\n' % re.escape(name), text, 'struct ' + name)


KERNEL = r'''
#include <sys/types.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#undef	__unused
#define	__unused	__attribute__((unused))
struct mtx { int held; };
struct sx { int held; };
struct sysctl_oid;
struct sysctl_req { int *newptr; const char *text; };
struct sbuf { char s[4096]; size_t n; };
#define	SYSCTL_HANDLER_ARGS	struct sysctl_oid *oidp __unused, void *arg1, intmax_t arg2 __unused, \
		struct sysctl_req *req
#define	CHECK(c, what)	do { if (!(c)) { printf("line %d: %s\n", __LINE__, what); wrong = 1; } } while (0)
static int wrong;
#define	malloc(size, type, how)	calloc(1, (size))
#define	free(p, type)		(free)(p)
#define	mtx_lock(m)		((m)->held++)
#define	mtx_unlock(m)		((m)->held--)
#define	sx_xlock(s)		((s)->held++)
#define	sx_xunlock(s)		((s)->held--)
static struct sbuf page;
#define	sbuf_new_for_sysctl(a, b, c, d)	(memset(&page, 0, sizeof(page)), &page)
static void __attribute__((format(printf, 2, 3)))
sbuf_printf(struct sbuf *b, const char *fmt, ...)
{
	va_list ap;

	va_start(ap, fmt);
	b->n += (size_t)vsnprintf(b->s + b->n, sizeof(b->s) - b->n, fmt, ap);
	va_end(ap);
}
#define	sbuf_finish(b)	0
#define	sbuf_delete(b)	((void)(b))
static int
sysctl_handle_string(struct sysctl_oid *oidp __unused, char *val, size_t len, struct sysctl_req *req)
{

	snprintf(val, len, "%s", req->text);
	return (0);
}

/* The coprocessor's own table, and how it answers now. */
static uint8_t far[65536];
static int ready, refuses, silent, commands;
static int mute, waits;		/* a connection's user is not answered, and how often that was waited for */
static int stuck;		/* a take-out is not answered */
static int counts;		/* the first user's count grows while a command is under way */
#define	OUT_OF_TABLE(uid)	do { for (int i = 0; i < NLU; i++) CHECK(LU[i].luid != (uid), \
		"a user is out of the table before its connections are taken out: one could be made with it"); } while (0)
static int
answer(uint32_t uid, int add)
{

	if (!ready)
		return (ENXIO);
	commands++;
	if (silent)
		return (ETIMEDOUT);
	if ((int)uid == refuses)
		return (EIO);
	far[uid] = (uint8_t)add;
	return (0);
}
'''

OCTEP = r'''
static struct octep_softc {
	struct mtx		 mtx;
	struct octep_live_user	 dp_lu[OCTEP_LIVE_USERS_MAX];
	int			 dp_nlu;
	uint64_t		 dp_lu_added, dp_lu_deleted, dp_lu_made, dp_lu_set, dp_lu_out, dp_lu_failed;
	uint32_t		 dp_conn_nlive;
	uint32_t		 dp_conn_live[4];
	struct octep_conn	 dp_conn[4];
	int			 gone, rpc_ready;
	uint32_t		 rpc_last_rc;
} SC;
#define	NLU			SC.dp_nlu
#define	LU			SC.dp_lu
#define	FAILED			SC.dp_lu_failed
#define	TUPLE			struct octep_pf_tuple
#define	CONN(i)			SC.dp_conn[i]
#define	TAKE_OUT_ANSWERS	1
static int octep_rpc_live_uid(struct octep_softc *sc, int add, uint32_t uid)
{ CHECK(sc->mtx.held == 1, "a command under the lock"); LU[0].pkts[0] += counts; return (answer(uid, add)); }
static int octep_rpc_conn_luid(struct octep_softc *sc __unused, const struct octep_conn *c __unused, uint32_t uid)
{ waits += mute; return (mute ? ETIMEDOUT : ready && !silent && far[uid] ? 0 : EIO); }
static int octep_dp_handback_room(struct octep_softc *sc __unused) { return (0); }
static void octep_dp_handback_run(struct octep_softc *sc __unused) { }
static int octep_conn_takeout(struct octep_softc *sc __unused, struct octep_conn *c, int how __unused)
{ OUT_OF_TABLE(c->luid); c->used = 0; return (stuck ? ETIMEDOUT : 0); }
static void ours(void) { SC.rpc_ready = ready; }
static void in_hardware(int n) { SC.dp_conn_nlive = n; SC.dp_conn_live[0] = 2; SC.dp_conn_live[1] = 3; }
'''

NPUEP = r'''
static struct npuflow_softc {
	struct mtx		 mtx;
	struct sx		 sx;
	struct npuflow_live_user lu[NPUFLOW_LIVE_USERS_MAX];
	int			 nlu;
	uint64_t		 lu_added, lu_deleted, lu_made, lu_set, lu_out, lu_failed;
	uint32_t		 conn_nlive;
	uint32_t		 conn_live[4];
	struct npuflow_conn	*conn;
} SC;
static struct npuflow_conn table[4];
#define	NLU			SC.nlu
#define	LU			SC.lu
#define	FAILED			SC.lu_failed
#define	TUPLE			struct npuep_pf_tuple
#define	CONN(i)			table[i]
#define	TAKE_OUT_ANSWERS	0
#define	FLOW_LOCK(sc)		mtx_lock(&(sc)->mtx)
#define	FLOW_UNLOCK(sc)		mtx_unlock(&(sc)->mtx)
static int stalled;
/* As npurpc_command: after one command without an answer the next is refused at once. */
static int
npuflow_luid_set(uint32_t uid, int add, int *rc)
{
	int error;

	CHECK(SC.mtx.held == 0 && SC.sx.held == 1, "a command waits: not under the table's lock");
	LU[0].pkts[0] += counts;
	error = stalled ? ESHUTDOWN : answer(uid, add);
	*rc = (error == EIO);
	stalled |= (error == ETIMEDOUT);
	return (error);
}
static int npuflow_conn_luid(uint32_t ci __unused, uint32_t rev __unused, uint32_t uid, int *rc)
{
	*rc = 0;
	if (stalled)
		return (ESHUTDOWN);
	waits += mute;
	stalled |= mute;
	return (mute ? ETIMEDOUT : ready && !silent && far[uid] ? 0 : EIO);
}
static void npuflow_takeout(struct npuflow_softc *sc, int ci)
{ OUT_OF_TABLE(sc->conn[ci].luid); sc->conn[ci].used = 0; }
static void ours(void) { stalled = 0; SC.conn = table; }
static void in_hardware(int n) { SC.conn_nlive = n; SC.conn_live[0] = 2; SC.conn_live[1] = 3; }
'''

STEPS = r'''
static int
put(const char *text)
{
	struct sysctl_req req = { &wrong, text };
	int error, i;

	ours();
	commands = 0;
	error = @SYSCTL@(NULL, &SC, 0, &req);
	CHECK(SC.mtx.held == 0, "the lock is let go");
	for (i = 0; i < NLU; i++) {
		CHECK(far[LU[i].luid], "a user in the table is one the coprocessor has");
		CHECK(i == 0 || LU[i - 1].luid <= LU[i].luid, "the table stays sorted by user");
	}
	return (error);
}

static const char *
get(void)
{
	struct sysctl_req req = { NULL, NULL };

	(void)@SYSCTL@(NULL, &SC, 0, &req);
	return (page.s);
}

/* The one connection in hardware. */
static typeof(&CONN(0))
conn(void)
{

	in_hardware(1);
	CONN(2).used = 1;
	return (&CONN(2));
}

static int
listed(uint16_t uid)
{
	int i, n;

	for (i = n = 0; i < NLU; i++)
		n += (LU[i].luid == uid);
	return (n);
}

/* The user a connection between these two addresses is made with now. */
static uint16_t
made_with(TUPLE tup[2], uint32_t a, uint32_t b)
{
	uint8_t side = 9;

	memset(tup, 0, 2 * sizeof(tup[0]));
	tup[0].af = tup[1].af = AF_INET;
	tup[0].sip = tup[1].dip = htonl(a);
	tup[0].dip = tup[1].sip = htonl(b);
	return (@OF_CONN@(&SC, tup, &side));
}

int
main(void)
{
	const char *one = "a4:c0000201=72", *two = "a4:c0000201=72 a4:c0000202=80 a4:c0000203=80 a4:c0000204=91";
	const char *three = "a4:c0000202=80 a4:c0000203=80 a4:c0000204=91 a4:c0000205=95";
	uint64_t failed;

	/* after a recovery in place: a new driver, and commands cannot be sent yet */
	(void)put(one);
	CHECK(NLU == 0 && strncmp(get(), "0 listed", 8) == 0, "nothing is listed before the coprocessor has it");
	CHECK(made_with(conn()->tuple, 0xc0000201, 0xc6336401) == 0, "a connection made now has no user");
	(void)put(one);
	CHECK(NLU == 0, "and written again it is the same");
	/* commands can be sent: the same text once more is all it takes */
	ready = 1;
	CHECK(put(one) == 0 && NLU == 1 && far[72] && commands == 1, "the user is added once commands can be sent");
	CHECK(conn()->luid == 72, "and the connection in hardware is given it in place");
	CHECK(strstr(get(), "a4:c0000201=72 in 0 0 out 0 0 at 0") != NULL, "and the table lists it");
	CHECK(put(one) == 0 && commands == 0, "written again unchanged it does nothing");

	/* one user refused, with two addresses: neither is listed, the others are, and it is asked for again */
	LU[0].pkts[0] = 5;
	refuses = 80;
	failed = FAILED;
	CHECK(put(two) == 0 && NLU == 2 && LU[0].luid == 72 && LU[1].luid == 91, "a refused user is not listed");
	CHECK(FAILED == failed + 1 && commands == 2, "and is counted once, asked for once");
	CHECK(LU[0].pkts[0] == 5, "what was counted for another stays");
	CHECK(made_with(conn()->tuple, 0xc0000203, 0xc6336401) == 0, "no connection is made with it");
	refuses = 0;
	CHECK(put(two) == 0 && NLU == 4 && commands == 1 && far[80], "and the next write adds it, and it alone");
	CHECK(made_with(conn()->tuple, 0xc0000203, 0xc6336401) == 80, "from then on they are");

	/* a command without an answer: the ones after it are not asked for */
	(void)put("");
	CHECK(NLU == 0 && !far[72] && !far[80] && !far[91], "the users that went are deleted");
	silent = 1;
	(void)put(two);
	CHECK(NLU == 0 && commands == 1, "one wait, not one for each");
	silent = 0;
	CHECK(put(two) == 0 && NLU == 4 && commands == 3, "and all of them once it answers");

	/* a delete without an answer: the coprocessor may have the user yet, so it stays, and is asked for again */
	(void)made_with(conn()->tuple, 0xc0000201, 0xc6336401);
	CONN(2).luid = 72;
	silent = 1;
	failed = FAILED;
	CHECK(put(three) == 0 && commands == 1 && FAILED == failed + 1, "a delete without an answer ends the write");
	CHECK(NLU == 4 && listed(72) == 1 && listed(95) == 0, "the user stays listed, and the one that came is not yet");
	CHECK(CONN(2).used && CONN(2).luid == 72, "and its connection stays in hardware with it");
	CHECK(made_with(CONN(3).tuple, 0xc0000201, 0xc6336401) == 72, "one made now is made with the user it still is");
	silent = 0;
	CHECK(put(three) == 0 && commands == 2 && !far[72] && far[95], "the next write deletes the one and adds the other");
	CHECK(NLU == 4 && listed(72) == 0 && listed(95) == 1, "and they are listed so");
	CHECK(!CONN(2).used, "and the connection of the user that went is out");

	/* a delete refused is an answer: the coprocessor has no such user, and the rest of the write goes on */
	conn()->luid = 95;
	refuses = 95;
	CHECK(put(two) == 0 && commands == 2 && listed(95) == 0 && listed(72) == 1, "one refused is gone from the table");
	CHECK(!CONN(2).used, "with its connection");
	refuses = far[95] = 0;

	/* what is counted for a user that stays while another's delete is under way is kept */
	LU[0].pkts[0] = 5;
	counts = 7;
	CHECK(put(one) == 0 && commands == 2 && NLU == 1 && LU[0].luid == 72, "two users go, one stays");
	CHECK(LU[0].pkts[0] == 5 + 2 * 7, "with all that was counted for it, to the last command");
	counts = 0;

	/* a take-out without an answer: nothing more is asked, and what came waits for the next write */
	conn()->luid = 72;
	stuck = TAKE_OUT_ANSWERS;
	CHECK(put(three) == 0 && listed(72) == 0 && !far[72], "the user went");
	CHECK(TAKE_OUT_ANSWERS ? commands == 1 && NLU == 0 : commands == 4 && NLU == 4, "none is added after a stuck take-out");
	stuck = 0;
	CHECK(put(three) == 0 && NLU == 4, "and all of them at the next write");

	/* two connections of a user that comes, and no answer for the first: the second is not waited for */
	(void)put("");
	(void)made_with(conn()->tuple, 0xc0000201, 0xc6336401);
	(void)made_with(CONN(3).tuple, 0xc0000201, 0xc6336402);
	in_hardware(2);
	CONN(3).used = 1;
	CONN(2).luid = CONN(3).luid = 0;
	mute = 1;
	CHECK(put(one) == 0 && listed(72) == 1 && waits == 1, "one wait for the connections, not one for each");
	CHECK(CONN(2).luid == 0 && CONN(3).luid == 0, "and neither is said to have the user");
	return (wrong);
}
'''


def program(text, prefix, sysctl, head, header, structs, constants):
    names = [prefix + n for n in ('lu_find', 'lu_cmp', 'lu_of', 'lu_of_conn', 'lu_parse', 'lu_drop', 'lu_in')]
    ours = ''.join(function(text, n) for n in names + [sysctl])
    steps = STEPS.replace('@SYSCTL@', sysctl).replace('@OF_CONN@', prefix + 'lu_of_conn')
    lines = ''.join(one(r'^#define\s+%s\s[^\n]*\n' % c, header + text, c) for c in constants)
    return ''.join([KERNEL, re.sub(r'/\*[^\n]*', '', lines), ''.join(structs), head, ours, steps])


def octep():
    prelude = ''.join(re.sub(r'/\*.*?\*/', '', m, flags=re.S) for m in
                      re.findall(r'^#define\s+OCTEP_CONN_\w+\s+\d+[^\n]*\n', HEADER, re.M))
    structs = [prelude] + [struct(HEADER, n) for n in ('octep_pf_tuple', 'octep_conn_nat', 'octep_conn_mf', 'octep_conn',
                                                       'octep_live_user')]
    return program(DP, 'octep_', 'octep_sysctl_dp_live_users', OCTEP, HEADER, structs,
                   ('OCTEP_LIVE_USERS_MAX', 'OCTEP_LIVE_USERS_TEXT', 'OCTEP_LUID_MAX'))


def npuep():
    structs = [struct(FLOW_H, 'npuep_pf_tuple')] + [struct(FLOW, n) for n in ('npuflow_conn', 'npuflow_live_user')]
    return program(FLOW, 'npuflow_', 'npuflow_sysctl_live_users', NPUEP, NPUEP_H + FLOW_H, structs,
                   ('NPUFLOW_LIVE_USERS_MAX', 'NPUFLOW_LIVE_USERS_TEXT', 'NPUFLOW_CONN_TCP_LEN', 'NPURPC_LUID_MAX'))


@unittest.skipUnless(CC, 'no C compiler here')
class TheDriversTable(unittest.TestCase):

    def runs(self, source):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'users.c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(source)
            built = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                                   capture_output=True, text=True, check=False)
            self.assertEqual(built.returncode, 0, built.stderr)
            done = subprocess.run([path[:-2]], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, ''), done.stdout)

    def test_the_octeon_tx(self):
        self.runs(octep())

    def test_the_armada(self):
        self.runs(npuep())


class Driver:
    """The table as the drivers read it back: what the coprocessor has taken."""

    def __init__(self):
        self.table, self.ready, self.refused, self.writes = [], True, set(), 0

    def read(self):
        return cp_users.OIDS[0], '\n'.join(['%d listed | users added 0' % len(self.table)] + self.table) + '\n'

    def run(self, argv, **_kept):
        if argv[0] != '/sbin/sysctl':
            return types.SimpleNamespace(returncode=0, stdout='', stderr='')
        self.writes += 1
        if not self.ready:
            return types.SimpleNamespace(returncode=1, stdout='', stderr='sysctl: dp.live_users: Device not configured\n')
        self.table = [t for t in argv[1].split('=', 1)[1].split() if t.split('=')[0] not in self.refused]
        return types.SimpleNamespace(returncode=0, stdout='', stderr='')


class TheWriter(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.driver = Driver()
        zone = {'zoneid': 0, 'name': 'guests', 'idletimeout': 0, 'hardtimeout': 0, 'accounting': []}
        have = {(0, sid): {'ip': ip, 'ips': {ip}} for sid, ip in (('a', '192.0.2.1'), ('b', '192.0.2.2'))}
        for name, value in (('STATE', 'users.json'), ('ZONES', 'zones.json'), ('COUNTS', 'counts.json')):
            self.put(cp_users, name, os.path.join(folder.name, value))
        self.put(cp_users, 'settings', lambda: (True, [zone]))
        self.put(cp_users, 'sessions', lambda: have)
        self.put(cp_users, 'pf_table', lambda _zoneid: {'192.0.2.1', '192.0.2.2'})
        self.put(cp_users, 'driver', self.driver.read)
        self.put(cp_users, 'log', lambda _message: None)
        self.put(cp_users.cp_overlay, 'sync', lambda: {'on': True})
        self.put(cp_users.subprocess, 'run', self.driver.run)
        self.users = cp_users.Users()
        self.users.config_mtime = 'none yet'

    def put(self, where, name, value):
        patch = mock.patch.object(where, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def test_refused_until_commands_can_be_sent(self):
        self.driver.ready = False
        self.assertIn('Device not configured', self.users.once()['error'])
        self.driver.ready = True
        self.assertNotIn('error', self.users.once())
        self.assertEqual((self.driver.writes, len(self.driver.table)), (2, 2))
        self.users.once()
        self.assertEqual(self.driver.writes, 2, 'nothing is written while nothing is missing')

    def test_one_that_was_not_taken_is_asked_for_again(self):
        self.driver.refused = {'a4:c0000202'}
        summary = self.users.once()
        self.assertEqual(summary['error'], '1 of 2 addresses not taken by the coprocessor yet; asked for again '
                                           'every two seconds')
        self.assertIn(summary['error'], cp_users.message(summary, self.users))
        self.driver.refused = set()
        self.assertNotIn('error', self.users.once())
        self.assertEqual((self.driver.writes, len(self.driver.table)), (2, 2))


if __name__ == '__main__':
    unittest.main()
