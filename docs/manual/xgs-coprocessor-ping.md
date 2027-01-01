<!-- reviewed: 2027-01-01 -->
# XGS: Coprocessor Ping

Inside your appliance the firewall and the coprocessor are two computers with a small line between them. This page
lets the coprocessor ping the firewall over that line, so that you see whether the two can still talk.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Coprocessor Ping** in the menu |
| What it tests | The line inside the appliance. Not your network and not the Internet |
| What it changes | Nothing |
| When to open it | XGS: Overview has empty cards, or a page says *The coprocessor could not be asked* |

## Do the two still talk?

![The Coprocessor Ping page: the firewall's own address on the inner line, and three answers](../images/manual/xgs-coprocessor-ping/page.webp)

1. Leave the address as it is: `169.254.254.1` is the firewall's end of the line.
2. Press **Ping**, and wait a few seconds.

| It says | It means | What to do |
| --- | --- | --- |
| Lines with *time=*, and *0% packet loss* | The two talk | Whatever is wrong, it is not this |
| *100% packet loss* | The coprocessor answers over the line, and the firewall does not answer its pings | See under **Interfaces: Assignments** whether *NPUMGMT* is still there, and enabled. If it is, restart the appliance |
| *the coprocessor could not be reached*, *no word from the coprocessor*, or *The coprocessor printed nothing* | It does not answer over this line | Look at [XGS: Boot Records](xgs-boot-records.md): how far did the start get? |
| *Network is unreachable* | You typed another address | It is right: this line leads to the firewall and no further |

## Questions

**How do I ping something on the Internet?** With OPNsense's own page, **Interfaces: Diagnostics: Ping**. It asks
from the firewall, and that is what your network uses.

**Why can the coprocessor not reach the Internet?** It has no address there and needs none. It moves your frames
from port to port without being a member of your network itself, and nobody can reach it from outside.

## More

- [XGS: Overview](xgs-overview.md)
- [How it works](../guide/how-it-works.md): the two computers in the box
- [XGS: Coprocessor Log](xgs-logs.md)
