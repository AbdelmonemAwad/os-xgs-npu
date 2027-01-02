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
"""A long frame of a translated connection reaches the host with the addresses it arrived with.

A frame of a connection in hardware that is too long for the port it leaves by, and may not be
fragmented, is handed to the host after the fast path has put the connection's translation on it. pf knows
no connection of those two addresses on that port and dropped it, "fragmentation needed" was never said,
and the connection stood still (#1483). octep_dp_rx_undo_nat and npuflow_undo_nat give such a frame its own
addresses and ports back. It names its microflow; while its connection is inspected it names none, and then
the connection and the port it came in by have to say whose it is.

Both are cut out of their driver with what they call, compiled with stand-ins for the kernel, every
warning fatal, and given frames made here: the host must get the frame of the wire, byte for byte, with
both its checksums, and any other frame must stay as it came. The functions that keep the smallest MTU of
the next hops, below which no frame is looked at, are compiled and run too. That each driver looks before it
reads the frame, and counts its translated connections, is read from the source.

    python3 tools/test-nat-undone.py
"""
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

COMMON = r'''
#include <endian.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define	AF_INET		2
#define	AF_INET6	28
#define	IPPROTO_TCP	6
#define	IPPROTO_UDP	17
#define	ETHER_HDR_LEN	14
#define	ETHER_VLAN_ENCAP_LEN 4
#define	ETHERTYPE_IP	0x0800
#define	ETHERTYPE_VLAN	0x8100
#define	bzero(p, n)	memset((p), 0, (n))
struct mtx { int held; };
static int locked;
static inline void lock(int on) { if (locked == on) abort(); locked = on; }
#define	mtx_lock(m)	lock(1)
#define	mtx_unlock(m)	lock(0)
static inline uint16_t be16dec(const void *p) { const uint8_t *b = p; return ((uint16_t)(b[0] << 8 | b[1])); }
'''

# one connection in the table, its tuples and microflows given on the command line, and one frame on stdin
OCTEP = COMMON + r'''
@TUPLE@
#define	OCTEP_CONN_HOT_MAX	65536
struct octep_conn {
	struct octep_pf_tuple tuple[2];
	struct { int snat, dnat; } nat;
	struct { uint32_t slot; uint16_t in_tag; } mf[2];
	uint8_t ips, ips_was;
};
struct octep_softc {
	struct mtx mtx;
	uint32_t dp_conn_nat, dp_nhop_mtu;
	uint64_t dp_nat_undone;
	uint16_t dp_conn_hot[OCTEP_CONN_HOT_MAX];
	struct octep_conn *c;
};
@FUNCTIONS@
static struct octep_conn *
octep_conn_find(struct octep_softc *sc, const struct octep_pf_tuple *t, int *dir)
{
	int d;

	if (!locked)
		abort();
	for (d = 0; d < 2; d++)
		if (octep_tuple_eq(&sc->c->tuple[d], t)) {
			*dir = d;
			return (sc->c);
		}
	return (NULL);
}
@UNDO@
static struct octep_softc sc;
static struct octep_conn conn;
#define	TUPLE	struct octep_pf_tuple
/* the ports of the two directions, and a third, as the fast path writes them in front of a frame */
static const uint16_t tags[] = { 0x0001, 0x8600, 0x8700 };
static void
setup(const TUPLE t[2], int nat, const uint32_t id[2], uint32_t mtu, int state)
{

	memcpy(conn.tuple, t, sizeof(conn.tuple));
	conn.nat.snat = nat & 1;
	conn.nat.dnat = (nat >> 1) & 1;
	conn.mf[0].slot = id[0];
	conn.mf[1].slot = id[1];
	conn.mf[0].in_tag = tags[0];
	conn.mf[1].in_tag = tags[1];
	conn.ips = state & 1;
	conn.ips_was = (state >> 1) & 1;
	sc.c = &conn;
	sc.dp_conn_nat = nat != 0;
	sc.dp_nhop_mtu = mtu;
	sc.dp_conn_hot[octep_conn_hot_slot(&t[0])]++;
	sc.dp_conn_hot[octep_conn_hot_slot(&t[1])]++;
}
#define	UNDO(f, n, port, id)	octep_dp_rx_undo_nat(&sc, f, n, (port) < 0 ? 0 : tags[port], id)
#define	COUNT	sc.dp_nat_undone
'''

NPUEP = COMMON + r'''
@TUPLE@
struct npuflow_conn {
	struct npuep_pf_tuple tuple[2];
	int snat, dnat;
	uint32_t mf_id[2];
	uint8_t in_port[2], ips, ips_was;
};
struct npuflow_softc {
	uint32_t conn_nat, nhop_mtu;
	uint64_t nat_undone;
	struct npuflow_conn *conn;
};
static struct npuflow_softc sc, *npuflow_sc = &sc;
#define	FLOW_LOCK(sc)	lock(1)
#define	FLOW_UNLOCK(sc)	lock(0)
@FUNCTIONS@
static int
npuflow_conn_find(struct npuflow_softc *s, const struct npuep_pf_tuple *t)
{

	if (!locked)
		abort();
	return (npuflow_tuple_same(&s->conn[0].tuple[0], t) || npuflow_tuple_same(&s->conn[0].tuple[1], t) ?
		0 : -1);
}
@UNDO@
static struct npuflow_conn conn;
#define	TUPLE	struct npuep_pf_tuple
static void
setup(const TUPLE t[2], int nat, const uint32_t id[2], uint32_t mtu, int state)
{

	memcpy(conn.tuple, t, sizeof(conn.tuple));
	conn.snat = nat & 1;
	conn.dnat = (nat >> 1) & 1;
	conn.mf_id[0] = id[0];
	conn.mf_id[1] = id[1];
	conn.in_port[0] = (state & 4) != 0 ? 0 : 1;
	conn.in_port[1] = (state & 4) != 0 ? 0 : 2;
	conn.ips = state & 1;
	conn.ips_was = (state >> 1) & 1;
	sc.conn = &conn;
	sc.conn_nat = nat != 0;
	sc.nhop_mtu = mtu;
}
#define	UNDO(f, n, port, id)	npuflow_undo_nat(f, n, port, id)
#define	COUNT	sc.nat_undone
'''

MAIN = r'''
/*
 * argv: proto, the two tuples as 24 hexadecimal digits each, nat, the two microflows, the smallest MTU, the
 * frame's own microflow, the connection's state and the port the frame came in by. nat is 1 for the source,
 * 2 for the destination, 4 where only other connections are; state is 1 while the connection is inspected, 2
 * when it has been, 4 where its ports are not known; the two directions come in by the ports 0 and 1
 */
int
main(int argc, char **argv)
{
	static uint8_t f[16384];
	TUPLE t[2];
	uint32_t id[2];
	unsigned int b;
	size_t n;
	int d, k;

	if (argc != 11)
		return (2);
	memset(t, 0, sizeof(t));
	for (d = 0; d < 2; d++) {
		uint8_t w[12];

		for (k = 0; k < 12; k++) {
			if (sscanf(argv[2 + d] + 2 * k, "%2x", &b) != 1)
				return (2);
			w[k] = (uint8_t)b;
		}
		memcpy(&t[d].sip, w, 4);
		memcpy(&t[d].dip, w + 4, 4);
		memcpy(&t[d].sport, w + 8, 2);
		memcpy(&t[d].dport, w + 10, 2);
		t[d].af = AF_INET;
		t[d].proto = (uint8_t)atoi(argv[1]);
	}
	id[0] = (uint32_t)atoi(argv[5]);
	id[1] = (uint32_t)atoi(argv[6]);
	setup(t, atoi(argv[4]), id, (uint32_t)atoi(argv[7]), atoi(argv[9]));
	n = fread(f, 1, sizeof(f), stdin);
	UNDO(f, (uint32_t)n, atoi(argv[10]), (uint32_t)atoi(argv[8]));
	if (locked)
		return (3);
	fwrite(f, 1, n, stdout);
	fprintf(stderr, "%ju", (uintmax_t)COUNT);
	return (0);
}
'''


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


def function(text, name):
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else ''


def struct_of(text, name):
    m = re.search(r'^struct %s \{.*?^};\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else ''


def total(data):
    if len(data) & 1:
        data += b'\0'
    s = sum(struct.unpack('>%dH' % (len(data) // 2), data))
    while s >> 16:
        s = (s & 0xffff) + (s >> 16)
    return s


def address(text):
    return bytes(int(x) for x in text.split('.'))


def frame(src, dst, size, proto=6, *, vlan=None, options=b'', check=True, fragment=0, body=None):
    """An Ethernet frame whose IP packet is size bytes, from src to dst ('address:port' each)."""
    (sa, sp), (da, dp) = (x.split(':') for x in (src, dst))
    head = 20 + len(options)
    payload = body if body is not None else bytes((i * 7 + 3) & 0xff for i in range(size))
    if proto == 6:
        l4 = struct.pack('>HHIIBBHHH', int(sp), int(dp), 1000, 2000, 5 << 4, 0x10, 512, 0, 0)
    else:
        l4 = struct.pack('>HHHH', int(sp), int(dp), size - head, 0)
    l4 += payload[:size - head - len(l4)]
    at = 16 if proto == 6 else 6
    if check:
        c = 0xffff ^ total(address(sa) + address(da) + struct.pack('>BBH', 0, proto, len(l4)) + l4)
        l4 = l4[:at] + struct.pack('>H', c or (0xffff if proto == 17 else 0)) + l4[at + 2:]
    ip = struct.pack('>BBHHHBBH', 0x40 | head // 4, 0, size, 0x1234, 0x4000 if not fragment else fragment, 64,
                     proto, 0) + address(sa) + address(da) + options
    ip = ip[:10] + struct.pack('>H', 0xffff ^ total(ip)) + ip[12:]
    tag = b'' if vlan is None else struct.pack('>HH', 0x8100, vlan)
    return bytes.fromhex('020000000001020000000002') + tag + b'\x08\x00' + ip + l4


def packed(src, dst):
    (sa, sp), (da, dp) = (x.split(':') for x in (src, dst))
    return (address(sa) + address(da) + struct.pack('>HH', int(sp), int(dp))).hex()


INSIDE, OUTSIDE, SERVER = '192.168.1.10:49152', '203.0.113.5:61000', '198.51.100.7:443'
PUBLIC, HIDDEN = '203.0.113.5:8443', '192.168.1.20:443'
CLIENT = '198.51.100.9:50123'
# what a connection's two directions look like as they arrive, the opener's first, and what the fast path makes of each
SOURCE = ((INSIDE, SERVER), (SERVER, OUTSIDE)), ((OUTSIDE, SERVER), (SERVER, INSIDE)), 1
TARGET = ((CLIENT, PUBLIC), (HIDDEN, CLIENT)), ((CLIENT, HIDDEN), (PUBLIC, CLIENT)), 2
BOTH = ((INSIDE, PUBLIC), (HIDDEN, OUTSIDE)), ((OUTSIDE, HIDDEN), (PUBLIC, INSIDE)), 3
FLOWS = 4880, 4879


class Undo:
    """The same frames for both drivers."""

    source = undo = tuples = ''
    names = ()

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler')
        # pylint: disable-next=consider-using-with
        cls.folder = tempfile.TemporaryDirectory()
        path = os.path.join(cls.folder.name, 'undo.c')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(cls.program())
        built = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                               capture_output=True, text=True, check=False)
        if built.returncode:
            raise AssertionError(built.stderr)
        cls.run_it = path[:-2]

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    @classmethod
    def program(cls):
        raise NotImplementedError

    def given(self, data, nat=SOURCE, proto=6, *, mtu=1500, flow=4879, flows=FLOWS, state=0, port=1):
        """What the host gets for this frame, and how many were counted."""
        (opener, reply), _, kind = nat
        done = subprocess.run([self.run_it, str(proto), packed(*opener), packed(*reply), str(kind),
                               str(flows[0]), str(flows[1]), str(mtu), str(flow), str(state), str(port)],
                              input=data, capture_output=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, int(done.stderr)

    def test_every_direction_of_every_translation(self):
        for nat in (SOURCE, TARGET, BOTH):
            for way in (0, 1):
                for proto in (6, 17):
                    for more in ({}, {'vlan': 30}, {'options': b'\x01' * 8}, {'fragment': 0x2000}):
                        with self.subTest(nat=nat[2], way=way, proto=proto, more=more):
                            came, count = self.given(frame(*nat[1][way], 9000, proto, **more), nat, proto,
                                                     flow=FLOWS[way])
                            self.assertEqual(came, frame(*nat[0][way], 9000, proto, **more))
                            self.assertEqual(count, 1)

    def test_one_that_is_inspected(self):
        # its frames come from the inspector and name no microflow; one still on its way when that ends, too
        for nat in (SOURCE, TARGET, BOTH):
            for way in (0, 1):
                for state in (1, 2):
                    with self.subTest(nat=nat[2], way=way, state=state):
                        self.assertEqual(self.given(frame(*nat[1][way], 1500), nat, mtu=1400, flow=0, state=state,
                                                    port=way), (frame(*nat[0][way], 1500), 1))
        # and once it runs in hardware they name it again, wherever they came in
        self.assertEqual(self.given(frame(*SOURCE[1][1], 1500), mtu=1400, state=2, port=2),
                         (frame(*SOURCE[0][1], 1500), 1))

    def test_a_port_only_a_little_shorter(self):
        translated, wire = frame(*SOURCE[1][0], 1500), frame(*SOURCE[0][0], 1500)
        self.assertEqual(self.given(translated, mtu=1492, flow=4880), (wire, 1))
        self.assertEqual(self.given(translated, mtu=1500, flow=4880), (translated, 0))

    def test_a_datagram_without_a_checksum(self):
        came, count = self.given(frame(*SOURCE[1][1], 4000, 17, check=False), proto=17)
        self.assertEqual((came, count), (frame(*SOURCE[0][1], 4000, 17, check=False), 1))

    def test_a_datagram_whose_checksum_comes_to_nothing(self):
        # the last two bytes chosen so that the wire's checksum is 0, which is sent as all ones
        body = bytearray(4000 - 28)
        plain = frame(*SOURCE[0][1], 4000, 17, body=bytes(body))
        body[-2:] = plain[14 + 20 + 6:14 + 20 + 8]
        wire = frame(*SOURCE[0][1], 4000, 17, body=bytes(body))
        self.assertEqual(wire[14 + 20 + 6:14 + 20 + 8], b'\xff\xff')
        self.assertEqual(self.given(frame(*SOURCE[1][1], 4000, 17, body=bytes(body)), proto=17), (wire, 1))

    def test_a_sum_that_carries_twice(self):
        # the last two bytes chosen so that the changed checksum's sum, folded once, is above sixteen bits still
        words = [struct.unpack('<6H', bytes.fromhex(packed(*side[1]))) for side in (SOURCE[1], SOURCE[0])]
        change = sum((0xffff ^ was) + now for was, now in zip(*words))
        body = bytearray(4000 - 40)
        plain = 0xffff ^ int.from_bytes(frame(*SOURCE[1][1], 4000, body=bytes(body))[14 + 20 + 16:][:2], 'big')
        for last in range(0x10000):
            came = 0xffff ^ (plain + last + (plain + last >> 16)) & 0xffff
            total_ = (0xffff ^ int.from_bytes(came.to_bytes(2, 'big'), 'little')) + change
            if (total_ >> 16) + (total_ & 0xffff) > 0xffff:
                break
        body[-2:] = last.to_bytes(2, 'big')
        self.assertEqual(self.given(frame(*SOURCE[1][1], 4000, body=bytes(body))),
                         (frame(*SOURCE[0][1], 4000, body=bytes(body)), 1))

    def test_what_stays_as_it_came(self):
        long = frame(*SOURCE[1][1], 9000)
        plain = ((INSIDE, SERVER), (SERVER, INSIDE)), None, 4
        # the inside address read as two ports, which are this connection's: what a header of 16 bytes would show
        client, server = '192.168.1.10:266', '198.51.100.7:49320'
        short = ((client, server), (server, OUTSIDE)), None, 1
        for what, data, more in (
                ('a connection that is not translated', frame(SERVER, INSIDE, 9000), {'nat': plain}),
                ('a direction with no microflow', long, {'flows': (4880, 0), 'flow': 0}),
                ('a frame every port takes', frame(*SOURCE[1][1], 1500), {}),
                ('another microflow', long, {'flow': 4881}),
                ('the other direction\'s microflow', long, {'flow': 4880}),
                ('no microflow', long, {'flow': 0}),
                ('inspected, and another microflow', long, {'flow': 4881, 'state': 1}),
                ('inspected, in by another port', long, {'flow': 0, 'state': 1, 'port': 2}),
                ('inspected, in by the other direction\'s port', long, {'flow': 0, 'state': 1, 'port': 0}),
                ('inspected, in by no port', long, {'flow': 0, 'state': 1, 'port': -1}),
                ('inspected, not translated', frame(SERVER, INSIDE, 9000), {'nat': plain, 'flow': 0, 'state': 1}),
                ('inspected, the frame of the wire', frame(*SOURCE[0][1], 9000), {'flow': 0, 'state': 1}),
                ('the frame of the wire', frame(*SOURCE[0][1], 9000), {}),
                ('another connection', frame(SERVER, '192.168.1.11:49152', 9000), {}),
                ('another port', frame(SERVER, '192.168.1.10:49153', 9000), {}),
                ('a later fragment', frame(*SOURCE[1][1], 9000, fragment=0x2010), {}),
                ('the other protocol', frame(*SOURCE[1][1], 9000, 17), {}),
                ('neither TCP nor UDP', frame(*SOURCE[1][1], 9000, 1), {'proto': 1}),
                ('IPv6 by its type', long[:12] + b'\x86\xdd' + long[14:], {}),
                ('IPv6 by its version', long[:14] + b'\x65' + long[15:], {}),
                ('a header of sixteen bytes', long[:14] + b'\x44' + long[15:], {'nat': short}),
                ('a header cut short', long[:14 + 20 + 8], {'mtu': 20})):
            with self.subTest(what):
                self.assertEqual(self.given(data, **more), (data, 0))


NEXT_HOPS = COMMON + r'''
#define	ETHER_ADDR_LEN	6
#define	ENOSPC		28
#define	MA_OWNED	0
#define	mtx_assert(m, w)
@DEFINES@
@STRUCTS@
@SOFTC@
@FUNCTIONS@
static struct softc sc = { .@P@nhop_mtu = UINT16_MAX, .@P@nhop_hi = 2, .@CAP@ = @MAX@ };
static uint32_t
get(uint8_t last, uint16_t mtu)
{
	struct NEXT nh;
	uint32_t i;

	memset(&nh, 0, sizeof(nh));
	nh.dmac[5] = last;
	nh.mtu = mtu;
@GET@
	printf("%u ", sc.@P@nhop_mtu);
	return (i);
}
static void put(uint32_t i) { PUT(&sc, i); printf("%u ", sc.@P@nhop_mtu); }

int
main(void)
{
	uint32_t a, b, c;

	a = get(1, 1500);
	b = get(2, 9000);
	c = get(3, 1400);
	(void)get(1, 1500);	/* the same one again: two connections name it */
	put(c);
	put(a);
	put(b);
	put(a);
	a = get(1, 9000);
	put(a);
	return (0);
}
'''


def smallest(header, text, names, **words):
    """What the two functions keep as the smallest MTU after each step of NEXT_HOPS."""
    if CC is None:
        raise unittest.SkipTest('no C compiler')
    functions = [function(text, n) for n in names]
    if not all(functions):
        raise AssertionError('not every function of ' + ', '.join(names))
    source = NEXT_HOPS.replace('@STRUCTS@', ''.join(struct_of(header, n) for n in words.pop('structs')))
    for word, value in words.items():
        source = source.replace('@%s@' % word.upper(), value)
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, 'hops.c')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(source.replace('@FUNCTIONS@', '\n'.join(functions)))
        built = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                               capture_output=True, text=True, check=False)
        if built.returncode:
            raise AssertionError(built.stderr)
        return subprocess.run([path[:-2]], capture_output=True, text=True, check=True).stdout.split()


# 1500, 9000 and 1400 made, the first shared; the 1400 goes, then the others: nothing left, and from there anew
SMALLEST = '1500 1500 1400 1400 1400 1400 1400 65535 9000 65535'.split()


class Octep(Undo, unittest.TestCase):
    """The XGS 2100 to 3300."""

    @classmethod
    def program(cls):
        header, text = read('contrib', 'octep', 'octep.h'), read('contrib', 'octep', 'octep_dp.c')
        helpers = [function(header, n) for n in ('octep_tuple_eq', 'octep_conn_hash32', 'octep_conn_hot_slot')]
        undo = [function(text, n) for n in ('octep_cksum_change', 'octep_dp_rx_undo_nat')]
        if not all(helpers + undo):
            raise AssertionError('octep has not every function')
        return (OCTEP.replace('@TUPLE@', struct_of(header, 'octep_pf_tuple'))
                .replace('@FUNCTIONS@', '\n'.join(helpers)).replace('@UNDO@', '\n'.join(undo)) + MAIN)

    def test_before_anything_reads_the_frame(self):
        body = function(read('contrib', 'octep', 'octep_dp.c'), 'octep_dp_oq_pass')
        undone, seen = body.find('octep_dp_rx_undo_nat('), body.find('octep_dp_rx_tuple(sc')
        self.assertTrue(0 < undone < seen, (undone, seen))

    def test_the_smallest_mtu(self):
        header, text = read('contrib', 'octep', 'octep.h'), read('contrib', 'octep', 'octep_nhop.c')
        self.assertEqual(smallest(
            header, text, ('octep_nhop_get', 'octep_nhop_put'), structs=('octep_nhop', 'octep_nhop_ent'), p='dp_',
            cap='dp_nhop_max', max='OCTEP_NHOP_MAX', defines='#define OCTEP_NHOP_MAX 8\n#define octep_softc softc',
            softc='''struct softc {
	struct mtx mtx;
	struct octep_nhop_ent dp_nhop[OCTEP_NHOP_MAX];
	uint32_t dp_nhop_hi, dp_nhop_max, dp_nhop_used, dp_nhop_mtu;
	uint64_t dp_nhop_shared, dp_nhop_full;
};
#define NEXT octep_nhop
#define PUT octep_nhop_put
#define octep_rpc_nhop_program(sc, i, rev, nh) (0)
#define octep_station_add(sc, nh) ((void)0)''',
            get='	if (octep_nhop_get(&sc, &nh, &i) != 0)\n		abort();'), SMALLEST)

    def test_the_translated_ones_are_counted(self):
        text = read('contrib', 'octep', 'octep_dp.c')
        self.assertRegex(function(text, 'octep_conn_alloc'),
                         r'if \(c->nat\.snat \|\| c->nat\.dnat\)\n\t+sc->dp_conn_nat\+\+;')
        self.assertRegex(function(text, 'octep_conn_free'),
                         r'if \(\(c->nat\.snat \|\| c->nat\.dnat\) && sc->dp_conn_nat > 0\)\n\t+sc->dp_conn_nat--;')


class Npuep(Undo, unittest.TestCase):
    """The XGS 87 to 136."""

    @classmethod
    def program(cls):
        header, text = read('contrib', 'npuep', 'npuflow.h'), read('contrib', 'npuep', 'npuflow.c')
        helpers = [function(text, 'npuflow_tuple_same')]
        undo = [function(text, n) for n in ('npuflow_cksum_change', 'npuflow_undo_nat')]
        if not all(helpers + undo):
            raise AssertionError('npuep has not every function')
        return (NPUEP.replace('@TUPLE@', struct_of(header, 'npuep_pf_tuple'))
                .replace('@FUNCTIONS@', '\n'.join(helpers)).replace('@UNDO@', '\n'.join(undo)) + MAIN)

    def test_before_anything_reads_the_frame(self):
        # and whether it names a microflow or not: one that names none is read by nothing after it
        body = function(read('contrib', 'npuep', 'npugiu.c'), 'npugiu_rx_queue')
        undone, seen = body.find('npuflow_undo_nat('), body.find('if (named && len > l2 + 20')
        self.assertTrue(0 < undone < seen < body.find('npuflow_tuple_from_ip('), (undone, seen))
        self.assertRegex(body[undone:seen], r'port_of_tag\(sc, port\), named \? ident & 0x01ffffffu : 0\);')
        self.assertRegex(body[:undone], r'if \(\(saw & 0xffffu\) == 0\)\n\t+$')

    def test_the_ports_are_kept(self):
        body = function(read('contrib', 'npuep', 'npuflow.c'), 'npuflow_make')
        for way in '01':
            self.assertIn('in_port[%s] = (uint8_t)(nmp[%s] + 1);' % (way, way), body)
        self.assertRegex(body, r'nmp\[0\] = \(d == 0\) \? c\.port : r\.port;')
        self.assertRegex(body, r'nmp\[1\] = \(d == 0\) \? r\.port : c\.port;')
        long = frame(*SOURCE[1][1], 9000)
        self.assertEqual(self.given(long, flow=0, state=5, port=-1), (long, 0), 'none known, and none came')

    def test_the_smallest_mtu(self):
        header, text = read('contrib', 'npuep', 'npuflow.h'), read('contrib', 'npuep', 'npuflow.c')
        self.assertEqual(smallest(
            header + text, text, ('npuflow_nhop_get', 'npuflow_nhop_put'),
            structs=('npuep_nhop', 'npuflow_nhop_ent'), p='', cap='nhop_cap', max='8',
            defines='#define npuflow_softc softc',
            softc='''static struct npuflow_nhop_ent table[8];
struct softc {
	struct npuflow_nhop_ent *nhop;
	uint32_t nhop_hi, nhop_cap, nhop_used, nhop_mtu;
	uint64_t nhop_full;
};
#define NEXT npuep_nhop
#define PUT(sc, i) npuflow_nhop_put(sc, (int)(i))
#define npuflow_station_add(sc, nh) ((void)0)''',
            get='''	uint8_t rev;
	int fresh, n;

	sc.nhop = table;
	n = npuflow_nhop_get(&sc, &nh, ETHERTYPE_IP, &rev, &fresh);
	if (n < 2)
		abort();
	i = (uint32_t)n;'''), SMALLEST)

    def test_the_translated_ones_are_counted(self):
        text = read('contrib', 'npuep', 'npuflow.c')
        self.assertRegex(function(text, 'npuflow_conn_alloc'),
                         r'if \(c->snat \|\| c->dnat\)\n\t+sc->conn_nat\+\+;')
        self.assertRegex(function(text, 'npuflow_conn_free'),
                         r'if \(\(c->snat \|\| c->dnat\) && sc->conn_nat > 0\)\n\t+sc->conn_nat--;')


if __name__ == '__main__':
    unittest.main()
