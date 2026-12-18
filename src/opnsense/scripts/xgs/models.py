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
Which appliance this is, and the ports on the front of it: every model of the two coprocessor
families this project drives, by the assembly number the board carries - and every other model of
the range, by the host's system version, named and told that nothing is driven on it.

    models.py                 this appliance: assembly, family, model, how many front ports
    models.py --ports         its front ports, one a line: unit, tag, interface, label, media
    models.py --json          the same as JSON, and the whole table with --all; --known, every model

Exit 0 for a model of the two families this project drives, 2 for a model of the range this project
has no driver for (KNOWN below: named, its family and what it means, and nothing else), 1 for
anything else.

WHICH MODEL. The assembly number is the part number the board was built as - AMDA0202-0004 is an
XGS 3300 - and it is read from the planar serial, which carries it whole. It is the model and
nothing else: the board REVISION (smbios.planar.version) is not. Two XGS 3300s in the lab report
revisions 17 and 09 for the same assembly, and a table keyed on the revision named one of them and
not the other. The system version (3300r1, 136r1) says the same as the assembly and is printed
beside it, as a check a reader can make.

THE PORTS. Restated from the vendor's board files (xgs-bsp/data, one per assembly), which give
each port the label on the metal, its socket, and where it attaches: behind the board's switch, at
a port number, or on a MAC of the coprocessor itself. A port behind the switch is tagged
0x8000 | port << 8. A port on the coprocessor's own MAC is tagged by its place among the
coprocessor's own ports - the link to the switch among them - in the order of their addresses,
from 0: the board file's "0:N" is the MAC's number across the coprocessor's two CPs (CP0's eth0 to
eth2 are 0 to 2, CP1's 3 to 5), the coprocessor's Linux names its ports in that order, and the
network agent tags them so. Read on the XGS 136 (2026-10-21): eth0 is CP0's eth0, the link to the
switch, tag 0; eth1 to eth4 are CP0's eth2 and CP1's eth0 to eth2 - Port9, Port12, Port10 and
Port11 - tags 1 to 4. The XGS 3300's agent lists a tag 0 too, with no front-port flag, and F1 and F2
after it. On the XGS 138 the link to the switch is CP1's eth1, the fourth by address, so F1 is tag
0 - from its device tree, not read on one. The table says for each model whether it has been run.

The interface number is the vendor's logical interface for the port, the one the coprocessor is
told the port belongs to. The unit is this host's interface number: on the ARMADA family npupN is
PortN and the cages follow the highest port; on the OCTEON TX family the coprocessor's own cages
come first and then the switch's ports in order, which is the order the XGS 3300 has always had.
"""

import json
import os
import re
import subprocess
import sys


def _switch(n):
    return 0x8000 | (n << 8)


# Where the coprocessor's link to the board's switch is, as a "0:N" address, on the boards that put
# it somewhere other than first. Its place counts in the tags of the ports beside it.
UPLINK = {'AMDA0201': 0, 'AMDA0224': 4}

# Each coprocessor port's path, from the vendor's device tree for the board (sdk-ext-sophos patches,
# dt1/dt2/dt2-138): the CP and MAC, and what is behind it. The switch's ports all share its link.
PATHS = {
    'AMDA0200': {'uplink': 'CP0 eth0, 10GBASE-KR to the 88E6193X switch'},
    'AMDA0208': {'uplink': 'CP0 eth0, 10GBASE-KR to the 88E6193X switch'},
    'AMDA0201': {'uplink': 'CP0 eth0, 10GBASE-KR to the 88E6193X switch',
                 'Port9': 'CP0 eth2, through the AQR412C', 'Port12': 'CP1 eth0, through the AQR412C',
                 'Port10': 'CP1 eth1, through the AQR412C', 'Port11': 'CP1 eth2, through the AQR412C'},
    'AMDA0224': {'uplink': 'CP1 eth1, 5GBASE-KR to the switch',
                 'F1': 'CP0 eth0, 10GBASE-KR to the SFP+ cage', 'Port5': 'CP0 eth2, 2.5G through an AQR PHY',
                 'F2': 'CP1 eth0, 10GBASE-KR to the SFP+ cage', 'Port6': 'CP1 eth2, 2.5G through an AQR PHY'},
}


# label, socket, where it attaches ('s', n: switch port n; 'm', n: the coprocessor's MAC n), interface
_XGS87 = [('Port1', 'RJ45', 's', 1, 0), ('Port2', 'RJ45', 's', 2, 1), ('Port3', 'RJ45', 's', 3, 2),
          ('Port4', 'RJ45', 's', 4, 3), ('F1', 'SFP', 's', 9, 4)]
_XGS107 = [('Port%d' % n, 'RJ45', 's', n, n - 1) for n in range(1, 9)] + [('F1', 'SFP', 's', 9, 8)]
_XGS136 = ([('Port%d' % n, 'RJ45', 's', n, n - 1) for n in range(1, 9)] +
           [('F2', 'SFP', 's', 10, 8), ('F1', 'SFP', 's', 9, 9),
            ('Port9', 'RJ45', 'm', 2, 10), ('Port12', 'RJ45', 'm', 3, 11),
            ('Port10', 'RJ45', 'm', 4, 12), ('Port11', 'RJ45', 'm', 5, 13)])
_XGS138 = ([('Port%d' % n, 'RJ45', 's', n, n - 1) for n in range(1, 5)] +
           [('F2', 'SFP+', 'm', 3, 7), ('F1', 'SFP+', 'm', 0, 6),
            ('Port5', 'RJ45', 'm', 2, 4), ('Port6', 'RJ45', 'm', 5, 5)])
_XGS2100 = [('Port%d' % n, 'RJ45', 's', n, n - 1) for n in range(1, 9)] + \
           [('F1', 'SFP', 's', 9, 8), ('F2', 'SFP', 's', 10, 9)]
_XGS3300 = ([('Port%d' % n, 'RJ45', 's', n, n - 1) for n in range(1, 9)] +
            [('F3', 'SFP', 's', 9, 8), ('F4', 'SFP', 's', 10, 9),
             ('F1', 'SFP+', 'm', 10, 10), ('F2', 'SFP+', 'm', 12, 11)])

# assembly -> (model, family, ports, run on hardware here)
MODELS = {
    'AMDA0200-0001': ('XGS 87', 'armada', _XGS87, False),
    'AMDA0200-0002': ('XGS 87w', 'armada', _XGS87, False),
    'AMDA0200-0003': ('XGS 107', 'armada', _XGS107, False),
    'AMDA0200-0004': ('XGS 107w', 'armada', _XGS107, False),
    'AMDA0208-0001': ('XGS 116', 'armada', _XGS107, False),
    'AMDA0208-0002': ('XGS 116w', 'armada', _XGS107, False),
    'AMDA0201-0001': ('XGS 126', 'armada', _XGS136, False),
    'AMDA0201-0002': ('XGS 126w', 'armada', _XGS136, False),
    'AMDA0201-0003': ('XGS 136', 'armada', _XGS136, True),
    'AMDA0201-0004': ('XGS 136w', 'armada', _XGS136, False),
    'AMDA0224-0001': ('XGS 138', 'armada', _XGS138, False),
    'AMDA0202-0001': ('XGS 2100', 'octeontx', _XGS2100, False),
    'AMDA0202-0002': ('XGS 2300', 'octeontx', _XGS2100, False),
    'AMDA0202-0003': ('XGS 3100', 'octeontx', _XGS3300, False),
    'AMDA0202-0004': ('XGS 3300', 'octeontx', _XGS3300, True),
}

# The coprocessor on each board, as its board file names it - the larger families' too, for KNOWN.
CHIP = {
    'AMDA0200': 'CN9130', 'AMDA0201': 'CN9131', 'AMDA0208': 'CN9131', 'AMDA0224': 'CN9131',
    'AMDA0202-0001': 'CN8360', 'AMDA0202-0002': 'CN8360', 'AMDA0202-0003': 'CN8365', 'AMDA0202-0004': 'CN8365',
    'AMDA0203': 'CN9265', 'AMDA0204': 'CN9670', 'AMDA0225': 'CN9670', 'AMDA0228': 'CN9670',
    'AMDA0205': 'CN9880', 'AMDA0226': 'CN9880',
}


def chip(assembly):
    return CHIP.get(assembly) or CHIP.get(assembly.split('-')[0])


# EVERY MODEL OF THE RANGE, BY THE HOST'S SYSTEM VERSION. The vendor's installer lists forty models,
# the same forty in its versions 22 and 23, and picks one by the host's SMBIOS system version:
# "<number>[W]r<revision>" - 3300r1, 136r1, 118Wr1, 4500r3 - under the system product "XGS". The two
# families above are recognised by their assembly number, which picks their ports and their reset
# lines; that stays the only way a model is driven. Every other model is recognised here by its
# system version alone - the assembly number of those boards is not known to be in their planar
# serial, which on the larger boards may be a host board's rather than the coprocessor's
# - and is named, given its family and told that this project has nothing to load on it. Nothing
# else is done on one: no port table, no device name, no WAN, and every script that touches the
# hardware asks board.sh first, which says the same (exit 2).
#
# The two families' models are here too, as a check a reader can make: the system version of an
# appliance driven by its assembly should name the same model (models.py --json, "system_version_
# model"); one that does not is said, and nothing is done about it.
#
# The class is the letter the coprocessor's own EEPROM gives when two models share one assembly: it
# picks the board file (the XGS 2380 and 3180 are both AMDA0004-0002, a and b). Where the vendor's
# files give no assembly for a model (the XGS 4380, 4580, 5510 and 6510) there is none here.
# version stem -> (model, family, assembly of the vendor's board file, class)
KNOWN = {
    '87': ('XGS 87', 'armada', 'AMDA0200-0001', None), '87W': ('XGS 87w', 'armada', 'AMDA0200-0002', None),
    '107': ('XGS 107', 'armada', 'AMDA0200-0003', None), '107W': ('XGS 107w', 'armada', 'AMDA0200-0004', None),
    '116': ('XGS 116', 'armada', 'AMDA0208-0001', None), '116W': ('XGS 116w', 'armada', 'AMDA0208-0002', None),
    '126': ('XGS 126', 'armada', 'AMDA0201-0001', None), '126W': ('XGS 126w', 'armada', 'AMDA0201-0002', None),
    '136': ('XGS 136', 'armada', 'AMDA0201-0003', None), '136W': ('XGS 136w', 'armada', 'AMDA0201-0004', None),
    '138': ('XGS 138', 'armada', 'AMDA0224-0001', None),
    '2100': ('XGS 2100', 'octeontx', 'AMDA0202-0001', None), '2300': ('XGS 2300', 'octeontx', 'AMDA0202-0002', None),
    '3100': ('XGS 3100', 'octeontx', 'AMDA0202-0003', None), '3300': ('XGS 3300', 'octeontx', 'AMDA0202-0004', None),
    '88': ('XGS 88', 'topaz', 'AMDA0220-0001', None), '88W': ('XGS 88w', 'topaz', 'AMDA0220-0002', None),
    '108': ('XGS 108', 'topaz', 'AMDA0221-0001', None), '108W': ('XGS 108w', 'topaz', 'AMDA0221-0002', None),
    '118': ('XGS 118', 'topaz', 'AMDA0222-0001', None), '118W': ('XGS 118w', 'topaz', 'AMDA0222-0002', None),
    '128': ('XGS 128', 'topaz', 'AMDA0223-0001', None), '128W': ('XGS 128w', 'topaz', 'AMDA0223-0002', None),
    '2180': ('XGS 2180', 'gr', 'AMDA0004-0001', None), '2380': ('XGS 2380', 'gr', 'AMDA0004-0002', 'a'),
    '3180': ('XGS 3180', 'gr', 'AMDA0004-0002', 'b'), '3380': ('XGS 3380', 'gr', 'AMDA0004-0003', 'a'),
    '4300': ('XGS 4300', 'octeontx2', 'AMDA0203-0001', None), '4500': ('XGS 4500', 'octeontx2', 'AMDA0203-0002', None),
    '4380': ('XGS 4380', 'octeontx2', None, None), '4580': ('XGS 4580', 'octeontx2', None, None),
    '5500': ('XGS 5500', 'octeontx2', 'AMDA0204-0001', None), '5510': ('XGS 5510', 'octeontx2', None, None),
    '5580': ('XGS 5580', 'octeontx2', 'AMDA0228-0003', 'a'),
    '6500': ('XGS 6500', 'octeontx2', 'AMDA0204-0002', None), '6510': ('XGS 6510', 'octeontx2', None, None),
    '6580': ('XGS 6580', 'octeontx2', 'AMDA0225-0001', 'a'),
    '7500': ('XGS 7500', 'octeontx2-98xx', 'AMDA0205-0001', 'a'), '8500': ('XGS 8500', 'octeontx2-98xx', 'AMDA0205-0001', 'b'),
    '7580': ('XGS 7580', 'octeontx2-98xx', 'AMDA0226-0001', 'b'),
}

# Each family: its name, the driver of this project's that drives it (None: none), whether its boards
# carry a coprocessor at all, and what an appliance of a family without a driver is told.
FAMILIES = {
    'armada': ('ARMADA', 'npuep', True, None),
    'octeontx': ('OCTEON TX', 'octep', True, None),
    'octeontx2': ('OCTEON TX2', None, True,
                  'a coprocessor of a family this project does not drive yet: nothing is loaded for it'),
    'octeontx2-98xx': ('OCTEON TX2 98XX', None, True,
                       'a coprocessor of a family this project does not drive yet: nothing is loaded for it'),
    'topaz': ('TOPAZ', None, False,
              "no coprocessor: the front ports are the host's own Intel I226 network controllers, which "
              "FreeBSD's igc driver is for - not run on this model; this project has nothing to load on it"),
    'gr': ('GR', None, False,
           "no coprocessor: the front ports are on the host processor's own Intel Ethernet switch; nothing "
           "of this project drives it, and whether FreeBSD can is not known"),
}


def version_stem(version):
    """'4500r3' -> '4500', '118Wr1' -> '118W': the model part of a system version, or None."""
    m = re.match(r'^\s*(\d{2,4})([Ww]?)[Rr]\d+\s*$', version or '')
    return (m.group(1) + m.group(2).upper()) if m else None


def known(version, product='XGS'):
    """The KNOWN entry the system version names, with its stem first, or None. The system product has
    to be the range's, "XGS": another maker's board with a version of the same shape is no model."""
    stem = version_stem(version)
    if stem is None or stem not in KNOWN or (product or '').strip() != 'XGS':
        return None
    return (stem,) + KNOWN[stem]


def recognise(assembly, version, product='XGS'):
    """What this appliance is: ('driven', assembly) for a model of the two families, by its assembly;
    ('nodriver', stem) for a model of a family without a driver, by its system version; None for
    anything else - a model of the two families whose assembly is not readable among it."""
    if assembly in MODELS:
        return 'driven', assembly
    k = known(version, product)
    if k is not None and FAMILIES[k[2]][1] is None:
        return 'nodriver', k[0]
    return None


def describe_known(stem, version=None, assembly=None):
    """A model of KNOWN as --json gives it: no driver, no ports; its coprocessor's chip where its board
    file names one (None where the board has none, or its board file is not known)."""
    model, family, board, cls = KNOWN[stem]
    name, driver, has_cop, told = FAMILIES[family]
    return {'model': model, 'family': family, 'family_name': name, 'driver': driver,
            'has_coprocessor': has_cop, 'coprocessor': chip(board) if board and has_cop else None,
            'board_file': board, 'class': cls, 'system_version': version, 'planar_assembly': assembly,
            'run_on_hardware': False, 'told': told, 'ports': []}


# The front port each family gives the internet to when it sets an appliance up by itself - the XGS
# 3300's Port2 and the XGS 136's Port1, the two run here - and the models whose chassis names another
# one. The XGS 87's is printed 1/LAN, 2/WAN, 3/DMZ and 4 beside its copper ports (a photograph of one,
# 2026-11-22), and the 87w is the same chassis with Wi-Fi: until then both were given their family's
# Port1, the socket printed LAN, and the one printed WAN was put in the LAN bridge. Which socket every
# other model's chassis prints WAN beside is not recorded here, and each keeps its family's.
WAN = {'octeontx': 'Port2', 'armada': 'Port1'}
WAN_OF_MODEL = {'AMDA0200-0001': 'Port2', 'AMDA0200-0002': 'Port2'}
PREFIX = {'octeontx': 'oxp', 'armada': 'npup'}


def wan(assembly):
    """The front port the first boot gives the internet to on this model: its own, or its family's."""
    return WAN_OF_MODEL.get(assembly) or WAN[MODELS[assembly][1]]


def ports(assembly):
    """The model's front ports as dicts, in this host's unit order."""
    model, family, table, _ = MODELS[assembly]
    out = []
    # The coprocessor's own ports by address, the link to the switch among them: first unless the
    # board puts it elsewhere (UPLINK).
    order = sorted([n for _, _, kind, n, _ in table if kind == 'm'] +
                   [UPLINK.get(assembly.split('-')[0], -1)])
    paths = PATHS.get(assembly.split('-')[0], {})
    for label, socket, kind, n, iface in table:
        if kind == 's':
            tag = _switch(n)
        else:
            tag = order.index(n)
        out.append({'label': label, 'socket': socket, 'tag': tag, 'iface': iface,
                    'attach': ('switch port %d' % n) if kind == 's' else ('coprocessor MAC %d' % n),
                    'path': paths.get(label) or (('switch port %d' % n) if kind == 's' else '')})
    if family == 'armada':
        top = max(int(p['label'][4:]) for p in out if p['label'].startswith('Port'))
        for p in out:
            p['unit'] = int(p['label'][4:]) if p['label'].startswith('Port') else top + int(p['label'][1:])
        out.sort(key=lambda p: p['unit'])
    else:
        # The coprocessor's own cages first, by tag, then the switch's ports by port number:
        # oxp0 F1, oxp1 F2, oxp2 Port1 ... on the XGS 3300, as it has always been.
        out.sort(key=lambda p: (p['tag'] & 0x8000, p['tag']))
        for i, p in enumerate(out):
            p['unit'] = i
    for p in out:
        p['device'] = PREFIX[family] + str(p['unit'])
    return out


def assembly_of(serial):
    m = re.search(r'(AMDA0*[0-9]+-[0-9]{4})', serial or '')
    if m is None:
        return None
    # The planar serial runs the unit's own number on after the assembly's four digits; the
    # assembly is those four and no more.
    a = m.group(1)
    return 'AMDA%04d-%s' % (int(a[4:].split('-')[0]), a.split('-')[1])


def kenv(name):
    try:
        out = subprocess.run(['/bin/kenv', '-q', name], capture_output=True, text=True, errors='replace', timeout=5)
    except (OSError, subprocess.SubprocessError):
        return ''
    return out.stdout.strip()


def this():
    """This appliance: its assembly, and the model's entry if the table has it."""
    serial = os.environ.get('XGS_PLANAR_SERIAL') or kenv('smbios.planar.serial')
    a = assembly_of(serial)
    version = os.environ.get('XGS_SYSTEM_VERSION') or kenv('smbios.system.version')
    return a, version


def product():
    """The host's system product: "XGS" across the range."""
    return os.environ.get('XGS_SYSTEM_PRODUCT') or kenv('smbios.system.product')


def describe(a, version=None):
    model, family, table, tested = MODELS[a]
    d = {'assembly': a, 'model': model, 'family': family, 'system_version': version,
         'run_on_hardware': tested, 'wan': wan(a), 'ports': ports(a)}
    # the check a reader can make: the model the system version names, beside the assembly's
    stem = version_stem(version)
    if stem in KNOWN:
        d['system_version_model'] = KNOWN[stem][0]
    return d


def main(argv):
    if '--known' in argv:
        print(json.dumps({stem: describe_known(stem) for stem in KNOWN}, indent=1))
        return 0
    if '--all' in argv:
        print(json.dumps({a: describe(a) for a in sorted(MODELS)}, indent=1))
        return 0
    a, version = this()
    what = recognise(a, version, product())
    if what is None:
        k = known(version, product())
        if k is not None:
            # a model of the two families, its assembly not among the table's: named, nothing done
            sys.stderr.write('%s by its system version %s, but its assembly number is %s: nothing is done '
                             'on it\n' % (k[1], version, a or 'not readable'))
        else:
            sys.stderr.write('not a model this project knows: %s\n' % (a or 'no assembly number'))
        return 1
    if what[0] == 'nodriver':
        d = describe_known(what[1], version, a)
        if '--json' in argv:
            print(json.dumps(d, indent=1))
        elif '--ports' not in argv:
            print('%s %s %s nodriver' % (version.strip(), d['family'], d['model'].replace(' ', '_')))
        sys.stderr.write('%s: %s\n' % (d['model'], d['told']))
        return 2
    d = describe(a, version)
    if d.get('system_version_model') not in (None, d['model']):
        sys.stderr.write('the assembly %s is the %s, the system version %s names the %s: the assembly is '
                         'taken\n' % (a, d['model'], version, d['system_version_model']))
    if '--json' in argv:
        print(json.dumps(d, indent=1))
    elif '--ports' in argv:
        for p in d['ports']:
            print('%d 0x%04x %d %s %s' % (p['unit'], p['tag'], p['iface'], p['label'], p['socket']))
    else:
        print('%s %s %s %d' % (a, d['family'], d['model'].replace(' ', '_'), len(d['ports'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
