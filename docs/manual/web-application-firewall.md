<!-- reviewed: 2027-01-01 -->
# XGS: Web Application Firewall

Stands in front of a web site of your own and reads every request before the site gets it. What looks like an attack
does not arrive.

This page belongs to the plugin **os-modsecurity**. Install it from the **Plugins** tab of
[XGS: Updates](xgs-updates.md).

> **Who needs it:** somebody who runs a web server that others reach from the Internet. Without one you do not need
> this page.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Web Application Firewall** in the menu |
| What it does | Receives the visitors in place of your web server, checks each request, and passes it on |
| What it changes | Visitors reach this firewall. Your server stands behind it |
| When to open it | When you put a site on the Internet, and when a visitor is turned away by mistake |
| What it cannot do | See an attack inside JSON or XML. Those requests pass |

## Before you begin: the rules

What an attack looks like is written in the rules of OWASP, an open project. **Install** on the **Settings** tab takes
them once this project has published them with its signature. That has not happened yet. Until then they are put in by
hand: [how it is done](https://github.com/AbdelmonemAwad/os-modsecurity#where-the-rules-come-from). No site is served
without them.

## Put a site behind it

![The Sites tab: three sites, where each one stands, and what is done with an attack](../images/manual/web-application-firewall/sites.webp)

| | | |
| --- | --- | --- |
| 1 | **Host names** | The name visitors type |
| 2 | **Backend** | Your own server, behind the firewall |
| 3 | **Mode** | *Detection only* writes down and lets pass. *Blocking* turns away |

1. Under **System: Settings: Administration** give the firewall's own page another **TCP port**, for example 8443, and
   at **HTTP Redirect** tick **Disable web GUI redirect rule**. Else it holds the ports 443 and 80 itself. From then on
   you open it at *https://<its address>:8443*.
2. Here, on the **Settings** tab, tick **Enable**, and press **Apply** there.
3. On the **Sites** tab press **+**. **Host names**: *www.example.com*. **Backend**: *http://192.168.1.20*.
   **Certificate**: the one for this name. **Mode**: *Detection only*.
4. Press **Apply**.
5. Under **Firewall: Rules**, on WAN, add a rule that passes ports 80 and 443 to *This Firewall*.

## First watch, then block

![The Incidents tab: each request that looked like an attack, and what was done with it](../images/manual/web-application-firewall/incidents.webp)

| | | |
| --- | --- | --- |
| 1 | **Client**, **Request** | Who asked, and for which page |
| 2 | **Action** | *detected* passed, *blocked* did not. The higher the score, the surer |
| 3 | **Rule ids** | Which rules spoke |
| 4 | **Exclude** | Take these rules away for this page |

1. Leave the site in *Detection only* for a week, and use it as always.
2. Read the **Incidents** tab. If an ordinary request of yours stands there, press **Exclude** in its row. Then open the
   **Exclusions** tab, tick the new row, and press **Apply** there.
3. When only strangers are left, set **Mode** to *Blocking*, and press **Apply**.

## When something is wrong

| You see | What to do |
| --- | --- |
| The site does not open from outside | The rule on WAN is missing: step 5 |
| *Apply* says that the port is held | The firewall's own page is on it: step 1 |
| A visitor gets *403* | Find the request under **Incidents** and press **Exclude**. Then tick the new row under **Exclusions**, and press **Apply** |
| An upload ends with *413* | Raise **Request body limit (MiB)** at the site |
| The site has become slower | Every request is read by the processor, never in hardware. An XGS 3300 took 148 a second, one after another |

## More

- [XGS: Certificate Import](xgs-certificate-import.md): brings a certificate into the firewall
- [Block Lists](block-lists.md): keeps known attackers away before they ask
- [os-modsecurity](https://github.com/AbdelmonemAwad/os-modsecurity): the rules, and what was measured
