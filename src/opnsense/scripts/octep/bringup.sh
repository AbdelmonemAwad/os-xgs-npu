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
# Bring the OCTEON TX coprocessor's datapath up, from nothing to twelve front-port interfaces.
#
# This is the whole sequence, in the only order that works, with every step's reason beside it.
# It is written to be run twice: from 08-octep at boot, and by hand afterwards when something is
# being changed. Every step that is already done is detected and skipped rather than repeated,
# because two of them are destructive if repeated.
#
# THE TWO THINGS YOU CANNOT REDO.
#
#   The SDP handshake arms once per COPROCESSOR boot. Re-arming it against a target that has
#   already completed does not restart anything; it leaves the scratch register saying something
#   the target is no longer listening for. So this reads sdp.hs_state first and only arms from
#   "idle".
#
#   The output rings are latched by the target when its port opens, and it does not look again.
#   They therefore have to be programmed BEFORE the handshake, and a dp.stop/dp.start afterwards
#   silently invalidates addresses the target is still writing into. This programs them first and
#   never restarts them.
#
# WHY IT TAKES TWO MINUTES. The coprocessor's own fast path has to finish starting before the RPC
# facility exists, and it publishes its barmap late - nothing re-reads that on its own, which is
# what rescan is for. The wait is the coprocessor's, not this script's, and shortening it does not
# make the far side faster; it makes the next call fail.
#
# WHAT IT DOES NOT DO. The two SFP cages' lasers are held off at the CPLD, which is on the
# coprocessor's SPI and out of reach from here - see docs/families/octeon-tx-peripherals.md. Those
# bits survive a reboot, so a cage that has been enabled once stays enabled; a cage that never has
# been needs one command on the coprocessor. The eight copper panel ports need nothing outside
# this script.

set -u

S=dev.octep.0
: ${MODULE:=/boot/modules/octep.ko}
: ${FASTPATH_WAIT:=140}
: ${RSIZE:=1024}
# How long to let the coprocessor get to its own handshake before the first offer, and how many
# offers to make. A healthy coprocessor answers about 24 s into the boot and the loop ends there, so
# the count only matters when it is late. Sixty at six seconds apart is six minutes: a coprocessor
# whose memory fails its training resets itself and tries again, and has been seen to need minutes
# (#559). Waiting costs a late boot; giving up costs a boot without its front ports.
: ${COPROC_WARMUP:=20}
: ${HS_ATTEMPTS:=60}
: ${NWA_WAIT:=120}
: ${LOGTAG:=octep}
: ${LOGFILE:=/var/log/octep-bringup.log}

# At boot this runs from an early syshook, BEFORE syslogd: logger then writes to a socket nobody is
# reading and the line is discarded without an error, which is how every boot's bring-up output
# went missing for weeks (issue #243). So every line also goes to a file of its own, timestamped,
# and the file is written FIRST and unconditionally. The first version of this put the append in
# the branch logger was in, behind the tty test - and at boot stdout IS a tty, /dev/console,
# inherited from init through /etc/rc and rc.syshook with no redirection anywhere, so the one case
# the file was written for was the one case that never wrote it. The tty test now decides only
# where the second copy goes: the console when there is one, syslog when there is not.
log() {
	echo "$(/bin/date '+%Y-%m-%dT%H:%M:%S') $1" >> "${LOGFILE}" 2>/dev/null
	if [ -t 1 ]; then
		echo "$1"
	else
		/usr/bin/logger -t "${LOGTAG}" -p daemon.notice "$1"
	fi
}

# The two loader commands, as variables.
#
# Not for flexibility - there is one right path for each - but so the module decision below can be
# tested. Proving the refusal branch used to mean unloading the driver, which on this appliance takes
# the twelve interfaces, the WAN lease and the default route with it and needs a host reboot to put
# back. With these, a test overrides kldstat to report the module absent and runs the real script.
: ${KLDSTAT:=/sbin/kldstat}
: ${KLDLOAD:=/sbin/kldload}

sc() { /sbin/sysctl "$@" > /dev/null 2>&1; }
scn() { /sbin/sysctl -n "$1" 2>/dev/null; }
fail() { log "$1"; exit 1; }

# ------------------------------------------- a coprocessor taken as gone under this bring-up

# ITS READINESS REGISTER CAN LOSE ITS MAGIC WITHOUT A RESET. The driver takes the coprocessor as gone
# when BAR0's readiness register has no magic at a read of BAR2 (#768): measured on 2026-11-04, a
# coprocessor being reset clears it, and a read of BAR2 then never comes back. On 2026-12-18, on the
# second XGS 3300, the register had no magic five seconds after a handshake made one second after the
# coprocessor's boot had said that it waited for the host, and the driver took it as gone. Its console
# showed that boot going on, nothing reset - its fast path started then, and was ready 34 s after the
# handshake - and the register had the magic again by 150 s after. At the next boot the register had
# no magic for the whole minute this script then waited, and its console showed that boot going on
# again. The host had come to the handshake sooner than before, once its boot no longer wrote the
# kernel's messages to its serial console at 38,400 baud. In the boots before (2026-12-07 to 12-11)
# the first read of BAR2 after the handshake came six or seven seconds after it and found the magic,
# and the front ports were ready 80 to 96 s into the bring-up. In those of 2026-12-18 the wait for the
# fast path went on to its end, 140 s for a facility a gone coprocessor never gives, and the boot came
# up without its front ports until recover.sh took the coprocessor up again after it: its console
# asked to restart it, since it had not restarted on its own.
#
# So the wait for the fast path below asks nothing of BAR2 while the register has no magic (the
# driver's rescan reads BAR0 first, and leaves BAR2 alone without it), and a register that stays
# without it for UNREADY_LIMIT seconds is taken as gone: it had the magic again within six seconds of
# the handshake in every boot before, and a coprocessor that is being reset has its new boot's magic
# about 40 s after its reset began, when only a new handshake gives it its fast path. At boot
# (BOOTING=1, from 08-octep) a coprocessor taken as gone is taken up again here, as recover.sh does
# it, once: its console is read for a new boot of its own; without one in RETAKE_LOOK seconds its
# console is asked to restart it, since only a new boot of the coprocessor takes a handshake again;
# once its new boot waits for the host, the driver is unloaded and loaded again and this script starts
# over. Outside a boot it is left to recover.sh, which fastpath.py starts, as before - the console then
# has its logger, and a recovery holds the locks this does not take - and this ends at once instead of
# waiting the rest out.
#
# 2026-12-20 (#1366): THE READ OF BAR2 THAT TOOK IT AS GONE WAS THIS SCRIPT'S OWN. The register had not
# lost its magic: it did not have it yet. The coprocessor's fast path writes it about 26 s after the
# driver loads, and the handshake is made at about the same moment (both measured on the second XGS
# 3300 on 2026-12-20), so a boot came out either way. Right after the handshake this script read
# rpc.state, from BAR2, before anything had looked for the magic, and at the boots where the magic
# came a second or more later the driver took the coprocessor as gone for that read: five seconds
# after the handshake at every boot of an owner's XGS 3100 on 2026-12-19, and at most of the second
# XGS 3300's since 2026-12-18. The restart from its console that followed cost two minutes, and on
# vendor version 21 the front ports (#1370). So rpc.state is read there only once a rescan has found
# the magic: ready is 0 from the driver's load until one has. A rescan made without the magic comes
# back only with it, as the driver answers EAGAIN and the kernel asks it again until it answers
# otherwise - 26 s for one made as the driver loaded - or at once, once the driver has let go of the
# coprocessor: so the wait for the fast path below waits for the magic in its first rescan.
: ${RETAKE_LOOK:=10}
: ${RETAKE_WAIT:=150}
: ${RETAKE_ASKS:=9}
: ${UNREADY_LIMIT:=20}
WAITING='Waiting for USFP application to connect'
# VENDOR VERSION 21'S COPROCESSOR SOFTWARE HAS NO SUCH LINE (#1366). At that point of its boot its
# request handler says which build it is and that it is up: "Detected platform <name>, Assembly
# <part>, version <a git hash>", then UP21, 29.3 and 30.0 s into its kernel's boot - in each of the
# three whole boots an XGS 3300's console log holds (#819, 2026-12-18 and 12-19), about 40 s after its
# console was asked to restart it in the two that were asked for. Vendor versions 22 and 23 say
# WAITING at 29.3 to 29.6 s; they print UP21 too, but only once their own fast path has connected (65
# to 93 s into the lab's boots), and never the first line. Its version is the one the platform block
# names, and a block that names a build is what the driver takes for vendor version 21 - but the
# driver reads the block only once the RPC facility answers, which it has not when this runs, so the
# boot is read for it. The two lines in that order are that boot waiting for the host when the same
# read has seen, before them, a kernel line of a boot's first 28 s: the boot that took the handshake
# is past that - its readiness magic is written at 28.5 s - and prints the two lines about a second
# after it, so a read begun then does not take them for a new boot's.
UP21='USFP Request handler initialized successfully.'
XGS=/usr/local/opnsense/scripts/xgs

gone() { [ "$(scn ${S}.gone)" = "1" ]; }

# The coprocessor's console read for $1 seconds at most: until its boot says it waits for the host
# ($2 waiting), or until that or a new boot of its own is seen ($2 boot: the boot firmware's U-Boot,
# Linux beginning, or a kernel line under 30 s into a boot - the boot that took the handshake is past
# that, since it waits for the host from 29.6 s). 0 when it said it waits, 4 when a new
# boot was seen, 1 when neither, or the console could not be read. Read as console_log.py and
# npu-run.sh read it - 115200, raw, under the console's lock - and what was read is kept in the
# console's log as npu-run.sh's reads are (console_log.py keep): its logger does not run yet at this
# point of a boot. It says it waits with WAITING, or on vendor version 21 with the two lines above.
console_read() {
	dev=$(/bin/sh ${XGS}/console-dev.sh 2>/dev/null) || return 1
	[ -c "${dev}" ] || return 1
	got=$(/usr/bin/mktemp "${TMPDIR:-/tmp}/octep-console.XXXXXX") || return 1
	/bin/stty -f "${dev}.init" speed 115200 raw -echo > /dev/null 2>&1
	/usr/bin/lockf -k -t 5 /var/run/xgs-npu-console.lock /usr/local/bin/python3 -I -c '
import os, re, select, sys, termios, time, tty
dev, secs, out, want, mode = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4].encode(), sys.argv[6]
boot = re.compile(rb"U-Boot |Booting Linux|^\[ *[12]?[0-9]\.[0-9]+\] ", re.M)
up21 = sys.argv[5].encode()
early = re.compile(rb"^\[ *(?:1?[0-9]|2[0-7])\.[0-9]+\] ", re.M)
named = re.compile(rb"Detected platform [^\n]*, version [0-9a-f]+")
def waits(b):
    if want in b:
        return True
    e = early.search(b)
    m = e and named.search(b, e.end())
    return bool(m) and b.find(up21, m.end()) >= 0
fd = os.open(dev, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
tty.setraw(fd, termios.TCSANOW)
attrs = termios.tcgetattr(fd)
attrs[4] = attrs[5] = termios.B115200
termios.tcsetattr(fd, termios.TCSANOW, attrs)
buf, end = b"", time.time() + secs
while time.time() < end and not waits(buf) and not (mode == "boot" and boot.search(buf)):
    if select.select([fd], [], [], 1.0)[0]:
        try:
            buf += os.read(fd, 4096)
        except BlockingIOError:
            pass
with open(out, "wb") as f:
    f.write(buf)
sys.exit(0 if waits(buf) else 4 if boot.search(buf) else 1)
' "${dev}" "$1" "${got}" "${WAITING}" "${UP21}" "$2" > /dev/null 2>&1
	rc=$?
	# lockf's 75 (the console held past 5 s) or anything else: not read, as 1 says, and said so
	case ${rc} in
	0|4)	;;
	75)	log "its console was held by another reader for 5s and not read"; rc=1 ;;
	*)	rc=1 ;;
	esac
	/usr/local/bin/python3 ${XGS}/console_log.py keep "${got}" "${0##*/}" > /dev/null 2>&1
	rm -f "${got}"
	return ${rc}
}

since() { echo $(( $(/bin/date +%s) - T )); }

retake() {
	if [ "${BOOTING:-0}" != "1" ] || [ "${OCTEP_RETAKEN:-0}" = "1" ]; then
		[ "${OCTEP_RETAKEN:-0}" = "1" ] &&
			fail "the coprocessor was taken as gone again, $1, under the bring-up that had taken it up once; left to recover.sh"
		fail "the coprocessor was taken as gone, $1 (#768); recover.sh takes it up again"
	fi
	log "the coprocessor was taken as gone, $1 (#768); it is taken up again here, as recover.sh does"
	T=$(/bin/date +%s)
	console_read "${RETAKE_LOOK}" boot
	case $? in
	0)	;;
	4)	log "its console shows a new boot of its own after $(since)s; waiting for it to wait for the host"
		console_read "${RETAKE_WAIT}" waiting ||
			fail "its new boot was not seen waiting for the host in ${RETAKE_WAIT}s; left to recover.sh" ;;
	*)	log "its console showed no new boot in ${RETAKE_LOOK}s: the boot that took the handshake goes on, and only a new one takes a handshake again; its console is asked to restart it"
		# As recover.sh asks it: busybox's reboot, forced, and the kernel's own as a last resort. Asked
		# again every 10 s while its console shows no Linux prompt (npu-run.sh's 69) or is held (75):
		# on 2026-12-18 it was asked 30 s after the handshake, while the boot that had taken it still
		# wrote its fast path's start on its console, and nothing was sent.
		n=0
		while :; do
			n=$((n + 1))
			err=$(/usr/bin/mktemp "${TMPDIR:-/tmp}/octep-ask.XXXXXX") || break
			NPU_RUN_RECOVER=1 /bin/sh ${XGS}/npu-run.sh 5 'busybox reboot -f || reboot -f || echo b > /proc/sysrq-trigger' > /dev/null 2> "${err}"
			rc=$?
			said=$(tail -3 "${err}" | tr '\n' ' ')
			rm -f "${err}"
			{ [ "${rc}" -eq 69 ] || [ "${rc}" -eq 75 ]; } && [ "${n}" -lt "${RETAKE_ASKS}" ] || break
			sleep 10
		done
		log "its console, asked ${n} time(s): ${said:-nothing said}"
		console_read "${RETAKE_WAIT}" waiting ||
			fail "its new boot was not seen waiting for the host in ${RETAKE_WAIT}s; left to recover.sh" ;;
	esac
	log "its new boot waits for the host after $(since)s"
	ko=octep.ko
	${KLDSTAT} -q -n octep.ko.prev && ko=octep.ko.prev
	/sbin/kldunload "${ko}" 2> /dev/null ||
		fail "the driver did not unload; left to recover.sh, after the boot"
	log "${ko} unloaded; the bring-up starts over"
	OCTEP_RETAKEN=1
	export OCTEP_RETAKEN
	exec /bin/sh "$0"
}

# ---------------------------------------------------------------------- the module

# REFUSE A MODULE BUILT AGAINST A DIFFERENT KERNEL, and do not merely warn about it.
#
# A FreeBSD module declares its kernel dependency as a RANGE, from the __FreeBSD_version it was
# compiled against upward, so the loader accepts one built against a different 15.x kernel instead
# of refusing it. The loud failure one might expect from an OPNsense update does not arrive. What
# arrives is a module that loads and reads every structure whose layout changed at the wrong
# offset, inside the kernel, on a machine carrying traffic.
#
# contrib/octep/build.sh writes the kernel it was built against beside the module for exactly this,
# and for a while nothing read it except the installer. Set FORCE=1 to load it anyway, which is a
# thing to do deliberately and never from a boot hook.
#
# WHAT THE REFUSAL COSTS, because it is more than the front ports and that was learned the
# expensive way. OPNsense configures its interfaces from the devices that exist at that point in
# the boot, and drops the assignments whose devices do not - out of /conf/config.xml, for good. One
# boot with this module refused removed wan, opt1, opt2 and opt3 from the configuration on this
# appliance, the WAN's DHCP assignment with them, and getting the module right afterwards did not
# put them back; they came from a backup.
#
# So the refusal is not meant to be reached. install/kernel-follow.sh rebuilds the module in the
# window between a kernel being installed and the host rebooting onto it, driven automatically from
# rc.syshook.d/upgrade/20-octep and from cron. This check is what catches the case where that did not
# happen.
#
# The check is deliberately OUTSIDE the "is it already loaded" test, and says different things in
# the two cases. A stale module on disk with nothing loaded is a refusal; a stale module on disk
# with a working one already running is a warning, because taking a running firewall's interfaces
# away over a file on disk would be the worse mistake.
if [ -f "${MODULE}" ]; then
	BUILT=$(cat "${MODULE}.kernel" 2>/dev/null || true)
	NOW=$(/usr/bin/uname -v)
	if [ -z "${BUILT}" ]; then
		log "no kernel stamp beside ${MODULE} - nothing can tell whether it matches this kernel"
	elif [ "${BUILT}" != "${NOW}" ]; then
		log "${MODULE} was built against a different kernel"
		log "  built  : ${BUILT}"
		log "  running: ${NOW}"
		if ${KLDSTAT} -q -m pci/octep; then
			log "a working octep is already loaded, so carrying on - but rebuild it with install/kernel-follow.sh before the next boot"
		elif [ "$(cat ${MODULE}.prev.kernel 2>/dev/null)" = "${NOW}" ] && [ -f "${MODULE}.prev" ]; then
			#
			# The module that was replaced, and it matches this kernel.
			#
			# install/kernel-follow.sh stamps a new module for the kernel ON DISK, which is the
			# right thing to do before a reboot and the wrong thing if that reboot does not
			# happen - a rollback, a boot menu choice, an update that did not take. It keeps the
			# module it replaced beside the new one for exactly this case, so the ports do not
			# go away for the opposite reason to the one they were being saved from.
			#
			# This is not FORCE. The previous module's stamp is an exact match for the running
			# kernel; nothing is being loaded on a guess.
			log "but ${MODULE}.prev matches this kernel exactly - loading that instead"
			MODULE=${MODULE}.prev
		elif [ "${FORCE:-0}" = "1" ]; then
			log "FORCE=1, loading it anyway"
		else
			# A refusal here leaves no front ports and no WAN. boot-fallback.sh sends the next
			# boot to kernel.old, which the module is built for, and reboots once (issue 881).
			[ "${CHECK:-0}" = "1" ] || /bin/sh "${0%/*}/boot-fallback.sh" || true
			fail "refusing to load it; run install/kernel-follow.sh while a kernel this module matches is still running, or set FORCE=1 if you know the layouts did not change"
		fi
	fi
fi

#
# CHECK=1 stops here, having said which module it would load and nothing else.
#
# The decision above is the one that costs the most when it is wrong - it is what stands between a
# silently mismatched module and a firewall reading its own structures at the wrong offsets - and
# for a long time the only way to exercise it was to unload the driver, which on this appliance
# takes the twelve interfaces, the WAN lease and the default route with it and needs a host reboot
# to undo. So the decision is reachable on its own, with the real script and the real files.
#
if [ "${CHECK:-0}" = "1" ]; then
	log "CHECK=1: would load ${MODULE}"
	exit 0
fi

# The front ports there before this run: none, and this run is what makes them (see the end).
HAD=$(/sbin/ifconfig -l 2>/dev/null | tr ' ' '
' | grep -c '^oxp')
if ! ${KLDSTAT} -q -m pci/octep; then
	[ -f "${MODULE}" ] || fail "no ${MODULE} - build and install it with install/install.sh from os-xgs-npu"
	# The driver's settings as the configuration has them, for this load: a configuration restored
	# since the last boot is in /boot/loader.conf only from the boot after (issue 669).
	SET=$(/bin/sh /usr/local/opnsense/scripts/xgs/tunables-kenv.sh hw.octep. 2>/dev/null | /usr/bin/tr '\n' ' ')
	if [ -n "${SET}" ]; then
		log "taken from the configuration for this load, not yet in the loader's: ${SET% }"
	fi
	# A driver that is new here is on trial until a front port has worked with it for some minutes, and the
	# one before it that did is kept: at boot this start is written down first, and where the last ones of
	# this driver did not get through, or the kernel does not take it now, the kept one is there instead
	# (driver-kept.sh). Not for the .prev of another kernel, chosen above, not for a load under the running
	# host, which recover.sh sees to, and not a second time where this boot begins over (retake).
	: ${KEPT:=${0%/*}/driver-kept.sh}
	kept() {
		[ "${BOOTING:-0}" = "1" ] && [ -f "${KEPT}" ] && [ "${MODULE%.prev}" = "${MODULE}" ] || return 1
		[ "$1" = start ] && [ "${OCTEP_RETAKEN:-0}" = "1" ] && return 0
		SAID=$(/bin/sh "${KEPT}" "$1" "${MODULE}")
		rc=$?
		[ -z "${SAID}" ] || log "${SAID#octep-driver: }"
		return ${rc}
	}
	kept start
	${KLDLOAD} "${MODULE}" 2>/dev/null || { kept refused && ${KLDLOAD} "${MODULE}" 2>/dev/null; } ||
		fail "kldload ${MODULE} failed"
	log "loaded ${MODULE}"
fi
[ -n "$(scn ${S}.sdp.hs_state)" ] || fail "no ${S} - the driver loaded but did not attach"

# ------------------------------------------------------ the rings, then the handshake

case "$(scn ${S}.sdp.hs_state)" in
idle*)
	# Eight output rings: ring 0 for this driver's own traffic and 1..7 as siblings, which is
	# the split the vendor's own fast path hashes across. The grant derives from the ring size
	# and the coprocessor's output watermark; dp.oq_grant=0 means "work it out". The driver
	# refuses a ring larger than the buffers it allocated: the write below then fails, which
	# this line does not look at, and the rings start at the size the driver already had.
	#
	# This happens once, here, and nowhere else in the script. Everything below may run again;
	# this may not.
	sc ${S}.dp.oq_rsize=${RSIZE} ${S}.dp.oq_grant=0
	# The inspector's virtual function, an experiment (discovery 4): one function on ring 0, as
	# the vendor's host gives its inspector eight, so the PF's rings start at 1 and its pkind is
	# 40 + 1. Only while the marker is there; the handshake below publishes it.
	#
	# The marker as the configuration has it first. It is written by XGS: Settings' Apply
	# (scripts/xgs/apply.php) and lives in /var/db, outside config.xml, so a configuration put back
	# without that setting - a factory reset, or one restored from a backup - left it behind: until
	# 2026-11-06 the inspector's function and ring 0 were taken at every boot after, with the setting
	# off on the page. And one restored with it on waited for an Apply nobody knew was due. A
	# configuration that cannot be read leaves the marker as it is.
	case "$(/usr/local/bin/php -r 'require_once("config.inc"); $g = $config["OPNsense"]["XGS"]["general"] ?? []; echo (($g["inspect_then_hardware"] ?? "1") === "1") ? "1" : "0";' 2>/dev/null)" in
	1)	if [ ! -e /var/db/os-xgs-npu/inspector-vf ]; then
			mkdir -p /var/db/os-xgs-npu && true > /var/db/os-xgs-npu/inspector-vf &&
			    log "the configuration has inspect, then hardware: its marker made"
		fi ;;
	0)	if [ -e /var/db/os-xgs-npu/inspector-vf ]; then
			rm -f /var/db/os-xgs-npu/inspector-vf &&
			    log "the configuration does not have inspect, then hardware: the marker an earlier one left removed"
		fi ;;
	esac
	R0=0
	if [ -e /var/db/os-xgs-npu/inspector-vf ]; then
		R0=1
		sc ${S}.sdp.hs_nvfs=1 ${S}.sdp.hs_rpvf=1 ${S}.sdp.hs_vf_srn=0 ${S}.sdp.hs_pf_srn=1 \
		    ${S}.dp.pkind=41
		log "the inspector's virtual function on ring 0, this driver's rings from 1"
	fi
	sc ${S}.dp.ring=${R0} ${S}.dp.sib_base=$((R0 + 1)) ${S}.dp.siblings=7 ${S}.dp.port_tag=1
	sc ${S}.dp.start=1 || fail "dp.start failed"
	log "output rings armed"
	;;
esac

# THE HANDSHAKE HAS A WINDOW, AND AT BOOT THE HOOK ARRIVES BEFORE IT OPENS.
#
# The target polls the scratch register for about eleven seconds and then gives up, and it does not
# begin until its own boot has got that far - roughly half a minute after the host resets it. An
# early rc hook runs about ten seconds into the host's boot, which is too soon: the first attempt
# finds nobody listening, every time.
#
# So this warms up and then keeps offering. Re-arming is safe in exactly one state and this checks
# for it rather than assuming it: when the attempt times out, the driver puts the register BACK TO
# ZERO itself, so the next write is a first offer and not a second one. If the register is not zero
# the target is part-way through the exchange and writing over it is how a working link gets
# wedged - so that case stops and says so instead.
i=0
while [ ${i} -lt "${HS_ATTEMPTS}" ]; do
	HS=$(scn ${S}.sdp.hs_state)
	case "${HS}" in
	completed*)
		break
		;;
	idle*)
		;;
	"timed out"*)
		case "${HS}" in
		*"scratch 0x0000000000000000"*) ;;
		*) fail "the handshake timed out with 0x${HS#*scratch 0x} still in the register - the target is part-way through the exchange and writing over it would wedge it" ;;
		esac
		;;
	"not handshaken by this instance"*)
		# The register holds what an earlier load of the driver left in it - almost always that
		# load's handshake, done, and the target reporting its started ports there (octep_sdp.c,
		# octep_sysctl_sdp_hs_state). A handshake is made once per coprocessor boot, and the rings
		# above are armed only from idle, so there is nothing to wait for and nothing to offer. Until
		# 2026-11-06 this fell to "in flight" below, waited out every attempt a second at a time,
		# and said the coprocessor was not answering.
		fail "the handshake register holds ${HS#*register holds }, which this load of the driver did not write: an earlier load handshook with the coprocessor, and that is done once per coprocessor boot - a host reboot restarts the coprocessor, and the bring-up at that boot makes it"
		;;
	*)
		# In flight. Give it the tick it needs rather than interfering.
		sleep 1
		i=$((i + 1))
		continue
		;;
	esac

	if [ ${i} -eq 0 ]; then
		log "waiting ${COPROC_WARMUP}s for the coprocessor to reach its own handshake"
		sleep "${COPROC_WARMUP}"
	fi
	sc ${S}.sdp.handshake=1
	i=$((i + 1))
	sleep 6
done

case "$(scn ${S}.sdp.hs_state)" in
completed*) log "handshake completed" ;;
*) fail "the handshake did not complete after ${i} offers; the coprocessor is not answering" ;;
esac
gone && retake "right after the handshake"

# ---------------------------------------------------------- wait for the fast path

# THE DRIVER'S WORD FOR IT, NOT THE COPROCESSOR'S. The driver gives the coprocessor three seconds to
# acknowledge the facility, says on the console that it did not, and sends no command until it has seen
# one that did: rpc.ready. Until 2026-12-28 this read the acknowledgement itself instead, in rpc.state. One
# that came in the moment between the driver's last look and that read was there for this script and not
# for the driver, which then refused every command of this one: the ports said to be bound and up, and none
# of them passing a frame, no heartbeat, no gate - one of the 85 bring-ups in an XGS 3300's log. The
# facility asked for once more was acknowledged in 8 ms. (And rpc.ready is no read of BAR2.)
facility_up() {
	[ "$(scn ${S}.rpc.ready)" = 1 ]
}
if [ "$(scn ${S}.ready)" != "1" ] || ! facility_up; then
	log "waiting up to ${FASTPATH_WAIT}s for the coprocessor's fast path"
	i=0
	while [ ${i} -lt "${FASTPATH_WAIT}" ]; do
		i=$((i + 1))
		sleep 1
		# The barmap appears late and nothing re-reads it, so rescan before every attempt. Without
		# the magic a rescan comes back once it is there, or at once once the driver has let go.
		sc ${S}.rescan=1
		# Not ready - no magic in the readiness register: BAR2 is not asked for anything (see
		# retake). Long without it, the coprocessor is taken as gone, reset or not.
		if [ "$(scn ${S}.ready)" != "1" ]; then
			u=$((${u:-0} + 1))
			[ "${u}" -eq 1 ] && log "its readiness register has no magic ${i}s into the wait; BAR2 is left alone until it has"
			[ "${u}" -ge "${UNREADY_LIMIT}" ] && retake "its readiness register without its magic for ${u}s"
			continue
		fi
		[ "${u:-0}" -gt 0 ] && log "its readiness register has its magic again after ${u}s" && u=0
		sc ${S}.rpc.desc_count=256 ${S}.rpc.desc_offset=4328 ${S}.rpc.dbell=0 ${S}.rpc.shared=0
		sc ${S}.rpc.configure=1
		if facility_up; then
			log "rpc facility configured after ${i}s"
			break
		fi
		# A gone coprocessor gives no facility: nothing to wait the rest out for (see retake).
		gone && retake "${i}s into the wait for its fast path"
	done
fi
facility_up || fail "the rpc facility never configured; nothing further will work"

# ----------------------------------------------------------------------- the ports

sc ${S}.nwa.discover=1
# The rpc write gate, opened because the port loop below installs a logical interface and a port
# mapping, and both are writes. It is closed again at the end of this script: the gate exists so
# that nobody writes the coprocessor's forwarding state by accident, and a gate left open after
# the one job that needed it is not a gate.
sc ${S}.rpc.allow_write=1
# And shut on every other way out too: until 2026-11-06 a failure below - NetAgent that never
# answered - or this script stopped part-way left it open for good.
trap 'sc ${S}.rpc.allow_write=0' EXIT
trap 'exit 1' INT TERM HUP
sc ${S}.rpc.lif_mtu=1500 ${S}.rpc.lif_fwd=2 ${S}.rpc.lif_mask=255

# NETAGENT ANSWERS LATER THAN THE RPC FACILITY DOES, and the gap is about ten seconds. Going
# straight on gets an empty reply to every request and the whole port loop below then skips every
# port with "no address", which is what this script did on its first real boot: twelve interfaces
# came up and not one of them was bound. So ask the uplink for something harmless until it answers.
#
# 2026-12-20 (#1366): NOT TEN SECONDS ON VENDOR VERSION 21, BUT 32 TO 38, AND AT TWO BOOTS MORE THAN
# 40. This wait took 32, 32, 32, 32, 33 and 38 s at the six boots that two owners' appliances of
# vendor version 21 record (an XGS 3100 and an XGS 3300, 2026-12-18 and 12-19), and at one boot of
# each it ran out at its 40 s (the XGS 3300's on 2026-12-18, the XGS 3100's on 2026-12-20): both went
# on without their front ports. The XGS 3100's NetAgent was only late - its support bundle, made two
# minutes later, holds its whole header, the cookie and the body offset the driver wants. So
# NWA_WAIT is 120 s, no longer 40: the loop ends at the first answer, so a boot whose NetAgent
# answers waits no longer than before, and only one whose NetAgent never answers waits the rest.
i=0
while [ ${i} -lt "${NWA_WAIT}" ]; do
	sc ${S}.nwa.op=4 ${S}.nwa.sub=3 ${S}.nwa.port=2 ${S}.nwa.param=0 ${S}.nwa.param2=0
	sc ${S}.nwa.request=1
	if scn ${S}.nwa.last | grep -q 'status 0x00000000'; then
		log "netagent answering after ${i}s"
		break
	fi
	gone && retake "${i}s into the wait for its NetAgent"
	i=$((i + 1))
	sleep 1
done
scn ${S}.nwa.last | grep -q 'status 0x00000000' ||
	fail "netagent never answered; the ports cannot be bound"

# Raise the coprocessor's own three: the two 10G cages and the switch uplink. Their NetAgent port
# numbers are 0, 1 and 2, which is the only place in this script where a port is not named by tag.
sc ${S}.nwa.op=3 ${S}.nwa.sub=0 ${S}.nwa.param=1 ${S}.nwa.param2=0
for p in 0 1 2; do
	sc ${S}.nwa.port=${p}
	sc ${S}.nwa.request=1
done

# The model's panel, read here, before the ports are bound, rather than where the interfaces are made
# from it below, so that a port the two loops leave without its address can be named as the metal
# names it. Each line is the unit, the tag, the interface, the label and the socket; see the
# interfaces below for whose table it is.
PANEL=$(/usr/local/bin/python3 /usr/local/opnsense/scripts/xgs/models.py --ports 2>> /var/log/octep-bringup.log)

# The name on the metal of the front port a tag is, and the interface made for it below: from the
# panel, or from the XGS 3300's when models.py does not have the model, as the interfaces are then
# made. Nothing for a tag the panel makes no interface for - a cage the model does not have.
front_port() {
	if [ -n "${PANEL}" ]; then
		echo "${PANEL}" | while read -r U T I L K; do
			[ $((T)) -eq "$1" ] && echo "${L} (oxp${U})"
		done
		return 0
	fi
	case $1 in
	1|2)	echo "F$1 (oxp$(($1 - 1)))" ;;
	*)	P=$((($1 >> 8) & 127))
		if [ ${P} -le 8 ]; then echo "Port${P} (oxp$((P + 1)))"; else echo "F$((P - 6)) (oxp$((P + 1)))"; fi ;;
	esac
}

# Why the last address request gave no address, from the driver's record of it, nwa.last. The driver
# makes each request one transaction and does not repeat it - the three tries below are this
# script's - and records how it ended: error 60 for a window that did not answer in time, another
# error when it could not be made, NetAgent's status when NetAgent refused it, and the payload when
# it answered.
nwa_why() {
	R=$(scn ${S}.nwa.last)
	case "${R}" in
	*"did not complete: error 60"*) echo "the last request timed out" ;;
	*"did not complete: error "*) echo "the last request failed, error $(echo "${R}" | sed -n 's/.*did not complete: error \([0-9]*\).*/\1/p')" ;;
	*"status 0x00000000"*"[ 1]"*) echo "the last answer held no usable address (zeros, or words that are not one)" ;;
	*"status 0x00000000"*) echo "the last answer held no address" ;;
	*"status 0x"*) echo "the last answer was status $(echo "${R}" | sed -n 's/.*  status \(0x[0-9a-f]*\) .*/\1/p')" ;;
	*) echo "the driver recorded no answer" ;;
	esac
}

# A port left without its address after three tries. Until 2026-11-06 it was said as "port 3" or
# "cage 1" - its place in a loop, not the name on its socket - and the last line counted its interface
# among those that were up: an interface is made below for every port of the panel whether or not a
# logical interface and a tag stand behind it, so a boot that left a port unbound read like one that
# had bound them all. Now it is said by its name, with the reason, and kept for the last line. A tag
# no interface is made for is said as before, with the reason, and not kept.
NOTBOUND=""
NNB=0

# Whether two payload words are an address: both hexadecimal numbers as the driver prints them, and the
# six bytes they carry - the first word and the low half of the second - not all zero. Read as text
# first, because an arithmetic expansion of a word that is not a number ends the shell, and this is a
# boot's (the review's B6 met that in switch-jumbo.sh).
mac_words() {
	for w in "$1" "$2"; do
		case "${w}" in
		0x[0-9a-fA-F]*) case "${w#0x}" in *[!0-9a-fA-F]*) return 1 ;; esac ;;
		*) return 1 ;;
		esac
	done
	[ $(($1 | ($2 & 65535))) -ne 0 ]
}

not_bound() {
	NAME=$(front_port "$1")
	WHY=$(nwa_why)
	if [ -z "${NAME}" ]; then
		log "$2: no address from NetAgent after three tries, skipping; ${WHY}"
		return 0
	fi
	log "${NAME}: not bound - no address from NetAgent after three tries; ${WHY}"
	NOTBOUND="${NOTBOUND:+${NOTBOUND}, }${NAME}"
	NNB=$((NNB + 1))
}

# The two 10G cages keep the tags this driver chose, and interfaces 10 and 11 - which are also
# their lifports in the board file, so the numbering agrees with the ten below rather than by
# coincidence.
for pair in "10 1" "11 2"; do
	set -- ${pair}
	CIF=$1
	CTAG=$2

	# A cage the model's panel does not have is not bound as one. The XGS 2100 and 2300 have no cages
	# on the coprocessor - their ten are all behind the switch - and tags 1 and 2 there are an expansion
	# module's first two ports, which ports.py names below with the logical interfaces the coprocessor's
	# platform database gives them. Bound here against interfaces 10 and 11 and given no interface by
	# the panel, they were two ports of an eight-port module that never appeared (#1400).
	if [ -z "$(front_port "${CTAG}")" ]; then
		continue
	fi

	# Ask the cage for its own address, exactly as the ten below do.
	#
	# This was missing, and it is the whole of why unicast did not reach a cage. The loop set
	# the interface and the tag and posted LIF_ADD_UPDATE with rpc.lif_mac still at its
	# boot-time zeros, so the coprocessor held a logical interface whose address was
	# 00:00:00:00:00:00 and matched nothing. Broadcast passed, which is why DHCP and ARP
	# worked and made the port look alive; every unicast frame was dropped before anything
	# counted it. Measured 2026-10-03: with the address corrected, unicast works with no
	# promiscuous mode at all, which is what the vendor relies on - its own source contains no
	# promiscuous setting anywhere.
	# THE STATUS IS PART OF THE ANSWER. nwa.last is the driver's one last-reply buffer, so a
	# request the firmware answered with an error leaves in it whatever was there before - and
	# two payload words being present says only that some transaction once put them there. The
	# warm-up loop above checks the status for exactly this reason; this did not.
	# And six bytes of zeros are not an address: a logical interface installed with them is the one
	# described above, matching nothing, and the driver's own read of a port's address refuses them
	# (octep_nwa_port_mac). Until 2026-11-06 an answer of zeros was bound here as if it were an
	# address; now it is asked again, as an answer with no address in it is.
	CW0=""
	CW1=""
	ct=0
	while [ ${ct} -lt 3 ]; do
		CW0=""
		CW1=""
		sc ${S}.nwa.op=4 ${S}.nwa.sub=3 ${S}.nwa.port=${CTAG} ${S}.nwa.param=0 ${S}.nwa.param2=0
		sc ${S}.nwa.request=1
		if scn ${S}.nwa.last | grep -q 'status 0x00000000'; then
			CW0=$(scn ${S}.nwa.last | awk '/^  \[ 0\]/ { print $3; exit }')
			CW1=$(scn ${S}.nwa.last | awk '/^  \[ 1\]/ { print $3; exit }')
			mac_words "${CW0}" "${CW1}" && break
			CW0=""
			CW1=""
		fi
		ct=$((ct + 1))
		sleep 2
	done

	# No address, no logical interface: skip the cage, exactly as the ten below skip a port.
	#
	# Carrying on here was a defect and a worse one than it looks. rpc.lif_mac is a single
	# sysctl that keeps its value, so the second cage would have installed its logical
	# interface with the FIRST cage's address still sitting in it - not a zero address that
	# matches nothing, but a valid address belonging to another port, which resolves that
	# port's frames to this one.
	if [ -z "${CW0}" ] || [ -z "${CW1}" ]; then
		not_bound ${CTAG} "cage ${CTAG}"
		continue
	fi
	CH0=${CW0#0x}
	CH1=${CW1#0x}
	CMAC=$(printf '%s:%s:%s:%s:%s:%s' \
	    "$(echo ${CH0} | cut -c7-8)" "$(echo ${CH0} | cut -c5-6)" \
	    "$(echo ${CH0} | cut -c3-4)" "$(echo ${CH0} | cut -c1-2)" \
	    "$(echo ${CH1} | cut -c7-8)" "$(echo ${CH1} | cut -c5-6)")
	sc ${S}.rpc.lif_mac=${CMAC}

	# The logical interface first, then the tag that resolves to it - the vendor's order, from
	# usfp_netdev_mv.c, which adds the LIF and only then updates the port tables. Posting the
	# tag first leaves a window in which a frame off the wire resolves to an interface that has
	# no usable logical interface behind it yet.
	sc ${S}.rpc.lif_iface=${CIF} ${S}.rpc.lif_tag=${CTAG}
	sc ${S}.rpc.cmd=3; sc ${S}.rpc.post=1
	sc ${S}.rpc.cmd=5; sc ${S}.rpc.post=1

	# And, as for the ten below, nothing here opens the port's unicast filter. The driver
	# follows IFF_PROMISC; see the note in the switch-port loop.
done

# And the ten behind the switch, each by the tag its DSA header carries.
UP=0
for p in 1 2 3 4 5 6 7 8 9 10; do
	TAG=$((32768 + p * 256))
	IFACE=$((p - 1))

	# Raise it. On a copper port the coprocessor does both halves of the vendor's own
	# umsd_port_up - the bridging state and the PHY's power-down bit - so this replaces
	# driving the switch over MDIO for everything except reading it back.
	sc ${S}.nwa.op=3 ${S}.nwa.sub=0 ${S}.nwa.port=${TAG} ${S}.nwa.param=1 ${S}.nwa.param2=0
	sc ${S}.nwa.request=1

	# Ask the port for its own address, and give it straight back. The GET is where this
	# driver's interface address comes from; the SET is what makes the switch's per-port TCAM
	# entry live, because UMSD leaves its octet mask at 0x00 - "Never Hit" - until the host
	# names the address. Without it the port passes broadcast and nothing else.
	# The status is checked before the payload is believed, for the reason given in the cage
	# loop above: one reply buffer, so stale words outlive a failed request. And zeros are no
	# address, as there: until 2026-11-06 they were bound, and given to the switch as the port's
	# address, and the port was counted as bound.
	W0=""
	W1=""
	t=0
	while [ ${t} -lt 3 ]; do
		W0=""
		W1=""
		sc ${S}.nwa.op=4 ${S}.nwa.sub=3 ${S}.nwa.port=${TAG} ${S}.nwa.param=0 ${S}.nwa.param2=0
		sc ${S}.nwa.request=1
		if scn ${S}.nwa.last | grep -q 'status 0x00000000'; then
			W0=$(scn ${S}.nwa.last | awk '/^  \[ 0\]/ { print $3; exit }')
			W1=$(scn ${S}.nwa.last | awk '/^  \[ 1\]/ { print $3; exit }')
			mac_words "${W0}" "${W1}" && break
			W0=""
			W1=""
		fi
		t=$((t + 1))
		sleep 2
	done
	if [ -z "${W0}" ] || [ -z "${W1}" ]; then
		not_bound ${TAG} "port ${p}"
		continue
	fi
	H0=${W0#0x}
	H1=${W1#0x}
	MAC=$(printf '%s:%s:%s:%s:%s:%s' \
	    "$(echo ${H0} | cut -c7-8)" "$(echo ${H0} | cut -c5-6)" \
	    "$(echo ${H0} | cut -c3-4)" "$(echo ${H0} | cut -c1-2)" \
	    "$(echo ${H1} | cut -c7-8)" "$(echo ${H1} | cut -c5-6)")
	sc ${S}.nwa.op=3 ${S}.nwa.sub=3 ${S}.nwa.port=${TAG} ${S}.nwa.param=$((W0)) ${S}.nwa.param2=$((W1))
	sc ${S}.nwa.request=1

	# Bind the tag to the interface index, which is the board file's lifport, and install the
	# logical interface with the address the port just gave us.
	# The logical interface first, then the tag - the vendor's order, as above.
	sc ${S}.rpc.lif_iface=${IFACE} ${S}.rpc.lif_tag=${TAG} ${S}.rpc.lif_mac=${MAC}
	sc ${S}.rpc.cmd=3; sc ${S}.rpc.post=1
	sc ${S}.rpc.cmd=5; sc ${S}.rpc.post=1

	# Nothing here asks the port to accept frames addressed elsewhere.
	#
	# It used to. A front port's hardware filter drops incoming unicast whose destination is an
	# address the port does not own - recorded on 2026-09-30, when a hundred frames reached a PC
	# at the cage only because they were broadcast - and in a bridge that rule bites every
	# reply, because they all carry the bridge's address. So this script turned promiscuous on
	# for all ten, unconditionally, forever, which is a blunt instrument: a routed port pays for
	# a bridge it is not in, and the setting is in a shell script where nothing in the system
	# can see or reverse it.
	#
	# The driver now follows IFF_PROMISC instead, so a port is promiscuous exactly while
	# something has asked it to be - if_bridge when the port is a member, or an operator with
	# `ifconfig`. There is nothing to set here and nothing to undo on the way out.
	UP=$((UP + 1))
done
log "bound ${UP} of the ten ports behind the switch"

# ------------------------------------------------------- expansion module ports
#
# Every port the coprocessor reports beyond the model's panel - an expansion module's, in the front
# bay. NetAgent knows each one's tag and address and not its name; the coprocessor's platform
# database knows the name printed on the metal, the logical interface and the speed. npu-platform.sh
# reads the database through the coprocessor's console, ports.py joins the two by address, and each
# port is bound here exactly as the cages are above: raised, its logical interface installed with
# its own address, then its tag. Nothing names a module, so one nobody has seen yet binds the same
# way. Measured on an XGS 3300 with a 4x10G module (AMDA0207): tags 3 to 6, A4 to A1, lifports 12
# to 15. Without the console the ports still bind, under a name that says it is not the metal's.
OCT=/usr/local/opnsense/scripts/octep
EXTRA=""
# The console only when there is something to name: a board with no module reports none.
NMOD=$(/usr/local/bin/python3 ${OCT}/ports.py --count 2>> /var/log/octep-bringup.log)
if [ "${NMOD:-0}" -gt 0 ] 2>/dev/null; then
	if /bin/sh ${OCT}/npu-platform.sh > /dev/null 2>> /var/log/octep-bringup.log; then
		log "read the coprocessor's platform database"
	else
		log "the coprocessor's console did not answer; the module's ports get a derived name"
	fi
	EXTRA=$(/usr/local/bin/python3 ${OCT}/ports.py 2>> /var/log/octep-bringup.log | tr ' ' ',')
fi
NX=0
XNAMES=""
for entry in ${EXTRA}; do
	set -- $(echo "${entry}" | tr ',' ' ')
	sc ${S}.nwa.op=3 ${S}.nwa.sub=0 ${S}.nwa.port=$1 ${S}.nwa.param=1 ${S}.nwa.param2=0
	sc ${S}.nwa.request=1
	sc ${S}.rpc.lif_mac=$4
	sc ${S}.rpc.lif_iface=$2 ${S}.rpc.lif_tag=$1
	sc ${S}.rpc.cmd=3; sc ${S}.rpc.post=1
	sc ${S}.rpc.cmd=5; sc ${S}.rpc.post=1
	NX=$((NX + 1))
	XNAMES="${XNAMES} $3"
done
[ ${NX} -gt 0 ] && log "bound ${NX} expansion module port(s):${XNAMES}"

# ------------------------------------------------------- interrupts and interfaces

sc ${S}.dp.oq_time_threshold=86 ${S}.dp.oq_intr_pkt=1
sc ${S}.dp.refresh_levels=1
sc ${S}.dp.msix=1

# One interface per front port. dp.if_port names the NetAgent port to read the address from, which
# is the tag for everything behind the switch and differs for the two direct cages. dp.if_iface
# names the logical interface the port belongs to - the same number this script bound a moment ago
# with LIF_ADD_UPDATE - so the driver can set that LIF's forwarding mode when the port joins or
# leaves a bridge.
#
# The driver cannot derive it. The ten behind the switch follow 0x8000 | ((iface + 1) << 8), but the
# two cages were given tags 1 and 2 against interfaces 10 and 11, which that rule does not produce.
# So it is told here, where the binding is made, and there is one place it is written down.
#
# Which ports, and the name on the metal of each, are the model's: models.py has every model of
# the family by its assembly number - the XGS 2100 and 2300 have no cages on the coprocessor, and
# the two behind their switch are F1 and F2, not the 3300's F3 and F4. Each line is the unit, the
# tag, the interface, the label and the socket, in the order the units are made. A model the table
# does not have gets the XGS 3300's panel, as every box did before the table. PANEL was read before
# the ports were bound, so that one left without its address could be named by it.
#
# And each interface is given its unit in dp.if_unit rather than taking the next: the table's for a
# panel port, and for a port beyond the panel the unit after the panel's at its place (ports.py). So
# a port whose interface is not made - its attach refused, or beyond the panel no address or no
# logical interface - leaves its unit empty, and every other port keeps its name. OPNsense assigns
# an interface by its name: until 2026-11-06 one port missing moved every port made after it down to
# the unit of the one before it, and so to that port's firewall rules and addresses (the review's O3).
# Where every port comes up, each unit is the one it always was.
if [ -n "${PANEL}" ]; then
	NPANEL=$(echo "${PANEL}" | grep -c .)
	log "panel: $(echo "${PANEL}" | awk '{printf "%s%s", (NR > 1 ? " " : ""), $4}')"
	echo "${PANEL}" | while read -r UNIT TAG IFACE LABEL SOCKET; do
		TAG=$((TAG))
		if [ $((TAG & 32768)) -ne 0 ]; then
			sc ${S}.dp.if_port=${TAG}
		else
			sc ${S}.dp.if_port=4294967295
		fi
		sc ${S}.dp.if_unit=${UNIT}
		sc ${S}.dp.if_iface=${IFACE}
		sc ${S}.dp.if_label=${LABEL}
		sc ${S}.dp.if_add=${TAG}
	done
else
	NPANEL=12
	log "this model is not in models.py; the XGS 3300's panel"
	sc ${S}.dp.if_unit=0
	sc ${S}.dp.if_iface=10
	sc ${S}.dp.if_add=1
	sc ${S}.dp.if_unit=1
	sc ${S}.dp.if_iface=11
	sc ${S}.dp.if_add=2
	for p in 1 2 3 4 5 6 7 8 9 10; do
		TAG=$((32768 + p * 256))
		sc ${S}.dp.if_port=${TAG}
		sc ${S}.dp.if_unit=$((p + 1))
		sc ${S}.dp.if_iface=$((p - 1))
		sc ${S}.dp.if_add=${TAG}
	done
fi
# The module's ports after the panel's - twelve on the XGS 3300, ten on the XGS 2100 - so the panel's
# units keep the ports an assignment made before the module was fitted names. Each by the name the
# coprocessor gave it, at the unit of its place. A place that is not a number would end this script
# in the arithmetic, and a port given no unit would take the number of interfaces made before it,
# which can be another port's: so a port without one is not presented.
sc ${S}.dp.if_port=4294967295
for entry in ${EXTRA}; do
	set -- $(echo "${entry}" | tr ',' ' ')
	case ${5:-} in
	''|*[!0-9]*) log "$3: ports.py gave it no place, so no unit of its own; not presented"; continue ;;
	esac
	sc ${S}.dp.if_unit=$((NPANEL + $5))
	sc ${S}.dp.if_iface=$2
	sc ${S}.dp.if_label=$3
	sc ${S}.dp.if_add=$1
done
sc ${S}.dp.if_port=4294967295
sc ${S}.dp.if_iface=4294967295
sc ${S}.dp.if_unit=4294967295

# The name on the metal of each interface, as the driver just gave it, kept for the Ports page of
# the settings: OPNsense replaces an assigned interface's description with its own name later in
# this boot, and after that the driver's name is nowhere to be read.
mkdir -p /var/db/os-xgs-npu
for i in $(/sbin/ifconfig -l); do
	case ${i} in oxp*) ;; *) continue ;; esac
	L=$(/sbin/ifconfig "${i}" | /usr/bin/sed -n 's/^[[:space:]]*description: XGS front port //p')
	if [ -n "${L}" ]; then echo "${i} ${L}"; fi
done > /var/db/os-xgs-npu/labels.new 2>/dev/null && mv /var/db/os-xgs-npu/labels.new /var/db/os-xgs-npu/labels

# The acceleration gate, as the settings page left it.
#
# This has to happen here and nowhere else. FW_CFG_OFFLOAD is not remembered by the coprocessor -
# it comes up at 0x2, offloading off, every time - so a setting that is not re-applied at boot is a
# setting that lasts until the next reboot and then quietly reverts, which is the worst way for a
# switch in a GUI to behave. It has to be after LIF_ADD_UPDATE, because opening the gate with the
# LIFs unprogrammed drops the LAN, and it has to be before allow_write is shut.
#
# The setting is read here rather than inside offload.sh so the php startup is paid once, and
# offload.sh is given the answer. A failure does not stop the bring-up: twelve working interfaces
# with the gate shut is a working appliance, and a bring-up that aborted over an accelerator would
# turn a missed optimisation into a dead firewall.
#
# The log() calls below are nearly worthless at boot and that is worth saying rather than relying
# on them. This script runs from an early syshook, before syslogd, so logger writes to a socket
# nothing is reading and the message is dropped without an error - measured: not one line of this
# script's output from a boot is in any log file, including "up: N front-port interfaces". They are
# left in because the script is also run by hand, where stdout is a tty and log() echoes. What an
# operator can actually rely on is the settings page, which reads the gate's value back out of the
# driver rather than trusting that a message arrived.
if [ -x /usr/local/opnsense/scripts/xgs/offload.sh ] && [ -x /usr/local/bin/php ]; then
	WANT=$(/usr/local/bin/php -r \
	    'require_once("config.inc"); echo (($config["OPNsense"]["XGS"]["general"]["offload"] ?? "1") === "1") ? "on" : "off";' \
	    2>/dev/null)
	case ${WANT} in
	on|off)
		if OUT=$(/usr/local/opnsense/scripts/xgs/offload.sh "${WANT}" 2>&1); then
			log "offload ${WANT}"
		else
			log "offload ${WANT} refused: ${OUT}"
		fi
		;;
	*)
		log "offload setting unreadable, leaving the gate as the coprocessor left it"
		;;
	esac
	# What the owner keeps with the host (XGS: Settings, "Never offloaded"), before the flow maker
	# can make anything: the driver starts with no exclusion whatever the page says.
	if [ -f /usr/local/opnsense/scripts/xgs/flow_exclude.php ]; then
		log "never offloaded: $(/usr/local/bin/php /usr/local/opnsense/scripts/xgs/flow_exclude.php 2>/dev/null)"
	fi
	# The flow maker, from the same page: dp.auto puts established connections in hardware on its
	# own. As saved there, and on where nothing is saved (the model's default since 2026-11-14).
	AUTO=$(/usr/local/bin/php -r 	    'require_once("config.inc"); echo (($config["OPNsense"]["XGS"]["general"]["flow_auto"] ?? "1") === "1") ? "1" : "0";' 	    2>/dev/null)
	case ${AUTO} in
	0|1) sysctl -q dev.octep.0.dp.auto=${AUTO} > /dev/null 2>&1 && log "automatic acceleration ${AUTO}" ;;
	esac
	# Cut in hardware, from the same page: plain connections made with the microflow action IPS,
	# so that a cut can drop one on the coprocessor by its verdict - offload.sh has set the fast
	# path's IPS switch with the gate. On unless the owner turned it off there (discovery 3).
	CUT=$(/usr/local/bin/php -r 'require_once("config.inc"); $g = $config["OPNsense"]["XGS"]["general"] ?? []; echo (isset($g["cut_in_hardware"]) && $g["cut_in_hardware"] === "0") ? "1" : "2";' 2>/dev/null)
	case ${CUT} in
	1|2) sysctl -q dev.octep.0.dp.mflow_action=${CUT} > /dev/null 2>&1 && log "microflow action ${CUT}" ;;
	esac
	# Inspect, then hardware, from the same page (discovery 4): oxips0 is here when the marker had
	# this script make the inspector's function. /var/run/os-xgs-npu.oxips0 tells the Intrusion
	# Detection's template overlay, written after the boot hooks (15-templates), that Suricata may
	# be given oxips0 - it does not start when an interface it is given is missing.
	rm -f /var/run/os-xgs-npu.oxips0
	if ifconfig oxips0 > /dev/null 2>&1; then
		touch /var/run/os-xgs-npu.oxips0
		INSPECT=$(/usr/local/bin/php -r 'require_once("config.inc"); echo (($config["OPNsense"]["XGS"]["general"]["inspect_then_hardware"] ?? "1") === "1") ? "1" : "0";' 2>/dev/null)
		if [ "${INSPECT}" = "1" ]; then
			ifconfig oxips0 up
			sysctl -q dev.octep.0.dp.ips_new=1 > /dev/null 2>&1 && log "inspect, then hardware: oxips0 up, new connections inspected"
			# The inspector's depth, and "Let rejected TCP segments through": the driver starts at its
			# own 1 MiB and with the second off, whatever the page says (scripts/xgs/apply.php). By what
			# Suricata was last given to read; start/12-xgs-inspector does it again once this boot has
			# written that anew.
			VALUES=$(/usr/local/bin/php /usr/local/opnsense/scripts/xgs/apply.php inspector 2>/dev/null)
			if [ -n "${VALUES}" ]; then
				log "${VALUES}"
			fi
		fi
		# Drop when the inspection stops: the knob as the setting and the Intrusion Detection say,
		# before Suricata starts; cron keeps it after (scripts/xgs/failclose.py).
		[ -x /usr/local/opnsense/scripts/xgs/failclose.py ] && log "$(/usr/local/opnsense/scripts/xgs/failclose.py 2>/dev/null)"
	fi
	# And the coprocessor's own counts of what it forwards, to pf's states and rules and to the
	# interfaces' counters: on unless the owner turned them off on the same page.
	for KV in count_to_pf:hw_to_pf count_ports:lif_apply; do
		V=$(/usr/local/bin/php -r 'require_once("config.inc"); $g = $config["OPNsense"]["XGS"]["general"] ?? []; echo (isset($g["'${KV%%:*}'"]) && $g["'${KV%%:*}'"] === "0") ? "0" : "1";' 2>/dev/null)
		case ${V} in
		0|1) sysctl -q dev.octep.0.dp.${KV#*:}=${V} > /dev/null 2>&1 && log "${KV%%:*} ${V}" ;;
		esac
	done
	# Inspection threads per port, above one: each received frame's ring as its flow id, so netmap's
	# rings (dev.netmap.generic_rings, which its row of System: Settings: Tunables gives) keep a
	# connection with one Suricata thread (scripts/xgs/apply.php, xgs_ids_rings).
	T=$(/usr/local/bin/php -r 'require_once("config.inc"); echo trim((string)($config["OPNsense"]["XGS"]["general"]["ids_threads"] ?? ""));' 2>/dev/null)
	case "${T}" in
	''|0|1|*[!0-9]*) ;;
	*) sysctl -q dev.octep.0.dp.rx_flowid=1 > /dev/null 2>&1 && log "inspection threads per port ${T}: each frame's ring as its flow id" ;;
	esac
fi

# Make the two sides agree about the firewall revision, once, by writing it.
#
# A flow entry carries the revision it was authorised under and the far side refuses one that does
# not match what it is checking against. There is no command that reads fw_state back, so agreement
# cannot be verified - but it can be established, because the bump POSTS the value: afterwards the
# far side holds what this driver believes whatever it held before. That matters here because the
# driver's own counter starts at zero on every module load while the coprocessor keeps its value
# across one, so a module reload alone would leave them disagreeing and every flow refused, silently.
#
# It needs no write gate and takes no operand - see the task in contrib/octep/octep_rpc.c - and it
# returns before the command is posted, so this does not wait for it. rpc.fw_rev and the three
# counters beside it say what happened.
sc ${S}.rpc.fw_rev_bump=1

# Shut the write gate behind us. What writes over rpc in steady state does not use this gate: the
# flow programmer and the revision bump open and restore it themselves under the driver's lock, and
# the link poll and both receive filters go through NetAgent. So anyone who needs a write from
# outside the driver opens it deliberately, which is the whole point of it.
sc ${S}.rpc.allow_write=0

N=$(/sbin/ifconfig -l | tr ' ' '\n' | grep -c '^oxp')
# And the ports among them that are not bound, by name: until 2026-11-06 this said the count alone,
# however many had a logical interface behind them. It still exits 0 - the boot hook and recover.sh
# read a failure as a bring-up that did not finish, and OPNsense has to configure the ports that are
# bound all the same - so the boot hook still says its front ports are ready after this line.
if [ ${NNB} -gt 0 ]; then
	log "up: ${N} front-port interfaces, ${NNB} of them not bound: ${NOTBOUND}"
else
	log "up: ${N} front-port interfaces"
fi
# THE INTRUSION DETECTION ON THE NEW PORTS (#1153), when this run made them and is not part of a
# recovery in place (recover.sh restarts it itself, once OPNsense has reloaded the interfaces). In
# Netmap mode on a front port, Suricata stays on the rings of the ports a reload destroyed: on
# 2026-11-11 (item M1) 30,000 errors a second at 98 % CPU and the traffic uninspected. At boot Suricata
# is not running yet and ids-ports.sh does nothing; run by hand after the driver was unloaded or its
# device detached, it restarts it once the ports are here.
if [ "${HAD:-0}" -eq 0 ] && [ "${N}" -gt 0 ] && [ -z "${XGS_RECOVER_LOCKED:-}" ] &&
    [ -f /usr/local/opnsense/scripts/xgs/ids-ports.sh ]; then
	IDS=$(/bin/sh /usr/local/opnsense/scripts/xgs/ids-ports.sh 2>/dev/null)
	[ -n "${IDS}" ] && log "${IDS}"
fi
exit 0
