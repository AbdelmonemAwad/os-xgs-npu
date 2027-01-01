<!-- reviewed: 2027-01-01 -->
# XGS: Offloaded Flows

The connections the coprocessor carries by itself at this moment, one row each. Here you see whether a certain
connection is in hardware, and you can bring one back to the firewall.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Offloaded Flows** in the menu |
| What it shows | Each connection in hardware: its two ends, its port, how much it carried. And the last hundred that left |
| What it changes | **Return to host** takes one connection out of hardware, after a question. Nothing is cut |
| When to open it | A transfer is slower than you expect, or a connection has to be watched in the firewall |
| How fresh it is | Read as the page opens. The round arrow above the table reads it again |

## Is my connection in hardware?

![The Offloaded Flows page: six cards, then a row for each connection in hardware](../images/manual/xgs-flows/page.webp)

| | | |
| --- | --- | --- |
| 1 | **In hardware now** | How many there are, of how many the table holds |
| 2 | **Flow maker** | *On*: connections are handed over by themselves. *Off*: none is, whatever else is set |
| 3 | The search field | Type an address or a port, and only the rows with it stay |
| 4 | **Connection** | Who opened it, and to whom |
| 5 | **NAT**, **IPsec** | What the coprocessor does with it on the way: rewrites an address, encrypts |
| 6 | **Counted in hardware** | What it carried, each way. It grows while you load the page again. Of a connection through IPsec only what goes into the tunnel is counted: what comes out of it is decrypted by the coprocessor, and passed on by the firewall |

Let the transfer run, open the page, and search for the address of your computer. Three things can come out:

- **The row is there, and its count grows.** It runs in hardware.
- **The row is not there.** The connection is young, or it stays with the firewall for a reason. The reasons are
  counted on [XGS: Overview](xgs-overview.md#how-much-runs-in-hardware).
- **There is no row at all.** **Hardware offloading** or the flow maker is off, both on the Acceleration tab of
  [XGS: Settings](xgs-settings.md). Or nothing goes from one front port to another. What ends on the firewall itself
  never comes here.

A connection is handed over once it has settled, a moment after its first packets. Very short ones - a name
looked up, a small page - are over before that, and it is right so.

## Bring one connection back

![The question before a connection goes back to the firewall: it is forwarded there from now on, until it closes](../images/manual/xgs-flows/ask-return.webp)

**Return to host**, at the end of a row, moves this one connection to the firewall. It goes on without a break,
and stays there until it closes. Use it to compare the two ways, or to watch the connection with a packet
capture.

To keep an address or a port with the firewall for good, put it under **Never offloaded** on
[XGS: Settings](xgs-settings.md).

## Which ones left, and why

![The lower table: the connections that left hardware, when, and what the firewall says of them now](../images/manual/xgs-flows/left.webp)

| | | |
| --- | --- | --- |
| 1 | **Left between** | The two readings between which it went. Load the page more often, and they lie closer together |
| 2 | **Why, as pf tells it now** | *its pf state is gone*: it was closed, or it ended. *pf still has its state*: the firewall carries it now |

The last hundred are kept.

## The other cards

| | |
| --- | --- |
| **IPv6** | Connections over IPv6 in hardware. Those that need a translation stay with the firewall |
| **Through IPsec** | Connections that the coprocessor encrypts as it forwards them |
| **Taken back** | How many left hardware since the driver started. Every connection that ends is one of them |
| **Kept with the host** | How many you returned by hand, and how often the *Never offloaded* list said no |
| **PPP links** | There when your provider uses PPPoE: what leaves by it stays with the firewall |

## Questions

**Do my rules still count in hardware?** Yes. The firewall decides on every connection before it is handed over.
When its state is ended there - by you, under **Firewall: Diagnostics: States** - it leaves hardware within two
seconds. A rule you change later decides on new connections, as it always does.

**The count here is smaller than the file I sent.** It is the coprocessor's share. What went through before the
connection was handed over is in the firewall's own count.

**A connection is in hardware, and a packet capture shows nothing.** The capture sees what passes the firewall.
**Copies for packet capture** on [XGS: Settings](xgs-settings.md) shows it these frames as well.

**The columns *Protocol* and *Arrives on* are empty.** Your appliance is an XGS 87, 107, 116, 126, 136 or 138 and
runs 1.0.0-beta.1 or an older release. The release after it fills them, from the restart that follows the update.
The connections are in hardware all the same.

## More

- [XGS: Overview](xgs-overview.md#how-much-runs-in-hardware): the share, and each reason that keeps a connection out
- [How it works](../guide/how-it-works.md)
- [The pages, one by one](../guide/the-pages.md#xgs-offloaded-flows): how this page came to be as it is
