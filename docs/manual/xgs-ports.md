<!-- reviewed: 2027-01-02 -->
# XGS: Ports

Every front port by the name printed on the chassis: whether it has a link, what OPNsense uses it for, and how
fast it runs. Two more tabs switch the power of a device that hangs on a port, and find a bad cable.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Ports** in the menu |
| What it shows | Each front port's link, assignment, address, speed, MTU, bridge and VLANs, and its errors |
| What it changes | Only the power on ports with Power over Ethernet. Everything else about a port is set in OPNsense, under **Interfaces** |
| When to open it | A cable is in and nothing happens, a powered device has to be restarted, a port is slow |
| How fresh it is | Read as the page opens. The error counters are read every five minutes, or when you press **Read now** |

## A cable is in, and nothing works

Find the port by its name on the chassis and read its row from left to right. The first column that is not right
is the reason.

![The Ports tab: five cards, then a row for each port with its link, assignment, address and speed](../images/manual/xgs-ports/ports.webp)

| | | |
| --- | --- | --- |
| 1 | **Status** | A green plug: there is a link. A red one: none, and it is the cable, the module or the other end |
| 2 | **Port** | The name on the chassis. *A2 bay A* is a port of the expansion module |
| 3 | **Assigned as** | The interface OPNsense made of it. *not assigned*: give it one in **Interfaces: Assignments** |
| 4 | **Address** | Its address, or *dhcp*. Empty is right for a member of a bridge, for the bridge has the address |
| 5 | **Speed** | What both ends agreed on. 100M where you expect 1G is nearly always the cable |
| 6 | **MTU** | The largest frame it takes. Both ends should have the same |
| 7 | **Bridge**, **VLANs** | What it belongs to, and which VLANs run on it |

The link is up, the address is right, and still nothing passes? Then it is a rule: **Firewall: Log Files: Live
View** shows what is blocked.

## The cards and the lines under the table

| | |
| --- | --- |
| **Front ports** | How many have a link |
| **Assigned** | How many OPNsense has an interface for |
| **Expansion module** | Which module is in the bay, by its number |
| **Switch chip** | *Jumbo frames* or *Follows the MTU*: frames larger than 1,500 bytes pass |
| **VLANs in hardware** | VLANs on the front ports that the coprocessor carries. It has room for 64. The firewall itself carries the others, those in a bridge, and those made on a LAGG or on a bridge |
| **Fail-to-wire** | On an appliance with relays between two ports: whether they would join the two when it fails. **Read the relay** asks for it now, and changes nothing |

## Switch the power of a device

The **Power over Ethernet** tab is for ports that feed a telephone, a camera or an access point through the cable.
An appliance without such ports says *Not available on this appliance*.

![The Power over Ethernet tab: a row for each port with its power, and the buttons that switch it](../images/manual/xgs-ports/poe.webp)

| | | |
| --- | --- | --- |
| 1 | **Power** | Whether the port gives power, and whether a device takes it |
| 2 | **Class**, **Drawn now** | What the device asked for, and what it takes at this moment |
| 3 | **Power cycle** | Off, and on again after three seconds: the device restarts. This is what you want for a camera that hangs |
| 4 | **Switch off** | The port stays off, after a reboot too, until you switch it on here |
| 5 | **Limit to 15.4 W** | The port gives no more than that, after a reboot too. The device restarts, and one that needs more stays without power. The button then says **Allow 30 W**, and lifts the limit again |

![The question before a power cycle: a device the port powers restarts](../images/manual/xgs-ports/ask-cycle.webp)

Each button asks first, except **Switch on**, which takes nothing from a device. The data link of the port is another
matter: it is taken down in **Interfaces**.

## Find a bad cable

Frames that arrive damaged are thrown away before the firewall sees them. The **Counters** tab reads them where they
are counted, in the switch and the coprocessor.

![The Counters tab: for each port what it received and sent, what arrived damaged, and what was dropped](../images/manual/xgs-ports/counters.webp)

| | | |
| --- | --- | --- |
| 1 | **Received in error** | Should stay at 0. If it grows, change the cable first, then the module, then try another port at the other end |
| 2 | **Dropped on arrival** | More came than the port could pass on. It can happen in a burst |
| 3 | **Errors sending** | Should stay at 0. Collisions mean that one end runs in half duplex: set both ends to negotiate by themselves |
| 4 | **Read now** | Reads them again. Under each number stands what was added since the reading before |

One old error means nothing: it can come from the moment when the cable was plugged in. A number that grows while
you look is what counts.

On an XGS 87, 107, 116, 126, 136 or 138 this tab says that it is not available. Reading these counters there disturbs
the ports. What gives a bad cable away there is a speed that is too low, and a link that is lost again and again: both
stand in [Link Health](link-health.md#which-cable-is-bad).

## A warning above the ports

| It says | Why it matters | What to do |
| --- | --- | --- |
| Interfaces sharing a subnet | Two interfaces with addresses in one network have one way into it between them. The one applied last loses it, and answers nothing | Give each a network of its own, or take the address off the one you do not use. For several ports in one network, make them one bridge |
| The management port mixed with the ports of the coprocessor | MGMT belongs to the firewall itself and not to the coprocessor. With both in one network, one of them answers nothing | Leave MGMT in a network of its own, such as its default 192.168.100.1/24 |
| The management link to the coprocessor is in a bridge | *NPUMGMT* is the private wire between the firewall and its coprocessor | Take it out of the bridge, in **Interfaces: Devices: Bridge** |

The box names the interfaces it means, and is gone once this is put right.

## Questions

**Where is the MGMT port?** Not on this page: it is a port of the firewall itself. You find it under
**Interfaces**, and it goes on working when the coprocessor does not.

**A port has no link, but its light on the chassis is on.** The page was read before you plugged the cable in.
Load it again.

**Can the ports be renamed?** Their names are those on the chassis. The description you give an interface in
OPNsense stands beside it, under **Assigned as**.

**Do I need to do anything for VLANs in hardware?** No. Make the VLAN in **Interfaces: Devices: VLAN** as always, with
the front port as its **Parent**. A VLAN that you put into a bridge stays with the firewall, and so does one whose
parent is a LAGG or a bridge. They work, and the firewall's own processor carries them.

**A computer in a VLAN answers a ping, but no page loads.** On an XGS 87 to 138 with version 1.0.0-beta.1, this happens
in a VLAN whose parent is a LAGG or a bridge, and in a bridge of VLANs: once a connection is in hardware, nothing more
arrives. Until you have the version after it, add a line in **System: Settings: Tunables** with the name
`dev.npuep.0.flow.vlan_flows` and the value `0`, and press **Apply**. The firewall's own processor then carries every
VLAN, and goes on doing so after a restart. Before you install the version after it, take the line out and press
**Apply** again: the restart that follows the update puts the VLANs of the front ports back into hardware. Without such
a VLAN on a LAGG or a bridge there is nothing to do.

**A telephone goes from one access point to another, and its download, its video or its call stops.** With version
1.0.0-beta.1, this happens where the two access points are on two ports of one bridge: a connection in hardware is still
sent to the port that the telephone has left. On an XGS 87 to 138 it is what the telephone only receives, such as a
download or a video, and a call goes on. On an XGS 2100 to 3300 it is a call as well: the telephone is heard, and hears
nothing more. A new connection works. Put the addresses of such devices, or their network, into **Never offloaded** in
[XGS: Settings](xgs-settings.md), and press **Apply**. The firewall's own processor then carries them, and they can go
from port to port. Take them out again when you have the version after it, which mends this on every model.

**A port was taken out of its LAGG at the switch, and some connections stand still.** With version 1.0.0-beta.1, a
connection in hardware goes on leaving by that port for as long as the port has a link. It happens in *failover* as
well, when the first port gets its link back: what was opened meanwhile goes on leaving by the second, and a LAGG in
*failover* at the other end takes nothing in by it. A new connection works. A port without a link gives its
connections back at once, so switch the port off at the switch, or take its cable out, before you take it out of its
LAGG. In *failover*, take the second cable out for a moment once the first port is back. With the version after it
there is nothing to do.

**Port1 counts packets, and nothing comes in by it.** With version 1.0.0-beta.1 this happens while the Intrusion
Detection inspects, with *Netmap (IPS)* as its capture mode: OPNsense's interface statistics give Port1 the packets
that were inspected, and too few to the port they came in by. A stream that goes one way only can be missing there
altogether, in the traffic graphs too. No traffic is lost, and each connection's own counts are right, under
**Firewall: Diagnostics: States** and on [XGS: Offloaded Flows](xgs-flows.md). There is nothing to set. The version after
it counts each packet at the port it came in by.

## More

- [XGS: Transceivers](xgs-transceivers.md): what an optical module reports about itself
- [XGS: Overview](xgs-overview.md): the same ports, drawn as they stand on the front
- [The pages, one by one](../guide/the-pages.md#xgs-ports): how this page came to be as it is
