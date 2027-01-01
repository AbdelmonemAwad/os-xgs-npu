<!-- reviewed: 2027-01-01 -->
# XGS: Network Report

A mail every morning, or every week, with what went on in your network: how much was used and by whom, what was
blocked, what is new. And a short mail at once when something breaks.

This page belongs to the plugin **os-netreport**. Install it from the **Plugins** tab of [XGS: Updates](xgs-updates.md).

## At a glance

| | |
| --- | --- |
| Where it is | **XGS: Network Report** in the menu |
| What it does | Sends reports at the times you set, and alerts as things happen |
| What it changes | Nothing on the network |
| What it needs | A mail server that takes the mail, for example the one of your provider |
| Where the reports stay | On your firewall. They go to the addresses you write here, and to nobody else |

## The first report

### 1. Tell it how to send mail

![The Settings tab: the name of the network, who gets the mail, and the mail server](../images/manual/network-report/settings.webp)

| | | |
| --- | --- | --- |
| 1 | **Network name** | Stands in the subject, so that you know which site writes |
| 2 | **Default recipients** | Who gets the alerts, and every report whose schedule names no **Recipients** of its own |
| 3 | **Mail server** | The one of **Services: Monit**, if you have set it up there. Else *Custom SMTP server*, and your provider's data below it |
| 4 | **Internet interface**, **Local network** | Which line is the Internet, and whose devices are listed |

Press **Save and send test message**. The mail has to arrive before you go on.

### 2. Make a schedule

![The Schedules tab: four reports, each with how often it goes out, its time, the period it covers and its language](../images/manual/network-report/schedules.webp)

1. Press **+** under the list.
2. **Name**, **Repeat** and **Time**: *Every morning*, daily, 07:30.
3. **Sections**: choose what stands in it. Few sections are read, many are not.
4. **Only when something needs attention**: tick it for a mail on bad days alone.
5. Save. The eye in its row shows the report as it is now, before anybody gets it.

### 3. Read it

![A report as it arrives in the mail](../images/manual/network-report/report.webp)

What needs you stands at the top. With **Compare with previous period** in its schedule, the traffic, the DNS queries
and the alerts say by how many percent they rose or fell since the period before.

## Alerts

On the **Settings** tab, under *Alerts*. Each comes once, and not again every minute:

| Alert | When |
| --- | --- |
| **Gateway down and back** | An Internet line fails, and when it works again |
| **New device alert** | A device joins your network that was never there before |
| **Repeated failed logins** | Somebody tries passwords on your firewall |
| **Intrusion prevention alerts** | The Intrusion Detection finds something of high severity. **Intrusion alert severity** lets the medium ones through too |
| **VPN tunnels down and back** | A tunnel that was up goes down |
| **Device reaching a command-and-control list** | A device of yours calls a server known for steering malware. Needs [Block Lists](block-lists.md) |

They can go to a telephone as well: through an **ntfy** server, or to a **webhook** of your own.

## A copy of your configuration, each week

**Send a weekly backup** mails the firewall's configuration, encrypted with a password you choose. Keep that password
somewhere else than on the firewall: without it nobody can open the copy, you included.

## When something is wrong

| You see | What to do |
| --- | --- |
| No mail arrives | **History** tab: the row says *Failed*, and why. *timed out*, or at an alert *no answer within 15 s*, means that the server's address or its port is wrong |
| A report has no devices | Set **Local network** to the network your devices are in |
| Too many mails | Take out the alerts you do not act on. *Only when something needs attention* helps with the reports |

## Questions

**In which language are the reports?** Each schedule has its own. The alerts have one of their own on the Settings tab.

**Can I send a report to somebody without my addresses in it?** Only all reports at once: **Mask addresses**, on the
**Settings** tab, puts a made-up value in place of every device and address, in your own reports and alerts as well.

## More

- [os-netreport](https://github.com/AbdelmonemAwad/os-netreport): the plugin, and every section of a report
