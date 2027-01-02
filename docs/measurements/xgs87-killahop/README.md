<!-- reviewed: 2027-01-02 -->
# Work on killahop's XGS 87: its eMMC under FreeBSD, and IPsec in its coprocessor's engine

There is no XGS 87 in the lab. Everything measured on this page was run by
[killahop](https://github.com/killahop) on killahop's own XGS 87 (board AMDA0200-0001, revision 09),
from 2026-11-20 on, and posted in
[#1205](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205) for the eMMC,
[#1218](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218) for its EXT_CSD and
[#1204](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204) for the rest; what explains it is
the developer's answers there. killahop is among the README's
[Contributors](../../../README.md#contributors).

The readings are killahop's own files, under killahop's copyright and
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as killahop agreed in
[#1218 on 2026-12-20](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7886156271):

| file | what it holds |
|---|---|
| [emmc.md](emmc.md) | from #1205: the eMMC under FreeBSD, from the fault to the install onto it and a kernel update with the system on it |
| [ext-csd.md](ext-csd.md) | from #1218: the eMMC's EXT_CSD, its 512 bytes read by Linux and then by FreeBSD, and the rows XGS: Overview makes of them |
| [appliance.md](appliance.md) | from #1204: the appliance report, the coprocessor's counters, the updates, the Status LED, a bridge found in the configuration and the IPsec test |

## The eMMC, from a fault to the system disk

- **2026-11-20.** On OPNsense 26.7 the installer listed no internal disk. FreeBSD 15.1 attached the
  eMMC's controller, the AMD FCH SD/eMMC controller (PCI 1022:7906), as `<Generic SD HCI>`, and
  the card did not come up: a controller timeout, then `mmc0: CMD6 failed` and
  `Error setting erase group 1`. The appliance ran from a USB disk.
- **The same day,** Linux - Alpine 3.24, kernel 6.18.35 - brought the same eMMC up on the same
  controller with no error, at 4 bits and 50 MHz in high speed
  ([#1205, 2026-11-20](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7052851729)).
  So the fault was FreeBSD's.
- **2026-11-21.** A debug boot from a cold start: the card answers every command up to the EXT_CSD
  read, and the write of FreeBSD's bus-width test (CMD19) never completes; after it the card answers
  nothing until its power is removed. With it came the registers after the failure, the chipset's
  revisions (its SMBus, 1022:790b, at revision 0x4a) and the Status LED: red at warm reboots after
  FreeBSD had touched the eMMC, green at cold boots and at a warm reboot with FreeBSD kept off it.
  These readings are what fchemmc, os-xgs-npu's own driver for this controller, was built on:
  [the finding](../../findings/the-emmc-of-the-xgs-87-and-the-bus-test.md) says how.
- **2026-11-22.** fchemmc from `main`, its first boots: after a power-off, `mmcsd0` at 50 MHz and 4
  bits with its boot and RPMB partitions, no error, and the Status LED green at the cold boot and
  after a warm reboot. A first warm boot after the update had found no card: the boots before it,
  with FreeBSD's own driver, had left the card silent, and only a power-off brings it back. The first
  XGS 87 with its eMMC in FreeBSD
  ([#1205, 2026-11-22](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7082695512)).
- **2026-11-23.** The system installed onto the eMMC - ZFS, stripe, `mmcsd0` alone - from an image
  built from 0.2.0-alpha.1.1. The BIOS started it from the eMMC by itself, and `zroot` was ONLINE
  with no error at the first boot and after a warm reboot. Then a kernel update from System: Firmware
  with the system on the eMMC: the kernel follower built fchemmc for the new kernel, the appliance
  came back by itself, and `kernel.old` and `kernel.emmc-good` each kept a build of their own. The
  first XGS 87 installed onto its own eMMC, started from it and taken through a kernel update on it
  ([#1205, 2026-11-24](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1205#issuecomment-7135395100)).
- **Since,** by killahop's opening post of #1204 as last edited on 2026-12-14: OPNsense updated to
  26.7.10p2 (FreeBSD 15.1-RELEASE-p7) and the plugin to v0.2.0-alpha.3.1, the appliance starting
  from the eMMC with fchemmc and npuep loaded after each.

## The EXT_CSD, read from user space on FreeBSD

- **2026-11-24.** The raw EXT_CSD as Linux printed it at the eMMC's first Linux boot, before
  OPNsense ran on it, with killahop's own decoding, which the developer's reading of the same bytes
  confirmed ([#1218, 2026-12-07](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7494185542)):
  EXT_CSD_REV 0x08, SEC_COUNT 0x01d5a000 (14.7 GiB), BOOT_SIZE_MULT 0x20 (4 MiB), PRE_EOL_INFO 0x01
  (normal), DEVICE_LIFE_TIME_EST_TYP_A 0x02 (10 to 20 % of the estimated life used) and
  DEVICE_LIFE_TIME_EST_TYP_B 0x00 (not defined by this part).
- **2026-12-11.** The same 512 bytes read on FreeBSD from user space, with the system on the eMMC
  (OPNsense 26.7.10p2, v0.2.0-alpha.3.1). The script the developer posted in #1218 that day sends
  CMD8 (SEND_EXT_CSD) through mmcsd(4)'s `MMC_IOC_CMD` ioctl on `/dev/mmcsd0`, and fchemmc, the
  controller's driver, passes it on to the controller unchanged. No error and no hang, and the same
  life-time bytes after the weeks under OPNsense: still 10 to 20 %. That read had not been run on an
  XGS 87 before; it was the open point of #1218.
- **2027-01-02.** The rows that 1.0.0-beta.2 shows of it on XGS: Overview, on the same eMMC: `mmcsd0`,
  eMMC 5.1, 14.68 GB, type A 10 to 20 % used, type B not defined by the card, the reserved blocks
  normal, as in both readings. Their links opened the right pages, the system log had nothing new about
  the card, and `verify.sh` passed all 15 of its checks. One row was easy to misread: "/var/log RAM
  disk - on" was what is suggested, and read like what is set. It names both since
  ([#1218, 2027-01-02](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-8314526766)).

Three of the 512 bytes differ between the two readings. None of them is wear: two are settings Linux
makes when it brings the card up and FreeBSD does not, and one is a count the card keeps, as the
developer explained them in
[#1218 on 2026-12-13](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7677413490):

| byte | field | Linux | FreeBSD | why they differ |
|--:|---|:-:|:-:|---|
| 34 | POWER_OFF_NOTIFICATION | 0x01 | 0x00 | on a card of EXT_CSD_REV 6 or later - this one is 8 - Linux sets it at start-up, telling the card that the host will warn it before cutting the power, and writes that warning into the same byte when it suspends or shuts down; FreeBSD's mmc(4) and mmcsd(4) never write it |
| 161 | HPI_MGMT | 0x01 | 0x00 | Linux sets it to switch on the card's High Priority Interrupt when the card has one, and this one has (byte 503, HPI_FEATURES, is 0x01 in both readings); FreeBSD never writes it |
| 242 | CORRECTLY_PRG_SECTORS_NUM, the lowest of its bytes 242 to 245 | 0x00 | 0x48 | a count of correctly programmed sectors that the card keeps itself, which neither driver touches; bytes 243 to 245 are 0 in both readings, so it reads 72 |

So the life-time bytes are the ones to trust, and the two readings agree on them.

The FreeBSD line as posted is 1030 hex characters, not 1024. The script prints exactly 512 bytes, so
three zero bytes went in afterwards, somewhere in the run of zeros from byte 309 to 485. With them
taken out only bytes 34, 161 and 242 differ.

~~The wear estimate on XGS: Overview that #1218 is about is not on `main` yet.~~ It is decoded by
`scripts/xgs/ext_csd.py`, and its test, `tools/test-ext-csd.py`, uses killahop's Linux line as it is, exactly 1024 characters, read from
[ext-csd.md](ext-csd.md), so that the decoding is checked without the appliance; `tools/test-emmc.py`
answers the read `scripts/xgs/emmc.py` sends with the same bytes
([the system on an eMMC](../../guide/writes-to-the-emmc.md)). The read itself has not run on an XGS 87
by that script yet.

## IPsec in the coprocessor's engine, first on an XGS 87

On 2026-11-24 killahop tried a site-to-site tunnel - AES-CBC with HMAC-SHA2-256, NAT-T, the WAN
behind another router - with the engine off, then on: the first test of IPsec in the coprocessor's
engine on an XGS 87
([#1204, 2026-11-24](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7146106130)).

- With the engine off: no association on it, the tunnel's two not taken. With "IPsec in the
  coprocessor's engine" and "Outbound tunnel flows forwarded by the coprocessor" ticked and a
  reboot: the engine on, both associations on it (one to encrypt, one to decrypt), each "Encrypted by
  hardware" on npup2, and the tunnel back by itself after the reboot.
- The traffic was counted on the engine: for an iperf3 run that received 112 MB, the decrypting
  association counted 116.7 MB and 86,573 packets. None of the counters that moved is an error or a
  drop.
- What it does not show is that the engine is faster: the lines limit the test, an upload of
  18 Mbit/s at killahop's end and a line of unknown speed at the other. Four runs with the engine on
  gave 46.8, 62.1, 30.6 and 50.7 Mbit/s, the one run with it off 27.5.
- TCP retransmitted more in the runs with the engine on - 391, 1,400, 59 and 1,407, against 14 - and
  these runs cannot tell why: TCP retransmits whenever it sends faster than the slowest link on the
  path takes, and those were the faster runs
  ([#1204, 2026-12-07](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1204#issuecomment-7494184866)).
  The same fixed rate below what the lines carry, with the engine on and then off, would tell the
  line from the engine; killahop's opening post of #1204 lists that run as not made yet.

## The rest of the report

[appliance.md](appliance.md) keeps the rest of killahop's report, each part answered in #1204: two
drop counters that rise with the driver's heartbeat every 5 seconds, not with the traffic; a bridge
made at the live stick's first boot that held the WAN and the management link, taken out by
killahop; and the Front panel's XGS 87, drawn again from killahop's photographs of the appliance's
back (os-linkhealth 1.0.9).
