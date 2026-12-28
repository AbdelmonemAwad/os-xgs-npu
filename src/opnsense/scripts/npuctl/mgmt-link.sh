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
# The management link to the coprocessor: a point-to-point Ethernet over PCIe with a fixed
# link-local pair, 169.254.254.1 at this host and 169.254.254.2 at the coprocessor, whose own end is
# mvmgmt0 on both families. This host's end is mvmgmt0 on the XGS 136 (ARMADA), up from the
# driver's load, and oxmgmt0 on the XGS 3300 (OCTEON TX), made at the driver's load and down until
# the link is started once the coprocessor is ready (dev.octep.0.mgmt_start). Measured on the XGS 136 (issue
# 374) and on the XGS 3300 (2026-10-23): the host reaches the coprocessor at once, the coprocessor
# reaches the host only once a rule admits it; the coprocessor runs sshd on both, so the link is
# the fast channel to everything that used to go over the 115200 console.
#
#   mgmt-link.sh assign        make the link an OPNsense interface, NPUMGMT, with its address, and
#                              reload what that touches - idempotent, the installer runs it
#   mgmt-link.sh early         the ARMADA (the XGS 136), from its early boot hook 31-xgs-mgmt-link:
#                              the same assignment, only where the link is there and nothing carries
#                              it, written before OPNsense configures its interfaces - which then
#                              gives the link its address and its rules itself, so nothing is reloaded
#   mgmt-link.sh start         the XGS 3300: start the link, waiting for the coprocessor to be ready
#   mgmt-link.sh coprocessor   give the coprocessor its address over the console, again until it
#                              answers over the link - at every boot, from the plugin's bootup hook,
#                              and after a recovery, because its root filesystem forgets; on the
#                              XGS 3300 the link is started and assigned here first
#   mgmt-link.sh trust         put this host's key on the coprocessor: its authorized_keys is on a
#                              read-only root, so the vendor's own remount script opens it for the
#                              one appended line and closes it again; `coprocessor` runs it at boot
#                              when the link's ssh is refused
#   mgmt-link.sh status        the link, the addresses, the rule, the ssh - what works right now
#   mgmt-link.sh ping ADDRESS [COUNT]
#                              a ping sent by the coprocessor, over the link - XGS: Coprocessor Ping
#   mgmt-link.sh ssh [cmd]     a shell, or one command, on the coprocessor over the link
#
# Every path is quiet about a machine without the link.
set -u

: ${HOST_ADDR:=169.254.254.1}
: ${NPU_ADDR:=169.254.254.2}
: ${PREFIX_LEN:=30}
: ${CONSOLE:=}
: ${KEY:=/root/npu/id_ed25519_npu}
: ${PHP:=/usr/local/bin/php}
: ${ASSIGN:=/usr/local/opnsense/scripts/npuctl/mgmt-link.php}
: ${NPU_RUN:=/usr/local/opnsense/scripts/xgs/npu-run.sh}
: ${START_WAIT:=300}
: ${TELL_WAIT:=30}

FAMILY=$(/bin/sh /usr/local/opnsense/scripts/xgs/board.sh 2>/dev/null | /usr/bin/awk '{print $2}')
case "${FAMILY}" in
octeontx) LINK=oxmgmt0 ;;
*) LINK=mvmgmt0 ;;
esac

log() { /usr/bin/logger -t npuctl -p daemon.notice "mgmt-link: $*"; echo "$*"; }
# The early hook's lines, on the console with their tag as 06-npuctl's and 07-npuep's are: before
# syslog-ng runs, a logger line reaches no log (#1045).
say() { /usr/bin/logger -t npuctl -p daemon.notice "mgmt-link: $*"; echo "mgmt-link: $*"; }

have_link() { /sbin/ifconfig "${LINK}" > /dev/null 2>&1; }

# THE OWNER'S CHOICE KEPT (#1072, since 2026-11-21). NPUMGMT is assigned once; an owner who then
# removes it in Interfaces: Assignments has it removed, and no boot, install or recovery assigns it
# again. What this script last saw is in config.xml (`mgmt-link.php state` and `mark`): "assigned
# <key>" once it assigned the link or found it assigned, "removed <when>" once an assignment it had
# seen was gone - in config.xml so that a factory reset or a restored configuration brings its own
# answer and is not taken for a removal. An owner who assigns the link again in Interfaces:
# Assignments has it back as this script makes it - enabled, with its address - since the page adds
# an interface disabled and without one. Until 2026-11-21 nothing was recorded, so an assignment
# removed before then is made once more, and kept track of from then on.
state_now() { "${PHP}" "${ASSIGN}" state 2>/dev/null || echo unreadable; }
record() { "${PHP}" "${ASSIGN}" mark "$1" > /dev/null 2>&1 || true; }
# 0 when its owner removed NPUMGMT; $1 is what `mgmt-link.php show` printed
owner_removed() {
	_st=$(state_now)
	case "$1" in
	[a-z]*" "*)
		case "${_st}" in
		removed*)
			# assigned again by its owner: made as this script makes it, once
			"${PHP}" "${ASSIGN}" assign "${HOST_ADDR}" "${PREFIX_LEN}" "${LINK}" > /dev/null 2>&1 || true
			say "NPUMGMT assigned again by its owner: ${LINK} is interface ${1%% *}, enabled, ${HOST_ADDR}/${PREFIX_LEN}"
			;;
		esac
		[ "${_st}" = "assigned ${1%% *}" ] || record "assigned ${1%% *}"
		return 1
		;;
	none)
		;;
	*)
		# `show` could not be read: a removal recorded still holds, and nothing is recorded
		case "${_st}" in removed*) return 0 ;; esac
		return 1
		;;
	esac
	case "${_st}" in
	removed*) return 0 ;;
	assigned*)
		record "removed $(/bin/date -u '+%Y-%m-%d %H:%M UTC')"
		say "NPUMGMT, the interface of ${LINK}, was removed by its owner: it is not assigned again, and the coprocessor is reached over its console; assigning ${LINK} in Interfaces: Assignments brings it back"
		return 0
		;;
	esac
	return 1
}

# The coprocessor's console, for the two commands that tell the coprocessor something over it: the
# host's UART at I/O port 0x3e8 as scripts/xgs/console-dev.sh finds it - /dev/cuau2 on the XGS 136 r1
# and the XGS 3300, another unit where the chipset's own UARTs are numbered first (#601) - unless
# CONSOLE names one. Found for those two alone: ssh, which every reader of the coprocessor runs
# through npu-run.sh, needs no console. Fails (1, said in the log) where console-dev.sh exits 2 - no
# UART at 0x3e8, and /dev/cuau2 only for want of one - as npu-run.sh refuses that port: the
# coprocessor is then told nothing over it.
console_dev() {
	[ -n "${CONSOLE}" ] && return 0
	CONSOLE=$(/bin/sh /usr/local/opnsense/scripts/xgs/console-dev.sh 2>/dev/null)
	if [ $? = 2 ]; then
		log "no UART at I/O port 0x3e8 - ${CONSOLE:-/dev/cuau2} is not the coprocessor's console"
		CONSOLE=
		return 1
	fi
	[ -n "${CONSOLE}" ] || CONSOLE=/dev/cuau2
}

# One command on the coprocessor's shell before the link carries ssh, through npu-run.sh on both
# families, never blind: the console is also the boot firmware's menu (#559) and other readers
# share it - feeder.py's looks, health, the transceivers, PoE - so it takes the console's lock, sends
# only to a Linux prompt, and is refused (exit 75) while the console is busy. NPU_RUN_NO_LINK: it is
# the link being set up. <seconds> is how long npu-run.sh reads the console, and holds it, for the
# command. The XGS 136's went blind until 2026-11-04, written straight to the console without its
# lock: after a recovery its login was typed into feeder.py's own session there, the address was
# never set, and the link stayed down until it was told by hand (#1010). [wait]: how long to wait for
# the console's lock, npu-run.sh's 5 s unless given.
tell_once() {
	NPU_RUN_NO_LINK=1 NPU_RUN_WAIT="${3:-5}" /bin/sh "${NPU_RUN}" "${2:-15}" "$1" > /dev/null 2>&1
}

# The same, asked again while the console is busy or shows no prompt. The coprocessor restarts with
# the host, and its console prints its own start with no prompt for a while after the link is up -
# six tries in 40 s were all refused at a boot on 2026-10-23, and the coprocessor's end stayed without
# an address - so it is asked for about START_WAIT seconds: a try that is refused takes 13 s or more
# with its wait, and the tries are counted rather than timed, so that a step of the clock at boot
# cuts them short no more than it stretches them. Each try waits up to TELL_WAIT seconds for the
# console's lock, as the boot's tells of the address do (#1018): `trust`, the one caller, runs when
# the link's ssh is refused, and every look of feeder.py then goes over the console too, some 13 s
# of every 20. Until 2026-11-06 a try here waited npu-run.sh's 5 s, and one refused behind a look
# slept 10 s more and could come back to the next. A console held past TELL_WAIT at every try - by
# a longer reader than a look - stretches the tries to some 16 minutes, and they still end.
on_coprocessor() {
	tries=$(( START_WAIT / 13 + 1 ))
	while [ "${tries}" -gt 0 ]; do
		tell_once "$1" "${2:-15}" "${TELL_WAIT}" && return 0
		tries=$((tries - 1))
		[ "${tries}" -gt 0 ] && sleep 10
	done
	log "the coprocessor's console showed no prompt for about ${START_WAIT} s - nothing was sent over it"
	return 1
}

# The XGS 3300's end carries nothing until the link is started, and the driver refuses to start it
# before the coprocessor says it is ready - which at boot can be a minute after this is asked.
start_link() {
	[ "${FAMILY}" = octeontx ] || return 0
	[ "$(/sbin/sysctl -n dev.octep.0.mgmt_up 2>/dev/null)" = 1 ] && return 0
	waited=0
	while [ "${waited}" -lt "${START_WAIT}" ]; do
		/sbin/sysctl -q dev.octep.0.mgmt_start=1 > /dev/null 2>&1
		if [ "$(/sbin/sysctl -n dev.octep.0.mgmt_up 2>/dev/null)" = 1 ]; then
			log "${LINK} started, ${waited} s after it was first asked"
			return 0
		fi
		sleep 5
		waited=$((waited + 5))
	done
	log "the coprocessor's management link would not start in ${START_WAIT} s - its console stays the way in"
	return 1
}

# The assignment, made if there is none, and its address put on the link: on the XGS 3300 the link
# comes up after OPNsense has configured its interfaces at boot, so it is configured again once up.
# 2 when its owner removed NPUMGMT (THE OWNER'S CHOICE KEPT): nothing assigned, nothing reconfigured.
assign_link() {
	[ -x "${PHP}" ] || { log "no php - cannot write the assignment"; return 1; }
	SHOWN=$("${PHP}" "${ASSIGN}" show "${LINK}" 2>/dev/null) || SHOWN=
	owner_removed "${SHOWN}" && return 2
	case "${SHOWN}" in
	none|[a-z]*" "*) ;;
	*) log "the assignment of ${LINK} could not be read - nothing written"; return 1 ;;
	esac
	KEYNAME=${SHOWN%% *}
	if [ "${KEYNAME}" = none ] || [ -z "${KEYNAME}" ]; then
		KEYNAME=$("${PHP}" "${ASSIGN}" assign "${HOST_ADDR}" "${PREFIX_LEN}" "${LINK}") ||
		    { log "the assignment failed: ${KEYNAME}"; return 1; }
		record "assigned ${KEYNAME}"
		log "${LINK} is interface ${KEYNAME} (NPUMGMT), ${HOST_ADDR}/${PREFIX_LEN}"
		/usr/local/sbin/configctl filter reload > /dev/null 2>&1 || true
	fi
	/usr/local/sbin/configctl interface reconfigure "${KEYNAME}" > /dev/null 2>&1 || true
	/sbin/ifconfig "${LINK}" up 2>/dev/null || true
	return 0
}

case "${1:-status}" in
assign)
	have_link || { log "no ${LINK} on this machine - nothing to assign"; exit 0; }
	[ -x "${PHP}" ] || { log "no php - cannot write the assignment"; exit 1; }
	SHOWN=$("${PHP}" "${ASSIGN}" show "${LINK}" 2>/dev/null) || SHOWN=
	owner_removed "${SHOWN}" && exit 0
	case "${SHOWN}" in
	none|[a-z]*" "*) ;;
	*) log "the assignment of ${LINK} could not be read - nothing written"; exit 1 ;;
	esac
	KEYNAME=$("${PHP}" "${ASSIGN}" assign "${HOST_ADDR}" "${PREFIX_LEN}" "${LINK}") || { log "the assignment failed: ${KEYNAME}"; exit 1; }
	record "assigned ${KEYNAME}"
	log "${LINK} is interface ${KEYNAME} (NPUMGMT), ${HOST_ADDR}/${PREFIX_LEN}"
	/usr/local/sbin/configctl interface reconfigure "${KEYNAME}" > /dev/null 2>&1 || true
	/usr/local/sbin/configctl filter reload > /dev/null 2>&1 || true
	/sbin/ifconfig "${LINK}" up 2>/dev/null || true
	log "interface reconfigured and the ruleset reloaded; run: mgmt-link.sh coprocessor"
	;;
early)
	# The ARMADA's link assigned at a boot that has it and no assignment, from the early hook
	# 31-xgs-mgmt-link, which says why there and then (the review's A4). Only the configuration is
	# written: rc.bootup reads it next, gives the link its address and loads the rules that admit the
	# coprocessor, as for any interface, so nothing is reconfigured or reloaded here. Written only on
	# a plain "none" from `show` - an interface key and its line is an assignment, kept as it is, and
	# any other answer writes nothing - and said only once `show` finds what was written. Never on the
	# XGS 3300: its link is down until its coprocessor is ready, and `coprocessor` assigns it once it
	# has started.
	[ "${FAMILY}" = armada ] || exit 0
	have_link || exit 0
	[ -x "${PHP}" ] || exit 0
	SHOWN=$("${PHP}" "${ASSIGN}" show "${LINK}" 2>/dev/null) || SHOWN=
	owner_removed "${SHOWN}" && exit 0
	case "${SHOWN}" in
	none)
		;;
	[a-z]*" "*)
		exit 0
		;;
	*)
		say "the assignment of ${LINK} could not be read - nothing written"
		exit 0
		;;
	esac
	KEYNAME=$("${PHP}" "${ASSIGN}" assign "${HOST_ADDR}" "${PREFIX_LEN}" "${LINK}")
	SHOWN=$("${PHP}" "${ASSIGN}" show "${LINK}" 2>/dev/null) || SHOWN=
	case "${SHOWN}" in
	[a-z]*" "*)
		record "assigned ${SHOWN%% *}"
		say "${LINK} is interface ${SHOWN%% *} (NPUMGMT), ${HOST_ADDR}/${PREFIX_LEN}, assigned before OPNsense configures its interfaces"
		;;
	*)
		say "the assignment of ${LINK} was not written${KEYNAME:+ (${KEYNAME})} - the coprocessor is reached over its console this boot"
		;;
	esac
	exit 0
	;;
start)
	start_link || exit 1
	;;
coprocessor)
	# One at a time: the boot's and a recovery's can overlap. The second waits for the first and then
	# tells the coprocessor again - a recovery's has to reach the coprocessor's new boot.
	if [ -z "${MGMT_LINK_HELD:-}" ]; then
		MGMT_LINK_HELD=1 exec /usr/bin/lockf -k /var/run/xgs-mgmt-link.lock /bin/sh "$0" coprocessor
	fi
	start_link || exit 0
	have_link || exit 0
	console_dev || exit 0
	[ -c "${CONSOLE}" ] || { log "no ${CONSOLE} - the coprocessor cannot be told its address"; exit 0; }
	if [ "${FAMILY}" = octeontx ]; then
		assign_link
		[ $? -eq 2 ] && exit 0
	else
		if [ -x "${PHP}" ]; then
			SHOWN=$("${PHP}" "${ASSIGN}" show "${LINK}" 2>/dev/null) || SHOWN=
			if owner_removed "${SHOWN}"; then
				log "NPUMGMT was removed by its owner: the coprocessor is not given its address over ${LINK}"
				exit 0
			fi
		fi
		/sbin/ifconfig "${LINK}" up 2>/dev/null || true
	fi
	# Told, then asked over the link; told again while it does not answer there, for about START_WAIT
	# seconds - a round is a tell (npu-run.sh reading 5 s at most: about 12 s until 2026-11-06, as long
	# as the command and the login around it since), two echoes and a wait of 15 s,
	# counted rather than timed. A tell that went through is asked after 3 s, and the rest of the 15
	# waited only if the link is still silent: waited whole, it put the link's first answer 9 s later
	# on the first XGS 3300 and 21 s later on the XGS 136 (2026-11-04). Told once and left, a link
	# that did not answer stayed down until something told it again - the next reload, or a hand
	# eight and a half hours later - with every reader of the coprocessor on its console meanwhile:
	# after 4 of 17 reloads and recoveries of the XGS 136 on 2026-11-03 (#1010). Not told when it
	# answers already. Each tell waits up to TELL_WAIT seconds for the console's lock, not npu-run.sh's
	# 5: while the link is down every look of feeder.py goes over the console as well, some 13 s of
	# every 20, and a tell refused after 5 s came back 15 s later, to the next look (#1018).
	rounds=$(( START_WAIT / 30 + 1 ))
	until /sbin/ping -c 2 -t 3 -q "${NPU_ADDR}" > /dev/null 2>&1; do
		rounds=$((rounds - 1))
		if [ "${rounds}" -lt 0 ]; then
			log "the coprocessor does not answer at ${NPU_ADDR} after about ${START_WAIT} s of telling it - its console stays the way in"
			exit 0
		fi
		if tell_once "ip addr replace ${NPU_ADDR}/${PREFIX_LEN} dev mvmgmt0; ip link set mvmgmt0 up" 5 "${TELL_WAIT}"; then
			sleep 3
			/sbin/ping -c 2 -t 3 -q "${NPU_ADDR}" > /dev/null 2>&1 && break
			# Told, its end set up, and still silent: on the ARMADA this host's end is set up
			# again as well, which has the driver answer an end that waits for it
			# (npumgmt_init_locked) and writes nothing to a link that is up (#1022).
			[ "${FAMILY}" = octeontx ] || /sbin/ifconfig "${LINK}" up 2>/dev/null || true
			sleep 12
		else
			sleep 15
		fi
	done
	log "the coprocessor answers at ${NPU_ADDR}"
	# And takes this host's key, or is given it: until 2026-10-21 that was a step done by hand
	# once, so an appliance installed from an image never had the link's ssh, and every reader
	# of the coprocessor - PoE, the transceivers, health - queued on the console instead,
	# where a page that came second was told it was busy.
	if ! ssh -i "${KEY}" -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new \
	    "root@${NPU_ADDR}" true 2>/dev/null; then
		log "this host's key is not taken over the link; giving it to the coprocessor"
		exec /bin/sh "$0" trust
	fi
	;;
trust)
	have_link || exit 0
	console_dev || exit 1
	[ -c "${CONSOLE}" ] || { log "no ${CONSOLE}"; exit 1; }
	if [ ! -f "${KEY}" ]; then
		/bin/mkdir -p -m 700 "$(/usr/bin/dirname "${KEY}")" || exit 1
		ssh-keygen -q -t ed25519 -N '' -f "${KEY}" -C "xgs-host-to-npu" || exit 1
		log "made ${KEY}"
	fi
	PUB=$(cat "${KEY}.pub")
	BODY=$(echo "${PUB}" | /usr/bin/awk '{print $2}')
	# The vendor's remount script takes the root filesystem to rw and back; one line, guarded by
	# the key itself. Until 2026-10-21 the guard was the comment, so a host installed again - a new
	# key under the same comment - found the old line, added nothing, and was refused: the XGS 136
	# reinstalled from an image. The coprocessor's file outlives the host's disk; a line of an
	# earlier install is replaced, not added to.
	on_coprocessor "xgs-remount.sh rw; grep -qF '${BODY}' /root/.ssh/authorized_keys || { sed -i '/xgs-host-to-npu/d' /root/.ssh/authorized_keys; echo '${PUB}' >> /root/.ssh/authorized_keys; }; xgs-remount.sh ro"
	if ssh -i "${KEY}" -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new "root@${NPU_ADDR}" true 2>/dev/null; then
		log "the coprocessor trusts ${KEY}.pub: ssh root@${NPU_ADDR} works"
	else
		log "ssh to ${NPU_ADDR} still refused - is the link up and the address set? (mgmt-link.sh status)"
		exit 1
	fi
	;;
status)
	have_link || { echo "no ${LINK} on this machine"; exit 0; }
	echo "${LINK}: $(/sbin/ifconfig "${LINK}" | /usr/bin/grep -E 'flags|inet ' | /usr/bin/awk '{$1=$1; print}' | /usr/bin/tr '\n' '|')"
	echo "assignment: $(/usr/local/bin/php "${ASSIGN}" show "${LINK}" 2>/dev/null || echo none)"
	# The link is never bridged (docs/npuep/mvmgmt-in-opnsense.md): an XGS 87's support bundle had it
	# in a bridge with the WAN port (2026-11-21), and nothing said so.
	BRIDGED=$(for b in $(/sbin/ifconfig -g bridge 2>/dev/null); do
		/sbin/ifconfig "${b}" 2>/dev/null | /usr/bin/grep -q "member: ${LINK} " && echo "${b}"
	done | /usr/bin/tr '\n' ' ')
	if [ -n "${BRIDGED}" ]; then
		echo "bridge: ${LINK} is a member of ${BRIDGED}- it is never bridged; take it out in Interfaces: Devices: Bridge"
	else
		echo "bridge: none"
	fi
	echo "rules admitting ${NPU_ADDR}: $(/sbin/pfctl -sr 2>/dev/null | /usr/bin/grep -c "from ${NPU_ADDR} ")"
	echo "ping ${NPU_ADDR}: $(/sbin/ping -c 2 -t 3 -q "${NPU_ADDR}" 2>&1 | /usr/bin/grep -o '[0-9]* packets received')"
	echo "ssh: $(ssh -i "${KEY}" -o BatchMode=yes -o ConnectTimeout=6 "root@${NPU_ADDR}" 'echo ok, $(uname -r)' 2>&1 | /usr/bin/tail -1)"
	;;
ssh)
	shift
	have_link || exit 1
	exec ssh -i "${KEY}" -o BatchMode=yes -o ConnectTimeout=8 "root@${NPU_ADDR}" "$@"
	;;
ping)
	# A ping sent by the coprocessor itself, over the link (svc-1-10, 2026-11-14). Its own Linux has
	# one network on both families, this link (169.254.254.2/30, no default route - read on the XGS
	# 3300 and the 136, 2026-11-14): it reaches this host's end and nothing beyond, for the front
	# ports carry traffic in its data path, not in its Linux. So this tests the link and the
	# coprocessor's network stack; any other address answers "Network is unreachable". The address or
	# name and the count are checked here before anything is sent, for they become part of a command
	# line on the coprocessor: letters, digits, dots, colons and hyphens only, not starting with a
	# hyphen, 253 characters at most; a count of 1 to 10. An address with a colon is IPv6: ping6, or
	# ping -6 where the coprocessor has no ping6. Each ping waits its count and five seconds more at
	# most, and the session twenty more than that. What ping printed is the answer, and how it ended
	# is its last line; the exit is 0 whatever ping said, for configd shows a script's output only
	# when it exits 0 - until then an address that did not answer read "Execute error" on the page.
	TARGET=${2:-}
	COUNT=${3:-4}
	case "${TARGET}" in
	''|-*|*[!A-Za-z0-9.:-]*) echo "not an address or a host name: ${TARGET}"; exit 2 ;;
	esac
	[ ${#TARGET} -le 253 ] || { echo "not an address or a host name: too long"; exit 2; }
	case "${COUNT}" in
	''|*[!0-9]*) echo "a count is 1 to 10"; exit 2 ;;
	esac
	[ "${COUNT}" -ge 1 ] && [ "${COUNT}" -le 10 ] || { echo "a count is 1 to 10"; exit 2; }
	have_link || { echo "ping: no ${LINK} on this machine"; exit 0; }
	DEADLINE=$((COUNT + 5))
	case "${TARGET}" in
	*:*) REMOTE="ping6 -c ${COUNT} -w ${DEADLINE} ${TARGET} 2>/dev/null || ping -6 -c ${COUNT} -w ${DEADLINE} ${TARGET}" ;;
	*) REMOTE="ping -c ${COUNT} -w ${DEADLINE} ${TARGET}" ;;
	esac
	/usr/bin/timeout $((DEADLINE + 20)) ssh -i "${KEY}" -o BatchMode=yes -o ConnectTimeout=8 \
	    "root@${NPU_ADDR}" "${REMOTE}" < /dev/null 2>&1
	RC=$?
	case ${RC} in
	0) echo "ping: answered" ;;
	1) echo "ping: no answer" ;;
	2) echo "ping: not sent" ;;
	124) echo "ping: no word from the coprocessor in $((DEADLINE + 20)) seconds" ;;
	255) echo "ping: the coprocessor could not be reached over ${LINK}" ;;
	*) echo "ping: ended with ${RC}" ;;
	esac
	exit 0
	;;
*)
	echo "usage: $0 assign|early|start|coprocessor|trust|status|ssh [command]|ping address [count]"
	echo "mgmt-link.sh, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)"
	exit 2
	;;
esac
