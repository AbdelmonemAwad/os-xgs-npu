<!-- reviewed: 2026-12-27 -->
# The poll waited behind the receive thread

Found on an XGS 136, 2026-12-26.
[Issue 1481](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1481): with the host's processor full
of new connections the driver's poll stood still for up to 54 seconds, and then a coprocessor that
worked was taken as gone - no front port for the five minutes its recovery took.

## What was seen

A load made for the long test: a new connection about every 90 microseconds from a FreeBSD machine
through the 136's host, 100 long streams each way beside them, the Intrusion Detection in IPS mode and
every plugin of the project in use. The heartbeat's lines in the system log that evening, in UTC:

| driver | time | what the log says |
|---|---|---|
| the change under test, [1480](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1480) | 17:23:53 | no answer for 33 s, taken as stopped; answers again in the same second |
| | 17:24:23 | no answer for 23 s; answers again |
| | 17:38:00 | no answer for 36 s, taken as stopped; answers again |
| | 18:12:49 | no answer for 49 s, taken as stopped; answers again |
| | 18:16:00 | no answer for 25 s; answers again |
| v0.2.0-alpha.5's, installed to compare | 18:28:46 | no answer for 41 s, taken as stopped; answers again |
| | 18:30:09 | no answer for 54 s, taken as stopped, **the coprocessor is taken as gone** |
| | 18:34:53 | loaded again by the recovery, the fast path answers; the ports' links are back at 18:35:04 |

![XGS 136, the heartbeat's lines in its own log: five silences of 23 to 49 s with the change under test, then 41 and 54 s with v0.2.0-alpha.5's driver and the coprocessor taken as gone; with the driver mended 1,629 beats sent and answered, none late, after 45 minutes of the same load](../images/measurements/poll-held-2026-12-26/01-136-log.png)

A silence that ends in the second it is said in is no silence of the fast path: every beat sent had its
answer. The driver had not asked meanwhile.

## Why

`procstat -kk` twice a second and `top -HS` during the hold of 18:15 show two threads on one processor:

    npugiu rx    priority -55    CPU 3    75 to 90 % of it
    clock (0)    priority -54    RUN, waiting for CPU 3
        spinlock_exit  pf_remove_state  pf_test_state  pf_test  ...  ether_input
        npugiu_deliver  npugiu_tick  softclock_call_cc  softclock_thread

- **`npugiu rx` takes the received frames** when the coprocessor's doorbell rings, and hands them up. It
  is a task's thread with an interrupt's priority, `PI_NET`. In the driver since 2026-10-20
  ([616](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/616)).
- **`clock (0)` is the kernel's own thread for timers**, `PI_SOFTCLOCK`, one step below. The driver's
  poll, `npugiu_tick`, runs in it every millisecond: it takes frames too, it is the only reader of the
  inspector's channel, and it sends the heartbeat.
- **A thread preempted inside the network code stays on its processor**, for the network's epoch pins it
  there. The poll was handing a frame to pf when the doorbell's thread came, on the same processor.
- **And the doorbell's thread never made room.** The scheduler puts an interrupt's own thread back a step
  once it has used a whole slice (`sched_clock()` in `sys/kern/sched_ule.c`), so that the ones below
  come by. It leaves a task's thread where it is. With frames enough to keep it going, the clock thread
  waits for as long as that lasts, on a machine whose other three processors are half idle.

The heartbeat made a fault of the coprocessor out of it. It counted the time since the last answer, and
that is the host's own time too: a poll that has stood still for 54 s finds 54 s without an answer, and
at 50 s the coprocessor is gone.

## The change

In `contrib/npuep/npugiu.c`:

- **`npugiu_rx_yield`**: at the end of a pass, once a tick, the receive thread stands aside for whoever
  waits at the clock threads' priority, and goes back to its own. It holds no lock there and is in no
  epoch.
- **`npugiu_hb_judge`**: a silence is counted from the last answer, but from no more than one period
  before what is asked and not answered yet. A beat that could not be sent because the queue is full
  counts as asked, for a fast path that has stopped fills it. So one that really stops is said late at
  15 s, stopped at 30 s and gone at 50 s, as before, and the host's own standing still is not its fault.

`tools/test-poll-held.py` compiles those functions against a clock of its own: a poll held up for a
minute, a fast path that stops, one that stops with the queue full, one that answers late, and the
thread's turns. With the driver as it was four of its eleven tests fail.

## After it

On the same XGS 136 with the same load, the same evening:

| | v0.2.0-alpha.5's driver | mended |
|---|---|---|
| four minutes | 41 s, then 54 s, and the coprocessor taken as gone, all in the first three | 2,062,768 connections opened, a beat asked and answered every second |
| half an hour | not run | 17,726,346 connections opened, 224,867 made in hardware, no port frozen; no beat late, and each of the 1,431 sent since the driver was loaded answered |
| the longest time since an answer, a beat being due every 5 s | 54 s | 12.9 s, once, in the first half minute of the load |
| the path before the load and after it, one gigabit link, Mbit/s there and back | not run | 809 and 636, then 836 and 599 |

**The 12.9 seconds** ~~were not explained~~ are explained in [the rest of it](#the-rest-of-it-2026-12-27).
The poll stood still for about eight of them, once, some twenty seconds after the load had begun. The
threads were not being watched then~~, so what held it is not known~~. The same beginning was run four
times more - an almost empty state table, one minute of the path check, then two minutes of the load - and
the load itself for ten minutes on end, with every thread's stack taken as soon as an answer was older than
5.6 seconds: ~~it did not come again~~ it did not come in those. Nothing was late, stopped or gone by it:
while the poll stands still nothing is asked, and what is not asked is no silence any more.

## The rest of it, 2026-12-27

The next half hour with the mend in began with a hold of 20.0 seconds. The same beginning, run once more
with every thread watched, had one of 11.6. These two and the 12.9 have the whole path check before the
load, five minutes of it; the four short runs in between had one.

In all five looks of the watched one, about 1.4 seconds apart, the two threads stand on one processor again:

    npugiu rx    priority -55    CPU 2    79 to 87 % of it
    clock (0)    priority -53    RUN, waiting for CPU 2
        ipfw_check_packet  pfil_mbuf_in  ip_tryforward  ip_input  ...  ether_input
        npugiu_deliver  npugiu_tick  softclock_call_cc  softclock_thread

**-53, where it had been -54.** The clock's thread is an interrupt's thread itself. Under this load it uses
whole slices, and the scheduler puts it back a step for each, as far as `PRI_MAX_ITHD - 1`, until it has
been idle once. The receive thread stood aside for `PI_SOFTCLOCK`, a step the clock's thread no longer
stood on, and so did not let it by.

`npugiu_rx_yield` now stands aside under every interrupt's thread, `PRI_MAX_ITHD`, and
`tools/test-poll-held.py` puts the clock's thread back a step at a time and looks that it runs from each.

The same beginning three times more, once with the rest of the half hour behind it, shows no hold. The
longest time since an answer is 4.4, 4.7 and 4.7 seconds, and a beat is due every 5:

![XGS 136, the longest time since the fast path's last answer in six runs that begin with the whole path check, a beat being due every 5 seconds: 12.9, 20.0 and 11.6 s with the first mend, 4.4, 4.7 and 4.7 s with this one](../images/measurements/poll-held-2026-12-27/01-136-runs.png)

## What it does not settle

- **The length of that recovery.** Most of its five minutes was the driver's unload, with 1,615
  connections in hardware: a fault of its own, [mended the day
  after](the-recovery-stood-in-the-unload-on-the-armada.md).
- **The other models of the family.** The XGS 87, 107, 116 and 126 run the same driver, and it was not
  tried on one. No appliance has reported this so far.
- **The XGS 2100 to 3300.** `octep`'s receive passes run in the interrupts' own threads, which the
  scheduler does put back. Its heartbeat counts a silence as this one did, and nothing wrong was seen of
  it; it is left as it is.

## The lesson

- **A thread that a driver makes for its tasks is not an interrupt's thread, whatever its priority.** At
  `PI_NET` the scheduler leaves it on its processor for as long as it has work. It has to make room
  itself.
- **An interrupt's thread has no fixed priority.** Room made for the one it starts with is not made for the
  one it has after a tenth of a second of work.
- **Silence is counted from a question.** A clock that also counts the time in which nothing was asked
  finds the other side at fault for its own standing still.
- **A long test that looks once a minute does not see what lasts 54 seconds.** This one had said PASS,
  with five of them between its looks. The heartbeat's counters and the system log are read after every
  such test.
