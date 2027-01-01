<!-- reviewed: 2027-01-01 -->
# XGS: Hardware Watchdog

Says why the appliance last restarted: because somebody asked it to, because the power went, because it was too hot, or
because it hung and freed itself.

This page belongs to the plugin **os-watchdog**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Hardware Watchdog** in the menu |
| What it does | Reads from the board why the last restart happened, and shows whether the watchdog is on |
| What it changes | Nothing on an XGS appliance. There the watchdog is switched in [XGS: Settings](xgs-settings.md#the-hardware-tab) |
| When to open it | The appliance restarted, and you do not know why |

## What the watchdog is

A small clock on the board. The system winds it up again every second. If the system hangs, nobody does, the clock runs
out, and the board restarts the appliance. So it comes back by itself, also when nobody is at home to pull the plug.

It is stopped at every orderly shutdown. What you switch off stays off.

## Why did it restart?

![The page: the watchdog is on, and the last restart was an ordinary one](../images/manual/hardware-watchdog/page.webp)

| | | |
| --- | --- | --- |
| 1 | **Hardware watchdog** | *armed*: it is on, and after how many seconds it acts. *not armed*: it is off. Switch it on in [XGS: Settings](xgs-settings.md#the-hardware-tab) |
| 2 | **Last restart** | The reason, as the board wrote it down |
| 3 | **When the fast path stops** | What happens if the coprocessor stops answering. Set in [XGS: Settings](xgs-settings.md) |

| It says | It means |
| --- | --- |
| *a reboot* | Somebody restarted it, or an update did |
| *power on* | It had no power, or was switched off |
| *power button* | Somebody pressed it |
| *hardware watchdog* | It had hung, and the watchdog brought it back |
| *overheating* | It was too hot. Look at its fans and at the air around it |
| *a restart without an orderly shutdown* | The system restarted itself without shutting down first, as after a crash. Send a report from [XGS: Problem Reports](xgs-problem-reports.md) |
| *an uncorrected hardware error* | The processor or the memory reported a fault. Send a report there too |
| *processor shutdown*, *a failed boot*, *reset pin* | Rare. Once is nothing. If it comes again, send a report |
| *maybe an earlier watchdog reset* | The note may be of an older restart, not of the last one |
| *not recorded* | The board kept no reason for this start |

## When something is wrong

| You see | What to do |
| --- | --- |
| *hardware watchdog*, once | Nothing. That is what it is there for |
| *hardware watchdog*, again and again | Send a report from [XGS: Problem Reports](xgs-problem-reports.md) |
| *overheating* | Look at [Fan Control](fan-control.md) |
| *cause not readable on this CPU* | The processor of this appliance keeps no such record that is understood. The watchdog works all the same |

## More

- [XGS: Boot Records](xgs-boot-records.md): how each start went, line by line
- [os-watchdog](https://github.com/AbdelmonemAwad/os-watchdog): on other computers, where this plugin switches the
  watchdog itself
