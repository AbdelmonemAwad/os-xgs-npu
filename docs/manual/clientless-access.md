<!-- reviewed: 2027-01-01 -->
# XGS: Clientless Access

Your own computers from any browser: open a page, sign in, and the desktop is there. Nothing has to be installed on the
computer you sit at.

This page belongs to the plugin **os-clientless**. Install it from the **Plugins** tab of
[XGS: Updates](xgs-updates.md).

> **What it is:** the door, not the house. The desktops are shown by Apache Guacamole, a free program that runs on a
> computer of its own. This page decides who may go in there.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Clientless Access** in the menu |
| What it does | Asks for a name, a password and a one-time code, and lets only one group through |
| What it changes | Adds one page to OPNsense's own web server plugin, **os-caddy**. It opens nothing to the outside by itself |
| What it needs | Guacamole on another computer, and a name such as *remote.example.com* |
| When to open it | To set it up, and to see who signed in and who was refused |

## Set it up

1. **Guacamole**: switch on its *header authentication*. Make a user there for each person, with the same name as on
   this firewall, and give them the computers they may reach. Change the password of Guacamole's own administrator. Let
   it take connections **from this firewall only**: else whoever reaches it another way can claim to be anybody.
2. **System: Access: Groups**: make a group, for example *remote-access*, and put the people into it.
3. **System: Access: Servers**: add a server of the type *Local + Timebased One Time Password*. Then give each person a
   code in their account, under **System: Access: Users**.
4. **System: Settings: Administration**: give the firewall's own page another **TCP port**, for example 8443. On the
   same page, at **HTTP Redirect**, tick **Disable web GUI redirect rule**: else it keeps port 80, which the new page
   needs.
5. **Services: Caddy: General Settings**: switch it on.
6. Here, on the **Settings** tab: **Enable**, the **Name**, the address of **Guacamole**, the server of step 3 in
   **Authentication servers**, the **Group** and a **Certificate**. Press **Apply**.
7. Under **Firewall: Rules**, on WAN, add a rule that passes port 443 to *This Firewall*.

To try it from inside before you open it, choose under **Certificate** *A certificate from System: Trust* or *ACME with
os-caddy's DNS provider*, and make the rule last. With plain *ACME* the rule comes first, and passes port 80 as well:
there the certificate is given only when the name leads to this firewall from the Internet.

![The page: the cards above say what is there and what is missing](../images/manual/clientless-access/settings.webp)

| | | |
| --- | --- | --- |
| 1 | **Caddy** | *running*, and the page is in place |
| 2 | **Guacamole** | *reached*: this firewall gets an answer from it |
| 3 | **Refused today** | How many were turned away |

## Sign in

Open the name in a browser. It asks for a name and a password. Into the **password** field type first the six digits of
the code and then, without a space, the password.

It is remembered for 60 minutes without use, and never longer than 12 hours. To sign out, close the browser.

## Who was here?

![The Sign-ins tab: who signed in, from where, and who was refused](../images/manual/clientless-access/sign-ins.webp)

Five wrong tries from one address, and it is refused for 15 minutes. Both numbers can be changed on the **Settings**
tab.

## When something is wrong

| You see | What to do |
| --- | --- |
| **Guacamole** is not *reached* | Open its address from the firewall's network. Does it run? Is the address right, with */guacamole/* at its end? |
| The right password is refused | The code comes first, then the password. And is the person in the group? |
| It works inside, not outside | The rule of step 7 is missing |
| Guacamole asks for a name once more | Its header authentication is off: step 1 |

## More

- [Who Is Online](who-is-online.md): who is connected over VPN
- [os-clientless](https://github.com/AbdelmonemAwad/os-clientless): Guacamole in detail, and what was measured
