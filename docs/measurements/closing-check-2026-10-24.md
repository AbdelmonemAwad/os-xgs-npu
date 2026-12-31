<!-- reviewed: 2026-10-24 -->
# A blind reset into a connection in hardware, judged by pf again, measured, 2026-10-24

Issue [679](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/679), the part still open: a FIN or a
RST of a connection in hardware. The fast path hands every one to the host
(`TO_KN_TCP_FIN_SYN_RST`), and pf's state for a connection in hardware is sloppy - it no longer sees
the connection's segments, so it cannot judge their numbers - and a sloppy state takes a reset at its
word. **Measured on both appliances: a reset with its sequence number 64 MiB outside the window - what a
blind reset looks like - turned the connection's pf states to `TIME_WAIT`, and an idle connection was
dead a hundred seconds later**, its next line never arriving: a state in `TIME_WAIT` expires at
`tcp.closed`, 90 seconds after the connection's last frame, where an established one lasts a day.

Both drivers now hold such a frame, for a connection whose window the fast path checks, read the
connection's numbers from the fast path - `CONN_GET_FP_TCP_STATE`, which leaves it where it is, in
hardware or given back - give them to pf and clear the sloppy mark, as a take-back does
(`octep_pf_handback`, `npuep_pf_handback`), and hand the frame up: pf judges it as it judges any frame
of a connection it follows, and refuses a blind reset. Then the mark goes back on. (Since 2026-12-31 the drivers
judge it by those numbers themselves and pf's states stay as they are,
[below](#judged-by-the-drivers-and-once-more-in-front-of-pf).)
`dp.closing_check` and `flow.closing_check`, 1 by default; 0 hands the frame up at once, as before.

## A blind reset into an idle connection

One TCP connection, a line every second for 15 seconds - made in hardware - with a RST injected at
second 8 from the far end, as that end would send it but with the sequence 64 MiB ahead
(`images/deploy/tcp-inject.py`, by BPF, past its own pf); then 100 seconds idle; then one line more.
Read on the appliance in the middle: pf's states for the connection and its `state-mismatch` count; at
the far end, the lines that arrived.

- **XGS 136** (npuep.ko `fb3de827`): the bench PC through it to the second XGS 3300 behind its Port8
  (`images/deploy/lab-679-idle.sh`).
- **XGS 3300** (octep.ko `717c6808`): the PC on its F1 through it to the XGS 136, by VLAN 60 on its
  Port8 - the way to the XGS 136's own Port8 address is inside the lab's IPsec tunnel, whose
  connections are not checked by window (`images/deploy/lab-679-idle-3300.sh`). A VLAN connection in
  hardware, then (discovery 10).

| | the check | pf's states after the RST | `state-mismatch` | after 97 seconds idle | the line after the idle time |
|---|---|---|---|---|---|
| XGS 136 | 0, as before | `TIME_WAIT` | +0 | `TIME_WAIT`, expiring | **never arrived** |
| XGS 136 | 1 | `ESTABLISHED` | **+1**, the RST refused | `ESTABLISHED` | arrived |
| XGS 3300 | 0, as before | `TIME_WAIT` | +0 | **gone** | **never arrived** |
| XGS 3300 | 1 | `ESTABLISHED` | **+1**, the RST refused | `ESTABLISHED` | arrived |

![XGS 136, the check off: the blind RST taken, both states TIME_WAIT, the line after the idle time never arrives](../images/measurements/closing-check-2026-10-24/01-136-blind-reset-check-off.png)

![XGS 136, the check on: the RST refused, state-mismatch +1, the states ESTABLISHED through the idle time, the line arrives](../images/measurements/closing-check-2026-10-24/02-136-blind-reset-check-on.png)

![XGS 3300, the check off: the blind RST taken, the states gone after the idle time, the line never arrives](../images/measurements/closing-check-2026-10-24/04-3300-blind-reset-check-off.png)

![XGS 3300, the check on: the RST refused, the states ESTABLISHED, the line arrives](../images/measurements/closing-check-2026-10-24/05-3300-blind-reset-check-on.png)

With a stream running instead of an idle connection (`images/deploy/lab-679-rst.sh`, npuep.ko
`4ee1d061`, before the change): the same `TIME_WAIT` after the RST, and the stream went on for its 130
seconds - the driver gives pf what the coprocessor carried, which keeps a state from expiring while the
connection moves. It is the connection that goes quiet that ends.

## Twenty connections ending at once

FINs and RSTs come in bursts: twenty iperf3 connections through the XGS 136 ending together sent the
host 919 of them in the first build, most of them resets answering data still on its way, and its
queue of 64 handed 411 up unjudged. The build measured reads the numbers once for each connection in
what is waiting and holds 256 (`images/deploy/lab-679-burst.sh`, npuep.ko `fb3de827`):

| | FINs and RSTs judged with the fast path's numbers | handed up without them | pf's `state-mismatch` | the streams |
|---|---|---|---|---|
| the PC sends | 897 | 0 | +0 | 940 Mbit/s, ended, the states closing |
| the far side sends | 39 | 0 | +0 | 943 Mbit/s, ended, the states closing |

No legitimate FIN or RST was refused: `state-mismatch` did not move, and every connection's states went
to `FIN_WAIT` and `TIME_WAIT` as they end.

![Twenty connections ending at once each way through the XGS 136: 897 and 39 FINs and RSTs judged with the fast path's numbers, none handed up without them, state-mismatch +0](../images/measurements/closing-check-2026-10-24/03-136-twenty-connections-ending.png)

## What it does not cover

- **A connection the fast path has given back and the driver revived** ~~goes back unchecked
  (`tcp_revive` 0, as [tcp-window-2026-10-22.md](tcp-window-2026-10-22.md) says), and the hold is for a
  connection whose window is checked - so its FINs and RSTs go up as before, to a sloppy state. On a
  busy link that is much of a long connection's life. Whether the fast path's numbers for such a
  connection are good enough for pf to judge by is not measured; it stays open in 679.~~ That was so in
  the builds measured here. Since 2026-12-28 its FINs and RSTs are held and judged too,
  [below](#a-connection-given-back-and-revived).
- **A tunnel's connection** is not checked by window, and is not held.
- A frame ~~that cannot wait - the queue full, the numbers not had -~~ whose numbers are not had goes up as
  before and is counted (`dp.closing_passed`, `flow.closing_passed`). One that found the queue full did too
  until 2026-12-30; since then it goes no further, [below](#the-same-end-in-another-shape).
- ~~**`net.isr.dispatch` set to `deferred` or `hybrid`**, where FreeBSD's default is `direct`: the frame can wait
  in the kernel's queue until the driver has marked pf's states sloppy again, and is taken at its word then,
  while `closing_checked` and `closing_refused` count it.~~ Read in FreeBSD's source on 2026-12-28. Since 2026-12-31
  the drivers judge with each of the three alike, [below](#judged-by-the-drivers-and-once-more-in-front-of-pf).

## A connection given back and revived

Since 2026-12-28 such a connection goes back to hardware with its numbers and the check off (`tcp_revive` 3,
the default), where it went back without any. They are the ones the fast path stopped at, completed with what
crossed the host while it was given back: the end of the data and the acknowledgement of each direction's
latest segment. With the check off the fast path drops nothing by them and moves them on with every segment.
That was read in its code, on vendor versions 21 and 22, and since 2026-12-31 the driver takes it as known of these
two from its start. Of another it waits to see it, as it did of every one before: until the numbers of one such
connection have come back further than they were sent (`tcp_follows`), none of theirs is used. Then:

- **Its FIN and its RST are held, and pf judges them**, as those of a connection whose window is checked. The
  numbers are completed again for that, and a FIN or a RST on the four numbers of a newer connection goes up
  to be judged by that one's own state, on both families now (`closing_other`).
- **A take-back gives pf its numbers and clears the sloppy mark**, also when the fast path had given the
  connection back already, so pf follows it while the host has it and it is made again with its window
  checked. Before, that was for a connection in hardware with its check on, and any other stayed sloppy.
- **A stranger's data does not carry the numbers away.** With the check off the fast path takes a segment up
  to a gigabyte outside the window and moves the numbers with it, and one that crosses the host is noted like
  the connection's own. An end of data more than 4 MB past the edge the other side offered is not believed,
  nor is an acknowledgement as far past what was sent; what the other side did acknowledge and offer, which
  that stranger cannot move, stands in for them.

What is left. Its data segments are not checked in hardware until it is made again. While a stranger's data has
left a doubt about where one direction's data ends, that direction's FIN or RST is taken anywhere from one
below what the other side acknowledged to the edge it offered and 4 MB more, about a thousandth of the numbers,
where it needs the exact number otherwise. A connection that was in hardware when the rules were loaded again,
the WAN had a new lease or an acceleration setting was changed is judged by nobody afterwards, as before. ~~And
while the coprocessor's table of microflows is full, frames cross the host unnamed and are not noted: a RST
after them, or a FIN after more than 4 MB of them, is refused.~~ Since 2026-12-30 those are noted too,
[below](#the-same-end-in-another-shape).

An end that has started again and takes the same port for a new connection has to reset the old one first. pf
drops its SYN, answers for the other end with the number it has for the old connection, and is sent a reset of
that number. While the connection is in hardware that can be a number from before it went there, and the reset
is refused. pf has the right one by then, so the reset after the next SYN is taken. That is so for every
connection the hold is for; read in FreeBSD's source, run in the models, and seen on both appliances.

**A first way of doing this failed on the bench and is in no release.** The driver judged such a frame itself,
by a window it made from the segments the host had seen. In a soak of short connections on the XGS 136, thirty
minutes on 2026-12-02, it refused 7,312 of 468,113 FINs and RSTs, 1.56 %, where the soak allows 100 in all, and
up to 1,167 of the client's sockets stood in `FIN_WAIT_1`; with the release, the same morning and under the
same load, there were at most 260. In the connections looked at a FIN was held to the window of an older one
on the same four numbers; how many of the 7,312 were such was not counted. Since 2026-12-07 a pf state younger
than the entry is taken for another connection's, and that build was not run again with this.

The way described here was run against models of pf, of the fast path and of two ends and a stranger first,
`tools/test-closing-check.py`, and then on both appliances.

### Measured, 2026-12-28

Both drivers with this change, on the second XGS 3300 (vendor version 22, octep.ko `dd0ec7d4`) and on the XGS 136
(vendor version 21, npuep.ko `ab08899c`). What is marked * was measured with the builds before these, octep.ko
`10a27427` and npuep.ko `0add4aa8`, which lack what the next two sections are about. One end asks a line a second
over a translated connection in hardware and is answered. A stranger on the far end's own segment sends in the far end's name, with the numbers taken from
the wire so that each is as far off as wanted. The first RST is what makes the fast path give the connection back;
the driver puts it into hardware again within the second.

| `tcp_revive` | the stranger sends, in second | on both appliances |
|---|---|---|
| 0, as before | RST 64 MiB ahead at 4 and at 9, RST with ACK 64 MiB behind at 12 | the first refused, a later one taken: pf's states `TIME_WAIT`, out of hardware, the line after 100 seconds of nothing lost |
| 3 | the same | all three refused, the states `ESTABLISHED`, the line after 100 seconds answered |
| 0, as before | RST at 4, FIN 64 MiB ahead at 9 and behind at 11 | one FIN taken: `FIN_WAIT_2` on one side, out of hardware until the connection ended |
| 3 | the same | all three refused, `ESTABLISHED`, back in hardware |
| 3 | RST at 4, data 48 MiB ahead at 8, then RST, FIN, RST ahead, RST behind from the numbers that data left | all five closings refused, the line after 5 seconds answered * |
| 3 | RST at 4, then 100 RSTs across the whole range of numbers in one second | all refused, 101 of them in pf's `state-mismatch` * |

![The XGS 3300 with the changed driver: with tcp_revive 0 pf refuses one closing of three, no state or a half closed one is left and the connection is out of hardware; with tcp_revive 3 it refuses all three, the states are ESTABLISHED, the connection is back in hardware and its next line is answered](../images/measurements/closing-check-2026-10-24/06-3300-connection-given-back.png)

![The XGS 136 with the changed driver: the same four rows, one closing of three refused with tcp_revive 0 and the next line lost or the connection out of hardware, all three refused with tcp_revive 3 and the connection back in hardware](../images/measurements/closing-check-2026-10-24/07-136-connection-given-back.png)

What must go through went through, with `tcp_revive` 3: a connection given back once and then ended by either
side, with data behind the FIN or without, or by a reset from either side, was over within 13 milliseconds each
time, ten connections. An end that had started again on the same port had its first reset refused on the XGS 136
and the one after its next SYN taken, as described above. *

The same three closings were refused with new connections inspected first (`ips_new` 1) and with a packet capture
on the port the connection leaves by, and on the XGS 136 from a stranger in the asking end's place as well. A
stranger's frames longer than the port they would have left by were blocked by pf, three of three with the
inspection off and with it on, and the connection went on. *

**Ordinary traffic.** Four streams for a minute each way. Through the XGS 3300, 858 Mbit/s out and 886 in, connections
were given back and put into hardware again 936 times in the two minutes; through the XGS 136, 927 and 922 Mbit/s, 68
times. Each time it was with their numbers, the fast path moved them on, and its window check dropped nothing on
either. The rate is the same with both settings, measured on the XGS 3300: *

| streams | `tcp_revive` | out, Mbit/s, three runs | in, Mbit/s, three runs |
|---|---|---|---|
| 1 | 0 | 649, 628, 693 | 346, 333, 323 |
| 1 | 3 | 642, 647, 580 | 374, 375, 276 |
| 4 | 0 | 882, 879, 860 | 884, 883, 883 |
| 4 | 3 | 837, 890, 867 | 893, 876, 881 |

One stream alone is slower on this bench, with either setting.

### Short connections whose ports are used again

The first build of the XGS 136's driver with this change (npuep.ko `592afe97`) failed its half hour under load on
2026-12-28: of 1,145,296 FINs and RSTs judged pf refused 5,224, where the soak allows 100 in all. Both ends of such a
connection repeat their FIN then, and up to 84 of the client's sockets stood in `FIN_WAIT_1` at once. A stranger's
frames and four streams had shown nothing of it.

A client that opens many short connections takes a port again while the last connection on it is still in the
driver's table, both its ends closed. The driver has the new connection's SYN before pf does: the receive path notes
a frame, wakes the driver's pass, and hands it up with the others it has read. pf still held the old states when that
pass looked, 0.75 milliseconds later in the capture read, so nothing told the SYN from a frame of the old connection.
The old entry was put back into hardware at it and stamped anew, the new connection ran by it, and the new one's FIN
was judged by the old one's numbers.

Now a connection that pf has seen both ends of close, or be reset, is not put back, and the next frame on its four
numbers takes its entry out (`over_out`). On the XGS 2100 to 3300, whose driver leaves a closed connection out of
hardware in any case, no direction of a later connection is attached to such an entry either; that would take a
connection that closed after more than a minute without a frame, and was found in the models alone.

`wrk` through each appliance, with the client's `TIME_WAIT` and range of ports short enough for a port to come round
within seconds:

| through | load | `tcp_revive` | requests | FINs and RSTs refused | pf's `state-mismatch` | sockets left in `FIN_WAIT_1` |
|---|---|---|---|---|---|---|
| XGS 136, `0add4aa8` | 128 connections at once, one request each, 25 s | 3 | 384,798 | **114** | +114 | 8 |
| | the same | 0 | 309,787 | 0 | +2 | 0 |
| XGS 136, `ab08899c` | the same | 3 | 443,268 | 0 | 0 | 0 |
| | the same | 0 | 362,035 | 0 | +1 | 0 |
| | the same beside 100 streams each way, 30 s | 3 | 356,384 | 0 | 0 | 0 |
| | 200 at once, 100 requests each, 20 s | 3 | 1,148,981 | 0 | 0 | 0 |
| XGS 3300, `dd0ec7d4` | 128 connections at once, one request each, 25 s | 3 | 594,822 | 0 | 0 | 0 |
| | the same | 0 | 408,297 | 0 | 0 | 0 |
| | the same beside 100 streams each way, 30 s | 3 | 441,859 | 0 | 0 | 0 |
| | 200 at once, 100 requests each, 20 s | 3 | 800,480 | 0 | 0 | 0 |

The fast path's window check dropped nothing in any of them. `wrk` counted one read error in the first run through the
XGS 3300 and two in each of the next two, and none in the others.

Then the whole load of the soak for thirty minutes, with the same builds: connections opened and closed all the time,
short ones, ones that carry 100 requests, and 100 streams each way.

| through | connections | FINs and RSTs judged | refused | pf's `state-mismatch` | in the half hours with the driver before this change |
|---|---|---|---|---|---|
| XGS 136, `ab08899c` | 16,155,767 | 594,526 | 0 | +107 | +2,427 |
| XGS 3300, `dd0ec7d4` | 22,850,894 | 280,196 | 0 | +6 | +1,732 to +2,075, five of them |

## A reset and the next SYN from the same port

Issue [#1519](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1519), found beside it. A client that resets a
connection and opens the next one from the same port sends the two within microseconds. Since v0.1.0-alpha.6 the
reset waits until pf has the fast path's numbers. The SYN behind it did not wait: it went by, pf had the old
connection standing, answered with a challenge and dropped it, and the new connection began when the client repeated
its SYN a second later.

Now a SYN waits where a FIN or a RST of its four numbers is held in front of it, and goes up behind that, judged by pf
alone (`closing_syn` counts them).

A client opens sixty connections through the appliance, exchanges sixty lines on each and leaves them idle, then
resets each and opens the next from the same port at once or 30 milliseconds later, and exchanges twenty lines. Slow
is one that takes longer than 150 milliseconds to the twentieth answer:

| through | the closing check | idle before | the next SYN | v0.2.0-alpha.5: slow, the middle one, the longest | with the change |
|---|---|---|---|---|---|
| XGS 3300 | on | 2 s | at once | **57 of 60**, 1,044 ms, 1,079 ms | 0 of 60, 16.7 ms, 36 ms |
| XGS 3300 | off | 2 s | at once | 0, 12.3 ms, 138 ms | 0, 16.4 ms, 19 ms |
| XGS 3300 | on | 66 s | at once | **56**, 1,040 ms, 1,336 ms | 0, 16.7 ms, 20 ms |
| XGS 3300 | on | 2 s | 30 ms later | **14**, 12.2 ms, 1,177 ms | 0, 15.5 ms, 18 ms |
| XGS 136 | on | 2 s | at once | **46**, 1,038 ms, 1,080 ms | 0, 17.4 ms, 19 ms |
| XGS 136 | off | 2 s | at once | 0, 16.7 ms, 19 ms | 0, 16.2 ms, 20 ms |
| XGS 136 | on | 66 s | at once | **45**, 1,030 ms, 1,206 ms | 0, 17.5 ms, 19 ms |
| XGS 136 | on | 2 s | 30 ms later | 0, 15.4 ms, 18 ms | 0, 15.7 ms, 19 ms |

![Eight rows with the drivers of v0.2.0-alpha.5: with the closing check on, 57, 56 and 14 of 60 on the XGS 3300 and 46 and 45 of 60 on the XGS 136 are slow; with it off none is](../images/measurements/closing-check-2026-10-24/08-reset-and-syn-release.png)

![The same eight rows with the changed drivers: none of 60 is slow in any](../images/measurements/closing-check-2026-10-24/09-reset-and-syn-with-the-change.png)

The rows with the change were run twice, 960 connections. One was slow, in the first round on the XGS 3300 with the
check off, and pf had refused a frame there; 240 more with the check off had none.

**How long a frame is held.** 30 milliseconds are not always enough on the XGS 3300 with v0.2.0-alpha.5. Captured on
both sides of it, 379 resets were held for 0.1 to 0.2 milliseconds in the middle, and twenty of them for 35 to 45: the
driver was writing a line on the console then, with the lock held that the reset waits for
([console-line-2026-12-28.md](console-line-2026-12-28.md)). With the change 120 resets were held for 0.05
milliseconds in the middle and 0.73 at the longest.

## The same end in another shape

A FIN or a RST does not always come as one plain packet. Since 2026-12-30, on both families:

- **Every FIN and every RST a front port receives is held**, whether its frame names a microflow or not, in
  fragments, behind an IPv6 packet's extension headers or an IPv4 packet's authentication headers, which are walked as
  pf walks them, and behind up to four VLAN tags, which FreeBSD takes off one after another. All the pieces of one in
  fragments are held, for pf judges it when its last has come. The later ones are known by the first, which is
  remembered for 90 seconds from the last piece that came; pf keeps what it has of a packet for up to seventy. A later
  one that comes before the first is known by nothing and goes up, and the first waits until it is with pf, so that no
  piece makes the packet whole unjudged. There is room for 8,192 first ones, in rows of eight under a key made anew at
  each start, so that nobody can aim at the row of another's. A place is free again when its time is over, not when
  the rest of its packet has come: the driver puts no packet together.
- **None goes by for want of room.** With 64 waiting in one of 4,096 places, which the four numbers choose, or 8,192
  in all, the next goes no further. A first fragment for which there is no room goes no further either, unless
  acceleration is off and nothing is in hardware, when pf judges it by its own numbers. Nor does one that ends inside
  its TCP header, or a segment whose header is said to be longer than its packet: no honest sender makes either
  (RFC 8200, 4.5). `closing_dropped` counts them. A FIN is sent again by its own sender, and a reset by whoever is
  sent more data.
- **Numbers too far apart to be a window are put right first.** On a connection given back and revived, an
  acknowledgement of what was never sent carries the edge of what the other end may send with it, up to a gigabyte
  ahead. The edge stands at the end of that end's data and the window it was last offered.
- **What waits is judged 1,024 at a time**, so that the driver's other work goes on beside it: a server that stops has
  all its connections reset in one moment.
- **A segment that names no microflow is noted as it passes**, if it is one like any other in the middle of a
  connection and its checksum is right, so that the numbers are right for the FIN or the RST behind it. The fast path
  names none while its table of microflows is full, nor for a frame the inspector has handed on.

### What it costs, 2026-12-29

npuep.ko `29fd28e6` on the XGS 136 (vendor version 21) and octep.ko `cd3d9472` on the second XGS 3300 (vendor version
22). The same loads as in [the release's check](release-check-2026-12-29.md), with that release and with
the change:

| through | | v0.2.0-alpha.6 | with the change |
|---|---|---|---|
| XGS 136 | download, Mbit/s | 921, 920 | 925, 902, 922 |
| | upload, Mbit/s | 933, 917 | 939, 932, 933 |
| | new connections a second | 16,357, 15,537 | 15,521, 16,015, 14,922 |
| | download and upload, acceleration off | 877, 883 and 624, 618 | 860, 862, 874 and 626, 555, 639 |
| | download under the Intrusion Detection | not measured | 921, 916, 917 |
| XGS 3300 | download, Mbit/s | 899, 891 | 895, 892, 866 |
| | upload, Mbit/s | 869, 856 | 819, 881, 856 |
| | new connections a second | 25,799, 23,570 | 22,068, 24,329, 23,420 |
| | download and upload, acceleration off | 871, 876 and 865, 860 | 898, 896, 887 and 834, 865, 831 |
| | download under the Intrusion Detection | 889, 896 | 897, 884, 898 |

The averages differ by 6 per cent at the most, for new connections through the XGS 3300, where the runs of one and the
same build lie 9 and 10 per cent apart.

## Judged by the drivers, and once more in front of pf

Until 2026-12-31 a driver gave pf the numbers, took the sloppy mark off its states, handed the frame up and put the
mark on again. Now:

- **The driver judges the frame itself**, by the numbers it has read and by pf's own rule: a FIN that fits the
  window, a RST at the very number or one beside it. pf's states stay as they are, and what is refused goes no
  further, so that `closing_refused` counts it and pf's `state-mismatch` does not. pf is told the numbers with the
  first one refused, for it answers by them when an end has started again.
- **The same look once more, right in front of pf** (`closing_gate`, 1 by default), at what no front port has received
  and at what was on its way to pf when its connection went into hardware. What the receive pass has judged carries a
  mark and goes by.
- **Each direction is known by the front port and the VLAN its frames come by.** What comes in a connection's numbers
  by another one is neither noted nor attached to it in hardware (`other_port`), and a FIN or a RST among it is judged
  by what that direction alone has said: a reset at the end of its data or one beside it, a FIN within a megabyte of
  it with an acknowledgement as that end would send it next. A station that has gone to another port of the same
  bridge is known by the first segment it sends from there, which goes on where it left off. Its connection is taken
  out of hardware then and made again by the new port, both ways (`port_moved`). And it is given back to pf where that
  end has said nothing more by its own port for one to two seconds while frames in its name come by another
  (`port_quiet`): with many of those, none of the station's own need be the first. On the XGS 2100 to 3300 what was sent
  to it left by the old one before, for as long as the connection stayed in hardware. The ports of one lagg are one.

What is left. Two ends behind one and the same port and VLAN are not told apart by it. Whether a station has gone to
another port is asked once a second at the most: while somebody else sends in its name, it can be seen up to a second
late, and a reset it sends in that second is not taken. A connection whose ends are not judged is not known by its ports
either: UDP, one through a tunnel, one whose rule keeps a sloppy state. On the XGS 2100 to 3300 what is sent to a station
of such a one goes on leaving by the port it was behind. What one end says has come of the other's data, up to 4 MB past
the end of it, is taken for that end when a connection is put back into hardware, for frames of it may have crossed the
host unseen. What no receive pass has judged cannot be held in front of pf where it comes by a bridge or out of a tunnel,
and is dropped there: a FIN is sent again, a reset is not. On vendor version 23 the end of a connection that is given
back and revived goes unjudged after each start until the numbers of one have been seen to move. And whoever knows a
connection's numbers can end it, as any TCP connection.

## The instruments

- `dev.octep.0.dp.closing_check` and `dev.npuep.0.flow.closing_check`: 1, the default, holds a FIN or
  a RST of a connection in hardware whose window is checked, or that was revived with its numbers, until
  pf has the fast path's numbers; 0 hands it up at once.
- `dp.closing_checked`, `flow.closing_checked`: FINs and RSTs judged with the fast path's numbers, by pf until
  2026-12-31 and by the driver since;
  `dp.closing_passed`, `flow.closing_passed`: those handed up without them.
- `flow.closing_other` (npuep, since 2026-12-07; `dp.closing_other` too since 2026-12-28): FINs and RSTs
  on the four numbers of a connection in the table but of a newer connection on a reused port, handed up
  untouched for pf to judge by their own state. The fast path's numbers were the old connection's, and pf
  dropped such a FIN as a bad state. Since 2026-12-28 those of a connection pf has had the end of as well.
- `dp.closing_dropped`, `flow.closing_dropped`, since 2026-12-30: FINs and RSTs that went no further, for which
  there was no room to wait, first fragments that could not be kept, those whose TCP header is not whole, and
  fragments that waited a tenth of a second for the receive pass that took what came before them.
- Since 2026-12-28, of `closing_checked`: `closing_refused`, those refused, and `closing_followed`, those
  of a revived connection. `closing_waited`: FINs and RSTs of a connection just taken out that waited until
  pf had its numbers. `closing_syn`: SYNs that waited behind a FIN or a RST of the same four numbers.
  `over_out`: connections taken out at a frame that came after pf had seen both their ends close, or a reset.
- `tcp_revive`: 3, the default, revives with the numbers and the check off; 0 with neither, as before.
  `tcp_followed` counts such revivals, `tcp_given` the take-backs of a connection given back already whose
  numbers pf took, and `tcp_unsure` the times a connection's numbers were not to be relied on. `tcp_follows`
  is 1 once it is known that the fast path moves them on.
- Since 2026-12-31: `closing_gate`, 1 by default, the look in front of pf, and 0 without it; `closing_gated`, the FINs
  and RSTs held there. `other_port`, what came of a connection by another port or VLAN than its direction's;
  `port_moved`, the directions that went on by one; and `port_quiet`, the connections given back since a direction had
  said nothing by its own for more than a second.
- pf's own `state-mismatch` (`pfctl -si`) counts the ones it refused itself: all of them until 2026-12-31, and since then
  those of a connection that is not in hardware.
