<!-- reviewed: 2026-12-31 -->
# The check of 1.0.0-beta.1 before its release, 2026-12-31

The tree that [1.0.0-beta.1](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v1.0.0-beta.1) is made of,
checked against 0.2.0-alpha.6 on the lab's two appliances with OPNsense 26.7.11: the XGS 136 (vendor version 21) and
the second XGS 3300 (vendor version 22). Times are UTC.

What the drivers do was measured in the night from 30 to 31 December and on the day after it, on the release's own
build, npuep.ko `3a98bb7b` and octep.ko `1749147f`, built on each appliance as an update builds them. Three of the
faults on purpose, the appliances stopped whole, a start without front ports and the PoE port, were tried on 30
December with two builds that had not the drivers' last changes; the scripts they rest on are the release's own. Each
of them says so.

**In short:** the same speed as 0.2.0-alpha.6, 38,572,883 connections in two soaks of 30 minutes without one closing
refused wrongly, 186 attempts to end a connection in hardware by something other than its two ends without one that
did, and a coprocessor stopped on purpose taken up again in place on both, on the XGS 136 as long as it has had no
IPsec tunnel since its start.

## The release as an owner meets it

Both appliances ran 0.2.0-alpha.6 and took the tree by its own updater, from an archive, as it was not public yet.

| | XGS 136 | XGS 3300 |
|---|---|---|
| The update: the driver built on the appliance, the plugins looked at | done after 71 s | done after 71 s |
| The start into it | 8 stages of 8, 76.8 s; 76.7 to 77.2 s in the seven starts after it | 8 stages of 8, 120.7 s; 120.0 to 121.1 s in the next five, 130.8 s in one, where the coprocessor's console was read a second time |
| `verify.sh` | 15 passed, 0 failed | 10 passed, 0 failed |
| Every XGS page with each of its tabs, in English and in Arabic | 37 pages, no failed request but that of one plugin which is not installed there | the same |

npuep and octep built with the kernel's own module flags and every warning an error: none. The three checks that
[RELEASING.md](../../RELEASING.md) asks for on an appliance passed: `test-unload-refusal.sh` on the XGS 136,
`test-detach-refusal.sh` and `test-stop-writes.sh` on the XGS 3300. In the last one the coprocessor wrote 40,713 words
into the host's memory in the second before its rings were stopped, and none in the second after.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/pages-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/pages-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/pages-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/pages-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/pages-light.svg" alt="37 pages with their tabs opened on both appliances in English and in Arabic; the only failed requests are those of a plugin that is not installed on that appliance" width="100%">
</picture>

### From 0.2.0-alpha.5

The XGS 136 had 0.2.0-alpha.5 from the releases channel, in a boot environment of its own. On the XGS 3300, which had
none left with it, that release's own tree was laid down and started first. On both, every file was as that release has
it. Each then took the tree with the updater of 0.2.0-alpha.5 itself, and was started into it:

| | XGS 136 | XGS 3300 |
|---|---|---|
| The update, with the driver built on the appliance | this release in place after 40 s; done after 210 s, its 21 plugins brought up to date in the same run | done after 69 s |
| The release's files behind it | 193, none changed, none missing | 185, none changed, none missing |
| The project's settings | the same 48 as before | the same 48 as before |
| The front ports after the start, and `verify.sh` | there; 15 passed, 0 failed | there; 10 passed, 0 failed |

### From the releases channel, once it was out

1.0.0-beta.1 was published at 13:18, and its signed kernel modules were there at 13:28. Both appliances ran
0.2.0-alpha.6, their channel set to the releases, and were asked for it at 13:28 by the request that the button of
**XGS: Updates** makes:

| | XGS 136 | XGS 3300 |
|---|---|---|
| The update, its driver taken ready built from the signed library, five plugins brought up to date in the same run | done after 84 s | done after 87 s |
| The installed module | npuep.ko `3a98bb7b`, the one measured here | octep.ko `1749147f`, the one measured here |
| The start into it | 8 stages of 8, 77.1 s | 8 stages of 8, 120.1 s |
| `verify.sh` | 15 passed, 0 failed | 10 passed, 0 failed |

Between the update and the restart the display of the XGS 3300 said `Old driver runs` and `0.2.0-alpha.6`; after it,
`Driver octep` and `1.0.0-beta.1`.

## Speed

0.2.0-alpha.6 was started three times on 29 and 30 December and this release three times on 31 December, with the same
cables and the same test machine, whose adapters are USB: 2.5 Gbit/s to the XGS 136, 1 Gbit/s to the XGS 3300. A run is
ten seconds. Median, lowest and highest:

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/speed-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/speed-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/speed-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/speed-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/speed-light.svg" alt="Speed of 1.0.0-beta.1 against 0.2.0-alpha.6 on both appliances: every median lies inside the spread of the runs" width="100%">
</picture>

The same runs as the tool of the lab prints them:

![0.2.0-alpha.6 and 1.0.0-beta.1 on the same two appliances: in all fourteen rows each median lies within the other release's own scatter](../images/measurements/release-check-2026-12-31/speeds.png)

New connections a second scatter most from start to start, so they were measured once more in turn on 31 December:
0.2.0-alpha.6, this release, this release once more, 0.2.0-alpha.6, with six runs of ten seconds behind each start. The
middle run, the lowest and the highest of the twelve of each:

| new connections a second, in hardware | 0.2.0-alpha.6 | 1.0.0-beta.1 | the host's processor |
|---|---|---|---|
| XGS 136 | 15,716 (14,363 to 16,425) | 15,874 (13,943 to 16,248) | 72 and 71 % busy, 71 and 72 % |
| XGS 3300 | 20,633 (15,312 to 23,582) | 19,444 (14,279 to 23,534) | 54 and 52 % busy, 53 and 51 % |

With the runs of the picture above there are 20 of 0.2.0-alpha.6 and 21 of this release on each appliance. Their means
lie 0.4 % apart on the XGS 136 and 1.4 % on the XGS 3300, in both cases the release before in front; the same runs
shared out between two heaps by chance differ by as much in about four of five cases.

## Under load, with the Intrusion Detection on

The three loads of the soak for 90 seconds a run: 128 connections opened and closed as fast as they go, 200 kept open
with requests on them, 100 streams in each direction, and an echo 50 times a second beside them. The Intrusion
Detection ran in Netmap mode without rules, so what it costs here is the way through it. Netmap's queue in front of
Suricata dropped 9,640 of 9,217,743 frames on the XGS 136 and 230 of 9,268,750 on the XGS 3300 in one start of this
release, and 7,560 of 9,773,662 and 21 of 9,246,758 in another; the drivers lost none.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/loads-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/loads-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/loads-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/loads-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/loads-light.svg" alt="Three loads at once on both appliances with the Intrusion Detection on: 1.0.0-beta.1 opens, answers and inspects as much as 0.2.0-alpha.6" width="100%">
</picture>

![New connections a second beside the other loads: 11,312 to 11,888 through the XGS 136 with 0.2.0-alpha.6 and 11,230 to 11,532 with 1.0.0-beta.1, 9,050 to 11,874 and 10,330 to 10,968 through the XGS 3300](../images/measurements/release-check-2026-12-31/loads.png)

## The soaks

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/half-hour-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/half-hour-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/half-hour-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/half-hour-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/half-hour-light.svg" alt="Half an hour under full load on the XGS 136 and on the XGS 3300: new connections a second, minute by minute, and the totals: 21,108,425 and 17,464,458 connections, no end of a connection refused wrongly, no front port stopped" width="100%">
</picture>

![Two soaks of 30 minutes, both passed: 21,108,425 connections through the XGS 136 and 17,464,458 through the XGS 3300, no closing refused wrongly and no front port that stopped](../images/measurements/release-check-2026-12-31/soaks.png)

New connections were inspected before they went into hardware for the first twenty minutes, and not for the last ten.
127,866,088 frames were sent to be inspected in the two soaks. The driver lost 19 on the XGS 136 and none on the XGS
3300. netmap's queue in front of Suricata, which holds 1,024 frames, dropped 20,014 on the XGS 136, 0.03 %, and 534 on
the XGS 3300; in the soaks of 0.2.0-alpha.6 it was 19,742 and none ([how it is
counted](release-check-2026-12-29.md#under-load-with-the-intrusion-detection-on)).

The host's watchdog was read for 25 minutes of the soak on the XGS 136 and for 25 of the one on the XGS 3300: at most
one second between two of its pats. An appliance that gives none for 161 seconds is restarted by it.

## Ends of connections

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/ends-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/ends-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/ends-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/ends-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/ends-light.svg" alt="17,285 connections that the server ended in four rounds, thousands at one moment, every client told within 0.31 s; and 1,739,477 ends of connections under full load that the drivers judged, none of them refused" width="100%">
</picture>

How the drivers judge a FIN or a RST of a connection in hardware is on [the closing check's
page](closing-check-2026-10-24.md#judged-by-the-drivers-and-once-more-in-front-of-pf). Something other than the two
ends of such a connection tried to end it, over IPv4 and IPv6, with the Intrusion Detection on and off: 186 attempts,
none of which ended one or closed a side of it, among them one of 300,000 resets on each appliance. Many that end at
once, as they should: 4,401 connections through the XGS 136 and 4,480 through the XGS 3300 reset by the server in one
moment, 4,214 and 4,190 closed by it, of 5,000 asked for each time; the test server did not take the rest. Every client
was told within 0.31 seconds, and no end refused.

## A WAN by PPPoE

The test machine ran a PPPoE server (mpd5). Each appliance dialled it over one of its front ports, with the settings
that OPNsense writes for such an interface, and the other appliance's connections went out through it, translated to
its address. The session stood after one second on each, with an MTU of 1,492.

| | XGS 136 | XGS 3300 |
|---|---|---|
| Eight transfers of 150 MB, four at a time | all whole; 555 Mbit/s down, 856 up | all whole; 880 Mbit/s down, 919 up |
| 1,000 connections that the server closed | 1,000 ended as they should | 1,000 ended as they should |
| 200 that it reset | 200 | 200 |
| 50 to a port that nobody listens on | 50 | 50 |

The client knew of an end after 5.4 ms at the most. The host forwards such connections, as in the releases before: the
drivers leave what goes out by PPPoE to it.

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/pppoe-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/pppoe-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/pppoe-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/pppoe-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/pppoe-light.svg" alt="A WAN by PPPoE: 555 and 856 Mbit/s through the XGS 136, 880 and 919 through the XGS 3300; 2,500 connections closed, reset or refused as they should be" width="100%">
</picture>

## Faults on purpose

<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/recovery-dark.svg">
  <source media="(min-width: 641px) and (prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/recovery-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../images/measurements/release-check-2026-12-31/recovery-narrow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="../images/measurements/release-check-2026-12-31/recovery-narrow-light.svg">
  <img src="../images/measurements/release-check-2026-12-31/recovery-light.svg" alt="A coprocessor stopped on purpose: the XGS 136 took it up again in 87 s and the XGS 3300 in 172 s, neither restarted; a client had no answer for 110 s and 135 s" width="100%">
</picture>

| | XGS 136 | XGS 3300 |
|---|---|---|
| The coprocessor stopped, with a client behind the appliance that asks five times a second | without an IPsec tunnel since its start: taken up in place after 87 s, its front ports after 43 s, no restart; the client 110 s without an answer. With a tunnel: restarted 50 s after the stop, as [limitations.md](../guide/limitations.md) says of it | taken up in place after 172 s, no restart; the client 135 s without an answer |
| A start whose front ports do not come: the bring-up cut short (30 December) | not tried in this check: [ports-back-2026-12-30.md](ports-back-2026-12-30.md) | the recovery began by itself 437 s after the bring-up had ended and took 185 s: all 16 front ports, no restart. The appliance's five recoveries of the day before had been taken out of its count for this trial; with six in a day it restarts instead |
| A PoE port that its owner has switched off, and the coprocessor stopped (30 December) | the first command was refused, for the coprocessor's console was taken; the next one 20 s later switched the port off, and it read so until it was switched on again by hand | no PoE |
| The appliance stopped whole: its watchdog's pats held back for good (30 December) | its record written after 130 s, restarted by the watchdog, the new kernel after 191 s, one start | the same, the new kernel after 181 s |

The two stops wrote down what every processor was doing: 404 threads on the XGS 136 and 521 on the XGS 3300. The
Overview named the hardware watchdog as what had ended the run, and on each appliance one report waited for its owner
([what such a record holds](host-stop-2026-12-29.md)).

## Not tried

- An XGS 87, 107, 116, 126, 138, 2100, 2300 or 3100: none runs in the lab. Vendor versions other than 21 on the XGS 136
  and 22 on the XGS 3300.
- A pair of appliances with CARP and pfsync, last measured in November
  ([carp-failover-2026-11-15.md](carp-failover-2026-11-15.md)). An update from a release before 0.2.0-alpha.5.
- A recovery beside an Intrusion Detection that inspects the management port as well.
- A station that is carried from one port of a bridge to another: the trial moved the far end's link instead.
- Shown by tests alone: a recovery ended at its limit of fifteen minutes and a reload of the interfaces at 300 seconds,
  a coprocessor that refuses every port, an appliance on which no front port ever worked, a console with a password.
- Traffic of people: the lab's is made by programs.
