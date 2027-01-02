<!-- reviewed: 2027-01-02 -->
# The queue in front of the Intrusion Detection, as long as there is room for, XGS 136 and XGS 3300, 2027-01-02

With the Intrusion Detection in IPS mode and XGS: Settings *Inspect, then hardware* on, the coprocessor hands each
packet of a connection that is being inspected to the host, and the driver puts it on an interface of its own,
`oxips0`, which Suricata reads through netmap. In between stands a queue of netmap's. It holds 1,024 packets, and what
arrives while it is full is dropped.

Under the load of the release checks that happened: with 1.0.0-beta.2 to 1 packet in 900 on the XGS 136 and to 1 in
6,000 on the XGS 3300 ([there](release-check-2027-01-02.md#under-load-with-the-intrusion-detection-on)). TCP sends such
a packet again; a UDP datagram is gone. No page of the web interface showed it. Only the interface counts it:
`netstat -id`, the column Idrop of `oxips0` ([issue 1672](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1672)).

![The queue in front of the Intrusion Detection with 1,024 packets and with 4,096, load by load: on the XGS 136 34,001 of 39,737,006 packets lost with 1,024 and none of 108,863,398 with 4,096, on the XGS 3300 822 of 22,707,198 and none of 24,866,753](../images/measurements/inspect-queue-2027-01-02/01-before-and-after.png)

## The same load with a longer queue

On the XGS 136, one load after the other, each twice ninety seconds, and one for half an hour:

| The queue holds | Sent to be inspected | Lost in front of Suricata | Seconds with a loss |
|---|---|---|---|
| 1,024 packets, as FreeBSD has it | 9,402,043 | 8,790 (0.09 %) | 24 of 177 |
| 1,024 | 12,447,530 | 4,346 (0.03 %) | 15 of 174 |
| 2,048 | 8,094,536 | 915 (0.01 %) | 3 of 170 |
| **4,096** | 8,349,116 | **none** | 0 of 175 |
| 1,024 again | 8,113,397 | 10,928 (0.13 %) | 24 of 173 |
| **4,096, set by the plugin itself after a restart** | 10,032,761 | **none** | 0 of 176 |
| 4,096, set by itself | 11,007,288 | **none** | 0 of 173 |
| **4,096, set by itself, for half an hour** | 79,474,233 | **none** | none |
| 1,024 once more | 9,774,036 | 9,937 (0.10 %) | 24 of 174 |

The same on the XGS 3300:

| The queue holds | Sent to be inspected | Lost in front of Suricata | Seconds with a loss |
|---|---|---|---|
| 1,024 packets, as FreeBSD has it | 11,452,534 | 574 (0.005 %) | 2 of 182 |
| **4,096, set by the plugin itself** | 11,255,191 | **none** | 0 of 182 |
| 4,096, set by itself | 13,611,562 | none | 0 of 182 |
| 1,024 again | 11,254,664 | 248 (0.002 %) | 3 of 182 |

The driver lost none on the way to the queue, and none on the way back from Suricata.

The front port that Suricata reads has such a queue as well. What is not handed to the inspected path goes through it,
such as the first packets of each connection. In the last load on the XGS 136, with 1,024 in both, it lost none while
`oxips0` lost 9,937.

## What fills it

Not a queue that is too slow on the average: the losses come in a few seconds of each run, up to 1,713 in one of them.
In these seconds Suricata was late for a moment. 1,024 packets are 14 to 22 milliseconds of what the coprocessor hands
over under this load, 47,000 to 72,000 packets a second.

To see that alone, Suricata was held still once a second, 50 times, under the same load for one minute:

| Suricata held still for | The queue holds | XGS 136: sent, lost | XGS 3300: sent, lost |
|---|---|---|---|
| 30 ms | 1,024 | 3,163,959, **4,480** | 1,942,885, **547** |
| 30 ms | 4,096 | 3,037,597, none | 3,567,300, none |
| 60 ms | 4,096 | 3,172,735, none | 3,416,208, none |

After such a stop Suricata has up to 4,096 packets to give back one after the other, more than the coprocessor's own
queue for them holds. None was lost there, on neither appliance.

## What is set now

Before each start and restart of Suricata, by a script of this plugin
([`ids_queue.py`](../../src/opnsense/scripts/xgs/ids_queue.py)):

| Ports read through this kind of queue, the inspected path among them | The queue |
|---|---|
| up to five | 4,096 packets |
| six to ten | 2,048 |
| more | 1,024, as FreeBSD has it |

- **Why not always 4,096.** All ports take their rings out of the 163,840 buffers that netmap has in all, and a port
  takes 16,384 of them with 4,096 packets a queue. With nine ports and the inspected path and 4,096 set by hand,
  Suricata found none left for the last one: it wrote *Cannot allocate memory* and ended, ten seconds after its start.
  So no more than half of them is asked for.
- **A port that has a netmap adapter of its own** has no such queue: a network card of FreeBSD's `iflib`, as the
  management port of the XGS 3300. What its rings take is counted, and the others get what is left.
- **`dev.netmap.generic_rings` above 1** gives each port as many queues, and each of them takes its room.
- **A value of your own stays.** With a row in System: Settings: Tunables for `dev.netmap.generic_ringsize` or
  `dev.netmap.ring_size`, neither is touched.
- **Another program that uses netmap** beside Suricata: then both stay as FreeBSD has them.
- The System log has one line where the queue was changed, from `xgs-ids-queue`. Removing the plugin puts FreeBSD's own
  values back.

Tried on the XGS 136, Suricata started each time as its own page starts it:

| Ports, with the inspected path | Queues a port | Set | Suricata |
|---|---|---|---|
| 2 | 1 | 4,096 | runs, each port open |
| 5 | 1 | 4,096 | runs, each port open |
| 6 | 1 | 2,048 | runs, each port open |
| 10 | 1 | 2,048 | runs, each port open |
| 10 | 1 | 4,096, by hand | ended after ten seconds: *Cannot allocate memory* |
| 2 | 4 | 2,048 | runs, each port open |
| 3 | 4 | 1,024 | runs, each port open |

After a restart of the appliance it was 4,096 as well.

## What it costs

- About 7 MB of memory: a queue's ring takes 73,728 bytes instead of 36,864, and netmap keeps 200 of them. Its buffers
  are the same.
- A packet that would have been dropped waits. 4,096 packets are 57 to 87 milliseconds of the load above.

## How it was measured

- **The appliances**: an XGS 136 (vendor version 21) and an XGS 3300 (vendor version 22), OPNsense 26.7.11, Suricata
  8.0.9 in IPS mode on one front port and on the inspected path, without rules, so what it costs here is the way
  through it. *Inspect, then hardware* on, as it is in a new install.
- **The load**: 128 connections opened and closed as fast as they go, 200 kept open with requests on them, 100 streams
  in each direction, and an echo 50 times a second beside them. It is test traffic in the lab.
- **What was lost**: the packets that the driver put on `oxips0`, less those that came back into it. What was missing
  was each time exactly what Idrop had counted.

## What was not measured

- An XGS 87 to 126, 138, 2100, 2300 and 3100: the same script runs on them.
- Traffic with rules that Suricata has to compare it with: it takes longer for each packet then, and a processor that
  is busy all the time fills any queue.
