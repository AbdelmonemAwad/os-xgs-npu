<!-- reviewed: 2026-12-28 -->
# The management link, the switch's bus and a recovery without the network agent, 2026-12-28

Three changes for the XGS 87 to 138, tried on one XGS 136: the internal link to the coprocessor that
comes back by itself ([1022](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1022)), who may use the
switch's bus ([1240](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1240)), and a recovery that sees
to the coprocessor's network agent, the program that gives the front ports their links
([1297](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1297)). OPNsense 26.7.11, vendor version 21 on
the coprocessor. "Delivered" is v0.2.0-alpha.5's file, "changed" the one of this change.

## The management link

The coprocessor's end of `mvmgmt0` was taken down for six seconds and set up again. With the delivered
driver the watch over the coprocessor (`feeder.py`) was stopped, so that nothing helped; with the changed
one it ran, and it does nothing before 45 seconds of silence. "Answers" is a ping of the coprocessor's
address on that link.

| | delivered (npuep 2d2fa9bd) | changed (npuep 19b89a59) |
|---|---|---|
| its end down and up, once | no answer after 14 s in one run, after 300 s in another | up again one second after it was set up |
| the same ten times in a row, two seconds down | not run | up and answering every time |
| `mvmgmt0` down and up on the host after that | the link came up at once, in both runs | - |
| `mvmgmt0` down and up on the host while the link is up, ten times | not run | answering every time, and nothing written to the link |
| its end left down, the watch running | not run | answering after 56 s: the watch gave it its address again |

So with v0.2.0-alpha.5 a link lost after the boot stays lost until somebody sets the interface down and up
on the host, or restarts the appliance. On 2026-11-04 the down and up
[had not helped](release-check-2026-11-03.md) on the same appliance, after the project's own script had
tried for five minutes; why is not known.

![The XGS 136's own log: with the driver of v0.2.0-alpha.5 the link goes from 0x83 to 0x81 and 0x80 and stays there for 314 seconds, until the host's end is set down and up; with the changed driver it is answered at once and is at 0x83 seven seconds after it went down. Below, one register of the switch read 300 times by each tool, two times: 19 and 17 wrong values by the mvsw tool, none by the coprocessor's own](../images/measurements/coprocessor-agent-2026-12-28/01-management-link.png)

## The switch's bus

One register of the switch read 300 times in a row on the coprocessor, ten rounds by each tool, in turn,
with a ping through Port8 meanwhile and the network agent running. The register does not change by itself.

| read by | reads | wrong values | front ports that changed | ping |
|---|---|---|---|---|
| `contrib/mvsw`, the project's tool | 3,000 | 182 | none | nothing lost |
| the coprocessor's own register tool | 3,000 | none | none | nothing lost |

The wrong values were 0x0000, 0x000f, 0x0249 and 0x0e0f where the register holds 0x2480, most likely
answers to the agent's own questions: the coprocessor's tool takes its turn on the bus, and the project's
does not. No front port was taken for down in these two minutes; on 2026-11-30, with writes among the
reads, one was. The picture above holds a second, shorter run.

`switch-jumbo.sh`, which runs at every boot and after a recovery, read and wrote nothing in any of the
five recoveries below, nor at the boots around them: "the network agent sets each switch port's frame
limit from its MTU - nothing read or written here", and where the agent was missing "the network agent has
not answered - nothing read or written on the switch's bus, which is the agent's".

## A recovery without the agent

The coprocessor's fast path and its watchdog feeder were stopped on purpose, and nothing was done by hand
after that. The agent was made to be missing by a build of the driver for this test alone, which does not
find the agent's window from its next load on: once, or for good. The agent itself ran; what is tried is
what the host does without it. Five of the appliance's front ports have a cable.

| the agent | the scripts | the coprocessor reset | the five ports up, from the stop | the recovery | the appliance |
|---|---|---|---|---|---|
| there | delivered | once | after 107 s | done in 101 s | goes on |
| there | changed | once | after 107 s | done in 101 s | goes on |
| missing once | changed | twice | after 215 s | done in 211 s | goes on |
| missing for good | delivered | once | none in ten minutes | "taken up in place in 117 s" | stays as it is, without a front port |
| missing for good | changed | twice | none | failed, 208 s in | restarts by itself, once; all five up after it |

An ordinary recovery takes as long as before. The fourth row is what happened to an owner's XGS 136 on
2026-12-06: the recovery counted as done, and nothing brought the ports back until the test restarted the
appliance.

In the last row the restart was in the system log, and its reason was not: the recovery's last line, "the
network agent did not come after the second reset either: no front port works", was written in the second
the appliance went down. The restart's own line says the reason since.

![The five recoveries as the XGS 136 wrote them down: with the agent there the ports are up after 107 s with either scripts; missing once, after two resets and 215 s; missing for good, none in ten minutes with the delivered scripts and a recovery "done in 117 s", and a restart of the appliance with the changed ones, after which five ports are up](../images/measurements/coprocessor-agent-2026-12-28/02-recovery.png)

## Not tried

- An XGS 87, 107, 116, 126 or 138; vendor version 22 or 23 on such a coprocessor.
- An agent that is really missing. Why it did not come on 2026-12-06 is not known.
- ~~A boot, not a recovery, without the agent: the appliance is not reset for it, as before
  ([1503](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1503)).~~ Corrected 2026-12-30: such a boot was tried the
  next day ([measured](agent-silent-2026-12-29.md)), and the coprocessor is taken up again for it now.
