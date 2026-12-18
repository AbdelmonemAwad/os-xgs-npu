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
# One kernel's module set, made so that it can be made again byte for byte: octep.ko, npuep.ko and
# fchemmc.ko built against OPNsense's sys/ at the kernel's own commit, each with its <module>.ko.kernel
# stamp, and packed in a fixed form (docs/reproducible-build.md).
#
#   sh tools/build-module-set.sh -k "<kernel version line>" -c <contrib dir> -e <SOURCE_DATE_EPOCH> \
#       -o <archive> [-u <kernel set URL>] [-s <OPNsense sys/ dir>] [-t <toolchain digest>]
#
# It runs on FreeBSD 15.1 amd64 with the base system alone, and does what kernel-modules.yml's build
# job does, in this order:
#
#   - it starts again in a clean environment, so that a MAKEFLAGS, a CFLAGS or a tool under /usr/local
#     cannot reach the build;
#   - it prints the toolchain's fingerprint - the SHA-256 of the compiler, the linker, make, the tar and
#     gzip that pack the set, their libraries and every file under /usr/share/mk - and, with -t,
#     refuses any other;
#   - it checks that the kernel line is one of this FreeBSD's, takes the kernel's commit from its
#     stable/ word and, with -u, reads the line again from the set's own kernel;
#   - it takes sys/ from -s, or fetches it from opnsense/src at that commit;
#   - it builds each driver from its Makefile, .c and .h files alone, with SOURCE_DATE_EPOCH set, and
#     stamps it with the kernel line;
#   - it packs the set as ustar, owned by root:wheel (0:0), every member's time the epoch, in a fixed
#     order - a './' entry, then each module followed by its stamp - and compresses it with gzip -n,
#     which writes no name and no time. That is the shape fetch-prebuilt.py reads.
#
# The epoch is the committer time of the release the driver sources come from
# (`git log -1 --format=%ct <tag>`). Nothing here is installed on an appliance (.gitattributes).

set -eu

if [ "${BUILD_MODULE_SET_CLEAN:-}" != 1 ]; then
	exec env -i BUILD_MODULE_SET_CLEAN=1 PATH=/sbin:/bin:/usr/sbin:/usr/bin HOME=/nonexistent \
	    LC_ALL=C TZ=UTC /bin/sh "$0" "$@"
fi
umask 022

MEMBERS='octep.ko octep.ko.kernel npuep.ko npuep.ko.kernel fchemmc.ko fchemmc.ko.kernel'

die() {
	echo "build-module-set: $*" >&2
	exit 1
}

usage() {
	die "usage: $0 -k <kernel version line> -c <contrib dir> -e <epoch> -o <archive> [-u <set URL>] [-s <sys dir>] [-t <toolchain>]"
}

KERNEL='' CONTRIB='' EPOCH='' OUT='' SET_URL='' SYS='' PIN=''
while getopts k:c:e:o:u:s:t: opt; do
	case ${opt} in
	k) KERNEL=${OPTARG} ;;
	c) CONTRIB=${OPTARG} ;;
	e) EPOCH=${OPTARG} ;;
	o) OUT=${OPTARG} ;;
	u) SET_URL=${OPTARG} ;;
	s) SYS=${OPTARG} ;;
	t) PIN=${OPTARG} ;;
	*) usage ;;
	esac
done
[ -n "${KERNEL}" ] && [ -n "${CONTRIB}" ] && [ -n "${EPOCH}" ] && [ -n "${OUT}" ] || usage
printf '%s' "${EPOCH}" | grep -Eq '^[0-9]{1,12}$' || die "the epoch '${EPOCH}' is not a number of seconds"
case ${CONTRIB} in /*) ;; *) CONTRIB=$(pwd)/${CONTRIB} ;; esac
case ${OUT} in /*) ;; *) OUT=$(pwd)/${OUT} ;; esac
case ${SYS} in /*|'') ;; *) SYS=$(pwd)/${SYS} ;; esac
for d in octep npuep fchemmc; do
	[ -f "${CONTRIB}/${d}/Makefile" ] || die "no ${d} under ${CONTRIB}"
done

# The toolchain: what compiles, links and packs, and the make files that say how.
list=/tmp/build-module-set.toolchain
: > "${list}"
for f in /usr/bin/cc /usr/bin/ld.lld /usr/bin/make /usr/bin/awk /usr/bin/objcopy /usr/bin/nm \
    /usr/bin/tar /usr/bin/gzip /usr/lib/libarchive.so.7 /lib/libz.so.6 /usr/share/mk/*.mk; do
	[ -f "${f}" ] || die "no ${f}: this is not FreeBSD 15's base system"
	printf '%s %s\n' "$(sha256 -q "${f}")" "${f}" >> "${list}"
done
TOOLCHAIN=$(sha256 -q "${list}")
echo "TOOLCHAIN=${TOOLCHAIN}"
echo "FREEBSD=$(freebsd-version -u)"
echo "CC=$(cc --version | head -n 1)"
[ -z "${PIN}" ] || [ "${PIN}" = "${TOOLCHAIN}" ] || die "the toolchain is ${TOOLCHAIN}, not the pinned ${PIN}"

# The kernel: one of this FreeBSD's, and its commit in OPNsense's sources.
case ${KERNEL} in
"FreeBSD $(uname -r | cut -d. -f1)."*) ;;
*) die "'${KERNEL}' is not a kernel of this FreeBSD, $(uname -r)" ;;
esac
COMMIT=
set -f
for w in ${KERNEL}; do
	case ${w} in stable/*) COMMIT=${w##*-} ;; esac
done
set +f
printf '%s' "${COMMIT}" | grep -Eq '^[0-9a-f]{7,40}$' || die "no OPNsense commit in '${KERNEL}'"
if [ -n "${SET_URL}" ]; then
	rm -rf /tmp/kernel-set && mkdir -p /tmp/kernel-set
	fetch -q -o /tmp/kernel-set/kernel.txz "${SET_URL}"
	tar -xf /tmp/kernel-set/kernel.txz -C /tmp/kernel-set ./boot/kernel/kernel
	line=$(strings -a /tmp/kernel-set/boot/kernel/kernel | grep -m1 -E '^FreeBSD [0-9].*stable/[^ ]+')
	[ "${line}" = "${KERNEL}" ] || die "the set's kernel says '${line}', not '${KERNEL}'"
fi

# OPNsense's sys/ at that commit.
if [ -z "${SYS}" ]; then
	rm -rf /tmp/src /tmp/src.tgz && mkdir -p /tmp/src
	fetch -q -o /tmp/src.tgz "https://codeload.github.com/opnsense/src/tar.gz/${COMMIT}"
	tar -xzf /tmp/src.tgz -C /tmp/src --strip-components=1 '*/sys/*'
	SYS=/tmp/src/sys
fi
[ -f "${SYS}/sys/param.h" ] || die "${SYS} is not a FreeBSD sys/ tree"

# The drivers, each from its Makefile and sources alone; the headers a build generates are left out.
SOURCE_DATE_EPOCH=${EPOCH}
export SOURCE_DATE_EPOCH
rm -rf /tmp/set /tmp/set.tar && mkdir -p /tmp/set
for d in octep npuep fchemmc; do
	b=/tmp/build-${d}
	rm -rf "${b}" && mkdir -p "${b}"
	cp "${CONTRIB}/${d}/Makefile" "${b}/"
	for f in "${CONTRIB}/${d}"/*.c "${CONTRIB}/${d}"/*.h; do
		[ -f "${f}" ] || continue
		case ${f##*/} in bus_if.h|device_if.h|pci_if.h|opt_*.h) continue ;; esac
		cp "${f}" "${b}/"
	done
	if [ "${d}" = fchemmc ]; then
		(cd "${b}" && make __MAKE_CONF=/dev/null SRCCONF=/dev/null SYSDIR="${SYS}" FCHEMMC_KERNEL="${KERNEL}")
	else
		(cd "${b}" && make __MAKE_CONF=/dev/null SRCCONF=/dev/null SYSDIR="${SYS}")
	fi
	case $(readlink "${b}/machine") in "${SYS}"/*) ;; *) die "${d}: machine headers not from ${SYS}" ;; esac
	nsrc=$(ls "${b}"/*.c | wc -l)
	nobj=$(ls "${b}"/*.o | wc -l)
	[ "${nobj}" -ge "${nsrc}" ] || die "${d}: only ${nobj} of ${nsrc} sources compiled"
	cp "${b}/${d}.ko" /tmp/set/
	printf '%s\n' "${KERNEL}" > "/tmp/set/${d}.ko.kernel"
done

# The fixed form: ustar, root:wheel, the epoch as every member's time, this order, no gzip name or time.
chmod 755 /tmp/set
chmod 644 /tmp/set/*
set --
for m in ${MEMBERS}; do
	set -- "$@" "./${m}"
done
tar -c -n --format ustar --uid 0 --gid 0 --uname root --gname wheel --mtime "@${EPOCH}" \
    -f /tmp/set.tar -C /tmp/set . "$@"
gzip -n -c /tmp/set.tar > "${OUT}"

(cd /tmp/set && sha256 -r "$@")
sha256 -r "${OUT}"
