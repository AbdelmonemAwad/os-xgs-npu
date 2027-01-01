<!-- reviewed: 2027-01-01 -->
# XGS: OpenWISP

Shows the Wi-Fi access points of your OpenWISP server here: which of them is well, and who is connected.

This page belongs to the plugin **os-openwisp**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

> **Who needs it:** somebody who runs an OpenWISP server, version 24.11 or newer, on another computer. OpenWISP is a
> free program that looks after many access points at once. Without it this page stays empty.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: OpenWISP** in the menu |
| What it does | Asks the server once a minute, and shows its access points and their clients |
| What it changes | Nothing on the server. It only reads |
| When to open it | The Wi-Fi is bad somewhere, and you want to know which access point it is |

## Connect it to the server

1. On the server make an account that is a manager of your organization there, and that may **view** and nothing more.
   Its token stands at `https://<your server>/api/v1/users/token/`.
2. Here, on the **Settings** tab, write the address into **Server**, for example *https://openwisp.example.com*, and the
   token into **API token**.
3. Press **Test connection**. It says in words what is wrong, if anything is.
4. Tick **Enable**, and press **Apply**. After a minute the access points are there.

## See your access points

![The Access points tab: each one with its health, its settings and its clients](../images/manual/openwisp/access-points.webp)

| | | |
| --- | --- | --- |
| 1 | **Health** | *ok*, *problem* or *critical*, as the server judges it |
| 2 | **Configuration** | *applied*: it has your newest settings. *modified*: it has not fetched them yet |
| 3 | **Clients** | How many telephones and computers are connected to it |
| 4 | **Last address** | Where the server saw it last |

The **Clients** tab shows each of them: at which access point it is, and since when.

## Wi-Fi with a name and a password for each person

If **os-freeradius** is installed, tick **RADIUS clients**, give a **RADIUS secret** of at least 8 characters, and press
**Apply**. Each access point of the server may then ask this firewall who is allowed in. Write the same secret into the
template on the server. Under **Services: FreeRADIUS** the service has to be on, and each person entered.

## When something is wrong

| You see | What to do |
| --- | --- |
| *Hostname mismatch* | **Server** must be the name in the server's certificate. The certificates OpenWISP makes for itself hold none: give it a real one |
| The certificate is not trusted | It comes from an authority of your own: add that one under **System: Trust: Authorities** |
| The organization is missing | The account may not view organizations. Allow it on the server |
| An access point is *critical* | OpenWISP says why, on its own page |

## More

- [Link Health](link-health.md): the same question for the ports of this firewall
- [os-openwisp](https://github.com/AbdelmonemAwad/os-openwisp): the server, RADIUS, and what was tried
