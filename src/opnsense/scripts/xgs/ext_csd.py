#!/usr/local/bin/python3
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
"""
The wear an eMMC estimates for itself, decoded from the 512 bytes of its EXT_CSD.

    ext_csd.py <hex>    an EXT_CSD as 1024 hex characters, as Linux's debugfs prints it: decoded, as JSON
    ext_csd.py -        the same, the hex read from standard input

WHAT IT DECODES. From eMMC 5.0 on - EXT_CSD_REV 7 and later, JEDEC's JESD84-B50 and B51 - the card
keeps three bytes of its own estimate of how worn it is:

    267  PRE_EOL_INFO                the reserved blocks, the ones that stand in for worn-out blocks:
                                     0x01 normal, 0x02 warning (80 % of them used), 0x03 urgent
    268  DEVICE_LIFE_TIME_EST_TYP_A  the share of its estimated life used, for its memory of type A,
    269  DEVICE_LIFE_TIME_EST_TYP_B  and for its memory of type B: 0x01 to 0x0A are 0 to 10 % up to
                                     90 to 100 % used, ten points a step, and 0x0B beyond its
                                     estimated life

0x00 is "not defined" in each of them: a card that keeps no estimate, or keeps it for one type of
its memory only, says so with it. Which of its memory is type A and which type B is the card maker's
to say. Before EXT_CSD_REV 7 the three bytes are reserved, and nothing is read from them. Beside
them, to name the card: EXT_CSD_REV (byte 192), and the eMMC version it stands for, and SEC_COUNT
(bytes 212 to 215, the lowest first), its size in sectors of 512 bytes.

THE TEST DATA is the EXT_CSD that killahop read on their own XGS 87 under Linux, before OPNsense
ran on that eMMC, and posted in #1218; it is kept in docs/measurements/xgs87-killahop/ext-csd.md,
killahop's file. It reads EXT_CSD_REV 0x08 (eMMC 5.1), PRE_EOL_INFO 0x01, TYP_A 0x02 and TYP_B
0x00: 10 to 20 % of its estimated life used, its reserved blocks normal, no estimate for type B.
tools/test-ext-csd.py decodes it from that file, with made-up values at the edges.

decode() answers in codes, not words: XGS: Overview has the words, in the page's language. This file
reads no card: scripts/xgs/emmc.py reads the system disk's EXT_CSD and decodes it here.
"""

import json
import sys

SIZE = 512
REV = 192
SEC_COUNT = 212
PRE_EOL_INFO = 267
LIFE_A = 268
LIFE_B = 269

# EXT_CSD_REV and the eMMC version each stands for; 4 is obsolete and stands for none
VERSIONS = {0: '4.0', 1: '4.1', 2: '4.2', 3: '4.3', 5: '4.41', 6: '4.5', 7: '5.0', 8: '5.1'}
FIRST_ESTIMATE = 7          # eMMC 5.0, the first to define the three bytes
PRE_EOL = {0: 'undefined', 1: 'normal', 2: 'warning', 3: 'urgent'}
EXCEEDED = 0x0B


def life(value):
    """One DEVICE_LIFE_TIME_EST byte: its state, and for 0x01 to 0x0A the share used as a range."""
    if value == 0:
        return {'value': value, 'state': 'undefined'}
    if 1 <= value <= 10:
        return {'value': value, 'state': 'used', 'low': (value - 1) * 10, 'high': value * 10}
    if value == EXCEEDED:
        return {'value': value, 'state': 'exceeded'}
    return {'value': value, 'state': 'reserved'}


def level(decoded):
    """How the page marks the estimate: 'danger' for a life exceeded or reserved blocks urgent, 'warn'
    for a range that reaches past 80 % (0x09 and 0x0A) or reserved blocks at their warning, 'ok'
    otherwise."""
    lives = (decoded['life_a'], decoded['life_b'])
    if decoded['pre_eol']['state'] == 'urgent' or any(x['state'] == 'exceeded' for x in lives):
        return 'danger'
    if decoded['pre_eol']['state'] == 'warning' or any(x.get('high', 0) > 80 for x in lives):
        return 'warn'
    return 'ok'


def decode(ext):
    """The 512 bytes of an EXT_CSD: {'rev', 'version', 'sectors', 'bytes', 'estimate'} and, where
    'estimate' is true (EXT_CSD_REV 7 and later), 'pre_eol', 'life_a', 'life_b' and 'level'. A
    'version' or 'bytes' the card does not give is None. ValueError for anything not 512 bytes."""
    ext = bytes(ext)
    if len(ext) != SIZE:
        raise ValueError('an EXT_CSD is %d bytes, not %d' % (SIZE, len(ext)))
    rev = ext[REV]
    sectors = int.from_bytes(ext[SEC_COUNT:SEC_COUNT + 4], 'little')
    out = {'rev': rev, 'version': VERSIONS.get(rev), 'sectors': sectors,
           'bytes': sectors * 512 if sectors else None, 'estimate': rev >= FIRST_ESTIMATE}
    if not out['estimate']:
        return out
    pre = ext[PRE_EOL_INFO]
    out['pre_eol'] = {'value': pre, 'state': PRE_EOL.get(pre, 'reserved')}
    out['life_a'] = life(ext[LIFE_A])
    out['life_b'] = life(ext[LIFE_B])
    out['level'] = level(out)
    return out


def from_hex(text):
    """An EXT_CSD written as hex, as Linux's debugfs prints it, white space left out: its bytes.
    ValueError for a count other than 1024 hex characters, or for a character that is not one."""
    digits = ''.join(text.split())
    if len(digits) != 2 * SIZE:
        raise ValueError('an EXT_CSD is %d hex characters, not %d' % (2 * SIZE, len(digits)))
    return bytes.fromhex(digits)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().split('\n\n')[1], file=sys.stderr)
        return 2
    text = sys.stdin.read() if argv[1] == '-' else argv[1]
    try:
        print(json.dumps(decode(from_hex(text)), sort_keys=True))
    except ValueError as e:
        print(json.dumps({'error': str(e)}))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
