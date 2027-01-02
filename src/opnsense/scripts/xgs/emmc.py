#!/usr/local/bin/python3
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
#
"""
The system disk where it is an eMMC, for XGS: Overview: the wear the card estimates for itself, and the
settings that cut what is written to it.

    emmc.py     as JSON: {"emmc": false} where no disk of the root filesystem is an eMMC; else the
                disk, its EXT_CSD decoded by ext_csd.py or why it was not read, and the settings

WHERE. scripts/xgs/system-disk.sh follows the root filesystem down to the disks it lies on, and an
mmcsdN among them is an eMMC that FreeBSD's mmcsd(4) holds - on the XGS 87, its internal eMMC, reached
through fchemmc, this plugin's driver of its controller (contrib/fchemmc). A system on a USB disk or an
SSD gives {"emmc": false}, whatever else the appliance carries, and nothing is read.

HOW THE CARD IS READ. FreeBSD 15.1 has no sysctl and no program in its base system that gives the
EXT_CSD of a card mmcsd(4) holds: mmcsd keeps its own copy (sc->ext_csd in sys/dev/mmc/mmcsd.c) and
shows none of it, and camcontrol's mmcsdcmd is for MMCCAM, an option the GENERIC kernel does not carry
(releng/15.1's sources, read on 2026-12-23). What it has is mmcsd's MMC_IOC_CMD ioctl on /dev/mmcsdN
(sys/dev/mmc/mmc_ioctl.h; mmcsd_ioctl() and mmcsd_ioctl_cmd() in mmcsd.c), which sends one command to
the card and hands back its answer and its data. This sends CMD8, SEND_EXT_CSD - the read of one block
of 512 bytes that mmc(4) itself sends when the card attaches - on a descriptor opened read-only,
through which mmcsd refuses any command that writes (EBADF). It needs root (priv_check, PRIV_DRIVER),
which configd is, and it waits for the bus as the disk's own reads and writes do (MMCBUS_ACQUIRE_BUS).

    struct mmc_ioc_cmd, 72 bytes: write_flag, is_acmd, opcode, arg, response[4], flags, blksz,
    blocks, __spare[4], __pad, and data_ptr at 64; MMC_IOC_CMD, _IOWR('M', 0, struct mmc_ioc_cmd),
    is 0xc0484d00; the flags, MMC_RSP_R1 | MMC_CMD_ADTC, are 0x35 (sys/dev/mmc/mmcreg.h)

The same read, sent by the script posted in #1218, answered with no error on killahop's XGS 87 on
2026-12-11, with its system on that eMMC (OPNsense 26.7.10p2): their FreeBSD reading in
docs/measurements/xgs87-killahop/ext-csd.md. This file's own read said the same there on 2027-01-02,
with 1.0.0-beta.2. The card is read at each call and the answer kept nowhere: a file kept for it on the
system disk would be one more write to the eMMC.

THE SETTINGS that cut writes to the eMMC, as config.xml holds them now, each with what it would be and
whether it waits for a reboot - and, for the two RAM disks, whether one is mounted now, which tells a
setting saved since the boot. docs/guide/writes-to-the-emmc.md says what each one cuts and costs, from
OPNsense's own sources:

    var_log_ram     System: Settings: Miscellaneous, "/var/log RAM disk" (system/use_mfs_var): on;
                    rc.subr.d/var mounts the memory disk at boot
    tmp_ram         the same page, "/tmp RAM disk" (system/use_mfs_tmp): on; rc.subr.d/tmp, at boot
    swap_file       the same page, "Swap file" (system/use_swap_file): off; rc.subr.d/swapon makes
                    /usr/swap0, 2 GB, at boot while it is on
    remote_log      System: Settings: Logging, Remote: one enabled target at least
                    (OPNsense/Syslog/destinations/destination)
    logs_kept       System: Settings: Logging, "Maximum preserved files"
                    (OPNsense/Syslog/general/maxpreserve, 31 when unset): 7 or fewer; neither of these
                    two writes less by itself: they belong to a /var/log in memory, which a reboot
                    empties and old logs fill, and are said to differ only while that RAM disk is on
    health_graphs   Reporting: Health, its settings' "Enabled" (OPNsense/SystemHealth/enabled, on when
                    unset): off; while it is on its collector runs every minute
    netflow_local   Reporting: NetFlow, "Capture local" (OPNsense/Netflow/collect/enable, off when
                    unset): off

XGS: Overview lists those that differ, each with a link to its page. Nothing here changes one, and
neither does Apply recommended, which sets XGS: Settings' own and nothing of OPNsense's.

MOUNTS, XGS_EMMC_CONFIG, SYSTEMDISK and XGS_EMMC_DEV name stand-ins for `mount -p`, /conf/config.xml,
system-disk.sh and /dev, for testing this away from an appliance; MOUNTS is system-disk.sh's own as
well, and reaches it. Never fails its caller.
"""

import ctypes
import json
import os
import re
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ext_csd  # noqa: E402
import xgs_config  # noqa: E402

MOUNTS = os.environ.get('MOUNTS', '')
CONFIG = os.environ.get('XGS_EMMC_CONFIG', '/conf/config.xml')
SYSTEMDISK = os.environ.get('SYSTEMDISK', '/usr/local/opnsense/scripts/xgs/system-disk.sh')
MMCDEV = os.environ.get('XGS_EMMC_DEV', '/dev')

MMC_IOC_CMD = 0xc0484d00
MMC_SEND_EXT_CSD = 8
MMC_FLAGS = 0x35
# struct mmc_ioc_cmd: write_flag, is_acmd, opcode, arg, response[4], flags, blksz, blocks, __spare[4],
# __pad, data_ptr
MMC_IOC_LAYOUT = '=iiII4IIII4IIQ'
EMMC = re.compile(r'mmcsd[0-9]+')

LOGS_KEPT = 31              # Maximum preserved files where config.xml has none: the model's default
LOGS_KEPT_MOST = 7


def ioctl(fd, request, arg):
    """fcntl.ioctl, by a name of this file's own, which a test stands in for the card at."""
    import fcntl
    return fcntl.ioctl(fd, request, arg)


def read_ext_csd(disk):
    """The 512 bytes of the EXT_CSD of /dev/<disk>, by CMD8 through mmcsd's MMC_IOC_CMD. OSError
    where the device cannot be opened or the command fails."""
    data = ctypes.create_string_buffer(ext_csd.SIZE)
    cmd = bytearray(struct.pack(MMC_IOC_LAYOUT, 0, 0, MMC_SEND_EXT_CSD, 0, 0, 0, 0, 0, MMC_FLAGS,
                                ext_csd.SIZE, 1, 0, 0, 0, 0, 0, ctypes.addressof(data)))
    fd = os.open(os.path.join(MMCDEV, disk), os.O_RDONLY)
    try:
        ioctl(fd, MMC_IOC_CMD, cmd)
    finally:
        os.close(fd)
    return data.raw


def disks():
    """The disks the root filesystem lies on, as system-disk.sh names them; none where it cannot say."""
    try:
        done = subprocess.run(['/bin/sh', SYSTEMDISK], stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, errors='replace', timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    return done.stdout.split() if done.returncode == 0 else []


def memory_disks():
    """The mount points that are tmpfs now, from `mount -p`; None where it cannot be read."""
    try:
        if MOUNTS:
            with open(MOUNTS, encoding='utf-8', errors='replace') as handle:
                text = handle.read()
        else:
            text = subprocess.run(['/sbin/mount', '-p'], stdin=subprocess.DEVNULL, capture_output=True,
                                  text=True, errors='replace', timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return {f[1] for f in (line.split() for line in text.splitlines()) if len(f) >= 3 and f[2] == 'tmpfs'}


def boolean(node, unset):
    """A BooleanField of OPNsense's model as config.xml holds it: `unset` where the element is not there,
    off where it is empty or 0, as the field's isEmpty() reads it."""
    if node is None:
        return unset
    return (node.text or '').strip() not in ('', '0')


def settings(root, tmpfs):
    """The settings that cut writes to the eMMC, in the order above: [{'id', 'on' or 'value', 'want' or
    'most', 'reboot', 'differs'}, ...], and for the RAM disks 'now', mounted or not (None where the mounts
    could not be read), and 'pending', a setting the next boot is still to bring in."""
    system = root.find('system')

    def legacy(name):
        return system is not None and system.find(name) is not None

    out = []
    logs_in_memory = legacy('use_mfs_var')
    for key, name, point in (('var_log_ram', 'use_mfs_var', '/var/log'), ('tmp_ram', 'use_mfs_tmp', '/tmp')):
        on = legacy(name)
        now = None if tmpfs is None else point in tmpfs
        out.append({'id': key, 'on': on, 'want': True, 'reboot': True, 'differs': not on, 'now': now,
                    'pending': now is not None and now != on})
    on = legacy('use_swap_file')
    out.append({'id': 'swap_file', 'on': on, 'want': False, 'reboot': True, 'differs': on})
    targets = [d for d in root.findall('OPNsense/Syslog/destinations/destination')
               if boolean(d.find('enabled'), True)]
    out.append({'id': 'remote_log', 'on': bool(targets), 'want': True, 'reboot': False,
                'differs': logs_in_memory and not targets})
    try:
        kept = int((root.findtext('OPNsense/Syslog/general/maxpreserve') or '').strip())
    except ValueError:
        kept = LOGS_KEPT
    out.append({'id': 'logs_kept', 'value': kept, 'most': LOGS_KEPT_MOST, 'reboot': False,
                'differs': logs_in_memory and kept > LOGS_KEPT_MOST})
    on = boolean(root.find('OPNsense/SystemHealth/enabled'), True)
    out.append({'id': 'health_graphs', 'on': on, 'want': False, 'reboot': False, 'differs': on})
    on = boolean(root.find('OPNsense/Netflow/collect/enable'), False)
    out.append({'id': 'netflow_local', 'on': on, 'want': False, 'reboot': False, 'differs': on})
    return out


def report():
    found = [d for d in disks() if EMMC.fullmatch(d)]
    if not found:
        return {'emmc': False}
    out = {'emmc': True, 'disk': found[0]}
    try:
        out['card'] = ext_csd.decode(read_ext_csd(found[0]))
        out['read'] = True
    except (OSError, ValueError) as e:
        out['read'] = False
        out['reason'] = str(e)
    root = xgs_config.root(CONFIG)
    out['settings'] = None if root is None else settings(root, memory_disks())
    return out


def main():
    try:
        print(json.dumps(report(), sort_keys=True))
    except Exception as e:      # never fail the caller: configd, for XGS: Overview
        print(json.dumps({'emmc': None, 'error': str(e)}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
