<!-- reviewed: 2027-01-01 -->
# XGS: Who Is Online

Everybody who has come in from outside or through the guest page, in one table: who, since when, from which address.
Without it you would open four pages of OPNsense one after the other.

This page belongs to the plugin **os-whoisonline**. Install it from the **Plugins** tab of [XGS:
Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Who Is Online** in the menu |
| What it shows | The people connected now through the captive portal, OpenVPN, IPsec and WireGuard |
| What it changes | Nothing, except that it can end a session of the portal or of OpenVPN |
| When to open it | You want to know who works from outside, or to throw somebody out |
| How fresh it is | Read when you open the page and at **Refresh**. No history is kept |

## What you see

![The Who Is Online page: a card for each service, and under it the people connected now](../images/manual/who-is-online/page.webp)

| | | |
| --- | --- | --- |
| 1 | The four cards | One for each service: how many are connected through it, or that it does not run |
| 2 | **User** | The name this person signed in with. For WireGuard, the name you gave the peer |
| 3 | **Address** | The address this person has in your network, or the one they call from |
| 4 | **Since** | When they came. For WireGuard, the last sign of life |
| 5 | **Disconnect** | Ends the session. It stands only where the service can do that |

More columns, with the traffic in and out, are behind the button with the columns, at the top right of the table.

## End somebody's session

Press **Disconnect** in the row and confirm. The session is over at once.

> **This person can sign in again.** To keep them out, take away their account under **System: Access: Users** first,
> and disconnect them then. To delete a certificate does not lock it out: put it on a list under **System: Trust:
> Revocation**, and choose that list in the VPN server.

IPsec and WireGuard have no such button. For IPsec use **VPN: IPsec: Status Overview**. A WireGuard peer is switched
off under **VPN: WireGuard: Peers**.

## When something is wrong

| You see | What to do |
| --- | --- |
| A card says *not running* | That service is off. If you use it, start it on its own page |
| *Not shown: you may not open its page* | Your account has no right to that service. An administrator can give it |
| A colleague is connected and not in the table | Press **Refresh**. A WireGuard peer shows only while it has given a sign within five minutes |

## Questions

**Are the devices in my house shown here?** No, only people who came in through one of the four services. The devices
are in [Port Guard](port-guard.md), on the tab *Devices seen*.

## More

- [Quotas](quotas.md): how much each of them may use
- [os-whoisonline](https://github.com/AbdelmonemAwad/os-whoisonline): where each column comes from
