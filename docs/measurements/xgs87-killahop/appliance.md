<!-- reviewed: 2026-12-20 -->
# Readings from killahop's XGS 87: the appliance, its counters, its updates and an IPsec test

Copyright (c) 2026 killahop ([github.com/killahop](https://github.com/killahop)). Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): anyone may use it, naming killahop as its
author.

What killahop read on their own XGS 87 and posted in
[#1204](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204), kept here as killahop agreed in
[#1218 on 2026-12-20](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7886156271).
Each block is one of killahop's posts, whole and as posted but for two photographs, said where they
were; the line above it names the post and the time it was posted, in UTC. Nothing in them was
masked or changed: these posts carry no serial number, MAC address or address of killahop's own
network.

## The appliance report, as it reads since its last edit

[#1204](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204), the opening post, written 2026-11-20 18:55:57 UTC and last edited 2026-12-14 09:29:15 UTC:

````text
### Appliance

XGS 87

### Board

AMDA0200-0001 (board revision 09)

### Version

v0.2.0-alpha.3.1 (first installed from an image built from v0.2.0-alpha.1.1, updated since from XGS: Updates), OPNsense 26.7.10p2, FreeBSD 15.1-RELEASE-p7

### Installed from

An image from xgs-image-builder

### What works

- [x] every front port
- [ ] flows in hardware
- [x] IPsec in the coprocessor's engine
- [ ] the front panel
- [ ] temperatures and fans
- [x] updates from XGS - Updates

### What verify.sh prints

```text
root@homeOPNsense:~ # /usr/local/opnsense/scripts/npuctl/verify.sh
== the appliance ==
  FreeBSD 15.1-RELEASE-p7
  OPNsense 26.7.10p2 (amd64)
  board: Sophos / XGS
  model: XGS 87, assembly AMDA0200-0001, board revision 09

== this project: the release installed, its last update, its files ==
  installed: v0.2.0-alpha.3.1 - commit f0aca784d380, dated 2026-12-07T20:11:15+04:00, installed by XGS: Updates on 2026-12-11 10:55 UTC
  last update: f0aca784d380, installed on 2026-12-11 10:57 UTC
  ok    the 182 files the installer wrote are as it wrote them

== what is installed ==
  ok    06-npuctl present and executable
  ok    07-npuep present and executable
  ok    the module is installed in /boot/modules

== does the module match this kernel ==
  ok    npuep is loaded

== OCTEON TX side: XGS 2100, 2300, 3100, 3300 ==
  info  no OCTEON TX endpoint on this machine, so octep does not apply here

== the coprocessor ==
  ok    the endpoint attached
  ok    the endpoint is answering
  ok    the coprocessor's fast path answers its heartbeat

== the front ports ==
  ok    5 interfaces npup1..npup5, every front port this model has
  ok    the coprocessor's interface table was programmed and read back
  ok    all 5 ports were commanded up

== thermal, because this board has nothing else watching ==
  ok    CPU temperature readable: 59.6C
  ok    amdtemp survives a reboot: OPNsense's Thermal Sensors setting loads it

== interfaces sharing a subnet ==
  ok    no two interfaces share a subnet

== the management port apart from the coprocessor's ports ==
  ok    the host's own ports are apart from the coprocessor's

== summary ==
  15 passed, 0 failed, 0 worth a look
  The chain is intact.
```
### What does not work, and anything else

What works
- npuep recognises the board ("XGS 87 (AMDA0200-0001): 5 front ports") and creates npup1..npup5 (Port1-4 and PortF1/SFP).
- Handshake completes and the fast path answers its heartbeat. verify.sh passes 15 checks with 0 failures and 0 "worth a look".
- Web UI reachable from Port 1; with Port 2 as WAN I browse through the box (hardware offload left Off).
- OPNsense runs from the internal Toshiba 16 GB eMMC, installed from an image built with xgs-image-builder, and it boots by itself after a power cycle. This needs the fchemmc driver, see #1205. I only keep the hint "hint.sdhci_pci.0.disabled=1" in /boot/loader.conf.local.
- Updates: OPNsense 26.7.9_3 to 26.7.10 to 26.7.10p2 (FreeBSD 15.1-RELEASE-p6 to p7), and the plugin from XGS: Updates to v0.2.0-alpha.3.1. After each one the box rebooted from the eMMC with fchemmc and npuep loaded.
- IPsec in the coprocessor's engine: a site-to-site tunnel in software and then with the engine on, details in my comment of this issue. Both associations were on the engine and the traffic was counted. I have not shown that it is faster (the lines limit my test), and I removed that tunnel afterwards.
- CPU about 60 °C, "Normal".

What does not work
- Nothing blocking on this unit so far.

Notes
- The eMMC wear reading (EXT_CSD) and a read of it from FreeBSD are in #1218.
- FPCNTR_TX_DROP and FPCNTR_FROM_KN_DROP_CMSG grow by about 12 per minute with no traffic, which looks like the driver's 5 second heartbeat, as in my earlier comments.

Not tested: SFP port F1 (I have no SFP modules), hardware offload, the front panel, the IPsec speed comparison at a fixed rate with the engine on and off.
Hardware: BIOS AMI XG8702A06 (10/06/2022), AMD RX-216TD, 4 GB RAM, coprocessor PCI 11ab:7080.
````

## Two drop counters, read three times in one boot

[#1204, 2026-11-20 20:56:39 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7050424307):

````text
On the counters, a correction first: the firewall had been powered off and restarted at about 21:30 (uptime 22 min at 21:52), so my earlier 19:47 reading is from a previous boot and not comparable. Three readings from this boot, no restart in between, "Detected generation 21" every time, hardware offload Off, a large download running through the box in the last two intervals:

- boot (~21:30, estimated from uptime) to 21:43:37: TX_WIRE 291297, TX_DROP 161 (~22k frames/min)
- 21:43:37 to 21:51:14: TX_WIRE +1150839, TX_DROP +92 (~151k frames/min)
- 21:51:14 to 21:54:08: TX_WIRE +638267, TX_DROP +34 (~220k frames/min)

FPCNTR_FROM_KN_DROP_CMSG equals FPCNTR_TX_DROP at every reading (287 now). The drops run at about 12 per minute in all three intervals while traffic per minute grew about tenfold, so they do not seem to follow the traffic, more like one every ~5 seconds. Boot time is estimated, so the first rate is approximate. I will read them again with the network idle for a few minutes and post the result.
````

## The same counters with the network nearly idle

[#1204, 2026-11-20 21:03:46 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7050565638):

````text
Result of the low-traffic reading, same boot as the previous ones (no restart, "Detected generation 21"), downloads stopped, only a browser tab open:

- 21:54:08: FPCNTR_TX_WIRE 2080403, FPCNTR_TX_DROP 287
- 22:01:58: FPCNTR_TX_WIRE 2154476, FPCNTR_TX_DROP 381, FPCNTR_FROM_KN_DROP_CMSG 381

In those 7 min 50 s: +74073 transmitted frames (~9.5k/min, about 23 times less than in the previous interval) and +94 drops, i.e. 12.0 per minute, the same rate as in the three earlier intervals (~12/min at 22k, 151k and 220k frames/min). So the drops follow time and not traffic: about one every 5 seconds since boot (381 in ~32 min, ~11.9/min). Both counters stay equal to each other. The giu.* counters on the host side (rx_dropped, rx_bad, rx_nobuf) are all 0.

Boot time is estimated from the uptime, and the traffic was low, not zero. I will do the OPNsense update next and check these again after it.
````

## An OPNsense update, run from the USB disk

[#1204, 2026-11-20 22:00:12 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7051640536):

````text
Update result: I updated from OPNsense 26.7 to 26.7.9_3 (FreeBSD 15.1-RELEASE-p1 -> p6), running from the USB disk. It took long on that disk, but it completed. After the reboot npup1..npup5 and mvmgmt0 are present and assigned, WAN got a DHCP address, and verify.sh gives 14 passed, 0 failed, 1 worth a look ("The chain is intact."), including "npuep is loaded" under "does the module match this kernel". I assume the "worth a look" is the OCTEON TX note, which does not apply to this board, but I am not sure. CPU temperature at that run: 62.7 C.

XGS: Kernel Follower afterwards: the running and next-boot kernel are the same (26.7-n284285-1633399de9dd); npuep is listed as built for that kernel, state "matches", followed by os-xgs-npu, "Last run" shows "-". One set of kernel sources is on disk (src-26.7-1633399de9dd). I did not record the kernel string before the update, so I cannot say whether the module was rebuilt or the old build was still compatible.

Still not tested: SFP port F1, hardware offload, IPsec.
````

## The update to 0.2.0-alpha.1, the Status LED and the Front panel

[#1204, 2026-11-21 21:54:32 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7069804594):

````text
Update result for 0.2.0-alpha.1, and a few other things I have checked (times are local, UTC+1).

**Update.** From XGS: Updates (channel Releases), running from a USB disk. It now says Installed v0.2.0-alpha.1 (8a65426a4df3), Latest "Up to date", Last update "Installed, and loaded by the boot since". I rebooted afterwards with a normal reboot. Ports, web UI and routing behave as before (I browse through the box), npup1..npup5 and mvmgmt0 are present, and debug is off.

**verify.sh:** 15 passed, 0 failed, 1 worth a look (the OCTEON TX note), "The chain is intact"; 149 files as the installer wrote them (125 before); the new line "the coprocessor's fast path answers its heartbeat" is ok; CPU 58.0 C.

**Kernel follower.** XGS: Updates > Driver reads "Built for the kernel the next boot takes": built for 26.7-n284285-1633399de9dd, next boot the same, "Last run of the kernel follower: matches, 22:30:07, last built 22:12:52" (the build is from the update). On XGS: Kernel Follower the npuep row says state "matches", but its "Last run" column still shows "-"; I do not know if that is intended.

**Counters** (generation 21, read 22:31:38; uptime 14 min at 22:35, so about 10.5 min after boot): FPCNTR_TX_DROP 113 = FPCNTR_FROM_KN_DROP_CMSG 113, FPCNTR_TX_WIRE 108310; giu.rx_dropped, rx_bad and rx_nobuf are 0. That is about 11 a minute on average, in line with the heartbeat.

**Status LED.** After a normal (warm) reboot the Status LED is red; Sophos documents red solid as "storage or boot failure" for this model. Booting with debug from a cold power-off it was green. Debug may not be the cause: those boots were cold, the normal reboots warm, and after a warm reboot the eMMC no longer answers. I will test a cold boot without debug, and a warm reboot with hint.sdhci_pci.0.disabled="1", and report.

**Front panel (os-linkhealth),** checked against my unit. Photos of the unit: attached below.
The page draws an SFP (F1) above a row of four RJ45, "as you face the front". On the unit: the RJ45 sockets and the SFP are on the back (with DC IN 1, the RJ45 COM, a USB port and Reset); the front has a USB port, the micro-USB COM and the LEDs. The RJ45 sockets are a 2x2 block: top row Port 1 (printed "1/LAN") and Port 3 ("3/DMZ"), bottom row Port 2 ("2/WAN") and Port 4; the SFP (F1) is to the left of that block. The front LED matrix mirrors it (ACT/LNK and Speed for 1 and 3 in the top two rows, for 2, 4 and F1 in the bottom two). Port 1 and Port 2 have carrier up (cables in 1/LAN and 2/WAN), ACT/LNK green and Speed amber. Front: Power 1 green, the storage LED off (the system runs from a USB disk).
Observation: Port1 and Port2 have carrier up, but the Front panel draws all five sockets dashed, with an unchecked "not reported" box; I do not know whether that means "no state read" or "empty socket".

**Support bundle:** to follow.

Still not tested: SFP port F1, hardware offload, IPsec.
````

The post ends with two photographs of the appliance, which are not kept here.

## The Status LED, in short

[#1204, 2026-11-21 22:40:50 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7070350170):

````text
Status LED result: see #1205 (last comment). Short version: red on warm reboots only when FreeBSD has touched the eMMC; green with sdhci_pci disabled by hint.
````

## A bridge found in the configuration

[#1204, 2026-11-21 22:59:33 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7070566855):

````text
About bridge0: I do not remember creating one in Interfaces: Devices: Bridge. In the console assignment (live system) I answered no to LAGG and VLAN and only chose the WAN and LAN names. What I can see: System: Configuration: History shows a "Factory configuration" revision of 2026-11-20 18:12:33 local, the first boot of the live stick, so the installed system carries the live system's configuration. Its bridges section has bridge0 with description "LAN", proto rstp, members opt1,opt2,opt3,opt4, persisted_at 1795198557.05, which I read as 2026-11-20 19:15:57 local, while the installer was cloning. At runtime bridge0 has mvmgmt0 and npup2 as members; at the first console login of the installed system, before I opened the GUI, bridge0 was already there. I cannot tell whether it came from the image or from my live session. I will delete bridge0 (keeping the NPUMGMT interface), reboot, and tell you whether it comes back.
````

## The Status LED in the order asked, and the bridge taken out

[#1204, 2026-11-21 23:07:31 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7070660597):

````text
Thank you for the answers.

Status LED, with your test order: I added hint.sdhci_pci.0.disabled="1" to /boot/loader.conf.local, powered off fully (power removed about 10 s) and booted (dmesg has no sdhci or mmc lines; LED green), then did a warm reboot: the LED stays green from the BIOS text onwards. For comparison, warm reboots without the hint (for example the one after the update) were red already while the BIOS text is shown, and cold boots, with or without debug, were green. So green points to the eMMC left silent, as you read it (each case is one sample). I leave the hint in place and will remove it before trying the fixed driver.

bridge0: I do not remember creating one in Interfaces: Devices: Bridge; in the console assignment (live system) I answered no to LAGG and VLAN and only chose the WAN and LAN names. What I can see: System: Configuration: History shows a "Factory configuration" revision of 2026-11-20 18:12:33 local (the first boot of the live stick), so the installed system carries the live system's configuration. Its bridges section has bridge0 with description "LAN", proto rstp, members opt1,opt2,opt3,opt4, persisted_at 1795198557.05, which I read as 2026-11-20 19:15:57 local, while the installer was cloning. At runtime bridge0 had mvmgmt0 and npup2 as members, and it was already there at the first console login of the installed system, before I opened the GUI. I cannot tell whether it came from the image or from my live session.
I deleted bridge0 in Interfaces: Devices: Bridge (LAN, WAN and NPUMGMT stay assigned) and rebooted (uptime 5 min at 00:05). Now ifconfig -l lists lo0 enc0 pflog0 pfsync0 mvmgmt0 npup1..npup5, the bridges section of /conf/config.xml is empty, the WAN has its DHCP address and mvmgmt0 keeps 169.254.254.1/30. So bridge0 is not recreated at boot: it came from the configuration.

I will not send the untested-model report until you say it is fixed.
````

## IPsec in the coprocessor's engine

[#1204, 2026-11-24 22:20:20 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7146106130):

````text
IPsec, as you asked. I tested a site-to-site tunnel (AES-CBC, HMAC-SHA2-256, NAT-T, my WAN is behind another router) to a remote site I manage.

Before: Engine Off, Associations 0, Installed 0, Not taken 2 (the two SAs of the tunnel). I then ticked "IPsec in the coprocessor's engine" and "Outbound tunnel flows forwarded by the coprocessor", applied, and rebooted.

After: Engine On "in the coprocessor", Associations 2 (encrypt 1, decrypt 1), Installed 6, Not taken 0. The Associations tab shows both SAs "Encrypted by hardware" on npup2. The tunnel came back by itself after the reboot. After one iperf3 run that received 112 MB, the decrypt SA counted 116.7 MB and 86,573 packets, so the traffic is counted. On the Counters tab: tx_taken 132,089, tx_natt 132,088, rx_done 351,897, offered 6, removed 2, lifetime_pushes 1. No counter that is not zero looks like an error or a drop (I have not yet looked at the ones hidden at zero).

Speed: I cannot say it is faster. My home upload is only 18 Mbit/s and the remote line is unknown to me, so the lines limit it. With the engine on, four iperf3 runs (-R, 20 s) gave 46.8, 62.1, 30.6 and 50.7 Mbit/s. With the engine off I have only one run, 27.5 Mbit/s. The rate falls after the first seconds in every run, with or without the engine. The CPUs of the XGS were mostly idle during a run (about 87% and 91% idle in top).

One thing I do not understand: TCP retransmissions were 14 in the software run, but 391, 1400, 59 and 1407 in the four runs with the engine on. They are higher when the speed is higher. It can be the remote line dropping packets, or it can be the hardware path, I cannot tell. Also I do not know the difference between the counters accept_* and accepted_* on the Counters tab.

Next I plan to repeat the software and hardware runs three times each to compare them.
````

Not kept here: the post that attached a support bundle
([#1204, 2026-11-21 22:00:59 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7069879313)).
Nothing from a support bundle is in these files.
