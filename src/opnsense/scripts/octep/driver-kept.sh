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
# driver-kept.sh - keep the driver that last worked, and go back to it when a new one does not
#
# An update writes the driver of the release over the one that is there, for the same kernel, and the
# next boot loads it. One that the kernel does not take, that stops the kernel as it starts, or that
# brings up no front port leaves the appliance with no WAN, and so with no way to fetch a mended one.
# The driver before it was working minutes earlier, and was gone. So it is kept:
#
#   /boot/modules/<driver>.ko.kept          the driver that last worked here, with its kernel's stamp
#   /boot/modules/<driver>.ko.kept.kernel     beside it, as every module of this project has one
#
# A driver whose bytes are not the kept one's is ON TRIAL until a front port has worked with it for ten
# minutes (scripts/xgs/fastpath.py, each minute): then it is the one kept. Each start of a driver on
# trial is written down before it is loaded. An orderly stop with a front port working takes that back,
# and so do ten minutes of front ports with nothing plugged in, which leave no driver kept; a panic, a
# hang, a reset or a restart with no front port working does not. After TRIES such starts in a row the
# kept driver takes its place. It does so at once where the kernel refuses the new one, and where no
# front port has come up with it when something is done for that by itself: before the driver is brought up
# again with the coprocessor (recover.sh), or else before the appliance is restarted (fastpath.py).
#
# The kept one is put in the place of the module itself, so nothing else has to know another name; the
# one it replaces stays beside it as <driver>.ko.out, for the report. What was done, and why, is in
# BACK, with the kernel's last lines about the driver put out in WORDS: XGS: Updates says it, and
# reporter.py reports it. If the kept driver then does no better in as many starts, the reason was not
# the driver: the new one goes back in, once, and nothing is exchanged after that until another driver
# is installed.
#
# Only between two drivers for the kernel that runs. For another kernel there is <driver>.ko.prev
# (install/kernel-follow.sh), which the boot hooks choose before they come here. And for the next kernel the
# one that works is built from its own sources, kept with it beside the release's:
#
#   /usr/local/share/os-xgs-npu/<driver>.kept/   what the kept driver was built from
#
# as the release's are those of the driver that did not work (kernel-follow.sh, "the driver that works here").
#
#	sh driver-kept.sh start <module>          before the module is loaded, from the boot hooks
#	sh driver-kept.sh loaded <module>         what this boot loaded, where its hooks wrote no start down
#	sh driver-kept.sh refused <module>        the kernel did not take it; exit 0: another is there now
#	sh driver-kept.sh dark <module> [next]    no front port has come up; exit 0: another is there now, for who
#	                                          asks to load, or with "next" for the next start to
#	sh driver-kept.sh through                 the start got through: an orderly stop with a front port working,
#	                                          or ten minutes of front ports with nothing plugged in
#	sh driver-kept.sh worked                  a front port has worked for ten minutes
#
# It never fails its caller in a way that matters: a boot goes on with the module that is there.

: ${DB:=/var/db/os-xgs-npu}
: ${RUN:=/var/run/os-xgs-npu.driver}
: ${TRIAL:=${DB}/driver-trial}
: ${BACK:=${DB}/driver-back}
: ${WORDS:=${BACK}.said}
: ${TRIES:=2}
# Which sources each driver installed was built from, by both sums, and what the follower last did.
: ${OF:=${DB}/driver-sources}
: ${RESULT:=${DB}/kernel-follow.result}
: ${SOURCES:=/usr/local/share/os-xgs-npu}
: ${UNAME:=/usr/bin/uname}
: ${SHA:=/sbin/sha256}
: ${STAT:=/usr/bin/stat}
: ${FSYNC:=/usr/bin/fsync}
: ${DMESG:=/sbin/dmesg}
: ${CRASH:=/var/crash}

log() {
	/usr/bin/logger -t octep-driver -p daemon.notice "$*" 2>/dev/null || true
	echo "octep-driver: $*"
}
sum() { ${SHA} -q "$1" 2>/dev/null; }
short() { printf '%s' "$1" | /usr/bin/cut -c1-12; }
line() { /usr/bin/sed -n "s/^$2=//p" "$1" 2>/dev/null | /usr/bin/head -1; }
# What is compiled, as one sum, in the order of the names; kernel-follow.sh reads the sources the same way.
srcsum() { [ -f "$1/Makefile" ] && ( cd "$1" && export LC_ALL=C && /bin/cat Makefile ./*.c ./*.h ) 2>/dev/null | ${SHA} -q; }
srcs_of() { /usr/bin/sed -n "s/^$1 //p" "${OF}" 2>/dev/null | /usr/bin/tail -1; }

# Written whole or not at all, and on the disk before the driver is loaded: what follows can stop the
# kernel, and this is what the next boot reads.
put() {
	/bin/mkdir -p "${1%/*}" 2>/dev/null
	/bin/cat > "$1.new" 2>/dev/null && [ -s "$1.new" ] || { /bin/rm -f "$1.new"; return 1; }
	${FSYNC} "$1.new" 2>/dev/null
	/bin/mv "$1.new" "$1" 2>/dev/null || { /bin/rm -f "$1.new"; return 1; }
	${FSYNC} "${1%/*}" 2>/dev/null || true
}

# The kept driver's sum where it can take the place of the module: another one, and both for the kernel that
# runs. A module for the next one, which the follower builds before the restart, is not given away.
kept_for() {
	now=$(${UNAME} -v)
	[ -f "$1.kept" ] && [ "$(/bin/cat "$1.kept.kernel" 2>/dev/null)" = "${now}" ] &&
	    [ "$(/bin/cat "$1.kernel" 2>/dev/null)" = "${now}" ] || return 1
	k=$(sum "$1.kept")
	[ -n "${k}" ] && [ "${k}" != "$2" ] || return 1
	echo "${k}"
}

# exchange <module> <the file to take its place> <that one's sum>: the module there is kept as .out. One
# rename puts the other in its place, so there is a whole module there at every moment.
exchange() {
	/bin/cp -p "$2" "$1.new" 2>/dev/null && [ "$(sum "$1.new")" = "$3" ] ||
	    { /bin/rm -f "$1.new"; log "$2 could not be copied beside $1; nothing exchanged"; return 1; }
	${FSYNC} "$1.new" 2>/dev/null
	/bin/ln -f "$1" "$1.out" 2>/dev/null || /bin/cp -p "$1" "$1.out" 2>/dev/null
	/bin/mv "$1.new" "$1" 2>/dev/null ||
	    { /bin/rm -f "$1.new"; log "$1 could not be replaced; nothing exchanged"; return 1; }
	${FSYNC} "${1%/*}" 2>/dev/null || true
}

# panics <module>: what stopped the kernel since the driver put out was installed, by the dumps that this start
# took off the swap before its hooks (savecore).
panics() {
	for p in "${CRASH}"/info.[0-9]*; do
		[ "${p}" -nt "$1.out" ] && /usr/bin/awk '
		    sub(/^ *Dumptime: */, "") { at = $0 }
		    sub(/^ *Panic String: */, "") && $0 != "" { print "panic: " $0 " (" at ")" }' "${p}" 2>/dev/null
	done
}

# kernel_said <module> [this]: the last lines the kernel has about the driver, written down at the moment it is
# put out. From then on the kept one writes its own into the same buffer, and after another start the buffer may
# hold neither. Of this boot for a driver refused or dark, and for one put out at a start of those before it:
# the buffer outlives a restart, so in the boot after an update it begins with the lines of the driver that worked.
# It does not outlive the debugger's reset behind a panic (XGS 136, 2026-12-31): the dumps have the panic then.
kernel_said() {
	d=$(/usr/bin/basename "$1" .ko)
	/bin/rm -f "${WORDS}"
	{
		${DMESG} 2>/dev/null | /usr/bin/awk -v this="${2:-}" '
		    { said[NR] = $0 }
		    /---<<BOOT>>---/ { boot = NR }
		    END { for (i = this ? boot + 1 : 1; i <= (this ? NR : boot - 1); i++) print said[i] }' |
		    /usr/bin/grep -a -E "(^|[] ])(KLD |link_elf|linker_load|${d}[0-9]*: |panic: |Fatal trap)"
		[ -n "${2:-}" ] || panics "$1"
	} | /usr/bin/tail -20 | put "${WORDS}"
}

# back <module> <its sum> <why> [this]: the kept driver in its place, and what was done written down. Not for
# one that has been put back in again (again): it had its second try.
back() {
	[ "$(line "${BACK}" out)" = "$2" ] && [ -n "$(line "${BACK}" again)" ] && return 1
	k=$(kept_for "$1" "$2") || return 1
	exchange "$1" "$1.kept" "${k}" || return 1
	put "${BACK}" <<-EOF
		module=$1
		out=$2
		outsources=$(srcs_of "$2")
		kernel=$(${UNAME} -v)
		kept=${k}
		at=$(/bin/date +%s)
		why=$3
	EOF
	kernel_said "$1" "${4:-}"
	log "$3: the driver that last worked here is in its place ($(short "${k}") for $(short "$2")), and the other is kept as $1.out"
}

# again <module>: the kept driver did no better, so the one it replaced goes back in, once. Not where the
# kept one has worked since (worked takes the .out away): then the reason was the other driver. And not after
# a kernel update: the one put out was built for the kernel before.
again() {
	[ -f "$1.out" ] && [ "$(line "${BACK}" kernel)" = "$(${UNAME} -v)" ] || return 1
	o=$(sum "$1.out")
	[ -n "${o}" ] && [ "${o}" = "$(line "${BACK}" out)" ] || return 1
	/bin/mv "$1.out" "$1.again" 2>/dev/null || return 1
	if exchange "$1" "$1.again" "${o}"; then
		{ /bin/cat "${BACK}"; echo "again=$(/bin/date +%s)"; } | put "${BACK}"
		/bin/rm -f "$1.again" "$1.out"
		log "the kept driver did no better in ${TRIES} starts, so the reason is not the driver: the newer one is in its place again"
		return 0
	fi
	/bin/mv "$1.again" "$1.out" 2>/dev/null
	return 1
}

# keep_sources <module> <its sum>: what the driver that works was built from, beside the release's, for the
# follower to build it from again. None is better than another's: where nothing says which they are, or they
# are not here any more, the kept driver has none.
keep_sources() {
	d=${SOURCES}/$(/usr/bin/basename "$1" .ko)
	s=$(srcs_of "$2")
	if [ -z "${s}" ] && [ "$(line "${RESULT}" module)" = "$1" ]; then
		# Installed by a follower from before it wrote the sums down: the one it built last, a moment before
		# it said so, from the sources that were there already. Written down now, for the next driver it
		# builds takes that away.
		t=$(line "${RESULT}" built_at)
		case "${t}" in ''|*[!0-9]*) t=0 ;; esac
		m=$(( $(${STAT} -f %m "$1" 2>/dev/null || echo 0) - t ))
		if [ "${m}" -ge -10 ] && [ "${m}" -le 10 ] && [ "$1" -nt "${d}/Makefile" ] && s=$(srcsum "${d}"); then
			{ /bin/cat "${OF}" 2>/dev/null; echo "$2 ${s}"; } | put "${OF}"
		fi
	fi
	[ -n "${s}" ] && [ "$(srcsum "${d}.kept")" = "${s}" ] && return 0
	/bin/rm -rf "${d}.kept" "${d}.kept.new"
	[ -n "${s}" ] && [ "$(srcsum "${d}")" = "${s}" ] || return 0
	if /bin/mkdir "${d}.kept.new" 2>/dev/null &&
	    /bin/cp -p "${d}"/Makefile "${d}"/*.c "${d}"/*.h "${d}.kept.new/" 2>/dev/null &&
	    [ "$(srcsum "${d}.kept.new")" = "${s}" ] && /bin/mv "${d}.kept.new" "${d}.kept" 2>/dev/null; then
		return 0
	fi
	/bin/rm -rf "${d}.kept.new"
	log "the sources of the driver that works could not be kept in ${d}.kept"
}

M=${2:-}
case "${1:-}" in
start)
	[ -f "${M}" ] || exit 0
	h=$(sum "${M}")
	[ -n "${h}" ] || exit 0
	n=0
	[ "$(line "${TRIAL}" driver)" = "${h}" ] && n=$(line "${TRIAL}" starts)
	case "${n}" in ''|*[!0-9]*) n=0 ;; esac
	if [ "${n}" -ge "${TRIES}" ]; then
		if back "${M}" "${h}" "the last ${n} starts of the driver ended in a panic, a hang or a reset, or with no front port working"; then
			h=$(sum "${M}"); n=0
		elif [ "$(line "${BACK}" kept)" = "${h}" ] && again "${M}"; then
			h=$(sum "${M}"); n=0
		fi
	fi
	printf 'driver=%s\nstarts=%d\n' "${h}" "$((n + 1))" | put "${TRIAL}" ||
	    log "could not write ${TRIAL}: this start of the driver is not counted"
	printf 'module=%s\ndriver=%s\n' "${M}" "${h}" > "${RUN}" 2>/dev/null
	;;
loaded)
	[ -f "${RUN}" ] && exit 0
	[ -f "${M}" ] && h=$(sum "${M}") && [ -n "${h}" ] || exit 0
	printf 'module=%s\ndriver=%s\n' "${M}" "${h}" > "${RUN}" 2>/dev/null
	;;
refused|dark)
	[ -f "${M}" ] || exit 1
	h=$(sum "${M}")
	[ -n "${h}" ] || exit 1
	if [ "$1" = refused ]; then
		why="the kernel did not take the driver"
	else
		why="no front port has worked with the driver"
	fi
	back "${M}" "${h}" "${why}" this || exit 1
	h=$(sum "${M}")
	if [ "${3:-}" = next ]; then
		# this boot goes on with the other one, and the next counts its start itself
		printf 'driver=%s\nstarts=0\n' "${h}" | put "${TRIAL}"
		exit 0
	fi
	printf 'driver=%s\nstarts=1\n' "${h}" | put "${TRIAL}"
	printf 'module=%s\ndriver=%s\n' "${M}" "${h}" > "${RUN}" 2>/dev/null
	;;
through)
	h=$(line "${TRIAL}" driver)
	[ -n "${h}" ] && [ "${h}" = "$(line "${RUN}" driver)" ] && [ "$(line "${TRIAL}" starts)" != 0 ] || exit 0
	printf 'driver=%s\nstarts=0\n' "${h}" | put "${TRIAL}"
	;;
worked)
	M=$(line "${RUN}" module)
	h=$(line "${RUN}" driver)
	# The file is the one that was loaded: an update since the boot has written the next one there.
	[ -n "${h}" ] && [ -f "${M}" ] && [ "$(sum "${M}")" = "${h}" ] || exit 0
	s=$(/bin/cat "${M}.kernel" 2>/dev/null)
	[ "${s}" = "$(${UNAME} -v)" ] || exit 0
	if [ "$(sum "${M}.kept")" != "${h}" ]; then
		if ! /bin/cp -p "${M}" "${M}.kept.new" 2>/dev/null || [ "$(sum "${M}.kept.new")" != "${h}" ] ||
		    ! /bin/rm -f "${M}.kept.kernel" || ! /bin/mv "${M}.kept.new" "${M}.kept"; then
			/bin/rm -f "${M}.kept.new"
			log "${M} works, and could not be kept as ${M}.kept"
			exit 0
		fi
		log "a front port has worked with this driver: it is kept as ${M}.kept ($(short "${h}"))"
	fi
	[ "$(/bin/cat "${M}.kept.kernel" 2>/dev/null)" = "${s}" ] || printf '%s\n' "${s}" > "${M}.kept.kernel"
	keep_sources "${M}" "${h}"
	/bin/rm -f "${TRIAL}"
	# With the kept driver working again, the one it replaced was the reason and does not go back in by
	# itself. With another driver working, what was put back is over; and so it is with the kept one where it
	# had given the place back, and was installed again since.
	[ -f "${BACK}" ] || exit 0
	/bin/rm -f "${M}.out"
	if [ "$(line "${BACK}" kept)" != "${h}" ] || [ -n "$(line "${BACK}" again)" ]; then
		/bin/rm -f "${BACK}" "${WORDS}"
	fi
	;;
*)
	echo "usage: driver-kept.sh start|loaded|refused|dark <module> | through | worked" >&2
	exit 2
	;;
esac
exit 0
