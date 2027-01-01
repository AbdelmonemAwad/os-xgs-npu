<!-- reviewed: 2027-01-01 -->
# XGS: Port Guard

Keeps one device off the Internet and off your other networks: a lost phone, an old television, a guest who stayed too
long. You choose it from the list of devices the firewall sees.

This page belongs to the plugin **os-portguard**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Port Guard** in the menu |
| What it does | Blocks a device by its MAC address, whatever IP address it takes |
| What it changes | It adds rules of its own to the firewall. Yours stay as they are |
| When to open it | A device should have no more network, for a while or for good |
| What it cannot do | Two devices on the same switch still reach each other: what passes between them never comes to the firewall |

## Block a device

![The Devices seen tab: each device with its address and its maker, and a Block button](../images/manual/port-guard/devices-seen.webp)

1. Open the **Devices seen** tab. It lists the devices the firewall has seen, as a rule those of the last 24 hours.
2. Find the device. The **maker** helps when the address says nothing to you.
3. Press **Block** in its row, and confirm.
4. Open the **Blocked devices** tab, press the pencil in its row, and write in **Description** why. In half a year you
   will be glad of it.
5. On the **Settings** tab **Enabled** has to be ticked. Press **Apply**.

> **Do not block the device you sit at.** You would have to go to another one to undo it.

## Let it in again

![The Blocked devices tab: three devices, each with its reason](../images/manual/port-guard/blocked-devices.webp)

On the **Blocked devices** tab take away the tick in its row. Then press **Apply** on the **Settings** tab. The row
stays, so that you can tick it again later. The bin deletes the row. Each of these takes effect with **Apply** only.

## A device that has caught something

**Settings: Isolate devices that reach a command-and-control list** does it by itself. When a device of yours calls a
server known for steering malware, it is cut off for as many hours as you set, and stands on the **Isolated devices**
tab with the reason. **Undo** lets it go at once.

It needs two more plugins: [Block Lists](block-lists.md), which knows the servers, and
[Network Report](network-report.md), which sees who called them. In Block Lists *abuse.ch Feodo Tracker* or *ThreatFox*
has to be chosen under **Address lists**, with **Direction** at *Both ways*.

## When something is wrong

| You see | What to do |
| --- | --- |
| A blocked telephone is on the Internet | Telephones often change their MAC address. Switch *Private Wi-Fi address* off for your network on the telephone, or take it out of the Wi-Fi |
| Or it uses its mobile line | Nothing here can stop that |
| A blocked device still reaches a printer | Both are on the same switch or the same Wi-Fi. Put them in different networks |
| The wrong device is blocked | **Blocked devices**: take away the tick. Then **Apply**, on the **Settings** tab |

## Questions

**Can I block all devices of one maker?** Yes. Write only the first three parts of the address, for example
*02:00:00*, on the **Blocked devices** tab.

## More

- [Who Is Online](who-is-online.md): who has come in through a VPN or the guest page
- [os-portguard](https://github.com/AbdelmonemAwad/os-portguard): how it works, and what was measured
