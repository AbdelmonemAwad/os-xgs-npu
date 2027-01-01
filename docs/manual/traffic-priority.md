<!-- reviewed: 2027-01-01 -->
# XGS: Traffic Priority

A telephone call goes before a download. You say which traffic is important, and it does not wait any more when the
line is full.

This page belongs to the plugin **os-trafficpriority**. Install it from the **Plugins** tab of
[XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Traffic Priority** in the menu |
| What it does | Marks the connections you name. On an XGS 3300 the first two marks get a lane of their own in the switch |
| What it changes | The mark on the packets. Nothing is blocked. On an XGS 3300, while a class has a lane, the marks of all other IPv4 connections are set to 0, those your own devices have set as well |
| When to open it | Calls break up, or games stutter, while somebody downloads |
| On other models | The mark is set. The lanes in the switch are not there yet |

## What a mark is

Every packet carries a small number, the **DSCP**. A switch, a Wi-Fi access point or your provider can read it and let
the packet go first. It costs nothing, and it helps only where somebody looks at it. *EF (46)* is the usual one for
voice.

## Let calls go first

![The Classes tab: six classes, each with its traffic and its mark](../images/manual/traffic-priority/classes.webp)

| | | |
| --- | --- | --- |
| 1 | **Sequence** | The order. The first two marks get the lanes in the switch |
| 2 | **Source**, **Destination port** | Whose traffic it is, and which |
| 3 | **Set DSCP** | The mark it gets |

1. On the **General** tab tick **Enabled**.
2. On the **Classes** tab press **+**, and call it *Voice calls*.
3. **Interfaces**: LAN. **Protocol**: UDP. **Destination port**: the ports the voice itself uses, for example
   *10000-20000*. Your telephone provider, or the telephone's settings, name them. 5060 alone marks only how a call is
   set up, and not the voice.
4. **Set DSCP**: EF (46). Save.
5. Press **Apply**, and make a new call. A call that is already going on keeps its old mark.

Instead of a port you can choose **Applications**, for example a meeting program, if [Application
Control](application-control.md) is installed, and the program is chosen there under **Application tables**. The first
call to a new server is not marked yet, the next ones are. Or choose **Groups and users**, with [User
Identity](user-identity.md).

## Does it work?

![The Applied tab: for each class its connections now, and its lane in the switch](../images/manual/traffic-priority/applied.webp)

| | | |
| --- | --- | --- |
| 1 | **In pf** | The rule is there |
| 2 | **Matched now** | How many connections it has caught. Make a call: it has to grow |
| 3 | **Switch queue** | *queue 7, strict* goes before everything else |

## A warning about the lanes

A class in *strict* takes as much as it wants, up to the whole port. So never put a download or a backup there. If a
class can become large, give both classes with a lane a **Minimum** in percent, together 100 at the most: then each has
its share, and the rest is left for the others. One with a minimum beside one without is refused: switch one of the two
off while you enter them, and then on again.

## When something is wrong

| You see | What to do |
| --- | --- |
| **Matched now** stays 0 | The class does not fit the traffic. Take away one condition after the other, until it counts |
| *pf only: the switch takes two DSCPs* | Two others come first. Give the important ones the smallest **Sequence** |
| Calls break up all the same | The line to your provider is the narrow place, not the switch. Limit downloads in **Firewall: Shaper** a little below what your line can do |
| IPv6 has become slower | A marked IPv6 connection is carried by the processor, not in hardware. Keep the class at IPv4 |

## More

- [Quotas](quotas.md): how much, instead of how fast
- [os-trafficpriority](https://github.com/AbdelmonemAwad/os-trafficpriority): the lanes in the switch, and what was
  measured
