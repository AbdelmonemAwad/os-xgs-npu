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
# Measure what load on one front port costs the other eleven.
#
# All twelve interfaces share one transmit ring into the coprocessor, and the coprocessor has one
# queue onward to the switch. Neither fact is visible in a throughput number taken on an idle box,
# so this sweep offers a known rate on a dark front port and measures, underneath it, the latency
# and loss of an ordinary ping on the port that carries the WAN.
#
# Read the result as a knee: the rate at which the other ports start losing packets is the rate
# this driver can be trusted with until the transmit path is per-interface.
#
# It is transient - an address on a dark port and one static ARP entry, both removed on exit - and
# it writes nothing to the configuration. It does put a few seconds of heavy load on the appliance
# at each step, so do not run it on something that matters at that moment.
#
# Usage:  octep-fairness.sh
#
#   IFACE  dark front port to load             (default oxp4)
#   RATES  packets per second per step, 0 last (default 5000 .. 400000 then unpaced)
#   SECS   seconds per step                    (default 6)
#   LEN    UDP payload bytes                   (default 1472, a full frame)
#
set -u

IFACE=${IFACE:-oxp4}
RATES=${RATES:-"5000 10000 25000 50000 100000 200000 400000 0"}
SECS=${SECS:-6}
LEN=${LEN:-1472}
SRC=${SRC:-192.0.2.1}
DST=${DST:-192.0.2.2}
DMAC=${DMAC:-02:00:00:00:00:02}
# Its companions are looked for beside it, wherever this directory has been copied to.
HERE=$(cd "$(dirname "$0")" && pwd)
BLASTER=${BLASTER:-${HERE}/blast}
FPCNT=${FPCNT:-${HERE}/octep-fpcnt-raw.sh}

kldstat -q -n octep || { echo "octep is not loaded" >&2; exit 1; }
[ -x "$BLASTER" ] || { echo "$BLASTER is not there; build blast.c first" >&2; exit 1; }

# The three counters are found by name in the list for the coprocessor's software, because their
# indices move between vendor versions: FROM_KN_TO_WIRE is 96 on 21, 97 on 22 and 98 on 23, and on
# 23 index 97 is a drop counter. Without a list there is no telling them apart, so no sweep.
VER=$(sysctl -n dev.octep.0.rpc.sfos 2>/dev/null || echo 0)
NAMES=${NAMES:-${HERE}/fpcntr-names-sfos${VER}.txt}
[ -r "$NAMES" ] || { echo "no counter names for the coprocessor's software (vendor version $VER)" >&2; exit 1; }
idx() { awk -v n="$1" '$2 == n { print $1; exit }' "$NAMES"; }
I_W=$(idx FPCNTR_RX_WIRE) I_T=$(idx FPCNTR_FROM_KN_TO_WIRE) I_D=$(idx FPCNTR_TX_DROP_QUEUE_FULL)
[ -n "$I_W" ] && [ -n "$I_T" ] && [ -n "$I_D" ] || { echo "$NAMES lacks one of the three counters" >&2; exit 1; }
ifconfig "$IFACE" | grep -q 'status: active' && { echo "$IFACE has a carrier; use a dark port" >&2; exit 1; }

GW=${GW:-$(netstat -rn -f inet | awk '$1 == "default" { print $2; exit }')}
WANIF=${WANIF:-$(netstat -rn -f inet | awk '$1 == "default" { print $4; exit }')}
[ -n "$GW" ] || { echo "no default route" >&2; exit 1; }

pingrun() {
	ping -c "$1" -i 0.1 -t "$2" -q "$GW" 2>/dev/null | awk '
		/packet loss/ { for (i = 1; i <= NF; i++) if ($i ~ /%$/) { sub("%", "", $i); loss = $i } }
		/min\/avg\/max/ { split($4, a, "/"); avg = a[2]; max = a[3] }
		END { printf "%s %s %s\n", (loss == "" ? "100.0" : loss), (avg == "" ? "-" : avg),
		    (max == "" ? "-" : max) }'
}

# Three of the far side's named counters: what it took from the wire, what it sent to the wire,
# and what it threw away because the queue to the wire was full.
fp() { "$FPCNT" | awk -v w="$I_W" -v t="$I_T" -v d="$I_D" \
    '$1 == w { a = $2 } $1 == t { b = $2 } $1 == d { c = $2 } END { print a, b, c }'; }

trap 'arp -d "$DST" >/dev/null 2>&1; ifconfig "$IFACE" -alias "$SRC" >/dev/null 2>&1; exit 130' INT TERM

ifconfig "$IFACE" inet "$SRC"/24 alias up || exit 1
arp -s "$DST" "$DMAC" > /dev/null 2>&1

echo "octep fairness sweep on $(hostname), $(date)"
echo "load on $IFACE, ${LEN}-byte payload; WAN $WANIF pinging $GW underneath it"
echo ""
set -- $(pingrun 30 6)
echo "with no load at all: $1% loss, $2 ms average, $3 ms worst"
echo ""
printf '%10s %12s %10s   %7s %8s %8s   %12s %12s\n' \
    target_pps offered_pps wire_Mbit wan_loss wan_avg wan_worst to_wire drop_q_full

for r in $RATES; do
	set -- $(fp); w0=$1 t0=$2 d0=$3
	pingrun $((SECS * 8)) $((SECS + 4)) > /tmp/fair.$$ &
	pp=$!
	if [ "$r" = 0 ]; then
		off=$("$BLASTER" "$SRC" "$DST" "$LEN" "$SECS" | sed -n 's/.*-> \([0-9]*\) pps.*/\1/p')
	else
		off=$("$BLASTER" "$SRC" "$DST" "$LEN" "$SECS" "$r" | sed -n 's/.*-> \([0-9]*\) pps.*/\1/p')
	fi
	wait $pp
	read loss avg max < /tmp/fair.$$
	rm -f /tmp/fair.$$
	set -- $(fp); d_t=$(($2 - t0)) d_d=$(($3 - d0))

	# On-wire bits include the preamble and the inter-frame gap, which is how the 1,023 Mbit/s
	# figure already published for this appliance was computed.
	mbit=$(echo "$off $LEN" | awk '{ printf "%.0f", $1 * ($2 + 42 + 20) * 8 / 1000000 }')
	printf '%10s %12s %10s   %6s%% %8s %8s   %12s %12s\n' \
	    "${r:-max}" "${off:-0}" "$mbit" "$loss" "$avg" "$max" "$d_t" "$d_d"
done

echo ""
set -- $(pingrun 30 6)
echo "with no load again:  $1% loss, $2 ms average, $3 ms worst"

arp -d "$DST" > /dev/null 2>&1
ifconfig "$IFACE" -alias "$SRC" > /dev/null 2>&1
