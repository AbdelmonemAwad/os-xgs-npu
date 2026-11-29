#!/bin/sh
#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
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
# over, and the CPUs busy. With 1 and connections asked for, some must have been made between sweeps;
# with 0, none may be asked for or made. flow.fast_make is put back as it was found.
#
#   sh contrib/npuep/test-fast-make.sh [seconds] [1|0]
#
# Run it with each setting by turns under the same load to compare them. Exit 0 when every check
# passed, otherwise the number that failed.

secs=${1:-10}
mode=${2:-1}
F=dev.npuep.0.flow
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
# kern.cp_time: user, nice, system, interrupt and idle, summed over the CPUs - what was busy, and the total
busy() { sysctl -n kern.cp_time | awk '{ for (i = 1; i <= NF; i++) { t += $i; if (i % 5 != 0) b += $i } } END { print b, t }'; }

case "${mode}" in 0|1) ;; *) echo "the setting is 1 or 0, not ${mode}"; exit 1 ;; esac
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

was=$(n ${F}.fast_make)
sysctl -q "${F}.fast_make=${mode}" > /dev/null
sleep 1	# a run that began under the old setting has ended
echo "== ${secs} s with flow.fast_make ${mode} (it was ${was}), $(n ${F}.conns) connections in hardware at the start"
rx0=$(n dev.npuep.0.giu.rx_packets); fm0=$(n ${F}.fast_made); am0=$(n ${F}.auto_made)
as0=$(n ${F}.fast_make_asked); tr0=$(n ${F}.fast_make_tries); rf0=$(n ${F}.fast_make_refused)
sp0=$(n ${F}.fast_make_spent); qf0=$(n ${F}.fast_make_qfull); ru0=$(n ${F}.fast_runs)
c=$(busy); b0=${c% *}; t0=${c#* }
sleep "${secs}"
c=$(busy); b1=${c% *}; t1=${c#* }
rx=$(( $(n dev.npuep.0.giu.rx_packets) - rx0 )); fm=$(( $(n ${F}.fast_made) - fm0 ))
am=$(( $(n ${F}.auto_made) - am0 )); as=$(( $(n ${F}.fast_make_asked) - as0 ))
tr=$(( $(n ${F}.fast_make_tries) - tr0 )); rf=$(( $(n ${F}.fast_make_refused) - rf0 ))
sp=$(( $(n ${F}.fast_make_spent) - sp0 )); qf=$(( $(n ${F}.fast_make_qfull) - qf0 ))
ru=$(( $(n ${F}.fast_runs) - ru0 ))
sysctl -q "${F}.fast_make=${was}" > /dev/null

echo "   frames the host took off the coprocessor: ${rx}"
echo "   CPUs busy: $(awk -v b=$((b1 - b0)) -v t=$((t1 - t0)) 'BEGIN { printf "%.1f %%", t ? 100 * b / t : 0 }')"
echo "   made between sweeps ${fm}, by the sweep $((am - fm)); asked for ${as}, tried ${tr}, refused ${rf}," \
    "passed over with the second spent ${sp}, not queued ${qf}; fast task runs ${ru}"
echo "   $(n ${F}.conns) connections in hardware at the end"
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
exit "${fail}"
