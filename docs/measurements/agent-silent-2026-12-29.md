<!-- reviewed: 2026-12-29 -->
# A network agent that answers nothing, on the XGS 136, 2026-12-29

The network agent is the program on the coprocessor that brings the front ports up. Issue
[#1503](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1503) asked what an appliance of the XGS 87 to 138 does with
an agent that is there and answers nothing. **With the driver of v0.2.0-alpha.5 the start took 29 minutes. At its end
the ports were dark for good, though the agent had come back by then, and XGS: Boot Records called the start passed.**
With this change the start takes a minute and a half and is called failed, with the reason, and the ports come up by
themselves a few seconds after the agent answers.

No appliance has been seen with such an agent. What is known to happen is one that never comes
([#1297](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1297)).

## How it was made

One XGS 136 with OPNsense 26.7.11 and vendor version 21 on the coprocessor. The agent's program was stopped there by a
signal, and let go on later by another. For a start it has to be stopped before the driver asks it anything, so both
drivers were built with one addition for these trials: they wait before their first request until they are told to go
on. The healthy starts were made with the drivers as they are.

## Measured

| | the driver as it was | the driver as it is now |
|---|---|---|
| a start, the agent silent: by the appliance's own record | 1,756.0 s | 99.0 s and 98.7 s |
| the same: what the record says | passed | failed, "no front port is up: the network agent has not answered ..." |
| the same: after the agent answers again | no port up in the 300 s watched, and none asked for again | 14 of 14 ports up, 3 and 4 s after its first answer |
| a start with an agent that answers | 77.2 s | 77.5 s |
| `ifconfig npup1 promisc`, the agent silent | 51 s; begun during the start, 1,640 s | at once |
| a recovery in place, the agent silent after it | "taken up in place in 537 s", with no port up | over after 223 s: "the network agent has not come, or answers nothing; no front port works" |
| the driver unloaded, the agent silent | 447 s | 3 s |

![The XGS 136's own records: with the driver as it was a start of 1,756 seconds that is called passed and ends with 0 of 14 ports up; with the driver as it is now one of 98.7 seconds that is called failed with the reason, and 14 of 14 ports up three seconds after the agent answered; healthy starts of 77.2 and 77.5 seconds](../images/measurements/agent-silent-2026-12-29/136.png)

The first of the two starts with the new driver was called passed as well: the driver had said why the ports were dark,
and nothing the record looks at had. The start hook `07-npuep` says it since, and the second start is with it.

A recovery that ends with no front port, as the one above, restarts the appliance when the project's own check began it.
This one was begun by hand, and then it only says so. The ports were up a second after the agent went on.

## What an owner sees

- `install/verify.sh` says that no front port is up, that the agent answers nothing, and that the driver goes on asking.
  Before, it said "all 14 ports were commanded up" during such a start: it had found the line of the start before.
- XGS: Overview has "Port control ready" on *no* for as long. It went to *yes* at the end of the 29 minutes.
- An agent that stops later, with the ports up: they go on, and a link that comes or goes is not seen until it answers.
  Overview and `verify.sh` say so.

## What this does not settle

- ~~Nothing resets the coprocessor by itself at a start. Whether it should is open in #1503.~~ Corrected 2026-12-30: five
  minutes without a front port have it taken up again in place, and the appliance restarted where that does not help
  ([what is done](../octep/appliance-defaults.md)).
- After such a start the ports keep the addresses they were made with until the next one, since OPNsense has set itself
  up with them by then.
- An agent that comes only after the wait for it, and one that refuses every port, were tried in `tools/test-agent-silent.py`
  alone. So was every other model of this family.
