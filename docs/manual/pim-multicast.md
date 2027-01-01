<!-- reviewed: 2027-01-01 -->
# XGS: PIM Multicast

Carries one stream to several networks at once: television over the network, cameras, announcements. The sender sends
once, and each network receives it only while somebody there is watching.

This page belongs to the plugin **os-pimd**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

> **Do I need it?** Only if the sender and those who watch are in **different** networks. And if a telephone does not
> find the television or the printer in another network, that is something else: OPNsense's own plugin
> **os-mdns-repeater** helps there.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: PIM Multicast** in the menu |
| What it does | Hands a stream on to every network that asks for it |
| What it changes | It lets its own two protocols through, PIM and IGMP. The stream itself needs a rule of yours |
| What it needs | At least two networks on this firewall, each with an IPv4 address |

## Set it up

![The Interfaces tab: the network of the cameras and the network of the televisions](../images/manual/pim-multicast/interfaces.webp)

1. On the **Interfaces** tab press **+** and choose the network the stream comes from. Save. Do the same for every
   network that watches.
2. On the **Settings** tab tick **Enable**.
3. **Rendezvous point**: *A fixed address*. **Rendezvous point address**: the address of this firewall in the sender's
   network, for example *192.168.1.1*. Leave **Groups** empty.
4. Press **Apply**.
5. Under **Firewall: Rules**, on the sender's network, add a rule that passes UDP from the sender to the address of the
   stream, for example *239.77.1.1*.

## Does it run?

![The Status tab: the streams that run now, and who asked for them](../images/manual/pim-multicast/status.webp)

| | | |
| --- | --- | --- |
| 1 | **Neighbours** | Other routers that speak PIM. With one firewall it is 0, and that is right |
| 2 | **Routes** | The streams this firewall carries now |
| 3 | **Groups joined** | Which network asked for which stream |

## When something is wrong

| You see | What to do |
| --- | --- |
| **Groups joined** is empty | Nobody is asking. Start the stream on a television first |
| It is asked for, but no picture comes | The rule on the sender's network is missing: step 5 |
| The rule is there, and still nothing | The sender lets its packets live for one network only. Look for **TTL** in its settings and set it to 8 |
| It stopped after another router was added | Both must have the same **Rendezvous point address** |

## More

- [os-pimd](https://github.com/AbdelmonemAwad/os-pimd): several routers, and what was measured
