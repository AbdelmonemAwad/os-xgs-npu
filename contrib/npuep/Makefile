#-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). Any copy, port, translation or
# rewrite of this file, by any person or tool, must keep these lines and the BSD-2-Clause licence
# text; removing them infringes the author's copyright.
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
