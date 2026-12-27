<!-- reviewed: 2026-12-27 -->
# The recovery stood in the driver's unload

Found on an XGS 136, 2026-12-26 and 27.
[Issue 1487](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1487): when the coprocessor stops
answering, its recovery has the front ports back in about forty seconds. With connections in hardware it
took minutes, and every front port was down for all of them: the unload went on asking the coprocessor
about each connection after the driver had taken it as gone.

## What was seen

The recovery resets the coprocessor, unloads the driver and loads it again (`scripts/xgs/recover.sh`).
On 2026-12-26 the ports were back after 244 seconds, most of them spent in the unload, and all the while
the serial console wrote two lines by turns:

    npuep0: rpc: command 38 completed without an answer - descriptor_done clear
    npuep0: rpc: command 16 completed without an answer - descriptor_done clear

The next day the fast path was stopped on purpose, with downloads from a FreeBSD machine standing in
hardware, and v0.2.0-alpha.5's driver:

| connections in hardware | the unload | front ports back after | the whole recovery |
|---|---|---|---|
| none, four times | 2 s | 41 to 44 s | 90 to 92 s |
| 411 | 65 s | 92 s | 145 s |
| 1,000, twice | 113 and 121 s | 139 and 145 s | 187 and 194 s |
| 1,615, the day before | 215 s | 244 s | not read |

## Why

- **A coprocessor taken as gone answers all ones.** Every read of the driver does so without touching the
  device, so that a reset part-way through cannot stop the host
  ([768](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/768)).
- **All ones read as a command that is done.** `npurpc_command` waits for the done index to pass what it
  has posted, and all ones have passed it. It found no answer in its buffer and said so on the console.
- **An unload asks about every connection.** `npuflow_detach` takes each one back: it is reclaimed, and
  where the fast path checks its TCP window its entry is read first, so that pf gets the numbers the fast
  path had last. For 1,000 connections the console carried 1,354 such lines.
- **The console is the slow part.** A line goes out at 38,400 baud and is drawn on the screen beside it:
  about 12 of them a second. No wait of the driver's own is in it.

While a kernel module is being unloaded a program that asks for an interface that is not there waits for
the unload too, and nothing ends that wait: `ifconfig mvmgmt0` stood for 57 seconds with 411 connections.
The fan-control service asks that way for a temperature, and its own watchdog ended it for the silence
([os-fanctl 84](https://github.com/AbdelmonemAwad/os-fanctl/issues/84)).

## The change

In `contrib/npuep/npurpc.c`, `npurpc_command` and `npurpc_post` ask nothing of a coprocessor that is taken
as gone. They answer that there is no channel, as they do before the channel is open, and every caller has
a way for that already. `octep`, the driver of the XGS 2100 to 3300, has done the same since 768.

`tools/test-gone-asks-nothing.py` compiles the functions against a device of its own and plays the unload
of 1,615 connections. With the driver as it was one of its five tests fails: 3,230 lines.

## After it

The same XGS 136, the same 1,000 downloads:

| | v0.2.0-alpha.5's driver | mended |
|---|---|---|
| the unload | 113 and 121 s | 1 s |
| front ports back after | 139 and 145 s | 41 s |
| the whole recovery | 187 and 194 s | 91 s |

![XGS 136, three recoveries with 1,000 downloads in hardware: with v0.2.0-alpha.5's driver the unload took 113 and 121 s and the front ports were back after 139 and 145 s; with the driver mended 1 s and 41 s. The fan-control service was ended by its watchdog in the first and went on in the other two](../images/measurements/gone-quick-2026-12-27/01-136-three-recoveries.png)

The unload says once how many connections it took back unasked, and nothing for each.

## What it does not settle

- **The numbers pf is not given.** A connection taken back from a coprocessor that is gone stays sloppy in
  pf, as before: there is nobody left to ask for its window.
- **The other models of the family.** The XGS 87, 107, 116 and 126 run the same driver, and it was not
  tried on one.

## The lesson

- **A guard in the lowest helper makes each read safe. It does not make the loops above it short.** They
  have to know too.
- **A line on the console is a wait.** What is said once for each connection is said a thousand times on a
  busy appliance.
