<!-- reviewed: 2027-01-01 -->
# XGS: sFlow

Sends the counters of your ports to a monitoring program, every 20 seconds: how much went in, how much went out. That
program draws the curves.

This page belongs to the plugin **os-sflow**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

> **Who needs it:** somebody who already watches switches and servers with one program and wants this firewall in it
> too. For a look now and then, [Network Report](network-report.md) is enough.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: sFlow** in the menu |
| What it does | Sends the counters of each port to one or two addresses |
| What it changes | Nothing. No traffic is touched |
| What it does not say | Who talked with whom. For that OPNsense has **Reporting: NetFlow** |
| What it counts | Everything, also what the coprocessor carries by itself |

## Set it up

![The page: four cards, and below them the settings](../images/manual/sflow/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Agent** | *sending*, and under which address the program will find this firewall |
| 2 | **Collectors** | How many addresses it sends to, and how many packets have gone |
| 3 | **Last round** | When it sent last |

1. Tick **Enable**.
2. **Collectors**: the address of the computer the program runs on, for example *192.168.1.50*. It is sent to port 6343,
   unless you write another one after a colon.
3. **Interfaces**: leave it empty for all of them.
4. Press **Apply**. After a few seconds the number on the card **Collectors** grows.

## When something is wrong

| You see | What to do |
| --- | --- |
| The number grows, but the program shows nothing | The computer it runs on holds UDP port 6343 back. Open it there |
| *Not sent to:* and one of your addresses, below the cards | This firewall does not reach it. Is the address right, and that computer on? |
| After a restart the program shows a port twice | The numbers of the ports have changed. Let the program go by their names, which are sent along |
| The firewall appears again and again as a new one | Its address changes. Choose a network whose address stays, in **Agent address** |

## More

- [Network Report](network-report.md): the figures of a day or a week as a page to print
- [os-sflow](https://github.com/AbdelmonemAwad/os-sflow): what is in the packets, and what was measured
