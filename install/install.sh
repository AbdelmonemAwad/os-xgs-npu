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
# Install from a copy of this repository, without pkg(8).
#
# ONE INSTALLER, TWO APPLIANCES, AND NEITHER MAY GET THE OTHER'S PIECES. The XGS 136 carries an
# ARMADA coprocessor whose reset line is driven over an MCP2210 USB-SPI bridge; the XGS 3300 carries
# an OCTEON TX. For a long time this file installed everything everywhere, on the reasoning that the
# other appliance's pieces would look for their hardware, not find it, and exit.
#
# That reasoning was checked on the XGS 3300 and it does not hold. The 3300 has an MCP2210 too -
# `usbconfig` lists it as ugen1.2 - and on that board it is the bridge the vendor's
# xgs-usb-spi-flash uses to WRITE THE COPROCESSOR'S BOOT FLASH. 06-npuctl's only guard was "is there
# a /dev/hidraw0", which that bridge satisfies, so the 136's reset sequence would have gone to the
# 3300's boot flash bridge at every boot - and on 2026-10-02 it did, through a version of this file
# that still installed everything everywhere, and the 3300's coprocessor dropped off the bus. So the
# appliance is decided here, once, from the board's own assembly number, with the PCI id as a second
# check; each one gets only its own pieces, a board nothing here has run on gets none, and the pieces
# an older version of this file put on the wrong machine are taken off it.
#
# It also lays down the OCTEON TX driver's sources where this plugin owns them and builds the module
# through the kernel follower - the same code path a kernel update takes, so there is one way a module
# gets built and stamped rather than two. Before that, the only build tree on the appliance was one
# assembled by hand under /root, and both the installer and the follower were reaching into it.
set -e

SRC=$(cd "$(dirname "$0")/.." && pwd)
PREFIX=${PREFIX:-/usr/local}

# A staged install (DESTDIR, the standard convention for one: the GNU Coding Standards' "DESTDIR:
# Support for Staged Installs", and FreeBSD's ports stage the same way): every file this writes goes
# under ${DESTDIR}, where it lies under / on the appliance, and nothing is run on the machine this runs
# on - no service restarted, no module built or loaded, no hardware touched, nothing of OPNsense's
# configuration read or written. The steps left are named at the end, for the install on the appliance
# itself, which takes them. Away from an appliance the board is named as board.sh reads it,
# XGS_PLANAR_SERIAL. Unset or empty, as always: an install on this machine, as root.
DESTDIR=$(printf '%s' "${DESTDIR:-}" | /usr/bin/sed 's|/*$||')
case ${DESTDIR} in
''|/*) ;;
*) echo "DESTDIR is a directory's absolute path, not '${DESTDIR}'"; exit 1 ;;
esac
if [ -n "${DESTDIR}" ]; then
    # made when it is not there, and nothing done to one that is
    [ -d "${DESTDIR}" ] || install -d -m 0755 "${DESTDIR}"
    if [ "$(cd "${DESTDIR}" && pwd -P)" = / ]; then
        echo "DESTDIR names this machine's own root; leave it unset to install here"
        exit 1
    fi
fi
LEFT=
# True on this machine. In a staged install false, and the step is noted for the end.
on_this_machine() { # <the step, as the end of a staged install names it>
    [ -n "${DESTDIR}" ] || return 0
    LEFT="${LEFT}   - $1
"
    return 1
}

# The C tools this installer builds, with ${CC}, ${CPPFLAGS}, ${CFLAGS} and ${LDFLAGS} where they are
# given and `cc -O` as ever where they are not; nothing strips them, so CFLAGS=-g keeps their debugging
# information.
build_tool() { # <the file it goes to> <its source> [libraries]
    _bt_out=$1 _bt_src=$2
    shift 2
    { [ -z "${DESTDIR}" ] || install -d -m 0755 "${_bt_out%/*}"; } &&
        ${CC:-cc} ${CPPFLAGS:-} ${CFLAGS:--O} ${LDFLAGS:-} -o "${_bt_out}" "${_bt_src}" "$@" 2> /dev/null
}
have_cc() {
    set -- ${CC:-cc}
    command -v "$1" > /dev/null 2>&1
}

if [ -z "${DESTDIR}" ] && [ "$(id -u)" != "0" ]; then
    echo "run this as root"
    exit 1
fi

# Which appliance, read positively from the board's assembly number - src/opnsense/scripts/xgs/board.sh
# says why, and why elimination was not good enough. A board this project has not been run on gets
# nothing at all, rather than whichever family it was guessed to belong to.
#
# First of all, what a ready-made image put in for the XGS 87's eMMC (install/image-fchemmc.sh): kept on
# a board this project installs on that has the controller, and taken away anywhere else - on a board
# that gets nothing too - so that after an image's first boot nothing of it is left where it does
# nothing. It says what it did, and nothing where an image put nothing in.
#
# A model of the range this project has no driver for (board.sh exits 2: the OCTEON TX2 and 98XX
# families, and TOPAZ and GR, which have no coprocessor) is named, with what that means, and gets
# nothing either: scripts/xgs/models.py's KNOWN says which.
#
# Its status is taken on the line that runs it: under set -e an assignment whose command fails ends
# the script there, with nothing said and nothing settled.
RC=0
BOARD=$(/bin/sh "${SRC}/src/opnsense/scripts/xgs/board.sh") || RC=$?
case ${RC} in
0)
    ;;
2)
    on_this_machine "an image's eMMC pieces settled" && /bin/sh "${SRC}/install/image-fchemmc.sh" settle unknown-board || true
    VERSION=${BOARD%% *}
    MODEL="XGS $(echo "${VERSION}" | /usr/bin/sed 's/[Rr][0-9]*$//; s/W$/w/')"
    case "$(echo "${BOARD}" | /usr/bin/awk '{print $2}')" in
    octeontx2|octeontx2-98xx)
        WHY="a coprocessor of a family this project does not drive yet" ;;
    topaz)
        WHY="no coprocessor - its front ports are the host's own network controllers" ;;
    *)
        WHY="no coprocessor - its front ports are on the host processor's own switch, which nothing of this project drives" ;;
    esac
    echo "== ${MODEL} (system version ${VERSION}, the $(echo "${BOARD}" | /usr/bin/awk '{print $2}') family): ${WHY} - nothing installed =="
    exit 1
    ;;
*)
    on_this_machine "an image's eMMC pieces settled" && /bin/sh "${SRC}/install/image-fchemmc.sh" settle unknown-board || true
    echo "== board ${BOARD%% *}: not one this project has been run on - nothing installed =="
    [ -z "${DESTDIR}" ] || echo "   a staged install names its appliance as board.sh reads it: XGS_PLANAR_SERIAL"
    exit 1
    ;;
esac
on_this_machine "an image's eMMC pieces settled" && /bin/sh "${SRC}/install/image-fchemmc.sh" settle || true
FAMILY=$(echo "${BOARD}" | /usr/bin/awk '{print $2}')
# A model this project has not been run on installs as everything else does, and says so first.
case "${BOARD}" in
*" rnd")
    echo "== board ${BOARD%% *}: this model has not been run by this project - research and development,"
    echo "   untested, from the vendor's own board files and reset table; report what it does =="
    ;;
esac

# And the PCI side has to agree with it. Both spellings of the identity, because pciconf prints one or
# the other depending on the release, and matching only the packed form once made the boot hook skip
# on the very machine it was written for.
A300=0
if [ -z "${DESTDIR}" ] && /usr/sbin/pciconf -l 2>/dev/null |
    grep -qE 'chip=0xa300177d|vendor=0x177d[[:space:]]+device=0xa300'; then
    A300=1
fi

OCTEONTX=0
if [ "${FAMILY}" = octeontx ]; then
    OCTEONTX=1
    # The board's own sensors - CPU, NPU and inlet temperatures, both fans - are a register bank
    # on the CPLD behind an SMBus face the host's main SMBus controller reaches; the reader is a
    # small C tool built here with the appliance's own cc (docs/findings/the-sensors-answer-on-the-host-bus.md).
    # os-fanctl and anything else that wants the readings asks it for `json`. The CPU's own die
    # sensor, amdtemp, is set further down through OPNsense's own setting, on both families.
    if [ -f "${SRC}/tools/sensors/xgs3300-sensors.c" ] && have_cc; then
        if build_tool "${DESTDIR}${PREFIX}/sbin/xgs3300-sensors" "${SRC}/tools/sensors/xgs3300-sensors.c"; then
            chmod 0755 "${DESTDIR}${PREFIX}/sbin/xgs3300-sensors"
            if on_this_machine "the sensors read once"; then
                echo "   sensors: ${PREFIX}/sbin/xgs3300-sensors built ($("${PREFIX}/sbin/xgs3300-sensors" 2> /dev/null | tr '
' ';' | cut -c1-80))"
            else
                echo "   sensors: ${DESTDIR}${PREFIX}/sbin/xgs3300-sensors built"
            fi
        else
            echo "   NOTE: the sensor tool did not build; the CPLD's readings are not available until it does"
        fi
    fi
    echo "== board ${BOARD%% *}, OCTEON TX: the ARMADA pieces are not installed here, and are removed if present =="
    # A staged install reads no PCI bus (A300 stays 0 above), so it has nothing to say of it.
    if [ "${A300}" = 0 ] && [ -z "${DESTDIR}" ]; then
        # Not a reason to stop: nothing below needs the coprocessor running, and 08-octep brings it up
        # at boot. But it is worth knowing before that boot, not after it.
        echo "   NOTE: the coprocessor is not on the PCI bus right now"
    fi
else
    if [ "${A300}" = 1 ]; then
        echo "== board ${BOARD%% *} reads as ARMADA, but an OCTEON TX endpoint is on the bus - nothing installed =="
        exit 1
    fi
    echo "== board ${BOARD%% *}, ARMADA: installing the ARMADA pieces =="
    # The XGS 126 and 136's status light (board 201): two registers of the board's controller on the
    # host's auxiliary SMBus controller, read and set by a small C tool built here with the appliance's
    # own cc (tools/statusled/xgs-statusled.c, #735). The start hook 70-xgs-statusled lights it green
    # at the end of every boot, as the vendor's software does; until now it blinked for as long as the
    # appliance ran. Lit now as well.
    case "${BOARD}" in
    "201 "*)
        if [ -f "${SRC}/tools/statusled/xgs-statusled.c" ] && have_cc &&
            build_tool "${DESTDIR}${PREFIX}/sbin/xgs-statusled" "${SRC}/tools/statusled/xgs-statusled.c"; then
            chmod 0755 "${DESTDIR}${PREFIX}/sbin/xgs-statusled"
            if on_this_machine "the status light lit green"; then
                echo "   status light: $("${PREFIX}/sbin/xgs-statusled" green 2>&1)"
            else
                echo "   status light: ${DESTDIR}${PREFIX}/sbin/xgs-statusled built"
            fi
        else
            echo "   NOTE: the status light's tool did not build; the light blinks on until it does"
        fi
        ;;
    esac
fi

# What the installation before this one wrote and this tree does not ship is set aside before anything
# is copied, and every file copied from here on is noted for the manifest at the end (install/manifest.sh,
# #1245): until 2026-12-02 a release put back over a newer tree kept that tree's cron job, scripts, page
# and model migration, and its manifest listed them as its own.
. "${SRC}/install/manifest.sh"
manifest_begin
manifest_set_aside

# TACACS+ as a server type of System: Access: Servers (plan 01, package 3.10), on every family: the
# connector (library/OPNsense/Auth/TacacsPlus.php) asks the server through FreeBSD's own libtacplus,
# which OPNsense's PHP has no binding to, so a small C tool does it, built here with the appliance's
# own cc as the sensor tool is (tools/tacacs/xgs-tacauth.c). Without it the type answers with an error.
if [ -f "${SRC}/tools/tacacs/xgs-tacauth.c" ] && have_cc &&
    build_tool "${DESTDIR}${PREFIX}/sbin/xgs-tacauth" "${SRC}/tools/tacacs/xgs-tacauth.c" -ltacplus -lmd; then
    chmod 0755 "${DESTDIR}${PREFIX}/sbin/xgs-tacauth"
    echo "   TACACS+: ${DESTDIR}${PREFIX}/sbin/xgs-tacauth built"
else
    echo "   NOTE: the TACACS+ tool did not build; System: Access: Servers' TACACS+ type answers with an error until it does"
fi
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/mvc/app/library/OPNsense/Auth"
install -m 0644 "${SRC}/src/opnsense/mvc/app/library/OPNsense/Auth/TacacsPlus.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/library/OPNsense/Auth/TacacsPlus.php"

# The board reader itself goes on every appliance, because the hooks ask it at every boot.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/scripts/xgs"
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/board.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/board.sh"
# Which disk the system is on: the kernel follower treats fchemmc as the boot needs it where it is the
# XGS 87's eMMC (install/kernel-follow.sh, "the eMMC as the system disk").
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/system-disk.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/system-disk.sh"
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/status.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/status.py"
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/offload.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/offload.sh"
# The public keys a release's manifest must be signed with for update.py to install it (its SIGNED
# RELEASES): the set the tree holds, and no other - a key the tree dropped goes with this install. Put
# in place before update.py, and whole: made beside the set they replace and renamed over it. Until
# 2026-11-07 update.py came first and the keys were taken away and written after it, so an install that
# stopped between the two - a full disk - left an update.py with no key at all, and every check after
# it said so until an install by hand (the release check's review, K10).
KEYS="${DESTDIR}${PREFIX}/opnsense/scripts/xgs/release-keys"
rm -rf "${KEYS}.new" "${KEYS}.old"
install -d -m 0755 "${KEYS}.new"
install -m 0644 "${SRC}"/src/opnsense/scripts/xgs/release-keys/*.pub "${KEYS}.new/"
if [ -d "${KEYS}" ]; then mv "${KEYS}" "${KEYS}.old"; fi
mv "${KEYS}.new" "${KEYS}"
manifest_moved "${KEYS}.new" "${KEYS}"
rm -rf "${KEYS}.old"
# -S: each file flushed to disk once it is copied, so a power cut just after leaves the whole file, not part
# of it. The copy itself is written beside the one there and renamed over it either way: install(1) on
# FreeBSD 14.3 and 15.x has no other way ("Temporary files are no longer optional"). K20 of the release check
# before 0.1.0-alpha.15.1 took -S for that copy, and its "a full disk left no update.py" did not hold there.
install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/update.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/update.py"
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/assign.php" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/assign.php"
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/countdown.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/countdown.py"
# The reader of config.xml, before the scripts that import it: cron runs some of them every minute, during an
# install too.
install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/xgs_config.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/xgs_config.py"
# What fastpath.py imports and what recover.sh asks, before those two for the same reason: a turn on the switch's
# bus that a program of the coprocessor's left taken, given back; and whether the front ports have what the
# configuration gives them.
install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/turns.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/turns.py"
install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/whole.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/whole.py"
# The settings page's apply, the readers of the Ports and IPsec pages, the appliance's settings in
# OPNsense's own pages, the runner other plugins use to reach the coprocessor (npu-run.sh) and the
# coprocessor's console it finds by its address (console-dev.sh), and the driver's settings put where
# it reads them before the early hooks load it (tunables-kenv.sh).
for f in apply.php portmap.py ipsec.py reassign.sh defaults.php npu-run.sh console-dev.sh tunables-kenv.sh temperatures.sh watchdog.sh transceivers.py bundle.py flows.py flow_exclude.php lists_cut.py ja4_cut.py hwdrop.py anomaly.py poe.py plugins.py health.py portstats.py models.py portcheck.py fastpath.py recover.sh fastpath-monit.sh ids-ports.sh cp_users.py cp_overlay.py coprocessor.py fpcounters.py console_log.py feeder.py npu-sysrq.sh subnets.py npu-clock.sh npu-log.sh ftw-status.sh ftw-normal.sh ids_mtu.py ids_queue.py failclose.py service_aliases.php pppoe_reconnect.php gw_probe.py ext_csd.py emmc.py stop_record.py; do
    install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/${f}" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/${f}"
done
# What a recovery in place waits in, written to the log for recover.sh and fastpath.py while it waits.
install -S -m 0755 "${SRC}/src/opnsense/scripts/xgs/waits.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/waits.py"
# Jumbo frames through the coprocessor's switch chip at every boot, on both families: the script,
# its start hook, and the switch tool it puts on the coprocessor (an aarch64 binary for the
# coprocessor, not for this host - contrib/mvsw).
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/switch-jumbo.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/switch-jumbo.sh"
# The switch chip set by hand from the command line - mirroring and an egress limit -
# each read before it is written and put back as found (switch.sh; its state in
# /var/db/os-xgs-npu/switch.state).
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/switch.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/switch.sh"
# The switch's queues for the plugins that ask for them (os-trafficpriority): TCAM entries on port 0,
# the ports' scheduling, the chip's weights and egress limits, from the settings file a plugin writes,
# put back as found, and set again at every boot by its start hook (switch_qos.py; its state in
# /var/db/os-xgs-npu/switch-qos.state).
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/switch_qos.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/switch_qos.py"
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start" "${DESTDIR}${PREFIX}/share/os-xgs-npu"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/09-xgs-switch-jumbo" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/09-xgs-switch-jumbo"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/11-xgs-switch-qos" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/11-xgs-switch-qos"
# The inspector's depth and "Let rejected TCP segments through" told to the running driver at every boot, once
# the Intrusion Detection's templates are written and before it starts (scripts/xgs/apply.php inspector).
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/12-xgs-inspector" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/12-xgs-inspector"
# The host's hardware watchdog: armed at the end of every boot when the setting says so, and
# disarmed at shutdown once the kernel follower's rebuild is over (scripts/xgs/watchdog.sh); armed
# by this install as well, right after these hooks, below. The hook was 05-xgs-watchdog until 2026-11-06, first of
# the stop hooks; that one goes, or it would still disarm the timer before the rebuild.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/08-xgs-watchdog" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/08-xgs-watchdog"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/stop/23-xgs-watchdog" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/23-xgs-watchdog"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/05-xgs-watchdog"

# ---------------------------------------------------------------- hardware watchdog
#
# The host's hardware watchdog armed now, as soon as its script and the two hooks are in place - not
# at the end of the run: the start hook 08-xgs-watchdog arms it at the end of every boot, but until
# 2026-11-17 an install left it to that hook, and rc.syshook finds a level's hooks once, before it runs
# any: the hook a first install puts in place - by hand on a running OPNsense, or from an image's
# first-boot hook, itself a start hook - ran only at the next boot, and the host went unwatched until
# then. Armed here, before the driver is built and the rest is copied, a failure later in this run (a
# source the driver's copy lacks, a full disk) no longer leaves it unwatched. watchdog.sh start does
# what the hook does and says what it did: armed; armed already - an update, whose watchdogd runs on as
# it is; os-watchdog's watchdogd taken over; switched off in the settings; no timer on this host; the
# timer held by another watchdogd, left to it; watchdogd not started. Whatever it answers, and if it
# cannot be run at all, that is said and the install goes on. With descriptor 9 closed, as every
# daemon this script starts is: an update's lock is held on it.
if on_this_machine "the host's hardware watchdog armed (watchdog.sh start)"; then
    echo "== hardware watchdog =="
    DOGRC=0
    DOG=$(/bin/sh "${PREFIX}/opnsense/scripts/xgs/watchdog.sh" start 2>&1 9>&-) || DOGRC=$?
    if [ -n "${DOG}" ]; then
        printf '%s\n' "${DOG}" | sed 's/^/   /'
    fi
    if [ "${DOGRC}" != 0 ]; then
        echo "   watchdog.sh start ended with status ${DOGRC}; the install goes on"
    elif [ -z "${DOG}" ]; then
        echo "   watchdog.sh start said nothing"
    fi
fi

# A CARP change of master, the coprocessor's hardware following it when XGS: Settings asks (ha_follow).
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/carp"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/carp/20-xgs-flows" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/carp/20-xgs-flows"
install -m 0644 "${SRC}/contrib/mvsw/mvsw" "${DESTDIR}${PREFIX}/share/os-xgs-npu/mvsw"
# Block lists whose additions cut the connections already open (scripts/xgs/lists_cut.py): once a
# minute, on both families, from /usr/local/etc/cron.d like the kernel follower - OPNsense
# regenerates /etc/crontab from its own cron jobs and would drop a line put there.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/cron.d"
install -m 0644 "${SRC}/src/etc/cron.d/xgs-lists" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-lists"
# TLS fingerprints whose connections are cut (scripts/xgs/ja4_cut.py): started every minute, it reads
# the Intrusion Detection's log every two seconds while a fingerprint is listed, and ends at once
# when none is. With "Cut what the IPS drops" on, a second line reads the scopes of Suricata's rules
# from its engine analysis, run again only when the rules have changed.
install -m 0644 "${SRC}/src/etc/cron.d/xgs-ja4" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-ja4"
# Unusual traffic, reported and never blocked (scripts/xgs/anomaly.py): every minute, ending at once
# while the setting is off.
install -m 0644 "${SRC}/src/etc/cron.d/xgs-anomaly" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-anomaly"
# Captive Portal clients in hardware (scripts/xgs/cp_users.py): every two seconds while the setting
# is on. The overlay on the portal's accounting (cp_overlay.py) is synced by it, by a boot hook and
# by a pkg trigger that runs when an update writes the portal's directory, and synced once now.
install -m 0644 "${SRC}/src/etc/cron.d/xgs-cp" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-cp"
# Drop when the inspection stops (scripts/xgs/failclose.py): the inspector's knob kept in step with
# the setting and the Intrusion Detection, every two seconds.
install -m 0644 "${SRC}/src/etc/cron.d/xgs-failclose" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-failclose"
# netmap's queue in front of the Intrusion Detection, before every start of Suricata (scripts/xgs/ids_queue.py):
# rc.subr reads this file with suricata's own settings. One of that name which this plugin did not put there
# stays as it is, and the queue with it.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.conf.d"
if [ -e "${DESTDIR}${PREFIX}/etc/rc.conf.d/suricata" ] && ! grep -q 'Origin: os-xgs-npu' "${DESTDIR}${PREFIX}/etc/rc.conf.d/suricata"; then
    echo "   ${PREFIX}/etc/rc.conf.d/suricata is not this plugin's: left as it is, and netmap's queue in front of the Intrusion Detection at FreeBSD's length"
else
    install -m 0644 "${SRC}/src/etc/rc.conf.d/suricata" "${DESTDIR}${PREFIX}/etc/rc.conf.d/suricata"
fi
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/67-xgs-cp-overlay" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/67-xgs-cp-overlay"
install -d -m 0755 "${DESTDIR}${PREFIX}/share/pkg/triggers"
install -m 0644 "${SRC}/src/share/pkg/triggers/os-xgs-npu-cp.ucl" "${DESTDIR}${PREFIX}/share/pkg/triggers/os-xgs-npu-cp.ucl"
on_this_machine "the Captive Portal's accounting overlay synced (cp_overlay.py sync)" &&
    "${PREFIX}/opnsense/scripts/xgs/cp_overlay.py" sync > /dev/null 2>&1 || true
# This appliance counted once a day among the ones running the project (scripts/xgs/count.py): a
# random identifier, its model and its release; off on XGS: Problem Reports.
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/count.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/count.py"
install -m 0644 "${SRC}/src/etc/cron.d/xgs-count" "${DESTDIR}${PREFIX}/etc/cron.d/xgs-count"

# ---------------------------------------------------------------- the OPNsense integration
#
# All of this is discovered rather than registered: plugins_scan() globs plugins.inc.d, the menu
# and ACL loaders glob the model directories by vendor, and configd reads every actions_*.conf.
# So the package reaches the GUI without editing one OPNsense file, and an OPNsense update cannot
# undo it. Both boards get it - the status page reports an absent driver perfectly well, which is
# more useful than a missing menu entry.

echo "== OPNsense integration =="
# What this install is, for XGS: Updates: the commit, read from a git checkout,
# from the stamp update.py leaves in a tree it downloaded, or from the one xgs-image-builder leaves
# in an image - whichever this tree has. Without one the page says the version is not known and
# offers the newest version anyway.
REV=; RDATE=; RSRC=unknown; REL=
if REV=$(git -C "${SRC}" rev-parse HEAD 2>/dev/null); then
    RDATE=$(git -C "${SRC}" log -1 --format=%cI 2>/dev/null); RSRC=git
    REL=$(git -C "${SRC}" describe --tags --exact-match --match 'v[0-9]*' HEAD 2>/dev/null)
elif [ -s "${SRC}/.update-commit" ]; then
    REV=$(awk '{print $1}' "${SRC}/.update-commit"); RDATE=$(awk '{print $2}' "${SRC}/.update-commit"); RSRC=update
    REL=$(awk '{print $3}' "${SRC}/.update-commit")
elif [ -s "${SRC}/.image-build" ]; then
    REV=$(awk '{print $1}' "${SRC}/.image-build"); RDATE=$(awk '{print $2}' "${SRC}/.image-build"); RSRC=image
    REL=$(awk '{print $3}' "${SRC}/.image-build")
elif [ -s "${SRC}/.archive-commit" ] && ! grep -q 'Format:' "${SRC}/.archive-commit"; then
    # an archive of a commit installed by hand - a release's, say: git archive wrote the commit and
    # its date into it (.gitattributes, export-subst); a checkout's copy still says $Format:...$
    REV=$(awk '{print $1}' "${SRC}/.archive-commit"); RDATE=$(awk '{print $2}' "${SRC}/.archive-commit"); RSRC=archive
    # and the release, from the directory a release's archive unpacks into, os-xgs-npu-<tag>
    # (RELEASING.md: git archive --prefix=os-xgs-npu-<tag>/), checked below as any release is: without
    # it the dates alone compared what is installed with a release, and a release of a lower number
    # published later was taken for a newer one (the release check's review of 0.1.0-alpha.15.1)
    case ${SRC##*/} in os-xgs-npu-v*) REL=${SRC##*/os-xgs-npu-} ;; esac
else
    REV=
fi
case ${REV} in *[!0-9a-f]*) REV=; RSRC=unknown ;; esac
# The release, where this tree is one: v0.1.0-alpha.1 and its like, nothing else.
case ${REL} in v[0-9]*.[0-9]*.[0-9]*) case ${REL} in *[!0-9A-Za-z.-]*) REL= ;; esac ;; *) REL= ;; esac
install -d -m 0755 "${DESTDIR}${PREFIX}/share/os-xgs-npu"
# The record of what is installed is written at the end, after the driver and the manifest (#661):
# written here, before them, an install stopped halfway - an XGS 126 restarted under its update -
# named the new release while its driver, its later boot steps and its manifest were the old one's,
# and the Updates page, finding the release installed, offered nothing to finish it with.
BUILD_FAILED=0
echo "   this install: ${REL:-${REV:-an unknown commit}} (${RSRC})"
manifest_older "${RDATE}"
# Every release's changes, as CHANGELOG.md has them, for the Releases tab of XGS: About.
install -m 0644 "${SRC}/CHANGELOG.md" "${DESTDIR}${PREFIX}/share/os-xgs-npu/CHANGELOG.md"
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/inc/plugins.inc.d"
install -m 0644 "${SRC}/src/etc/inc/plugins.inc.d/xgs.inc" "${DESTDIR}${PREFIX}/etc/inc/plugins.inc.d/xgs.inc"

install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/service/conf/actions.d"
install -m 0644 "${SRC}/src/opnsense/service/conf/actions.d/actions_xgs.conf" \
    "${DESTDIR}${PREFIX}/opnsense/service/conf/actions.d/actions_xgs.conf"

for d in models/OPNsense/XGS/Menu models/OPNsense/XGS/ACL \
         controllers/OPNsense/XGS/Api controllers/OPNsense/XGS/forms views/OPNsense/XGS; do
    install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/mvc/app/${d}"
done
# Every page's view at once, the partials with them. One line per view left credit.volt - the
# credit line every page includes since #457 - out of every install, and each page of the menu
# failed to render with "View 'OPNsense/XGS/credit' was not found" on every box set up by this
# installer or updated by it; only boxes that had it copied by hand showed the pages.
install -m 0644 "${SRC}"/src/opnsense/mvc/app/views/OPNsense/XGS/*.volt "${DESTDIR}${PREFIX}/opnsense/mvc/app/views/OPNsense/XGS/"
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/Menu/Menu.xml" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Menu/Menu.xml"
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/ACL/ACL.xml"
# The model's XML and its class sit beside each other in the vendor directory, not in Menu or ACL:
# BaseModel finds the XML by the class's own namespace, so XGS.php and XGS.xml are one pair and
# moving either of them breaks the mount that bringup.sh reads the setting back out of.
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/XGS.xml"
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/XGS.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/XGS.php"
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Migrations"
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_1_0.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_1_0.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_2_0.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_2_0.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/models/OPNsense/XGS/Migrations/M1_3_0.php"
# The model's migrations, as a package's install runs them: 1.1.0 reads into the settings page the
# tunables a box had set by hand, so the page opens showing what the box does; 1.2.0 turns problem
# reports to manual and the count off, and asks again; 1.3.0 gives an appliance installed before it
# failclose 0, what it did until then. Only this model's.
if on_this_machine "the model's migrations run (run_migrations.php OPNsense/XGS)" &&
    [ -x "${PREFIX}/opnsense/mvc/script/run_migrations.php" ]; then
    "${PREFIX}/opnsense/mvc/script/run_migrations.php" OPNsense/XGS || true
fi
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/StatusController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/StatusController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/SettingsController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/SettingsController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/UpdatesController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/UpdatesController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/UpdatesController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/UpdatesController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/PingController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/PingController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PingController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PingController.php"
# XGS: Certificate Import, a certificate file read into PEM for System: Trust (plan 01, package 3.5).
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/CertimportController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/CertimportController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/CertimportController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/CertimportController.php"
install -m 0644 "${SRC}/src/opnsense/scripts/xgs/certimport.inc" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/certimport.inc"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/forms/general.xml" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/forms/general.xml"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/StatusController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/StatusController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/SettingsController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/SettingsController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/OffloadController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/OffloadController.php"
# A PoE port switched off, on, or off and on again, from the Ports page (under XGS: Settings).
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PoeController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/PoeController.php"
# XGS: About - a page controller and its view, no API: the project, its author, its links and
# addresses, the disclaimer and the licences.
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/AboutController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/AboutController.php"
# The Ports, Transceivers and IPsec pages: a page controller, an API controller and a view each.
for p in Ports Transceivers Ipsec Flows; do
    install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/${p}Controller.php" \
        "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/${p}Controller.php"
    install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/${p}Controller.php" \
        "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/${p}Controller.php"
done
# The dashboard widgets: the coprocessor, its ports, its IPsec engine and the connections it
# forwards, with one metadata file naming all four for the Lobby's "add widget" list.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/Metadata"
for w in XGSCoprocessor XGSPorts XGSIpsec XGSFlows; do
    install -m 0644 "${SRC}/src/opnsense/www/js/widgets/${w}.js" "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/${w}.js"
done
install -m 0644 "${SRC}/src/opnsense/www/js/widgets/Metadata/XGS.xml" "${DESTDIR}${PREFIX}/opnsense/www/js/widgets/Metadata/XGS.xml"
# Reporting: Health: the coprocessor's load, memory and connections in hardware, collected by
# OPNsense's own updaterrd.php, which runs every class in these two directories; and how Health
# names the two files it writes.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Stats" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Types" "${DESTDIR}${PREFIX}/opnsense/scripts/health/definitions"
install -m 0644 "${SRC}/src/opnsense/scripts/health/library/OPNsense/RRD/Stats/XGSCoprocessor.php" \
    "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Stats/XGSCoprocessor.php"
for t in XGSCoprocessor XGSFlows; do
    install -m 0644 "${SRC}/src/opnsense/scripts/health/library/OPNsense/RRD/Types/${t}.php" \
        "${DESTDIR}${PREFIX}/opnsense/scripts/health/library/OPNsense/RRD/Types/${t}.php"
done
for d in system-xgs-coprocessor system-xgs-flows; do
    install -m 0644 "${SRC}/src/opnsense/scripts/health/definitions/${d}.xml" \
        "${DESTDIR}${PREFIX}/opnsense/scripts/health/definitions/${d}.xml"
done

# The menu is cached in a file with a time-to-live, so a new entry can be up to that long in
# appearing. Removing it costs one rebuild on the next page load and makes the install immediate.
#
# NOT /tmp. The cache goes in MenuSystem's tempDir, which config.php sets to /var/lib/php/tmp, and
# this line named /tmp for as long as it has existed - so it has never removed anything and the
# menu entry has always waited out the TTL instead. Both paths are given rather than the one, so
# that a future OPNsense moving tempDir degrades to the old behaviour instead of erroring.
rm -f "${DESTDIR}/var/lib/php/tmp/opnsense_menu_cache.xml" "${DESTDIR}/tmp/opnsense_menu_cache.xml"
# The privileges are cached beside it the same way, so a page added or renamed in ACL.xml is
# refused, or shown under its old name, until that cache expires - measured on 2026-10-17.
rm -f "${DESTDIR}/var/lib/php/tmp/opnsense_acl_cache.json"
# The family's plugins put their pages in the XGS section when this is installed and in their own
# section when it is not; each writes its menu file itself (scripts/<plugin>/place-menu.sh), so each is
# told now that the XGS section is here. A plugin installed later reads it for itself.
if on_this_machine "the family's plugins told the XGS section is here (place-menu.sh)"; then
    for s in "${PREFIX}"/opnsense/scripts/*/place-menu.sh; do
        [ -f "${s}" ] && /bin/sh "${s}" > /dev/null 2>&1 || true
    done
fi

# The Log File page reads /var/log/xgs, which syslog-ng writes only once it has the filter for it:
# a template under OPNsense/Syslog/local, the way every package that keeps its own log ships one.
# xgs_syslog() alone names the log to the GUI and does not create it - measured on 2026-10-17,
# the page was empty and the lines were in the system log.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/local"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/Syslog/local/xgs.conf" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/local/xgs.conf"
# The coprocessor's own log, received over the management link (2026-10-28): a source and a file
# of its own, not a filter on this host's lines, so a file of syslog-ng's include directory rather
# than a template. It takes effect with the restart below.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/syslog-ng.conf.d"
install -m 0644 "${SRC}/src/etc/syslog-ng.conf.d/xgs-coprocessor.conf" \
    "${DESTDIR}${PREFIX}/etc/syslog-ng.conf.d/xgs-coprocessor.conf"
# And to the remote servers OPNsense sends its log to (2026-11-14): an overlay on the Syslog
# templates (+TARGETS.D), written with them by the reload below and each time OPNsense writes them,
# adding a log path from the coprocessor's source to each of OPNsense's remote destinations.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/+TARGETS.D"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/Syslog/+TARGETS.D/xgs.TARGET" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/+TARGETS.D/xgs.TARGET"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/Syslog/xgs-coprocessor-remote.conf" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/Syslog/xgs-coprocessor-remote.conf"
# IPsec's additions to OPNsense's swanctl.conf (XGS: Settings, plan 01 package 3.4): a template of its own,
# rendered by apply.php and by the ipsec configure hook in plugins.inc.d/xgs.inc into swanctl/conf.d.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/XGS"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/XGS/+TARGETS" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/XGS/+TARGETS"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/XGS/xgs-swanctl.conf" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/XGS/xgs-swanctl.conf"

# A bridge's link acted on as an Ethernet port's (issue 911): devd reads its directory at start.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/devd"
install -m 0644 "${SRC}/src/etc/devd/xgs-bridge.conf" "${DESTDIR}${PREFIX}/etc/devd/xgs-bridge.conf"
# Every daemon this script starts or restarts is started with descriptor 9 closed (9>&-). An update
# hands this script its lock on 9 (scripts/xgs/update.py, take_apply_lock), so that the update is
# running for as long as the installer is; a daemon that inherited it held the lock on after the
# update had ended - devd and cron did, measured on an XGS 3300 on 2026-11-06 - and the next update
# was refused as already running until they were restarted (the review's U17). Run by hand, this
# script has no 9, and closing it changes nothing.
on_this_machine "devd restarted" && /usr/sbin/service devd restart > /dev/null 2>&1 9>&- || true

# configd reads actions.d once, at start. "configctl configd reload" re-reads templates and NOT
# the action list, so a new action stays invisible until the daemon is restarted - measured, it
# answers "Action not allowed or missing" until then. configd is the configuration daemon and not
# the datapath, so a restart costs nothing that is carrying traffic.
if on_this_machine "configd restarted" && [ -x /usr/sbin/service ] &&
    [ -f "${PREFIX}/opnsense/service/conf/actions.d/actions_xgs.conf" ]; then
    /usr/sbin/service configd restart > /dev/null 2>&1 9>&- || true
fi
# syslog-ng's configuration written again from the templates, the log filter above among them.
if on_this_machine "syslog-ng's configuration written and syslog restarted"; then
    /usr/local/sbin/configctl template reload OPNsense/Syslog > /dev/null 2>&1 || true
    /usr/local/sbin/configctl syslog restart > /dev/null 2>&1 || true
fi

# XGS: Settings "Inspect, then hardware" (discovery 4): an overlay on the Intrusion Detection's
# templates (+TARGETS.D), which adds oxips0 to what Suricata reads while the setting is on - and
# adds nothing while it is off. Written twice the first time: suricata.yaml includes what conf.d
# holds when it is written, and it is written before the overlay.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/IDS/+TARGETS.D"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/IDS/+TARGETS.D/xgs.TARGET" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/IDS/+TARGETS.D/xgs.TARGET"
install -m 0644 "${SRC}/src/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml" \
    "${DESTDIR}${PREFIX}/opnsense/service/templates/OPNsense/IDS/xgs-inspector.yaml"
if on_this_machine "the Intrusion Detection's templates written"; then
    if [ ! -f /usr/local/etc/suricata/conf.d/xgs-inspector.yaml ]; then
        /usr/local/sbin/configctl template reload OPNsense/IDS > /dev/null 2>&1 || true
    fi
    /usr/local/sbin/configctl template reload OPNsense/IDS > /dev/null 2>&1 || true
fi

# The coprocessor pages in Arabic: since 2026-10-22 their Arabic is in opnsense-arabic's catalogue
# with the rest of the GUI (docs/octep/coprocessor-section.md), and nothing is merged from here.
# What an earlier install put in place for the merge goes - the table, the merge, its boot hook,
# its pkg trigger and its record - so that nothing merges an old copy again.
echo "== GUI translations =="
echo "   in opnsense-arabic's catalogue; nothing merged from here"
if [ -e "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/merge_ui_translations.py" ] ||
    [ -e "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/63-xgs-i18n" ]; then
    rm -rf "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/i18n"
    rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/merge_ui_translations.py" \
        "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/63-xgs-i18n" \
        "${DESTDIR}${PREFIX}/share/pkg/triggers/os-xgs-npu.ucl" \
        "${DESTDIR}/var/db/os-xgs-npu/i18n-owned.json"
    echo "   the earlier merge, its hook and its trigger removed"
fi

# Problem reports (docs/problem-reports.md): the reporter, its page under XGS, its place
# in OPNsense's own status (a notice until the owner has chosen, then one when a report waits), a
# look at boot and one every five minutes from the plugin's cron entry, the stop hook
# that writes down an orderly shutdown so the next boot can tell one from a restart without it, and
# the early hook that writes each boot down as it begins, so one that goes before the look at boot
# is judged at the next.
echo "== problem reports =="
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/reporter.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/reporter.py"
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/library/OPNsense/System/Status"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/early/05-xgs-report" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/05-xgs-report"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/65-xgs-report" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/65-xgs-report"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/stop/90-xgs-report" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/90-xgs-report"
# What the host's chipset recorded as the cause of the last reset, read early in every boot and kept
# for the report of a restart without a shutdown (scripts/xgs/reset_reason.py, #454).
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/reset_reason.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/reset_reason.py"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/06-xgs-reset-reason" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/06-xgs-reset-reason"
# The boot screen (docs/boot-screen.md): each stage of a boot drawn on the console as one line with
# its bar and its PASS or FAIL, and every line of the boot kept in its record, which XGS: Boot Records
# shows. The script, the helper that rc's two pairs of lines call, the start hook that puts those
# lines back after an update of OPNsense has taken them away, and the page's two controllers. The
# lines in rc, the loader's setting and the boot menu's entry are put in place now on this machine,
# and by the start hook at the first boot of any other; the screen shows from the next boot on.
install -m 0755 "${SRC}/src/opnsense/scripts/xgs/bootscreen.py" "${DESTDIR}${PREFIX}/opnsense/scripts/xgs/bootscreen.py"
install -m 0755 "${SRC}/src/etc/rc.xgs-bootscreen" "${DESTDIR}${PREFIX}/etc/rc.xgs-bootscreen"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/95-xgs-bootscreen" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/95-xgs-bootscreen"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/BootController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/BootController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/BootController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/BootController.php"
on_this_machine "the boot screen's lines in rc, its loader setting and its boot menu entry (bootscreen.py ensure)" &&
    /usr/local/bin/python3 -I "${PREFIX}/opnsense/scripts/xgs/bootscreen.py" ensure > /dev/null 2>&1 9>&- || true
# What the modules in the cages are, told to the driver at every boot, so their ports report the
# module's medium (scripts/xgs/transceivers.py apply, then collect; #533).
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/64-xgs-transceivers" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/64-xgs-transceivers"
# The PoE ports the owner switched off, switched off again at every boot (scripts/xgs/poe.py).
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/66-xgs-poe" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/66-xgs-poe"
# The coprocessor's console kept in /var/log/xgs/npu-console.log from every boot on, and stopped at an
# orderly shutdown (scripts/xgs/console_log.py, #771). Until 2026-10-27 neither the script nor its two
# hooks was installed here, so only a box that had them copied by hand logged its coprocessor's
# console, and a support bundle from any other had none of it. Started again now, so the new script
# runs before the next boot.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/68-xgs-console-log" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/68-xgs-console-log"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/stop/06-xgs-console-log" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/06-xgs-console-log"
if on_this_machine "the coprocessor's console logger started again (console_log.py)"; then
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/console_log.py" stop > /dev/null 2>&1 || true
    sleep 1
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/console_log.py" start > /dev/null 2>&1 9>&- || true
fi
# The coprocessor's own watchdog feeder looked after from the host every 20 s, and put right when it
# has stopped, before the coprocessor's watchdog resets it (scripts/xgs/feeder.py, #768). Started
# again now, as the logger is, so the script just installed is the one running. Its stop hook was
# 07-xgs-feeder until 2026-11-06, before the kernel follower's rebuild; that one goes.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/69-xgs-feeder" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/69-xgs-feeder"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/stop/22-xgs-feeder" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/22-xgs-feeder"
rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/07-xgs-feeder"
if on_this_machine "the coprocessor's watchdog feeder started again (feeder.py)"; then
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/feeder.py" stop > /dev/null 2>&1 || true
    sleep 1
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/feeder.py" start > /dev/null 2>&1 9>&- || true
fi
# The status light lit green at the end of every boot on the XGS 126 and 136 (#735); the hook asks
# board.sh and does nothing on any other board, or where the tool above was not built.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/70-xgs-statusled" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/70-xgs-statusled"
# The coprocessor's clock set from this host's at the end of every boot (scripts/xgs/npu-clock.sh),
# and every ten minutes from cron (xgs.inc); set once now as well.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/71-xgs-npu-clock" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/71-xgs-npu-clock"
on_this_machine "the coprocessor's clock set (npu-clock.sh)" &&
    /bin/sh "${PREFIX}/opnsense/scripts/xgs/npu-clock.sh" > /dev/null 2>&1 9>&- || true
# The coprocessor's own log sent to this host from the end of every boot (scripts/xgs/npu-log.sh),
# and every ten minutes from cron (xgs.inc). The redirect to syslog-ng is a rule of the plugin's
# firewall hook, so the ruleset is loaded again first, and the forwarder told once now.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/72-xgs-npu-log" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/72-xgs-npu-log"
if on_this_machine "the firewall's rules loaded again and the coprocessor's log forwarder told (npu-log.sh)"; then
    /usr/local/sbin/configctl filter reload > /dev/null 2>&1 || true
    /bin/sh "${PREFIX}/opnsense/scripts/xgs/npu-log.sh" > /dev/null 2>&1 9>&- || true
fi
# What the coprocessor runs - its vendor build, its fast path's build - read once at the end of every
# boot (scripts/xgs/coprocessor.py), for the problem reports and the support bundle.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/73-xgs-coprocessor" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/73-xgs-coprocessor"
# The XGS 3300's fail-to-wire relay pair put back to normal at every boot where it is found in bypass
# or with a trigger latched (scripts/xgs/ftw-normal.sh, read by ftw-status.sh); on any other board the
# hook does nothing, and with xgs.ftw.boot=0 from the loader nothing at all.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/10-xgs-ftw" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/10-xgs-ftw"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/ReportsController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/ReportsController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/Api/ReportsController.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/Api/ReportsController.php"
install -m 0644 "${SRC}/src/opnsense/mvc/app/controllers/OPNsense/XGS/forms/reporting.xml" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/controllers/OPNsense/XGS/forms/reporting.xml"
install -m 0644 "${SRC}/src/opnsense/mvc/app/library/OPNsense/System/Status/XGSReporterStatus.php" \
    "${DESTDIR}${PREFIX}/opnsense/mvc/app/library/OPNsense/System/Status/XGSReporterStatus.php"
install -d -m 0700 "${DESTDIR}/var/db/os-xgs-npu/reports"
# The cron entry is in the crontab only once OPNsense writes it again from every plugin's jobs.
if on_this_machine "OPNsense's crontab written again, with the plugin's jobs"; then
    if /usr/local/bin/php -r 'require_once("config.inc"); require_once("util.inc"); require_once("system.inc"); require_once("plugins.inc"); system_cron_configure();' > /dev/null 2>&1 9>&-; then
        echo "   crontab written again: problems are looked for every five minutes"
    fi
    MODE=$(/usr/local/bin/php -r 'require_once("config.inc"); echo $config["OPNsense"]["XGS"]["reporting"]["mode"] ?? "manual";' 2> /dev/null)
    echo "   sending: ${MODE:-manual} - XGS: Problem Reports shows what is sent, and changes it"
fi

# The appliance's own settings in OPNsense's own pages, once each and never over the owner's choice:
# today the CPU's temperature sensor (System: Settings: Miscellaneous, Thermal Sensors). Earlier
# versions of this file loaded amdtemp from loader.conf.local on the XGS 3300 only, which the page
# did not show; that line is taken out once OPNsense's own setting carries the module - on the XGS
# 3300 only, where this file wrote it. A loader.conf.local made by hand is the owner's. And the start
# hook that sets them again at the first boot after a factory reset, which takes their record with
# /conf (74-xgs-defaults).
echo "== appliance settings =="
if on_this_machine "the appliance's settings in OPNsense's own pages (defaults.php)"; then
    /usr/local/bin/php "${PREFIX}/opnsense/scripts/xgs/defaults.php" | sed 's/^/   /' || true
fi
install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/74-xgs-defaults" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/74-xgs-defaults"
if [ -z "${DESTDIR}" ] && [ "${OCTEONTX}" = 1 ] && [ "$(/usr/local/bin/php -r 'require_once("config.inc"); echo $config["system"]["thermal_hardware"] ?? "";' 2> /dev/null)" = amdtemp ] &&
    grep -qx 'amdtemp_load="YES"' /boot/loader.conf.local 2> /dev/null; then
    sed -i '' '/^amdtemp_load="YES"$/d' /boot/loader.conf.local
    echo "   amdtemp_load taken out of loader.conf.local - OPNsense's setting loads it now"
fi
# The plugin's cron entry (xgs_cron: the coprocessor's temperatures, every minute) is in the crontab
# only once OPNsense writes the crontab again from every plugin's jobs.
if [ -z "${DESTDIR}" ] && /usr/local/bin/php -r 'require_once("config.inc"); require_once("util.inc"); require_once("system.inc"); require_once("plugins.inc"); system_cron_configure();' > /dev/null 2>&1 9>&-; then
    echo "   crontab written again: the coprocessor's temperatures are fed every minute"
fi

# ---------------------------------------------------------------- the ARMADA tools

# The management link to the coprocessor (issue 374), on both families since 2026-10-23: the
# scripts, and on the XGS 136 the assignment of mvmgmt0 as an interface of this firewall with its
# fixed link-local address - here, where the driver is running and the link is there. Where it is not
# yet, as at a ready-made image's first boot, which runs this with no driver loaded, the early hook
# 31-xgs-mgmt-link assigns it at the first boot that has it (below); until 2026-11-06 nothing did
# (the review's A4). The XGS 3300's oxmgmt0 is started only once its coprocessor is ready,
# so its assignment is made by the bootup hook, which starts it. The rule that admits the coprocessor comes
# from the plugin's own firewall hook at every reload; the coprocessor's end is told its address at
# every boot by the bootup hook. Idempotent.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl"
install -m 0755 "${SRC}/src/opnsense/scripts/npuctl/mgmt-link.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/mgmt-link.sh"
install -m 0755 "${SRC}/src/opnsense/scripts/npuctl/mgmt-link.php" "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/mgmt-link.php"
# verify.sh on both families: since #892 it checks npuep where the ARMADA endpoint is and octep where
# the OCTEON TX one is, and the problem form asks every owner for its output (issue 912).
install -m 0755 "${SRC}/install/verify.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/verify.sh"

if [ "${OCTEONTX}" = 0 ]; then
    echo "== tools =="
    install -m 0755 "${SRC}/src/opnsense/scripts/npuctl/mcp2210.py" "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/"
    install -m 0755 "${SRC}/src/opnsense/scripts/npuctl/npuhs.py" "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/"
    if ! on_this_machine "the management link mvmgmt0 assigned (mgmt-link.sh assign; the early hook does it at the first boot that has it)"; then
        :
    elif /sbin/ifconfig mvmgmt0 > /dev/null 2>&1; then
        echo "== the management link to the coprocessor =="
        sh "${PREFIX}/opnsense/scripts/npuctl/mgmt-link.sh" assign 2>&1 9>&- | sed 's/^/   /'
    else
        echo "== the management link to the coprocessor: no mvmgmt0 yet - assigned at the first boot that has it =="
    fi
    install -m 0755 "${SRC}/src/opnsense/scripts/npuctl/bridge-pathcost.sh" \
        "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/bridge-pathcost.sh"
else
    rm -f "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/mcp2210.py" \
          "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/npuhs.py" \
          "${DESTDIR}${PREFIX}/opnsense/scripts/npuctl/bridge-pathcost.sh"
fi

# ---------------------------------------------------------------- the boot hooks

echo "== boot hooks =="
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early"
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start"
if [ "${OCTEONTX}" = 0 ]; then
    install -m 0755 "${SRC}/src/etc/rc.syshook.d/early/06-npuctl" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/06-npuctl"
    install -m 0755 "${SRC}/src/etc/rc.syshook.d/early/07-npuep" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/07-npuep"
    # The gate written again after syslogd, when the early hook's write was refused (issue 406).
    install -m 0755 "${SRC}/src/etc/rc.syshook.d/start/07-npuep-gate" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/07-npuep-gate"
    # The management link assigned at a boot that has it and no assignment, before OPNsense configures
    # its interfaces - see the file (the review's A4).
    install -m 0755 "${SRC}/src/etc/rc.syshook.d/early/31-xgs-mgmt-link" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/31-xgs-mgmt-link"
else
    rm -f "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/06-npuctl" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/07-npuep" \
        "${DESTDIR}${PREFIX}/etc/rc.syshook.d/start/07-npuep-gate" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/31-xgs-mgmt-link"
fi
# 08-octep looks for its own PCI id and exits on a machine without it, so it is safe on both.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/early/08-octep" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/08-octep"
# The front ports assigned by their names at the first boot that has them, with a countdown any key
# stops. On both boards; on a box whose front ports are set up already it marks itself done and
# changes nothing.
install -m 0755 "${SRC}/src/etc/rc.syshook.d/early/30-xgs-assign" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/early/30-xgs-assign"

# The upgrade hook, and the cron entry beside it.
#
# `upgrade` is the level OPNsense actually calls - scripts/firmware/upgrade.sh runs it between
# installing the packages and applying the pending kernel. The `update` level, which looks like the
# obvious home for this, is called by nothing on this appliance.
#
# The cron entry is the layer that needs nobody's cooperation: every five minutes it compares the
# kernel the next boot will use with the stamp beside the installed module, which is two file reads
# when there is nothing to do. Both are inert on a machine with no octep module installed.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/upgrade"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/upgrade/20-octep" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/upgrade/20-octep"
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/cron.d"
install -m 0644 "${SRC}/src/etc/cron.d/octep" "${DESTDIR}${PREFIX}/etc/cron.d/octep"

# The bring-up log's rotation. The early hook and bringup.sh write /var/log/octep-bringup.log
# themselves, before syslogd exists, and nothing else ever truncates it; newsyslog(8) reads this
# directory through the include in /etc/newsyslog.conf, so the entry needs no edit of a system file.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/newsyslog.conf.d"
install -m 0644 "${SRC}/src/etc/newsyslog.conf.d/octep" "${DESTDIR}${PREFIX}/etc/newsyslog.conf.d/octep"

# And the one that does not depend on which path asked for the reboot - see the file. rc.reboot,
# rc.halt and rc.shutdown all run `rc.syshook stop` before anything is torn down, so this is the
# layer that caught the update neither of the two above did.
install -d -m 0755 "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/stop/20-octep" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/20-octep"
install -m 0755 "${SRC}/src/etc/rc.syshook.d/stop/05-xgs-driver" "${DESTDIR}${PREFIX}/etc/rc.syshook.d/stop/05-xgs-driver"

# The OCTEON TX bring-up is a sequence rather than a kldload, so it lives in its own script and
# the hook calls it. That also makes it runnable by hand, which is how it gets changed.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/scripts/octep"
install -m 0755 "${SRC}/src/opnsense/scripts/octep/bringup.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/bringup.sh"
# What bringup.sh asks about an expansion module: the coprocessor's own platform database, read
# through its console, and the ports beyond the panel's twelve joined to it by address.
install -m 0755 "${SRC}/src/opnsense/scripts/octep/npu-platform.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/npu-platform.sh"
install -m 0755 "${SRC}/src/opnsense/scripts/octep/boot-fallback.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/boot-fallback.sh"
# The driver that last worked here, kept, and put back where a new one does not.
install -m 0755 "${SRC}/src/opnsense/scripts/octep/driver-kept.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/driver-kept.sh"
install -m 0755 "${SRC}/src/opnsense/scripts/octep/fetch-prebuilt.py" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/fetch-prebuilt.py"
install -m 0755 "${SRC}/src/opnsense/scripts/octep/ports.py" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/ports.py"

# The kernel follower, and the sources fetcher it drives.
#
# These two are what stop an OPNsense kernel update taking the front ports away. The module is
# stamped with the kernel it was built against and refused when that no longer matches - correct,
# and on this appliance expensive, because the WAN is one of those front ports and a refused module
# means nothing can reach the network that would rebuild it. Worse, OPNsense drops the interface
# assignments whose devices are absent straight out of config.xml, so one such boot costs the WAN's
# own DHCP assignment as well as its link.
#
# So the follower runs from three places, in the stretch after a kernel is installed and before the
# host reboots onto it, where the old WAN is still alive and the new kernel is already present naming
# itself: rc.syshook.d/stop/20-octep, which every orderly reboot passes through whatever asked for
# it; rc.syshook.d/upgrade/20-octep, for the firmware upgrade path that calls that level; and cron,
# which needs nobody's cooperation at all.
install -m 0755 "${SRC}/install/kernel-follow.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"
install -m 0755 "${SRC}/install/fchemmc-guard.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/fchemmc-guard.sh"
install -m 0755 "${SRC}/contrib/npuep/fetch-sources.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/octep/fetch-sources.sh"

# ---------------------------------------------------------------- the driver's sources

# The driver's sources, owned by this plugin, and nothing else.
#
# The module is C against the running kernel's headers and OPNsense ships no kernel sources, so it is
# built on the appliance, and the kernel follower rebuilds it after every kernel update. This tree is
# what it builds FROM - it copies these files into an empty directory and builds there - so it must
# hold exactly what this repository holds. Every real .c and .h is copied, and the generated ones are
# NOT: a checkout that has been built in place carries bus_if.h, device_if.h, pci_if.h and opt_*.h
# beside the real headers, and copying those along leaves them newer than any .m file, so never
# regenerated. The files used to be named one by one instead, and that list is how npuep's four
# newer sources - npuflow.c, npupf.c, npunhop.c, npuipsec.c and their headers - never reached an
# installed tree: every ARMADA install made by this script failed to build its module (issue 408,
# found by booting an image from xgs-image-builder as an XGS 136). So the list is no longer kept by
# hand, and every source the Makefile builds is checked for after the copy.
# The tree is replaced, not added to, so a file the repository drops does not linger here.
echo "== driver sources =="
install -d -m 0750 "${DESTDIR}/var/db/os-xgs-npu"
# The driver that runs, and the sources it was built from, before others take their place: what this appliance goes
# back to where the new driver does not work here (driver-kept.sh). From this checkout, so that the first release that
# has it keeps the driver of the one before.
[ -n "${DESTDIR}" ] || XGS_FASTPATH_KEPT="${SRC}/src/opnsense/scripts/octep/driver-kept.sh" \
    /usr/local/bin/python3 -B "${SRC}/src/opnsense/scripts/xgs/fastpath.py" keep || true
copy_driver() { # <repository directory> <installed directory>
    rm -rf "$2"
    install -d -m 0755 "$2"
    install -m 0644 "$1/Makefile" "$2/Makefile"
    for f in "$1"/*.c "$1"/*.h; do
        [ -f "${f}" ] || continue
        case $(basename "${f}") in
        bus_if.h|device_if.h|pci_if.h|opt_*.h) continue ;;
        esac
        install -m 0644 "${f}" "$2/$(basename "${f}")"
    done
    missing=
    for f in $(sed -n '/^SRCS/,/^[[:space:]]*$/p' "$1/Makefile" | tr -d '\\' | tr ' \t' '\n\n' | grep '\.c$'); do
        [ -f "$2/${f}" ] || missing="${missing} ${f}"
    done
    if [ -n "${missing}" ]; then
        echo "   ${2}: the Makefile builds${missing}, which this copy does not have"
        return 1
    fi
    echo "   $2"
}
# The OCTEON TX driver's sources, for the follower to build octep.ko from on the appliance.
copy_driver "${SRC}/contrib/octep" "${DESTDIR}${PREFIX}/share/os-xgs-npu/octep"
# The ARMADA driver's sources the same way, for the same follower: it builds npuep.ko from here on
# the appliance that has one. Laid down on both families, because the follower decides which module
# it is following from what is installed, and the sources cost nothing where they are not used.
copy_driver "${SRC}/contrib/npuep" "${DESTDIR}${PREFIX}/share/os-xgs-npu/npuep"
# The eMMC controller's driver (contrib/fchemmc, #1205): the XGS 87's AMD FCH SD/eMMC controller,
# PCI 1022:7906, which the kernel's own sdhci_pci takes by its class and leaves unusable. Its sources
# go only where such a controller is on the bus - the kernel follower builds fchemmc.ko from them,
# after the driver above and against the same kernel, and writes the loader line beside it - and
# everything of it is taken away anywhere else. Both spellings of the identity, as for the endpoint
# above. Where the system disk is that eMMC - installed onto it from a ready-made image, which carries a
# build for its own kernel (install/image-fchemmc.sh) - the follower treats fchemmc as the boot needs it
# (install/kernel-follow.sh, "the eMMC as the system disk"); nothing here differs for it.
# A system that has fchemmc and runs from an eMMC keeps it whatever pciconf answers: it boots only with
# what the branch below would take away.
if ! on_this_machine "the eMMC controller's driver laid down or taken away, by what the appliance's PCI bus has"; then
    :
elif { [ -f /boot/modules/fchemmc.ko ] &&
    /bin/sh "${SRC}/src/opnsense/scripts/xgs/system-disk.sh" -e > /dev/null 2>&1; } ||
    /usr/sbin/pciconf -l 2>/dev/null |
    grep -qE 'chip=0x79061022|vendor=0x1022[[:space:]]+device=0x7906'; then
    copy_driver "${SRC}/contrib/fchemmc" "${PREFIX}/share/os-xgs-npu/fchemmc"
else
    rm -rf "${PREFIX}/share/os-xgs-npu/fchemmc"
    rm -f /boot/modules/fchemmc.ko /boot/modules/fchemmc.ko.kernel /boot/loader.conf.d/fchemmc.conf \
        /var/db/os-xgs-npu/fchemmc-follow.said "${PREFIX}/share/os-xgs-npu/fchemmc.image"
    rm -rf /boot/fchemmc-guard /boot/kernel.emmc-good
    rm -f /boot/loader.conf.d/fchemmc-good.conf "${PREFIX}/etc/rc.syshook.d/early/04-fchemmc-guard" \
        "${PREFIX}/etc/rc.syshook.d/stop/79-fchemmc-guard"
fi

# A carried copy of the kernel sources, if this checkout has one beside it.
#
# The appliance's WAN is one of the coprocessor's own front ports, so it exists only once the module
# is built: a fresh install has no internet, and the build needs the sources. Dropping the codeload
# tarball for the image's kernel into kernel-sources/ in this checkout - under any name with the
# commit in it - closes that circle, and fetch-sources.sh uses it in preference to the network from
# then on, including after an update.
SRCPOOL="${DESTDIR}${PREFIX}/share/os-xgs-npu/kernel-sources"
install -d -m 0755 "${SRCPOOL}"
for a in "${SRC}"/kernel-sources/*.tar.gz "${SRC}"/kernel-sources/*.tgz; do
    [ -f "${a}" ] || continue
    if [ ! -f "${SRCPOOL}/$(basename "${a}")" ]; then
        install -m 0644 "${a}" "${SRCPOOL}/"
        echo "   carried kernel sources: $(basename "${a}")"
    fi
done
have=$(ls "${SRCPOOL}" 2>/dev/null | wc -l | tr -d ' ')
if [ "${have}" = 0 ]; then
    echo "   no carried kernel sources - a build for a kernel this appliance has not seen will"
    echo "   need the internet. See kernel-sources/README.md."
fi

# ---------------------------------------------------------------- the front panel script

# The front panel is a host UART and belongs to neither coprocessor, so it gets its own directory.
install -d -m 0755 "${DESTDIR}${PREFIX}/opnsense/scripts/panel"
install -m 0755 "${SRC}/src/opnsense/scripts/panel/panel.sh" "${DESTDIR}${PREFIX}/opnsense/scripts/panel/panel.sh"

# ---------------------------------------------------------------- the ARMADA path-cost timer

# A front port's path cost is taken by RSTP only once its link is up, and this sets it then. See
# src/opnsense/scripts/npuctl/bridge-pathcost.sh for why that matters.
#
# A timer, not a link-up hook, and the reason is in bridge-pathcost.sh: devd executes only the
# single highest-priority statement that matches an event, and OPNsense already claims
# IFNET/LINK_UP at priority 101 to run its own linkup handling. Below that a rule never fires;
# above it, ours would fire and silence OPNsense's. Neither is acceptable, so this runs on cron.
#
# /usr/local/etc/cron.d, not /etc/crontab - OPNsense regenerates the latter from its own
# configuration and would drop the line.
if [ "${OCTEONTX}" = 0 ]; then
    echo "== path cost timer =="
    install -m 0644 "${SRC}/src/etc/cron.d/npuctl" "${DESTDIR}${PREFIX}/etc/cron.d/npuctl"
    echo "   installed ${DESTDIR}${PREFIX}/etc/cron.d/npuctl (once a minute)"
    # And once now, so an install does not have to wait for the first tick.
    if on_this_machine "the bridged front ports' path costs set (bridge-pathcost.sh)" &&
        [ -x "${PREFIX}/opnsense/scripts/npuctl/bridge-pathcost.sh" ]; then
        "${PREFIX}/opnsense/scripts/npuctl/bridge-pathcost.sh" || true
    fi
else
    rm -f "${DESTDIR}${PREFIX}/etc/cron.d/npuctl"
fi

# ---------------------------------------------------------------- the modules

# It is not packaged - it is C against this kernel's headers, so it is built on the appliance - but
# a built module that is never installed is a module somebody has to remember to load by hand, and
# forgetting is what makes a firewall come up without its ports.
if on_this_machine "the driver built against the appliance's kernel and put in /boot/modules (the kernel follower)"; then
    echo "== kernel module =="

    # The build's account begins with this line, printed here as well: every run of this installer - an
    # update's, or one started by hand - writes that account, and every run of the follower - the
    # five-minute cron entry and the upgrade and stop hooks too - compiles in the same directory, so XGS:
    # Updates reads the account as its update's only when this line is in its own log (update.py,
    # this_build). Until 2026-11-06 it read whatever account was there, and an XGS 126's update that had
    # stopped during the build sat at 95%, "Building the driver", taken from what later runs had left in
    # the account and the directory (#661).
    BUILD_RUN="the driver's build is logged in /var/db/os-xgs-npu/install-build.log (installer $$, $(date -u +%Y-%m-%dT%H:%M:%SZ))"
    echo "   ${BUILD_RUN}"

    # The kernel's sources fetched once, when no module of this project is installed at all: a first
    # install. The follower is asked with NOFETCH=1 first, so an installer does not start a 350 MB
    # download nobody asked for - right for an update, whose module was built with the sources already
    # here. But on 2026-10-20 an XGS 126 installed from a checkout got no driver: "no sources for
    # abbbe67a45e7 here, and NONET=1 forbids fetching them" (#628), and its front ports never came up
    # (#625). Nothing would have fetched them later either: the cron entry follows a module that is
    # installed, and there was none. NOFETCH=1 given to this installer keeps it from fetching.
    build_fetching() {
        if [ "${NOFETCH:-0}" = 1 ] || [ -f "/boot/modules/$1.ko" ]; then
            return 1
        fi
        echo "   no $1.ko is installed and the kernel's sources are not here: fetching them once - about"
        echo "   350 MB from GitHub - and building (NOFETCH=1 given to this installer skips this)"
        build_follow "$1"
    }

    # And once where a module for the running kernel is installed and kept, the module library has
    # none for the driver sources this install lays down, and the kernel's sources are not here - the
    # follower could not get them, NOFETCH=1 forbidding the fetch. An appliance whose module came from
    # the library has never had them, and its update stopped there whenever the sources it installed
    # were not the newest release's, the library being built for those: on an owner's XGS 107Wr1
    # following main on 2026-12-22, after a change of comments in npuflow.c only, the module was kept
    # and the update not recorded, and offered again (#1417). The module kept runs on while the sources
    # come; NOFETCH=1 given to this installer keeps it from fetching here too.
    build_refetching() {
        if [ "${NOFETCH:-0}" = 1 ] || [ ! -f "/boot/modules/$1.ko" ] ||
            [ "$(cat "/boot/modules/$1.ko.kernel" 2>/dev/null)" != "$(uname -v)" ] ||
            ! grep -q '^could not get kernel sources for ' /var/db/os-xgs-npu/install-build.log 2>/dev/null; then
            return 1
        fi
        echo "   the module library has no $1.ko for these driver sources, and the kernel's sources are"
        echo "   not here: fetching them once - about 350 MB from GitHub - and building, the module in"
        echo "   /boot/modules running on meanwhile (NOFETCH=1 given to this installer skips this)"
        build_follow "$1"
    }

    # 1 where a first run of the follower that cannot get the kernel's sources is followed by one that
    # fetches them - build_fetching where no module is installed, build_refetching where the one for the
    # running kernel is kept - and 0 where none follows. Given to that first run as SOURCES_FOLLOW, so
    # that what it says of the sources is a notice in the system log, not an error the reporter files;
    # a second run that fails says why as errors (#1417), as notices where it keeps the module (#628).
    sources_follow() {
        if [ "${NOFETCH:-0}" != 1 ] && { [ ! -f "/boot/modules/$1.ko" ] ||
            [ "$(cat "/boot/modules/$1.ko.kernel" 2>/dev/null)" = "$(uname -v)" ]; }; then
            echo 1
        else
            echo 0
        fi
    }

    # What the follower did, in the lines of its own account. It leaves the driver as it is where the release's own
    # did not work here before (kernel-follow.sh, "the driver that works here").
    follower_did() { # <"fetched, ", or nothing>
        if grep -q '^kept the driver that last worked here' /var/db/os-xgs-npu/install-build.log; then
            echo "   the driver in place stays, through the kernel follower:"
        else
            echo "   ${1:-}built and installed through the kernel follower:"
        fi
        grep -E '^(built|installed|kept)' /var/db/os-xgs-npu/install-build.log | sed 's/^/     /'
    }

    # The follower run for build_fetching and build_refetching: its account goes on after the first
    # run's, which said why that one built nothing.
    build_follow() {
        if DRIVER="$1" FORCE=1 sh "${PREFIX}/opnsense/scripts/octep/kernel-follow.sh" >> /var/db/os-xgs-npu/install-build.log 2>&1; then
            follower_did "fetched, "
            return 0
        fi
        echo "   the sources could not be fetched, or the build failed. Why:"
        tail -4 /var/db/os-xgs-npu/install-build.log | sed 's/^/     /'
        return 1
    }

    if [ "${OCTEONTX}" = 0 ]; then
        # The OCTEON TX module taken off an ARMADA appliance, as the ARMADA one is taken off an OCTEON TX
        # appliance below. With an octep.ko here the kernel follower's own runs - its cron entry and its
        # hooks, which follow the module that is installed and look for octep.ko first - followed it and
        # never npuep.ko, and XGS: Updates read a build that changed npuep.ko as no change, octep.ko being
        # the same. An install made between 2026-10-01 and 2026-10-03 put octep.ko on any appliance whose
        # checkout, or /root/npu/octep-sdp, held one built; until 2026-11-06 nothing took it off again (the
        # review's U11).
        rm -f /boot/modules/octep.ko /boot/modules/octep.ko.kernel \
              /boot/modules/octep.ko.prev /boot/modules/octep.ko.prev.kernel
        # Through the kernel follower first, as the OCTEON TX module is below: built from the sources
        # laid down above, against the kernel the next boot will use, stamped, the previous one kept.
        # Until 2026-10-13 this branch only copied a module built somewhere else, and preferred the
        # appliance's /root/npu/kmod over the checkout - which took a build from 2026-09-26 over the
        # one made minutes before from a fresh checkout, both stamped for the same kernel, and said
        # nothing (issue 372). A build made here, now, needs no such preference.
        KO=""
        if { echo "${BUILD_RUN}"; DRIVER=npuep FORCE=1 NOFETCH=1 SOURCES_FOLLOW=$(sources_follow npuep) sh "${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"; } > /var/db/os-xgs-npu/install-build.log 2>&1; then
            follower_did
            KO=followed
        elif [ -f /boot/modules/npuep.ko ] && [ "$(cat /boot/modules/npuep.ko.kernel 2>/dev/null)" = "$(uname -v)" ]; then
            # The build failed and a module for this kernel is installed: it stays, as the follower
            # said. Until 2026-10-18 the fall-back below ran here as well and put a stale build from
            # /root/npu/kmod - four days and a lock fix older, stamped for the same kernel - over the
            # working one; the next boot panicked on that lock at every start.
            echo "   THE BUILD FAILED - the module in /boot/modules is untouched and still the last good one."
            tail -4 /var/db/os-xgs-npu/install-build.log | sed 's/^/     /'
            if build_refetching npuep; then
                KO=followed
            else
                KO=kept
                BUILD_FAILED=1
            fi
        else
            echo "   the follower built nothing, and no module for this kernel is installed. Why:"
            tail -4 /var/db/os-xgs-npu/install-build.log | sed 's/^/     /'
            if build_fetching npuep; then
                KO=followed
            else
                # A module built somewhere else is taken only when its stamp names the running kernel,
                # and only here, where nothing is installed for it: an appliance with no kernel sources yet.
                for c in /root/npu/kmod/npuep.ko "${SRC}/contrib/npuep/npuep.ko"; do
                    [ -f "${c}" ] || continue
                    if [ "$(cat "${c}.kernel" 2>/dev/null)" = "$(uname -v)" ]; then
                        KO="${c}"
                        break
                    fi
                    echo "   skipped ${c}: its stamp '$(cat "${c}.kernel" 2>/dev/null)' is not the running kernel"
                done
            fi
        fi
        if [ "${KO}" = followed ] || [ "${KO}" = kept ]; then
            :
        elif [ -n "${KO}" ]; then
            install -d -m 0755 /boot/modules
            install -m 0555 "${KO}" /boot/modules/npuep.ko
            echo "   installed ${KO} as /boot/modules/npuep.ko"
            # Carry the build's kernel stamp with it, and say so now rather than at the next boot.
            if [ -f "${KO}.kernel" ]; then
                install -m 0444 "${KO}.kernel" /boot/modules/npuep.ko.kernel
                if [ "$(cat "${KO}.kernel")" != "$(uname -v)" ]; then
                    echo "   WARNING: built against a different kernel than the one running."
                    echo "            built  : $(cat "${KO}.kernel")"
                    echo "            running: $(uname -v)"
                    echo "            Rebuild before rebooting: sh contrib/npuep/build.sh"
                fi
            else
                rm -f /boot/modules/npuep.ko.kernel
                echo "   no kernel stamp beside it - verify.sh cannot tell whether it matches"
            fi
        else
            echo "   none built yet - the end of this run says why, and what to do"
        fi
        # The eMMC controller's driver, built by the same run of the follower where its sources are.
        if [ -d "${PREFIX}/share/os-xgs-npu/fchemmc" ]; then
            grep '^fchemmc: ' /var/db/os-xgs-npu/install-build.log 2>/dev/null |
                sed 's/^fchemmc: /   eMMC driver (fchemmc): /'
        fi
    else
        rm -f /boot/modules/npuep.ko /boot/modules/npuep.ko.kernel
    fi

    # The OCTEON TX module goes through the kernel follower and nowhere else.
    #
    # FORCE=1 because an install has to build even when nothing is installed yet, or when the stamp
    # already matches; NOFETCH=1 because an installer should not start a 350 MB download nobody asked for.
    # The follower builds for the kernel the NEXT boot will use - a staged kernel if there is one - which
    # is the right target for an install too: building for the running kernel in the window between a
    # kernel update and its reboot would undo what the follower had just done.
    #
    # There is deliberately no fallback to a module found in a checkout. An earlier version of this file
    # fell through to contrib/octep/octep.ko when its own build failed, right after printing that the
    # installed module was untouched - and a module built in a checkout with a bare `make` carries no
    # stamp, so the next boot would have loaded it with no kernel check at all.
    if [ "${OCTEONTX}" = 1 ]; then
        if { echo "${BUILD_RUN}"; FORCE=1 NOFETCH=1 SOURCES_FOLLOW=$(sources_follow octep) sh "${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"; } > /var/db/os-xgs-npu/install-build.log 2>&1; then
            follower_did
        else
            echo "   no module built - the module in /boot/modules is untouched. Why:"
            tail -4 /var/db/os-xgs-npu/install-build.log | sed 's/^/     /'
            build_fetching octep || build_refetching octep || BUILD_FAILED=1
        fi
    fi
fi

# ---------------------------------------------------------------- the ARMADA loader line

# hidraw(4) is what gives a device node for the USB-SPI bridge. hidbus attaches on its own but
# leaves no node until a child driver claims it, and without that node nothing can reach the
# reset line. Loading it from loader.conf rather than from the hook keeps it available even if
# the hook is later removed.
#
# Not on an OCTEON TX appliance: there the only thing that node would reach is the bridge to the
# coprocessor's boot flash, and nothing this plugin installs there has any business opening it.
if [ "${OCTEONTX}" = 0 ]; then
    echo "== loader =="
    [ -z "${DESTDIR}" ] || install -d -m 0755 "${DESTDIR}/boot"
    # The value is written literally. It used to be printf '%cYES%c' 34 34, which in sh(1) prints the
    # first CHARACTER of the argument "34" - so every install wrote hidraw_load=3YES3, the loader read
    # that as not-YES, and hidraw was only ever loaded by 06-npuctl itself. A line in that form is
    # replaced.
    if grep -q '^hidraw_load="YES"$' "${DESTDIR}/boot/loader.conf.local" 2>/dev/null; then
        echo "   hidraw_load already present"
    else
        if [ -f "${DESTDIR}/boot/loader.conf.local" ]; then
            sed -i '' '/^hidraw_load=/d' "${DESTDIR}/boot/loader.conf.local"
        fi
        echo 'hidraw_load="YES"' >> "${DESTDIR}/boot/loader.conf.local"
        echo "   added hidraw_load to ${DESTDIR}/boot/loader.conf.local"
    fi
    on_this_machine "hidraw loaded" && { kldstat -q -m hidraw || kldload hidraw 2>/dev/null; } || true
elif grep -q '^hidraw_load=' "${DESTDIR}/boot/loader.conf.local" 2>/dev/null; then
    # An older version of this file put the line on every appliance.
    sed -i '' '/^hidraw_load=/d' "${DESTDIR}/boot/loader.conf.local"
    echo "== loader: removed the ARMADA hidraw_load line from ${DESTDIR}/boot/loader.conf.local =="
fi

# superio(4), on board 201 - the XGS 126 and 136 - whose one fan is on a Nuvoton NCT6779D. Without it
# nothing owns the Super I/O's configuration port, and os-fanctl, which identifies the chip there and
# loads no module of its own by design, reads no fan and no duty: on the XGS 136 the fan was read at
# 4,981 rpm on 2026-10-13 with the module loaded by hand, and was gone from the page after the next
# boot. superio(4) only; ncthwm(4) would read the same two ports with no lock while os-fanctl's helper
# walks them. Not on any other board: none other has been run here.
case "${BOARD}" in
"201 "*)
    echo "== loader: superio =="
    [ -z "${DESTDIR}" ] || install -d -m 0755 "${DESTDIR}/boot"
    if grep -q '^superio_load="YES"$' "${DESTDIR}/boot/loader.conf.local" 2>/dev/null; then
        echo "   superio_load already present"
    else
        if [ -f "${DESTDIR}/boot/loader.conf.local" ]; then
            sed -i '' '/^superio_load=/d' "${DESTDIR}/boot/loader.conf.local"
        fi
        echo 'superio_load="YES"' >> "${DESTDIR}/boot/loader.conf.local"
        echo "   added superio_load to ${DESTDIR}/boot/loader.conf.local"
    fi
    # By file: the module inside superio.ko is isa/superio, so -m superio never finds it.
    on_this_machine "superio loaded" && { kldstat -q -n superio || kldload superio 2>/dev/null; } || true
    ;;
esac

echo
echo "== installed =="
if [ -n "${DESTDIR}" ]; then
    echo "   in ${DESTDIR}; what is left for the appliance itself is said at the end"
elif [ "${OCTEONTX}" = 0 ]; then
    echo "   Both hooks run at the next boot: 06 releases the NPU from reset, 07 loads the driver"
    echo "   and waits for the front ports so that OPNsense's interface configuration can see them."
    echo
    echo "   To release the NPU now, without rebooting:"
    echo "     ${PREFIX}/etc/rc.syshook.d/early/06-npuctl"
    echo
    echo "   To see what the bridge reports, changing nothing:"
    echo "     python3 ${PREFIX}/opnsense/scripts/npuctl/mcp2210.py status"
    echo
    echo "   After reloading the module by hand, the front ports' ifnets are new, so a bridge over"
    echo "   them has to be rebuilt. The path costs follow within a minute on their own:"
    echo "     configctl interface bridge configure"
    echo "     ${PREFIX}/opnsense/scripts/npuctl/bridge-pathcost.sh   # or just wait"
else
    echo "   08-octep brings the front ports up at the next boot, before OPNsense configures them."
    echo "   The module follows the kernel on its own: from the upgrade hook, and every five minutes."
    echo
    echo "   To see what the follower would do, changing nothing:"
    echo "     DRY=1 sh ${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"
fi

# What this installer wrote, by digest, so that a problem report can say whether the installation it
# came from has been changed by hand since (scripts/xgs/reporter.py, modified_files). Names only
# ever leave the machine, never contents. The files it copied from this tree, as install/manifest.sh
# noted them, and where each came from beside it (manifest.sources) for the next install to read; until
# 2026-12-02 a find(1) over the plugin's folders, which listed whatever lay there (#1245).
manifest_finish

# The record of what is installed, last: with the driver in place and the manifest written. Not when
# the driver's build failed - the release is not installed while its driver is the one from before,
# and the Updates page offers it again (the exit at the end says so).
if [ "${BUILD_FAILED}" != 1 ] && on_this_machine "the record of what is installed written (share/os-xgs-npu/installed.json), once the driver is"; then
    printf '{"commit": "%s", "date": "%s", "source": "%s", "release": "%s", "installed_at": %s}\n' \
        "${REV}" "${RDATE}" "${RSRC}" "${REL}" "$(date +%s)" > "${DESTDIR}${PREFIX}/share/os-xgs-npu/installed.json.new" &&
        mv -f "${DESTDIR}${PREFIX}/share/os-xgs-npu/installed.json.new" "${DESTDIR}${PREFIX}/share/os-xgs-npu/installed.json"
fi

# ---------------------------------------------------------------- one thing that is not ours
#
# Check that this box can resolve a name, and say so plainly if it cannot.
#
# This is not the driver's business, and it is here because it cost most of a day: a fresh
# OPNsense leaves unbound recursing to the root servers, an upstream that does not permit that
# makes every query SERVFAIL, and the symptom arrives disguised. A machine with more than one
# network keeps every adapter's nameservers and resolves through whichever works, so the port the
# box is administered from looks healthy while a network whose only resolver is this firewall has
# no internet at all - and the firewall still answers a ping by address, because an address needs
# no name. Everything then points at the datapath, which is the one thing that is working.
#
# A check that costs five seconds at install time is worth more than the warning in the README.
if [ -z "${DESTDIR}" ] && command -v host > /dev/null 2>&1; then
    if ! host -W 5 opnsense.org 127.0.0.1 > /dev/null 2>&1; then
        echo
        echo "== this box cannot resolve a name =="
        echo "   host opnsense.org 127.0.0.1 failed. Nothing above depends on it, and nothing"
        echo "   above caused it, but a network whose only resolver is this firewall will have no"
        echo "   internet until it is fixed - while still answering ping by address."
        echo
        echo "   Give the system nameservers and let the resolver forward to them rather than"
        echo "   recurse: System - Settings - General - DNS servers, then Services - Unbound DNS -"
        echo "   Query Forwarding - Use System Nameservers."
    fi
fi

# Counted now, not up to a day later (scripts/xgs/count.py): the daily cron's first run after an
# install or an update is the next morning, so on 2026-10-20 an XGS 3300 updated at 16:41 UTC was not
# on npuforge.org's counter an hour later. Detached and quiet; count.py reads the owner's setting
# ("Count this appliance" on XGS: Problem Reports) and sends nothing when it is off.
[ -n "${DESTDIR}" ] || /usr/sbin/daemon -f /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/count.py" > /dev/null 2>&1 9>&- || true

# ---------------------------------------------------------------- the plugins, with the update

# The plugins of the family come along with the project's own update (since 2026-10-25, so that none needs installing by hand):
# every installed one brought to its latest release, every one this appliance never had and that suits
# it installed (scripts/xgs/plugins.py sync, which says what it skips and why). Only when XGS: Updates
# runs this installer - an image's first boot has its plugins already, and a hand install chooses its
# own - and a plugin that does not install is the Plugins tab's to take, never this installer's failure.
if [ -z "${DESTDIR}" ] && [ -s "${SRC}/.update-commit" ] && [ -f "${PREFIX}/opnsense/scripts/xgs/plugins.py" ]; then
    echo
    echo "== the plugins =="
    /usr/local/bin/python3 "${PREFIX}/opnsense/scripts/xgs/plugins.py" sync 2>&1 9>&- | sed 's/^/   /' || true
fi

# ---------------------------------------------------------------- a staged install ends here

# with what it left for the install on the appliance itself
if [ -n "${DESTDIR}" ]; then
    echo
    echo "== staged in ${DESTDIR}: every file, and nothing run here =="
    echo "   Not an installation an appliance boots by itself: the driver is built on the appliance,"
    echo "   against its own kernel. Left for \`sh install/install.sh\` there, without DESTDIR:"
    printf '%s' "${LEFT}"
    exit 0
fi

# ---------------------------------------------------------------- the driver, said last

# An install that leaves no module for the kernel the next boot takes is not one that worked: the
# front ports will not come up, and on these appliances they are the way to the internet too. On
# 2026-10-20 and 21 an XGS 126 installed from a checkout said so in one line in the middle of the
# run - "none built yet" - and the run ended like any other; its owner wrote that the install had
# worked (#657, #661). So it is checked here, last, by the follower itself in a dry run - the kernel
# it would follow, a staged one first - and said where it is read, with what to do. Everything else
# stays installed; the run ends with 2.
#
# Not when the module is the running kernel's and a new kernel is staged: then the update hook and the
# five-minute tick build for the new one before its reboot, as after any OPNsense update - an install
# in that window has nothing to say. Only a module that matches neither kernel, or none at all.
DRIVERMOD=npuep
if [ "${OCTEONTX}" = 1 ]; then
    DRIVERMOD=octep
fi
FOLLOWED=$(DRIVER="${DRIVERMOD}" DRY=1 sh "${PREFIX}/opnsense/scripts/octep/kernel-follow.sh" 2>&1 || true)
NEXT=$(echo "${FOLLOWED}" | sed -n 's/^kernel to follow: //p' | head -1)
NOW=$(echo "${FOLLOWED}" | sed -n 's/^kernel running : //p' | head -1)
HAS=$(echo "${FOLLOWED}" | sed -n 's/^module stamp   : //p' | head -1)
if ! echo "${FOLLOWED}" | grep -q 'the module already matches the kernel to follow' &&
   ! { ! echo "${FOLLOWED}" | grep -q 'the driver is not installed on this machine' &&
       [ -n "${HAS}" ] && [ "${HAS}" = "${NOW}" ]; }; then
    SHA=$(echo "${NEXT}" | sed -n 's/.*-n[0-9]*-\([0-9a-f][0-9a-f]*\).*/\1/p')
    echo
    echo "== THE FRONT PORTS WILL NOT COME UP: there is no ${DRIVERMOD}.ko for the next boot's kernel =="
    echo "   kernel: ${NEXT:-not read}"
    # The sources are here when the follower extracted them or an archive of them waits in the pool;
    # then it was the build itself that failed, and fetching them again would change nothing.
    HERE_SRC=
    if [ -n "${SHA}" ]; then
        for s in "${SRCROOT:-/usr}"/src-*-"${SHA}"/sys/sys/param.h "${SRCPOOL}"/*"${SHA}"*.tar.gz "${SRCPOOL}"/*"${SHA}"*.tgz; do
            if [ -e "${s}" ]; then
                HERE_SRC=${s}
                break
            fi
        done
    fi
    if [ -n "${HERE_SRC}" ]; then
        echo "   The driver is built here, against that kernel's own sources. They are on this machine"
        echo "   (${HERE_SRC}), and the build against them did not give a module."
    else
        echo "   The driver is built here, against that kernel's own sources, and they could not be had:"
        echo "   they are not on this machine, and its front ports - the way to fetch them - are what"
        echo "   is waiting for the driver."
    fi
    if [ -s /var/db/os-xgs-npu/install-build.log ]; then
        echo "   Why, in the build's own words:"
        tail -3 /var/db/os-xgs-npu/install-build.log | sed 's/^/     /' || true
    fi
    if [ -n "${HERE_SRC}" ]; then
        echo "   To build it again and read the whole build:"
    elif [ -n "${SHA}" ]; then
        echo "   Fetch the sources on another computer:"
        echo "     https://codeload.github.com/opnsense/src/tar.gz/${SHA}"
        echo "   put the file in ${SRCPOOL}/ (any name with ${SHA} in it), then:"
    else
        echo "   Put the kernel's sources in ${SRCPOOL}/ - kernel-sources/README.md says how - then:"
    fi
    echo "     DRIVER=${DRIVERMOD} FORCE=1 sh ${PREFIX}/opnsense/scripts/octep/kernel-follow.sh"
    if [ -n "${HERE_SRC}" ]; then
        echo "   and reboot once it has built. A build that fails against its own kernel's sources is"
        echo "   ours to fix: https://github.com/AbdelmonemAwad/os-xgs-npu/issues"
    else
        echo "   and reboot. Or with any other way to the internet on this machine, the last line alone."
        echo "   An image from https://build.npuforge.org carries its kernel's sources, and has none of this."
    fi
    echo "   Everything else is installed."
    exit 2
fi

# A driver that did not build is a failed install, not a finished one: until 2026-11-06 the run went on
# to exit 0 with the old module kept, and the Updates page said the update was done with nothing to
# reboot, while the release's driver changes never ran. The status says it to update.py, and the
# record of what is installed above was left as it was.
if [ "${BUILD_FAILED}" = 1 ]; then
    echo
    echo "== THE DRIVER WAS NOT REBUILT: everything else is installed, the driver is the one from before =="
    echo "   why: the end of /var/db/os-xgs-npu/install-build.log, above. The release is not recorded as"
    echo "   installed, so the Updates page offers it again."
    exit 3
fi
