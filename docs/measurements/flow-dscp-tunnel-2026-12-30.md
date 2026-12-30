<!-- reviewed: 2026-12-30 -->
# pf's DSCP mark through an IPsec tunnel, measured on the XGS 3300 and the XGS 136, 2026-12-30

A rule that sets a DSCP has pf write that value into every packet of the connections it matches. A packet
that leaves through an IPsec tunnel has two places for it: the packet itself, which the far end delivers,
and the tunnel's own header around it, which is all that a provider, or the switch inside an XGS 3300, can
read of an encrypted packet. FreeBSD's own encryption fills in both. With the coprocessor encrypting, two
things were wrong up to v0.2.0-alpha.6, both found while
[issue 1507](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1507) was worked on:

- **A marked connection through a tunnel never went into hardware.** What the fast path does with the mark
  of a packet it encrypts had not been measured, so the connection was left with the host. That cost more
  than it seemed: while a class of os-trafficpriority has a queue in the switch, every IPv4 connection has a
  mark - 0 where no class gives it another, so that a sender's own DSCP does not put it into a class's
  queue - and so no IPv4 connection through a tunnel went into hardware at all.
- **The tunnel's own header had a DSCP of 0, whatever the packet inside carried.** The drivers wrote it so
  around every packet the host handed over. A provider saw no mark, and a class's queue in the switch never
  got a frame of a tunnel.

Now a connection without a mark, or with a mark of 0, goes into hardware, and its packets reach the far end with
the DSCP they would have had from the host. One with any other mark stays with the host while it leaves
encrypted, and the host writes that mark into both places.

## How it was measured

- **The tunnel**: IKEv2, AES-GCM-256 for ESP, between the second XGS 3300 (vendor version 22) and the XGS
  136 (vendor version 21), both on OPNsense 26.7.11. Each was in turn the appliance under test, the one that
  forwards the connection into the tunnel. The other one's host decrypted by its own code meanwhile, so that
  each frame of the tunnel could be read on its port as it arrived, with its header.
- **The connection**: UDP from a computer behind the appliance under test to a program on the other one, 50
  datagrams a second of about 900 bytes, each answered with the TOS byte its sender uses. Each end counts
  the TOS byte of what reaches it, 300 datagrams in a row of the tables and their 300 answers, from the
  seventh second of the connection on.
- **The mark**: one `match` rule with `scrub (set-tos ...)`, which is what OPNsense's normalization rule and
  a class of os-trafficpriority become in pf: none, 0x00, or EF (0xb8). The sender's own TOS byte is 0x00 or
  EF.
- **Who forwards it**: the host, with the connection in **Never offloaded** - it then hands every packet to
  its coprocessor to encrypt, about 150 in three seconds (`ipsec.tx_encrypt`, and `ipsec.tx_taken` on the
  XGS 136) - or whoever the driver leaves it to. In hardware that count stands still.

## Before: v0.2.0-alpha.6

octep.ko `dd0ec7d4` and npuep.ko `d6509d50`, as the release has them. Both appliances gave the same, for
a sender's TOS byte of 0x00 and of EF alike:

| the rule's mark | the connection | carried by | the packets and their answers, as they arrived | the tunnel's own header |
|---|---|---|---|---|
| none | kept with the host | the host | as their sender marked them | 0x00 |
| none | asked for hardware | hardware | as their sender marked them | 0x00 |
| 0x00 | asked for hardware | **the host** | 0x00, a sender's EF written over | 0x00 |
| EF (0xb8) | asked for hardware | **the host** | 0xb8 | **0x00** |

![The XGS 3300 with v0.2.0-alpha.6: a marked connection stays with the host, and the tunnel's header is 0x00 in every row](../images/measurements/flow-dscp-tunnel-2026-12-30/01-3300-before.png)

![The XGS 136 with v0.2.0-alpha.6: the same twelve rows](../images/measurements/flow-dscp-tunnel-2026-12-30/03-136-before.png)

## Now

octep.ko `b773a070` and npuep.ko `59ee0ed5`, the same twelve rows on each:

| the rule's mark | the connection | carried by | the packets and their answers, as they arrived | the tunnel's own header |
|---|---|---|---|---|
| none | kept with the host | the host | as their sender marked them | **the packet's own TOS byte** |
| none | asked for hardware | hardware | as their sender marked them | 0x00 |
| 0x00 | asked for hardware | **hardware** | 0x00, a sender's EF written over | 0x00 |
| EF (0xb8) | asked for hardware | the host: the driver leaves it there | 0xb8 | **0xb8** |

![The XGS 3300 now: a mark of 0 goes into hardware, and the header around a packet of the host's has its DSCP](../images/measurements/flow-dscp-tunnel-2026-12-30/02-3300-after.png)

![The XGS 136 now: the same](../images/measurements/flow-dscp-tunnel-2026-12-30/04-136-after.png)

Where a row of the XGS 136 shows two TTLs or two header values, one frame of its twenty is another packet's: its
answer to the gateway monitor of the XGS 3300, which asks once a second through the same tunnel. The answer has 0x00
and a TTL of 64. The monitor's questions are also why the host took about three packets more than it gave.

## The tunnel's own header

What stands in it depends on who writes it:

| written by | DSCP | TTL | id |
|---|---|---|---|
| the driver, around a packet the host hands over: up to v0.2.0-alpha.6 | 0 | 64 | the same in every frame |
| **the driver, now** | **the packet's** | 64 | **one of its own in every frame** |
| the fast path, for a connection in hardware | 0 | 63 | the same in every frame |
| the host, where it encrypts by its own code | the packet's | 64 | one of its own in every frame |

The 0 around the host's packets was the drivers' own. A build made for this wrote a TOS byte, a TTL and an id
of its choosing there, and all three arrived as written, on both appliances: the coprocessor encrypts such a
packet and leaves the header before it alone. For a connection in hardware it takes the header from the tunnel's
security association instead. The same build asked there for the packet's DSCP to be copied; nothing changed, on
either appliance.

It is the same for a tunnel over IPv6 and for one behind UDP (NAT-T): the header around a packet the host hands over
had 0x00 before, and has the packet's DSCP now, on both. An IPv6 packet inside the tunnel was measured with the new
drivers alone: the tunnel's header has its DSCP too, on both.

![Encrypted by the host's own code, by the coprocessor over IPv6, and by the coprocessor behind UDP, on both appliances](../images/measurements/flow-dscp-tunnel-2026-12-30/05-host-ipv6-natt.png)

## The switch's queue

Between the coprocessor and the front ports of an XGS 3300 stands a switch, and a class of os-trafficpriority can
have a queue of its own there, chosen by the DSCP of the frame. Of a tunnel's frame the switch reads the
tunnel's header. With EF given queue 7, and 1,001 packets sent one way through the tunnel, the switch counted as
EF:

| the rule's mark | carried by | before | now |
|---|---|---|---|
| none | the host | 1 | 3 |
| EF | the host | 3 | **1004** |
| EF | asked for hardware, and left with the host | 2 | **1002** |
| EF | hardware, with `dscp_pf` at 2 | | 2 |

The few that remain are not the connection's: seven came in ten seconds without it. What sent them is not known.

![The switch's own counter for EF, before and now](../images/measurements/flow-dscp-tunnel-2026-12-30/06-3300-switch-queue.png)

## What stays

- **A DSCP that the sender sets itself**, on a connection no rule marks, stays on its packets inside the tunnel
  and is not in the tunnel's header while the connection is in hardware. A rule that gives the connection that
  mark, or an entry in **Never offloaded**, keeps it with the host, which writes it into both.
- **A marked connection through a tunnel runs at the host's speed.** `dev.octep.0.dp.dscp_pf` on an XGS 3300,
  or `dev.npuep.0.flow.dscp_pf` on an XGS 136, set to 2 lets it go into hardware as well: its packets then carry
  the mark, and the tunnel's header has 0.
- **An IPv6 connection with a mark** stays with the host, through a tunnel or not: the fast path does not write an
  IPv6 traffic class ([measured in October](flow-dscp6-2026-10-24.md)).
- **The header's ECN bits and its DF bit** are 0, as FreeBSD's own encryption has them unless
  `net.inet.ipsec.ecn` or `net.inet.ipsec.dfbit` asks for something else. Those two settings are not followed
  while the coprocessor encrypts. On the XGS 136 neither is `net.inet.ipsec.random_id`: the id is the kernel's
  next one.
- **The way back**, from the tunnel to the computer behind the appliance, is decrypted for the host unless
  `ipsec.flows` is 2. With that on the XGS 3300, both ways were in hardware and both had pf's mark.

## What changed in the drivers

- `octep_dp.c`, `npuflow.c`: a connection that leaves encrypted is made in hardware with pf's mark in it when that
  mark is 0 or there is none, and left with the host when it is any other. Before, each one with a mark was left
  with the host.
- `octep_ipsec.c`, `npuipsec.c`: the header around a packet for the coprocessor to encrypt gets that packet's
  DSCP, from IPv4 or IPv6, and an id of its own.
- `tools/test-dscp-tunnel.py` holds both drivers to this at every change.

Thanks to [ahmedbebars](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1507), who asked for both headers to be
looked at: the tunnel's own is all that a switch or a provider can see of an encrypted packet.
