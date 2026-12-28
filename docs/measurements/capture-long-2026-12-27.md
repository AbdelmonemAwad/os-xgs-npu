<!-- reviewed: 2026-12-28 -->
# A packet capture and a datagram longer than its way out, measured, 2026-12-27

Issue [#1493](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1493): on the XGS 2100 to 3300 one long datagram could
stop every front port while a packet capture ran. **Measured on the XGS 3300 with v0.2.0-alpha.5: none of 200 datagrams
of 4,000 bytes came, the coprocessor's fast path stopped, and traffic was back after 6 minutes. With the change all 200
come and nothing stops, whether the capture runs before the connection or begins in its middle.** The connections that
can bring such a datagram stay with the host while the copies are asked for, and may go into hardware again after it.

## What has to come together

A capture on a front port has the driver ask the fast path for a copy of every frame it forwards. Without that a
connection in hardware cannot be seen. The setting **Copies for packet capture** asks for the same.

A datagram that is longer than the port it leaves by takes, and without the mark "do not fragment", is cut into fragments
by the fast path itself. When it has to copy those as well, its program on these models ends with a memory error.

## With the drivers of v0.2.0-alpha.5

A UDP connection in hardware, its source translated, from a port at MTU 9,000 to one at 1,500. 200 datagrams of 4,000
bytes came back to it:

| appliance | no capture | with a capture |
|---|---|---|
| XGS 3300 | 200 of 200 | 0 of 200; the fast path stopped at 14:05:09 UTC, traffic was back at 14:11:13 |
| XGS 136 | 200 of 200 | 200 of 200 |

Without a capture the fast path cuts such datagrams rightly on both. With the source translated, all of 200 of 1,000
bytes, 200 of 4,000 and 100 of 8,900 came from 9,000 to 1,500, and all of 200 of 1,472 from 1,500 to 1,400.

## With the change

![The XGS 3300 with the change: 200 of 200 datagrams come in every row with a capture or the setting on, by the host where the ports' MTUs differ or the connection goes through IPsec, and in hardware where both ports are at 1,500](../images/measurements/capture-long-2026-12-27/3300.png)

| the connection | from a port at MTU to | the capture | datagrams | came | carried by |
|---|---|---|---|---|---|
| source translated | 9,000 to 1,500 | none | 200 of 4,000 bytes | 200 | hardware |
| source translated | 9,000 to 1,500 | running before it | 200 of 4,000 bytes | 200 | the host |
| source translated | 9,000 to 1,500 | begun in its middle | 200 of 4,000 bytes | 200 | hardware, then the host |
| source translated | 9,000 to 1,500 | the setting on | 200 of 4,000 bytes | 200 | the host |
| source translated | 1,500 to 1,500 | running before it | 200 of 1,400 bytes | 200 | hardware |
| through IPsec | 9,000 to 9,000 | begun in its middle | 200 of 8,900 bytes | 200 | hardware, then the host |

The small questions that ran through each connection meanwhile were all answered, 98 to 177 of them a row. Where a capture
began in the middle of a connection, the longest wait for an answer was 0.06 seconds.

Run in the same way that evening, and not in the photograph:

- **A port set to MTU 9,000 while a capture ran**: the connection it now concerned left the hardware, and all 200 came.
- **With "Inspect, then hardware" on**: all 200 came, twice, and the capture held every fragment.
- **A connection dropped by its verdict in hardware**, and then a capture: it left the hardware, and all 200 came.
- **A capture on two ports at 1,500**: the connection stayed in hardware, and the capture saw its frames.

**Packets longer than the port they arrive at takes** are refused there, and the change counts on it: a connection between
two ports at 1,500 stays in hardware during a capture. From a neighbour whose own port is at 9,000, 200 of 200 packets of
1,500 bytes came through a port at 1,500, and none of those of 1,501, 1,502, 1,503, 1,504 and 1,508 bytes.

## Under load

On 2026-12-28 the same was done with connections opened and closed all the time, each by a port forward, and 100 streams
each way between Port3 and Port8.

| the ports | in hardware before | 4 s after a capture began on Port3 | while it ran | 12 s after its end | captured |
|---|---|---|---|---|---|
| Port8 at 9,000, Port3 at 1,500 | 399 | none, 416 handed to the host | none, 12,612 new ones kept with the host | 419 | 6,490,499 packets, none missed |
| both at 1,500 | 411 | 415 | 415 to 418 | 431 | 5,513,620 packets, none missed |

![The XGS 3300 under load: with Port8 at 9,000 bytes no connection is in hardware while a capture runs and 419 are twelve seconds after it; with both ports at 1,500 all stay; a load of the rules leaves 406 slots resting, and none three seconds later](../images/measurements/capture-long-2026-12-27/3300-load.png)

Six more captures under that load, three with each pair of MTUs, went the same way. In one of them the capture itself
missed 32,854 of about 4.7 million packets.

## With the change turned off

`dev.octep.0.dp.copies_gate` 0 leaves such connections in hardware during a capture, as before. It is there for measuring
alone:

![The XGS 3300: with copies_gate 1 all 200 datagrams come by the host; with 0 none comes, no front port passes a frame 13 seconds later, the heartbeat is given up after 59 seconds, and the ports pass frames again after 339](../images/measurements/capture-long-2026-12-27/3300-off.png)

None of the 200 came, and 13 seconds later no front port passed a frame. The heartbeat was given up after 59 seconds, and
the recovery in place had the ports passing frames again after 339.

## What it settles, and what not

- Measured on one XGS 3300 with the vendor's version 22. The XGS 2100, 2300 and 3100 run the same driver and were not
  tried.
- While a capture runs, or the setting is on, connections between ports of different MTUs and those through an IPsec
  tunnel run at the host's speed.
- TCP packets longer than their way out and without the mark "do not fragment" are kept with the host in the same way.
  They were not tried.
- On the XGS 136 a capture asks for no copies by itself, so the row above says nothing of the setting there.
