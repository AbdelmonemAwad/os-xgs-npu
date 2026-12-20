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
# A TEST for a lab XGS 136 with npuep loaded and flow.auto 1 - never a firewall in service: a new
# connection made between sweeps (flow.fast_make, issue #885).
#
# The sweep made every new connection, once a second, and until it did every frame of the connection
# crossed the host: with a new connection for each HTTP response through the XGS 136, about a million
# frames in ten seconds and its four CPUs a quarter busy (2026-10-29). Now the receive path asks for a
# connection at its 16th frame and the fast task makes it. This checks that the knobs are there with
# their defaults and that the sweep is still one second, then counts one window with flow.fast_make set
# as asked while a load runs through the appliance from outside: the frames the host took off the
# coprocessor, the connections made between sweeps and by the sweep, the attempts refused or passed
# over, the table's churn, and the CPUs busy. With 1 and connections asked for, some must have been
# made between sweeps; with 0, none may be asked for or made. flow.fast_make is put back as it was
# found.
#
# The risk on the appliance is the coprocessor's: every make is two commands on the control channel,
# and with 1 they can come up to 1,600 a second besides the sweep's 256, a rate nobody has measured on
# this family. So the channel and the heartbeat are read before and after the window, and a channel
# that stalled or timed a command out, a heartbeat that went late, stopped or is no longer alive, or a
# coprocessor taken as gone, fails the run whatever the counters say. The answers' average wait in the
# window and the longest since the driver loaded are reported beside it.
#
# The risk to the connections is the other one, and it is not in these counters. On 2026-11-03 a sweep
# ten times a second (flow.period 100) made new connections sooner, and with 1,024 connections kept
# open (keep-alive) 39 to 154 responses failed in three of six runs, and one in a fourth, where three
# runs at flow.period 1000 failed none; with a new connection for each response (closing), one
# response failed in four runs, at flow.period 1000. Why the keep-alive runs failed was not found.
# This change makes a connection sooner still, at its sixteenth frame, so the keep-alive load is the
# one that can show that failure again, and a run that passes on the closing load alone is not the
# plan's "0 failed responses". Run both loads, each with 1 and 0 by turns, and read the failed
# responses at the load's client: this script cannot see them. The frames the host took are held to
# the plan's mark for the closing load only: about 190,000 or fewer in ten seconds.
#
# For the comparison the window also counts the table's churn: connections made, taken out and, of
# those, gone with pf's state (flow.flows' first line, flow.auto_gone), and connections the fast path
# gave back, revived or remade (flow.revived, flow.revive_failed, flow.remade) - the keep-alive runs
# at flow.period 100 revived 14 to 49 connections in their first 20 s, those at 1000 3 to 7.
#
#   sh contrib/npuep/test-fast-make.sh [seconds] [1|0] [close|keepalive]
#
# The third names the load running through the appliance, for the output; without it both notes are
# printed. Exit 0 when every check passed, otherwise the number that failed.

secs=${1:-10}
mode=${2:-1}
load=${3:-}
D=dev.npuep.0
F=${D}.flow
R=${D}.rpc_channel
H=${D}.heartbeat
fail=0

check() {
    if [ "$2" = "$3" ]; then
        printf '  ok    %s\n' "$1"
    else
        printf '  FAIL  %s (%s, not %s)\n' "$1" "$2" "$3"
        fail=$((fail + 1))
    fi
}
n() { sysctl -n "$1" 2>/dev/null || echo 0; }
# rpc_channel.state: its first line is "open", with ", STALLED" once a command went unanswered; its last
# counts the commands, those answered and those timed out
chan() { sysctl -n ${R}.state 2>/dev/null | head -1; }
chan_n() { v=$(sysctl -n ${R}.state 2>/dev/null | sed -n "s/.* $1 \([0-9][0-9]*\).*/\1/p"); echo "${v:-0}"; }
healthy() { l=$(chan); case "${l}" in *STALLED*) echo stalled ;; open*) echo open ;; *) echo "not open" ;; esac; }
# kern.cp_time: user, nice, system, interrupt and idle, summed over the CPUs - what was busy, and the total
busy() { sysctl -n kern.cp_time | awk '{ for (i = 1; i <= NF; i++) { t += $i; if (i % 5 != 0) b += $i } } END { print b, t }'; }
# flow.flows' first line: "... | made N (auto N) taken N gone N | ..." - the connections made and taken
# out have no sysctl of their own
made_taken() {
    sysctl -n ${F}.flows 2>/dev/null | head -1 |
        sed -n 's/.* made \([0-9][0-9]*\) (auto [0-9]*) taken \([0-9][0-9]*\) gone.*/\1 \2/p' | grep . || echo "0 0"
}

case "${mode}" in 0|1) ;; *) echo "the setting is 1 or 0, not ${mode}"; exit 1 ;; esac
case "${load}" in ''|close|keepalive) ;; *) echo "the load is close or keepalive, not ${load}"; exit 1 ;; esac
case "${secs}" in ''|*[!0-9]*) echo "seconds is a number, not ${secs}"; exit 1 ;; esac
kldstat -q -m pci/npuep || { echo "npuep is not loaded - nothing to test"; exit 1; }
sysctl -N "${F}.fast_make" > /dev/null 2>&1 ||
    { echo "this npuep has no flow.fast_make - it predates issue 885's change"; exit 1; }
[ "$(n ${F}.auto)" = 1 ] || { echo "flow.auto is not 1 - nothing is made automatically"; exit 1; }

echo "== the knobs"
check "the sweep is one second (flow.period is kern.hz)" "$(n ${F}.period)" "$(sysctl -n kern.hz)"
check "flow.fast_make_log2 at its default" "$(n ${F}.fast_make_log2)" 4
check "flow.fast_make_per_run at its default" "$(n ${F}.fast_make_per_run)" 16
check "flow.fast_make_per_sec at its default" "$(n ${F}.fast_make_per_sec)" 8000
echo "== the coprocessor before"
check "the control channel is open, not stalled" "$(healthy)" open
check "its fast path answers the heartbeat" "$(sysctl -n ${H}.state 2>/dev/null)" alive
check "the coprocessor is not taken as gone" "$(n ${D}.gone)" 0

was=$(n ${F}.fast_make)
sysctl -q "${F}.fast_make=${mode}" > /dev/null
sleep 1	# a run that began under the old setting has ended
echo "== ${secs} s with flow.fast_make ${mode} (it was ${was}), $(n ${F}.conns) connections in hardware at the start," \
    "load: ${load:-not named}"
c=$(made_taken); mk0=${c% *}; tk0=${c#* }
ag0=$(n ${F}.auto_gone); rv0=$(n ${F}.revived); rvf0=$(n ${F}.revive_failed); rk0=$(n ${F}.remade)
rx0=$(n dev.npuep.0.giu.rx_packets); fm0=$(n ${F}.fast_made); am0=$(n ${F}.auto_made)
as0=$(n ${F}.fast_make_asked); tr0=$(n ${F}.fast_make_tries); rf0=$(n ${F}.fast_make_refused)
sp0=$(n ${F}.fast_make_spent); qf0=$(n ${F}.fast_make_qfull); ru0=$(n ${F}.fast_runs)
cm0=$(chan_n commands); to0=$(chan_n "timed out"); wn0=$(n ${R}.wait_n); ws0=$(n ${R}.wait_us_sum)
wx0=$(n ${R}.wait_us_max); ha0=$(n ${H}.answered); hl0=$(n ${H}.lates); hd0=$(n ${H}.deaths)
hb0=$(n ${D}.heartbeats)
c=$(busy); b0=${c% *}; t0=${c#* }
sleep "${secs}"
c=$(busy); b1=${c% *}; t1=${c#* }
cm=$(( $(chan_n commands) - cm0 )); to=$(( $(chan_n "timed out") - to0 ))
wn=$(( $(n ${R}.wait_n) - wn0 )); ws=$(( $(n ${R}.wait_us_sum) - ws0 )); wx=$(n ${R}.wait_us_max)
ha=$(( $(n ${H}.answered) - ha0 )); hl=$(( $(n ${H}.lates) - hl0 )); hd=$(( $(n ${H}.deaths) - hd0 ))
hb=$(( $(n ${D}.heartbeats) - hb0 ))
rx=$(( $(n dev.npuep.0.giu.rx_packets) - rx0 )); fm=$(( $(n ${F}.fast_made) - fm0 ))
am=$(( $(n ${F}.auto_made) - am0 )); as=$(( $(n ${F}.fast_make_asked) - as0 ))
tr=$(( $(n ${F}.fast_make_tries) - tr0 )); rf=$(( $(n ${F}.fast_make_refused) - rf0 ))
sp=$(( $(n ${F}.fast_make_spent) - sp0 )); qf=$(( $(n ${F}.fast_make_qfull) - qf0 ))
ru=$(( $(n ${F}.fast_runs) - ru0 ))
ag=$(( $(n ${F}.auto_gone) - ag0 )); rv=$(( $(n ${F}.revived) - rv0 ))
rvf=$(( $(n ${F}.revive_failed) - rvf0 )); rk=$(( $(n ${F}.remade) - rk0 ))
c=$(made_taken); mk=$(( ${c% *} - mk0 )); tk=$(( ${c#* } - tk0 ))
sysctl -q "${F}.fast_make=${was}" > /dev/null

# the plan's mark for the closing load: about 190,000 frames in ten seconds, for this window's length
mark=$(( 190000 * secs / 10 ))
case "${load}" in
keepalive)
    echo "   frames the host took off the coprocessor: ${rx} (the plan's mark is for the closing load)" ;;
*)
    only=; [ -z "${load}" ] && only=" (with that load only)"
    echo "   frames the host took off the coprocessor: ${rx}; the mark for the closing load of 2026-11-03 is" \
        "about ${mark} or fewer in ${secs} s - $([ "${rx}" -le "${mark}" ] && echo within it || echo over it)${only}" ;;
esac
echo "   CPUs busy: $(awk -v b=$((b1 - b0)) -v t=$((t1 - t0)) 'BEGIN { printf "%.1f %%", t ? 100 * b / t : 0 }')"
echo "   made between sweeps ${fm}, by the sweep $((am - fm)); asked for ${as}, tried ${tr}, refused ${rf}," \
    "passed over with the second spent ${sp}, not queued ${qf}; fast task runs ${ru}"
echo "   the table's churn: made ${mk}, taken out ${tk}, of them gone with pf's state ${ag}; given back by the" \
    "fast path and revived ${rv}, revivals not taken ${rvf}, remade ${rk}"
echo "   $(n ${F}.conns) connections in hardware at the end"
if [ "${wn}" -gt 0 ]; then avg="$((ws / wn)) us on average for an answer"; else avg="no answer waited for"; fi
echo "   the control channel: ${cm} commands, ${to} timed out, ${avg}; the longest wait since the driver" \
    "loaded ${wx0} us before, ${wx} us after"
echo "   the heartbeat: ${ha} answered, ${hl} late, ${hd} stopped; the host's own beats ${hb}"
echo "== the coprocessor after"
check "the control channel is still open, not stalled" "$(healthy)" open
check "no command timed out in the window" "${to}" 0
check "its fast path still answers the heartbeat" "$(sysctl -n ${H}.state 2>/dev/null)" alive
check "the heartbeat went neither late nor stopped in the window" "${hl} ${hd}" "0 0"
check "the coprocessor is not taken as gone" "$(n ${D}.gone)" 0
check "the host kept beating" "$([ "${hb}" -gt 0 ] && echo yes || echo no)" yes
# a beat every heartbeat.period_ms (5000 by default): a window of two periods holds an answer
hp=$(n ${H}.period_ms)
if [ "${hp}" -gt 0 ] && [ $((secs * 1000)) -ge $((2 * hp)) ]; then
    check "the fast path answered beats in the window" "$([ "${ha}" -gt 0 ] && echo yes || echo no)" yes
fi
if [ "${mode}" = 1 ]; then
    if [ "${as}" -gt 0 ]; then
        check "with connections asked for, some made between sweeps" "$([ "${fm}" -gt 0 ] && echo yes || echo no)" yes
    else
        echo "  --    nothing was asked for: no load of new connections ran through the appliance"
    fi
else
    check "flow.fast_make 0: nothing asked for" "${as}" 0
    check "flow.fast_make 0: nothing made between sweeps" "${fm}" 0
fi
check "flow.fast_make put back" "$(n ${F}.fast_make)" "${was}"

[ "${fail}" -eq 0 ] && echo "== every check passed" || echo "== ${fail} check(s) failed"
# what this script cannot see, and what the plan's 0 failed responses needs
case "${load}" in
close)
    echo "== failed responses: read them at the load's client, 0 wanted; and run the keep-alive load too," \
        "with 1 and 0 by turns - the closing load alone does not answer for it" ;;
keepalive)
    echo "== failed responses: read them at the load's client, 0 wanted with 1 as with 0 - on 2026-11-03" \
        "this load failed 39 to 154 in three of six runs with the sweep ten times a second" ;;
*)
    echo "== failed responses: read them at the load's client, 0 wanted; the plan needs both loads, closing" \
        "and keep-alive, each with 1 and 0 by turns - on 2026-11-03 keep-alive runs failed up to 154," \
        "closing ones 1" ;;
esac
exit "${fail}"
