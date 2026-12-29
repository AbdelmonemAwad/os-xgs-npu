/*-
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 * this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 * translation into any human or programming language, a rewording, a restructuring or a rewrite,
 * and anything an automated system - a machine-learning model, a code or text generator - produces
 * with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * mvsw - talk to the Marvell switch behind an XGS appliance's panel ports, from the coprocessor.
 *
 * WHY THIS EXISTS. The switch is reachable from the coprocessor and only from there, and the first
 * way it was reached was a shell loop driving the SMI controller's registers through busybox
 * `devmem` over a 115200 console. That works for a read or two and is not good enough for anything
 * else: roughly half the reads came back wrong - a register reading 0x007f on one pass and 0x0000
 * on the next - because nothing was polling the controller's busy bit properly between operations.
 * A read-modify-write built on a bad read then wrote 0 | 3 into a port's control register and took
 * down a working gigabit link.
 *
 * `/dev/mvmdio-uio` removes the whole problem. It is a character device from the vendor's own
 * `mvmdio_uio` module, and its read and write paths call the kernel's `mdiobus_read` and
 * `mdiobus_write` - so the controller handshake is the kernel's business rather than a shell
 * loop's. The interface is one struct, passed in the buffer of a read (which fills in `data`) or of
 * a write:
 *
 *	struct { int bus_id; int phy_id; int reg; unsigned short data; }
 *
 * A read must have that buffer already carrying bus, phy and reg, because the driver copies the
 * request out of it before it does anything. That is why this cannot be `dd`, a shell, or the
 * coprocessor's Lua: all of them hand the kernel a buffer whose contents they do not control.
 *
 * WHY IT HAS NO LIBC. The appliance's coprocessor runs glibc 2.27 and has a `cc` with no `cc1`, so
 * nothing can be built there; the only cross toolchain available targets a far newer glibc, whose
 * dynamic binaries will not load there and whose static ones are seven hundred kilobytes - and the
 * only way onto the box is base64 through that same 115200 console. Freestanding, this is a few
 * kilobytes: seventeen system calls and a hex printer, and it runs on any aarch64 Linux.
 *
 *	aarch64-linux-gnu-gcc -Os -nostdlib -static -o mvsw mvsw.c
 *
 * WHAT IT KNOWS ABOUT THE SWITCH, and every number came out of the vendor's own sources rather than
 * a datasheet or a guess:
 *
 *   - The board file names the addressing, in the format the BSP's own parser defines:
 *     `npu0.device1.mdio=mdio22:0:2` is clause 22, MDIO bus 0, SMI address 2.
 *   - One SMI address means MULTI-CHIP addressing: register 0 at that address is a command and
 *     register 1 is its data. From umsd's include/driver/msdHwAccess.h: busy 0x8000, clause at bit
 *     12, operation at bit 10 (2 read, 1 write), device at bit 5, register at bit 0.
 *   - The internal PHYs are reached the same way again, through Global2 (device 0x1C) registers
 *     0x18 and 0x19, the SMI PHY Command and Data.
 *   - A 1G copper port needs exactly two things, which is what the vendor's own `umsd_port_up`
 *     does: the port control register's bits [1:0] set to 3, and bit 11 of the port's internal PHY
 *     register 0 cleared. The PHY address is the port number.
 *
 * THE PAGE IS THE TRAP. Reading a copper PHY returns flat zeros - not 0xffff, which would mean
 * nobody home - until register 22 is set to page 0. The vendor's routine saves register 22, does
 * its paged write and puts the page back, and that is why. An hour went into concluding there was
 * no PHY there at all before the page was tried.
 */

typedef unsigned long u64;
typedef unsigned int u32;
typedef unsigned short u16;
typedef long ssize_t_;

#define	AT_FDCWD	-100
#define	O_RDONLY	0
#define	O_RDWR		2
#define	O_CREAT		0100
#define	SIG_BLOCK	0
#define	SIG_SETMASK	2
#define	SIGTERM		15
#define	SIGCHLD		17
#define	SEEK_END	2
#define	PROT_BOTH	3		/* read and written */
#define	MAP_SHARED	1
#define	FUTEX_WAKE	1
#define	CLOCK_MONOTONIC	1
#define	PR_SET_PDEATHSIG 1		/* the signal at the parent's end */

#define	SYS_ftruncate	46
#define	SYS_openat	56
#define	SYS_close	57
#define	SYS_lseek	62
#define	SYS_read	63
#define	SYS_write	64
#define	SYS_exit_group	94
#define	SYS_futex	98
#define	SYS_nanosleep	101
#define	SYS_clock_gettime 113
#define	SYS_rt_sigprocmask 135
#define	SYS_prctl	167
#define	SYS_getpid	172
#define	SYS_getppid	173
#define	SYS_clone	220
#define	SYS_mmap	222
#define	SYS_wait4	260

static long
syscall6(long n, long a, long b, long c, long d, long e, long f)
{
	register long x8 __asm__("x8") = n;
	register long x0 __asm__("x0") = a;
	register long x1 __asm__("x1") = b;
	register long x2 __asm__("x2") = c;
	register long x3 __asm__("x3") = d;
	register long x4 __asm__("x4") = e;
	register long x5 __asm__("x5") = f;

	__asm__ __volatile__("svc #0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5) :
	    "memory");
	return (x0);
}

#define	syscall4(n, a, b, c, d)	syscall6(n, a, b, c, d, 0, 0)

static long	sys_read(int fd, void *p, u64 n)  { return (syscall4(SYS_read, fd, (long)p, n, 0)); }
static long	sys_write(int fd, const void *p, u64 n) { return (syscall4(SYS_write, fd, (long)p, n, 0)); }
static long	sys_close(int fd)		 { return (syscall4(SYS_close, fd, 0, 0, 0)); }
static long	sys_open(const char *p, int fl, int m) { return (syscall4(SYS_openat, AT_FDCWD, (long)p, fl, m)); }
static void	sys_exit(int c)			 { syscall4(SYS_exit_group, c, 0, 0, 0); for (;;) ; }

/* What a turn takes: a file's length, the file shared in memory, one woken, the time, a nap, signals, a child. */
static long	sys_length(int fd)		 { return (syscall4(SYS_lseek, fd, 0, SEEK_END, 0)); }

static u64 *
sys_share(int fd)
{
	long p = syscall6(SYS_mmap, 0, 32, PROT_BOTH, MAP_SHARED, fd, 0);

	return (p < 0 && p > -4096 ? 0 : (u64 *)p);
}

static long	sys_lengthen(int fd, long n)	 { return (syscall4(SYS_ftruncate, fd, n, 0, 0)); }
static void	sys_wake(u64 *w)		 { (void)syscall4(SYS_futex, (long)w, FUTEX_WAKE, 1, 0); }

static long
sys_ms(void)
{
	long t[2] = { 0, 0 };

	(void)syscall4(SYS_clock_gettime, CLOCK_MONOTONIC, (long)t, 0, 0);
	return (t[0] * 1000 + t[1] / 1000000);
}

static void
sys_nap(void)
{
	long t[2] = { 0, 100000 };	/* a tenth of a millisecond */

	(void)syscall4(SYS_nanosleep, (long)t, 0, 0, 0);
}

static long	sys_me(void)			 { return (syscall4(SYS_getpid, 0, 0, 0, 0)); }
static long	sys_fork(void)			 { return (syscall4(SYS_clone, SIGCHLD, 0, 0, 0)); }

/* A child's first step: it ends when its parent does, at the next moment it holds no signal back. */
static void
sys_with(long parent)
{
	(void)syscall4(SYS_prctl, PR_SET_PDEATHSIG, SIGTERM, 0, 0);
	if (syscall4(SYS_getppid, 0, 0, 0, 0) != parent)
		sys_exit(1);
}

static void
sys_wait(long pid, int *how)
{
	while (syscall4(SYS_wait4, pid, (long)how, 0, 0) == -4 /* interrupted */)
		;
}

/* Every signal held back, or let through again as before the first of the calls that held them. */
static void
sys_signals(int hold)
{
	static u64 before;
	static int held;
	u64 all = ~0ul;

	if (hold && held++ == 0)
		(void)syscall4(SYS_rt_sigprocmask, SIG_BLOCK, (long)&all, (long)&before, 8);
	else if (!hold && --held == 0)
		(void)syscall4(SYS_rt_sigprocmask, SIG_SETMASK, (long)&before, 0, 8);
}

/* ------------------------------------------------------------------ the smallest possible output */

static void
out(const char *s)
{
	u64 n = 0;

	while (s[n] != '\0')
		n++;
	(void)sys_write(1, s, n);
}

static void
outhex(u16 v)
{
	static const char d[] = "0123456789abcdef";
	char b[7];

	b[0] = '0'; b[1] = 'x';
	b[2] = d[(v >> 12) & 0xf];
	b[3] = d[(v >> 8) & 0xf];
	b[4] = d[(v >> 4) & 0xf];
	b[5] = d[v & 0xf];
	b[6] = '\0';
	out(b);
}

static void
outdec(int v)
{
	char b[12];
	int i = 11;

	b[i] = '\0';
	if (v == 0)
		b[--i] = '0';
	while (v > 0) {
		b[--i] = (char)('0' + v % 10);
		v /= 10;
	}
	out(&b[i]);
}

static void
outu64(u64 v)
{
	char b[21];
	int i = 20;

	b[i] = '\0';
	if (v == 0)
		b[--i] = '0';
	while (v > 0) {
		b[--i] = (char)('0' + v % 10);
		v /= 10;
	}
	out(&b[i]);
}

/* Accepts decimal, or hex with a 0x prefix. Returns -1 on anything it does not understand. */
static int
parse(const char *s)
{
	int v = 0, base = 10;

	if (s == 0 || s[0] == '\0')
		return (-1);
	if (s[0] == '0' && (s[1] == 'x' || s[1] == 'X')) {
		base = 16;
		s += 2;
	}
	while (*s != '\0') {
		int d;

		if (*s >= '0' && *s <= '9')
			d = *s - '0';
		else if (base == 16 && *s >= 'a' && *s <= 'f')
			d = *s - 'a' + 10;
		else if (base == 16 && *s >= 'A' && *s <= 'F')
			d = *s - 'A' + 10;
		else
			return (-1);
		v = v * base + d;
		s++;
	}
	return (v);
}

static int
streq(const char *a, const char *b)
{
	while (*a != '\0' && *a == *b) {
		a++;
		b++;
	}
	return (*a == *b);
}

/* ------------------------------------------------------------------------------- the device */

#define	MVMDIO_DEV	"/dev/mvmdio-uio"

/* The driver's own struct, copied from mvmdio_uio.c so the layout cannot drift. */
struct mii_data {
	int	bus_id;
	int	phy_id;
	int	reg;
	u16	data;
};

/* umsd include/driver/msdHwAccess.h */
#define	SMI_BUSY	0x8000
#define	SMI_MODE_BIT	12
#define	SMI_OP_BIT	10
#define	SMI_DEV_BIT	5
#define	SMI_CLAUSE22	1
#define	SMI_OP_WRITE	1
#define	SMI_OP_READ22	2

/* umsd dev/amethyst/include/driver/Amethyst_msdDrvSwRegs.h */
#define	GLOBAL1_DEV		0x1B
#define	GLOBAL2_DEV		0x1C
#define	REG_SMI_PHY_CMD		0x18
#define	REG_SMI_PHY_DATA	0x19
#define	REG_PORT_STATUS		0x00
#define	REG_SWITCH_ID		0x03
#define	REG_PORT_CONTROL	0x04
#define	REG_PORT_VLAN_MAP	0x06

#define	PHY_CONTROL_REG		0
#define	PHY_PAGE_REG		22
#define	PHY_POWER_DOWN		(1u << 11)

#define	PORT_STATE_MASK		0x3
#define	PORT_FORWARDING		3
#define	PORT_STATUS_LINK	(1u << 11)

static int fd = -1;
static int bus;			/* the MDIO bus the switch is on */
static int smi;			/* the switch's own SMI address */

/*
 * ONE AT A TIME ON THE BUS (issue 1504). An access is two steps, a command and then its data, and the
 * coprocessor's network agent follows the front ports' links through the same two registers. Unless
 * they take turns each can be handed the other's answer. One read in twelve by this tool came back
 * wrong on the XGS 136 (2026-12-29), and the agent calls a port without a cable up, or a linked one
 * down, for seconds or for minutes after an answer that was meant for us (issue 1240). Reading three
 * times helps this tool; it never helped the agent.
 *
 * The coprocessor's own programs take turns by named semaphores: one for an access, and one more for each
 * group of registers that is itself reached by a command and its data - the PHYs', the counters'. This
 * tool takes the same ones in the same order, the group's and then the access's. A named semaphore is a
 * file in /dev/shm holding the C library's sem_t; on a 64-bit machine its first word has the count in
 * the low half and the number of those who wait for it in the high one, and the count is 1 while nobody
 * has it. No such file: none of those programs has started, so there is nobody to take turns with.
 *
 * MOST OF THEM WAIT FOR A TURN WITHOUT END, so a run of this tool must not go away with one. On an XGS
 * 3300 on 2026-12-29 a run killed in the middle of an access stopped the switch's agent and three more
 * programs there, and the network agent answered the host no more, until the turn was given back by hand.
 * So:
 *
 * - A turn is held for one access, or for the few that make one of the PHYs' or the counters', and
 *   signals are held back meanwhile.
 * - One signal nothing holds back. So the work is done by a child, and the run itself waits for its end
 *   and gives back what a killed one has left. When the run is killed its child ends too, once it has
 *   given back what it has.
 * - Who has a turn is noted in TURN_NOTES, before it is taken and until after it is given back, so that
 *   the next run gives back what is left by one that was killed together with its child. It looks at the
 *   start and again while it waits: a killed process still ends for a moment. And only a turn that stays
 *   taken for more than a second: a run killed just after it gave its turn back leaves the note alone, and
 *   that turn can be another program's by then. In eleven minutes on each of two appliances nobody had one
 *   for longer than 50 ms.
 * - A turn is looked at every tenth of a millisecond and never waited for in the queue: a run that ends
 *   while it waits leaves nothing behind there.
 * - After three seconds without it nothing more is read or written, and the tool says so. It is not
 *   taken from the one that has it: a program that stopped between a command and its data still wants
 *   them, and a turn given back twice would let two in from then on.
 */
#define	TURN_NOTES	"/dev/shm/os-xgs-npu.mvsw"
#define	TURN_MOST	3000		/* ms */
#define	TURN_LEFT	7500		/* naps, 1.2 seconds: far longer than anybody has a turn */

struct turn {
	const char	*path;
	u64		*sem;		/* 0 where there is none */
	int		held;		/* how many times over */
};

static struct turn turn_access = { "/dev/shm/sem.mvmdio-uio-genRdWr", 0, 0 };
static struct turn turn_phy = { "/dev/shm/sem.mvmdio-uio-phy", 0, 0 };
static struct turn turn_stats = { "/dev/shm/sem.mvmdio-uio-stats", 0, 0 };
static struct turn *const turn_all[] = { &turn_access, &turn_phy, &turn_stats };
#define	TURNS		3
static u64 *turn_notes;		/* for each of them the run that has it or is about to take it, or 0 */
static u64 turn_me;		/* this process, for a note */
static int turn_lost;		/* waited for in vain, and not again */

static u64 *
turn_note(struct turn *t)
{
	int k = 0;

	while (turn_all[k] != t)
		k++;
	return (&turn_notes[k]);
}

/* Given back, and one that waits for it woken. */
static u64
turn_back(struct turn *t)
{
	u64 v = __atomic_fetch_add(t->sem, 1, __ATOMIC_RELEASE);

	if ((v >> 32) != 0)
		sys_wake(t->sem);
	return (v);
}

/* A note changed from one process to another, or to nobody: 1 when it was the first one's. */
static int
turn_noted(u64 *note, u64 from, u64 to)
{
	return (__atomic_compare_exchange_n(note, &from, to, 0, __ATOMIC_ACQ_REL, __ATOMIC_RELAXED));
}

/*
 * Whether that process is a run of this tool at work: not one that has ended and is still to be collected by
 * its parent, nor another program that has the number by now.
 */
static int
turn_there(u64 who)
{
	char b[64];
	int f, i = 32, n;

	for (n = 0; n < 6; n++)
		b[32 + n] = "/stat"[n];
	do
		b[--i] = (char)('0' + who % 10);
	while ((who /= 10) != 0);
	for (n = 5; n >= 0; n--)
		b[--i] = "/proc/"[n];
	if ((f = (int)sys_open(&b[i], O_RDONLY, 0)) < 0)
		return (0);
	n = (int)sys_read(f, b, sizeof(b));
	(void)sys_close(f);
	/* its number, its name and its state: "4455 (mvsw) S 4454 ..." */
	for (i = 0; i < n && b[i] != '('; i++)
		;
	if (i + 5 > n || b[i + 1] != 'm' || b[i + 2] != 'v' || b[i + 3] != 's' || b[i + 4] != 'w')
		return (0);
	while (i < n && b[i] != ')')
		i++;
	return (i + 2 < n && b[i + 2] != 'Z' && b[i + 2] != 'X');
}

/*
 * What a run that is no more had when it ended: gone's, or with 0 that of any run that is not there. One
 * that ended just before it took a turn, or just after it gave it back, has a note and no turn: so the
 * turn has to stay taken first, for longer than anybody has it; those of one run are looked at together.
 * The note is this process's meanwhile, for the one that mends what this one leaves.
 */
static void
turn_mend(u64 gone)
{
	u64 who[TURNS];
	int k, left = 0, n;		/* left: a bit for each that was taken at every look */

	for (k = 0; k < TURNS; k++) {
		who[k] = __atomic_load_n(&turn_notes[k], __ATOMIC_ACQUIRE);
		if (turn_all[k]->sem == 0 || who[k] == 0 || (gone != 0 ? who[k] != gone : turn_there(who[k])))
			who[k] = 0;
		else
			left |= 1 << k;
	}
	for (n = 0; n <= TURN_LEFT && left != 0; n++) {
		if (n != 0)
			sys_nap();
		for (k = 0; k < TURNS; k++)
			if ((left & 1 << k) != 0 && (u32)__atomic_load_n(turn_all[k]->sem, __ATOMIC_RELAXED) != 0)
				left &= ~(1 << k);
	}
	for (k = 0; k < TURNS; k++) {
		if (who[k] == 0)
			continue;
		sys_signals(1);
		if (turn_noted(&turn_notes[k], who[k], turn_me)) {
			if ((left & 1 << k) != 0)
				(void)turn_back(turn_all[k]);
			(void)turn_noted(&turn_notes[k], turn_me, 0);
		}
		sys_signals(0);
	}
}

/* The turns there are here, and what an earlier run has left of them. -1 when no note can be kept. */
static int
turn_find(void)
{
	int f, k, any = 0;

	for (k = 0; k < TURNS; k++) {
		if ((f = (int)sys_open(turn_all[k]->path, O_RDWR, 0)) < 0)
			continue;
		if (sys_length(f) >= (long)sizeof(u64))
			turn_all[k]->sem = sys_share(f);
		any |= turn_all[k]->sem != 0;
		(void)sys_close(f);
	}
	if (!any)
		return (0);
	if ((f = (int)sys_open(TURN_NOTES, O_RDWR | O_CREAT, 0600)) < 0)
		return (-1);
	if (sys_length(f) >= 32 || sys_lengthen(f, 32) == 0)
		turn_notes = sys_share(f);
	(void)sys_close(f);
	if (turn_notes == 0)
		return (-1);
	turn_me = (u64)sys_me();
	turn_mend(turn_me);		/* a run of before had this number */
	turn_mend(0);
	return (1);
}

static int
turn_take(struct turn *t)
{
	long since = 0;
	int naps = 0;
	u64 v;

	if (turn_lost)
		return (-1);
	if (t->sem == 0 || t->held++ > 0)
		return (0);
	for (;;) {
		sys_signals(1);
		v = __atomic_load_n(t->sem, __ATOMIC_RELAXED);
		if ((u32)v != 0 && turn_noted(turn_note(t), 0, turn_me)) {
			while ((u32)v != 0)
				if (__atomic_compare_exchange_n(t->sem, &v, v - 1, 0, __ATOMIC_ACQ_REL,
				    __ATOMIC_RELAXED))
					return (0);
			(void)turn_noted(turn_note(t), turn_me, 0);
		}
		sys_signals(0);
		if (since == 0)
			since = sys_ms();
		else if (sys_ms() - since > TURN_MOST) {
			t->held--;
			turn_lost = 1;
			out("the switch's bus stayed taken by the coprocessor's own programs\n");
			return (-1);
		}
		sys_nap();
		if (++naps % 64 == 0)		/* every ten milliseconds */
			turn_mend(0);
	}
}

/* Given back, and whoever waits for it let in first. */
static void
turn_give(struct turn *t)
{
	u64 v;

	if (t->sem == 0 || --t->held > 0)
		return;
	v = turn_back(t);
	(void)turn_noted(turn_note(t), turn_me, 0);
	sys_signals(0);
	if ((v >> 32) != 0)
		sys_nap();
}

/*
 * The work in a child from here on: 0 in it. In the run itself, once the child has ended and what a killed
 * one has left is given back, how it ended, for the exit. -1 when there is no child: then without one.
 */
static int
turn_watch(int *ended)
{
	long child;
	int how = 0;

	if ((child = sys_fork()) == 0) {
		sys_with((long)turn_me);
		turn_me = (u64)sys_me();
		return (0);
	}
	if (child < 0)
		return (-1);
	sys_wait(child, &how);
	turn_mend((u64)child);
	*ended = (how & 0x7f) != 0 ? 128 + (how & 0x7f) : (how >> 8) & 0xff;
	return (1);
}

/*
 * A TURN LEFT BY ONE OF THE COPROCESSOR'S OWN PROGRAMS. Nobody there gives back what one had that was ended:
 * whoever asks for that turn next waits without end, and the network agent answers the host no more. On an
 * XGS 3300 on 2026-12-29 the coprocessor's own reader of the PHYs' temperatures, ended by a signal, left one
 * 13 times of 34 (issue 1534). "turns mend" gives back a turn that stays taken for ten seconds without a
 * break. In eleven minutes on each of two appliances nobody had one for longer than 50 ms.
 *
 * The turn for an access alone at first, and then ten seconds more for the others: a program that has a
 * group's may only be waiting for that one. And a count above one is taken down to one: that is what is left
 * when the one that had a turn was alive after all, and has given it back as well.
 *
 * Nothing in the first ten minutes after the coprocessor's start: how long its programs have a turn while they
 * set the ports up has not been measured.
 */
#define	TURN_DEAD	10000		/* ms */
#define	TURN_START	600		/* s */
#define	TURN_NAMES	11

static const struct {
	const char	*path, *what;
} turn_names[TURN_NAMES] = {
	{ "/dev/shm/sem.mvmdio-uio-genRdWr", "an access" },
	{ "/dev/shm/sem.mvmdio-uio-phy", "the PHYs" },
	{ "/dev/shm/sem.mvmdio-uio-stats", "the counters" },
	{ "/dev/shm/sem.mvmdio-uio-atu", "the addresses" },
	{ "/dev/shm/sem.mvmdio-uio-vtu", "the VLANs" },
	{ "/dev/shm/sem.mvmdio-uio-tbl", "the trunks" },
	{ "/dev/shm/sem.mvmdio-uio-pirl", "the rate limits" },
	{ "/dev/shm/sem.mvmdio-uio-eeprom", "the EEPROM" },
	{ "/dev/shm/sem.mvmdio-uio-ptp", "the time stamps" },
	{ "/dev/shm/sem.mvmdio-uio-ptpMode", "the time stamps' mode" },
	{ "/dev/shm/sem.mvmdio-uio-ptpTod", "the time of day" },
};

static int
turns_mend(void)
{
	u64 *sem[TURN_NAMES], v;
	long since;
	int f, given = 0, k, left, round, there = 0;

	if (sys_ms() / 1000 < TURN_START) {
		out("the coprocessor started ");
		outdec((int)(sys_ms() / 1000));
		out(" s ago: no turn is given back before ");
		outdec(TURN_START);
		out("\n");
		return (-1);
	}
	for (k = 0; k < TURN_NAMES; k++) {
		sem[k] = 0;
		if ((f = (int)sys_open(turn_names[k].path, O_RDWR, 0)) < 0)
			continue;
		if (sys_length(f) >= (long)sizeof(u64))
			sem[k] = sys_share(f);
		(void)sys_close(f);
		if (sem[k] != 0)
			there |= 1 << k;
	}
	for (round = 0; round < 3; round++) {
		left = there;
		for (since = sys_ms(); left != 0 && sys_ms() - since < TURN_DEAD; sys_nap())
			for (k = 0; k < TURN_NAMES; k++) {
				if (sem[k] == 0 || (u32)(v = __atomic_load_n(sem[k], __ATOMIC_RELAXED)) == 0)
					continue;
				left &= ~(1 << k);
				while ((u32)v > 1)
					if (__atomic_compare_exchange_n(sem[k], &v, v - 1, 0, __ATOMIC_ACQ_REL,
					    __ATOMIC_RELAXED)) {
						out("one turn too many, taken away: ");
						out(turn_names[k].what);
						out("\n");
						v--;
					}
			}
		if (left == 0)
			break;
		if ((left & 1) != 0)
			left = 1;
		for (k = 0; k < TURN_NAMES; k++)
			if ((left & 1 << k) != 0) {
				if ((__atomic_fetch_add(sem[k], 1, __ATOMIC_RELEASE) >> 32) != 0)
					sys_wake(sem[k]);
				out("a turn that was left taken, given back: ");
				out(turn_names[k].what);
				out("\n");
				given++;
			}
	}
	if (given == 0)
		out("no turn is left taken\n");
	/* One that waits for a turn that is free: whoever gave it back ended before it woke anybody. */
	for (k = 0; k < TURN_NAMES; k++)
		if (sem[k] != 0 && (u32)(v = __atomic_load_n(sem[k], __ATOMIC_RELAXED)) != 0 && (v >> 32) != 0)
			sys_wake(sem[k]);
	return (0);
}

static int
mdio_read(int phy, int reg, u16 *outv)
{
	struct mii_data m;

	m.bus_id = bus;
	m.phy_id = phy;
	m.reg = reg;
	m.data = 0;
	if (sys_read(fd, &m, sizeof(m)) != (long)sizeof(m)) {
		out("mdio read failed\n");
		return (-1);
	}
	*outv = m.data;
	return (0);
}

static int
mdio_write(int phy, int reg, u16 val)
{
	struct mii_data m;

	m.bus_id = bus;
	m.phy_id = phy;
	m.reg = reg;
	m.data = val;
	if (sys_write(fd, &m, sizeof(m)) != (long)sizeof(m)) {
		out("mdio write failed\n");
		return (-1);
	}
	return (0);
}

/*
 * Wait for the switch's own command register to go idle. The kernel serialises the MDIO controller;
 * this is a different busy bit, inside the switch, and it is the one the shell version never waited
 * on properly.
 */
static int
sw_wait(void)
{
	u16 v;
	int i;

	for (i = 0; i < 1000; i++) {
		if (mdio_read(smi, 0, &v) != 0)
			return (-1);
		if ((v & SMI_BUSY) == 0)
			return (0);
	}
	out("switch command register stayed busy\n");
	return (-1);
}

/* One access, with the bus this tool's for as long as it takes. */
static int
sw_read(int dev, int reg, u16 *outv)
{
	u16 cmd;
	int rc;

	cmd = (u16)(SMI_BUSY | (SMI_CLAUSE22 << SMI_MODE_BIT) | (SMI_OP_READ22 << SMI_OP_BIT) |
	    ((dev & 0x1f) << SMI_DEV_BIT) | (reg & 0x1f));
	if (turn_take(&turn_access) != 0)
		return (-1);
	rc = sw_wait() != 0 || mdio_write(smi, 0, cmd) != 0 || sw_wait() != 0 ||
	    mdio_read(smi, 1, outv) != 0 ? -1 : 0;
	turn_give(&turn_access);
	return (rc);
}

static int
sw_write(int dev, int reg, u16 val)
{
	u16 cmd;
	int rc;

	cmd = (u16)(SMI_BUSY | (SMI_CLAUSE22 << SMI_MODE_BIT) | (SMI_OP_WRITE << SMI_OP_BIT) |
	    ((dev & 0x1f) << SMI_DEV_BIT) | (reg & 0x1f));
	if (turn_take(&turn_access) != 0)
		return (-1);
	rc = sw_wait() != 0 || mdio_write(smi, 1, val) != 0 || mdio_write(smi, 0, cmd) != 0 ||
	    sw_wait() != 0 ? -1 : 0;
	turn_give(&turn_access);
	return (rc);
}

/* The internal PHYs, through Global2's SMI PHY command and data. */
static int
phy_wait(void)
{
	u16 v;
	int i;

	for (i = 0; i < 1000; i++) {
		if (sw_read(GLOBAL2_DEV, REG_SMI_PHY_CMD, &v) != 0)
			return (-1);
		if ((v & SMI_BUSY) == 0)
			return (0);
	}
	out("SMI PHY command register stayed busy\n");
	return (-1);
}

static int
phy_read(int phy, int reg, u16 *outv)
{
	u16 cmd;

	if (phy_wait() != 0)
		return (-1);
	cmd = (u16)(SMI_BUSY | (SMI_CLAUSE22 << SMI_MODE_BIT) | (SMI_OP_READ22 << SMI_OP_BIT) |
	    ((phy & 0x1f) << SMI_DEV_BIT) | (reg & 0x1f));
	if (sw_write(GLOBAL2_DEV, REG_SMI_PHY_CMD, cmd) != 0)
		return (-1);
	if (phy_wait() != 0)
		return (-1);
	return (sw_read(GLOBAL2_DEV, REG_SMI_PHY_DATA, outv));
}

static int
phy_write(int phy, int reg, u16 val)
{
	u16 cmd;

	if (phy_wait() != 0)
		return (-1);
	if (sw_write(GLOBAL2_DEV, REG_SMI_PHY_DATA, val) != 0)
		return (-1);
	cmd = (u16)(SMI_BUSY | (SMI_CLAUSE22 << SMI_MODE_BIT) | (SMI_OP_WRITE << SMI_OP_BIT) |
	    ((phy & 0x1f) << SMI_DEV_BIT) | (reg & 0x1f));
	if (sw_write(GLOBAL2_DEV, REG_SMI_PHY_CMD, cmd) != 0)
		return (-1);
	return (phy_wait());
}

/*
 * A paged PHY access: save the page, do the work on the page asked for, put the page back. Register
 * 0 reads as flat zero from whatever page the switch happened to leave selected, which is the trap
 * this whole comment block exists for.
 */
static int
phy_read_paged(int phy, int page, int reg, u16 *outv)
{
	u16 saved;
	int rc;

	if (turn_take(&turn_phy) != 0)
		return (-1);
	rc = phy_read(phy, PHY_PAGE_REG, &saved) != 0 || phy_write(phy, PHY_PAGE_REG, (u16)page) != 0 ||
	    phy_read(phy, reg, outv) != 0 || phy_write(phy, PHY_PAGE_REG, saved) != 0 ? -1 : 0;
	turn_give(&turn_phy);
	return (rc);
}

static int
phy_write_paged(int phy, int page, int reg, u16 val)
{
	u16 saved;
	int rc;

	if (turn_take(&turn_phy) != 0)
		return (-1);
	rc = phy_read(phy, PHY_PAGE_REG, &saved) != 0 || phy_write(phy, PHY_PAGE_REG, (u16)page) != 0 ||
	    phy_write(phy, reg, val) != 0 || phy_write(phy, PHY_PAGE_REG, saved) != 0 ? -1 : 0;
	turn_give(&turn_phy);
	return (rc);
}

/*
 * Bring a copper port up or down: the vendor's umsd_port_up for a 1G port, which is the bridging
 * state and then the PHY's power. Read-modify-write on both, because only some of the bits are
 * ours - and now that the reads are reliable, read-modify-write is safe again.
 */
static int
port_up(int port, int up)
{
	u16 v;
	int rc;

	if (sw_read(port, REG_PORT_CONTROL, &v) != 0)
		return (-1);
	v = (u16)((v & ~PORT_STATE_MASK) | (up ? PORT_FORWARDING : 0));
	if (sw_write(port, REG_PORT_CONTROL, v) != 0)
		return (-1);

	if (turn_take(&turn_phy) != 0)
		return (-1);
	rc = phy_read_paged(port, 0, PHY_CONTROL_REG, &v);
	if (rc == 0) {
		v = (u16)(up ? (v & ~PHY_POWER_DOWN) : (v | PHY_POWER_DOWN));
		rc = phy_write_paged(port, 0, PHY_CONTROL_REG, v);
	}
	turn_give(&turn_phy);
	return (rc);
}

/*
 * Clause 45, for the SERDES ports.
 *
 * The two SFP cages are switch ports 9 and 10, and they have no copper PHY - so the page-and-power
 * sequence above does not reach them. The vendor's umsd_port_up takes its other branch for these:
 * three read-modify-writes on clause-45 device 4, which is what wakes the SERDES.
 *
 * The command word is the same register as clause 22, built differently. From
 * Amethyst_msdGetSMIC45PhyReg_MultiChip: the register address goes into the DATA register and the
 * command's low field carries the clause-45 DEVICE number instead, with the mode bit clear -
 * MSD_SMI_CLAUSE45 is 0, so these words are 0x8000-based where the clause-22 ones are 0x9800.
 * An access is two commands: WRITE_ADDR to set the address, then READ_45 or WRITE.
 */
#define	SMI_OP_WRITE_ADDR	0
#define	SMI_OP_READ45		3

static int
c45_addr(int phy, int dev, u16 reg)
{
	u16 cmd;

	if (phy_wait() != 0)
		return (-1);
	if (sw_write(GLOBAL2_DEV, REG_SMI_PHY_DATA, reg) != 0)
		return (-1);
	cmd = (u16)(SMI_BUSY | (SMI_OP_WRITE_ADDR << SMI_OP_BIT) |
	    ((phy & 0x1f) << SMI_DEV_BIT) | (dev & 0x1f));
	if (sw_write(GLOBAL2_DEV, REG_SMI_PHY_CMD, cmd) != 0)
		return (-1);
	return (phy_wait());
}

static int
c45_read(int phy, int dev, u16 reg, u16 *outv)
{
	u16 cmd;
	int rc;

	cmd = (u16)(SMI_BUSY | (SMI_OP_READ45 << SMI_OP_BIT) |
	    ((phy & 0x1f) << SMI_DEV_BIT) | (dev & 0x1f));
	if (turn_take(&turn_phy) != 0)
		return (-1);
	rc = c45_addr(phy, dev, reg) != 0 || sw_write(GLOBAL2_DEV, REG_SMI_PHY_CMD, cmd) != 0 ||
	    phy_wait() != 0 || sw_read(GLOBAL2_DEV, REG_SMI_PHY_DATA, outv) != 0 ? -1 : 0;
	turn_give(&turn_phy);
	return (rc);
}

static int
c45_write(int phy, int dev, u16 reg, u16 val)
{
	u16 cmd;
	int rc;

	cmd = (u16)(SMI_BUSY | (SMI_OP_WRITE << SMI_OP_BIT) |
	    ((phy & 0x1f) << SMI_DEV_BIT) | (dev & 0x1f));
	if (turn_take(&turn_phy) != 0)
		return (-1);
	rc = c45_addr(phy, dev, reg) != 0 || sw_write(GLOBAL2_DEV, REG_SMI_PHY_DATA, val) != 0 ||
	    sw_write(GLOBAL2_DEV, REG_SMI_PHY_CMD, cmd) != 0 || phy_wait() != 0 ? -1 : 0;
	turn_give(&turn_phy);
	return (rc);
}

static int
c45_rmw(int phy, int dev, u16 reg, u16 data, u16 mask)
{
	u16 v;
	int rc;

	if (turn_take(&turn_phy) != 0)
		return (-1);
	rc = c45_read(phy, dev, reg, &v);
	if (rc == 0)
		rc = c45_write(phy, dev, reg, (u16)((v & ~mask) | (data & mask)));
	turn_give(&turn_phy);
	return (rc);
}

/*
 * Wake a SERDES port, in the vendor's own order and with its own registers: the SERDES block's
 * power, then the receive and transmit lanes, then the 1000BASE control register's power-down bit.
 * `value` is 0 for up throughout, which is why each step clears rather than sets.
 */
#define	SERDES_DEV		4
#define	SERDES_BLOCK_REG	0xf002
#define	SERDES_LANE_REG		0xf003
#define	PHY_1000BASE_CONTROL	0x2000

static int
serdes_up(int port, int up)
{
	u16 v = up ? 0 : 1;

	if (c45_rmw(port, SERDES_DEV, SERDES_BLOCK_REG,
	    (u16)(0x8000u | (v << 5)), (u16)(0x8000u | (1u << 5))) != 0)
		return (-1);
	v = up ? 0 : 3;
	if (c45_rmw(port, SERDES_DEV, SERDES_LANE_REG,
	    (u16)(v << 8), (u16)((1u << 8) | (1u << 9))) != 0)
		return (-1);
	v = up ? 0 : 1;
	return (c45_rmw(port, SERDES_DEV, PHY_1000BASE_CONTROL,
	    (u16)(v << 11), (u16)(1u << 11)));
}

static void
dump(int first, int last)
{
	u16 ctl, sts, vmap, phy0;
	int p;

	out("port  control  status   vlanmap  phy0     state\n");
	for (p = first; p <= last; p++) {
		if (sw_read(p, REG_PORT_CONTROL, &ctl) != 0 ||
		    sw_read(p, REG_PORT_STATUS, &sts) != 0 ||
		    sw_read(p, REG_PORT_VLAN_MAP, &vmap) != 0)
			continue;
		if (phy_read_paged(p, 0, PHY_CONTROL_REG, &phy0) != 0)
			phy0 = 0;
		out("  ");
		outdec(p);
		out(p < 10 ? "    " : "   ");
		outhex(ctl); out("   ");
		outhex(sts); out("   ");
		outhex(vmap); out("   ");
		outhex(phy0); out("   ");
		out((ctl & PORT_STATE_MASK) == PORT_FORWARDING ? "forwarding" : "disabled");
		out((sts & PORT_STATUS_LINK) ? ", link" : ", no link");
		out((phy0 & PHY_POWER_DOWN) ? ", phy off" : "");
		out("\n");
	}
}

/* ------------------------------------------------------------------- each port's own counters */

/*
 * THE PORT'S COUNTERS, the switch's RMON set - what a port received in error and dropped, which the
 * host cannot see: the frames never reach it. From umsd dev/amethyst: Global1 (device 0x1B)
 * register 0x1D is the Stats Operation - busy at bit 15, the operation at bits 14:12 (4 reads a counter), the port plus
 * one at bits 9:5, bit 10 selects the second bank, the counter at bits 4:0 - and registers 0x1E and
 * 0x1F hold the counter's high and low halves once the operation is no longer busy. This chip reads a
 * port's counter directly; no capture is needed first.
 *
 * READ TWICE AND COMPARE. The coprocessor's network agent shares the MDIO bus, and before this tool took
 * turns with it (above) about one read in ten returned another transaction's data; where nothing makes
 * the semaphores that can happen still. A counter only grows, and between two readings a millisecond
 * apart by far less than 1 << 24, so two readings that grow by less than that are taken - the second -
 * and anything else is read again, four times at most. A counter that never agrees is printed as "?"
 * rather than as a number nobody read.
 */
#define	REG_STATS_OP		0x1D
#define	REG_STATS_HI		0x1E
#define	REG_STATS_LO		0x1F
#define	STATS_BUSY		0x8000
#define	STATS_READ		(4u << 12)
#define	STATS_BANK1		0x400

static int
stat_once(int port, int ctr, u32 *v)
{
	u16 op, hi = 0, lo = 0, st = 0;
	int i, rc;

	op = (u16)(STATS_BUSY | STATS_READ | (((port + 1) & 0x1f) << 5) | (ctr & 0x1f) |
	    ((ctr & STATS_BANK1) ? STATS_BANK1 : 0));
	if (turn_take(&turn_stats) != 0)
		return (-1);
	rc = sw_write(GLOBAL1_DEV, REG_STATS_OP, op);
	for (i = 0; i < 100 && rc == 0; i++) {
		rc = sw_read(GLOBAL1_DEV, REG_STATS_OP, &st);
		if ((st & STATS_BUSY) == 0)
			break;
	}
	if (rc == 0 && (sw_read(GLOBAL1_DEV, REG_STATS_HI, &hi) != 0 ||
	    sw_read(GLOBAL1_DEV, REG_STATS_LO, &lo) != 0))
		rc = -1;
	turn_give(&turn_stats);
	*v = ((u32)hi << 16) | lo;
	return (rc);
}

static int
stat_read(int port, int ctr, u32 *v)
{
	u32 a, b;
	int i;

	if (stat_once(port, ctr, &a) != 0)
		return (-1);
	for (i = 0; i < 4; i++) {
		if (stat_once(port, ctr, &b) != 0)
			return (-1);
		if (b >= a && b - a < (1u << 24)) {
			*v = b;
			return (0);
		}
		a = b;
	}
	return (-1);
}

static const struct {
	const char	*name;
	int		ctr;		/* -1: a 64-bit pair, low half at ctr2, high at ctr2 + 1 */
	int		ctr2;
} stat_names[] = {
	{ "in_good_octets",	-1, 0x00 },
	{ "in_bad_octets",	0x02, 0 },
	{ "in_unicast",		0x04, 0 },
	{ "in_broadcast",	0x06, 0 },
	{ "in_multicast",	0x07, 0 },
	{ "in_pause",		0x16, 0 },
	{ "in_undersize",	0x18, 0 },
	{ "in_fragments",	0x19, 0 },
	{ "in_oversize",	0x1A, 0 },
	{ "in_jabber",		0x1B, 0 },
	{ "in_rx_err",		0x1C, 0 },
	{ "in_fcs_err",		0x1D, 0 },
	{ "in_discards",	STATS_BANK1 | 0x00, 0 },
	{ "in_filtered",	STATS_BANK1 | 0x01, 0 },
	{ "out_octets",		-1, 0x0E },
	{ "out_unicast",	0x10, 0 },
	{ "out_multicast",	0x12, 0 },
	{ "out_broadcast",	0x13, 0 },
	{ "out_pause",		0x15, 0 },
	{ "out_fcs_err",	0x03, 0 },
	{ "deferred",		0x05, 0 },
	{ "excessive",		0x11, 0 },
	{ "single",		0x14, 0 },
	{ "multiple",		0x17, 0 },
	{ "collisions",		0x1E, 0 },
	{ "late",		0x1F, 0 },
};

/* One line a port: "port=N name=value ...", for a script to read. */
static void
stats(int first, int last)
{
	u32 lo, hi, hi2, v;
	unsigned k;
	int p, ok;

	for (p = first; p <= last; p++) {
		out("port=");
		outdec(p);
		for (k = 0; k < sizeof(stat_names) / sizeof(stat_names[0]); k++) {
			out(" ");
			out(stat_names[k].name);
			out("=");
			if (stat_names[k].ctr >= 0) {
				ok = stat_read(p, stat_names[k].ctr, &v) == 0;
				if (ok)
					outu64(v);
				else
					out("?");
				continue;
			}
			/* The high half read on both sides of the low one: a carry between them reads again. */
			ok = 0;
			for (int t = 0; t < 3 && !ok; t++) {
				if (stat_read(p, stat_names[k].ctr2 + 1, &hi) != 0 ||
				    stat_read(p, stat_names[k].ctr2, &lo) != 0 ||
				    stat_read(p, stat_names[k].ctr2 + 1, &hi2) != 0)
					break;
				ok = hi == hi2;
			}
			if (ok)
				outu64(((u64)hi << 32) | lo);
			else
				out("?");
		}
		out("\n");
	}
}

/* Which of the turns there are to take here (ONE AT A TIME ON THE BUS, above): for a script to ask. */
static void
turns(void)
{

	out("turns with the coprocessor's own programs: bus ");
	out(turn_access.sem ? "yes" : "no");
	out(", PHYs ");
	out(turn_phy.sem ? "yes" : "no");
	out(", counters ");
	out(turn_stats.sem ? "yes\n" : "no\n");
}

static void
usage(void)
{

	out("usage: mvsw <bus> <smi> <command>\n"
	    "  id                             the switch identifier\n"
	    "  dump [first last]              every port's control, status, VLAN map and PHY\n"
	    "  read  <dev> <reg>              a switch register\n"
	    "  write <dev> <reg> <val>        a switch register\n"
	    "  phyr  <phy> <page> <reg>       an internal PHY register\n"
	    "  phyw  <phy> <page> <reg> <val> an internal PHY register\n"
	    "  up    <port>                   bring a copper port up\n"
	    "  down  <port>                   and down again\n"
	    "  c45r  <phy> <dev> <reg>        a clause-45 register, for the SERDES ports\n"
	    "  c45w  <phy> <dev> <reg> <val>\n"
	    "  sup   <port>                   wake an SFP cage's SERDES and forward\n"
	    "  sdown <port>                   and put it back to sleep\n"
	    "  stats [first last]             each port's counters, one line a port\n"
	    "  turns                          whether the coprocessor's programs take turns with it\n"
	    "  turns mend                     and gives back one that a program of theirs left taken;\n"
	    "                                 not in the first ten minutes after the coprocessor's start\n"
	    "\n"
	    "On an XGS 3300 the switch is bus 0, SMI address 2 - the board file's\n"
	    "npu0.device1.mdio entry reads mdio22:0:2.\n");
}

static int
run(int argc, char **argv)
{
	u16 v;
	int rc = 0;

	if (argc < 4) {
		usage();
		return (2);
	}
	bus = parse(argv[1]);
	smi = parse(argv[2]);
	if (bus < 0 || smi < 0) {
		usage();
		return (2);
	}

	fd = (int)sys_open(MVMDIO_DEV, O_RDWR, 0);
	if (fd < 0) {
		out("cannot open " MVMDIO_DEV "\n");
		return (1);
	}
	if ((rc = turn_find()) < 0)
		out("cannot keep a note of the turns in " TURN_NOTES "\n");
	if (rc < 0 || (rc > 0 && turn_watch(&rc) > 0)) {
		(void)sys_close(fd);
		return (rc < 0 ? 1 : rc);
	}
	rc = 0;

	if (streq(argv[3], "id")) {
		if ((rc = sw_read(0, REG_SWITCH_ID, &v)) == 0) {
			out("switch id ");
			outhex(v);
			out(" - device ");
			outhex((u16)(v >> 4));
			out(" revision ");
			outdec(v & 0xf);
			out("\n");
		}
	} else if (streq(argv[3], "turns")) {
		if (argc > 4 && streq(argv[4], "mend"))
			rc = turns_mend();
		else
			turns();
	} else if (streq(argv[3], "stats")) {
		stats(argc > 5 ? parse(argv[4]) : 1, argc > 5 ? parse(argv[5]) : 10);
	} else if (streq(argv[3], "dump")) {
		dump(argc > 5 ? parse(argv[4]) : 0, argc > 5 ? parse(argv[5]) : 10);
	} else if (streq(argv[3], "read") && argc >= 6) {
		if ((rc = sw_read(parse(argv[4]), parse(argv[5]), &v)) == 0) {
			outhex(v);
			out("\n");
		}
	} else if (streq(argv[3], "write") && argc >= 7) {
		rc = sw_write(parse(argv[4]), parse(argv[5]), (u16)parse(argv[6]));
	} else if (streq(argv[3], "phyr") && argc >= 7) {
		if ((rc = phy_read_paged(parse(argv[4]), parse(argv[5]), parse(argv[6]), &v)) == 0) {
			outhex(v);
			out("\n");
		}
	} else if (streq(argv[3], "phyw") && argc >= 8) {
		rc = phy_write_paged(parse(argv[4]), parse(argv[5]), parse(argv[6]),
		    (u16)parse(argv[7]));
	} else if (streq(argv[3], "c45r") && argc >= 7) {
		if ((rc = c45_read(parse(argv[4]), parse(argv[5]), (u16)parse(argv[6]), &v)) == 0) {
			outhex(v);
			out("\n");
		}
	} else if (streq(argv[3], "c45w") && argc >= 8) {
		rc = c45_write(parse(argv[4]), parse(argv[5]), (u16)parse(argv[6]),
		    (u16)parse(argv[7]));
	} else if (streq(argv[3], "sup") && argc >= 5) {
		rc = serdes_up(parse(argv[4]), 1);
		if (rc == 0)
			rc = sw_write(parse(argv[4]), REG_PORT_CONTROL, 0x007f);
	} else if (streq(argv[3], "sdown") && argc >= 5) {
		rc = serdes_up(parse(argv[4]), 0);
	} else if (streq(argv[3], "up") && argc >= 5) {
		rc = port_up(parse(argv[4]), 1);
	} else if (streq(argv[3], "down") && argc >= 5) {
		rc = port_up(parse(argv[4]), 0);
	} else {
		usage();
		rc = 2;
	}

	(void)sys_close(fd);
	return (rc == 0 && !turn_lost ? 0 : 1);
}

/*
 * The entry point, because there is no libc to provide one.
 *
 * On aarch64 the kernel leaves the stack pointer at argc, with argv immediately after it, so the
 * entry point has to read the stack pointer before anything has moved it. Written as an ordinary C
 * function it gets a prologue, the prologue moves the stack pointer, and what it then reads as argc
 * is whatever the prologue left there - which happens silently: the program runs, prints its usage,
 * and looks like an argument-parsing bug. `__attribute__((naked))` would say so, but aarch64 gcc
 * ignores it with a warning, so the entry point is written in assembly at file scope instead.
 */
void __attribute__((used, noreturn))
start_c(long *sp)
{

	sys_exit(run((int)sp[0], (char **)&sp[1]));
}

__asm__(
	".globl _start\n"
	"_start:\n"
	"	mov	x0, sp\n"
	"	b	start_c\n"
);
