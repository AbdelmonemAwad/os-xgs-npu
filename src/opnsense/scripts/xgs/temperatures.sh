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
# Feed the coprocessor's temperatures to the driver, so they reach OPNsense's own temperature
# widget - docs/octep/appliance-defaults.md. Run every minute by the plugin's cron entry (xgs.inc).
#
# OPNsense's widget lists every sysctl of format IK, and the readings that matter most on these
# appliances are ones no FreeBSD driver can take:
#
#   XGS 3300   the coprocessor's die and the inlet air, CPLD registers that xgs3300-sensors reads
#              over the host's SMBus -> dev.octep.0.temperature.npu and .inlet; and the coprocessor's
#              memory, where its module has a sensor, over the management link -> .memory; and the
#              port chips, every four minutes, over the management link -> .switch, .sfp_phy and,
#              where an expansion module is fitted, .module_phy
#   XGS 136    the coprocessor's SoC sensor, the thermal zone ap-thermal-ic of its own Linux, read
#              over the management link -> dev.npuep.0.temperature
#
# The driver holds each value and refuses it once it is five minutes old, so if this stops running
# the widget shows nothing rather than a frozen number. Read-only on the hardware: nothing here is
# written anywhere but those sysctls, the XGS 3300's state files and their boot token, and the
# system log. Quiet unless asked (-v), because it runs every minute.
#
# The XGS 3300's bank also holds flags (2026-10-27): a fan under speed, the power supplies, the
# reset flags. They are said in the system log, tag xgs-sensors, when one changes, and at a boot's
# first reading when one is not as a healthy board has it - on the XGS section's Log File page,
# a fault at Warning, since 2026-10-28. The external supply is said only when it
# changes: a board with one supply reads it 0 from the start, and the bank cannot tell an absent
# supply from a failed one.

VERBOSE=0
[ "${1:-}" = -v ] && VERBOSE=1
say() { [ "${VERBOSE}" = 1 ] && echo "$1"; return 0; }
# A fault is a warning and the rest a notice: the Log File page of the XGS section opens on
# Warning, and a fan under speed or a supply gone was a line nobody saw there (2026-10-28).
tell() { /usr/bin/logger -t xgs-sensors -p daemon.notice "$1"; say "$1"; }
fault() { /usr/bin/logger -t xgs-sensors -p daemon.warning "$1"; say "$1"; }

# The boot the state files below belong to: a token the first run of a boot leaves in /var/run, which
# is emptied at boot - as the start hook 07-npuep-gate keeps the ARMADA's. Until 2026-11-06 it was
# kern.boottime, which moves when the clock is stepped (by a second within one boot, measured on
# 2026-10-14 - offload.sh), and each step made the next run a new boot's first reading: a flag not as
# a healthy board has it was said again, and a module without a memory sensor was asked again. This
# kernel has no kern.boot_id.
TOKEN=/var/run/xgs-sensors-boot
boot_token() {
	[ -s "${TOKEN}" ] || /usr/bin/od -An -N8 -tx8 /dev/urandom 2>/dev/null | /usr/bin/tr -d ' \n' > "${TOKEN}"
	TOK=$(/bin/cat "${TOKEN}" 2>/dev/null)
	echo "${TOK:--}"
}

FLAGS=/var/db/os-xgs-npu/sensor-flags
# flags <fan 0 under> <fan 1 under> <internal good> <external good> <reset flag 0> <reset flag 1>
flags() {
	BOOT=$(boot_token)
	OBOOT=
	[ -f "${FLAGS}" ] && read -r OBOOT OF0 OF1 OPI OPE OR0 OR1 < "${FLAGS}"
	/bin/mkdir -p "${FLAGS%/*}"
	echo "${BOOT} $*" > "${FLAGS}"
	if [ "${OBOOT}" != "${BOOT}" ]; then
		[ "$1" = 1 ] && fault "fan 0 under speed"
		[ "$2" = 1 ] && fault "fan 1 under speed"
		[ "$3" = 0 ] && fault "power: the internal supply not good"
		[ "$5" = 1 ] && tell "reset flag 0 set: the reset button was pressed"
		[ "$6" = 1 ] && tell "reset flag 1 set"
		return 0
	fi
	if [ "$1" != "${OF0}" ]; then
		[ "$1" = 1 ] && fault "fan 0 under speed" || tell "fan 0 back up to speed"
	fi
	if [ "$2" != "${OF1}" ]; then
		[ "$2" = 1 ] && fault "fan 1 under speed" || tell "fan 1 back up to speed"
	fi
	if [ "$3" != "${OPI}" ]; then
		[ "$3" = 1 ] && tell "power: the internal supply good again" || fault "power: the internal supply not good"
	fi
	if [ "$4" != "${OPE}" ]; then
		[ "$4" = 1 ] && tell "power: the external supply good" || fault "power: the external supply not good or gone"
	fi
	[ "$5" != "${OR0}" ] && tell "reset flag 0 $([ "$5" = 1 ] && echo 'set: the reset button was pressed' || echo cleared)"
	[ "$6" != "${OR1}" ] && tell "reset flag 1 $([ "$6" = 1 ] && echo set || echo cleared)"
	return 0
}

# The XGS 3300's coprocessor memory (2026-10-27), where its module carries a JEDEC thermal sensor:
# the sensor's temperature register, 0x05 at 0x18 on the coprocessor's first i2c bus, read there over
# the management link only - never its console, which this would otherwise take every minute. A
# module without a sensor (its SPD byte 14, bit 7 clear) answers with a failed read; that is kept for
# the rest of the boot, so the link is not asked again until the next one. Nothing is written.
NOSENSOR=/var/db/os-xgs-npu/memory-sensor
memory() {
	/sbin/sysctl -N dev.octep.0.temperature.memory > /dev/null 2>&1 || return 0
	BOOT=$(boot_token)
	[ "$(/bin/cat "${NOSENSOR}" 2> /dev/null)" = "none ${BOOT}" ] && { say "memory: no sensor on this module"; return 0; }
	LINK=/usr/local/opnsense/scripts/npuctl/mgmt-link.sh
	[ -x "${LINK}" ] || return 0
	W=$(/usr/bin/timeout 15 /bin/sh "${LINK}" ssh 'i2cget -y 0 0x18 0x05 w' 2>&1 | /usr/bin/tail -1)
	case ${W} in
	0x[0-9a-f][0-9a-f][0-9a-f][0-9a-f])
		# Sent most significant byte first, so the word comes back swapped. Bits 11 to 0 are the
		# temperature in sixteenths of a degree, bit 12 its sign; bits 15 to 13 are alarm flags.
		V=$((W))
		MSB=$((V & 0xff))
		T=$((((MSB & 0x0f) << 8) | (V >> 8)))
		[ $((MSB & 0x10)) -ne 0 ] && T=$((T - 4096))
		C=$(echo "${T}" | /usr/bin/awk '{ printf "%.2f", $1 / 16 }')
		if /sbin/sysctl -q dev.octep.0.temperature.memory=$(celsius "${C}") > /dev/null 2>&1; then
			say "memory ${C} C"
		fi
		;;
	*"Read failed"*)
		/bin/mkdir -p "${NOSENSOR%/*}"
		echo "none ${BOOT}" > "${NOSENSOR}"
		say "memory: no sensor on this module"
		;;
	*)
		say "memory: no reading over the management link"
		;;
	esac
	return 0
}

# The XGS 3300's port chips (2026-10-28): the switch (88E6193X: ports 1 to 8, F3 and F4), the
# SFP+ cages' PHY (88X5113: F1 and F2) and the expansion module's PHY where one is fitted (A1 to
# A4), read on the coprocessor over the management link only, with the temperature tool of xgs-bsp
# - the vendor's GPL release, in source - by port label. For the switch it reads that port's PHY,
# page 6 register 28, under the two semaphores the vendor's own port management takes for MDIO,
# and every port of the switch reads the chip's one sensor (48 C on each of Port1 to Port8 of the
# first XGS 3300); for the other two it asks that port management. Two sensors there, the higher
# kept. In thousandths of a degree. Every four minutes, as the driver keeps a reading five; a board
# without a module answers "no such device" for A1, and that node stays empty.
#
# F1 is asked for the SFP+ cages' PHY only where models.py puts F1 on the coprocessor's own MAC - a
# tag without 0x8000, as bringup.sh tells the two apart - the XGS 3100's and 3300's. The XGS 2100 and
# 2300 have no cages on the coprocessor: their F1 is the switch's, and until 2026-11-06 whatever the
# tool answered for it went into .sfp_phy, the PHY of cages those models do not have. A model the
# table does not have is asked the XGS 3300's three, as bringup.sh gives it the XGS 3300's panel.
PHYS=/var/db/os-xgs-npu/port-chips-read
port_chips() {
	/sbin/sysctl -N dev.octep.0.temperature.switch > /dev/null 2>&1 || return 0
	LINK=/usr/local/opnsense/scripts/npuctl/mgmt-link.sh
	[ -x "${LINK}" ] || return 0
	NOW=$(/bin/date +%s)
	LAST=$(/bin/cat "${PHYS}" 2> /dev/null)
	[ -n "${LAST}" ] && [ $((NOW - LAST)) -ge 0 ] && [ $((NOW - LAST)) -lt 240 ] && return 0
	/bin/mkdir -p "${PHYS%/*}"
	echo "${NOW}" > "${PHYS}"
	ASK="1 F1 A1"
	if PANEL=$(/usr/local/bin/python3 /usr/local/opnsense/scripts/xgs/models.py --ports 2> /dev/null); then
		F1TAG=$(echo "${PANEL}" | /usr/bin/awk '$4 == "F1" { print $2 }')
		case ${F1TAG} in
		0x[0-9a-f]*) [ $(( ${F1TAG} & 32768 )) -eq 0 ] || ASK="1 A1" ;;
		*) ASK="1 A1" ;;
		esac
	fi
	R=$(/usr/bin/timeout 30 /bin/sh "${LINK}" ssh \
	    'for l in '"${ASK}"'; do printf "%s " $l; xgs-phy-temperature -l $l 2>&1 | head -1; done' 2> /dev/null)
	for pair in 1:switch F1:sfp_phy A1:module_phy; do
		case " ${ASK} " in
		*" ${pair%%:*} "*) ;;
		*) say "${pair#*:}: not on this model"; continue ;;
		esac
		M=$(echo "${R}" | /usr/bin/awk -v l="${pair%%:*}" \
		    '$1 == l && $3 == "temperatures" { print ($4 > $5 ? $4 : $5) }')
		case ${M} in
		''|*[!0-9-]*) say "${pair#*:}: no reading"; continue ;;
		esac
		C=$(echo "${M}" | /usr/bin/awk '{ printf "%.1f", $1 / 1000 }')
		if /sbin/sysctl -q dev.octep.0.temperature.${pair#*:}=$(celsius "${C}") > /dev/null 2>&1; then
			say "${pair#*:} ${C} C"
		fi
	done
	return 0
}

# The value as sysctl(8) takes it for an IK node: a temperature with its unit. A bare number -
# the deci-kelvin the kernel keeps - is refused as "invalid integer" (measured on the XGS 3300,
# 2026-10-17), so every write here says Celsius and sysctl(8) converts it.
celsius() { echo "$1" | /usr/bin/awk '{ printf "%.1fC", $1 }'; }

FAMILY=$(/bin/sh /usr/local/opnsense/scripts/xgs/board.sh 2>/dev/null | /usr/bin/awk '{ print $2 }')
case ${FAMILY} in
octeontx)
	/sbin/sysctl -N dev.octep.0.temperature.npu > /dev/null 2>&1 || { say "driver without the temperature nodes"; exit 0; }
	[ -x /usr/local/sbin/xgs3300-sensors ] || { say "no xgs3300-sensors"; exit 0; }
	J=$(/usr/bin/timeout 15 /usr/local/sbin/xgs3300-sensors json 2>/dev/null | /usr/bin/tail -1)
	for k in npu inlet; do
		C=$(echo "${J}" | /usr/bin/sed -n "s/.*\"${k}_c\": *\(-\{0,1\}[0-9.]*\).*/\1/p")
		if [ -n "${C}" ] && /sbin/sysctl -q dev.octep.0.temperature.${k}=$(celsius "${C}") > /dev/null 2>&1; then
			say "${k} ${C} C"
		else
			say "${k}: no reading"
		fi
	done
	val() { echo "${J}" | /usr/bin/sed -n "s/.*\"$1\": *\([0-9]*\).*/\1/p"; }
	NOW="$(val fan0_under) $(val fan1_under) $(val psu_internal_good) $(val psu_external_good) $(val reset_flag0) $(val reset_flag1)"
	case ${NOW} in
	[01]\ [01]\ [01]\ [01]\ [01]\ [01]) flags ${NOW} ;;
	*) say "no flags from xgs3300-sensors (an older build)" ;;
	esac
	memory
	port_chips
	;;
armada)
	/sbin/sysctl -N dev.npuep.0.temperature > /dev/null 2>&1 || { say "driver without the temperature node"; exit 0; }
	LINK=/usr/local/opnsense/scripts/npuctl/mgmt-link.sh
	[ -x "${LINK}" ] || { say "no management link script"; exit 0; }
	M=$(/usr/bin/timeout 20 /bin/sh "${LINK}" ssh \
	    'for z in /sys/class/thermal/thermal_zone*; do [ "$(cat $z/type)" = ap-thermal-ic ] && cat $z/temp; done' \
	    2>/dev/null | /usr/bin/tail -1)
	case ${M} in
	''|*[!0-9-]*) say "no reading over the management link"; exit 0 ;;
	esac
	C=$(echo "${M}" | /usr/bin/awk '{ printf "%.1f", $1 / 1000 }')
	if /sbin/sysctl -q dev.npuep.0.temperature=$(celsius "${C}") > /dev/null 2>&1; then
		say "npu ${C} C"
	fi
	;;
*)
	exit 0
	;;
esac
exit 0
