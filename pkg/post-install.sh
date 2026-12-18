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
# Run by pkg(8) as root after the files are in place.
set -e

# The family's plugins into the XGS section, which this package's menu file has just made: each
# writes its own menu file (scripts/<plugin>/place-menu.sh). Before the board check below, which
# leaves early on a board that is not an ARMADA one.
for s in /usr/local/opnsense/scripts/*/place-menu.sh; do
	[ -f "${s}" ] && /bin/sh "${s}" > /dev/null 2>&1 || true
done

# hidraw is for the ARMADA reset bridge, and only on a board this project has been run on - see
# src/opnsense/scripts/xgs/board.sh. On the XGS 3300 the MCP2210 that node would reach is wired to the
# coprocessor's reset and boot flash.
case "$(/bin/sh /usr/local/opnsense/scripts/xgs/board.sh 2>/dev/null)" in
*" armada"|*" armada rnd")
	;;
*)
	exit 0
	;;
esac

# Written literally: the old printf '%cYES%c' 34 34 printed the first character of "34" and left
# hidraw_load=3YES3, which the loader reads as not-YES. A line in that form is replaced.
if ! grep -q '^hidraw_load="YES"$' /boot/loader.conf.local 2>/dev/null; then
    if [ -f /boot/loader.conf.local ]; then
        sed -i '' '/^hidraw_load=/d' /boot/loader.conf.local
    fi
    echo 'hidraw_load="YES"' >> /boot/loader.conf.local
fi
kldstat -q -m hidraw || kldload hidraw 2>/dev/null || true

# Deliberately does NOT release the NPU here. An install should not change what the hardware is
# doing until the next boot, when the hook runs in a context where its output is logged and the
# machine is in a known state.
exit 0
