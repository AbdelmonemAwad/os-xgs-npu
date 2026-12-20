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

# Built on the appliance, against kernel sources unpacked into /usr/src:
#
#	make SYSDIR=/usr/src/sys
#
# Not built by the installer and not packaged. See docs/npuep/porting-notes.md - a headers-only
# subset of the source tree is not enough, and preloading the result from loader.conf would
# not work on this hardware even if it were.
#
KMOD	= npuep
SRCS	= npuep.c npumgmt.c npugiu.c npunwa.c npurpc.c npuflow.c npupf.c npunhop.c npuipsec.c npuips.c \
	  device_if.h bus_if.h pci_if.h opt_inet.h

.include <bsd.kmod.mk>
