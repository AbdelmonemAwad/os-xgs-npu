<!-- reviewed: 2026-11-08 -->
# The pages, one by one

To learn how one of them is used, step by step, read the [user guide](../manual/README.md). This page shows
them all, and says what each is for.

Every page this project and its plugins add to OPNsense; those there on 2026-11-08 photographed that
day on a real appliance - the second XGS 3300, with its 4x10G expansion module and vendor version
22's software on its coprocessor (build 22.0.2.546), running os-xgs-npu v0.1.0-alpha.15.2 on
OPNsense 26.7 - full screen, in the dark theme, in English and in Arabic. The English photographs
come first; each page's Arabic ones are under them. Nothing was staged: the figures are that
appliance's at that moment.

The thirteen plugins that joined the family after that sitting - rows 22 to 34, os-trafficpriority
to os-clientless - are described without photographs: their pages have not been photographed yet,
and each section says so where its photographs will be. They are to be taken, in English and in
Arabic, at the next sitting.

Four older photographs were kept, each named where it is shown: the question a new install asks on
XGS: Overview, in English and in Arabic; the XGS 136's Power over Ethernet tab; and the Plugins tab
with a plugin removed.

Before each photograph, and only in it, a few values were masked: hardware addresses, serial
numbers, public addresses and IPv6 prefixes, and the owner's domain. Private lab addresses were left
as they are; they are the bench's, in [the measurements](../measurements/) as well.

How they were taken: the page opened in a browser window on the PC, the values masked in the page,
then the window photographed by `PrintWindow` and cut to the page - the way every measurement here is
photographed. All of them, with every other image in the repository, are listed in
[docs/images/README.md](../images/README.md).

| | page | where | what it is for |
|---|---|---|---|
| 0 | [Lobby: Dashboard](#lobby-dashboard) | OPNsense's own | the first page after logging in, with the appliance on it |
| 1 | [XGS: Overview](#xgs-overview) | XGS | the coprocessor, the front panel and the board's tables at a glance |
| 2 | [XGS: Settings](#xgs-settings) | XGS | every setting of the project, in four tabs |
| 3 | [XGS: Ports](#xgs-ports) | XGS | every front port: what it is assigned as, its link, its MTU |
| 4 | [XGS: Transceivers](#xgs-transceivers) | XGS | the modules in the cages and what they report |
| 5 | [XGS: IPsec](#xgs-ipsec) | XGS | the associations in the coprocessor's crypto engine |
| 6 | [XGS: Offloaded Flows](#xgs-offloaded-flows) | XGS | the connections the coprocessor forwards itself |
| 7 | [XGS: Updates](#xgs-updates) | XGS | the project's releases, installed from the page |
| 8 | [XGS: Problem Reports](#xgs-problem-reports) | XGS | what goes wrong, cleaned and filed as an issue |
| 8a | [XGS: Certificate Import](#xgs-certificate-import) | XGS | a certificate file in DER, PKCS#7 or PKCS#12 read into System: Trust |
| 9 | [XGS: Log File](#xgs-log-file) | XGS | the project's own log |
| 9a | [XGS: Coprocessor Console](#xgs-coprocessor-console) | XGS | what the coprocessor wrote on its console, kept from every boot |
| 9b | [XGS: Coprocessor Log](#xgs-coprocessor-log) | XGS | the coprocessor's own log, sent to the host as it is written |
| 9c | [XGS: About](#xgs-about) | XGS | the project, its author, its links and addresses, the disclaimer |
| 9d | [XGS: Boot Records](#xgs-boot-records) | XGS | each boot as the boot screen drew it, and every line of it, kept |
| 10 | [XGS: Network Report](#xgs-network-report) | os-netreport | a report of the network by mail, on a schedule |
| 11 | [XGS: Fan Control](#xgs-fan-control) | os-fanctl | temperatures and fans |
| 12 | [XGS: Front Panel](#xgs-front-panel) | os-frontpanel | the LCD and the keys beside it |
| 13 | [XGS: Link Health](#xgs-link-health) | os-linkhealth | a verdict on every port from its error counters |
| 14 | [XGS: Hardware Watchdog](#xgs-hardware-watchdog) | os-watchdog | the host's hardware watchdog, and why it last reset |
| 15 | [XGS: Kernel Follower](#xgs-kernel-follower) | os-kernelfollow | kernel modules rebuilt for the kernel the next boot takes |
| 16 | [XGS: Block Lists](#xgs-block-lists) | os-blocklists | address, DNS, country and JA4 block lists |
| 17 | [XGS: Port Guard](#xgs-port-guard) | os-portguard | devices blocked by their MAC address |
| 18 | [XGS: Fallback Crypto](#xgs-fallback-crypto) | os-fallbackcrypto | which crypto driver encrypts IPsec on the host |
| 22 | [XGS: Traffic Priority](#xgs-traffic-priority) | os-trafficpriority | chosen traffic marked with a DSCP, and the switch's queues |
| 23 | [XGS: Application Control](#xgs-application-control) | os-appcontrol | each connection's application, its tables, and what is blocked |
| 24 | [XGS: User Identity](#xgs-user-identity) | os-useridentity | who is behind an address, as tables per group and per user |
| 25 | [XGS: Quotas](#xgs-quotas) | os-quota | time and volume quotas, and a block at the limit |
| 26 | [XGS: Configuration Audit](#xgs-configuration-audit) | os-configaudit | the configuration checked, with a score |
| 27 | [XGS: Who Is Online](#xgs-who-is-online) | os-whoisonline | everyone connected, in one table |
| 28 | [XGS: File Types](#xgs-file-types) | os-filetypes | file types allowed, logged or blocked through Suricata |
| 29 | [XGS: Hotspot Policy](#xgs-hotspot-policy) | os-hotspotpolicy | each captive portal zone's destinations, speeds and inspection |
| 30 | [XGS: Web Application Firewall](#xgs-web-application-firewall) | os-modsecurity | ModSecurity in front of the sites published |
| 31 | [XGS: OpenWISP](#xgs-openwisp) | os-openwisp | the access points of an OpenWISP server |
| 32 | [XGS: PIM Multicast](#xgs-pim-multicast) | os-pimd | multicast routing with pimd |
| 33 | [XGS: sFlow](#xgs-sflow) | os-sflow | the interfaces' counters sent as sFlow |
| 34 | [XGS: Clientless Access](#xgs-clientless-access) | os-clientless | Apache Guacamole from a browser, for one group |
| 20 | [The image builder](#the-image-builder) | its own site | where an install starts |

## Lobby: Dashboard

![Lobby: Dashboard on the second XGS 3300, in English: the system information, memory and disk, the gateways, a picture of the appliance, the firewall's rules, the interface statistics, the traffic graph and the Fan Control widget with both fans and the NPU die](../images/screens/en/00-lobby-dashboard.png)

OPNsense's own dashboard. The picture of the appliance - the XGS 3300 with its expansion module here -
is a photograph added to that appliance's dashboard in OPNsense's own **Picture** widget; neither the
image, the theme ([os-theme-xgs](https://github.com/AbdelmonemAwad/os-theme-xgs)) nor this project puts
it there. **Fan Control** is os-fanctl's widget, with the fans and every temperature the board gives, the
coprocessor's among them. The dashboard also takes **XGS Offloaded Flows**, a widget of this project,
from its widget list.

<details markdown="1"><summary>The same page in Arabic</summary>

![Lobby: Dashboard on the second XGS 3300, in Arabic](../images/screens/ar/00-lobby-dashboard.png)

</details>

## XGS: Overview

![XGS: Overview's Status tab on the second XGS 3300, in English: the front panel, then seven cards - the coprocessor attached with its link up, fan 0 under speed in amber, hardware offloading on, two associations, 7 of 16 front ports with a link, the switch chip's jumbo frames, the last restart a power on - and the coprocessor link, its own Linux at a load of 18 on 20 cores, its fast path answering](../images/screens/en/01-xgs-overview.png)

The first page of the **XGS** section. At the top, the front panel drawn in the chassis's order - the
two cages, Port1 to Port8, two more cages, the expansion module's A4 to A1 - each with its link as a
light, and its name, assignment, medium and MAC address when the pointer rests on it. Then a card each for the coprocessor and its link, hardware offloading, the fast path's share of
the frames that arrived on the front ports since the driver started, the IPsec engine, the
front ports, the switch chip, and the cause of the last restart as the chipset recorded it. While
**Hardware offloading** or **Accelerate connections automatically** is off - both are on in a new
install since 2026-11-14, and an appliance installed before keeps what it saved - a notice above the cards says that every connection runs on the firewall itself, and links to the
Acceleration tab of XGS: Settings, where the two are. Under them
**Coprocessor link** - with, since 2026-10-20, the coprocessor's own Linux: how long it has been up,
its load on its cores and its memory, read every five minutes by `scripts/xgs/health.py` (on the
second XGS 3300 that day: twenty cores at a load of 19, which its fast path keeps busy, and 163 of
3,165 MB available; on the XGS 136 four cores at 3.2 and 1,544 MB available) - **This board's limits** - the connections and next hops the board holds, with a
bar of how much of each is in use - then **The fast path, and what stayed with this firewall**: the
frames the coprocessor forwarded itself, the frames it handed the firewall, and each count the driver
keeps of why the flow maker left a connection with the firewall (a port in netmap mode, which the
Intrusion Detection in IPS mode or Zenarmor reads, a firewall rule with Divert-to, Never offloaded, IPv6 that
pf translates, a connection it translates at both ends, a full table and the others its driver has),
each with the counter it reads - and the control facility. **Datapath counters**, **Coprocessor**
and **Technical details** are its other tabs. In the photograph two associations are in the
engine, and fan 0 is under speed, which the Appliance health card shows in amber.
The IPsec engine card words its count in each language's plural: "1 association", "2 associations",
and in Arabic each of its six forms. Read on the second XGS 3300 on 2026-11-29 and 2026-11-30 UTC, with the
tunnel to the XGS 136 up and two associations held, in English and in Arabic, and for the counts 0 to 3, 10,
11, 99, 100 to 103 and 111; not run on the XGS 136 and not photographed yet.

Since 2026-10-28 an **Appliance health** card, beside the coprocessor's, and rows of that name under
**Coprocessor link**: the board's own readings, which until then no XGS page showed. On the XGS 3300,
from its CPLD (`tools/sensors/xgs3300-sensors`): the coprocessor's and the inlet's temperatures, both
fans with their under-speed flags, both power supplies, the reset button and the CPLD's version, and
the coprocessor's memory where its module has a sensor; on board 201 (XGS 126, 136) the coprocessor
as its driver holds it, the fan as os-fanctl last read it, and the board controller's reset flag;
the host's processor on both. The card says Normal, or the first thing wrong - the internal supply
not good, in red; a fan under speed, in amber. Read on 2026-10-28: the first XGS 3300 at 28.0 C
inlet, fans at 7,200 rpm, internal supply good, external not good or absent (it has one supply);
the second with its memory module at 48.9 C; the XGS 136's fan at 5,192 rpm. Since the same evening, on
the XGS 3300, also the port chips: the switch, the SFP+ cages' PHY and the expansion module's PHY
where one is fitted ([the sensors' finding](../findings/the-sensors-answer-on-the-host-bus.md)).

Where the system is on an eMMC - an XGS 87 installed onto its own - rows of their own, **System
disk**, under Appliance health: the card, its eMMC version and its size, **Estimated life used** for
its two types of memory with a bar, and **Reserved blocks**, as the card estimates them itself, read
from its EXT_CSD at each refresh; over 80 % used or the reserved blocks at their warning in amber,
beyond the estimated life or urgent in red, and said at the top of the page as well. A last row lists
the settings of OPNsense's own that would write less to the card and differ on the appliance - the
`/var/log` and `/tmp` RAM disks, the swap file, Reporting: Health's graphs, NetFlow's local capture,
and while `/var/log` is in memory a remote logging target and the preserved log files - each with a
link to its page, and nothing on XGS: Overview changes them
([the system on an eMMC](writes-to-the-emmc.md)). Not run on an XGS 87 yet; where the system is on a
USB disk or an SSD, none of this is shown.

Since 2026-10-25 a **Coprocessor** tab describes the coprocessor itself, read on it by
`scripts/xgs/coprocessor.py` when the tab's **Read now** is pressed and kept until the next read. At
its top, as on the Status tab, a card each for its vendor build, its chip, the copy of its system it runs
with what the other holds, its eMMC, its persistent partition and its boot firmware; under them:

- **its software**: the vendor build its system carries (`/etc/sfversion`: 21.0.0.169 on the XGS 136,
  22.0.2.546 on the second XGS 3300, 23.0.0.329 on the first), beside the generation the driver
  found from the command numbering; its Linux and its system; and its boot firmware - U-Boot, the
  ARM Trusted Firmware, the DDR PHY's - from its console at its last boot, which the XGS 3300's
  starts with the host before the console is kept, so there the ARM Trusted Firmware is read from
  its flash and U-Boot is not read; since 2026-10-28 also when U-Boot was built and, on the XGS
  3300, when its boot image was built (#859) - two appliances on one vendor version can carry
  different builds: the first XGS 3300's, U-Boot of 22 Nov 2024 and boot image of 2024-11-22;
  since 2026-10-29 the **fast path build**, the build the coprocessor's fast path carries - eight hex
  digits and a kind, read out of the running fast path through `/proc`: `1cacb7d1` on the XGS 136
  (vendor version 21), `51f76d3b` on the second XGS 3300 (22), `3f430ea4` on the first (23), each
  `PROD` - read again at every boot (start hook `73-xgs-coprocessor`), and carried by the problem
  reports; and **U-Boot and system SDK**: whether the U-Boot in the coprocessor's flash and each
  system copy come from one SDK - U-Boot's version ends in the SDK it was built from, and so does a
  copy's kernel, the running one's and the other's as its modules directory names it once the closed
  copies are read. All three appliances here: `10.22.03`, the same. A copy from another SDK is named,
  and the problem reports say so;
- **its chips**: this host's processor, the coprocessor with its cores and memory, and on the models
  run here the switch, the PHYs and the CPLD, each with where its name comes from;
- **its flash** - the boot firmware and the U-Boot environment - and **its eMMC**: the device, its
  maker, and each partition with what it is. Four on both families: a Linux of the board maker with
  no vendor build, two copies of the system - the one running, read-only, and the other, the one an
  update writes, which holds the build before it (the first XGS 3300 runs 23.0.0.329 from copy A
  while copy B still holds 22.0.2.546) - and a small persistent partition, read-write.
  **Look inside the closed partitions** opens each partition nothing has mounted, read-only and for
  a moment, for its build and what its `/boot` holds.

Nothing on the tab changes the coprocessor, and it says why: which copy it starts is set in its
U-Boot environment, which nothing in this project writes; restarting it on its own stops every front
port until it is taken up again - an XGS 3300's host stays up through such a reset since 0.1.0-alpha.14
([1030](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1030)), and the cases not tried yet are in
[768](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/768); and a write to its flash or eMMC can
leave it unable to start.

Also since 2026-10-25: two more cards on that tab, the coprocessor's own **Watchdog** (sbsa-gwdt on
both families, and how often it is fed) and its **Memory errors** - the corrected and uncorrected
counts of its EDAC controllers, nineteen on the XGS 3300 and none on the XGS 136 (discovery 24); the
**Datapath counters** tab has the coprocessor's **Fast-path counters** under the driver's, named for its
software, read when the tab opens, with a **Clear** behind the settings privilege that zeroes them
(discovery 13); and on an ARMADA board **Technical details** says whether the coprocessor's PCIe
relaxed ordering and no-snoop are off, as the driver leaves them (#748).

![XGS: Overview's Coprocessor tab on the second XGS 3300: eight cards - vendor build 22.0.2.546, the CN8365 with 20 cores and 3.09 GB, copy A running with the other copy holding 22.0.2.546, the Micron eMMC of 3.64 GB, the persistent partition, U-Boot 2019.10, the watchdog fed every 5 s, no memory errors - then the software: fast path build 51f76d3b, generation 22, U-Boot and system SDK 10.22.03, the same](../images/screens/en/01b-xgs-overview-coprocessor.png)

![XGS: Overview's Datapath counters tab on the second XGS 3300: the driver's nine counters, then the coprocessor's fast-path counters, with Read now and Clear](../images/screens/en/01c-xgs-overview-fast-path.png)

![XGS: Overview's Technical details tab on the second XGS 3300: the rings, the host's and the target's status, writes permitted 0, fw_cfg and fw_rev, the last restart as the chipset recorded it - 0x00000800, no published meaning - and a note that fw_cfg is write-only on this coprocessor](../images/screens/en/01d-xgs-overview-details.png)

Since 2026-10-23 the page asks one question above the panel, once, until it is answered: nothing
leaves the appliance unless its owner chooses, so its problem reports wait for their Send and it is
not counted - **Send reports and count this appliance** or **Keep everything here**, with the
model's tested status beside it ([the problem reports](../problem-reports.md#the-owner-decides)).

![XGS: Overview on the second XGS 3300 as a new install shows it: the question above the panel - nothing leaves this appliance unless you choose, the XGS 3300 a model the project is built and measured on, "Help it get better", and the two answers](../images/screens/en/01-xgs-overview-question.png)

<details markdown="1"><summary>The question in Arabic</summary>

![XGS: Overview on the second XGS 3300 in Arabic, the question above the panel, right to left](../images/screens/ar/01-xgs-overview-question.png)

</details>

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Overview's Status tab on the second XGS 3300, in Arabic](../images/screens/ar/01-xgs-overview.png)

![XGS: Overview's Coprocessor tab on the second XGS 3300, in Arabic](../images/screens/ar/01b-xgs-overview-coprocessor.png)

![XGS: Overview's Datapath counters tab on the second XGS 3300, in Arabic](../images/screens/ar/01c-xgs-overview-fast-path.png)

![XGS: Overview's Technical details tab on the second XGS 3300, in Arabic](../images/screens/ar/01d-xgs-overview-details.png)

</details>

## XGS: Settings

![XGS: Settings on the second XGS 3300, in English: the Acceleration tab - offloading and IPsec on in the coprocessor now, hardware offloading, the flow maker and both counts on, copies for packet capture off, Never offloaded empty, and the Captive Portal clients](../images/screens/en/02-xgs-settings.png)

Every setting the project has, and only those this appliance has, in four tabs since 2026-10-23 -
**Acceleration**, **Security**, **IPsec** and **Hardware** - as the page had grown long; **Apply** on
any of them saves them all, and a setting refused opens its tab. On **Acceleration**, **Status**
reads back what the coprocessor is doing now, which can differ from the page until the next boot;
then hardware offloading, the flow maker that hands settled connections to the coprocessor on its
own, and **Never offloaded** - addresses, networks and ports whose connections always stay with the
firewall. **IPsec** puts the associations in the coprocessor's engine. **Hardware** has the flow
table and the transmit queues, the switch chip, then each under a heading of its own what is of the
**Host** (its watchdog), of the **Coprocessor** (what is done when its fast path stops, the alert for
errors in its memory) and of the **WAN** (the daily PPPoE reconnection and the two alerts below), and
assigning the ports again; on the XGS 136, the receive path too. **Full help** shows the text under each setting, as on
the Security tab below; **advanced mode** shows the rest. Since 2026-10-23 **Cut in hardware**, on
by default, has both cuts on the **Security** tab drop a connection on the coprocessor itself first
and keep it there while its sender goes on ([measured](../measurements/verdict-2026-10-23.md)).
**Inspect, then hardware**, on in a new install since 2026-11-14 and doing nothing while the Intrusion Detection is off, has OPNsense's Intrusion Detection in IPS mode inspect
each new connection in hardware until it has let its first megabyte through, and the coprocessor
carry the rest; it needs one reboot
([measured](../measurements/inspect-2026-10-23.md#the-setting-and-the-intrusion-detection-service)).
Since 2026-11-15 **Inspection threads per port** on the same tab, empty by default, gives each port the
Intrusion Detection reads in IPS mode that many netmap rings and Suricata a thread for each, a connection kept
with one ([measured](../measurements/ips-threads-2026-11-15.md)).
Since 2026-11-15 the tabs have eight more ([measured](../measurements/settings-batch-2026-11-15.md)). On
**Acceleration**, **Never offloaded: a rule's tag**: a tag a firewall rule sets, and a connection any of whose
states carries it stays with the firewall. On **Security**, **Router advertisements only from allowed senders**,
on the interfaces chosen and from the link-local addresses listed under it, and **Ready-made service aliases**,
off by default: thirteen port aliases for rules, XGS_WEB to XGS_VPN. On **IPsec**, a **random margin off rekey
times**, so tunnels made together do not rekey together, and **IPComp** for the children chosen, never while
IPsec is in the coprocessor's engine. On **Hardware**, **PPPoE: reconnect every day at** a time of your choosing,
and two alerts through os-netreport - a monitored gateway's **jitter** over a limit, and a **TCP probe** that fails
three times in a row - which decide nothing: whether a gateway is up stays with OPNsense's own monitoring. System:
Access has five privileges named "Read only: " and a page - Firewall: Aliases, Firewall: Rules [new], System:
Trust: Certificates, VPN: IPsec: Connections and XGS: Settings - each reaching its page and what it reads with,
not what it saves with.
On **Security**, under **Drop when the inspection stops** - which is about a Suricata that is not reading -
**Suricata at its own limits** shows what a running Suricata does when one of its own limits is reached: its
exception policy, read from suricata.yaml and the conf.d files its include list names, in the order Suricata
reads them, the master switch and each limit set apart from it, every value with what it does in words.
This plugin sets none of them.
Read on the second XGS 3300 on 2026-11-29 and 2026-11-30 UTC, saving nothing: the master switch and the two
limits OPNsense's files set apart, all `ignore`, the same three values `suricata --dump-config` (Suricata
8.0.8) gave on the same files. On copies with two files setting the same limit and a third left out of the
include list, all six values matched it. Not run on the XGS 136 and not photographed yet.
Since 2026-10-19 that tab has **Cut open connections when listed**: block lists whose additions cut
the connections already open ([measured](../measurements/lists-cut-2026-10-19.md)), and **Cut
connections by TLS fingerprint**: JA4 fingerprints whose connections are cut, read from the
Intrusion Detection's log ([measured](../measurements/ja4-cut-2026-10-19.md)). And on both
appliances, **Count hardware traffic in pf** and **Count hardware traffic on the interfaces**, on
**Acceleration** and on by default: what the coprocessor forwards, which pf and the interfaces never
see, added to pf's states and rules and to the interfaces' counters, so the Sessions page and the
traffic graphs show it ([measured](../measurements/hw-counters-2026-10-19.md); on the XGS 136,
[measured](../measurements/xgs136-counts-2026-10-19.md#the-reader-measured)). Since 2026-10-25 the same tab
has **Copies for packet capture**, off by default: the coprocessor sends a copy of every frame it
forwards, shown to the packet capture on the port it crossed, so a connection in hardware can be
watched with tcpdump or Interfaces: Diagnostics: Packet Capture
([measured](../measurements/mirror-2026-10-25.md)). On the XGS 2100 to 3300 a connection whose packets may
have to be split into fragments passes through the firewall meanwhile
([which ones, and why](installing.md#in-the-web-interface)). Below the two cuts,
**Watch for unusual traffic** reports a scan, a sweep, or a host far beyond its own normal in the
XGS log, and blocks nothing ([measured](../measurements/anomaly-2026-10-19.md)).

![XGS: Settings on the second XGS 3300, the Security tab with full help: Cut open connections when listed, with no list chosen, Cut connections by TLS fingerprint, and Cut in hardware, on](../images/screens/en/02b-xgs-settings-security.png)

![XGS: Settings on the second XGS 3300, the IPsec tab: IPsec in the coprocessor's engine and outbound tunnel flows forwarded by the coprocessor, both on](../images/screens/en/02d-xgs-settings-ipsec.png)

![XGS: Settings on the second XGS 3300, the Hardware tab: the flow table's size, jumbo frames on the switch ports and the hardware watchdog on, what is done when the fast path stops, and assigning the ports again](../images/screens/en/02c-xgs-settings-hardware.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Settings on the second XGS 3300, in Arabic: the Acceleration tab](../images/screens/ar/02-xgs-settings.png)

![XGS: Settings on the second XGS 3300, the Security tab with full help, in Arabic](../images/screens/ar/02b-xgs-settings-security.png)

![XGS: Settings on the second XGS 3300, the IPsec tab, in Arabic](../images/screens/ar/02d-xgs-settings-ipsec.png)

![XGS: Settings on the second XGS 3300, the Hardware tab, in Arabic](../images/screens/ar/02c-xgs-settings-hardware.png)

</details>

### Being told when the fast path stops (Monit)

Every frame through the front ports goes through the coprocessor's fast path, and the driver checks
every five seconds that it still answers. **When the fast path stops**, on the Hardware tab, says what
the appliance does about it, and about front ports none of which works although it does answer. To be told
as well - by email, or however Monit is set to alert - use
OPNsense's own Monit with the plugin's script `/usr/local/opnsense/scripts/xgs/fastpath-monit.sh`. The
script only reads; it prints one line, such as `fast path heartbeat alive (octep), last answer 912 ms ago`,
and exits 0 while the fast path answers, 1 when it does not. It works on both families, except on an
OCTEON TX coprocessor of vendor version 21: that fast path has no answer to the heartbeat, so since
0.2.0-alpha.4.1 the driver does not ask it, and a stop of that fast path is not seen this way
([the heartbeat's measurement](../measurements/heartbeat-2026-10-22.md)). There, once the driver has
read the vendor version from the coprocessor, the script says
`fast path heartbeat not asked (octep): vendor version 21 has no answer to it; a stop of this fast path is not seen this way`
and exits 0, so Monit sends no alert for it; it still exits 1 once the driver has taken the coprocessor
as gone. XGS: Overview shows that heartbeat as not asked, and its Coprocessor tab the vendor version
the driver found, as **Detected generation**. The ARMADA family is asked on vendor version 21 too, the
XGS 136 among it: there the answer is the beat taken off the host's queue.

With a full disk the appliance is not restarted for a fast path that has stopped, for OPNsense comes up without its
network then. A recovery is given room, and where there is none to be had it waits until there is
([what is done then](../octep/appliance-defaults.md)).

1. **Services: Monit: Settings**, **General Settings**: tick **Enable Monit**, and on **Alert Settings**
   add where alerts go (your mail address), if that is not done yet. Apply.
2. **Service Tests Settings**, **+**: **Name** `FastPathHeartbeat`, **Condition** `status != 0`,
   **Action** `Alert`; its type is Custom, the default. Save.
3. **Service Settings**, **+**: **Name** `xgs_fastpath`, **Type** `Custom`, **Path**
   `/usr/local/opnsense/scripts/xgs/fastpath-monit.sh`, **Tests** `FastPathHeartbeat`. Save, then Apply.

**Services: Monit: Status** then shows the service and the script's last line. With a Monit that looks
every 5 seconds an alert comes about half a minute after the fast path stops, and a second one when it
answers again: measured on an XGS 3300 on 2026-11-12, with the fast path stopped on purpose for 45
seconds, the alert came 24 seconds after the stop and cleared when it came back. OPNsense's own looks
every 120 seconds (**Polling Interval**, on **General Settings**), and Monit reads what a program answered
at the look after the one that started it: there an alert comes later.

After each boot the script exits 1 until the fast path has answered for the first time; on an OCTEON TX
coprocessor of vendor version 21, until the driver has read that version. It says that this host has no
heartbeat until the driver is there, then `off`, and `waiting` for the moment between the first beat and
its answer. Monit sends no alert for it, because the boot waits for the coprocessor before OPNsense
starts Monit. Measured on 2026-12-29 with OPNsense's own settings (26.7.11), the script asked every five
seconds; in seconds after the boot:

| | the script exits 0 | Monit starts | Monit's first look, after its **Start Delay** of 120 seconds |
|---|---|---|---|
| second XGS 3300, vendor version 22 | 105 | 123 | 243 |
| XGS 136, vendor version 21 | 45 | 70 | 190 |

To be told only of a stop that lasts, set the test's condition to `status != 0 for 3 cycles` instead.

## XGS: Ports

![XGS: Ports on the second XGS 3300, in English: 7 of 16 front ports with a link, 16 assigned, the expansion module AMDA0207-0001 in bay A, the switch chip in its jumbo-frame mode, then each port with its link, assignment, address, MAC address, speed, MTU, bridge and device](../images/screens/en/03-xgs-ports.png)

Every front port by the name on the chassis, with its link, what OPNsense has it assigned as, its
address, its MAC address (since 2026-10-24), speed, media, MTU, the bridge
it is a member of and its device name. The cards count the
ports with a link and the ones assigned, name the expansion module in its bay, and say whether the
switch chip is in its jumbo-frame mode - on the XGS 136 since 2026-10-24, that its limit follows each
port's MTU. Since 2026-10-23 the page is in three tabs: **Ports**, **Power
over Ethernet** and **Counters**.

Since 2026-10-31, a warning above the ports when two interfaces share a subnet - a DHCP address
counts: which one holds the subnet's route, and which answers nothing from it. The one applied last
loses the route, cable in or not ([measured](../measurements/subnets-check-2026-10-31.md)); the fix is a
subnet of its own for each interface, or the address taken off the one not in use; several ports in one
network are made one bridge, the address on the bridge and none on its members, as LAN is
([OPNsense's LAN bridge how-to](https://docs.opnsense.org/manual/how-tos/lan_bridge.html)).

And in red, when the management port is mixed with the coprocessor's ports - in their bridge, or in
a subnet they use: MGMT reaches the host's CPU on its own, and the coprocessor's ports only through
the coprocessor, so it is kept on a subnet of its own.

On an appliance with Power over Ethernet - labels 11 and 12 of the XGS 136 - its tab shows each PoE
port as its controller reads it when the page opens, with **Switch off**, **Switch
on** and **Power cycle**. A port switched off stays off after a reboot; switching needs the XGS:
Settings privilege ([measured](../measurements/poe-136-2026-10-20.md)). Since 2026-10-29 each port also
has **Limit to 15.4 W** (IEEE 802.3af) or **Allow 30 W** (802.3at); the limit stays after a reboot,
and a device on the port restarts when it changes, the page reading the port again once it has
([measured](../measurements/poe-136-2026-10-29.md#the-power-limit)). Elsewhere the tab says it is not
available.

![XGS: Ports on the XGS 136, its Power over Ethernet section: port 11 on with no device, port 12 switched off, each with Switch off or on and Power cycle](../images/screens/en/03b-xgs-ports-poe.png)

**Errors and drops on the ports**, on the **Counters** tab: for Port1 to Port8 and the two cages beside them, what
the switch chip itself counted - frames received and sent, frames received with a bad checksum, too
short or too long, frames dropped on arrival, errors sending - with what moved since the reading
before; on an XGS 3300 also F1, F2 and the module's ports, from the coprocessor's own MACs. None of
those frames reaches the host, so no other counter has them. Read every five minutes, and with **Read
now** ([measured](../measurements/port-errors-136-2026-10-20.md)). **Not on the
XGS 136** since 2026-10-20: reading its switch made the coprocessor's network agent report linked
ports down ([#639](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/639)), so the section says it is
not available there.

![XGS: Ports' Counters tab on the second XGS 3300: errors and drops on Port1 to Port8, F1 to F4 and A1 to A4 - frames and bytes received and sent, Port8 with 4 frames too long and F1 with 117 received in error, every other count at 0](../images/screens/en/03c-xgs-ports-counters.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Ports on the second XGS 3300, in Arabic](../images/screens/ar/03-xgs-ports.png)

![XGS: Ports' Counters tab on the second XGS 3300, in Arabic](../images/screens/ar/03c-xgs-ports-counters.png)

</details>

## XGS: Transceivers

![XGS: Transceivers on the second XGS 3300, in English: modules in 6 of 8 cages, all 6 reporting their diagnostics, the warmest F1 at 65.9 C, A3 receiving no light and F3 -26.99 dBm, both in red](../images/screens/en/04-xgs-transceivers.png)

The module in each cage, beside the cage's port MAC address (since 2026-10-24), read on the
coprocessor every five minutes from the module's own memory - and, since 2026-10-31, within a minute
of a cage's link changing, so a far end that restarted no longer leaves "no light" there for five
minutes after its light is back: what it is, and where it reports them
its temperature, supply voltage, laser bias and the light it
sends and receives. A received light below -11.1 dBm, the weakest a 10GBASE-SR receiver is meant to
accept, is red - A3 here receives none. The cards name the warmest module and the
weakest light. The MAC addresses are masked in this photograph.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Transceivers on the second XGS 3300, in Arabic](../images/screens/ar/04-xgs-transceivers.png)

</details>

## XGS: IPsec

![XGS: IPsec on the second XGS 3300, in English: the engine on, two associations - one to encrypt, one to decrypt - 20 installed since this boot and 300 offers not taken](../images/screens/en/05-xgs-ipsec.png)

What the coprocessor's crypto engine holds now: whether the engine is in use, the associations in it,
those installed since the boot and the offers it declined. The tunnels themselves are configured
where they always are, under **VPN: IPsec**; whether their associations go to the engine is set on
**Settings**. Photographed with the tunnel to the XGS 136 up: the engine on, an association each
way. **Associations in the engine** lists them - direction, SPI,
the tunnel's two ends, the port, the replay window and the handle - and **Counters** shows the
engine's work: frames decrypted on arrival (`rx_done`), frames encrypted on the way out
(`tx_encrypt`), and the connections made through the tunnel. Each counter is named by what it
counts, in the language of the page, with its sysctl name beside it in smaller type, so a name in these
pages or in a log can still be found. A counter of a driver newer than the page is named by the driver's
own description, as `sysctl -d` prints it, and one without a description by its name alone. Since 2026-10-25 a **Counted** column
gives each association's counts as the kernel keeps them - what its byte and packet lifetimes run
on - and, in grey, the packets of them the coprocessor carried and the driver reported (#761, #774).

![XGS: IPsec, Associations in the engine on the second XGS 3300: one association each way through the tunnel to the XGS 136, on oxp9, each counted at 0 KB and 0 packets](../images/screens/en/05b-xgs-ipsec-associations.png)

![XGS: IPsec, Counters on the second XGS 3300: the twelve counters not at zero - 20 associations installed, 300 refused, 18 removed, 13 frames decrypted on arrival (rx_done) and 11 encrypted on the way out (tx_encrypt)](../images/screens/en/05c-xgs-ipsec-counters.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: IPsec on the second XGS 3300, in Arabic](../images/screens/ar/05-xgs-ipsec.png)

![XGS: IPsec, Associations in the engine on the second XGS 3300, in Arabic](../images/screens/ar/05b-xgs-ipsec-associations.png)

![XGS: IPsec, Counters on the second XGS 3300, in Arabic](../images/screens/ar/05c-xgs-ipsec-counters.png)

</details>

## XGS: Offloaded Flows

![XGS: Offloaded Flows on the second XGS 3300, in English: no connection in hardware of the 2,000,000 the table holds, the flow maker on, 18 taken back since the driver loaded, and the table empty](../images/screens/en/06-xgs-offloaded-flows.png)

The connections the coprocessor forwards itself, one row each, with **Return to host** on every row
to hand one back to the firewall. The cards count the table against the board's size, the IPv6 ones,
those with their IPsec association in hardware, those taken back, and those kept with the host - by
hand or by the never-offloaded list. Photographed with no connection in hardware, so the table is
empty and the page says so. Since 2026-10-19 the XGS 3300's rows also have **Counted
in hardware** - the bytes the coprocessor counted each way, from the opener and back to it, with
**Packets in hardware** among the hidden columns - read from the counts the coprocessor sends about
once a second ([measured](../measurements/hw-counters-2026-10-19.md)); a connection the coprocessor has not yet named in a
message says **not counted yet**. It is the coprocessor's share of the connection, not its whole:
what the host forwarded before the connection went to hardware, and while it was given back, is in
pf's state for it, and with **Count hardware traffic in pf** on, this share is added to that state,
so pf's counts are the whole. Measured on 2026-12-02 against what arrived at the far end, the share
was 5.18 % short of the whole on the XGS 3300 and 15.29 % on the XGS 136, while pf's counts were
exact. Since 2026-12 the driver's own line for it says `counted in hardware`.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Offloaded Flows on the second XGS 3300, in Arabic](../images/screens/ar/06-xgs-offloaded-flows.png)

</details>

## XGS: Updates

![XGS: Updates on the second XGS 3300, in English: v0.1.0-alpha.15.2 installed, up to date with the newest release, the last update installed with the driver it built already running, on the Releases channel](../images/screens/en/07-xgs-updates.png)

The project's own updates, which OPNsense's firmware page does not list: **Check for updates** asks
GitHub for the newest release, the **What changed** tab lists the releases since the one installed -
or, with nothing newer, what the installed one carries - and **Update** installs it with a progress
bar, the **Installer log** tab showing what the installer wrote; the new driver loads at the next
boot. **Channel** is **Releases** for an appliance in service, or **Test** for every change merged.
This appliance follows releases, and is up to date with the newest.

**Driver**, since 2026-11-17 (not in the photograph): whether the driver module is built for the kernel
the next boot takes - one an update of OPNsense has staged and not applied yet, or the one in
`/boot/kernel`. Under it, the kernel the module is built for, the kernel the next boot takes, and the
kernel follower's last run: what it found or did, when, why where it failed, and when it last built the
module or took it from the library. It is read from the follower's own files (`install/kernel-follow.sh` records each whole run
since that day), so it needs no other plugin. Where the follower has sent the next boot to
`/boot/kernel.old`, the row judges the module against the kernel that boot takes there - with an update
staged, the one in `/boot/kernel` now, which applying the update moves there: built for it, one kernel
behind, with the front ports up; not, and that boot refuses it unless the build kept beside it is built
for it.

Where the driver of the installed release did not work here, a second line of the row says that the driver that last
worked is in its place, since when, and links to **XGS: Problem Reports**
([If the new driver does not work](updating.md#if-the-new-driver-does-not-work)).

The row is read before a reboot only where there is time between a new kernel or driver and that
reboot: after an update of this project, which leaves the reboot to the owner; after a kernel installed
from a shell with `opnsense-update`, which asks for a reboot and does not reboot; and in a boot that fell
back to `/boot/kernel.old`. An update of OPNsense from **System: Firmware** leaves no such time. In
OPNsense 26.7.9 an update that brings a kernel puts it in `/boot/kernel` and reboots five seconds later
([update.sh](https://github.com/opnsense/core/blob/26.7.9/src/opnsense/scripts/firmware/update.sh),
`output_reboot` in
[config.sh](https://github.com/opnsense/core/blob/26.7.9/src/opnsense/scripts/firmware/config.sh)), and
an upgrade applies its staged kernel right after the upgrade hooks and reboots
([upgrade.sh](https://github.com/opnsense/core/blob/26.7.9/src/opnsense/scripts/firmware/upgrade.sh));
the firmware page says before either that the firewall will reboot. There the kernel follower's hooks do
the work - the upgrade hook builds the driver for the staged kernel, and the stop hook, first at every
orderly reboot, sends the next boot to `/boot/kernel.old` where the driver is built for that kernel and
not for the new one, then builds it for the new one, for ten minutes at most - and the row shows after
the boot what came of it.

Since 0.2.0-alpha.3 the follower first takes the module of the new kernel from the project's signed
library of prebuilt modules, and only when the library's signature, the archive's size and SHA-256,
its members and the digest of the driver sources installed on the appliance all check; otherwise it
builds the module as before. The row says where the module came from. After the run that installed it:
"took the signed prebuilt module from the library", or "rebuilt on this appliance"; after a later run,
"last installed from the library", or "last built", with the time. Until 2026-12-22 a module taken from
the library read "rebuilt" there, and "last built". A boot whose new kernel refuses the module - after a
power cut or a sudden restart, when no stop hook ran - sends the next boot to `/boot/kernel.old` and restarts
once, and the row shows it as above.

Step by step, each step photographed on the three appliances: [Updating an appliance](updating.md).

**Plugins** is the appliance plugins' own updates - every plugin of the family, the twenty-four
[Updating an appliance](updating.md#the-appliance-plugins) lists: what each has installed, its latest
release, and an **Update** for each, which runs the plugin's own updater. Nothing is installed on its
own: until 2026-10-20 each plugin took its new releases by itself once a day; since then a release is
installed from here, by hand - and since 0.1.0-alpha.8.2 an update of the project brings each plugin
to its latest release too. Since 2026-10-23 an update shows its progress as the project's own does:
a bar and its steps - queued, ask GitHub, download, unpack, install, updated - with a clock and the
installer's last line, read from what the plugin's updater leaves while it works; **Update all** takes
every release the last check offered, one plugin after the other, on one more bar; and the page follows
an update through the web GUI restart its installer makes. Once it ends the row shows the release now
installed, by name, and offers it no more - until then a plugin just updated stayed offered until the
next check. Since 2026-10-28 a finished update's bar goes ten seconds after it ends, and a failed
one's is drawn ten minutes, with its reason; until then every bar stayed ten minutes, and on a page
left open it never went.

**Where the checks ask.** GitHub's API answers sixty requests an hour from one address without a
token, and checking costs three for the project and three for each plugin: on 2026-10-20 the three
appliances of the lab, behind one address, used the hour up, and the page said "GitHub refused the
request (403): the hourly allowance for this address is used up". Since then the Status and Plugins tabs ask
npuforge.org's copy of the API first, which asks GitHub once every two minutes for every appliance,
and GitHub itself only when the site cannot answer. What is installed is still GitHub's word: an
update confirms the release's commit with GitHub's git endpoint - the list `git ls-remote` reads,
which is not the API - before it downloads anything. The project's update has done so since
2026-10-20; a plugin's update since 0.1.0-alpha.8.4, and until then it asked GitHub's API itself, two
or three requests a plugin at every update - since the project's update took the plugins along, a
few updates of one appliance in an hour used the allowance up (2026-10-25). The site keeps nothing
of these requests ([privacy](https://npuforge.org/privacy/)).

![XGS: Updates' Plugins tab on the second XGS 3300: eleven plugins, each installed at its newest release, with what each last update did, and Check for updates and Update all](../images/screens/en/07b-xgs-updates-plugins.png)

Since 2026-10-25 a plugin of the family that is not installed is listed too, **not installed**, with
its latest release and an **Install**: the plugin's own self-update of that release, taken from GitHub
and run as an update is - so a plugin added to the family after an appliance was installed is
installed from here, not from a shell. **Update all** installs nothing new.

![XGS: Updates' Plugins tab on the first XGS 3300 with Port Guard removed: its row reads not installed, its latest release v1.0.0, and Install](../images/screens/en/07c-xgs-updates-plugins-install.png)

![XGS: Updates' What changed tab on the second XGS 3300: nothing newer to install, and the six changes v0.1.0-alpha.15.2 carries, each linked to its pull request](../images/screens/en/07d-xgs-updates-changelog.png)

![XGS: Updates' Installer log tab on the second XGS 3300: v0.1.0-alpha.15.2's commit and signature confirmed, the archive downloaded and unpacked, then the steps of its install.sh as it built the driver](../images/screens/en/07e-xgs-updates-installer.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Updates on the second XGS 3300, in Arabic](../images/screens/ar/07-xgs-updates.png)

![XGS: Updates' Plugins tab on the second XGS 3300, in Arabic](../images/screens/ar/07b-xgs-updates-plugins.png)

![XGS: Updates' What changed tab on the second XGS 3300, in Arabic](../images/screens/ar/07d-xgs-updates-changelog.png)

![XGS: Updates' Installer log tab on the second XGS 3300, in Arabic](../images/screens/ar/07e-xgs-updates-installer.png)

</details>

## XGS: Problem Reports

![XGS: Problem Reports on the second XGS 3300, in English: sending manual, 4 reports waiting, 6 sent, the last problem on 2026-11-06, Count this appliance on, and the reports with what each found](../images/screens/en/08-xgs-problem-reports.png)

When something goes wrong in the drivers, an update or one of the appliance plugins, the appliance
writes a report, takes every address, serial and name out of it, and files it as an issue in the
repository it belongs to, through the project's relay - so nobody needs a GitHub account.
**Automatic**, **Manual** or **Off** - manual by default since 2026-10-23, and **Count this
appliance** off until it is turned on; the table shows exactly what each report sent, and links to its
issue. See [docs/problem-reports.md](../problem-reports.md).

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Problem Reports on the second XGS 3300, in Arabic](../images/screens/ar/08-xgs-problem-reports.png)

</details>

## XGS: Certificate Import

Since 2026-11-15: a certificate file in DER, PKCS#7 or PKCS#12 - with its password, which opens it and is not
kept - read into PEM on the firewall, as System: Trust imports PEM text alone. Its certificates are listed with
their issuers and dates, and **Import into System: Trust** hands each to Trust's own import, which checks and
stores it as any import: a certificate with its key, an authority as an authority. A PEM file is read too
([measured](../measurements/settings-batch-2026-11-15.md#35-certificate-import)).

![XGS: Certificate Import on the second XGS 3300: a PKCS#12 file read, a certificate with its key and its authority listed](../images/measurements/settings-batch-2026-11-15/08-certificate-import-read.png)

## TACACS+ in System: Access: Servers

Since 2026-11-15 OPNsense's own page of authentication servers has a third type beside LDAP and RADIUS,
**TACACS+**: the server's IPv4 address or name, its port (49), the shared secret, a timeout and the method -
PAP, ASCII or CHAP. Chosen for the web GUI's login under System: Settings: Administration, or for any other
service that asks OPNsense, it lets in a user the server accepts, if that user exists on the firewall with its
groups ([measured](../measurements/tacacs-2026-11-15.md)). It asks through FreeBSD's own libtacplus, by a small
tool the installer builds.

## XGS: Log File

![XGS: Log File on the second XGS 3300, in English: at the Warning filter over the last day, two lines from xgs-sensors - fan 1 and fan 0 under speed](../images/screens/en/09-xgs-log-file.png)

The project's log in OPNsense's own log viewer: the boot hooks, the kernel follower that keeps the
driver built for the running kernel, the updates and the plugins - here, at the viewer's Warning
filter, the day's two warnings: fan 0 and fan 1 under speed. Since 2026-10-28 the kernel follower
says that once a boot, and again only when what it says changes: it runs every five minutes, and
its six lines each time made 960 in a day.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Log File on the second XGS 3300, in Arabic](../images/screens/ar/09-xgs-log-file.png)

</details>

## XGS: Coprocessor Console

Since 2026-10-25: what the coprocessor wrote on its own console, which `scripts/xgs/console_log.py`
keeps from every boot (`/var/log/xgs/npu-console.log`, discovery 27), in OPNsense's own log viewer,
newest first - its boot firmware's banners, its kernel's messages, its last words before a restart.

Since 2026-10-28 each line carries the host's time when it came and who wrote it - `coprocessor`,
or `console_log` for the logger's own lines - so the viewer fills its Date and Process columns,
where a line before filled only Line. Severity stays empty: the console carries none, and a line
without one shows under every severity filter. Lines written before that date keep their old form.

Since 2027-01-01 only what the coprocessor printed by itself is kept of a session in which the plugin
asked it something over this console: the sign-in, the command and its answer are left out, and so is
what only a terminal reads (`[?2004h`). In the log of one XGS 3300 those had been 18,205 of 19,123
lines.

![XGS: Coprocessor Console on the second XGS 3300: the logger's start, then the coprocessor's lines - its 10G link up and down, its BGX lanes' receive adaptation completed - each with the host's date and its writer, the severity empty](../images/screens/en/09e-xgs-coprocessor-console.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Coprocessor Console on the second XGS 3300, in Arabic](../images/screens/ar/09e-xgs-coprocessor-console.png)

</details>

## XGS: Coprocessor Log

Since 2026-10-28: the coprocessor's own log - its kernel, its daemons, the tools on it - sent to the
host line by line over the management link as it is written, and kept under
`/var/log/xgs/coprocessor`, a file a day, in OPNsense's own log viewer
([how](../npuep/mvmgmt-in-opnsense.md#the-coprocessors-log-since-2026-10-28)). Until then that log
lived in the coprocessor's RAM and was lost at each of its resets. Each line carries the time the
host received it, its severity and the program that wrote it. Most are informational, so the
viewer's default filter, Warning, shows few of them - 35 in the last day here, all the kernel's:
Informational shows them all.

![XGS: Coprocessor Log on the second XGS 3300: at the Warning filter over the last day, 35 lines of the coprocessor's kernel - its BGX lanes' receive adaptation completed - each with the host's date, its severity and its writer](../images/screens/en/09f-xgs-coprocessor-log.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Coprocessor Log on the second XGS 3300, in Arabic](../images/screens/ar/09f-xgs-coprocessor-log.png)

</details>

## XGS: Boot Records

Since 0.2.0-alpha.4 (2026-12-18): each boot as the boot screen drew it on the console - its stages,
each with its PASS or FAIL and its time, stage 2 by the coprocessor's family - and every line of it,
kept on the appliance. Four cards: this boot, the boot screen's lasting choice (Stages, Lines on
failure or Every line) with whether its lines are in the boot and in the boot menu, the records kept
and the space they take, and the last boot that failed. Four tabs: **Boots**, each with its result,
time, stages and the choice it was shown with, Keep, and its actions (its stages, its lines, a
download as text, JSON or HTML, cleaned as the problem reports are, and Delete); **Stages of a
boot**, each stage's own lines open under it; **Every line**, the console, the kernel's lines,
`boot.log`, `dmesg.boot` or the timed console, with a search; and **Keeping and reports**, how many
boots that passed are kept, and for how long. A boot that failed, or did not finish, is kept until it
is deleted here. How the screen works, and what it writes into the boot:
[the boot screen](../boot-screen.md).

Its photographs, in English and in Arabic, are taken with the release's.

## XGS: About

![XGS: About on the second XGS 3300: the project, its status, the release installed - v0.1.0-alpha.15.2 - and its purpose](../images/screens/en/09b-xgs-about.png)

The project in tabs: **Project** - what it is, its status and the release installed here;
**Developer**; **Links** - the site, the source, the releases, the documentation, the installation
image, the issues and the plugins' repositories; **Contact** - contact@npuforge.org, XGS: Problem
Reports for something wrong on the appliance, security@npuforge.org or a private GitHub report for a
vulnerability; **Disclaimer** - no warranty, what the measurements say and do not, the trademarks and
that no Sophos software is distributed; **Licences**; **Releases** - every release's changes as
CHANGELOG.md has them, from the newest, every number in them a link to GitHub. The newest release and the one
installed here, which is marked, stand open, and the others fold open; a search over all of them leaves what
holds its words. The same facts as the README, the site's Legal and Contact pages, the security policy and the
changelog, nothing more.

<details markdown="1"><summary>Contact and Disclaimer</summary>

![XGS: About, its Contact tab, on the second XGS 3300: where a question, something wrong on the appliance, a security problem and a rights holder go](../images/screens/en/09c-xgs-about-contact.png)

![XGS: About, its Disclaimer tab, on the second XGS 3300: no warranty, what the measurements say, independence and the trademarks, no vendor software distributed](../images/screens/en/09d-xgs-about-disclaimer.png)

</details>

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: About on the second XGS 3300, in Arabic](../images/screens/ar/09b-xgs-about.png)

![XGS: About, its Contact tab, on the second XGS 3300, in Arabic](../images/screens/ar/09c-xgs-about-contact.png)

![XGS: About, its Disclaimer tab, on the second XGS 3300, in Arabic](../images/screens/ar/09d-xgs-about-disclaimer.png)

</details>

## XGS: Network Report

![XGS: Network Report on the second XGS 3300, in English: no schedule, the last report failed on 2026-10-17, none sent and 4 failed, the mail through Monit's settings](../images/screens/en/10-network-report.png)

In the XGS section since 2026-10-25 when os-xgs-npu is installed; under Reporting: Network Report without it.

[os-netreport](https://github.com/AbdelmonemAwad/os-netreport): a report of the network sent by mail
on a schedule, in English or Arabic, through the mail settings OPNsense already has for Monit. The eye
button previews a schedule's report and the plane sends it now. **Settings** and **History** are its
other tabs. No schedule is set on this appliance.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Network Report on the second XGS 3300, in Arabic](../images/screens/ar/10-network-report.png)

</details>

## XGS: Fan Control

![XGS: Fan Control on the second XGS 3300, in English: the hottest the NPU die at 71.9 C, both fans at 7,500 rpm and held by the hardware, watched only, and the temperatures over the last hour - 16 of 16 read](../images/screens/en/11-fan-control.png)

In the XGS section since 2026-10-25 when os-xgs-npu is installed; under System: Fan Control without it.

[os-fanctl](https://github.com/AbdelmonemAwad/os-fanctl): every temperature the board gives - the
coprocessor's die, the processor cores, the inlet air - with its lowest, mean and highest over the
chosen time, and the fans with their speed. On the XGS 3300 the fans follow the board's own curve,
which the cards say, and no fan duty can be set: **Board fan curve** on the Settings tab chooses the
standard curve or the quieter one (since os-fanctl 1.1.6). **Settings** and **Hardware** are its
other tabs.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Fan Control on the second XGS 3300, in Arabic](../images/screens/ar/11-fan-control.png)

</details>

## XGS: Front Panel

![XGS: Front Panel on the second XGS 3300, in English: the service running, an hd44780 20x2 panel on /dev/cuau1, seven screens in the rotation, the keys being read, and the panel's settings](../images/screens/en/12-front-panel.png)

In the XGS section since 2026-10-25 when os-xgs-npu is installed; under System: Front Panel without it.

[os-frontpanel](https://github.com/AbdelmonemAwad/os-frontpanel): the LCD on the front of an appliance
that has one - the panel, its serial port, the screens it rotates through and the keys beside it -
drawn by the plugin itself where its panel table says so, as on the XGS 3300, and through LCDproc
on the rest. **Buttons**, **Preview** and **Diagnostics** are its other tabs. For an appliance
without a panel, like the XGS 136, the image builder's **No front panel** leaves the plugin out.

![XGS: Front Panel's Preview tab on the second XGS 3300: the seven screens as the 20x2 panel draws them - name and address, internet, throughput, processor, memory and uptime, temperature, port health and a message](../images/screens/en/12b-front-panel-preview.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Front Panel on the second XGS 3300, in Arabic](../images/screens/ar/12-front-panel.png)

![XGS: Front Panel's Preview tab on the second XGS 3300, in Arabic](../images/screens/ar/12b-front-panel-preview.png)

</details>

## XGS: Link Health

![XGS: Link Health on the second XGS 3300, in English: 8 of 19 ports with a link, no traffic enough yet for a verdict on any, no port with errors, and each port with its interface, link and measuring so far](../images/screens/en/13-link-health.png)

In the XGS section since 2026-10-25 when os-xgs-npu is installed; under Interfaces: Link Health without it.

[os-linkhealth](https://github.com/AbdelmonemAwad/os-linkhealth): a verdict on every port from its
error counters over a window, with the transceiver it holds - and "not enough traffic" until a port
has carried the frames a verdict needs. **Front panel**, **Port detail** and **Settings** are its
other tabs.

![XGS: Link Health's Front panel tab on the second XGS 3300: the copper block, the SFP cages on the switch, the SFP+ cages on the coprocessor and the management port, those with a link lit, under a warning that the arrangement has not been checked against the metal yet](../images/screens/en/13b-link-health-front-panel.png)

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Link Health on the second XGS 3300, in Arabic](../images/screens/ar/13-link-health.png)

![XGS: Link Health's Front panel tab on the second XGS 3300, in Arabic](../images/screens/ar/13b-link-health-front-panel.png)

</details>

## XGS: Hardware Watchdog

![XGS: Hardware Watchdog on the second XGS 3300: armed by os-xgs-npu with 128 s, the AMD FCH timer, the last restart a power on, the chipset's value 0x00000800 read by os-xgs-npu, and the settings](../images/screens/en/14-hardware-watchdog.png)

[os-watchdog](https://github.com/AbdelmonemAwad/os-watchdog), since 2026-10-25: arms the host's hardware
watchdog so a host that stops is reset by its own hardware, and reads from the chipset why it last
reset. On an XGS appliance os-xgs-npu arms the timer itself, so the plugin stands aside and only shows
it, which the line under the cards says. **Last restart** is its other tab. Under System: Hardware
Watchdog without os-xgs-npu.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Hardware Watchdog on the second XGS 3300, in Arabic](../images/screens/ar/14-hardware-watchdog.png)

</details>

## XGS: Kernel Follower

![XGS: Kernel Follower on the second XGS 3300: the kernel running and the one the next boot takes, the same, no module registered, one tree of kernel sources; os-xgs-npu's own module octep listed as followed by os-xgs-npu](../images/screens/en/15-kernel-follower.png)

[os-kernelfollow](https://github.com/AbdelmonemAwad/os-kernelfollow), since 2026-10-25: rebuilds the
out-of-tree kernel modules registered with it for the kernel the next boot takes. os-xgs-npu's own
modules are left to os-xgs-npu's follower and only shown. **Settings** and **Follow now** are its
other tabs. Under System: Kernel Follower without os-xgs-npu.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Kernel Follower on the second XGS 3300, in Arabic](../images/screens/ar/15-kernel-follower.png)

</details>

## XGS: Block Lists

![XGS: Block Lists on the second XGS 3300: no list chosen yet - the lists, the packets blocked, the DNS lists and the JA4 fingerprints at 0](../images/screens/en/16-block-lists.png)

[os-blocklists](https://github.com/AbdelmonemAwad/os-blocklists), since 2026-10-25: address, DNS,
country and JA4 block lists in one page. On a Sophos XGS a connection to an address that becomes
listed is cut, and taken out of the coprocessor with its state. **DNS**, **Web categories**, **Web
policies**, **JA4**, **IPS drops**, **Lookup** and **Settings** are its other tabs: Web categories, IPS
drops and Lookup since os-blocklists 1.0.4, Web policies since 1.0.5; the photograph, of 2026-11-08,
is of 1.0.2. Under Firewall: Block Lists without os-xgs-npu.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Block Lists on the second XGS 3300, in Arabic](../images/screens/ar/16-block-lists.png)

</details>

## XGS: Port Guard

![XGS: Port Guard on the second XGS 3300: no device listed, 20 devices seen from the host's discovery](../images/screens/en/17-port-guard.png)

[os-portguard](https://github.com/AbdelmonemAwad/os-portguard), since 2026-10-25: devices blocked at the
firewall by their MAC address, and the devices it has seen to choose from (**Devices seen**, not
photographed: it lists their hardware addresses); **Isolated devices**, since os-portguard 1.0.3, and
**Settings** are its other tabs; the photograph, of 2026-11-08, is of 1.0.2. Under Firewall: Port Guard
without os-xgs-npu.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Port Guard on the second XGS 3300, in Arabic](../images/screens/ar/17-port-guard.png)

</details>

## XGS: Fallback Crypto

![XGS: Fallback Crypto on the second XGS 3300: the Ryzen V1780B, aesni as the provider, two IPsec SAs in the kernel with AES-GCM, aesni only at the next boot, and the processor's features](../images/screens/en/18-fallback-crypto.png)

[os-fallbackcrypto](https://github.com/AbdelmonemAwad/os-fallbackcrypto), since 2026-10-25: which of
the kernel's crypto drivers encrypts IPsec on the host - AES-NI, OpenSSL's, or both. On a Sophos XGS
the coprocessor encrypts the associations it has taken, whatever is chosen here, and the page says so.
Under VPN: IPsec: Fallback Crypto without os-xgs-npu.

<details markdown="1"><summary>The same page in Arabic</summary>

![XGS: Fallback Crypto on the second XGS 3300, in Arabic](../images/screens/ar/18-fallback-crypto.png)

</details>

## XGS: Traffic Priority

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-trafficpriority](https://github.com/AbdelmonemAwad/os-trafficpriority), since 2026-11-18: classes
of connections, each marked with a DSCP by pf - by interface, protocol, addresses and ports, the DSCP
it arrives with, or the groups and users of os-useridentity and the applications and categories of
os-appcontrol. On an XGS 3300 the first two DSCPs get a queue of their own in the switch, strict or
with a minimum share of a port. **Classes** is its first tab; **Applied**, **Firewall: Shaper** and
**General** are its other tabs. Under Firewall: Traffic Priority without os-xgs-npu.

## XGS: Application Control

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-appcontrol](https://github.com/AbdelmonemAwad/os-appcontrol), since 2026-11-20: each connection's
application named by nDPI from a copy of what the internal interfaces carry, its server put in pf
tables of its category and its application, and an application chosen blocked, its connections cut -
in the coprocessor first. **Applications** is its first tab; **Rules**, **Unknown** and **Settings**
are its other tabs. Under Firewall: Application Control without os-xgs-npu.

## XGS: User Identity

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-useridentity](https://github.com/AbdelmonemAwad/os-useridentity), since 2026-11-20: who is behind an
address, from the domain controllers' logon events, RADIUS accounting and the captive portal's
sessions, with each user's groups asked of the directory, kept as a pf table for each group and each
user named. **Users** is its first tab; **Groups**, **Sources** and **Settings** are its other tabs.
Under Firewall: User Identity without os-xgs-npu.

## XGS: Quotas

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-quota](https://github.com/AbdelmonemAwad/os-quota), since 2026-11-20: a volume, minutes of use or
both for a host, a MAC, or a user or group of os-useridentity, counted from pf's states with what the
coprocessor forwards, and a block at the limit - the connections open then cut, in the coprocessor
first. **Quotas** is its first tab; **Settings** is its other. Under Firewall: Quotas without
os-xgs-npu.

## XGS: Configuration Audit

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-configaudit](https://github.com/AbdelmonemAwad/os-configaudit), since 2026-12-02: 26
checks of the firewall's configuration - rules, NAT, administration, users and passwords, and two of
os-xgs-npu's settings - read from config.xml and never written, with a score and a link to the page
that fixes each finding. **Findings** is its first tab; **Accepted** and **Settings** are its other
tabs. Under System: Configuration Audit without os-xgs-npu.

## XGS: Who Is Online

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-whoisonline](https://github.com/AbdelmonemAwad/os-whoisonline), since 2026-12-02: one
table of the sessions of the captive portal, OpenVPN, IPsec and WireGuard, each read as its own page
reads it, with a card for each service, and Disconnect for a portal login or an OpenVPN client. One
table and no tabs. Under Reporting: Who Is Online without os-xgs-npu.

## XGS: File Types

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-filetypes](https://github.com/AbdelmonemAwad/os-filetypes), since 2026-12-02: Allow, Log
or Block for each of seven file types, by content, by extension or both, written as Suricata rules for
the Intrusion Detection; Block in IPS mode only. **Types** is its first tab; **Matches** and
**Settings** are its other tabs. Under Services: Intrusion Detection: File Types without os-xgs-npu.

## XGS: Hotspot Policy

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-hotspotpolicy](https://github.com/AbdelmonemAwad/os-hotspotpolicy), since 2026-12-02: a
policy for each captive portal zone - where its logged-in clients may go past the firewall, a download
and an upload limit for each client, and whether Suricata inspects them. On an XGS appliance the page
asks for its tag to be named in XGS: Settings, so that limited connections stay with the host.
**Policies** is its first tab; **Settings** is its other. Under Services: Captive Portal: Zone Policy
without os-xgs-npu.

## XGS: Web Application Firewall

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-modsecurity](https://github.com/AbdelmonemAwad/os-modsecurity), since 2026-11-20: an Apache of its
own in front of the sites published through the firewall, each request inspected by ModSecurity with
the OWASP Core Rule Set, a new site in Detection only. **Sites** is its first tab; **Exclusions**,
**Incidents** and **Settings** are its other tabs. Under Services: Web Application Firewall without
os-xgs-npu.

## XGS: OpenWISP

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-openwisp](https://github.com/AbdelmonemAwad/os-openwisp), since 2026-12-29: the access points of
an OpenWISP server run elsewhere - their health, their configuration's state and their Wi-Fi clients -
read once a minute, and, where asked, made clients of os-freeradius. **Access points** is its first
tab; **Clients** and **Settings** are its other tabs. Under Services: OpenWISP without os-xgs-npu.

## XGS: PIM Multicast

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-pimd](https://github.com/AbdelmonemAwad/os-pimd), since 2026-12-02: pimd, the PIM-SM
multicast router of OPNsense's own package, on the interfaces chosen, with a fixed rendezvous point or
this firewall as a candidate. **Status** is its first tab; **Interfaces** and **Settings** are its
other tabs. Under Services: PIM Multicast without os-xgs-npu.

## XGS: sFlow

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-sflow](https://github.com/AbdelmonemAwad/os-sflow), since 2026-12-02: the interfaces'
counters sent to up to two collectors as sFlow version 5 counter samples, every 20 seconds by default,
with what the coprocessor forwards counted in. Four cards and **Settings**. Under Reporting: sFlow
without os-xgs-npu.

## XGS: Clientless Access

*Not photographed yet: its English and Arabic photographs are to be taken with the other new pages'.*

[os-clientless](https://github.com/AbdelmonemAwad/os-clientless), since 2026-12-02: the
members of one OPNsense group signed in to Apache Guacamole from a browser, through os-caddy, by the
firewall's own authentication servers, a one-time password required by default. **Settings** is its
first tab; **Sign-ins** is its other. Under VPN: Clientless Access without os-xgs-npu.

## The image builder

![The build page on npuforge.org: a ready image to download, or one built for you](../images/screens/en/20-builder-page.png#gh-light-mode-only)
![The build page on npuforge.org: a ready image to download, or one built for you](../images/screens/en/20-builder-page-dark.png#gh-dark-mode-only)

![The build page's form: OPNsense release, console speed, driver release and front panel, a build on its way under it](../images/screens/en/21-builder-form.png#gh-light-mode-only)
![The build page's form: OPNsense release, console speed, driver release and front panel, a build on its way under it](../images/screens/en/21-builder-form-dark.png#gh-dark-mode-only)

Where an install starts:
[npuforge.org's build page](https://npuforge.org/build/),
since 2026-11-01. Choose the OPNsense release, the serial console's speed, the
driver and the front panel, and press **Build the image**
after Cloudflare's check; the page starts the build itself, with no GitHub account, and follows it
to the download. The page is in English and Arabic.
