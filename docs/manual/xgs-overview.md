<!-- reviewed: 2027-01-02 -->
# XGS: Overview

Open this page first. One look tells you whether the coprocessor behind the front ports is there, how the
appliance itself is doing, and how much of its traffic runs in hardware. Further down it says why the rest
does not.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Overview**, the first entry under **XGS** in the menu |
| What it shows | The front ports and their links, the coprocessor, temperatures, fans and power supplies, and what runs in hardware |
| What it changes | Nothing by itself. It has few buttons, and each is explained below |
| When to open it | After an update or a reboot, when a port is dark, when something is slow |
| How fresh it is | Read as the page opens. The round arrow beside **Coprocessor link** reads it again |

## Is everything all right? Half a minute

### 1. Look at the front panel

The ports stand in the order they have on the appliance. A green light is a link. A grey one is none: no
cable, the other end is off, or the port is. Rest the pointer on a port for its name, what it is assigned
to and its speed; press it and [XGS: Ports](xgs-ports.md) opens.

### 2. Look at the edge of each card

Green is as it should be. Amber wants a look, red wants to be acted on, and grey is switched off or has
nothing to judge.

![The top of the Overview: the front panel drawn port by port, a green light where there is a link, and the cards under it with their numbers](../images/manual/xgs-overview/cards.webp)

| | | |
| --- | --- | --- |
| 1 | **Coprocessor** | *attached, link up*: the driver and the coprocessor work together |
| 2 | **Appliance health** | *Normal*, or the first thing that is not: a power supply, a fan. Two temperatures under it |
| 3 | **Hardware offloading** | Whether the coprocessor may carry connections, and whether they are given to it automatically |
| 4 | **Fast path share** | How much of the traffic it carried alone: [how much runs in hardware](#how-much-runs-in-hardware) |
| 5 | **IPsec engine** | How many tunnel associations it encrypts. *Off*: the firewall's own processor does |
| 6 | **Front ports** | How many have a link, of how many there are |
| 7 | **Switch chip** | *Jumbo frames* or *Follows the MTU*: frames larger than 1,500 bytes pass the ports behind the switch |
| 8 | **Last restart** | Why the appliance started last, and when |
| 9 | **Memory errors (ECC)** | Of the coprocessor's memory: how many it corrected, and how many it could not |

On a model this project could not try itself, one more card says so in amber: **This model**, *untested*. It is no
fault, and there is nothing to do about it.

### 3. Read one line

Under the cards, **Fast path** says *answering*, and how long the answer took. Every frame of the front ports
goes through the fast path, so this is the line to read when nothing passes. The firewall asks it every five
seconds.

![The Coprocessor link table: the board, the driver, the coprocessor's own Linux, and the fast path answering](../images/manual/xgs-overview/link.webp)

| | | |
| --- | --- | --- |
| 1 | **Driver**, **Handshake** | *completed* is what the handshake should read |
| 2 | **Its own Linux** | The coprocessor is a computer of its own: up for how long, how busy, how much memory is free. Read every five minutes |
| 3 | **Fast path** | *answering*. Amber when an answer is late, red when it is taken as stopped |
| 4 | The round arrow | Reads the whole page again |

## How much runs in hardware

A connection begins in the firewall, where your rules decide on it. Then the coprocessor carries it alone, and
the firewall's processor has nothing more to do for it. **Fast path share** is the part of all frames that went
this way, of those that arrived on the front ports since the driver started.

A low share is no fault by itself. What is meant for the firewall - its web pages, its DNS - always counts on
the other side, and so do the first frames of every connection.

![The table of what the coprocessor forwarded, what it handed over, and each reason for which a connection stayed with the firewall](../images/manual/xgs-overview/fastpath.webp)

| | | |
| --- | --- | --- |
| 1 | **Frames the coprocessor forwarded itself** | The hardware's part, with its bar |
| 2 | **Frames handed to this firewall** | The rest |
| 3 | The reasons | One row for each, with how often it came up. The small name in it is the driver's own counter |

After 1.0.0-beta.2 two rows more stand between them while the Intrusion Detection is on in IPS mode:

- **Frames handed to the Intrusion Detection**: what it was given of the connections it inspects on their way through
  the coprocessor. The row is there while *Inspect, then hardware* is on.
- **Lost in front of the Intrusion Detection, because it was late**: what came faster than it was read, and where. It
  belongs at 0. A few after a busy moment do no harm to a download, which asks for them again; a call misses them.
  Where the number grows day after day, this firewall's processor has too much to inspect: take a port out of the
  inspection that need not be inspected, or rulesets you have no use for.

A reason that stays at 0 needs no thought. For the others:

| The row says | Why it stays | If you want it in hardware |
| --- | --- | --- |
| Never offloaded, as set on XGS: Settings | It is on your own list | Take it off the list, on the Acceleration tab of **XGS: Settings** |
| On a port in netmap mode | The Intrusion Detection in IPS mode, or Zenarmor, reads that port and has to see every frame | Leave the port out of the inspection, if it need not be inspected |
| Inspected, on a port in netmap mode | The same: what goes through that port is inspected to its end | The same |
| Handed to the Intrusion Detection by a firewall rule (Divert-to) | The rule wants all of it inspected, and that is done on the firewall | Take *Divert-to* out of the rule, if this need not be inspected |
| IPv6 that pf translates | The coprocessor carries IPv6 only as it is | IPv6 seldom needs a translation: route it |
| Source and destination both translated | NAT reflection rewrites both ends | Give the name its inside address in your own DNS, and the reflection is not needed |
| Out of a PPP link | The firewall itself puts the PPPoE header on | Nothing to set |
| Covered by an IPsec policy | It goes into a tunnel, and that tunnel is not in hardware | [XGS: IPsec](xgs-ipsec.md) says why the tunnel is not |
| Bridged, and not a pair the coprocessor can bridge | Broadcasts, or two ports that are not in one bridge | Nothing to set |
| On a VLAN the coprocessor does not carry | The VLAN is in a bridge, or made on a LAGG or on a bridge, or there are more than the 64 it has room for | Make the VLAN on a front port itself, if it need not be in a bridge or on a LAGG |
| A DSCP mark the coprocessor cannot write | A rule of yours marks IPv6, or what goes into a tunnel | Take the mark off that rule, if nothing needs it |
| The flow table was full | More connections at once than it has room for | **Flow table size** on the Hardware tab of **XGS: Settings**, and then a reboot. 0 is all that the board and the firewall's memory allow |
| The next-hop table was full | More neighbours at once than it has room for | Nothing to set |
| Given back soon after it was made, held a while | It left the hardware at once, so the driver waits before it tries again | Nothing to set |
| Refused by the coprocessor | It said no | A number that keeps growing is a fault: [report it](xgs-problem-reports.md) |

## The rest of the Status tab

**Appliance health** has each temperature, fan and power supply on a row of its own. *not good or absent* beside
the external supply is right on an appliance with one supply.

**This board's limits** says how much the board can hold and how much of it is in use now: connections, next
hops, and IPsec associations. **Connections made at most** is how many it puts in hardware in one second.

**Control facility** is how the firewall gives the coprocessor its orders. Both lines say *yes*, and **Port
command timeouts** stays at 0.

## The Datapath counters tab

![The Datapath counters tab: the driver's counters with what each counts, and the coprocessor's own under them](../images/manual/xgs-overview/counters.webp)

| | | |
| --- | --- | --- |
| 1 | The upper table | What the driver counted since it started, and in words what each number is |
| 2 | **Fast-path counters** | What the coprocessor counted itself. Only those above 0 are listed |
| 3 | **Read now** | Asks for them again |
| 4 | **Clear** | Sets them to zero, after a question. They are only counts: traffic does not notice |

To find where frames are lost: press **Clear**, let the trouble happen, press **Read now**. What has *DROP* in
its name and grows is where to look.

## The Coprocessor tab

![The Coprocessor tab: eight cards for its software, memory and watchdog, then its software, its chips and its eMMC](../images/manual/xgs-overview/coprocessor.webp)

| | | |
| --- | --- | --- |
| 1 | The cards | What it runs, on which chip, from which copy of its system, and whether its watchdog and its memory are well |
| 2 | **Read now** | Reads all of it again. The time of the last reading stands at the foot of the tab |
| 3 | **Read closed partitions** | Looks into the partitions that are not in use, for reading only and for a moment |
| 4 | **Chips** | Each chip on the board, and how its name is known |
| 5 | **eMMC** | The coprocessor's own disk: two copies of its system, of which one runs |

Nothing on this tab changes the coprocessor.

## The Graphs tab

![The Graphs tab: the coprocessor's load, its memory in use and the connections in hardware over seven days](../images/manual/xgs-overview/graphs.webp)

Load, memory in use and connections in hardware: a point every five minutes, kept for seven days. A gap is a
time without a reading, such as a reboot.

## The Technical details tab

The numbers behind the other tabs, for a report or for somebody who helps you. There is nothing on it to judge.

## A notice at the top

A box above the front panel is there when it has something to say, and gone when it has not. Blue tells or asks,
amber warns.

![The box with the recommended settings: what differs on this appliance, and the two ways to answer](../images/manual/xgs-overview/recommended.webp)

| It says | What it means | What you can do |
| --- | --- | --- |
| The recommended settings are on in new installs | This appliance was set up before, and keeps what it saved. The list names what differs | **Apply recommended** turns on exactly what is listed, and says what waits for a reboot. Or choose each one on **XGS: Settings** |
| Nothing leaves this appliance unless you choose | The one question about problem reports. It is asked once | **Send reports and count this appliance**, or **Keep everything here**. Both can be changed later on [XGS: Problem Reports](xgs-problem-reports.md) |
| Connections run on this firewall | Offloading, or the automatic part of it, is switched off | The link opens the Acceleration tab, where both are |
| The Intrusion Detection does not see what the coprocessor carries | Suricata sees how a connection begins, and nothing after it | The box names the ways out: inspect first and offload then, or keep with the firewall what has to be seen whole |
| Intrusion Detection cuts large frames on these ports | A port that is inspected has an MTU larger than its reader can take | Set the MTU of the ports it names to 1500 |
| The eMMC that holds the system is near the end of its estimated life, or at it | The disk inside the appliance wears out as it is written to. **System disk**, on the Status tab, says how far it is | Keep a copy of the configuration off the appliance, and think of its replacement in time |

## When something is wrong

| The page shows | What it means | What to do |
| --- | --- | --- |
| Coprocessor: *not attached* | The driver did not find it, and there are no front ports | Reboot once. If it stays, send the report that waits on [XGS: Problem Reports](xgs-problem-reports.md) |
| *its fast path is not answering* | Nothing passes the front ports | Wait five minutes, and leave the power on: it is taken up again by itself, and where that does not help the appliance restarts. An XGS 87, 107 or 138 restarts at once. **When the fast path stops**, on the Hardware tab of **XGS: Settings**, can say otherwise |
| Front ports 0, in amber | No port has a link | Look at the cables and at the other end, then at [XGS: Ports](xgs-ports.md) |
| Internal supply: *not good*, in red | The power supply inside reports a fault | Keep a backup of the configuration at hand, and have the supply looked at |
| A fan *under speed*, in amber | It turns slower than the board asks | Clean it, or replace it. [XGS: Fan Control](fan-control.md) shows its history |
| Last restart, in amber or red | A failed boot, the watchdog, overheating or a hardware error. *the power button* and *the reset pin* are amber too: somebody pressed a button | Once can be chance. Twice, and nobody pressed anything, is a reason to look at the heat, the supply and the memory |
| Memory errors: the second number above 0 | The coprocessor's memory had an error it could not correct | Reboot. If it comes back, the memory is failing |

## Questions

**Everything works, and the share says 0.0 %. Why?** Offloading, or its automatic part, is switched off: a blue box
at the top says so then. Or nothing went from one front port to another since the driver started. Traffic that ends
on the firewall does not count as hardware.

**The coprocessor's load is as high as its number of cores. Is it too busy?** No. Its fast path keeps those
cores awake all the time, with traffic or without.

**A connection in hardware shows few bytes in the firewall's own list of sessions.** The coprocessor carries it,
so the firewall does not see its frames. **Count hardware traffic in pf** on **XGS: Settings** adds them.

**The disk is nearly full. What now?** OPNsense says so itself, in a message behind the circle at the top right, when
only a few gigabytes are left. Make room then: **Reset Log Files**, on **System: Settings: Logging**, empties the logs,
and on **System: Snapshots** you delete those you no longer need. Do not wait for the last byte, and do not restart the
appliance before there is room. With nothing left OPNsense takes no sign-in any more, and after a restart it comes up
without its network, on every port. Until there is room the appliance does not restart by itself for a fast path that
has stopped.

**Is there a short form for the dashboard?** Yes: four widgets, for the coprocessor, the connections in hardware,
the tunnels and the ports. Add them on **Lobby: Dashboard**.

## More

- [XGS: Settings](xgs-settings.md): everything that can be switched on this page's subjects
- [The pages, one by one](../guide/the-pages.md#xgs-overview): how this page came to be as it is
- [What the coprocessor does not carry](../guide/limitations.md)
