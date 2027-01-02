<!-- reviewed: 2027-01-02 -->
# XGS: Settings

Everything about the coprocessor that you can switch, on four tabs. A new install comes with it set the way it is
recommended, and many appliances never need more than one or two of these.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Settings** in the menu |
| What it sets | What runs in hardware, what is inspected or cut, IPsec in the engine, and the appliance's own guards |
| How it is saved | One **Apply** button for all four tabs. Until you press it, nothing has changed |
| What needs a reboot | Only the settings that say so here. All others take effect as you press **Apply** |
| Where each is explained | The small **i** beside a setting opens its own text. **full help**, at the top, opens all of them |

## Change a setting

![The Acceleration tab: the four tabs, the state of the coprocessor now, a setting with its help opened, and the Apply button](../images/manual/xgs-settings/acceleration.webp)

| | | |
| --- | --- | --- |
| 1 | The four tabs | Acceleration, Security, IPsec, Hardware |
| 2 | **Status** | What the coprocessor really does now. It can differ from the switches below until the next boot |
| 3 | The small **i** | What the setting does, when to leave it alone, and when it takes effect |
| 4 | **Apply** | Saves all four tabs. A value that cannot be is refused: its tab opens, with the reason in red under it |

## Which one do I need?

| You want | Set |
| --- | --- |
| A telephone system, a server or a port to stay out of hardware | **Never offloaded**, on Acceleration |
| To see a connection with a packet capture although it is in hardware | **Copies for packet capture**, on Acceleration, for as long as you look |
| Two appliances with High Availability | **Hardware follows the CARP master**, on Acceleration |
| A new entry in a block list to end connections that are already open | **Cut open connections when listed**, on Security |
| The Intrusion Detection to inspect, and most of the traffic to run in hardware all the same | **Inspect, then hardware**, on Security: it is on. Then switch the Intrusion Detection on, with *Netmap (IPS)* as its capture mode. On the ports you choose there, connections stay inspected from end to end and out of hardware, unless **Let rejected TCP segments through** is on, which inspects less |
| The Intrusion Detection to see some connections whole, and no others | Nothing here. Switch the Intrusion Detection on with *Divert (IPS)* as its capture mode, and choose it under *Divert-to* in the firewall rule that lets those connections through. They stay with the firewall's own processor. Version 1.0.0-beta.1 needs [one thing more](#divert-to) |
| The provider's daily disconnection at night, not at noon | **PPPoE: reconnect every day at**, on Hardware |
| A word when a line gets unsteady | **Gateway jitter alert** or **TCP probe**, on Hardware |

## The Acceleration tab

| Setting | What it does | New install |
| --- | --- | --- |
| **Hardware offloading** | Allows the coprocessor to forward connections by itself. The main switch | On |
| **Accelerate connections automatically** | Hands each connection over once your rules have let it through. Without it nothing goes into hardware | On |
| **Hardware follows the CARP master** | With High Availability: the appliance that is not the master empties its hardware, so that it carries nothing any more | Off |
| **Count hardware traffic in pf** | Adds what the coprocessor carried to the firewall's sessions and rules | On |
| **Count hardware traffic on the interfaces** | Adds it to the interfaces, and so to every traffic graph | On |
| **Copies for packet capture** | Shows a packet capture the frames that pass in hardware. Where the coprocessor runs vendor version 22 (the **Coprocessor** tab of [XGS: Updates](xgs-updates.md) says which) it shows only a part of them: a gap is then no loss. Switch it off again afterwards | Off |
| **Never offloaded** | Addresses, networks and ports that always stay with the firewall, one on a line: `192.168.1.10`, `10.0.0.0/8`, `port 5060`. Up to 64 | Empty |
| **Never offloaded: a rule's tag** | The same for whatever a firewall rule marks with this tag (*Set local tag*, in the rule's advanced options) | Empty |
| **Captive Portal clients in hardware** | A guest who has logged in is accelerated as well, and loses it when the session ends. The line below says how each zone stands | On |

## The Security tab

![The Security tab: what is cut, what is inspected, and what is watched](../images/manual/xgs-settings/security.webp)

| Setting | What it does | New install |
| --- | --- | --- |
| **Cut open connections when listed** | Choose block lists here. An address that is added to one loses its open connections within a minute, not only its new ones. *quota_over* and the names that begin with *uid_* are put here by [Quotas](quotas.md) and [User Identity](user-identity.md) themselves: leave them in | Empty |
| **Cut connections by TLS fingerprint** | Ends the connections of a program you know by its JA4 fingerprint, wherever it connects to. Needs the Intrusion Detection's TLS log | Empty |
| **Cut what the IPS drops** | What the Intrusion Detection blocks is ended in hardware too | Off |
| **Cut in hardware** | A connection that is cut is stopped on the coprocessor first, so that the rest of it does not reach the firewall | On |
| **Cut floods by the firewall's own limits** | A sender that breaks a rule's limit for new connections is stopped in hardware too. The limits are those of your rules | On |
| **Inspect, then hardware** | The Intrusion Detection reads the first megabyte of each connection, the coprocessor carries the rest. After a reboot | On |
| **Let rejected TCP segments through** | For connections that hang near their end while they are inspected, and to let those on the Intrusion Detection's own ports go into hardware after the inspected part. It inspects less: leave it off unless you need one of the two | Off |
| **Drop when the inspection stops** | While the Intrusion Detection is not reading, nothing goes into hardware without inspection | On |
| **Inspection threads per port** | More of them inspect faster, and take more of the processor. Empty is one | Empty |
| **Watch for unusual traffic** | Writes in the log, and sends through **XGS: Network Report**, when a computer scans ports or sends far more than it usually does. It never blocks | On |
| **Router advertisements only from allowed senders, on** | For IPv6: the interfaces on which only the routers you list may announce themselves | Empty |
| **Allowed router advertisement senders** | Those routers, by their own IPv6 address, which begins with `fe80::`. With none here, no router may announce itself on those interfaces | Empty |
| **Ready-made service aliases** | Adds thirteen aliases for ports, *XGS_WEB* to *XGS_VPN*, for your own rules | Off |

The settings about inspection do nothing while the Intrusion Detection is off. **Suricata at its own limits**
only tells: it is what the Intrusion Detection does when its memory is full.

## The IPsec tab

![The IPsec tab: the engine, the tunnels' outbound connections, and two settings for the tunnels themselves](../images/manual/xgs-settings/ipsec.webp)

| Setting | What it does | New install |
| --- | --- | --- |
| **IPsec in the coprocessor's engine** | Encryption moves from the firewall's processor to the coprocessor. After a reboot | On |
| **Outbound tunnel flows forwarded by the coprocessor** | What leaves through a tunnel does not pass the firewall any more. After a reboot | On |
| **Keep IPsec's software sessions off ccp** | Only on the XGS 87, 107, 116, 126, 136 and 138. Leave it on | On |
| **Random margin off rekey times** | So that many tunnels do not all renew their keys at the same moment | Empty |
| **Compress what these tunnels carry** | For slow lines, and never together with the engine | Empty |

[XGS: IPsec](xgs-ipsec.md) shows what comes of it.

## The Hardware tab

![The Hardware tab: the flow table, the switch chip, the watchdog, the coprocessor's guards and the line's](../images/manual/xgs-settings/hardware.webp)

| Setting | What it does | New install |
| --- | --- | --- |
| **Receive poll interval**, **Receive budget**, **Receive on the coprocessor's doorbells** | Only on the XGS 87, 107, 116, 126, 136 and 138: how the firewall takes frames from the coprocessor. They are set as measured best. The third takes effect after a reboot | 1, 1024, on |
| **Flow table size** | How many connections hardware can hold. 0 is all that the board has. After a reboot | 0 |
| **Jumbo frames on the switch ports** | Not on the XGS 87, 107, 116, 126, 136 and 138, which need no setting for it: ports behind the switch chip take frames up to 10,240 bytes, from the next boot | On |
| **Hardware watchdog** | If the appliance hangs for two minutes, it restarts by itself | On |
| **When the fast path stops** | What is done when nothing passes the front ports any more. *Take it up again, or restart* helps itself; *Say so, and nothing more* leaves it to you; the others restart the appliance after 2, 5 or 10 minutes | Take it up again, or restart |
| **Memory error alert** | After how many corrected memory errors you are told. 0 is never; an error that could not be corrected is always told. The XGS 87, 107, 116, 126, 136 and 138 do not count them | 10 |
| **PPPoE: reconnect every day at** | A time such as `04:30`. Empty is never | Empty |
| **Gateway jitter alert** | You are told when a gateway's answers vary by more than this many milliseconds | 0, off |
| **TCP probe** | A `host:port` that is tried every minute. Three failures in a row, and you are told | Empty |
| **Assign the ports again** | The next boot assigns the front ports as the very first one did, if none is assigned by then | |

**advanced mode**, at the top, shows one more, **Transmit queues**: how many of them the firewall sends on. Leave it
at 0. A change takes effect after a reboot.

## Questions

**I have changed much, and want the recommended settings back.** Open [XGS: Overview](xgs-overview.md). While one of
the ten main switches differs, a box at its top names it, and **Apply recommended** sets those back. The other
settings are not in it: set them by the column *New install* on this page.

**Does *Apply* interrupt the traffic?** No, with one exception. **Inspect, then hardware**, **Inspection threads per
port** and **Let rejected TCP segments through** restart the Intrusion Detection, and until it reads again the
connections it was inspecting stand still. Change these when it is quiet.

<a id="divert-to"></a>**A rule hands connections to the Intrusion Detection with *Divert-to*, and it sees only
how they begin.** With version 1.0.0-beta.1 such a connection goes into hardware soon after its start like any
other, and what comes later is not inspected. Open the rule, and write a word of your own under *Set local tag* in
its advanced options, such as `inspect`. Write the same word here, on the Acceleration tab, under **Never
offloaded: a rule's tag**, and apply both. The version after it needs no tag for this; one that is there does no harm.

**With the Intrusion Detection on, one upload alone is slower than without it.** What is inspected goes through the
firewall's own processor, and that is slower than the coprocessor. With version 1.0.0-beta.1 it is slower than it has
to be: what is inspected waits up to two milliseconds each way, and one upload alone runs at about half the speed it
has with the version after it. There is nothing to set for that, the update is enough.

**Are these settings in my backup?** Yes. They are a part of OPNsense's configuration, like every other page's.

**Something is wrong since I changed one.** **System: Configuration: History** takes you back to the state before.

## More

- [XGS: Overview](xgs-overview.md): what comes of these settings
- [The pages, one by one](../guide/the-pages.md#xgs-settings): each setting with the day it came and what was measured
- [What the coprocessor does not carry](../guide/limitations.md)
