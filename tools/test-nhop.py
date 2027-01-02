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
"""A next hop on either family, away from any appliance: npuep_nhop_resolve and npuep_nhop_resolve6 in
contrib/npuep/npunhop.c, and octep_nhop_resolve and octep_nhop_resolve6 in contrib/octep/octep_nhop.c.

Regression tests for: #486, #800, #1631, #1644

#486 (issue 483): with a valid entry, arpresolve and nd6_resolve copy the whole link header they keep
prepared - destination, source and type, fourteen bytes on Ethernet - and the ARMADA driver handed them
the six bytes of dmac. The rest ran on over smac and iface, and every IPv4 next hop named interface 8,
the first byte of 0x0800: on the XGS 136 an empty cage, and no connection made in hardware went
anywhere. The resolver writes into a link header's room now, and only the neighbour's address is
taken out of it. The OCTEON TX driver writes into dmac and fills smac and iface after the call, which
is the same answer; its case is here too, so that the order there is kept.

#800 (#792): a route out of a tunnel's interface - a VTI's ipsecN - was resolved as if it were
Ethernet: the bridge's hint port stood in for it, arpresolve sent its request into the tunnel, and an
XGS 126 panicked in m_copydata under ipsec_transmit. Both drivers refuse a route out of an interface
that is not Ethernet underneath before the hint is looked at and before a neighbour is asked:
EPROTONOSUPPORT for a PPP link (IFT_PPP, or mpd5's "ng"), EPFNOSUPPORT for any other.

#1631 (#1505): a route to a machine behind a bridge or a lagg names no port, and the drivers hand in
the one that machine's own frames come in on. Only a port that is in that bridge or that lagg stands in
for it, or one whose lagg is in the bridge: a machine with two links answers by the other one, and a
connection sent there reaches nobody.

The functions are cut out of the sources and compiled with stand-ins, every warning fatal. The
stand-ins are models of the kernel's: arpresolve and nd6_resolve copy a whole 14-byte header
(netinet/if_ether.c and netinet6/nd6.c copy lle->r_linkdata, r_hdrlen bytes, into desten), the route
is the one fib4_lookup or fib6_lookup gives with the interface each case picks, the net epoch counts
its depth, and there is one front port: interface 3, tag 0x0103, with link. The interface types and
the error numbers are FreeBSD's (net/if_types.h, sys/errno.h).

NPUNHOP_C and OCTEP_NHOP_C name another npunhop.c or octep_nhop.c to cut from - one with a fix taken
out, to see a case fail.

    python3 tools/test-nhop.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPUNHOP = os.environ.get('NPUNHOP_C') or os.path.join(ROOT, 'contrib', 'npuep', 'npunhop.c')
OCTEPNHOP = os.environ.get('OCTEP_NHOP_C') or os.path.join(ROOT, 'contrib', 'octep', 'octep_nhop.c')
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')

NPUEP_FUNCS = ('npuep_port_bridge', 'npuep_nhop_is_lagg', 'npuep_port_lagg', 'npuep_port_into', 'npuep_nhop_hint_fits',
               'npuep_nhop_port_sends', 'npuep_nhop_ether', 'npuep_nhop_ppp', 'npuep_nhop_not_ether', 'npuep_nhop_resolve',
               'npuep_nhop_resolve_via', 'npuep_nhop_resolve6')
NPUEP_STRUCTS = ('npuep_bridge_member', 'npuep_lagg_member', 'npuep_lagg_head')
OCTEP_FUNCS = ('octep_port_bridge', 'octep_port_lagg', 'octep_port_into', 'octep_nhop_hint_fits',
               'octep_nhop_port_sends', 'octep_nhop_ether', 'octep_nhop_ppp', 'octep_nhop_not_ether',
               'octep_nhop_resolve', 'octep_nhop_resolve_via', 'octep_nhop_resolve6')
OCTEP_STRUCTS = ('octep_bridge_member', 'octep_lagg_member', 'octep_lagg_head')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def function(text, name):
    """The definition of name in C text: its return type's line to its closing brace at column 0."""
    m = re.search(r'^(?:static )?[\w ]+\*?\n%s\(.*?^}\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def struct(text, name):
    m = re.search(r'^struct %s \{.*?^\};\n' % re.escape(name), text, re.S | re.M)
    return m.group(0) if m else None


def define(text, name):
    m = re.search(r'^#define\s+%s\s+(\S+)' % re.escape(name), text, re.M)
    return '#define %s %s' % (name, m.group(1)) if m else None


NPUNHOP_SRC = read(NPUNHOP)
OCTEPNHOP_SRC = read(OCTEPNHOP)
NPUFLOW_H = read(os.path.join(ROOT, 'contrib', 'npuep', 'npuflow.h'))
NPUFLOW_SRC = read(os.path.join(ROOT, 'contrib', 'npuep', 'npuflow.c'))
OCTEP_H = read(os.path.join(ROOT, 'contrib', 'octep', 'octep.h'))

# What a kernel gives both drivers: the types, the lookups and the resolvers, as models.
COMMON = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

#define __unused __attribute__((__unused__))
typedef unsigned char u_char;
/* sys/errno.h */
#define EPROTONOSUPPORT 43
#define EPFNOSUPPORT 46
#define ENETDOWN 50
#define ENETUNREACH 51
#define EHOSTUNREACH 65
/* sys/socket.h, net/if.h, net/ethernet.h, net/if_llatbl.h, net/route/nhop.h */
#define AF_INET 2
#define AF_INET6 28
#define IFF_LOOPBACK 0x8
#define ETHER_ADDR_LEN 6
#define LLE_MAX_LINKHDR 24
#define LLE_SF(fam, flags) (((flags) & 0xffff) | ((fam) << 16))
#define NHF_GATEWAY 0x0200
#define NHR_NONE 0
/* net/if_types.h */
#define IFT_ETHER 0x6
#define IFT_PPP 0x17
#define IFT_PROPVIRTUAL 0x35
#define IFT_TUNNEL 0x83
#define IFT_L2VLAN 0x87
#define IFT_IEEE8023ADLAG 0xa1
#define IFT_BRIDGE 0xd1

struct in_addr { uint32_t s_addr; };
struct in6_addr { uint8_t s6_addr[16]; };
struct sockaddr { uint8_t sa_len, sa_family; char sa_data[14]; };
struct sockaddr_in { uint8_t sin_len, sin_family; uint16_t sin_port; struct in_addr sin_addr; char sin_zero[8]; };
struct sockaddr_in6 { uint8_t sin6_len, sin6_family; uint16_t sin6_port; uint32_t sin6_flowinfo;
	struct in6_addr sin6_addr; uint32_t sin6_scope_id; };
struct ifnet { int type, flags, mtu; const char *dname; uint8_t lladdr[6]; void *if_lagg, *if_softc, *if_bridge; };
typedef struct ifnet *if_t;
struct nhop_object { struct ifnet *nh_ifp; int nh_flags;
	union { struct sockaddr gw_sa; struct sockaddr_in gw4_sa; struct sockaddr_in6 gw6_sa; }; };
struct epoch_tracker { int unused; };

static int epoch_depth, asked, asked_depth;
#define NET_EPOCH_ENTER(et) do { (void)&(et); epoch_depth++; } while (0)
#define NET_EPOCH_EXIT(et) do { (void)&(et); epoch_depth--; } while (0)

static struct nhop_object route;

static __unused struct nhop_object *
fib4_lookup(uint32_t fib, struct in_addr dst, uint32_t scopeid, uint32_t flags, uint32_t flowid)
{ (void)fib; (void)dst; (void)scopeid; (void)flags; (void)flowid; return (&route); }

static __unused struct nhop_object *
fib6_lookup(uint32_t fib, const struct in6_addr *dst, uint32_t scopeid, uint32_t flags, uint32_t flowid)
{ (void)fib; (void)dst; (void)scopeid; (void)flags; (void)flowid; return (&route); }

static __unused struct ifnet *
ifnet_byindex(unsigned int n)
{ return (n == 7 ? route.nh_ifp : NULL); }

static __unused int if_getflags(if_t i) { return (i->flags); }
static __unused int if_gettype(if_t i) { return (i->type); }
static __unused const char *if_getdname(if_t i) { return (i->dname); }
static __unused int if_getmtu(if_t i) { return (i->mtu); }
static __unused uint8_t *if_getlladdr(if_t i) { return (i->lladdr); }

/* the header the resolver keeps prepared: the neighbour's address, this side's, the type */
static void
linkhdr(u_char *desten, uint8_t t0, uint8_t t1)
{
	const u_char hdr[14] = { 0x02, 0, 0, 0, 0, 0xaa, 0x02, 0, 0, 0, 0, 0x10, t0, t1 };

	asked++;
	asked_depth = epoch_depth;
	memcpy(desten, hdr, sizeof(hdr));
}

static __unused int
arpresolve(struct ifnet *ifp, int is_gw, void *m, const struct sockaddr *dst, u_char *desten,
    uint32_t *pflags, void **plle)
{ (void)ifp; (void)is_gw; (void)m; (void)dst; (void)pflags; (void)plle; linkhdr(desten, 0x08, 0x00); return (0); }

static __unused int
nd6_resolve(struct ifnet *ifp, int gw_flags, void *m, const struct sockaddr *dst, u_char *desten,
    uint32_t *pflags, void **plle)
{ (void)ifp; (void)gw_flags; (void)m; (void)dst; (void)pflags; (void)plle; linkhdr(desten, 0x86, 0xdd); return (0); }

/*
 * The front port, the interface a route names when it is not the port, and a lagg the port can be in. Each
 * softc begins with its interface, as if_lagg.h's does.
 */
static struct { struct ifnet *ifp; } other_sc, lagg_sc, elsewhere;
static struct ifnet port0 = { IFT_ETHER, 0, 1500, "npuep", { 0x02, 0, 0, 0, 0, 0x03 }, NULL, NULL, NULL };
static struct ifnet other = { IFT_ETHER, 0, 1400, "bridge", { 0x02, 0, 0, 0, 0, 0x04 }, NULL, &other_sc, NULL };
static struct ifnet lagg0 = { IFT_ETHER, 0, 1500, "lagg", { 0x02, 0, 0, 0, 0, 0x05 }, NULL, &lagg_sc, NULL };
/* if_bridge.c's struct bridge_iflist and if_lagg.h's struct lagg_port, their heads */
static struct { void *next[2]; struct ifnet *ifp; void *sc; } in_bridge;
static struct { struct ifnet *ifp; void *sc; } in_lagg;

/* net/if_vlan_var.h: a VLAN on the interface a route would name, where main is asked for one */
static struct ifnet vlan0 = { IFT_L2VLAN, 0, 1400, "vlan", { 0x02, 0, 0, 0, 0, 0x04 }, NULL, NULL, NULL };
static uint16_t vid;
static struct ifnet *trunk_of(struct ifnet *i) { return (i == &vlan0 ? &other : NULL); }
static int tag_of(struct ifnet *i, uint16_t *v) { *v = vid; return (i == &vlan0 ? 0 : 22); }
static __unused struct ifnet *(*vlan_trunkdev_p)(struct ifnet *) = trunk_of;
static __unused int (*vlan_tag_p)(struct ifnet *, uint16_t *) = tag_of;
#define VLAN_TRUNKDEV(i) ((i)->type == IFT_L2VLAN ? (*vlan_trunkdev_p)(i) : NULL)
#define VLAN_TAG(i, v) ((i)->type == IFT_L2VLAN ? (*vlan_tag_p)((i), (v)) : 22)

/* family route-type driver-name hint member vlan: what main is asked */
static int family, hint;

/* where the front port is: in what the route names, in another one, in none, or in a lagg that is in the first two */
static void
member(const char *where)
{
	struct ifnet *in = &port0;
	int lagg = strncmp(where, "lagg-", 5) == 0;

	other_sc.ifp = &other;
	lagg_sc.ifp = &lagg0;
	if (lagg) {
		in_lagg.ifp = &port0;
		in_lagg.sc = &lagg_sc;
		port0.if_lagg = &in_lagg;
		in = &lagg0;
		where += 5;
	}
	if (strcmp(where, "none") == 0)
		return;
	if (strcmp(other.dname, "lagg") == 0) {
		in_lagg.ifp = in;
		in_lagg.sc = strcmp(where, "in") == 0 ? (void *)&other_sc : (void *)&elsewhere;
		in->if_lagg = &in_lagg;
	} else {
		in_bridge.ifp = in;
		in_bridge.sc = strcmp(where, "in") == 0 ? (void *)&other_sc : (void *)&elsewhere;
		in->if_bridge = &in_bridge;
	}
}

static void
setup(char **argv)
{
	family = atoi(argv[1]);
	if (strcmp(argv[2], "port") == 0)
		route.nh_ifp = &port0;
	else {
		other.type = (int)strtol(argv[2], NULL, 0);
		other.dname = argv[3];
		vid = (uint16_t)atoi(argv[6]);
		route.nh_ifp = strcmp(argv[6], "-") == 0 ? &other : &vlan0;
	}
	hint = atoi(argv[4]);
	member(argv[5]);
}

static void
say(int rc, const uint8_t *dmac, const uint8_t *smac, unsigned iface, int tag, int mtu, int from, int vlan, int canary)
{
	printf("rc %d asked %d asked_depth %d epoch %d iface %u tag 0x%04x mtu %d from %d vlan %d canary %02x "
	    "dmac %02x:%02x:%02x:%02x:%02x:%02x smac %02x:%02x:%02x:%02x:%02x:%02x\n", rc, asked,
		asked_depth, epoch_depth, iface, tag, mtu, from, vlan, canary, dmac[0], dmac[1], dmac[2], dmac[3],
		dmac[4], dmac[5], smac[0], smac[1], smac[2], smac[3], smac[4], smac[5]);
}
'''

NPUEP_HARNESS = COMMON + r'''
@DEFINES@
@STRUCTS@

static int npugiu_port_count(void) { return (1); }
static void *npugiu_port_ifp(int i) { return (i == 0 ? &port0 : NULL); }
static int npugiu_port_link(int i) { (void)i; return (1); }
/* the ports their lagg does not send by, which npuep_lagg_look writes down: tools/test-lagg-member.py */
static volatile unsigned npuep_lagg_idle;
static unsigned atomic_load_int(volatile unsigned *p) { return (*p); }
static uint8_t npugiu_port_iface(int i) { (void)i; return (3); }
static uint16_t npugiu_port_tag(int i) { (void)i; return (0x0103); }
/* no VLAN here: the route's interface is the port, or not a VLAN of it */
static int npuep_nhop_vlan_port(struct ifnet *ifp, uint16_t *vlan) { (void)ifp; (void)vlan; return (-1); }

@FUNCTIONS@

/* what the flow maker counts a next hop that was not found as: npuflow.c */
struct npuflow_softc { uint64_t flow_vlan_kept, make_nonhop; };
@COUNT@

int
main(int argc, char **argv)
{
	static struct npuflow_softc sc;
	struct { struct npuep_nhop n; uint8_t after[32]; } out;
	uint32_t dst6[4] = { 0x000db820, 0, 0, 0x01000000 };
	int rc;

	if (argc != 7)
		return (2);
	setup(argv);
	npuep_lagg_idle = getenv("LAGG_IDLE") != NULL;
	memset(&out, 0xee, sizeof(out));
	if (family > 10)	/* the gateway of a rule, out of the same interface */
		rc = npuep_nhop_resolve_via(family == 16 ? AF_INET6 : AF_INET, 7, dst6, hint, &out.n);
	else if (family == 6)
		rc = npuep_nhop_resolve6(dst6, hint, &out.n);
	else
		rc = npuep_nhop_resolve(0x010200c0, hint, &out.n);
	if (rc != 0)
		npuflow_make_nonhop(&sc, rc, vid);
	printf("vlans %d others %d ", (int)sc.flow_vlan_kept, (int)sc.make_nonhop);
	say(rc, out.n.dmac, out.n.smac, out.n.iface, out.n.tag, out.n.mtu, out.n.from_hint, out.n.vlan, out.after[0]);
	return (0);
}
'''

OCTEP_HARNESS = COMMON + r'''
@DEFINES@
@STRUCTS@

struct octep_dp_if { if_t ifp; uint32_t lif_iface; int link; };
struct octep_softc { int dp_vlan_flows; struct octep_dp_if dp_if[OCTEP_DP_IF_MAX]; volatile uint32_t dp_lagg_idle; };
static uint32_t atomic_load_32(volatile uint32_t *p) { return (*p); }

static int
octep_nhop_vlan_port(struct octep_softc *sc, struct ifnet *ifp, uint16_t *vlan)
{ (void)sc; (void)ifp; (void)vlan; return (-1); }

@FUNCTIONS@

int
main(int argc, char **argv)
{
	static struct octep_softc softc;
	struct { struct octep_nhop n; uint8_t after[32]; } out;
	uint32_t dst6[4] = { 0x000db820, 0, 0, 0x01000000 };
	int rc;

	if (argc != 7)
		return (2);
	setup(argv);
	softc.dp_if[0].ifp = &port0;
	softc.dp_if[0].lif_iface = 3;
	softc.dp_if[0].link = 1;
	softc.dp_lagg_idle = getenv("LAGG_IDLE") != NULL;	/* octep_lagg_look */
	memset(&out, 0xee, sizeof(out));
	if (family > 10)	/* the gateway of a rule, out of the same interface */
		rc = octep_nhop_resolve_via(&softc, family == 16 ? AF_INET6 : AF_INET, 7, dst6, hint, &out.n);
	else if (family == 6)
		rc = octep_nhop_resolve6(&softc, (const uint8_t *)dst6, hint, &out.n);
	else
		rc = octep_nhop_resolve(&softc, 0x010200c0, hint, &out.n);
	say(rc, out.n.dmac, out.n.smac, out.n.iface, 0x0103, out.n.mtu, out.n.from_flow, out.n.vlan, out.after[0]);
	return (0);
}
'''


def compile_harness(tmp, name, harness, defines, structs, functions):
    source = (harness.replace('@DEFINES@', '\n'.join(defines))
              .replace('@STRUCTS@', '\n'.join(structs))
              .replace('@FUNCTIONS@', '\n'.join(functions)))
    c = os.path.join(tmp, name + '.c')
    exe = os.path.join(tmp, name)
    with open(c, 'w', encoding='utf-8', newline='\n') as f:
        f.write(source)
    done = subprocess.run([CC, '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-Wno-unused-parameter',
                           '-o', exe, c], capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError('%s did not compile with every warning fatal:\n%s' % (name, done.stderr))
    return exe


ETHER, PPP, VIRTUAL, TUNNEL, VLAN, BRIDGE = 0x6, 0x17, 0x35, 0x83, 0x87, 0xd1
EPROTONOSUPPORT, EPFNOSUPPORT, ENETUNREACH = 43, 46, 51
NEIGHBOUR, THIS_SIDE, THE_BRIDGE = '02:00:00:00:00:aa', '02:00:00:00:00:03', '02:00:00:00:00:04'


class Nhop(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if CC is None:
            raise unittest.SkipTest('no C compiler here')
        cls.tmp = tempfile.mkdtemp(prefix='test-nhop-')
        cls.npuep = compile_harness(
            cls.tmp, 'npuep', NPUEP_HARNESS.replace('@COUNT@', function(NPUFLOW_SRC, 'npuflow_make_nonhop')), [],
            [struct(NPUFLOW_H, 'npuep_nhop')] + [struct(NPUNHOP_SRC, n) for n in NPUEP_STRUCTS],
            [function(NPUNHOP_SRC, n) for n in NPUEP_FUNCS])
        cls.octep = compile_harness(
            cls.tmp, 'octep', OCTEP_HARNESS,
            [define(OCTEP_H, 'OCTEP_DP_IF_MAX'), define(OCTEP_H, 'OCTEP_DP_IF_PORT_AUTO')],
            [struct(OCTEP_H, 'octep_nhop')] + [struct(OCTEPNHOP_SRC, n) for n in OCTEP_STRUCTS],
            [function(OCTEPNHOP_SRC, n) for n in OCTEP_FUNCS])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def resolve(self, exe, family, route='port', name='npuep', hint=-1, member='in', vlan='-', idle=False):
        """One lookup: the route out of the port, or out of an interface of type route named name, which the port is a
        member of or not, or out of a VLAN on that one; idle, the port's lagg does not send by it."""
        ran = subprocess.run([exe, str(family), route if route == 'port' else hex(route), name, str(hint), member,
                              str(vlan)], capture_output=True, text=True, timeout=30,
                             env=dict(os.environ, LAGG_IDLE='1') if idle else None)
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        words = ran.stdout.split()
        return dict(zip(words[0::2], words[1::2]))

    def test_the_parts_are_in_the_sources(self):
        for name in NPUEP_FUNCS:
            self.assertIsNotNone(function(NPUNHOP_SRC, name), name + ' is not in npunhop.c')
        for name in OCTEP_FUNCS:
            self.assertIsNotNone(function(OCTEPNHOP_SRC, name), name + ' is not in octep_nhop.c')
        self.assertIsNotNone(struct(NPUFLOW_H, 'npuep_nhop'))
        self.assertIsNotNone(struct(OCTEP_H, 'octep_nhop'))
        for name in NPUEP_STRUCTS:
            self.assertIsNotNone(struct(NPUNHOP_SRC, name), name + ' is not in npunhop.c')
        for name in OCTEP_STRUCTS:
            self.assertIsNotNone(struct(OCTEPNHOP_SRC, name), name + ' is not in octep_nhop.c')

    # #486 -------------------------------------------------------------------------------------------

    def assert_whole(self, r, tag='0x0103'):
        self.assertEqual((r['rc'], r['asked'], r['asked_depth'], r['epoch']), ('0', '1', '1', '0'), r)
        self.assertEqual(r['dmac'], NEIGHBOUR, r)
        self.assertEqual((r['iface'], r['tag'], r['smac']), ('3', tag, THIS_SIDE),
                         'the rest of the link header ran over the next hop: %r' % r)
        self.assertEqual(r['mtu'], '1500')
        self.assertEqual(r['canary'], 'ee', 'a byte past the next hop was written')

    def test_486_armada_v4_only_the_neighbour_s_address_lands_in_dmac(self):
        # issue 483's symptom when the header runs over: iface 8, the first byte of 0x0800
        self.assert_whole(self.resolve(self.npuep, 4))

    def test_486_armada_v6_only_the_neighbour_s_address_lands_in_dmac(self):
        self.assert_whole(self.resolve(self.npuep, 6))

    def test_486_octeon_tx_the_next_hop_whole_after_the_call(self):
        self.assert_whole(self.resolve(self.octep, 4))

    # #800 -------------------------------------------------------------------------------------------

    def assert_refused(self, r, rc, vlan=False):
        """Refused with rc; on the ARMADA counted as a VLAN's connection left to the host, or as one with no next hop."""
        self.assertEqual(r['rc'], str(rc), r)
        if 'vlans' in r:
            self.assertEqual((r['vlans'], r['others']), ('1', '0') if vlan else ('0', '1'), r)
        self.assertEqual(r['asked'], '0', 'a neighbour was asked through an interface that is not Ethernet')
        self.assertEqual(r['epoch'], '0', 'the net epoch was left held')

    def test_800_a_tunnel_s_interface_is_refused_before_the_hint_and_the_neighbour(self):
        # the hint is the bridge member the flow's frames arrive on, as on the XGS 126 of #792
        for exe in (self.npuep, self.octep):
            for family in ((4, 6) if exe == self.npuep else (4,)):
                with self.subTest(exe=os.path.basename(exe), family=family):
                    self.assert_refused(self.resolve(exe, family, TUNNEL, 'ipsec', hint=0), EPFNOSUPPORT)

    def test_800_a_ppp_link_is_refused_as_one(self):
        for exe in (self.npuep, self.octep):
            for route, name in ((PPP, 'tun'), (VIRTUAL, 'ng')):
                with self.subTest(exe=os.path.basename(exe), name=name):
                    self.assert_refused(self.resolve(exe, 4, route, name, hint=0), EPROTONOSUPPORT)
        self.assert_refused(self.resolve(self.npuep, 6, VIRTUAL, 'ng', hint=0), EPROTONOSUPPORT)

    def test_800_a_bridge_still_takes_the_hint(self):
        # Ethernet underneath: the refusal is not the hint's end
        for exe in (self.npuep, self.octep):
            with self.subTest(exe=os.path.basename(exe)):
                r = self.resolve(exe, 4, BRIDGE, 'bridge', hint=0)
                self.assertEqual((r['rc'], r['asked'], r['from'], r['iface']), ('0', '1', '1', '3'), r)
                self.assertEqual((r['dmac'], r['smac'], r['mtu']), (NEIGHBOUR, THE_BRIDGE, '1400'), r)

    # #1631 ------------------------------------------------------------------------------------------

    WAYS = (4, 6, 14, 16)		# a route's, on each family, and a rule's gateway on each

    def ways(self):
        """Each driver by each way."""
        return [(driver, exe, way) for driver, exe in (('ARMADA', self.npuep), ('OCTEON TX', self.octep))
                for way in self.WAYS]

    def test_1631_a_port_stands_in_for_what_it_is_in(self):
        for route, name, member in ((BRIDGE, 'bridge', 'in'), (ETHER, 'lagg', 'in'), (BRIDGE, 'bridge', 'lagg-in')):
            for driver, exe, way in self.ways():
                with self.subTest(driver=driver, way=way, name=name, member=member):
                    r = self.resolve(exe, way, route, name, hint=0, member=member)
                    self.assertEqual((r['rc'], r['asked'], r['from'], r['iface']), ('0', '1', '1', '3'), r)
                    self.assertEqual((r['dmac'], r['smac'], r['mtu']), (NEIGHBOUR, THE_BRIDGE, '1400'), r)
                    self.assertEqual(r['vlan'], '0', r)

    def test_a_port_that_its_lagg_does_not_send_by_stands_in_for_nothing(self):
        for route, name, member in ((ETHER, 'lagg', 'in'), (BRIDGE, 'bridge', 'lagg-in')):
            for way in self.WAYS:
                for exe in (self.npuep, self.octep):
                    with self.subTest(exe=os.path.basename(exe), name=name, member=member, way=way):
                        self.assert_refused(self.resolve(exe, way, route, name, hint=0, member=member, idle=True),
                                            ENETUNREACH)

    def test_1631_but_not_for_a_vlan_on_it(self):
        """The frame would leave without the VLAN's tag: a VLAN on the lagg or on the bridge the port is in."""
        for route, name, member in ((ETHER, 'lagg', 'in'), (BRIDGE, 'bridge', 'in'), (BRIDGE, 'bridge', 'lagg-in')):
            for driver, exe, way in self.ways():
                with self.subTest(driver=driver, way=way, name=name, member=member):
                    self.assert_refused(self.resolve(exe, way, route, name, hint=0, member=member, vlan=40),
                                        ENETUNREACH, vlan=True)

    def test_1631_and_for_nothing_else(self):
        """Another bridge's port, one in no bridge, a lagg's that is in none or in another, and a route out of what no
        front port can be in: a VLAN's interface that is none, a card of the host's own."""
        for route, name, member in (
                (BRIDGE, 'bridge', 'out'), (BRIDGE, 'bridge', 'none'), (BRIDGE, 'bridge', 'lagg-none'),
                (BRIDGE, 'bridge', 'lagg-out'), (ETHER, 'lagg', 'out'), (ETHER, 'lagg', 'none'),
                (VLAN, 'vlan', 'none'), (ETHER, 'igb', 'none')):
            for driver, exe, way in self.ways():
                with self.subTest(driver=driver, way=way, name=name, member=member):
                    self.assert_refused(self.resolve(exe, way, route, name, hint=0, member=member), ENETUNREACH)

    def test_1631_with_no_port_handed_in_there_is_none(self):
        for driver, exe, way in self.ways():
            with self.subTest(driver=driver, way=way):
                self.assert_refused(self.resolve(exe, way, BRIDGE, 'bridge'), ENETUNREACH)


if __name__ == '__main__':
    unittest.main(verbosity=2)
