<!-- reviewed: 2027-01-02 -->
# The system on an eMMC: its wear, and the settings that write less to it

On an XGS 87 installed onto its internal disk - a 16 GB eMMC, `mmcsd0`, which the plugin's own
driver `fchemmc` reaches ([installing onto it](step-by-step.md#on-an-xgs-87-installing-onto-the-emmc)) -
everything OPNsense keeps is written to that card: its logs, its graphs, its configuration, and the
plugin's own state. An eMMC wears with what is written to it, and it cannot be swapped like a USB
disk. This page says what **XGS: Overview** shows of the card's wear, and which of OPNsense's own
settings write less to it, each with what it costs
([#1218](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218)).

Nothing here is set by the plugin. Each setting is chosen on its own page; **Apply recommended** on
XGS: Overview sets XGS: Settings' own settings and none of these.

## The card's own estimate

From eMMC 5.0 on, a card keeps an estimate of its own wear in three bytes of its EXT_CSD, the 512
bytes of its settings and state (JEDEC JESD84-B50 and B51):

| byte | field | what it says |
|--:|---|---|
| 267 | PRE_EOL_INFO | the state of the reserved blocks that stand in for worn-out ones: 0x01 normal, 0x02 warning (80 % of them used), 0x03 urgent |
| 268 | DEVICE_LIFE_TIME_EST_TYP_A | the share of its estimated life used, for its memory of type A, ten points a step: 0x01 is 0 to 10 %, up to 0x0A, 90 to 100 %; 0x0B is beyond its estimated life |
| 269 | DEVICE_LIFE_TIME_EST_TYP_B | the same for its memory of type B |

0x00 in any of them is a value the card does not define. Byte 192, EXT_CSD_REV, says which eMMC
version the card follows: 7 is eMMC 5.0, 8 is 5.1. Before 7 the three bytes are not there.

**XGS: Overview** shows them under **Appliance health**, in rows of their own, **System disk**, only
where the system is on an eMMC: the card, its eMMC version and its size; **Estimated life used**, for
type A and type B, with a bar at the higher of the two; and **Reserved blocks**. Over 80 % used, or
the reserved blocks at their warning, is marked in amber; beyond the estimated life, or urgent, in
red - and from amber on, a line at the top of the page says so. Where the system is on a USB disk or
an SSD there are no such rows, whatever disks the appliance carries.

The card is read at each refresh of the page, by
[`scripts/xgs/emmc.py`](../../src/opnsense/scripts/xgs/emmc.py), and its answer is kept nowhere - a file
kept for it would be one more write to the card. FreeBSD 15.1 has no sysctl and no program in its base
system that gives a card's EXT_CSD: mmcsd(4) keeps a copy and shows none of it, and `camcontrol
mmcsdcmd` needs `MMCCAM`, which the GENERIC kernel does not carry. What it has is mmcsd's
`MMC_IOC_CMD` ioctl on `/dev/mmcsd0`
([mmc_ioctl.h](https://github.com/freebsd/freebsd-src/blob/releng/15.1/sys/dev/mmc/mmc_ioctl.h),
[mmcsd.c](https://github.com/freebsd/freebsd-src/blob/releng/15.1/sys/dev/mmc/mmcsd.c)), which sends
one command to the card. `emmc.py` sends CMD8, SEND_EXT_CSD, the read of one block of 512 bytes that
mmc(4) itself sends when the card attaches, on the device opened read-only, through which mmcsd
refuses any command that writes. [`scripts/xgs/ext_csd.py`](../../src/opnsense/scripts/xgs/ext_csd.py)
decodes the answer.

The same read, sent by the script posted in #1218, answered with no error and no hang on killahop's
XGS 87 on 2026-12-11, with its system on the eMMC: an eMMC 5.1, type A 10 to 20 % used, type B not
defined, the reserved blocks normal - the same as their reading under Linux on 2026-11-24, before
OPNsense ran on it ([their readings](../measurements/xgs87-killahop/ext-csd.md)). On 2027-01-02 the
rows themselves said the same there, with 1.0.0-beta.2, and the page opened as fast as before.

What is tested, and how: `tools/test-ext-csd.py` decodes killahop's Linux reading as it is, and
made-up values at every edge; `tools/test-emmc.py` checks what the card would be sent - the device
opened read-only, the command, its flags, one block, the structure in its 72 bytes - with a stand-in
that answers with killahop's reading, and the settings below from made-up `config.xml` files;
`tools/test-views.py` runs the page's own code for what the line of each setting says. What is not:
an appliance whose card reports more wear. The estimate moves in steps of ten points, so it says
little about a single setting: the way to see what a setting saves is to count the writes, below.

## The settings that write less to it

XGS: Overview lists, in the last row of **System disk**, those of these that differ on the appliance,
each with a link to its page, with what it is now and what is suggested, and says when one saved
since the boot still waits for a reboot. The remote target and the preserved files write nothing less
by themselves: they are listed only while the `/var/log` RAM disk is on. OPNsense's defaults are the
second column's opposite, except where it says so.

| Setting, and its page | Suggested | What is written less | What it costs | Takes effect |
|---|---|---|---|---|
| **/var/log RAM disk**, System: Settings: Miscellaneous | on | every log, OPNsense's and the plugin's under `/var/log/xgs`: written to memory | every log is lost at a reboot, the boot's own lines and the boot hooks' with them; the memory disk can take half the memory by default | at the next boot ([rc.subr.d/var](https://github.com/opnsense/core/blob/26.7.11/src/etc/rc.subr.d/var)) |
| **/tmp RAM disk**, the same page | on | temporary files: written to memory | memory, up to half by default, as `/tmp` fills; `/tmp` is emptied at each boot either way | at the next boot ([rc.subr.d/tmp](https://github.com/opnsense/core/blob/26.7.11/src/etc/rc.subr.d/tmp)) |
| **Swap file**, the same page | off, as OPNsense leaves it | paging to `/usr/swap0`, and the 2 GB file itself, written when it is made | nothing to page out to when memory runs short | at the next boot ([rc.subr.d/swapon](https://github.com/opnsense/core/blob/26.7.11/src/etc/rc.subr.d/swapon)) |
| a **Remote** target, System: Settings: Logging | one at least | nothing by itself: the local logs are still written | none on the card; it is what keeps the logs past a reboot while `/var/log` is in memory - the coprocessor's log goes there too | at once ([Syslog.xml](https://github.com/opnsense/core/blob/26.7.11/src/opnsense/mvc/app/models/OPNsense/Syslog/Syslog.xml)) |
| **Maximum preserved files**, System: Settings: Logging | 7 or fewer (31 by default) | nothing per day; less of the card held by old logs, and less of the memory under a `/var/log` in memory | a week of old logs rather than a month | when OPNsense next archives its logs, one file a day for each ([log_archive](https://github.com/opnsense/core/blob/26.7.11/src/opnsense/scripts/syslog/log_archive)) |
| **Enabled**, Reporting: Health | off | its graphs' files in `/var/db/rrd`, written every minute ([core.inc](https://github.com/opnsense/core/blob/26.7.11/src/etc/inc/plugins.inc.d/core.inc#L315), [updaterrd.php](https://github.com/opnsense/core/blob/26.7.11/src/opnsense/scripts/health/updaterrd.php)) | Reporting: Health draws nothing new | at once ([SystemHealth.xml](https://github.com/opnsense/core/blob/26.7.11/src/opnsense/mvc/app/models/OPNsense/Diagnostics/SystemHealth.xml)) |
| **Capture local**, Reporting: NetFlow | off, as OPNsense leaves it | the flows it logs in `/var/log/flowd.log`, with up to ten older files of about 10 MB each beside it - in memory while `/var/log` is - and the figures Reporting: Insight draws, kept in `/var/netflow` ([flowd_aggregate.py](https://github.com/opnsense/core/blob/26.7.11/src/opnsense/scripts/netflow/flowd_aggregate.py)) | Reporting: Insight shows none | at once ([Netflow.xml](https://github.com/opnsense/core/blob/26.7.11/src/opnsense/mvc/app/models/OPNsense/Diagnostics/Netflow.xml)) |

`emmc.py` reads them as OPNsense does: a RAM disk or the swap file is on where `config.xml` has its
element under `system`, as
[system_advanced_misc.php](https://github.com/opnsense/core/blob/26.7.11/src/www/system_advanced_misc.php)
writes it; a setting of a model that `config.xml` does not hold has the model's default. Whether a RAM
disk is mounted now, it reads from `mount -p`, and says so where the two differ. The plugin's
`contract.json` holds the files and lines of OPNsense's these rest on, read against every OPNsense
release.

### What the plugin itself writes

The plugin's own cron jobs, most of them every minute, keep their state in small files under
`/var/db/os-xgs-npu`, each written whole and renamed into place: the lists and floods cut, the
Captive Portal's clients, the TLS fingerprints, unusual traffic while **Watch for unusual traffic** is
on, and the coprocessor's health every five minutes. Neither RAM disk covers that directory, and how
much it writes in a day has not been measured. Its logs are under `/var/log/xgs`, which the `/var/log`
RAM disk covers.

## Counting the writes, on an XGS 87

What a setting saves can be counted on the appliance, in its shell, with FreeBSD's own `iostat`: the
second report is the hour's average, in KB written per second (`kw/s`).

```sh
iostat -d -x -w 3600 -c 2 mmcsd0
```

Once with the settings as they are, once after each one changes - a RAM disk or the swap file after a
reboot - with the same traffic through the appliance. Not run yet on an XGS 87.
