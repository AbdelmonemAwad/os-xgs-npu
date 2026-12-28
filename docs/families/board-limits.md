<!-- reviewed: 2026-10-18 -->
# Each board's own limits

Written 2026-10-18. The two drivers no longer carry bench-sized tables: each sizes itself from what
the coprocessor says about its own board, and from the host's memory, and each figure can be set by
hand at the loader. This page is for an owner with any XGS that has a coprocessor: what the driver
will use on your board, where the number comes from, and what has been measured.

**Only the XGS 3300 (OCTEON TX) and the XGS 136 (ARMADA) have been measured.** Everything else in the
tables below is what the code will do on other boards of the same family; it has not been run on
them.

## Where the numbers come from

Every board answers `PLATFORM_READ` with its platform block - `struct platform_info` in the vendor's
tree - which states how many connections, next hops and IPsec associations the coprocessor holds,
how many cores it has and how many high-priority rings it asks the host for. The command changes
nothing on the far side. Both drivers read it once and print it:

    octep0: rpc: the board holds 2000000 connections, 65536 next hops and 4001450 microflows, ...
    npuep0: rpc: platform XGS_DT2 (id 1, assembly AMDA0201-0003): 4 cores, 128 interfaces, 1 high ring(s), 1500000 connections, 65536 next hops, 16384 associations, microflow timeout 10 s

| | XGS 3300 (measured) | XGS 136 (measured) |
|---|---|---|
| platform | XGS_1US, AMDA0202 | XGS_DT2, AMDA0201-0003 |
| coprocessor cores | 20 | 4 |
| connections | 2,000,000 | 1,500,000 |
| next hops | 65,536 | 65,536 |
| IPsec associations | - | 16,384 |
| high-priority rings asked for | 1 | 1 |
| default microflow timeout | 10 s | 10 s |
| host | Ryzen V1780B, 16 GB | Ryzen R1606G, 8 GB |

## What the drivers take

**The connection table** is the board's figure, or what a sixteenth of the host's memory holds if
that is fewer. An entry, with its share of the hash chains, the free stack and the live list, is
~~284 bytes on the OCTEON TX driver and about 170 on the ARMADA one~~ 516 bytes on the OCTEON TX
driver and 444 on the ARMADA one: each struct's size, which `OCTEP_CONN_BUDGET` and
`NPUFLOW_CONN_BUDGET` hold, and 12. The XGS 136's memory then holds fewer than its board's
1,500,000 (read on 2026-11-30).

| | XGS 3300 | XGS 136 | a host with 8 GB | a host with 4 GB |
|---|---|---|---|---|
| OCTEON TX (`octep`) | **2,000,000**, ~~568 MB~~ 1,032 MB | - | ~~about 1.8 million~~ about a million | ~~about 900,000~~ about 500,000 |
| ARMADA (`npuep`) | - | ~~**1,500,000, 262 MB**~~ **1,195,441, 531 MB** | ~~the board's figure~~ about 1.2 million | ~~about 1.4 million~~ about 600,000 |

The OCTEON TX driver allocates at attach, before the block is read, and the block then lowers what
it will use if the board holds fewer. The ARMADA driver allocates when the block has been read, at
the board's own size; if a board never answers, it allocates its family default after two minutes.

**The next-hop table** is the board's figure (65,536 on both) and only the part in use is searched.

**The rate connections are handed over.** On the XGS 3300, flow writes go to the high-priority ring
the board asks for, posted without waiting for each answer; up to 8,000 a second. On the XGS 136 ~~every
command now waits for its answer~~ flow writes go to the high-priority ring as well, posted, since
2026-10-18 ([measured](../measurements/xgs136-hardware-2026-10-18.md#a-thousand-connections-taken-out-at-once)),
and since 2026-12 a take-back's reclaim alone is waited for again, for the slot's totals its answer ends
with ([1234](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1234)), as [parity](parity.md#the-table)
says (corrected 2026-12-23); a command that is waited for spins for up to 2 ms instead of sleeping 10 ms
each time: the average answer took 138 microseconds over the first 399 commands after a boot, and the
sweep makes up to 256 connections a second (`flow.make_per_sweep`). Since
[issue 885](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/885) a new connection is also made between
sweeps, when one of its directions has had sixteen frames handed to the host, as the XGS 3300 makes one
between polls: up to 16 a run (`flow.fast_make_per_run`), and a run makes only when it began a
hundredth of a second or more after the last run ended, so at most a hundred such runs a second: 1,600
connections a second besides the sweep's. When the coprocessor is slow to answer, a run takes longer
and the next waits its hundredth from that run's end, so the control channel has a hundredth of rest
after every run and fewer are made. The 8,000 a second of `flow.fast_make_per_sec`, the XGS 3300's
figure, binds only with more than 80 a run. Nothing is made between sweeps while the sweep is stopped
(`flow.period` 0). What they cost the XGS 136 is not measured yet.

**Transmit rings.** The OCTEON TX host sends on as many of the board's datapath rings as it has
CPUs, up to seven beside the first: on the XGS 3300, forwarding with offload off went from 4.31 to
9.35 Gbit/s (measured on 2026-10-17; its page is not published yet). ~~The ARMADA driver still
transmits on one queue.~~ The ARMADA driver sends on all four transmit queues the device is given,
each with its own lock and buffers, a connection kept to one queue by its flow id - measured on the
XGS 136 with every queue in use and nothing falling back, the gigabit link full either way
([ipv6-and-queues-2026-10-18](../measurements/ipv6-and-queues-2026-10-18.md#the-xgs-136s-four-transmit-queues)).

**Address translation.** An IPv4 connection pf translates at one of its ends goes into hardware, and the
coprocessor writes the translation: of the source, as Source NAT and a one-to-one translation opened from
inside have it, and since 2026-12-27 of the destination, as a port forward (Destination NAT) and a
one-to-one translation opened from outside have it. Until then both drivers read pf's record of the second
kind the wrong way round, and the host carried every frame of it
([#1489](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1489)). `tools/test-port-forward.py` holds
both drivers' own code to it, and it is measured on the XGS 3300 and the XGS 136
([port-forward-2026-12-27](../measurements/port-forward-2026-12-27.md)).

A connection translated at both ends stays with the host. NAT reflection makes such ones where *Automatic
source NAT for Reflection* is on, and a port forward makes one by itself when pf has to change the client's
port as well. The attempts are counted (`dev.octep.0.dp.flow_nat_both`, `dev.npuep.0.flow.nat_both`), and
XGS: Overview has them among the reasons a connection stayed with the firewall. One translated between IPv6
and IPv4 stays with the host too.

**IPv6.** Both drivers hand untranslated IPv6 connections to the coprocessor. A connection pf
translates, or one an IPsec policy covers, stays with the host. On the XGS 3300, IPv6 from the PC to
a server behind another port ran at 9.24 Gbit/s, and 9.27 back, with all eighteen directions in
hardware ([ipv6-and-queues-2026-10-18](../measurements/ipv6-and-queues-2026-10-18.md#ipv6-through-the-xgs-3300)).
On the XGS 136 the switch in front of the coprocessor drops multicast until it is told otherwise, so
IPv6 could not find a neighbour on a routed port; the driver now opens multicast on every port whose
interface has joined a group (the agent's `ALLMULTI`), which every interface with an IPv6 address has
([the finding](../findings/the-switch-drops-multicast-on-the-armada.md)). The 136's IPv6 flows are
built and installed, and carry traffic: routed IPv6 TCP ran in hardware at 921 Mbit/s with the CPUs 7 %
busy on 2026-11-11, on a test build with its new settings at 0
([measured](../measurements/receive-path-limits-2026-11-11.md)).

## Setting them by hand

All are loader tunables (System: Settings: Tunables, then a reboot) or sysctls that take effect at once.

| setting | driver | what it does | default |
|---|---|---|---|
| `hw.octep.flow_max` | OCTEON TX | connection table size, 1,024 to 2,000,000 | the board's, capped by a 16th of memory |
| `hw.octep.txq` | OCTEON TX | transmit rings beside the first | 7, capped by CPUs and the board's rings |
| `dev.octep.0.rpc.hi_post` | OCTEON TX | post flow writes on the high-priority ring | 1 |
| `dev.octep.0.dp.fast_make_per_sec` | OCTEON TX | connections made a second at most | 8000 |
| `hw.npuep.flow_max` | ARMADA | connection table size, 1,024 to 2,000,000 | the board's, capped by a 16th of memory |
| `dev.npuep.0.flow.make_per_sweep` | ARMADA | ~~connections made a second at most~~ connections a sweep makes at most, one sweep a second | 256 |
| `dev.npuep.0.flow.fast_make_per_run` | ARMADA | connections one run between sweeps makes at most; a run makes only a hundredth of a second or more after the last one ended, so 1,600 a second at most at the default, besides the sweep's | 16 |
| `dev.npuep.0.flow.fast_make_per_sec` | ARMADA | connections made between sweeps a second at most, besides the sweep's; below the runs' pace only with more than 80 a run | 8000 |
| `hw.npuep.giu.txq` | ARMADA | transmit queues the stack sends on; 1 sends everything on the first, as before 2026-10-18 | 4, capped by CPUs |

The driver says on every boot which it used and why. The two lines below were printed on 2026-10-18,
before the entry grew ([1250](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1250)); the same lines now
give the XGS 3300's table 1,032 MB, and the XGS 136's 1,195,441 connections in 531 MB, as the table
above says (added 2026-12-23):

    octep0: flow table: 2000000 connections, 2097152 chains, 568388608 bytes - this host's own size (the family's 2000000; a 16th of 16282 MB of memory holds 3757274)
    npuep0: flow table: 1500000 connections, 2097152 chains, 65536 next hops, 262223616 bytes - this host's own size (the board's 1500000; a 16th of 8098 MB of memory holds 3085905)

## Which boards this reaches

| family | coprocessor | boards (from the assembly map) | this page applies |
|---|---|---|---|
| OCTEON TX | `177d:a300` | the 1US boards, AMDA0202: XGS 2100, 2300, 3100, 3300 | yes - measured on the XGS 3300 |
| ARMADA | `11ab:7080` | AMDA0200 XGS 87/107, AMDA0201 XGS 126/136, AMDA0208 XGS 116, AMDA0224 XGS 138 | yes - measured on the XGS 136 |
| OCTEON TX2, TX2 98XX | `177d:b200`, `177d:b100` | the larger boards | no driver here yet |
| GR, TOPAZ | none | boards without a coprocessor | nothing here applies |

~~Which family the 1UL boards (AMDA0203, XGS 4300/4500) and the 88-138 generation belong to has not
been read off a board; the driver that attaches is the answer.~~ The assembly map
([families](README.md#assembly-to-platform)) puts the 1UL boards (AMDA0203, XGS 4300/4500) in OCTEON
TX2 and AMDA0224 (XGS 138) in ARMADA; the XGS 88, 108, 118 and 128 (AMDA0220 to AMDA0223) are TOPAZ,
with no coprocessor ([TOPAZ](topaz.md)). None of them has been run here (corrected 2026-12-23).
