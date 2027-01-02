<!-- reviewed: 2027-01-02 -->
# What it cannot do

*Moved here from the [README](../../README.md) on 2026-10-18, word for word, when the README was
made shorter. Struck claims stay struck, with what replaced them beside them; links were only
re-pointed to work from this folder.*

## ⚠️ What it cannot do

**On every model, not yet the coprocessor software of vendor versions 19.0 and 20.** The coprocessor
runs the software of the appliance's last vendor install, and the drivers know what vendor versions 21,
22 and 23 leave there; 21 and 22 are best, the most stable with this project. What a vendor 19.5 install
leaves is read by the drivers as vendor version 21 and handled as 21: build 19.5.3 on an owner's XGS 3300
([#1397](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1397)) and 19.5.4 on an owner's XGS 116
([#1237](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1237)). On an XGS 136, of the ARMADA family,
whose last vendor install was version 19.0 the driver attached and the datapath never came up
(`INIT_DONE failed (60)`, the network agent never appeared), so no front port came up; 19.0 has not been
tried on the OCTEON TX family. Vendor version 20's has run on owners' XGS 126 appliances with their ports
up, but its numbering has not been read here. Support for both versions is coming
([#1303](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1303)); until then such an appliance takes
vendor version 21 or 22 once before OPNsense
([which vendor version it ran last](step-by-step.md#which-vendor-version-it-ran-last)).

*Also ARMADA. The OCTEON TX limits are different and are listed on
[its own page](../families/octeon-tx.md). ~~There both directions now work and the panel ports are
interfaces, but nothing is optimised - every frame is copied, there is one queue per direction per
interface and no offload - and the whole bring-up is a sequence of sysctls that has to be repeated
after every reboot.~~ That was 2026-10-01. There the bring-up runs at boot, connections and IPsec
are offloaded to the coprocessor, and the host takes eight receive rings; what remains is that
every frame crossing the host is copied once each way.*

**The datapath attaches once per coprocessor boot.** The device waits for `HOST_MGMT_READY`
once, answers once, and then spends the rest of its life in its command loop. **A module reload on
its own cannot be answered** — three remedies were tried and measured not to help: closing the
datapath down with `PF_DISABLE`/`PF_CLOSE`, which the device accepts and which changes nothing;
retracting the stale handshake; and waiting thirty seconds instead of four.

What restores it is a coprocessor reboot, and the host can cause one itself. `06-npuctl` pulses the
reset line, and that pulse is a real reset rather than a release — so **a pulse followed by a
reload brings everything back with no power cycle.** Verified, twice in a row: fourteen
interfaces, the forwarding tables read back and confirmed, `nwa: 14 of 14 ports up`, and a front
port brought up with no address counted forty frames off the wire in twelve seconds. A cold power
cycle works too. A warm reboot runs the same hook, and it does as well: the XGS 136's update
reboots of 2026-11-16, 2026-11-30 and 2026-12-08 each came back with the module loaded, the same
five front ports with link, and `install/verify.sh` passing ([compat.json](../../compat.json)).

**Once the engine has taken an outbound IPsec association, the module stays loaded until the
appliance restarts** (since 2026-11-28, [issue 1230](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1230)). A reload had taken it away while
an association still named its copy of the kernel's ESP transform, and the host stopped with a general
protection fault. `reload.sh` says so and changes nothing ([measured](../measurements/unload-refusal-136-2026-11-28.md)), and the
coprocessor's recovery in place restarts the appliance instead of taking it up again.

This file used to say a power cycle was the only way. That was wrong, and both reasons looked like
hardware rather than like bugs: `reload.sh` parsed the PCI selector with an `awk` field separator
that left out the tab `pciconf` prints, so it waited its whole timeout and reported a dead
endpoint that had been answering all along; and the barmap parser read an entry the coprocessor
had not written yet as a real one — every field zero, and zero is the control facility's id — so a
half-published table failed attach outright. Both fixed.

**The facility table takes about fourteen seconds to appear after a reset, and is not published
atomically.** The cookie lands before the entries do, so validating the cookie and reading on gets
a partial table. The driver now waits for the facilities it actually needs. Measured at exactly
fourteen seconds on two consecutive cycles.

Loading the driver too soon after a reset pulse **hangs the host**: a PCIe read to an endpoint
still in reset neither returns nor times out, so there is no panic and no log — the machine simply
stops. Both the driver and `reload.sh` now ask **config space** first, which is the safe question:
a configuration read to a device that is not answering comes back as all-ones instead of being
left outstanding. Measured after the fix, the endpoint answers config space the instant the pulse
ends, so the guard costs nothing and only the facility table needs waiting for.

**The interfaces are assigned in OPNsense, and they have to be.** All fourteen carry traffic and
can be bridged; one of them is this appliance's WAN. The first boot from the disk assigns them by
the names on the chassis, WAN on Port1 and the rest one LAN bridge, unless a key is pressed during
its countdown ([step by step](step-by-step.md#8-the-first-boot-from-the-disk)). Until a front
port is assigned it is outside the firewall's own configuration and pf has no rules for it, so an
unassigned port that looks up and carries nothing is usually that and not the driver.

**A bridged front port needs promiscuous mode, and gets it by itself.** The port's hardware filter
admits unicast only for the address it owns, and a bridge member receives replies addressed to the
**bridge** — so without it the port forwards broadcast and nothing else, which looks like a working
port right up to the point where something tries to talk through it. The driver follows
`IFF_PROMISC`: on when `if_bridge` adds the port, off when it leaves, nothing to configure.

**The device's own packet counters are unavailable.** `GET_STATISTICS` is answered, at full
length, with zeros: Marvell's header labels that member `CC_PF_PP2_STATISTICS`, the physical
packet processor's counters, and a function with no physical port has none. `GET_GP_STATS`, which
is the GIU port's own, is not implemented by this firmware at all. The driver reports its own
counts and says so plainly, because an instrument that prints a zero reading like a measurement is
worse than one that admits it cannot see.

**On some starts of an XGS 116 the coprocessor's own readings are missing**: its temperature, and those of the modules
on XGS: Transceivers. The line to the coprocessor then has another address than on other starts, and up to
v1.0.0-beta.1 it is looked for at one address only. The front ports carry traffic all the same, and another restart can
bring the readings back. *Since 1.0.0-beta.2* it is looked for at both; no XGS 116 has confirmed that yet
([#1178](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1178)).

**On the XGS 136, part of a stream whose data comes from the far side still crosses the host.** The
fast path hands a connection back at the twelfth packet in a row with the same acknowledgement, end and
window - the first, the ten repeats its limit lets pass, then the one after - its rule for a
retransmission, and one nothing turns off. Each time a connection is made or
revived in hardware, its frames there overtake the ones still in the host's path; the receiver answers
with duplicate acknowledgements, and the rule fires again. Since 0.1.0-alpha.6 npuep revives a
connection every time it is handed back (#726): in heavy downloads the host carried most of the stream
in 3 runs of 16 instead of 8, its frames fell from 931,000 to 447,000 on average and its CPU from 14.9 %
to 9.5 %. What remains: in the heavy runs a connection is still revived 20 to 27 times, and of the
frames that reach the host in the runs of 2026-10-27, 69 % arrive before it runs in hardware and 31 %
after a hand-back; measured again on 2026-11-13, about 95 % of them arrive within 250 ms of a make or a
revive, and turning the sequence check off changed nothing. In practice, part of some downloads that
lose segments passes through the host, about 10 % of the CPU in those heavy runs, and there is
nothing to set
([#717](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/717)).

**On the XGS 2100 to 3300 some connections leave the hardware while a packet capture runs.** The fast path
sends the capture a copy of every frame it forwards. When it has to split one of those into fragments its
program ends, and no front port passes a frame until the coprocessor has restarted: 6 minutes, measured on
an XGS 3300. So while a capture runs on a front port, or **Copies for packet capture** in XGS: Settings is
on, a connection from a port of a larger MTU to a port of a smaller one, and any through an IPsec tunnel,
is carried by the host, at the host's speed. One of them that a block list or a fingerprint has cut in
hardware comes back as well, and pf drops its packets. After the capture they go into hardware again, each
once the host has seen packets of both its directions. Up to v0.2.0-alpha.5 they stayed in hardware and
could stop the ports ([#1493](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1493)); what to do there
is in [installing.md](installing.md#in-the-web-interface). Through an XGS 136 the same datagrams came whole
with a capture running, and nothing is kept back there; with **Copies for packet capture** on it was not
tried.

**An IPsec tunnel's own header has a DSCP of 0 while its connection is in hardware.** The fast path writes 0
there whatever the packet inside carries. So a connection that a rule, or a class of os-trafficpriority,
gives a DSCP other than 0 stays with the host while it leaves through a tunnel, at the host's speed: the
host writes the mark into the packet and into the tunnel's header, and a provider, or a class's queue in the
switch, can go by it. A connection without a mark, or with a mark of 0, goes into hardware
([measured on both](../measurements/flow-dscp-tunnel-2026-12-30.md)). That holds for one whose sender set a
DSCP itself, too: its packets keep it inside the tunnel, and the tunnel's header does not show it. Where a
network between the two ends has to see that one as well, give the connection its mark by a rule, or name it
in **Never offloaded**. Up to v0.2.0-alpha.6 no connection with a mark went into hardware through a tunnel,
and the tunnel's header had a DSCP of 0 whenever the coprocessor encrypted.

**A VLAN made on a LAGG or on a bridge, and a bridge of VLANs, stay with the host.** They work at the host's speed. The
coprocessor writes the tag of a VLAN whose parent is a front port itself, and that one goes into hardware
([measured](../measurements/behind-a-bridge-2027-01-01.md#a-vlan-on-a-lagg-or-on-a-bridge-and-a-bridge-of-vlans)). **On
the XGS 87 to 138 with v1.0.0-beta.1 such a connection went into hardware without its tag and stopped**
([#1630](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1630)): there,
[switch the VLANs' connections in hardware off](../manual/xgs-ports.md#questions) until it has 1.0.0-beta.2.

**A machine that goes to another port of its bridge**, as a telephone does between two access points, keeps its
connections: what it is sent stands still for a second or two and goes on by the new port. **With v1.0.0-beta.1 nothing
more arrived on a connection in hardware until the machine was back at its first port.** On the XGS 87 to 138 that was
what the machine only receives; a call, in which it sends as well, went on ([#1629](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1629),
[measured](../measurements/behind-a-bridge-2027-01-01.md#a-machine-that-goes-to-another-port-of-the-bridge)). On the
XGS 2100 to 3300 it was a call as well: the machine was heard, and nothing more of the other side arrived
([#1632](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1632),
[measured](../measurements/behind-a-bridge-2027-01-01.md#on-an-xgs-3300-with-100-beta1)). With that version,
[keep such devices out of hardware](../manual/xgs-ports.md#questions).

**A machine that two ports of a bridge hear at once stays with the host.** That is one with two cables into the same
bridge and no LAGG between them, such as a server whose network teaming asks nothing of the switch, or a loop. Each
time the other port hears it, its connections go back to the host, so that what it is sent goes where the bridge has
seen it last. Make the two ports a LAGG, and they are carried in hardware.

**A port that its LAGG no longer sends by gives its connections back to the host**, also while its link is up. That is
a port that the switch has taken out of its LACP bundle, and in failover the second port once the first is back. Its
connections stand still for a second or so in failover, and for six to ten with LACP's short time-out, which needs most
of that itself. Then they go on by the port that is left. **With v1.0.0-beta.1 they stayed in hardware, and the LAGG at
the other end dropped what came by that port** ([#1642](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1642),
[measured](../measurements/lag-member-out-2027-01-02.md)): with that version,
[take the port's link away first](../manual/xgs-ports.md#questions).

## Suricata sees how a connection starts, not all of it

*Both families. Added 2026-10-24.*

**A connection carried by the coprocessor no longer crosses the host, and Suricata - OPNsense's
Intrusion Detection - listens on the host.** The flow maker hands a connection to the coprocessor
after its first data, so what Suricata sees depends on how it runs:

- **In IPS mode, with XGS: Settings "Inspect, then hardware" on** (on in a new install since 2026-11-14): each new
  connection goes through Suricata first. It sees the first megabyte - its own default stream depth -
  and drops what its rules block, and then the hardware carries the rest. Measured on both
  appliances: a new TCP stream inspected, then forwarded in hardware at 3.82 to 3.85 Gbit/s on the
  XGS 3300 and 930 to 940 Mbit/s on the XGS 136, and a stream its rule blocked kept dropped
  ([the measurement](../measurements/inspect-2026-10-23.md)).
  *Added 2026-12-26:* Suricata takes no frame longer than 1,500 bytes this way. So a connection on which
  a longer one comes stays with the host while the Intrusion Detection runs, at the host's speed, and is
  inspected only where the Intrusion Detection listens on one of its own ports. That takes two ports
  whose MTU is above 1,500, or a longer UDP datagram toward any port; every other connection is inspected
  and then carried in hardware, between two such ports too. When the first longer frame comes after the
  connection went to the hardware, that frame is lost and the connection goes back to the host at once:
  TCP sends it again, a pause of about a quarter of a second, once. **Up to v0.2.0-alpha.5 these
  connections stopped instead, and so did every one from a VLAN**
  ([#1468](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1468),
  [#1469](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1469)): there, with the Intrusion
  Detection in IPS mode, turn "Inspect, then hardware" off, or keep VLANs and longer frames off the
  front ports ([measured](../measurements/inspect-2026-10-23.md#longer-frames-and-vlans)).
  While Suricata is not reading - at a boot until it has started, and at a restart of it - and "Drop
  when the inspection stops" is on, the connections being inspected wait for it, and those that begin
  meanwhile are carried by the host, uninspected as OPNsense's own are then, until it reads again. Up
  to v0.2.0-alpha.5 those ran in hardware uninspected for as long as they lasted
  ([#1470](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1470),
  [measured](../measurements/inspect-2026-10-23.md#while-nothing-reads-oxips0)).
  On the XGS 2100 to 3300 the connections that leave the hardware for a packet capture, above, are
  inspected meanwhile only where the Intrusion Detection listens on one of their own ports.
  *Added 2027-01-02:* up to 1.0.0-beta.1, OPNsense's interface statistics count what Suricata looks at this way for
  Port1, as packets without bytes, and not for the port they came in by. That port's bytes, and the traffic graphs,
  are right while the traffic has answers; a stream that goes one way only, and is inspected to its end, is missing
  there. No traffic is lost, and each connection's own counts are right
  ([#1638](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1638),
  [measured](../measurements/xgs136-counts-2026-10-19.md#2027-01-02-counted-where-it-came-in)). *Since 1.0.0-beta.2*
  each packet is counted at the port it came in by.
  *Added 2027-01-02:* up to 1.0.0-beta.1 each packet that Suricata looks at this way waited for the driver's clock, in
  each direction, 1 to 2 ms on the XGS 2100 to 3300 and up to 1 ms on the XGS 87 to 138. One upload alone ran at about
  half its speed for as long as it was inspected. *Since 1.0.0-beta.2* the driver looks for these packets every 50
  microseconds while they come: one upload 646 Mbit/s on the XGS 3300 and 565 on the XGS 136, where the same
  driver without that look gave 188 and 278 ([#1643](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1643),
  [measured](../measurements/inspector-ring-2027-01-02.md)).
  *Added 2027-01-02:* under a load of many new connections a few of the packets that Suricata looks at this way are
  lost before it reads them. netmap's queue in front of it holds 1,024 and drops what comes while it is full: about 1
  in 900 on the XGS 136 and 1 in 6,000 on the XGS 3300, with 128 clients that open connections as fast as they can,
  200 connections with requests and 100 streams each way
  ([measured](../measurements/release-check-2027-01-02.md#under-load-with-the-intrusion-detection-on)). TCP sends
  them again; UDP does not. On the XGS 87 to 138 a few more could be lost on the way back from Suricata, up to
  1.0.0-beta.2, where the coprocessor's queue was full: 46 in one of two such starts
  ([#1651](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1651)). *After 1.0.0-beta.2* up to
  1,024 of them wait for room.
  *After 1.0.0-beta.2* the queue in front of Suricata is as long as there is room for: 4,096 packets with up to four
  inspected ports, 2,048 with up to nine. Under the same load none of 108,863,398 packets was lost on an XGS 136 and
  none of 24,866,753 on an XGS 3300 ([#1672](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1672),
  [measured](../measurements/inspect-queue-2027-01-02.md)). With ten ports or more, or with a value of your own for
  `dev.netmap.generic_ringsize` in System: Settings: Tunables, it stays as it was. Where the processor is slower than
  the traffic all the time, a queue of any length fills.
- **In IDS mode**, which only listens, **or in IPS mode with that setting off**: Suricata sees only
  how a connection starts. Nothing after the hand-over reaches it, and an alert that would come
  later does not come. ~~No page says so yet.~~ Since 2026-10-24 XGS: Overview and XGS: Settings say
  so while it is the case - measured on both appliances: of a 10-second stream, Suricata captured 63
  packets on the XGS 3300 and 92,123 - the first second - on the XGS 136, against 2,148,522 and
  1,613,702 with the flow maker off ([the measurement](../measurements/ids-note-2026-10-24.md)).
- **In Divert mode** (*Divert (IPS)*, in OPNsense 26.7): Suricata is given the connections that a firewall
  rule with *Divert-to* hands it, and no others. **Up to 1.0.0-beta.1 such a connection goes into hardware like
  any other**, and Suricata sees its first seconds alone: words that a rule of its own drops, sent after 20
  seconds, arrived ([#1633](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1633),
  [measured](../measurements/divert-to-2027-01-01.md)). *Since 1.0.0-beta.2* it stays with the host from its first
  frame to its last, both ways, IPv4 and IPv6, so Suricata sees the whole of it and can drop at any moment; every
  other connection goes into hardware as always. It runs at the host's speed: for one connection, 536 Mbit/s up and
  853 down on the XGS 136, 644 to 740 up and 521 to 532 down on the XGS 3300. With 1.0.0-beta.1, give the rule a tag
  (*Set local tag*) and name it on XGS: Settings under **Never offloaded: a rule's tag**.

For Suricata to see every frame of every connection, turn XGS: Settings "Accelerate connections
automatically" off: the host then carries everything, at the host's speed.

*XGS 136, added 2026-11-11.* Where every frame goes through Suricata in IPS mode, it reads the four netmap
rings of an XGS 136 port only when npuep gives each frame its receive queue as the flow id:
`dev.npuep.0.giu.rx_flowid` at 1 and `dev.netmap.generic_rings` at 4 in System: Settings: Tunables, then
Intrusion Detection restarted. Eight UDP flows through IPS went from 232 and 265 to 283 and 334 Mbit/s, with
the CPUs then the limit; one flow gains nothing ([the measurement](../measurements/flowid-136-2026-11-11.md)).

*XGS 136, added 2026-11-12.* netmap's emulated adapter, the one Suricata gets on these ports, refuses a port
whose MTU is above its 2,048-byte buffers, so a port inspected in IPS mode stays at MTU 2,048 or less.
`hw.npuep.netmap=1` at the loader gives each front port an adapter of its own, four rings each way on the
XGS 136; with `dev.netmap.buf_size` at 9216 as well, a port at MTU 9000 runs through Suricata with its
frames whole. Its four rings carry what the emulated adapter carries with the flow id above
([the measurement](../measurements/native-netmap-136-2026-11-11.md)). Suricata stays on the rings it
opened, and reads none of those a driver loaded again makes: the coprocessor's recovery in place and
`contrib/npuep/reload.sh` restart the Intrusion Detection themselves, and end it before the ports go where
it inspects nothing else. After a driver loaded again by hand, restart it.

## Suricata in IPS mode on a bridge can stop OPNsense 26.7's kernel

*Any appliance: the panic is in OPNsense's own code, and its backtrace names none of this project's drivers.
Added 2026-12-23.*

**With Suricata - OPNsense's Intrusion Detection - in IPS mode on a bridge interface, OPNsense 26.7's
kernel can panic.** The panic is a page fault in `bridge_input`, reached from netmap's send-up to the
host stack (`netmap_txsync_to_host`, `netmap_send_up`, `ether_input`) in a Suricata worker thread. It is
reported upstream as [opnsense/src#305](https://github.com/opnsense/src/issues/305). An owner's XGS 126
sent it by itself on 2026-10-27 ([#861](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/861)), and
an XGS 126's owner made it happen again with Suricata bound to a bridge
([#736](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/736#issuecomment-6455370948)). On the
lab's XGS 136 the same day, Suricata in IPS mode with netmap on a front port and on the WAN, neither of
them a bridge, was restarted three times without a panic
([the run](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/736#issuecomment-6443386827)).

Until OPNsense fixes it, run Suricata on the bridge in IDS mode (PCAP), or run IPS on an interface that
is not a bridge.
