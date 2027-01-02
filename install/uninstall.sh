#!/bin/sh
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
# Remove everything install.sh installs, on either appliance.
#
# It removes files and leaves running things running. A loaded module stays loaded until the next
# reboot, because unloading one is not a cleanup step on these appliances: unloading octep takes the
# twelve front ports, the WAN lease and the default route with it, and the datapath attaches once per
# coprocessor boot, so a reload cannot be answered without a host reboot.
set -e

PREFIX=${PREFIX:-/usr/local}
# A staged install taken away (DESTDIR, as install.sh takes it): every file under ${DESTDIR}, and
# nothing run on the machine this runs on.
DESTDIR=$(printf '%s' "${DESTDIR:-}" | /usr/bin/sed 's|/*$||')
case ${DESTDIR} in
''|/*) ;;
*) echo "DESTDIR is a directory's absolute path, not '${DESTDIR}'"; exit 1 ;;
esac
if [ -n "${DESTDIR}" ] && [ "$(cd "${DESTDIR}" 2> /dev/null && pwd -P)" = / ]; then
    echo "DESTDIR names this machine's own root; leave it unset to uninstall here"
    exit 1
fi

if [ -z "${DESTDIR}" ] && [ "$(id -u)" != "0" ]; then
    echo "run this as root"
    exit 1
fi

# npuep: once an outbound IPsec association has been given its ESP transform, it must not be unloaded
# until the appliance restarts (#1230) - its ipsec.interposed, or ipsec.accepted_encrypt from a driver that
# predates that node. The driver refuses kldunload itself since that node; one from before does not.
# Otherwise it can be unloaded, and the coprocessor reset after the unload, never before: a reset under a
# loaded driver can stop the host (reload.sh, #780). Until 2026-11-28 this said to reset it first.
npuep_v=$([ -n "${DESTDIR}" ] || sysctl -n dev.npuep.0.ipsec.interposed 2>/dev/null || { a=$(sysctl -n dev.npuep.0.ipsec.accepted_encrypt 2>/dev/null || echo 0); [ "${a:-0}" -gt 0 ] 2>/dev/null && echo 1 || echo 0; })
if [ -n "${DESTDIR}" ]; then
    :
elif kldstat -q -m pci/npuep && [ "${npuep_v}" = 1 ]; then
    echo "== npuep is loaded and stays loaded until the next reboot (an outbound IPsec association has its ESP transform) =="
    echo "   do not kldunload it: a restart of the appliance takes it away"
elif kldstat -q -m pci/npuep; then
    echo "== npuep is loaded; unload it yourself when you are ready, or restart the appliance =="
    echo "   kldunload $(kldstat -q -n npuep.ko.prev && echo npuep.ko.prev || echo npuep)"
    echo "   (then reset the coprocessor - after the unload, never before: a reset under a loaded"
    echo "    driver can stop the host)"
fi
if [ -z "${DESTDIR}" ] && kldstat -q -m pci/octep; then
    echo "== octep is loaded and stays loaded until the next reboot =="
    echo "   do not kldunload it on a machine whose front ports matter"
fi

# The coprocessor's log forwarder started again, sending nothing, while the management link's
# script is still here (scripts/xgs/npu-log.sh): with the redirect gone every line it sent would be
# refused by the default rule, and logged.
if [ -z "${DESTDIR}" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/npu-log.sh" ]; then
    /bin/sh "${PREFIX}/opnsense/scripts/xgs/npu-log.sh" stop > /dev/null 2>&1 || true
fi

# The switch's queues a plugin asked for (switch_qos.py), put back as found while the runner, the
# model table and the link to the coprocessor are still here - two minutes at most. The settings file
# goes first, and below with the state whatever this does, so nothing sets them again. What cannot be
# put back stays in the chip until the coprocessor next boots, which erases the switch's registers.
if [ -z "${DESTDIR}" ] && [ -f /var/db/os-xgs-npu/switch-qos.state ] && [ -f "${PREFIX}/opnsense/scripts/xgs/switch_qos.py" ]; then
    if ! timeout 120 "${PREFIX}/bin/python3" "${PREFIX}/opnsense/scripts/xgs/switch_qos.py" clear > /dev/null 2>&1; then
        echo "== the switch's queues a plugin asked for were not all put back: they stay in the switch until"
        echo "   the coprocessor next boots; its settings file and state are removed all the same =="
    fi
fi
rm -f "${DESTDIR}/var/db/os-xgs-npu/switch-qos.json"

# The boot, upgrade and cron hooks.
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/06-npuctl"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/07-npuep"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/08-octep"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/30-xgs-assign"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/31-xgs-mgmt-link"
# its mark: a later install asks again only on a box whose front ports are still unassigned
rm -f "${DESTDIR}/conf/os-xgs-npu-assign"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/upgrade/20-octep"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/20-octep" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/05-xgs-driver"
rm -f "${DESTDIR}${PREFIX}/etc/cron.d/npuctl"
rm -f "${DESTDIR}${PREFIX}/etc/cron.d/octep"
rm -f "${DESTDIR}${PREFIX}/etc/newsyslog.conf.d/octep"

# The modules, their stamps, and the previous module the kernel follower keeps, with its stamp, for
# either driver: until 2026-11-06 npuep.ko.prev and its stamp were left behind (the review's U12).
rm -f "${DESTDIR}/boot/modules/npuep.ko" "${DESTDIR}/boot/modules/npuep.ko.kernel"
rm -f "${DESTDIR}/boot/modules/npuep.ko.prev" "${DESTDIR}/boot/modules/npuep.ko.prev.kernel"
rm -f "${DESTDIR}/boot/modules/octep.ko" "${DESTDIR}/boot/modules/octep.ko.kernel"
rm -f "${DESTDIR}/boot/modules/octep.ko.prev" "${DESTDIR}/boot/modules/octep.ko.prev.kernel"
# And the driver that last worked, with its stamp, and one it took the place of (driver-kept.sh).
for m in npuep octep; do
    rm -f "${DESTDIR}/boot/modules/${m}.ko.kept" "${DESTDIR}/boot/modules/${m}.ko.kept.kernel" "${DESTDIR}/boot/modules/${m}.ko.out"
done
# The eMMC controller's driver of the XGS 87 (contrib/fchemmc), its loader line and what the follower
# keeps of its builds. A loaded fchemmc stays until the next reboot, which gives the controller back to
# the kernel's own sdhci_pci.
#
# EXCEPT WHERE THE SYSTEM DISK IS THAT eMMC: the system boots only with fchemmc there, so the module,
# its loader line and the builds kept in the kernels' own directories stay, and so does a fall-back to
# kernel.old (below), which there may be what keeps the next boot on a kernel that has its fchemmc.
# So do the copy of the last kernel that booted from the eMMC and the guard with its two hooks
# (install/fchemmc-guard.sh): nothing builds fchemmc for a new kernel once the plugin is gone, and the
# guard then keeps every boot on a kernel that has one.
EMMCROOT=0
if [ -n "${DESTDIR}" ]; then
    # the system disk of the root at ${DESTDIR} is not this machine's to read: what keeps an eMMC root
    # booting stays
    EMMCROOT=1
    echo "== ${DESTDIR}: whether its system disk is the eMMC is not read here - fchemmc and its loader line stay =="
elif [ -f "${PREFIX}/opnsense/scripts/xgs/system-disk.sh" ] &&
    /bin/sh "${PREFIX}/opnsense/scripts/xgs/system-disk.sh" -e > /dev/null 2>&1; then
    EMMCROOT=1
    echo "== the system disk is the eMMC: fchemmc and its loader line stay, or the next boot would find no system disk =="
    echo "   after a kernel update the appliance stays on the last kernel that has it, until the plugin is installed again"
else
    rm -f "${DESTDIR}/boot/modules/fchemmc.ko" "${DESTDIR}/boot/modules/fchemmc.ko.kernel" "${DESTDIR}/boot/modules/fchemmc.ko.new" \
        "${DESTDIR}/boot/modules/fchemmc.ko.kernel.new"
    rm -f "${DESTDIR}/boot/loader.conf.d/fchemmc.conf" "${DESTDIR}/boot/loader.conf.d/fchemmc-good.conf"
    rm -rf "${DESTDIR}/boot/fchemmc-guard" "${DESTDIR}/boot/kernel.emmc-good"
    rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/04-fchemmc-guard" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/79-fchemmc-guard"
fi
rm -rf "${DESTDIR}/var/db/os-xgs-npu/build-fchemmc"
rm -rf "${DESTDIR}/var/db/os-xgs-npu/prebuilt"
rm -f "${DESTDIR}/var/db/os-xgs-npu/build-fchemmc.log" "${DESTDIR}/var/db/os-xgs-npu/fchemmc-follow.said"

# And the fall-back to kernel.old the follower armed for them, taken back: with the modules gone nothing
# needs the next boot to take the kernel before, and the follower that would have let it go is going too.
# Until 2026-11-06 it stayed armed (the review's U12). Only one the follower armed itself, which it marks
# in /var/run/octep-follow.armed (kernel-follow.sh, pin_old_kernel): /var/run is emptied at boot and
# nextboot's one shot is spent by the boot it steers, so a mark there is of a fall-back still to come.
# nextboot holds one fall-back for the whole host, and os-kernelfollow arms the same one for modules of
# its own: while it holds a mark of its own, the fall-back stays. And only while nextboot.conf still
# sends the next boot to kernel.old - one set since for another kernel is not this package's.
if [ -n "${DESTDIR}" ]; then
    :
elif [ -f /var/run/octep-follow.armed ] && [ "${EMMCROOT}" = 1 ]; then
    echo "== a fall-back to /boot/kernel.old the kernel follower armed stays: the system disk is the eMMC =="
elif [ -f /var/run/octep-follow.armed ]; then
    if [ -f /var/run/kernelfollow.armed ] || [ -f /var/db/os-kernelfollow/pinned ]; then
        echo "== the fall-back to /boot/kernel.old stays: os-kernelfollow armed it as well, for a module of its own =="
    elif grep -q '^[[:space:]]*kernel="kernel\.old"' /boot/nextboot.conf 2>/dev/null &&
        /sbin/nextboot -D > /dev/null 2>&1; then
        echo "== the fall-back to /boot/kernel.old the kernel follower armed is taken back: the next boot takes /boot/kernel =="
    fi
fi
rm -f "${DESTDIR}/var/run/octep-follow.armed" "${DESTDIR}/var/run/octep-follow.pinned"

# The scripts.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/mcp2210.py"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/npuhs.py"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/bridge-pathcost.sh" "${DESTDIR}/var/run/xgs-bridge-pathcost"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/verify.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/mgmt-link.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/mgmt-link.php"
rmdir "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl" 2>/dev/null || true
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/bringup.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/npu-platform.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/boot-fallback.sh" "${DESTDIR}/var/db/os-xgs-npu/boot-fallback"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/driver-kept.sh" "${DESTDIR}/var/db/os-xgs-npu/driver-trial" \
    "${DESTDIR}/var/db/os-xgs-npu/driver-back" "${DESTDIR}/var/db/os-xgs-npu/driver-back.said" \
    "${DESTDIR}/var/db/os-xgs-npu/driver-sources"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/fetch-prebuilt.py"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/ports.py"
rm -f "${DESTDIR}/var/db/os-xgs-npu/npu-platform.txt" "${DESTDIR}/var/db/os-xgs-npu/ports.json" "${DESTDIR}/var/db/os-xgs-npu/coprocessor.json"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/fchemmc-guard.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/octep/fetch-sources.sh"
rmdir "${DESTDIR}${PREFIX}/opnsense/scripts/octep" 2>/dev/null || true

# The board reader both appliances' hooks ask, the status reader, and the gate writer.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/board.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/system-disk.sh"
# XGS: Certificate Import's reading of a certificate file; its controllers go with the directory below.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/certimport.inc"
# The ready-made service aliases script; the aliases it added stay in Firewall: Aliases, which rules may use.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/service_aliases.php"
# The scheduled PPPoE reconnect; its cron job goes with the plugin hook that gives it.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/pppoe_reconnect.php"
# The gateway quality alerts and what they remember between looks.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/gw_probe.py" "${DESTDIR}/var/db/os-xgs-npu/gw-probe.json"
# The system disk's eMMC on XGS: Overview, and its decoder.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ext_csd.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/emmc.py"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/status.py"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/offload.sh"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/update.py"
# and the sets install.sh makes beside it while it puts a new one in place, should an install have stopped there
rm -rf "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/release-keys" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/release-keys.new" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/release-keys.old"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/assign.php"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/countdown.py"
rm -f "${DESTDIR}/var/db/os-xgs-npu/labels" "${DESTDIR}/var/db/os-xgs-npu/switch-jumbo.state"
# The Captive Portal's own accounting file back as OPNsense shipped it, before the script that knows
# the original goes; then its watcher, the hook and the trigger that put it on, and its state.
[ -z "${DESTDIR}" ] && [ -x "${PREFIX}/opnsense/scripts/xgs/cp_overlay.py" ] && "${PREFIX}/opnsense/scripts/xgs/cp_overlay.py" remove > /dev/null 2>&1
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/cp_users.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/cp_overlay.py" \
    "${DESTDIR}${PREFIX}/etc/cron.d/xgs-cp" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/67-xgs-cp-overlay" \
    "${DESTDIR}${PREFIX}/share/pkg/triggers/os-xgs-npu-cp.ucl"
rm -rf "${DESTDIR}/var/db/os-xgs-npu/cp"
# netmap's queue in front of the Intrusion Detection back at FreeBSD's own length for the next Suricata that
# starts, while the script that lengthened it is still here; then the file rc.subr reads, unless it is another's.
[ -z "${DESTDIR}" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/ids_queue.py" ] && /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/ids_queue.py" --own > /dev/null 2>&1
grep -q 'Origin: os-xgs-npu' "${DESTDIR}${PREFIX}/etc/rc.conf.d/suricata" 2>/dev/null && rm -f "${DESTDIR}${PREFIX}/etc/rc.conf.d/suricata"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/apply.php" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/portmap.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ipsec.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/reassign.sh" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/xgs_config.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/defaults.php" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/74-xgs-defaults" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/npu-run.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/console-dev.sh" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/tunables-kenv.sh" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/temperatures.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/transceivers.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/bundle.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/flows.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/flow_exclude.php" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/lists_cut.py" \
    "${DESTDIR}${PREFIX}/etc/cron.d/xgs-lists" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ja4_cut.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/hwdrop.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/poe.py"     "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/plugins.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/health.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/models.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/portcheck.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/fastpath.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/recover.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/portstats.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/waits.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/turns.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/whole.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/fastpath-monit.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ids-ports.sh" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/coprocessor.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/fpcounters.py" \
    "${DESTDIR}${PREFIX}/etc/cron.d/xgs-ja4" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/anomaly.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ids_mtu.py" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ids_queue.py" \
    "${DESTDIR}${PREFIX}/etc/cron.d/xgs-anomaly" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/failclose.py" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-failclose" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/count.py" \
    "${DESTDIR}${PREFIX}/etc/cron.d/xgs-count"
rm -f "${DESTDIR}/var/db/os-xgs-npu/transceivers.json" "${DESTDIR}/var/db/os-xgs-npu/fastpath.json" "${DESTDIR}/var/db/os-xgs-npu/sensor-flags" \
    "${DESTDIR}/var/db/os-xgs-npu/memory-sensor" "${DESTDIR}/var/db/os-xgs-npu/kernel-follow.said" "${DESTDIR}/var/db/os-xgs-npu/port-chips-read" \
    "${DESTDIR}/var/db/os-xgs-npu/kernel-follow.result" "${DESTDIR}/var/db/os-xgs-npu/kernel-follow.result.new"
rm -rf "${DESTDIR}/var/db/os-xgs-npu/lists" "${DESTDIR}/var/db/os-xgs-npu/ja4" "${DESTDIR}/var/db/os-xgs-npu/anomaly" "${DESTDIR}/var/db/os-xgs-npu/appliance-id"
# What the kernel was to write of a stop or a panic, or its debugger would keep it until the next boot:
# while watchdogd runs, as the timer is given its own time back with it.
[ -z "${DESTDIR}" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/stop_record.py" ] && /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/stop_record.py" disarm > /dev/null 2>&1 || true
# The hardware watchdog: disarmed before its script goes, or nothing would ever stop watchdogd.
[ -z "${DESTDIR}" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/watchdog.sh" ] && /bin/sh "${PREFIX}/opnsense/scripts/xgs/watchdog.sh" stop > /dev/null 2>&1
# Its stop hook by both names: 23-xgs-watchdog, and 05-xgs-watchdog on an install from before 2026-11-06.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/watchdog.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/stop_record.py" \
    "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/08-xgs-watchdog" \
    "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/23-xgs-watchdog" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/05-xgs-watchdog"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/switch-jumbo.sh" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/09-xgs-switch-jumbo"
# The carp hook. OPNsense's own carp hooks stay in their directory.
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/carp/20-xgs-flows"
# The hand-set switch tool and its state. What it set stays in the chip until the coprocessor next
# boots, which erases the switch's registers; nothing is left to set it again.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/switch.sh" "${DESTDIR}/var/db/os-xgs-npu/switch.state"
# The switch's queues the plugins asked for (put back above), its start hook, the plugin's settings
# file and the state.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/switch_qos.py" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/11-xgs-switch-qos" \
    "${DESTDIR}/var/db/os-xgs-npu/switch-qos.json" "${DESTDIR}/var/db/os-xgs-npu/switch-qos.state" "${DESTDIR}/var/db/os-xgs-npu/switch-qos.state.new"
# The inspector's values no longer told to the driver at a boot.
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/12-xgs-inspector"
# The dashboard widgets. A dashboard that still lists one shows an empty panel until it is removed.
rm -f "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/XGSCoprocessor.js" "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/XGSPorts.js" \
    "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/XGSIpsec.js" "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/XGSFlows.js" \
    "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/Metadata/XGS.xml"
# Reporting: Health's collector and descriptions. The figures already written stay in /var/db/rrd,
# OPNsense's own, until they are deleted there (Reporting: Health, or Reporting: Settings).
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Stats/XGSCoprocessor.php" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Types/XGSCoprocessor.php" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Types/XGSFlows.php" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/health/definitions/system-xgs-coprocessor.xml" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/health/definitions/system-xgs-flows.xml" \
    "${DESTDIR}/var/db/os-xgs-npu/health-history.json"
# Offloaded Flows' record of the connections that left hardware (scripts/xgs/flows.py).
rm -f "${DESTDIR}/var/db/os-xgs-npu/flows-seen.json" "${DESTDIR}/var/db/os-xgs-npu/flows-gone.json"
# The GUI translations' merge, its hook and its trigger, from a version before 2026-10-22 (since
# then the Arabic is in opnsense-arabic's catalogue). The strings already merged stay in the
# catalogues until a catalogue is written again.
rm -rf "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/i18n"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/64-xgs-transceivers" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/66-xgs-poe"
# The coprocessor's console logger stopped, then its script and its two hooks (#771); its log in
# /var/log/xgs stays, as the system's own logs do. And the ARMADA start gate, which was left behind.
[ -z "${DESTDIR}" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/console_log.py" ] && \
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/console_log.py" stop > /dev/null 2>&1
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/console_log.py" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/68-xgs-console-log" \
    "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/06-xgs-console-log" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/07-npuep-gate"
# The coprocessor's watchdog feeder no longer looked after (#768): the watcher stopped, then its
# script, its two hooks (the stop hook by both names: 22-xgs-feeder, and 07-xgs-feeder on an install
# from before 2026-11-06) and what it kept.
[ -z "${DESTDIR}" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/feeder.py" ] && \
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/feeder.py" stop > /dev/null 2>&1
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/feeder.py" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/69-xgs-feeder" \
    "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/22-xgs-feeder" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/07-xgs-feeder" \
    "${DESTDIR}/var/db/os-xgs-npu/feeder.json" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/npu-sysrq.sh"
# The check of interfaces sharing a subnet (issue 911).
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/subnets.py"
# The XGS 126 and 136's status light tool, which install.sh builds on the appliance, and its start hook
# (#735); the light keeps what it was last set to. The XGS 3300's sensor tool stays: os-fanctl reads it.
rm -f "${DESTDIR}${PREFIX}/sbin/xgs-statusled" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/70-xgs-statusled"
# TACACS+ (plan 01, package 3.10): the connector and its tool. A server of this type left in System:
# Access: Servers then has no connector, and OPNsense passes over it.
rm -f "${DESTDIR}${PREFIX}/sbin/xgs-tacauth" "${DESTDIR}${PREFIX}/opnsense/mvc/app/library/OPNsense/Auth/TacacsPlus.php"
# The coprocessor's clock no longer set from this host: the script and its start hook; the cron
# entry goes with xgs.inc.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/npu-clock.sh" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/71-xgs-npu-clock"
# The coprocessor's log no longer received: the script, its start hook and syslog-ng's source for it
# (syslog-ng is restarted below); the log kept so far stays in /var/log/xgs/coprocessor.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/npu-log.sh" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/72-xgs-npu-log" \
    "${DESTDIR}${PREFIX}/etc/syslog-ng.conf.d/xgs-coprocessor.conf"
# and its way to the remote servers: the overlay, and what it wrote, which names that source and
# would stop syslog-ng without it
# IPsec's additions to swanctl.conf: the template and what it wrote; strongSwan forgets them at its next
# reload, which OPNsense's own IPsec apply does.
rm -f "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/XGS/+TARGETS" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/XGS/xgs-swanctl.conf" \
    "${DESTDIR}${PREFIX}/etc/swanctl/conf.d/xgs.conf"
rmdir "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/XGS" 2>/dev/null || true
rm -f "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/+TARGETS.D/xgs.TARGET" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/xgs-coprocessor-remote.conf" \
    "${DESTDIR}${PREFIX}/etc/syslog-ng.conf.d/xgs-coprocessor-remote.conf"
rmdir "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/+TARGETS.D" 2>/dev/null || true
# The coprocessor's software no longer read at boot; its record, coprocessor.json, went above.
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/73-xgs-coprocessor"
# The XGS 3300's fail-to-wire relay no longer read, nor put back to normal at boot: the two scripts,
# the start hook and the last outcome kept. The relay keeps what it was last set to.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ftw-status.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/ftw-normal.sh" \
    "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/10-xgs-ftw" "${DESTDIR}/var/db/os-xgs-npu/ftw-normal.state"
# A bridge's link no longer acted on: OPNsense's own devd rules again, for Ethernet and 802.11 only.
rm -f "${DESTDIR}${PREFIX}/etc/devd/xgs-bridge.conf"
[ -n "${DESTDIR}" ] || /usr/sbin/service devd restart > /dev/null 2>&1 || true
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/merge_ui_translations.py" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/63-xgs-i18n" \
    "${DESTDIR}${PREFIX}/share/pkg/triggers/os-xgs-npu.ucl"
rm -f "${DESTDIR}${PREFIX}/share/os-xgs-npu/installed.json" "${DESTDIR}${PREFIX}/share/os-xgs-npu/manifest.sha256" \
    "${DESTDIR}${PREFIX}/share/os-xgs-npu/manifest.sources"
# What an install set aside of the installation before it (install/manifest.sh): the plugin's own files.
rm -rf "${DESTDIR}/var/db/os-xgs-npu/set-aside"
rm -rf "${DESTDIR}/var/db/os-xgs-npu/update"
# The problem reporter: the script, its hooks, its place in OPNsense's status, and its queue. Its
# cron entry goes when the crontab is next written without xgs.inc, below.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/reporter.py" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/65-xgs-report" \
    "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/90-xgs-report" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/05-xgs-report" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/library/OPNsense/System/Status/XGSReporterStatus.php"
rm -rf "${DESTDIR}/var/db/os-xgs-npu/reports"
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/reset_reason.py" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/06-xgs-reset-reason" \
    "${DESTDIR}/var/db/os-xgs-npu/reset-reason.json"
# The boot screen (docs/boot-screen.md): its lines in rc, the loader's setting and the boot menu's
# entry taken out first, by the script itself while it is still there, on this machine only - a
# staged tree never had them, since install.sh puts them in place on this machine only; then the
# script, its helper, its hook, its settings and the boot records it kept.
BS="${DESTDIR}${PREFIX}/opnsense/scripts/xgs/bootscreen.py"
[ -z "${DESTDIR}" ] && [ -f "${BS}" ] && [ -x /usr/local/bin/python3 ] && /usr/local/bin/python3 -I "${BS}" remove > /dev/null 2>&1 || true
rm -f "${BS}" "${DESTDIR}${PREFIX}/etc/rc.xgs-bootscreen" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/95-xgs-bootscreen" \
    "${DESTDIR}${PREFIX}/etc/xgs-bootscreen.conf"
rm -rf "${DESTDIR}/var/db/xgs-bootrecords"
rmdir "${DESTDIR}${PREFIX}/opnsense/scripts/xgs" 2>/dev/null || true

# The GUI integration. This was missing until the settings page was added, and it mattered more
# than it looked: with the scripts gone and these left behind, the menu still offers two pages, one
# of which writes to a driver that is no longer installed. The menu cache is dropped as well, or
# the entries stay in the sidebar until it expires.
rm -rf "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS"
rm -rf "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS"
rm -rf "${DESTDIR}${PREFIX}/opnsense/mvc/app/views/OPNsense/XGS"
rm -f "${DESTDIR}${PREFIX}/opnsense/service/conf/actions.d/actions_xgs.conf"
rm -f "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/local/xgs.conf"
if [ -z "${DESTDIR}" ]; then
    /usr/local/sbin/configctl template reload OPNsense/Syslog > /dev/null 2>&1 || true
    /usr/local/sbin/configctl syslog restart > /dev/null 2>&1 || true
fi
# The Intrusion Detection's overlay ("Inspect, then hardware") and what it wrote, then suricata.yaml
# written again without it - it names every file conf.d held when it was written, and Suricata does
# not start with an include that is missing. Restarted only if it was reading oxips0.
INSPECTED=0
grep -q oxips0 "${DESTDIR}/usr/local/etc/suricata/conf.d/xgs-inspector.yaml" 2>/dev/null && INSPECTED=1
rm -f "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/IDS/+TARGETS.D/xgs.TARGET" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml" \
    "${DESTDIR}/usr/local/etc/suricata/conf.d/xgs-inspector.yaml" "${DESTDIR}/var/run/os-xgs-npu.oxips0"
rmdir "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/IDS/+TARGETS.D" 2>/dev/null || true
[ -n "${DESTDIR}" ] || /usr/local/sbin/configctl template reload OPNsense/IDS > /dev/null 2>&1 || true
if [ -z "${DESTDIR}" ] && [ "${INSPECTED}" = "1" ]; then
    /usr/local/sbin/configctl ids restart > /dev/null 2>&1 || true
fi
rm -f "${DESTDIR}/var/db/os-xgs-npu/inspector-vf"
rm -f "${DESTDIR}${PREFIX}/etc/inc/plugins.inc.d/xgs.inc"
# The crontab written again without xgs.inc's entry, which would otherwise run a script that is gone.
[ -n "${DESTDIR}" ] || /usr/local/bin/php -r 'require_once("config.inc"); require_once("util.inc"); require_once("system.inc"); require_once("plugins.inc"); system_cron_configure();' > /dev/null 2>&1 || true
rm -f "${DESTDIR}/var/lib/php/tmp/opnsense_menu_cache.xml" "${DESTDIR}/tmp/opnsense_menu_cache.xml"
# The family's plugins back in their own sections, now that the XGS section is gone with this
# package's menu file: each one's place-menu.sh reads that and writes its menu file again.
for s in "${PREFIX}"/opnsense/scripts/*/place-menu.sh; do
    [ -z "${DESTDIR}" ] && [ -f "${s}" ] && /bin/sh "${s}" > /dev/null 2>&1 || true
done
# The crontab written again without the plugin's job, now that xgs.inc is gone.
[ -n "${DESTDIR}" ] || /usr/local/bin/php -r 'require_once("config.inc"); require_once("util.inc"); require_once("system.inc"); require_once("plugins.inc"); system_cron_configure();' \
    > /dev/null 2>&1 || true
# The driver's build tree.
rm -rf "${DESTDIR}${PREFIX}/share/os-xgs-npu"

# The front panel script.
rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/panel/panel.sh"
rmdir "${DESTDIR}${PREFIX}/opnsense/scripts/panel" 2>/dev/null || true

echo "removed, including the modules in ${DESTDIR}/boot/modules and the build tree in ${DESTDIR}${PREFIX}/share/os-xgs-npu."
echo "Kernel sources fetched into /usr/src-<series>-<sha> are left where they are."
echo "On an ARMADA appliance, hidraw_load was left in ${DESTDIR}/boot/loader.conf.local, and on an XGS 126 or 136"
echo "superio_load, which os-fanctl needs to read the fan."
echo "Settings made in OPNsense's own pages (Thermal Sensors) are left; they are the owner's now."
echo "A loaded module stays loaded until the next reboot."
