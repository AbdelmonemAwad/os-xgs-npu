<!-- reviewed: 2026-12-29 -->
# The switch read beside the coprocessor's own programs, 2026-12-29

Issue [#1504](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1504). `contrib/mvsw` is this project's tool for the
appliance's switch chip. It runs on the coprocessor, where the network agent and other programs use the same chip all
the time, through the same two registers. The coprocessor's programs take turns; the tool did not. **So one value in
twelve that it read on the XGS 136 was the answer to somebody else's question, and the agent, handed an answer meant for
the tool, took a port without a cable for one that is up.** Now the tool takes turns with them, and neither happened
again. Every release that has the tool is as the first column says.

## Measured

One register of the switch that never changes, the chip's own number, read 3,000 times by the tool as it was and then
3,000 times by the tool as it is now, round after round. The coprocessor's programs went about their work meanwhile.
OPNsense 26.7.11 on both appliances; vendor version 21 on the coprocessor of the XGS 136, 22 on the XGS 3300's.

| | the tool as it was | the tool as it is now |
|---|---|---|
| XGS 136, six rounds: wrong values | 1,403 of 18,000 | 0 of 18,000 |
| the same: a port that changed | Port4 and Port5, which have no cable, "up" for ten seconds, and Port5 once more for two | none |
| the same: 3,000 reads took | 3.5 to 3.8 s | 3.7 s |
| XGS 3300, six rounds: wrong values | 9 of 18,000 | 0 of 18,000 |
| the same: 3,000 reads took | 5.8 to 6.8 s | 8.0 to 8.3 s |

![The XGS 136: in six rounds of 3,000 reads each the tool as it was read 1,403 of 18,000 values wrong and the tool as it is now none; eight lines about a link came meanwhile with the first and none with the second](../images/measurements/switch-bus-2026-12-29/136.png)

![The XGS 3300: 9 of 18,000 values wrong with the tool as it was, none with the tool as it is now; and after 120 runs killed outright while they had a turn, each next run read right, 1.3 seconds later at the most](../images/measurements/switch-bus-2026-12-29/3300.png)

The runs before that on the same morning, with builds before the last one, went the same way. The XGS 136, 07:36 to
09:44 UTC: 4,283 of 51,000 wrong with the tool as it was and none of 51,000 with turns. The XGS 3300: 33 of 72,000 and
none of 72,000.

What was seen of Port4 and Port5 is what [#1240](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1240) is about.
Mostly the agent put itself right within ten seconds. **Once it did not: after the run that ended at 09:44 the two ports
without a cable stayed "up" for fourteen and a half minutes.** On 2026-11-30 it was four and a half minutes, with a port
that has a cable, and three with an empty one.

## How long a turn lasts

The state of each turn, read without a pause for eleven minutes on each appliance, 09:43 to 09:54 UTC, beside the
coprocessor's programs and, on the XGS 3300, two of this project's own looks at the ports' counters:

| | XGS 136 | XGS 3300 |
|---|---|---|
| turns for one access | 62,715, the longest 50 ms | 219, the longest 20 ms |
| for a page of the PHYs' | 106, the longest 7 ms | none |
| for the counters | none | 2,444, the longest 5 ms |

![Eleven minutes on each appliance: on the XGS 136 62,715 turns for an access, the longest 49.5 ms, on the XGS 3300 219, the longest 20.1 ms; the reading program itself was away for 25.1 and 39.7 ms at the most](../images/measurements/switch-bus-2026-12-29/turns.png)

The reading program was itself off the processor for up to 25 and 40 ms at a time; those times are left out. So nobody
has a turn for anything like a second. That is what the next part rests on.

## A run that is killed

Most of the coprocessor's programs wait for their turn without end. A tool that goes away with a turn would stop them
all, and the network agent would answer the host no more. With two earlier forms of this change that happened on the
XGS 3300, for some minutes, until the turn was given back by hand or by the next run. So the last form was killed on
purpose, while it had the turn of the counters or was about to take it: the child that does the work, the run that waits
for it, and both.

| killed outright, forty times each | its child | the run | both |
|---|---|---|---|
| XGS 136: the next run read wrong | 0 | 0 | 0 |
| the same: it took at most | 80 ms | 71 ms | 1.3 s |
| XGS 3300: the next run read wrong | 0 | 0 | 0 |
| the same: it took at most | 169 ms | 68 ms | 1.3 s |

The network agent answered every request of the host meanwhile, on both.

Where both were killed, the next run gives back a turn that has stayed taken for 1.2 seconds, and not at once: a run
killed just after it gave its turn back leaves the note of it alone, and that turn can be another program's by then.

## A turn that a program of the coprocessor's has left

The coprocessor's own programs leave their turn taken in the same way, and nobody there gives it back
([#1534](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1534)). Its reader of the PHYs' temperatures was ended by
SIGTERM a few milliseconds after its start, again and again, until a turn stayed taken. That took 1 to 20 runs. Two
things were seen then, the same on both appliances:

- **the turn for an access left taken:** the network agent answered no request of the host's any more. Traffic went on.
  Sometimes the turn came free by itself after a while;
- **the turn for the PHYs left taken, alone:** the agent answered, and nothing said that anything was wrong. But every
  program that read a PHY's temperature stayed on the coprocessor for good. With Fan Control on the XGS 136 that is
  one more a minute: five of them after five minutes. They all ended once the turn was given back by hand.

Now the host has such turns given back. The switch tool does it (`turns mend`), and gives back only what stays taken
for ten seconds without a break. `turns.py` asks for it by the second minute of an agent that answers nothing, and
every ten minutes otherwise. In these rounds the look of every ten minutes was made due at the next minute.

| | XGS 136 | XGS 3300 |
|---|---|---|
| rounds | 8 | 8 |
| left taken at first | both turns in 7, the PHYs' alone in 1 | both turns in 8 |
| the access's came free by itself | in 1 of the 7 | in 2 of the 8 |
| all turns free again after | 27 to 80 s | 26 to 79 s |
| said in the project's log | each time | each time |
| the appliance restarted | never | never |

![The XGS 136, three rounds: a turn for an access and the PHYs' turn stay taken, are free again after 72, 52 and 51 seconds, and the project's log says what was given back](../images/measurements/switch-bus-2026-12-29/left-136.png)

![The XGS 3300, three rounds: all turns are free again after 30, 68 and 27 seconds, and the project's log says what was given back](../images/measurements/switch-bus-2026-12-29/left-3300.png)

In use, a turn of the PHYs' alone is given back within about eleven minutes, and the turn that an agent waits for
within two and a half. In the first ten minutes after the coprocessor's start nothing is given back: how long its programs have
a turn while they set the ports up has not been measured.

### A command that is cut short on the coprocessor's console

`npu-run.sh` ends such a command with Ctrl-C when its seconds are over. It has the switch tool look for a turn it may
have left, right after. The same reader, over and over, ended at a limit of one second:

| | XGS 136 | XGS 3300 |
|---|---|---|
| commands ended | 12 | 20 |
| a turn left taken | 4 | 2 |
| free again after | 9 to 19 s | 17 s, both times |

That trial showed another fault. A session that found a root shell open on the console, as one leaves it whose logout
the console lost, typed nothing at its end. The command that was not through went on and held the console, and no later
caller found a prompt. Every release up to 0.2.0-alpha.5 does this. Eight times each, in turn:

![The XGS 3300 with a root shell left open on the coprocessor's console, eight rounds: after a command was ended at its limit the next caller was not answered with the script of 0.2.0-alpha.5, the watch's second ask freed the console each time in nine or ten seconds, and with the script as it is now the next caller was answered in three or four seconds each time](../images/measurements/switch-bus-2026-12-29/console.png)

The second column is how the watch over the coprocessor frees such a console: it asks again after a Ctrl-C. Until then
it sent one. In one of seven earlier rounds the console lost it, and the command went on. Now it sends three.

## What an owner gets

- `switch.sh` and `switch_qos.py`, and os-trafficpriority's page through it, see to it before they ask the switch that
  the tool on the coprocessor is the one the host carries. Otherwise the next start of the appliance does.
- On the XGS 87 to 138 nothing ran the tool by itself. `switch.sh` run by hand no longer disturbs the ports there. The
  look of every ten minutes puts the tool on the coprocessor there too, the first time.
- A turn that a program of the coprocessor's has left is given back, and a notice in the project's log says so. Nothing
  has to be done for it.

## What this does not settle

- The turns are those of single accesses, of a PHY's page and of the counters. A longer sequence, such as an entry of the
  TCAM, is many accesses, each with its turn; between them the agent can use the same engine. The scripts read back what
  they have written, as before.
- A program that is alive and has a turn for more than ten seconds has it given back too. When it gives it back itself,
  there is one too many, and a second look forty seconds later takes that away. None was seen to have one for longer
  than 50 ms.
- Tried on one XGS 136 and one XGS 3300. Vendor version 23 has not been tried, nor another model.
