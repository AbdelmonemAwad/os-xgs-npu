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
# Run by pkg(8) as root after the files are gone.
#
# hidraw_load is left in loader.conf.local: harmless, possibly not ours, and removing somebody
# else's line is worse than leaving one behind.
#
# The family's plugins back in their own sections, now that the XGS section's menu file is gone:
# each writes its menu file again (scripts/<plugin>/place-menu.sh).
for s in /usr/local/opnsense/scripts/*/place-menu.sh; do
	[ -f "${s}" ] && /bin/sh "${s}" > /dev/null 2>&1 || true
done
rm -f /var/lib/php/tmp/opnsense_menu_cache.xml /tmp/opnsense_menu_cache.xml
exit 0
