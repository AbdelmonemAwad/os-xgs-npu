<!-- reviewed: 2027-01-02 -->
# The check of 1.0.0-beta.2, 2027-01-02

[1.0.0-beta.2](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v1.0.0-beta.2) came out on 2 January 2027 at
06:55, after half an hour of load on an XGS 136 and on an XGS 3300 with its new drivers, and an update over
1.0.0-beta.1 on both. This is the longer check that followed on the same day, with the same two appliances of the lab
and OPNsense 26.7.11: the XGS 136 (vendor version 21) and the second XGS 3300 (vendor version 22), against
1.0.0-beta.1. Times are UTC.

Both ran the release's own tree and its drivers, npuep.ko `f17de29f` and octep.ko `8a3b7f6b`, built on each appliance
as an update builds them.

**In short:** the same speed as 1.0.0-beta.1, 42,544,155 connections in two soaks of 30 minutes without one closing
refused wrongly, 118 attempts to end a connection in hardware by something other than its two ends without one that
did, and a coprocessor stopped on purpose taken up again in place on both, on the XGS 136 as long as it has had no
IPsec tunnel since its start. One fault was found: on an XGS 87 to 138 in IPS mode a few of the frames that the
Intrusion Detection has passed can be lost on their way back ([below](#lost-on-their-way-back)).

## The release as an owner meets it

Both appliances ran 1.0.0-beta.1 and took the tree by its own updater, from an archive, as it was not public yet.

| | XGS 136 | XGS 3300 |
|---|---|---|
| The update: the driver built on the appliance, the plugins brought up to date in the same run | done after 79 s, two plugins | done after 181 s, 15 plugins |
| The start into it | 8 stages of 8, 77.3 s; 76.5 and 77.3 s in the next two | 8 stages of 8, 141.7 s, 20 of them for two more readings of the coprocessor's console, as the first two were not whole; 125.7 s in the next one |
| `verify.sh` | 15 passed, 0 failed | 10 passed, 0 failed |
| Every XGS page with each of its tabs, in English and in Arabic | 37 pages, no failed request but that of one plugin which is not installed there | the same |

npuep and octep built with the kernel's own module flags and every warning an error: none. The three checks that
[RELEASING.md](../../RELEASING.md) asks for on an appliance passed: `test-unload-refusal.sh` on the XGS 136,
`test-detach-refusal.sh` and `test-stop-writes.sh` on the XGS 3300. In the last one the coprocessor wrote into the
host's memory until its rings were stopped, and not once in the second after.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/pages-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/pages-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/pages-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/pages-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/pages-light.svg" alt="37 pages with their tabs opened on both appliances in English and in Arabic; the only failed requests are those of a plugin that is not installed on that appliance" width="100%">
</picture>

### From the releases channel, once it was out

1.0.0-beta.2 was published at 06:55, and its signed kernel modules were there at 07:03. After the rest of this check
both appliances were started into 1.0.0-beta.1 again, their channel set to the releases, and were asked for it at
11:04 by the request that the button of **XGS: Updates** makes:

| | XGS 136 | XGS 3300 |
|---|---|---|
| The update, its driver taken ready built from the signed library, the plugins brought up to date in the same run | done after 95 s, three plugins | done after 201 s, 16 plugins |
| The installed module | npuep.ko `f17de29f`, the one measured here | octep.ko `8a3b7f6b`, the one measured here |
| The start into it | 8 stages of 8, 77.9&nbsp;s | 8 stages of 8, 160.9 s, 40 of them for three more readings of the coprocessor's console |
| `verify.sh` | 15 passed, 0 failed | 10 passed, 0 failed |

The longer start of the XGS 3300 is the first one alone. An XGS 2100 to 3300 reads the names of its ports from the
coprocessor over the console, where a part of the answer can be lost. 1.0.0-beta.1 kept an answer as it came; this
release keeps it only whole, so its first start asks for all of it again, until it is. From the second start on one
short question is enough: 125.7 s in the table above.

## Speed

1.0.0-beta.1 was started three times on 31 December and this release twice on 2 January, with the same cables and the
same test machine, whose adapters are USB: 2.5 Gbit/s to the XGS 136, 1 Gbit/s to the XGS 3300. A run is ten seconds.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/speed-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/speed-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/speed-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/speed-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/speed-light.svg" alt="Speed of 1.0.0-beta.2 against 1.0.0-beta.1 on both appliances: every median lies inside the spread of the runs" width="100%">
</picture>

The same runs as the tool of the lab prints them, median, lowest and highest:

![1.0.0-beta.1 and 1.0.0-beta.2 on the same two appliances: in all fourteen rows each median lies within the other release's own scatter](../images/measurements/release-check-2027-01-02/speeds.png)

New connections a second scatter most from start to start. Their mean is 15,811 on the XGS 136 against 16,130 of the
release before, and 22,279 on the XGS 3300 against 23,468. The same runs shared out between two heaps by chance lie as
far apart in 42 and in 40 of a hundred cases.

## Under load, with the Intrusion Detection on

The three loads of the soak for 90 seconds a run: 128 connections opened and closed as fast as they go, 200 kept open
with requests on them, 100 streams in each direction, and an echo 50 times a second beside them. The Intrusion
Detection ran in Netmap mode without rules, so what it costs here is the way through it.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/loads-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/loads-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/loads-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/loads-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/loads-light.svg" alt="Three loads at once on both appliances with the Intrusion Detection on: 1.0.0-beta.2 opens, answers and inspects as much as 1.0.0-beta.1 through the XGS 136, and more through the XGS 3300" width="100%">
</picture>

The XGS 3300 answers a sixth more requests and inspects as many more frames than with the release before, and its
processor is busier for it: what is inspected no longer waits for the driver's clock
([measured alone](inspector-ring-2027-01-02.md)). The XGS 136, whose processor is busy to 95 % in this test with both
releases, does the same as before.

![Three loads together with the Intrusion Detection on, four runs of each release on each appliance: connections opened, requests answered, the streams, an echo, the processor, the frames inspected and what the driver lost](../images/measurements/release-check-2027-01-02/loads.png)

netmap's queue in front of Suricata, which holds 1,024 frames, dropped 9,789 of 9,886,618 frames on the XGS 136 and
1,504 of 10,784,552 on the XGS 3300 in the first start, and 12,472 of 9,477,865 and 1,991 of 10,814,905 in the second:
0.10 and 0.13 %, 0.01 and 0.02 % ([how it is
counted](release-check-2026-12-29.md#under-load-with-the-intrusion-detection-on)).

### Lost on their way back

In the first of these two starts the driver of the XGS 136 lost 46 frames that Suricata had already passed; in the
second none, and none on the XGS 3300 in either. On the XGS 87 to 138 such a frame goes back to the coprocessor by a
queue that holds 255. The Intrusion Detection passes a whole batch at once, as many as netmap's ring holds, while the
coprocessor takes the first ones out, and a frame that finds the queue full is dropped. TCP sends it again; a call may
miss a packet. In the soak below it was 51 of 77,680,147 on the XGS 136, and with 1.0.0-beta.1 19 of 76,051,350.
It is [issue 1651](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1651).

## The soaks

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/half-hour-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/half-hour-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/half-hour-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/half-hour-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/half-hour-light.svg" alt="Half an hour under full load on the XGS 136 and on the XGS 3300: new connections a second, minute by minute, and the totals: 20,923,068 and 21,621,087 connections, no end of a connection refused wrongly, no front port stopped" width="100%">
</picture>

![Two soaks of 30 minutes, both passed: 20,923,068 connections through the XGS 136 and 21,621,087 through the XGS 3300, no closing refused wrongly and no front port that stopped](../images/measurements/release-check-2027-01-02/soaks.png)

New connections were inspected before they went into hardware for the first twenty minutes, and not for the last ten.
In those twenty the XGS 3300 opened 11,491 connections a second and moved 290 of them into hardware, against 8,068 and
161 with 1.0.0-beta.1: what is inspected no longer waits for the driver's clock ([measured
alone](inspector-ring-2027-01-02.md)). The XGS 136 did as before.

172,145,996 frames were sent to be inspected in the two soaks. The driver lost 51 on the XGS 136
([above](#lost-on-their-way-back)) and none on the XGS 3300. netmap's queue in front of Suricata dropped 29,633 on the
XGS 136, 0.04 %, and 438 on the XGS 3300; in the soaks of 1.0.0-beta.1 it was 20,014 and 534.

Two tries on the XGS 3300 before this one ended without any load. Each begins with a look at the path between the test
machines, and it gave 389 and 360 Mbit/s on the way back where the test asks for 420.

The host's watchdog was read for 25 minutes of the soak on the XGS 136: at most one second between two of its pats. An
appliance that gives none for 161 seconds is restarted by it. On the XGS 3300 it was not read this time.

## Ends of connections

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/ends-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/ends-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/ends-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/ends-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/ends-light.svg" alt="17,354 connections that the server ended in four rounds, thousands at one moment, every client told within 0.28 s; and 2,083,110 ends of connections under full load that the drivers judged, none of them refused" width="100%">
</picture>

How the drivers judge a FIN or a RST of a connection in hardware is on [the closing check's
page](closing-check-2026-10-24.md#judged-by-the-drivers-and-once-more-in-front-of-pf). Something other than the two
ends of such a connection tried to end it, over IPv4 and IPv6, with the Intrusion Detection on and off: 118
attempts, none of which ended one or closed a side of it, among them one of 300,000 resets on each appliance. Many
that end at once, as they should: 4,085 connections through the XGS 136 and 4,792 through the XGS 3300 reset by the
server in one moment, 4,276 and 4,201 closed by it, of 5,000 asked for each time. The test server did not take the
rest, 22 of them after they had been opened. Every client was told, the last one 0.28 seconds after the first, and no
end was refused.

A connection whose state is taken out of pf by hand is out of the hardware after 0.12 and 0.18 seconds on the XGS 3300
and after 0.96 and 0.97 on the XGS 136, alone and beside a flood of other packets.

## A WAN by PPPoE

The test machine ran a PPPoE server (mpd5). Each appliance dialled it over one of its front ports, with the settings
that OPNsense writes for such an interface, and the other appliance's connections went out through it, translated to
its address. The session stood after three seconds on the XGS 136 and after one on the XGS 3300, with an MTU of 1,492.

| | XGS 136 | XGS 3300 |
|---|---|---|
| Eight transfers of 150 MB, four at a time | all whole; 555 Mbit/s down, 845 up | all whole; 917 Mbit/s down, 931 up |
| 1,000 connections that the server closed | 1,000 ended as they should | 1,000 ended as they should |
| 200 that it reset | 200 | 200 |
| 50 to a port that nobody listens on | 50 | 50 |

The client knew of an end after 6.1 ms at the most. With 1.0.0-beta.1 it was 555 and 856 Mbit/s on the XGS 136, and 880
and 919 on the XGS 3300. The host forwards such connections, as in the releases before: the drivers leave what goes out
by PPPoE to it.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/pppoe-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/pppoe-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/pppoe-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/pppoe-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/pppoe-light.svg" alt="A WAN by PPPoE: 555 and 845 Mbit/s through the XGS 136, 917 and 931 through the XGS 3300; 2,500 connections closed, reset or refused as they should be" width="100%">
</picture>

## Faults on purpose

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/recovery-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/recovery-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2027-01-02/recovery-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2027-01-02/recovery-narrow-light.svg">
  <img src="../images/measurements/release-check-2027-01-02/recovery-light.svg" alt="A coprocessor stopped on purpose: the XGS 136 took it up again in 86 s and the XGS 3300 in 183 s, neither restarted; a client had no answer for 107 s and 141 s" width="100%">
</picture>

| | XGS 136 | XGS 3300 |
|---|---|---|
| The coprocessor stopped, with a client behind the appliance that asks five times a second | without an IPsec tunnel since its start: taken up in place after 86 s, no restart; the client 107 s without an answer. With a tunnel it restarts instead, as [limitations.md](../guide/limitations.md) says of it | taken up in place after 183 s, no restart; the client 141 s without an answer |

The other faults on purpose were tried for this release one by one, with its drivers, before it came out: [a driver that
does not work, on both](driver-kept-2027-01-01.md), [a coprocessor that stops while the disk is full, on the
XGS 136](full-disk-2027-01-01.md), [a machine that goes to another port of its bridge](behind-a-bridge-2027-01-01.md)
and [a port that its LAGG no longer sends by, on both](lag-member-out-2027-01-02.md).

## Not tried

- An XGS 87, 107, 116, 126, 138, 2100, 2300 or 3100: none runs in the lab. Vendor versions other than 21 on the XGS 136
  and 22 on the XGS 3300.
- A pair of appliances with CARP and pfsync, last measured in November
  ([carp-failover-2026-11-15.md](carp-failover-2026-11-15.md)).
- A recovery beside an Intrusion Detection that inspects the management port as well.
- Traffic of people: the lab's is made by programs.
