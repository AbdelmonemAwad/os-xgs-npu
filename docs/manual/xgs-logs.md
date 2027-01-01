<!-- reviewed: 2027-01-01 -->
# XGS: the three logs

Three pages show what was written down, by whom and when. They look alike, for all three use OPNsense's own viewer.
What differs is who wrote the lines.

## At a glance

| Page | Who writes there | Open it when |
| --- | --- | --- |
| **XGS: Log File** | The plugin itself and the drivers' watch, on the firewall | A setting did not take, a connection was cut, a fan or a power supply is not well |
| **XGS: Coprocessor Log** | The coprocessor's own programs, while it runs | A port behaves oddly, although the firewall finds nothing wrong |
| **XGS: Coprocessor Console** | The coprocessor from its very first moment, before its log exists | The front ports did not come up at a start |

All three are in the **XGS** menu, change nothing, and are read anew when you press the round arrow. An update that
failed says why on the **Installer log** tab of [XGS: Updates](xgs-updates.md), and the other plugins write into
OPNsense's own log, **System: Log Files: General**.

## Find what you are looking for

![XGS: Log File: the search field, the choice of severity, the choice of time, and the lines](../images/manual/xgs-logs/log-file.webp)

| | | |
| --- | --- | --- |
| 1 | The search field | A word from the line you look for: a port, an address, *fan* |
| 2 | The severity | It stands at **Warning** when you open the page: you see that and all that is worse. For everything choose **Informational** |
| 3 | The time | **Last day** at first. Choose **Last week** or **No limit** to look further back |
| 4 | **Process** | The program that wrote the line |
| 5 | **Line** | What it says. The newest stands on top |

The page is empty? Then there was nothing that serious in this time, and all is well. Choose **Informational**, and
the ordinary lines appear.

## The Coprocessor Log

![XGS: Coprocessor Log at Informational, with a search for Link: when a port's link came and went](../images/manual/xgs-logs/coprocessor-log.webp)

The coprocessor keeps its log in its memory alone, where the next start would wipe it out. So it sends each line to the
firewall as it is written, and the time beside it is the firewall's.

## The Coprocessor Console

![XGS: Coprocessor Console with a search for eth0: the coprocessor's own link comes up after a start](../images/manual/xgs-logs/coprocessor-console.webp)

What the coprocessor would show on a screen, if it had one. The severity stays empty here, for a console knows none.
Look here for the last words before a restart, and for the first ones after it.

## Send lines to somebody

Use the **Support bundle** on [XGS: Problem Reports](xgs-problem-reports.md) or the download on
[XGS: Boot Records](xgs-boot-records.md): there, addresses and serial numbers are taken out. The three logs show
them as they are.

## Questions

**How long are the lines kept?** As long as OPNsense keeps its other logs: **System: Settings: Logging**. Only the
Coprocessor Console goes by size: its last one to two megabytes, however old they are.

**What are the lines with `---NPUBEGIN---` and `[?2004h` in the Coprocessor Console?** The plugin's own questions to
the coprocessor, each with its answer. They are no fault. 1.0.0-beta.1 and older releases write them down; the release
after it leaves them out.

**I see the same warning every day.** Send it once, with [XGS: Problem Reports](xgs-problem-reports.md). If the
appliance had thought it a fault, a report is waiting there already.

## More

- [XGS: Coprocessor Ping](xgs-coprocessor-ping.md): does the coprocessor answer at all?
- [The pages, one by one](../guide/the-pages.md#xgs-log-file): how these pages came to be as they are
