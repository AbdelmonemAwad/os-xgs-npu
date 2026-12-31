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
#
# Read the coprocessor's fast-path counters and print them with their names.
#
# The far side answers rpc command 44 with an array of 64-bit values and no names at all, so a bare
# dump is a column of integers whose meaning has to be remembered. The names, and how many of the
# array's 255 entries carry one, belong to the vendor version the coprocessor runs: the driver
# says which in rpc.sfos, and fpcntr-names-sfos<that>.txt holds its enum in order - 176 on vendor version 21,
# 182 on 22, 184 on 23. With it, a diff reads like a sentence - TX_DROP_QUEUE_FULL rose by three
# million, TX_WIRE_ERR by seventy-six - and that sentence is usually the whole diagnosis. The driver
# moves the command's number to the coprocessor's own (rpc.cmd_shift), so 44 is right on all three.
# When the version is not known, all 255 are printed by index, with no name.
#
# Usage:
#   octep-fpcnt.sh              every counter that is not zero, with its name
#   octep-fpcnt.sh -a           all of them, including the zeros
#   octep-fpcnt.sh -s FILE      write a snapshot for -d to compare against
#   octep-fpcnt.sh -d FILE      print only what moved since that snapshot
#   octep-fpcnt.sh -z           zero them on the coprocessor first, so a measurement starts there
#                               (rpc.counters_clear; discovery 13), then print what is not zero
#
# NAMES overrides the list; by default it is the one next to this script for the driver's sfos.
#
# num_entries MUST be set or the far side answers nothing. Never pass C to a counter read.
#
set -u

# One command through the driver's rpc sysctls at a time. They are one set - rpc.cmd and its range
# staged, rpc.post, the answer's buffer in rpc.buf - and scripts/xgs/offload.sh stages the offload
# gate, command 2, in the same rpc.cmd. Until 2026-11-06 nothing kept the two apart, and a read here
# staged between that write's rpc.cmd and its rpc.post had itself posted in the gate's place. Both
# stage under this lock now, waited for up to thirty seconds.
RPC_LOCK=${RPC_LOCK:-/var/run/xgs-octep-rpc.lock}
if [ -z "${OCTEP_RPC_LOCKED:-}" ]; then
	OCTEP_RPC_LOCKED=1 exec /usr/bin/lockf -k -t 30 "$RPC_LOCK" /bin/sh "$0" "$@"
fi

DEV=${DEV:-dev.octep.0}
mode=nonzero
file=

while [ $# -gt 0 ]; do
	case $1 in
	-a) mode=all ;;
	-s) mode=save; file=${2:?-s needs a file}; shift ;;
	-d) mode=diff; file=${2:?-d needs a file}; shift ;;
	# the workers take the clear off its ring on their own time: measured, zero within a second
	-z) sysctl "$DEV".rpc.counters_clear=1 > /dev/null || {
		echo "the coprocessor did not take the clear (rpc.counters_clear)" >&2; exit 1; }
	    sleep 2 ;;
	*) echo "usage: $(basename "$0") [-z] [-a | -s FILE | -d FILE]" >&2; echo "octep-fpcnt.sh, from os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu)" >&2; exit 2 ;;
	esac
	shift
done

sfos=$(sysctl -n "$DEV".rpc.sfos 2>/dev/null || echo 0)
NAMES=${NAMES:-$(dirname "$0")/fpcntr-names-sfos${sfos}.txt}
if [ -r "$NAMES" ]; then
	TOTAL=$(grep -c '^[0-9]' "$NAMES")
else
	echo "the coprocessor's software is not one this tool has names for (rpc.sfos $sfos):" \
	    "every entry is printed by its index alone" >&2
	NAMES=/dev/null
	TOTAL=255
fi

# The answer is read from rpc.last, which the driver copies under the lock it sends every command with.
# The buffer it came in (rpc.buf) is one for every command, the driver's own among them: until
# 2026-12-31 it was read here from memory after the answer, and with connections being made it held
# another command's bytes by then in 197 of 2,729 reads, so a counter read 4,611,686,100,031,767,000.
# When another command has been answered since ours, rpc.last names it, and ours is sent again.
read_counters() {
	tries=0
	while [ "$tries" -lt 50 ]; do
		tries=$((tries + 1))
		sysctl "$DEV".rpc.cmd=44 "$DEV".rpc.s_index=0 "$DEV".rpc.e_index=$((TOTAL - 1)) \
		       "$DEV".rpc.num_entries="$TOTAL" "$DEV".rpc.req_flags=0 > /dev/null || return 1
		sysctl "$DEV".rpc.post=1 > /dev/null || return 1
		reply=$(sysctl -n "$DEV".rpc.last)
		case $reply in
		*"cmd 44 "*"rc 0x0000"*)
			# "[index] hexadecimal decimal", without the ones that are zero
			echo "$reply" | awk -v total="$TOTAL" '
				/^ *\[/ { gsub(/[][]/, " "); v[$1] = $3 }
				END { for (i = 0; i < total; i++) print i " " ((i in v) ? v[i] : 0) }'
			return 0 ;;
		*"cmd 44 "*) echo "$reply" | sed -n '3p' >&2; return 1 ;;
		esac
	done
	echo "another command was answered after each of $tries reads" >&2
	return 1
}

now=$(read_counters) || exit 1

case $mode in
save)
	echo "$now" > "$file"
	echo "snapshot of $TOTAL counters written to $file"
	;;
diff)
	[ -r "$file" ] || { echo "cannot read $file" >&2; exit 1; }
	echo "$now" | join "$file" - |
	awk -v names="$NAMES" '
		BEGIN { while ((getline line < names) > 0) if (line !~ /^#/) { split(line, f, " "); n[f[1]] = f[2] } }
		$2 != $3 { printf "%4d  %-48s %+14d   (%s -> %s)\n", $1, (($1 in n) ? n[$1] : "-"), $3 - $2, $2, $3 }'
	;;
*)
	echo "$now" |
	awk -v names="$NAMES" -v all="$mode" '
		BEGIN { while ((getline line < names) > 0) if (line !~ /^#/) { split(line, f, " "); n[f[1]] = f[2] } }
		all == "all" || $2 != 0 { printf "%4d  %-48s %20d\n", $1, (($1 in n) ? n[$1] : "-"), $2 }'
	;;
esac
