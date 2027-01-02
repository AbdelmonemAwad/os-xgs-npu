<!-- reviewed: 2027-01-02 -->
# Readings from killahop's XGS 87: the eMMC's EXT_CSD, by Linux, by FreeBSD and on XGS: Overview

Copyright (c) 2026 killahop ([github.com/killahop](https://github.com/killahop)). Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): anyone may use it, naming killahop as its
author.

What killahop read on their own XGS 87 and posted in
[#1218](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218), kept here as killahop agreed in
[#1218 on 2026-12-20](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7886156271).
Each block is one of killahop's posts, whole and as posted; the line above it names the post and the
time it was posted, in UTC. Nothing in them was masked or changed; the picture at the end of the last one
is not kept here.

## Read by Linux, before OPNsense ran on the eMMC

[#1218, 2026-11-24 18:14:22 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7140358633):

````text
The raw EXT_CSD you asked for, as printed by Linux (Alpine 3.24, kernel 6.18.35-0-lts, booted from a USB stick) with "cat /sys/kernel/debug/mmc0/mmc0:0001/ext_csd" on my XGS 87. That was the first boot of this eMMC under Linux, before OPNsense ran on it; I only read it. 1024 hex characters (512 bytes), one line:

0000000000000000000000000000000039030070750000707500000000000000000101000000000000000000000000000000000000000000000000000a000001000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000000000000000000000000000000000000000000570700070100000000151f20000000000000010000000000000000010100050000000008000200571f0a0abbbb5555001e00460078000100a0d50110140a09070101110808200007f7f35501006400bbbbbb66011e0000000000320a00100000cc03000000000000000100010808010200000000000000000000000000000000000000000000000000000000000000000000000000001f0100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001ffffffff00000103007f0003013f3f01010100000000000000

My own reading, checked against fields I know: byte 192 EXT_CSD_REV 0x08, bytes 212-215 SEC_COUNT 0x01d5a000 (about 14.7 GiB), byte 226 BOOT_SIZE_MULT 0x20 (4 MiB, as the boot partitions). Then byte 267 PRE_EOL_INFO 0x01, byte 268 DEVICE_LIFE_TIME_EST_TYP_A 0x02, byte 269 DEVICE_LIFE_TIME_EST_TYP_B 0x00. I read TYP_A 0x02 as 10-20% of the estimated life used, from memory of the JEDEC encoding. As far as I can tell it holds no serial number (that is in the CID, which I did not read).
````

## Read by FreeBSD from user space, through fchemmc, with the system on the eMMC

[#1218, 2026-12-11 17:48:57 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7629442418):

````text
Step 1 done, thank you for the script. On my XGS 87 (OPNsense 26.7.10p2, plugin v0.2.0-alpha.3.1, system on the eMMC), run as root in an SSH session, "python3 ext_csd.py" read the EXT_CSD through /dev/mmcsd0 and nothing went wrong: no error, no hang, the box went on as before. I ran "sync" just before.

It printed EXT_CSD_REV 0x08, PRE_EOL_INFO 0x01, DEVICE_LIFE_TIME_EST_TYP_A 0x02 and TYP_B 0x00, the same life-time bytes as in my Linux reading, so it is still 10-20 % after the weeks under OPNsense.

The 512 bytes (1024 hex characters), one line:

0000000000000000000000000000000039030070750000707500000000000000000100000000000000000000000000000000000000000000000000000a000001000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000000000000000000000000000000000000000000570700070000000000151f20000000000000010000000000000000010100050000000008000200571f0a0abbbb5555001e00460078000100a0d50110140a09070101110808200007f7f35501006400bbbbbb66011e4800000000320a00100000cc03000000000000000100010808010200000000000000000000000000000000000000000000000000000000000000000000000000001f0100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001ffffffff00000103007f0003013f3f01010100000000000000

Compared with the Linux reading, 3 bytes out of 512 differ: byte 34 (0x01 on Linux, 0x00 here), byte 161 (0x01 on Linux, 0x00 here) and byte 242 (0x00 on Linux, 0x48 here). I do not know what they hold. Everything else, including bytes 192, 212-215, 226 and 267-269, is the same.

I will go on to step 2 when I can.
````

## Shown on XGS: Overview, with 1.0.0-beta.2

[#1218, 2027-01-02 19:10:15 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-8314526766):

````text
Tried 1.0.0-beta.2 on my XGS 87 (from 1.0.0-beta.1, Releases channel, then a reboot). verify.sh: 15 passed, 0 failed, 0 worth a look.

XGS: Overview, System disk (screenshot attached):
1. eMMC: mmcsd0, eMMC 5.1, 14.68 GB - matches my earlier readings.
2. Estimated life used: type A 10-20 %, type B not defined by the card - same as my last reading.
3. Reserved blocks: normal.
4. Settings that write less: the three links open the right pages (System > Settings > Miscellaneous for the two RAM disks, Reporting: Health). One thing: I read "/var/log RAM disk - on" as the current state, and it is not: df shows /var/log and /tmp on zroot, so the RAM disks are off here. I understand now that the line is the suggested value, but it reads like the current state. Something like "Suggested: on" might avoid the confusion.
5. Nothing odd in the system log for mmcsd0: only the usual lines when the card is found at boot, no errors. The page opened as fast as before.

Thank you!
````

Not kept here, as they carry no reading: killahop's question about a first contribution
([#1218, 2026-12-11 11:40:44 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7619214216)),
the agreement to these files
([#1218, 2026-12-20 11:49:58 UTC](https://github.com/AbdelmonemAwad/os-xgs-npu/issues/1218#issuecomment-7886156271))
and two short answers of 2026-12-31.
