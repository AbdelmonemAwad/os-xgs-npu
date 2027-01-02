<!-- reviewed: 2027-01-02 -->
# What goes to a machine behind a bridge, a LAGG or a VLAN: by which port it leaves in hardware, XGS 136, 2027-01-01

A connection in hardware leaves by the port it was made with. For a machine behind a LAN bridge the route names the
bridge and no port, so the driver of the XGS 87 to 138 takes the port that the machine's own frames come in on
([why](../findings/the-bridge-cannot-be-asked.md)). Three things about that port were open, and each was measured here:

- the direction towards such a machine, for a connection that pf does not translate, was left with the host
  ([1505](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1505));
- a machine that goes to another port of its bridge in the middle of a connection was still sent its frames by the
  port it had left ([1629](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1629));
- for a VLAN made on a LAGG or on a bridge, and for a bridge of VLANs, the port was right and the tag was missing
  ([1630](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1630)).

The driver of the XGS 2100 to 3300 sent to the port that a machine had left as well
([1632](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1632)), and has
[the same mend now](#on-the-xgs-3300-with-the-change).

![The runs on the XGS 136, the driver of 1.0.0-beta.1 beside the driver of this change: a machine that goes to the other port of its bridge, five networks, five files](../images/measurements/behind-a-bridge-2027-01-01/01-xgs136-before-and-after.png)

## How it was measured

- **The appliance**: an XGS 136, vendor version 21, OPNsense 26.7.11; before with the driver of 1.0.0-beta.1, after
  with this change. Port7 and Port8 in one bridge with the address of the LAN, and Port11 a network of its own. No
  translation between the two.
- **The machine**: a jail on the lab's XGS 3300 with two network cards, one cable to Port7 and one to Port8, of which
  it uses one at a time. So it can go from one port to the other with the same MAC and the same address, as a telephone
  does between two access points.
- **The other end**: a computer on Port11.
- **The traffic**: iperf3, one connection, 1,500-byte frames; what arrived is read every tenth of a second, and half a
  second and more with nothing is called a pause. A call is one connection on which both ends send 200 bytes fifty times
  a second, and each end notes when nothing came. It is test traffic in the lab.

## To a machine behind the bridge, without a translation

One TCP connection from the computer on Port11 to the machine, 12 seconds, five times:

| | 1.0.0-beta.1 | now |
|---|---|---|
| carried by | the host | hardware |
| speed | 410 to 493 Mbit/s | 849 to 941 Mbit/s |
| the appliance's own processors | 16.9 to 61.2 % busy | 0.8 to 13.4 % busy |

Both directions of such a connection now leave by the port that the other end's frames come in on, as a translated
connection's already did.

## A machine that goes to another port of the bridge

### One that goes to and fro

The machine goes to the other port every six seconds, and is off the air for one second each time:

| What is sent to the machine | carried by | driver | the pause at each move | over all |
|---|---|---|---|---|
| a download, ten moves | hardware | 1.0.0-beta.1, three runs | 1.0 to 7.4 s, 9.4 to 15.9 s, 9.4 to 9.7 s | 349, 179, 262 Mbit/s |
| | hardware | now | 1.2 to 1.4 s | 561 Mbit/s |
| | the host alone | 1.0.0-beta.1 | 1.0 to 1.5 s | 363 Mbit/s |
| | the host alone | now | 1.1 to 1.4 s | 352 Mbit/s |
| a stream of 50 Mbit/s, four moves | hardware | 1.0.0-beta.1 | 6.9 to 7.0 s | 44 % lost |
| | hardware | now | 0.9 to 1.1 s | 14 % lost |
| | the host alone | 1.0.0-beta.1 | 0.9 to 1.0 s | 14 % lost |
| | the host alone | now | 0.9 to 1.1 s | 14 % lost |

With 1.0.0-beta.1 the coprocessor went on sending to the port that the machine had left. What was sent came again only
when the machine was back at its first port; the pauses of 9.4 s and more are those in which TCP asked too late and the
machine had gone once more.

### One that stays at its new port

The same machine goes to the other port once, a second off the air, and stays there. Nothing arrives for:

| What is sent to the machine | 1.0.0-beta.1, in hardware | now, in hardware | the host alone |
|---|---|---|---|
| a download | the 92 s that were left of the run | 1.7 s | 1.1 to 1.3 s |
| a stream of 50 Mbit/s | the 92 s that were left of the run | 1.1 s | 1.0 to 1.1 s |
| a call, twice | 1.0 s | 1.0 s | 1.0 s |

With 1.0.0-beta.1 nothing more came on a connection in hardware that the machine only receives on. The machine went on
sending a ping five times a second by its new port, so the firewall's bridge knew where it was, and the coprocessor did
not. TCP sends a lost part again ever more seldom, and each of these went to the old port as well. In a call the machine
sends on the connection itself, and the driver made it again from the port that this came by. A connection opened after
the move worked, at 940 Mbit/s.

**The way out with 1.0.0-beta.1**: the machine's network in **Never offloaded**, in XGS: Settings, and Apply. Set there
on the page, the pause was 1.4 s for the download and 1.0 s for the stream, and the download ran at 369 Mbit/s over all,
by the host.

**What the driver does now.** It keeps the machines that something in hardware is sent to, each with the port it is
behind: room for 4,096. Every untagged frame that comes to the host is looked up there by its sender. Where the machine
has come by another port of its bridge, its connections are taken out of hardware at once, and made again from the new
port. One that has just moved stays with the host for a second, so that a machine that two ports hear, or a loop, does
not send its connections to and fro.

**What does not count as a move**: another port of the same LAGG, a port that is in no bridge, a port of another bridge,
and a frame with a VLAN's tag.

### On an XGS 3300 with 1.0.0-beta.1

The other driver, and the same question: now the XGS 3300 is the appliance, with Port6 and Port8 in one bridge, and the
machine is a jail on the XGS 136. It goes to the other port once, a second off the air, and stays there. Nothing arrives
for:

| What is sent to the machine | in hardware | the host alone |
|---|---|---|
| a download, five times | 5.2 to 5.4 s four times, 21.1 s once | 1.3 s |
| a stream of 50 Mbit/s | the 62 s that were left of the run | 1.0 s |
| a call, three times | the 8, 8 and 16 s that were left: the other end heard the machine again after 1.0 s | 1.0 s |

Here the direction that the machine sends in was made again from the new port, and the one towards it stayed as it was,
so a call went on in one direction alone. A download came back when its connection had left the hardware.

![Runs on the XGS 3300 with the driver of 1.0.0-beta.1, in hardware, by the host and with the machine's network in Never offloaded, and the call on the XGS 136 with both drivers](../images/measurements/behind-a-bridge-2027-01-01/02-xgs3300-and-a-call.png)

**The way out is the same**, set on the page of the XGS 3300: the pause was 1.0 s for the call and for the stream and
1.3 s for the download, which ran at 660 Mbit/s over all, by the host.

### On the XGS 3300 with the change

The same machine and the same move on 2027-01-02, with the change in this driver:

| What is sent to the machine | 1.0.0-beta.1, in hardware | now, in hardware | the host alone |
|---|---|---|---|
| a download | 5.2 to 5.4 s four times, 21.1 s once | 1.3 s, three times | 1.3 s |
| a stream of 50 Mbit/s | the 62 s that were left of the run | 1.0 s, three times | 1.0 s |
| a call | the 8, 8 and 16 s that were left | 1.0 to 1.2 s, eleven times | 1.0 s |

![The same on the XGS 3300 with both drivers: how long nothing reaches the machine](../images/measurements/behind-a-bridge-2027-01-01/03-xgs3300-with-the-change.png)

The downloads ran at 621 to 648 Mbit/s over all, and by the host at 640. Two of the three paused once more, for 0.3 and
0.8 s, as the one by the host did, for 0.8 s. One of the eleven calls stopped once more as well, for 3.4 s: the cable
between the two appliances lost its link for that time, which the log of the XGS 136 has.

## A VLAN on a LAGG or on a bridge, and a bridge of VLANs

The machine downloads for seven seconds. Its network on the appliance is, in turn:

| The machine's network | 1.0.0-beta.1 | now |
|---|---|---|
| a VLAN on a front port | 858 Mbit/s, in hardware | 939 Mbit/s, in hardware |
| a LAGG of two front ports | 935 Mbit/s, in hardware | 940 Mbit/s, in hardware |
| a VLAN on that LAGG | nothing arrived | 364 Mbit/s, by the host |
| a VLAN on a bridge of two front ports | nothing arrived | 472 Mbit/s, by the host |
| a bridge of two VLANs | nothing arrived | 387 Mbit/s, by the host |

The machine in the VLAN on the LAGG asks a web server for files of five sizes, and waits ten seconds at most:

| The file | 1.0.0-beta.1 | now |
|---|---|---|
| 1 KB | whole | whole |
| 10 KB | whole | whole |
| 100 KB | stopped at 23 KB | whole |
| 1,000 KB | stopped at 49 KB | whole, after 0.02 s |
| 10,000 KB | stopped at 60 KB | whole, after 0.15 s |

With 1.0.0-beta.1 the driver took the right port, the one that the machine's own frames come in on, and wrote no tag:
what was sent to the machine left for a network that the machine is not in. Now a port stands in for a bridge or a LAGG
that it is a member of, and for nothing else. Such a connection stays with the appliance's own processors, and is
counted in XGS: Overview as **On a VLAN the coprocessor does not carry**.

**The way out with 1.0.0-beta.1**: a line in System: Settings: Tunables, `dev.npuep.0.flow.vlan_flows` with the value
`0`, and Apply. Set there on the page, it held after Apply and after a restart. The three networks carried 379 to 496
Mbit/s with it and the VLAN on the front port 358, by the host, and every file came whole, the largest after 0.22 s.
Taken out again, the value goes back to `1` with the next restart.

**The XGS 2100 to 3300 are not affected.** On an XGS 3300 with 1.0.0-beta.1 the same three networks carried 345 to 360
Mbit/s, by the host.

## Half an hour under load

The bench opens and closes connections without a pause, beside 100 streams each way, and reads the appliance every
minute, with this change on the XGS 136:

| | |
|---|---|
| time | 30 minutes |
| connections opened and closed | 24,698,313 |
| of them made in hardware | 823,229 |
| closings the driver refused | 0 of 1,604,608 judged |
| front ports that stopped receiving | 0 |
| connections in the table, at most | 1,105 of 1,195,441 |
| the coprocessor's free memory, before and after | 50 %, 50 % |

### With all of the day's changes

The same load on 2027-01-02 on both appliances, each with all of the driver's changes since 1.0.0-beta.1 in one build:
a connection whose device moves behind a bridge (this page), [Divert-to](divert-to-2027-01-01.md),
[the counts of each port](xgs136-counts-2026-10-19.md), [a port that its LAGG takes out](lag-member-out-2027-01-02.md),
[the look at the inspector's ring](inspector-ring-2027-01-02.md), and on the XGS 3300 one that was not in 1.0.0-beta.2
([#1508](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1508)). The Intrusion Detection ran in IPS mode, and each
new connection was inspected at its start. For the last ten minutes on the XGS 3300, and for four on the XGS 136, that
was switched off: in IPS mode the driver puts no connection into hardware uninspected, and the new ones stayed with the
host.

| | XGS 3300 | XGS 136 |
|---|---|---|
| time | 30 minutes | 30 minutes |
| connections opened and closed | 16,199,604 | 9,822,849 |
| of them made in hardware | 375,634 | 355,666 |
| closings the driver refused | 0 of 682,061 judged | 0 of 673,245 judged |
| front ports that stopped receiving | 0 | 0 |
| connections in the table, at most | 1,125 of 2,000,000 | 4,466 of 1,195,441 |
| the coprocessor's free memory, before and after | 5 %, 5 % | 50 %, 50 % |
