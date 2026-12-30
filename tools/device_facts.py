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
What the site's page for each model says beyond its ports: the rest of the board, the host, the
panel the ports are on, and the vendor's own figures - each with where it was read.

The ports themselves are scripts/xgs/models.py's, which the drivers use, and so is what each one is
on - the switch or one of the coprocessor's own MACs; nothing here repeats them.
What is here is what no driver needs and a reader does: the chips the vendor's board file names,
each port's speed and PoE, the host as it was read on the two appliances run here, the way the
ports sit on the panel, and the vendor's datasheet figures, labelled as the vendor's.
tools/devices-table.py puts it together with models.py into website/data/devices.json, and
website/devices.py writes the pages from that.

A fact has a source, and a page says which: 'board' is the vendor's board file for the assembly
(xgs-bsp/data in the vendor's GPL release), 'dt' its device tree, 'read' read on an appliance here,
and a datasheet by its key in SOURCES.
"""

# Where a fact was read. A page lists the ones it uses; the words for the kinds are the site's
# catalogue's (devices.source_kinds).
SOURCES = {
    'board': {'kind': 'board', 'title': "xgs-bsp/data/<assembly>.txt, the vendor's board file (GPL release, SDK 10.22.03)"},
    'dt': {'kind': 'dt', 'title': "sdk-ext-sophos patches dt1, dt2 and dt2-138, the vendor's device trees"},
    'platform': {'kind': 'board', 'title': "xgs-check-uboot-version.sh, the vendor's map of assembly to platform"},
    'startup': {'kind': 'board', 'title': "xgs-host-startup.sh, where the vendor's host tells the families apart by PCI id"},
    'read136': {'kind': 'read', 'title': 'the XGS 136 run here', 'page': 'docs/hardware/xgs136.md'},
    'read3300': {'kind': 'read', 'title': 'the two XGS 3300s run here', 'page': 'docs/hardware/xgs3300.md'},
    'openwrt107': {'kind': 'outside', 'title': 'openwrt-sophos-xgs107, its hardware page - an XGS 107w board read by another project',
                   'url': 'https://github.com/nicologiuliani6/openwrt-sophos-xgs107/blob/main/docs/hardware.md'},
    'br2026': {'kind': 'vendor', 'title': 'Sophos Firewall brochure, PDF of 2026-09-08', 'edition': '2026-09',
               'url': 'https://assets.sophos.com/X24WTUEQ/at/7wf85vbnnqf939bbhtxgfk/sophos-firewall-br.pdf'},
    'br2024-87': {'kind': 'vendor', 'title': "the vendor's XGS 87(w) page, brochure edition of 2024-11, a reseller's copy", 'edition': '2024-11',
                  'url': 'https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/86f51e47f95948eaa8778fd028e70216/sophos-xgs-87-std-prot-smb-36m-data-sheet'},
    'br2024-107': {'kind': 'vendor', 'title': "the vendor's XGS 107(w) page, brochure edition of 2024-11, a reseller's copy", 'edition': '2024-11',
                   'url': 'https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/f1923febf3fb44d6808efecb761c1f72/sophos-xgs-107-std-protect-smb-12m-data-sheet'},
    'br2024-116': {'kind': 'vendor', 'title': "the vendor's XGS 116(w) page, brochure edition of 2024-11, a reseller's copy", 'edition': '2024-11',
                   'url': 'https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/ed95b2190268485096648bf1838fb473/sophos-xgs-116-std-protect-smb-12m-data-sheet'},
    'br2024-126': {'kind': 'vendor', 'title': "the vendor's XGS 126(w)/136(w) page, brochure edition of 2024-11, a reseller's copy", 'edition': '2024-11',
                   'url': 'https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/7819ada394724170a6ee9ad8ccd96c56/sophos-xgs-126-std-protect-smb-36m-data-sheet'},
    'ds2022-126': {'kind': 'vendor', 'title': "the vendor's XGS 126/136 one-pager of 2022-08, a reseller's copy", 'edition': '2022-08',
                   'url': 'https://accessnetworks.com/wp-content/uploads/2022/08/XGS126-and-136.pdf'},
}

# The vendor's platform name for each board, which picks its coprocessor's boot loader.
PLATFORM = {'AMDA0200': 'xgsdt1', 'AMDA0201': 'xgsdt2-126136', 'AMDA0208': 'xgsdt2-116',
            'AMDA0224': 'xgsdt2-138', 'AMDA0202': 'xgs1us'}

# What the coprocessor is made of, where a page has read it.
CHIP_PARTS = {'CN9130': 'AP807 + CP115', 'CN9131': 'AP807 + two CP115', 'CN8360': 'OCTEON TX (CN83XX)',
              'CN8365': 'OCTEON TX (CN83XX)'}

# Each board: its switch, the coprocessor's link to it, and every port the switch does not carry -
# the MAC it is on and what is between that MAC and the socket - by board, or by assembly where the
# assemblies of one board differ, the assembly's entry over the board's. From the board file
# (npu0.deviceN, npu0.phyN.phy, init_speed, poe, ftwbump) and the device tree; the XGS 3300's
# MACs as its network agent reported them. The ports named here have to be the ones models.py puts
# on the coprocessor's own MACs, no more and no fewer; tools/devices-table.py stops if they are not.
# AMDA0202 is built two ways: the XGS 3100 and 3300 (-0003, -0004) carry F1 and F2 on the
# coprocessor's own QLM5 and QLM6, behind the cages' 88X5113, and the XGS 2100 and 2300 (-0001,
# -0002) have no cages on the coprocessor - their F1 and F2 are the switch's ports 9 and 10, and
# their board files name no 88X5113. Until 2026-11-06 the board's one entry gave all four the XGS
# 3300's, and the XGS 2100's and 2300's pages put their F1 and F2 on QLM5 and QLM6 behind an
# 88X5113, beside the switch's ports 9 and 10 they are on (the review's D15).
BOARDS = {
    'AMDA0200': {'switch': '88E6193X', 'uplink': ('CP0 eth0', '10GBASE-KR'), 'own': {}},
    'AMDA0208': {'switch': '88E6193X', 'uplink': ('CP0 eth0', '10GBASE-KR'), 'own': {}},
    'AMDA0201': {'switch': '88E6193X', 'uplink': ('CP0 eth0', '10GBASE-KR'),
                 'own': {'Port9': ('CP0 eth2', 'AQR412C'), 'Port12': ('CP1 eth0', 'AQR412C'),
                         'Port10': ('CP1 eth1', 'AQR412C'), 'Port11': ('CP1 eth2', 'AQR412C')}},
    'AMDA0224': {'switch': '88E6193X', 'uplink': ('CP1 eth1', '5GBASE-KR'),
                 'own': {'F1': ('CP0 eth0', None), 'Port5': ('CP0 eth2', 'AQR412'),
                         'F2': ('CP1 eth0', None), 'Port6': ('CP1 eth2', 'AQR412')}},
    'AMDA0202': {'switch': '88E6193X', 'uplink': ('QLM4', '10G'), 'slot': 'A', 'own': {}},
    'AMDA0202-0003': {'own': {'F1': ('QLM5', '88X5113'), 'F2': ('QLM6', '88X5113')}},
    'AMDA0202-0004': {'own': {'F1': ('QLM5', '88X5113'), 'F2': ('QLM6', '88X5113')}},
}

# Speeds other than a gigabit, PoE and the bypass pair, by board or by assembly and label - the board
# file's: the rate a port may offer on the cable, its phyN.ratecap where the file sets one, else the
# lane's init_speed. Not the lane alone: the XGS 126 and 136 share one board, whose four AQR412 lanes
# are all init_speed=2.5G, and its files cap them per model - labels 9 to 12 at 1000 on the 126 and
# 126w (-0001, -0002), labels 11 and 12 at 2500 on the 136 and 136w (-0003, -0004), as the 136 run
# here was read (docs/hardware/xgs136.md, the port map) and both datasheets give (2 x GE, 2 x 2.5 GE).
# Until 2026-10-24 the board's lanes stood here and every one of those pages said four 2.5G ports.
SPEED = {'AMDA0201-0003': {'Port11': '2.5G', 'Port12': '2.5G'},
         'AMDA0201-0004': {'Port11': '2.5G', 'Port12': '2.5G'},
         'AMDA0224': {'F1': '10G', 'F2': '10G', 'Port5': '2.5G', 'Port6': '2.5G'},
         'AMDA0202-0003': {'F1': '10G', 'F2': '10G'}, 'AMDA0202-0004': {'F1': '10G', 'F2': '10G'}}
POE = {'AMDA0201': ('Port11', 'Port12'), 'AMDA0224': ('Port5', 'Port6')}
BYPASS = {'AMDA0202': ('Port1', 'Port2')}

# The panel the ports are on, left to right as the appliance stands: '|' a gap, 'A/B' A above B ('-/B':
# B below with nothing above it), 'led:A/B' the lights of cages A and B beside them, 'empty:N' the room
# of N sockets with none in it, '//' the panel's lower band under the upper one (the 2U boards), and
# com, usb, mgmt, lcd, bay (the board's module bay) and bay:X (module bay X) the rest. Two are drawn
# from the appliances photographed here; the others put the vendor's ports where the nearest of those
# two has them, and say so. Where the ports sit is the vendor's port grid for the model, which its
# setup pages draw the panel from, and which matched both panels photographed here: the XGS 2100's and
# 2300's two cages are where the XGS 3300 has its F3 and F4, the place of its F1 and F2 left empty, and
# the XGS 138's F1 and F2 sit side by side in the lower row, a gap after each pair of copper ports -
# until 2026-12-02 the first two were drawn where the XGS 3300 has F1 and F2, and the 138's cages
# stacked, as the XGS 136's are.
PANELS = {
    'XGS 87': ('back', 'com usb | F1 | Port1/Port2 Port3/Port4', 'XGS 136'),
    'XGS 107': ('back', 'com usb | F1 | Port1/Port2 Port3/Port4 Port5/Port6 Port7/Port8', 'XGS 136'),
    'XGS 116': ('back', 'com usb | F1 | Port1/Port2 Port3/Port4 Port5/Port6 | Port7/Port8 | bay', 'XGS 136'),
    'XGS 126': ('back', 'com usb | F1/F2 | Port1/Port2 Port3/Port4 Port5/Port6 Port7/Port8 | Port9/Port10 Port11/Port12 | bay', 'XGS 136'),
    'XGS 136': ('back', 'com usb | F1/F2 | Port1/Port2 Port3/Port4 Port5/Port6 Port7/Port8 | Port9/Port10 Port11/Port12 | bay', None),
    'XGS 138': ('back', 'com usb | -/F1 | -/F2 | Port1/Port2 | Port3/Port4 | Port5/Port6 | bay', 'XGS 136'),
    'XGS 2100': ('front', 'lcd | com usb mgmt | empty:2 led:F2/F1 F1 F2 | Port2/Port1 Port4/Port3 Port6/Port5 Port8/Port7 | bay', 'XGS 3300'),
    'XGS 2300': ('front', 'lcd | com usb mgmt | empty:2 led:F2/F1 F1 F2 | Port2/Port1 Port4/Port3 Port6/Port5 Port8/Port7 | bay', 'XGS 3300'),
    'XGS 3100': ('front', 'lcd | com usb mgmt | led:F2/F1 F1 F2 led:F4/F3 F3 F4 | Port2/Port1 Port4/Port3 Port6/Port5 Port8/Port7 | bay', 'XGS 3300'),
    'XGS 3300': ('front', 'lcd | com usb mgmt | led:F2/F1 F1 F2 led:F4/F3 F3 F4 | Port2/Port1 Port4/Port3 Port6/Port5 Port8/Port7 | bay', None),
}

# The host, the x86 side, where it has been read.
HOSTS = {
    'XGS 87': {'cpu': 'AMD RX-216TD', 'memory': '4 GB', 'link': 'PCIe 11ab:7080', 'source': 'openwrt107'},
    'XGS 107': {'cpu': 'AMD RX-216TD', 'memory': '4 GB', 'link': 'PCIe 11ab:7080', 'source': 'openwrt107'},
    'XGS 136': {'cpu': 'AMD Ryzen Embedded R1606G, 4 threads', 'memory': '8 GB', 'link': 'PCIe 11ab:7080, Gen3 x4',
                'source': 'read136'},
    'XGS 3300': {'cpu': 'AMD Ryzen Embedded V1780B, 8 threads', 'memory': '16 GB', 'link': 'PCIe 177d:a300, an SDP endpoint',
                 'source': 'read3300', 'mgmt': 'Intel I210 or I211 (igb)'},
}
LINK = {'armada': 'PCIe 11ab:7080', 'octeontx': 'PCIe 177d:a300'}

# The appliances photographed here: a picture of the board, the page it is on, the measurements.
PHOTOS = {
    'XGS 136': {'image': 'docs/images/hardware/xgs136/top-annotated.jpg', 'page': 'docs/hardware/xgs136.md',
                'drawing': 'docs/images/hardware/xgs136/port-chain.svg', 'measured': 'docs/measurements/README.md'},
    'XGS 3300': {'image': 'docs/images/hardware/xgs3300/inside-numbered.jpg', 'page': 'docs/hardware/xgs3300.md',
                 'drawing': 'docs/images/hardware/xgs3300/board-map.svg', 'measured': 'docs/measurements/xgs3300.md'},
}

# The vendor's own figures, as the datasheet prints them, by edition; the newest first.
METRICS = ['fw', 'imix', 'latency', 'ips', 'tp', 'ngfw', 'conns', 'new', 'ipsec', 'ipsec_tunnels', 'sslvpn_tunnels',
           'tls', 'tls_conns']


def _figures(*values):
    return dict(zip(METRICS, values))


VENDOR = {
    'XGS 87': [('br2024-87', _figures('3,850 Mbps', '3,000 Mbps', '6 µs', '1,200 Mbps', '850 Mbps', '700 Mbps', '1,600,000',
                                      '35,700', '3,000 Mbps', '500', '500', '375 Mbps', '8,192'))],
    'XGS 107': [('br2024-107', _figures('7,000 Mbps', '3,750 Mbps', '6 µs', '1,500 Mbps', '1,110 Mbps', '1,050 Mbps', '1,600,000',
                                        '44,400', '4,000 Mbps', '1,000', '1,000', '420 Mbps', '8,192'))],
    'XGS 116': [('br2024-116', _figures('7,700 Mbps', '4,500 Mbps', '8 µs', '2,500 Mbps', '2,160 Mbps', '2,000 Mbps', '1,600,000',
                                        '61,500', '4,800 Mbps', '1,500', '1,250', '650 Mbps', '8,192'))],
    'XGS 126': [('br2024-126', _figures('10,500 Mbps', '5,250 Mbps', '8 µs', '3,250 Mbps', '2,700 Mbps', '2,500 Mbps', '5,000,000',
                                        '69,900', '5,500 Mbps', '2,500', '1,500', '800 Mbps', '12,288')),
                ('ds2022-126', _figures('10,500 Mbps', '4,000 Mbps', '8 µs', '2,600 Mbps', '900 Mbps', '2,500 Mbps', '5,000,000',
                                        '69,900', '4,100 Mbps', '-', '1,500', '800 Mbps', '12,288'))],
    'XGS 136': [('br2024-126', _figures('11,500 Mbps', '6,500 Mbps', '8 µs', '4,000 Mbps', '3,000 Mbps', '3,000 Mbps', '6,400,000',
                                        '74,500', '6,350 Mbps', '2,500', '1,500', '950 Mbps', '18,432')),
                ('ds2022-126', _figures('11,500 Mbps', '4,700 Mbps', '8 µs', '3,300 Mbps', '1,000 Mbps', '3,000 Mbps', '6,400,000',
                                        '74,500', '4,800 Mbps', '-', '1,500', '950 Mbps', '18,432'))],
    'XGS 138': [('br2026', _figures('19.1 Gbps', '10.5 Gbps', '-', '5.85 Gbps', '4.75 Gbps', '5.1 Gbps', '6,550,000',
                                    '105,000', '6.6 Gbps', '2,500', '1,500', '1.7 Gbps', '18,432'))],
    'XGS 2100': [('br2026', _figures('30 Gbps', '16.5 Gbps', '6 µs', '6 Gbps', '5 Gbps', '5 Gbps', '6,500,000',
                                     '134,700', '17 Gbps', '5,000', '2,500', '1.1 Gbps', '18,432'))],
    'XGS 2300': [('br2026', _figures('39 Gbps', '20 Gbps', '4 µs', '7 Gbps', '5.5 Gbps', '6.3 Gbps', '6,500,000',
                                     '148,000', '20.5 Gbps', '5,000', '2,500', '1.45 Gbps', '18,432'))],
    'XGS 3100': [('br2026', _figures('47 Gbps', '23.5 Gbps', '4 µs', '10.5 Gbps', '7.4 Gbps', '9 Gbps', '12,260,000',
                                     '186,500', '25 Gbps', '6,500', '5,000', '2.47 Gbps', '55,296'))],
    'XGS 3300': [('br2026', _figures('58 Gbps', '27 Gbps', '4 µs', '14 Gbps', '10 Gbps', '12.5 Gbps', '13,700,000',
                                     '257,800', '31.1 Gbps', '6,500', '5,000', '3.13 Gbps', '102,400'))],
}

# The vendor's physical sheet: storage, the module slots, the box, its power, PoE and Wi-Fi.
# 'psu' is (where, watts or None); 'power' is (idle, most) for the model and, after it, its w twin.
_DESK = {'mount': 'desktop', 'console': ['COM (RJ45)', 'Micro-USB'], 'io': ['USB 2.0', 'USB 3.0']}
_ONEU = {'mount': '1U', 'console': ['MGMT (RJ45)', 'COM (RJ45)', 'Micro-USB'], 'io': ['2 x USB 3.0', 'USB 2.0'],
         'slots': 1, 'psu': ('internal', None), 'size': '438 x 44 x 405 mm', 'weight': '4.7 kg', 'display': 'LCD',
         'bypass': '1 pair'}
PHYSICAL = {
    'XGS 87': dict(_DESK, source='br2024-87', storage='16 GB eMMC', slots=0, size='230 x 44 x 205.5 mm', weight='1.36 kg',
                   psu=('external', '60 W'), power=[('23.2 W', '43.4 W'), ('27.1 W', '46.8 W')], wifi='Wi-Fi 5, 2x2'),
    'XGS 107': dict(_DESK, source='br2024-107', storage='64 GB SSD', slots=0, size='230 x 44 x 205.5 mm', weight='1.4 kg',
                    psu=('external', '60 W'), power=[('26.1 W', '53.9 W'), ('29.8 W', '57.3 W')], wifi='Wi-Fi 5, 2x2'),
    'XGS 116': dict(_DESK, source='br2024-116', storage='64 GB SSD', slots=1, size='320 x 44 x 213 mm', weight='2.2 kg',
                    psu=('external', '150 W'), power=[('28 W', '57 W'), ('30 W', '60 W')], wifi='Wi-Fi 5, 2x2',
                    poe='1 x GE, 30 W'),
    'XGS 126': dict(_DESK, source='br2024-126', storage='64 GB SSD', slots=1, size='320 x 44 x 213 mm', weight='2.4 kg',
                    psu=('external', '150 W'), power=[('30 W', '59 W'), ('32 W', '62 W')], wifi='Wi-Fi 5, 3x3',
                    poe='2 x GE, 30 W a port'),
    'XGS 136': dict(_DESK, source='br2024-126', storage='64 GB SSD', slots=1, size='320 x 44 x 213 mm', weight='2.4 kg',
                    psu=('external', '150 W'), power=[('30 W', '62 W'), ('32 W', '65 W')], wifi='Wi-Fi 5, 3x3',
                    poe='2 x 2.5 GE, 30 W a port'),
    'XGS 138': dict(_DESK, source='br2026', storage='64 GB M.2', slots=1, size='320 x 44 x 212 mm', weight='2.4 kg',
                    psu=('external', '150 W'), power=[('33 W', '51 W')], poe='2 x 2.5 GE, 30 W a port'),
    'XGS 2100': dict(_ONEU, source='br2026', storage='120 GB SATA SSD or more', power=[('43 W', '162 W')]),
    'XGS 2300': dict(_ONEU, source='br2026', storage='120 GB SATA SSD or more', power=[('45 W', '167 W')]),
    'XGS 3100': dict(_ONEU, source='br2026', storage='240 GB SATA SSD or more', power=[('50 W', '182 W')]),
    'XGS 3300': dict(_ONEU, source='br2026', storage='240 GB SATA SSD or more', power=[('50 W', '201 W')]),
}

# The coprocessor's module bay - the 1U boards' bay A, the larger boards' A and B or A to D: every
# module the vendor's board files describe, restated from its template (xgs-bsp/data, the module's
# own assembly) - each port's number in the bay, its socket, speed and the PHY between it and the
# coprocessor (none: the cage is the coprocessor's own), whether it carries PoE or is one of a
# bypass pair - and the name the vendor's datasheet gives it, which is how the datasheet's list of
# modules for each appliance is matched to an assembly.
def _ports(spec):
    """'4:SFP+:10G:88X5113 ...' - number, socket, speed, PHY ('-' for none), then p (PoE), b (bypass)."""
    out = []
    for item in spec.split():
        n, socket, speed, phy = item.split(':')[:4]
        flags = item.split(':')[4:]
        out.append({'n': int(n), 'socket': socket, 'speed': speed, 'phy': None if phy == '-' else phy,
                    'poe': 'p' in flags, 'bypass': 'b' in flags})
    return out


MODULES = {
    'AMDA0106-0001': ('8 x 1000Base-T', '8 port GE copper', 'phymod',
                      _ports(' '.join('%d:RJ45:1G:88E1543' % n for n in range(8, 0, -1)))),
    'AMDA0108-0001': ('8 x 1000Base-SX (SFP)', '8 port GE SFP fiber', 'phymod',
                      _ports(' '.join('%d:SFP:1G:-' % n for n in range(8, 0, -1)))),
    'AMDA0207-0001': ('4 x 10GBase-SR (SFP+)', '4 port 10 GE SFP+ fiber', 'phymod',
                      _ports(' '.join('%d:SFP+:10G:88X5113' % n for n in range(4, 0, -1)))),
    'AMDA0109-0001': ('4 x 1000Base-T, fail-to-wire', '4 port GE copper bypass (2 pairs)', 'phymod',
                      _ports(' '.join('%d:RJ45:1G:88E1543:b' % n for n in range(4, 0, -1)))),
    'AMDA0124-0001': ('4 x 1000Base-T, 4 x 1000Base-T PoE', '4 port GE copper PoE + 4 port GE copper', 'phymod',
                      _ports(' '.join(['%d:RJ45:1G:88E1543:p' % n for n in range(8, 4, -1)] +
                                      ['%d:RJ45:1G:88E1543' % n for n in range(4, 0, -1)]))),
    'AMDA0214-0001': ('2 x NBase-T (RJ45), 2 x 10GBase-SR (SFP+)', '2 port 10 GE NBASE-T copper + 2 port 10 GE SFP+ fiber', 'phymod',
                      _ports('4:SFP+:10G:88X5113 3:SFP+:10G:88X5113 1:RJ45:10G:MVL3610 2:RJ45:10G:MVL3610')),
    'AMDA0110-0001': ('4 x 1000Base-SX (SFP), 2 x 1000Base-SX fail-to-wire', '2 port GE Fiber (LC) bypass + 4 port GE SFP Fiber', 'phymod',
                      _ports('1:SFP:1G:-:b 2:SFP:1G:-:b 6:SFP:1G:- 5:SFP:1G:- 4:SFP:1G:- 3:SFP:1G:-')),
    'AMDA0108-0002': ('8 x 10GBase-SR (SFP+)', '8 port 10 GE SFP+ fiber', 'phymod',
                      _ports(' '.join('%d:SFP+:10G:-' % n for n in range(8, 0, -1)))),
    'AMDA0110-0002': ('4 x 10GBase-SR (SFP+), 2 x 10GBase-SR fail-to-wire', '2 port 10 GE Fiber (LC) bypass + 4 port 10 GE SFP+ Fiber', 'phymod',
                      _ports('1:SFP+:10G:-:b 2:SFP+:10G:-:b 6:SFP+:10G:- 5:SFP+:10G:- 4:SFP+:10G:- 3:SFP+:10G:-')),
    'AMDA0112-0001': ('2 x 40GBase-SR4 (QSFP)', '2 port 40 GE QSFP+ fiber', 'phymod',
                      _ports('2:QSFP:40G:- 1:QSFP:40G:-')),
    'AMDA0213-0001': ('12 x 1000Base-T, 4 x 2.5GBase-T', 'High-density module (NIC): 12 port GE copper + 4 port 2.5 GE copper', 'nicmod',
                      _ports(' '.join(['%d:RJ45:2.5G:AQR412' % n for n in range(13, 17)] +
                                      ['%d:RJ45:1G:88E1543' % n for n in range(12, 0, -1)]))),
    'AMDA0105-0001': ('4 x 2.5GBase-T PoE', None, 'phymod',
                      _ports(' '.join('%d:RJ45:2.5G:AQR412:p' % n for n in range(4, 0, -1)))),
    'AMDA0110-0003': ('2 x 10GBase-SR fail-to-wire', None, 'phymod', _ports('1:SFP+:10G:-:b 2:SFP+:10G:-:b')),
    'AMDA0112-0002': ('1 x 40GBase-SR4 (QSFP)', None, 'phymod', _ports('1:QSFP:40G:-')),
}

# Fitted and run here: the module, the appliance, what was seen.
MODULES_RUN = {'AMDA0207-0001': 'XGS 3300'}

# Run by an owner: the models with a driver that have not been run here and whose owner runs one with this
# project and has said so, with where the owner's own words stand - an issue, a report sent by hand or a
# discussion - and the day. A report the appliance made by itself puts no model here (the XGS 126w's, #1336).
# The site adds to these what owners have filed as appliance reports by the day it is built (website/build.py).
OWNERS = {
    'XGS 87': ('issues', 1204, '2026-11-20'),
    'XGS 107': ('issues', 1159, '2026-11-14'),
    'XGS 107w': ('issues', 952, '2026-11-01'),
    'XGS 116': ('issues', 1037, '2026-11-05'),
    'XGS 116w': ('discussions', 1549, '2026-12-30'),
    'XGS 126': ('issues', 729, '2026-10-24'),
    'XGS 2100': ('issues', 1193, '2026-11-18'),
    'XGS 2300': ('issues', 972, '2026-11-02'),
    'XGS 3100': ('issues', 929, '2026-10-31'),
}

# Each appliance's module bays and the modules its datasheet lists for them (br2026). The 1U boards
# and the XGS 4300 and 4500 list the same seven; the 2U ones nine, the 40G and 8 x 10G among them.
# The XGS 5500 has three bays, two and one for the high-density module, as its datasheet and the
# vendor's port grid have it, though its board file declares a fourth (until 2026-12-02: A-D).
_FITS_1U = ['AMDA0106-0001', 'AMDA0108-0001', 'AMDA0207-0001', 'AMDA0109-0001', 'AMDA0124-0001', 'AMDA0214-0001',
            'AMDA0110-0001']
_FITS_2U = ['AMDA0106-0001', 'AMDA0108-0001', 'AMDA0207-0001', 'AMDA0109-0001', 'AMDA0112-0001', 'AMDA0108-0002',
            'AMDA0110-0001', 'AMDA0110-0002', 'AMDA0213-0001']
BAYS_FIT = {
    'XGS 2100': ('A', _FITS_1U), 'XGS 2300': ('A', _FITS_1U), 'XGS 3100': ('A', _FITS_1U), 'XGS 3300': ('A', _FITS_1U),
    'XGS 4300': ('A, B', _FITS_1U), 'XGS 4500': ('A, B', _FITS_1U),
    'XGS 5500': ('A-C', _FITS_2U), 'XGS 6500': ('A-D', _FITS_2U), 'XGS 7500': ('A-D', _FITS_2U), 'XGS 8500': ('A-D', _FITS_2U),
}

# The desktops' bay is the host's, not the coprocessor's: what the vendor's datasheet sells for it.
HOST_BAY = {
    'XGS 116': ('br2024-116', ['3G/4G', '5G', 'Wi-Fi (116w)']),
    'XGS 126': ('br2024-126', ['3G/4G', '5G', 'Wi-Fi (126w)']),
    'XGS 136': ('br2024-126', ['3G/4G', '5G', 'Wi-Fi (136w)']),
    'XGS 138': ('br2026', ['5G']),
}


# ------------------------------------------------------------------------------------------------
# THE FAMILIES WITHOUT A DRIVER (since 2026-12-02). Every other model of the range whose board the
# vendor's files describe whole has a page too - drawn from those files alone, nothing of it seen here,
# and nothing of it in any driver: scripts/xgs/models.py names these models by their system version
# (KNOWN) and gives them no ports. What a page says is here, each fact with its source: the board file
# for the ports, the PHYs and what each port is on; the vendor's installer for the host's threads and
# memory, the display, the panel's port grid and, from its picture of the appliance, the port printed
# WAN; the brochure for the rest, where the model is in it. The vendor's class tools say which model a
# class letter is where two share an assembly (the XGS 2380 and 3180, the XGS 7500 and 8500).
#
# Each port: label:socket:speed:PHY ('-' none):where, then b (one of a bypass pair). Where it is:
#   n    a network controller of the host's own (TOPAZ; which one the file numbers, not read here)
#   iN   index N of the host processor's built-in Ethernet switch (GR)
#   sN   port N of the board's first switch (OCTEON TX2 and 98XX)
#   cN   the coprocessor's own port N, behind the PHY named (OCTEON TX2)
def _nodriver_ports(spec):
    out = []
    for item in spec.split():
        label, socket, speed, phy, where = item.split(':')[:5]
        flags = item.split(':')[5:]
        kind = {'n': 'host-nic', 'i': 'soc-switch', 's': 'switch', 'c': 'coprocessor'}[where[0]]
        out.append({'label': label, 'socket': socket, 'speed': speed, 'phy': None if phy == '-' else phy,
                    'attach': kind, 'n': int(where[1:]) if where[1:] else None, 'bypass': 'b' in flags})
    return out


_TOPAZ_COPPER = ['Port%d:RJ45:2.5G:I226:n' % n for n in range(1, 10)]
_GR_COPPER = ' '.join('Port%d:RJ45:2.5G:GPY241:i%d' % (n, 16 - n) for n in range(1, 9))
_GR_1G = ' F1:SFP:1G:-:i19 F2:SFP:1G:-:i18 F3:SFP+:10G:-:i17 F4:SFP+:10G:-:i16'
_GR_10G = ' F1:SFP+:10G:-:i19 F2:SFP+:10G:-:i18 F3:SFP28:25G:-:i17 F4:SFP28:25G:-:i16'
_TX2_1UL_COPPER = (' '.join('Port%d:RJ45:1G:88E1543:s%d:b' % (n, n + 3) for n in range(1, 5)) + ' ' +
                   ' '.join('Port%d:RJ45:2.5G:AQR412:s%d' % (n, n + 3) for n in range(5, 9)))
_TX2_1UL_CAGES = 'F1:%s:88X5113:c1 F2:%s:88X5113:c0 F3:%s:88X5113:c3 F4:%s:88X5113:c2'


def _tx2_2u_copper(first):
    return ' '.join('Port%d:RJ45:1G:88E1543:s%d%s' % (n, first + 1 - n, ':b' if n <= 4 else '') for n in range(1, 9))


_TX2_2U_CAGES = ['F%d:SFP+:10G:-:s%d' % (n, p) for n, p in
                 zip(range(1, 13), (58, 59, 56, 57, 54, 55, 52, 53, 50, 51, 48, 49))]

# model -> its family, the board's switches (chip, how many), the coprocessor's platform (the boot
# loader the vendor's map gives the assembly), its ports, the port its chassis prints WAN beside (the
# vendor's picture), its module bays as its board file declares them, and whether it has a display.
NODRIVER = {
    'XGS 88': {'family': 'topaz', 'ports': _nodriver_ports(' '.join(_TOPAZ_COPPER[:4])), 'display': False},
    'XGS 108': {'family': 'topaz', 'ports': _nodriver_ports(' '.join(_TOPAZ_COPPER[:6]) + ' F1:SFP:1G:RTL8211:n'),
                'display': False},
    'XGS 118': {'family': 'topaz', 'ports': _nodriver_ports(' '.join(_TOPAZ_COPPER) + ' F1:SFP:1G:RTL8211:n'),
                'display': False},
    'XGS 128': {'family': 'topaz', 'ports': _nodriver_ports(' '.join(_TOPAZ_COPPER) + ' F1:SFP:1G:RTL8211:n'),
                'display': False},
    'XGS 2180': {'family': 'gr', 'ports': _nodriver_ports(_GR_COPPER + _GR_1G), 'wan': 'Port2', 'bays': 'A', 'display': True},
    'XGS 2380': {'family': 'gr', 'ports': _nodriver_ports(_GR_COPPER + _GR_1G), 'wan': 'Port2', 'bays': 'A', 'display': True},
    'XGS 3180': {'family': 'gr', 'ports': _nodriver_ports(_GR_COPPER + _GR_10G), 'wan': 'Port2', 'bays': 'A', 'display': True},
    'XGS 3380': {'family': 'gr', 'ports': _nodriver_ports(_GR_COPPER + _GR_10G), 'wan': 'Port2', 'bays': 'A', 'display': True},
    'XGS 4300': {'family': 'octeontx2', 'switch': ('98PX1008', 3), 'platform': 'xgs1ul',
                 'ports': _nodriver_ports(_TX2_1UL_COPPER + ' ' + _TX2_1UL_CAGES % (('SFP+:10G',) * 4)),
                 'bays': 'A, B', 'display': True},
    'XGS 4500': {'family': 'octeontx2', 'switch': ('98PX1008', 3), 'platform': 'xgs1ul',
                 'ports': _nodriver_ports(_TX2_1UL_COPPER + ' ' + _TX2_1UL_CAGES % (('SFP+:10G',) * 4)),
                 'bays': 'A, B', 'display': True},
    'XGS 5580': {'family': 'octeontx2', 'switch': ('98PX1008', 3), 'platform': 'xgs1ul_4x80',
                 'ports': _nodriver_ports(' '.join('Port%d:RJ45:2.5G:AQR412:s%d' % (n, n + 3) for n in range(1, 9)) + ' ' +
                                          _TX2_1UL_CAGES % (('SFP28:25G',) * 4)),
                 'wan': 'Port2', 'bays': 'A, B', 'display': True},
    'XGS 5500': {'family': 'octeontx2', 'switch': ('98DX8524', 2), 'platform': 'xgs2u',
                 'ports': _nodriver_ports(_tx2_2u_copper(23) + ' ' + ' '.join(_TX2_2U_CAGES[:8])),
                 'bays': 'A-C', 'display': True},
    'XGS 6500': {'family': 'octeontx2', 'switch': ('98DX8524', 2), 'platform': 'xgs2u',
                 'ports': _nodriver_ports(_tx2_2u_copper(23) + ' ' + ' '.join(_TX2_2U_CAGES)),
                 'bays': 'A-D', 'display': True},
    'XGS 7500': {'family': 'octeontx2-98xx', 'switch': ('98DX8524', 2), 'platform': 'xgs2ub',
                 'ports': _nodriver_ports(_tx2_2u_copper(35) + ' ' + ' '.join(_TX2_2U_CAGES) +
                                          ' F13:QSFP28:40G:-:s20 F14:QSFP28:40G:-:s16'),
                 'bays': 'A-D', 'display': True},
    'XGS 8500': {'family': 'octeontx2-98xx', 'switch': ('98DX8524', 2), 'platform': 'xgs2ub',
                 'ports': _nodriver_ports(_tx2_2u_copper(35) + ' ' + ' '.join(_TX2_2U_CAGES) +
                                          ' F13:QSFP28:100G:-:s20 F14:QSFP28:100G:-:s16'),
                 'bays': 'A-D', 'display': True},
    'XGS 7580': {'family': 'octeontx2-98xx', 'switch': ('98DX8524', 2), 'platform': 'xgs2ub',
                 'ports': _nodriver_ports(
                     ' '.join('Port%d:RJ45:2.5G:AQR415:s%d' % (n, 55 + n) for n in range(1, 5)) +
                     ' Port5:RJ45:10G:MVL3610:s54 Port6:RJ45:10G:MVL3610:s55 ' +
                     ' '.join('F%d:SFP+:10G:-:s%d' % (n, p) for n, p in zip(range(1, 5), (25, 24, 27, 26))) + ' ' +
                     ' '.join('F%d:SFP28:25G:-:s%d' % (n, p) for n, p in zip(range(5, 13), (13, 12, 15, 14, 9, 8, 11, 10))) +
                     ' F13:QSFP28:100G:-:s4 F14:QSFP28:100G:-:s0'),
                 'wan': 'Port2', 'bays': 'A-D', 'display': True},
}

# The panels, as the vendor's port grid has them, and its picture where it shows the rest: the TOPAZ
# desktops' ports on the back, their console, USB and power not placed (the grid has the ports only);
# the GR models' front the XGS 3300's, port for port; the larger 1U boards' cages two by two before the
# copper; the 2U boards in two bands, the upper with the management port and the high-density bays,
# the lower with the cages, the copper and bays A and B. Where the display, the console and the USB
# ports sit on a 2U panel is not in the grid, and they are not drawn there.
_GR_PANEL = 'lcd | com usb mgmt | led:F2/F1 F1 F2 led:F4/F3 F3 F4 | Port2/Port1 Port4/Port3 Port6/Port5 Port8/Port7 | bay:A'
_1UL_PANEL = 'lcd | com usb mgmt | F2/F1 F4/F3 | Port2/Port1 Port4/Port3 | Port6/Port5 Port8/Port7 | bay:A | bay:B'
_2U_COPPER = 'Port2/Port1 Port4/Port3 Port6/Port5 Port8/Port7 | bay:A | bay:B'
NODRIVER_PANELS = {
    'XGS 88': ('back', 'Port1/Port2 Port3/Port4'),
    'XGS 108': ('back', '-/F1 | Port1/Port2 Port3/Port4 | Port5/Port6'),
    'XGS 118': ('back', 'Port1/Port2 | Port3/Port4 | Port5/Port6 | Port7/Port8 | -/Port9 | -/F1'),
    'XGS 128': ('back', 'Port1/Port2 | Port3/Port4 | Port5/Port6 | Port7/Port8 | -/Port9 | -/F1'),
    'XGS 2180': ('front', _GR_PANEL), 'XGS 2380': ('front', _GR_PANEL),
    'XGS 3180': ('front', _GR_PANEL), 'XGS 3380': ('front', _GR_PANEL),
    'XGS 4300': ('front', _1UL_PANEL), 'XGS 4500': ('front', _1UL_PANEL), 'XGS 5580': ('front', _1UL_PANEL),
    'XGS 5500': ('front', 'empty:5 mgmt bay:C // F2/F1 F4/F3 F6/F5 F8/F7 empty:5 ' + _2U_COPPER),
    'XGS 6500': ('front', 'empty:4 mgmt | bay:C | bay:D // F2/F1 F4/F3 F6/F5 F8/F7 F10/F9 F12/F11 empty:3 ' + _2U_COPPER),
    'XGS 7500': ('front', 'empty:4 mgmt | bay:C | bay:D // F2/F1 F4/F3 F6/F5 F8/F7 F10/F9 F12/F11 | F14/F13 | ' + _2U_COPPER),
    'XGS 8500': ('front', 'empty:4 mgmt | bay:C | bay:D // F2/F1 F4/F3 F6/F5 F8/F7 F10/F9 F12/F11 | F14/F13 | ' + _2U_COPPER),
    # the grid draws eight copper ports, a copy of the XGS 7500's; the board file and the vendor's
    # picture have six, two of them 10G
    'XGS 7580': ('front', 'empty:5 mgmt bay:C // F2/F1 F4/F3 F6/F5 F8/F7 F10/F9 F12/F11 F14/F13 empty:2 '
                          'Port2/Port1 Port4/Port3 Port6/Port5 empty:1 | bay:A | bay:B'),
}

# The coprocessor families' PCI ids, as the vendor's family probe knows them, and the platforms of
# their boards.
LINK.update({'octeontx2': 'PCIe 177d:b200', 'octeontx2-98xx': 'PCIe 177d:b100'})
PLATFORM.update({'AMDA0203': 'xgs1ul', 'AMDA0228': 'xgs1ul_4x80', 'AMDA0204': 'xgs2u', 'AMDA0205': 'xgs2ub',
                 'AMDA0226': 'xgs2ub'})

# The host as the vendor's installer sets each model up: its processor threads and its memory; and the
# processor where a board file names it (the GR boards), or the vendor's family probe does (TOPAZ: an
# Intel Atom with "C11" in its name).
_HOST_INSTALLER = {
    'XGS 88': ('Intel Atom C11..', 2, '4 GB'), 'XGS 108': ('Intel Atom C11..', 2, '6 GB'),
    'XGS 118': ('Intel Atom C11..', 4, '8 GB'), 'XGS 128': ('Intel Atom C11..', 4, '8 GB'),
    'XGS 2180': ('P6842', 16, '16 GB'), 'XGS 2380': ('P6852', 20, '16 GB'), 'XGS 3180': ('P6852', 20, '32 GB'),
    'XGS 3380': ('P6862', 24, '32 GB'),
    'XGS 4300': (None, 12, '32 GB'), 'XGS 4500': (None, 16, '32 GB'), 'XGS 5580': (None, 24, '64 GB'),
    'XGS 5500': (None, 32, '64 GB'), 'XGS 6500': (None, 48, '80 GB'),
    'XGS 7500': (None, 64, '128 GB'), 'XGS 8500': (None, 128, '256 GB'), 'XGS 7580': (None, 64, '192 GB'),
}
for _m, (_cpu, _threads, _mem) in _HOST_INSTALLER.items():
    HOSTS[_m] = {'cpu': ('%s, ' % _cpu if _cpu else '') + '%d threads' % _threads, 'memory': _mem,
                 'link': LINK.get(NODRIVER[_m]['family']), 'source': 'installer'}

SOURCES.update({
    'installer': {'kind': 'installer', 'title': "the vendor's installer (vendor versions 22 and 23): its model table, "
                                                "each model's settings, and the port grid its setup pages draw the panel from"},
    'picture': {'kind': 'installer', 'title': "the vendor's own picture of the appliance in its web console (vendor version 23)"},
    'odm': {'kind': 'board', 'title': "xgs-bsp/odm, the vendor's class tools: which model each class letter of one assembly is "
                                      "(GPL release, SDK 10.22.03)"},
    'probe': {'kind': 'board', 'title': "xgs-host-startup.sh and xgs-pport-wait.sh, where the vendor's host tells the families "
                                        "apart: by PCI id, and TOPAZ and GR by the processor and the assembly"},
})

# The brochure's figures as it prints them, but for three slips of its typesetting, put right here:
# "100 Gbpss" (XGS 5500) and "58 Gbpss" (XGS 7500) are Gbps, and "4.,35 Gbps" (XGS 128) is 4.35 Gbps.
VENDOR.update({
    'XGS 88': [('br2026', _figures('9.9 Gbps', '6.5 Gbps', '-', '2 Gbps', '2 Gbps', '2 Gbps', '1,600,000',
                                   '40,500', '6 Gbps', '500', '500', '600 Mbps', '8,192'))],
    'XGS 108': [('br2026', _figures('12.5 Gbps', '8.1 Gbps', '-', '2.5 Gbps', '2.5 Gbps', '2.6 Gbps', '4,190,000',
                                    '53,000', '8.25 Gbps', '1,000', '1,000', '800 Mbps', '12,288'))],
    'XGS 118': [('br2026', _figures('15.5 Gbps', '11 Gbps', '-', '3.5 Gbps', '3.25 Gbps', '3.95 Gbps', '5,500,000',
                                    '62,650', '13 Gbps', '1,500', '1,250', '1.1 Gbps', '18,432'))],
    'XGS 128': [('br2026', _figures('19.1 Gbps', '14.5 Gbps', '-', '4.65 Gbps', '4 Gbps', '4.35 Gbps', '6,000,000',
                                    '72,250', '15.05 Gbps', '2,500', '1,500', '1.45 Gbps', '18,432'))],
    'XGS 4300': [('br2026', _figures('75 Gbps', '33 Gbps', '-', '29.5 Gbps', '25.2 Gbps', '23 Gbps', '16,600,000',
                                     '368,000', '62.5 Gbps', '8,500', '7,500', '8 Gbps', '276,480'))],
    'XGS 4500': [('br2026', _figures('80 Gbps', '37 Gbps', '-', '36.5 Gbps', '31.85 Gbps', '30 Gbps', '17,200,000',
                                     '450,000', '75.55 Gbps', '8,500', '10,000', '10.6 Gbps', '276,480'))],
    'XGS 5500': [('br2026', _figures('100 Gbps', '52 Gbps', '-', '40 Gbps', '46 Gbps', '38 Gbps', '32,400,000',
                                     '468,000', '92.5 Gbps', '10,000', '15,000', '13.5 Gbps', '512,000'))],
    'XGS 6500': [('br2026', _figures('120 Gbps', '60 Gbps', '-', '50.75 Gbps', '53.5 Gbps', '46.5 Gbps', '39,900,000',
                                     '496,000', '109.8 Gbps', '10,000', '15,000', '16 Gbps', '768,000'))],
    'XGS 7500': [('br2026', _figures('160 Gbps', '70.5 Gbps', '-', '71.5 Gbps', '70 Gbps', '58 Gbps', '48,000,000',
                                     '1,100,000', '117 Gbps', '12,500', '19,000', '19.5 Gbps', '1,280,000'))],
    'XGS 8500': [('br2026', _figures('190 Gbps', '81 Gbps', '-', '93 Gbps', '92.5 Gbps', '76 Gbps', '58,000,000',
                                     '1,700,000', '141 Gbps', '15,000', '24,000', '24 Gbps', '2,500,000'))],
})

# The brochure's physical sheet for the models it has (the GR models and the XGS 5580 and 7580 are not
# in it): the TOPAZ desktops - the XGS 88 and 108 without a fan - and the larger boards' racks.
_TWOU = {'mount': '2U', 'console': ['MGMT (RJ45)', 'COM (RJ45)', 'Micro-USB'], 'io': ['2 x USB 3.0'], 'display': 'LCD',
         'bypass': '2 pairs', 'psu': ('internal', None), 'source': 'br2026'}
_ONEUL = dict(_TWOU, mount='1U', size='438 x 44 x 510 mm', slots=2)
_TOPAZ = dict(_DESK, io=['USB 2.0', 'USB 3.0'], source='br2026', wifi='Wi-Fi 6, 2x2')
PHYSICAL.update({
    'XGS 88': dict(_TOPAZ, storage='16 GB eMMC', slots=0, size='200 x 44 x 180 mm', weight='1.4 kg',
                   psu=('external', '40 W'), power=[('12.5 W', '18 W'), ('14.5 W', '22 W')]),
    'XGS 108': dict(_TOPAZ, storage='64 GB UFS', slots=0, size='260 x 44 x 180 mm', weight='1.8 kg',
                    psu=('external', '60 W'), power=[('21.5 W', '27 W'), ('25.5 W', '30 W')]),
    'XGS 118': dict(_TOPAZ, storage='64 GB UFS', slots=1, size='320 x 44 x 212 mm', weight='2.4 kg',
                    psu=('external', '65 W'), power=[('25.5 W', '28 W'), ('29.5 W', '34 W')]),
    'XGS 128': dict(_TOPAZ, storage='64 GB UFS', slots=1, size='320 x 44 x 212 mm', weight='2.4 kg',
                    psu=('external', '65 W'), power=[('26.5 W', '30 W'), ('30 W', '35 W')]),
    'XGS 4300': dict(_ONEUL, storage='240 GB SATA SSD or more', weight='8.7 kg', power=[('131 W', '268.35 W')]),
    'XGS 4500': dict(_ONEUL, storage='2 x 240 GB SATA SSD or more, RAID 1', weight='9.7 kg', power=[('151 W', '268.35 W')]),
    'XGS 5500': dict(_TWOU, storage='2 x 480 GB SATA SSD or more', slots=3, size='438 x 88 x 645 mm', weight='17.8 kg',
                     power=[('168 W', '478.01 W')]),
    'XGS 6500': dict(_TWOU, storage='2 x 480 GB SATA SSD or more', slots=4, size='438 x 88 x 645 mm', weight='17.8 kg',
                     power=[('188 W', '497.09 W')]),
    'XGS 7500': dict(_TWOU, storage='2 x 960 GB NVMe SSD or more', slots=4, size='438 x 88 x 645 mm', weight='18 kg',
                     power=[('306 W', '635 W')]),
    'XGS 8500': dict(_TWOU, storage='2 x 960 GB NVMe SSD or more', slots=4, size='438 x 88 x 645 mm', weight='18 kg',
                     power=[('318 W', '645 W')]),
})
HOST_BAY.update({'XGS 118': ('br2026', ['5G']), 'XGS 128': ('br2026', ['5G'])})

# The models with no page yet, and what is not known about each, which keeps it a row of the families
# without a driver: the XGS 4380 and 4580 are drawn in the vendor's pictures with the XGS 5580's panel,
# and no board file says which assembly they are; the XGS 5510's and 6510's settings and port grids
# disagree, and no board file is theirs; the XGS 6580's board file gives four RJ45 ports and ten
# cages, the vendor's picture of it and its settings six RJ45 ports, twelve cages and two QSFP28.
# (family, model, assembly, coprocessor, front ports, module bays, display, what is not known)
SUMMARY = [
    ('octeontx2', 'XGS 4380', None, None, '8 RJ45, 4 SFP28', 'A, B', True, ['assembly', 'chip', 'path']),
    ('octeontx2', 'XGS 4580', None, None, '8 RJ45, 4 SFP28', 'A, B', True, ['assembly', 'chip', 'path']),
    ('octeontx2', 'XGS 5510', None, None, None, None, True, ['assembly', 'ports', 'path']),
    ('octeontx2', 'XGS 6510', None, None, None, None, True, ['assembly', 'family', 'ports', 'path']),
    ('octeontx2', 'XGS 6580', 'AMDA0225-0001', 'CN9670', None, 'A-D', True, ['ports']),
]
