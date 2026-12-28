<!-- reviewed: 2026-12-28 -->
# A port forward in hardware, measured, 2026-12-27

Issue [#1489](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1489): a connection whose destination is translated,
as a port forward's, was never in hardware. It worked, and the host carried every frame of it. **Measured on the XGS
3300 and the XGS 136 with the change: port forwards run in hardware in both directions and come whole, to the same port
and to another one, from a port at MTU 9,000 to one at 1,500 too, inspected first or not.** A connection translated at
both ends stays with the host, and is counted.

## Why it stayed with the host

pf keeps two keys for a state: the addresses on the wire, and those behind the translation. Both drivers took the second
key of a state opened from outside as turned round. pf turns it round only where the address family changes. For a port
forward they then looked for a frame that no one sends, and left the connection with the host.

What the coprocessor is told had the two destinations the other way round as well. For a source translation both are the
same address, so nothing showed it. The two are mended together: with the first alone a port forward would have gone into
hardware and lost its frames.

## Measured on the XGS 3300

The PC opened a TCP connection to an address of the appliance's own, and the appliance sent it on to a machine inside.
80 small exchanges put the connection into hardware, then 2,000,000 bytes went one way, three times. "Carried by" was read
from the driver's table while the connection was open.

| translated | direction | from a port at MTU to | inspected first | bytes | carried by |
|---|---|---|---|---|---|
| the destination | download | 1,500 to 1,500 | no | 3 of 3 whole, 0.02 s at most | hardware |
| the destination | upload | 1,500 to 1,500 | no | 3 of 3 whole, 0.02 s | hardware |
| the destination, to another port | download | 1,500 to 1,500 | no | 3 of 3 whole, 0.02 s | hardware |
| the destination, to another port | upload | 1,500 to 1,500 | no | 3 of 3 whole, 0.10 s | hardware |
| the destination | download | 9,000 to 1,500 | no | 3 of 3 whole, 0.02 s | hardware |
| the destination | upload | 9,000 to 1,500 | no | 3 of 3 whole, 0.02 s | hardware |
| the destination | download | 1,500 to 1,500 | yes | 3 of 3 whole, 0.06 s | hardware |
| the destination | download | 9,000 to 1,500 | yes | 3 of 3 whole, 0.06 s | hardware |
| the source | download | 1,500 to 1,500 | no | 3 of 3 whole, 0.02 s | hardware |
| none | download | 1,500 to 1,500 | no | 3 of 3 whole, 0.02 s | hardware |
| both ends | download | 1,500 to 1,500 | no | 3 of 3 whole, 0.02 s | the host |

![The XGS 3300 with the change: ten kinds of connection with a port forward, a source translation or none come whole and in hardware, and the one translated at both ends comes whole by the host](../images/measurements/port-forward-2026-12-27/3300.png)

**Before the change.** The same rows on the same XGS 3300 with v0.2.0-alpha.5: every byte of a port forward came too, and
the host carried it, all eight kinds of it. Only the source translation and the connection with none went into hardware.

![The XGS 3300 with v0.2.0-alpha.5: every kind of port forward comes whole and is carried by the host, and only a source translation or none is in hardware](../images/measurements/port-forward-2026-12-27/3300-before.png)

Run in the same way with the change that evening, and not in the photograph:

- **A one-to-one translation opened from outside**: a download and an upload whole and in hardware, and 25 of 25 pings
  through it answered.
- **From a port at 1,500 to one at 1,400**: a download and an upload whole, in hardware.
- **A machine behind the LAN bridge**: whole and in hardware, down and up, inspected first or not, and with a gateway set
  in the rule.
- **A connection ended by a reset** instead of a close left nothing behind in the table.
- **UDP**: of 3,000 datagrams of 4,000 bytes cut on their way from 9,000 to 1,500, all came. With the inspection 2,998
  did: the first two are lost, and so they are without a translation.
- **In the middle of a connection** of 60 transfers it was handed back to the host by hand, by its line in the table and by
  its inside address, put on the list of what is never offloaded, and captured. All 60 came each time. A cut of the
  connection and the end of its states in pf stopped it, as they should.

**A stranger's frame.** While such a connection ran, a machine on the outside network sent frames straight to the inside
address. pf dropped them, and none was put into hardware.

## Measured on the XGS 136

2026-12-28, vendor version 21. One end of each connection was a machine behind the LAN bridge, the other the XGS 3300.
80 small exchanges and 2,000,000 bytes three times, as above. "Address in LAN" is the ordinary port forward, opened from
outside to the machine behind the bridge.

![The XGS 136 with the change: twelve kinds of connection with a port forward, a source translation or none come whole and in hardware, from 9,000 to 1,500 and inspected first too, and the one translated at both ends comes whole by the host](../images/measurements/port-forward-2026-12-27/136.png)

Run in the same way that morning, and not in the photograph:

- **A one-to-one translation**: a download and an upload whole and in hardware, and 25 of 25 pings through it answered.
- **From a port at 1,500 to one at 1,400**, and one ended by a reset: whole, in hardware, and nothing left in the table.
- **A machine behind the LAN bridge**: an upload inspected first, and a download, an upload and one inspected first with a
  gateway set in the rule. All whole, all in hardware.
- **UDP**: of 3,000 datagrams of 4,000 bytes cut on their way from 9,000 to 1,500, all came. With the inspection 2,999
  did: the first is lost, and so it is without a translation.
- **In the middle of a connection** of 60 transfers: the offloading switched off and on, its line in the table and its
  inside address handed back by hand, put on the list of what is never offloaded, and captured. All 60 came each time. A
  cut of the connection and the end of its states in pf stopped it, as they should.
- **A stranger's frames** to the inside address: dropped by pf, and none was put into hardware.

The first rows of that morning found the port forwards into the LAN with the host. This XGS 136 had a rule of its own
that translates the source of everything on its way into the LAN, and so they were translated at both ends.

## Half an hour under load

On both appliances everything went through a port forward: 128 clients opened new connections without a pause, 200 kept
theirs and asked again and again, and 100 streams ran each way. The inspection was on for the first 20 minutes and off
for the last 10.

| | XGS 3300 | XGS 136 |
|---|---|---|
| connections opened | 22,808,888 | 16,558,846 |
| of them made in hardware | 188,519 | 225,665 |
| the coprocessor's table at its fullest | 444 | 32,366 of 1,195,441 |
| front ports that stood still | none | none |
| beats of the coprocessor that came late | none | none |
| the path before, one stream there and back | 497 and 484 Mbit/s | 805 and 632 Mbit/s |
| the path after | 507 and 517 Mbit/s | 773 and 553 Mbit/s |

The path's speeds are the limit of the measuring computer and its USB network adapter, not the appliances'.

## What it settles, and what not

- Measured on one XGS 3300 with the vendor's version 22 and one XGS 136 with version 21. The XGS 2100 to 3100 run the
  first's driver, the other XGS 87 to 138 the second's.
- A connection translated at both ends stays with the host by design. NAT reflection makes such ones where *Automatic
  source NAT for Reflection* is on. The driver counts them (`dev.octep.0.dp.flow_nat_both`, `dev.npuep.0.flow.nat_both`),
  and XGS: Overview names them among the reasons a connection stayed with the firewall.
- IPv6 has no translation in hardware.
