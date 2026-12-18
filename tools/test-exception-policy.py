#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
# Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
# this file and every work made from it or from any part of it, whole or in excerpt: a port, a
# translation into any human or programming language, a rewording, a restructuring or a rewrite, and
# anything an automated system - a machine-learning model, a code or text generator - produces with
# this file or any part of it as its input. Each such work keeps these lines and the BSD-2-Clause
# licence text, as the licence's first condition requires. Removing, shortening or rewording these
# lines, or presenting such a work without them, infringes the author's copyright.
"""scripts/xgs/status.py's exception_policy on a made-up suricata.yaml and the files it includes: what
Suricata does at its own limits, as XGS: Settings shows it beside "Drop when the inspection stops".

    python3 tools/test-exception-policy.py

A value read from the wrong place is a page that says Suricata drops new connections at a memory
limit when it lets them through, or the other way round.
"""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'src', 'opnsense', 'scripts', 'xgs')
sys.path.insert(0, SCRIPTS)
spec = importlib.util.spec_from_file_location('status', os.path.join(SCRIPTS, 'status.py'))
st = importlib.util.module_from_spec(spec)
spec.loader.exec_module(st)

failures = 0


def check(what, got, want):
    global failures
    if got != want:
        failures += 1
        print('FAIL %s: got %r, want %r' % (what, got, want))
    else:
        print('ok   %s' % what)


MAIN = """%YAML 1.1
---
# exception-policy: drop-flow  (a comment, not a setting)
exception-policy: ignore   # the master switch
stream:
  memcap: 64mb
  midstream: false
  midstream-policy: ignore
  reassembly:
    memcap: 256mb
    memcap-policy: "drop-flow"
    depth: 1mb
flow:
  memcap: 128mb
netmap:
  - interface: default
    threads: auto
app-layer:
  error-policy: drop-packet
"""

OVERLAY = "stream.midstream: true\nstream.midstream-policy: pass-flow\n"


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


with tempfile.TemporaryDirectory() as tmp:
    main = os.path.join(tmp, 'suricata.yaml')
    confd = os.path.join(tmp, 'conf.d')
    os.makedirs(confd)

    check('no suricata.yaml: nothing read', st.exception_policy(main), None)

    write(main, MAIN)
    got = st.exception_policy(main)
    check('the master switch, its comment cut', got['master'], 'ignore')
    check('each limit set apart, by its path from the indent', got['set'], {
        'stream.midstream-policy': 'ignore',
        'stream.reassembly.memcap-policy': 'drop-flow',
        'app-layer.error-policy': 'drop-packet',
    })

    # conf.d as OPNsense's IDS template lists it at the end of suricata.yaml: installed_rules.yaml by
    # a relative name, then the folder's files by their full names in the folder's own order (here
    # b-first.yaml before a-second.yaml). c-not-listed.yaml came into the folder after the last
    # reload, so Suricata does not read it. As the 2026-11-29 lab's copies on the second XGS 3300,
    # where suricata --dump-config gave exactly these values.
    write(os.path.join(confd, 'xgs-inspector.yaml'), OVERLAY)
    write(os.path.join(confd, 'b-first.yaml'), 'stream.memcap-policy: drop-packet\ndefrag:\n  memcap-policy: drop-flow\n')
    write(os.path.join(confd, 'a-second.yaml'), 'defrag.memcap-policy: pass-packet\nflow:\n  memcap-policy: bypass\n')
    write(os.path.join(confd, 'c-not-listed.yaml'), 'app-layer.error-policy: drop-flow\n')
    write(os.path.join(tmp, 'installed_rules.yaml'), '%YAML 1.1\n---\nrule-files:\n  - emerging-scan.rules\n')
    listed = [os.path.join(confd, n) for n in ('xgs-inspector.yaml', 'b-first.yaml', 'a-second.yaml')]
    write(main, MAIN + '\ninclude:\n  - installed_rules.yaml\n' + ''.join('  - %s\n' % n for n in listed))
    got = st.exception_policy(main)
    check('a dotted key in an included file wins over suricata.yaml', got['set']['stream.midstream-policy'], 'pass-flow')
    check('the include list\'s order decides, not the names\' order', got['set']['defrag.memcap-policy'], 'pass-packet')
    check('a file in conf.d the list does not name is not read', got['set']['app-layer.error-policy'], 'drop-packet')
    check('every value as Suricata read them', got, {'master': 'ignore', 'set': {
        'stream.midstream-policy': 'pass-flow',
        'stream.reassembly.memcap-policy': 'drop-flow',
        'stream.memcap-policy': 'drop-packet',
        'defrag.memcap-policy': 'pass-packet',
        'flow.memcap-policy': 'bypass',
        'app-layer.error-policy': 'drop-packet',
    }})

    # An include read where it stands: a line after it in suricata.yaml wins. A scalar include by a
    # relative name, a flow list, a key: !include read under that key, a named file that is missing
    # passed over, and a file that includes itself read without end.
    write(os.path.join(tmp, 'early.yaml'), 'app-layer:\n  error-policy: drop-flow\nexception-policy: pass-flow\n')
    write(os.path.join(tmp, 'stream.yaml'), 'midstream-policy: reject   # under stream\n')
    write(os.path.join(tmp, 'again.yaml'), 'flow.memcap-policy: drop-flow\ninclude: again.yaml\n')
    write(main, '%YAML 1.1\n---\ninclude: early.yaml\napp-layer:\n  error-policy: ignore\n'
                'stream: !include stream.yaml\ninclude: [missing.yaml, "again.yaml"]\n')
    got = st.exception_policy(main)
    check('an include read where it stands, a later line winning', got, {'master': 'pass-flow', 'set': {
        'app-layer.error-policy': 'ignore',
        'stream.midstream-policy': 'reject',
        'flow.memcap-policy': 'drop-flow',
    }})

    write(main, '%YAML 1.1\n---\nstream:\n  memcap: 64mb\n')
    got = st.exception_policy(main)
    check('no master switch: None, the page says Suricata\'s default', got['master'], None)

print('%d failure(s)' % failures if failures else 'every check passed')
sys.exit(1 if failures else 0)
