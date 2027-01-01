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
# What install.sh writes, file by file, and what the installation before it wrote that this tree does
# not ship (#1245). Sourced by install.sh after the board is known; tools/test-manifest.py runs it in a
# made-up root.
#
# THE LIST IS WHAT WAS COPIED, NOT WHAT LIES IN THE FOLDERS. Until 2026-12-02 the manifest
# (share/os-xgs-npu/manifest.sha256, which the problem reporter and verify.sh check the installed files
# against) was a find(1) over the plugin's folders at the end of the install, so it listed whatever lay
# there: on the second XGS 3300, 197 files, 33 of them backup copies made by hand, and on a release put
# back over a newer tree, that tree's files as this release's own. And the copy steps take away no file
# of the plugin that a tree does not ship, so a newer tree's cron job, its scripts, its page and a model
# migration beside the release's model would have stayed, and the cron job run, after the release's
# install (both seen on 2026-12-01, and taken away by hand before it).
#
# So install(1) is wrapped below: each file it writes from this tree is noted with the file of the tree
# it came from, and the manifest is made from those notes, with the notes beside it in
# manifest.sources ("<installed file><TAB><its source, from the tree's root>"). The next install reads
# manifest.sources before it copies anything: a file the installation before wrote whose source this
# tree does not have is moved aside, under /var/db/os-xgs-npu/set-aside/<time>/, and said - before the
# model's migrations run and before cron or configd can read it. Moved, not deleted: what was set aside
# can be put back by hand, and the last five sets are kept.
#
# An installation from before manifest.sources kept no record of where its files came from, so nothing
# of it is moved: the files of its list that this tree does not ship are named, and left - and the cron
# jobs and configd actions by the plugin's names, which its list did not have.
#
# Not installed itself: install.sh reads it from the tree it installs from.

: "${SRC:?}" "${PREFIX:?}"
# In a staged install (install.sh, DESTDIR) the files are under ${DESTDIR}, and the lists name each
# where it lies on the appliance: without ${DESTDIR}.
DESTDIR=${DESTDIR:-}
MANIFEST_DIR="${DESTDIR}${PREFIX}/share/os-xgs-npu"
MANIFEST="${MANIFEST_DIR}/manifest.sha256"
MANIFEST_SOURCES="${MANIFEST_DIR}/manifest.sources"
: "${ASIDE_ROOT:=${DESTDIR}/var/db/os-xgs-npu/set-aside}"
: "${ASIDE_KEEP:=5}"
: "${PYTHON:=/usr/local/bin/python3}"
MANIFEST_WRITTEN=
TAB=$(printf '\t')

manifest_begin() {
    MANIFEST_WRITTEN=$(mktemp "${TMPDIR:-/tmp}/os-xgs-npu-written.XXXXXX" 2> /dev/null) || MANIFEST_WRITTEN=
}

# One file written: noted when it came from this tree and went under ${PREFIX}, outside the plugin's
# own data in share/os-xgs-npu (the drivers' sources, kernel sources, the changelog), which is not code
# the reporter checks and is laid down whole each time.
manifest_note() { # <installed file> <the file it was copied from>
    [ -n "${MANIFEST_WRITTEN}" ] || return 0
    case $1 in "${DESTDIR}${PREFIX}"/*) ;; *) return 0 ;; esac
    case $1 in "${MANIFEST_DIR}"/*) return 0 ;; esac
    case $2 in "${SRC}"/*) ;; *) return 0 ;; esac
    case $1$2 in *"${TAB}"*) return 0 ;; esac
    printf '%s\t%s\n' "${1#"${DESTDIR}"}" "${2#"${SRC}"/}" >> "${MANIFEST_WRITTEN}"
}

# install(1), and a note for each file it wrote. -d makes directories and writes no file. The options
# that take a value are FreeBSD's: -B -D -M -N -T -f -g -h -l -m -o. The last operand is where to; when
# it is a directory, each file goes into it by its own name, as install(1) does.
install() {
    command install "$@" || return
    [ -n "${MANIFEST_WRITTEN}" ] || return 0
    _m_skip=0; _m_n=0; _m_to=
    for _m_a in "$@"; do
        if [ "${_m_skip}" = 1 ]; then _m_skip=0; continue; fi
        case ${_m_a} in
        -d) return 0 ;;
        -[BDMNTfghlmo]) _m_skip=1; continue ;;
        -*) continue ;;
        esac
        _m_n=$((_m_n + 1)); _m_to=${_m_a}
    done
    [ "${_m_n}" -ge 2 ] || return 0
    _m_skip=0; _m_i=0
    for _m_a in "$@"; do
        if [ "${_m_skip}" = 1 ]; then _m_skip=0; continue; fi
        case ${_m_a} in
        -[BDMNTfghlmo]) _m_skip=1; continue ;;
        -*) continue ;;
        esac
        _m_i=$((_m_i + 1))
        [ "${_m_i}" -lt "${_m_n}" ] || break
        if [ -d "${_m_to}" ]; then
            manifest_note "${_m_to%/}/${_m_a##*/}" "${_m_a}"
        else
            manifest_note "${_m_to}" "${_m_a}"
        fi
    done
    return 0
}

# A directory install.sh wrote and then renamed (the release keys: written beside the set they replace
# and renamed over it): its files noted under the name they have now.
manifest_moved() { # <directory written> <its name now>
    [ -n "${MANIFEST_WRITTEN}" ] && [ -f "${MANIFEST_WRITTEN}" ] || return 0
    /usr/bin/awk -F '\t' -v from="${1#"${DESTDIR}"}/" -v to="${2#"${DESTDIR}"}/" 'BEGIN { OFS = "\t" }
        index($1, from) == 1 { $1 = to substr($1, length(from) + 1) } { print }' \
        "${MANIFEST_WRITTEN}" > "${MANIFEST_WRITTEN}.m" && mv -f "${MANIFEST_WRITTEN}.m" "${MANIFEST_WRITTEN}"
    return 0
}

# Before anything is copied: what the installation before wrote and this tree does not ship.
manifest_set_aside() {
    if [ -s "${MANIFEST_SOURCES}" ]; then
        _m_stamp=$(date -u +%Y%m%dT%H%M%SZ)
        _m_n=0
        while IFS="${TAB}" read -r _m_dest _m_src; do
            [ -n "${_m_dest}" ] && [ -n "${_m_src}" ] || continue
            case ${_m_dest} in "${PREFIX}"/*) ;; *) continue ;; esac
            case /${_m_dest}/${_m_src}/ in */../*) continue ;; esac
            [ -e "${SRC}/${_m_src}" ] && continue
            [ -f "${DESTDIR}${_m_dest}" ] || [ -L "${DESTDIR}${_m_dest}" ] || continue
            _m_to="${ASIDE_ROOT}/${_m_stamp}${_m_dest}"
            mkdir -p "${_m_to%/*}" 2> /dev/null && mv -f "${DESTDIR}${_m_dest}" "${_m_to}" 2> /dev/null || {
                echo "   NOTE: ${DESTDIR}${_m_dest} could not be set aside; it stays where it is"
                continue
            }
            if [ "${_m_n}" = 0 ]; then
                echo "== set aside, in ${ASIDE_ROOT}/${_m_stamp}: what the installation before this one wrote and this tree does not ship =="
            fi
            echo "   ${DESTDIR}${_m_dest} (from ${_m_src})"
            _m_n=$((_m_n + 1))
        done < "${MANIFEST_SOURCES}"
        [ "${_m_n}" = 0 ] || manifest_prune
        return 0
    fi
    [ -s "${MANIFEST}" ] || return 0
    # An installer from before manifest.sources: its list was every file in the plugin's folders.
    # This tree ships a file there when it has it under src/, or for the four the installer copies from
    # install/ and contrib/npuep/; the release keys are this tree's whole set, settled further on. Its
    # list had no cron job and only actions_xgs.conf of the configd actions, so those of the plugin's
    # names that this tree does not ship are named as well: a newer tree's cron job runs.
    _m_left=$({ while read -r _m_digest _m_dest; do
        case ${_m_dest} in "${PREFIX}"/*) ;; *) continue ;; esac
        case ${_m_dest} in */__pycache__/*|*.pyc|*/scripts/xgs/release-keys/*) continue ;; esac
        _m_rel=${_m_dest#"${PREFIX}"/}
        [ -e "${SRC}/src/${_m_rel}" ] && continue
        case ${_m_rel} in
        opnsense/scripts/npuctl/verify.sh|opnsense/scripts/octep/kernel-follow.sh|opnsense/scripts/octep/fchemmc-guard.sh)
            [ -e "${SRC}/install/${_m_rel##*/}" ] && continue ;;
        opnsense/scripts/octep/fetch-sources.sh)
            [ -e "${SRC}/contrib/npuep/fetch-sources.sh" ] && continue ;;
        esac
        if [ -e "${DESTDIR}${_m_dest}" ]; then echo "${DESTDIR}${_m_dest}"; fi
    done < "${MANIFEST}"
    for _m_dest in "${DESTDIR}${PREFIX}"/etc/cron.d/xgs-* "${DESTDIR}${PREFIX}"/etc/cron.d/octep \
        "${DESTDIR}${PREFIX}"/etc/cron.d/npuctl "${DESTDIR}${PREFIX}"/opnsense/service/conf/actions.d/actions_xgs*.conf; do
        [ -f "${_m_dest}" ] || continue
        [ -e "${SRC}/src/${_m_dest#"${DESTDIR}${PREFIX}"/}" ] && continue
        echo "${_m_dest}"
    done; } | sort -u)
    [ -n "${_m_left}" ] || return 0
    _m_count=$(printf '%s\n' "${_m_left}" | wc -l | tr -d ' ')
    echo "== the installation before this one kept no record of where its files came from: these ${_m_count} files of the plugin are not this tree's, and are left as they are =="
    printf '%s\n' "${_m_left}" | head -n 20 | sed 's/^/   /'
    [ "${_m_count}" -le 20 ] || echo "   and $((_m_count - 20)) more"
    return 0
}

# The newest ${ASIDE_KEEP} sets kept, the older ones taken away: their names sort by time.
manifest_prune() {
    ls -1d "${ASIDE_ROOT}"/*/ 2> /dev/null | sort -r | tail -n "+$((ASIDE_KEEP + 1))" |
        while read -r _m_old; do rm -rf "${_m_old}"; done
    return 0
}

# A tree older than the installation it replaces (by the dates the two carry) is said: an owner going
# back on purpose, or a release put back over a newer tree. Nothing stops on it.
manifest_older() { # <this tree's date>
    [ -n "$1" ] && [ -s "${MANIFEST_DIR}/installed.json" ] || return 0
    "${PYTHON}" - "$1" "${MANIFEST_DIR}/installed.json" 2> /dev/null << 'EOF' || true
import datetime
import json
import sys

def when(text):
    moment = datetime.datetime.fromisoformat(str(text).strip().replace('Z', '+00:00'))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    return moment

with open(sys.argv[2], encoding='utf-8') as handle:
    installed = json.load(handle)
if installed.get('date'):
    if when(sys.argv[1]) < when(installed['date']):
        name = installed.get('release') or str(installed.get('commit') or '')[:12] or 'a commit not recorded'
        print('   NOTE: this tree, of %s, is older than the installation it replaces, %s of %s'
              % (sys.argv[1], name, installed['date']))
EOF
    return 0
}

# At the end: the manifest from the notes, each installed file once, by the last copy made to it, and
# only the files there now - a file the install wrote and then took away is not listed.
manifest_finish() {
    [ -n "${MANIFEST_WRITTEN}" ] && [ -f "${MANIFEST_WRITTEN}" ] || return 0
    mkdir -p "${MANIFEST_DIR}" 2> /dev/null || true
    /usr/bin/awk -F '\t' '{ last[$1] = $0 } END { for (f in last) print last[f] }' "${MANIFEST_WRITTEN}" |
        sort | while IFS="${TAB}" read -r _m_dest _m_src; do
            [ -f "${DESTDIR}${_m_dest}" ] && printf '%s\t%s\n' "${_m_dest}" "${_m_src}"
        done > "${MANIFEST_SOURCES}.new" 2> /dev/null || true
    if [ -s "${MANIFEST_SOURCES}.new" ] && [ -z "${DESTDIR}" ]; then
        cut -f 1 "${MANIFEST_SOURCES}.new" | xargs sha256 -r > "${MANIFEST}.new" 2> /dev/null || true
    elif [ -s "${MANIFEST_SOURCES}.new" ]; then
        # Staged: each file read under ${DESTDIR} and named as it lies on the appliance - `sha256 -r`'s
        # line, with ${DESTDIR} taken off the name.
        cut -f 1 "${MANIFEST_SOURCES}.new" | /usr/bin/awk -v d="${DESTDIR}" '{ print d $0 }' |
            xargs sha256 -r 2> /dev/null | /usr/bin/awk -v d="${DESTDIR}" '{ n = index($0, " ")
                print substr($0, 1, n) substr($0, n + 1 + length(d)) }' > "${MANIFEST}.new" 2> /dev/null || true
    else
        true > "${MANIFEST}.new" 2> /dev/null || true
    fi
    mv -f "${MANIFEST}.new" "${MANIFEST}" 2> /dev/null || true
    mv -f "${MANIFEST_SOURCES}.new" "${MANIFEST_SOURCES}" 2> /dev/null || true
    rm -f "${MANIFEST_WRITTEN}" "${MANIFEST_WRITTEN}.m"
    MANIFEST_WRITTEN=
    return 0
}
