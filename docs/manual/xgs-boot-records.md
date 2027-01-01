<!-- reviewed: 2027-01-01 -->
# XGS: Boot Records

Every start of the appliance, kept: its eight stages, how long each took, and everything it said on the way. When a
start goes wrong, or takes longer than it used to, you can read afterwards what happened.

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Boot Records** in the menu |
| What it shows | The last ten starts, and every one that failed |
| What it changes | What the screen shows while the appliance starts, and how many records are kept |
| When to open it | After a restart that you did not ask for, or when a start fails or gets slow |
| How fresh it is | The newest start is there a moment after it has ended |

## How did the last start go?

![The Boot Records page: four cards, then a row for each start with its result, its time and its stages](../images/manual/xgs-boot-records/page.webp)

| | | |
| --- | --- | --- |
| 1 | **This boot** | How the start you are running on went, and how long it took |
| 2 | **Last failure** | The last start that failed, if one is kept |
| 3 | **Result** | *PASS*: every stage did. *FAIL*: one did not. *Did not finish*: the power went, or it hung |
| 4 | **Took** | From the kernel to the sign-in. About two minutes are usual. Compare it with the others |
| 5 | **Keep** | Tick it, and this record is not cleared away with the old ones. A failed start is kept without it |
| 6 | **Stages**, **Lines** | Open this start: by its stages, or by every line |

## A start failed

### 1. Which stage was it?

![The stages of one start, each with its result and its time](../images/manual/xgs-boot-records/stages.webp)

Press **Stages** in its row. A stage opens with a click and shows its own lines. The one that failed names what it
was: a script, a service, or a step of the coprocessor.

| Stage | What happens in it | If it fails |
| --- | --- | --- |
| **Kernel and hardware** | FreeBSD finds the disk, the memory and the cards | The appliance itself: ask for help with the download below |
| **Coprocessor** | The front ports are brought up | Restart once. If it fails again, [XGS: Problem Reports](xgs-problem-reports.md) has a report to send |
| **System** | The files, the clock, the configuration | Read the line that failed |
| **Firewall** | The rules are loaded | Read the line that failed, then look at **Firewall: Rules** |
| **Network interfaces** | Every port gets its address | Look at the interface that the line names |
| **Services** | DNS, DHCP, VPN and the others | Start the service again under **System: Diagnostics: Services** |
| **Plugins** | What you installed besides | Open that plugin's own page |
| **Ready** | The sign-in appears | |

A stage that fails does not stop the start. The appliance goes on, without that one part.

### 2. Read the lines

![Every line of one start, with a search](../images/manual/xgs-boot-records/lines.webp)

**Every line** has a search field. Look for *error* or *failed*, or for the name of the service.

### 3. Ask for help

**Download** gives you the start as a file. *HTML* can be read by anybody in a browser. Addresses, names, keys and
serial numbers are taken out of it before it leaves the appliance.

## What the screen shows during a start

**Boot screen**, on the second card, is for the screen or the console cable. Choose, then press **Save**. It holds from
the next start on:

| Choice | You see |
| --- | --- |
| **Stages** | Eight short lines, each with *PASS* or *FAIL* |
| **Lines on failure** | The same, and from a failure on every line |
| **Every line** | All of it, as OPNsense has always shown it |

If the screen stays empty during a start, restart, and choose **Boot screen** and **Every line** in the boot menu.
That holds for this one start.

## How many are kept

Ten starts, thirty days and 5 MB, whichever comes first; the tab **Keeping and reports** changes that, with a
**Save** of its own. A start that failed stays until you delete it. **Delete** asks first, and cannot be undone.

## Questions

**There was a restart in the night. What was it?** Look at [XGS: Problem Reports](xgs-problem-reports.md) first:
*restart without shutdown* there means that the power went, or that the appliance hung while it ran. Here each row
tells only about its own start: *Did not finish* means that one was cut short.

**The start takes much longer than two minutes.** Open **Stages** and compare the times with an older start. It is
mostly one stage. On *Coprocessor*, *taken up again 1 time(s)* means that it did not come up at the first try: that
costs two minutes, and is no fault as long as it stays rare.

**The very first start says "templates...failed".** That is OPNsense's own, at every first start from the factory
settings. It is not counted.

## More

- [The boot screen](../boot-screen.md): how it works
- [The pages, one by one](../guide/the-pages.md#xgs-boot-records): how this page came to be as it is
