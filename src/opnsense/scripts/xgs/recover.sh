#!/bin/sh
#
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
# THE COPROCESSOR TAKEN UP AGAIN IN PLACE (#768), with the host running: what fastpath.py does
# first when the driver has taken its coprocessor as gone, or the fast path has stopped answering
# its heartbeat. Lines on stdout for the log; exit 0 once the fast path answers again - on the ARMADA
# with the network agent, which its front ports need as much - and 1 when it could not be done:
# fastpath.py then restarts the appliance.
#
#   recover.sh          the fast path has stopped, or the driver has taken the coprocessor as gone
#   recover.sh ports    no front port works, though nothing says that the fast path has stopped (#1503)
#
# Measured 2026-10-26 on both families before it was written: a coprocessor reset under a host
# that does not read it leaves the host running, and the driver brought up again takes it back
# with every port - the first XGS 3300 in 231 s from the stop to traffic, the XGS 136 the same way.
#
# ARMADA (XGS 1xx): the coprocessor reset from the host (its MCP2210, as at boot), its config space
# waited for, the driver unloaded and loaded again, and its settings and the bridge put back - unless an
# outbound IPsec association has been given the driver's ESP transform: it then stays loaded until the
# appliance restarts (#1230), its
# device cannot be taken up again without a load (docs/npuep/porting-notes.md), and so nothing is
# reset and fastpath.py restarts the appliance. So it does where the host does not reset the coprocessor:
# boards 200 and 224, the XGS 87, 107 and 138 (#1050). A coprocessor that comes back without its network
# agent is reset once more (#1297, agent_or_again below).
#
# OCTEON TX (XGS 2xxx, 3xxx, 4xxx): the host has no reset for this coprocessor that it survives,
# but the coprocessor's own does no harm once the driver reads nothing (dev.octep.0.gone, which
# the driver sets as the heartbeat dies): its watchdog resets it, or, when it has not, its own
# console is asked to reboot - and its console log says when the new boot waits for the host.
# Then the driver unloaded - or, while IPsec associations point into it, its device detached and
# attached again with the module loaded - and brought up as the boot hook does (bringup.sh).
#
# Both: the Intrusion Detection ended before the driver goes, where it reads the front ports alone, and
# started again at the end (ids-ports.sh); OPNsense's interfaces reloaded (rc.reload_all), to its end or
# for at most 300 s (#984), asked a second time where it stopped by itself, and what is there looked at where it
# did not end as it should (whole.py, #1502); and the heartbeat waited for, where the driver asks one. A step that runs far
# longer than it should has what it waits in written to the log while it still waits (step, below).

PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
LIB=/usr/local/opnsense/scripts
CON=/var/log/xgs/npu-console.log
LOCK=/var/run/xgs-recover.lock
STEP=/var/run/xgs-recover.step
WAITING='Waiting for USFP application to connect'
# Vendor version 21's coprocessor software has no such line (#1366): its boot says which build it is,
# "Detected platform <name>, Assembly <part>, version <a git hash>", and then UP21 where 22's and
# 23's say WAITING. Theirs print UP21 only once their own fast path has connected, and never the
# first line (bringup.sh, at UP21, has the boots measured).
UP21='USFP Request handler initialized successfully.'

# Run again as lockf's child, which does not hold the lock: lockf does, for as long as this runs.
# fastpath.py starts this in a session of its own, and at its cap ends every process of it, lockf last
# (end_recovery): until 2026-11-06 the cap killed lockf alone, and this carried on under no lock.
# lockf waits up to five seconds for the lock: what asks whether a recovery runs - recovering(), in
# fastpath.py and feeder.py - takes it for a moment to see, and until 2026-11-06 a recovery begun in
# that moment gave up at once with 75, which fastpath.py counts as a recovery that failed and restarts
# the appliance for (the review's F15). One that runs holds it for minutes, and a second still gives up.
if [ -z "${XGS_RECOVER_LOCKED:-}" ]; then
	XGS_RECOVER_LOCKED=1 exec lockf -k -t 5 "${LOCK}" /bin/sh "$0" "$@"
fi

say() { echo "$(date -u '+%H:%M:%S') $*"; }
T0=$(date +%s)
since() { echo $(( $(date +%s) - T0 )); }

# WHAT IT IS FOR: nothing, a fast path that has stopped; "ports", front ports none of which works although nothing
# says that it has (#1503). The driver still reads the coprocessor then, where otherwise it has let go of it by
# itself (gone_or_refuse below). So it is unloaded before the reset on the ARMADA, and told to let go on the
# OCTEON TX.
FOR=${1:-}
case ${FOR} in
''|ports)	;;
*)		say "no such word: ${FOR}; nothing done"; exit 64 ;;
esac

FAMILY=$(/bin/sh ${LIB}/xgs/board.sh 2>/dev/null | awk '{print $2}')
case ${FAMILY} in
armada)		DRV=npuep; HOOK=/usr/local/etc/rc.syshook.d/early/07-npuep ;;
octeontx)	DRV=octep ;;
*)		say "not an XGS appliance this project knows; nothing done"; exit 1 ;;
esac
# A fast path that has stopped meanwhile, or a coprocessor the driver has let go of: a stop as any other
if [ "${FOR}" = ports ]; then
	case "$(sysctl -n dev.${DRV}.0.gone 2>/dev/null):$(sysctl -n dev.${DRV}.0.heartbeat.state 2>/dev/null)" in
	1:*|*:late|*:dead)	FOR= ;;
	esac
fi

# A STEP THAT RUNS FAR LONGER THAN IT SHOULD (#984). What the reload of 2026-11-02 waited in was gone
# once it had been ended, and so it would be for every step here that waits on the kernel, on configd or
# on OPNsense's own scripts. So each of those is written to STEP as it begins, behind the seconds after
# which it is late: well past what it was measured to take, or past the limits it has itself. waits.py,
# beside this script from here to its end, writes to the log what the recovery, configd and Unbound
# wait in, with their kernel stacks, when a step still runs then. It ends no step, and nothing here
# waits for it: its output is its own. "step" alone: nothing runs that could be late - the waits below
# that count their own time say themselves what they waited for.
step() { { echo "$*" > "${STEP}"; } 2>/dev/null; }

# Nothing resets the coprocessor while the driver still reads it (#964): a reset under a driver still
# reading stops the host - on 2026-11-01 the first XGS 3300's, with this script run by hand while its
# fast path was healthy, until its hardware watchdog restarted it. In service fastpath.py starts this
# only once the driver has taken its coprocessor as gone, which it does as the heartbeat dies; it is
# waited for here all the same, for up to 90 s, and without it the recovery is refused and the
# coprocessor left alone. The exit is 1, as for any recovery not done.
gone_or_refuse() {
	i=0
	while [ "${i}" -lt 90 ] && [ "$(sysctl -n dev.${DRV}.0.gone 2>/dev/null)" != 1 ]; do
		still_stopped
		i=$((i + 5))
		sleep 5
	done
	[ "$(sysctl -n dev.${DRV}.0.gone 2>/dev/null)" = 1 ] && return 0
	still_stopped
	say "the driver still reads the coprocessor (dev.${DRV}.0.gone is not 1), and a reset now could stop the host; not taken up in place"
	exit 1
}
# THE FAST PATH BACK BY ITSELF, looked at again just before every step that cannot be taken back - the
# wait for the driver to take the coprocessor as gone, its reset from the host (ARMADA), the reboot asked
# of its console and the driver's unload or detach (OCTEON TX) - since 2026-11-13 (decision row 9). On
# 2026-11-12 the second XGS 3300's fast path, stopped for 45 s, answered again by itself after 47 s,
# 16 s into this recovery, and nothing here looked: the coprocessor was rebooted, the driver detached
# and attached, and the data path came back 310 s after the stop; on 2026-10-22, before this existed,
# the same stop came back in 48 s by itself.
# N in its line is counted from this recovery's start (T0). What it can stop for is a fast path that answers while the driver has NOT taken the coprocessor as
# gone (dev.<driver>.0.gone 0): the driver still sends it beats and frames, so nothing needs doing, and
# the exit is 0 with nothing restarted. That is the time before gone, which the driver's
# heartbeat.gone_ms sets: 50 s by default, 20 s past dead_ms's 30. Set to dead_ms, fastpath.py starts
# this only once gone is set, and this window is empty. Once gone is set the driver sends nothing until it is
# brought up again - on the ARMADA it no longer even sees a beat taken, on the OCTEON TX only the
# beats sent before it are answered - so a fast path that answers then is one the host no longer uses:
# that is said, once, and the recovery goes on.
#
# For front ports that do not work it is they that are looked at instead: nothing is done once one works.
REVIVAL_SAID=
still_stopped() {
	if [ "${FOR}" = ports ]; then
		front_ports || return 0
		say "the front ports came up by themselves after $(since) s; nothing restarted"
		exit 0
	fi
	[ "$(sysctl -n dev.${DRV}.0.heartbeat.state 2>/dev/null)" = alive ] || return 0
	if [ "$(sysctl -n dev.${DRV}.0.gone 2>/dev/null)" != 1 ]; then
		say "the fast path answered again after $(since) s; nothing restarted"
		exit 0
	fi
	[ -n "${REVIVAL_SAID}" ] && return 0
	REVIVAL_SAID=1
	say "the fast path answers again, but the driver had already taken the coprocessor as gone and sends it nothing until it is brought up again (heartbeat.gone_ms); going on"
}
# Whether a front port works. On the ARMADA the driver says it: nwa.ready is 1 once the coprocessor's network agent
# has brought one up (#1537). On the OCTEON TX the ports are made last, once all before them has answered
# (bringup.sh), so there it is the interfaces themselves.
front_ports() {
	case ${DRV} in
	npuep)	[ "$(sysctl -n dev.npuep.0.nwa.ready 2>/dev/null)" = 1 ] ;;
	*)	ifconfig -l 2>/dev/null | tr ' ' '\n' | grep -q '^oxp[0-9]' ;;
	esac
}
# The heartbeat, alive within limit seconds: 0, or 1. And 2 where none is asked: vendor version 21's fast
# path on the OCTEON TX family has no answer to one, so the driver asks none there (#819), and
# heartbeat.on can be 0. The driver's bring-up, which ends only once the coprocessor takes commands and its
# network agent has answered, is what there is to go by then. Until 2026-12-28 every recovery with that
# version ended as failed, whatever it had done, and what comes behind this wait was left out (#1502).
# Its state is "off" before the first beat too, so "off" alone says nothing: it is waited out.
hb_asked() {
	[ "$(sysctl -n dev.${DRV}.0.heartbeat.on 2>/dev/null)" != 0 ] || return 1
	[ "${DRV}" = octep ] && [ "$(sysctl -n dev.octep.0.rpc.sfos 2>/dev/null)" = 21 ] && return 1
	return 0
}
hb_alive() {
	i=0
	while [ "${i}" -lt "$1" ]; do
		case "$(sysctl -n dev.${DRV}.0.heartbeat.state 2>/dev/null)" in
		alive)	return 0 ;;
		off)	hb_asked || return 2 ;;
		esac
		i=$((i + 5))
		sleep 5
	done
	return 1
}

# THE INTRUSION DETECTION OUT OF THE WAY (#1512). In Netmap mode on the front ports it goes on polling the
# rings of ports that are gone, a line in its log for each try, until its restart at the end. It is ended as
# late as can be, right before the driver goes, so that every refusal above that leaves it as it was found.
# And a recovery that ends without having restarted it starts it again as it leaves, in the background: what
# comes then is a restart of the appliance, or somebody who looks at it.
IDS_AWAY=
ids_away() {
	step 90 "the Intrusion Detection's stop (ids-ports.sh stop)"
	ids=$(/bin/sh ${LIB}/xgs/ids-ports.sh stop 2>/dev/null)
	step
	IDS_AWAY=1
	[ -n "${ids}" ] && say "${ids}"
	return 0
}
trap '[ -z "${IDS_AWAY}" ] || daemon -f /bin/sh ${LIB}/xgs/ids-ports.sh' EXIT

# The coprocessor's console has printed, since this recovery began, a boot of its waiting for the
# host: 0, or 1. Only what was written to its log after START counts. Until 2026-10-31 it was the
# log's last 40 lines and its time, and a coprocessor that printed nothing once its fast path
# stopped left its last boot's line there: on the first XGS 3300 the device was detached and
# attached again eight seconds after its console was asked to reboot it, before that boot had
# begun (#819). A coprocessor reset before the recovery began is still seen: its boot takes about
# a hundred seconds to wait for the host, and the recovery begins within a minute of the stop.
START=$(stat -f %z "${CON}" 2>/dev/null || echo 0)
console_waits() {
	[ -s "${CON}" ] || return 1
	at=$(sysctl -n dev.octep.0.gone_at 2>/dev/null || echo 0)
	[ "${at:-0}" -gt 0 ] || return 1
	from=${START}
	# moved to its .1 at a megabyte since: all of the new file is since
	[ "$(stat -f %z "${CON}" 2>/dev/null || echo 0)" -lt "${from}" ] && from=0
	tail -c +$((from + 1)) "${CON}" | grep -a -q "${WAITING}" && return 0
	# vendor version 21: its build's line, and UP21 after it
	tail -c +$((from + 1)) "${CON}" | LC_ALL=C awk -v up="${UP21}" '
		/Detected platform .*, version [0-9a-f]+/ { named = 1 }
		named && index($0, up) { found = 1; exit }
		END { exit !found }'
}

# THE SWITCH'S FRAME LIMIT GOES WITH THE COPROCESSOR'S BOOT. Its network agent sets the ten switch
# ports back to 2,048 bytes as it starts, and switch-jumbo.sh, which sets them to 10,240, ran at the
# host's boot only: until 2026-11-06 a recovery in place left those ports dropping every frame above
# 2,048 bytes until the host's next boot, while the Ports page still said "confirmed" from before.
# So the page is told as soon as the coprocessor has been reset, and the ports are set again once
# the fast path answers (below). A state the page never had is not begun here.
JUMBO_STATE=/var/db/os-xgs-npu/switch-jumbo.state
jumbo_reset() {
	[ -f "${JUMBO_STATE}" ] || return 0
	echo "$(date -u '+%Y-%m-%d %H:%M UTC') not set yet: the coprocessor was taken up again in place, and its own boot set the ports back" > "${JUMBO_STATE}"
}

# AND THE OFFLOAD GATE GOES WITH IT, on the ARMADA. Its coprocessor forgets the gate's word at each
# of its boots, and the status page shows the word offload.sh last had it accept while that word's
# stamp is the token in GATE_TOKEN, which until 2026-11-06 the start hook 07-npuep-gate alone made,
# once a host boot: after a recovery in place the page said the gate was on, from the word accepted
# before the reset, while the coprocessor had it off until a write after it - and none came when the
# rpc channel was late (the review's A6). So the token is made again as soon as the reset has been
# asked for: the word kept from before is nothing to the page, and the gate 07-npuep's settings write
# once the ports are back is stamped with the new one.
GATE_TOKEN=/var/run/xgs-npuep-boot
gate_forgotten() {
	{ od -An -N8 -tx1 /dev/urandom | tr -d ' \n'; echo; } 2>/dev/null > "${GATE_TOKEN}"
}

# Whether an IPsec association's transform points into npuep (#1230): its ipsec.interposed, or, from a
# driver built before that node, its ipsec.accepted_encrypt, which counts the same thing and never falls.
npuep_interposed() {
	v=$(sysctl -n dev.npuep.0.ipsec.interposed 2>/dev/null) && { [ "${v}" = 1 ]; return; }
	v=$(sysctl -n dev.npuep.0.ipsec.accepted_encrypt 2>/dev/null) || return 1
	[ "${v:-0}" -gt 0 ] 2>/dev/null
}

# THE NETWORK AGENT, on the ARMADA (#1297): the coprocessor's program that brings the front ports up and
# tells the driver their links. It is started once, as the coprocessor boots and before the fast path, and
# nothing there starts it again (read on vendor version 21). The driver looks for the window it publishes,
# has found it three to four seconds after it began to look, and has its nodes under dev.npuep.0.nwa only
# since then. After one reset of an owner's XGS 136, on 2026-12-06, nothing of it was seen: the heartbeat
# answered, and no front port came up in the minute and more before that host itself stopped, which is not
# explained by this. Until 2026-12-27 nothing here asked for the agent, and such a recovery was counted done.
#
# So its window is waited for, AGENT_WAIT seconds from the ports' return, and without it the coprocessor is
# reset once more in the same recovery. An agent whose window is there and that answers nothing (nwa.silent,
# known thirty seconds after the window; #1503) is as good as none while no port is up: it is given those
# seconds to answer, when it is asked for once more at the end. Once: a fault that comes back at each of its
# boots would have it reset without end. And only
#   - with the heartbeat alive: the agent was started before what answers it, and the coprocessor's Linux
#     runs and feeds its watchdog - one that its watchdog resets part-way through the driver's unload
#     freezes the host (armada_up, below);
#   - within AGAIN_WITHIN seconds of this recovery's start: a round takes two minutes and OPNsense's reload
#     after it five at most, and fastpath.py ends a recovery at RECOVER_SECONDS, fifteen.
# The driver reads the coprocessor again by then, so it is unloaded first and the reset comes after it, as
# in contrib/npuep/reload.sh, and for its reason (#964).
#
# A line that ends with "no front port works" is what fastpath.py restarts the appliance for although the
# heartbeat answers (NO_PORTS there).
AGENT_WAIT=60
AGAIN_WITHIN=360
AGAIN=
agent_there() {
	i=0
	while :; do
		# nwa.ready and nwa.silent, one after the other: nothing without the window, 01 with no port up
		# and no answer
		case "$(sysctl -n dev.npuep.0.nwa.ready 2>/dev/null)$(sysctl -n dev.npuep.0.nwa.silent 2>/dev/null)" in
		''|01) ;;
		*) return 0 ;;
		esac
		[ "${i}" -lt "${AGENT_WAIT}" ] || return 1
		i=$((i + 1))
		sleep 1
	done
}
# And a front port that works, which an agent that is there and refuses them all does not give: what a recovery for
# the front ports is for, asked at its end. Behind any other the agent's window is enough, as before: one that is
# slow with its ports is not reset under, and one that never brings one up is seen by fastpath.py's next checks.
ports_there() {
	i=0
	while ! front_ports; do
		[ "${i}" -lt "${AGENT_WAIT}" ] || return 1
		i=$((i + 1))
		sleep 1
	done
}
agent_or_again() {
	agent_there && return 0
	if [ "$(sysctl -n dev.npuep.0.heartbeat.state 2>/dev/null)" != alive ]; then
		say "the network agent has not come in ${AGENT_WAIT} s, and the fast path does not answer yet either; going on"
		return 0
	fi
	if [ "$(since)" -gt "${AGAIN_WITHIN}" ]; then
		say "the fast path answers, the network agent has not come in ${AGENT_WAIT} s, and after $(since) s it is too late in this recovery for a second reset; no front port works"
		exit 1
	fi
	say "the fast path answers, but the network agent has not come in ${AGENT_WAIT} s and no front port has a link without it: the driver unloaded and the coprocessor reset once more"
	step 60 "the driver's unload (kldunload)"
	kldunload "${ko##*/}" || { say "the driver did not unload (the kernel's log says why); no front port works"; exit 1; }
	step
	AGAIN=1
	armada_up
	agent_there || { say "the network agent did not come after the second reset either; no front port works"; exit 1; }
	say "the network agent is there after the second reset ($(since) s)"
}

# NOTHING IS TAKEN AWAY ON A FULL DISK: OPNsense's reload of its interfaces, below, makes a temporary file in its first
# step and ends there where it cannot (2027-01-01, on an XGS 136), and the front ports would come back without an
# address. fastpath.py has made what room there is to be had before it starts this (its reserve).
room=$(mktemp "${TMPDIR:-/tmp}/xgs-recover.XXXXXX" 2>/dev/null) && { echo room > "${room}"; } 2>/dev/null
full=$?
[ -z "${room}" ] || rm -f "${room}"
[ "${full}" -eq 0 ] || { say "the disk is full, and OPNsense would give the front ports no address; nothing done"; exit 1; }

say "taking the coprocessor up again in place (${FAMILY}, ${DRV}.ko)${FOR:+, for its front ports}"
step
# Whether a front port has come up since the driver was loaded, before anything is taken away (kept_instead): on the
# ARMADA nwa.ready stays 1 from the first of them, and on the OCTEON TX their interfaces stay with the driver.
NONE=
front_ports || NONE=1
WAITS=
if [ -f ${LIB}/xgs/waits.py ]; then
	python3 ${LIB}/xgs/waits.py watch ${DRV} $$ "${STEP}" < /dev/null > /dev/null 2>&1 &
	WAITS=$!
fi
# WHAT IS MISSING BEFORE ANYTHING IS TAKEN AWAY, for the look at the end (whole.py, below), which the appliance is
# restarted for: an interface on a port this appliance does not have, say. No restart brings that, so it is no reason
# for one. Not asked where the driver has no front port at all, as on an OCTEON TX whose bring-up did not finish:
# all that is configured on them is missing then. fastpath.py goes by the file too, for a recovery ended at its cap.
LACKED=/var/run/xgs-recover.lacked
rm -f "${LACKED}"		# not ": >", a special built-in: where /var takes no file the shell would end here, and the recovery with it
if ifconfig -l 2>/dev/null | tr ' ' '\n' | grep -q -E '^(oxp|npup)[0-9]'; then
	timeout -k 5 30 python3 ${LIB}/xgs/whole.py 2>/dev/null > "${LACKED}"
fi

# The ARMADA's driver, before anything is done: where it is in PCI, what it is unloaded and loaded by, and what
# would leave a coprocessor nothing takes back.
armada_driver() {
	# The endpoint by the id its driver probes for, 11ab:7080, in either form pciconf has printed it;
	# until 2026-11-06 the newer form matched on the vendor alone, the first Marvell device listed (A14).
	SEL=$(pciconf -l 2>/dev/null | awk '/chip=0x708011ab|vendor=0x11ab[ \t]+device=0x7080/ {s = $1; sub(/^[^@]*@/, "", s); sub(/:$/, "", s); print s; exit}')
	[ -n "${SEL}" ] || SEL=pci0:1:0:0
	# The driver sees the coprocessor go first, when it is going to. Then the coprocessor is reset
	# from the host and its config space waited for, and only then is the driver unloaded and loaded
	# again - the boot's own order (06-npuctl's pulse, 07-npuep's load), with the unload between,
	# while the coprocessor answers. Unloaded with it running, the detach raced its own watchdog: an
	# unload just after its reset went through (2026-10-26, 15:59), one its reset came part-way
	# through froze the XGS 136 (18:55, the first function's detach never finished; its hardware
	# watchdog restarted it). And unloaded with it held in reset, the detach kept its config space as
	# it read then - all ones, as pci_cfg_save reads it - for the next load to write back, and that
	# load brought no port up in 150 s (19:09; the appliance restarted cleanly). No timeout on the
	# unload: killing kldunload stops nothing in the kernel, and only made this script give up while
	# the detach went on.
	# The second time there is no driver to wait for: agent_or_again has unloaded it. And in a recovery for
	# the front ports it does not let go by itself: it is unloaded before the reset (armada_away).
	[ -n "${AGAIN}" ] || [ "${FOR}" = ports ] || gone_or_refuse
	# The driver is unloaded by the file it came from, and loaded again from the file built for the
	# running kernel - chosen as 07-npuep chooses it: npuep.ko when its stamp names this kernel,
	# npuep.ko.prev when that one's does. A kernel update the follower has rebuilt for, before the
	# restart, leaves npuep.ko for the next kernel and the running one's as npuep.ko.prev. Until
	# 2026-11-07 the file loaded was the one loaded before, whatever it was built for (the release
	# check's review), and until 2026-11-06 npuep.ko whatever it was for. Chosen before anything is
	# done: with no module for this kernel the coprocessor is not reset, and the driver is left as it
	# is. A module with no stamp at all is loaded, as 07-npuep loads it: nothing can tell what it is for.
	now=$(/usr/bin/uname -v)
	loaded=npuep.ko
	kldstat -q -n npuep.ko.prev && loaded=npuep.ko.prev
	built=$(cat /boot/modules/npuep.ko.kernel 2>/dev/null || true)
	if [ -z "${built}" ] || [ "${built}" = "${now}" ]; then
		ko=/boot/modules/npuep.ko
	elif [ -f /boot/modules/npuep.ko.prev ] && [ "$(cat /boot/modules/npuep.ko.prev.kernel 2>/dev/null)" = "${now}" ]; then
		ko=/boot/modules/npuep.ko.prev
	else
		say "npuep.ko is built for another kernel and no npuep.ko.prev is for this one; not taken up in place - nothing reset, the driver left as it is; at the next boot 07-npuep loads whichever of the two is built for that kernel"
		exit 1
	fi
	# And what the reset would leave nothing to recover with, refused before it too (the release check's
	# review of 0.1.0-alpha.15.1): no file to load again - a module taken away by hand - and a driver loaded
	# from neither file, which kldunload by these names would not take out.
	if [ ! -f "${ko}" ]; then
		say "no ${ko} to load again; not taken up in place - nothing reset, the driver left as it is"
		exit 1
	fi
	if kldstat -q -m pci/npuep && ! kldstat -q -n "${loaded}"; then
		say "the driver came from neither npuep.ko nor npuep.ko.prev; not taken up in place - nothing reset, the driver left as it is"
		exit 1
	fi
	# And a driver an outbound IPsec association has been given the transform of: it refuses kldunload
	# until the appliance restarts
	# (#1230), so the reset would leave a coprocessor nothing loads again. ipsec.interposed says it; a
	# driver from before that node has ipsec.accepted_encrypt, raised only when the transform was taken.
	if kldstat -q -m pci/npuep && npuep_interposed; then
		say "an outbound IPsec association has been given the driver's ESP transform since it loaded: it stays loaded until the appliance restarts; not taken up in place - nothing reset, the driver left as it is"
		exit 1
	fi
}

# Where no front port has come up since the driver was loaded (NONE), and once it is out of the kernel: one that is
# new here gives its place to the one that last worked, where that is kept for this kernel, and it is the one loaded
# below (octep/driver-kept.sh). What it says of that is said here. Behind a stop as well as for the front ports: a
# driver that lets go of its coprocessor before it has brought one up is seen as a stop (an XGS 3300, 2027-01-01).
kept_instead() {
	[ -n "${NONE}" ] && [ -f "${LIB}/octep/driver-kept.sh" ] || return 0
	kldstat -q -m "pci/${DRV}" && return 0
	NONE=		# asked once in a recovery
	out=$(/bin/sh "${LIB}/octep/driver-kept.sh" dark "$1") && say "${out#octep-driver: }"
	return 0
}

# The driver unloaded while the coprocessor runs, for the front ports: as in agent_or_again, and for its reason
# (#964). And with the heartbeat alive, as there: the coprocessor's Linux runs then and feeds its watchdog.
# Not where the reset behind it would not be done (armada_up says why it is needed): the appliance would go on
# without the driver, and without what the driver still did.
armada_away() {
	armada_driver
	still_stopped
	out=$(python3 ${LIB}/npuctl/mcp2210.py can-pulse 2>&1)
	case $? in
	0)	;;
	2)	say "the host does not reset the coprocessor of this model (#1050); not taken up in place - nothing reset, the driver left as it is"
		exit 1 ;;
	*)	say "$(echo "${out}" | head -n 1); not taken up in place - nothing reset, the driver left as it is"
		exit 1 ;;
	esac
	if kldstat -q -m pci/npuep; then
		ids_away
		if [ "$(sysctl -n dev.npuep.0.heartbeat.state 2>/dev/null)" != alive ]; then
			say "the fast path does not answer any more, and its coprocessor may be about to be reset by its own watchdog; not taken up in place"
			exit 1
		fi
		step 60 "the driver's unload (kldunload)"
		kldunload "${loaded}" || { say "the driver did not unload (the kernel's log says why); no front port works"; exit 1; }
		step
	fi
	[ "${ko}" = /boot/modules/npuep.ko ] && kept_instead "${ko}"
	say "the driver is unloaded; the coprocessor is reset now"
}

# The ARMADA's round, from its reset to its front ports: run once, or twice (agent_or_again).
armada_up() {
	armada_driver
	still_stopped
	say "resetting the coprocessor"
	# Refused (2) before the bridge is opened on a board whose reset values have run at no boot, 200
	# and 224 (#1050): nothing was reset, and the datapath attaches once per coprocessor boot (07-npuep),
	# so a driver loaded again without one takes nothing back. The driver is left as it is.
	step 60 "the coprocessor's reset from the host (mcp2210.py)"
	out=$(python3 ${LIB}/npuctl/mcp2210.py pulse 2>&1)
	if [ $? -eq 2 ]; then
		say "not reset: $(echo "${out}" | head -n 1)"
		exit 1
	fi
	step
	# a pulse that did not settle may still have reset it: the gate is taken as forgotten either way
	gate_forgotten
	i=0
	while [ "${i}" -lt 90 ]; do
		v=$(pciconf -r "${SEL}" 0:1 2>/dev/null || echo ffffffff)
		case "${v}" in *708011ab*) break ;; esac
		i=$((i + 1))
		sleep 1
	done
	if [ "${i}" -ge 90 ]; then
		# a read of its memory in this state never completes: the driver is left as it is
		say "the coprocessor never answered its config space in 90 s; not taken up in place"
		exit 1
	fi
	say "the coprocessor answers again after ${i} s; the driver unloaded and loaded"
	jumbo_reset
	# unloaded by the file it came from, loaded from the one chosen above for this kernel
	still_stopped
	if kldstat -q -m pci/npuep; then
		ids_away
		step 60 "the driver's unload (kldunload)"
		kldunload "${loaded}" || { say "the driver did not unload (the kernel's log says why); not taken up in place"; exit 1; }
	fi
	[ "${ko}" = /boot/modules/npuep.ko ] && kept_instead "${ko}"
	# late past the attach's own six minutes, below
	step 420 "the driver's load (kldload)"
	kldload "${ko}" || { say "the driver did not load"; exit 1; }
	step
	# kldload returns once the attach is done, and the attach makes the ports: it waits up to 120 s for
	# the coprocessor's facility table, and for the GIU's DEV_READY 30 s and past them, while the
	# coprocessor is still coming up, to the end of the driver's bring-up window, six minutes from its
	# attach (dev.npuep.0.boot_wait, #1432). With no datapath from it (no dev.npuep.0.giu) no port
	# comes after, and nothing is waited for.
	i=0
	while [ "${i}" -lt 150 ] && ! ifconfig npup1 > /dev/null 2>&1; do
		sysctl -n dev.npuep.0.giu.ready_ms > /dev/null 2>&1 || break
		i=$((i + 1))
		sleep 1
	done
	if ! ifconfig npup1 > /dev/null 2>&1; then
		if sysctl -n dev.npuep.0.giu.ready_ms > /dev/null 2>&1; then
			say "the ports did not come back in 150 s"
		else
			say "the ports did not come back: the driver's datapath did not come up in its attach (the kernel's log says why)"
		fi
		exit 1
	fi
	say "the ports are back after $(since) s"
}

# octep unloaded, or, while IPsec associations point into it, its device detached and attached again.
octeon_away() {
	# octep.ko.prev is unloaded by that name (bringup.sh loads it when octep.ko is for another kernel)
	ko=octep.ko
	kldstat -q -n octep.ko.prev && ko=octep.ko.prev
	still_stopped
	ids_away
	step 60 "the driver's unload, or its device's detach and attach"
	if kldstat -q -m pci/octep && ! kldunload "${ko}" 2>/dev/null; then
		# IPsec associations point into the module, which stays loaded: its device is detached and
		# attached again instead (since 2026-10-26; until then this restarted the appliance). The
		# device's own detach can refuse too, and says "try again", nothing changed (octep_detach):
		# while an IPsec association is being put on the coprocessor - which, with the coprocessor taken
		# as gone, fails at once (octep_rpc_post) - or while a ring is still being serviced a second
		# after servicing was stopped; and an unload refused for that ends here as well. So the detach
		# is asked again, every five seconds, six times in all: until 2026-11-06 its first refusal was
		# final, and the appliance was restarted where the driver had asked to be asked again (the
		# review's O9).
		SEL=$(pciconf -l 2>/dev/null | awk '/^octep0@/ {s = $1; sub(/^[^@]*@/, "", s); sub(/:$/, "", s); print s}')
		[ -n "${SEL}" ] || { say "the driver did not unload, and its device was not found; not taken up in place"; exit 1; }
		n=1
		until devctl detach octep0; do
			if [ "${n}" -ge 6 ]; then
				say "the driver did not unload, nor its device detach, asked ${n} times; not taken up in place"
				exit 1
			fi
			n=$((n + 1))
			sleep 5
		done
		devctl attach "${SEL}" || { say "its device did not attach again at ${SEL}; not taken up in place"; exit 1; }
		say "the driver stays loaded (its unload refused: IPsec associations point into it, or its device was busy); its device detached, asked ${n} time(s), and attached again"
	fi
	step
}

if [ "${FAMILY}" = armada ]; then
	[ "${FOR}" = ports ] && armada_away
	armada_up
	agent_or_again
	# it waits by itself for the rpc channel, 120 s, and for the ports' addresses, 30 s
	step 180 "the driver's settings (07-npuep settings)"
	[ -x "${HOOK}" ] && "${HOOK}" settings > /dev/null 2>&1
	# configctl gives up on a configd that does not answer after 120 s
	step 60 "configd's bridges (configctl interface bridge configure)"
	configctl interface bridge configure > /dev/null 2>&1 || true
else
	if [ "${FOR}" = ports ]; then
		# Its console is its boot firmware's too, and is asked nothing before it has come up on this boot
		# (npu-run.sh). One that has not is restarted with the appliance (bringup.sh, the handshake).
		case "$(sysctl -n dev.octep.0.sdp.hs_state 2>/dev/null)" in
		completed*) ;;
		*)	say "the coprocessor has taken no handshake on this boot, and only the appliance's restart brings it to another; no front port works"
			exit 1 ;;
		esac
		still_stopped
		# told to let go of it, as feeder.py tells it; by its 1 where the driver does not know 2 yet
		sysctl dev.octep.0.quiesce=2 > /dev/null 2>&1 || sysctl dev.octep.0.quiesce=1 > /dev/null 2>&1
	fi
	gone_or_refuse
	# its own boot first: the watchdog's, or one asked of its console. For the front ports nothing resets it
	i=0
	[ "${FOR}" = ports ] && i=120
	while [ "${i}" -lt 120 ] && ! console_waits; do
		i=$((i + 5))
		sleep 5
	done
	if ! console_waits; then
		still_stopped
		if [ "${FOR}" = ports ]; then
			say "the driver has let go of the coprocessor; asking its console to restart it"
		else
			say "the coprocessor has not restarted on its own; asking its console to"
		fi
		# busybox's reboot, forced: vendor versions 22 and 23 have busybox's reboot but no link to it
		# on the coprocessor's path ("reboot: command not found", 2026-10-26), and -f skips the
		# shutdown; the kernel's own as a last resort. Asked again while another caller still holds
		# the console (one that had begun before the driver took it as gone), for up to a minute.
		# What npu-run.sh says is kept for the log - on 2026-10-26 it was thrown away, and with it why
		# the console had taken nothing. A reboot gives no end marker, so "did not answer" is its.
		step 120 "the coprocessor's console asked to restart it (npu-run.sh)"
		n=0
		while :; do
			said=$(NPU_RUN_RECOVER=1 /bin/sh ${LIB}/xgs/npu-run.sh 5 'busybox reboot -f || reboot -f || echo b > /proc/sysrq-trigger' 2>&1 > /dev/null | tail -3 | tr '\n' ' ')
			n=$((n + 1))
			case "${said}" in *"already locked"*) [ "${n}" -lt 6 ] && { sleep 5; continue; } ;; esac
			break
		done
		step
		[ -n "${said}" ] && say "its console, asked ${n} time(s): ${said}"
		i=0
		while [ "${i}" -lt 180 ] && ! console_waits; do
			i=$((i + 5))
			sleep 5
		done
	fi
	if ! console_waits; then
		say "the coprocessor's new boot was not seen waiting for the host; not taken up in place"
		exit 1
	fi
	say "the coprocessor has booted again and waits for the host ($(since) s); bringing the driver up"
	jumbo_reset
	octeon_away
	kept_instead /boot/modules/octep.ko
	# It binds the front ports last, once the network agent has answered: one that does not finish leaves
	# none of them, and the heartbeat, off until there is one, says nothing of it.
	step 300 "the driver's bring-up (bringup.sh)"
	${LIB}/octep/bringup.sh > /dev/null 2>&1 || { say "the driver's bring-up did not finish; no front port works"; exit 1; }
fi

say "driver up ($(since) s); OPNsense reloads its interfaces"
# The reload is half of being taken up in place: the driver's devices are new interfaces, and it is
# what gives them their addresses, bridges and rules again. Until 2026-11-06 its result went with its
# output to /dev/null, and a reload that stopped part-way was a recovery counted done on the heartbeat
# alone - the coprocessor answering, its ports left with what part of their configuration the reload
# had reached (the review's O8). Its status is what says so: rc.reload_all goes on past whatever each
# of its steps returns and exits 0 when it has run to its end (read in OPNsense 26.7's own), so
# anything else is PHP stopping in it, or the script killed - a recovery not done, which fastpath.py
# restarts the appliance for. What it said goes to a file, not a pipe: it starts the plugins' services
# again last, and one that kept a pipe open would hold this here until fastpath.py's cap.
#
# And it runs under a time limit of its own, RELOAD_SECONDS (#984): on 2026-11-02 the second XGS 3300's
# reload stopped in Unbound's reconfiguration (unbound_configure_do) and was ended only by fastpath.py's
# cap of 900 s, the appliance restarted, and nothing in the recovery's lines said where it had waited.
# A reload that has not ended within the limit is ended (timeout(1) exits 124) and the recovery goes on
# with a warning: the driver is up, every step of the reload before the one it waited in has been done,
# and a restart of the appliance would cost the traffic of every port. What the reload had not reached
# is not done, and the warning says what that is: in OPNsense 26.7 rc.reload_all ends with its local
# services (plugins_configure local, the web GUI's last), the VPNs (plugins_configure vpn: IPsec, OpenVPN,
# WireGuard, and the routes they reload) and the plugins' services stopped and started again
# (rc.freebsd). On 2026-11-29 the second XGS 3300's reload, held in Unbound's stop, was ended at the
# limit, and nothing of that was seen missing - its IPsec association up, its routes and addresses as
# before, rc.newwanip having run the VPN step for its WAN - but that is one configuration's case.
# --foreground: only rc.reload_all is ended, not the services it started, which run on, nor a command it
# was waiting on, which is left and said (reload_left).
# timeout -k: what does not go at the TERM is killed ten seconds later; FreeBSD's timeout exits 124 for both.
RELOAD_SECONDS=300
reloadlog=$(mktemp "${TMPDIR:-/tmp}/xgs-recover.XXXXXX" 2>/dev/null) || reloadlog=/dev/null
said_last() { tail -n 5 "${reloadlog}" 2>/dev/null | while IFS= read -r l; do say "  rc.reload_all: ${l}"; done; }
# Where it waited, said when it is ended. What it printed holds only the steps it had finished - on
# 2026-11-29 its gateway monitor's, firewall's, Dnsmasq's, NTP's and OpenSSH's, while it waited in
# Unbound's - so the step is read from the system log, where OPNsense writes each step as it begins it
# (plugins_configure, plugins.inc): the reload's last since it began, from the day's file it began in
# and from the next day's, which latest.log points to after midnight.
SYSLOG=/var/log/system/latest.log
syslog_at=$(realpath "${SYSLOG}" 2>/dev/null)
syslog_from=0
[ -n "${syslog_at}" ] && syslog_from=$(stat -f %z "${syslog_at}" 2>/dev/null || echo 0)
step_begun() {
	{
		[ -n "${syslog_at}" ] && tail -c +$((${syslog_from:-0} + 1)) "${syslog_at}" 2>/dev/null
		now=$(realpath "${SYSLOG}" 2>/dev/null)
		[ -n "${now}" ] && [ "${now}" != "${syslog_at}" ] && cat "${now}" 2>/dev/null
	} | LC_ALL=C sed -n 's|^.*/rc\.reload_all: \(plugins_configure .*\)$|\1|p' | tail -n 1
}
# And what it left running: the processes of this recovery's session (fastpath.py starts it in one of its
# own) that outlived it - not this script, its lockf or the session's leader - each with what it waits in;
# and for one that waits with flock(1) or lockf(1), the processes that hold its lock file open (fstat)
# and are not waiting for it themselves. On 2026-11-29, with Unbound's start lock held: Unbound's stop
# (unbound_service_stop, unbound.inc), 'flock -E 0 -o /tmp/unbound_start.lock true', which waits for that
# lock without a limit, in lockf - and the process holding it. A restart of Unbound by hand waited behind
# the same lock (configctl unbound restart, given 30 s, left its pluginctl -c unbound_start waiting in
# lockf), and both went only once the holder ended: so the holder is named, where until then a restart
# was advised. What waits is not ended here: that frees nothing, and it goes with the holder.
reload_left() {
	snap=$(mktemp "${TMPDIR:-/tmp}/xgs-recover.XXXXXX" 2>/dev/null) || return 0
	ps -axww -o pid= -o ppid= -o sid= -o wchan= -o command= > "${snap}" 2>/dev/null
	sid=$(awk -v me=$$ '$1 == me { print $3 }' "${snap}")
	[ -n "${sid}" ] && awk -v me=$$ -v up="${PPID}" -v sid="${sid}" -v waits="${WAITS:-0}" \
	    '$3 == sid && $1 != me && $1 != up && $1 != sid && $2 != me && $2 != waits' "${snap}" | head -n 5 |
	while read -r pid ppid s wchan cmd; do
		say "  left running by it: ${pid} (${wchan}) ${cmd}"
		set -f
		set -- ${cmd}
		case ${1##*/} in flock|lockf) shift ;; *) continue ;; esac
		lock=
		for a; do case ${a} in /*) lock=${a}; break ;; esac; done
		[ -n "${lock}" ] || continue
		held=$(fstat "${lock}" 2>/dev/null | awk 'NR > 1 && !seen[$3]++ { print $3 }' | while read -r h; do
			awk -v h="${h}" '$1 == h && $4 != "lockf" { w = $4; $1 = $2 = $3 = $4 = ""; sub(/^ +/, ""); print h " (" w ") " $0 }' "${snap}"
		done)
		if [ -z "${held}" ]; then
			say "  ${lock}: nothing seen holding it (fstat)"
			continue
		fi
		also=
		[ "${lock}" = /tmp/unbound_start.lock ] && also=' - a restart of Unbound as well (configctl unbound restart)'
		echo "${held}" | while IFS= read -r h; do
			say "  ${lock} is held by ${h}: what waits for that lock waits until that ends${also}"
		done
	done
	rm -f "${snap}"
}
reload() {
	limit=$1
	timeout --foreground -k 10 "${limit}" /usr/local/etc/rc.reload_all > "${reloadlog}" 2>&1
	rc=$?
	step
}
# Late at 120 s: the reloads that ended by themselves took 36 to 51 s on the second XGS 3300. And looked
# at once more shortly before the limit ends it: what waits in the same place at both is what held it.
step 120 $((RELOAD_SECONDS - 20)) "OPNsense's reload of its interfaces (rc.reload_all)"
reload "${RELOAD_SECONDS}"
reload_warning=
# ONE THAT STOPPED BY ITSELF IS ASKED ONCE MORE (#1502): it had not come to its end, and nothing holds it as in one
# that is ended at its limit, which would only wait in the same place again. Within RELOAD_LAST seconds of this
# recovery's start: the waits after it are four minutes at most, and fastpath.py ends a recovery at fifteen.
RELOAD_LAST=600
if [ "${rc}" -ne 0 ] && [ "${rc}" -ne 124 ]; then
	say "OPNsense's reload of its interfaces did not finish (rc.reload_all exited ${rc})"
	said_last
	again=$((RELOAD_LAST - $(since)))
	[ "${again}" -gt "${RELOAD_SECONDS}" ] && again=${RELOAD_SECONDS}
	if [ "${again}" -ge 60 ]; then
		say "it is asked once more, for ${again} s at most"
		step $((again * 2 / 5)) $((again - 20)) "OPNsense's reload of its interfaces, the second time (rc.reload_all)"
		reload "${again}"
		case ${rc} in
		0)	say "it went through the second time"
			reload_warning=" (its reload of the interfaces went through the second time)" ;;
		124)	;;
		*)	say "nor did it the second time (rc.reload_all exited ${rc})"
			said_last ;;
		esac
	fi
fi
if [ "${rc}" -eq 124 ]; then
	say "warning: OPNsense's reload of its interfaces had not ended after ${limit} s and was ended; the recovery goes on without the reload's steps after the one it waited in (#984)"
	step=$(step_begun)
	[ -n "${step}" ] && say "  the last step it began, as the system log has it: ${step}"
	reload_left
	said_last
	say "  not done after that step: in OPNsense 26.7 the reload ends with its local services (the web GUI's last), the VPNs (IPsec, OpenVPN, WireGuard) with the routes they reload, and the plugins' services stopped and started again (rc.freebsd); the console's 'Reload all services' does them, once what the step waited for has gone"
	reload_warning=" (its reload of the interfaces ended at ${limit} s; see the warning above)"
fi
[ "${reloadlog}" = /dev/null ] || rm -f "${reloadlog}"
# WHAT IS THERE DECIDES, NOT HOW THE RELOAD ENDED (#1502). Until 2026-12-29 one that stopped by itself was a recovery
# that failed, with nothing done for it while the fast path answered, and one ended at its limit was a recovery done,
# whatever it had left out. whole.py holds the front ports' interfaces against the configuration: with nothing
# missing that was there before the recovery it goes on; with something missing (3) it ends with NOT_WHOLE's words,
# which fastpath.py restarts the appliance for. Where it cannot be told, each is taken as before.
if [ "${rc}" -ne 0 ]; then
	lacks=$(python3 ${LIB}/xgs/whole.py "${LACKED}" 2>/dev/null)
	case "$?:${lacks}" in
	0:?*)	say "${lacks}: the recovery goes on"
		[ -n "${reload_warning}" ] || reload_warning=" (its reload of the interfaces did not finish; see above)" ;;
	3:?*)	echo "${lacks}" | head -n 12 | while IFS= read -r l; do say "  missing: ${l}"; done
		say "OPNsense's reload of its interfaces did not finish, and the front ports are not whole"
		exit 1 ;;
	*)	if [ "${rc}" -ne 124 ]; then
			say "OPNsense's reload of its interfaces did not finish (rc.reload_all exited ${rc}); not taken up in place"
			exit 1
		fi ;;
	esac
fi
hb_alive 120
hb=$?
if [ "${hb}" -ne 1 ]; then
	answers="the fast path answers again"
	[ "${hb}" -eq 2 ] && answers="this fast path is asked no heartbeat, and the driver's bring-up finished"
	# a network agent that was not there above, before the fast path answered, is asked for again
	if [ "${FAMILY}" = armada ] && ! agent_there; then
		say "${answers}, but the network agent has not come, or answers nothing; no front port works"
		exit 1
	fi
	# and a recovery for the front ports is done once one works
	if [ "${FOR}" = ports ] && ! ports_there; then
		say "${answers}, but none has come up in ${AGENT_WAIT} s; no front port works"
		exit 1
	fi
	say "${answers}: taken up in place in $(since) s${reload_warning}"
	# The Intrusion Detection first, once the interfaces are reloaded and the fast path answers: in
	# Netmap mode on a front port it stays on the rings of the ports this recovery destroyed - 30,000
	# errors a second at 98 % CPU and the traffic uninspected until restarted by hand (#1153, item M1,
	# 2026-11-11). ids-ports.sh restarts it then, or starts the one ended above again (#1512), and only then;
	# its line, if it has one, is said here.
	step 90 "the Intrusion Detection's restart (ids-ports.sh)"
	ids=$(/bin/sh ${LIB}/xgs/ids-ports.sh 2>/dev/null)
	step
	IDS_AWAY=
	[ -n "${ids}" ] && say "${ids}"
	# The management link last, in the background as at boot: the coprocessor's end lost its address
	# with its reset, and what gives it one (mgmt-link.sh coprocessor, xgs.inc) runs at boot only -
	# the first XGS 3300's link stayed down after it was taken up in place on 2026-10-26.
	daemon -f /bin/sh ${LIB}/npuctl/mgmt-link.sh coprocessor
	# And the switch ports' frame limit set again, as the start hook does at boot (09-xgs-switch-jumbo),
	# behind the link: switch-jumbo.sh waits for the link while its address is being given, rather than
	# taking the console, so the link is begun a moment before.
	sleep 1
	daemon -f /bin/sh ${LIB}/xgs/switch-jumbo.sh
	say "the switch ports' frame limit is set again in the background (switch-jumbo.sh)"
	# And the switch's queues a plugin asked for, which the coprocessor's boot erased with the rest of
	# the switch's registers: set again after the frame limit, as the start hook does at boot
	# (11-xgs-switch-qos), when a plugin has left its settings file - or, with none, what a put-back
	# could not finish put back.
	if { [ -f /var/db/os-xgs-npu/switch-qos.json ] || [ -f /var/db/os-xgs-npu/switch-qos.state ]; } &&
	    [ -f ${LIB}/xgs/switch_qos.py ]; then
		daemon -f /usr/local/bin/python3 ${LIB}/xgs/switch_qos.py reapply --boot
		say "the switch's queues are set again in the background (switch_qos.py)"
	fi
	# And the PoE ports the owner switched off or holds to 15.4 W: the coprocessor's reset puts every one back on,
	# at 30 W. By the start hook, which looks itself whether there are any and goes to the background.
	POE=/usr/local/etc/rc.syshook.d/start/66-xgs-poe
	[ -x "${POE}" ] && "${POE}"
	exit 0
fi
say "the fast path did not answer within 120 s of the driver coming up"
exit 1
