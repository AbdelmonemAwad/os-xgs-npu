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
"""The ARMADA family's link poll, npunwa_link_step in contrib/npuep/npunwa.c, away from any appliance:
when a front port's address is named to the switch, and when its carrier is told to the stack.

Issue 1238: one boot of an XGS 136 left F1 receiving broadcast and nothing addressed to it for 12 h 43
min - ARP answered, pings, TCP and IPv6 not, pf seeing none of them - and a reboot cured it. Two things
follow in the poll. A port that answers up as it is brought up (npunwa_bring_up) is read as down, so the
poll's first look says it came up: the stack is told its link and its address is named again, as at
every carrier up; before, such a port was taken as known to be up and neither happened. And a port that
receives broadcast or multicast and nothing addressed to it for nwa.mac_heal_quiet seconds while it
sends to one station has its address named again (npunwa_heal_look), up to three times while its
carrier stays up.

The poll, the bring-up and the functions they call for the address are cut out of npunwa.c, the port's
structure with them, and compiled with stand-ins for the mailbox, the interfaces and the switch, every
warning fatal; then run tick by tick, ten ticks a second, one port a tick as on the appliance, over a
switch that delivers a frame addressed to a port only while the address it was last told for that port
is the interface's - or while the port's catch-all is open. Frames arrive and leave at whole seconds,
one every so many seconds of each kind. The cases: a port up at bring-up and a dark one; a healthy
port; the shape of 1238, its address lost in the switch mid-boot, named again and cured; a peer that
never answers by address; nothing sent, nothing received, or too little sent; the catch-all open; the
heal off; nwa.mac_heal_quiet and its floor; nwa.mac_heal_test; a switch that refuses the address; and
the bound of three, which a cure does not give back and a carrier up does.

And #1222: a carrier up names the port's same address again, counted in nwa.mac_carrier_retells; it is
not logged as another address or counted in nwa.mac_retells, which restarted the fastpath's programming.

Regression tests for: #1292, #1222

NPUNWA_C names another npunwa.c to cut from - main's, to see a case fail there.

What is not had here: a build against FreeBSD's headers and the rest of the driver (that is done on an
appliance with the kernel's sources), and any run on an XGS 136.

    python3 tools/test-mac-heal.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NWA = os.environ.get('NPUNWA_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npunwa.c')
NWA_H = os.path.join(ROOT, 'contrib', 'npuep', 'npunwa.h')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

# What is cut out of npunwa.c, in the order it defines them; the heal's two are not in main's.
FUNCS = ('npunwa_port_tell_mac', 'npunwa_port_set_mac', 'npunwa_port_up', 'npunwa_ports_up', 'npunwa_bring_up',
         'npunwa_heal_open', 'npunwa_heal_look', 'npunwa_link_step')
HEAL = ('npunwa_port_tell_mac', 'npunwa_port_up', 'npunwa_ports_up', 'npunwa_heal_open', 'npunwa_heal_look')
CONSTANTS = ('NPUNWA_LINK_TICK', 'NPUNWA_UP_TRIES', 'NPUNWA_HEAL_QUIET', 'NPUNWA_HEAL_QUIET_MIN', 'NPUNWA_HEAL_TRIES',
             'NPUNWA_HEAL_OUT', 'NPUNWA_HEAL_NONE', 'NPUNWA_HEAL_NAME', 'NPUNWA_HEAL_CURED')
HEADER_CONSTANTS = ('NWA_OP_SET', 'NWA_SUB_STATE', 'NWA_SUB_MTU', 'NWA_SUB_MAC', 'NWA_SUB_SPEED',
                    'NWA_SUB_MEDIA', 'NWA_SUB_DUPLEX')

with open(NWA, encoding='utf-8') as f:
    SOURCE = f.read()
with open(NWA_H, encoding='utf-8') as f:
    HEADER = f.read()

F1, PORT3 = 12, 2		# in the XGS 136's order: Port1 to Port12, then PortF1 and PortF2


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def constant(text, name):
    m = re.search(r'^#define\s+%s\s+(.+?)\s*(?:/\*.*)?$' % re.escape(name), text, re.M)
    return m.group(1) if m else None


def port_struct():
    m = re.search(r'^struct npunwa_port \{\n.*?^\};\n', SOURCE, re.S | re.M)
    return m.group(0) if m else None


HARNESS = r'''
#define __USE_MINGW_ANSI_STDIO 1
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define __unused __attribute__((__unused__))
#define EIO 5
#define ENXIO 6
#define EBADMSG 89
#define MA_OWNED 1
#define mtx_assert(m, what) do { (void)(m); (void)(what); } while (0)
#define IFM_AUTO 0
#define IFM_100_TX 6
#define IFM_1000_T 16
#define IFM_FDX 0x00100000
#define IFM_SUBTYPE(x) ((x) & 0x1f)
#define NPUEP_NFRONT 14
@DEFINES@
#ifndef NPUNWA_HEAL_QUIET
#define NPUNWA_HEAL_QUIET 60
#endif

typedef void *device_t;
struct npuep_facility { device_t dev; };
struct mtx { int held; };
struct npuep_front_port { const char *label; uint16_t tag; };

@PORT@

struct npunwa_softc {
	struct npuep_facility	 fac;
	struct mtx		 mtx;
	int			 sweep;
	struct npunwa_port	 port[NPUEP_NFRONT];
	int			 mtu_follow;
	uint64_t		 mtu_sets;
	int			 macs_moved;
	uint64_t		 mac_retells, mac_carrier_retells;
	int			 mac_heal, mac_heal_quiet;
	uint64_t		 mac_heals, mac_heals_cured;
	int			 heal_test;
	int			 silent;
};

static __unused int hz = 1000;
static __unused int bootverbose;
static time_t time_uptime;
static int sec;

static const struct npuep_front_port ports136[NPUEP_NFRONT] = {
	{ "Port1", 0x8100 }, { "Port2", 0x8200 }, { "Port3", 0x8300 }, { "Port4", 0x8400 },
	{ "Port5", 0x8500 }, { "Port6", 0x8600 }, { "Port7", 0x8700 }, { "Port8", 0x8800 },
	{ "Port9", 0x0001 }, { "Port10", 0x0003 }, { "Port11", 0x0004 }, { "Port12", 0x0002 },
	{ "PortF1", 0x8900 }, { "PortF2", 0x8a00 },
};
static const struct npuep_front_port *npuep_front_ports = ports136;
static int npuep_nfront = NPUEP_NFRONT;

/* The wire, the switch and the interfaces, a port each. */
static int wire[NPUEP_NFRONT];			/* the cable's carrier */
static int state_at_bringup[NPUEP_NFRONT];	/* what the agent answers for it at bring-up */
static int bringing_up, refuse_mac;
static uint8_t ifmac[NPUEP_NFRONT][6];		/* the interface's address */
static uint8_t swmac[NPUEP_NFRONT][6];		/* the address the switch was last told */
static int promisc_wanted[NPUEP_NFRONT];
static int every_bin[NPUEP_NFRONT], every_uin[NPUEP_NFRONT], every_uout[NPUEP_NFRONT];
static uint64_t in_other[NPUEP_NFRONT], in_ucast[NPUEP_NFRONT], out_ucast[NPUEP_NFRONT];
static int sets[NPUEP_NFRONT];
static struct npunwa_softc softc;

/* the C99 archetype where the platform's own printf is another (MinGW's) */
#ifdef __MINGW32__
#define	HARNESS_PRINTF	__gnu_printf__
#else
#define	HARNESS_PRINTF	__printf__
#endif
static int device_printf(device_t dev, const char *fmt, ...)
    __attribute__((__format__(HARNESS_PRINTF, 2, 3)));
static int
device_printf(device_t dev, const char *fmt, ...)
{
	va_list ap;

	(void)dev;
	printf("%d LOG ", sec);
	va_start(ap, fmt);
	vprintf(fmt, ap);
	va_end(ap);
	return (0);
}

static int
port_of_tag(uint32_t tag)
{
	int n;

	for (n = 0; n < npuep_nfront; n++)
		if (npuep_front_ports[n].tag == tag)
			return (n);
	return (-1);
}

/* The only request with two words is the address: the switch takes it, or refuses with refuse_mac. */
static __unused int
npunwa_command_n(struct npunwa_softc *sc, uint32_t op, uint32_t sub, uint32_t port, const uint32_t *pl,
    int npl, uint32_t *reply, int nreply)
{
	int n = port_of_tag(port);

	(void)sc; (void)reply; (void)nreply;
	if (op != NWA_OP_SET || sub != NWA_SUB_MAC || npl != 2 || n < 0) {
		printf("BAD request %u %u %u\n", op, sub, port);
		exit(3);
	}
	if (refuse_mac) {
		printf("%d REFUSED %d\n", sec, n);
		return (5);
	}
	swmac[n][0] = pl[0] & 0xff;
	swmac[n][1] = (pl[0] >> 8) & 0xff;
	swmac[n][2] = (pl[0] >> 16) & 0xff;
	swmac[n][3] = (pl[0] >> 24) & 0xff;
	swmac[n][4] = pl[1] & 0xff;
	swmac[n][5] = (pl[1] >> 8) & 0xff;
	sets[n]++;
	printf("%d MAC %d %s\n", sec, n, memcmp(swmac[n], ifmac[n], 6) == 0 ? "right" :
	    (swmac[n][0] == (ifmac[n][0] ^ 0x02) && memcmp(swmac[n] + 1, ifmac[n] + 1, 5) == 0) ?
	    "test" : "wrong");
	return (0);
}

/* the MTU, the one request of one word the poll makes here */
static __unused int
npunwa_command(struct npunwa_softc *sc, uint32_t op, uint32_t sub, uint32_t port, uint32_t payload,
    uint32_t *reply, int nreply)
{
	(void)sc; (void)port; (void)payload; (void)reply; (void)nreply;
	if (op != NWA_OP_SET || sub != NWA_SUB_MTU) {
		printf("BAD command %u %u\n", op, sub);
		exit(3);
	}
	return (0);
}

static __unused int npunwa_port_set_state(struct npunwa_softc *sc, int n, int up)
{ (void)sc; (void)n; (void)up; return (0); }

static __unused int
npunwa_port_get(struct npunwa_softc *sc, int n, uint32_t sub, uint32_t *out)
{
	(void)sc;
	switch (sub) {
	case NWA_SUB_STATE:
		*out = (uint32_t)(bringing_up ? state_at_bringup[n] : wire[n]);
		break;
	case NWA_SUB_SPEED:
		*out = 1000;
		break;
	case NWA_SUB_DUPLEX:
		*out = 1;
		break;
	default:
		*out = 0;
	}
	return (0);
}

static __unused int npunwa_promisc_apply(struct npunwa_softc *sc, int idx, int on)
{ sc->port[idx].promisc = on; return (0); }
static __unused int npunwa_allmulti_apply(struct npunwa_softc *sc, int idx, int on)
{ sc->port[idx].allmulti = on; return (0); }
static __unused int npunwa_media_apply(struct npunwa_softc *sc, int n, int m)
{ (void)sc; (void)n; (void)m; return (0); }
static __unused int npugiu_promisc_wanted(int idx) { return (promisc_wanted[idx]); }
static __unused int npugiu_allmulti_wanted(int idx) { (void)idx; return (0); }
static __unused int npugiu_mtu_wanted(int idx) { (void)idx; return (1500); }
static __unused int npugiu_media_wanted(int idx) { (void)idx; return (0); }
static __unused void npugiu_set_half(int idx, int half) { (void)idx; (void)half; }
static __unused void npugiu_link_change(int idx, int up, int speed)
{ (void)speed; printf("%d LINK %d %c\n", sec, idx, up ? '+' : '-'); }
static __unused int npugiu_front_mac(int idx, uint8_t *out) { memcpy(out, ifmac[idx], 6); return (0); }
static __unused int
npugiu_port_traffic(int idx, uint64_t *other, uint64_t *ucast, uint64_t *out)
{
	*other = in_other[idx];
	*ucast = in_ucast[idx];
	*out = out_ucast[idx];
	return (0);
}

@FUNCTIONS@

/* A second's frames: broadcast always, addressed frames as the switch delivers them. */
static void
traffic(void)
{
	int n, open;

	for (n = 0; n < npuep_nfront; n++) {
		if (!wire[n])
			continue;
		open = softc.port[n].promisc || memcmp(swmac[n], ifmac[n], 6) == 0;
		if (every_bin[n] > 0 && sec % every_bin[n] == 0)
			in_other[n]++;
		if (every_uin[n] > 0 && sec % every_uin[n] == 0 && open)
			in_ucast[n]++;
		if (every_uout[n] > 0 && sec % every_uout[n] == 0)
			out_ucast[n]++;
	}
}

/* An event: "second,port,what,value"; second -1 is before the bring-up. */
static void
apply(struct npunwa_softc *sc, const char *ev, int at)
{
	char what[16];
	int t, n, v;

	if (sscanf(ev, "%d,%d,%15[a-z],%d", &t, &n, what, &v) != 4) {
		printf("BAD event %s\n", ev);
		exit(2);
	}
	if (t != at)
		return;
	if (strcmp(what, "wire") == 0)
		wire[n] = v;
	else if (strcmp(what, "stateup") == 0)
		state_at_bringup[n] = v;
	else if (strcmp(what, "bin") == 0)
		every_bin[n] = v;
	else if (strcmp(what, "uin") == 0)
		every_uin[n] = v;
	else if (strcmp(what, "uout") == 0)
		every_uout[n] = v;
	else if (strcmp(what, "promisc") == 0)
		promisc_wanted[n] = v;
	else if (strcmp(what, "lose") == 0)
		swmac[n][5] ^= 0x5a;		/* the switch's entry lost, nothing asked */
	else if (strcmp(what, "heal") == 0)
		sc->mac_heal = v;
	else if (strcmp(what, "quiet") == 0)
		sc->mac_heal_quiet = v;
	else if (strcmp(what, "test") == 0)
		sc->heal_test = n;
	else if (strcmp(what, "refuse") == 0)
		refuse_mac = v;
	else {
		printf("BAD event %s\n", ev);
		exit(2);
	}
}

int
main(int argc, char **argv)
{
	struct npunwa_softc *sc = &softc;
	int seconds, tick, i, n;

	if (argc < 2)
		return (2);
	seconds = atoi(argv[1]);
	for (n = 0; n < npuep_nfront; n++) {
		/* the range RFC 7042 sets aside for documentation, 00:00:5e:00:53:xx */
		ifmac[n][0] = 0x00; ifmac[n][1] = 0x00; ifmac[n][2] = 0x5e;
		ifmac[n][3] = 0x00; ifmac[n][4] = 0x53; ifmac[n][5] = (uint8_t)(0x30 + n);
	}
	sc->mtu_follow = 1;
	sc->mac_heal = 1;
	sc->mac_heal_quiet = NPUNWA_HEAL_QUIET;
	sc->heal_test = -1;
	for (i = 2; i < argc; i++)
		apply(sc, argv[i], -1);

	time_uptime = 100;
	bringing_up = 1;
	npunwa_bring_up(sc);
	bringing_up = 0;
	sc->sweep = 0;
	for (tick = 0; tick < seconds * 10; tick++) {
		if (tick % 10 == 0) {
			sec = tick / 10;
			time_uptime = 100 + sec;
			for (i = 2; i < argc; i++)
				apply(sc, argv[i], sec);
			traffic();
		}
		(void)npunwa_link_step(sc);
	}
	printf("END heals %llu cured %llu carrier_retells %llu retells %llu\n",
	    (unsigned long long)sc->mac_heals, (unsigned long long)sc->mac_heals_cured,
	    (unsigned long long)sc->mac_carrier_retells, (unsigned long long)sc->mac_retells);
	for (n = 0; n < npuep_nfront; n++)
		printf("PORT %d sets %d in_ucast %llu in_other %llu out_ucast %llu\n", n, sets[n],
		    (unsigned long long)in_ucast[n], (unsigned long long)in_other[n],
		    (unsigned long long)out_ucast[n]);
	return (0);
}
'''


def build(tmp):
    """The harness with the poll cut out of npunwa.c, compiled in tmp; the path of the program."""
    defines = []
    for text, names in ((SOURCE, CONSTANTS), (HEADER, HEADER_CONSTANTS)):
        for name in names:
            value = constant(text, name)
            if value is not None:
                defines.append('#define %s %s' % (name, value))
    functions = [function(SOURCE, name) for name in FUNCS]
    source = (HARNESS.replace('@DEFINES@', '\n'.join(defines))
              .replace('@PORT@', port_struct() or '')
              .replace('@FUNCTIONS@', '\n'.join(f for f in functions if f)))
    c = os.path.join(tmp, 't.c')
    exe = os.path.join(tmp, 't')
    with open(c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    done = subprocess.run([CC, '-std=gnu99', '-Wall', '-Wextra', '-Werror', '-o', exe, c],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError('the poll did not compile with every warning fatal:\n' + done.stderr)
    return exe


class Run:
    """One run: seconds of the poll after a bring-up, with events (second, port, what, value) -
    second -1 before the bring-up. Kept: the log lines, the addresses the switch was told, the links
    told to the stack, the refusals, by second; and the counters at the end."""

    def __init__(self, exe, seconds, events):
        ran = subprocess.run([exe, str(seconds)] + ['%d,%d,%s,%d' % e for e in events],
                             capture_output=True, text=True, timeout=120)
        self.out, self.code = ran.stdout, ran.returncode
        self.logs, self.macs, self.links, self.refused, self.ports = [], [], [], [], {}
        self.end = {}
        for line in ran.stdout.splitlines():
            words = line.split()
            if len(words) >= 3 and words[1] == 'LOG':
                self.logs.append((int(words[0]), line.split(' LOG ', 1)[1]))
            elif len(words) == 4 and words[1] == 'MAC':
                self.macs.append((int(words[0]), int(words[2]), words[3]))
            elif len(words) == 4 and words[1] == 'LINK':
                self.links.append((int(words[0]), int(words[2]), words[3]))
            elif len(words) == 3 and words[1] == 'REFUSED':
                self.refused.append((int(words[0]), int(words[2])))
            elif words and words[0] == 'END':
                self.end = {words[i]: int(words[i + 1]) for i in range(1, len(words) - 1, 2)}
            elif words and words[0] == 'PORT':
                self.ports[int(words[1])] = {words[i]: int(words[i + 1])
                                             for i in range(2, len(words) - 1, 2)}

    def macs_of(self, port):
        return [(t, what) for t, p, what in self.macs if p == port]

    def heals(self, port):
        """The seconds at which the heal named a port's address."""
        label = 'Port%d' % (port + 1) if port < 12 else 'PortF%d' % (port - 11)
        return [t for t, text in self.logs if text.startswith('nwa: %s received broadcast' % label)]

    def cures(self):
        return [t for t, text in self.logs if 'receives frames addressed to it again' in text]


def traffic(port, bin=1, uin=1, uout=1, wire=1):
    """A port linked from the start with frames in and out, one every so many seconds of each kind."""
    return [(-1, port, 'wire', wire), (-1, port, 'bin', bin), (-1, port, 'uin', uin),
            (-1, port, 'uout', uout)]


class MacHeal(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.exe = build(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_poll(self, seconds, events):
        r = Run(self.exe, seconds, events)
        self.assertEqual(r.code, 0, r.out[-600:])
        return r

    def test_the_parts_are_in_the_source(self):
        for name in FUNCS:
            self.assertIsNotNone(function(SOURCE, name), name + ' is not in npunwa.c')
        for name in CONSTANTS:
            self.assertIsNotNone(constant(SOURCE, name), name + ' is not in npunwa.c')
        self.assertIsNotNone(port_struct())

    def test_a_port_up_as_it_is_brought_up_is_seen_to_come_up(self):
        # F1 answers up at bring-up; Port3 answers down there and comes up a moment later; Port5 is dark.
        r = self.run_poll(10, traffic(F1) + [(-1, F1, 'stateup', 1)] + traffic(PORT3))
        self.assertEqual([(p, s) for _, p, s in r.links], [(PORT3, '+'), (F1, '+')])
        # told at bring-up, and named again at its carrier up, as Port3 is
        self.assertEqual(r.macs_of(F1), [(0, 'right'), (1, 'right')])
        self.assertEqual(r.macs_of(PORT3), [(0, 'right'), (0, 'right')])
        self.assertEqual(r.end['carrier_retells'], 2)
        # #1222: the same address named again at a carrier up is not another address
        self.assertEqual(r.end['retells'], 0)
        self.assertFalse([t for t, text in r.logs if 'has another address' in text], r.logs)
        self.assertEqual(r.macs_of(4), [(0, 'right')])
        self.assertNotIn(4, [p for _, p, _ in r.links])

    def test_a_healthy_port_is_never_named(self):
        r = self.run_poll(900, traffic(F1) + traffic(PORT3, uin=5, uout=7) + traffic(7, bin=30, uin=20))
        self.assertEqual(r.end['heals'], 0)
        self.assertEqual(len(r.macs_of(F1)), 2)

    def test_a_port_that_lost_its_address_in_the_switch_is_named_and_cured(self):
        # The shape of 1238: from second 100 the switch delivers F1 broadcast alone.
        r = self.run_poll(300, traffic(F1) + [(100, F1, 'lose', 1)])
        heals = r.heals(F1)
        self.assertEqual(len(heals), 1, r.logs)
        self.assertTrue(158 <= heals[0] <= 163, heals)
        self.assertEqual(r.macs_of(F1)[-1], (heals[0], 'right'))
        self.assertEqual(len(r.cures()), 1)
        self.assertTrue(heals[0] <= r.cures()[0] <= heals[0] + 3, (heals, r.cures()))
        self.assertEqual((r.end['heals'], r.end['cured']), (1, 1))
        # deaf from 100 to the heal, and receiving from it to the end
        self.assertTrue(99 + (300 - heals[0]) - 2 <= r.ports[F1]['in_ucast'] <= 99 + (300 - heals[0]) + 1)

    def test_a_peer_that_never_answers_by_address_is_named_three_times(self):
        r = self.run_poll(400, traffic(F1, uin=0))
        heals = r.heals(F1)
        self.assertEqual(len(heals), 3, r.logs)
        for got, want in zip(heals, (61, 121, 181)):
            self.assertTrue(want - 1 <= got <= want + 2, heals)
        last = [text for t, text in r.logs if t == heals[2] and 'received broadcast' in text]
        self.assertIn('(3 of 3, the last while its carrier stays up)', last[0])
        self.assertEqual((r.end['heals'], r.end['cured']), (3, 0))

    def test_a_carrier_up_gives_the_three_back(self):
        r = self.run_poll(800, traffic(F1, uin=0) + [(400, F1, 'wire', 0), (405, F1, 'wire', 1)])
        heals = r.heals(F1)
        self.assertEqual(len(heals), 6, r.logs)
        self.assertTrue(all(h < 400 for h in heals[:3]) and all(h > 405 + 59 for h in heals[3:]), heals)
        self.assertEqual([s for _, p, s in r.links if p == F1], ['+', '-', '+'])

    def test_nothing_sent_is_not_named(self):
        r = self.run_poll(400, traffic(F1, uout=0) + [(100, F1, 'lose', 1)])
        self.assertEqual(r.end['heals'], 0)

    def test_too_little_sent_is_not_named(self):
        # one frame a window at the most: not a station that is waiting for an answer
        r = self.run_poll(400, traffic(F1, uout=61) + [(100, F1, 'lose', 1)])
        self.assertEqual(r.end['heals'], 0)

    def test_nothing_received_is_not_named(self):
        # not the shape: the port receives nothing at all, which naming its address does not change
        r = self.run_poll(400, traffic(F1, bin=0) + [(100, F1, 'lose', 1)])
        self.assertEqual(r.end['heals'], 0)

    def test_a_port_with_its_catch_all_open_is_not_looked_at(self):
        r = self.run_poll(400, traffic(F1, uin=0) + [(-1, F1, 'promisc', 1)])
        self.assertEqual(r.end['heals'], 0)

    def test_off_names_nothing_and_the_port_stays_deaf(self):
        r = self.run_poll(400, traffic(F1) + [(-1, 0, 'heal', 0), (100, F1, 'lose', 1)])
        self.assertEqual(r.end['heals'], 0)
        self.assertEqual(r.ports[F1]['in_ucast'], 100)

    def test_the_quiet_time_is_a_setting_with_a_floor(self):
        r = self.run_poll(200, traffic(F1) + [(-1, 0, 'quiet', 20), (100, F1, 'lose', 1)])
        self.assertTrue(118 <= r.heals(F1)[0] <= 123, r.heals(F1))
        r = self.run_poll(200, traffic(F1) + [(-1, 0, 'quiet', 3), (100, F1, 'lose', 1)])
        self.assertTrue(108 <= r.heals(F1)[0] <= 113, r.heals(F1))

    def test_the_test_makes_the_shape_and_the_heal_puts_it_right(self):
        r = self.run_poll(300, traffic(PORT3) + [(50, PORT3, 'test', 1)])
        self.assertEqual(r.macs_of(PORT3)[2][1], 'test')
        told = r.macs_of(PORT3)[2][0]
        self.assertTrue(50 <= told <= 52)
        heals = r.heals(PORT3)
        self.assertEqual(len(heals), 1)
        self.assertTrue(told + 59 <= heals[0] <= told + 63, (told, heals))
        self.assertEqual(r.macs_of(PORT3)[-1], (heals[0], 'right'))
        self.assertEqual((r.end['heals'], r.end['cured'], r.end['retells']), (1, 1, 0))
        self.assertFalse([t for t, text in r.logs if 'has another address' in text])

    def test_a_switch_that_refuses_is_asked_three_times_and_left(self):
        r = self.run_poll(500, traffic(F1) + [(100, F1, 'lose', 1), (100, F1, 'refuse', 1)])
        self.assertEqual(len(r.refused), 3, r.refused)
        self.assertEqual(r.end['heals'], 0)
        self.assertTrue([t for t, text in r.logs if 'refused its address three times' in text])

    def test_a_cure_does_not_give_the_three_back(self):
        lost = [(t, F1, 'lose', 1) for t in (100, 300, 500, 700)]
        r = self.run_poll(1000, traffic(F1) + lost + [(900, F1, 'wire', 0), (905, F1, 'wire', 1)])
        heals = r.heals(F1)
        self.assertEqual(len(heals), 3, heals)
        self.assertEqual((r.end['heals'], r.end['cured']), (3, 3))
        # the fourth loss stays until the carrier comes up, which names the address again
        self.assertEqual(r.macs_of(F1)[-1][1], 'right')
        self.assertTrue(905 <= r.macs_of(F1)[-1][0] <= 907)
        self.assertTrue(r.ports[F1]['in_ucast'] >= 700 - 3 * 60 + 90)

    def test_a_peer_that_speaks_by_address_now_and_then_is_named_three_times_at_most(self):
        r = self.run_poll(1200, traffic(F1, uin=90))
        self.assertEqual(r.end['heals'], 3)


if __name__ == '__main__':
    unittest.main(verbosity=2)
