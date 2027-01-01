<!-- reviewed: 2027-01-01 -->
# XGS: User Identity

Rules for people instead of addresses. *The accounting department may use this server*, whichever computer they happen
to sit at.

This page belongs to the plugin **os-useridentity**. Install it from the **Plugins** tab of
[XGS: Updates](xgs-updates.md).

> **Who needs it:** a company or a school whose people sign in to a Windows domain, to Wi-Fi with a name of their own,
> or on a guest page. At home it has nothing to read from.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: User Identity** in the menu |
| What it does | Notices who signed in on which address, and keeps a table for each group you name |
| What it changes | Nothing by itself. Your rules use the tables |
| When to open it | To set it up, and to see who is behind an address |
| Privacy | It shows people by name. Tell them |

## How it knows

It does not ask anybody for a password. It listens to what is written down anyway:

- **the domain controller** writes who signed in, and from which address;
- **RADIUS** does the same for Wi-Fi with a name and a password;
- **the guest page** of this firewall knows who signed in on it.

The last two are off at first. On the **Settings** tab tick **Captive portal sessions** for the guest page. For Wi-Fi
tick **RADIUS accounting**, and write the addresses of your access points into **RADIUS clients**. Press **Apply**.

## Set it up with a Windows domain

![The Settings tab: the domain controller, the directory and the time a name is kept](../images/manual/user-identity/settings.webp)

1. Under **System: Access: Servers** add your directory, with *StartTLS* or *SSL*. Windows Server 2025 refuses anything
   else.
2. Here, on the **Settings** tab, tick **Enable**, write the address of your **Domain controllers**, choose the
   **Interfaces** they send on, and choose the directory in **Groups from**. Press **Apply**.
3. On the **Sources** tab press **NXLog configuration** and copy it. NXLog Community Edition is a free program; install
   it on the domain controller, and put this text into its configuration.
4. On the **Groups** tab press **+** and write the name of a group exactly as in the directory, for example *Office*.
   Save, and press **Apply** on this tab.
5. Sign out on one computer and in again. Its name appears on the **Users** tab after a few seconds.

## Use a group in a rule

![The Groups tab: three groups, the table of each, and how many addresses are in it](../images/manual/user-identity/groups.webp)

Each group has an **Alias**, for example *uid_office*. Under **Firewall: Rules** choose it as the **Source**. Everybody
of that group is meant from then on, wherever they sign in.

Not sure in which group somebody is? **Ask the directory about a user**, at the bottom of the tab, says it.

## Who is it?

![The Users tab: each address with the person seen on it last](../images/manual/user-identity/users.webp)

| | | |
| --- | --- | --- |
| 1 | **Address** | The computer |
| 2 | **User** | Who signed in on it last |
| 3 | **Groups** | Of the groups you named, those this person is in |
| 4 | **Source** | Who said so |
| 5 | **Shared** | Another person was seen on the same address within the **Mapping lifetime**, that is the last 480 minutes |

## Good to know

- Windows does not say when somebody leaves. A name stays for 480 minutes after its last sign of life. Change that in
  **Mapping lifetime**.
- A terminal server has many people on one address. Put it into **Never map**, else all of them count as the last one.
- The accounts of services and backup programs belong into **Ignore users**.

## When something is wrong

| You see | What to do |
| --- | --- |
| No user at all | Look at **Sources**: does the domain controller stand there, and when was it heard last? |
| A user, but no group | **Test** at the bottom of **Groups** says what the directory answers |
| The wrong person | Somebody signed in there with another account. The next sign-in puts it right, or **Forget every mapping** |
| A rule does not hold for the first seconds | The name comes about two seconds after the sign-in |

## More

- [Who Is Online](who-is-online.md): the guests of the guest page, and VPN
- [Traffic Priority](traffic-priority.md) and [Application Control](application-control.md): what else a group can be
  used for
- [os-useridentity](https://github.com/AbdelmonemAwad/os-useridentity): RADIUS in detail, and what was measured
