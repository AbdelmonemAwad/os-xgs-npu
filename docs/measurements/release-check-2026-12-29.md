<!-- reviewed: 2026-12-30 -->
# The check of 0.2.0-alpha.6 before its release, 2026-12-29

Main at `bf2b4ddc`, checked against 0.2.0-alpha.5 on the lab's two appliances with OPNsense 26.7.11: the XGS 136
(vendor version 21) and the second XGS 3300 (vendor version 22). Everything that
[0.2.0-alpha.6](https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/v0.2.0-alpha.6) installs is of that commit;
what was merged after it is pages and tests alone
([1541](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1541),
[1543](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1543)). Times are UTC.

**In short:** the same speed as 0.2.0-alpha.5, 39,141,934 connections in two soaks of 30 minutes without one closing
refused wrongly, no inspected frames lost on the XGS 3300 where 0.2.0-alpha.5 lost 26 to 31 a second, and every loss
of the coprocessor made on purpose taken up again without a restart of the appliance.

## The release as an owner meets it

Both appliances ran 0.2.0-alpha.5 and took the candidate by **XGS: Updates**, from the channel of main.

| | XGS 136 | XGS 3300 |
|---|---|---|
| The update: the driver built on the appliance, 21 plugins brought to their newest releases | done after 240 s | done after 230 s |
| The start into it | 8 stages of 8, 76.0 s | 8 stages of 8, 118.6 s |
| A second start | 8 of 8, 76.6 s | 8 of 8, 120.2 s |
| `verify.sh` | 15 passed, 0 failed | 10 passed, 0 failed |
| Every XGS page with each of its tabs, in English and in Arabic | 37 pages, no failed request | 37 pages, no failed request |

npuep and octep built with the kernel's own module flags and every warning an error: none. The three checks that
[RELEASING.md](../../RELEASING.md) asks for on an appliance passed: `test-unload-refusal.sh` on the XGS 136,
`test-detach-refusal.sh` and `test-stop-writes.sh` on the XGS 3300. In the last one the coprocessor wrote 40,713 words
into the host's memory in the second before its rings were stopped, and none in the second after.

### From the releases channel, once it was out

0.2.0-alpha.6 was published at 19:09. Both appliances were started into 0.2.0-alpha.5 again and asked for it by
**XGS: Updates**, their channel set to the releases. The first request, at 19:16, ended as *waiting* with nothing
installed: the kernel modules of a release are built and signed after it, and were there at 19:17. The one at 19:35 was
done after 235 s on both, with 21 plugins. The module each of them installed is the candidate's, byte for byte. Started
into it, `verify.sh` passed as above.

## Speed

Each release was started twice or more, in turns, with the same cables and the same test machine, whose adapters are
USB: 2.5 Gbit/s to the XGS 136, 1 Gbit/s to the XGS 3300. A run is ten seconds. Median, lowest and highest:

![0.2.0-alpha.5 and the candidate side by side on both appliances: in all fourteen rows each median lies within the other release's own scatter](../images/measurements/release-check-2026-12-29/speeds.png)

## Under load, with the Intrusion Detection on

The three loads of the soak for 90 seconds a run: 128 connections opened and closed as fast as they go, 200 kept open
with requests on them, 100 streams in each direction, and an echo 50 times a second beside them. The Intrusion
Detection ran in Netmap mode without rules, so what it costs here is the way through it. 0.2.0-alpha.5 was started
between the candidate's two starts.

![The XGS 3300 loses 30.6 and 26.4 inspected frames a second with 0.2.0-alpha.5 and none with the candidate, and its slowest echoes come after 17 to 34 ms instead of 154 and 160; the XGS 136 loses 36.3 and 44.3 a second with 0.2.0-alpha.5 and 0.0 to 1.2 with the candidate](../images/measurements/release-check-2026-12-29/loads.png)

The frames 0.2.0-alpha.5 loses are those of two connections that took each other's place in the table by which an
inspected frame is given back ([1482](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1482)).

**Corrected on 2026-12-30: that column counts what the drivers lose, and it is not all.** Suricata reads the inspected
frames from a queue of netmap's that holds 1,024. What arrives while the queue is full is dropped there, and only the
interface counts it: `netstat -id`, the column Idrop of `oxips0`. The same loads on 2026-12-30, with 0.2.0-alpha.6 and
92 to 94 % of the XGS 136's processors busy, lost about 8,400 of 9.7 million frames that way on it, 46 a second, and
about 26 of 9.3 million on the XGS 3300. TCP sends such a frame again; a UDP datagram is gone.

## The soaks

![Two soaks of 30 minutes, both passed: 21,594,565 connections through the XGS 136 and 17,547,369 through the XGS 3300, no closing refused wrongly and no front port that stopped](../images/measurements/release-check-2026-12-29/soaks.png)

New connections were inspected before they went into hardware for the first twenty minutes, and not for the last ten.
~~125,252,118 frames were inspected in those twenty minutes on the two, and 2 of them were lost.~~ 125,252,118 frames
were sent to be inspected in those twenty minutes on the two. The driver lost 2 of them on the XGS 136, and netmap's
queue in front of Suricata dropped 19,742 of that appliance's 74,332,096, 0.03 %. None was lost on the XGS 3300.

The path is checked before and after each soak by five minutes at line rate in both directions at once. After the one
on the XGS 3300 the way back read 374 Mbit/s, where the lab's own floor for that adapter is 420. The same build,
asked twice more two hours later, read 429 and 867: this reading, through a USB adapter filled in both directions, moves
from run to run, and did so with every build of these days. The speeds above, taken before and after that soak, did not.

## Faults on purpose

### The coprocessor stopped

With the Intrusion Detection on and a client behind the appliance that asks five times a second. The cases with the
coprocessor's programs stopped, or its Linux started again under a load, are those of
[768](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/768): before, each of them could freeze the host.

![Seven stops of the coprocessor, five on the XGS 3300 and two on the XGS 136: taken up in place each time, no appliance restarted; the front ports back after 141 to 213 seconds on the XGS 3300 and 103 and 104 on the XGS 136](../images/measurements/release-check-2026-12-29/losses.png)

With 0.2.0-alpha.5 the first case, tried the same day, took 182 seconds on the XGS 3300, with its ports back after 137.
In the case "the reload held" a program of the trial kept a lock that OPNsense's reload of its interfaces waits for
([984](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/984)). The reload was ended at its limit of 300 seconds, and
the recovery went on and wrote down which step it had waited in and which program held the lock. The ports and the
client were back long before that.

### A turn on the switch's bus left taken

The coprocessor's reader of its temperatures was ended by a signal until it left a turn on the switch's bus taken
([1534](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1534)), three rounds on each appliance. The project's look
found it each time and gave it back: every turn free after 51, 52 and 55 seconds on the XGS 136 and 56, 68 and 80 on
the XGS 3300, nothing restarted.

### What had stopped a connection, or the coprocessor

| | XGS 136 | XGS 3300 |
|---|---|---|
| Port forwards, whole and in hardware ([1489](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1489)) | 4 of 4 | 5 of 5 |
| Hardware offloading switched off for three seconds in a download ([1501](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1501)) | 4 of 4 went on, 0.4 s without a byte at most | 4 of 4 went on, 0.9 s at most |
| A packet capture beside datagrams of 4,000 bytes, which had stopped the coprocessor ([1493](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1493)) | | 400 of 400 whole, the coprocessor answering throughout |

![Hardware offloading switched off for three seconds in four downloads through the XGS 3300: each went on](../images/measurements/release-check-2026-12-29/gate3300.png)

![The same in four downloads through the XGS 136: each went on](../images/measurements/release-check-2026-12-29/gate136.png)

## Not tried

- An XGS 87, 107, 116, 126, 138, 2100, 2300 or 3100: none runs in the lab. Vendor versions other than 21 on the XGS 136
  and 22 on the XGS 3300.
- On the XGS 136: a cut inside an IPsec tunnel ([1509](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1509)) and
  the Captive Portal's clients after a recovery
  ([1510](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1510)). Both were tried on the XGS 3300.
- A recovery beside an Intrusion Detection that inspects the management port as well, and a recovery ended at its limit
  of fifteen minutes.
- Traffic of people: the lab's is made by programs.
