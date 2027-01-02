# Changelog

What changed in each release of os-xgs-npu, newest first. **Unreleased** is what has been merged since
the last release and waits for the next one.

Written by `tools/changelog.py` from the commits on `main` - every change reaches it as one commit
named after its pull request - and each release is published with its own section as its notes, so
the Updates page on an appliance shows exactly this. How a release is made, and when:
[RELEASING.md](RELEASING.md). The project is in beta - its numbers end in `-beta.N` until `1.0.0` - so try a
release on an appliance you can reach before you trust it with a network you depend on.

## Unreleased

Nothing yet.

## 1.0.0-beta.2 - 2027-01-02

The second beta. A driver that does not work on an appliance gives its place back to the one that last worked there, a
full disk no longer keeps the front ports away, what the hardware sends to a machine behind a bridge or a LAGG goes out
by the port that is right now, and the Intrusion Detection inspects a single transfer up to three times as fast and sees
whole what a firewall rule hands to it. Every page of the web interface has a user guide, in English and in Arabic.

Beta means that the main part of the work is done and holds: connections and IPsec run in the coprocessor's hardware
beside the firewall's own rules, a coprocessor that stops is taken up again or the appliance restarts for it, and
updates are signed releases, taken with one button. What the XGS 136 and the XGS 3300, the two measured here, still
lack is in the [parity page](docs/families/parity.md), what is known not to work on any model in
[docs/guide/limitations.md](docs/guide/limitations.md). It comes with no warranty: try it on an appliance you can reach
before you trust it with a network you depend on.

Each change was tried on its own, the XGS 136 and the XGS 3300 each carried half an hour of load with the new
drivers, and both took this release over 1.0.0-beta.1 with their own updater. The longer check that 1.0.0-beta.1 had
before it came out follows this release; what it finds is mended in the next one.

- **A driver that does not work here:** an update writes its driver over the one that runs, and the next start loads it.
  Where that one brought up no front port, the appliance had no WAN left to fetch a mended one through. The driver that
  was working is now kept until the new one has worked too, which is a front port with its link for ten minutes. Where
  the kernel does not take the new one, no front port comes up with it, or the appliance stops twice in a row before one
  has worked, the kept driver takes its place again by itself (#1590). XGS: Updates says which one is in place, and why.
  The update to this release is covered by it already.
- **A full disk:** an XGS 87 to 138 that started with a full disk could come up without a front port (#1583), and a
  coprocessor that stopped while the disk was full was left as it was (#1609). Both are mended. On an XGS 136 with
  nothing free the front ports have their addresses again 104 seconds after the coprocessor stopped, and with room on
  the disk after 106. Where the space that ZFS keeps back is used up as well, nothing is done until there is room, and
  the log says so.
- **Behind a bridge, in hardware:** a machine that goes to another port of its bridge, as a telephone does between two
  access points, is sent to by its new port within 1.3 seconds. Until now nothing more came on a connection on which the
  machine only receives (#1629, #1632). On the XGS 87 to 138 a connection that is not translated and goes to a machine
  behind a bridge goes into hardware as well (#1505). A machine that two ports of a bridge hear at the same time stays
  with the host.
- **Behind a LAGG, in hardware:** a port that its LAGG no longer sends by gives its connections back to the host, also
  while its link is up. That is a port that the other end took out of its LACP group, and in failover the second port
  once the first has its link again. What left by it was lost until now, for as long as the connection lasted (#1642). A
  VLAN made on a LAGG or on a bridge, and a bridge of VLANs, stay with the host on the XGS 87 to 138: their connections
  had gone into hardware without their tag, and nothing arrived (#1630).
- **Intrusion Detection, Divert mode:** the connections that a firewall rule with Divert-to hands to it stay with the
  host, and it sees them from the first packet to the last. They had gone into hardware after their first seconds, and
  it saw no more of them (#1633). Such a connection costs the processor more now. What no such rule names goes into
  hardware as before.
- **Intrusion Detection, IPS mode:** what is inspected no longer waits for the driver's clock, up to two milliseconds
  in each direction (#1643). One upload, every packet of it inspected, runs at 646 Mbit/s on the XGS 3300 instead of
  188, and at 565 on the XGS 136 instead of 278; a megabyte costs the processor as much as before. "Let rejected TCP
  segments through" keeps its effect behind a restart; it had none until the settings were applied again (#1601). What
  is inspected is counted for the port it came in by. It had been counted for Port1, and a stream that goes one way
  only was missing at its own port altogether (#1638). What comes in by a VLAN is counted with its tag on the port and
  without it on the VLAN's own interface.
- **XGS 116:** in some starts FreeBSD finds the coprocessor's console at another address. It is found there as well now;
  until now the coprocessor's temperature and the readings of the transceivers were missing in such a start (#1178). No
  XGS 116 has run this yet.
- **Expansion modules:** their ports keep the names printed on them. In about one start of four they had come up as Ext3
  and Ext4, because a part of what the coprocessor's console said had been lost on its way (#1575).
- **XGS: Overview** shows the system disk's own estimate of its wear where the system is on an eMMC, as on an XGS 87,
  and which of OPNsense's settings would write less to it (for #1218, which killahop's reading of their card made
  possible). **XGS: Offloaded Flows** shows each connection's protocol and the port it arrives on, on the XGS 87 to 138
  too, and counts all that were taken back (#1579). **XGS: Boot Records** calls a start failed after which no front port
  is up (#1603).
- **XGS: About** shows the releases as they are written, with a search over all of them (#1577). **XGS: Updates** asks
  for the plugins' releases again when its last look is more than a day old (#1586). **XGS: Coprocessor Console** shows
  what the coprocessor printed by itself, without the plugin's own questions (#1624).
- **In the reader's language:** the IPsec counters, the causes of the last restart, and what the scripts and the driver
  write are translated (#1605, #1598). On an Arabic or Persian page a number with its unit, a date and a time stay in
  one piece (#1578). On a phone the pages' values and buttons stand inside the screen (#1576).
- **A user guide:** every page that the project and its plugins add to the web interface, in plain steps and with
  pictures, in English and in Arabic: https://npuforge.org/docs/manual/.
- **Problem reports:** a disk's serial number is also taken out where it is a part of the disk's name. A first install
  that only waited for its driver is no longer reported two days later (#1628).

npuep and octep both changed, so on every model the new driver takes effect at the next boot: restart the appliance
after the update.

An appliance on 0.1.0-alpha.14 or earlier takes this release once with the updater from before, which checks no
signature; the updater it installs takes only signed releases from then on
([docs/guide/updating.md](docs/guide/updating.md)).

### Fixes

- XGS: Coprocessor Console shows what the coprocessor printed by itself, without the plugin's own questions ([#1626](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1626))
- Problem reports: a long title is cut between two words, and a first install that waited is not sent ([#1627](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1627))
- XGS 87 to 138: in hardware, what goes to a machine behind a bridge leaves by the port it is behind now ([#1631](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1631))
- XGS: Updates on a phone, and its dates in Arabic ([#1572](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1572))
- XGS: Boot Records shows <, > and & as they are ([#1580](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1580))
- On a phone: the fast path's counters with their values, and settings read whole ([#1581](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1581))
- The coprocessor's platform database is taken only whole ([#1582](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1582))
- A full disk no longer keeps the front ports of an XGS 87 to 138 away ([#1584](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1584))
- On an Arabic page a value with its unit stays whole ([#1585](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1585))
- XGS pages: each release as it is written, plugins asked for after a day, an XGS 136's flows counted whole ([#1587](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1587))
- XGS: Settings: Apply asks for "Cut in hardware" only while it is off ([#1589](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1589))
- Problem reports: a disk's serial goes where it is a part of the disk's name too ([#1594](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1594))
- XGS: what the scripts and the driver write is said in the page's language ([#1599](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1599))
- "Let rejected TCP segments through" keeps its effect after a restart ([#1602](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1602))
- A start that ends with no front port up is recorded as failed ([#1604](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1604))
- XGS: what the IPsec counters count and why the host last restarted, in the page's language ([#1606](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1606))
- A coprocessor that stops while the disk is full is taken up again ([#1610](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1610))
- XGS: Offloaded Flows on an XGS 87 to 138: the protocol of a connection, and the port it arrives on ([#1617](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1617))
- XGS 87 to 138: what a firewall rule hands to the Intrusion Detection with Divert-to stays with the host, and is seen whole ([#1634](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1634))
- XGS 116: the coprocessor's console is found at its other address as well, and the report names the serial ports there are ([#1639](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1639))
- XGS 87 to 138: what the Intrusion Detection inspects is counted for the port it came in by, and no longer for Port1 ([#1640](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1640))
- XGS 2100 to 3300: in hardware, what goes to a machine behind a bridge leaves by the port it is behind now ([#1644](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1644))
- Intrusion Detection faster in IPS mode, whole with Divert-to, counted for its port; a LAGG's unused port gives its connections back ([#1645](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1645))

### Improvements and additions

- Good hardware, a second life: the project's goal in the README and on the site, in motion ([#1566](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1566))
- The release notice by e-mail: the release's picture, and links that lead to their files ([#1567](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1567))
- XGS: Overview: the system disk's eMMC, its wear and the settings that write less to it ([#1571](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1571))
- test-mvsw.py: the test of turns mend no longer goes red by chance ([#1573](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1573))
- A driver that does not work gives its place back to the one that last worked ([#1591](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1591))
- README: Beehtrix among the contributors, and the eighth change by jay23606 ([#1600](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1600))
- The checks' FreeBSD machine: vmactions/freebsd-vm 1.6.2 ([#1595](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1595))
- The test of the switch tool's turns waits for no chance any more ([#1608](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1608))
- The project's sponsor, in the README and on the front page ([#1619](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1619))

### Documentation

- The check of 1.0.0-beta.1 on a page of its own, the pages in motion on the site, and the README's picture in the reader's theme ([#1564](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1564))
- A user guide: every page of the web interface, in English and Arabic ([#1593](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1593))
- The site in Arabic: seven guide pages brought up to date, dates kept whole, the contact page's width ([#1614](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1614))
- User guide: pictures of Clientless Access and OpenWISP, and what Link Health says of the front ports ([#1620](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1620))
- User guide: who is behind a port in Link Health, and the XGS 136's four ports on the quad PHY ([#1621](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1621))
- User guide: a number pressed on a picture keeps its own row lit ([#1623](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1623))
- 1.0.0-beta.1 from the releases channel: what came of it on both appliances ([#1565](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1565))
- The XGS 136 page: the two SFP cages, line by line ([#1568](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1568))
- Which inspected frames the count of 0.2.0-alpha.6's check leaves out ([#1569](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1569))

## 1.0.0-beta.1 - 2026-12-31

The first beta. Front ports that stay dark after a start are taken up again by the appliance itself, connections
through an IPsec tunnel go into hardware beside Traffic Priority, what ends a connection in hardware is judged by the
drivers themselves, and an appliance that stops leaves a record of what it was doing.

Beta means that the main part of the work is done and holds: connections and IPsec run in the coprocessor's hardware
beside the firewall's own rules, a coprocessor that stops is taken up again or the appliance restarts for it, and
updates are signed releases, taken with one button. What the XGS 136 and the XGS 3300, the two measured here, still
lack is in the [parity page](docs/families/parity.md), what is known not to work on any model in
[docs/guide/limitations.md](docs/guide/limitations.md). It comes with no warranty: try it on an appliance you can reach
before you trust it with a network you depend on.
- **Front ports that stay dark:** an appliance could start with its coprocessor answering and no front port brought up,
  and stay like that until somebody restarted it (#1503). It takes its coprocessor up again by itself now, once in a
  boot, about seven minutes after such a start. Where that does not help, or cannot be done, as on the XGS 87, 107 and
  138 (#1050), it restarts: three times at most until a front port works again. Nothing of this happens while a front
  port has a link, and one without a cable counts as brought up. An appliance none of whose front ports has worked
  since this update is not restarted for them. "When the fast path stops" in XGS: Settings decides about this as well:
  at "Say so, and nothing more" nothing is done, and with a restart after some minutes the appliance goes straight to
  that.
- **A recovery of the coprocessor:** where OPNsense's reload of its interfaces stops in the middle, it is asked for
  once more (#1502). Where it has not gone through after that, the front ports' interfaces are held against what they
  had before the recovery: with nothing of it missing the recovery is done, and with something missing the system log
  names it and the appliance restarts. The Intrusion Detection, which is stopped while the driver is away, is started
  again also where a recovery is ended at its limit of fifteen minutes.
- **Connections through an IPsec tunnel:** on the XGS 3300, while a class of Traffic Priority had a queue in the
  switch, no IPv4 connection through a tunnel went into hardware (#1507). They do now, on both drivers. The exception
  is a connection that a rule or a class gives a mark (a DSCP other than 0) on its way into the tunnel: it stays with
  the firewall. The tunnel's own header now carries the mark of each packet that the firewall hands over to be
  encrypted. It had been 0 in all of them, so that a provider saw no priority in a tunnel's traffic. For a connection
  in hardware it still is 0 (#1553).
- **The end of a connection in hardware:** the drivers judge it themselves now, by how far the coprocessor says the
  connection has got. What does not belong to it goes no further, and nothing has to be set. Left out, as before:
  connections through a tunnel, those of a rule that keeps a sloppy state, and those that were in hardware when the
  rules were loaded again, the WAN had a new lease or an acceleration setting was changed. The bytes that hardware
  counted for a connection no longer go to a newer one from the same port.
- **A station that goes to another port of the same bridge:** its TCP connections go on, and each goes into hardware
  again by the new port once the station has sent something from there: within a second in the trial on the XGS 3300,
  within five on the XGS 136. On the XGS 2100 to 3300 what was sent to it kept leaving by the old port for as long as
  its connection stayed in hardware. That is still so for UDP, and for a connection that was in hardware when the rules
  were last loaded.
- **An appliance that stops,** where its host has AMD's own watchdog timer, as the XGS 136 and the XGS 3300 have, a
  dump device is set and the host's watchdog is on, as it is by default: what each processor was doing is written down
  before the timer restarts it. A stop left nothing until now, and behind a panic the timer could restart the appliance
  before its record was written. The timer restarts it 161 seconds after its last sign of life; it had been 131. The
  record is then in a problem report, in XGS: Problem Reports (for #988, #1005 and #1297). Where the kernel has stopped
  as well, nothing can be written, and the report says so.
- **XGS 87 to 138:** a front port that the coprocessor refused at first is asked for again. A late answer of the
  coprocessor's network agent can no longer stop the host. The log of the start says when that agent does not answer.
- **XGS 126, 136 and 138, the counters of the front ports:** what comes in by hardware through a port that does not
  hang on the switch - Port9 to Port12 of the XGS 126 and 136, Port5, Port6, F1 and F2 of the XGS 138 - was added to
  that port's counters four bytes a frame low, 0.3 % of full frames. Those four bytes are no longer taken off there.
  With the Intrusion Detection on, the first MiB of each connection, which it looks at before the connection goes into
  hardware, is still counted on Port1 instead of the port it came by.
- **Power over Ethernet:** a port that its owner switched off, or holds to 15.4 W, is so again behind a recovery
  of the coprocessor; it had come back on, at 30 W, until the next start. A command for it that the coprocessor's
  console refuses, there or at a start, is given again, up to nine times in three minutes. Where the port still does
  not read so after that, the system log says it.
- **Small things:** a command cut off on a coprocessor's console that asks for a password no longer leaves the
  switch's bus taken (for #1534). XGS: IPsec keeps the names of its connections while a configuration is being saved;
  it had shown their addresses instead.
  An appliance on the update channel "Test: every change merged, its checks passed" is offered a change once that
  change's own checks have passed. A failed run that an issue or a comment had started no longer holds it back.
  A start of an appliance with OPNsense's ntopng plugin is no longer called failed in XGS: Boot Records (for #1432):
  the plugin starts ntopng twice, and the error of the second start was counted.
  XGS: Overview, tab Datapath counters, no longer shows numbers without meaning at times on an XGS 2100 to 3300 with
  traffic: the answer to another command could be read in place of the counters.
- **The table of models:** the README's table and each model's page on the site say which ones owners run, with a link
  to what its owner wrote: the XGS 87, 107, 107w, 116, 116w, 126, 2100, 2300 and 3100.
- **Problem reports:** the host ID that FreeBSD makes of the board's UUID is withheld. A report of a restart says
  when the system log was last written, and where a dump device is set, a restart by software is no longer called a
  loss of power (for #601). A recovery is no longer reported as a driver that is not attached.

ahmedbebars asked for both headers of a tunnel's packet to be looked at (#1507): the tunnel's own is all that a switch
or a provider can see, and it had no mark.

npuep and octep both changed, so on every model the new driver takes effect at the next boot: restart the
appliance after the update. The look at the front ports and the record of a stop begin with the update itself.

An appliance on 0.1.0-alpha.14 or earlier takes this release once with the updater from before, which checks no
signature; the updater it installs takes only signed releases from then on
([docs/guide/updating.md](docs/guide/updating.md)).

Tried before this release, on 30 and 31 December 2026, both appliances updated from 0.2.0-alpha.6 by its own updater,
from an archive, as the release was not public yet:
- the XGS 136 (vendor version 21): npuep built on the appliance, the start drawn as eight stages, 8 PASS in 76.8 s,
  `verify.sh` 15 passed and 0 failed; every tab of its 37 pages opened in English and in Arabic, with no failed request
  but that of one plugin which is not installed there;
- the second XGS 3300 (vendor version 22): octep built on the appliance, 8 PASS in 120.7 s, `verify.sh` 10 passed and
  0 failed, and its 37 pages in the same way;
- 30 minutes of connection soak through the XGS 136, twenty of them with the Intrusion Detection on: 21,108,425
  connections, 559,299 made in hardware, no port frozen, none of 1,119,537 closings refused, 76,051,350 frames sent to
  be inspected, of which the driver lost 19 and netmap's queue in front of Suricata 20,014 (0.03 %), the coprocessor's
  free memory 50 % at the start and at the end;
- the same through the second XGS 3300: 17,464,458 connections, 367,526 made in hardware, no port frozen, none of
  619,940 closings refused, 51,814,738 frames sent to be inspected, the driver lost none and the queue 534 (0.001 %);
- the speed against 0.2.0-alpha.6, which had been started three times on 29 and 30 December, and this release three
  times, on the same two appliances with the same cables: the same within the scatter of the runs, in hardware and by
  the host;
- connections in hardware that something other than their two ends tries to end, over IPv4 and IPv6, with the Intrusion
  Detection on and off: 186 attempts, none of which ended one or closed a side of it, among them one of 300,000 resets
  on each appliance;
- thousands of connections that end at the same moment, as they should: 4,401 and 4,480 reset by the server on the XGS
  136 and the XGS 3300, 4,214 and 4,190 closed by it, of 5,000 asked for each time, of which the test server did not
  take the rest; every client was told within 0.31 seconds, and no end refused;
- the coprocessor stopped on purpose on each: taken up again in place after 87 s on the XGS 136, which had had no IPsec
  tunnel since its start, and after 172 s on the XGS 3300; a client behind them was 110 and 135 s without an answer.
  With a tunnel the XGS 136 restarts instead, as before, and did so in this check;
- a WAN by PPPoE on a front port of each: eight transfers of 150 MB came whole on each, and 1,250 connections ended as
  they should on each: 1,000 closed and 200 reset by the server, 50 to a port that nobody listens on. Such connections
  stay with the host, as before;
- the update from 0.2.0-alpha.5, by that release's own updater: 210 s on the XGS 136, which brought its 21 plugins up
  to date in the same run, 69 s on the XGS 3300, with every file and every setting in its place;
- RELEASING.md's lab checks: npuep refuses to be unloaded while it is in use, octep to be detached while a ring is
  held, and the XGS 3300's coprocessor writes nothing into the host's memory once its rings are stopped (40,713 words
  in the second before, 0 in the second after);
- on two builds of 30 December, with the drivers as they were on that day and the scripts that these trials rest on:
  each appliance stopped whole, its watchdog held back for good, and a record of every processor written after 130 s,
  the new kernel 191 s (XGS 136) and 181 s (XGS 3300) after the stop; a start of the XGS 3300 whose front ports were
  kept from coming, which after 437 s without one took its coprocessor up again and had all 16 back 185 s later; a PoE
  port of the XGS 136 that its owner had switched off, off again behind a recovery;
- each change's own trial or test, recorded in its pull request;
- npuep and octep built with the kernel's module flags and warnings as errors: no warning; every check of the checks
  workflow passed on the commit.

Not tried before this release:
- the update from 0.2.0-alpha.6 to this release through XGS: Updates' releases channel: it will be tried on both
  appliances as soon as this release is out;
- an XGS 87, 107, 116, 126, 138, 2100, 2300 or 3100: none runs in the lab. Vendor versions other than 21 on the XGS 136
  and 22 on the XGS 3300; an owner's XGS 136 with version 22 runs 0.2.0-alpha.6 (#1432), and on another one, with
  version 23, its driver is loaded and ready (#625);
- a pair of appliances with CARP and pfsync, last measured in November; an update from a release before 0.2.0-alpha.5;
- a station that is carried from one port of a bridge to another: the trial moved the far end's link instead;
- shown by tests alone: a recovery ended at fifteen minutes and a reload of the interfaces at 300 seconds, a
  coprocessor that refuses every port, an appliance on which no front port ever worked, a console with a password;
- a recovery beside an Intrusion Detection that inspects the management port as well;
- traffic of people: the lab's is made by programs.

### Fixes

- The switch's bus is given back after any login on the console, and the main channel goes by a commit's own checks ([#1546](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1546))
- Front ports that stay dark are brought back by the appliance itself, and a stopped reload is asked again ([#1548](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1548))
- Connections through a tunnel go into hardware again, and its header carries the packet's DSCP ([#1552](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1552))
- An XGS 87, 107 or 138 keeps its driver when its front ports stay dark, and restarts ([#1554](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1554))
- The closing check: the drivers judge the FINs and resets of connections in hardware themselves, and look once more before pf ([#1556](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1556))
- A recovery is held against what was there before it, and three smaller things of it ([#1557](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1557))
- The switch's four bytes are taken off only what comes in by a port behind it ([#1558](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1558))
- XGS: Boot Records: a start script whose service runs already is no failure ([#1560](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1560))
- XGS: Overview: the fast-path counters are read from their own answer ([#1561](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1561))

### Improvements and additions

- A host that stops leaves a record of what each processor was doing ([#1547](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1547))
- A pull request builds the drivers it changes, and no driver is published that its kernel would refuse ([#1550](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1550))
- The project is in beta ([#1559](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1559))

### Documentation

- The check of 0.2.0-alpha.6 before its release as a page, and a release's number reads right on the site's Arabic pages ([#1545](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1545))
- The table of models says which ones owners run, with a link to each owner's words ([#1551](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1551))
- README: the pages, the measurements and the status card as moving pictures ([#1562](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1562))
- The XGS 136's drawings show which part each front port hangs on, and the reset page is rewritten in plain steps ([#1555](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1555))

## 0.2.0-alpha.6 - 2026-12-29

The fixes and additions merged since 0.2.0-alpha.5, gathered: port forwards go into hardware, downloads that
stood still go on, the XGS 87 to 138 keep their ports under a heavy load and have them back sooner after a
recovery of the coprocessor, a recovery that does not finish is reported, and XGS: Boot Records lists its boots.
- **Connections in hardware, every model:** a port forward's connections go into hardware; they worked before, at
  the host's speed (#1489). One that is translated at both ends, as NAT reflection does with "Automatic source NAT
  for Reflection", stays with the firewall. An Intrusion Detection in IDS mode, which only listens, sees only how
  these connections start now, as of all others in hardware; it had seen them whole. A download no longer stands
  still after Hardware offloading was switched off and on again (#1501), nor when it goes through NAT and comes in
  by a port with a larger MTU than the one it leaves by (#1483). The firewall's check of a reset against the
  connection's own numbers covers one that had come back from the hardware to the firewall and gone into it again,
  as long ones often do (for #679), and a client that resets a connection and opens the next one from the same port
  no longer waits a second for it (#1519). The Captive Portal's clients go into hardware again after a recovery
  (#1510).
- **"Cut in hardware", every model:** a connection that a watched block list or a TLS fingerprint cuts stops, also
  one through an IPsec tunnel and one made while the setting was off; these two had gone on for as long as their
  sender sent (#1509).
- **"Inspect, then hardware", every model:** connections from a VLAN no longer stop: they are inspected and then go
  into hardware (#1469). Connections with frames longer than 1,500 bytes no longer stop either: while the Intrusion
  Detection runs the firewall carries them, at its own speed, and they are inspected only where it listens on one
  of their ports (#1468). With "Drop when the inspection stops" on, a connection that begins while the Intrusion
  Detection is not reading, at a start until it runs and at its restart, stays with the firewall, uninspected,
  until it reads again; it had gone into hardware uninspected for as long as it lasted (#1470). Two inspected
  connections no longer lose frames to each other under a very heavy load: in twenty minutes on an XGS 136, 7,862
  of 4,819,774 inspected frames were lost, and 1 of 4,795,813 now (#1482).
- **The XGS 2100, 2300, 3100 and 3300:** a frame that arrives damaged leaves with the checksum it came with, so its
  receiver throws it away; it had been given a new one that fitted the damage, so a download could end in a TLS
  error, and a file fetched without TLS be wrong unseen (for #1471). A packet capture no longer stops the
  coprocessor when a long datagram passes, which had taken every front port away for six minutes; for that, while a
  capture runs on a front port or "Copies for packet capture" is on, the firewall carries the connections that go
  from a port with a larger MTU to one with a smaller, and those through an IPsec tunnel (#1493). A late answer of
  the coprocessor at a start or a recovery no longer leaves the ports up and carrying nothing (#1515). Under load
  the driver no longer stops what the firewall carries for up to 38 milliseconds once a second to write a line on
  the console (#1380).
- **The XGS 87, 107, 116, 126, 136 and 138:** a heavy load of new connections is no longer taken for a coprocessor
  that has stopped, which could cost every front port for five minutes (#1481). An XGS 136 with a thousand
  connections in hardware has its ports back 41 seconds after a recovery began, where it had taken 139 and 145
  (#1487). A start at which the coprocessor's port control answers late no longer leaves every front port down until
  the next start: the driver goes on asking, and the ports come up a few seconds after the answer. Until then XGS:
  Overview has "Port control ready: no" and `verify.sh` says that no front port is up, and XGS: Boot Records counts
  the start as failed and says why (#1537, for #1503). The internal link between the firewall and its coprocessor
  (`mvmgmt0`, not the MGMT port) comes back when the coprocessor's end was set up again; it had stayed lost until
  the appliance was restarted or the interface set down and up by hand (#1022).
- **The switch inside the appliance, every model:** the project's switch tool takes turns on the switch's bus with
  the coprocessor's own programs. Without that, the tool used by hand on an XGS 136 had a linked port shown as down
  for four and a half minutes (#1240), and a start of an XGS 2100, 2300, 3100 or 3300, which uses the tool, could
  have left a port with a wrong link (#1504). A program on the coprocessor that was ended during its turn could
  leave the port control waiting for good: traffic went on, but no port's link, address or frame limit was followed
  until the coprocessor restarted. The turn is given back now within minutes, without a restart. For that the
  appliance looks at the turns every ten minutes, and on the XGS 87 to 138 it puts the switch tool on the
  coprocessor (#1534). Traffic Priority no longer says that the switch has changed, nor refuses an Apply, because
  two pages read the switch at the same moment (#1530).
- **A recovery of the coprocessor, every model:** one that brings the coprocessor back but no front port counts as
  failed now. The XGS 87 to 138 reset the coprocessor once more; where that does not help, and on the other models
  at once, the appliance restarts by itself, three times in 24 hours at most, with the reason in the system log.
  This is so while "When the fast path stops" is at its default (#1513, for #1297). An Intrusion Detection in IPS
  mode that inspects front ports alone is stopped right before the driver is taken out and started again at the
  end; it had gone on, and in one recovery of an XGS 3300 written 2,226,799 lines of errors (#1512). A recovery that
  did not finish while the coprocessor answers is an error in the system log and a problem report (for #1502). After
  one that was ended at its limit of fifteen minutes, look at Services: Intrusion Detection: it can be off until the
  next recovery or start. A recovery that waits writes down what it waits in (for #984).
- **Settings and pages:** XGS: Boot Records lists its boots in every language; it had listed none (#1494). The boot
  screen draws each stage once in a narrow console (#1466) and passes a healthy first start from the factory
  configuration (#1491). XGS: Updates offers no older release of a plugin, and in XGS: Settings, Hardware, each
  setting stands under the heading it belongs to; no setting, name or default changed (#1497). While OPNsense was
  saving its configuration, a script that read it in that moment went by its defaults: a PoE port that was switched
  off could be switched on, and a Captive Portal client's connections could leave the hardware. Every script waits
  for the save now, five seconds at most (#1533).
- **Problem reports:** the key of a business edition's subscription is withheld; up to 0.2.0-alpha.5 a report could
  carry it, and none of those published was found with one (#1518). An error that a script logged while OPNsense's
  own update was replacing Python is not filed once what was missing is there again (#1479), and a time by a clock
  not set yet is said to be one (#1477).
- **Known, in OPNsense itself:** with the Intrusion Detection in IPS mode on a bridge, OPNsense 26.7's kernel can
  panic. Until that is mended there, use IDS mode on a bridge, or IPS mode on an interface that is not one (#1461).

Contributors in this release: jay23606 (#1467, the boot screen in a narrow console) and FazlyMR (#1523, the two flash
chips of an XGS 136, and the right COMPHY lanes of its ports 9 to 12, #1541).

npuep and octep both changed, so on every model the new driver takes effect at the next boot: restart the
appliance after the update.

An appliance on 0.1.0-alpha.14 or earlier takes this release once with the updater from before, which checks no
signature; the updater it installs takes only signed releases from then on
([docs/guide/updating.md](docs/guide/updating.md)).

Tried before this release, on 2026-12-29, each installed by XGS: Updates from main at bf2b4ddc
(what was merged after it is pages and tests alone: #1541, #1543):
- the XGS 136 (vendor version 21): npuep built on the appliance, the boot drawn as eight stages, 8 PASS
  in 76.0 s and 76.6 s, all 14 front ports bound, `verify.sh` 15 passed and 0 failed; every tab of its 37
  pages opened in English and in Arabic, with no error of a page;
- the second XGS 3300 (vendor version 22): octep built on the appliance, 8 PASS in 118.6 s and
  120.2 s, `verify.sh` 10 passed and 0 failed, and its 37 pages in the same way;
- 30 minutes of connection soak through the XGS 136, twenty of them with the Intrusion Detection on:
  21,594,565 connections, 552,147 made in hardware, 74,332,096 frames sent to be inspected, 2 of them lost by
  the driver and 19,742 dropped by netmap's queue in front of Suricata (corrected on 2026-12-30), no port
  frozen, none of 1,124,259 closings refused that the firewall would have taken, the coprocessor's free
  memory 50 % at the start and at the end;
- the same through the second XGS 3300: 17,547,369 connections, 361,149 made in hardware, 50,920,022 frames
  inspected and none lost, no port frozen, none of 631,807 closings refused;
- the speed against 0.2.0-alpha.5, each release started twice or more in turns on the same two appliances: the
  same within the scatter of the runs, in hardware and by the host. With the Intrusion Detection on, under a
  heavy load, the drivers of 0.2.0-alpha.5 lost 26 to 44 inspected frames a second on both, this one's 0.0 to 1.2;
- a port forward's connections in hardware, nine kinds of nine whole; downloads that went on while Hardware
  offloading was switched off for three seconds, eight of eight; a packet capture on the XGS 3300 beside
  datagrams of 4,000 bytes, 400 of 400 whole, the coprocessor answering throughout;
- the coprocessor lost on purpose, five times on the XGS 3300 and twice on the XGS 136 (its fast path stopped,
  its Linux restarted under a load, its programs stopped while its kernel went on answering, the same right after
  a start, OPNsense's reload held during the recovery): taken up in place each time, no appliance restarted. The
  front ports were back 141 to 213 s after the stop on the XGS 3300, 103 and 104 s on the XGS 136;
- a turn on the switch's bus left taken by a program of the coprocessor on purpose (#1534), three rounds on each:
  given back by the project after 51 to 80 s each time, nothing restarted;
- RELEASING.md's lab checks: neither driver lets itself be unloaded while it is in use, and the XGS 3300's
  coprocessor writes nothing into the host's memory once its rings are stopped (40,713 words in the second
  before, 0 in the second after);
- each change's own trial on the lab appliances, recorded in its pull request;
- npuep and octep built with the kernel's module flags and warnings as errors: no warning; every check of the
  checks workflow passed on the commit; the difference to 0.2.0-alpha.5 read by three reviewers who had not
  written it.

Not tried before this release:
- the update from 0.2.0-alpha.5 to this release through XGS: Updates' releases channel: it is tried on both
  lab appliances once the release is published;
- any XGS 87, 107, 116, 126, 138, 2100, 2300 or 3100, and vendor versions other than 21 on the XGS 87 to 138
  and 22 on the XGS 2100 to 3300: the lab has none of them running this project;
- on the XGS 87 to 138, a connection cut inside an IPsec tunnel (#1509) and the Captive Portal's clients after a
  recovery (#1510): both were tried on the XGS 3300;
- an Intrusion Detection that inspects the management port as well, during a recovery;
- a recovery that is ended at its limit of fifteen minutes;
- an owner's traffic: the lab's is made by programs.

### Fixes

- Boot screen: redrawn rows no longer leave a row behind in a narrow console ([#1467](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1467))
- Boot screen: a finished row as wide as the console keeps its last letter ([#1473](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1473))
- selfcheck kit: a switch that was not done is done again, and a part may only warn ([#1462](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1462))
- selfcheck kit: what cannot be looked at is no failure ([#1472](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1472))
- verify.sh: a heartbeat missing because npuep's datapath is not up is said so, not called an older driver ([#1474](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1474))
- reporter.py: a time by a clock not set yet is said so, and not taken for another boot ([#1477](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1477))
- reporter.py: a handshake never made says when the driver holds the coprocessor as gone ([#1478](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1478))
- reporter.py: a failure whose cause is over when it is read is not filed ([#1479](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1479))
- Inspect, then hardware: VLANs, longer frames, and connections that begin while Suricata is not reading ([#1480](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1480))
- npuep: the receive thread makes room for the poll, and a silence counts from what was asked ([#1486](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1486))
- octep: a frame leaves with the checksum it came with ([#1484](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1484))
- npuep: nothing is asked of a coprocessor that is gone, so its recovery no longer takes minutes ([#1488](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1488))
- Three driver mends: translated downloads with long frames, the inspection's table, the poll as a heavy load begins ([#1490](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1490))
- XGS: Boot Records lists its boots again, and in every language ([#1495](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1495))
- XGS: Updates offers no older release, IPsec names a tunnel by its ends, and each setting has its own heading ([#1498](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1498))
- relay: a hand-written report is its own appliance's, whatever its title ([#1499](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1499))
- A changed acceleration setting lets go of the connections in hardware ([#1511](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1511))
- XGS 87 to 138: a lost management link comes back, and a recovery sees to its network agent ([#1513](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1513))
- Self-check: look again where the record is damaged or not writable ([#1514](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1514))
- Port forwards go into hardware, and a packet capture no longer stops the coprocessor ([#1516](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1516))
- A late acknowledgement no longer leaves the ports dead, and a recovery ends the Intrusion Detection first ([#1517](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1517))
- Problem reports withhold the key of a business edition's subscription ([#1518](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1518))
- The menu's XGS section has its icon as wide as the other sections' ([#1521](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1521))
- A blind reset no longer ends a revived connection, and a cut stops every connection it names ([#1522](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1522))
- Self-check kit: a plugin's older cron line or hook, kept by pkg, is taken away ([#1527](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1527))
- Behaviour tests: pf's own tables are not taken for something left behind ([#1529](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1529))
- The switch's queues: a reading takes the lock a writing takes ([#1531](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1531))
- A configuration being saved is waited for, and a first start from the factory file passes ([#1533](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1533))
- The switch tool takes turns on the bus with the coprocessor's own programs ([#1536](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1536))
- A network agent that is silent or late is asked on, and a start without front ports is called failed ([#1537](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1537))
- A turn on the switch's bus that a program of the coprocessor's left taken is given back, and a console that a cut command held is let go ([#1542](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1542))

### Improvements and additions

- A recovery that waits writes down what it waits in, before it is ended ([#1532](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1532))
- The site shows the appliances in the lab, with their fronts drawn ([#1496](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1496))
- Photographs by owners: the taker's own notice, and how to give them ([#1500](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1500))
- check-gui-strings: the catalogue is asked for again where GitHub is busy ([#1476](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1476))
- Tests: each names the pull request of its fix, and a saved configuration is always met half written ([#1543](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1543))
- What to know before installing, on a page of its own ([#1535](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1535))
- README: Redders03 among the contributors ([#1460](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1460))
- README: one line on the cards of both who work on hardware not yet supported ([#1463](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1463))
- The project turns two: a banner for a week, on the home page and for every README ([#1524](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1524), [#1526](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1526))

### Documentation

- Limitations: Suricata in IPS mode on a bridge can panic OPNsense 26.7 ([#1461](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1461))
- docs: which plugins have the self-check, three more advisories, and jay23606's change of the boot screen ([#1485](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1485))
- docs: the two SPI flash chips of an XGS 136, photographed and read out ([#1523](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1523))
- os-openwisp has its first release ([#1538](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1538))
- The XGS 136's page names the right COMPHY lanes for ports 9 to 12 ([#1541](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1541))

## 0.2.0-alpha.5 - 2026-12-23

The fixes and additions merged since 0.2.0-alpha.4.3, gathered: the ARMADA family's bring-up waits for a
coprocessor that comes up late, an update no longer fetches the kernel's sources for a module the library
signs minutes later, CARP works on the OCTEON TX family's ports and VLANs, and the problem reporter tells
apart the faults it had taken as one.
- **The ARMADA family (XGS 87, 107, 116, 126 and 136), a coprocessor that comes up late:** the driver
  waits for it within a bring-up window, instead of leaving every front port down until it is loaded
  again by hand. An owner's XGS 136 of vendor version 22 brought no port up at any boot: its
  coprocessor's software started only at a later load's handshake (#1450, #1434).
- **Updates and the module library:** an update of a release published minutes ago waits for that
  release's signed module, which the library builds on GitHub 7 to 12 minutes after a release, instead
  of fetching about 350 MB of the kernel's sources to build the driver itself (#1420, #1417). Where the
  library has no module for the driver sources installed and the module kept runs, the installer fetches
  the kernel's sources once and builds (#1419), and a rebuild under `NOFETCH=1` still reads the library
  over the network (#1404). A rebuild that cannot get the sources for a module already built for its
  kernel logs notices, not errors, so the problem reporter no longer files them (#1448); a stamp that
  cannot be written names its file and why (#1436).
- **The OCTEON TX family (XGS 2100, 2300, 3100 and 3300), CARP:** a port or a VLAN that carries a CARP
  address takes the coprocessor's BOTH mode, so the frames for the virtual address reach the host, and a
  mode the coprocessor refuses is asked again (#1422, #1400). An XGS 2100's expansion module keeps its
  first two ports: the bring-up takes the panel's ports from the model's table, not the XGS 3300's twelve
  (#1421, #1438).
- **The OCTEON TX family, vendor version 21:** the fast path's heartbeat, which octep does not ask on
  that version, is said by `fastpath-monit.sh` and `verify.sh`, not alerted for (#1447).
- **Plugins:** two updates started a moment apart run one after the other, not both at once (#1410), the
  project's own update starts its plugins' runner under the same lock (#1416), and a check that met the
  list's look at the lock still asks GitHub (#1399).
- **Problem reports:** a dump's panic is kept over an earlier boot's trap (#1388); a running update is
  not called stopped when the clock steps within a boot (#1396); a failed update's cause is in its
  signature, so different failures are different problems, and a coprocessor lost after its handshake is
  told as that (#1405); a driver not rebuilt carries the build log's end (#1418); a hand-made cron job is
  named among the stray files (#1425).
- **The boot token:** made with `od -tx1`, so a token whose first digit is 0 keeps its sixteen digits on
  FreeBSD; on the XGS 136, 309 tokens of 5,000 made the old way had lost one (#1452).
- **Pages:** XGS: IPsec, Counters names each counter by its driver's description (#1435); XGS: Updates
  and Overview say when a module was taken from the library (#1426); Watch for unusual traffic counts
  hardware traffic on every appliance (#1424).

jay23606's changes in this release: #1384, #1388, #1396, #1410 and #1452.

npuep and octep both changed, so on every model the update takes effect at the next boot.

Tried before this release, on 2026-12-23, each installed by XGS: Updates from main at 591281a3, the
commit this release is made from:
- the XGS 136 (vendor version 21): npuep built on the appliance, the boot drawn as eight stages, 8 PASS
  in 74.7 s, the boot token sixteen digits, all 14 front ports bound, `verify.sh` 15 passed and 0 failed;
- the second XGS 3300 (vendor version 22): octep built on the appliance, 8 PASS in 118.9 s, `verify.sh`
  10 passed and 0 failed;
- 30 minutes of connection soak through the XGS 136: 24,767,138 connections, 609,720 made in hardware,
  no port frozen, the coprocessor's free memory 50 % at the start and at the end;
- 30 minutes of connection soak through the second XGS 3300: 21,703,750 connections, 600,598 made in
  hardware, no port frozen;
- each change's own trial on the lab appliances, recorded in its pull request: the bring-up window and
  a soak of it on the XGS 136 (#1450), the heartbeat's wording (#1447) and the follower's notices (#1448)
  on both, the boot token on both (#1452);
- npuep and octep built with the kernel's module flags and warnings as errors: no warning; every check of
  the checks workflow passed on the commit.

Not tried before this release:
- the update from 0.2.0-alpha.4.3 to this release through XGS: Updates' releases channel: it is tried
  on both lab appliances once the release is published;
- a coprocessor that comes up late: the lab's come up on time, and the bring-up window stayed shut at
  every boot; #1434's appliance is an owner's;
- CARP with a second appliance as BACKUP: the lab has one OCTEON TX appliance in reach; an owner's
  cluster is on #1400;
- an OCTEON TX appliance of vendor version 21, and an XGS 2100: the lab has neither.

### Fixes

- selfcheck kit: a skipped class skips its methods too ([#1384](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1384))
- reporter: keep the dump's panic over an earlier boot's trap in the message buffer ([#1388](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1388))
- reporter: do not call a running update stopped while its apply lock is held or it runs this boot ([#1396](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1396))
- The follower reads the module library over the network under NOFETCH=1 ([#1404](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1404))
- Reporter: a failed update's cause in its signature, a coprocessor lost after its handshake told as that ([#1405](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1405))
- Plugins: two updates started a moment apart both run (issue 1409) ([#1410](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1410))
- self-check kit: cron looked for by its pid file, not by its name ([#1414](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1414))
- plugins.py: sync() starts its runner under the start lock, as start() does ([#1416](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1416))
- reporter.py: a failed update whose driver was not rebuilt carries the build log's end ([#1418](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1418))
- install.sh: fetches the kernel's sources once where the library has no module and the one kept runs ([#1419](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1419))
- update.py: an update of a release published minutes ago waits for the release's signed module ([#1420](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1420))
- The bring-up takes the panel's ports from the model's table, so an XGS 2100's module keeps tags 1 and 2 ([#1421](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1421))
- Behaviour tests: a daemon gone by the end counts only if it had run a minute before the test ([#1423](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1423))
- A port or a VLAN that carries a CARP address takes BOTH, and a mode the coprocessor refuses is asked again ([#1422](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1422))
- reporter.py: a hand-made cron job is named however many stray files the plugin's folders hold ([#1425](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1425))
- npuep: a coprocessor that comes up late is waited for, within a bring-up window ([#1450](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1450))
- fastpath-monit.sh, verify.sh: the heartbeat octep does not ask on vendor version 21 is said, not alerted for ([#1447](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1447))
- kernel-follow.sh: sources that cannot be had for a module kept for its kernel are notices ([#1448](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1448))
- Boot token: use od -tx1 so FreeBSD's space padding cannot drop a digit ([#1452](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1452))

### Improvements and additions

- website, relay: wrangler named at one exact version, which Dependabot moves ([#1389](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1389))
- build(deps): bump shivammathur/setup-php from 2.40.0 to 2.41.0 in the actions group ([#1390](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1390))
- tools/add-copyright.py: the count it prints is the files it reads ([#1392](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1392))
- Self-check kit: configd or cron not found is looked for again for a minute before services fails (S10) ([#1398](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1398))
- Plugins: a check that met only the list's look at the lock asks GitHub all the same ([#1399](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1399))
- Completion: what is out of reach listed outside the weights, the figures with one decimal ([#1406](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1406))
- XGS: Problem Reports: the preview's relay row reads Report relay ([#1407](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1407))
- Releasing: leaving alpha goes in stages, beta and then stable ([#1412](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1412))
- Wording: decisions, signing and lab records stated without naming a person ([#1413](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1413))
- Watch for unusual traffic: hardware traffic counts in the volumes on every appliance ([#1424](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1424))
- XGS: Updates and Overview: a module taken from the library reads as taken, and the netmap rows name Zenarmor ([#1426](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1426))
- test-reporter.py: ResetReasonTest keeps reset_reason.py away from the real kenv ([#1428](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1428))
- fastpath.py: logs under the driver whose heartbeat it reads, npuep on the ARMADA family ([#1429](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1429))
- octep: dp.fast_make's description names its two limits and their defaults ([#1431](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1431))
- check-doc-references.py: a citation is held to the name just before it, not to any name of its line ([#1430](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1430))
- Docs: the lab's test order, the updater from before, a port 26.7.11 left down, feeder.py on the freeze ([#1433](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1433))
- XGS: IPsec, Counters: each counter named by its driver's description, its sysctl name beside it ([#1435](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1435))
- kernel-follow.sh: a stamp that cannot be written names its file and why, the module left as it was ([#1436](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1436))
- Expansion modules: an XGS 2100's A8 and A7 read from its platform database ([#1438](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1438))
- README: the contributors as drawn cards, sovking among them, and every change in AUTHORS ([#1439](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1439))
- Docs: the defaults since 2026-11-14 and 2026-10-26, vendor version 19.0, the boards the installer serves, the plugins with the self-check ([#1444](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1444))
- Soak record: an OCTEON TX soak's line can give its frames received and receive-ring stalls, per million frames and frames per stall ([#1446](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1446))
- test-npuep-attach.py: LateFree's harness includes sys/types.h, so it compiles on FreeBSD ([#1449](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1449))
- README: the contributors' cards in short lines ([#1451](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1451))

### Documentation

- README: what the project is first, installing before the measurements ([#1387](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1387))
- docs/measurements: fibre modules in the XGS 136's cages, a loop at 1G and a BiDi module ([#1335](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1335))
- Docs and texts level with main: table sizes, the XGS log's tags, the give-back count ([#1445](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1445))
- Completion tables level with what was measured and found since October ([#1393](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1393))
- Docs: the installer fetches the sources where the module is kept, and an update waits for a release's module ([#1437](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1437))

## 0.2.0-alpha.4.3 - 2026-12-20

A release for four fixes, out ahead of the next gathered one, so that the bring-up's longer wait for the
coprocessor's network agent reaches the OCTEON TX appliances of vendor version 21; killahop's readings from
their XGS 87 and their place among the contributors (#1373, #1374) come with it.
- **The OCTEON TX family (XGS 2100, 2300, 3100 and 3300), vendor version 21:** the bring-up waits up to
  120 s, not 40, for the coprocessor's network agent to answer. On vendor version 21 it answered after 32
  to 38 s at the six boots two owners' appliances record, an XGS 3100 and an XGS 3300, and at one boot of
  each it took longer than 40 s, so the bring-up went on and bound none of the front ports (#1366). The
  wait ends at the first answer: a boot whose network agent answers sooner waits no longer than before.
- **Problem reports, a panic with no trap before it:** a panic the kernel calls itself - a failed
  assertion, or one asked for, as kdb_sysctl_panic - is reported from the message buffer with its panic
  line, the ten lines before it and its backtrace. Until now it carried the buffer's last lines alone, the
  end of the backtrace, without the panic line or the frames that name what called it (#1348). The change
  is jay23606's (#1355).
- **Problem reports, an update that stopped:** an update from XGS: Updates that the appliance restarted
  under is reported once, as the failure it is, and the os-xgs-npu row of each report says it until
  XGS: Updates calls it failed. Until now nothing said it before XGS: Updates was opened, and a report
  sent in between named the files that update had already copied as modified, under the release from
  before (an XGS 116's report on #1237).
- **Problem reports and the support bundle, the front panel:** os-frontpanel's lines are read under
  front-panel, the name its rc script has logged as since its first release and its screen client and
  menu since its 1.0.10. The bundle had left them out, and an error under that name would not have been
  reported.

No driver changed: the update takes effect without a restart, and the bring-up's wait at the next boot.

Tried before this release:
- on the second XGS 3300 (vendor version 22), 2026-12-20, the four changes installed together, three
  restarts (two after a panic, one orderly): the network agent answered after 8, 7 and 7 s, front ports
  after 80, 86 and 85 s; after the orderly one, verify.sh 9 passed and 0 failed and no report was filed;
- on the same appliance, an update record left running and a restart under it: one report after the
  boot, "update to def9a724c0c0 failed: the update stopped before it finished - the appliance restarted
  under it", its os-xgs-npu row saying the update did not finish; nothing more at the next looks or the
  next boot;
- on the same appliance, a line at error level under front-panel: an os-frontpanel report, where
  0.2.0-alpha.4.2's reporter made none; a support bundle with 93 lines under front-panel, where
  0.2.0-alpha.4.2's had 26;
- the message buffer of a panic with no trap on the same appliance (`sysctl debug.kdb.panic=1`): this
  reporter keeps 23 lines of it, the panic line and its backtrace among them, where 0.2.0-alpha.4.2's
  keeps 15 without the panic line;
- on the XGS 136 (ARMADA), the reporter and the support bundle of these changes: a look and a bundle made
  cleanly, an orderly restart reported nothing, verify.sh 14 passed and 0 failed;
- the tests, on Linux: tools/test-reporter.py 114, tools/test-bundle-early.py 10, tools/test-bringup.py
  42 and tools/test-recover.py 56, all passing.

Not tried before this release:
- an OCTEON TX appliance of vendor version 21: the lab has none. A network agent later than 40 s is seen
  only on an owner's appliance;
- an update started from XGS: Updates and restarted under: the lab's record was written for the test;
  the update itself from 0.2.0-alpha.4.2 is tried once this release is published;
- a report of a panic with no trap made on an appliance: with its dump saved, a panic is reported from the
  dump, as before; the restart of the second XGS 3300 after one without a dump kept no message buffer of
  the boot before.

### Fixes

- Report backtraces for panics without traps ([#1355](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1355))
- reporter, bundle: os-frontpanel's lines read under front-panel ([#1381](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1381))
- reporter: an update that stopped before this boot is told as one ([#1382](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1382))
- bringup.sh: NetAgent waited for up to 120 s, not 40 ([#1383](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1383))

### Documentation

- README: killahop among the contributors, for the XGS 87 readings and tests ([#1373](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1373))
- docs: killahop's readings from their XGS 87 ([#1374](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1374))

## 0.2.0-alpha.4.2 - 2026-12-20

A release for two fixes for the OCTEON TX family (XGS 2100, 2300, 3100 and 3300), out ahead of the next
gathered one; the two changes merged since 0.2.0-alpha.4.1 come with it: the boot screen starting where
OPNsense 26.7.11p3 now puts the boot's first steps (#1369), and every model in the issue forms (#1368).
- **A boot of the coprocessor that went on was restarted, since 0.2.0-alpha.4.** Right after the
  handshake the bring-up read from the coprocessor's memory before its readiness register had its
  magic, and the driver takes such a read for a reset. The magic is written about 26 s after the
  driver loads, and the handshake is made at about the same moment: at the boots where the magic came
  a second or more later, the coprocessor was taken as gone and the bring-up restarted it from its
  console - two minutes more before the front ports. So it went at every boot of an owner's XGS 3100
  and at most of the second XGS 3300's (#1366). Nothing is now read from there before the magic.
- **Vendor version 21:** a coprocessor taken as gone during the boot is taken up again once its new
  boot waits for the host - and vendor version 21 says so with other lines than versions 22 and 23.
  Its software prints its build ("Detected platform ...") and then that its request handler is up, and
  never the line the bring-up and the recovery waited for, so both waits ran out and the front ports
  stayed down (#1366). They now take those two lines in that order, after a line of the new boot's
  first 28 s; on versions 22 and 23 they read as before.

No driver changed: the update takes effect without a restart, and at the next boot.

Tried before this release:
- on the second XGS 3300 (vendor version 22), 2026-12-20, three restarts with the bring-up that reads
  nothing before the magic: none taken as gone, front ports after 91, 86 and 86 s. Of the five
  restarts before them with the old read, from 2026-12-19 18:45Z, four were taken as gone, front ports
  after 214 s or more;
- on the same appliance, 2026-12-19 20:27Z, the taking up again with the new console readers: its
  console asked to restart it, its new boot read as waiting for the host 75 s later as before, front
  ports after 214 s, the boot screen 8 of 8;
- on the console log in the support bundle of the owner's XGS 3100 (vendor version 21, three boots):
  the released readers miss its new boot both times, these take it - the bring-up's read, and the
  recovery's 43 s after the console was asked;
- the tests, on FreeBSD: tools/test-bringup.py 40 and tools/test-recover.py 56, all passing.

Not tried before this release:
- an OCTEON TX appliance of vendor version 21: the lab has none. The boots of the owner's XGS 3100, as
  its console log has them, made the handshake at the moment those of the second XGS 3300 do, and were
  taken as gone five seconds after it, six of six; what a second handshake gives there, after a new
  boot is taken, has not been seen.

### Fixes

- bootscreen.py: the start right after rc.boot.d/var too ([#1369](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1369))
- bringup.sh, recover.sh: a vendor version 21 boot waiting for the host ([#1370](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1370))
- bringup.sh: nothing read from BAR2 before the readiness magic ([#1372](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1372))

### Improvements and additions

- Issue forms: every model in the Appliance list ([#1368](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1368))

## 0.2.0-alpha.4.1 - 2026-12-19

A release for one fix, out ahead of the next gathered one; the changes to the checks and tools merged since 0.2.0-alpha.4 come with it.
- **The OCTEON TX family (XGS 2100, 2300, 3100 and 3300), vendor version 21:** the driver no longer asks the
  heartbeat of a fast path of vendor version 21, which has no answer to it. An owner's XGS 3300 whose
  coprocessor runs vendor build 19.5.3 answered none of ten beats after a cold start while its coprocessor
  ran, was taken as gone 50 s after every start, and had the recovery begun on a coprocessor that had not
  stopped (#1362, #1364). On vendor version 21 the heartbeat stays off and the kernel says so once; on 22 and
  23 it runs as before.

octep changed, so on the OCTEON TX models the update takes effect at the next boot.

Tried before this release, on 2026-12-19, on the second XGS 3300 (vendor version 22), from a restart each time:
- a test build of the fix that takes version 22 for 21: the heartbeat not asked, its line said once, the
  coprocessor not taken as gone, ping through the fast path 3 of 3;
- this release's octep: 70 of 70 beats answered, in 136 to 138 us, the coprocessor not taken as gone;
- this release's octep, a 30-minute connection soak: 21,875,472 connections, 585,449 made in hardware,
  no port frozen, the connection table at most 426 of 2,000,000, the coprocessor's memory 5 % free at the
  start and at the end, and 629 of 629 beats answered through it.

Not tried before this release:
- an OCTEON TX appliance of vendor version 21: the lab has none, its XGS 3300s run versions 22 and 23;
- a fast path stopped on purpose on vendor version 22: the heartbeat's judging and the recovery are
  unchanged;
- the update itself from 0.2.0-alpha.4 through XGS: Updates: it is tried on the second XGS 3300 once the
  release is published.

### Fixes

- octep: a fast path of vendor version 21 is not asked the heartbeat, which it has no answer to ([#1364](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1364))

### Improvements and additions

- selfcheck/generate.py: the files it writes from a template carry the origin lines ([#1358](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1358))
- build(deps): bump vmactions/freebsd-vm from 1.6.0 to 1.6.1 in the actions group ([#1357](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1357))
- plugin-headers.yml asks every plugin for its origin lines too ([#1359](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1359))
- reproduce.py: a download whose failure passes is tried again ([#1360](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1360))
- workflows: two spaces before the version comment of every pinned action ([#1361](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1361))

### Documentation

- Origin lines made stricter, asked for by CI, and the notices with them ([#1356](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1356))

## 0.2.0-alpha.4 - 2026-12-18

The boot drawn as its stages, and the fixes merged since 0.2.0-alpha.3.1.
- **The boot screen (#1342):** the console - serial and screen - shows a boot as eight stages, each
  with its result, the coprocessor's stage made from each family's own bring-up steps; the stages are
  written to the XGS 3300's front panel too, and a model without a panel gets none. Every boot's lines
  are kept, and **XGS: Boot Records** lists them. Stages, Lines on failure or Every line is chosen there
  for good, or for one boot in the boot menu's entry **Boot screen**.
- **Both families, a panic:** an address given to `oxips0`, the coprocessor's inspector port, stopped
  the kernel on the ARMADA family and wrote into the driver's own memory on the OCTEON TX family; it
  no longer does. A restart that panicked is reported with its trap and its backtrace (#1341, #1334).
- **The OCTEON TX family (XGS 2100, 2300, 3100 and 3300):** a coprocessor taken as gone under the
  bring-up at boot - its readiness register lost its magic, reset or not - is taken up again there,
  instead of leaving the front ports down until `recover.sh` (#1340, #768, #1349), and that boot's
  driver line is not reported as a failure (#1347, #1346).
- **Updates and the kernel follower:** a rebuild that cannot get the kernel sources keeps a module
  already built for the running kernel and no longer sends the next boot to `kernel.old` (#1345, #1344).
- **The port check:** a console another caller holds is no longer read as a coprocessor that did not
  answer (#1339, #1337, #1349).

npuep and octep both changed, so on every model the update takes effect at the next boot.

Tried before this release, on 2026-12-18, each installed by XGS: Updates from the candidate branch:
- the XGS 136 (vendor version 21) and the second XGS 3300 (vendor version 22): each boot drawn as
  eight stages, 8 PASS (XGS 136 74.4 and 75.2 s; XGS 3300 4 min 8 s and 249.0 s, its coprocessor
  taken as gone under the bring-up and taken up again each time); the XGS 136 also with every line,
  twice; a copy whose credit line was changed showed every line and no stage;
- an address given to `oxips0` and taken away on both: both commands returned 0, no kernel stop;
- 30 minutes of connection soak through the XGS 3300: 19,881,255 connections, 599,584 made in
  hardware, no port frozen;
- the port check on a held console, and a driver rebuild with no kernel sources (XGS 136);
- `verify.sh`: XGS 136 15 passed, XGS 3300 10 passed, 0 failed.

Not tried before this release:
- the update from 0.2.0-alpha.3.1 itself through XGS: Updates: it is tried on both lab appliances once
  the release is published;
- the boot screen on the ARMADA family's other models, and on the screen (`ttyv0`) and the XGS 3300's
  front panel by looking at them;
- the owner's appliance of #1334.

### Fixes

- XGS: Updates: a release's changes are the bullets under its headings, each whole ([#1300](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1300))
- kernel-modules: a library goes on the commit of the release it was built from ([#1301](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1301))
- Regression tests for the fixes of the last six months, and their record ([#1316](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1316))
- Leave epair devices out of the management-port check ([#1322](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1322))
- install/verify.sh: on plain FreeBSD, OPNsense's boot hooks and /boot/modules are a note, not a failure of the chain ([#1328](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1328))
- install/verify.sh: on plain FreeBSD, what loads amdtemp at boot is looked for where FreeBSD loads it, not in OPNsense's configuration ([#1331](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1331))
- verify.sh: no MGMT wording where no host port is there to keep apart; subnets.py: more virtual interfaces ([#1329](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1329))
- verify.sh: the copy that ran named in its first section, and a driver built by hand said to be one ([#1330](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1330))
- portcheck: a console another caller had is not a coprocessor that did not answer ([#1339](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1339))
- bringup.sh: a coprocessor taken as gone under the bring-up at boot, reset or not, is taken up again there ([#1340](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1340))
- reporter: a coprocessor taken up again at boot is not a driver failure ([#1347](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1347))
- kernel-follow.sh: a rebuild that cannot be made keeps a module already built for /boot/kernel, and arms no fall-back ([#1345](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1345))
- oxips0: its init takes the softc the stack gives it, and an address no longer stops the kernel ([#1341](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1341))
- bringup.sh, portcheck: corrections from the review of #1340 and #1339 ([#1349](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1349))
- regression-share: test-portcheck names #1339, the fix, and the record leaves #1300 and #1301 to the release ([#1353](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1353))

### Improvements and additions

- docs: vendor versions 19 and 20 not supported yet, 21 and 22 best ([#1304](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1304))
- compat: 26.7.11 on both boards; the record tells a library module from a build ([#1305](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1305))
- upstream.yml: the read of a new release's kernel parses; every shell step checked ([#1306](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1306))
- docs: kernel modules come from the signed library first, built on the appliance otherwise ([#1309](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1309))
- docs: governance, and the assurance case ([#1311](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1311))
- AUTHORS: name the first outside contributor ([#1312](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1312))
- CONTRIBUTING: small tasks for a first contribution; the monthly page review labelled good first issue ([#1313](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1313))
- docs: every external interface on one page, written from the code (OSPS-SA-02.01) ([#1315](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1315))
- advisories: publish the same decisions as an OpenVEX document ([#1317](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1317))
- Dependency policy: thresholds, a review on every pull request, a release check ([#1318](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1318))
- docs: a policy for the project's secrets, held to the workflows ([#1319](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1319))
- Make a published build again and compare it byte for byte ([#1314](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1314))
- Releases carry a software bill of materials ([#1320](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1320))
- headers: SPDX and copyright in the eMMC patch, and checked in every source kind ([#1321](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1321))
- Installer: honour CC, CPPFLAGS, CFLAGS, LDFLAGS and DESTDIR ([#1326](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1326))
- checks: each language held to a published style guide by a free tool ([#1323](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1323))
- tests: make check runs the whole suite, and CI measures its Python coverage ([#1324](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1324))
- build(deps): bump the actions group across 1 directory with 2 updates ([#1325](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1325))
- The boot screen: a boot drawn as its stages on the console, and XGS: Boot Records ([#1342](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1342))

### Documentation

- docs: the coverage figure CI measured, and every top page in the index ([#1327](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1327))
- README: a Contributors section, each with their account's picture; AUTHORS: jay23606 ([#1332](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1332))
- docs: the three pages past their review date read against the tree ([#1338](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1338))
- docs: the fourteen pages due before 2027-01-01 read against the tree ([#1343](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1343))
- docs: the boot screen of 0.2.0-alpha.4 measured on both families ([#1351](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1351))

## 0.2.0-alpha.3.1 - 2026-12-07

A release for the fixes merged since 0.2.0-alpha.3, out ahead of the next gathered one.
- **Both families, a panic:** the drivers' lookups on pf's side could read and unlock a state pf was freeing.
  The XGS 136 panicked so twice under the connection soak on 2026-12-07 (`npuep_pf_state_read`). The lookups
  now walk pf's key row themselves and pass over a state pf is removing (#1289).
- **The ARMADA family (XGS 87, 107, 116, 126, 136 and 138):**
  - a closing connection's sequence numbers no longer reach a newer connection on the same port; under the
    soak, FIN_WAIT_1 on main had reached 1,121 (#1289);
  - the wait for the coprocessor's DEV_READY is thirty seconds by the clock, not about ten, which an owner's
    XGS 136r2 missed (#1290);
  - a connection taken out of hardware gets its last counters (#1291);
  - a front port that hears nothing addressed to it has its address named to the switch again, and a port
    already up at bring-up is seen to come up (#1292).
- **The OCTEON TX family (XGS 2100, 2300, 3100 and 3300):** an IPsec association offered to a port that owns neither end
  is no longer counted as refused (#1288).
- **Problem reports:** two more forms of MAC address are taken out (#1285), and a duplicate IPv6 address on
  the owner's own network is no longer filed as the driver's (#1294). Switch QoS logs why a run failed
  (#1287).

npuep and octep both changed, so on every model the update takes effect at the next boot.

Tried before this release, on 2026-12-07:
- the XGS 136 (vendor version 21), 60 minutes of connection soak with the npuep main holds (#1289 and the
  four npuep changes after it): 36,201,709 connections, 1,182,276 made in hardware, no port frozen, the
  connection table at most 2.9 % full, the coprocessor's memory 50 % free at the start and at the end, and
  no panic. #1289's own soak: FIN_WAIT_1 at most 45;
- on the same box, DEV_READY came 8.5 to 9.3 s after a reset, at a cold boot and at reloads (#1290), and a
  port made deaf by hand received again 1 s after its address was named (#1292);
- the second XGS 3300 (vendor version 22), 30-minute soaks with octep of #1289 (21,055,723 connections) and
  of #1293 (20,655,133 connections), no port frozen.

Not tried before this release:
- the update itself from 0.2.0-alpha.3 through XGS: Updates: it is tried on both lab appliances once the
  release is published;
- the owners' appliances of #1181 and #1238;
- no A/B run against 0.2.0-alpha.3.

### Fixes

- reporter: a MAC after a word and a colon, and one in dotted groups, taken out as the relay takes them ([#1285](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1285))
- Switch QoS: why a run failed goes to the system log, and a get-next answer counts when two agree ([#1287](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1287))
- octep: sa_refused counts only what an association's own port declined ([#1288](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1288))
- A pf state being freed is never read, and a closing connection's numbers never reach a newer one ([#1289](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1289))
- npuep: wait up to thirty seconds for the GIU's DEV_READY, by the clock, and take the bit the last look finds ([#1290](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1290))
- npuep: every take-out's reclaim waited for, and the slot's totals read from its answer ([#1291](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1291))
- npuep: a front port that hears nothing addressed to it has its address named again, and one up at bring-up is seen to come up ([#1292](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1292))
- Problem reporter: a duplicate IPv6 address on the owner's network is not the driver's ([#1294](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1294))

### Improvements and additions

- kernel-modules: the current series alone ([#1275](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1275))
- labels and thanks: off pull_request_target, which GitHub now blocks in a public repository ([#1280](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1280))
- install/verify.sh: the coprocessor family a machine does not have said for information, not counted as worth a look ([#1284](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1284))
- Self-check kit: a part whose block rules OPNsense wrote all commented out fails its dry run ([#1286](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1286))
- Drivers and the Flows page: the coprocessor's count named for what it counts ([#1293](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1293))

### Documentation

- docs: the boot fall-back and the signed module library of 0.2.0-alpha.3 ([#1277](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1277))
- docs: seven plugins released on 2026-12-02 ([#1278](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1278))
- CHANGELOG: 0.2.0-alpha.3's module library holds 26.7's kernels alone ([#1282](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1282))

## 0.2.0-alpha.3 - 2026-12-05

A release for one fault, out ahead of the next gathered one: after an OPNsense update that brings a new
kernel, an appliance that restarted on its own - a power cut, a sudden restart, an update that rebooted by
itself - came up on the new kernel with a driver module built for the old one, and so without its front ports
and its WAN, unreachable from them (#881). The fall-back to kernel.old was armed only at an orderly reboot. Now,
at boot, a module the new kernel refuses sends the next boot to kernel.old and restarts once; the ports come
back on kernel.old, the module is built again for the new kernel, and an orderly reboot takes the new kernel
with the driver loaded. A mark holds a second try off for an hour. When the new kernel's sources cannot be
fetched, the follower says why.

With it, a signed library of prebuilt modules: npuep, octep and fchemmc are built on GitHub for every OPNsense
kernel set of 26.7 ~~and the newest of 26.1~~ (corrected on 2026-12-07: the library's first run, on this
release, failed its 26.1 job - octep builds only against FreeBSD 15's pf, and 26.1 is FreeBSD 14 - and the
workflow builds the kernels of 26.7 alone since #1275; the first library holds those nine), from the driver
sources of the newest published release, each archive with GitHub's build provenance, and the list is signed
with the release key. An appliance takes the
module of its own kernel from it only when the signature, the archive's size and SHA-256, its members, the
digest of the driver sources installed on it and every stamp all check; anything else, it builds the module
itself as before. The Updates page says where the module came from. The site, the Updates page and the
installer leave the library's releases out. The contributors' guide gains the house style, and the package
description the official source and its notice.

Tried on the second XGS 3300 (vendor version 22, OPNsense 26.7.10, kernel p7, kernel.old p6), the change's
files over 0.2.0-alpha.2:
- a sudden restart with the module built for p6 and /boot/kernel on p7: the boot on p7 refused the module,
  sent the next boot to kernel.old and restarted once; the boot on p6 came up with octep and the same front
  ports up; the follower built the module for p7, and an orderly reboot came up on p7 with octep;
- a library signed by a test key, carried on the appliance: refused with the release keys alone and with a
  signature changed by one byte; with the test key trusted, of two entries for the kernel the one built from
  the installed sources was taken, and the Updates page shows it;
- a bring-up run by hand on a refused module restarts nothing.
On the XGS 136 (vendor version 21), the digest of the installed driver sources equals the release's, and it
took the prebuilt path too.

Not tried before this release:
- the library's workflow, its build provenance and its signing on GitHub: its first run starts when this
  release is published; until a library is signed and published, every appliance builds its module itself,
  as before;
- the fall-back after a sudden restart on the XGS 136;
- a system on eMMC (fchemmc's library path);
- no A/B run: the connection path did not change.

### Improvements and additions

- CONTRIBUTING: the house style; pkg-descr: the official source and its notice ([#1272](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1272))
- Fall back to kernel.old at boot; a signed module library for every kernel ([#1273](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1273))

## 0.2.0-alpha.2 - 2026-12-03

A gathered release of what was merged since 0.2.0-alpha.1.3, with the first part of a plan to keep updates of
OPNsense and FreeBSD from breaking the drivers and the plugins unnoticed. On the ARMADA family (XGS 87, 107,
116, 126, 136 and 138), a busy new connection is made in hardware between the sweeps, within a hundredth of a
second. On the OCTEON TX family, a short link loss on a port that carries connections in hardware is seen at
once. In both drivers, the connection entry's size has a budget the build holds.

Every model of the range is named by its family, with its page on the site. The installer names what the
installation before it left, and sets aside what it no longer ships. A front port is reported only when it is
silent from the boot on, once a boot. Problem reports take out an IPv6 address a colon follows, and the relay
that files them takes out an address an appliance's cleaner missed. Each plugin gains a self-check that
switches off only the part whose OPNsense assumption broke, and canary.py lets a lab appliance take each
OPNsense release before the owners do. What the IPS drops is cut by each rule's scope, read from Suricata's own
analysis. A new OPNsense release is followed with no hands. The README and NOTICE now carry the official source
and credit notice, as every plugin's repository does, and every source file's header carries the origin lines
under its author's line. npuep and octep both changed, so on every model the update says it takes effect at the
next boot, and the page offers the reboot.

Released beside it on 2026-12-02, each at v1.0.0, the first releases of seven plugins: os-sflow, os-whoisonline,
os-filetypes, os-hotspotpolicy, os-clientless, os-configaudit and os-pimd.

Tried on the lab's appliances before this release, the XGS 136 (vendor version 21) and the second XGS 3300
(vendor version 22), both on OPNsense 26.7.10:
- `install/verify.sh` ran on the XGS 136 only: 15 passed, 0 failed, 1 worth a look. It did not run on the
  XGS 3300;
- the rules' engine analysis of the 53,116 ET Open rules took 25.3 s and 1.71 GB on the XGS 3300, and 34.3 s
  and 1.70 GB on the XGS 136, with no dip in a line-rate stream while it ran;
- on both, the board read, the status row and the report block as before;
- an install over an older installation named its 15 and 54 leftover files and moved nothing; extras were set
  aside and named before the GUI steps; an older tree printed its note;
- the self-checks of 11 plugins, each broken and put back, switched their part off and on again, with the
  status warning and the problem report for a part in use, except for one break: a block rule that OPNsense
  writes commented out does not switch off the block part of os-quota, os-portguard or os-appcontrol yet;
- 11 behaviour tests of 9 plugins passed on both appliances; the twelfth, os-whoisonline's, needs ipfw loaded.

Not measured before this release:
- the drivers merged on 2026-12-01 (#1248, #1249 and #1250, which change the connection path) had no
  30-minute soak of their own; the lab's soaks that carried them also carried a change that is not in this
  release;
- no A/B run against 0.2.0-alpha.1.3 was made;
- a drop:packet rule of the IPS after the ten-minute settle;
- a port silent from the boot on (the report's own case), which the repository's tests cover;
- the DAD check on its second and third boots;
- the update through XGS: Updates before the release was published;
- any model other than these two.

Left for the next release: #679's closing check with its state in a side table (D2), which failed its soak on
the XGS 136 and whose soak on the XGS 3300 was void, and with it 2.10b (the application, pf's tag and the
verdict in each driver's record) and T10 (a revival writes the host's latest numbers for a pfsync peer);
2.10c (acceleration after eight packets) and q2 (a link-local tunnel end and gateway keep their zone), whose lab
points passed but which have no soak of their own; 3.11 (the Captive Portal's password of the day and a
voucher's data limit) and 948 (first boot layouts and Assign the ports again), not run; os-openwisp's first
release; and the releases of the other plugins, after the self-check fault above and os-frontpanel's log lines
are fixed.

### Improvements and additions

- Overview's IPsec count in its plural forms, and what Suricata does at its own limits ([#1235](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1235))
- recover.sh: the interfaces' reload under a limit of its own ([#1236](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1236))
- Switch tool: the pause off with a port's limit, every register compared, a class's count from its load ([#1241](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1241))
- Reporter: an orderly reboot told without the clock, and the boot's reset record kept ([#1242](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1242))
- A new OPNsense release followed with no hands: kernel diff, issue text, record from the appliance ([#1244](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1244))
- Bump ossf/scorecard-action from 2.5.0 to 2.6.0 ([#1247](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1247))
- npuep: a busy new connection made between sweeps, within a hundredth of a second ([#1248](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1248))
- octep: a short link loss on a port that carries connections in hardware is seen at once ([#1249](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1249))
- Drivers: the connection entry's size has a budget the build holds ([#1250](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1250))
- One source for the family and the models, and the eight new plugins on every list ([#1251](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1251))
- What each plugin relies on in OPNsense, read against every new release: contract.json, its scan and its check ([#1252](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1252))
- tools/behaviour: a runner for the plugins' behaviour tests, the box kept and put back ([#1253](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1253))
- A plugin's release pull request reports its own checks: the dispatched run's jobs as commit statuses ([#1254](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1254))
- A change to the connection path carries its soak record ([#1257](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1257))
- Every plugin's source headers checked, each release saved at Software Heritage, and where each script comes from in its usage ([#1258](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1258))
- The plugins' self-check kit, and the canary that takes each OPNsense release first ([#1259](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1259))
- What an install copied and what the one before it left, the hook levels as OPNsense calls them, a front port silent from the boot on, every file's SPDX line ([#1261](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1261))
- Every model of the range named, by its family, with its page on the site ([#1262](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1262))
- The site and the pages guide: the thirteen newer plugins, a page, a card and a forms row each, in every language ([#1263](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1263))
- The relay takes the addresses out of what it files, for an appliance whose cleaner missed one ([#1264](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1264))
- ja4_cut.py: cut what the IPS drops by each rule's scope, read from Suricata's engine analysis (Q3) ([#1265](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1265))
- Official source and credit: the README's notice, NOTICE, npuforge.org's notice page, and the origin lines in check-headers.py ([#1266](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1266))

### Documentation

- docs: #830 is a pull request, not an issue ([#1233](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1233))

## 0.2.0-alpha.1.3 - 2026-11-28

A small release of one fix, for a panic. On the ARMADA family (XGS 87, 107, 116, 126, 136 and 138) with IPsec
offload on, a reload of the driver - by hand with `reload.sh`, or by the coprocessor's recovery in place - could
take the module away while an outbound IPsec association still named its copy of the kernel's ESP transform. On
the lab XGS 136 a reload with `reload.sh` stopped the host with a general protection fault. The driver now stays
loaded once an outbound association has been given its transform, as the XGS 3300's has since
[#830](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/830); `reload.sh` and the recovery in place say a restart
is needed and change nothing, and the recovery restarts the appliance. Also in it, each of the three drivers says
at attach which project it comes from, its copyright and its licence. npuep and octep both changed, so on every
model the update says it takes effect at the next boot and the page offers the reboot.

Tried on the lab's appliances before this release: on the XGS 136, with a tunnel to the second XGS 3300 up,
`kldunload` and `reload.sh` refused and nothing changed, and `kldunload -f` detached the devices but left the
module loaded, with no panic in ten minutes
([measured](https://npuforge.org/docs/measurements/unload-refusal-136-2026-11-28/)); the new `reload.sh` refused
against 0.2.0-alpha.1.2's module too, the case of an update taken and not yet restarted. Then main was installed
on the XGS 136 and the second XGS 3300 by their own updater, both restarted, `install/verify.sh` found no failure
on either, and `contrib/npuep/test-unload-refusal.sh` passed every check on the XGS 136 with a tunnel the boot had
brought up. Not tried on an appliance: the fix under vendor versions 22 and 23 and on the other ARMADA models; the
recovery in place's refusal, which the repository's tests cover; fchemmc's line at attach, as no XGS 87 is in the
lab. A small release has no ready-made images: build one from this release on
[the build page](https://npuforge.org/build/).

### Fixes

- npuep (ARMADA family): the module refuses `kldunload` once an outbound IPsec association has been given its copy of the kernel's ESP transform - the kernel can copy an association, the pointer with it, without offering the copy to the driver, so it can go on naming that copy after the module is gone, and a reload from 0.1.0-alpha.15.2 to 0.2.0-alpha.1.1 stopped the lab XGS 136 with a general protection fault; `reload.sh` and the coprocessor's recovery in place ask first, change nothing and say a restart is needed, `dev.npuep.0.ipsec.interposed` reads 1 once it has, and `uninstall.sh` says npuep stays loaded until the next reboot ([issue 1230](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1230)) ([#1231](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1231))

### Improvements and additions

- npuep, octep, fchemmc: each says at attach which project it comes from, its copyright and its licence ([#1226](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1226))

### Documentation

- README: reusing this code - the notice the licence asks to keep ([#1225](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1225))

## 0.2.0-alpha.1.2 - 2026-11-25

A small release of three fixes for what appliances and an owner reported after 0.2.0-alpha.1.1. The XGS 87, 107
and 116 and their w models, whose front ports are all behind the switch, no longer report their port check every day
as a coprocessor that could not be read. A kernel panic whose dump the next boot saved is one problem report, not also
a restart without a shutdown. On the ARMADA family (XGS 87, 107, 116, 126, 136 and 138), a front port's carrier
coming up no longer reads as an address change. And the Never offloaded list's run each minute no longer fails while
a firmware action holds OPNsense's firmware lock. The ARMADA driver changed, so on those models the update says it
takes effect at the next boot and the page offers the reboot; octep did not change.

Tried on the lab's appliances before this release: on the XGS 136, the port driver's change, before and after; on
the second XGS 3300, a panic with its clock two hours ahead, filed once, then a restart without a shutdown, still
reported; on both, the firmware lock held by another process, and config.inc away. Then main was installed on both
by its installer, the 136 restarted with the driver it built, and `install/verify.sh` found no failure on either. Not
tried on an appliance: the port check of an XGS 87, 107 or 116, none of which is in the lab, which the repository's
tests cover; the port driver's change on the other ARMADA models; a real firmware update. The relay that files the
reports takes the new port check as no fault since 2026-11-25. A small release has no ready-made images: build one
from this release on [the build page](https://npuforge.org/build/).

### Fixes

- Problem reports: on the XGS 87, 107 and 116 and their w models, the port check is said once from each appliance, as a coprocessor that answered with only its link to the switch, and no longer every day as an unread coprocessor ([issue 880](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/880), [issue 1177](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1177)); a panic whose dump the next boot saved is told by the boot that saved it, even when the dump's time cannot be read, not by the crashed kernel's clock, so it is not filed a second time as a restart ([issue 1217](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1217), [issue 601](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/601)) ([#1221](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1221))
- npuep (ARMADA family): a front port's carrier coming up still names its address to the switch again, but no longer says "has another address", counts in `nwa.mac_retells` or starts the fast path's programming pass again; it is counted in `nwa.mac_carrier_retells` ([#1222](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1222))
- flow_exclude.php: the Never offloaded list's run each minute leaves without writing while OPNsense's firmware lock is held or config.inc is away, and the next minute's run writes the list, instead of a PHP fatal sent as a fault ([issue 1219](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1219)) ([#1223](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1223))

## 0.2.0-alpha.1.1 - 2026-11-23

A small release for the XGS 87. Its internal eMMC now works under FreeBSD 15, with a driver of the plugin's
own, fchemmc, and it can hold the system. An image built from this release carries fchemmc in its live system,
so that its installer sees the eMMC. On a model without that controller (1022:7906) fchemmc is neither built nor
loaded, and the npuep and octep drivers are those of 0.2.0-alpha.1.

Tried on a real XGS 87: fchemmc itself, at 50 MHz and 4 bits, after a cold boot and a warm reboot. Not tried yet
on one: installing onto the eMMC, booting from it, and a kernel update with the system on it. Installing onto the
eMMC replaces the vendor's system on it. A small release has no ready-made images: build one from this release
on [the build page](https://npuforge.org/build/), with the driver left on `latest`.

### Improvements and additions

- Early hooks: every decision on the console too; an owner's removal of NPUMGMT kept ([#1210](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1210))
- fchemmc: an eMMC driver of the plugin's own for the XGS 87 (1022:7906) ([#1211](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1211))
- First boot: the XGS 87's WAN on Port2 ([#1212](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1212))
- Support bundle faults from an XGS 87 ([#1213](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1213))
- The XGS 87's eMMC as the system disk ([#1214](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1214))

### Documentation

- Limitations: on the XGS 136, part of a far-side stream still crosses the host ([#1208](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1208))

## 0.2.0-alpha.1 - 2026-11-20

The first batch of the project's improvement plan, a stage: what the plan has finished so far, 30 of its 62
phases ([issue 1166](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1166) follows them, phase by phase).
Another batch follows in a later release, with the plan's phases still open. In this one: the recommended
settings in a new install, and Apply recommended for one installed before; PPPoE named; pfsync and a CARP change of
master with connections in hardware; speed and duplex chosen on both families' sockets; the Intrusion
Detection's inspection threads per port; phase 3's additions to XGS: Settings, a certificate import page and
TACACS+; the host's hardware watchdog armed at install; the switch's queues for the plugins. Beside it, the
plugins' releases of the same batch: os-netreport 1.0.8, os-blocklists 1.0.4, os-trafficpriority 1.0.1, and
the first releases of four new plugins - os-appcontrol, os-useridentity, os-quota and os-modsecurity 1.0.0 -
which XGS: Updates' Plugins tab, Problem Reports and About list from this release on. What each change ran on
before its merge is in its pull request. On 2026-11-20 verify.sh passed on the second XGS 3300 and on the XGS
136 with main at 743c45a9, this release's code but for two later changes: a workflow's message (#1203), and
the plugin lists of the four new plugins (#1206), whose list and check ran on the second XGS 3300 before the
release.

### Fixes

- Four faults the lab appliances' problem reports showed: the flows page's runs at once, the relay's reason, a port's lost link, a panic reported twice ([#1199](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1199))

### Improvements and additions

- npuep: the receive queue as the flow id (giu.rx_flowid, off by default) ([#1151](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1151))
- XGS: Overview says when no connection runs in hardware ([#1152](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1152))
- npuep: a native netmap adapter for each front port (hw.npuep.netmap, off by default) ([#1154](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1154))
- Inspect path: no automatic flow through a port in netmap mode, and Suricata's own bypass for the inspected part ([#1156](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1156))
- The first batch of the improvement plan: capture copies, the console by address, the fail-to-wire relay, the coprocessor gone at 50 s, link speed, and the switch chip by hand ([#1157](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1157))
- Phase 1 of the improvement plan: the recommended settings in a new install, Apply recommended for one installed before, and the new views ([#1158](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1158))
- Phase 2, first part: PPPoE named, pfsync told of hardware states, an XGS 3300 socket's speed and duplex, a lagg over front ports ([#1163](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1163))
- Phase 2, second part: a lost link's connections back to the host, a lagg's destination on the XGS 136, its UDP states kept ([#1164](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1164))
- The XGS 136's switch sockets: speed and duplex can be chosen, half duplex read and said ([#1165](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1165))
- pfsync to a peer: a TCP connection's numbers written for its copy, and a gigabyte of room at the make ([#1167](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1167))
- The XGS 3300 says half duplex of a negotiated link that runs half ([#1168](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1168))
- A CARP change of master, and the coprocessor's hardware following it when XGS: Settings asks ([#1169](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1169))
- XGS: Settings, "Inspection threads per port": netmap rings for the Intrusion Detection's ports, and each frame's receive queue as its flow id ([#1171](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1171))
- Phase 3, packages 3.2 to 3.9: a rule's tag kept out of hardware, router advertisements from listed senders, IPsec rekey margin and IPComp, a certificate import page, service aliases, a daily PPPoE reconnect, gateway alerts, read-only privileges ([#1174](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1174))
- Phase 3, package 3.10: TACACS+ as a server type of System: Access: Servers, through FreeBSD's own libtacplus ([#1175](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1175))
- OPNsense 26.7.9 on the XGS 136 and the second XGS 3300: badges, compat.json, the machine pages ([#1180](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1180))
- install.sh arms the host's hardware watchdog before the first reboot; os-watchdog's watchdogd taken over ([#1183](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1183))
- A connection a rule sends by a gateway (route-to, reply-to) keeps that gateway in hardware ([#1184](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1184))
- XGS: Updates: a Driver row for the kernel the next boot takes; the follower lets go of a fall-back it armed ([#1185](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1185))
- hwdrop.py: a connection dropped by a cut handed back to the host by address once the cut is over ([#1186](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1186))
- os-trafficpriority joins XGS: Updates, Problem Reports and About ([#1187](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1187))
- octep, npuep: a connection taken out of hardware gives pf its last counts, with the tail from the reclaim's answer (#1189) ([#1191](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1191))
- Advisories checked against the appliances: CVE-2026-98432 ([#1200](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1200))
- The switch's queues for the plugins, and port 0's pause off while there are minimums ([#1201](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1201))
- lists_cut.py: a list taken out of the watch and put back cuts what it names again ([#1202](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1202))
- plugin-release-pr.py: gh's own words in the run's log when it fails ([#1203](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1203))
- The plan's new plugins join XGS: Updates, Problem Reports and About: os-appcontrol, os-useridentity, os-quota and os-modsecurity ([#1206](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1206))

### Documentation

- Measurements: the check before 0.1.0-alpha.15.2, 2026-11-07 ([#1146](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1146))
- Pages guide: every XGS page photographed again, in English and Arabic ([#1149](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1149))
- Site: the pictures inside a page's folded sections are shown ([#1150](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1150))
- Docs: the measurements of 2026-11-10 and 2026-11-11, and the pages they correct ([#1155](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1155))

## 0.1.0-alpha.15.2 - 2026-11-08

The problem reporter and verify.sh. Two owners' XGS 126s reported "they agree" - their port table confirmed - from
every boot, forty times between them on [issue 812](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/812), which
was reopened as if a fix had failed; an agreement is now sent once from an appliance, and again only when what it
confirms changes. Every report's Coprocessor software row says how the driver read that software - one of the three
vendor versions it knows, or none: one of those owners' coprocessors runs vendor build 20.0.0.222, which the drivers
have no row for. And verify.sh fails when the coprocessor's fast path stops answering its heartbeat, or the driver
has taken the coprocessor as gone: on 2026-11-08 a lab XGS 3300's did both, and verify.sh still said nothing failed.
Before the release the three lab appliances took its candidate the way an owner takes it, from 0.1.0-alpha.15.1,
and their drivers carried two hours of traffic on all three without a failure; verify.sh's change, merged after
that, was run on each of the three.

### Improvements and additions

- Reporter: a port check that agrees is said once; how the driver reads the coprocessor's software ([#1143](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1143))
- verify.sh: a coprocessor taken as gone, or a fast path that stopped answering its heartbeat, fails ([#1144](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1144))
- Relay: a port check that agrees is noted once for each appliance and binding, and never reopens its issue ([#1142](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1142)) - the problem reports' relay, deployed apart; nothing on an appliance changes with it
- Site: the sitemaps list each page's photographs and screenshots; the home page, the news and the story pages dated by what they show ([#1140](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1140), [#1141](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1141)) - nothing on an appliance changes with it

### Documentation

- Measurements: the check before 0.1.0-alpha.15.1, 2026-11-07 ([#1138](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1138))
- Measurements: the plugins' first signed releases, and photographs with their lines whole ([#1139](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1139))

## 0.1.0-alpha.15.1 - 2026-11-07

What remained after 0.1.0-alpha.15: three findings of [the userland review](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1072) and [issue 890](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/890)'s; ten of the review made in the release check before 0.1.0-alpha.15; and
eighteen found in this release's own check. Each fix was tested before its merge - by the repository's tests, and
on the appliance it concerns where one can show it (the first XGS 3300, or the XGS 136 for the ARMADA driver's
scripts); each pull request's Tested section says which. The release itself was taken by the three lab appliances
the way an owner takes it - an XGS 136 and two XGS 3300s, from 0.1.0-alpha.15 - and its drivers carried two hours
of traffic on all three without a failure.

After updating, reload XGS: Updates before you press Reboot now: a page left open since before the update does
not know to wait while a plugin is still being installed.

**A security update for an appliance on 0.1.0-alpha.14 or earlier.** Its updater predates signed releases and checks
no signature, so it takes this release the old way, once; the updater this release installs takes only signed
releases from then on. Update such an appliance now ([the notice](https://npuforge.org/news/update-once-signed-releases/)).

### Fixes

- Problem reports: a panic at shutdown read from the kernel's own records ([#1130](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1130))

### Improvements and additions

- release.yml: a signing that was not started fails the run, and can be started again by hand ([#1125](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1125)) - the repository's release workflow; nothing on an appliance changes with it
- ARMADA: npuep taken up again only from a module built for the running kernel ([#1126](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1126))
- XGS: Updates: the plugin taken along named at the finish, Reboot now held while one installs ([#1127](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1127))
- Plugins tab: an update refused after its download stopped at Download, not Check for updates ([#1128](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1128))
- Thermal sensors: set again when anything but its own page took the setting out ([#1129](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1129))
- Updates: releases compared by number, the newest's signature by its tag, the keys before update.py, an archive installed by hand recorded ([#1131](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1131))
- octep: a dp.if_add refused for its tag clears the unit and the label staged for it ([#1132](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1132))
- The security notice: the site's bar in eight languages, a news post and README, for an appliance on 0.1.0-alpha.14 or earlier, and OPNsense for PHP2Shell ([#1133](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1133)) - nothing on an appliance changes with it
- Updates: the reboot held only as long as an update waits for one plugin, and while a plugin installs when the status cannot be read; the bar says it checks; a manifest too deep to parse refused; why a read failed said; the temporary key sets uninstalled ([#1134](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1134))
- Problem reports: a panic at shutdown read from this boot's own lines; thermal sensors: an unreadable backup, or the owner's own restore, leaves the setting alone; ARMADA: reload.sh and recover.sh refuse what would leave nothing to recover with ([#1135](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1135))
- Updates: no reboot while an update itself runs; thermal sensors: a whole configuration restored with its history kept is the owner's restore; plugins: a failed answer of npuforge.org's copy no longer stops the other updates ([#1136](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1136))

## 0.1.0-alpha.15 - 2026-11-07

### Fixes

- feeder.py, fastpath.py, console_log.py, recover.sh: crash records marked only once kept, an error in a handler not the end, the ARMADA's stop seen at once, a boot told by a token, and a lock probe no failed recovery ([#1095](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1095))

### Improvements and additions

- octep, npuep: VLAN_MTU on every front port - a vlan takes its port's whole MTU ([#1054](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1054))
- reporter.py: an address that ends a sentence, a disk's serial and other programs' names kept out of reports ([#1055](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1055))
- update.py, install.sh: an update that stopped is said to have stopped, and a driver that did not build fails the update ([#1056](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1056))
- checks: every shell script parsed, each failure counted; the C step that parsed nothing removed ([#1057](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1057))
- mcp2210.py, 06-npuctl, recover.sh: the release written on every way out of a pulse, the bridge found by its USB ids, boards 200 and 224 refused for every caller ([#1058](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1058))
- assign.php, xgs.inc: a front port in service through a VLAN, a LAGG or a PPP link counts as set up; every driver device volatile, so a boot without the coprocessor rewrites no assignment ([#1059](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1059))
- workflows: each finds only its own issue; upstream reads opnsense/core's tags; docs labelled; a release closes "A release is due"; every issue told ([#1060](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1060))
- the drivers found by their module's name, unloaded by the file they came from: a driver running from its .prev file is seen ([#1061](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1061))
- scripts: command output decoded with errors='replace' everywhere, so one byte that is not UTF-8 stops no script ([#1062](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1062))
- reporter.py: the machine's names withheld whole, not inside other words; a missing driver's evidence from this boot alone ([#1063](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1063))
- verify.sh: octep.ko built for the kernel the next boot will use is said to be, not a failure of the chain ([#1064](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1064))
- flow_exclude.php: a Never offloaded list longer than the driver's 64 keeps everything with the host, where it was refused and nothing was kept ([#1065](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1065))
- bringup.sh: the RPC write gate shut on every way out, a failure or a stop part-way included ([#1066](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1066))
- 30-xgs-assign, countdown.py, assign.php: a countdown that failed is asked again, a failed assignment is marked, a configured bridge0 is seen, nothing written unbacked ([#1067](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1067))
- coprocessor.py: a look that cannot read the coprocessor keeps the reading before it, for the next look and a report's vendor build ([#1068](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1068))
- lists_cut.py, ja4_cut.py: a run whose pf states could not be read keeps its new entries and its place for the next run ([#1069](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1069))
- fastpath.py: a restart asked for in this boot is not asked for again by the next minute's check ([#1070](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1070))
- feeder.py: no SysRq keys into a reset under way; only no prompt is a silent console; a silence weighed again when a look finds no prompt ([#1071](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1071))
- recover.sh, switch-jumbo.sh: the switch ports set to 10,240 again after a recovery in place; the console's lock not held through a second link wait, nor taken against the watch ([#1073](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1073))
- plugin-release-pr.py: an open release pull request whose branch carries a person's commits is left to that person; the branch replaced only where it was read ([#1074](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1074))
- reporter.py: a module waiting for its reboot is no module-mismatch; failing configd actions told apart by their program; the shutdown before a boot not taken for its end ([#1075](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1075))
- transceivers.py: a cage the reply did not reach keeps its last read and the driver its medium; portstats.py, coprocessor.py, temperatures.sh: the ports named by models.py, so an XGS 2100 or 2300 is not shown as a 3300 ([#1076](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1076))
- kernel-follow.sh, stop/20-octep: the kernel.old fall-back armed at the reboot while another run holds the follower's lock, and said only when it was ([#1077](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1077))
- npu-platform.sh: the platform database read through npu-run.sh, under the console's lock and with its logger standing aside ([#1078](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1078))
- bringup.sh, 07-npuep: the inspector's marker made to agree with the configuration at boot, so a factory reset or a restore does not leave the inspector's function and ring 0 taken ([#1080](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1080))
- reporter.py, relay: a report the relay refuses spends nothing and waits for the owner's Send; a condition that holds is one occurrence until it clears; the relay files for all ten parts ([#1082](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1082))
- feeder.py, fastpath.py: a passing reading no longer settles a silence, the stop's report is sent behind the recovery, and a recovery past its cap is ended whole ([#1083](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1083))
- release.yml, changelog.py, thanks, answered: the tag on the release's own commit and the site built after it; corrected lines listed; thanks per person; no runner held by a wait in a crowd ([#1084](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1084))
- upgrade/20-octep, kernel-follow.sh, bringup.sh, npu-run.sh: the upgrade's rebuild bounded and its warning true, an earlier load's handshake said at once, and the console's logger never left paused ([#1085](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1085))
- anomaly.py, ipsec.py, temperatures.sh, ja4_cut.py, offload.sh: one window at a time, the associations in UDP shown, a boot token the clock does not move, each cut state's own ends, and one rpc command at a time ([#1086](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1086))
- bridge-pathcost.sh, mgmt-link.sh, npuhs.py: an owner's path cost kept, 2.5G ports read, old STP's sixteen bits asked for, the console waited for, and the endpoint found by its id ([#1087](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1087))
- stop hooks, switch-jumbo.sh, tunables-kenv.sh, reset_reason.py, npu-clock.sh, apply.php, subnets.py, 74-xgs-defaults: the watches stopped after the rebuild, failures said, and the settings /conf takes with it set again ([#1089](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1089))
- feeder.py, npu-sysrq.sh, reload.sh, recover.sh, install.sh: a declined SysRq said with its reason, the console's logger let back in after one, and the endpoint taken by its id ([#1091](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1091))
- bringup.sh: a port left without its address named, with the reason, and an answer of zeros not taken for one ([#1093](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1093))
- 07-npuep, recover.sh, reload.sh: the ARMADA's offload gate after a reset of its coprocessor - waited for as long as the driver waits, its old word not shown as this one's - and reload.sh loading a module that is there ([#1094](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1094))
- reporter.py, portcheck.py, octep.c: the Kernel row the running kernel's, a short line of the coprocessor's ports said, and the temperature sensors described for every model ([#1096](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1096))
- device_facts.py, devices-table.py: the XGS 2100's and 2300's F1 and F2 on the switch on the site's pages, and the table stopped where the facts and models.py disagree ([#1097](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1097))
- coprocessor.py, plugins.py, npu-run.sh: the long reads started in the background and answered at once, the console held in short sessions, and one plugins check at a time ([#1088](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1088))
- update.py, install.sh, kernel-follow.sh, updates.volt: the update's progress read from its own run only, and no number where it cannot be told ([#1081](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1081))
- SettingsController.php, status.volt: the settings API holds to xgs.general, and the Overview draws its cards when the settings cannot be read ([#1079](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1079))
- ReportsController, PoeController: a user with user-config-readonly refused before config.xml is saved ([#1092](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1092))
- apply.php, status.volt, ports.volt, reports.volt, updates.volt, reporter.py: the flow maker's hand-set tunables removed, a refused action said, only an https issue address a link, the panel's tooltips named, and the API's text escaped once ([#1099](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1099))
- recover.sh, kernel-follow.sh, reporter.py, early/05-xgs-report: reload's answer read, a refused detach asked again, a stamp never naming the wrong module, and a boot that crashed early reported ([#1100](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1100))
- kernel-follow.sh: the fall-back to kernel.old never across a FreeBSD major release ([#1103](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1103))
- update.py, install.sh: the update's lock on descriptor 9, closed for every daemon the installer starts ([#1102](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1102))
- update.py, install.sh, uninstall.sh, verify.sh, kernel-follow.sh: an ARMADA appliance's stray octep.ko taken off, an uninstall that leaves nothing armed, verify.sh naming what is installed, a download tried again, and the releases read past the twenty newest ([#1104](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1104))
- octep, npuep, hwdrop.py, flows.py, flows.volt: a verdict or a hand-back names its connection by index and revision, an index given to another connection since is refused, and Return to host is drawn ([#1090](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1090))
- 31-xgs-mgmt-link, mgmt-link.sh, install.sh: the ARMADA's management link assigned at the first boot that has it, before OPNsense configures its interfaces ([#1106](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1106))
- octep, npuep, hwdrop.py, flows.py, flows.volt: #1090 put back, which the merge of #1106 had taken out ([#1108](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1108))
- octep, bringup.sh, ports.py, portmap.py, portstats.py: every front port named by its place, so one that does not come up renames no other ([#1109](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1109))
- octep, npuep, hwdrop.py: the flow table read past its first page, so a cut reaches every connection ([#1110](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1110))
- plugins.py: the project's update waits for a plugin 15 minutes at most, and never stops one ([#1113](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1113))
- update.py: a release is installed only as signed with the project's release key ([#1115](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1115))
- release.yml: a release is signed by the project's private signing repository, started as soon as the release is made ([#1117](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1117))
- release.yml: a release made a draft, signed and then published by the signing repository; released.yml does what follows it ([#1118](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1118))
- plugins.py: a plugin that is not here is installed only as signed ([#1121](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1121))

### Documentation

- docs: the measurements of 2026-11-06 - two plugin releases checked, and the userland review's fixes as they were run ([#1101](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1101))
- docs: the userland review's page with the day's last three pull requests - an update's lock no daemon keeps, no fall-back across a major release, a download tried again ([#1105](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1105))
- docs: the userland review's page with a connection named by its revision and the management link assigned at boot ([#1107](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1107))
- docs: the userland review's page with every front port named by its place and a cut that reaches past the flow table's first page ([#1111](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1111))
- docs: the userland review's page says the update that brings #1102 in still leaves the lock held once ([#1112](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1112))
- docs: the userland review's page with an update that waits for a plugin 15 minutes, not for ever ([#1114](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1114))
- docs: signed releases, run on the first XGS 3300 ([#1116](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1116))
- docs: the plugins' signed releases, run on the first XGS 3300 ([#1119](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1119))
- docs: opnsense-arabic and opnsense-rtl signed too; how a plugin's release is signed ([#1120](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1120))
- docs: the userland review's count, 137 of 141 by 2026-11-07 ([#1123](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1123))

## 0.1.0-alpha.14 - 2026-11-06

### Fixes

- octep: a port is handed frames only once ether_ifattach() has run ([#1027](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1027))
- octep: BAR2 is read and written only while BAR0's readiness register holds its magic ([#1030](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1030))
- reporter.py: #818's first install is not a driver that failed ([#1039](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1039))
- 06-npuctl: the XGS 116 r1 (AMDA0208-0001) gets the coprocessor's reset pulse at boot ([#1040](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1040))
- 06-npuctl: the reset pulse for the ARMADA models not run here, narrowed by #1049 to boards 201 and 208 - thanks to @Joka07 ([#1048](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1048))
- 06-npuctl: reset pulse only on boards whose values have run at boot - 201 and 208 ([#1049](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1049))
- mcp2210.py: the pins read with 0x31 - 0x32 set all nine to outputs at every pulse ([#1051](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1051))

### Improvements and additions

- octep, reset_reason.py: the comments #768's measurements proved wrong, corrected ([#1032](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1032))
- Contribution templates, and Arabic that may follow a contributor's change ([#1042](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1042))
- Forms: every form of the project's repositories, on the site and in the README ([#1044](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1044))
- Compatibility page: an owner's board and version kept as the form asks for them ([#1043](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1043))

### Documentation

- docs: a panic's record on XGS 3300 and XGS 136 - the VGA console keeps the debugger's script past the watchdog; 988 and 1005 corrected ([#1038](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1038))
- docs: the release check's F15, #1004's race, and alpha.13 as an update brings it ([#1028](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1028))
- docs: the coprocessor console's login covered in nine photographs, and left out of the text ([#1029](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1029))
- docs: a coprocessor's reset and BAR2, and the guard that kept the host up in every run since - it narrows the race to about a microsecond, it does not close it ([#1031](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1031))
- docs: #768's guard on the second XGS 3300, and U4's recovery the whole way ([#1033](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1033))
- docs: #768's stage 1e - BAR2 read about eighty thousand times a second through the reset ([#1034](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1034))
- docs: the XGS 136 under #1005's load thirty times, every coprocessor access timed - 30 of 30 lived ([#1035](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1035))
- docs: #988's case six times on the XGS 136 - taken up in place, the clock set back from 2097, 6 of 6 lived ([#1036](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1036))

### Thanks

To @Joka07, for the first outside contribution: his report of an XGS 116 r1 that booted without its front ports (#1037), his fix with its test (#1040), and his run of it on the appliance, which proved board 208's reset values at boot. His report also found that the early hook had left every ARMADA model but the XGS 136 without its reset pulse since v0.1.0-alpha.5 (#1047): the XGS 116, 116w and 126 get it with this release, and the XGS 87, 107 and 138 wait for a run on their own board (#1050).

## 0.1.0-alpha.13 - 2026-11-04

### Fixes

- feeder.py sees a hanging coprocessor coming and slows its panics down; octep lets go first ([#989](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/989))
- fastpath.py keeps what recover.sh said when it runs out of time ([#991](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/991))
- npuep: its interfaces out of every route lookup before the first is detached ([#996](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/996))
- npuep: the route copy's delay read in vnet0, so that a detach through devctl does not fault ([#1007](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1007))
- feeder.py: a look's seconds lent to the link's watch, and no SysRq after its own quiesce ([#1008](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1008))
- mgmt-link.sh: the coprocessor told its address through npu-run.sh under the console's lock, and again while it does not answer ([#1017](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1017))
- reporter.py: a failed update reported once per attempt, with its reason ([#1020](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1020))
- feeder.py: the looks in a thread of their own, the console asked first at 10 s, a stopped userland only said ([#1021](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1021))
- switch-jumbo.sh waits for the link while the address is given at boot; the address waits 30 s for the console ([#1024](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1024))

### Improvements and additions

- feeder.py watches a coprocessor long up from its first answer, not after two minutes ([#993](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/993))
- npuep: its sysctls go first in detach, before the locks their handlers take ([#995](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/995))
- octep: a deaf ring's MSI-X pending bit read while masked - none held ([#998](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/998))
- octep and docs: a pending bit down while masked does not say a deaf ring's message was never made ([#1009](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1009))
- npuep: a full fence between the doorbell handler's count and the detach's withdrawal of its softc ([#1015](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1015))
- octep: a gone coprocessor asked before its buffers go, its ports out of every route lookup before detach ([#1016](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1016))

### Documentation

- docs: spanning tree across the front ports, measured ([#992](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/992))
- docs: the TCP window checked on the XGS 136, and an octep recovery under IPv6 connects ([#997](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/997))
- docs: the review before the next release, measured on the three lab appliances (2026-11-03) ([#1011](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1011))
- docs: the release check's F3b again - a stop inside a slow look froze the host 2 of 2 ([#1013](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1013))
- docs: the release check's F12 - #1002's case, main froze 1 of 1, the fix prepared lived 2 of 2 ([#1014](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1014))
- docs: the release check after its fixes - 1015, 1016 and 1017 on the appliances, photos 81-95 ([#1019](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1019))
- docs: the release check's runs of the watch over the coprocessor (#1021), photos 97-116 ([#1023](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1023))

## 0.1.0-alpha.12 - 2026-11-02

### Fixes

- Firewall hook: on OPNsense 26.7 - the version the images install - the boot no longer stops at a single-user prompt once the coprocessor's management link is assigned. The coprocessor log's redirect goes through whichever method this OPNsense has, and a rule the hook cannot add no longer ends the firewall's reload ([#981](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/981), issue #969)
- Problem reporter: two reports written by hand with one title are two reports, and none is filed under another owner's issue ([#982](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/982), issue #975)

### Improvements and additions

- The coprocessor's switch tool is checked to be what its source builds ([#968](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/968))
- Answered or unanswered on issues, an automated note after thirty minutes ([#974](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/974))
- The automated note after thirty minutes, however old the wait ([#977](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/977))

### Documentation

- docs: the XGS 136's USB adapter - one retailer's listing taken down ([#978](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/978))
- CONTRIBUTING: a change comes with the test that shows it works ([#979](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/979))
- README: the OpenSSF Best Practices badge, passing ([#980](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/980))

## 0.1.0-alpha.11 - 2026-11-01

A main release, urgent for every appliance: both drivers now give back memory the coprocessor was handed
only once it is known to have stopped with it ([issue 962](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/962)). octep stops each ring and waits
for it to go idle, keeps the output rings while the coprocessor that latched their addresses still runs, and
frees its management and command buffers once the far side has answered; npuep turns bus mastering off before
any of it goes back, where it did so last. octep's stop and detach refuse while a ring is still being serviced
instead of freeing under it, and no text the drivers build can run past its buffer any more. `install/verify.sh`
blames the front ports only when they are what failed, and the first boot after a factory reset gives MGMT back
([issue 957](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/957)). The recovery of the coprocessor refuses to reset one the driver still reads
([issue 964](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/964)). Measured on the old XGS 3300 (vendor version 23) and the XGS 136 (vendor version
21), OPNsense 26.7.8_1 ([the teardown](https://npuforge.org/docs/measurements/dma-teardown-2026-11-01/)); not
yet run on an XGS 2100, 2300, 3100, 87, 107 or 126. The rest - code scanning of the drivers' C, a security page,
labels, a reminder and a thank-you on the issues - is about the repository and changes nothing on an appliance.

### Fixes

- verify.sh blames front ports only when their chain failed, and MGMT comes back after a factory reset (#957) ([#959](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/959))
- Drivers: a text cut short can no longer carry its offset past the buffer ([#960](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/960))
- octep: stop and detach refuse while a ring is still being serviced, instead of freeing under it ([#961](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/961))
- octep: a ring's memory goes back only once the coprocessor is known to have stopped with it (#962) ([#963](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/963))
- npuep: bus mastering goes off before the coprocessor's memory goes back, not after (#962) ([#965](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/965))
- recover.sh: refuse to reset a coprocessor the driver still reads (#964) ([#966](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/966))

### Improvements and additions

- Code scanning reads the drivers' C as well ([#951](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/951))
- A monthly look at the links that leave the repository ([#950](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/950))
- Security: how to check a download, and the OpenSSF Scorecard ([#949](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/949))
- A thank-you, once, to each person whose first contribution lands ([#953](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/953))
- A release tells each issue it fixes that the fix is out ([#954](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/954))
- Labels by themselves, and one reminder that never closes ([#955](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/955))
- A plugin's release pull request opens by itself once what it installs has changed ([#956](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/956))

## 0.1.0-alpha.10.6 - 2026-11-01

A small release, for the XGS 107w of [issue 890](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/890) and
every XGS 87 and 107: npuep now sets up as many queues as the host has CPUs, at most four, as the vendor's own
host driver does - two on these models, whose host has two cores, where it set up four. With four, the 107w's
coprocessor wrote about one received frame in twenty empty and its downloads crawled. Forcing the same mismatch
on the XGS 136 made the same picture there - 20.8 % of the frames empty, 50 MiB in 50 s - and its own count took
it away again: 0 empty, 1 s ([measured](https://npuforge.org/docs/measurements/npuep-queues-2026-11-01/)). The
XGS 136 and the other larger models keep their four. Not yet run on a 107.

### Fixes

- npuep: as many queues as there are CPUs, at most four - the XGS 107w's empty frames (#890) ([#946](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/946))

## 0.1.0-alpha.10.5 - 2026-11-01

A small release, for the XGS 107w of [issue 890](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/890),
whose downloads lose frames with a header of zeros: each receive buffer now carries a marker from when it
is given to the coprocessor, so a frame whose descriptor comes before its data is waited for a pass
instead of being taken as it is, and a header of zeros in a marked buffer is counted as zeros the
coprocessor wrote - `giu.rx_marker_late` and `giu.rx_zero_written` among the driver's counters in the
support bundle say which of the two the 107w meets. Tested on the XGS 136 (vendor version 21), built on
it and loaded in place: 219,858 frames, the marker never under a filled descriptor, and 105 frames held a
pass by its test and taken whole ([measured](https://npuforge.org/docs/measurements/npuep-marker-2026-11-01/)).
With it, MGMT kept apart from the coprocessor's ports, and the guides and pages since 0.1.0-alpha.10.4.

### Improvements and additions

- MGMT kept apart from the coprocessor's ports: a red warning on XGS: Ports, verify.sh and the guides ([#926](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/926))
- npuep: a marker in each receive buffer - a frame that has not landed waits a pass (#890) ([#943](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/943))

### Documentation

- Numbers and versions brought up to date (2026-10-31) ([#927](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/927))
- Guide: several ports in one network are one bridge with one address ([#928](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/928))
- The image builder's page on npuforge.org ([#930](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/930))
- Build page: reads through the site, a moving bar, a clock that stops; guide's section 1 is the page ([#931](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/931))
- XGS 3300 page: whose each memory module is ([#932](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/932))
- XGS 3300 page: the host's two modules are full-size DIMMs ([#934](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/934))
- Guide: the console speed is the appliance's own, as its BIOS sets it ([#935](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/935))
- Build page: builds without leaving the site, three a day for each visitor, with a cancel button ([#937](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/937))
- Guide: the FAQ, installing and updating say only what is true now ([#938](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/938))
- Guide: the build page's pictures as it is now, from a build started on the live page ([#940](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/940))
- Docs: relaxed ordering is one way an index comes early, not the only one ([#942](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/942))

## 0.1.0-alpha.10.4 - 2026-10-31

A small release of the faults found the evening 0.1.0-alpha.10.3 came out, on the first XGS 3300 and
by an XGS 3100's owner ([issue 911](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/911)): verify.sh
no longer says amdtemp will be gone after a reboot when OPNsense's own Thermal Sensors setting loads it;
a plugin's update check that fails is shown as the check's answer and no longer stands as the plugin's
last update, and one whose connection failed fast is asked again three seconds later; XGS: Updates shows
a message's < and > as they are; and the cages are read again within a minute of a link changing, so a
far end that restarted no longer leaves "no light" on XGS: Transceivers for five minutes. All of it
tested on the first XGS 3300 (vendor version 23), deployed by the installer; with it, 0.1.0-alpha.10.3's
changes in the guides, the support bundle's list and DESIGN.md.

### Improvements and additions

- docs: what 0.1.0-alpha.10.3 changed, where a reader looks for it ([#922](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/922))
- verify.sh's amdtemp, a failed plugin check, the updates page's escaping, the cages read on a link change ([#923](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/923))
- A plugin's update check asked again when its connection failed fast ([#924](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/924))

## 0.1.0-alpha.10.3 - 2026-10-31

A small release, for two owners. For the XGS 3100 of [issue 911](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/911):
the front ports of both families say their link state is real, so a bridge over them goes down with no
cable and up with one, and a devd rule has OPNsense apply a bridge again when its link comes up, as it
does an Ethernet port - plugging a LAN port applies LAN again (both measured on the first XGS 3300,
vendor version 23; the link state on the XGS 136, vendor version 21, too); and two interfaces in one
subnet, of which the one applied last loses the subnet's route, cable in or not, are named by verify.sh,
on XGS: Ports and in the support bundle (the behaviour measured on both XGS 3300s, the warning tested on
the first). For the XGS 107w of [issue 890](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/890):
npuep holds back a zero header's buffer for a pass and looks at it again, compares every descriptor's
own buffer address with its cookie's buffer, and keeps more of a refused buffer's shape (tested on the
XGS 136, where none of it triggers). Not run on an XGS 3100, 107 or 107w: there is none here.

### Improvements and additions

- Front ports say their link state is real ([#917](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/917))
- A bridge's link acted on as an Ethernet port's ([#918](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/918))
- Interfaces sharing a subnet: verify.sh, XGS: Ports and the support bundle say so ([#919](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/919))
- npuep: a third look at the XGS 107w's zero headers (#890) ([#920](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/920))

## 0.1.0-alpha.10.2 - 2026-10-31

A small release, for the XGS 107w of [issue 890](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/890),
whose driver refuses or drops one received frame in five: npuep looks again, for up to 10 us, at a
receive slot that cannot be a frame before refusing it, counts what the second look found, and keeps
the last slot still wrong - its descriptor and its buffer's shape, without an address - in
`dev.npuep.0.giu.rx_refused_last`. On an XGS 107 that tells frames that land late from slots written
in another form. Measured on the XGS 136 (vendor version 21): no second look in 584,006 frames over
its LAN and WAN; not run on an XGS 107 - there is none here. With it: what the coprocessor's console
prints is kept, its kernel's state is asked for the moment its fast path stops, and the recovery waits
for its new boot (measured on the first XGS 3300, vendor version 23); and verify.sh is installed on the
XGS 2100, 2300, 3100 and 3300 too (run by the installer on the first XGS 3300, and from the source copy
by an XGS 3100's owner).

### Improvements and additions

- Coprocessor stops: what its console prints kept, its kernel's state at the stop, a recovery that waits for this boot (#819) ([#909](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/909))
- verify.sh installed on both families ([#914](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/914))
- npuep: a second look at a slot that cannot be a frame ([#915](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/915))

### Documentation

- docs: the fans follow the CPU's temperature; the 1506 struck where it still stood ([#907](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/907))
- Improve documentation wording ([#910](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/910))

## 0.1.0-alpha.10.1 - 2026-10-30

A small release: the fall-back to kernel.old now holds until the module matches the new kernel. The
follower sends the next boot to kernel.old before it starts the rebuild, and again at every boot
until the module is built - not only once a step has failed, and for one boot. On an XGS 107w
([issue 890](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/890)) a reboot while the kernel's
sources were still downloading had come up on the new kernel with the old module, and no ports.
Measured on the first XGS 3300 (vendor version 23): cut off twice, it came up on kernel.old with its
front ports both times, and on the new kernel once the module was built; not yet run on the XGS 136
or the second XGS 3300. Kernel Follower 1.0.2, released the same day, does the same for the modules
registered with it.

### Improvements and additions

- kernel-follow.sh: the fall-back to kernel.old held until the module matches ([#904](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/904))

## 0.1.0-alpha.10 - 2026-10-30

A gathered release, with no driver change. XGS: Coprocessor Log keeps the coprocessor's own log on
the host, where its resets do not erase it. XGS: Overview's Coprocessor tab shows the fast path's
build, which reports carry too, and whether U-Boot and the system copies come from one SDK. XGS:
Ports sets each PoE port's limit, 15.4 W or 30 W, kept and set again at every boot. Every page of
the XGS section has its icon in the menu, and a finished plugin update's bar leaves XGS: Updates
after ten seconds. install/verify.sh counts the front ports the model has and checks npuep only
where it is: on an XGS 3300 it read six failures that were not there. An update and an image no
longer carry README.md: nothing on an appliance reads it. Measured on 2026-10-30: the update to
OPNsense 26.7.8 on all three appliances, each driver rebuilt for the new kernel before the update's
own reboot.

### Improvements and additions

- XGS: Updates: a finished plugin update's bar goes after ten seconds ([#874](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/874))
- The coprocessor's own log kept on the host: XGS: Coprocessor Log ([#876](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/876))
- XGS: Overview: the fast path's build, in the Coprocessor tab and in reports ([#877](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/877))
- XGS: Overview: whether U-Boot and the system copies come from one SDK ([#879](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/879))
- XGS: Ports: a PoE port's limit, 15.4 W or 30 W ([#889](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/889))
- verify.sh: count the front ports the model has, and check npuep only where it is ([#892](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/892))
- Menu: an icon for each page of the XGS section ([#895](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/895))
- An update and an image no longer carry README.md or contrib/mvsw/README.md: nothing on an appliance reads them ([#897](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/897))

### Documentation

- docs: Dragonfly's settings were the vendor's when the tunnel was lost ([#878](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/878))
- docs: four "not yet"s that were done, struck and corrected ([#883](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/883))
- docs: traffic through the module's ports was measured from 2026-10-17 ([#884](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/884))
- measurements: HTTP through the XGS 136 the datasheet's way ([#886](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/886))
- measurements: PoE with a device on each port of the XGS 136 ([#887](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/887))
- parity: the PoE row opens with what is now true ([#888](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/888))
- README: three of the XGS 136's badges brought up to date ([#891](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/891))
- docs: OPNsense 26.7.8 on all three appliances, the kernel followed on both families - badges, compat.json and the machine pages ([#898](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/898))
- README: the project's YouTube channel, which the site's footer carries too ([#899](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/899))

## 0.1.0-alpha.9 - 2026-10-28

A gathered release. XGS: Overview gains an Appliance health card and rows - on XGS 3300 its board's
temperatures, both fans, both power supplies, reset button and CPLD; on XGS 126 and 136 its
coprocessor, fan and reset flag - and the appliance's serial number; its Coprocessor tab gains
U-Boot's and the boot image's build dates. On XGS 3300 the switch, the SFP+ cages' PHY and an
expansion module's PHY are read on the coprocessor every four minutes, beside its memory module
where that has a sensor, and reach OPNsense's temperature widget. XGS 126 and 136 load superio(4) at
boot, so os-fanctl reads their fan after every boot. The coprocessor's clock is set from the host's
and its watchdog feeder looked after from the host; its console page gives each line a time and a
writer. XGS: Log File shows every tag the plugin logs under, a fan or supply fault at Warning; the
kernel follower says "nothing to do" once a boot; the support bundle carries the XGS log's lines and
the feeder's record. The XGS 3300's driver changed (#858, #872): its new temperature nodes come with
the next boot.

### Improvements and additions

- tools: the fast-path counters found by name, so each column reads the same counter on every vendor version ([#836](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/836))
- XGS: Overview: a coprocessor the driver did not recognise is said to be one ([#839](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/839))
- XGS: Settings: the help of Copies for packet capture names vendor versions ([#837](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/837))
- docs: the coprocessor's software named by its vendor version in prose ([#841](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/841))
- code: the coprocessor's software named by its vendor version in messages and comments ([#842](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/842))
- docs: stale command counts corrected, and three figures linked to where they are measured ([#843](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/843))
- Problem reports: an IPv6 link-local address made from a MAC is taken out (#844) ([#845](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/845))
- install: the coprocessor's console logger installed and uninstalled, and a check for the next file left out ([#847](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/847))
- The XGS 126 and 136's status light lit green once the appliance is up, not left blinking (#735) ([#849](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/849))
- The coprocessor's watchdog feeder looked after from the host, and put right before it costs a reset (#768) ([#848](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/848))
- XGS 3300: the sensor bank's power supply, fan and reset flags read, and said in the system log ([#854](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/854))
- XGS 126 and 136: the factory-reset flag read at boot, and said in the system log when it is set ([#855](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/855))
- XGS 3300: the coprocessor's memory temperature in OPNsense's widget, where its module has a sensor ([#858](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/858))
- The coprocessor's boot firmware build dates read, and the coprocessor's record in the support bundle ([#859](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/859))
- The coprocessor's clock set from the host's, at the end of the boot and every ten minutes ([#860](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/860))
- The XGS section's Log File page shows every tag the plugin logs under; a fan or supply fault at Warning ([#863](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/863))
- The kernel follower says "nothing to do" once a boot, not every five minutes ([#864](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/864))
- XGS 126 and 136: superio(4) loaded at boot, so os-fanctl reads their fan ([#865](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/865))
- Overview: Appliance health card and rows; Coprocessor tab: U-Boot and boot image build dates ([#867](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/867))
- Coprocessor Console page: each line with its time and writer, so Date and Process fill ([#866](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/866))
- Support bundle: plugin lines from the XGS log too, and feeder.json; two more tags in that log ([#868](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/868))
- XGS Coprocessor widget: coprocessor memory, and "answering" only while its fast path answers ([#869](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/869))
- XGS: Overview: the appliance's serial number, as on its label ([#871](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/871))
- XGS 3300: switch, SFP+ cages' PHY and expansion module PHY temperatures ([#872](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/872))

### Documentation

- docs: the thousand-connection run's lost clients are the bench (#695) ([#835](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/835))
- docs: reviving at the end of a receive pass, measured on the XGS 136 - no difference (#717) ([#850](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/850))
- docs: what wakes a deaf ring - three tries and the status bit left alone, measured (#361) ([#851](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/851))
- docs: what a reading of the vendor's versions 21, 22 and 23 corrected and added ([#852](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/852))
- docs: the first wait after a give-back, 1,000 ms against 250 ms on the XGS 136 - no clear difference (#717) ([#853](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/853))
- docs: the completion tables after the measurements of 2026-10-26 and 27 ([#856](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/856))
- docs: the TCP window checked in hardware on IPv6 and on a translated connection, XGS 3300 (#679) ([#857](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/857))
- docs: parity - XGS 136 fan read from the host's Super I/O, not over the management link ([#870](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/870))

## 0.1.0-alpha.8.9 - 2026-10-26

A small release: a restart that a kernel panic caused without writing a crash dump is now reported as
a panic, with what the kernel said last, where before it read as a reset by a watchdog or a button.
Only the problem reporter changed; no reboot is needed.

### Fixes

- Problem reports: a panic that wrote no dump is read from the message buffer ([#832](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/832))

## 0.1.0-alpha.8.8 - 2026-10-26

A small release for the XGS 2xxx, 3xxx and 4xxx family: an appliance with IPsec tunnels on its
coprocessor is now taken up again in place when the coprocessor's fast path stops, as one without them
already was, instead of restarted. The driver changed, so the update asks for a reboot.

### Improvements and additions

- With IPsec associations on an OCTEON TX coprocessor, the driver's device detached and attached again in place while the module stays loaded (#768) ([#830](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/830))

### Documentation

- docs: the coprocessor taken up again in place on both families, photographed (#768) ([#829](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/829))

## 0.1.0-alpha.8.7 - 2026-10-26

A small release of fixes. On the ARMADA family the receive path no longer reads an earlier lap's
descriptor as a new frame, nor gives one buffer to two frames - a fault that grows once it starts,
and fits what an XGS 107 has been showing (#748). Taking the coprocessor up again in place, the
default since 0.1.0-alpha.8.6, now works where it had to ask the XGS 3300's coprocessor console to
reboot it, and on the XGS 136 no longer races the coprocessor's own watchdog. The drivers changed,
so the update asks for a reboot.

### Improvements and additions

- Problem reports: one issue when an appliance restarts mid-send; LAGG ports named by tag ([#825](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/825))
- ARMADA receive path: every slot it takes stamped again, and no buffer read or given back twice (#748) ([#826](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/826))
- Taking the coprocessor up again in place: its console's reboot (busybox's), a host UART that lost its interrupt attached again, the console left to the recovery, nothing written to a coprocessor taken as gone, the management link given its address again, and on ARMADA the coprocessor reset before the driver is unloaded (#768) ([#827](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/827))

## 0.1.0-alpha.8.6 - 2026-10-26

A small release: when the coprocessor stops, the host stays up and takes it up again in place, on
both families, and restarts the appliance only if that fails. Until now an XGS 3300's host froze as
its coprocessor reset, and its hardware watchdog restarted it four minutes later. The new choice in
XGS: Settings, "Take it up again, or restart", is the default; a configuration saved with another
choice keeps it. The drivers changed, so the update asks for a reboot.

### Improvements and additions

- The coprocessor taken up again in place when it stops, on both families; the appliance restarted if that fails (#768) ([#821](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/821))

## 0.1.0-alpha.8.5 - 2026-10-26

A small release: the ARMADA family's driver waits for a receive descriptor the device is still
writing instead of dropping its frame, and names the kinds of frames that come on no port; and the
port check of an untested model says why it could not read the coprocessor, and whether two
interfaces that share an address are a LAGG's members. The driver changed, so the update asks for a
reboot on an ARMADA appliance.

### Improvements and additions

- Problem reports: an untested model's port check tells a coprocessor that did not answer from one without its list of ports ([#813](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/813))
- Problem reports: the port check says whether two interfaces share an address as a LAGG's members ([#814](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/814))
- npuep: a receive descriptor found unfilled is waited for, not dropped; frames on no port counted by kind (#748) ([#816](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/816))

## 0.1.0-alpha.8.4 - 2026-10-25

A small release: a plugin's update and install ask npuforge.org's copy of GitHub's API once
GitHub's git endpoint confirms the release's commit, so updating an appliance takes nothing of
GitHub's hourly allowance for its address while the site answers; and a plugin whose install
failed is installed at the next update.

### Improvements and additions

- XGS: Updates - a plugin's update asks npuforge.org once GitHub's git endpoint confirms its commit; a failed install is tried again ([#809](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/809))
- Comments and pages: what a change does, since when and why ([#810](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/810))

## 0.1.0-alpha.8.3 - 2026-10-25

A small release: XGS: About shows each release's text without the photographs its page on GitHub has,
and the paragraphs of the two small releases before it as they read now.

### Fixes

- XGS: About - a release's photographs left out of its text ([#807](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/807))

### Documentation

- CHANGELOG: the small releases said plainly ([#806](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/806))

## 0.1.0-alpha.8.2 - 2026-10-25

A small release: the plugins come along with the project's update. After installing itself, the update
brings every installed plugin of the family to its latest release and installs every one the appliance
never had and that suits it - the front panel only on the OCTEON TX family's rack models, which have
one. A plugin its owner took away is not brought back, and one that does not install never fails the
update. XGS: Updates says Checking for updates in the standard words.

### Improvements and additions

- The project's update brings the plugins along: the installed updated, the missing that suit installed ([#804](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/804))

## 0.1.0-alpha.8.1 - 2026-10-25

A small release. XGS: Updates asks for a reboot when an update changed the appliance's boot steps, not
only its driver: a boot step takes effect at the next boot, as a new driver does. Updating from
0.1.0-alpha.8 asks for that reboot once, so that 0.1.0-alpha.8's own boot steps take effect where its
driver was already the one running.

### Fixes

- XGS: Updates asks for a reboot when the boot steps changed, not only the driver ([#802](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/802))

## 0.1.0-alpha.8 - 2026-10-25

A gathered release. The OCTEON TX driver lays an IPsec association out as vendor version 23 reads it, in
200 bytes where vendor versions 21 and 22 take 192, so an XGS 3300 whose coprocessor came with vendor
version 23 offloads its tunnels too; an offloaded tunnel's counts come from the coprocessor's statistics
messages, the appliance's own traffic into it included. On the XGS 1xx family the coprocessor's PCIe
relaxed ordering and no-snoop are cleared at attach, and at unload the driver says goodbye to the
datapath before anything else. XGS: Overview has a Coprocessor tab (its software, chips, flash and eMMC,
read-only) and the fast path's counters; the coprocessor's console has a page of its own. Five plugins
join the family: the hardware watchdog, the kernel follower, block lists, port guard and fallback
crypto. Every plugin of the family sits under the XGS menu when this project is installed, in OPNsense's
order, and XGS: Updates installs one that is missing. A route through a tunnel's interface - a VTI with
an address on its gateway - no longer panics the flow sweep: both drivers leave such a connection with
the host. The drivers changed: the Updates page asks for a reboot.

![XGS: Overview, the Coprocessor tab](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/01b-xgs-overview-coprocessor.png)

![XGS: Overview, the fast path's counters](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/01c-xgs-overview-fast-path.png)

![XGS: Coprocessor Console](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/09e-xgs-coprocessor-console.png)

![XGS: Updates, a plugin that is not installed, and Install](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/07c-xgs-updates-plugins-install.png)

The five new plugins' pages: [Hardware Watchdog](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/14-hardware-watchdog.png),
[Kernel Follower](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/15-kernel-follower.png),
[Block Lists](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/16-block-lists.png),
[Port Guard](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/17-port-guard.png),
[Fallback Crypto](https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v0.1.0-alpha.8/docs/images/screens/en/18-fallback-crypto.png).

### Fixes

- SA_ADD laid out by the vendor version: 200 bytes on vendor version 23 (#759) ([#760](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/760))
- Problem reporter: a crash report carries the trap and what the kernel logged before it (#755) ([#772](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/772))
- npuep: clear the coprocessor's PCIe relaxed ordering and no-snoop at attach (#748) ([#773](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/773))
- octep: an offloaded tunnel's counts from the statistics messages, not SA_GET_STATS (#761) ([#775](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/775))
- Both drivers: the appliance's own traffic into an offloaded tunnel counted in its lifetime (#774) ([#778](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/778))
- npuep: the datapath's goodbye said first at unload, the host's datapath stopped, no PF_CLOSE (#741, #742) ([#782](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/782))
- Problem reporter: a repeated reset is its own boot's; models' reports told apart ([#788](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/788))
- npuep: the unload path - the inspector's function told, flows taken out while the channel is up (#780) ([#790](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/790))
- Both drivers: no next hop through a tunnel's interface - a VTI's gateway panicked the flow sweep (#792) ([#800](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/800))

### Improvements and additions

- Copies for a packet capture: the fast path's mirror, shown on the port it crossed (#680) ([#757](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/757))
- The coprocessor's counters cleared, and vendor version 21's numbers from 46 on (#680) ([#758](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/758))
- An offloaded association's state kept in step: the three commands measured (#680) ([#762](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/762))
- The ciphers nobody had tried: SHA-384 taken, ChaCha20 refused (#680) ([#763](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/763))
- Discovery 22 measured: Dragonfly turned on, its exports reach nothing seen, a tunnel's traffic lost (#680) ([#765](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/765))
- Discovery 27: a logger for the coprocessor's console, from every boot and in the support bundle (#680) ([#771](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/771))
- Port check: say when two interfaces, or two coprocessor ports, carry one address (#777) ([#779](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/779))
- XGS: Overview: a Coprocessor tab - its software, chips, flash and eMMC, read-only ([#783](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/783))
- XGS: Overview's Coprocessor tab: summary cards, and the vendor's build by that name ([#784](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/784))
- GUI: the coprocessor's console, fast-path counters, watchdog and memory errors, PCIe ordering, IPsec counts ([#785](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/785))
- The family's plugins follow the XGS section: told at install and removal ([#791](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/791))
- octep: instruments for the deaf ring (#361), off by default ([#793](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/793))
- XGS: Updates, Problem Reports and About take five more plugins; the menu in OPNsense's order ([#794](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/794))
- XGS: Updates installs a plugin of the family that is not installed ([#796](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/796))

### Documentation

- Update OPNsense now: a notice for PHP2Shell, test appliances included ([#751](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/751))
- docs: the OCTEON TX driver on vendor version 23, measured (#736) ([#752](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/752))
- docs: hardware flow offload over vendor version 23, measured (#736) ([#753](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/753))
- docs: the command numbers from 36 on are those of vendor versions 21 and 22 (#736) ([#754](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/754))
- Discoveries 16 and 18 read further: the intrusion-prevention stage's, not built (#680) ([#764](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/764))
- Discovery 20 measured: every frame from the coprocessor waits in queue 0, so the switch's scheduling orders nothing (#680) ([#766](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/766))
- Discovery 21 measured: nothing crosses between two front ports in the switch, and routed the host's rules decide (#680) ([#767](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/767))
- Discovery 24 measured: the coprocessor's watchdog is fed, and when it runs out the XGS 3300's host freezes with it (#680) ([#769](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/769))
- Discovery 25 measured: the network agent's SET_POLLING_MODE is refused by all three, and is about the mailbox (#680) ([#770](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/770))
- Completion: the discoveries all measured - the XGS 3300 and the XGS 136 at 96% (#680) ([#776](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/776))
- docs: thirty boots of the XGS 136, Port1 receiving after every one (#676) ([#789](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/789))
- docs: the pages of 2026-10-25 photographed - the Coprocessor tab, the fast-path counters, the console, nine plugins under XGS ([#795](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/795))
- docs: the measurement of 2026-10-25 named by the vendor version ([#797](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/797))
- CHANGELOG: 0.1.0-alpha.7.1's change named by the vendor version ([#798](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/798))

## 0.1.0-alpha.7.1 - 2026-10-24

### Improvements and additions

- docs: an interface entry can be removed - LIF_DELETE measured (#725) ([#745](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/745))
- Updates: an update checks again, and a newer build is not taken back (#677) ([#746](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/746))
- npuep: no receive-filter commands to the inspector's function (#699) ([#747](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/747))
- Both drivers find which vendor version left its software on the coprocessor - 21, 22 or 23 - and number their commands to match: vendor version 23 moved every command from 36 on one higher, so on a board last run with it the interface table could not be read back. The ARMADA driver's channel also opens on a coprocessor that listens late, and the counter tools name the counters of the version found (#736) ([#749](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/749))

## 0.1.0-alpha.7 - 2026-10-24

### Improvements and additions

- Release: a main release starts its ready-made images at once ([#739](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/739))
- npuep: say why the front ports' interface table is not confirmed - one line, `dev.npuep.0.iftable`, which `verify.sh` prints with the model and the board's revision, so its output is enough to report a failure (#736) ([#740](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/740))
- npuep: wait for the command channel's window to be claimed - the driver looked once at boot, and an ARMADA appliance whose coprocessor claimed it a second later carried nothing on any port; now it waits up to two minutes (#736) ([#743](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/743))

## 0.1.0-alpha.6 - 2026-10-24

### Improvements and additions

- Live users: a user's logout takes their connections out of hardware, measured on both appliances ([#707](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/707))
- docs: ready-made images, published with each release ([#708](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/708))
- site: the XGS 126 and 136 ports at the speeds their own board files give ([#710](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/710))
- docs: the guide's image table names every model ([#711](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/711))
- docs: the limit that remains with Suricata, on "What it cannot do" ([#712](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/712))
- docs: the images under the name committed to the OPNsense project ([#713](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/713))
- XGS: Overview and Settings say when the Intrusion Detection does not see what the coprocessor carries ([#714](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/714))
- Guide: the front ports appear at the first boot from the disk, not from the stick ([#715](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/715))
- Support bundle: each interface's counters with its drops, and the switch's frame limit ([#716](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/716))
- Captive Portal clients in hardware: each session a live user, and the coprocessor's counts for the portal ([#718](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/718))
- A port's rate, a connection's priority and the QoS commands, measured on the XGS 3300 ([#720](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/720))
- Flows: pf's DSCP mark kept on a connection in hardware (discovery 8) ([#722](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/722))
- Flows: a connection a bridge carries made a bridged flow (discovery 9) ([#724](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/724))
- Flows: a connection routed by a VLAN subinterface made in hardware (discovery 10) ([#725](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/725))
- npuep: a connection given back is revived every time, as on the XGS 3300 (issue 717) ([#726](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/726))
- Flows: a FIN or RST of a connection in hardware judged by pf with the fast path's numbers (issue 679) ([#728](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/728))
- XGS 136: the network agent sets the switch's frame limit from each port's MTU (#706) ([#731](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/731))
- DSCP on IPv6: neither fast path writes an IPv6 traffic class, measured ([#732](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/732))
- ARMADA: each front port takes its own address from the network agent (#730) ([#733](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/733)) - **after this update and its reboot every front port of an ARMADA appliance (XGS 87 to 138) answers to a new MAC address**: a DHCP server upstream sees a new client, and a reservation or a filter written against the old addresses needs writing again. An address set by hand on an interface's page is now followed as well; before, such a port received broadcast only
- XGS pages: each front port's MAC address in the port tables ([#734](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/734))

### Documentation

- README: Captive Portal clients in hardware, at a glance and among the measured badges ([#719](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/719))

## 0.1.0-alpha.5.6 - 2026-10-23

### Improvements and additions

- A cut drops the connection on the coprocessor itself, by its verdict: XGS: Settings "Cut in hardware", on by default; XGS: Settings in four tabs and XGS: Ports in three, Power over Ethernet among them ([#696](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/696))
- Where a connection sent to inspection goes: to a virtual function OPNsense does not make, measured ([#697](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/697))
- The inspector's virtual function on the XGS 3300: Suricata inspects a connection in hardware, then the hardware carries the rest ([#698](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/698))
- The inspector's function on the XGS 136: Suricata inspects a connection in hardware, then the hardware carries the rest ([#700](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/700))
- Inspect, then hardware: a setting, off by default, and OPNsense's own Intrusion Detection reading oxips0 - its inline IPS and the offload together, on both appliances ([#702](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/702))
- XGS: Updates, Plugins: each update's progress, Update all, and the release shown once installed ([#703](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/703))
- The flow maker's help no longer says an inline IPS and the offload are one or the other ([#704](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/704))

### Documentation

- The question on XGS: Overview, photographed in English and Arabic ([#693](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/693))

## 0.1.0-alpha.5.5 - 2026-10-23

### Improvements and additions

- The site is kept out of releases: not in an appliance's download, not in the changelog ([#678](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/678))
- The TCP window of a connection in hardware, checked there (#679) ([#682](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/682))
- An appliance carries what it reads: the documentation, the workflows and the repository's tools left out of its archive ([#683](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/683))
- The heartbeat with the fast path: the XGS 3300's answers every time, the XGS 136's does not (discovery 11) ([#687](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/687))
- When the fast path stops: reported, shown, and the appliance restarted if its owner chose that ([#688](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/688))
- The XGS 136's heartbeat: the answer is the beat taken off the host's queue ([#689](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/689))
- The XGS 3300's coprocessor reached over its PCIe management link instead of its console (discovery 28) ([#690](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/690))
- Nothing leaves an appliance unless its owner chooses: reports manual and the count off by default, asked once on XGS: Overview - an appliance updated to this release is turned the same way and asked again; and Suricata's inline IPS and the offload said to be, for now, one or the other ([#691](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/691))

### Documentation

- The discoveries of 2026-10-22: what the hardware can do that was not known, and the completion figures lowered to count it ([#681](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/681))
- The bench photograph as the measurements' main picture, and a news post on what the hardware can do ([#684](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/684))

## 0.1.0-alpha.5.4 - 2026-10-21

### Improvements and additions

- xgs: the coprocessor pages' Arabic is in opnsense-arabic's catalogue; nothing is merged from here ([#674](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/674))

## 0.1.0-alpha.5.3 - 2026-10-21

### Improvements and additions

- npuctl: trust the management link at boot when its ssh is refused; a reinstalled host replaces its old key (#668) ([#671](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/671))
- xgs: a restored configuration's driver settings reach the driver at the first boot (#669) ([#672](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/672))

### Documentation

- docs: an image from the builder on the XGS 136 - installed, updated from the GUI, its configuration restored ([#670](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/670))

## 0.1.0-alpha.5.2 - 2026-10-21

### Improvements and additions

- site: the add-your-appliance form on the home page too, beside every model, in every language ([#665](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/665))
- installer: say last when the next boot will have no driver; remove old kernel sources once the new kernel has settled ([#666](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/666))

## 0.1.0-alpha.5.1 - 2026-10-21

### Improvements and additions

- site: a page for every model and every expansion module, drawn; the menus, the footer and the home page; where the project stands and its releases; what search engines read ([#659](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/659))
- site: German, Spanish, French, Turkish, Russian and Japanese - the home page, the models, the modules, the status, the releases and how the measurements are taken ([#660](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/660))
- site: a link in a drawing no longer stops the page from changing; every language in the language menu; favicon.ico and a touch icon ([#662](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/662))
- reporter: a driver that is not attached is reported with what became of its module - installed or not, built for which kernel, loaded or not - and the last lines of the installer's build of it ([#663](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/663))

### Documentation

- docs: questions people ask, a glossary, how the measurements are taken, and the models' sources in the provenance ([#658](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/658))

## 0.1.0-alpha.5 - 2026-10-21

A gathered release. On both families, the appliance's own traffic through a tunnel that strongSwan has
moved onto a narrower path no longer loops in the kernel. On the XGS 3300, a receive ring whose interrupt
was raised and never handled is found within two ticks instead of up to 50 ms, every ring's interrupt has
a CPU of its own, and an arriving ESN association is decrypted by the engine. Every model of both families
now installs, its front ports named from one table by the assembly number on its board; every model but
the XGS 136 and the XGS 3300 is added untested - its status page says so, and its first boot checks its
ports against what its coprocessor reports. The drivers changed: the Updates page asks for a reboot.

### Fixes

- npuep, octep: the appliance's own packet too big for the tunnel's path is fragmented, not answered EMSGSIZE - which looped its TCP in the kernel ([#647](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/647))
- octep: a ring left with a burst - the interrupt raised and never handled; the look each tick, two faults fixed ([#651](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/651))

### Improvements and additions

- xgs: an update asks for a reboot only when the driver the boot loaded changed - not when its file is merely newer ([#642](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/642))
- octep: an arriving ESN association on the XGS 3300's engine, by default - measured to hold ([#645](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/645))
- xgs, npuep, octep: every model's front ports from one table, by the assembly number on its board ([#652](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/652))
- xgs, npuctl: every model installs, and every model not run here is marked research and development; every model as a table ([#654](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/654))
- xgs, npuep: each port's path from the vendor's device trees, the 138's tags by its coprocessor's order, a port check reported from untested models, tables marked added untested ([#655](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/655))

### Documentation

- README: the two address-drop badges say the same thing ([#643](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/643))
- docs: the XGS 136's receive marked done on the status picture, and the picture drawn again ([#646](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/646))
- docs: RESEND does not wake a ring that lost its interrupt ([#653](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/653))

## 0.1.0-alpha.4.3 - 2026-10-20

A fix for the XGS 136 that 0.1.0-alpha.4.2 made urgent: reading the switch's port counters every
five minutes - installed everywhere by that release - made the 136's coprocessor report linked
ports down, sometimes for as long as no cable moved (#639). The 136 no longer reads them; after the
update, a reboot of the 136 clears any port it still believes down. And on the XGS 3300, XGS: Ports
counts F1, F2 and the expansion module's ports from the coprocessor's own MACs. No driver changed.

### Fixes

- xgs: the XGS 136's switch counters not read - the reads made the network agent report ports down ([#640](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/640))

### Improvements and additions

- xgs: the XGS 3300's own MACs counted on XGS: Ports - F1, F2 and the module's ports ([#637](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/637))
- website: the release notice's notes formatted, each pull request's number its link, the unsubscribe link plain ([#638](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/638))

## 0.1.0-alpha.4.2 - 2026-10-20

Checking for updates no longer runs out of GitHub's hourly allowance: XGS: Updates and its Plugins
tab ask npuforge.org's copy of GitHub's answers first, and what is installed is still confirmed with
GitHub itself. The switch's port counters on XGS: Ports work - their script was never installed - a
first install fetches the kernel's sources it needs to build the driver, and an appliance is counted
on npuforge.org as soon as it is installed or updated. On the XGS 136 the receive runs on the
coprocessor's doorbells by default, with a setting to turn them off; the driver changed, so it takes
effect at the next boot.

### Fixes

- xgs: the problem reports of 2026-10-20 - portstats.py installed, one report for one failing action, a first install fetches the kernel's sources ([#632](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/632))
- xgs: an appliance counted at the end of every install, not the next morning ([#635](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/635))

### Improvements and additions

- xgs: update checks ask npuforge.org's copy of GitHub's API first ([#631](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/631))
- npuep: the receive on the coprocessor's doorbells by default, and a setting for it ([#633](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/633))

## 0.1.0-alpha.4.1 - 2026-10-20

Three things on the pages of 0.1.0-alpha.4, found on the first appliance it was installed on: the
dates at the top of XGS: Updates read "Invalid Date" (since 0.1.0-alpha.3), its Channel menu cut its
text off, and XGS: Ports' switch counters showed empty headings until their first reading. And XGS:
About has a Releases tab: every release's changes, the one installed here marked. Nothing in the
drivers changed; no reboot.

### Fixes

- xgs: a Releases tab on XGS: About; the dates on XGS: Updates read right again ([#621](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/621))
- xgs: XGS: Updates' channel in OPNsense's own picker ([#622](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/622))
- xgs: the switch's counters read when the page opens, or 'Not available on this appliance' ([#624](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/624))

### Documentation

- website: /stats/ as figures, a chart, the most read pages by name, and the appliances ([#619](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/619))

## 0.1.0-alpha.4 - 2026-10-20

A reload of the XGS 136's driver could stop the host when the coprocessor held the tunnel's
encrypting association at that moment (#603); the association now gets the kernel's own ESP transform
back first. XGS: Ports shows the switch's own counters for each port behind it - the errors and drops
the host never sees. The XGS 136 can take its receive from the coprocessor's doorbells
(`hw.npuep.giu.rx_msix`, off by default until a soak with it on), and a reload of its driver applies
what a boot applies. The XGS 136's driver changed, so it asks for a reboot; the switch tool on the
coprocessor is replaced at the next boot.

### Fixes

- npuipsec: the kernel's ESP transform back when the engine lets an association go ([#615](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/615))

### Improvements and additions

- npuep: a reload applies what a boot applies once the ports are there ([#607](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/607))
- xgs: the switch's own counters for each port on XGS: Ports ([#614](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/614))
- npuep: the XGS 136's receive rings on the coprocessor's doorbells ([#616](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/616))
- relay, site worker: the first CodeQL alerts ([#612](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/612))

### Documentation

- website: a link to the Sponsors page, in both languages ([#608](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/608))
- news: sponsoring the project ([#610](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/610))
- CITATION.cff: GitHub's Cite this repository ([#611](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/611))
- docs: two hours of TLS through the XGS 136's IPsec engine ([#613](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/613))
- docs: six IPsec tunnels at once through the XGS 136 - 96 % ([#617](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/617))

## 0.1.0-alpha.3 - 2026-10-20

Power over Ethernet on the XGS 136, read and switched from XGS: Ports. The XGS 136's tunnel
connections in its own flow table, their encrypting direction in hardware, with what they encrypt
handed to the kernel's association, and a connection an IPsec policy covers kept out of hardware.
What the Traffic Shaper and the Captive Portal name is kept with the host, where ipfw sees it. XGS:
About, a Plugins tab on XGS: Updates, the coprocessor's own uptime, load and memory on the Overview,
and the IPsec page counting the XGS 136's associations right. Both drivers changed, so both
appliances ask for a reboot.

### Fixes

- reporter: a driver's tally of none is not a failure ([#605](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/605))

### Improvements and additions

- npuep: a connection an IPsec policy covers stays out of the XGS 136's hardware, and leaves it when a tunnel comes to cover it ([#576](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/576))
- status board: the feature rows read from parity.md, as the completions are from the tables ([#577](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/577))
- website: the newest release from GitHub's releases feed when its API refuses, so the notice goes ([#578](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/578))
- status board: the measured rows the same topics on both cards, each figure read from its page ([#579](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/579))
- npuep: tunnel connections in the XGS 136's flow table, their encrypting direction in hardware, set in XGS: Settings ([#580](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/580))
- README, legal page, home page: no Sophos software or firmware distributed, and where a rights holder writes ([#584](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/584))
- xgs: Power over Ethernet on XGS: Ports - read, and switched off, on or off-and-on ([#585](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/585))
- xgs: the IPsec page, the Overview and the widget count the XGS 136's associations right ([#587](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/587))
- octep: the platform's name and IPsec count; the XGS 136's hold measured on the XGS 3300, off ([#590](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/590))
- xgs: a Plugins tab on XGS: Updates - each appliance plugin's release, installed by hand ([#591](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/591))
- xgs: XGS: About - the project, its author, its links and addresses, the disclaimer ([#592](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/592))
- npuep: what tunnel flows encrypt is handed to the kernel's association ([#593](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/593))
- xgs: the coprocessor's own uptime, load and memory on the Overview ([#594](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/594))
- xgs: what the Traffic Shaper and the Captive Portal name is kept with the host ([#597](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/597))
- npuep: reload.sh puts OPNsense's interfaces back after a reload ([#604](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/604))

### Documentation

- docs: the XGS 3300's policy sweep measured - a connection in its hardware taken out when a tunnel comes to cover it ([#583](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/583))
- docs: the XGS 3300's revivals against the number of connections ([#586](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/586))
- docs: the PoE section of XGS: Ports, photographed on the XGS 136 ([#588](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/588))
- docs: the XGS 136's slow minutes are the bench PC's ([#589](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/589))
- docs: an IPv6 translation is beyond the fast path's entry - the XGS 3300 at 97 % ([#595](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/595))
- README: the pages section names XGS: About and the Plugins tab ([#596](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/596))
- docs: an hour of TLS through the XGS 136's IPsec engine - the XGS 136 at 95 % ([#598](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/598))
- docs: sixteen IPsec tunnels at once between the two XGS 3300s ([#602](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/602))

## 0.1.0-alpha.2.3 - 2026-10-20

Two IPsec features on the XGS 136's own engine, both measured at the gigabit link's rate in both
directions: extended sequence numbers, and IPv6 - a tunnel between IPv6 addresses and IPv6 packets
inside one. The XGS 3300's coprocessor console is now driven only once its Linux is up, and a slow
handshake is given six minutes. From this release an appliance also counts itself once a day for the
site's home page: a random identifier it made for itself, its model and this release, and nothing
else - XGS: Problem Reports turns it off. The rest is the project's site, npuforge.org. The XGS 136's
driver changed, so it asks for a reboot.

### Fixes

- xgs: the coprocessor's console only to its Linux, and six minutes for a slow handshake ([#561](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/561))
- website: the hosts Worker's deploy back in the deploy step ([#564](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/564))
- website: the language switch leads page to page, and the head names no alternate the theme would fetch a sitemap beside ([#565](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/565))
- website: a sitemap for each language, so the theme opens the other language with a full load ([#566](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/566))
- website: the API's answers kept at the edge, and never for hours in a browser ([#568](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/568))

### Improvements and additions

- website: npuforge.org, the project's site ([#552](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/552))
- website: the workflow deploys the other names' Worker too ([#554](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/554))
- docs: the build page is at build.npuforge.org ([#555](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/555))
- website: every message in text and HTML, from "npuforge" ([#556](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/556))
- status board: the completion weighed from the tables, drawn by the site ([#557](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/557))
- website: the release endpoint answers any page ([#558](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/558))
- website: the home page counts the appliances, the images built, the clones and the visits ([#562](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/562))
- website: for search engines, and the repository's facts without asking GitHub from the browser ([#563](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/563))
- website: /api/builds - the image builder's last builds and the steps of the ones still going, for its page ([#567](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/567))
- docs: installing, step by step - from nothing to the first sign-in, a picture for each step, in English and Arabic ([#569](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/569))
- npuep: extended sequence numbers on the XGS 136's engine, both ways - SA_ADD's ext_seq bit, measured ([#571](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/571))
- npuep: IPsec over IPv6 on the XGS 136's engine, outside and inside, both ways - measured ([#572](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/572))
- website: a welcome when an address confirms the release notices, with the latest release ([#573](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/573))

### Documentation

- README: link npuforge.org, the project's site ([#553](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/553))
- docs: the XGS 136's coprocessor does not drop an address either - the DoS commands not dispatched, measured ([#570](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/570))

## 0.1.0-alpha.2.2 - 2026-10-19

A small update: from this release an appliance sends its problem reports to the project's own
domain, `reports.npuforge.org`. The earlier address keeps answering, for the appliances that have not
updated yet.

### Improvements and additions

- relay: reports go to reports.npuforge.org, the project's own domain ([#548](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/548))
- SECURITY.md: without a GitHub account, write to security@npuforge.org ([#549](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/549))

### Documentation

- Update the Code of Conduct ([#547](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/547))

- README: the measured table one feature a row, both appliances side by side ([#543](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/543))
- docs: a thousand connections at once through the XGS 3300, measured ([#545](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/545))
- docs: unusual traffic and the JA4 cut, measured on the XGS 136 ([#546](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/546))
- docs: two hours of TLS through the XGS 136, every byte checked ([#550](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/550))

## 0.1.0-alpha.2.1 - 2026-10-19

A small update on the same day: the Updates page, as the three appliances were updated to
0.1.0-alpha.2 from it. An appliance installed from a test branch is offered the release, a reboot is
asked for only when the driver changed, and the changes are listed with their links. Every step of
an update is photographed in the guide, docs/guide/updating.md.

### Fixes

- updates: a branch build is offered the release, a reboot only when the driver changed ([#541](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/541))

## 0.1.0-alpha.2 - 2026-10-19

Two days of work on both appliances, gathered. The XGS 136 forwards connections in its
coprocessor through a takeout that works, revives a connection its fast path gives back and holds
one that keeps coming back, and reads the coprocessor's own counts into pf and the interfaces. Block
lists and TLS fingerprints cut connections already open, and unusual traffic is reported. Every
page of the XGS menu renders again on appliances set up by the installer, and each cage reports
the medium its module carries.

### Fixes

- npuep: every next hop named an empty cage - a whole link header read into a MAC's six bytes ([#486](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/486))
- npuep: the flow maker opens the front ports' interface entries itself ([#487](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/487))
- npuep: a connection the fast path let go is made again; install keeps a working module when a build fails ([#491](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/491))
- npuep: a takeout that takes the connection out, flow writes posted on the high ring ([#499](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/499))
- Problem reporter: one event logged over several lines is one report ([#510](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/510))
- Relay: no allowance spent on a refused report, ten notes a day per issue, no fingerprint in the issue ([#520](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/520))
- Updates: download the commit the check found, and show the log and a failure as text ([#521](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/521))
- npuep, octep: nothing posted on the high ring is written past its slot ([#526](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/526))
- XGS 136: a connection given back soon after it was made waits with the host before it is made again ([#532](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/532))
- npuep, octep: a cage reports the medium its module carries, read on the coprocessor ([#535](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/535))
- install: every view at once, so the credit partial is installed ([#537](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/537))

### Improvements and additions

- Actions: checkout and setup-node 4 to 7, Dependabot's monthly group ([#476](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/476))
- The menu section is XGS: the long name broke over two lines in the collapsed menu ([#480](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/480))
- Overview: the front panel drawn, the last restart, and how full the tables are; Updates: a test channel; the dashboard: offloaded flows ([#482](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/482))
- Flows: return a connection to the host, and a never-offloaded list ([#484](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/484))
- npuep: a connection the fast path gave back is revived in place, at once from the receive path ([#492](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/492))
- docs: the XGS 136's progress in the README, its status card and its weighing ([#494](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/494))
- docs: IPv6 through the XGS 136's coprocessor, measured; the 136 at 92 % ([#495](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/495))
- npuep: the candidate table at 16,384 slots; a thousand connections through the XGS 136, measured ([#497](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/497))
- docs: every page photographed in English and Arabic, and the images in folders by kind with an index ([#500](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/500))
- Cut the connections already open when a block list gains their address ([#508](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/508))
- Cut connections by their TLS fingerprint (JA4) ([#511](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/511))
- The images carry their owner and licence (CC BY 4.0) ([#512](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/512))
- octep: read the coprocessor's connection counts, and show them on the flows page ([#514](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/514))
- octep: a reused slot's counts, counts given to pf, the port counts; the pages with traffic ([#516](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/516))
- Settings: count hardware traffic in pf and on the interfaces (XGS 3300) ([#517](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/517))
- Watch for unusual traffic: a scan, a sweep, a host beyond its own normal - reported, never blocked ([#518](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/518))
- The coprocessor drops no address it is given: the DoS commands, probed ([#519](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/519))
- XGS 136: keep the last unknown-tag frame, and what its coprocessor sends, read ([#525](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/525))
- XGS 136: read the coprocessor's counts, into pf and onto the interfaces ([#528](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/528))
- reporter: the first notice is closable and opens its page, in the header instead of a banner ([#538](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/538))

### Documentation

- docs: the reset record read through the boot hook on the first XGS 3300 and the XGS 136 - the 136 has it, and bit 11 stays there too ([#478](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/478))
- docs: parity - problem reports run on the XGS 136 since the update to v0.1.0-alpha.1.1 ([#479](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/479))
- docs: parity - the XGS 136's flow maker needs interface entries the driver never opens ([#485](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/485))
- docs: the XGS 136 translating LAN to WAN in its coprocessor, measured ([#493](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/493))
- docs: five Arabic pages photographed again with their own column titles ([#501](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/501))
- docs: the Arabic pages with their tables right to left ([#502](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/502))
- README: badges for the block-list and TLS-fingerprint cuts ([#513](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/513))
- docs: the slow minutes on the XGS 136, looked for; both its cages hold copper modules ([#534](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/534))

## 0.1.0-alpha.1.1 - 2026-10-18

A small update on the same day as the first release: the problem reporter tells crashes apart
correctly, and the chipset's own record of why the host last reset is kept at every boot. The
Updates page shows a progress bar while it installs. The repository gains its community files.

### Fixes

- Reporter: crashes told apart by where they happened, info.last not counted, the npuep module's frames recognised ([#470](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/470))

### Improvements and additions

- A release is the latest, so the repository's page shows it ([#459](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/459))
- Updates: a progress bar from the update's own traces, the newest release's notes when nothing is newer, smaller release steps ([#466](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/466))
- Reset reason: what the host's chipset recorded as the cause of the last reset, kept at every boot and named in the report of a restart without a shutdown ([#471](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/471))
- Community files: a security policy, the code of conduct, issue forms and a pull request template ([#472](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/472))
- Security: report a vulnerability through GitHub's private reporting, now on; the e-mail address stays for those without an account ([#473](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/473))
- Dependabot keeps the workflows' Actions current, once a month; questions go to Discussions, now on ([#475](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/475))

### Documentation

- The work-in-progress notice lifted: the main part is done, and what is left arrives as updates ([#461](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/461))
- README: two roads onto an appliance - the image for most people, the files for experts ([#462](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/462))
- The status board: integration done, the notice lifted, the rest completed as updates ([#463](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/463))
- docs: the XGS 136's way in before the ports - the USB adapter, and others whose chip FreeBSD names ([#464](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/464))
- docs: CN8 is the expansion bay's connector; the empty socket beside it is Mini PCIe, not M.2 ([#465](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/465))

## 0.1.0-alpha.1 - 2026-10-18

The first release: everything merged until this day, as one version an appliance can be updated to
and back from. Nothing here is advised for a firewall carrying real traffic - ~~read the notice at the
top of the README first~~ read the README's "Getting it onto an appliance" first (the work-in-progress notice
was lifted on 2026-10-18). What each appliance has and lacks, side by side:
[docs/families/parity.md](docs/families/parity.md).

### Improvements and additions

- XGS 3300 (OCTEON TX, `octep`): all twelve front ports and an expansion module's as FreeBSD interfaces, named as the chassis names them; a receive interrupt per ring and seven transmit rings
- XGS 3300: pf's connections forwarded by the coprocessor - IPv4 with its translation, and IPv6 - in a table the size the board states, 2,000,000, written on the high-priority ring the board asks for; a connection handed back is revived in place
- XGS 3300: IPsec in the coprocessor's engine under the kernel's own offload contract - AES-GCM, AES-CBC with an HMAC, NAT traversal, IPv6 inside and out, replay windows to 4,096, outbound extended sequence numbers - and tunnel connections in the flow table
- XGS 3300: MTU 72 to 9,000 per port and jumbo frames on the switch chip; the board's sensors, the front panel, the identify light and the hardware watchdog
- XGS 136 (ARMADA, `npuep`): all fourteen front ports; pf's connections forwarded by the coprocessor, IPv4 with its translation, in a table the size the board states, 1,500,000; IPv6 flows built; four transmit queues; IPv6 neighbours found on a routed port
- XGS 136: IPsec in the coprocessor's engine - AES-GCM, AES-CBC with an HMAC, NAT traversal, replay windows to 4,096, fragmentation before the envelope; MTU 9,000
- The plugin: one section of the menu - Overview with the board's own limits, Settings, Ports, Transceivers, IPsec, Offloaded Flows, Updates, Problem Reports, Log File - three dashboard widgets, and every string in Arabic
- The plugin: the front ports assigned at the first boot by the names on the chassis; boot hooks that never stop a boot; the driver rebuilt for every kernel OPNsense installs
- Updates follow releases from this one on, not every commit merged
- Each page the plugin adds ends with a credit line; OPNsense's own footer is left as it is

### Documentation

- A guide to what works, how it works and what it cannot do; a page per family and per driver; every measurement with how it was taken and a photograph of the run; a dated page for every finding
- Every page dated with its last review, a catalogue of them all, and a monthly check that keeps the pages that are due in one issue
