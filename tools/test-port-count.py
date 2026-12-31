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
"""What the coprocessor forwarded is added to a front port's counters as an interface counts it.

On the XGS 87 to 138 the coprocessor's count of what came in by a port behind the switch has four bytes a
frame more than the frame; of what came in by one of its own MACs, and of what went out, it has not. The
driver took the four off on every port, so Port9 to Port12 of an XGS 136 were counted low (measured
2026-12-30, docs/measurements/xgs136-counts-2026-10-19.md).

npuflow_lif_count is cut out of contrib/npuep/npuflow.c and compiled with stand-ins for the kernel, every
warning fatal, beside the port table of every model as contrib/npuep/npuep.c has it.

    python3 tools/test-port-count.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


FLOW = read('contrib/npuep/npuflow.c')
NPUEP = read('contrib/npuep/npuep.c')
HEADER = read('contrib/npuep/npuep.h')


def one(pattern, text, what):
    """What the pattern finds in the text, which must be there once."""
    found = re.findall(pattern, text, re.S | re.M)
    if len(found) != 1:
        raise AssertionError('%s: found %d times' % (what, len(found)))
    return found[0]


def define(name):
    return one(r'^#define\s+%s\s[^\n]*\n' % name, FLOW + HEADER, name)


TABLES = re.findall(r'^static const struct npuep_front_port (npuep_ports_\w+)\[\] = \{.*?^\};\n', NPUEP, re.S | re.M)

PROGRAM = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define	nitems(a)	(sizeof(a) / sizeof((a)[0]))
@DEFINES@
@STRUCT@
@TABLES@
static const struct npuep_front_port *npuep_front_ports;
static int npuep_nfront;
typedef struct ifnet { uint64_t count[4]; } *if_t;
struct epoch_tracker { int in; };
enum { IFCOUNTER_IPACKETS, IFCOUNTER_IBYTES, IFCOUNTER_OPACKETS, IFCOUNTER_OBYTES };
static struct npuflow_softc {
	struct { uint32_t vlan; int port; } vlan_lif[2];
	int vlan_lif_n, lif_apply;
	uint64_t lif_unknown, lif_vlan, lif_applied, lif_pkts[NPUEP_NFRONT][2], lif_bytes[NPUEP_NFRONT][2];
	uint8_t lif_seen[NPUEP_NFRONT];
} sc;
static struct ifnet host[NPUEP_NFRONT], vlanif;
static void epoch(struct epoch_tracker *et, int in) { et->in = in; }
#define	NET_EPOCH_ENTER(et)	epoch(&(et), 1)
#define	NET_EPOCH_EXIT(et)	epoch(&(et), 0)
static int npugiu_port_count(void) { return (npuep_nfront); }
static uint32_t npugiu_port_iface(int port) { return (npuep_front_ports[port].iface_id); }
static if_t npugiu_port_ifp(int port) { return (&host[port]); }
static struct ifnet *VLAN_DEVAT(struct ifnet *ifp, uint16_t vlan) { return (ifp != NULL && vlan == 7 ? &vlanif : NULL); }
static void if_inc_counter(if_t ifp, int which, uint64_t n) { ifp->count[which] += n; }
static uint32_t le32dec(const void *p) { uint32_t v; memcpy(&v, p, sizeof(v)); return (v); }
@FUNCTION@
static int wrong;

/* One message of the coprocessor's: frames of size bytes in, each with extra on it, and half as many of 60 out. */
static void
message(uint32_t lif, uint64_t frames, uint32_t size, uint32_t extra)
{
	uint64_t by[2] = { frames * (size + extra), frames / 2 * 60 }, pk[2] = { frames, frames / 2 };
	uint32_t w[4];
	int d;

	for (d = 0; d < 2; d++) {
		w[2 * d] = (uint32_t)by[d];
		w[2 * d + 1] = (uint32_t)(pk[d] << NPUFLOW_HW_PKT_SHIFT | by[d] >> 32);
	}
	npuflow_lif_count(&sc, lif, (const uint8_t *)w);
}

static void
is(const char *what, const struct npuep_front_port *p, const struct ifnet *ifp, uint64_t frames, uint32_t size)
{

	if (ifp->count[0] == frames && ifp->count[1] == frames * size && ifp->count[2] == frames / 2 &&
		ifp->count[3] == frames / 2 * 60)
		return;
	printf("%s, tag %04x, %s: %ju frames and %ju bytes in for %ju of %u, %ju and %ju out\n", p->label, p->tag, what,
		(uintmax_t)ifp->count[0], (uintmax_t)ifp->count[1], (uintmax_t)frames, size, (uintmax_t)ifp->count[2],
		(uintmax_t)ifp->count[3]);
	wrong = 1;
}

static void
model(const struct npuep_front_port *ports, size_t n)
{
	uint32_t extra;
	size_t i;

	npuep_front_ports = ports;
	npuep_nfront = (int)n;
	for (i = 0; i < n; i++) {
		extra = (ports[i].tag & 0x8000) != 0 ? 4 : 0;
		memset(&sc, 0, sizeof(sc));
		memset(host, 0, sizeof(host));
		memset(&vlanif, 0, sizeof(vlanif));
		sc.lif_apply = 1;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 3000000, 1514, extra);
		is("full frames", &ports[i], &host[i], 3000000, 1514);
		if (sc.lif_bytes[i][0] != 3000000ULL * 1514 || sc.lif_seen[i] != 1)
			wrong = printf("%s: what the driver keeps of it\n", ports[i].label);
		memset(host, 0, sizeof(host));
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 1000, 60, extra);
		is("small frames", &ports[i], &host[i], 1000, 60);
		memset(host, 0, sizeof(host));
		sc.vlan_lif_n = 1;
		sc.vlan_lif[0].vlan = 7;
		sc.vlan_lif[0].port = (int)i;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT | 7, 1000, 1000, extra);
		is("a VLAN's, on its port", &ports[i], &host[i], 1000, 1000);
		is("a VLAN's, on its interface", &ports[i], &vlanif, 1000, 1000);
		sc.lif_apply = 0;
		message((uint32_t)ports[i].iface_id << RPC_LIF_IFACE_SHIFT, 1000, 1000, extra);
		is("with the counts not added", &ports[i], &host[i], 1000, 1000);
	}
	memset(&sc, 0, sizeof(sc));
	message(63u << RPC_LIF_IFACE_SHIFT, 1000, 1000, 0);
	if (sc.lif_unknown != 1)
		wrong = printf("a port that is not there was counted\n");
}

int
main(void)
{

@MODELS@
	return (wrong != 0);
}
'''


@unittest.skipUnless(CC, 'no C compiler here')
class AFrontPortsBytes(unittest.TestCase):

    def test_each_port_of_each_model(self):
        self.assertGreater(len(TABLES), 3)
        tables = [one(r'^static const struct npuep_front_port %s\[\] = \{.*?^\};\n' % name, NPUEP, name) for name in TABLES]
        self.assertIn('0x0004', ''.join(tables), 'a port that is not behind the switch')
        source = PROGRAM
        for name, text in (
                ('DEFINES', ''.join(define(n) for n in ('NPUFLOW_HW_PKT_SHIFT', 'RPC_LIF_IFACE_SHIFT', 'NPUEP_NFRONT'))),
                ('STRUCT', one(r'^struct npuep_front_port \{.*?^\};\n', HEADER, 'struct npuep_front_port')),
                ('TABLES', '\n'.join(tables)),
                ('FUNCTION', one(r'^static void\nnpuflow_lif_count\([^;{]*?\)\n\{.*?^\}\n', FLOW, 'npuflow_lif_count')),
                ('MODELS', '\n'.join('\tmodel(%s, nitems(%s));' % (n, n) for n in TABLES))):
            source = source.replace('@%s@' % name, text)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'ports.c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(source)
            built = subprocess.run([CC, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-o', path[:-2], path],
                                   capture_output=True, text=True, check=False)
            self.assertEqual(built.returncode, 0, built.stderr)
            done = subprocess.run([path[:-2]], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, ''), done.stdout)


if __name__ == '__main__':
    unittest.main()
