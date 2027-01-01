<!-- reviewed: 2027-01-01 -->
# The boot screen and its records

Since 0.2.0-alpha.4 (2026-12-18), the console shows a boot as eight stages instead of its scrolling
lines, each with a bar, then PASS or FAIL and its time, on the serial console and on the screen alike,
and every line of the boot is kept in a record that **XGS: Boot Records** shows. The script is
[`scripts/xgs/bootscreen.py`](../src/opnsense/scripts/xgs/bootscreen.py).

```
  XGS image - based on OPNsense 26.7                    XGS 3300 - OCTEON TX
  OPNsense 26.7.11 - console 38400                      2026-12-18 13:56 UTC
  --------------------------------------------------------------------------
  1/8  Kernel and hardware  [ ######################## ]  PASS     4.4 s
  2/8  Coprocessor          [ ######################## ]  PASS  3 min 47 s
         OCTEON TX, taken up again once: front ports ready after 228s - OPNs
  3/8  System               [ ######################## ]  PASS    13.7 s
  4/8  Firewall             [ ######################## ]  PASS     0.0 s
  5/8  Network interfaces   [ ######################## ]  PASS     2.2 s
  6/8  Services             [ ######################## ]  PASS     4.8 s
  7/8  Plugins              [ ######################## ]  PASS     7.8 s
  8/8  Ready                [ ######################## ]  PASS     0.2 s
  --------------------------------------------------------------------------
  Boot done in 4 min 21 s: 8 PASS. Kept: XGS: Boot Records
  Boot screen of os-xgs-npu - (c) 2026 Abdelmonem Awad - www.npuforge.org
```

The heading's first line is `XGS image - based on OPNsense 26.7` where the system came from the XGS
image, and `OPNsense 26.7 - os-xgs-npu` where the plugin was installed on OPNsense by hand.

## The stages

The running stage's bar is measured on the last boot that finished (its steps and its time); with no
such boot a block moves and the steps are counted. Under it, the step being taken and `N of M`. A
stage done is written once and stays; only the last two rows are written again, so a console of any
height shows it whole. In a console narrower than they are (76 columns) those two are cut at its edge,
so a stage stays one row there too, and a row written for good goes on on a second one; up to
0.2.0-alpha.5 such a console kept a row for each step
([#1466](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1466)): there, make the terminal's window at
least 76 columns wide before the boot. A step that fails (`>>> Error in`, a PHP fatal error, a service that says
`failed`, or the coprocessor hook's own words for a bring-up that did not finish: 07-npuep on the
XGS 136, 08-octep on the XGS 3300) turns its stage to FAIL, with up to two of its lines under it; the
boot goes on.

One failure is found only when the boot is over. On the XGS 136's family the driver asks the coprocessor's
network agent for the front ports once stage 2 is done: on an XGS 136 the last of them is up two seconds
later, and waiting for it would have cost every boot those two seconds. An agent that refuses each of them
left a record of eight PASS and not one port
([#1603](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1603)). So the driver is asked at the end of the
boot whether a front port is up (`dev.npuep.0.nwa.ready`). Where none is, stage 2 is a FAIL, in the record
and in the count, and its row is written once more above the summary, with the reason:

```
  --------------------------------------------------------------------------
  2/8  Coprocessor          [ ######################## ]  FAIL    45.0 s
         no front port is up: the network agent refuses each
         ARMADA: 6 of its 6 steps, the last offload on
  Boot done in 75.3 s: 7 PASS, 1 FAIL. Kept: XGS: Boot Records
```

Up to 1.0.0-beta.1 such a boot was 8 PASS, and its record still says it.

Two such lines are not counted. One is the error of a script whose own service runs already. OPNsense's
ntopng plugin starts ntopng at every start with the other services, and once more from its script
`50-ntopng`, in case redis was late the first time. The second start says
`ntopng already running?  (pid=N).` and ends with an error, though all is as it should be
([#1432](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1432)). So `>>> Error in` is not counted when
the script has said that the service it is named for is running; its lines stay in the record. Up to
0.2.0-alpha.6 it was a FAIL, and the record of such a boot still says it.

The other is one of a start that finds no configuration and is given OPNsense's own factory file: that of
an install medium, and the first after a factory reset. OPNsense then prints
`Generating configuration: templates...failed` each time, for its templates for intrusion detection, the
system log and Unbound need parts that its migrations add later in the same start; the appliance is as it
should be ([#1491](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1491)). Such a start is known by the
configuration in use, `/conf/config.xml`, being the factory's file, `/usr/local/etc/config.xml`, when the
record begins. Its record says so (`factory`), and why the stage passed (the stage's `note`, shown under
it on **XGS: Boot Records** and in every download). Anything else that fails at such a start is a FAIL,
and so is this line at any other start. Up to 0.2.0-alpha.5 it was a FAIL at a first start too, and the
record of such a boot still says it.

Stage 2 is drawn as the coprocessor's own family goes, for each family brings its coprocessor up its
own way, with its own hook, its own log and its own steps, and takes its own time: about 40 s on the
XGS 136, 1.5 to 4 min on the XGS 3300. The family is the appliance's, as
[`models.py`](../src/opnsense/scripts/xgs/models.py) names it from the board, and is named in the
heading beside the model (`XGS 3300 - OCTEON TX`). Its steps are read where the family writes them:

| Family | Its steps are read from | Its steps | Taken up again from |
|--------|-------------------------|-----------|---------------------|
| OCTEON TX (XGS 3300) | its log, `/var/log/octep-bringup.log`, read on from where it ended when the boot began; the last from rc's line | driver loaded, handshake done, fast path up, NetAgent answers, ports bound, front ports | `it is taken up again here` |
| ARMADA (XGS 136) | rc's lines of 06-npuctl and 07-npuep, and the kernel's of the npuep driver (its message buffer, read once a second during stage 2) | reset pulsed, facility table, handshake done, command channel, front ports, offload on | - |

The bar of stage 2 is then the share of its family's steps done, and the row under it the family's
newest line, `N of M` steps and the time the stage has taken: a family waits minutes between two of
its steps, and the row shows what it waits on. When the family takes its coprocessor up again, its
steps begin anew. Once stage 2 is done, its family's own word is written under it: the line that tells
how its bring-up ended, or, when it did not end, how many of its steps it reached and the last. The
record keeps them (`family`, `reached`, `of`, `milestones` with the uptime of each step, `again`,
`result`), and the lines of its log and of the kernel in `coprocessor.log`; **XGS: Boot Records** shows
them under stage 2.

A model of a family this project does not drive, and any machine that is not a model of the range, has
no stage 2 of its own: its boot is drawn in seven stages, numbered 1/7 to 7/7.

The kernel writes to every console it names in `kern.console`, but `/dev/console` is the first one's
terminal alone (FreeBSD's `tty.c`, `ttyconsdev_select`), so the screen is also written to each other
console by name (`/dev/ttyv0`), and the record's `consoles` says which ones it was drawn on.

## The front panel

On an appliance with a front panel and the Front Panel plugin (os-frontpanel) switched on, the panel
shows the same boot in two lines: first `NPUforge` and `www.npuforge.org`, then the stage that runs,
its number, name and how far it is, with a bar under it (FAIL and the first reason when a step fails),
and at the end `Boot done` with the count of PASS. Under stage 2, in place of the bar, the short name of
its family's last step (`handshake done`). Each frame stays at least 3 s. The panel is drawn with the
plugin's own code: its settings, its table of appliances and its port, never guessed here. Up to the
Firewall stage the port is opened for each frame and closed again; then it is left alone, for the
plugin's service will not start on a port another program holds open. Once its screen client runs,
each frame is handed to it as the plugin's own **Test** is, until the end of the boot. A panel that
LCDd drives is left to LCDd from the Firewall stage.

The desktop models have no front panel: an XGS whose system version has a two- or three-digit model
number (`136r1`: the XGS 87 to 138) is never drawn on one, and its record says why (`panel`: `none:
the XGS 136 has no front panel`).

## Three ways to show a boot

Chosen on **XGS: Boot Records** for good, or for one boot in the boot menu's entry **Boot screen** (it
turns with its number, as the kernel's entry does; Enter boots):

| Choice | The console | The kernel's lines |
|--------|-------------|--------------------|
| Stages | the eight stages (seven without a stage 2) | muted after the banner (`boot_mutemsgs`); a panic unmutes them |
| Lines on failure | the stages, until a step fails: then that stage's last 15 lines and every line after | muted, then unmuted at the failure |
| Every line | the boot as OPNsense shows it, nothing drawn | not muted |

The boot also stops drawing when a line waits more than 20 s unfinished (a question), and shows every
line from there; the importer's question comes before the record starts and is on the console as
before. If the screen stays empty during a boot, restart and
choose **Boot screen: Every line** in the boot menu.

## The records

Each boot is kept whatever the choice, in `/var/db/xgs-bootrecords/<boot time>/` (0700, files 0600):
`console.txt` (what rc wrote; for a boot shown with every line it went to the console, and the page
reads it from `kernel.log`), `timed.log` (each line with the uptime it came at), `kernel.log`
(`dmesg -a`), `dmesg.boot`, `boot.log`, `coprocessor.log`, `meta.json` and `summary.json`. A boot that
failed, or did not finish (found so at the next one), is kept until it is deleted; the ones that passed
are let go after 10 boots, 30 days or 5 MB, as set on the page (1 to 100 boots, 1 to 365 days, 1 to
100 MB).

**XGS: Boot Records** (under XGS, after the three logs) has four cards (this boot, the boot screen's
choice, the records kept, the last failure) and four tabs: **Boots**, **Stages of a boot** (each
stage's lines open under it), **Every line** (the console, the kernel, `boot.log`, `dmesg.boot` or the
timed console, with a search) and **Keeping and reports**. A record is downloaded as text, JSON or
HTML, cleaned as the [problem reports](problem-reports.md) are (reporter.py's `Scrubber`: no address,
MAC, serial, key or host name leaves the appliance); nothing is given if that cleaning is not there.
Its privilege is **XGS: Boot Records** (`page-xgs-boot`).

## How it is put in the boot

`bootscreen.py ensure`, run by install.sh and by the start hook `95-xgs-bootscreen` at every boot:

- four lines marked `# xgs-bootscreen` in `/usr/local/etc/rc`: two right after `/var` is set up
  (`rc.subr.d/var`, or `rc.boot.d/var` from OPNsense 26.7.11p3 on; where rc has neither line, after its `ldconfig`), which start the record and send rc's output to it, and two before the banner,
  which give the console back and close the record. They call `/usr/local/etc/rc.xgs-bootscreen`,
  which always ends with 0: if anything of the boot screen is missing or fails, rc goes on writing to
  the console as before. An rc whose layout is not the known one is left as it is;
- `/boot/loader.conf.d/xgs-bootscreen.conf`: the lasting choice, and `boot_mutemsgs` with it;
- `/boot/lua/local.lua`: the boot menu's entry, written only where there is none or ours.

The start hook puts the lines back for the boot after an OPNsense update that wrote `rc` again.
uninstall.sh runs `bootscreen.py remove`, which takes all of it out, and deletes the records.

## The design's origin

The boot screen's look - a boot as eight stages, each one line with its bar and its PASS or FAIL,
stage 2 drawn by the coprocessor's own family, and the front panel's frames - is this project's,
first drawn on the second XGS 3300 and the XGS 136 on 2026-12-18. It carries its origin in four
places:

- the last line of every boot it draws: `Boot screen of os-xgs-npu - (c) 2026 Abdelmonem Awad -
  www.npuforge.org`, and the panel's first frame, `NPUforge` and `www.npuforge.org`;
- every record's `origin` (the design, its author, its first day, its licence and its source);
- every download: the credit and the origin at the end of the text, in the HTML's `generator` and
  `author` and its footer, and in the JSON's `credit` and `origin`;
- `DESIGN_MARK`, the SHA-256 of the credit, the origin, the stages and the panel's first frame: where
  one of them is changed or taken out, the script draws nothing - the boot is shown with every line,
  the kernel's unmuted from rc's start - and the record's `design` says why.

The script's licence is BSD-2-Clause: a copy keeps the notice at its top, and with it these.
[`tools/test-bootscreen.py`](../tools/test-bootscreen.py) holds all four.

## Where it was tried

Put in place by hand before the release, on 2026-12-18:

- the second XGS 3300 (vendor version 22), 13:56 UTC: 8 PASS in 4 min 21 s. Its coprocessor was taken
  as gone 20 s after the handshake and taken up again by bringup.sh, and the screen followed it: 2 of
  6 steps, then the six steps anew, and under the stage `OCTEON TX, taken up again once: front ports
  ready after 228s`; 16 front ports. The panel was drawn;
- the XGS 136 (vendor version 21), 13:57 UTC: 8 PASS in 76.0 s, stage 2 by its family (ARMADA) in
  45.6 s with its six steps, three of them from the kernel's lines; not drawn on a panel (`none: the
  XGS 136 has no front panel`), on `ttyu0` and `ttyv0`.

The boots of the release itself, installed as an owner installs it, are in the measurement page of
0.2.0-alpha.4.
