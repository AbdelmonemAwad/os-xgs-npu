<!-- reviewed: 2026-12-28 -->
# A line on the console and the receive rings, measured, 2026-12-28

Issue [#1380](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1380): under load the receive rings of an XGS 3300
stood still about once a second. **Measured: the driver itself held them, with a line it wrote on the console once a
second. The line took 37 milliseconds, and every ring's thread waits for the lock it was written under. With the console
muted the same line took none, and the stalls in 30 seconds fell from 19 and 14 to 4 and 4. With the changed driver
they are 3, 2 and 4, with the console as delivered.**

## What held them

While connections in hardware end, the driver looks at one of them a second and said what it found:

    octep0: dp: connection 712 rev 130 taken out by the probe: read 0, far side state 2 rev 130, 0 identical in a row, FIN or RST seen

It said so with its own lock held. The serial console of these appliances runs at 38,400 baud, where 130 characters take
37 milliseconds, and the kernel writes them itself, one after another, before it goes on. The threads of all eight receive
rings take the same lock. Then the screen's console draws the line, and one processor takes no interrupt for another 127
milliseconds.

## Measured

The second XGS 3300, vendor version 22, beside the load of the 30-minute soak: connections opened and closed all the time,
100 streams each way, about 410 connections in hardware. 30 seconds a row. `kern.consmute` mutes the console and changes
nothing else.

| the console | lines printed | one took | a processor stood still for | the look at the rings was late by | stalls |
|---|---|---|---|---|---|
| as delivered | 29 | 37.3 ms | 127.8 ms | 174.5 ms | 19 |
| muted | 30 | 0.0 ms | 1.1 ms | 11.1 ms | 4 |
| as delivered | 30 | 37.4 ms | 127.9 ms | 169.6 ms | 14 |
| muted | 29 | 0.0 ms | 1.2 ms | 14.7 ms | 4 |

![The XGS 3300 under load, 30 seconds a row: with the console as delivered one line a second takes 37 milliseconds, a processor stands still for 128 and the rings stall 19 and 14 times; with the console muted the line takes none and they stall 4 times](../images/measurements/console-line-2026-12-28/3300.png)

In four minutes of the same load the driver stood in that line 238 times, and the threads of the rings waited for the lock
1,891 times, 37.4 milliseconds in the middle. With the console muted they waited four times in 88 seconds. The firmware
stopped the processors not once in that time.

## What the driver does now

- The ordinary end of a connection is counted (`dev.octep.0.dp.flow_closing`) and not said at all.
- What the driver has to say again and again while traffic runs is said once a minute at most, to the system log and not
  to the console.

The same load with that driver, the console as delivered, 30 seconds a row:

| | lines printed | a processor stood still for | the look at the rings was late by | stalls |
|---|---|---|---|---|
| first | 0 | 1.1 ms | 10.5 ms | 3 |
| second | 0 | 1.1 ms | 11.0 ms | 2 |
| third | 0 | 1.1 ms | 21.0 ms | 4 |

In these 97 seconds 962 connections that ended were counted, and the driver wrote one line to the system log.

In the soak's half hour, the whole of that load for thirty minutes, the rings stalled 310 times with the changed driver.
In the five half hours of 26 and 27 December, with drivers that wrote the line, it was 1,491 to 1,783 times.

![The XGS 3300 under the same load with the changed driver and the console as delivered: no line printed, no processor still for more than 1.1 milliseconds, 3, 2 and 4 stalls in 30 seconds](../images/measurements/console-line-2026-12-28/3300-changed.png)

## What it settles, and what not

- On a busy XGS 2100 to 3300 with v0.2.0-alpha.5 everything the host carries waits up to 38 milliseconds once a second.
  What runs in hardware does not.
- About one stall in ten seconds is left under this load, with the console muted or with the changed driver. Its cause
  is not this line, and is not known.
- The driver of the XGS 87 to 138 has no such line: it said nothing again and again under the same load on an XGS 136.
