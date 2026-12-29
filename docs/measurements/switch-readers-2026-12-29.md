<!-- reviewed: 2026-12-29 -->
# The switch's queues read and set at the same moment, 2026-12-29

Issue [#1530](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1530). os-trafficpriority puts a class into a queue
of the XGS 3300's switch with this project's tool, `src/opnsense/scripts/xgs/switch_qos.py`, and its page asks the same
tool, each time the page is drawn, whether the switch still holds what Apply set. **Two of these questions at the same
moment answered now and then that the switch had changed, when nothing had; and an Apply with such a question beside it
was refused most of the time, and put back.** Now a run waits for the one before it, and neither happens. Every release
that has the tool, v0.2.0-alpha.1 to v0.2.0-alpha.5, is as the first column says.

## Why

An entry of the switch's TCAM is read by an operation that loads its words into the data registers through which it is
also written, and a queue's setting is read by writing its pointer into the register that sets it. So a reading writes
as well. The tool took a lock for what sets and puts back, and none for `check` and `show`. A second run came between
the first one's operation and its registers, and one took the other's words for its own.

## Measured

The second XGS 3300, vendor version 22, OPNsense 26.7.11, with two classes in the switch: DSCP 46 to queue 7 in entry 3,
DSCP 34 to queue 6 in entry 255. Nothing else wrote to the switch.

| | the tool as it was | the tool as it is now |
|---|---|---|
| three `check` at once, six times: answers that said the switch had changed | 8 of 18 | 0 of 18 |
| an Apply with one `check` after another beside it, six times: both entries set | 1 | 6 |
| the same: refused and put back | 5 | 0 |

![The XGS 3300: with the tool as it was, 8 of 18 answers to three readings at once said that the switch had changed, and five of six Applies with a reading beside them were refused and put back; with the tool as it is now, no answer said so and all six were set](../images/measurements/switch-readers-2026-12-29/3300.png)

A refused Apply said, for example, "not read back as written: entry 255 … a register did not read as written in its own
session, and the entry was flushed there". The tool then put back what it had changed, as it should.

In the hour before, two shorter rounds of ten Applies in all went the same way: one was set with the tool as it was, and
all ten with the tool as it is now. And the page of os-trafficpriority 1.0.5 itself was asked three times at once, six
times over: 10 of 18 answers said that the switch no longer held what Apply had set.

## What is done about it

- Every command that asks the switch takes the lock now, `check` and `show` among them, and `switch.sh`'s `show` and
  `vlan show`. A run waits up to 60 seconds for the one before it.
- `check`, which a page waits for, waits up to 30. After that its `ok` is `null`, not known, and not `false`, which would
  say that the switch had changed.
- os-trafficpriority asks one question at a time by itself from 1.0.6 on, and none while a run sets the switch. An
  appliance that has the plugin's update and not yet this one has a right page too.

## What it costs

One `check` takes about two seconds on the XGS 3300. Three at once take six now, one after another, where they took
four. An Apply with readings beside it takes no longer: with the putting back before it 28 to 30 seconds now, and 33 to
35 before.

## What this does not settle

- The XGS 136's switch is only read by this tool, and `check` asks it nothing. Nothing was measured there.
- `portstats.py` reads the ports' counters every five minutes and for the page *Ports*, without this lock. A count of
  frames that `apply` or `show` reads at that moment goes through the same register and could be wrong once. That was not
  measured; the entries themselves do not go through it.
