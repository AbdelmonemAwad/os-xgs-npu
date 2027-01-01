<!-- reviewed: 2026-10-17 -->
# The appliance in OPNsense's own settings

Written 2026-10-17, from OPNsense's System: Settings: Miscellaneous page read option by option
against these two appliances: what each option means on an XGS 3300 and an XGS 136, what this
plugin sets, and what it leaves alone and why. Nothing of the coprocessor goes into that page - it
is core and calls no plugin hook ([offload-is-a-setting.md](offload-is-a-setting.md)); the
coprocessor's own settings are on its own page ([coprocessor-section.md](coprocessor-section.md)).

| option | on these appliances | what the plugin does |
|---|---|---|
| Cryptography: hardware acceleration | the list offers hifn, padlock, qat and safe, and none of them is in either box; AES-NI is always used | nothing |
| Thermal sensors | both hosts are AMD Family 17h, and `amdtemp` attaches to both | **sets it to amdtemp, once** |
| Power savings: PowerD | off; the CPUs run at their top P-state | nothing - measured below |
| Swap file | both have an 8 GB swap partition already | nothing |
| /var/log and /tmp in memory | ZFS on an SSD with TRIM in both | nothing |
| Startup and shutdown beep | `/dev/speaker` attaches on both | nothing - ~~whether a speaker is fitted is not known yet~~ none is heard on the XGS 3300 |

## Thermal sensors: amdtemp

The two hosts are an AMD Ryzen Embedded V1780B (XGS 3300) and an R1606G (XGS 136), and `amdtemp`
attaches to both as "AMD Family 17h CPU On-Die Thermal Sensors": **38.6 C and 53.6 C** at idle on
2026-10-17. With it set, OPNsense loads the module at every boot - after a reboot of the XGS 3300 the
same day the CPU read 40.2 C with no amdtemp line left in `loader.conf.local` - and the CPU's temperature reaches
its own dashboard; the page shows it as set, and the owner changes it there.

`scripts/xgs/defaults.php` sets it when the plugin is installed, once, and only when nothing is
chosen on the page: an AMD host, the module present, and the module attached after loading it.
Its name is then recorded in `/conf/os-xgs-npu-defaults`, so an owner who sets the page back to
None afterwards is not overridden by the next install or update. Run on both appliances on
2026-10-17: `--check` said what it would set, the run set it, a second run left it.

A factory reset empties `/conf`, and the record goes with it. Since 2026-11-06 the start hook
`74-xgs-defaults` runs the script again at the first boot without the record, as the installer does;
until then nothing did before the plugin's next install or update. At a boot of the XGS 136 on
2026-11-06 with the record moved aside, it found amdtemp already chosen, left it as it was
("thermal_hardware: the owner chose amdtemp - left as it is", tag `xgs-defaults`), and wrote the
record again; at every other boot it reads the record's name and stops.

The record alone does not decide any more. When it says the setting was set and the configuration
no longer has it, the script looks in OPNsense's own history (`/conf/backup`) for the save that took
it out - the one after the newest backup that still has it - and only a save of the Miscellaneous
page itself counts as the owner's None - and so does the owner's own restore: a configuration taken
back from the history, sections restored, or a whole configuration restored, whether System:
Configuration: Backups flushed the history after it or kept it. Anything else - a
script's save over it - is not the owner's choice: the next install or update sets it again and says
which save took it out. Until 0.1.0-alpha.15.1 the record alone decided, and an XGS 107w whose
configuration had lost the setting went without its CPU temperature from its next boot on (#890).
When the history does not show that save - it no longer reaches back so far, or a backup on the way
cannot be read - the setting is left as it is.
`verify.sh` says how to set it on the page, and what the script found. On the first XGS 3300 on
2026-11-07: taken out by a script's save, the script named it and set amdtemp again; taken out by a
save of the Miscellaneous page, it left None as it was.

Before this, the installer loaded amdtemp from a line it wrote in `loader.conf.local`, on the XGS
3300 only, and the Miscellaneous page said None while the module was loaded. The installer now takes
that line out once OPNsense's setting carries the module - on the XGS 3300 only, because the XGS
136's `loader.conf.local` was written by hand and is left as it is.

## IPsec in the engine: its loader tunables

XGS: Settings offers IPsec in the engine and its tunnel flows on by default since 2026-11-14, and the
driver reads both from loader tunables - rows of System: Settings: Tunables, `hw.octep.ipsec_on` and
`hw.octep.ipsec_flows` on the XGS 3300, `hw.npuep.*` on the XGS 136 - which `scripts/xgs/apply.php`
wrote, at the owner's first Apply. Until then a new install showed IPsec on and ran without it.

So the rows are written where no row sets them and the plugin's settings are not saved yet: by the
model's migration to 1.3.0 on a new install, which runs before `defaults.php`, and by `defaults.php`
at the first boot after a factory reset, when no migration runs - once, recorded as `ipsec_tunables`
in `/conf/os-xgs-npu-defaults`. A row already there, and an appliance whose settings are saved, are
left as they are; XGS: Overview offers the recommended settings there. The driver has them from its
next load (`tunables-kenv.sh`). Tried on both appliances on 2026-11-14 in memory, with the
configuration never saved.

## PowerD, measured

Off is OPNsense's default, and both appliances run that way: `hwpstate` holds the CPU at its top
P-state, 3350 MHz on the XGS 3300 (levels 3350, 2300, 1600) and 2600 MHz on the XGS 136 (2600,
1700, 1400). PowerD in `hiadaptive` lowers the clock while the CPU is idle and raises it under load.

Measured on the XGS 3300 on 2026-10-17, PowerD started by hand in `hiadaptive` and stopped after,
the configuration untouched. TCP to and from the host itself - iperf3 on the appliance, the PC
across the 10G link to F1, four streams for 15 seconds - so the host's own CPU carries every
packet; at MTU 1500 that is the limit, at 9000 the link is.

| PowerD | MTU | PC to the 3300 | the 3300 to the PC | images |
|---|---|---|---|---|
| off | 9000 | 9.88 Gbit/s | 9.59 Gbit/s | [in](../images/measurements/powerd-2026-10-17/01-off-pc-to-3300.png), [out](../images/measurements/powerd-2026-10-17/02-off-3300-to-pc.png) |
| off | 9000 | 9.90 Gbit/s | 9.20 Gbit/s | a repeat; meant for MTU 1500, but the PC refused the change without administrator rights |
| off | 1500 | 5.31 Gbit/s | 5.42 Gbit/s | [in](../images/measurements/powerd-2026-10-17/05-off-pc-to-3300-mtu1500.png), [out](../images/measurements/powerd-2026-10-17/06-off-3300-to-pc-mtu1500.png) |
| hiadaptive | 1500 | 5.36 Gbit/s | 5.35 Gbit/s | [in](../images/measurements/powerd-2026-10-17/07-on-pc-to-3300-mtu1500.png), [out](../images/measurements/powerd-2026-10-17/08-on-3300-to-pc-mtu1500.png) |
| hiadaptive | 9000 | 9.91 Gbit/s | 9.76 Gbit/s | [in](../images/measurements/powerd-2026-10-17/09-on-pc-to-3300-mtu9000.png), [out](../images/measurements/powerd-2026-10-17/10-on-3300-to-pc-mtu9000.png) |

MTU 1500 was set on the appliance's end of the link, F1, through OPNsense, and put back to 9000
after; the PC then advertised and used a segment of 1460 bytes. A first attempt with iperf3's own
segment size option failed on both ends ("unable to set TCP/SCTP MSS") and measured nothing.

The round trip, 100 pings 0.2 s apart from the PC: **0.977 ms** on average with PowerD on (0.594
to 1.444), **1.023 ms** with it off (0.738 to 1.281).

At idle, sampled every 20 seconds - the CPU's die (amdtemp), and the board's CPU, NPU and inlet
readings from the CPLD:

| PowerD | clock | die | board CPU | NPU | inlet | fans |
|---|---|---|---|---|---|---|
| off | 3350 MHz | 37.6 - 37.7 C | 37 C | 69.6 C | 27 C | 6900 - 7200 rpm |
| hiadaptive, after 4 minutes | 1600 to 3350 MHz | 37.0 - 43.1 C | 37 - 43 C | 68.5 - 69.6 C | 26 - 27 C | 6900 - 7200 rpm |

The clock under PowerD jumps to the top for the sample itself, and the 43 C reading was taken with
the load average still at 0.9 from the run before.

**What this says:** on the XGS 3300 PowerD cost nothing measurable - not throughput where the CPU
is the limit, not the round trip - and bought nothing measurable either: the idle temperatures are
within a degree, and the fans did not slow. What it saves in power was not measured, because there
is no meter on this bench. So the plugin leaves it as OPNsense leaves it, off, and the owner may
turn it on. Not measured on the XGS 136.

## Swap, and the logs in memory

Both appliances have an 8 GB swap partition from the installer (`/dev/ada0p3` on the XGS 3300,
`/dev/gpt/swap0` on the XGS 136), so the page's 2 GB swap file adds nothing. Both run ZFS on an SSD
that takes TRIM - a 256 GB LITEON L8H-256V2G-41 in the XGS 3300, a 120 GB Transcend MTS420S in the
XGS 136 - with `/var/log` and `/tmp` as datasets of their own. Putting either in memory would save
little wear on an SSD and would lose the logs at every reboot, which is when this plugin's boot
hooks write the lines that say what the coprocessor did. Left off.

## The beep

`/dev/speaker` is there on both, but `spkr` attaches to the PC timer that every x86 board has, so
it says nothing about whether a speaker is fitted. The beep at boot and shutdown runs either way;
~~whether it is heard is to be checked by ear. Until then the option is left as it is.~~ Listened for
through a reboot of the XGS 3300 on 2026-10-17: no beep. With nothing to hear,
the option changes nothing there that anyone would notice, and is left as it is. The XGS 136 has not
been listened to.

## The hardware watchdog

Both hosts carry the AMD FCH watchdog timer, and FreeBSD's `amdsbwd` attaches to it on each:
`amdsbwd0: <AMD FCH Rev 41h+ Watchdog Timer> at iomem 0xfed80b00` on the XGS 3300 (2026-10-12) and
on the XGS 136 (2026-10-17). OPNsense has no page for it and nothing arms it, so until now a host
that stopped scheduling stayed stopped until somebody pulled the power.

The coprocessor's Settings page now has **Hardware watchdog**, on by default since 2026-10-17. `scripts/xgs/watchdog.sh` loads the driver and starts `watchdogd -t 136 -s 1`: the
timer is patted every second and restarts a host 131 seconds after its last pat, or 161 where the record
below is armed. The timer's driver rounds what watchdogd asks for up to a power of two, so 136 gives the
same 131 seconds as the 128 that were asked for until that record was added. The start hook
`08-xgs-watchdog` arms it at the end of every boot, and the stop hook `23-xgs-watchdog` disarms it at
every shutdown once the kernel follower's rebuild is over - `20-octep`, and os-kernelfollow's
`21-kernelfollow`, each up to ten minutes on the reboot that brings a new kernel - watchdogd disarms
the timer only when it is asked to stop, and a timer left armed through a halt would reset the
appliance two minutes after it was told to power off. Until 2026-11-06 the hook was `05-xgs-watchdog`,
first of all, and a host that stopped in the rebuild was not reset; the coprocessor's watch
(`22-xgs-feeder`, until then `07-xgs-feeder`) now stops after the rebuild too. The order at a restart
of the XGS 136 on 2026-11-06, as its console printed it: octep, kernelfollow, xgs-feeder, xgs-watchdog.
Apply on the page arms or disarms it at once.

Since 2026-11-17 `install/install.sh` arms it too, on every install and update - one by hand, an
image's first-boot hook, XGS: Updates - with `watchdog.sh start`, as the start hook does, so an
appliance is watched before its first reboot. It does so as soon as the script and its two hooks are in
place, before the driver is built and the rest is copied, so a failure later in the run does not leave
the host unwatched. Until then an install left it to the start hook, and OPNsense's `rc.syshook` finds
a level's hooks once, before it runs any: the hook a first install put in place ran only at the next
boot, so a first install by hand on a running OPNsense, the live session of an image's install medium
and the first session of a nano image ran unwatched until a reboot. The install says what it did under
**hardware watchdog** and goes on whatever the answer: armed; armed already - an update, whose
watchdogd runs on as it is, or is started again where the release before had started it for another
time; os-watchdog's watchdogd taken over; off in the settings; no timer on the host. os-watchdog stands
aside while this plugin is installed, so its watchdogd - running where that
plugin armed the timer first - is stopped and this plugin's started in its place: left running, it
would be stopped by the next Apply on its page, and none started after it. A watchdogd started by hand
keeps the timer: `watchdog.sh` says it is held by another watchdogd and starts none beside it, at boot,
at Apply and at install alike. One started with `-n`, a dry run that never opens the timer, is not
counted. One on the kernel's software timer only (`--softtimeout`) is left to as well, and said to leave
the hardware timer unarmed: the kernel refuses to switch between the two timers while either is armed,
so a watchdogd started beside it would only fail. Tried on 2026-11-17 on the second XGS 3300 and the
XGS 136, `install.sh` run by hand from a copy of the tree: a first install armed the timer, an update
found it armed and left its watchdogd running, os-watchdog's watchdogd was taken over, one started by
hand was left the timer, a dry run was not counted, and a watchdogd started by hand beside one on the
software timer was refused by the kernel (`setting WDIOC_SETSOFT 0: Invalid argument`); after a
reboot the stop hook had disarmed the timer and the start hook armed it again, and the last restart
read as a reboot. The steps on the XGS 136 again, photographed:
[watchdog-install-2026-11-17](../measurements/watchdog-install-2026-11-17.md).

Measured 2026-10-17: armed, disarmed and armed again by hand on both appliances; then through a
reboot of the XGS 3300 with nothing done by hand - the stop hook ran at 14:24:53, the start hook at
14:27:27, and the timer was armed one second later. That the timer restarts a host that has stopped was
tried on 2026-12-29, on the XGS 136 and the second XGS 3300: with watchdogd stopped on purpose, both were
restarted about 130 seconds later ([host-stop-2026-12-29](../measurements/host-stop-2026-12-29.md)). Whether it
did, when a host restarts without a shutdown, is recorded at the next boot since 2026-10-18: bit 25 of the
chipset's reset record, which the problem report of that restart names (docs/problem-reports.md).

**What a stop leaves.** The timer restarts a host that has stopped, and until this was added nothing said
why it had: three restarts of the XGS 136 left no line of their own
([988](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/988),
[1005](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1005),
[1297](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1297)). `watchdog.sh` now calls
`scripts/xgs/stop_record.py` each time it has armed the timer, and that gives FreeBSD's own debugger
four scripts, tells the kernel when to run them, and gives the timer thirty seconds more. Nothing of it
runs while the host runs; it holds 2 MiB of memory for the debugger's output. What is written, and when:

| what stops | what is written | when |
|---|---|---|
| the kernel panics | the thread that panicked and what each processor ran, and then over it the whole: every process and thread | at once |
| the host's programs, watchdogd among them, while the kernel's clock runs | the same | 131 s after watchdogd's last pat, when the timer alone would have restarted the host |
| the kernel's clock too | nothing: neither can run | |

The timer restarts the host in each of the three, as it did before, and now 161 seconds after the last pat
where it was 131. So the chipset still has such a restart down as its watchdog's, and what is said of one
goes on being said: the Last restart card of XGS: Overview, os-watchdog's line, os-netreport's alert. One
restart is still the debugger's: a kernel that panics with the serial port as its only console has printed
everything before the timer's end ([measured](../measurements/panic-record-2026-11-05.md)).

The consoles show the thread that panicked, then nothing for the seconds the record takes, then the
processes and the threads until the host is restarted, as OPNsense's own script prints them. With a disk
that no longer answers, that thread on the serial port is all that is left of a panic.

It goes to the dump device, where a panic's dump goes; the next boot's savecore puts it in `/var/crash`
as `textdump.tar.N`, and the problem reporter makes a report of it ([a host that
stopped](../problem-reports.md#a-restart-without-a-shutdown)). OPNsense's own crash reporter (System:
Firmware: Reporter) shows the same file, as it does a panic's, and OPNsense's status says so until it is
dismissed there.

OPNsense's own script for a panic, `kdb.enter.default`, is left as it is. It prints every thread on both
of the kernel's consoles, the serial port and the VGA one, for longer than the timer waits, so with these
two a panic left nothing ([panic-record-2026-11-05](../measurements/panic-record-2026-11-05.md)); the new
script holds the consoles back while the debugger writes, and writes the short part first. A debugger that
does not come to its end, as with a disk that no longer answers, is ended by the timer in the same 161
seconds.

**No host is restarted that the timer alone would have let live.** The debugger's script cannot let a host
go on once it has been entered, so the kernel enters it no sooner than the second in which the timer
would have restarted the host by itself. watchdogd runs at the highest priority a program can have and
with its memory locked, and one pat is enough to start the count again: a host that is only slow goes on
patting, and one that runs again after two minutes lives, as it did. The longest time between two pats on
a busy host was one second on 2026-12-30: the XGS 136 was read for 25 minutes and the second XGS 3300 for 12,
with 12,000 and 10,000 new connections a second through them and the Intrusion Detection on.

The thirty seconds more are for the record of a stop. `stop_record.py` writes them to the timer's count
register through `/dev/mem`, as `reset_reason.py` does with the reset record in the same page of the
chipset's registers; FreeBSD's driver writes that register when watchdogd's time changes and at no pat
between. The script then looks at the count after a pat. Where it does not show the longer time, or where
the timer is not AMD's, the timer has its own time back, a panic alone is recorded, and the log says so.
Nothing else touches the timer, and the debugger's scripts least of all: were it to run on through the
restart it causes, until its driver stops it some two minutes into the next boot, a few seconds in its
registers could restart the appliance in its firmware again and again. They never hold less than the 131
seconds they held without a record. On the XGS 136 and the second XGS 3300 it did not run on: the next boot
found it stopped, its count at 0, each time ([host-stop-2026-12-29](../measurements/host-stop-2026-12-29.md)).

Nothing is armed where there is no dump device, where somebody else has loaded a debugger's script for the
watchdog, or where another watchdogd holds the timer; a panic is left to a script of somebody else's, and
to the full dump OPNsense asks for with its debug kernel. Nor is anything while ten dumps lie in
`/var/crash`: OPNsense keeps each one there until it is dismissed (System: Firmware: Reporter), and a host
that panics in every boot would fill its disk. `watchdog.sh status` and the support bundle's
`watchdog.txt` say what is armed. The setting switched off takes it all away again, the memory at the next
boot. Tested with a stand-in for the debugger, its limits and the timer (`tools/test-stop-record.py`), and on
an XGS 136 and an XGS 3300 that were stopped, and made to panic, on purpose
([host-stop-2026-12-29](../measurements/host-stop-2026-12-29.md)).

**When the fast path stops**, beside it since 2026-10-22, is the same kind of choice one level down:
the host is running and the coprocessor's fast path is not. The driver asks the fast path every five
seconds and takes it as stopped after 30 seconds without an answer
([the heartbeat](../measurements/heartbeat-2026-10-22.md)); every frame through the front ports goes
through the fast path, so while it is stopped nothing passes, and the host has no connection it could
take back and carry on its own. **"Take it up again, or restart", the default since 0.1.0-alpha.8.6**
(#768): the driver stops reading the coprocessor the moment its fast path is taken as stopped - a read
while the coprocessor resets and boots again never completes, and froze the XGS 3300's host until its
hardware watchdog restarted it - and `scripts/xgs/fastpath.py` has `scripts/xgs/recover.sh` take it
up again in place, the host running: the coprocessor restarted by its own watchdog or, on the ARMADA
family, by the host (on the OCTEON TX family, one whose watchdog has not restarted it is asked to by its
own console - ~~written, not yet seen needed~~ measured on 2026-10-26, see below); the driver brought up
again; OPNsense's interfaces reloaded - for at most 300 s since 2026-11-30 (#984): a reload still running
then is ended, and the recovery goes on with a warning naming the step it waited in, what it left waiting
and what holds the lock it waits for ([measured](../measurements/recover-reload-limit-3300-2026-11-30.md));
the management link given its address again in the background,
and since 2026-11-06 the ten switch ports' frame limit set again behind it (`scripts/xgs/switch-jumbo.sh`):
the coprocessor's own boot sets them back to 2,048 bytes, and until then they stayed there until the
host's next boot, while the Ports page still said "confirmed" (measured on the first XGS 3300: all ten
read `0x1480` after a recovery in place).
`verify.sh` says it too, since 2026-11-08, on either family: a failure of the chain to the front ports
when the driver has taken the coprocessor as gone (`dev.octep.0.gone`, `dev.npuep.0.gone`) or the
heartbeat is dead (`heartbeat.state`), with how long it has not answered, `dead_ms` and the stops since
the driver loaded (`heartbeat.deaths`), and this setting and `recover.sh` as what to do; "ok" while it
answers, worth a look while it is late or on a driver without the heartbeat. Until then an XGS 3300
whose fast path had stopped, its twelve ports there and carrying nothing, was told "9 passed, 0 failed".
Measured before it was the default, a coprocessor hung on purpose (its fast path and its watchdog
feeder stopped): every port back and the heartbeat answered 102 s after the hang on the XGS
136, 190 s on the first XGS 3300, the host never restarted. If that does not bring the fast path back,
the appliance is restarted, as below - ~~which is what an OCTEON TX appliance with IPsec associations on
its coprocessor gets: the module cannot be unloaded once the kernel's ESP transform points into it, so
the second XGS 3300 (vendor version 22, its tunnels offloaded) was restarted cleanly 103 s after the
hang, its host never frozen~~. Until 2026-10-26 an OCTEON TX appliance with IPsec associations on its
coprocessor got that restart: the module cannot be unloaded once the kernel's ESP transform points
into it. Now its device is detached and attached again with the module loaded, and both XGS 3300s were
taken up in place with their tunnels on the coprocessor
([photographed](../measurements/coprocessor-recovery-2026-10-26.md#with-ipsec-associations-on-an-octeon-tx-coprocessor)).
That detach, which the driver can refuse with "try again" - an IPsec association being put on the
coprocessor, a ring still being serviced - is asked again since 2026-11-06, six times five seconds
apart, where its first refusal restarted the appliance. And since then OPNsense's reload
counts on both families: one that did not run to its end - PHP stopping in it - is a recovery not done,
~~and the appliance is restarted~~ (corrected 2026-12-29: it was restarted only at the next stop, and an
error in the system log said so since 2026-12-28), where until then the heartbeat alone said the recovery was
done. What follows such a reload since 2026-12-30 stands below (#1502). Both
were found in a review of the code. A refused detach asked again and a reload that stops are tested
with stand-ins (`tools/test-recover.py`); on an appliance, a recovery whose reload ran to its end -
the first XGS 3300, 2026-11-06, its fast path stopped on purpose and taken up again in 279 s. "Say so, and nothing more", ~~the default,~~ leaves the driver's lines in
the system log and a problem report (`fast-path-stopped`). "Restart the appliance after 2, 5 or 10
minutes" has `scripts/xgs/fastpath.py`, run every minute, restart it cleanly once the fast path has
gone that long without an answer - the problem report collected first, ~~so it goes out with the boot
it happened in~~ found and queued, not sent: every frame goes through the fast path that has stopped,
so a send could only fail, and until 2026-11-06 a recovery or a restart waited up to 120 s for those
sends with reporting automatic; the next boot sends it, and after a recovery in place it is sent
behind it (#1072, F6) - and never more than three times in 24 hours, so an appliance whose coprocessor does
not come back stays up for somebody to look at. ~~The default is off as the vendor's is~~ Until
0.1.0-alpha.8.6 the default was to say so and nothing more, as the vendor's is: its host panics
the box after 120 seconds without an answer, with that switched off unless asked for. A configuration
saved with that choice keeps it. On the XGS 136
the fast path does not answer the heartbeat message, so ~~it is not asked and nothing here acts~~ since
2026-10-23 the answer there is the message being taken off the host's queue by the fast path - the
same states, the same setting ([measured](../measurements/heartbeat-2026-10-22.md#the-answer-on-this-family-the-beat-taken)).

**A fast path that answers is not yet a front port that works.** On the ARMADA family the coprocessor's
network agent brings the front ports up, and the coprocessor starts it once, as it boots. After one reset
of an owner's XGS 136, on 2026-12-06, the heartbeat answered and nothing was seen of the agent: no front
port came up in the minute and more before that host itself stopped, for a reason not known
([1297](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1297)).
A recovery asked for the heartbeat alone, so one that ended like that counted as done. Since 2026-12-27
`recover.sh` waits for the agent too: when the driver has not found it a minute after the ports are back,
the driver is unloaded and the coprocessor reset once more - once in a recovery, never while the heartbeat
does not answer, and not after the recovery's sixth minute. And a recovery of either family that ends
without a front port that works has failed, whatever the heartbeat says: its last line says `no front port
works`, and the appliance is restarted for it, within the same three times in 24 hours, with the reason in
the system log.
On the OCTEON TX family that is a driver whose bring-up did not finish, which was left as it was until then.
Each case is tested with stand-ins (`tools/test-recover.py`, `tools/test-fastpath.py`), and the agent's was
tried on an XGS 136 on 2026-12-28
([a recovery without the agent](../measurements/coprocessor-agent-2026-12-28.md#a-recovery-without-the-agent)).
An appliance that starts without its agent ~~is not reset again~~: XGS: Overview says "Port
control ready: no" there, and ~~a restart is what brings its ports up~~ since 2026-12-29 the driver goes on
asking: the ports come up when the agent answers
([measured](../measurements/agent-silent-2026-12-29.md)). ~~And a restart is needed only where it never does~~
Where it never does, the next paragraph is what happens.

**No front port at all while the fast path answers** (#1503). Since 2026-12-30 the check each minute looks for
that too: on the XGS 87 to 138 a network agent that did not come with the coprocessor's boot, answers nothing
or refuses every port; on the XGS 2100 to 3300 a driver whose bring-up ended before it made the front ports. With
the setting at its default the coprocessor is taken up again in place for them after five minutes
(`recover.sh ports`), once in a boot and as one of the day's six recoveries. Nothing has made the driver let
go of the coprocessor there, so on the XGS 87 to 138 it is unloaded first and the reset comes behind it, and on
the others it is told to let go and the coprocessor's console is asked for a restart. While a recovery runs the
problem reports leave the driver alone, which is away for a part of it. Where no front port works
after it, the appliance is restarted: within the same three times in 24 hours, and three times in all until a
front port works again. With 2, 5 or 10 minutes chosen it is restarted after that time, after five minutes at
the earliest, and with "Say so, and nothing more" nothing is done. Nothing of this happens while an update is being
installed, which the owner of an appliance without front ports does over MGMT: the next minute's check behind its end
sees to it.

The five minutes are the host's own clock, which no step of the time moves, and they begin anew while a front
port has a link, as `ifconfig` has it: whatever the driver says of such a port, the host sends through it, and
nothing here cuts that. How many frames a port has received is not asked: FreeBSD counts the multicasts that the
appliance itself sends among them, as those of a WAN's DHCPv6 client. They begin anew as well where the ports came
back by themselves before anything was done, and that is neither the boot's one try nor one of the day's six
recoveries. And an appliance on which no front port has worked since this check was there gets one try and no
restart, whatever the try leaves behind: a vendor version the project does not know can be the reason, and a restart
does not change that.

**The driver that last worked here is kept, and taken again where a new one does not work.** Since 2027-01-01
`octep/driver-kept.sh` keeps the driver with which a front port has had its link for ten minutes, as
`/boot/modules/<driver>.ko.kept`, and what it was built from beside the release's sources, in
`/usr/local/share/os-xgs-npu/<driver>.kept`. A driver with other bytes is on trial until it has worked as long:

- one that the kernel does not take gives its place to the kept one in the same start;
- one with which no front port has come up since the start gives it when the appliance does something for that: once
  the driver is out of the kernel for a recovery, so that the kept one is what the recovery loads, or else before the
  restart, so that the next start loads it. A driver that lets go of its coprocessor before it has brought a front port
  up, which is seen as a fast path that stopped, is such a one too;
- one whose last two starts ended in a panic, a hang, a reset or a stop with no front port working gives it at the
  third. With "Say so, and nothing more" chosen that is how it goes for dark front ports as well. An orderly stop with
  a front port working begins that count anew.

The exchange is one rename in `/boot/modules`; the driver put out stays there as `<driver>.ko.out` until the kept one
has worked again. `/var/db/os-xgs-npu/driver-back` says what was done and why, and XGS: Updates and XGS: Problem
Reports say it from there. While it stands, the kernel follower builds the kept driver for a new kernel, from its own
sources, and an install of the same release's driver leaves the kept one alone. Where the kept driver brings up no
front port in two starts either, the release's own goes back in, once. A driver kept for another kernel than the one
that runs is not used ([measured](../measurements/driver-kept-2027-01-01.md)).

**On an XGS 87, 87w, 107, 107w and 138 the appliance is restarted instead.** The host does not reset their
coprocessor: its reset values have run at no boot there yet
([1050](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1050)). So neither a fast path that has stopped nor
front ports that stay dark have it taken up again in place on these models: the driver is left as it is, the log
says why, and the restart comes at once, within the same limits. On an XGS 87 that restart does start the coprocessor
anew: in the support bundle that its owner added to
[1204](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204) it had been running for 1,028 seconds shortly before
the appliance was restarted, and for 162 seconds three minutes later, and nothing had pulsed its reset in between. The
XGS 107 has the same board. Of an XGS 138 it is not known.

**A recovery is done when the front ports have what the configuration gives them** (#1502). OPNsense's reload
of its interfaces is what gives the driver's new devices their addresses, bridges and rules, and it can stop in
the middle, or be ended at its limit of 300 s. Such a recovery was called failed or done by how the reload had
ended, and what the ports were left without was for somebody to find. Since 2026-12-30:

- a reload that stopped by itself is asked once more, unless the recovery has run for nine minutes by then;
- where neither went through, and where one was ended at its limit, `scripts/xgs/whole.py` holds the front
  ports' interfaces against the configuration: the enabled interfaces on front ports, and the VLANs, LAGGs and
  bridges on them, each with its device, up, its fixed and its virtual addresses, a DHCP one that has a link with an
  address or the client that asks for it, a bridge with its members; and pf running with rules;
- what was missing before the recovery took anything away is left out, for a restart does not bring it: an interface
  on a port that this appliance does not have, say, in a configuration that came from another one;
- with nothing else missing the recovery goes on, and its lines say how the reload ended; where it had stopped twice,
  an error line in the log, which a problem report is made of, says that MGMT, the tunnels and the services were not
  looked at;
- with something missing each thing is a line in the log, by OPNsense's own word for the interface (`wan`, `opt3`)
  and not by the owner's description, and the appliance is restarted, within the three times in 24 hours, with the
  missing things in the restart's line;
- a recovery that was ended whole at its fifteen minutes is asked about in the same way, and the Intrusion
  Detection, which a recovery stops before it takes the driver out, is started again behind it.

What `whole.py` cannot tell changes nothing. It is read-only, and can be run at any time: a line for each
thing that is missing and exit 3, or one line and exit 0.

**On a full disk the appliance is not restarted, and a recovery is given room** (#1609). A recovery ends with
OPNsense's reload of its interfaces. That reload makes a temporary file in its first step and ends there where the
disk takes none: the front ports would come back without an address. And OPNsense does not start with a full disk: no
interface is set up, MGMT included, no rule is loaded, and nothing answers. Until 2027 the minute's check ended at the
note it could not write, so a coprocessor that stopped on a full disk was left as it was, and nothing was said.
Since 2027-01-01 ([measured](../measurements/full-disk-2027-01-01.md)):

- with less than 32 MB left, a recovery has ZFS open half of what it keeps back of its pool
  (`vfs.zfs.spa.slop_shift` one step up), for as long as the recovery takes. That is 1.7 GB on the 110 GB of an
  XGS 136. The setting is put back behind it, and what was written meanwhile stays;
- where that leaves less than 2 MB, and where the disk has no ZFS, the coprocessor is left as it is. The log says once
  a boot what was due and why it is not done, and the first check that finds room does it;
- a restart is not asked for with less than 32 MB left, whether it was chosen in the settings or a recovery did not
  help. It is said and made up for in the same way;
- `recover.sh` run by hand says that the disk is full, and takes nothing away.

**And the PoE ports are as their owner has them** behind a recovery in place. The coprocessor's reset puts every one of
them on, at 30 W; the ones switched off or held to 15.4 W in XGS: Settings are set again in the background, by the
start hook that does it at each boot (`66-xgs-poe`). It looks and sets again, up to nine times and 20 seconds apart,
until they read so: right behind a boot or a recovery the coprocessor's console can be another caller's for some
seconds, and a command it refuses is never given. The log says that a port was switched off once it reads so.

**A turn on the switch's bus that nobody gives back** (#1534). The coprocessor's programs take turns on the bus
of the switch and of the PHYs, and one that is ended while it has a turn leaves it taken. Where the network
agent then waits for it, the driver's requests are answered no more: traffic goes on, but no port's link,
address or frame limit is followed, until 2026-12-29 for as long as the coprocessor ran. Where it is the PHYs'
turn alone, each program that reads a PHY's temperature stays there for good. Now the same check each minute
has `scripts/xgs/turns.py` give it back while the fast path answers: by the second minute of an agent that
answers nothing, three times at most for one silence, and every ten minutes otherwise. It asks over the
management link alone, and nothing is restarted. What it did is a notice in the project's log, tag `xgs-switch`
([measured](../measurements/switch-bus-2026-12-29.md#a-turn-that-a-program-of-the-coprocessors-has-left)).

Measured 2026-10-22 on the second XGS 3300, set to 2 minutes: the fast path's process stopped on the
coprocessor, taken as stopped at 30 seconds, the appliance restarted with 158 seconds without an
answer - the minute's check after the two minutes - its report queued and the heartbeat answering again
after the boot ([the run](../measurements/heartbeat-2026-10-22.md#what-is-done-when-it-stops)).

**What a recovery waits in is written down while it still waits** (#984). On 2026-11-02 a recovery was ended
at its cap of 900 s, and which process held up the others, and what that one was waiting in itself, went
with it. Now `recover.sh` names each of its steps that can wait as it begins - the coprocessor's reset or
its console's, the driver's unload, load and settings, configd's bridges, the reload of the interfaces,
the Intrusion Detection's restart - with the seconds after which it is late, and `scripts/xgs/waits.py`,
which runs beside it until it ends, looks at a step that is: at the recovery's own processes, at configd
and what it runs, at Unbound and its scripts, and at whatever holds the lock file one of them waits for.
The project's log (XGS: Log File, the lines that begin `waits:`) then has a line for each, with its wait
channel and its kernel stack (`procstat -kk`), at most 40 of them. The reload is looked at twice, at
120 s and at 280 s, twenty seconds before its limit ends it; and a recovery that reaches its cap once
more, before any of it is ended. No argument of a command line is written, since one can hold a password
or an address: only the program, and of its words the system's own scripts, programs and lock files. A
recovery whose steps end in time writes none of it, and none of it ends a step. Tried on the second XGS
3300 on 2026-12-29, with the reload held on purpose, with nothing held, and with a whole recovery at a
limit ([what it wrote](../measurements/recover-reload-limit-3300-2026-11-30.md#what-the-reload-waits-in-written-down-2026-12-29));
for the XGS 87 to 138 with stand-ins alone (`tools/test-waits.py`, `tools/test-recover.py`,
`tools/test-fastpath.py`).

**The console's reboot, measured 2026-10-26** on the first XGS 3300 (vendor version 23): its fast
path alone stopped and its watchdog feeder left running, so its own watchdog never resets it. The
first four automatic tries failed - three ended in a clean restart of the appliance, the fourth left
it up at the day's limit - and what was found on the way was all on the host's side of the console.
The coprocessor has busybox's `reboot` but no link to it on its path, so the first three were
answered "command not found" (vendor versions 22 and 23 alike; `busybox reboot -f` now). After one of
those restarts the host's UART for that console took no interrupt for the whole boot, and the
console's logger, taking the port again, waited for output that never went out with the console's
lock held, so nothing could use the console (found by hand; the logger no longer waits, and
`npu-run.sh` attaches a UART that takes a byte without an interrupt again, by its ACPI handle). And
the callers that ask the coprocessor every minute fell back to its console with the management link
down, one of them holding the lock when the fourth try asked (only the recovery is answered now while
the driver takes the coprocessor as gone). With the three put right, taken up in place twice by hand,
the host up throughout: the console asked at 120 s, the new boot waiting for the host under a minute
later, the fast path answering again at 279 and 287 s, and the management link back after it. Then
by `fastpath.py` itself, as an appliance meets it: taken as gone 30 s after the stop, the console
asked at 120 s, the fast path answering again 280 s into the recovery, the host never restarted, a
ping through the bridge and one from the second XGS 3300 answered. Both families' recoveries on
0.1.0-alpha.8.7 are [photographed](../measurements/coprocessor-recovery-2026-10-26.md). Its driver (octep.ko `dabcfa58`) no longer writes to a coprocessor it takes as
gone either: the NetAgent's once-a-second "did not go idle" line, 339 of them in one such stop before,
was not written once.

**On the ARMADA family the order of the reset and the unload matters**, measured the same day on the
XGS 136 (vendor version 21). Unloaded with the coprocessor still running, the driver's detach raced
the coprocessor's own watchdog: an unload just after its reset went through, but one its reset came
part-way through froze the host, which its hardware watchdog restarted (the chipset's record, bit 25).
Unloaded with the coprocessor held in reset, the detach kept its config space as it read then - all
ones - for the next load to write back, and that load brought no port up (the appliance restarted
cleanly). `recover.sh` now does what every boot does: the coprocessor reset from the host first, its
config space waited for, and the driver unloaded and loaded while it answers - taken up in place in
88 s and 86 s in two runs, the host up throughout, the management link back seconds after. Not once
an outbound IPsec association has been given the driver's ESP transform (since 2026-11-28,
[issue 1230](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1230)): the module then stays loaded until the appliance restarts, so nothing is
reset, and fastpath.py restarts the appliance.

**A coprocessor that stops on its own, seen coming or slowed down** (#768, since 2026-11-02). On the
OCTEON TX family a coprocessor reset the driver does not see coming freezes the host: the host's own
accesses of the device across it never complete, and the XGS 3300's host stayed frozen until its hardware
watchdog restarted it - with the root port's completion timeout at 1 to 10 ms as well, and with the
coprocessor's bus mastering off. Two such resets are now dealt with by `scripts/xgs/feeder.py`, both
measured on both XGS 3300s ([the runs](../measurements/coprocessor-quiesce-2026-11-02.md)):

- **A Linux that hangs** is reset by the coprocessor's own watchdog about a minute later. `feeder.py`
  sends one echo request every two seconds to the coprocessor's end of the management link; once that
  has been silent for 10 s after two minutes of answers - no recovery running, the heartbeat alive, the
  driver not yet gone - the console is asked, ahead of every other caller of `npu-run.sh`. A console
  that answers means the link alone is down: a watchdog feeder found stopped is continued in the same
  session (#1002), and the link is given its address again after 45 s of silence, at most once in ten
  minutes (since 2026-12-27 on the ARMADA family too, when a look at the feeder found the console
  answering - #1022). A console that shows no prompt to two carriage returns is asked once more when the link has
  been silent 30 s, and when it is still silent and the link does not answer one more echo, octep is
  told (`dev.octep.0.quiesce`) to stop touching the coprocessor before the reset. The watch's polls go
  on while a look at the feeder lasts: a stop that fell inside a slow look was seen after the reset
  (#1012). In the runs of 2026-11-02, when the console was asked at 30 s, octep was told 34 to 46 s
  after the stop, the coprocessor taken up again in place in 145 to 236 s, the hosts up throughout. A
  hang in the watch's first two minutes after a boot or a recovery is not seen coming, and ~~still freezes
  the host~~ is caught by octep when the reset comes - BAR0's readiness register loses its magic, and
  BAR2 is not touched again (#1030); a watch started on a coprocessor up for ten minutes or more - after an update, which starts
  `feeder.py` again - takes the link as steady from its first answer (2026-11-03: octep told 39 s after a
  stop 23 s into the watch). A look that finds the console without a prompt while the link still
  answers its echoes - a userland stopped under a kernel that answers - is said in the system log and
  not acted on: a console that is alive can show no prompt as well.
- **Since 2026-11-06** (a review of the watch, F1 to F3): only `npu-run.sh`'s "no prompt" (69) is a
  silent console - a console that refused, a host UART not attached again, or a prompt shown and its
  answer lost is no answer either way, asked again at the next poll, and the ask at 30 s that gives no
  answer is asked again too, where the first ask's answer stood. A look begun after the console's
  answer that finds it without a prompt weighs the silence again, so a Linux that stops later in a
  silence whose link alone was down is told of. And when octep lets go of the coprocessor while its
  heartbeat is not dead - the reset already under way - no SysRq keys are sent over its console: they
  could reach its boot firmware.
- **A panic** restarted the coprocessor a second after it, and froze the host in five of six tries. Every
  look of `feeder.py` sets the coprocessor's `kernel.panic` to 60 s, which every boot of it puts back to
  1: its fast path stops with the panic, the driver takes it as gone when the heartbeat dies at 30 s, and
  the restart comes after - the host stayed up in all four tries, the coprocessor taken up again in place.

The stop that follows either is taken up in place as above. The ARMADA family needs none of it: its link
goes down with its coprocessor, and its driver lets go at once.
