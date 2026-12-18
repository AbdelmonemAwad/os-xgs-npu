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
# What an appliance says of itself around an OPNsense update, for tools/record-update.py. It reads and
# changes nothing, and it is not installed: it is piped to the appliance from a checkout, as root -
#
#	ssh root@<appliance> 'sh -s' < tools/collect-update-record.sh > before.txt
#	(the update, from System: Firmware)
#	ssh root@<appliance> 'sh -s' < tools/collect-update-record.sh > after.txt
#	python3 tools/record-update.py --name 'the XGS 136' --before before.txt --after after.txt
#
# 'sh -s' because root's login shell is csh on OPNsense.
#
# WHY. compat.json, the README's badges and the machine pages say which kernel each appliance runs
# with a driver built for it. Until 2026-11-30 a person typed those after each update, from what the
# appliance showed - kern.version, the module's stamp, install/verify.sh's summary - and a line typed
# by hand is a line that can be wrong. This prints those facts as the appliance has them, and
# record-update.py writes the record from them, or refuses where they do not hold.
#
# WHAT IT PRINTS: KEY=value lines, then install/verify.sh's whole output with every address in it
# masked. No address, MAC, serial or host name: the front ports are counted, not listed, the appliance
# is named by its model and assembly number, and verify.sh's lines carry <ipv4>, <ipv6> and <mac>
# where it printed one: its note of interfaces sharing a subnet names each one's address and network
# (scripts/xgs/subnets.py).

# Every path a variable, and STANDINS a directory searched first, so that tools/test-record-update.py
# runs this away from an appliance.
PATH=${STANDINS:+${STANDINS}:}/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
: ${VERIFY:=/usr/local/opnsense/scripts/npuctl/verify.sh}
: ${MODELS:=/usr/local/opnsense/scripts/xgs/models.py}
: ${RESULT:=/var/db/os-xgs-npu/kernel-follow.result}
: ${MODDIR:=/boot/modules}
: ${PREBUILT:=/var/db/os-xgs-npu/prebuilt}
: ${KERNEL:=/boot/kernel/kernel}

# KEY=value, the value on one line
kv() {
	printf '%s=%s\n' "$1" "$(printf '%s' "$2" | head -n 1)"
}
# one key of the follower's record of its last run
recorded() {
	sed -n "s/^$1=//p" "${RESULT}" 2>/dev/null | tail -n 1
}
# Every address on standard input masked, one at a time until none is left (a match takes the
# character after it, so two side by side are not both taken in one pass): a MAC as <mac>, an IPv4
# address as <ipv4> and an IPv6 one as <ipv6>, each with its prefix length and an IPv6 one with its
# zone. Not a time of day (21:20:55), a release (26.7.10) or a kernel's version: an IPv6 address is
# one with :: in it or of eight groups.
mask() {
	sed -E \
	    -e ':mac' \
	    -e 's/(^|[^0-9A-Fa-f:-])([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}([^0-9A-Fa-f:-]|$)/\1<mac>\3/' \
	    -e 't mac' \
	    -e ':v4' \
	    -e 's/(^|[^0-9.])[0-9]{1,3}(\.[0-9]{1,3}){3}(\/[0-9]{1,2})?(\.?([^0-9.]|$))/\1<ipv4>\4/' \
	    -e 't v4' \
	    -e ':v6' \
	    -e 's/(^|[^0-9A-Za-z_.:])([0-9A-Fa-f]{1,4}:)*[0-9A-Fa-f]{0,4}::([0-9A-Fa-f]{1,4}(:[0-9A-Fa-f]{1,4})*)?(%[0-9A-Za-z_.]+)?(\/[0-9]{1,3})?([^0-9A-Za-z_:]|$)/\1<ipv6>\7/' \
	    -e 't v6' \
	    -e ':v6full' \
	    -e 's/(^|[^0-9A-Za-z_.:])[0-9A-Fa-f]{1,4}(:[0-9A-Fa-f]{1,4}){7}(%[0-9A-Za-z_.]+)?(\/[0-9]{1,3})?([^0-9A-Za-z_:]|$)/\1<ipv6>\5/' \
	    -e 't v6full'
}

echo "#### record"
kv record 1
kv taken_at "$(date -u +%s)"
kv opnsense "$(opnsense-version 2>/dev/null)"
kv freebsd "$(uname -r)"
kv kern_version "$(uname -v | sed 's/[[:space:]]*$//')"
kv kern_osreldate "$(sysctl -n kern.osreldate 2>/dev/null)"
# the kernel in /boot: the one the last boot took, unless that boot was sent to kernel.old
kv boot_kernel "$(strings -a "${KERNEL}" 2>/dev/null | grep -m1 -E '^FreeBSD [0-9].*stable/[^ ]+')"
kv booted "$(sysctl -n kern.boottime 2>/dev/null | sed -n 's/^{ sec = \([0-9]*\),.*/\1/p')"

# models.py: <assembly> <family> <model, spaces as _> <front ports>
set -- $(python3 "${MODELS}" < /dev/null 2>/dev/null)
kv assembly "${1:-}"
kv family "${2:-}"
kv model "$(printf '%s' "${3:-}" | tr _ ' ')"
set --

# the driver: the module installed, as install/kernel-follow.sh chooses it
if [ -f "${MODDIR}/octep.ko" ]; then
	d=octep prefix=oxp
elif [ -f "${MODDIR}/npuep.ko" ]; then
	d=npuep prefix=npup
else
	d= prefix=
fi
kv driver "${d}"
if [ -n "${d}" ]; then
	kv module_stamp "$(cat "${MODDIR}/${d}.ko.kernel" 2>/dev/null)"
	kv module_prev_stamp "$(cat "${MODDIR}/${d}.ko.prev.kernel" 2>/dev/null)"
	if kldstat -q -m "pci/${d}" 2>/dev/null; then kv module_loaded 1; else kv module_loaded 0; fi
	# Where the module came from: "library" where it is, byte for byte, the signed prebuilt module
	# install/kernel-follow.sh last took from the module library (it keeps that copy in ${PREBUILT}),
	# stamped for the same kernel; "built" otherwise, built on the appliance from the kernel's sources.
	# The follower's record says "built" of both, and until 2026-12-08 the record of an update said
	# the follower built a module the library had given it, and fetched sources it never fetched.
	ms=$(cat "${MODDIR}/${d}.ko.kernel" 2>/dev/null)
	if [ -n "${ms}" ] && cmp -s "${MODDIR}/${d}.ko" "${PREBUILT}/${d}.ko" &&
	    [ "$(cat "${PREBUILT}/${d}.ko.kernel" 2>/dev/null)" = "${ms}" ]; then
		kv module_from library
	else
		kv module_from built
	fi
	kv heartbeat "$(sysctl -n "dev.${d}.0.heartbeat.state" 2>/dev/null)"
	n=0 up=0
	for i in $(ifconfig -l 2>/dev/null); do
		case "${i}" in
		"${prefix}"[0-9]*)
			n=$((n + 1))
			ifconfig "${i}" 2>/dev/null | grep -q 'status: active' && up=$((up + 1))
			;;
		esac
	done
	kv ports "${n}"
	kv ports_active "${up}"
fi
kv follow_result "$(recorded result)"
kv follow_target "$(recorded target)"
kv follow_at "$(recorded at)"
kv follow_built_at "$(recorded built_at)"

echo "#### verify.sh"
if [ -f "${VERIFY}" ]; then
	# from /dev/null: this script is read from standard input, and what reads it would take the rest.
	# Kept whole, and its own exit status with it, before it is masked.
	said=$(sh "${VERIFY}" < /dev/null 2>&1)
	rc=$?
	printf '%s\n' "${said}" | mask
else
	echo "no ${VERIFY}"
	rc=127
fi
echo "#### verify.sh exit"
kv verify_exit "${rc}"
echo "#### end"
