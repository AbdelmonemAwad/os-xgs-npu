<!-- reviewed: 2027-01-01 -->
# XGS: Hotspot Policy

Where your guests may go once they have signed in on the guest page, and how fast. For example: the Internet yes, your
own network no, and 20 Mbit/s for each.

This page belongs to the plugin **os-hotspotpolicy**. Install it from the **Plugins** tab of
[XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Hotspot Policy** in the menu |
| What it does | Sets destinations and speed for the guests of a captive portal |
| What it changes | It adds rules and speed limits of its own. Yours stay as they are |
| What it needs | A guest page that works: **Services: Captive Portal: Administration** |
| When to open it | When you set up a guest network, and when guests complain |

## Give the guests their limits

![The Policies page: one zone, with its destinations and the speed of each guest](../images/manual/hotspot-policy/policies.webp)

| | | |
| --- | --- | --- |
| 1 | **Zone** | The guest network, by the name you gave it in the captive portal |
| 2 | **Allowed destinations** | Where they may go. Everything else past this firewall is blocked |
| 3 | **Download per client**, **Upload per client** | For each guest, not for all together |
| 4 | **State** | *in force*, and how many guests are signed in now |

1. On the **Settings** tab tick **Enable** and press **Apply**.
2. In [XGS: Settings](xgs-settings.md) write **hotspot_limit** into **Never offloaded: a rule's tag**. Else the
   coprocessor carries the connections, and no limit holds them back.
3. On the **Policies** tab press **+** and choose the zone.
4. **Allowed destinations**: see below.
5. **Download per client** and **Upload per client**: 20 and 10 is plenty for a guest. Empty means no limit.
6. Save, and press **Apply**.

## Internet yes, my own network no

The word *any* lets them go everywhere past this firewall, **your other networks too**. If they are to have only the
Internet, make an alias under **Firewall: Aliases** that holds everything but your own networks, and choose that alias
here:

- Type *Network(s)*
- Content: *0.0.0.0/0*, and then each of your own networks with an exclamation mark, for example *!192.168.1.0/24*

## Try it

Take a telephone, sign in on the guest page, and measure its speed. It has to stay at the limit. Then open the address
of a computer at home: it must not answer.

## When something is wrong

| You see | What to do |
| --- | --- |
| Guests are faster than the limit | Step 2 is missing. The card **Limits in hardware** says so |
| *its zone is off* | Switch the zone on under **Services: Captive Portal: Administration** |
| Guests reach nothing at all | The alias in **Allowed destinations** is empty, or was deleted |
| Guests open the firewall's own sign-in page | This policy does not decide that. Block it with a rule on the guest interface |

## More

- [Who Is Online](who-is-online.md): which guests are signed in, and how to end a session
- [os-hotspotpolicy](https://github.com/AbdelmonemAwad/os-hotspotpolicy): what was measured
