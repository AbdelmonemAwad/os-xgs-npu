<!-- reviewed: 2027-01-02 -->
# What the Intrusion Detection inspects no longer waits for the driver's clock, XGS 3300 and XGS 136, 2027-01-02

With the Intrusion Detection in IPS mode and XGS: Settings *Inspect, then hardware* on, the coprocessor hands each
packet of a connection that is being inspected to the host, and takes it back once Suricata has let it through
([how that was made](inspect-2026-10-23.md)). These packets come by a ring of their own. It belongs to a virtual
function of the coprocessor, and so does the interrupt that says that a packet is there. OPNsense has no driver of its
own for that function, and the host is never given its interrupt.

So the driver found these packets by its clock alone. Up to 1.0.0-beta.1 each of them waited for it, on its way there
and on its way back: one to two milliseconds on the XGS 2100 to 3300, up to one on the XGS 87 to 138
([1643](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1643)). Nothing was lost, and one upload alone ran at about
half the speed it has now.

![The same traffic inspected with the clock alone and with a look every 50 microseconds: one upload 188 and 646 Mbit/s in the middle on the XGS 3300, 278 and 565 on the XGS 136](../images/measurements/inspector-ring-2027-01-02/01-before-and-after.png)

| every packet inspected | XGS 3300, as before | XGS 3300, now | XGS 136, as before | XGS 136, now |
|---|---|---|---|---|
| One datagram of 1,000 bytes there and back, microseconds | 3,996 | 331 | 1,996 | 507 |
| One upload, Mbit/s | 169 to 337, middle 188 | 576 to 717, middle 646 | 272 to 289, middle 278 | 484 to 574, middle 565 |
| One download, Mbit/s | 381 to 595, middle 448 | 501 to 669, middle 638 | 761 to 883, middle 846 | 889 to 927, middle 926 |
| Four uploads at once, Mbit/s | 342 to 370, middle 353 | 854 to 879, middle 870 | 438 to 606, middle 495 | 552 to 566, middle 561 |
| Four downloads at once, Mbit/s | 736 to 854, middle 807 | 898 to 903, middle 898 | 926 to 927, middle 927 | 691 to 927, middle 925 |
| 500,000 bytes fetched by a new connection, ms | 19.4 | 6.8 | 13.9 | 7.5 |
| 20,000 bytes fetched by a new connection, ms | 1.9 | 1.9 | 1.9 | 1.9 |

20,000 bytes are over before the coprocessor takes the connection. Until it does, the packets go by the host, and wait
for no ring.

## How it was measured

- **The appliances**: an XGS 3300 (vendor version 22) and an XGS 136 (vendor version 21), OPNsense 26.7.11, Suricata
  8.0.9 in IPS mode on the port the traffic comes in by. *Inspect, then hardware* on, as it is in a new install.
- **The traffic**: from a computer behind the appliance to the other appliance. Each packet of it was inspected, to its
  connection's end, as it is on a port that is chosen in the Intrusion Detection. It is test traffic in the lab.
- **The two columns are one driver, run in turn**: with the look described below and with it switched off
  (`dp.ips_look_us` and `ips.look_us` at 0), which leaves the ring to the clock as 1.0.0-beta.1 does. Five runs of each
  for the upload, the datagrams and the fetches, three for the rest.
- **The time there and back** is of one datagram of 1,000 bytes at a time, for two seconds: the next is sent when the
  answer is there.
- **A fetch** is a new connection that asks for so many bytes, forty of 20,000 bytes and twenty of 500,000 one after
  another.

## How it was found

On the XGS 3300 one upload in IPS mode ran at 228 to 470 Mbit/s with 1.0.0-beta.1, from one run to the next. The speed
of a single transfer depends on many things. The time there and back of a single datagram depends on few, and it was
the same in every run:

| One datagram there and back, XGS 3300 | |
|---|---|
| inspected, the driver of 1.0.0-beta.1 | 3,996 µs |
| carried by the host alone | 541 µs |
| inspected, the ring visited at every tick of the clock | 1,996 µs |
| inspected, with the look at the ring every 50 µs | 331 µs |

The interrupt that the driver had asked for had not come once in 2,850,970 packets. What took them off the ring was a
look that the driver takes at every ring each millisecond, for an interrupt that was lost
([measured](lost-interrupt-2026-10-21.md)). That look leaves a packet where it is until it has seen it twice, because
another ring's interrupt may be on its way. For this ring none ever is.

On the day the inspection was made one transfer through the XGS 136 fell to 229 to 254 Mbit/s for as long as it was
inspected, and why was not known ([there](inspect-2026-10-23.md#then-made-on-the-xgs-136)). That is about the speed
this wait leaves.

## What the driver does now

- While such packets come, it looks at the head of the ring every 50 microseconds. It reads one word in the host's own
  memory, and goes to the ring only when a packet is there.
- When none has come for a hundredth of a second it looks every 250 microseconds, and after a second not at all. A
  connection that is made to be inspected begins it again, before its first packet comes.
- `dev.octep.0.dp.ips_look_us` on the XGS 2100 to 3300 and `dev.npuep.0.ips.look_us` on the XGS 87 to 138 are the
  distance between two looks. 0 leaves the ring to the clock, as before. Beside them `ips_looks`, `ips_look_found` and
  `ips_look_taken` count the looks, those that found a packet, and the packets.

## What it costs

- Nothing while nothing is inspected: then no look is made.
- One upload through the XGS 136, every packet of it inspected:

| | One upload | All four CPUs together |
|---|---|---|
| the clock alone, as before | 285 Mbit/s | 9 % busy |
| a look every 250 µs | 497 Mbit/s | 13 % |
| a look every 100 µs | 534 to 544 Mbit/s | 15 to 17 % |
| **a look every 50 µs, the setting** | 559, 559 and 585 Mbit/s | 17, 19 and 42 % |

- So a megabyte costs the processor as much as before, there are more of them in a second. The run with 42 % was the
  first one; the two after it were made in turn with a look every 100 µs.
- With one datagram at a time all four CPUs together were 2 % busy without the look and 3 to 6 % with it.
- On the XGS 3300 all eight CPUs together were 2 % busy with nothing inspected, and 10 to 22 % in five of six runs of
  one upload at 562 to 691 Mbit/s (39 % in the sixth). With a look every 100 µs it was 9 to 25 %: what else runs on
  the appliance weighs more than the looks. A datagram was there and back in 391 µs then, in 331 with 50 µs, and in
  338 with 25.

## With the other changes

Ten uploads with each driver on the XGS 3300, one after another right after the appliance started with it, every packet
inspected:

| | as it was | with the look |
|---|---|---|
| the driver of 1.0.0-beta.1 | 228 to 470 Mbit/s, middle 400 | 538 to 727 Mbit/s, middle 696 |
| the driver with everything that comes after it | 206 to 409 Mbit/s, middle 285 | 630 to 721 Mbit/s, middle 702 |

So the changes that come with it cost an inspected transfer nothing. Without the look a speed says little: it changes
from one start of the appliance to the next with the same driver. The runs in turn above, with the driver of
1.0.0-beta.1 and the look switched off, gave 169 to 337 Mbit/s.

**Half an hour under load**, on the XGS 3300 and on the XGS 136, with the look and the driver's other changes of
those days: no closing refused, and no front port that stopped receiving
([both](behind-a-bridge-2027-01-01.md#with-all-of-the-days-changes)).

## What was not measured

- An XGS 2100, 2300 and 3100, and an XGS 87 to 126 and 138: the same two drivers run on them. On the XGS 87 to 126 the
  function for the inspection has been made on none that this project has seen.
- Traffic from the Internet: the other end was 0.3 ms away. Over a line with 10 ms there and back a few milliseconds
  are a smaller part of it.
- Rules that drop: no rule of these runs did.
