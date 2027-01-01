<!-- reviewed: 2027-01-01 -->
# XGS: Transceivers

What the module in each cage says about itself: what it is, how warm it runs, and how much light goes out and
comes in. When a fibre link is dark or loses frames, the reason mostly stands here.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Transceivers** in the menu |
| What it shows | The module in each cage: its maker and kind, its temperature, voltage and light |
| What it changes | Nothing |
| When to open it | A fibre link does not come up, or a link that worked loses frames |
| How fresh it is | Read every five minutes, and within a minute after a cage's link changed. **Read again now** does not wait |

## A fibre link stays dark

![The Transceivers page: four cards, then a row for each cage with its module, temperature and light](../images/manual/xgs-transceivers/page.webp)

| | | |
| --- | --- | --- |
| 1 | The cards | How many modules there are, the warmest of them, and the weakest light that arrives |
| 2 | **Read again now** | Reads all modules again, in a few seconds |
| 3 | **Module** | Its maker and part number. *empty* where you have put one: it is not all the way in. Push until it clicks |
| 4 | **Medium** | What kind it is. Both ends of a fibre need the same kind: SR with SR, LR with LR |
| 5 | **Transmit** | The light it sends. If there is none, the module is off or broken |
| 6 | **Receive** | The light that arrives: the column to read first |

Read **Receive** and do what the row says:

| Receive | What it means | What to do |
| --- | --- | --- |
| *no light* | Nothing arrives | Is the other end on? Is the fibre in at both ends? If so, swap its two strands at one end: each side has to send into the other's receiver |
| A number in red | Too little arrives: under -11.1 dBm, the least a 10GBASE-SR receiver is made for | Clean both plugs, and look for a sharp bend in the fibre. If it stays, try another fibre, then another module |
| A number in green, and still no link | The light is good | It is the speed: both ends have to run the same. See the row on [XGS: Ports](xgs-ports.md) |
| *no diagnostics* | The module does not measure its light | Many copper modules do not, and it means nothing |

## What the numbers say

| | |
| --- | --- |
| **Temperature** | Of the module itself. One for 10 Gbit/s over copper runs hot by its nature, often about 70 °C. The card **Warmest module** is amber from 70 °C on: with such a module that alone is no fault. An optical one stays far below that |
| **Voltage**, **Bias** | The module's supply and its laser's current. A bias that climbs over months is a laser that ages |
| **Transmit**, **Receive** | In dBm: 3 less is half the light. -3 is strong, -10 is weak |
| **FEC** | Always *not read*. The coprocessor does not tell it without trouble, so it is not asked |

The **Weakest light received** card is the one to come back to. Note its number when everything works: if it is
far lower a year later, a plug wants cleaning before the link fails.

## Questions

**The module claims to be 10GBASE-SR, and it is a copper one.** Some copper modules say so. Where it is known
from the part number, the page shows the right kind, with *from its part number* beside it.

**The limit for red is one for 10GBASE-SR. What of other modules?** They have limits of their own, printed in
their data sheets. Read the number, not only its colour.

**OPNsense offers "fec" for a LAGG. Is it the FEC of this page?** No. That one is a way to bundle ports.

## More

- [XGS: Ports](xgs-ports.md): the link and the speed of each cage
- [The pages, one by one](../guide/the-pages.md#xgs-transceivers): how this page came to be as it is
