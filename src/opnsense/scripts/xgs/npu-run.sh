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
# Run one command on the coprocessor's own Linux and print its output - for the other plugins
# (os-linkhealth's port identify) and for the scripts here that need it.
#
#   npu-run.sh <seconds> <command>
#
# THE TRANSPORT. The coprocessor's sshd over the PCIe management link (scripts/npuctl/mgmt-link.sh),
# when the link is up and its ssh answers - the XGS 136's mvmgmt0, and the XGS 3300's oxmgmt0 since
# 2026-10-23. Otherwise its root console, the host's UART at I/O port 0x3e8 (console-dev.sh: /dev/cuau2
# on the XGS 136 r1 and the XGS 3300): logged in only if the console asks,
# the command sent between two markers that are each written in two quoted halves (the console
# echoes the command line, and the echo must not match), the output cut out between them, logged out
# again if this logged in. <seconds> is how long the console is read for at most, so it has to cover the
# command: a command that has to outlast it is started in the background on the coprocessor. The session
# ends once the end marker has come (since 2026-11-06), and holds the console no longer than its command
# takes and some seven seconds - <seconds> and nine and a half at most when the marker does not come.
#
# ONE AT A TIME on the console. A second caller waits for the first, up to a few seconds
# (NPU_RUN_WAIT, 5), and then gives up with exit 75; the start hook's switch-jumbo.sh, which reads the
# console at boot, holds the same lock for all of its console work. The watch over the coprocessor's
# Linux (feeder.py) goes first: THE WATCH FIRST below. Exit 0 with the output, 69 when the console
# showed no Linux prompt, 1 on another transport that did not answer, 64 on a usage error.

LIB=/usr/local/opnsense/scripts
LOCK=/var/run/xgs-npu-console.lock
URGENT=/var/run/xgs-npu-console.urgent
TMP=/var/run/xgs-npu-run.$$
REFUSED=/var/run/xgs-npu-console.refused
MVSW=/persistent/os-xgs-npu/mvsw	# the switch tool, on the coprocessor (switch-jumbo.sh)

case ${1:-} in
''|*[!0-9]*) echo "usage: npu-run.sh <seconds> <command>" >&2; echo "npu-run.sh, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)" >&2; exit 64 ;;
esac
SECS=$1
CMD=${2:-}
[ -n "${CMD}" ] || { echo "usage: npu-run.sh <seconds> <command>" >&2; echo "npu-run.sh, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)" >&2; exit 64; }
case ${NPU_RUN_WAIT:-5} in
''|*[!0-9]*) WAIT=5 ;;
*) WAIT=${NPU_RUN_WAIT:-5} ;;
esac

FAMILY=$(/bin/sh ${LIB}/xgs/board.sh 2>/dev/null | /usr/bin/awk '{print $2}')
case ${FAMILY} in
armada|octeontx) ;;
*) echo "not an XGS appliance this project knows" >&2; exit 1 ;;
esac

# A coprocessor the driver has taken as gone (#768) is left to the recovery, recover.sh, which says
# so with NPU_RUN_RECOVER. Its handshake reads "completed" from before, so its console may be its
# boot firmware's by now; and the callers that ask every minute held the console's lock when the
# recovery came to ask it to reboot, on 2026-10-26, and it was refused.
case ${FAMILY} in
octeontx) GONE=dev.octep.0.gone ;;
armada) GONE=dev.npuep.0.gone ;;
esac
if [ "$(/sbin/sysctl -n ${GONE} 2>/dev/null)" = 1 ] && [ -z "${NPU_RUN_RECOVER:-}" ]; then
	echo "the driver has taken the coprocessor as gone; it is left to the recovery" >&2
	exit 1
fi

# The link first, on both families since 2026-10-23 (the XGS 3300's oxmgmt0) - but not while it is
# the link being set up that asks (mgmt-link.sh coprocessor and trust, NPU_RUN_NO_LINK), nor in this
# script's second run under the console's lock below (NPU_RUN_LOCKED): the first run tried the link a
# moment before, and trying it again held the console for nothing, as long as ssh waits for a link or
# an sshd that does not answer (the second XGS 3300, 2026-11-04: an 8 s look held it 21.5 and 22.4 s,
# a 4 s ask that skips the link 11 s).
if [ -z "${NPU_RUN_NO_LINK:-}" ] && [ -z "${NPU_RUN_LOCKED:-}" ] && [ -x ${LIB}/npuctl/mgmt-link.sh ] &&
    /usr/bin/timeout 10 /bin/sh ${LIB}/npuctl/mgmt-link.sh ssh true > /dev/null 2>&1; then
	# Said on stderr to feeder.py, which asks (NPU_RUN_SAY_LINK): a look answered over the link's ssh is
	# what its watch over a stopped userland weighs - ssh working, and then not. Not to the other
	# callers, which show the last thing said on stderr as their reason when nothing answers.
	[ -n "${NPU_RUN_SAY_LINK:-}" ] && echo "over the link" >&2
	exec /usr/bin/timeout $(( SECS + 10 )) /bin/sh ${LIB}/npuctl/mgmt-link.sh ssh "${CMD}"
fi

# The console, which is also the coprocessor's boot firmware's: its menus take what is typed as
# choices, and a keystroke can stop its countdown. So it is used only once the driver has seen this
# boot's coprocessor come up - the 3300's handshake completed; the 136's network agent with a port up, or
# there and refusing each (nwa.failures) or silent for thirty seconds (nwa.silent), for which nwa.ready
# stays 0 (#1503) - and only while it shows a Linux prompt (#559).
case ${FAMILY} in
octeontx)
	case "$(/sbin/sysctl -n dev.octep.0.sdp.hs_state 2>/dev/null)" in
	completed*) ;;
	*) echo "the coprocessor has not come up on this boot; its console is left alone" >&2; exit 1 ;;
	esac
	;;
armada)
	nwa() { /sbin/sysctl -n "dev.npuep.0.nwa.$1" 2>/dev/null; }
	case "$(nwa ready):$(nwa silent):$(nwa failures)" in
	1:*|0:1:*|0:0:[1-9]*) ;;
	*) echo "the coprocessor has not come up on this boot; its console is left alone" >&2; exit 1 ;;
	esac
	;;
esac

# THE WATCH FIRST. feeder.py asks the console with NPU_RUN_URGENT when the management link has gone
# silent: its answer has to come before the coprocessor's own watchdog resets it, about 55 s after its
# feeder stopped (#768), at the very time every other reader falls back to the console too. It marks
# URGENT first, and while the mark is fresh every other caller gives the console up at once with 75 -
# before it queues for the lock, and again once it has it, for one that had queued before the mark -
# so that the watch waits for no more than the session already under way (#1002, #1012). Not the
# recovery (NPU_RUN_RECOVER): the watch has decided by then, and a mark left by a feeder.py that
# ended while it asked must not hold it back.
wanted() {
	[ -z "${NPU_RUN_URGENT:-}" ] && [ -z "${NPU_RUN_RECOVER:-}" ] || return 1
	m=$(/usr/bin/stat -f %m "${URGENT}" 2>/dev/null) || return 1
	# younger than a minute, and not from the future: with the clock stepped back - as it can be at
	# boot - a mark left behind refused every caller until the clock caught up with it
	d=$(( $(/bin/date +%s) - m ))
	[ "${d}" -ge 0 ] && [ "${d}" -lt 60 ]
}

# Called again under lockf, which holds the lock for the whole session. The console's logger
# (console_log.py) holds the port under the same lock: asked to stand aside for this session, it lets
# go within half a second.
#
# And let back in here, after lockf, however that run ended - as switch-jumbo.sh does it. Until
# 2026-11-06 lockf replaced this shell, and a run that ended before its trap was set left the pause
# behind: the coprocessor taken as gone while this caller tried the link or queued, its handshake no
# longer complete, lockf's own wait run out. The logger then stood aside for up to five minutes, and
# what the coprocessor printed went unread - which, for one taken as gone, is its going down and its
# next boot, whose wait for the host is what the recovery looks for in that log on the XGS 3300
# (recover.sh).
if [ -z "${NPU_RUN_LOCKED:-}" ]; then
	wanted && { echo "the console is kept for the watch over the coprocessor" >&2; exit 75; }
	/usr/bin/touch /var/run/xgs-console-log.pause
	NPU_RUN_LOCKED=1 /usr/bin/lockf -k -t "${WAIT}" "${LOCK}" /bin/sh "$0" "$@"
	rc=$?
	rm -f /var/run/xgs-console-log.pause
	exit ${rc}
fi
if wanted; then
	# refused once it has the lock, for a caller that queued before the mark: the logger let back in,
	# as at the end of every session - the trap that does it is not set yet, and the logger stood aside
	# until another session's end, or five minutes
	rm -f /var/run/xgs-console-log.pause
	echo "the console is kept for the watch over the coprocessor" >&2
	exit 75
fi
# The console's device, by its address: the host's UART at I/O port 0x3e8 as console-dev.sh finds it
# among the kernel's devices - uart2 on the XGS 136 r1 and the XGS 3300, another unit where the
# chipset's own UARTs are numbered first (an XGS 107, the XGS 136 r2 of #601). BY says how: 0 at that
# address; 1 nothing known of this host's UARTs, or console-dev.sh's knob at 0, and /dev/cuau2 as
# before; 2 no UART at that address, and /dev/cuau2 all the same - which is then not the console's
# port, and is refused before anything opens it (NOT THE CONSOLE'S PORT, below). Exit 0 is also for the
# same port at 0x2f8, an XGS 116's in some of its starts, known by its ACPI name: AT names it then, and a
# session that finds no prompt there says where it looked, and says nothing of the coprocessor.
FOUND=$(/bin/sh ${LIB}/xgs/console-dev.sh -v 2>/dev/null)
BY=$?
DEV=$(printf '%s\n' "${FOUND}" | sed -n 1p)
case ${BY} in
0|1|2) [ -n "${DEV}" ] || { DEV=/dev/cuau2; BY=1; } ;;
*) DEV=/dev/cuau2; BY=1 ;;
esac
AT=$(printf '%s\n' "${FOUND}" | sed -n '2s/, the port that is at 0x3e8 in other starts.*//p')
# NOT THE CONSOLE'S PORT. No UART is at I/O port 0x3e8, and DEV is /dev/cuau2 only for want of one:
# whatever that unit is on this board - an XGS 136 r2's uart2 is the chipset's own UART, memory-mapped
# at 0xfedc9000 (#601) - the carriage return, root and the command typed into it would go to a port
# with no coprocessor on it, and a UART that brings no interrupt for want of one would be detached
# and attached again at every look: #601's log has that 9 times, 11 to 25 s apart, about the spacing
# of feeder.py's looks. Refused before DEV is opened, with exit 1, which feeder.py takes as saying
# nothing of the coprocessor; counted in REFUSED, this boot's since /var/run is emptied at boot; and
# said once a boot in the XGS section's log (xgs-console), with what console-dev.sh found. Its knob
# (kenv xgs.console.by_address=0) gives /dev/cuau2 as before, for a board where that is wanted.
if [ ${BY} = 2 ]; then
	rm -f /var/run/xgs-console-log.pause
	n=$(cat "${REFUSED}" 2>/dev/null)
	case ${n} in
	''|*[!0-9]*) n=0 ;;
	esac
	n=$((n + 1))
	echo ${n} > "${REFUSED}"
	why=$(printf '%s\n' "${FOUND}" | sed -n 2p)
	[ ${n} = 1 ] && /usr/bin/logger -t xgs-console -p daemon.notice \
	    "the coprocessor's console is not used: ${why} (said once a boot; ${REFUSED} counts them)"
	echo "the coprocessor's console is not used, nothing was opened: ${why}" >&2
	exit 1
fi
# (the refusals below let the logger back in as well, before the trap that would is set)
[ -c "${DEV}" ] || { rm -f /var/run/xgs-console-log.pause; echo "no ${DEV}" >&2; exit 1; }
/bin/pgrep -f "cat ${DEV}" > /dev/null 2>&1 &&
    { rm -f /var/run/xgs-console-log.pause; echo "another reader holds ${DEV}" >&2; exit 75; }

# Read as bytes. A NUL among what the coprocessor printed made grep call all of it a binary file, and in the UTF-8
# locale of cron and configd tr ended at a byte that is no character: the prompt was there and was not seen. The
# consoles' logs of an XGS 136 and an XGS 3300 have both (#1534).
export LC_ALL=C
clean() { tr -d '\r\000' < "${TMP}" | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g'; }
# What the coprocessor printed while this held its console goes into the console's log, not away
# with TMP - before the logger is let back in, so the two do not interleave. On 2026-10-31 the log
# kept the first line of a kernel oops on the coprocessor and nothing after it (#819). Asked twice,
# both reads: the first, kept in FIRST while the second takes TMP over, is what a console found
# without a prompt - and a quiesce - rests on.
FIRST=
ended() {
	[ -n "${FIRST}" ] && { cat "${TMP}" >> "${FIRST}" 2>/dev/null; mv -f "${FIRST}" "${TMP}"; }
	[ -s "${TMP}" ] && /usr/local/bin/python3 ${LIB}/xgs/console_log.py keep "${TMP}" npu-run.sh > /dev/null 2>&1
	rm -f "${TMP}" "${TMP}.0" /var/run/xgs-console-log.pause
}
trap ended EXIT

UNIT=${DEV##*/cuau}
# The host's UART's interrupts so far: a byte written to it is followed by at least one. For the UART
# found by its address (BY 0) its name is looked for among every name on its interrupt's line, whose
# total is the second last word: a line it shares reads "irq3: uart2 uart3", and where the console is
# not uart2 it may share one with the chipset's own UART. Otherwise as before: the word after the
# line's first name, the total only for a UART alone on its line - uart2, where this has run. On a
# shared line it reads the next name, or nothing, neither of which moves, and every byte written
# would read as a lost interrupt.
irqs() {
	if [ ${BY} = 0 ]; then
		/usr/bin/vmstat -i 2>/dev/null | /usr/bin/awk -v u="uart${UNIT}" '
		    {for (i = 2; i < NF - 1; i++) if ($i == u || $i == u "+") {print $(NF - 1); exit}}'
	else
		/usr/bin/vmstat -i 2>/dev/null | /usr/bin/awk -v u="uart${UNIT}" '$2 == u {print $3}'
	fi
}
# Three Ctrl-C, within half a second: the console drops one now and then while a program prints. At a prompt
# they do nothing.
interrupt() {
	printf '\003' > "${DEV}"; sleep 0.2
	printf '\003' > "${DEV}"; sleep 0.2
	printf '\003' > "${DEV}"
}
# A fresh read of the console, and a carriage return for it to answer - with "interrupt", those Ctrl-C a
# second before the carriage return (the second ask, below).
listen() {
	stty -f "${DEV}.init" speed 115200 raw -echo > /dev/null 2>&1
	stty -f "${DEV}" speed 115200 raw -echo > /dev/null 2>&1
	# Twelve seconds more than the command has: what comes before it and after it takes up to nine, with a login
	# that asks for a password, and this stops the reader when it is done. It was six until 2026-12-30, and in such
	# a session the reader had ended when the prompt behind the last Ctrl-C was looked for (below): never seen, so
	# the switch's bus was not given back (#1534).
	/usr/bin/timeout $(( SECS + 12 )) cat "${DEV}" > "${TMP}" 2>/dev/null &
	rd=$!
	n0=$(irqs)
	sleep 1
	[ -n "${1:-}" ] && { interrupt; sleep 1; }
	printf '\r' > "${DEV}"; sleep 1
}
listen
if [ "$(irqs)" = "${n0}" ]; then
	# Written, and not one interrupt: the host's UART has lost its interrupt, and sends nothing more
	# until it is attached again - the first XGS 3300's for a whole boot on 2026-10-26, which left
	# the coprocessor's console unreachable (#768). Detached and attached by its ACPI handle: nothing
	# is sent to the coprocessor by it.
	kill ${rd} 2> /dev/null; wait
	where=$(/sbin/sysctl -n "dev.uart.${UNIT}.%location" 2>/dev/null | sed -n 's/.*handle=\([^ ]*\).*/\1/p')
	if [ -n "${where}" ] && /usr/sbin/devctl detach "uart${UNIT}" > /dev/null 2>&1 &&
	    /usr/sbin/devctl attach "${where}" > /dev/null 2>&1 && sleep 1 && [ -c "${DEV}" ]; then
		echo "the host's UART for the console had stopped interrupting; it was attached again" >&2
		listen
	else
		echo "the host's UART for the console has stopped interrupting, and could not be attached again" >&2
		exit 1
	fi
fi
# Its last line has to be Linux's login prompt or the root shell's '#'; anything else gets nothing more.
prompt() { clean | grep -v '^[[:space:]]*$' | tail -1 | grep -q -E 'login:[[:space:]]*$|#[[:space:]]*$'; }
if ! prompt && [ -n "${NPU_RUN_TWICE:-}" ]; then
	# Asked for by feeder.py, which takes a console that shows no prompt for a Linux that has stopped:
	# asked once more on a fresh read, a few seconds on - a login that was asking for a password, or a
	# getty slow to answer, prompts by then; a Linux that has stopped does not. A Ctrl-C a second before
	# that carriage return: a shell left in a continuation prompt - one quote of a command line lost on
	# a console that drops characters - or running a command in the foreground prompts after it, where
	# a carriage return alone left it as it was; a stopped one prompts after neither. To the boot
	# firmware, whose countdown any key stops, it is one key more like the carriage return, and the
	# console is used only once this boot's Linux has come up (a review of the watch, 2026-11-04). It was one
	# Ctrl-C until 2026-12-29, and one of seven was lost beside a program that printed (an XGS 3300, #1534).
	kill ${rd} 2> /dev/null; wait
	FIRST=${TMP}.0
	cat "${TMP}" > "${FIRST}" 2>/dev/null
	sleep 3
	listen interrupt
fi
if ! prompt; then
	kill ${rd} 2> /dev/null; wait
	echo "the coprocessor's console shows no Linux prompt; nothing was sent${AT:+ (${AT})}" >&2
	[ -z "${AT}" ] || exit 1
	exit 69
fi
in=0
if clean | grep -q 'login:'; then
	printf 'root\r' > "${DEV}"; sleep 2
	clean | grep -q 'assword' && { printf '\r' > "${DEV}"; sleep 2; }
	in=1
fi
# The command in braces, on lines of its own: a command of more than one line - portcheck.py's, which
# starts and ends with a newline - left a lone '; echo END' line until 2026-11-22, a syntax error, so
# the end marker never came (an XGS 87's support bundle). In braces, the shell reads all of it before
# running any, so the console's echo of its later lines does not come between the markers.
printf 'echo "---NPU""BEGIN---"; {\r%s\r}; echo "---NPU""END---"\r' "${CMD}" > "${DEV}"
# Read for <seconds> at most, and no longer than it takes the end marker to come. Until 2026-11-06 the
# whole <seconds> were slept however soon the command answered, and the reader waited for after them: every
# session held the console its seconds and some seven more, and coprocessor.py's 60 and 90 held it
# longer than the watch over the coprocessor waits for a session under way (feeder.py's URGENT_WAIT,
# 30 s). A command that does not answer is read for all of them, and for two seconds after what is typed then:
# nothing typed comes later than it did, to a coprocessor that may be restarting into its boot firmware by then
# (recover.sh's reboot).
t=0
while [ ${t} -lt ${SECS} ] && ! clean | grep -q '^---NPUEND---'; do
	sleep 1
	t=$((t + 1))
done
# A session that had no end marker types Ctrl-C before it leaves: a '}' or a quote that the console dropped
# leaves the shell in its continuation prompt, where 'exit' would be one more line of the open command, and a
# command that still runs holds the console; every later session finds no prompt. Until 2026-12-29
# only a session that had logged in did this: one that found a root shell there left its command running, and
# the console was held until feeder.py's second ask (an XGS 3300, #1534). The recovery's command restarts the
# coprocessor, and the console may be its boot firmware's by then: there it is one, with the logout, as before.
#
# A command that was still running then - its begin marker had come - is ended by it. A program of the
# coprocessor's own can have a turn on the switch's bus at that moment, and nobody there gives it back: once in
# five such runs on that XGS 3300 the network agent answered the host no more (#1534). So the switch tool gives
# it back, where it is there: a look of ten seconds, in the background, so that the console is let go. Asked for
# at the shell's prompt alone, a second later.
if ! clean | grep -q '^---NPUEND---'; then
	if [ -n "${NPU_RUN_RECOVER:-}" ]; then
		[ ${in} = 1 ] && printf '\003' > "${DEV}"
	else
		interrupt
		if clean | grep -q '^---NPUBEGIN---'; then
			sleep 1
			prompt && printf 'setsid %s 0 2 turns mend > /dev/null 2>&1 < /dev/null &\r' "${MVSW}" > "${DEV}"
		fi
	fi
fi
[ ${in} = 1 ] && printf 'exit\r' > "${DEV}"
if clean | grep -q '^---NPUEND---'; then
	# answered: a second for the logout's own lines if this logged in
	[ ${in} = 1 ] && sleep 1
else
	sleep 2
fi
kill ${rd} 2> /dev/null
wait
OUT=$(clean | awk '/^---NPUBEGIN---/ {on=1; seen=1; next} /^---NPUEND---/ {on=0; done=1} on; END {exit !done}')
rc=$?
[ -n "${OUT}" ] && echo "${OUT}"
[ ${rc} = 0 ] || { echo "the coprocessor's console did not answer within ${SECS}s" >&2; exit 1; }
exit 0
