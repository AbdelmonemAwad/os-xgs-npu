<!-- reviewed: 2026-12-20 -->
# Readings from killahop's XGS 87: the eMMC under FreeBSD, from the fault to the install

Copyright (c) 2026 killahop ([github.com/killahop](https://github.com/killahop)). Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): anyone may use it, naming killahop as its
author.

What killahop read on their own XGS 87 and posted in
[#1205](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205), kept here as killahop agreed in
[#1218 on 2026-12-20](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7886156271).
Each block is one of killahop's posts, whole and as posted; the line above it names the post and the
time it was posted, in UTC. The card's serial number is masked as killahop masked it (`XXXXXXXX`);
nothing else was masked or changed.

## The report: the eMMC not usable from FreeBSD 15.1

[#1205](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205), the opening post, written 2026-11-20 18:59:15 UTC:

````text
### Appliance

Another XGS model

### Version

v0.1.0-alpha.15, OPNsense 26.7

### What happened

The installer lists no internal disk on the XGS 87. The BIOS sees the eMMC (boot entry "MMC - 016GB0", Toshiba 16 GB) and the original Sophos bootloader starts from it, so the chip itself works. FreeBSD attaches the controller but fails to initialise the card: "Controller timeout", then "mmc0: CMD6 failed, RESULT: 1" and "Error setting erase group 1". No mmcsd0 device appears.

Expected: mmcsd0 present and usable as install target.

Workaround: installing to an external USB disk works (appliance report: https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204).

Controller: sdhci_pci0 <Generic SD HCI>, PCI 1022:7906 (AMD FCH SD flash controller), device 20.7, ACPI \_SB_.PCI0.SDIO. Caps 0x75fa32b2, Caps2 0x00004570. Board AMDA0200-0001 rev 09, BIOS XG8702A06.

What I tried (cold boot each time, set at the loader prompt unless noted):
1. hw.sdhci.quirk_clear=0x4000000 and hw.sdhci.quirk_set=0x2000000 (values read back with sysctl): identical failure.
2. hw.sdhci.quirk_set=0x4 (SDHCI_QUIRK_BROKEN_DMA): Trn mode goes from 0x03 to 0x02, so DMA is off, but the same timeout and CMD6 failure.
3. hw.mmc.debug=2 plus devctl detach/attach after the first failure: CMD8 and CMD55 fail, CMD1 returns RESULT 1, OCR 0, "No compatible cards found on bus". The chip may have been left in a bad state by the first failure, so this may not be a clean test.

Not tried: reading the eMMC from Linux (to tell chip from driver), other quirks.

Question: is the internal eMMC meant to be the install target on the XGS 87, and is there a known quirk or fix for this controller?

### How to make it happen again

Boot the image xgs-image-based-on-opnsense-26.7-serial-38400 (v0.1.0-alpha.15) on an XGS 87 and run "dmesg | grep -iE 'mmc|sdhci'". It happens at every boot, with or without the quirks above.

### What verify.sh prints

```text
== the appliance ==
  FreeBSD 15.1-RELEASE-p1
  OPNsense 26.7 (amd64)
  board: Sophos / XGS
  model: XGS 87, assembly AMDA0200-0001, board revision 09

== this project: the release installed, its last update, its files ==
  installed: v0.1.0-alpha.15 - commit 6500a2094f35, dated 2026-11-07T09:18:49+04:00, installed with its image on 2026-11-20 17:13 UTC
  last update from XGS: Updates: none recorded
  ok    the 125 files the installer wrote are as it wrote them

== what is installed ==
  ok    06-npuctl present and executable
  ok    07-npuep present and executable
  ok    the module is installed in /boot/modules

== does the module match this kernel ==
  ok    npuep is loaded

== OCTEON TX side: XGS 2100, 2300, 3100, 3300 ==
  note  no OCTEON TX endpoint on this machine, so octep does not apply here

== the coprocessor ==
  ok    the endpoint attached
  ok    the endpoint is answering

== the front ports ==
  ok    5 interfaces npup1..npup5, every front port this model has
  ok    the coprocessor's interface table was programmed and read back
  ok    all 5 ports were commanded up

== thermal, because this board has nothing else watching ==
  ok    CPU temperature readable: 52.1C
  ok    amdtemp survives a reboot: OPNsense's Thermal Sensors setting loads it

== interfaces sharing a subnet ==
  ok    no two interfaces share a subnet

== the management port apart from the coprocessor's ports ==
  ok    the host's own ports are apart from the coprocessor's

== summary ==
  14 passed, 0 failed, 1 worth a look
  The chain is intact.
```

### Log lines

```text
sdhci_pci0: <Generic SD HCI> mem 0xfe408000-0xfe4080ff at device 20.7 on pci0
sdhci_pci0: 1 slot(s) allocated
mmc0: <MMC/SD bus> on sdhci_pci0
sdhci_pci0-slot0: Controller timeout
sdhci_pci0-slot0: ============== REGISTER DUMP ==============
sdhci_pci0-slot0: Sys addr: 0xe1d00004 | Version:  0x00001001
sdhci_pci0-slot0: Blk size: 0x00007004 | Blk cnt:  0x00000001
sdhci_pci0-slot0: Argument: 0x00000000 | Trn mode: 0x00000003
sdhci_pci0-slot0: Present:  0x01ff0106 | Host ctl: 0x00000003
sdhci_pci0-slot0: Power:    0x0000000f | Blk gap:  0x00000000
sdhci_pci0-slot0: Wake-up:  0x00000000 | Clock:    0x00004007
sdhci_pci0-slot0: Timeout:  0x0000000d | Int stat: 0x00000001
sdhci_pci0-slot0: Int enab: 0x01ff00fb | Sig enab: 0x01ff00fa
sdhci_pci0-slot0: AC12 err: 0x00000000 | Host ctl2:0x00000000
sdhci_pci0-slot0: Caps:     0x75fa32b2 | Caps2:    0x00004570
sdhci_pci0-slot0: Max curr: 0x00c80064 | ADMA err: 0x00000000
sdhci_pci0-slot0: ADMA addr:0x00000000 | Slot int: 0x00000000
sdhci_pci0-slot0: ===========================================
mmc0: CMD6 failed, RESULT: 1
mmc0: Error setting erase group 1
```
````

## Linux brings the eMMC up; what FreeBSD shows

[#1205, 2026-11-20 23:09:20 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7052851729):

````text
Thank you for reading it against the FreeBSD and Linux sources. I had reached the same reading of the first dump (a 4-byte write with argument 0, the CMD19 bus test), so your answer fits. Here is what I already have, and what I will add.

Linux test, done before your instructions, so without blacklisting mmc_block: Alpine Linux 3.24, kernel 6.18.35-0-lts, cold boot from a USB stick over the serial console. Linux brings the eMMC up without errors:

[    1.179512] sdhci-pci 0000:00:14.7: SDHCI controller found [1022:7906] (rev 1)
[    1.234743] mmc0: SDHCI controller on PCI [0000:00:14.7] using ADMA 64-bit
[    1.408006] mmc0: new high speed MMC card at address 0001
[    1.654956] mmcblk0: mmc0:0001 016GB0 14.7 GiB
[    1.656618]  mmcblk0: p1 p2

So the fault is FreeBSD's alone. debugfs mmc0/ios: clock 50 MHz, bus width 4 bits, timing spec 1 (mmc high-speed), 3.30 V, driver type B. name 016GB0, manfid 0x000011 (the BIOS shows Toshiba). Please note: because mmc_block was not blacklisted, Alpine's initramfs probed the partitions: p1 (ext4) was mounted read-only and unmounted straight away, p2 (FAT) was mounted too; afterwards "mount | grep mmcblk" printed nothing. I wrote nothing myself.

I also enabled dynamic debug for sdhci_pci and unbound/re-bound the controller: the 0x7906 branch of amd_sdhci_reset runs here, printing "mmc0: power_state=3" at each full reset, and the card came back without errors each time.

FreeBSD side, on the box: sdhci_pci.c in the sources has no entry matching 1022, amd or 7906. pciconf -lvbc shows powerspec 3 (D0 D3), MSI, no PCIe capability. A plain "devctl suspend sdhci_pci0" then "devctl resume sdhci_pci0" does not revive the controller after the failure: resume prints "Cannot issue a command (power=21 clock=390625)" and Controller timeout dumps with Present State 0x01ff0001.

After a cold power-off the card answers CMD1 and the boot reaches the bus-test timeout and the CMD6 failure; after a normal reboot it no longer answers CMD1 (debug level 2 boot: CMD0 accepted, CMD8 and CMD55 fail, four CMD1 time out, OCR 0, "No compatible cards found on bus").

I also found an old FreeBSD patch with the idea of only doing the bus test when the host says it can (people.freebsd.org/~rpaulo/patches/0016-mmc-Only-perform-the-bus-width-test-if-the-controlle.patch); it is not in these sources.

I will do your items 1 to 3 (cold boot with level 3, dumpregs after the failure, pciconf) and attach them. For item 4 I already have most of it from the test above; I can repeat it with mmc_block blacklisted if you still want lspci and the chip's oemid, date, fwrev and hwrev.
````

## A debug boot from a cold start, the registers after the failure, the chipset's revisions

[#1205, 2026-11-21 21:01:41 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7069181753):

````text
Readings 1 to 3, from a cold boot (power removed for a few seconds, then at the loader prompt: hw.mmc.debug=3 and hw.sdhci.debug=3). FreeBSD 15.1-RELEASE-p6, OPNsense 26.7.9_3, os-xgs-npu 0.1.0-alpha.15, hardware offload off. The CID lines (the card's serial number) are masked.

What I see, in my reading:

- On this cold boot the card answers. After the SD probe fails (CMD8 and CMD55 time out, as expected for an eMMC), CMD1 gets a response (OCR 0x00ff8080, then 0xc0ff8080 = ready), and CMD2, CMD3, CMD9, CMD13 and CMD7 succeed, as does the 512-byte EXT_CSD read (CMD8 with data 512). So after a cold power-off the card does answer CMD1.
- The first thing that hangs is CMD19 (opcode 0x13, 4 bytes, write, Blk size 0x7004): "Starting command opcode 0x13" at 31 s, "Controller timeout" at 41 s, with the dump we already had (Trn mode 0x03, Present 0x01ff0106, Int stat 0x01 = command complete only).
- After it, CMD14 and then CMD6 (arg 0x03af0101, four tries) all end with Interrupt 0x18000 (as I read the layout, error interrupt plus command timeout): the card does not answer any more. Then "CMD6 failed" and "Error setting erase group 1". As I read the argument, that CMD6 is a write of EXT_CSD byte 175 (ERASE_GROUP_DEF) = 1.
- Item 2, run right after the failure: Present 0x01ff0000 (no inhibit, no transfer active), Host ctl 0x00, Trn mode 0x13 (read direction set, so the last data command was CMD14), Int stat 0. So after FreeBSD's resets the controller is idle again; what stays silent is the card. My reading is that the card is left in bus-test mode; I have not checked that.
- Item 3: intsmb0 (SMBus) 1022:790b rev 0x4a, isab0 (LPC) 1022:790e rev 0x11, sdhci_pci0 1022:7906 rev 0x01. If I read Linux's amd_probe right, an SMBus 790b with a revision below 0x51 is what it calls the "CZ" generation, where it also sets the quirk that clears the Transfer Mode register before commands.
- An odd line after the failure: "mmc0: setting transfer rate to 50.000MHz (HS400 with enhanced strobe timing)". I do not know whether that is only how the timing value is printed.

Item 2, "sysctl dev.sdhci_pci.0.slot0.debug.dumpregs" right after the failure:

```
sdhci_pci0-slot0: ============== REGISTER DUMP ==============
sdhci_pci0-slot0: Sys addr: 0xe1500000 | Version:  0x00001001
sdhci_pci0-slot0: Blk size: 0x00007004 | Blk cnt:  0x00000001
sdhci_pci0-slot0: Argument: 0x00000000 | Trn mode: 0x00000013
sdhci_pci0-slot0: Present:  0x01ff0000 | Host ctl: 0x00000000
sdhci_pci0-slot0: Power:    0x0000000f | Blk gap:  0x00000000
sdhci_pci0-slot0: Wake-up:  0x00000000 | Clock:    0x00004007
sdhci_pci0-slot0: Timeout:  0x0000000d | Int stat: 0x00000000
sdhci_pci0-slot0: Int enab: 0x01ff00fb | Sig enab: 0x01ff00fb
sdhci_pci0-slot0: AC12 err: 0x00000000 | Host ctl2:0x00000000
sdhci_pci0-slot0: Caps:     0x75fa32b2 | Caps2:    0x00004570
sdhci_pci0-slot0: Max curr: 0x00c80064 | ADMA err: 0x00000000
sdhci_pci0-slot0: ADMA addr:0x00000000 | Slot int: 0x00000000
sdhci_pci0-slot0: ===========================================
```

Item 3, "pciconf -lv | grep -A4 '@pci0:0:20:'":

```
intsmb0@pci0:0:20:0:	class=0x0c0500 rev=0x4a hdr=0x00 vendor=0x1022 device=0x790b subvendor=0x1022 subdevice=0x790b
    vendor     = 'Advanced Micro Devices, Inc. [AMD]'
    device     = 'FCH SMBus Controller'
    class      = serial bus
    subclass   = SMBus
isab0@pci0:0:20:3:	class=0x060100 rev=0x11 hdr=0x00 vendor=0x1022 device=0x790e subvendor=0x1022 subdevice=0x790e
    vendor     = 'Advanced Micro Devices, Inc. [AMD]'
    device     = 'FCH LPC Bridge'
    class      = bridge
    subclass   = PCI-ISA
sdhci_pci0@pci0:0:20:7:	class=0x080501 rev=0x01 hdr=0x00 vendor=0x1022 device=0x7906 subvendor=0x1022 subdevice=0x7906
    vendor     = 'Advanced Micro Devices, Inc. [AMD]'
    device     = 'FCH SD Flash Controller'
    class      = base peripheral
    subclass   = SD host controller
```

Item 1, "grep -E 'mmc0|sdhci' /var/run/dmesg.boot" (CID lines masked):

<details>
<summary>dmesg.boot, mmc0 and sdhci lines</summary>

```
[1] sdhci_pci0: <Generic SD HCI> mem 0xfe408000-0xfe4080ff at device 20.7 on pci0
[1] sdhci_pci0-slot0: 50MHz 4bits VDD: VCCQ: 3.3V DRV: B DMA removable
[1] sdhci_pci0-slot0: ============== REGISTER DUMP ==============
sdhci_pci0-slot0: Sys addr: 0x00000000 | Version:  0x00001001
sdhci_pci0-slot0: Blk size: 0x00000200 | Blk cnt:  0x00000000
sdhci_pci0-slot0: Argument: 0x00020000 | Trn mode: 0x00000000
sdhci_pci0-slot0: Present:  0x01ff0000 | Host ctl: 0x00000016
sdhci_pci0-slot0: Power:    0x0000000b | Blk gap:  0x00000000
sdhci_pci0-slot0: Wake-up:  0x00000000 | Clock:    0x00000007
sdhci_pci0-slot0: Timeout:  0x0000000e | Int stat: 0x00000000
sdhci_pci0-slot0: Int enab: 0x03ff00ff | Sig enab: 0x02ff00ff
sdhci_pci0-slot0: AC12 err: 0x00000000 | Host ctl2:0x00000009
sdhci_pci0-slot0: Caps:     0x75fa32b2 | Caps2:    0x00004570
sdhci_pci0-slot0: Max curr: 0x00c80064 | ADMA err: 0x00000000
sdhci_pci0-slot0: ADMA addr:0xf57c8010 | Slot int: 0x00000000
sdhci_pci0-slot0: ===========================================
[1] sdhci_pci0: 1 slot(s) allocated
[1] sdhci_pci0-slot0: Card inserted
[1] mmc0: <MMC/SD bus> on sdhci_pci0
[4] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=8
[4] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=12
[4] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=1
[4] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=3
[4] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=2
[4] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=10
[5] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=4
[5] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=13
[5] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=4
[5] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=15
[5] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=10
[5] sdhci_pci0-slot0: Divider 64 for freq 390625 (base 50000000)
[5] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=1
[6] mmc0: Probing bus
[6] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=3
[6] mmc0: REQUEST: CMD0 arg 0 flags 0x40
[6] sdhci_pci0-slot0: CMD0 arg 0 flags 0x40 dlen 0 dflags 0
[6] sdhci_pci0-slot0: Starting command opcode 0000 flags 0000
[6] sdhci_pci0-slot0: Interrupt 0x1
[6] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x40
[7] sdhci_pci0-slot0: Resp: 0000 0000 0000 0000
[7] sdhci_pci0-slot0: result: 0
[7] mmc0: CMD0 RESULT: 0
[7] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=3
[7] mmc0: REQUEST: CMD8 arg 0x1aa flags 0x75
[8] sdhci_pci0-slot0: CMD8 arg 0x1aa flags 0x75 dlen 0 dflags 0
[8] sdhci_pci0-slot0: Starting command opcode 0x08 flags 0x1a
[8] sdhci_pci0-slot0: Interrupt 0x18020
[8] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x75
[8] sdhci_pci0-slot0: result: 1
[8] mmc0: CMD8 RESULT: 1
[8] mmc0: REQUEST: CMD8 arg 0x1aa flags 0x75
[9] sdhci_pci0-slot0: CMD8 arg 0x1aa flags 0x75 dlen 0 dflags 0
[9] sdhci_pci0-slot0: Starting command opcode 0x08 flags 0x1a
[9] sdhci_pci0-slot0: Interrupt 0x18020
[9] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x75
[9] sdhci_pci0-slot0: result: 1
[10] mmc0: CMD8 RESULT: 1
[10] mmc0: REQUEST: CMD8 arg 0x1aa flags 0x75
[10] sdhci_pci0-slot0: CMD8 arg 0x1aa flags 0x75 dlen 0 dflags 0
[10] sdhci_pci0-slot0: Starting command opcode 0x08 flags 0x1a
[10] sdhci_pci0-slot0: Interrupt 0x18020
[10] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x75
[11] sdhci_pci0-slot0: result: 1
[12] mmc0: CMD8 RESULT: 1
[12] mmc0: REQUEST: CMD8 arg 0x1aa flags 0x75
[12] sdhci_pci0-slot0: CMD8 arg 0x1aa flags 0x75 dlen 0 dflags 0
[12] sdhci_pci0-slot0: Starting command opcode 0x08 flags 0x1a
[12] sdhci_pci0-slot0: Interrupt 0x18020
[12] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x75
[13] sdhci_pci0-slot0: result: 1
[13] mmc0: CMD8 RESULT: 1
[13] mmc0: REQUEST: CMD55 arg 0 flags 0x15
[13] sdhci_pci0-slot0: CMD55 arg 0 flags 0x15 dlen 0 dflags 0
[13] sdhci_pci0-slot0: Starting command opcode 0x37 flags 0x1a
[13] sdhci_pci0-slot0: Interrupt 0x18020
[13] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x15
[14] sdhci_pci0-slot0: result: 1
[14] mmc0: CMD55 RESULT: 1
[14] mmc0: REQUEST: CMD55 arg 0 flags 0x15
[14] sdhci_pci0-slot0: CMD55 arg 0 flags 0x15 dlen 0 dflags 0
[14] sdhci_pci0-slot0: Starting command opcode 0x37 flags 0x1a
[14] sdhci_pci0-slot0: Interrupt 0x18020
[15] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x15
[15] sdhci_pci0-slot0: result: 1
[15] mmc0: CMD55 RESULT: 1
[16] mmc0: REQUEST: CMD55 arg 0 flags 0x15
[16] sdhci_pci0-slot0: CMD55 arg 0 flags 0x15 dlen 0 dflags 0
[16] sdhci_pci0-slot0: Starting command opcode 0x37 flags 0x1a
[16] sdhci_pci0-slot0: Interrupt 0x18020
[16] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x15
[16] sdhci_pci0-slot0: result: 1
[16] mmc0: CMD55 RESULT: 1
[16] mmc0: REQUEST: CMD55 arg 0 flags 0x15
[17] sdhci_pci0-slot0: CMD55 arg 0 flags 0x15 dlen 0 dflags 0
[17] sdhci_pci0-slot0: Starting command opcode 0x37 flags 0x1a
[17] sdhci_pci0-slot0: Interrupt 0x18020
[17] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x15
[17] sdhci_pci0-slot0: result: 1
[17] mmc0: CMD55 RESULT: 1
[17] mmc0: SD probe: failed
[18] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=8
[18] mmc0: REQUEST: CMD1 arg 0 flags 0x61
[18] sdhci_pci0-slot0: CMD1 arg 0 flags 0x61 dlen 0 dflags 0
[18] sdhci_pci0-slot0: Starting command opcode 0x01 flags 0x02
[18] sdhci_pci0-slot0: Interrupt 0x1
[18] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x61
[18] sdhci_pci0-slot0: Resp: 0xff8080 0000 0000 0000
[19] sdhci_pci0-slot0: result: 0
[19] mmc0: CMD1 RESULT: 0
[19] mmc0: MMC probe: OK (OCR: 0x00ff8080)
[19] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=9
[19] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=3
[19] mmc0: REQUEST: CMD0 arg 0 flags 0x40
[19] sdhci_pci0-slot0: CMD0 arg 0 flags 0x40 dlen 0 dflags 0
[20] sdhci_pci0-slot0: Starting command opcode 0000 flags 0000
[20] sdhci_pci0-slot0: Interrupt 0x1
[20] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x40
[20] sdhci_pci0-slot0: Resp: 0000 0000 0000 0000
[20] sdhci_pci0-slot0: result: 0
[20] mmc0: CMD0 RESULT: 0
[20] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=3
[21] mmc0: Current OCR: 0x00ff8080
[21] mmc0: REQUEST: CMD1 arg 0x40ff8080 flags 0x61
[21] sdhci_pci0-slot0: CMD1 arg 0x40ff8080 flags 0x61 dlen 0 dflags 0
[21] sdhci_pci0-slot0: Starting command opcode 0x01 flags 0x02
[21] sdhci_pci0-slot0: Interrupt 0x1
[21] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x61
[21] sdhci_pci0-slot0: Resp: 0xff8080 0000 0000 0000
[22] sdhci_pci0-slot0: result: 0
[22] mmc0: CMD1 RESULT: 0
[22] mmc0: REQUEST: CMD1 arg 0x40ff8080 flags 0x61
[22] sdhci_pci0-slot0: CMD1 arg 0x40ff8080 flags 0x61 dlen 0 dflags 0
[22] sdhci_pci0-slot0: Starting command opcode 0x01 flags 0x02
[22] sdhci_pci0-slot0: Interrupt 0x1
[22] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x61
[23] sdhci_pci0-slot0: Resp: 0xc0ff8080 0000 0000 0000
[23] sdhci_pci0-slot0: result: 0
[23] mmc0: CMD1 RESULT: 0
[23] mmc0: Probing cards
[23] mmc0: REQUEST: CMD2 arg 0 flags 0x67
[23] sdhci_pci0-slot0: CMD2 arg 0 flags 0x67 dlen 0 dflags 0
[23] sdhci_pci0-slot0: Starting command opcode 0x02 flags 0x09
[24] sdhci_pci0-slot0: Interrupt 0x1
[24] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x67
[24] sdhci_pci0-slot0: Resp: 0x11010030 0x31364742 0xXXXXXXXX 0xXXXXXXXX
[24] sdhci_pci0-slot0: result: 0
[24] mmc0: CMD2 RESULT: 0
[24] mmc0: New card detected (CID 1101003031364742XXXXXXXXXXXXXXXX)
[24] mmc0: REQUEST: CMD3 arg 0x20000 flags 0x75
[25] sdhci_pci0-slot0: CMD3 arg 0x20000 flags 0x75 dlen 0 dflags 0
[25] sdhci_pci0-slot0: Starting command opcode 0x03 flags 0x1a
[25] sdhci_pci0-slot0: Interrupt 0x1
[25] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x75
[25] sdhci_pci0-slot0: Resp: 0x500 0000 0000 0000
[25] sdhci_pci0-slot0: result: 0
[25] mmc0: CMD3 RESULT: 0
[25] mmc0: REQUEST: CMD9 arg 0x20000 flags 0x67
[26] sdhci_pci0-slot0: CMD9 arg 0x20000 flags 0x67 dlen 0 dflags 0
[26] sdhci_pci0-slot0: Starting command opcode 0x09 flags 0x09
[26] sdhci_pci0-slot0: Interrupt 0x1
[26] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x67
[26] sdhci_pci0-slot0: Resp: 0xd0270032 0x8f5903ff 0xffffffe7 0x86400000
[26] sdhci_pci0-slot0: result: 0
[26] mmc0: CMD9 RESULT: 0
[27] mmc0: New card detected (CSD d02700328f5903ffffffffe786400000)
[27] mmc0: REQUEST: CMD13 arg 0x20000 flags 0x15
[27] sdhci_pci0-slot0: CMD13 arg 0x20000 flags 0x15 dlen 0 dflags 0
[27] sdhci_pci0-slot0: Starting command opcode 0x0d flags 0x1a
[27] sdhci_pci0-slot0: Interrupt 0x1
[27] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x15
[27] sdhci_pci0-slot0: Resp: 0x700 0000 0000 0000
[28] sdhci_pci0-slot0: result: 0
[28] mmc0: CMD13 RESULT: 0
[28] mmc0: REQUEST: CMD7 arg 0x20000 flags 0x1d
[28] sdhci_pci0-slot0: CMD7 arg 0x20000 flags 0x1d dlen 0 dflags 0
[28] sdhci_pci0-slot0: Starting command opcode 0x07 flags 0x1b
[28] sdhci_pci0-slot0: Interrupt 0x3
[28] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x1d
[29] sdhci_pci0-slot0: Resp: 0x700 0000 0000 0000
[29] sdhci_pci0-slot0: result: 0
[29] mmc0: CMD7 RESULT: 0
[29] mmc0: REQUEST: CMD8 arg 0 flags 0x35 data 512
[29] sdhci_pci0-slot0: CMD8 arg 0 flags 0x35 dlen 512 dflags 0x2
[29] sdhci_pci0-slot0: Blk size: 0x00007200 | Blk cnt:  0x00000001
[29] sdhci_pci0-slot0: Starting command opcode 0x08 flags 0x3a
[30] sdhci_pci0-slot0: Interrupt 0x3
[30] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0x35
[30] sdhci_pci0-slot0: Resp: 0x900 0000 0000 0000
[30] sdhci_pci0-slot0: result: 0
[30] mmc0: CMD8 RESULT: 0
[30] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=2
[30] mmc0: REQUEST: CMD19 arg 0 flags 0x35 data 4
[31] sdhci_pci0-slot0: CMD19 arg 0 flags 0x35 dlen 4 dflags 0x1
[31] sdhci_pci0-slot0: Blk size: 0x00007004 | Blk cnt:  0x00000001
[31] sdhci_pci0-slot0: Starting command opcode 0x13 flags 0x3a
[41] sdhci_pci0-slot0: Controller timeout
[41] sdhci_pci0-slot0: ============== REGISTER DUMP ==============
sdhci_pci0-slot0: Sys addr: 0xe1500004 | Version:  0x00001001
sdhci_pci0-slot0: Blk size: 0x00007004 | Blk cnt:  0x00000001
sdhci_pci0-slot0: Argument: 0x00000000 | Trn mode: 0x00000003
sdhci_pci0-slot0: Present:  0x01ff0106 | Host ctl: 0x00000003
sdhci_pci0-slot0: Power:    0x0000000f | Blk gap:  0x00000000
sdhci_pci0-slot0: Wake-up:  0x00000000 | Clock:    0x00004007
sdhci_pci0-slot0: Timeout:  0x0000000d | Int stat: 0x00000001
sdhci_pci0-slot0: Int enab: 0x01ff00fb | Sig enab: 0x01ff00fa
sdhci_pci0-slot0: AC12 err: 0x00000000 | Host ctl2:0x00000000
sdhci_pci0-slot0: Caps:     0x75fa32b2 | Caps2:    0x00004570
sdhci_pci0-slot0: Max curr: 0x00c80064 | ADMA err: 0x00000000
sdhci_pci0-slot0: ADMA addr:0x00000000 | Slot int: 0x00000000
sdhci_pci0-slot0: ===========================================
[43] mmc0: CMD19 RESULT: 1
[43] mmc0: REQUEST: CMD14 arg 0 flags 0x35 data 4
[43] sdhci_pci0-slot0: CMD14 arg 0 flags 0x35 dlen 4 dflags 0x2
[44] sdhci_pci0-slot0: Blk size: 0x00007004 | Blk cnt:  0x00000001
[44] sdhci_pci0-slot0: Starting command opcode 0x0e flags 0x3a
[44] sdhci_pci0-slot0: Interrupt 0x18000
[44] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x35
[44] sdhci_pci0-slot0: result: 1
[44] mmc0: CMD14 RESULT: 1
[44] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=2
[45] mmc0: REQUEST: CMD6 arg 0x3af0101 flags 0x1d
[45] sdhci_pci0-slot0: CMD6 arg 0x3af0101 flags 0x1d dlen 0 dflags 0
[45] sdhci_pci0-slot0: Starting command opcode 0x06 flags 0x1b
[45] sdhci_pci0-slot0: Interrupt 0x18000
[45] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x1d
[45] sdhci_pci0-slot0: result: 1
[45] mmc0: CMD6 RESULT: 1
[46] mmc0: REQUEST: CMD6 arg 0x3af0101 flags 0x1d
[46] sdhci_pci0-slot0: CMD6 arg 0x3af0101 flags 0x1d dlen 0 dflags 0
[46] sdhci_pci0-slot0: Starting command opcode 0x06 flags 0x1b
[46] sdhci_pci0-slot0: Interrupt 0x18000
[46] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x1d
[46] sdhci_pci0-slot0: result: 1
[46] mmc0: CMD6 RESULT: 1
[47] mmc0: REQUEST: CMD6 arg 0x3af0101 flags 0x1d
[47] sdhci_pci0-slot0: CMD6 arg 0x3af0101 flags 0x1d dlen 0 dflags 0
[47] sdhci_pci0-slot0: Starting command opcode 0x06 flags 0x1b
[47] sdhci_pci0-slot0: Interrupt 0x18000
[47] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x1d
[47] sdhci_pci0-slot0: result: 1
[47] mmc0: CMD6 RESULT: 1
[48] mmc0: REQUEST: CMD6 arg 0x3af0101 flags 0x1d
[48] sdhci_pci0-slot0: CMD6 arg 0x3af0101 flags 0x1d dlen 0 dflags 0
[48] sdhci_pci0-slot0: Starting command opcode 0x06 flags 0x1b
[48] sdhci_pci0-slot0: Interrupt 0x18000
[48] sdhci_pci0-slot0: sdhci_finish_command: called, err 1 flags 0x1d
[48] sdhci_pci0-slot0: result: 1
[48] mmc0: CMD6 RESULT: 1
[49] mmc0: CMD6 failed, RESULT: 1
[49] mmc0: Error setting erase group 1
[49] mmc0: REQUEST: CMD7 arg 0 flags 0
[49] sdhci_pci0-slot0: CMD7 arg 0 flags 0 dlen 0 dflags 0
[49] sdhci_pci0-slot0: Starting command opcode 0x07 flags 0000
[49] sdhci_pci0-slot0: Interrupt 0x1
[49] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0000
[50] sdhci_pci0-slot0: Resp: 0000 0000 0000 0000
[50] sdhci_pci0-slot0: result: 0
[50] mmc0: CMD7 RESULT: 0
[50] mmc0: REQUEST: CMD7 arg 0 flags 0
[50] sdhci_pci0-slot0: CMD7 arg 0 flags 0 dlen 0 dflags 0
[50] sdhci_pci0-slot0: Starting command opcode 0x07 flags 0000
[50] sdhci_pci0-slot0: Interrupt 0x1
[51] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0000
[51] sdhci_pci0-slot0: Resp: 0000 0000 0000 0000
[51] sdhci_pci0-slot0: result: 0
[51] mmc0: CMD7 RESULT: 0
[51] sdhci_pci0-slot0: sdhci_generic_write_ivar: var=1
[51] mmc0: setting transfer rate to 50.000MHz (HS400 with enhanced strobe timing)
[51] mmc0: REQUEST: CMD7 arg 0 flags 0
[52] sdhci_pci0-slot0: CMD7 arg 0 flags 0 dlen 0 dflags 0
[52] sdhci_pci0-slot0: Starting command opcode 0x07 flags 0000
[52] sdhci_pci0-slot0: Interrupt 0x1
[52] sdhci_pci0-slot0: sdhci_finish_command: called, err 0 flags 0000
[52] sdhci_pci0-slot0: Resp: 0000 0000 0000 0000
[52] sdhci_pci0-slot0: result: 0
[52] mmc0: CMD7 RESULT: 0
```

</details>

Next I will update to 0.2.0-alpha.1 and report in #1204. Tell me if you want any other reading from a cold boot.
````

## The Status LED at cold boots and warm reboots

[#1205, 2026-11-21 22:40:35 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7070347308):

````text
Follow-up on the red Status LED (I mentioned it in #1204). XGS 87, OPNsense 26.7.9_3, os-xgs-npu 0.2.0-alpha.1, LED watched from the BIOS text onwards:

- cold boot (power removed for 10 s), normal: green
- warm reboot right after it (FreeBSD had touched the eMMC): red, already while the BIOS text is shown, i.e. before FreeBSD starts
- cold boot with hint.sdhci_pci.0.disabled="1" in /boot/loader.conf.local (dmesg shows no sdhci or mmc lines): green
- warm reboot with the hint: green

Earlier warm reboots without the hint were red as well (for example the one after the update), and cold boots, with or without debug, were green. So with FreeBSD kept off the controller the LED stays green across warm reboots; after FreeBSD's failed bring-up (the CMD19 timeout, the card silent afterwards) it turns red at the next warm reboot. My reading: the BIOS checks the eMMC at power-on (it prints "eMMC: Toshiba 016GB0 16GB") and flags it when the card is left in that state; Sophos documents a red solid Status LED as "storage or boot failure" for this model. Not verified: I did not look at the BIOS's own message in the cold versus warm case, and each case is one sample. If it holds, the fixed driver should also fix the LED; I will check when I can try it. Meanwhile I leave the hint in place, and I will remove it before trying the fixed driver.
````

## fchemmc: the first boots with it

[#1205, 2026-11-22 07:34:36 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7075996567):

````text
fchemmc works on the XGS 87 here. Test on OPNsense 26.7.9_3 (FreeBSD 15.1-RELEASE-p6), channel main, os-xgs-npu 5067ae59632d (6 changes after 0.2.0-alpha.1).

Order of what I did. I had removed hint.sdhci_pci.0.disabled yesterday, so FreeBSD's own driver had probably been touching the eMMC at the boots since. I put the hint back (one line in /boot/loader.conf.local), updated from XGS: Updates and warm-rebooted.
- install-build.log: "fchemmc: installed /boot/modules/fchemmc.ko, built for FreeBSD 15.1-RELEASE-p6 stable/26.7-n284285-1633399de9dd SMP" and "fchemmc: /boot/loader.conf.d/fchemmc.conf loads it at the next boot". After the update loader.conf.local still has my single hint line.
- First boot after the update, warm: fchemmc0 takes the controller ("4-bit bus at most, 50 MHz at most, no bus test, Transfer Mode cleared before commands"), no error, but "mmc0: No compatible cards found on bus" at 4 s. My reading is that the card was already silent from the earlier boots with FreeBSD's driver; a warm reboot did not bring it back.
- Then a full power-off (power removed about 10 s) and boot: the card is there (log below).
- Then a warm reboot right after: same dmesg, mmcsd0 present, no errors. Status LED green from the BIOS text on, at the cold boot and at the warm reboot.

dmesg | grep -E 'fchemmc|mmc|sdhci' (serial masked), identical at the cold boot and at the warm reboot:
[1] fchemmc0: <AMD FCH SD/eMMC Controller> mem 0xfe408000-0xfe4080ff at device 20.7 on pci0
[1] fchemmc0: 4-bit bus at most, 50 MHz at most, no bus test, Transfer Mode cleared before commands
[1] mmc0: <MMC/SD bus> on fchemmc0
[4] mmcsd0: 16GB <MMCHC 016GB0 0.0 SN XXXXXXXX MFG 08/2022 by 17 0x0000> at mmc0 50.0MHz/4bit/65535-block
[4] mmcsd0boot0: 4MB partition 1 at mmcsd0
[4] mmcsd0boot1: 4MB partition 2 at mmcsd0
[4] mmcsd0rpmb: 4MB partition 3 at mmcsd0

ls /dev/mmcsd*: mmcsd0 mmcsd0boot0 mmcsd0boot1 mmcsd0rpmb mmcsd0s1 mmcsd0s2

sysctl dev.fchemmc.0 (the same values at the cold boot and at the warm reboot): d0_failed 0, d3_cycles 1, no_soft_reset 1, bus_test 4, clear_transfer_mode 1, slot0.quirks 0.

gpart show mmcsd0:
=>      63  30777281  mmcsd0  MBR  (15G)
        63  30367681          - free -  (14G)
  30367744    278528       1  linux-data  (136M)
  30646272    131072       2  linux-data  (64M)

dumpregs after the cold boot: Present 0x01ff0000, Host ctl 0x00000006, Int stat 0, Caps 0x75fa32b2 (idle, no inhibit, no error).

I did not mount, format or write anything. Two questions: I keep the hint for now (fchemmc takes the controller anyway); and when I put the Channel back to Releases, does fchemmc stay installed and loaded until a release includes it? I will switch back after your answer, unless you want more readings on main.
````

## The system installed onto the eMMC

[#1205, 2026-11-23 21:07:17 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7114031087):

````text
Install onto the eMMC from the image built from 0.2.0-alpha.1.1 (OPNsense 26.7, console 38400, driver latest, no front panel). I took out the USB disk my system ran on, wrote the image to a stick, powered off fully (power removed about 10 s) and booted the stick. I did not check dmesg before installing. Install (ZFS, stripe), mmcsd0 alone ticked. The BIOS started from the eMMC by itself.

Readings after the first boot and after a warm reboot (identical both times; serial masked), with both USB sticks out, so the system runs from the eMMC (the storage LED on the front is active; it was off while the system ran from USB):
dmesg | grep -E 'fchemmc|mmc': fchemmc0 takes the controller ("4-bit bus at most, 50 MHz at most, no bus test, Transfer Mode cleared before commands"), mmcsd0: 16GB <MMCHC 016GB0 0.0 SN XXXXXXXX MFG 08/2022 by 17 0x0000> at mmc0 50.0MHz/4bit/65535-block, with boot0, boot1 and rpmb.
zpool status: zroot ONLINE, mmcsd0p4 ONLINE, 0 read, 0 write, 0 checksum errors.
ls -d /boot/kernel*: /boot/kernel /boot/kernel.emmc-good
find /boot -name fchemmc.ko: /boot/kernel.emmc-good/fchemmc.ko and /boot/modules/fchemmc.ko
Status LED: green, solid, from the BIOS text, at the first boot and after the warm reboot.

Next I will do the kernel update from System: Firmware and report.
````

## A kernel update with the system on the eMMC

[#1205, 2026-11-23 21:33:52 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7114626869):

````text
Kernel update on the eMMC system, from System: Firmware, with the system on the eMMC and both USB sticks out. I started it at about 22:10 and the box was back at about 22:26 (local time, UTC+1; the kernel follower built at 22:22:29). It restarted by itself and came back without my touching the boot menu.

After it:
uname -a: FreeBSD OPNsense.internal 15.1-RELEASE-p6 FreeBSD 15.1-RELEASE-p6 stable/26.7-n284285-1633399de9dd SMP amd64. System: Firmware shows opnsense 26.7.9_3. I did not record the kernel before the update; the image's was older, as you said, and /boot/kernel.old now exists and did not before.
dmesg | grep -E 'fchemmc|mmc' (serial masked): the same lines as before: fchemmc0 takes the controller ("4-bit bus at most, 50 MHz at most, no bus test, Transfer Mode cleared before commands"), mmcsd0: 16GB <MMCHC 016GB0 0.0 SN XXXXXXXX MFG 08/2022 by 17 0x0000> at mmc0 50.0MHz/4bit/65535-block, with boot0, boot1 and rpmb.
zpool status: zroot ONLINE, mmcsd0p4 ONLINE, 0 read, 0 write, 0 checksum errors.
ls -d /boot/kernel*: /boot/kernel /boot/kernel.emmc-good /boot/kernel.old
find /boot -name fchemmc.ko: /boot/kernel.emmc-good/fchemmc.ko, /boot/modules/fchemmc.ko, /boot/kernel.old/fchemmc.ko. There is none under /boot/kernel itself; the system runs with the one in /boot/modules. I do not know if that is intended.
XGS: Updates: Installed v0.2.0-alpha.1.1 (18afcbdfe0ab, image); Driver: "Built for the kernel the next boot takes", built for 26.7-n284285-1633399de9dd, next boot the same, last run of the kernel follower: matches (22:25:17), last built 22:22:29.
Status LED: green after the update, as before.

Separate from the above, a suggestion, not a bug. The XGS 87's only internal storage is a 16 GB Toshiba eMMC, and Sophos lists this model as having no on-box reporting, so its logs are meant to live off the box. From the raw EXT_CSD that Linux gave me on my unit, before OPNsense ran on it (my own reading of the bytes, checked against known fields, and of the JEDEC encoding): DEVICE_LIFE_TIME_EST_TYP_A is 0x02, i.e. 10-20% of the estimated life already used, PRE_EOL_INFO 0x01 (normal), TYP_B 0x00. OPNsense writes much more by default (logs, RRD, Netflow and so on).
Would it make sense for os-xgs-npu, on a system installed on the eMMC, to (1) show that wear estimate on XGS: Overview, and (2) include, in the recommended settings or in what an eMMC install applies, the ones that cut writes: RAM disks for /var and /tmp, a short log retention, RRD backup on power-off, remote syslog? Overview's recommended settings today are all about acceleration. How OPNsense writes is not the project's, I know; I only think the eMMC models need it more than the others. I can send the raw EXT_CSD if useful.
````

Not kept here, as they carry no reading: a plan for the install
([#1205, 2026-11-23 16:10:08 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7106715187))
and two notes of thanks
([2026-11-24 18:15:20 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7140382293),
[2026-12-07 17:30:16 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7490448699)).
