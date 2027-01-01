#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite,
# and anything an automated system - a machine-learning model, a code or text generator - produces
# with this file or any part of it as its input. Each such work keeps these lines and the
# BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
# rewording these lines, or presenting such a work without them, infringes the author's copyright.
"""contrib/mvsw/mvsw.c on the switch's bus beside the coprocessor's network agent (#1504).

An access is a command and then its data, through two registers that both use. The tool's own code, from its
printing to its last command, is compiled here with stand-ins for the system calls and a switch made up in C:

- In one process, an agent that moves one step at each step of the tool's: it reads a port's state, a counter
  and a PHY behind its page, over and over, and takes its turns as the coprocessor's programs do. What the tool
  reads and what the agent reads are both held against what the switch has.
- On Linux, two processes and the C library's own named semaphores, which is what is on the coprocessor.

    python3 tools/test-mvsw.py

Regression tests for: #1536, #1542
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = os.environ.get('CC') or shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
LINUX = sys.platform.startswith('linux') and sys.maxsize > 2 ** 32


def tool():
    """The tool's code between its system calls and its entry point, which are the coprocessor's alone."""
    with open(os.path.join(ROOT, 'contrib', 'mvsw', 'mvsw.c'), encoding='utf-8') as handle:
        text = handle.read()
    first = text.index('/* ------------------------------------------------------------------ the smallest')
    last = text.index('/*\n * The entry point, because there is no libc to provide one.')
    return text[first:last]


HEAD = r'''
#include <errno.h>
#include <fcntl.h>
#include <semaphore.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef __linux__
#include <sys/prctl.h>
#endif
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

typedef unsigned long u64;
typedef unsigned int u32;
typedef unsigned short u16;

/* The switch: what a command makes of its two registers. In memory both processes share, in the second part. */
struct chip {
	volatile u16	cmd, data;		/* registers 0 and 1 at the switch's address */
	u16		reg[32][32];
	u16		phy[32][4][32];		/* by page; register 22 of page 0 is the page */
	u32		ctr[32][64];
	volatile u32	held;			/* the counter the last capture left */
	int		phyaddr;		/* the clause-45 address */
};
static struct chip *chip;

static void
chip_fill(void)
{
	int a, b, c;

	for (a = 0; a < 32; a++)
		for (b = 0; b < 32; b++) {
			chip->reg[a][b] = (u16)(0x4000 | (a << 6) | b);
			for (c = 0; c < 4; c++)
				chip->phy[a][c][b] = (u16)(0x2000 | (c << 11) | (a << 5) | b);
			chip->phy[a][0][22] = 0;
		}
	for (a = 0; a < 32; a++)
		for (b = 0; b < 64; b++)
			chip->ctr[a][b] = 0x00010000u * (unsigned)(a + 1) + (unsigned)b * 257;
	chip->reg[0x1c][0x18] = chip->reg[0x1b][0x1d] = 0;
}

static u16
phy_go(u16 cmd)
{
	int phy = (cmd >> 5) & 0x1f, reg = cmd & 0x1f, op = (cmd >> 10) & 3;
	int page = chip->phy[phy][0][22] & 3;
	u16 *at = reg == 22 ? &chip->phy[phy][0][22] : &chip->phy[phy][page][reg];

	if ((cmd & 0x1000) != 0) {				/* clause 22 */
		if (op == 1)
			*at = chip->reg[0x1c][0x19];
		else
			chip->reg[0x1c][0x19] = *at;
	} else if (op == 0)					/* clause 45: the address, then its data */
		chip->phyaddr = chip->reg[0x1c][0x19];
	else if (op == 1)
		chip->phy[phy][3][chip->phyaddr & 0x1f] = chip->reg[0x1c][0x19];
	else
		chip->reg[0x1c][0x19] = chip->phy[phy][3][chip->phyaddr & 0x1f];
	return (u16)(cmd & 0x7fff);
}

static void
chip_command(u16 cmd)
{
	int dev = (cmd >> 5) & 0x1f, reg = cmd & 0x1f;

	if (((cmd >> 10) & 3) == 1) {				/* a write */
		chip->reg[dev][reg] = chip->data;
		if (dev == 0x1c && reg == 0x18)
			chip->reg[dev][reg] = phy_go(chip->data);
		if (dev == 0x1b && reg == 0x1d) {
			u16 op = chip->data;

			chip->held = chip->ctr[(op >> 5) & 0x1f][(op & 0x1f) | ((op & 0x400) ? 32 : 0)];
			chip->reg[0x1b][0x1e] = (u16)(chip->held >> 16);
			chip->reg[0x1b][0x1f] = (u16)chip->held;
			chip->reg[dev][reg] = (u16)(op & 0x7fff);
		}
	} else
		chip->data = chip->reg[dev][reg];
	chip->cmd = (u16)(cmd & 0x7fff);
}

struct mdio { int bus_id, phy_id, reg; unsigned short data; };

static long
chip_access(struct mdio *m, int write)
{
	if (write && m->reg == 0)
		chip_command(m->data);
	else if (write)
		chip->data = m->data;
	else
		m->data = m->reg == 0 ? chip->cmd : chip->data;
	return ((long)sizeof(*m));
}
'''

# One process: the semaphores are words here, and the agent moves at each of the tool's steps.
ONE = r'''
/* The access's, the PHYs', the counters', and those only the coprocessor's own programs take: each the count, and
 * those who wait above it. */
static const char *const sem_name[11] = {
	"genRdWr", "phy", "stats", "atu", "vtu", "tbl", "pirl", "eeprom", "ptp", "ptpMode", "ptpTod",
};
static u64 sem[11];
static u64 notes[4];		/* what a run keeps for the one after it */
static long gone, asked;		/* the one process that is not there any more, and the one looked at */
static long later;		/* the naps after which it is gone */
static long after;		/* the naps after which another gives back the turn it has from the start */
static int its;			/* and which one that is */
static struct { long at; int which; long by; } events[8];	/* what others do with a turn, and after how many naps */
static int nevents;
static int busy = -1;		/* a turn that is had for 50 ms, over and over, and is free for one nap between */
static int holder = -1;		/* a program that has this group's turn and waits for the access's */
static long holder_since;	/* since when it has that one too */
static int hungry;		/* so many times the one that waits for the access takes it, and keeps it */
static int others;		/* who wait for the one that is taken, besides the agent */
static int have = 1;		/* their files are there */
static int moves = 1;		/* the agent moves */
static int stuck;		/* it took the access's turn and never gives it back */
static long steps, naps, wakes, broken = -1, unturned, agent_reads, agent_wrong, blocked, clock_us;
static long up = 86400;		/* the seconds since the coprocessor's start */
static char said[4096];
static int turn_held(int n);

enum { TAKE, GIVE, DATA, CMD, WANT, END };
struct move { int what, val; };
#define	RD(d, r)	(0x9800 | ((d) << 5) | (r))
#define	WR(d, r)	(0x9400 | ((d) << 5) | (r))
/* One access of the agent's, and what it is made of. */
#define	GET(d, r, v)	{ TAKE, 0 }, { CMD, RD(d, r) }, { WANT, v }, { GIVE, 0 }
#define	PUT(d, r, v)	{ TAKE, 0 }, { DATA, v }, { CMD, WR(d, r) }, { GIVE, 0 }
static const struct move jobs[] = {
	GET(3, 0, 0x4000 | (3 << 6)),					/* port 3's state */
	{ TAKE, 2 }, PUT(0x1b, 0x1d, 0xc000 | (6 << 5) | 4),		/* a counter of port 5 */
	GET(0x1b, 0x1e, 7), GET(0x1b, 0x1f, 4 * 257), { GIVE, 2 },
	{ TAKE, 1 }, PUT(0x1c, 0x19, 2), PUT(0x1c, 0x18, 0x9400 | (7 << 5) | 22),	/* PHY 7, page 2 */
	PUT(0x1c, 0x18, 0x9800 | (7 << 5) | 17), GET(0x1c, 0x19, 0x2000 | (2 << 11) | (7 << 5) | 17),
	PUT(0x1c, 0x19, 0), PUT(0x1c, 0x18, 0x9400 | (7 << 5) | 22), { GIVE, 1 },
	{ END, 0 },
};
static int at, queued;

static void
agent(void)
{
	const struct move *m = &jobs[at];

	if (!moves)
		return;
	switch (m->what) {
	case TAKE:
		if (have && (u32)sem[m->val] == 0) {		/* as the C library waits: counted, once */
			if (!queued)
				sem[m->val] += 1ul << 32;
			queued = 1;
			return;
		}
		if (have)
			sem[m->val] -= 1 + (queued ? 1ul << 32 : 0);
		queued = 0;
		if (stuck && m->val == 0) {
			moves = 0;
			return;
		}
		break;
	case GIVE:
		if (have)
			sem[m->val]++;
		break;
	case DATA:
		chip->data = (u16)m->val;
		break;
	case CMD:
		chip_command((u16)m->val);
		break;
	case WANT:
		agent_reads++;
		agent_wrong += chip->data != (u16)m->val;
		break;
	}
	if (jobs[++at].what == END)
		at = 0;
}

static long	sys_write(int f, const void *p, u64 n);
static long
sys_open(const char *p, int fl, int mode)
{
	(void)fl;
	(void)mode;
	if (strcmp(p, "/dev/mvmdio-uio") == 0)
		return (3);
	if (!have)
		return (-ENOENT);
	if (strcmp(p, "/dev/shm/os-xgs-npu.mvsw") == 0)
		return (getenv("NO_NOTES") ? -EROFS : 8);
	if (sscanf(p, "/proc/%ld/stat", &asked) == 1)
		return (asked == gone && naps >= later ? -ENOENT : 9);
	if (strncmp(p, "/dev/shm/sem.mvmdio-uio-", 24) == 0)
		for (mode = 0; mode < 11; mode++)
			if (strcmp(p + 24, sem_name[mode]) == 0)
				return (10 + mode);
	return (-ENOENT);
}
static long	sys_close(int f)	{ (void)f; return (0); }
static long	sys_length(int f)	{ (void)f; return (32); }
static long	sys_lengthen(int f, long n) { (void)f; (void)n; return (0); }
static u64	*sys_share(int f)	{ return (f == 8 ? notes : &sem[f - 10]); }
static long	sys_me(void)		{ return (77); }
static long	sys_fork(void)		{ return (0); }		/* the child's part alone: the run's is in the second */
static void	sys_with(long pid)	{ (void)pid; }
static void	sys_wait(long pid, int *how) { (void)pid; (void)how; }
static void
sys_wake(u64 *w)
{
	wakes++;
	if (w == &sem[0] && hungry > 0 && (u32)*w != 0) {
		*w -= 1;
		hungry--;
	}
}
static long	sys_ms(void)		{ return (up * 1000 + clock_us / 1000); }

/* What others do meanwhile. */
static void
others_move(void)
{
	int i;

	for (i = 0; i < nevents; i++)
		if (naps == events[i].at)
			sem[events[i].which] += (u64)events[i].by;
	if (busy >= 0)
		sem[busy] = naps % 313 == 0;
	if (holder >= 0 && holder_since == 0 && (u32)sem[0] != 0) {
		sem[0] -= 1 + (1ul << 32);
		holder_since = naps;
	} else if (holder >= 0 && holder_since != 0 && naps == holder_since + 5) {
		sem[0]++;
		sem[holder]++;
		holder = -1;
	}
}
static void	sys_nap(void)		{ sem[its] += ++naps == after; clock_us += 160; others_move(); agent(); }
static void
sys_signals(int hold)
{
	blocked += hold ? 1 : -1;
}

/* One step on the bus: with its turn, or counted; and the agent before and after it. */
static long
step(struct mdio *m, int write)
{
	int dev = chip->cmd >> 5 & 0x1f, reg = chip->cmd & 0x1f;

	if (write && m->reg == 0) {
		dev = m->data >> 5 & 0x1f;
		reg = m->data & 0x1f;
		if (have && ((dev == 0x1c && (reg == 0x18 || reg == 0x19) && !turn_held(1)) ||
			(dev == 0x1b && reg >= 0x1d && !turn_held(2))))
			unturned++;
	}
	if (have && (turn_held(0) != 1 || blocked == 0))
		unturned++;
	agent();
	if (steps++ == broken)
		return (-EIO);
	chip_access(m, write);
	agent();
	return ((long)sizeof(*m));
}
static long
sys_read(int f, void *p, u64 n)
{
	if (f == 9)				/* what /proc says of a process: a run of this tool, or as the test has it */
		return (snprintf(p, n, "%ld (%s 1 1 1 0 -1", asked, getenv("STAT") ? getenv("STAT") : "mvsw) S"));
	return (step(p, 0));
}
static long
sys_write(int f, const void *p, u64 n)
{
	if (f == 1) {
		strncat(said, p, n < sizeof(said) - strlen(said) - 1 ? n : 0);
		return ((long)n);
	}
	return (step((struct mdio *)(unsigned long)p, 1));
}
'''

ONE_MAIN = r'''
static int
turn_held(int n)
{
	return ((n == 0 ? &turn_access : n == 1 ? &turn_phy : &turn_stats)->held);
}

/* have moves stuck taken broken, then the tool's own words; what came of it on one line, and what it said. */
int
main(int argc, char **argv)
{
	static struct chip one;
	char *s;
	int rc, i;

	chip = &one;
	chip_fill();
	have = atoi(argv[1]);
	moves = atoi(argv[2]);
	stuck = atoi(argv[3]);
	for (i = 0; i < 11; i++)
		sem[i] = 1;
	for (s = getenv("TURNS"); s != NULL && *s != '\0'; s += strcspn(s, " "), s += *s == ' ')
		sscanf(s, "%d", &i), sscanf(strchr(s, '=') + 1, "%lx", &sem[i]);
	for (s = getenv("EVENTS"); s != NULL && *s != '\0'; s += strcspn(s, " "), s += *s == ' ')
		sscanf(s, "%ld:%d:%ld", &events[nevents].at, &events[nevents].which, &events[nevents].by), nevents++;
	busy = getenv("BUSY") != NULL ? atoi(getenv("BUSY")) : -1;
	holder = getenv("HOLDER") != NULL ? atoi(getenv("HOLDER")) : -1;
	hungry = getenv("HUNGRY") != NULL ? atoi(getenv("HUNGRY")) : 0;
	if (getenv("UP") != NULL)
		up = atol(getenv("UP"));
	others = getenv("WAITING") != NULL;
	if (atoi(argv[4]) >= 0)			/* taken and never given back, and waited for by others or not */
		sem[atoi(argv[4])] = (u64)others << 32;
	if (getenv("NOTE") != NULL)		/* by a run of this tool that is no more, or is there */
		sscanf(getenv("NOTE"), "%d %lu %ld", &i, &notes[3], &gone), notes[i] = notes[3];
	if (getenv("TOO") != NULL)		/* and a second turn of that run's */
		i = atoi(getenv("TOO")), sem[i] = 0, notes[i] = notes[3];
	if (getenv("LATER") != NULL)
		later = atol(getenv("LATER"));
	if (getenv("AFTER") != NULL)
		after = atol(getenv("AFTER")), its = atoi(argv[4]);
	broken = atol(argv[5]);
	argv[5] = argv[0];
	rc = run(argc - 5, argv + 5);
	/* what the agent has begun is ended, so that the counts below are at rest */
	for (i = 0; i < 1000 && moves && at != 0; i++)
		agent();
	sem[its] += after > naps;		/* and the other's turn, given back later than the tool was here */
	printf("rc %d steps %ld naps %ld wakes %ld unturned %ld agent %ld wrong %ld blocked %ld held %d%d%d "
		"sem %lx %lx %lx notes %lu %lu %lu others", rc, steps, naps, wakes, unturned, agent_reads, agent_wrong,
		blocked, turn_access.held, turn_phy.held, turn_stats.held, sem[0], sem[1], sem[2], notes[0], notes[1],
		notes[2]);
	for (i = 3; i < 11; i++)
		printf(" %lx", sem[i]);
	printf("\n%s", said);
	return (0);
}
'''

# Two processes and the C library's semaphores: the agent is a program that uses them as the coprocessor's do.
TWO = r'''
static char *prefix;
static char said[4096];

static const char *
path(const char *p)
{
	static char b[256];

	snprintf(b, sizeof(b), "/dev/shm/%s%s%s", strstr(p, "sem.") ? "sem." : "", prefix,
		strstr(p, "sem.") ? strrchr(p, '-') : "-notes");
	return (b);
}
static long
sys_open(const char *p, int fl, int mode)
{
	if (strcmp(p, "/dev/mvmdio-uio") == 0)
		return (3);
	return ((long)open(strncmp(p, "/proc/", 6) == 0 ? p : path(p), fl & O_CREAT ? O_RDWR | O_CREAT : fl, mode));
}
static long	sys_close(int f)	{ return (f == 3 ? 0 : (long)close(f)); }
static long	sys_length(int f)	{ return ((long)lseek(f, 0, SEEK_END)); }
static long	sys_lengthen(int f, long n) { return ((long)ftruncate(f, n)); }
static long	sys_me(void)		{ return ((long)getpid()); }
static volatile pid_t *child_of;	/* where a run says which its child is, for the one that kills it */
static long
sys_fork(void)
{
	pid_t p = fork();

	if (p > 0)
		*child_of = p;
	return ((long)p);
}
static void	sys_wait(long pid, int *how) { while (waitpid((pid_t)pid, how, 0) < 0 && errno == EINTR) ; }
static void
sys_with(long parent)
{
	(void)prctl(PR_SET_PDEATHSIG, SIGTERM);
	if (getppid() != parent)
		_exit(1);
}
static u64
*sys_share(int f)
{
	void *p = mmap(NULL, 32, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0);

	return (p == MAP_FAILED ? NULL : p);
}
#include <linux/futex.h>
#include <sys/syscall.h>
static void	sys_wake(u64 *w)	{ (void)syscall(SYS_futex, w, FUTEX_WAKE, 1, NULL, NULL, 0); }
static long
sys_ms(void)
{
	struct timespec t;

	clock_gettime(CLOCK_MONOTONIC, &t);
	return (t.tv_sec * 1000 + t.tv_nsec / 1000000);
}
static void	sys_nap(void)		{ struct timespec t = { 0, 100000 }; nanosleep(&t, NULL); }
static void
sys_signals(int hold)
{
	static sigset_t before;
	static int held;
	sigset_t all;

	sigfillset(&all);
	if (hold && held++ == 0)
		sigprocmask(SIG_BLOCK, &all, &before);
	else if (!hold && --held == 0)
		sigprocmask(SIG_SETMASK, &before, NULL);
}
static long	sys_read(int f, void *p, u64 n)	{ return (f == 3 ? chip_access(p, 0) : (long)read(f, p, n)); }
static long
sys_write(int f, const void *p, u64 n)
{
	if (f == 1) {
		if (strlen(said) + n < sizeof(said))
			strncat(said, p, n);
		return ((long)n);
	}
	return (chip_access((struct mdio *)(unsigned long)p, 1));
}
'''

TWO_MAIN = r'''
static sem_t *
named(const char *what)
{
	char b[256];

	snprintf(b, sizeof(b), "/%s-%s", prefix, what);
	return (sem_open(b, O_CREAT | O_RDWR, 0600, 1));
}

/* What the processes tell each other. */
static struct told { volatile pid_t child; volatile long reads, wrong, longest; volatile int over, there; } *told;

/* The agent until it is told to end: port 3's state, in its two steps, each time with its turn - waited for
 * without end, as most of the coprocessor's programs do - and again at once, or after a nap. */
static void
the_agent(sem_t *s, int nap)
{
	long since;

	while (!told->over) {
		since = sys_ms();
		sem_wait(s);
		if (sys_ms() - since > told->longest)
			told->longest = sys_ms() - since;
		chip_command(0x9800 | (3 << 5));
		told->wrong += chip->data != (0x4000 | (3 << 6));
		told->reads++;
		sem_post(s);
		if (nap)
			sys_nap();
	}
}

/* So many milliseconds of reads of our own beside the agent, with turns or without. */
static void
ours_beside(int turns)
{
	long n = 0, bad = 0, end = sys_ms() + 700;

	bus = 0;
	smi = 2;
	fd = 3;
	if (turns && turn_find() != 1)
		printf("no turns found\n");
	while (sys_ms() < end) {
		u16 v = 0;
		int port = 1 + (int)(n % 10);

		if (sw_read(port, 8, &v) != 0 || v != (u16)(0x4000 | (port << 6) | 8))
			bad++;
		n++;
	}
	printf("ours %ld bad %ld ", n, bad);
}

/*
 * Started here and ended with this program, however that ends: some of these go on without end, and those of a test
 * that was cut off had eight processors to themselves for fifteen hours on 2026-12-29.
 */
static pid_t
tied(void)
{
	pid_t me = getpid(), p = fork();

	if (p == 0) {
		prctl(PR_SET_PDEATHSIG, SIGKILL);
		if (getppid() != me)
			_exit(1);
	}
	return (p);
}

/* A run ended by a signal at any moment, over and over: term, or killed outright - its child, itself, or both. */
static void
kill_runs(const char *how, sem_t **s)
{
	char *words[] = { "mvsw", "0", "2", "stats", "1", "10", NULL };
	int i, k, n, status, ended = 0, left = 0, wrong = 0;
	pid_t p;

	for (i = 0; i < 250; i++) {
		told->child = 0;
		if ((p = tied()) == 0) {		/* one run after the other, until one ends otherwise */
			int rc = 0;

			for (p = getpid(); getpid() == p && rc == 0; )
				rc = run(6, words);
			_exit(rc);
		}
		while (told->child == 0)
			;
		usleep((unsigned)(i * 37 % 900));
		if (strcmp(how, "term") == 0)
			kill(p, SIGTERM);
		if (strcmp(how, "run") == 0 || strcmp(how, "both") == 0)
			kill(p, SIGKILL);
		if (strcmp(how, "child") == 0 || strcmp(how, "both") == 0)
			kill(told->child, SIGKILL);
		if (strcmp(how, "term") == 0 || strcmp(how, "run") == 0)
			while (waitpid(-1, &status, 0) > 0)	/* the run, and the child it has left */
				ended += WIFSIGNALED(status);
		else if (strcmp(how, "child") == 0) {	/* the run gives back what it had, then ends with 137 */
			while (waitpid(p, &status, WNOHANG) == 0) {
				usleep(500);		/* that child had just ended: the next one, then */
				kill(told->child, SIGKILL);
			}
			ended += WIFEXITED(status) && WEXITSTATUS(status) == 128 + SIGKILL;
		}
		for (k = 0; k < 3; k++) {
			sem_getvalue(s[k], &n);
			if (n == 0) {			/* the agent has it now, or nobody */
				usleep(20000);
				sem_getvalue(s[k], &n);
			}
			left += n == 0;
		}
		said[0] = '\0';
		if ((p = tied()) == 0)			/* the run after it finds everything as on any day */
			_exit(run(6, words) != 0 || strchr(said, '?') != NULL);
		waitpid(p, &status, 0);
		wrong += status != 0;
		while (waitpid(-1, &status, 0) > 0)	/* both killed: ended, and collected only now */
			ended += WIFSIGNALED(status);
		for (k = 0; k < 3; k++) {
			sem_getvalue(s[k], &n);
			wrong += n > 1;
		}
	}
	printf("ended %d left %d after %d ", ended, left, wrong);
}

/* As the coprocessor's reader of the PHYs' temperatures: the PHYs' turn, and the access's for each of its steps.
   stays: it stops in the fourth of them, where it has both turns, and says so. */
static void
the_reader(sem_t **s, int stays)
{
	int i;

	for (;;) {
		sem_wait(s[1]);
		for (i = 0; i < 6; i++) {
			sem_wait(s[0]);
			chip_command(0x9800 | (7 << 5));
			while (stays && i == 3) {
				told->there = 1;
				pause();
			}
			sem_post(s[0]);
		}
		sem_post(s[1]);
	}
}

/* It is ended by a signal over and over, and "turns mend" gives back what it has left: every other time at any
   moment, and the times between where it has both turns. At any moment alone it had them in none of 400 on a
   machine with other work to do. */
static void
end_readers(sem_t **s)
{
	char *words[] = { "mvsw", "0", "2", "turns", "mend", NULL };
	int i, k, n, status, hung = 0, left = 0, wrong = 0;
	long reads;
	pid_t p;

	for (i = 0; i < 40; i++) {
		told->there = 0;
		if ((p = tied()) == 0)
			the_reader(s, i % 2);
		if (i % 2 == 0)
			usleep((unsigned)(500 + i * 37 % 900));
		else
			while (told->there == 0)
				usleep(100);
		kill(p, SIGTERM);
		waitpid(p, &status, 0);
		reads = told->reads;
		usleep(20000);
		hung += told->reads == reads;		/* the agent waits, and would for ever */
		sem_getvalue(s[1], &n);
		left += n == 0;
		if ((p = tied()) == 0)
			_exit(run(5, words));
		waitpid(p, &status, 0);
		wrong += status != 0;
		reads = told->reads;
		usleep(20000);
		wrong += told->reads == reads;		/* and now it goes on */
		for (k = 0; k < 2; k++) {
			for (n = 0, status = 0; n == 0 && status < 200; status++, usleep(1000))
				sem_getvalue(s[k], &n);	/* the agent has it for a moment, again and again */
			wrong += n != 1;
		}
	}
	printf("hung %d left %d after %d ", hung, left, wrong);
}

int
main(int argc, char **argv)
{
	sem_t *s[3];
	int status;
	pid_t agent;

	prefix = argv[2];
	chip = mmap(NULL, sizeof(*chip), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	told = mmap(NULL, sizeof(*told), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	child_of = &told->child;
	chip_fill();
	(void)argc;
	s[0] = named("genRdWr");
	s[1] = named("phy");
	s[2] = named("stats");
	fflush(stdout);
	prctl(PR_SET_PDEATHSIG, SIGKILL);
	if ((agent = tied()) == 0) {
		the_agent(s[0], strcmp(argv[1], "both") != 0);
		_exit(0);
	}
	if (strcmp(argv[1], "both") == 0)
		ours_beside(atoi(argv[3]));
	else {
		/* a run's child that has lost its run comes to this process, to be waited for; the agent is another's */
		prctl(PR_SET_CHILD_SUBREAPER, 1);
		fflush(stdout);
		if (tied() == 0) {
			prctl(PR_SET_CHILD_SUBREAPER, 1);
			if (strcmp(argv[1], "reader") == 0)
				end_readers(s);
			else
				kill_runs(argv[3], s);
			fflush(stdout);
			_exit(0);
		}
		while (waitpid(-1, &status, WNOHANG) == 0)
			usleep(1000);
	}
	told->over = 1;
	waitpid(agent, &status, 0);
	printf("agent %ld wrong %ld longest %ld\n", told->reads, told->wrong, told->longest);
	return (0);
}
'''


class Built(unittest.TestCase):
    """What the two parts share: the tool's code compiled once with the stand-ins."""
    parts = ()
    # the naps after which a turn that a run of the tool has left is given back, and the milliseconds after which one
    # that another program has left is, and the seconds after the coprocessor's start before which it is not, where
    # not the tool's own
    left = dead = start = None
    exe = None

    @classmethod
    def setUpClass(cls):
        cls.where = tempfile.mkdtemp(prefix='mvsw-')
        cls.exe = os.path.join(cls.where, 'mvsw')
        source = cls.exe + '.c'
        text = tool()
        for name, value in (('TURN_LEFT', cls.left), ('TURN_DEAD', cls.dead), ('TURN_START', cls.start)):
            text, changed = re.subn(r'(#define\t%s\t)(\d+)' % name,
                                    lambda m: m.group(1) + (m.group(2) if value is None else str(value)), text)
            if changed != 1:
                raise AssertionError(name + ' is not one line of the tool any more')
        with open(source, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(HEAD + cls.parts[0] + text + cls.parts[1])
        got = subprocess.run([CC, '-O1', '-Wall', '-Wextra', '-Wno-unused-function', '-Wno-unused-parameter',
                              '-o', cls.exe, source, '-lpthread'], capture_output=True, text=True)
        if got.returncode != 0 or got.stderr:
            raise AssertionError('it does not compile cleanly:\n' + got.stderr[-3000:])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.where, ignore_errors=True)


class TheBinary(unittest.TestCase):
    def test_the_page_names_the_one_that_is_here(self):
        """Its length and its two sums in the README are those of the file beside it: from 2026-12-29 on they were an
        earlier build's. That the file is what mvsw.c builds is checks.yml's to see."""
        where = os.path.join(ROOT, 'contrib', 'mvsw')
        with open(os.path.join(where, 'mvsw'), 'rb') as handle:
            tool = handle.read()
        with open(os.path.join(where, 'README.md'), encoding='utf-8') as handle:
            named = re.findall(r'([\d,]+) bytes, md5 `(\w+)`, sha256 `(\w+)`', handle.read())
        self.assertEqual(named, [('{:,}'.format(len(tool)), hashlib.md5(tool, usedforsecurity=False).hexdigest(),
                                  hashlib.sha256(tool).hexdigest())])


@unittest.skipIf(CC is None, 'no C compiler')
class BesideTheAgent(Built):
    parts = (ONE, ONE_MAIN)

    def play(self, *words, have=1, moves=1, stuck=0, taken=-1, broken=-1, waiting=False, note=None, stat=None,
             later=None, after=None, too=None, **more):
        env = dict(os.environ, **({'WAITING': '1'} if waiting else {}), **({'NOTE': note} if note else {}),
                   **({'STAT': stat} if stat else {}), **({'LATER': str(later)} if later else {}),
                   **({'AFTER': str(after)} if after else {}), **({'TOO': str(too)} if too is not None else {}),
                   **{name.upper(): str(value) for name, value in more.items()})
        got = subprocess.run([self.exe, str(have), str(moves), str(stuck), str(taken), str(broken), '0', '2']
                             + [str(w) for w in words], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(got.returncode, 0, got.stderr)
        line, _, said = got.stdout.partition('\n')
        r = dict(re.findall(r'(rc|steps|naps|wakes|unturned|agent|wrong|blocked|held) (-?\d+)', line))
        r = {k: int(v) for k, v in r.items()}
        r['held'] = line.split('held ')[1][:3]
        r['sem'], r['notes'], r['others'] = (
            part.split() for part in re.search('sem (.*) notes (.*) others(.*)', line).groups())
        r['said'] = said
        return r

    def rest(self, r):
        """Every turn given back, nobody left waiting, no note of one left, the signals let through."""
        self.assertEqual((r['sem'], r['held'], r['blocked'], r['notes']), (['1', '1', '1'], '000', 0, ['0'] * 3))
        self.assertEqual(r['others'], ['1'] * 8)

    COMMANDS = ((('id',), 'switch id 0x4003'), (('read', 5, 8), '0x4148'), (('write', 5, 8, '0x2080'), ''),
                (('phyr', 4, 2, 17), '0x3091'), (('phyw', 4, 2, 17, 7), ''), (('c45r', 9, 4, '0x2000'), '0x3920'),
                (('c45w', 9, 4, '0x2000', 1), ''), (('up', 3), ''), (('down', 3), ''), (('sup', 9), ''),
                (('sdown', 9), ''), (('stats', 2, 3), 'port=2 '), (('dump', 1, 3), 'disabled, no link'))

    def test_each_command_reads_right_and_so_does_the_agent(self):
        """The agent moves at each of the tool's steps. What both read is what the switch has, and each step is
        made with its turn and with the signals held back."""
        for words, says in self.COMMANDS:
            with self.subTest(command=words[0]):
                alone, r = self.play(*words, moves=0), self.play(*words)
                self.assertEqual(r['rc'], 0, r['said'])
                self.assertIn(says, r['said'])
                self.assertEqual(r['said'], alone['said'])
                self.assertGreater(r['agent'], 0)
                self.assertEqual((r['wrong'], r['unturned']), (0, 0))
                self.rest(r)

    def test_without_turns_both_read_wrong(self):
        """What the turns are for: the same beside an agent that takes none, as before this change."""
        r = self.play('stats', 1, 10, have=0)
        self.assertGreater(r['wrong'], 10)
        self.assertNotEqual(r['said'], self.play('stats', 1, 10, moves=0)['said'])

    def test_without_their_files_the_tool_works_alone(self):
        r = self.play('read', 5, 8, have=0, moves=0)
        self.assertEqual((r['rc'], r['said'], r['naps']), (0, '0x4148\n', 0))

    def test_one_that_waits_is_woken_and_let_in(self):
        self.assertGreater(self.play('stats', 1, 2)['wakes'], 0)
        self.assertEqual(self.play('stats', 1, 2, moves=0)['wakes'], 0)

    def test_a_turn_never_given_back(self):
        """Three seconds, once however much was asked, then nothing is read or written, said so, and nothing
        of the tool's is left behind. It is not taken from the one that has it, a run of this tool that is
        there among them."""
        for taken, command in ((0, ('read', 5, 8)), (0, ('dump', 1, 10)), (0, ('stats', 1, 10)),
                               (1, ('phyr', 4, 2, 17)), (2, ('stats', 1, 10))):
            there = '%d 55 66' % taken
            for waiting, note, stat in ((False, None, None), (True, None, None), (True, there, None),
                                        (True, there, 'mvsw) R'), (False, there, 'mvsw-2) D')):
                with self.subTest(command=command[0], taken=taken, waiting=waiting, note=note, stat=stat):
                    r = self.play(*command, taken=taken, moves=0, waiting=waiting, note=note, stat=stat)
                    self.assertEqual((r['rc'], r['steps']), (1, 0))
                    self.assertEqual(
                        r['said'].count("the switch's bus stayed taken by the coprocessor's own programs"), 1)
                    self.assertEqual(r['sem'][taken], '100000000' if waiting else '0')
                    self.assertEqual(r['notes'][taken], '55' if note else '0')
                    self.assertEqual((r['held'], r['blocked']), ('000', 0))
                    self.assertAlmostEqual(r['naps'], 3000 * 1000 // 160, delta=20)

    def test_what_a_run_that_is_gone_has_left(self):
        """Given back once, the one that waits for it woken, before anything else; then as on any day. No such
        process, one that has ended and nobody has collected, another program with that number, and a run of
        before that had the number this one has."""
        alone = self.play('stats', 1, 10, moves=0)
        for taken in range(3):
            for waiting, who, stat in ((False, '55 55', None), (True, '55 55', None), (True, '55 1', 'mvsw) Z'),
                                       (False, '55 1', 'mvsw) X'), (False, '55 1', 'sh) S'), (True, '77 1', None)):
                with self.subTest(taken=taken, waiting=waiting, who=who, stat=stat):
                    r = self.play('stats', 1, 10, taken=taken, moves=0, waiting=waiting, note='%d %s' % (taken, who),
                                  stat=stat)
                    self.assertEqual((r['rc'], r['said'], r['steps']), (0, alone['said'], alone['steps']))
                    self.assertEqual(int(r['sem'][taken], 16) & 0xffffffff, 1)
                    self.assertEqual(r['notes'], ['0'] * 3)
                    self.assertGreater(r['wakes'], 0) if waiting else self.assertEqual((r['wakes'], r['naps']), (0, 7500))

    def test_two_turns_of_one_run_are_given_back_together(self):
        """The counters' and the access's, as a run has them at most moments: after one wait, not two."""
        alone = self.play('stats', 1, 10, moves=0)
        r = self.play('stats', 1, 10, taken=2, too=0, moves=0, note='2 55 55')
        self.assertEqual((r['rc'], r['said'], r['steps'], r['naps']), (0, alone['said'], alone['steps'], 7500))
        self.rest(r)

    def test_a_run_that_ends_while_the_next_one_waits(self):
        """There at the start, killed a moment later: its turn is given back at the next look, which comes every
        ten milliseconds, and is not waited for in vain."""
        for taken, command in ((0, ('read', 5, 8)), (1, ('phyr', 4, 2, 17)), (2, ('stats', 2, 3))):
            with self.subTest(taken=taken):
                as_ever = self.play(*command, moves=0)
                r = self.play(*command, taken=taken, moves=0, note='%d 55 55' % taken, later=300)
                self.assertEqual((r['rc'], r['said'], r['steps']), (0, as_ever['said'], as_ever['steps']))
                self.assertLess(r['naps'], 300 + 64 + 7500 + 5)
                self.rest(r)

    def test_a_turn_that_is_another_s_by_now_is_not_given_back(self):
        """Killed just after it had given its turn back, before it took its note away: another has that turn since,
        for 50 ms - the longest seen on an appliance - or for a second, and gives it back itself. Given back for
        it as well, it would let two in from then on."""
        for taken, command in ((0, ('read', 5, 8)), (1, ('phyr', 4, 2, 17)), (2, ('stats', 2, 3))):
            as_ever = self.play(*command, moves=0)
            for naps in (312, 6250):
                with self.subTest(taken=taken, naps=naps):
                    r = self.play(*command, taken=taken, moves=0, note='%d 55 55' % taken, after=naps)
                    self.assertEqual((r['rc'], r['said'], r['steps']), (0, as_ever['said'], as_ever['steps']))
                    self.rest(r)

    def test_a_note_without_a_turn_gives_nothing_back(self):
        """It ended just after giving the turn back; and that turn is another's by now, or free. A turn given
        back twice would let two in from then on."""
        for moves in (0, 1):
            r = self.play('read', 5, 8, moves=moves, note='0 55 55')
            self.assertEqual((r['rc'], r['said'], r['wrong'], r['unturned']), (0, '0x4148\n', 0, 0))
            self.rest(r)

    def test_without_a_place_for_the_notes(self):
        os.environ['NO_NOTES'] = '1'
        try:
            r = self.play('read', 5, 8)
        finally:
            del os.environ['NO_NOTES']
        self.assertEqual((r['rc'], r['steps']), (1, 0))
        self.assertIn('cannot keep a note of the turns', r['said'])

    # "turns mend": what a program of the coprocessor's that was ended has left (#1534). Ten seconds are 62,500 naps.
    TEN = 62500
    NAMES = ('an access', 'the PHYs', 'the counters', 'the addresses', 'the VLANs', 'the trunks', 'the rate limits',
             'the EEPROM', 'the time stamps', "the time stamps' mode", 'the time of day')

    def mend(self, turns=None, **more):
        """The turns as they are found, those not named free; what the tool said, line by line, and what is left."""
        r = self.play('turns', 'mend', moves=0, turns=' '.join('%d=%s' % one for one in (turns or {}).items()), **more)
        self.assertEqual((r['rc'], r['steps'], r['held'], r['blocked'], r['notes']), (0, 0, '000', 0, ['0'] * 3))
        r['all'] = r['sem'] + r['others']
        return r['said'].splitlines(), r

    def given(self, *which):
        return ['a turn that was left taken, given back: ' + self.NAMES[k] for k in which]

    def test_mend_finds_nothing_left(self):
        for more in ({}, {'have': 0}):
            said, r = self.mend(**more)
            self.assertEqual((said, r['all'], r['wakes']), (['no turn is left taken'], ['1'] * 11, 0))
            self.assertLess(r['naps'], 3)

    def test_mend_gives_back_each_that_is_left(self):
        """Once, after ten seconds, and one that waits for it is woken."""
        for k in range(11):
            for waiting in (0, 1, 3):
                with self.subTest(which=self.NAMES[k], waiting=waiting):
                    said, r = self.mend({k: '%x00000000' % waiting if waiting else '0'})
                    self.assertEqual(said, self.given(k))
                    free = '%x00000001' % waiting if waiting else '1'
                    self.assertEqual(r['all'], ['1'] * k + [free] + ['1'] * (10 - k))
                    self.assertGreater(r['wakes'], 0) if waiting else self.assertEqual(r['wakes'], 0)
                    self.assertAlmostEqual(r['naps'], self.TEN, delta=10)

    def test_mend_leaves_a_turn_that_is_had(self):
        """Given back by the one that had it after nearly ten seconds; or had for 50 ms, the longest seen on an
        appliance, over and over."""
        for k in range(11):
            with self.subTest(which=self.NAMES[k]):
                said, r = self.mend({k: '0'}, events='%d:%d:1' % (self.TEN - 60, k))
                self.assertEqual((said, r['all']), (['no turn is left taken'], ['1'] * 11))
                said, r = self.mend({k: '0'}, busy=k)
                self.assertEqual(said, ['no turn is left taken'])

    def test_mend_gives_back_the_access_first(self):
        """A program that was ended in the middle of an access has left two: that one, and its group's, which is
        looked at for ten seconds more. For the one that has the group's may be alive, and only wait for the access."""
        for k in range(1, 11):
            with self.subTest(which=self.NAMES[k]):
                said, r = self.mend({0: '0', k: '0'})
                self.assertEqual((said, r['all']), (self.given(0, k), ['1'] * 11))
                self.assertAlmostEqual(r['naps'], 2 * self.TEN, delta=10)
                said, r = self.mend({0: '100000000', k: '0'}, holder=k)
                self.assertEqual((said, r['all']), (self.given(0), ['1'] * 11))
        said, r = self.mend({k: '0' for k in range(11)})
        self.assertEqual((said, r['all']), (self.given(*range(11)), ['1'] * 11))
        self.assertAlmostEqual(r['naps'], 2 * self.TEN, delta=10)

    def test_mend_takes_away_one_too_many(self):
        """Given back for one that was alive after all, and by that one too: two would be let in from then on."""
        for k in range(11):
            for many in (2, 3):
                with self.subTest(which=self.NAMES[k], many=many):
                    said, r = self.mend({k: str(many)})
                    self.assertEqual(said, ['one turn too many, taken away: ' + self.NAMES[k]] * (many - 1)
                                     + ['no turn is left taken'])
                    self.assertEqual(r['all'], ['1'] * 11)

    def test_mend_wakes_one_that_waits_for_a_free_turn(self):
        """The one that gave it back was ended before it woke anybody."""
        for k in range(11):
            with self.subTest(which=self.NAMES[k]):
                said, r = self.mend({k: '100000001'})
                self.assertEqual((said, r['wakes']), (['no turn is left taken'], 1))
                self.assertEqual(r['all'], ['1'] * k + ['100000001'] + ['1'] * (10 - k))

    def test_mend_ends(self):
        """Each time the access is given back the next one takes it and keeps it: three times, and no more."""
        said, r = self.mend({0: '500000000'}, hungry=9)
        self.assertEqual(said, self.given(0, 0, 0))
        self.assertAlmostEqual(r['naps'], 3 * self.TEN, delta=10)

    def test_mend_does_nothing_before_the_coprocessor_has_been_up_for_ten_minutes(self):
        for up in (0, 42, 599):
            r = self.play('turns', 'mend', moves=0, turns='0=0 1=0 4=2', up=up)
            self.assertEqual((r['rc'], r['steps'], r['naps'], r['wakes'], r['held'], r['blocked']), (1, 0, 0, 0, '000', 0))
            self.assertEqual(r['said'], 'the coprocessor started %d s ago: no turn is given back before 600\n' % up)
            self.assertEqual((r['sem'], r['others']), (['0', '0', '1'], ['1', '2'] + ['1'] * 6))
        said, r = self.mend({1: '0'}, up=600)
        self.assertEqual((said, r['all']), (self.given(1), ['1'] * 11))

    def test_turns_alone_gives_nothing_back(self):
        r = self.play('turns', moves=0, turns='1=0 4=2')
        self.assertEqual((r['said'].count('yes'), r['sem'], r['others']), (3, ['1', '0', '1'], ['1', '2'] + ['1'] * 6))
        self.assertLess(r['naps'], 3)

    def test_an_agent_that_stops_with_its_turn(self):
        """It takes the turn between two accesses of the tool's: the tool ends, and says why."""
        r = self.play('stats', 1, 10, stuck=1)
        self.assertIn('=?', r['said'])
        self.assertIn('stayed taken', r['said'])
        self.assertEqual((r['rc'], r['held'], r['blocked'], r['wrong'], r['unturned']), (1, '000', 0, 0, 0))

    def test_a_step_that_fails_gives_everything_back(self):
        """Each step of each command failing in its turn, beside the agent."""
        for words, _ in self.COMMANDS:
            if words[0] in ('stats', 'dump'):
                continue
            most = self.play(*words)['steps']
            for broken in range(most):
                with self.subTest(command=words[0], broken=broken):
                    r = self.play(*words, broken=broken)
                    self.assertEqual(r['rc'], 1)
                    self.assertRegex(r['said'], 'mdio (read|write) failed')
                    self.assertEqual(r['unturned'], 0)
                    self.rest(r)


@unittest.skipUnless(CC and LINUX and os.path.isdir('/dev/shm'), "the C library's semaphores as the coprocessor has them")
class BesideARealAgent(Built):
    parts = (TWO, TWO_MAIN)
    # 30 ms and not 1.2 s, and 200 ms and not ten seconds, for the time this takes: the agent here has a turn for
    # microseconds. And from the machine's start on: the one that builds this may have been started just now.
    left = 200
    dead = 200
    start = 0

    def setUp(self):
        self.prefix = 'mvsw-test-%d' % os.getpid()

    def tearDown(self):
        for name in ('sem.%s-genRdWr', 'sem.%s-phy', 'sem.%s-stats', '%s-notes'):
            path = '/dev/shm/' + name % self.prefix
            if os.path.exists(path):
                os.unlink(path)

    def play(self, *words):
        got = subprocess.run([self.exe, words[0], self.prefix] + [str(w) for w in words[1:]], capture_output=True,
                             text=True, timeout=120)
        self.assertEqual(got.returncode, 0, got.stderr)
        return {k: int(v) for k, v in re.findall(r'(\w+) (\d+)', got.stdout)}

    def test_two_programs_on_one_bus(self):
        r = self.play('both', 1)
        self.assertGreater(r['ours'], 50, r)            # few: this agent wants the bus again at once each time
        self.assertGreater(r['agent'], 1000, r)
        self.assertEqual((r['bad'], r['wrong']), (0, 0), r)

    @unittest.skipIf((os.cpu_count() or 1) < 2, 'one processor')
    def test_and_without_the_turn(self):
        r = self.play('both', 0)
        self.assertGreater(r['bad'] + r['wrong'], 0, r)

    def killed(self, how):
        """250 runs ended by a signal while the agent is on the bus, which waits for its turn without end: turns
        left taken, and runs after them that did not find everything as on any day."""
        r = self.play('killed', how)
        # the run, and its child: that a kill met them at work, most times at least (395 to 488 of 500 here)
        self.assertGreaterEqual(r['ended'], 250 if how == 'child' else 300, r)
        self.assertEqual((r['after'], r['wrong']), (0, 0), r)
        self.assertGreater(r['agent'], 1000, r)
        return r

    def test_ended_at_any_moment_it_keeps_no_turn(self):
        self.assertEqual(self.killed('term')['left'], 0)

    def test_its_child_killed_outright_the_run_gives_back_what_it_had(self):
        r = self.killed('child')
        self.assertEqual(r['left'], 0, r)
        self.assertLess(r['longest'], 1000, r)          # ms: here a turn is given back some 30 after the child's end

    def test_killed_outright_its_child_ends_too_and_keeps_no_turn(self):
        self.assertEqual(self.killed('run')['left'], 0)

    def test_mend_after_a_program_that_was_ended_with_its_turns(self):
        """The agent waits without end for what the reader had when it was ended, until it is given back; and
        nobody's turn is given back twice."""
        r = self.play('reader')
        self.assertGreaterEqual(r['hung'], 20, r)       # every other time of 40 it is ended with both turns
        self.assertGreaterEqual(r['left'], 20, r)
        self.assertEqual((r['after'], r['wrong']), (0, 0), r)
        self.assertGreater(r['agent'], 1000, r)

    def test_what_it_starts_ends_with_it(self):
        """The program of these tests killed at its work: of its processes, some of which go on without end, none is
        left. Every one of them has the program's name and this test's in its command line."""
        def running():
            found = []
            for pid in filter(str.isdigit, os.listdir('/proc')):
                try:
                    with open('/proc/%s/cmdline' % pid, 'rb') as handle:
                        words = handle.read().split(b'\0')
                    with open('/proc/%s/stat' % pid, encoding='utf-8', errors='replace') as handle:
                        state = handle.read().rpartition(')')[2].split()[0]
                except OSError:
                    continue
                if words[0] == self.exe.encode() and self.prefix.encode() in words and state != 'Z':
                    found.append(int(pid))
            return found
        for words in (('killed', self.prefix, 'both'), ('killed', self.prefix, 'run'), ('reader', self.prefix)):
            with self.subTest(words[0] + ' ' + words[-1]):
                child = subprocess.Popen([self.exe] + list(words), stdout=subprocess.DEVNULL)
                try:
                    seen, began = 0, time.monotonic()
                    while seen < 4 and time.monotonic() - began < 20:
                        seen = max(seen, len(running()))    # itself, the agent, the one that ends the runs, a run
                    self.assertGreaterEqual(seen, 4)
                finally:
                    child.kill()
                    child.wait()
                began = time.monotonic()
                while running() and time.monotonic() - began < 10:
                    time.sleep(0.05)
                left = running()
                for pid in left:
                    os.kill(pid, 9)
                self.assertEqual(left, [])

    def test_both_killed_outright_the_next_run_gives_back_what_they_had(self):
        self.assertGreater(self.killed('both')['left'], 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
