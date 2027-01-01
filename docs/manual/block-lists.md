<!-- reviewed: 2027-01-01 -->
# XGS: Block Lists

Blocks what is known to be bad: addresses that attack others, servers that steer malware, whole countries if you want
it, and kinds of web pages such as gambling. Others keep the lists; your firewall fetches them.

This page belongs to the plugin **os-blocklists**. Install it from the **Plugins** tab of [XGS:
Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Block Lists** in the menu |
| What it does | Fetches public lists, blocks what is on them, and ends connections that are already open to them |
| What it changes | It adds rules of its own to the firewall. Yours stay as they are |
| When to open it | Once, to choose the lists. Later when somebody says that a page does not open |
| What it costs | A long list of web names needs memory. The page says how much before you choose it |

## Block known attackers

![The Settings tab: the address lists chosen, how often they are fetched, and the direction](../images/manual/block-lists/settings.webp)

1. Open the **Settings** tab. **Enabled** is ticked from the start: leave it so.
2. **Address lists**: *Spamhaus DROP* and *abuse.ch Feodo Tracker* are a good start. Both are short, and hold only what
   is certainly bad.
3. **Direction**: *Both ways* also stops a device of yours that tries to call such a server.
4. **Cut open connections**: leave it on. Else a connection that is open when its address is listed goes on.
5. Press **Apply**.

![The Lists tab: each list with its entries, and what it has blocked in both directions](../images/manual/block-lists/lists.webp)

| | | |
| --- | --- | --- |
| 1 | **Entries** | How many addresses the list holds. 0 for more than an hour: it could not be fetched. *IPS drops* fills itself, and 0 is right there |
| 2 | **Blocked in** | Tries from outside. This grows on every firewall, and means nothing by itself. Except for the lists of servers that steer malware (*abuse.ch Feodo Tracker*, *ThreatFox*): there it also counts tries of your own devices. **If it grows there, look for that device** |
| 3 | **Blocked out** | Tries from inside, by a device of yours. **If this grows, look for that device** |

To find it: tick **Log blocked packets** on the **Settings** tab, and press **Apply**. Then open **Firewall: Log Files:
Live View**, and search for the list's alias, as the first column has it, for example *blocklists_feodo*.

## Block kinds of web pages

![The Web categories tab: three kinds chosen, and under them how many names a kind has and how much memory it takes](../images/manual/block-lists/web-categories.webp)

1. Open **Web categories** and choose what is not to be reached: *Gambling*, *Phishing*, *Malware*.
2. Look at **Memory** in the table: *Gambling* takes about 74 MiB, *Malware* and *Phishing* about 189 MiB together.
3. Press **Apply**. The names are blocked by the firewall's own DNS.

It works for every device that asks this firewall for names. A page that is blocked by mistake goes into
**Exceptions**.

**Web policies** does the same for certain people only. It needs the plugin [User Identity](user-identity.md), which
knows who sits at which device.

## Somebody says that a page does not open

![The Lookup tab: an address was searched, and the list that holds it](../images/manual/block-lists/lookup.webp)

Open **Lookup**, type the name or the address, and press **Look up**. It says which list has it. A name is searched in
the lists of names only: search for the address of its server as well, for the address lists and the countries. If
neither is found, the reason is not on this page.

## The other tabs

| Tab | What stands there |
| --- | --- |
| **DNS** | The DNS lists that you have set in OPNsense's own page, so that all are in one place |
| **JA4** | Programs that are cut by the way they start a TLS connection, whatever server they use |
| **IPS drops** | Addresses held for a while after the Intrusion Detection dropped something of theirs. Off until you tick **Block what the IPS drops** on the **Settings** tab, and it needs the Intrusion Detection in IPS mode |

## Questions

**Shall I block whole countries?** It keeps much away, and also pages whose server happens to stand there. Begin with
*Inbound only*, and wait a week. You choose them under **Countries** on the **Settings** tab. First set a source under
**Firewall: Aliases: GeoIP settings**: without one nothing is blocked.

**Does it slow my firewall?** Hardly. An address is looked up once, when a connection begins, and a list of fifteen
thousand takes only a little longer than one of ten.

**Who keeps the lists?** The names stand beside each one, with a link. This project does not write them.

## More

- [os-blocklists](https://github.com/AbdelmonemAwad/os-blocklists): each list, its licence and what was measured
- [XGS: Settings](xgs-settings.md#the-security-tab): the same cut for lists of your own
