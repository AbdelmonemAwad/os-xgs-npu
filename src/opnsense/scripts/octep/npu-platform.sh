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
# Read the coprocessor's platform database - its own board file, with whatever expansion module is
# fitted already folded in - from the coprocessor, and keep it for ports.py.
#
#   npu-platform.sh [output file]       default /var/db/os-xgs-npu/npu-platform.txt
#
# WHY THE CONSOLE. The coprocessor builds this database at every boot from the board file and the
# fitted module's VPD (the vendor's xgs-platform-init): every port's name as printed on the metal,
# its logical-interface number and its speed, and each slot's assembly number. Nothing the host
# reaches over PCIe carries it - NetAgent knows a port's tag and its address and not its name - and
# the console is the one place it can be read without running anything new on the coprocessor:
# `xgs-platform` is the vendor's own read tool, and nothing here writes.
#
# ASKED THROUGH npu-run.sh, AS EVERY OTHER READER. It takes the management link's ssh when that answers
# and the coprocessor's root console otherwise - logged in only if the prompt asks, and out again - under
# the console's one lock, with the console's logger (console_log.py) standing aside and what the
# coprocessor printed kept in its log, and it keeps the watch's URGENT mark (feeder.py). Until 2026-11-06
# this typed on the console itself, without that lock - which switch-jumbo.sh, mgmt-link.sh's tells and
# every npu-run.sh session hold - and with the logger left reading the port: its check for another
# reader looked for 'cat /dev/cuau2', which the logger is not, so the answer could go to the logger or
# its keystrokes into another caller's session.
#
# TAKEN ONLY WHOLE. The coprocessor sends the database sorted and its checksum behind it, and a reading
# is taken when the sum of what arrived is that one; otherwise it is asked again, up to five times. Until
# 2027-01-01 the first reading with one good line in it was taken. In 7 of a second XGS 3300's 26 starts
# between 2026-12-30 and then, two stretches of about 100 characters had not arrived over the console - 413
# lines of 421 - and two of its module's ports came up as Ext3 and Ext4 in place of A4 and A3: their lines
# were in the gap, and ports.py names a port it finds no line for by its tag (#1575).
#
# TWO READINGS MAKE ONE. A gap falls elsewhere in the next reading, so the lines two readings have in
# common fill what each has lost; they are taken when the sum says that they are all of them. A
# coprocessor without cksum gives no sum: two readings that are the same are taken there, and what an earlier
# start left here counts as one.
#
# THE SUM FIRST. Every session of the console takes some seven seconds, whatever it brings, and the second XGS
# 3300 needed three of them in each start of 2027-01-01: front ports after 107 s in place of 85. So the sum of
# what an earlier start left here goes along with the question. Where the coprocessor's is the same it answers
# that sum and nothing else, and the file stays: one short session. The lines come where the sums differ, at a
# first start, with another module, or behind a reading that was not whole.
#
# Where nothing whole comes of five readings, the longest is taken as before, and that is said. Waited
# for up to 30 s behind another session at each. Exits 1 and writes nothing when none answers, and
# ports.py then reads what an earlier start left here, or falls back to what it can derive without a name.

OUT=${1:-/var/db/os-xgs-npu/npu-platform.txt}
RUN=/usr/local/opnsense/scripts/xgs/npu-run.sh
TRIES=5
KEPT=none
[ -s "${OUT}" ] && KEPT=$(cksum < "${OUT}")
# Run on the coprocessor. Sorted by bytes, as it is here, so that lines joined from two readings stand in
# the order they were summed in.
ASK='p=$(xgs-platform | grep "^npu0\." | LC_ALL=C sort -u); s=$(printf "%s\n" "$p" | cksum); '
ASK=${ASK}'[ "$s" = "'${KEPT}'" ] || printf "%s\n" "$p"; printf "%s\n" "$s"'

mkdir -p "$(dirname "${OUT}")"
T=${OUT}.new
# a pattern of its own names only: nothing else in the folder begins with the file's name and .new
trap 'rm -f "${T}" "${T}".[0-9] "${T}.sums" "${T}.both"' EXIT
rm -f "${T}" "${T}".[0-9] "${T}.sums" "${T}.both"

take() {	# the file with the database, and how it came about
	mv "$1" "${OUT}"
	echo "npu-platform: $(grep -c . "${OUT}") keys in ${OUT}$2"
	exit 0
}
left() {	# what an earlier start left is what the coprocessor has
	echo "npu-platform: $(grep -c . "${OUT}") keys in ${OUT}, as an earlier start left them"
	exit 0
}
whole() {	# is this file's sum one the coprocessor has sent?
	[ -s "$1" ] && [ -s "${T}.sums" ] && grep -qxF "$(cksum < "$1")" "${T}.sums"
}

try=0
got=0
best=""
while [ ${try} -lt ${TRIES} ]; do
	try=$((try + 1))
	[ ${try} -eq 1 ] || sleep "${NPU_PLATFORM_PAUSE:-3}"
	# npu-run.sh's own reason, when it gives one, goes to stderr - the bring-up's log
	answer=$(NPU_RUN_WAIT=30 /bin/sh "${RUN}" 8 "${ASK}") || continue
	printf '%s\n' "${answer}" | grep -qxF "${KEPT}" && left
	printf '%s\n' "${answer}" | grep '^npu0\.' > "${T}" || continue
	printf '%s\n' "${answer}" | grep -x '[0-9][0-9]* [0-9][0-9]*' >> "${T}.sums"
	whole "${T}" && take "${T}" ""
	[ ! -s "${T}.sums" ] && cmp -s "${T}" "${OUT}" && left
	got=$((got + 1))
	mv "${T}" "${T}.${got}"
	if [ ${got} -gt 1 ]; then
		cat "${T}".[0-9] | LC_ALL=C sort | uniq -d > "${T}.both"
		whole "${T}.both" && take "${T}.both" ", joined from ${got} readings"
		[ ! -s "${T}.sums" ] && cmp -s "${T}.$((got - 1))" "${T}.${got}" && take "${T}.${got}" ", twice the same"
	fi
	echo "npu-platform: a reading of $(grep -c . "${T}.${got}") lines is not whole; asked again" >&2
	if [ -z "${best}" ] || [ "$(grep -c . "${T}.${got}")" -gt "$(grep -c . "${best}")" ]; then
		best=${T}.${got}
	fi
done
if [ -n "${best}" ]; then
	echo "npu-platform: none of ${got} readings was whole; the longest is taken, and a port whose lines it lacks has a derived name" >&2
	take "${best}" ", not whole"
fi
echo "npu-platform: the coprocessor did not answer in ${TRIES} tries" >&2
exit 1
