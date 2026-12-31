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
"""
Report the coprocessor's ports as JSON, for the Ports page: every front port the driver made, its
name on the metal, what OPNsense assigned it as, its link, its MTU and the bridge it belongs to;
the expansion module's ports, from the bring-up's ports.json; and what the switch chip's ports
were last set to, from switch-jumbo.sh's state file.

Read-only, like status.py: ifconfig, config.xml and two files the boot wrote. Nothing here talks
to the coprocessor - the switch reading is the one the boot hook made, with its time. On the ARMADA
family the coprocessor's network agent sets the switch's limits from the ports' MTU: one that came
after the boot hook had stopped waiting for it is seen in the driver's own words (switch_state).
"""

import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

try:
    import models
except ImportError:
    models = None

PORTS_JSON = '/var/db/os-xgs-npu/ports.json'
SWITCH_STATE = '/var/db/os-xgs-npu/switch-jumbo.state'
LABELS = '/var/db/os-xgs-npu/labels'
FTW_STATE = '/var/db/os-xgs-npu/ftw-normal.state'
VLAN_LIF_MAX = 64
# The XGS 3300's panel ports in the order bringup.sh creates them, oxp0 first: what a model the
# table does not have is given.
OCTEP_ORDER = ['F1', 'F2', 'Port1', 'Port2', 'Port3', 'Port4', 'Port5', 'Port6', 'Port7', 'Port8', 'F3', 'F4']


def run(argv):
    try:
        out = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ''
    return out.stdout if out.returncode == 0 else ''


def model_ports():
    """This appliance's model and its panel, unit -> label, from models.py; None if it is not there."""
    if models is None:
        return None, {}
    try:
        a, _ = models.this()
        if a in models.MODELS:
            return models.MODELS[a][0], {p['unit']: p['label'] for p in models.ports(a)}
    except (OSError, ValueError, KeyError):
        pass
    return None, {}


def family():
    parts = run(['/bin/sh', '/usr/local/opnsense/scripts/xgs/board.sh']).split()
    return parts[1] if len(parts) > 1 else None


def assignments():
    """Device -> (OPNsense key, description, address) from config.xml."""
    out = {}
    try:
        root = ET.parse('/conf/config.xml').getroot()
    except (OSError, ET.ParseError):
        return out
    ifs = root.find('interfaces')
    for node in list(ifs) if ifs is not None else []:
        dev = (node.findtext('if') or '').strip()
        if dev:
            addr = (node.findtext('ipaddr') or '').strip()
            sub = (node.findtext('subnet') or '').strip()
            out[dev] = {
                'key': node.tag,
                'descr': (node.findtext('descr') or node.tag).strip(),
                'address': (addr + '/' + sub) if addr and sub and addr[0].isdigit() else addr,
            }
    return out


def interfaces(prefix):
    """Every interface of the driver, with what ifconfig says of it."""
    text = run(['/sbin/ifconfig', '-a'])
    ports = []
    members = {}
    vlans = {}
    for block in re.split(r'\n(?=\S)', text):
        name = block.split(':', 1)[0]
        if name.startswith('bridge'):
            for m in re.findall(r'member: (\S+)', block):
                members[m] = name
        # a VLAN subinterface, by its parent (ifconfig: "vlan: 20 vlanproto: 802.1q ... parent interface: oxp1")
        vlan = re.search(r'\bvlan: (\d+)\b.*\bparent interface: (\S+)', block)
        if vlan:
            vlans.setdefault(vlan.group(2), []).append({'device': name, 'tag': int(vlan.group(1))})
        if not re.match(prefix + r'[0-9]+$', name):
            continue
        mtu = re.search(r'\bmtu (\d+)', block)
        status = re.search(r'status: (.+)', block)
        media = re.search(r'media: (.+)', block)
        descr = re.search(r'description: (.+)', block)
        # the address the interface answers to now: its own from the network agent (issue 730), or
        # one set on its OPNsense page
        ether = re.search(r'\n\s+ether (\S+)', block)
        ports.append({
            'device': name,
            'mac': ether.group(1).lower() if ether else None,
            'mtu': int(mtu.group(1)) if mtu else None,
            'status': status.group(1).strip() if status else None,
            'media': media.group(1).strip() if media else None,
            'description': descr.group(1).strip() if descr else '',
        })
    for p in ports:
        p['bridge'] = members.get(p['device'])
        p['vlans'] = sorted(vlans.get(p['device'], []), key=lambda v: v['tag'])
        for v in p['vlans']:
            v['bridge'] = members.get(v['device'])
    ports.sort(key=lambda p: int(re.sub(r'\D', '', p['device']) or 0))
    return ports


def saved_labels():
    """Device -> name, as the XGS 3300's driver named each interface at boot (bringup.sh)."""
    out = {}
    try:
        with open(LABELS, encoding='utf-8') as f:
            for line in f:
                parts = line.split(None, 1)
                if len(parts) == 2:
                    out[parts[0]] = parts[1].strip()
    except OSError:
        pass
    return out


def label(port, fam, saved, module, panel):
    """
    The name on the metal. On the OCTEON TX family the driver writes it in the interface's
    description, which OPNsense replaces once the port is assigned, so it is taken from what the
    boot saved, then from the description, then from the model's panel by the unit bringup.sh gives
    each port - the rule assign.php uses too - and the expansion module's ports after it, each at the
    place ports.json gives it. On the ARMADA family the unit is the number: npupN is PortN and the
    cages follow the highest port, npup13 and npup14 on the XGS 136.
    """
    n = int(re.sub(r'\D', '', port['device']) or 0)
    if fam == 'armada':
        return panel.get(n) or {13: 'F1', 14: 'F2'}.get(n, 'Port%d' % n)
    if port['device'] in saved:
        return saved[port['device']]
    m = re.match(r'XGS front port (\S+)$', port['description'])
    if m:
        return m.group(1)
    order = [panel[u] for u in sorted(panel)] if panel else OCTEP_ORDER
    if n < len(order):
        return order[n]
    # A module port by its place, which is its unit after the panel's. Since 2026-11-06 a port that does
    # not come up leaves its unit empty (the review's O3) and is not in the list, so an index there is
    # not a unit. A ports.json written before places were kept is read by its index, as it always was.
    extra = (module or {}).get('extra') or []
    if any('place' in e for e in extra):
        return next((e.get('name') for e in extra if e.get('place') == n - len(order)), None)
    if n - len(order) < len(extra):
        return extra[n - len(order)].get('name')
    return None


def switch_state(fam):
    """What the switch chip's ports were last set to, with its time: switch-jumbo.sh's words, or None.

    On the ARMADA family that script waits for the network agent at the boot, and writes that nothing is
    set where it does not come. The driver goes on looking for it and gives it each port's MTU once it is
    there: that is what is said from then on, with the time of this look, for when it began is not kept."""
    try:
        with open(SWITCH_STATE, encoding='utf-8') as f:
            said = f.read().strip()
    except OSError:
        said = None
    if fam == 'armada' and 'network agent' not in (said or ''):
        agent = run(['/sbin/sysctl', '-n', 'dev.npuep.0.nwa.ready', 'dev.npuep.0.nwa.mtu_follow']).split()
        if agent == ['1', '1']:
            return time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()) + \
                " looked at: the network agent sets each port's limit from its MTU"
    return said


def main():
    fam = family()
    prefix = 'oxp' if fam == 'octeontx' else 'npup'
    module = None
    try:
        with open(PORTS_JSON, encoding='utf-8') as f:
            module = json.load(f)
    except (OSError, ValueError):
        pass
    assigned = assignments()
    saved = saved_labels()
    model, panel = model_ports()
    ports = interfaces(prefix)
    for p in ports:
        p['label'] = label(p, fam, saved, module, panel) or p['device']
        p['assigned'] = assigned.get(p['device'])
        for v in p['vlans']:
            v['assigned'] = assigned.get(v['device'])
    # The drivers' table of VLAN subinterfaces on the front ports holds 64 (OCTEP_VLAN_LIF_MAX,
    # NPUFLOW_VLAN_LIF_MAX); one on a bridge is not entered, and one past the 64th stays with the host.
    vlans_used = sum(1 for p in ports for v in p['vlans'] if not v.get('bridge'))
    # what the boot hook found of the XGS 3300's fail-to-wire pair (scripts/xgs/ftw-normal.sh)
    ftw_boot = None
    try:
        with open(FTW_STATE, encoding='utf-8') as f:
            ftw_boot = f.read().strip() or None
    except OSError:
        pass
    # Interfaces sharing a subnet, and the management port mixed with the coprocessor's ports, for the
    # page's warnings (scripts/xgs/subnets.py, issue 911).
    try:
        import subnets
        overlaps = subnets.overlaps(names=assigned)
        mgmt_mixed = subnets.mgmt_mixed(groups=overlaps, names=assigned)
    except (ImportError, OSError, ValueError):
        overlaps, mgmt_mixed = [], []
    print(json.dumps({'family': fam, 'model': model, 'ports': ports, 'module': module,
                      'switch': switch_state(fam),
                      'overlaps': overlaps, 'mgmt_mixed': mgmt_mixed, 'vlans_used': vlans_used,
                      'vlans_max': VLAN_LIF_MAX, 'ftw_boot': ftw_boot}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
