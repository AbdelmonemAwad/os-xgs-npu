<!-- reviewed: 2026-11-18 -->
# A connection taken out of hardware gives pf its last counts, measured, 2026-11-18

Once a connection runs in the coprocessor, pf's state of it grows only by what the driver gives it: the
coprocessor's counts, read from its statistics messages about once a second, handed to the state by the
keep-alive at its visits (`dev.octep.0.dp.hw_to_pf`; on the XGS 136 `dev.npuep.0.flow.hw_to_pf`). What a
connection counted after the last visit and before it was taken out of hardware - handed back to the host,
reclaimed at its end, released from the **Offloaded Flows** page - went with it. os-quota counts a host's
bytes from pf's states, and its phase 0 measured how much went (#1189). This change gives it to pf at the
take-out, on both drivers, with what the fast path counted after its last statistics message.

The bench: the second XGS 3300 (vendor version 22) and the XGS 136 (vendor version 21), both on OPNsense
26.7.9_1. On the XGS 3300 the PC sends from F1 to a virtual machine behind F2; on the XGS 136 from its F1,
out of Port8, to a receiver on the XGS 3300's Port8. Each module was built on its box against the running
kernel's own sources; the one there was kept, and put back after, each box restarted onto the new one and
back (the photographs `3300-build`, `3300-up`, `3300-down`, `136-build`, `136-up`, `136-down`).

## What was lost

The same runs, before the change, with the modules the boxes came with:

- **A stream handed back by hand at its third second** (`configctl xgs flowrelease`), 4,000,000,000 bytes,
  five runs; pf's final count against the IP bytes the far end received.
  - The XGS 3300, at 3.4 to 3.5 Gbit/s: pf was 1,611,639,653 to 1,667,933,663 bytes short in the three runs
    that went to their end - the first 3.8 seconds of each stream. The other two were reset by the far end
    after the hand-back (the sender's `ConnectionResetError`), at 1.54 and 1.66 GB, of which pf held 8.7
    and 10.9 MB; the runs with the change saw no reset, and five runs do not say whether the change has to
    do with it.
  - The XGS 136, at 0.79 to 0.82 Gbit/s: pf was 32 to 99 MB short, 0.31 to 1.00 s of each stream. npuep has
    given pf the counts before a take-out from its let-go pass since 2026-10-19, but `flow.release` took
    the connection out without that give.
- **20 short connections** (iperf3 `-n 20M` each) on the XGS 3300, pf's count of each against its payload:
  0.21 % with the flow maker on, 103.05 % with it off - the payload with its TCP/IP headers, every packet
  through the host.

![Before: a stream handed back at its third second, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-a5i-before.png)
![Before: 20 short connections, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-a4check-before.png)
![Before: a stream handed back at its third second, the XGS 136](../images/measurements/takeout-counts-2026-11-18/136-b3-before.png)

## The change

- **octep** (the XGS 3300): `octep_conn_takeout` queues what the coprocessor counted for the connection that
  pf has not been given - each direction - in the hand-back entry beside the window, or alone for a
  connection with no window to give, and `octep_dp_handback_run` gives it to pf's states once the softc lock
  is dropped (`octep_pf_count`, as the keep-alive does). Not for a connection whose pf states have gone.
  The queue grows from 32 to 256 entries; a full one still loses them, counted in `dp.hw_pf_lost`. Those
  given are `dp.hw_pf_final`.
- **npuep** (the XGS 136): `npuflow_takeout_how` now gives pf the counts first for every ordinary take-out -
  `flow.release`, a cut, a policy that no longer covers the connection - as the let-go pass does. The give
  is a difference against what pf was given, so a second call gives nothing twice.
- **The tail, both drivers.** The statistics messages carry running totals for the table slot, which the
  coprocessor does not start again for a new connection; the driver gives a connection the difference from
  the slot's last message. What moved after that message was in no message before the take-out, and the
  next message for the slot gave it to the next connection to hold it: in this change's first round, with
  the counts given at the take-out, one of 20 short connections on the XGS 3300 was counted 121 % of its
  payload. The reclaim's answer ends with the slot's totals at the moment the fast path let the connection
  go - 64 bytes, the window's 48, then the two directions in the messages' form. Read on the XGS 3300: 1,500
  bytes a packet one way and 41 the other, a stream and its acknowledgements, and the second of two
  reclaims of one slot answered with the first one's totals and the second connection's bytes on top. The
  take-out now gives the connection the difference to them and moves the slot's totals there
  (`octep_conn_tail`, `npuflow_tail`); a message sent before the reclaim and read after it is behind them,
  and passed over. Counted in `hw_tail`, `hw_tail_odd` (an answer behind the slot's last message, not
  taken) and `hw_behind` (a message passed over).
- **From the review of the change**, on the XGS 3300: the keep-alive marks its share given before it drops
  the lock, so a take-out in between cannot give the same share again; a revision bump - a reload of the
  rules, a new WAN lease - gives pf what each connection it forgets had not given, from an array made for
  it; the probe's callers give the queue after a take-out, and `dp.flow_exclude` and `dp.live_users` make
  room in it when it is full. On the XGS 136, a revision bump gives each connection's counts before it
  forgets them.

![The reclaim's answer read as counters, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-reclaim-answer.png)

## Measured

- **The stream handed back at its third second, the XGS 3300**, at 3.04 to 3.39 Gbit/s: pf counted 139,214
  to 1,433,714 bytes **more** than the virtual machine received (up to 0.035 %), short by nothing.
  - The control: the same stream never handed back, three runs at 3.59 to 3.82 Gbit/s, counted 214,166 to
    251,668 bytes more than the virtual machine received (0.005 to 0.006 %), where on 2026-11-17, at 0.4
    to 0.7 Gbit/s, it was within 595 bytes. A segment the stream lost after the firewall crossed it twice
    and reached the machine once; the machine's own receive counter does not count what it dropped.
  - What the hand-back adds beyond the control, up to about 1.2 MB, was not taken apart here: segments lost
    around the hand-back, when the stream moves to the host and back, or frames counted twice between the
    fast path letting the connection go and the reclaim's answer.
- **The stream handed back at its third second, the XGS 136**, five runs: pf was 3,790 to 3,974 bytes short
  of what the receiver's IP counted - as for a stream never handed back (3,744 bytes, a run of the first
  round whose connection was not in the flow table at its third second).
- **20 short connections, the XGS 3300**: 104.17 % of their payload with the flow maker on, 103.17 % with
  it off. Each connection 102.74 to 109.08 % with it on, 102.74 to 108.50 % with it off: the payload with
  its headers is 102.74 %, and the rest is segments sent again, which the host path has too.
- **The counters after the runs**: the XGS 3300 `dp.hw_pf_final` 54, `dp.hw_pf_lost` 0, `dp.hw_tail` 58,
  `dp.hw_tail_odd` 0, `dp.hw_behind` 0; the XGS 136 `flow.hw_tail` 5, `hw_tail_odd` 0, `hw_behind` 0.

![After: a stream handed back at its third second, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-a5i-after.png)
![The control: the same stream never handed back, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-a1-control.png)
![After: 20 short connections, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-a4check-after.png)
![After: a stream handed back at its third second, the XGS 136](../images/measurements/takeout-counts-2026-11-18/136-b3-after.png)
![The take-out's counters after the runs, the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-status.png)

## Not in this change

- A connection taken out with no reclaim answered leaves its tail in the slot, for the next connection to
  hold it: on the XGS 3300 one the fast path had reclaimed itself, or a reclaim refused; on the XGS 136 a
  reclaim only posted - a connection whose window is not checked - and the let-go pass, which takes out a
  connection the fast path gave back without a reclaim; and on both, a revision bump.
- The answer's totals are taken on vendor version 22 only, the second XGS 3300's: on version 23 they wait
  until its answer has been read. The XGS 136's (version 21) were read in these runs.
- A full hand-back queue on the XGS 3300 still loses a take-out's counts, counted in `dp.hw_pf_lost`.

Since then ([#1234](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1234)): on the XGS 136 every take-out
waits for its reclaim and takes the totals from the answer
([the finding](../findings/a-takeout-took-nothing-out-on-the-armada.md#the-fixes)), and a revision bump there
still leaves them; on the XGS 2100 to 3300 a slot let go of without them rests, below.

## A slot that rests, since 2026-12-27

On the XGS 2100 to 3300 a slot whose last totals were not read when its connection was let go is not used
again for three seconds (`dev.octep.0.dp.conn_rest`). The coprocessor sends a slot's totals in the next of its
messages whatever has become of the connection, under that connection's own revision - read in its program,
of vendor version 22 - and a message comes about once a second. What it brings goes to the connection that
counted it: to its live user and its IPsec association as it comes, to its pf states at the end of the rest.
Nothing of it reaches the next connection in the slot.

| A slot rests when | counted in |
|---|---|
| nothing was asked: the coprocessor had let the connection go by itself, or holds another in its place | `dp.hw_tail_unasked` |
| the reclaim was refused | `dp.reclaim_refused` |
| the answer's totals are not taken: on a vendor version other than 22, whose answer has not been read on this family, or an answer too short to have them | `dp.hw_tail_unread` |
| the answer is behind the slot's last message | `dp.hw_tail_odd` |
| the rules were loaded again, or a WAN lease renewed: every connection in hardware at that moment | `dp.flow_forgot` |

So on vendor version 22 a slot rests in rare cases, and is used again at once, as before, after every other
connection; on the other versions each slot rests after each connection.

- A message that comes while a slot rests is counted in `dp.hw_tail_late`; `dp.conn_resting` says how many
  slots rest now.
- With no slot free, the one that has rested longest is used at once rather than a connection left with the
  host. Its first counts may be two connections' then, and are given to nobody (`dp.conn_rest_cut`,
  `dp.hw_tail_nobody`).
- What a full hand-back queue has no room for at such a take-out is given at the end of the rest; after a
  reclaim whose answer was taken it is still lost, and counted in `dp.hw_pf_lost`.
- Not closed: a message lost on its way still leaves its counts to the next connection in the slot. And how
  the coprocessor sends them on the other vendor versions has not been read; where no message comes for a
  connection that has gone, the slot is used again after its rest as it was before.

`dp.conn_rest` 0 uses every slot again at once, and `dp.hw_tail_answer` 0 leaves the answer's totals on version
22 as well, both for measuring. `tools/test-slot-tail.py` runs the driver's own functions against a model of
the coprocessor's table: 3,000 orders of connections made, let go of in each of these ways and made again in
the same slots, each given to the byte what it carried, and with `dp.conn_rest` 0 the same orders show one
given another's.

### Measured on the XGS 3300, 2026-12-27

Vendor version 22. `dp.conn_rest` 0 is what the driver did before, 3 is what it does now.

**The rules loaded again in the middle of five UDP connections**, one of about 200,000 datagrams and four of 550. With 0,
eight runs: in seven every one of the five was counted short, the fast one by 846 to 2,963 datagrams and the slow ones by
1 to 7. With 3, nine runs, one of them with **Inspect, then hardware** on: all 45 connections were counted to the
datagram.

**A slot used again at once**, with the answer's totals left as on the other vendor versions (`dp.hw_tail_answer` 0): TCP
connections of 60 MB and of 1.2 MB in turn, pf's count of each in per cent of its payload, which is 102.8 with the
headers.

| `dp.conn_rest` | the 60 MB ones | the 1.2 MB ones |
|---|---|---|
| 0 | 92.1 to 101.0 | 96.0 to 461.1 |
| 3 | 102.8 | 102.8 and 102.9 |

So a small connection had been given up to 4.5 times its own traffic, taken from the large one before it. In a run
earlier that evening it was up to 6 times.

![What pf counts for connections in hardware on the XGS 3300: with conn_rest 0 two of three reloads of the rules leave every connection short, and small connections are counted at up to 461 per cent; with 3 every count is right](../images/measurements/takeout-counts-2026-11-18/3300-rest.png)

**Under load**, 2026-12-28: with about 410 connections in hardware and new ones opened all the time the rules were loaded
six times. After each as many slots rested as connections had been in hardware, 399 to 437, and none two to four seconds
later. None was used before its rest was over (`dp.conn_rest_cut` 0), and no last count came for a connection that nobody
knew (`dp.hw_tail_nobody` 0). One of the six is in [the picture of the packet captures](capture-long-2026-12-27.md#under-load).

The photographs of the builds, the restarts and the modules put back, 2026-11-18:

![octep.ko built on the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-build.png)
![The fixed module on the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-up.png)
![The kept module put back on the XGS 3300](../images/measurements/takeout-counts-2026-11-18/3300-down.png)
![npuep.ko built on the XGS 136](../images/measurements/takeout-counts-2026-11-18/136-build.png)
![The fixed module on the XGS 136](../images/measurements/takeout-counts-2026-11-18/136-up.png)
![The kept module put back on the XGS 136](../images/measurements/takeout-counts-2026-11-18/136-down.png)
